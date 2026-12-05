"""Motor de animación por escena.

kenburns -> zoom/paneo suavizado con easing y supersampleo (sin jitter).
parallax  -> 2.5D real: usa el mapa de profundidad para mover cerca/lejos
             a distinta velocidad. Genera los fotogramas con numpy y los
             envía a ffmpeg por stdin (sin archivos temporales).
"""
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

from .util import RAIZ, rel

SINTAXIS_FILTRO = None  # se construye en render


# ------------------------------------------------------------------ kenburns
def _easing_expr(zoom, n):
    """Zoom con easing cuadrático (suaviza inicio y fin, evita el salto de zoompan)."""
    p = f"min(on/{max(1, n - 1)},1)"
    suave = f"({p}*{p}*(3-2*{p}))"       # smoothstep
    return suave, zoom


def filtro_kenburns(efecto, n, W, H, fps, cfg):
    kb = cfg["animacion"]["kenburns"]
    z = kb["zoom"]
    suave, z = _easing_expr(z, n)
    centro_y = "y='ih/2-(ih/zoom/2)'"
    if efecto == "zoom_in":
        zp = f"z='1+{z}*{suave}':x='iw/2-(iw/zoom/2)':{centro_y}"
    elif efecto == "zoom_out":
        zp = f"z='{1 + z}-{z}*{suave}':x='iw/2-(iw/zoom/2)':{centro_y}"
    elif efecto == "pan_izq":
        zp = f"z='{1 + z}':x='(iw-iw/zoom)*(1-{suave})':{centro_y}"
    else:
        zp = f"z='{1 + z}':x='(iw-iw/zoom)*{suave}':{centro_y}"
    s = kb["supermuestreo"]
    return (f"scale={s * W}:{s * H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={s * W}:{s * H},"
            f"zoompan={zp}:d={n}:s={W}x{H}:fps={fps}")


# ------------------------------------------------------------------- parallax
def _cargar_parallax(ruta_imagen, ruta_profundidad, W, H, escala_calculo):
    img = Image.open(ruta_imagen).convert("RGB")
    w, h = img.size
    escala = max(W / w, H / h)
    nw, nh = round(w * escala), round(h * escala)
    img = img.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    img = img.crop((x0, y0, x0 + W, y0 + H))

    if escala_calculo < 1.0:
        Wc, Hc = round(W * escala_calculo), round(H * escala_calculo)
    else:
        Wc, Hc = W, H
    img_peq = img.resize((Wc, Hc), Image.LANCZOS)
    datos = np.asarray(img_peq, dtype=np.uint8)

    prof = Image.open(ruta_profundidad).convert("L").resize((Wc, Hc), Image.LANCZOS)
    prof = prof.filter(ImageFilter.GaussianBlur(radius=max(2, Wc // 200)))
    d = np.asarray(prof, dtype=np.float32) / 255.0
    d = d - 0.5                                  # cerca positivo, lejos negativo

    ys, xs = np.meshgrid(np.arange(Hc, dtype=np.float32),
                         np.arange(Wc, dtype=np.float32), indexing="ij")
    return datos, d, xs, ys, Wc, Hc


def _fotogramas_parallax(datos, d, xs, ys, Wc, Hc, n_frames, par):
    """Generador de fotogramas RGB24 con desplazamiento por profundidad."""
    amplitud = par["amplitud"] * (Wc / 1080.0)     # escala con la resolución
    zoom = 1.0 + par["zoom"]
    zs = np.linspace(1.0, zoom, n_frames)
    # barrido de cámara: ease in-out
    fases = (np.arange(n_frames) / max(1, n_frames - 1))
    barrido = fases * fases * (3 - 2 * fases)      # smoothstep 0..1
    for i in range(n_frames):
        desplaz = amplitud * (barrido[i] - 0.5)    # -A/2 .. +A/2
        mapa_x = desplaz * d
        z = zs[i]
        cx, cy = Wc / 2.0, Hc / 2.0
        fuente_x = (xs - cx) / z + cx - mapa_x
        fuente_y = (ys - cy) / z + cy - (desplaz * 0.18) * d * 0.4
        xi = np.clip(np.rint(fuente_x), 0, Wc - 1).astype(np.int32)
        yi = np.clip(np.rint(fuente_y), 0, Hc - 1).astype(np.int32)
        yield datos[yi, xi].tobytes()


def _codificador_y_args(cfg):
    """Elige h264_nvenc (GPU) si el ffmpeg lo soporta; si no libx264. Con caché."""
    global _NVENC
    if _NVENC is None:
        try:
            r = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                               capture_output=True, text=True)
            _NVENC = "h264_nvenc" in r.stdout
        except Exception:
            _NVENC = False
    if _NVENC:
        return ["-c:v", "h264_nvenc", "-cq", "20", "-maxrate", "10M", "-bufsize", "16M",
                "-preset", "p5", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-crf", "19", "-maxrate", "10M", "-bufsize", "16M",
            "-preset", "veryfast", "-pix_fmt", "yuv420p"]


_NVENC = None



def render_parallax(ruta_imagen, ruta_profundidad, destino, n_frames, fps, cfg,
                    extra_vf="", formato="short", log=None):
    """Renderiza la escena con movimiento parallax a un mp4."""
    par = cfg["animacion"]["parallax"]
    W, H = cfg["formatos"][formato]["w"], cfg["formatos"][formato]["h"]
    datos, d, xs, ys, Wc, Hc = _cargar_parallax(
        ruta_imagen, ruta_profundidad, W, H, par.get("escala_calculo", 0.5))

    escala_up = f"scale={W}:{H}:flags=lanczos," if (Wc, Hc) != (W, H) else ""
    vf = f"{escala_up}format=yuv420p" + (("," + extra_vf) if extra_vf else "")
    cmd = (["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{Wc}x{Hc}",
            "-r", str(fps), "-i", "-",
            "-vf", vf, "-frames:v", str(n_frames)]
           + _codificador_y_args(cfg) + ["-r", str(fps), str(destino)])
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for fotograma in _fotogramas_parallax(datos, d, xs, ys, Wc, Hc, n_frames, par):
            proc.stdin.write(fotograma)
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg parallax falló: {err[-1200:]}")
    except BrokenPipeError:
        raise RuntimeError("ffmpeg cerró la entrada durante el parallax.")
    return True
