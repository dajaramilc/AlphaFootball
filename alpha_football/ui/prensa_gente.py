# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LOS NUEVE DIARIOS Y SUS VEINTISIETE PERIODISTAS
Datos visuales de la prensa: el color, la tinta legible, el papel y el objeto de cada diario (DIARIOS),
y la ropa y rasgos de sus tres periodistas (GENTE), en el mismo orden que prensa_medios.MEDIOS['periodistas'].
"""
from __future__ import annotations

from alpha_football.ui import manga as M

# color: tira y letrero; tinta: texto legible sobre ese color; papel: fondo de su portada; objeto: utilería en sala
DIARIOS = {
    'serio': {
        'color': (38, 72, 128), 'tinta': M.PAPEL, 'papel': (243, 240, 230), 'objeto': 'libreta',
    },
    'sensacionalista': {
        'color': (250, 204, 21), 'tinta': M.TINTA, 'papel': (255, 250, 232), 'objeto': 'microfono',
    },
    'aficion': {
        'color': (20, 104, 62), 'tinta': M.PAPEL, 'papel': (240, 246, 238), 'objeto': 'bufanda',
    },
    'economia': {
        'color': (156, 26, 64), 'tinta': M.PAPEL, 'papel': (251, 235, 222), 'objeto': 'calculadora',
    },
    'cantera': {
        'color': (146, 206, 52), 'tinta': M.TINTA, 'papel': (242, 249, 232), 'objeto': 'cuaderno_verde',
    },
    'datos': {
        'color': (56, 194, 222), 'tinta': M.TINTA, 'papel': (236, 244, 249), 'objeto': 'tableta',
    },
    'historia': {
        'color': (110, 68, 32), 'tinta': M.PAPEL, 'papel': (238, 226, 202), 'objeto': 'libro',
    },
    'humor': {
        'color': (242, 118, 28), 'tinta': M.TINTA, 'papel': (255, 245, 224), 'objeto': 'tarjeta',
    },
    'mundo': {
        'color': (110, 46, 156), 'tinta': M.PAPEL, 'papel': (244, 241, 248), 'objeto': 'telefono',
    },
}

# Tres periodistas por diario en el mismo orden que prensa_medios.MEDIOS[clave]['periodistas'].
# Cada uno lleva peinado propio y silueta distinta; Amalia, Rufino y Marisol quedan exactamente como antes.
GENTE = {
    'serio': [
        # 0: Amalia Renglones (sin cambios)
        {
            'ropa': ((58, 84, 130), M.PAPEL, True),
            'rasgos': {
                'pelo': 'mono', 'color': 'negro', 'extras': ('gafas', 'aretes'),
                'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'delgado', 'piel': 1, 'cara': 'normal', 'nariz': 'fina', 'talla': 'media',
            },
        },
        # 1: Tadeo Pizarra
        {
            'ropa': ((44, 58, 86), (186, 204, 228), True),
            'rasgos': {
                'pelo': 'sienes', 'color': 'castano', 'barba': 'candado', 'extras': ('gafas',),
                'anos': 1, 'labios': 'finos', 'cejas': 'normales', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'normal', 'piel': 2, 'cara': 'alargada', 'mandibula': 'cuadrada',
                'nariz': 'normal', 'ojos': 'normales', 'talla': 'alta',
            },
        },
        # 2: Inés Compás
        {
            'ropa': ((78, 112, 154), (236, 242, 250), False),
            'rasgos': {
                'pelo': 'media_melena', 'color': 'pelirrojo', 'barba': 'no', 'extras': ('aretes', 'pecas'),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'delgado', 'piel': 0, 'cara': 'corazon', 'mandibula': 'puntiaguda',
                'nariz': 'fina', 'ojos': 'grandes', 'talla': 'baja',
            },
        },
    ],
    'sensacionalista': [
        # 0: Rufino Alarma (sin cambios)
        {
            'ropa': ((196, 30, 40), (255, 214, 0), True),
            'rasgos': {
                'pelo': 'engominado', 'color': 'negro', 'barba': 'manubrio',
                'labios': 'normales', 'cejas': 'tupidas', 'mirada': 'risuena', 'boca': 'risa',
                'cuerpo': 'fuerte', 'piel': 2, 'cara': 'normal', 'nariz': 'larga', 'talla': 'media',
            },
        },
        # 1: Casandra Rumor
        {
            'ropa': ((176, 26, 56), (255, 214, 0), False),
            'rasgos': {
                'pelo': 'melena', 'color': 'platino', 'barba': 'no', 'extras': ('aretes',),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'risuena', 'boca': 'sonrisa',
                'cuerpo': 'delgado', 'piel': 1, 'cara': 'fina', 'mandibula': 'pomulos',
                'nariz': 'fina', 'ojos': 'grandes', 'talla': 'alta',
            },
        },
        # 2: Maikol Primicia
        {
            'ropa': ((230, 178, 22), (28, 28, 34), False),
            'rasgos': {
                'pelo': 'tupe', 'color': 'rubio', 'barba': 'chinstrap', 'extras': ('aretes', 'tatuajes_cuello'),
                'anos': 0, 'labios': 'normales', 'cejas': 'tupidas', 'mirada': 'fiera', 'boca': 'risa',
                'cuerpo': 'normal', 'piel': 4, 'cara': 'triangular', 'mandibula': 'cuadrada',
                'nariz': 'ancha', 'ojos': 'normales', 'talla': 'media',
            },
        },
    ],
    'aficion': [
        # 0: Marisol Bombo (sin cambios)
        {
            'ropa': ((24, 120, 70), M.PAPEL, False),
            'rasgos': {
                'pelo': 'melena_rizada', 'color': 'castano', 'extras': ('aretes', 'vincha'),
                'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'risuena', 'boca': 'sonrisa',
                'cuerpo': 'normal', 'piel': 3, 'cara': 'normal', 'nariz': 'fina', 'talla': 'media',
            },
        },
        # 1: Chucho Bandera
        {
            'ropa': ((32, 86, 52), (234, 236, 226), False),
            'rasgos': {
                'pelo': 'rizos', 'color': 'negro', 'barba': 'cerrada', 'extras': ('vincha',),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'tupidas', 'mirada': 'risuena', 'boca': 'risa',
                'cuerpo': 'fuerte', 'piel': 5, 'cara': 'redonda', 'mandibula': 'redonda',
                'nariz': 'ancha', 'ojos': 'normales', 'talla': 'media',
            },
        },
        # 2: Nando Garganta
        {
            'ropa': ((52, 134, 86), (22, 48, 34), False),
            'rasgos': {
                'pelo': 'cresta', 'color': 'castano_claro', 'barba': 'chivera', 'extras': ('tatuajes_cuello',),
                'anos': 1, 'labios': 'dientes_separados', 'cejas': 'tupidas', 'mirada': 'fiera', 'boca': 'dientes',
                'cuerpo': 'fuerte', 'piel': 3, 'cara': 'ancha', 'mandibula': 'cuadrada',
                'nariz': 'larga', 'ojos': 'hundidos', 'talla': 'alta',
            },
        },
    ],
    'economia': [
        # 0: Prudencia Saldo
        {
            'ropa': ((134, 30, 56), M.PAPEL, True),
            'rasgos': {
                'pelo': 'coleta', 'color': 'castano', 'barba': 'no', 'extras': ('gafas', 'aretes'),
                'anos': 1, 'labios': 'finos', 'cejas': 'finas', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'delgado', 'piel': 2, 'cara': 'fina', 'mandibula': 'puntiaguda',
                'nariz': 'fina', 'ojos': 'normales', 'talla': 'media',
            },
        },
        # 1: Ernesto Factura
        {
            'ropa': ((86, 44, 56), (242, 224, 212), True),
            'rasgos': {
                'pelo': 'tapado', 'color': 'cano', 'barba': 'mostacho', 'extras': ('gafas',),
                'anos': 2, 'labios': 'finos', 'cejas': 'tupidas', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'fuerte', 'piel': 1, 'cara': 'rectangular', 'mandibula': 'cuadrada',
                'nariz': 'larga', 'ojos': 'caidos', 'talla': 'media',
            },
        },
        # 2: Olga Centavo
        {
            'ropa': ((170, 58, 82), (255, 240, 230), True),
            'rasgos': {
                'pelo': 'flequillo_recto', 'color': 'rubio', 'barba': 'no', 'extras': ('aretes',),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'delgado', 'piel': 0, 'cara': 'corta', 'mandibula': 'pomulos',
                'nariz': 'fina', 'ojos': 'normales', 'talla': 'baja',
            },
        },
    ],
    'cantera': [
        # 0: Benjamín Brote (muy joven)
        {
            'ropa': ((122, 180, 48), (244, 250, 232), False),
            'rasgos': {
                'pelo': 'flequillo', 'color': 'castano_claro', 'barba': 'no', 'extras': ('pecas',),
                'anos': 0, 'labios': 'normales', 'cejas': 'normales', 'mirada': 'risuena', 'boca': 'sonrisa',
                'cuerpo': 'delgado', 'piel': 1, 'cara': 'corta', 'mandibula': 'redonda',
                'nariz': 'fina', 'ojos': 'grandes', 'orejas': 'grandes', 'talla': 'baja',
            },
        },
        # 1: Alba Potrero
        {
            'ropa': ((78, 134, 48), (224, 246, 170), False),
            'rasgos': {
                'pelo': 'trenzas', 'color': 'negro', 'barba': 'no', 'extras': ('aretes',),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'normales', 'mirada': 'risuena', 'boca': 'sonrisa',
                'cuerpo': 'normal', 'piel': 5, 'cara': 'normal', 'mandibula': 'hoyuelo',
                'nariz': 'ancha', 'ojos': 'grandes', 'talla': 'media',
            },
        },
        # 2: Don Lucho Vivero (mayor)
        {
            'ropa': ((90, 116, 60), (236, 230, 208), True),
            'rasgos': {
                'pelo': 'corona', 'color': 'cano', 'barba': 'canosa', 'extras': ('gafas',),
                'anos': 2, 'labios': 'normales', 'cejas': 'tupidas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'fuerte', 'piel': 3, 'cara': 'redonda', 'mandibula': 'redonda',
                'nariz': 'ancha', 'ojos': 'caidos', 'orejas': 'grandes', 'talla': 'baja',
            },
        },
    ],
    'datos': [
        # 0: Decio Promedio
        {
            'ropa': ((32, 124, 146), M.PAPEL, True),
            'rasgos': {
                'pelo': 'cepillo', 'color': 'negro', 'barba': 'dias', 'extras': ('gafas',),
                'anos': 0, 'labios': 'finos', 'cejas': 'normales', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'delgado', 'piel': 2, 'cara': 'rectangular', 'mandibula': 'cuadrada',
                'nariz': 'normal', 'ojos': 'normales', 'talla': 'alta',
            },
        },
        # 1: Violeta Decimal
        {
            'ropa': ((52, 166, 192), (20, 56, 70), False),
            'rasgos': {
                'pelo': 'raya_medio', 'color': 'negro', 'barba': 'no', 'extras': ('gafas', 'aretes'),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'delgado', 'piel': 4, 'cara': 'fina', 'mandibula': 'puntiaguda',
                'nariz': 'fina', 'ojos': 'normales', 'talla': 'media',
            },
        },
        # 2: Iker Porcentaje
        {
            'ropa': ((44, 88, 112), (118, 218, 236), False),
            'rasgos': {
                'pelo': 'mono_rapado', 'color': 'castano_claro', 'barba': 'mosca', 'extras': (),
                'anos': 0, 'labios': 'normales', 'cejas': 'normales', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'normal', 'piel': 1, 'cara': 'alargada', 'mandibula': 'hoyuelo',
                'nariz': 'larga', 'ojos': 'hundidos', 'talla': 'media',
            },
        },
    ],
    'historia': [
        # 0: Anselmo Añejo (mayor)
        {
            'ropa': ((108, 70, 38), (236, 222, 192), True),
            'rasgos': {
                'pelo': 'calvo', 'color': 'cano', 'barba': 'larga', 'extras': ('gafas',),
                'anos': 2, 'labios': 'finos', 'cejas': 'tupidas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'delgado', 'piel': 2, 'cara': 'alargada', 'mandibula': 'normal',
                'nariz': 'larga', 'ojos': 'caidos', 'talla': 'media',
            },
        },
        # 1: Leonor Vitrina (mayor)
        {
            'ropa': ((142, 98, 56), (248, 238, 218), True),
            'rasgos': {
                'pelo': 'melena_peinada', 'color': 'cano', 'barba': 'no', 'extras': ('aretes',),
                'anos': 2, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'seria', 'boca': 'media',
                'cuerpo': 'normal', 'piel': 1, 'cara': 'normal', 'mandibula': 'pomulos',
                'nariz': 'fina', 'ojos': 'normales', 'talla': 'media',
            },
        },
        # 2: Rosendo Archivo
        {
            'ropa': ((84, 54, 34), (214, 188, 148), True),
            'rasgos': {
                'pelo': 'entradas', 'color': 'castano', 'barba': 'patillas', 'extras': (),
                'anos': 1, 'labios': 'normales', 'cejas': 'tupidas', 'mirada': 'seria', 'boca': 'seria',
                'cuerpo': 'fuerte', 'piel': 4, 'cara': 'ancha', 'mandibula': 'cuadrada',
                'nariz': 'ancha', 'ojos': 'hundidos', 'talla': 'alta',
            },
        },
    ],
    'humor': [
        # 0: Pepe Gambeta
        {
            'ropa': ((232, 114, 30), (30, 30, 34), False),
            'rasgos': {
                'pelo': 'remolino', 'color': 'castano', 'barba': 'bigote', 'extras': (),
                'anos': 0, 'labios': 'dientes_salientes', 'cejas': 'normales', 'mirada': 'risuena', 'boca': 'risa',
                'cuerpo': 'normal', 'piel': 2, 'cara': 'redonda', 'mandibula': 'hoyuelo',
                'nariz': 'ancha', 'ojos': 'grandes', 'orejas': 'grandes', 'talla': 'baja',
            },
        },
        # 1: Lola Carcajada
        {
            'ropa': ((216, 86, 36), (255, 232, 178), False),
            'rasgos': {
                'pelo': 'coleta', 'color': 'pelirrojo', 'barba': 'no', 'extras': ('pecas', 'aretes'),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'risuena', 'boca': 'risa',
                'cuerpo': 'normal', 'piel': 0, 'cara': 'corazon', 'mandibula': 'redonda',
                'nariz': 'normal', 'ojos': 'grandes', 'talla': 'media',
            },
        },
        # 2: Kike Rabona
        {
            'ropa': ((186, 84, 24), (255, 196, 88), False),
            'rasgos': {
                'pelo': 'cubana', 'color': 'negro', 'barba': 'herradura', 'extras': ('aretes',),
                'anos': 0, 'labios': 'dientes_separados', 'cejas': 'tupidas', 'mirada': 'risuena', 'boca': 'sonrisa',
                'cuerpo': 'delgado', 'piel': 3, 'cara': 'triangular', 'mandibula': 'puntiaguda',
                'nariz': 'larga', 'ojos': 'normales', 'talla': 'alta',
            },
        },
    ],
    'mundo': [
        # 0: Greta Escala (nórdica)
        {
            'ropa': ((108, 52, 154), (242, 236, 250), False),
            'rasgos': {
                'pelo': 'media_melena', 'color': 'rubio', 'barba': 'no', 'extras': ('aretes',),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'delgado', 'piel': 0, 'cara': 'fina', 'mandibula': 'pomulos',
                'nariz': 'fina', 'ojos': 'grandes', 'orejas': 'pequenas', 'talla': 'alta',
            },
        },
        # 1: Kenji Maleta (asiático)
        {
            'ropa': ((68, 46, 120), (226, 218, 246), True),
            'rasgos': {
                'pelo': 'puntas', 'color': 'negro', 'barba': 'no', 'extras': ('gafas',),
                'anos': 0, 'labios': 'finos', 'cejas': 'finas', 'mirada': 'tranquila', 'boca': 'media',
                'cuerpo': 'delgado', 'piel': 1, 'cara': 'alargada', 'mandibula': 'puntiaguda',
                'nariz': 'fina', 'ojos': 'rasgados', 'talla': 'media',
            },
        },
        # 2: Oumar Pasaporte (africano)
        {
            'ropa': ((138, 54, 134), (248, 232, 252), True),
            'rasgos': {
                'pelo': 'afro', 'color': 'negro', 'barba': 'corta', 'extras': (),
                'anos': 0, 'labios': 'gruesos', 'cejas': 'tupidas', 'mirada': 'risuena', 'boca': 'sonrisa',
                'cuerpo': 'fuerte', 'piel': 7, 'cara': 'ancha', 'mandibula': 'cuadrada',
                'nariz': 'ancha', 'ojos': 'normales', 'talla': 'alta',
            },
        },
    ],
}
