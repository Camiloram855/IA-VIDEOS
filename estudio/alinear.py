def _limpiar(palabras, texto):
    """Filtra hallazgos falsos de Whisper (alucinaciones típicas de clips cortos)."""
    objetivo = texto.split()
    limpias = []
    for p in palabras:
        t = p.word.strip()
        if not t or set(t) <= set(".,!?…"):
            continue
        limpias.append({"p": t, "t0": round(p.start, 3), "t1": round(p.end, 3)})
    # Whisper a veces repite frases al final: conservamos solo la primera
    # aparición aproximada de cada palabra del guion, en orden.
    if len(limpias) > len(objetivo) * 1.6:
        limpias = limpias[: len(objetivo) + 2]
    return limpias


def transcribir(audio, texto):
    from faster_whisper import WhisperModel

    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    segmentos, _ = modelo.transcribe(
        str(audio), language="es", word_timestamps=True,
        vad_filter=True, vad_parameters={"min_silence_duration_ms": 120})
    return _limpiar([p for seg in segmentos for p in (seg.words or [])], texto)
