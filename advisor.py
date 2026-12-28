# -*- coding: utf-8 -*-
"""
advisor.py - 操作系统建议引擎 + 软件兼容性判断引擎

输入 hardware.py 采集的硬件字典，输出逐项检查、结论与评分。
判定遵循"必需项不满足即不兼容，推荐项影响评分"的原则。
"""
from __future__ import annotations

import re
from typing import Any


# ============================================================
# 工具
# ============================================================

def _num(v: Any, d: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _ck(label: str, required: str, actual: str, ok: Any,
        level: str = "required") -> dict[str, Any]:
    """构造一条检查记录。ok 为 None 表示无法确认。

    level:
      required    - 硬件能力硬指标，不满足即判不兼容
      recommended - 推荐项，仅影响评分
      setup       - BIOS/UEFI 设置项（如 Secure Boot、TPM），可在固件中开启，
                    属于安装前提醒，不参与兼容性判定与评分
    """
    return {"label": label, "required": required, "actual": actual,
            "ok": (None if ok is None else bool(ok)), "level": level}


def _evaluate(checks: list[dict[str, Any]]) -> tuple[str, int]:
    """根据检查项计算 verdict 与分数。

    返回 verdict: pass / marginal / fail。
    setup 级（BIOS 设置项）不参与判定与评分——它是可开启的设置，不代表硬件不支持。
    """
    req = [c for c in checks if c["level"] == "required"]
    rec = [c for c in checks if c["level"] == "recommended"]
    # setup 级仅作提醒，故意不计入 req/rec
    failed = [c for c in req if c["ok"] is False]
    unknown = [c for c in req if c["ok"] is None]
    if failed:
        return "fail", max(5, 45 - len(failed) * 9)
    if unknown:
        return "marginal", 58
    if rec:
        hit = sum(1 for c in rec if c["ok"])
        ratio = hit / len(rec)
        score = 75 + int(23 * ratio)
        return ("pass" if ratio >= 0.7 else "marginal"), score
    return "pass", 95


def _cpu_gen(cpu_name: str) -> tuple[bool | None, str]:
    """判断 CPU 是否位于 Windows 11 官方支持列表。"""
    n = cpu_name.lower()
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)\s*gen", n)
    if m:
        g = int(m.group(1))
        return g >= 8, f"Intel 第 {g} 代"
    m = re.search(r"i[3579]-(\d{4,5})", n)
    if m:
        model = m.group(1)
        if len(model) >= 5 or model[:2] in ("10", "11", "12", "13", "14", "15"):
            g = int(model[:2])
        else:
            g = int(model[0])
        return g >= 8, f"Intel 第 {g} 代"
    m = re.search(r"ryzen\s*(?:\d\s*)?(\d{4})", n)
    if m:
        model = int(m.group(1))
        return model >= 2000, f"AMD Ryzen {model} 系列"
    m = re.search(r"snapdragon\s*(\d{3,4})", n)
    if m:
        model = int(m.group(1))
        return model >= 850, f"Snapdragon {model}"
    return None, "无法从型号确认代际"


def _dx12_ok(gpus: list[dict[str, Any]]) -> tuple[bool | None, str]:
    if not gpus:
        return False, "未识别到显卡"
    for g in gpus:
        n = g.get("name", "").lower()
        if any(k in n for k in ("arc", "iris", "uhd graphics", "geforce",
                                "rtx", "gtx", "radeon", "quadro", "vega",
                                "rx ", "apple", "adreno", "mali")):
            return True, g.get("name", "")
    return None, "显卡型号较旧，建议核对 DirectX 12 支持"


def _max_disk_gb(hw: dict[str, Any]) -> float:
    return max((_num(d.get("size_gb")) for d in hw.get("storage", [])), default=0.0)


