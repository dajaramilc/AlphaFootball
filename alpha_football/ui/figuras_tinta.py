# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — FIGURAS DE TINTA (cuerpo entero, espalda, busto y utilería)
Lo que usan las láminas de las noticias (laminas.py) y las páginas de fin de temporada. La cara sale de
personajes.py (la misma persona, la misma cara) y la ropa de identidad.py.

- Lienzo: la pluma de personajes.py con giro, escala y espejo (`with c.en(...)`).
- Persona: quién sale (rasgos, ropa, dorsal); `persona(datos)` la arma con los datos guardados en la noticia.
- cuerpo(c, x, y, escala, persona, pose): una figura entera con filo de papel; (x, y) es la cadera.
- busto(...), espalda con `de_espaldas=True`, y balon, copa, medalla, escudo...

Las poses dan manos y pies; codos y rodillas se calculan, así las proporciones no se rompen.
"""
from __future__ import annotations

import math
import random
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Optional

import pygame

from alpha_football import identidad
from alpha_football.ui import manga as M
from alpha_football.ui import personajes as P
from alpha_football.ui.personajes import PAPEL, TINTA, TRAMA, _gris, _suave

BRAZO, ANTEBRAZO = 56, 56
MUSLO, CANILLA = 80, 82
ESCALA_CABEZA = .37
TRAJE = (44, 44, 44)
DISENO_BUSTO = {'liso': 'lisa', 'franjas': 'aros', 'ajedrez': 'mitades'}      # los demás se llaman igual en personajes


# ════════════════════════════════════════════════════════════ lienzo
def _loseta(paso: int) -> pygame.Surface:
    """Trama de puntos que se repite sin costura."""
    def crear():
        lado = paso * 16
        s = pygame.Surface((lado, lado), pygame.SRCALPHA)
        r = max(1, round(paso * .2))
        for i, y in enumerate(range(0, lado, paso)):
            for x in range((i % 2) * paso // 2, lado, paso):
                pygame.draw.circle(s, TINTA, (x + r, y + r), r)
        return s
    return M.capa(('loseta', paso), crear)


class Lienzo(P.Pluma):
    """La pluma de personajes.py con una matriz (a, b, c, d, e, f): px = a·x + c·y + e, py = b·x + d·y + f."""

    def __init__(self, tam: tuple, matriz: tuple, paso: int = 9):
        self.s = pygame.Surface(tam, pygame.SRCALPHA)
        self.o = (0, 0)
        self.paso = max(4, paso)
        self._poner(matriz)

    def _poner(self, m: tuple) -> None:
        self.m = m
        self.k = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) or 1e-6

    def _px(self, pts) -> list:
        a, b, c, d, e, f = self.m
        e, f = e - self.o[0], f - self.o[1]
        return [(a * p[0] + c * p[1] + e, b * p[0] + d * p[1] + f) for p in pts]

    @contextmanager
    def en(self, x: float, y: float, giro: float = 0, escala: float = 1, espejo: bool = False):
        """Lo que se dibuje dentro usa (x, y) como origen, girado `giro` grados y escalado."""
        antes = self.m
        a, b, c, d, e, f = antes
        co, se = math.cos(math.radians(giro)) * escala, math.sin(math.radians(giro)) * escala
        ex = -1 if espejo else 1
        g = (co * ex, se * ex, -se, co)
        self._poner((a * g[0] + c * g[1], b * g[0] + d * g[1], a * g[2] + c * g[3], b * g[2] + d * g[3],
                     a * x + c * y + e, b * x + d * y + f))
        try:
            yield self
        finally:
            self._poner(antes)

    def _caja(self, pts, borde: int = 2) -> pygame.Rect:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        r = pygame.Rect(int(min(xs)) - borde, int(min(ys)) - borde, int(max(xs) - min(xs)) + 2 * borde + 2,
                        int(max(ys) - min(ys)) + 2 * borde + 2)
        return r.clip(self.s.get_rect())

    @contextmanager
    def _capa(self, caja: pygame.Rect):
        """Dibuja en una lámina del tamaño de `caja` (px del lienzo actual)."""
        fuera, o = self.s, self.o
        self.s = pygame.Surface(caja.size, pygame.SRCALPHA)
        self.o = (o[0] + caja.x, o[1] + caja.y)
        try:
            yield self.s
        finally:
            self.s, self.o = fuera, o

    def _recortar(self, s, pts, caja) -> None:
        m = pygame.Surface(caja.size, pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), [(x - caja.x, y - caja.y) for x, y in pts])
        s.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)

    def _rellenar(self, q, color) -> None:
        pts = self._px(q)
        if len(pts) < 3:
            return
        if color != TRAMA:
            pygame.draw.polygon(self.s, _gris(color), pts)
            return
        caja = self._caja(pts)
        if caja.w < 1 or caja.h < 1:
            return
        s, t = pygame.Surface(caja.size, pygame.SRCALPHA), _loseta(self.paso)
        lado = t.get_width()
        x0, y0 = -((self.o[0] + caja.x) % lado), -((self.o[1] + caja.y) % lado)
        for y in range(y0, caja.h, lado):
            for x in range(x0, caja.w, lado):
                s.blit(t, (x, y))
        self._recortar(s, pts, caja)
        self.s.blit(s, caja.topleft)

    def forma(self, p, color, w: float = 4, dentro=None) -> None:
        self.mancha(_suave(p), color, w, dentro)

    def mancha(self, q, color, w: float = 4, dentro=None) -> None:
        """Como `forma`, con los puntos tal cual (sin suavizar)."""
        self._rellenar(q, color)
        if dentro:
            pts = self._px(q)
            caja = self._caja(pts)
            if caja.w > 0 and caja.h > 0:
                with self._capa(caja) as s:
                    dentro()
                    self._recortar(s, pts, caja)
                self.s.blit(s, caja.topleft)
        if w:
            self._contorno(q, w)

    def _contorno(self, q, w) -> None:
        pts, n = self._px(q), len(q)
        area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        g, previo = (1 if area > 0 else -1), 1.0
        for i in range(n):
            u, v = pts[i], pts[(i + 1) % n]
            dx, dy = v[0] - u[0], v[1] - u[1]
            largo = math.hypot(dx, dy)
            if largo < .01:
                continue
            sombra = .55 + .8 * max(0, -g * (dy * P.LUZ[0] - dx * P.LUZ[1]) / largo)
            previo += (sombra - previo) * .4
            r = w * previo * self.k / 2
            nx, ny = -dy / largo * r, dx / largo * r
            pygame.draw.polygon(self.s, TINTA, [(u[0] + nx, u[1] + ny), (v[0] + nx, v[1] + ny), (v[0] - nx, v[1] - ny),
                                                (u[0] - nx, u[1] - ny)])
            if r > 1:
                pygame.draw.circle(self.s, TINTA, v, r)

    def elipse(self, x, y, rx, ry, color, w: float = 0) -> None:
        q = [(x + rx * math.cos(i * math.pi / 12), y + ry * math.sin(i * math.pi / 12)) for i in range(24)]
        self.mancha(q, color, w)

    def caja(self, x, y, w, h, color, borde: float = 0) -> None:
        self.mancha([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, borde)

    def linea(self, a, b, w: float = 3, color=TINTA) -> None:
        dx, dy = b[0] - a[0], b[1] - a[1]
        g = math.hypot(dx, dy) or 1
        nx, ny = -dy / g * w / 2, dx / g * w / 2
        self._rellenar([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], color)

    # ---- piezas unidas: contorno común, sin rayas en las articulaciones
    def tubo(self, puntos: list, anchos: list, color, w: float = 5) -> None:
        """Miembro que pasa por `puntos` con esos radios: primero toda la tinta y luego todo el color."""
        pts, k = self._px(puntos), self.k
        for extra, col, dx in ((w * k * .5, TINTA, w * k * .12), (0, _gris(color), 0)):
            for i in range(len(pts) - 1):
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                r0, r1 = anchos[i] * k + extra, anchos[i + 1] * k + extra
                g = math.hypot(x1 - x0, y1 - y0) or 1
                nx, ny = -(y1 - y0) / g, (x1 - x0) / g
                pygame.draw.polygon(self.s, col, [(x0 + nx * r0 + dx, y0 + ny * r0 + dx), (x1 + nx * r1 + dx, y1 + ny * r1 + dx),
                                                  (x1 - nx * r1 + dx, y1 - ny * r1 + dx), (x0 - nx * r0 + dx, y0 - ny * r0 + dx)])
            for (x, y), r in zip(pts, anchos):
                pygame.draw.circle(self.s, col, (x + dx, y + dx), max(1, r * k + extra))

    def estampar(self, img: pygame.Surface, x: float, y: float, alto: float) -> None:
        """Una imagen centrada en (x, y) y de `alto` unidades, girada con el dibujo pero nunca en espejo."""
        a, b, c, d = self.m[:4]
        espejo = a * d - b * c < 0
        giro = math.degrees(math.atan2(-c, d)) if espejo else math.degrees(math.atan2(b, a))
        z = alto * self.k / img.get_height()
        s = pygame.transform.rotozoom(img, -giro, z)
        self.s.blit(s, s.get_rect(center=[int(v) for v in self._px([(x, y)])[0]]))

    def texto(self, t: str, x: float, y: float, alto: float, color=PAPEL, ancho: Optional[float] = None,
              estilo: str = 'titulo') -> None:
        """Texto centrado en (x, y); con `ancho` se encoge para caber."""
        px = max(8, round(alto * self.k))
        f = M.fuente(px, estilo)
        if ancho:
            real = f.size(str(t))[0]
            if real > ancho * self.k:
                px = max(8, int(px * ancho * self.k / real))
                f = M.fuente(px, estilo)
        self.estampar(f.render(str(t), True, color), x, y, f.get_height() / self.k)


# ════════════════════════════════════════════════════════════ quién sale
@dataclass
class Persona:
    rasgos: dict
    ropa: dict
    numero: Any = ''
    nombre: str = ''
    club: str = ''
    clave: tuple = field(default=())


def ropa_de(ficha: dict, portero: bool = False) -> dict:
    """La ropa a partir de la ficha del club (identidad.de). El arquero, de un color que no se confunda con el suyo."""
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])
    r = {'uno': uno, 'dos': dos, 'diseno': ficha.get('diseno', 'liso'), 'pantalon': tuple(ficha.get('pantalon') or dos),
         'medias': tuple(ficha.get('medias') or uno), 'guantes': portero, 'traje': False}
    if portero:
        r['uno'] = max(((250, 205, 30), (44, 168, 92), (236, 120, 34)), key=lambda c: identidad.distancia(c, uno))
        r.update(dos=(17, 17, 17), diseno='liso', pantalon=(17, 17, 17), medias=r['uno'])
    return r


ROPA_DT = {'uno': TRAJE, 'dos': PAPEL, 'diseno': 'liso', 'pantalon': TRAJE, 'medias': TRAJE, 'guantes': False, 'traje': True}


def persona(jugador: Any = None, club: Any = None, salto: int = 0, traje: bool = False) -> Persona:
    """La Persona de un jugador (objeto o dict con id, nombre, dorsal, pos) y su club (Equipo, dict o nombre)."""
    j = jugador if not isinstance(jugador, dict) else SimpleNamespace(
        id=jugador.get('id') or 0, nombre_completo=str(jugador.get('nombre') or ''), dorsal=jugador.get('dorsal') or '',
        posicion=jugador.get('pos') or '')
    nombre = str(getattr(j, 'nombre_completo', '') or '')
    if j is None:
        j = SimpleNamespace(id=0, nombre_completo=f"{getattr(club, 'nombre', club)}", dorsal='', posicion='')
    ficha = club if isinstance(club, dict) and 'principal' in club else identidad.de(club if club is not None else '')
    rasgos = P.rasgos(j, salto)
    ropa = dict(ROPA_DT) if traje else ropa_de(ficha, getattr(j, 'posicion', '') == 'POR')
    numero = '' if traje else (getattr(j, 'dorsal', 0) or ficha.get('dorsal') or '')
    nom_club = str((club.get('nombre') if isinstance(club, dict) else getattr(club, 'nombre', club)) or '')
    return Persona(rasgos, ropa, numero, nombre, nom_club, (tuple(rasgos.values()), tuple(map(str, ropa.values())), numero))


def comparsa(modelo: Persona, n: int) -> Persona:
    """Un compañero sin nombre: la misma camiseta, otra cara y otro número."""
    r = P.rasgos(SimpleNamespace(id=f"{modelo.club}-{n}"))
    if r['pelo'] == modelo.rasgos['pelo']:
        r['pelo'] = (r['pelo'] + 5) % len(P.PEINADOS)
    ropa = modelo.ropa
    if ropa.get('guantes') or ropa.get('traje'):
        ropa = dict(ropa_de(identidad.de(modelo.club)))
    numero = next(x for x in (2 + (n * 7 + i) % 22 for i in range(30)) if str(x) != str(modelo.numero))
    return Persona(r, ropa, numero, '', modelo.club, ('c', n) + modelo.clave)


# ════════════════════════════════════════════════════════════ poses (cadera en 0, 0; mira a la derecha)
# mano y pie: (x, y); codo / rodilla: hacia qué lado dobla (1 o -1); punta: ángulo del botín; mano abierta 'a' o puño 'p'
def _pose(**k) -> dict:
    base = dict(cuello=(0, -116), cabeza=0, m1=(-54, -8), c1=1, m2=(54, -10), c2=-1, p1=(-24, 158), r1=-1, p2=(28, 156),
                r2=-1, t1=0, t2=0, mano1='p', mano2='p', delante2=False, detras1=False, boca=0, giro=0)
    base.update(k)
    return base


POSES = {
    'parado': _pose(),
    'jarra': _pose(m1=(-32, -8), m2=(34, -10), delante2=False),
    'cruzado': _pose(m1=(26, -62), c1=1, m2=(-24, -52), c2=-1, delante2=True),
    'corre': _pose(cuello=(26, -112), cabeza=6, m1=(-40, -34), c1=1, m2=(92, -86), c2=1, p1=(-96, 98), r1=-1, p2=(62, 132), r2=-1,
                   t1=62, t2=-14),
    'remate': _pose(cuello=(-24, -112), cabeza=4, m1=(-126, -128), c1=-1, m2=(74, -40), c2=-1, p1=(-34, 158), r1=-1,
                    p2=(136, 72), r2=-1, t2=-34, mano1='a', mano2='a', boca=1),
    'festejo': _pose(cuello=(4, -116), m1=(-84, -196), c1=-1, m2=(90, -198), c2=1, p1=(-34, 154), p2=(38, 152), boca=1, mano1='a',
                     mano2='a', delante2=False),
    'puno': _pose(cuello=(6, -115), m1=(-46, -20), c1=1, m2=(66, -206), c2=1, p1=(-38, 154), p2=(40, 150), boca=1),
    'salto': _pose(cuello=(10, -114), m1=(-86, -52), c1=1, m2=(56, -212), c2=1, p1=(-62, 120), r1=-1, p2=(50, 96), r2=-1, t1=54,
                   t2=20, boca=1, mano1='a'),
    'rodillas': _pose(cuello=(-8, -114), cabeza=-10, m1=(-120, -150), c1=-1, m2=(112, -152), c2=1, p1=(-92, 78), r1=-1, p2=(-44, 86),
                      r2=-1, t1=150, t2=150, mano1='a', mano2='a', boca=1),
    'lamento': _pose(cuello=(8, -112), cabeza=14, m1=(-22, -166), c1=-1, m2=(46, -166), c2=1, mano1='a', mano2='a', delante2=True,
                     p1=(-24, 158), p2=(30, 154)),
    'alza': _pose(cuello=(0, -116), cabeza=-6, m1=(-30, -212), c1=-1, m2=(34, -212), c2=1, boca=1, p1=(-36, 156), p2=(38, 154),
                  mano1='a', mano2='a', detras1=True),
    'senala': _pose(cuello=(6, -115), m1=(-34, -8), c1=1, m2=(146, -118), c2=-1, boca=1, delante2=True, p1=(-32, 157), p2=(34, 156)),
    'grita': _pose(cuello=(14, -113), cabeza=4, m1=(-84, -148), c1=-1, m2=(112, -150), c2=1, boca=1, mano1='a', mano2='a',
                   p1=(-34, 156), p2=(34, 156)),
    'camina': _pose(cuello=(3, -116), m1=(-52, -10), c1=1, m2=(56, -14), c2=-1, p1=(-36, 156), p2=(34, 146)),
    'vuelo': _pose(cuello=(0, -118), cabeza=-12, m1=(-26, -218), c1=1, m2=(30, -222), c2=-1, p1=(-30, 150), p2=(44, 128), t1=60, t2=60,
                   mano1='a', mano2='a', boca=1, detras1=True),
    'chilena': _pose(cuello=(-6, -114), cabeza=12, m1=(-110, -92), c1=-1, m2=(104, -96), c2=1, p1=(26, 132), r1=-1, p2=(86, 128),
                     r2=-1, t1=10, t2=-40, mano1='a', mano2='a', boca=1),
    'barrida': _pose(cuello=(-64, -92), cabeza=10, m1=(-128, 26), c1=-1, m2=(22, -96), c2=1, p1=(108, 34), r1=-1, p2=(158, 8), r2=-1,
                     t1=8, t2=-14, mano1='a', mano2='a'),
    'domina': _pose(cuello=(-8, -114), cabeza=18, m1=(-96, -62), c1=1, m2=(88, -66), c2=-1, p1=(-28, 158), p2=(72, 92), r2=-1, t2=-26,
                    mano1='a', mano2='a'),
    'sentado': _pose(cuello=(6, -114), cabeza=10, m1=(26, -10), c1=1, m2=(70, -14), c2=-1, p1=(62, 84), r1=-1, p2=(104, 80), r2=-1),
    'abrazo': _pose(cuello=(8, -114), m1=(-26, -10), c1=1, m2=(112, -92), c2=-1, boca=1, p1=(-34, 156), p2=(30, 156), delante2=False),
    'bajo_brazo': _pose(m1=(-46, -30), c1=1, m2=(48, -8), p1=(-24, 158), p2=(28, 156)),
    'muestra': _pose(cuello=(0, -116), m1=(-34, -46), c1=1, m2=(38, -46), c2=-1, delante2=True),
}


def _doblar(a, b, l1, l2, lado) -> tuple:
    """(articulación, punta): la del medio de un miembro que va de `a` a `b`; si no alcanza, se estira hasta donde da."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1
    tope = (l1 + l2) * .995
    if d > tope:
        b, d = (a[0] + dx / d * tope, a[1] + dy / d * tope), tope
        dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(d, abs(l1 - l2) + 1, 12)
    u = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0, l1 * l1 - u * u)) * lado
    return (a[0] + dx / d * u - dy / d * h, a[1] + dy / d * u + dx / d * h), b


