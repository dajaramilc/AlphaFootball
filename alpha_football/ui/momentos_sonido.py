# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Lo que se oye en cada escena de los grandes momentos (momento_screen.py). No toca los dibujos: cada entrada es
(ms de la escena, sonido, fuerza), con el ms en que se ve en momentos_*.py. El grito de la tribuna va aparte (ESCENAS).
"""
from __future__ import annotations

from alpha_football import sonidos


def _a(ms: int, nombre: str, fuerza: float = 1.0) -> tuple:
    return ms, nombre, fuerza


SONIDOS: dict = {
    # títulos
    'podio': (_a(1800, 'fanfarria'), _a(1850, 'flash'), _a(2900, 'aplauso', .7)),
    'manteo': (_a(900, 'aplauso', .8),),
    'vuelta': (_a(300, 'aplauso'), _a(1600, 'flash', .7), _a(3200, 'flash', .7)),
    'travesano': (_a(3700, 'palo'), _a(4340, 'patada')),
    'casi_cae': (_a(1600, 'uy'), _a(2500, 'latido'), _a(3300, 'latido'), _a(4850, 'aplauso')),
    'relevo': (_a(1300, 'aplauso', .6), _a(4840, 'fanfarria'), _a(4900, 'flash')),
    'invasion': (_a(1500, 'aplauso'), _a(2800, 'cohete', .7)),
    'vestuario': (_a(1100, 'aplauso', .7),),
    'foto': (_a(2640, 'flash'), _a(2760, 'flash', .8)),
    'fuegos': tuple(_a(ms, 'cohete', f) for ms, f in ((280, .7), (1680, .8), (2680, .6), (4080, .8), (5880, .7))),
    'bus': (_a(1900, 'aplauso'), _a(4500, 'aplauso', .7)),
    'balcon': (_a(2550, 'fanfarria'), _a(2650, 'aplauso', .8)),
    'aeropuerto': (_a(1500, 'flash'), _a(3560, 'fanfarria'), _a(3620, 'flash')),
    'asado': (_a(3400, 'aplauso', .5),),
    # ascenso y descenso (en el descenso, latido o nada)
    'asc_escalon': (_a(2960, 'fanfarria'),),
    'asc_bus': (_a(1500, 'patada'), _a(1600, 'cohete', .8)),
    'asc_hombros': (_a(1100, 'aplauso'),),
    'asc_puerta': (_a(1300, 'patada'), _a(1600, 'aplauso')),
    'desc_lluvia': (_a(1500, 'latido', .7), _a(3500, 'latido', .5)),
    'desc_luces': (_a(2500, 'latido', .7),),
    # fichajes, debuts, goles, partidos y leyendas
    'fich_tunel': (_a(3300, 'flash'), _a(3550, 'flash', .7)),
    'fich_estadio': (_a(950, 'flash'), _a(1000, 'aplauso')),
    'fich_aeropuerto': (_a(1480, 'patada', .85), _a(3560, 'flash'), _a(3780, 'flash', .75), _a(6020, 'aplauso', .65),
                        _a(6480, 'fanfarria', .9), _a(6540, 'flash', .9), _a(6640, 'aplauso', .9)),
    'fich_prensa': (_a(700, 'papel'), _a(1400, 'sello'), _a(2500, 'flash')),
    'deb_entra': (_a(2650, 'aplauso'),),
    'deb_tablero': (_a(3700, 'aplauso', .7),),
    'deb_toque': (_a(3200, 'aplauso', .7),),
    'gol_lluvia': (_a(1900, 'aplauso'),),
    'gol_red': (tuple(_a(ms, 'patada', .7) for ms in (600, 1200, 1650, 2000, 2700))
                + tuple(_a(ms + 330, 'red', .6) for ms in (600, 1200, 1650, 2000, 2700))),
    'par_pasillo': (_a(300, 'aplauso'), _a(3100, 'flash')),
    'par_silla': (_a(1700, 'aplauso', .7),),
    'ley_vuelta': (_a(500, 'aplauso', .7),),
    'ley_adios': (_a(2300, 'aplauso'),),
    'ley_mural': (_a(2800, 'aplauso', .7),),
    'lle_estadio': (_a(1900, 'flash'), _a(2000, 'aplauso')),
    'lle_carro': (_a(3900, 'aplauso', .7),),
    # llegada y fundación
    'llegada_gigante_a': (_a(300, 'flash'), _a(1720, 'flash')),
    'llegada_gigante_b': (_a(150, 'flash', .7), _a(1500, 'flash')),
    'llegada_grande_a': (_a(2500, 'aplauso'),),
    'llegada_grande_b': (_a(2900, 'aplauso'),),
    'llegada_modesto_b': (_a(3500, 'patada'),),
    'llegada_dormido_a': (_a(3400, 'sello', .8),),
    'llegada_humilde_b': (_a(3300, 'sello'),),
    'oficina_grande_a': (_a(4000, 'papel'), _a(5340, 'sello')),
    'oficina_modesto_a': (_a(4500, 'obra', .5),),
    'plantel_gigante_a': (_a(2300, 'flash'), _a(2350, 'aplauso')),
    'plantel_grande_a': (_a(3360, 'aplauso'),),
    'plantel_modesto_a': (_a(2200, 'silbato'),),
    'plantel_modesto_b': (_a(3200, 'flash'),),
    'idea_magnate': (_a(1500, 'papel'), _a(1880, 'monedas', .8), _a(2640, 'monedas')),
    'idea_personalizada': (_a(2200, 'obra'), _a(3400, 'aplauso', .7)),
    'escudo_a': (_a(1200, 'sello'), _a(1250, 'flash', .7)),
    'escudo_b': (_a(1100, 'sello'),),
    'sede_a': (_a(3750, 'aplauso', .7),),
    'sede_b': (_a(3300, 'obra'), _a(4800, 'aplauso', .7)),
    'pitazo_a': (_a(2300, 'silbato'), _a(3000, 'patada')),
    'pitazo_b': (_a(2900, 'aplauso'),),
}


def avanzar(donde: dict, acto: int, escena: str, t: float) -> None:
    """Suena lo que la escena ya alcanzó; cada entrada, una vez por acto."""
    for i, (ms, nombre, fuerza) in enumerate(SONIDOS.get(escena, ())):
        if t >= ms:
            sonidos.una_vez(donde, f'{acto}:{i}', nombre, fuerza)
