# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Historial de pases (Pygame)
v2.7.0: GENERAL (todos los pases de las 10 ligas, incluidos los tuyos) y PROPIO (tus
compras y ventas), del más reciente al más viejo, con scroll.
v4.4.0: clic en el título de una columna ordena por ella (otro clic invierte el orden).
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
import logging
from typing import Optional
import pygame

try:
    from alpha_football.ui.theme import (
        SCREEN_W, SCREEN_H, COLORS, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
    )
except Exception:
    SCREEN_W, SCREEN_H = 1280, 720
    COLORS = {'bg': (10, 14, 26), 'verde': (0, 255, 136), 'dorado': (255, 215, 0),
              'rojo': (255, 68, 68), 'azul': (0, 191, 255), 'blanco': (255, 255, 255), 'panel': (20, 26, 46)}
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
    def draw_button(screen, rect, text, hover): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=6); return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

from alpha_football import negociacion as N

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(24, 112, 1232, 584)      # v3.6.0: termina en y=696 (barra de atajos)
FILA_Y0 = 150
FILAS_VISIBLES = 8                                          # v0.4.18.0: 8 por página (antes según la altura del panel)
FILA_H = (R_LISTA.bottom - 6 - FILA_Y0) // FILAS_VISIBLES
COLUMNAS = [("CUÁNDO", 40), ("JUGADOR", 226), ("POS", 464), ("MED", 524), ("DE", 604),
            ("A", 866), ("MONTO", 1150)]                    # v0.4.18.0: más aire, la fecha ocupa dos líneas
CLAVES = ['cuando', 'jugador', 'posicion', 'media', 'de', 'a', 'monto']   # v4.4.0: campo de cada columna
NUMERICAS = ('cuando', 'media', 'monto')


def _rect_columna(i: int) -> pygame.Rect:
    x = COLUMNAS[i][1]
    fin = COLUMNAS[i + 1][1] - 8 if i + 1 < len(COLUMNAS) else R_LISTA.right - 8
    return pygame.Rect(x - 4, R_LISTA.y + 4, fin - x, 30)


def ordenar(pases: list, clave: str, desc: bool) -> list:
    """v4.4.0: `pases` viene del más reciente al más viejo (N.historial); estable ante empates."""
    if clave == 'cuando':
        return list(pases) if desc else list(reversed(pases))
    if clave in NUMERICAS:
        return sorted(pases, key=lambda h: int(h.get(clave, 0) or 0), reverse=desc)
    return sorted(pases, key=lambda h: str(h.get(clave, '') or '').lower(), reverse=desc)


def texto_cuando(h: dict) -> tuple:
    """v0.4.18.0: ('sáb 19 sep 2026', 'T1 · J20') con la fecha real del pase. Un registro anterior a
    v0.4.18.0 (o con la fecha dañada) no la tiene: respalda con ('T1 J20', '')."""
    temporada, jornada = h.get('temporada', '?'), h.get('jornada', '?')
    fecha = h.get('fecha')
    if fecha:
        try:
            from datetime import date
            from alpha_football import calendario as CAL
            return CAL.texto_fecha(date.fromisoformat(str(fecha))), f"T{temporada} · J{jornada}"
        except (ValueError, TypeError) as e:
            logger.error(f"Fecha dañada en el historial de pases ({fecha!r}): {e}")
    return f"T{temporada} J{jornada}", ""


