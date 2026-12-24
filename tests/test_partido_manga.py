"""El partido en estilo Manga: viñetas, página del gol, animaciones apagadas y figura del pospartido.
Uso: python tests/test_partido_manga.py"""
import os
import re
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import test_presentacion_v410 as T
from alpha_football.ui import match_screen as MS
from alpha_football.ui import postpartido as PP
from alpha_football.ui import prepartido_screen as P
from alpha_football.ui import vinetas as V

screen = T.screen


def _gol(e, lado, minuto=5):
    ctx = e['sim_ctx']
    j = ctx.en_cancha[lado][9]
    e['sim_eventos'] = []
    T._inyectar(e, {'minuto': minuto, 'tipo': 'gol', 'lado': lado, 'equipo_id': ctx.ids_equipo[lado], 'jugador': j, 'jugador_id': j.id,
                    'detalle': "¡Gol!", 'asistente': None, 'defensor': None, 'penal': False})
    e['sim_speed'] = 1000
    while e['sim_minuto'] < minuto:
        e['sim_last_tick'] = -10 ** 9
        e['sim_pausa_hasta'] = 0
        pygame.event.clear()
        MS.render(screen, e)
    return j


def test_todas_las_escenas_se_dibujan():
    e = T.estado_carrera()
    a, b = e['liga'].equipos[:2]
    reparto = V.Reparto(a, b, e)
    p, q = reparto.de(a.jugadores[0], 'l'), reparto.de(b.jugadores[0], 'v')
    for nombre in V.ESCENAS:
        assert V.escena(nombre, (300, 150), p, q, 1, V.CAMARA_NORMAL, ya=True), nombre


def test_incidentes_tienen_escena():
    assert set(V.DE_INCIDENTE.values()) <= set(V.ESCENAS)


def test_pagina_del_gol_se_salta_con_enter():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    _gol(e, lado)
    assert e['sim_flash_goles']
    T.key(pygame.K_RETURN)
    MS.render(screen, e)
    assert not e['sim_flash_goles']


def test_animaciones_apagadas_deja_la_vineta_quieta():
    e = T.estado_carrera()
    T._vivo(e)
    e['animaciones'] = False
    e['sim_speed'] = 10 ** 9
    fotos = []
    for _ in range(3):
        pygame.event.clear()
        MS.render(screen, e)
        V.esperar()
        pygame.time.wait(120)
        fotos.append(pygame.image.tobytes(screen.subsurface(MS.R_VINETA), 'RGB'))
    assert fotos[1] == fotos[2]


def test_pospartido_trae_figura_goles_y_consecuencias():
    e = T.estado_carrera()
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    inicializar_calendario_liga(e['liga'])
    p = T._preparar_vivo(e)
    local, visitante = (next(x for x in e['liga'].equipos if x.id == i) for i in (p.local_id, p.visitante_id))
    P._simular_instantaneo(e, local, visitante)
    d = e['postpartido']
    gl, gv = d['marcador']
    assert (p.goles_local, p.goles_visitante) == (gl, gv)
    assert [len(re.findall(r"\d'", t)) for t in d['goles']] == [gl, gv]
    f = d['figura_fila']
    assert f['jugador'] is not None and f['nota'] == max(x['nota'] for x in d['filas_l'] + d['filas_v'])
    assert PP.consecuencias(e, d)


if __name__ == '__main__':
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for f in pruebas:
        f()
        print("OK", f.__name__)
    print(f"{len(pruebas)}/{len(pruebas)} tests pasaron")
