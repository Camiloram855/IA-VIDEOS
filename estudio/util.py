import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def ejecutar(cmd, **kw):
    cmd = [str(c) for c in cmd]
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"Falló: {' '.join(cmd)}\n{r.stderr[-2500:]}")
    return r


def duracion(ruta):
    r = ejecutar(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                  "-of", "csv=p=0", ruta])
    return float(r.stdout.strip())
