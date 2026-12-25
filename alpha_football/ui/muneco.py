# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL MUÑECO DE TINTA
Un jugador de cuerpo entero en plena jugada: ropa, dorsal pequeño y la cara de personajes.py sobre los huesos de
esqueleto.py. Lo usan las viñetas del partido y, a través de figuras_tinta.py, las noticias.

- uniforme(ficha, portero): los colores, sacados de identidad.py.
- POSES: las de esqueleto.py; su `x` va en la escena de 1280 × 720 con el piso en PISO.
- dibujar(c, persona, pose): pinta a la `Persona` en una `Tinta`, que es una pluma con giro, escala y espejo.
- figura(c, persona, pose): lo mismo con la cadera en el origen de la pluma.

Aquí no se guarda nada en memoria ni se escribe texto: puede correr en un hilo (vinetas.py lo hace).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Optional

import pygame

from alpha_football import identidad
from alpha_football.ui import esqueleto as E
from alpha_football.ui import personajes as PJ
from alpha_football.ui.esqueleto import POSES, corriendo  # noqa: F401  (las piden las viñetas)
from alpha_football.ui.personajes import PAPEL, TINTA, TRAMA, _gris, _ruido

RAD = math.pi / 180
PISO = 690                      # el suelo de la escena de 1280 × 720
ALTO = .95                      # del esqueleto a la escena
DORSAL_PECHO = .17              # ancho de un dorsal de dos cifras respecto al torso


def _mix(a, b, t):
    return a + (b - a) * t


def _entre(x, a=0.0, b=1.0):
    return max(a, min(b, x))


# ════════════════════════════════════════════════════════════ pluma con cámara
@lru_cache(maxsize=4)
def _puntos(paso: int, radio: int) -> pygame.Surface:
    """Loseta de trama (se repite sin que se note el corte)."""
    lado = paso * 16
    s = pygame.Surface((lado, lado), pygame.SRCALPHA)
    for i, y in enumerate(range(0, lado, paso)):
        for x in range((i % 2) * paso // 2, lado, paso):
            pygame.draw.circle(s, TINTA, (x + radio, y + radio), radio)
    return s


class Tinta(PJ.Pluma):
    """La pluma de personajes.py con una matriz: todo lo que dibuja puede ir girado, escalado o en espejo."""

    def __init__(self, tam: tuple, matriz: tuple = (1, 0, 0, 1, 0, 0), paso: int = 12, radio: int = 2):
        self.s = pygame.Surface(tam, pygame.SRCALPHA)
        self.m, self.o = matriz, (0, 0)
        self.trama = _puntos(paso, radio)
        self.trazo = 1.0            # engorda el contorno de las figuras que se ven pequeñas
        self._k()

    def _k(self):
        self.k = math.sqrt(abs(self.m[0] * self.m[3] - self.m[1] * self.m[2]))

    def con(self, x=0.0, y=0.0, giro=0.0, sx=1.0, sy=None):
        """Bloque `with` con otro origen, giro (en grados) y escala."""
        return _Marco(self, x, y, giro, sx, sx if sy is None else sy)

    def _px(self, pts):
        a, b, c, d, e, f = self.m
        ox, oy = self.o
        return [(a * p[0] + c * p[1] + e - ox, b * p[0] + d * p[1] + f - oy) for p in pts]

    def _caja(self, pts, aire=2):
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        r = pygame.Rect(int(x0) - aire, int(y0) - aire, int(x1 - x0) + aire * 2 + 1, int(y1 - y0) + aire * 2 + 1)
        return r.clip(self.s.get_rect())

    def _llenar_px(self, pts, color):
        if len(pts) < 3:
            return
        if color != TRAMA:
            pygame.draw.polygon(self.s, _gris(color), pts)
            return
        r = self._caja(pts)
        if r.width < 1 or r.height < 1:
            return
        m = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), [(x - r.x, y - r.y) for x, y in pts])
        lado = self.trama.get_width()
        p = pygame.Surface(r.size, pygame.SRCALPHA)
        x0, y0 = -((r.x + self.o[0]) % lado), -((r.y + self.o[1]) % lado)
        for y in range(y0, r.height, lado):
            for x in range(x0, r.width, lado):
                p.blit(self.trama, (x, y))
        p.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        self.s.blit(p, r)

    def _rellenar(self, q, color):
        self._llenar_px(self._px(q), color)

    def cruda(self, q, color, w=4, dentro=None, abierto=None):
        """Mancha por puntos ya suavizados; `abierto`: (desde, hasta) del contorno que se repasa, o los tramos que no."""
        if color is not None:
            self._rellenar(q, color)
        if dentro:
            pts = self._px(q)
            r = self._caja(pts)
            if r.width > 0 and r.height > 0:
                fuera, o = self.s, self.o
                self.s, self.o = pygame.Surface(r.size, pygame.SRCALPHA), (o[0] + r.x, o[1] + r.y)
                try:
                    dentro()
                    m = pygame.Surface(r.size, pygame.SRCALPHA)
                    pygame.draw.polygon(m, (255, 255, 255, 255), [(x - r.x, y - r.y) for x, y in pts])
                    self.s.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
                    fuera.blit(self.s, r)
                finally:
                    self.s, self.o = fuera, o
        if w:
            self._contorno(q, w, abierto)

    def forma(self, p, color, w=4, dentro=None):
        self.cruda(PJ._suave(p), color, w, dentro)

    def _contorno(self, q, w, abierto=None):
        pts = self._px(q)
        n = len(pts)
        area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        g, previo, k = (1 if area > 0 else -1), 1.0, w * self.k * self.trazo / 2
        lx, ly = PJ.LUZ
        poligono, circulo, s = pygame.draw.polygon, pygame.draw.circle, self.s
        for i in range(n):
            if abierto and (i in abierto if isinstance(abierto, set) else not abierto[0] <= i <= abierto[1]):
                continue
            u, v = pts[i], pts[(i + 1) % n]
            dx, dy = v[0] - u[0], v[1] - u[1]
            largo = math.hypot(dx, dy)
            if largo < .05:
                continue
            previo += (.55 + .8 * max(0, -g * (dy * lx - dx * ly) / largo) - previo) * .4
            r = k * previo
            nx, ny = -dy / largo * r, dx / largo * r
            poligono(s, TINTA, [(u[0] + nx, u[1] + ny), (v[0] + nx, v[1] + ny), (v[0] - nx, v[1] - ny),
                                (u[0] - nx, u[1] - ny)])
            if r > 1:
                circulo(s, TINTA, v, r)

    def elipse(self, x, y, rx, ry, color):
        n = 18
        self._rellenar([(x + math.cos(i * 2 * math.pi / n) * rx, y + math.sin(i * 2 * math.pi / n) * ry)
                        for i in range(n)], color)

    def poli(self, pts, color, w: float = 0):
        q = self._px(pts)
        self._llenar_px(q, color)
        if w:
            pygame.draw.polygon(self.s, TINTA, q, max(1, round(w * self.k)))

    def linea(self, a, b, color=TINTA, w=2.0):
        p, q = self._px([a, b])
        pygame.draw.line(self.s, _gris(color), p, q, max(1, round(w * self.k)))


