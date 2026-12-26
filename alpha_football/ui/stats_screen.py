# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Estadísticas de la temporada. OFICINA > ESTADÍSTICAS.
Cuatro tablas (goleadores, asistencias, vallas invictas y mejores notas) de toda la liga o de tu equipo. A la izquierda, el elegido
con su cara y sus números; a la derecha, la lista con una barra para ver de un vistazo cuánto le saca cada uno al siguiente.
Teclado: ↑ ↓ RePág AvPág jugador · Enter o V su ficha · Tab tabla · L liga · T mi equipo · Esc volver.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)

# (clave de pestaña, etiqueta, atributo, cómo se cuenta, partidos mínimos, el título del primero)
TABS = [
    ("goles", "GOLEADORES", "goles", ("gol", "goles"), 0, "El goleador"),
    ("asist", "ASISTENCIAS", "asistencias", ("asistencia", "asistencias"), 0, "El que las pone"),
    ("vallas", "VALLAS INVICTAS", "porterias_cero", ("valla invicta", "vallas invictas"), 0, "El candado"),
    ("notas", "MEJORES NOTAS", "promedio_nota", ("de nota", "de nota"), 1, "El mejor alumno"),
]

# v3.9.0: rects expuestos (ayuda H)
R_ALCANCE_LIGA = pygame.Rect(832, 64, 206, 38)
R_ALCANCE_MI = pygame.Rect(1050, 64, 206, 38)
R_ELEGIDO = pygame.Rect(24, 116, 404, 576)
R_TABLA = pygame.Rect(452, 116, 804, 576)
R_CALENDARIO = pygame.Rect(R_ELEGIDO.x + 22, R_ELEGIDO.bottom - 68, 360, 48)
R_VOLVER = pygame.Rect(M.R_VOLVER)
FILA_STATS = 58
FILAS_STATS = 10


def rect_tab(i: int) -> pygame.Rect:
    """v3.9.0: pestaña i (GOLEADORES, ASISTENCIAS, VALLAS, NOTAS)."""
    return pygame.Rect(24 + i * 192, 64, 184, 38)


def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_TABLA.x, R_TABLA.y + i * FILA_STATS, R_TABLA.width - 16, FILA_STATS - 7)


def _valor(j, attr: str) -> float:
    if attr == 'goles':
        return float(getattr(j, 'goles_liga', getattr(j, 'goles', 0)) or 0)
    return float(getattr(j, attr, 0) or 0)


def _texto(v: float, attr: str) -> str:
    return f"{v:.2f}" if attr == 'promedio_nota' else str(int(v))


def tabla(estado: dict) -> list:
    """[(jugador, su club, valor)] de la tabla abierta, del mejor al peor."""
    _c, _t, attr, _u, min_pj, _q = next((t for t in TABS if t[0] == estado.get('stats_tab')), TABS[0])
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    clubes = [mi] if estado.get('stats_scope') == 'mi_equipo' else getattr(liga, 'equipos', None) or []
    filas = [(j, eq, _valor(j, attr)) for eq in clubes if eq is not None for j in getattr(eq, 'jugadores', None) or []
             if getattr(j, 'partidos_jugados', 0) >= min_pj]
    return sorted((x for x in filas if x[2] > 0), key=lambda x: x[2], reverse=True)


def _elegir(estado: dict, n: int, total: int) -> None:
    n = max(0, min(n, total - 1))
    desde = int(estado.get('stats_scroll', 0) or 0)
    estado['stats_sel'], estado['stats_scroll'] = n, max(0, n - FILAS_STATS + 1, min(desde, n))


