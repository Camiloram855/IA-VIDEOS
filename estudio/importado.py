"""Producción reproducible desde imágenes y narración subidas al panel."""
import argparse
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


def alinear_escenas(g, words, duration):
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
    images=[ruta_local(s['archivo_imagen']) for s in g['escenas']]
    duration=duracion(audio)
    if duration>1800:
        raise ValueError('La narración admite hasta 30 minutos.')
    print('1/3 · Sincronizando palabras con la narración…',flush=True)
    tasks=[{'audio':str(audio),'texto':' '.join(s['texto'] for s in g['escenas']), 'salida':str(job/'palabras.json')}]
    (job/'alinear.json').write_text(json.dumps(tasks,ensure_ascii=False),encoding='utf-8')
    py=RAIZ/'.venv-ml/Scripts/python.exe'
    if not py.exists():
        raise ValueError('Falta el entorno .venv-ml para sincronizar la narración.')
    ejecutar([py,RAIZ/'estudio/ml/alinear.py','--tareas',job/'alinear.json'])
    words=json.loads((job/'palabras.json').read_text(encoding='utf-8'))
    starts=alinear_escenas(g,words,duration)
    cfg=json.loads((RAIZ/'config.json').read_text(encoding='utf-8'))
    cfg['animacion']['kenburns']={'zoom':.045,'supermuestreo':2}
    cfg['subtitulos'].update(animacion_entrada=False,palabras_por_bloque=5)
    fmt=g.get('formato','largo'); W,H=(1920,1080) if fmt=='largo' else (1080,1920)
    construir({}, {'palabras':words},fmt,cfg,W,H,job/'subtitulos.ass')
    def stamp(t):
        ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    (job/'subtitulos.srt').write_text('\n\n'.join(f"{i}\n{stamp(b[0]['t0'])} --> {stamp(b[-1]['t1'])}\n"+' '.join(w['p'] for w in b) for i,b in enumerate(_bloques(words,5),1)),encoding='utf-8')
    frames=[round(t*30) for t in starts]+[math.ceil(duration*30)]
    for i,(s,img) in enumerate(zip(g['escenas'],images)):
        print(f'2/3 · Animando escena {i+1} de {len(images)}…',flush=True)
        n=frames[i+1]-frames[i]
        vf=filtro_kenburns(s.get('movimiento') or 'zoom_in',n,W,H,30,cfg)+',format=yuv420p'
        ejecutar(['ffmpeg','-y','-v','error','-loop','1','-i',img,'-vf',vf,'-frames:v',n,'-an','-c:v','libx264','-preset','veryfast','-crf','20','-threads','4',job/f'{i:03}.mp4'])
    (job/'lista.txt').write_text(''.join(f"file '{i:03}.mp4'\n" for i in range(len(images))))
    ejecutar(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',job/'lista.txt','-c','copy',job/'visual.mp4'])
    print('3/3 · Exportando video y subtítulos…',flush=True)
    vf=f"subtitles=filename='{(job/'subtitulos.ass').relative_to(RAIZ).as_posix()}':fontsdir='fuentes'"
    ejecutar(['ffmpeg','-y','-v','error','-i',job/'visual.mp4','-i',audio,'-vf',vf,'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','19','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-t',duration,'-movflags','+faststart',job/'final.mp4'])
    print('Video terminado. Ya puedes reproducirlo o descargarlo.',flush=True)


if __name__=='__main__':
    try:
        producir(Path(sys.argv[1]))
    except Exception as e:
        print(f'ERROR: {e}',flush=True); sys.exit(1)
