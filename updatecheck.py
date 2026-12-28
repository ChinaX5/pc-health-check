# -*- coding: utf-8 -*-
"""
updatecheck.py - 静默检查是否有新版本（仅使用 Python 标准库）

设计原则：
- 完全后台、非阻塞：网络不可用时静默失败，绝不影响本地检测与问答。
- 双数据源：GitHub Releases API 为主，GitHub Pages 的 version.json 为备。
- 服务端缓存 6 小时，避免反复打开本地程序时频繁请求。
"""
from __future__ import annotations

import json
import re
import time
import urllib.request
from typing import Any

CURRENT_VERSION = "2.3.0"
REPO = "ChinaX5/pc-health-check"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGES_URL = "https://ChinaX5.github.io/pc-health-check/version.json"
RELEASE_URL = f"https://github.com/{REPO}/releases/latest"
CACHE_TTL = 6 * 3600

_cache: dict[str, Any] = {"at": 0.0, "data": None}


def _ver_tuple(v: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", str(v or ""))
    return tuple(int(x) for x in nums[:3]) or (0,)


def _fetch(url: str, timeout: int = 4) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PcHealthCheck-UpdateCheck",
                 "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(200_000)
    return json.loads(raw.decode("utf-8", "replace"))


def check(force: bool = False) -> dict[str, Any]:
    """返回 {ok, current, latest, available, url, name, published_at, reason}。"""
    now = time.time()
    if not force and _cache["data"] is not None and now - _cache["at"] < CACHE_TTL:
        return _cache["data"]

    result: dict[str, Any] = {
        "ok": False, "current": CURRENT_VERSION, "latest": "",
        "available": False, "url": RELEASE_URL,
        "name": "", "published_at": "", "reason": "",
    }
    errors: list[str] = []
    for url in (API_URL, PAGES_URL):
        try:
            data = _fetch(url)
            tag = str(data.get("tag_name") or data.get("version") or "")
            latest = tag.lstrip("vV").strip()
            if not latest:
                continue
            result["ok"] = True
            result["latest"] = latest
            result["name"] = str(data.get("name") or "")
            result["published_at"] = str(data.get("published_at") or "")
            result["url"] = str(data.get("html_url") or data.get("url") or RELEASE_URL)
            result["available"] = _ver_tuple(latest) > _ver_tuple(CURRENT_VERSION)
            break
        except Exception as exc:  # noqa: BLE001
            errors.append(type(exc).__name__)
    if not result["ok"]:
        result["reason"] = ",".join(errors[:2])

    _cache["data"] = result
    _cache["at"] = now
    return result


if __name__ == "__main__":
    print(json.dumps(check(force=True), ensure_ascii=False, indent=2))