def _hacia(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


# ════════════════════════════════════════════════════════════ partes
def _mano(c, codo, mano, tipo: str, piel: int, guante: bool) -> None:
    giro = math.degrees(math.atan2(mano[1] - codo[1], mano[0] - codo[0])) - 90
    color, z = (PAPEL, 1.45) if guante else (piel, 1.0)
    with c.en(*mano, giro, z):
        if tipo == 'a':
            for a, largo in ((-34, 19), (-12, 23), (10, 23), (32, 20)):
                s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
                c.tubo([(s * 7, 6 + k * 3), (s * largo, 6 + k * largo)], [3.9, 3.3], color, 4)
            c.tubo([(-6, 2), (-17, 9)], [4, 3.4], color, 4)
            c.tubo([(0, -2), (0, 9)], [8, 9], color, 4)
            c.tubo([(0, 0), (0, 8)], [7, 8], color, 0)
        else:
            c.forma([(-9, -5), (-11, 5), (-7, 14), (3, 16), (11, 11), (11, 0), (7, -6)], color, 4.5)
            c.plumas([[(-5, 6), (-4, 11), (-5, 15)], [(1, 6), (2, 11), (1, 16)], [(6, 5), (8, 10), (7, 14)]], 2)


def _brazo(c, p: Persona, hombro, mano, lado, tipo) -> None:
    codo, mano = _doblar(hombro, mano, BRAZO, ANTEBRAZO, lado)
    piel, ropa = P.PIELES[p.rasgos['piel']], p.ropa
    manga = ropa['dos'] if ropa['diseno'] == 'mangas' else ropa['uno']
    if ropa['traje'] or ropa['guantes']:
        _mano(c, codo, mano, tipo, piel, ropa['guantes'])
        c.tubo([codo, _hacia(codo, mano, .93)], [11, 9], PAPEL, 5)
        c.tubo([hombro, codo, _hacia(codo, mano, .84)], [17, 13.5, 10.5], manga, 5)
        borde = 150 if sum(_gris(manga)) < 300 else TINTA
        c.plumas([[_hacia(hombro, codo, .7), _hacia(codo, mano, .05)]], 2.5, borde)
    else:
        c.tubo([hombro, codo, mano], [13, 10.5, 7.5], piel, 5)
        _mano(c, codo, mano, tipo, piel, False)
        c.tubo([codo, _hacia(codo, mano, .9)], [9.5, 7], piel, 0)
        c.tubo([hombro, _hacia(hombro, codo, .66)], [17.5, 16.5], manga, 5)
        a, b = _hacia(hombro, codo, .12), _hacia(hombro, codo, .6)
        c.pincel([a, _hacia(a, b, .5), b], 3, 190 if sum(_gris(manga)) < 300 else TINTA)


def _botin(c, tobillo, punta: float, traje: bool) -> None:
    with c.en(*tobillo, punta):
        color = 30 if traje else PAPEL
        if not traje:
            for x in (-9, 2, 15, 27):
                c.caja(x - 2.5, 14, 5, 6, TINTA)
        c.forma([(-13, -8), (-15, 6), (-14, 15, 1), (37, 15, 1), (38, 6), (24, -1), (11, -9)], color, 5)
        if not traje:
            c.forma([(23, 0), (36, 5), (37, 14, 1), (22, 14, 1)], TINTA, 0)
            c.plumas([[(6, -4), (11, 1), (17, 1)], [(1, -2), (6, 5), (13, 5)]], 2.6)


def _pierna(c, p: Persona, cadera, pie, lado, punta) -> None:
    rod, pie = _doblar(cadera, pie, MUSLO, CANILLA, lado)
    piel, ropa = P.PIELES[p.rasgos['piel']], p.ropa
    _botin(c, pie, punta, ropa['traje'])
    if ropa['traje']:
        c.tubo([cadera, rod, _hacia(rod, pie, .95)], [21, 16, 12.5], ropa['pantalon'], 5)
        c.plumas([[_hacia(cadera, rod, .55), rod, _hacia(rod, pie, .6)]], 2.6, 150)
        return
    c.tubo([cadera, rod, pie], [20, 14, 9], piel, 5)
    c.pincel([_hacia(rod, pie, -.05), (rod[0] + 6, rod[1] + 5), _hacia(rod, pie, .16)], 3)
    c.tubo([_hacia(rod, pie, .3), _hacia(rod, pie, .55), pie], [13.5, 13, 9.5], ropa['medias'], 5)
    (ax, ay), (bx, by) = _hacia(rod, pie, .3), _hacia(rod, pie, .42)
    dx, dy = (bx - ax) / CANILLA / .12, (by - ay) / CANILLA / .12
    c.mancha([(ax - dy * 14, ay + dx * 14), (bx - dy * 14, by + dx * 14), (bx + dy * 14, by - dx * 14), (ax + dy * 14, ay - dx * 14)],
             ropa['dos'], 3.5)
    c.tubo([cadera, _hacia(cadera, rod, .6)], [23, 25], ropa['pantalon'], 5)
    c.plumas([[_hacia(cadera, rod, .15), _hacia(cadera, rod, .4), _hacia(cadera, rod, .62)]], 3,
             190 if sum(_gris(ropa['pantalon'])) < 300 else TINTA)


def _diseno(c, ropa: dict) -> None:
    """El dibujo de la camiseta, recortado al torso (marco del torso: cuello en y = -116)."""
    dos, d = ropa['dos'], ropa['diseno']
    if d == 'rayas':
        for x in (-44, -15, 14, 43):
            c.caja(x - 7, -125, 14, 145, dos)
    elif d == 'franjas':
        for y in (-88, -48, -8):
            c.caja(-60, y, 120, 20, dos)
    elif d == 'banda':
        c.mancha([(-52, -118), (-22, -118), (52, 6), (18, 14)], dos, 0)
    elif d == 'franja':
        c.caja(-60, -72, 120, 34, dos)
    elif d == 'mitades':
        c.caja(0, -125, 70, 145, dos)
    elif d == 'ajedrez':
        for i in range(5):
            for k in range(6):
                if (i + k) % 2:
                    c.caja(-55 + i * 22, -120 + k * 22, 22, 22, dos)


def _diseno_plano(c, ropa: dict) -> None:
    """El mismo dibujo en una camiseta extendida (centro del pecho en 0, 20)."""
    with c.en(0, 84, 0, 1.05):
        _diseno(c, ropa)


def _color_numero(ropa: dict) -> tuple:
    """(color, borde) del dorsal: el que más se despega de la camiseta."""
    fondos = [ropa['uno']] + ([ropa['dos']] if ropa['diseno'] not in ('liso', 'mangas') else [])
    cands = [(17, 17, 17), PAPEL] + ([ropa['dos']] if len(fondos) == 1 else [])
    col = max(cands, key=lambda x: min(identidad.contraste(x, f) for f in fondos) * (1.3 if x == ropa['dos'] else 1))
    return col, (PAPEL if sum(col) < 380 else (17, 17, 17))


def _dorsal(c, p: Persona, x, y, alto) -> None:
    if p.numero in ('', None, 0):
        return
    col, borde = _color_numero(p.ropa)
    lleno = p.ropa['diseno'] not in ('liso', 'mangas')
    f = M.fuente(72, 'titulo')
    t = str(p.numero)
    w, h = f.size(t)
    s = pygame.Surface((w + 12, h), pygame.SRCALPHA)
    if lleno:
        orla = f.render(t, True, borde)
        for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (-4, 4), (4, -4)):
            s.blit(orla, (6 + dx, dy))
    s.blit(f.render(t, True, col), (6, 0))
    c.estampar(s, x, y, alto)


