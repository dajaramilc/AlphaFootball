# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — los edificios nuevos de la ciudad deportiva (residencia, sala de análisis y plaza) y las
especialidades: el añadido que se ve en cada instalación según la rama elegida.
Mismas unidades y mismos tonos que ciudad_dibujo.py.
"""
from __future__ import annotations

import math

from alpha_football.ui import manga as M
from alpha_football.ui.ciudad_dibujo import (AGUA, G1, G2, G3, G4, G5, P, PASTO, PIELES, T, TIERRA, Pluma, _antena, _casa,
                                             _toldo, mezcla)

NARANJA, AMARILLO, VERDE, CIAN, MADERA = (244, 124, 48), (252, 206, 84), (96, 176, 108), (120, 232, 226), (164, 108, 70)


# ════════════════════════════════════════════════════════════ RESIDENCIA

def _chimenea(p: Pluma, x, y, alto=22):
    p.caja(x - 6, y - alto, 12, alto, G3, 2)
    p.caja(x - 8, y - alto - 4, 16, 5, G5, 1.6)
    p.vivos.append(('humo', x, y - alto - 6))


def _mesa(p: Pluma, x, b, gente=2):
    p.caja(x - 20, b - 14, 40, 4, MADERA, 1.6)
    for s in (-14, 14):
        p.linea((x + s, b - 10), (x + s, b), 2.4)
    for i in range(gente):
        p.monito(x - 10 + i * 20, b - 6, .9, p.uno if i % 2 == 0 else p.dos)
        p.elipse(x - 10 + i * 20, b - 14, 4, 1.8, P, 1)


def _residencia_1(p: Pluma, cx, b):
    p.poli([(cx - 86, b - 4), (cx - 40, b - 72), (cx + 8, b - 4)], VERDE, 2.6)
    p.poli([(cx - 40, b - 72), (cx + 8, b - 4), (cx + 34, b - 16), (cx - 12, b - 80)], mezcla(VERDE, T, .3), 2.6)
    p.poli([(cx - 52, b - 4), (cx - 40, b - 40), (cx - 28, b - 4)], G5, 2)
    p.linea((cx + 44, b - 2), (cx + 58, b - 40), 3)                       # la olla comunitaria
    p.linea((cx + 82, b - 2), (cx + 68, b - 40), 3)
    p.linea((cx + 52, b - 38), (cx + 74, b - 38), 3)
    p.elipse(cx + 63, b - 22, 15, 11, (84, 84, 96), 2.4)
    p.poli([(cx + 54, b - 2), (cx + 58, b - 12), (cx + 63, b - 5), (cx + 68, b - 12), (cx + 73, b - 2)], NARANJA, 1.4)
    p.vivos.append(('humo', cx + 63, b - 36))
    p.linea((cx - 92, b - 58), (cx - 92, b - 2), 2.4)
    p.monito(cx + 32, b - 2, 1.25, p.uno)


def _residencia_2(p: Pluma, cx, b):
    _casa(p, cx - 78, b - 4, 100, 70, 32)
    for x in (-70, -10):
        p.ventana(cx + x, b - 60, 24, 22)
    _chimenea(p, cx - 2, b - 84, 24)
    p.poli([(cx + 28, b - 52), (cx + 96, b - 42), (cx + 96, b - 36), (cx + 28, b - 46)], G5, 2)
    p.linea((cx + 92, b - 38), (cx + 92, b - 2), 3)
    _mesa(p, cx + 60, b - 4)


def _residencia_3(p: Pluma, cx, b):
    x, w = cx - 90, 120
    p.caja(x, b - 100, w, 98, G1, 2.6)
    p.poli([(x - 8, b - 100), (x + 12, b - 124), (x + w - 4, b - 124), (x + w + 18, b - 100)], G5, 2.6)
    _chimenea(p, x + w - 22, b - 120, 18)
    for f in range(2):
        for i in range(4):
            if f == 0 or i != 1:
                p.ventana(x + 9 + i * 28, b - 90 + f * 42, 19, 24)
                p.caja(x + 7 + i * 28, b - 65 + f * 42, 23, 5, VERDE, 1.2)
    p.caja(x + 34, b - 42, 24, 40, G5)
    p.caja(cx + 42, b - 48, 52, 46, P, 2.4)                               # el comedor
    p.luz(cx + 46, b - 44, 44, 26)
    p.caja(cx + 46, b - 44, 44, 26, (255, 232, 170), 1.6)
    for i in range(3):
        p.elipse(cx + 54 + i * 14, b - 26, 4, 4, PIELES[i], 1.2)
    _toldo(p, cx + 38, cx + 94, b - 60, 10)
    p.letrero("COMEDOR", cx - 30, b - 138, 84, 20, G5, P)


def _residencia_4(p: Pluma, cx, b):
    x, w = cx - 92, 160
    p.caja(x, b - 120, w, 118, G1, 2.6)
    p.caja(x - 5, b - 130, w + 10, 12, G5)
    for f in range(3):
        for i in range(5):
            if f < 2 or i in (0, 4):
                p.ventana(x + 10 + i * 30, b - 112 + f * 36, 20, 22)
                p.linea((x + 7 + i * 30, b - 86 + f * 36), (x + 33 + i * 30, b - 86 + f * 36), 3, p.uno)
    p.caja(cx - 46, b - 42, 68, 40, P, 2.2)
    p.luz(cx - 40, b - 36, 56, 32)
    p.caja(cx - 40, b - 36, 56, 32, (255, 232, 170), 1.4)
    p.monito(cx - 24, b - 4, .95, p.uno)
    p.monito(cx + 2, b - 4, .95, p.dos)
    _toldo(p, cx - 50, cx + 24, b - 52, 10)
    _chimenea(p, x + 8, b - 130, 14)
    p.letrero("HOTEL DEL CLUB", cx - 2, b - 146, 128, 20, G5, AMARILLO)
    p.bandera(x + w - 6, b - 130, 26)


def _residencia_5(p: Pluma, cx, b):
    p.caja(cx - 96, b - 96, 60, 94, G2, 2.6)
    p.caja(cx - 44, b - 134, 92, 132, G1, 2.6)
    p.poli([(cx - 54, b - 134), (cx - 34, b - 154), (cx + 44, b - 154), (cx + 62, b - 134)], G5, 2.6)
    p.caja(cx - 101, b - 106, 66, 11, G5, 2)
    for f in range(4):
        for i in range(3):
            p.ventana(cx - 36 + i * 28, b - 126 + f * 26, 18, 17)
        if f < 3:
            for i in range(2):
                p.ventana(cx - 88 + i * 26, b - 88 + f * 27, 18, 18)
    p.caja(cx - 14, b - 26, 32, 24, G5)
    p.luz(cx - 12, b - 24, 28, 20)
    p.poli([(cx - 24, b - 26), (cx + 28, b - 26), (cx + 22, b - 36), (cx - 18, b - 36)], p.uno, 2)
    p.escudo(cx + 4, b - 145, 16)
    p.poli([(cx + 54, b - 2), (cx + 98, b - 2), (cx + 96, b - 20), (cx + 56, b - 20)], AGUA, 2.2)      # la piscina
    p.linea((cx + 60, b - 10), (cx + 92, b - 10), 1.6, P)
    p.linea((cx + 84, b - 20), (cx + 84, b - 54), 2.4)
    p.poli([(cx + 66, b - 50), (cx + 84, b - 68), (cx + 100, b - 50)], AMARILLO, 2)
    _chimenea(p, cx + 30, b - 152, 12)
    p.bandera(cx - 92, b - 106, 28)


# ════════════════════════════════════════════════════════════ SALA DE ANÁLISIS

def _pantallita(p: Pluma, x, y, w, h, cual=0):
    p.caja(x, y, w, h, (28, 44, 74), 1.8)
    p.luz(x + 1, y + 1, w - 2, h - 2)
    if cual % 3 == 0:                                                      # una cancha con flechas
        p.poli([(x + 4, y + 4), (x + w - 4, y + 4), (x + w - 4, y + h - 4), (x + 4, y + h - 4)], None, 1, CIAN)
        p.linea((x + w * .3, y + h * .7), (x + w * .7, y + h * .3), 1.6, AMARILLO)
    elif cual % 3 == 1:                                                    # barras
        for i in range(4):
            a = h * (.25 + .15 * ((i * 7 + cual) % 4))
            p.caja(x + 4 + i * (w - 8) / 4, y + h - 3 - a, (w - 8) / 5, a, CIAN if i % 2 else AMARILLO, 0)
    else:                                                                  # una curva
        p.trazo([(x + 3 + i * (w - 6) / 5, y + h * (.7 - .4 * ((i * 3) % 5) / 5)) for i in range(6)], 1.6, CIAN)
    p.encender(x, y, w, h)


def _analisis_1(p: Pluma, cx, b):
    p.caja(cx - 46, b - 36, 92, 6, MADERA)
    for x in (cx - 40, cx + 40):
        p.linea((x, b - 30), (x, b - 2), 3)
    p.caja(cx - 28, b - 78, 56, 42, (176, 120, 78), 2.6)                   # el televisor de la tía
    p.caja(cx - 22, b - 72, 34, 30, CIAN, 2)
    p.luz(cx - 21, b - 71, 32, 28)
    p.elipse(cx + 20, b - 64, 3, 3, P, 1.4)
    p.elipse(cx + 20, b - 54, 3, 3, P, 1.4)
    p.linea((cx - 4, b - 78), (cx - 20, b - 104), 2.4)
    p.linea((cx + 4, b - 78), (cx + 22, b - 102), 2.4)
    p.linea((cx + 46, b - 34), (cx + 76, b - 4), 1.4)                      # el cable pelado
    p.caja(cx - 76, b - 18, 22, 16, NARANJA, 2)
    p.monito(cx - 64, b - 16, 1.25, p.uno)
    p.poli([(cx - 66, b - 112), (cx + 8, b - 132), (cx + 72, b - 108), (cx + 6, b - 118)], G3, 2.4)
    p.linea((cx - 64, b - 110), (cx - 64, b - 62), 2.4)
    p.linea((cx + 68, b - 108), (cx + 68, b - 4), 2.4)


def _analisis_2(p: Pluma, cx, b):
    p.caja(cx - 64, b - 76, 124, 72, G1, 2.6)
    p.caja(cx - 69, b - 86, 134, 11, G5)
    for i in range(2):
        _pantallita(p, cx - 54 + i * 40, b - 66, 34, 26, i)
    p.caja(cx + 30, b - 48, 22, 44, G5)
    p.caja(cx - 54, b - 32, 74, 6, p.uno, 1.2)
    _antena(p, cx - 44, b - 88, 40)
    p.letrero("VIDEOS", cx + 14, b - 100, 70, 20, G5, CIAN)


def _analisis_3(p: Pluma, cx, b):
    x, w = cx - 74, 142
    p.caja(x, b - 100, w, 98, G1, 2.6)
    p.caja(x - 4, b - 110, w + 8, 12, G5)
    p.caja(x + 8, b - 90, 92, 48, (42, 104, 84), 2.4)                      # la pizarra
    for i, (px, py) in enumerate(((22, 78), (40, 60), (62, 72), (80, 56))):
        if i % 2:
            p.elipse(x + px, b - py, 4, 4, None, 1.6)
        else:
            p.linea((x + px - 4, b - py - 4), (x + px + 4, b - py + 4), 1.8, P)
            p.linea((x + px + 4, b - py - 4), (x + px - 4, b - py + 4), 1.8, P)
    p.trazo([(x + 26, b - 76), (x + 50, b - 82), (x + 74, b - 62)], 2, AMARILLO)
    p.encender(x + 8, b - 90, 92, 48)
    _pantallita(p, x + 108, b - 88, 28, 22, 1)
    _pantallita(p, x + 108, b - 62, 28, 22, 2)
    p.caja(x + 44, b - 36, 28, 34, G5)
    p.caja(x + 82, b - 32, 54, 6, p.uno, 1.2)
    p.letrero("ANÁLISIS", cx - 10, b - 126, 92, 20, G5, CIAN)


def _analisis_4(p: Pluma, cx, b):
    p.caja(cx - 66, b - 142, 122, 140, G1, 2.6)
    p.caja(cx - 71, b - 152, 132, 12, G5)
    for f in range(3):
        for i in range(3):
            _pantallita(p, cx - 58 + i * 38, b - 134 + f * 32, 32, 25, f * 3 + i)
    p.caja(cx - 66, b - 36, 122, 6, p.uno, 1.2)
    p.caja(cx - 18, b - 30, 28, 28, G5)
    p.luz(cx - 15, b - 28, 22, 24)
    _antena(p, cx + 34, b - 154, 38)
    p.elipse(cx - 34, b - 160, 14, 12, P, 2.4)                             # la bola del radar
    p.linea((cx - 47, b - 160), (cx - 21, b - 160), 1.4, G4)


def _analisis_5(p: Pluma, cx, b):
    p.poli([(cx - 74, b - 2), (cx - 66, b - 46), (cx + 58, b - 46), (cx + 68, b - 2)], G2, 2.6)
    for i in range(4):
        _pantallita(p, cx - 60 + i * 30, b - 38, 24, 22, i)
    cerebro = [(cx + math.cos(a * math.pi / 14) * (62 + 6 * (a % 2)) - 4, b - 104 - math.sin(a * math.pi / 14) * (54 + 5 * (a % 2)))
               for a in range(28)]
    p.poli(cerebro, (244, 160, 178), 3)                                    # el cerebro del club
    p.trazo([(cx - 4, b - 160), (cx - 10, b - 138), (cx, b - 116), (cx - 8, b - 92), (cx - 2, b - 52)], 2.6, (176, 84, 116))
    for s in (-1, 1):
        for (ax, ay), (bx, by), (ex, ey) in (((18, 146), (40, 138), (34, 120)), ((14, 112), (34, 104), (50, 112)),
                                             ((20, 88), (40, 84), (46, 68))):
            p.trazo([(cx - 4 + s * ax, b - ay), (cx - 4 + s * bx, b - by), (cx - 4 + s * ex, b - ey)], 2.4, (176, 84, 116))
    for x, y in ((-44, 126), (32, 130), (-34, 82), (42, 92), (-6, 104)):
        p.elipse(cx + x, b - y, 5, 5, CIAN, 1.6)
        p.encender(cx + x - 5, b - y - 5, 10, 10)
        p.vivos.append(('chispa', cx + x, b - y))
    _antena(p, cx - 4, b - 160, 30)
    p.escudo(cx - 4, b - 58, 20)


# ════════════════════════════════════════════════════════════ PLAZA DEL HINCHA

def _piso(p: Pluma, cx, b, abajo, arriba, alto):
    p.poli([(cx - abajo, b), (cx + abajo, b), (cx + arriba, b - alto), (cx - arriba, b - alto)], G1, 2.4)
    for i in range(1, 8):
        f = -1 + i / 4
        p.linea((cx + abajo * f, b - 1), (cx + arriba * f, b - alto + 1), 1.2, G2)
    for i in range(1, 4):
        q = i / 4
        an = abajo + (arriba - abajo) * q
        p.linea((cx - an, b - alto * q), (cx + an, b - alto * q), 1.2, G2)


def _carrito(p: Pluma, x, b, techo=NARANJA):
    p.caja(x - 20, b - 28, 40, 20, AMARILLO, 2)
    for s in (-12, 12):
        p.elipse(x + s, b - 6, 6, 6, P, 2)
    p.linea((x - 17, b - 28), (x - 17, b - 52), 2)
    p.linea((x + 17, b - 28), (x + 17, b - 52), 2)
    p.poli([(x - 26, b - 50), (x, b - 64), (x + 26, b - 50)], techo, 2)
    for i in (-10, 0, 10):
        p.elipse(x + i, b - 30, 4, 3, (224, 150, 60), 1.2)
    p.vivos.append(('humo', x + 6, b - 34))


def _farol(p: Pluma, x, b, alto=52):
    p.linea((x, b), (x, b - alto), 2.6)
    p.elipse(x, b - alto - 5, 6, 6, (255, 238, 178), 2)
    p.luz(x - 6, b - alto - 11, 12, 12)


def _banca(p: Pluma, x, b):
    p.caja(x - 16, b - 10, 32, 4, MADERA, 1.6)
    p.caja(x - 16, b - 19, 32, 4, MADERA, 1.6)
    for s in (-12, 12):
        p.linea((x + s, b - 6), (x + s, b), 2)


def _jardinera(p: Pluma, x, b, w=34):
    p.caja(x - w / 2, b - 8, w, 8, G3, 1.6)
    for i in range(int(w // 8)):
        p.elipse(x - w / 2 + 6 + i * 8, b - 11, 5, 5, PASTO, 1.2)
        p.elipse(x - w / 2 + 6 + i * 8, b - 14, 2.2, 2.2, (p.uno, AMARILLO, (240, 96, 110))[i % 3], 0)


def _plaza_1(p: Pluma, cx, b):
    pts = [(cx - 116, b - 4), (cx + 110, b), (cx + 92, b - 44), (cx - 98, b - 48)]
    p.poli(pts, TIERRA, 2.4)
    _carrito(p, cx - 30, b - 16)
    p.monito(cx + 14, b - 14, 1.3, p.uno)
    p.monito(cx + 34, b - 18, 1.25, p.dos)
    p.arbol(cx + 84, b - 22, 1.5)
    p.caja(cx - 98, b - 26, 26, 14, NARANJA, 2)
    p.linea((cx - 108, b - 44), (cx - 108, b - 96), 3)                     # el cartel de la esquina
    p.caja(cx - 128, b - 104, 44, 20, p.uno, 2)


def _plaza_2(p: Pluma, cx, b):
    p.poli([(cx - 134, b), (cx + 134, b), (cx + 112, b - 56), (cx - 112, b - 56)], PASTO, 2.4)
    p.poli([(cx - 26, b), (cx + 26, b), (cx + 14, b - 56), (cx - 14, b - 56)], G1, 1.6)
    p.poli([(cx - 126, b - 20), (cx + 126, b - 20), (cx + 120, b - 34), (cx - 120, b - 34)], G1, 1.6)
    for x, y, k in ((-96, 40, 1.5), (96, 40, 1.5), (-52, 48, 1.1), (54, 48, 1.1)):
        p.arbol(cx + x, b - y, k)
    _banca(p, cx - 66, b - 4)
    _banca(p, cx + 66, b - 4)
    _farol(p, cx - 34, b - 6)
    _farol(p, cx + 34, b - 6)
    p.monito(cx - 66, b - 8, 1.1, p.uno)


def _plaza_3(p: Pluma, cx, b):
    _piso(p, cx, b, 142, 116, 60)
    p.caja(cx - 58, b - 58, 116, 18, G5, 2.4)                              # la tarima
    p.caja(cx - 58, b - 104, 116, 46, mezcla(p.uno, T, .25), 2)
    for s in (-1, 1):
        p.linea((cx + s * 60, b - 42), (cx + s * 60, b - 116), 4)
        p.caja(cx + s * 60 - 10, b - 74, 20, 26, (48, 48, 60), 2)
        p.elipse(cx + s * 60, b - 60, 5.5, 5.5, G3, 1.4)
    p.linea((cx - 64, b - 116), (cx + 64, b - 116), 5)
    for i in range(5):
        p.elipse(cx - 44 + i * 22, b - 111, 4.5, 4.5, (AMARILLO, (240, 96, 110), CIAN)[i % 3], 1.4)
        p.encender(cx - 49 + i * 22, b - 116, 10, 10)
    p.escudo(cx, b - 84, 26)
    p.vivos.append(('banda', cx, b - 58))
    for x in (-116, 116):
        _farol(p, cx + x, b - 14)
        _jardinera(p, cx + x * .86, b - 2)


def _plaza_4(p: Pluma, cx, b):
    _piso(p, cx, b, 148, 124, 66)
    for s in (-1, 1):                                                      # dos locales con toldo
        x = cx + s * 92 - 34
        p.caja(x, b - 98, 66, 44, G2, 2.6)
        p.caja(x + 8, b - 78, 30, 22, (255, 232, 170), 1.6)
        p.luz(x + 9, b - 77, 28, 20)
        p.caja(x + 44, b - 80, 14, 26, G5)
        _toldo(p, x - 2, x + 64, b - 92, 9)
    p.poli([(cx - 40, b - 56), (cx - 40, b - 108), (cx - 26, b - 124), (cx + 26, b - 124), (cx + 40, b - 108), (cx + 40, b - 56),
            (cx + 26, b - 56), (cx + 26, b - 102), (cx - 26, b - 102), (cx - 26, b - 56)], p.uno, 2.6)      # el arco
    p.escudo(cx, b - 113, 20)
    for i in range(-4, 5):
        p.linea((cx - 124 + (i + 4) * 31, b - 104 - (i % 2) * 5), (cx - 93 + (i + 4) * 31, b - 104 - ((i + 1) % 2) * 5), 1.4)
        p.poli([(cx + i * 27 - 5, b - 103), (cx + i * 27 + 5, b - 103), (cx + i * 27, b - 92)], (AMARILLO, p.uno, p.dos)[i % 3], 1.2)
    _banca(p, cx - 104, b - 6)
    _banca(p, cx + 104, b - 6)
    _jardinera(p, cx - 52, b - 2)
    _jardinera(p, cx + 52, b - 2)
    _farol(p, cx - 136, b - 10, 60)
    _farol(p, cx + 136, b - 10, 60)


def _plaza_5(p: Pluma, cx, b):
    _piso(p, cx, b, 150, 128, 74)
    for s in (-1, 1):                                                      # columnata a los lados
        for i in range(4):
            x = cx + s * (72 + i * 18)
            p.caja(x - 4, b - 112, 8, 48, P, 1.8)
        p.caja(cx + s * 99 - 36, b - 122, 72, 12, G5, 2.2)
        p.bandera(cx + s * 128, b - 122, 24)
        p.bandera(cx + s * 72, b - 122, 24)
    p.elipse(cx, b - 28, 54, 17, G3, 2.6)                                  # la fuente
    p.elipse(cx, b - 31, 47, 13, AGUA, 1.8)
    p.caja(cx - 6, b - 72, 12, 40, P, 2)
    p.elipse(cx, b - 60, 26, 7, P, 2.2)
    p.elipse(cx, b - 62, 21, 4.5, AGUA, 1.2)
    p.elipse(cx, b - 88, 16, 16, P, 2.6)                                   # y el balón de piedra
    p.poli([(cx, b - 95), (cx + 7, b - 90), (cx + 4, b - 82), (cx - 4, b - 82), (cx - 7, b - 90)], T, 0)
    p.vivos.append(('fuente', cx, b - 62))
    for x in (-126, 126):
        _farol(p, cx + x, b - 6, 58)
        _jardinera(p, cx + x * .72, b - 2, 42)


DIBUJOS = {
    'residencia': (_residencia_1, _residencia_2, _residencia_3, _residencia_4, _residencia_5),
    'analisis': (_analisis_1, _analisis_2, _analisis_3, _analisis_4, _analisis_5),
    'plaza': (_plaza_1, _plaza_2, _plaza_3, _plaza_4, _plaza_5),
}


# ════════════════════════════════════════════════════════════ ESPECIALIDADES (x, b = el pie del añadido; f = su tamaño)

def _palcos(p, x, b, f):
    p.caja(x - 26 * f, b - 40 * f, 52 * f, 38 * f, (150, 40, 62), 2.2)
    p.caja(x - 21 * f, b - 34 * f, 42 * f, 18 * f, (255, 232, 170), 1.6)
    p.luz(x - 20 * f, b - 33 * f, 40 * f, 16 * f)
    p.caja(x - 29 * f, b - 45 * f, 58 * f, 7 * f, AMARILLO, 1.8)
    p.poli([(x - 9 * f, b - 14 * f), (x + 9 * f, b - 14 * f), (x + 14 * f, b), (x - 14 * f, b)], (214, 48, 66), 1.6)
    for s in (-1, 1):
        p.elipse(x + s * 10 * f, b - 23 * f, 4 * f, 4 * f, PIELES[s], 1.2)


def _bombo(p, x, b, f):
    for s, c in ((-1, p.uno), (1, p.dos)):
        p.linea((x + s * 18 * f, b), (x + s * 24 * f, b - 52 * f), 2.4)
        p.poli([(x + s * 24 * f, b - 52 * f), (x + s * 50 * f, b - 46 * f), (x + s * 48 * f, b - 28 * f), (x + s * 22 * f, b - 34 * f)],
               c, 1.8)
    p.elipse(x, b - 18 * f, 20 * f, 18 * f, p.uno, 2.6)
    p.elipse(x, b - 18 * f, 14 * f, 12.5 * f, P, 1.8)
    p.linea((x + 12 * f, b - 36 * f), (x + 4 * f, b - 20 * f), 3, MADERA)


def _dianas(p, x, b, f):
    p.caja(x - 24 * f, b - 44 * f, 48 * f, 42 * f, P, 2.4)
    for dx, dy, c in ((-11, 31, NARANJA), (11, 31, (82, 142, 212)), (0, 14, (232, 74, 82))):
        p.elipse(x + dx * f, b - dy * f, 8 * f, 8 * f, c, 1.8)
        p.elipse(x + dx * f, b - dy * f, 3 * f, 3 * f, P, 0)


def _arena(p, x, b, f):
    p.poli([(x - 34 * f, b), (x + 34 * f, b), (x + 26 * f, b - 18 * f), (x - 26 * f, b - 18 * f)], (240, 208, 134), 2.2)
    for i in range(3):
        a = x + (-18 + i * 18) * f
        p.trazo([(a - 6 * f, b - 6 * f), (a - 6 * f, b - 24 * f), (a + 6 * f, b - 24 * f), (a + 6 * f, b - 6 * f)], 2.4, NARANJA)


def _invernadero(p, x, b, f):
    p.poli([(x - 28 * f, b), (x - 28 * f, b - 24 * f), (x, b - 44 * f), (x + 28 * f, b - 24 * f), (x + 28 * f, b)], (198, 236, 214), 2.4)
    p.luz(x - 24 * f, b - 22 * f, 48 * f, 20 * f)
    for i in (-16, 0, 16):
        p.linea((x + i * f, b - 2), (x + i * f, b - 14 * f), 2, (60, 124, 70))
        p.elipse(x + i * f, b - 18 * f, 5 * f, 5 * f, P if i else p.uno, 1.6)
    p.linea((x, b - 44 * f), (x, b - 28 * f), 1.4)


def _vitrina(p, x, b, f):
    p.caja(x - 20 * f, b - 8 * f, 40 * f, 8 * f, MADERA, 1.8)
    p.caja(x - 17 * f, b - 46 * f, 34 * f, 38 * f, (206, 236, 246), 2.2)
    p.luz(x - 15 * f, b - 44 * f, 30 * f, 34 * f)
    p.poli([(x - 9 * f, b - 36 * f), (x + 9 * f, b - 36 * f), (x + 5 * f, b - 20 * f), (x - 5 * f, b - 20 * f)], AMARILLO, 1.8)
    p.linea((x, b - 20 * f), (x, b - 13 * f), 3)
    p.poli([(x - 4 * f, b - 50 * f), (x, b - 62 * f), (x + 4 * f, b - 50 * f)], AMARILLO, 1.4)


def _piscina(p, x, b, f):
    p.poli([(x - 36 * f, b), (x + 36 * f, b), (x + 28 * f, b - 22 * f), (x - 28 * f, b - 22 * f)], AGUA, 2.4)
    for i in range(2):
        p.trazo([(x + (-24 + k * 8) * f, b - (6 + i * 8 + (k % 2) * 2) * f) for k in range(7)], 1.4, P)
    p.elipse(x + 8 * f, b - 11 * f, 9 * f, 5 * f, (244, 96, 110), 2)
    p.elipse(x + 8 * f, b - 14 * f, 4 * f, 4 * f, PIELES[0], 1.4)


def _probeta(p, x, b, f):
    p.poli([(x - 6 * f, b - 46 * f), (x + 6 * f, b - 46 * f), (x + 6 * f, b - 30 * f), (x + 22 * f, b), (x - 22 * f, b), (x - 6 * f, b - 30 * f)],
           (226, 246, 250), 2.4)
    p.poli([(x - 11 * f, b - 18 * f), (x + 11 * f, b - 18 * f), (x + 20 * f, b - 2), (x - 20 * f, b - 2)], (120, 214, 120), 0)
    for dx, dy, r in ((-5, 9, 3), (5, 13, 2), (2, 26, 2)):
        p.elipse(x + dx * f, b - dy * f, r * f, r * f, P, 1)
    p.caja(x - 9 * f, b - 51 * f, 18 * f, 5 * f, NARANJA, 1.6)


def _pesota(p, x, b, f):
    p.linea((x - 26 * f, b - 18 * f), (x + 26 * f, b - 18 * f), 5)
    for s in (-1, 1):
        p.elipse(x + s * 22 * f, b - 18 * f, 9 * f, 18 * f, (72, 74, 92), 2.6)
        p.elipse(x + s * 20 * f, b - 20 * f, 5 * f, 11 * f, (232, 74, 82), 1.6)


def _iglu(p, x, b, f):
    pts = [(x - 28 * f, b)] + [(x - 28 * f * math.cos(i * math.pi / 10), b - 34 * f * math.sin(i * math.pi / 10)) for i in range(1, 10)] + [(x + 28 * f, b)]
    p.poli(pts, (206, 238, 250), 2.6)
    for y, w in ((11, 26), (22, 21)):
        p.linea((x - w * f, b - y * f), (x + w * f, b - y * f), 1.4, (126, 180, 212))
    p.poli([(x - 9 * f, b), (x - 8 * f, b - 14 * f), (x, b - 19 * f), (x + 8 * f, b - 14 * f), (x + 9 * f, b)], (58, 96, 140), 2)
    p.vivos.append(('humo', x, b - 36 * f))


def _bustos(p, x, b, f):
    for dx, c in ((-16, AMARILLO), (16, G3)):
        a = x + dx * f
        p.caja(a - 8 * f, b - 18 * f, 16 * f, 18 * f, P, 1.8)
        p.poli([(a - 10 * f, b - 18 * f), (a + 10 * f, b - 18 * f), (a + 6 * f, b - 28 * f), (a - 6 * f, b - 28 * f)], c, 1.8)
        p.elipse(a, b - 35 * f, 7 * f, 8 * f, c, 1.8)


def _tendedero(p, x, b, f):
    p.linea((x - 34 * f, b), (x - 34 * f, b - 44 * f), 3, MADERA)
    p.linea((x + 34 * f, b), (x + 34 * f, b - 44 * f), 3, MADERA)
    p.linea((x - 34 * f, b - 42 * f), (x + 34 * f, b - 42 * f), 1.6)
    for i in (-20, 0, 20):
        p.camiseta(x + i * f, b - 32 * f, .85 * f)


def _halcon(p, x, b, f):
    p.linea((x, b), (x, b - 26 * f), 4, MADERA)
    p.linea((x - 14 * f, b - 26 * f), (x + 14 * f, b - 26 * f), 4, MADERA)
    p.poli([(x - 9 * f, b - 27 * f), (x - 11 * f, b - 46 * f), (x, b - 56 * f), (x + 10 * f, b - 46 * f), (x + 6 * f, b - 27 * f)], (150, 96, 58), 2.4)
    p.elipse(x + 1 * f, b - 55 * f, 8 * f, 8 * f, P, 2.2)
    p.poli([(x + 7 * f, b - 57 * f), (x + 17 * f, b - 52 * f), (x + 7 * f, b - 50 * f)], AMARILLO, 1.6)
    p.elipse(x + 3 * f, b - 57 * f, 2 * f, 2 * f, T, 0)


def _espia(p, x, b, f):
    for dx, dy, r in ((-14, 12, 13), (12, 12, 14), (0, 22, 15)):
        p.elipse(x + dx * f, b - dy * f, (r + 1.6) * f, (r + 1.6) * f, T, 0)
    for dx, dy, r in ((-14, 12, 13), (12, 12, 14), (0, 22, 15)):
        p.elipse(x + dx * f, b - dy * f, r * f, r * f, p.hoja, 0)
    for s in (-1, 1):                                                      # dos ojos y sus binóculos
        p.elipse(x + s * 6 * f, b - 22 * f, 6 * f, 6 * f, (48, 50, 66), 2)
        p.elipse(x + s * 6 * f, b - 22 * f, 3 * f, 3 * f, CIAN, 0)


def _olla(p, x, b, f):
    p.elipse(x, b - 14 * f, 22 * f, 15 * f, (206, 74, 66), 2.6)
    p.elipse(x, b - 25 * f, 20 * f, 5 * f, (250, 214, 120), 2)
    for s in (-1, 1):
        p.elipse(x + s * 24 * f, b - 18 * f, 5 * f, 4 * f, (206, 74, 66), 2)
    p.linea((x + 6 * f, b - 26 * f), (x + 18 * f, b - 46 * f), 3.4, MADERA)
    p.vivos.append(('humo', x - 4 * f, b - 30 * f))


def _hamaca(p, x, b, f):
    for s in (-1, 1):
        p.linea((x + s * 30 * f, b), (x + s * 34 * f, b - 40 * f), 3.4, MADERA)
    curva = [(x + (-32 + i * 8) * f, b - (34 - math.sin(i * math.pi / 8) * 22) * f) for i in range(9)]
    p.poli(curva + [(a, y - 7 * f) for a, y in reversed(curva[1:-1])], p.uno, 2.2)
    p.elipse(x - 12 * f, b - 24 * f, 5 * f, 5 * f, PIELES[1], 1.6)
    p.vivos.append(('zzz', x - 8 * f, b - 34 * f))


def _pizarra(p, x, b, f):
    for s in (-1, 1):
        p.linea((x + s * 18 * f, b), (x + s * 14 * f, b - 14 * f), 3, MADERA)
    p.caja(x - 26 * f, b - 50 * f, 52 * f, 37 * f, (42, 104, 84), 2.6)
    p.trazo([(x - 16 * f, b - 22 * f), (x - 6 * f, b - 40 * f), (x + 6 * f, b - 26 * f), (x + 17 * f, b - 42 * f)], 2.2, AMARILLO)
    p.elipse(x - 16 * f, b - 22 * f, 3 * f, 3 * f, P, 0)


def _servidores(p, x, b, f):
    for i in (-1, 0, 1):
        a = x + i * 17 * f
        p.caja(a - 7.5 * f, b - 48 * f, 15 * f, 47 * f, (48, 54, 88), 2.2)
        for j in range(5):
            p.caja(a - 5 * f, b - (43 - j * 8) * f, 10 * f, 4 * f, (CIAN, (120, 232, 130), AMARILLO)[(i + j) % 3], 0)
            p.luz(a - 5 * f, b - (43 - j * 8) * f, 10 * f, 4 * f)


def _comidas(p, x, b, f):
    _carrito(p, x - 14 * f, b, (232, 74, 82))
    p.poli([(x + 14 * f, b - 30 * f), (x + 30 * f, b - 46 * f), (x + 46 * f, b - 30 * f)], (84, 170, 110), 2)
    p.linea((x + 30 * f, b - 30 * f), (x + 30 * f, b), 2.4)
    p.caja(x + 18 * f, b - 14 * f, 24 * f, 4, MADERA, 1.6)


def _murga(p, x, b, f):
    for i, c in enumerate((p.uno, AMARILLO, p.dos)):
        a = x + (-24 + i * 24) * f
        p.monito(a, b - 2, 1.15 * f, c)
        p.elipse(a + 5 * f, b - 13 * f, 7 * f, 6 * f, ((232, 74, 82), P, (82, 142, 212))[i], 1.8)
    p.vivos.append(('notas', x, b - 34 * f))


_RAMAS = {'estadio': (_palcos, _bombo), 'entrenamiento': (_dianas, _arena), 'academia': (_invernadero, _vitrina),
          'clinica': (_piscina, _probeta), 'gimnasio': (_pesota, _iglu), 'tienda': (_bustos, _tendedero),
          'ojeadores': (_halcon, _espia), 'residencia': (_olla, _hamaca), 'analisis': (_pizarra, _servidores),
          'plaza': (_comidas, _murga)}
# dónde se paran 'a' y 'b' (del centro) y a qué tamaño
_PUESTO = {'estadio': (-196, 196, 1.25), 'entrenamiento': (-128, 122, 1.0), 'plaza': (-88, 88, 1.0)}


def especialidad(p: Pluma, k: str, letra: str, cx: float, b: float, doble: bool) -> None:
    """El añadido de una rama; elegida dos veces, se ve más grande y con estrella."""
    izq, der, f = _PUESTO.get(k, (-66, 70, .86))
    x = cx + (izq if letra == 'a' else der)
    f *= 1.25 if doble else 1.0
    _RAMAS[k]['ab'.index(letra)](p, x, b + 3, f)
    if doble:
        y, r = b - 66 * f, 8
        p.poli([(x + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5), y - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5))
                for i in range(10)], AMARILLO, 1.8)
