# -*- coding: utf-8 -*-
"""
app.py - 本地 Web 服务入口（仅使用 Python 标准库）

运行: python app.py
自动在浏览器打开 http://127.0.0.1:<port>
"""
from __future__ import annotations

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import advisor
import hardware
import perf
import qa
import updatecheck
import websearch

BASE = Path(__file__).resolve().parent
STATE: dict[str, object] = {"hardware": None, "software": []}
_SCAN_LOCK = threading.Lock()

# 单文件打包时由 build.py 注入；未注入时从磁盘读取
EMBEDDED_HTML: str = ""
EMBEDDED_DB_JSON: str = ""


def _load_db() -> dict:
    if EMBEDDED_DB_JSON:
        return json.loads(EMBEDDED_DB_JSON)
    with open(BASE / "software_db.json", encoding="utf-8") as f:
        return json.load(f)


def _ensure_scan() -> dict:
    """确保已检测，返回硬件信息（加锁避免并发重复检测）。"""
    if STATE.get("hardware") is None:
        with _SCAN_LOCK:
            if STATE.get("hardware") is None:  # 双重检查
                hw = hardware.detect()
                STATE["hardware"] = hw
                db = _load_db()
                STATE["software_db"] = db.get("software", [])
    return STATE["hardware"]  # type: ignore[return-value]


def _build_report() -> dict:
    """执行完整检测：硬件 + 默认 Windows 系统建议。"""
    hw = _ensure_scan()
    db = _load_db()
    STATE["software_db"] = db.get("software", [])
    return {
        "hardware": hw,
        "perf": perf.estimate(hw),
        "os": advisor.advise_default_os(hw),
        "software_count": len(db.get("software", [])),
        "db_version": db.get("version", ""),
        "db_updated": db.get("updated", ""),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "PCHealth/2.0"

    def log_message(self, fmt: str, *args) -> None:
        return

    def _send(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj, status: int = 200) -> None:
        self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8", status)

    def _html(self) -> None:
        if EMBEDDED_HTML:
            self._send(EMBEDDED_HTML.encode("utf-8"), "text/html; charset=utf-8")
            return
        try:
            self._send((BASE / "index.html").read_bytes(), "text/html; charset=utf-8")
        except OSError as exc:
            self._json({"error": f"页面读取失败: {exc}"}, 500)

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        from urllib.parse import parse_qs, urlparse
        parsed = urlparse(self.path)
        path, params = parsed.path, parse_qs(parsed.query)
        if path in ("/", "/index.html"):
            self._html()
        elif path == "/api/scan":
            try:
                self._json(_build_report())
            except Exception as exc:
                self._json({"error": f"检测失败: {exc}"}, 500)
        elif path == "/api/software":
            try:
                db = _load_db()
                self._json({"software": db["software"],
                            "version": db.get("version", ""),
                            "updated": db.get("updated", ""),
                            "disclaimer": db.get("disclaimer", "")})
            except Exception as exc:
                self._json({"error": str(exc)}, 500)
        elif path == "/api/os":
            osid = (params.get("id") or [""])[0]
            try:
                result = advisor.advise_os_by_id(_ensure_scan(), osid)
                if result is None:
                    self._json({"error": "未知的系统 ID"}, 404)
                else:
                    self._json({"os": result})
            except Exception as exc:
                self._json({"error": str(exc)}, 500)
        elif path == "/api/update":
            try:
                self._json(updatecheck.check(force=params.get("force") == ["1"]))
            except Exception as exc:
                self._json({"ok": False, "available": False,
                            "current": updatecheck.CURRENT_VERSION, "reason": str(exc)})
        elif path == "/api/health":
            self._json({"ok": True})
        else:
            self._json({"error": "Not Found"}, 404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/ask":
            try:
                data = self._body()
                hw = _ensure_scan()
                db = _load_db().get("software", [])
                custom = data.get("custom", [])
                answer = qa.answer(data.get("question", ""), hw, db + custom,
                                   web_lookup=websearch.assess if data.get("online", True) else None)
                self._json(answer)
            except Exception as exc:
                self._json({"error": str(exc)}, 400)
        elif path == "/api/webcheck":
            try:
                data = self._body()
                name = (data.get("name") or "").strip()
                if not name:
                    self._json({"error": "请提供软件名称"}, 400)
                    return
                hw = _ensure_scan()
                result = websearch.assess(name, hw)
                self._json(result)
            except Exception as exc:
                self._json({"error": f"联网检索失败: {exc}", "ok": False}, 200)
        elif path == "/api/check_custom":
            try:
                data = self._body()
                custom = data.get("software", [])
                if not isinstance(custom, list):
                    raise ValueError("software 必须是数组")
                hw = _ensure_scan()
                self._json({"results": advisor.check_all_software(hw, custom)})
            except Exception as exc:
                self._json({"error": str(exc)}, 400)
        else:
            self._json({"error": "Not Found"}, 404)


def _warmup() -> None:
    """后台预热：提前完成一次硬件检测，避免前端首次请求长时间等待。"""
    try:
        _ensure_scan()
    except Exception as exc:
        print(f"[预热警告] 硬件检测暂不可用: {exc}")


def main() -> None:
    server = None
    port = None
    for candidate in range(8765, 8806):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            port = candidate
            break
        except OSError:
            continue
    if server is None:
        msg = "无法绑定本地端口（8765-8805 均被占用），请关闭占用端口的程序后重试。"
        print(msg)
        try:
            (BASE / "启动失败.txt").write_text(msg, encoding="utf-8")
        except Exception:
            pass
        return

    url = f"http://127.0.0.1:{port}"
    print("=" * 56)
    print(f"  电脑配置检测与兼容性助手 v{updatecheck.CURRENT_VERSION}（问答版）")
    print(f"  已启动: {url}")
    print("  正在后台预读硬件信息…")
    print("  按 Ctrl+C 退出")
    print("=" * 56)
    # 后台预热 + 启动后再打开浏览器，避免页面先于服务就绪
    threading.Thread(target=_warmup, daemon=True).start()
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已退出")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
