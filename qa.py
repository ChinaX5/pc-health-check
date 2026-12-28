# -*- coding: utf-8 -*-
"""
qa.py - 自然语言问答引擎

把用户的问题（如"能装Win11吗""PS能用吗""能装Linux吗"）解析为意图，
调用 advisor 完成评估，并生成中文口语化反馈。
"""
from __future__ import annotations

import re
from typing import Any

import advisor

# ============================================================
# 别名表
# ============================================================

OS_ALIASES: dict[str, str] = {
    "win11": "win11", "windows11": "win11", "windows 11": "win11",
    "win 11": "win11", "windows11专业版": "win11", "微软11": "win11",
    "win10": "win10", "windows10": "win10", "windows 10": "win10",
    "win 10": "win10", "微软10": "win10",
    "windows": "win11", "微软系统": "win11", "windows系统": "win11",
    "ubuntu": "ubuntu", "乌班图": "ubuntu", "乌班兔": "ubuntu",
    "mint": "mint", "linuxmint": "mint", "linux mint": "mint", "薄荷": "mint",
    "debian": "debian", "德班": "debian",
    "fedora": "fedora", "费多拉": "fedora",
    "lubuntu": "lubuntu", "轻量linux": "lubuntu",
    "linux": "linux",  # 泛指，后续展开推荐
    "macos": "macos", "mac os": "macos", "macosx": "macos",
    "mac": "macos", "苹果系统": "macos", "mac系统": "macos", "黑苹果": "macos",
}

