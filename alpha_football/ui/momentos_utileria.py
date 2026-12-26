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
from alpha_football.ui import copas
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


COPAS = {'liga': _copa_liga, 'liga2': _copa_segunda, 'copa_nacional': _copa_nacional}     # las genéricas; las de verdad, en copas.py
ALTO_COPA = {'liga': 232, 'liga2': 160, 'copa_nacional': 252}


def alto_copa(codigo: str) -> int:
    return copas.alto_de(codigo) if copas.de_quien(codigo) else ALTO_COPA.get(codigo, 302)


def copa(c: Toma, codigo: str, x: float, y: float, s: float = 1.0, giro: float = 0, brillo: float = 1.0) -> None:
    """La copa de esa competición con la base en (x, y)."""
    f = copas.de_quien(codigo) or COPAS.get(codigo, _copa_internacional)
    img = _lamina(c, ('copa', codigo, c.uno, c.dos), copas.W, copas.H, lambda t: f(t, c.uno, c.dos))
    alto = alto_copa(codigo)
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


def _color_contraste(uno: tuple, dos: tuple) -> tuple:
    """Un color legible sobre fuselaje blanco cuando el principal del club es muy claro."""
    if Y._luz(uno) <= .78:
        return uno
    return dos if Y._luz(dos) < .72 else (44, 62, 118)


def avion_estrella(c: Toma, club: Any, x: float, y: float, s: float = 1.0, giro: float = 0, privado: bool = True, tren: bool = True) -> None:
    """El avión del fichaje con estilo manga, colores y escudo del club; privado (ejecutivo) o comercial (de línea)."""
    uno = _color_contraste(c.uno, c.dos)
    dos = c.dos if Y._luz(c.dos) > .2 else (216, 220, 232)
    sombra_casco = (196, 204, 222)
    franja = uno if privado else (52, 92, 168)
    franja2 = dos if privado else uno

    def pintar(t):
        # ala lejana, detrás del fuselaje
        if privado:
            t.forma([(10, -18, 1), (130, -16, 1), (40, -108, 1), (-30, -108, 1)], (172, 182, 206), 7)
        else:
            t.forma([(-20, -24, 1), (120, -22, 1), (10, -126, 1), (-76, -126, 1)], (172, 182, 206), 7)
        # cola: en T para el jet privado, clásica para el comercial
        if privado:
            t.forma([(-510, -34, 1), (-604, -238, 1), (-500, -238, 1), (-376, -68, 1)], uno, 9,
                    lambda: t.poli([(-620, -190), (-450, -190), (-360, -142), (-620, -142)], dos))
            t.forma([(-632, -242, 1), (-468, -242, 1), (-484, -222, 1), (-620, -222, 1)], (214, 220, 236), 7)
        else:
            t.forma([(-526, -40, 1), (-608, -246, 1), (-492, -246, 1), (-366, -78, 1)], franja, 9,
                    lambda: t.poli([(-620, -162), (-400, -162), (-360, -124), (-620, -124)], franja2))
        # tren de aterrizaje desplegado debajo del fuselaje
        if tren:
            ruedas = ((-110, 108, 22), (-62, 108, 22), (356, 102, 18)) if privado else ((-138, 114, 24), (-78, 114, 24), (366, 108, 19))
            for rx, ry, rr in ruedas:
                t.linea((rx, 24), (rx, ry - 4), TINTA, 11)
                t.linea((rx, 24), (rx, ry - 4), (176, 184, 202), 4)
                t.elipse(rx, ry, rr, rr, TINTA)
                t.elipse(rx, ry, rr * .46, rr * .46, (214, 220, 232))
        # fuselaje principal con sombreado cilíndrico manga y franjas del club
        if privado:
            casco = [(-540, -18), (-460, -76), (-220, -90), (320, -90), (470, -64), (586, -16), (510, 24), (300, 38), (-340, 32), (-510, 8)]
        else:
            casco = [(-556, -24), (-488, -94), (-260, -108), (340, -108), (492, -74), (566, -22), (508, 30), (310, 48), (-340, 42), (-518, 12)]
        t.forma(casco, (246, 248, 254), 9, lambda: (
            t.poli([(-600, 6), (620, 6), (620, 74), (-600, 74)], sombra_casco),
            t.poli([(-600, -6), (620, -6), (620, 14), (-600, 14)], franja),
            t.poli([(-600, -18), (620, -18), (620, -6), (-600, -6)], franja2),
            t.poli([(-600, -108), (620, -108), (620, -76), (-600, -76)], (255, 255, 255)),
        ))
        # turbina (atrás en el jet privado, bajo el ala en el comercial)
        if privado:
            t.forma([(-380, -62, 1), (-230, -62, 1), (-220, -24, 1), (-372, -24, 1)], (216, 222, 238), 7,
                    lambda: t.poli([(-384, -40), (-216, -40), (-216, -20), (-384, -20)], uno))
            t.elipse(-224, -43, 10, 18, TINTA)
        # cabina del piloto con reflejo
        cab = [(426, -68), (496, -54), (528, -32, 1), (434, -34, 1)] if privado else [(436, -80), (498, -68), (524, -42, 1), (442, -44, 1)]
        t.forma(cab, (68, 114, 178), 6, lambda: t.poli([(450, -82), (484, -82), (464, -30), (442, -30)], (178, 214, 248)))
        # ventanillas
        ventanas = [(-220 + i * 78, -50, 17, 13) for i in range(8)] if privado else [(-340 + i * 56, -58, 12, 16) for i in range(13)]
        for vx, vy, rx, ry in ventanas:
            t.elipse(vx, vy, rx, ry, TINTA)
            t.elipse(vx, vy, max(4, rx - 5), max(5, ry - 5), (255, 232, 166) if privado else (130, 180, 234))
        # puerta delantera
        t.poli([(344, -76), (390, -74), (390, 26), (344, 28)], (232, 238, 248), 5)
        # ala cercana y motor bajo ala en comercial
        if privado:
            t.forma([(-50, 8, 1), (118, 8, 1), (-118, 128, 1), (-186, 128, 1)], (210, 218, 236), 8,
                    lambda: t.poli([(-190, 108), (-100, 108), (-100, 134), (-190, 134)], uno))
        else:
            t.forma([(-40, 14, 1), (138, 14, 1), (-106, 146, 1), (-184, 146, 1)], (206, 214, 232), 8)
            t.forma([(16, 48, 1), (134, 48, 1), (144, 88, 1), (22, 88, 1)], (188, 196, 216), 7)
            t.elipse(138, 68, 10, 19, TINTA)

    def crear_con_escudo():
        # armamos el avión al doble con filo manga y pegamos el escudo del club en la cola
        w, h, ox, oy = 1320, 480, 660, 290
        t = Y.Tinta((w * _AB, h * _AB), (_AB, 0, 0, _AB, ox * _AB, oy * _AB))
        pintar(t)
        s = Y.filo(t.s, 6)
        esc = V.insignia(club, 118 if privado else 76)
        cx, cy = round((ox - 504) * _AB), round((oy - 146) * _AB)
        s.blit(esc, esc.get_rect(center=(cx, cy)))
        return s

    clave = ('avion_estrella', getattr(club, 'nombre', ''), uno, dos, privado, tren)
    c.imagen(c.capa(clave, crear_con_escudo), x, y, s / _AB, giro)


