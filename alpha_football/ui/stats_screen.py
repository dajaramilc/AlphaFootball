# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Estadísticas / Tablas de la temporada (Pygame).

Tablas accesibles desde el hub de carrera:
  - Goleadores (goles)
  - Asistencias (asistencias)
  - Vallas invictas (porterías a cero)
  - Mejores calificaciones (promedio de nota, con mínimo de partidos)
Agrega sobre todos los jugadores de la liga del usuario.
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

logger = logging.getLogger(__name__)

# (clave de pestaña, etiqueta, atributo, encabezado de la métrica, filtro_min_partidos)
TABS = [
    ("goles", "GOLEADORES", "goles", "GOL", 0),
    ("asist", "ASISTENCIAS", "asistencias", "ASI", 0),
    ("vallas", "VALLAS INVICTAS", "porterias_cero", "VI", 0),
    ("notas", "MEJORES NOTAS", "promedio_nota", "NOTA", 1),
]


# v3.9.0: rects expuestos (ayuda H)
R_ALCANCE_LIGA = pygame.Rect(804, 64, 220, 38)
R_ALCANCE_MI = pygame.Rect(1036, 64, 220, 38)
R_TABLA = pygame.Rect(24, 114, 1232, 582)
R_VOLVER = pygame.Rect(M.R_VOLVER)
FILA_STATS = 41
FILAS_STATS = 13


def rect_tab(i: int) -> pygame.Rect:
    """v3.9.0: pestaña i (GOLEADORES, ASISTENCIAS, VALLAS, NOTAS)."""
    return pygame.Rect(24 + i * 188, 64, 180, 38)