def _resolution_ok(hw: dict[str, Any]) -> tuple[bool | None, str]:
    res = hw.get("display", {}).get("resolution", "")
    m = re.search(r"(\d+)\s*[x×]\s*(\d+)", res)
    if not m:
        return None, res or "未知"
    w, h = int(m.group(1)), int(m.group(2))
    return (w >= 1280 and h >= 720), res


def _os_match(current: str, required: list[str]) -> bool:
    """判断当前系统是否满足软件列出的操作系统要求。"""
    if not required:
        return True
    c = current.lower()
    cur11 = "windows 11" in c
    cur10 = "windows 10" in c
    cur_win = cur11 or cur10 or "windows" in c or "win" in c[:8]
    cur_linux = any(k in c for k in ("linux", "ubuntu", "debian", "fedora", "mint", "arch"))
    cur_mac = "macos" in c or "mac os" in c or "macintosh" in c
    for r in required:
        rl = r.lower()
        if rl in ("any", "*", "all", "所有", "跨平台"):
            return True
        if "windows 11" in rl:
            if cur11:
                return True
        elif "windows 10" in rl:
            if cur10 or cur11:
                return True
        elif "windows" in rl:
            if cur_win:
                return True
        elif "linux" in rl:
            if cur_linux:
                return True
        elif "macos" in rl or "mac os" in rl:
            if cur_mac:
                return True
    return False


# ============================================================
# 操作系统建议
# ============================================================

def _os_win11(hw: dict[str, Any]) -> dict[str, Any]:
    cpu = hw["cpu"]
    gen_ok, gen_desc = _cpu_gen(cpu.get("name", ""))
    dx_ok, dx_desc = _dx12_ok(hw.get("gpu", []))
    res_ok, res_desc = _resolution_ok(hw)
    tpm, tpmv = hw.get("tpm"), hw.get("tpm_version") or ""
    tpm_ok = True if (tpm is True and "2.0" in tpmv) else (None if tpm is None else False)
    sb = hw.get("secure_boot")
    fw = hw.get("firmware_mode", "")

    checks = [
        _ck("CPU 在支持列表内", "Intel 8代+ / AMD Ryzen 2000+",
            gen_desc, gen_ok),
        _ck("CPU 核心与频率", "≥2 核 / ≥1GHz",
            f"{cpu.get('cores')} 核 / {cpu.get('mhz')}MHz",
            _num(cpu.get("cores")) >= 2 and _num(cpu.get("mhz")) >= 1000),
        _ck("64 位处理器", "x64 / ARM64", cpu.get("arch", ""),
            "64" in str(cpu.get("arch", "")) or "ARM" in str(cpu.get("arch", "")).upper()),
        _ck("内存", "≥4 GB", f"{hw['memory'].get('total_gb')} GB",
            _num(hw["memory"].get("total_gb")) >= 4),
        _ck("存储空间", "≥64 GB", f"{_max_disk_gb(hw)} GB",
            _max_disk_gb(hw) >= 64),
        _ck("固件为 UEFI", "UEFI", fw,
            True if "UEFI" in fw else (None if fw == "Unknown" else False)),
        _ck("安全启动", "安装前开启",
            {True: "已启用", False: "未启用（可在 BIOS 开启）", None: "未知"}[sb], sb, "setup"),
        _ck("TPM 2.0", "安装前开启",
            ("已检测到 " + tpmv) if tpm else ("未检测到（可在 BIOS 开启）" if tpm is False else "未知"),
            tpm_ok, "setup"),
        _ck("显卡支持 DirectX 12", "DX12 / WDDM 2.0", dx_desc, dx_ok),
        _ck("显示器", "≥720p", res_desc, res_ok, "recommended"),
    ]
    verdict, score = _evaluate(checks)
    notes = []
    if tpm is False:
        notes.append("需在 BIOS/UEFI 中开启 Intel PTT 或 AMD fTPM")
    if sb is False:
        notes.append("需在 BIOS/UEFI 中开启 Secure Boot")
    if gen_ok is False:
        notes.append("CPU 不在微软支持列表，常规升级不可用；可评估 ESU 或换机")
    return _os_result("win11", "Windows 11", "Windows", checks, verdict, score, notes)


