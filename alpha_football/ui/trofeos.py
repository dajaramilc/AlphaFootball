# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — TROFEOS Y BANDERAS DE TINTA
Un trofeo propio por competición, dibujado con código: la orejona de Europa, la copa con pedestal de placas de
Sudamérica, el globo de la Intercontinental y la copa coronada de las ligas. Y la bandera de cada país en grises.

    trofeos.trofeo(screen, 'champions', centro, alto)      # a color (copas.py); `imagen` la da en grises
    trofeos.bandera(screen, 'premier', rect)
Se dibujan una vez por tamaño (M.capa).
"""
from __future__ import annotations

import math

import pygame

from alpha_football.ui import manga as M

DETALLE = 4                                   # se dibuja así de grande y se reduce: bordes suaves
CAJA_W, CAJA_H = 120, 160                     # lo que mide el dibujo de un trofeo
LUZ, PLATA, SOMBRA, OSCURO = (255, 255, 255), (222, 222, 222), (150, 150, 150), (62, 62, 62)
TROFEOS = ('champions', 'libertadores', 'intercontinental', 'liga')


# ════════════════════════════════════════════════════════════ pluma

def _curva(pts: list, cerrada: bool = False, pasos: int = 10) -> list:
    """Curva suave que pasa por `pts`."""
    n = len(pts)
    if n < 3:
        return pts
    p = lambda i: pts[i % n] if cerrada else pts[max(0, min(n - 1, i))]     # noqa: E731
    out = []
    for i in range(n if cerrada else n - 1):
        a, b, c, d = p(i - 1), p(i), p(i + 1), p(i + 2)
        for k in range(pasos):
            t = k / pasos
            out.append(tuple(.5 * (2 * b[e] + (c[e] - a[e]) * t + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t * t
                                   + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t ** 3) for e in (0, 1)))
    return out if cerrada else out + [pts[-1]]


class _Pluma:
    def __init__(self, w: int, h: int, escala: float):
        self.k = escala
        self.s = pygame.Surface((round(w * escala), round(h * escala)), pygame.SRCALPHA)

    def _p(self, pts):
        return [(round(x * self.k), round(y * self.k)) for x, y in pts]

    def forma(self, pts, relleno=LUZ, borde: float = 2.6):
        q = self._p(pts)
        if relleno is not None:
            pygame.draw.polygon(self.s, relleno, q)
        if borde:
            self.trazo(pts + [pts[0]], borde)

    def trazo(self, pts, grosor: float = 2.6, color=M.TINTA):
        q, g = self._p(pts), max(1, round(grosor * self.k))
        for a, b in zip(q, q[1:]):
            pygame.draw.line(self.s, color, a, b, g)
        for a in q:
            pygame.draw.circle(self.s, color, a, g // 2)

    def circulo(self, x, y, r, relleno=LUZ, borde: float = 2.6):
        c = (round(x * self.k), round(y * self.k))
        if borde:
            pygame.draw.circle(self.s, M.TINTA, c, round((r + borde / 2) * self.k))
            r -= borde / 2
        pygame.draw.circle(self.s, relleno, c, round(r * self.k))

    def torno(self, perfil: list, borde: float = 2.8, brillo: bool = True, base=PLATA, recto: bool = False):
        """Una pieza de revolución: `perfil` son sus radios [(y, radio)] de arriba abajo, con luz a la izquierda
        y sombra a la derecha."""
        lado = [(r, y) for y, r in perfil]
        lado = lado if recto else _curva(lado)
        cx = CAJA_W / 2

        def franja(a, b):
            return [(cx + r * a, y) for r, y in lado] + [(cx + r * b, y) for r, y in reversed(lado)]
        self.forma(franja(-1, 1), base, 0)
        if brillo:
            self.forma(franja(-.72, -.3), LUZ, 0)
            self.forma(franja(.34, 1), SOMBRA, 0)
            self.forma(franja(.74, 1), OSCURO, 0)
            self.forma(franja(.88, .95), SOMBRA, 0)
        self.trazo(franja(-1, 1) + franja(-1, 1)[:1], borde)

    def asa(self, pts, grosor: float, relleno=LUZ, borde: float = 2.4):
        """Un tubo curvo y su espejo."""
        for d in (-1, 1):
            c = _curva([(CAJA_W / 2 + d * x, y) for x, y in pts])
            self.trazo(c, grosor + borde * 2)
            self.trazo(c, grosor, relleno if d < 0 else PLATA)

    def estrella(self, x, y, r, color=M.TINTA):
        self.forma([(x + math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else .42),
                     y - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else .42)) for i in range(10)], color, 0)


# ════════════════════════════════════════════════════════════ los cuatro trofeos

def _champions(c: _Pluma):
    """La orejona: ánfora alta de asas enormes."""
    c.asa([(25, 20), (43, 15), (54, 28), (51, 50), (38, 70), (22, 82)], 6)
    c.torno([(12, 30), (17, 27), (28, 22), (42, 24), (58, 29), (74, 28), (92, 20), (108, 11), (118, 8)])
    c.torno([(117, 8), (124, 10), (132, 21), (140, 27)])
    c.torno([(139, 32), (152, 32)], recto=True)
    c.forma([(28, 8), (92, 8), (90, 15), (30, 15)], PLATA)
    for i in range(3):
        c.estrella(44 + i * 14, 62 - (i == 1) * 4, 7)


def _libertadores(c: _Pluma):
    """La copa de siempre: el jugador arriba, vasija de asas cortas y el pedestal lleno de placas."""
    c.forma([(57, 18), (63, 18), (66, 28), (54, 28)], OSCURO, 1.6)                 # el jugador de la tapa
    c.circulo(60, 9, 4.4, LUZ, 2)
    c.forma(_curva([(56, 14), (64, 14), (72, 8), (74, 11), (65, 21), (55, 21), (47, 26), (45, 23)], True), LUZ, 1.8)
    c.torno([(27, 5), (31, 17), (36, 26)], 2.4)
    c.asa([(27, 42), (42, 38), (44, 52), (34, 62), (22, 66)], 5)
    c.torno([(36, 30), (42, 29), (54, 28), (66, 22), (76, 11), (82, 8)])
    c.torno([(81, 9), (86, 15), (91, 24)])
    c.forma([(34, 91), (86, 91), (90, 100), (30, 100)], OSCURO)
    c.forma([(30, 100), (90, 100), (96, 152), (24, 152)], (92, 92, 92))
    for f in range(4):                                                              # las placas de los campeones
        y, ancho = 104 + f * 12, 54 + f * 3
        n = 5
        for i in range(n):
            x = 60 - ancho / 2 + i * ancho / n
            c.forma([(x + 1, y), (x + ancho / n - 1, y), (x + ancho / n - 1, y + 8), (x + 1, y + 8)],
                    LUZ if i < 3 else PLATA if i == 3 else SOMBRA, 1.2)
    c.forma([(44, 50), (76, 50), (74, 58), (46, 58)], LUZ, 1.6)


def _intercontinental(c: _Pluma):
    """El globo: el mundo sostenido por brazos de tinta y una órbita que lo cruza."""
    for x in (-1, 1):
        q = _curva([(60 + x * 9, 124), (60 + x * 13, 106), (60 + x * 33, 88), (60 + x * 44, 62), (60 + x * 41, 40)])
        c.trazo(q, 9.6)
        c.trazo(q, 5, LUZ if x < 0 else PLATA)
    cx, cy, r = 60, 50, 34
    c.circulo(cx, cy, r, PLATA, 3)
    s = pygame.Surface(c.s.get_size(), pygame.SRCALPHA)                              # sombra dentro de la esfera
    k = c.k
    pygame.draw.circle(s, SOMBRA, (round(cx * k), round(cy * k)), round((r - 1.5) * k))
    pygame.draw.circle(s, (0, 0, 0, 0), (round((cx - 10) * k), round((cy - 8) * k)), round(r * k))
    c.s.blit(s, (0, 0))
    for a in (.36, .78):                                                             # meridianos y paralelos
        c.trazo([(cx + math.cos(t * math.pi / 20) * r * a, cy + math.sin(t * math.pi / 20) * r) for t in range(41)], 1.5)
    for y in (-18, 0, 18):
        w = math.sqrt(r * r - y * y)
        c.trazo([(cx - w, cy + y), (cx + w, cy + y)], 1.5)
    c.forma(_curva([(38, 34), (50, 27), (58, 34), (52, 44), (54, 54), (46, 62), (40, 50)], True), OSCURO, 0)
    c.forma(_curva([(66, 32), (78, 36), (82, 48), (74, 62), (68, 50)], True), OSCURO, 0)
    orbita = []
    for t in range(61):
        a = t * math.pi / 30
        gx, gy = math.cos(a) * 51, math.sin(a) * 13
        orbita.append((cx + gx * math.cos(-.42) - gy * math.sin(-.42), cy + gx * math.sin(-.42) + gy * math.cos(-.42)))
    c.trazo(orbita[2:29], 6.4)
    c.trazo(orbita[2:29], 2.8, LUZ)
    c.circulo(orbita[1][0], orbita[1][1], 6, LUZ, 2.4)
    c.torno([(116, 13), (124, 11), (132, 20), (138, 25)])
    c.torno([(138, 32), (153, 35)], recto=True)
    c.estrella(60, 146, 5)


def _liga(c: _Pluma):
    """La copa del campeonato: corona por tapa, asas angulosas y cintas."""
    c.forma([(38, 34), (34, 12), (46, 22), (53, 6), (60, 20), (67, 6), (74, 22), (86, 12), (82, 34)], LUZ)
    for x, y in ((34, 11), (53, 6), (67, 6), (86, 11)):
        c.circulo(x, y, 3.2, PLATA, 2)
    c.forma([(74, 22), (86, 12), (82, 34), (70, 34)], SOMBRA, 0)
    c.trazo([(74, 22), (86, 12), (82, 34), (38, 34)], 2.4)
    c.asa([(24, 48), (38, 46), (47, 50), (46, 62), (38, 74), (20, 80)], 5)
    c.torno([(34, 27), (40, 29)], recto=True)
    c.torno([(40, 25), (56, 26), (72, 24), (88, 14), (100, 8), (106, 7)])
    c.torno([(105, 8), (112, 14), (120, 23)])
    c.forma([(34, 120), (86, 120), (90, 152), (30, 152)], OSCURO)
    c.forma([(44, 128), (76, 128), (77, 143), (43, 143)], LUZ, 1.8)
    for x, d in ((21, -1), (99, 1)):                                                  # cintas
        c.forma(_curva([(x, 74), (x + 8, 76), (x + 6 + d * 3, 96), (x + 8 + d * 5, 114), (x + d * 6, 110), (x + d * 2, 94)], True),
                LUZ if d < 0 else SOMBRA, 2)
    c.estrella(60, 62, 10)


_DIBUJOS = {'champions': _champions, 'libertadores': _libertadores, 'intercontinental': _intercontinental, 'liga': _liga}


def imagen(cual: str, alto: int, halo: int = 0) -> pygame.Surface:
    """El trofeo a `alto` px; con `halo`, un filo de papel alrededor (sobre fondos oscuros)."""
    if ':' in cual:                                          # la de una liga o una copa nacional: está en copas.py
        from alpha_football.ui import copas
        return copas.imagen(cual, alto, False, halo)

    def crear():
        k = alto / CAJA_H * DETALLE
        c = _Pluma(CAJA_W, CAJA_H, k)
        _DIBUJOS.get(cual, _liga)(c)
        s = pygame.transform.smoothscale(c.s, (round(alto * CAJA_W / CAJA_H), alto))
        if not halo:
            return s
        m = pygame.mask.from_surface(s, 90).to_surface(setcolor=M.PAPEL, unsetcolor=(0, 0, 0, 0))
        t = pygame.Surface((s.get_width() + halo * 2, alto + halo * 2), pygame.SRCALPHA)
        for i in range(16):
            a = i * math.pi / 8
            t.blit(m, (halo + round(math.cos(a) * halo), halo + round(math.sin(a) * halo)))
        t.blit(s, (halo, halo))
        return t
    return M.capa(('trofeo', cual, alto, halo), crear)


def trofeo(screen, cual: str, centro: tuple, alto: int = 100, halo: int = 0) -> pygame.Rect:
    from alpha_football.ui import copas
    s = copas.imagen(cual, alto, True, halo) if copas.de_quien(cual) else imagen(cual, alto, halo)
    r = s.get_rect(center=(int(centro[0]), int(centro[1])))
    screen.blit(s, r)
    return r


# ════════════════════════════════════════════════════════════ banderas en grises
N, G, C, B = (24, 24, 24), (120, 120, 120), (200, 200, 200), (255, 255, 255)
_FRANJAS = {   # (dirección, [(tono, peso)])
    'premier': ('h', [(B, 1)]), 'laliga': ('h', [(G, 1), (C, 2), (G, 1)]), 'seriea': ('v', [(G, 1), (B, 1), (N, 1)]),
    'brasil': ('h', [(G, 1)]), 'argentina': ('h', [(C, 1), (B, 1), (C, 1)]), 'betplay': ('h', [(C, 2), (N, 1), (G, 1)]),
    'uruguay': ('h', [(B, 1), (G, 1)] * 4 + [(B, 1)]), 'ecuador': ('h', [(C, 2), (N, 1), (G, 1)]),
    'alemania': ('h', [(N, 1), (G, 1), (C, 1)]), 'francia': ('v', [(N, 1), (B, 1), (G, 1)]),
    'arabia': ('h', [(G, 1)]), 'mls': ('h', [(G, 1), (B, 1)] * 5 + [(G, 1)]),
}


def bandera(screen, tipo: str, rect) -> None:
    """La bandera del país de esa liga, en tonos de tinta."""
    r = pygame.Rect(rect)

    def crear():
        k = 4
        c = _Pluma(60, 40, r.width * k / 60)
        w, h = c.s.get_size()
        direccion, franjas = _FRANJAS.get(tipo, ('h', [(C, 1)]))
        total, a = sum(p for _t, p in franjas), 0
        for tono, p in franjas:
            lado = (w if direccion == 'v' else h)
            x0, x1 = round(lado * a / total), round(lado * (a + p) / total)
            c.s.fill(tono, (x0, 0, x1 - x0, h) if direccion == 'v' else (0, x0, w, x1 - x0))
            a += p
        if tipo == 'premier':
            c.forma([(0, 15), (60, 15), (60, 25), (0, 25)], N, 0)
            c.forma([(25, 0), (35, 0), (35, 40), (25, 40)], N, 0)
        elif tipo == 'laliga':
            c.forma([(15, 14), (25, 14), (25, 23), (20, 28), (15, 23)], B, 2)
        elif tipo == 'brasil':
            c.forma([(30, 4), (55, 20), (30, 36), (5, 20)], C, 0)
            c.circulo(30, 20, 9, N, 0)
            c.trazo(_curva([(22, 18), (30, 18), (38, 23)]), 2, B)
        elif tipo in ('argentina', 'uruguay'):
            x, y = (30, 20) if tipo == 'argentina' else (12, 11)
            if tipo == 'uruguay':
                c.forma([(0, 0), (24, 0), (24, 22), (0, 22)], B, 0)
            for i in range(8):
                a = i * math.pi / 4
                c.trazo([(x, y), (x + math.cos(a) * 8, y + math.sin(a) * 8)], 1.6, N)
            c.circulo(x, y, 4.4, C, 1.6)
        elif tipo == 'ecuador':
            c.circulo(30, 20, 8, B, 2)
            c.forma([(22, 15), (30, 11), (38, 15), (30, 14)], N, 1.4)
        elif tipo == 'arabia':
            c.trazo([(14, 28), (46, 28)], 2.4, B)
            c.trazo([(18, 25), (18, 31)], 2.4, B)
            for i in range(4):
                c.trazo(_curva([(14 + i * 8, 11), (17 + i * 8, 18), (21 + i * 8, 12)]), 2.4, B)
        elif tipo == 'mls':
            c.forma([(0, 0), (28, 0), (28, 22), (0, 22)], N, 0)
            for i in range(6):
                c.estrella(5 + i % 3 * 9, 6 + i // 3 * 10, 3.6, B)
        s = pygame.transform.smoothscale(c.s, r.size)
        pygame.draw.rect(s, M.TINTA, s.get_rect(), 2)
        return s
    screen.blit(M.capa(('bandera', tipo, r.size), crear), r.topleft)
