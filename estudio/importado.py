"""Producción reproducible desde imágenes y narración subidas al panel."""
from .alinear import transcribir
import difflib
import json
import math
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from .animacion import filtro_kenburns
from .subtitulos import construir, _bloques
from .util import RAIZ, duracion


def ruta_local(value):
    p = (RAIZ / value).resolve()
    if not p.is_relative_to(RAIZ) or not p.is_file():
        raise ValueError('Archivo inexistente o fuera del proyecto.')
    return p


def duracion_video(ruta):
    if ruta.suffix.lower() != '.mp4':
        raise ValueError('El video base debe estar en formato MP4.')
    r = subprocess.run(
        ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
         '-show_entries', 'stream=width,height,duration:format=duration',
         '-of', 'json', str(ruta)],
        capture_output=True, text=True, encoding='utf-8', errors='replace',
    )
    if r.returncode:
        raise ValueError('No se pudo leer el MP4.')
    info = json.loads(r.stdout)
    streams = info.get('streams', [])
    if not streams or not streams[0].get('width') or not streams[0].get('height'):
        raise ValueError('El MP4 no contiene una pista de video válida.')
    segundos = streams[0].get('duration')
    if not segundos or segundos == 'N/A':
        segundos = info.get('format', {}).get('duration')
    try:
        segundos = float(segundos)
    except (ValueError, TypeError):
        raise ValueError('No se pudo determinar la duración del MP4.') from None
    if not 0 < segundos <= 1800:
        raise ValueError('El video debe durar entre 0 segundos y 30 minutos.')
    return segundos


def recurso_visual(escena):
    if not escena.get('archivo_imagen'):
        raise ValueError('Asigna una ilustración a cada escena.')
    return ruta_local(escena['archivo_imagen'])


def render_escena(s, img, n, W, H, cfg, destino):
    vf = filtro_kenburns(s.get('movimiento') or 'zoom_in',n,W,H,30,cfg)
    salida=['-vf',vf+',setsar=1,format=yuv420p','-frames:v',n,'-an','-c:v',
            'libx264','-preset','veryfast','-crf','20','-threads','4',destino]
    ejecutar(['ffmpeg','-y','-v','error','-i',img,*salida])


def fundir_entrada(anterior, actual, fotogramas_previos, fotogramas, destino):
    """Disuelve desde el último fotograma anterior sin solapar el audio."""
    fundido = min(8, fotogramas // 3)
    if fundido < 2:
        return actual
    filtro = (
        f'[0:v]trim=start_frame={fotogramas_previos - 1},setpts=PTS-STARTPTS,'
        'tpad=stop_mode=clone:stop=-1[base];'
        '[1:v]format=yuva420p,'
        f'fade=t=in:s=0:n={fundido}:alpha=1[entrada];'
        '[base][entrada]overlay=shortest=1'
    )
    ejecutar(['ffmpeg','-y','-v','error','-filter_complex_threads','1',
              '-i',anterior,'-i',actual,'-filter_complex',filtro,
              '-frames:v',fotogramas,'-an','-c:v','libx264','-preset','veryfast',
              '-crf','20','-threads','4',destino])
    return destino


def validar(g):
    if not isinstance(g, dict) or not isinstance(g.get('escenas'), list) or not 1 <= len(g['escenas']) <= 100:
        raise ValueError('El JSON necesita entre 1 y 100 escenas.')
    for i, s in enumerate(g['escenas'], 1):
        if not isinstance(s, dict) or not isinstance(s.get('texto'), str) or not s['texto'].strip():
            raise ValueError(f'La escena {i} necesita texto de narración.')
    if g.get('formato', 'largo') not in ('largo', 'short'):
        raise ValueError('El formato debe ser largo o short.')


def clave(t):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', t.lower()))


def alinear_escenas(g, words, duration, *, calcular_cortes=True):
    """ASR conserva los tiempos y palabras; el guion solo localiza cambios de plano."""
    target = ' '.join(s['texto'] for s in g['escenas']).split()
    match = difflib.SequenceMatcher(None, [clave(t) for t in target],
                                  [clave(w['p']) for w in words], autojunk=False)
    mapping = {}
    for block in match.get_matching_blocks():
        for k in range(block.size):
            mapping[block.a+k] = block.b+k
            words[block.b+k]['p'] = target[block.a+k]
    if len(mapping) / max(len(target),len(words),1) < .85:
        raise ValueError('La narración no coincide suficientemente con el JSON. Revisa que sea el mismo guion antes de generar.')
    if not calcular_cortes:
        return []
    starts=[]; offset=0
    for i,s in enumerate(g['escenas']):
        n=len(s['texto'].split())
        candidates=[k for k in range(offset, min(offset+4,offset+n)) if k in mapping]
        if not candidates:
            raise ValueError(f'No se pudo localizar el inicio de la escena {i+1} en el audio.')
        starts.append(0 if i==0 else words[mapping[candidates[0]]]['t0'])
        offset+=n
    if any(b-a < .3 for a,b in zip(starts, starts[1:]+[duration])):
        raise ValueError('Hay escenas demasiado cortas o fuera de orden. Revisa el guion y el audio.')
    return starts


def ejecutar(cmd):
    r=subprocess.run([str(x) for x in cmd],cwd=RAIZ,capture_output=True,text=True,encoding='utf-8',errors='replace')
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:] or r.stdout[-2000:])