class _Marco:
    def __init__(self, c, x, y, giro, sx, sy):
        s, k = math.sin(giro * RAD), math.cos(giro * RAD)
        a, b, cc, d, e, f = c.m
        g = (k * sx, s * sx, -s * sy, k * sy)
        self.c, self.antes = c, c.m
        self.nueva = (a * g[0] + cc * g[1], b * g[0] + d * g[1], a * g[2] + cc * g[3], b * g[2] + d * g[3],
                      a * x + cc * y + e, b * x + d * y + f)

    def __enter__(self):
        self.c.m = self.nueva
        self.c._k()
        return self.c

    def __exit__(self, *_):
        self.c.m = self.antes
        self.c._k()


# ════════════════════════════════════════════════════════════ ropa
def _luz(c) -> float:
    return (c[0] * 3 + c[1] * 6 + c[2]) / 2550


def _oscuro(c, k=.62) -> tuple:
    return tuple(int(v * k) for v in c)


def uniforme(ficha: dict, portero: bool = False, evitar: tuple = ()) -> dict:
    """La ropa a partir de la ficha del club. El arquero va del primer color que no se confunda con `evitar`."""
    uno, dos, diseno = tuple(ficha['principal']), tuple(ficha['secundario']), ficha['diseno']
    pantalon, medias = tuple(ficha['pantalon']), tuple(ficha['medias'])
    if portero:
        rivales = [uno, *evitar]
        uno = max(((252, 204, 20), (44, 168, 92), (238, 120, 32), (128, 128, 128)),
                  key=lambda c: min(identidad.distancia(c, r) for r in rivales))
        dos, diseno, pantalon, medias = (17, 17, 17), 'liso', (17, 17, 17), uno
    return {'uno': uno, 'dos': dos, 'diseno': diseno, 'pantalon': pantalon, 'medias': medias, 'guante': portero}


CINTAS = ((255, 214, 10), (255, 255, 255), (200, 16, 46), (24, 24, 24))


def con_brazalete(ropa: dict) -> dict:
    """La misma ropa con la cinta de capitán, del primer color que se vea sobre la manga."""
    manga = ropa['dos'] if ropa['diseno'] == 'mangas' else ropa['uno']
    lejos = [c for c in CINTAS if identidad.distancia(c, manga) > 260]
    return dict(ropa, brazalete=(lejos or [max(CINTAS, key=lambda c: identidad.distancia(c, manga))])[0])


def fichas_partido(local, visitante) -> tuple:
    """(ficha local, ficha visitante): el visitante cambia de uniforme si se confunden."""
    fl = identidad.de(local)
    return fl, identidad.alterna(fl, identidad.de(visitante))


ARBITRO = {'uno': (26, 26, 26), 'dos': (255, 255, 255), 'diseno': 'liso', 'pantalon': (26, 26, 26),
           'medias': (26, 26, 26), 'guante': False}


@dataclass
class Persona:
    """Quién sale en el dibujo: rasgos de la cara (y complexión, si la traen: `cuerpo` y `talla`), ropa e imagen del
    dorsal (ya hecha, o None). `espalda`: el nombre que va sobre el número, también en imagen."""
    rasgos: dict
    ropa: dict
    dorsal: Optional[pygame.Surface] = None
    clave: tuple = field(default=())
    espalda: Optional[pygame.Surface] = None
    paleta: Optional[dict] = None       # gris -> color de piel y pelo (personajes.con_paleta); None: en tinta, como siempre


def _sombra(color):
    return TRAMA if _luz(color) > .3 else _oscuro(color, .5)


def _pliegue(color):
    return TINTA if _luz(color) > .3 else (165, 165, 165)


