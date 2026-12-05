"""Motor de guiones: esquema v2, validación completa y migración desde v1.

Esquema v2 (todo lo nuevo es opcional; v1 sigue funcionando):
{
  "titulo", "formato": "short|largo", "personaje", "descripcion",
  "etiquetas", "aviso_ia", "genero_musica": "tension|esperanza|neutral",
  "escenas": [{
      "texto",   (obligatorio) narración = subtítulo
      "imagen",  (obligatorio) descripción visual en inglés
      "emocion": "neutral|tension|urgencia|calma|sorpresa|cierre",
      "plano":   "general|medio|primer_plano|detalle|cenital|contrapicado",
      "movimiento": "zoom_in|zoom_out|pan_izq|pan_der|parallax",
      "sfx":     "whoosh|impacto|riser|latido|ninguno",
      "pausa":   segundos extra al final
  }]
}
"""
import json
import re
from pathlib import Path

EMOCIONES = {"neutral", "tension", "urgencia", "calma", "sorpresa", "cierre"}
PLANOS = {"general", "medio", "primer_plano", "detalle", "cenital", "contrapicado"}
MOVIMIENTOS = {"zoom_in", "zoom_out", "pan_izq", "pan_der", "parallax", ""}
SFX = {"whoosh", "impacto", "riser", "latido", "ninguno", ""}

PROHIBIDOS = ["gore", "sangrient", "desmembr", "cuerpo mutilado"]


class ErrorGuion(Exception):
    pass


def cargar(ruta):
    ruta = Path(ruta)
    if not ruta.exists():
        raise ErrorGuion(f"No existe el guion: {ruta}")
    try:
        guion = json.loads(ruta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ErrorGuion(f"JSON inválido en {ruta.name}: {e}")
    migrar(guion)
    errores, avisos = validar(guion)
    for a in avisos:
        print(f"  ⚠ {a}")
    if errores:
        raise ErrorGuion("Guion inválido:\n  - " + "\n  - ".join(errores))
    return guion


def migrar(guion):
    """Completa campos v2 con valores por defecto según el contenido v1."""
    guion.setdefault("formato", "short")
    guion.setdefault("aviso_ia", True)
    guion.setdefault("genero_musica", None)
    guion.setdefault("personaje", "")
    for esc in guion["escenas"]:
        imagen = esc.get("imagen", "").lower()
        esc.setdefault("emocion", _emocion_por_texto(esc.get("texto", "")))
        esc.setdefault("plano", _plano_por_texto(imagen))
        esc.setdefault("movimiento", "")
        esc.setdefault("sfx", "")
        esc.setdefault("pausa", 0)
        if esc["movimiento"] == "parallax":
            esc["movimiento"] = ""   # "parallax" no es un efecto kenburns


def _emocion_por_texto(texto):
    t = texto.lower()
    if re.search(r"\b(nunca|jamás|peligro|muer|mata|corre|ahora|grita)\b", t):
        return "urgencia"
    if re.search(r"\b(oscur|sombr|silencio|temor|escond|acecha)\b", t):
        return "tension"
    if re.search(r"\b(calma|amanec|respira|paz|esperanz)\b", t):
        return "calma"
    if re.search(r"\b(sígueme|mañana|empieza|recuerda)\b", t):
        return "cierre"
    return "neutral"


def _plano_por_texto(imagen):
    if re.search(r"close-?up|macro|extreme close", imagen):
        return "primer_plano" if re.search(r"face|eyes|hands|phone", imagen) else "detalle"
    if re.search(r"top-?down|aerial|bird|above", imagen):
        return "cenital"
    if re.search(r"low angle|from below|looking up", imagen):
        return "contrapicado"
    if re.search(r"wide|medium shot|standing|sitting", imagen):
        return "medio" if re.search(r"close|upper", imagen) else "general"
    return "medio"


def validar(guion):
    errores, avisos = [], []
    formato = guion["formato"]
    if formato not in ("short", "largo"):
        errores.append("'formato' debe ser 'short' o 'largo'.")
    if not guion.get("escenas"):
        errores.append("El guion no tiene escenas.")
        return errores, avisos

    total_palabras = 0
    for i, esc in enumerate(guion["escenas"], 1):
        if not esc.get("texto") or not esc.get("texto").strip():
            errores.append(f"Escena {i}: falta 'texto'.")
            continue
        if not esc.get("imagen") or not esc.get("imagen").strip():
            errores.append(f"Escena {i}: falta 'imagen'.")
        palabras = len(esc["texto"].split())
        total_palabras += palabras
        if formato == "short" and not 6 <= palabras <= 34:
            avisos.append(f"Escena {i}: {palabras} palabras (recomendado 12 a 28).")
        if esc.get("emocion") not in EMOCIONES:
            errores.append(f"Escena {i}: emoción '{esc.get('emocion')}' no válida ({sorted(EMOCIONES)}).")
        if esc.get("plano") not in PLANOS:
            errores.append(f"Escena {i}: plano '{esc.get('plano')}' no válido ({sorted(PLANOS)}).")
        if esc.get("movimiento", "") not in MOVIMIENTOS:
            errores.append(f"Escena {i}: movimiento '{esc.get('movimiento')}' no válido ({sorted(MOVIMIENTOS)}).")
        if esc.get("sfx", "") not in SFX:
            errores.append(f"Escena {i}: sfx '{esc.get('sfx')}' no válido ({sorted(SFX)}).")
        bajo = esc["texto"].lower() + " " + esc.get("imagen", "").lower()
        for mala in PROHIBIDOS:
            if mala in bajo:
                avisos.append(f"Escena {i}: posible contenido prohibido ('{mala}').")

    if formato == "short":
        n = len(guion["escenas"])
        if not 5 <= n <= 12:
            avisos.append(f"Short con {n} escenas (recomendado 6 a 9).")
        dur_est = total_palabras / 2.7
        if not 22 <= dur_est <= 62:
            avisos.append(f"Duración estimada {dur_est:.0f} s (ideal 30 a 60 s para Shorts).")
        primera = guion["escenas"][0]["texto"].lower()
        if re.match(r"^(hola|bienvenid|hey|qué tal|buenas)", primera):
            avisos.append("La primera escena parece un saludo: pierde el gancho.")
        if not re.search(r"\?|nunca|jamás|día uno|si|imagina|esto|atención|es de noche"
                         r"|escucha|mira|cuando|nadie|todos|solo hay", primera):
            avisos.append("El gancho (escena 1) podría ser más impactante.")
    return errores, avisos


def resumen(guion):
    n = len(guion["escenas"])
    palabras = sum(len(e["texto"].split()) for e in guion["escenas"])
    return f"{guion.get('titulo', 'sin título')} · {guion['formato']} · {n} escenas · {palabras} palabras"
