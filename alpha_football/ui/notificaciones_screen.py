# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Notificaciones (v0.4.10.0). OFICINA > NOTIFICACIONES (tecla M).
Portada del buzón: MENSAJES (jugadores y presidente) a la izquierda y CORREO (el club) a la
derecha, con los últimos 5 de cada lado. Clic/Enter abre la lista completa de ese canal
(correo_screen filtrada). Teclado: ← → panel, ↑ ↓ elegir, Enter abrir, Esc volver.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
import logging
from typing import Optional
import pygame

try:
    from alpha_football.ui.theme import SCREEN_W, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
except Exception:
    SCREEN_W = 1280
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect)
    def draw_button(screen, rect, text, hover): return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

from alpha_football import correo as C

logger = logging.getLogger(__name__)

R_MENSAJES = pygame.Rect(24, 64, 610, 632)
R_CORREO = pygame.Rect(646, 64, 610, 632)
PANELES = (('mensaje', "Mensajes", R_MENSAJES), ('correo', "Correo del club", R_CORREO))
N_PREVIA = 5
ALTO_ITEM = 104


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def rect_item(panel: int, i: int) -> pygame.Rect:
    r = PANELES[panel][2]
    return pygame.Rect(r.x + 10, r.y + 48 + i * ALTO_ITEM, r.width - 20, ALTO_ITEM - 4)


def rect_todos(panel: int) -> pygame.Rect:
    r = PANELES[panel][2]
    return pygame.Rect(r.x + 10, r.bottom - 58, 220, 46)


def ultimos(estado: dict, canal: str) -> list:
    return C.de_canal(estado, canal)[:N_PREVIA]


def abrir(estado: dict, canal: str, msg: Optional[dict] = None) -> str:
    """Abre la lista completa del canal, con `msg` seleccionado (o el más reciente)."""
    lista = C.de_canal(estado, canal)
    estado.pop('correo_volver_id', None)
    estado['nav_seguir'] = 'correo'          # el foco entra en el mensaje elegido
    estado['correo_canal'] = canal
    estado['correo_sel'] = next((i for i, m in enumerate(lista) if m is msg), 0)
    return 'correo_screen'


def _pendiente(m: dict) -> bool:
    ev = m.get('evento')
    return bool(ev) and ev.get('resuelto') is None


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        foco = list(estado.get('notif_foco') or [0, 0])
        listas = [ultimos(estado, c) for c, _t, _r in PANELES]
        mouse_pos = pygame.mouse.get_pos()
        click = None
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    foco[0] = 0 if ev.key == pygame.K_LEFT else 1
                elif ev.key == pygame.K_DOWN:
                    foco[1] += 1
                elif ev.key == pygame.K_UP:
                    foco[1] -= 1
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    lista = listas[foco[0]]
                    estado['notif_foco'] = foco
                    return abrir(estado, PANELES[foco[0]][0], lista[max(0, min(foco[1], len(lista) - 1))] if lista else None)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
        foco[1] = max(0, min(foco[1], len(listas[foco[0]]) - 1))
        estado['notif_foco'] = foco
        if click:
            if _volver().collidepoint(click):
                return 'league_screen'
            for p, (canal, _t, _r) in enumerate(PANELES):
                if rect_todos(p).collidepoint(click):
                    return abrir(estado, canal)
                for i, m in enumerate(listas[p]):
                    if rect_item(p, i).collidepoint(click):
                        estado['notif_foco'] = [p, i]
                        return abrir(estado, canal, m)

        draw_gradient_bg(screen)
        M.cabecera(screen, "Notificaciones", mouse_pos, f"{C.no_leidos(estado)} sin leer",
                   estado.get('mi_equipo'), _volver())
        for p, (canal, titulo, r) in enumerate(PANELES):
            M.vineta(screen, r)
            k = C.no_leidos(estado, canal)
            M.titulo_bloque(screen, r, titulo, f"{k} sin leer" if k else "Al día", 40)
            if not listas[p]:
                M.vacio(screen, (r.x, r.y + 40, r.width, r.height - 110), 'sobre',
                        "Nadie te escribe. Ni el presidente." if canal == 'mensaje' else "El buzón está pelado.",
                        "Juega o avanza el día y ya llegarán.")
            for i, m in enumerate(listas[p]):
                ri = rect_item(p, i)
                elegida = foco == [p, i]
                navegacion.registrar(ri, principal=elegida, al_enfocar=lambda p=p, i=i: estado.__setitem__('notif_foco', [p, i]))
                color, sec = M.franja(screen, ri, i, elegida, ri.collidepoint(mouse_pos))
                x, ancho = ri.x + 18, ri.width - 30
                if not m.get('leido'):
                    pygame.draw.circle(screen, M.ROJO, (ri.x + 8 + 4, ri.y + 45), 5)
                    x, ancho = x + 8, ancho - 8
                cab = f"{C.REMITENTES.get(m['remitente'], m['remitente'])}  ·  {C.texto_fecha(m)}"   # v0.4.14.1
                if _pendiente(m):
                    d = M.etiqueta(screen, "DECIDE", (ri.right - 8, ri.y + 8), 14, M.ROJO, 'topright')
                    M.texto(screen, cab, (x, ri.y + 18), 16, 'texto', sec, 'midleft', d.x - x - 8)
                else:
                    M.texto(screen, cab, (x, ri.y + 18), 16, 'texto', sec, 'midleft', ancho)
                M.texto(screen, m['asunto'], (x, ri.y + 46), 22, 'negrita', color, 'midleft', ancho)
                previa = " ".join(C.sin_marcas(m.get('cuerpo', '')).split())    # v0.4.27.0: sin las marcas de negrita
                M.texto(screen, previa, (x, ri.y + 74), 17, 'texto', sec, 'midleft', ancho, 17)
            draw_button(screen, rect_todos(p), "VER TODOS", rect_todos(p).collidepoint(mouse_pos))
        return None
    except Exception as e:
        logger.error(f"Error en notificaciones_screen: {e}", exc_info=True)
        return 'league_screen'
