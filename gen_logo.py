# -*- coding: utf-8 -*-
"""生成「电脑配置检测与兼容性助手」专属 LOGO 母版 SVG。

语义：显示器 = 电脑；心跳线 = 体检/检测。实心圆角体块 + 负形挖空显示器与心跳线
（露出页面背景，深浅主题天然适配）+ 顶部光泽。无闪电、无品牌元素、无底框。
与软件管家的「应用矩阵」图形完全不同，每个应用独立设计。

输出：
  logo.svg      —— 母版，供无头 Chrome 透明渲染 logo_master.png -> ICO
  logo_inline   —— 供 index.html 顶栏内联的 SVG（去掉 width/height，保留 viewBox）
"""
from pathlib import Path

BASE = Path(__file__).resolve().parent

# viewBox 0 0 120 120；实心方块 12..108；负形显示器 + 心跳线
SVG_BODY = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img" aria-label="电脑配置检测与兼容性助手">
<defs>
  <linearGradient id="lgBody" x1="0" y1="0" x2="0.3" y2="1">
    <stop offset="0" stop-color="#6d8eff"/><stop offset="1" stop-color="#2b45ab"/>
  </linearGradient>
  <linearGradient id="lgGloss" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity=".28"/>
    <stop offset=".55" stop-color="#ffffff" stop-opacity="0"/>
  </linearGradient>
  <mask id="lgHealth">
    <rect x="12" y="12" width="96" height="96" rx="27" fill="#fff"/>
    <!-- 显示器外框（负形） -->
    <rect x="27" y="29" width="66" height="47" rx="8" fill="none" stroke="#000" stroke-width="6"/>
    <!-- 底座（负形） -->
    <path d="M54 76 h12 v8 h-12 z" fill="#000"/>
    <path d="M43 86 h34 a4 4 0 0 1 4 4 v2 h-42 v-2 a4 4 0 0 1 4 -4 z" fill="#000"/>
    <!-- 心跳线（负形） -->
    <path d="M33 52 h9 l4 -9 6 18 6 -25 6 16 h23" fill="none" stroke="#000"
          stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
  </mask>
</defs>
<rect x="12" y="12" width="96" height="96" rx="27" fill="url(#lgBody)" mask="url(#lgHealth)"/>
<rect x="12" y="12" width="96" height="96" rx="27" fill="url(#lgGloss)" mask="url(#lgHealth)"/>
</svg>'''


def main():
    master = SVG_BODY.replace("<svg ", '<svg width="512" height="512" ', 1)
    (BASE / "logo.svg").write_text(master, encoding="utf-8")
    (BASE / "logo_inline.svg").write_text(SVG_BODY, encoding="utf-8")
    print("已生成 logo.svg（母版）/ logo_inline.svg（网页内联）")


if __name__ == "__main__":
    main()