def _torso(c, p: Persona, detras: bool, anchura: float = 1.0) -> None:
    ropa, oscura = p.ropa, sum(p.ropa['uno']) < 300
    a = anchura
    pts = [(-15, -118, 1), (-40 * a, -110), (-46 * a, -92), (-39 * a, -58), (-32 * a, -20), (-34 * a, 10, 1), (34 * a, 10, 1),
           (31 * a, -22), (38 * a, -60), (45 * a, -92), (39 * a, -110), (15, -118, 1)]

    def dentro():
        _diseno(c, ropa)
        c.forma([(-60, -110), (-32, -96), (-22, -40), (-26, 20), (-60, 20)], TRAMA, 0)
        c.forma([(-60, -70), (-38, -56), (-30, 0), (-34, 20), (-60, 20)], tuple(int(v * .5) for v in ropa['uno']), 0)
        c.plumas([[(28, -8), (12, -2), (-6, -4)], [(30, -24), (18, -18), (8, -18)], [(-26, -84), (-18, -74), (-14, -60)],
                  [(30, -86), (24, -74), (22, -62)]], 3, 190 if oscura else TINTA)
    c.forma(pts, ropa['uno'], 6, dentro)
    if ropa['traje']:
        if not detras:
            c.mancha([(-12, -119), (14, -119), (8, -58)], PAPEL, 3)
            c.mancha([(0, -112), (7, -112), (9, -72), (5, -62), (1, -72)], TINTA, 0)
            c.mancha([(-15, -120), (-24, -98), (-14, -92), (6, -54), (-6, -112)], (24, 24, 24), 3)
            c.mancha([(17, -120), (27, -98), (18, -92), (9, -54), (12, -112)], (24, 24, 24), 3)
            c.plumas([[(8, -52), (7, -24), (9, 6)], [(-24, -98), (-14, -92), (6, -54)], [(27, -98), (18, -92), (9, -54)]], 2.6, 150)
        else:
            c.plumas([[(0, -20), (1, -6), (0, 8)], [(-20, -104), (0, -98), (20, -104)]], 3, 150)
        return
    if detras:
        c.forma([(-17, -119, 1), (0, -112), (17, -119, 1), (18, -110), (0, -104), (-18, -110)], ropa['dos'], 3.5)
        _dorsal(c, p, 0, -52, 74)
        if p.nombre:
            c.texto(p.nombre.split()[-1].upper()[:11], 6, -90, 19, _color_numero(ropa)[0], 40, 'negrita')
    else:
        c.forma([(-17, -120, 1), (2, -100), (18, -120, 1), (22, -112, 1), (3, -90), (-22, -112, 1)], ropa['dos'], 3.5)
        _dorsal(c, p, 4, -56, 50)