def _os_win10(hw: dict[str, Any]) -> dict[str, Any]:
    cpu = hw["cpu"]
    checks = [
        _ck("CPU 核心与频率", "≥1 GHz / ≥2 核",
            f"{cpu.get('cores')} 核 / {cpu.get('mhz')}MHz",
            _num(cpu.get("cores")) >= 2 and _num(cpu.get("mhz")) >= 1000),
        _ck("内存", "≥2 GB（64位）", f"{hw['memory'].get('total_gb')} GB",
            _num(hw["memory"].get("total_gb")) >= 2),
        _ck("存储空间", "≥32 GB", f"{_max_disk_gb(hw)} GB",
            _max_disk_gb(hw) >= 32),
        _ck("显卡支持 DirectX 9", "DX9 / WDDM 1.0",
            ", ".join(g.get("name", "") for g in hw.get("gpu", [])) or "未识别",
            bool(hw.get("gpu"))),
    ]
    hw_verdict, score = _evaluate(checks)  # verdict 只反映硬件能力
    notes = ["微软已于 2025-10-14 结束 Windows 10 支持；ESU 最长延至 2027-10-12，长期使用建议升级 Windows 11。"]
    # 安装建议独立于硬件能力：硬件够但官方已停止支持 → eol（不建议新装）
    advice = "eol" if hw_verdict == "pass" else hw_verdict
    return _os_result("win10", "Windows 10（已停止支持）", "Windows",
                      checks, hw_verdict, score, notes, advice)


def _linux_os(os_id: str, name: str, ram: float, cores: int, disk: float,
              note: str = "") -> dict[str, Any]:
    def build(hw):
        checks = [
            _ck("CPU 核心", f"≥{cores} 核", f"{hw['cpu'].get('cores')} 核",
                _num(hw["cpu"].get("cores")) >= cores),
            _ck("内存", f"≥{ram} GB", f"{hw['memory'].get('total_gb')} GB",
                _num(hw["memory"].get("total_gb")) >= ram),
            _ck("存储空间", f"≥{disk} GB", f"{_max_disk_gb(hw)} GB",
                _max_disk_gb(hw) >= disk),
        ]
        verdict, score = _evaluate(checks)
        return _os_result(os_id, name, "Linux", checks, verdict, score,
                          [note] if note else [])
    return build


_LINUX_OS = [
    _linux_os("ubuntu", "Ubuntu 24.04 LTS", 4, 2, 25, "长期支持版本，生态最全，适合日常与开发。"),
    _linux_os("mint", "Linux Mint", 2, 2, 20, "对 Windows 用户最友好，老机器也能流畅运行。"),
    _linux_os("debian", "Debian 12", 2, 1, 10, "稳定、轻量，服务器与旧设备首选。"),
    _linux_os("fedora", "Fedora", 4, 2, 40, "新特性最激进，适合追新与开发者。"),
    _linux_os("lubuntu", "Lubuntu / 轻量发行版", 2, 1, 15, "面向老旧或低配电脑，LXQt 桌面占用极低。"),
]


def _os_macos(hw: dict[str, Any]) -> dict[str, Any]:
    if hw.get("platform") != "macos":
        checks = [_ck("苹果硬件", "仅 Apple Mac", f"当前为 {hw.get('platform')}", False)]
        return _os_result("macos", "macOS", "macOS", checks, "fail", 5,
                          ["macOS 仅可合法安装于苹果公司硬件。"])
    checks = [
        _ck("苹果硬件", "Mac 设备", hw.get("motherboard", {}).get("model", "Mac"), True),
        _ck("内存", "≥8 GB（建议）", f"{hw['memory'].get('total_gb')} GB",
            _num(hw["memory"].get("total_gb")) >= 8, "recommended"),
    ]
    verdict, score = _evaluate(checks)
    return _os_result("macos", "macOS", "macOS", checks, verdict, score,
                      ["可安装版本取决于具体机型年份，请以 Apple 官方支持列表为准。"])