def producir(manifest):
    job=manifest.parent
    data=json.loads(manifest.read_text(encoding='utf-8')); g=data['guion']; validar(g)
    audio=ruta_local(data['audio'])
    video_base = ruta_local(data['video_base']) if data.get('video_base') else None
    segundos_video = duracion_video(video_base) if video_base else 0
    images = [] if video_base else [recurso_visual(s) for s in g['escenas']]
    duration=duracion(audio)
    if duration>1800:
        raise ValueError('La narración admite hasta 30 minutos.')
    print('1/3 · Sincronizando palabras con la narración…',flush=True)
    words = transcribir(audio, " ".join(s["texto"] for s in g["escenas"]))
    starts=alinear_escenas(g,words,duration,calcular_cortes=video_base is None)
    cfg=json.loads((RAIZ/'config.json').read_text(encoding='utf-8'))
    fmt=g.get('formato','largo'); W,H=(1920,1080) if fmt=='largo' else (1080,1920)
    construir(words,fmt,cfg,W,H,job/'subtitulos.ass')
    def stamp(t):
        ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    (job/'subtitulos.srt').write_text('\n\n'.join(f"{i}\n{stamp(b[0]['t0'])} --> {stamp(b[-1]['t1'])}\n"+' '.join(w['p'] for w in b) for i,b in enumerate(_bloques(words,cfg['subtitulos']['palabras_por_bloque']),1)),encoding='utf-8')
    filtros = []
    if video_base:
        print('2/3 · Preparando el video base y su cierre…', flush=True)
        visual = video_base
        ultima_palabra = max(w['t1'] for w in words)
        duracion_final = max(segundos_video, duration, ultima_palabra + 3)
        filtros.extend([
            f'scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:reset_sar=1',
            f'pad={W}:{H}:(ow-iw)/2:(oh-ih)/2',
            f'tpad=stop_mode=clone:stop_duration={max(0, duracion_final-segundos_video):.6f}',
        ])
    else:
        visual = job/'visual.mp4'
        duracion_final = duration
        frames=[round(t*30) for t in starts]+[math.ceil(duration*30)]
        segmentos = []
        anterior = None
        for i,(s,img) in enumerate(zip(g['escenas'],images)):
            print(f'2/3 · Animando escena {i+1} de {len(images)}…',flush=True)
            n=frames[i+1]-frames[i]
            actual = job/f'{i:03}.mp4'
            render_escena(s,img,n,W,H,cfg,actual)
            segmento = actual
            if anterior is not None:
                segmento = fundir_entrada(anterior, actual, frames[i]-frames[i-1],
                                          n, job/f'{i:03}-fundido.mp4')
            segmentos.append(segmento)
            anterior = actual
        (job/'lista.txt').write_text(''.join(f"file '{p.name}'\n" for p in segmentos))
        ejecutar(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',job/'lista.txt','-c','copy',job/'visual.mp4'])
    print('3/3 · Exportando video y subtítulos…',flush=True)
    filtros.append(f"subtitles=filename='{(job/'subtitulos.ass').relative_to(RAIZ).as_posix()}':fontsdir='fuentes'")
    audio_args = ['-af','apad'] if video_base else []
    ejecutar(['ffmpeg','-y','-v','error','-i',visual,'-i',audio,'-vf',','.join(filtros),'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','19','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k',*audio_args,'-t',duracion_final,'-movflags','+faststart',job/'final.mp4'])
    print('Video terminado. Ya puedes reproducirlo o descargarlo.',flush=True)


if __name__=='__main__':
    try:
        producir(Path(sys.argv[1]))
    except Exception as e:
        print(f'ERROR: {e}',flush=True); sys.exit(1)
