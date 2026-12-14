@echo off
cd /d "%~dp0"
if not exist ".venv-ml\Scripts\python.exe" goto instalar
.venv-ml\Scripts\python.exe -c "import PIL, faster_whisper" 2>nul || goto instalar
where ffmpeg >nul 2>&1 || goto instalar
where ffprobe >nul 2>&1 || goto instalar
.venv-ml\Scripts\python.exe -X utf8 run.py
if errorlevel 1 pause
exit /b
:instalar
echo Faltan componentes. Ejecuta instalar.bat primero.
pause
exit /b 1
