# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — FIGURAS DE TINTA (cuerpo entero, espalda, busto y utilería)
Lo que usan las láminas de las noticias (laminas.py) y las páginas de fin de temporada. La cara sale de
personajes.py (la misma persona, la misma cara) y la ropa de identidad.py.

- Lienzo: la pluma de personajes.py con giro, escala y espejo (`with c.en(...)`).
- Persona: quién sale (rasgos, ropa, dorsal); `persona(datos)` la arma con los datos guardados en la noticia.
- cuerpo(c, x, y, escala, persona, pose): una figura entera con filo de papel; (x, y) es la cadera y el piso queda
  PISO unidades más abajo. La espalda, con `de_espaldas=True`.
- busto(...), y balon, copa, medalla, escudo...

Los huesos y las poses están en esqueleto.py y el cuerpo lo pinta muneco.py, el mismo de las viñetas del partido.
"""
from __future__ import annotations

import math
import random
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Optional

import pygame

from alpha_football import identidad
from alpha_football.ui import esqueleto as E
from alpha_football.ui import manga as M
from alpha_football.ui import muneco as Y
from alpha_football.ui import personajes as P
from alpha_football.ui.personajes import PAPEL, TINTA, TRAMA, _gris, _suave

ESCALA = .52                    # del esqueleto a las unidades de las láminas
PISO = 173
ANCHO_BUSTO = 300               # el torso del busto, sin las mangas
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


def persona(jugador: Any = None, club: Any = None, salto: int = 0, traje: bool = False, capitan: bool = False) -> Persona:
    """La Persona de un jugador (objeto o dict con id, nombre, dorsal, pos) y su club (Equipo, dict o nombre); con la cinta si es el
    `capitan` (o lo dice el dict)."""
    capitan = capitan or isinstance(jugador, dict) and bool(jugador.get('capitan'))
    j = jugador if not isinstance(jugador, dict) else SimpleNamespace(
        id=jugador.get('id') or 0, nombre_completo=str(jugador.get('nombre') or ''), dorsal=jugador.get('dorsal') or '',
        posicion=jugador.get('pos') or '', nacionalidad=jugador.get('pais') or '', edad=jugador.get('edad') or 0,
        cara=jugador.get('cara') or '')
    nombre = str(getattr(j, 'nombre_completo', '') or '')
    if j is None:
        j = SimpleNamespace(id=0, nombre_completo=f"{getattr(club, 'nombre', club)}", dorsal='', posicion='')
    ficha = club if isinstance(club, dict) and 'principal' in club else identidad.de(club if club is not None else '')
    rasgos = P.rasgos(j, salto)
    ropa = dict(ROPA_DT) if traje else ropa_de(ficha, getattr(j, 'posicion', '') == 'POR')
    if capitan and not traje:
        ropa = Y.con_brazalete(ropa)
    numero = '' if traje else (getattr(j, 'dorsal', 0) or ficha.get('dorsal') or '')
    nom_club = str((club.get('nombre') if isinstance(club, dict) else getattr(club, 'nombre', club)) or '')
    return Persona(rasgos, ropa, numero, nombre, nom_club, (tuple(rasgos.values()), tuple(map(str, ropa.values())), numero))


_edades = threading.local()


@contextmanager
def juveniles(si: bool = True):
    """Los compañeros sin nombre que se dibujen dentro son de la cantera: a ninguno le ha salido barba."""
    antes = getattr(_edades, 'juvenil', False)
    _edades.juvenil = bool(si)
    try:
        yield
    finally:
        _edades.juvenil = antes


def comparsa(modelo: Persona, n: int) -> Persona:
    """Un compañero sin nombre: la misma camiseta, otra cara y otro número."""
    yo = SimpleNamespace(id=f"{modelo.club}-{n}")
    r = next((x for x in (P.rasgos(yo, k) for k in range(9)) if x['pelo'] != modelo.rasgos['pelo']), P.rasgos(yo))
    joven = getattr(_edades, 'juvenil', False)
    if joven:
        r = {**r, 'barba': 'no', 'anos': 0}
    ropa = modelo.ropa
    if ropa.get('guantes') or ropa.get('traje'):
        ropa = dict(ropa_de(identidad.de(modelo.club)))
    if ropa.get('brazalete'):                                # la cinta es una sola
        ropa = {k: v for k, v in ropa.items() if k != 'brazalete'}
    numero = next(x for x in (2 + (n * 7 + i) % 22 for i in range(30)) if str(x) != str(modelo.numero))
    return Persona(r, ropa, numero, '', modelo.club, ('c', n, joven) + modelo.clave)


# ════════════════════════════════════════════════════════════ poses
def _en(pose: str, suelo=PISO, **cambios) -> dict:
    """Una pose de esqueleto.py con el piso a `suelo` de la cadera (None: la cadera queda donde se pide)."""
    return {**E.POSES[pose], 'suelo': suelo, **cambios}


POSES = {**{n: _en(n) for n in ('parado', 'abatido', 'cruzado', 'remate', 'puno', 'lamento', 'alza', 'senala', 'da_la_mano',
                                'camina', 'aleja', 'domina', 'muestra', 'escalon')},
         'jarra': _en('pose'), 'corre': _en('carrera'), 'festejo': _en('euforia'), 'grita': _en('brazos'),
         'salto': _en('salto', altura=50), 'rodillas': _en('rodillas', 106), 'sentado': _en('sentado', 112),
         'barrida': _en('barrida', 34), 'vuelo': _en('vuelo', None), 'chilena': _en('chilena', None),
         'a_hombros': _en('a_hombros', None)}


# ════════════════════════════════════════════════════════════ partes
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


def _numero(p: Persona) -> Optional[pygame.Surface]:
    """El dorsal en imagen (con orla si la camiseta tiene dibujo), o None."""
    if p.numero in ('', None, 0):
        return None
    col, borde = _color_numero(p.ropa)
    f, t = M.fuente(72, 'titulo'), str(p.numero)
    w, h = f.size(t)
    s = pygame.Surface((w + 12, h), pygame.SRCALPHA)
    if p.ropa['diseno'] not in ('liso', 'mangas'):
        orla = f.render(t, True, borde)
        for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (-4, 4), (4, -4)):
            s.blit(orla, (6 + dx, dy))
    s.blit(f.render(t, True, col), (6, 0))
    return s.subsurface(s.get_bounding_rect()).copy()


def _boca_abierta(c) -> None:
    c.forma([(0, 50, 1), (24, 45), (54, 46, 1), (50, 72), (30, 86), (8, 76)], TINTA, 4, lambda: (
        c.forma([(-2, 40), (58, 38), (54, 56), (4, 59)], 255, 0), c.forma([(12, 88), (30, 70), (48, 84)], 150, 0)))


def cabeza(c, p: Persona, boca: int = 0) -> None:
    """La cara de personajes.py en su propio marco (centro en 0, 0; unos 200 de alto)."""
    P.cabeza(c, p.rasgos, _boca_abierta if boca == 1 else 'sonrisa' if boca == 2 else None)


def _nuca(c, p: Persona) -> None:
    P.nuca(c, p.rasgos)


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
           de_espaldas: bool = False, filo: float = 5, sostiene=None, boca: Optional[int] = None, **cambios) -> dict:
    """La figura entera con la cadera en (x, y). `sostiene(c, manos)` dibuja lo que lleva: manos['m1'] y ['m2'] son las
    muñecas. `boca`: 0 la suya, 1 grita, 2 sonríe. Devuelve manos, pies y cabeza en coordenadas de la escena."""
    q = {**(POSES[pose] if isinstance(pose, str) else pose), **cambios}
    boca = (1 if q['bo'] > .25 else 0) if boca is None else boca
    talla = E.TALLAS.get(p.rasgos.get('talla'), 1.0)
    z, h = ESCALA * talla, E.esqueleto(q)
    alto = 0 if q.get('suelo') is None else q['suelo'] - h['piso'] * z          # los pies, siempre en el piso
    puntos = {'m1': 'mano1', 'm2': 'mano2', 'p1': 'pie1', 'p2': 'pie2', 'cabeza': 'cara'}
    sitio = {k: (h[n][0] * z, h[n][1] * z) for k, n in puntos.items()}
    with c.en(x, y, giro, escala, espejo):
        caja = c._caja(c._px([(sx, sy) for sx in (-300, 300) for sy in (-440 if sostiene else -340, 250)]))
        fuera = dict(zip(sitio, _afuera([(u, w + alto) for u, w in sitio.values()], x, y, giro, escala, espejo)))
        if caja.w < 2 or caja.h < 2:
            return {}
        nombre = p.nombre.split()[-1].upper()[:11] if de_espaldas and p.nombre else ''
        yo = Y.Persona(p.rasgos, p.ropa, _numero(p),
                       espalda=M.fuente(40, 'negrita').render(nombre, True, _color_numero(p.ropa)[0]) if nombre else None)
        with c._capa(caja) as s, c.en(0, alto):
            t = Y.Tinta((1, 1), c.m)
            t.s, t.o, t.trama, t.trazo = s, c.o, _loseta(c.paso), 1.3

            def testa(marco):
                antes = c.m
                c._poner(marco.m)
                _nuca(c, p) if de_espaldas else cabeza(c, p, boca)
                c._poner(antes)
            with t.con(0, 0, 0, z):
                Y.figura(t, yo, q, espejo=espejo, espalda=de_espaldas, testa=testa,
                         sostiene=(lambda _h: sostiene(c, sitio)) if sostiene else None)
        _filo(c, s, caja, filo) if filo else c.s.blit(s, caja.topleft)
    return fuera


def _afuera(puntos, x, y, giro, escala, espejo) -> list:
    k, s, ex = math.cos(math.radians(giro)), math.sin(math.radians(giro)), -1 if espejo else 1
    return [(x + (u * ex * k - w * s) * escala, y + (u * ex * s + w * k) * escala) for u, w in puntos]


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
            P.pelo_atras(c, p.rasgos)
            P._torso(c, camiseta, P.PIELES[p.rasgos['piel']])
            P.cuello_tatuado(c, p.rasgos)
            if ropa['traje']:
                c.mancha([(-50, 122), (2, 178), (56, 122), (40, 330), (-20, 330)], PAPEL, 5)
                c.mancha([(-12, 176), (16, 176), (22, 330), (-18, 330)], TINTA, 0)
                c.mancha([(-56, 120), (-110, 172), (-70, 200), (-14, 330), (-40, 180)], (24, 24, 24), 5)
                c.mancha([(60, 120), (112, 172), (76, 200), (26, 330), (46, 180)], (24, 24, 24), 5)
            else:
                n = _numero(p)
                if n is not None:                            # pequeño, del lado del corazón
                    c.estampar(n, 80, 226, Y.alto_dorsal(n, ANCHO_BUSTO))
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


_trofeo = threading.local()


@contextmanager
def trofeo_de(competicion: Optional[str]):
    """Las copas que se dibujen dentro son las de esa competición (ver copas.py)."""
    from alpha_football.ui import copas
    antes = getattr(_trofeo, 'cual', None)
    _trofeo.cual = competicion if competicion and copas.de_quien(competicion) else None
    try:
        yield
    finally:
        _trofeo.cual = antes


def copa(c, x: float, y: float, escala: float = 1, giro: float = 0) -> None:
    """Trofeo de unos 150 de alto; (x, y) es el centro de la base."""
    if getattr(_trofeo, 'cual', None):
        from alpha_football.ui import copas
        with c.en(x, y, giro, escala):
            alto = .62 * max(270, copas.alto_de(_trofeo.cual))
            c.estampar(copas.imagen(_trofeo.cual, max(24, min(900, round(alto * c.k))), True, max(1, round(4 * c.k))), 0, -alto / 2 + 4, alto)
        return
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
    """El escudo del club, sin letras; sin `club`, una insignia sencilla con los dos colores."""
    if club is not None:
        from alpha_football.ui import escudos
        c.estampar(escudos.insignia(club, round(alto * 1.08 * c.k), uno, dos, letras=False), x, y, alto * 1.08)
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
