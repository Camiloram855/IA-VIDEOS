import unittest
import numpy as np
from estudio.ml.voz_supertonic import recortar_bordes
from estudio.render import _duracion_escena


class RitmoTest(unittest.TestCase):
    def test_recorte_preserva_pausa_interna_y_colas(self):
        sr = 1000
        audio = np.concatenate([np.zeros(700), np.ones(200)*.1,
                                np.zeros(300), np.ones(200)*.1, np.zeros(900)])
        resultado = recortar_bordes(audio, sr)
        self.assertEqual(len(resultado), 830)
        self.assertTrue(np.all(resultado[250:550] == 0))
        self.assertEqual(np.count_nonzero(resultado), 400)

    def test_transicion_no_solapa_narracion(self):
        cfg = {'pausa_entre_escenas': .18, 'transiciones': {'activar': True}}
        duracion = _duracion_escena({'pausa': .04}, 5, cfg, .18)
        self.assertAlmostEqual(duracion - .18 - 5, .04)
