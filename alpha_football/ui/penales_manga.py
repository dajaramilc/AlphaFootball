# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO MANGA DE LOS PENALES
Lo que se suma a penales_vivo.py sin cambiarle el ritmo: el cruce de miradas mientras toma carrera, el instante congelado en que
le pega, las líneas que empujan la pelota al arco y el «¡PUM!». En el tiro que define, todo va más grande.

- congela(ms, pega, define): el reloj del tiro con la parada dentro.
- alistar(...) pinta las miradas en el hilo de vinetas.py; miradas(...), lineas(...) y pum(...) dibujan.
"""
from __future__ import annotations

import logging
import math
from collections import OrderedDict

import pygame

from alpha_football.ui import manga as M, muneco as Y, personajes as PJ, vinetas as V
from alpha_football.ui.gol_animado import _01, _acelera, _estrella, _frena, _rebote
from alpha_football.ui.muneco import ruido

logger = logging.getLogger(__name__)

MS_CONGELA, MS_CONGELA_DEFINE = 110, 240
ENTRA, SALE = 220, 170                          # lo que tardan las miradas en llegar y en irse
OJOS_Y = -8                                     # a qué altura de la cabeza quedan los ojos
_ojos: OrderedDict = OrderedDict()


def congela(ms: float, pega: float, define: bool) -> float:
    """El tiempo que se ve: se para un instante en `pega` y sigue desde ahí."""
    if M.LECTURA['quieto']:
        return ms
    return min(ms, pega) if ms < pega + (dura := MS_CONGELA_DEFINE if define else MS_CONGELA) else ms - dura


def _tam(ancho: int, define: bool) -> tuple:
    return (ancho, 206) if define else (ancho // 2 + 40, 150)


def _mirada(p, tam: tuple, color: tuple, espejo: bool) -> pygame.Surface:
    """Los ojos de cerca, sobre el color de su equipo."""
    w, h = tam
    k = h / 66
    c = Y.Tinta(tam, (k, 0, 0, k, w / 2 - 12 * k, h / 2 - OJOS_Y * k))
    with PJ.con_paleta(p.paleta):
        Y.cabeza(c, p.rasgos, 0)
    s = pygame.Surface(tam)
    s.fill(color)
    for i in range(26):                         # rayas de fuerza a los lados de la cara
        y, g, largo = ruido(i + 5) * h, 1 + ruido(i + 31) * 4, w * (.12 + ruido(i + 60) * .16)
        x = 0 if i % 2 else w
        M.poligono(s, [(x, y - g), (x + (largo if i % 2 else -largo), y), (x, y + g)], M.TINTA)
    s.blit(pygame.transform.flip(c.s, True, False) if espejo else c.s, (0, 0))
    return s


def alistar(p, ancho: int, define: bool, color: tuple, espejo: bool) -> None:
    """`espejo`: el portero, que mira hacia el que patea."""
    if p is None:
        return
    clave = (p.clave, define, tuple(color), espejo)
    if clave in _ojos:
        return

    def pintar():
        try:
            _ojos[clave] = _mirada(p, _tam(ancho, define), color, espejo)
        except Exception as e:
            logger.error(f"penales: no se pudo pintar la mirada: {e}", exc_info=True)
            _ojos[clave] = None
        while len(_ojos) > 12:
            _ojos.popitem(last=False)
    V.encargar(('mirada', *clave), pintar)


def miradas(screen, r: pygame.Rect, ms: float, hasta: float, define: bool, pateador, portero, colores: tuple) -> None:
    """Dos tiras sobre el arco: el que patea entra por la izquierda y el portero por la derecha. Se van antes del golpe."""
    if not 0 <= ms < hasta:
        return
    ss = [_ojos.get((p.clave, define, tuple(color), espejo)) if p is not None else None for p, color, espejo in zip((pateador, portero), colores, (False, True))]
    if None in ss:
        return
    fuera = 0 if M.LECTURA['quieto'] else 1 - _frena(ms / ENTRA) + _acelera((ms - hasta + SALE) / SALE) * (ms > hasta - SALE)
    antes = screen.get_clip()
    screen.set_clip(r)
    w, h = ss[0].get_size()
    for i, s in enumerate(ss):
        lado = 1 if i else -1
        if define:
            x, y = r.x + round(lado * fuera * w), r.y + i * (h + 8)
        else:
            x, y = (r.right - w if i else r.x) + round(lado * fuera * w), r.centery - h // 2
        borde = [(x - 8, y - 7), (x + w + 8, y - 7), (x + w + 8, y + h + 7), (x - 8, y + h + 7)]
        M.poligono(screen, borde, M.TINTA)
        screen.blit(s, (x, y))
        if not define and i:                    # el corte inclinado entre los dos
            M.poligono(screen, [(x - 10, y - 7), (x + 44, y - 7), (x + 4, y + h + 7), (x - 10, y + h + 7)], M.PAPEL)
            pygame.draw.line(screen, M.TINTA, (x + 44, y - 7), (x + 4, y + h + 7), 6)
    screen.set_clip(antes)


def lineas(screen, r: pygame.Rect, punto: tuple, ms: float, dura: float, define: bool) -> None:
    """Rayas desde los bordes hacia donde va la pelota; el centro queda limpio para que se vea."""
    if not 0 <= ms < dura or M.LECTURA['quieto']:
        return
    antes = screen.get_clip()
    screen.set_clip(r)
    fuerza, semilla = 1 - _acelera(ms / dura), int(ms / 45)
    for i in range(44 if define else 28):
        a = i * math.tau / (44 if define else 28) + ruido(i + semilla * 7) * .12
        dentro = 250 + ruido(i + semilla * 13) * 130 + (1 - fuerza) * 260
        g = (.012 + ruido(i + 90) * (.022 if define else .012)) * fuerza
        q = [(punto[0] + math.cos(b) * d, punto[1] + math.sin(b) * d) for b, d in ((a, dentro), (a - g, 1100), (a + g, 1100))]
        M.poligono(screen, q, M.PAPEL if i % 3 else M.TINTA)
    screen.set_clip(antes)


def pum(screen, r: pygame.Rect, centro: tuple, ms: float, define: bool, color: tuple) -> None:
    """El golpe, en letras, sobre su estrella."""
    if not 0 <= ms < 420:
        return
    k = 1 if M.LECTURA['quieto'] else _rebote(_01(ms / 150)) * (1 - _acelera((ms - 300) / 120) * (ms > 300))
    if k <= .05:
        return
    def letras():
        s = pygame.Surface((300, 150), pygame.SRCALPHA)
        for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (4, 6), (-4, 4)):
            M.texto(s, "¡PUM!", (150 + dx, 78 + dy), 92, 'titulo', M.TINTA, 'center')
        M.texto(s, "¡PUM!", (150, 78), 92, 'titulo', M.PAPEL, 'center')
        return s
    k *= 1.1 if define else .85
    antes = screen.get_clip()
    screen.set_clip(r)
    _estrella(screen, *centro, 118 * k, color, 13, .1, 5)
    q = pygame.transform.rotozoom(M.capa(('pum',), letras), 9, k * .8)
    screen.blit(q, q.get_rect(center=centro))
    screen.set_clip(antes)
