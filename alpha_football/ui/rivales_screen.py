# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — TUS RIVALES. OFICINA > HISTORIAL DE CARRERA > RIVALES.
A la izquierda todos los clubes con tu historial contra cada uno (clásicos y enemigos primero); a la derecha, el elegido.
Teclado: ↑ ↓ RePág AvPág club · Esc volver. Los datos salen de rivalidades.py.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import crecimiento as CR, rivalidades as RV
from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(20, 64, 760, 642)
R_FICHA = pygame.Rect(794, 64, 466, 642)
ALTO_CAB, ALTO_FILA, FILAS = 32, 38, 16
COLUMNAS = (("Rival", R_LISTA.x + 58, 'midleft'), ("PJ", 484, 'center'), ("G", 534, 'center'), ("E", 580, 'center'), ("P", 626, 'center'), ("Goles", 708, 'center'))
COMP = {'liga': "Liga", 'copa': "Copa"}


def _fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + 3, R_LISTA.y + ALTO_CAB + i * ALTO_FILA, R_LISTA.width - 18, ALTO_FILA)


def _elegir(estado: dict, n: int, total: int) -> None:
    n = max(0, min(n, total - 1))
    s = int(estado.get('rivales_scroll', 0) or 0)
    estado['rivales_sel'], estado['rivales_scroll'] = n, max(n - FILAS + 1, min(s, n))


def _dibujar_lista(screen, estado: dict, filas: list, mouse_pos) -> None:
    total = len(filas)
    sel = estado['rivales_sel'] = max(0, min(int(estado.get('rivales_sel', 0) or 0), total - 1))
    scroll = estado['rivales_scroll'] = max(0, min(int(estado.get('rivales_scroll', 0) or 0), max(0, total - FILAS)))
    M.vineta(screen, R_LISTA)
    M.encabezados(screen, (R_LISTA.x, R_LISTA.y, R_LISTA.width, ALTO_CAB), list(COLUMNAS))
    for i, (nombre, h, tipo, eq) in enumerate(filas[scroll:scroll + FILAS]):
        idx, r = scroll + i, _fila(i)
        color, suave = M.franja(screen, r, idx, idx == sel, r.collidepoint(mouse_pos))
        navegacion.fila(r, 'rivales', idx, sel, total, al_enfocar=lambda n=idx: _elegir(estado, n, total))
        M.insignia(screen, eq, (r.x + 30, r.centery), 28)
        M.texto(screen, nombre, (COLUMNAS[0][1], r.centery), 18, 'negrita' if tipo else 'texto', color, 'midleft', 280 if tipo else 380, 13)
        if tipo:
            M.etiqueta(screen, RV.NOMBRE_TIPO[tipo], (462, r.centery), 13, M.ROJO if tipo == 'enemigo' else M.GRIS, 'midright')
        for (_t, x, a), v in zip(COLUMNAS[1:], (h['pj'], h['g'], h['e'], h['p'], f"{h['gf']}-{h['gc']}")):
            M.texto(screen, v if h['pj'] else "·", (x, r.centery), 18, 'negrita' if _t == "PJ" else 'texto', color if h['pj'] else suave, a)
    M.deslizador(screen, (R_LISTA.right - 11, R_LISTA.y + ALTO_CAB, 6, FILAS * ALTO_FILA), scroll, FILAS, total, R_LISTA,
                 lambda v: estado.__setitem__('rivales_scroll', v))


