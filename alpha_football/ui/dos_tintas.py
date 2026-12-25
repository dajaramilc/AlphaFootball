# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — DOS TINTAS
Color para las láminas en blanco y negro (Retos y Copa Alpha): la tinta sigue negra, el papel sigue blanco y los grises
toman un color. Lo que ya traía color (camisetas, banderas, tarjetas) queda como estaba.

    with con_piel(): ...        dibujar la lámina con la gente a color, antes de teñirla
    duotono(lamina, color)      la escena a color            metal(copa, 'oro')     una pieza gris vuelta metal
    rayos(...), papelitos(...)  fondo de impacto y confeti   sobre(color)           tinta o papel, lo que se lea mejor
"""
from __future__ import annotations

import math

import pygame

from alpha_football import identidad
from alpha_football.ui import manga as M

METAL = {'bronce': (188, 104, 48), 'plata': (168, 182, 198), 'oro': (246, 178, 12)}


# ════════════════════════════════════════════════════════════ colores

def mezcla(a, b, k: float) -> tuple:
    return tuple(round(x + (y - x) * k) for x, y in zip(a[:3], b[:3]))


def oscuro(color, k: float = .45) -> tuple:
    return mezcla(color, M.TINTA, k)


def claro(color, k: float = .7) -> tuple:
    return mezcla(color, M.PAPEL, k)


def sobre(color) -> tuple:
    """Con qué se escribe encima de ese color."""
    return M.PAPEL if identidad.contraste(color, M.PAPEL) >= 3.6 else M.TINTA


def legible(color) -> tuple:
    """El mismo color, oscurecido lo justo para leerse como letra sobre papel."""
    return identidad.legible(color, M.PAPEL, 4.5)


# ════════════════════════════════════════════════════════════ teñir

def _degradado(gris: pygame.Surface, color, luz: float) -> pygame.Surface:
    """De negro a `color` en los grises oscuros y de `color` a blanco en los claros."""
    if luz:
        extra = gris.copy()
        extra.fill((round(255 * luz),) * 3, special_flags=pygame.BLEND_RGB_MULT)
        gris.blit(extra, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    bajo, alto = gris.copy(), gris.copy()
    bajo.blit(gris, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    bajo.fill(color, special_flags=pygame.BLEND_RGB_MULT)
    alto.fill((127, 127, 127), special_flags=pygame.BLEND_RGB_SUB)
    alto.blit(alto.copy(), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    alto.fill(tuple(255 - x for x in color), special_flags=pygame.BLEND_RGB_MULT)
    bajo.blit(alto, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return bajo


def duotono(s: pygame.Surface, color, luz: float = .3) -> pygame.Surface:
    """La lámina `s` (opaca) con sus grises en `color`."""
    color = tuple(color[:3])
    base = pygame.Surface(s.get_size(), 0, 32)
    base.blit(s, (0, 0))
    gris = pygame.transform.grayscale(base)
    croma, resta = base.copy(), gris.copy()
    croma.blit(gris, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    resta.blit(base, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    croma.blit(resta, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    mascara = pygame.mask.from_threshold(croma, (0, 0, 0), (20, 20, 20, 255))
    mascara.invert()                                         # lo que ya tenía color
    listo = _degradado(gris, color, luz)
    propio = mascara.to_surface(pygame.Surface(s.get_size(), pygame.SRCALPHA), setsurface=base.convert_alpha(), unsetcolor=(0, 0, 0, 0))
    listo.blit(propio, (0, 0))
    return listo


def con_piel():
    """Lo que se dibuje dentro lleva la piel y el pelo en su color: así `duotono` los respeta y nadie queda verde ni azul."""
    from alpha_football.ui import momentos_color as C
    from alpha_football.ui import personajes as PJ
    pelo = {gris: tono for n in ('castano', 'castano_claro', 'rubio') for gris, tono in zip(PJ.COLORES[n], C.PELO[n])}
    return PJ.con_paleta({**pelo, **dict(zip(PJ.PIELES[1:], C.PIEL[1:]))})


def metal(s: pygame.Surface, tono='oro') -> pygame.Surface:
    """Una pieza gris con transparencia (una copa) vuelta oro, plata, bronce o el color que se pida."""
    color = METAL.get(tono, tono) if isinstance(tono, str) else tono
    gris = pygame.transform.grayscale(s)
    gris.fill((172, 172, 172), special_flags=pygame.BLEND_RGB_MULT)      # las copas son casi blancas: así agarran color
    listo = _degradado(gris, color, 0)
    alfa = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    alfa.fill((255, 255, 255, 0))
    alfa.blit(s, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)          # blanco, con la transparencia de la pieza
    listo.blit(alfa, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return listo


def trofeo(cual: str, alto: int, tono='oro', halo: int = 0) -> pygame.Surface:
    """Una copa de trofeos.py en metal."""
    def crear():
        from alpha_football.ui import trofeos
        s = metal(trofeos.imagen(cual, alto), tono)
        if not halo:
            return s
        silueta = pygame.mask.from_surface(s, 90).to_surface(setcolor=M.PAPEL, unsetcolor=(0, 0, 0, 0))
        t = pygame.Surface((s.get_width() + halo * 2, alto + halo * 2), pygame.SRCALPHA)
        for i in range(16):
            a = i * math.pi / 8
            t.blit(silueta, (halo + round(math.cos(a) * halo), halo + round(math.sin(a) * halo)))
        t.blit(s, (halo, halo))
        return t
    return M.capa(('trofeo metal', cual, alto, tono, halo), crear)


# ════════════════════════════════════════════════════════════ fondos y confeti

def rayos(tam: tuple, foco: tuple, color, otro, cuantos: int = 14, giro: float = 0) -> pygame.Surface:
    """Rayos de sol en dos colores que salen de `foco` (guardado)."""
    def crear():
        s = pygame.Surface(tam)
        s.fill(color)
        largo, paso = math.hypot(*tam) * 1.2, math.tau / cuantos
        for i in range(cuantos):
            a = i * paso + giro
            pygame.draw.polygon(s, otro, [foco] + [(foco[0] + math.cos(x) * largo, foco[1] + math.sin(x) * largo) for x in (a, a + paso / 2)])
        return s
    return M.capa(('rayos', tam, foco, color, otro, cuantos, giro), crear)


def _azar(i: float) -> float:
    x = math.sin(i * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def papelitos(screen, ms: float, colores: tuple, cuantos: int = 110, hasta: int = 720) -> None:
    """Confeti que cae sin parar."""
    ancho = screen.get_width()
    for i in range(cuantos):
        v = .13 + _azar(i + 3) * .17
        y = ms * v - 30 - _azar(i + 60) * hasta            # al empezar entran desde arriba
        if y < -30:
            continue
        y = (y + 30) % (hasta + 60) - 30
        x = _azar(i + 11) * ancho + math.sin(ms / 420 + i) * 26
        g, r = ms / 260 + i, 6 + _azar(i + 90) * 7
        c, n = math.cos(g) * r, math.sin(g) * r
        pts = [(x + c, y + n), (x - n * .5, y + c * .5), (x - c, y - n), (x + n * .5, y - c * .5)]
        pygame.draw.polygon(screen, colores[i % len(colores)], pts)
        pygame.draw.polygon(screen, M.TINTA, pts, 1)


# ════════════════════════════════════════════════════════════ movimiento

def entre(ms: float, desde: float, dura: float) -> float:
    return max(0.0, min(1.0, (ms - desde) / dura))


def frena(k: float) -> float:
    return 1 - (1 - k) ** 3


def rebota(k: float) -> float:
    """Llega pasándose un poco y vuelve."""
    k -= 1
    return 1 + 2.4 * k ** 3 + 1.4 * k ** 2


def recortada(s: pygame.Surface, pts: list, borde: int = 4) -> pygame.Surface:
    """`s` recortada con la forma `pts` (viñeta de página de manga), con su contorno de tinta."""
    m = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(m, (255, 255, 255, 255), pts)
    r = s.convert_alpha()
    r.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    if borde:
        pygame.draw.polygon(r, M.TINTA, pts, borde)
    return r
