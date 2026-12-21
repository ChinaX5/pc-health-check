"""
perf.py - 基于硬件规格的性能估算评分（纯标准库，零依赖）

设计原则：
- 只依据已采集到的硬件规格算分，不实测、不联网、不臆造。
- 解析失败时用保守默认并标注「参考」，绝不虚报高档次。
- 输出综合分（0-100）+ 分项分（CPU/内存/存储/显卡）+ 等级 + 说明。

评分权重：CPU 40% · 内存 20% · 存储 20% · 显卡 20%
"""
from __future__ import annotations

import re
from typing import Any


def _clamp(v: float, lo: float = 0.0, hi: float = 100.0) -> int:
    return int(max(lo, min(hi, round(v))))


def _parse_cpu(cpu: dict[str, Any]) -> tuple[int, str]:
    """返回 (cpu 规格分, 解析出的档位说明)。"""
    name = str(cpu.get("name") or "")
    cores = int(cpu.get("cores") or 0)
    threads = int(cpu.get("threads") or 0)
    mhz = int(cpu.get("mhz") or 0)
    vendor = str(cpu.get("manufacturer") or "").upper()
    # 去掉商标符号 (R) (TM) (C) 等，避免 "Core(TM) i7" 匹配失败
    clean = re.sub(r"\((?:R|TM|C)\)", "", name, flags=re.I)
    low = clean.lower()

    # 基础分：按品牌/系列档次
    base = 30.0
    tier = "未知处理器"
    gen = 0

    # ---- Intel ----
    m_ultra = re.search(r"core\s*ultra\s*(\d+)", low)
    m_gen = re.search(r"(\d+)(?:st|nd|rd|th)\s*gen", low)
    m_i = re.search(r"\bcore\s*(i[3579])\b", low)
    if m_ultra:
        num = int(m_ultra.group(1))  # 5 / 7 / 9
        base = {5: 70, 7: 82, 9: 92}.get(num, 70)
        tier = f"酷睿 Ultra {num}"
        gen = 1  # 现代架构
    elif m_i:
        model = m_i.group(1)
        imap = {"i3": 42, "i5": 62, "i7": 78, "i9": 90}
        base = imap.get(model, 42)
        tier = f"酷睿 {model.upper()}"
        if m_gen:
            gen = int(m_gen.group(1))
            tier += f" 第{gen}代"
            # 代数增量：每代约 +1.2，封顶 +24
            base += min(gen, 20) * 1.2
    elif "celeron" in low:
        base, tier = 18, "赛扬"
    elif "pentium" in low:
        base, tier = 24, "奔腾"
    elif "xeon" in low:
        base, tier = 80, "至强 Xeon"
    elif "atom" in low:
        base, tier = 15, "凌动 Atom"

    # ---- AMD ----
    m_ryzen = re.search(r"ryzen\s*(\d)\s*(\d{4})", low)
    m_ryzen_s = re.search(r"ryzen\s*[3579]", low)
    if m_ryzen:
        tier_num = int(m_ryzen.group(1))  # 3/5/7/9
        model = int(m_ryzen.group(2))     # 如 5600 / 7800
        amap = {3: 40, 5: 62, 7: 78, 9: 90}
        base = amap.get(tier_num, 40)
        gen_hint = model // 1000  # 5=5000系, 7=7000系, 8=8000系
        base += max(0, gen_hint - 3) * 4
        tier = f"锐龙 {tier_num} ({model})"
    elif m_ryzen_s:
        tier_num = int(re.search(r"ryzen\s*([3579])", low).group(1))
        base = {3: 40, 5: 62, 7: 78, 9: 88}.get(tier_num, 40)
        tier = f"锐龙 {tier_num}"
    elif "athlon" in low:
        base, tier = 22, "速龙 Athlon"
    elif "fx-" in low:
        base, tier = 34, "FX"

    # Apple 自研（macOS 上 name 可能是 Apple M1/M2/M3）
    m_apple = re.search(r"\bapple\s*m([1-9])", low) or re.search(r"\bm([1-9])\s*(?:pro|max|ultra)?\b", low)
    if m_apple and not m_i and not m_ryzen:
        num = int(m_apple.group(1))
        base = {1: 72, 2: 82, 3: 92, 4: 96}.get(num, 72)
        tier = f"Apple M{num}"

    # 核心/线程微调（相对基础分的温和修正）
    if cores >= 16:
        base += 8
    elif cores >= 12:
        base += 6
    elif cores >= 8:
        base += 4
    elif cores >= 6:
        base += 2
    elif cores <= 2:
        base -= 10
    if threads >= cores * 2 and cores > 0:
        base += 2

    # 主频微调（仅在 1-6GHz 合理区间内）
    if 1000 <= mhz <= 6000:
        base += (mhz - 2500) / 1000 * 1.5

    return _clamp(base), tier


