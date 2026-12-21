#!/bin/bash
cd "$(dirname "$0")" || exit 1
PY=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  osascript -e 'display dialog "未检测到 Python 3，请先安装：xcode-select --install 或 brew install python3" buttons {"好"} with icon stop' 2>/dev/null
  echo "[错误] 未找到 Python 3"
  exit 1
fi
exec "$PY" "电脑配置检测与兼容性助手.py"
