# -*- coding: utf-8 -*-
"""
websearch.py - 联网检索软件系统要求（仅标准库）

用途：当用户询问的软件不在内置库中，或用户主动要求"联网核实"时，
     联网抓取搜索引擎结果，提取该软件的最低/推荐系统要求，
     结合本机硬件给出适配判断，并附上来源链接供用户核实。

设计原则：
- 完全可选：网络不可用/超时时返回明确失败，绝不影响内置库的离线判断。
- 保守提取：只提取能在文本中明确找到的数字，拿不到就标注"未识别"，
  不臆造要求；OS 要求仅做白名单识别。
- 结果带来源链接与免责声明，明确"以官网为准"。
"""
from __future__ import annotations

import html
import re
import socket
import urllib.parse
import urllib.request
from typing import Any

import advisor

TIMEOUT = 9  # 单次请求超时（秒）
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

# 操作系统白名单：文本中出现这些模式即加入要求
_OS_PATTERNS = [
    (r"windows\s*11|win\s*11", "Windows 11"),
    (r"windows\s*10|win\s*10", "Windows 10"),
    (r"windows\s*8", "Windows 8"),
    (r"windows\s*7", "Windows 7"),
    (r"mac\s*os|macos", "macOS"),
    (r"ubuntu", "Ubuntu"),
    (r"\blinux\b", "Linux"),
]


def _clean(text: str) -> str:
    """去掉 HTML 标签、反转义、压缩空白。"""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _fetch(url: str, timeout: int = TIMEOUT) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(400_000)
    enc = "utf-8"
    m = re.search(rb"charset=[\"']?([\w-]+)", raw[:2000], re.I)
    if m:
        enc = m.group(1).decode("ascii", "ignore")
    try:
        return raw.decode(enc, "replace")
    except LookupError:
        return raw.decode("utf-8", "replace")


def _bing_search(query: str, count: int = 8) -> list[dict[str, str]]:
    """返回 [{title, snippet, url}]。"""
    url = "https://www.bing.com/search?q=" + urllib.parse.quote(query) + "&setlang=en-US&cc=US"
    page = _fetch(url)
    blocks = re.findall(r'<li class="b_algo".*?</li>', page, re.S)
    out: list[dict[str, str]] = []
    for b in blocks[:count]:
        tm = re.search(r"<h2[^>]*>\s*<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", b, re.S)
        if not tm:
            tm = re.search(r"<h2[^>]*>(.*?)</h2>", b, re.S)
            url_m = re.search(r'href="(https?://[^\"]+)"', b)
            href = url_m.group(1) if url_m else ""
            title = _clean(tm.group(1)) if tm else ""
        else:
            href, title = tm.group(1), _clean(tm.group(2))
        pm = re.search(r"<p[^>]*>(.*?)</p>", b, re.S)
        snippet = _clean(pm.group(1)) if pm else ""
        if title or snippet:
            out.append({"title": title, "snippet": snippet, "url": href})
    return out