def _score_memory(mem: dict[str, Any]) -> tuple[int, str]:
    total = float(mem.get("total_gb") or 0)
    speed = int(mem.get("speed_mhz") or 0)
    # 容量为主：4GB=35, 8=55, 16=78, 32=92, 64+=100
    if total >= 64:
        s = 100
    elif total >= 32:
        s = 92
    elif total >= 16:
        s = 78
    elif total >= 8:
        s = 55
    elif total >= 4:
        s = 35
    else:
        s = 15
    # 频率微调
    if 1600 <= speed <= 8000:
        s += (speed - 2666) / 1000 * 2
    return _clamp(s), f"{total:g} GB"


def _score_storage(storage: list[dict[str, Any]]) -> tuple[int, str]:
    if not storage:
        return 20, "未识别"
    best = 0
    labels = []
    for d in storage:
        media = str(d.get("media") or "").upper()
        iface = str(d.get("interface") or "").upper()
        if "NVME" in iface:
            s = 96
            lab = "NVMe SSD"
        elif "SSD" in media or "SOLID" in media:
            s = 85
            lab = "SSD"
        elif "HDD" in media or "MAGNETIC" in media or "SAS" in iface or "SATA" in iface:
            s = 42
            lab = "HDD"
        elif iface:
            s = 60
            lab = iface
        else:
            s = 55
            lab = "磁盘"
        best = max(best, s)
        if lab not in labels:
            labels.append(lab)
    return _clamp(best), " / ".join(labels)


def _score_gpu(gpus: list[dict[str, Any]]) -> tuple[int, str]:
    if not gpus:
        return 15, "未识别"
    best = 0
    names = []
    for g in gpus:
        n = str(g.get("name") or "")
        low = n.lower()
        s = 40  # 默认独显/集显基线
        # 高性能独显
        m = re.search(r"\brtx\s*(\d{4})\b", low)
        if m:
            num = int(m.group(1))
            s = min(99, 72 + (num - 2000) / 100 * 2.5)  # 2060~4090
        elif re.search(r"\bgtx\s*(\d{4})\b", low):
            num = int(re.search(r"\bgtx\s*(\d{4})\b", low).group(1))
            s = min(80, 45 + (num - 1000) / 100)
        elif "quadro" in low or "radeon pro" in low:
            s = 70
        elif re.search(r"radeon\s*rx\s*(\d{4})", low):
            num = int(re.search(r"radeon\s*rx\s*(\d{4})", low).group(1))
            s = min(90, 60 + (num - 5000) / 100)
        elif "arc" in low and "intel" in low:
            s = 62
        elif "iris xe" in low or "uhd graphics" in low or "hd graphics" in low:
            s = 46  # 现代核显
        best = max(best, s)
        names.append(n)
    return _clamp(best), " / ".join(names[:2])


def grade(score: int) -> tuple[str, str]:
    """返回 (等级, 一句话说明)。"""
    if score >= 85:
        return "优秀", "配置强劲，可流畅运行主流大型软件与游戏"
    if score >= 70:
        return "良好", "配置较好，日常办公与多数应用游刃有余"
    if score >= 55:
        return "中等", "配置够用，满足日常办公与轻度娱乐"
    if score >= 40:
        return "入门", "配置偏基础，适合轻量办公与网页应用"
    return "基础", "配置较基础，建议用于简单文档与上网"


def estimate(hw: dict[str, Any]) -> dict[str, Any]:
    """根据硬件规格估算性能评分。"""
    cpu = hw.get("cpu") or {}
    mem = hw.get("memory") or {}
    storage = hw.get("storage") or []
    gpus = hw.get("gpu") or []

    cpu_s, cpu_tier = _parse_cpu(cpu)
    mem_s, mem_lab = _score_memory(mem)
    sto_s, sto_lab = _score_storage(storage)
    gpu_s, gpu_lab = _score_gpu(gpus)

    overall = _clamp(cpu_s * 0.40 + mem_s * 0.20 + sto_s * 0.20 + gpu_s * 0.20)
    level, desc = grade(overall)

    return {
        "score": overall,
        "level": level,
        "desc": desc,
        "method": "规格估算",
        "parts": [
            {"key": "处理器", "score": cpu_s, "detail": cpu_tier},
            {"key": "内存", "score": mem_s, "detail": mem_lab},
            {"key": "存储", "score": sto_s, "detail": sto_lab},
            {"key": "显卡", "score": gpu_s, "detail": gpu_lab},
        ],
    }


if __name__ == "__main__":
    import json
    import hardware
    print(json.dumps(estimate(hardware.detect()), ensure_ascii=False, indent=2))
