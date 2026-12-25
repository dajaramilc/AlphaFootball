# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL LIBRO DE TU CARRERA
Las historias vividas, para releerlas capítulo por capítulo con el final que te tocó; las que faltan salen como
«???». Teclado: ↑ ↓ historia · ← → capítulo · Esc volver.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import historias as H
from alpha_football.ui import historia_escenas as E
from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(20, 62, 366, 628)
R_HOJA = pygame.Rect(398, 62, 862, 628)
R_FOTO = pygame.Rect(398, 62, 420, 628)          # la viñeta, en columna; el texto va al lado
R_ANT = pygame.Rect(834, 642, 140, 40)
R_SIG = pygame.Rect(1104, 642, 140, 40)
ALTO_FILA = 46


def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + 4, R_LISTA.y + 42 + i * ALTO_FILA, R_LISTA.width - 8, ALTO_FILA - 2)


def paginas(estado: dict, entrada: dict) -> list:
    """Las hojas de una historia: un capítulo por decisión tomada y, si acabó, el final."""
    reg = entrada['registro']
    if reg is None:
        return []
    hojas = [dict(p, numero=i + 1) for i, p in enumerate(reg['log'])]
    if entrada['estado'] == 'terminada':
        ult = hojas[-1] if hojas else {'escena': 'centro', 'quienes': []}
        hojas.append({'fin': reg['textos'], 'tono': reg['tono'], 'escena': ult['escena'], 'quienes': ult['quienes'],
                      'temporada': reg['temporada']})
    return hojas


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()
    try:
        if not estado.get('mi_equipo'):
            return 'menu'
        H.revisar(estado)
        entradas = H.libro(estado)
        sel = max(0, min(len(entradas) - 1, int(estado.get('libro_sel', 0) or 0)))
        hoja = int(estado.get('libro_hoja', 0) or 0)
        mouse = pygame.mouse.get_pos()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            k = ev.key if ev.type == pygame.KEYDOWN else None
            if k == pygame.K_ESCAPE or (clic and M.R_VOLVER.collidepoint(clic)):
                return estado.pop('libro_volver', 'league_screen')
            if k in (pygame.K_UP, pygame.K_DOWN):
                sel, hoja = (sel + (-1 if k == pygame.K_UP else 1)) % len(entradas), 0
            elif k == pygame.K_LEFT or (clic and R_ANT.collidepoint(clic)):
                hoja -= 1
            elif k in (pygame.K_RIGHT, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) or (clic and R_SIG.collidepoint(clic)):
                hoja += 1
            elif clic:
                for i in range(len(entradas)):
                    if rect_fila(i).collidepoint(clic):
                        sel, hoja = i, 0
        hojas = paginas(estado, entradas[sel])
        hoja = max(0, min(len(hojas) - 1, hoja))
        estado['libro_sel'], estado['libro_hoja'] = sel, hoja

        M.papel(screen)
        faltan = sum(1 for e in entradas if e['estado'] == 'oculta')
        M.cabecera(screen, "El libro de tu carrera", mouse,
                   f"{faltan} historias por descubrir" if faltan else "Las viviste todas")
        _lista(screen, entradas, sel, mouse)
        _hoja(screen, estado, entradas[sel], hojas, hoja, mouse)
        return None
    except Exception as e:
        logger.error(f"Error en libro_screen: {e}", exc_info=True)
        return estado.pop('libro_volver', 'league_screen')


