"""Wrapper de mapas de profundidad (subproceso al venv de ML).

Si .venv-ml no está instalado, devuelve None y el pipeline cae a Ken Burns.
"""
import hashlib
import subprocess

from .util import venv_ml_python


def disponible(cfg):
    return venv_ml_python(cfg) is not None


def generar(carpeta, rutas_imagenes, cfg, log=None):
    """Devuelve {i: ruta_png del mapa} para las escenas que lo tengan."""
    if not disponible(cfg):
        if log:
            log.aviso("parallax desactivado: no existe .venv-ml (Python 3.12). "
                      "Instálalo con: py -3.12 -m venv .venv-ml e instala torch + transformers")
        return {}
    py = venv_ml_python(cfg)
    from .util import RAIZ
    script = RAIZ / "estudio" / "ml" / "profundidad_gen.py"

    mapas = {}
    for i, ruta in rutas_imagenes.items():
        destino = carpeta / "profundidad" / f"{i:02d}.png"
        mapas[i] = destino
        if destino.exists():
            continue
        if log:
            log.progreso_escena(f"profundidad {i}/{len(rutas_imagenes)}")
        r = subprocess.run([str(py), str(script),
                            "--imagen", str(ruta), "--salida", str(destino)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            if log:
                log.aviso(f"profundidad escena {i} falló: {r.stderr[-300:]}")
            mapas[i] = None
    return mapas