def _boca_abierta(c) -> None:
    c.forma([(0, 50, 1), (24, 45), (54, 46, 1), (50, 72), (30, 86), (8, 76)], TINTA, 4, lambda: (
        c.forma([(-2, 40), (58, 38), (54, 56), (4, 59)], 255, 0), c.forma([(12, 88), (30, 70), (48, 84)], 150, 0)))


def cabeza(c, p: Persona, boca: int = 0) -> None:
    """La cara de personajes.py en su propio marco (centro en 0, 0; unos 200 de alto)."""
    r = p.rasgos
    delante, atras = P.PEINADOS[r['pelo']]
    if atras:
        atras(c)
    P._cara(c, r)
    P._barba(c, P.BARBAS[r['barba']])
    _boca_abierta(c) if boca == 1 else P._boca(c, 'sonrisa' if boca == 2 else P.BOCAS[r['boca']])
    delante(c)


TONO_PELO = [76, 210, 235, 40, 143, 24, 45, 24, 40, 24, 90, 34]


def _nuca(c, p: Persona) -> None:
    piel, pelo = P.PIELES[p.rasgos['piel']], TONO_PELO[p.rasgos['pelo'] % len(TONO_PELO)]
    for s in (-1, 1):
        c.forma([(s * 56, -14), (s * 72, -20), (s * 72, 10), (s * 56, 22)], piel, 5)
    c.forma([(-58, -40), (-60, 20), (-40, 76), (0, 92), (40, 76), (60, 20), (58, -40), (0, -90)], piel, 6)
    c.forma([(-62, 20), (-66, -40), (-40, -100), (0, -114), (44, -100), (68, -40), (62, 20), (44, 60, 1), (20, 52), (0, 62, 1),
             (-22, 52), (-44, 60, 1)], pelo, 6, lambda: c.forma([(-80, -110), (-34, -90), (-30, 0), (-40, 80), (-90, 60)], TRAMA, 0))
    linea = 210 if pelo < 120 else TINTA
    c.plumas([[(0, -100), (-20, -40), (-16, 40)], [(8, -100), (26, -30), (22, 40)], [(-14, -100), (-46, -40), (-42, 30)],
              [(20, -96), (50, -40), (46, 30)]], 4.5, linea)


