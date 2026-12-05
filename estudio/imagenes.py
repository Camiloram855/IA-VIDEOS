"""Motor de imágenes: ilustraciones consistentes por escena.

Motores:
  pollinations -> Flux vía API gratuita (sin clave). Calidad alta, necesita internet.
                  Recorta la franja de marca de agua y reencuadra sin deformar.
  sdxl_local   -> Stable Diffusion XL en tu GPU, ejecutado en .venv-ml (Python 3.12).
                  Funciona sin internet; más lento y con menos consistencia.
  placeholder  -> ilustraciones de prueba hechas con Pillow (sin GPU ni internet).
"""
import hashlib
import json
import random
import subprocess
import sys
import time
import textwrap
import urllib.parse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from .personajes import construir_prompt
from .util import RAIZ, ejecutar, venv_ml_python

FUENTE = "fuentes/Poppins-Bold.ttf"


# ----------------------------------------------------------------- postproceso
def _recorte_y_reencuadre(ruta_png, destino, W, H, recorte_frac):
    """Recorta la marca de agua inferior y reencuadra (cover) sin deformar."""
    img = Image.open(ruta_png).convert("RGB")
    w, h = img.size
    if recorte_frac > 0:
        img = img.crop((0, 0, w, int(h * (1 - recorte_frac))))
        w, h = img.size
    escala = max(W / w, H / h)
    nw, nh = round(w * escala), round(h * escala)
    img = img.resize((nw, nh), Image.LANCZOS)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    img.crop((x0, y0, x0 + W, y0 + H)).save(destino)


# ---------------------------------------------------------------- pollinations
_ULTIMA = [0.0]


def _respetar_cadencia(p, log=None):
    """La capa gratuita limita peticiones por minuto: espera el mínimo entre imágenes."""
    import time as _t
    espera = p.get("pausa_minima", 15.0) - (_t.time() - _ULTIMA[0])
    if espera > 0:
        if log:
            log.info(f"esperando cadencia del servicio ({espera:.0f} s)")
        _t.sleep(espera)


def _pollinations(prompt, cfg, formato, W, H, destino, indice=1, huellas_vistas=None,
                  log=None):
    import hashlib
    import requests
    p = cfg["imagenes"]["pollinations"]
    intentos = p["intentos"]
    ancho, alto = (p["ancho"], p["alto"]) if formato == "short" else (1280, 704)
    url = ("https://image.pollinations.ai/prompt/"
           + urllib.parse.quote(prompt, safe=""))
    params = {"width": ancho, "height": alto, "nologo": "true",
              # semilla por escena: evita que el servicio devuelva su imagen
              # genérica repetida cuando está saturado
              "seed": cfg["imagenes"]["semilla"] + indice * 7919,
              "model": p["modelo"], "safe": "false"}
    temporal = destino.with_suffix(".crudo.jpg")
    modelo = p["modelo"]
    huellas_vistas = huellas_vistas if huellas_vistas is not None else set()
    for intento in range(1, intentos + 1):
        _respetar_cadencia(p, log)
        import time as _t
        _ULTIMA[0] = _t.time()
        try:
            t0 = _t.time()
            r = requests.get(url, params=params, timeout=p["timeout"])
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                contenido = r.content
                huella = hashlib.sha1(contenido).hexdigest()
                if huella in huellas_vistas:
                    if log:
                        log.aviso(f"el servicio devolvió una imagen repetida "
                                  f"(intento {intento}/{intentos})")
                else:
                    temporal.write_bytes(contenido)
                    _recorte_y_reencuadre(temporal, destino, W, H, p["recorte_marca_agua"])
                    temporal.unlink()
                    huellas_vistas.add(huella)
                    if log:
                        log.ok(f"imagen lista en {_t.time() - t0:.0f} s")
                    return
            if log:
                log.aviso(f"pollinations devolvió {r.status_code} (intento {intento}/{intentos}, "
                          f"modelo {modelo})")
            # cuota o saturación: retroceso largo y degradar a modelo rápido
            if r.status_code in (402, 429, 500, 502, 503) and intento >= 3:
                modelo = "turbo"
                params["model"] = modelo
        except Exception as e:
            if log:
                log.aviso(f"pollinations: {type(e).__name__} (intento {intento}/{intentos})")
        _t.sleep(min(8 * intento, 40))
    temporal.unlink(missing_ok=True)
    raise RuntimeError("No pude generar la imagen con Pollinations después de "
                       f"{intentos} intentos. Revisa internet, aumenta 'pausa_minima' en "
                       "config.json o usa --motor-imagen placeholder.")


