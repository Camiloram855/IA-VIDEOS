import json
from pathlib import Path

raiz = Path(__file__).resolve().parent
g = json.loads((raiz / 'guiones/la-noticia.json').read_text(encoding='utf-8'))
textos = [
    'Imagina que estás en tu cuarto, acostado, viendo este video en el celular.',
    'De repente, empiezan a llegarte notificaciones. Una tras otra.',
    'Abres las redes sociales. Todas hablan de una noticia aterradora: ¡la gente se está convirtiendo en caníbal!',
    'Ves videos de personas atacándose en las calles, hospitales colapsados y policías huyendo de algo que parece imposible.',
    'Al principio, piensas que es una broma. Hasta que escuchas un grito al otro lado de la ventana.',
    'Pero tú no eres cualquier persona. Viste todas las temporadas de The Walking Dead y te pasaste casi todos los juegos de Resident Evil. ¡Llevas años preparándote para este momento!',
    'Sabes que necesitas agua, comida y medicamentos. Y, sobre todo, evitar que te muerdan.',
    'Por primera vez, tantas horas jugando videojuegos parecen servir para algo. Pero entonces te acuerdas de algo.',
    'Tu familia. Las personas que más quieres están al otro lado de la ciudad.',
    'Intentas llamarlas. Una vez, dos veces, tres veces. Nadie contesta.',
    'Les escribes por WhatsApp, pero los mensajes se quedan con un solo chulito.',
    'Miras por la ventana. Columnas de humo se elevan entre los edificios y las sirenas no dejan de sonar.',
    'Y, de repente, se va la luz.',
    'Ahora tienes dos opciones: quedarte dentro, asegurar la puerta y esperar a que todo se calme;',
    'o salir a unas calles llenas de infectados para encontrar a tu familia.',
    'Sabes que, en las películas, quien sale sin un plan suele ser el primero en morir. Pero cada minuto que pasa podría ser decisivo.',
    'Agarras una mochila, una linterna y lo poco que tienes para defenderte.',
    'Estás a punto de abrir la puerta cuando escuchas algo.',
    'Tres golpes. Toc, toc, toc.',
    'Alguien susurra desde el otro lado: «Por favor, ayúdame».',
    'Miras por la mirilla. Es tu vecino, pero tiene sangre alrededor de la boca.',
    'Esta es tu primera decisión en el apocalipsis: ¿abres la puerta o te quedas en silencio?',
]
assert len(textos) == len(g['escenas'])
g['titulo'] = 'La noticia: versión animada y revisada'
g['descripcion'] = 'Versión revisada con autorización del usuario: redacción oral, pausas más cortas y animación por capas.'
g['ajustes'] = {
    'pausa_entre_escenas': 0.18,
    'transiciones': {'duracion': 0.18, 'tipos': ['fade']},
    'voz': {'supertonic': {'recortar_silencios': True}},
    'animacion': {'motor': 'capas', 'kenburns': {'zoom': 0.055, 'supermuestreo': 2}},
    'musica': {'volumen': 0.11},
    'audio': {'volumen_sfx': 0.25},
}
for i, (e, texto) in enumerate(zip(g['escenas'], textos)):
    e.update(texto=texto, pausa_voz=0, velocidad_voz=1.06, pausa=0.04)
    if i in (12, 18, 20, 21):
        e['pausa'] = 0.16
    if i in (3, 4, 11, 14):
        e['ambiente'] = 'lluvia'
    if i in (1, 10):
        e['ambiente'] = 'notificaciones'
g['escenas'][0]['capas'] = {'fondo': 'assets/animacion/cama-fondo.png', 'sujeto': 'assets/animacion/cama-personaje.png', 'caja': [0.20, 0.28, 0.63, 0.57], 'tipo': 'respirar'}
g['escenas'][20]['capas'] = {'fondo': 'assets/animacion/vecino-fondo.png', 'sujeto': 'assets/animacion/vecino-personaje.png', 'caja': [0.225, 0.04, 0.48, 0.96], 'tipo': 'temblor'}
(raiz / 'guiones/la-noticia-animada.json').write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding='utf-8')
(raiz / 'guiones/la-noticia-revisada.txt').write_text('\n\n'.join(textos), encoding='utf-8')
print('Versión revisada guardada: 22 planos. Original conservado.')