# ════════════════════════════════════════════════════════════ figura entera
def _filo(c, s: pygame.Surface, caja, ancho: float, color=PAPEL) -> None:
    """Pega `s` con un filo de papel alrededor, para que se despegue del fondo."""
    r = max(1, round(ancho * c.k))
    silueta = pygame.mask.from_surface(s, 60).to_surface(setcolor=(*_gris(color), 255), unsetcolor=(0, 0, 0, 0))
    for i in range(12):
        a = i * math.pi / 6
        c.s.blit(silueta, (caja.x + round(math.cos(a) * r), caja.y + round(math.sin(a) * r)))
    c.s.blit(s, caja.topleft)


def cuerpo(c, x: float, y: float, escala: float, p: Persona, pose: Any = 'parado', espejo: bool = False, giro: float = 0,
           de_espaldas: bool = False, filo: float = 5, sostiene=None, anchura: float = 1.0, **cambios) -> dict:
    """La figura entera con la cadera en (x, y). `sostiene(c, manos)` dibuja entre los brazos y la cabeza. Devuelve
    las manos, los pies y la cabeza en coordenadas de la escena."""
    q = dict(POSES[pose] if isinstance(pose, str) else pose, **cambios)
    giro = giro + q['giro']
    with c.en(x, y, giro, escala, espejo):
        alcance = [(sx, sy) for sx in (-250, 250) for sy in (-300, 250)]
        caja = c._caja(c._px(alcance))
        if caja.w < 2 or caja.h < 2:
            return {}
        nx, ny = q['cuello']
        eje = math.degrees(math.atan2(nx, -ny))
        s_, k_ = math.sin(math.radians(eje)), math.cos(math.radians(eje))
        largo = math.hypot(nx, ny) / 116

        def t(u, v):                              # del marco del torso al de la figura
            return u * k_ - v * s_ * largo, u * s_ + v * k_ * largo
        h1, h2 = t(-35 * anchura, -99), t(34 * anchura, -99)
        cabeza_en = t(1, -166)
        with c._capa(caja) as s:
            _pierna(c, p, (15, 0), q['p2'], q['r2'], q['t2'])
            if not q['delante2']:
                _brazo(c, p, h2, q['m2'], q['c2'], q['mano2'])
            if q['detras1']:
                _brazo(c, p, h1, q['m1'], q['c1'], q['mano1'])
            _pierna(c, p, (-15, 0), q['p1'], q['r1'], q['t1'])
            c.tubo([(-14, 0), (14, 0)], [22, 22], p.ropa['pantalon'], 0)      # une las dos piernas del pantalón
            piel = P.PIELES[p.rasgos['piel']]
            with c.en(0, 0, eje):
                with c.en(0, -116 * (largo - 1), 0):
                    c.forma([(-13, -142), (-14, -118), (-18, -108), (0, -100), (18, -108), (14, -118), (13, -142)], piel, 4.5)
                    _torso(c, p, de_espaldas, anchura)
                    if not de_espaldas:
                        c.forma([(-12, -136), (-13, -119), (2, -103), (14, -119), (13, -136)], piel, 0)
                        c.forma([(-12, -130), (14, -128), (12, -116), (-10, -112)], TINTA, 0)
            if de_espaldas and sostiene:
                sostiene(c, q)
            with c.en(*cabeza_en, eje * .5 + q['cabeza'], ESCALA_CABEZA):
                _nuca(c, p) if de_espaldas else cabeza(c, p, q['boca'])
            if not de_espaldas and sostiene:
                sostiene(c, q)
            if q['delante2']:
                _brazo(c, p, h2, q['m2'], q['c2'], q['mano2'])
            if not q['detras1']:
                _brazo(c, p, h1, q['m1'], q['c1'], q['mano1'])
        _filo(c, s, caja, filo) if filo else c.s.blit(s, caja.topleft)
    ang, ex = math.radians(giro), -1 if espejo else 1

    def afuera(v):
        u, w = v[0] * ex * escala, v[1] * escala
        return x + u * math.cos(ang) - w * math.sin(ang), y + u * math.sin(ang) + w * math.cos(ang)
    return {'m1': afuera(q['m1']), 'm2': afuera(q['m2']), 'p1': afuera(q['p1']), 'p2': afuera(q['p2']), 'cabeza': afuera(cabeza_en)}


