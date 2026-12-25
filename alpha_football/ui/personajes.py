# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — PERSONAJES DE TINTA
Dibuja la cara y el busto de un jugador con pluma y trama. Los rasgos (piel, peinado, color, barba, cejas, cara, nariz,
ojos, mirada, labios, mandíbula, orejas, extras) los decide aspecto.py: la misma persona tiene siempre la misma cara. La camiseta va con el color del club.

- figura(equipo): el jugador más valioso del club, el que se dibuja.
- cabeza(c, rasgos), pelo_atras(c, rasgos) y nuca(c, rasgos): las piezas, para cualquier pluma (muneco, figuras_tinta).
- salto(estado, jugador, equipos): evita que dos figuras genéricas de una liga lleven el mismo peinado; lo que se
  decide se guarda en datos_carrera['caras_salto'], así una cara no cambia a mitad de carrera.
- busto(jugador, equipo, alto, n): la imagen, ya guardada en memoria (`n` es el salto).

El dibujo nace de las caras de la pantalla de inicio aprobada; las coordenadas son las suyas: (0, 0) es el centro
de la cara, que mide unos 200 de alto.
"""
from __future__ import annotations

import math
import threading
import zlib
from contextlib import contextmanager
from typing import Any, Optional

import pygame

from alpha_football import aspecto, identidad
from alpha_football.aspecto import _entero, llave, salto_guardado  # noqa: F401  (las pantallas lo piden aquí)
from alpha_football.ui import manga as M

TINTA, PAPEL, TRAMA = (9, 9, 9), (255, 255, 255), 'trama'
DETALLE = 2                                     # se dibuja al doble y se reduce: bordes suaves
CAMPO = pygame.Rect(-205, -150, 410, 440)       # lo que abarca el busto
LUZ = (-.6, -.8)                                # de dónde viene la luz: el trazo engorda al otro lado
PIELES = [255, 243, 228, 208, 184, 158, 132, 108]          # de muy clara a muy oscura; la tinta se lee en todas
COLORES = {'negro': (22, 130), 'castano': (66, 168), 'castano_claro': (112, 214), 'rubio': (218, 118), 'pelirrojo': (158, 40),
           'platino': (255, 150), 'cano': (186, 250)}         # color del pelo: (mancha, mechones)


# ════════════════════════════════════════════════════════════ pluma
_tinta = threading.local()


@contextmanager
def con_paleta(paleta: Optional[dict]):
    """Lo que se pinte dentro (en este hilo) cambia cada gris por el color de `paleta`: así salen a color los grandes momentos."""
    antes, _tinta.paleta = getattr(_tinta, 'paleta', None), paleta
    try:
        yield
    finally:
        _tinta.paleta = antes


def _gris(c):
    if not isinstance(c, int):
        return c
    paleta = getattr(_tinta, 'paleta', None)
    return paleta.get(c, (c, c, c)) if paleta else (c, c, c)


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


# ════════════════════════════════════════════════════════════ molde de la cabeza
class _Molde:
    """Pluma que estira la cabeza según la forma de la cara. Todo pasa por aquí (cráneo, pelo, barba, extras), así que
    nada se despega cuando la cara es fina, ancha o alargada."""
    FORMAS = {'normal': (1, 1, 1, 1), 'fina': (.96, .85, 1.02, 1.02), 'ancha': (1.06, 1.24, .99, .97),
              'alargada': (.95, .92, 1.05, 1.11),         # ancho del cráneo, ancho de la quijada, alto arriba, alto abajo
              # las del editor del técnico
              'redonda': (1.06, 1.17, .96, .9), 'corazon': (1.09, .86, 1, 1.02), 'triangular': (.93, 1.2, .99, 1.03),
              'rectangular': (1.02, 1.15, 1.04, 1.1), 'corta': (1.02, 1.05, .97, .86)}

    def __init__(self, c, cara: str = 'normal', ajuste: Any = None):
        self.c = c
        self.craneo, self.quijada, self.arriba, self.abajo = self.FORMAS.get(cara, self.FORMAS['normal'])
        if ajuste:                          # el retoque fino del editor: ancho, quijada y largo, de -3 a 3
            ancho, quijada, largo = ajuste
            self.craneo *= 1 + ancho * .025
            self.quijada *= 1 + ancho * .025 + quijada * .05
            self.abajo *= 1 + largo * .04

    def _p(self, p):
        r = []
        for x, y, *e in p:
            u = max(0, min(1, (y + 25) / 105))
            r.append((4 + (x - 4) * (self.craneo + (self.quijada - self.craneo) * u),
                      y * (self.arriba if y < 0 else self.abajo), *e))
        return r

    def forma(self, p, color, w=4, dentro=None):
        self.c.forma(self._p(p), color, w, dentro)

    def pincel(self, p, w, color=TINTA, tipo=0):
        self.c.pincel(self._p(p), w, color, tipo)

    def plumas(self, lista, w=3, color=TINTA):
        for p in lista:
            self.pincel(p, w, color)

    def achurar(self, a, b, d, n, w=2.4, color=TINTA):
        (a, b) = self._p([a, b])
        self.c.achurar(a, b, d, n, w, color)

    def elipse(self, x, y, rx, ry, color):
        x, y = self._p([(x, y)])[0]
        self.c.elipse(x, y, rx, ry, color)


# ════════════════════════════════════════════════════════════ color del pelo
class Tinte:
    """El pelo en tinta: `base` (la mancha), `luz` (los mechones) y `ralo` (pelo cortísimo sobre esa piel)."""

    def __init__(self, r: dict):
        self.color = r['color']
        self.base, self.luz = COLORES.get(self.color, COLORES['negro'])
        self.piel = PIELES[r['piel']]
        tono = min(self.base, 70) if self.piel > 150 or self.base < 100 else self.base
        self.ralo = round(self.piel * .5 + tono * .5)
        self.claro = self.base > 130


def _mancha(c, t: Tinte, p, w=5, dentro=None) -> None:
    """Una masa de pelo; el pelirrojo lleva trama y el cano, hebras oscuras."""
    def todo():
        if t.color == 'pelirrojo':
            c.forma([(-220, -190), (220, -190), (220, 260), (-220, 260)], TRAMA, 0)
        if t.color == 'cano':
            for i in range(26):
                x = -84 + i * 7
                y = -120 + 34 * _ruido(i)
                c.pincel([(x, y), (x - 5, y + 30), (x - 9, y + 58)], 3, 70 if i % 2 else 250)
        if dentro:
            dentro()
    c.forma(p, t.base, w, todo if dentro or t.color in ('pelirrojo', 'cano') else None)


# ════════════════════════════════════════════════════════════ peinados (veintidós)
# Cráneo: de (-56, -44) atrás a (54, -62) adelante, con la coronilla en (0, -92). La oreja va en (-62, 0).
CASCO = [(-56, 12, 1), (-61, -34), (-46, -80), (0, -98), (44, -88), (61, -56, 1), (36, -60), (-12, -56), (-34, -32), (-44, 4, 1)]


def _ralo(c, t, cuanto=None, rayas=True):
    """Pelo al ras: se ve el cráneo debajo."""
    def dentro():
        c.achurar((-54, -40), (52, -82), (4, -9), 20, 2.2, 20 if t.ralo > 60 else 150)
        c.achurar((-56, -14), (30, -66), (4, -9), 18, 2.2, 20 if t.ralo > 60 else 150)
    c.forma(CASCO, t.ralo if cuanto is None else cuanto, 4.5, dentro if rayas else None)


def _lados(c, t):
    """Los lados rapados que bajan a la patilla: se difuminan hacia la oreja."""
    c.forma([(-56, 12, 1), (-61, -34), (-50, -78), (-22, -90, 1), (-6, -58, 1), (-22, -50), (-34, -32), (-44, 4, 1)],
            round(t.ralo * .55 + t.piel * .45), 4.5, lambda: (
        c.forma([(-70, -110), (0, -110), (0, -50), (-24, -44), (-64, -34)], t.ralo, 0),
        c.achurar((-56, -20), (-28, -56), (3, -9), 8, 2.2, 20 if t.ralo > 60 else 150)))


def _calvo(c, t):
    c.pincel([(-34, -66), (-14, -82), (12, -84)], 6, 255 if t.piel < 250 else 215)
    c.pincel([(22, -80), (28, -78), (32, -75)], 5, 255 if t.piel < 250 else 215)


def _rapado(c, t):
    _ralo(c, t)


def _degradado(c, t):
    _lados(c, t)

    def dentro():
        for i in range(20):
            x, y = -46 + _ruido(i + 9) * 104, -104 + _ruido(i + 50) * 44
            c.pincel([(x - 5, y + 3), (x, y - 4), (x + 6, y + 2)], 3, t.luz)
    _mancha(c, t, [(-46, -56, 1), (-50, -82), (-24, -104), (20, -108), (54, -94), (63, -56, 1), (38, -60), (4, -58), (-24, -52)], 5, dentro)


def _corto(c, t):
    _mancha(c, t, [(-54, 16, 1), (-62, -32), (-52, -80), (-14, -106), (32, -106), (62, -80), (62, -52, 1), (46, -64), (30, -58),
                   (12, -65), (-6, -57), (-24, -56), (-34, -30), (-43, 4, 1)])
    c.plumas([[(44, -68), (36, -88), (14, -98)], [(20, -68), (8, -84), (-14, -92)], [(-8, -64), (-22, -74), (-40, -72)],
              [(-32, -50), (-44, -48), (-54, -36)], [(-42, -26), (-48, -16), (-50, 0)]], 4, t.luz)


def _ondulado(c, t):
    _mancha(c, t, [(-54, 20, 1), (-68, -12), (-60, -34), (-70, -58), (-52, -78), (-50, -102), (-22, -104), (-4, -122), (22, -110),
                   (46, -118), (60, -96), (78, -84), (66, -56, 1), (52, -68), (38, -56), (22, -68), (4, -56), (-12, -62), (-28, -46),
                   (-32, -26), (-43, 4, 1)])
    c.plumas([[(52, -74), (34, -84), (42, -104)], [(28, -72), (10, -84), (20, -104)], [(2, -66), (-14, -82), (-2, -106)],
              [(-20, -60), (-38, -72), (-28, -96)], [(-34, -44), (-54, -52), (-48, -76)], [(-42, -12), (-56, -20), (-50, -38)]], 4.5, t.luz)


def _lado(c, t):
    _lados(c, t)
    _mancha(c, t, [(-44, -50, 1), (-56, -74), (-34, -100), (6, -116), (50, -112), (76, -88), (68, -56, 1), (48, -72), (16, -70), (-16, -58)])
    c.plumas([[(64, -76), (34, -100), (-12, -92)], [(48, -78), (14, -92), (-28, -78)], [(20, -76), (-8, -80), (-38, -62)]], 4.5, t.luz)
    c.pincel([(-46, -56), (-30, -60), (-14, -62)], 4, t.piel)      # la raya


def _puntas(c, t):
    _lados(c, t)
    _mancha(c, t, [(-44, -54, 1), (-58, -80), (-46, -100, 1), (-30, -98), (-22, -120, 1), (-4, -108), (10, -130, 1), (24, -112),
                   (44, -130, 1), (50, -106), (74, -110, 1), (68, -84), (63, -56, 1), (44, -66), (10, -66), (-16, -56)])
    c.plumas([[(-28, -64), (-30, -82), (-24, -102)], [(0, -70), (2, -90), (10, -112)], [(28, -70), (32, -92), (42, -114)],
              [(50, -70), (56, -86), (64, -100)]], 4.5, t.luz)


def _copete(c, t):
    _lados(c, t)
    _mancha(c, t, [(-46, -54, 1), (-56, -86), (-30, -114), (16, -132), (64, -126), (84, -96), (64, -56, 1), (38, -68), (0, -64), (-24, -52)])
    c.plumas([[(58, -66), (66, -96), (34, -118)], [(36, -72), (30, -100), (-4, -112)], [(8, -68), (-6, -92), (-34, -96)],
              [(-18, -60), (-32, -74), (-46, -78)]], 5, t.luz)


def _flequillo(c, t):
    _mancha(c, t, [(-54, 26, 1), (-66, -16), (-64, -66), (-36, -106), (16, -116), (58, -98), (72, -58), (64, -26, 1), (54, -46),
                   (43, -28, 1), (30, -48), (14, -26, 1), (0, -48), (-16, -26, 1), (-30, -36), (-41, 6, 1)])
    c.plumas([[(18, -102), (38, -78), (46, -44)], [(4, -98), (14, -72), (16, -42)], [(-14, -92), (-12, -68), (-16, -42)],
              [(-34, -84), (-46, -52), (-48, -12)]], 4.5, t.luz)


def _flequillo_recto(c, t):
    _mancha(c, t, [(-54, 28, 1), (-68, -14), (-64, -70), (-32, -106), (20, -112), (58, -96), (70, -62), (66, -34, 1), (30, -31),
                   (-24, -34, 1), (-30, -16), (-40, 14, 1)])
    c.plumas([[(34, -96), (46, -72), (50, -38)], [(12, -98), (24, -72), (26, -38)], [(-8, -94), (0, -72), (2, -38)],
              [(-28, -86), (-22, -64), (-20, -40)], [(-46, -70), (-52, -40), (-50, -2)]], 4.5, t.luz)


def _entradas(c, t):
    _mancha(c, t, [(-56, 14, 1), (-61, -34), (-48, -80), (-6, -97), (32, -92), (47, -80), (36, -70, 1), (14, -72), (-8, -84, 1),
                   (-26, -62), (-34, -30), (-43, 6, 1)], 4.5,
            lambda: c.achurar((-52, -36), (36, -84), (5, -10), 15, 2.6, t.luz))
    c.plumas([[(8, -58), (28, -62), (46, -56)]], 3)


def _rulos(c, t, semilla, n, x0, x1, y0, y1, g=1.0):
    for i in range(n):
        x, y = x0 + _ruido(i + semilla) * (x1 - x0), y0 + _ruido(i + semilla + 37) * (y1 - y0)
        c.pincel([(x - 8 * g, y + 4 * g), (x - 3 * g, y - 6 * g), (x + 7 * g, y - 4 * g), (x + 5 * g, y + 5 * g)], 3.6, t.luz)


def _nube(cx, cy, rx, ry, a0, a1, n, bulto=.1):
    """Borde de bolitas, de a0 a a1 (grados, 0 = derecha, 90 = arriba)."""
    r = []
    for i in range(n * 2 + 1):
        a, k = math.radians(a0 + (a1 - a0) * i / (n * 2)), 1 + bulto if i % 2 else 1 - bulto * .6
        r.append((cx + math.cos(a) * rx * k, cy - math.sin(a) * ry * k))
    return r


def _rizos_cortos(c, t):
    _lados(c, t)
    _mancha(c, t, [(-46, -54, 1), (-26, -52), (-10, -60), (8, -54), (24, -62), (42, -55), (62, -58, 1)] + _nube(6, -72, 60, 42, 8, 176, 9, .08),
            5, lambda: _rulos(c, t, 3, 26, -48, 62, -112, -58, .8))


def _rizos(c, t):
    _mancha(c, t, [(-42, 12, 1), (-32, -20), (-34, -40), (-14, -48), (0, -58), (18, -48), (36, -58), (50, -48), (66, -52, 1)]
            + _nube(0, -58, 72, 66, 4, 226, 13, .09),
            5, lambda: _rulos(c, t, 11, 46, -76, 72, -126, 0))


def _afro(c, t):
    _mancha(c, t, [(-42, 8, 1), (-34, -28), (-22, -50), (8, -60), (40, -60), (62, -54, 1)] + _nube(-2, -68, 90, 68, 10, 230, 21, .035),
            6, lambda: _rulos(c, t, 5, 70, -96, 90, -150, 0, .62))


def _trenzas_atras(c, t):
    for x, dx in ((-52, -26), (-40, -10), (-28, 4)):
        _trenza(c, t, [(x, -20), (x + dx * .7, 40), (x + dx, 96)], 8)


def _trenza(c, t, p, r, w=4):
    """Una trenza o rasta que cuelga: tubo afinado con nudos."""
    q = _suave(p, False)
    ida, vuelta = [], []
    for i, (x, y) in enumerate(q):
        a, b = q[max(0, i - 1)], q[min(len(q) - 1, i + 1)]
        g = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        nx, ny, k = -(b[1] - a[1]) / g, (b[0] - a[0]) / g, r * (1 - .35 * i / len(q))
        ida.append((x + nx * k, y + ny * k))
        vuelta.append((x - nx * k, y - ny * k))
    paso = max(1, len(ida) // 6)
    _mancha(c, t, ida[::paso] + [ida[-1]] + [vuelta[-1]] + vuelta[::-paso], w)
    for i in range(paso, len(ida) - 1, paso):
        c.pincel([ida[i], ((ida[i][0] + vuelta[i][0]) / 2, (ida[i][1] + vuelta[i][1]) / 2 + 4), vuelta[i]], 3, t.luz)


def _trenzas(c, t):
    def dentro():
        for a, b, d in (((60, -62), (26, -92), (-38, -92)), ((42, -62), (6, -82), (-50, -72)), ((22, -61), (-12, -72), (-58, -50)),
                        ((0, -58), (-26, -58), (-60, -28))):
            c.pincel([a, b, d], 5, t.piel if t.base < 100 else 60)
            for i in range(7):
                u = (i + .5) / 7
                x = a[0] + (d[0] - a[0]) * u
                y = (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * (b[1] - 6) + u * u * d[1]
                c.pincel([(x - 3, y - 11), (x + 1, y - 7), (x + 5, y - 11)], 3, t.luz)
    _mancha(c, t, [(-56, 10, 1), (-62, -34), (-48, -82), (0, -101), (46, -90), (62, -56, 1), (36, -60), (-12, -56), (-34, -32), (-44, 4, 1)], 5, dentro)


def _rastas_atras(c, t):
    for x, dx, y in ((-34, 2, 84), (-46, -10, 104), (-58, -24, 92)):
        _trenza(c, t, [(x, -30), (x + dx * .6 - 6, 30), (x + dx, y)], 10)


def _rastas(c, t):
    _mancha(c, t, [(-54, 0, 1), (-66, -36), (-52, -86), (-4, -112), (42, -102), (66, -72), (62, -54, 1), (34, -60), (-12, -56), (-32, -34), (-42, 0, 1)])
    for p in ([(26, -96), (58, -92), (78, -58), (74, -26)], [(4, -102), (40, -108), (66, -82), (62, -46)],
              [(-8, -104), (-52, -96), (-74, -50), (-70, 4)], [(-4, -94), (-38, -84), (-56, -44), (-54, 22)],
              [(10, -98), (-16, -86), (-34, -60), (-38, -20)]):
        _trenza(c, t, p, 8.5)


def _melena_atras(c, t):
    _mancha(c, t, [(-20, -80), (-58, -78), (-82, -30), (-88, 30), (-92, 84), (-78, 122, 1), (-62, 104), (-50, 126, 1), (-34, 104),
                   (-24, 110, 1), (-22, 40)])
    _mancha(c, t, [(40, -60), (66, -40), (70, 20), (76, 70), (66, 104, 1), (54, 88), (42, 98, 1), (34, 40)])
    c.plumas([[(-64, -40), (-74, 20), (-76, 96)], [(-52, -10), (-60, 40), (-60, 92)], [(-40, 30), (-44, 66), (-46, 100)],
              [(62, 10), (66, 50), (64, 86)]], 4.5, t.luz)


def _melena(c, t):
    _mancha(c, t, [(-46, 62, 1), (-66, 40), (-74, -10), (-66, -66), (-38, -104), (8, -114), (50, -100), (70, -64), (72, -10), (68, 34, 1),
                   (62, 0), (56, -40), (34, -70), (14, -82, 1), (-8, -64), (-30, -38), (-38, 0), (-40, 34)])
    c.plumas([[(10, -90), (-24, -80), (-50, -30)], [(4, -100), (-36, -86), (-60, -20)], [(-44, -30), (-54, 6), (-50, 44)],
              [(22, -88), (50, -70), (64, -20)]], 4.5, t.luz)


def _melena_rizada_atras(c, t):
    _mancha(c, t, [(-10, -80)] + _nube(-44, 10, 58, 96, 100, 285, 11, .08) + [(-16, 60)], 5, lambda: _rulos(c, t, 23, 40, -106, -20, -80, 104))
    _mancha(c, t, [(40, 60), (44, -60), (64, -56), (80, -36), (74, -12), (88, 8), (78, 30), (86, 52), (68, 78), (52, 72)], 5,
            lambda: _rulos(c, t, 29, 12, 50, 84, -40, 70))


def _melena_rizada(c, t):
    _mancha(c, t, [(-50, 54, 1), (-38, 26), (-42, 2), (-30, -20), (-34, -42), (-14, -50), (0, -66), (16, -76, 1), (32, -62), (48, -56),
                   (56, -36), (68, -20, 1)] + _nube(0, -44, 82, 80, 8, 216, 13, .08) + [(-78, 34)], 5,
            lambda: _rulos(c, t, 31, 60, -84, 78, -126, 50))


def _coleta_atras(c, t):
    _mancha(c, t, [(-40, -84), (-72, -98), (-98, -86), (-108, -54), (-116, -10), (-128, 38, 1), (-106, 22), (-96, 48, 1), (-84, -2),
                   (-74, -40), (-54, -60)])
    c.plumas([[(-72, -86), (-98, -58), (-112, 6)], [(-64, -74), (-86, -40), (-98, 22)]], 4.5, t.luz)
    c.forma([(-50, -94), (-66, -90), (-64, -56), (-48, -58)], 255 if t.base < 60 else TINTA, 3.5)


def _tirante(c, t):
    """Pelo estirado hacia atrás (coleta y moño)."""
    _mancha(c, t, [(-54, 10, 1), (-61, -32), (-55, -74), (-24, -100), (24, -103), (58, -78), (61, -54, 1), (38, -68), (4, -66),
                   (-24, -48), (-36, -22), (-43, 2, 1)])
    c.plumas([[(50, -72), (10, -92), (-48, -80)], [(28, -70), (-10, -80), (-52, -62)], [(4, -65), (-26, -62), (-54, -42)],
              [(-26, -44), (-40, -40), (-54, -28)]], 4, t.luz)


def _mono_atras(c, t):
    _mancha(c, t, _nube(-44, -104, 29, 26, 0, 340, 6, .05), 5,
            lambda: c.plumas([[(-62, -104), (-46, -122), (-26, -108)], [(-58, -94), (-44, -106), (-32, -94)]], 4, t.luz))


def _mohicano(c, t):
    _ralo(c, t, round(t.ralo * .4 + t.piel * .6))
    _mancha(c, t, [(-38, -62, 1), (-66, -64), (-66, -92, 1), (-48, -96), (-46, -124, 1), (-24, -116), (-12, -137, 1), (8, -122),
                   (28, -137, 1), (38, -118), (62, -126, 1), (60, -92), (54, -62, 1), (34, -72), (0, -78), (-22, -74)])
    c.plumas([[(-38, -72), (-48, -84), (-54, -90)], [(-18, -78), (-26, -96), (-38, -112)], [(6, -80), (2, -104), (-8, -126)],
              [(30, -76), (30, -100), (28, -126)], [(46, -70), (50, -92), (56, -112)]], 4.5, t.luz)


def _media_melena_atras(c, t):
    _mancha(c, t, [(-30, -70), (-70, -60), (-84, -6), (-84, 44), (-72, 70, 1), (-58, 58), (-46, 74, 1), (-34, 50), (-30, 0)])
    c.plumas([[(-60, -40), (-72, 0), (-72, 52)], [(-50, 0), (-56, 30), (-54, 54)]], 4.5, t.luz)


def _media_melena(c, t):
    _mancha(c, t, [(-46, 40, 1), (-66, 24), (-72, -24), (-60, -78), (-26, -108), (22, -112), (62, -90), (76, -48), (70, 6, 1), (60, -14),
                   (52, -46), (30, -68), (12, -78, 1), (-8, -62), (-30, -40), (-38, 0)])
    c.plumas([[(12, -86), (-22, -82), (-50, -42)], [(4, -100), (-40, -84), (-62, -16)], [(24, -86), (52, -70), (66, -20)],
              [(-40, -36), (-52, -6), (-52, 24)]], 4.5, t.luz)


PEINADOS = {'calvo': (_calvo, None), 'rapado': (_rapado, None), 'degradado': (_degradado, None), 'corto': (_corto, None),
            'ondulado': (_ondulado, None), 'lado': (_lado, None), 'puntas': (_puntas, None), 'copete': (_copete, None),
            'flequillo': (_flequillo, None), 'flequillo_recto': (_flequillo_recto, None), 'entradas': (_entradas, None),
            'rizos_cortos': (_rizos_cortos, None), 'rizos': (_rizos, None), 'afro': (_afro, None),
            'trenzas': (_trenzas, _trenzas_atras), 'rastas': (_rastas, _rastas_atras), 'melena': (_melena, _melena_atras),
            'melena_rizada': (_melena_rizada, _melena_rizada_atras), 'coleta': (_tirante, _coleta_atras),
            'mono': (_tirante, _mono_atras), 'mohicano': (_mohicano, None), 'media_melena': (_media_melena, _media_melena_atras)}


# ── Los que solo se eligen a mano, en el editor del técnico (no entran en el sorteo de caras) ──
def _tupe(c, t):
    _lados(c, t)
    _mancha(c, t, [(-46, -52, 1), (-60, -84), (-40, -120), (4, -142), (58, -140), (90, -114), (84, -84), (62, -58, 1), (40, -74), (4, -68), (-24, -52)])
    c.plumas([[(60, -66), (80, -98), (52, -128)], [(44, -78), (52, -112), (14, -130)], [(20, -74), (14, -106), (-22, -116)],
              [(-6, -66), (-20, -92), (-44, -96)]], 5.5, t.luz)


def _engominado(c, t):
    _mancha(c, t, [(-55, 18, 1), (-68, -20), (-64, -66), (-34, -100), (12, -108), (48, -92), (61, -58, 1), (30, -72), (-4, -68), (-26, -48),
                   (-36, -22), (-43, 4, 1)])
    c.plumas([[(52, -70), (14, -98), (-40, -86)], [(38, -74), (0, -90), (-52, -70)], [(18, -72), (-16, -80), (-60, -48)],
              [(-2, -68), (-30, -66), (-62, -26)], [(-22, -52), (-42, -46), (-58, -4)]], 5, t.luz)


def _raya_medio(c, t):
    _mancha(c, t, [(-54, 22, 1), (-68, -20), (-62, -72), (-28, -108), (20, -110), (62, -92), (76, -52), (68, -14, 1), (60, -40), (40, -66),
                   (18, -86, 1), (0, -62), (-26, -36), (-32, -8, 1), (-38, 0), (-43, 14, 1)])
    c.plumas([[(16, -92), (-20, -84), (-44, -34)], [(8, -100), (-36, -86), (-58, -22)], [(24, -92), (50, -74), (66, -34)],
              [(28, -100), (58, -84), (70, -50)]], 4.5, t.luz)


def _cepillo(c, t):
    _lados(c, t)
    _mancha(c, t, [(-46, -54, 1), (-54, -84), (-46, -118, 1), (0, -124), (60, -118, 1), (66, -88), (62, -56, 1), (36, -64), (0, -62), (-24, -52)], 5,
            lambda: c.achurar((-44, -92), (58, -92), (1, -18), 15, 3, t.luz))


def _cresta(c, t):
    _lados(c, t)
    _mancha(c, t, [(-46, -56, 1), (-54, -80), (-30, -98, 1), (-20, -96), (-6, -122, 1), (8, -112), (24, -136, 1), (36, -116), (52, -122, 1), (58, -92),
                   (58, -58, 1), (36, -70), (4, -66), (-22, -54)])
    c.plumas([[(-26, -62), (-28, -78), (-30, -88)], [(-4, -70), (-6, -90), (-4, -108)], [(20, -74), (22, -98), (24, -120)],
              [(42, -72), (46, -92), (50, -108)]], 5, t.luz)


def _lineas(c, t):
    _degradado(c, t)
    for y in (-52, -34):
        c.pincel([(-60, y + 18), (-42, y + 2), (-16, y - 12)], 5, t.piel)


def _corona(c, t):
    """Calvo arriba y pelo a los lados: el uniforme del entrenador veterano."""
    _mancha(c, t, [(-54, 22, 1), (-72, -4), (-70, -40), (-52, -62), (-36, -56, 1), (-34, -30), (-43, 6, 1)], 5,
            lambda: c.plumas([[(-40, -48), (-54, -36), (-62, -6)], [(-38, -28), (-50, -14), (-56, 12)]], 4.5, t.luz))
    _calvo(c, t)


def _tapado(c, t):
    """Cuatro mechones con mucha responsabilidad."""
    _corona(c, t)
    for y, w in ((0, 9), (11, 8), (22, 7)):
        c.pincel([(-52, -56 + y * .4), (-20, -96 + y), (22, -98 + y), (50, -74 + y * .5)], w, t.base, 1)


def _sienes(c, t):
    """Pelo corto con las sienes canosas."""
    _corto(c, t)
    cano = 236 if t.base < 170 else 90
    c.plumas([[(-34, -58), (-48, -44), (-58, -20)], [(-34, -46), (-46, -30), (-55, -6)], [(-36, -34), (-46, -16), (-51, 6)],
              [(-26, -62), (-42, -60), (-56, -42)]], 4.5, cano)


def _cubana_atras(c, t):
    _mancha(c, t, [(-28, -40), (-60, -30), (-76, 10), (-82, 60), (-94, 92, 1), (-70, 86), (-62, 104, 1), (-46, 84), (-32, 92, 1), (-26, 40)])
    c.plumas([[(-56, -10), (-68, 30), (-74, 78)], [(-42, 10), (-50, 44), (-54, 84)]], 4.5, t.luz)


def _cubana(c, t):
    _puntas(c, t)


def _mono_rapado_atras(c, t):
    _mancha(c, t, _nube(-22, -116, 25, 22, 0, 340, 6, .05), 5, lambda: c.plumas([[(-38, -116), (-22, -130), (-6, -118)]], 4, t.luz))


def _mono_rapado(c, t):
    _lados(c, t)
    _mancha(c, t, [(-46, -56, 1), (-46, -84), (-14, -102), (28, -102), (56, -82), (61, -56, 1), (36, -68), (4, -64), (-22, -52)])
    c.plumas([[(50, -72), (20, -92), (-18, -96)], [(28, -70), (4, -84), (-28, -90)], [(4, -66), (-16, -74), (-36, -80)]], 4.5, t.luz)


def _melena_peinada(c, t):
    _engominado(c, t)


def _melena_peinada_atras(c, t):
    _mancha(c, t, [(-24, -70), (-64, -64), (-82, -14), (-88, 40), (-96, 92, 1), (-74, 84), (-60, 108, 1), (-42, 86), (-28, 92, 1), (-24, 20)])
    c.plumas([[(-62, -40), (-74, 10), (-80, 74)], [(-50, -10), (-58, 36), (-60, 90)], [(-38, 20), (-42, 54), (-42, 80)]], 4.5, t.luz)


def _remolino(c, t):
    """Recién levantado."""
    _mancha(c, t, [(-54, 18, 1), (-74, -10, 1), (-62, -34), (-84, -58, 1), (-58, -72), (-66, -104, 1), (-36, -100), (-26, -130, 1), (-2, -110),
                   (24, -134, 1), (32, -108), (66, -118, 1), (60, -90), (86, -76, 1), (64, -52, 1), (46, -66), (34, -46, 1), (18, -66), (2, -46, 1),
                   (-14, -62), (-30, -40), (-34, -20), (-43, 4, 1)])
    c.plumas([[(44, -72), (44, -90), (58, -108)], [(18, -72), (12, -94), (20, -120)], [(-10, -68), (-20, -92), (-26, -116)],
              [(-30, -54), (-48, -70), (-60, -92)], [(-40, -24), (-56, -40), (-72, -54)]], 4.5, t.luz)


DEL_EDITOR = {'tupe': (_tupe, None), 'engominado': (_engominado, None), 'raya_medio': (_raya_medio, None), 'cepillo': (_cepillo, None),
              'cresta': (_cresta, None), 'lineas': (_lineas, None), 'corona': (_corona, None), 'tapado': (_tapado, None),
              'sienes': (_sienes, None), 'cubana': (_cubana, _cubana_atras), 'mono_rapado': (_mono_rapado, _mono_rapado_atras),
              'melena_peinada': (_melena_peinada, _melena_peinada_atras), 'remolino': (_remolino, None)}


def _peinado(cual: str) -> tuple:
    return PEINADOS.get(cual) or DEL_EDITOR.get(cual) or PEINADOS['corto']


# ════════════════════════════════════════════════════════════ barba
def _barba(c, t: Tinte, cual: str) -> None:
    """La barba que va pegada a la cara: se pinta dentro del contorno, así no puede salirse."""
    quijada = [(-60, -14, 1), (-44, -10, 1), (-39, 20), (-28, 44), (-10, 54), (6, 50), (16, 43), (31, 45, 1), (46, 42), (58, 50), (74, 52, 1),
               (70, 130, 1), (-80, 130, 1), (-80, 0, 1)]
    baja = [(-60, -8, 1), (-46, -4, 1), (-42, 28), (-30, 54), (-8, 66), (3, 60), (15, 46), (31, 47, 1), (46, 45), (57, 53), (74, 54, 1),
            (70, 130, 1), (-80, 130, 1), (-80, 0, 1)]

    def labio():
        if t.piel != t.base:
            c.forma([(7, 62), (23, 57), (48, 56), (46, 67), (29, 72), (10, 70)], t.piel, 0)

    def bigote(color):
        c.forma([(0, 60, 1), (13, 44), (31, 46, 1), (46, 43), (58, 55, 1), (42, 54), (20, 56)], color, 2.5)

    def menton(color):
        c.forma([(12, 83, 1), (26, 79), (42, 82, 1), (43, 100), (26, 116), (6, 104)], color, 2.5)
    if cual == 'dias':
        c.forma(baja, round(t.piel * .8 + min(t.base, 90) * .2), 0)
        c.forma(baja, TRAMA, 0)
    elif cual == 'corta':
        tono = round(t.piel * .38 + t.base * .62)
        c.forma(baja, tono, 0, lambda: (c.achurar((-50, 4), (-26, 70), (7, 12), 9, 2.6, t.base if t.claro else 20),
                                        c.achurar((-20, 76), (44, 92), (6, 11), 9, 2.6, t.base if t.claro else 20)))
        labio()
    elif cual in ('cerrada', 'larga'):
        c.forma(quijada, t.base, 3, lambda: (c.achurar((-50, 6), (-20, 76), (7, 15), 8, 3, t.luz),
                                             c.achurar((-12, 74), (46, 86), (5, 14), 8, 3, t.luz)))
        labio()
    elif cual == 'bigote':
        bigote(t.base)
    elif cual == 'mostacho':
        c.forma([(-8, 68, 1), (6, 46), (30, 42, 1), (48, 40), (64, 60, 1), (46, 61), (30, 58), (12, 66)], t.base, 3,
                lambda: c.plumas([[(26, 46), (12, 52), (0, 64)], [(34, 46), (48, 48), (58, 57)]], 3.5, t.luz))
    elif cual == 'manubrio':
        bigote(t.base)
        c.pincel([(8, 58), (-8, 66), (-18, 58), (-14, 48)], 7, t.base if t.base < 200 else TINTA)
        c.pincel([(50, 52), (60, 58), (64, 50)], 6, t.base if t.base < 200 else TINTA)
    elif cual == 'mosca':
        c.forma([(23, 77, 1), (30, 75), (37, 77, 1), (34, 90), (29, 94), (25, 89)], t.base, 2)
    elif cual == 'herradura':
        c.forma([(-4, 112, 1), (-2, 60), (13, 44), (31, 46, 1), (46, 43), (58, 55, 1), (56, 104, 1), (45, 108, 1), (48, 62), (32, 57), (14, 60), (10, 72),
                 (12, 114, 1)], t.base, 2.5)
    elif cual == 'patillas':
        c.forma([(-60, -14, 1), (-44, -10, 1), (-37, 20), (-24, 46), (-14, 60, 1), (-34, 62), (-60, 40, 1)], t.base, 3,
                lambda: c.achurar((-54, 0), (-26, 48), (8, 10), 7, 3, t.luz))
    elif cual == 'chinstrap':
        c.forma([(-60, -14, 1), (-46, -10, 1), (-44, 26), (-32, 60), (-4, 86), (22, 94), (42, 86), (56, 60), (60, 30, 1), (74, 52, 1), (70, 130, 1), (-80, 130, 1),
                 (-80, 0, 1)], t.base, 2.5)
    elif cual == 'sin_bigote':
        c.forma([(-60, -14, 1), (-44, -10, 1), (-39, 24), (-26, 56), (-4, 76), (22, 84), (44, 78), (58, 50), (74, 52, 1), (70, 130, 1), (-80, 130, 1),
                 (-80, 0, 1)], t.base, 3, lambda: (c.achurar((-50, 6), (-20, 76), (7, 15), 8, 3, t.luz), c.achurar((-12, 84), (46, 90), (5, 14), 8, 3, t.luz)))
    elif cual == 'canosa':
        c.forma(quijada, t.base if t.base < 150 else 90, 3, lambda: (c.achurar((-50, 6), (-20, 76), (7, 15), 8, 3, t.luz),
                                                                     c.achurar((0, 74), (42, 82), (3, 26), 9, 5, 244)))
        labio()
    elif cual == 'chivera':
        menton(t.base)
        c.pincel([(23, 77), (28, 79), (33, 77)], 5, t.base if t.base < 120 else TINTA)
    elif cual == 'candado':
        c.forma([(0, 60, 1), (13, 44), (31, 46, 1), (46, 43), (58, 55, 1), (56, 80), (44, 112), (20, 118), (0, 100), (-5, 76)], t.base, 2.5)
        labio()


def _barba_larga(c, t: Tinte) -> None:
    """Lo que cuelga de la quijada: arranca dentro de la cara, donde termina `_barba`."""
    _mancha(c, t, [(-36, 62, 1), (-34, 96), (-14, 128), (14, 146), (32, 134), (41, 106), (42, 80, 1), (34, 88), (14, 90), (-14, 82)], 5)
    c.forma([(-40, 60), (-12, 80), (14, 87), (36, 86), (49, 76), (44, 96), (14, 100), (-20, 92)], t.base, 0)
    c.plumas([[(-26, 84), (-14, 106), (2, 126)], [(-6, 92), (4, 112), (14, 134)], [(16, 96), (20, 114), (22, 132)],
              [(36, 94), (34, 110), (30, 124)]], 4, t.luz)


# ════════════════════════════════════════════════════════════ cara
# El borde de la cara, de la frente a la coronilla pasando por el mentón. La mandíbula cambia de la mejilla (4) a la oreja (10).
_ARRIBA, _ATRAS = [(54, -62), (63, -24), (56, -5)], [(-56, -44), (0, -92)]
MANDIBULAS = {
    'normal': [(63, 16), (56, 46), (47, 74), (38, 97), (18, 106), (-6, 97), (-44, 60), (-55, 14)],
    'cuadrada': [(62, 16), (59, 46), (56, 76), (50, 99), (22, 107), (-14, 103), (-52, 68), (-56, 14)],
    'puntiaguda': [(62, 14), (53, 42), (43, 70), (35, 100), (22, 115), (2, 103), (-40, 61), (-54, 13)],
    'redonda': [(64, 18), (64, 46), (57, 74), (41, 95), (14, 101), (-18, 95), (-54, 64), (-59, 16)],
    'hoyuelo': [(63, 16), (56, 46), (50, 72), (48, 98), (22, 110), (-6, 101), (-48, 64), (-55, 14)],
    'pomulos': [(67, 12), (54, 40), (47, 72), (41, 98), (18, 107), (-6, 98), (-40, 62), (-54, 14)],
}
OREJAS = {'normales': 1, 'grandes': 1.5, 'pequenas': .72}
CEJAS = {'finas': -3, 'normales': 3, 'tupidas': 10}
# Alto de la ceja según la mirada: la cercana (sien, arco, entrecejo) y la lejana (entrecejo, sien)
MIRADAS = {'fiera': (-24, -35, -17, -18, -32), 'seria': (-25, -31, -26, -27, -29), 'tranquila': (-23, -37, -34, -35, -28),
           'risuena': (-27, -46, -38, -40, -36)}
# Párpado de arriba, párpado de abajo, caída de la punta de afuera, iris (ancho, alto)
OJOS = {'normales': (-10, 13, 0, 9, 12), 'rasgados': (-5, 10, -5, 8, 9), 'grandes': (-15, 17, 0, 10.5, 14), 'caidos': (-9, 14, 8, 9, 11),
        'hundidos': (-6, 11, 1, 7.5, 9)}


def _oreja(x, y, r: dict) -> tuple:
    """Un punto de la oreja según su tamaño: crece desde donde se pega a la cara."""
    k = OREJAS[r['orejas']]
    return -50 + (x + 50) * k, 4 + (y - 4) * k


def _cara(c, r: dict) -> None:
    piel, t, oscura, mandibula = PIELES[r['piel']], Tinte(r), r['piel'] >= 5, r['mandibula']
    borde = MANDIBULAS[mandibula]
    c.forma([(-46, -10)] + [_oreja(x, y, r) for x, y in ((-62, -20), (-74, -6), (-66, 20))] + [(-48, 28)], piel, 5.5,
            lambda: c.forma([_oreja(*p, r) for p in ((-50, 0), (-62, -8), (-62, 10), (-50, 18))], TINTA, 0))

    def sombras():
        c.forma([(-70, -60), (-40, -30), (-38, 22), (-20, 62), (12, 90), (42, 98), (10, 130), (-80, 80)], TRAMA, 0)
        if r['barba'] in ('no', 'bigote', 'chivera', 'candado', 'dias', 'mostacho', 'manubrio', 'mosca', 'herradura', 'patillas'):
            (x1, y1), (x2, y2), (x3, y3) = borde[4:7]
            c.forma([(-60, 30), (x3, y3 - 6), (x2 - 6, y2 - 9), (x1 - 2, y1 - 5), (0, 124), (-80, 110)], TINTA, 0)
        c.forma([(38, 2), (51, 31), (34, 38), (30, 20)], TRAMA, 0)
        if mandibula == 'pomulos':       # la mejilla hundida bajo el hueso
            c.pincel([(-46, 17), (-24, 28), (2, 32)], 4.5)
            c.achurar((-32, 27), (-6, 34), (3, 18), 4, 3)
        c.achurar((54, 20), (50, 40), (-9, 9), 3, 2.6)
        if oscura:                       # en la piel oscura el volumen lo da la luz
            luz = piel + 62
            c.pincel([(-24, 24), (-8, 30), (10, 26)], 7, luz)
            c.pincel([(-10, -52), (12, -58), (34, -54)], 6, luz)
            c.pincel([(39, 4), (45, 16), (51, 26)], 4, luz)
        _barba(c, t, r['barba'])
    c.forma(_ARRIBA + borde + _ATRAS, piel, 7, sombras)
    if mandibula == 'hoyuelo' and r['barba'] not in ('cerrada', 'larga', 'chivera', 'candado'):
        c.pincel([(27, 87), (24, 95), (26, 104)], 6.5)
    _ojos(c, r)
    _cejas(c, r, piel, t)
    _nariz(c, r['nariz'])
    _arrugas(c, r)


def _ojos(c, r: dict) -> None:
    cuales, mirada = r['ojos'], r['mirada']
    sube, baja, cae, rx, ry = OJOS[cuales]
    if mirada == 'tranquila':            # párpado a media asta
        sube = sube * .45
    elif mirada == 'risuena':            # la mejilla empuja el ojo hacia arriba
        baja = baja * .5
    elif mirada == 'seria':
        sube = sube * .8
    for x, ancho, fuera in ((5, 20, -1), (50.5, 10.5, 1)):
        k = 1 if fuera < 0 else .7
        px, dx = x + fuera * ancho, -fuera * ancho             # de la punta de afuera hacia la nariz
        y0, y1 = 5 + cae, 5 + (3 if cuales == 'rasgados' else 0)
        arco = (sube + cae * .35, sube - (2 if mirada != 'fiera' else -2))
        if cuales == 'hundidos':         # la cuenca en sombra
            c.forma([(px - fuera * -3, -4), (x, -22), (px + dx * 2, -12), (px + dx * 1.9, 2), (x, sube), (px, 5)], TINTA if r['piel'] < 5 else 30, 0)
        parpado = [(px, y0, 1), (px + dx * .65, arco[0]), (px + dx * 1.45, arco[1]), (px + dx * 2, y1, 1)]

        def ojo(x=x, k=k, fuera=fuera):
            ix = x + (5 if fuera < 0 else .5)
            c.elipse(ix, 1 + (2 if mirada == 'tranquila' else 0), rx * (1 if fuera < 0 else .72), ry * (1 if fuera < 0 else .92), TINTA)
            c.elipse(ix + rx * .35 * k, -ry * .4 + (4 if mirada == 'tranquila' else 1), rx * .36 * k, ry * .3, 255)
        c.forma(parpado + [(px + dx * 1.3, baja - 1), (px + dx * .6, baja)], 255, 0, ojo)
        cola = (px + fuera * (6 if cuales != 'rasgados' else 9) * k, y0 + (1 if cuales != 'rasgados' else -5), 1)
        c.pincel([cola] + [(a, b - 2) for a, b, *_e in parpado[1:3]] + [(px + dx * 2.12, y1 + 2)], 8 if cuales == 'grandes' else 10)
        if mirada == 'tranquila':        # el pliegue del párpado
            c.pincel([(px, y0 - 9), (x, sube - 11), (px + dx * 1.9, y1 - 11)], 3.6)
        if mirada == 'risuena':
            c.pincel([(px + dx * .1, baja + 5), (x, baja + 1), (px + dx * 1.9, baja + 5)], 5)
            c.pincel([(px + dx * .3, baja + 13), (x, baja + 10), (px + dx * 1.7, baja + 12)], 3)
        else:
            c.pincel([(px + dx * .5, baja + 2), (x + 3 * k, baja + 4), (px + dx * 1.8, baja - 1)], 3.4)
        if cuales in ('caidos', 'hundidos') and mirada != 'risuena':          # la ojera
            c.pincel([(px + dx * .3, baja + 5), (x, baja + 11), (px + dx * 1.6, baja + 7)], 4.5)


def _cejas(c, r: dict, piel: int, t: 'Tinte') -> None:
    g, m = CEJAS[r['cejas']], r['mirada']
    alza = {'grandes': -4, 'hundidos': 4}.get(r['ojos'], 0)
    sien, arco, centro, centro2, sien2 = (y + alza for y in MIRADAS[m])
    color = 105 if t.color in ('rubio', 'pelirrojo', 'cano') and piel > 170 else TINTA
    borde = 2 if color != TINTA else 0
    if m == 'fiera':
        c.forma([(-28, sien - g / 2, 1), (-4, arco - g), (29, centro - g / 2, 1), (28, centro + 8, 1), (-2, arco + 11)], color, borde)
        c.forma([(37, centro2 + 9, 1), (41, centro2 - g / 2, 1), (63, sien2 - g, 1), (62, sien2 + 12)], color, borde)
        c.pincel([(31, -22), (34, -10)], 4)
        return
    c.forma([(-29, sien, 1), (-6, arco - g * .8), (26, centro - g * .5, 1), (27, centro + 7 + g * .2, 1), (-4, arco + 9)], color, borde)
    c.forma([(39, centro2 + 7, 1), (40, centro2 - g * .5, 1), (52, min(centro2, sien2) - 2 - g * .8), (64, sien2 + 2, 1), (52, centro2 + 7)], color, borde)


def _arrugas(c, r: dict) -> None:
    """La edad: patas de gallo y surcos desde los 33; frente marcada desde los 37."""
    if not r['anos']:
        return
    c.plumas([[(-24, 4), (-33, 0), (-39, -5)], [(-24, 10), (-33, 11), (-40, 10)]], 3)
    c.pincel([(20, 36), (6, 46), (-3, 60)], 4)
    if r['anos'] > 1:
        c.plumas([[(-14, -56), (10, -60), (40, -56)], [(-8, -49), (12, -52), (36, -49)]], 3)
        c.plumas([[(-16, 21), (0, 26), (16, 22)], [(-24, 40), (-28, 52), (-26, 62)]], 3)


def _nariz(c, cual: str) -> None:
    if cual == 'fina':
        c.pincel([(38, 4), (43, 15), (49, 25)], 4, TINTA, -1)
        c.pincel([(50, 24), (45, 32), (38, 31)], 4.5)
    elif cual == 'ancha':
        c.pincel([(36, 4), (43, 14), (55, 25)], 5, TINTA, -1)
        c.pincel([(57, 23), (57, 38), (46, 39), (34, 42), (22, 36)], 8)
        c.pincel([(24, 20), (16, 29), (22, 39)], 6)
        c.elipse(36, 37, 5, 3, TINTA)
    elif cual == 'larga':
        c.pincel([(32, -12), (47, 4), (50, 20), (59, 38)], 8, TINTA, -1)
        c.pincel([(60, 35), (52, 47), (32, 41)], 7.5)
        c.pincel([(28, 28), (24, 35), (29, 41)], 4)
    else:
        c.pincel([(35, -2), (42, 14), (52, 30)], 5.5, TINTA, -1)
        c.pincel([(53, 28), (47, 38), (34, 35)], 6)


def _boca(c, cual: str, r: dict) -> None:
    """Los labios y los dientes son de cada uno; `cual` es el gesto: seria, media, sonrisa, risa o dientes (apretados)."""
    labios, piel = r['labios'], PIELES[r['piel']]
    gruesos, separados, salientes = labios == 'gruesos', labios == 'dientes_separados', labios == 'dientes_salientes'
    carne = round(piel * .84)
    if cual in ('dientes', 'risa'):
        rie = cual == 'risa'
        borde = [(-3, 51, 1), (24, 55), (57, 47, 1), (52, 70), (30, 84), (8, 74)] if rie else \
                [(2, 60, 1), (22, 52), (47, 52, 1), (46, 68), (26, 75), (8, 72)]
        if gruesos:
            c.forma([(x + (-5 if x < 20 else 0), y + (-6 if y < 60 else 6), *e) for x, y, *e in borde], carne, 2.4)

        def dientes():
            if rie:
                c.forma([(-8, 40), (62, 38), (56, 63), (28, 69), (0, 64)], 255, 0)
                if salientes:
                    c.forma([(22, 50, 1), (44, 50, 1), (44, 76, 1), (22, 77, 1)], 255, 3)
                if separados or salientes:
                    c.pincel([(33, 50), (33, 62), (33, 78)], 9 if separados else 3)
                    for x in (12, 21, 45) if separados else ():
                        c.pincel([(x, 50), (x, 60), (x, 70)], 3)
                return
            c.forma([(-2, 46), (24, 44), (54, 44), (50, 63), (24, 66), (4, 68)], 255, 0)
            for i in range(1, 6):
                c.pincel([(2 + 8 * i, 46), (1.5 + 8 * i, 56), (1 + 8 * i, 68)], 7 if separados and i == 4 else 2.4)
        c.forma(borde, TINTA, 5, dientes)
        if rie:
            c.pincel([(-6, 44), (-11, 53), (-7, 62)], 4.5)
        return
    linea = {'sonrisa': [(-2, 55), (18, 69), (40, 67), (57, 50)], 'media': [(4, 61), (22, 66), (40, 63), (54, 54)]}.get(
        cual, [(8, 66), (24, 62), (36, 63), (50, 60)])
    if gruesos:
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = linea
        c.forma([(x0, y0, 1), (x1 + 2, y1 - 11), ((x1 + x2) / 2 + 2, y1 - 8), (x2 - 1, y2 - 11), (x3, y3, 1), (x2, y2 + 12), (x1, y1 + 12)], carne, 2)
    if salientes:
        y = {'sonrisa': 70, 'media': 67}.get(cual, 64)
        for x in (19, 31):
            c.forma([(x, y - 2, 1), (x + 12, y - 2, 1), (x + 11, y + 9), (x + 6, y + 11), (x + 1, y + 9)], 255, 2.6)
    c.pincel(linea, {'finos': 5.5, 'gruesos': 6}.get(labios, 8))
    if cual in ('sonrisa', 'media'):
        c.pincel([(linea[0][0] - 6, linea[0][1] - 7), (linea[0][0] - 2, linea[0][1]), (linea[0][0] - 4, linea[0][1] + 7)], 4)
    if not gruesos and not salientes and labios != 'finos':
        y = 81 if cual == 'sonrisa' else 78
        c.pincel([(20, y), (30, y + 2), (38, y - 2)], 4)


# ════════════════════════════════════════════════════════════ extras
def _vincha(c, pelo: str) -> None:
    a = {'melena': 72, 'media_melena': 73, 'melena_rizada': 80, 'rizos': 72, 'afro': 88, 'rastas': 70}.get(pelo, 62)
    c.forma([(-a, -46, 1), (-34, -58), (6, -64), (a, -60, 1), (a, -75, 1), (6, -80), (-34, -74), (-a, -62, 1)], 255, 4)


def _extras_cara(c, r: dict) -> None:
    """Lo que va sobre la piel y debajo del pelo."""
    e, piel = r['extras'], PIELES[r['piel']]
    if 'pecas' in e:
        for x, y in ((-12, 24), (-3, 29), (5, 22), (12, 29), (20, 24), (-7, 34), (30, 27), (54, 18), (52, 24)):
            c.elipse(x, y, 2.3, 2.3, 70 if piel > 130 else 20)
    if 'mascara' in e:
        def huecos():
            c.pincel([(-44, -22), (-10, -36), (20, -28)], 4, 120)
        c.forma([(-52, -26, 1), (-20, -42), (32, -30), (66, -38, 1), (65, 2), (56, 14), (59, 24, 1), (46, 24), (38, 12), (14, 24), (-20, 22), (-53, 2, 1)],
                28, 4, huecos)
        for p, ix, rx in (([(-15, 3, 1), (0, -11), (17, -9), (25, 4, 1), (11, 12), (-3, 11)], 10, 7),
                          ([(40, 3, 1), (46, -10), (55, -10), (60, 0, 1), (54, 9), (45, 9)], 51, 5)):
            c.forma(p, 255, 0, lambda ix=ix, rx=rx: c.elipse(ix, 0, rx, 9, TINTA))
    if 'gafas' in e:
        for p in ([(-22, -12), (4, -17), (28, -11), (27, 10), (4, 20), (-20, 13)], [(38, -11), (52, -16), (66, -11), (64, 9), (52, 16), (39, 10)]):
            c.c._contorno(_suave(c._p(p)), 6.5)
        c.plumas([[(27, -4), (33, -8), (39, -4)]], 6)
        c.plumas([[(-62, -6), (-40, -8), (-20, -6)]], 9)


def _extras_encima(c, r: dict) -> None:
    e = r['extras']
    if 'vincha' in e and 'casco' not in e:
        _vincha(c, r['pelo'])
    if 'aretes' in e:
        x, y = _oreja(-62, 26, r)
        c.elipse(x, y, 6.5, 6.5, TINTA)
        c.elipse(x, y, 4, 4, 255)
    if 'casco' in e:
        c.forma([(-46, 34, 1), (-74, 28), (-78, -20), (-68, -76), (-30, -110), (22, -112), (62, -88), (68, -54, 1), (30, -58), (-14, -50),
                 (-30, -24), (-34, 10)], 44, 6, lambda: (
                     c.pincel([(56, -70), (4, -82), (-62, -46)], 6, 200), c.pincel([(8, -112), (-6, -82), (-20, -52)], 5, 200),
                     c.elipse(-56, 2, 13, 15, 200), c.elipse(-56, 2, 8, 10, TINTA)))
        c.pincel([(-44, 30), (-34, 74), (4, 108)], 7, 44)


def cuello_tatuado(c, r: dict) -> None:
    """Tinta en el cuello: va después del torso y antes de la cabeza."""
    if 'tatuajes_cuello' in r['extras']:
        c.plumas([[(-28, 100), (-16, 110), (-26, 122)], [(-10, 108), (2, 114), (-6, 126)], [(12, 108), (22, 114), (14, 126)],
                  [(-20, 122), (-8, 118), (0, 126)]], 6, PIELES[r['piel']])                    # sobre la sombra, en claro
        c.plumas([[(-26, 134), (-14, 140), (-22, 150)], [(-4, 138), (8, 146), (0, 158)], [(20, 134), (30, 140), (22, 150)]], 6)


# ════════════════════════════════════════════════════════════ la cabeza entera
def pelo_atras(c, r: dict) -> None:
    """El pelo que cae por detrás del cuello: se pinta antes que el torso."""
    atras = _peinado(r['pelo'])[1]
    if atras and 'casco' not in r['extras']:
        atras(_Molde(c, r['cara'], r.get('ajuste')), Tinte(r))


def cabeza(c, r: dict, boca: Any = None) -> None:
    """La cabeza en su marco (centro de la cara en 0, 0). `boca`: una función que la pinta, o la suya de siempre."""
    m, t = _Molde(c, r['cara'], r.get('ajuste')), Tinte(r)
    if r['barba'] == 'larga':
        _barba_larga(m, t)
    _cara(m, r)
    if r['barba'] == 'larga':                      # tapa el filo del mentón: barba y cara son una sola pieza
        m.forma([(-34, 74), (-10, 90), (16, 97), (34, 90), (40, 96), (20, 114), (-10, 106)], t.base, 0)
    boca(m) if callable(boca) else _boca(m, boca or r['boca'], r)
    _extras_cara(m, r)
    if 'casco' not in r['extras']:
        _peinado(r['pelo'])[0](m, t)
    _extras_encima(m, r)


# de espaldas, los peinados del editor se ven como uno de los de siempre
NUCA_COMO = {'tupe': 'copete', 'engominado': 'corto', 'raya_medio': 'media_melena', 'cepillo': 'degradado', 'cresta': 'mohicano', 'lineas': 'degradado',
             'corona': 'rapado', 'tapado': 'rapado', 'sienes': 'corto', 'cubana': 'media_melena', 'mono_rapado': 'mono', 'melena_peinada': 'melena',
             'remolino': 'corto'}


def nuca(c, r: dict) -> None:
    """La cabeza vista de espaldas, con el mismo pelo."""
    m, t, pelo = _Molde(c, r['cara'], r.get('ajuste')), Tinte(r), NUCA_COMO.get(r['pelo'], r['pelo'])
    for s in (-1, 1):
        k = OREJAS[r['orejas']]
        m.forma([(s * 56, 3 - 17 * k), (s * (56 + 16 * k), 3 - 23 * k), (s * (56 + 16 * k), 3 + 7 * k), (s * 56, 3 + 19 * k)], t.piel, 5)
    m.forma([(-58, -40), (-60, 20), (-40, 76), (0, 92), (40, 76), (60, 20), (58, -40), (0, -90)], t.piel, 6)
    corona = [(-60, 14), (-64, -40), (-40, -94), (0, -106), (42, -94), (66, -40), (60, 14), (42, 48, 1), (0, 44), (-42, 48, 1)]
    if 'casco' in r['extras']:
        m.forma([(-68, 24), (-72, -40), (-44, -102), (0, -114), (46, -102), (74, -40), (68, 24), (40, 58), (-40, 58)], 44, 6,
                lambda: m.plumas([[(0, -110), (-4, -30), (0, 56)], [(-70, -30), (0, -44), (70, -30)]], 6, 200))
    elif pelo == 'calvo':
        m.pincel([(-34, -56), (-22, -74), (0, -80)], 6, 255)
    elif pelo in ('rapado', 'trenzas'):
        linea = 20 if t.ralo > 60 else 150
        if pelo == 'rapado':
            m.forma(corona, t.ralo, 5, lambda: [m.achurar((-56, y), (56, y - 3), (2, -9), 15, 2.4, linea) for y in (-74, -44, -14, 16, 42)])
        else:
            surco = t.piel if t.base < 100 else 60
            m.forma(corona, t.base, 5, lambda: m.plumas([[(x * .3, -104), (x, -40), (x * .8, 48)] for x in (-48, -24, 0, 24, 48)], 5, surco))
        if pelo == 'trenzas':
            for x in (-32, -11, 11, 32):
                _trenza(m, t, [(x, 36), (x * 1.1, 76), (x * 1.2, 124)], 8)
    elif pelo in ('degradado', 'lado', 'puntas', 'copete', 'rizos_cortos', 'mohicano'):
        m.forma(corona, round(t.ralo * .6 + t.piel * .4), 5)
        if pelo == 'mohicano':
            _mancha(m, t, [(-16, 40, 1), (-20, -40), (-24, -112), (0, -138, 1), (24, -112), (20, -40), (16, 40, 1)])
        else:
            _mancha(m, t, [(-62, -20, 1), (-62, -70), (-36, -108), (0, -118), (38, -108), (64, -70), (62, -20, 1), (30, -6), (-30, -6)], 5,
                    lambda: _rulos(m, t, 3, 30, -58, 58, -112, -10, .8) if pelo in ('rizos_cortos', 'degradado') else
                    m.plumas([[(x * .2, -108), (x, -70), (x * 1.1, -16)] for x in (-44, -20, 4, 26, 48)], 4.5, t.luz))
    elif pelo in ('rizos', 'afro', 'melena_rizada'):
        rx, ry, cy = {'rizos': (76, 82, -38), 'afro': (96, 90, -52), 'melena_rizada': (88, 112, 0)}[pelo]
        _mancha(m, t, _nube(0, cy, rx, ry, 0, 345, 16, .06), 6, lambda: _rulos(m, t, 7, 70, -rx, rx, cy - ry, cy + ry, .9))
    else:
        largo = {'melena': 124, 'media_melena': 84, 'rastas': 60}.get(pelo, 56)
        _mancha(m, t, [(-62, 20), (-68, -40), (-42, -100), (0, -114), (46, -100), (70, -40), (64, 20), (50, largo, 1), (20, largo - 8),
                       (0, largo + 2, 1), (-22, largo - 8), (-50, largo, 1)], 6)
        if pelo == 'rastas':
            for x in (-50, -30, -10, 10, 30, 50):
                _trenza(m, t, [(x * .6, -84), (x * 1.1, 0), (x * 1.15, 92)], 10)
        m.plumas([[(0, -100), (-20, -40), (-16, largo - 16)], [(8, -100), (26, -30), (22, largo - 16)],
                  [(-14, -100), (-46, -40), (-42, largo - 26)], [(20, -96), (50, -40), (46, largo - 26)]], 4.5, t.luz)
        if pelo in ('coleta', 'mono'):
            _mancha(m, t, _nube(0, -84, 30, 27, 0, 340, 6, .05) if pelo == 'mono' else
                    [(-14, -40), (-26, 20), (-22, 80), (-8, 118, 1), (4, 100), (16, 114, 1), (24, 60), (22, 0), (14, -40)])
            if pelo == 'coleta':
                m.forma([(-16, -46), (16, -46), (16, -32), (-16, -32)], 255 if t.base < 60 else TINTA, 3.5)
    if 'vincha' in r['extras']:
        m.forma([(-66, -46, 1), (0, -40), (68, -46, 1), (68, -28, 1), (0, -22), (-66, -28, 1)], 255, 4)


# ════════════════════════════════════════════════════════════ camiseta
def _hash(x) -> int:
    return zlib.crc32(str(x).encode('utf8'))


def colores(nombre: str) -> tuple:
    """(color, segundo color, diseño) de la camiseta de un club: los reales, siempre los mismos."""
    return tela(str(nombre or ''))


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
    """Los rasgos del jugador (ver aspecto.py). `n` cambia la cara genérica cuando su peinado ya lo lleva otra figura."""
    return aspecto.de(jugador, n)


def figura(equipo: Any) -> Optional[Any]:
    """El jugador que representa al club (identidad.figura_de); si solo hay arqueros, el mejor."""
    from alpha_football import identidad
    js = list(getattr(equipo, 'jugadores', None) or [])
    return identidad.figura_de(equipo) or max(js, key=lambda j: j.overall, default=None)


def salto(estado: dict, jugador: Any, equipos: list) -> int:
    """El salto de `jugador` para que no repita el peinado de las otras figuras de su liga; se recuerda."""
    if aspecto.ficha(jugador):                         # su cara es la suya: no se cambia
        return 0
    dc = estado.setdefault('datos_carrera', {}) if isinstance(estado.get('datos_carrera', {}), dict) else {}
    guardados = dc.get('caras_salto')
    if not isinstance(guardados, dict):
        guardados = dc['caras_salto'] = {}
    if llave(jugador) in guardados:
        return _entero(guardados[llave(jugador)])
    figuras = {llave(j): j for j in map(figura, equipos) if j is not None}
    figuras[llave(jugador)] = jugador
    for i, j in figuras.items():                       # partidas viejas: se guardaba solo por id
        if i not in guardados and str(j.id) in guardados:
            guardados[i] = _entero(guardados[str(j.id)])
    fijas = {i for i, j in figuras.items() if aspecto.ficha(j)}
    usados = {rasgos(j, _entero(guardados.get(i)))['pelo'] for i, j in figuras.items() if i in fijas or i in guardados}
    for i in sorted(figuras):                          # las que ya tienen cara no se tocan
        if i in fijas or i in guardados:
            continue
        n = next((k for k in range(len(aspecto.GENERICAS)) if rasgos(figuras[i], k)['pelo'] not in usados), 0)
        guardados[i] = n
        usados.add(rasgos(figuras[i], n)['pelo'])
    return _entero(guardados[llave(jugador)])


def busto(jugador: Any, club: str, alto: int, n: int = 0, camiseta: Optional[tuple] = None) -> pygame.Surface:
    """La figura de medio cuerpo a `alto` px, con fondo transparente. Se dibuja una vez."""
    r, camiseta = rasgos(jugador, n), camiseta or colores(club)

    def crear():
        k = alto / CAMPO.h
        c = Pluma(CAMPO, k * DETALLE)
        pelo_atras(c, r)
        _torso(c, camiseta, PIELES[r['piel']])
        cuello_tatuado(c, r)
        cabeza(c, r)
        return pygame.transform.smoothscale(c.s, (round(CAMPO.w * k), alto))
    return M.capa(('busto', alto, tuple(r.values()), camiseta), crear)
