#!/usr/bin/env python3
"""Estudio de producción de YouTube Shorts.

Ejemplos:
  python run.py guiones/ejemplo_short.json
  python run.py guiones/ejemplo_short.json --motor-voz silencio --motor-imagen placeholder
  python run.py guiones/ejemplo_short.json --motor-imagen sdxl_local
  python run.py guiones/ejemplo_short.json --animacion kenburns
  python run.py guiones/ejemplo_short.json --escena 3          # solo la escena 3 (vista previa)
  python run.py gui
"""
import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion", nargs="?", help="ruta al guion .json")
    ap.add_argument("--etapa", choices=["todo", "voz", "imagenes", "render"], default="todo")
    ap.add_argument("--motor-voz", choices=["supertonic", "edge", "silencio"])
    ap.add_argument("--motor-imagen", choices=["pollinations", "sdxl_local", "placeholder", "importadas"])
    ap.add_argument("--animacion", choices=["parallax", "kenburns", "capas"])
    ap.add_argument("--escena", type=int,
                    help="producir solo esta escena (sin ensamblar el video final)")
    ap.add_argument("--forzar", action="store_true", help="ignorar la caché y rehacer todo")
    ap.add_argument("--config", help="ruta alternativa a config.json")
    ap.add_argument("--gui", action="store_true", help="abrir el panel web del estudio")
    args = ap.parse_args()

    if args.gui or (not args.guion and sys.stdin.isatty() and not sys.argv[1:]):
        from estudio_ui import abrir
        abrir()
        return
    if not args.guion:
        ap.print_help()
        sys.exit("Indica la ruta del guion o usa --gui.")

    from estudio.orquestador import producir
    final = producir(args.guion,
                     motor_voz=args.motor_voz, motor_imagen=args.motor_imagen,
                     anim=args.animacion, etapa=args.etapa,
                     escena_unica=args.escena, forzar=args.forzar, cfg_ruta=args.config)
    if final:
        print(f"Video final: {final}")


if __name__ == "__main__":
    main()
