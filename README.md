# Estudio de producción de YouTube Shorts (yt-auto)

## Panel de archivos propios (23/11/2026)

Abre `abrir-estudio.bat` y entra en `http://127.0.0.1:8765`.
1. Importa un JSON con `titulo`, `formato` (`largo` o `short`) y `escenas`, cada una con `texto`.
2. Asigna una imagen a cada escena o carga un lote con nombres ordenados 01, 02, 03. Revisa las miniaturas.
3. Sube la narración completa (MP3/WAV/M4A/OGG, hasta 200 MB y 30 minutos).
4. Pulsa Generar video. Al terminar puedes reproducir y descargar MP4, SRT y el proyecto.

`guiones/la-noticia-panel.json` contiene el proyecto de ejemplo con los 19 planos, imágenes y voz de ElevenLabs ya asignados.
Guardar proyecto JSON permite recuperar las asignaciones en este mismo equipo; el JSON no incluye los archivos multimedia.
Los originales subidos se guardan en `assets/subidos` y cada producción en `salida/importado-*`.
La voz permanece continua. Faster-whisper obtiene tiempos de palabra y localiza los cortes según el guion; si detecta una discrepancia grande, detiene la producción. Conviene revisar el resultado, especialmente nombres propios.
Se requiere FFmpeg y el entorno `.venv-ml` existente. La primera carga del modelo de transcripción puede necesitar conexión.
El panel anterior permanece en `/avanzado`. Este flujo admite imágenes fijas con movimiento suave; no importa clips animados de Gemini.

## Nuevo piloto: Brote cero (13/11/2026)

Proyecto activo: `guiones/brote-cero.json`, siete escenas en horizontal 1920×1080.
Las ilustraciones aprobadas están en `assets/brote-cero/`; las referencias originales
se conservan en `assets/referencias/`. Se generaron con ImageGen integrado en Codex.
El motor local SDXL sigue disponible, pero no fue el usado para estas ilustraciones.

```powershell
.venv\Scripts\python.exe run.py guiones/brote-cero.json
```

El nuevo motor `importadas` utiliza `archivo_imagen` de cada escena (ruta dentro
del proyecto). El campo `motor_imagen` del guion selecciona ese motor por defecto;
la opción explícita de CLI/panel tiene prioridad. `--forzar` vuelve a importar
el original; no genera una variante con IA. Para una variante, sustituye el
original aprobado o cambia `archivo_imagen`. El hash del contenido invalida la caché.

La etapa `imagenes` ya no genera voz. La caché visual incluye los ajustes de
generación y la referencia SDXL; las semillas SDXL son estables entre procesos.
Cada escena terminada guarda su caché, permitiendo reanudar tras un fallo.

Pruebas: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.
La generación integrada en Codex no es una API conectada al panel: el panel
importa las imágenes aprobadas. Los motores anteriores conservan su flujo propio.

Sistema de producción audiovisual automatizado: convierte un tema en un guion
dirigido escena por escena, genera ilustraciones consistentes, animación con
parallax 2.5D, narración con emoción, música y efectos, subtítulos sincronizados
palabra a palabra y un montaje final con transiciones cinematográficas.
Todo gratuito (servicio externo opcional de imágenes incluido) y con NVENC acelerado por GPU.

```
tema ──► skills/guion-supervivencia (tu agente IA) ──► guiones/mi_video.json
                                                        │
             panel web (run.py --gui) o CLI:            │
             voz ─► imágenes ─► profundidad ─► render ─► salida/<titulo>/final.mp4
```

## 1. Requisitos (Windows)

| Requisito | Para qué | Instalación |
|---|---|---|
| Python 3.11–3.13 | motor del estudio | `winget install Python.Python.3.12` |
| FFmpeg (con libass + NVENC) | render y audio | `winget install Gyan.FFmpeg` |
| RTX con 8 GB VRAM | SDXL local y NVENC (opcional) | — |
| Internet | voz edge-tts e imágenes Pollinations | — |

```powershell
# en la carpeta del proyecto
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
ffmpeg -version        # comprobar
```

## 2. Opcional: motor local de ML (voz expresiva + SDXL + parallax)

El parallax 2.5D necesita un modelo de profundidad que requiere PyTorch,
que solo soporta hasta Python 3.12/3.13. Se usa un venv separado:

```powershell
py -3.12 -m venv .venv-ml
.venv-ml\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cu126
.venv-ml\Scripts\pip install transformers accelerate safetensors diffusers
.venv-ml\Scripts\pip install supertonic faster-whisper "av<15"
```

- **Voz expresiva (`supertonic`)**: Supertonic 3 corre en CPU (no necesita la
  GPU), soporta etiquetas de interpretación (`<breath>`, `<sigh>`, `<laugh>`)
  y su licencia (OpenRAIL-M) permite uso comercial con atribución. El sistema
  añade un **director de voz automático** (`estudio/direccion_voz.py`) que
  decide respiraciones, pausas dramáticas y ritmo por escena. Los subtítulos
  se alinean con `faster-whisper` (timestamps por palabra reales).
- **SDXL e imágenes**: primer uso descarga el modelo (~6,9 GB).
- **Parallax**: primer uso descarga Depth-Anything-V2-Small (~100 MB). Sin
  `.venv-ml` el estudio funciona igual, con voz `edge` y Ken Burns.

