# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ojeador (Pygame)
v2.7.0: en cada ventana de mercado el ojeador recomienda 3 fichajes que mejoran los
puestos más flojos de tu once y que puedes pagar.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, mercado_comun as MC, navegacion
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
from alpha_football.posiciones import texto_puestos  # noqa: E402

logger = logging.getLogger(__name__)


def _rects_tarjetas(n: int) -> list:
    return [pygame.Rect(24 + i * 418, MC.Y_CONTENIDO, 396, 592) for i in range(n)]


def _rects_fichar(n: int) -> list:
    return [pygame.Rect(r.x + 20, r.bottom - 60, r.width - 40, 48) for r in _rects_tarjetas(n)]


def _rects_favorito(n: int) -> list:
    """v0.4.27.0: botón AGREGAR A / QUITAR DE FAVORITOS de cada tarjeta (justo encima de FICHAR)."""
    return [pygame.Rect(r.x + 20, r.bottom - 112, r.width - 40, 42) for r in _rects_tarjetas(n)]


def _favorito(estado: dict, jugador) -> None:
    """v0.4.27.0: agrega o quita de favoritos (el mismo sistema del buscador; sin duplicar)."""
    from alpha_football.ui.ficha_jugador import alternar_favorito
    texto = alternar_favorito(estado, jugador)
    if texto:
        estado['ojeador_msg'] = (texto, pygame.time.get_ticks() + 3000, 'verde')


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def riesgos(estado: dict, j, precio: int, club=None) -> list:
    """[(qué, nivel, detalle)] para decidir: edad, precio contra tu caja y contrato. Solo informa."""
    mi = estado.get('mi_equipo')
    caja = max(1, int(getattr(mi, 'balance', 0) or 0))
    pct = round(precio * 100 / caja)
    edad = "Alto" if j.edad >= 32 else "Medio" if j.edad >= 29 else "Bajo"
    plata = "Alto" if pct > 60 else "Medio" if pct > 30 else "Bajo"
    r = [("Edad", edad, f"{j.edad} años" + (", ya cruje" if edad == "Alto" else "")),
         ("Precio", plata, f"se lleva el {pct}% de tu caja")]
    try:
        from alpha_football.voluntad import opinion
        op = opinion(estado, j, club)
        r.append(("Ganas", "Alto" if not op['quiere'] or op['exigencia'] >= 1.5 else
                  "Medio" if op['exigencia'] > 1.05 else "Bajo", op['texto'][0].lower() + op['texto'][1:]))
    except Exception as e:
        logger.error(f"No se pudo saber si quiere venir: {e}")
    anios = int(getattr(j, 'contrato_anios', 0) or 0)
    try:
        sueldo = f"pide {MC.M_dinero(N.salario_pedido(j, 'fichaje', 2.0))} al año"
    except Exception as e:
        logger.error(f"No se pudo calcular el sueldo que pide: {e}")
        sueldo = "sueldo por negociar"
    r.append(("Contrato", "Bajo" if anios == 1 else "Medio", (f"le queda {anios} año{'s' if anios != 1 else ''}, "
                                                              if anios else "") + sueldo))
    return r


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    destino = _render(screen, estado)
    if destino is not None:
        estado.pop('_ojeador_recs', None)    # al volver a entrar se recalcula (pudo cambiar el mercado)
    return destino


def _riesgos(estado: dict, j, precio: int, club=None) -> list:
    """Los riesgos de cada informe, calculados una vez."""
    clave = (id(j), precio, int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0))
    cache = estado.setdefault('_ojeador_riesgos', {})
    if clave not in cache:
        if len(cache) > 12:
            cache.clear()
        cache[clave] = riesgos(estado, j, precio, club)
    return cache[clave]


