# -*- coding: utf-8 -*-
"""
hardware.py - 跨平台硬件信息采集（零第三方依赖）

通过调用系统自带命令采集 CPU / 显卡 / 内存 / 存储 / 主板 / BIOS /
操作系统 / 固件模式 / 安全启动 / TPM 等信息，统一为字典结构返回。
所有采集步骤均带容错：单项失败不影响整体结果，失败信息写入 warnings。
"""
from __future__ import annotations

import json
import os
import platform
import re
import socket
import subprocess
from datetime import datetime
from typing import Any


# ============================================================
# 通用工具
# ============================================================

def _run(argv: list[str], timeout: int = 25) -> str:
    """执行命令并返回 stdout；失败返回空字符串。"""
    try:
        p = subprocess.run(
            argv, capture_output=True, text=True, timeout=timeout,
            encoding="utf-8", errors="replace",
        )
        return p.stdout.strip()
    except Exception:
        return ""


def _read(path: str) -> str:
    """安全读取文本文件。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except Exception:
        return ""


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _blank() -> dict[str, Any]:
    """统一数据结构骨架。"""
    return {
        "platform": "",
        "platform_version": platform.version(),
        "computer_name": "",
        "system_type": "",
        "cpu": {"name": "", "manufacturer": "", "cores": 0, "threads": 0,
                "mhz": 0, "arch": ""},
        "gpu": [],
        "memory": {"total_gb": 0.0, "modules": 0, "speed_mhz": 0},
        "storage": [],
        "motherboard": {"manufacturer": "", "model": ""},
        "bios": {"manufacturer": "", "version": ""},
        "os": {"name": "", "version": "", "build": "", "arch": "", "display_version": ""},
        "firmware_mode": "Unknown",
        "secure_boot": None,
        "tpm": None,
        "tpm_version": None,
        "display": {"resolution": ""},
        "warnings": [],
    }


# ============================================================
# Windows
# ============================================================

_PS_COLLECT = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = 'SilentlyContinue'

# ---- Win7 / PowerShell 2.0 兼容层 ----
function Get-CimSafe {
    param([string]$Class, [string]$Namespace)
    if (Get-Command Get-CimInstance -ErrorAction SilentlyContinue) {
        if ($Namespace) { Get-CimInstance -Namespace $Namespace -ClassName $Class -ErrorAction Stop }
        else { Get-CimInstance -Class $Class -ErrorAction Stop }
    } else {
        if ($Namespace) { Get-WmiObject -Namespace $Namespace -Class $Class -ErrorAction Stop }
        else { Get-WmiObject -Class $Class -ErrorAction Stop }
    }
}
function ConvertTo-JsonCompat {
    param($Data)
    if (Get-Command ConvertTo-Json -ErrorAction SilentlyContinue) {
        $Data | ConvertTo-Json -Depth 6 -Compress
    } else {
        Add-Type -AssemblyName System.Web.Extensions -ErrorAction SilentlyContinue
        $js = New-Object System.Web.Script.Serialization.JavaScriptSerializer
        $js.MaxJsonLength = 10485760
        $js.Serialize($Data)
    }
}
$out = @{}

$cpu = Get-CimSafe -Class Win32_Processor | Select-Object -First 1
$out.cpu = @{
    name          = [string]$cpu.Name
    manufacturer  = [string]$cpu.Manufacturer
    cores         = [int]$cpu.NumberOfCores
    threads       = [int]$cpu.NumberOfLogicalProcessors
    mhz           = [int]$cpu.MaxClockSpeed
    arch          = [string]$env:PROCESSOR_ARCHITECTURE
}

# 过滤虚拟显示器 / 远程桌面适配器，避免把虚拟卡当成真实显卡
$gpuList = @()
Get-CimSafe -Class Win32_VideoController | ForEach-Object {
    $n = [string]$_.Name
    if ($n -and $n -notmatch 'OrayIdd|Microsoft Basic Display|Remote Display|Virtual|VMware|VirtualBox|QEMU|Parallels|Hyper-V|Mirror') {
        $v = 'Other'
        if ($n -match 'NVIDIA|GeForce|Quadro|RTX|GTX') { $v = 'NVIDIA' }
        elseif ($n -match 'AMD|Radeon|ATI') { $v = 'AMD' }
        elseif ($n -match 'Intel') { $v = 'Intel' }
        $vram = 0
        if ($_.AdapterRAM -and $_.AdapterRAM -gt 0) { $vram = [math]::Round($_.AdapterRAM / 1GB, 2) }
        $gpuList += @{ name = $n; vendor = $v; vram_gb = $vram; driver = [string]$_.DriverVersion }
    }
}
$out.gpu = $gpuList

$cs = Get-CimSafe -Class Win32_ComputerSystem
$chips = @(Get-CimSafe -Class Win32_PhysicalMemory)
$total = 0
if ($cs.TotalPhysicalMemory) { $total = [math]::Round($cs.TotalPhysicalMemory / 1GB, 2) }
elseif ($chips.Count -gt 0) { $total = [math]::Round((($chips | Measure-Object Capacity -Sum).Sum) / 1GB, 2) }
$speed = 0
if ($chips.Count -gt 0 -and $chips[0].Speed) { $speed = [int]$chips[0].Speed }
$out.memory = @{ total_gb = $total; modules = $chips.Count; speed_mhz = $speed }

# 优先用 Get-PhysicalDisk（可区分 SSD/HDD 与总线类型），失败回退到 CIM
$disks = @()
try {
    Get-PhysicalDisk -ErrorAction Stop | ForEach-Object {
        $sz = 0
        if ($_.Size) { $sz = [math]::Round($_.Size / 1GB, 1) }
        $disks += @{ model = [string]$_.FriendlyName; size_gb = $sz;
                     media = [string]$_.MediaType; interface = [string]$_.BusType }
    }
} catch {
    Get-CimSafe -Class Win32_DiskDrive | ForEach-Object {
        $sz = 0
        if ($_.Size) { $sz = [math]::Round($_.Size / 1GB, 1) }
        $disks += @{ model = [string]$_.Model; size_gb = $sz;
                     media = [string]$_.MediaType; interface = [string]$_.InterfaceType }
    }
}
$out.storage = $disks

$bb = Get-CimSafe -Class Win32_BaseBoard
$bios = Get-CimSafe -Class Win32_BIOS
$out.motherboard = @{ manufacturer = [string]$bb.Manufacturer; model = [string]$bb.Product }
$out.bios = @{ manufacturer = [string]$bios.Manufacturer; version = [string]$bios.SMBIOSBIOSVersion }

$os = Get-CimSafe -Class Win32_OperatingSystem
$out.os = @{
    name    = [string]$os.Caption
    version = [string]$os.Version
    build   = [string]$os.BuildNumber
    arch    = [string]$os.OSArchitecture
}

# 设备名称（计算机名）：优先 ComputerSystem.Name，回退环境变量
$out.computer_name = [string]$env:COMPUTERNAME
if ($cs.Name) { $out.computer_name = [string]$cs.Name }

# Windows 显示版本（如 23H2 / 24H2）：读注册表 DisplayVersion，回退 ReleaseId
$dver = ''
try {
    $cv = Get-ItemProperty -Path 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -ErrorAction Stop
    if ($cv.DisplayVersion) { $dver = [string]$cv.DisplayVersion }
    elseif ($cv.ReleaseId) { $dver = [string]$cv.ReleaseId }
} catch {}
$out.os.display_version = $dver

# 系统类型完整描述：如 "64 位操作系统, 基于 x64 的处理器"
$sysType = ''
$osArch = [string]$os.OSArchitecture
$procArch = [string]$env:PROCESSOR_ARCHITECTURE
$bit = if ($osArch -match '64') { '64 位操作系统' } elseif ($osArch -match '32') { '32 位操作系统' } else { "$osArch 操作系统" }
$base = if ($procArch -match 'AMD64') { 'x64' } elseif ($procArch -match 'ARM64') { 'ARM64' } elseif ($procArch -match 'x86') { 'x86' } else { $procArch }
if ($bit) { $sysType = "$bit, 基于 $base 的处理器" }
$out.system_type = $sysType

# 固件模式：SecureBoot 注册表键存在通常意味着 UEFI 固件
$fw = 'Unknown'
if (Test-Path 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State') { $fw = 'UEFI' }
elseif (Test-Path 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot') { $fw = 'UEFI' }
elseif ($env:firmware_type) { $fw = $env:firmware_type }
$out.firmware_mode = $fw

# 安全启动：注册表查询（无需管理员权限）
$sb = $null
try {
    $sbVal = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' -Name UEFISecureBootEnabled -ErrorAction Stop).UEFISecureBootEnabled
    $sb = [bool]$sbVal
} catch {}
$out.secure_boot = $sb

# TPM：优先 WMI 命名空间，其次 Get-Tpm，最后注册表
$tpm = $null; $tpmVer = $null
try {
    $t = Get-CimSafe -Class Win32_TPM -Namespace 'root\cimv2\security\MicrosoftTpm' | Select-Object -First 1
    if ($t) { $tpm = $true; $tpmVer = [string]$t.SpecVersion }
} catch {}
if ($null -eq $tpm) {
    try {
        $t2 = Get-Tpm -ErrorAction Stop
        if ($t2) { $tpm = [bool]$t2.TpmPresent; if ($tpm) { $tpmVer = '2.0' } }
    } catch {}
}
if ($null -eq $tpm) {
    if (Test-Path 'HKLM:\SYSTEM\CurrentControlSet\Services\TPM') { $tpm = $true; $tpmVer = 'unknown' }
}
$out.tpm = $tpm
$out.tpm_version = $tpmVer

$res = ''
try {
    Add-Type -AssemblyName System.Windows.Forms
    $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $res = "$($bounds.Width)x$($bounds.Height)"
} catch {}
$out.display = @{ resolution = $res }

ConvertTo-JsonCompat $out
"""


