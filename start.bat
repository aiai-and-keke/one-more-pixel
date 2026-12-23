@echo off
chcp 65001 >nul
cd /d "%~dp0"
where pyw >nul 2>nul && pyw -3 -c "import tkinter" >nul 2>nul && start "" pyw -3 -X utf8 main.pyw && exit /b
where pythonw >nul 2>nul && python -c "import tkinter" >nul 2>nul && start "" pythonw -X utf8 main.pyw && exit /b
echo.
echo   没有找到 Python。请到 https://www.python.org/downloads/ 下载安装，
echo   安装时勾上 "Add python.exe to PATH"，装好以后再双击一次 start.bat。
echo.
pause