def _lista(screen, entradas: list, sel: int, mouse) -> None:
    r = M.vineta(screen, R_LISTA)
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 38))
    M.texto(screen, "Historias", (r.x + 14, r.y + 20), 28, 'titulo', M.PAPEL, 'midleft')
    for i, e in enumerate(entradas):
        c = rect_fila(i)
        letra, suave = M.franja(screen, c, i, i == sel, c.collidepoint(mouse))[:2]
        oculta = e['estado'] == 'oculta'
        titulo = "???" if oculta else e['historia']['titulo']
        M.texto(screen, titulo, (c.x + 12, c.y + (22 if oculta else 13)), 19, 'negrita', suave if oculta else letra,
                'midleft', c.width - 24)
        if not oculta:
            sub = "En curso" if e['estado'] == 'curso' else e['registro']['textos']['titulo']
            M.texto(screen, sub, (c.x + 12, c.y + 32), 15, 'texto', suave, 'midleft', c.width - 24)


def _parrafos(screen, textos: list, x: int, y: int, ancho: int, fondo_y: int) -> None:
    """[(texto, px, estilo, color)] uno bajo otro; si no caben, la letra baja hasta 14."""
    for bajar in range(0, 8):
        piezas = [(M.lineas(t, ancho, max(14, px - bajar), est), max(14, px - bajar), est, col) for t, px, est, col in textos]
        if sum(len(p) * (px + 4) + 6 for p, px, _e, _c in piezas) <= fondo_y - y:
            break
    for partes, px, estilo, color in piezas:
        for ln in partes:
            if y + px > fondo_y:
                return
            M.texto(screen, ln, (x, y), px, estilo, color, ancho=ancho)
            y += px + 4
        y += 6


def _hoja(screen, estado: dict, entrada: dict, hojas: list, n: int, mouse) -> None:
    r = M.vineta(screen, R_HOJA)
    x, ancho = R_FOTO.right + 18, R_HOJA.right - R_FOTO.right - 34
    if not hojas:
        ancho = r.width - 40
        oculta = entrada['estado'] == 'oculta'
        M.texto(screen, "???" if oculta else entrada['historia']['titulo'], (r.centerx, r.y + 220), 60, 'titulo',
                ancla='center', ancho=ancho)
        M.texto(screen, "Todavía no la has vivido. Sigue dirigiendo y aparecerá." if oculta
                else "Acaba de empezar: todavía no has decidido nada.", (r.centerx, r.y + 290), 22, ancla='center',
                ancho=ancho)
        return
    h, reg = hojas[n], entrada['registro']
    E.poner(screen, estado, R_FOTO, h['escena'], h['quienes'], reg['elenco'], reg.get('club', ''), n)
    y = r.y + 16
    if 'fin' in h:
        M.texto(screen, f"FINAL · temporada {h['temporada']}", (x, y), 18, 'negrita', M.ROJO)
        _parrafos(screen, [(h['fin']['titulo'], 46, 'titulo', M.TINTA), (h['fin']['texto'], 24, 'texto', M.TINTA),
                           (f"En los periódicos: «{h['fin']['titular']}».", 19, 'texto', M.GRIS)],
                  x, y + 34, ancho, R_ANT.y - 8)
    else:
        M.texto(screen, f"Capítulo {h['numero']}", (x, y), 18, 'negrita', M.ROJO)
        M.texto(screen, h['titulo'], (x, y + 24), 34, 'titulo', ancho=ancho)
        textos = [(f"{quien}: {t}" if quien else t, 17, 'texto', M.TINTA) for quien, t in h['lineas']]
        textos += [(f"Decidiste: {h['eleccion']}", 19, 'negrita', M.ROJO), (h['resultado'], 18, 'negrita', M.TINTA)]
        _parrafos(screen, textos, x, y + 70, ancho, R_ANT.y - 8)
    if n > 0:
        M.boton(screen, R_ANT, "◀ Anterior", R_ANT.collidepoint(mouse))
    if n < len(hojas) - 1:
        M.boton(screen, R_SIG, "Siguiente ▶", R_SIG.collidepoint(mouse))
    M.texto(screen, f"Hoja {n + 1} de {len(hojas)}", ((R_ANT.right + R_SIG.x) // 2, R_ANT.centery), 18, 'negrita', M.GRIS,
            'center', R_SIG.x - R_ANT.right - 8)