def _collect_windows() -> dict[str, Any]:
    hw = _blank()
    hw["platform"] = "windows"
    raw = _run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS_COLLECT],
        timeout=90,
    )
    # PowerShell 可能夹带警告文本，取最后一条完整 JSON 行
    candidates = [ln for ln in raw.splitlines() if ln.lstrip().startswith("{")]
    if not candidates:
        hw["warnings"].append("Windows 信息采集脚本未返回有效数据")
        return hw
    try:
        data = json.loads(candidates[-1])
    except Exception as exc:
        hw["warnings"].append(f"Windows 信息解析失败: {exc}")
        return hw

    def as_list(v):
        if v is None:
            return []
        return v if isinstance(v, list) else [v]

    cpu = data.get("cpu") or {}
    hw["cpu"] = {
        "name": str(cpu.get("name") or "").strip(),
        "manufacturer": str(cpu.get("manufacturer") or "").strip(),
        "cores": _int(cpu.get("cores")),
        "threads": _int(cpu.get("threads")),
        "mhz": _int(cpu.get("mhz")),
        "arch": str(cpu.get("arch") or "").strip(),
    }
    hw["gpu"] = [
        {
            "name": str(g.get("name") or "").strip(),
            "vendor": str(g.get("vendor") or "Other").strip(),
            "vram_gb": _num(g.get("vram_gb")),
            "driver": str(g.get("driver") or "").strip(),
        }
        for g in as_list(data.get("gpu"))
    ]
    mem = data.get("memory") or {}
    hw["memory"] = {
        "total_gb": _num(mem.get("total_gb")),
        "modules": _int(mem.get("modules")),
        "speed_mhz": _int(mem.get("speed_mhz")),
    }
    hw["storage"] = [
        {
            "model": str(d.get("model") or "").strip(),
            "size_gb": _num(d.get("size_gb")),
            "media": str(d.get("media") or "").strip(),
            "interface": str(d.get("interface") or "").strip(),
        }
        for d in as_list(data.get("storage"))
    ]
    mb = data.get("motherboard") or {}
    hw["motherboard"] = {
        "manufacturer": str(mb.get("manufacturer") or "").strip(),
        "model": str(mb.get("model") or "").strip(),
    }
    bios = data.get("bios") or {}
    hw["bios"] = {
        "manufacturer": str(bios.get("manufacturer") or "").strip(),
        "version": str(bios.get("version") or "").strip(),
    }
    osi = data.get("os") or {}
    hw["os"] = {
        "name": str(osi.get("name") or "").strip(),
        "version": str(osi.get("version") or "").strip(),
        "build": str(osi.get("build") or "").strip(),
        "arch": str(osi.get("arch") or "").strip(),
        "display_version": str(osi.get("display_version") or "").strip(),
    }
    hw["computer_name"] = str(data.get("computer_name") or "").strip()
    hw["system_type"] = str(data.get("system_type") or "").strip()
    hw["firmware_mode"] = str(data.get("firmware_mode") or "Unknown")
    hw["secure_boot"] = data.get("secure_boot")
    hw["tpm"] = data.get("tpm")
    tv = data.get("tpm_version")
    hw["tpm_version"] = str(tv) if tv else None
    disp = data.get("display") or {}
    hw["display"] = {"resolution": str(disp.get("resolution") or "")}

    if not hw["gpu"]:
        hw["warnings"].append("未识别到物理显卡（可能全为虚拟适配器）")
    if hw["tpm"] is None:
        hw["warnings"].append("无法读取 TPM 状态；Windows 11 检测可能需要在 BIOS 中确认")
    return hw


