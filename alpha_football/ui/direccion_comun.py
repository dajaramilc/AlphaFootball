# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO COMÚN DE DIRECCIÓN
Comparte el mundo de la cancha verde de la portada de Dirección (hub_secciones.py) entre Plantilla,
Dirección de equipo (once y tácticas), Calendario, Entrenamiento y Cantera: fondo de césped táctico,
cabecera con escudo, pestañas, hojas con sombra dura, cancha vista desde arriba y movimiento medido.
"""
from __future__ import annotations

import logging
import math
from typing import Iterable, Optional

import pygame

from alpha_football.ui import manga as M, mundo, navegacion

logger = logging.getLogger(__name__)

SECCION = 'direccion'

# Paleta del mundo de Dirección (misma gama que la portada en hub_secciones.py)
FONDO = (22, 70, 48)            # verde oscuro de pizarra táctica
VERDE_OSC = (14, 48, 32)        # franjas profundas y pestañas inactivas
VERDE_MED = (31, 94, 64)        # hover sutil y bloques secundarios sobre el verde
CESPED = (42, 128, 82)          # césped principal de cancha
CESPED_2 = (48, 138, 89)        # franjas alternas del césped
ACENTO = (112, 200, 142)        # verde claro de la pestaña de Dirección
TIZA = (220, 240, 226)          # texto y trazos de tiza sobre el fondo verde
VERDE_TINTA = (20, 74, 48)      # verde oscuro de alto contraste sobre papel blanco
HOJA_SUAVE = (238, 246, 240)    # filas alternas y cajas de apoyo sobre papel
LINEA_SUAVE = (182, 206, 190)   # filetes suaves sobre papel blanco
PIZARRA_LINEA = (30, 86, 60)    # trazos discretos de cancha en el fondo
NOTA = mundo.NOTA               # amarillo libreta de la Cantera en la portada
NOTA_SUAVE = (254, 244, 198)    # crema cálido para bloques secundarios de Cantera
AMBAR = (176, 104, 12)          # acento cálido legible sobre papel


# ════════════════════════════════════════════════════════════ lectura y movimiento
def minimo(px: int = 14) -> int:
    """Letra mínima: con texto grande un valor menor mide lo mismo en pantalla."""
    return max(12, px - 2) if M.LECTURA['texto_grande'] else px


def quieto(estado: dict) -> bool:
    """True si se pidió desactivar animaciones o activar el modo quieto."""
    return bool(M.LECTURA['quieto'] or not (estado or {}).get('animaciones', True))


def entrada(estado: dict, que: str, valor, ms: int = 200) -> float:
    """Avance 0..1 con frenado cúbico cada vez que cambia `valor`. En modo quieto, siempre 1."""
    if quieto(estado):
        return 1.0
    ahora = pygame.time.get_ticks()
    marcas = estado.setdefault('_dir_mov', {})
    marca = marcas.get(que)
    if marca is None or marca[0] != valor:
        marca = marcas[que] = (valor, ahora)
    k = min(1.0, max(0.0, (ahora - marca[1]) / max(1, ms)))
    return 1.0 - (1.0 - k) ** 3


def contar(estado: dict, que: str, valor: int, ms: int = 420) -> int:
    """Anima una cifra entera hasta su nuevo valor al cambiar; la primera vez aparece puesta."""
    valor = int(valor or 0)
    if quieto(estado):
        return valor
    ahora = pygame.time.get_ticks()
    marcas = estado.setdefault('_dir_cifras', {})
    marca = marcas.get(que)
    if marca is None or marca[1] != valor:
        marca = marcas[que] = (marca[1] if marca else valor, valor, ahora)
    k = min(1.0, max(0.0, (ahora - marca[2]) / max(1, ms)))
    return round(marca[0] + (valor - marca[0]) * (1.0 - (1.0 - k) ** 3))


def pulso(estado: dict, periodo_ms: int = 1600) -> float:
    """Respiración suave 0..1 para el elemento elegido. En modo quieto, 0 fijo."""
    if quieto(estado):
        return 0.0
    fase = (pygame.time.get_ticks() % max(200, periodo_ms)) / max(200, periodo_ms)
    return 0.5 - 0.5 * math.cos(2.0 * math.pi * fase)


# ════════════════════════════════════════════════════════════ fondo y superficies
def _crear_fondo(tam: tuple) -> pygame.Surface:
    """Fondo verde de Dirección con trazos muy sutiles de pizarra táctica (se cachea una vez)."""
    w, h = tam
    s = pygame.Surface(tam)
    s.fill(FONDO)
    # Franjas sutiles de césped oscuro para dar textura sin distraer ni bajar contraste
    paso = 64
    for i in range(0, w // paso + 2, 2):
        pygame.draw.rect(s, (25, 76, 52), (i * paso, 0, paso, h))
    # Líneas tácticas tenues en los bordes (círculo central y arco lateral)
    pygame.draw.circle(s, PIZARRA_LINEA, (w // 2, h // 2 + 24), 170, 2)
    pygame.draw.line(s, PIZARRA_LINEA, (w // 2, 54), (w // 2, h), 2)
    pygame.draw.rect(s, PIZARRA_LINEA, (12, 60, w - 24, h - 72), 2)
    return s.convert() if pygame.display.get_surface() else s


def fondo(screen: pygame.Surface) -> None:
    """Pinta el fondo de cancha táctica de Dirección (en caché para costar < 0.2 ms)."""
    try:
        screen.blit(M.capa(('dir_fondo', screen.get_size()), lambda: _crear_fondo(screen.get_size())), (0, 0))
    except Exception as error:
        logger.error(f"No se pudo pintar el fondo de Dirección: {error}")
        mundo.fondo(screen, SECCION)


def _crear_cancha_verde(tam: tuple) -> pygame.Surface:
    """Cancha vista desde arriba en dos verdes y líneas de tiza, coherente con la portada de Dirección."""
    w, h = tam
    s = pygame.Surface(tam)
    s.fill(CESPED)
    # Franjas horizontales de césped cortado
    n_franjas = 10
    for i in range(0, n_franjas, 2):
        y0 = i * h // n_franjas
        y1 = (i + 1) * h // n_franjas
        pygame.draw.rect(s, CESPED_2, (0, y0, w, y1 - y0 + 1))
    # Marcas de tiza limpias
    lado = pygame.Rect(14, 14, w - 28, h - 28)
    cx, cy = lado.center
    pygame.draw.rect(s, TIZA, lado, 3)
    pygame.draw.line(s, TIZA, (lado.x, cy), (lado.right - 1, cy), 3)
    pygame.draw.circle(s, TIZA, (cx, cy), min(64, w // 10), 3)
    pygame.draw.circle(s, TIZA, (cx, cy), 4)
    an_grande = min(310, round(lado.width * 0.44))
    al_grande = min(92, round(lado.height * 0.16))
    an_chica = min(148, round(lado.width * 0.21))
    al_chica = min(34, round(lado.height * 0.06))
    for arriba in (True, False):
        y_g = lado.y if arriba else lado.bottom - al_grande
        y_c = lado.y if arriba else lado.bottom - al_chica
        pygame.draw.rect(s, TIZA, (cx - an_grande // 2, y_g, an_grande, al_grande), 3)
        pygame.draw.rect(s, TIZA, (cx - an_chica // 2, y_c, an_chica, al_chica), 3)
        # Punto de penal
        y_pen = lado.y + round(al_grande * 0.68) if arriba else lado.bottom - round(al_grande * 0.68)
        pygame.draw.circle(s, TIZA, (cx, y_pen), 3)
    # Esquinas
    for sx, sy, a0, a1 in (
        (lado.x - 10, lado.y - 10, -math.pi / 2, 0),
        (lado.right - 10, lado.y - 10, math.pi, 3 * math.pi / 2),
        (lado.x - 10, lado.bottom - 10, 0, math.pi / 2),
        (lado.right - 10, lado.bottom - 10, math.pi / 2, math.pi),
    ):
        pygame.draw.arc(s, TIZA, pygame.Rect(sx, sy, 20, 20), a0, a1, 2)
    # Borde firme de tinta manga
    pygame.draw.rect(s, M.TINTA, s.get_rect(), 4)
    return s.convert() if pygame.display.get_surface() else s


def cancha_verde(screen: pygame.Surface, rect) -> pygame.Rect:
    """Dibuja la cancha verde táctica con sombra dura sobre el fondo de Dirección."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, mundo.SOMBRAS[SECCION], r.move(5, 6))
    try:
        surf = M.capa(('dir_cancha_verde', r.size), lambda: _crear_cancha_verde(r.size))
        screen.blit(surf, r.topleft)
    except Exception as error:
        logger.error(f"No se pudo dibujar la cancha verde: {error}")
        pygame.draw.rect(screen, CESPED, r)
        pygame.draw.rect(screen, M.TINTA, r, 4)
    return r