def _jugadores_con_club(estado: dict) -> list:
    """Lista de (jugador, club_corto) de todos los equipos de la liga del usuario."""
    out = []
    liga = estado.get('liga')
    if not liga:
        return out
    for eq in getattr(liga, 'equipos', []):
        club = getattr(eq, 'corto', None) or getattr(eq, 'nombre', '?')
        for j in getattr(eq, 'jugadores', []):
            out.append((j, club))
    return out


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        estado.setdefault('stats_tab', 'goles')
        estado.setdefault('stats_scope', 'liga')  # 'liga' (predomina) o 'mi_equipo'
        # v2.3.3: foco de teclado. 0..len(TABS)-1 = pestanas; -2 = volver; -1 = liga/mi
        estado.setdefault('stats_kbd_focus', 0)

        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        key_events = []
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                estado['stats_scroll'] = int(estado.get('stats_scroll', 0) or 0) + (
                    FILAS_STATS if event.key == pygame.K_PAGEDOWN else -FILAS_STATS)
            if event.type == pygame.QUIT:
                return "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                key_events.append(event)

        draw_gradient_bg(screen)
        M.cabecera(screen, "Estadísticas", mouse_pos, f"Temporada {estado.get('temporada', 1)}",
                   estado.get('mi_equipo'), R_VOLVER)

        # Alcance: TODA LA LIGA (por defecto) / MI EQUIPO
        # v2.3.3: visualizacion del foco por teclado en scope
        _stats_kbd = int(estado.get('stats_kbd_focus', 0))
        for r, clave, txt, foco_k in ((R_ALCANCE_LIGA, 'liga', 'TODA LA LIGA', -1),
                                      (R_ALCANCE_MI, 'mi_equipo', 'MI EQUIPO', -2)):
            if click_pos and r.collidepoint(click_pos):
                estado['stats_scope'] = clave
            M.boton(screen, r, txt, r.collidepoint(mouse_pos), marcado=estado['stats_scope'] == clave, registrar=False)
            if _stats_kbd == foco_k:
                pygame.draw.rect(screen, M.ROJO, r.inflate(6, 6), 3)

        # Pestañas
        tab_rects = {}
        for idx_t, (clave, etiqueta, _attr, _h, _m) in enumerate(TABS):
            r = rect_tab(idx_t)
            tab_rects[clave] = r
            M.boton(screen, r, etiqueta, r.collidepoint(mouse_pos), marcado=estado['stats_tab'] == clave, px=19,
                    registrar=False)
            if _stats_kbd == idx_t:
                pygame.draw.rect(screen, M.ROJO, r.inflate(6, 6), 3)

        # Configuración de la pestaña activa
        cfg = next((t for t in TABS if t[0] == estado['stats_tab']), TABS[0])
        _clave, etiqueta, attr, header_metric, min_pj = cfg

        jugadores = _jugadores_con_club(estado)
        # Filtro de alcance: solo mi equipo si así se eligió.
        if estado['stats_scope'] == 'mi_equipo':
            mi = estado.get('mi_equipo')
            plantilla = getattr(mi, 'jugadores', []) if mi else []
            jugadores = [(j, c) for (j, c) in jugadores if j in plantilla]
        def _val(j, a):
            if a == 'goles':
                return getattr(j, 'goles_liga', getattr(j, 'goles', 0))
            return getattr(j, a, 0)
        if min_pj > 0:
            jugadores = [(j, c) for (j, c) in jugadores if getattr(j, 'partidos_jugados', 0) >= min_pj]
        jugadores = [(j, c) for (j, c) in jugadores if float(_val(j, attr)) > 0]
        jugadores.sort(key=lambda t: float(_val(t[0], attr)), reverse=True)

        # Tabla
        panel = R_TABLA
        M.vineta(screen, panel)
        M.encabezados(screen, (panel.x, panel.y, panel.width, 40),
                      [("#", panel.x + 46, 'midright'), ("Jugador", panel.x + 70, 'midleft'),
                       ("Club", panel.x + 560, 'midleft'), ("Pos", panel.x + 800, 'midleft'),
                       ("PJ", panel.x + 940, 'midright'), (header_metric, panel.right - 30, 'midright')])
        if not jugadores:
            M.vacio(screen, panel, 'balon', "Aquí no ha marcado ni el viento.", "Juega partidos para llenar las tablas.")
        mio = getattr(estado.get('mi_equipo'), 'jugadores', []) or []
        clave_vista = (estado['stats_tab'], estado['stats_scope'])
        if estado.get('stats_vista') != clave_vista:          # otra tabla: vuelve arriba
            estado['stats_vista'], estado['stats_scroll'] = clave_vista, 0
        desde = max(0, min(int(estado.get('stats_scroll', 0) or 0), len(jugadores) - FILAS_STATS))
        estado['stats_scroll'] = desde
        for i, (j, club) in enumerate(jugadores[desde:desde + FILAS_STATS], desde + 1):
            val = _val(j, attr)
            val_txt = f"{val:.2f}" if attr == 'promedio_nota' else str(int(val))
            fila = pygame.Rect(panel.x + 3, panel.y + 40 + (i - 1 - desde) * FILA_STATS, panel.width - 6, FILA_STATS)
            propio = j in mio
            color, sec = M.franja(screen, fila, i - 1 - desde, i == 1)
            if propio and i > 1:                      # los tuyos, marcados en tinta
                pygame.draw.rect(screen, M.TINTA, (fila.x, fila.y, 8, fila.height))
            yc = fila.centery
            M.texto(screen, i, (panel.x + 46, yc), 26, 'titulo', color, 'midright')
            M.texto(screen, j.nombre_completo, (panel.x + 70, yc), 22, 'negrita', color, 'midleft', 470)
            M.texto(screen, club, (panel.x + 560, yc), 19, 'negrita' if propio else 'texto', color, 'midleft', 220)
            M.texto(screen, j.posicion, (panel.x + 800, yc), 19, 'texto', color, 'midleft')
            M.texto(screen, getattr(j, 'partidos_jugados', 0), (panel.x + 940, yc), 19, 'texto', color, 'midright')
            M.texto(screen, val_txt, (panel.right - 30, yc), 32, 'titulo', color, 'midright')
        M.deslizador(screen, (panel.right - 12, panel.y + 40, 6, FILAS_STATS * FILA_STATS), desde, FILAS_STATS,
                     len(jugadores), panel, lambda n: estado.__setitem__('stats_scroll', n))

        btn_volver = R_VOLVER
        # v2.3.3: foco en volver = -3
        if _stats_kbd == -3:
            pygame.draw.rect(screen, M.ROJO, btn_volver.inflate(6, 6), 3)

        # v2.3.3: navegacion por teclado. Focos:
        #   0..len(TABS)-1 -> pestanas
        #   -1 = TODA LA LIGA, -2 = MI EQUIPO, -3 = VOLVER
        # ↑↓ entre pestanas, ← → entre los 2 botones de scope y volver, Enter aplica
        try:
            for ev in key_events:
                if ev.key in (pygame.K_LEFT, pygame.K_UP):
                    if _stats_kbd >= 0:
                        estado['stats_kbd_focus'] = (max(-3, _stats_kbd - 1))
                    elif _stats_kbd == -1:
                        estado['stats_kbd_focus'] = -2
                    elif _stats_kbd == -2:
                        estado['stats_kbd_focus'] = -3
                    elif _stats_kbd == -3:
                        estado['stats_kbd_focus'] = len(TABS) - 1
                elif ev.key in (pygame.K_RIGHT, pygame.K_DOWN):
                    if _stats_kbd >= 0:
                        if _stats_kbd == len(TABS) - 1:
                            estado['stats_kbd_focus'] = -3
                        else:
                            estado['stats_kbd_focus'] = _stats_kbd + 1
                    elif _stats_kbd == -1:
                        estado['stats_kbd_focus'] = 0
                    elif _stats_kbd == -2:
                        estado['stats_kbd_focus'] = -1
                    elif _stats_kbd == -3:
                        estado['stats_kbd_focus'] = -2
                elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if _stats_kbd >= 0:
                        estado['stats_tab'] = TABS[_stats_kbd][0]
                    elif _stats_kbd == -1:
                        estado['stats_scope'] = 'liga'
                    elif _stats_kbd == -2:
                        estado['stats_scope'] = 'mi_equipo'
                    elif _stats_kbd == -3:
                        return "league_screen"
                elif ev.key == pygame.K_ESCAPE:
                    return "league_screen"
                elif ev.key == pygame.K_l:
                    estado['stats_scope'] = 'liga'
                    estado['stats_kbd_focus'] = -1
                elif ev.key == pygame.K_t:
                    estado['stats_scope'] = 'mi_equipo'
                    estado['stats_kbd_focus'] = -2
        except Exception as e_kbd_stats:
            logger.error(f"Error en teclado de stats_screen: {e_kbd_stats}")

        if click_pos:
            for clave, r in tab_rects.items():
                if r.collidepoint(click_pos):
                    estado['stats_tab'] = clave
            if btn_volver.collidepoint(click_pos):
                return "league_screen"
        return None
    except Exception as e:
        logger.error(f"Error en stats_screen: {e}")
        return "league_screen"
