# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Cantera (Pygame)
v4.8.0: juveniles del club aparte de la plantilla. Lista a la izquierda, ficha a la derecha;
SUBIR lo pasa al primer equipo con contrato y LIBERAR (con confirmación) lo saca de la cantera.
"""
from __future__ import annotations

from alpha_football.ui import rueda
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

from alpha_football import cantera as K
from alpha_football.posiciones import texto_puestos  # noqa: E402

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(24, 108, 748, 588)       # termina en y=696 (barra de atajos)
R_FICHA = pygame.Rect(784, 64, 472, 520)
FILA_Y0, FILA_H = 142, 30
FILAS_VISIBLES = (R_LISTA.bottom - 4 - FILA_Y0) // FILA_H
COLUMNAS = [("POS", 40), ("JUGADOR", 110), ("EDAD", 520), ("MED", 590), ("POT", 660), ("", 690)]


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER),
            'subir': pygame.Rect(784, 596, 228, 48), 'liberar': pygame.Rect(1028, 596, 228, 48)}


def _rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + 3, FILA_Y0 + i * FILA_H, R_LISTA.width - 6, FILA_H)


def ordenar(jugadores: list) -> list:
    """De mayor a menor media; a igual media, el de más potencial."""
    return sorted(jugadores, key=lambda j: (-j.overall, -int(getattr(j, 'potencial', 0) or 0), j.id))


def _salir(estado: dict) -> str:
    estado.pop('cantera_msg', None)
    estado.pop('cantera_confirma', None)
    return 'league_screen'


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        jugadores = ordenar(K.cantera(estado))
        sel = int(estado.get('cantera_sel', 0) or 0)
        confirma = estado.get('cantera_confirma')
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        accion = None
        ini = rueda.seguir(estado, 'cantera_ini', sel, FILAS_VISIBLES, len(jugadores))
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if rects['volver'].collidepoint(ev.pos):
                    return _salir(estado)
                if rects['subir'].collidepoint(ev.pos):
                    accion = 'subir'
                elif rects['liberar'].collidepoint(ev.pos):
                    accion = 'liberar'
                else:
                    for i in range(min(FILAS_VISIBLES, len(jugadores) - ini)):
                        if _rect_fila(i).collidepoint(ev.pos):
                            sel, confirma = ini + i, None
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    if confirma is None:
                        return _salir(estado)
                    confirma = None
                    estado.pop('cantera_msg', None)
                elif ev.key == pygame.K_UP:
                    sel, confirma = sel - 1, None
                elif ev.key == pygame.K_DOWN:
                    sel, confirma = sel + 1, None
                elif ev.key == pygame.K_s:
                    accion = 'subir'
                elif ev.key == pygame.K_l or (ev.key == pygame.K_RETURN and confirma is not None):
                    accion = 'liberar'

        sel = max(0, min(sel, len(jugadores) - 1))
        if accion and jugadores:
            j = jugadores[sel]
            if accion == 'subir':
                _ok, estado['cantera_msg'] = K.subir(estado, j.id)
                confirma = None
            elif confirma == j.id:
                K.liberar(estado, j.id)
                estado['cantera_msg'] = f"{j.nombre_completo} deja la cantera."
                confirma = None
            else:
                confirma = j.id
                estado['cantera_msg'] = (f"¿Liberar a {j.nombre_completo}? Pulsa LIBERAR otra vez (o Enter) "
                                         "para confirmar · ESC cancela.")
            jugadores = ordenar(K.cantera(estado))
            sel = max(0, min(sel, len(jugadores) - 1))
        estado['cantera_sel'], estado['cantera_confirma'] = sel, confirma

        draw_gradient_bg(screen)
        M.cabecera(screen, "Cantera", mouse_pos,
                   f"{len(jugadores)} canteranos  ·  Próximo informe: {K.proximo_informe(estado)}",
                   estado.get('mi_equipo'), rects['volver'])
        M.texto(screen, estado.get('cantera_msg') or "Los chicos del club. SUBIR los manda al primer equipo con contrato.",
                (24, 84), 19, 'negrita' if estado.get('cantera_msg') else 'texto',
                M.ROJO if confirma is not None else M.TINTA if estado.get('cantera_msg') else M.GRIS, 'midleft',
                R_LISTA.width, 14)

        M.vineta(screen, R_LISTA)
        M.encabezados(screen, (R_LISTA.x, R_LISTA.y, R_LISTA.width, FILA_Y0 - R_LISTA.y),
                      [("POS", 40, 'midleft'), ("JUGADOR", 110, 'midleft'), ("EDAD", 540, 'midright'),
                       ("MED", 610, 'midright'), ("POT", 680, 'midright')])
        if not jugadores:
            M.vacio(screen, R_LISTA, 'balon', "La cantera está seca. Ni un pibe con pelota.",
                    "Llegarán con el próximo informe.")
        ini = rueda.seguir(estado, 'cantera_ini', sel, FILAS_VISIBLES, len(jugadores))
        for i, j in enumerate(jugadores[ini:ini + FILAS_VISIBLES], ini):
            fila = _rect_fila(i - ini)
            navegacion.fila(fila, 'cantera', i, sel, len(jugadores))
            color, _sec = M.franja(screen, fila, i, i == sel, fila.collidepoint(mouse_pos))
            joya = getattr(j, 'joya', False)
            yc, peso = fila.centery, 'negrita' if joya else 'texto'
            M.texto(screen, texto_puestos(j), (40, yc), 18, peso, color, 'midleft', 64)
            M.texto(screen, j.nombre_completo, (110, yc), 19, peso, color, 'midleft', 360)
            M.texto(screen, j.edad, (540, yc), 19, peso, color, 'midright')
            M.texto(screen, j.overall, (610, yc), 20, 'negrita', color, 'midright')
            M.texto(screen, getattr(j, 'potencial', 0) or '?', (680, yc), 20, 'negrita', color, 'midright')
            if joya:
                M.etiqueta(screen, "JOYA", (R_LISTA.right - 18, yc), 14, M.ROJO, 'midright')
        M.deslizador(screen, (R_LISTA.right - 9, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), ini, FILAS_VISIBLES,
                     len(jugadores), R_LISTA, lambda n: estado.__setitem__('cantera_ini', n))

        if jugadores:
            from alpha_football.ui.ficha_jugador import dibujar_ficha
            dibujar_ficha(screen, R_FICHA, jugadores[sel], "Cantera", None, estado.get('mi_equipo'))
            M.boton(screen, rects['subir'], "SUBIR (S)", rects['subir'].collidepoint(mouse_pos),
                    principal=confirma is None)
            M.boton(screen, rects['liberar'], "CONFIRMAR" if confirma is not None else "LIBERAR (L)",
                    rects['liberar'].collidepoint(mouse_pos), principal=confirma is not None)
            if confirma is not None:
                navegacion.registrar(rects['liberar'], forzar=True, principal=True)
        else:
            M.vineta(screen, R_FICHA)
            M.vacio(screen, R_FICHA, 'dormido', "Sin ficha que mirar.")
        return None
    except Exception as e:
        logger.error(f"Error en cantera_screen: {e}", exc_info=True)
        return 'league_screen'
