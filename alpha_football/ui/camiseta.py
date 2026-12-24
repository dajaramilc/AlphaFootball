# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — CAMISETA E INSIGNIA DE UN CLUB
El dibujo de tinta de la camiseta real de cada club (colores y diseño de identidad.de) y una insignia pequeña con
los mismos colores. Sirve con un Equipo, el dict de un club de la base editada o su nombre.

- camiseta(equipo, tamano, dorsal): la imagen, ya guardada. `tamano`: 'chica', 'media', 'grande' o un ancho en px.
- dibujar(screen, equipo, centro, tamano, dorsal): la pone centrada y devuelve su rect.
- insignia(equipo, alto): el escudo pequeño.

Diseños: liso, rayas, franjas, franja, banda, mitades, ajedrez y mangas.
"""
from __future__ import annotations

from typing import Any, Optional

import pygame

from alpha_football import identidad
from alpha_football.ui import manga as M

TAMANOS = {'chica': 44, 'media': 96, 'grande': 220}
TRIPLE = 3                        # se dibuja al triple y se reduce: bordes suaves
LADO = 200                        # las coordenadas de abajo van en un cuadro de 200 × 200

CUERPO = [(76, 14), (48, 22), (6, 58), (27, 95), (52, 80), (52, 188), (148, 188), (148, 80), (173, 95), (194, 58),
          (152, 22), (124, 14), (113, 27), (100, 31), (87, 27)]
MANGAS = ([(48, 22), (6, 58), (27, 95), (52, 80), (60, 42), (66, 17)],
          [(152, 22), (194, 58), (173, 95), (148, 80), (140, 42), (134, 17)])
CUELLO = [(76, 14), (87, 27), (100, 31), (113, 27), (124, 14)]
ESCUDO = [(20, 12), (180, 12), (180, 98), (162, 145), (100, 192), (38, 145), (20, 98)]


def _patron(s: pygame.Surface, diseno: str, dos: tuple, k: float, mangas: bool) -> None:
    """El dibujo de la tela (lo que sobra se recorta después con la silueta)."""
    def poli(pts):
        pygame.draw.polygon(s, dos, [(x * k, y * k) for x, y in pts])

    def caja(x, y, w, h):
        pygame.draw.rect(s, dos, pygame.Rect(round(x * k), round(y * k), round(w * k), round(h * k)))

    if diseno == 'rayas':
        for x in (26, 62, 90, 118, 154):
            caja(x, 0, 20 if x in (90,) else 18, 200)
    elif diseno == 'franjas':
        for y in (42, 86, 130, 174):
            caja(0, y, 200, 22)
    elif diseno == 'franja':
        caja(0, 66, 200, 40)
    elif diseno == 'banda':
        poli([(46, 10), (92, 10), (178, 190), (132, 190)])
    elif diseno == 'mitades':
        caja(100, 0, 100, 200)
    elif diseno == 'ajedrez':
        for fila in range(8):
            for col in range(8):
                if (fila + col) % 2:
                    caja(4 + col * 24, 8 + fila * 24, 24, 24)
    elif diseno == 'mangas':
        if mangas:
            for manga_ in MANGAS:
                poli(manga_)
        else:                         # el escudo no tiene mangas: la cabecera
            caja(0, 0, 200, 56)


def _recortada(forma: list, ficha: dict, lado: int, mangas: bool) -> pygame.Surface:
    """La silueta rellena con los colores y el diseño del club, con una trama de sombra a la derecha."""
    k = lado / LADO
    s = pygame.Surface((lado, lado), pygame.SRCALPHA)
    s.fill(ficha['principal'])
    _patron(s, ficha['diseno'], ficha['secundario'], k, mangas)
    sombra = M._puntos(lado, lado, max(4, round(7 * k)), max(1.0, 1.5 * k), (0, 0, 0, 90))
    m = pygame.Surface((lado, lado), pygame.SRCALPHA)
    pygame.draw.polygon(m, (255, 255, 255, 255), [(x * k, y * k) for x, y in ((150, 0), (200, 0), (200, 200), (96, 200))])
    sombra.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    s.blit(sombra, (0, 0))
    mascara = pygame.Surface((lado, lado), pygame.SRCALPHA)
    pygame.draw.polygon(mascara, (255, 255, 255, 255), [(x * k, y * k) for x, y in forma])
    s.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return s


def _trazo(s: pygame.Surface, pts: list, k: float, grosor: int, color=M.TINTA, cerrado: bool = True) -> None:
    q = [(round(x * k), round(y * k)) for x, y in pts]
    pygame.draw.lines(s, color, cerrado, q, grosor)
    for p in q:
        pygame.draw.circle(s, color, p, grosor / 2)


def _dorsal(s: pygame.Surface, numero: int, ficha: dict, lado: int) -> None:
    """El número con filo del color contrario: se lee sobre rayas, mitades o ajedrez."""
    claro = max((identidad.BLANCO, identidad.NEGRO), key=lambda c: identidad.contraste(c, ficha['principal']))
    filo = identidad.NEGRO if claro == identidad.BLANCO else identidad.BLANCO
    f = M.fuente(max(10, round(lado * .46)), 'titulo')
    t = str(numero)
    cara, borde = f.render(t, True, claro), f.render(t, True, filo)
    centro = (lado // 2, round(lado * .58))
    g = max(2, round(lado * .016))
    for dx, dy in ((-g, 0), (g, 0), (0, -g), (0, g), (-g, -g), (g, g), (-g, g), (g, -g)):
        s.blit(borde, borde.get_rect(center=(centro[0] + dx, centro[1] + dy)))
    s.blit(cara, cara.get_rect(center=centro))


def _clave(ficha: dict) -> tuple:
    return tuple(ficha['principal']), tuple(ficha['secundario']), ficha['diseno']


def camiseta(equipo: Any, tamano: Any = 'media', dorsal: Optional[int] = None) -> pygame.Surface:
    """La camiseta del club, con fondo transparente. Se dibuja una vez."""
    ancho = TAMANOS.get(tamano, tamano)
    ficha = identidad.de(equipo)

    def crear():
        lado = int(ancho) * TRIPLE
        k = lado / LADO
        s = _recortada(CUERPO, ficha, lado, True)
        fino = max(2, round(lado * .008))
        grueso = max(TRIPLE * 2, round(lado * .016))
        cuello = ficha['secundario'] if ficha['secundario'] != ficha['principal'] else M.TINTA
        _trazo(s, CUELLO, k, grueso * 2, cuello, False)
        for manga_ in MANGAS:                       # costura de la manga y puño
            _trazo(s, manga_[3:], k, fino, M.TINTA, False)
        _trazo(s, [(12, 68), (32, 62)], k, fino, M.TINTA, False)
        _trazo(s, [(188, 68), (168, 62)], k, fino, M.TINTA, False)
        _trazo(s, CUERPO, k, grueso)
        if dorsal is not None:
            _dorsal(s, int(dorsal), ficha, lado)
        return pygame.transform.smoothscale(s, (int(ancho), int(ancho)))
    return M.capa(('camiseta', _clave(ficha), int(ancho), dorsal), crear)


def dibujar(screen: pygame.Surface, equipo: Any, centro: tuple, tamano: Any = 'media',
            dorsal: Optional[int] = None) -> pygame.Rect:
    img = camiseta(equipo, tamano, dorsal)
    r = img.get_rect(center=(int(centro[0]), int(centro[1])))
    screen.blit(img, r)
    return r


def insignia(equipo: Any, alto: int = 30) -> pygame.Surface:
    """Escudo pequeño con los colores y el diseño del club."""
    ficha = identidad.de(equipo)

    def crear():
        lado = int(alto) * TRIPLE
        k = lado / LADO
        s = _recortada(ESCUDO, ficha, lado, False)
        _trazo(s, ESCUDO, k, max(TRIPLE * 2, round(lado * .045)))
        return pygame.transform.smoothscale(s, (int(alto), int(alto)))
    return M.capa(('insignia', _clave(ficha), int(alto)), crear)
