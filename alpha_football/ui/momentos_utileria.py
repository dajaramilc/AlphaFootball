# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA UTILERÍA DE LOS GRANDES MOMENTOS
Todo lo que no es gente ni fondo: las copas (una por competición), el bus, el podio, la llave, la camiseta con tu nombre…
Cada función recibe la Toma `c` y pinta la pieza en el mundo; el dibujo se hace una vez.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Optional

import pygame

from alpha_football.ui import camiseta as CA
from alpha_football.ui import manga as M
from alpha_football.ui import muneco as Y
from alpha_football.ui import vinetas as V
from alpha_football.ui.momentos_motor import PAPEL, SUELO, TINTA, Toma
from alpha_football.ui.muneco import ruido

PLATA, PLATA2, DORADO, DORADO2, BRONCE = (226, 232, 244), (150, 162, 188), (255, 206, 72), (206, 134, 24), (224, 150, 92)
_AB = 2                                                     # se pinta al doble y se reduce al ponerlo


def _lamina(c: Toma, clave: tuple, w: int, h: int, pintar: Callable, filo: int = 6, ox: Optional[float] = None, oy: Optional[float] = None) -> Optional[pygame.Surface]:
    """Una pieza de w × h dibujada al doble, con filo de papel. El origen queda en (ox, oy); si no, abajo en el centro."""
    def crear():
        t = Y.Tinta((w * _AB, h * _AB), (_AB, 0, 0, _AB, (w / 2 if ox is None else ox) * _AB, (h - 10 if oy is None else oy) * _AB))
        pintar(t)
        return Y.filo(t.s, filo) if filo else t.s
    return c.capa(('cosa', *clave), crear)


# ════════════════════════════════════════════════════════════ las copas
def _base(t, w, h, color=(40, 34, 44), placa=DORADO):
    t.forma([(-w, 0, 1), (-w * .86, -h, 1), (w * .86, -h, 1), (w, 0, 1)], color, 5)
    t.poli([(-w * .44, -h * .72), (w * .44, -h * .72), (w * .44, -h * .3), (-w * .44, -h * .3)], placa, 2)


def _reflejo(t, pts, color=PAPEL):
    t.forma(pts, color, 0)


def _copa_liga(t, uno, dos):
    """La de la liga: ánfora de plata con asas y las cintas del club."""
    for s in (-1, 1):
        t.pincel([(s * 40, -196), (s * 92, -200), (s * 86, -134), (s * 30, -104)], 17)
        t.pincel([(s * 42, -194), (s * 84, -194), (s * 78, -138), (s * 34, -110)], 8, PLATA)
    t.forma([(-56, -214, 1), (56, -214, 1), (52, -150), (24, -98), (10, -72, 1), (-10, -72, 1), (-24, -98), (-52, -150)], PLATA, 6,
            lambda: (t.forma([(-70, -230), (-30, -220), (-28, -150), (-6, -80), (-60, -60)], PLATA2, 0), _reflejo(t, [(22, -220), (36, -220), (30, -150), (14, -110), (18, -160)]),
                     t.poli([(-80, -178), (80, -178), (80, -164), (-80, -164)], DORADO, 2)))
    t.elipse(0, -214, 58, 13, TINTA)
    t.elipse(0, -214, 52, 9, PLATA2)
    t.forma([(-10, -74, 1), (10, -74, 1), (18, -40, 1), (-18, -40, 1)], PLATA, 5)
    _base(t, 46, 42)
    for s, color in ((-1, uno), (1, dos)):                     # las cintas
        t.forma([(s * 62, -132, 1), (s * 80, -130, 1), (s * 96, -70), (s * 84, -24, 1), (s * 74, -34, 1), (s * 62, -26, 1), (s * 74, -74)], color, 4)


def _copa_segunda(t, uno, dos):
    """La de segunda: chiquita, de bronce, con orgullo."""
    t.forma([(-50, -146, 1), (50, -146, 1), (40, -96), (12, -70, 1), (-12, -70, 1), (-40, -96)], BRONCE, 6,
            lambda: (t.forma([(-60, -150), (-22, -150), (-20, -96), (-30, -60), (-60, -60)], (172, 100, 58), 0), _reflejo(t, [(20, -150), (32, -150), (22, -100), (14, -96)], (255, 214, 170))))
    t.elipse(0, -146, 52, 11, TINTA)
    t.elipse(0, -146, 45, 7, (150, 84, 48))
    for s in (-1, 1):
        t.pincel([(s * 44, -136), (s * 78, -132), (s * 66, -98), (s * 30, -88)], 12)
        t.pincel([(s * 46, -134), (s * 70, -128), (s * 60, -102), (s * 34, -92)], 5, BRONCE)
    t.forma([(-9, -72, 1), (9, -72, 1), (16, -38, 1), (-16, -38, 1)], BRONCE, 5)
    _base(t, 42, 40, (92, 60, 40), PLATA)
    t.poli([(-24, -132), (24, -132), (20, -104), (-20, -104)], uno, 3)


