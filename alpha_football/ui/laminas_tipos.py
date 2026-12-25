# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LÁMINAS DE LOS TIPOS DE NOTICIA QUE CUENTAN LA TEMPORADA
Rachas, crisis, líderes, previas, murallas, goleadores, regresos, sanciones, revelaciones y veteranos; y más láminas para
descenso, lesión, vestuario y economía. Mismas reglas que laminas.py. `d['dato']` es el número de la noticia (racha, goles, edad).
"""
from __future__ import annotations

import math
import random

from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui.laminas import (NOCHE, PAPEL, TINTA, TRAMA, _aura, _cielo, _confeti, _confeti_cerca, _dt, _escena, _escenario,
                                       _estadio, _estallido, _estela, _haz, _hinchas, _lejos, _lluvia, _orla, _rapidas, _rayos, _sombra)
from alpha_football.ui.laminas_extra import CABEZAZO, CAIDO, GRITA, VOLEA, _colores, _escritorio, _flashes, _globo, _hoja, _jefe, _oficina, _vestidor

ROJO = (176, 0, 32)
TARJETA, PROTESTA = F._en('tarjeta'), F._en('protesta')


def _dato(d, defecto=5) -> int:
    try:
        return max(1, int(d.get('dato') or defecto))
    except (TypeError, ValueError):
        return defecto


def _portero(a) -> F.Persona:
    if a.ropa['guantes']:
        return a
    return F.Persona(a.rasgos, F.ropa_de(L.identidad.de(a.club), True), 1, a.nombre, a.club, a.clave)


def _arbitro(n) -> F.Persona:
    p = F.persona({'id': f"arbitro{n % 7}", 'nombre': 'Árbitro'}, 'Árbitros')
    ropa = dict(p.ropa, uno=(30, 30, 30), dos=PAPEL, diseno='liso', pantalon=(30, 30, 30), medias=(30, 30, 30), guantes=False)
    return F.Persona(p.rasgos, ropa, '', '', 'Árbitros', p.clave)


def _llama(c, x, y, alto, color, n=1) -> None:
    az = random.Random(n)
    a, k = alto * .2, az.choice((-1, 1))
    c.forma([(x - a, y), (x - a * 1.3, y - alto * .28), (x - a * .7, y - alto * .5), (x - k * a * .5, y - alto * .74), (x + k * a * .5, y - alto, 1),
             (x + a * .55, y - alto * .66), (x + a * .95, y - alto * .46), (x + a * 1.3, y - alto * .22), (x + a, y)], color, 8)


def _fichas(c, letra, cuantas, color, y=330) -> None:
    """La racha en fichas: una por partido."""
    m = min(cuantas, 7)
    paso = min(150, 860 / m)
    for i in range(m):
        x = 480 + (i - (m - 1) / 2) * paso
        with c.en(x, y + (i % 2) * 14 - 7, (i * 37) % 11 - 5):
            c.caja(-paso * .4 + 8, -74 + 8, paso * .8, 148, (12, 12, 12))
            c.mancha([(-paso * .4, -74), (paso * .4, -74), (paso * .4, 74), (-paso * .4, 74)], color, 8)
            c.texto(letra, 0, 4, 120, PAPEL if color != PAPEL else TINTA, paso * .6)


def _nube(c, x, y, e=1.0, color=(70, 70, 70)) -> None:
    for dx, dy, r in ((-150, 10, 74), (-70, -34, 92), (40, -46, 104), (140, -4, 82), (20, 24, 96)):
        c.elipse(x + dx * e, y + dy * e, r * e, r * .8 * e, TINTA)
    for dx, dy, r in ((-150, 10, 66), (-70, -34, 84), (40, -46, 96), (140, -4, 74), (20, 24, 88)):
        c.elipse(x + dx * e, y + dy * e, r * e, r * .8 * e, color)


def _relampago(c, x, y, e=1.0, color=PAPEL) -> None:
    c.mancha([(x, y), (x - 46 * e, y + 110 * e), (x - 6 * e, y + 104 * e), (x - 40 * e, y + 220 * e), (x + 50 * e, y + 78 * e), (x + 8 * e, y + 84 * e), (x + 44 * e, y)], color, 7)


# ════════════════════════════════════════════════════════════ racha
@_escena
def _en_llamas(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 120), 1.3) or _cielo(c)
    for i in range(9):
        _llama(c, 60 + i * 105, 640, 400 + (i * 97) % 170, (84, 84, 84), n + i)
    _aura(c, 480, 300, 400, 170)
    F.cuerpo(c, 480, 372, 1.5, a, 'puno', boca=1)
    for i in range(11):
        _llama(c, 20 + i * 100, 660, 230 + (i * 53) % 90, PAPEL if i % 2 else ROJO, n + i + 20)
    _orla(c, 110)
    return 480, 270


@_escena
def _racha_ganadora(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (0, 90), 1.2) or _estadio(c, n)
    F.escudo(c, 480, 140, 190, uno, dos, club=a.club)
    _fichas(c, "G", _dato(d), uno, 350)
    _hinchas(c, 590, uno, dos, n, 1.25, True)
    _confeti(c, n, 40, (uno, dos, PAPEL))
    _orla(c, 110)
    return 480, 290


@_escena
def _estampida(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 50), 1.2, .5, .9) or _estadio(c, n)
    _rapidas(c, PAPEL, n, 14, 60, 420)
    for i, (x, y, e) in enumerate(((120, 330, 1.0), (840, 330, 1.0), (300, 350, 1.18), (680, 350, 1.18))):
        _sombra(c, x, y + 146 * e, 80)
        F.cuerpo(c, x, y, e, F.comparsa(a, n + i), 'corre', boca=1)
    _sombra(c, 490, 588, 130)
    F.cuerpo(c, 490, 372, 1.5, a, 'corre', boca=1)
    _orla(c, 110)
    return 490, 270


@_escena
def _barrio_en_fiesta(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'callejon', (0, 20)) or _escenario(c, 'calle') or _cielo(c)
    _haz(c, 620, 60, 480, 560, 260, 70)
    F.bandera(c, 110, 300, 300, uno, dos, -8)
    for i, x in enumerate((130, 300, 660, 830)):
        F.cuerpo(c, x, 404, 1.12, F.comparsa(a, n + i), ('festejo', 'salto', 'puno', 'alza')[i], espejo=i > 1, boca=1)
    F.cuerpo(c, 480, 376, 1.42, a, 'festejo', boca=1)
    _confeti(c, n, 44, (uno, dos, PAPEL))
    _orla(c, 130)
    return 480, 290


# ════════════════════════════════════════════════════════════ crisis
@_escena
def _racha_negra(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'estadio_vacio', (0, 110), 1.1) or _cielo(c)
    with c.en(480, 150, 12):
        F.escudo(c, 0, 0, 190, uno, dos, club=a.club)
    _fichas(c, "P", _dato(d, 4), (44, 44, 44), 386)
    _lluvia(c, n, (190, 190, 190), 60)
    _orla(c, 160)
    return 480, 300


@_escena
def _tormenta(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'estadio_vacio', (0, 100), 1.1, .5, .9) or _cielo(c)
    F.escudo(c, 480, 420, 280, uno, dos, club=a.club)
    _lluvia(c, n, PAPEL, 70)
    _nube(c, 480, 130, 1.7, (58, 58, 58))
    _nube(c, 250, 100, 1.1, (96, 96, 96))
    _relampago(c, 720, 170, 1.4)
    _relampago(c, 250, 180, 1.1, (200, 200, 200))
    _orla(c, 150)
    return 480, 320


@_escena
def _dt_bajo_la_lluvia(c, a, b, n, d):
    _escenario(c, 'banquillo', (0, 90), 1.1) or _estadio(c, n)
    _aura(c, 480, 270, 340, 110)
    _sombra(c, 480, 586, 130)
    F.cuerpo(c, 480, 368, 1.52, _dt(d, a, n), 'abatido')
    _lluvia(c, n, PAPEL, 100)
    _orla(c, 160)
    return 480, 260


@_escena
def _panuelos(c, a, b, n, d):
    """La tribuna saca los pañuelos blancos."""
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 90), 1.8, .5, .45) or _cielo(c)
    for fila, (y, e) in enumerate(((330, .95), (460, 1.25), (600, 1.6))):
        with _lejos(c, (170, 215, 255)[fila]):
            _hinchas(c, y, uno, dos, n + fila, e, fila == 2)
            for i in range(8 - fila * 2):
                x = 60 + i * (125 + fila * 60)
                with c.en(x, y - (118 + i % 3 * 12) * e, (i * 41) % 50 - 25, e):
                    c.forma([(-34, -20, 1), (0, -28), (36, -16, 1), (28, 10), (38, 30, 1), (0, 20), (-32, 30, 1), (-26, 4)], PAPEL, 5)
    _orla(c, 130)
    return 480, 320


@_escena
def _afuera_del_club(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'callejon', (0, 50)) or _cielo(c, (40, 40, 40))
    for i, x in enumerate((120, 330, 620, 840)):
        F.hincha(c, x, 440 + i % 2 * 20, 1.55, uno, dos, n * 3 + i, True, True)
    with c.en(480, 210, -4):
        c.mancha([(-330, -78), (330, -78), (320, 78), (-334, 72)], PAPEL, 9)
        c.texto(("¡ASÍ NO!", "¡REACCIONEN!", "¡DESPIERTEN!")[n % 3], 0, 0, 110, ROJO, 590)
    _orla(c, 150)
    return 480, 290


# ════════════════════════════════════════════════════════════ líder
@_escena
def _cima(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'estadio_vacio', (0, 30), 1.3, .5, 0) or _cielo(c, (130, 130, 130))
    _aura(c, 480, 200, 400, 190)
    c.mancha([(-20, 640), (150, 420), (230, 470), (400, 260), (480, 236), (560, 262), (700, 440), (790, 390), (980, 640)], (52, 52, 52), 9)
    c.mancha([(400, 260), (480, 236), (560, 262), (590, 306), (530, 296), (500, 340), (460, 300), (404, 330), (366, 304)], PAPEL, 6)
    c.pincel([(420, 380), (380, 480), (300, 600)], 14, (100, 100, 100))
    c.pincel([(580, 380), (640, 480), (690, 600)], 14, (30, 30, 30))
    F.bandera(c, 484, 262, 190, uno, dos, 4, 1.1)
    F.escudo(c, 480, 480, 190, uno, dos, club=a.club)
    _orla(c, 110)
    return 500, 260


@_escena
def _corona(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'gala', (0, 50)) or _cielo(c)
    _haz(c, 480, -60, 480, 580, 320, 100)
    _aura(c, 480, 320, 400, 190)
    F.escudo(c, 480, 370, 330, uno, dos, club=a.club)
    with c.en(480, 176, -5, 1.25):
        c.mancha([(-110, 50), (-130, -56), (-66, -8), (0, -92), (66, -8), (130, -56), (110, 50)], (226, 226, 226), 9)
        c.caja(-112, 34, 224, 34, PAPEL, 8)
        for x, y in ((-130, -62), (0, -100), (130, -62)):
            c.elipse(x, y, 15, 15, ROJO, 6)
    _confeti(c, n, 44, (uno, dos, PAPEL))
    _orla(c, 110)
    return 480, 300


@_escena
def _la_tabla(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 110), 1.3) or _cielo(c)
    _aura(c, 480, 180, 460, 120)
    for i in range(1, 5):
        y = 270 + (i - 1) * 84
        c.mancha([(190, y), (790, y), (776, y + 68), (176, y + 68)], (70 - i * 9,) * 3, 6)
        c.texto(str(i + 1), 236, y + 36, 56, (170, 170, 170))
        c.caja(300, y + 26, 330 - i * 34, 18, (130, 130, 130))
        c.caja(700, y + 26, 46, 18, (130, 130, 130))
    c.mancha([(120, 80), (866, 80), (842, 238), (96, 238)], uno, 10)
    c.texto("1", 190, 164, 170, PAPEL if sum(uno) < 420 else TINTA)
    F.escudo(c, 330, 160, 130, uno, dos, club=a.club)
    c.mancha([(410, 118), (826, 118), (812, 202), (398, 202)], PAPEL, 6)
    c.texto(str(a.club).upper(), 612, 162, 64, TINTA, 380)
    _orla(c, 120)
    return 480, 260


@_escena
def _desde_arriba(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (0, 40), 1.1) or _estadio(c, n)
    _aura(c, 480, 200, 400, 170)
    for x, y, t in ((190, 430, "2"), (770, 480, "3")):
        c.mancha([(x - 130, y), (x + 130, y), (x + 130, 640), (x - 130, 640)], (92, 92, 92), 8)
        c.texto(t, x, y + 70, 100, (190, 190, 190))
    c.mancha([(330, 356), (630, 356), (630, 640), (330, 640)], uno, 9)
    c.texto("1", 480, 480, 190, PAPEL if sum(uno) < 420 else TINTA)
    F.cuerpo(c, 480, 200, 1.0, a, 'jarra', boca=2)
    _confeti(c, n, 40, (uno, dos, PAPEL))
    _orla(c, 110)
    return 480, 280


# ════════════════════════════════════════════════════════════ partido de la jornada
@_escena
def _cartel_grande(c, a, b, n, d):
    uno, dos = _colores(a)
    tres, _ = _colores(b)
    c.caja(0, 0, 960, 600, uno)
    c.mancha([(560, -10), (980, -10), (980, 620), (400, 620)], tres, 0)
    c.mancha([(0, 420), (960, 420), (960, 620), (0, 620)], TRAMA, 0)
    F.busto(c, 236, 236, 1.42, a, boca=0)
    F.busto(c, 734, 236, 1.42, b, True, boca=0)
    c.mancha([(546, -10), (586, -10), (426, 620), (386, 620)], PAPEL, 8)
    _estallido(c, 482, 320, 130, PAPEL, 14, n, 8)
    c.texto("VS", 482, 324, 130, TINTA, 160)
    F.escudo(c, 86, 516, 120, *_colores(a), club=a.club)
    F.escudo(c, 874, 516, 120, *_colores(b), club=b.club)
    return 480, 300


@_escena
def _choque_de_escudos(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 100), 1.2) or _cielo(c)
    _rayos(c, 480, 300, (190, 190, 190), 34, 250, n, .8)
    _estallido(c, 480, 300, 210, PAPEL, 18, n, 9)
    with c.en(270, 300, -14):
        F.escudo(c, 0, 0, 310, *_colores(a), club=a.club)
    with c.en(690, 300, 14):
        F.escudo(c, 0, 0, 310, *_colores(b), club=b.club)
    _relampago(c, 484, 170, 1.2, ROJO)
    _orla(c, 120)
    return 480, 300


@_escena
def _salen_del_tunel(c, a, b, n, d):
    _escenario(c, 'tunel', (), 1.05, .7, .6) or _estadio(c, n)
    _aura(c, 490, 240, 380, 160)
    with _lejos(c, 200):
        for lado, p in ((-1, a), (1, b)):
            F.cuerpo(c, 490 + lado * 76, 330, .84, F.comparsa(p, n + 2), 'aleja', de_espaldas=True)
    for lado, p in ((-1, a), (1, b)):
        F.cuerpo(c, 490 + lado * 200, 392, 1.5, p, 'aleja', de_espaldas=True, espejo=lado > 0)
    _orla(c, 150)
    return 490, 280


@_escena
def _balon_en_el_centro(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (), 1.0, .5, 1) or _estadio(c, n)
    _haz(c, 60, -40, 480, 560, 200, 60)
    _haz(c, 900, -40, 480, 560, 200, 60)
    c.elipse(480, 530, 330, 58, PAPEL)
    c.elipse(480, 530, 316, 50, (110, 110, 110))
    F.escudo(c, 190, 260, 230, *_colores(a), club=a.club)
    F.escudo(c, 770, 260, 230, *_colores(b), club=b.club)
    _sombra(c, 480, 536, 110)
    _aura(c, 480, 420, 240, 170)
    F.balon(c, 480, 430, 104, 18)
    _orla(c, 130)
    return 480, 340


@_escena
def _afiche_pegado(c, a, b, n, d):
    _escenario(c, 'callejon') or _cielo(c, (70, 70, 70))
    with c.en(400, 290, -4):
        c.caja(-222, -246, 460, 510, (16, 16, 16))
        c.mancha([(-230, -256), (230, -256), (230, 254), (-230, 254)], PAPEL, 8)
        c.caja(-230, -256, 460, 84, TINTA)
        c.texto("ESTA FECHA", 0, -212, 66, PAPEL, 410)
        F.escudo(c, -112, -50, 180, *_colores(a), club=a.club)
        F.escudo(c, 112, -50, 180, *_colores(b), club=b.club)
        c.texto("VS", 0, -44, 60, ROJO)
        c.texto(str(a.club).upper(), 0, 96, 54, TINTA, 410)
        c.linea((-170, 134), (170, 134), 5, ROJO)
        c.texto(str(b.club).upper(), 0, 176, 54, TINTA, 410)
        c.mancha([(230, 170), (230, 254), (150, 254)], (170, 170, 170), 6)
    F.cuerpo(c, 790, 404, 1.36, a, 'aleja', de_espaldas=True)
    _orla(c, 130)
    return 480, 290


# ════════════════════════════════════════════════════════════ muralla
@_escena
def _muro(c, a, b, n, d):
    _escenario(c, 'arco_frente', (0, 40)) or _estadio(c, n)
    for f in range(7):
        for i in range(8):
            x = i * 138 - 40 - f % 2 * 69
            c.caja(x, 100 + f * 76, 132, 70, ((92, 78, 106, 86)[(i * 3 + f) % 4],) * 3, 5)
    _aura(c, 480, 300, 400, 140)
    _sombra(c, 480, 590, 150)
    F.cuerpo(c, 480, 372, 1.56, _portero(a), GRITA, boca=1)
    _orla(c, 140)
    return 480, 280


@_escena
def _candado(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'arco_frente', (0, 70)) or _estadio(c, n)
    for s in (-1, 1):                                                                         # las cadenas
        for i in range(9):
            with c.en(480 + s * (80 + i * 58), 300 - i * 34, -s * 30):
                c.elipse(0, 0, 40, 20, (196, 196, 196), 7)
                c.elipse(0, 0, 22, 8, (50, 50, 50), 4)
    _aura(c, 480, 330, 330, 160)
    c.tubo([(390, 320), (390, 210), (430, 150), (530, 150), (570, 210), (570, 320)], [21] * 6, (206, 206, 206), 8)
    c.mancha([(330, 300), (630, 300), (640, 540), (320, 540)], (74, 74, 74), 11)
    c.mancha([(346, 316), (430, 316), (400, 524), (338, 524)], (112, 112, 112), 0)
    F.escudo(c, 480, 420, 170, uno, dos, club=a.club)
    _orla(c, 130)
    return 480, 320


@_escena
def _guantes(c, a, b, n, d):
    _escenario(c, 'arco_frente', (0, 60)) or _estadio(c, n)
    p = _portero(a)
    _aura(c, 480, 300, 420, 160)
    F.busto(c, 480, 220, 1.35, p, boca=0)
    for s in (-1, 1):
        with c.en(480 + s * 178, 440, s * 14, 1.9, s < 0):
            c.tubo([(26, 130), (0, 44)], [30, 27], p.ropa['uno'], 6)
            for i, (x, y) in enumerate(((-34, -52), (-10, -70), (15, -66), (37, -48))):
                c.tubo([(x * .55, 0), (x, y)], [12, 10], PAPEL, 5)
            c.tubo([(-24, 16), (-58, -10)], [12, 10], PAPEL, 5)
            c.forma([(-32, -14), (32, -14), (36, 24), (22, 48), (-22, 48), (-36, 24)], PAPEL, 5)
            c.caja(-26, 36, 52, 18, (60, 60, 60), 4)
    _orla(c, 120)
    return 480, 310


@_escena
def _la_saca_del_angulo(c, a, b, n, d):
    _escenario(c, 'arco_frente', (0, 20), 1.15, .9, .3) or _estadio(c, n)
    _estela(c, [(120, 590), (330, 430), (560, 260), (720, 150)], 34)
    _estallido(c, 742, 140, 110, PAPEL, 13, n, 6)
    F.balon(c, 742, 140, 50, 10)
    c.elipse(400, 572, 210, 16, (50, 50, 50))
    F.cuerpo(c, 400, 330, 1.46, _portero(a), 'vuelo', boca=1)
    _orla(c, 130)
    return 520, 270


# ════════════════════════════════════════════════════════════ goleador
@_escena
def _bota_de_oro(c, a, b, n, d):
    _escenario(c, 'sala_trofeos', (0, 80), 1.1) or _escenario(c, 'gala', (0, 90)) or _cielo(c)
    _haz(c, 640, -60, 640, 560, 240, 110)
    _aura(c, 640, 330, 330, 200)
    F.busto(c, 250, 250, 1.4, a, boca=2)
    c.mancha([(500, 500), (790, 500), (810, 640), (480, 640)], (54, 54, 54), 8)
    c.mancha([(484, 482), (806, 482), (806, 506), (484, 506)], PAPEL, 6)
    with c.en(640, 380, -14, 1.55):                                                          # el botín
        c.forma([(-86, -76, 1), (-20, -76, 1), (-2, -30), (54, -10), (92, 14), (88, 42, 1), (-84, 42, 1), (-94, -10)], (236, 236, 236), 7)
        c.mancha([(-90, 38), (92, 38), (86, 54), (-84, 54)], (120, 120, 120), 5)
        for x in (-66, -30, 30, 64):
            c.mancha([(x - 9, 54), (x + 9, 54), (x + 5, 72), (x - 5, 72)], (60, 60, 60), 4)
        for i in range(4):
            c.linea((-12 + i * 15, -46 + i * 12), (6 + i * 15, -58 + i * 14), 5)
        c.plumas([[(-60, 20), (-10, 6), (50, 24)]], 7)
    _orla(c, 120)
    return 480, 300


@_escena
def _lleva_la_cuenta(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 90), 1.3) or _cielo(c)
    _aura(c, 700, 260, 360, 140)
    c.texto(str(_dato(d, 10)), 700, 260, 360, PAPEL, 440)
    c.texto("GOLES", 700, 470, 110, ROJO, 380)
    F.cuerpo(c, 260, 372, 1.5, a, 'senala', boca=2)
    _orla(c, 110)
    return 480, 290


@_escena
def _diana(c, a, b, n, d):
    _escenario(c, 'arco_frente', (0, 60)) or _estadio(c, n)
    for r, col in ((230, PAPEL), (180, ROJO), (130, PAPEL), (80, ROJO), (34, PAPEL)):
        c.elipse(620, 260, r, r, col, 6)
    _estela(c, [(330, 520), (440, 430), (540, 340), (612, 270)], 30)
    F.balon(c, 620, 260, 52, 30)
    _sombra(c, 210, 582, 140)
    F.cuerpo(c, 210, 366, 1.46, a, 'remate', boca=1)
    _orla(c, 120)
    return 480, 290


@_escena
def _cargado_de_balones(c, a, b, n, d):
    _escenario(c, 'entrenamiento', (0, 20)) or _estadio(c, n, noche=False)
    _aura(c, 480, 260, 380, 150)
    for f, (cuantos, y) in enumerate(((3, 380), (5, 452), (7, 530))):
        for i in range(cuantos):
            F.balon(c, 480 + (i - (cuantos - 1) / 2) * 116, y, 56, i * 31 + f * 17)
        if f == 0:
            F.cuerpo(c, 480, 292, 1.24, a, 'festejo', boca=1)
            for i in range(3):
                F.balon(c, 480 + (i - 1) * 116, y, 56, i * 31)
    _orla(c, 100)
    return 480, 300


# ════════════════════════════════════════════════════════════ regreso
@_escena
def _vuelve(c, a, b, n, d):
    _escenario(c, 'tunel', (0, 30), 1.05, .7, .6) or _estadio(c, n)
    _aura(c, 500, 230, 420, 230)
    _rayos(c, 500, 240, PAPEL, 22, 260, n, .7)
    _sombra(c, 500, 590, 150)
    F.cuerpo(c, 500, 370, 1.56, a, 'camina', boca=2)
    _orla(c, 140)
    return 500, 270


@_escena
def _dias_tachados(c, a, b, n, d):
    _escenario(c, 'vestuario', (0, 90), 1.2) or _cielo(c, (60, 60, 60))
    with c.en(630, 290, 3):
        c.caja(-242, -224, 500, 480, (16, 16, 16))
        c.mancha([(-250, -232), (250, -232), (250, 246), (-250, 246)], PAPEL, 8)
        c.caja(-250, -232, 500, 76, ROJO, 8)
        for x in (-150, 0, 150):
            c.tubo([(x, -250), (x, -210)], [9, 9], (120, 120, 120), 4)
        for i in range(20):
            x, y = -190 + i % 5 * 95, -110 + i // 5 * 92
            c.caja(x - 38, y - 34, 76, 72, (232, 232, 232), 4)
            if i < 17:
                c.plumas([[(x - 26, y - 22), (x, y + 2), (x + 26, y + 26)], [(x + 26, y - 24), (x, y), (x - 26, y + 26)]], 8)
            elif i == 17:
                F.estrella(c, x, y + 2, 34, ROJO, 5)
    _aura(c, 240, 260, 330, 120)
    F.busto(c, 236, 250, 1.4, a, boca=2)
    _orla(c, 120)
    return 480, 290


@_escena
def _se_quita_el_yeso(c, a, b, n, d):
    _escenario(c, 'entrenamiento', (0, 10), 1.1) or _estadio(c, n, noche=False)
    _aura(c, 480, 260, 360, 160)
    for s in (-1, 1):                                                                         # las muletas, rotas y por el aire
        with c.en(480 + s * 300, 230, s * 42):
            c.tubo([(0, -130), (0, 90)], [11, 9], PAPEL, 7)
            c.tubo([(-34, -132), (34, -132)], [14, 14], (60, 60, 60), 6)
            c.mancha([(-12, 86), (4, 112), (12, 84)], PAPEL, 5)
    _sombra(c, 480, 584, 120)
    F.cuerpo(c, 480, 350, 1.44, a, 'salto', boca=1)
    _orla(c, 90)
    return 480, 280


@_escena
def _lo_esperaban(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (), 1.1) or _estadio(c, n)
    with c.en(480, 120, -2):
        c.mancha([(-330, -62), (330, -62), (324, 62), (-336, 58)], PAPEL, 9)
        c.texto("¡VOLVISTE!", 0, 2, 108, TINTA, 600)
    _aura(c, 480, 330, 300, 150)
    F.cuerpo(c, 480, 400, 1.2, a, 'jarra', boca=2)
    _hinchas(c, 590, uno, dos, n, 1.35, True)
    _confeti(c, n, 40, (uno, dos, PAPEL))
    _orla(c, 110)
    return 480, 300


# ════════════════════════════════════════════════════════════ sanción
def _muestra_la_roja(c, q) -> None:
    x, y = max(q['m1'], q['m2'], key=lambda m: -m[1])                                         # la mano de arriba
    c.mancha([(x - 24, y - 84), (x + 32, y - 78), (x + 26, y + 6), (x - 30, y)], (208, 0, 36), 7)


@_escena
def _tarjeta_roja(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 60), 1.2, .5, .9) or _estadio(c, n)
    _sombra(c, 710, 584, 120)
    F.cuerpo(c, 710, 372, 1.4, a, 'lamento', espejo=True)
    _aura(c, 300, 200, 330, 130)
    _sombra(c, 290, 588, 130)
    ref = _arbitro(n)
    F.cuerpo(c, 290, 424, 1.16, ref, TARJETA, boca=1,
             sostiene=_muestra_la_roja)
    _orla(c, 120)
    return 480, 270


@_escena
def _tarjeta_gigante(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 130), 1.3) or _cielo(c)
    _rayos(c, 330, 300, (150, 150, 150), 28, 300, n, .8)
    with c.en(330, 300, -9):
        c.mancha([(-156, -230), (172, -230), (172, 246), (-156, 246)], (14, 14, 14), 0)
        c.mancha([(-170, -244), (158, -244), (158, 232), (-170, 232)], (198, 0, 34), 10)
        c.mancha([(-170, -244), (-30, -244), (-130, 232), (-170, 232)], (222, 40, 66), 0)
    F.busto(c, 620, 250, 1.5, a, boca=0)
    _orla(c, 120)
    return 500, 290


@_escena
def _a_la_ducha(c, a, b, n, d):
    _escenario(c, 'vestuario', (0, 70), 1.2, .5, .5) or _cielo(c, (70, 70, 70))
    c.tubo([(480, -20), (480, 60)], [15, 15], (190, 190, 190), 6)
    c.mancha([(430, 60), (530, 60), (566, 104), (394, 104)], (190, 190, 190), 7)
    _aura(c, 480, 300, 330, 120)
    _sombra(c, 480, 586, 150)
    F.cuerpo(c, 480, 376, 1.45, a, 'abatido')
    az = random.Random(n)
    for i in range(46):
        x, y = 400 + az.uniform(0, 160), az.uniform(110, 560)
        c.linea((x + (x - 480) * y / 700, y), (x + (x - 480) * y / 640, y + az.uniform(24, 60)), 4, PAPEL)
    _orla(c, 140)
    return 480, 290


@_escena
def _tras_las_rejas(c, a, b, n, d):
    _escenario(c, 'callejon', (0, 90), 1.2) or _cielo(c, (60, 60, 60))
    _aura(c, 480, 260, 420, 140)
    F.busto(c, 480, 246, 1.55, a, boca=0)
    for i in range(9):
        x = 40 + i * 110
        c.tubo([(x, -20), (x, 620)], [12, 12], (170, 170, 170), 7)
        c.linea((x - 5, 0), (x - 5, 600), 4, PAPEL)
    for y in (70, 530):
        c.tubo([(-20, y), (980, y)], [15, 15], (130, 130, 130), 7)
    _orla(c, 150)
    return 480, 290


@_escena
def _desde_la_grada(c, a, b, n, d):
    _escenario(c, 'tribuna_dia', (0, 90), 1.2, .5, .2) or _cielo(c, (90, 90, 90))
    for f in range(3):
        y = 280 + f * 130
        for i in range(7):
            x = 40 + i * 146 - f % 2 * 60
            c.mancha([(x - 54, y - 70), (x + 54, y - 70), (x + 60, y + 30), (x - 60, y + 30)], (78 + f * 22,) * 3, 6)
            c.mancha([(x - 60, y + 26), (x + 60, y + 26), (x + 66, y + 56), (x - 66, y + 56)], (120 + f * 22,) * 3, 5)
        if f == 1:
            _aura(c, 470, 330, 300, 130)
            F.cuerpo(c, 460, 380, 1.32, F.Persona(a.rasgos, dict(F.ROPA_DT), '', a.nombre, a.club, a.clave), 'sentado', boca=0)
    _orla(c, 140)
    return 470, 310


# ════════════════════════════════════════════════════════════ revelación
@_escena
def _cohete(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'estadio_vacio', (0, 80), 1.2, .5, .2) or _cielo(c)
    with c.en(500, 300, 28, 1.12):
        for i, (dx, r) in enumerate(((0, 74), (-54, 56), (54, 56), (-20, 82), (26, 88), (-70, 74), (70, 70))):
            c.elipse(dx, 270 + i * 26, r, r * .8, (225, 225, 225) if i % 2 else PAPEL, 6)
        for s in (-1, 1):
            c.mancha([(s * 60, 60), (s * 136, 170), (s * 128, 220), (s * 56, 170)], dos, 8)
        _llama(c, 0, 150, -170, ROJO, n)
        _llama(c, 0, 150, -110, PAPEL, n + 1)
        c.forma([(0, -270, 1), (62, -170), (84, -20), (60, 180, 1), (-60, 180, 1), (-84, -20), (-62, -170)], uno, 10)
        c.forma([(0, -270, 1), (40, -214), (58, -170, 1), (-58, -170, 1), (-40, -214)], ROJO, 8)
        F.escudo(c, 0, 0, 130, uno, dos, club=a.club)
    _orla(c, 110)
    return 500, 280


@_escena
def _chico_y_gigante(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 60), 1.1) or _estadio(c, n)
    _sombra(c, 670, 592, 200)
    F.cuerpo(c, 680, 330, 2.0, F.comparsa(b, n + 4), 'jarra', espejo=True)
    _aura(c, 240, 420, 260, 170)
    _sombra(c, 240, 584, 90)
    F.cuerpo(c, 240, 454, .92, a, 'puno', boca=1)
    F.balon(c, 390, 554, 32, 10)
    _orla(c, 120)
    return 450, 330


@_escena
def _lupa(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'oficina', (0, 100)) or _cielo(c, (60, 60, 60))
    c.mancha([(60, 60), (900, 40), (920, 570), (40, 580)], (214, 214, 214), 8)
    for i in range(9):
        c.linea((110, 110 + i * 52), (850, 100 + i * 52), 5, (160, 160, 160))
        c.elipse(130, 106 + i * 52, 15, 15, (150, 150, 150))
    c.tubo([(610, 420), (790, 600)], [21, 25], (40, 40, 40), 8)
    c.elipse(470, 280, 222, 222, (40, 40, 40), 8)
    c.elipse(470, 280, 196, 196, PAPEL, 6)
    F.escudo(c, 470, 286, 270, uno, dos, club=a.club)
    c.pincel([(320, 200), (360, 140), (430, 110)], 16, (225, 225, 225))
    _orla(c, 110)
    return 480, 290


@_escena
def _se_cuela_en_la_foto(c, a, b, n, d):
    _escenario(c, 'gala', (0, 20)) or _cielo(c)
    with _lejos(c, 200):
        for i, x in enumerate((170, 330, 640, 800)):
            p = F.persona({'id': f"rico{n}{i}", 'nombre': 'Invitado'}, b.club, traje=True)
            F.cuerpo(c, x, 366, 1.3, p, 'cruzado', espejo=i > 1)
    _aura(c, 484, 280, 300, 170)
    _sombra(c, 484, 584, 120)
    F.cuerpo(c, 484, 370, 1.46, a, 'festejo', boca=1)
    _orla(c, 110)
    _flashes(c, ((70, 110, 50), (900, 120, 54)))
    return 480, 270


# ════════════════════════════════════════════════════════════ veterano
@_escena
def _le_gana_al_reloj(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 120), 1.3) or _cielo(c)
    _aura(c, 480, 280, 460, 130)
    c.elipse(480, 290, 270, 270, (40, 40, 40), 9)
    c.elipse(480, 290, 242, 242, PAPEL, 6)
    for i in range(12):
        g = i * math.pi / 6
        c.linea((480 + math.cos(g) * 200, 290 + math.sin(g) * 200), (480 + math.cos(g) * 230, 290 + math.sin(g) * 230), 12 if i % 3 == 0 else 6)
    c.tubo([(480, 290), (330, 150)], [12, 7], (90, 90, 90), 5)
    c.tubo([(480, 290), (640, 210)], [12, 7], (90, 90, 90), 5)
    F.cuerpo(c, 480, 380, 1.42, a, 'corre', boca=2)
    _orla(c, 120)
    return 480, 290


@_escena
def _sus_fotos(c, a, b, n, d):
    _escenario(c, 'sala_trofeos', (0, 100), 1.2) or _cielo(c, (60, 60, 60))
    for i, (x, y, g, pose) in enumerate(((180, 190, -7, 'corre'), (480, 160, 2, 'alza'), (780, 190, 6, 'remate'))):
        with c.en(x, y, g):
            c.caja(-122, -138, 260, 290, (16, 16, 16))
            c.mancha([(-130, -146), (130, -146), (130, 144), (-130, 144)], PAPEL, 7)
            c.caja(-110, -126, 220, 214, (150, 150, 150), 4)
            F.cuerpo(c, 0, 4, .56, a, pose)
    _aura(c, 480, 470, 330, 130)
    F.busto(c, 480, 440, 1.2, a, boca=2)
    _orla(c, 120)
    return 480, 330


@_escena
def _la_edad_en_la_espalda(c, a, b, n, d):
    _escenario(c, 'estadio_vacio', (0, 50), 1.1) or _estadio(c, n)
    _haz(c, 480, -80, 480, 590, 260, 110)
    _aura(c, 480, 260, 360, 140)
    c.texto(str(_dato(d, 36)), 660, 240, 380, PAPEL, 460)
    c.texto("AÑOS", 660, 460, 110, ROJO, 380)
    F.cuerpo(c, 270, 372, 1.45, a, 'jarra', boca=2)
    _orla(c, 140)
    return 480, 280


@_escena
def _maestro(c, a, b, n, d):
    _escenario(c, 'entrenamiento', (0, 10)) or _estadio(c, n, noche=False)
    _aura(c, 300, 260, 330, 140)
    for i, (x, e) in enumerate(((580, .96), (720, .88), (860, .96))):
        _sombra(c, x, 548, 70)
        F.cuerpo(c, x, 404, e, F.comparsa(a, n + i), ('parado', 'jarra', 'cruzado')[i], espejo=True)
    _sombra(c, 270, 586, 140)
    F.cuerpo(c, 270, 366, 1.5, a, 'senala', boca=1)
    F.balon(c, 430, 556, 36, 12)
    _orla(c, 100)
    return 460, 290


# ════════════════════════════════════════════════════════════ más para los tipos que tenían pocas
@_escena
def _puerta_cerrada(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'callejon', (0, 60)) or _cielo(c, (50, 50, 50))
    for s in (-1, 1):
        c.mancha([(480, 60), (480 + s * 260, 60), (480 + s * 260, 590), (480, 590)], (88, 88, 88), 10)
        for i in range(5):
            c.tubo([(480 + s * (34 + i * 48), 80), (480 + s * (34 + i * 48), 580)], [7, 7], (40, 40, 40), 4)
    F.escudo(c, 480, 210, 190, uno, dos, club=a.club)
    with c.en(480, 410, -4):
        c.mancha([(-190, -52), (190, -52), (190, 52), (-190, 52)], PAPEL, 8)
        c.texto("NOS VEMOS ABAJO", 0, 2, 58, ROJO, 350)
    _lluvia(c, n, (190, 190, 190), 50)
    _orla(c, 150)
    return 480, 290


@_escena
def _bandera_en_el_piso(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'estadio_vacio', (0, 70), 1.2, .5, 1) or _estadio(c, n)
    _haz(c, 240, -60, 480, 580, 280, 80)
    c.elipse(480, 520, 380, 54, (30, 30, 30))
    c.forma([(150, 490, 1), (300, 430), (430, 470), (560, 420), (700, 452), (830, 480, 1), (780, 540), (620, 520), (480, 566), (330, 528), (210, 556)],
            uno, 9, lambda: [c.pincel([(190, 520 - i * 26), (420, 500 - i * 24), (820, 480 - i * 20)], 22, dos) for i in range(2)])
    F.cuerpo(c, 480, 300, 1.2, a, 'aleja', de_espaldas=True, ca=10)
    _lluvia(c, n, (200, 200, 200), 60)
    _orla(c, 160)
    return 480, 340


@_escena
def _camilla(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 70), 1.2, .5, .9) or _estadio(c, n)
    medico = F.Persona(_arbitro(n).rasgos, dict(_arbitro(n).ropa, uno=PAPEL, dos=ROJO, pantalon=(200, 200, 200), medias=(200, 200, 200)), '', '', 'Médicos', 'medico')
    for x, e in ((150, False), (820, True)):
        _sombra(c, x, 584, 90)
        F.cuerpo(c, x, 392, 1.28, medico, 'camina', espejo=e)
    _aura(c, 480, 400, 330, 130)
    c.tubo([(190, 470), (790, 470)], [11, 11], (190, 190, 190), 6)
    c.mancha([(250, 452), (730, 452), (720, 488), (260, 488)], PAPEL, 7)
    F.cuerpo(c, 480, 402, 1.15, a, CAIDO, boca=1)
    _orla(c, 130)
    return 480, 330


@_escena
def _parte_medico(c, a, b, n, d):
    _escenario(c, 'vestuario', (0, 100), 1.3) or _cielo(c, (60, 60, 60))
    _aura(c, 280, 260, 340, 120)
    F.busto(c, 270, 250, 1.42, a, boca=0)
    with c.en(660, 300, 5):
        c.caja(-168, -214, 352, 456, (16, 16, 16))
        c.mancha([(-176, -222), (176, -222), (176, 234), (-176, 234)], (150, 150, 150), 8)
        c.mancha([(-156, -190), (156, -190), (156, 216), (-156, 216)], PAPEL, 5)
        c.caja(-56, -246, 112, 44, (90, 90, 90), 7)
        c.caja(-20, -168, 40, 112, ROJO)
        c.caja(-56, -132, 112, 40, ROJO)
        c.plumas([[(-140, 0), (-70, 0), (-50, -44), (-24, 46), (0, -20), (14, 0), (140, 0)]], 7)
        for i in range(5):
            c.linea((-130, 70 + i * 28), (130 - i * 37 % 90, 70 + i * 28), 6, (150, 150, 150))
    _orla(c, 130)
    return 470, 290


@_escena
def _portazo(c, a, b, n, d):
    _vestidor(c, (0, 80), 1.1)
    _rayos(c, 640, 300, PAPEL, 26, 260, n, .7)
    c.mancha([(520, 40), (760, 90), (760, 600), (520, 560)], (112, 112, 112), 10)
    c.mancha([(546, 90), (734, 128), (734, 300), (546, 290)], (84, 84, 84), 6)
    c.elipse(552, 340, 16, 16, PAPEL, 6)
    for x, y, g in ((820, 200, 20), (846, 330, -8), (812, 460, 14)):
        with c.en(x, y, g):
            c.pincel([(0, 0), (40, -4), (96, 4)], 14, PAPEL)
    _sombra(c, 290, 588, 140)
    F.cuerpo(c, 290, 372, 1.52, a, 'camina', espejo=True, boca=1)
    _orla(c, 130)
    return 450, 280


@_escena
def _pizarra_rota(c, a, b, n, d):
    _vestidor(c, (0, 80), 1.2)
    with c.en(590, 250, 7):
        c.mancha([(-250, -170), (250, -170), (250, 170), (-250, 170)], (60, 60, 60), 10)
        c.mancha([(-228, -148), (228, -148), (228, 148), (-228, 148)], PAPEL, 5)
        for x, y in ((-150, -70), (-60, 40), (60, -80), (150, 30)):
            c.elipse(x, y, 20, 20, ROJO, 5)
        c.plumas([[(-130, -60), (-60, -20), (40, -76)], [(-40, 40), (40, 70), (136, 40)]], 6)
        c.mancha([(-20, -170), (16, -60), (-24, -10), (30, 60), (-10, 170), (18, 170), (60, 56), (8, -14), (48, -64), (14, -170)], (20, 20, 20), 0)
    _aura(c, 250, 280, 330, 120)
    F.cuerpo(c, 230, 380, 1.5, _dt(d, a, n), PROTESTA, boca=1)
    _orla(c, 130)
    return 460, 280


@_escena
def _remate(c, a, b, n, d):
    """El martillo de la subasta."""
    uno, dos = _colores(a)
    _escenario(c, 'gala', (0, 90)) or _cielo(c)
    _haz(c, 480, -60, 480, 580, 320, 80)
    F.escudo(c, 220, 230, 230, uno, dos, club=a.club)
    _estallido(c, 560, 452, 170, PAPEL, 16, n, 7)
    c.elipse(560, 510, 170, 34, (110, 110, 110), 8)
    c.elipse(560, 492, 150, 28, (196, 196, 196), 6)
    with c.en(620, 330, 32):
        c.tubo([(0, 0), (250, 10)], [15, 19], (150, 150, 150), 8)
        c.mancha([(-70, -110), (60, -110), (60, 110), (-70, 110)], (92, 92, 92), 10)
        c.mancha([(-82, -124), (72, -124), (72, -92), (-82, -92)], (200, 200, 200), 7)
        c.mancha([(-82, 92), (72, 92), (72, 124), (-82, 124)], (200, 200, 200), 7)
    _orla(c, 130)
    return 480, 320


@_escena
def _bolsillos_vacios(c, a, b, n, d):
    _oficina(c, (0, 60))
    j = _jefe(a, n)
    _aura(c, 480, 280, 340, 130)
    _sombra(c, 480, 586, 130)
    F.cuerpo(c, 480, 370, 1.52, j, PROTESTA, boca=0)
    for s in (-1, 1):
        c.mancha([(480 + s * 30, 372), (480 + s * 62, 366), (480 + s * 92, 414), (480 + s * 66, 432), (480 + s * 48, 420)], PAPEL, 5)
    for i, (x, y) in enumerate(((330, 520), (250, 566), (660, 540), (730, 574))):
        c.elipse(x, y, 22, 10, (210, 210, 210), 5)
    _orla(c, 130)
    return 480, 280


@_escena
def _la_calculadora(c, a, b, n, d):
    uno, dos = _colores(a)
    _oficina(c, (0, 110))
    _escritorio(c, 430)
    _hoja(c, 190, 470, -14, 1.7, 7)
    F.escudo(c, 810, 230, 210, uno, dos, club=a.club)
    with c.en(500, 320, 5, 1.0):
        c.caja(-156, -222, 340, 470, (14, 14, 14))
        c.mancha([(-168, -234), (168, -234), (168, 234), (-168, 234)], (70, 70, 70), 10)
        c.caja(-140, -206, 280, 92, (206, 214, 206), 7)
        c.texto(("0,00", "ERROR", "-1")[n % 3], 40, -158, 76, TINTA, 190)
        for i in range(16):
            x, y = -108 + i % 4 * 72, -72 + i // 4 * 74
            c.caja(x - 28, y - 26, 56, 52, ROJO if i == 3 else (210, 210, 210) if i % 4 != 3 else (140, 140, 140), 6)
    _orla(c, 140)
    return 490, 300
