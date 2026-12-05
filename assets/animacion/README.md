# Prueba de animación y revisión narrativa

Proyecto: `guiones/la-noticia-animada.json`.
Historia revisada: `guiones/la-noticia-revisada.txt`.
El original y su video permanecen disponibles.

## Qué se mueve

- Plano 1: personaje separado del dormitorio; respiración suave con fondo fijo.
- Plano 21: vecino separado del pasillo; respiración, balanceo y temblor sutil.
- Planos 4, 5, 12 y 15: lluvia animada.
- Planos 2 y 11: luz pulsante de notificaciones.
- Resto: movimiento de cámara existente.

Es una prueba de animación limitada por capas, no captura de movimiento,
sincronización labial ni video generativo. El modo `capas` está disponible en
CLI y panel. Los planos necesitan `capas` (fondo, sujeto RGBA, caja normalizada,
tipo) o `ambiente`; los demás conservan Ken Burns.

La caja usa x, y, ancho y alto como fracciones del lienzo. El motor recorta el
margen transparente del sprite, lo coloca en esa caja y genera fotogramas.
La composición se calcula hasta 1600 px de ancho y se exporta a 1920×1080.

## Ritmo

Se quitaron pausas finales del TTS, se recortaron solo silencios de borde con
margen para las consonantes y se acortó la transición a 0,18 s. Las pausas
internas de la locución se conservan. No se aceleró el archivo de audio ya creado:
se volvió a sintetizar el texto revisado con velocidad 1,06.

Medición por RMS (`ritmo.json`): separación media anterior 1,885 s;
revisada 0,187 s. El recorte ocurre antes de la alineación de subtítulos.

## Imágenes por capas

Se usó ImageGen integrado; originales en esta carpeta:
`cama-fondo.png`, `cama-personaje.png`, `vecino-fondo.png`, `vecino-personaje.png`.

Prompts de edición:

1. Clean background plate of bedroom: remove entire boy including phone and
   shoes; reconstruct pillow and blue bedspread; preserve exact room, lighting,
   camera and composition. Reference: assets/la-noticia/01.png.
2. Extract entire reclining boy and phone onto true transparent background;
   preserve costume, pose and lighting; remove room, bed, emphasis marks and
   external shadow. Reference: assets/la-noticia/01.png.
3. Empty peephole background plate: remove neighbor completely; reconstruct
   corridor; preserve circular rim, fisheye perspective and emergency lighting.
   Reference: assets/la-noticia/09.png.
4. Extract pleading neighbor onto true transparent background; preserve hair,
   face, small blood stain, cardigan, raised palm and torso; no rim or corridor.
   Reference: assets/la-noticia/09.png.

Producción: `.venv\Scripts\python.exe run.py guiones/la-noticia-animada.json`.
