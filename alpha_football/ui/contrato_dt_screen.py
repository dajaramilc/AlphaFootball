# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Contrato del DT (Pygame)
v3.2.0: firma estilo FIFA al llegar a un club ('alta'), oferta de renovación ('renovacion')
y consulta del contrato vigente ('ver', tarjeta MI CONTRATO en OFICINA).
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

from alpha_football import carrera_dt as CD
from alpha_football import directiva as D

logger = logging.getLogger(__name__)

R_RECHAZAR = pygame.Rect(24, 628, 360, 52)
R_VOLVER = pygame.Rect(M.R_VOLVER)


def _rects(n: int) -> list:
    return [pygame.Rect(24 + i * 418, 176, 396, 430) for i in range(n)]


def modo(estado: dict) -> str:
    """'alta' / 'renovacion' / 'ver' (sin modo explícito: renovación si hay una oferta vigente)."""
    m = estado.get('contrato_modo')
    if m in ('alta', 'renovacion', 'ver'):
        return m
    r = (estado.get('datos_carrera') or {}).get('renovacion_dt') or {}
    if r.get('estado') == 'ofrecida' and r.get('temporada') == int(estado.get('temporada', 1) or 1):
        return 'renovacion'
    return 'ver'


def _m(v) -> str:
    return f"${int(v) / 1_000_000:.2f}M"


def _salir(estado: dict, m: str, firmo: bool = False) -> str:
    estado.pop('contrato_modo', None)
    estado.pop('contrato_sel', None)
    if estado.pop('renovacion_tardia', None):
        # renovación elegida en la pantalla de FIN DE CONTRATO
        if not firmo:
            return 'despido_screen'              # no firmó: vuelve a ver las ofertas
        estado.pop('despido_pendiente', None)
        (estado.get('datos_carrera') or {}).pop('despido_pendiente', None)
        return 'promo_releg_screen' if estado.get('promo_releg_data') else 'league_screen'
    if m == 'alta' and estado.get('promo_releg_data'):
        return 'promo_releg_screen'
    return 'league_screen'