def _dibujar_elegido(screen, estado: dict, filas: list, sel: int, cfg: tuple, mouse_pos) -> None:
    """El de la lista, en grande: su cara, su cifra y cómo va en todo lo demás."""
    _c, _t, attr, (uno, varios), _m, titulo = cfg
    j, club, v = filas[sel]
    r = R_ELEGIDO
    O.torcida(screen, r.inflate(-10, -8), O.HUESO, -6)
    mundo.hoja(screen, O.SECCION, r, O.CREMA, r.collidepoint(mouse_pos))
    foto = pygame.Rect(r.x + 12, r.y + 12, r.width - 24, 286)
    k = MC.entrada(estado, 'stats', j.id, 200)
    MC.cara(screen, foto, estado, j, club, 1.0, round((1 - k) * 50))
    M.insignia(screen, club, (foto.right - 46, foto.y + 48), 66)
    M.tira(screen, (foto.x, foto.y + 12, M.fuente(24, 'titulo').size(titulo)[0] + 44 if sel == 0 else 74, 36), M.ROJO if sel == 0 else M.TINTA, 12)
    M.texto(screen, titulo if sel == 0 else f"{sel + 1}º", (foto.x + 18, foto.y + 31), 24, 'titulo', M.PAPEL, 'midleft')
    O.chincheta(screen, r.centerx, r.y + 6)
    x, ancho = r.x + 20, r.width - 40
    d = M.texto(screen, _texto(v, attr), (r.right - 20, foto.bottom + 52), 88, 'titulo', M.ROJO, 'midright', 190)
    O.titular(screen, j.nombre_completo, (x, foto.bottom + 10, ancho - d.width - 16, 60), 32, 2, minimo=16)
    M.texto(screen, uno if v == 1 else varios, (x, foto.bottom + 84), 20, 'negrita', O.CAFE, 'midleft', ancho - d.width - 16, MC.minimo())
    if sel:
        falta = filas[0][2] - v
        t = f"A {_texto(falta, attr)} de {getattr(filas[0][0], 'apellido', '') or filas[0][0].nombre_completo}" if falta else "Empatado con el primero"
    elif len(filas) > 1:
        falta = v - filas[1][2]
        t = f"Le saca {_texto(falta, attr)} al segundo" if falta else "Empatado con el segundo"
    else:
        t = "Va solo. Literalmente"
    pygame.draw.rect(screen, M.TINTA, (x, foto.bottom + 108, ancho, 3))
    O.renglones(screen, t, x, foto.bottom + 118, ancho, 20, 'negrita', maximo=1)
    otros = [("partidos", str(getattr(j, 'partidos_jugados', 0) or 0))]
    otros += [(t2, _texto(_valor(j, a), a)) for a, t2 in (('goles', "goles"), ('asistencias', "asist."), ('porterias_cero', "vallas"), ('promedio_nota', "nota"))
              if a != attr and (a != 'porterias_cero' or j.posicion == 'POR')][:3]
    paso = ancho // len(otros)
    for i, (t2, n) in enumerate(otros):
        M.texto(screen, n, (x + i * paso, foto.bottom + 178), 40, 'titulo', ancla='midleft', ancho=paso - 8)
        M.texto(screen, t2, (x + i * paso, foto.bottom + 210), 17, 'texto', O.CAFE, 'midleft', paso - 8, MC.minimo())
    M.texto(screen, "Enter o clic: su ficha", (x, r.bottom - 24), 18, 'negrita', M.ROJO, 'midleft', ancho)


