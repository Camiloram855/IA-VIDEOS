"""Registro de eventos: por consola y por archivo dentro del proyecto."""
import sys
from datetime import datetime
from pathlib import Path


class Registro:
    def __init__(self, carpeta=None, nombre="estudio.log"):
        self.archivo = None
        if carpeta:
            carpeta = Path(carpeta)
            carpeta.mkdir(parents=True, exist_ok=True)
            self.archivo = open(carpeta / nombre, "a", encoding="utf-8")

    def _escribir(self, prefijo, mensaje):
        linea = f"[{datetime.now():%H:%M:%S}] {prefijo} {mensaje}"
        print(linea, flush=True)
        if self.archivo:
            self.archivo.write(linea + "\n")
            self.archivo.flush()

    def info(self, m): self._escribir("", m)
    def ok(self, m): self._escribir("✔", m)
    def aviso(self, m): self._escribir("⚠", m)
    def error(self, m): self._escribir("✖", m)

    def progreso_escena(self, m):
        self._escribir("·", m)

    def cerrar(self):
        if self.archivo:
            self.archivo.close()
            self.archivo = None


def progreso_escena(msg):
    """Imprime una línea que la interfaz web puede interpretar como progreso."""
    print(f"PROGRESO {msg}", flush=True)
    sys.stdout.flush()