# ============================================================
# Linux
# ============================================================

def _size_to_gb(text: str) -> float:
    m = re.search(r"([\d.]+)\s*([TGMK])", text, re.I)
    if not m:
        return 0.0
    factor = {"T": 1024, "G": 1, "M": 1 / 1024, "K": 1 / (1024 * 1024)}
    return round(_num(m.group(1)) * factor.get(m.group(2).upper(), 1), 2)


def _vendor_from_name(name: str) -> str:
    n = name.lower()
    if "nvidia" in n or "geforce" in n or "quadro" in n:
        return "NVIDIA"
    if "amd" in n or "radeon" in n or "ati " in n:
        return "AMD"
    if "intel" in n:
        return "Intel"
    return "Other"


def _collect_linux() -> dict[str, Any]:
    hw = _blank()
    hw["platform"] = "linux"

    # CPU
    fields: dict[str, str] = {}
    for line in _run(["lscpu"]).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fields[k.strip()] = v.strip()
    name = fields.get("Model name", "")
    if not name:
        m = re.search(r"model name\s*:\s*(.+)", _read("/proc/cpuinfo"))
        name = m.group(1).strip() if m else ""
    hw["cpu"] = {
        "name": name,
        "manufacturer": fields.get("Vendor ID", "") or ("GenuineIntel" if "intel" in name.lower() else ""),
        "cores": _int(fields.get("Core(s) per socket"), 0) * _int(fields.get("Socket(s)", 1), 1),
        "threads": _int(fields.get("CPU(s)")),
        "mhz": _int(fields.get("CPU max MHz") or fields.get("CPU MHz")),
        "arch": fields.get("Architecture", platform.machine()),
    }

    # GPU
    gpus: list[dict[str, Any]] = []
    for line in _run(["lspci"]).splitlines():
        if re.search(r"VGA compatible controller|3D controller|Display controller", line, re.I):
            gname = line.split(":", 2)[-1].strip() if ":" in line else line.strip()
            gname = re.sub(r"\s*\(.*?\)\s*$", "", gname).strip()
            gpus.append({"name": gname, "vendor": _vendor_from_name(gname),
                         "vram_gb": 0.0, "driver": ""})
    if not gpus:
        m = re.search(r"OpenGL renderer string:\s*(.+)", _run(["glxinfo", "-B"]))
        if m:
            gpus.append({"name": m.group(1).strip(),
                         "vendor": _vendor_from_name(m.group(1)),
                         "vram_gb": 0.0, "driver": ""})
    smi = _run(["nvidia-smi", "--query-gpu=name,memory.total",
                "--format=csv,noheader,nounits"])
    if smi:
        for line in smi.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2:
                for g in gpus:
                    if parts[0].lower() in g["name"].lower():
                        g["vram_gb"] = round(_num(parts[1]) / 1024, 2)
    hw["gpu"] = gpus

    # 内存
    mm = re.search(r"MemTotal:\s*(\d+)\s*kB", _read("/proc/meminfo"))
    total_gb = round(int(mm.group(1)) / 1024 / 1024, 2) if mm else 0.0
    hw["memory"] = {"total_gb": total_gb, "modules": 0, "speed_mhz": 0}

    # 存储
    disks = []
    for line in _run(["lsblk", "-d", "-o", "NAME,MODEL,SIZE,TYPE", "-n"]).splitlines():
        parts = line.split(None, 3)
        if len(parts) >= 4 and parts[3].strip().lower() == "disk":
            disks.append({
                "model": parts[1].strip() if len(parts) > 1 else "",
                "size_gb": _size_to_gb(parts[2]),
                "media": "SSD" if _read(f"/sys/block/{parts[0]}/queue/rotational").strip() == "0" else "HDD",
                "interface": "",
            })
    hw["storage"] = disks

    hw["motherboard"] = {
        "manufacturer": _read("/sys/class/dmi/id/board_vendor"),
        "model": _read("/sys/class/dmi/id/board_name"),
    }
    hw["bios"] = {
        "manufacturer": _read("/sys/class/dmi/id/bios_vendor"),
        "version": _read("/sys/class/dmi/id/bios_version"),
    }

    m = re.search(r'PRETTY_NAME="?([^"\n]+)"?', _read("/etc/os-release"))
    hw["os"] = {
        "name": m.group(1).strip() if m else "",
        "version": _run(["uname", "-r"]),
        "build": "",
        "arch": platform.machine(),
        "display_version": "",
    }
    hw["computer_name"] = socket.gethostname()
    hw["system_type"] = f"{platform.architecture()[0]} · {platform.machine()}"

    efi = os.path.isdir("/sys/firmware/efi")
    hw["firmware_mode"] = "UEFI" if efi else ("Legacy" if os.path.exists("/sys/class/dmi/id") else "Unknown")
    sb: Any = None
    sb_file = "/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"
    if os.path.exists(sb_file):
        try:
            with open(sb_file, "rb") as f:
                sb = bool(f.read()[-1])
        except Exception:
            pass
    if sb is None:
        mok = _run(["mokutil", "--sb-state"])
        if "enabled" in mok.lower():
            sb = True
        elif "disabled" in mok.lower():
            sb = False
    hw["secure_boot"] = sb

    tpm = os.path.exists("/dev/tpm0") or os.path.exists("/dev/tpmrm0")
    hw["tpm"] = tpm
    hw["tpm_version"] = "2.0" if tpm else None
    hw["display"] = {"resolution": os.environ.get("DISPLAY", "")}
    return hw