def _dibujar_tabla(screen, estado: dict, filas: list, desde: int, sel: int, attr: str, mouse_pos) -> None:
    mi, tope = estado.get('mi_equipo'), filas[0][2]
    base = min(f[2] for f in filas) - .4 if attr == 'promedio_nota' else 0          # las notas se parecen: la barra arranca en la peor
    for i, (j, club, v) in enumerate(filas[desde:desde + FILAS_STATS]):
        n, r = desde + i, rect_fila(i)
        navegacion.fila(r, 'stats', n, sel, len(filas), al_enfocar=lambda n=n: _elegir(estado, n, len(filas)))
        O.tira(screen, r, n == sel, r.collidepoint(mouse_pos), O.CREMA, 0)
        mio = club is mi
        pygame.draw.rect(screen, M.ROJO if n == 0 else M.TINTA if mio else O.HUESO, (r.x, r.y, 50, r.height))
        M.texto(screen, n + 1, (r.x + 25, r.centery + 2), 28, 'titulo', M.PAPEL if n == 0 or mio else M.TINTA, 'center', 46)
        MC.cara(screen, (r.x + 50, r.y, 51, r.height), estado, j, club, 1.5)
        MC.nombre(screen, j.nombre_completo, (r.x + 114, r.y + 17), 20, 'negrita', M.TINTA, 'midleft', 262, MC.minimo())
        M.insignia(screen, club, (r.x + 124, r.y + 37), 22)
        MC.nombre(screen, club.nombre, (r.x + 140, r.y + 37), 16, 'texto', M.TINTA if mio else O.CAFE, 'midleft', 200, MC.minimo())
        M.texto(screen, j.posicion, (r.x + 372, r.y + 37), 16, 'texto', O.CAFE, 'midright', minimo=MC.minimo())
        barra = pygame.Rect(r.x + 394, r.centery - 9, 300, 18)
        pygame.draw.rect(screen, (214, 204, 184), barra)
        pygame.draw.rect(screen, M.ROJO if n == 0 else M.TINTA, (barra.x, barra.y, max(4, round(barra.width * (v - base) / max(.01, tope - base))), barra.height))
        M.texto(screen, _texto(v, attr), (r.right - 14, r.centery + 2), 34, 'titulo', M.ROJO if n == 0 else M.TINTA, 'midright', 74)
    M.deslizador(screen, (R_TABLA.right - 7, R_TABLA.y, 6, FILAS_STATS * FILA_STATS - 7), desde, FILAS_STATS, len(filas), R_TABLA,
                 lambda n: estado.__setitem__('stats_scroll', n))


