import unittest
from estudio.importado import validar, alinear_escenas, ruta_local


class ImportadoTests(unittest.TestCase):
    def test_audio_con_omision_no_desplaza_escena(self):
        g={'escenas':[{'texto':'Uno dos extra tres.'},{'texto':'Cuatro cinco seis siete ocho nueve.'}]}
        w=[{'p':p,'t0':i,'t1':i+.5} for i,p in enumerate('Uno dos tres Cuatro cinco seis siete ocho nueve'.split())]
        self.assertEqual(alinear_escenas(g,w,10),[0,3])

    def test_audio_equivocado_se_rechaza(self):
        with self.assertRaises(ValueError):
            alinear_escenas({'escenas':[{'texto':'Una historia diferente.'}]},[{'p':'Hola','t0':0,'t1':1}],2)

    def test_escena_sin_texto(self):
        with self.assertRaises(ValueError): validar({'escenas':[{'texto':''}]})

    def test_ruta_fuera_del_proyecto(self):
        with self.assertRaises(ValueError): ruta_local('../fuera.txt')


if __name__=='__main__': unittest.main()
