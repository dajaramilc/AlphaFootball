# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS COPAS
Una copa para cada liga, cada copa nacional y cada torneo internacional, inspirada en la de verdad: el plato de Alemania, el
hexágono de Francia, la corona de Inglaterra, el balón con alas de cóndor de Ecuador… Dibujos propios, hechos con código.

- codigo(clase, pais): 'liga:premier', 'liga2:laliga', 'nac:alemania'… Las internacionales se llaman como siempre.
- dibujar(t, codigo, uno, dos): la pinta con la pluma de muneco.py, con la base en (0, 0). Mide alto_de(codigo).
- imagen(codigo, alto, color, halo): lista para poner en una pantalla o una noticia; sin color, en grises de tinta.
"""
from __future__ import annotations

import math

import pygame

from alpha_football.ui import manga as M
from alpha_football.ui import muneco as Y
from alpha_football.ui.muneco import PAPEL, TINTA

# cada metal: luz, claro, medio y sombra
ORO = ((255, 246, 200), (255, 206, 72), (218, 150, 34), (150, 92, 16))
PLATA = ((255, 255, 255), (226, 232, 244), (160, 172, 198), (92, 104, 134))
BRONCE = ((255, 220, 184), (224, 150, 92), (172, 100, 58), (108, 58, 34))
MADERA = ((178, 116, 70), (126, 72, 40), (92, 50, 28), (62, 32, 18))
NEGRO = ((96, 92, 108), (46, 42, 52), (32, 28, 38), (20, 18, 24))
VERDE = ((120, 214, 150), (30, 132, 84), (18, 98, 62), (10, 62, 42))
AZUL = ((130, 170, 240), (44, 84, 176), (28, 58, 132), (16, 34, 84))
MARMOL = ((255, 250, 246), (224, 206, 200), (186, 160, 156), (130, 104, 104))
CELESTE, ROJO, AMARILLO, BLANCO = (120, 190, 236), (214, 38, 46), (255, 208, 40), (250, 250, 250)
BANDERA = {'premier': (BLANCO, ROJO, BLANCO), 'laliga': (ROJO, AMARILLO, ROJO), 'seriea': ((24, 140, 74), BLANCO, ROJO), 'brasil': ((20, 146, 74), AMARILLO, (36, 70, 160)),
           'argentina': (CELESTE, BLANCO, CELESTE), 'betplay': (AMARILLO, (30, 70, 170), ROJO), 'uruguay': (BLANCO, CELESTE, BLANCO), 'ecuador': (AMARILLO, (30, 80, 180), ROJO),
           'alemania': ((30, 28, 32), ROJO, AMARILLO), 'francia': ((30, 66, 160), BLANCO, ROJO), 'arabia': ((16, 124, 70), BLANCO, (16, 124, 70)), 'mls': ((36, 62, 140), BLANCO, ROJO)}
W, H = 300, 330                                             # la caja del dibujo; la base queda a 10 del borde


# ════════════════════════════════════════════════════════════ las piezas
def _curva(pts: list, pasos: int = 8) -> list:
    """Curva suave por los puntos (y, radio)."""
    n, fuera = len(pts), []
    for i in range(n - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for k in range(pasos):
            u = k / pasos
            fuera.append(tuple(.5 * (2 * b[e] + (c[e] - a[e]) * u + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * u * u
                                     + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * u ** 3) for e in (0, 1)))
    return fuera + [pts[-1]]


def torno(t, perfil: list, metal=PLATA, w: float = 6, recto: bool = False, dentro=None, x: float = 0) -> None:
    """Una pieza de revolución, de arriba abajo: `perfil` son sus (y, radio). La luz entra por la izquierda."""
    lado = perfil if recto else _curva(perfil)

    def franja(a, b):
        return [(x + r * a, y) for y, r in lado] + [(x + r * b, y) for y, r in reversed(lado)]

    def luces():
        for a, b, k in ((-1, -.84, 2), (-.62, -.3, 0), (.26, .56, 2), (.56, .86, 3), (.86, 1, 2)):
            t.poli(franja(a, b), metal[k])
        if dentro:
            dentro()
    t.cruda(franja(-1, 1), metal[1], w, luces)


def boca(t, y: float, r: float, metal=PLATA) -> None:
    """El borde de arriba, visto un poco desde encima."""
    t.elipse(0, y, r + 4, r * .2 + 4, TINTA)
    t.elipse(0, y, r - 1, r * .2, metal[0])
    t.elipse(0, y + 1, r - 8, r * .2 - 3, metal[3])


def asas(t, pts: list, g: float, metal=PLATA) -> None:
    for s in (-1, 1):
        q = [(s * x, y) for x, y in pts]
        t.pincel(q, g)
        t.pincel(q, g - 9, metal[1] if s < 0 else metal[2])
        t.pincel([(x - g * .1, y - g * .08) for x, y in q], max(2, (g - 9) * .3), metal[0])


def anillo(t, y: float, r: float, alto: float, color, w: float = 4) -> None:
    """Una faja alrededor de la pieza; `color` es un metal o un color liso."""
    if isinstance(color[0], tuple):
        torno(t, [(y - alto / 2, r), (y + alto / 2, r)], color, w, True)
    else:
        t.poli([(-r, y - alto / 2), (r, y - alto / 2), (r, y + alto / 2), (-r, y + alto / 2)], color, w)
        t.poli([(-r * .6, y - alto / 2 + 2), (-r * .34, y - alto / 2 + 2), (-r * .34, y + alto / 2 - 2), (-r * .6, y + alto / 2 - 2)], tuple(min(255, v + 60) for v in color))


def tricolor(t, y: float, r: float, alto: float, pais: str) -> None:
    for i, color in enumerate(BANDERA.get(pais, (ROJO, BLANCO, ROJO))):
        anillo(t, y + (i - 1) * alto / 3, r, alto / 3, color, 2.4)


def grabado(t, y: float, r: float, filas: int, color, paso: float = 9) -> None:
    """Los nombres de los campeones: rayitas que no se alcanzan a leer."""
    for f in range(filas):
        x = -r * .84
        i = 0
        while x < r * .8:
            largo = 6 + (i * 7 + f * 5) % 11
            t.linea((x, y + f * paso), (min(r * .84, x + largo), y + f * paso), color, 2.4)
            x += largo + 5
            i += 1


def estrella(t, x: float, y: float, r: float, color, w: float = 2.4) -> None:
    t.poli([(x + math.sin(i * math.pi / 5) * r * (.42 if i % 2 else 1), y - math.cos(i * math.pi / 5) * r * (.42 if i % 2 else 1)) for i in range(10)], color, w)


def bola(t, x: float, y: float, r: float, metal=PLATA, gajos=None) -> None:
    """Un balón de metal."""
    n, oscuro = 28, gajos or metal[3]
    aro = [(x + math.cos(i * 2 * math.pi / n) * r, y + math.sin(i * 2 * math.pi / n) * r) for i in range(n)]

    def dentro():
        t.elipse(x + r * .16, y + r * .18, r * .98, r * .98, metal[2])
        t.elipse(x - r * .1, y - r * .1, r * .92, r * .92, metal[1])
        penta = lambda cx, cy, q, g: [(cx + math.sin(g + j * 2 * math.pi / 5) * q, cy - math.cos(g + j * 2 * math.pi / 5) * q) for j in range(5)]
        t.poli(penta(x, y, r * .34, 0), oscuro)
        for j in range(5):
            a = j * 2 * math.pi / 5
            t.linea((x + math.sin(a) * r * .34, y - math.cos(a) * r * .34), (x + math.sin(a) * r * .72, y - math.cos(a) * r * .72), oscuro, r * .07)
            t.poli(penta(x + math.sin(a) * r * .94, y - math.cos(a) * r * .94, r * .3, a + math.pi), oscuro)
        t.elipse(x - r * .42, y - r * .46, r * .2, r * .13, PAPEL)
    t.cruda(aro, metal[1], 5, dentro)


def peana(t, r: float, alto: float, material=NEGRO, placa=ORO, cuello: float = .86) -> None:
    """El pie, con su placa."""
    torno(t, [(-alto, r * cuello), (0, r)], material, 6, True)
    if placa:
        t.poli([(-r * .44, -alto * .74), (r * .44, -alto * .74), (r * .46, -alto * .26), (-r * .46, -alto * .26)], placa[1], 2.4)
        grabado(t, -alto * .56, r * .44, 1, placa[3])


def cintas(t, x: float, y: float, uno, dos, largo: float = 104) -> None:
    """Las del campeón, colgadas de las asas."""
    for s, color in ((-1, uno), (1, dos)):
        t.forma([(s * (x - 9), y, 1), (s * (x + 9), y + 2, 1), (s * (x + 24), y + largo * .56), (s * (x + 13), y + largo, 1), (s * (x + 3), y + largo * .9, 1),
                 (s * (x - 9), y + largo * .98, 1), (s * (x + 3), y + largo * .54)], color, 4)


def sol(t, x: float, y: float, r: float) -> None:
    for i in range(12):
        a = i * math.pi / 6
        t.poli([(x + math.cos(a - .16) * r * .6, y + math.sin(a - .16) * r * .6), (x + math.cos(a) * r, y + math.sin(a) * r), (x + math.cos(a + .16) * r * .6, y + math.sin(a + .16) * r * .6)], ORO[1], 1.6)
    t.elipse(x, y, r * .6 + 2, r * .6 + 2, TINTA)
    t.elipse(x, y, r * .6, r * .6, ORO[1])
    t.elipse(x - r * .16, y - r * .18, r * .24, r * .18, ORO[0])


# ════════════════════════════════════════════════════════════ las ligas
def _inglaterra(t, uno, dos):
    """Urna de plata, base de malaquita, leones en las asas y la corona de oro por tapa."""
    peana(t, 62, 50, VERDE, PLATA, .94)
    anillo(t, -54, 62, 12, PLATA)
    torno(t, [(-98, 15), (-84, 13), (-70, 30), (-60, 50)], PLATA)
    asas(t, [(46, -186), (92, -196), (90, -146), (34, -112)], 19, PLATA)
    torno(t, [(-204, 52), (-176, 58), (-140, 50), (-112, 26), (-96, 14)], PLATA, dentro=lambda: (anillo(t, -178, 60, 9, ORO[1], 2), grabado(t, -156, 40, 2, PLATA[3])))
    for s in (-1, 1):                                       # las cabezas de león
        x = s * 84
        t.poli([(x + math.sin(i * math.pi / 9) * (23 if i % 2 else 16), -194 - math.cos(i * math.pi / 9) * (23 if i % 2 else 16)) for i in range(18)], ORO[3], 4)
        t.forma([(x - 12, -204), (x, -209), (x + 12, -204), (x + 9, -188), (x, -178), (x - 9, -188)], ORO[1], 3)
        t.poli([(x - 5, -192), (x + 5, -192), (x, -186)], TINTA)
        t.linea((x, -187), (x, -181), TINTA, 2)
        for d in (-6, 6):
            t.elipse(x + d, -198, 2.2, 2.2, TINTA)
    torno(t, [(-226, 34), (-216, 50), (-204, 56)], PLATA)
    t.forma([(-40, -224, 1), (-50, -272, 1), (-28, -250), (-22, -290, 1), (0, -252), (22, -290, 1), (28, -250), (50, -272, 1), (40, -224, 1)], ORO[1], 6,
            lambda: (t.poli([(8, -300), (60, -300), (60, -220), (18, -220)], ORO[2]), t.poli([(-34, -280), (-22, -280), (-18, -226), (-30, -226)], ORO[0])))
    anillo(t, -226, 42, 12, ORO)
    for x, y, color in ((-50, -274, ROJO), (-22, -292, uno), (22, -292, dos), (50, -274, ROJO)):
        t.elipse(x, y, 8, 8, TINTA)
        t.elipse(x, y, 5, 5, ORO[0] if sum(color) > 720 else color)
    cintas(t, 74, -140, uno, dos, 116)


def _espana(t, uno, dos):
    """Plata maciza, más ancha que alta: gran cuenco, asas en voluta y el escudo al frente."""
    peana(t, 60, 40, MADERA, PLATA)
    torno(t, [(-92, 16), (-74, 14), (-58, 26), (-40, 50)], PLATA)
    anillo(t, -84, 20, 9, ORO)
    asas(t, [(66, -196), (124, -214), (128, -158), (98, -128), (40, -110)], 20, PLATA)
    for s in (-1, 1):                                       # la voluta
        t.elipse(s * 104, -190, 13, 13, TINTA)
        t.elipse(s * 104, -190, 8, 8, PLATA[1])
    torno(t, [(-222, 88), (-208, 76), (-176, 74), (-138, 60), (-108, 32), (-90, 16)], PLATA,
          dentro=lambda: (anillo(t, -194, 90, 12, ORO[1], 2), grabado(t, -126, 34, 2, PLATA[3], 8)))
    boca(t, -222, 88)
    t.forma([(-24, -182, 1), (24, -182, 1), (24, -156), (0, -134, 1), (-24, -156)], ROJO, 4, lambda: (t.poli([(-8, -190), (8, -190), (8, -130), (-8, -130)], AMARILLO)))
    cintas(t, 106, -150, uno, dos, 110)


def _italia(t, uno, dos):
    """De oro y piedra azul: los nombres en la base, los atletas en relieve y la copa abierta arriba."""
    torno(t, [(-52, 62), (-48, 66), (-6, 72), (0, 72)], ORO, recto=True, dentro=lambda: grabado(t, -40, 64, 4, ORO[3]))
    anillo(t, -60, 56, 16, AZUL)
    torno(t, [(-150, 30), (-110, 30), (-68, 46)], ORO, dentro=lambda: [t.pincel([(x, -76), (x + 5, -100), (x - 3, -120), (x + 8, -138)], 7, ORO[3]) for x in (-26, -9, 9, 26)])
    anillo(t, -156, 36, 15, AZUL)
    torno(t, [(-236, 82), (-216, 66), (-190, 44), (-164, 32)], ORO, dentro=lambda: [t.linea((x * .42, -166), (x, -236), ORO[3], 2.6) for x in range(-78, 79, 13)])
    boca(t, -236, 82, ORO)
    tricolor(t, -110, 32, 12, 'seriea')
    cintas(t, 44, -168, uno, dos, 90)


def _brasil(t, uno, dos):
    """Dorada, de base verde: dos láminas que suben girando y abrazan el balón de plata."""
    peana(t, 62, 44, VERDE, ORO, .8)
    anillo(t, -48, 44, 9, PLATA)
    for s in (1, -1):
        met = ORO[2] if s > 0 else ORO[1]
        t.forma([(s * 34, -50, 1), (s * -10, -52, 1), (s * -26, -104), (s * 14, -150), (s * 58, -196), (s * 62, -262, 1), (s * 88, -204), (s * 78, -150), (s * 26, -106)], met, 6,
                lambda s=s: t.forma([(s * 20, -56), (s * 8, -104), (s * 46, -150), (s * 72, -196), (s * 66, -262), (s * 90, -200), (s * 74, -146), (s * 34, -102)], ORO[0] if s < 0 else ORO[3], 0))
    bola(t, 0, -206, 46, PLATA, VERDE[1])
    for i in range(5):
        estrella(t, (i - 2) * 17, -274 + abs(i - 2) * 6, 8, ORO[1])
    cintas(t, 58, -140, uno, dos, 92)


def _argentina(t, uno, dos):
    """Una flauta altísima de plata con la faja celeste y blanca dando la vuelta, y el sol al frente."""
    peana(t, 56, 40, NEGRO, PLATA)
    torno(t, [(-60, 26), (-48, 34), (-40, 48)], PLATA)
    perfil = [(-292, 66), (-250, 52), (-190, 36), (-130, 26), (-90, 22), (-58, 28)]

    def faja():
        for k, color in enumerate((CELESTE, BLANCO, CELESTE)):
            t.pincel([(-80, -112 - k * 13), (-10, -130 - k * 13), (40, -190 - k * 13), (90, -262 - k * 13)], 14, color)
    torno(t, perfil, PLATA, dentro=faja)
    boca(t, -292, 66)
    sol(t, -4, -226, 27)
    asas(t, [(46, -246), (82, -238), (74, -176), (28, -140)], 13, ORO)
    cintas(t, 74, -196, uno, dos, 104)


def _colombia(t, uno, dos):
    """Columna dorada con las tres franjas, el balón arriba y la estrella que todos quieren bordar."""
    peana(t, 64, 42, NEGRO, ORO)
    torno(t, [(-150, 24), (-120, 18), (-80, 24), (-42, 50)], ORO)
    tricolor(t, -92, 23, 30, 'betplay')
    for s in (-1, 1):
        t.forma([(s * 12, -140, 1), (s * 32, -138, 1), (s * 62, -176), (s * 66, -226, 1), (s * 48, -222, 1), (s * 40, -180)], ORO[1] if s < 0 else ORO[2], 5)
    bola(t, 0, -204, 48, ORO, (120, 72, 12))
    estrella(t, 0, -276, 27, ORO[1], 5)
    estrella(t, -3, -278, 12, ORO[0], 0)
    cintas(t, 34, -136, uno, dos, 88)


def _uruguay(t, uno, dos):
    """La de toda la vida: ánfora de plata con tapa, orejas grandes y la franja celeste."""
    peana(t, 54, 46, MADERA, PLATA)
    torno(t, [(-88, 14), (-70, 14), (-54, 28), (-46, 44)], PLATA)
    asas(t, [(44, -212), (104, -232), (108, -158), (28, -112)], 18, PLATA)
    torno(t, [(-222, 54), (-190, 60), (-146, 48), (-108, 24), (-86, 14)], PLATA, dentro=lambda: [anillo(t, -190 + i * 11, 66, 11, c_, 0) for i, c_ in enumerate((CELESTE, BLANCO, CELESTE, BLANCO, CELESTE))])
    torno(t, [(-262, 10), (-250, 26), (-234, 46), (-222, 58)], PLATA)
    torno(t, [(-280, 6), (-272, 11), (-262, 7)], ORO, 4)
    sol(t, 0, -168, 24)
    cintas(t, 88, -166, uno, dos, 106)


def _ecuador(t, uno, dos):
    """El balón de oro con las alas del cóndor abiertas a los lados."""
    peana(t, 62, 40, NEGRO, ORO)
    tricolor(t, -50, 50, 20, 'ecuador')
    torno(t, [(-132, 20), (-100, 14), (-76, 24), (-60, 46)], ORO)
    for s in (-1, 1):                                       # cada ala, pluma por pluma
        for i in range(6):
            a = math.radians(24 + i * 14)
            largo = 146 - i * 13
            x0, y0 = s * 14, -124 - i * 5
            x1, y1 = x0 + s * math.cos(a) * largo * .84, y0 - math.sin(a) * largo * 1.12
            t.forma([(x0, y0 + 8, 1), ((x0 + x1) / 2 + s * 14, (y0 + y1) / 2 + 13), (x1, y1, 1), ((x0 + x1) / 2 - s * 6, (y0 + y1) / 2 - 11), (x0, y0 - 8, 1)],
                    (ORO[1], ORO[2])[i % 2] if s < 0 else (ORO[2], ORO[3])[i % 2], 4)
    bola(t, 0, -190, 50, ORO, (120, 72, 12))
    cintas(t, 40, -118, uno, dos, 82)


def _plato(t, metal, piedra, r: float):
    y = -r - 6
    aro = lambda q: [(math.cos(i * 2 * math.pi / 40) * q, y + math.sin(i * 2 * math.pi / 40) * q) for i in range(40)]

    def dentro():
        t.poli([(-r, y + r), (-r, y - r * .2), (r * .2, y - r), (-r, y - r)], metal[0])
        t.poli([(r, y - r * .1), (r, y + r), (-r * .1, y + r)], metal[2])
        for q in (.9, .72, .54):
            for i in range(int(46 * q)):                    # los campeones, grabados alrededor
                a = i * 2 * math.pi / int(46 * q)
                t.linea((math.cos(a) * r * q, y + math.sin(a) * r * q), (math.cos(a) * r * (q - .11), y + math.sin(a) * r * (q - .11)), metal[3], 2.2)
    t.cruda(aro(r), metal[1], 7, dentro)
    t.cruda(aro(r * .77), None, 3)
    t.cruda(aro(r * .59), None, 3)
    for i in range(11):
        a = i * 2 * math.pi / 11 + .28
        q = r * (.95 if i % 2 else .68)
        t.elipse(math.cos(a) * q * .97, y + math.sin(a) * q * .97, 9, 9, TINTA)
        t.elipse(math.cos(a) * q * .97, y + math.sin(a) * q * .97, 6, 6, piedra[1])
        t.elipse(math.cos(a) * q * .97 - 2, y + math.sin(a) * q * .97 - 2, 2, 2, piedra[0])
    t.cruda(aro(r * .4), ORO[1], 5, lambda: (t.poli([(0, y - r), (r, y - r), (r, y + r), (r * .1, y + r)], ORO[2]), t.poli([(-r * .3, y - r), (-r * .16, y - r), (-r * .2, y + r), (-r * .34, y + r)], ORO[0])))
    t.cruda(aro(r * .29), None, 2.4)
    bola(t, 0, y, r * .2, PLATA, TINTA)


def _alemania(t, uno, dos):
    """No es una copa: es un plato de plata con los nombres de todos los campeones y piedras verdes."""
    cintas(t, 88, -92, uno, dos, 96)
    _plato(t, PLATA, VERDE, 124)


def _francia(t, uno, dos):
    """El hexágono: un marco de plata con el hueco también de seis lados."""
    peana(t, 58, 26, NEGRO, PLATA)
    y, hexa = -146, lambda q, giro=0.0: [(math.sin(i * math.pi / 3 + giro) * q, -146 - math.cos(i * math.pi / 3 + giro) * q) for i in range(6)]
    fuera, dentro_ = hexa(120), hexa(54, .3)
    tonos = (PLATA[1], PLATA[2], PLATA[3], PLATA[2], PLATA[0], PLATA[1])
    t.poli([(x * 1.05, y + (q - y) * 1.05) for x, q in fuera], TINTA)
    for i in range(6):                                      # cada cara con su propia luz
        j = (i + 1) % 6
        t.poli([fuera[i], fuera[j], dentro_[j], dentro_[i]], tonos[i], 4)
        m = [((fuera[i][e] + dentro_[i][e]) / 2, (fuera[j][e] + dentro_[j][e]) / 2) for e in (0, 1)]
        t.linea((m[0][0], m[1][0]), (m[0][1], m[1][1]), PAPEL if i in (0, 4, 5) else PLATA[3], 3)
    t.poli(dentro_, (34, 42, 70), 6)
    bola(t, 0, y, 30, ORO, (120, 72, 12))
    cintas(t, 78, -108, uno, dos, 92)


def _palma(t, x: float, y: float, k: float, color) -> None:
    """La palmera sobre las dos espadas."""
    with t.con(x, y, 0, k):
        for s in (-1, 1):
            t.pincel([(s * -30, 14), (0, 25), (s * 32, 8)], 5, color)
            t.linea((s * -22, 22), (s * -28, 6), color, 4)
        t.pincel([(0, 14), (0, -14)], 6, color)
        for a in (-80, -48, -18, 18, 48, 80):
            r = math.radians(a)
            t.pincel([(0, -14), (math.sin(r) * 15, -18 - math.cos(r) * 15), (math.sin(r) * 27, -10 - math.cos(r) * 10)], 5, color)


def _arabia(t, uno, dos):
    """Copa de oro con las hojas de palma por asas y la faja verde."""
    peana(t, 60, 42, NEGRO, ORO)
    torno(t, [(-104, 14), (-76, 14), (-56, 32), (-42, 50)], ORO)
    for s in (-1, 1):
        for i in range(4):
            t.forma([(s * 30, -118 - i * 14, 1), (s * (84 + i * 8), -136 - i * 34), (s * (96 + i * 7), -176 - i * 34, 1), (s * (68 + i * 4), -160 - i * 24), (s * 34, -132 - i * 16, 1)],
                    ORO[1] if (s < 0) == (i % 2 == 0) else ORO[2], 4)
    torno(t, [(-268, 70), (-236, 60), (-190, 56), (-140, 38), (-104, 14)], ORO, dentro=lambda: anillo(t, -196, 72, 54, VERDE[1], 3))
    boca(t, -268, 70, ORO)
    _palma(t, 0, -196, 1.0, ORO[0])
    cintas(t, 66, -140, uno, dos, 84)


def _estados_unidos(t, uno, dos):
    """Cuenco de plata apoyado sobre un balón, con asas acanaladas y base redonda de madera negra."""
    peana(t, 66, 34, NEGRO, None)
    anillo(t, -32, 60, 13, PLATA)
    grabado(t, -32, 54, 1, PLATA[3])
    asas(t, [(66, -248), (112, -238), (100, -170), (44, -112)], 21, PLATA)
    for s in (-1, 1):
        t.pincel([(s * 70, -246), (s * 106, -234), (s * 95, -172), (s * 48, -118)], 3, PLATA[3])
    bola(t, 0, -84, 46, PLATA, TINTA)
    torno(t, [(-278, 88), (-256, 78), (-206, 72), (-160, 50), (-124, 22)], PLATA, dentro=lambda: (anillo(t, -222, 90, 5, PLATA[3], 0), anillo(t, -190, 90, 4, PLATA[3], 0)))
    boca(t, -278, 88)
    for i in range(3):
        estrella(t, (i - 1) * 32, -206, 12, uno if i == 1 else PLATA[0])
    cintas(t, 84, -156, uno, dos, 104)


# ════════════════════════════════════════════════════════════ las copas nacionales
def _fa(t, uno, dos):
    """La más vieja del mundo: plata labrada, tapa con remate y pedestal negro con dos fajas."""
    peana(t, 60, 58, NEGRO, None, .92)
    for y in (-42, -20):
        anillo(t, y, 59, 13, PLATA, 3)
        grabado(t, y, 52, 1, PLATA[3])
    torno(t, [(-100, 13), (-82, 13), (-66, 30), (-58, 48)], PLATA)
    asas(t, [(46, -208), (92, -226), (88, -160), (62, -136), (28, -124)], 15, PLATA)
    torno(t, [(-216, 48), (-190, 58), (-152, 48), (-118, 24), (-98, 13)], PLATA, dentro=lambda: [t.pincel([(x, -200), (x + 9, -180), (x - 5, -160), (x + 4, -138)], 4, PLATA[2]) for x in range(-44, 45, 15)])
    torno(t, [(-256, 9), (-244, 26), (-228, 40), (-216, 52)], PLATA)
    torno(t, [(-288, 4), (-276, 12), (-264, 6), (-256, 10)], PLATA, 4)
    cintas(t, 76, -168, uno, dos, 116)


def _rey(t, uno, dos):
    """Copa del Rey: ancha y repujada, con las cintas rojas y gualdas."""
    peana(t, 62, 48, MADERA, PLATA)
    torno(t, [(-104, 18), (-84, 15), (-64, 34), (-48, 54)], PLATA)
    asas(t, [(60, -240), (122, -262), (116, -188), (82, -160), (32, -126)], 17, PLATA)
    torno(t, [(-272, 74), (-256, 62), (-216, 66), (-170, 56), (-128, 30), (-102, 18)], PLATA,
          dentro=lambda: [t.elipse(x, -196, 9, 14, PLATA[2]) for x in range(-50, 51, 20)])
    anillo(t, -238, 64, 13, ORO)
    boca(t, -272, 74)
    t.forma([(-18, -224, 1), (-22, -206), (0, -178, 1), (22, -206), (18, -224, 1)], ORO[1], 4, lambda: t.poli([(4, -230), (30, -230), (30, -170), (2, -170)], ORO[2]))
    for s in (-1, 1):
        t.forma([(s * 90, -186, 1), (s * 108, -184, 1), (s * 122, -124), (s * 112, -70, 1), (s * 94, -76, 1), (s * 104, -124)], ROJO, 4, lambda s=s: t.pincel([(s * 99, -190), (s * 113, -124), (s * 103, -66)], 8, AMARILLO))


def _coppa(t, uno, dos):
    """Coppa Italia: de oro, baja y abierta, con el tricolor en el pie."""
    peana(t, 64, 34, NEGRO, ORO)
    torno(t, [(-112, 18), (-80, 16), (-54, 36), (-34, 54)], ORO)
    tricolor(t, -46, 47, 18, 'seriea')
    torno(t, [(-226, 98), (-206, 84), (-168, 62), (-136, 38), (-110, 18)], ORO, dentro=lambda: [t.linea((x * .3, -112), (x, -226), ORO[2], 5) for x in range(-90, 91, 20)])
    anillo(t, -112, 24, 11, AZUL)
    boca(t, -226, 98, ORO)
    estrella(t, 0, -178, 22, PLATA[1], 4)
    cintas(t, 56, -152, uno, dos, 84)


def _do_brasil(t, uno, dos):
    """Copa do Brasil: tres anillos que suben, uno por cada color, y el cuenco dorado."""
    peana(t, 58, 42, NEGRO, ORO)
    for i, color in enumerate((VERDE, ORO, AZUL)):
        anillo(t, -56 - i * 24, 42 - i * 7, 20, color)
    asas(t, [(54, -236), (98, -222), (74, -164), (30, -132)], 16, ORO)
    torno(t, [(-256, 68), (-226, 60), (-180, 48), (-142, 30), (-116, 24)], ORO)
    boca(t, -256, 68, ORO)
    bola(t, 0, -198, 27, PLATA, VERDE[1])
    cintas(t, 72, -166, uno, dos, 100)


def _copa_argentina(t, uno, dos):
    """Copa Argentina: plata fina con la escarapela."""
    peana(t, 56, 46, MADERA, PLATA)
    torno(t, [(-112, 11), (-86, 13), (-62, 30), (-46, 46)], PLATA)
    asas(t, [(42, -240), (90, -240), (82, -172), (24, -130)], 13, PLATA)
    torno(t, [(-266, 56), (-230, 50), (-180, 46), (-138, 26), (-110, 11)], PLATA, dentro=lambda: grabado(t, -162, 34, 2, PLATA[3]))
    boca(t, -266, 56)
    for r, color in ((25, CELESTE), (17, BLANCO), (9, CELESTE)):
        t.elipse(0, -206, r + 2.4, r + 2.4, TINTA)
        t.elipse(0, -206, r, r, color)
    cintas(t, 76, -178, CELESTE, dos, 104)


def _copa_colombia(t, uno, dos):
    """Copa Colombia: plata, asas cuadradas y el tricolor en el borde."""
    peana(t, 58, 44, NEGRO, PLATA)
    torno(t, [(-98, 18), (-76, 16), (-58, 32), (-44, 50)], PLATA)
    asas(t, [(56, -214), (100, -216), (100, -156), (42, -132)], 16, ORO)
    torno(t, [(-240, 72), (-204, 64), (-156, 52), (-120, 30), (-96, 18)], PLATA)
    tricolor(t, -212, 66, 27, 'betplay')
    boca(t, -240, 72)
    estrella(t, 0, -164, 21, ORO[1], 4)
    cintas(t, 88, -162, uno, dos, 100)


def _copa_uruguay(t, uno, dos):
    """Copa Uruguay: dorada, chata y celeste."""
    peana(t, 58, 44, MADERA, ORO)
    torno(t, [(-92, 16), (-72, 16), (-54, 34), (-44, 48)], ORO)
    asas(t, [(60, -188), (110, -196), (104, -138), (40, -110)], 17, ORO)
    torno(t, [(-208, 76), (-178, 66), (-136, 50), (-108, 28), (-90, 16)], ORO, dentro=lambda: anillo(t, -168, 80, 24, CELESTE, 3))
    boca(t, -208, 76, ORO)
    sol(t, 0, -168, 19)
    cintas(t, 90, -142, uno, dos, 90)


def _copa_ecuador(t, uno, dos):
    """Mitad y mitad: un lado de oro, el otro de plata y la línea en todo el medio."""
    peana(t, 60, 42, NEGRO, PLATA)
    asas(t, [(54, -224), (104, -226), (96, -160), (36, -122)], 17, ORO)
    perfil = [(-250, 70), (-214, 62), (-164, 50), (-124, 28), (-96, 15), (-70, 16), (-54, 34), (-42, 52)]
    torno(t, perfil, ORO, dentro=lambda: (t.poli([(0, -260), (90, -260), (90, 0), (0, 0)], PLATA[1]), t.poli([(34, -260), (90, -260), (90, -40), (10, -40)], PLATA[2]),
                                          t.linea((0, -260), (0, 0), ROJO, 5)))
    boca(t, -250, 70, ORO)
    cintas(t, 84, -166, uno, dos, 100)


def _pokal(t, uno, dos):
    """DFB-Pokal: cáliz de oro sobre un pie en escalones, con piedras verdes."""
    torno(t, [(-60, 40), (-44, 58), (-14, 70), (0, 74)], ORO, dentro=lambda: grabado(t, -40, 58, 4, ORO[3], 10))
    anillo(t, -62, 42, 9, VERDE)
    torno(t, [(-136, 20), (-112, 15), (-84, 18), (-66, 38)], ORO)
    torno(t, [(-124, 22), (-114, 26), (-104, 22)], VERDE, 4)
    torno(t, [(-280, 58), (-250, 54), (-196, 52), (-158, 42), (-134, 20)], ORO, dentro=lambda: [t.linea((x, -270), (x * .8, -146), ORO[2], 3) for x in range(-48, 49, 12)])
    for y, n in ((-250, 5), (-176, 4)):
        for i in range(n):
            x = (i - (n - 1) / 2) * 22
            t.elipse(x, y, 8, 8, TINTA)
            t.elipse(x, y, 5, 5, VERDE[1])
            t.elipse(x - 1.6, y - 1.6, 1.8, 1.8, VERDE[0])
    t.forma([(-19, -232, 1), (19, -232, 1), (17, -208), (0, -192, 1), (-17, -208)], PLATA[1], 3.4, lambda: t.pincel([(-9, -222), (0, -204), (9, -222)], 6, NEGRO[1]))
    boca(t, -280, 58, ORO)
    cintas(t, 34, -140, uno, dos, 104)


def _coupe(t, uno, dos):
    """Coupe de France: plata rechoncha sobre un bloque de mármol."""
    peana(t, 78, 56, MARMOL, PLATA, .96)
    torno(t, [(-92, 20), (-76, 20), (-58, 52)], PLATA)
    asas(t, [(60, -196), (106, -206), (106, -138), (46, -112)], 20, PLATA)
    torno(t, [(-222, 66), (-204, 60), (-168, 70), (-126, 52), (-92, 20)], PLATA, dentro=lambda: [t.poli([(x, -180), (x + 13, -180), (x + 9, -118), (x + 2, -118)], PLATA[2]) for x in range(-62, 62, 20)])
    tricolor(t, -198, 62, 18, 'francia')
    boca(t, -222, 66)
    cintas(t, 92, -150, uno, dos, 98)


def _copa_del_rey_saudi(t, uno, dos):
    """El balón de oro y malaquita sostenido por cuatro brazos."""
    peana(t, 64, 40, VERDE, ORO)
    anillo(t, -44, 50, 9, ORO)
    for x, k in ((26, 2), (-26, 2), (62, 1), (-62, 1)):
        t.forma([(x * .4 - 9, -48, 1), (x * .4 + 9, -48, 1), (x * .9 + 8, -112), (x * 1.24, -190, 1), (x * 1.06 - 6, -190, 1), (x * .7, -112)], ORO[k], 5)
    bola(t, 0, -200, 66, ORO, VERDE[1])
    t.elipse(0, -122, 32, 32, TINTA)
    t.elipse(0, -122, 27, 27, VERDE[1])
    _palma(t, 0, -122, .72, ORO[0])
    cintas(t, 62, -116, uno, dos, 84)


def _open(t, uno, dos):
    """US Open Cup: plata alta con un jugador en la tapa y dos pisos de madera."""
    peana(t, 66, 34, MADERA, None, .97)
    torno(t, [(-66, 50), (-34, 54)], MADERA, 6, True)
    anillo(t, -50, 52, 14, PLATA)
    grabado(t, -50, 46, 1, PLATA[3])
    torno(t, [(-104, 13), (-86, 13), (-66, 40)], PLATA)
    asas(t, [(40, -204), (84, -212), (80, -152), (24, -126)], 14, PLATA)
    torno(t, [(-214, 48), (-178, 48), (-136, 32), (-102, 13)], PLATA, dentro=lambda: anillo(t, -176, 60, 13, BANDERA['mls'][0], 2))
    torno(t, [(-240, 14), (-226, 36), (-214, 52)], PLATA)
    t.pincel([(-3, -240), (-8, -256), (-14, -266)], 9)     # el jugador
    t.pincel([(3, -240), (10, -250), (20, -254)], 9)
    t.forma([(-9, -262), (7, -262), (9, -284), (-9, -284)], ORO[1], 4)
    t.pincel([(-8, -282), (-20, -274)], 7)
    t.pincel([(8, -282), (20, -290)], 7)
    t.elipse(0, -294, 9, 9, TINTA)
    t.elipse(0, -294, 6, 6, ORO[1])
    t.elipse(27, -248, 7, 7, TINTA)
    t.elipse(27, -248, 4.4, 4.4, PAPEL)
    cintas(t, 72, -158, uno, dos, 100)


# ════════════════════════════════════════════════════════════ las segundas y las internacionales
def _segunda(pais: str):
    def pintar(t, uno, dos):
        if pais == 'alemania':
            _plato(t, BRONCE, (PAPEL, ROJO), 88)
            return
        peana(t, 46, 38, MADERA, PLATA)
        torno(t, [(-74, 13), (-58, 13), (-38, 36)], BRONCE)
        asas(t, [(44, -148), (78, -148), (72, -108), (28, -88)], 13, BRONCE)
        torno(t, [(-166, 56), (-142, 50), (-108, 40), (-72, 13)], BRONCE)
        tricolor(t, -128, 48, 24, pais)
        boca(t, -166, 56, BRONCE)
    return pintar


def _champions(t, uno, dos):
    """La orejona."""
    peana(t, 50, 24, PLATA, None, .92)
    torno(t, [(-60, 16), (-46, 20), (-22, 46)], PLATA)
    asas(t, [(48, -262), (118, -282), (128, -214), (100, -150), (38, -106)], 21, PLATA)
    torno(t, [(-290, 58), (-276, 50), (-244, 45), (-206, 54), (-160, 52), (-112, 36), (-76, 20), (-56, 15)], PLATA, dentro=lambda: grabado(t, -190, 36, 4, PLATA[2], 11))
    boca(t, -290, 58)
    cintas(t, 106, -168, uno, dos, 108)


def _brillo(t, pts, color=PAPEL):
    t.forma(pts, color, 0)


def _libertadores(t, uno, dos):
    """La Libertadores: el jugador en la tapa, la vasija de plata y el pedestal de madera lleno de placas."""
    madera, veta = (126, 72, 40), (92, 50, 28)
    t.forma([(-62, 0, 1), (-52, -112, 1), (52, -112, 1), (62, 0, 1)], madera, 6,
            lambda: (t.poli([(-70, 4), (-70, -120), (-34, -120), (-42, 4)], veta), t.linea((40, -112), (48, 0), (160, 98, 58), 5)))
    for f in range(4):                                              # las placas de los campeones
        y, n = -100 + f * 25, 4
        w = 44 + f * 2.4
        for i in range(n):
            x0, x1 = -w + 2 * w * i / n + 2, -w + 2 * w * (i + 1) / n - 2
            t.poli([(x0, y), (x1, y), (x1, y + 18), (x0, y + 18)], ORO[1] if (i + f) % 3 else PLATA[1], 2.4)
    t.forma([(-58, -110, 1), (-46, -128, 1), (46, -128, 1), (58, -110, 1)], PLATA[2], 5)
    for s in (-1, 1):                                               # las asas, cortas
        t.pincel([(s * 38, -212), (s * 74, -216), (s * 72, -176), (s * 30, -156)], 16)
        t.pincel([(s * 40, -210), (s * 66, -210), (s * 64, -178), (s * 34, -162)], 7, PLATA[1])
    t.forma([(-50, -226, 1), (50, -226, 1), (50, -186), (30, -152), (15, -140, 1), (18, -126, 1), (-18, -126, 1), (-15, -140, 1), (-30, -152), (-50, -186)], PLATA[1], 6,
            lambda: (t.forma([(-70, -236), (-26, -230), (-26, -180), (-8, -130), (-60, -120)], PLATA[2], 0), _brillo(t, [(20, -230), (34, -230), (32, -186), (16, -156), (18, -190)]),
                     t.poli([(-70, -206), (70, -206), (70, -194), (-70, -194)], ORO[1], 2)))
    t.forma([(-52, -226, 1), (-34, -244), (0, -250), (34, -244), (52, -226, 1)], PLATA[1], 6, lambda: t.forma([(-60, -220), (-40, -246), (-12, -252), (-18, -220)], PLATA[2], 0))
    t.pincel([(-3, -250), (-7, -262), (-12, -272)], 9)              # el jugador, con el balón al pie
    t.pincel([(3, -250), (8, -260), (16, -264)], 9)
    t.forma([(-9, -268), (7, -268), (9, -286), (-9, -286)], ORO[1], 4)
    t.pincel([(-8, -284), (-20, -276), (-24, -284)], 7)
    t.pincel([(8, -284), (18, -290), (24, -284)], 7)
    t.elipse(0, -295, 9, 9, TINTA)
    t.elipse(0, -295, 6, 6, ORO[1])
    t.elipse(23, -258, 6, 6, TINTA)
    t.elipse(23, -258, 3.6, 3.6, PAPEL)


def _mundial(t, uno, dos):
    """La del mundial de clubes: el planeta de oro sostenido por dos columnas."""
    for s in (-1, 1):
        t.forma([(s * 12, -50, 1), (s * 34, -50, 1), (s * 52, -120), (s * 72, -186, 1), (s * 52, -190, 1), (s * 30, -120)], ORO[2], 5)
    t.elipse(0, -206, 66, 66, TINTA)
    t.elipse(0, -206, 60, 60, ORO[1])
    t.forma([(-40, -240), (-14, -254), (6, -232), (-8, -206), (-24, -190), (-44, -208)], ORO[2], 0)
    t.forma([(16, -214), (42, -226), (50, -200), (28, -172), (12, -186)], ORO[2], 0)
    t.elipse(26, -240, 13, 9, (255, 246, 200))
    for y, r in ((-206, 62), (-228, 56), (-184, 56)):
        t.pincel([(-r, y), (0, y + 8), (r, y)], 3)
    peana(t, 56, 52)


LIGAS = {'premier': _inglaterra, 'laliga': _espana, 'seriea': _italia, 'brasil': _brasil, 'argentina': _argentina, 'betplay': _colombia, 'uruguay': _uruguay,
         'ecuador': _ecuador, 'alemania': _alemania, 'francia': _francia, 'arabia': _arabia, 'mls': _estados_unidos}
NACIONALES = {'premier': _fa, 'laliga': _rey, 'seriea': _coppa, 'brasil': _do_brasil, 'argentina': _copa_argentina, 'betplay': _copa_colombia, 'uruguay': _copa_uruguay,
              'ecuador': _copa_ecuador, 'alemania': _pokal, 'francia': _coupe, 'arabia': _copa_del_rey_saudi, 'mls': _open}
INTERNACIONALES = {'champions': _champions, 'libertadores': _libertadores, 'intercontinental': _mundial}
ALTO = {'liga:premier': 302, 'liga:laliga': 246, 'liga:seriea': 258, 'liga:brasil': 284, 'liga:argentina': 311, 'liga:betplay': 305, 'liga:uruguay': 284, 'liga:ecuador': 252,
        'liga:alemania': 258, 'liga:francia': 274, 'liga:arabia': 288, 'liga:mls': 302, 'nac:premier': 292, 'nac:laliga': 293, 'nac:seriea': 252, 'nac:brasil': 276,
        'nac:argentina': 283, 'nac:betplay': 260, 'nac:uruguay': 229, 'nac:ecuador': 270, 'nac:alemania': 298, 'nac:francia': 241, 'nac:arabia': 270, 'nac:mls': 305,
        'champions': 308, 'libertadores': 306, 'intercontinental': 273, 'liga2:alemania': 186}


def codigo(clase: str, pais: str = '') -> str:
    """'liga', 'liga2' o 'copa_nacional' de un país; el resto se queda como está. Sin un país conocido, la genérica de siempre."""
    corto = {'liga': 'liga', 'liga2': 'liga2', 'copa_nacional': 'nac', 'nac': 'nac'}.get(clase)
    return f"{corto}:{pais}" if corto and pais in LIGAS else clase


def de_liga(liga) -> str:
    """La de esa liga (un objeto Liga), según su país y división."""
    return codigo('liga2' if int(getattr(liga, 'division', 1) or 1) == 2 else 'liga', str(getattr(liga, 'tipo', '') or ''))


def de_quien(c: str):
    """La función que pinta esa copa, o None si aquí no hay una propia."""
    if c in INTERNACIONALES:
        return INTERNACIONALES[c]
    clase, _, pais = str(c or '').partition(':')
    return {'liga': LIGAS.get(pais), 'nac': NACIONALES.get(pais), 'liga2': _segunda(pais) if pais in LIGAS else None}.get(clase)


def alto_de(c: str) -> int:
    return ALTO.get(c, 183 if c.startswith('liga2:') else 300)


def imagen(c: str, alto: int, color: bool = True, halo: int = 0, uno=(200, 30, 44), dos=(250, 250, 250)) -> pygame.Surface:
    """La copa recortada, a `alto` px. `halo`: el filo de papel que la despega del fondo."""
    def crear():
        k = max(1.0, alto / alto_de(c)) * 2
        t = Y.Tinta((round(W * k), round(H * k)), (k, 0, 0, k, W / 2 * k, (H - 12) * k))
        de_quien(c)(t, uno, dos)
        s = t.s.subsurface(t.s.get_bounding_rect()).copy()
        s = pygame.transform.smoothscale(s, (max(1, round(s.get_width() * alto / s.get_height())), alto))
        if not color:
            s = pygame.transform.grayscale(s)
        if not halo:
            return s
        r = pygame.Surface((s.get_width() + halo * 2, alto + halo * 2), pygame.SRCALPHA)
        r.blit(s, (halo, halo))
        return Y.filo(r, halo)
    return M.capa(('copa', c, alto, color, halo, tuple(uno), tuple(dos)), crear)