# ============================================================
# macOS
# ============================================================

def _sysctl(key: str) -> str:
    return _run(["sysctl", "-n", key])


def _collect_macos() -> dict[str, Any]:
    hw = _blank()
    hw["platform"] = "macos"

    hw["cpu"] = {
        "name": _sysctl("machdep.cpu.brand_string"),
        "manufacturer": "Apple",
        "cores": _int(_sysctl("hw.physicalcpu")),
        "threads": _int(_sysctl("hw.logicalcpu")),
        "mhz": _int(_sysctl("hw.cpufrequency_max")) // 1_000_000 if _sysctl("hw.cpufrequency_max") else 0,
        "arch": platform.machine(),
    }

    gpus = []
    profiler = _run(["system_profiler", "SPDisplaysDataType"], timeout=60)
    for block in re.split(r"\n\s*\n", profiler):
        gm = re.search(r"Chipset Model:\s*(.+)", block)
        vm = re.search(r"VRAM\s*(?:Total|Dynamic|Shared)?\s*:\s*(.+)", block)
        if gm:
            gname = gm.group(1).strip()
            gpus.append({
                "name": gname,
                "vendor": _vendor_from_name(gname),
                "vram_gb": _size_to_gb(vm.group(1)) if vm else 0.0,
                "driver": "",
            })
    hw["gpu"] = gpus

    mem_bytes = _num(_sysctl("hw.memsize"))
    hw["memory"] = {
        "total_gb": round(mem_bytes / 1024 ** 3, 2),
        "modules": 0,
        "speed_mhz": 0,
    }

    disks = []
    df_out = _run(["df", "-k", "/"])
    lines = df_out.splitlines()
    if len(lines) >= 2:
        cols = lines[1].split()
        if len(cols) >= 2:
            disks.append({"model": "Macintosh HD", "size_gb": round(_num(cols[1]) / 1024 / 1024, 2),
                          "media": "SSD", "interface": ""})
    hw["storage"] = disks

    hw["motherboard"] = {"manufacturer": "Apple", "model": _sysctl("hw.model")}
    sw_vers = _run(["sw_vers"])
    pn = re.search(r"ProductName:\s*(.+)", sw_vers)
    pv = re.search(r"ProductVersion:\s*(.+)", sw_vers)
    pb = re.search(r"BuildVersion:\s*(.+)", sw_vers)
    hw["os"] = {
        "name": pn.group(1).strip() if pn else "macOS",
        "version": pv.group(1).strip() if pv else "",
        "build": pb.group(1).strip() if pb else "",
        "arch": platform.machine(),
        "display_version": "",
    }
    hw["computer_name"] = socket.gethostname()
    hw["system_type"] = f"macOS · {platform.machine()}"

    is_arm = _sysctl("hw.optional.arm64").strip() == "1"
    hw["firmware_mode"] = "Apple Silicon Secure Boot" if is_arm else "UEFI (T2/SIP)"
    hw["secure_boot"] = True if is_arm else None
    hw["tpm"] = None  # macOS 使用 Secure Enclave，无 TPM
    hw["tpm_version"] = None
    hw["display"] = {"resolution": ""}
    if not is_arm:
        hw["warnings"].append("Intel Mac 安全启动状态需通过 csrutil / 启动安全性工具确认")
    return hw


# ============================================================
# 统一入口
# ============================================================

def detect() -> dict[str, Any]:
    """检测当前主机硬件，返回统一结构。"""
    system = platform.system().lower()
    if system == "windows":
        hw = _collect_windows()
    elif system == "linux":
        hw = _collect_linux()
    elif system == "darwin":
        hw = _collect_macos()
    else:
        hw = _blank()
        hw["platform"] = system
        hw["warnings"].append(f"暂不支持的操作系统: {system}")
    hw["detected_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return hw


if __name__ == "__main__":
    print(json.dumps(detect(), ensure_ascii=False, indent=2))
