"""Efectos de sonido sintetizados con numpy (100 % libres de derechos).

Genera whoosh, impacto, riser y latido como WAV en la carpeta del proyecto
y coloca cada efecto en el instante pedido con adelay en el ensamblado.
"""
import numpy as np
import wave

TASA = 44100


def _guardar(ruta, datos):
    datos = np.clip(datos, -1.0, 1.0)
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TASA)
        w.writeframes((datos * 32767).astype(np.int16).tobytes())


def _ruido_brown(n, rng):
    x = np.cumsum(rng.normal(0, 1, n))
    x -= np.linspace(x[0], x[-1], n)      # centrar
    return x / (np.abs(x).max() + 1e-9)


def whoosh(segundos=0.9, rng=None):
    """Barrido de viento (oscuro -> brillante) con envolvente — para transiciones."""
    rng = rng or np.random.default_rng(7)
    n = int(TASA * segundos)
    t = np.linspace(0, segundos, n)
    ruido = _ruido_brown(n, rng)
    oscuro = np.convolve(ruido, np.ones(160) / 160, mode="same")
    brillante = np.convolve(ruido, np.ones(6) / 6, mode="same")
    brillo = (t / segundos) ** 1.6                       # de grave a agudo
    barrido = oscuro * (1 - brillo) + brillante * brillo
    env = np.sin(np.pi * t / segundos) ** 2
    tono = 0.12 * np.sin(2 * np.pi * (300 + 500 * t / segundos) * t) * env
    return (barrido * env * 2.6 + tono) * 0.8


def impacto(segundos=0.8, rng=None):
    """Golpe grave con cola — para escenas de tensión."""
    n = int(TASA * segundos)
    t = np.linspace(0, segundos, n)
    grave = np.sin(2 * np.pi * (55 * np.exp(-t * 2.5) + 28) * t)
    caida = np.exp(-t * 6.5)
    crujido = _ruido_brown(n, rng or np.random.default_rng(3)) * np.exp(-t * 14) * 0.4
    return (grave * caida + crujido) * 0.9


def riser(segundos=1.6, rng=None):
    """Escala ascendente de tensión — antes de un giro."""
    n = int(TASA * segundos)
    t = np.linspace(0, segundos, n)
    f = 180 * (2 ** (t / segundos * 1.8))
    fase = np.cumsum(f) / TASA * 2 * np.pi
    tono = np.sin(fase) * 0.35
    aire = _ruido_brown(n, rng or np.random.default_rng(11)) * 0.5
    env = (t / segundos) ** 2.2
    env *= (t < segundos - 0.03) | (t > segundos)      # corte seco al final
    return (tono + aire * 0.6) * env


def latido(segundos=1.2, rng=None):
    """Dos golpes de corazón — momentos de miedo."""
    n = int(TASA * segundos)
    t = np.linspace(0, segundos, n)
    out = np.zeros(n)
    for inicio, fuerza in ((0.0, 1.0), (0.32, 0.7)):
        i0 = int(inicio * TASA)
        dur = int(0.22 * TASA)
        if i0 + dur > n:
            dur = n - i0
        tt = np.linspace(0, 0.22, dur)
        out[i0:i0 + dur] += fuerza * np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 24)
    return out * 0.85


GENERADORES = {"whoosh": whoosh, "impacto": impacto, "riser": riser, "latido": latido}


def obtener(nombre, carpeta_sfx):
    """Devuelve la ruta del WAV del efecto, generándolo si hace falta."""
    carpeta_sfx.mkdir(parents=True, exist_ok=True)
    ruta = carpeta_sfx / f"{nombre}.wav"
    if not ruta.exists() and nombre in GENERADORES:
        _guardar(ruta, GENERADORES[nombre]())
    return ruta if ruta.exists() else None
