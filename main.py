"""Prueba de voz de ElevenLabs. Ejecutar con el Python del estudio."""
import os
from pathlib import Path

from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs


def main():
    raiz = Path(__file__).resolve().parent
    load_dotenv(raiz / ".env.local")
    clave = os.getenv("ELEVENLABS_API_KEY")
    if not clave:
        raise SystemExit("Falta ELEVENLABS_API_KEY en .env.local")
    client = ElevenLabs(api_key=clave)
    response = client.text_to_speech.convert(
        voice_id=os.getenv("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb"),
        model_id="eleven_v3",
        text="This is a test for the API of ElevenLabs.",
    )
    audio = b"".join(response)
    if not audio:
        raise SystemExit("ElevenLabs devolvió un audio vacío.")
    (raiz / "output.mp3").write_bytes(audio)
    print("Audio guardado en output.mp3")


if __name__ == "__main__":
    main()
