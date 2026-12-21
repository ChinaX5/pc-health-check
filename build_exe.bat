@echo off
chcp 65001 >nul
title 重新打包独立 exe
cd /d "%~dp0"

echo ============================================================
echo   重新打包 Windows 独立 exe
echo ============================================================
echo.

python -m pip show pyinstaller >nul 2>nul
if errorlevel 1 (
    echo 正在安装 PyInstaller...
    python -m pip install pyinstaller
)

echo 正在重新生成单文件...
python build.py

echo 正在打包 exe（约需 20 秒）...
python -m PyInstaller --onefile --name "电脑配置检测与兼容性助手" --clean --noconfirm "电脑配置检测与兼容性助手.py"

if exist "dist\电脑配置检测与兼容性助手.exe" (
    copy /Y "dist\电脑配置检测与兼容性助手.exe" "电脑配置检测与兼容性助手.exe" >nul
    echo.
    echo [完成] 已更新 电脑配置检测与兼容性助手.exe
) else (
    echo [失败] 打包未生成 exe，请检查上方日志。
)
pause
