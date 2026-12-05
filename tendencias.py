#!/usr/bin/env python3
"""Busca videos recientes de un tema en YouTube y los ordena por vistas ganadas por día.

Necesita una clave gratuita de la YouTube Data API v3 en la variable de entorno YOUTUBE_API_KEY.
Cuota gratuita por defecto: 10.000 unidades al día; cada búsqueda cuesta 100.

Ejemplos:
  python tendencias.py "apocalipsis zombie" --dias 14
  python tendencias.py "sobrevivir tercera guerra mundial" --duracion short
Usa los resultados solo como señal de interés para elegir un ángulo propio: no copies títulos ni guiones.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

API = "https://www.googleapis.com/youtube/v3"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tema")
    ap.add_argument("--dias", type=int, default=7)
    ap.add_argument("--duracion", choices=["any", "short", "medium", "long"], default="any",
                    help="short = menos de 4 min, medium = 4 a 20 min")
    ap.add_argument("--max", type=int, default=25)
    ap.add_argument("--idioma", default="es")
    args = ap.parse_args()

    clave = os.environ.get("YOUTUBE_API_KEY")
    if not clave:
        sys.exit("Falta YOUTUBE_API_KEY. Créala gratis en Google Cloud Console "
                 "(habilita 'YouTube Data API v3') y expórtala como variable de entorno.")

    desde = (datetime.now(timezone.utc) - timedelta(days=args.dias)).strftime("%Y-%m-%dT%H:%M:%SZ")
    r = requests.get(f"{API}/search", timeout=30, params={
        "part": "snippet", "q": args.tema, "type": "video", "order": "viewCount",
        "publishedAfter": desde, "maxResults": min(args.max, 50), "videoDuration": args.duracion,
        "relevanceLanguage": args.idioma, "key": clave})
    r.raise_for_status()
    ids = [it["id"]["videoId"] for it in r.json().get("items", [])]
    if not ids:
        sys.exit("Sin resultados.")

    r = requests.get(f"{API}/videos", timeout=30, params={
        "part": "snippet,statistics", "id": ",".join(ids), "key": clave})
    r.raise_for_status()

    filas = []
    ahora = datetime.now(timezone.utc)
    for v in r.json()["items"]:
        pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
        dias = max((ahora - pub).total_seconds() / 86400, 0.5)
        vistas = int(v["statistics"].get("viewCount", 0))
        filas.append({"titulo": v["snippet"]["title"], "canal": v["snippet"]["channelTitle"],
                      "vistas": vistas, "dias": round(dias, 1), "vistas_por_dia": round(vistas / dias),
                      "url": f"https://youtu.be/{v['id']}"})
    filas.sort(key=lambda f: f["vistas_por_dia"], reverse=True)

    for f in filas:
        print(f"{f['vistas_por_dia']:>9,} v/día | {f['vistas']:>10,} vistas | {f['dias']:>5} d | "
              f"{f['titulo'][:70]} ({f['canal']})")

    salida = Path(__file__).parent / "salida"
    salida.mkdir(exist_ok=True)
    ruta = salida / f"tendencias_{datetime.now():%Y%m%d_%H%M}.json"
    ruta.write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nGuardado en {ruta}")


if __name__ == "__main__":
    main()
