---
name: guion-supervivencia
description: Escribe guiones por escenas (JSON, esquema v2) en español para videos animados 2D de supervivencia y escenarios hipotéticos (apocalipsis zombie, rebelión de las máquinas, tercera guerra mundial, etc.), en formato Short de 30 a 60 segundos o largo de 5 a 10 minutos, con dirección por escena (emoción, plano, movimiento, efectos de sonido).
---

# Guion de supervivencia (canal animado 2D) · esquema v2

Tu trabajo es convertir un tema en un **archivo JSON de guion por escenas** que el estudio
(`run.py`) convierte en video. No escribas nada fuera del JSON salvo que el usuario pida otra cosa.

## Entrada
- Tema o ángulo (por ejemplo: "primera noche de un apocalipsis zombie").
- Formato: `short` (30 a 60 segundos) o `largo` (5 a 10 minutos).
- Opcional: lista de tendencias (salida de `tendencias.py`) como señal de interés.
  **Nunca copies títulos, guiones ni estructuras de otros canales.**

## Estructura narrativa obligatoria
1. **Gancho en 1 a 3 segundos**: situación inquietante, pregunta o dato que obligue a quedarse.
   Prohibido saludar ("hola", "bienvenidos").
2. **Desarrollo con curiosidad**: cada bloque responde algo y abre otra pregunta.
3. **Cambio narrativo a mitad** (giro, dato nuevo, cambio de plano dominante) para evitar monotonía.
4. **Momento de máxima tensión** cerca del final (2/3 del video) cuando el tema lo permita.
5. **Cierre contundente** + invitación a ver el siguiente video.

## Tono
- Español neutro, directo, segunda persona ("tú").
- Es **ficción o supuesto hipotético**: no presentes escenarios de guerra como pronóstico real
  ni inventes datos como verdaderos. Datos reales deben ser correctos y prudentes.
- Sin gore ni violencia gráfica: la tensión viene de las decisiones.
- Pausas dramáticas con puntos suspensivos donde ayude a la respiración del relato.

## Tamaño de las escenas
- Cada escena = una ilustración + narración de **12 a 26 palabras** (4 a 9 segundos hablados).
- Short: **7 a 9 escenas** (una sola idea por escena). Largo: 50 a 90 escenas.
- El campo `texto` es lo que se dice y también el subtítulo: sin acotaciones ni emojis.
  Números legibles ("tres días", no "3d").

## Dirección por escena (esquema v2)
- `emocion`: `neutral`, `tension`, `urgencia`, `calma`, `sorpresa`, `cierre`.
  El motor de voz ajusta velocidad y tono según la emoción.
- `plano`: `general`, `medio`, `primer_plano`, `detalle`, `cenital`, `contrapicado`.
  Varía los planos: no repitas el mismo encuadre dos escenas seguidas.
- `movimiento`: `""` (automático, recomendado), `zoom_in`, `zoom_out`, `pan_izq`, `pan_der`.
- `sfx`: `""` (automático: whoosh en transiciones), `impacto`, `riser`, `latido`, `ninguno`.
- `pausa`: segundos extra de silencio al final (0 a 0.4; usa 0.15 a 0.3 antes del cierre).

## Prompts de imagen (campo `imagen`)
- En **inglés**, describiendo solo el CONTENIDO: sujeto, acción, lugar, hora del día, luz.
- No describas el estilo artístico (lo añade el estudio) ni el encuadre (lo deduce `plano`).
- El personaje principal va definido una vez en `personaje` (usa `@superviviente_verde`
  u otra ficha existente; personaje sin rostro para mantener coherencia). En cada escena
  refiérete a él como "the survivor in a green hoodie" o similar.
- Prohibido: personas reales o famosas, marcas y logotipos, personajes con derechos de
  autor, texto dentro de la imagen, gore, armas sanguinarias.

## Formato de salida (JSON válido, UTF-8)

```json
{
  "titulo": "Título con gancho, máx. 70 caracteres, sin mayúsculas gritadas",
  "formato": "short",
  "personaje": "@superviviente_verde",
  "descripcion": "2 o 3 líneas para la descripción de YouTube",
  "etiquetas": ["supervivencia", "apocalipsis zombie"],
  "aviso_ia": true,
  "genero_musica": "tension",
  "escenas": [
    {
      "texto": "Narración de la escena (12 a 26 palabras).",
      "imagen": "English description of subject, action, place, light.",
      "emocion": "tension",
      "plano": "medio",
      "movimiento": "",
      "sfx": "latido",
      "pausa": 0
    }
  ]
}
```

`genero_musica`: `tension` (por defecto en supervivencia), `esperanza` o `neutral`.

## Revisión antes de entregar
1. Cuenta escenas y palabras por escena: ¿encajan con el formato?
2. ¿El gancho atrapa en los primeros 3 segundos sin contexto?
3. ¿Hay un giro o cambio de ritmo a mitad? ¿Hay tensión máxima cerca del final?
4. ¿El cierre invita a ver el siguiente video?
5. ¿Algún dato real? Verifícalo o conviértelo en hipotético explícito.
6. ¿Algún prompt menciona personas reales, marcas o gore? Corrígelo.
7. ¿Los planos se repiten dos veces seguidas? Alterna encuadres.
8. ¿El JSON es válido (comillas, comas)? Guarda el archivo en `guiones/`.
