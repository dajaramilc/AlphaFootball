# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL LIBRO DE TU CARRERA
Las doce historias como una pila de libros, cada una con su color: se releen capítulo por capítulo con el final que te
tocó; las que faltan salen en sombra y como «???». Teclado: ↑ ↓ historia · ← → capítulo · Esc volver.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import historias as H
from alpha_football.ui import dos_tintas as D
from alpha_football.ui import historia_escenas as E
from alpha_football.ui import historia_piezas as Z
from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(20, 72, 376, 620)
R_HOJA = pygame.Rect(420, 72, 840, 616)
R_FOTO = pygame.Rect(420, 72, 410, 616)          # la viñeta, en columna; el texto va al lado
R_ANT = pygame.Rect(848, 636, 136, 40)
R_SIG = pygame.Rect(1110, 636, 136, 40)
ALTO_FILA = 51
CORRIDO = (6, 0, 12, 4, 0, 10, 2, 14, 6, 0, 8, 3)  # una pila de libros nunca queda derecha


def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x, R_LISTA.y + 4 + i * ALTO_FILA, R_LISTA.width, ALTO_FILA)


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

        hid = entradas[sel]['historia']['id']
        oculta = entradas[sel]['estado'] == 'oculta'
        Z.mesa(screen, hid, D.mezcla(Z.color(hid), (96, 98, 108), .7) if oculta else None)
        faltan = sum(1 for e in entradas if e['estado'] == 'oculta')
        Z.cabecera(screen, '' if oculta else hid, "El libro de tu carrera",
                   f"{faltan} historias por descubrir" if faltan else "Las viviste todas", mouse, len(entradas) - faltan, len(entradas))
        _lista(screen, entradas, sel, mouse)
        _hoja(screen, estado, entradas[sel], hojas, hoja, mouse)
        return None
    except Exception as e:
        logger.error(f"Error en libro_screen: {e}", exc_info=True)
        return estado.pop('libro_volver', 'league_screen')


def _lista(screen, entradas: list, sel: int, mouse) -> None:
    """La pila: cada historia es el lomo de un libro con su color; el elegido sale hacia la hoja."""
    for i, e in enumerate(entradas):
        c, hid, oculta = rect_fila(i), e['historia']['id'], e['estado'] == 'oculta'
        tono = D.mezcla(Z.color(hid), (112, 114, 122), .72) if oculta else Z.color(hid)
        elegida = i == sel
        r = pygame.Rect(c.x + (20 if elegida else CORRIDO[i % 12]), c.y + 1, c.width - (0 if elegida else 26), c.height - 3)
        pygame.draw.rect(screen, M.TINTA, r.move(5, 5))
        pygame.draw.rect(screen, tono, r)
        for x in (r.x + 60, r.right - 16):                    # los nervios del lomo
            pygame.draw.rect(screen, D.oscuro(tono, .35), (x, r.y, 6, r.height))
        pygame.draw.rect(screen, M.TINTA, r, 3)
        if elegida:
            pygame.draw.rect(screen, M.PAPEL, r.inflate(-6, -6), 3)
        elif c.collidepoint(mouse):
            pygame.draw.rect(screen, M.PAPEL, r.inflate(-6, -6), 1)
        Z.poner_emblema(screen, hid, (r.x + 33, r.centery), 44, oculta)
        letra, ancho = D.sobre(tono), r.width - 96
        if oculta:
            M.texto(screen, "???", (r.x + 78, r.centery + 1), 26, 'titulo', letra, 'midleft')
            continue
        sub = "En curso" if e['estado'] == 'curso' else e['registro']['textos']['titulo']
        M.texto(screen, e['historia']['titulo'], (r.x + 78, r.y + 15), 20, 'negrita', letra, 'midleft', ancho)
        M.texto(screen, sub, (r.x + 78, r.y + 33), 16, 'texto', letra, 'midleft', ancho)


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


