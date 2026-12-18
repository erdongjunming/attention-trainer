@echo off
chcp 65001 >nul
echo ========================================
echo   专注力 - 启动
echo ========================================
echo.

echo 本程序仅使用 Python 内置组件，无需安装第三方依赖。
echo 正在启动...
echo.

set "PYTHON="
if exist "E:\py项目\pythonw.exe" set "PYTHON=E:\py项目\pythonw.exe"
if not defined PYTHON if exist "E:\py项目\python.exe" set "PYTHON=E:\py项目\python.exe"
if not defined PYTHON for /f "delims=" %%i in ('where pythonw 2^>nul') do if not defined PYTHON set "PYTHON=%%i"
if not defined PYTHON for /f "delims=" %%i in ('where python 2^>nul') do if not defined PYTHON set "PYTHON=%%i"

if not defined PYTHON (
    echo [错误] 找不到 Python！请检查 Python 是否已安装。
    exit /b 1
)

cd /d "%~dp0"
start "" "%PYTHON%" "%~dp0启动.pyw"
exit /b 0