def gafas_sol(c: Toma, p: Any, pose: dict, x: float, sube: float = 0, espejo: bool = False, s: float = 1.0) -> None:
    """Gafas oscuras de estrella con brillo manga, pegadas a la cara del muñeco."""
    def pintar(t):
        # coordenadas en el espacio de la cabeza de personajes.py (3/4 mirando a la derecha)
        for pts in ([(-26, -15, 1), (6, -18), (30, -13, 1), (28, 13), (4, 21), (-22, 14, 1)],
                    [(38, -14, 1), (54, -17), (69, -12, 1), (66, 11), (52, 18), (39, 11, 1)]):
            t.forma(pts, (20, 22, 32), 6)
        # destello diagonal blanco en cada cristal
        t.poli([(-14, -10), (-2, -11), (-12, 12), (-20, 10)], (242, 246, 255))
        t.poli([(45, -10), (54, -11), (47, 9), (41, 8)], (242, 246, 255))
        t.linea((28, -6), (40, -6), TINTA, 6)
        t.linea((-62, -6), (-24, -8), TINTA, 8)
    img = _lamina(c, ('gafas_sol',), 170, 90, pintar, 0, 85, 45)
    if img is None or c.s is None:
        return
    from alpha_football.ui import esqueleto as E
    talla = E.TALLAS.get(p.rasgos.get('talla'), 1.0)
    escala = s * (talla ** .3) * Y.ALTO * E.CABEZA / _AB
    cx, cy = c.parte(p, pose, 'cara', x, espejo, sube, s)
    dibujo = pygame.transform.flip(img, True, False) if espejo else img
    giro = pose['ca'] if espejo else -pose['ca']
    c.imagen(dibujo, cx, cy, escala, giro)


