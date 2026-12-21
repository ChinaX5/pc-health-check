@echo off
chcp 65001 >nul
title 电脑配置检测与兼容性助手
cd /d "%~dp0"

echo ============================================================
echo   电脑配置检测与兼容性助手
echo ============================================================
echo.

REM 优先运行独立 exe（无需 Python）
if exist "电脑配置检测与兼容性助手.exe" (
    echo 正在启动（独立版）...
    start "" "电脑配置检测与兼容性助手.exe"
    exit /b 0
)

REM 退而求其次：查找 Python
where python >nul 2>nul
if %errorlevel%==0 (
    echo 正在启动（Python 版）...
    python "电脑配置检测与兼容性助手.py"
    exit /b 0
)

where py >nul 2>nul
if %errorlevel%==0 (
    echo 正在启动（Python 版）...
    py "电脑配置检测与兼容性助手.py"
    exit /b 0
)

echo [错误] 未找到 Python，也没有独立 exe 文件。
echo 请安装 Python 3（https://www.python.org/downloads/）后重试。
echo 或使用 build_exe.bat 生成独立 exe。
pause
