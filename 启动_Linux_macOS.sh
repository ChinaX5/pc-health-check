#!/usr/bin/env bash
# 电脑配置检测与兼容性助手 - Linux / macOS 一键启动脚本
# 用法：chmod +x 启动_Linux_macOS.sh && ./启动_Linux_macOS.sh
cd "$(dirname "$0")" || exit 1

echo "============================================================"
echo "  电脑配置检测与兼容性助手"
echo "============================================================"
echo

if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "[错误] 未找到 Python 3。"
    echo "Linux: sudo apt install python3  /  sudo dnf install python3"
    echo "macOS: brew install python3 或安装 Xcode Command Line Tools"
    exit 1
fi

echo "使用 $PY 启动..."
exec "$PY" "电脑配置检测与兼容性助手.py"
