# -*- coding: utf-8 -*-
"""El tocadiscos de tinta: el vinilo que gira, su brazo y las barras que saltan. Lo usan Opciones y la pantalla
que presenta la música al abrir el juego. Con las animaciones apagadas, todo quieto."""
from __future__ import annotations

import math

import pygame

from alpha_football.ui import manga as M

VUELTA = 2.4                 # segundos por vuelta
PASOS = 60                   # posiciones del sello por vuelta


def _disco(lado: int) -> pygame.Surface:
    """Lo que no gira: el vinilo con sus surcos y el brillo."""
    def crear():
        k = 3
        n, c = lado * k, lado * k // 2
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        pygame.draw.circle(s, (235, 235, 235), (c, c), c)
        pygame.draw.circle(s, (14, 14, 14), (c, c), c - max(2, lado // 60) * k)
        brillo = pygame.Surface((n, n), pygame.SRCALPHA)
        for giro in (-.95, math.pi - .95):
            for abre, tono in ((.34, 34), (.2, 52), (.08, 84)):
                pts = [(c, c)] + [(c + math.cos(giro + abre * i / 6) * c * .93, c + math.sin(giro + abre * i / 6) * c * .93)
                                  for i in range(-6, 7)]
                pygame.draw.polygon(brillo, (tono, tono, tono, 255), pts)
        s.blit(brillo, (0, 0))
        for i in range(max(3, lado // 18)):
            pygame.draw.circle(s, (0, 0, 0), (c, c), round(c * (.92 - i * .5 / max(3, lado // 18))), max(1, k // 2))
        return pygame.transform.smoothscale(s, (lado, lado))
    return M.capa(('vinilo', lado), crear)


def _sello(lado: int, paso: int, color: tuple) -> pygame.Surface:
    """El sello del centro, girado."""
    def crear():
        k = 3
        n, c = lado * k, lado * k / 2
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        pygame.draw.circle(s, M.PAPEL, (c, c), c)
        pygame.draw.circle(s, color, (c, c), c * .93)
        a = paso * 2 * math.pi / PASOS

        def en(r, g):
            return c + math.cos(a + g) * r * c, c + math.sin(a + g) * r * c
        for g in (0, math.pi):
            pygame.draw.polygon(s, M.PAPEL, [en(.86, g - .32), en(.86, g + .32), en(.34, g + .5), en(.34, g - .5)])
        pygame.draw.polygon(s, M.TINTA, [en(.8, math.pi / 2 - .16), en(.8, math.pi / 2 + .16), en(.46, math.pi / 2)])
        pygame.draw.circle(s, M.TINTA, (c, c), c * .13)
        return pygame.transform.smoothscale(s, (lado, lado))
    return M.capa(('sello', lado, paso, color), crear)


def vinilo(screen, centro: tuple, lado: int, t: float = 0.0, gira: bool = True, color: tuple = M.ROJO) -> None:
    """El disco con su sello; `t` en segundos."""
    paso = int(t / VUELTA * PASOS) % PASOS if gira and not M.LECTURA['quieto'] else 4
    d, s = _disco(lado), _sello(max(8, round(lado * .36)), paso, color)
    screen.blit(d, d.get_rect(center=centro))
    screen.blit(s, s.get_rect(center=centro))


def brazo(screen, centro: tuple, lado: int, t: float = 0.0, suena: bool = True) -> None:
    """El brazo del tocadiscos: apoyado en el surco si suena, levantado si no."""
    tiembla = 0 if M.LECTURA['quieto'] or not suena else math.sin(t * 5) * .006
    paso = round((.0 if suena else -.34) * 100 + tiembla * 100)

    def crear():
        k = 3
        s = pygame.Surface((lado * k, lado * k), pygame.SRCALPHA)
        px, py, g = lado * .87 * k, lado * .13 * k, paso / 100

        def gira(x, y):
            x, y = x * lado * k, y * lado * k
            return px + x * math.cos(g) - y * math.sin(g), py + x * math.sin(g) + y * math.cos(g)
        codo, punta = gira(-.02, .44), gira(-.17, .60)
        for ancho, col in ((.05, M.TINTA), (.026, M.PAPEL)):
            pygame.draw.line(s, col, (px, py), codo, round(lado * ancho * k))
            pygame.draw.circle(s, col, codo, round(lado * ancho * k / 2))
            pygame.draw.line(s, col, codo, punta, round(lado * ancho * k))
        cabeza = [gira(-.13, .53), gira(-.20, .60), gira(-.23, .69), gira(-.15, .64)]
        pygame.draw.polygon(s, M.PAPEL, cabeza)
        pygame.draw.polygon(s, M.TINTA, cabeza, 2 * k)
        for r, col in ((.075, M.TINTA), (.06, M.PAPEL), (.03, M.TINTA)):
            pygame.draw.circle(s, col, (px, py), lado * r * k)
        return pygame.transform.smoothscale(s, (lado, lado))
    s = M.capa(('brazo', lado, paso), crear)
    screen.blit(s, s.get_rect(center=centro))


def ecualizador(screen, rect, t: float, barras: int = 5, color: tuple = M.TINTA, suena: bool = True, semilla: int = 0) -> None:
    """Barras que suben y bajan como si siguieran la música."""
    r = pygame.Rect(rect)
    paso = r.width / barras
    if M.LECTURA['quieto']:
        t = .6
    for i in range(barras):
        f = i * 1.7 + semilla
        k = .5 + .28 * math.sin(t * (5.1 + i % 3) + f) + .22 * math.sin(t * (8.3 - i % 4 * .9) + f * 2.3) if suena else .1
        alto = max(3, round(r.height * max(.1, min(1, k))))
        pygame.draw.rect(screen, color, (round(r.x + i * paso), r.bottom - alto, max(2, round(paso * .62)), alto))
