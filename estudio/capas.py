"""Animación local por capas RGBA y efectos ambientales, sin regenerar el dibujo."""
import hashlib
import json
import math
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from .util import RAIZ
from .animacion import _codificador_y_args

VERSION = 1


def ruta_activo(nombre):
    p = (RAIZ / nombre).resolve()
    if not p.is_relative_to(RAIZ.resolve()) or not p.is_file():
        raise ValueError(f'Capa inexistente o fuera del proyecto: {nombre}')
    return p


def huella(esc):
    datos = {'version': VERSION, 'capas': esc.get('capas'), 'ambiente': esc.get('ambiente')}
    for clave in ('fondo', 'sujeto'):
        if esc.get('capas', {}).get(clave):
            datos[clave] = hashlib.sha256(ruta_activo(esc['capas'][clave]).read_bytes()).hexdigest()
    return json.dumps(datos, sort_keys=True)


def fotogramas(imagen, esc, n, fps, W, H):
    capas = esc.get('capas', {})
    fondo = ruta_activo(capas['fondo']) if capas else imagen
    with Image.open(fondo) as im:
        base = ImageOps.fit(im.convert('RGB'), (W, H), method=Image.Resampling.LANCZOS)
    sprite = None
    if capas:
        with Image.open(ruta_activo(capas['sujeto'])) as im:
            sprite = im.convert('RGBA')
        bbox = sprite.getchannel('A').getbbox()
        if not bbox or sprite.getchannel('A').getextrema()[0] == 255:
            raise ValueError('La capa de personaje debe tener transparencia real.')
        sprite = sprite.crop(bbox)
        x, y, w, h = capas['caja']
        sw, sh = round(w * W), round(h * H)
        sprite = sprite.resize((sw, sh), Image.Resampling.LANCZOS)
    rnd = np.random.default_rng(31)
    lluvia = rnd.random((90, 3))
    for frame in range(n):
        t = frame / fps
        lienzo = base.copy().convert('RGBA')
        if sprite is not None:
            respirar = math.sin(t * 2 * math.pi / 3.2)
            alto = round(sh * (1 + 0.016 * respirar))
            actual = sprite.resize((sw, alto), Image.Resampling.BICUBIC)
            dx = 0
            if capas.get('tipo') == 'temblor':
                dx = round(W * (0.006 * math.sin(t * 1.8) + 0.001 * math.sin(t * 17)))
            lienzo.alpha_composite(actual, (round(x*W)+dx, round(y*H)+sh-alto))
        ambiente = esc.get('ambiente')
        if ambiente == 'lluvia':
            overlay = Image.new('RGBA', (W, H))
            d = ImageDraw.Draw(overlay)
            limite = W if esc.get('plano') == 'general' else W * 0.49
            for rx, ry, rz in lluvia:
                px = (rx * limite - t * 38) % limite
                py = (ry * H + t * (240 + rz * 130)) % H
                largo = 8 + rz * 20
                d.line((px, py, px-5, py+largo), fill=(155, 192, 225, 45+int(rz*45)), width=1)
            lienzo = Image.alpha_composite(lienzo, overlay)
        elif ambiente == 'notificaciones':
            glow = Image.new('RGBA', (W, H))
            d = ImageDraw.Draw(glow)
            pulso = (0.5 + 0.5 * math.sin(t * 4.2)) ** 3
            d.ellipse((W*.45, H*.12, W*.94, H*.88), fill=(230, 45, 38, int(24*pulso)))
            glow = glow.filter(ImageFilter.GaussianBlur(W*.025))
            lienzo = Image.alpha_composite(lienzo, glow)
        # La cámara permanece fija: el movimiento viene de personaje y ambiente.
        yield lienzo.convert('RGB').tobytes()


def renderizar(imagen, esc, destino, n, fps, cfg, formato, extra_vf=''):
    W, H = cfg['formatos'][formato]['w'], cfg['formatos'][formato]['h']
    escala = min(1.0, 1600 / W)
    wc, hc = round(W*escala), round(H*escala)
    vf = f'scale={W}:{H}:flags=lanczos'
    if extra_vf:
        vf += ',' + extra_vf
    vf += ',format=yuv420p'
    cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo',
           '-pix_fmt', 'rgb24', '-s', f'{wc}x{hc}', '-r', str(fps), '-i', '-',
           '-vf', vf, '-frames:v', str(n)] + _codificador_y_args(cfg) + [str(destino)]
    # Archivo de log evita bloquear el pipe si ffmpeg escribe un error extenso.
    with open(destino.with_suffix('.ffmpeg.log'), 'wb+') as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=log, cwd=RAIZ)
        try:
            for frame in fotogramas(imagen, esc, n, fps, wc, hc):
                proc.stdin.write(frame)
            proc.stdin.close()
            codigo = proc.wait()
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        if codigo:
            log.seek(0)
            raise RuntimeError(log.read().decode('utf-8', 'replace')[-2000:])