def _rects() -> dict:
    return {'general': pygame.Rect(24, 64, 200, 40), 'propio': pygame.Rect(234, 64, 200, 40),
            'volver': pygame.Rect(M.R_VOLVER)}


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        tab = estado.get('hist_pases_tab') if estado.get('hist_pases_tab') in ('general', 'propio') else 'general'
        orden_col, orden_desc = estado.get('hist_pases_orden') or ('cuando', True)
        scroll = int(estado.get('hist_pases_scroll', 0) or 0)
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    if rects['volver'].collidepoint(ev.pos):
                        return 'league_screen'
                    for t in ('general', 'propio'):
                        if rects[t].collidepoint(ev.pos) and t != tab:
                            tab, scroll = t, 0
                    for i, k in enumerate(CLAVES):      # v4.4.0: ordenar por columna
                        if _rect_columna(i).collidepoint(ev.pos):
                            orden_desc = (not orden_desc) if k == orden_col else (k in NUMERICAS)
                            orden_col, scroll = k, 0
                elif ev.button in (4, 5):
                    scroll += -3 if ev.button == 4 else 3
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                    tab, scroll = ('propio' if tab == 'general' else 'general'), 0
                elif ev.key == pygame.K_UP:
                    scroll -= 1
                elif ev.key == pygame.K_DOWN:
                    scroll += 1
                elif ev.key == pygame.K_PAGEUP:
                    scroll -= FILAS_VISIBLES
                elif ev.key == pygame.K_PAGEDOWN:
                    scroll += FILAS_VISIBLES

        pases = ordenar(N.historial(estado, propio=True if tab == 'propio' else None), orden_col, orden_desc)
        scroll = max(0, min(scroll, max(0, len(pases) - FILAS_VISIBLES)))
        estado['hist_pases_tab'], estado['hist_pases_scroll'] = tab, scroll
        estado['hist_pases_orden'] = (orden_col, orden_desc)

        draw_gradient_bg(screen)
        mi = estado.get('mi_equipo')
        paginas = max(1, -(-len(pases) // FILAS_VISIBLES))
        M.cabecera(screen, "Historial de pases", mouse_pos,
                   f"{len(pases)} pases  ·  página {scroll // FILAS_VISIBLES + 1} de {paginas}", mi, rects['volver'])
        for t, nombre in (('general', "GENERAL"), ('propio', "PROPIO")):
            navegacion.registrar(rects[t], nombre, pestana='tipo', activa=t == tab)
            M.boton(screen, rects[t], nombre, rects[t].collidepoint(mouse_pos), marcado=t == tab, registrar=False)
        M.texto(screen, "Clic en el título de una columna para ordenar.", (1256, 84), 17, 'texto', M.GRIS, 'midright')

        M.vineta(screen, R_LISTA)
        anclas = []
        for i, (titulo, x) in enumerate(COLUMNAS):
            navegacion.registrar(_rect_columna(i), titulo)
            if CLAVES[i] in ('media', 'monto'):
                anclas.append((titulo, _rect_columna(i).right - (16 if i == len(COLUMNAS) - 1 else 20), 'midright'))
            else:
                anclas.append((titulo, x, 'midleft'))
        M.encabezados(screen, (R_LISTA.x, R_LISTA.y, R_LISTA.width, FILA_Y0 - R_LISTA.y), anclas,
                      CLAVES.index(orden_col), orden_desc)
        mi_nombre = getattr(mi, 'nombre', '')
        if not pases:
            M.vacio(screen, R_LISTA, 'dormido', "Ni un solo pase. El mercado está en la siesta.",
                    "Abre una ventana de pases y ficha a alguien.")
        for i, h in enumerate(pases[scroll:scroll + FILAS_VISIBLES]):
            y = FILA_Y0 + i * FILA_H
            franja = pygame.Rect(R_LISTA.x + 3, y, R_LISTA.width - 16, FILA_H)
            M.franja(screen, franja, i)
            entra, sale = h.get('a') == mi_nombre, h.get('de') == mi_nombre
            if entra or sale:       # los tuyos: marca negra si llega, roja si se va
                pygame.draw.rect(screen, M.TINTA if entra else M.ROJO, (franja.x, y, 8, FILA_H))
            m = int(h.get('monto', 0) or 0)
            yc = franja.centery
            fecha, detalle = texto_cuando(h)
            if detalle:                                           # fecha arriba, temporada y jornada debajo
                M.texto(screen, fecha, (COLUMNAS[0][1], yc - 11), 18, 'negrita', ancla='midleft', ancho=176)
                M.texto(screen, detalle, (COLUMNAS[0][1], yc + 12), 15, 'texto', M.GRIS, 'midleft', 176)
            else:
                M.texto(screen, fecha, (COLUMNAS[0][1], yc), 18, 'negrita', ancla='midleft')
            M.texto(screen, h.get('jugador', ''), (COLUMNAS[1][1], yc), 20, 'negrita', ancla='midleft', ancho=228)
            M.texto(screen, h.get('posicion', ''), (COLUMNAS[2][1], yc), 18, ancla='midleft')
            M.texto(screen, h.get('media', ''), (anclas[3][1], yc), 20, 'negrita', ancla='midright')
            for k, col, w in ((4, 'de', 250), (5, 'a', 210)):
                M.texto(screen, h.get(col, ''), (COLUMNAS[k][1], yc), 18,
                        'negrita' if h.get(col) == mi_nombre else 'texto', ancla='midleft', ancho=w)
            M.texto(screen, f"${m / 1_000_000:.1f}M" if m >= 1_000_000 else f"${m / 1000:.0f}K", (anclas[6][1], yc), 20,
                    'negrita', ancla='midright')
        M.deslizador(screen, (R_LISTA.right - 9, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), scroll, FILAS_VISIBLES, len(pases),
                     R_LISTA, lambda n: estado.__setitem__('hist_pases_scroll', n))
        return None
    except Exception as e:
        logger.error(f"Error en historial_pases_screen: {e}", exc_info=True)
        return 'league_screen'
