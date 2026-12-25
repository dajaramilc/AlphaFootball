# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA CARA DE CADA HISTORIA
Cada una de las doce tiene su color y su emblema: salen en el capítulo, en las cartas, en el final y en el lomo del libro.

    color(hid)                       el suyo                emblema(hid, alto)       su dibujo (100 × 100, a color)
    mesa(screen, hid)                el fondo de la pantalla
    cabecera(screen, hid, …)         la barra con el emblema, el capítulo y cuánto va
    efectos_en_fichas(…)             «Vestuario ▲», «Caja ▼» como fichas verdes y rojas
"""
from __future__ import annotations

import math
import re

import pygame

from alpha_football.data.historias import HISTORIAS
from alpha_football.ui import dos_tintas as D
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import manga as M

COLORES = {
    'cancha_de_tierra': (214, 112, 44), 'ultimo_baile': (222, 164, 28), 'representante': (28, 140, 92), 'topo': (104, 80, 168),
    'banderin': (196, 38, 78), 'hijo_del_presidente': (38, 92, 196), 'viejos_amigos': (16, 146, 150), 'periodista': (84, 110, 138),
    'portero_suplente': (126, 158, 30), 'patrocinador': (190, 56, 160), 'carta_del_hincha': (52, 152, 220),
    'dos_que_no_se_hablan': (226, 88, 66),
}
SUBE, BAJA, NEUTRO = (22, 122, 66), (188, 30, 44), (70, 74, 84)
TONOS = {'bueno': ("Final feliz", (28, 140, 80)), 'agridulce': ("Final agridulce", (206, 138, 20)), 'malo': ("Final amargo", (176, 34, 52))}
R_BARRA = pygame.Rect(0, 0, 1280, 56)


def color(hid: str) -> tuple:
    return COLORES.get(hid, (120, 40, 52))


def largo(hid: str) -> int:
    """Cuántos capítulos tiene el camino más largo de la historia."""
    h = next((x for x in HISTORIAS if x['id'] == hid), None)
    if h is None:
        return 1

    def sigue(cap: str, vistos: tuple) -> int:
        if cap in vistos or cap not in h['capitulos']:
            return len(vistos)
        saltos = set()
        for op in h['capitulos'][cap]['opciones']:
            saltos |= {op.get('sigue')} | {cambio.get('sigue') for _c, cambio in op['ramas']}
        return max(sigue(s, vistos + (cap,)) if s else len(vistos) + 1 for s in saltos)
    return sigue(h['inicio'], ())


# ════════════════════════════════════════════════════════════ emblemas (en 100 × 100)
T, P = F.TINTA, F.PAPEL
ORO, ROJO, MADERA, CIELO, VERDE, GRIS, PIEL = (246, 190, 40), (214, 40, 60), (150, 92, 52), (120, 190, 236), (70, 168, 96), (176, 184, 196), (232, 178, 138)


def _balon(c, x, y, r):
    F.balon(c, x, y, r, 14)


def _corona(c, x, y, k, tono=ORO):
    c.mancha([(x - 26 * k, y + 14 * k), (x - 30 * k, y - 14 * k), (x - 13 * k, y), (x, y - 22 * k), (x + 13 * k, y),
              (x + 30 * k, y - 14 * k), (x + 26 * k, y + 14 * k)], tono, 4)
    for dx, dy in ((-30, -16), (0, -24), (30, -16)):
        c.elipse(x + dx * k, y + dy * k, 4 * k, 4 * k, ROJO, 3)


def _burbuja(c, x, y, w, h, tono, cola):
    c.elipse(x, y, w, h, tono, 4)
    c.mancha([(x + cola * w * .2, y + h * .8), (x + cola * w * .95, y + h * 1.45), (x + cola * w * .62, y + h * .62)], tono, 4)
    c.elipse(x, y, w - 3, h - 3, tono, 0)


def _e_tierra(c):
    c.mancha([(4, 92), (10, 76), (34, 70), (62, 74), (90, 72), (97, 92)], MADERA, 4)
    for x, y, r in ((16, 66, 8), (27, 72, 6), (84, 66, 7)):
        c.elipse(x, y, r, r * .8, (222, 190, 150), 3)
    for x, k in ((16, 1), (88, -1)):
        c.linea((x, 74), (x, 26), 5, T)
    c.linea((14, 28), (90, 24), 5, T)
    _balon(c, 54, 56, 21)
    for y, a in ((44, 16), (56, 8), (67, 14)):
        c.linea((a, y), (28, y), 4, T)


def _e_botines(c):
    c.elipse(50, 14, 6, 6, GRIS, 4)
    for x, g in ((33, 8), (67, -8)):
        c.linea((50, 14), (x, 46), 4, T)
        with c.en(x, 60, g, espejo=x < 50):
            c.mancha([(-14, -18), (6, -18), (8, -2), (24, 10), (26, 22), (-14, 22)], ORO if x < 50 else (250, 206, 84), 4)
            c.linea((-14, 14), (26, 16), 4, T)
            for i in range(4):
                c.caja(-11 + i * 10, 22, 5, 7, T)
            for i in range(3):
                c.linea((-2 + i * 5, -10 + i * 5), (8 + i * 5, -14 + i * 6), 3, P)


def _e_labia(c):
    _burbuja(c, 46, 42, 38, 30, P, -1)
    c.texto("$", 46, 41, 50, VERDE)
    _burbuja(c, 78, 70, 19, 14, ORO, 1)
    for i in (-8, 0, 8):
        c.elipse(78 + i, 70, 2.6, 2.6, T)


def _e_topo(c):
    c.mancha([(4, 94), (14, 74), (32, 66), (70, 66), (88, 76), (96, 94)], MADERA, 4)
    c.mancha([(24, 78), (24, 46), (34, 26), (50, 18), (66, 26), (76, 46), (76, 78)], (112, 92, 92), 4)
    for x in (30, 70):
        c.elipse(x, 26, 8, 8, (232, 160, 160), 4)
        c.elipse(x + (-8 if x < 50 else 8), 76, 11, 8, (232, 178, 170), 4)
    for x in (37, 63):
        c.caja(x - 12, 36, 24, 15, T)
        c.linea((x - 7, 46), (x - 1, 39), 3, P)
    c.linea((40, 40), (60, 40), 4, T)
    c.elipse(50, 58, 10, 7, (240, 130, 140), 4)
    c.caja(44, 66, 6, 9, P, 2)
    c.caja(50, 66, 6, 9, P, 2)


def _e_banderin(c):
    c.mancha([(6, 94), (24, 82), (62, 80), (94, 92), (94, 96), (6, 96)], VERDE, 4)
    c.tubo([(42, 88), (28, 12)], [3.4, 3], P, 3)
    c.mancha([(28, 13), (56, 6), (92, 20), (72, 30), (88, 50), (56, 44), (38, 54)], ROJO, 4)
    c.elipse(60, 27, 9, 9, P, 3)
    c.linea((55, 22), (65, 32), 4, T)
    c.linea((65, 22), (55, 32), 4, T)
    for x, y in ((12, 26), (80, 66), (14, 54)):
        F.estrella(c, x, y, 7, ORO, 3, x)


def _e_heredero(c):
    _balon(c, 50, 64, 30)
    _corona(c, 50, 24, 1.05)
    for x, g in ((14, -20), (86, 20)):
        with c.en(x, 74, g):
            c.caja(-9, -14, 18, 28, (150, 214, 160), 3)
            c.texto("$", 0, 0, 20, T)


def _e_amigos(c):
    for x, g, lado in ((32, 12, -1), (68, -12, 1)):
        with c.en(x, 58, g):
            c.tubo([(lado * 16, -14), (lado * 27, -8), (lado * 27, 10), (lado * 16, 16)], [3, 3, 3, 3], GRIS, 3)
            c.mancha([(-16, -22), (16, -22), (14, 28), (-14, 28)], ORO, 4)
            for i in (-8, 0, 8):
                c.linea((i, -10), (i * .9, 22), 3, (206, 140, 24))
            for i in (-13, -4, 6, 14):
                c.elipse(i, -24, 8, 7, P, 3)
            c.caja(-14, -22, 28, 6, P)
    for a in (-40, -90, -140):
        u = math.radians(a)
        c.linea((50 + math.cos(u) * 14, 26 + math.sin(u) * 10), (50 + math.cos(u) * 26, 26 + math.sin(u) * 22), 5, ROJO)


def _e_periodico(c):
    c.mancha([(8, 22), (74, 16), (80, 84), (14, 90)], P, 4)
    c.mancha([(15, 28), (68, 23), (69, 36), (16, 41)], T, 0)
    c.mancha([(17, 48), (42, 46), (44, 70), (19, 72)], (150, 176, 206), 3)
    for i in range(4):
        c.linea((49, 47 + i * 8), (72, 45 + i * 8), 3, GRIS)
    c.linea((21, 80), (74, 76), 3, GRIS)
    with c.en(76, 50, 34):
        c.mancha([(-7, -42), (7, -42), (7, 18), (-7, 18)], ROJO, 4)
        c.mancha([(-7, 18), (7, 18), (0, 38)], ORO, 4)
        c.linea((0, 24), (0, 37), 3, T)


def _e_guante(c):
    with c.en(50, 52, -8):
        for x, y, a in ((-20, -26, -8), (-6, -34, -2), (8, -33, 4), (21, -24, 12)):
            u = math.radians(a)
            c.tubo([(x * .8, 4), (x + math.sin(u) * 6, y)], [7.5, 6.6], (176, 220, 70), 4)
        c.tubo([(18, 16), (36, 2)], [8, 6.6], (176, 220, 70), 4)
        c.mancha([(-26, -4), (24, -4), (27, 16), (19, 32), (-20, 32), (-28, 14)], P, 4)
        c.mancha([(-18, 4), (14, 4), (16, 16), (10, 24), (-14, 24), (-20, 14)], (126, 158, 30), 3)
        c.mancha([(-20, 31), (19, 31), (18, 45), (-19, 45)], T, 3)
        c.linea((-14, 38), (13, 38), 4, ORO)


def _e_maletin(c):
    for a in range(-160, -10, 25):
        u = math.radians(a)
        c.mancha([(50, 42), (50 + math.cos(u - .09) * 52, 44 + math.sin(u - .09) * 46), (50 + math.cos(u + .09) * 52, 44 + math.sin(u + .09) * 46)], ORO, 0)
    c.mancha([(14, 42), (86, 42), (78, 20), (22, 20)], (92, 40, 80), 4)
    c.mancha([(10, 44), (90, 44), (88, 90), (12, 90)], (150, 62, 128), 4)
    c.caja(18, 41, 64, 8, (255, 236, 150), 3)
    c.elipse(50, 68, 15, 15, P, 4)
    c.texto("?", 50, 68, 28, T)
    for x in (22, 78):
        c.caja(x - 5, 52, 10, 8, ORO, 3)


def _e_sobre(c):
    c.mancha([(20, 48), (22, 10), (78, 8), (80, 48)], (255, 246, 214), 4)
    for i in range(3):
        c.linea((30, 20 + i * 8), (68 - i * 8, 19 + i * 8), 3, GRIS)
    c.mancha([(8, 38), (92, 38), (92, 90), (8, 90)], CIELO, 4)
    c.linea((8, 90), (42, 60), 4, T)
    c.linea((92, 90), (58, 60), 4, T)
    c.mancha([(8, 38), (92, 38), (50, 70)], (160, 212, 244), 4)
    c.mancha([(50, 80), (36, 64), (38, 55), (45, 54), (50, 60), (55, 54), (62, 55), (64, 64)], ROJO, 4)


def _e_silencio(c):
    _burbuja(c, 29, 36, 24, 20, (250, 196, 176), -1)
    _burbuja(c, 71, 36, 24, 20, (150, 206, 226), 1)
    for x in (29, 71):
        for i in (-9, 0, 9):
            c.elipse(x + i, 36, 3, 3, T)
    c.mancha([(54, 2), (42, 40), (52, 42), (44, 84), (66, 34), (55, 32), (64, 4)], ORO, 4)
    c.linea((14, 92), (86, 92), 5, T)


DIBUJOS = {
    'cancha_de_tierra': _e_tierra, 'ultimo_baile': _e_botines, 'representante': _e_labia, 'topo': _e_topo, 'banderin': _e_banderin,
    'hijo_del_presidente': _e_heredero, 'viejos_amigos': _e_amigos, 'periodista': _e_periodico, 'portero_suplente': _e_guante,
    'patrocinador': _e_maletin, 'carta_del_hincha': _e_sobre, 'dos_que_no_se_hablan': _e_silencio,
}


def emblema(hid: str, alto: int, sombra: bool = False) -> pygame.Surface:
    """El dibujo de la historia, con filo de papel. `sombra`: solo la silueta (todavía no la has vivido)."""
    def crear():
        z, m = 3, 7
        q = alto * z / (100 + m * 2)
        c = F.Lienzo((alto * z, alto * z), (q, 0, 0, q, m * q, m * q))
        DIBUJOS.get(hid, _e_silencio)(c)
        silueta = pygame.mask.from_surface(c.s, 90)
        if sombra:
            s = silueta.to_surface(setcolor=M.TINTA, unsetcolor=(0, 0, 0, 0))
        else:
            s = pygame.Surface(c.s.get_size(), pygame.SRCALPHA)
            filo, r = silueta.to_surface(setcolor=M.PAPEL, unsetcolor=(0, 0, 0, 0)), 4 * q
            for i in range(20):
                s.blit(filo, (round(math.cos(i * math.pi / 10) * r), round(math.sin(i * math.pi / 10) * r)))
            s.blit(c.s, (0, 0))
        return pygame.transform.smoothscale(s, (alto, alto))
    return M.capa(('emblema', hid, alto, sombra), crear)


def poner_emblema(screen, hid: str, centro: tuple, alto: int, sombra: bool = False) -> None:
    s = emblema(hid, alto, sombra)
    screen.blit(s, s.get_rect(center=centro))


# ════════════════════════════════════════════════════════════ la mesa y la barra
def mesa(screen, hid: str, tono=None) -> None:
    """El fondo: el color de la historia con su trama y dos franjas de velocidad."""
    base = tono or color(hid)

    def crear():
        s = pygame.Surface((M.ANCHO, M.ALTO))
        s.fill(D.oscuro(base, .16))
        otro = D.oscuro(base, .32)
        for x, w in ((-120, 190), (250, 60), (760, 300), (1130, 50)):
            pygame.draw.polygon(s, otro, [(x + 260, 0), (x + 260 + w, 0), (x + w, M.ALTO), (x, M.ALTO)])
        M.trama(s, (0, 440, M.ANCHO, 280), paso=11, radio=2.2, color=(*D.oscuro(base, .5), 150))
        return s
    screen.blit(M.capa(('mesa', base), crear), (0, 0))


def cabecera(screen, hid: str, titulo: str, detalle: str, mouse, hechos: int = 0, total: int = 0, volver: bool = True) -> None:
    pygame.draw.rect(screen, M.TINTA, R_BARRA)
    pygame.draw.rect(screen, color(hid), (0, R_BARRA.bottom - 5, M.ANCHO, 5))
    if hid:
        poner_emblema(screen, hid, (48, 32), 62)
    tinte = D.claro(color(hid), .25) if hid else M.GRIS_CLARO
    fin = (M.R_VOLVER.x if volver else 1260) - 14
    if total:
        for k in reversed(range(total)):
            fin -= 26
            r = pygame.Rect(fin, 16, 28, 18)
            M.tira(screen, r, tinte if k < hechos else M.TINTA, 8, tinte)
        fin -= 14
    t, px = M.caber(titulo, 520, 36, 'titulo', 24)
    d = M.texto(screen, t, (90 if hid else 24, 28), px, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, detalle, (d.right + 22, 29), 20, 'negrita', D.claro(tinte, .5), 'midleft', fin - d.right - 22, 14)
    if volver:
        M.boton(screen, M.R_VOLVER, "VOLVER", M.R_VOLVER.collidepoint(mouse))


# ════════════════════════════════════════════════════════════ fichas de lo que cambia
def flecha(screen, x: int, y: int, lado: int, sube: bool, tono) -> None:
    pts = [(x, y + lado), (x + lado, y + lado), (x + lado / 2, y + 1)] if sube else [(x, y + 1), (x + lado, y + 1), (x + lado / 2, y + lado)]
    pygame.draw.polygon(screen, tono, pts)


def ancho_ficha(nombre: str, signo: str, px: int) -> int:
    return M.fuente(px, 'negrita').size(nombre)[0] + 18 + (px if signo else 0)


def fichas(screen, lista: list, x: int, abajo: int, ancho: int, px: int = 16) -> int:
    """[(nombre, '▲' | '▼' | '')] en fichas de color, en una o dos filas que terminan en `abajo`. Devuelve la y de arriba."""
    filas, usado = [[]], 0
    for nombre, signo in lista:
        w = min(ancho, ancho_ficha(nombre, signo, px))
        if filas[-1] and usado + w > ancho:
            filas.append([])
            usado = 0
        filas[-1].append((nombre, signo, w))
        usado += w + 6
    alto = px + 10
    y = abajo - len(filas) * (alto + 5) + 5
    arriba = y
    for fila in filas:
        xx = x
        for nombre, signo, w in fila:
            r = pygame.Rect(xx, y, w, alto)
            pygame.draw.rect(screen, SUBE if signo == '▲' else BAJA if signo == '▼' else NEUTRO, r)
            pygame.draw.rect(screen, M.TINTA, r, 2)
            M.texto(screen, nombre, (r.x + 8, r.centery + 1), px, 'negrita', M.PAPEL, 'midleft', w - 14 - (px if signo else 0))
            if signo:
                flecha(screen, r.right - px - 3, r.centery - 5, 10, signo == '▲', M.PAPEL)
            xx += w + 6
        y += alto + 5
    return arriba


def signo_de(linea: str) -> str:
    """Si lo que pasó suma o resta: «moral +9» ▲, «-$2.0M» ▼."""
    m = re.search(r'([+\-−])\s*\$?\d', linea)
    return '' if m is None else '▲' if m.group(1) == '+' else '▼'