def _diseno(c, ropa: dict) -> None:
    """El dibujo de la camiseta, dentro del torso (el origen es la cadera)."""
    dos, cual = ropa['dos'], ropa['diseno']
    if cual == 'rayas':
        for i in range(3):
            x = -108 + (i * 2 + 1) * 216 / 7
            c.poli([(x, -240), (x + 31, -240), (x + 31, 80), (x, 80)], dos)
    elif cual == 'franjas':
        for y in (-196, -112, -28):
            c.poli([(-140, y), (140, y), (140, y + 42), (-140, y + 42)], dos)
    elif cual == 'banda':
        c.poli([(-88, -216), (-28, -216), (88, -14), (88, 64), (20, 40)], dos)
    elif cual == 'mitades':
        c.poli([(0, -240), (140, -240), (140, 80), (0, 80)], dos)
    elif cual == 'ajedrez':
        for i in range(6):
            for k in range(8):
                if (i + k) % 2:
                    c.poli([(-120 + i * 40, -240 + k * 40), (-80 + i * 40, -240 + k * 40), (-80 + i * 40, -200 + k * 40),
                            (-120 + i * 40, -200 + k * 40)], dos)
    elif cual == 'franja':
        c.poli([(-140, -146), (140, -146), (140, -66), (-140, -66)], dos)


# ════════════════════════════════════════════════════════════ tubos: brazos, piernas y mangas
class Tubo:
    """Volumen alrededor de un eje: nodos (x, y, ancho a la derecha si baja, ancho a la izquierda). `tela`: boca abierta;
    `sigue`: continúa otro tubo, así que el arranque va sin contorno."""

    def __init__(self, nodos, tela=False, sigue=False):
        p = [(*n[:3], n[3] if len(n) > 3 else n[2]) for n in nodos]
        n, e = len(p), []
        for i in range(n - 1):
            a, b, d, f = p[max(0, i - 1)], p[i], p[i + 1], p[min(n - 1, i + 2)]
            largo = math.hypot(d[0] - b[0], d[1] - b[1]) or 1

            def tan(u, v):
                m = math.hypot(v[0] - u[0], v[1] - u[1]) or 1
                return (v[0] - u[0]) / m * largo, (v[1] - u[1]) / m * largo
            m1, m2 = tan(a, d), tan(b, f)
            for k in range(7):
                t = k / 7
                t2, t3 = t * t, t * t * t
                h1, h2, h3, h4 = 2 * t3 - 3 * t2 + 1, t3 - 2 * t2 + t, 3 * t2 - 2 * t3, t3 - t2
                s = t * t * (3 - 2 * t)
                e.append((h1 * b[0] + h2 * m1[0] + h3 * d[0] + h4 * m2[0], h1 * b[1] + h2 * m1[1] + h3 * d[1] + h4 * m2[1],
                          _mix(b[2], d[2], s), _mix(b[3], d[3], s)))
        e.append(p[-1])
        self.eje, m = e, len(e) - 1
        self.m = m
        self.ang = [math.atan2(e[min(m, i + 1)][1] - e[max(0, i - 1)][1], e[min(m, i + 1)][0] - e[max(0, i - 1)][0])
                    for i in range(m + 1)]

        def libre(x, y, i):
            return all(abs(j - i) < 3 or math.hypot(v[0] - x, v[1] - y) > min(v[2], v[3]) * .93 for j, v in enumerate(e))
        ida, vuelta = [], []
        for i, v in enumerate(e):
            s, k = math.sin(self.ang[i]), math.cos(self.ang[i])
            a, b = (v[0] + s * v[2], v[1] - k * v[2]), (v[0] - s * v[3], v[1] + k * v[3])
            if libre(*a, i):
                ida.append(a)
            if libre(*b, i):
                vuelta.insert(0, b)

        def tapa(i, s):
            v, g, r = e[i], self.ang[i] + (0 if s > 0 else math.pi), []
            for j in range(1, 6):
                t, rr = j / 6 * math.pi - math.pi / 2, _mix(v[2], v[3], j / 6) if s > 0 else _mix(v[3], v[2], j / 6)
                r.append((v[0] + math.cos(g + t) * rr, v[1] + math.sin(g + t) * rr))
            return r
        self.abierto = None
        if tela:
            v, a = e[m], self.ang[m]
            s, k = math.sin(a), math.cos(a)
            punta = [(v[0] + k * 5 + s * v[2] * .5, v[1] + s * 5 - k * v[2] * .5),
                     (v[0] + k * 6 - s * v[3] * .5, v[1] + s * 6 + k * v[3] * .5)]
        else:
            punta = tapa(m, 1)
        self.q, self.ida = ida + punta + vuelta + tapa(0, -1), len(ida)
        if tela:
            self.abierto = (len(ida) * .1, len(self.q) - 5 - len(vuelta) * .1)
        elif sigue:
            self.abierto = (0, len(self.q) - 7)

    def lado(self, c, s, desde, color):
        """La sombra: desde el borde `s` hasta `desde` del ancho."""
        a, b = [], []
        for i, v in enumerate(self.eje):
            g, w = self.ang[i], v[2] if s < 0 else v[3]
            x, y, k = -math.sin(g) * s, math.cos(g) * s, w * (desde + .16 * math.sin(i * .35))
            a.append((v[0] + x * k, v[1] + y * k))
            b.append((v[0] + x * w * 1.3, v[1] + y * w * 1.3))
        c._rellenar(a + b[::-1], color)

    def pinta(self, c, color, w, dentro=None):
        c.cruda(self.q, color, w, dentro, self.abierto)


