#!/bin/bash
# 电脑检测助手 Linux 启动脚本
DIR="$(cd "$(dirname "$0")" && pwd)"
PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  # 尝试用 zenity 弹窗提示（多数桌面环境都有）
  if command -v zenity >/dev/null 2>&1; then
    zenity --error --title="缺少运行环境" --text="未检测到 Python 3。\n\n请先安装：\nsudo apt install python3\n或\nsudo dnf install python3" 2>/dev/null
  else
    echo "[错误] 未找到 Python 3，请先安装：sudo apt install python3"
  fi
  exit 1
fi
cd "$DIR" || exit 1
exec "$PY" "电脑检测助手.py"
