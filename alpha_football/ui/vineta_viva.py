# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS JUGADAS QUE SE MUEVEN
La viñeta del partido con los muñecos en acción: se remata, se barre, se saca la tarjeta, el perro corre con el balón.
El fondo es el de vinetas.py; aquí van las figuras. Todo sale del reloj: un guion recibe un Cuadro y los milisegundos
desde que apareció, y pinta ese instante.

- GUIONES: nombre -> función(c, a, b, t, n). DE_INCIDENTE: situación -> guion.
- preparar(v, personas): recorre el guion sin pantalla y deja pintadas sus piezas (en el hilo de vinetas.py).
- dibujar(screen, v, personas, rect, ms): el instante `ms`.
"""
from __future__ import annotations

import logging
import math
from typing import Optional

import pygame

from alpha_football.ui import esqueleto as E
from alpha_football.ui import gol_animado as G
from alpha_football.ui import manga as M
from alpha_football.ui import marioneta
from alpha_football.ui import muneco as Y
from alpha_football.ui import personajes as PJ
from alpha_football.ui import vinetas as V
from alpha_football.ui.esqueleto import POSES, corriendo
from alpha_football.ui.gol_animado import _01, _acelera, _entre_poses, _estrella, _frena, _mix, _poli, _rebote, _suave
from alpha_football.ui.muneco import PAPEL, TINTA, ruido

logger = logging.getLogger(__name__)
ROJO, SUELO = M.ROJO, 690
CAIDO, LAMENTO, LAMENTO2, PROTESTA = POSES['caido'], POSES['lamento'], G.LAMENTO2, POSES['protesta']


# ════════════════════════════════════════════════════════════ cosas que entran a la cancha
def _corazon(c, *_):
    c.forma([(0, 60, 1), (-66, -6), (-58, -58), (-22, -62), (0, -34, 1), (22, -62), (58, -58), (66, -6)], ROJO, 7)


def _corazon_roto(c, *_):
    _corazon(c)
    c.plumas([[(0, -36), (-14, -10), (12, 8), (-8, 30), (2, 58)]], 9)


def _flor(c, *_):
    c.linea((0, 10), (6, 90), TINTA, 9)
    for i in range(5):
        a = i * 1.257
        c.elipse(math.cos(a) * 24, math.sin(a) * 24, 22, 22, TINTA)
        c.elipse(math.cos(a) * 24, math.sin(a) * 24, 16, 16, PAPEL)
    c.elipse(0, 0, 15, 15, ROJO)


def _empanada(c, *_):
    c.forma([(-74, 20, 1), (-52, -30), (0, -50), (52, -30), (74, 20, 1), (0, 34)], (226, 176, 92), 7)
    c.plumas([[(x, 24), (x + 5, 6)] for x in range(-56, 60, 18)], 5)


def _papel(c, *_):
    c.forma([(-44, -56, 1), (44, -48, 1), (38, 56, 1), (-50, 48, 1)], PAPEL, 7)
    c.plumas([[(-28, y), (24, y + 5)] for y in range(-30, 40, 18)], 5)


def _sol(c, *_):
    for i in range(12):
        a = i * math.pi / 6
        c.poli([(math.cos(a - .1) * 100, math.sin(a - .1) * 100), (math.cos(a) * 172, math.sin(a) * 172), (math.cos(a + .1) * 100, math.sin(a + .1) * 100)], TINTA)
    c.elipse(0, 0, 90, 90, TINTA)
    c.elipse(0, 0, 80, 80, V.CARTA)


def _valla(c, *_):
    c.poli([(-190, -230), (190, -230), (190, 0), (-190, 0)], TINTA)
    c.poli([(-178, -218), (178, -218), (178, -12), (-178, -12)], PAPEL)
    c.poli([(-178, -150), (178, -190), (178, -80), (-178, -40)], ROJO)


def _nota(c, *_):
    c.elipse(-14, 36, 25, 18, TINTA)
    c.linea((7, 36), (7, -60), TINTA, 9)
    c.poli([(4, -62), (58, -34), (58, -4), (4, -32)], TINTA)


def _signo(c, *_):
    c.forma([(-26, -120, 1), (30, -120, 1), (14, 30, 1), (-14, 30, 1)], ROJO, 8)
    c.elipse(0, 74, 24, 24, TINTA)
    c.elipse(0, 74, 17, 17, ROJO)


def _roto(c, *_):
    c.forma([(-100, 34), (-84, -26), (-20, -10), (10, -52), (66, -32), (100, 34), (0, 52)], PAPEL, 7,
            lambda: (c.forma([(-50, -22), (0, -12), (-20, 28), (-60, 18)], TINTA, 0), c.forma([(50, -32), (100, -2), (60, 48)], TINTA, 0)))


def _nube(c, *_):
    bolas = ((-52, 14, 38), (-18, -26, 44), (30, -18, 40), (58, 16, 32), (4, 20, 46))
    for x, y, r in bolas:
        c.elipse(x, y, r + 7, r + 7, TINTA)
    for x, y, r in bolas:
        c.elipse(x, y, r, r, PAPEL)
    c.elipse(8, 40, 52, 14, (222, 222, 222))


COSAS = {   # nombre -> (cómo se dibuja con el centro en el origen, media anchura del lienzo)
    'perro': (lambda c: V._perro(c, 0, 0, 1.3), 330), 'gallina': (lambda c: V._gallina(c, 0, 0, 1.35), 220), 'dron': (lambda c: V._dron(c, 0, 0, 1.4), 300),
    'bota': (lambda c: V._bota(c, 0, 0, 1.5, 0), 160), 'garabato': (lambda c: V._garabato(c, 0, 0, 1), 130), 'balon': (lambda c: Y.balon(c, 0, 0, 62, 0), 90),
    'amarilla': (lambda c: V._tarjeta(c, 0, 0, V.CARTA, 0), 70), 'roja': (lambda c: V._tarjeta(c, 0, 0, ROJO, 0), 70), 'gota': (lambda c: V._gota(c, 0, 0, 1.5), 50),
    'corazon': (_corazon, 90), 'corazon_roto': (_corazon_roto, 90), 'flor': (_flor, 110), 'empanada': (_empanada, 100), 'papel': (_papel, 80),
    'sol': (_sol, 190), 'valla': (_valla, 250), 'nota': (_nota, 90), 'signo': (_signo, 140), 'roto': (_roto, 120), 'nube': (_nube, 110),
}
_pintadas: dict = {}


def _cosa(nombre: str) -> pygame.Surface:
    s = _pintadas.get(nombre)
    if s is None:
        pintar, r = COSAS[nombre]
        c = Y.Tinta((r * 2, r * 2), (1, 0, 0, 1, r, r))
        pintar(c)
        s = _pintadas[nombre] = Y.filo(c.s, 7)
    return s


# ════════════════════════════════════════════════════════════ el cuadro
class Cuadro:
    """Lo que un guion puede pintar, en las medidas de vinetas.py (suelo en y = 690). Sin pantalla solo deja listas las piezas."""

    def __init__(self, screen, rect, camara):
        self.s, self.r, (self.cx, self.cy, self.z) = screen, pygame.Rect(rect), camara
        self.poses: dict = {}
        self.v, self.mas = {}, {}                   # la viñeta y los demás que salen en ella (jugadas_vivas.py)

    def m(self, x: float, y: float) -> tuple:
        return self.r.centerx + (x - self.cx) * self.z, self.r.centery + (y - self.cy) * self.z

    def muneco(self, p, pose: dict, x: float, sube: float = 0, espejo: bool = False) -> None:
        if p is None:
            return
        if self.s is None:
            self.poses.setdefault((id(p), espejo), (p, espejo, []))[2].append(pose)
            return
        px, py = self.m(x, SUELO - sube)
        marioneta.de(p, espejo).dibujar(self.s, pose, px, py, self.z)

    def parte(self, p, pose: dict, cual: str, x: float, espejo: bool = False) -> tuple:
        """Dónde le queda una parte del cuerpo («mano2», «cara»…)."""
        q = marioneta.de(p, espejo).huesos(pose, x, SUELO, 1.0)[cual]
        return q if not isinstance(q[0], tuple) else q[1]

    def cosa(self, nombre: str, x: float, y: float, s: float = 1.0, giro: float = 0, espejo: bool = False) -> None:
        img = _cosa(nombre)
        if self.s is None or s <= .02:
            return
        if espejo:
            img = pygame.transform.flip(img, True, False)
        r = pygame.transform.rotozoom(img, giro, s * self.z)
        self.s.blit(r, r.get_rect(center=self.m(x, y)))

    def balon(self, x: float, y: float, giro: float = 0, s: float = .74) -> None:
        self.cosa('balon', x, y, s, -giro)

    def sombra(self, x: float, w: float = 170) -> None:
        if self.s is None:
            return
        px, py = self.m(x, SUELO)
        pygame.draw.ellipse(self.s, (150, 150, 150), (px - w * self.z, py - 8 * self.z, 2 * w * self.z, 26 * self.z))

    def estrella(self, x: float, y: float, r: float, color=PAPEL, puntas: int = 13, giro: float = .1) -> None:
        if self.s is not None and r > 6:
            _estrella(self.s, *self.m(x, y), r * self.z, color, puntas, giro, 4)

    def golpe(self, x: float, y: float, ms: float, r: float = 170, color=PAPEL) -> None:
        """El chasquido de un choque: crece de un salto y se apaga en 300 ms."""
        u = ms / 300
        if 0 <= u < 1:
            self.estrella(x, y, r * _rebote(u * 1.7) * (1 - _acelera(u)), color)

    def polvo(self, x: float, y: float, ms: float, n: int = 12, dura: float = 620) -> None:
        u = ms / dura
        if self.s is None or not 0 < u < 1:
            return
        for i in range(n):
            a = math.pi * (1 + ruido(i + 4))
            d, r = _frena(u) * (60 + ruido(i + 9) * 170), (8 + ruido(i + 14) * 22) * (1 - u) * self.z
            if r > 1:
                p = self.m(x + math.cos(a) * d, y + math.sin(a) * d * .55)
                pygame.draw.circle(self.s, TINTA, p, r + 2)
                pygame.draw.circle(self.s, PAPEL, p, r)

    def mareo(self, x: float, y: float, t: float) -> None:
        if self.s is None:
            return
        for i in range(5):
            a = i * 1.257 + t / 330
            p = self.m(x + math.cos(a) * 96, y + math.sin(a) * 30)
            _estrella(self.s, *p, 26 * self.z, PAPEL, 5, a, 2)

    def rapidas(self, t: float, fuerza: float = 1.0, color=TINTA) -> None:
        """Líneas de velocidad que pasan hacia la izquierda."""
        if self.s is None:
            return
        for i in range(15):
            largo, v = (120 + ruido(i + 40) * 330) * fuerza, 1.1 + ruido(i + 3) * 1.4
            x, y = 1500 - (ruido(i * 3 + 1) * 1900 + t * v) % 2000, ruido(i + 9) * 610
            g = 1.5 + ruido(i + 80) * 4
            _poli(self.s, [self.m(x, y), self.m(x + largo, y - g), self.m(x + largo * 1.05, y), self.m(x + largo, y + g)], color)

    def gotas(self, x: float, y: float, t: float, n: int = 3) -> None:
        """Le salta el sudor."""
        for i in range(n):
            u = (t / 700 + i / n) % 1
            d = 1 if i % 2 else -1
            self.cosa('gota', x + d * (60 + 90 * u), y - 90 * u + 190 * u * u, 1 - u * .5, -d * 30)


# ════════════════════════════════════════════════════════════ movimientos que se repiten
def _corre(t: float, v: float = 1.0, **k) -> dict:
    return corriendo((t / 640 * v) % 1, **k)


def _vaiven(p: dict, q: dict, t: float, ms: float = 420) -> dict:
    return E.intermedia(p, q, .5 - .5 * math.cos(t / ms * math.pi))


def _llega(t: float, ms: float, de: float, a: float) -> float:
    return _mix(de, a, _frena(t / ms))


def _tramos(t: float, claves: list) -> tuple:
    """El punto del instante `t` en [(ms, x, y)]."""
    if t <= claves[0][0]:
        return claves[0][1:]
    for (t0, x0, y0), (t1, x1, y1) in zip(claves, claves[1:]):
        if t < t1:
            u = (t - t0) / (t1 - t0)
            return _mix(x0, x1, u), _mix(y0, y1, u)
    return claves[-1][1:]


def _poses(t: float, *claves) -> dict:
    return _entre_poses(list(claves), t)


def _une(t: float, corte: float, antes, luego, ms: float = 190) -> dict:
    """`antes(t)` hasta `corte` y después `luego(t)`, pasando de una pose a la otra sin salto."""
    if t <= corte:
        return antes(t)
    return luego(t) if t >= corte + ms else E.intermedia(antes(t), luego(t), _suave((t - corte) / ms))


def _patea(t: float, corre: float, pega: float, luego: dict) -> dict:
    """Corre hasta `corre`, le pega en `pega` y después se queda en `luego`."""
    if t < corre:
        return _corre(t)
    return _poses(t, (corre, _corre(corre), _suave), (_mix(corre, pega, .6), G.ARMADO, _suave), (pega, POSES['zapatazo'], _acelera), (pega + 260, G.PASADO, _frena),
                  (pega + 900, luego, _suave))


def _cae(t: float, choca: float) -> dict:
    """Venía corriendo y en `choca` se va al piso; ahí se queja."""
    if t < choca:
        return _corre(t)
    if t > choca + 620:
        return _vaiven(CAIDO, {**CAIDO, 'to': -38, 'ca': -8, 'm2': 122}, t - choca - 620, 520)
    return _poses(t, (choca, _corre(choca), _suave), (choca + 200, G.PALOMITA0, _frena), (choca + 620, CAIDO, _suave))


def _salta(t: float, ms: float = 900, arriba: dict = POSES['salto'], abajo: dict = G.AGACHADO) -> dict:
    u = (t % ms) / ms
    return _entre_poses([(0, abajo, _suave), (.18, abajo, _suave), (.5, arriba, _frena), (.82, abajo, _acelera), (1, abajo, _suave)], u)


# ════════════════════════════════════════════════════════════ las jugadas
def _g_ataque(c, a, b, t, n):
    c.rapidas(t)
    if n % 3 == 1:                                              # gambeta: el rival se tira y pasa de largo
        u = t % 2600
        x = 1500 - 1.15 * u
        c.sombra(x)
        c.muneco(b, E.intermedia(_corre(t), POSES['barrida'], _suave((u - 330) / 190)), x, espejo=True)
        salta = math.sin(math.pi * _01((u - 520) / 620))
        c.sombra(600)
        c.muneco(a, E.intermedia(_corre(t), POSES['salto'], salta * .8) if salta > 0 else _corre(t), 600, 60 * salta)
        c.balon(770 + 60 * salta, 650 - 210 * salta, t * .5)
        return
    x = 640 + 70 * math.sin(t / 900)
    c.sombra(x - 380)
    c.muneco(b, _corre(t + 300, 1.06), x - 380 + 46 * math.sin(t / 620))
    c.sombra(x)
    c.muneco(a, _corre(t, ca=8), x)
    toque = (t % 1280) / 1280                                   # un toque largo y la vuelve a alcanzar
    c.balon(x + 130 + 170 * 4 * toque * (1 - toque), 650, t * .6)


def _g_tiro(c, a, b, t, n):
    c.rapidas(t, .8)
    if t > 1000:
        c.polvo(1010, 690, t - 1000)
    c.muneco(b, _corre(t) if t < 850 else _poses(t, (850, _corre(850), _suave), (1080, POSES['barrida'], _frena)), _llega(t, 1250, 1560, 1040), espejo=True)
    c.sombra(470)
    c.muneco(a, _patea(t, 640, 1000, LAMENTO) if t < 1950 else _vaiven(LAMENTO, LAMENTO2, t - 1950), _llega(t, 900, -260, 470))
    x, y = _tramos(t, [(0, 640, 652), (1000, 640, 640), (1620, 1500, -210)])
    c.balon(x, y, max(0, t - 1000) * .8)
    c.golpe(630, 620, t - 1000)


def _al_arco(c, a, t, camino, toca):
    c.sombra(440)
    c.muneco(a, _patea(t, 600, 950, LAMENTO) if t < 1900 else _vaiven(LAMENTO, LAMENTO2, t - 1900), _llega(t, 850, -260, 440))
    c.balon(*_tramos(t, camino), max(0, t - 950) * .7)
    c.golpe(600, 620, t - 950)
    c.golpe(*toca, 240, ROJO)


def _g_ocasion(c, a, b, t, n):
    _al_arco(c, a, t, [(0, 610, 652), (950, 610, 640), (1300, 850, 250), (1950, 330, -190)], (850, 250, t - 1300))


def _g_penal_fallado(c, a, b, t, n):
    if n % 2:
        _al_arco(c, a, t, [(0, 610, 652), (950, 610, 640), (1350, 1120, 110), (1900, 1420, -210)], (1120, 110, t - 1350))
    else:
        _al_arco(c, a, t, [(0, 610, 652), (950, 610, 640), (1500, 1180, -210)], (0, 0, -1))


def _g_atajada(c, a, b, t, n):
    x = _llega(max(0, t - 640), 480, 420, 560)
    if t < 1500:
        pose = _poses(t, (0, G.ESPERA, _suave), (420, G.ESPERA, _suave), (640, G.AGACHADO, _suave), (980, POSES['vuelo'], _frena), (1500, {**POSES['vuelo'], 'altura': 90}, _suave))
    else:
        pose = _poses(t, (1500, {**POSES['vuelo'], 'altura': 90}, _suave), (1900, G.AGACHADO, _suave), (2200, G.ALZA_PUNO, _frena))
        pose = pose if t < 2200 else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 2200)
    mx, my = c.parte(a, POSES['vuelo'], 'mano2', 560) if a is not None else (900, 200)
    c.golpe(mx + 60, my, t - 980, 260)
    c.balon(*_tramos(t, [(0, 1560, 640), (430, 1560, 640), (980, mx + 60, my - 10), (1500, 1450, -190)]), t * .8, .95)
    c.muneco(a, pose, x)


def _g_defensa(c, a, b, t, n):
    c.rapidas(t, .7)
    c.sombra(520)
    c.muneco(b, _corre(t) if t < 950 else _poses(t, (950, _corre(950), _suave), (1200, G.PALOMITA0, _frena), (1700, LAMENTO, _suave)) if t < 1700
             else _vaiven(LAMENTO, LAMENTO2, t - 1700), _llega(t, 1500, -300, 470))
    c.polvo(900, 690, t - 800)
    pose = _corre(t) if t < 620 else _poses(t, (620, _corre(620), _suave), (900, POSES['barrida'], _frena), (1700, POSES['barrida'], _suave), (2200, G.ALZA_PUNO, _suave))
    c.muneco(a, pose if t < 2200 else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 2200), _llega(t, 1100, 1560, 960), espejo=True)
    bx = _llega(min(t, 950), 1500, -300, 470) + 190
    c.balon(*(_tramos(t, [(950, bx, 645), (1600, -160, -80)]) if t > 950 else (bx, 650)), t * .5)
    c.golpe(700, 630, t - 950)


def _g_falta(c, a, b, t, n):
    c.muneco(b, _cae(t, 800), _llega(t, 1300, -40, 900))
    pose = _corre(t) if t < 520 else _poses(t, (520, _corre(520), _suave), (800, POSES['barrida'], _frena), (1500, POSES['barrida'], _suave), (1950, PROTESTA, _suave))
    c.muneco(a, pose if t < 1950 else _vaiven(PROTESTA, POSES['brazos'], t - 1950, 520), _llega(t, 1150, -460, 430))
    c.polvo(620, 690, t - 780, 18)
    c.golpe(690, 600, t - 800, 220)
    if t > 1400:
        c.mareo(840, 330, t)


def _g_tarjeta(c, a, b, t, n, roja=False):
    sale = roja and t > 2300
    if a is not None:
        x = 980 + (max(0, t - 2300) * .22 if sale else 0)
        c.sombra(x)
        c.muneco(a, _corre(t, .55, to=10, ca=26) if sale else _vaiven(PROTESTA, LAMENTO, t, 560), x, espejo=not sale)
        if not sale:
            c.cosa('garabato', 1130 + 6 * math.sin(t / 45), 50 + 5 * math.cos(t / 38), _rebote((t - 700) / 300), 0)
    if b is not None:
        pose = _corre(t, .8) if t < 520 else _poses(t, (520, _corre(520, .8), _suave), (700, POSES['parado'], _suave), (930, POSES['tarjeta'], _frena))
        x = _llega(t, 620, -160, 450)
        c.sombra(x)
        if t > 760:
            hx, hy = c.parte(b, pose, 'mano2', x)
            c.golpe(hx, hy - 50, t - 900, 300, PAPEL)
            c.cosa('roja' if roja else 'amarilla', hx + 14, hy - 56, 1.35 * _rebote((t - 760) / 260), -10 + 5 * math.sin(t / 200))
        c.muneco(b, pose, x)


def _g_roja(c, a, b, t, n):
    _g_tarjeta(c, a, b, t, n, True)


def _g_lesion(c, a, b, t, n):
    x = _llega(t, 1100, -260, 660)
    c.sombra(x, 230)
    c.muneco(a, _cae(t, 640), x)
    c.polvo(x, 690, t - 900, 16)
    c.golpe(x + 60, 600, t - 660, 220)
    if t > 1300:
        c.mareo(x - 110, 330, t)


def _g_cambio(c, a, b, t, n):
    if b is not None:
        x = 700 + t * .3
        c.sombra(x)
        c.muneco(b, _corre(t, .6, to=6, ca=18), x)
    x = _llega(t, 1300, -320, 470)
    c.sombra(x)
    c.muneco(a, _corre(t, 1.05) if t < 1000 else _poses(t, (1000, _corre(1000, 1.05), _suave), (1300, G.AGACHADO, _suave), (1600, G.ALZA_PUNO, _frena)) if t < 1600
             else _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t - 1600), x)


def _g_descanso(c, a, b, t, n):
    for p, x, espejo, d in ((b, 940, True, 200), (a, 340, False, 0)):
        c.sombra(x)
        c.muneco(p, _vaiven(POSES['abatido'], {**POSES['abatido'], 'to': 16, 'ca': 18}, t + d, 900), x, espejo=espejo)
        c.gotas(x + (-30 if espejo else 30), 130, t + d * 3, 2)


def _g_inicio(c, a, b, t, n):
    for p, x, espejo in ((b, 910, True), (a, 370, False)):
        c.sombra(x)
        c.muneco(p, _vaiven(POSES['pose'], {**POSES['pose'], 'to': 5, 'ca': 6}, t + 300 * espejo, 700), x, espejo=espejo)
    c.sombra(640, 70)
    c.balon(640, 645 - 230 * abs(math.sin(t / 380)) * max(.25, 1 - t / 5000), t * .2, .84)


def _g_dt(c, a, b, t, n):
    c.sombra(640)
    ps = (POSES['senala'], POSES['tarjeta'], PROTESTA, POSES['senala'])
    i, u = divmod(t / 850, 1)
    c.muneco(a, E.intermedia(ps[int(i) % 4], ps[(int(i) + 1) % 4], _suave(u * 2.6)), 640)


def _g_furia(c, a, b, t, n):
    c.estrella(640, 380, 470 + 40 * math.sin(t / 120), ROJO, 17, t / 2600)
    c.muneco(a, _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, t, 260), 620 + 5 * math.sin(t / 34))


def _g_gol(c, a, b, t, n):
    pose, falta = G._pose_festejo({'clase': '', 'n': n, 'k': 1.0}, t)
    c.muneco(a, pose, 650 - 760 * falta)


# ════════════════════════════════════════════════════════════ las situaciones
def _g_perro(c, a, b, t, n):
    c.rapidas(t, .5)
    i, u = divmod(t / 2700, 1)
    ida = int(i) % 2 == 0

    def x(v):
        return v if ida else 1300 - v
    p = -250 + 2150 * u
    c.sombra(x(p))
    c.balon(x(p + 300), 640, t * (.7 if ida else -.7))
    c.cosa('perro', x(p), 575 - 42 * abs(math.sin(t / 95)), 1, 9 * math.sin(t / 95) * (1 if ida else -1), not ida)
    c.sombra(x(p - 470))
    c.muneco(a, _corre(t, 1.15, to=22, bo=.8), x(p - 470), espejo=not ida)
    c.gotas(x(p - 450), 150, t, 2)


def _g_gallina(c, a, b, t, n):
    x, va = 760 + 330 * math.sin(t / 560), math.cos(t / 560) > 0
    y = 555 - 60 * abs(math.sin(t / 130))
    xa = 760 + 330 * math.sin(t / 560 - .75) + (-190 if va else 190)
    c.sombra(xa)
    lanza = _01(1 - abs((t % 1760) - 1300) / 330)
    c.muneco(a, E.intermedia(_corre(t, 1.1, to=26), G.AGACHADO, lanza), xa, espejo=not va)
    c.sombra(x, 90)
    c.cosa('gallina', x, y, 1, 10 * math.sin(t / 90), not va)
    for i in range(4):                                         # plumas
        u = (t / 900 + i / 4) % 1
        c.cosa('gota', x - 60 + i * 40, y - 60 - 130 * u, .7 * (1 - u), 90 * u + i * 40)


def _g_dron(c, a, b, t, n):
    x, y = 720 + 260 * math.sin(t / 760), 90 + 36 * math.sin(t / 310)
    xa = 720 + 260 * math.sin(t / 760 - .5)
    c.sombra(xa)
    c.muneco(a, _salta(t), xa - 40, espejo=math.cos(t / 760) < 0)
    c.cosa('dron', x, y, .9, 8 * math.sin(t / 240))


def _gotea(c, t, n=70):
    if c.s is None:
        return
    for i in range(n):
        v = 1.5 + ruido(i + 5) * .8
        y = -140 + (ruido(i + 40) * 960 + t * v) % 960
        x, largo = -200 + ruido(i + 77) * 1800 - y * .3, 50 + ruido(i + 9) * 60
        pygame.draw.line(c.s, TINTA if i % 3 else PAPEL, c.m(x, y), c.m(x - largo * .32, y + largo), 2)
    for i in range(9):
        u = (t / 520 + ruido(i + 3)) % 1
        px, py = c.m(120 + i * 140, 690)
        r = 70 * u * c.z
        pygame.draw.ellipse(c.s, (110, 110, 110), (px - r, py - r * .22, r * 2, r * .44), 2)


def _g_lluvia(c, a, b, t, n):
    x = 540 + 60 * math.sin(t / 1100)
    c.sombra(x)
    c.muneco(a, _corre(t, .75, to=26, ca=22), x)
    c.balon(x + 250 + 26 * math.sin(t / 380), 652, 20 * math.sin(t / 380))
    _gotea(c, t)


def _g_charco(c, a, b, t, n):
    x = _tramos(t, [(0, -260, 0), (620, 330, 0), (1500, 860, 0)])[0]
    pose = _corre(t, 1.1) if t < 620 else _poses(t, (620, _corre(620, 1.1), _suave), (760, G.ABRE, _suave), (1000, G.ABRE2, _suave), (1200, G.VOLTEO, _suave), (1500, CAIDO, _acelera))
    c.sombra(x, 230)
    c.muneco(a, pose if t < 1500 else _vaiven(CAIDO, {**CAIDO, 'ca': -10}, t - 1500, 700), x)
    for i in range(12):                                        # el chapuzón
        u = (t - 1480) / 700
        if 0 < u < 1:
            d = (ruido(i + 3) - .5) * 700
            c.cosa('gota', x + d * u, 660 - (300 + ruido(i) * 260) * u + 620 * u * u, 1.3, d * .1)
    c.balon(330, 662, 0)
    _gotea(c, t, 34)


def _g_humo(c, a, b, t, n):
    c.sombra(600)
    c.muneco(a, _vaiven(POSES['abatido'], LAMENTO, t, 520), 600)
    for i in range(24):
        x = 1500 - (ruido(i + 3) * 1900 + t * (.12 + ruido(i) * .16)) % 1900
        y = 640 - ruido(i + 30) * 470 + 20 * math.sin(t / 400 + i)
        if i % 3 or abs(x - 600) > 200:
            c.cosa('nube', x, y, .8 + ruido(i + 60) * 1.1, 0)


def _g_viento(c, a, b, t, n):
    c.rapidas(t * 1.5, 1.6)
    x = 655 + 45 * math.cos(t / 2600 * math.tau)
    c.sombra(x)
    c.muneco(a, _corre(t, .7, to=40, ca=30), x)
    for i, cosa in enumerate(('papel', 'gota', 'papel', 'nube', 'papel')):
        u = (t / 1500 + i / 5) % 1
        c.cosa(cosa, 1500 - 1750 * u, 120 + i * 100 + 70 * math.sin(u * 9 + i), .55, t * .4 + i * 60)
    c.balon(1500 - (t * .8) % 1900, 640 - 60 * abs(math.sin(t / 190)), -t * .6)


def _g_apagon(c, a, b, t, n):
    c.sombra(620)
    c.muneco(a, _vaiven(PROTESTA, G.ESPERA, t, 640), 620, espejo=int(t / 1100) % 2 == 1)
    if c.s is not None:
        titila = t < 1300 and int(t / 130) % 3 == 0
        velo = pygame.Surface(c.r.size, pygame.SRCALPHA)
        velo.fill((0, 0, 0, 40 if titila else 165))
        x = c.m(620 + 330 * math.sin(t / 900), 0)[0] - c.r.x    # la linterna de alguien
        if not titila:
            pygame.draw.polygon(velo, (0, 0, 0, 20), [(x - 20, 0), (x + 20, 0), (x + 120, c.r.h), (x - 120, c.r.h)])
        c.s.blit(velo, c.r)


def _g_balon(c, a, b, t, n):
    c.sombra(430)
    c.muneco(a, _patea(t, 560, 880, PROTESTA) if t < 1780 else _vaiven(PROTESTA, POSES['brazos'], t - 1780, 560), _llega(t, 800, -260, 430))
    if t < 880:
        c.balon(600, 652)
    elif t < 2500:                                              # sale como un globo que se suelta
        u = (t - 880) / 1620
        r = 270 * (1 - u)
        c.cosa('roto', 850 + 160 * u + r * math.cos(u * 21), 330 + 290 * u ** 2 + r * .6 * math.sin(u * 21), .8 + .3 * u, u * 1500)
    else:
        c.cosa('roto', 1010, 640 - 26 * abs(math.sin(t / 90)) * max(0, 1 - (t - 2500) / 500), 1.1, 0)
    c.golpe(600, 620, t - 880, 260, ROJO)


def _g_bota(c, a, b, t, n):
    c.sombra(440)
    c.muneco(a, _patea(t, 560, 880, POSES['domina']) if t < 1780 else _vaiven(POSES['domina'], LAMENTO, t - 1780, 620), _llega(t, 800, -260, 440))
    if t > 880:
        u = min(1, (t - 880) / 1500)
        y = 560 - 1900 * u * (1 - u) * 1.15 + 90 * u
        c.cosa('bota', _mix(640, 1090, u), y, 1, -t * .7 if u < 1 else -20)
        c.polvo(1090, 690, t - 2380)
    c.balon(620 if t < 880 else 620 + 40 * _frena((t - 880) / 500), 652)


def _otro(n: int) -> Y.Persona:
    """Alguien de la tribuna."""
    if n not in _GENTE:
        _GENTE[n] = Y.Persona(PJ.rasgos(type('H', (), {'id': 4421 + n})()),
                              {'uno': (214, 214, 214), 'dos': (90, 90, 90), 'diseno': 'franjas', 'pantalon': (120, 120, 120), 'medias': (255, 255, 255),
                               'guante': False}, None, ('tribuna', n))
    return _GENTE[n]


_GENTE: dict = {}


def _g_hincha(c, a, b, t, n):
    h, sale = _otro(n % 4), t > 2700
    x = _llega(t, 1000, 1560, 800) if not sale else 800 + (t - 2700) * .75
    c.sombra(520)
    c.muneco(a, _une(t, 2700, lambda q: _une(q, 900, lambda w: _vaiven(PROTESTA, LAMENTO, w, 600), lambda w: _salta(w - 900, 760, POSES['euforia'], G.ESPERA)),
                    lambda q: _vaiven(PROTESTA, LAMENTO, q, 600)), 520)
    c.sombra(x)
    c.muneco(h, _une(t, 2700, lambda q: _une(q, 800, lambda w: _corre(w, 1.2, bo=1), lambda w: _salta(w - 800, 760, POSES['brazos'], G.ESPERA)),
                    lambda q: _corre(q, 1.2, bo=1)), x, espejo=not sale)
    if 900 < t < 2700:
        for i in range(3):
            u = ((t - 900) / 1100 + i / 3) % 1
            c.cosa('corazon', 660 + 60 * math.sin(u * 6 + i), 190 - 230 * u, .8 * (1 - u))


def _g_pelea(c, a, b, t, n):
    va = 46 * math.sin(t / 170)
    c.sombra(430)
    c.muneco(a, _vaiven(PROTESTA, G.ALZA_PUNO, t, 340), 430 + va)
    if b is not None:
        c.sombra(890)
        c.muneco(b, _vaiven(G.BAJA_PUNO, PROTESTA, t, 390), 890 + va, espejo=True)
    c.cosa('garabato', 670 + 8 * math.sin(t / 40), 60 + 8 * math.cos(t / 47), 1 + .1 * math.sin(t / 160))
    c.polvo(650, 670, t % 900, 14, 850)


def _g_choque(c, a, b, t, n):
    otro = b or _otro(1)
    c.muneco(otro, _cae(t, 620), _tramos(t, [(0, 1500, 0), (620, 760, 0), (1100, 1000, 0)])[0], espejo=True)
    c.muneco(a, _cae(t, 620), _tramos(t, [(0, -200, 0), (620, 540, 0), (1100, 330, 0)])[0])
    c.golpe(650, 250, t - 620, 330, ROJO)
    if t > 1200:
        c.mareo(260, 330, t)
        c.mareo(1080, 330, -t)


def _abeja(c, x, y, t):
    if c.s is None:
        return
    px, py = c.m(x, y)
    k = c.z * 1.25
    pygame.draw.ellipse(c.s, PAPEL, (px - 10 * k, py - (24 + 5 * math.sin(t / 18)) * k, 20 * k, 17 * k))
    pygame.draw.ellipse(c.s, TINTA, (px - 20 * k, py - 14 * k, 40 * k, 28 * k))
    pygame.draw.ellipse(c.s, V.CARTA, (px - 16 * k, py - 10 * k, 32 * k, 20 * k))
    pygame.draw.line(c.s, TINTA, (px, py - 10 * k), (px, py + 9 * k), 2)


def _g_abejas(c, a, b, t, n):
    tira = t > 3000
    u = t / 720
    x, va = 640 + 380 * math.sin(u), math.cos(u) > 0
    if tira:
        x, va = 640 + 380 * math.sin(3000 / 720), True
    c.sombra(x)
    c.muneco(a, _corre(t, 1.3, bo=1, to=20) if not tira else _poses(t, (3000, _corre(3000), _suave), (3350, CAIDO, _suave)), x, espejo=not va)
    for i in range(16):
        f = u - .28 - ruido(i) * .3
        bx = 640 + 380 * math.sin(f if not tira else 3000 / 720) + 90 * math.sin(t / 130 + i * 2.1)
        _abeja(c, bx, 200 + 200 * ruido(i + 5) + 46 * math.cos(t / 105 + i), t + i * 40)


def _g_laser(c, a, b, t, n):
    c.sombra(470)
    pose = _vaiven(LAMENTO, LAMENTO2, t, 480)
    c.muneco(a, pose, 470 + 12 * math.sin(t / 260))
    if c.s is not None and a is not None:
        x, y = c.parte(a, pose, 'cara', 470)
        x, y = x + 34 + 26 * math.sin(t / 210), y + 22 * math.cos(t / 170)
        for ancho, color in ((9, TINTA), (5, (60, 200, 70))):
            pygame.draw.line(c.s, color, c.m(1500, 40), c.m(x, y), ancho)
        c.estrella(x, y, 46 + 10 * math.sin(t / 60), (60, 200, 70), 9, t / 300)


def _g_musica(c, a, b, t, n):
    paso = int(t / 520)
    ps = (POSES['brazos'], POSES['euforia'], G.ALZA_PUNO, G.ABRE)
    u = (t % 520) / 520
    c.sombra(520)
    c.muneco(a, E.intermedia(ps[paso % 4], ps[(paso + 1) % 4], _suave(u)), 520 + 34 * math.sin(t / 520 * math.pi), 34 * math.sin(math.pi * u), espejo=paso % 4 > 1)
    for i in range(6):
        v = (t / 2100 + i / 6) % 1
        c.cosa('nota', 830 + (i % 3) * 170 + 40 * math.sin(v * 7 + i), 620 - 720 * v, (.7 + .4 * (i % 2)) * min(1, 6 * (1 - v)), 14 * math.sin(v * 9 + i))


def _g_susto(c, a, b, t, n):
    c.sombra(470)
    c.muneco(a, _poses(t, (0, POSES['parado'], _suave), (160, G.AGACHADO, _suave), (420, POSES['salto'], _frena), (720, LAMENTO, _acelera)) if t < 720
             else _vaiven(LAMENTO, PROTESTA, t - 720, 620), 470)
    for i, (x, y, s, g) in enumerate(((880, 190, 1.0, -10), (1060, 300, .7, -22))):
        c.cosa('signo', x, y - 16 * abs(math.sin(t / 230 + i)), s * _rebote((t - 200 - i * 140) / 260), g + 5 * math.sin(t / 190 + i))


def _g_flores(c, a, b, t, n):
    c.sombra(560)
    c.muneco(a, _vaiven(POSES['pose'], G.ABRE, t, 760), 560)
    for i in range(6):
        u = (t / 1900 + i / 6) % 1
        c.cosa('flor' if i % 2 else 'corazon', _mix(1450, 620 + i * 40, u), 260 - 900 * u * (1 - u) + 400 * u, .75, 300 * u + i * 50)


def _g_corazon(c, a, b, t, n):
    c.sombra(480)
    c.muneco(a, _vaiven(PROTESTA, POSES['brazos'], t, 500) if t < 900 else _poses(t, (900, PROTESTA, _suave), (1400, POSES['abatido'], _suave)) if t < 1400
             else _vaiven(POSES['abatido'], LAMENTO, t - 1400, 900), 480)
    roto = t > 900
    c.cosa('corazon_roto' if roto else 'corazon', 930, 230 + (min(330, (t - 900) * .12) if roto else 0), 1.9 + (.16 * math.sin(t / 110) if not roto else 0),
           8 * math.sin(t / 60) if 900 < t < 1300 else 0)
    c.golpe(930, 230, t - 900, 330)


def _g_poste(c, a, b, t, n):
    if c.s is not None:
        d = 9 * math.sin(t / 30) * max(0, 1 - abs(t - 900) / 500) if t > 640 else 0
        for ancho, color in ((44, TINTA), (30, PAPEL)):
            pygame.draw.line(c.s, color, c.m(830 + d, -80), c.m(830, 690), round(ancho * c.z))
    x = _tramos(t, [(0, -260, 0), (640, 690, 0), (1200, 540, 0)])[0]
    c.muneco(a, _cae(t, 640), x)
    c.golpe(820, 250, t - 640, 320, ROJO)
    if t > 1250:
        c.mareo(x - 110, 330, t)


def _g_valla(c, a, b, t, n):
    x = _tramos(t, [(0, -260, 0), (700, 700, 0), (1250, 860, 0)])[0]
    c.cosa('valla', 900 + 120 * _frena((t - 700) / 500), 690 - 10 * _01((t - 700) / 500), 1.1, -84 * _rebote((t - 700) / 420) if t > 700 else 0)
    c.muneco(a, _cae(t, 700), x)
    c.golpe(820, 420, t - 700, 330, ROJO)
    c.polvo(900, 690, t - 800, 20, 900)
    if t > 1350:
        c.mareo(x - 100, 330, t)


def _g_voltereta(c, a, b, t, n):
    pose = _corre(t, 1.1) if t < 560 else _poses(t, (560, _corre(560, 1.1), _suave), (720, G.AGACHADO, _suave), (980, G.VOLTEO, _suave), (1250, POSES['chilena'], _suave), (1600, CAIDO, _acelera))
    x = _llega(t, 1700, -260, 700)
    c.sombra(x)
    c.muneco(a, pose if t < 1600 else _vaiven(CAIDO, {**CAIDO, 'to': -38, 'ca': -8}, t - 1600, 560), x)
    c.polvo(x, 690, t - 1560, 18)
    c.golpe(x, 640, t - 1580, 240)
    if t > 1900:
        c.mareo(x - 110, 330, t)


def _g_piscinazo(c, a, b, t, n):
    c.muneco(b, _une(t, 700, lambda q: _corre(q, .9), lambda q: _vaiven(POSES['brazos'], PROTESTA, q - 700, 600)), _llega(t, 900, -420, 240))
    x = _tramos(t, [(0, -60, 0), (560, 480, 0), (1300, 930, 0)])[0]
    if t < 1300:
        pose = _corre(t) if t < 560 else _poses(t, (560, _corre(560), _suave), (800, G.PALOMITA, _frena), (1300, {**G.PALOMITA, 'altura': 24, 'to': 86}, _acelera))
    else:
        pose = _poses(t, (1300, {**G.PALOMITA, 'altura': 24, 'to': 86}, _suave), (1650, CAIDO, _suave)) if t < 1650 else _vaiven(CAIDO, {**CAIDO, 'to': -42, 'm2': 116}, t - 1650, 330)
    c.muneco(a, pose, x)
    c.polvo(x, 690, t - 1280, 20)


def _g_jalon(c, a, b, t, n):
    c.rapidas(t, .5)
    x = 760 + 40 * math.sin(t / 210)
    if b is not None and a is not None:
        c.muneco(b, _vaiven(G.AGACHADO, {**G.AGACHADO, 'to': 4}, t, 260), 360 + 24 * math.sin(t / 210 - .6))
        if c.s is not None:
            y = 330 + 8 * math.sin(t / 70)
            tela = [c.m(470, y - 16), c.m(x - 40, 250), c.m(x - 40, 380), c.m(470, y + 16)]
            _poli(c.s, tela, tuple(a.ropa['uno'][:3]))
            pygame.draw.lines(c.s, TINTA, True, tela, 3)
    c.muneco(a, _corre(t, 1.35, to=24, bo=1), x)
    c.gotas(x + 20, 140, t, 2)


def _g_calor(c, a, b, t, n):
    c.cosa('sol', 1010, 170, 1 + .05 * math.sin(t / 240), t / 28)
    c.sombra(500)
    c.muneco(a, _vaiven(POSES['abatido'], LAMENTO2, t, 1000), 500 + 14 * math.sin(t / 700))
    c.gotas(520, 150, t, 5)


def _g_silbidos(c, a, b, t, n):
    para = t > 850
    x = _llega(t, 1100, -260, 520)
    c.sombra(x)
    c.muneco(a, _une(t, 850, _corre, lambda q: _vaiven(G.ESPERA, PROTESTA, q - 850, 520)), x, espejo=para and int((t - 850) / 900) % 2 == 1)
    c.balon(_llega(t, 1700, -80, 1080), 652, t * .4 if t < 1700 else 0)
    if para and c.s is not None:                              # el pitido, en ondas
        for k in range(3):
            u = ((t - 850) / 800 + k / 3) % 1
            px, py = c.m(1180, 70)
            pygame.draw.circle(c.s, TINTA, (px, py), (40 + 280 * u) * c.z, max(1, round(7 * (1 - u))))


def _g_masaje(c, a, b, t, n):
    c.sombra(620)
    if t < 1500:
        c.muneco(a, _vaiven(CAIDO, {**CAIDO, 'ca': -10}, t, 420), 640)
        for i in range(9):
            u = (t / 620 + i / 9) % 1
            c.cosa('nube', _mix(1100, 800, u) + 20 * math.sin(i), _mix(360, 560, u) + (i % 3 - 1) * 46 * u, .3 + .7 * u)
    else:
        c.muneco(a, _poses(t, (1500, CAIDO, _suave), (1750, G.AGACHADO, _suave)) if t < 1750 else _salta(t - 1750, 820), 640)
        c.golpe(640, 400, t - 1520, 360)


def _g_empanada(c, a, b, t, n):
    c.sombra(520)
    pose = _vaiven(POSES['parado'], G.ESPERA, t, 400) if t < 950 else _poses(t, (950, G.ESPERA, _suave), (1150, POSES['muestra'], _frena))
    if t > 1900:
        pose = _vaiven(POSES['muestra'], {**POSES['muestra'], 'ca': 24, 'bo': 1}, t, 230)
    c.muneco(a, pose, 520)
    u = _01(t / 1100)
    if t < 1100:
        c.cosa('empanada', _mix(1500, 530, u), 160 - 800 * u * (1 - u) + 200 * u, 1, 720 * u)
    else:                                                       # a mordiscos
        c.cosa('empanada', 530, 360 - 80 * _suave((t - 1700) / 300), 1 - .22 * min(3, max(0, int((t - 1900) / 460))))
        c.golpe(530, 360, t - 1100, 200)


def _g_empacho(c, a, b, t, n):
    x = _mix(-120, 640, _frena(t / 1500)) + 70 * math.sin(max(0, t - 1500) / 800)
    c.sombra(x)
    c.muneco(a, _corre(t, .9, to=34, ca=26), x)
    c.gotas(x + 40, 210, t, 5)


def _g_papelito(c, a, b, t, n):
    u = _01(t / 1300)
    c.sombra(520)
    c.muneco(a, _une(t, 2300, lambda q: _une(q, 1100, lambda w: _vaiven(POSES['parado'], G.ESPERA, w, 600), lambda w: POSES['muestra'], 260),
                    lambda q: _vaiven(G.ALZA_PUNO, G.BAJA_PUNO, q - 2300, 300)), 520)
    if t < 2300:
        c.cosa('papel', _mix(1200, 535, u) + 80 * math.sin(u * 14) * (1 - u), _mix(-60, 345, u), .95, 30 * math.sin(u * 14) * (1 - u))
    else:
        c.cosa('papel', 535 - (t - 2300) * .3, 345 - (t - 2300) * .35, .95, t * .5)


def _g_joyas(c, a, b, t, n):
    c.sombra(560)
    c.muneco(a, _vaiven(POSES['muestra'], PROTESTA, t, 800), 560)
    for i in range(5):
        u = (t / 700 + ruido(i + 2)) % 1
        c.estrella(430 + 260 * ruido(i + 7), 150 + 260 * ruido(i + 11), 56 * math.sin(math.pi * u), PAPEL, 4, u * 2)


def _g_arenga(c, a, b, t, n):
    if t < 2100:
        c.estrella(620, 330, (420 + 30 * math.sin(t / 90)) * (1 - _acelera((t - 1850) / 250)), PAPEL, 17, t / 2000)
    if t > 1900:
        c.rapidas(t, 1.4 * _01((t - 1900) / 300))
    c.muneco(a, _une(t, 1900, lambda q: _vaiven(G.ALZA_PUNO, POSES['senala'], q, 330), lambda q: _corre(q, 1.4, bo=1, to=20)),
             600 + 90 * math.sin(max(0, t - 1900) / 700))


def _g_calambre(c, a, b, t, n):
    c.sombra(820, 230)
    c.muneco(V.arbitro(''), _vaiven(CAIDO, {**CAIDO, 'm2': 112, 'r2': 60, 'ca': -8}, t, 420), 860)
    c.sombra(470)
    c.muneco(a, _vaiven(G.AGACHADO, {**G.AGACHADO, 'to': 44, 'ca': 10}, t, 420), 470)
    c.gotas(780, 330, t, 3)


def _g_mordisco(c, a, b, t, n):
    c.muneco(b or _otro(2), _une(t, 800, _corre, lambda q: _salta(q - 800, 620, LAMENTO, PROTESTA), 120), _llega(t, 1000, 100, 820))
    c.muneco(a, _corre(t, 1.2, to=24, bo=1) if t < 640 else _poses(t, (640, _corre(640, 1.2), _suave), (850, G.PALOMITA0, _frena), (1400, PROTESTA, _suave)) if t < 1400
             else _vaiven(PROTESTA, POSES['brazos'], t - 1400, 600), _llega(t, 1000, -500, 480))
    c.golpe(760, 200, t - 820, 300, ROJO)


GUIONES = {n[3:]: f for n, f in list(globals().items()) if n.startswith('_g_')}
GUIONES['amarilla'] = GUIONES.pop('tarjeta')
DE_INCIDENTE = {
    'perro_cancha': 'perro', 'lluvia_fuerte': 'lluvia', 'apagon': 'apagon', 'hincha_abrazo': 'hincha', 'balon_pinchado': 'balon', 'guayo_roto': 'bota',
    'dt_reclama': 'pelea', 'pelea_banco': 'pelea', 'pito_tribuna': 'silbidos', 'arbitro_calambre': 'calambre', 'ola': 'musica', 'humo': 'humo', 'laser': 'laser',
    'valla': 'valla', 'choque_companeros': 'choque', 'celebra_antes': 'voltereta', 'golpe_palo': 'poste', 'mordisco': 'mordisco', 'cabezazo_mascota': 'perro',
    'simulacion': 'piscinazo', 'camiseta_jalon': 'jalon', 'viento': 'viento', 'calor': 'calor', 'charco': 'charco', 'banda_papayera': 'musica',
    'silbatina': 'silbidos', 'ole': 'musica', 'masajista': 'masaje', 'empanada': 'empanada', 'empacho': 'empacho', 'novia_tribuna': 'flores',
    'ex_tribuna': 'corazon', 'gallina': 'gallina', 'dron': 'dron', 'papelito': 'papelito', 'cadenita': 'joyas', 'sprint_epico': 'arenga', 'himno': 'musica',
    'abejas': 'abejas', 'mascota_baila': 'musica',
}
CON_RIVAL = ('pelea', 'jalon', 'piscinazo', 'mordisco')          # situaciones en las que también sale uno del otro equipo
MS_GUION = 4200                                                  # hasta dónde hace falta preparar: después todo se repite


# el dibujo quieto se acerca a los del piso; aquí antes van de pie y hay que verles la cabeza
# las que saltan alto o se tiran largo necesitan más aire arriba para que no se les corte la cabeza
AIRE = (650, 306, .375)
CAMARA_GUION = {g: AIRE for g in ('dron', 'masaje', 'musica', 'susto', 'hincha', 'abejas', 'voltereta', 'mordisco', 'piscinazo', 'arenga')}
CAMARA_GUION.update(ataque=(690, 306, .385), defensa=(690, 322, .4))
CAMARAS = {'falta': V.CAMARA_NORMAL, 'defensa': V.CAMARA_NORMAL, 'lesion': V.CAMARA_NORMAL, 'amarilla': (690, 95, .4), 'roja': (690, 95, .4)}


def guion(v: dict) -> Optional[str]:
    g = v.get('guion') or v.get('escena')
    return g if g in GUIONES else None


def _camara(v: dict) -> tuple:
    return CAMARA_GUION.get(guion(v)) or CAMARAS.get(v['escena']) or V.CAMARA.get(v['escena'], V.CAMARA_NORMAL)


def _actuar(c: Cuadro, v: dict, personas: tuple, ms: float) -> None:
    """`personas`: (a, b) y después los de v['mas'], en ese orden."""
    c.v, c.mas = v, dict(zip(v.get('mas') or {}, personas[2:]))
    GUIONES[guion(v)](c, personas[0], personas[1], ms, v.get('n', 0))


def preparar(v: dict, personas: tuple) -> None:
    """Deja pintadas las piezas que pide el guion (lo pesado), sin tocar la pantalla."""
    ensayar(lambda c, t: _actuar(c, v, personas, t), camara=_camara(v))


def ensayar(actuar, hasta: int = MS_GUION, camara: tuple = (640, 300, .5)) -> None:
    """Recorre `actuar(cuadro, ms)` sin pantalla y pinta las piezas de todas las poses que use."""
    c = Cuadro(None, (0, 0, 10, 10), camara)
    for t in range(0, hasta, 60):
        actuar(c, t)
    for p, espejo, poses in c.poses.values():
        marioneta.de(p, espejo).preparar(poses)


_LISTAS: set = set()


def alistar(clave: tuple, actuar, hasta: int = MS_GUION, turno: int = 1) -> bool:
    """¿Ya se puede mover esta escena sin tirones? La primera vez la manda a pintar al hilo de vinetas.py."""
    def pintar():
        try:
            ensayar(actuar, hasta)
        except Exception as e:
            logger.error(f"No se pudo preparar la escena {clave[0]}: {e}", exc_info=True)
        _LISTAS.add(clave)
    if clave not in _LISTAS:
        V.encargar(('escena viva', *clave), pintar, turno)
    return clave in _LISTAS


def dibujar(screen, v: dict, personas: tuple, rect, ms: float) -> bool:
    """El instante `ms` sobre el fondo que ya está en `rect`. False si el guion falló (se ve entonces el dibujo quieto)."""
    r, antes = pygame.Rect(rect), screen.get_clip()
    screen.set_clip(r.clip(antes))
    try:
        _actuar(Cuadro(screen, r, _camara(v)), v, personas, ms)
        return True
    except Exception as e:
        logger.error(f"No se pudo animar la viñeta {guion(v)}: {e}", exc_info=True)
        v['guion_roto'] = True
        return False
    finally:
        screen.set_clip(antes)