def maleta(c: Toma, x: float, y: float, s: float = 1.0, giro: float = 0, lujo: bool = True, ancla: str = 'center') -> None:
    """Maleta de viaje con asa y ruedas: rígida con franja del club (grande) o viajera con calcomanías (barrio)."""
    uno = _color_contraste(c.uno, c.dos)
    base = (48, 54, 76) if lujo else (146, 94, 60)
    sombra = (30, 34, 52) if lujo else (106, 64, 38)

    def pintar(t):
        # asa telescópica arriba
        t.linea((-24, -124), (-24, -166), TINTA, 10)
        t.linea((24, -124), (24, -166), TINTA, 10)
        t.linea((-28, -166), (28, -166), TINTA, 12)
        t.linea((-24, -166), (24, -166), (210, 216, 230), 4)
        # ruedas abajo
        for rx in (-40, 40):
            t.elipse(rx, 4, 14, 14, TINTA)
            t.elipse(rx, 4, 6, 6, (190, 196, 212))
        # cuerpo de la maleta
        t.forma([(-58, -126, 1), (58, -126, 1), (62, -6, 1), (-62, -6, 1)], base, 8, lambda: (
            t.poli([(-70, -130), (-26, -130), (-26, 4), (-70, 4)], sombra),
            t.poli([(-70, -76), (70, -76), (70, -54), (-70, -54)], uno if lujo else (238, 198, 78)),
        ))
        if lujo:
            for y_r in (-104, -32):
                t.linea((-44, y_r), (44, y_r), (92, 100, 126), 5)
        else:
            # calcomanías viajeras
            t.poli([(-40, -112), (-8, -116), (-4, -92), (-36, -88)], (232, 76, 64), 3)
            t.poli([(10, -44), (44, -48), (46, -24), (12, -20)], (90, 174, 232), 3)
    img = _lamina(c, ('maleta', uno, lujo), 170, 220, pintar, 5, 85, 196)
    c.imagen(img, x, y, s / _AB, giro, ancla)


def bufanda_club(c: Toma, club: Any) -> Optional[pygame.Surface]:
    """Bufanda del club abierta para entregar o lucir, cacheada."""
    uno = _color_contraste(c.uno, c.dos)
    dos = c.dos if Y._luz(c.dos) > .18 else (238, 240, 248)
    nombre = (getattr(club, 'nombre_corto', '') or getattr(club, 'nombre', '')).upper()

    def crear():
        s = pygame.Surface((620, 112), pygame.SRCALPHA)
        letra = PAPEL if Y._luz(uno) < .55 else TINTA
        for i in range(9):
            for x in (2, 594):
                pygame.draw.rect(s, TINTA, (x, 12 + i * 10, 24, 8))
                pygame.draw.rect(s, dos, (x + 2, 14 + i * 10, 20, 4))
        pygame.draw.rect(s, TINTA, (22, 6, 576, 98), border_radius=8)
        pygame.draw.rect(s, uno, (28, 12, 564, 86), border_radius=4)
        for x in (48, 82, 514, 548):
            pygame.draw.rect(s, dos, (x, 12, 20, 86))
        M.texto(s, nombre, (310, 56), 58, 'titulo', letra, 'center', 400, 22)
        return s
    return c.capa(('bufanda_avion', nombre, uno, dos), crear)


