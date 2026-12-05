"""Música ambiental procedimental con numpy (sin licencias ni descargas).

Genera colas sonoras por género: tensión (drone grave + pulso), esperanza
(acorde mayor cálido) y neutral. Se genera una vez y se guarda como WAV;
si el usuario pone musica/fondo.mp3 se usa esa en su lugar.
"""
import numpy as np
import wave
from pathlib import Path

from .util import RAIZ

TASA = 44100
DURACION = 64.0     # segundos de loop


def _guardar(ruta, estereo):
    estereo = np.clip(estereo, -1.0, 1.0)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(TASA)
        w.writeframes((estereo * 32767).astype(np.int16).tobytes())


def _drone(raiz_hz, intervalos, segundos, brillo=1.0, rng=None):
    n = int(TASA * segundos)
    t = np.arange(n) / TASA
    out = np.zeros(n)
    for semitono, vol in intervalos:
        f = raiz_hz * (2 ** (semitono / 12))
        for detune in (0.997, 1.0, 1.004):
            onda = np.sin(2 * np.pi * f * detune * t)
            # armónicos suaves para textura
            onda += 0.28 * np.sin(2 * np.pi * f * detune * 2 * t) * brillo
            onda += 0.10 * np.sin(2 * np.pi * f * detune * 3 * t) * brillo
            out += onda * vol / 3
    # respiración lenta
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * t / 17.0 + 1.1)
    out *= lfo
    return out / (np.abs(out).max() + 1e-9)


def _aire(segundos, rng):
    n = int(TASA * segundos)
    ruido = rng.normal(0, 1, n)
    # pase baja progresivo simple
    ker = 220
    suavizado = np.convolve(ruido, np.ones(ker) / ker, mode="same")
    lfo = 0.55 + 0.45 * np.sin(2 * np.pi * np.arange(n) / TASA / 23.0)
    return suavizado * lfo / (np.abs(suavizado).max() + 1e-9) * 0.5


def _pulso(segundos, raiz_hz, cada=1.9):
    n = int(TASA * segundos)
    out = np.zeros(n)
    paso = int(cada * TASA)
    dur = int(0.5 * TASA)
    tt = np.arange(dur) / TASA
    golpe = np.sin(2 * np.pi * raiz_hz * 0.5 * tt) * np.exp(-tt * 7)
    for i in range(0, n - dur, paso):
        out[i:i + dur] += golpe * 0.5
    return out


def generos():
    return {
        "tension": lambda: _mezclar(55.0, [(0, 0.9), (3, 0.5), (7, 0.35), (12, 0.2)],
                                    pulso_hz=27.5, brillo=0.5, semilla=5),
        "esperanza": lambda: _mezclar(65.41, [(0, 0.8), (4, 0.55), (7, 0.5), (11, 0.3), (12, 0.25)],
                                      pulso_hz=None, brillo=1.0, semilla=9),
        "neutral": lambda: _mezclar(58.27, [(0, 0.85), (5, 0.45), (7, 0.4), (12, 0.22)],
                                    pulso_hz=None, brillo=0.7, semilla=13),
    }


def _mezclar(raiz, intervalos, pulso_hz, brillo, semilla):
    rng = np.random.default_rng(semilla)
    voz = _drone(raiz, intervalos, DURACION, brillo, rng)
    aire = _aire(DURACION, rng)
    mezcla = voz * 0.8 + aire * 0.35
    if pulso_hz:
        mezcla += _pulso(DURACION, pulso_hz) * 0.35
    # fade de borde para que el loop no haga clic
    borde = int(0.8 * TASA)
    env = np.ones(len(mezcla))
    env[:borde] = np.linspace(0, 1, borde)
    env[-borde:] = np.linspace(1, 0, borde)
    mezcla *= env
    mezcla /= (np.abs(mezcla).max() + 1e-9)
    mezcla *= 0.85
    # estéreo: leves desfases para anchura
    izq = mezcla
    der = np.roll(mezcla, int(TASA * 0.011)) * 0.96
    return np.stack([izq, der], axis=1)


def obtener(genero, cfg, carpeta=None, log=None):
    """Devuelve la ruta de la música del género pedido (la genera si falta)."""
    carpeta = carpeta or (RAIZ / "musica" / "generada")
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"{genero}.wav"
    if ruta.exists():
        return ruta
    generador = generos().get(genero)
    if not generador:
        return None
    try:
        _guardar(ruta, generador())
        if log:
            log.ok(f"música generada: {ruta.name}")
        return ruta
    except Exception as e:
        if log:
            log.aviso(f"no pude generar música: {e}")
        return None
