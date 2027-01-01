# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL DIARIO DE CADA NOTICIA
Cada noticia la da un medio (`noticias.medio_de`) y se ve como ese medio: su cabezal, su papel y la letra de sus titulares.
Los nueve de la rueda de prensa salen de prensa_medios.MEDIOS y prensa_gente.DIARIOS; «El Balonazo» es el generalista.
- cabezal(...): el nombre del diario y la fecha en la franja alta de la página.
- chapa(...): el nombre en pequeño, con sus colores, para las listas.
"""
from __future__ import annotations

import math

import pygame

from alpha_football.prensa_medios import MEDIOS
from alpha_football.ui import manga as M, oficina_comun as O
from alpha_football.ui.prensa_gente import DIARIOS

ALTO = 66                                              # el cabezal, con su raya de abajo
BALONAZO = {'nombre': "El Balonazo", 'lema': "Se lee en el baño y se comenta en la tribuna", 'color': M.TINTA, 'tinta': M.PAPEL, 'papel': O.CREMA}
#            letra del titular, en mayúsculas, color
TITULARES = {
    'serio': ('negrita', False, M.TINTA), 'economia': ('negrita', False, M.TINTA), 'datos': ('negrita', False, M.TINTA),
    'historia': ('negrita', False, (74, 44, 20)), 'sensacionalista': ('titulo', True, M.ROJO), 'humor': ('titulo', True, M.TINTA),
}


def de(medio: str) -> dict:
    """{'nombre', 'lema', 'color', 'tinta', 'papel'} del medio."""
    if medio not in DIARIOS:
        return BALONAZO
    return {**DIARIOS[medio], 'nombre': MEDIOS[medio]['nombre'], 'lema': MEDIOS[medio]['lema']}


def relleno(medio: str) -> tuple:
    """El gris de los renglones sin letra, sacado de su papel."""
    return tuple(round(v * .9) for v in de(medio)['papel'])


def titular(screen, medio: str, t: str, rect, px: int, maximo: int) -> int:
    letra, mayusculas, color = TITULARES.get(medio, ('titulo', False, M.TINTA))
    return O.titular(screen, str(t).upper() if mayusculas else t, rect, px, maximo, color, letra=letra)


def chapa(screen, medio: str, pos: tuple, px: int = 15, ancho: int = 150, ancla: str = 'midleft') -> pygame.Rect:
    d = de(medio)
    t, px = M.caber(d['nombre'], ancho - 14, px, 'negrita', 13)
    r = pygame.Rect(0, 0, M.fuente(px, 'negrita').size(t)[0] + 14, px + 7)
    setattr(r, ancla, pos)
    pygame.draw.rect(screen, d['color'], r)
    M.texto(screen, t, r.center, px, 'negrita', d['tinta'], 'center')
    return r


def cabezal(screen, medio: str, rect, fecha: str) -> None:
    """El cabezal del diario en lo alto de `rect` y la fecha de la noticia en su sitio."""
    r = pygame.Rect(rect)
    medio = medio if medio in _DIBUJOS else ''

    def crear():
        s = pygame.Surface((r.width, ALTO), pygame.SRCALPHA)
        _DIBUJOS[medio](s, r.width, de(medio))
        return s
    screen.blit(M.capa(('cabezal', medio, r.width, M.LECTURA['texto_grande']), crear), r)
    (x, y), ancla, color, ancho = _FECHAS[medio]
    M.texto(screen, fecha, (r.x + x if x >= 0 else r.right + x, r.y + y), 18, 'negrita', color, ancla, ancho, 14)


# ════════════════════════════════════════════════════════════ un cabezal por medio
def _balonazo(s, w, d):
    M.texto(s, d['nombre'], (24, 35), 54, 'titulo', M.TINTA, 'midleft')
    M.texto(s, d['lema'], (w - 24, 48), 16, 'texto', O.CAFE, 'midright', 400)
    pygame.draw.rect(s, M.TINTA, (24, 62, w - 48, 4))


def _serio(s, w, d):
    pygame.draw.line(s, M.TINTA, (24, 8), (w - 24, 8), 1)
    M.texto(s, d['nombre'], (w // 2, 33), 42, 'negrita', d['color'], 'center', 400)
    M.texto(s, d['lema'], (w - 24, 34), 15, 'texto', M.GRIS, 'midright', 180, 13)
    pygame.draw.rect(s, M.TINTA, (24, 57, w - 48, 4))
    pygame.draw.line(s, M.TINTA, (24, 64), (w - 24, 64), 1)


def _sensacionalista(s, w, d):
    pygame.draw.rect(s, M.ROJO, (0, 0, w, ALTO))
    puntas = []
    for i in range(24):
        a, largo = i * math.pi / 12, 58 if i % 2 else 40
        puntas.append((w - 62 + math.cos(a) * largo, 33 + math.sin(a) * largo * .62))
    M.poligono(s, puntas, d['color'])
    pygame.draw.polygon(s, M.TINTA, puntas, 3)
    M.texto(s, "¡YA!", (w - 62, 35), 32, 'titulo', M.TINTA, 'center')
    M.texto(s, d['nombre'].upper(), (27, 37), 54, 'titulo', M.TINTA, 'midleft', 440)
    M.texto(s, d['nombre'].upper(), (24, 34), 54, 'titulo', d['color'], 'midleft', 440)
    M.texto(s, d['lema'], (w - 132, 46), 16, 'texto', M.PAPEL, 'midright', 190, 14)


def _aficion(s, w, d):
    for i in range(28):                                    # la bufanda, de lado a lado
        pygame.draw.rect(s, M.PAPEL if i % 2 else d['color'], (i * w // 28, 0, w // 28 + 1, 10))
    pygame.draw.rect(s, d['color'], (0, 10, w, ALTO - 10))
    M.texto(s, d['nombre'], (24, 39), 48, 'titulo', M.PAPEL, 'midleft', 420)
    M.texto(s, d['lema'], (w - 24, 51), 16, 'texto', M.PAPEL, 'midright', 340, 14)


def _economia(s, w, d):
    color = d['color']
    pygame.draw.rect(s, color, (24, 6, w - 48, 3))
    rombo = [(50, 15), (71, 35), (50, 55), (29, 35)]
    M.poligono(s, rombo, color)
    M.texto(s, "$", (50, 36), 26, 'negrita', d['tinta'], 'center')
    M.texto(s, d['nombre'].upper(), (88, 35), 38, 'negrita', color, 'midleft', 400)
    M.texto(s, d['lema'], (w - 24, 47), 16, 'texto', M.GRIS, 'midright', 260, 14)
    pygame.draw.rect(s, color, (24, 60, w - 48, 1))
    pygame.draw.rect(s, color, (24, 63, w - 48, 3))


def _cantera(s, w, d):
    pygame.draw.rect(s, d['color'], (0, 0, w, 56))
    pygame.draw.rect(s, (96, 62, 34), (0, 56, w, 10))      # la tierra
    for i in range(36):
        x = 12 + i * (w - 24) // 35
        pygame.draw.line(s, (52, 120, 40), (x, 57), (x + (-3 if i % 2 else 3), 49), 2)
    pygame.draw.line(s, (40, 96, 32), (52, 57), (52, 24), 4)
    for hoja in (((52, 36), (30, 30), (26, 14), (46, 18)), ((52, 30), (74, 24), (80, 8), (58, 12))):
        M.poligono(s, hoja, (40, 96, 32))
    M.texto(s, d['nombre'], (96, 31), 48, 'titulo', M.TINTA, 'midleft', 380)
    M.texto(s, d['lema'], (w - 24, 40), 16, 'negrita', M.TINTA, 'midright', 300, 14)


def _datos(s, w, d):
    for x in range(0, w, 22):
        pygame.draw.line(s, (206, 228, 240), (x, 0), (x, 60), 1)
    for y in range(0, 60, 15):
        pygame.draw.line(s, (206, 228, 240), (0, y), (w, y), 1)
    caja = pygame.Rect(24, 9, 46, 44)
    pygame.draw.rect(s, M.PAPEL, caja)
    for i, alto in enumerate((12, 24, 17, 32)):
        pygame.draw.rect(s, M.TINTA if i % 2 else d['color'], (caja.x + 5 + i * 9, caja.bottom - 5 - alto, 7, alto))
    pygame.draw.rect(s, M.TINTA, caja, 3)
    M.texto(s, d['nombre'].upper(), (86, 33), 42, 'negrita', M.TINTA, 'midleft', 360)
    M.texto(s, d['lema'], (w - 24, 44), 16, 'texto', M.TINTA, 'midright', 300, 14)
    pygame.draw.rect(s, M.TINTA, (0, 60, w, 6))
    pygame.draw.rect(s, d['color'], (0, 60, w // 3, 6))


def _historia(s, w, d):
    color = d['color']
    marco = pygame.Rect(16, 6, w - 32, 56)
    pygame.draw.rect(s, color, marco, 3)
    pygame.draw.rect(s, color, marco.inflate(-10, -10), 1)
    for p in (marco.topleft, marco.topright, marco.bottomleft, marco.bottomright):
        pygame.draw.rect(s, color, (p[0] - 5, p[1] - 5, 10, 10))
    M.texto(s, d['nombre'], (w // 2, 34), 38, 'negrita', color, 'center', 380)
    M.texto(s, d['lema'], (w - 34, 35), 15, 'texto', color, 'midright', 170, 13)


def _humor(s, w, d):
    dientes = [(0, 54)]
    for i in range(28):
        dientes += [((2 * i + 1) * w // 56, 64), ((i + 1) * w // 28, 54)]
    M.poligono(s, [(0, 0), *dientes, (w, 0)], d['color'])
    pygame.draw.lines(s, M.TINTA, False, dientes, 3)
    pygame.draw.circle(s, M.PAPEL, (48, 28), 23)           # el caño: dos piernas y la pelota que pasa
    pygame.draw.circle(s, M.TINTA, (48, 28), 23, 3)
    pygame.draw.line(s, M.TINTA, (38, 11), (33, 43), 4)
    pygame.draw.line(s, M.TINTA, (58, 11), (63, 43), 4)
    pygame.draw.circle(s, M.TINTA, (48, 35), 7)
    M.texto(s, d['nombre'].upper(), (89, 33), 54, 'titulo', M.TINTA, 'midleft', 260)
    M.texto(s, d['nombre'].upper(), (85, 29), 54, 'titulo', M.PAPEL, 'midleft', 260)
    globo = pygame.Rect(300, 9, 262, 36)
    M.poligono(s, [(302, 20), (284, 33), (304, 33)], M.TINTA)
    pygame.draw.rect(s, M.TINTA, globo.inflate(6, 6), border_radius=12)
    pygame.draw.rect(s, M.PAPEL, globo, border_radius=10)
    M.texto(s, d['lema'], globo.center, 17, 'negrita', M.TINTA, 'center', globo.w - 16, 13)


def _mundo(s, w, d):
    pygame.draw.rect(s, d['color'], (0, 0, w, ALTO))
    pygame.draw.circle(s, M.PAPEL, (50, 33), 22, 2)
    pygame.draw.ellipse(s, M.PAPEL, (39, 11, 22, 44), 2)
    for y, medio in ((33, 22), (22, 19), (44, 19)):
        pygame.draw.line(s, M.PAPEL, (50 - medio, y), (50 + medio, y), 2)
    M.texto(s, "CORRESPONSAL", (88, 35), 50, 'titulo', d['tinta'], 'midleft', 330)
    x = 88 + M.fuente(50, 'titulo').size("CORRESPONSAL")[0] + 12
    pygame.draw.rect(s, M.TINTA, (x, 9, 62, 48))
    M.texto(s, "90", (x + 31, 35), 44, 'titulo', M.PAPEL, 'center')
    M.texto(s, d['lema'], (w - 24, 47), 16, 'texto', M.PAPEL, 'midright', 260, 14)


_DIBUJOS = {'': _balonazo, 'serio': _serio, 'sensacionalista': _sensacionalista, 'aficion': _aficion, 'economia': _economia,
            'cantera': _cantera, 'datos': _datos, 'historia': _historia, 'humor': _humor, 'mundo': _mundo}
#          dónde va la fecha (x negativa: desde la derecha), ancla, color y ancho
_FECHAS = {'': ((-24, 27), 'midright', M.TINTA, 300), 'serio': ((24, 34), 'midleft', M.TINTA, 180),
           'sensacionalista': ((-132, 24), 'midright', M.PAPEL, 190), 'aficion': ((-24, 29), 'midright', M.PAPEL, 300),
           'economia': ((-24, 26), 'midright', M.TINTA, 260), 'cantera': ((-24, 18), 'midright', M.TINTA, 300),
           'datos': ((-24, 21), 'midright', M.TINTA, 300), 'historia': ((34, 35), 'midleft', DIARIOS['historia']['color'], 170),
           'humor': ((-24, 28), 'midright', M.TINTA, 220), 'mundo': ((-24, 24), 'midright', M.PAPEL, 260)}
