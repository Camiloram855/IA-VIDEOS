# Estado del proyecto — 13/11/2026

Proyecto activo: guiones/brote-cero.json (Brote cero: la llamada).
Siete escenas horizontales, voz Supertonic local y originales ImageGen en assets/brote-cero/.
Referencias del usuario en assets/referencias/.

El usuario pidió eliminar los proyectos anteriores: se eliminaron los otros cuatro JSON de guiones/ y las siete carpetas antiguas de salida/, incluidas las pruebas. Se conservaron código, entornos, modelos, música y personajes.

Cambios: motor importadas en CLI y panel; rutas restringidas al proyecto; caché por contenido y configuración; referencia SDXL incluida; semilla SDXL reproducible; caché persistida por escena; etapa imágenes independiente de voz; ficha del personaje corregida.

Pruebas unitarias: 2 aprobadas. Compilación Python aprobada.
ImageGen se utilizó desde Codex. El panel reutiliza originales aprobados, no llama automáticamente a ImageGen. SDXL sigue disponible sin garantía de igualar estas imágenes.

Producción: .venv\Scripts\python.exe run.py guiones/brote-cero.json
Panel: abrir-estudio.bat
Dirección visual y prompts: assets/brote-cero/DIRECCION.md

Exportación verificada: salida/brote-cero-la-llamada/final.mp4.
Duración 72,43 s; 1920x1080; 30 fps; H.264 y AAC estéreo; 87.360.006 bytes.
FFmpeg decodificó el archivo completo sin errores. Siete imágenes originales únicas.
Revisión visual: ilustraciones generadas y fotograma renderizado con subtítulos.

## Continuación — 15/11/2026
Proyecto nuevo: guiones/la-noticia.json, historia literal del usuario (guiones/la-noticia-original.txt), 330 palabras, 22 planos, aproximadamente 2:38.
Nueve imágenes nuevas en assets/la-noticia/ y planos reutilizados de assets/brote-cero/.
Modo texto_literal: evita reescritura de puntuación en TTS. Los subtítulos toman palabras del guion, con tiempos de ASR, para preservar nombres como Resident Evil.
Pruebas del modo literal: 2 aprobadas. Exportación H.264 High yuv420p / AAC estéreo.
Producción: .venv\Scripts\python.exe run.py guiones/la-noticia.json
El proyecto Brote cero sigue disponible; no se pidió eliminarlo en esta continuación.

## Versión animada y revisada — 15/11/2026
El usuario autorizó revisar la redacción y reducir pausas. Nuevo proyecto guiones/la-noticia-animada.json, con ajustes por proyecto y 318 palabras.
Exportación: La-noticia-animada-revisada.mp4 (103,83 s, 1080p, H.264 yuv420p, AAC). Muestra corta: Muestra-animacion.mp4.
Animación limitada: personaje por capas en planos 1 y 21, lluvia en 4/5/12/15 y luz pulsante en 2/11; el resto conserva cámara. Sin lipsync ni video generativo.
Silencio entre planos medido: media anterior 1,885 s; revisada 0,187 s. Recorte de bordes antes de alinear palabras.
Pruebas: recorte conservando pausas internas, separación sin solapamiento de voz, movimiento del personaje con fondo fijo. Documentación: assets/animacion/README.md.