def _os_result(os_id: str, name: str, category: str, checks: list[dict[str, Any]],
               verdict: str, score: int, notes: list[str],
               advice: str | None = None) -> dict[str, Any]:
    """verdict = 纯硬件能力结论；advice = 综合安装建议（含官方支持政策）。

    无政策限制的系统 advice 默认等于 verdict；官方停止支持的系统用 advice 单独表达，
    这样"硬件能力"与"是否建议安装"两个维度互不污染、各自成立。
    """
    return {"id": os_id, "name": name, "category": category, "verdict": verdict,
            "advice": advice or verdict, "score": int(score), "checks": checks, "notes": notes}


def advise_os(hw: dict[str, Any]) -> list[dict[str, Any]]:
    """返回所有操作系统的评估列表，按分数降序。"""
    results = [_os_win11(hw), _os_win10(hw)]
    results += [fn(hw) for fn in _LINUX_OS]
    results.append(_os_macos(hw))
    results.sort(key=lambda r: r["score"], reverse=True)
    return results


# ============================================================
# 软件兼容性
# ============================================================

def _is_discrete_gpu(g: dict[str, Any]) -> bool:
    """区分独立显卡与集成/核显，避免把核显当独显给出乐观结论。"""
    n = str(g.get("name", "")).lower()
    if any(k in n for k in ("iris", "uhd", "hd graphics", "vega", "radeon graphics",
                            "apple", "adreno", "mali")):
        return False
    return any(k in n for k in ("geforce", "rtx", "gtx", "quadro", "nvidia",
                                "radeon rx", "rx ", "arc a", "arc b", "firepro"))


def _software_evaluate(checks: list[dict[str, Any]]) -> tuple[str, int, float]:
    """软件判定只以「最低要求」定兼容性，推荐项只影响体验分级。

    verdict:
      fail     - 不满足最低要求（硬性门槛未过）
      unknown  - 有最低要求无法自动确认
      baseline - 满足全部最低要求，但部分推荐项未达
      pass     - 最低要求与推荐项均满足
    """
    req = [c for c in checks if c["level"] == "required"]
    rec = [c for c in checks if c["level"] == "recommended"]
    failed = [c for c in req if c["ok"] is False]
    unknown = [c for c in req if c["ok"] is None]
    if failed:
        return "fail", max(5, 45 - len(failed) * 9), 0.0
    if unknown:
        return "unknown", 58, 0.0
    ratio = (sum(1 for c in rec if c["ok"]) / len(rec)) if rec else 1.0
    verdict = "pass" if ratio >= 1.0 else "baseline"
    return verdict, 88 + int(12 * ratio), ratio


def _gap_text(c: dict[str, Any]) -> str:
    req = str(c["required"])
    if any(ch.isdigit() for ch in req):
        return f"{c['label']} {req}（当前 {c['actual']}）"
    return f"{c['label']}：{c['actual']}"


def _tiers(soft: dict[str, Any], checks: list[dict[str, Any]]) -> dict[str, str]:
    """生成「流畅 / 可用 / 吃力」三档版本与场景参考。

    优先使用软件库里人工核定的 tiers；没有时按实测与推荐项差距生成通用说明，
    不臆造具体版本号。
    """
    custom = soft.get("tiers")
    if isinstance(custom, dict) and all(custom.get(k) for k in ("good", "usable", "heavy")):
        return {k: str(custom[k]) for k in ("good", "usable", "heavy")}
    gaps = [c for c in checks if c["level"] == "recommended" and c["ok"] is False]
    gap_text = "、".join(_gap_text(c) for c in gaps)
    if gap_text:
        return {
            "good": "满足最低与推荐配置，常规版本与日常使用可以流畅运行。",
            "usable": f"满足官方最低要求，基础功能可正常安装使用；距推荐配置还差 {gap_text}，多任务或大项目时速度会慢一些。",
            "heavy": f"处理大型文件、同时运行多个程序，或安装对资源要求更高的新版本时可能吃力；建议先补齐 {gap_text} 再上高负载场景。",
        }
    return {
        "good": "最低要求与推荐配置均满足，常规版本与较重的任务都能较从容地运行。",
        "usable": "当前配置已覆盖常用场景，可直接安装使用。",
        "heavy": "若继续叠加超大型项目、虚拟机或本地大模型等重负载，仍建议按软件官网最新推荐配置评估。",
    }


