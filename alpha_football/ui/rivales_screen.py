# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — TUS RIVALES. OFICINA > HISTORIAL DE CARRERA > RIVALES.
Cara a cara con el elegido: tu figura contra la suya, quién ha ganado más y los últimos partidos. A la izquierda, todos los clubes
(clásicos y enemigos primero).
Teclado: ↑ ↓ RePág AvPág club · V ficha de su figura · Esc volver. Los datos salen de rivalidades.py.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import crecimiento as CR, rivalidades as RV
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(24, 66, 404, 630)
R_FICHA = pygame.Rect(452, 66, 804, 630)
R_DUELO = pygame.Rect(R_FICHA.x, R_FICHA.y, R_FICHA.width, 330)
R_MIO = pygame.Rect(R_DUELO.x, R_DUELO.y, 300, 268)                        # tu figura y la suya: clic, su ficha
R_SUYO = pygame.Rect(R_DUELO.right - 300, R_DUELO.y, 300, 268)
ALTO_FILA, FILAS = 63, 10
COMP = {'liga': "Liga", 'copa': "Copa"}


def _fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x, R_LISTA.y + i * ALTO_FILA, R_LISTA.width - 26, ALTO_FILA - 7)


def figura(eq):
    """El mejor de un club, o None."""
    return max(getattr(eq, 'jugadores', None) or [None], key=lambda j: getattr(j, 'overall', 0))


def _elegir(estado: dict, n: int, total: int) -> None:
    n = max(0, min(n, total - 1))
    s = int(estado.get('rivales_scroll', 0) or 0)
    estado['rivales_sel'], estado['rivales_scroll'] = n, max(n - FILAS + 1, min(s, n))


def _reparto(screen, r: pygame.Rect, h: dict) -> None:
    """Ganados, empatados y perdidos en una barra."""
    x = r.x
    for k, color in (('g', M.TINTA), ('e', O.SOMBRA), ('p', M.ROJO)):
        w = round(r.width * h[k] / h['pj'])
        pygame.draw.rect(screen, color, (x, r.y, w, r.height))
        if k == 'p' and w and M.LECTURA['daltonicos']:
            M.rayas(screen, (x, r.y, w, r.height))
        x += w


def _dibujar_lista(screen, estado: dict, filas: list, mouse_pos) -> None:
    total = len(filas)
    sel = estado['rivales_sel'] = max(0, min(int(estado.get('rivales_sel', 0) or 0), total - 1))
    scroll = estado['rivales_scroll'] = max(0, min(int(estado.get('rivales_scroll', 0) or 0), max(0, total - FILAS)))
    for i, (nombre, h, tipo, eq) in enumerate(filas[scroll:scroll + FILAS]):
        idx, r = scroll + i, _fila(i)
        navegacion.fila(r, 'rivales', idx, sel, total, al_enfocar=lambda n=idx: _elegir(estado, n, total))
        O.tira(screen, r, idx == sel, r.collidepoint(mouse_pos), O.CREMA if h['pj'] or tipo else O.HUESO)
        M.insignia(screen, eq or nombre, (r.x + 34, r.centery), 44)
        x, fin = r.x + 68, r.right - 12
        if tipo:
            fin = M.etiqueta(screen, RV.NOMBRE_TIPO[tipo], (fin, r.y + 17), 15, M.ROJO if tipo == 'enemigo' else M.TINTA, 'midright').x - 8
        MC.nombre(screen, nombre, (x, r.y + 18), 19, 'negrita', M.TINTA, 'midleft', fin - x, MC.minimo())
        if h['pj']:
            _reparto(screen, pygame.Rect(x, r.y + 36, 150, 10), h)
            M.texto(screen, f"{h['pj']} partido{'s' if h['pj'] != 1 else ''}", (x + 160, r.y + 41), 16, 'texto', O.CAFE, 'midleft', r.right - x - 172, MC.minimo())
        else:
            M.texto(screen, "Sin estrenar", (x, r.y + 41), 16, 'texto', O.CAFE, 'midleft', minimo=MC.minimo())
    M.deslizador(screen, (R_LISTA.right - 7, R_LISTA.y, 6, FILAS * ALTO_FILA - 7), scroll, FILAS, total, R_LISTA,
                 lambda v: estado.__setitem__('rivales_scroll', v))