## 3. Producción paso a paso

### A. Crear el guion
1. Abre el panel: `python run.py --gui` → pestaña Proyectos → «＋ Nuevo guion».
2. O pide a tu agente IA que siga `skills/guion-supervivencia/SKILL.md`
   con tu tema; guarda el JSON en `guiones/`.
3. Valida y guarda desde el panel (o `python -c "from estudio import guion; guion.cargar('guiones/tu.json')"`).

### B. Producir
- **Panel web** (recomendado): `python run.py --gui` → elegir motores → «Producir».
  Verás progreso, log, miniaturas por escena y el video final.
- **CLI**:
  ```
  python run.py guiones/mi_video.json
  python run.py guiones/mi_video.json --escena 3       # vista previa de una escena
  python run.py guiones/mi_video.json --forzar         # ignorar caché
  python run.py guiones/mi_video.json --motor-imagen placeholder --motor-voz silencio
  ```

### C. Revisar y ajustar
- Miniaturas en el panel con botón ↻ para **regenerar solo esa escena**.
- El resultado está en `salida/<titulo>/final.mp4` (1080×1920, 30 fps, AAC).

## 4. Motores disponibles

| Componente | Motores | Por defecto |
|---|---|---|
| Voz | `supertonic` (local, expresiva, con respiraciones y suspiros), `edge` (gratuita, internet), `silencio` | `supertonic` |
| Imágenes | `pollinations` (gratuita, internet), `sdxl_local` (GPU, offline), `placeholder` | `pollinations` |
| Animación | `parallax` (2.5D con profundidad), `kenburns` | `parallax` |
| Transiciones | xfade (fade, smoothleft, circleopen…) | activado |
| Música | generada proceduralmente (sin licencias) o `musica/fondo.mp3` | generada |
| Efectos | whoosh, impacto, riser, latido (sintetizados) | automático |

Todo se ajusta en `config.json`: voces por emoción, estilo visual, tamaño de
subtítulos, duración de transiciones, mezcla de audio, etc.

## 5. Calidad del resultado

- 1080×1920, 9:16, 30 fps, H.264 (NVENC), AAC 192 k.
- Audio normalizado a −14 LUFS (estándar de YouTube), música con ducking bajo la voz.
- Subtítulos sincronizados con los tiempos exactos de palabra de edge-tts,
  palabras clave resaltadas y animación de entrada.
- La marca de agua del servicio de imágenes se recorta automáticamente.
- Sin pantallas negras: las pausas entre escenas cubren las transiciones.

## 6. Consejos de producción

- Personaje sin rostro o chibi de ficha (ver `estudio/personajes.py`) = consistencia visual alta.
  Con `@canibal_gamer` la referencia visual (IP-Adapter) es el recorte limpio del personaje
  (`personajes/canibal-gamer/referencia_vista.png`, recortado de `en_escena.png`), no la hoja
  completa: la hoja tiene paneles/etiquetas y el IP-Adapter copia esa composición.
  Reglas para nuevos personajes: (1) la referencia debe ser UN solo ejemplo del personaje en
  escena, sin texto ni paneles; (2) escala IP-Adapter 0,5 (más alto deforma el diseño, más
  bajo ignora la referencia); (3) el negativo debe incluir "character sheet, multiple panels,
  labels, white background".
- 1 escena = 1 idea; 12–26 palabras por escena.
- Subir manualmente a YouTube Studio y declarar contenido generado con IA.
- Para monetizar: revisa las licencias (música generada y efectos son sintéticos,
  libres de derechos; las imágenes de Pollinations son generadas, sin material de terceros).

## 7. Estructura

| Ruta | Para qué |
|---|---|
| `estudio/` | motores del sistema (guion, voz, imágenes, profundidad, animación, subtítulos, audio, render) |
| `estudio/ui/index.html` | panel web |
| `estudio/ml/` | scripts que corren en `.venv-ml` (SDXL, profundidad) |
| `config.json` | configuración global |
| `guiones/` | tus guiones JSON |
| `skills/guion-supervivencia/` | skill para tu agente IA |
| `salida/<titulo>/` | audio, imágenes, profundidad, escenas, sfx, logs y `final.mp4` |
| `tendencias.py` | ranking de videos recientes por vistas/día (requiere `YOUTUBE_API_KEY`) |

## 8. Solución de problemas

- **"No encuentro ffmpeg"**: reinstala FFmpeg y reinicia la terminal.
- **Pollinations agota el tiempo**: reintenta (tiene 4 intentos automáticos) o usa `placeholder`.
- **Pollinations devuelve imágenes genéricas que ignoran el prompt**: la capa
  anónima se degrada cuando el servicio está saturado (aún con código 200).
  Para fidelidad de contenido usa el motor `sdxl_local` (sección 2).
- **SDXL se queda sin VRAM**: cierra navegadores/juegos; el motor revisa la VRAM libre antes de generar.
- **Parallax desactivado**: falta `.venv-ml` (ver sección 2).
- **Subtítulos desfasados**: con el motor `supertonic` ocurre solo si falla la
  alineación (el sistema cae a una estimación; revisa el log). Con `silencio`
  no hay tiempos reales (es solo para pruebas).
