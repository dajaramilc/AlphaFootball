# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ventanas de comodidad
La de resumen («Dónde ibas» / «Mientras no mirabas») y la de revisión del once antes del partido. Solo dibujan: la
lógica está en resumen_vuelta.py y revision_once.py.
"""
from __future__ import annotations

import pygame

from alpha_football.ui import manga as M

ANCHO = 760
FILA = 34
FILA_PROBLEMA = 29


def rect_resumen(n: int) -> pygame.Rect:
    r = pygame.Rect(0, 0, ANCHO, 48 + 28 + n * FILA + 82)
    r.center = (M.ANCHO // 2, M.ALTO // 2)
    return r


def rect_seguir(n: int) -> pygame.Rect:
    r = rect_resumen(n)
    return pygame.Rect(r.right - 278, r.bottom - 64, 260, 46)


def dibujar_resumen(screen, ventana: dict, mouse_pos) -> None:
    lineas = ventana['lineas']
    n = len(lineas)
    libre = M.ventana(screen, rect_resumen(n), ventana['titulo'])
    y = libre.y
    for rotulo, texto in lineas:
        if rotulo:
            pygame.draw.line(screen, M.PISTA, (libre.x, y), (libre.right, y))
            M.texto(screen, rotulo, (libre.x + 4, y + FILA // 2), 17, 'negrita', M.GRIS, 'midleft', 108, 14)
        M.texto(screen, texto, (libre.x + 124, y + FILA // 2), 19, 'texto', M.TINTA, 'midleft', libre.width - 130, 14)
        y += FILA
    b = rect_seguir(n)
    M.boton(screen, b, "Seguir", b.collidepoint(mouse_pos), principal=True, px=22)
    M.texto(screen, "Cualquier tecla cierra", (libre.x + 4, b.centery), 15, color=M.GRIS, ancla='midleft')


def rect_revision(n: int) -> pygame.Rect:
    r = pygame.Rect(0, 0, ANCHO, 48 + 28 + n * FILA_PROBLEMA + 108)
    r.center = (M.ANCHO // 2, M.ALTO // 2)
    return r


def rects_revision(n: int) -> dict:
    r = rect_revision(n)
    y = r.bottom - 64
    return {'arreglar': pygame.Rect(r.x + 18, y, 260, 46), 'jugar': pygame.Rect(r.x + 290, y, 250, 46),
            'volver': pygame.Rect(r.right - 208, y, 190, 46)}


def dibujar_revision(screen, problemas: list, mouse_pos) -> None:
    n = len(problemas)
    libre = M.ventana(screen, rect_revision(n), "Así no se sale a la cancha")
    y = libre.y
    for p in problemas:
        j = p['jugador']
        cy = y + FILA_PROBLEMA // 2
        pygame.draw.rect(screen, M.ROJO if p['baja'] else M.TINTA, (libre.x + 2, cy - 4, 8, 8))
        M.texto(screen, j.nombre_completo, (libre.x + 20, cy), 19, 'negrita', M.TINTA, 'midleft', 290, 14)
        M.texto(screen, p['motivo'].capitalize() if p['baja'] else p['motivo'][0].upper() + p['motivo'][1:],
                (libre.x + 326, cy), 18, 'texto', M.ROJO if p['baja'] else M.TINTA, 'midleft', libre.width - 330, 14)
        pygame.draw.line(screen, M.PISTA, (libre.x, y + FILA_PROBLEMA - 1), (libre.right, y + FILA_PROBLEMA - 1))
        y += FILA_PROBLEMA
    nota = ("Si juegas así, las bajas se cubren solas." if any(p['baja'] for p in problemas)
            else "Arreglar cambia solo a estos; el resto ni se entera.")
    M.texto(screen, nota, (libre.x + 2, y + 16), 16, color=M.GRIS, ancla='midleft', ancho=libre.width, minimo=14)
    for clave, texto in (('arreglar', "Arreglar"), ('jugar', "Jugar así"), ('volver', "Volver")):
        b = rects_revision(n)[clave]
        M.boton(screen, b, texto, b.collidepoint(mouse_pos), principal=clave == 'arreglar', px=22)
