# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL MUNDO DE CADA SECCIÓN
Las pantallas de adentro llevan el color y las hojas de la sección desde la que se abren (hub_secciones.py): la cancha
de Dirección, el corcho de Oficina, el escritorio azul de Negociaciones y la prensa salmón de Finanzas. Una pantalla
llama a `fondo` y `cabecera` en vez de las de manga.py, y pone lo suyo en `hoja` o `carpeta`.
Lo que se escribe directo sobre el fondo va con `letra(seccion)`; sobre una hoja, en tinta.
"""
from __future__ import annotations

from typing import Optional

import pygame

from alpha_football.ui import manga as M

SOMBRAS = {'inicio': (52, 52, 52), 'direccion': (10, 38, 26), 'oficina': (140, 98, 58), 'negociaciones': (12, 28, 54),
           'finanzas': (214, 168, 142)}
MANILA, NOTA = (240, 214, 154), (250, 224, 122)


def _colores(seccion: str) -> tuple:
    from alpha_football.ui import hub_secciones
    return hub_secciones.COLORES[seccion]


def color(seccion: str) -> tuple:
    return _colores(seccion)[0]


def letra(seccion: str) -> tuple:
    """El color de lo que se escribe directo sobre el fondo."""
    return _colores(seccion)[1]


def acento(seccion: str) -> tuple:
    return _colores(seccion)[2]


def fondo(screen, seccion: str) -> None:
    from alpha_football.ui import hub_secciones
    hub_secciones.fondo(screen, seccion)


def cabecera(screen, seccion: str, titulo: str, mouse_pos, detalle: str = '', equipo=None, **resto) -> None:
    """La de manga.py con la pestaña del color de la sección."""
    M.cabecera(screen, titulo, mouse_pos, detalle, equipo, acento=acento(seccion), **resto)


def hoja(screen, seccion: str, rect, color_hoja: tuple = M.PAPEL, elegida: bool = False) -> pygame.Rect:
    """Una hoja puesta sobre el fondo, sin borde y con su sombra dura. Elegida, con marco rojo."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, SOMBRAS[seccion], r.move(5, 6))
    pygame.draw.rect(screen, color_hoja, r)
    if elegida:
        pygame.draw.rect(screen, M.ROJO, r, 4)
    return r


def carpeta(screen, seccion: str, rect, titulo: str, color_hoja: tuple = MANILA, elegida: bool = False) -> pygame.Rect:
    """Una carpeta con su pestaña escrita, que sale 34 px por encima de `rect`. Devuelve `rect`."""
    r = pygame.Rect(rect)
    ancho = min(r.width - 20, M.fuente(26, 'titulo').size(titulo)[0] + 44)
    pestana = [(r.x, r.y + 1), (r.x + 10, r.y - 34), (r.x + ancho - 12, r.y - 34), (r.x + ancho, r.y + 1)]
    pygame.draw.rect(screen, SOMBRAS[seccion], r.move(5, 6))
    M.poligono(screen, pestana, color_hoja)
    pygame.draw.rect(screen, color_hoja, r)
    if elegida:
        pygame.draw.lines(screen, M.ROJO, True, [pestana[1], pestana[2], pestana[3], (r.right - 2, r.y), (r.right - 2, r.bottom - 2),
                                                 (r.x, r.bottom - 2)], 4)
    M.texto(screen, titulo, (r.x + 20, r.y - 14), 26, 'titulo', M.TINTA if sum(color_hoja) > 330 else M.PAPEL, 'midleft', ancho - 26)
    return r


def cinta(screen, t: str, x: int, y: int, color_cinta: tuple = M.TINTA, px: int = 26, ancho: Optional[int] = None) -> pygame.Rect:
    """El rótulo inclinado de un grupo («Tu carrera»), con la esquina de arriba en (x, y)."""
    w = min(ancho or 9999, M.fuente(px, 'titulo').size(t)[0] + 44)
    r = pygame.Rect(x, y, w, px + 8)
    M.tira(screen, r, color_cinta, 10)
    M.texto(screen, t, r.center, px, 'titulo', M.PAPEL if sum(color_cinta) < 380 else M.TINTA, 'center', w - 28)
    return r
