# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LÁMINAS DE LAS NOTICIAS
Las viñetas dibujadas por programa: cada una es una escena de 960 × 600 con el club y el jugador de la noticia.
Qué lámina le toca a cada noticia lo decide noticias.py (la menos usada últimamente, `noticias.LAMINAS`); aquí solo
se dibujan. `foto(noticia, w, h)` encuadra la escena en su punto de interés, así sirve igual una tira a lo ancho que
una tarjeta vertical. Todo en tinta: el color solo está en camisetas, banderas de hinchas e insignias.
"""
from __future__ import annotations

import logging
import math
import random
from typing import Any, Callable, Optional

import pygame

from alpha_football import identidad
from alpha_football.aspecto import FICHAS_DT, normal
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import fondos
from alpha_football.ui import manga as M
from alpha_football.ui.personajes import PAPEL, TINTA, TRAMA

logger = logging.getLogger(__name__)

ANCHO, ALTO = 960, 600
NOCHE = (14, 14, 14)
ESCENAS: dict = {}          # nombre -> función(c, a, b, n, d) que devuelve el punto de interés (x, y)


def _escena(f: Callable) -> Callable:
    ESCENAS[f.__name__.lstrip('_')] = f
    return f


# ════════════════════════════════════════════════════════════ fondos
def _cielo(c, color=NOCHE) -> None:
    c.caja(0, 0, ANCHO, ALTO, color)


def _escenario(c, nombre: str) -> bool:
    """Pone detrás el fondo pintado; False si no está (la escena dibuja entonces el suyo)."""
    (x0, y0), (x1, y1) = c._px([(0, 0), (ANCHO, ALTO)])
    return fondos.poner(c.s, nombre, (x0, y0, x1 - x0, y1 - y0))


def _rayos(c, x, y, color=PAPEL, cuantos=36, desde=120, n=1, ancho=1.0) -> None:
    """Líneas de concentración que apuntan a (x, y)."""
    az = random.Random(n)
    for i in range(cuantos):
        a = 2 * math.pi * (i + az.random() * .7) / cuantos
        d, g = desde * (1 + az.random() * .7), (.012 + az.random() * .035) * ancho
        c.mancha([(x + math.cos(a) * d, y + math.sin(a) * d), (x + math.cos(a - g) * 1300, y + math.sin(a - g) * 1300),
                  (x + math.cos(a + g) * 1300, y + math.sin(a + g) * 1300)], color, 0)


def _rapidas(c, color=TINTA, n=1, cuantas=26, y0=0, y1=ALTO, inclinacion=0) -> None:
    az = random.Random(n)
    for _ in range(cuantas):
        y, x, w = az.uniform(y0, y1), az.uniform(-200, 700), az.uniform(220, 720)
        c.pincel([(x, y), (x + w / 2, y + inclinacion / 2), (x + w, y + inclinacion)], az.uniform(3, 11), color)


def _focos(c, y=70, xs=(120, 840)) -> None:
    for x in xs:
        lado = 1 if x < ANCHO / 2 else -1
        c.mancha([(x - 40, y), (x + 40, y), (x + lado * 520 + 200, 700), (x + lado * 520 - 260, 700)], (40, 40, 40), 0)
        for i in range(4):
            for k in range(2):
                c.elipse(x - 45 + i * 30, y - 14 + k * 26, 11, 9, PAPEL)


def _publico(c, y0, y1, n=1, claro=False) -> None:
    """La tribuna de lejos: filas de cabezas, más grandes cuanto más cerca."""
    az = random.Random(n)
    y, r = y0, 6.0
    while y < y1:
        x = az.uniform(-r, r)
        while x < ANCHO + r:
            g = az.choice((255, 235, 190, 120) if claro else (225, 170, 120, 90, 60))
            c.elipse(x, y + az.uniform(-2, 2), r * .72, r * .86, g, 1.6 if claro else 0)
            x += r * 2.05
        y += r * 1.5
        r *= 1.12


def _pasto(c, y=470, color=PAPEL, rayas=True) -> None:
    c.caja(0, y, ANCHO, ALTO - y, color)
    c.linea((0, y), (ANCHO, y), 5)
    if rayas:
        for i in range(-3, 9):
            x = 480 + (i - 2.5) * 210
            c.mancha([(480 + (x - 480) * .55, y), (480 + (x + 105 - 480) * .55, y), (x + 150, ALTO), (x, ALTO)], TRAMA, 0)
    az = random.Random(int(y))
    for _ in range(26):
        x, yy = az.uniform(0, ANCHO), az.uniform(y + 14, ALTO)
        c.plumas([[(x, yy), (x + 3, yy - 8), (x + 8, yy - 13)], [(x + 6, yy), (x + 10, yy - 7), (x + 17, yy - 9)]], 3)


def _sombra(c, x, y, rx=110) -> None:
    c.elipse(x, y, rx, rx * .13, TINTA)


def _estadio(c, n=1, piso=470, noche=True, fondo='tribuna_noche') -> None:
    if _escenario(c, fondo if noche else 'tribuna_dia') or (noche and _escenario(c, 'tribuna_noche')):
        return
    _cielo(c, NOCHE if noche else PAPEL)
    if noche:
        _focos(c)
    else:
        c.caja(0, 0, ANCHO, 180, TRAMA)
    _publico(c, 190, piso - 40, n, not noche)
    c.caja(0, piso - 46, ANCHO, 46, (30, 30, 30) if noche else PAPEL, 4)
    for i in range(7):
        c.caja(16 + i * 138, piso - 38, 112, 28, PAPEL if (i + n) % 2 else TRAMA, 3)
    _pasto(c, piso)


def _confeti(c, n=1, cuantos=70, colores=(255, 205, 0)) -> None:
    az = random.Random(n)
    for _ in range(cuantos):
        x, y, r, a = az.uniform(0, ANCHO), az.uniform(-10, ALTO), az.uniform(5, 13), az.uniform(0, 3.14)
        s, k = math.sin(a), math.cos(a)
        c.mancha([(x + r * k, y + r * s), (x - r * .4 * s, y + r * .4 * k), (x - r * k, y - r * s), (x + r * .4 * s, y - r * .4 * k)],
                 az.choice(colores), 2)


def _red(c, x0, x1, y0, y1, hundido=None, color=PAPEL) -> None:
    """Malla del arco; `hundido` = (x, y, fuerza) la estira donde pega el balón."""
    def p(x, y):
        if hundido:
            hx, hy, f = hundido
            d = math.hypot(x - hx, y - hy)
            k = f * math.exp(-(d / 130) ** 2)
            x, y = x + k, y + k * .25
        return x, y
    paso = 34
    xs, ys = range(int(x0), int(x1) + 1, paso), range(int(y0), int(y1) + 1, paso)
    for x in xs:
        pts = [p(x, y) for y in ys]
        for a, b in zip(pts, pts[1:]):
            c.linea(a, b, 3, color)
    for y in ys:
        pts = [p(x, y) for x in xs]
        for a, b in zip(pts, pts[1:]):
            c.linea(a, b, 3, color)


def _palo(c, x0, y0, x1, y1, w=20) -> None:
    c.tubo([(x0, y0), (x1, y1)], [w / 2, w / 2], PAPEL, 6)


def _lluvia(c, n=1, color=PAPEL, cuantas=90) -> None:
    az = random.Random(n)
    for _ in range(cuantas):
        x, y, g = az.uniform(-40, ANCHO + 60), az.uniform(-60, ALTO), az.uniform(40, 120)
        c.linea((x, y), (x - g * .28, y + g), az.uniform(1.6, 3.6), color)


def _estallido(c, x, y, r, color=PAPEL, puntas=14, n=1, w=7) -> None:
    az = random.Random(n)
    pts = []
    for i in range(puntas * 2):
        a, q = math.pi * i / puntas, r * (az.uniform(.95, 1.25) if i % 2 == 0 else az.uniform(.55, .68))
        pts.append((x + math.cos(a) * q, y + math.sin(a) * q))
    c.mancha(pts, color, w)


def _hinchas(c, y, uno, dos, n=1, escala=1.0, detras=False, brazos=True) -> None:
    paso = 88 * escala
    i, x = 0, 20.0
    while x < ANCHO + 40:
        F.hincha(c, x, y + (i % 2) * 14 * escala, escala, uno, dos, n * 50 + i, brazos, detras)
        x += paso
        i += 1


# ════════════════════════════════════════════════════════════ resultado
@_escena
def _gol(c, a, b, n, d):
    if not _escenario(c, 'arco'):
        _cielo(c)
        _rayos(c, 700, 260, (70, 70, 70), 40, 200, n)
        _red(c, 480, 1000, 30, 520, (800, 220, 60))
        _palo(c, 470, 20, 470, 600)
    F.balon(c, 800, 205, 62, 20)
    _pasto(c, 500)
    _sombra(c, 260, 512)
    F.cuerpo(c, 250, 335, 1.08, a, 'remate')
    return 500, 210


@_escena
def _atajada(c, a, b, n, d):
    _estadio(c, n, 480)
    _palo(c, 60, 70, 960, 70)
    _palo(c, 900, 70, 900, 480)
    _red(c, 76, 890, 90, 190, None, (150, 150, 150))
    arquero = F.Persona(a.rasgos, F.ropa_de(identidad.de(a.club), True) if not a.ropa['guantes'] else a.ropa, a.numero if a.ropa['guantes'] else 1,
                        a.nombre, a.club, a.clave)
    _rapidas(c, PAPEL, n, 16, 230, 440, -60)
    F.balon(c, 800, 150, 46, 40)
    F.cuerpo(c, 420, 330, 1.25, arquero, 'vuelo')
    return 640, 210


@_escena
def _abrazo(c, a, b, n, d):
    if not _escenario(c, 'bengalas'):
        _cielo(c, PAPEL)
        _publico(c, 20, 420, n, True)
        _rayos(c, 480, 260, PAPEL, 30, 170, n, 2.2)
    otro, tercero = F.comparsa(a, n + 1), F.comparsa(a, n + 2)
    F.busto(c, 760, 250, 1.05, tercero, True, 8, 1)
    F.busto(c, 300, 270, 1.15, otro, False, -10, 1)
    F.busto(c, 540, 235, 1.35, a, False, 4, 1)
    return 540, 235


@_escena
def _hinchada(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    if a.ropa['guantes']:
        f = identidad.de(a.club)
        uno, dos = f['principal'], f['secundario']
    _cielo(c)
    _publico(c, 30, 260, n)
    F.bandera(c, 200, 380, 330, uno, dos, -8)
    F.bandera(c, 660, 370, 350, uno, dos, 6, 1.1)
    _hinchas(c, 330, uno, dos, n, 1.05)
    _hinchas(c, 500, uno, dos, n + 1, 1.5)
    return 500, 300


@_escena
def _banca(c, a, b, n, d):
    if not _escenario(c, 'banquillo'):
        _cielo(c, PAPEL)
        c.mancha([(0, 40), (960, 90), (960, 170), (0, 130)], NOCHE, 0)
        c.caja(0, 130, 960, 300, TRAMA)
        for x in range(40, 960, 230):
            c.mancha([(x, 150), (x + 180, 158), (x + 180, 420), (x, 420)], PAPEL, 5)
        c.caja(0, 410, 960, 26, (40, 40, 40), 5)
        _pasto(c, 480)
    for i, (x, y, pose, e) in enumerate(((150, 330, 'festejo', .95), (820, 320, 'salto', .95), (330, 300, 'puno', 1.0))):
        _sombra(c, x, 500, 80)
        F.cuerpo(c, x, y, e, F.comparsa(a, n + i), pose, espejo=i == 1)
    dt = _dt(d, a, n)
    _sombra(c, 580, 540, 100)
    F.cuerpo(c, 580, 345, 1.2, dt, 'salto')
    return 580, 170


@_escena
def _marcador(c, a, b, n, d):
    _cielo(c)
    _focos(c, 40)
    _publico(c, 430, 640, n)
    c.caja(130, 90, 700, 300, (24, 24, 24), 10)
    c.mancha([(150, 110), (810, 110), (810, 370), (150, 370)], NOCHE, 0)
    for x0, y0, x1, y1 in ((130, 90, 830, 90), (830, 90, 830, 390), (830, 390, 130, 390), (130, 390, 130, 90)):
        c.linea((x0, y0), (x1, y1), 8, PAPEL)
    clubes, goles = d.get('clubes') or [{'nombre': a.club}], d.get('goles')
    for k, x in enumerate((265, 695)):
        cl = clubes[k] if k < len(clubes) else {'nombre': 'Rival'}
        f = cl if 'principal' in cl else identidad.de(cl['nombre'])
        F.escudo(c, x, 215, 130, tuple(f['principal']), tuple(f['secundario']), club=cl['nombre'])
        c.texto(cl['nombre'], x, 320, 34, PAPEL, 200)
    c.texto(f"{goles[0]}-{goles[1]}" if goles else "vs", 480, 230, 190, PAPEL, 230)
    for x in (250, 710):
        c.caja(x - 10, 394, 20, 60, (60, 60, 60), 4)
    return 480, 230


@_escena
def _lluvia_heroica(c, a, b, n, d):
    _cielo(c)
    _focos(c, 60)
    _publico(c, 260, 430, n)
    _pasto(c, 470, (120, 120, 120), False)
    c.elipse(560, 560, 330, 26, PAPEL, 4)
    F.cuerpo(c, 570, 376, 1.12, a, 'puno')
    _lluvia(c, n)
    return 590, 190


@_escena
def _portada(c, a, b, n, d):
    _cielo(c, PAPEL)
    _rayos(c, 560, 260, TINTA, 46, 270, n, 1.4)
    c.mancha([(0, 0), (330, 0), (150, 600), (0, 600)], NOCHE, 0)
    c.mancha([(340, 0), (366, 0), (186, 600), (160, 600)], NOCHE, 0)
    if a.numero:
        c.texto(a.numero, 130, 230, 330, PAPEL, 210)
    F.busto(c, 590, 215, 1.32, a, boca=2 if n % 2 else 0)
    return 570, 220


@_escena
def _chilena(c, a, b, n, d):
    _estadio(c, n, 500)
    _estallido(c, 560, 150, 170, PAPEL, 15, n)
    F.balon(c, 556, 96, 48, 10)
    F.cuerpo(c, 470, 300, 1.2, a, 'chilena')
    _sombra(c, 440, 540, 160)
    return 510, 190


@_escena
def _duelo(c, a, b, n, d):
    if not _escenario(c, 'tribuna_dia'):
        _cielo(c, PAPEL)
        _publico(c, 60, 380, n, True)
        _pasto(c, 450)
    _rapidas(c, TINTA, n, 12, 90, 430)
    _sombra(c, 330, 520)
    _sombra(c, 640, 520)
    F.cuerpo(c, 640, 335, 1.15, b, 'corre', espejo=True)
    F.cuerpo(c, 330, 335, 1.15, a, 'remate')
    F.balon(c, 490, 494, 34, 25)
    return 480, 170


@_escena
def _rodillas(c, a, b, n, d):
    _estadio(c, n, 440)
    for i in range(9):
        c.pincel([(60 + i * 26, 540 + i % 3 * 14), (200 + i * 20, 536 + i % 3 * 12), (420 + i * 8, 530)], 8, TINTA, -1)
    F.cuerpo(c, 560, 400, 1.35, a, 'rodillas')
    return 570, 190


@_escena
def _cara_a_cara(c, a, b, n, d):
    _cielo(c, PAPEL)
    c.mancha([(520, 0), (960, 0), (960, 600), (420, 600)], NOCHE, 0)
    _rapidas(c, TINTA, n, 14)
    F.busto(c, 720, 225, 1.3, b, True)
    F.busto(c, 250, 225, 1.3, a)
    c.mancha([(530, -10), (560, -10), (440, 610), (410, 610)], PAPEL, 6)
    return 480, 215


@_escena
def _derrota(c, a, b, n, d):
    _cielo(c)
    _publico(c, 40, 380, n)
    c.mancha([(560, -10), (690, -10), (830, 600), (330, 600)], (70, 70, 70), 0)
    _pasto(c, 460, (150, 150, 150), False)
    _sombra(c, 590, 548, 110)
    F.cuerpo(c, 590, 350, 1.25, b, 'lamento')
    F.cuerpo(c, 200, 290, .8, a, 'festejo')
    F.cuerpo(c, 90, 300, .75, F.comparsa(a, n), 'salto')
    return 570, 170


# ════════════════════════════════════════════════════════════ logro
def _en_alto(q) -> tuple:
    """El punto entre las dos manos levantadas."""
    return (q['m1'][0] + q['m2'][0]) / 2, (q['m1'][1] + q['m2'][1]) / 2


def _copa_en_mano(c, q):
    F.copa(c, *_en_alto(q), .82)


@_escena
def _copa_arriba(c, a, b, n, d):
    _cielo(c)
    _rayos(c, 560, 150, PAPEL, 40, 160, n, 1.5)
    for i, x in enumerate((220, 380, 750, 860)):
        F.cuerpo(c, x, 460 + i % 2 * 20, .86, F.comparsa(a, n + i), 'festejo', espejo=i > 1)
    F.cuerpo(c, 570, 450, 1.0, a, 'alza', sostiene=_copa_en_mano)
    _confeti(c, n)
    return 570, 210


@_escena
def _medalla_oro(c, a, b, n, d):
    _cielo(c, PAPEL)
    c.caja(0, 0, 960, 600, TRAMA)
    _rayos(c, 480, 280, PAPEL, 34, 150, n, 2.4)
    F.busto(c, 600, 215, 1.45, a, boca=2)
    F.medalla(c, 590, 520, 1.25)
    F.estrella(c, 210, 200, 90, NOCHE, 0, -10)
    F.estrella(c, 210, 200, 66, PAPEL, 0, -10)
    F.estrella(c, 120, 380, 46, NOCHE, 0, 12)
    return 580, 260


@_escena
def _podio(c, a, b, n, d):
    _cielo(c)
    c.mancha([(400, -10), (560, -10), (800, 600), (160, 600)], (70, 70, 70), 0)
    for x, y, t in ((170, 470, "2"), (610, 500, "3"), (370, 390, "1")):
        c.caja(x, y, 220 if t == "1" else 200, 260, PAPEL, 7)
        c.texto(t, x + 105, y + 70, 120, TINTA)
    F.cuerpo(c, 270, 335, .8, F.comparsa(b, n), 'parado')
    F.cuerpo(c, 705, 365, .8, F.comparsa(b, n + 1), 'parado', espejo=True)
    F.cuerpo(c, 480, 246, .83, a, 'festejo')
    _confeti(c, n, 40)
    return 480, 160


@_escena
def _vitrina(c, a, b, n, d):
    _cielo(c, (34, 34, 34))
    c.caja(90, 40, 780, 520, PAPEL, 12)
    for y in (300, 540):
        c.caja(90, y, 780, 18, (34, 34, 34))
    c.mancha([(560, 46), (700, 46), (420, 554), (280, 554)], TRAMA, 0)
    F.copa(c, 200, 298, 1.1)
    F.copa(c, 480, 298, 1.45)
    F.balon_oro(c, 760, 298, 1.15)
    F.medalla(c, 200, 480, 1.1)
    F.escudo(c, 480, 440, 170, a.ropa['uno'], a.ropa['dos'], club=a.club)
    F.copa(c, 760, 538, 1.1)
    return 480, 220


@_escena
def _sello(c, a, b, n, d):
    _cielo(c)
    _rayos(c, 480, 280, (74, 74, 74), 44, 60, n, 1.5)
    _estallido(c, 480, 280, 235, PAPEL, 20, n, 8)
    F.estrella(c, 480, 268, 150, NOCHE, 0)
    F.escudo(c, 480, 282, 120, a.ropa['uno'], a.ropa['dos'], club=a.club)
    for x, r in ((150, 60), (810, 60), (240, 34), (720, 34)):
        F.estrella(c, x, 130 if r > 40 else 470, r, PAPEL, 0, x)
    return 480, 280


@_escena
def _dt_en_hombros(c, a, b, n, d):
    if not _escenario(c, 'bengalas'):
        _cielo(c, PAPEL)
        _publico(c, 20, 330, n, True)
        _rayos(c, 500, 180, PAPEL, 26, 170, n, 2.4)
    dt = _dt(d, a, n)
    F.cuerpo(c, 500, 275, 1.0, dt, 'a_hombros')
    for i, x in enumerate((180, 800, 380, 610)):
        F.cuerpo(c, x, 480, 1.1, a if i == 2 else F.comparsa(a, n + i), 'festejo' if i < 2 else 'alza', espejo=i in (1, 3))
    _confeti(c, n, 40, (255, 0, 120))
    return 500, 170


@_escena
def _beso_copa(c, a, b, n, d):
    if not _escenario(c, 'bengalas'):
        _cielo(c)
        _publico(c, 40, 560, n)
        c.mancha([(300, -10), (760, -10), (900, 610), (200, 610)], (60, 60, 60), 0)
    F.busto(c, 430, 250, 1.5, a, boca=2)
    F.copa(c, 725, 520, 2.3, 8)
    _confeti(c, n, 34)
    return 560, 230


@_escena
def _reverencia(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    if not _escenario(c, 'tribuna_noche'):
        _cielo(c)
        _focos(c, 40)
        _publico(c, 170, 420, n)
        _pasto(c, 430, PAPEL)
    _sombra(c, 560, 560)
    F.cuerpo(c, 560, 372, 1.2, a, 'festejo', de_espaldas=True)
    F.bandera(c, 180, 440, 260, uno, dos, -10)
    F.bandera(c, 780, 440, 260, uno, dos, 8)
    return 560, 210


@_escena
def _revista(c, a, b, n, d):
    _cielo(c, (200, 200, 200))
    c.caja(0, 0, 960, 600, TRAMA)
    with c.en(480, 300, -5):
        c.caja(-215, -290, 470, 620, NOCHE)
        c.caja(-235, -310, 470, 620, PAPEL, 8)
        c.caja(-235, -310, 470, 92, NOCHE)
        c.texto("ALPHA", 0, -258, 100, PAPEL, 420)
        _rayos_caja = [(-235, -218), (235, -218), (235, 310), (-235, 310)]
        c.mancha(_rayos_caja, PAPEL, 4, lambda: (_rayos(c, 10, 0, TINTA, 34, 230, n), F.busto(c, 10, -40, 1.25, a, boca=2)))
        c.mancha([(-235, 196), (120, 196), (90, 262), (-235, 262)], NOCHE, 0)
        c.texto((a.nombre or a.club).split()[-1].upper(), -80, 234, 54, PAPEL, 270)
    return 480, 230


# ════════════════════════════════════════════════════════════ ascenso
@_escena
def _sube_escalera(c, a, b, n, d):
    _cielo(c, PAPEL)
    c.caja(0, 0, 960, 600, TRAMA)
    for i in range(6):
        c.mancha([(i * 160, 590 - i * 56), (960, 590 - i * 56), (960, 600), (i * 160, 600)], NOCHE if i % 2 else PAPEL, 6)
    c.mancha([(730, 270), (730, 150), (670, 150), (780, 20), (890, 150), (830, 150), (830, 270)], NOCHE, 0)
    F.cuerpo(c, 500, 268, 1.05, a, 'escalon')
    return 540, 180


@_escena
def _primera(c, a, b, n, d):
    _cielo(c)
    _rayos(c, 480, 260, PAPEL, 44, 230, n, 1.6)
    c.texto("1ª", 270, 280, 420, PAPEL, 330)
    F.cuerpo(c, 650, 355, 1.16, a, 'puno')
    return 560, 210


@_escena
def _pelotera(c, a, b, n, d):
    _estadio(c, n, 480, fondo='bengalas')
    for i, (x, y, pose) in enumerate(((180, 380, 'salto'), (790, 390, 'salto'), (330, 330, 'festejo'), (640, 330, 'puno'))):
        F.cuerpo(c, x, y, 1.0, F.comparsa(a, n + i), pose, espejo=i % 2 == 1)
    F.cuerpo(c, 490, 330, 1.25, a, 'salto')
    _confeti(c, n, 46)
    return 500, 170


@_escena
def _trapo(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    _cielo(c)
    _publico(c, 20, 200, n)
    _hinchas(c, 200, uno, dos, n, 1.0)
    with c.en(480, 370, -3):
        c.caja(-430, -74, 860, 150, PAPEL, 8)
        c.texto("¡VOLVIMOS!" if n % 2 else "¡SUBIMOS!", 0, 8, 150, TINTA, 800)
    _hinchas(c, 540, uno, dos, n + 3, 1.3, True, False)
    return 480, 330


@_escena
def _bus_campeon(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    if not _escenario(c, 'calle'):
        _cielo(c, PAPEL)
        for i in range(7):
            h = 150 + (i * 97 + n * 31) % 160
            c.caja(i * 145 - 10, 400 - h, 130, h, TRAMA, 4)
    for i in range(4):
        F.cuerpo(c, 220 + i * 170, 304, .74, a if i == 1 else F.comparsa(a, n + i), ('puno', 'alza', 'festejo', 'salto')[i],
                 sostiene=_copa_en_mano if i == 1 else None)
    c.caja(90, 300, 780, 180, uno, 9)
    c.caja(90, 368, 780, 30, dos, 4)
    c.texto("CAMPEONES DE ASCENSO", 480, 332, 54, F._color_numero(dict(a.ropa, diseno='liso'))[0], 700)
    for x in (230, 730):
        c.elipse(x, 480, 46, 46, NOCHE)
        c.elipse(x, 480, 20, 20, PAPEL)
    _hinchas(c, 540, uno, dos, n, 1.0, True)
    return 420, 200


# ════════════════════════════════════════════════════════════ entrenador
# Tu técnico: (nombre de tu club, su Persona). Las láminas de noticias no conocen la partida; main lo pone al día.
_MIO: dict = {'club': None, 'dt': None, 'firma': None}


def poner_mi_tecnico(estado: dict) -> None:
    """Deja a mano la cara de tu técnico. Es barato llamarlo en cada cuadro; si cambió, se olvida lo ya dibujado."""
    mi, dc = estado.get('mi_equipo'), estado.get('datos_carrera') or {}
    firma = (getattr(mi, 'nombre', None), estado.get('dt_nombre'), repr(dc.get('tecnico')), estado.get('temporada'))
    if firma == _MIO['firma']:
        return
    antes = _MIO['dt'].clave if _MIO['dt'] else None, _MIO['club']
    _MIO.update(firma=firma, club=firma[0], dt=dt_de(estado) if mi is not None else None)
    if antes != (_MIO['dt'].clave if _MIO['dt'] else None, _MIO['club']):
        from alpha_football.ui import noticias_visual
        noticias_visual.vaciar_cache()


def _dt(d, a, n):
    if _MIO['dt'] is not None and d.get('mi_dt', a.club == _MIO['club']):          # las noticias viejas no traen la marca
        return _MIO['dt']
    return tecnico_rival({'nombre': d.get('dt') or 'dt', 'edad': d.get('dt_edad'), 'nacionalidad': d.get('dt_pais')}, a.club, n)


@_escena
def _dt_raya(c, a, b, n, d):
    _estadio(c, n, 470, fondo='banquillo')
    c.linea((0, 556), (960, 536), 12, NOCHE)
    _sombra(c, 520, 552)
    F.cuerpo(c, 520, 350, 1.3, _dt(d, a, n), 'senala')
    c.mancha([(700, 60), (930, 40), (910, 170), (770, 178), (716, 214), (730, 172), (690, 168)], PAPEL, 7)
    c.texto("¡ARRIBA!", 812, 112, 62, TINTA, 180)
    return 560, 170


@_escena
def _dt_espaldas(c, a, b, n, d):
    _estadio(c, n, 400)
    for i, (x, e) in enumerate(((150, .42), (330, .38), (760, .4), (890, .44))):
        F.cuerpo(c, x, 430, e, F.comparsa(a if i % 2 else b, n + i), 'corre', espejo=i % 2 == 1)
    F.cuerpo(c, 540, 480, 1.7, _dt(d, a, n), 'jarra', de_espaldas=True)
    return 540, 240


@_escena
def _pizarra(c, a, b, n, d):
    _cielo(c, (200, 200, 200))
    c.caja(0, 0, 960, 600, TRAMA)
    c.caja(60, 50, 560, 400, NOCHE, 12)
    c.caja(80, 70, 520, 360, NOCHE)
    c.linea((340, 74), (340, 426), 4, PAPEL)
    c.elipse(340, 250, 62, 62, NOCHE)
    for i in range(24):
        q = i * math.pi / 12
        c.linea((340 + 62 * math.cos(q), 250 + 62 * math.sin(q)), (340 + 62 * math.cos(q + .2), 250 + 62 * math.sin(q + .2)), 4, PAPEL)
    az = random.Random(n)
    for i in range(5):
        x, y = 120 + (i % 2) * 110 + az.uniform(-14, 14), 120 + i * 62
        c.linea((x - 12, y - 12), (x + 12, y + 12), 6, PAPEL)
        c.linea((x + 12, y - 12), (x - 12, y + 12), 6, PAPEL)
        c.pincel([(x + 20, y), (x + 90, y - 34 + i * 12), (x + 170 + i * 26, y + 6)], 7, PAPEL, 1)
    F.cuerpo(c, 740, 355, 1.28, _dt(d, a, n), 'senala', espejo=True, boca=0)
    return 640, 190


@_escena
def _dt_presentado(c, a, b, n, d):
    _cielo(c, PAPEL)
    for i in range(6):
        for k in range(4):
            F.escudo(c, 80 + i * 165, 70 + k * 130, 64, a.ropa['uno'], a.ropa['dos'], club=a.club)
    c.mancha([(0, 0), (960, 0), (960, 600), (0, 600)], TRAMA, 0)
    F.busto(c, 480, 200, 1.35, _dt(d, a, n), boca=2)
    with c.en(480, 470, 0, 1.75):
        c.tubo([(-60, -10), (0, -20), (60, -10)], [26, 30, 26], PAPEL, 0)
        c.tubo([(0, 0), (0, 100)], [54, 54], PAPEL, 0)
        c.forma([(-34, -44, 1), (-78, -22), (-68, 14, 1), (-42, 4), (-42, 90, 1), (42, 90, 1), (42, 4), (68, 14, 1), (78, -22), (34, -44, 1),
                 (0, -30)], a.ropa['uno'], 5, lambda: F._diseno_plano(c, a.ropa))
        c.texto("DT", 0, 32, 66, F._color_numero(a.ropa)[0])
    return 480, 220


@_escena
def _silla_caliente(c, a, b, n, d):
    _cielo(c)
    c.mancha([(400, -10), (560, -10), (760, 600), (200, 600)], (90, 90, 90), 0)
    c.elipse(480, 535, 250, 34, PAPEL, 4)
    c.mancha([(380, 150), (580, 150), (596, 350), (364, 350)], (30, 30, 30), 8)
    c.mancha([(364, 340), (596, 340), (640, 410), (320, 410)], (50, 50, 50), 8)
    for x in (336, 610):
        c.caja(x, 408, 16, 120, (30, 30, 30), 5)
    c.plumas([[(400, 170), (396, 260), (384, 336)], [(560, 170), (566, 260), (576, 336)]], 5, 160)
    for i, x in enumerate((400, 480, 560)):
        c.pincel([(x, 130), (x + 26, 100), (x - 18, 66), (x + 14, 26)], 12, PAPEL)
    c.texto("SE BUSCA DT", 480, 250, 44, PAPEL, 140)
    return 480, 240


# ════════════════════════════════════════════════════════════ general
@_escena
def _centro(c, a, b, n, d):
    if not _escenario(c, 'estadio_vacio'):
        _cielo(c)
        _focos(c)
        _publico(c, 170, 330, n)
        _pasto(c, 330)
    c.elipse(480, 560, 420, 130, PAPEL, 9)
    c.linea((0, 470), (960, 470), 9)
    _sombra(c, 500, 508, 130)
    F.balon(c, 490, 390, 115, 14)
    return 490, 350


@_escena
def _estadio_lleno(c, a, b, n, d):
    _cielo(c)
    _focos(c, 80, (90, 330, 630, 870))
    c.mancha([(0, 240), (960, 200), (960, 380), (0, 400)], (30, 30, 30), 5)
    _publico(c, 230, 390, n)
    c.mancha([(120, 390), (840, 380), (1010, 610), (-40, 610)], PAPEL, 7)
    c.linea((480, 385), (485, 600), 6)
    c.elipse(482, 480, 110, 38, PAPEL, 6)
    for i in range(10):
        F.cuerpo(c, 150 + i * 74, 455 + (i * 37) % 70, .26, F.comparsa(a if i % 2 else b, n + i), 'corre', espejo=i % 2 == 0, filo=4)
    return 480, 330


@_escena
def _periodico(c, a, b, n, d):
    _cielo(c, (60, 60, 60))
    for g, x, y in ((-14, 250, 330), (12, 730, 340), (-2, 490, 300)):
        with c.en(x, y, g):
            c.caja(-190, -240, 380, 520, PAPEL, 7)
            c.texto("EL BALONAZO", 0, -196, 62, TINTA, 340)
            c.linea((-172, -160), (172, -160), 5)
            if g == -2:
                c.mancha([(-172, -146), (172, -146), (172, 90), (-172, 90)], TRAMA, 5, lambda: F.busto(c, 0, -40, .8, a))
            else:
                c.caja(-172, -146, 344, 150, TRAMA, 5)
            for i in range(9):
                c.linea((-172, 112 + i * 18), (-10 - (i % 3) * 14, 112 + i * 18), 5, (130, 130, 130))
                c.linea((14, 112 + i * 18), (172 - (i % 4) * 16, 112 + i * 18), 5, (130, 130, 130))
    return 490, 250


@_escena
def _tunel(c, a, b, n, d):
    if not _escenario(c, 'tunel'):
        _cielo(c)
        c.mancha([(300, 130), (660, 130), (720, 470), (240, 470)], PAPEL, 0)
        _rayos(c, 480, 290, PAPEL, 26, 190, n, 1.2)
        c.mancha([(240, 470), (720, 470), (900, 600), (60, 600)], (120, 120, 120), 0)
    for i, x in enumerate((230, 760)):
        F.cuerpo(c, x, 420, 1.15, F.comparsa(a, n + i), 'aleja', de_espaldas=True, espejo=i == 1)
    F.cuerpo(c, 490, 400, 1.35, a, 'aleja', de_espaldas=True)
    return 490, 230


@_escena
def _microfonos(c, a, b, n, d):
    if not _escenario(c, 'sala_prensa'):
        _cielo(c, PAPEL)
        c.caja(0, 0, 960, 600, TRAMA)
    F.busto(c, 520, 220, 1.4, a, boca=1)
    for i, x in enumerate((90, 230, 370, 660, 800, 910)):
        lado = 1 if x < 500 else -1
        y = 430 + (i * 53) % 70
        c.tubo([(x, 660), (x + lado * 50, y + 40)], [14, 12], (40, 40, 40), 5)
        c.tubo([(x + lado * 50, y + 30), (x + lado * 62, y - 20)], [28, 32], (90, 90, 90) if i % 2 else PAPEL, 7)
    return 520, 220


# ════════════════════════════════════════════════════════════ premio
@_escena
def _balon_de_oro(c, a, b, n, d):
    if not _escenario(c, 'gala'):
        _cielo(c)
        _rayos(c, 690, 300, PAPEL, 40, 190, n, 1.3)
    F.busto(c, 320, 240, 1.45, a, boca=2)
    F.balon_oro(c, 690, 520, 2.3)
    return 480, 250


@_escena
def _alfombra(c, a, b, n, d):
    if not _escenario(c, 'gala'):
        _cielo(c)
        c.mancha([(400, 200), (600, 200), (860, 600), (160, 600)], (110, 110, 110), 6)
        for i in range(5):
            for lado in (-1, 1):
                x = 500 + lado * (150 + i * 74)
                c.caja(x - 7, 240 + i * 58, 14, 90 + i * 14, PAPEL, 4)
        az = random.Random(n)
        for _ in range(12):
            x, y = az.uniform(0, 960), az.uniform(40, 300)
            if abs(x - 500) > 140:
                _estallido(c, x, y, az.uniform(16, 40), PAPEL, 8, int(x), 0)
    gala = F.Persona(a.rasgos, dict(F.ROPA_DT), '', a.nombre, a.club, a.clave)
    F.cuerpo(c, 500, 372, 1.22, gala, 'puno', boca=2)
    return 510, 180


@_escena
def _sobre(c, a, b, n, d):
    _cielo(c, PAPEL)
    c.caja(0, 0, 960, 600, TRAMA)
    _rayos(c, 480, 260, PAPEL, 30, 170, n, 2)
    with c.en(480, 330, -4):
        c.mancha([(-240, -40), (240, -40), (240, 240), (-240, 240)], (40, 40, 40), 9)
        c.caja(-200, -260, 400, 330, PAPEL, 8)
        c.texto("Y EL PREMIO ES PARA…", 0, -218, 40, TINTA, 370)
        c.texto((a.nombre or a.club).upper(), 0, -128, 96, TINTA, 370)
        F.estrella(c, 0, -26, 40, NOCHE, 0)
        c.mancha([(-240, 20), (0, 150), (240, 20), (240, 240), (-240, 240)], (70, 70, 70), 9)
    return 480, 230


@_escena
def _trono(c, a, b, n, d):
    _cielo(c)
    _rayos(c, 480, 220, (90, 90, 90), 36, 160, n, 1.4)
    c.mancha([(340, 110), (400, 40), (440, 100), (480, 14), (520, 100), (560, 40), (620, 110), (620, 470), (340, 470)], PAPEL, 9)
    c.mancha([(372, 140), (588, 140), (588, 440), (372, 440)], TRAMA, 4)
    F.cuerpo(c, 470, 350, 1.3, a, 'sentado', boca=2)
    c.caja(250, 545, 460, 80, PAPEL, 8)
    return 480, 190


@_escena
def _aplausos(c, a, b, n, d):
    _cielo(c)
    c.mancha([(380, -10), (580, -10), (720, 600), (240, 600)], (90, 90, 90), 0)
    F.cuerpo(c, 480, 385, 1.1, a, 'alza', sostiene=lambda c, q: F.balon_oro(c, *_en_alto(q), .6))
    for i in range(11):
        F.hincha(c, i * 98, 545 + (i % 2) * 18, 1.25, (24, 24, 24) if i % 2 else (90, 90, 90), PAPEL, n * 9 + i, True, True)
    return 490, 200


# ════════════════════════════════════════════════════════════ promesa
@_escena
def _sombra_grande(c, a, b, n, d):
    _cielo(c, PAPEL)
    c.caja(0, 0, 960, 600, (222, 222, 222))
    c.caja(0, 500, 960, 100, PAPEL, 6)
    gigante = F.Persona(a.rasgos, {'uno': NOCHE, 'dos': NOCHE, 'diseno': 'liso', 'pantalon': NOCHE, 'medias': NOCHE, 'guantes': False,
                                   'traje': False}, '', '', a.club)
    with c._capa(c.s.get_rect()) as s:
        F.cuerpo(c, 650, 402, .98, gigante, 'alza', filo=0, sostiene=_copa_en_mano)
        sil = pygame.mask.from_surface(s, 60).to_surface(setcolor=(*NOCHE, 255), unsetcolor=(0, 0, 0, 0))
    c.s.blit(sil, (0, 0))
    F.cuerpo(c, 330, 420, .72, a, 'jarra')
    F.balon(c, 415, 530, 26, 10)
    return 480, 240


@_escena
def _domina_balon(c, a, b, n, d):
    if not _escenario(c, 'entrenamiento'):
        _cielo(c, PAPEL)
        c.caja(0, 0, 960, 420, TRAMA)
        for x in range(-40, 1000, 150):
            c.linea((x, 60), (x, 440), 9, NOCHE)
        c.linea((0, 90), (960, 90), 9, NOCHE)
        _pasto(c, 440)
    _sombra(c, 500, 548)
    F.cuerpo(c, 500, 340, 1.3, a, 'domina')
    F.balon(c, 640, 352, 38, 30)
    c.plumas([[(610, 300), (640, 284), (672, 300)], [(604, 280), (640, 258), (678, 280)]], 6)
    return 520, 190


@_escena
def _estrella_nace(c, a, b, n, d):
    _cielo(c)
    F.estrella(c, 560, 300, 290, PAPEL, 0, -8)
    F.estrella(c, 560, 300, 255, NOCHE, 0, -8)
    F.estrella(c, 560, 300, 232, PAPEL, 0, -8)
    F.busto(c, 560, 235, 1.3, a, boca=2)
    for x, y, r in ((110, 120, 40), (190, 320, 26), (90, 470, 34), (890, 90, 26), (880, 500, 40)):
        F.estrella(c, x, y, r, PAPEL, 0, x)
    return 560, 230


@_escena
def _conos(c, a, b, n, d):
    if not _escenario(c, 'entrenamiento'):
        _cielo(c, PAPEL)
        _rapidas(c, TINTA, n, 16, 40, 380)
        _pasto(c, 440)
    for i, x in enumerate((150, 330, 700, 880)):
        e = 1.0 + (i % 2) * .3
        with c.en(x, 540 + (i % 2) * 30, 0, e):
            c.mancha([(-12, -84), (12, -84), (34, 0), (-34, 0)], PAPEL, 6, lambda: c.caja(-40, -56, 80, 22, TINTA))
            c.caja(-44, -4, 88, 12, (40, 40, 40), 4)
    _sombra(c, 520, 545)
    F.cuerpo(c, 510, 350, 1.3, a, 'corre')
    F.balon(c, 640, 526, 34, 50)
    return 540, 180


@_escena
def _afiche(c, a, b, n, d):
    _cielo(c, (90, 90, 90))
    for y in range(0, 600, 50):
        for x in range(-60, 960, 120):
            c.caja(x + (y // 50 % 2) * 60, y, 120, 50, (150, 150, 150), 3)
    with c.en(520, 290, 3):
        c.mancha([(-190, -260), (190, -260), (190, 290), (-190, 290)], PAPEL, 9, lambda: (
            _rayos(c, 0, -20, TINTA, 34, 190, n), F.busto(c, 0, -70, 1.05, a)))
        c.caja(-190, 190, 380, 100, NOCHE)
        c.texto("EL FUTURO", 0, 246, 84, PAPEL, 350)
    F.hincha(c, 200, 470, 1.5, a.ropa['uno'], a.ropa['dos'], n, False, True)
    return 520, 220


# ════════════════════════════════════════════════════════════ rueda de prensa
def sala_de_prensa(c, quienes: list, club: str) -> tuple:
    """Uno o dos en la mesa, con el panel del club detrás. `quienes`: [(Persona, boca), …]."""
    ficha = identidad.de(club)
    _cielo(c, PAPEL)
    for i in range(7):
        for k in range(4):
            F.escudo(c, 30 + i * 150, 60 + k * 120, 50, tuple(ficha['principal']), tuple(ficha['secundario']), club=club)
    for i, (p, boca) in enumerate(quienes[:2]):
        solo = len(quienes) == 1
        F.busto(c, 480 if solo else 300 + i * 360, 255 if solo else 275, 1.3 if solo else 1.08, p, espejo=i == 1, boca=boca)
    c.caja(-10, 480, 980, 140, NOCHE)
    c.caja(-10, 494, 980, 6, PAPEL)
    for x, alto in ((330, 56), (405, 88), (480, 72), (555, 94), (630, 62)):
        c.linea((x, 492), (x, 492 - alto), 11, NOCHE)
        c.elipse(x, 492 - alto, 19, 27, PAPEL)
        c.elipse(x, 492 - alto, 14, 22, NOCHE)
    return 480, 270


@_escena
def _rueda_prensa(c, a, b, n, d):
    """`d['habla']`: 'dt', 'jugador' o 'dos'; el que contesta lleva la boca abierta."""
    dt, habla = _dt(d, a, n), d.get('habla')
    quienes = {'jugador': [(a, 1)], 'dos': [(dt, 1), (a, 0)]}.get(habla, [(dt, 1)])
    return sala_de_prensa(c, quienes, a.club)


# ════════════════════════════════════════════════════════════ dibujar
def _protagonistas(d: dict) -> tuple:
    clubes = [x for x in d.get('clubes') or [] if isinstance(x, dict) and x.get('nombre')]
    jugs = [x for x in d.get('jugadores') or [] if isinstance(x, dict)]
    fuera = []
    for i in range(2):
        club = clubes[i] if i < len(clubes) else ({'nombre': "Rival"} if clubes else {'nombre': "Alpha"})
        ficha = dict(identidad.de(club['nombre']), **{k: v for k, v in club.items() if k != 'nombre'}, nombre=club['nombre'])
        j = jugs[i] if i < len(jugs) else {'id': f"{club['nombre']}{d.get('n', 0) if not clubes else ''}", 'nombre': ''}
        fuera.append(F.persona(j, ficha, int(j.get('salto') or 0)))
    a, b = fuera
    if len(clubes) > 1:                                     # si los dos visten igual, el segundo va de alterno
        fa, fb = identidad.de(a.club), identidad.de(b.club)
        if not b.ropa['guantes']:
            b.ropa = F.ropa_de(identidad.alterna(dict(fa, principal=a.ropa['uno'], secundario=a.ropa['dos']) if not a.ropa['guantes'] else fa,
                                                 dict(fb, principal=b.ropa['uno'], secundario=b.ropa['dos'], pantalon=b.ropa['pantalon'],
                                                      medias=b.ropa['medias'], diseno=b.ropa['diseno'])))
    return a, b


def dibujar(nombre: str, d: Optional[dict], w: int, h: int, n: int = 0) -> pygame.Surface:
    """La escena `nombre` encuadrada en w × h."""
    d = d or {}
    a, b = _protagonistas(d)
    return encuadrar(lambda c: ESCENAS[nombre](c, a, b, n, d), w, h)


def encuadrar(pintar: Callable, w: int, h: int, foco: Optional[tuple] = None) -> pygame.Surface:
    """Dibuja una escena de 960 × 600 llenando w × h alrededor de su punto de interés."""
    k = max(w / ANCHO, h / ALTO)
    if foco is None:                                         # el foco lo da la propia escena: primero en pequeño
        foco = pintar(F.Lienzo((2, 2), (.002, 0, 0, .002, 0, 0))) or (ANCHO / 2, ALTO / 2)
    ve_w, ve_h = w / k, h / k
    x0 = min(max(0, foco[0] - ve_w / 2), ANCHO - ve_w)
    y0 = min(max(0, foco[1] - ve_h * .46), ALTO - ve_h)
    z = 3 if w < 200 else 2 if w < 500 else 1.5
    q = k * z
    c = F.Lienzo((math.ceil(w * z), math.ceil(h * z)), (q, 0, 0, q, -x0 * q, -y0 * q), round(6 * z))
    c.s.fill((*PAPEL, 255))
    pintar(c)
    s = pygame.Surface((w, h))
    s.blit(pygame.transform.smoothscale(c.s, (w, h)), (0, 0))
    return s


def foto(noticia: dict, w: int, h: int) -> Optional[pygame.Surface]:
    """La lámina de una noticia a w × h, o None si no lleva una dibujada."""
    nombre = noticia.get('lamina')
    if not isinstance(nombre, str) or nombre not in ESCENAS:
        return None
    d = noticia.get('lamina_datos')
    return dibujar(nombre, d if isinstance(d, dict) else {}, w, h, int(noticia.get('id') or 0))


# ════════════════════════════════════════════════════════════ piezas para las pantallas de cierre
def retrato(p: F.Persona, w: int, h: int, fondo=M.TONO, espejo: bool = False, boca: int = 0) -> pygame.Surface:
    """Cara y hombros de una persona en w × h (guardado)."""
    def crear():
        c = F.Lienzo((w * 2, h * 2), (2, 0, 0, 2, 0, 0), 9)
        c.s.fill((*fondo, 255))
        F.busto(c, w / 2, h * .46, h / 290, p, espejo, boca=boca)
        s = pygame.Surface((w, h))
        s.blit(pygame.transform.smoothscale(c.s, (w, h)), (0, 0))
        return s
    return M.capa(('retrato', p.clave, w, h, fondo, espejo, boca), crear)


def en_pantalla(screen, rect, clave: tuple, pintar: Callable, borde: int = M.BORDE) -> None:
    """Una escena dentro de `rect`, dibujada una sola vez por `clave`."""
    r = pygame.Rect(rect)
    screen.blit(M.capa(('escena', r.size) + clave, lambda: encuadrar(pintar, *r.size)), r.topleft)
    if borde:
        pygame.draw.rect(screen, M.TINTA, r, borde)


def dt_de(estado: dict) -> F.Persona:
    """Tú: la cara que elegiste en MI TÉCNICO o, sin editar, la que sale de tu nombre."""
    from alpha_football import tecnico
    return tecnico_como(tecnico.rasgos(estado), str(estado.get('dt_nombre') or 'DT'), getattr(estado.get('mi_equipo'), 'nombre', ''))


def tecnico_rival(dt: dict, club='', n: int = 0) -> F.Persona:
    """El DT de otro club, por su nombre: con su ficha (data/aspectos_dt.py) o una cara genérica que siempre es la misma."""
    nombre = str(dt.get('nombre') or '')
    p = F.persona({'id': nombre if nombre not in ('', 'dt') else n + 77, 'nombre': nombre, 'pais': dt.get('nacionalidad') or '', 'edad': dt.get('edad') or 0}, club, traje=True)
    edad = int(dt.get('edad') or 0)
    if edad >= 56 and p.rasgos['color'] != 'cano' and normal(nombre) not in FICHAS_DT:          # al genérico también se le nota la edad
        p.rasgos = dict(p.rasgos, color='cano')
        p.clave = (tuple(p.rasgos.values()), *p.clave[1:])
    return p


def tecnico_como(r: dict, nombre: str = '', club: str = '') -> F.Persona:
    return F.Persona(r, dict(F.ROPA_DT), '', nombre, club, ('dt', tuple(r.values())))


def presidente(estado: dict) -> F.Persona:
    nombre = getattr(estado.get('mi_equipo'), 'nombre', '')
    p = F.persona({'id': f"presidente-{nombre}", 'nombre': 'Presidente'}, nombre, traje=True)
    p.rasgos = dict(p.rasgos, pelo='entradas', barba='bigote', extras=())   # entradas y bigote: se nota quién firma los cheques
    return p


def apreton(c, dt, presi, n) -> tuple:
    _cielo(c, PAPEL)
    c.caja(0, 0, 960, 600, TRAMA)
    _rayos(c, 480, 260, PAPEL, 30, 150, n, 2.2)
    F.cuerpo(c, 657, 345, 1.1, presi, 'da_la_mano', espejo=True, boca=2)
    F.cuerpo(c, 304, 345, 1.1, dt, 'da_la_mano', boca=2)
    return 480, 230


def regano(c, dt, presi, n) -> tuple:
    _cielo(c)
    _rayos(c, 640, 180, (80, 80, 80), 40, 120, n, 1.6)
    F.cuerpo(c, 715, 380, 1.75, presi, 'senala', espejo=True, b2=78, c2=2)
    F.cuerpo(c, 270, 440, 1.25, dt, 'abatido')
    c.mancha([(300, 40), (470, 30), (460, 130), (420, 134), (440, 170), (384, 138), (296, 140)], PAPEL, 7)
    c.texto("¡USTED!", 382, 86, 62, TINTA, 140)
    return 480, 250


def _caja_de_cosas(c, q) -> None:
    """La caja del despedido, agarrada por los lados."""
    with c.en((q['m1'][0] + q['m2'][0]) / 2, q['m1'][1]):
        F.copa(c, -14, -12, .3)
        F.balon(c, 20, -24, 15, 10)
        c.caja(-44, -16, 88, 50, PAPEL, 5)
        c.linea((-44, 0), (44, 0), 3)


def se_va_con_caja(c, dt, presi, n) -> tuple:
    _cielo(c)
    c.mancha([(560, 60), (760, 60), (760, 470), (560, 470)], PAPEL, 8)
    c.mancha([(560, 470), (760, 470), (900, 600), (300, 600)], (190, 190, 190), 0)
    F.cuerpo(c, 480, 365, 1.45, dt, 'muestra', ca=14, sostiene=_caja_de_cosas)
    _lluvia(c, n, (150, 150, 150), 50)
    return 490, 220


def despedida(c, dt, presi, n) -> tuple:
    _cielo(c, PAPEL)
    _publico(c, 60, 330, n, True)
    _pasto(c, 430)
    _sombra(c, 480, 560, 130)
    F.cuerpo(c, 480, 355, 1.35, dt, 'puno', de_espaldas=True)
    return 480, 220


def telefono_mudo(c, dt, presi, n) -> tuple:
    _cielo(c, (200, 200, 200))
    c.caja(0, 0, 960, 600, TRAMA)
    F.busto(c, 330, 230, 1.35, dt)
    c.caja(0, 500, 960, 120, PAPEL, 8)
    with c.en(680, 470, 0, 1.5):
        c.mancha([(-90, 40), (90, 40), (62, -22), (-62, -22)], (40, 40, 40), 7)
        c.elipse(0, 8, 30, 24, PAPEL, 5)
        c.tubo([(-84, -34), (-60, -48), (60, -48), (84, -34)], [18, 11, 11, 18], (40, 40, 40), 7)
        c.plumas([[(-60, -52), (0, -56), (60, -52)]], 4, 170)
    for i in range(3):
        c.elipse(620 + i * 60, 290, 17, 17, TINTA, 0)
    return 500, 290