def _ddg_search(query: str, count: int = 8) -> list[dict[str, str]]:
    """DuckDuckGo 轻量 HTML 备用源。"""
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    page = _fetch(url)
    out: list[dict[str, str]] = []
    for block in re.findall(r'<div class="result results_links.*?</div>\s*</div>', page, re.S)[:count]:
        am = re.search(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        sm = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        if not am:
            continue
        href = html.unescape(am.group(1))
        if "uddg=" in href:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
            href = (qs.get("uddg") or [href])[0]
        out.append({"title": _clean(am.group(2)),
                    "snippet": _clean(sm.group(1)) if sm else "",
                    "url": href})
    return out


def _queries(name: str) -> list[str]:
    """为中英文软件名构造多条检索式，提高命中官方/技术站的概率。"""
    n = name.strip()
    return [
        f'{n} system requirements "GB of RAM" minimum',
        f'{n} system requirements memory storage official',
        f'{n} 系统要求 最低配置 内存',
        f'{n} requirements "GB RAM" "GHz"',
    ]


def _extract_requirements(text: str) -> dict[str, Any]:
    """从文本中提取需求量，返回 {min:{...}, recommended:{...}, evidence:{...}}。"""
    t = text.lower()
    # 内存：覆盖 "8GB RAM" / "8 GB of RAM" / "16 GB of system memory" /
    #      "Memory: 8 GB" / "内存 8GB" 等常见措辞
    ram_all = [float(x) for x in re.findall(
        r"(\d+(?:\.\d+)?)\s*gb(?:s)?\s*(?:of\s+)?(?:system\s+|physical\s+)?(?:ram|memory)", t)]
    ram_all += [float(x) for x in re.findall(
        r"(?:ram|memory|内存)\s*[:\-为]?\s*(\d+(?:\.\d+)?)\s*gb", t)]
    # 存储：xx GB available/storage/disk space/free/硬盘
    disk_all = [float(x) for x in re.findall(
        r"(\d+(?:\.\d+)?)\s*gb\s*(?:of\s*)?(?:available\s*)?(?:disk|storage|hard\s*drive|free\s*space|硬盘)", t)]
    disk_all += [float(x) for x in re.findall(
        r"(?:available\s+)(?:disk\s+space|storage)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*gb", t)]
    # CPU 频率
    ghz_all = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*ghz", t)]
    # 显存
    vram_all = [float(x) for x in re.findall(
        r"(\d+(?:\.\d+)?)\s*gb\s*(?:of\s*)?(?:video|vram|gpu)\s*memory", t)]
    vram_all += [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*gb\s*vram", t)]

    def pick(vals: list[float]) -> float | None:
        vals = [v for v in vals if 0 < v <= 1024]
        return min(vals) if vals else None

    # 推荐值：同一字段中大于最小值的那个
    def pick_recommended(vals: list[float], minimum: float | None) -> float | None:
        vals = [v for v in vals if 0 < v <= 1024]
        if minimum is None:
            return None
        bigger = [v for v in vals if v > minimum]
        return min(bigger) if bigger else None

    ram_min, disk_min, ghz_min, vram_min = pick(ram_all), pick(disk_all), pick(ghz_all), pick(vram_all)

    os_list: list[str] = []
    for pat, label in _OS_PATTERNS:
        if re.search(pat, t) and label not in os_list:
            os_list.append(label)

    # 注意：OS 仅作展示/参考，不写入 min.os 参与硬性判断。
    # 因为软件网页常同时提到 Windows/macOS/Linux（表示"均支持"），
    # 若当作强制要求会用 AND 逻辑导致误判。真正的系统兼容性由内置库保证。
    minimum: dict[str, Any] = {}
    if ram_min:
        minimum["ram_gb"] = ram_min
    if ghz_min:
        minimum["cpu_ghz"] = ghz_min
    if disk_min:
        minimum["storage_gb"] = disk_min
    if vram_min:
        minimum["vram_gb"] = vram_min

    recommended: dict[str, Any] = {}
    rr = pick_recommended(ram_all, ram_min)
    if rr:
        recommended["ram_gb"] = rr
    rv = pick_recommended(vram_all, vram_min)
    if rv:
        recommended["vram_gb"] = rv

    evidence = {
        "ram_gb": ram_all[:8], "cpu_ghz": ghz_all[:8],
        "storage_gb": disk_all[:8], "vram_gb": vram_all[:8],
        "os": os_list,
    }
    return {"min": minimum, "recommended": recommended, "evidence": evidence}


def lookup(name: str, want_recommended_detail: bool = False) -> dict[str, Any]:
    """
    联网检索软件系统要求并给出适配判断。

    返回结构：
      ok, name, checked_at, requirements{min,recommended},
      verdict, score, summary, checks, sources[{title,url,snippet}],
      evidence, note
    """
    from datetime import datetime

    result: dict[str, Any] = {
        "ok": False, "name": name, "checked_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "sources": [], "verdict": "unknown", "score": 0, "summary": "",
        "checks": [], "requirements": {"min": {}, "recommended": {}},
        "evidence": {}, "note": "",
    }

    # 1) 搜索（Bing 主 + DDG 备）
    results: list[dict[str, str]] = []
    errors: list[str] = []
    try:
        socket.setdefaulttimeout(TIMEOUT)
        for q in _queries(name):
            try:
                results.extend(_bing_search(q))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"Bing: {type(exc).__name__}")
            if len(results) >= 6:
                break
        if len(results) < 3:
            try:
                results.extend(_ddg_search(_queries(name)[0]))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"DDG: {type(exc).__name__}")
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))

    # 去重（按 URL）
    seen: set[str] = set()
    unique: list[dict[str, str]] = []
    for r in results:
        key = r.get("url", "") or r.get("title", "")
        if key and key not in seen:
            seen.add(key)
            unique.append(r)
    result["sources"] = unique[:8]

    if not unique:
        result["note"] = ("联网检索失败（无法连接搜索引擎" +
                          ("：" + "、".join(errors[:2]) if errors else "") +
                          "）。请检查网络连接；内置软件库仍可离线使用。")
        return result

    # 2) 抓取前几个高价值页面的正文，补充摘要信息
    texts = [r.get("snippet", "") for r in unique if r.get("snippet")]
    for r in unique[:6]:
        url = r.get("url", "")
        if not url.startswith("http"):
            continue
        # 跳过明显无关的大站首页，优先技术/文档/官方页
        try:
            page = _fetch(url, timeout=6)
            page = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S | re.I)
            body = _clean(page)
            if body:
                texts.append(body[:60_000])
        except Exception:  # noqa: BLE001
            pass

    corpus = " ".join(texts)
    req = _extract_requirements(corpus)
    result["requirements"] = {"min": req["min"], "recommended": req["recommended"]}
    result["evidence"] = req["evidence"]

    # 3) 若提取到有效要求，构造临时软件条目交给 advisor 判断
    min_req = req["min"]
    has_signal = bool(min_req.get("ram_gb") or min_req.get("cpu_ghz")
                      or min_req.get("storage_gb") or min_req.get("vram_gb"))
    result["ok"] = True
    if not has_signal:
        os_hint = ("、".join(req["evidence"].get("os", [])) + " 等平台" 
                   if req["evidence"].get("os") else "相关平台")
        result["note"] = ("已联网检索到相关资料，但未能从文本中可靠提取出具体配置数字。"
                          "请查看下方来源链接，以软件官网说明为准。")
        result["summary"] = (f"联网检索到 {len(unique)} 条关于「{name}」系统要求的资料"
                             f"（涉及 {os_hint}），建议参考来源链接核实。")
        return result

    temp_soft = {
        "id": "web_" + re.sub(r"\W+", "", name.lower()),
        "name": name, "category": "联网检索",
        "min": dict(min_req),
        "recommended": dict(req["recommended"]),
        "notes": ["以下要求由联网搜索自动提取，可能不完整或有偏差，请以软件官网最新说明为准。"],
    }

    # 需要本机硬件——由调用方注入；此处占位由 assess() 完成
    result["_temp_soft"] = temp_soft
    return result


