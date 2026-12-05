"""Dirección de voz automática: convierte cada escena en una partitura de interpretación.

El director analiza la emoción declarada de la escena y el texto (léxico de
miedo, urgencia, agotamiento...) y decide:
  - en cuántos tramos se divide la escena y qué silencio lleva cada uno
    (pausas dramáticas de duración exacta),
  - dónde va una respiración natural (<breath>) o un suspiro (<sigh>),
  - qué frases llevan beat dramático interno ("...") y cuáles van con ritmo.

Las etiquetas que emite son instrucciones de interpretación para motores que
las soportan de forma nativa (Supertonic 3). Nunca se pronuncian como texto.

Salida por escena:
  {"segmentos": [{"texto": str, "pausa": s}, ...], "emocion": str}

El módulo no depende de ningún motor: es puro análisis. `voz.py` lo consume.
"""
import re

# ------------------------------------------------------------------ léxicos

LEXICO = {
    "miedo": [
        "miedo", "terror", "pánico", "panico", "gritos", "grito", "oscuridad",
        "sombra", "sombras", "trampa", "letal", "muerte", "muere", "mueres",
        "peligro", "peligrosa", "peligroso", "acecha", "acechando", "zombie",
        "zombies", "zombis", "apocalipsis", "sangre", "gritando", "escucharás",
        "arrastrándose", "no abras", "oscura", "siniestro", "siniestra",
    ],
    "urgencia": [
        "ahora", "ya", "corre", "escapa", "huye", "rápido", "rapido", "nunca",
        "jamás", "jamas", "error", "fatal", "sobrevive", "regla", "decide",
        "todo", "solo", "sólo",
    ],
    "agotamiento": [
        "cansado", "agotado", "solo", "soledad", "frío", "frio", "triste",
        "tristeza", "perdí", "perdi", "perdemos", "adiós", "adios", "silencio",
        "apagaron", "vacío", "vacio", "ruinas", "silenciosa",
    ],
    "esperanza": [
        "amanecer", "amanecerá", "mañana", "nuevo", "esperanza", "luz",
        "sobrevive", "tu", "tuyo", "tuya", "empieza", "calma",
    ],
}

# Emoción -> (pausa base tras oración, multiplicador tras "...", tasa de respiración)
PERFILES = {
    "tension":  {"pausa": 0.50, "pausa_tres_puntos": 1.9, "respira": True,  "suspira": False,
                 "velocidad": 0.95},
    "sorpresa": {"pausa": 0.42, "pausa_tres_puntos": 2.1, "respira": True,  "suspira": False,
                 "velocidad": 1.00},
    "urgencia": {"pausa": 0.24, "pausa_tres_puntos": 1.4, "respira": False, "suspira": False,
                 "velocidad": 1.15},
    "neutral":  {"pausa": 0.34, "pausa_tres_puntos": 1.6, "respira": False, "suspira": False,
                 "velocidad": 1.05},
    "calma":    {"pausa": 0.40, "pausa_tres_puntos": 1.6, "respira": False, "suspira": True,
                 "velocidad": 0.97},
    "cierre":   {"pausa": 0.46, "pausa_tres_puntos": 1.8, "respira": False, "suspira": True,
                 "velocidad": 1.00},
}

ORACION_RE = re.compile(r"(?<=[.!?])\s+")
PALABRA_RE = re.compile(r"[a-záéíóúüñ]+", re.IGNORECASE)


def _puntua(texto, categoria):
    """Veces que el texto toca el léxico de una categoría (por palabra)."""
    palabras = {p.lower() for p in PALABRA_RE.findall(texto)}
    return len(palabras & set(LEXICO[categoria]))


def _frase_corta_impactante(oracion):
    """«No abras. Nunca abras.» -> frases breves con golpe emocional."""
    palabras = PALABRA_RE.findall(oracion)
    return 2 <= len(palabras) <= 6 and any(
        p.lower() in set(LEXICO["miedo"]) | set(LEXICO["urgencia"])
        for p in palabras)


def _partir_oraciones(texto):
    return [o.strip() for o in ORACION_RE.split(texto) if o.strip()]