def _tapa(screen, r, entrada: dict) -> None:
    """La portada: en sombra si no la has vivido; a color si acaba de empezar."""
    hid, oculta = entrada['historia']['id'], entrada['estado'] == 'oculta'
    tono = D.mezcla(Z.color(hid), (112, 114, 122), .72) if oculta else Z.color(hid)
    screen.blit(D.rayos(r.size, (r.width // 2, 250), tono, D.oscuro(tono, .14), 24), r)
    pygame.draw.rect(screen, M.TINTA, r, 4)
    pygame.draw.rect(screen, D.oscuro(tono, .4), r.inflate(-26, -26), 4)
    Z.poner_emblema(screen, hid, (r.centerx, r.y + 250), 300, oculta)
    banda = pygame.Rect(r.x, r.y + 432, r.width, 128)
    pygame.draw.rect(screen, M.TINTA, banda)
    M.texto(screen, "???" if oculta else entrada['historia']['titulo'], (r.centerx, banda.y + 48), 60, 'titulo', M.PAPEL, 'center', r.width - 60)
    M.texto(screen, "Todavía no la has vivido. Sigue dirigiendo y aparecerá." if oculta else "Acaba de empezar: todavía no has decidido nada.",
            (r.centerx, banda.y + 98), 21, 'texto', M.PAPEL, 'center', r.width - 60)


def _hoja(screen, estado: dict, entrada: dict, hojas: list, n: int, mouse) -> None:
    r, hid = R_HOJA, entrada['historia']['id']
    pygame.draw.rect(screen, M.TINTA, r.move(6, 7))
    if not hojas:
        _tapa(screen, r, entrada)
        return
    tono, letra = Z.color(hid), D.legible(Z.color(hid))
    for k in (8, 4):                                          # el canto de las hojas que hay debajo
        pygame.draw.rect(screen, M.PAPEL, (r.x, r.y + k, r.width + k, r.height - k // 2))
        pygame.draw.rect(screen, M.TINTA, (r.x, r.y + k, r.width + k, r.height - k // 2), 1)
    pygame.draw.rect(screen, M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 4)
    x, ancho = R_FOTO.right + 18, r.right - R_FOTO.right - 34
    h, reg = hojas[n], entrada['registro']
    E.poner(screen, estado, R_FOTO, h['escena'], h['quienes'], reg['elenco'], reg.get('club', ''), n, 4, color=tono)
    y = r.y + 16
    if 'fin' in h:
        rotulo, color = Z.TONOS.get(h['tono'], Z.TONOS['agridulce'])
        d = M.etiqueta(screen, rotulo, (x, y), 19, color)
        M.texto(screen, f"Temporada {h['temporada']}", (d.right + 12, d.centery), 18, 'negrita', M.GRIS, 'midleft', r.right - d.right - 30)
        _parrafos(screen, [(h['fin']['titulo'], 46, 'titulo', M.TINTA), (h['fin']['texto'], 24, 'texto', M.TINTA),
                           (f"En los periódicos: «{h['fin']['titular']}».", 19, 'texto', M.GRIS)],
                  x, y + 44, ancho, R_ANT.y - 130)
        Z.poner_emblema(screen, hid, (x + ancho // 2, R_ANT.y - 66), 112)
    else:
        M.texto(screen, f"Capítulo {h['numero']}", (x, y), 19, 'negrita', letra)
        M.texto(screen, h['titulo'], (x, y + 24), 34, 'titulo', ancho=ancho)
        pygame.draw.rect(screen, tono, (x, y + 64, ancho, 5))
        textos = [(f"{quien[:1].upper()}{quien[1:]}: {t}" if quien else t, 19, 'texto', M.TINTA) for quien, t in h['lineas']]
        textos += [(f"Decidiste: {h['eleccion']}", 22, 'negrita', letra), (h['resultado'], 20, 'negrita', M.TINTA)]
        _parrafos(screen, textos, x, y + 82, ancho, R_ANT.y - 8)
    if n > 0:
        M.boton(screen, R_ANT, "◀ Anterior", R_ANT.collidepoint(mouse))
    if n < len(hojas) - 1:
        M.boton(screen, R_SIG, "Siguiente ▶", R_SIG.collidepoint(mouse))
    M.texto(screen, f"{n + 1} de {len(hojas)}", ((R_ANT.right + R_SIG.x) // 2, R_ANT.centery), 19, 'negrita', M.GRIS,
            'center', R_SIG.x - R_ANT.right - 8)
