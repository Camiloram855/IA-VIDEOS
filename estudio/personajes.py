"""Gestor de personajes y referencias visuales.

Mantiene la identidad del personaje y del estilo en TODOS los prompts:
ficha de personaje fija + estilo del canal + coherencia por semilla.
"""
from .config import RAIZ

# Fichas listas para usar; el guion puede definir el personaje libremente
# o referenciar una ficha por nombre (campo "personaje": "@superviviente_verde").
FICHAS = {
    "@superviviente_verde": (
        "a faceless survivor in a dark green hoodie with the hood up, worn dark backpack, "
        "dark pants, slim build, shown from behind or in profile, no visible face"
    ),
    "@exploradora_roja": (
        "a faceless young explorer with short dark hair covered by a red beanie, orange scarf, "
        "dark jacket, slim build, no visible face"
    ),
    "@narrador_sombra": (
        "a shadowy hooded figure in a long dark coat, silhouette style, glowing rim light, no visible face"
    ),
    "@canibal_gamer": (
        "a chibi cartoon boy with a large round cream-colored head, simple black dot eyes and "
        "small expressive eyebrows, wearing a black baseball cap worn backwards with a red "
        "underside on the brim, a black zip-up hoodie with red hood lining "
        "and white drawstrings, dark gray cargo pants and light gray sneakers "
        "with white laces, simple cream mitten hands, bold clean black outlines, cinematic cel shading"
    ),
}

# Imagen de referencia visual por ficha (hoja de personaje del canal).
# Se usa como imagen-condición de IP-Adapter para mantener texturas y diseño.
REFERENCIAS = {
    "@canibal_gamer": "personajes/canibal-gamer/referencia_vista.png",
}


def ficha_personaje(guion):
    """Devuelve la descripción fija del personaje (en inglés)."""
    p = (guion.get("personaje") or "").strip()
    if p.startswith("@"):
        if p in FICHAS:
            return FICHAS[p]
        raise KeyError(f"Ficha de personaje desconocida: {p}. Disponibles: {sorted(FICHAS)}")
    return p


def referencia_personaje(guion):
    """Ruta (relativa a la raíz) de la hoja de personaje, si la ficha tiene una."""
    p = (guion.get("personaje") or "").strip()
    return REFERENCIAS.get(p)


def construir_prompt(guion, cfg, esc):
    """Prompt completo y consistente: estilo + personaje + escena."""
    partes = []
    if cfg["imagenes"].get("estilo_extra"):
        partes.append(cfg["imagenes"]["estilo_extra"])
    partes.append(cfg["imagenes"]["estilo"])
    personaje = ficha_personaje(guion)
    if personaje and _menciona_personaje(esc["imagen"], personaje):
        partes.append(personaje)
    partes.append(esc["imagen"])
    # Sugerencia de encuadre coherente con el plano de cámara elegido
    plano = esc.get("plano", "medio")
    encuadre = {
        "general": "wide establishing shot",
        "medio": "medium shot",
        "primer_plano": "close-up shot",
        "detalle": "extreme close-up detail shot",
        "cenital": "top-down aerial view",
        "contrapicado": "dramatic low angle shot",
    }.get(plano, "")
    if encuadre and not _ya_tiene_encuadre(esc["imagen"]):
        partes.append(encuadre)
    return ", ".join(p for p in partes if p)


def _menciona_personaje(imagen, ficha):
    """Detecta si el prompt de la escena habla del personaje principal."""
    claves = ("survivor", "explorer", "figure", "hoodie", "she ", "he ", "the character",
              "protagonist", "person", "climbing", "holding", "walking", "standing",
              "sitting", "running")
    i = imagen.lower()
    return any(c in i for c in claves) or ficha.lower() in i


def _ya_tiene_encuadre(imagen):
    i = imagen.lower()
    return any(t in i for t in ("shot", "view", "angle", "close-up", "closeup"))