SOFTWARE_ALIASES: dict[str, str] = {
    "ai绘图": "sdwebui", "ai 绘图": "sdwebui", "ai绘画": "sdwebui",
    "ps": "photoshop", "photoshop": "photoshop", "图片处理": "photoshop",
    "pr": "premiere", "premiere": "premiere", "剪辑": "premiere", "视频剪辑": "premiere",
    "ai": "illustrator", "illustrator": "illustrator",
    "cad": "autocad", "autocad": "autocad", "auto cad": "autocad",
    "autocad2026": "autocad", "autocad2025": "autocad", "autocad2024": "autocad",
    "计算机辅助设计": "autocad", "绘图cad": "autocad",
    "微信": "wechat", "weixin": "wechat", "wechat": "wechat",
    "钉钉": "dingtalk", "腾讯会议": "tmeet", "会议软件": "tmeet",
    "office": "office", "office365": "office", "microsoft365": "office", "m365": "office",
    "办公软件": "office", "wps": "wps", "word": "office", "excel": "office",
    "chrome": "chrome", "谷歌浏览器": "chrome", "浏览器": "chrome",
    "edge": "edge", "火狐": "firefox", "firefox": "firefox",
    "vscode": "vscode", "vs code": "vscode", "代码编辑器": "vscode",
    "idea": "idea", "intellij": "idea",
    "docker": "docker", "wsl": "wsl2", "wsl2": "wsl2", "子系统": "wsl2",
    "androidstudio": "androidstudio", "安卓开发": "androidstudio",
    "blender": "blender", "3d": "blender",
    "figma": "figma", "ollama": "ollama", "本地大模型": "ollama",
    "lmstudio": "lmstudio", "lm studio": "lmstudio",
    "sd": "sdwebui", "stable diffusion": "sdwebui", "sdwebui": "sdwebui", "ai绘图": "sdwebui",
    "vmware": "vmware", "虚拟机": "vmware", "virtualbox": "virtualbox",
    "steam": "steam", "游戏平台": "steam",
    "qq音乐": "qqmusic", "网易云": "qqmusic", "音乐": "qqmusic",
    "7zip": "7zip", "7-zip": "7zip", "解压": "7zip",
    "notion": "notion", "git": "git", "postman": "postman",
    # 浏览器
    "brave": "brave", "opera": "opera",
    # 办公
    "libreoffice": "libreoffice", "自由办公": "libreoffice",
    "obsidian": "obsidian", "黑曜石": "obsidian",
    "飞书": "飞书", "feishu": "飞书", "lark": "飞书",
    "企业微信": "企业微信", "wecom": "企业微信",
    "石墨": "石墨文档", "acrobat": "acrobat", "pdf": "acrobat",
    # 通讯
    "qq": "qq", "zoom": "zoom", "slack": "slack",
    "discord": "discord", "telegram": "telegram", "电报": "telegram",
    # 开发
    "pycharm": "pycharm", "webstorm": "webstorm",
    "visualstudio": "visualstudio", "vs2022": "visualstudio", "vs": "visualstudio",
    "eclipse": "eclipse", "sublime": "sublime", "sublime text": "sublime",
    "vim": "vim", "neovim": "vim",
    "github desktop": "githubdesktop", "sourcetree": "sourcetree",
    "navicat": "navicat", "dbeaver": "dbeaver",
    "node": "nodejs", "nodejs": "nodejs", "python": "python", "go语言": "go",
    "unity": "unity", "unreal": "unreal", "ue5": "unreal", "虚幻": "unreal",
    "xcode": "xcode",
    # 设计
    "ae": "aftereffects", "after effects": "aftereffects", "特效": "aftereffects",
    "lr": "lightroom", "lightroom": "lightroom",
    "达芬奇": "davinci", "resolve": "davinci", "调色": "davinci",
    "c4d": "cinema4d", "cinema 4d": "cinema4d",
    "maya": "maya", "3dsmax": "3dsmax", "3ds max": "3dsmax",
    "solidworks": "solidworks", "sw": "solidworks",
    "sketchup": "sketchup", "草图大师": "sketchup",
    "coreldraw": "coreldraw", "cdr": "coreldraw",
    "sketch": "sketch", "canva": "canva", "可画": "canva",
    # AI
    "comfyui": "comfyui", "comfy": "comfyui",
    "chatgpt": "chatgpt", "gpt": "chatgpt", "copilot": "copilot",
    # 虚拟机
    "hyperv": "hyperv", "hyper-v": "hyperv", "parallels": "parallels",
    # 娱乐
    "epic": "epic", "epic games": "epic", "wegame": "wegame",
    "剪映": "剪映", "capcut": "剪映", "jianying": "剪映",
    "spotify": "spotify", "vlc": "vlc", "potplayer": "potplayer",
    "obs": "obs", "obs studio": "obs", "直播": "obs", "录屏": "obs",
    "snipaste": "screenshot", "截图": "screenshot",
    # 工具
    "everything": "everything", "notepad++": "notepadpp", "notepad": "notepadpp",
    "bandizip": "bandizip", "qbittorrent": "utorrent", "bt": "utorrent",
    "teamviewer": "teamviewer", "todesk": "toDesk", "向日葵": "toDesk",
    # 安全
    "360": "360", "火绒": "火绒", "defender": "defender", "windows defender": "defender",
    "bitdefender": "bitdefender", "bitwarden": "bitwarden", "密码管理": "bitwarden",
    # 教育科研
    "matlab": "matlab", "spss": "spss", "origin": "origin",
    "ansys": "ansys", "revit": "revit",
}

# ============================================================
# 意图解析
# ============================================================

INSTALL_WORDS = ("装", "安装", "运行", "用", "支持", "能跑", "兼容", "上手", "部署", "可用")
# 明确要求联网/查最新的意图词
ONLINE_WORDS = ("联网", "上网", "最新的", "最新版", "官网", "官方要求", "网上查",
                "查一下", "检索", "实时", "网络核实", "联网核实", "查最新")


def _has_install_intent(text: str) -> bool:
    return any(w in text for w in INSTALL_WORDS)


def _wants_online(text: str) -> bool:
    return any(w in text for w in ONLINE_WORDS)


