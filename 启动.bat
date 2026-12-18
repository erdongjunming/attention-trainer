@echo off
chcp 65001 >nul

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
