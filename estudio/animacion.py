def _easing_expr(zoom, n):
    """Zoom con easing cuadrático (suaviza inicio y fin, evita el salto de zoompan)."""
    p = f"min(on/{max(1, n - 1)},1)"
    suave = f"({p}*{p}*(3-2*{p}))"       # smoothstep
    return suave, zoom


def filtro_kenburns(efecto, n, W, H, fps, cfg):
    kb = cfg["animacion"]["kenburns"]
    z = kb["zoom"]
    suave, z = _easing_expr(z, n)
    # Coordenadas normalizadas del encuadre dentro del margen disponible.
    inverso = f"(1-{suave})"
    recorridos = {
        "pan_izq": (inverso, "0.5"),
        "pan_der": (suave, "0.5"),
        "pan_arriba": ("0.5", inverso),
        "pan_abajo": ("0.5", suave),
        "diagonal_arriba_der": (suave, inverso),
        "diagonal_arriba_izq": (inverso, inverso),
        "diagonal_abajo_der": (suave, suave),
        "diagonal_abajo_izq": (inverso, suave),
    }
    x, y = recorridos.get(efecto, ("0.5", "0.5"))
    zooms = {
        "fijo": "1",
        "zoom_in": f"1+{z}*{suave}",
        "zoom_out": f"1+{z}*{inverso}",
        "zoom_intenso": f"1+{3*z}*{suave}",
        "zoom_retorno": f"1+{2*z}*sin(PI*{suave})",
    }
    zoom = str(1 + z) if efecto in recorridos else zooms.get(efecto, zooms["zoom_in"])
    zp = f"z='{zoom}':x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}'"
    s = kb["supermuestreo"]
    return (f"scale={s * W}:{s * H}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={s * W}:{s * H},"
            f"zoompan={zp}:d={n}:s={W}x{H}:fps={fps}")
