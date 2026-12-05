import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from estudio import config, imagenes, orquestador


class ImagenesTest(unittest.TestCase):
    def test_importacion_cache_y_cambio_de_contenido(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            origen = raiz / 'fuente.png'
            Image.new('RGB', (160, 90), 'red').save(origen)
            cfg = config.cargar()
            cfg['formatos']['largo'] = {'w': 160, 'h': 90}
            g = {'formato': 'largo', 'motor_imagen': 'importadas',
                 'escenas': [{'imagen': 'empty room', 'archivo_imagen': 'fuente.png'}]}
            with patch.object(imagenes, 'RAIZ', raiz):
                dest = imagenes.generar(g, cfg, raiz / 'salida')[1]
                marca = dest.stat().st_mtime_ns
                imagenes.generar(g, cfg, raiz / 'salida')
                self.assertEqual(marca, dest.stat().st_mtime_ns)
                Image.new('RGB', (160, 90), 'blue').save(origen)
                imagenes.generar(g, cfg, raiz / 'salida')
                with Image.open(dest) as img:
                    self.assertEqual(img.getpixel((0, 0)), (0, 0, 255))
                g['escenas'][0]['archivo_imagen'] = '../fuera.png'
                with self.assertRaises(RuntimeError):
                    imagenes.generar(g, cfg, raiz / 'salida')

    def test_etapa_imagenes_no_genera_voz(self):
        with tempfile.TemporaryDirectory() as tmp:
            g = {'titulo': 'prueba', 'formato': 'largo', 'escenas': [{'texto': 'Prueba'}]}
            with patch.object(orquestador, 'verificar_ffmpeg'), \
                 patch.object(orquestador.guion_mod, 'cargar', return_value=g), \
                 patch.object(orquestador, 'carpeta_salida', return_value=Path(tmp)), \
                 patch.object(orquestador, 'Registro'), \
                 patch.object(orquestador.voz, 'generar') as voz, \
                 patch.object(orquestador.imagenes, 'generar') as generar:
                orquestador.producir('irrelevante.json', etapa='imagenes')
                voz.assert_not_called()
                generar.assert_called_once()


if __name__ == '__main__':
    unittest.main()
