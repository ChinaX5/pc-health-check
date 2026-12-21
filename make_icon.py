# -*- coding: utf-8 -*-
"""从 LOGO 母版生成多尺寸 exe 图标（与网页顶栏 SVG 同源）。
母版 logo_master.png 由 logo.svg 经无头 Chrome 透明渲染得到。仅构建期依赖 Pillow。
"""
from pathlib import Path
from PIL import Image

BASE = Path(__file__).resolve().parent
OUT = BASE / "电脑配置检测与兼容性助手.ico"
MASTER = BASE / "logo_master.png"
SIZES = [16, 24, 32, 48, 64, 96, 128, 256]


def main():
    master = Image.open(MASTER).convert("RGBA")
    base = master.resize((SIZES[-1], SIZES[-1]), Image.LANCZOS)
    base.save(OUT, format="ICO", sizes=[(s, s) for s in SIZES])
    check = Image.open(OUT)
    print("已生成:", OUT, "| 尺寸:", sorted(check.ico.sizes()))


if __name__ == "__main__":
    main()