def busto(c, x: float, y: float, escala: float, p: Persona, espejo: bool = False, giro: float = 0, boca: int = 0,
          filo: float = 6) -> None:
    """Medio cuerpo grande: (x, y) es el centro de la cara."""
    ropa = p.ropa
    camiseta = (ropa['uno'], ropa['dos'], DISENO_BUSTO.get(ropa['diseno'], ropa['diseno']))
    with c.en(x, y, giro, escala, espejo):
        caja = c._caja(c._px([(sx, sy) for sx in (-215, 215) for sy in (-150, 330)]))
        if caja.w < 2 or caja.h < 2:
            return
        with c._capa(caja) as s:
            if P.PEINADOS[p.rasgos['pelo']][1]:
                P.PEINADOS[p.rasgos['pelo']][1](c)
            P._torso(c, camiseta, P.PIELES[p.rasgos['piel']])
            if ropa['traje']:
                c.mancha([(-50, 122), (2, 178), (56, 122), (40, 330), (-20, 330)], PAPEL, 5)
                c.mancha([(-12, 176), (16, 176), (22, 330), (-18, 330)], TINTA, 0)
                c.mancha([(-56, 120), (-110, 172), (-70, 200), (-14, 330), (-40, 180)], (24, 24, 24), 5)
                c.mancha([(60, 120), (112, 172), (76, 200), (26, 330), (46, 180)], (24, 24, 24), 5)
            else:
                _dorsal(c, p, 74, 232, 92)
            cabeza(c, p, boca)
        _filo(c, s, caja, filo / max(.2, escala)) if filo else c.s.blit(s, caja.topleft)


