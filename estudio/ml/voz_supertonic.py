"""Narración expresiva con Supertonic 3 (local, ONNX). Se ejecuta DENTRO de .venv-ml.

Uso:
  .venv-ml/Scripts/python.exe estudio/ml/voz_supertonic.py --tareas tareas.json [--voz F2] [--lang es]

tareas.json: [{"salida": "NN.wav", "tramos": [{"texto": str, "pausa": s, "velocidad": 1.05}, ...]}, ...]

Por cada tramo sintetiza el texto (que puede llevar etiquetas <breath>, <sigh>,
<laugh>... que el modelo interpreta, nunca pronuncia), con su velocidad, y
ensambla los tramos con la pausa indicada en segundos. Salida WAV PCM 16-bit.
"""
import argparse
import json
import wave
from pathlib import Path

import numpy as np


def recortar_bordes(audio, sr):
    """Recorta solo silencio de los extremos; conserva pausas y consonantes internas."""
    ventana = max(1, int(sr * 0.01))
    bloques = [np.sqrt(np.mean(audio[i:i+ventana] ** 2)) for i in range(0, len(audio), ventana)]
    activos = np.flatnonzero(np.asarray(bloques) > 0.004)
    if not len(activos):
        return audio
    inicio = max(0, int(activos[0] * ventana - sr * 0.05))
    fin = min(len(audio), int((activos[-1]+1) * ventana + sr * 0.08))
    return audio[inicio:fin]


def _guardar_wav(ruta, audio, sr):
    audio = np.clip(audio, -1.0, 1.0)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((audio * 32767.0).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tareas", required=True)
    ap.add_argument("--voz", default="F2")
    ap.add_argument("--lang", default="es")
    args = ap.parse_args()

    from supertonic import TTS

    tts = TTS()                      # usa la caché de modelos; se descarga sola si falta
    estilo = tts.get_voice_style(voice_name=args.voz)
    sr = tts.sample_rate

    tareas = json.loads(Path(args.tareas).read_text(encoding="utf-8"))
    for tarea in tareas:
        pedazos = []
        for tramo in tarea["tramos"]:
            wav, _dur = tts.synthesize(
                tramo["texto"], voice_style=estilo, lang=args.lang,
                speed=float(tramo.get("velocidad", 1.05)), silence_duration=0.0)
            audio = np.asarray(wav, dtype=np.float32).squeeze()
            pedazos.append(audio)
            pausa = float(tramo.get("pausa", 0))
            if pausa > 0:
                pedazos.append(np.zeros(int(sr * pausa), dtype=np.float32))
        final = np.concatenate(pedazos) if pedazos else np.zeros(0, np.float32)
        if tarea.get('recortar_silencios'):
            final = recortar_bordes(final, sr)
        _guardar_wav(tarea["salida"], final, sr)
        print(f"OK {tarea['salida']} ({len(final) / sr:.2f}s)")


if __name__ == "__main__":
    main()