def _rechazar(estado: dict) -> None:
    """Rechazar la renovación. En FIN DE CONTRATO además desaparece la tarjeta RENOVAR."""
    if estado.get('renovacion_tardia'):
        pend = estado.get('despido_pendiente') or {}
        pend['renovable'] = False
        guardado = (estado.get('datos_carrera') or {}).get('despido_pendiente')
        if isinstance(guardado, dict):
            guardado['renovable'] = False
        return
    CD.rechazar_renovacion(estado)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        m = modo(estado)
        ofertas = CD.ofertas_contrato(estado, mi, renovacion=(m == 'renovacion')) if m != 'ver' else []
        sel = max(0, min(int(estado.get('contrato_sel', 1) or 0), max(0, len(ofertas) - 1)))
        rects = _rects(len(ofertas))
        mouse_pos = pygame.mouse.get_pos()
        elegido = None
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_LEFT:
                    sel = max(0, sel - 1)
                elif ev.key == pygame.K_RIGHT:
                    sel = min(max(0, len(ofertas) - 1), sel + 1)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and ofertas:
                    elegido = sel
                elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE) and m != 'alta':
                    return _salir(estado, m)
                elif ev.key == pygame.K_r and m == 'renovacion':   # v4.2.0: R = RECHAZAR
                    _rechazar(estado)
                    return _salir(estado, m)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for i, r in enumerate(rects):
                    if r.collidepoint(ev.pos):
                        elegido = i
                if m == 'renovacion' and R_RECHAZAR.collidepoint(ev.pos):
                    _rechazar(estado)
                    return _salir(estado, m)
                if m != 'alta' and R_VOLVER.collidepoint(ev.pos):
                    return _salir(estado, m)
        estado['contrato_sel'] = sel
        if elegido is not None:
            CD.firmar(estado, mi, ofertas[elegido], renovacion=(m == 'renovacion'))
            return _salir(estado, m, firmo=True)

        draw_gradient_bg(screen)
        titulo = {'alta': "Contrato de DT", 'renovacion': "Renovación", 'ver': "Mi contrato"}[m]
        M.cabecera(screen, titulo, mouse_pos,
                   f"{getattr(estado.get('liga'), 'nombre', '')}  ·  Calificación de DT {D.calif_dt(estado)}", mi,
                   R_VOLVER if m != 'alta' else None)
        if m == 'ver':
            c = CD.contrato(estado) or {}
            ren = (estado.get('datos_carrera') or {}).get('renovacion_dt') or {}
            ficha = pygame.Rect(24, 76, 600, 620)
            M.vineta(screen, ficha)
            M.titulo_bloque(screen, ficha, mi.nombre, "Tu contrato", 44)
            M.insignia(screen, mi, (ficha.x + 66, ficha.y + 116), 110)
            M.texto(screen, "Sueldo anual", (ficha.x + 144, ficha.y + 84), 20, 'texto', M.GRIS, 'midleft')
            M.texto(screen, _m(c.get('sueldo', 0)), (ficha.x + 144, ficha.y + 134), 76, 'titulo', ancla='midleft',
                    ancho=420)
            filas = [("Temporadas", f"{c.get('desde', '?')} a {c.get('hasta', '?')}"),
                     ("Patrimonio personal", _m(CD.patrimonio(estado))),
                     ("Renovación", str(ren.get('estado', 'sin novedades')).capitalize())]
            for i, (t, v) in enumerate(filas):
                r_f = pygame.Rect(ficha.x + 3, ficha.y + 200 + i * 56, ficha.width - 6, 56)
                M.franja(screen, r_f, i + 1)
                M.texto(screen, t, (r_f.x + 20, r_f.centery), 22, ancla='midleft')
                M.texto(screen, v, (r_f.right - 20, r_f.centery), 26, 'negrita', ancla='midright', ancho=320)
            hist = pygame.Rect(636, 76, 620, 620)
            M.vineta(screen, hist)
            M.titulo_bloque(screen, hist, "Clubes dirigidos", "", 44)
            clubes = (estado.get('datos_carrera') or {}).get('clubes_dirigidos') or []
            if not clubes:
                M.vacio(screen, (hist.x, hist.y + 44, hist.width, hist.height - 44), 'balon',
                        "Fiel como pocos: solo has tenido este club.", "Acepta una oferta de banquillo y aparecerá aquí.")
            for i, cd in enumerate(clubes[-10:]):
                r_f = pygame.Rect(hist.x + 3, hist.y + 44 + i * 52, hist.width - 6, 52)
                M.franja(screen, r_f, i)
                M.texto(screen, f"T{cd.get('temporada')}", (r_f.x + 18, r_f.centery), 26, 'titulo', ancla='midleft')
                M.texto(screen, f"{cd.get('de')} → {cd.get('a')}", (r_f.x + 80, r_f.centery), 21, 'negrita',
                        ancla='midleft', ancho=r_f.width - 100)
            return None
        M.texto(screen, "Elige tu contrato: ← → y Enter, o clic.", (24, 100), 24, 'negrita', ancla='midleft')
        M.texto(screen, "Más años, más estabilidad; menos años, más sueldo. La firma no se deshace.", (24, 134), 19,
                'texto', M.GRIS, 'midleft')
        for i, (of, r) in enumerate(zip(ofertas, rects)):
            activo = i == sel or r.collidepoint(mouse_pos)
            M.vineta(screen, r)
            M.titulo_bloque(screen, r, "Más estabilidad" if of['anios'] == 3 else "Más sueldo" if of['anios'] == 1
                            else "Equilibrado", "", 40)
            if activo:
                pygame.draw.rect(screen, M.ROJO, r, 6)
            M.texto(screen, f"{of['anios']} AÑO{'S' if of['anios'] > 1 else ''}", (r.centerx, r.y + 110), 92, 'titulo',
                    ancla='center')
            pygame.draw.line(screen, M.TINTA, (r.x + 24, r.y + 176), (r.right - 24, r.y + 176), 2)
            M.texto(screen, "Sueldo anual", (r.centerx, r.y + 202), 20, 'texto', M.GRIS, 'center')
            M.texto(screen, _m(of['sueldo']), (r.centerx, r.y + 248), 56, 'titulo', ancla='center')
            M.texto(screen, f"Total del contrato {_m(of['sueldo'] * of['anios'])}", (r.centerx, r.y + 300), 20, 'negrita',
                    ancla='center')
            M.boton(screen, pygame.Rect(r.x + 20, r.bottom - 68, r.width - 40, 48), "FIRMAR", activo and i != sel,
                    principal=i == sel)
        if m == 'renovacion':
            draw_button(screen, R_RECHAZAR, "RECHAZAR (ver otras ofertas)" if estado.get('renovacion_tardia')
                        else "RECHAZAR (me voy al final)", R_RECHAZAR.collidepoint(mouse_pos))
        return None
    except Exception as e:
        logger.error(f"Error en contrato_dt_screen: {e}", exc_info=True)
        return 'league_screen'
