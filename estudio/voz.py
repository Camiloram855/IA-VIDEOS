"""Motor de voz con tiempos reales por palabra.

Motores:
  supertonic -> Supertonic 3 local (ONNX, etiquetas <breath>/<sigh> nativas,
                uso comercial OK). Corre en .venv-ml vía subproceso y usa
                `direccion_voz` para la partitura de interpretación.
                Los timestamps de palabra se obtienen con alineación forzada
                (faster-whisper) -> audio/NN.palabras.json.
  edge       -> voz neuronal gratuita de Microsoft (edge-tts, internet).
                Guarda además los límites de palabra exactos para los subtítulos.
  silencio   -> audio mudo estimado, solo para probar el pipeline sin internet.
"""
import asyncio
import hashlib
import json
import subprocess
import difflib
import re
import unicodedata
from pathlib import Path

from . import direccion_voz
from .util import RAIZ, ejecutar, duracion, venv_ml_python

PALABRAS_POR_SEGUNDO = 2.6  # solo para el motor "silencio"


def palabras_literales(texto, palabras, dur):
    """Conserva el guion; ASR aporta tiempos, nunca reescribe subtítulos."""
    objetivo = texto.split()
    if not palabras:
        return _palabras_fallback(texto, dur)
    def clave(s):
        s = unicodedata.normalize('NFKD', s.lower())
        return re.sub(r'[^a-z0-9]', '', s)
    comparador = difflib.SequenceMatcher(None, [clave(p['p']) for p in palabras],
                                       [clave(p) for p in objetivo], autojunk=False)
    resultado = []
    for operacion, a, b, c, d in comparador.get_opcodes():
        if operacion == 'equal':
            resultado.extend(dict(palabras[a + j], p=objetivo[c + j]) for j in range(d-c))
        elif c < d:
            inicio = palabras[a]['t0'] if a < b else (palabras[a-1]['t1'] if a else 0)
            fin = palabras[b-1]['t1'] if a < b else (palabras[a]['t0'] if a < len(palabras) else dur)
            fin = max(inicio, fin)
            for j, palabra in enumerate(objetivo[c:d]):
                resultado.append({'p': palabra, 't0': inicio+(fin-inicio)*j/(d-c),
                                  't1': inicio+(fin-inicio)*(j+1)/(d-c)})
    return resultado


def _perfil_emocion(cfg, esc):
    perfil = cfg["voz"].get("por_emocion", {}).get(esc.get("emocion", "neutral"), {})
    velocidad = perfil.get("velocidad", cfg["voz"]["velocidad"])
    tono = perfil.get("tono", cfg["voz"].get("tono", "+0Hz"))
    return velocidad, tono


async def _edge(texto, voz, velocidad, tono, destino):
    import edge_tts
    c = edge_tts.Communicate(texto, voz, rate=velocidad, pitch=tono, boundary="WordBoundary")
    audio = bytearray()
    palabras = []
    async for tramo in c.stream():
        if tramo["type"] == "audio":
            audio.extend(tramo["data"])
        elif tramo["type"] == "WordBoundary":
            palabras.append({
                "p": tramo["text"],
                "t0": tramo["offset"] / 1e7,
                "t1": (tramo["offset"] + tramo["duration"]) / 1e7,
            })
    destino.write_bytes(bytes(audio))
    return palabras


def _silencio(texto, destino):
    seg = max(1.5, len(texto.split()) / PALABRAS_POR_SEGUNDO)
    ejecutar(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
              "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
              "-t", f"{seg:.2f}", destino])


def _palabras_fallback(texto, dur_voz):
    """Estimación proporcional cuando la voz no entrega límites de palabra."""
    palabras = texto.split()
    total = sum(len(p) + 1 for p in palabras) or 1
    out, t = [], 0.0
    for p in palabras:
        d = dur_voz * (len(p) + 1) / total
        out.append({"p": p, "t0": t, "t1": t + d * 0.92})
        t += d
    return out