def _mano(c, tipo, x, y, s, giro, piel, vuelta=1):
    """La mano sigue al antebrazo; `vuelta` = -1 pone el pulgar del otro lado."""
    with c.con(x, y, giro, s, s * vuelta):
        if tipo == 'puño':
            c.forma([(-8, -12), (8, -18), (28, -18), (38, -8), (38, 10), (28, 19), (8, 17), (-8, 12)], piel, 4,
                    lambda: c.forma([(-8, 6), (16, 10), (40, 4), (36, 24), (-8, 22)], TRAMA, 0))
            c.plumas([[(36, -8), (26, -6), (18, -8)], [(38, 1), (28, 3), (19, 1)], [(36, 10), (28, 11), (20, 9)]], 3)
            c.forma([(4, -12), (18, -10), (27, 0), (22, 7), (10, 2)], piel, 3)
            return
        if tipo in ('suelta', 'índice'):
            if tipo == 'índice':
                Tubo([(16, -8, 7), (40, -9, 6.5), (66, -9, 5)]).pinta(c, piel, 4)
                largo = [(-8, -12), (10, -16), (30, -14), (38, -2), (36, 12), (24, 18), (6, 16), (-8, 12)]
            else:
                largo = [(-8, -11), (12, -15), (34, -13), (52, -7), (62, 2), (56, 10), (38, 14), (12, 16), (-8, 11)]
            c.forma(largo, piel, 4, lambda: c.forma([(-8, 8), (20, 10), (60, 4), (54, 24), (-8, 22)], TRAMA, 0))
            if tipo == 'suelta':
                c.plumas([[(58, 1), (44, -1), (32, -3)], [(54, 7), (42, 6), (30, 4)]], 2.6)
            c.forma([(2, -12), (18, -20), (34, -18), (36, -11), (22, -8), (12, -2)], piel, 3.4)
            return
        dedos = [Tubo(v) for v in ([(-4, -6, 9), (14, -23, 7), (28, -32, 5)], [(22, -9, 7), (42, -14, 6.5), (60, -17, 4.5)],
                                   [(25, -3, 7), (48, -4, 6.5), (68, -3, 4.5)], [(24, 5, 7), (46, 7, 6), (63, 10, 4.5)],
                                   [(18, 11, 6), (36, 18, 5.5), (49, 24, 4)], [(-6, 0, 11), (10, 0, 15), (24, 0, 14)])]
        for d in dedos:
            c.cruda(d.q, None, 6)
        for d in dedos:
            d.pinta(c, piel, 0, lambda d=d: d.lado(c, 1, .45, TRAMA))
        c.plumas([[(-4, 4), (14, 2), (14, 12)], [(48, -9), (48, -5)], [(46, 1), (45, 4)]], 2.6)


def _botin(c, x, y, s, giro, bota=255, mira=1.0):
    """`mira`: 1 de perfil a la derecha, -1 a la izquierda; cerca de 0, la punta viene hacia quien mira."""
    osc = bota != 255
    with c.con(x, y, giro if mira >= 0 else -giro, s * mira, s):
        for u in () if osc else (-18, -4, 36, 52, 68):
            c.forma([(u - 5, 29), (u + 6, 29), (u + 4, 42, 1), (u - 2, 42, 1)], 119, 2.6)

        def dentro():
            c.forma([(-32, 24), (-4, 25), (30, 28), (60, 28), (90, 22), (90, 44), (-32, 44)], 255 if osc else 34, 2.5)
            if osc:
                c.plumas([[(-14, -8), (-16, 4), (-12, 14)], [(54, 8), (66, 12), (76, 18)]], 5, 255)
            else:
                c.forma([(-28, -24), (-14, -20), (-16, 8), (-4, 26), (-34, 30)], TRAMA, 0)
        c.forma([(-20, -20), (16, -22), (27, -7), (50, 1), (74, 9), (86, 22), (79, 33), (40, 34), (10, 31), (-18, 34),
                 (-28, 22), (-24, 2)], bota, 4, dentro)
        c.forma([(60, 4, 1), (90, 8), (92, 30), (62, 27, 1)], 138 if osc else 210, 2.5)
        c.forma([(-30, -6, 1), (-14, 0), (-10, 24, 1), (-34, 26)], 138 if osc else 68, 2.5)
        c.plumas([[(10, -14), (22, -6), (36, -2)], [(20, -14), (26, -2)]], 3.4, 255 if osc else TINTA)


def _hacia(a, b, t):
    return _mix(a[0], b[0], t), _mix(a[1], b[1], t)


def _largas(ropa: dict) -> bool:
    return bool(ropa.get('traje') or _guante(ropa))


def _guante(ropa: dict) -> bool:
    return bool(ropa.get('guante') or ropa.get('guantes'))


def _arrugas(c, t, tela, sitios, ancho=4.0):
    """Pliegues cortos que salen del borde en sombra del tubo."""
    for f in sitios:
        i = round(t.m * f)
        v, a = t.eje[i], t.ang[i]
        x, y, z = -math.sin(a), math.cos(a), v[3]
        c.pincel([(v[0] + x * z, v[1] + y * z), (v[0] + x * z * .3 + math.cos(a) * 7, v[1] + y * z * .3 + math.sin(a) * 7),
                  (v[0] - x * z * .3 + math.cos(a) * 17, v[1] - y * z * .3 + math.sin(a) * 17)], ancho, _pliegue(tela), 1)


def _cinta(c, color: tuple, o: tuple, e: tuple, g: float, sitio: float) -> None:
    """El brazalete del capitán: una banda de medio ancho `g` a `sitio` (de 0 a 1) entre el hombro y el codo."""
    x, y = _hacia(o, e, sitio)

    def banda(largo, ancho, tinta, desde=-1.0):              # las orillas se curvan: rodea el brazo
        c.poli([(-largo, desde * ancho), (largo, desde * ancho), (largo + 5, (desde + 1) / 2 * ancho), (largo, ancho), (-largo, ancho), (-largo + 5, (desde + 1) / 2 * ancho)], tinta)
    with c.con(x, y, math.atan2(e[1] - o[1], e[0] - o[0]) / RAD):
        banda(14, g + 4, TINTA)
        banda(9.5, g, color)
        banda(9.5, g, _oscuro(color, .72), .5)


