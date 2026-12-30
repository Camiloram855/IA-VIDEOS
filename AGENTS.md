# Referencia visual del protagonista

Preferencia explícita del usuario: conservar siempre las manos animadas, gorditas y redondeadas del personaje original, también en primera persona y en personajes visibles dentro de pantallas.

- Usar `assets/referencias/personaje.png` para identidad y priorizar `assets/referencias/manos-piel-trazo.png`, referencia explícita más reciente del usuario, para manos, tono de piel y acabado.
- Manos animadas compactas y gorditas con dedos cortos y redondeados. Pueden distinguirse los dedos al sujetar objetos; no convertirlas en manoplas planas sin dedos.
- Conservar el tono melocotón/beige cálido de la referencia con sombras suaves y reflejos azules/ámbar según la escena. No blanquear la piel ni cambiarla a crema claro plano.
- Contorno fino e integrado, sombreado suave con volumen como la referencia. Evitar trazos negros gruesos, aspecto de pegatina y formas planas.
- Evitar manos humanas realistas, dedos largos, uñas detalladas y anatomía marcada.
- Mantener proporción entre mano, manga y objetos. Los celulares deben tener tamaño normal, sin parecer tabletas.
- Para generar nuevas escenas, incluir esta restricción en el prompt y revisar visualmente el resultado antes de entregarlo.

# Regla de negocio obligatoria para guiones de Archivo 3:33

Antes de crear, ampliar o reescribir cualquier guion, lee esta sección y aplícala. Revisa el resultado contra estas reglas antes de entregarlo. Si incumple alguna, corrígelo antes de darlo por terminado.

## Coherencia y dirección

- Define la premisa, duración objetivo, formato y punto de vista. Abre con una situación concreta que introduzca al espectador en la escena.
- Cada escena debe aportar una pista, acción, decisión o consecuencia. Fusiona escenas que repitan la misma función.
- Revisa la continuidad de lugares, tiempos, acciones, objetos y de lo que sabe cada personaje. Si hay un giro, introduce antes una pista que cobre sentido al final.
- Escribe frases naturales al decirlas en voz alta. Usa detalles y gestos concretos para transmitir emoción. Evita explicar lo que ya muestra la imagen.
- Cuando el relato se base en hechos reales, distingue los hechos documentados de la dramatización y aclara si el protagonista o el testimonio son ficticios.

## Ritmo y cierre

- Usa puntos, saltos de párrafo y puntos suspensivos puntuales para orientar las pausas. Reserva las pausas largas para pistas, decisiones y revelaciones. Separa en un párrafo propio la frase que necesite énfasis. Los espacios extra entre palabras no garantizan pausas en ElevenLabs.
- Ajusta el texto a la duración objetivo con margen para las pausas y el cierre. Si no se ha medido la narración, presenta la duración como estimada.
- Diseña una imagen final que funcione en silencio. Mantén el último plano entre 2 y 4 segundos después de la última palabra. Deja desaparecer el subtítulo y conserva el ambiente si lo pide la escena.
- Si el generador corta al terminar el audio, indica cuántos segundos de silencio se deben añadir al MP3 antes del montaje para sostener ese plano.

## Entrega

- Entrega JSON válido con titulo, formato (short para vertical o largo para horizontal) y escenas. Cada escena lleva texto y movimiento. En texto va únicamente lo que se debe narrar.
- Fuera del JSON, añade una guía breve por escena con lo visible, el ángulo y el gesto o detalle principal. El punto de vista de la voz y el ángulo de cámara se eligen por separado.
- Indica las pausas que importan, su momento y la duración del plano final.