# ════════════════════════════════════════════════════════════ utilería
def balon(c, x: float, y: float, r: float, giro: float = 0, color=PAPEL) -> None:
    with c.en(x, y, giro, r / 50):
        def parches():
            for i in range(5):
                a = math.radians(i * 72 - 90)
                cx, cy = math.cos(a) * 46, math.sin(a) * 46
                c.mancha([(cx + math.cos(a + j * 1.2566) * 17, cy + math.sin(a + j * 1.2566) * 17) for j in range(5)], TINTA, 0)
                c.linea((math.cos(a) * 16, math.sin(a) * 16), (math.cos(a) * 32, math.sin(a) * 32), 3)
            c.mancha([(math.cos(math.radians(j * 72 - 90)) * 17, math.sin(math.radians(j * 72 - 90)) * 17) for j in range(5)],
                     TINTA, 0)
            c.forma([(-52, 6), (-20, 34), (24, 40), (54, 14), (40, 60), (-40, 60)], TRAMA, 0)
        c.elipse(0, 0, 50, 50, color, 0)
        c.mancha([(50 * math.cos(i * math.pi / 14), 50 * math.sin(i * math.pi / 14)) for i in range(28)], color, 6, parches)


def copa(c, x: float, y: float, escala: float = 1, giro: float = 0) -> None:
    """Trofeo de unos 150 de alto; (x, y) es el centro de la base."""
    with c.en(x, y, giro, escala):
        for s in (-1, 1):
            c.pincel([(s * 38, -132), (s * 72, -134), (s * 70, -96), (s * 30, -78)], 17, TINTA)
            c.pincel([(s * 40, -130), (s * 66, -130), (s * 64, -100), (s * 32, -82)], 8, PAPEL)
        c.forma([(-46, -150, 1), (46, -150, 1), (42, -106), (18, -72), (8, -52, 1), (-8, -52, 1), (-18, -72), (-42, -106)], PAPEL, 7,
                lambda: (c.forma([(-50, -160), (-26, -150), (-24, -100), (-4, -60), (-40, -50)], TRAMA, 0),
                         c.forma([(20, -160), (34, -160), (28, -104), (10, -72), (18, -110)], TINTA, 0)))
        c.elipse(0, -150, 46, 9, 200, 5)
        c.mancha([(-8, -54), (8, -54), (12, -26), (-12, -26)], PAPEL, 5)
        c.mancha([(-30, -28), (30, -28), (36, 0), (-36, 0)], (24, 24, 24), 5)
        c.caja(-18, -20, 36, 9, PAPEL)


