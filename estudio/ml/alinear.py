"""Alineación forzada de palabras con faster-whisper. Se ejecuta DENTRO de .venv-ml.

Los motores TTS locales no entregan timestamps por palabra (los subtítulos
karaoke los necesitan). Este script transcribe cada audio de escena con
marcas de palabra y las guarda en el formato que consume `voz.py`:

Uso:
  .venv-ml/Scripts/python.exe estudio/ml/alinear.py --tareas tareas.json

tareas.json: [{"audio": "NN.wav", "texto": "texto pronunciado", "salida": "NN.palabras.json"}, ...]
"""
import argparse
import json
from pathlib import Path

ALINEADOR = "small"      # ~460 MB int8; suficiente para alinear, corre en CPU
IDIOMA = "es"


def _modelo():
    from faster_whisper import WhisperModel
    # CPU/int8: no compite por VRAM con SDXL/parallax
    return WhisperModel(ALINEADOR, device="cpu", compute_type="int8")


def _limpiar(palabras, texto):
    """Filtra hallazgos falsos de Whisper (alucinaciones típicas de clips cortos)."""
    objetivo = texto.split()
    limpias = []
    for p in palabras:
        t = p.word.strip()
        if not t or set(t) <= set(".,!?…"):
            continue
        limpias.append({"p": t, "t0": round(p.start, 3), "t1": round(p.end, 3)})
    # Whisper a veces repite frases al final: conservamos solo la primera
    # aparición aproximada de cada palabra del guion, en orden.
    if len(limpias) > len(objetivo) * 1.6:
        limpias = limpias[: len(objetivo) + 2]
    return limpias


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tareas", required=True)
    args = ap.parse_args()

    tareas = json.loads(Path(args.tareas).read_text(encoding="utf-8"))
    modelo = _modelo()

    for tarea in tareas:
        segmentos, _info = modelo.transcribe(
            tarea["audio"], language=IDIOMA, word_timestamps=True,
            vad_filter=True, vad_parameters=dict(min_silence_duration_ms=120))
        palabras = []
        for seg in segmentos:
            if seg.words:
                palabras.extend(seg.words)
        palabras = _limpiar(palabras, tarea["texto"])
        Path(tarea["salida"]).write_text(
            json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
        print(f"OK {tarea['salida']} ({len(palabras)} palabras)")


if __name__ == "__main__":
    main()