def assess(name: str, hardware: dict[str, Any], want_recommended_detail: bool = False) -> dict[str, Any]:
    """联网检索 + 结合本机硬件评估的完整入口。"""
    r = lookup(name, want_recommended_detail)
    soft = r.pop("_temp_soft", None)
    if not soft:
        return r
    try:
        ev = advisor.check_software(hardware, soft)
        r["verdict"] = ev.get("verdict", "unknown")
        r["score"] = ev.get("score", 0)
        r["checks"] = ev.get("checks", [])
        r["tiers"] = ev.get("tiers")
        r["rec_gaps"] = ev.get("rec_gaps", [])
        headline = {"pass": "✅ 满足推荐配置", "baseline": "✅ 满足最低要求",
                    "marginal": "⚠️ 基本满足",
                    "fail": "❌ 不满足要求"}.get(r["verdict"], "❓ 无法判断")
        req = r["requirements"]["min"]
        parts = []
        if req.get("ram_gb"):
            parts.append(f"内存 ≥{req['ram_gb']:g}GB")
        if req.get("cpu_ghz"):
            parts.append(f"CPU ≥{req['cpu_ghz']:g}GHz")
        if req.get("vram_gb"):
            parts.append(f"显存 ≥{req['vram_gb']:g}GB")
        if req.get("storage_gb"):
            parts.append(f"存储 ≥{req['storage_gb']:g}GB")
        if req.get("os"):
            parts.append("系统 " + "/".join(req["os"]))
        req_text = "、".join(parts) if parts else "见来源"
        r["summary"] = (f"{headline}：联网资料显示「{name}」要求 {req_text}；"
                        f"对照本机硬件结论为 {headline}。")
        r["note"] = "配置要求由联网搜索自动提取，仅供参考，请以软件官网最新说明为准。"
    except Exception as exc:  # noqa: BLE001
        r["verdict"] = "unknown"
        r["note"] = f"已检索到资料，但自动评估出错：{exc}。请参考来源链接。"
    return r


if __name__ == "__main__":
    import json
    import sys
    name = sys.argv[1] if len(sys.argv) > 1 else "Blender"
    print(json.dumps(assess(name, {"cpu": {}, "memory": {}, "gpu": [], "storage": []}),
                     ensure_ascii=False, indent=2)[:4000])
