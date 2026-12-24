# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL MUÑECO DE TINTA
Un jugador de cuerpo entero en plena jugada: esqueleto, ropa, dorsal y la cara de personajes.py. Es el dibujo aprobado
para la pantalla de Inicio, pasado a Pygame para vestirlo con cualquier club.

- uniforme(equipo, ficha, portero): los colores, sacados de identidad.py.
- POSES: {nombre: (claves, instante)}; las coordenadas son las de Inicio (1280 × 720, el piso en y = 660).
- dibujar(c, persona, pose): pinta a la `Persona` en una `Tinta`, que es una pluma con giro, escala y espejo.

Aquí no se guarda nada en memoria ni se escribe texto: puede correr en un hilo (vinetas.py lo hace).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Optional

import pygame

from alpha_football import identidad
from alpha_football.ui import personajes as PJ
from alpha_football.ui.personajes import PAPEL, TINTA, TRAMA, _gris, _ruido

RAD = math.pi / 180
MARFIL = 255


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
        """Mancha por puntos ya suavizados; `abierto`: solo se repasa el contorno de esos tramos."""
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
        g, previo, k = (1 if area > 0 else -1), 1.0, w * self.k / 2
        lx, ly = PJ.LUZ
        poligono, circulo, s = pygame.draw.polygon, pygame.draw.circle, self.s
        for i in range(n):
            if abierto and not abierto[0] <= i <= abierto[1]:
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


def fichas_partido(local, visitante) -> tuple:
    """(ficha local, ficha visitante): el visitante cambia de uniforme si se confunden."""
    fl = identidad.de(local)
    return fl, identidad.alterna(fl, identidad.de(visitante))


ARBITRO = {'uno': (26, 26, 26), 'dos': (255, 255, 255), 'diseno': 'liso', 'pantalon': (26, 26, 26),
           'medias': (26, 26, 26), 'guante': False}


@dataclass
class Persona:
    """Quién sale en el dibujo: rasgos de la cara, ropa y la imagen del dorsal (ya hecha, o None)."""
    rasgos: dict
    ropa: dict
    dorsal: Optional[pygame.Surface] = None
    clave: tuple = field(default=())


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
    """Volumen alrededor de un eje: nodos (x, y, ancho a un lado, ancho al otro)."""

    def __init__(self, nodos, tela=False):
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
        self.q = ida + punta + vuelta + tapa(0, -1)
        if tela:
            self.abierto = (len(ida) * .1, len(self.q) - 5 - len(vuelta) * .1)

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


def _mano(c, tipo, x, y, s, giro, piel):
    with c.con(x, y, giro, s):
        if tipo == 'puño':
            c.forma([(-8, -12), (8, -18), (28, -18), (38, -8), (38, 10), (28, 19), (8, 17), (-8, 12)], piel, 4,
                    lambda: c.forma([(-8, 6), (16, 10), (40, 4), (36, 24), (-8, 22)], TRAMA, 0))
            c.plumas([[(36, -8), (26, -6), (18, -8)], [(38, 1), (28, 3), (19, 1)], [(36, 10), (28, 11), (20, 9)]], 3)
            c.forma([(4, -12), (18, -10), (27, 0), (22, 7), (10, 2)], piel, 3)
            return
        dedos = [Tubo(v) for v in ([(-4, -6, 9), (16, -25, 7), (31, -36, 5)], [(22, -10, 7), (41, -19, 6.5), (60, -24, 4.5)],
                                   [(25, -3, 7), (48, -5, 6.5), (69, -3, 4.5)], [(24, 5, 7), (46, 10, 6), (63, 17, 4.5)],
                                   [(18, 11, 6), (35, 21, 5.5), (47, 30, 4)], [(-6, 0, 11), (10, 0, 15), (24, 0, 14)])]
        for d in dedos:
            c.cruda(d.q, None, 6)
        for d in dedos:
            d.pinta(c, piel, 0, lambda d=d: d.lado(c, 1, .45, TRAMA))
        c.plumas([[(-4, 4), (14, 2), (14, 12)], [(41, -19), (43, -14)], [(48, -9), (48, -2)], [(46, 6), (44, 13)]], 2.6)


def _botin(c, x, y, s, giro, bota=255):
    osc = bota != 255
    with c.con(x, y, giro, s):
        for u in (-18, -4, 36, 52, 68):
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


