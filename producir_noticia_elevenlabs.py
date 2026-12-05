"""Montaje con audio continuo y subtítulos basados en la grabación importada."""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from estudio.animacion import filtro_kenburns
from estudio.subtitulos import construir, _bloques

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'salida/la-noticia-elevenlabs'
ASSETS = ROOT / 'assets/la-noticia-elevenlabs'


def run(args):
    subprocess.run([str(a) for a in args], cwd=ROOT, check=True)


def norm(s):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', s.lower()))


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument('--preparar', action='store_true')
    ap.add_argument('--unicas', action='store_true')
    args = ap.parse_args()
    source_words = OUT / 'palabras.json'
    if args.unicas:
        OUT = ROOT / 'salida/la-noticia-escenas-unicas'
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / 'escenas').mkdir(exist_ok=True)
    words = json.loads(source_words.read_text(encoding='utf-8'))
    g = json.loads((ROOT / 'guiones/la-noticia-animada.json').read_text(encoding='utf-8'))
    # La grabación omite estas dos palabras. No añadir texto que no se pronuncia.
    g['escenas'][7]['texto'] = g['escenas'][7]['texto'].replace('te acuerdas de algo.', 'te acuerdas.')
    target = ' '.join(s['texto'] for s in g['escenas']).split()
    assert len(target) == len(words), (len(target), len(words))
    differences = [(a, b['p']) for a,b in zip(target, words) if norm(a) != norm(b['p'])]
    assert not differences, differences
    for text, word in zip(target, words):
        word['p'] = text
    for a, b in zip(words, words[1:]):
        assert a['t0'] <= a['t1'] <= b['t0'] + .03, (a,b)
    duration = float(subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'format=duration','-of','default=nw=1:nk=1',str(ASSETS / 'narracion.mp3')]))
    fps = 30
    cfg = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    cfg['animacion']['kenburns'] = {'zoom': .045, 'supermuestreo': 2}
    cfg['subtitulos'].update(palabras_por_bloque=5, animacion_entrada=False)
    cfg['subtitulos']['tamano']['largo'] = 52
    cfg['subtitulos']['margen_inferior']['largo'] = 80
    construir({}, {'palabras': words}, 'largo', cfg, 1920,1080,OUT / 'subtitulos.ass')
    def stamp(t):
        ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    blocks = _bloques(words,5)
    (OUT / 'subtitulos.srt').write_text('\n\n'.join(
        f"{i}\n{stamp(b[0]['t0'])} --> {stamp(b[-1]['t1'])}\n"+' '.join(w['p'] for w in b)
        for i,b in enumerate(blocks,1))+'\n',encoding='utf-8')
    replacements = {5:'ventana.png', 8:'plan.png', 12:'ventana.png',16:'plan.png',17:'mochila.png',22:'mirilla.png'}
    shots=[]; offset=0
    for i, scene in enumerate(g['escenas'],1):
        count=len(scene['texto'].split())
        start = words[offset]['t0'] if offset else 0
        path = str((ASSETS / replacements[i]).relative_to(ROOT)) if i in replacements else scene['archivo_imagen']
        shots.append({'escena':i,'inicio':start,'imagen':path,'movimiento':scene['movimiento'],'texto':scene['texto']})
        # Ver primero al protagonista mirando por la mirilla, luego revelar al vecino.
        if i == 21:
            shots[-1]['imagen']='assets/la-noticia-elevenlabs/mirilla.png'
            shots.append({'escena':i,'inicio':words[offset+4]['t0'],
                          'imagen':scene['archivo_imagen'],'movimiento':'zoom_in','texto':'Es tu vecino...'} )
        offset+=count
    if args.unicas:
        # Mantener una imagen continua en acciones relacionadas, sin volver a ella.
        shots = [s for s in shots if s['escena'] not in (8,10,19,20)]
        unique_map = {5:'assets/brote-cero/02.png',9:'assets/brote-cero/04.png',
                      22:'assets/brote-cero/06.png'}
        for shot in shots:
            if shot['escena'] in unique_map:
                shot['imagen'] = unique_map[shot['escena']]
        hashes = [hashlib.sha256((ROOT/s['imagen']).read_bytes()).hexdigest() for s in shots]
        assert len(hashes) == len(set(hashes)), 'Hay imágenes repetidas en el montaje'
    for i,shot in enumerate(shots):
        shot['fotograma_inicio']=round(shot['inicio']*fps)
        end=round(shots[i+1]['inicio']*fps) if i+1<len(shots) else math.ceil(duration*fps)
        shot['fotogramas']=end-shot['fotograma_inicio']
    manifest={'audio':'assets/la-noticia-elevenlabs/narracion.mp3','duracion_audio':duration,
              'fps':fps,'metodo_subtitulos':'faster-whisper small, tiempos por palabra; texto contrastado con guion',
              'diferencias_lexicas':differences,'planos':shots}
    (OUT/'montaje.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'palabras-revisadas.json').write_text(json.dumps(words,ensure_ascii=False,indent=2),encoding='utf-8')
    if args.preparar:
        print(f'Preparado: {len(words)} palabras, {len(shots)} planos, {duration:.3f} segundos.',flush=True)
        return
    for i,shot in enumerate(shots,1):
        dest=OUT/'escenas'/f'{i:02}.mp4'
        if dest.exists():
            continue
        image=ROOT/shot['imagen']
        assert image.exists(),image
        n=shot['fotogramas']
        vf=filtro_kenburns(shot['movimiento'],n,1920,1080,fps,cfg)+',format=yuv420p'
        print(f'Render {i}/{len(shots)}: {n/fps:.2f}s {image.name}',flush=True)
        run(['ffmpeg','-y','-v','error','-loop','1','-i',image,'-vf',vf,'-frames:v',n,
             '-an','-c:v','libx264','-preset','veryfast','-crf','20','-threads','4',dest])
    listing=OUT/'escenas/lista.txt'
    listing.write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(1,len(shots)+1)))
    run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',listing,'-c','copy',OUT/'visual.mp4'])
    # Una sola pista de voz: sin cortes ni desplazamientos por escena.
    run(['ffmpeg','-y','-v','error','-i',OUT/'visual.mp4','-i',ASSETS/'narracion.mp3',
         '-vf',f"subtitles=filename='{(OUT/'subtitulos.ass').relative_to(ROOT).as_posix()}':fontsdir='fuentes'",
         '-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','19',
         '-threads','4','-pix_fmt','yuv420p','-profile:v','high','-c:a','aac','-b:a','192k',
         '-t',str(duration),'-movflags','+faststart',OUT/'final.mp4'])
    name = 'La-noticia-escenas-unicas' if args.unicas else 'La-noticia-ElevenLabs-sincronizada'
    shutil.copy2(OUT/'final.mp4',ROOT/f'{name}.mp4')
    shutil.copy2(OUT/'subtitulos.srt',ROOT/f'{name}.srt')
    print('Exportacion terminada.',flush=True)


if __name__ == '__main__':
    main()
