# -*- coding: utf-8 -*-
"""La portería de frente: palos redondos con su sombra y la red en perspectiva (techo, costados y fondo).
La usan las láminas de las noticias, las viñetas del partido, el gol animado y los penales."""
from __future__ import annotations

import math

import pygame

from alpha_football.ui.manga import PAPEL, TINTA

GRIS, SOMBRA = (196, 196, 196), (112, 112, 112)


def _poli(s, q, color) -> None:
    pygame.draw.polygon(s, color, q)
    pygame.draw.aalines(s, color, True, q)


def _panel(s, esquinas, nx: int, ny: int, mover, color, ancho: int, cae: float = 0) -> None:
    """Una cara de la red entre cuatro esquinas (arriba izq., arriba der., abajo der., abajo izq.). `cae`: cuánto se descuelga."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = esquinas

    def p(u, v):
        x = (ax * (1 - u) + bx * u) * (1 - v) + (dx * (1 - u) + cx * u) * v
        y = (ay * (1 - u) + by * u) * (1 - v) + (dy * (1 - u) + cy * u) * v
        return mover(x, y + cae * 16 * u * (1 - u) * v * (1 - v))
    lineas = [[p(i / nx, j / ny) for j in range(ny + 1)] for i in range(nx + 1)]
    lineas += [[p(i / nx, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    for q in lineas:
        if ancho > 1:
            pygame.draw.lines(s, color, False, q, ancho)
        pygame.draw.aalines(s, color, False, q)


def _palo(s, a, b, g: float, sombra: tuple) -> None:
    """Un tubo de `a` a `b`, de grosor `g`. `sombra`: hacia qué lado cae (x, y)."""
    largo = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
    ux, uy = (b[0] - a[0]) / largo, (b[1] - a[1]) / largo
    nx, ny = -uy, ux
    if nx * sombra[0] + ny * sombra[1] < 0:
        nx, ny = -nx, -ny

    def franja(de, hasta, color, sale=0.0):
        _poli(s, [(a[0] + nx * de - ux * sale, a[1] + ny * de - uy * sale), (b[0] + nx * de + ux * sale, b[1] + ny * de + uy * sale),
                  (b[0] + nx * hasta + ux * sale, b[1] + ny * hasta + uy * sale), (a[0] + nx * hasta - ux * sale, a[1] + ny * hasta - uy * sale)], color)
    r, filo = g / 2, max(1.0, g * .13)
    franja(-r - filo, r + filo, TINTA, filo)
    franja(-r, r, PAPEL)
    franja(r * .15, r, GRIS)
    franja(r * .62, r, SOMBRA)


def pintar(s, x0: float, x1: float, y0: float, y1: float, g: float, golpe: tuple = (0, 0), infla: float = 0, red=(214, 214, 214),
           hondo: float = 1.0, mallas: int = 18, palos: bool = True) -> None:
    """Portería entre los palos x0 y x1, con el travesaño en y0 y el piso en y1 (píxeles). `g`: grosor del palo.
    `golpe` e `infla`: dónde pega el balón y cuánto hunde la red. `hondo`: 1 = la profundidad normal."""
    alto, medio = y1 - y0, (x0 + x1) / 2
    if alto < 4 or x1 - x0 < 4:
        return
    entra, baja, sube = .10 * hondo, alto * .13 * hondo, alto * .11 * hondo
    fx0, fx1 = x0 + (medio - x0) * entra * 2, x1 - (x1 - medio) * entra * 2
    fy0, fy1 = y0 + baja, y1 - sube
    gx, gy, radio = golpe[0], golpe[1], alto * .30

    def mover(x, y):
        if not infla:
            return x, y
        dx, dy = x - gx, y - gy
        k = infla * math.exp(-(dx * dx + dy * dy) / (2 * radio * radio))
        return x + dx * k * .8, y + dy * k * .8 - radio * .16 * k
    fino, filas = max(1, round(g * .13)), max(6, round(mallas * alto / (x1 - x0)))
    oscuro = tuple(round(v * .62) for v in red)
    a, b, c_, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
    A, B, C, D = (fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)
    _panel(s, (a, A, D, d), 4, filas, mover, oscuro, fino)                   # costados
    _panel(s, (B, b, c_, C), 4, filas, mover, oscuro, fino)
    _panel(s, (a, b, B, A), mallas, 3, mover, oscuro, fino, alto * .015)     # techo
    _panel(s, (A, B, C, D), mallas, filas, mover, red, fino)                 # fondo
    for p, q in ((D, C), (d, D), (c_, C)):                                   # la barra del piso
        pygame.draw.line(s, SOMBRA, p, q, max(1, round(g * .3)))
    if not palos:
        return
    for x, lado in ((x0, 1), (x1, 1)):
        pygame.draw.ellipse(s, SOMBRA, (x - g * 1.5, y1 - g * .3, g * 3.6, g * .75))
        _palo(s, (x, y0), (x, y1), g, (lado, 0))
    _palo(s, (x0 - g / 2, y0), (x1 + g / 2, y0), g, (0, 1))