def check_software(hw: dict[str, Any], soft: dict[str, Any]) -> dict[str, Any]:
    """对单款软件做兼容性判断：最低要求管能不能装，推荐配置管体验分档。"""
    minimum = soft.get("min") or {}
    recommended = soft.get("recommended") or {}
    checks: list[dict[str, Any]] = []

    # 操作系统
    os_list = minimum.get("os", [])
    checks.append(_ck("操作系统", "/".join(os_list) or "不限",
                      hw.get("os", {}).get("name", "未知"),
                      _os_match(hw.get("os", {}).get("name", ""), os_list)))

    cpu = hw.get("cpu", {})
    need_cores = _num(minimum.get("cpu_cores"))
    if need_cores:
        checks.append(_ck("CPU 核心", f"≥{int(need_cores)} 核",
                          f"{cpu.get('cores')} 核",
                          _num(cpu.get("cores")) >= need_cores))
    need_ghz = _num(minimum.get("cpu_ghz"))
    if need_ghz:
        checks.append(_ck("CPU 频率", f"≥{need_ghz:g} GHz",
                          f"{_num(cpu.get('mhz'))/1000:.2f} GHz",
                          _num(cpu.get("mhz")) / 1000 >= need_ghz))

    ram = _num(hw.get("memory", {}).get("total_gb"))
    need_ram = _num(minimum.get("ram_gb"))
    if need_ram:
        # 标称容量与系统实际可用值存在少量差异（如 16GB 显示 15.8GB），留 3% 容差
        checks.append(_ck("内存", f"≥{need_ram:g} GB", f"{ram:g} GB",
                          ram >= need_ram * 0.97))

    gpus = hw.get("gpu", [])
    best_vram = max((_num(g.get("vram_gb")) for g in gpus), default=0.0)
    need_vram = _num(minimum.get("vram_gb"))
    gpu_required = bool(minimum.get("gpu_required"))
    has_discrete = any(_is_discrete_gpu(g) for g in gpus)
    if gpu_required or need_vram:
        checks.append(_ck("显卡", "需要",
                          ", ".join(g.get("name", "") for g in gpus) or "未识别",
                          bool(gpus)))
        if need_vram:
            checks.append(_ck("显存", f"≥{need_vram:g} GB", f"{best_vram:g} GB",
                              best_vram >= need_vram))
        # 独显属于推荐项：核显也能装、能跑基础功能，但大项目/新版会吃力
        checks.append(_ck("独立显卡（大项目/新版）", "建议配备",
                          "已配备独立显卡" if has_discrete else "检测到集成显卡",
                          has_discrete, "recommended"))

    disk = _max_disk_gb(hw)
    need_disk = _num(minimum.get("storage_gb"))
    if need_disk:
        checks.append(_ck("存储空间", f"≥{need_disk:g} GB", f"{disk:g} GB", disk >= need_disk))

    if minimum.get("ssd"):
        is_ssd = any("ssd" in str(d.get("media", "")).lower()
                     or "solid" in str(d.get("media", "")).lower()
                     for d in hw.get("storage", []))
        checks.append(_ck("固态硬盘", "建议 SSD",
                          "/".join(str(d.get("media", "")) for d in hw.get("storage", [])) or "未知",
                          is_ssd, "recommended"))

    # 推荐项
    rec_ram = _num(recommended.get("ram_gb"))
    if rec_ram:
        checks.append(_ck("推荐内存", f"≥{rec_ram:g} GB", f"{ram:g} GB",
                          ram >= rec_ram * 0.97, "recommended"))
    rec_cores = _num(recommended.get("cpu_cores"))
    if rec_cores:
        checks.append(_ck("推荐 CPU 核心", f"≥{int(rec_cores)} 核",
                          f"{cpu.get('cores')} 核",
                          _num(cpu.get("cores")) >= rec_cores, "recommended"))
    rec_vram = _num(recommended.get("vram_gb"))
    if rec_vram:
        checks.append(_ck("推荐显存", f"≥{rec_vram:g} GB", f"{best_vram:g} GB",
                          best_vram >= rec_vram, "recommended"))

    verdict, score, _ = _software_evaluate(checks)
    notes = list(soft.get("notes", []))
    if gpu_required and not has_discrete and gpus:
        notes.append("检测到集成显卡，显存为共享内存；基础功能可运行，但大画布、AI 或 3D 类任务建议配备独立显卡。")
    rec_gaps = [_gap_text(c) for c in checks
                if c["level"] == "recommended" and c["ok"] is False]
    return {
        "id": soft.get("id", ""), "name": soft.get("name", ""),
        "category": soft.get("category", "其他"), "verdict": verdict,
        "score": int(score), "checks": checks, "notes": notes,
        "tiers": _tiers(soft, checks), "rec_gaps": rec_gaps,
    }


