# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — MÁS LÁMINAS DE LAS NOTICIAS
Las escenas que le dan variedad a cada tipo de noticia. Mismas reglas que laminas.py: 960 × 600, cada función devuelve el
punto de interés. laminas.py las carga al final; cuáles salen en cada categoría está en noticias.LAMINAS.
"""
from __future__ import annotations

import math
import random

from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import fondos
from alpha_football.ui import laminas as L
from alpha_football.ui.laminas import (ALTO, NOCHE, PAPEL, TINTA, TRAMA, _aura, _cielo, _confeti, _confeti_cerca, _copa_en_mano, _dt,
                                       _en_alto, _escena, _escenario, _estadio, _estallido, _estela, _haz, _hinchas, _lejos, _lluvia, _orla,
                                       _rapidas, _rayos, _sombra)

CAIDO, VOLEA, CABEZAZO, GRITA = F._en('caido', 34), F._en('volea'), F._en('cabezazo', None), F._en('brazos')
ZAPATAZO = F._en('zapatazo')


def _traje(p) -> F.Persona:
    return F.Persona(p.rasgos, dict(F.ROPA_DT), '', p.nombre, p.club, p.clave)


def _jefe(a, n) -> F.Persona:
    """El directivo del club de la noticia: siempre el mismo."""
    p = F.persona({'id': f"presidente-{a.club}", 'nombre': 'Presidente'}, a.club, traje=True)
    p.rasgos = dict(p.rasgos, pelo='entradas', barba='bigote', extras=())
    return p


def _colores(a) -> tuple:
    if a.ropa['guantes']:
        f = L.identidad.de(a.club)
        return tuple(f['principal']), tuple(f['secundario'])
    return a.ropa['uno'], a.ropa['dos']


def _oficina(c, velo=(0, 50), cx=.5) -> None:
    _escenario(c, 'oficina', velo, 1.05, cx) or _escenario(c, 'sala_prensa', velo) or _cielo(c, (110, 110, 110))


def _vestidor(c, velo=(0, 50), zoom=1.05, cx=.5, cy=.5) -> None:
    _escenario(c, 'vestuario', velo, zoom, cx, cy) or _cielo(c, (110, 110, 110))


def _globo(c, x, y, t, alto=70, ancho=190, cola=(-60, 90), color=PAPEL, letra=TINTA) -> None:
    """Globo de diálogo de tinta, con la cola hacia `cola` (relativa al centro)."""
    w, h = ancho / 2 + 34, alto * .72
    lado = 1 if cola[0] >= 0 else -1
    c.mancha([(x + lado * w * .15, y + h * .5), (x + cola[0], y + cola[1]), (x + lado * w * .55, y + h * .5)], color, 8)
    c.elipse(x, y, w, h, color, 8)
    c.mancha([(x + lado * w * .17, y + h * .45), (x + lado * w * .22, y + h * .9), (x + lado * w * .53, y + h * .45)], color, 0)
    c.texto(t, x, y + 2, alto, letra, ancho)


def _flashes(c, puntos) -> None:
    for i, (x, y, r) in enumerate(puntos):
        _aura(c, x, y, r * 2.3, 225)
        F.estrella(c, x, y, r * .62, PAPEL, 0, i * 23)


def _escritorio(c, y=470) -> None:
    c.mancha([(0, y), (960, y), (960, 640), (0, 640)], (52, 52, 52), 0)
    c.mancha([(0, y - 10), (960, y - 10), (960, y + 16), (0, y + 16)], (176, 176, 176), 5)
    for i in range(5):
        c.pincel([(i * 210 - 40, y + 50 + i % 2 * 30), (i * 210 + 90, y + 54 + i % 2 * 30), (i * 210 + 230, y + 48 + i % 2 * 30)], 5, (36, 36, 36))


def _hoja(c, x, y, giro=0, e=1.0, lineas=6) -> None:
    with c.en(x, y, giro, e):
        c.mancha([(-60, -78), (62, -76), (64, 78), (-62, 76)], PAPEL, 5)
        for i in range(lineas):
            c.linea((-44, -52 + i * 18), (44 - (i * 17) % 40, -52 + i * 18), 4, (140, 140, 140))


# ════════════════════════════════════════════════════════════ fichaje
@_escena
def _presentacion(c, a, b, n, d):
    _escenario(c, 'sala_prensa', (0, 30)) or _cielo(c, (150, 150, 150))
    uno, dos = _colores(a)
    _haz(c, 480, -60, 480, 590, 260, 80)
    _aura(c, 480, 260, 380, 160)
    _sombra(c, 480, 584, 130)
    F.cuerpo(c, 480, 418, 1.28, a, 'alza', boca=2, sostiene=lambda c, q: F.bufanda(c, *_en_alto(q), 230, uno, dos))
    _orla(c, 110)
    _flashes(c, ((100, 150, 60), (190, 330, 34), (850, 130, 70), (780, 320, 36)))
    return 480, 250


@_escena
def _firma(c, a, b, n, d):
    _oficina(c)
    _aura(c, 480, 260, 430, 150)
    F.cuerpo(c, 690, 372, 1.4, _jefe(a, n), 'da_la_mano', espejo=True, boca=2)
    F.cuerpo(c, 244, 372, 1.4, a, 'da_la_mano', boca=2)
    _escritorio(c, 520)
    _hoja(c, 480, 540, 78, .9)
    c.tubo([(560, 520), (640, 490)], [5, 5], NOCHE, 3)
    _orla(c, 110)
    _flashes(c, ((80, 90, 44), (890, 90, 50)))
    return 480, 260


@_escena
def _bienvenida(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (), 1.4, .6, .4) or _estadio(c, n)
    _aura(c, 480, 220, 330, 170)
    F.cuerpo(c, 480, 392, 1.5, a, 'festejo', de_espaldas=True)
    with _lejos(c, 215):
        _hinchas(c, 470, uno, dos, n, 1.0)
    _hinchas(c, 590, uno, dos, n + 1, 1.4, True)
    _confeti(c, n, 40, (uno, dos, PAPEL))
    _orla(c, 110)
    return 480, 260


@_escena
def _llegada(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'calle', (0, 20), 1.1, .5, .5) or _estadio(c, n, noche=False)
    _aura(c, 480, 280, 340, 130)
    for x, k in ((110, 1), (250, 2), (720, 3), (860, 4)):
        F.hincha(c, x, 420 + (k % 2) * 20, 1.35, uno, dos, n * 7 + k, True)
    _sombra(c, 480, 584, 120)
    F.cuerpo(c, 480, 366, 1.5, _traje(a), 'camina', boca=2)
    c.mancha([(560, 440), (650, 440), (654, 560), (556, 560)], (40, 40, 40), 8)                # la maleta
    c.tubo([(584, 440), (584, 396), (626, 396), (626, 440)], [5, 5, 5, 5], (90, 90, 90), 4)
    F.escudo(c, 605, 500, 58, uno, dos, club=a.club)
    _orla(c, 100)
    _flashes(c, ((60, 130, 40), (900, 160, 46)))
    return 480, 260


@_escena
def _camiseta_puesta(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 50), 1.3, .5, .4) or _estadio(c, n)
    _aura(c, 480, 270, 420, 140)
    F.escudo(c, 200, 190, 250, uno, dos, club=a.club)
    F.busto(c, 560, 236, 1.55, a, boca=2)
    _confeti(c, n, 30, (uno, dos, PAPEL))
    _confeti_cerca(c, n, (uno, PAPEL, 205))
    return 440, 270


# ════════════════════════════════════════════════════════════ rumor
@_escena
def _entre_dos(c, a, b, n, d):
    _escenario(c, 'calle', (0, 130), 1.2) or _cielo(c, (60, 60, 60))
    _aura(c, 480, 260, 380, 150)
    F.escudo(c, 158, 250, 210, *_colores(a), club=a.club)
    with c.en(802, 250):
        c.mancha([(-86, -104), (86, -104), (96, 20), (0, 118), (-96, 20)], (48, 48, 48), 9)
        c.texto("?", 0, 0, 180, PAPEL)
    F.busto(c, 480, 246, 1.45, a)
    for lado in (-1, 1):
        x = 480 + lado * 214
        c.mancha([(x, 440), (x + lado * 74, 440), (x + lado * 74, 412), (x + lado * 132, 462), (x + lado * 74, 512), (x + lado * 74, 484), (x, 484)], PAPEL, 7)
    _orla(c, 130)
    return 480, 280


@_escena
def _por_telefono(c, a, b, n, d):
    _escenario(c, 'calle', (0, 110), 1.3, .3, .4) or _cielo(c, (60, 60, 60))
    _aura(c, 380, 260, 380, 130)
    F.busto(c, 380, 246, 1.6, a, boca=1)
    with c.en(486, 262, 12):
        c.mancha([(-27, -82), (27, -82), (27, 82), (-27, 82)], (24, 24, 24), 7)
        c.mancha([(-19, -68), (19, -68), (19, 64), (-19, 64)], (150, 150, 150), 3)
    c.forma([(506, 262), (538, 268), (546, 300), (534, 336), (498, 342), (476, 318)], P_PIEL(a), 7)
    for i in range(3):
        c.pincel([(556 + i * 26, 160 - i * 14), (580 + i * 28, 206), (560 + i * 26, 252 + i * 12)], 9, PAPEL)
    _globo(c, 780, 150, "…", 130, 170, (-130, 120))
    _globo(c, 800, 350, "¿?", 110, 130, (-140, -60))
    _orla(c, 130)
    return 500, 280


def P_PIEL(a):
    from alpha_football.ui import personajes as P
    return P.PIELES[a.rasgos['piel']]


@_escena
def _paparazzi(c, a, b, n, d):
    _escenario(c, 'calle', (0, 150), 1.1) or _cielo(c, (40, 40, 40))
    _haz(c, 40, 200, 620, 500, 260, 70)
    _aura(c, 560, 280, 330, 140)
    _sombra(c, 560, 584, 120)
    F.cuerpo(c, 560, 366, 1.5, _traje(a), 'camina')
    c.mancha([(-20, 610), (-20, 330), (120, 300), (180, 420), (150, 610)], NOCHE, 0)            # el fotógrafo, de espaldas
    c.elipse(66, 270, 62, 70, NOCHE)
    c.caja(110, 236, 118, 82, (30, 30, 30), 7)
    c.tubo([(228, 276), (276, 276)], [30, 36], (54, 54, 54), 6)
    _orla(c, 140)
    _flashes(c, ((196, 200, 90),))
    return 440, 270


@_escena
def _secreto(c, a, b, n, d):
    _oficina(c, (0, 130))
    _haz(c, 480, -60, 480, 470, 260, 110)
    _escritorio(c, 430)
    with c.en(480, 372, -5, 1.25):
        c.caja(-176, -96, 372, 236, (20, 20, 20))
        c.mancha([(-186, -106), (186, -106), (186, 126), (-186, 126)], (206, 206, 206), 8)
        c.caja(-186, -136, 130, 34, (206, 206, 206), 6)
        c.texto((a.nombre or a.club).upper(), 10, -50, 54, TINTA, 330)
        F.escudo(c, -112, 48, 84, *_colores(a), club=a.club)
        with c.en(66, 48, -9):
            c.caja(-116, -36, 232, 72, (206, 206, 206), 7)
            c.texto("SECRETO", 0, 2, 66, (176, 0, 32), 210)
    _orla(c, 150)
    return 480, 330


@_escena
def _al_oido(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 130), 1.4, .2, .4) or _cielo(c, (50, 50, 50))
    _aura(c, 480, 280, 420, 110)
    F.busto(c, 620, 250, 1.5, a)
    F.busto(c, 262, 262, 1.4, _jefe(a, n), boca=1)
    _globo(c, 456, 84, "Psst…", 80, 180, (-70, 128))
    _orla(c, 130)
    return 480, 280


# ════════════════════════════════════════════════════════════ título
@_escena
def _campeones(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (0, 30), 1.1, .5, .6) or _estadio(c, n)
    _aura(c, 480, 240, 420, 150)
    for i in range(6):
        F.cuerpo(c, 90 + i * 156, 324, 1.05, F.comparsa(a, n + 20 + i), ('festejo', 'alza')[i % 2], espejo=i > 2)
    for i, x in enumerate((210, 350, 480, 610, 750)):
        F.cuerpo(c, x, 462, 1.02, a if i == 2 else F.comparsa(a, n + i), 'rodillas', espejo=i > 2, **({} if i != 2 else {'boca': 1}))
    c.mancha([(70, 486), (890, 478), (896, 574), (64, 584)], PAPEL, 9)
    c.texto("¡CAMPEONES!", 480, 534, 100, TINTA, 760)
    F.copa(c, 480, 480, .9)
    _confeti(c, n, 60, (uno, dos, PAPEL, 205))
    _confeti_cerca(c, n, (uno, PAPEL))
    return 480, 330


@_escena
def _copa_sola(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (0, 70), 1.25, .5, .5) or _estadio(c, n)
    _haz(c, 200, -60, 480, 560, 230, 70)
    _haz(c, 760, -60, 480, 560, 230, 70)
    _aura(c, 480, 250, 400, 210)
    c.mancha([(300, 500), (660, 500), (700, 640), (260, 640)], (40, 40, 40), 8)
    c.mancha([(280, 486), (680, 486), (680, 508), (280, 508)], (210, 210, 210), 6)
    F.copa(c, 480, 488, 2.35)
    F.escudo(c, 480, 566, 78, uno, dos, club=a.club)
    _confeti(c, n, 60, (uno, dos, PAPEL))
    _confeti_cerca(c, n, (uno, PAPEL))
    return 480, 290


@_escena
def _vuelta_olimpica(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'bengalas', (), 1.15, .3, .7) or _estadio(c, n)
    F.bandera(c, 566, 330, 390, uno, dos, 9, 1.2)
    for i, x in enumerate((150, 820)):
        _sombra(c, x, 566, 100)
        F.cuerpo(c, x, 392, 1.12, F.comparsa(a, n + i), 'corre', boca=1)
    _aura(c, 470, 270, 320, 150)
    _sombra(c, 470, 586, 140)
    F.cuerpo(c, 470, 372, 1.5, a, 'corre', boca=1)
    _confeti(c, n, 50, (uno, dos, PAPEL))
    _orla(c, 100)
    return 500, 260


# ════════════════════════════════════════════════════════════ descenso
@_escena
def _hundido(c, a, b, n, d):
    _escenario(c, 'estadio_vacio', (0, 90), 1.15, .5, .7) or _estadio(c, n)
    _haz(c, 760, -60, 470, 590, 240, 70)
    _sombra(c, 470, 576, 170)
    F.cuerpo(c, 470, 430, 1.55, a, 'rodillas', ca=34, to=16, bo=0, b1=-6, c1=14, b2=6, c2=14)
    F.balon(c, 760, 552, 40, 30)
    _lluvia(c, n, (190, 190, 190), 50)
    _orla(c, 170)
    return 500, 330


@_escena
def _consuelo(c, a, b, n, d):
    _escenario(c, 'estadio_vacio', (0, 60), 1.1, .3, .7) or _estadio(c, n)
    with _lejos(c, 150):
        for i, x in enumerate((110, 850)):
            F.cuerpo(c, x, 420, .95, F.comparsa(a, n + i), 'abatido', espejo=i == 1)
    _aura(c, 470, 280, 360, 120)
    _sombra(c, 360, 584, 110)
    _sombra(c, 590, 584, 110)
    F.cuerpo(c, 590, 368, 1.46, a, 'abatido')
    F.cuerpo(c, 360, 368, 1.46, _dt(d, a, n), 'da_la_mano', b2=62, c2=24, boca=0)
    _orla(c, 150)
    return 480, 260


@_escena
def _se_va_solo(c, a, b, n, d):
    _escenario(c, 'tunel', (0, 60), 1.1, .7, .6) or _estadio(c, n)
    _aura(c, 510, 240, 300, 130)
    c.mancha([(450, 570), (570, 570), (680, 640), (340, 640)], (14, 14, 14), 0)
    F.cuerpo(c, 510, 380, 1.46, a, 'aleja', de_espaldas=True, ca=10)
    F.cuerpo(c, 190, 410, 1.0, F.comparsa(a, n), 'aleja', de_espaldas=True)
    _orla(c, 170)
    return 510, 260


@_escena
def _cae(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 140), 1.2) or _cielo(c)
    for i in range(7):
        x, y = i * 140 - 20, 210 + i * 62
        c.caja(-20, y, x + 160, 660, (34, 34, 34) if i % 2 else (52, 52, 52), 0)
        c.caja(-20, y, x + 160, 14, (200, 200, 200), 4)
    c.pincel([(190, 60), (560, 160), (880, 470)], 40, (176, 0, 32), 0)
    c.mancha([(900, 540), (800, 470), (930, 400)], (176, 0, 32), 7)
    with c.en(470, 230, 24):
        F.escudo(c, 0, 0, 250, uno, dos, club=a.club)
        c.plumas([[(-20, -110), (14, -50), (-16, 0), (22, 60), (0, 112)]], 9)
    _orla(c, 150)
    return 500, 280


# ════════════════════════════════════════════════════════════ lesión
@_escena
def _en_el_piso(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 60), 1.2, .5, .9) or _estadio(c, n)
    with _lejos(c, 165):
        for i, (x, q) in enumerate(((120, 'lamento'), (800, 'jarra'), (300, 'parado'))):
            F.cuerpo(c, x, 330, .92, F.comparsa(a if i != 1 else b, n + i), q, espejo=i == 1)
    _aura(c, 480, 430, 380, 130)
    c.elipse(480, 556, 330, 26, (40, 40, 40))
    F.cuerpo(c, 480, 500, 1.6, a, CAIDO, boca=1)
    with c.en(806, 150):
        c.elipse(0, 0, 84, 84, PAPEL, 9)
        c.caja(-17, -54, 34, 108, (176, 0, 32))
        c.caja(-54, -17, 108, 34, (176, 0, 32))
    _orla(c, 140)
    return 520, 370


@_escena
def _muletas(c, a, b, n, d):
    _escenario(c, 'entrenamiento', (0, 50), 1.1) or _estadio(c, n, noche=False)
    with _lejos(c, 170):
        for i, x in enumerate((130, 300, 830)):
            F.cuerpo(c, x, 372, .74, F.comparsa(a, n + i), 'corre', espejo=i == 2)
    _aura(c, 500, 280, 330, 130)
    _sombra(c, 500, 584, 140)
    for lado in (-1, 1):
        x = 500 + lado * 118
        c.tubo([(x - lado * 8, 268), (x + lado * 46, 584)], [12, 10], PAPEL, 7)
        c.tubo([(x - lado * 40, 262), (x + lado * 26, 262)], [15, 15], (60, 60, 60), 6)
        c.tubo([(x - lado * 22, 392), (x + lado * 34, 392)], [10, 10], (60, 60, 60), 5)
    F.cuerpo(c, 500, 366, 1.48, a, 'parado', mano1=(-124, 24, -1), mano2=(124, 24, 1), manos=('puño', 'puño'))
    c.mancha([(520, 456), (574, 456), (580, 556), (526, 556)], PAPEL, 7)                       # el yeso
    for i in range(4):
        c.linea((522, 474 + i * 22), (577, 466 + i * 22), 4, (150, 150, 150))
    _orla(c, 120)
    return 500, 270


@_escena
def _radiografia(c, a, b, n, d):
    _oficina(c, (0, 140))
    c.mancha([(70, 50), (520, 50), (520, 500), (70, 500)], (30, 30, 30), 10)
    _aura(c, 295, 275, 330, 110)
    c.mancha([(92, 72), (498, 72), (498, 478), (92, 478)], (66, 66, 66), 5)
    hueso = (236, 236, 236)
    for x, y, g in ((222, 200, 38), (368, 352, 52)):                                          # un hueso, partido en dos
        with c.en(x, y, g):
            s = -1 if x < 300 else 1
            c.mancha([(-s * 84, -24), (s * 40, -24), (s * 40, 24), (-s * 84, 24)], hueso, 7)
            for k in (-26, 26):
                c.elipse(s * 62, k, 34, 32, hueso, 7)
            c.mancha([(s * 30, -20), (s * 66, -30), (s * 66, 30), (s * 30, 20)], hueso, 0)
    _estallido(c, 296, 274, 84, (176, 0, 32), 12, n, 6)
    c.plumas([[(262, 262), (290, 276), (282, 288), (330, 296)]], 9, PAPEL)
    F.busto(c, 720, 250, 1.42, a)
    _orla(c, 140)
    return 500, 290


# ════════════════════════════════════════════════════════════ vestuario
@_escena
def _ronda(c, a, b, n, d):
    _vestidor(c, (0, 50), 1.1)
    _haz(c, 480, -60, 480, 590, 330, 80)
    with _lejos(c, 190):
        for i in range(5):
            F.cuerpo(c, 150 + i * 165, 336, 1.02, F.comparsa(a, n + 9 + i), ('cruzado', 'parado', 'jarra')[i % 3], espejo=i > 2)
    _aura(c, 480, 250, 300, 110)
    F.cuerpo(c, 480, 380, 1.35, a, GRITA, boca=1)
    for i, x in enumerate((120, 290, 690, 860)):
        F.cuerpo(c, x, 500, 1.5, F.comparsa(a, n + i), 'aleja', de_espaldas=True, espejo=i > 1)
    _orla(c, 140)
    return 480, 270


@_escena
def _discusion(c, a, b, n, d):
    _vestidor(c, (0, 90), 1.2, .5, .4)
    otro = F.comparsa(a, n + 5)
    _rayos(c, 480, 260, (200, 200, 200), 28, 230, n, .8)
    F.busto(c, 690, 262, 1.5, otro, True, 4, 1)
    F.busto(c, 270, 262, 1.5, a, False, 4, 1)
    c.mancha([(496, 40), (440, 210), (486, 200), (450, 400), (540, 170), (492, 184), (540, 40)], PAPEL, 8)
    _orla(c, 130)
    return 480, 270


@_escena
def _solo_en_la_banca(c, a, b, n, d):
    _vestidor(c, (0, 110), 1.1, .5, .8)
    _haz(c, 480, -60, 470, 580, 240, 100)
    c.elipse(470, 574, 250, 26, (120, 120, 120))
    c.mancha([(280, 440), (680, 440), (690, 466), (270, 466)], (190, 190, 190), 7)
    for x in (310, 640):
        c.caja(x, 466, 22, 110, (90, 90, 90), 6)
    F.cuerpo(c, 460, 386, 1.5, a, 'sentado', to=18, ca=30, boca=0)
    _orla(c, 170)
    return 480, 330


@_escena
def _camisetas_colgadas(c, a, b, n, d):
    uno, dos = _colores(a)
    _vestidor(c, (0, 70), 1.25, .5, .2)
    c.tubo([(-20, 96), (980, 96)], [9, 9], (120, 120, 120), 6)
    for i, x in enumerate((150, 480, 810)):
        centro = i == 1
        with c.en(x, 300, (-3, 0, 3)[i], 2.7 if centro else 2.1):
            c.tubo([(0, -76), (7, -66), (0, -54), (0, -28)], [3, 3, 3, 3], (220, 220, 220), 3)
            c.forma([(-34, -44, 1), (-78, -22), (-68, 14, 1), (-42, 4), (-42, 90, 1), (42, 90, 1), (42, 4), (68, 14, 1), (78, -22), (34, -44, 1), (0, -30)],
                    uno, 4, lambda: F._diseno_plano(c, dict(a.ropa, uno=uno, dos=dos)))
            c.texto(a.numero or 10 if centro else (7, 0, 9)[i], 0, 40, 74, F._color_numero(dict(a.ropa, uno=uno, dos=dos))[0])
    _aura(c, 480, 300, 330, 50)
    _orla(c, 150)
    return 480, 310


# ════════════════════════════════════════════════════════════ economía
@_escena
def _caja_fuerte(c, a, b, n, d):
    _oficina(c, (0, 90))
    _aura(c, 480, 290, 420, 110)
    c.mancha([(210, 70), (750, 70), (750, 556), (210, 556)], (70, 70, 70), 12)
    c.mancha([(240, 100), (720, 100), (720, 526), (240, 526)], (120, 120, 120), 7)
    c.mancha([(240, 100), (420, 100), (300, 526), (240, 526)], (150, 150, 150), 0)
    for y in (170, 456):
        c.tubo([(222, y - 26), (222, y + 26)], [13, 13], (190, 190, 190), 5)
    c.elipse(480, 312, 128, 128, (60, 60, 60), 9)
    c.elipse(480, 312, 100, 100, (200, 200, 200), 6)
    for i in range(24):
        g = i * math.pi / 12
        c.linea((480 + math.cos(g) * 82, 312 + math.sin(g) * 82), (480 + math.cos(g) * 96, 312 + math.sin(g) * 96), 5 if i % 6 == 0 else 3)
    for i in range(3):
        g = i * 2 * math.pi / 3 + n % 6
        c.tubo([(480, 312), (480 + math.cos(g) * 66, 312 + math.sin(g) * 66)], [12, 9], (60, 60, 60), 4)
    c.elipse(480, 312, 26, 26, PAPEL, 6)
    F.escudo(c, 646, 170, 88, *_colores(a), club=a.club)
    _orla(c, 140)
    return 480, 300


@_escena
def _cuentas(c, a, b, n, d):
    _oficina(c, (0, 80), .3)
    _aura(c, 470, 250, 380, 130)
    F.busto(c, 470, 232, 1.5, _jefe(a, n))
    _escritorio(c, 470)
    for i in range(6):                                                                        # las dos torres de carpetas
        c.mancha([(40, 466 - i * 34), (236 + i % 2 * 12, 462 - i * 34), (236 + i % 2 * 12, 432 - i * 34), (40, 436 - i * 34)], (225, 225, 225) if i % 2 else (165, 165, 165), 5)
        if i < 4:
            c.mancha([(730 - i % 2 * 12, 464 - i * 34), (930, 466 - i * 34), (930, 436 - i * 34), (730 - i % 2 * 12, 434 - i * 34)], (165, 165, 165) if i % 2 else (225, 225, 225), 5)
    _hoja(c, 420, 540, -72, .9)
    with c.en(640, 528, 6):
        c.caja(-58, -52, 116, 104, (46, 46, 46), 7)
        c.caja(-46, -42, 92, 26, (200, 200, 200), 3)
        for i in range(12):
            c.caja(-46 + i % 4 * 24, -8 + i // 4 * 19, 18, 13, (170, 170, 170))
    _orla(c, 130)
    return 470, 300


@_escena
def _junta(c, a, b, n, d):
    uno, dos = _colores(a)
    _oficina(c, (0, 70))
    F.escudo(c, 480, 100, 130, uno, dos, club=a.club)
    for i, x in enumerate((170, 790)):
        F.busto(c, x, 280, 1.12, F.persona({'id': f"socio{n}{i}", 'nombre': 'Socio'}, a.club, traje=True), espejo=i == 1)
    _aura(c, 480, 280, 260, 120)
    F.busto(c, 480, 270, 1.3, _jefe(a, n), boca=1)
    _escritorio(c, 480)
    for x, g in ((170, 84), (480, 92), (790, 97)):
        _hoja(c, x, 540, g, .8)
    _orla(c, 130)
    return 480, 300


@_escena
def _balanza(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 130), 1.3) or _cielo(c)
    _aura(c, 480, 270, 440, 150)
    metal = (206, 206, 206)
    c.tubo([(480, 90), (480, 530)], [13, 17], metal, 7)
    c.mancha([(360, 566), (400, 520), (560, 520), (600, 566)], metal, 8)
    g = 8 if n % 2 else -8
    with c.en(480, 130, g):
        c.tubo([(-290, 0), (0, -14), (290, 0)], [9, 14, 9], metal, 7)
    c.elipse(480, 116, 26, 26, PAPEL, 7)
    for lado in (-1, 1):
        x, y = 480 + lado * 288, 130 + lado * math.sin(math.radians(g)) * 290
        for k in (-92, 92):
            c.linea((x, y), (x + k, y + 210), 5, PAPEL)
        if lado < 0:
            F.escudo(c, x, y + 138, 128, uno, dos, club=a.club)
        else:
            for i in range(9):                                                                # monedas
                c.elipse(x - 46 + i % 3 * 46, y + 196 - i // 3 * 30, 34, 13, (190, 190, 190), 5)
                c.elipse(x - 46 + i % 3 * 46, y + 188 - i // 3 * 30, 34, 13, PAPEL, 5)
        c.forma([(x - 108, y + 206, 1), (x + 108, y + 206, 1), (x + 70, y + 250), (x - 70, y + 250)], metal, 8)
    _orla(c, 140)
    return 480, 280


# ════════════════════════════════════════════════════════════ récord
@_escena
def _gigante(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 30), 1.0) or _estadio(c, n)
    _haz(c, 60, -40, 480, 560, 260, 60)
    _haz(c, 900, -40, 480, 560, 260, 60)
    _aura(c, 480, 230, 400, 150)
    F.cuerpo(c, 480, 430, 2.3, a, 'jarra', boca=2)
    for i in range(12):
        F.hincha(c, i * 88, 588 + (i % 2) * 12, 1.0, NOCHE, NOCHE, n * 9 + i, True, True)
    _orla(c, 110)
    return 480, 250


@_escena
def _placa(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'sala_trofeos', (0, 90)) or _escenario(c, 'gala', (0, 130)) or _cielo(c, (50, 50, 50))
    _haz(c, 480, -60, 480, 560, 360, 90)
    c.mancha([(150, 70), (810, 70), (810, 530), (150, 530)], (54, 54, 54), 12)
    c.mancha([(178, 98), (782, 98), (782, 502), (178, 502)], (196, 196, 196), 6)
    c.mancha([(178, 98), (420, 98), (270, 502), (178, 502)], (222, 222, 222), 0)
    for x, y in ((200, 120), (760, 120), (200, 480), (760, 480)):
        c.elipse(x, y, 11, 11, (90, 90, 90), 4)
    F.escudo(c, 480, 186, 130, uno, dos, club=a.club)
    c.texto("RÉCORD", 480, 304, 110, TINTA, 480)
    c.linea((250, 366), (710, 366), 6)
    c.texto((a.nombre or a.club).upper(), 480, 424, 72, TINTA, 540)
    _orla(c, 130)
    return 480, 290


@_escena
def _rompe_el_record(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 110), 1.3) or _cielo(c)
    _estallido(c, 480, 290, 330, PAPEL, 22, n, 9)
    _rayos(c, 480, 290, (120, 120, 120), 26, 330, n, .7)
    for i in range(14):                                                                       # vidrio roto
        g = 2 * math.pi * i / 14 + n
        with c.en(480 + math.cos(g) * 350, 290 + math.sin(g) * 240, math.degrees(g), 1 + i % 3 * .3):
            c.mancha([(-24, -10), (26, -2), (-8, 18)], PAPEL, 5)
    F.cuerpo(c, 470, 360, 1.5, a, ZAPATAZO, boca=1)
    F.balon(c, 790, 180, 58, 20)
    _orla(c, 110)
    return 520, 270


# ════════════════════════════════════════════════════════════ prensa
@_escena
def _zona_mixta(c, a, b, n, d):
    _escenario(c, 'sala_prensa', (0, 40)) or _cielo(c, (130, 130, 130))
    quien = _dt(d, a, n) if n % 2 else a
    _aura(c, 480, 260, 380, 150)
    F.cuerpo(c, 480, 392, 1.7, quien, 'jarra', boca=1)
    az = random.Random(n)
    for i, x in enumerate((70, 220, 740, 890)):
        lado = 1 if x < 480 else -1
        c.mancha([(x - 90, 640), (x - 70, 440), (x + 70, 440), (x + 90, 640)], (26, 26, 26) if i % 2 else (58, 58, 58), 7)
        c.elipse(x, 396, 48, 56, (26, 26, 26) if i % 2 else (84, 84, 84), 7)
        ex, ey = x + lado * 150, 356 + az.uniform(-20, 30)
        c.tubo([(x + lado * 50, 480), (ex, ey)], [20, 13], (26, 26, 26) if i % 2 else (58, 58, 58), 6)
        c.elipse(ex + lado * 10, ey - 24, 21, 28, (150, 150, 150), 6)
    _orla(c, 110)
    _flashes(c, ((60, 170, 50), (900, 150, 56)))
    return 480, 270


@_escena
def _flashazos(c, a, b, n, d):
    _escenario(c, 'sala_prensa', (0, 120), 1.2) or _cielo(c, (50, 50, 50))
    quien = a if n % 2 else _dt(d, a, n)
    _aura(c, 480, 260, 440, 170)
    F.busto(c, 480, 240, 1.62, quien)
    _orla(c, 120)
    _flashes(c, ((90, 110, 90), (170, 360, 54), (70, 500, 44), (860, 90, 80), (800, 320, 60), (900, 480, 50)))
    return 480, 290


@_escena
def _grabadoras(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'sala_prensa', (0, 90), 1.2) or _cielo(c, (60, 60, 60))
    _aura(c, 480, 200, 420, 120)
    F.escudo(c, 480, 160, 200, uno, dos, club=a.club)
    _escritorio(c, 400)
    for i, (x, y, g) in enumerate(((140, 470, -16), (330, 510, 8), (640, 506, -6), (830, 470, 14))):
        with c.en(x, y, g, 1.35):
            c.mancha([(-32, -66), (32, -66), (32, 66), (-32, 66)], (40, 40, 40) if i % 2 else (90, 90, 90), 6)
            c.caja(-22, -54, 44, 40, (214, 214, 214), 3)
            c.linea((-16, -34), (14, -34), 4)
            c.elipse(0, 20, 14, 14, (176, 0, 32), 4)
            c.caja(-20, 44, 40, 9, (190, 190, 190))
    for x, alto in ((400, 150), (480, 190), (560, 150)):
        c.tubo([(x, 470), (x + (480 - x) * .3, 470 - alto)], [9, 8], NOCHE, 4)
        c.elipse(x + (480 - x) * .32, 456 - alto, 28, 36, (70, 70, 70), 7)
    _orla(c, 130)
    return 480, 330


# ════════════════════════════════════════════════════════════ más de resultado
@_escena
def _cabezazo(c, a, b, n, d):
    _escenario(c, 'arco', (0, 50), 1.1, .3, .4) or _estadio(c, n)
    F.cuerpo(c, 260, 330, 1.2, b, 'salto', boca=0)
    _estallido(c, 706, 150, 120, PAPEL, 14, n, 6)
    F.balon(c, 706, 150, 54, 30)
    _sombra(c, 520, 578, 120)
    F.cuerpo(c, 520, 320, 1.46, a, CABEZAZO, boca=1)
    _orla(c, 120)
    return 520, 250


@_escena
def _volea(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 40), 1.2, .5, .8) or _estadio(c, n)
    _rapidas(c, PAPEL, n, 10, 80, 420, -40)
    _aura(c, 470, 280, 330, 120)
    _sombra(c, 440, 582, 150)
    F.cuerpo(c, 430, 366, 1.5, a, VOLEA, boca=1)
    _estela(c, [(640, 420), (740, 330), (850, 200)], 34)
    F.balon(c, 846, 190, 56, 20)
    _orla(c, 120)
    return 520, 270


@_escena
def _barrida(c, a, b, n, d):
    _escenario(c, 'tribuna_dia', (), 1.25, .5, .9) or _estadio(c, n, noche=False)
    _sombra(c, 660, 540, 120)
    F.cuerpo(c, 660, 328, 1.36, b, 'corre', boca=1)
    for i in range(14):
        c.elipse(90 + i * 26, 566 - (i * 37) % 60, 12 + i % 4 * 5, 10 + i % 4 * 4, PAPEL, 3)
    F.cuerpo(c, 380, 520, 1.55, a, 'barrida')
    F.balon(c, 836, 540, 40, 40)
    _orla(c, 100)
    return 520, 330


@_escena
def _mano_a_mano(c, a, b, n, d):
    _estadio(c, n, fondo='tribuna_noche')
    L._arco(c, 470, 940, 130, 470, 20)
    portero = F.Persona(b.rasgos, F.ropa_de(L.identidad.de(b.club), True), 1, b.nombre, b.club, b.clave)
    _sombra(c, 710, 484, 100)
    F.cuerpo(c, 710, 318, 1.08, portero, GRITA, espejo=True)
    _sombra(c, 240, 588, 140)
    F.cuerpo(c, 240, 372, 1.55, a, 'remate')
    F.balon(c, 470, 536, 44, 25)
    _orla(c, 130)
    return 480, 280


@_escena
def _grito(c, a, b, n, d):
    _escenario(c, 'bengalas', (0, 50), 1.5, .6, .35) or _estadio(c, n)
    _rayos(c, 480, 270, PAPEL, 30, 330, n, .8)
    _aura(c, 480, 260, 380, 130)
    F.busto(c, 480, 250, 1.75, a, boca=1)
    _confeti_cerca(c, n, (a.ropa['uno'], PAPEL))
    return 480, 290


# ════════════════════════════════════════════════════════════ más de entrenador
@_escena
def _dt_firma(c, a, b, n, d):
    uno, dos = _colores(a)
    _oficina(c, (0, 60))
    F.escudo(c, 190, 150, 150, uno, dos, club=a.club)
    _aura(c, 500, 240, 380, 140)
    F.busto(c, 500, 226, 1.5, _dt(d, a, n), boca=0)
    _escritorio(c, 464)
    _hoja(c, 430, 528, 80, 1.15, 7)
    c.tubo([(560, 540), (668, 470)], [7, 7], NOCHE, 4)
    _orla(c, 130)
    return 460, 290


@_escena
def _dt_tunel(c, a, b, n, d):
    _escenario(c, 'tunel', (0, 20), 1.12, .7, .6) or _estadio(c, n)
    _aura(c, 520, 230, 340, 170)
    c.mancha([(450, 570), (590, 570), (740, 640), (300, 640)], (12, 12, 12), 0)
    F.cuerpo(c, 520, 378, 1.62, _dt(d, a, n), 'aleja', de_espaldas=True)
    _orla(c, 150)
    return 520, 260


@_escena
def _dt_mirada(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 90), 1.4, .8, .4) or _estadio(c, n)
    c.mancha([(0, 0), (330, 0), (210, 600), (0, 600)], uno, 0)
    c.mancha([(330, 0), (356, 0), (236, 600), (210, 600)], PAPEL, 6)
    F.escudo(c, 136, 210, 170, uno, dos, club=a.club)
    _aura(c, 610, 260, 400, 130)
    F.busto(c, 600, 242, 1.62, _dt(d, a, n), boca=0)
    _orla(c, 110)
    return 500, 290


# ════════════════════════════════════════════════════════════ más de ascenso, premio, promesa, logro y general
@_escena
def _plaza_llena(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'calle', (), 1.1, .5, .2) or _estadio(c, n, noche=False)
    F.bandera(c, 90, 330, 330, uno, dos, -9)
    F.bandera(c, 640, 320, 350, uno, dos, 8, 1.1)
    with _lejos(c, 215):
        _hinchas(c, 380, uno, dos, n + 2, .95)
    F.cuerpo(c, 480, 330, 1.2, a, 'a_hombros', boca=1)
    _hinchas(c, 520, uno, dos, n, 1.4)
    _confeti(c, n, 60, (uno, dos, PAPEL))
    _confeti_cerca(c, n, (uno, PAPEL))
    return 480, 290


@_escena
def _discurso(c, a, b, n, d):
    _escenario(c, 'gala') or _cielo(c)
    _haz(c, 480, -60, 480, 580, 230, 90)
    _aura(c, 480, 230, 320, 140)
    F.cuerpo(c, 480, 372, 1.45, _traje(a), 'muestra', boca=1)
    c.mancha([(368, 380), (592, 380), (566, 610), (394, 610)], (74, 74, 74), 9)
    c.mancha([(352, 364), (608, 364), (600, 392), (360, 392)], (190, 190, 190), 7)
    F.estrella(c, 480, 480, 50, PAPEL, 6)
    for lado in (-1, 1):
        c.tubo([(480 + lado * 60, 366), (480 + lado * 34, 318)], [5, 4], NOCHE, 3)
        c.elipse(480 + lado * 30, 310, 14, 18, (90, 90, 90), 5)
    F.balon_oro(c, 760, 560, 1.5)
    _orla(c, 120)
    return 500, 270


@_escena
def _con_su_idolo(c, a, b, n, d):
    _escenario(c, 'entrenamiento', (0, 20), 1.1) or _estadio(c, n, noche=False)
    _aura(c, 480, 280, 360, 130)
    _sombra(c, 330, 584, 140)
    _sombra(c, 650, 580, 100)
    F.cuerpo(c, 330, 356, 1.55, F.comparsa(a, n + 3), 'jarra', boca=2)
    F.cuerpo(c, 650, 428, 1.08, a, 'festejo', espejo=True, boca=1)
    F.balon(c, 510, 552, 38, 15)
    _orla(c, 100)
    return 480, 290


@_escena
def _solo_con_la_luz(c, a, b, n, d):
    _escenario(c, 'estadio_vacio', (0, 80), 1.1, .5, .7) or _estadio(c, n)
    _haz(c, 480, -80, 480, 580, 230, 120)
    c.elipse(480, 574, 240, 24, (210, 210, 210))
    _sombra(c, 480, 576, 110)
    F.cuerpo(c, 480, 366, 1.42, a, 'jarra', de_espaldas=True)
    F.balon(c, 610, 556, 36, 15)
    _orla(c, 160)
    return 480, 280


@_escena
def _estatua(c, a, b, n, d):
    _escenario(c, 'calle', (0, 30), 1.15, .5, .3) or _estadio(c, n, noche=False)
    _aura(c, 480, 220, 360, 160)
    piedra = {'uno': (176, 176, 176), 'dos': (140, 140, 140), 'diseno': 'liso', 'pantalon': (150, 150, 150), 'medias': (170, 170, 170),
              'guantes': False, 'traje': False}
    F.cuerpo(c, 480, 306, 1.02, F.Persona(dict(a.rasgos, piel=3, color='cano'), piedra, '', '', a.club), 'puno')
    c.mancha([(330, 470), (630, 470), (650, 640), (310, 640)], (128, 128, 128), 9)
    c.mancha([(310, 446), (650, 446), (650, 476), (310, 476)], (200, 200, 200), 7)
    c.mancha([(366, 500), (594, 500), (594, 580), (366, 580)], (60, 60, 60), 6)
    c.texto((a.nombre or a.club).upper(), 480, 542, 50, PAPEL, 204)
    for x, k in ((150, 1), (806, 2)):
        F.hincha(c, x, 540, 1.4, *_colores(a), n * 5 + k, True, True)
    _orla(c, 110)
    return 480, 290


@_escena
def _balon_en_la_red(c, a, b, n, d):
    _escenario(c, 'tribuna_noche', (0, 60), 1.4, .5, .3) or _estadio(c, n)
    L._arco(c, -160, 1120, -60, 680, 40, (500, 300), .8)
    _aura(c, 500, 290, 260, 150)
    F.balon(c, 500, 296, 120, 24)
    _orla(c, 150)
    return 500, 300


@_escena
def _bufandas(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 30), 1.7, .5, .45) or _estadio(c, n)
    for fila, (y, e) in enumerate(((330, .95), (450, 1.25), (590, 1.6))):
        with _lejos(c, (170, 215, 255)[fila]):
            _hinchas(c, y, uno, dos, n + fila, e, fila == 2)
            for i in range(3):
                F.bufanda(c, 170 + i * 310 + fila * 40 % 90, y - 112 * e, 190 * e, uno, dos)
    _orla(c, 120)
    return 480, 320


# ════════════════════════════════════════════════════════════ se funda un club
@_escena
def _telon(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'gala') or _cielo(c)
    _haz(c, 180, -60, 480, 560, 240, 80)
    _haz(c, 780, -60, 480, 560, 240, 80)
    _aura(c, 480, 280, 380, 200)
    F.escudo(c, 480, 284, 370, uno, dos, club=a.club)
    c.forma([(640, -20, 1), (980, -20, 1), (980, 640, 1), (820, 640, 1), (764, 470), (700, 280), (650, 120)], uno, 9,        # la tela que cae
            lambda: [c.pincel([(690 + i * 74, -20), (740 + i * 66, 260), (850 + i * 40, 640)], 20, dos if i % 2 else NOCHE) for i in range(4)])
    _confeti(c, n, 50, (uno, dos, PAPEL))
    _confeti_cerca(c, n, (uno, PAPEL, 205))
    _orla(c, 100)
    return 480, 280


@_escena
def _corta_la_cinta(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'calle', (), 1.1, .5, .4) or _estadio(c, n, noche=False)
    F.escudo(c, 480, 130, 190, uno, dos, club=a.club)
    for x, k in ((110, 1), (850, 2), (240, 3), (720, 4)):
        F.hincha(c, x, 430, 1.3, uno, dos, n * 3 + k, True)
    _aura(c, 480, 330, 300, 120)
    F.cuerpo(c, 480, 420, 1.24, _jefe(a, n), 'muestra', boca=2)
    c.mancha([(-20, 436), (440, 452), (424, 474), (446, 496), (-20, 480)], uno, 8)
    c.mancha([(980, 436), (520, 452), (536, 474), (514, 496), (980, 480)], uno, 8)
    c.tubo([(480, 420), (452, 500)], [6, 5], PAPEL, 5)                                        # las tijeras
    c.tubo([(480, 420), (508, 500)], [6, 5], PAPEL, 5)
    _confeti(c, n, 50, (uno, dos, PAPEL))
    _orla(c, 90)
    return 480, 300


@_escena
def _acta(c, a, b, n, d):
    uno, dos = _colores(a)
    _oficina(c, (0, 110))
    _haz(c, 480, -60, 480, 560, 330, 90)
    with c.en(480, 300, -3):
        c.mancha([(-236, -250), (246, -250), (246, 262), (-236, 262)], (20, 20, 20), 0)
        c.mancha([(-246, -260), (236, -260), (236, 252), (-246, 252)], PAPEL, 9)
        c.mancha([(-228, -242), (218, -242), (218, -234), (-228, -234)], NOCHE, 0)
        c.texto("ACTA DE FUNDACIÓN", -5, -198, 56, TINTA, 420)
        F.escudo(c, -5, -70, 176, uno, dos, club=a.club)
        c.texto(str(a.club).upper(), -5, 66, 62, TINTA, 430)
        for i in range(3):
            c.linea((-190, 120 + i * 24), (180 - i * 60, 120 + i * 24), 5, (150, 150, 150))
        c.plumas([[(-180, 218), (-140, 186), (-120, 224), (-84, 192), (-30, 214)]], 6)
        F.estrella(c, 160, 196, 46, (176, 0, 32), 6)
    _orla(c, 140)
    return 480, 290


@_escena
def _primera_bandera(c, a, b, n, d):
    uno, dos = _colores(a)
    _escenario(c, 'estadio_vacio', (), 1.1, .5, .5) or _estadio(c, n)
    _aura(c, 520, 230, 420, 170)
    F.bandera(c, 330, 600, 640, uno, dos, 4, 1.9)
    F.escudo(c, 610, 180, 170, uno, dos, club=a.club)
    _hinchas(c, 590, uno, dos, n, 1.25, True)
    _orla(c, 120)
    return 520, 260


@_escena
def _cambio_de_escudo(c, a, b, n, d):
    """Sale un club, entra otro: el nuevo a color y el que se va, en gris y hacia atrás."""
    uno, dos = _colores(a)
    _escenario(c, 'tribuna_noche', (0, 90), 1.3) or _cielo(c)
    if b.club != a.club:
        with _lejos(c, 120):
            F.escudo(c, 210, 300, 210, (150, 150, 150), (84, 84, 84), club=b.club)
    c.mancha([(320, 270), (420, 270), (420, 226), (506, 300), (420, 374), (420, 330), (320, 330)], PAPEL, 8)
    _aura(c, 690, 280, 330, 210)
    _estallido(c, 690, 284, 250, PAPEL, 20, n, 8)
    F.escudo(c, 690, 284, 290, uno, dos, club=a.club)
    _confeti(c, n, 40, (uno, dos, PAPEL))
    _orla(c, 110)
    return 600, 290


# ════════════════════════════════════════════════════════════ cambio de tamaño del club
def _gentio() -> int:
    """Cuánta gente cabe en la casa del club: 1 en la cancha de barrio, 3 en el estadio grande."""
    return {'p': 1, 'm': 2}.get(fondos.talla_actual(), 3)


@_escena
def _antes_y_ahora(c, a, b, n, d):
    """La foto partida: la cancha de antes con cuatro gatos y la de ahora, llena."""
    (uno, dos), gente = _colores(a), _gentio()

    def antes():
        with fondos.estadio('p' if gente < 3 else 'm'):
            _escenario(c, 'tribuna_dia', (235, 120), 1.15, .3, .7) or _cielo(c, (200, 200, 200))
        for i, x in enumerate((60, 176)):
            F.hincha(c, x, 520 + i * 20, 1.25, uno, dos, n + i, False)
        F.escudo(c, 160, 220, 130, uno, dos, club=a.club)

    def ahora():
        _escenario(c, 'bengalas', (), 1.1, .6, .5) or _estadio(c, n)
        _aura(c, 650, 215, 330, 170)
        F.bandera(c, 420, 440, 300, uno, dos, -8)
        F.bandera(c, 880, 440, 320, uno, dos, 8)
        for fila in range(gente):
            y = 560 - (gente - 1 - fila) * 78
            _hinchas(c, y, uno, dos, n + fila, 1.05 + .2 * (fila + 3 - gente))
        _confeti(c, n, 34, (uno, dos, PAPEL))
        F.escudo(c, 650, 205, 300, uno, dos, club=a.club)
    _cielo(c)
    c.mancha([(-20, -20), (372, -20), (272, 620), (-20, 620)], NOCHE, 0, antes)
    c.mancha([(372, -20), (980, -20), (980, 620), (272, 620)], NOCHE, 0, ahora)
    c.mancha([(362, -20), (384, -20), (284, 620), (262, 620)], PAPEL, 7)
    return 560, 270


@_escena
def _izan_el_escudo(c, a, b, n, d):
    """Una grúa sube el escudo nuevo, el grande, a la fachada del estadio."""
    (uno, dos), gente = _colores(a), _gentio()
    if not _escenario(c, 'tribuna_dia', (), 1.1, .5, .4):
        _estadio(c, n, noche=False)
    amarillo = (246, 190, 60)
    c.tubo([(838, 640), (838, 60)], [15, 15], amarillo, 7)
    c.tubo([(330, 74), (930, 74)], [11, 11], amarillo, 7)
    for i in range(7):
        c.linea((824, 120 + i * 74), (852, 156 + i * 74), 5)
    c.linea((838, 14), (360, 66), 6)
    c.linea((838, 14), (922, 66), 6)
    c.linea((480, 82), (480, 130), 8)
    for x in (400, 560):
        c.linea((480, 128), (x, 180), 6)
    _aura(c, 480, 290, 260, 150)
    F.escudo(c, 480, 290, 270, uno, dos, club=a.club)
    c.plumas([[(300, 420), (290, 380), (300, 340)], [(662, 420), (672, 380), (662, 340)]], 7)
    for fila in range(gente):
        _hinchas(c, 584 - (gente - 1 - fila) * 58, uno, dos, n + fila, 1.0 + .18 * (fila + 3 - gente), detras=True)
    return 490, 290


@_escena
def _no_hay_boletas(c, a, b, n, d):
    """La taquilla cerrada por lleno y la fila que no se quiere ir."""
    (uno, dos), gente = _colores(a), _gentio()
    _escenario(c, 'calle', (255, 40), 1.1, .5, .4) or _cielo(c, PAPEL)
    c.caja(520, 90, 400, 520, uno, 9)
    c.mancha([(490, 96), (950, 96), (920, 24), (520, 24)], (40, 40, 40), 8)
    c.texto("TAQUILLA", 720, 62, 66, PAPEL, 330)
    c.caja(566, 142, 308, 208, (52, 52, 52), 8)
    for i in range(6):
        c.linea((590 + i * 52, 146), (590 + i * 52, 346), 5, (150, 150, 150))
    with c.en(720, 244, -7):
        c.caja(-178, -56, 356, 112, PAPEL, 9)
        c.texto("NO HAY BOLETAS", 0, 4, 82, (179, 0, 36), 326)
    c.caja(546, 366, 348, 26, PAPEL, 7)
    F.escudo(c, 720, 484, 130, uno, dos, club=a.club)
    for fila in range(gente):
        y, e = 590 - (gente - 1 - fila) * 74, 1.35 + .1 * fila
        for i in range(4):
            F.hincha(c, 60 + i * 124 + fila % 2 * 40, y, e, uno, dos, n * 7 + fila * 5 + i, True, i % 3 == 2)
    _orla(c, 80)
    return 560, 280


@_escena
def _tribuna_a_oscuras(c, a, b, n, d):
    """El estadio que quedó grande: las luces apagadas, el escudo en el piso y los que todavía van."""
    (uno, dos), gente = _colores(a), _gentio()
    _escenario(c, 'estadio_vacio', (0, 120), 1.1, .5, .5) or _cielo(c, (60, 60, 60))
    _haz(c, 800, -60, 640, 560, 210, 90)
    _sombra(c, 660, 556, 190)
    with c.en(660, 400, 24):
        F.escudo(c, 0, 0, 300, uno, dos, club=a.club)
    c.plumas([[(560, 540), (520, 548), (470, 546)], [(800, 540), (840, 550), (884, 546)]], 6)
    for i, (x, e) in enumerate(((220, 1.8), (70, 1.25), (372, 1.2))[:gente]):
        F.hincha(c, x, 520, e, uno, dos, n + i, False, True)
    for i, (x, y, g) in enumerate(((430, 580, -10), (560, 590, 14), (890, 584, 6))):
        with c.en(x, y, g):
            c.mancha([(-34, -10), (30, -14), (36, 10), (-28, 14)], (206, 206, 206), 4)
    _orla(c, 170)
    return 520, 330


@_escena
def _trasteo(c, a, b, n, d):
    """El club se muda a algo más chico: el camión, las cajas y las copas mal amarradas."""
    uno, dos = _colores(a)
    _escenario(c, 'calle', (0, 70), 1.1, .5, .4) or _cielo(c, (90, 90, 90))
    c.elipse(560, 566, 400, 20, (24, 24, 24))
    F.escudo(c, 520, 170, 210, uno, dos, club=a.club)
    F.copa(c, 372, 262, .8, -12)
    F.copa(c, 660, 262, .7, 10)
    c.caja(270, 214, 62, 60, (206, 176, 112), 6)
    c.linea((262, 262), (520, 60), 6, (230, 230, 230))
    c.linea((520, 60), (740, 262), 6, (230, 230, 230))
    c.caja(250, 260, 500, 230, PAPEL, 10)                                  # el platón y la cabina
    c.texto("TRASTEOS", 500, 352, 110, TINTA, 420)
    c.texto("LA BAJADA", 500, 436, 58, (179, 0, 36), 420)
    c.mancha([(750, 300), (862, 300), (922, 396), (922, 500), (750, 500)], (70, 70, 70), 10)
    c.mancha([(784, 322), (850, 322), (892, 396), (784, 396)], (214, 214, 214), 6)
    c.caja(240, 482, 690, 26, (30, 30, 30))
    for x in (350, 660, 850):
        c.elipse(x, 520, 48, 48, (30, 30, 30), 7)
        c.elipse(x, 520, 20, 20, (190, 190, 190), 5)
    _aura(c, 130, 300, 230, 110)
    _sombra(c, 132, 580, 90)
    F.cuerpo(c, 132, 396, 1.24, a, 'abatido')
    _orla(c, 120)
    return 480, 300
