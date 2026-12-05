"""Genera el mapa de profundidad de una imagen (parallax 2.5D).

Se ejecuta DENTRO de .venv-ml (Python 3.12). Usa Depth-Anything-V2-Small (~100 MB).
Uso: .venv-ml/Scripts/python.exe estudio/ml/profundidad_gen.py --imagen in.png --salida d.png
"""
import argparse
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--imagen", required=True)
    ap.add_argument("--salida", required=True)
    args = ap.parse_args()

    import torch
    from PIL import Image
    from transformers import pipeline

    dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
    profundizador = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf",
                             device=dispositivo)
    img = Image.open(args.imagen).convert("RGB")
    resultado = profundizador(img)
    profundidad = np.asarray(resultado["depth"], dtype=np.float32)

    # Normalizar 0..255 (cerca = blanco)
    pmin, pmax = float(profundidad.min()), float(profundidad.max())
    if pmax > pmin:
        profundidad = (profundidad - pmin) / (pmax - pmin) * 255.0
    Image.fromarray(profundidad.astype(np.uint8), mode="L").save(args.salida)

    del profundizador
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