def balon_oro(c, x: float, y: float, escala: float = 1) -> None:
    """Balón dorado (en tinta) sobre su pedestal; (x, y) es la base."""
    with c.en(x, y, 0, escala):
        c.mancha([(-40, -34), (40, -34), (54, 0), (-54, 0)], (24, 24, 24), 5)
        c.mancha([(-22, -58), (22, -58), (30, -34), (-30, -34)], 200, 5)
        balon(c, 0, -104, 50, 12)
        c.pincel([(-30, -124), (-22, -138), (-8, -144)], 8, PAPEL)


def medalla(c, x: float, y: float, escala: float = 1, t: str = "1") -> None:
    with c.en(x, y, 0, escala):
        c.mancha([(-26, -110), (-6, -110), (14, -26), (-8, -20)], (24, 24, 24), 4)
        c.mancha([(26, -110), (6, -110), (-14, -26), (8, -20)], PAPEL, 4)
        c.elipse(0, 8, 38, 38, PAPEL, 7)
        c.elipse(0, 8, 28, 28, 215, 3)
        c.texto(t, 0, 12, 46, TINTA)


def escudo(c, x: float, y: float, alto: float, uno, dos, letra: str = '', club: Any = None) -> None:
    """El escudo del club; sin `club`, una insignia sencilla con los dos colores."""
    if club is not None:
        from alpha_football.ui import escudos
        c.estampar(escudos.insignia(club, round(alto * 1.08 * c.k), uno, dos), x, y, alto * 1.08)
        return
    with c.en(x, y, 0, alto / 100):
        c.forma([(-42, -46, 1), (0, -50), (42, -46, 1), (42, 6), (0, 52, 1), (-42, 6)], uno, 7,
                lambda: c.mancha([(0, -60), (60, -60), (60, 60), (0, 60)], dos, 0))
        if letra:
            c.elipse(0, -4, 23, 23, PAPEL, 4)
            c.texto(letra, 0, 0, 36, TINTA, 38)


def estrella(c, x: float, y: float, r: float, color=PAPEL, w: float = 6, giro: float = 0) -> None:
    c.mancha([(x + math.sin(math.radians(giro) + i * math.pi / 5) * r * (1 if i % 2 == 0 else .44),
               y - math.cos(math.radians(giro) + i * math.pi / 5) * r * (1 if i % 2 == 0 else .44)) for i in range(10)], color, w)


def bandera(c, x: float, y: float, largo: float, uno, dos, giro: float = 0, onda: float = 1) -> None:
    """Asta desde (x, y) hacia arriba con la tela al viento."""
    with c.en(x, y, giro, largo / 200):
        c.caja(-4, -200, 8, 200, (24, 24, 24))
        arriba = [(4, -198, 1), (40, -210 * onda), (84, -186), (130, -200, 1)]
        abajo = [(124, -110, 1), (82, -96), (40, -120), (4, -106, 1)]
        c.forma(arriba + abajo, uno, 6, lambda: (
            c.forma([(0, -168), (42, -180), (84, -156), (140, -170), (140, -138), (84, -124), (42, -148), (0, -136)], dos, 0),
            c.forma([(30, -220), (56, -200), (52, -90), (28, -90)], TRAMA, 0)))


def bufanda(c, x: float, y: float, ancho: float, uno, dos) -> None:
    c.forma([(x - ancho / 2, y - 12, 1), (x, y + 4), (x + ancho / 2, y - 12, 1), (x + ancho / 2, y + 12, 1), (x, y + 28),
             (x - ancho / 2, y + 12, 1)], uno, 5, lambda: [
        c.caja(x - ancho / 2 + i * ancho / 4, y - 40, ancho / 8, 90, dos) for i in range(4)])


def hincha(c, x: float, y: float, escala: float, uno, dos, n: int, brazos: bool = True, detras: bool = False) -> None:
    """Un hincha de medio cuerpo, sencillo: la tribuna se hace con muchos."""
    az = random.Random(n)
    piel = az.choice(P.PIELES)
    with c.en(x, y, az.uniform(-6, 6), escala, az.random() < .5):
        if brazos:
            for s in (-1, 1):
                alto = az.uniform(74, 122)
                mano = (s * az.uniform(26, 52), -alto)
                c.tubo([(s * 28, 4), (s * 42, -34), mano], [9, 8, 6.5], piel, 6)
                c.elipse(mano[0], mano[1] - 4, 9, 10, piel, 5)
                c.tubo([(s * 28, 6), (s * 38, -18)], [11, 11], uno, 6)
        c.forma([(-36, 4), (-42, 40), (-42, 130, 1), (42, 130, 1), (42, 40), (36, 4), (0, -8)], uno, 7,
                lambda: (c.caja(-10, -20, 20, 160, dos) if n % 3 == 0 else None,
                         c.forma([(-50, 0), (-22, 20), (-24, 140), (-50, 140)], TRAMA, 0)))
        pelo = az.choice((30, 90, 210, 24))
        c.elipse(0, -26, 23, 27, pelo if detras else piel, 6)
        if detras:
            return
        c.forma([(-24, -28, 1), (-24, -50), (0, -58), (24, -50), (24, -28, 1), (14, -40), (-12, -40)], pelo, 4)
        c.elipse(-8, -26, 3, 4, TINTA)
        c.elipse(9, -26, 3, 4, TINTA)
        c.elipse(1, -10, 9, 7 if az.random() < .75 else 2.5, TINTA)
