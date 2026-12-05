"""Extrae tres planos completos de la exportación ya terminada."""
from pathlib import Path
import shutil
from estudio.util import duracion, ejecutar

raiz = Path(__file__).resolve().parent
carpeta = raiz / 'salida/la-noticia-version-animada-y-revisada'
final = carpeta / 'final.mp4'
duraciones = [duracion(carpeta/'escenas'/f'{i:02d}.mp4') for i in range(1,23)]
filtros = []
elegidas = (1, 4, 21)
for j,i in enumerate(elegidas):
    inicio = sum(duraciones[:i-1]) - (i-1)*.18
    fin = inicio + duraciones[i-1] - .18
    filtros.extend([f'[0:v]trim=start={inicio:.6f}:end={fin:.6f},setpts=PTS-STARTPTS[v{j}]',
                    f'[0:a]atrim=start={inicio:.6f}:end={fin:.6f},asetpts=PTS-STARTPTS[a{j}]'])
filtros.append(''.join(f'[v{j}][a{j}]' for j in range(3))+'concat=n=3:v=1:a=1[v][a]')
ejecutar(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',final,
          '-filter_complex',';'.join(filtros),'-map','[v]','-map','[a]',
          '-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p',
          '-c:a','aac','-b:a','192k','-movflags','+faststart',raiz/'Muestra-animacion.mp4'])
shutil.copy2(final, raiz/'La-noticia-animada-revisada.mp4')
print('Muestra y video completo listos.')