def _beat_dramatico(oraciones, emocion, punt_miedo, punt_urgencia):
    """Índice de la oración donde insertar un beat interno («ruido... detrás»).

    Máximo 1 por escena, solo en tensión/sorpresa, solo si la oración tiene
    al menos 2 comas y >= 8 palabras, y se corta en la coma anterior a la
    última cláusula. Devuelve el índice o None.
    """
    if emocion not in ("tension", "sorpresa") or punt_miedo + punt_urgencia < 2:
        return None
    mejor = None
    for idx, o in enumerate(oraciones):
        if o.endswith("...") or len(PALABRA_RE.findall(o)) < 8:
            continue
        comas = o.count(",")
        if comas < 2:
            continue
        palabras = {p.lower() for p in PALABRA_RE.findall(o)}
        if palabras & (set(LEXICO["miedo"]) | set(LEXICO["urgencia"])):
            mejor = idx  # nos quedamos con la última válida (clímax suele ir al final)
    return mejor


def dirigir_escena(esc, cfg=None):
    """Devuelve la partitura de interpretación de una escena.

    esc: dict de escena del guion (texto, emocion, ...).
    cfg: config global (usa cfg["voz"]["direccion"] si existe para ajustes).
    """
    cfg_voz = (cfg or {}).get("voz", {})
    dcfg = cfg_voz.get("direccion", {})
    texto = re.sub(r"\s+", " ", esc.get("texto", "")).strip()
    emocion = esc.get("emocion", "neutral")
    perfil = dict(PERFILES.get(emocion, PERFILES["neutral"]))
    if esc.get("texto_literal"):
        return {"segmentos": [{"texto": texto, "pausa": esc.get('pausa_voz', perfil["pausa"]),
                                "velocidad": esc.get('velocidad_voz', perfil["velocidad"])}], "emocion": emocion}
    # los ajustes del usuario sobreescriben el perfil
    for k in ("pausa", "pausa_tres_puntos"):
        if k in dcfg.get(emocion, {}):
            perfil[k] = dcfg[emocion][k]

    punt = {c: _puntua(texto, c) for c in LEXICO}
    oraciones = _partir_oraciones(texto)
    if not oraciones:
        return {"segmentos": [], "emocion": emocion}

    # 1) pausas por oración: base + extra si la siguiente es un golpe corto
    pausas = []
    for j in range(len(oraciones)):
        if oraciones[j].endswith("..."):
            pausas.append(perfil["pausa"] * perfil["pausa_tres_puntos"])
        elif (j + 1 < len(oraciones)
              and _frase_corta_impactante(oraciones[j + 1])):
            pausas.append(perfil["pausa"] + 0.30)   # beat antes del remate
        else:
            pausas.append(perfil["pausa"])
    pausas[-1] = max(pausas[-1], perfil["pausa"] + 0.15)  # aire final

    # 2) beat dramático interno (una sola vez por escena)
    idx_beat = _beat_dramatico(oraciones, emocion, punt["miedo"], punt["urgencia"])

    # 3) respiración: al inicio del 2.º tramo (inhala antes de la 2.ª frase),
    #    solo si la escena tiene >= 3 tramos y la emoción lo pide
    segmentos = []
    respira = perfil["respira"] and len(oraciones) >= 3 and dcfg.get(
        "respiracion_max", 1) > 0
    suspira = (perfil["suspira"] and dcfg.get("suspiro_max", 1) > 0
               and (punt["agotamiento"] >= 2 or punt["miedo"] >= 2))

    for j, o in enumerate(oraciones):
        prefijo = ""
        velocidad = perfil.get("velocidad", 1.05)
        # los remates cortos se dicen más lento (énfasis); los "..." frenan
        if (j + 1 < len(oraciones) or o.endswith("...")) and \
                (o.endswith("...") or _frase_corta_impactante(o)):
            velocidad = max(0.85, velocidad - 0.10)
        if j == idx_beat:
            # beat dramático: corta en la coma previa a la última cláusula
            trozos = o.rsplit(",", 1)
            if len(trozos) == 2 and len(PALABRA_RE.findall(trozos[1])) >= 3:
                o = trozos[0].rstrip() + "..." + trozos[1].strip()
                pausas[j] = max(pausas[j], perfil["pausa"] * perfil["pausa_tres_puntos"])
        if respira and j == 1:
            prefijo = "<breath> "
        if suspira and j == 0:
            prefijo = "<sigh> " + prefijo
        segmentos.append({"texto": prefijo + o, "pausa": round(pausas[j], 2),
                          "velocidad": round(velocidad, 2)})

    return {"segmentos": segmentos, "emocion": emocion}


def dirigir(guion, cfg=None):
    """Partitura de todo el guion: {i: partitura_escena}."""
    return {i: dirigir_escena(esc, cfg) for i, esc in enumerate(guion["escenas"], 1)}


def texto_limpio(segmento_texto):
    """Texto que se pronuncia del tramo (sin etiquetas <...>)."""
    return re.sub(r"<[^>]+>", "", segmento_texto)
