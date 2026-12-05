@echo off
REM Instalación completa del estudio (Windows)
REM Requiere: Python 3.12 (py -3.12), FFmpeg en el PATH, internet.

cd /d "%~dp0"

echo [1/3] Instalando el motor del estudio (.venv)...
if not exist .venv (py -3.12 -m venv .venv)
.venv\Scripts\python -m pip install --retries 8 --timeout 60 -r requirements.txt

echo [2/3] Instalando el motor de ML (.venv-ml: parallax 2.5D y SDXL local)...
if not exist .venv-ml (py -3.12 -m venv .venv-ml)
.venv-ml\Scripts\python -m pip install --retries 8 --timeout 60 numpy
.venv-ml\Scripts\python -m pip install --retries 8 --timeout 60 transformers accelerate safetensors
.venv-ml\Scripts\python -m pip install --retries 8 --timeout 60 torch --index-url https://download.pytorch.org/whl/cu126
.venv-ml\Scripts\python -m pip install --retries 8 --timeout 60 diffusers

echo [3/3] Comprobando FFmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
  echo   FFmpeg no encontrado. Instalalo con:  winget install Gyan.FFmpeg
)

echo.
echo Listo. Abre el estudio con:  abrir-estudio.bat
pause