def _extract_software_name(question: str, db: list[dict[str, Any]]) -> str:
    """从问题中提取软件名：优先库内命中名，否则清洗问法后的残留。"""
    for alias, sid in SOFTWARE_ALIASES.items():
        if _alias_hit(alias, question):
            for s in db:
                if s.get("id") == sid:
                    return s.get("name", alias)
    for s in db:
        name = s.get("name", "").split("/")[0].strip()
        if name and name.lower() in question:
            return name
    clean = re.sub(r"(能|可以|可不可以|能不能|支持|安装|装|运行|用|跑|吗|么|呢|吧|联网|上网|最新|官网|官方|核实|查|检索|实时|\?|？)", "", question)
    # 中文语境去掉所有空格；纯英文保留词间空格以便检索
    if re.search(r"[\u4e00-\u9fff]", clean):
        clean = re.sub(r"\s+", "", clean).strip()
    else:
        clean = re.sub(r"\s+", " ", clean).strip()
    return clean or question.strip()


def _match_os(text: str) -> str | None:
    """从问题中识别系统 ID，优先匹配长别名。"""
    candidates = []
    for alias, osid in OS_ALIASES.items():
        if alias in text:
            candidates.append((len(alias), osid))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def _alias_hit(alias: str, text: str) -> bool:
    """判断别名是否命中文本。纯 ASCII 短别名用单词边界，避免 'pr' 误命中 'pro'。"""
    if alias in text:
        if re.fullmatch(r"[a-z0-9]+", alias) and len(alias) <= 3:
            return bool(re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", text))
        return True
    return False


def _match_software(text: str, db: list[dict[str, Any]]) -> dict[str, Any] | None:
    """从问题中识别软件，优先精确别名，其次库内模糊匹配。"""
    # 1) 别名表：取最长匹配
    hits = []
    for alias, sid in SOFTWARE_ALIASES.items():
        if _alias_hit(alias, text):
            hits.append((len(alias), sid))
    if hits:
        hits.sort(reverse=True)
        sid = hits[0][1]
        for s in db:
            if s.get("id") == sid:
                return s
    # 2) 库内名称/分类匹配
    for s in db:
        name = s.get("name", "").lower()
        if name and name in text:
            return s
    # 3) 去掉问法后的残留做模糊匹配
    clean = re.sub(r"(能|可以|可不可以|能不能|支持|安装|装|运行|用|跑|吗|么|呢|吧|\?|？)", "", text)
    clean = re.sub(r"\s+", "", clean).strip()
    if len(clean) >= 2:
        found = advisor.find_software(db, clean)
        if found:
            return found[0]
    return None


# ============================================================
# 反馈生成
# ============================================================

VERDICT_TEXT = {
    "pass": ("✅ 推荐安装", "最低要求与推荐配置均满足，可以放心安装使用。"),
    "baseline": ("✅ 可安装", "满足官方最低要求，可以安装并正常使用；未达推荐配置的部分，在较新版本或大项目上会慢一些。"),
    "unknown": ("❓ 需核实", "部分最低要求无法自动确认，请对照软件官网说明核实后再安装。"),
    "marginal": ("⚠️ 谨慎安装", "存在需要留意的限制条件，安装前请核对下方说明。"),
    "fail": ("❌ 不满足最低要求", "当前硬件不满足关键要求，安装后很可能无法正常运行。"),
    "eol": ("⚠️ 不建议新装", "硬件满足要求，但官方已停止支持，不建议作为新系统安装。"),
}


def _reason_lines(checks: list[dict[str, Any]], only_failed: bool = False) -> list[str]:
    lines = []
    for c in checks:
        if c["level"] != "required":
            continue
        if only_failed and c["ok"] is not False:
            continue
        if c["ok"] is True and not only_failed:
            continue
        mark = "✓" if c["ok"] is True else ("✕" if c["ok"] is False else "?")
        lines.append(f"{mark} {c['label']}：要求 {c['required']}，当前 {c['actual']}")
    return lines


def _suggestions(checks: list[dict[str, Any]], notes: list[str],
                 verdict: str = "") -> list[str]:
    """针对「最低要求」不满足项给出具体建议；推荐项差距由分档说明承载，不写成警告。"""
    tips: list[str] = []
    label_map = {
        # 安全启动/TPM 是 BIOS 设置项，提醒由 notes 统一提供，避免重复
        "固件为 UEFI": "需将磁盘转换为 GPT 并以 UEFI 模式重新安装系统。",
        "CPU 在支持列表内": "该 CPU 不在官方支持列表，可考虑 ESU 延期方案或更换硬件。",
        "内存": "建议加装内存条至要求容量。",
        "存储空间": "建议清理磁盘或更换更大容量的硬盘。",
        "显存": "该软件最低要求依赖独立显存，建议配置满足显存要求的显卡或改用对显存要求更低的老版本。",
        "显卡": "该软件需要可用显卡，请确认显卡驱动已正常安装。",
        "操作系统": "该软件不支持当前操作系统，请更换系统或选择替代软件。",
    }
    seen = set()
    for c in checks:
        if c["level"] != "required":
            continue
        if c["ok"] is False and c["label"] in label_map and c["label"] not in seen:
            tips.append(label_map[c["label"]])
            seen.add(c["label"])
        elif c["ok"] is None and c["label"] not in seen:
            tips.append(f"{c['label']}未能自动确认（要求 {c['required']}，当前 {c['actual']}），建议对照官网核实。")
            seen.add(c["label"])
    for n in notes:
        if n not in tips:
            tips.append(n)
    return tips


def _format_answer(title: str, result: dict[str, Any], kind: str,
                   hardware: dict[str, Any] | None = None) -> dict[str, Any]:
    verdict = result.get("verdict", "baseline")
    # 系统建议：安装建议(advice)优先于硬件能力(verdict)，避免"硬件满足却说基本可用"
    advice = result.get("advice")
    show_verdict = advice if advice else verdict
    headline, base = VERDICT_TEXT.get(show_verdict, VERDICT_TEXT["baseline"])
    checks = result.get("checks", [])
    notes = result.get("notes", [])
    failed = [c for c in checks if c["level"] == "required" and c["ok"] is False]
    rec_gaps = result.get("rec_gaps", [])
    summary = f"{headline} {title}。{base}"
    if failed:
        names = "、".join(c["label"] for c in failed)
        summary += f" 主要问题：{names}。"
    elif rec_gaps and kind == "software":
        summary += " 未达推荐项：" + "、".join(rec_gaps[:2]) + "（不影响安装，详见下方分档说明）。"
    hardware_lines = _reason_lines(checks, only_failed=True) if failed else []
    passed_lines = []
    if show_verdict in ("pass", "baseline"):
        passed_lines = [f"✓ {c['label']}：{c['actual']}" for c in checks
                        if c["level"] == "required" and c["ok"] is True][:6]
    ans = {
        "kind": kind,
        "title": title,
        "verdict": show_verdict,  # 问答徽章与结论一致用"安装建议"
        "score": result.get("score", 0),
        "summary": summary,
        "blockers": hardware_lines,
        "passed": passed_lines,
        "suggestions": _suggestions(checks, notes, show_verdict),
        "checks": checks,
    }
    if result.get("tiers"):
        ans["tiers"] = result["tiers"]
    if rec_gaps:
        ans["rec_gaps"] = rec_gaps
    return ans


def _hardware_summary(hw: dict[str, Any]) -> dict[str, Any]:
    cpu = hw.get("cpu", {})
    mem = hw.get("memory", {})
    gpus = hw.get("gpu", [])
    disks = hw.get("storage", [])
    gpu_text = "、".join(g.get("name", "") for g in gpus) if gpus else "未识别"
    disk_text = "、".join(
        "{} {}GB".format(d.get("model", ""), d.get("size_gb", ""))
        for d in disks
    ) if disks else "未识别"
    mb = hw.get("motherboard", {})
    mb_text = (mb.get("manufacturer", "") + " " + mb.get("model", "")).strip() or "未知"
    lines = [
        "CPU：{}（{} 核 {} 线程）".format(cpu.get("name", "未知"), cpu.get("cores"), cpu.get("threads")),
        "内存：{} GB".format(mem.get("total_gb")) + (" · {} MHz".format(mem.get("speed_mhz")) if mem.get("speed_mhz") else ""),
        "显卡：" + gpu_text,
        "存储：" + disk_text,
        "主板：" + mb_text,
        "BIOS：{} · 固件 {}".format(hw.get("bios", {}).get("version", "未知"), hw.get("firmware_mode", "未知")),
        "当前系统：" + hw.get("os", {}).get("name", "未知"),
        "安全启动：{} · TPM：{}".format(
            "已开启" if hw.get("secure_boot") else "未开启",
            "已检测到" if hw.get("tpm") else "未检测到"),
    ]
    return {
        "kind": "hardware",
        "title": "当前电脑配置",
        "verdict": "info",
        "score": 0,
        "summary": "这是当前电脑检测到的硬件与系统配置。",
        "blockers": [],
        "passed": lines,
        "suggestions": ["你可以继续问：能装 Win11 吗？能装 Ubuntu 吗？PS 能用吗？"],
        "checks": [],
    }


def _web_answer(web_result: dict[str, Any], question: str) -> dict[str, Any]:
    """把 websearch.assess 的结果转成前端可渲染的回答卡片。"""
    ok = web_result.get("ok", False)
    verdict = web_result.get("verdict", "unknown")
    checks = web_result.get("checks", [])
    sources = web_result.get("sources", [])
    req = web_result.get("requirements", {}).get("min", {})
    evi = web_result.get("evidence", {}) or {}
    os_hint = evi.get("os", [])

    passed: list[str] = []
    blockers: list[str] = []
    for c in checks:
        line = f"{c['label']}：需 {c['required']}，当前 {c['actual']}"
        if c.get("ok") is False:
            blockers.append("✕ " + line)
        elif c.get("ok") is True:
            passed.append("✓ " + line)
        else:
            passed.append("? " + line)

    suggestions = []
    note = web_result.get("note", "")
    if note:
        suggestions.append(note)
    sources_lines = []
    for s in sources[:5]:
        title = (s.get("title") or s.get("url", "")).strip()[:70]
        url = s.get("url", "")
        if url:
            sources_lines.append(f"🔗 {title} — {url}")
    if ok and verdict in ("pass", "baseline", "marginal", "fail"):
        headline = {"pass": "✅ 联网核实：满足推荐配置", "baseline": "✅ 联网核实：满足最低要求",
                    "marginal": "⚠️ 联网核实：基本满足",
                    "fail": "❌ 联网核实：不满足要求"}.get(verdict, "联网核实")
    elif ok:
        headline = "🔍 联网检索结果"
    else:
        headline = "⚠️ 联网检索不可用"

    summary = web_result.get("summary") or ("联网检索未返回有效信息。")
    if os_hint:
        summary += f"（检索显示涉及平台：{'、'.join(os_hint[:6])}）"

    ans = {
        "kind": "web",
        "title": web_result.get("name", question),
        "verdict": verdict,
        "score": web_result.get("score", 0),
        "summary": summary,
        "blockers": blockers,
        "passed": passed + sources_lines,
        "suggestions": suggestions or ["配置要求以软件官网最新说明为准。"],
        "checks": checks,
        "source": "web",
        "searched_at": web_result.get("checked_at", ""),
        "requirements": req,
    }
    if web_result.get("tiers"):
        ans["tiers"] = web_result["tiers"]
    if web_result.get("rec_gaps"):
        ans["rec_gaps"] = web_result["rec_gaps"]
    return ans


def _help_answer() -> dict[str, Any]:
    return {
        "kind": "help",
        "title": "我可以帮你判断",
        "verdict": "info",
        "score": 0,
        "summary": "你可以用自然语言问我关于这台电脑的问题。",
        "blockers": [],
        "passed": [
            "系统：这台电脑能装 Windows 11 吗？能装 Ubuntu 吗？能装 macOS 吗？",
            "软件：能装微信吗？PS 能用吗？Docker 跑得动吗？",
            "硬件：这台电脑什么配置？",
        ],
        "suggestions": ['问题里带上软件名或系统名就行，比如「能装 Win10 吗？」'],
        "checks": [],
    }


# ============================================================
# 主入口
# ============================================================

_WEB_VERIFY_WORDS = ("联网", "上网", "网上查", "官网", "官方", "最新要求", "查最新",
                     "实时", "网络搜索", "检索一下", "查一下网上")


def answer(question: str, hardware: dict[str, Any],
           db_software: list[dict[str, Any]],
           web_lookup=None) -> dict[str, Any]:
    """解析问题并给出针对性回答。

    web_lookup: 可选回调 fn(name, hardware) -> websearch.assess 结果。
                仅在"明确要求联网核实"或"软件不在内置库"时调用。
    """
    raw = (question or "").strip()
    q = raw.lower()
    if not q:
        return _help_answer()

    want_web = any(w in q for w in _WEB_VERIFY_WORDS)

    def do_web(name: str) -> dict[str, Any] | None:
        if web_lookup is None:
            return None
        try:
            return web_lookup(name, hardware)
        except Exception:  # noqa: BLE001
            return None

    # 1) 硬件总览类问题（不包含具体软件/系统名）
    if re.search(r"(什么配置|硬件配置|配置怎么样|什么硬件|config|配置单|电脑配置)", q):
        return _hardware_summary(hardware)

    # 2) 系统问题（先于软件判断，避免"Windows上的PS"误判；但含软件名时仍优先软件）
    soft = _match_software(q, db_software)

    # 明确要求联网：优先对识别出的软件联网核实
    if want_web and soft:
        wr = do_web(soft.get("name", "")) or do_web(_extract_software_name(q, db_software))
        if wr:
            return _web_answer(wr, raw)

    if soft:
        result = advisor.check_software(hardware, soft)
        ans = _format_answer(soft.get("name", "该软件"), result, "software", hardware)
        # 库内软件若用户要求联网，附上联网结果提示（不覆盖内置判断）
        if want_web:
            wr = do_web(soft.get("name", ""))
            if wr:
                ans["web_note"] = wr.get("summary", "")
                ans["sources"] = wr.get("sources", [])[:5]
        return ans

    # 3) 系统问题
    osid = _match_os(q)
    if osid:
        if osid == "linux":
            results = [advisor.advise_os_by_id(hardware, i)
                       for i in ("ubuntu", "mint", "debian", "fedora", "lubuntu")]
            usable = [r for r in results if r and r["verdict"] != "fail"]
            best = max(usable or results, key=lambda r: r["score"])
            return _format_answer(best["name"] + " 等 Linux 发行版", best, "os", hardware)
        result = advisor.advise_os_by_id(hardware, osid)
        if result:
            return _format_answer(result["name"], result, "os", hardware)

    # 4) 疑似软件问题但库里没有：自动联网兜底
    if _has_install_intent(q):
        name = _extract_software_name(q, db_software)
        # 排除系统名被误当软件
        if name and len(name) >= 2 and not _match_os(name) and name not in ("电脑", "系统", "这个", "那个"):
            wr = do_web(name)
            if wr:
                ans = _web_answer(wr, raw)
                ans["auto_web"] = True
                return ans

    # 5) 无法识别
    help_ans = _help_answer()
    if want_web:
        help_ans["suggestions"] = ["联网核实请写明软件名，例如「联网查 Pr 最新系统要求」"]
    return help_ans
