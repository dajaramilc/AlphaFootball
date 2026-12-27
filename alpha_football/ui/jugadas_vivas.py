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
from alpha_football.ui.muneco import PAPEL, TINTA

LAMENTO, LAMENTO2 = VV.LAMENTO, VV.LAMENTO2
_corre, _poses, _tramos, _vaiven, _patea = VV._corre, VV._poses, VV._tramos, VV._vaiven, VV._patea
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


ARRANQUES = {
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


TARJETA = (690, 95, .4)
DESENLACES = {
    'alto': (FRENTE, _alto), 'afuera': (FRENTE, _afuera), 'solo': (FRENTE, _solo), 'mordido': (FRENTE, _mordido), 'palo': (FRENTE, _palo), 'travesano': (FRENTE, _travesano),
    'enreda': (LADO, _enreda), 'lejos': (FRENTE, _lejos), 'vuela': (FRENTE, _vuela), 'achica': (FRENTE, _achica), 'bloca': (FRENTE, _bloca), 'despeja': (LADO, _despeja),
    'roba': (LADO, _roba), 'corta': (LADO, _corta), 'linea': (FRENTE, _linea), 'arriba': (VV.AIRE, _arriba), 'resbala': (LADO, _resbala), 'falta': (VV.V.CAMARA_NORMAL, _suelo),
    'amarilla': (TARJETA, _amarilla), 'roja': (TARJETA, _roja),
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


LIBRES = {'toque': "TOCANDO", 'saque': "A JUGAR", 'forcejeo': "¡CUERPO A CUERPO!", 'domina': "CON CALMA"}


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
VV.CAMARA_GUION.update({g: LADO for g in LIBRES}, jugada=LADO)


# ════════════════════════════════════════════════════════════ quién escoge
_DICE_ARRANQUE = (
    ('gambetea dos', 'gambeta'), ('recibe de espaldas', 'giro'), ('mano a mano', 'mano'), ('de volea', 'volea'), ('pase filtrado', 'filtrado'), ('recoge el rebote', 'rebote'),
    ('con descaro', 'descaro'), ('tira una pared', 'pared'), ('desde mitad de cancha', 'carrera'), ('error en la salida', 'robo'), ('de segunda linea', 'zapatazo'),
    ('con el pecho', 'pecho'), ('por la banda', 'banda'), ('al cabezazo', 'cabezazo'), ('en la banda', 'banda'), ('regate', 'gambeta'), ('agarron', 'agarron'),
    ('protestar', 'reclama'), ('perder tiempo', 'reclama'))
_DICE_DESENLACE = {
    'tiro': (('por encima', 'alto'), ('a las gradas', 'alto'), ('solo ante el arco', 'solo'), ('el palo le dice', 'palo'), ('mordido', 'mordido'), ('a su merced', 'solo'),
             ('rozando el poste', 'afuera'), ('se enreda', 'enreda'), ('prueba de lejos', 'lejos')),
    'ocasion': (('travesaño', 'travesano'),),
    'atajada': (('achica', 'achica'), ('esta atento', 'bloca'), ('bloca', 'bloca')),
    'defensa': (('achica', 'achica'), ('dos tiempos', 'bloca'), ('tapada monumental', 'vuela'), ('la saca del angulo', 'vuela'), ('en la linea', 'linea'), ('por arriba', 'arriba'),
                ('sin falta', 'roba'), ('anticipa', 'corta'), ('recupera', 'roba'), ('roba el balon', 'roba'), ('intercepta', 'corta'), ('la salida rival', 'corta'), ('quita el balon', 'roba')),
    'penal_fallado': (('atajado', 'vuela'), ('travesaño', 'alto'), ('en el palo', 'palo'), ('resbala', 'resbala')),
}
_POR_DEFECTO = {'tiro': 'afuera', 'ocasion': 'palo', 'atajada': 'vuela', 'defensa': 'despeja', 'penal_fallado': 'afuera', 'falta': 'falta', 'amarilla': 'amarilla', 'roja': 'roja'}
_SUELTOS = ('zapatazo', 'pared', 'volea', 'giro', 'carrera', 'pecho')     # el relato no dice cómo llegó
PARTIDAS = ('ocasion', 'atajada', 'penal_fallado', 'roja')


def _busca(tabla: tuple, texto: str, defecto: str) -> str:
    return next((clave for trozo, clave in tabla if trozo in texto), defecto)


def partes(ev: dict, n: int = 0) -> tuple:
    """(arranque, desenlace) según el tipo y lo que dice el relato; () si esa jugada no va en dos tiempos."""
    tipo, texto = ev.get('tipo'), str(ev.get('detalle', '')).lower()
    if tipo not in _POR_DEFECTO:
        return ()
    if tipo == 'penal_fallado':
        uno = 'penal'
    elif ev.get('jugada') in ('libre', 'corner', 'centro'):
        uno = ev['jugada']
    else:
        uno = _busca(_DICE_ARRANQUE, texto, 'entrada' if tipo in ('amarilla', 'roja') else 'carrera' if tipo == 'falta' else _SUELTOS[n % len(_SUELTOS)])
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
    df = df if df is not None and df is not po else _uno_de(ctx, ld, ('DEF', 'MED'), [], n)
    otro_df = _uno_de(ctx, ld, ('DEF', 'MED'), [df], n + 1)
    gente = {'at': (at, la), 'df': (df, ld), 'po': (po, ld), 'otro': (otro_df, ld), 'tercero': (_uno_de(ctx, ld, ('DEF', 'MED'), [df, otro_df], n + 2), ld),
             'socio': (_uno_de(ctx, la, ('DEL', 'MED'), [at], n), la), 'cobrador': (ev.get('cobrador'), la)}
    # solo la que sale en esta jugada: cada una hay que pintarla
    sobra = {'otro': ('gambeta', 'descaro', 'libre'), 'tercero': ('libre',), 'socio': ('pared',), 'cobrador': ('corner', 'centro')}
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
    if ev.get('asistente') is not None and uno in ('desborde', 'pase', 'pared'):
        v['mas']['socio' if uno == 'pared' else 'cobrador'] = (ev['asistente'], lado)
    elif uno in ('corner', 'centro') and ev.get('cobrador') is not None:
        v['mas']['cobrador'] = (ev['cobrador'], lado)
    otro = 'v' if lado == 'l' else 'l'
    df = v['mas'].get('df', (None,))[0]
    for i, k in enumerate(('otro', 'tercero') if uno == 'libre' else ('otro',) if uno == 'gambeta' else ()):
        j = _uno_de(ctx, otro, ('DEF', 'MED'), [df, v['mas'].get('otro', (None,))[0]], n + i)
        if j is not None:
            v['mas'][k] = (j, otro)
    return {**v, 'partes': (uno, None), 'partida': False}


def libre(ctx, tramo: int, lado: str) -> dict:
    """Lo que se ve en este rato sin jugadas; {} es el ataque de siempre."""
    g = (None, 'toque', 'forcejeo', None, 'domina', 'saque')[tramo % 6]
    if g is None:
        return {}
    v = {'guion': g, 'titulo': LIBRES[g]}
    if g == 'saque':
        po = _uno_de(ctx, lado, ('POR',), [])
        return {**v, 'a': (po, lado), 'b': None} if po is not None else {}
    return v
