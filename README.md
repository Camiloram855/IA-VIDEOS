# Estudio de video

## Abrir el estudio en Windows

Haz doble clic en **abrir-estudio.bat** o ejecuta este comando en PowerShell desde la carpeta del proyecto.

```powershell
.\abrir-estudio.bat
```

Se abrirá [el panel local](http://127.0.0.1:8765) en tu navegador. Si la pestaña no aparece, abre el enlace. Mantén la consola abierta mientras trabajas. Cuando termine la exportación, puedes cerrar el estudio con Ctrl+C.

## Primera instalación en otro equipo

Instala Python 3.12 y FFmpeg si aún no los tienes.

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Abre una nueva ventana de PowerShell en la carpeta del proyecto y ejecuta una vez:

```powershell
.\instalar.bat
```

El instalador prepara el entorno local `.venv-ml`. Después ejecuta `.\abrir-estudio.bat`. La primera producción requiere internet para descargar el modelo de transcripción en español. El procesamiento usa la CPU.

## Crear un video

Para empezar, importa **guiones/ejemplo-historia.json** como plantilla y asigna tus propias imágenes y narración.

1. Importa un JSON o pega el guion y pulsa **Cargar escenas**. Elige horizontal (1920 × 1080) o vertical (1080 × 1920).
2. Asigna una imagen por escena o carga un lote numerado en orden. Elige el movimiento de cámara de cada escena.
3. Sube la narración completa en MP3, WAV, M4A u OGG (hasta 200 MB y 30 minutos). Lee el texto de las escenas en orden para sincronizar los cortes y subtítulos.
4. Pulsa **Generar video**. Cuando termine, reproduce el resultado y descarga el MP4, los subtítulos SRT o el proyecto JSON.

## Montar un video de Blender

Carga el guion. En **Fuente del video**, selecciona **Usar video de Blender (MP4)**, carga un archivo de hasta 200 MB y 30 minutos y agrega la narración. En el montaje se conservan los cortes del MP4, se sustituye su audio por la voz y se generan subtítulos. El video se ajusta al formato elegido sin recortar el encuadre. Si hace falta, se sostiene el último fotograma hasta tres segundos después de la última palabra. Para que los gestos y cortes coincidan con la voz, ajusta la narración a los tiempos del video antes de subirla.

## Narración para ElevenLabs

Después de cargar las escenas, abre **Texto para ElevenLabs** debajo del selector de formato. Pulsa **Copiar narración** o **Descargar .txt**. Cada escena ocupa un párrafo, sin títulos ni indicaciones de cámara. Si editas el JSON, vuelve a pulsar **Cargar escenas**. Genera la voz en ElevenLabs y sube el audio al panel.

## Movimiento de cámara

Elige un movimiento debajo de cada imagen. También puedes indicar `movimiento` en cada escena del JSON.

| Efecto | Valores |
|---|---|
| Cámara fija | `fijo` |
| Zoom | `zoom_in`, `zoom_out`, `zoom_intenso`, `zoom_retorno` |
| Desplazamiento | `pan_izq`, `pan_der`, `pan_arriba`, `pan_abajo` |
| Diagonal | `diagonal_arriba_izq`, `diagonal_arriba_der`, `diagonal_abajo_izq`, `diagonal_abajo_der` |

Si omites el movimiento, se aplica un acercamiento suave.

## Ejemplo de guion

```json
{
  "titulo": "La puerta",
  "formato": "short",
  "escenas": [
    {"texto": "A medianoche escuché tres golpes en la puerta."},
    {"texto": "Miré por la mirilla y me vi a mí mismo."}
  ]
}
```

Usa `short` para vertical o `largo` para horizontal. Se admiten de 1 a 100 escenas.

## Dónde quedan los archivos

Cada producción se guarda en una carpeta propia dentro de `salida/`. Los archivos que subes se conservan en `assets/subidos/`. El JSON guarda las rutas de los archivos multimedia. Si cambias de equipo, copia también los recursos manteniendo sus rutas.
