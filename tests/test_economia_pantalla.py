# -*- coding: utf-8 -*-
"""La pantalla que pregunta la economía: cuándo sale, qué fija cada hoja y que VOLVER no cambia nada."""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import pygame
from test_mercado_v350 import estado_carrera, screen
from alpha_football import directiva as D, economia as ECO
from alpha_football.ui import economia_screen as S

FOTOS = os.environ.get('FOTOS')


def carrera(empezada=False):
    e = estado_carrera(); e['current_screen'] = 'economia_screen'
    dc = e.setdefault('datos_carrera', {}); dc.pop('economia', None)
    D.definir_objetivo(e)
    if empezada:
        e['temporada'] = 2
    return e


def cuadro(e, *eventos):
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    return S.render(screen, e)


def clic(r): return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r.center)


def test_cuando_sale():
    e = carrera(); assert S.toca(e)
    assert not S.toca({**e, 'torneo_libre': {'x': 1}})
    ECO.elegir(e, 'holgada'); assert not S.toca(e)


def test_volver_no_cambia():
    e = carrera(); caja = e['mi_equipo'].balance
    assert cuadro(e, clic(S.R_VOLVER)) == 'league_screen'
    assert not S.toca(e) and 'economia' not in e['datos_carrera'] and e['mi_equipo'].balance == caja


def test_cada_hoja():
    for i, m in enumerate(S.ORDEN):
        for empezada in (False, True):
            e = carrera(empezada); mi = e['mi_equipo'].nombre
            assert cuadro(e, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1 + i, unicode='')) is None
            if FOTOS and not empezada:
                pygame.image.save(screen, os.path.join(FOTOS, f'eco_{m}.png'))
            _hoy, queda = S._previa(e, m)
            assert cuadro(e, clic(S.R_FIRMAR)) == 'league_screen'
            assert e['datos_carrera']['economia'] == m and e['mi_equipo'].nombre == mi and not S.toca(e)
            assert e['mi_equipo'].balance == queda, (m, empezada)
            assert not [k for k in e if k.startswith('_economia_')]


if __name__ == '__main__':
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_')]; fallos = 0
    for f in pruebas:
        try: f(); print('ok', f.__name__)
        except Exception:
            import traceback; traceback.print_exc(); fallos += 1
    print(f"{len(pruebas) - fallos}/{len(pruebas)}"); sys.exit(bool(fallos))
