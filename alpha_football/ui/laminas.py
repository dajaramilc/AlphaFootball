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
from contextlib import contextmanager
from typing import Any, Callable, Optional

import pygame

from alpha_football import identidad
from alpha_football.aspecto import FICHAS_DT, normal
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import fondos
from alpha_football.ui import manga as M
from alpha_football.ui import porteria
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


SIN_LADO = {'tribuna_noche', 'tribuna_dia', 'bengalas', 'calle', 'callejon', 'estadio_vacio', 'entrenamiento', 'vestuario',
            'sala_trofeos', 'sala_prensa', 'gala', 'arco_frente'}                             # se pueden voltear
PARECIDOS = {'tribuna_noche': ('tribuna_noche', 'bengalas', 'tribuna_noche'), 'bengalas': ('bengalas', 'bengalas', 'tribuna_noche'),
             'gala': ('gala', 'gala', 'sala_trofeos'), 'sala_trofeos': ('sala_trofeos', 'gala')}
_VARIA = 0                  # sale del id de la noticia mientras se dibuja una lámina; 0: el fondo tal cual


def _escenario(c, nombre: str, velo: tuple = (), zoom: float = 1.0, cx: float = .5, cy: float = .5) -> bool:
    """Pone detrás el fondo pintado; False si no está (la escena dibuja entonces el suyo). `velo`: (gris, fuerza) para apagarlo;
    `zoom` lo acerca hacia (cx, cy), de 0 a 1."""
    espejo = False
    if _VARIA and nombre in SIN_LADO:                        # la misma escena no sale siempre con el mismo fondo
        espejo = bool(_VARIA % 2)
        otros = PARECIDOS.get(nombre, (nombre,))
        nombre = otros[_VARIA // 2 % len(otros)]
        zoom *= 1 + (_VARIA // 6 % 3) * .09
    w, h = ANCHO * zoom, ALTO * zoom
    x, y = -(w - ANCHO) * cx, -(h - ALTO) * cy
    (x0, y0), (x1, y1) = c._px([(x, y), (x + w, y + h)])
    return fondos.poner(c.s, nombre, (x0, y0, x1 - x0, y1 - y0), velo, espejo)


# ---- luz y profundidad
_ORLA: dict = {}


def _orla(c, fuerza: int = 150) -> None:
    """Oscurece las esquinas y el pie: lleva los ojos al centro."""
    if fuerza not in _ORLA:
        s = pygame.Surface((48, 30), pygame.SRCALPHA)
        for x in range(48):
            for y in range(30):
                d = math.hypot((x - 23.5) / 30, (y - 13) / 21)
                s.set_at((x, y), (0, 0, 0, round(fuerza * min(1, max(0, d - .42) / .55) ** 1.4)))
        _ORLA[fuerza] = s
    if c.k > .02:
        c.s.blit(pygame.transform.smoothscale(_ORLA[fuerza], c.s.get_size()), (0, 0))


def _haz(c, x, y, x1, y1, ancho, alfa: int = 70) -> None:
    """Un chorro de luz de (x, y) al piso en (x1, y1)."""
    if c.k < .02:
        return
    s = pygame.Surface(c.s.get_size(), pygame.SRCALPHA)
    for i, k in enumerate((1.0, .74, .5)):
        capa = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        q = c._px([(x - 26 * k, y), (x + 26 * k, y), (x1 + ancho * k, y1), (x1 - ancho * k, y1)])
        pygame.draw.polygon(capa, (255, 255, 255, alfa // 3 + i * 4), q)
        s.blit(capa, (0, 0))
    c.s.blit(s, (0, 0))


def _aura(c, x, y, r, alfa: int = 150) -> None:
    """Resplandor detrás de una figura, para que se despegue del fondo."""
    if c.k < .02:
        return
    if 'aura' not in _ORLA:
        s = pygame.Surface((48, 48), pygame.SRCALPHA)
        for i in range(48):
            for j in range(48):
                s.set_at((i, j), (255, 255, 255, round(255 * max(0, 1 - math.hypot(i - 23.5, j - 23.5) / 24) ** 1.5)))
        _ORLA['aura'] = s
    px, py = c._px([(x, y)])[0]
    lado = max(2, round(2 * r * c.k))
    s = pygame.transform.smoothscale(_ORLA['aura'], (lado, lado))
    s.set_alpha(alfa)
    c.s.blit(s, (px - lado / 2, py - lado / 2))


@contextmanager
def _lejos(c, luz: int = 130):
    """Lo que se dibuje dentro queda en segundo plano: más oscuro (`luz`, de 0 a 255)."""
    with c._capa(c.s.get_rect()) as s:
        yield
        s.fill((luz, luz, luz, 255), special_flags=pygame.BLEND_RGBA_MULT)
    c.s.blit(s, (0, 0))


def _arco(c, x0, x1, y0, y1, g=24, golpe=None, hondo=1.0) -> None:
    """La portería de frente (ui/porteria.py); `golpe`: el punto donde el balón hunde la red."""
    (a, b), (e, f) = c._px([(x0, y0), (x1, y1)])
    if c.k > .02:
        porteria.pintar(c.s, a, e, b, f, g * c.k, c._px([golpe])[0] if golpe else (0, 0), .9 if golpe else 0, hondo=hondo)


def _estela(c, puntos, ancho=30, color=PAPEL) -> None:
    """La cola que deja un balón: de fina a gruesa."""
    n = len(puntos) - 1
    c.tubo(puntos, [ancho * (.08 + .92 * i / n) for i in range(n + 1)], color, 0)


def _confeti_cerca(c, n=1, colores=(255, 205, 120)) -> None:
    """Unos pocos papeles grandes, pegados a la cámara."""
    az = random.Random(n + 500)
    for i in range(9):
        x, y = az.uniform(0, ANCHO), az.uniform(0, 210) if i % 2 else az.uniform(380, ALTO)
        with c.en(x, y, az.uniform(0, 180)):
            r = az.uniform(12, 21)
            c.mancha([(-r, -r * .5), (r * .9, -r * .62), (r, r * .5), (-r * .8, r * .6)], az.choice(colores), 3)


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
    if _escenario(c, 'arco', (0, 40), 1.12, 1, .55):
        golpe = (800, 260)
    else:
        _estadio(c, n)
        _arco(c, 560, 1180, 110, 520, 26, (800, 260))
        golpe = (800, 260)
    _estallido(c, *golpe, 128, PAPEL, 15, n, 6)
    _estela(c, [(380, 500), (520, 440), (660, 350), (770, 282)], 34)
    F.balon(c, *golpe, 58, 20)
    _sombra(c, 270, 566, 150)
    F.cuerpo(c, 262, 352, 1.3, a, 'remate')
    _orla(c, 130)
    return 500, 250


@_escena
def _atajada(c, a, b, n, d):
    _estadio(c, n, 480, fondo='tribuna_noche')
    _orla(c, 150)
    _arco(c, 56, 904, 62, 536, 30, hondo=1.25)
    arquero = F.Persona(a.rasgos, F.ropa_de(identidad.de(a.club), True) if not a.ropa['guantes'] else a.ropa, a.numero if a.ropa['guantes'] else 1,
                        a.nombre, a.club, a.clave)
    _estallido(c, 806, 176, 118, PAPEL, 13, n, 6)
    _estela(c, [(1010, 590), (960, 470), (890, 310), (820, 196)], 26)
    F.balon(c, 806, 168, 52, 40)
    c.elipse(420, 562, 210, 16, (60, 60, 60))
    F.cuerpo(c, 416, 344, 1.42, arquero, 'vuelo')
    return 560, 280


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
    if not _escenario(c, 'bengalas', (), 1.9, .72, .42):
        _cielo(c)
        _publico(c, 30, 260, n)
    F.bandera(c, 150, 400, 400, uno, dos, -10)
    F.bandera(c, 650, 380, 420, uno, dos, 7, 1.1)
    with _lejos(c, 205):
        _hinchas(c, 390, uno, dos, n, 1.0)
    _hinchas(c, 540, uno, dos, n + 1, 1.7)
    _confeti(c, n, 34, (uno, dos, PAPEL))
    _orla(c, 120)
    return 480, 300


@_escena
def _banca(c, a, b, n, d):
    if not _escenario(c, 'banquillo'):
        _estadio(c, n)
    for i, (x, y, pose, e) in enumerate(((150, 372, 'festejo', 1.1), (842, 366, 'salto', 1.1), (330, 330, 'puno', 1.05))):
        _sombra(c, x, 562 if i < 2 else 520, 90)
        F.cuerpo(c, x, y, e, F.comparsa(a, n + i), pose, espejo=i == 1)
    _aura(c, 580, 270, 300, 120)
    _sombra(c, 580, 580, 110)
    F.cuerpo(c, 580, 360, 1.42, _dt(d, a, n), 'salto')
    _orla(c, 110)
    return 540, 250


@_escena
def _marcador(c, a, b, n, d):
    _estadio(c, n)
    for x in (270, 690):
        c.linea((x, -10), (x, 90), 9, (30, 30, 30))
    c.mancha([(112, 74), (848, 74), (822, 402), (138, 402)], (46, 46, 46), 10)
    c.mancha([(136, 96), (824, 96), (802, 380), (158, 380)], NOCHE, 0)
    for i in range(15):                                                       # los renglones de luces de la pantalla
        c.linea((142 + i * 1.2, 106 + i * 19), (818 - i * 1.2, 106 + i * 19), 2, (34, 34, 34))
    for i in range(8):
        c.elipse(168 + i * 89, 86, 9, 6, PAPEL)
    clubes, goles = d.get('clubes') or [{'nombre': a.club}], d.get('goles')
    for k, x in enumerate((270, 690)):
        cl = clubes[k] if k < len(clubes) else {'nombre': 'Rival'}
        f = cl if 'principal' in cl else identidad.de(cl['nombre'])
        F.escudo(c, x, 212, 146, tuple(f['principal']), tuple(f['secundario']), club=cl['nombre'])
        c.texto(cl['nombre'], x, 330, 38, PAPEL, 210)
    c.texto(f"{goles[0]}-{goles[1]}" if goles else "vs", 480, 236, 190, PAPEL, 210)
    _aura(c, 480, 240, 420, 26)
    for i in range(12):
        F.hincha(c, i * 90 - 10, 580 + (i % 2) * 16, 1.2, NOCHE, NOCHE, n * 9 + i, i % 3 != 1, True)
    return 480, 250


@_escena
def _lluvia_heroica(c, a, b, n, d):
    if not _escenario(c, 'tribuna_noche', (0, 120), 1.15, .5, .7):
        _estadio(c, n)
    _haz(c, 860, -40, 520, 590, 250, 80)
    _aura(c, 520, 270, 330, 110)
    c.elipse(520, 572, 260, 24, (190, 190, 190))
    _lluvia(c, n + 3, (150, 150, 150), 60)
    _sombra(c, 520, 572, 130)
    F.cuerpo(c, 520, 352, 1.42, a, 'puno')
    _lluvia(c, n, PAPEL, 34)
    _orla(c, 170)
    return 540, 230


@_escena
def _portada(c, a, b, n, d):
    if not _escenario(c, 'tribuna_noche', (0, 90), 1.4, .2, .4):
        _cielo(c)
    c.mancha([(366, 0), (960, 0), (960, 600), (186, 600)], PAPEL, 0, lambda: _rayos(c, 600, 260, TINTA, 46, 285, n, 1.4))
    c.mancha([(340, -5), (366, -5), (186, 605), (160, 605)], PAPEL, 5)
    if a.numero:
        c.texto(a.numero, 158, 256, 336, TINTA, 226)
        c.texto(a.numero, 146, 244, 330, PAPEL, 220)
    F.busto(c, 596, 236, 1.55, a, boca=2 if n % 2 else 0)
    return 540, 240


@_escena
def _chilena(c, a, b, n, d):
    if not _escenario(c, 'arco', (0, 60), 1.1, 0, .4):
        _estadio(c, n, 500)
    _rayos(c, 590, 140, (225, 225, 225), 24, 210, n, .8)
    _estallido(c, 590, 140, 160, PAPEL, 15, n)
    F.balon(c, 588, 84, 56, 10)
    _sombra(c, 430, 566, 190)
    F.cuerpo(c, 480, 322, 1.42, a, 'chilena')
    _orla(c, 120)
    return 510, 240


@_escena
def _duelo(c, a, b, n, d):
    if not _escenario(c, 'tribuna_dia', (), 1.2, .5, .75):
        _estadio(c, n, noche=False)
    _rapidas(c, PAPEL, n, 10, 60, 400)
    _sombra(c, 290, 574, 140)
    _sombra(c, 690, 574, 130)
    F.cuerpo(c, 690, 362, 1.4, b, 'corre', espejo=True)
    F.cuerpo(c, 290, 362, 1.4, a, 'remate')
    for i in range(9):
        c.elipse(420 + i * 19, 572 - abs(i - 4) * 5, 11 + i % 3 * 5, 9 + i % 3 * 4, PAPEL, 3)
    F.balon(c, 486, 540, 40, 25)
    _orla(c, 90)
    return 480, 250


@_escena
def _rodillas(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (0, 40), 1.1, .5, .8):
        _estadio(c, n, 440)
    _aura(c, 560, 270, 330, 130)
    for i in range(11):
        c.pincel([(-20 + i * 30, 562 + i % 3 * 12), (200 + i * 20, 556 + i % 3 * 11), (430 + i * 8, 546)], 9, PAPEL if i % 3 else TINTA, -1)
    F.cuerpo(c, 560, 394, 1.62, a, 'rodillas')
    _confeti(c, n, 30)
    _orla(c, 120)
    return 540, 250


@_escena
def _cara_a_cara(c, a, b, n, d):
    if not _escenario(c, 'tribuna_dia', (255, 90), 1.3, .1, .4):
        _cielo(c, PAPEL)
    derecha = [(540, 0), (960, 0), (960, 600), (420, 600)]
    c.mancha(derecha, NOCHE, 0, lambda: _escenario(c, 'tribuna_noche', (0, 110), 1.3, .9, .4))
    _rayos(c, 480, 260, PAPEL, 20, 330, n, .7)
    F.busto(c, 734, 246, 1.52, b, True)
    c.mancha([(0, 0), (540, 0), (420, 600), (0, 600)], PAPEL, 0, lambda: (
        _escenario(c, 'tribuna_dia', (255, 90), 1.3, .1, .4), _rayos(c, 480, 260, TINTA, 20, 330, n + 1, .7), F.busto(c, 226, 246, 1.52, a)))
    rayo = [(566, -10), (520, 160), (560, 175), (470, 340), (512, 356), (404, 612), (440, 372), (398, 356), (478, 190), (440, 174), (526, -10)]
    c.mancha(rayo, PAPEL, 8)
    return 480, 240


@_escena
def _derrota(c, a, b, n, d):
    if not _escenario(c, 'tribuna_noche', (0, 140), 1.15, .5, .8):
        _estadio(c, n)
    with _lejos(c, 150):
        for x, y, e, pose, q in ((176, 372, .8, 'festejo', a), (60, 380, .78, 'salto', F.comparsa(a, n)), (300, 366, .74, 'puno', F.comparsa(a, n + 1))):
            F.cuerpo(c, x, y, e, q, pose)
    _haz(c, 760, -40, 640, 590, 220, 85)
    c.elipse(640, 576, 210, 20, (170, 170, 170))
    _sombra(c, 640, 576, 120)
    F.cuerpo(c, 640, 356, 1.45, b, 'lamento')
    _lluvia(c, n, (190, 190, 190), 40)
    _orla(c, 180)
    return 560, 240


# ════════════════════════════════════════════════════════════ logro
def _en_alto(q) -> tuple:
    """El punto entre las dos manos levantadas."""
    return (q['m1'][0] + q['m2'][0]) / 2, (q['m1'][1] + q['m2'][1]) / 2


def _copa_en_mano(c, q):
    F.copa(c, *_en_alto(q), .82)


@_escena
def _copa_arriba(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (0, 110), 1.3, .6, .3):
        _cielo(c)
    _rayos(c, 520, 130, PAPEL, 30, 200, n, .8)
    _aura(c, 520, 150, 280, 190)
    with _lejos(c, 170):
        for i, x in enumerate((110, 262, 780, 922)):
            F.cuerpo(c, x, 452, .95, F.comparsa(a, n + 7 + i), 'festejo', espejo=i > 1)
    for i, x in enumerate((210, 356, 690, 840)):
        F.cuerpo(c, x, 520 + (i in (0, 3)) * 24, 1.12, F.comparsa(a, n + i), ('festejo', 'alza')[i % 2], espejo=i > 1)
    F.cuerpo(c, 520, 482, 1.22, a, 'alza', sostiene=_copa_en_mano, boca=1)
    _confeti(c, n, 60)
    _confeti_cerca(c, n, (255, 205, a.ropa['uno']))
    _orla(c, 110)
    return 520, 260


@_escena
def _medalla_oro(c, a, b, n, d):
    if not _escenario(c, 'gala', (0, 40)) and not _escenario(c, 'bengalas', (0, 90), 1.3, .4, .3):
        _cielo(c)
    _aura(c, 540, 260, 420, 170)
    F.busto(c, 540, 236, 1.5, a, boca=2)
    F.medalla(c, 530, 520, 1.35)
    for x, y, r in ((560, 470, 26), (470, 500, 16), (606, 560, 18)):
        F.estrella(c, x, y, r, PAPEL, 4, x)
    _confeti(c, n, 40)
    _confeti_cerca(c, n)
    _orla(c, 120)
    return 540, 290


@_escena
def _podio(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (0, 110), 1.2, .5, .5):
        _cielo(c)
    _haz(c, 200, -40, 480, 420, 150, 60)
    _haz(c, 760, -40, 480, 420, 150, 60)
    _aura(c, 480, 190, 300, 150)
    for x, y, w, t in ((130, 462, 226, "2"), (604, 488, 226, "3"), (352, 392, 256, "1")):
        c.mancha([(x, y), (x + w, y), (x + w - 18, y - 24), (x + 18, y - 24)], PAPEL, 6)
        c.caja(x, y, w, 260, (236, 236, 236) if t == "1" else (170, 170, 170), 7)
        c.caja(x + w - 40, y + 4, 36, 250, TRAMA)
        c.texto(t, x + w / 2, y + 78, 140, TINTA)
    F.cuerpo(c, 243, 304, .92, F.comparsa(b, n), 'jarra')
    F.cuerpo(c, 717, 330, .92, F.comparsa(b, n + 1), 'parado', espejo=True)
    F.cuerpo(c, 480, 220, 1.0, a, 'festejo', boca=1)
    _confeti(c, n, 46)
    _confeti_cerca(c, n)
    return 480, 250


@_escena
def _vitrina(c, a, b, n, d):
    if not _escenario(c, 'sala_trofeos', (0, 60)):
        _cielo(c, (34, 34, 34))
        c.caja(90, 40, 780, 520, (70, 70, 70), 12)
        c.caja(90, 300, 780, 18, (34, 34, 34))
    _haz(c, 480, -40, 480, 470, 330, 90)
    c.mancha([(60, 470), (900, 470), (960, 620), (0, 620)], (44, 44, 44), 7)
    c.mancha([(60, 470), (900, 470), (908, 492), (52, 492)], (200, 200, 200), 5)
    _aura(c, 480, 250, 360, 130)
    for x, e in ((196, 1.35), (764, 1.35)):
        c.elipse(x, 476, 84, 11, NOCHE)
        F.copa(c, x, 474, e)
    F.balon_oro(c, 338, 474, 1.15)
    F.medalla(c, 628, 410, 1.15)
    c.elipse(480, 478, 130, 14, NOCHE)
    F.copa(c, 480, 476, 2.3)
    F.escudo(c, 480, 545, 96, a.ropa['uno'], a.ropa['dos'], club=a.club)
    _orla(c, 150)
    return 480, 300


@_escena
def _sello(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (0, 150), 1.2, .5, .3):
        _cielo(c)
    _rayos(c, 480, 280, (150, 150, 150), 40, 90, n, 1.1)
    _estallido(c, 480, 280, 252, PAPEL, 20, n, 8)
    F.estrella(c, 480, 268, 164, NOCHE, 0)
    F.escudo(c, 480, 284, 132, a.ropa['uno'], a.ropa['dos'], club=a.club)
    for x, r in ((150, 60), (810, 60), (240, 34), (720, 34)):
        F.estrella(c, x, 130 if r > 40 else 470, r, PAPEL, 5, x)
    _orla(c, 140)
    return 480, 280


@_escena
def _dt_en_hombros(c, a, b, n, d):
    if not _escenario(c, 'bengalas'):
        _estadio(c, n)
    _aura(c, 500, 170, 330, 170)
    with _lejos(c, 165):
        for i, x in enumerate((70, 250, 740, 900)):
            F.cuerpo(c, x, 430, .92, F.comparsa(a, n + 9 + i), 'festejo', espejo=i > 1)
    F.cuerpo(c, 500, 282, 1.15, _dt(d, a, n), 'a_hombros', boca=1)
    for i, x in enumerate((150, 850, 372, 628)):
        F.cuerpo(c, x, 505, 1.25, a if i == 2 else F.comparsa(a, n + i), 'festejo' if i < 2 else 'alza', espejo=i in (1, 3))
    _confeti(c, n, 46)
    _confeti_cerca(c, n)
    return 500, 250


@_escena
def _beso_copa(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (0, 50), 1.3, .5, .3):
        _estadio(c, n)
    _aura(c, 560, 280, 420, 140)
    F.busto(c, 380, 252, 1.62, a, boca=2)
    F.copa(c, 716, 560, 2.7, 8)
    for x, y, r in ((650, 210, 34), (840, 330, 22), (800, 150, 18)):
        F.estrella(c, x, y, r, PAPEL, 5, x)
    _confeti(c, n, 40)
    _confeti_cerca(c, n)
    return 520, 280


@_escena
def _reverencia(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    if not _escenario(c, 'bengalas', (), 1.25, .6, .5):
        _estadio(c, n)
    F.bandera(c, 90, 470, 300, uno, dos, -10)
    F.bandera(c, 690, 470, 300, uno, dos, 8)
    _aura(c, 480, 260, 330, 150)
    _sombra(c, 480, 584, 140)
    F.cuerpo(c, 480, 366, 1.5, a, 'festejo', de_espaldas=True)
    _confeti(c, n, 30)
    _orla(c, 120)
    return 480, 250


@_escena
def _revista(c, a, b, n, d):
    if not _escenario(c, 'callejon', (0, 70), 1.3) and not _escenario(c, 'calle', (0, 110), 1.5, .5, .4):
        _cielo(c, (70, 70, 70))
    for g, x in ((-17, 250), (15, 740)):                                       # otros ejemplares, detrás
        with c.en(x, 330, g):
            c.caja(-185, -250, 370, 500, (120, 120, 120), 8)
            c.caja(-185, -250, 370, 76, (60, 60, 60))
    with c.en(490, 304, -4):
        c.caja(-222, -290, 484, 640, NOCHE)
        c.mancha([(-242, -310), (242, -310), (242, 330), (-242, 330)], PAPEL, 8, lambda: (
            _rayos(c, 10, 0, TINTA, 34, 250, n), F.busto(c, 6, -36, 1.4, a, boca=2)))
        c.caja(-242, -310, 484, 92, NOCHE)
        c.texto("ALPHA", 0, -258, 100, PAPEL, 430)
        c.mancha([(-242, 176), (150, 176), (118, 250), (-242, 250)], NOCHE, 0)
        c.texto((a.nombre or a.club).split()[-1].upper(), -72, 220, 60, PAPEL, 300)
    _orla(c, 140)
    return 490, 290


# ════════════════════════════════════════════════════════════ ascenso
@_escena
def _sube_escalera(c, a, b, n, d):
    if not _escenario(c, 'tribuna_noche', (0, 70), 1.3, .5, .2):
        _cielo(c)
    _haz(c, 960, -60, 420, 520, 260, 80)
    _aura(c, 860, 90, 330, 170)
    for i in range(7):
        x, y = i * 140 - 20, 604 - i * 62
        c.caja(x, y, 1100, 660, (34, 34, 34) if i % 2 else (52, 52, 52), 0)
        c.caja(x, y, 1100, 15, PAPEL, 4)
    F.cuerpo(c, 480, 262, 1.14, a, 'escalon')
    F.copa(c, 884, 226, 1.35)
    _orla(c, 110)
    return 560, 240


@_escena
def _primera(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (0, 120), 1.2, .5, .4):
        _cielo(c)
    _rayos(c, 480, 260, PAPEL, 30, 330, n, .9)
    c.texto("1ª", 268, 304, 470, TINTA, 380)
    c.texto("1ª", 252, 288, 460, PAPEL, 370)
    _aura(c, 670, 270, 300, 150)
    F.cuerpo(c, 672, 372, 1.45, a, 'puno', boca=1)
    _confeti(c, n, 40)
    return 500, 250


@_escena
def _pelotera(c, a, b, n, d):
    if not _escenario(c, 'bengalas', (), 1.1, .5, .6):
        _estadio(c, n, 480)
    with _lejos(c, 180):
        for i, x in enumerate((60, 230, 730, 900)):
            F.cuerpo(c, x, 350, .9, F.comparsa(a, n + 9 + i), ('puno', 'festejo')[i % 2], espejo=i > 1)
    for i, (x, y, pose) in enumerate(((160, 396, 'salto'), (812, 400, 'salto'), (314, 350, 'festejo'), (664, 350, 'puno'))):
        _sombra(c, x, 580 if i < 2 else 548, 90)
        F.cuerpo(c, x, y, 1.18, F.comparsa(a, n + i), pose, espejo=i % 2 == 1)
    _sombra(c, 490, 590, 110)
    F.cuerpo(c, 490, 352, 1.5, a, 'salto', boca=1)
    _confeti(c, n, 46)
    _confeti_cerca(c, n)
    return 490, 250


@_escena
def _trapo(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    if not _escenario(c, 'bengalas', (), 1.8, .6, .4):
        _cielo(c)
        _publico(c, 20, 200, n)
    with _lejos(c, 200):
        _hinchas(c, 250, uno, dos, n, 1.05)
    onda = [(-450 + i * 90, 10 * math.sin(i * 1.3 + n)) for i in range(11)]
    with c.en(480, 392, -3):
        c.forma([(x, y - 92) for x, y in onda] + [(x, y + 84) for x, y in reversed(onda)], PAPEL, 9)
        for x, y in onda[1::3]:
            c.plumas([[(x, y - 84), (x + 8, y - 40), (x + 2, y + 6)]], 4, 150)
        c.texto("¡VOLVIMOS!" if n % 2 else "¡SUBIMOS!", 0, 4, 160, TINTA, 800)
    _hinchas(c, 580, uno, dos, n + 3, 1.5, True, False)
    _confeti(c, n, 30)
    _orla(c, 120)
    return 480, 340


@_escena
def _bus_campeon(c, a, b, n, d):
    uno, dos = a.ropa['uno'], a.ropa['dos']
    if not _escenario(c, 'calle', (), 1.1, .5, .3):
        _escenario(c, 'tribuna_dia', (255, 60)) or _cielo(c, PAPEL)
    _aura(c, 420, 170, 330, 130)
    for i in range(5):
        F.cuerpo(c, 176 + i * 152, 268, .9, a if i == 2 else F.comparsa(a, n + i), ('puno', 'festejo', 'alza', 'festejo', 'salto')[i],
                 sostiene=_copa_en_mano if i == 2 else None, espejo=i > 2)
    c.mancha([(62, 262), (872, 262), (904, 300), (904, 500), (62, 500)], uno, 10)
    c.caja(62, 372, 842, 34, dos, 4)
    c.caja(62, 262, 812, 12, PAPEL, 4)
    c.texto("CAMPEONES DE ASCENSO", 470, 322, 62, F._color_numero(dict(a.ropa, diseno='liso'))[0], 740)
    for i in range(5):
        c.caja(96 + i * 150, 416, 116, 58, (60, 60, 60), 5)
        c.mancha([(110 + i * 150, 468), (140 + i * 150, 422), (166 + i * 150, 422), (136 + i * 150, 468)], (190, 190, 190), 0)
    c.elipse(884, 452, 15, 19, PAPEL, 5)
    _hinchas(c, 566, uno, dos, n, 1.25, True)
    _confeti(c, n, 46)
    return 480, 260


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
    if not _escenario(c, 'banquillo'):
        _estadio(c, n)
    _aura(c, 470, 270, 330, 120)
    _sombra(c, 470, 584, 130)
    F.cuerpo(c, 470, 366, 1.52, _dt(d, a, n), 'senala')
    c.mancha([(690, 44), (936, 22), (914, 162), (772, 172), (704, 214), (722, 166), (676, 162)], PAPEL, 8)
    c.texto("¡ARRIBA!", 808, 100, 68, TINTA, 196)
    _orla(c, 110)
    return 540, 250


@_escena
def _dt_espaldas(c, a, b, n, d):
    if not _escenario(c, 'tribuna_noche', (0, 30), 1.1, .5, .8):
        _estadio(c, n, 400)
    for i, (x, e) in enumerate(((90, .6), (270, .5), (770, .52), (900, .62))):
        _sombra(c, x, 470 + e * 40, 40)
        F.cuerpo(c, x, 440, e, F.comparsa(a if i % 2 else b, n + i), 'corre', espejo=i % 2 == 1)
    _haz(c, 160, -40, 500, 620, 260, 60)
    _aura(c, 510, 230, 330, 130)
    F.cuerpo(c, 510, 470, 2.05, _dt(d, a, n), 'jarra', de_espaldas=True)
    _orla(c, 130)
    return 510, 260


@_escena
def _pizarra(c, a, b, n, d):
    if not _escenario(c, 'vestuario', (0, 50), 1.2, .3, .3):
        _cielo(c, (150, 150, 150))
        c.caja(0, 0, 960, 600, TRAMA)
    _haz(c, 330, -40, 330, 500, 330, 70)
    c.mancha([(40, 40), (612, 62), (612, 452), (40, 478)], (96, 96, 96), 10)
    c.mancha([(60, 62), (594, 82), (594, 434), (60, 456)], (26, 26, 26), 4)
    for q in ([(80, 84), (574, 100), (574, 418), (80, 434)], [(80, 190), (170, 190), (170, 328), (80, 328)], [(574, 200), (492, 200), (492, 318), (574, 318)]):
        for u, v in zip(q, q[1:] + q[:1]):
            c.linea(u, v, 4, (210, 210, 210))
    c.linea((330, 92), (330, 426), 4, (210, 210, 210))
    for i in range(24):
        q = i * math.pi / 12
        c.linea((330 + 56 * math.cos(q), 259 + 60 * math.sin(q)), (330 + 56 * math.cos(q + .27), 259 + 60 * math.sin(q + .27)), 4, (210, 210, 210))
    az = random.Random(n)
    for i in range(5):
        x, y = 130 + (i % 2) * 90 + az.uniform(-14, 14), 134 + i * 62
        c.linea((x - 13, y - 13), (x + 13, y + 13), 7, PAPEL)
        c.linea((x + 13, y - 13), (x - 13, y + 13), 7, PAPEL)
        if i % 2:
            fx, fy = x + 190 + i * 16, y - 26 + i * 10
            c.pincel([(x + 22, y), (x + 100, y - 40 + i * 12), (fx, fy)], 9, PAPEL, 1)
            c.mancha([(fx + 22, fy + 4), (fx - 8, fy - 16), (fx - 4, fy + 18)], PAPEL, 0)
    for x, y in ((420, 170), (455, 262), (418, 352)):
        c.elipse(x, y, 17, 17, PAPEL)
        c.elipse(x, y, 10, 10, (26, 26, 26))
    _aura(c, 740, 260, 280, 120)
    F.cuerpo(c, 752, 372, 1.55, _dt(d, a, n), 'senala', espejo=True)
    _orla(c, 120)
    return 560, 250


@_escena
def _dt_presentado(c, a, b, n, d):
    if not _escenario(c, 'sala_prensa', (0, 30)):
        _cielo(c, PAPEL)
        for i in range(6):
            for k in range(4):
                F.escudo(c, 80 + i * 165, 70 + k * 130, 64, a.ropa['uno'], a.ropa['dos'], club=a.club)
    _aura(c, 480, 260, 420, 170)
    F.busto(c, 480, 206, 1.5, _dt(d, a, n), boca=2)
    with c.en(480, 486, 0, 1.95):
        c.forma([(-34, -44, 1), (-78, -22), (-68, 14, 1), (-42, 4), (-42, 90, 1), (42, 90, 1), (42, 4), (68, 14, 1), (78, -22), (34, -44, 1),
                 (0, -30)], a.ropa['uno'], 5, lambda: F._diseno_plano(c, a.ropa))
        c.texto("DT", 0, 32, 66, F._color_numero(a.ropa)[0])
    _orla(c, 110)
    for x, y, r in ((90, 120, 74), (872, 96, 88), (806, 250, 40), (160, 290, 44)):          # los flashes
        _aura(c, x, y, r * 2, 210)
        F.estrella(c, x, y, r * .55, PAPEL, 0, x)
    return 480, 280


@_escena
def _silla_caliente(c, a, b, n, d):
    if not _escenario(c, 'banquillo', (0, 150), 1.3, .3, .5):
        _cielo(c)
    _haz(c, 480, -60, 480, 560, 300, 110)
    c.elipse(480, 556, 290, 36, (205, 205, 205))
    c.elipse(480, 560, 190, 18, (60, 60, 60))
    for x in (330, 630):
        c.tubo([(x, 420), (x + (x - 480) * .12, 556)], [9, 7], (90, 90, 90), 5)
    c.tubo([(374, 420), (366, 536)], [8, 7], (60, 60, 60), 5)
    c.tubo([(586, 420), (594, 536)], [8, 7], (60, 60, 60), 5)
    c.forma([(372, 128), (480, 116), (588, 128), (612, 250), (600, 372, 1), (360, 372, 1), (348, 250)], (40, 40, 40), 9)
    c.forma([(392, 150), (480, 140), (568, 150), (584, 250), (576, 340), (384, 340), (376, 250)], (74, 74, 74), 5)
    c.forma([(352, 356), (608, 356), (652, 404), (644, 436), (316, 436), (308, 404)], (52, 52, 52), 9)
    c.plumas([[(330, 404), (480, 412), (630, 404)]], 5, 170)
    for x in (320, 640):                                                                     # los brazos
        c.tubo([(x, 380), (x, 300), (x + (480 - x) * .22, 288)], [13, 13, 12], (30, 30, 30), 6)
    for i, x in enumerate((396, 480, 564)):
        c.pincel([(x, 108), (x + 28, 78), (x - 20, 42), (x + 16, -6)], 15, PAPEL)
    c.mancha([(394, 206), (566, 198), (570, 276), (398, 284)], PAPEL, 5)
    c.texto("SE BUSCA DT", 482, 243, 44, TINTA, 152)
    _orla(c, 150)
    return 480, 290


# ════════════════════════════════════════════════════════════ general
@_escena
def _centro(c, a, b, n, d):
    if not _escenario(c, 'estadio_vacio', (), 1.1, .5, .6):
        _estadio(c, n)
    c.elipse(480, 566, 470, 118, PAPEL)
    c.elipse(480, 566, 448, 104, (176, 176, 176))
    c.linea((0, 506), (960, 506), 11, PAPEL)
    _aura(c, 480, 370, 300, 150)
    c.elipse(500, 528, 150, 20, (50, 50, 50))
    F.balon(c, 480, 384, 146, 14)
    _orla(c, 140)
    return 480, 320


@_escena
def _estadio_lleno(c, a, b, n, d):
    _estadio(c, n, noche=n % 2 == 0)
    for lado, quien in ((-1, a), (1, b)):
        for i in range(5, -1, -1):
            x, e = 480 + lado * (92 + i * 76), .92 - i * .055
            _sombra(c, x, 566 - i * 13, 52)
            F.cuerpo(c, x, 566 - i * 13 - 158 * e, e, quien if i == 0 else F.comparsa(quien, n + i + 20 * lado), ('parado', 'cruzado')[i % 2], espejo=lado > 0)
    F.balon(c, 480, 556, 26, 14)
    _orla(c, 120)
    return 480, 300


@_escena
def _periodico(c, a, b, n, d):
    _cielo(c, (58, 58, 58))
    for i in range(7):                                                                       # la mesa de madera
        y = i * 92
        c.caja(0, y, 960, 90, (70, 70, 70) if i % 2 else (82, 82, 82), 0)
        c.linea((0, y), (960, y), 5, (34, 34, 34))
        az = random.Random(i + n)
        for _ in range(5):
            x = az.uniform(-60, 800)
            c.pincel([(x, y + az.uniform(20, 70)), (x + 110, y + az.uniform(24, 66)), (x + 240, y + az.uniform(20, 70))], 4, (48, 48, 48))
    _aura(c, 480, 260, 520, 60)
    c.elipse(866, 116, 92, 88, (40, 40, 40))
    c.elipse(858, 106, 92, 88, PAPEL, 6)
    c.elipse(858, 106, 62, 58, PAPEL, 6)
    c.elipse(858, 108, 52, 48, (44, 44, 44))
    for g, x, y in ((-13, 230, 350), (11, 740, 390), (-3, 480, 304)):
        with c.en(x, y, g, 1.12):
            c.caja(-180, -230, 384, 530, (30, 30, 30))
            c.caja(-190, -240, 380, 520, PAPEL if g == -3 else (205, 205, 205), 6)
            c.texto("EL BALONAZO", 0, -196, 62, TINTA, 340)
            c.linea((-172, -160), (172, -160), 5)
            if g == -3:
                c.mancha([(-172, -146), (172, -146), (172, 100), (-172, 100)], PAPEL, 5, lambda: (
                    _rayos(c, 0, -30, TINTA, 34, 150, n), F.busto(c, 0, -44, .92, a, boca=2)))
            else:
                c.caja(-172, -146, 344, 150, TRAMA, 5)
            for i in range(9):
                c.linea((-172, 120 + i * 17), (-10 - (i % 3) * 14, 120 + i * 17), 5, (130, 130, 130))
                c.linea((14, 120 + i * 17), (172 - (i % 4) * 16, 120 + i * 17), 5, (130, 130, 130))
    _orla(c, 150)
    return 480, 270


@_escena
def _tunel(c, a, b, n, d):
    if not _escenario(c, 'tunel', (), 1.12, .7, .6):
        _cielo(c)
        c.mancha([(300, 130), (660, 130), (720, 470), (240, 470)], PAPEL, 0)
        c.mancha([(240, 470), (720, 470), (900, 600), (60, 600)], (120, 120, 120), 0)
    _aura(c, 520, 250, 330, 170)
    for x in (300, 520, 740):
        c.mancha([(x - 40, 570), (x + 40, 570), (x + (x - 520) * .4 + 90, 640), (x + (x - 520) * .4 - 90, 640)], (20, 20, 20), 0)
    for i, x in enumerate((276, 768)):
        F.cuerpo(c, x, 402, 1.25, F.comparsa(a, n + i), 'aleja', de_espaldas=True, espejo=i == 1)
    F.cuerpo(c, 520, 384, 1.52, a, 'aleja', de_espaldas=True)
    _orla(c, 120)
    return 520, 260


@_escena
def _microfonos(c, a, b, n, d):
    if not _escenario(c, 'sala_prensa', (0, 40)):
        _cielo(c, (120, 120, 120))
        c.caja(0, 0, 960, 600, TRAMA)
    _aura(c, 500, 260, 420, 170)
    F.busto(c, 500, 226, 1.55, a, boca=1)
    for i, x in enumerate((60, 196, 334, 650, 790, 916)):
        lado, y = 1 if x < 500 else -1, 436 + (i * 53) % 70
        c.tubo([(x, 680), (x + lado * 54, y + 44)], [17, 14], (34, 34, 34), 5)
        with c.en(x + lado * 58, y, lado * 14):
            c.caja(-22, 26, 44, 34, PAPEL if i % 2 else a.ropa['uno'], 5)
            c.elipse(0, -4, 30, 36, (70, 70, 70), 6)
            for k in range(-2, 3):
                c.linea((-24, -4 + k * 11), (24, -4 + k * 11), 2, (150, 150, 150))
    _orla(c, 120)
    return 500, 290


# ════════════════════════════════════════════════════════════ premio
@_escena
def _balon_de_oro(c, a, b, n, d):
    if not _escenario(c, 'gala', (0, 30)):
        _escenario(c, 'bengalas', (0, 150), 1.3) or _cielo(c)
        _rayos(c, 690, 300, PAPEL, 34, 230, n, .9)
    _aura(c, 700, 300, 320, 200)
    _aura(c, 330, 250, 330, 120)
    F.busto(c, 316, 246, 1.6, a, boca=2)
    F.balon_oro(c, 706, 566, 2.8)
    for x, y, r in ((560, 130, 26), (860, 160, 34), (880, 430, 20)):
        F.estrella(c, x, y, r, PAPEL, 5, x)
    _orla(c, 120)
    return 500, 290


@_escena
def _alfombra(c, a, b, n, d):
    if not _escenario(c, 'gala'):
        _cielo(c)
        c.mancha([(400, 200), (600, 200), (860, 600), (160, 600)], (110, 110, 110), 6)
    _haz(c, 220, -40, 480, 590, 190, 60)
    _haz(c, 740, -40, 480, 590, 190, 60)
    _aura(c, 480, 250, 330, 140)
    gala = F.Persona(a.rasgos, dict(F.ROPA_DT), '', a.nombre, a.club, a.clave)
    _sombra(c, 480, 582, 120)
    F.cuerpo(c, 480, 364, 1.48, gala, 'puno', boca=2)
    _orla(c, 120)
    az = random.Random(n)
    for i in range(6):
        x, y, r = (90, 870, 190, 780, 60, 910)[i], az.uniform(110, 330), az.uniform(30, 54)
        _aura(c, x, y, r * 2.2, 220)
        F.estrella(c, x, y, r * .6, PAPEL, 0, i * 20)
    return 480, 250


@_escena
def _sobre(c, a, b, n, d):
    if not _escenario(c, 'gala', (0, 60)):
        _escenario(c, 'bengalas', (0, 140), 1.3) or _cielo(c)
    _aura(c, 480, 270, 460, 190)
    with c.en(480, 336, -4, 1.1):
        c.mancha([(-250, -40), (250, -40), (250, 260), (-250, 260)], (40, 40, 40), 9)
        c.caja(-204, -270, 408, 340, PAPEL, 8)
        c.caja(-186, -252, 372, 300, PAPEL, 3)
        c.texto("Y EL PREMIO ES PARA…", 0, -214, 40, TINTA, 350)
        c.texto((a.nombre or a.club).upper(), 0, -122, 100, TINTA, 350)
        F.estrella(c, 0, -28, 36, NOCHE, 0)
        c.mancha([(-250, 20), (0, 150), (250, 20), (250, 260), (-250, 260)], (72, 72, 72), 9)
        c.mancha([(-250, 260), (-40, 128), (0, 150), (40, 128), (250, 260)], (58, 58, 58), 6)
        c.elipse(0, 150, 40, 40, (200, 200, 200), 7)
        F.estrella(c, 0, 150, 24, NOCHE, 0)
    _confeti(c, n, 26)
    _orla(c, 120)
    return 480, 280


@_escena
def _trono(c, a, b, n, d):
    if not _escenario(c, 'gala', (0, 90)):
        _escenario(c, 'bengalas', (0, 160), 1.3) or _cielo(c)
    _haz(c, 480, -60, 480, 590, 330, 90)
    _aura(c, 480, 260, 380, 120)
    c.mancha([(150, 560), (810, 560), (860, 620), (100, 620)], (190, 190, 190), 7)
    c.mancha([(230, 516), (730, 516), (770, 562), (190, 562)], PAPEL, 7)
    c.forma([(326, 110, 1), (372, 20, 1), (420, 92, 1), (480, -10, 1), (540, 92, 1), (588, 20, 1), (634, 110, 1), (646, 520, 1), (314, 520, 1)], (60, 60, 60), 10)
    c.forma([(360, 146), (480, 116), (600, 146), (606, 470), (354, 470)], a.ropa['uno'], 6)
    for x, y in ((372, 20), (480, -4), (588, 20)):
        c.elipse(x, y + 4, 17, 17, PAPEL, 6)
    for x in (300, 624):
        c.caja(x, 356, 40, 170, (90, 90, 90), 8)
        c.elipse(x + 20, 352, 28, 24, PAPEL, 7)
    F.cuerpo(c, 474, 352, 1.5, a, 'sentado', boca=2)
    _orla(c, 140)
    return 480, 260


@_escena
def _aplausos(c, a, b, n, d):
    if not _escenario(c, 'gala', (0, 40)):
        _escenario(c, 'bengalas', (0, 140), 1.3) or _cielo(c)
    _haz(c, 480, -60, 480, 560, 230, 90)
    _aura(c, 480, 210, 330, 160)
    F.cuerpo(c, 480, 386, 1.28, a, 'alza', boca=2, sostiene=lambda c, q: F.balon_oro(c, *_en_alto(q), .6))
    for i in range(11):
        F.hincha(c, i * 98, 560 + (i % 2) * 18, 1.4, (18, 18, 18), (60, 60, 60), n * 9 + i, True, True)
    _confeti(c, n, 34)
    _orla(c, 110)
    return 480, 260


# ════════════════════════════════════════════════════════════ promesa
@_escena
def _sombra_grande(c, a, b, n, d):
    if not _escenario(c, 'callejon'):
        _cielo(c, (222, 222, 222))
        c.caja(0, 500, 960, 100, PAPEL, 6)
    _aura(c, 620, 300, 460, 150)
    gigante = F.Persona(a.rasgos, {'uno': NOCHE, 'dos': NOCHE, 'diseno': 'liso', 'pantalon': NOCHE, 'medias': NOCHE, 'guantes': False,
                                   'traje': False}, '', '', a.club)
    if c.k > .02:
        with c._capa(c.s.get_rect()) as s:
            F.cuerpo(c, 650, 372, 1.3, gigante, 'alza', filo=0, sostiene=_copa_en_mano)
            sil = pygame.mask.from_surface(s, 60).to_surface(setcolor=(*NOCHE, 215), unsetcolor=(0, 0, 0, 0))
        c.s.blit(sil, (0, 0))
    _sombra(c, 296, 584, 80)
    F.cuerpo(c, 296, 454, .92, a, 'jarra')
    F.balon(c, 400, 566, 30, 10)
    _orla(c, 120)
    return 480, 280


@_escena
def _domina_balon(c, a, b, n, d):
    if not _escenario(c, 'entrenamiento'):
        _estadio(c, n, noche=False)
    _aura(c, 480, 280, 320, 120)
    _sombra(c, 480, 582, 130)
    F.cuerpo(c, 480, 360, 1.52, a, 'domina')
    F.balon(c, 644, 374, 44, 30)
    c.plumas([[(606, 314), (644, 296), (682, 314)], [(600, 290), (644, 266), (690, 290)]], 7)
    _orla(c, 100)
    return 500, 250


@_escena
def _estrella_nace(c, a, b, n, d):
    if not _escenario(c, 'tribuna_noche', (0, 130), 1.3, .5, .3):
        _cielo(c)
    _rayos(c, 520, 290, (120, 120, 120), 30, 200, n, 1.0)
    F.estrella(c, 520, 306, 336, PAPEL, 0, -8)
    F.estrella(c, 520, 306, 298, NOCHE, 0, -8)
    F.estrella(c, 520, 306, 272, PAPEL, 0, -8)
    F.busto(c, 520, 246, 1.5, a, boca=2)
    for x, y, r in ((110, 120, 46), (176, 340, 28), (90, 500, 38), (890, 100, 32), (884, 500, 44)):
        F.estrella(c, x, y, r, PAPEL, 5, x)
    _orla(c, 120)
    return 520, 270


@_escena
def _conos(c, a, b, n, d):
    if not _escenario(c, 'entrenamiento'):
        _estadio(c, n, noche=False)
    _rapidas(c, PAPEL, n, 9, 120, 400)
    for i, x in enumerate((110, 292, 760, 900)):
        e = 1.1 + (i % 2) * .4
        _sombra(c, x, 560 + (i % 2) * 24, 60 * e)
        with c.en(x, 560 + (i % 2) * 24, 0, e):
            c.mancha([(-12, -84), (12, -84), (34, 0), (-34, 0)], PAPEL, 6, lambda: (
                c.caja(-40, -60, 80, 20, TINTA), c.caja(-40, -26, 80, 14, TINTA), c.caja(10, -90, 40, 100, TRAMA)))
            c.caja(-44, -4, 88, 12, (40, 40, 40), 4)
    _sombra(c, 480, 580, 150)
    F.cuerpo(c, 480, 368, 1.52, a, 'corre')
    F.balon(c, 640, 552, 40, 50)
    _orla(c, 100)
    return 510, 250


@_escena
def _afiche(c, a, b, n, d):
    if not _escenario(c, 'callejon'):
        _cielo(c, (90, 90, 90))
        for y in range(0, 600, 50):
            for x in range(-60, 960, 120):
                c.caja(x + (y // 50 % 2) * 60, y, 120, 50, (150, 150, 150), 3)
    _haz(c, 560, -60, 560, 590, 260, 70)
    with c.en(560, 272, 2):
        c.caja(-186, -250, 400, 540, (30, 30, 30))
        c.mancha([(-200, -262), (200, -262), (200, 278), (-200, 278)], PAPEL, 9, lambda: (
            _rayos(c, 0, -20, TINTA, 34, 200, n), F.busto(c, 0, -64, 1.18, a)))
        c.caja(-200, 176, 400, 102, NOCHE)
        c.texto("EL FUTURO", 0, 234, 88, PAPEL, 366)
        for x, y in ((-190, -252), (190, -252)):
            c.mancha([(x - 28, y - 8), (x + 28, y - 12), (x + 26, y + 10), (x - 26, y + 14)], (205, 205, 205), 3)
    F.hincha(c, 196, 520, 2.0, a.ropa['uno'], a.ropa['dos'], n, False, True)
    _orla(c, 130)
    return 500, 290


# ════════════════════════════════════════════════════════════ rueda de prensa
def sala_de_prensa(c, quienes: list, club: str) -> tuple:
    """Uno o dos en la mesa, con el panel del club detrás. `quienes`: [(Persona, boca), …]."""
    ficha = identidad.de(club)
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])
    if not _escenario(c, 'sala_prensa', (0, 40)):
        _cielo(c, (150, 150, 150))
    c.mancha([(120, 16), (840, 16), (840, 500), (120, 500)], PAPEL, 8)                        # el panel de patrocinios
    for i in range(6):
        for k in range(4):
            F.escudo(c, 190 + i * 116, 74 + k * 112, 52, uno, dos, club=club)
    _haz(c, 480, -80, 480, 560, 420, 40)
    solo = len(quienes) == 1
    for i, (p, boca) in enumerate(quienes[:2]):
        F.busto(c, 480 if solo else 306 + i * 348, 244 if solo else 266, 1.5 if solo else 1.22, p, espejo=i == 1, boca=boca)
    c.mancha([(-10, 486), (970, 486), (970, 640), (-10, 640)], NOCHE, 0)
    c.mancha([(-10, 474), (970, 474), (970, 494), (-10, 494)], (214, 214, 214), 5)
    F.escudo(c, 480, 556, 78, uno, dos, club=club)
    for x in (120, 840):                                                                     # las botellas de agua
        c.forma([(x - 15, 480, 1), (x - 15, 424), (x - 6, 404), (x - 6, 390, 1), (x + 6, 390, 1), (x + 6, 404), (x + 15, 424), (x + 15, 480, 1)], (232, 232, 232), 5)
        c.caja(x - 15, 436, 30, 20, uno, 3)
    for x, alto in ((322, 62), (400, 96), (560, 96), (638, 62)):
        c.tubo([(x, 486), (x + (480 - x) * .12, 486 - alto)], [7, 6], NOCHE, 3)
        c.elipse(x + (480 - x) * .14, 478 - alto, 19, 25, (64, 64, 64), 6)
    _orla(c, 110)
    return 480, 280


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
            if len(jugs) > 1 and jugs[1].get('capitan'):
                b.ropa = F.Y.con_brazalete(b.ropa)
    return a, b


def dibujar(nombre: str, d: Optional[dict], w: int, h: int, n: int = 0) -> pygame.Surface:
    """La escena `nombre` encuadrada en w × h."""
    d = d or {}
    global _VARIA
    a, b = _protagonistas(d)
    _VARIA = n * 7919 % 36
    try:
        with fondos.estadio(d.get('estadio')), F.trofeo_de(d.get('copa')), F.juveniles(d.get('juvenil')):
            return encuadrar(lambda c: ESCENAS[nombre](c, a, b, n, d), w, h)
    finally:
        _VARIA = 0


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
    if nombre == 'estadio_vivo' and isinstance(noticia.get('estadio'), dict):
        from alpha_football.ui import estadio_vivo
        e = noticia['estadio']
        return estadio_vivo.lamina(e['club'], e['nivel'], e['partes'], (w, h))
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


def en_pantalla(screen, rect, clave: tuple, pintar: Callable, borde: int = M.BORDE, estadio: str = '', copa: str = '') -> None:
    """Una escena dentro de `rect`, dibujada una sola vez por `clave`. `estadio`: la talla del de ese club (fondos.py); `copa`: la que se ve (copas.py)."""
    r = pygame.Rect(rect)

    def crear():
        with fondos.estadio(estadio), F.trofeo_de(copa):
            return encuadrar(pintar, *r.size)
    screen.blit(M.capa(('escena', r.size, estadio, copa) + clave, crear), r.topleft)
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
    if not _escenario(c, 'oficina'):
        _escenario(c, 'bengalas', (255, 90), 1.2) or _cielo(c, PAPEL)
    _aura(c, 480, 260, 430, 170)
    F.cuerpo(c, 680, 368, 1.38, presi, 'da_la_mano', espejo=True, boca=2)
    F.cuerpo(c, 236, 368, 1.38, dt, 'da_la_mano', boca=2)
    _orla(c, 110)
    for x, y, r in ((90, 90, 50), (880, 110, 58)):
        _aura(c, x, y, r * 2.4, 220)
        F.estrella(c, x, y, r * .6, PAPEL, 0, x)
    return 480, 260


def regano(c, dt, presi, n) -> tuple:
    if not _escenario(c, 'oficina', (0, 110)):
        _escenario(c, 'tribuna_noche', (0, 190), 1.3) or _cielo(c)
    _rayos(c, 700, 200, (150, 150, 150), 34, 210, n, .9)
    _aura(c, 720, 250, 360, 110)
    F.cuerpo(c, 740, 420, 2.0, presi, 'senala', espejo=True, b2=78, c2=2, boca=1)
    F.cuerpo(c, 214, 452, 1.36, dt, 'abatido')
    c.mancha([(270, 30), (478, 18), (466, 134), (420, 140), (442, 182), (372, 146), (262, 148)], PAPEL, 8)
    c.texto("¡USTED!", 370, 84, 74, TINTA, 172)
    _orla(c, 150)
    return 480, 260


def _caja_de_cosas(c, q) -> None:
    """La caja del despedido, agarrada por los lados."""
    with c.en((q['m1'][0] + q['m2'][0]) / 2, q['m1'][1]):
        F.copa(c, -14, -12, .3)
        F.balon(c, 20, -24, 15, 10)
        c.caja(-44, -16, 88, 50, (232, 232, 232), 5)
        c.linea((-44, 0), (44, 0), 3)
        c.caja(16, 4, 26, 26, TRAMA)


def se_va_con_caja(c, dt, presi, n) -> tuple:
    if not _escenario(c, 'tunel', (0, 40), 1.15, .75, .7):
        _escenario(c, 'tribuna_noche', (0, 130), 1.2) or _cielo(c)
    _aura(c, 500, 230, 340, 170)                                                              # la luz de la cancha queda atrás
    c.mancha([(440, 560), (560, 560), (690, 640), (310, 640)], (16, 16, 16), 0)
    F.cuerpo(c, 490, 372, 1.6, dt, 'muestra', ca=14, sostiene=_caja_de_cosas)
    for i, (x, y, g) in enumerate(((150, 548, -12), (800, 566, 9), (260, 590, 20))):          # papeles por el piso
        with c.en(x, y, g):
            c.mancha([(-46, -14), (38, -18), (50, 12), (-36, 18)], (214, 214, 214), 4)
            c.linea((-26, -4), (24, -8), 3, (120, 120, 120))
            c.linea((-24, 5), (30, 1), 3, (120, 120, 120))
    _orla(c, 170)
    return 490, 260


def despedida(c, dt, presi, n) -> tuple:
    if not _escenario(c, 'bengalas', (), 1.15, .5, .8):
        _estadio(c, n)
    _haz(c, 200, -40, 480, 590, 240, 60)
    _aura(c, 480, 250, 360, 160)
    _sombra(c, 480, 586, 140)
    F.cuerpo(c, 480, 364, 1.58, dt, 'puno', de_espaldas=True)
    _confeti(c, n, 34)
    _orla(c, 130)
    return 480, 250


def telefono_mudo(c, dt, presi, n) -> tuple:
    if not _escenario(c, 'oficina', (0, 120)):
        _escenario(c, 'tribuna_noche', (0, 180), 1.4) or _cielo(c, (90, 90, 90))
    _haz(c, 690, -60, 690, 520, 260, 110)
    _aura(c, 300, 250, 330, 90)
    F.busto(c, 296, 232, 1.55, dt)
    c.mancha([(0, 494), (960, 494), (960, 640), (0, 640)], (58, 58, 58), 0)
    c.mancha([(0, 486), (960, 486), (960, 510), (0, 510)], (190, 190, 190), 5)
    c.elipse(700, 512, 210, 17, (20, 20, 20))
    with c.en(700, 448, 0, 1.7):
        c.mancha([(-90, 40), (90, 40), (62, -22), (-62, -22)], (40, 40, 40), 7)
        c.mancha([(-82, 34), (-62, -16), (-40, -16), (-56, 34)], (110, 110, 110), 0)
        c.elipse(0, 8, 30, 24, PAPEL, 5)
        c.elipse(0, 8, 12, 10, (40, 40, 40), 0)
        c.tubo([(-84, -34), (-60, -48), (60, -48), (84, -34)], [18, 11, 11, 18], (40, 40, 40), 7)
        c.plumas([[(-60, -52), (0, -56), (60, -52)]], 4, 170)
    for i in range(3):
        c.elipse(630 + i * 70, 280, 20, 20, PAPEL, 6)
    _orla(c, 150)
    return 500, 290


from alpha_football.ui import laminas_extra, laminas_tipos  # noqa: E402,F401  (las demás escenas se apuntan solas en ESCENAS)