def _copa_nacional(t, uno, dos):
    """La copa nacional: ancha, dorada y con tapa."""
    for s in (-1, 1):
        t.pincel([(s * 60, -176), (s * 108, -186), (s * 100, -124), (s * 38, -112)], 18)
        t.pincel([(s * 62, -174), (s * 98, -178), (s * 92, -130), (s * 42, -118)], 9, DORADO)
    t.forma([(-72, -186, 1), (72, -186, 1), (64, -130), (26, -92), (10, -80, 1), (-10, -80, 1), (-26, -92), (-64, -130)], DORADO, 6,
            lambda: (t.forma([(-90, -200), (-40, -190), (-34, -130), (-8, -84), (-80, -70)], DORADO2, 0), _reflejo(t, [(30, -190), (48, -190), (38, -136), (18, -112)], (255, 246, 200))))
    t.forma([(-70, -188, 1), (-46, -214), (0, -226), (46, -214), (70, -188, 1)], DORADO, 6, lambda: t.forma([(-80, -180), (-60, -216), (-20, -226), (-30, -180)], DORADO2, 0))
    t.elipse(0, -236, 14, 14, TINTA)
    t.elipse(0, -236, 9, 9, DORADO)
    t.forma([(-10, -82, 1), (10, -82, 1), (20, -44, 1), (-20, -44, 1)], DORADO, 5)
    _base(t, 54, 46, uno if sum(uno) < 620 else (40, 34, 44), PAPEL)


def _copa_internacional(t, uno, dos):
    """La internacional: altísima, de asas enormes, las que se ven desde la última fila."""
    for s in (-1, 1):
        t.pincel([(s * 30, -262), (s * 116, -282), (s * 124, -176), (s * 26, -120)], 24)
        t.pincel([(s * 34, -258), (s * 104, -270), (s * 110, -180), (s * 30, -130)], 13, PLATA)
    t.forma([(-52, -286, 1), (52, -286, 1), (44, -210), (34, -140), (16, -96), (12, -78, 1), (-12, -78, 1), (-16, -96), (-34, -140), (-44, -210)], PLATA, 6,
            lambda: (t.forma([(-70, -300), (-26, -290), (-24, -200), (-8, -90), (-60, -60)], PLATA2, 0), _reflejo(t, [(20, -290), (34, -290), (26, -200), (14, -140), (16, -210)]),
                     t.achurar((-20, -200), (30, -210), (4, 34), 7, 2.4, PLATA2)))
    t.elipse(0, -286, 55, 13, TINTA)
    t.elipse(0, -286, 48, 8, PLATA2)
    t.forma([(-12, -80, 1), (12, -80, 1), (24, -44, 1), (-24, -44, 1)], PLATA, 5)
    _base(t, 48, 46, (24, 34, 74), DORADO)