def _lado(screen, estado: dict, r: pygame.Rect, eq, nombre: str, k: float, izquierda: bool, mouse_pos) -> None:
    """Media pantalla para cada club: su figura sobre su color y el escudo delante."""
    j = figura(eq)
    antes = screen.get_clip()
    screen.set_clip(r.clip(antes))
    if j is not None:
        MC.cara(screen, r, estado, j, eq, 1.0, round((1 - k) * (-60 if izquierda else 60)))
    else:
        pygame.draw.rect(screen, O.HUESO, r)
        M.insignia(screen, eq or nombre, r.center, 170)
    screen.set_clip(antes)
    if j is not None:
        M.insignia(screen, eq, (r.x + 52 if izquierda else r.right - 52, r.y + 54), 80)
        pie = pygame.Rect(r.x, r.bottom - 30, r.width, 30)
        pygame.draw.rect(screen, M.ROJO if r.collidepoint(mouse_pos) else M.TINTA, pie)
        MC.nombre(screen, j.nombre_completo, (pie.x + 12 if izquierda else pie.right - 12, pie.centery), 18, 'negrita', M.PAPEL, 'midleft' if izquierda else 'midright',
                  r.width - 60, MC.minimo())
        M.texto(screen, j.overall, (pie.right - 10 if izquierda else pie.x + 10, pie.centery + 1), 24, 'titulo', M.PAPEL, 'midright' if izquierda else 'midleft')