def hoja(screen: pygame.Surface, rect, color: tuple = M.PAPEL, elegida: bool = False,
         banda_top: Optional[tuple] = M.TINTA, alto_banda: int = 4) -> pygame.Rect:
    """Hoja sobre la cancha de Dirección con sombra dura y filete superior opcional."""
    r = mundo.hoja(screen, SECCION, rect, color, elegida)
    if banda_top is not None and not elegida and alto_banda > 0:
        pygame.draw.rect(screen, banda_top, (r.x, r.y, r.width, alto_banda))
    return r


# ════════════════════════════════════════════════════════════ cabecera y pestañas
def cabecera(screen: pygame.Surface, estado: dict, titulo: str, mouse_pos,
             detalle: str = '', r_volver=M.R_VOLVER,
             botones_extra: Iterable[tuple] = (),
             t_volver: str = "VOLVER",
             volver_principal: bool = False,
             equipo=None,
             mostrar_volver: bool = True) -> None:
    """Cabecera de Dirección sobre fondo verde: escudo, rótulo con pestaña verde, detalle en tiza y acciones."""
    fondo(screen)
    mi = equipo if equipo is not None else (estado or {}).get('mi_equipo')
    letra_fondo = mundo.letra(SECCION)

    # Franja superior más profunda para dar jerarquía clara a la barra de título
    pygame.draw.rect(screen, VERDE_OSC, (0, 0, 1280, 54))
    pygame.draw.rect(screen, ACENTO, (0, 52, 1280, 3))

    # Escudo del club y título de la pantalla
    x_tit = 24
    if mi is not None:
        M.insignia(screen, mi, (44, 27), 42)
        x_tit = 74
    w_tag = min(380, M.fuente(34, 'titulo').size(titulo)[0] + 44)
    M.tira(screen, (x_tit, 8, w_tag, 38), ACENTO, 12)
    M.texto(screen, titulo, (x_tit + w_tag // 2, 28), 34, 'titulo', M.TINTA, 'center', w_tag - 22, 22)

    # Botones a la derecha (VOLVER y cualquier botón extra como COMPARAR, AUTO, TÁCTICAS)
    fin_der = 1256
    if mostrar_volver and r_volver is not None:
        rv = pygame.Rect(r_volver)
        M.boton(screen, rv, t_volver, rv.collidepoint(mouse_pos), principal=volver_principal)
        fin_der = min(fin_der, rv.x - 12)
    for item in botones_extra:
        r_b = pygame.Rect(item[0])
        txt_b = item[1]
        px_b = item[2] if len(item) > 2 else 17
        prin_b = item[3] if len(item) > 3 else False
        M.boton(screen, r_b, txt_b, r_b.collidepoint(mouse_pos), principal=prin_b, px=px_b)
        fin_der = min(fin_der, r_b.x - 12)

    # Detalle en vivo sobre la franja oscura (texto en tiza/papel de alto contraste)
    x_det = x_tit + w_tag + 18
    if detalle and fin_der > x_det + 30:
        M.texto(screen, detalle, (x_det, 27), 18, 'negrita', letra_fondo, 'midleft', fin_der - x_det - 6, minimo(14))


def dibujar_pestanas(screen: pygame.Surface, items: list, actual: str, mouse_pos,
                     grupo: str = 'direccion', badges: Optional[dict] = None) -> None:
    """Pestañas de Dirección: la activa brilla en verde acento o papel con filo, las demás en verde pizarra."""
    badges = badges or {}
    for clave, texto, rect in items:
        r = pygame.Rect(rect)
        activa = clave == actual
        encima = r.collidepoint(mouse_pos)
        navegacion.registrar(r, texto, pestana=grupo, activa=activa)
        if activa:
            # Pestaña activa en papel brillante con remate superior verde acento (igual que el hub)
            pygame.draw.rect(screen, M.PAPEL, r)
            pygame.draw.rect(screen, ACENTO, (r.x, r.y, r.width, 5))
            d = M.texto(screen, texto, (r.centerx, r.centery + 2), 21, 'titulo', M.TINTA, 'center', r.width - 14, 15)
        else:
            r_in = pygame.Rect(r.x, r.y + 3, r.width, r.height - 3)
            pygame.draw.rect(screen, VERDE_MED if encima else VERDE_OSC, r_in)
            pygame.draw.rect(screen, ACENTO if encima else PIZARRA_LINEA, r_in, 1)
            d = M.texto(screen, texto, (r_in.centerx, r_in.centery + 1), 19, 'titulo',
                        M.PAPEL if encima else TIZA, 'center', r.width - 14, 14)
        n_badge = badges.get(clave)
        if n_badge:
            M.punto(screen, (min(r.right - 10, d.right + 14), r.y + 8), n_badge)


# ════════════════════════════════════════════════════════════ barras y escudos
def barra_metrica(screen: pygame.Surface, x: int, y: int, ancho: int, alto: int,
                  valor: float, maximo: float, color_lleno: tuple, color_fondo: tuple) -> None:
    """Barra limpia con borde fino para energía, moral o progreso."""
    r = pygame.Rect(x, y, max(4, ancho), max(4, alto))
    pygame.draw.rect(screen, color_fondo, r)
    frac = max(0.0, min(1.0, float(valor or 0) / max(1.0, float(maximo or 1))))
    w_lleno = round(r.width * frac)
    if w_lleno > 0:
        pygame.draw.rect(screen, color_lleno, (r.x, r.y, w_lleno, r.height))


def club_por_nombre(estado: dict, nombre_club: str):
    """Devuelve el objeto Equipo por nombre usando torneo.club con respaldo seguro."""
    if not nombre_club:
        return None
    try:
        from alpha_football.ui import torneo as TO
        return TO.club(estado, nombre_club)
    except Exception as error:
        logger.error(f"No se pudo buscar el club '{nombre_club}': {error}")
        return None
