# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Escudos de tinta: cada club con su silueta, su reparto de colores y su motivo.

La ficha sale de data/escudos_clubes.py; los colores, de identidad.de (también los editados). Un club que no está
en la tabla (creado o renombrado en el editor) recibe una ficha estable sacada de su nombre.

- insignia(equipo, alto): la imagen (ancho = alto × 104/120), con contorno de tinta y filo de papel. Se cachea.
  Con letras=False va sin iniciales: queda la forma con sus colores y, si se vería vacía, un símbolo (SIN_LETRAS).
- ficha(equipo): (silueta, división, motivo, detalles).
"""
from __future__ import annotations

import hashlib
import math
import unicodedata
from typing import Any

import pygame

from alpha_football import identidad
from alpha_football.data.escudos_clubes import ALIAS, ESCUDOS, SIN_LETRAS
from alpha_football.ui import manga as M

T, P = M.TINTA, M.PAPEL
ANCHO, ALTO = 104, 120              # el cuadro en el que se dibuja todo
CON_MOTIVO = 22                     # por debajo de este alto solo quedan los motivos simples
SIMPLES = ('estrella', 'cruz', 'rayo', 'balon', 'iniciales', 'rombo', 'sol', 'luna')
_MAX_CACHE = 900
LISAS = ('liso', 'mitades', 'cuartos', 'sesgo', 'jefe', 'corte')        # sin nada encima se ven vacías


def _ovalo(cx, cy, rx, ry, n: int = 40, desde: float = 0, hasta: float = 360) -> list:
    return [(cx + rx * math.cos(math.radians(desde + (hasta - desde) * i / n)),
             cy + ry * math.sin(math.radians(desde + (hasta - desde) * i / n))) for i in range(n + 1)]


def _curva(a, control, b, n: int = 10) -> list:
    return [tuple((1 - u) ** 2 * a[i] + 2 * u * (1 - u) * control[i] + u * u * b[i] for i in range(2))
            for u in (k / n for k in range(1, n + 1))]


# silueta -> (contorno, (centro x, centro y, tamaño) del motivo)
SILUETAS = {
    'clasico': ([(6, 8), (30, 11), (52, 4), (74, 11), (98, 8), (98, 60)] + _curva((98, 60), (94, 96), (52, 116))
                + _curva((52, 116), (10, 96), (6, 60)), (52, 57, 66)),
    'frances': ([(8, 7), (96, 7), (96, 92)] + _curva((96, 92), (96, 105), (78, 105)) + [(64, 105), (52, 116), (40, 105), (26, 105)]
                + _curva((26, 105), (8, 105), (8, 92)), (52, 56, 68)),
    'suizo': ([(6, 6)] + _curva((6, 6), (29, 18), (52, 6)) + _curva((52, 6), (75, 18), (98, 6))
              + _curva((98, 6), (90, 30), (97, 46)) + _curva((97, 46), (102, 92), (52, 116))
              + _curva((52, 116), (2, 92), (7, 46)) + _curva((7, 46), (14, 30), (6, 6)), (52, 58, 64)),
    'redondo': (_ovalo(52, 60, 48, 48), (52, 60, 68)),
    'anillo': (_ovalo(52, 60, 49, 49), (52, 60, 52)),
    'ovalo': (_ovalo(52, 60, 41, 56), (52, 60, 60)),
    'rombo': ([(52, 3), (101, 60), (52, 117), (3, 60)], (52, 60, 56)),
    'triangulo': ([(4, 12)] + _curva((4, 12), (52, 0), (100, 12)) + _curva((100, 12), (90, 70), (52, 117))
                  + _curva((52, 117), (14, 70), (4, 12)), (52, 45, 56)),
    'banderin': ([(14, 4), (90, 4), (90, 118), (52, 92), (14, 118)], (52, 48, 64)),
    'cuadrado': ([(8, 30)] + _curva((8, 30), (8, 12), (26, 12)) + [(78, 12)] + _curva((78, 12), (96, 12), (96, 30)) + [(96, 90)]
                 + _curva((96, 90), (96, 108), (78, 108)) + [(26, 108)] + _curva((26, 108), (8, 108), (8, 90)), (52, 60, 70)),
    'apaisado': ([(3, 30)] + _curva((3, 30), (52, 16), (101, 30)) + [(101, 78)] + _curva((101, 78), (90, 100), (52, 104))
                 + _curva((52, 104), (14, 100), (3, 78)), (52, 62, 64)),
    'gota': ([(52, 3)] + _curva((52, 3), (64, 30), (87, 52)) + _ovalo(52, 75, 42, 42, 24, -33, 213)[1:]
             + _curva((17, 52), (40, 30), (52, 3)), (52, 72, 60)),
    'hexagono': ([(52, 3), (98, 30), (98, 90), (52, 117), (6, 90), (6, 30)], (52, 60, 66)),
    'ojival': ([(12, 5), (92, 5), (92, 50)] + _curva((92, 50), (90, 90), (52, 118)) + _curva((52, 118), (14, 90), (12, 50)),
               (52, 52, 60)),
    'moderno': ([(4, 14), (22, 4), (38, 13), (52, 7), (66, 13), (82, 4), (100, 14), (92, 30), (99, 52)]
                + _curva((99, 52), (98, 96), (52, 115)) + _curva((52, 115), (6, 96), (5, 52)) + [(12, 30)], (52, 60, 62)),
    'octogono': ([(32, 6), (72, 6), (99, 36), (99, 84), (72, 114), (32, 114), (5, 84), (5, 36)], (52, 60, 68)),
}
DIVISIONES = ('liso', 'bastones', 'franja', 'banda', 'mitades', 'cuartos', 'cruz', 'aros', 'ajedrez', 'jefe',
              'sesgo', 'uve', 'corte')


def _division(tela: pygame.Surface, div: str, c: tuple, caja: pygame.Rect) -> None:
    """Pinta el segundo color sobre el campo; `caja` es lo que ocupa el escudo (lo que sobra se recorta)."""
    x, y, w, h = caja

    def poli(*pts):
        pygame.draw.polygon(tela, c, [(x + u * w, y + v * h) for u, v in pts])

    def rect(u, v, a, b):
        poli((u, v), (u + a, v), (u + a, v + b), (u, v + b))

    if div == 'bastones':
        for u in (.17, .43, .69):
            rect(u, 0, .14, 1)
    elif div == 'franja':
        rect(0, .34, 1, .3)
    elif div == 'banda':
        poli((0, .02), (.3, .0), (1, .72), (1, 1), (.72, 1), (0, .28))
    elif div == 'mitades':
        rect(.5, 0, .5, 1)
    elif div == 'cuartos':
        rect(.5, 0, .5, .5)
        rect(0, .5, .5, .5)
    elif div == 'cruz':
        rect(.39, 0, .22, 1)
        rect(0, .34, 1, .2)
    elif div == 'aros':
        for v in (.14, .43, .72):
            rect(0, v, 1, .15)
    elif div == 'ajedrez':
        for i in range(5):
            for j in range(6):
                if (i + j) % 2:
                    rect(i / 5, j / 6, .2, 1 / 6)
    elif div == 'jefe':
        rect(0, 0, 1, .31)
    elif div == 'sesgo':
        poli((1, 0), (1, 1), (0, 1))
    elif div == 'uve':
        poli((0, .08), (.5, .55), (1, .08), (1, .38), (.5, .88), (0, .38))
    elif div == 'corte':
        rect(0, .5, 1, .5)


# ════════════════════════════════════════════════════════════ motivos (cuadro de 100 × 100, tinta y papel)
class _Pluma:
    def __init__(self, s: pygame.Surface, k: float):
        self.s, self.k = s, k

    def p(self, pts, c=T):
        pygame.draw.polygon(self.s, c, [(x * self.k, y * self.k) for x, y in pts])

    def e(self, x, y, rx, ry=None, c=T):
        self.p(_ovalo(x, y, rx, rx if ry is None else ry, 28), c)

    def r(self, x, y, w, h, c=T):
        self.p([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c)

    def l(self, pts, w, c=T):
        for a, b in zip(pts, pts[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            g = math.hypot(dx, dy) or 1
            nx, ny = -dy / g * w / 2, dx / g * w / 2
            self.p([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], c)
        for x, y in pts:
            self.e(x, y, w / 2, c=c)

    def estrella(self, x, y, r, c=T):
        self.p([(x + math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else .42),
                 y - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else .42)) for i in range(10)], c)


def _balon(d):
    d.e(50, 50, 44)
    d.e(50, 50, 36, c=P)
    d.p([(50, 33), (66, 45), (60, 64), (40, 64), (34, 45)])
    for a, b in (((50, 33), (50, 12)), ((66, 45), (86, 38)), ((60, 64), (72, 82)), ((40, 64), (28, 82)), ((34, 45), (14, 38))):
        d.l([a, b], 5)


def _leon(d):                     # rampante, de perfil
    d.p([(30, 24), (40, 8), (58, 6), (70, 16), (84, 18), (82, 30), (68, 30), (66, 40), (86, 42), (84, 52), (62, 52),
         (64, 66), (80, 78), (84, 94), (70, 94), (66, 82), (48, 74), (44, 94), (28, 94), (34, 72), (30, 54), (22, 40)])
    d.l([(32, 70), (14, 66), (10, 46), (20, 30), (10, 16)], 7)
    d.e(10, 14, 7)
    d.e(64, 17, 3.5, c=P)
    d.l([(44, 14), (44, 30), (54, 40)], 4, P)


def _aguila(d):
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((6, 36), (46, 8), (48, 22), (40, 24), (46, 34), (36, 36), (40, 46), (28, 46),
                                            (30, 58), (8, 56))])
    d.p([(42, 30), (58, 30), (60, 68), (70, 92), (50, 82), (30, 92), (40, 68)])
    d.e(50, 22, 12)
    d.p([(58, 17), (73, 23), (64, 26), (66, 33), (56, 28)])
    d.e(53, 19, 3, c=P)


def _gallo(d):
    d.e(50, 82, 16)
    d.e(50, 82, 7, c=P)
    d.p([(34, 40), (50, 46), (58, 30), (66, 18), (76, 22), (86, 28), (74, 32), (76, 46), (68, 62), (52, 68), (36, 60)])
    d.p([(62, 18), (60, 4), (68, 10), (72, 2), (76, 10), (84, 8), (78, 22)])
    d.p([(36, 56), (8, 58), (22, 46), (4, 36), (24, 32), (12, 14), (34, 24), (44, 46)])
    d.l([(48, 66), (46, 76)], 5)
    d.l([(58, 66), (62, 76)], 5)
    d.e(72, 26, 3, c=P)


def _toro(d):                     # cabeza de frente
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((14, 30), (34, 28), (42, 8), (50, 26), (44, 44), (20, 46))])
    d.p([(30, 30), (70, 30), (72, 54), (60, 82), (40, 82), (28, 54)])
    d.e(50, 80, 17, 13)
    d.e(43, 80, 4, c=P)
    d.e(57, 80, 4, c=P)
    d.p([(34, 46), (46, 52), (36, 56)], P)
    d.p([(66, 46), (54, 52), (64, 56)], P)


def _lobo(d):
    d.p([(12, 8), (36, 26), (50, 22), (64, 26), (88, 8), (84, 44), (94, 58), (74, 62), (50, 94), (26, 62), (6, 58),
         (16, 44)])
    d.p([(28, 44), (44, 50), (32, 54)], P)
    d.p([(72, 44), (56, 50), (68, 54)], P)
    d.p([(40, 68), (60, 68), (50, 80)], P)
    d.e(50, 72, 7, 5)


def _zorro(d):
    d.p([(10, 10), (36, 28), (64, 28), (90, 10), (88, 50), (50, 92), (12, 50)])
    d.p([(14, 52), (40, 62), (50, 90)], P)
    d.p([(86, 52), (60, 62), (50, 90)], P)
    d.e(50, 86, 7)
    d.p([(26, 46), (42, 52), (30, 57)], P)
    d.p([(74, 46), (58, 52), (70, 57)], P)


def _oso(d):
    d.e(22, 24, 15)
    d.e(78, 24, 15)
    d.e(50, 52, 38, 36)
    d.e(50, 68, 18, 15, P)
    d.e(50, 61, 9, 6)
    d.l([(50, 64), (50, 76)], 4)
    d.e(34, 44, 5, c=P)
    d.e(66, 44, 5, c=P)


def _tigre(d):
    d.e(24, 22, 14)
    d.e(76, 22, 14)
    d.e(24, 22, 6, c=P)
    d.e(76, 22, 6, c=P)
    d.e(50, 54, 40, 38)
    d.p([(46, 16), (54, 16), (50, 38)], P)
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((12, 20), (20, 22), (13, 36))], P)
        d.p([(50 + s * x, y) for x, y in ((42, 46), (22, 52), (41, 55))], P)
        d.p([(50 + s * x, y) for x, y in ((40, 66), (22, 66), (34, 74))], P)
        d.p([(50 + s * x, y) for x, y in ((8, 45), (22, 40), (19, 51))], P)
    d.e(50, 74, 17, 13, P)
    d.p([(41, 66), (59, 66), (50, 75)])
    d.l([(50, 73), (50, 80), (42, 83)], 3)
    d.l([(50, 80), (58, 83)], 3)

def _barco(d):
    d.p([(8, 62), (92, 62), (78, 82), (22, 82)])
    d.r(47, 8, 6, 56)
    d.p([(44, 14), (44, 56), (10, 56)])
    d.p([(56, 14), (56, 56), (90, 56)])
    d.p([(53, 4), (74, 10), (53, 16)])
    d.l([(10, 92), (26, 86), (42, 92), (58, 86), (74, 92), (90, 86)], 6)


def _canon(d):
    d.p([(8, 34), (20, 28), (90, 36), (90, 52), (20, 56), (8, 50)])
    d.e(16, 42, 14)
    d.r(84, 31, 9, 26)
    d.p([(30, 50), (60, 50), (52, 76), (6, 82), (6, 70), (36, 66)])
    d.e(52, 68, 22)
    d.e(52, 68, 14, c=P)
    for a in range(0, 180, 45):
        u, v = math.cos(math.radians(a)) * 15, math.sin(math.radians(a)) * 15
        d.l([(52 - u, 68 - v), (52 + u, 68 + v)], 4)
    d.e(52, 68, 6)


def _torre(d):
    d.p([(30, 34), (70, 34), (74, 92), (26, 92)])
    d.p([(22, 40), (22, 12), (34, 12), (34, 22), (43, 22), (43, 12), (57, 12), (57, 22), (66, 22), (66, 12), (78, 12),
         (78, 40)])
    d.r(43, 68, 14, 24, P)
    d.e(50, 68, 7, c=P)
    d.r(45, 44, 10, 14, P)
    d.r(16, 90, 68, 7)


def _castillo(d):
    for x, alto in ((8, 34), (39, 16), (70, 34)):
        d.r(x, alto, 22, 88 - alto)
        for i in range(3):
            d.r(x + i * 8.5, alto - 9, 5, 10)
    d.r(26, 52, 48, 36)
    d.r(42, 68, 16, 20, P)
    d.e(50, 68, 8, c=P)
    d.r(6, 86, 88, 8)
    for x in (19, 81):
        d.r(x - 4, 48, 8, 14, P)


def _cruz(d):                     # de Malta: se ensancha en las puntas
    d.p([(34, 6), (66, 6), (56, 44), (94, 34), (94, 66), (56, 56), (66, 94), (34, 94), (44, 56), (6, 66), (6, 34), (44, 44)])


def _estrella(d):
    d.estrella(50, 54, 50)


def _corona(d):
    d.p([(10, 78), (6, 26), (30, 48), (50, 14), (70, 48), (94, 26), (90, 78)])
    for x, y in ((8, 24), (50, 13), (92, 24)):
        d.e(x, y, 8)
    d.r(10, 82, 80, 12)
    for x in (30, 50, 70):
        d.e(x, 66, 5, c=P)


def _ancla(d):
    d.e(50, 16, 13)
    d.e(50, 16, 6, c=P)
    d.r(45, 26, 10, 64)
    d.r(26, 36, 48, 9)
    d.l(_ovalo(50, 52, 36, 38, 14, 20, 160), 10)
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((24, 66), (46, 48), (46, 72))])


def _llama(d):
    d.p([(50, 4), (66, 30), (64, 44), (78, 28), (86, 58), (76, 84), (52, 96), (26, 86), (14, 60), (24, 36), (32, 50),
         (36, 26)])
    d.p([(52, 46), (66, 68), (62, 84), (50, 90), (38, 82), (36, 66), (46, 70)], P)


def _arbol(d):
    d.p([(42, 58), (58, 58), (60, 86), (74, 94), (26, 94), (40, 86)])
    for x, y, r in ((50, 26, 24), (28, 44, 20), (72, 44, 20), (50, 50, 20)):
        d.e(x, y, r)
    d.l([(50, 62), (50, 36)], 4, P)
    d.l([(50, 52), (36, 42)], 4, P)
    d.l([(50, 46), (64, 36)], 4, P)


def _abeja(d):
    for s in (1, -1):
        d.e(50 + s * 27, 34, 23, 15)
        d.e(50 + s * 27, 34, 15, 8, P)
    d.e(50, 62, 22, 30)
    for y in (52, 68):
        d.r(30, y, 40, 7, P)
    d.e(50, 26, 13)
    d.l([(44, 18), (34, 4)], 4)
    d.l([(56, 18), (66, 4)], 4)
    d.p([(44, 88), (56, 88), (50, 99)])


def _caballo(d):                  # cabeza y cuello de perfil
    d.p([(30, 96), (34, 62), (22, 66), (8, 58), (12, 46), (40, 20), (46, 4), (56, 18), (64, 6), (68, 22), (84, 40),
         (90, 68), (82, 96)])
    d.e(40, 34, 4, c=P)
    d.e(14, 55, 3, c=P)
    for y in (32, 48, 64):
        d.l([(66, y), (78, y + 14)], 5, P)


def _demonio(d):                  # cara con cuernos curvos, sonrisa y chivera
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((12, 30), (30, 24), (36, 2), (48, 22), (42, 38), (24, 40))])
        d.p([(50 + s * x, y) for x, y in ((26, 46), (46, 38), (30, 60))])
    d.e(50, 54, 29, 31)
    d.p([(38, 80), (62, 80), (50, 100)])
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((5, 49), (22, 39), (18, 52))], P)
    d.p([(30, 61), (40, 67), (50, 68), (60, 67), (70, 61), (62, 77), (50, 80), (38, 77)], P)

def _sirena(d):
    d.e(50, 18, 13)
    d.p([(38, 14), (28, 44), (40, 40), (44, 24)])
    d.p([(40, 30), (60, 30), (58, 54), (68, 72), (56, 86), (40, 80), (50, 72), (42, 54)])
    d.p([(44, 80), (22, 74), (30, 90), (20, 98), (50, 90)])
    d.l([(42, 36), (22, 48), (16, 30)], 6)
    d.l([(58, 36), (78, 48), (84, 30)], 6)


def _palmera(d):
    d.p([(44, 40), (54, 40), (60, 92), (46, 92)])
    for pts in (((50, 34), (28, 16), (6, 34), (30, 30)), ((50, 34), (40, 4), (20, 8), (38, 20)),
                ((50, 34), (72, 16), (94, 34), (70, 30)), ((50, 34), (60, 4), (80, 8), (62, 20)),
                ((50, 34), (28, 40), (18, 58), (38, 46)), ((50, 34), (72, 40), (82, 58), (62, 46))):
        d.p(pts)
    d.r(24, 90, 54, 7)


def _sol(d):
    for i in range(12):
        a = i * math.pi / 6
        d.p([(50 + math.cos(a) * 48, 50 + math.sin(a) * 48), (50 + math.cos(a + .28) * 26, 50 + math.sin(a + .28) * 26),
             (50 + math.cos(a - .28) * 26, 50 + math.sin(a - .28) * 26)])
    d.e(50, 50, 28)
    d.e(50, 50, 18, c=P)


def _rayo(d):
    d.p([(58, 2), (20, 56), (44, 56), (32, 98), (84, 38), (56, 38), (78, 2)])


def _engranaje(d):
    for i in range(8):
        a = i * math.pi / 4
        d.l([(50, 50), (50 + math.cos(a) * 42, 50 + math.sin(a) * 42)], 15)
    d.e(50, 50, 32)
    d.e(50, 50, 14, c=P)


def _puente(d):
    d.r(4, 34, 92, 14)
    d.r(8, 46, 84, 36)
    for x in (30, 70):
        d.e(x, 66, 15, c=P)
        d.r(x - 15, 66, 30, 17, P)
    for x in (8, 29, 50, 71, 88):
        d.r(x, 22, 5, 14)
    d.r(6, 20, 89, 6)
    d.l([(6, 92), (26, 88), (46, 92), (66, 88), (94, 92)], 5)


def _montana(d):
    d.p([(2, 84), (34, 26), (48, 48), (66, 14), (98, 84)])
    d.p([(34, 26), (44, 44), (37, 40), (32, 48), (26, 40)], P)
    d.p([(66, 14), (78, 40), (70, 34), (64, 44), (56, 33)], P)


def _volcan(d):
    d.p([(2, 94), (34, 48), (44, 56), (52, 46), (66, 50), (98, 94)])
    d.p([(38, 56), (44, 56), (52, 50), (62, 54), (58, 70), (52, 62), (48, 78), (42, 66)], P)
    d.p([(44, 38), (30, 8), (44, 22), (50, 2), (58, 22), (74, 6), (58, 38)])

def _cabra(d):
    for s in (1, -1):
        d.l([(50 + s * 10, 28), (50 + s * 26, 10), (50 + s * 42, 18), (50 + s * 38, 36)], 9)
        d.p([(50 + s * x, y) for x, y in ((18, 36), (44, 46), (20, 50))])
    d.p([(30, 28), (70, 28), (62, 68), (50, 78), (38, 68)])
    d.p([(43, 76), (57, 76), (50, 98)])
    d.e(40, 44, 4, c=P)
    d.e(60, 44, 4, c=P)


def _delfin(d):
    d.p([(10, 70), (16, 46), (34, 26), (56, 20), (58, 6), (70, 24), (82, 36), (96, 44), (78, 48), (84, 68), (96, 82),
         (76, 78), (64, 90), (66, 70), (60, 52), (44, 46), (30, 54), (24, 72)])
    d.e(68, 36, 3, c=P)


def _buho(d):
    d.p([(16, 8), (36, 22), (64, 22), (84, 8), (84, 66), (68, 88), (32, 88), (16, 66)])
    for x in (34, 66):
        d.e(x, 42, 15, c=P)
        d.e(x, 42, 7)
    d.p([(44, 54), (56, 54), (50, 68)], P)
    d.r(32, 86, 10, 10)
    d.r(58, 86, 10, 10)


def _ave(d):                      # posada y de perfil: canario, gaviota, garza
    d.p([(8, 70), (30, 52), (44, 32), (50, 16), (66, 10), (78, 18), (94, 22), (78, 28), (76, 46), (66, 64), (48, 70),
         (30, 70)])
    d.p([(40, 42), (64, 46), (40, 60), (20, 66)], P)
    d.p([(44, 46), (58, 48), (26, 62)])
    d.e(66, 19, 3, c=P)
    d.l([(48, 68), (46, 90), (36, 94)], 5)
    d.l([(62, 64), (64, 90), (54, 94)], 5)


def _murcielago(d):
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((4, 26), (20, 34), (48, 20), (46, 62), (36, 52), (28, 66), (18, 56), (6, 76))])
    d.p([(40, 30), (38, 8), (46, 22), (54, 22), (62, 8), (60, 30), (58, 62), (50, 84), (42, 62)])
    d.e(46, 32, 2.5, c=P)
    d.e(54, 32, 2.5, c=P)


def _lirio(d):
    d.p([(50, 2), (64, 24), (58, 48), (54, 62), (46, 62), (42, 48), (36, 24)])
    for s in (1, -1):
        d.p([(50 + s * x, y) for x, y in ((8, 58), (18, 32), (36, 24), (46, 36), (44, 54), (34, 56), (32, 44), (22, 46),
                                            (20, 64))])
    d.r(28, 62, 44, 10)
    d.p([(44, 72), (56, 72), (66, 94), (54, 88), (50, 98), (46, 88), (34, 94)])


def _rosa(d):
    for i in range(5):
        a = -math.pi / 2 + i * math.tau / 5
        d.e(50 + math.cos(a) * 27, 52 + math.sin(a) * 27, 21)
    d.e(50, 52, 22)
    d.e(50, 52, 17, c=P)
    d.e(50, 52, 9)


def _eiffel(d):
    d.p([(46, 4), (54, 4), (58, 40), (68, 70), (88, 96), (68, 96), (60, 76), (40, 76), (32, 96), (12, 96), (32, 70),
         (42, 40)])
    d.r(34, 38, 32, 7)
    d.r(24, 64, 52, 8)
    d.p([(50, 44), (57, 62), (43, 62)], P)


def _calavera(d):
    for a, b in (((10, 56), (90, 94)), ((90, 56), (10, 94))):
        d.l([a, b], 9)
        for x, y in (a, b):
            d.e(x, y, 8)
    d.e(50, 34, 32, 30)
    d.r(36, 52, 28, 22)
    d.e(38, 36, 9, c=P)
    d.e(62, 36, 9, c=P)
    d.p([(50, 44), (55, 54), (45, 54)], P)
    for x in (43, 50, 57):
        d.r(x - 1.5, 62, 3, 12, P)


def _dragon(d):                   # de perfil, con el ala abierta
    d.p([(36, 56), (8, 8), (34, 20), (48, 6), (54, 24), (72, 14), (60, 56)])
    d.l([(34, 52), (18, 20)], 3, P)
    d.l([(46, 50), (46, 16)], 3, P)
    d.p([(30, 56), (58, 50), (68, 30), (80, 24), (98, 34), (84, 40), (96, 48), (80, 50), (74, 70), (58, 84), (34, 80),
         (16, 90), (4, 76), (20, 78), (30, 70)])
    d.p([(4, 76), (2, 62), (14, 72)])
    d.e(80, 33, 3, c=P)
    d.l([(44, 80), (42, 96), (52, 96)], 6)
    d.l([(60, 80), (64, 96), (74, 96)], 6)

def _espadas(d):
    for s in (1, -1):
        d.l([(50 - s * 30, 80), (50 + s * 36, 12)], 9)
        d.p([(50 + s * x, y) for x, y in ((44, 4), (40, 20), (28, 8))])
        d.l([(50 - s * 40, 60), (50 - s * 12, 88)], 8)
        d.e(50 - s * 36, 90, 7)


def _bandera(d):
    d.r(14, 6, 7, 90)
    d.p([(21, 10), (40, 6), (58, 16), (90, 10), (90, 56), (60, 62), (42, 52), (21, 58)])
    d.p([(21, 28), (40, 24), (58, 34), (90, 28), (90, 40), (58, 46), (40, 36), (21, 40)], P)
    d.e(17, 7, 7)


def _globo(d):                    # aerostático
    d.e(50, 34, 32, 32)
    d.p([(22, 48), (78, 48), (58, 72), (42, 72)])
    d.p([(50, 4), (62, 34), (54, 68), (46, 68), (38, 34)], P)
    d.l([(42, 70), (42, 82)], 4)
    d.l([(58, 70), (58, 82)], 4)
    d.r(37, 80, 26, 16)


def _conejo(d):
    d.e(36, 24, 11, 24)
    d.e(64, 24, 11, 24)
    d.e(36, 24, 4, 15, P)
    d.e(64, 24, 4, 15, P)
    d.e(50, 64, 30, 28)
    d.e(38, 58, 5, c=P)
    d.e(62, 58, 5, c=P)
    d.p([(44, 70), (56, 70), (50, 78)], P)
    d.r(45, 80, 10, 9, P)


def _tren(d):
    d.r(14, 40, 48, 32)
    d.r(58, 18, 28, 54)
    d.r(64, 26, 16, 16, P)
    d.r(22, 20, 14, 22)
    d.r(18, 14, 22, 8)
    d.p([(14, 58), (4, 80), (16, 80)])
    for x, r in ((28, 14), (68, 16)):
        d.e(x, 78, r)
        d.e(x, 78, r * .4, c=P)


def _casco(d):                    # de guerrero, de perfil
    d.p([(20, 92), (22, 52), (34, 28), (56, 20), (76, 30), (84, 52), (64, 52), (62, 68), (76, 70), (70, 92), (52, 92),
         (48, 66), (40, 66), (40, 92)])
    d.p([(24, 34), (16, 18), (34, 4), (62, 2), (90, 18), (94, 46), (82, 30), (60, 14), (38, 16)])
    d.r(52, 44, 26, 7, P)


def _cafe(d):
    d.e(50, 50, 34, 46)
    d.l([(58, 8), (44, 28), (44, 50), (56, 72), (44, 92)], 7, P)


def _hoja(d):                     # de arce o de ortiga
    d.p([(50, 2), (60, 22), (72, 14), (70, 40), (92, 32), (86, 46), (96, 54), (70, 68), (74, 78), (54, 74), (55, 96),
         (45, 96), (46, 74), (26, 78), (30, 68), (4, 54), (14, 46), (8, 32), (30, 40), (28, 14), (40, 22)])


def _trebol(d):
    for x, y in ((50, 25), (26, 52), (74, 52)):
        d.e(x, y, 22)
    d.e(50, 50, 14)
    d.l([(50, 54), (52, 76), (66, 94)], 8)


def _martillos(d):
    for s in (1, -1):
        d.l([(50 - s * 34, 90), (50 + s * 24, 24)], 9)
        d.l([(50 + s * 6, 8), (50 + s * 26, 14), (50 + s * 40, 36)], 14)


def _luna(d):
    d.e(46, 50, 44)
    d.e(62, 44, 35, c=P)
    d.estrella(66, 46, 20)


def _cruzsur(d):
    for x, y, r in ((50, 16, 17), (50, 84, 17), (18, 46, 15), (82, 42, 15), (64, 62, 9)):
        d.estrella(x, y, r)


def _flecha(d):                   # penacho y flecha del cacique
    d.l([(16, 90), (78, 24)], 9)
    d.p([(94, 6), (86, 42), (58, 14)])
    for x, y in ((16, 90), (30, 75)):
        d.p([(x, y), (x - 14, y - 4), (x, y - 16), (x + 8, y - 8)])
        d.p([(x, y), (x + 4, y + 10), (x + 16, y), (x + 8, y - 8)])


def _cornamenta(d):
    for s in (1, -1):
        d.l([(50 + s * 4, 88), (50 + s * 24, 62), (50 + s * 42, 46), (50 + s * 40, 8)], 9)
        d.l([(50 + s * 24, 62), (50 + s * 18, 28)], 8)
        d.l([(50 + s * 41, 40), (50 + s * 26, 20)], 7)
    d.e(50, 86, 11)


def _tiburon(d):
    d.p([(2, 56), (20, 44), (40, 40), (60, 10), (64, 40), (80, 46), (96, 26), (90, 52), (98, 78), (80, 62), (58, 70),
         (48, 90), (40, 70), (22, 68)])
    d.p([(8, 58), (34, 58), (30, 66), (24, 60), (20, 66), (16, 60), (12, 63)], P)
    d.e(26, 50, 3.5, c=P)


def _rombo(d):
    d.p([(50, 4), (96, 50), (50, 96), (4, 50)])
    d.p([(50, 24), (76, 50), (50, 76), (24, 50)], P)
    d.p([(50, 38), (62, 50), (50, 62), (38, 50)])


def _copa(d):
    d.p([(24, 8), (76, 8), (70, 44), (58, 58), (42, 58), (30, 44)])
    for s in (1, -1):
        d.l([(50 + s * 26, 16), (50 + s * 42, 18), (50 + s * 38, 36), (50 + s * 20, 44)], 7)
    d.r(44, 54, 12, 26)
    d.r(28, 78, 44, 16)


MOTIVOS = {n[1:]: f for n, f in list(globals().items())
           if n in {'_' + x for x in (
               'balon leon aguila gallo toro lobo zorro oso tigre barco canon torre castillo cruz estrella corona ancla llama '
               'arbol abeja caballo demonio sirena palmera sol rayo engranaje puente montana volcan cabra delfin buho ave '
               'murcielago lirio rosa eiffel calavera dragon espadas bandera globo conejo tren casco cafe hoja trebol '
               'martillos luna cruzsur flecha cornamenta tiburon rombo copa').split()}}


# ════════════════════════════════════════════════════════════ ficha
def _plano(nombre: str) -> str:
    t = unicodedata.normalize('NFKD', str(nombre or '')).encode('ascii', 'ignore').decode()
    return ''.join(c for c in t.lower() if c.isalnum())


def _nombre(equipo: Any) -> str:
    if isinstance(equipo, str):
        return equipo
    if isinstance(equipo, dict):
        return str(equipo.get('nombre') or '')
    return str(getattr(equipo, 'nombre', '') or '')


def _de_fabrica(equipo: Any) -> str:
    """El dibujo va con el nombre de fábrica: renombrar en el editor no cambia el escudo."""
    original = equipo.get('nombre_original') if isinstance(equipo, dict) else getattr(equipo, 'nombre_original', '')
    return str(original or '') or _nombre(equipo)


def iniciales(nombre: str) -> str:
    """La inicial de las dos palabras con peso del nombre («Real Vardrid» → RV)."""
    limpio = unicodedata.normalize('NFKD', str(nombre or '?')).encode('ascii', 'ignore').decode()
    p = [w for w in limpio.replace('-', ' ').split() if w.lower() not in ('de', 'del', 'la', 'el', 'los', 'fc', 'cf', 'cd', 'ac', 'club')]
    return ''.join(w[0] for w in p[:2]).upper() or '?'


_POR_PLANO = {_plano(n): f for n, f in ESCUDOS.items()}
_POR_PLANO.update({_plano(a): ESCUDOS[n] for a, n in ALIAS.items()})
_SIMBOLO = {_plano(n): s for n, s in SIN_LETRAS.items()}
_SIMBOLO.update({_plano(a): SIN_LETRAS[n] for a, n in ALIAS.items() if n in SIN_LETRAS})


def _propio(equipo: Any):
    """El escudo que armaste al crear tu club (identidad['escudo']), o None."""
    if isinstance(equipo, str):
        datos = identidad._PROPIAS.get(equipo)
    else:
        datos = identidad._dato(equipo, 'identidad')
    esc = datos.get('escudo') if isinstance(datos, dict) else None
    if (isinstance(esc, (list, tuple)) and len(esc) == 4 and esc[0] in SILUETAS and esc[1] in DIVISIONES
            and (esc[2] in MOTIVOS or esc[2] in ('iniciales', 'ninguno'))):
        return esc[0], esc[1], esc[2], str(esc[3])
    return None


def ficha(equipo: Any) -> tuple:
    """(silueta, división, motivo, detalles) del club; la de un club nuevo sale de su nombre."""
    propio = _propio(equipo)
    if propio:
        return propio
    nombre = _plano(_de_fabrica(equipo))
    if nombre in _POR_PLANO:
        silueta, division, motivo, *detalles = _POR_PLANO[nombre]
        return silueta, division, motivo, detalles[0] if detalles else ''
    h = hashlib.md5(nombre.encode()).digest()
    motivos = list(MOTIVOS)        # letras solo en los clubes cuyo escudo real las lleva (data/escudos_clubes.py)
    return (list(SILUETAS)[h[0] % len(SILUETAS)], DIVISIONES[h[1] % len(DIVISIONES)],
            motivos[h[2] % len(motivos)], ('', 'borde', 'corona', 'estrellas1')[h[4] % 4])


def ficha_sin_letras(equipo: Any) -> tuple:
    """La ficha con las iniciales cambiadas por el símbolo del club, o por nada si ya se reconoce sin él."""
    silueta, division, motivo, detalles = ficha(equipo)
    if motivo == 'iniciales':
        nombre = _plano(_de_fabrica(equipo))
        motivo = _SIMBOLO.get(nombre, 'ninguno')
        if nombre not in _POR_PLANO and division in LISAS:
            motivo = list(MOTIVOS)[hashlib.md5(nombre.encode()).digest()[5] % len(MOTIVOS)]
    return silueta, division, motivo, detalles


# ════════════════════════════════════════════════════════════ dibujo
def _borde(s: pygame.Surface, pts: list, color: tuple, grosor: float) -> None:
    """La forma llena, engordada `grosor` px por fuera."""
    pygame.draw.polygon(s, color, pts)
    g = max(1, round(grosor * 2))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        pygame.draw.line(s, color, a, b, g)
        pygame.draw.circle(s, color, a, g / 2)


def _recortar(tela: pygame.Surface, pts: list) -> None:
    m = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(m, (255, 255, 255, 255), pts)
    tela.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)


def _con_halo(s: pygame.Surface, dibujo: pygame.Surface, centro: tuple, halo: float) -> None:
    """El motivo en tinta con un filo de papel alrededor: se lee sobre cualquier color."""
    r = dibujo.get_rect(center=(round(centro[0]), round(centro[1])))
    sombra = pygame.mask.from_surface(dibujo).to_surface(setcolor=(*P, 255), unsetcolor=(0, 0, 0, 0))
    for i in range(12):
        s.blit(sombra, r.move(round(math.cos(i * math.pi / 6) * halo), round(math.sin(i * math.pi / 6) * halo)))
    s.blit(dibujo, r)


def _dibujar(esc: tuple, uno: tuple, dos: tuple, letras: str, alto: int) -> pygame.Surface:
    silueta, division, motivo, detalles = esc
    detalles = detalles.split()
    ss = 4 if alto < 60 else 3
    k = alto * ss / ALTO
    s = pygame.Surface((round(ANCHO * k), round(ALTO * k)), pygame.SRCALPHA)
    tinta = max(1.0, alto * .032) * ss
    papel = max(1.0, alto * .018) * ss
    campo, otro = (dos, uno) if 'inv' in detalles else (uno, dos)
    estrellas = next((int(d[9:]) for d in detalles if d.startswith('estrellas')), 0)
    arriba = estrellas or 'corona' in detalles or 'aureola' in detalles
    enc, baja = (.82, 22) if arriba else (1.0, 0)

    def punto(x, y):
        return ((ANCHO / 2 + (x - ANCHO / 2) * enc) * k, (baja + y * enc - (1.5 if arriba else 0)) * k)

    contorno, (mx, my, lado) = SILUETAS[silueta]
    pts = [punto(*p) for p in contorno]
    _borde(s, pts, P, tinta + papel)
    _borde(s, pts, T, tinta)

    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    caja = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 1, int(max(ys) - min(ys)) + 1)
    tela = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    if silueta == 'anillo':                     # corona circular del segundo color y el campo dentro
        tela.fill(otro)
        _recortar(tela, pts)
        centro = punto(mx, my)
        radio = 33 * enc * k
        if alto >= 44:
            claro = max((P, T), key=lambda c: identidad.contraste(c, otro))
            for i in range(20):
                a = i * math.tau / 20
                pygame.draw.circle(tela, claro, (centro[0] + math.cos(a) * 41 * enc * k, centro[1] + math.sin(a) * 41 * enc * k),
                                   2.4 * enc * k)
        dentro = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        dentro.fill(campo)
        _division(dentro, division, otro, pygame.Rect(centro[0] - radio, centro[1] - radio, radio * 2, radio * 2))
        _recortar(dentro, _ovalo(*centro, radio, radio))
        tela.blit(dentro, (0, 0))
        pygame.draw.circle(tela, T, centro, radio + tinta * .4, max(1, round(tinta * .7)))
    else:
        tela.fill(campo)
        _division(tela, division, otro, caja)
        if 'borde' in detalles:
            g = 9 * enc * k
            lineas = [(a, b) for a, b in zip(pts, pts[1:] + pts[:1])]
            for a, b in lineas:
                pygame.draw.line(tela, otro, a, b, round(g * 2))
                pygame.draw.circle(tela, otro, a, g)
        _recortar(tela, pts)
    s.blit(tela, (0, 0))

    cx, cy = punto(mx, my)
    if division == 'jefe' and silueta != 'anillo':
        cy, lado = cy + 8 * k, lado * .92
    if motivo != 'ninguno' and (alto >= CON_MOTIVO or motivo in SIMPLES):
        tam = lado * enc * k * (1.0 if alto >= CON_MOTIVO else .92)
        halo = max(1.0 * ss, 3.6 * k)
        if motivo == 'iniciales':
            t = letras if alto >= 34 else letras[:1]
            f = M.fuente(max(10, round(tam * (1.02 if len(t) > 1 else 1.3))), 'titulo')
            img = f.render(t, True, T)
            img = img.subsurface(img.get_bounding_rect())
            if img.get_width() > tam * 1.04:
                img = pygame.transform.smoothscale(img, (round(tam * 1.04), img.get_height()))
        else:
            img = pygame.Surface((round(tam), round(tam)), pygame.SRCALPHA)
            MOTIVOS[motivo](_Pluma(img, tam / 100))
        if 'disco' in detalles and alto >= CON_MOTIVO:
            pygame.draw.circle(s, T, (cx, cy), tam * .66)
            pygame.draw.circle(s, P, (cx, cy), tam * .66 - tinta * .6)
            img = pygame.transform.smoothscale(img, (round(img.get_width() * .86), round(img.get_height() * .86)))
        _con_halo(s, img, (cx, cy), halo)

    cima = min(ys)
    if 'aureola' in detalles:
        r = pygame.Rect(0, 0, round(56 * k), round(16 * k))
        r.center = (round(ANCHO / 2 * k), round(cima - 8 * k))
        pygame.draw.ellipse(s, T, r.inflate(2 * papel, 2 * papel), round(6 * k + 2 * papel))
        pygame.draw.ellipse(s, P, r, round(4 * k))
    elif 'corona' in detalles:
        base = cima - 1 * k
        cor = [(ANCHO / 2 * k + x * k, base + y * k) for x, y in
               ((-24, 0), (-30, -19), (-13, -10), (0, -23), (13, -10), (30, -19), (24, 0))]
        _borde(s, cor, P, tinta * .7 + papel)
        _borde(s, cor, T, tinta * .7)
        dentro = [(x + (ANCHO / 2 * k - x) * .14, y + (base - 9 * k - y) * .14) for x, y in cor]
        pygame.draw.polygon(s, dos if identidad.contraste(dos, T) > 2 else uno if identidad.contraste(uno, T) > 2 else P, dentro)
    elif estrellas:
        n = min(estrellas, 5)
        paso = min(27, 92 / n)
        r = min(13.0, paso * .56)
        for i in range(n):
            x = ANCHO / 2 + (i - (n - 1) / 2) * paso
            y = cima / k - r - 1 + abs(i - (n - 1) / 2) * 2.5
            est = [((x + math.sin(j * math.pi / 5) * r * (1 if j % 2 == 0 else .46)) * k,
                    (y - math.cos(j * math.pi / 5) * r * (1 if j % 2 == 0 else .46)) * k) for j in range(10)]
            _borde(s, est, P, tinta * .45 + papel * .7)
            _borde(s, est, T, tinta * .45)
            if alto >= CON_MOTIVO:
                pygame.draw.polygon(s, P, [(x * k + (a - x * k) * .55, y * k + (b - y * k) * .55) for a, b in est])
    return pygame.transform.smoothscale(s, (max(1, round(ANCHO * alto / ALTO)), alto))


_CACHE: dict = {}


def insignia(equipo: Any, alto: int, uno=None, dos=None, letras: bool = True) -> pygame.Surface:
    """El escudo del club a `alto` px. `uno` y `dos` fuerzan los colores (las láminas ya los traen); `letras`=False lo
    deja sin iniciales."""
    alto = max(8, int(alto))
    if uno is None or dos is None:
        f = identidad.de(equipo)
        uno, dos = f['principal'], f['secundario']
    uno, dos = tuple(uno), tuple(dos)
    esc, siglas = (ficha(equipo), iniciales(_nombre(equipo))) if letras else (ficha_sin_letras(equipo), '')
    clave = (esc, uno, dos, siglas, alto)
    s = _CACHE.get(clave)
    if s is None:
        if len(_CACHE) >= _MAX_CACHE:
            _CACHE.clear()
        s = _CACHE[clave] = _dibujar(esc, uno, dos, siglas, alto)
    return s
