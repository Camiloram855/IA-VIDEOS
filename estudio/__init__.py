"""Estudio de producción de YouTube Shorts.

Motores intercambiables:
  guion        -> carga, validación y migración del guion (esquema v2)
  personajes   -> fichas de personaje y estilo; construye prompts consistentes
  voz          -> narración (edge-tts) con tiempos por palabra
  imagenes     -> ilustraciones (pollinations, sdxl_local, placeholder)
  profundidad  -> mapas de profundidad para parallax 2.5D (venv-ml)
  animacion    -> movimiento por escena (kenburns mejorado / parallax)
  subtitulos   -> ASS con sincronía palabra a palabra y palabras resaltadas
  audio_post   -> efectos sintetizados, ducking de música y normalización
  musica_gen   -> música ambiental procedimental (sin licencias)
  render       -> render por escena y ensamblado final con transiciones
"""
