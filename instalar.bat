@echo off
cd /d "%~dp0"
where ffmpeg >nul 2>&1 || goto ffmpeg
where ffprobe >nul 2>&1 || goto ffmpeg
if not exist ".venv-ml\Scripts\python.exe" (
    py -3.12 -m venv .venv-ml || goto error
)
.venv-ml\Scripts\python.exe -m pip install -r requirements.txt || goto error
echo Listo. Ejecuta abrir-estudio.bat
exit /b 0
:ffmpeg
echo Instala FFmpeg con winget install Gyan.FFmpeg y vuelve a abrir PowerShell.
:error
echo Instalacion incompleta. Revisa el mensaje anterior.
pause
exit /b 1