def _dibujar_ficha(screen, estado: dict, fila: tuple) -> None:
    nombre, h, tipo, eq = fila
    r = R_FICHA
    M.vineta(screen, r)
    M.insignia(screen, eq, (r.x + 62, r.y + 62), 84)
    M.texto(screen, nombre, (r.x + 120, r.y + 40), 34, 'titulo', ancla='midleft', ancho=r.width - 136, minimo=20)
    que = {'clasico': "Es tu clásico: más tarjetas, más faltas y charla obligada.", 'enemigo': "Se la tienen jurada: más tarjetas y más faltas.",
           '': "Sin cuentas pendientes. Por ahora."}[tipo]
    M.texto(screen, que, (r.x + 120, r.y + 74), 16, 'texto', M.GRIS, 'midleft', r.width - 136, 14)
    if eq is not None:
        M.texto(screen, f"Club {CR.texto(eq).lower()}, {CR.tamano(eq):.0f} sobre 100 de tamaño", (r.x + 120, r.y + 99), 17, 'negrita', ancla='midleft', ancho=r.width - 136)
    x, w = r.x + 18, r.width - 36
    if not h['pj']:
        M.vacio(screen, (r.x, r.y + 130, r.width, 420), 'balon', "Todavía no se han cruzado.", "Cuando jueguen, aquí queda todo anotado.")
        return
    y, x0 = r.y + 126, x
    for k, color, letra in (('g', M.TINTA, M.PAPEL), ('e', M.PISTA, M.TINTA), ('p', M.ROJO, M.PAPEL)):
        if h[k]:
            q = pygame.Rect(x0, y, round(w * h[k] / h['pj']), 46)
            pygame.draw.rect(screen, color, q)
            M.texto(screen, h[k], q.center, 28, 'negrita', letra, 'center')
            x0 = q.right
    pygame.draw.rect(screen, M.TINTA, (x, y, x0 - x, 46), 2)
    for t, xx, a in (("Ganaste", x, 'midleft'), ("Empates", r.centerx, 'center'), ("Perdiste", r.right - 18, 'midright')):
        M.texto(screen, t, (xx, y + 60), 16, 'texto', M.GRIS, a)
    M.parrafo(screen, RV.frase(estado, nombre), (x, y + 80, w, 54), 19, 'negrita')
    y += 146
    M.titulo_bloque(screen, (r.x, y, r.width, 34), "Los últimos", "", 34)
    for i, u in enumerate(reversed(h['ultimos'][-8:])):
        q = pygame.Rect(r.x + 3, y + 36 + i * 40, r.width - 6, 40)
        color, suave = M.franja(screen, q, i)
        c = pygame.Rect(q.x + 12, q.y + 7, 28, 26)
        pygame.draw.rect(screen, {'G': M.TINTA, 'E': M.PISTA, 'P': M.ROJO}[u['r']], c)
        M.texto(screen, u['r'], c.center, 17, 'negrita', M.TINTA if u['r'] == 'E' else M.PAPEL, 'center')
        pen = f" ({u['penales'][0]}-{u['penales'][1]} en penales)" if u.get('penales') else ""
        M.texto(screen, f"{u['gf']}-{u['gc']}{pen}", (q.x + 54, q.centery), 20, 'negrita', color, 'midleft', 220)
        M.texto(screen, f"{COMP.get(u['comp'], 'Liga')}, {'en casa' if u['casa'] else 'afuera'}. Temporada {u['temporada']}", (q.right - 12, q.centery), 15, 'texto', suave, 'midright', 210, 12)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        filas = RV.lista(estado)
        total = len(filas)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                paso = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS, pygame.K_PAGEDOWN: FILAS}.get(ev.key)
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'career_screen'
                if paso and total:
                    _elegir(estado, int(estado.get('rivales_sel', 0) or 0) + paso, total)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if M.R_VOLVER.collidepoint(ev.pos):
                    return 'career_screen'
                for i in range(min(FILAS, total)):
                    if _fila(i).collidepoint(ev.pos):
                        _elegir(estado, int(estado.get('rivales_scroll', 0) or 0) + i, total)
        mouse_pos = pygame.mouse.get_pos()
        M.papel(screen)
        malos = sum(1 for f in filas if f[2])
        M.cabecera(screen, "Rivales", mouse_pos, f"{malos} con cuentas pendientes" if malos else "Nadie te odia todavía", estado.get('mi_equipo'))
        if not filas:
            M.vacio(screen, (20, 64, 1240, 640), 'balon', "Aún no tienes rivales.", "")
            return None
        _dibujar_lista(screen, estado, filas, mouse_pos)
        _dibujar_ficha(screen, estado, filas[estado['rivales_sel']])
        return None
    except Exception as e:
        logger.error(f"Error en rivales_screen: {e}", exc_info=True)
        return 'career_screen'