def _dibujar_ficha(screen, estado: dict, fila: tuple, mouse_pos) -> None:
    nombre, h, tipo, eq = fila
    mi, r = estado.get('mi_equipo'), R_FICHA
    k = MC.entrada(estado, 'duelo', nombre, 220)
    mundo.hoja(screen, O.SECCION, r, O.CREMA)
    pygame.draw.rect(screen, M.TINTA, R_DUELO)
    _lado(screen, estado, R_MIO, mi, getattr(mi, 'nombre', ''), k, True, mouse_pos)
    _lado(screen, estado, R_SUYO, eq, nombre, k, False, mouse_pos)
    medio = pygame.Rect(R_MIO.right, R_DUELO.y, R_SUYO.x - R_MIO.right, 268)
    if h['pj']:                                                       # el marcador de toda la vida: tus victorias y las suyas
        for v, x, color in ((h['g'], medio.x + 54, M.PAPEL), (h['p'], medio.right - 54, M.ROJO_CLARO if h['p'] > h['g'] else M.PAPEL)):
            M.texto(screen, MC.contar(estado, f'duelo{x}', v), (x, medio.y + 106), 104, 'titulo', color, 'center', 98)
        pygame.draw.rect(screen, M.PAPEL, (medio.centerx - 9, medio.y + 102, 18, 8))
        M.texto(screen, "Victorias", (medio.centerx, medio.y + 34), 24, 'titulo', M.PAPEL, 'center', medio.width - 16)
        M.texto(screen, f"{h['e']} empate{'s' if h['e'] != 1 else ''}", (medio.centerx, medio.y + 184), 21, 'negrita', M.PAPEL, 'center', medio.width - 16)
        M.texto(screen, f"Goles: {h['gf']} a {h['gc']}", (medio.centerx, medio.y + 214), 19, 'negrita', M.GRIS_CLARO, 'center', medio.width - 16)
    else:
        M.texto(screen, "VS", medio.move(0, -8).center, 120, 'titulo', M.PAPEL, 'center')
    if tipo:
        O.sello(screen, RV.NOMBRE_TIPO[tipo], (medio.centerx, medio.bottom - 22), 22, M.ROJO_CLARO)
    MC.nombre(screen, nombre, (R_DUELO.x + 18, R_DUELO.bottom - 30), 38, 'titulo', M.PAPEL, 'midleft', 480, 20)
    if eq is not None:
        M.texto(screen, f"Club {CR.texto(eq).lower()}, media {round(eq.ovr_promedio)}", (R_DUELO.right - 18, R_DUELO.bottom - 30), 20, 'negrita', M.GRIS_CLARO, 'midright', 270)
    x, w, y = r.x + 20, r.width - 40, R_DUELO.bottom + 16
    que = {'clasico': "Es tu clásico: más tarjetas, más faltas y charla obligada.", 'enemigo': "Se la tienen jurada: más tarjetas y más faltas.",
           '': "Sin cuentas pendientes. Por ahora."}[tipo]
    if not h['pj']:
        O.titular(screen, "Todavía no se han cruzado", (x, y + 6, w, 54), 48, 1)
        O.renglones(screen, que + " Cuando jueguen, aquí queda anotado cada marcador.", x, y + 72, w, 21, 'texto')
        for i in range(6):
            q = O.hueco(screen, (x + i * 129, y + 142, 119, 122))
            M.texto(screen, "?", q.center, 56, 'titulo', O.SOMBRA, 'center')
        return
    y = O.renglones(screen, RV.frase(estado, nombre) if h['racha'][1] >= 2 else que, x, y, w, 21, 'negrita', maximo=2)
    y = R_DUELO.bottom + 74
    M.texto(screen, "Los últimos", (x, y + 14), 28, 'titulo', ancla='midleft')
    pygame.draw.rect(screen, M.TINTA, (x, y + 32, w, 4))
    for i in range(len(h['ultimos']), 5):
        O.hueco(screen, (x + i * 154, y + 46, 146, 78))
    for i, u in enumerate(reversed(h['ultimos'][-10:])):              # diez marcadores en dos filas, el más nuevo primero
        q = pygame.Rect(x + (i % 5) * 154, y + 46 + (i // 5) * 86, 146, 78)
        color, letra = {'G': (M.TINTA, M.PAPEL), 'E': (O.MANILA, M.TINTA), 'P': (M.ROJO, M.PAPEL)}[u['r']]
        pygame.draw.rect(screen, color, q)
        M.texto(screen, f"{u['gf']}-{u['gc']}", (q.x + 12, q.y + 26), 38, 'titulo', letra, 'midleft', 84)
        M.texto(screen, f"T{u['temporada']}", (q.right - 10, q.y + 24), 17, 'negrita', letra, 'midright')
        pen = u.get('penales')
        M.texto(screen, f"Penales {pen[0]}-{pen[1]}" if pen else f"{COMP.get(u['comp'], 'Liga')}, {'en casa' if u['casa'] else 'afuera'}", (q.x + 12, q.y + 60), 16,
                'negrita', letra, 'midleft', 126, MC.minimo())


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        filas = RV.lista(estado)
        total = len(filas)
        eventos = pygame.event.get()
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        elegido = filas[max(0, min(int(estado.get('rivales_sel', 0) or 0), total - 1))][3] if filas else None
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                paso = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS, pygame.K_PAGEDOWN: FILAS}.get(ev.key)
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'career_screen'
                if ev.key == pygame.K_v and figura(elegido) is not None:
                    MC.abrir_ficha(estado, figura(elegido), elegido)
                if paso and total:
                    _elegir(estado, int(estado.get('rivales_sel', 0) or 0) + paso, total)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if M.R_VOLVER.collidepoint(ev.pos):
                    return 'career_screen'
                for q, eq in ((R_MIO, estado.get('mi_equipo')), (R_SUYO, elegido)):
                    if q.collidepoint(ev.pos) and figura(eq) is not None:
                        MC.abrir_ficha(estado, figura(eq), eq)
                for i in range(min(FILAS, total)):
                    if _fila(i).collidepoint(ev.pos):
                        _elegir(estado, int(estado.get('rivales_scroll', 0) or 0) + i, total)
        mouse_pos = pygame.mouse.get_pos()
        mundo.fondo(screen, O.SECCION)
        malos = sum(1 for f in filas if f[2])
        mundo.cabecera(screen, O.SECCION, "Rivales", mouse_pos, f"{malos} con cuentas pendientes" if malos else "Nadie te odia todavía", estado.get('mi_equipo'))
        if not filas:
            hoja = mundo.hoja(screen, O.SECCION, (240, 200, 800, 280), O.CREMA)
            O.titular(screen, "Nadie contra quien jugar", (hoja.x + 40, hoja.y + 50, 720, 90), 70, 1)
            O.renglones(screen, "Cuando tu liga tenga clubes, aquí estarán todos esperándote.", hoja.x + 40, hoja.y + 170, 720, 24, 'texto')
            return None
        _dibujar_lista(screen, estado, filas, mouse_pos)
        _dibujar_ficha(screen, estado, filas[estado['rivales_sel']], mouse_pos)
        navegacion.registrar(R_MIO, "Tu figura")
        if figura(filas[estado['rivales_sel']][3]) is not None:
            navegacion.registrar(R_SUYO, "Su figura")
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en rivales_screen: {e}", exc_info=True)
        return 'career_screen'
