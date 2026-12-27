# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Camisetas y cariño
Ventana encima de cualquier pantalla: las camisetas que más se venden y los más queridos de un club, y los de todo el mundo.
Se abre desde la ficha grande de cualquier jugador (tecla Z y botón HINCHADA) o desde Finanzas. ◀ ▶ pasan por los clubes de su liga.
main.py le pasa los eventos y la dibuja (ui/capas.py). Las cuentas son de estatus.py.
"""
from __future__ import annotations

import logging
from typing import Any

import pygame

from alpha_football import estatus as ES
from alpha_football.ui import camiseta, comparar, ficha_jugador as FJ, manga as M

logger = logging.getLogger(__name__)

R_VENTANA = pygame.Rect(60, 16, 1160, 672)
R_CERRAR = pygame.Rect(R_VENTANA.right - 214, R_VENTANA.bottom - 58, 196, 44)
R_PREV = pygame.Rect(R_VENTANA.x + 18, R_VENTANA.y + 60, 44, 44)
R_NEXT = pygame.Rect(R_VENTANA.x + 544, R_VENTANA.y + 60, 44, 44)
R_CLUB = pygame.Rect(R_PREV.right + 10, R_PREV.y, R_NEXT.x - R_PREV.right - 20, 44)
FILAS, ALTO = 10, 44


def rect_pestana(i: int) -> pygame.Rect:
    return pygame.Rect(R_VENTANA.right - 18 - 170 * (2 - i) + 6, R_PREV.y + 3, 164, 38)


def rect_fila(col: int, i: int) -> pygame.Rect:
    return pygame.Rect(R_VENTANA.x + 18 + col * 570, R_VENTANA.y + 162 + i * ALTO, 554, ALTO - 4)


def abrir(estado: dict, equipo: Any = None, jugador: Any = None) -> None:
    """La ventana de un club; sin club, la del mundo."""
    estado['estatus'] = {'club': equipo, 'jugador': jugador, 'de': 'club' if equipo is not None else 'mundo', 'datos': {}}


def cerrar(estado: dict) -> None:
    estado.pop('estatus', None)


def _vecinos(estado: dict, equipo: Any) -> list:
    """Los clubes de su liga, por orden alfabético."""
    for lg, _d in ES._ligas(estado):
        if any(e is equipo for e in lg.equipos):
            return sorted(lg.equipos, key=lambda e: e.nombre)
    return [equipo] if equipo is not None else []


def _pasar(estado: dict, paso: int) -> None:
    v = estado['estatus']
    clubes = _vecinos(estado, v['club'])
    if v['de'] == 'club' and len(clubes) > 1:
        i = next(k for k, e in enumerate(clubes) if e is v['club'])
        v['club'] = clubes[(i + paso) % len(clubes)]


def _filas(estado: dict) -> tuple:
    """(más camisetas, más cariño o más fama). Se calcula una vez por club mientras la ventana está abierta."""
    v = estado['estatus']
    clave = 'mundo' if v['de'] == 'mundo' else id(v['club'])
    if clave not in v['datos']:
        todos = ES.del_mundo(estado) if clave == 'mundo' else ES.del_club(estado, v['club'])
        otro = 'fama' if clave == 'mundo' else 'carino'
        v['datos'][clave] = (sorted(todos, key=lambda x: (-x['camisetas'], -x['fama'])),
                             sorted(todos, key=lambda x: (-x[otro], -x['fama'])))
    return v['datos'][clave]


def manejar_evento(estado: dict, ev) -> bool:
    """True si el evento es de la ventana (abierta, se queda con todos los clics y teclas)."""
    v = estado.get('estatus')
    clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
    if v is None:
        j = comparar._ficha
        if j is None or any(estado.get(k) for k in ('texto_activo', 'ayuda_abierta', 'comparar')):
            return False
        if (ev.type == pygame.KEYDOWN and ev.key == pygame.K_z) or (clic and FJ.R_HINCHADA.collidepoint(clic)):
            abrir(estado, FJ.equipo_de(j), j)
            return True
        return False
    if ev.type == pygame.KEYDOWN:
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_z):
            cerrar(estado)
        elif ev.key == pygame.K_TAB and v['club'] is not None:
            v['de'] = 'mundo' if v['de'] == 'club' else 'club'
        elif ev.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            _pasar(estado, 1 if ev.key == pygame.K_PAGEDOWN else -1)
        return True
    if clic:
        if R_CERRAR.collidepoint(clic) or not R_VENTANA.collidepoint(clic):
            cerrar(estado)
        elif rect_pestana(0).collidepoint(clic) and v['club'] is not None:
            v['de'] = 'club'
        elif rect_pestana(1).collidepoint(clic):
            v['de'] = 'mundo'
        elif R_PREV.collidepoint(clic) or R_NEXT.collidepoint(clic):
            _pasar(estado, 1 if R_NEXT.collidepoint(clic) else -1)
    return ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEWHEEL)


def miles(n: int) -> str:
    return f"{int(n):,}".replace(',', '.')


# ════════════════════════════════════════════════════════════ dibujo

def _lista(screen, col: int, titulo: str, filas: list, dato, detalle, elegido: Any) -> None:
    x = rect_fila(col, 0).x
    M.texto(screen, titulo, (x, R_VENTANA.y + 138), 28, 'titulo', ancla='midleft', ancho=554)
    for i, f in enumerate(filas[:FILAS]):
        r, j = rect_fila(col, i), f['j']
        primero = i == 0
        pygame.draw.rect(screen, M.TINTA if primero else M.TONO if j is elegido else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2 if j is elegido else 1)
        color = M.PAPEL if primero else M.TINTA
        M.texto(screen, i + 1, (r.x + 22, r.centery + 1), 26, 'titulo', color, 'center')
        camiseta.dibujar(screen, f['club'], (r.x + 62, r.centery), 38, int(FJ.dorsal_de(j, f['club']) or 0) or None)
        M.texto(screen, j.nombre_completo, (r.x + 92, r.y + 12), 18, 'negrita', color, 'midleft', 320, 14)
        M.texto(screen, detalle(f), (r.x + 92, r.y + 29), 15, 'texto', color, 'midleft', 320, 13)
        M.texto(screen, dato(f), (r.right - 14, r.centery + 1), 28, 'titulo', color, 'midright', 120)


def _lugar(filas: list, j: Any) -> int:
    return next((i + 1 for i, f in enumerate(filas) if f['j'] is j), 0)


def _pie(v: dict, venden: list, otros: list) -> str:
    """La línea de abajo: el jugador de la ficha si no salió en las listas; si no, el que peor cae."""
    j, mundo = v['jugador'], v['de'] == 'mundo'
    a, b = _lugar(venden, j), _lugar(otros, j)
    if a and b and max(a, b) > FILAS:
        return f"{j.nombre_completo}: {miles(a)}.º en camisetas y {miles(b)}.º en {'fama' if mundo else 'cariño'}."
    if mundo or not otros:
        return ""
    peor = otros[-1]
    return f"El que menos quieren: {peor['j'].nombre_completo}. {ES.texto_carino(peor['carino'])}."


def dibujar(screen, estado: dict) -> None:
    v = estado.get('estatus')
    if v is None:
        return
    try:
        mouse = pygame.mouse.get_pos()
        M.ventana(screen, R_VENTANA, "Camisetas y cariño")
        mundo, club = v['de'] == 'mundo', v['club']
        venden, otros = _filas(estado)
        if mundo:
            M.texto(screen, "Todas las ligas", (R_PREV.x, R_PREV.centery), 36, 'titulo', ancla='midleft')
        else:
            if len(_vecinos(estado, club)) > 1:
                M.boton(screen, R_PREV, "◀", R_PREV.collidepoint(mouse))
                M.boton(screen, R_NEXT, "▶", R_NEXT.collidepoint(mouse))
            M.insignia(screen, club, (R_CLUB.x + 24, R_CLUB.centery), 40)
            M.texto(screen, club.nombre, (R_CLUB.x + 54, R_CLUB.centery + 1), 32, 'titulo', ancla='midleft', ancho=R_CLUB.width - 60)
        if club is not None:
            M.pestanas(screen, [('club', "SU CLUB", rect_pestana(0)), ('mundo', "EL MUNDO", rect_pestana(1))], v['de'], mouse)
        _lista(screen, 0, "Las camisetas más vendidas al año", venden, lambda f: miles(f['camisetas']),
               lambda f: f['club'].nombre if mundo else ES.texto_fama(f['fama'], ES.historia(f['j'])), v['jugador'])
        if mundo:
            _lista(screen, 1, "Los más famosos", otros, lambda f: f['fama'],
                   lambda f: f"{ES.texto_fama(f['fama'], ES.historia(f['j']))}, {f['club'].nombre}", v['jugador'])
        else:
            _lista(screen, 1, "Los más queridos por la hinchada", otros, lambda f: f['carino'],
                   lambda f: ES.texto_carino(f['carino']), v['jugador'])
        M.texto(screen, _pie(v, venden, otros), (R_VENTANA.x + 18, R_CERRAR.centery), 18, 'negrita', ancla='midleft', ancho=880)
        M.boton(screen, R_CERRAR, "CERRAR (Esc)", R_CERRAR.collidepoint(mouse), principal=True)
    except Exception as e:
        logger.error(f"No se pudo dibujar camisetas y cariño: {e}", exc_info=True)
        cerrar(estado)
