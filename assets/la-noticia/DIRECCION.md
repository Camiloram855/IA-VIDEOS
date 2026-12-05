# La noticia — historia original del usuario

Narración: `guiones/la-noticia-original.txt`. Se conservan literalmente las 330 palabras
y los 41 párrafos narrativos, distribuidos en 22 planos. Los encabezados identifican
capítulos y no se pronuncian. `texto_literal` evita que el director de voz inserte
puntuación o etiquetas de respiración. El constructor verifica la igualdad del texto.

Generación: ImageGen integrado en Codex, nueve ilustraciones nuevas. Se reutilizan
también ilustraciones aprobadas de `assets/brote-cero/`. El panel importa estos archivos.

## Prompts y dirección visual

Base: cinematic 2D cartoon film still, landscape 16:9, rich painted environments,
clean ink outlines, cel shading, navy shadows and red practical lights. Match exact
reference character: round cream head, black oval eyes, backward black cap with red
underside, black zip hoodie with red lining and white drawstrings, charcoal cargo
pants, gray-white sneakers, cream mitten hands. Single scene, no watermark.

1. Protagonist lying on his bed watching a smartphone, head on pillow, blue blankets,
   quiet gaming bedroom at night, soft phone glow. Reference: brote-cero/01.png.
2. Close-up of smartphone held in bed, social feed with red ALERTA header and
   notification cards, crowd thumbnails, abstract UI lines. Reference: brote-cero/01.png.
3. Hospital emergency entrance overwhelmed during fictional outbreak, staff helping
   patients, civilians running, police retreating, rainy street and emergency lights,
   no graphic injuries. Reference: brote-cero/02.png.
4. Confident protagonist holding game controller, DVD and game shelves marked
   THE WALKING DEAD and RESIDENT EVIL, generic mansion game on monitor,
   no franchise character. Reference: brote-cero/01.png.
5. Smartphone conversation headed Familia, outgoing green bubbles with exactly
   one gray check each, no reply, worried reflection. Reference: brote-cero/04.png.
6. Power outage, protagonist beside window, lamps and monitors off, dark city,
   moonlight and faint phone light. Reference: brote-cero/02.png.
7. View toward infected-filled street, shambling figures among abandoned cars,
   protagonist remains indoors, fictional suspense without graphic injuries.
   Reference: brote-cero/02.png.
8. Cream hand hesitating beside closed door lever, worried protagonist at left,
   backpack strap, cold dark hallway after blackout. Reference: brote-cero/05.png.
9. Peephole fisheye POV of adult male neighbor, short brown hair, gray cardigan,
   desperate expression and small blood smear around mouth, raised palm,
   emergency corridor lighting. Reference: brote-cero/05.png.

El movimiento del video es de cámara sobre las ilustraciones (zoom y paneo).

## Verificación

El 15/11/2026 se reanudó y completó la integración de las nueve imágenes.
La narración enviada a TTS y los subtítulos de los 22 planos se compararon
con el original. Los subtítulos usan el texto del guion y los tiempos de ASR;
así se conservan nombres propios, puntuación y se evitan repeticiones de ASR.
Dos pruebas del modo literal aprobadas. Exportación: H.264 High, yuv420p,
AAC estéreo, 1920×1080 a 30 fps, duración aproximada 2:38.
