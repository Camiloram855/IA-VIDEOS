"""Prueba de narración expresiva (motor supertonic).

Genera audios de prueba en salida/_prueba_voz/.

Uso:  .venv\\Scripts\\python.exe _prueba_voz.py
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from estudio import config, direccion_voz, voz

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "salida" / "_prueba_voz"
SALIDA.mkdir(parents=True, exist_ok=True)

cfg = config.cargar()
cfg["voz"]["motor"] = "supertonic"

# --- caso 1 y 2: escenas reales del guion (miedo-suspenso y urgencia)
g = json.loads((RAIZ / "guiones" / "primera-noche-apocalipsis-zombie-v2.json")
               .read_text(encoding="utf-8"))
escena_miedo = g["escenas"][0]     # «Es de noche...» (tensión)
escena_urgente = g["escenas"][5]   # «a las tres de la mañana...» (sorpresa)

# --- caso 3: fragmento nuevo con suspiro y cambio emocional
escena_mixta = {
    "texto": ("Escuché un ruido detrás de la puerta. Me acerqué lentamente... "
              "y entonces descubrí que había alguien. Respiré hondo y recordé "
              "la regla: dos rutas de escape o ninguna."),
    "emocion": "tension",
}

guion_prueba = {
    "titulo": "_prueba_voz",
    "formato": "short",
    "escenas": [
        {"texto": escena_miedo["texto"], "emocion": "tension"},
        {"texto": escena_urgente["texto"], "emocion": "sorpresa"},
        {"texto": escena_mixta["texto"], "emocion": "tension"},
    ],
}

carpeta = SALIDA / "proyecto"
(carpeta / "audio").mkdir(parents=True, exist_ok=True)
resultado = voz.generar(guion_prueba, cfg, carpeta, motor="supertonic",
                        forzar=True, log=None)

print("\n===== PARTITURAS =====")
for i, esc in enumerate(guion_prueba["escenas"], 1):
    p = direccion_voz.dirigir_escena(esc, cfg)
    print(f"\n--- escena {i} ({p['emocion']}) ---")
    for s in p["segmentos"]:
        print(f"  [pausa {s['pausa']:.2f}s] {s['texto']}")

print("\n===== RESULTADO =====")
for i, info in resultado.items():
    print(f"escena {i}: {info['duracion']:.2f}s, {len(info['palabras'])} palabras alineadas")
    print(f"  audio: {carpeta / 'audio' / f'{i:02d}.wav'}")

print(f"\nEscucha los audios en: {carpeta / 'audio'}")