# ------------------------------------------------------------------ sdxl_local
def _sdxl_local(prompt, guion, cfg, formato, W, H, destino, log=None):
    py = venv_ml_python(cfg)
    if not py:
        raise RuntimeError(
            "sdxl_local necesita el venv de ML (.venv-ml con Python 3.12). "
            "Créalo con: py -3.12 -m venv .venv-ml && .venv-ml\\Scripts\\pip install "
            "torch --index-url https://download.pytorch.org/whl/cu126 "
            "y luego: .venv-ml\\Scripts\\pip install diffusers transformers accelerate safetensors")
    sdxl = cfg["imagenes"]["sdxl"]
    gw, gh = sdxl["resolucion_generacion"][formato]
    semilla = cfg["imagenes"]["semilla"] + int(hashlib.sha256(prompt.encode()).hexdigest()[:8], 16) % 100000
    cmd = [py, RAIZ / "estudio" / "ml" / "sdxl_gen.py",
           "--prompt", prompt, "--negativo", cfg["imagenes"]["negativo"],
           "--ancho", gw, "--alto", gh, "--pasos", sdxl["pasos"],
           "--guidance", sdxl["guidance"], "--semilla", semilla,
           "--modelo", sdxl["modelo"], "--salida", destino.with_suffix(".crudo.png")]
    ipa = sdxl.get("ipadapter", {})
    if ipa.get("activar"):
        from . import personajes
        ref = personajes.referencia_personaje(guion)
        if ref:
            ruta_ref = RAIZ / ref
            if ruta_ref.exists():
                cmd += ["--referencia", ruta_ref, "--ip_escala", ipa.get("escala", 0.65)]
            elif log:
                log.aviso(f"referencia de personaje no encontrada: {ruta_ref}")
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"sdxl_local falló:\n{r.stderr[-1500:]}")
    _recorte_y_reencuadre(destino.with_suffix(".crudo.png"), destino, W, H, 0)
    destino.with_suffix(".crudo.png").unlink(missing_ok=True)


