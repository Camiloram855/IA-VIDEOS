"""Carga de configuración con valores por defecto (fusión profunda)."""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

POR_DEFECTO = {
    "idioma": "es",
    "fps": 30,
    "pausa_entre_escenas": 0.5,
    "formatos": {
        "short": {"w": 1080, "h": 1920},
        "largo": {"w": 1920, "h": 1080},
    },
    "voz": {
        "motor": "edge",
        "nombre": "es-CO-SalomeNeural",
        "velocidad": "+8%",
        "tono": "+0Hz",
        "supertonic": {"voz": "F2", "idioma": "es"},
        "direccion": {},   # ver estudio/direccion_voz.py (respiracion_max, suspiro_max...)
        "por_emocion": {
            "neutral": {"velocidad": "+8%", "tono": "+0Hz"},
            "tension": {"velocidad": "+6%", "tono": "-2Hz"},
            "urgencia": {"velocidad": "+14%", "tono": "+2Hz"},
            "calma": {"velocidad": "+0%", "tono": "+0Hz"},
            "sorpresa": {"velocidad": "+10%", "tono": "+4Hz"},
            "cierre": {"velocidad": "+4%", "tono": "-1Hz"},
        },
    },
    "imagenes": {
        "motor": "pollinations",
        "estilo": ("flat 2D digital illustration, storybook art style, bold clean outlines, "
                   "limited moody color palette, cinematic composition, dramatic lighting, "
                   "cel shading, high detail, no text, no watermark"),
        "estilo_extra": "",
        "negativo": "text, letters, watermark, logo, blurry, deformed hands, extra fingers, gore, blood",
        "semilla": 1234,
        "sdxl": {
            "modelo": "stabilityai/stable-diffusion-xl-base-1.0",
            "pasos": 25,
            "guidance": 6.5,
            "resolucion_generacion": {"short": [704, 1280], "largo": [1280, 704]},
        },
        "pollinations": {
            "modelo": "flux",
            "ancho": 704,
            "alto": 1280,
            "intentos": 5,
            "timeout": 170,
            "pausa_minima": 15.0,
            "recorte_marca_agua": 0.07,
        },
        "resolucion_generacion": {"short": [1080, 1920], "largo": [1920, 1080]},
    },
    "animacion": {
        "motor": "parallax",
        "kenburns": {"zoom": 0.12, "supermuestreo": 3},
        "parallax": {
            "amplitud": 34.0,
            "zoom": 0.06,
            "escala_calculo": 0.5,
        },
    },
    "transiciones": {
        "activar": True,
        "duracion": 0.45,
        "tipos": ["fade", "smoothleft", "fadeblack", "circleopen", "wipeup", "smoothup"],
    },
    "subtitulos": {
        "activar": True,
        "fuente": "Poppins",
        "palabras_por_bloque": 3,
        "tamano": {"short": 78, "largo": 54},
        "margen_inferior": {"short": 460, "largo": 70},
        "color": "&H00FFFFFF",
        "color_resaltado": "&H0055D46A",
        "palabras_resaltar": ["nunca", "siempre", "jamás", "regla", "error", "fatal",
                              "muere", "mueres", "sobrevive", "olvida", "importa"],
        "animacion_entrada": True,
    },
    "audio": {
        "normalizar": True,
        "lufs": -14,
        "ducking": True,
        "volumen_sfx": 0.55,
        "sfx_por_transicion": "whoosh",
    },
    "musica": {
        "archivo": "musica/fondo.mp3",
        "volumen": 0.16,
        "genero_auto": True,
        "generos": {
            "tension": {"raiz_hz": 55.0, "modo": "menor", "pulso": True},
            "esperanza": {"raiz_hz": 65.4, "modo": "mayor", "pulso": False},
            "neutral": {"raiz_hz": 58.3, "modo": "menor", "pulso": False},
        },
    },
    "venv_ml": ".venv-ml",
}


def cargar(ruta=None):
    ruta = Path(ruta) if ruta else RAIZ / "config.json"
    if not ruta.exists():
        return dict(POR_DEFECTO)
    usuario = json.loads(ruta.read_text(encoding="utf-8"))
    return _fusion(dict(POR_DEFECTO), usuario)


def _fusion(base, extra):
    for k, v in extra.items():
        if k in base and isinstance(base[k], dict) and isinstance(v, dict):
            _fusion(base[k], v)
        else:
            base[k] = v
    return base
