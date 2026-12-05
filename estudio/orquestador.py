"""Orquestador del estudio: coordina guion → voz → imágenes → profundidad → render.

Cada motor es sustituible y la caché por huella evita rehacer trabajo.
"""
import time
from pathlib import Path

from . import config as cfg_mod
from . import guion as guion_mod
from . import imagenes, profundidad, render, voz
from .log import Registro
from .util import carpeta_salida, verificar_ffmpeg


def producir(ruta_guion, motor_voz=None, motor_imagen=None, anim=None,
             etapa="todo", escena_unica=None, forzar=False, cfg_ruta=None):
    cfg = cfg_mod.cargar(cfg_ruta)
    verificar_ffmpeg()
    g = guion_mod.cargar(ruta_guion)
    cfg = cfg_mod._fusion(cfg, g.get('ajustes', {}))
    carpeta = carpeta_salida(g)
    log = Registro(carpeta / "logs")
    t0 = time.time()
    log.info(f"PROYECTO {carpeta.name}")
    log.info(guion_mod.resumen(g))
    try:
        if etapa in ("todo", "voz", "render"):
            log.info("etapa: voz")
            info_voz = voz.generar(g, cfg, carpeta, motor_voz, forzar, log=log)
        else:
            info_voz = {}

        if etapa in ("todo", "imagenes", "render"):
            log.info("etapa: imágenes")
            rutas = imagenes.generar(g, cfg, carpeta, motor_imagen, forzar,
                                     escena_unica=escena_unica, log=log)
        else:
            rutas = {i: carpeta / "imagenes" / f"{i:02d}.png"
                     for i in range(1, len(g["escenas"]) + 1)}
            rutas = {i: r for i, r in rutas.items() if r.exists()}

        if etapa in ("todo", "render"):
            log.info("etapa: profundidad (parallax)")
            mapas = {}
            if anim in (None, "parallax") and cfg["animacion"]["motor"] == "parallax":
                mapas = profundidad.generar(carpeta, rutas, cfg, log=log)
            log.info("etapa: render de escenas")
            final = render.generar(g, cfg, carpeta, rutas, info_voz, anim_motor=anim,
                                   mapas_prof=mapas, solo_escena=escena_unica,
                                   forzar=forzar, log=log)
            log.ok(f"LISTO {final}")
            return final
        log.ok("etapas solicitadas completadas")
        return None
    except Exception as e:
        log.error(str(e))
        raise
    finally:
        log.info(f"tiempo total: {time.time() - t0:.0f} s")
        log.cerrar()