def _brazo(c, p: Persona, h: dict, i: int, tipo: str, g: float, solo: str = '', vuelta: int = 0) -> None:
    """Hombro, codo y mano `i` con grosor `g`: brazo, antebrazo encima y la manga. `solo` ('alto', 'bajo' o 'manga') pinta
    una sola pieza y `vuelta` fija el lado del pulgar (marioneta.py)."""
    ropa, piel, lejos = p.ropa, PJ.PIELES[p.rasgos['piel']], i == 2
    o, e, m, giro = h[f'hombro{i}'], h[f'codo{i}'], h[f'mano{i}'], h[f'giro{i}']
    z = E.LEJOS if lejos else 1
    g, guante = g * z, _guante(ropa)
    tela = ropa['dos'] if ropa['diseno'] == 'mangas' else ropa['uno']
    largas = _largas(ropa)
    color = tela if largas else piel
    vuelta = vuelta or pulgar(giro, lejos)
    if solo in ('', 'bajo'):
        _mano(c, tipo, *m, z * (1.25 if guante else .98), giro, 238 if guante else piel, vuelta)
    e_ = 6 if largas else 0
    arriba = Tubo([(*o, 27 * g + e_), (*_hacia(o, e, .5), 25 * g + e_), (*e, 18 * g + e_)])
    abajo = Tubo([(*e, 18 * g + e_), (*_hacia(e, m, .32), 21 * g + e_), (*m, 12 * g + e_ * .8)], sigue=True)
    if largas and not guante and solo in ('', 'bajo'):
        Tubo([(*_hacia(e, m, .8), 13 * g), (*_hacia(e, m, 1.03), 13 * g)]).pinta(c, PAPEL, 4)

    def sombra(t):
        t.lado(c, 1, .1 if lejos else .35, _sombra(color) if largas else TRAMA)
        if lejos or largas:
            t.lado(c, 1, .74, TINTA)
        if largas:
            _arrugas(c, t, tela, (.3, .62), 3.4)
    if solo in ('', 'alto'):
        arriba.pinta(c, color, 5, lambda: sombra(arriba))
        if largas and not lejos and ropa.get('brazalete'):
            _cinta(c, ropa['brazalete'], o, e, 31 * g, .48)
    if solo in ('', 'bajo'):
        abajo.pinta(c, color, 5, lambda: sombra(abajo))
    if largas or solo in ('alto', 'bajo'):
        return
    manga = Tubo([(*o, 28 * g), (*_hacia(o, e, .3), 31 * g), (*_hacia(o, e, .62), 34 * g)], True)

    def pliegues():
        manga.lado(c, 1, .1 if lejos else .3, _sombra(tela))
        manga.lado(c, 1, .74, TINTA)
        v, a = manga.eje[manga.m], manga.ang[manga.m]
        with c.con(v[0], v[1], a / RAD):
            c.poli([(-5, -60), (3, -60), (3, 60), (-5, 60)], TINTA if _luz(tela) > .3 else 255)
        _arrugas(c, manga, tela, (.35, .65))
    sin_raya = None
    if not lejos:                                                           # donde la manga sale del pecho no hay contorno
        (px, py), u = h['punto'](110), 31 * g
        x, y = px - o[0], py - o[1]
        z = math.hypot(x, y) or 1
        sin_raya = {j for j, q in enumerate(manga.q) if math.dist(q, o) < u * 1.35
                    and (q[0] - o[0]) * x / z + (q[1] - o[1]) * y / z > u * .1}
    c.cruda(manga.q, tela, 5, pliegues, sin_raya)
    if not lejos and ropa.get('brazalete'):
        _cinta(c, ropa['brazalete'], o, e, 32 * g, .36)


def pulgar(giro: float, lejos: bool) -> int:
    """De qué lado queda el pulgar según hacia dónde apunta la mano."""
    k, s = math.cos(giro * RAD), math.sin(giro * RAD)
    return -1 if k < -.3 or (not lejos and s < 0 and k < .3) else 1