def check_all_software(hw: dict[str, Any], software: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results = [check_software(hw, s) for s in software]
    order = {"pass": 0, "baseline": 1, "marginal": 2, "fail": 3, "unknown": 4}
    results.sort(key=lambda r: (order.get(r["verdict"], 5), -r["score"]))
    return results


# ============================================================
# 按需查询（问答引擎调用）
# ============================================================

# 系统目录：id -> (显示名, 类别, 评估函数)
OS_CATALOG: dict[str, tuple[str, str, Any]] = {
    "win11": ("Windows 11", "Windows", _os_win11),
    "win10": ("Windows 10（已停止支持）", "Windows", _os_win10),
    "ubuntu": ("Ubuntu 24.04 LTS", "Linux", _LINUX_OS[0]),
    "mint": ("Linux Mint", "Linux", _LINUX_OS[1]),
    "debian": ("Debian 12", "Linux", _LINUX_OS[2]),
    "fedora": ("Fedora", "Linux", _LINUX_OS[3]),
    "lubuntu": ("Lubuntu / 轻量发行版", "Linux", _LINUX_OS[4]),
    "macos": ("macOS", "macOS", _os_macos),
}

# 默认展示的系统：仅 Windows 系列
DEFAULT_OS_IDS = ["win11", "win10"]


def advise_default_os(hw: dict[str, Any]) -> list[dict[str, Any]]:
    """默认系统建议：仅 Windows 系列。"""
    return [OS_CATALOG[i][2](hw) for i in DEFAULT_OS_IDS]


def advise_os_by_id(hw: dict[str, Any], os_id: str) -> dict[str, Any] | None:
    """按 ID 查询单个系统评估。"""
    item = OS_CATALOG.get(os_id)
    return item[2](hw) if item else None


def find_software(db_software: list[dict[str, Any]], keyword: str) -> list[dict[str, Any]]:
    """在软件库中按名称/分类模糊查找。"""
    kw = keyword.strip().lower()
    if not kw:
        return []
    scored = []
    for s in db_software:
        name = s.get("name", "").lower()
        cat = s.get("category", "").lower()
        sid = s.get("id", "").lower()
        score = 0
        if name == kw or sid == kw:
            score = 100
        elif kw in name:
            score = 80 - len(name) + len(kw)
        elif kw in sid:
            score = 70
        elif kw in cat:
            score = 30
        if score > 0:
            scored.append((score, s))
    scored.sort(key=lambda x: -x[0])
    return [s for _, s in scored]