def _copa_libertadores(t, uno, dos):
    """La Libertadores: el jugador en la tapa, la vasija de plata y el pedestal de madera lleno de placas."""
    madera, veta = (126, 72, 40), (92, 50, 28)
    t.forma([(-62, 0, 1), (-52, -112, 1), (52, -112, 1), (62, 0, 1)], madera, 6,
            lambda: (t.poli([(-70, 4), (-70, -120), (-34, -120), (-42, 4)], veta), t.linea((40, -112), (48, 0), (160, 98, 58), 5)))
    for f in range(4):                                              # las placas de los campeones
        y, n = -100 + f * 25, 4
        w = 44 + f * 2.4
        for i in range(n):
            x0, x1 = -w + 2 * w * i / n + 2, -w + 2 * w * (i + 1) / n - 2
            t.poli([(x0, y), (x1, y), (x1, y + 18), (x0, y + 18)], DORADO if (i + f) % 3 else PLATA, 2.4)
    t.forma([(-58, -110, 1), (-46, -128, 1), (46, -128, 1), (58, -110, 1)], PLATA2, 5)
    for s in (-1, 1):                                               # las asas, cortas
        t.pincel([(s * 38, -212), (s * 74, -216), (s * 72, -176), (s * 30, -156)], 16)
        t.pincel([(s * 40, -210), (s * 66, -210), (s * 64, -178), (s * 34, -162)], 7, PLATA)
    t.forma([(-50, -226, 1), (50, -226, 1), (50, -186), (30, -152), (15, -140, 1), (18, -126, 1), (-18, -126, 1), (-15, -140, 1), (-30, -152), (-50, -186)], PLATA, 6,
            lambda: (t.forma([(-70, -236), (-26, -230), (-26, -180), (-8, -130), (-60, -120)], PLATA2, 0), _reflejo(t, [(20, -230), (34, -230), (32, -186), (16, -156), (18, -190)]),
                     t.poli([(-70, -206), (70, -206), (70, -194), (-70, -194)], DORADO, 2)))
    t.forma([(-52, -226, 1), (-34, -244), (0, -250), (34, -244), (52, -226, 1)], PLATA, 6, lambda: t.forma([(-60, -220), (-40, -246), (-12, -252), (-18, -220)], PLATA2, 0))
    t.pincel([(-3, -250), (-7, -262), (-12, -272)], 9)              # el jugador, con el balón al pie
    t.pincel([(3, -250), (8, -260), (16, -264)], 9)
    t.forma([(-9, -268), (7, -268), (9, -286), (-9, -286)], DORADO, 4)
    t.pincel([(-8, -284), (-20, -276), (-24, -284)], 7)
    t.pincel([(8, -284), (18, -290), (24, -284)], 7)
    t.elipse(0, -295, 9, 9, TINTA)
    t.elipse(0, -295, 6, 6, DORADO)
    t.elipse(23, -258, 6, 6, TINTA)
    t.elipse(23, -258, 3.6, 3.6, PAPEL)


def _copa_mundial(t, uno, dos):
    """La del mundial de clubes: el planeta de oro sostenido por dos columnas."""
    for s in (-1, 1):
        t.forma([(s * 12, -50, 1), (s * 34, -50, 1), (s * 52, -120), (s * 72, -186, 1), (s * 52, -190, 1), (s * 30, -120)], DORADO2, 5)
    t.elipse(0, -206, 66, 66, TINTA)
    t.elipse(0, -206, 60, 60, DORADO)
    t.forma([(-40, -240), (-14, -254), (6, -232), (-8, -206), (-24, -190), (-44, -208)], DORADO2, 0)
    t.forma([(16, -214), (42, -226), (50, -200), (28, -172), (12, -186)], DORADO2, 0)
    t.elipse(26, -240, 13, 9, (255, 246, 200))
    for y, r in ((-206, 62), (-228, 56), (-184, 56)):
        t.pincel([(-r, y), (0, y + 8), (r, y)], 3)
    _base(t, 56, 52, (30, 26, 40), DORADO)


COPAS = {'liga': _copa_liga, 'liga2': _copa_segunda, 'copa_nacional': _copa_nacional, 'intercontinental': _copa_mundial, 'libertadores': _copa_libertadores}
ALTO_COPA = {'liga': 232, 'liga2': 160, 'copa_nacional': 252, 'intercontinental': 274}


def copa(c: Toma, codigo: str, x: float, y: float, s: float = 1.0, giro: float = 0, brillo: float = 1.0) -> None:
    """La copa de esa competición con la base en (x, y)."""
    f = COPAS.get(codigo, _copa_internacional)
    img = _lamina(c, ('copa', f.__name__, c.uno, c.dos), 290, 320, lambda t: f(t, c.uno, c.dos))
    alto = ALTO_COPA.get(codigo, 302)
    a = math.radians(giro)
    cx, cy = x - math.sin(a) * alto * s * .55, y - math.cos(a) * alto * s * .55
    if brillo:
        c.luz(cx, cy, 260 * s, (120, 92, 34), brillo)
    c.imagen(img, x, y + 10 * s, s / _AB, giro, 'midbottom')
    if brillo and c.s is not None:                              # un destello que recorre el metal
        u = (c.t / 1700) % 1
        if u < .3:
            q = math.sin(u / .3 * math.pi)
            px, py = c.m(cx + (u - .15) * 150 * s, cy - 50 * s)
            for g in (0, math.pi / 2):
                d, n = 46 * q * c.z * s, 5 * q * c.z * s + 1
                M.poligono(c.s, [(px + math.cos(g) * d, py + math.sin(g) * d), (px - math.sin(g) * n, py + math.cos(g) * n),
                                 (px - math.cos(g) * d, py - math.sin(g) * d), (px + math.sin(g) * n, py - math.cos(g) * n)], PAPEL)