# ---------------------------------------------------------------- placeholder
def _placeholder(i, esc, W, H, destino, raiz):
    rnd = random.Random(i * 7919)
    h = (0.55 + 0.08 * i) % 1.0
    top = tuple(int(c * 255) for c in _hsv(h, 0.55, 0.28))
    bot = tuple(int(c * 255) for c in _hsv((h + 0.08) % 1.0, 0.5, 0.55))
    img = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)],
                fill=tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3)))
    d = ImageDraw.Draw(img)
    r = int(min(W, H) * 0.11)
    cx, cy = rnd.randint(r * 2, W - r * 2), rnd.randint(int(H * 0.12), int(H * 0.35))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(245, 235, 200))
    for capa in range(3):
        base = int(H * (0.55 + 0.1 * capa))
        pts = [(0, H)]
        for x in range(0, W + 1, W // 8):
            pts.append((x, base + rnd.randint(-int(H * 0.05), int(H * 0.05))))
        pts.append((W, H))
        sombra = int(60 - capa * 18)
        d.polygon(pts, fill=(sombra // 2, sombra, sombra // 2 + 10))
    px0, py0 = W // 2, int(H * 0.72)
    s = int(min(W, H) * 0.12)
    d.ellipse([px0 - s // 2, py0 - s * 2, px0 + s // 2, py0 - s], fill=(20, 20, 24))
    d.rounded_rectangle([px0 - s // 2, py0 - s, px0 + s // 2, py0 + s],
                        radius=s // 4, fill=(30, 90, 50))
    fuente_g = ImageFont.truetype(str(raiz / FUENTE), int(min(W, H) * 0.05))
    fuente_p = ImageFont.truetype(str(raiz / FUENTE), int(min(W, H) * 0.028))
    d.text((W * 0.06, H * 0.04), f"PLACEHOLDER · escena {i}", font=fuente_g, fill=(255, 255, 255))
    y = H * 0.04 + min(W, H) * 0.08
    for linea in textwrap.wrap(esc["imagen"], width=int(W / (min(W, H) * 0.02))):
        d.text((W * 0.06, y), linea, font=fuente_p, fill=(220, 220, 220))
        y += min(W, H) * 0.04
    img.save(destino)


def _hsv(h, s, v):
    import colorsys
    return colorsys.hsv_to_rgb(h, s, v)


# ------------------------------------------------------------------ principal
def generar(guion, cfg, carpeta, motor=None, forzar=False, escena_unica=None, log=None):
    """Devuelve {i: ruta_png}. escena_unica regenera solo esa escena."""
    motor = motor or guion.get("motor_imagen") or cfg["imagenes"]["motor"]
    formato = guion["formato"]
    W, H = cfg["formatos"][formato]["w"], cfg["formatos"][formato]["h"]
    meta_ruta = carpeta / "imagenes" / "meta.json"
    meta_ruta.parent.mkdir(parents=True, exist_ok=True)
    meta = json.loads(meta_ruta.read_text()) if meta_ruta.exists() else {}
    rutas = {}
    huellas = set()   # detecta imágenes repetidas del servicio en esta tanda

    for i, esc in enumerate(guion["escenas"], 1):
        if escena_unica and i != escena_unica:
            continue
        destino = carpeta / "imagenes" / f"{i:02d}.png"
        prompt = construir_prompt(guion, cfg, esc)
        origen = None
        dependencias = dict(cfg['imagenes'])
        if motor == "importadas":
            origen = (RAIZ / esc.get("archivo_imagen", "")).resolve()
            if not origen.is_relative_to(RAIZ.resolve()) or not origen.is_file():
                raise RuntimeError(f"Escena {i}: archivo_imagen debe señalar una imagen existente dentro del proyecto.")
            dependencias['archivo_sha256'] = hashlib.sha256(origen.read_bytes()).hexdigest()
        if motor == "sdxl_local":
            from .personajes import referencia_personaje
            ref = referencia_personaje(guion)
            if ref and (RAIZ / ref).is_file():
                dependencias['referencia_sha256'] = hashlib.sha256((RAIZ / ref).read_bytes()).hexdigest()
        huella = hashlib.sha256(
            f"{motor}|{W}x{H}|{prompt}|{json.dumps(dependencias, sort_keys=True)}".encode()).hexdigest()
        rutas[i] = destino
        if not forzar and destino.exists() and meta.get(destino.name) == huella:
            continue
        if log:
            log.progreso_escena(f"imagen {i}/{len(guion['escenas'])} ({motor})")
        if motor == "importadas":
            _recorte_y_reencuadre(origen, destino, W, H, 0)
        elif motor == "placeholder":
            _placeholder(i, esc, W, H, destino, RAIZ)
        elif motor == "pollinations":
            _pollinations(prompt, cfg, formato, W, H, destino, indice=i,
                          huellas_vistas=huellas, log=log)
        elif motor == "sdxl_local":
            _sdxl_local(prompt, guion, cfg, formato, W, H, destino, log=log)
        else:
            raise RuntimeError(f"Motor de imágenes desconocido: {motor}")
        meta[destino.name] = huella
        temporal_meta = meta_ruta.with_suffix('.tmp')
        temporal_meta.write_text(json.dumps(meta, indent=1))
        temporal_meta.replace(meta_ruta)
        if log:
            log.aviso("prompt: " + prompt[:140])

    meta_ruta.write_text(json.dumps(meta, indent=1))
    return rutas
