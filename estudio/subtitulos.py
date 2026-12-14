import re
from pathlib import Path


def _t(seg):
    seg = max(0, seg)
    h, resto = divmod(seg, 3600)
    m, s = divmod(resto, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _resaltar(palabra, cfg):
    base = palabra.strip("¡!¿?.,;:…\"'()").lower()
    if base in [w.lower() for w in cfg["subtitulos"]["palabras_resaltar"]]:
        return True
    if re.search(r"\d", base):
        return True
    return False


def _texto_ass(palabra, resaltada, cfg):
    color = (r"{\c" + cfg["subtitulos"]["color_resaltado"] + "&}"
             if resaltada else r"{\c" + cfg["subtitulos"]["color"] + "}")
    return color + palabra + r"{\c&HFFFFFF&}"


def _bloques(palabras, k):
    """Agrupa palabras en bloques de k respetando puntuación fuerte."""
    bloques, actual = [], []
    for p in palabras:
        actual.append(p)
        fin_forte = p["p"].rstrip().endswith((".", "!", "?", "…", ",", ";", ":"))
        if len(actual) >= k or (fin_forte and len(actual) >= 2):
            bloques.append(actual)
            actual = []
    if actual:
        bloques.append(actual)
    return bloques


def _ev(bloque, cfg):
    inicio, fin = bloque[0]["t0"], bloque[-1]["t1"]
    dur = fin - inicio
    if dur < 0.25:                      # demasiado rápido: estirar un poco
        fin = inicio + 0.25
    texto = " ".join(_texto_ass(p["p"], _resaltar(p["p"], cfg),
                                cfg)
                     for p in bloque)
    # clave \an2 centrado; el margen inferior lo posiciona
    return f"Dialogue: 0,{_t(inicio)},{_t(fin)},Def,,0,0,0,,{texto}"


def construir(palabras, formato, cfg, W, H, destino: Path):
    sub = cfg["subtitulos"]
    tamano = sub["tamano"][formato]
    bloques = _bloques(palabras, sub["palabras_por_bloque"])
    lineas = [_ev(b, cfg) for b in bloques]

    estilo = (
        "[Script Info]\nScriptType: v4.00+\n"
        f"PlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,"
        "Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,"
        "Alignment,MarginL,MarginR,MarginV,Encoding\n"
        f"Style: Def,{sub['fuente']},{tamano},{sub['color']},&H000000FF,&H00000000,&HB4000000,"
        f"-1,0,0,0,100,100,1,0,1,{max(4, tamano // 12)},0,2,"
        f"{int(W * 0.07)},{int(W * 0.07)},{sub['margen_inferior'][formato]},1\n\n"
        "[Events]\n"
        "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n"
        + "\n".join(lineas) + "\n"
    )
    destino.write_text(estilo, encoding="utf-8")
    return destino