def _huella_supertonic(cfg, esc, partitura):
    st = cfg["voz"].get("supertonic", {})
    base = json.dumps(partitura, ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(
        f"supertonic|{st.get('voz')}|{st.get('idioma')}|{st.get('recortar_silencios', False)}|{base}".encode()
    ).hexdigest()


def _texto_pronunciado(partitura):
    """Texto que se pronuncia (etiquetas <...> fuera)."""
    return " ".join(direccion_voz.texto_limpio(t["texto"]).strip()
                    for t in partitura["segmentos"])


def _sub_ok(proc, etapa):
    if proc.returncode != 0:
        raise RuntimeError(f"Motor de voz ({etapa}) falló:\n{proc.stderr[-1500:]}")


def _lote_supertonic(pendientes, cfg, carpeta, log):
    """Genera y alinea todas las escenas pendientes con 2 subprocesos."""
    py = venv_ml_python(cfg)
    if not py:
        raise RuntimeError(
            "supertonic necesita el venv de ML (.venv-ml con Python 3.12). "
            "Créalo con: py -3.12 -m venv .venv-ml y luego "
            ".venv-ml\\Scripts\\pip install supertonic faster-whisper")
    st = cfg["voz"].get("supertonic", {})
    audio = carpeta / "audio"

    # 1) síntesis (una carga del modelo para todo el guion)
    tareas_gen = [
        {"salida": str(destino), "tramos": partitura["segmentos"],
         "recortar_silencios": st.get('recortar_silencios', False)}
        for (_, destino, _, _, partitura) in pendientes
    ]
    ruta_tareas = audio / "_tareas_supertonic.json"
    ruta_tareas.write_text(json.dumps(tareas_gen, ensure_ascii=False), encoding="utf-8")
    if log:
        log.aviso(f"voz supertonic: {len(tareas_gen)} escena(s) "
                  f"(voz {st.get('voz', 'F2')})")
    r = subprocess.run(
        [str(py), str(RAIZ / "estudio" / "ml" / "voz_supertonic.py"),
         "--tareas", str(ruta_tareas), "--voz", st.get("voz", "F2"),
         "--lang", st.get("idioma", "es")],
        capture_output=True, text=True)
    _sub_ok(r, "síntesis")

    # 2) alineación forzada -> NN.palabras.json (subtítulos sincronizados)
    tareas_al = [
        {"audio": str(destino), "texto": _texto_pronunciado(partitura),
         "salida": str(palabras_ruta)}
        for (_, destino, palabras_ruta, _, partitura) in pendientes
    ]
    ruta_al = audio / "_tareas_alinear.json"
    ruta_al.write_text(json.dumps(tareas_al, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(
        [str(py), str(RAIZ / "estudio" / "ml" / "alinear.py"), "--tareas", str(ruta_al)],
        capture_output=True, text=True)
    if r.returncode != 0 and log:
        log.aviso(f"alineación falló (subtítulos por estimación): {r.stderr[-300:]}")

    ruta_tareas.unlink(missing_ok=True)
    ruta_al.unlink(missing_ok=True)


def generar(guion, cfg, carpeta, motor=None, forzar=False, log=None):
    """Devuelve {i: {"duracion": s, "palabras": [{p, t0, t1}, ...]}}."""
    motor = motor or cfg["voz"]["motor"]
    audio = carpeta / "audio"
    meta_ruta = audio / "meta.json"
    meta = json.loads(meta_ruta.read_text()) if meta_ruta.exists() else {}
    resultado = {}
    pendientes = []   # (i, destino, palabras_ruta, huella, partitura|None)

    # ---- 1) decidir qué está en caché
    for i, esc in enumerate(guion["escenas"], 1):
        ext = "mp3" if motor == "edge" else "wav"
        destino = audio / f"{i:02d}.{ext}"
        palabras_ruta = audio / f"{i:02d}.palabras.json"
        partitura = None
        if motor == "supertonic":
            partitura = direccion_voz.dirigir_escena(esc, cfg)
            huella = _huella_supertonic(cfg, esc, partitura)
        elif motor == "edge":
            velocidad, tono = _perfil_emocion(cfg, esc)
            huella = hashlib.sha1(
                f"edge|{cfg['voz']['nombre']}|{velocidad}|{tono}|{esc['texto']}".encode()
            ).hexdigest()
        else:
            huella = hashlib.sha1(f"silencio|{esc['texto']}".encode()).hexdigest()
        cache_ok = (not forzar and destino.exists()
                    and meta.get(destino.name) == huella and palabras_ruta.exists())
        if cache_ok:
            resultado[i] = {"duracion": duracion(destino),
                            "palabras": json.loads(palabras_ruta.read_text(encoding="utf-8"))}
        else:
            pendientes.append((i, destino, palabras_ruta, huella, partitura))

    # ---- 2) generar lo pendiente
    if pendientes:
        if log:
            log.progreso_escena(f"voz {motor}: {len(pendientes)} escena(s)")
        if motor == "supertonic":
            _lote_supertonic(pendientes, cfg, carpeta, log)
        for (i, destino, palabras_ruta, huella, partitura) in pendientes:
            if motor == "edge":
                esc = guion["escenas"][i - 1]
                velocidad, tono = _perfil_emocion(cfg, esc)
                palabras = asyncio.run(_edge(esc["texto"], cfg["voz"]["nombre"],
                                             velocidad, tono, destino))
                if not palabras:
                    palabras = _palabras_fallback(esc["texto"], duracion(destino))
                    if log:
                        log.aviso(f"escena {i}: sin límites de palabra, usando estimación")
            elif motor == "supertonic":
                esc = guion["escenas"][i - 1]
                if palabras_ruta.exists():
                    palabras = json.loads(palabras_ruta.read_text(encoding="utf-8"))
                    if log:
                        log.aviso(f"escena {i}: {len(palabras)} palabras alineadas")
                else:
                    palabras = _palabras_fallback(_texto_pronunciado(partitura),
                                                  duracion(destino))
                    if log:
                        log.aviso(f"escena {i}: sin alineación, usando estimación")
            else:
                esc = guion["escenas"][i - 1]
                _silencio(esc["texto"], destino)
                palabras = _palabras_fallback(esc["texto"], duracion(destino))
            palabras_ruta.write_text(json.dumps(palabras, ensure_ascii=False),
                                     encoding="utf-8")
            meta[destino.name] = huella
            resultado[i] = {"duracion": duracion(destino), "palabras": palabras}

    for i, info in resultado.items():
        esc = guion['escenas'][i - 1]
        if esc.get('texto_literal'):
            info['palabras'] = palabras_literales(esc['texto'], info['palabras'], info['duracion'])
            (audio / f'{i:02d}.palabras.json').write_text(
                json.dumps(info['palabras'], ensure_ascii=False), encoding='utf-8')
    meta_ruta.write_text(json.dumps(meta, indent=1))
    return resultado