def _vacio(screen, estado: dict, cfg: tuple, mouse_pos) -> None:
    """Nadie ha hecho nada todavía: tu mejor hombre esperando y los puestos por llenar."""
    r, mi = mundo.hoja(screen, O.SECCION, R_ELEGIDO, O.CREMA), estado.get('mi_equipo')
    foto = pygame.Rect(r.x + 12, r.y + 12, r.width - 24, 286)
    mejor = max(getattr(mi, 'jugadores', None) or [None], key=lambda j: getattr(j, 'overall', 0))
    if mejor is not None:
        MC.cara(screen, foto, estado, mejor, mi, 1.0)
        M.insignia(screen, mi, (foto.right - 46, foto.y + 48), 66)
    O.chincheta(screen, r.centerx, r.y + 6)
    t = {'vallas': "A todos les han marcado", 'notas': "Nadie tiene nota aún"}.get(cfg[0], "Aquí no ha marcado ni el viento")
    y = O.titular(screen, t, (r.x + 20, foto.bottom + 14, r.width - 40, 84), 42, 2)
    O.renglones(screen, "Con el primer partido se empieza a llenar la lista.", r.x + 20, y + 12, r.width - 40, 20, 'texto')
    M.boton(screen, R_CALENDARIO, "IR AL CALENDARIO", R_CALENDARIO.collidepoint(mouse_pos), principal=True)
    for i in range(FILAS_STATS):
        q = O.hueco(screen, rect_fila(i))
        M.texto(screen, i + 1, (q.x + 28, q.centery + 2), 28, 'titulo', O.CAFE, 'center')
        if i < 3:
            M.texto(screen, ("Este puesto paga bien en el mercado", "Este casi, pero no", "Este sale en la foto si se estira")[i], (q.x + 64, q.centery), 20, 'negrita', ancla='midleft')


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        if estado.get('stats_tab') not in [t[0] for t in TABS]:
            estado['stats_tab'] = 'goles'
        estado.setdefault('stats_scope', 'liga')  # 'liga' (predomina) o 'mi_equipo'
        mouse_pos = pygame.mouse.get_pos()
        eventos = pygame.event.get()
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        filas = tabla(estado)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return "menu"
            if ev.type == pygame.KEYDOWN:
                sel = int(estado.get('stats_sel', 0) or 0)
                paso = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS_STATS, pygame.K_PAGEDOWN: FILAS_STATS}.get(ev.key)
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return "league_screen"
                if ev.key == pygame.K_TAB:
                    claves = [t[0] for t in TABS]
                    estado['stats_tab'] = claves[(claves.index(estado['stats_tab']) + 1) % len(claves)]
                elif ev.key in (pygame.K_l, pygame.K_t):
                    estado['stats_scope'] = 'liga' if ev.key == pygame.K_l else 'mi_equipo'
                elif paso and filas:
                    _elegir(estado, sel + paso, len(filas))
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_v):
                    if filas:
                        MC.abrir_ficha(estado, *filas[max(0, min(sel, len(filas) - 1))][:2])
                    elif ev.key != pygame.K_v:
                        return 'calendario_screen'
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if R_VOLVER.collidepoint(ev.pos):
                    return "league_screen"
                for i, t in enumerate(TABS):
                    if rect_tab(i).collidepoint(ev.pos):
                        estado['stats_tab'] = t[0]
                for r, clave in ((R_ALCANCE_LIGA, 'liga'), (R_ALCANCE_MI, 'mi_equipo')):
                    if r.collidepoint(ev.pos):
                        estado['stats_scope'] = clave
                if not filas and R_CALENDARIO.collidepoint(ev.pos):
                    return 'calendario_screen'
                if filas and R_ELEGIDO.collidepoint(ev.pos):
                    MC.abrir_ficha(estado, *filas[max(0, min(int(estado.get('stats_sel', 0) or 0), len(filas) - 1))][:2])
                desde = int(estado.get('stats_scroll', 0) or 0)
                for i, f in enumerate(filas[desde:desde + FILAS_STATS]):
                    if rect_fila(i).collidepoint(ev.pos):
                        _elegir(estado, desde + i, len(filas))
                        MC.abrir_ficha(estado, *f[:2])

        vista = (estado['stats_tab'], estado['stats_scope'])
        if estado.get('stats_vista') != vista:          # otra tabla: vuelve arriba
            estado['stats_vista'], estado['stats_scroll'], estado['stats_sel'] = vista, 0, 0
        filas = tabla(estado)
        cfg = next(t for t in TABS if t[0] == estado['stats_tab'])
        mundo.fondo(screen, O.SECCION)
        mundo.cabecera(screen, O.SECCION, "Estadísticas", mouse_pos, f"Temporada {estado.get('temporada', 1)}", estado.get('mi_equipo'), r_volver=R_VOLVER)
        M.pestanas(screen, [(t[0], t[1], rect_tab(i)) for i, t in enumerate(TABS)], estado['stats_tab'], mouse_pos, grupo='stats')
        for r, clave, t in ((R_ALCANCE_LIGA, 'liga', "TODA LA LIGA (L)"), (R_ALCANCE_MI, 'mi_equipo', "MI EQUIPO (T)")):
            M.boton(screen, r, t, r.collidepoint(mouse_pos), marcado=estado['stats_scope'] == clave, px=18)
        if not filas:
            _vacio(screen, estado, cfg, mouse_pos)
            return None
        desde = estado['stats_scroll'] = max(0, min(int(estado.get('stats_scroll', 0) or 0), max(0, len(filas) - FILAS_STATS)))
        sel = estado['stats_sel'] = max(0, min(int(estado.get('stats_sel', 0) or 0), len(filas) - 1))
        _dibujar_tabla(screen, estado, filas, desde, sel, cfg[2], mouse_pos)
        _dibujar_elegido(screen, estado, filas, sel, cfg, mouse_pos)
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en stats_screen: {e}", exc_info=True)
        return "league_screen"
