import unittest
from estudio.direccion_voz import dirigir_escena
from estudio.voz import _texto_pronunciado, palabras_literales


class TextoLiteralTest(unittest.TestCase):
    def test_conserva_puntuacion_sin_insertar_beats_ni_respiraciones(self):
        texto = 'Imagina que estás en tu cuarto, ahora mismo, acostado, viendo este video en tu celular. Toc. Toc. Toc. —Por favor... ayúdame.'
        partitura = dirigir_escena({'texto': texto, 'emocion': 'tension', 'texto_literal': True})
        self.assertEqual(_texto_pronunciado(partitura), texto)
        self.assertNotIn('<breath>', partitura['segmentos'][0]['texto'])

    def test_subtitulos_conservan_nombres_y_quitan_repeticiones_asr(self):
        texto = 'Resident Evil. La gente se está convirtiendo.'
        asr = 'residentes vil la gente se se está convirtiendo'.split()
        tiempos = [{'p': p, 't0': i, 't1': i+0.9} for i, p in enumerate(asr)]
        salida = palabras_literales(texto, tiempos, 8)
        self.assertEqual(' '.join(p['p'] for p in salida), texto)
        self.assertTrue(all(p['t0'] <= p['t1'] for p in salida))