def _brazo(c, p: Persona, n, mano, s, giro, lejos=False):
    ropa, piel = p.ropa, PJ.PIELES[p.rasgos['piel']]
    guante = ropa['guante']
    _mano(c, mano, n[-1][0], n[-1][1], s * (1.3 if guante else 1), giro, 238 if guante else piel)
    t = Tubo(n)

    def sombra():
        t.lado(c, 1, -.2 if lejos else .35, TRAMA)
        if lejos:
            t.lado(c, 1, .45, TINTA)
            return
        for i in range(round(t.m * .5), int(t.m * .9), 3):
            v, a = t.eje[i], t.ang[i]
            x, y, w = -math.sin(a), math.cos(a), v[3]
            c.pincel([(v[0] + x * w, v[1] + y * w), (v[0] + x * w * .45 + math.cos(a) * 7, v[1] + y * w * .45 + math.sin(a) * 7)],
                     3.2, TINTA, 1)
    t.pinta(c, piel, 5, sombra)
    e, fin = t.eje, round(t.m * .42)
    cada = max(1, fin // 4)
    g = Tubo([(e[i][0], e[i][1], e[i][2] + 3 + 7 * i / fin, e[i][3] + 3 + 7 * i / fin) for i in range(0, fin + 1, cada)], True)
    tela = ropa['dos'] if ropa['diseno'] == 'mangas' else ropa['uno']

    def pliegues():
        g.lado(c, 1, -.1 if lejos else .3, _sombra(tela))
        g.lado(c, 1, .72, TINTA)
        v, a = g.eje[g.m], g.ang[g.m]
        s_, q_ = math.sin(a), math.cos(a)
        with c.con(v[0], v[1], a / RAD):
            z = v[2] * 1.5
            c.poli([(-4, -z), (4, -z), (4, z), (-4, z)], TINTA if _luz(tela) > .3 else 255)
        for f in (.3, .6):
            v = g.eje[round(g.m * f)]
            c.pincel([(v[0] - s_ * v[3], v[1] + q_ * v[3]), (v[0] - s_ * v[3] * .2 + q_ * 6, v[1] + q_ * v[3] * .2 + s_ * 6),
                      (v[0] + s_ * v[2] * .4 + q_ * 14, v[1] - q_ * v[2] * .4 + s_ * 14)], 4, _pliegue(tela), 1)
    g.pinta(c, tela, 5, pliegues)


def _pierna(c, p: Persona, muslo, canilla, s, giro, lejos=False):
    ropa, piel, w = p.ropa, PJ.PIELES[p.rasgos['piel']], 5 if lejos else 6.5
    t, media = Tubo(canilla), ropa['medias']

    def de_media():
        t.lado(c, 1, -.1 if lejos else .3, _sombra(media))
        t.lado(c, 1, .7, TINTA)
        a, b, r = t.eje[round(t.m * .14)], t.eje[round(t.m * .26)], t.ang[round(t.m * .14)]
        x, y = -math.sin(r), math.cos(r)
        raya = ropa['dos'] if identidad.distancia(media, ropa['dos']) > 120 else ropa['uno']
        c._rellenar([(a[0] - x * 60, a[1] - y * 60), (a[0] + x * 60, a[1] + y * 60), (b[0] + x * 60, b[1] + y * 60),
                     (b[0] - x * 60, b[1] - y * 60)], raya)
    t.pinta(c, media, w, de_media)
    _botin(c, canilla[-1][0], canilla[-1][1], s, giro)
    m = Tubo(muslo)

    def de_muslo():
        m.lado(c, 1, -.2 if lejos else .35, TRAMA)
        m.lado(c, 1, .45 if lejos else .75, TINTA)
        v, r = m.eje[round(m.m * .93)], m.ang[round(m.m * .93)]
        x, y, X, Y, R = -math.sin(r), math.cos(r), math.cos(r), math.sin(r), v[2] * .6
        c.plumas([[(v[0] - x * R - X * R, v[1] - y * R - Y * R), (v[0] - x * R * .9 + X * R * .3, v[1] - y * R * .9 + Y * R * .3),
                   (v[0] + X * R * .7, v[1] + Y * R * .7)]], 4)
    m.pinta(c, piel, w, de_muslo)
    e, fin, eje = m.eje, round(m.m * .56), []
    for i in range(0, fin + 1, max(1, fin // 4)):
        f = i / fin
        eje.append((e[i][0], e[i][1], e[i][2] + 2 + 9 * f * f, e[i][3] + 2 + 9 * f * f))
    g, pan = Tubo(eje, True), ropa['pantalon']

    def de_pantalon():
        g.lado(c, 1, .25, _sombra(pan))
        g.lado(c, 1, .72, TINTA)
        for j in range(4):
            i = round(g.m * (.2 + .2 * j))
            v, r = g.eje[i], g.ang[i]
            x, y, z = -math.sin(r), math.cos(r), v[3]
            c.pincel([(v[0] + x * z, v[1] + y * z), (v[0] + x * z * .3 + math.cos(r) * 10, v[1] + y * z * .3 + math.sin(r) * 10),
                      (v[0] - x * z * (.2 + .1 * j) + math.cos(r) * 24, v[1] - y * z * (.2 + .1 * j) + math.sin(r) * 24)],
                     5, _pliegue(pan), 1)
    g.pinta(c, pan, w, de_pantalon)


# ════════════════════════════════════════════════════════════ poses
CANAL = {'x': 0, 'y': 1, 'to': 2, 'ho': 3, 'gi': 4, 'ca': 5, 'bn': 6, 'bl': 8, 'pn': 10, 'pl': 14, 'bo': 18, 'zn': 19,
         'cu': 20, 'zm': 21, 'pa': 22, 'zl': 23}
QUIETO = [400, 350, 4, 0, .5, 0, 130, 80, 50, 0, 350, 640, 1, 0, 460, 640, 1, 0, 0, 1, 0, 1, 0, 1]
BRAZO, ANTEBRAZO, MUSLO, CANILLA = 122, 112, 168, 164


def _pose(**o) -> list:
    """Una pose: cadera (x, y), torso (to), hombros (ho), giro (gi), cabeza (ca), brazos (bn cerca, bl lejos: ángulos de
    brazo y antebrazo), pies (pn, pl: x, y, flexión, ángulo), boca (bo) y curva de la espalda (cu)."""
    v = list(QUIETO)
    for k, z in o.items():
        for i, n in enumerate(z if isinstance(z, (list, tuple)) else [z]):
            v[CANAL[k] + i] = n
    return v


def _zancada(f: float) -> tuple:
    """(adelanto, altura, ángulo) del pie en el punto `f` de la zancada."""
    k = [(0, .17, 0, -14), (.16, 0, 0, 2), (.32, -.17, -8, 38), (.44, -.33, -96, 84), (.58, -.27, -196, 104), (.74, .04, -176, 54),
         (.88, .27, -74, 4), (.96, .24, -16, -16), (1, .17, 0, -14)]
    f -= math.floor(f)
    i = next(i for i in range(1, len(k)) if k[i][0] >= f)
    a, b = k[i - 1], k[i]
    u = (f - a[0]) / (b[0] - a[0])
    return tuple(_mix(a[j], b[j], u) for j in (1, 2, 3))


def corriendo(f: float, x: float = 640, to: float = 20, bo: float = .3, ca: float = 2, paso: float = 490) -> list:
    """Un instante de la carrera (`f`: 0 a 1)."""
    s, s2 = math.cos(2 * math.pi * f), math.cos(2 * math.pi * f - .35)

    def pie(g):
        r, h, a = _zancada(g)
        return [x + r * paso, 640 + h, 1, a]
    return _pose(x=x, y=338 - 13 * math.cos(4 * math.pi * (f - .17) + math.pi), to=to + 2 * s, ho=-7 * s, gi=.6 - .18 * s, ca=ca,
                 bn=[92 + 58 * s, 8 + 44 * s2], bl=[84 - 58 * s, 2 - 44 * s2], pn=pie(f), pl=pie(f + .5), bo=bo, cu=4)


POSES = {
    'carrera': corriendo(.86),
    'conduce': corriendo(.42, ca=8, bo=.1),
    'remate': _pose(x=660, y=350, to=-10, ho=4, gi=.35, ca=8, bn=[164, 196], bl=[50, 34], pn=[842, 590, .35, 4], pl=[650, 640, .8, 0],
                    bo=1, zn=1.3, cu=-4),
    'zapatazo': _pose(x=676, y=344, to=-17, ho=-8, gi=.2, bn=[128, 140], bl=[6, -50], pn=[968, 470, .12, -26], pl=[650, 640, .7, 4],
                      bo=1, zn=1.45, cu=-10),
    'volea': _pose(x=422, y=358, to=-42, gi=.3, ca=-8, bn=[150, 170], bl=[30, -10], pn=[720, 346, .25, -4], pl=[430, 640, 1, 0],
                   zn=1.7, bo=1, cu=-8),
    'chilena': _pose(x=630, y=320, to=-105, ho=8, gi=.4, ca=-108, bn=[136, 152], bl=[50, 18], pn=[446, 70, .5, -166],
                     pl=[936, 420, .7, 4], bo=1, zn=1.4, cu=4),
    'cabezazo': _pose(x=710, y=300, to=16, ho=-6, gi=.4, ca=22, bn=[150, 170], bl=[60, 20], pn=[590, 534, 1, 86],
                      pl=[760, 604, 1, 20], bo=1, cu=10),
    'barrida': _pose(x=420, y=596, to=-60, ho=-6, ca=-16, gi=.5, bn=[122, 120], bl=[-20, -70], pn=[596, 644, 1, 6],
                     pl=[726, 628, .25, -52], bo=1),
    'vuelo': _pose(x=740, y=204, to=76, ho=10, gi=.3, ca=42, pn=[462, 226, .7, 134], pl=[440, 350, .3, 120], bn=[-24, -28],
                   bl=[-18, -26], bo=1, zm=1.15, cu=-16),
    'salto': _pose(x=690, y=166, to=14, ho=6, gi=.5, ca=16, bn=[190, 226], bl=[-20, -60], pn=[884, 300, .9, -6], pl=[540, 378, 1, 92],
                   bo=1),
    'festejo': _pose(x=704, y=226, to=-2, ho=-6, gi=.4, ca=-16, bn=[250, 276], bl=[-40, -84], pn=[640, 500, 1, 64],
                     pl=[760, 506, 1, 40], bo=1),
    'puño': _pose(x=718, y=380, to=-8, gi=.15, ca=-14, bn=[144, 60], bl=[-40, -110], pn=[590, 640, .9, -4], pl=[852, 640, .9, 4],
                  bo=1, cu=-10),
    'brazos': _pose(x=660, y=350, to=-8, gi=.2, ca=-10, bn=[196, 214], bl=[-16, -34], pn=[580, 640, .9, 0], pl=[750, 640, .9, 0], bo=1),
    'protesta': _pose(x=660, y=356, to=10, gi=.3, ca=6, bn=[142, 210], bl=[38, -34], pn=[590, 640, .9, 0], pl=[752, 640, .9, 0], bo=.9),
    'lamento': _pose(x=660, y=372, to=12, gi=.3, ca=26, bn=[236, 316], bl=[-52, -142], pn=[588, 640, 1, 0], pl=[748, 640, 1, 0], bo=.5,
                     cu=12),
    'tarjeta': _pose(x=640, y=350, to=-4, gi=.4, ca=-6, bn=[118, 60], bl=[-62, -82], pn=[590, 640, .7, 0], pl=[700, 640, .7, 0], bo=.7),
    'caido': _pose(x=560, y=600, to=-28, ho=0, gi=.4, ca=14, bn=[96, 20], bl=[40, -6], pn=[800, 636, 1.0, -8], pl=[786, 640, .35, -8],
                   bo=1, cu=8),
    'camina': _pose(x=650, y=354, to=12, gi=.5, ca=20, bn=[104, 82], bl=[78, 60], pn=[572, 632, .8, 24], pl=[716, 640, .7, -6], bo=0,
                    cu=8),
    'pose': _pose(x=650, y=350, to=0, gi=.4, ca=-4, bn=[128, 40], bl=[52, 140], pn=[590, 640, .8, 0], pl=[718, 640, .8, 0], bo=0),
}


def huesos(v: list) -> dict:
    """Dónde queda cada parte del cuerpo en la pose."""
    a = v[2] * RAD
    s, k, semi = math.sin(a), math.cos(a), _mix(80, 50, abs(v[4]))

    def pt(u, l):
        w = l + v[20] * math.sin(math.pi * _entre(u / 200))
        return v[0] + s * u + k * w, v[1] - k * u + s * w
    h = v[3] * RAD
    cerca = pt(178 + math.sin(h) * semi, -math.cos(h) * semi * .86)
    lejos = pt(178 - math.sin(h) * semi, math.cos(h) * semi * .86)
    p2, cad = v[2] * .45 * RAD, _mix(34, 22, abs(v[4]))
    ch, sh = math.cos(p2), math.sin(p2)

    def brazo(o, i, z, g):
        b, f = v[i] * RAD, v[i + 1] * RAD
        e = (o[0] + math.cos(b) * BRAZO, o[1] + math.sin(b) * BRAZO)
        m = (e[0] + math.cos(f) * ANTEBRAZO, e[1] + math.sin(f) * ANTEBRAZO)
        d = 1 if math.sin(f - b) > 0 else -1

        def q(p, r, u, n):
            return _mix(p[0], r[0], u) - math.sin(n) * 4 * d, _mix(p[1], r[1], u) + math.cos(n) * 4 * d
        return {'n': [(*o, 30 * g), (*q(o, e, .5, b), 28 * g), (*e, 20 * g), (*q(e, m, .42, f), 23 * g * _mix(1, z, .4)),
                      (*m, 13 * g * z)], 'giro': v[i + 1]}

    def pierna(o, i, z, g):
        m = (v[i], v[i + 1])
        dx, dy = m[0] - o[0], m[1] - o[1]
        d = math.hypot(dx, dy) or 1
        e = max(1, d / (MUSLO + CANILLA - 2))
        l1, l2 = MUSLO * e, CANILLA * e
        u = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        al = math.sqrt(max(0, l1 * l1 - u * u)) * v[i + 2]
        nx, ny = dy / d, -dx / d
        r, w, zz = (o[0] + dx / d * u + nx * al, o[1] + dy / d * u + ny * al), v[i + 2] * 7, _mix(1, z, .3)
        z6 = _mix(1, z, .6)
        return {'muslo': [(*o, 50 * g), ((o[0] + r[0]) / 2 + nx * w, (o[1] + r[1]) / 2 + ny * w, 49 * g), (*r, 36 * g * zz)],
                'canilla': [(*r, 36 * g * zz), (_mix(r[0], m[0], .42) - nx * w, _mix(r[1], m[1], .42) - ny * w, 41 * g * z6, 35 * g * z6),
                            (*m, 21 * g * z)], 'giro': v[i + 3]}
    cuello, ac = pt(200, 4), (v[2] * .4 + v[5] * .6) * RAD
    cara = (cuello[0] + math.cos(ac) * 13 + math.sin(ac) * 86, cuello[1] + math.sin(ac) * 13 - math.cos(ac) * 86)
    return {'pt': pt, 'semi': semi, 'cara': cara, 'cuello': cuello,
            'brazo': brazo(cerca, 6, v[21], 1), 'brazo2': brazo(lejos, 8, 1, .84),
            'pierna': pierna((v[0] - cad * ch, v[1] - cad * sh + 4), 10, v[19], 1),
            'pierna2': pierna((v[0] + cad * ch, v[1] + cad * sh), 14, v[23], .9)}


# ════════════════════════════════════════════════════════════ el muñeco
def _boca_abierta(c, g: float) -> None:
    cerrada = [(2, 60, 1), (22, 52), (47, 52, 1), (46, 70), (26, 79), (8, 74)]
    grito = [(4, 58, 1), (24, 49), (47, 51, 1), (47, 73), (34, 88), (14, 82)]
    m = [(_mix(a[0], b[0], g), _mix(a[1], b[1], g), *a[2:]) for a, b in zip(cerrada, grito)]

    def dentro():
        c.forma([(-2, 46), (24, 44), (54, 44), (50, _mix(63, 59, g)), (24, _mix(66, 59, g)), (4, _mix(68, 64, g))], 255, 0)
        c.forma([(2, _mix(68, 84, g)), (26, _mix(67, 75, g)), (50, _mix(64, 74, g)), (52, 96), (10, 100)], 255 if g < .5 else 187, 0)
        for i in range(1, 6):
            c.linea((_mix(2, 50, i / 6), 46), (_mix(2, 50, i / 6) - 1, _mix(84, 61, g)), TINTA, 1.6)
    c.forma(m, TINTA, 5.5, dentro)
    c.plumas([[(26, 42), (4, 48), (-4, 62)], [(20, 86 + 4 * g), (30, 89 + 4 * g), (38, 84 + 4 * g)]], 3.4)


def cabeza(c, r: dict, boca: float = 0) -> None:
    """La cara de personajes.py; con `boca` grita."""
    delante, atras = PJ.PEINADOS[r['pelo']]
    if atras:
        atras(c)
    PJ._cara(c, r)
    PJ._barba(c, PJ.BARBAS[r['barba']])
    if boca > .25:
        _boca_abierta(c, boca)
    else:
        PJ._boca(c, PJ.BOCAS[r['boca']])
    delante(c)


def _torso(c, p: Persona, h: dict, v: list, espejo: bool) -> None:
    semi, gi, ropa, pt = h['semi'], abs(v[4]), p.ropa, h['pt']
    wc, wh, ti = _mix(60, 50, gi), _mix(60, 54, gi), math.sin(v[3] * RAD)

    def q(u, l, *e):
        return (*pt(u - l * ti * _entre(u / 190), l), *e)
    borde = [q(172, -semi), q(200, -semi * .56), q(202, semi * .5), q(176, semi * .98), q(116, semi * .96 + v[4] * 9),
             q(52, wc + v[4] * 5), q(4, wh), q(-32, wh + 7, 1), q(-42, 0), q(-32, -wh - 7, 1), q(4, -wh), q(52, -wc),
             q(114, -semi * .92)]

    def dentro():
        with c.con(v[0], v[1], v[2]):
            with c.con(v[4] * 8, 0):
                _diseno(c, ropa)
            c.forma([(-100, -190), (-semi * .62, -150), (-wc * .5, -60), (-wh * .4, 60), (-110, 60)], _sombra(ropa['uno']), 0)
            c.forma([(-100, -110), (-semi * .86, -90), (-wc * .8, -40), (-wh * .5, 4), (30, 10), (90, -4), (90, 60), (-110, 60)],
                    TINTA, 0)
            g = ti * 30 + v[20] * .5
            c.plumas([[(-wc, -58), (-14, -66 + g), (20, -86 + g)], [(-wh, -16), (-6, -30 + g), (34, -54 + g)],
                      [(wc + 6, -34), (32, -26 - g), (8, -32 - g)]], 6, _pliegue(ropa['uno']))
            if p.dorsal is not None:
                _estampar(c, p.dorsal, 4, -98, 112, espejo)
    c.forma(borde, ropa['uno'], 6.5, dentro)


def _estampar(c, img: pygame.Surface, x: float, y: float, alto: float, espejo: bool) -> None:
    """El dorsal pegado a la tela: toma el giro y la escala del torso, y nunca sale al revés."""
    a, b = c.m[0], c.m[1]
    k = alto * c.k / img.get_height()
    giro = -math.degrees(math.atan2(b, a)) if not espejo else -math.degrees(math.atan2(-b, -a))
    s = pygame.transform.rotozoom(img, giro, k)
    c.s.blit(s, s.get_rect(center=c._px([(x, y)])[0]))


def dibujar(c, p: Persona, pose: list, mano: str = 'abierta', frente: bool = False, espejo: bool = False) -> dict:
    """Pinta a `p` en la pose. `frente`: la pierna cercana tapa el cuerpo. Devuelve los huesos."""
    v, h = pose, huesos(pose)
    b2, p2, b1, p1 = h['brazo2'], h['pierna2'], h['brazo'], h['pierna']
    _brazo(c, p, b2['n'], mano, .82, b2['giro'], True)
    _pierna(c, p, p2['muslo'], p2['canilla'], 1.2 * v[23], p2['giro'], True)
    cu, ca = h['cuello'], h['cara']
    cuello = Tubo([(*cu, 33), (_mix(cu[0], ca[0], .62), _mix(cu[1], ca[1], .62), 28)])
    cuello.pinta(c, PJ.PIELES[p.rasgos['piel']], 5, lambda: (cuello.lado(c, 1, 0, TRAMA), cuello.lado(c, 1, .4, TINTA)))
    _torso(c, p, h, v, espejo)

    def pierna():
        _pierna(c, p, p1['muslo'], p1['canilla'], 1.32 * v[19], p1['giro'])

    def brazo():
        _brazo(c, p, b1['n'], mano, .98 * v[21], b1['giro'])

    def testa():
        with c.con(ca[0], ca[1], v[5], .64):
            cabeza(c, p.rasgos, v[18])
    for paso in ((brazo, testa, pierna) if frente else (pierna, brazo, testa)):
        paso()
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
