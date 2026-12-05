"""Utilidades compartidas del estudio."""
import json
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def rel(ruta):
    """Ruta relativa a la raíz, con barras /, para filtros de ffmpeg."""
    return Path(ruta).resolve().relative_to(RAIZ).as_posix()


def ejecutar(cmd, **kw):
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"Falló: {' '.join(cmd)}\n{r.stderr[-2500:]}")
    return r


def ejecutar_visible(cmd, **kw):
    """Ejecuta mostrando stderr (para ffmpeg con progreso)."""
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"Falló: {' '.join(cmd)}")


def duracion(ruta):
    r = ejecutar(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                  "-of", "csv=p=0", ruta])
    return float(r.stdout.strip())


def slug(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^a-zA-Z0-9]+", "-", texto).strip("-").lower()
    return texto[:60] or "video"


def carpeta_salida(guion):
    carpeta = RAIZ / "salida" / slug(guion.get("titulo", "video"))
    for sub in ("audio", "imagenes", "escenas", "profundidad", "sfx", "logs"):
        (carpeta / sub).mkdir(parents=True, exist_ok=True)
    return carpeta


def verificar_ffmpeg():
    for exe in ("ffmpeg", "ffprobe"):
        if shutil.which(exe) is None:
            raise SystemExit(f"No encuentro '{exe}'. Instala FFmpeg y agrégalo al PATH.")


def venv_ml_python(cfg):
    """Python del venv de ML o None si no está instalado."""
    p = RAIZ / cfg.get("venv_ml", ".venv-ml") / ("Scripts/python.exe" if os.name == "nt"
                                                else "bin/python")
    return p if p.exists() else None
