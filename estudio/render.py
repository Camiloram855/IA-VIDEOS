"""Render por escena y ensamblado final.

Escena: movimiento (parallax 2.5D o Ken Burns con easing) + grado de color
cinematográfico + viñeta + grano sutil + subtítulos quemados.
Final: cadena de transiciones xfade entre escenas + línea de audio construida
en numpy (voz posicionada por escena, efectos, música con ducking) y
normalización EBU R128 (loudnorm) a -14 LUFS como YouTube.
"""
import hashlib
import json
import shutil
import subprocess
import wave

import numpy as np

from . import animacion, audio_post, subtitulos, capas
from .util import RAIZ, ejecutar, rel

EFECTOS = ["zoom_in", "pan_izq", "zoom_out", "pan_der"]
TASA = 44100
GRADO = ("vignette=PI/4.5:mode=backward,eq=contrast=1.06:saturation=1.14:"
         "gamma=0.99,noise=alls=3:allf=t")


def _duracion_escena(esc, dur_voz, cfg, trans_d):
    pausa = max(cfg["pausa_entre_escenas"], trans_d if cfg["transiciones"]["activar"] else 0)
    return dur_voz + pausa + esc.get("pausa", 0)


# ---------------------------------------------------------------------- escena
def _render_escena(i, esc, imagen, voz_info, formato, cfg, carpeta,
                   anim_motor, mapa_prof, forzar, log):
    fps = cfg["fps"]
    W, H = cfg["formatos"][formato]["w"], cfg["formatos"][formato]["h"]
    trans_d = cfg["transiciones"]["duracion"]
    dur = _duracion_escena(esc, voz_info["duracion"], cfg, trans_d)
    n = max(2, round(dur * fps))
    dir_esc = carpeta / "escenas"
    destino = dir_esc / f"{i:02d}.mp4"
    uso_parallax = (anim_motor == "parallax" and mapa_prof.get(i))
    uso_capas = anim_motor == 'capas' and (esc.get('capas') or esc.get('ambiente'))

    if uso_parallax:
        efecto = "parallax"
        entrada = ["-i", rel(imagen)]
        vf_mov = None
    else:
        efecto = esc.get("movimiento") or EFECTOS[(i - 1) % len(EFECTOS)]
        if esc.get("movimiento") == "parallax":
            efecto = EFECTOS[(i - 1) % len(EFECTOS)]
        entrada = ["-loop", "1", "-i", rel(imagen)]
        vf_mov = animacion.filtro_kenburns(efecto, n, W, H, fps, cfg)

    huella_ruta = dir_esc / f"{i:02d}.huella"
    ass_txt = ""
    ass_ruta = dir_esc / f"{i:02d}.ass"
    if cfg["subtitulos"]["activar"]:
        subtitulos.construir(esc, voz_info, formato, cfg, W, H, ass_ruta)
        ass_txt = ass_ruta.read_text(encoding="utf-8")
    elif ass_ruta.exists():
        ass_txt = ""

    huella = hashlib.sha1("|".join([
        efecto, str(n), f"{W}x{H}", str(fps), vf_mov or "parallax",
        str(imagen.stat().st_mtime_ns), str(mapa_prof.get(i)),
        ass_txt, GRADO, capas.huella(esc) if uso_capas else '']).encode()).hexdigest()
    if not forzar and destino.exists() and huella_ruta.exists() and huella_ruta.read_text() == huella:
        return n / fps

    if log:
        log.progreso_escena(f"render escena {i} ({'capas' if uso_capas else efecto})")

    if uso_capas:
        vf_subs = GRADO
        if ass_txt:
            vf_subs += f",subtitles=filename='{rel(ass_ruta)}':fontsdir='fuentes'"
        capas.renderizar(imagen, esc, destino, n, fps, cfg, formato, vf_subs)
        huella_ruta.write_text(huella)
        return n / fps

    if uso_parallax:
        vf_subs = f"{GRADO}"
        if ass_txt:
            vf_subs += f",subtitles=filename='{rel(ass_ruta)}':fontsdir='fuentes'"
        animacion.render_parallax(imagen, mapa_prof[i], destino, n, fps, cfg,
                                  extra_vf=vf_subs, formato=formato)
        huella_ruta.write_text(huella)
        return n / fps

    vf = vf_mov + f",{GRADO}"
    if ass_txt:
        vf += f",subtitles=filename='{rel(ass_ruta)}':fontsdir='fuentes'"
    vf += ",format=yuv420p"
    cmd = (["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + entrada +
           ["-vf", vf, "-frames:v", str(n), "-t", f"{dur:.4f}"]
           + animacion._codificador_y_args(cfg) + ["-r", str(fps), str(destino)])
    ejecutar(cmd, cwd=RAIZ)
    huella_ruta.write_text(huella)
    return n / fps


# ------------------------------------------------------------- audio en numpy
def _decodificar_mono(ruta):
    r = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(ruta), "-f", "f32le",
         "-ac", "1", "-ar", str(TASA), "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"No decodifico audio: {ruta}")
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def _media_movil(datos, w):
    """Media móvil O(n) con suma acumulada (np.convolve sería O(n·w): minutos)."""
    w = max(1, int(w))
    borde = np.concatenate(([0.0], np.cumsum(datos)))
    media = (borde[w:] - borde[:-w]) / w
    return np.pad(media, (w // 2, len(datos) - len(media) - w // 2),
                  mode="edge")[:len(datos)]


def _envolvente(voz, ventana_seg=0.35):
    """RMS con ventana móvil, suavizada (para el ducking de la música)."""
    w = int(TASA * ventana_seg)
    rms = np.sqrt(_media_movil(voz ** 2, w))
    return _media_movil(rms, w) / (rms.max() + 1e-9)


def _mezclar_audio(guion, cfg, carpeta, duraciones_escena, inicio_escena, log):
    """Construye la línea de audio completa: voz + SFX + música con ducking."""
    n = len(guion["escenas"])
    total = int((sum(duraciones_escena.values())) * TASA) + TASA
    pista = np.zeros(total, dtype=np.float32)

    for i, esc in enumerate(guion["escenas"], 1):
        # el WAV de voz; los .palabras.json son alineación, no audio
        origen = (carpeta / "audio") / f"{i:02d}.wav"
        if not origen.exists():
            origen = next((carpeta / "audio").glob(f"{i:02d}.*"))
        voz = _decodificar_mono(origen)
        i0 = int(inicio_escena[i] * TASA)
        i1 = min(i0 + len(voz), total)
        if i1 > i0:
            pista[i0:i1] += voz[:i1 - i0] * 0.95
        sfx_nombre = esc.get("sfx", "") or (cfg["audio"].get("sfx_por_transicion", "")
                                            if cfg["transiciones"]["activar"] else "")
        if sfx_nombre and sfx_nombre not in ("ninguno",):
            ruta_sfx = audio_post.obtener(sfx_nombre, carpeta / "sfx")
            if ruta_sfx:
                sfx = _decodificar_mono(ruta_sfx)
                j0 = i0
                j1 = min(j0 + len(sfx), total)
                pista[j0:j1] += sfx[:j1 - j0] * cfg["audio"].get("volumen_sfx", 0.55)

    salida = carpeta / "_voz_mezcla.wav"
    if not cfg["musica"].get("activar", True):
        _guardar_wav(salida, pista)
        return salida

    genero = guion.get("genero_musica") or "tension"
    musica_ruta = RAIZ / cfg["musica"]["archivo"]
    if not musica_ruta.exists():
        from . import musica_gen
        musica_ruta = musica_gen.obtener(genero, cfg, log=log)
    if not musica_ruta:
        if log:
            log.aviso("sin música de fondo")
        _guardar_wav(salida, pista)
        return salida

    base = _decodificar_mono(musica_ruta)
    if len(base) < total:
        repeticiones = int(np.ceil(total / len(base)))
        base = np.tile(base, repeticiones)
    base = base[:total]

    vol = cfg["musica"]["volumen"]
    if cfg["audio"].get("ducking", True):
        env = _envolvente(pista)
        factor = 1.0 - 0.78 * np.clip(env / 0.35, 0, 1)     # hasta -13 dB con la voz
        music_gain = vol * (0.35 + 0.65 * factor)
        fade = np.ones(total)
        f = int(1.2 * TASA)
        fade[:f] = np.linspace(0, 1, f)
        base = base * music_gain * fade
    else:
        base = base * vol

    mezcla = pista + base
    pico = np.abs(mezcla).max() + 1e-9
    if pico > 0.97:
        mezcla *= 0.97 / pico
    _guardar_wav(salida, mezcla)
    return salida


def _guardar_wav(ruta, mono):
    datos = np.clip(mono, -1.0, 1.0)
    with open(ruta, "wb") as f:
        w = wave.open(f, "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TASA)
        w.writeframes((datos * 32767).astype(np.int16).tobytes())
        w.close()


# ------------------------------------------------------------------ ensamblado


def _ensamblar(guion, cfg, carpeta, duraciones_escena, log):
    dir_esc = carpeta / "escenas"
    trans_d = cfg["transiciones"]["duracion"]
    escenas = list(duraciones_escena.keys())
    n = len(escenas)

    # posiciones de inicio de cada escena en la línea de tiempo final
    inicio_escena, acumulado = {1: 0.0}, 0.0
    for idx, i in enumerate(escenas):
        acumulado += duraciones_escena[i]
        if idx + 1 < len(escenas):
            siguiente = escenas[idx + 1]
            inicio_escena[siguiente] = acumulado - (idx + 1) * trans_d
    dur_total = acumulado - (n - 1) * trans_d if cfg["transiciones"]["activar"] else acumulado

    audio_mezcla = _mezclar_audio(guion, cfg, carpeta, duraciones_escena,
                                  {k: inicio_escena[k] for k in duraciones_escena}, log)

    final = carpeta / "final.mp4"
    tmp = carpeta / "_final_tmp.mp4"
    script = carpeta / "escenas" / "filtros.txt"

    if n == 1:
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-i", rel(dir_esc / f"{escenas[0]:02d}.mp4"), "-i", rel(audio_mezcla),
               "-map", "0:v", "-map", "1:a"]
        if cfg["audio"].get("normalizar", True):
            cmd += ["-af", f"loudnorm=I={cfg['audio'].get('lufs', -14)}:TP=-1.5:LRA=11,"
                            f"aresample={TASA}"]
        cmd += ["-c:v", "copy", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
                "-t", f"{dur_total:.4f}", "-movflags", "+faststart", tmp]
        ejecutar(cmd, cwd=RAIZ)
        tmp.replace(final)
        return final

    if cfg["transiciones"]["activar"]:
        tipos = cfg["transiciones"]["tipos"]
        lineas, cadena, offset = [], "[0:v]", 0.0
        for idx in range(1, n):
            i_prev, i_act = escenas[idx - 1], escenas[idx]
            offset += duraciones_escena[i_prev]
            offset -= trans_d
            tipo = tipos[(idx - 1) % len(tipos)]
            salida = f"[v{idx}]" if idx < n - 1 else "[vout]"
            lineas.append(
                f"{cadena}[{idx}:v]xfade=transition={tipo}:duration={trans_d:.3f}:"
                f"offset={offset:.3f}{salida}")
            cadena = salida
        script.write_text(";\n".join(lineas), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        for i in escenas:
            cmd += ["-i", rel(dir_esc / f"{i:02d}.mp4")]
        cmd += ["-i", rel(audio_mezcla), "-/filter_complex", rel(script),
                "-map", "[vout]", "-map", f"{n}:a"]
    else:
        lista = dir_esc / "lista_video.txt"
        lista.write_text("".join(f"file '{i:02d}.mp4'\n" for i in escenas), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
               "-f", "concat", "-safe", "0", "-i", rel(lista),
               "-i", rel(audio_mezcla), "-map", "0:v", "-map", "1:a", "-c:v", "copy"]

    if cfg["audio"].get("normalizar", True):
        cmd += ["-af", f"loudnorm=I={cfg['audio'].get('lufs', -14)}:TP=-1.5:LRA=11,"
                       f"aresample={TASA}",
                "-ac", "2", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-ac", "2", "-c:a", "aac", "-b:a", "192k"]
    cmd += (["-c:v", "h264_nvenc", "-cq", "21", "-maxrate", "10M", "-bufsize", "16M",
             "-preset", "p5"]
            if animacion._codificador_y_args(cfg)[1] == "h264_nvenc"
            else ["-c:v", "libx264", "-crf", "20", "-maxrate", "10M", "-bufsize", "16M"])
    # xfade negocia yuv444p; forzar 4:2:0 para reproductores móviles y web.
    cmd += ["-pix_fmt", "yuv420p", "-profile:v", "high",
            "-t", f"{dur_total:.4f}", "-movflags", "+faststart", tmp]
    if not shutil.which("ffmpeg"):
        raise SystemExit("FFmpeg no disponible")
    ejecutar_nvenc_seguro(cmd, cwd=RAIZ)
    tmp.replace(final)
    return final


def ejecutar_nvenc_seguro(cmd, **kw):
    """Reintenta el ensamblado con libx264 si NVENC falla."""
    try:
        ejecutar(cmd, **kw)
    except RuntimeError as e:
        if "h264_nvenc" not in cmd:
            raise
        sin_nvenc = []
        saltar = False
        for x in cmd:
            if saltar:
                saltar = False
                continue
            if x == "-preset":
                saltar = True
                continue
            if x == "-cq":
                sin_nvenc += ["-crf", "18"]
                saltar = True
                continue
            sin_nvenc.append(x)
        i = sin_nvenc.index("h264_nvenc")
        sin_nvenc[i] = "libx264"
        sin_nvenc[sin_nvenc.index("-crf") + 1] = "18"
        ejecutar(sin_nvenc, **kw)


# -------------------------------------------------------------------- generar
def generar(guion, cfg, carpeta, rutas_imagenes, info_voz, anim_motor=None,
            mapas_prof=None, solo_escena=None, forzar=False, log=None):
    anim_motor = anim_motor or cfg["animacion"]["motor"]
    mapas_prof = mapas_prof or {}
    formato = guion["formato"]
    duraciones_escena = {}
    total = len(guion["escenas"])
    for i, esc in enumerate(guion["escenas"], 1):
        if solo_escena and i != solo_escena:
            continue
        duraciones_escena[i] = _render_escena(
            i, esc, rutas_imagenes[i], info_voz[i], formato, cfg, carpeta,
            anim_motor, mapas_prof, forzar, log)
    if solo_escena:
        return carpeta / "escenas" / f"{solo_escena:02d}.mp4"
    if log:
        log.info("ensamblando transiciones y audio final")
    return _ensamblar(guion, cfg, carpeta, duraciones_escena, log)