def _pierna(c, p: Persona, h: dict, v: dict, i: int, g: float, solo: str = '') -> None:
    """Botín, media, muslo y pantalón de la pierna `i`: todo cuelga de los mismos dos huesos. `solo` ('pie', 'baja' o
    'alta') pinta una sola pieza (marioneta.py)."""
    ropa, piel, lejos = p.ropa, PJ.PIELES[p.rasgos['piel']], i == 2
    o, r, m, mira = h[f'cadera{i}'], h[f'rodilla{i}'], h[f'pie{i}'], v[f'd{i}']
    z, w, traje = E.LEJOS if lejos else 1, 5 if lejos else 6, ropa.get('traje')
    g, d = g * z, 1 if mira >= 0 else -1

    def nodo(q, delante, detras):
        return (*q, delante * g, detras * g) if d > 0 else (*q, detras * g, delante * g)
    if solo in ('', 'pie'):
        _botin(c, *m, z, v[f't{i}'], 40 if traje else 255, mira)
    if solo == 'pie':
        return
    pan = ropa['pantalon']
    if traje:
        muslo = Tubo([nodo(o, 46, 50), nodo(_hacia(o, r, .5), 42, 42), nodo(r, 32, 31)])
        baja = Tubo([nodo(r, 33, 33) if solo else nodo(r, 32, 31), nodo(_hacia(r, m, .4), 28, 33), nodo(_hacia(r, m, .96), 25, 28)], True)
        if solo:                                        # por piezas: la canilla redondea la rodilla y el muslo se le monta sin raya
            muslo.abierto = set(range(muslo.ida - 1, muslo.ida + 6))
        else:
            baja.abierto = (0, len(baja.q) - 7)
        for t in {'alta': (muslo,), 'baja': (baja,)}.get(solo, (muslo, baja)):
            t.pinta(c, pan, w, lambda t=t: (t.lado(c, 1, .3, _sombra(pan)), t.lado(c, 1, .74, TINTA),
                                            _arrugas(c, t, pan, (.3, .86))))
        return
    media = ropa['medias']
    t = Tubo([nodo(r, 25, 25), nodo(_hacia(r, m, .32), 23, 34), nodo(_hacia(r, m, .66), 18, 22), nodo(m, 16, 16)])

    def de_media():
        t.lado(c, 1, .0 if lejos else .3, _sombra(media))
        t.lado(c, 1, .72, TINTA)
        raya = ropa['dos'] if identidad.distancia(media, ropa['dos']) > 120 else ropa['uno']
        a = math.atan2(m[1] - r[1], m[0] - r[0])
        x, y = -math.sin(a) * 60, math.cos(a) * 60
        q1, q2 = _hacia(r, m, .2), _hacia(r, m, .27)
        c._rellenar([(q1[0] - x, q1[1] - y), (q1[0] + x, q1[1] + y), (q2[0] + x, q2[1] + y), (q2[0] - x, q2[1] - y)], raya)
    if solo in ('', 'baja'):
        t.pinta(c, media, w, de_media)
    if solo == 'baja':
        return
    n = Tubo([nodo(o, 40, 46), nodo(_hacia(o, r, .5), 40, 38), nodo(_hacia(o, r, .88), 27, 27), nodo(r, 27, 26)])

    def de_muslo():
        n.lado(c, 1, .0 if lejos else .35, TRAMA)
        n.lado(c, 1, .74, TINTA)
        a = math.atan2(r[1] - o[1], r[0] - o[0])                        # la rótula mira hacia donde mira el pie
        with c.con(*r, a / RAD, 1, -d):
            c.plumas([[(-16, 4), (-6, 13), (8, 12)], [(12, 0), (14, 8), (8, 16)]], 4)
    n.pinta(c, piel, w, de_muslo)
    short = Tubo([nodo(o, 47, 53), nodo(_hacia(o, r, .28), 50, 50), nodo(_hacia(o, r, .56), 51, 47)], True)

    def de_pantalon():
        short.lado(c, 1, .25, _sombra(pan))
        short.lado(c, 1, .74, TINTA)
        _arrugas(c, short, pan, (.3, .55, .78), 5)
    short.pinta(c, pan, w, de_pantalon)


# ════════════════════════════════════════════════════════════ el muñeco
def _boca_abierta(c, g: float) -> None:
    cerrada = [(2, 60, 1), (22, 52), (47, 52, 1), (46, 70), (26, 79), (8, 74)]
    grito = [(4, 58, 1), (24, 49), (47, 51, 1), (47, 73), (34, 88), (14, 82)]
    m = [(_mix(a[0], b[0], g), _mix(a[1], b[1], g), *a[2:]) for a, b in zip(cerrada, grito)]

    def dentro():
        c.forma([(-2, 46), (24, 44), (54, 44), (50, _mix(63, 59, g)), (24, _mix(66, 59, g)), (4, _mix(68, 64, g))], 255, 0)
        c.forma([(2, _mix(68, 84, g)), (26, _mix(67, 75, g)), (50, _mix(64, 74, g)), (52, 96), (10, 100)], 255 if g < .5 else 187, 0)
        for i in range(1, 6):
            x = _mix(2, 50, i / 6)
            c.pincel([(x, 46), (x - .5, _mix(65, 54, g)), (x - 1, _mix(84, 61, g))], 2)
    c.forma(m, TINTA, 5.5, dentro)
    c.plumas([[(26, 42), (4, 48), (-4, 62)], [(20, 86 + 4 * g), (30, 89 + 4 * g), (38, 84 + 4 * g)]], 3.4)


def cabeza(c, r: dict, boca: float = 0) -> None:
    """La cara de personajes.py; con `boca` grita."""
    PJ.cabeza(c, r, (lambda m: _boca_abierta(m, boca)) if boca > .25 else None)


def _pelvis(c, p: Persona, h: dict, g: float) -> None:
    """El pantalón entre las dos piernas."""
    pt, a = h['punto'], abs(h['cadera2'][0] - h['cadera1'][0]) / 2
    q = [pt(34, -a - 30 * g), pt(34, a + 30 * g), (h['cadera2'][0] + 30 * g, h['cadera2'][1] + 14), pt(-52, 0),
         (h['cadera1'][0] - 30 * g, h['cadera1'][1] + 14)]
    c.forma(q, p.ropa['pantalon'], 0)


