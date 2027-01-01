# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS JUGADAS COMO LAS CUENTA EL RELATO
Una jugada son dos tiempos, igual que su frase: el arranque («tira una pared…») y el desenlace («…y se estrella en el palo»).
Aquí están los dos repertorios y quién escoge según el texto. Las normales pasan de un tiempo al otro con un barrido de tinta;
las importantes parten la viñeta en dos cuadros. Se dibujan con las herramientas de vineta_viva.py.

- de(ev, ctx): {'partes', 'partida', 'mas'} para un evento, o {} si esa jugada no tiene arranque y desenlace.
- ARRANQUES: nombre -> (ms del corte, cámara, función) · DESENLACES: nombre -> (cámara, función).
- LIBRES: lo que se ve cuando no pasa nada.
Cada función recibe (c, at, df, po, t, n): cuadro, atacante, defensor, portero, milisegundos y variante.
"""
from __future__ import annotations

import math

import pygame

from alpha_football.ui import gol_animado as G, vineta_viva as VV
from alpha_football.ui.esqueleto import POSES, corriendo
from alpha_football.ui.gol_animado import _01, _acelera, _frena, _mix, _poli, _suave
from alpha_football.ui.muneco import ALTO, PAPEL, TINTA

LAMENTO, LAMENTO2 = VV.LAMENTO, VV.LAMENTO2
_corre, _poses, _tramos, _vaiven, _patea = VV._corre, VV._poses, VV._tramos, VV._vaiven, VV._patea
_llega = VV._llega
PIE = 170                                       # a cuánto del cuerpo queda la pelota al pegarle
LADO = (690, 306, .385)                         # la jugada de costado
FRENTE = (650, 250, .3)                         # el arco de frente
POSTE_I, POSTE_D, TRAVESANO = -260, 1060, -40   # el arco de frente, en las medidas del cuadro


# ════════════════════════════════════════════════════════════ piezas
def _arco(c, tiembla: float = 0) -> None:
    """El arco de frente con su red; `tiembla` corre los palos."""
    if c.s is None:
        return
    x0, x1, y0, y1 = POSTE_I + tiembla, POSTE_D + tiembla, TRAVESANO, VV.SUELO
    for i in range(1, 15):
        x = _mix(x0, x1, i / 15)
        pygame.draw.line(c.s, (165, 165, 165), c.m(x, y0), c.m(_mix(x, 400, .06), y1 - 40), 1)
    for i in range(1, 9):
        y = _mix(y0, y1 - 40, i / 9)
        pygame.draw.line(c.s, (165, 165, 165), c.m(x0, y), c.m(x1, y), 1)
    for q in ((x0 - 22, y0 - 22, x0 + 22, y1), (x1 - 22, y0 - 22, x1 + 22, y1), (x0 - 22, y0 - 22, x1 + 22, y0 + 22)):
        a, b = c.m(*q[:2]), c.m(*q[2:])
        r = pygame.Rect(round(a[0]), round(a[1]), round(b[0] - a[0]), round(b[1] - a[1]))
        pygame.draw.rect(c.s, TINTA, r.inflate(6, 6))
        pygame.draw.rect(c.s, PAPEL, r)


def _tiro_al_arco(c, t: float, claves: list, giro: float = .8) -> None:
    """La pelota desde el que mira hacia el arco: [(ms, x, y, tamaño)]."""
    ms = [k[0] for k in claves]
    x, y = _tramos(t, [k[:3] for k in claves])
    s, _ = _tramos(t, [(k[0], k[3], 0) for k in claves])
    if t < ms[1]:                               # la estela, solo mientras va al arco
        for i in range(3, 0, -1):
            u = max(0, t - i * 34)
            q, w = _tramos(u, [k[:3] for k in claves])
            if c.s is not None:
                pygame.draw.circle(c.s, (120, 120, 120), c.m(q, w), max(2, 40 * c.z * (1.1 - i * .2)))
    c.balon(x, y, t * giro, s)


def _lanza(t: float, luego: dict, alto: float = 0) -> dict:
    """El portero se tira y se queda un rato en el piso antes de `luego`."""
    vuelo = {**G.PALOMITA, 'altura': 150 + alto}
    return _poses(t, (0, G.ESPERA, _suave), (110, G.AGACHADO, _suave), (260, {**G.PALOMITA0, 'altura': 110 + alto * .7}, _suave), (430, vuelo, _frena),
                  (900, VV.CAIDO, _acelera), (1500, VV.CAIDO, _suave), (1950, luego, _suave))


def _tira(c, po, t: float, luego: tuple, lado: int = 1, x: float = 430, corre: float = 300, alto: float = 0) -> tuple:
    """El portero volando hacia `lado`; devuelve dónde le queda la mano en lo más alto."""
    pose = _lanza(t, luego[0], alto) if t < 1950 else _vaiven(*luego, t - 1950)
    c.muneco(po, pose, x + lado * corre * _frena((t - 90) / 420), espejo=lado < 0)
    return c.parte(po, _lanza(430, luego[0], alto), 'mano2', x + lado * corre * _frena(340 / 420), lado < 0) if po is not None else (x + lado * (corre + 230), 210)


def _dispara(c, p, t: float, pega: float, de: float = -160, a: float = 470, lleva: bool = True, sube: float = -120) -> None:
    """Corre con la pelota (o a buscarla) y le pega hacia la derecha en `pega`."""
    x = _mix(de, a, _suave(t / pega))
    c.sombra(x)
    c.muneco(p, _patea(t, pega - 340, pega, G.PASADO), x)
    if t >= pega:
        c.balon(*_tramos(t, [(pega, a + PIE, 640), (pega + 330, 1700, sube)]), t * .8)
        c.golpe(a + PIE, 620, t - pega, 230)
    elif lleva:
        c.balon(_mix(x + PIE + 60 * abs(math.sin(t / 210)), a + PIE, _01((t - pega + 340) / 340)), 650, t * .6)


# ════════════════════════════════════════════════════════════ los arranques
def _gambeta(c, at, df, po, t, n):
    c.rapidas(t, .8)
    for i, p in enumerate((df, c.mas.get('otro'))):                # uno tras otro se tiran y pasan de largo
        u = t - i * 520
        c.muneco(p, VV.E.intermedia(_corre(t), POSES['barrida'], _suave((u - 180) / 170)), 1500 - 1.6 * u, espejo=True)
    salta = max(math.sin(math.pi * _01((t - i * 520 - 330) / 440)) for i in range(2))
    c.muneco(at, VV.E.intermedia(_corre(t), POSES['salto'], salta * .8), 560, 70 * salta)
    c.balon(730 + 50 * salta, 650 - 200 * salta, t * .6)


def _giro(c, at, df, po, t, n):
    c.muneco(df, _vaiven(G.AGACHADO, {**G.AGACHADO, 'to': 4}, t, 240), 960 + 20 * math.sin(t / 200), espejo=True)
    if t < 640:                                                    # de espaldas al arco, la recibe
        c.muneco(at, _poses(t, (0, G.ESPERA, _suave), (330, POSES['domina'], _suave), (640, G.AGACHADO, _suave)), 560, espejo=True)
        c.balon(*_tramos(t, [(0, -260, 420), (360, 400, 640), (640, 480, 650)]), t)
        return
    c.muneco(at, _poses(t, (640, G.AGACHADO, _suave), (900, G.ARMADO, _suave), (1100, POSES['zapatazo'], _acelera), (1350, G.PASADO, _frena)), 500)
    c.balon(*_tramos(t, [(640, 480, 650), (900, 670, 650), (1100, 670, 640), (1420, 1700, -80)]), t)
    c.golpe(670, 620, t - 1100, 230)


def _mano(c, at, df, po, t, n):
    c.rapidas(t, .5)
    c.muneco(po, _poses(t, (0, corriendo(.2), _suave), (300, corriendo(.6), _suave), (620, G.AGACHADO, _suave), (1000, G.ABRE, _frena)), _mix(1650, 990, _frena(t / 900)), espejo=True)
    c.muneco(at, _corre(t, ca=6), _mix(-160, 430, _suave(t / 1200)))
    c.balon(_mix(-160, 430, _suave(t / 1200)) + PIE + 50 * abs(math.sin(t / 230)), 650, t * .6)
    if t > 700:
        c.gotas(430, 150, t, 2)


def _volea(c, at, df, po, t, n):
    c.muneco(at, _poses(t, (0, corriendo(.62), _suave), (330, corriendo(.92), _suave), (760, G.ARMADO, _suave), (1000, POSES['volea'], _acelera),
                        (1300, {**POSES['volea'], 'm1': 112, 'to': -50}, _frena)), _mix(200, 470, _suave(t / 800)))
    c.balon(*_tramos(t, [(0, 1250, -260), (520, 900, 120), (1000, 700, 480), (1300, 1700, 40)]), t * .7)
    c.golpe(700, 480, t - 1000, 260)


def _filtrado(c, at, df, po, t, n):
    c.rapidas(t, 1.1)
    c.muneco(df, _corre(t + 200, 1.1, bo=.8), _mix(420, 60, _01(t / 1300)))
    c.muneco(at, _corre(t, 1.2, ca=6), _mix(120, 620, _suave(t / 1200)))
    c.balon(*_tramos(t, [(0, -400, 660), (700, 760, 655), (1300, 830, 650)]), t)


def _rebote(c, at, df, po, t, n):
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 260), 1080, espejo=True)
    if t < 640:                                                    # le queda picando
        c.balon(*_tramos(t, [(0, 1300, 180), (260, 960, 650), (440, 800, 520), (640, 690, 650)]), t)
        c.golpe(960, 650, t - 260, 130)
    _dispara(c, at, t, 900, 40, 510, t >= 640)


def _descaro(c, at, df, po, t, n):
    c.rapidas(t, .6)
    x = _mix(40, 640, _suave(t / 1300))
    c.muneco(c.mas.get('otro'), _corre(t + 260, bo=.8), x - 430)
    c.muneco(at, _corre(t, 1.1, ca=8, bo=.6), x)
    c.muneco(df, _vaiven(G.ESPERA, G.ABRE, t, 220), _mix(1250, 1080, _01(t / 1300)), espejo=True)
    c.balon(x + PIE + 70 * abs(math.sin(t / 170)), 650, t * .7)


def _pared(c, at, df, po, t, n):
    x = _tramos(t, [(0, 60, 0), (1250, 620, 0)])[0]
    socio = c.mas.get('socio')
    c.muneco(socio, _poses(t, (0, G.ESPERA, _suave), (480, G.ESPERA, _suave), (640, G.TOQUE, _acelera), (950, G.ESPERA, _suave)), 1130, espejo=True)
    c.muneco(df, _poses(t, (0, G.AGACHADO, _suave), (420, G.AGACHADO, _suave), (700, LAMENTO, _suave)), _mix(560, 330, _suave((t - 300) / 700)), espejo=True)
    c.muneco(at, _poses(t, (0, G.ARMADO, _suave), (160, G.TOQUE, _acelera), (360, _corre(360), _suave)) if t < 360 else _corre(t, 1.15), x)
    c.balon(*_tramos(t, [(0, 230, 650), (160, 230, 650), (620, 950, 640), (1150, 790, 650), (1400, 840, 650)]), t)
    c.golpe(950, 630, t - 620, 130)


def _carrera(c, at, df, po, t, n):
    c.rapidas(t * 1.7, 1.5)
    c.muneco(df, _corre(t, 1.2, bo=.9), _mix(420, -260, _01(t / 1200)))
    c.muneco(at, _corre(t, 1.55, to=22), 640 + 20 * math.sin(t / 160))
    c.balon(850 + 90 * abs(math.sin(t / 260)), 650, t)
    c.polvo(480, 690, t % 420, 7, 420)


def _robo(c, at, df, po, t, n):
    c.muneco(df, _corre(t * .6) if t < 520 else _poses(t, (520, _corre(312), _suave), (760, LAMENTO, _suave)), _mix(1050, 900, _01(t / 520)), espejo=True)
    c.muneco(at, _corre(t, 1.3), _tramos(t, [(0, -200, 0), (560, 520, 0), (1300, 640, 0)])[0])
    c.balon(*_tramos(t, [(0, 860, 650), (520, 730, 650), (1300, 850, 650)]), t * .8)
    c.golpe(740, 620, t - 520, 190, VV.ROJO)


def _zapatazo(c, at, df, po, t, n):
    c.rapidas(t, 1.0)
    _dispara(c, at, t, 1020, -420, 470, False)
    if t < 1020:
        c.balon(_mix(360, 640, _frena(t / 1000)), 652, t * .4)
    c.polvo(470, 690, t - 960, 14)


def _pecho(c, at, df, po, t, n):
    c.muneco(df, _corre(t), _mix(1650, 1120, _suave(t / 1100)), espejo=True)
    c.muneco(at, _poses(t, (0, G.ESPERA, _suave), (330, {**G.ABRE, 'to': -26}, _frena), (640, G.ESPERA, _suave), (880, G.ARMADO, _suave), (1100, POSES['zapatazo'], _acelera),
                        (1360, G.PASADO, _frena)), 470)
    c.balon(*_tramos(t, [(0, 1050, -260), (330, 575, 285), (560, 660, 200), (860, 640, 640), (1100, 640, 640), (1420, 1700, 0)]), t * .5)
    c.golpe(575, 285, t - 330, 110)
    c.golpe(640, 620, t - 1100, 230)


def _banda(c, at, df, po, t, n):
    if c.s is not None:                                            # la raya de cal, y el banderín que pasa
        _poli(c.s, [c.m(-700, 742), c.m(2100, 742), c.m(2100, 760), c.m(-700, 760)], TINTA)
        _poli(c.s, [c.m(-700, 746), c.m(2100, 746), c.m(2100, 756), c.m(-700, 756)], PAPEL)
        x = 1900 - 1.35 * t
        pygame.draw.line(c.s, TINTA, c.m(x, 740), c.m(x, 330), 4)
        _poli(c.s, [c.m(x, 330), c.m(x - 130, 375), c.m(x, 430)], VV.ROJO)
    c.rapidas(t, 1.0)
    c.muneco(df, _corre(t + 150, 1.15, bo=.7), 270 + 40 * math.sin(t / 300))
    c.muneco(at, _corre(t, 1.35, to=20), 660)
    c.balon(860 + 80 * abs(math.sin(t / 240)), 650, t)


def _libre(c, at, df, po, t, n):
    for i, p in enumerate((df, c.mas.get('otro'), c.mas.get('tercero'))):      # la barrera, que salta
        alza = 80 * math.sin(math.pi * _01((t - 1040) / 520))
        c.muneco(p, POSES['parado'] if alza < 4 else {**POSES['salto'], 'b1': -10, 'b2': 10}, 1010 + i * 135, alza, True)
    x = _mix(-60, 400, _suave((t - 350) / 750))
    pose = _vaiven(POSES['pose'], POSES['parado'], t, 500) if t < 350 else _patea(t - 350, 420, 750, G.PASADO)
    c.muneco(at, pose, x)
    c.balon(*_tramos(t, [(0, 570, 652), (1100, 570, 645), (1330, 1000, -60), (1560, 1650, -260)]), max(0, t - 1100))
    c.golpe(570, 630, t - 1100, 210)


def _cabezazo(c, at, df, po, t, n):
    for p, x, tarde, alto in ((df, 900, 70, 10), (at, 470, 0, 60)):
        u = t - tarde
        pose = _poses(u, (0, corriendo(.9), _suave), (260, G.AGACHADO, _suave), (600, G.ARQUEADO, _frena), (800, POSES['cabezazo'], _acelera), (1150, G.AGACHADO, _suave))
        c.muneco(p, pose, x, alto * math.sin(math.pi * _01((u - 260) / 800)), p is df)
    c.balon(*_tramos(t, [(0, 1500, -330), (800, 655, 95), (1150, 1700, 200)]), t * .5)
    c.golpe(655, 95, t - 800, 200)


MS_COBRA = 850


def _corner(c, at, df, po, t, n):
    if t >= MS_COBRA:
        _cabezazo(c, at, df, po, t - MS_COBRA, n)
        return
    x = 420
    if c.s is not None:                                            # el banderín
        pygame.draw.line(c.s, TINTA, c.m(860, 690), c.m(860, 250), 5)
        _poli(c.s, [c.m(860, 250), c.m(1000, 300), c.m(860, 355)], VV.ROJO)
    c.muneco(c.mas.get('cobrador') or at, _patea(t, 260, 560, G.PASADO), _mix(180, x, _suave(t / 560)))
    c.balon(*_tramos(t, [(0, x + PIE, 652), (560, x + PIE, 645), (850, 1250, -260)]), t)
    c.golpe(x + PIE, 630, t - 560, 180)


def _centro(c, at, df, po, t, n):
    if t >= MS_COBRA:
        _cabezazo(c, at, df, po, t - MS_COBRA, n)
        return
    _dispara(c, c.mas.get('cobrador') or at, t, 560, 100, 420, False)
    if t < 560:
        c.balon(420 + PIE, 652)


def _penal(c, at, df, po, t, n):
    if c.s is not None:                                            # el punto
        pygame.draw.ellipse(c.s, PAPEL, (*c.m(560, 684), 160 * c.z, 22 * c.z))
    _dispara(c, at, t, 1050, -160, 470, False)
    if t < 1050:
        c.balon(470 + PIE, 652)


def _desborde(c, at, df, po, t, n):
    """Uno corre por la banda, la levanta, y el otro la espera en el área."""
    pasa = c.mas.get('cobrador')
    if t < 1000:
        _banda(c, pasa, df, po, t, n)
    elif t < 1600:
        u = t - 1000
        c.muneco(df, _corre(t, 1.1, bo=.7), 40)
        c.muneco(pasa, _patea(u + 200, 200, 460, G.PASADO), 440)
        c.balon(*_tramos(u, [(0, 440 + PIE, 648), (260, 440 + PIE, 640), (600, 1500, -240)]), t * .6)
        c.golpe(440 + PIE, 620, u - 260, 200)
    else:
        u = t - 1600
        c.muneco(df, _corre(u + 200), _mix(1500, 1120, _01(u / 800)), espejo=True)
        c.muneco(at, _corre(u) if u < 480 else _poses(u, (480, _corre(480), _suave), (800, G.AGACHADO, _suave)), _mix(60, 480, _frena(u / 700)))
        c.balon(*_tramos(u, [(0, 1500, -330), (800, 800, 130)]), t * .5)


def _pase(c, at, df, po, t, n):
    """El que la mete entre líneas y después el que se escapa."""
    if t >= 620:
        _filtrado(c, at, df, po, t - 620, n)
        return
    c.muneco(c.mas.get('cobrador'), _poses(t, (0, G.ARMADO, _suave), (260, G.TOQUE, _acelera), (620, G.PASADO, _frena)), 430)
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 240), 1080, espejo=True)
    c.balon(*_tramos(t, [(0, 600, 650), (260, 600, 645), (620, 1500, 640)]), t)
    c.golpe(600, 630, t - 260, 170)


def _entrada(c, at, df, po, t, n):
    VV._g_falta(c, df, at, t, n)


def _agarron(c, at, df, po, t, n):
    VV._g_jalon(c, at, df, t, n)


def _reclama(c, at, df, po, t, n):
    c.muneco(df, _vaiven(VV.PROTESTA, POSES['brazos'], t, 260), 640 + 26 * math.sin(t / 150))
    c.cosa('garabato', 900, 90, .9 + .12 * math.sin(t / 90), 8 * math.sin(t / 130))


def _raya(c, x0: float, y0: float, x1: float, y1: float, ancho: float = 16) -> None:
    """Una raya de cal entre dos puntos."""
    if c.s is not None:
        pygame.draw.line(c.s, TINTA, c.m(x0, y0), c.m(x1, y1), max(3, round((ancho + 8) * c.z)))
        pygame.draw.line(c.s, PAPEL, c.m(x0, y0), c.m(x1, y1), max(1, round(ancho * c.z)))


def _banderin(c, x: float) -> None:
    if c.s is not None:
        pygame.draw.line(c.s, TINTA, c.m(x, 700), c.m(x, 250), 4)
        _poli(c.s, [c.m(x, 250), c.m(x - 130, 300), c.m(x, 350)], VV.ROJO)


TACO = {**G.TOQUE, 'm1': -30, 'r1': 112, 't1': 40, 'to': 16}
BRAZOS_ARRIBA = {**POSES['parado'], 'b1': 172, 'c1': 22, 'a1': 0, 'b2': 178, 'c2': 22, 'a2': 0, 'to': -14, 'ca': -8}
PATA_A = {**G.TOQUE, 'm1': 78, 'r1': 8, 'to': 16, 'ca': 22}
PATA_B = {**G.TOQUE, 'm1': -6, 'r1': 34, 'm2': 66, 'r2': 14, 'to': 2, 'ca': 22}


def _cambio(c, at, df, po, t, n):
    """De una banda a la otra, por encima de todos."""
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 280) if t < 620 else _poses(t, (620, G.AGACHADO, _suave), (840, POSES['salto'], _frena), (1200, G.AGACHADO, _suave)),
             640, 40 * math.sin(math.pi * _01((t - 650) / 500)), True)
    c.muneco(c.mas.get('cobrador'), _patea(t, 120, 380, G.PASADO), _mix(-60, 40, _01(t / 380)))
    c.muneco(at, _vaiven(G.ESPERA, G.ABRE, t, 240) if t < 1150 else _poses(t, (1150, G.ESPERA, _suave), (1300, POSES['domina'], _frena), (1500, POSES['domina'], _suave)), 1180, espejo=t < 1150)
    if t < 1180:
        u = _01((t - 380) / 800)
        c.balon(_mix(210, 1110, u), _mix(645, 420, u) - 2100 * u * (1 - u), t * .7)
    else:
        c.balon(*_tramos(t, [(1180, 1110, 420), (1350, 1290, 500), (1500, 1340, 650)]), t * .3)
    c.golpe(210, 630, t - 380, 170)


def _taco(c, at, df, po, t, n):
    """De espaldas al arco la toca de taco y el compañero pasa de largo."""
    pasa = c.mas.get('cobrador')
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 260) if t < 700 else _poses(t, (700, G.AGACHADO, _suave), (950, LAMENTO, _suave)), _mix(1000, 780, _suave((t - 200) / 600)), espejo=True)
    c.muneco(at, _corre(t, 1.25, ca=6), _tramos(t, [(0, -180, 0), (900, 640, 0), (1400, 1230, 0)])[0])
    c.muneco(pasa, _poses(t, (0, G.ESPERA, _suave), (360, G.TOQUE, _suave), (560, TACO, _acelera), (900, TACO, _suave), (1200, G.ESPERA, _suave)), 480, espejo=True)
    c.balon(*_tramos(t, [(0, -200, 650), (360, 340, 650), (520, 600, 650), (900, 900, 650), (1400, 1400, 650)]), t * .8)
    c.golpe(610, 640, t - 540, 130)


def _raso(c, at, df, po, t, n):
    """Llega a la línea de fondo y la cede atrás, a ras del piso."""
    pasa = c.mas.get('cobrador')
    _raya(c, 1380, 560, 1290, 760)
    _banderin(c, 1380)
    x = _mix(380, 1120, _frena(t / 620))
    c.muneco(df, _corre(t, 1.1) if t < 800 else _poses(t, (800, _corre(800), _suave), (1000, G.PALOMITA0, _frena), (1400, LAMENTO, _suave)), _mix(120, 820, _frena(t / 900)))
    c.muneco(pasa, _corre(t) if t < 580 else _poses(t, (580, _corre(580), _suave), (700, G.ARMADO, _suave), (820, G.TOQUE, _acelera), (1150, G.ESPERA, _suave)), x, espejo=t >= 620)
    c.muneco(at, _corre(t) if t < 940 else _patea(t - 700, 240, 620, G.PASADO), _mix(-260, 300, _suave((t - 500) / 750)))
    c.balon(*((x + PIE, 650) if t < 620 else _tramos(t, [(620, x + PIE, 650), (820, 990, 650), (1320, 470, 650), (1500, 470, 645)])), t * .6)
    c.golpe(990, 640, t - 820, 150)


def _lateral(c, at, df, po, t, n):
    """Saque de banda con las manos, hasta el área."""
    pasa = c.mas.get('cobrador')
    _raya(c, -80, 722, 500, 722)
    pose = _poses(t, (0, G.ESPERA, _suave), (260, {**BRAZOS_ARRIBA, 'to': -30}, _suave), (480, BRAZOS_ARRIBA, _acelera), (640, G.TOQUE, _acelera), (1000, G.ESPERA, _suave))
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 260) if t < 980 else _poses(t, (980, G.AGACHADO, _suave), (1180, POSES['salto'], _frena), (1500, G.AGACHADO, _suave)),
             1220, 30 * math.sin(math.pi * _01((t - 1000) / 450)), True)
    c.muneco(pasa, pose, 180)
    u = t - 800
    c.muneco(at, _poses(u, (0, G.ESPERA, _suave), (200, G.AGACHADO, _suave), (420, G.ARQUEADO, _frena), (540, POSES['cabezazo'], _acelera), (700, G.AGACHADO, _suave)),
             820, 50 * math.sin(math.pi * _01((u - 200) / 560)))
    mano = c.parte(pasa, BRAZOS_ARRIBA, 'mano2', 180) if pasa is not None else (220, 100)
    mx, my = mano[0], max(10, mano[1] - 30)
    if t < 540:
        c.balon(mx, my, 0)
    elif t < 1340:
        w = (t - 540) / 800
        c.balon(_mix(mx, 970, w), _mix(my, 130, w) - 260 * w * (1 - w), t * .5)
    else:
        c.balon(*_tramos(t, [(1340, 970, 130), (1600, 1420, 330)]), t * .7)
    c.golpe(970, 130, t - 1340, 180)


def _saque_largo(c, at, df, po, t, n):
    """El pelotazo del portero, y el delantero que le gana la espalda al defensa."""
    for x in (-90, 10):
        _raya(c, x, 690, x, 180, 12)
    _raya(c, -90, 180, 10, 180, 12)
    c.muneco(c.mas.get('cobrador'), _patea(t, 200, 480, G.PASADO), _mix(140, 230, _01(t / 480)))
    c.muneco(df, _corre(t, .9), _mix(900, 960, _01(t / 1500)))
    c.muneco(at, _corre(t, 1.3) if t < 1300 else _poses(t, (1300, _corre(1300, 1.3), _suave), (1500, POSES['domina'], _frena)), _mix(560, 1220, _01(t / 1450)))
    if t < 1350:
        u = _01((t - 480) / 870)
        c.balon(_mix(400, 1310, u), _mix(645, 420, u) - 1200 * u * (1 - u), t * .7)
    else:
        c.balon(*_tramos(t, [(1350, 1310, 420), (1550, 1390, 650)]), t * .3)
    c.golpe(400, 630, t - 480, 220)


def _dos_uno(c, at, df, po, t, n):
    """Dos que corren contra uno solo: lo atrae y la suelta."""
    pasa = c.mas.get('cobrador')
    c.rapidas(t, 1.1)
    c.muneco(df, _corre(t, .8) if t < 760 else _poses(t, (760, _corre(760, .8), _suave), (960, POSES['barrida'], _frena)), _mix(1000, 700, _frena(t / 1200)), espejo=True)
    x = _mix(-140, 260, _frena(t / 900))
    c.muneco(pasa, _corre(t, 1.2) if t < 560 else _poses(t, (560, _corre(560, 1.2), _suave), (700, G.ARMADO, _suave), (800, G.TOQUE, _acelera), (1100, _corre(1100), _suave)) if t < 1100 else _corre(t, .8), x)
    xa = _mix(520, 1230, _suave(t / 1450))
    c.muneco(at, _corre(t, 1.35, ca=6), xa)
    c.balon(*((x + PIE, 650) if t < 800 else _tramos(t, [(800, x + PIE, 650), (1250, xa + PIE, 650), (1500, 1400, 650)])), t * .8)
    c.golpe(x + PIE, 640, t - 800, 150)


def _cano(c, at, df, po, t, n):
    """El túnel: la pelota por entre las piernas y él por un lado."""
    abierto = {**G.ESPERA, 'ca': 24}
    x = _tramos(t, [(0, 90, 0), (560, 420, 0), (1200, 1060, 0), (1400, 1140, 0)])[0]
    c.muneco(at, _corre(t, 1.1) if t < 430 else _poses(t, (430, _corre(430, 1.1), _suave), (560, G.TOQUE, _acelera), (760, _corre(760, 1.2), _suave)) if t < 760 else _corre(t, 1.2), x)
    c.muneco(df, abierto if t < 760 else _poses(t, (760, abierto, _suave), (1100, LAMENTO, _suave)), 760, espejo=True)
    c.balon(*_tramos(t, [(0, 260, 650), (480, 590, 650), (620, 660, 652), (860, 790, 655), (1150, 1150, 650), (1400, 1320, 650)]), t * .8)


def _sombrero(c, at, df, po, t, n):
    """Se la levanta por encima y la busca del otro lado."""
    c.muneco(df, _corre(t) if t < 520 else _poses(t, (520, _corre(520), _suave), (780, {**G.ABRE, 'ca': -34}, _frena), (1400, LAMENTO, _suave)), _llega(t, 700, 1050, 760), espejo=True)
    x = _tramos(t, [(0, 60, 0), (540, 420, 0), (1300, 1080, 0), (1400, 1100, 0)])[0]
    c.muneco(at, _corre(t) if t < 380 else _poses(t, (380, _corre(380), _suave), (540, POSES['domina'], _acelera), (760, _corre(760), _suave)) if t < 760 else _corre(t, 1.2), x)
    if t < 540:
        c.balon(x + PIE, 650, t * .6)
    else:
        u = _01((t - 540) / 760)
        c.balon(_mix(590, 1270, u), _mix(600, 650, u) - 2400 * u * (1 - u), t * .7)
    c.golpe(590, 590, t - 540, 140)


def _bicicleta(c, at, df, po, t, n):
    """Pasa las piernas por encima de la pelota y arranca."""
    finta = t < 850
    paso = (t % 420) / 420
    x = 470 if finta else _mix(470, 1150, _acelera((t - 850) / 550))
    lado = math.sin(t / 420 * math.pi * 2)
    c.muneco(df, _vaiven(G.ESPERA, G.ABRE, t, 210) if t < 950 else _poses(t, (950, G.ABRE, _suave), (1200, G.PALOMITA0, _frena)), 920 + 50 * lado if finta else _mix(920, 760, _frena((t - 850) / 400)), espejo=True)
    c.muneco(at, VV.E.intermedia(PATA_A, PATA_B, .5 - .5 * math.cos(paso * math.pi * 2)) if finta else _corre(t, 1.35, to=20), x)
    bx = 640 if finta else x + PIE
    c.balon(bx, 650, 0 if finta else t)
    if finta and c.s is not None:                                  # el giro de la pierna, dibujado
        for i, desde in enumerate((paso, paso + .5)):
            a = desde * math.pi * 2
            pts = [c.m(bx + 125 * math.cos(a + k / 8), 610 + 95 * math.sin(a + k / 8)) for k in range(12)]
            pygame.draw.lines(c.s, VV.ROJO, False, pts, max(2, round(16 * c.z)))


def _ruleta(c, at, df, po, t, n):
    """Pisa, gira sobre la pelota y deja al defensa mirando."""
    x = _tramos(t, [(0, 80, 0), (420, 460, 0), (900, 620, 0), (1400, 1140, 0)])[0]
    girando = 420 <= t < 900
    vuelta = girando and 540 <= t < 780
    c.muneco(df, _corre(t) if t < 420 else _poses(t, (420, _corre(420), _suave), (700, POSES['barrida'], _frena)), _llega(t, 700, 1150, 860), espejo=True)
    c.muneco(at, VV.E.intermedia(G.TOQUE, POSES['domina'], abs(math.sin(t / 120))) if girando else _corre(t, 1.15), x, 40 * math.sin(math.pi * _01((t - 420) / 480)), vuelta)
    c.balon(x + (PIE if not girando else PIE * math.cos((t - 420) / 480 * math.pi * 2)), 650, t * .5)
    if girando and c.s is not None:                                # la vuelta, dibujada
        a1 = (t - 420) / 480 * math.pi * 2
        pts = [c.m(x + 250 * math.cos(a1 - k / 6), 610 + 85 * math.sin(a1 - k / 6)) for k in range(22)]
        pygame.draw.lines(c.s, VV.ROJO, False, pts, max(2, round(18 * c.z)))


# ════════════════════════════════════════════════════════════ los de fantasía
ABIERTO, FRONTAL, PISA = POSES['abierto'], POSES['de_frente'], POSES['pisa']
CESPED = (690, 305, .33)                        # de costado, con más piso: la pelota se mueve también hacia quien mira
CIELO = (690, 260, .31)                         # y con más aire, para las que van por arriba
TROPIEZA = {**G.AGACHADO, 'to': 48, 'pe': 24, 'ca': 24, 'b1': -110, 'b2': 84, 'bo': 1, 'manos': ('abierta', 'abierta')}
ALTO_BALON = 46                                 # el radio de la pelota: en el piso su centro queda a 690 - 46
MIRA_ARRIBA = {**G.ESPERA, 'ca': -34, 'to': -6, 'bo': .8}


def _hueso(p, pose: dict, cual: str, x: float, sube: float = 0, espejo: bool = False) -> tuple:
    """Dónde le queda una parte («mano2», «talon1», «punta1», «pecho»…) aunque falte el jugador: así la pelota siempre sabe a dónde ir."""
    h, k = VV.E.esqueleto(pose), ALTO * VV.E.TALLAS.get(p.rasgos.get('talla') if p is not None else None, 1)
    if cual[:-1] in ('talon', 'punta'):
        q = h['suela' + cual[-1]][cual[:-1] == 'punta']
    else:
        q = h['punto'](150, 46) if cual == 'pecho' else h['punto'](165, -50) if cual == 'espalda' else h[cual]
    return x + (-k if espejo else k) * q[0], VV.SUELO - sube + (q[1] - h['piso']) * k


def _con_pie(p, pose: dict, x: float, bola: tuple, w: float = 1, pie: int = 1, encima: bool = False, espejo: bool = False) -> dict:
    """La misma pose con un pie en la pelota (detrás de ella, o con la suela `encima`); `w`: cuánto la sigue, de 0 a 1."""
    if w <= 0:
        return pose
    k, q = ALTO * VV.E.TALLAS.get(p.rasgos.get('talla') if p is not None else None, 1), pose
    for _ in range(2):                                             # al mover la pierna puede cambiar el apoyo: se afina
        h = VV.E.esqueleto(q)
        dx = (bola[0] - x) * (-1 if espejo else 1) + (-20 if encima else -104)
        meta = (dx / k, (bola[1] + (-ALTO_BALON - 36 if encima else 4) - VV.SUELO) / k + h['piso'])
        m, r = VV.E._dos_huesos(h[f'cadera{pie}'], meta, VV.E.MUSLO, VV.E.CANILLA, -1)
        m, r = max(-36 - pose['pe'], min(128 - pose['pe'], m)), min(146, abs(r))
        q = {**pose, f'm{pie}': m, f'r{pie}': r, f't{pie}': max(r - m - 32, min(r - m + 58, 0 if encima else pose[f't{pie}'])), f'd{pie}': 1}
    return VV.E.intermedia(pose, q, min(1, w))


def _rato(t: float, de: float, a: float, suave: float = 110) -> float:
    """De 0 a 1 mientras `t` está entre `de` y `a`, entrando y saliendo poco a poco."""
    return _suave((t - de + suave) / suave) * (1 - _suave((t - a) / suave))


def _gesto(t: float, de: float, a: float, *claves, v: float = 1.0, **k) -> dict:
    """Viene corriendo, hace las poses de `claves` entre `de` y `a`, y sigue corriendo: sin saltos al entrar ni al salir."""
    return _poses(t, (de, _corre(de, v, **k), _suave), *claves, (a, _corre(a, v, **k), _suave)) if de < t < a else _corre(t, v, **k)


def _hasta(t: float, corte: float, antes, *claves) -> dict:
    """`antes(t)` hasta `corte`; de ahí, sin salto, las poses de `claves`."""
    return antes(t) if t <= corte else _poses(t, (corte, antes(corte), _suave), *claves)


def _pelota(t: float, claves: list) -> tuple:
    """La pelota en [(ms, x, y, cuánto se eleva en el camino)]."""
    if t <= claves[0][0]:
        return claves[0][1:3]
    for a, b in zip(claves, claves[1:]):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            return _mix(a[1], b[1], u), _mix(a[2], b[2], u) - 4 * (b[3] if len(b) > 3 else 0) * u * (1 - u)
    return claves[-1][1:3]


def _cinta(c, pts: list, color=VV.ROJO, ancho: float = 20) -> None:
    """Un trazo de pincel que empieza en punta: por dónde pasó algo."""
    if c.s is None or len(pts) < 3:
        return
    pts = [c.m(*q) for q in pts]
    arriba, abajo = [], []
    for i, (x, y) in enumerate(pts):
        (x0, y0), (x1, y1) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        d, g = math.hypot(x1 - x0, y1 - y0) or 1, ancho * c.z * i / len(pts)
        arriba.append((x - (y1 - y0) / d * g, y + (x1 - x0) / d * g))
        abajo.append((x + (y1 - y0) / d * g, y - (x1 - x0) / d * g))
    _poli(c.s, arriba + abajo[::-1], color)


def _huella(c, claves: list, t: float, de: float, dura: float = 300, color=VV.ROJO, ancho: float = 20) -> None:
    """El trazo que deja la pelota desde `de`; se recoge solo."""
    a = max(de, t - dura)
    if t > a and a < claves[-1][0]:
        _cinta(c, [_pelota(_mix(a, t, i / 14), claves) for i in range(15)], color, ancho)


def _elastica(c, at, df, po, t, n):
    """La saca hacia fuera y la devuelve de un latigazo, sin despegarla del pie."""
    x = _tramos(t, [(0, 30, 0), (420, 410, 0), (860, 480, 0), (1450, 1130, 0)])[0]
    bola = [(0, 190, 650), (420, 590, 650), (700, 790, 700), (830, 600, 628), (960, 740, 640), (1450, 1300, 650)]
    q = _pelota(t, bola)
    cae = (TROPIEZA, VV.CAIDO) if n % 2 else (G.AGACHADO, LAMENTO)       # se sienta o se queda mirando
    c.muneco(df, _hasta(t, 480, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 240), (720, {**ABIERTO, 'to': 34, 'ca': 30}, _frena), (980, cae[0], _suave), (1300, cae[1], _suave)),
             960 - 70 * _suave((t - 480) / 240), -24 * _suave((t - 480) / 240), True)
    _huella(c, bola, t, 420, 420, ancho=30)
    c.muneco(at, _con_pie(at, _gesto(t, 320, 1000, (440, G.TOQUE, _suave), (700, {**G.TOQUE, 'to': 20}, _suave), (830, {**G.TOQUE, 'to': -8}, _acelera), v=1.1), x, q, _rato(t, 400, 860)), x)
    c.balon(*q, t * .5)
    c.golpe(600, 628, t - 830, 100)


def _croqueta(c, at, df, po, t, n):
    """De un pie al otro, tac-tac, y se cuela."""
    x = _tramos(t, [(0, 40, 0), (440, 400, 0), (760, 620, 0), (1400, 1180, 0)])[0]
    bola = [(0, 200, 650), (440, 560, 692), (640, 760, 626), (1400, 1350, 648)]
    q = _pelota(t, bola)
    c.muneco(df, _hasta(t, 360, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 240), (600, {**POSES['barrida'], 'bo': .6}, _frena), (1000, POSES['barrida'], _suave), (1350, LAMENTO, _suave)),
             _mix(1000, 790, _frena((t - 360) / 300)), 40, True)
    c.polvo(760, 660, t - 480, 9)
    _huella(c, bola, t, 440, 260)
    pose = _gesto(t, 300, 900, (440, {**ABIERTO, 'd1': 1, 'd2': 1, 'to': 10}, _suave), (640, {**G.TOQUE, 'to': 18, 'm2': 20}, _suave), v=1.1)
    pose = _con_pie(at, _con_pie(at, pose, x, q, _rato(t, 410, 470, 90)), x, q, _rato(t, 620, 680, 90), 2)
    c.muneco(at, pose, x, -10)
    c.balon(*q, t * .5)
    c.golpe(560, 692, t - 440, 90)
    c.golpe(760, 626, t - 640, 100)


def _arcoiris(c, at, df, po, t, n):
    """La lambretta: la sube con el talón y le pasa por encima desde atrás."""
    x = _tramos(t, [(0, 60, 0), (420, 380, 0), (700, 520, 0), (1500, 1190, 0)])[0]
    sube = {**G.ARMADO, 'to': 30, 'pe': 18, 'ca': 16, 'm1': -46, 'r1': 62, 't1': 84}
    talon = _hueso(at, sube, 'talon1', 500)
    bola = [(0, 200, 650), (420, 440, 650), (540, 410, 648), (680, talon[0] - 20, talon[1] - 20), (1420, 1330, 640, 480 + 70 * (n % 2))]
    c.muneco(df, _corre(t, .8) if t < 480 else _poses(t, (480, _corre(480, .8), _suave), (760, MIRA_ARRIBA, _frena), (1180, {**G.ABRE, 'ca': -34}, _suave), (1480, LAMENTO, _suave)), _llega(t, 620, 1150, 850), espejo=True)
    if t > 680 and c.s is not None:                                # el arco, de tres colores
        for i, color in enumerate((TINTA, VV.ROJO, PAPEL, TINTA)):
            de = max(680, t - 900)
            _cinta(c, [(a, b + 26 * i - 40) for a, b in (_pelota(_mix(de, t, j / 16), bola) for j in range(17))], color, 15)
    c.muneco(at, _gesto(t, 300, 980, (440, {**G.AGACHADO, 'to': 30}, _suave), (680, sube, _acelera), (800, {**sube, 'r1': 50, 't1': 74, 'ca': -10}, _suave), v=1.1), x)
    c.balon(*_pelota(t, bola), t * .6)
    c.golpe(talon[0] - 20, talon[1] - 20, t - 680, 110)


def _foca(c, at, df, po, t, n):
    """Corre con la pelota botándole en la frente."""
    c.rapidas(t, .7)
    salto = (t % 360) / 360
    x = 560 + 50 * math.sin(t / 500)
    arriba = {'ca': -30, 'to': -2, 'bo': .5}
    estira = .5 - .5 * math.cos(salto * 2 * math.pi)                # al tocarla se estira un poquito
    pose = _corre(t, .9, **{**arriba, 'ca': -34 + 8 * estira})
    c.muneco(df, _corre(t + 200, .95, bo=.8, ca=-20), _mix(1180, 930, _suave(t / 1400)) + 20 * math.sin(t / 130), espejo=True)
    fx, fy = _hueso(at, pose, 'coronilla', x)
    c.muneco(at, pose, x)
    c.balon(fx + 26, fy - 36 - 4 * (105 + 35 * (n % 2)) * salto * (1 - salto), t * .25)
    c.golpe(fx + 26, fy - 16, t % 360, 46)
    c.gotas(_mix(1180, 930, _suave(t / 1400)), 130, t, 2)


def _cola_vaca(c, at, df, po, t, n):
    """De espaldas al arco: la engancha y le da la vuelta entera con el pie."""
    x = _tramos(t, [(0, 640, 0), (460, 600, 0), (900, 650, 0), (1450, 1210, 0)])[0]
    barre = _suave((t - 460) / 420)
    a = math.pi * (1 - barre)                                      # media vuelta por delante de él
    if t < 460:
        q = _tramos(t, [(0, 300, 650), (300, 430, 650), (460, 430, 650)])
    elif t < 880:
        q = (615 + 185 * math.cos(a), 650 + 32 * math.sin(a))
    else:
        q = _tramos(t, [(880, 800, 650), (1450, 1390, 650)])
    c.muneco(df, _hasta(t, 560, lambda u: _vaiven({**G.AGACHADO, 'to': 30}, G.AGACHADO, u, 260), (800, TROPIEZA, _frena), (1150, VV.CAIDO, _suave)),
             _mix(900, 560, _suave((t - 500) / 420)), 30, True)
    if 460 < t < 1250:
        de = math.pi * (1 - _suave((t - 860) / 400))
        _cinta(c, [(615 + 185 * math.cos(_mix(de, a, i / 14)), 655 + 34 * math.sin(_mix(de, a, i / 14))) for i in range(15)], ancho=42)
    if t < 660:
        pose = _poses(t, (0, G.ESPERA, _suave), (300, PISA, _suave), (460, G.TOQUE, _suave), (660, FRONTAL, _suave))
        c.muneco(at, _con_pie(at, pose, x, q, _rato(t, 300, 520), espejo=True), x, espejo=True)
    else:
        pose = _poses(t, (660, FRONTAL, _suave), (880, {**G.TOQUE, 'to': 20}, _suave), (1050, _corre(1050, 1.2), _suave)) if t < 1050 else _corre(t, 1.2, to=18)
        c.muneco(at, _con_pie(at, pose, x, q, _rato(t, 800, 900)), x)
    c.balon(*q, t * .5)


def _freno(c, at, df, po, t, n):
    """A toda y de golpe clava la pelota: el defensa sigue de largo."""
    c.rapidas(t * 1.5, 1.3 * (1 - _rato(t, 520, 950)))
    x = _tramos(t, [(0, 200, 0), (480, 600, 0), (560, 640, 0), (980, 640, 0), (1450, 1080, 0)])[0]
    q = _tramos(t, [(0, 380, 650), (480, 730, 650), (560, 760, 650), (980, 760, 650), (1100, 930, 650), (1450, 1260, 650)])
    c.muneco(df, _corre(t, 1.5, bo=.8) if t < 560 else _poses(t, (560, _corre(560, 1.5), _suave), (760, {**G.ABRE, 'to': -24, 'ca': 2, 'm1': 50, 'r1': 20, 'm2': 46, 'r2': 20, 'd1': 1, 't1': -30, 't2': -26}, _frena), (1060, VV.CAIDO, _acelera)),
             _tramos(t, [(0, 10, 0), (480, 430, 0), (900, 1050, 0), (1300, 1250, 0)])[0], 34)
    c.polvo(800, 690, t - 520, 20, 700)
    c.polvo(1120, 670, t - 760, 14, 600)
    clava = {**PISA, 'to': -20, 'pe': -10, 'ca': 0, 'b1': -84, 'b2': 92}
    c.muneco(at, _con_pie(at, _gesto(t, 400, 1120, (560, clava, _frena), (760, PISA, _suave), (960, PISA, _suave), v=1.5), x, q, _rato(t, 540, 960), encima=True), x)
    c.balon(*q, t * .7 if t < 560 else 392 + max(0, t - 980) * .7)


def _doble_cano(c, at, df, po, t, n):
    """Dos caños seguidos: a uno y al que venía detrás."""
    x = _tramos(t, [(0, -60, 0), (420, 230, 0), (900, 720, 0), (1560, 1400, 0)])[0]
    bola = [(0, 110, 650), (400, 385, 650), (720, 690, 655), (880, 850, 650), (1200, 1180, 655), (1560, 1560, 650)]
    for p, px, pasa in ((c.mas.get('otro'), 1100, 1120), (df, 590, 620)):
        mira = {**ABIERTO, 'to': 40, 'pe': 14, 'ca': 54}
        pose = _vaiven(ABIERTO, {**ABIERTO, 'to': 20}, t, 260) if t < pasa - 180 else _poses(t, (pasa - 180, ABIERTO, _suave), (pasa + 60, mira, _frena), (pasa + 260, mira, _suave), (pasa + 480, LAMENTO, _suave))
        c.muneco(p, pose, px, 0, True)
        c.golpe(px, 640, t - pasa, 120)
    _huella(c, bola, t, 400, 420)
    c.muneco(at, _gesto(t, 250, 1160, (400, G.TOQUE, _acelera), (640, _corre(640, 1.2), _suave), (880, G.TOQUE, _acelera), v=1.2), x, -22)
    c.balon(*_pelota(t, bola), t * .8)


def _espuela(c, at, df, po, t, n):
    """De espaldas: un taconazo por detrás de la pierna y él mismo la va a buscar."""
    taco = POSES['talonazo']
    tx, ty = _hueso(at, taco, 'talon1', 470, 0, True)
    bola = [(0, 180, 650), (320, 330, 650), (500, 480, 650), (600, tx + 30, ty - 30), (980, 1110, 650, 30), (1480, 1390, 650)]
    x = _tramos(t, [(0, 470, 0), (640, 470, 0), (860, 540, 0), (1480, 1200, 0)])[0]
    c.muneco(df, _hasta(t, 620, lambda u: _vaiven(G.AGACHADO, {**G.AGACHADO, 'to': 34}, u, 220), (840, {**ABIERTO, 'ca': 34}, _frena), (1300, LAMENTO, _suave)), 820, 30, True)
    _huella(c, bola, t, 590, 300)
    if t < 800:
        c.muneco(at, _poses(t, (0, G.ESPERA, _suave), (320, {**G.TOQUE, 'to': 14}, _suave), (470, {**G.TOQUE, 'm1': 30, 'to': 16}, _suave), (600, taco, _acelera), (800, FRONTAL, _suave)), x, espejo=True)
    else:
        c.muneco(at, _poses(t, (800, FRONTAL, _suave), (980, _corre(980, 1.3), _suave)) if t < 980 else _corre(t, 1.3, to=18 if t > 1100 else 14), x, -16)
    c.balon(*_pelota(t, bola), t * .6)
    c.golpe(tx + 30, ty - 30, t - 600, 110)


def _suela(c, at, df, po, t, n):
    """La pisa, la arrastra hacia atrás y se va por el otro lado."""
    x = _tramos(t, [(0, 60, 0), (400, 440, 0), (820, 400, 0), (1450, 1120, 0)])[0]
    bola = [(0, 220, 650), (400, 640, 650), (520, 650, 650), (800, 440, 650), (930, 560, 690), (1450, 1290, 670)]
    q = _pelota(t, bola)
    c.muneco(df, _hasta(t, 500, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 240), (740, POSES['barrida'], _frena), (1150, POSES['barrida'], _suave), (1450, LAMENTO, _suave)),
             _mix(1020, 800, _frena((t - 500) / 260)), 40, True)
    c.polvo(740, 655, t - 600, 10)
    _huella(c, bola, t, 520, 300)
    pose = _gesto(t, 280, 1020, (420, PISA, _suave), (800, {**PISA, 'to': -6, 'm1': 30}, _suave), v=1.1)
    c.muneco(at, _con_pie(at, pose, x, q, _rato(t, 420, 820), encima=True), x, -14 * _suave((t - 820) / 200))
    c.balon(*q, -t * .5 if 520 < t < 800 else t * .5)


def _pasador(c, t, pose_arma: dict, pose_pega: dict, pega: float, x: float, corre: float = 260) -> dict:
    """La pose del que llega, se arma y la pone en `pega`."""
    if t < pega - 330:
        return _corre(t)
    return _poses(t, (pega - 330, _corre(pega - 330), _suave), (pega - 130, pose_arma, _suave), (pega, pose_pega, _acelera), (pega + 260, pose_pega, _suave), (pega + 620, G.ESPERA, _suave))


def _recibe(t: float, llega: float, v: float = 1.2) -> dict:
    """Corre al espacio, la baja con el pie en `llega` y sigue."""
    return _gesto(t, llega - 220, llega + 260, (llega, POSES['domina'], _suave), v=v)


def _rabona_pase(c, at, df, po, t, n):
    """Cruza la pierna por detrás de la de apoyo y la pone al otro lado."""
    pasa, pega = c.mas.get('cobrador'), 560
    x = _mix(-60, 300, _suave(t / 470))
    px, py = _hueso(pasa, POSES['rabona'], 'punta2', 300)
    b0 = (px + 40, py - 30)
    x2 = _mix(1050, 1180, _suave(t / 1300))
    pie = _hueso(at, POSES['domina'], 'punta1', _mix(1050, 1180, _suave(1240 / 1300)))
    bola = [(0, 100, 650), (pega - 120, b0[0], 650), (pega, *b0), (1240, pie[0] + 20, pie[1] - 30, 420 + 70 * (n % 2)), (1480, pie[0] + 130, 650)]
    c.muneco(df, _hasta(t, 620, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 260), (860, {**POSES['salto'], 'ca': -20}, _frena), (1180, G.AGACHADO, _suave), (1450, LAMENTO, _suave)),
             850, 50 * math.sin(math.pi * _01((t - 680) / 460)), True)
    if pega - 120 < t < pega + 260:                                # por dónde se cruza la pierna
        u = _01((t - pega + 120) / 200)
        _cinta(c, [(_mix(x - 190, px, _mix(0, u, i / 12)), 560 + 120 * math.sin(_mix(0, u, i / 12) * math.pi * .8)) for i in range(13)], ancho=30)
    c.muneco(pasa, _pasador(c, t, POSES['rabona_arma'], POSES['rabona'], pega, x), x)
    c.muneco(at, _recibe(t, 1240), x2)
    c.balon(*_pelota(t, bola), t * .6)
    c.golpe(*b0, t - pega, 130)


def _trivela_pase(c, at, df, po, t, n):
    """Con los tres dedos de afuera: sale abierta y se devuelve sola."""
    pasa, pega = c.mas.get('cobrador'), 540
    x = _mix(-80, 260, _suave(t / 460))
    px, py = _hueso(pasa, POSES['trivela'], 'punta1', 260)
    b0, llega = (px + 30, py - 30), 1260
    pie = _hueso(at, POSES['domina'], 'punta1', _mix(1050, 1190, _suave(llega / 1320)))

    def curva(u):                                                  # se abre hacia arriba y al final cae hacia adentro
        u = _01(u)
        return _mix(b0[0], pie[0] + 20, u) + 190 * math.sin(math.pi * u) * u, _mix(b0[1], pie[1] - 30, u) - (620 + 60 * (n % 2)) * math.sin(math.pi * u ** .8) * (1 - .45 * u)
    u = (t - pega) / (llega - pega)
    c.muneco(df, _hasta(t, 640, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 260), (900, MIRA_ARRIBA, _frena), (1400, LAMENTO, _suave)), 850 + 30 * _suave((t - 640) / 300), 0, True)
    c.muneco(at, _recibe(t, llega), _mix(1050, 1190, _suave(t / 1320)))
    if 0 < u < 1.4:
        _cinta(c, [curva(_mix(max(0, u - .7), u, i / 16)) for i in range(17)], ancho=26)
    c.muneco(pasa, _pasador(c, t, G.ARMADO, POSES['trivela'], pega, x), x)
    q = _pelota(t, [(0, 80, 650), (pega - 120, b0[0], 650), (pega, *b0)]) if t < pega else curva(u) if t < llega else _tramos(t, [(llega, pie[0] + 20, pie[1] - 30), (1480, pie[0] + 130, 650)])
    c.balon(*q, pega * .5 + (t - pega) * 1.2 if t > pega else t * .5)
    c.golpe(*b0, t - pega, 130)


def _sin_mirar(c, at, df, po, t, n):
    """Señala y mira para allá; la pelota sale para acá."""
    pasa, pega, x = c.mas.get('cobrador'), 640, 640
    mira = {**POSES['senala'], 'ca': -2, 'd1': 1, 'd2': 1}
    cruza = {**mira, 'm1': 34, 'r1': 20, 't1': -10}
    suelta = {**mira, 'm1': -30, 'r1': 20, 't1': 30, 'to': 8}
    bola = [(0, 800, 650), (pega - 120, 790, 650), (pega, 700, 648), (1040, 190, 650), (1480, 470, 650)]
    c.muneco(df, (_vaiven(G.ESPERA, G.AGACHADO, t, 240) if t < 300 else _poses(t, (300, _vaiven(G.ESPERA, G.AGACHADO, 300, 240), _suave), (460, FRONTAL, _suave))) if t < 460 else _poses(t, (460, FRONTAL, _suave), (740, TROPIEZA, _frena), (1100, VV.CAIDO, _suave)), _mix(1060, 1260, _suave((t - 420) / 460)), 24, t < 460)
    if c.s is not None and t > 260:                                # la mirada, a rayitas, hacia el lado que no es
        y = _hueso(pasa, mira, 'cara', x)[1]
        for i in range(round(7 * _01((t - 260) / 200))):
            a = 740 + i * 74 + (t / 9) % 26
            pygame.draw.line(c.s, VV.ROJO, c.m(a, y), c.m(a + 40, y), max(2, round(15 * c.z)))
    c.muneco(pasa, _poses(t, (0, G.ESPERA, _suave), (260, mira, _suave), (pega - 150, cruza, _suave), (pega, suelta, _acelera), (pega + 260, mira, _suave)), x)
    c.muneco(at, _gesto(t, 860, 1240, (1040, G.TOQUE, _suave), v=1.2), _tramos(t, [(0, -240, 0), (1040, 40, 0), (1480, 330, 0)])[0], -14)
    _huella(c, bola, t, pega, 260)
    c.balon(*_pelota(t, bola), -t * .7 if pega < t < 1040 else t * .6 if t > 1040 else 0)
    c.golpe(700, 640, t - pega, 120)


def _de_espalda(c, at, df, po, t, n):
    """Le llega por el aire y la pasa con la espalda."""
    pasa, pega, x = c.mas.get('cobrador'), 620, 420
    ex, ey = _hueso(pasa, POSES['espaldazo'], 'espalda', x, 0, True)
    pie = _hueso(at, POSES['domina'], 'punta1', _mix(1050, 1180, _suave(1240 / 1300)))
    bola = [(0, -160, 60), (pega, ex + 10, ey - 40, 140), (1240, pie[0] + 20, pie[1] - 30, 210), (1480, pie[0] + 130, 650)]
    c.muneco(df, _hasta(t, 700, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 260), (960, MIRA_ARRIBA, _frena), (1400, LAMENTO, _suave)), 850, 0, True)
    c.muneco(pasa, _poses(t, (0, MIRA_ARRIBA, _suave), (320, {**MIRA_ARRIBA, 'ca': -22}, _suave), (540, {**POSES['espaldazo'], 'to': 70}, _suave), (pega, POSES['espaldazo'], _suave), (760, {**POSES['espaldazo'], 'to': 48}, _frena), (1150, G.ESPERA, _suave)), x, espejo=True)
    c.muneco(at, _recibe(t, 1240), _mix(1050, 1180, _suave(t / 1300)))
    _huella(c, bola, t, pega, 280)
    c.balon(*_pelota(t, bola), t * .6)
    c.golpe(ex + 10, ey - 30, t - pega, 130)


def _tacos(c, at, df, po, t, n):
    """La pared: se la da, el otro se la devuelve de taco y sigue derecho."""
    pasa, pega, xp = c.mas.get('cobrador'), 700, 900
    taco = POSES['talonazo']
    tx, ty = _hueso(pasa, taco, 'talon1', xp, 20)
    bola = [(0, 190, 650), (300, 330, 648), (560, tx + 150, 650), (pega, tx - 30, ty - 30), (1020, 700, 650), (1160, 760, 650), (1480, 1230, 650)]
    c.muneco(pasa, _poses(t, (0, G.ESPERA, _suave), (460, G.ESPERA, _suave), (580, {**G.TOQUE, 'm1': 26}, _suave), (pega, taco, _acelera), (980, taco, _suave), (1250, G.ABRE, _suave)), xp, 20)
    c.muneco(df, _corre(t) if t < 480 else _poses(t, (480, _corre(480), _suave), (760, TROPIEZA, _frena), (1150, VV.CAIDO, _suave)), _llega(t, 820, 1560, 1130), 34, True)
    c.muneco(at, _gesto(t, 130, 560, (300, G.TOQUE, _acelera), v=1.2) if t < 860 else _gesto(t, 860, 1260, (1040, G.TOQUE, _suave), v=1.2), _tramos(t, [(0, 30, 0), (300, 160, 0), (1040, 540, 0), (1480, 1030, 0)])[0], -22)
    _huella(c, bola, t, pega, 240)
    c.balon(*_pelota(t, bola), t * .7 if t < 560 or t > 1020 else -t * .7)
    c.golpe(330, 640, t - 300, 90)
    c.golpe(tx - 30, ty - 30, t - pega, 120)


def _cuchara(c, at, df, po, t, n):
    """Mete el pie debajo y la pica por encima de todos."""
    pasa, pega = c.mas.get('cobrador'), 560
    x = _mix(-60, 240, _suave(t / 440))
    pala = {**G.TOQUE, 'm1': 66, 'r1': 24, 't1': -36, 'to': -16, 'pe': -8, 'ca': 6, 'bo': .8}
    px, py = _hueso(pasa, {**G.TOQUE, 'm1': 34, 'r1': 20}, 'punta1', 240)
    b0 = (px + 46, py - 20)
    pie = _hueso(at, POSES['domina'], 'punta1', _mix(1050, 1190, _suave(1340 / 1400)))
    bola = [(0, 100, 650), (pega - 120, b0[0], 650), (pega, *b0), (1340, pie[0] + 20, pie[1] - 30, 560 + 65 * (n % 2)), (1560, pie[0] + 130, 650)]
    c.muneco(df, _hasta(t, 640, lambda u: _vaiven(G.ESPERA, G.AGACHADO, u, 260), (900, {**POSES['una_mano'], 'altura': 0, 'ca': -30}, _frena), (1240, G.AGACHADO, _suave), (1500, LAMENTO, _suave)),
             830, 110 * math.sin(math.pi * _01((t - 700) / 520)), True)
    de = max(pega, t - 620)
    if t > pega + 40 and c.s is not None:                          # la parábola, a puntos
        for i in range(12):
            q = _pelota(_mix(de, t, i / 12), bola)
            pygame.draw.circle(c.s, VV.ROJO, c.m(*q), max(2, (5 + i * 1.1) * c.z * 1.4))
    c.muneco(pasa, _poses(t, (230, _corre(230), _suave), (430, G.ARMADO, _suave), (pega, {**G.TOQUE, 'm1': 34, 'r1': 20}, _acelera), (pega + 180, pala, _frena), (pega + 420, pala, _suave), (pega + 760, G.ESPERA, _suave)) if t > 230 else _corre(t), x)
    c.muneco(at, _recibe(t, 1340), _mix(1050, 1190, _suave(t / 1400)))
    c.balon(*_pelota(t, bola), pega * .5 - (t - pega) * .4 if t > pega else t * .5)
    c.golpe(b0[0], 660, t - pega, 110)
    c.polvo(b0[0], 690, t - pega, 7, 400)


ARRANQUES = {
    'elastica': (1450, CESPED, _elastica), 'croqueta': (1400, CESPED, _croqueta), 'arcoiris': (1500, CIELO, _arcoiris), 'foca': (1440, CIELO, _foca),
    'cola_vaca': (1450, CESPED, _cola_vaca), 'freno': (1450, CESPED, _freno), 'doble_cano': (1560, (750, 300, .30), _doble_cano), 'espuela': (1480, CESPED, _espuela),
    'suela': (1450, CESPED, _suela), 'rabona_pase': (1480, CIELO, _rabona_pase), 'trivela_pase': (1480, CIELO, _trivela_pase), 'sin_mirar': (1480, (570, 300, .30), _sin_mirar),
    'de_espalda': (1480, CIELO, _de_espalda), 'tacos': (1480, CESPED, _tacos), 'cuchara': (1560, CIELO, _cuchara),
    'cambio': (1500, LADO, _cambio), 'taco': (1400, LADO, _taco), 'raso': (1500, LADO, _raso), 'lateral': (1500, LADO, _lateral), 'saque_largo': (1550, LADO, _saque_largo),
    'dos_uno': (1500, LADO, _dos_uno), 'cano': (1400, LADO, _cano), 'sombrero': (1400, LADO, _sombrero), 'bicicleta': (1400, LADO, _bicicleta), 'ruleta': (1400, LADO, _ruleta),
    'gambeta': (1350, LADO, _gambeta), 'giro': (1280, LADO, _giro), 'mano': (1300, LADO, _mano), 'volea': (1180, LADO, _volea), 'filtrado': (1300, LADO, _filtrado),
    'rebote': (1080, LADO, _rebote), 'descaro': (1300, LADO, _descaro), 'pared': (1350, LADO, _pared), 'carrera': (1250, LADO, _carrera), 'robo': (1250, LADO, _robo),
    'zapatazo': (1200, LADO, _zapatazo), 'pecho': (1280, LADO, _pecho), 'banda': (1300, LADO, _banda), 'libre': (1380, LADO, _libre), 'cabezazo': (980, VV.AIRE, _cabezazo),
    'corner': (980 + MS_COBRA, VV.AIRE, _corner), 'centro': (980 + MS_COBRA, VV.AIRE, _centro), 'penal': (1230, LADO, _penal),
    'desborde': (2400, LADO, _desborde), 'pase': (1800, LADO, _pase),
    'entrada': (1250, VV.V.CAMARA_NORMAL, _entrada), 'agarron': (1100, LADO, _agarron), 'reclama': (1100, LADO, _reclama),
}


# ════════════════════════════════════════════════════════════ los desenlaces: t = 0 es cuando sale la pelota
def _alto(c, at, df, po, t, n):
    _arco(c)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (420, 700, -150, .6), (1100, 840, -420, .3)])
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (160, G.AGACHADO, _suave), (430, POSES['salto'], _frena), (800, G.AGACHADO, _suave), (1150, G.ESPERA, _suave)) if t < 1150
             else _vaiven(G.ESPERA, G.ABRE, t - 1150, 620), 430, 90 * math.sin(math.pi * _01((t - 160) / 560)))


def _afuera(c, at, df, po, t, n):
    _arco(c)
    _tira(c, po, t, (G.ESPERA, G.AGACHADO))
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (430, 1190, 330, .6), (1000, 1800, 250, .4)])


def _solo(c, at, df, po, t, n):
    _arco(c)
    _tiro_al_arco(c, t, [(0, 480, 760, 1.1), (460, 1180, 360, .55), (1000, 1800, 260, .4)])
    c.muneco(at, _poses(t, (0, G.PASADO, _suave), (520, G.PASADO, _suave), (900, LAMENTO, _suave)) if t < 900 else _vaiven(LAMENTO, LAMENTO2, t - 900), 420)


def _mordido(c, at, df, po, t, n):
    _arco(c)
    c.muneco(po, _vaiven(POSES['parado'], POSES['pose'], t, 700), 430)
    pica = abs(math.sin(t / 190)) * 70 * max(0, 1 - t / 1700)
    x, y = _tramos(t, [(0, 480, 800), (1700, 1240, 690), (2600, 1700, 680)])
    c.balon(x, y - pica - 30, t * .4, _mix(1.0, .6, t / 1700))


def _rebota(c, t: float, x: float, y: float, fin: tuple) -> None:
    """La pelota pega en el fierro en (x, y) y vuelve hacia el que mira."""
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (400, x, y, .6), (1000, *fin, 1.2)], 1.1)
    c.golpe(x, y, t - 400, 330, VV.ROJO)
    c.golpe(x, y, t - 460, 200)


def _tiembla(t: float) -> float:
    q = t - 400
    return 30 * math.exp(-q / 190) * math.sin(q / 17) if q > 0 else 0


def _palo(c, at, df, po, t, n):
    _arco(c, _tiembla(t))
    _tira(c, po, t, (G.ABRE, G.ABRE2), corre=230)
    _rebota(c, t, POSTE_D, 250, (640, 1120))


def _travesano(c, at, df, po, t, n):
    _arco(c, _tiembla(t))
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (120, G.AGACHADO, _suave), (400, POSES['salto'], _frena), (820, G.AGACHADO, _suave), (1200, G.ABRE, _suave)) if t < 1200
             else _vaiven(G.ABRE, G.ABRE2, t - 1200, 520), 380, 100 * math.sin(math.pi * _01((t - 120) / 600)))
    _rebota(c, t, 760, TRAVESANO, (980, 1120))


def _enreda(c, at, df, po, t, n):
    c.muneco(at, VV._cae(t + 200, 560), _mix(180, 560, _frena(t / 800)))
    c.balon(*_tramos(t, [(0, 400, 650), (360, 640, 650), (620, 700, 480), (900, 900, 650), (1500, 1050, 650)]), t * .6)
    c.golpe(620, 640, t - 360, 150)
    if t > 1000:
        c.mareo(560, 330, t)


def _lejos(c, at, df, po, t, n):
    _arco(c)
    c.muneco(po, _vaiven(POSES['senala'], POSES['parado'], t, 800), 430)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.4), (700, 1330, -40, .5), (1500, 1800, -330, .3)], .5)


def _vuela(c, at, df, po, t, n):
    _arco(c)
    lado = -1 if n % 2 else 1
    mx, my = _tira(c, po, t, (G.ALZA_PUNO, G.BAJA_PUNO), lado, 430 if lado > 0 else 760, 210, 40)
    _tiro_al_arco(c, t, [(0, 640, 1000, 1.5), (420, mx, my, .62), (900, mx + lado * 420, my - 260, .7), (1300, mx + lado * 900, my + 100, .8)])
    c.golpe(mx, my, t - 420, 300)


def _achica(c, at, df, po, t, n):
    _arco(c)
    x = 560
    c.muneco(po, _poses(t, (0, G.AGACHADO, _suave), (300, G.ABRE, _frena), (900, G.ABRE2, _suave), (1300, G.ALZA_PUNO, _frena)) if t < 1300
             else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 1300), x)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (330, x + 60, 380, .9), (800, 1150, 820, 1.2), (1100, 1600, 900, 1.2)])
    c.golpe(x + 60, 400, t - 330, 210)


def _bloca(c, at, df, po, t, n):
    _arco(c)
    x, suelta = 480, n % 2                                         # a veces, en dos tiempos
    abraza = {**G.AGACHADO, 'b1': 40, 'c1': 95, 'b2': 40, 'c2': 95, 'to': 14, 'ca': 6}
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (400, abraza, _frena)) if t < 400 else _vaiven(abraza, {**abraza, 'to': 8, 'ca': -4}, t - 400, 700), x)
    claves = [(0, 200, 1000, 1.5), (400, x + 90, 370, .72)]
    if suelta:
        claves += [(620, x + 170, 230, .72), (860, x + 90, 370, .72)]
    _tiro_al_arco(c, t, claves, .8 if t < 860 else 0)
    c.golpe(x + 90, 370, t - 400, 210)


def _despeja(c, at, df, po, t, n):
    c.rapidas(t, .6)
    c.muneco(at, _corre(t) if t < 380 else _poses(t, (380, _corre(380), _suave), (640, G.PALOMITA0, _frena), (1100, LAMENTO, _suave)) if t < 1100 else _vaiven(LAMENTO, LAMENTO2, t - 1100),
             VV._llega(t, 900, 60, 430))
    c.muneco(df, _poses(t, (0, _corre(100), _suave), (300, POSES['barrida'], _frena), (1100, POSES['barrida'], _suave), (1550, G.ALZA_PUNO, _suave)) if t < 1550
             else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 1550), VV._llega(t, 600, 1560, 930), espejo=True)
    c.polvo(900, 690, t - 280, 16)
    c.balon(*_tramos(t, [(0, 380, 650), (380, 690, 645), (900, -300, -160)]), t * .7)
    c.golpe(690, 620, t - 380, 230)


def _roba(c, at, df, po, t, n):
    """Se la saca del pie y sale jugando para el otro lado."""
    c.rapidas(t, .4)
    c.muneco(at, _corre(t) if t < 460 else _poses(t, (460, _corre(460), _suave), (800, VV.PROTESTA, _suave)) if t < 800 else _vaiven(VV.PROTESTA, LAMENTO, t - 800, 700),
             VV._llega(t, 800, 120, 820))
    x = _tramos(t, [(0, 1560, 0), (460, 840, 0), (1500, 380, 0)])[0]
    c.muneco(df, _corre(t, 1.2), x, espejo=True)
    c.balon(*(_tramos(t, [(0, 420, 650), (460, 700, 650)]) if t < 460 else (x - 150 - 60 * abs(math.sin(t / 240)), 650)), -t * .6)
    c.golpe(700, 620, t - 460, 200)


def _corta(c, at, df, po, t, n):
    """Lee el pase y aparece en el medio."""
    c.muneco(at, _poses(t, (0, G.TOQUE, _suave), (500, G.TOQUE, _suave), (900, LAMENTO, _suave)) if t < 900 else _vaiven(LAMENTO, LAMENTO2, t - 900), 330)
    c.muneco(df, _corre(t, 1.25) if t < 480 else _poses(t, (480, _corre(600), _suave), (640, POSES['domina'], _frena), (1300, POSES['domina'], _suave), (1600, POSES['senala'], _suave)),
             VV._llega(t, 560, 1600, 860), espejo=True)
    c.balon(*_tramos(t, [(0, 500, 645), (480, 720, 620), (700, 720, 500), (1000, 700, 650)]), t)
    c.golpe(720, 610, t - 480, 190)


def _linea(c, at, df, po, t, n):
    """Al portero ya lo pasó: la saca un defensor en la raya."""
    _arco(c)
    c.muneco(po, VV.CAIDO, 0)
    c.muneco(df, _corre(t) if t < 260 else _poses(t, (260, _corre(260), _suave), (480, POSES['barrida'], _frena), (1200, POSES['barrida'], _suave), (1650, G.ALZA_PUNO, _suave)) if t < 1650
             else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 1650), VV._llega(t, 520, 1500, 830), espejo=True)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.4), (480, 600, 640, .65), (900, 500, 100, 1.1), (1300, 300, -500, 1.4)])
    c.golpe(600, 620, t - 480, 280)


def _arriba(c, at, df, po, t, n):
    for p, x, alto in ((at, 420, 20), (df, 830, 80)):
        pose = _poses(t, (0, G.AGACHADO, _suave), (330, G.ARQUEADO, _frena), (520, POSES['cabezazo'], _acelera), (950, G.AGACHADO, _suave), (1300, LAMENTO if p is at else G.ALZA_PUNO, _suave))
        c.muneco(p, pose, x, alto * math.sin(math.pi * _01(t / 900)), p is df)
    c.balon(*_tramos(t, [(0, 100, -300), (520, 640, 85), (1000, -300, -160)]), t * .6)
    c.golpe(640, 85, t - 520, 200)


def _resbala(c, at, df, po, t, n):
    c.muneco(at, _poses(t, (0, G.ARMADO, _suave), (300, G.VOLTEO, _frena), (640, VV.CAIDO, _acelera)) if t < 640 else VV._cae(t, 0), 460)
    c.balon(*_tramos(t, [(0, 640, 650), (300, 660, 640), (1000, 1500, -260)]), t)
    c.polvo(560, 690, t - 300, 16)


def _suelo(c, at, df, po, t, n):
    VV._g_falta(c, df, at, t + 380, n)


def _amarilla(c, at, df, po, t, n):
    VV._g_tarjeta(c, df, c.mas.get('arbitro'), t, n)


def _roja(c, at, df, po, t, n):
    VV._g_tarjeta(c, df, c.mas.get('arbitro'), t, n, True)


PUNOS = {**POSES['salto'], 'b1': 168, 'c1': 14, 'a1': 0, 'b2': 174, 'c2': 14, 'a2': 0, 'ca': -18, 'to': -8}
PATADA = {**G.ABRE, 'm1': 82, 'r1': 4, 't1': 0, 'to': -18, 'pe': -10}
ESCUDO = {**POSES['salto'], 'b1': -16, 'c1': 30, 'b2': 16, 'c2': 30, 'to': -16, 'ca': 18}


def _doble_palo(c, at, df, po, t, n):
    _arco(c, _tiembla(t) + _tiembla(t - 420))
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (200, G.AGACHADO, _suave), (420, G.ABRE, _frena), (780, G.ABRE2, _suave), (1300, LAMENTO, _suave)), 400)
    for x, y, ms in ((POSTE_I, 280, 400), (POSTE_D, 330, 820)):
        c.golpe(x, y, t - ms, 330, VV.ROJO)
        c.golpe(x, y, t - ms - 60, 200)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (400, POSTE_I, 280, .62), (820, POSTE_D, 330, .62), (1400, 620, 640, 1.0)], 1.1)


def _red_lateral(c, at, df, po, t, n):
    """La red se mueve y parece gol, pero es por fuera."""
    _arco(c)
    if c.s is not None:
        infla = 50 * math.exp(-max(0, t - 450) / 260) * math.sin(max(0, t - 450) / 45)
        x1, fondo = POSTE_D, POSTE_D + 340
        for i in range(8):
            u = i / 7
            pygame.draw.line(c.s, (120, 120, 120), c.m(x1, _mix(TRAVESANO, VV.SUELO, u)), c.m(fondo + infla, _mix(120, VV.SUELO - 40, u)), 2)
            pygame.draw.line(c.s, (120, 120, 120), c.m(_mix(x1, fondo + infla, u), _mix(TRAVESANO, 120, u)), c.m(_mix(x1, fondo + infla, u), _mix(VV.SUELO, VV.SUELO - 40, u)), 2)
    _tira(c, po, t, (G.ESPERA, G.AGACHADO), corre=230)
    c.muneco(at, _poses(t, (0, G.PASADO, _suave), (450, G.ALZA_PUNO, _frena), (950, G.ALZA_PUNO, _suave), (1250, LAMENTO, _suave)), -180)
    _tiro_al_arco(c, t, [(0, 60, 1000, 1.5), (450, POSTE_D + 210, 420, .65), (800, POSTE_D + 240, 620, .65), (2000, POSTE_D + 230, 660, .65)], .2)
    c.golpe(POSTE_D + 210, 420, t - 450, 220)


def _doble_atajada(c, at, df, po, t, n):
    """La tapa, le queda al que venía y la vuelve a tapar."""
    _arco(c)
    if t < 620:
        c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (150, G.AGACHADO, _suave), (330, G.ABRE, _frena), (620, G.AGACHADO, _suave)), 300)
    else:
        _tira(c, po, t - 620, (G.ALZA_PUNO, G.BAJA_PUNO), 1, 300, 210)
    mano = c.parte(po, _lanza(430, G.ALZA_PUNO), 'mano2', 510) if po is not None else (800, 210)
    _tiro_al_arco(c, t, [(0, 100, 1000, 1.5), (330, 340, 370, .72), (750, 120, 760, 1.0), (1040, mano[0], mano[1], .65), (1500, mano[0] + 380, mano[1] - 280, .7), (2000, 1800, -300, .8)], .8)
    c.golpe(340, 370, t - 330, 220)
    c.golpe(120, 760, t - 750, 190)
    c.golpe(*mano, t - 1040, 280)


def _punos(c, at, df, po, t, n):
    _arco(c)
    x = 440
    alza = 110 * math.sin(math.pi * _01((t - 130) / 640))
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (170, G.AGACHADO, _suave), (420, PUNOS, _frena), (700, PUNOS, _suave), (1000, G.AGACHADO, _suave), (1400, G.ALZA_PUNO, _frena)), x, alza)
    mano = c.parte(po, PUNOS, 'mano2', x) if po is not None else (x, 100)
    mx, my = mano[0], mano[1] - 110
    c.golpe(mx, my, t - 420, 300)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (420, mx, my, .65), (800, mx - 400, my - 210, .8), (1300, -120, 640, 1.0)], .8)


def _pie(c, at, df, po, t, n):
    _arco(c)
    x = 330
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (150, G.AGACHADO, _suave), (380, PATADA, _frena), (900, PATADA, _suave), (1400, G.ALZA_PUNO, _suave)), x)
    pie = c.parte(po, PATADA, 'suela1', x) if po is not None else (640, 560)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (380, pie[0] + 40, pie[1], .75), (800, 1150, 150, .8), (1300, 1800, -200, .9)])
    c.golpe(pie[0] + 40, pie[1], t - 380, 260)


def _unas(c, at, df, po, t, n):
    _arco(c)
    mx, my = _tira(c, po, t, (G.ESPERA, G.AGACHADO), 1, 330, 250)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (430, mx + 30, my - 40, .62), (850, POSTE_D + 140, my - 60, .62), (1400, POSTE_D + 420, my + 260, .7), (2000, POSTE_D + 520, 660, .7)], .8)
    c.golpe(mx + 30, my - 20, t - 430, 130)


def _bloqueo(c, at, df, po, t, n):
    c.muneco(at, _poses(t, (0, G.PASADO, _suave), (600, G.PASADO, _suave), (900, LAMENTO, _suave)) if t < 900 else _vaiven(LAMENTO, LAMENTO2, t - 900), 250)
    c.muneco(df, _poses(t, (0, G.AGACHADO, _suave), (300, ESCUDO, _frena), (800, ESCUDO, _suave), (1100, G.AGACHADO, _suave), (1500, G.ALZA_PUNO, _frena)),
             930 + 60 * _01((t - 330) / 200), 60 * math.sin(math.pi * _01((t - 100) / 600)), True)
    c.balon(*_tramos(t, [(0, 440, 640), (330, 840, 380), (650, 640, 200), (1000, 540, 650), (1250, 500, 560), (1500, 470, 650)]), t * .7)
    c.golpe(850, 380, t - 330, 280)


def _al_aire(c, at, df, po, t, n):
    """Le tira con todo y la pelota pasa de largo."""
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 280), 1220, espejo=True)
    c.muneco(at, _poses(t, (0, G.ARMADO, _suave), (320, G.ARMADO, _suave), (480, {**POSES['volea'], 'altura': 0}, _acelera), (760, G.VOLTEO, _frena), (1100, VV.CAIDO, _acelera)), 560)
    c.balon(*_tramos(t, [(0, 260, 650), (1700, 1560, 650)]), t * .7)
    if c.s is not None and 380 < t < 900:                          # el viento del pie que no pega
        for r in (150, 200):
            pts = [c.m(640 + r * math.cos(k / 10), 520 + r * math.sin(k / 10)) for k in range(-10, 13)]
            pygame.draw.lines(c.s, TINTA, False, pts, max(2, round(12 * c.z)))


def _companero(c, at, df, po, t, n):
    otro = c.mas.get('compa')
    c.muneco(at, _poses(t, (0, G.PASADO, _suave), (600, G.PASADO, _suave), (900, LAMENTO, _suave)) if t < 900 else _vaiven(LAMENTO, LAMENTO2, t - 900), 250)
    c.muneco(df, _vaiven(G.ESPERA, G.AGACHADO, t, 280), 1280, espejo=True)
    c.muneco(otro, G.ESPERA if t < 330 else _poses(t, (330, G.ESPERA, _suave), (520, {**G.AGACHADO, 'to': 44, 'ca': 24}, _frena), (1300, {**G.AGACHADO, 'to': 44, 'ca': 24}, _suave),
                                                   (1600, VV.PROTESTA, _suave)), 870 + 70 * _01((t - 330) / 200))
    c.balon(*_tramos(t, [(0, 440, 640), (330, 800, 420), (650, 660, 300), (1000, 620, 650), (1250, 600, 570), (1500, 590, 650)]), t * .7)
    c.golpe(810, 420, t - 330, 270, VV.ROJO)


def _chilena_defensa(c, at, df, po, t, n):
    c.muneco(at, _corre(t) if t < 500 else _poses(t, (500, _corre(500), _suave), (900, LAMENTO, _suave)) if t < 900 else _vaiven(LAMENTO, LAMENTO2, t - 900), _llega(t, 800, -20, 300))
    chilena = {**POSES['chilena'], 'altura': 40}
    c.muneco(df, _poses(t, (0, G.AGACHADO, _suave), (220, G.VOLTEO, _frena), (430, chilena, _acelera), (650, {**chilena, 'to': -118}, _suave),
                        (1000, VV.CAIDO, _acelera), (1700, VV.CAIDO, _suave), (2100, G.AGACHADO, _suave)), 920)
    pie = c.parte(df, chilena, 'suela1', 920) if df is not None else (780, 200)
    c.balon(*_tramos(t, [(0, 1420, 260), (430, pie[0], pie[1]), (850, 180, 40), (1300, 40, 640)]), t * .7)
    c.golpe(pie[0], pie[1], t - 430, 200)


def _se_cae(c, at, df, po, t, n):
    """La pisa por encima, se le van los pies y la pelota lo remata en la cabeza."""
    aire = POSES['patas_arriba']
    x = _tramos(t, [(0, 200, 0), (300, 470, 0), (900, 620, 0)])[0]
    cx, cy = _hueso(at, VV.CAIDO, 'coronilla', 620)
    bola = [(0, 380, 650), (300, 560, 650), (430, 640, 650), (560, 720, 640), (1180, cx, cy - 44, 420), (1520, cx - 250, 650, 90), (2100, cx - 420, 650, 0)]
    c.polvo(620, 690, t - 860, 18)
    q = _pelota(t, bola)
    pose = _poses(t, (200, _corre(200), _suave), (330, PISA, _suave), (560, {**aire, 'altura': 150}, _frena), (720, {**aire, 'altura': 130}, _suave), (900, VV.CAIDO, _acelera), (1180, VV.CAIDO, _suave),
                  (1260, {**VV.CAIDO, 'ca': 26}, _frena), (1500, VV.CAIDO, _suave)) if 200 < t < 1500 else _corre(t) if t <= 200 else _vaiven(VV.CAIDO, {**VV.CAIDO, 'to': -38, 'ca': -8, 'm2': 122}, t - 1500, 520)
    c.muneco(at, _con_pie(at, pose, x, q, _rato(t, 320, 400, 90), encima=True), x)
    c.balon(*q, t * .6)
    c.golpe(620, 640, t - 880, 130)
    c.golpe(cx, cy - 20, t - 1180, 110, VV.ROJO)
    if t > 1300:
        c.mareo(cx, cy - 50, t)


TECHO = (400, 205, .29)                         # el arco visto con cielo por encima


def _techo(c, at, df, po, t, n):
    """Cae encima del arco: el techo de la red se hunde y la pelota se queda ahí, a mirar."""
    _arco(c)
    x = 640 - 420 * (n % 2)
    hunde = 46 * _frena((t - 760) / 120) * (1 + .5 * math.exp(-max(0, t - 760) / 200) * math.cos(max(0, t - 760) / 55)) if t > 760 else 0
    fondo = TRAVESANO - 120
    if c.s is not None:                                            # el techo, que se va hacia atrás
        def cede(px, v):
            return _mix(TRAVESANO, fondo, v) + hunde * max(0, 1 - abs(px - x) / 330) * math.sin(math.pi * min(1, v + .25))
        for i in range(17):
            a = i / 16
            pygame.draw.lines(c.s, (130, 130, 130), False, [c.m(_mix(_mix(POSTE_I, POSTE_D, a), 400, .09 * v), cede(_mix(POSTE_I, POSTE_D, a), v)) for v in (0, .33, .66, 1)], 2)
        for v in (.33, .66, 1):
            pygame.draw.lines(c.s, (130, 130, 130) if v < 1 else TINTA, False, [c.m(_mix(_mix(POSTE_I, POSTE_D, i / 16), 400, .09 * v), cede(_mix(POSTE_I, POSTE_D, i / 16), v)) for i in range(17)], 2 if v < 1 else 4)
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (160, G.AGACHADO, _suave), (430, {**POSES['salto'], 'ca': -24}, _frena), (760, {**G.AGACHADO, 'ca': -30, 'to': 2}, _suave), (1050, {**G.ESPERA, 'ca': -36, 'to': -8}, _suave),
                        (1500, {**G.ESPERA, 'ca': -36, 'to': -8}, _suave), (1800, POSES['senala'], _suave)), 400, 90 * math.sin(math.pi * _01((t - 160) / 560)))
    y = TRAVESANO - 92
    q = _pelota(t, [(0, 200, 1000), (430, x - 60, -250), (760, x, y + 30, 40), (980, x + 26, y + 20, 46), (1400, x + 40, y + 34)])
    s, _ = _tramos(t, [(0, 1.5, 0), (430, .62, 0), (760, .55, 0)])
    c.balon(*q, min(t, 1400) * .8, s)
    c.golpe(x, y + 30, t - 760, 150)


def _burla(c, at, df, po, t, n):
    """Él sigue con sus bicicletas; la pelota ya va para el otro lado."""
    roba, cae = 640, 1180
    paso = (t % 400) / 400
    baila = VV.E.intermedia(PATA_A, PATA_B, .5 - .5 * math.cos(paso * math.pi * 2))
    xd = _tramos(t, [(0, 1180, 0), (roba, 900, 0), (1000, 640, 0), (2300, -240, 0)])[0]
    q = _tramos(t, [(0, 640, 650), (roba, 640, 650), (900, 560, 650)]) if t < 900 else (_mix(560, xd - 150, _01((t - 900) / 260)), 650)
    toca = {**G.TOQUE, 'to': 22}
    if c.s is not None and t < cae - 100:                          # la pierna que pasa por encima, aunque ya no haya pelota
        for i, desde in enumerate((paso, paso + .5)):
            _cinta(c, [(640 + 125 * math.cos(desde * 2 * math.pi + k / 8), 610 + 70 * math.sin(desde * 2 * math.pi + k / 8)) for k in range(12)], VV.ROJO if t < roba else (150, 150, 150), 16)
    atras = lambda: c.muneco(df, _con_pie(df, _gesto(t, roba - 300, 1000, (roba, toca, _acelera), (roba + 120, toca, _suave)) if t > roba - 300 else _corre(t, .8), xd, q, _rato(t, roba - 20, roba + 60), espejo=True), xd, 40, True)
    atras()
    c.muneco(at, baila if t < cae else _poses(t, (cae, VV.E.intermedia(PATA_A, PATA_B, .5 - .5 * math.cos((cae % 400) / 200 * math.pi)), _suave), (cae + 180, {**G.ESPERA, 'ca': 40, 'to': 20}, _suave), (cae + 420, {**G.ESPERA, 'ca': 40, 'to': 20}, _suave),
                                              (cae + 640, LAMENTO, _frena)) if t < cae + 640 else _vaiven(LAMENTO, LAMENTO2, t - cae - 640), 470)
    c.balon(*q, -max(0, t - roba) * .7)
    c.golpe(640, 640, t - roba, 110)
    if cae + 150 < t < cae + 1100:
        c.cosa('signo', 640, 60, .5 * _frena((t - cae - 150) / 160))


def _barrida(c, at, df, po, t, n):
    """Se tira desde lejos, le saca la pelota limpia y el otro la salta."""
    llega = 520
    xd = _tramos(t, [(0, 1560, 0), (200, 1330, 0), (llega, 860, 0), (820, 690, 0), (1000, 660, 0)])[0]
    bola = [(0, 260, 650), (llega, 640, 650), (900, -40, 560, 60), (1300, -400, 300)] if n % 2 == 0 else [(0, 260, 650), (llega, 640, 650), (820, 460, 650), (1300, 430, 650), (1900, 300, 650)]
    salta = math.sin(math.pi * _01((t - llega + 60) / 520))
    c.rapidas(t, .6 * (1 - _01((t - 600) / 300)))
    if c.s is not None and t > 260:                                # la huella de la barrida en el pasto
        _cinta(c, [(_mix(1400, xd + 60, i / 12), 684) for i in range(13)], (120, 120, 120), 14)
    c.polvo(xd + 130, 690, (t - 240) % 260 if 240 < t < 900 else -1, 12, 260)
    c.muneco(df, _poses(t, (0, _corre(60, 1.3), _suave), (200, _corre(260, 1.3), _suave), (400, POSES['barrida'], _frena), (1050, POSES['barrida'], _suave), (1300, G.AGACHADO, _suave), (1550, G.ALZA_PUNO, _frena)) if t < 1550
             else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 1550), xd, espejo=True)
    c.muneco(at, _gesto(t, llega - 100, 1000, (llega + 60, POSES['salto'], _frena), (700, POSES['salto'], _suave), (860, {**G.AGACHADO, 'to': 34}, _suave)) if t < 1000 else _poses(t, (1000, _corre(1000), _suave), (1250, VV.PROTESTA, _suave)) if t < 1250
             else _vaiven(VV.PROTESTA, LAMENTO, t - 1250, 700), _tramos(t, [(0, 80, 0), (llega, 460, 0), (960, 900, 0), (1250, 1130, 0)])[0], 80 * salta)
    c.balon(*_pelota(t, bola), t * .6 if t < llega else -t * .7)
    c.golpe(650, 640, t - llega, 150)


def _escorpion_po(c, at, df, po, t, n):
    """Se tira de cabeza hacia delante y la saca con los dos talones por encima de la espalda."""
    _arco(c)
    pose, x = {**POSES['escorpion'], 'altura': 190}, 470
    tx, ty = _hueso(po, pose, 'talon1', x)
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (170, G.AGACHADO, _suave), (330, {**G.PALOMITA, 'altura': 170}, _frena), (480, pose, _acelera), (660, pose, _suave), (900, {**G.PALOMITA, 'altura': 0, 'to': 84, 'pe': 78}, _acelera),
                        (1200, {**G.PALOMITA, 'altura': 0, 'to': 84, 'pe': 78}, _suave), (1550, G.AGACHADO, _suave), (1850, G.ALZA_PUNO, _frena)) if t < 1850 else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 1850),
             x - 60 * (1 - _suave(t / 400)))
    c.polvo(x, 690, t - 880, 12)
    if 420 < t < 800:                                              # el latigazo de las piernas
        u = _01((t - 420) / 110)
        _cinta(c, [(tx - 40 - 190 * math.cos(u * i / 12 * 1.9), ty + 190 - 190 * math.sin(u * i / 12 * 1.9)) for i in range(13)], ancho=34)
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (480, tx - 20, ty - 34, .66), (900, tx - 330, ty - 420, .85), (1400, -500, 300, 1.2)])
    c.golpe(tx - 20, ty - 34, t - 480, 130)


def _con_la_cara(c, at, df, po, t, n):
    """Le rebota en plena cara: atajada es atajada."""
    _arco(c)
    x, echa = 430, {**G.ABRE, 'to': -30, 'pe': -12, 'ca': -52, 'bo': 1}
    cx, cy = _hueso(po, G.ABRE, 'cara', x)
    c.muneco(po, _poses(t, (0, G.ESPERA, _suave), (200, G.AGACHADO, _suave), (380, G.ABRE, _frena), (400, G.ABRE, _suave), (500, echa, _frena), (760, {**POSES['patas_arriba'], 'altura': 30}, _suave), (960, VV.CAIDO, _acelera), (1250, VV.CAIDO, _suave)) if t < 1250
             else _vaiven(VV.CAIDO, {**VV.CAIDO, 'ca': 22, 'to': -18}, t - 1250, 420), x - 70 * _frena((t - 400) / 500))
    _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (400, cx + 24, cy, .74), (900, cx + 330, cy - 250, .85), (1400, 1250, 640, 1.0), (2000, 1700, 660, 1.0)], .9)
    c.golpe(cx + 24, cy, t - 400, 170, VV.ROJO)
    c.polvo(x - 60, 690, t - 950, 14)
    if t > 1050:
        qx, qy = _hueso(po, VV.CAIDO, 'coronilla', x - 70)
        c.mareo(qx, qy - 40, t)


def _una_mano(c, at, df, po, t, n):
    """La baja del cielo con una sola mano, la otra en la cintura, y después la presume."""
    _arco(c)
    x = 440
    alza = {**POSES['una_mano'], 'altura': 0}
    muestra = {**POSES['tarjeta'], 'manos': ('puño', 'abierta'), 'b1': -50, 'c1': 94, 'a1': 1}
    sube = 80 * math.sin(math.pi * _01((t - 180) / 620))

    def pose(u):
        return _poses(u, (0, G.ESPERA, _suave), (190, G.AGACHADO, _suave), (440, alza, _frena), (640, alza, _suave), (840, {**G.AGACHADO, 'b2': 120, 'c2': 30, 'a2': 0, 'manos': ('puño', 'abierta')}, _suave),
                      (1150, muestra, _suave), (1500, {**muestra, 'to': -6, 'ca': -6}, _suave))
    mano = lambda u: _hueso(po, pose(u), 'mano2', x, 80 * math.sin(math.pi * _01((u - 180) / 620)))
    c.muneco(po, pose(t), x, sube)
    mx, my = mano(min(t, 1500) if t > 440 else 440)
    if t < 440:
        _tiro_al_arco(c, t, [(0, 200, 1000, 1.5), (440, mx + 8, my - 44, .7), (441, mx + 8, my - 44, .7)])
    else:
        c.balon(mx + 8, my - 44, 352 + (max(0, t - 1150) * .5 if n % 2 else 0), .7)         # a veces la hace girar en la palma
    c.golpe(mx + 8, my - 40, t - 440, 130)
    if t > 1250:
        c.estrella(mx + 120, my - 110, 46 * abs(math.sin(t / 260)), PAPEL, 4, t / 500)


TARJETA = (690, 95, .4)
DESENLACES = {
    'doble_palo': (FRENTE, _doble_palo), 'red_lateral': (FRENTE, _red_lateral), 'doble_atajada': (FRENTE, _doble_atajada), 'punos': (FRENTE, _punos), 'pie': (FRENTE, _pie),
    'unas': (FRENTE, _unas), 'bloqueo': (LADO, _bloqueo), 'al_aire': (LADO, _al_aire), 'companero': (LADO, _companero), 'chilena_defensa': (LADO, _chilena_defensa),
    'alto': (FRENTE, _alto), 'afuera': (FRENTE, _afuera), 'solo': (FRENTE, _solo), 'mordido': (FRENTE, _mordido), 'palo': (FRENTE, _palo), 'travesano': (FRENTE, _travesano),
    'enreda': (LADO, _enreda), 'lejos': (FRENTE, _lejos), 'vuela': (FRENTE, _vuela), 'achica': (FRENTE, _achica), 'bloca': (FRENTE, _bloca), 'despeja': (LADO, _despeja),
    'roba': (LADO, _roba), 'corta': (LADO, _corta), 'linea': (FRENTE, _linea), 'arriba': (VV.AIRE, _arriba), 'resbala': (LADO, _resbala), 'falta': (VV.V.CAMARA_NORMAL, _suelo),
    'amarilla': (TARJETA, _amarilla), 'roja': (TARJETA, _roja),
    'se_cae': (CESPED, _se_cae), 'techo': (TECHO, _techo), 'burla': (CESPED, _burla), 'barrida': (CIELO, _barrida), 'escorpion_po': (FRENTE, _escorpion_po),
    'con_la_cara': (FRENTE, _con_la_cara), 'una_mano': ((400, 180, .275), _una_mano),
}


# ════════════════════════════════════════════════════════════ cuando no pasa nada
def _g_toque(c, a, b, t, n):
    """Dos compañeros se la pasan y el rival mira."""
    u, va = (t % 2400) / 1200, (t % 2400) < 1200
    socio, k = c.mas.get('socio'), u % 1
    toca = lambda ms: _poses(ms, (0, G.TOQUE, _suave), (260, G.ESPERA, _suave), (1000, G.ESPERA, _suave), (1200, G.TOQUE, _suave))
    c.muneco(b, _vaiven(G.ESPERA, G.AGACHADO, t, 300), 690 + 150 * math.sin(t / 382 / 2 - 1.2), espejo=not va)
    c.muneco(a, toca(t % 2400) if va else toca(t % 1200) if k > .8 else G.ESPERA, 200)
    c.muneco(socio, toca(t % 1200) if (k > .8 if va else True) else G.ESPERA, 1180, espejo=True)
    x = _mix(370, 1010, _suave(k))
    c.balon(x if va else 1380 - x, 650 - 60 * math.sin(k * math.pi), t * (.6 if va else -.6))


def _g_saque(c, a, b, t, n):
    """El portero la pone en juego."""
    t %= 3600
    c.muneco(a, _vaiven(POSES['senala'], POSES['pose'], t, 500) if t < 1000 else _patea(t - 1000, 500, 900, POSES['pose']), 100 + 370 * _suave((t - 1000) / 900))
    c.balon(*_tramos(t, [(0, 640, 652), (1900, 640, 645), (2350, 1650, -420)]), max(0, t - 1900))
    c.golpe(640, 630, t - 1900, 200)


def _g_forcejeo(c, a, b, t, n):
    """Hombro con hombro por la pelota."""
    c.rapidas(t, .7)
    e = 24 * math.sin(t / 170)
    c.muneco(b, _corre(t + 120, 1.1, to=26, bo=.7), 470 + e)
    c.muneco(a, _corre(t, 1.1, to=6, bo=.5), 690 + e * .6)
    c.balon(930 + 70 * abs(math.sin(t / 310)), 650, t * .6)
    c.golpe(580, 330, t % 1100 - 200, 110)
    c.gotas(700, 140, t, 2)


def _g_domina(c, a, b, t, n):
    """La duerme mientras el rival lo mide."""
    u = (t % 820) / 820
    c.muneco(b, _vaiven(G.ESPERA, G.AGACHADO, t, 280), 1120 + 50 * math.sin(t / 500), espejo=True)
    c.muneco(a, VV.E.intermedia(POSES['domina'], G.ESPERA, math.sin(u * math.pi)), 520)
    c.balon(690, 560 - 260 * math.sin(u * math.pi), t * .3)


def _g_malabares(c, a, b, t, n):
    """Pie, rodilla y cabeza: la pelota no toca el piso."""
    x, ms = 560, 430
    pie, rodilla, cabeza = {**POSES['domina'], 'm1': 48, 'r1': 34}, {**POSES['domina'], 'm1': 92, 'r1': 96, 't1': 20}, {**G.ESPERA, 'ca': -32, 'to': -10}
    toques = ((pie, 'punta1', -12, -52), (rodilla, 'rodilla1', 20, -76), (cabeza, 'coronilla', 24, -44), (rodilla, 'rodilla1', 20, -76))
    i, u = int(t // ms) % 4, (t % ms) / ms
    (p0, c0, dx0, dy0), (p1, c1, dx1, dy1) = toques[i], toques[(i + 1) % 4]
    (x0, y0), (x1, y1) = _hueso(a, p0, c0, x), _hueso(a, p1, c1, x)
    c.muneco(b, _vaiven({**G.ESPERA, 'ca': 0}, {**POSES['cruzado'], 'ca': -12} if n % 2 else {**G.AGACHADO, 'ca': -16}, t, 860), 1130, espejo=True)
    c.muneco(a, VV.E.intermedia(p0, p1, _suave((u - .18) / .82)), x)
    alto = 105 if 2 in (i, (i + 1) % 4) else 150
    c.balon(_mix(x0 + dx0, x1 + dx1, u), _mix(y0 + dy0, y1 + dy1, u) - 4 * alto * u * (1 - u), t * .3)
    c.golpe(x0 + dx0, y0 + dy0 + 30, t % ms, 60)


def _g_ole(c, a, b, t, n):
    """¡Ole! De primera entre tres, y el rival detrás de la pelota sin llegar nunca."""
    ms, sitios = 720, ((110, 0, False, a), (1270, 0, True, c.mas.get('socio')), (680, 130, False, c.mas.get('tercero')))
    i, u = int(t // ms) % 3, (t % ms) / ms
    de, al = sitios[i], sitios[(i + 1) % 3]

    def pies(q):
        x, y = _hueso(q[3], G.TOQUE, 'punta1', q[0], q[1], q[2])
        return x + (-28 if q[2] else 28), y - 30
    (x0, y0), (x1, y1) = pies(de), pies(al)
    for k in (2, 0, 1):
        px, sube, espejo, p = sitios[k]
        desde = (t - k * ms) % (3 * ms)                            # lo que hace que la tocó; y le falta para la próxima
        c.muneco(p, _poses(desde, (0, G.TOQUE, _suave), (300, G.ESPERA, _suave), (3 * ms - 320, G.ESPERA, _suave), (3 * ms - 120, G.ARMADO, _suave), (3 * ms, G.TOQUE, _acelera)) if t >= k * ms or desde > 2 * ms - 1 else G.ESPERA, px, sube, espejo)
        if k == 2:                                                 # el del medio corre por delante del de atrás
            xs = (1010, 380, 540)                                   # a dónde alcanza a llegar mientras la pelota ya se fue
            va, viene = xs[i], xs[i - 1]
            c.muneco(b, VV.E.intermedia(_corre(t, 1.2, bo=.9), FRONTAL, _01(1 - min(u, 1 - u) / .16)), _mix(viene, va, _suave(u)), 50, va < viene)      # se voltea de frente
            c.gotas(_mix(viene, va, _suave(u)), 110, t, 3)
    c.balon(_mix(x0, x1, _frena(u * 1.05) * .5 + u * .5), _mix(y0, y1, u), t * .6)
    c.golpe(x0, y0, t % ms, 60)


def _g_amarra(c, a, b, t, n):
    """Una rodilla al piso y el nudo del botín; el juego que espere."""
    t %= 4200
    jala = .5 - .5 * math.cos(t / 190 * math.pi)
    nudo = POSES['amarra']
    tira = {**nudo, 'b1': nudo['b1'] - 20, 'c1': nudo['c1'] + 26, 'b2': nudo['b2'] + 20, 'c2': nudo['c2'] - 16, 'to': 40}
    x = 560
    c.muneco(b, _vaiven(POSES['pose'], {**POSES['pose'], 'to': 6, 'ca': 8}, t, 700), 1120, espejo=True)
    c.balon(880, 646, 20)
    c.muneco(a, _poses(t, (0, POSES['parado'], _suave), (380, nudo, _suave)) if t < 380 else _poses(t, (3500, nudo, _suave), (3820, G.ALZA_PUNO, _frena), (4200, POSES['parado'], _suave)) if t > 3500
             else VV.E.intermedia(nudo, tira, jala * _01((t - 380) / 200) * _01((3500 - t) / 200)), x)
    if c.s is not None and 380 < t < 3500:                         # los cordones
        fx, fy = _hueso(a, nudo, 'pie2', x)
        for lado in (-1, 1):
            largo = 46 + 40 * jala
            _pts = [c.m(fx + 14, fy + 4), c.m(fx + 14 + lado * largo * .6, fy - 34 - 12 * jala), c.m(fx + 14 + lado * largo, fy - 10 - 34 * jala)]
            pygame.draw.lines(c.s, TINTA, False, _pts, max(3, round(13 * c.z)))
            pygame.draw.lines(c.s, PAPEL, False, _pts, max(1, round(6 * c.z)))


def _g_indica(c, a, b, t, n):
    """Con la pelota pisada, manda a cada uno a su sitio."""
    alla = {**POSES['ordena'], 'd1': 1, 'd2': 1}
    aca = {**alla, 'b1': -30, 'c1': -60, 'b2': 96, 'c2': 4, 'ca': 2, 'manos': ('abierta', 'índice')}
    arriba = {**alla, 'b1': -126, 'c1': -30, 'b2': 150, 'c2': -24, 'ca': -12, 'manos': ('abierta', 'abierta')}
    x, pelota, k = 560, (720, 650), t % 3000
    pose = _poses(k, (0, alla, _suave), (620, alla, _suave), (860, aca, _frena), (1620, aca, _suave), (1860, arriba, _frena), (2100, {**arriba, 'b1': -104, 'b2': 128}, _suave), (2340, arriba, _suave), (2700, arriba, _suave), (3000, alla, _frena))
    c.muneco(b, VV.E.intermedia(_corre(t, .7), FRONTAL, _01(1 - abs(math.cos(t / 900)) / .3)), 1180 + 160 * math.sin(t / 900), 30, math.cos(t / 900) < 0)
    c.muneco(a, _con_pie(a, pose, x, pelota, encima=True), x)
    c.balon(*pelota)
    if c.s is not None:                                            # el grito: tres rayas hacia donde señala
        lado = -1 if k < 700 or k > 2850 else 1 if 800 < k < 1700 else 0
        cx, cy = _hueso(a, pose, 'cara', x)
        for i in (-1, 0, 1):
            g = (0 if lado > 0 else math.pi if lado < 0 else -math.pi / 2) + i * .42
            d = 110 + 16 * math.sin(t / 70)
            pygame.draw.line(c.s, VV.ROJO, c.m(cx + math.cos(g) * d, cy + math.sin(g) * d * .8), c.m(cx + math.cos(g) * (d + 62), cy + math.sin(g) * (d + 62) * .8), max(3, round(16 * c.z)))


def _g_disputa_aire(c, a, b, t, n):
    """Dos saltan por la misma pelota, una y otra vez."""
    ms = 1500
    k, vez = t % ms, int(t // ms) + n
    gana = vez % 2                                                 # se turnan para ganarla
    jugadores = ((a, 450, False, 110 - 50 * gana), (b, 860, True, 60 + 50 * gana))
    for p, x, espejo, alto in reversed(jugadores):
        pose = _poses(k, (0, G.ESPERA, _suave), (330, G.AGACHADO, _suave), (600, G.ARQUEADO, _frena), (760, POSES['cabezazo'], _acelera), (1100, G.AGACHADO, _suave), (ms, G.ESPERA, _suave))
        c.muneco(p, pose, x, alto * math.sin(math.pi * _01((k - 330) / 760)), espejo)
    p, x, espejo, alto = jugadores[gana]
    cx, cy = _hueso(p, POSES['cabezazo'], 'coronilla', x, alto * math.sin(math.pi * (760 - 330) / 760), espejo)
    cx += -24 if espejo else 24
    cy -= 40
    q = _pelota(k, [(0, 660, -380), (760, cx, cy), (1180, 1560 if not gana else -260, -120, 60), (ms, 1900 if not gana else -700, 100)])
    c.balon(*q, t * .5)
    c.golpe(cx, cy, k - 760, 90)
    c.polvo(655, 690, k - 1090, 10, 380)


def _g_corre_banda(c, a, b, t, n):
    """Pegado a la raya, a toda, con el banderín pasando."""
    _raya(c, -700, 708, 2100, 708, 14)
    u = (t + 700) % 2600
    _banderin(c, 1900 - 1.0 * u)
    c.rapidas(t, 1.0)
    cerca = math.sin(t / 700 + n)
    c.muneco(b, _corre(t + 150, 1.15, bo=.7), 250 + 60 * cerca, 26)
    c.muneco(a, _corre(t, 1.35, to=20), 660 + 30 * math.sin(t / 900))
    toque = (t % 950) / 950                                        # un toque por zancada larga
    c.balon(660 + 30 * math.sin(t / 900) + 150 + 170 * 4 * toque * (1 - toque), 650, t * .7)
    c.polvo(500, 690, t % 430, 6, 430)


def _botella(c, *_):
    c.forma([(-20, -30, 1), (20, -30, 1), (24, 62, 1), (-24, 62, 1)], PAPEL, 7)
    c.poli([(-20, 8), (20, 8), (21, 40), (-21, 40)], VV.ROJO)
    c.poli([(-10, -54), (10, -54), (14, -30), (-14, -30)], TINTA)


VV.COSAS['botella'] = (_botella, 90)


def _g_agua(c, a, b, t, n):
    """Un trago en la raya y el resto a la cabeza."""
    k, x, bebe = t % 3600, 560, POSES['bebe']
    _raya(c, -700, 712, 2100, 712, 14)
    moja = {**bebe, 'b2': 172, 'c2': -46, 'ca': -6, 'to': 2, 'bo': 0}
    baja = {**POSES['parado'], 'a1': 1, 'a2': 1, 'b2': 24, 'c2': 60, 'manos': ('puño', 'puño')}
    pose = _poses(k, (0, baja, _suave), (480, bebe, _suave), (1500, {**bebe, 'ca': -38}, _suave), (1850, moja, _suave), (2700, {**moja, 'ca': 12}, _suave), (3050, baja, _suave), (3600, baja, _suave))
    c.muneco(b, _vaiven({**G.AGACHADO, 'to': 40}, {**G.AGACHADO, 'to': 32, 'ca': 0}, t, 460), 1120, espejo=True)       # el otro, sin aire
    c.gotas(1090, 250, t, 2)
    c.muneco(a, pose, x)
    mx, my = _hueso(a, pose, 'mano2', x)
    giro = _tramos(k, [(0, 0, 0), (300, 0, 0), (480, 118, 0), (1500, 128, 0), (1850, 160, 0), (2700, 160, 0), (3000, 0, 0)])[0]
    c.cosa('botella', mx, my - 6, 1.0, giro)
    cx, cy = _hueso(a, pose, 'cara', x)
    if 560 < k < 1450 or 1880 < k < 2720:                          # el chorro
        sx, sy = mx - 52 * math.sin(math.radians(giro)), my - 6 - 52 * math.cos(math.radians(giro))
        fx, fy = (cx + 18, cy + 20) if k < 1500 else (cx, cy - 62)
        for i in range(4):
            u = (t / 300 + i / 4) % 1
            c.cosa('gota', _mix(sx, fx, u), _mix(sy, fy, u), .62)
    if k > 1950:
        c.gotas(cx, cy, t, 5)
    c.balon(820, 646, 30)


LIBRES = {'toque': "TOCANDO", 'saque': "A JUGAR", 'forcejeo': "¡CUERPO A CUERPO!", 'domina': "CON CALMA", 'malabares': "¡QUÉ TOQUE!", 'ole': "¡OLE!", 'amarra': "UN MOMENTO",
          'indica': "¡A SUS PUESTOS!", 'disputa_aire': "¡MÍA!", 'corre_banda': "POR LA RAYA", 'agua': "UN TRAGUITO"}
# en qué orden van saliendo; None es el ataque de siempre. Cada partido empieza en un punto distinto de la rueda
_RUEDA = (None, 'toque', 'disputa_aire', 'indica', 'forcejeo', 'malabares', 'corre_banda', 'saque', 'ole', 'amarra', 'domina', 'agua')


# ════════════════════════════════════════════════════════════ los dos tiempos, juntos
MS_BARRE, MS_PARTE = 260, 230
SESGO = 34                                      # lo que se inclina el corte entre los dos cuadros


def _papel_de(c, s, rect, camara):
    q = VV.Cuadro(s, rect, camara)
    q.mas, q.poses = c.mas, c.poses
    return q


def _g_jugada(c, a, b, t, n):
    uno, dos = c.v.get('partes') or ('carrera', 'despeja')
    corte, cam1, f1 = ARRANQUES[uno]
    if dos is None:                                                # sigue la página del gol
        t, corte = min(t, corte), corte + 1
    cam2, f2 = DESENLACES[dos or 'despeja']
    quienes = tuple(c.mas.get(k) for k in ('at', 'df', 'po')) if c.mas else (a, b, None)
    if t < corte:
        f1(_papel_de(c, c.s, c.r, cam1), *quienes, t, n)
    elif c.s is None:
        f2(_papel_de(c, None, c.r, cam2), *quienes, t - corte, n)
        return
    elif c.v.get('partida'):
        _partida(c, (corte, cam1, f1), (cam2, f2), quienes, t - corte, n)
    else:
        f2(_papel_de(c, c.s, c.r, cam2), *quienes, t - corte, n)
    q = (t - corte + MS_BARRE / 2) / MS_BARRE
    if c.s is not None and dos and not c.v.get('partida') and 0 < q < 1:     # la tinta cruza y tapa el cambio
        w, h = c.r.width + 160, c.r.height
        x1, x0 = c.r.x + _frena(min(1, q * 2)) * w, c.r.x - 80 + _acelera(max(0, q * 2 - 1)) * w
        _poli(c.s, [(x0, c.r.y), (x1, c.r.y), (x1 - 70, c.r.y + h), (x0 - 70, c.r.y + h)], TINTA)


def _partida(c, uno: tuple, dos: tuple, quienes: tuple, t: float, n: int) -> None:
    """A la izquierda queda congelado el arranque; a la derecha entra de golpe el desenlace."""
    r, u = c.r, _frena(t / MS_PARTE)
    izq = round(r.width * .43)
    fondo = c.s.subsurface(r.clip(c.s.get_rect())).copy()
    foto = c.v.get('_foto')
    if foto is None:
        foto = c.v['_foto'] = fondo.copy()
        uno[2](_papel_de(c, foto, foto.get_rect(), uno[1]), *quienes, uno[0] - 60, n)
    c.s.blit(foto, (r.x - round((r.width - izq) / 2 * u), r.y))
    ancho = r.width - izq + SESGO
    q = pygame.Surface((ancho, r.height)).convert()
    q.blit(fondo, (0, 0), (r.width - ancho, 0, ancho, r.height))
    dos[1](_papel_de(c, q, (SESGO // 2, 0, ancho - SESGO // 2, r.height), dos[0]), *quienes, t, n)
    hueco = (255, 0, 254)
    pygame.draw.polygon(q, hueco, [(0, 0), (SESGO, 0), (0, r.height)])
    q.set_colorkey(hueco)
    x = r.x + round(_mix(r.width, izq - SESGO, u))
    c.s.blit(q, (x, r.y))
    _poli(c.s, [(x + SESGO - 9, r.y), (x + SESGO + 9, r.y), (x + 9, r.bottom), (x - 9, r.bottom)], TINTA)
    _poli(c.s, [(x + SESGO - 5, r.y), (x + SESGO + 5, r.y), (x + 5, r.bottom), (x - 5, r.bottom)], PAPEL)


VV.GUIONES.update({n[3:]: f for n, f in list(globals().items()) if n.startswith('_g_')})
VV.CAMARA_GUION.update({g: LADO for g in LIBRES}, jugada=LADO, malabares=CIELO, disputa_aire=(690, 220, .285), corre_banda=CESPED, agua=CIELO, ole=(690, 245, .29), indica=CESPED, amarra=CESPED)


# ════════════════════════════════════════════════════════════ quién escoge
_DICE_ARRANQUE = (
    # las de fantasía van primero: «pared de taco» no es «de taco», y «recibe de espaldas» no es un pase «de espalda»
    ('elástica', 'elastica'), ('croqueta', 'croqueta'), ('arcoíris', 'arcoiris'), ('cabecitas', 'foca'), ('cola de vaca', 'cola_vaca'),
    ('frena en seco', 'freno'), ('dos caños', 'doble_cano'), ('de espuela', 'espuela'), ('con la suela', 'suela'), ('de rabona', 'rabona_pase'), ('de tres dedos', 'trivela_pase'),
    ('sin mirar', 'sin_mirar'), ('pared de taco', 'tacos'), ('de cuchara', 'cuchara'), ('recibe de espaldas', 'giro'), ('de espalda', 'de_espalda'),
    ('cambia el frente', 'cambio'), ('de taco', 'taco'), ('la cede atrás', 'raso'), ('saca de banda', 'lateral'), ('pelotazo', 'saque_largo'), ('dos contra uno', 'dos_uno'),
    ('un caño', 'cano'), ('un sombrero', 'sombrero'), ('bicicleta', 'bicicleta'), ('ruleta', 'ruleta'),
    ('gambetea dos', 'gambeta'), ('mano a mano', 'mano'), ('de volea', 'volea'), ('pase filtrado', 'filtrado'), ('recoge el rebote', 'rebote'),
    ('con descaro', 'descaro'), ('tira una pared', 'pared'), ('desde mitad de cancha', 'carrera'), ('error en la salida', 'robo'), ('de segunda linea', 'zapatazo'),
    ('con el pecho', 'pecho'), ('por la banda', 'banda'), ('al cabezazo', 'cabezazo'), ('en la banda', 'banda'), ('regate', 'gambeta'), ('agarron', 'agarron'),
    ('protestar', 'reclama'), ('perder tiempo', 'reclama'))
_DICE_DESENLACE = {
    'tiro': (('tropieza con la pelota', 'se_cae'), ('techo de la red', 'techo'), ('red lateral', 'red_lateral'), ('al aire', 'al_aire'), ('en un compañero', 'companero'), ('por encima', 'alto'), ('a las gradas', 'alto'), ('solo ante el arco', 'solo'), ('el palo le dice', 'palo'), ('mordido', 'mordido'), ('a su merced', 'solo'),
             ('rozando el poste', 'afuera'), ('se enreda', 'enreda'), ('prueba de lejos', 'lejos')),
    'ocasion': (('doble palo', 'doble_palo'), ('travesaño', 'travesano')),
    'atajada': (('a lo escorpión', 'escorpion_po'), ('con la cara', 'con_la_cara'), ('a una mano', 'una_mano'), ('de puños', 'punos'), ('con el pie', 'pie'), ('con las uñas', 'unas'), ('doble atajada', 'doble_atajada'), ('achica', 'achica'), ('esta atento', 'bloca'), ('bloca', 'bloca')),
    'defensa': (('le roba la fantasía', 'burla'), ('se barre', 'barrida'), ('a lo escorpión', 'escorpion_po'), ('con la cara', 'con_la_cara'), ('a una mano', 'una_mano'),
                ('pone el cuerpo', 'bloqueo'), ('de chilena', 'chilena_defensa'), ('de puños', 'punos'), ('con el pie', 'pie'), ('con las uñas', 'unas'), ('doble atajada', 'doble_atajada'),
                ('achica', 'achica'), ('dos tiempos', 'bloca'), ('tapada monumental', 'vuela'), ('la saca del angulo', 'vuela'), ('en la linea', 'linea'), ('por arriba', 'arriba'),
                ('sin falta', 'roba'), ('anticipa', 'corta'), ('recupera', 'roba'), ('roba el balon', 'roba'), ('intercepta', 'corta'), ('la salida rival', 'corta'), ('quita el balon', 'roba')),
    'penal_fallado': (('atajado', 'vuela'), ('travesaño', 'alto'), ('en el palo', 'palo'), ('resbala', 'resbala')),
}
_POR_DEFECTO = {'tiro': 'afuera', 'ocasion': 'palo', 'atajada': 'vuela', 'defensa': 'despeja', 'penal_fallado': 'afuera', 'falta': 'falta', 'amarilla': 'amarilla', 'roja': 'roja'}
CON_PASE = {'pared': 'socio', **{k: 'cobrador' for k in ('desborde', 'pase', 'corner', 'centro', 'cambio', 'taco', 'raso', 'lateral', 'saque_largo', 'dos_uno',
                                                                'rabona_pase', 'trivela_pase', 'sin_mirar', 'de_espalda', 'tacos', 'cuchara')}}
_SUELTOS = ('zapatazo', 'volea', 'giro', 'carrera', 'pecho')     # el relato no dice cómo llegó
PARTIDAS = ('ocasion', 'atajada', 'penal_fallado', 'roja')


def _busca(tabla: tuple, texto: str, defecto: str) -> str:
    return next((clave for trozo, clave in tabla if trozo in texto), defecto)


def partes(ev: dict, n: int = 0) -> tuple:
    """(arranque, desenlace) según el tipo y lo que dice el relato; () si esa jugada no va en dos tiempos."""
    tipo, texto = ev.get('tipo'), str(ev.get('detalle', '')).lower()
    if tipo not in _POR_DEFECTO:
        return ()
    if ev.get('lujo') and ev.get('como') in ARRANQUES:
        return ev['como'], _busca(_DICE_DESENLACE.get(tipo, ()), texto, _POR_DEFECTO[tipo])
    if tipo == 'penal_fallado':
        uno = 'penal'
    elif ev.get('jugada') in ('libre', 'corner', 'centro'):
        uno = ev['jugada']
    else:
        uno = _busca(_DICE_ARRANQUE, texto, 'entrada' if tipo in ('amarilla', 'roja') else 'carrera' if tipo == 'falta' else _SUELTOS[n % len(_SUELTOS)])
    if uno == 'filtrado' and ev.get('pasador') is not None:
        uno = 'pase'                                                # se ve quién la filtra
    return uno, _busca(_DICE_DESENLACE.get(tipo, ()), texto, _POR_DEFECTO[tipo])


def _uno_de(ctx, lado: str, puestos: tuple, fuera: list, n: int = 0):
    js = [j for j in (ctx.en_cancha.get(lado, []) if ctx is not None else []) if getattr(j, 'posicion', '') in puestos and not any(j is x for x in fuera)]
    return js[n % len(js)] if js else None


def de(ev: dict, ctx, lado: str, n: int) -> dict:
    """Lo que hay que sumarle a la viñeta de `ev`; `lado`: el del protagonista."""
    dos = partes(ev, n)
    if not dos:
        return {}
    tipo, quien, otro = ev.get('tipo'), ev.get('jugador'), 'v' if lado == 'l' else 'l'
    de_atras = tipo in ('atajada', 'defensa', 'amarilla', 'roja')              # el protagonista es el que defiende
    la, ld = (otro, lado) if de_atras else (lado, otro)
    at = ev.get('atacante') if de_atras else quien
    at = at or _uno_de(ctx, la, ('DEL', 'MED'), [], n)
    df = quien if tipo in ('defensa', 'amarilla', 'roja') else ev.get('defensor')
    po = quien if tipo == 'atajada' else ev.get('portero') or _uno_de(ctx, ld, ('POR',), [])
    if tipo == 'defensa' and dos[1] in ('doble_atajada', 'punos', 'pie', 'unas', 'vuela', 'achica', 'bloca', 'escorpion_po', 'con_la_cara', 'una_mano'):
        po = quien                                                  # la ataja el que nombra el relato
    df = df if df is not None and df is not po else _uno_de(ctx, ld, ('DEF', 'MED'), [], n)
    otro_df = _uno_de(ctx, ld, ('DEF', 'MED'), [df], n + 1)
    gente = {'at': (at, la), 'df': (df, ld), 'po': (po, ld), 'otro': (otro_df, ld), 'tercero': (_uno_de(ctx, ld, ('DEF', 'MED'), [df, otro_df], n + 2), ld),
             'socio': (_uno_de(ctx, la, ('DEL', 'MED'), [at], n), la), 'cobrador': (ev.get('cobrador'), la)}
    pasa = ev.get('pasador')
    if pasa is not None and dos[0] in CON_PASE:
        gente[CON_PASE[dos[0]]] = (pasa, la)
    if dos[1] == 'companero':
        gente['compa'] = (_uno_de(ctx, la, ('DEL', 'MED'), [at, pasa], n + 1) or _uno_de(ctx, la, ('DEF', 'MED', 'DEL'), [at, pasa], n + 1), la)
    # solo la que sale en esta jugada: cada una hay que pintarla
    sobra = {'otro': ('gambeta', 'descaro', 'libre', 'doble_cano'), 'tercero': ('libre',), 'socio': ('pared',), 'cobrador': tuple(k for k, v in CON_PASE.items() if v == 'cobrador')}
    mas = {k: q for k, q in gente.items() if q[0] is not None and (k not in sobra or dos[0] in sobra[k])}
    if tipo in ('amarilla', 'roja'):
        mas['arbitro'] = 'arbitro'
    return {'guion': 'jugada', 'partes': dos, 'partida': tipo in PARTIDAS, 'mas': mas}


def previa(ev: dict, ctx, lado: str, n: int) -> dict:
    """Lo que se ve antes de la página de un gol: cómo se armó. {} si no hay nada que contar (en contra, goles viejos)."""
    uno = {'filtrado': 'pase'}.get(ev.get('como'), ev.get('como')) or (ev.get('jugada') if ev.get('jugada') in ('libre', 'corner', 'centro') else 'penal' if ev.get('penal') else None)
    if ev.get('tipo') != 'gol' or ev.get('en_contra') or uno not in ARRANQUES:
        return {}
    v = de({**ev, 'tipo': 'tiro', 'detalle': ''}, ctx, lado, n)
    pasa = ev.get('asistente')
    if pasa is None and uno in ('corner', 'centro'):
        pasa = ev.get('cobrador')
    if pasa is not None and uno in CON_PASE:
        v['mas'][CON_PASE[uno]] = (pasa, lado)
    otro = 'v' if lado == 'l' else 'l'
    df = v['mas'].get('df', (None,))[0]
    for i, k in enumerate(('otro', 'tercero') if uno == 'libre' else ('otro',) if uno in ('gambeta', 'doble_cano') else ()):
        j = _uno_de(ctx, otro, ('DEF', 'MED'), [df, v['mas'].get('otro', (None,))[0]], n + i)
        if j is not None:
            v['mas'][k] = (j, otro)
    return {**v, 'partes': (uno, None), 'partida': False}


def libre(ctx, tramo: int, lado: str) -> dict:
    """Lo que se ve en este rato sin jugadas; {} es el ataque de siempre."""
    ids = getattr(ctx, 'ids_equipo', None) or {}
    g = _RUEDA[(tramo + sum(map(ord, str(sorted(map(str, ids.values())))))) % len(_RUEDA)]
    if g is None:
        return {}
    v = {'guion': g, 'titulo': LIBRES[g]}
    if g == 'saque':
        po = _uno_de(ctx, lado, ('POR',), [])
        return {**v, 'a': (po, lado), 'b': None} if po is not None else {}
    if g == 'ole':                                                 # el triángulo: tres distintos
        js = []
        for _ in range(3):
            js.append(_uno_de(ctx, lado, ('DEL', 'MED', 'DEF'), js, tramo))
        mas = {k: (j, lado) for k, j in zip(('socio', 'tercero'), js[1:]) if j is not None}
        return {**v, 'mas': mas, **({'a': (js[0], lado)} if js[0] is not None else {})}
    return v
