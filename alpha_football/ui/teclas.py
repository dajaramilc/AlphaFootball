# -*- coding: utf-8 -*-
"""Las teclas dibujadas como teclas: en la barra de abajo, dentro de los botones («VENDER (T)») y en la ayuda.
Los botones del control salen redondos, con su color (Xbox) o su figura (PlayStation)."""
from __future__ import annotations

import re

import pygame

from alpha_football.ui import botones_mando as PAD, manga as M

LARGAS = {'Enter', 'Espacio', 'Tab', 'ESC', 'Esc', 'Supr', 'RePág', 'AvPág', 'Flechas', 'Mayús'} | set(PAD.DE_NOMBRE)
_CORTA = re.compile(r'^([A-Z0-9←→↑↓\[\]=+−,.-]|\d-\d|F\d+|Ctrl\+[A-Z])$')
_FINAL = re.compile(r'^(.*\S) \((Esc|ESC|Enter|Espacio|Supr|Tab|[A-Z0-9])\)$')
LABIO = (150, 150, 150)


def es_tecla(t: str) -> bool:
    return t in LARGAS or bool(_CORTA.match(t)) or ('+' in t[1:-1] and all(p in PAD.DE_NOMBRE for p in t.split('+')))


def botones(t: str) -> tuple:
    """«L2+Cuadrado» -> ('LT', 'X'). Vacío si no es del control."""
    ps = t.split('+')
    return tuple(PAD.DE_NOMBRE[p] for p in ps) if all(p in PAD.DE_NOMBRE for p in ps) else ()


def partir(parte: str) -> tuple:
    """«↑ ↓ Elegir» -> (['↑', '↓'], 'Elegir'). Sin teclas al principio, la lista sale vacía."""
    palabras, teclas = parte.split(), []
    while palabras and (es_tecla(palabras[0]) or (teclas and palabras[0] in ('y', 'o', '/') and len(palabras) > 1 and es_tecla(palabras[1]))):
        p = palabras.pop(0)
        if p not in ('y', 'o', '/'):
            teclas.append(p)
    return teclas, ' '.join(palabras)


def separar(t: str) -> tuple:
    """El texto de un botón y su tecla: «VENDER (T)» -> ('VENDER', 'T')."""
    m = _FINAL.match(t)
    return (m.group(1), 'Esc' if m.group(2) == 'ESC' else m.group(2)) if m else (t, '')


def ancho(t: str, alto: int, mando: bool = False) -> int:
    if mando and botones(t):
        return PAD.medir(botones(t), alto)
    return max(alto, M.fuente(_px(alto), 'negrita').size('Esc' if t == 'ESC' else t)[0] + round(alto * .55))


def _px(alto: int) -> int:
    return max(12, round(alto * .74))


def tecla(screen, t: str, x: int, centro_y: int, alto: int = 19, roja: bool = False, mando: bool = False, apagada: bool = False) -> pygame.Rect:
    """Una tecla con su labio abajo, desde `x`. `roja`: la que hace lo principal."""
    t = 'Esc' if t == 'ESC' else t
    r = pygame.Rect(x, 0, ancho(t, alto, mando), alto)
    r.centery = centro_y
    if mando and botones(t):
        return PAD.pintar(screen, botones(t), x, centro_y, alto)
    cara, labio, letra = (M.ROJO_VIVO, (112, 0, 22), M.PAPEL) if roja else (M.PAPEL, LABIO, M.APAGADO if apagada else M.TINTA)
    pygame.draw.rect(screen, M.TINTA, r.inflate(2, 2), border_radius=5)
    pygame.draw.rect(screen, labio, r, border_radius=4)
    tapa = pygame.Rect(r.x, r.y, r.width, r.height - 3)
    pygame.draw.rect(screen, cara, tapa, border_radius=4)
    M.texto(screen, t, (tapa.centerx, tapa.centery + 1), _px(alto), 'negrita', letra, 'center')
    return r


def medir(teclas: list, t: str, alto: int, px: int, mando: bool = False) -> int:
    return sum(ancho(k, alto, mando) + 3 for k in teclas) + (3 + M.fuente(px, 'negrita').size(t)[0] if t else 0)


def pista(screen, teclas: list, t: str, x: int, centro_y: int, alto: int = 19, px: int = 15, color=M.PAPEL, roja: bool = False,
          mando: bool = False) -> int:
    """Las teclas y lo que hacen. Devuelve la x donde termina."""
    for k in teclas:
        x = tecla(screen, k, x, centro_y, alto, roja, mando).right + 3
    return M.texto(screen, t, (x + 3, centro_y), px, 'negrita', color, 'midleft').right if t else x
