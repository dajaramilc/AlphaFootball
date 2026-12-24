# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ojeador (Pygame)
v2.7.0: en cada ventana de mercado el ojeador recomienda 3 fichajes que mejoran los
puestos más flojos de tu once y que puedes pagar.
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


def _rects_tarjetas(n: int) -> list:
    return [pygame.Rect(24 + i * 418, 120, 396, 576) for i in range(n)]


def _rects_fichar(n: int) -> list:
    return [pygame.Rect(r.x + 20, r.bottom - 68, r.width - 40, 48) for r in _rects_tarjetas(n)]


def _rects_favorito(n: int) -> list:
    """v0.4.27.0: botón AGREGAR A / QUITAR DE FAVORITOS de cada tarjeta (justo encima de FICHAR)."""
    return [pygame.Rect(r.x + 20, r.bottom - 128, r.width - 40, 44) for r in _rects_tarjetas(n)]


def _favorito(estado: dict, jugador) -> None:
    """v0.4.27.0: agrega o quita de favoritos (el mismo sistema del buscador; sin duplicar)."""
    from alpha_football.ui.ficha_jugador import alternar_favorito
    texto = alternar_favorito(estado, jugador)
    if texto:
        estado['ojeador_msg'] = (texto, pygame.time.get_ticks() + 3000, 'verde')


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _envolver(texto: str, ancho: int) -> list:
    palabras, lineas, actual = texto.split(), [], ""
    for p in palabras:
        prueba = (actual + " " + p).strip()
        if get_font('sm').size(prueba)[0] > ancho and actual:
            lineas.append(actual)
            actual = p
        else:
            actual = prueba
    return lineas + ([actual] if actual else [])


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    destino = _render(screen, estado)
    if destino is not None:
        estado.pop('_ojeador_recs', None)    # al volver a entrar se recalcula (pudo cambiar el mercado)
    return destino


def _render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        # recorrer las 16 ligas cada frame era caro: se calcula una vez al entrar a la pantalla
        # (se invalida sola si cambia la ventana, el presupuesto o la plantilla)
        clave_cache = (tuple(N._clave_ventana(estado)), int(mi.balance), len(mi.jugadores))
        cache = estado.get('_ojeador_recs')
        if not cache or cache[0] != clave_cache:
            cache = estado['_ojeador_recs'] = (clave_cache, N.recomendaciones_ojeador(estado))
        recs = cache[1]
        mouse_pos = pygame.mouse.get_pos()
        from alpha_football.ui.foco import traducir_eventos, marcar   # v4.2.0: teclado
        rects_foco = list(_rects_fichar(len(recs))) + [_volver()]
        foco, eventos = traducir_eventos(estado, 'foco_ojeador', rects_foco, list(pygame.event.get()))
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                return 'league_screen'
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_f:      # v0.4.27.0: F = favorito de la tarjeta con foco
                if foco < len(recs):
                    _favorito(estado, recs[foco][0])
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if _volver().collidepoint(ev.pos):
                    return 'league_screen'
                en_favorito = next((i for i, r in enumerate(_rects_favorito(len(recs))) if r.collidepoint(ev.pos)), None)
                if en_favorito is not None:
                    _favorito(estado, recs[en_favorito][0])
                    continue
                for (j, club, _et, precio, _m), r in zip(recs, _rects_fichar(len(recs))):
                    if r.collidepoint(ev.pos):
                        # v2.9.0: se negocia con el club y con el jugador.
                        return N.iniciar_negociacion(estado, j, club, 'fichaje', 'ojeador_screen')

        draw_gradient_bg(screen)
        liga = estado.get('liga')
        try:
            from alpha_football.market import ventana_mercado_abierta
            abierta = ventana_mercado_abierta(liga.jornada_actual, liga.num_jornadas, estado=estado)
        except Exception:
            abierta = True
        temporada, ventana = N._clave_ventana(estado)
        M.cabecera(screen, "Ojeador", mouse_pos,
                   f"Ventana de {ventana} de la T{temporada}  ·  Mercado "
                   f"{'abierto' if abierta else 'cerrado (puedes fichar igual)'}  ·  Presupuesto ${mi.balance / 1_000_000:.1f}M",
                   mi, _volver())
        M.texto(screen, "Refuerza los puestos más flojos de tu mejor once, sin reventar la caja. "
                        "F manda a favoritos al jugador con foco.", (24, 88), 19, 'texto', M.GRIS, 'midleft', 1232)

        if not recs:
            M.vacio(screen, (24, 120, 1232, 560), 'lupa', "El ojeador volvió con las manos vacías.",
                    "Nadie mejora tu once con esta plata: vende algo o espera la próxima ventana.")
        for (j, club, etiqueta, precio, motivo), caja, bf in zip(recs, _rects_tarjetas(len(recs)), _rects_fichar(len(recs))):
            M.vineta(screen, caja)
            M.titulo_bloque(screen, caja, f"{j.nombre} {j.apellido}", j.posicion, 44)
            x, ancho = caja.x + 18, caja.width - 36
            M.insignia(screen, club, (x + 16, caja.y + 76), 40)
            M.texto(screen, getattr(club, 'nombre', 'Agente libre'), (x + 40 if club else x, caja.y + 66), 21, 'negrita',
                    ancla='midleft', ancho=ancho - 40)
            M.texto(screen, f"{etiqueta}  ·  {j.edad} años", (x + 40 if club else x, caja.y + 90), 17, 'texto', M.GRIS,
                    'midleft', ancho - 40)
            y = caja.y + 114
            for k, (rotulo, valor) in enumerate((("MEDIA", j.overall), ("TECHO", getattr(j, 'potencial', 0) or '?'),
                                                 ("PRECIO", f"${precio / 1_000_000:.1f}M"))):
                c = pygame.Rect(x + k * 122, y, 116, 84)
                pygame.draw.rect(screen, M.TINTA if k == 0 else M.TONO, c)
                tinta = M.PAPEL if k == 0 else M.TINTA
                M.texto(screen, rotulo, (c.centerx, c.y + 16), 15, 'negrita', tinta, 'center')
                M.texto(screen, valor, (c.centerx, c.y + 52), 46 if k < 2 else 38, 'titulo', tinta, 'center', c.width - 8)
            y += 104
            M.texto(screen, "Por qué lo quiere el ojeador", (x, y), 19, 'negrita')
            pygame.draw.line(screen, M.TINTA, (x, y + 26), (x + ancho, y + 26), 2)
            M.parrafo(screen, motivo, (x, y + 36, ancho, _rects_favorito(1)[0].y - y - 44), 19)
            M.boton(screen, bf, "FICHAR", bf.collidepoint(mouse_pos), principal=caja.x == 24)
        from alpha_football.ui.ficha_jugador import dibujar_boton_favorito      # v0.4.27.0
        for (j, _c, _e, _p, _m), rf in zip(recs, _rects_favorito(len(recs))):
            dibujar_boton_favorito(screen, rf, estado, j, mouse_pos)

        marcar(screen, rects_foco[foco])
        msg = estado.get('ojeador_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (SCREEN_W // 2, 668), msg[2] == 'rojo')
        return None
    except Exception as e:
        logger.error(f"Error en ojeador_screen: {e}", exc_info=True)
        return 'league_screen'
