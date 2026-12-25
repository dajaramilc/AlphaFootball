# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de la Carrera del DT (Pygame)
Muestra las estadísticas globales del DT (títulos, goles, temporadas)
y un historial detallado por temporada con récords y fallbacks resilientes.
Implementa una barra lateral consistente con league_screen y previene bugs de clics.
"""

import sys
import os
from alpha_football.ui import rueda
import logging

# Configuración del logger para seguimiento de eventos y errores
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
logger = logging.getLogger(__name__)

# Intentar importar pygame de manera segura
try:
    import pygame
except ImportError as error_pygame:
    logger.critical(f"Error crítico al importar pygame en career_screen: {error_pygame}. La UI no podrá renderizarse.")
    raise error_pygame

# Importación resiliente del tema visual
try:
    from alpha_football.ui.theme import (
        SCREEN_W,
        SCREEN_H,
        COLORS,
        get_font,
        draw_gradient_bg,
        draw_panel,
        draw_button,
        draw_text
    )
except Exception as error_import_theme:
    logger.warning(f"Advertencia: No se pudo importar alpha_football.ui.theme ({error_import_theme}). Usando fallback local.")
    
    # Fallback local para garantizar la continuidad del sistema si falla el tema
    SCREEN_W = 1280
    SCREEN_H = 720
    COLORS = {
        'bg': (10, 14, 26),
        'verde': (0, 255, 136),
        'dorado': (255, 215, 0),
        'rojo': (255, 68, 68),
        'azul': (0, 191, 255),
        'blanco': (255, 255, 255),
        'panel': (20, 26, 46)
    }
    
    def get_font(size):
        try:
            if size == 'sm': return pygame.font.SysFont("Arial", 16)
            elif size == 'md': return pygame.font.SysFont("Arial", 20)
            elif size == 'lg': return pygame.font.SysFont("Arial", 28)
            elif size == 'xl': return pygame.font.SysFont("Arial", 42)
        except Exception as e_font:
            logger.error(f"Fallo en get_font local: {e_font}")
        return pygame.font.Font(None, 24)
        
    def draw_gradient_bg(screen):
        try:
            screen.fill((10, 14, 26))
        except Exception as e_bg:
            logger.error(f"Error en draw_gradient_bg local: {e_bg}")
        
    def draw_panel(screen, rect):
        try:
            pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
            pygame.draw.rect(screen, (0, 191, 255), rect, width=1, border_radius=8)
        except Exception:
            try:
                pygame.draw.rect(screen, (20, 26, 46), rect)
            except Exception as e_panel:
                logger.error(f"Error al dibujar panel local: {e_panel}")
        
    def draw_button(screen, rect, text, hover):
        try:
            color_bg = (0, 191, 255) if hover else (20, 26, 46)
            color_fg = (10, 14, 26) if hover else (255, 255, 255)
            pygame.draw.rect(screen, color_bg, rect, border_radius=5)
            pygame.draw.rect(screen, (255, 255, 255), rect, width=1, border_radius=5)
            
            font = get_font('md')
            txt_surf = font.render(text, True, color_fg)
            txt_rect = txt_surf.get_rect(center=rect.center)
            screen.blit(txt_surf, txt_rect)
        except Exception as error_local_btn:
            logger.error(f"Error en draw_button fallback local: {error_local_btn}")
        return rect
        
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True):
        try:
            rgb_color = COLORS.get(color, (255, 255, 255))
            font = get_font(size)
            if shadow:
                shadow_surf = font.render(text, True, (0, 0, 0))
                screen.blit(shadow_surf, (pos[0] + 1, pos[1] + 1))
            txt_surf = font.render(text, True, rgb_color)
            screen.blit(txt_surf, pos)
        except Exception as error_local_txt:
            logger.error(f"Error en draw_text fallback local: {error_local_txt}")

def draw_pitch_lines(screen: pygame.Surface) -> None:
    """Se conserva por las llamadas viejas: en papel no hay marcas de cancha de fondo."""


from alpha_football.ui import manga as M, navegacion   # noqa: E402
from alpha_football import copas_nacionales as NAC   # noqa: E402


def draw_styled_button(screen: pygame.Surface, rect: pygame.Rect, text: str, hover: bool, accent_color: tuple[int, int, int] | str, enabled: bool = True) -> pygame.Rect:
    """
    Dibuja un botón interactivo de acuerdo con la nueva identidad de colores.
    Soporta botones deshabilitados/bloqueados y colores de acento dinámicos.
    """
    try:
        button_rect = pygame.Rect(rect)
        navegacion.registrar(button_rect, text)
        
        # Conversión del color de acento si viene como Hex string o tipo diferente
        real_accent = accent_color
        if isinstance(accent_color, str) and accent_color.startswith('#'):
            try:
                real_accent = (int(accent_color[1:3], 16), int(accent_color[3:5], 16), int(accent_color[5:7], 16))
            except Exception:
                real_accent = COLORS['azul'] # Fallback azul celeste
        
        # Obtener los colores básicos RGB
        color_panel = COLORS.get('panel', (20, 26, 46))
        color_azul = COLORS.get('azul', (0, 191, 255))
        color_blanco = COLORS.get('blanco', (255, 255, 255))

        if not enabled:
            # Color gris oscuro apagado para botones deshabilitados o bloqueados
            bg_color = COLORS['pista']
            border_color = COLORS['pista']
            text_color = COLORS['azul']
        elif hover:
            # Estilo hover activo con el color de acento asignado al botón
            bg_color = COLORS['sel']
            border_color = real_accent
            text_color = real_accent
        else:
            # Estilo normal inactivo
            bg_color = color_panel
            border_color = color_azul
            text_color = color_blanco
            
        # Dibujar fondo y borde con esquinas redondeadas
        try:
            pygame.draw.rect(screen, bg_color, button_rect)
            pygame.draw.rect(screen, border_color, button_rect, width=2)
        except TypeError:
            pygame.draw.rect(screen, bg_color, button_rect)
            pygame.draw.rect(screen, border_color, button_rect, width=2)
            
        # Dibujar texto del botón centrado
        try:
            font = get_font('md')
            text_surf = font.render(text, True, text_color)
            text_rect = text_surf.get_rect(center=button_rect.center)
            screen.blit(text_surf, text_rect)
        except Exception as error_texto:
            logger.error(f"Error renderizando texto de botón '{text}': {error_texto}")
            
        return button_rect
    except Exception as error_btn:
        logger.error(f"Error general en draw_styled_button: {error_btn}. Utilizando dibujo plano de emergencia.")
        try:
            pygame.draw.rect(screen, COLORS['pista'], rect)
        except Exception:
            pass
        return rect

def _norm_str(s) -> str:
    """Normaliza string removiendo acentos para comparaciones robustas."""
    return (
        str(s).lower()
        .replace('á', 'a').replace('é', 'e').replace('í', 'i')
        .replace('ó', 'o').replace('ú', 'u').replace('ñ', 'n')
    )


def _resumen_historial(historial: list) -> dict:
    """Totales de la carrera a partir del historial por temporada."""
    # v4.7.0: temporadas únicas (cambiar de club a mitad no suma otra)
    tot = {'temporadas': len({h.get('temporada') for h in historial}), 'ligas': 0, 'copas': 0, 'pts': 0, 'gf': 0, 'gc': 0,
           'mejor_pts': 0, 'mejor_temp': '-'}
    for h in historial:
        try:
            if h.get('pos', 99) == 1:
                tot['ligas'] += 1
            lib = _norm_str(h.get('libertadores', ''))
            if 'campeon' in lib and 'sub' not in lib:
                tot['copas'] += 1
            tot['pts'] += h.get('pts', 0)
            tot['gf'] += h.get('gf', 0)
            tot['gc'] += h.get('gc', 0)
            if h.get('pts', 0) > tot['mejor_pts']:
                tot['mejor_pts'] = h.get('pts', 0)
                tot['mejor_temp'] = f"T{h.get('temporada', 1)}"
        except Exception as e_calc:
            logger.error(f"Error procesando registro de historial de carrera: {e_calc}")
    return tot


# v3.9.0: rects expuestos (ayuda H). Las cajas terminan en y=696 (antes 700: pisaban la barra de atajos).
R_VOLVER = pygame.Rect(M.R_VOLVER)
R_TOTALES = pygame.Rect(24, 64, 372, 310)
R_BALON_ORO = pygame.Rect(24, 386, 372, 310)
R_TEMPORADAS = pygame.Rect(408, 64, SCREEN_W - 432, 632)
# v0.4.23.0: logros del DT (overlay; botón a la izquierda de VOLVER, tecla L)
R_LIBRO = pygame.Rect(700, 14, 128, 36)        # el libro de tus historias (tecla B)
R_RIVALES = pygame.Rect(836, 14, 128, 36)
R_LOGROS = pygame.Rect(972, 14, 128, 36)
R_PANEL_LOGROS = pygame.Rect(240, 100, 800, 540)
FILAS_LOGROS = 8
ALTO_FILA_LOGRO = 52
_GRIS_LOGRO = COLORS['azul']
_velo_logros = None


def filas_logros(estado: dict) -> list:
    """Las filas del overlay: los logros obtenidos (el más reciente arriba) y después los pendientes."""
    from alpha_football import logros
    return logros.para_overlay(estado)


def rect_fila_logro(i: int) -> pygame.Rect:
    return pygame.Rect(R_PANEL_LOGROS.x + 16, R_PANEL_LOGROS.y + 62 + i * ALTO_FILA_LOGRO,
                       R_PANEL_LOGROS.w - 32, ALTO_FILA_LOGRO - 4)


def _manejar_logros(estado: dict, event) -> None:
    """Con el overlay abierto consume todos los eventos: Esc, Retroceso, Enter, L o un clic fuera lo cierran."""
    maximo = max(0, len(filas_logros(estado)) - FILAS_LOGROS)
    paso = 0
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if not R_PANEL_LOGROS.collidepoint(event.pos):
            estado['career_logros'] = False
    elif event.type == pygame.MOUSEWHEEL:
        paso = -event.y
    elif event.type == pygame.KEYDOWN:
        if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_l):
            estado['career_logros'] = False
        elif event.key == pygame.K_UP:
            paso = -1
        elif event.key == pygame.K_DOWN:
            paso = 1
    if paso:
        estado['career_logros_scroll'] = max(0, min(maximo, int(estado.get('career_logros_scroll', 0) or 0) + paso))


def _dibujar_logros(screen: pygame.Surface, estado: dict) -> None:
    """El panel de logros sobre toda la pantalla: ✓ dorado con "T3 · J12" los obtenidos, atenuados los pendientes."""
    global _velo_logros
    filas = filas_logros(estado)
    scroll = max(0, min(max(0, len(filas) - FILAS_LOGROS), int(estado.get('career_logros_scroll', 0) or 0)))
    estado['career_logros_scroll'] = scroll
    if _velo_logros is None or _velo_logros.get_size() != (SCREEN_W, SCREEN_H):
        _velo_logros = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        _velo_logros.fill((0, 0, 0, 170))
    screen.blit(_velo_logros, (0, 0))
    M.vineta(screen, R_PANEL_LOGROS)
    obtenidos = sum(1 for f in filas if f['obtenido'])
    M.titulo_bloque(screen, R_PANEL_LOGROS, "Logros del DT", f"{obtenidos} de {len(filas)}", 52)
    M.deslizador(screen, (R_PANEL_LOGROS.right - 12, rect_fila_logro(0).y, 6, FILAS_LOGROS * ALTO_FILA_LOGRO - 4), scroll,
                 FILAS_LOGROS, len(filas), R_PANEL_LOGROS, lambda n: estado.__setitem__('career_logros_scroll', n))
    dorado = COLORS.get('dorado', (255, 215, 0))
    for k, f in enumerate(filas[scroll:scroll + FILAS_LOGROS]):
        r = rect_fila_logro(k)
        pygame.draw.rect(screen, COLORS['sel'] if f['obtenido'] else COLORS['caja'], r)
        if f['obtenido']:
            pygame.draw.rect(screen, dorado, r, width=1)
            pygame.draw.lines(screen, dorado, False, [(r.x + 14, r.centery), (r.x + 22, r.centery + 8),
                                                      (r.x + 36, r.centery - 8)], 4)
            draw_text(screen, f['titulo'], (r.x + 52, r.y), size='md', color='dorado', shadow=False)
            draw_text(screen, f['descripcion'], (r.x + 52, r.y + 26), size='sm', color='blanco', shadow=False)
            cuando = f"T{f['temporada']} · J{f['jornada']}"
            draw_text(screen, cuando, (r.right - 14 - get_font('sm').size(cuando)[0], r.y + 14), size='sm',
                      color='azul', shadow=False)
        else:
            pygame.draw.circle(screen, _GRIS_LOGRO, (r.x + 25, r.centery), 9, 2)
            screen.blit(get_font('md').render(f['titulo'], True, _GRIS_LOGRO), (r.x + 52, r.y))
            screen.blit(get_font('sm').render(f['descripcion'], True, _GRIS_LOGRO), (r.x + 52, r.y + 26))
    draw_text(screen, "↑ ↓ o rueda: desplazar · Esc o clic fuera: cerrar",
              (R_PANEL_LOGROS.x + 18, R_PANEL_LOGROS.bottom - 34), size='sm', color='azul', shadow=False)


def palmares(estado: dict) -> list:
    """v0.4.17.0: [(título, los 3 últimos ganadores, del más nuevo al más viejo)] de los dos premios."""
    dc = estado.get('datos_carrera') or {}
    return [(titulo, list(reversed(list(dc.get(clave) or [])[-3:])))
            for titulo, clave in (("BALÓN DE ORO", 'balon_oro'), ("SUDAMERICANO DEL AÑO", 'sudamericano'))]


def render(screen: pygame.Surface, estado: dict) -> str | None:
    """
    Pantalla de Historial de Carrera del DT.
    v2.3.6: solo el historial (sin el menú lateral viejo, que ahora vive en la barra
    superior de la liga): totales, temporada por temporada y palmarés del Balón de Oro.
    VOLVER / Esc regresa a la liga. Rueda o flechas para desplazar las temporadas.
    """
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')
        historial = [h for h in (estado.get('historial') or []) if isinstance(h, dict)]
        if not liga or not mi_equipo:
            logger.error("No hay liga o equipo cargado en el estado de carrera.")
            return "menu"

        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        scroll_delta = 0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if estado.get('career_logros'):       # v0.4.23.0: el overlay de logros consume todo
                _manejar_logros(estado, event)
                continue
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.MOUSEWHEEL:
                scroll_delta -= event.y
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN):
                    estado.pop('career_scroll_offset', None)
                    return "volver"
                if event.key == pygame.K_r:
                    return 'rivales_screen'
                if event.key == pygame.K_b:
                    estado['libro_volver'] = 'career_screen'
                    return 'libro_screen'
                if event.key == pygame.K_UP:
                    scroll_delta -= 1
                elif event.key == pygame.K_DOWN:
                    scroll_delta += 1
                elif event.key == pygame.K_l:
                    estado['career_logros'], estado['career_logros_scroll'] = True, 0

        draw_gradient_bg(screen)
        btn_volver = R_VOLVER
        M.cabecera(screen, "Carrera", mouse_pos,
                   f"{estado.get('dt_nombre', 'Míster')} con {mi_equipo.nombre}  ·  "
                   f"Temporada {estado.get('temporada', 1)}", mi_equipo, btn_volver, R_LIBRO.x - 12)
        M.boton(screen, R_LIBRO, "LIBRO (B)", R_LIBRO.collidepoint(mouse_pos))
        if click_pos and R_LIBRO.collidepoint(click_pos):
            estado['libro_volver'] = 'career_screen'
            return 'libro_screen'
        M.boton(screen, R_RIVALES, "RIVALES (R)", R_RIVALES.collidepoint(mouse_pos))
        if click_pos and R_RIVALES.collidepoint(click_pos):
            return 'rivales_screen'
        M.boton(screen, R_LOGROS, "LOGROS (L)", R_LOGROS.collidepoint(mouse_pos))

        # --- Totales ---
        tot = _resumen_historial(historial)
        dg = tot['gf'] - tot['gc']
        caja_tot = R_TOTALES
        M.vineta(screen, caja_tot)
        M.titulo_bloque(screen, caja_tot, "Totales", "", 40)
        filas_tot = [
            ("Temporadas", str(tot['temporadas']), False),
            ("Ligas ganadas", str(tot['ligas']), False),
            ("Copas internacionales", str(tot['copas']), False),
            ("Copas nacionales", str(len(NAC.titulos(estado))), False),
            ("Puntos totales", str(tot['pts']), False),
            ("Goles (GF-GC)", f"{tot['gf']}-{tot['gc']} ({'+' if dg > 0 else ''}{dg})", dg < 0),
            ("Récord de puntos", f"{tot['mejor_pts']} ({tot['mejor_temp']})", False),
        ]
        for i, (k, v, malo) in enumerate(filas_tot):
            r_f = pygame.Rect(caja_tot.x + 3, caja_tot.y + 40 + i * 38, caja_tot.width - 6, 38)
            M.franja(screen, r_f, i)
            M.texto(screen, k, (r_f.x + 16, r_f.centery), 19, ancla='midleft', ancho=200)
            M.texto(screen, v, (r_f.right - 16, r_f.centery), 26, 'negrita', M.ROJO if malo else M.TINTA, 'midright', 150)

        # --- Premios (v0.4.17.0: Balón de Oro en octubre y Sudamericano del Año en enero) ---
        caja_bo = R_BALON_ORO
        M.vineta(screen, caja_bo)
        for k, (titulo, ganadores) in enumerate(palmares(estado)):
            y0 = caja_bo.y + k * 155
            M.titulo_bloque(screen, (caja_bo.x, y0, caja_bo.width, 34), titulo.capitalize(), "", 34)
            if not ganadores:
                M.texto(screen, "Se entrega en octubre." if k == 0 else "Se entrega en enero.",
                        (caja_bo.centerx, y0 + 90), 20, 'negrita', M.GRIS, 'center')
            for i, b in enumerate(ganadores):
                g = b.get('ganador') or {}
                yy = y0 + 36 + i * 39
                es_mio = g.get('equipo') == mi_equipo.nombre
                if es_mio:
                    pygame.draw.rect(screen, M.TINTA, (caja_bo.x + 3, yy, 8, 37))
                M.texto(screen, f"T{b.get('temporada', '?')}  {g.get('nombre', '?')}", (caja_bo.x + 18, yy + 11), 18,
                        'negrita' if es_mio else 'texto', ancla='midleft', ancho=caja_bo.width - 30)
                M.texto(screen, f"{g.get('equipo', '?')} · {g.get('goles', 0)} G · {g.get('nota', 0):.1f}",
                        (caja_bo.x + 40, yy + 29), 15, 'texto', M.GRIS, 'midleft', caja_bo.width - 52, 14)

        # --- Temporada por temporada ---
        caja_h = R_TEMPORADAS
        M.vineta(screen, caja_h)
        M.titulo_bloque(screen, caja_h, "Temporada por temporada", "", 40)
        cols = [("Temp", 18, 'midleft'), ("Equipo", 72, 'midleft'), ("Pos.", 330, 'midright'), ("PTS", 390, 'midright'),
                ("GF-GC", 468, 'midright'), ("Campeón de liga", 488, 'midleft'), ("Copa internac.", 680, 'midleft')]
        M.encabezados(screen, (caja_h.x, caja_h.y + 40, caja_h.width, 30),
                      [(t, caja_h.x + dx, a) for t, dx, a in cols])

        visibles = 13
        max_scroll = max(0, len(historial) - visibles)
        scroll = max(0, min(max_scroll, int(estado.get('career_scroll_offset', 0) or 0) + scroll_delta))
        estado['career_scroll_offset'] = scroll
        if not historial:
            M.vacio(screen, (caja_h.x, caja_h.y + 70, caja_h.width, caja_h.height - 70), 'copa',
                    "La vitrina está criando polvo.", "Termina tu primera temporada y aparecerá aquí.")
        for i, h in enumerate(historial[scroll:scroll + visibles]):
            try:
                fila = pygame.Rect(caja_h.x + 3, caja_h.y + 70 + i * 41, caja_h.width - 6, 41)
                M.franja(screen, fila, i)
                yc = fila.centery
                pos = h.get('pos', h.get('posicion', '?'))
                lib = str(h.get('libertadores', '-') or '-')
                if pos == 1:
                    pygame.draw.rect(screen, M.TINTA, (fila.x, fila.y, 8, fila.height))
                valores = [f"T{h.get('temporada', '?')}", h.get('equipo', mi_equipo.nombre), f"{pos}º",
                           h.get('pts', h.get('puntos', 0)), f"{h.get('gf', 0)}-{h.get('gc', 0)}",
                           h.get('campeon_liga', '-'), lib]
                for (t, dx, a), v, w in zip(cols, valores, (48, 200, 44, 50, 70, 180, 150)):
                    M.texto(screen, v, (caja_h.x + dx, yc), 19, 'negrita' if t in ('Pos.', 'PTS') or pos == 1 else 'texto',
                            M.TINTA, a, w, 14)
            except Exception as e_row:
                logger.error(f"Error al dibujar fila de historial: {e_row}")
        M.deslizador(screen, (caja_h.right - 8, caja_h.y + 70, 5, visibles * 41), scroll, visibles, len(historial),
                     caja_h, lambda n: estado.__setitem__('career_scroll_offset', n))
        if max_scroll:
            M.texto(screen, f"Flechas / rueda: {scroll + 1}-{min(len(historial), scroll + visibles)} de {len(historial)}",
                    (caja_h.right - 16, caja_h.bottom - 16), 16, 'texto', M.GRIS, 'midright')

        if click_pos and btn_volver.collidepoint(click_pos):
            estado.pop('career_scroll_offset', None)
            return "volver"
        if click_pos and R_LOGROS.collidepoint(click_pos):
            estado['career_logros'], estado['career_logros_scroll'] = True, 0
        if estado.get('career_logros'):
            rueda.bloquear()
            _dibujar_logros(screen, estado)
    except Exception as general_error:
        logger.error(f"Error en career_screen: {general_error}", exc_info=True)
        return "volver"
    return None
