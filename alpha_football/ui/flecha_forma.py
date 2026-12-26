# -*- coding: utf-8 -*-
"""La flecha de forma de cada jugador, como en los fútbol de antes: apunta a cómo viene (forma.flecha) y cambia de color.
Arriba está en su mejor momento, a la derecha viene normal y abajo está en la mala: así juega y así progresa."""
from __future__ import annotations

import math

import pygame

from alpha_football import forma as FO
from alpha_football.ui import manga as M

GIRO = (90, 45, 0, -45, -90)                                                   # grados desde la derecha, de abajo a arriba
COLOR = ((222, 26, 48), (255, 138, 30), (255, 208, 46), (142, 206, 60), (22, 158, 74))
_FLECHA = ((-.46, -.17), (.04, -.17), (.04, -.46), (.5, 0), (.04, .46), (.04, .17), (-.46, .17))


def imagen(n: int, lado: int) -> pygame.Surface:
    """La flecha del paso `n` (0 a 4), con filo de tinta y borde blanco: se lee sobre papel, sobre tinta y sobre una cara."""
    def crear():
        k = 4
        s = pygame.Surface(((lado + 8) * k,) * 2, pygame.SRCALPHA)
        a, c = math.radians(GIRO[n]), (lado + 8) * k / 2
        pts = [(c + (x * math.cos(a) - y * math.sin(a)) * lado * k, c + (x * math.sin(a) + y * math.cos(a)) * lado * k) for x, y in _FLECHA]
        for grueso, color in ((3.4, M.PAPEL), (1.9, M.TINTA)):
            for i, p in enumerate(pts):
                q = pts[(i + 1) % len(pts)]
                d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
                nx, ny = (q[1] - p[1]) / d * grueso * k, (p[0] - q[0]) / d * grueso * k
                pygame.draw.polygon(s, color, [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)])
                pygame.draw.circle(s, color, p, grueso * k)
        pygame.draw.polygon(s, COLOR[n], pts)
        return pygame.transform.smoothscale(s, (lado + 8,) * 2)
    return M.capa(('flecha forma', n, lado), crear)


def poner(screen, j, centro: tuple, lado: int = 24) -> pygame.Rect:
    n = FO.flecha(j)
    s = imagen(n, lado)
    y = centro[1]
    if n == 4 and not M.LECTURA['quieto']:                                     # en su mejor momento salta un poquito
        y -= round(2 * abs(math.sin(pygame.time.get_ticks() / 260)))
    return screen.blit(s, s.get_rect(center=(round(centro[0]), round(y))))