def _torso(c, p: Persona, h: dict, v: dict, espejo: bool, espalda: bool) -> None:
    ropa, pt = p.ropa, h['punto']
    g, ancho = E.CUERPOS.get(p.rasgos.get('cuerpo'), (1, 1))
    k, s = math.cos(v['gi'] * RAD), math.sin(v['gi'] * RAD)
    kp, sp = math.cos(v['gp'] * RAD), math.sin(v['gp'] * RAD)
    traje = ropa.get('traje')
    ho = math.hypot(E.HOMBRO * k + 8, 56 * s) * ancho                       # medio ancho del pecho según cuánto gira
    ci = math.hypot(56 * _mix(k, kp, .5), 46 * _mix(s, sp, .5)) * _mix(1, g, .8)
    ca = math.hypot(60 * kp, 52 * sp) * _mix(1, g, .6)
    borde = [pt(174, -ho * .98), pt(196, -ho * .6), pt(203, -26), pt(203, 26), pt(196, ho * .6), pt(174, ho * .98), pt(124, ho * .95),
             pt(56, ci), pt(8, ca), (*pt(-34, ca + 4), 1), pt(-42, 0), (*pt(-34, -ca - 4), 1), pt(8, -ca), pt(56, -ci),
             pt(124, -ho * .93)]
    uno = ropa['uno']

    def dentro():
        with c.con(0, 0, v['to'], ancho):
            with c.con((1 - k) * 8, 0, 0, _mix(.8, 1, k), 1):
                _diseno(c, ropa)
        c.forma([pt(200, -ho - 20), pt(150, -ho * .66), pt(60, -ci * .55), pt(-50, -ca * .5), pt(-50, -ca - 40), pt(60, -ho - 40)],
                _sombra(uno), 0)
        c.forma([pt(120, -ho - 20), pt(90, -ho * .82), pt(40, -ci * .82), pt(-10, -ca * .55), pt(-26, ca * .4), pt(-20, ca + 20),
                 pt(-60, ca + 20), pt(-60, -ca - 40)], TINTA if _luz(uno) > .3 else _oscuro(uno, .3), 0)
        dobla = (v['to'] - v['pe']) * .4
        c.plumas([[pt(58, -ci), pt(62, -14), pt(76 + dobla, 18)], [pt(18, -ca), pt(26, -10), pt(44 + dobla, 28)],
                  [pt(36, ci + 6), pt(26, 30), pt(30 - dobla, 8)], [pt(118, ho), pt(106, ho * .7), pt(110, ho * .46)]], 5, _pliegue(uno))
        if traje:
            _traje(c, pt, k, espalda)
            return
        if espalda:
            if p.espalda is not None:
                _estampar(c, p.espalda, *pt(164, 0), 25, espejo, v['to'], ho * .92)          # las mangas van encima: el nombre cabe entre las dos
            if p.dorsal is not None:
                _estampar(c, p.dorsal, *pt(100, 0), 88, espejo, v['to'], ho * 1.35)
        elif p.dorsal is not None:                                          # pequeño, del lado del corazón
            _estampar(c, p.dorsal, *pt(146, ho * .42), alto_dorsal(p.dorsal, ho * 2), espejo, v['to'])
    c.forma(borde, uno, 6, dentro)
    if not traje:
        cuello = [(*pt(205, -30), 1), pt(188 if not espalda else 199, 2), (*pt(205, 30), 1), (*pt(196, 38), 1),
                  pt(175 if not espalda else 189, 3), (*pt(196, -38), 1)]
        c.forma(cuello, ropa['dos'] if identidad.distancia(uno, ropa['dos']) > 60 else _oscuro(uno), 4)


def _traje(c, pt, k: float, espalda: bool) -> None:
    """Saco, camisa y corbata del entrenador, dentro del torso."""
    if espalda:
        c.plumas([[pt(40, 0), pt(10, 2), pt(-40, 0)], [pt(184, -40), pt(172, 0), pt(184, 40)]], 5, 150)
        return
    x = 14 * (1 - k)
    c.forma([(*pt(206, x - 26), 1), (*pt(206, x + 28), 1), (*pt(84, x + 10), 1)], PAPEL, 4)
    c.forma([(*pt(196, x - 6), 1), (*pt(196, x + 10), 1), (*pt(112, x + 16), 1), (*pt(92, x + 9), 1), (*pt(112, x), 1)], TINTA, 0)
    for s in (-1, 1):
        c.forma([(*pt(208, x + s * 28), 1), (*pt(160, x + s * 50), 1), (*pt(148, x + s * 34), 1), (*pt(84, x + 10), 1),
                 (*pt(180, x + s * 14), 1)], (24, 24, 24), 4)
        c.plumas([[pt(206, x + s * 30), pt(160, x + s * 50), pt(148, x + s * 34), pt(86, x + 11)]], 3.4, 150)
    c.plumas([[pt(84, x + 10), pt(30, x + 9), pt(-40, x + 14)]], 4, 150)


def alto_dorsal(img: pygame.Surface, torso: float) -> float:
    """Alto del número del pecho: con dos cifras ocupa DORSAL_PECHO del ancho del torso; con una, la misma altura."""
    prop = img.get_width() / img.get_height()
    return DORSAL_PECHO * torso / (prop if prop > .62 else prop * 2)


def _estampar(c, img: pygame.Surface, x: float, y: float, alto: float, espejo: bool, inclina: float = 0,
              ancho: Optional[float] = None) -> None:
    """Una imagen pegada a la tela: toma el giro y la escala del torso, y nunca sale al revés."""
    a, b = c.m[0], c.m[1]
    if ancho and img.get_width() * alto / img.get_height() > ancho:
        alto = ancho * img.get_height() / img.get_width()
    giro = math.degrees(math.atan2(b, a)) + inclina if not espejo else math.degrees(math.atan2(-b, -a)) - inclina
    s = pygame.transform.rotozoom(img, -giro, alto * c.k / img.get_height())
    c.s.blit(s, s.get_rect(center=c._px([(x, y)])[0]))


