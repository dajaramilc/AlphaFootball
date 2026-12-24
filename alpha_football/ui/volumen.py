# -*- coding: utf-8 -*-
"""El control de volumen: altavoz, diez barras de tinta que crecen y el número. Lo usan Opciones y la
tarjeta que sale unos instantes al pulsar + o - en cualquier pantalla."""
from __future__ import annotations

import pygame

from alpha_football.ui import manga as M, navegacion

TRAMOS = 10
MS_TARJETA = 1300
R_TARJETA = pygame.Rect(M.ANCHO // 2 - 190, 64, 380, 76)


def nivel(volumen: float) -> int:
    """Barras encendidas (0-10)."""
    return max(0, min(TRAMOS, int(round(float(volumen or 0) * TRAMOS))))


def volumen_en(rect, x: int) -> float:
    """El volumen que corresponde a tocar las barras en `x`; un poco a la izquierda de la primera, silencio."""
    r = pygame.Rect(rect)
    if x < r.x + 6:
        return 0.0
    return min(TRAMOS, int((x - r.x) * TRAMOS / r.width) + 1) / TRAMOS


def altavoz(screen, centro: tuple, volumen: float, color=M.TINTA, k: float = 1.0) -> None:
    """Altavoz con una, dos o tres ondas según el nivel; tachado en rojo si está en silencio."""
    lado, e = int(48 * k), 4                                    # se dibuja a 4x para que la curva salga lisa
    n = nivel(volumen)
    ondas = 0 if n == 0 else 1 if n <= 3 else 2 if n <= 7 else 3

    def crear():
        s = pygame.Surface((48 * e, 48 * e), pygame.SRCALPHA)
        M.poligono(s, [(x * e, y * e) for x, y in ((5, 18), (12, 18), (23, 8), (23, 40), (12, 30), (5, 30))], color)
        for i in range(ondas):
            radio = (8 + i * 7) * e
            caja = pygame.Rect(0, 0, radio * 2, radio * 2)
            caja.center = (22 * e, 24 * e)
            pygame.draw.arc(s, color, caja, -.85, .85, 3 * e)
        if not ondas:
            for a, b in (((30, 17), (43, 31)), ((43, 17), (30, 31))):
                pygame.draw.line(s, M.ROJO if color == M.TINTA else M.ROJO_CLARO, (a[0] * e, a[1] * e),
                                 (b[0] * e, b[1] * e), 4 * e)
        return pygame.transform.smoothscale(s, (lado, lado))
    s = M.capa(('altavoz', ondas, tuple(color), lado), crear)
    screen.blit(s, s.get_rect(center=centro))


def barras(screen, rect, volumen: float, encima: int = 0) -> None:
    """Diez barras inclinadas, cada una más alta; la última encendida va en rojo. `encima` = la del ratón."""
    r = pygame.Rect(rect)
    paso, n = r.width / TRAMOS, nivel(volumen)
    for i in range(TRAMOS):
        alto = r.height * (.3 + .7 * i / (TRAMOS - 1))
        x, ancho, sesgo = r.x + i * paso, paso * .66, alto * .16
        pts = [(x, r.bottom), (x + sesgo, r.bottom - alto), (x + sesgo + ancho, r.bottom - alto), (x + ancho, r.bottom)]
        M.poligono(screen, pts, M.ROJO if i == n - 1 else M.TINTA if i < n else M.GRIS if i < encima else M.PISTA)


def boton_signo(screen, rect, mas: bool, encima: bool, **datos) -> None:
    """Botón con el + o el - trazado grande y centrado."""
    r = M.boton(screen, rect, "", encima, registrar=False)
    navegacion.registrar(r, '+' if mas else '-', **datos)
    color = M.PAPEL if M.es_oscuro(screen, r) else M.TINTA
    pygame.draw.rect(screen, color, pygame.Rect(r.centerx - 9, r.centery - 2, 18, 4))
    if mas:
        pygame.draw.rect(screen, color, pygame.Rect(r.centerx - 2, r.centery - 9, 4, 18))


def numero(screen, volumen: float, pos: tuple, px: int, ancla: str = 'midright') -> None:
    n = nivel(volumen)
    M.texto(screen, str(n * TRAMOS) if n else "Mudo", pos, px if n else int(px * .62), 'titulo',
            M.TINTA if n else M.ROJO, ancla)


def avisar(estado: dict) -> None:
    """Enseña la tarjeta: se acaba de cambiar el volumen fuera de Opciones."""
    estado['volumen_hasta'] = pygame.time.get_ticks() + MS_TARJETA


def tarjeta(screen, estado: dict, volumen: float) -> bool:
    """La tarjeta del volumen, arriba al centro, mientras dure. True si la dibujó."""
    if pygame.time.get_ticks() >= estado.get('volumen_hasta', 0):
        return False
    r = R_TARJETA
    pygame.draw.rect(screen, M.TINTA, r.move(5, 5))
    M.vineta(screen, r)
    altavoz(screen, (r.x + 42, r.centery), volumen)
    barras(screen, (r.x + 80, r.y + 14, 206, r.height - 28), volumen)
    numero(screen, volumen, (r.right - 16, r.centery + 2), 46)
    return True