def fotografos(c: Toma, y: float, prof: float = 1.25, escala: float = 1.15, n: int = 6, desde: float = -9e9) -> None:
    """Fotógrafos de espaldas levantando cámaras con teleobjetivo; se mueven al ritmo de los flashes."""
    ancho_i = round(140 * escala)

    def crear():
        w = n * ancho_i
        h = round(230 * escala)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        chalecos = ((42, 48, 66), (62, 68, 88), (38, 56, 78), (54, 52, 64))
        for i in range(n):
            cx = round((i + .5) * ancho_i)
            cy = round(136 * escala)
            k = escala * (.9 + ruido(i + 19) * .16)
            chaleco = chalecos[i % len(chalecos)]
            # hombros y espalda del fotógrafo (de espaldas)
            pts = [(cx - 42 * k, cy + 90 * k), (cx - 48 * k, cy + 8 * k), (cx - 26 * k, cy - 12 * k),
                   (cx + 26 * k, cy - 12 * k), (cx + 48 * k, cy + 8 * k), (cx + 42 * k, cy + 90 * k)]
            pygame.draw.polygon(s, chaleco, pts)
            pygame.draw.lines(s, TINTA, True, pts, max(3, round(5 * k)))
            # cabeza de espaldas (con gorra en algunos)
            rc = round(25 * k)
            pygame.draw.circle(s, TINTA, (cx, round(cy - 34 * k)), rc + 4)
            pygame.draw.circle(s, (34, 30, 40) if i % 3 else (74, 52, 38), (cx, round(cy - 34 * k)), rc)
            if i % 2 == 0:
                pygame.draw.ellipse(s, (36, 40, 56), (cx - rc - 4, round(cy - 54 * k), (rc + 4) * 2, round(22 * k)))
                pygame.draw.ellipse(s, TINTA, (cx - rc - 4, round(cy - 54 * k), (rc + 4) * 2, round(22 * k)), 3)
            # cámara con flash encima del hombro derecho
            kx, ky = round(cx + 34 * k), round(cy - 44 * k)
            pygame.draw.rect(s, TINTA, (kx - round(22 * k), ky - round(12 * k), round(44 * k), round(30 * k)), border_radius=5)
            pygame.draw.rect(s, (66, 72, 92), (kx - round(17 * k), ky - round(7 * k), round(34 * k), round(20 * k)), border_radius=3)
            # teleobjetivo apuntando hacia adelante/arriba
            pygame.draw.rect(s, TINTA, (kx - round(8 * k), ky - round(34 * k), round(18 * k), round(24 * k)), border_radius=4)
            pygame.draw.rect(s, (226, 232, 246), (kx - round(4 * k), ky - round(30 * k), round(10 * k), round(8 * k)))
            # zapata del flash arriba
            pygame.draw.rect(s, TINTA, (kx - round(14 * k), ky - round(24 * k), round(22 * k), round(12 * k)), border_radius=3)
            pygame.draw.rect(s, (255, 248, 224), (kx - round(10 * k), ky - round(21 * k), round(14 * k), round(6 * k)))
        return s

    img = c.capa(('fotografos', n, escala), crear)
    if img is None or c.s is None or c.t < desde:
        return
    ancho = img.get_width()
    sube = (1 - _rebote_suave((c.t - desde) / 420)) * 220 if desde > -1e6 else 0
    dy = abs(math.sin(c.t / 340 + 1.1)) * 10
    if n <= 2:
        # pocos fotógrafos (club de barrio): se colocan fijos sin repetir en toda la pantalla
        x0 = round(140 - (c.cx - 640) * c.z * prof * .3 + c.dx * prof)
        c.s.blit(img, (x0, round(y - 136 * escala - dy + sube + c.dy * prof)))
        return
    x = (-(c.cx - 640) * c.z * prof + c.dx * prof) % ancho - ancho
    while x < c.s.get_width():
        c.s.blit(img, (round(x), round(y - 136 * escala - dy + sube + c.dy * prof)))
        x += ancho


def _rebote_suave(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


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


def tablero(c: Toma, x: float, y: float, n: Any, s: float = 1.0, sale: Any = None) -> None:
    """El tablero electrónico del cambio: en rojo el número que sale y en verde el que entra (sin `sale`, solo el verde)."""
    def crear():
        w = 330 if sale is None else 470
        q = pygame.Surface((w, 220), pygame.SRCALPHA)
        pygame.draw.rect(q, TINTA, (0, 0, w, 220), border_radius=22)
        pygame.draw.rect(q, (62, 68, 90), (8, 8, w - 16, 204), border_radius=16)
        celdas = [(n, 1, (90, 255, 120), (6, 24, 12), (30, 110, 50))]
        if sale is not None:
            celdas.insert(0, (sale, -1, (255, 92, 78), (32, 8, 10), (128, 30, 30)))
        ancho = (w - 44 - 12 * (len(celdas) - 1)) // len(celdas)
        for i, (num, lado, luz, fondo, sombra) in enumerate(celdas):
            r = pygame.Rect(22 + i * (ancho + 12), 24, ancho, 172)
            pygame.draw.rect(q, fondo, r, border_radius=8)
            cx, cy = r.right - 24, r.y + 24                     # la flecha: baja quien sale, sube quien entra
            pygame.draw.polygon(q, luz, [(cx - 12, cy + 8 * lado), (cx + 12, cy + 8 * lado), (cx, cy - 11 * lado)])
            for d, color in ((4, sombra), (0, luz)):
                M.texto(q, num, (r.centerx, r.centery + 8 + d), 142, 'titulo', color, 'center', ancho - 20, 60)
        return q
    c.luz(x, y, 280 * s, (30, 120, 50) if sale is None else (90, 90, 60), .8)
    c.imagen(c.capa(('tablero', n, sale), crear), x, y, s)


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

