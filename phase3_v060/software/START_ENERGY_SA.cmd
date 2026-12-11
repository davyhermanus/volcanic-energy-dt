@echo off
cd /d "%~dp0.."
if not exist ".venv_gpu\Scripts\python.exe" (echo Missing project .venv_gpu & pause & exit /b 1)
set "PY=%CD%\.venv_gpu\Scripts\python.exe"
"%PY%" -c "import fastapi,uvicorn,streamlit,multipart,requests,PIL" || (echo Install only missing dependencies first & pause & exit /b 1)
if not exist "results\F4_01_digital_twin\digital_twin.sqlite" (echo Run F4_01 first & pause & exit /b 1)
if not defined ENERGY_DEVICE set "ENERGY_DEVICE=cpu"
start "Energy SA API" "%PY%" -m uvicorn server:app --app-dir software --host 127.0.0.1 --port 8000
start "Energy SA Command Centre" "%PY%" -m streamlit run software\command_centre.py --server.address 127.0.0.1 --server.port 8501
 echo Open http://127.0.0.1:8000 and http://127.0.0.1:8501
 echo Close the two service windows to stop. Keep LM Studio running if needed.
pause
