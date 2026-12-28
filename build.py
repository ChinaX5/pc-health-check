# -*- coding: utf-8 -*-
"""
build.py - 把整个应用打包成单个自包含的 Python 文件

生成的「电脑配置检测与兼容性助手.py」内嵌了界面与软件库，拷到任意装有 Python 3 的
电脑即可运行，无需附带其他文件。也可进一步用 PyInstaller 生成独立 exe。

关键：每个源模块在独立命名空间中 exec 并注册到 sys.modules，模块间的
import（import hardware / advisor / qa）因此能正常解析，避免合并到同一
命名空间后点号调用（hardware.detect()）找不到模块对象的问题。

用法: python build.py
"""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent
# 按依赖顺序：被依赖的在前
MODULES = ["hardware.py", "advisor.py", "perf.py", "qa.py", "websearch.py", "updatecheck.py", "app.py"]

# 单文件顶层显式 import 所有标准库依赖，确保 PyInstaller 静态分析能收集到
# （exec 字符串里的 import 对打包器不可见，必须在此声明）
TOP_IMPORTS = """import sys as _sys
import types as _types
import __future__
import json, os, platform, re, subprocess, threading, time, webbrowser
import html, socket, urllib.parse, urllib.request
from datetime import datetime
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from typing import Any
"""


def _strip_main(src: str) -> str:
    """去掉模块末尾的 __main__ 入口（由单文件统一调度）。"""
    import re
    return re.split(r"\n\s*if __name__ == ['\"]__main__['\"]\s*:", src)[0].rstrip()


def main() -> None:
    html = (BASE / "index.html").read_text(encoding="utf-8")
    db_json = (BASE / "software_db.json").read_text(encoding="utf-8")

    parts: list[str] = []
    parts.append("#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n")
    parts.append('"""\n电脑配置检测与兼容性助手 - 单文件版\n硬件检测 · 系统建议 · 软件适配（问答式）\n'
                 '生成自 build.py，请勿手动编辑。运行: python 电脑配置检测与兼容性助手.py\n"""\n')
    parts.append(TOP_IMPORTS + "\n")

    # 1) 把每个模块的源码作为字符串常量嵌入
    for module in MODULES:
        src = _strip_main((BASE / module).read_text(encoding="utf-8"))
        stem = module[:-3]
        parts.append(f"_{stem}_src = {src!r}\n\n")

    # 2) 安装器：每个模块在独立 ModuleType 中 exec，并注册到 sys.modules
    parts.append('''
def _install(_name: str, _src: str):
    _m = _types.ModuleType(_name)
    _m.__file__ = _name + ".py"
    _sys.modules[_name] = _m
    exec(compile(_src, _name + ".py", "exec"), _m.__dict__)
    return _m

''')
    parts.append("_hardware = _install('hardware', _hardware_src)\n")
    parts.append("_advisor = _install('advisor', _advisor_src)\n")
    parts.append("_perf = _install('perf', _perf_src)\n")
    parts.append("_qa = _install('qa', _qa_src)\n")
    parts.append("_websearch = _install('websearch', _websearch_src)\n")
    parts.append("_updatecheck = _install('updatecheck', _updatecheck_src)\n")
    parts.append("_app = _install('app', _app_src)\n\n")

    # 3) 注入内嵌资源到 app 模块（覆盖其模块级变量），再启动
    parts.append("# " + "=" * 20 + " 内嵌资源 " + "=" * 20 + "\n")
    parts.append("_app.EMBEDDED_HTML = " + repr(html) + "\n")
    parts.append("_app.EMBEDDED_DB_JSON = " + repr(db_json) + "\n\n")
    parts.append("if __name__ == '__main__':\n    _app.main()\n")

    combined = "".join(parts)
    out = BASE / "电脑配置检测与兼容性助手.py"
    out.write_text(combined, encoding="utf-8")
    print(f"已生成: {out} ({out.stat().st_size / 1024:.1f} KB)")
    # 生成后自检：编译 + 导入 + 关键函数可执行
    import importlib.util
    spec = importlib.util.spec_from_file_location("_pchealth_check", out)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert hasattr(mod, "_hardware") and hasattr(mod._hardware, "detect"), "hardware 模块未正确安装"
    assert hasattr(mod, "_app") and hasattr(mod._app, "main"), "app 模块未正确安装"
    assert mod._app.EMBEDDED_HTML and mod._app.EMBEDDED_DB_JSON, "内嵌资源未注入"
    hw = mod._hardware.detect()
    assert hw.get("cpu", {}).get("name"), "hardware.detect() 未返回 CPU 信息"
    print(f"自检通过: CPU={hw['cpu']['name'][:40]} | "
          f"软件数={len(__import__('json').loads(mod._app.EMBEDDED_DB_JSON)['software'])}")


if __name__ == "__main__":
    main()
