@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul && py -3 -X utf8 -m pet.boot || python -X utf8 -m pet.boot
pause
