"""Construye el montaje sin reescribir una sola frase del original."""
import json
from pathlib import Path
from estudio.direccion_voz import dirigir_escena

raiz = Path(__file__).resolve().parent
parrafos = [p.strip() for p in (raiz / 'guiones/la-noticia-original.txt').read_text(encoding='utf-8').split('\n\n')
            if p.strip() and not p.startswith('[')]
# Intervalos inclusivos de párrafos, imagen, emoción y plano.
plan = [
    (0, 0, 'n01', 'neutral', 'general'),
    (1, 2, 'n02', 'sorpresa', 'detalle'),
    (3, 4, 'b01', 'sorpresa', 'medio'),
    (5, 5, 'n03', 'urgencia', 'general'),
    (6, 7, 'b02', 'tension', 'medio'),
    (8, 10, 'n04', 'neutral', 'general'),
    (11, 11, 'b03', 'neutral', 'cenital'),
    (12, 13, 'n04', 'neutral', 'medio'),
    (14, 15, 'b04', 'tension', 'primer_plano'),
    (16, 20, 'b04', 'tension', 'medio'),
    (21, 21, 'n05', 'tension', 'detalle'),
    (22, 23, 'b02', 'tension', 'general'),
    (24, 24, 'n06', 'sorpresa', 'medio'),
    (25, 26, 'b05', 'tension', 'general'),
    (27, 27, 'n07', 'urgencia', 'general'),
    (28, 29, 'b06', 'tension', 'medio'),
    (30, 30, 'b03', 'urgencia', 'cenital'),
    (31, 31, 'n08', 'tension', 'detalle'),
    (32, 33, 'b05', 'tension', 'general'),
    (34, 35, 'n08', 'tension', 'detalle'),
    (36, 38, 'n09', 'tension', 'primer_plano'),
    (39, 40, 'b06', 'cierre', 'medio'),
]
escenas = []
for i, (inicio, fin, imagen, emocion, plano) in enumerate(plan):
    carpeta = 'la-noticia' if imagen[0] == 'n' else 'brote-cero'
    escenas.append({'texto': ' '.join(parrafos[inicio:fin+1]), 'texto_literal': True,
                    'capitulo': 1 if inicio < 8 else 2 if inicio < 14 else 3 if inicio < 25 else 4 if inicio < 39 else 5,
                    'imagen': 'Approved cinematic illustration for the original narrative, shot ' + str(i+1),
                    'archivo_imagen': f'assets/{carpeta}/{imagen[1:]}.png',
                    'emocion': emocion, 'plano': plano,
                    'movimiento': ['zoom_in', 'pan_der', 'zoom_out', 'pan_izq'][i % 4],
                    'sfx': 'latido' if inicio in (24, 32, 36) else 'ninguno',
                    'pausa': 0.3 if inicio in (24, 32, 36, 39) else 0.1})
original = ' '.join(parrafos)
assert ' '.join(e['texto'] for e in escenas) == original
assert ' '.join(dirigir_escena(e)['segmentos'][0]['texto'] for e in escenas) == original
g = {'titulo': 'La noticia: tu primera decisión en el apocalipsis', 'formato': 'largo',
     'personaje': '@canibal_gamer', 'motor_imagen': 'importadas', 'aviso_ia': True,
     'descripcion': 'Historia de ficción proporcionada por el usuario. Narración íntegra, sin reescritura.',
     'genero_musica': 'tension', 'escenas': escenas}
(raiz / 'guiones/la-noticia.json').write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Verificado: {len(parrafos)} párrafos íntegros, {len(original.split())} palabras, {len(escenas)} planos.')
