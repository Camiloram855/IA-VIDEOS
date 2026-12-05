import json
import wave
from pathlib import Path
import numpy as np

def bordes(p):
    with wave.open(str(p), 'rb') as w:
        sr = w.getframerate()
        datos = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        datos = datos.reshape(-1, w.getnchannels()).mean(axis=1)
    ventana = max(1, int(sr*.01))
    rms = [np.sqrt(np.mean(datos[i:i+ventana]**2)) for i in range(0,len(datos),ventana)]
    idx = np.flatnonzero(np.asarray(rms)>.004)
    return (idx[0]*ventana/sr, len(datos)/sr-(idx[-1]+1)*ventana/sr)

def resumen(carpeta, guion, base, trans):
    bord = [bordes(carpeta/'audio'/f'{i:02d}.wav') for i in range(1,23)]
    pausas = [bord[i][1]+max(base,trans)-trans+guion['escenas'][i].get('pausa',0)+bord[i+1][0] for i in range(21)]
    return {'promedio_segundos': round(float(np.mean(pausas)),3),
            'maximo_segundos': round(float(max(pausas)),3), 'pausas': [round(float(p),3) for p in pausas]}

raiz = Path(__file__).resolve().parent
original = json.loads((raiz/'guiones/la-noticia.json').read_text(encoding='utf-8'))
nuevo = json.loads((raiz/'guiones/la-noticia-animada.json').read_text(encoding='utf-8'))
reporte = {
    'anterior': resumen(raiz/'salida/la-noticia-tu-primera-decision-en-el-apocalipsis', original, .55,.45),
    'revisada': resumen(raiz/'salida/la-noticia-version-animada-y-revisada', nuevo,.18,.18),
    'metodo': 'Silencio de borde medido por RMS en ventanas de 10 ms, umbral 0.004; más separación neta del montaje.'
}
(raiz/'assets/animacion/ritmo.json').write_text(json.dumps(reporte,indent=2),encoding='utf-8')
print(json.dumps(reporte,indent=2))
