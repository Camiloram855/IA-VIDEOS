"""Generación de voz desde el servidor local."""
from uuid import uuid4

from dotenv import dotenv_values
from elevenlabs.client import ElevenLabs
from elevenlabs.core.api_error import ApiError

from .util import RAIZ

VOCES = {
    "gaspar": "3M4zHJpega0h0ehbBKu1",
    "george": "JBFqnCBsd6RMkjVDRZzb",
    "personalizada": "htFfPSZGJwjBv1CL0aMD",
}


def generar(voz, texto):
    if voz not in VOCES or not isinstance(texto, str) or not texto.strip():
        raise ValueError("Selecciona una voz y carga una narración.")
    clave = dotenv_values(RAIZ / ".env.local").get("ELEVENLABS_API_KEY")
    if not clave:
        raise ValueError("Falta configurar la clave de ElevenLabs.")
    try:
        cliente = ElevenLabs(api_key=clave)
        audio = b"".join(cliente.text_to_speech.convert(
            voice_id=VOCES[voz], model_id="eleven_v3", text=texto))
    except ApiError as error:
        detalle = error.body.get("detail") if isinstance(error.body, dict) else None
        if isinstance(detalle, dict) and detalle.get("code") == "paid_plan_required":
            raise ValueError("Esta voz requiere un plan de pago por API. Elige otra voz o sube un audio.") from None
        raise ValueError(f"ElevenLabs rechazó la solicitud (HTTP {error.status_code}). Revisa los permisos y créditos.") from None
    except Exception:
        raise RuntimeError("No se pudo obtener audio de ElevenLabs.") from None
    if not audio:
        raise ValueError("ElevenLabs devolvió un audio vacío.")
    ruta = RAIZ / "assets" / "subidos" / f"{uuid4().hex}.mp3"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(audio)
    return ruta
