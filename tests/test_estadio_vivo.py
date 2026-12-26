"""Estadios en 3D: todas las formas y niveles dibujan, nombres extremos, tiempo, caché y nada fuera del rect."""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame

pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football.ui import estadio_piezas as P
from alpha_football.ui import estadio_vivo as E

CLUBES = list(P.CLUBES) + ['Once Caldas']
NOMBRES = (('', 'A'), ('Alianz Seguros', 'Arenosa'), ('', 'W' * 40), ('Marca', 'Ñ Á ' * 10), ('', ''))
ROSA = (255, 0, 255)


def formas_y_niveles():
    s = pygame.Surface((640, 360))
    for club in CLUBES:
        assert E.forma(club) == ('general' if club == 'Once Caldas' else 'propia')
        assert len(E.niveles(club)) == 5 and E.titulo(club)
        for n in range(1, 6):
            for chico in (False, True):
                E.dibujar(s, s.get_rect(), club, n, ('Marca', 'Estadio'), E.yaw_de(club), 1.0, chico=chico)
    for n in range(1, 6):
        for partes in NOMBRES:
            for club in ('FC Farcelona', 'Boca Grande', 'Once Caldas'):
                E.dibujar(s, s.get_rect(), club, n, partes, .3, 0)
    for yaw in (0, 1.57, 3.14, 4.7, -2):
        for club in CLUBES:
            E.dibujar(s, s.get_rect(), club, 5, ('Marca', 'Estadio'), yaw, 2.0)
    for sube in (0, .2, .6, .99):
        E.dibujar(s, s.get_rect(), 'FC Farcelona', 4, ('', 'Camp Noob'), .3, 1.0, sube=sube)


def cada_club_el_suyo():
    """Los 36 de la última tanda: club que existe, forma que no usa nadie más, título y niveles propios."""
    from alpha_football.data.estadios_nombres import NOMBRES
    from alpha_football.ui import estadio_piezas_mas as X
    assert len(X.CLUBES) == 36 and len(set(X.CLUBES.values())) == 36 and len(P.CLUBES) == 89
    viejas = {k for c, k in P.CLUBES.items() if c not in X.CLUBES}
    for club, k in X.CLUBES.items():
        assert club in NOMBRES and k not in viejas, club
        assert k in P.FIG and k in P.ARMA and P.TITULOS[k] and len(set(P.NIVELES[k])) == 5, k
        assert '—' not in P.TITULOS[k] + ''.join(P.NIVELES[k]), k


def dentro_del_rect():
    s = pygame.Surface((900, 500))
    for rect in (pygame.Rect(100, 80, 500, 300), pygame.Rect(600, 300, 500, 300)):
        s.fill(ROSA)
        E.dibujar(s, rect, 'Borussia Dormund', 5, ('Marca', 'W' * 40), .32, 1.0)
        for x in range(0, 900, 3):
            for y in range(0, 500, 3):
                assert rect.collidepoint(x, y) or s.get_at((x, y))[:3] == ROSA, (x, y)


def cache():
    for i in range(E.LIMITE + 10):
        a = E.lamina('Once Caldas', 1 + i % 5, ('', f'Estadio {i}'), (200, 140))
    assert len(E._LAMINAS) <= E.LIMITE and len(E._GEO) <= E.LIMITE
    assert E.lamina('Once Caldas', 1 + (E.LIMITE + 9) % 5, ('', f'Estadio {E.LIMITE + 9}'), (200, 140)) is a


def tiempo():
    s = pygame.Surface((1280, 560))
    peor = 0.0
    for club in CLUBES:
        partes = ('Marca', 'Estadio ' + club.split()[0])
        E.dibujar(s, s.get_rect(), club, 5, partes, .3, 0)
        tandas = []
        for _ in range(3):                      # la mejor de tres: otros procesos no cuentan como dibujo
            a = time.perf_counter()
            for i in range(10):
                E.dibujar(s, s.get_rect(), club, 5, partes, .3 + i * .02, i * .03)
            tandas.append((time.perf_counter() - a) / 10 * 1000)
        ms = min(tandas)
        peor = max(peor, ms)
    print(f'peor club girando a 1280x560: {peor:.1f} ms')
    assert peor <= 25, peor


if __name__ == '__main__':
    for prueba in (formas_y_niveles, cada_club_el_suyo, dentro_del_rect, cache, tiempo):
        prueba()
        print('ok', prueba.__name__)
