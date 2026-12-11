@echo off
cd /d "%~dp0.."
".venv_gpu\Scripts\python.exe" software\verify.py
pause
