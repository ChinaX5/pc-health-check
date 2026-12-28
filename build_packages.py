# -*- coding: utf-8 -*-
"""重建 macOS / Linux 跨平台 zip：用新单文件 + 新图标，文件名统一为中文全称。
从旧 zip 提取未落盘的 launcher / AppIcon.icns / icon.png 等二进制资源。
"""
from pathlib import Path
import shutil
import zipfile

BASE = Path(__file__).resolve().parent
DP = BASE / "dist_packages"
SRC_PY = BASE / "电脑配置检测与兼容性助手.py"
OLD = "电脑检测助手"
NEW = "电脑配置检测与兼容性助手"

OLD_MAC_ZIP = DP / f"{OLD}_macOS.zip"
OLD_LIN_ZIP = DP / f"{OLD}_Linux.zip"
NEW_MAC_ZIP = DP / f"{NEW}_macOS.zip"
NEW_LIN_ZIP = DP / f"{NEW}_Linux.zip"


def main():
    # 从旧 zip 提取所有条目到临时目录（保留二进制资源）
    tmp = DP / "_rebuild"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    for z in (OLD_MAC_ZIP, OLD_LIN_ZIP):
        with zipfile.ZipFile(z) as f:
            f.extractall(tmp)

    # 路径里旧名 -> 新名（含目录名与文件名）
    for p in sorted(tmp.rglob("*"), key=lambda x: len(str(x)), reverse=True):
        if OLD in p.name:
            p.rename(p.with_name(p.name.replace(OLD, NEW)))
    for d in sorted((x for x in tmp.rglob("*") if x.is_dir()),
                    key=lambda x: len(str(x)), reverse=True):
        if OLD in d.name:
            d.rename(d.with_name(d.name.replace(OLD, NEW)))

    # 所有 py 副本替换为新单文件
    for py in tmp.rglob(f"{NEW}.py"):
        shutil.copyfile(SRC_PY, py)
        print("已更新 py:", py.relative_to(tmp))

    # 重建 macOS zip（新名）
    mac_root = tmp  # 提取出来的 macOS 条目在根
    with zipfile.ZipFile(NEW_MAC_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        rels = [
            "使用说明.txt", "命令行启动.command", f"{NEW}.py",
            f"{NEW}.app/Contents/Info.plist",
            f"{NEW}.app/Contents/MacOS/launcher",
            f"{NEW}.app/Contents/Resources/AppIcon.icns",
            f"{NEW}.app/Contents/Resources/{NEW}.py",
        ]
        for rel in rels:
            p = mac_root / rel
            if p.is_file():
                z.write(p, rel)
            else:
                print("  警告缺失:", rel)
    print("已重建:", NEW_MAC_ZIP.name)

    # 重建 Linux zip（新名）
    with zipfile.ZipFile(NEW_LIN_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        base = tmp / NEW
        for rel in ["icon.png", "使用说明.txt", "启动助手.sh",
                    f"{NEW}.desktop", f"{NEW}.py"]:
            p = base / rel
            if p.is_file():
                z.write(p, f"{NEW}/{rel}")
            else:
                print("  警告缺失:", rel)
    print("已重建:", NEW_LIN_ZIP.name)

    # 同步 release 的 .dat（平台禁 .zip，用 .dat 存放）
    shutil.copyfile(NEW_MAC_ZIP, DP.parent / "release" / "PcHealthCheck_macOS.dat")
    shutil.copyfile(NEW_LIN_ZIP, DP.parent / "release" / "PcHealthCheck_Linux.dat")
    shutil.copyfile(NEW_MAC_ZIP, DP.parent / "_gh_release" / "PcHealthCheck_macOS.zip")
    shutil.copyfile(NEW_LIN_ZIP, DP.parent / "_gh_release" / "PcHealthCheck_Linux.zip")
    print("已同步 release / _gh_release 资产")

    shutil.rmtree(tmp)
    print("完成")


if __name__ == "__main__":
    main()
