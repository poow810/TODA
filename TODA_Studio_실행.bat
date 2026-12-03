@echo off
chcp 65001 >nul
cd /d "%~dp0"
start "" pyw "%~dp0toda_dashboard.py" --open