# ════════════════════════════════════════════════════════════ decorados
def podio(c: Toma, x: float, ancho: float = 900, alto: float = 90, letrero: str = '') -> None:
    def pintar(t):
        a, h = ancho / 2, alto
        t.poli([(-a, -h), (a, -h), (a + 26, 0), (-a - 26, 0)], c.uno, 7)
        t.poli([(-a - 14, -h - 14), (a + 14, -h - 14), (a + 14, -h + 8), (-a - 14, -h + 8)], PAPEL, 6)
        for i in range(-8, 9):
            t.poli([(i * a / 8 - 10, -h + 12), (i * a / 8 + 10, -h + 12), (i * a / 8 + 12, -4), (i * a / 8 - 12, -4)], c.dos if i % 2 else c.uno)
        t.poli([(-a - 26, -8), (a + 26, -8), (a + 30, 6), (-a - 30, 6)], TINTA)
    c.imagen(_lamina(c, ('podio', ancho, alto, c.uno, c.dos), int(ancho + 90), int(alto + 50), pintar), x, SUELO + 10, 1 / _AB, 0, 'midbottom')
    if letrero:
        c.imagen(rotulo(c, letrero, 34, TINTA, PAPEL), x, SUELO - alto * .45, 1)


def rotulo(c: Toma, t: str, px: int = 40, fondo: Optional[tuple] = None, letra: tuple = PAPEL, borde: int = 4, estilo: str = 'titulo') -> Optional[pygame.Surface]:
    """Texto en una tablita (o suelto, con `fondo=None`)."""
    def crear():
        w, h = M.fuente(px, estilo).size(t)
        s = pygame.Surface((w + px, h + px // 3), pygame.SRCALPHA)
        if fondo is not None:
            pygame.draw.rect(s, TINTA, s.get_rect())
            pygame.draw.rect(s, fondo, s.get_rect().inflate(-borde * 2, -borde * 2))
        M.texto(s, t, (s.get_width() // 2, s.get_height() // 2 + 2), px, estilo, letra, 'center')
        return s
    return c.capa(('rotulo', t, px, fondo, letra, estilo), crear)


def bus(c: Toma, x: float, letrero: str, sube: float = 0, s: float = 1.0, giro_ruedas: float = 0) -> None:
    """El descapotable: el piso de arriba queda a 330 del suelo."""
    uno, dos = c.uno, c.dos
    claro = sum(uno) > 420

    def pintar(t):
        t.forma([(-620, -330, 1), (600, -330, 1), (640, -250), (650, -60, 1), (-620, -60, 1)], uno, 9,
                lambda: (t.poli([(-700, -196), (700, -196), (700, -160), (-700, -160)], dos), t.poli([(-700, -104), (700, -104), (700, -40), (-700, -40)], Y._oscuro(uno, .7))))
        for i in range(8):                                      # la baranda
            t.linea((-600 + i * 168, -330), (-600 + i * 168, -392), TINTA, 9)
        t.poli([(-626, -404), (600, -404), (600, -388), (-626, -388)], PAPEL, 5)
        for i in range(7):
            q = -580 + i * 160
            t.poli([(q, -152), (q + 132, -152), (q + 132, -70), (q, -70)], (70, 96, 150), 6)
            t.poli([(q + 20, -74), (q + 66, -148), (q + 92, -148), (q + 46, -74)], (150, 186, 236))
        t.elipse(622, -110, 20, 22, TINTA)
        t.elipse(624, -110, 14, 16, (255, 236, 150))
        for q in (-400, 380):
            t.elipse(q, -52, 78, 74, TINTA)
    img = _lamina(c, ('bus', uno, dos), 1340, 450, pintar)
    y = SUELO - 30 - sube
    c.sombra(x, 640 * s)
    c.imagen(img, x, y, s / _AB, 0, 'midbottom')
    c.imagen(rotulo(c, letrero, 92, None, TINTA if claro else PAPEL), x - 20 * s, y - 252 * s, .82 * s)
    rueda = _lamina(c, ('rueda',), 160, 160, lambda t: (t.elipse(0, 0, 66, 66, TINTA), t.elipse(0, 0, 34, 34, (196, 202, 214)),
                                                       [t.elipse(math.cos(i * 1.257) * 21, math.sin(i * 1.257) * 21, 6, 6, TINTA) for i in range(5)]), 0, 80, 80)
    for q in (-400, 380):
        c.imagen(rueda, x + q * s, SUELO - 60 * s, s / _AB, -giro_ruedas % 72 + .1)
    c.luz(x + 640 * s, y - 104 * s, 150 * s, (255, 220, 130), .7)


def carro(c: Toma, x: float, color: tuple, letrero: str = '', escudo: Any = None, s: float = 1.0, giro: float = 0, brinco: float = 0) -> None:
    """Un taxi o el carro del club, de perfil; unos 560 de largo."""
    def pintar(t):
        t.forma([(-280, -60, 1), (-276, -120), (-170, -138), (-110, -212), (90, -214), (160, -140), (266, -120), (284, -60, 1), (276, -36, 1), (-276, -36, 1)], color, 8,
                lambda: (t.poli([(-300, -76), (300, -76), (300, -20), (-300, -20)], Y._oscuro(color, .72)), t.forma([(-120, -206), (80, -210), (60, -196), (-110, -190)], [min(255, v + 60) for v in color], 0)))
        t.forma([(-150, -140, 1), (-100, -198), (-14, -200, 1), (-14, -140, 1)], (150, 196, 240), 6)
        t.forma([(4, -140, 1), (4, -200, 1), (82, -198), (134, -140, 1)], (150, 196, 240), 6)
        t.linea((-6, -136), (-6, -44), TINTA, 5)
        t.poli([(14, -112), (44, -112), (44, -104), (14, -104)], TINTA)
        t.elipse(272, -96, 13, 15, (255, 240, 170))
        t.elipse(-276, -96, 9, 14, (230, 40, 40))
        for q in (-170, 176):
            t.elipse(q, -42, 58, 54, TINTA)
    c.sombra(x, 300 * s)
    c.imagen(_lamina(c, ('carro', tuple(color)), 620, 250, pintar), x, SUELO + 4 - brinco, s / _AB, 0, 'midbottom')
    rueda = _lamina(c, ('rueda chica',), 110, 110, lambda t: (t.elipse(0, 0, 46, 46, TINTA), t.elipse(0, 0, 24, 24, (206, 210, 220)),
                                                             [t.linea((0, 0), (math.cos(i * 1.257) * 22, math.sin(i * 1.257) * 22), TINTA, 5) for i in range(5)]), 0, 55, 55)
    for q in (-170, 176):
        c.imagen(rueda, x + q * s, SUELO - 44 * s, s / _AB, -giro % 72 + .1)
    if letrero:
        c.imagen(rotulo(c, letrero, 34, (255, 250, 226), TINTA), x - 10 * s, SUELO - 236 * s - brinco, s)
    if escudo is not None:
        c.imagen(insignia(c, escudo, 120), x - 66 * s, SUELO - 92 * s - brinco, .72 * s)


def insignia(c: Toma, equipo: Any, alto: int = 240) -> Optional[pygame.Surface]:
    return c.capa(('insignia', getattr(equipo, 'nombre', ''), c.uno, alto), lambda: V.insignia(equipo, alto))


def camiseta(c: Toma, equipo: Any, nombre: str = '', dorsal: Any = '', ancho: int = 460) -> Optional[pygame.Surface]:
    """La camiseta colgada de espaldas: el nombre arriba y el número grande."""
    def crear():
        s = CA.camiseta(equipo, ancho).copy()
        letra = PAPEL if Y._luz(c.uno) < .55 else TINTA
        filo = TINTA if letra == PAPEL else PAPEL
        px = round(ancho * .1)
        while px > 14 and M.fuente(px, 'titulo').size(nombre)[0] > ancho * .46:
            px -= 2
        for t, p, y in ((nombre, px, .27), (str(dorsal), round(ancho * .36), .53)):
            if t:
                f = M.fuente(p, 'titulo')
                q = f.render(t, True, letra).get_rect(center=(ancho // 2, round(ancho * y)))
                g = max(2, p // 16)
                for i in range(12):
                    s.blit(f.render(t, True, filo), q.move(round(math.cos(i * math.pi / 6) * g), round(math.sin(i * math.pi / 6) * g)))
                s.blit(f.render(t, True, letra), q)
        return Y.filo(s, 7)
    return c.capa(('camiseta', c.uno, c.dos, nombre, dorsal, ancho), crear)


def llave(c: Toma, x: float, y: float, s: float = 1.0, giro: float = 0) -> None:
    def pintar(t):
        t.elipse(-110, 0, 62, 62, TINTA)
        t.elipse(-110, 0, 54, 54, DORADO)
        t.elipse(-110, 0, 28, 28, TINTA)
        t.elipse(-110, 0, 21, 21, (90, 60, 20))
        t.forma([(-56, -16, 1), (160, -16, 1), (160, 14, 1), (-56, 16, 1)], DORADO, 7, lambda: t.poli([(-60, 4), (170, 4), (170, 30), (-60, 30)], DORADO2))
        for q, h in ((96, 52), (128, 64), (152, 44)):
            t.poli([(q - 12, 12), (q + 10, 12), (q + 10, h), (q - 12, h)], DORADO, 6)
        t.pincel([(-150, -24), (-130, -42), (-104, -46)], 9, PAPEL)
    c.luz(x, y, 240 * s, (120, 92, 34), .9)
    c.imagen(_lamina(c, ('llave',), 420, 170, pintar, 7, 210, 74), x, y, s / _AB, giro)


def papel_firma(c: Toma, x: float, y: float, s: float = 1.0, firma: float = 1.0, giro: float = -4) -> None:
    """Un contrato: la firma aparece trazo a trazo."""
    def pintar(t):
        t.poli([(-120, -160), (120, -160), (120, 160), (-120, 160)], (255, 252, 238), 7)
        t.poli([(-96, -136), (96, -136), (96, -112), (-96, -112)], c.uno)
        for i in range(8):
            t.linea((-92, -86 + i * 20), (92 - (i * 37) % 50, -86 + i * 20), (150, 150, 170), 5)
        t.linea((-80, 118), (84, 118), TINTA, 4)
    c.imagen(_lamina(c, ('contrato', c.uno), 270, 350, pintar, 7, 135, 175), x, y, s / _AB, giro)
    if c.s is not None and firma > 0:
        pts = [(-74 + i * 6, 104 - 24 * math.sin(i * 1.1) * (.4 + ruido(i + 3))) for i in range(25)]
        n = max(2, round(len(pts) * min(1, firma)))
        a = math.radians(-giro)
        q = [c.m(x + (px * math.cos(a) - py * math.sin(a)) * s, y + (px * math.sin(a) + py * math.cos(a)) * s) for px, py in pts[:n]]
        pygame.draw.lines(c.s, (24, 60, 190), False, q, max(3, round(7 * s * c.z)))


def _silla_mesa(t):
    t.poli([(-260, -150), (260, -150), (276, -128), (-276, -128)], (196, 122, 76), 7)
    t.poli([(-240, -126), (240, -126), (240, 0), (-240, 0)], (150, 86, 54), 7)
    for q in (-150, 0, 150):
        t.poli([(q - 60, -108), (q + 60, -108), (q + 60, -18), (q - 60, -18)], (172, 102, 64), 5)


def mesa(c: Toma, x: float, s: float = 1.0) -> None:
    c.sombra(x, 280 * s)
    c.imagen(_lamina(c, ('mesa',), 600, 180, _silla_mesa), x, SUELO + 8, s / _AB, 0, 'midbottom')


def pedestal(c: Toma, x: float, alto: float = 200) -> None:
    def pintar(t):
        t.poli([(-96, -alto), (96, -alto), (84, -alto + 26), (-84, -alto + 26)], (250, 250, 255), 6)
        t.poli([(-76, -alto + 26), (76, -alto + 26), (76, -20), (-76, -20)], c.uno, 6)
        t.poli([(-76, -alto + 26), (-34, -alto + 26), (-34, -20), (-76, -20)], Y._oscuro(c.uno, .72))
        t.poli([(-98, -22), (98, -22), (106, 0), (-106, 0)], (250, 250, 255), 6)
    c.sombra(x, 120)
    c.imagen(_lamina(c, ('pedestal', alto, c.uno), 240, int(alto + 30), pintar), x, SUELO + 8, 1 / _AB, 0, 'midbottom')


def pancarta(c: Toma, x: float, y: float, texto: str, ancho: float = 760, fase: float = 0) -> None:
    """Tela pintada a mano que se mueve un poco."""
    def crear():
        px = 74
        while px > 24 and M.fuente(px, 'titulo').size(texto)[0] > ancho - 60:
            px -= 2
        h = px + 54
        s = pygame.Surface((round(ancho) + 12, h + 12), pygame.SRCALPHA)
        w = s.get_width()
        arriba = [(6 + i * (w - 12) / 12, 8 + 5 * math.sin(i * 1.4)) for i in range(13)]
        abajo = [(6 + i * (w - 12) / 12, h - 2 + 6 * math.sin(i * 1.1 + 1)) for i in range(12, -1, -1)]
        pygame.draw.polygon(s, (255, 252, 240), arriba + abajo)
        pygame.draw.polygon(s, c.uno, arriba + [(x_, y_ + 10) for x_, y_ in arriba[::-1]])
        pygame.draw.lines(s, TINTA, True, arriba + abajo, 5)
        M.texto(s, texto, (w // 2, h // 2 + 8), px, 'titulo', TINTA, 'center')
        return s
    c.imagen(c.capa(('pancarta', texto, ancho, c.uno), crear), x, y, 1, 1.4 * math.sin(c.t / 700 + fase))


def botella(c: Toma, x: float, y: float, giro: float = 0, s: float = 1.0) -> None:
    def pintar(t):
        t.forma([(-24, 90, 1), (-26, -10), (-10, -50), (-10, -104, 1), (10, -104, 1), (10, -50), (26, -10), (24, 90, 1)], (40, 118, 66), 7,
                lambda: (t.poli([(-40, 10), (40, 10), (40, 60), (-40, 60)], (255, 240, 200)), t.poli([(-20, -110), (20, -110), (20, -62), (-20, -62)], DORADO)))
    c.imagen(_lamina(c, ('botella',), 90, 230, pintar, 6, 45, 120), x, y, s / _AB, giro)


def cosa(c: Toma, nombre: str, x: float, y: float, s: float = 1.0, giro: float = 0, espejo: bool = False) -> None:
    """Las de vineta_viva.py (perro, gallina, balón…)."""
    if c.s is not None:
        c.cosa(nombre, x, y, s, giro, espejo)


def silla(c: Toma, x: float, texto: str = '', s: float = 1.0, color: Optional[tuple] = None) -> None:
    color = color or c.uno

    def pintar(t):
        for q in (-62, 62):
            t.linea((q, -110), (q * 1.12, 0), TINTA, 13)
        t.forma([(-78, -260, 1), (78, -260, 1), (74, -124, 1), (-74, -124, 1)], color, 7, lambda: t.poli([(-90, -170), (90, -170), (90, -110), (-90, -110)], Y._oscuro(color, .75)))
        t.forma([(-88, -128, 1), (88, -128, 1), (96, -98, 1), (-96, -98, 1)], Y._oscuro(color, .85), 7)
    c.sombra(x, 100 * s)
    c.imagen(_lamina(c, ('silla', tuple(color)), 230, 280, pintar), x, SUELO + 6, s / _AB, 0, 'midbottom')
    if texto:
        c.imagen(rotulo(c, texto, 34, DORADO, TINTA), x, SUELO - 206 * s, s)


def botines(c: Toma, x: float, y: float, s: float = 1.0, giro: float = 0) -> None:
    """Colgados de los cordones, desde (x, y)."""
    def pintar(t):
        for q, g in ((-34, -8), (36, 10)):
            t.pincel([(0, 0), (q * .5, 60), (q, 150)], 7, PAPEL)
            with t.con(q, 176, g):
                t.forma([(-20, -40, 1), (22, -42, 1), (28, 4), (86, 24), (94, 48, 1), (-24, 48, 1), (-30, 0)], c.uno, 7, lambda: t.poli([(-40, 32), (110, 32), (110, 60), (-40, 60)], PAPEL))
                t.plumas([[(24, -8), (44, -2)], [(34, 4), (54, 10)]], 5, PAPEL)
                for k in (-14, 14, 46, 78):
                    t.poli([(k - 6, 48), (k + 6, 48), (k + 4, 62), (k - 4, 62)], TINTA)
    img = _lamina(c, ('botines', c.uno), 300, 270, pintar, 6, 120, 14)
    if img is not None and c.s is not None:
        a = math.radians(giro)
        c.imagen(img, x + (30 * math.cos(a) + 121 * math.sin(a)) * s, y + (121 * math.cos(a) - 30 * math.sin(a)) * s, s / _AB, giro)


def avion(c: Toma, x: float, y: float, s: float = 1.0, giro: float = 0) -> None:
    def pintar(t):
        t.forma([(-560, -20), (-500, -84), (-300, -100), (360, -100), (500, -70), (566, -22), (500, 24), (300, 40), (-360, 34), (-520, 6)], PAPEL, 9,
                lambda: (t.poli([(-600, -8), (600, -8), (600, 70), (-600, 70)], c.uno), t.poli([(-600, -20), (600, -20), (600, -8), (-600, -8)], c.dos)))
        t.forma([(-540, -60, 1), (-600, -250, 1), (-500, -250, 1), (-390, -90, 1)], c.uno, 9)
        t.forma([(-60, 10, 1), (120, 10, 1), (-120, 150, 1), (-190, 150, 1)], (206, 214, 232), 8)
        t.forma([(438, -74), (494, -64), (520, -40, 1), (446, -42, 1)], (90, 130, 190), 6)
        for i in range(12):
            t.elipse(-330 + i * 58, -54, 14, 17, TINTA)
            t.elipse(-330 + i * 58, -54, 9, 12, (120, 170, 226))
        t.poli([(372, -92), (420, -90), (420, 30), (372, 32)], (236, 240, 250), 6)
    c.imagen(_lamina(c, ('avion', c.uno, c.dos), 1260, 460, pintar, 6, 640, 280), x, y, s / _AB, giro)


def escalera(c: Toma, x: float, alto: float = 420) -> None:
    """La de bajar del avión: del piso, a la derecha, hasta la puerta en `x`."""
    def pintar(t):
        n = 9
        for i in range(n):
            a, b = i / n, (i + 1) / n
            t.poli([(a * alto, -alto * (1 - a)), (b * alto + 6, -alto * (1 - a)), (b * alto + 6, 0), (a * alto, 0)], (216, 222, 238) if i % 2 else (190, 198, 220), 4)
        t.linea((0, -alto - 100), (alto, -110), TINTA, 13)
        for i in range(n + 1):
            t.linea((i / n * alto, -alto * (1 - i / n)), (i / n * alto, -alto * (1 - i / n) - 104), TINTA, 6)
    c.imagen(_lamina(c, ('escalera', alto), int(alto + 60), int(alto + 140), pintar, 5, 24), x + alto / 2, SUELO + 8, 1 / _AB, 0, 'midbottom')


def tablero(c: Toma, x: float, y: float, n: Any, s: float = 1.0) -> None:
    """El tablero electrónico del cambio."""
    def crear():
        q = pygame.Surface((330, 220), pygame.SRCALPHA)
        pygame.draw.rect(q, TINTA, (0, 0, 330, 220), border_radius=22)
        pygame.draw.rect(q, (40, 44, 60), (10, 10, 310, 200), border_radius=16)
        pygame.draw.rect(q, (6, 20, 10), (28, 28, 274, 164))
        for d in (3, 0):
            M.texto(q, n, (165, 116 + d), 150, 'titulo', (30, 110, 50) if d else (90, 255, 120), 'center')
        return q
    c.luz(x, y, 280 * s, (30, 120, 50), .8)
    c.imagen(c.capa(('tablero', n), crear), x, y, s)


def periodico(c: Toma, foto: Optional[pygame.Surface], titular: str, bajada: str, club: Any) -> Optional[pygame.Surface]:
    """La portada; `foto` se pega en gris de imprenta al pintarla (va aparte: cambia en cada momento)."""
    def crear():
        s = pygame.Surface((760, 900))
        s.fill((246, 240, 222))
        for i in range(700):
            s.set_at((int(ruido(i) * 760), int(ruido(i + 700) * 900)), (214, 206, 184))
        M.texto(s, "EL PITAZO", (380, 56), 76, 'titulo', TINTA, 'center')
        pygame.draw.line(s, TINTA, (30, 104), (730, 104), 5)
        M.texto(s, "Edición de campeones. Hoy no hay clasificados.", (380, 122), 18, 'texto', (70, 66, 60), 'center')
        pygame.draw.line(s, TINTA, (30, 140), (730, 140), 2)
        M.texto(s, titular, (380, 196), 74, 'titulo', c.uno if Y._luz(c.uno) < .6 else TINTA, 'center', 700, 30)
        pygame.draw.rect(s, TINTA, (36, 248, 688, 396))
        M.texto(s, bajada, (380, 674), 25, 'negrita', TINTA, 'center', 690, 16)
        for col in range(3):
            for i in range(9):
                pygame.draw.line(s, (150, 144, 130), (40 + col * 234, 716 + i * 19), (40 + col * 234 + 200 - int(ruido(i + col * 9) * 40), 716 + i * 19), 4)
        pygame.draw.rect(s, TINTA, s.get_rect(), 5)
        return s
    return c.capa(('periodico', titular, bajada, c.uno), crear)