def _nudo(c, p: Persona, h: dict) -> None:
    """El cuello, entre la camiseta y la mandíbula."""
    a, b, g = h['punto'](176, 0), _hacia(h['cuello'], h['cara'], .5), E.CUERPOS.get(p.rasgos.get('cuerpo'), (1, 1))[0]
    t = Tubo([(*a, 30 * _mix(1, g, .8)), (*b, 25 * _mix(1, g, .8))])
    t.pinta(c, PJ.PIELES[p.rasgos['piel']], 5, lambda: (t.lado(c, 1, 0, TRAMA), t.lado(c, 1, .4, TINTA)))


def figura(c, p: Persona, pose: dict, mano: Optional[str] = None, frente: Optional[bool] = None, espejo: bool = False,
           espalda: bool = False, testa=None, sostiene=None) -> dict:
    """El muñeco con la cadera en el origen de `c`. `testa(c)` cambia la cabeza; `sostiene(h)` pinta lo que lleva entre las
    manos. Devuelve los huesos."""
    h, v, g = E.esqueleto(pose), pose, E.CUERPOS.get(p.rasgos.get('cuerpo'), (1, 1))[0]
    frente = pose['frente'] if frente is None else frente
    tipos = [mano or t for t in pose['manos']]

    def cabeza_():
        if not espalda:
            with c.con(*h['cara'], v['ca'], E.CABEZA / _talla(p) ** .7):
                PJ.pelo_atras(c, p.rasgos)
        _nudo(c, p, h)
        if not espalda:
            _torso(c, p, h, v, espejo, False)
        with c.con(*h['cara'], v['ca'], E.CABEZA / _talla(p) ** .7):
            testa(c) if testa else cabeza(c, p.rasgos, v['bo'])
        if espalda:
            _torso(c, p, h, v, espejo, True)
    pasos = [lambda: _brazo(c, p, h, 2, tipos[1], g), lambda: _pierna(c, p, h, v, 2, g), lambda: _pelvis(c, p, h, g),
             lambda: _pierna(c, p, h, v, 1, g), cabeza_, lambda: _brazo(c, p, h, 1, tipos[0], g)]
    if frente:
        pasos.insert(5, pasos.pop(3))
    if pose['tras']:
        pasos.insert(1, pasos.pop())
    if pose['delante']:
        pasos.insert(len(pasos) - 1, pasos.pop(0))
    if sostiene:
        pasos.insert(len(pasos) if pose['tras'] else pasos.index(cabeza_) + 1, lambda: sostiene(h))
    for paso in pasos:
        paso()
    return h


def _talla(p: Persona) -> float:
    return E.TALLAS.get(p.rasgos.get('talla'), 1.0)


def huesos(pose: dict, talla: float = 1.0) -> dict:
    """Las articulaciones en la escena de 1280 × 720: {'mano1': (x, y), 'pie1', 'suela1', 'cara', ...}."""
    h, talla = E.esqueleto(pose), talla * ALTO
    y = PISO - h['piso'] * talla

    def ver(q):
        return pose['x'] + q[0] * talla, y + q[1] * talla
    r = {k: ver(q) for k, q in h.items() if isinstance(q, tuple) and not isinstance(q[0], tuple)}
    r.update({k: tuple(ver(x) for x in h[k]) for k in ('suela1', 'suela2')}, giro1=h['giro1'], giro2=h['giro2'], cadera=(pose['x'], y))
    return r


def dibujar(c, p: Persona, pose: dict, mano: Optional[str] = None, frente: Optional[bool] = None, espejo: bool = False) -> dict:
    """Pinta a `p` en la escena, con los pies en PISO. Devuelve los huesos en coordenadas de la escena."""
    h = huesos(pose, _talla(p))
    with c.con(*h['cadera'], 0, _talla(p) * ALTO):
        figura(c, p, pose, mano, frente, espejo)
    return h


def filo(s: pygame.Surface, ancho: int, color=PAPEL) -> pygame.Surface:
    """La figura con un filo de papel alrededor, para que se despegue del fondo."""
    silueta = pygame.mask.from_surface(s, 100).to_surface(setcolor=(*color[:3], 255), unsetcolor=(0, 0, 0, 0))
    r = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    for i in range(16):
        r.blit(silueta, (round(math.cos(i * math.pi / 8) * ancho), round(math.sin(i * math.pi / 8) * ancho)))
    r.blit(s, (0, 0))
    return r


def balon(c, x: float, y: float, r: float, giro: float = 0) -> None:
    """El balón de gajos."""
    with c.con(x, y, giro, r / 39):
        def gajos():
            c.poli([(-9, -16), (12, -18), (22, -1), (8, 14), (-12, 7), (-16, -7)], TINTA)
            for g in ([(-26, -38), (-11, -35), (-16, -27), (-36, -21), (-39, -31)], [(29, -31), (43, -16), (35, -9), (27, -18)],
                      [(37, 13), (43, 26), (27, 38), (21, 30)], [(2, 35), (-1, 44), (-24, 35), (-18, 27)],
                      [(-42, -5), (-32, -2), (-29, 13), (-37, 18), (-45, 10)]):
                c.poli(g, TINTA)
            for a, b in (((-11, -16), (-16, -27)), ((12, -18), (29, -30)), ((22, -1), (36, -9)), ((8, 14), (21, 31)), ((-12, 7), (-18, 27)),
                         ((-16, -6), (-32, -2)), ((2, 35), (21, 30))):
                c.linea(a, b, TINTA, 2)
        circulo = [(math.cos(i * math.pi / 18) * 39, math.sin(i * math.pi / 18) * 39) for i in range(36)]
        c.cruda(circulo, 255, 5, gajos)


def rasgos_de(jugador: Any, n: int = 0) -> dict:
    return PJ.rasgos(jugador, n)


def ruido(n: float) -> float:
    return _ruido(n)
