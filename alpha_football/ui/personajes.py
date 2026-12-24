# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — PERSONAJES DE TINTA
Dibuja la cara y el busto de un jugador con pluma y trama. Los rasgos (peinado, barba, piel, cejas, boca) salen
del id del jugador: la misma persona tiene siempre la misma cara. La camiseta va con el color del club.

- figura(equipo): el jugador más valioso del club, el que se dibuja.
- salto(estado, equipo, equipos): evita que dos figuras de una misma liga lleven el mismo peinado; lo que se
  decide se guarda en datos_carrera['caras_salto'], así una cara no cambia a mitad de carrera.
- busto(jugador, equipo, alto, n): la imagen, ya guardada en memoria (`n` es el salto).

El dibujo nace de las caras de la pantalla de inicio aprobada; las coordenadas son las suyas: (0, 0) es el centro
de la cara, que mide unos 200 de alto.
"""
from __future__ import annotations

import math
import zlib
from typing import Any, Optional

import pygame

from alpha_football import identidad
from alpha_football.ui import manga as M

TINTA, PAPEL, TRAMA = (9, 9, 9), (255, 255, 255), 'trama'
DETALLE = 2                                     # se dibuja al doble y se reduce: bordes suaves
CAMPO = pygame.Rect(-205, -150, 410, 440)       # lo que abarca el busto
LUZ = (-.6, -.8)                                # de dónde viene la luz: el trazo engorda al otro lado
PIELES = [255, 244, 226, 206, 180, 158]
BARBAS = [None, 'cerrada', None, 'dias', 'chivera', 'negra', None, 'bigote']
BOCAS = ['seria', 'dientes', 'sonrisa']


# ════════════════════════════════════════════════════════════ pluma
def _gris(c):
    return (c, c, c) if isinstance(c, int) else c


def _ruido(n: float) -> float:
    v = math.sin(n * 127.1 + 43.7) * 43758.5453
    return v - math.floor(v)


def _suave(p: list, cerrada: bool = True) -> list:
    """Curva que pasa por los puntos; un tercer valor 1 marca esquina."""
    n, r = len(p), []

    def q(i):
        return p[i % n] if cerrada else p[max(0, min(n - 1, i))]
    for i in range(n if cerrada else n - 1):
        a, b, d, e = q(i - 1), q(i), q(i + 1), q(i + 2)
        dx, dy = d[0] - b[0], d[1] - b[1]
        largo = math.hypot(dx, dy) or 1

        def tan(u, v, esquina):
            if esquina:
                return dx * .7, dy * .7
            m = math.hypot(v[0] - u[0], v[1] - u[1]) or 1
            return (v[0] - u[0]) / m * largo, (v[1] - u[1]) / m * largo
        m1, m2 = tan(a, d, len(b) > 2), tan(b, e, len(d) > 2)
        pasos = max(3, math.ceil(largo / 7))
        for k in range(pasos):
            t = k / pasos
            t2, t3 = t * t, t * t * t
            h1, h2, h3, h4 = 2 * t3 - 3 * t2 + 1, t3 - 2 * t2 + t, 3 * t2 - 2 * t3, t3 - t2
            r.append((h1 * b[0] + h2 * m1[0] + h3 * d[0] + h4 * m2[0], h1 * b[1] + h2 * m1[1] + h3 * d[1] + h4 * m2[1]))
    if not cerrada:
        r.append((p[-1][0], p[-1][1]))
    return r


class Pluma:
    """Las herramientas de dibujo sobre una lámina transparente."""

    def __init__(self, campo: pygame.Rect, escala: float):
        self.campo, self.k = campo, escala
        self.s = self._lamina()

    def _lamina(self):
        return pygame.Surface((round(self.campo.w * self.k), round(self.campo.h * self.k)), pygame.SRCALPHA)

    def _px(self, pts) -> list:
        return [((x - self.campo.x) * self.k, (y - self.campo.y) * self.k) for x, y in pts]

    def _rellenar(self, q, color) -> None:
        pts = self._px(q)
        if color == TRAMA:
            m = self._lamina()
            pygame.draw.polygon(m, (255, 255, 255, 255), pts)
            m.blit(M.capa(('puntos', self.s.get_size()), lambda: M._puntos(*self.s.get_size(), 9, 1.7, TINTA)), (0, 0),
                   special_flags=pygame.BLEND_RGBA_MIN)
            self.s.blit(m, (0, 0))
        else:
            pygame.draw.polygon(self.s, _gris(color), pts)

    def forma(self, p, color, w: float = 4, dentro=None) -> None:
        """Mancha con contorno de pluma; lo que dibuje `dentro()` queda recortado a ella."""
        q = _suave(p)
        self._rellenar(q, color)
        if dentro:
            fuera, self.s = self.s, self._lamina()
            dentro()
            m = self._lamina()
            pygame.draw.polygon(m, (255, 255, 255, 255), self._px(q))
            self.s.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            fuera.blit(self.s, (0, 0))
            self.s = fuera
        if w:
            self._contorno(q, w)

    def _contorno(self, q, w) -> None:
        n, pts = len(q), self._px(q)
        area = sum(q[i][0] * q[(i + 1) % n][1] - q[(i + 1) % n][0] * q[i][1] for i in range(n))
        g, previo = (1 if area > 0 else -1), 1.0
        for i in range(n):
            a, b = q[i], q[(i + 1) % n]
            dx, dy = b[0] - a[0], b[1] - a[1]
            largo = math.hypot(dx, dy)
            if largo < .01:
                continue
            sombra = .55 + .8 * max(0, -g * (dy * LUZ[0] - dx * LUZ[1]) / largo)
            previo += (sombra - previo) * .4
            r = w * previo * self.k / 2
            u, v = pts[i], pts[(i + 1) % n]
            nx, ny = -dy / largo * r, dx / largo * r
            pygame.draw.polygon(self.s, TINTA, [(u[0] + nx, u[1] + ny), (v[0] + nx, v[1] + ny), (v[0] - nx, v[1] - ny),
                                                (u[0] - nx, u[1] - ny)])
            pygame.draw.circle(self.s, TINTA, v, r)

    def pincel(self, p, w: float, color=TINTA, tipo: int = 0) -> None:
        """Trazo que se afina: 0 en las dos puntas, 1 sale gordo, -1 llega gordo."""
        q = _suave(p, False)
        n, ida, vuelta = len(q) - 1, [], []
        for i, (x, y) in enumerate(q):
            a, b, u = q[max(0, i - 1)], q[min(n, i + 1)], i / n
            dx, dy = b[0] - a[0], b[1] - a[1]
            largo = math.hypot(dx, dy) or 1
            r = w / 2 * ((1 - u) ** .8 if tipo == 1 else u ** .8 if tipo == -1 else max(0, math.sin(math.pi * u)) ** .75)
            ida.append((x - dy / largo * r, y + dx / largo * r))
            vuelta.append((x + dy / largo * r, y - dx / largo * r))
        pygame.draw.polygon(self.s, _gris(color), self._px(ida + vuelta[::-1]))

    def plumas(self, lista, w: float = 3, color=TINTA) -> None:
        for p in lista:
            self.pincel(p, w, color)

    def achurar(self, a, b, d, n: int, w: float = 2.4, color=TINTA) -> None:
        """Rayado: n trazos en la dirección d, repartidos de a hacia b."""
        for i in range(n):
            u = i / ((n - 1) or 1)
            x, y, k = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, .7 + .5 * _ruido(i + a[0])
            self.pincel([(x, y), (x + d[0] * k * .5 + d[1] * .06, y + d[1] * k * .5 - d[0] * .06),
                         (x + d[0] * k, y + d[1] * k)], w, color, 1)

    def elipse(self, x, y, rx, ry, color) -> None:
        r = pygame.Rect(0, 0, max(1, round(rx * 2 * self.k)), max(1, round(ry * 2 * self.k)))
        r.center = self._px([(x, y)])[0]
        pygame.draw.ellipse(self.s, _gris(color), r)


# ════════════════════════════════════════════════════════════ peinados (doce)
RAPADO = [(-56, 14, 1), (-60, -34), (-44, -80), (0, -94), (44, -84), (62, -54, 1), (34, -58), (-14, -54), (-36, -30), (-44, 4, 1)]


def _melena_lado(c):
    c.forma([(-54, 26, 1), (-64, -16), (-62, -66), (-34, -104), (14, -116), (56, -100), (72, -66), (64, -40, 1), (48, -62),
             (18, -74, 1), (-6, -58), (-30, -46), (-40, -6, 1)], 76)
    c.plumas([[(14, -74), (-20, -90), (-50, -62)], [(28, -78), (0, -104), (-40, -88)], [(40, -74), (44, -92), (24, -108)],
              [(56, -60), (62, -78), (50, -94)]], 4.5, 189)


def _rizos(c):
    c.forma(RAPADO, 42)
    borde = []
    for i in range(17):
        a, r = -.12 + (-math.pi + .07) * i / 16, 1.12 if i % 2 else .92
        borde.append((4 + math.cos(a) * 64 * r, -74 + math.sin(a) * 50 * r))

    def dentro():
        for i in range(22):
            x, y = -50 + _ruido(i + 3) * 112, -118 + _ruido(i + 40) * 60
            c.pincel([(x - 8, y + 4), (x - 3, y - 6), (x + 7, y - 4), (x + 5, y + 5)], 4, 34 if i % 3 else 138)
    c.forma([(-54, -62, 1), (-30, -54), (-14, -62), (4, -50), (22, -62), (40, -50), (62, -60, 1)] + borde, 240, 5.5, dentro)


def _coleta_atras(c):
    c.forma([(-40, -84), (-74, -104), (-104, -92), (-112, -60), (-150, -40), (-172, 8, 1), (-132, -6), (-126, 24, 1),
             (-98, -16), (-78, -46), (-56, -60)], 255, 5.5)
    c.plumas([[(-70, -88), (-104, -66), (-146, -20)], [(-62, -76), (-92, -46), (-122, 4)]], 4.5)
    c.forma([(-52, -96), (-66, -92), (-62, -56), (-48, -58)], TINTA, 3)


def _coleta(c):
    c.forma([(-54, 14, 1), (-60, -30), (-54, -72), (-22, -102), (26, -104), (60, -74), (62, -50, 1), (38, -70), (2, -66),
             (-26, -42), (-40, -4, 1)], 255, 5.5)
    c.plumas([[(48, -72), (10, -90), (-48, -78)], [(26, -70), (-10, -78), (-50, -60)], [(4, -66), (-24, -58), (-52, -38)],
              [(54, -82), (16, -100), (-34, -92)]], 4)


def _al_cero(c):
    c.forma([(-56, 10, 1), (-60, -36), (-46, -80), (-2, -97), (42, -88), (61, -62), (61, -44, 1), (50, -56, 1), (-4, -60),
             (-30, -50, 1), (-38, -22), (-44, 2, 1)], 26, 5,
            lambda: c.achurar((-50, -50), (50, -76), (5, -10), 16, 2.6, 108))


def _peinado_lado(c):
    c.forma([(-54, 20, 1), (-60, -30), (-52, -74), (-20, -98), (8, -116), (56, -112), (76, -84), (66, -56, 1), (44, -72),
             (4, -64), (-26, -56, 1), (-36, -30), (-42, 4, 1)], 143, 5)
    c.plumas([[(64, -78), (30, -100), (-14, -78)], [(50, -74), (14, -88), (-28, -62)], [(-30, -66), (-46, -50), (-52, -14)]],
             4.5, 242)


def _puntas(c):
    c.forma(RAPADO, TRAMA)
    c.forma([(-44, -60, 1), (-54, -84), (-44, -104, 1), (-28, -100), (-20, -118, 1), (-4, -108), (10, -128, 1), (24, -112),
             (42, -130, 1), (50, -108), (72, -114, 1), (68, -86), (64, -56, 1), (44, -68), (10, -70), (-16, -58)], 17, 5)
    c.plumas([[(-28, -66), (-30, -82), (-24, -100)], [(0, -72), (2, -90), (10, -110)], [(28, -72), (32, -92), (42, -112)],
              [(50, -70), (56, -86), (64, -100)]], 4.5, 255)
    c.elipse(-60, 31, 6, 6, 255)          # el arete
    c.elipse(-60, 31, 3, 3, TINTA)


def _flequillo_suelto_atras(c):
    c.forma([(-40, -40), (-78, -30), (-92, 14, 1), (-74, 10), (-82, 50, 1), (-56, 36), (-42, 20)], 45, 5)


def _flequillo_suelto(c):
    c.forma([(-52, 30, 1), (-66, -14), (-64, -66), (-34, -108), (18, -118), (60, -98), (74, -52), (66, -18, 1), (54, -44),
             (44, -22, 1), (28, -48), (14, -20, 1), (-2, -48), (-18, -22, 1), (-32, -34), (-40, 4, 1)], 45, 5)
    c.plumas([[(18, -104), (36, -76), (44, -40)], [(4, -100), (12, -70), (14, -36)], [(-14, -94), (-14, -66), (-20, -38)],
              [(-34, -84), (-46, -52), (-48, -16)]], 4.5, 184)


def _copete(c):
    c.forma(RAPADO, TRAMA)
    c.forma([(-46, -58, 1), (-56, -88), (-30, -116), (16, -128), (62, -116), (80, -84), (64, -54, 1), (36, -70), (0, -66),
             (-24, -52)], 22, 5)
    c.plumas([[(56, -66), (62, -92), (34, -112)], [(34, -72), (28, -98), (-4, -112)], [(6, -68), (-8, -92), (-36, -96)]], 5, 255)


def _vincha_atras(c):
    c.forma([(-36, -70), (-86, -62), (-112, -18), (-104, 34, 1), (-88, 20), (-84, 56, 1), (-60, 34), (-44, 0)], 28, 5)
    c.plumas([[(-60, -50), (-90, -14), (-96, 20)], [(-52, -30), (-74, 4), (-78, 36)]], 4.5, 188)


def _vincha(c):
    c.forma([(-52, 34, 1), (-66, -20), (-56, -78), (-20, -106), (28, -106), (60, -80), (62, -54, 1), (36, -74), (0, -70),
             (-28, -44), (-40, 2, 1)], 28, 5)
    c.plumas([[(50, -76), (6, -96), (-48, -70)], [(22, -74), (-14, -80), (-54, -42)]], 4.5, 188)
    c.pincel([(52, -88), (20, -98), (-16, -96), (-46, -76), (-60, -36)], 8, 255, 1)


def _degradado(c):
    c.forma(RAPADO, TRAMA)

    def dentro():
        for i in range(16):
            x, y = -44 + _ruido(i + 9) * 100, -98 + _ruido(i + 50) * 40
            c.pincel([(x - 5, y + 3), (x, y - 4), (x + 6, y + 2)], 3, 138)
    c.forma([(-48, -54, 1), (-52, -80), (-24, -102), (20, -106), (56, -92), (66, -54, 1), (40, -60), (4, -58), (-24, -50)],
            21, 5, dentro)


def _flequillo_recto(c):
    c.forma([(-54, 24, 1), (-62, -24), (-52, -78), (-14, -106), (36, -104), (66, -76), (66, -34, 1), (52, -46), (40, -34, 1),
             (26, -46), (12, -36, 1), (0, -48), (-14, -38, 1), (-26, -46), (-38, 2, 1)], 90, 5)
    c.plumas([[(40, -92), (52, -68), (50, -50)], [(16, -94), (26, -70), (24, -50)], [(-8, -92), (0, -70), (-2, -52)],
              [(-32, -82), (-40, -54), (-44, -20)]], 4.5, 222)


def _entradas(c):
    c.forma([(-56, 14, 1), (-60, -34), (-46, -80), (-4, -96), (38, -90), (54, -74), (30, -78, 1), (8, -66), (-2, -80, 1),
             (-24, -62), (-34, -28), (-42, 6, 1)], 34, 5, lambda: c.achurar((-50, -40), (30, -86), (5, -10), 14, 2.6, 138))
    c.plumas([[(8, -64), (28, -68), (46, -62)], [(10, -52), (28, -55), (44, -50)]], 3)


PEINADOS = [(_melena_lado, None), (_rizos, None), (_coleta, _coleta_atras), (_al_cero, None), (_peinado_lado, None),
            (_puntas, None), (_flequillo_suelto, _flequillo_suelto_atras), (_copete, None), (_vincha, _vincha_atras),
            (_degradado, None), (_flequillo_recto, None), (_entradas, None)]


def _barba(c, cual: Optional[str]) -> None:
    if not cual:
        return

    def cerrada(color, dentro=None, w=4):
        c.forma([(-50, 30, 1), (-36, 54), (-8, 70), (3, 86, 1), (22, 82), (40, 84, 1), (47, 92), (38, 110), (14, 116),
                 (-14, 105), (-50, 66)], color, w, dentro)

    def bigote(color):
        c.forma([(2, 56, 1), (14, 42), (30, 44, 1), (46, 42), (56, 53, 1), (40, 53), (20, 55)], color, 3)
    if cual == 'dias':
        cerrada(TRAMA, w=0)
    elif cual == 'cerrada':
        cerrada(111, lambda: c.achurar((-44, 48), (30, 100), (6, 16), 14, 3, 42))
        bigote(111)
    elif cual == 'negra':
        cerrada(22)
        bigote(22)
    elif cual == 'bigote':
        bigote(22)
    elif cual == 'chivera':
        bigote(21)
        c.forma([(10, 86, 1), (24, 82), (38, 85, 1), (40, 102), (24, 113), (10, 102)], 21, 3)


# ════════════════════════════════════════════════════════════ cara
def _cara(c, r: dict) -> None:
    piel = PIELES[r['piel']]
    c.forma([(-46, -10), (-62, -20), (-74, -6), (-66, 20), (-48, 28)], piel, 5.5,
            lambda: c.forma([(-50, 0), (-62, -8), (-62, 10), (-50, 18)], TINTA, 0))

    def sombras():
        c.forma([(-70, -60), (-40, -30), (-38, 22), (-20, 62), (12, 90), (42, 98), (10, 130), (-80, 80)], TRAMA, 0)
        c.forma([(-60, 30), (-44, 54), (-12, 88), (16, 101), (0, 120), (-70, 90)], TINTA, 0)
        c.forma([(38, 2), (51, 31), (34, 38), (30, 20)], TRAMA, 0)
        c.achurar((-22, 30), (2, 46), (-10, 17), 5, 3)
        c.achurar((54, 20), (50, 40), (-9, 9), 3, 2.6)
    c.forma([(54, -62), (63, -24), (56, -5), (63, 16), (56, 46), (47, 74), (38, 97), (18, 106), (-6, 97), (-44, 60),
             (-55, 14), (-56, -44), (0, -92)], piel, 7, sombras)
    for p, ix, iy, rx, ry in (([(-15, 5, 1), (0, -10), (17, -8), (25, 5, 1), (11, 13), (-3, 12)], 10, 1, 9, 12),
                              ([(40, 4, 1), (46, -9), (56, -9), (61, 1, 1), (54, 10), (45, 10)], 51, 0, 6.5, 11)):
        def ojo():
            c.elipse(ix, iy, rx, ry, TINTA)
            c.elipse(ix + rx * .35, iy - ry * .4, rx * .36, ry * .3, 255)
        c.forma(p, 255, 0, ojo)
    c.plumas([[(-21, 6), (-8, -11), (10, -13), (24, -5), (28, 6)], [(38, 5), (45, -11), (56, -11), (64, 0)]], 10)
    c.plumas([[(-4, 15), (9, 17), (21, 12)], [(45, 14), (53, 13)], [(31, -22), (34, -10)]], 3.2)
    g = r['cejas'] * 4                    # cejas: finas, normales o tupidas
    c.forma([(-28, -24 - g / 2, 1), (-4, -35 - g), (29, -17 - g / 2, 1), (28, -9, 1), (-2, -24)], TINTA, 0)
    c.forma([(37, -9, 1), (41, -18 - g / 2, 1), (63, -32 - g, 1), (62, -20)], TINTA, 0)
    c.pincel([(33, -4), (42, 14), (52, 31)], 5.5, TINTA, -1)
    c.pincel([(53, 29), (47, 39), (34, 36)], 6)


def _boca(c, cual: str) -> None:
    if cual == 'dientes':
        def dientes():
            c.forma([(-2, 46), (24, 44), (54, 44), (50, 63), (24, 66), (4, 68)], 255, 0)
            for i in range(1, 6):
                c.pincel([(2 + 8 * i, 46), (1.5 + 8 * i, 56), (1 + 8 * i, 68)], 2.4)
        c.forma([(2, 60, 1), (22, 52), (47, 52, 1), (46, 68), (26, 75), (8, 72)], TINTA, 5, dientes)
    elif cual == 'sonrisa':
        c.pincel([(2, 60), (20, 70), (40, 68), (55, 54)], 8)
        c.plumas([[(-4, 54), (1, 60), (0, 67)], [(20, 81), (30, 83), (38, 79)]], 3.4)
    else:
        c.pincel([(8, 66), (24, 62), (36, 63), (50, 60)], 7.5)
        c.plumas([[(20, 78), (30, 80), (38, 77)]], 3.4)


# ════════════════════════════════════════════════════════════ camiseta
# palabra del nombre del club -> (color, segundo color, diseño). El primero que coincida; si no, sale del nombre.
R_, A_, AZ, BL, NE, AM, VE, GR, VI, NA = ((196, 22, 40), (110, 180, 230), (28, 62, 150), (245, 245, 245), (24, 24, 24),
                                          (245, 200, 20), (20, 120, 66), (122, 22, 46), (92, 50, 140), (236, 110, 24))
CLUBES = [
    ('manchester bi', A_, BL, 'lisa'), ('arsenal', R_, BL, 'mangas'), ('pool', R_, BL, 'lisa'), ('manchester de', R_, NE, 'lisa'),
    ('chelsea', AZ, BL, 'lisa'), ('spurs', BL, AZ, 'mangas'), ('newcastle', NE, BL, 'rayas'), ('aston', GR, A_, 'mangas'),
    ('nottingham', R_, BL, 'lisa'), ('brighton', AZ, BL, 'rayas'), ('crystal', AZ, R_, 'rayas'), ('everton', AZ, BL, 'lisa'),
    ('real madriz', BL, VI, 'lisa'), ('farcelona', AZ, GR, 'rayas'), ('patetico', R_, BL, 'rayas'), ('girona', R_, BL, 'rayas'),
    ('suciedad', AZ, BL, 'rayas'), ('bilbao', R_, BL, 'rayas'), ('submarino', AM, AZ, 'lisa'), ('betis', VE, BL, 'rayas'),
    ('sevilla', BL, R_, 'lisa'), ('valencia', BL, NE, 'lisa'), ('celta', A_, BL, 'lisa'), ('rayo', BL, R_, 'banda'),
    ('piamonte', NE, BL, 'rayas'), ('inter de', AZ, NE, 'rayas'), ('milan ab', R_, NE, 'rayas'), ('napoli', A_, BL, 'lisa'),
    ('roma', GR, AM, 'lisa'), ('lazio', A_, BL, 'lisa'), ('atalanta', AZ, NE, 'rayas'), ('fiorentina', VI, BL, 'lisa'),
    ('bologna', R_, AZ, 'rayas'), ('como', AZ, BL, 'lisa'), ('torino', GR, BL, 'lisa'), ('genoa', R_, AZ, 'mitades'),
    ('flamen', R_, NE, 'aros'), ('palme', VE, BL, 'lisa'), ('botaagua', NE, BL, 'rayas'), ('don pablo', BL, R_, 'aros'),
    ('flumando', GR, VE, 'rayas'), ('gremiont', A_, NE, 'rayas'), ('corin', BL, NE, 'lisa'), ('colorado', R_, BL, 'lisa'),
    ('galo', NE, BL, 'rayas'), ('cruzeiro', AZ, BL, 'lisa'), ('vasco', NE, BL, 'banda'), ('boca', AZ, AM, 'franja'),
    ('river', BL, R_, 'banda'), ('corriendo', A_, BL, 'rayas'), ('desindep', R_, BL, 'lisa'), ('lorenz', AZ, R_, 'rayas'),
    ('pincha', R_, BL, 'rayas'), ('vélez', BL, AZ, 'franja'), ('canalla', AZ, AM, 'rayas'), ('lanús', GR, BL, 'lisa'),
    ('narconal', VE, BL, 'lisa'), ('pobres', AZ, BL, 'lisa'), ('aberica', R_, BL, 'lisa'), ('junior', R_, BL, 'rayas'),
    ('deportivo casi', VE, BL, 'lisa'), ('chanda', R_, BL, 'lisa'), ('faldas', BL, NE, 'lisa'), ('penarol', AM, NE, 'rayas'),
    ('nacionall', BL, AZ, 'lisa'), ('barcelona', AM, NE, 'lisa'), ('quito', BL, R_, 'lisa'), ('emelec', AZ, BL, 'lisa'),
    ('aucas', AM, R_, 'lisa'), ('nacional', R_, AZ, 'mangas'), ('leeds', BL, AZ, 'lisa'), ('wolver', NA, NE, 'lisa'),
]
DISENOS = ['lisa', 'rayas', 'banda', 'mangas', 'aros', 'mitades', 'franja']


def _hash(x) -> int:
    return zlib.crc32(str(x).encode('utf8'))


def colores(nombre: str) -> tuple:
    """(color, segundo color, diseño) de la camiseta de un club, siempre los mismos."""
    n = str(nombre or '').lower()
    for palabra, *resto in CLUBES:
        if palabra in n:
            return tuple(resto)
    h, paleta = _hash(n), [R_, A_, AZ, BL, NE, AM, VE, GR, VI, NA]
    uno = paleta[h % len(paleta)]
    dos = next(c for c in (BL if uno != BL else NE, NE)[(h >> 8) % 2:] if c != uno) if uno != NE else BL
    return uno, dos, DISENOS[(h >> 12) % len(DISENOS)]


def tela(equipo: Any) -> tuple:
    """La camiseta real del club (identidad) como la entiende `busto`."""
    f = identidad.de(equipo)
    return f['principal'], f['secundario'], {'liso': 'lisa', 'franjas': 'aros'}.get(f['diseno'], f['diseno'])


def _torso(c, camiseta: tuple, piel: int) -> None:
    uno, dos, diseno = camiseta
    c.forma([(-36, 50), (-34, 104), (-52, 138), (0, 170), (56, 138), (36, 104), (36, 70)], piel, 5.5, lambda: (
        c.forma([(-60, 60), (-10, 104), (42, 104), (40, 124), (0, 134), (-60, 130)], TINTA, 0),
        c.forma([(-60, 60), (-24, 110), (-14, 170), (-70, 170)], TRAMA, 0)))

    def tela():
        if diseno == 'rayas':
            for x in range(-190, 200, 76):
                c.forma([(x, 100, 1), (x + 38, 100, 1), (x + 38 + x * .1, 320, 1), (x + x * .1, 320, 1)], dos, 0)
        elif diseno == 'aros':
            for y in (170, 250):
                c.forma([(-210, y + 20, 1), (0, y + 34), (210, y + 20, 1), (210, y + 58, 1), (0, y + 72), (-210, y + 58, 1)], dos, 0)
        elif diseno == 'banda':
            c.forma([(-120, 110, 1), (-60, 110, 1), (170, 320, 1), (90, 320, 1)], dos, 0)
        elif diseno == 'franja':
            c.forma([(-210, 226, 1), (0, 238), (210, 226, 1), (210, 282, 1), (0, 294), (-210, 282, 1)], dos, 0)
        elif diseno == 'mitades':
            c.forma([(0, 100, 1), (210, 100, 1), (210, 320, 1), (0, 320, 1)], dos, 0)
        elif diseno == 'ajedrez':
            for fila in range(5):
                for col in range(10):
                    if (fila + col) % 2:
                        x, y = -210 + col * 42, 110 + fila * 42
                        c.forma([(x, y, 1), (x + 42, y, 1), (x + 42, y + 42, 1), (x, y + 42, 1)], dos, 0)
        elif diseno == 'mangas':
            c.forma([(-210, 120, 1), (-112, 130, 1), (-140, 320, 1), (-210, 320, 1)], dos, 0)
            c.forma([(210, 120, 1), (112, 130, 1), (140, 320, 1), (210, 320, 1)], dos, 0)
        c.forma([(-210, 150), (-160, 190), (-150, 320), (-210, 320)], TRAMA, 0)
        c.forma([(-60, 138), (-20, 200), (40, 190), (60, 140), (30, 182), (-10, 186)], TRAMA, 0)
    c.forma([(-52, 122, 1), (-112, 142), (-166, 164), (-190, 204), (-200, 320, 1), (200, 320, 1), (190, 204), (166, 164),
             (112, 142), (56, 122, 1), (4, 172)], uno, 7, tela)
    c.forma([(-54, 118, 1), (2, 168), (58, 118, 1), (64, 134, 1), (4, 188), (-62, 134, 1)], dos, 5)
    oscura = sum(uno) < 330
    c.plumas([[(-128, 214), (-120, 254), (-136, 300)], [(-104, 236), (-98, 262), (-104, 290)], [(130, 208), (120, 250), (132, 300)],
              [(150, 226), (146, 252), (152, 280)], [(-70, 160), (-60, 182), (-40, 198)]], 6, 190 if oscura else TINTA)


# ════════════════════════════════════════════════════════════ quién y cómo
def rasgos(jugador: Any, n: int = 0) -> dict:
    """Los rasgos fijos del jugador. `n` corre el peinado (y luego la barba) cuando ya lo lleva otra figura."""
    h = _hash(getattr(jugador, 'id', 0) or getattr(jugador, 'nombre_completo', ''))
    return {'pelo': (h + n) % len(PEINADOS), 'barba': ((h >> 5) + n // len(PEINADOS)) % len(BARBAS),
            'piel': (h >> 9) % len(PIELES), 'cejas': (h >> 14) % 3, 'boca': (h >> 17) % len(BOCAS)}


def figura(equipo: Any) -> Optional[Any]:
    """El jugador que representa al club: el de más media (de campo, si empata con el arquero)."""
    js = list(getattr(equipo, 'jugadores', None) or [])
    return max(js, key=lambda j: (j.overall, j.posicion != 'POR', getattr(j, 'potencial', 0) or 0, -int(j.id or 0)),
               default=None)


def _entero(x) -> int:
    try:
        return max(0, int(x))
    except (TypeError, ValueError):
        return 0


def salto(estado: dict, jugador: Any, equipos: list) -> int:
    """El salto de `jugador` para que no repita el peinado de las otras figuras de su liga; se recuerda."""
    dc = estado.setdefault('datos_carrera', {}) if isinstance(estado.get('datos_carrera', {}), dict) else {}
    guardados = dc.get('caras_salto')
    if not isinstance(guardados, dict):
        guardados = dc['caras_salto'] = {}
    if str(jugador.id) in guardados:
        return _entero(guardados[str(jugador.id)])
    figuras = {j.id: j for j in map(figura, equipos) if j is not None}
    figuras[jugador.id] = jugador
    usados = {rasgos(j, _entero(guardados[str(i)]))['pelo'] for i, j in figuras.items() if str(i) in guardados}
    for i in sorted(figuras, key=str):                 # las que ya tienen cara no se tocan
        if str(i) in guardados:
            continue
        n = next((k for k in range(len(PEINADOS)) if rasgos(figuras[i], k)['pelo'] not in usados), 0)
        guardados[str(i)] = n
        usados.add(rasgos(figuras[i], n)['pelo'])
    return _entero(guardados[str(jugador.id)])


def busto(jugador: Any, club: str, alto: int, n: int = 0, camiseta: Optional[tuple] = None) -> pygame.Surface:
    """La figura de medio cuerpo a `alto` px, con fondo transparente. Se dibuja una vez."""
    r, camiseta = rasgos(jugador, n), camiseta or colores(club)

    def crear():
        k = alto / CAMPO.h
        c = Pluma(CAMPO, k * DETALLE)
        delante, atras = PEINADOS[r['pelo']]
        if atras:
            atras(c)
        _torso(c, camiseta, PIELES[r['piel']])
        _cara(c, r)
        _barba(c, BARBAS[r['barba']])
        _boca(c, BOCAS[r['boca']])
        delante(c)
        return pygame.transform.smoothscale(c.s, (round(CAMPO.w * k), alto))
    return M.capa(('busto', alto, tuple(r.values()), camiseta), crear)