def _render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        # recorrer las 16 ligas cada frame era caro: se calcula una vez al entrar a la pantalla
        # (se invalida sola si cambia la ventana, el presupuesto o la plantilla)
        eventos = list(pygame.event.get())
        destino, eventos = MC.atender(estado, 'ojeador_screen', eventos)   # antes del foco propio: Tab es de pestañas
        if destino:
            return destino
        clave_cache = (tuple(N._clave_ventana(estado)), int(mi.balance), len(mi.jugadores))
        cache = estado.get('_ojeador_recs')
        if not cache or cache[0] != clave_cache:
            cache = estado['_ojeador_recs'] = (clave_cache, N.recomendaciones_ojeador(estado))
        recs = cache[1]
        mouse_pos = pygame.mouse.get_pos()
        from alpha_football.ui.foco import traducir_eventos, marcar   # v4.2.0: teclado
        rects_foco = list(_rects_fichar(len(recs))) + [_volver()]
        foco, eventos = traducir_eventos(estado, 'foco_ojeador', rects_foco, eventos)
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
        MC.cabecera(screen, estado, 'ojeador_screen', mouse_pos, _volver())

        if not recs:
            vacio = pygame.Rect(24, MC.Y_CONTENIDO, 1232, 592)
            M.vineta(screen, vacio, con_trama=True)
            M.vacio(screen, vacio, 'lupa', "El ojeador volvió con las manos vacías.",
                    "Nadie mejora tu once con esta plata: vende algo o espera la próxima ventana.")
        informes = zip(recs, _rects_tarjetas(len(recs)), _rects_fichar(len(recs)))
        for n, ((j, club, etiqueta, precio, motivo), caja, bf) in enumerate(informes):
            M.vineta(screen, caja)
            M.titulo_bloque(screen, caja, f"{j.nombre} {j.apellido}", f"Informe {n + 1}", 40)
            x, ancho = caja.x + 16, caja.width - 32
            foto = pygame.Rect(x, caja.y + 48, 132, 134)
            MC.figura(screen, foto, estado, j, club)
            x1, w1 = foto.right + 14, caja.right - 16 - foto.right - 14
            M.insignia(screen, club, (x1 + 18, foto.y + 26), 44)
            M.texto(screen, getattr(club, 'nombre', 'Agente libre'), (x1, foto.y + 60), 20, 'negrita',
                    ancla='midleft', ancho=w1)
            M.texto(screen, etiqueta, (x1, foto.y + 82), 16, 'texto', M.GRIS, 'midleft', w1)
            M.texto(screen, f"{texto_puestos(j)}, {j.edad} años", (x1, foto.y + 104), 18, ancla='midleft', ancho=w1)
            M.texto(screen, getattr(j, 'nacionalidad', '') or "", (x1, foto.y + 126), 16, 'texto', M.GRIS,
                    'midleft', w1)
            y = foto.bottom + 8
            for k, (rotulo, valor) in enumerate((("MEDIA", j.overall), ("TECHO", getattr(j, 'potencial', 0) or '?'),
                                                 ("PRECIO", MC.M_dinero(precio)))):
                c = pygame.Rect(x + k * 123, y, 117, 62)
                pygame.draw.rect(screen, M.TINTA if k == 0 else M.TONO, c)
                tinta = M.PAPEL if k == 0 else M.TINTA
                M.texto(screen, rotulo, (c.centerx, c.y + 13), 14, 'negrita', tinta, 'center')
                M.texto(screen, valor, (c.centerx, c.y + 40), 34, 'titulo', tinta, 'center', c.width - 8)
            y += 80
            M.texto(screen, "Por qué encaja", (x, y), 26, 'titulo', ancla='midleft')
            pygame.draw.line(screen, M.TINTA, (x, y + 16), (x + ancho, y + 16), 2)
            M.texto(screen, MC.comparacion(estado, j)[0], (x, y + 36), 20, 'negrita', ancla='midleft', ancho=ancho)
            M.parrafo(screen, motivo, (x, y + 49, ancho, 40), 16, color=M.GRIS)
            y += 98
            M.texto(screen, "Riesgo", (x, y), 26, 'titulo', ancla='midleft')
            pygame.draw.line(screen, M.TINTA, (x, y + 16), (x + ancho, y + 16), 2)
            for k, (que, nivel, detalle) in enumerate(_riesgos(estado, j, precio, club)):
                yf = y + 30 + k * 21
                M.texto(screen, que, (x, yf), 16, 'negrita', ancla='midleft')
                marca = pygame.Rect(x + 74, yf - 9, 62, 19)
                pygame.draw.rect(screen, M.TINTA if nivel == "Alto" else M.TONO, marca)
                M.texto(screen, nivel, marca.center, 15, 'negrita', M.PAPEL if nivel == "Alto" else M.TINTA, 'center')
                M.texto(screen, detalle, (marca.right + 10, yf), 16, ancla='midleft', ancho=x + ancho - marca.right - 10)
            M.boton(screen, bf, "FICHAR", bf.collidepoint(mouse_pos), principal=n == 0)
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
