# -*- coding: utf-8 -*-
"""Una copa propia por liga, copa nacional y torneo internacional, y que esa sea la que sale en las animaciones y las noticias."""
import os
import sys
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / 'tests')]

import pygame

pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football import momentos as MO, noticias as N
from alpha_football.paises import TIPOS_LIGA, nombre_copa, nombre_liga
from alpha_football.ui import copas as C, momento_screen as MS, momentos_campeon as MC

_tira = lambda s: pygame.image.tobytes(s, 'RGBA')


def test_cada_una_es_distinta():
    assert set(TIPOS_LIGA) == set(C.LIGAS) == set(C.NACIONALES)
    codigos = [f'{k}:{t}' for k in ('liga', 'nac', 'liga2') for t in TIPOS_LIGA] + list(C.INTERNACIONALES)
    assert len({_tira(C.imagen(c, 160)) for c in codigos}) == len(codigos)
    for c in codigos:                                       # el alto anunciado es el del dibujo: con eso se encuadra la cámara
        t = C.Y.Tinta((C.W * 2, C.H * 2), (2, 0, 0, 2, C.W, (C.H - 12) * 2))
        C.de_quien(c)(t, (200, 30, 44), (250, 250, 250))
        r = t.s.get_bounding_rect()
        assert abs(r.height / 2 - C.alto_de(c)) < 26, (c, r.height / 2, C.alto_de(c))
        assert r.x > 0 and r.right < C.W * 2 and r.y > 0, (c, r)


def test_la_que_se_levanta():
    import test_plantilla_pestanas as TP
    e = TP.nueva()
    tipo = e['liga'].tipo
    assert MO.titulo(e, 'liga')
    m = MO.lista(e)[-1]
    assert m['pais'] == tipo
    esc = MS.Escena(e, m)
    assert MC._codigo(esc) == f'liga:{tipo}'
    m['pais'] = 'alemania'
    assert MC._codigo(esc) == 'liga:alemania'
    del m['pais']                                           # partidas de antes: la de la liga que se juega
    assert MC._codigo(esc) == f'liga:{tipo}'
    m['codigo'] = 'champions'
    assert MC._codigo(esc) == 'champions'


def test_la_de_las_noticias():
    import test_plantilla_pestanas as TP
    e = TP.nueva()
    mi, tipo = e['mi_equipo'], e['liga'].tipo

    def cual(titulo):
        return N.publicar(e, 'campeon', titulo, "x", equipos=[mi])['lamina_datos'].get('copa')
    for t in ('alemania', 'francia', 'betplay'):
        assert cual(f"¡{mi.nombre} gana la {nombre_copa('nac_' + t)}!") == f'nac:{t}'
        assert cual(f"{mi.nombre}, campeón de {nombre_liga(t, 1)}") == f'liga:{t}'
    assert cual(f"¡{mi.nombre} campeón!") == f'liga:{tipo}'


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f()
            print('OK', nombre)
