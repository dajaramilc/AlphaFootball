# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Comparar dos jugadores
Ventana encima de cualquier pantalla. Se abre con `abrir(estado, jugador)` (Plantilla y Dirección de equipo) o desde la ficha grande
(tecla X y botón COMPARAR: la ficha avisa con `hay_ficha`). Primero se elige el segundo (tu plantilla o tus
favoritos) y luego salen lado a lado. main.py le pasa los eventos y la dibuja (ui/capas.py).
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import posiciones as PS
from alpha_football.cantera_vida import pot_orden, pot_texto
from alpha_football.ui import ficha_jugador as FJ, manga as M, navegacion

logger = logging.getLogger(__name__)

R_VENTANA = pygame.Rect(60, 16, 1160, 672)
R_CERRAR = pygame.Rect(R_VENTANA.right - 214, R_VENTANA.bottom - 58, 196, 44)
R_CAMBIAR = pygame.Rect(R_VENTANA.x + 18, R_VENTANA.bottom - 58, 232, 44)
R_PREV = pygame.Rect(R_VENTANA.centerx - 90, R_VENTANA.bottom - 58, 48, 44)
R_NEXT = pygame.Rect(R_VENTANA.centerx + 42, R_VENTANA.bottom - 58, 48, 44)
ORIGENES = (('plantilla', "TU PLANTILLA"), ('favoritos', "FAVORITOS"))
COLUMNAS, FILAS = 3, 9
POR_PAGINA = COLUMNAS * FILAS

_cuadro_ficha = None        # el jugador de la ficha grande que se está dibujando
_ficha = None               # la del último cuadro terminado: sobre ella actúan X y el botón


def hay_ficha(j) -> None:
    global _cuadro_ficha
    _cuadro_ficha = j


def rect_origen(i: int) -> pygame.Rect:
    return pygame.Rect(R_VENTANA.x + 18 + i * 190, R_VENTANA.y + 98, 180, 38)


def rect_candidato(i: int) -> pygame.Rect:
    ancho = (R_VENTANA.width - 36 - 12 * (COLUMNAS - 1)) // COLUMNAS
    return pygame.Rect(R_VENTANA.x + 18 + i // FILAS * (ancho + 12), R_VENTANA.y + 148 + i % FILAS * 48, ancho, 42)


def abrir(estado: dict, a) -> None:
    estado['comparar'] = {'a': a, 'b': None, 'origen': 'plantilla', 'pagina': 0}


def cerrar(estado: dict) -> None:
    estado.pop('comparar', None)


def _mi_club(estado: dict, a):
    amis = (estado.get('amis_mio') or estado.get('amis_local')) if estado.get('team_contexto') == 'amistoso' else None
    return amis if any(x is a for x in getattr(amis, 'jugadores', None) or []) else estado.get('mi_equipo')


def candidatos(estado: dict) -> list:
    """(jugador, nombre del club) que se pueden poner al lado, según la pestaña elegida."""
    v = estado['comparar']
    mi = _mi_club(estado, v['a'])
    if v['origen'] == 'plantilla':
        lista = [(j, mi.nombre) for j in sorted(getattr(mi, 'jugadores', []), key=lambda j: -j.overall)]
    else:
        if 'favoritos' not in v:
            try:
                from alpha_football.negociacion import favoritos
                v['favoritos'] = [(j, getattr(c, 'nombre', 'Libre')) for j, c, _e in favoritos(estado)]
            except Exception as e:
                logger.error(f"No se pudieron leer los favoritos: {e}")
                v['favoritos'] = []
        lista = v['favoritos']
    return [(j, c) for j, c in lista if j is not v['a']]


def _pagina(estado: dict) -> tuple:
    """(los de la página, página, total de páginas)."""
    lista = candidatos(estado)
    n = max(1, (len(lista) + POR_PAGINA - 1) // POR_PAGINA)
    p = estado['comparar']['pagina'] = max(0, min(n - 1, estado['comparar']['pagina']))
    return lista[p * POR_PAGINA:(p + 1) * POR_PAGINA], p, n


def manejar_evento(estado: dict, ev) -> bool:
    """True si el evento es de la ventana (abierta, se queda con todos los clics y teclas)."""
    v = estado.get('comparar')
    if v is None:
        if _ficha is None or estado.get('texto_activo') or estado.get('ayuda_abierta'):
            return False
        if ((ev.type == pygame.KEYDOWN and ev.key == pygame.K_x) or
                (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and FJ.R_COMPARAR.collidepoint(ev.pos))):
            abrir(estado, _ficha)
            return True
        return False
    if ev.type == pygame.MOUSEWHEEL:
        return True
    if ev.type == pygame.KEYDOWN:
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            cerrar(estado)
        elif v['b'] is None and ev.key in (pygame.K_PAGEDOWN, pygame.K_PAGEUP):
            v['pagina'] += 1 if ev.key == pygame.K_PAGEDOWN else -1
        elif v['b'] is None and ev.key == pygame.K_TAB:
            v['origen'], v['pagina'] = 'favoritos' if v['origen'] == 'plantilla' else 'plantilla', 0
        return True
    if ev.type != pygame.MOUSEBUTTONDOWN:
        return False
    if ev.button in (4, 5):
        v['pagina'] += -1 if ev.button == 4 else 1
    elif ev.button == 1:
        _clic(estado, v, ev.pos)
    return True


def _clic(estado: dict, v: dict, pos) -> None:
    if R_CERRAR.collidepoint(pos) or not R_VENTANA.collidepoint(pos):
        cerrar(estado)
    elif v['b'] is not None:
        if R_CAMBIAR.collidepoint(pos):
            v['b'] = None
    elif R_PREV.collidepoint(pos):
        v['pagina'] -= 1
    elif R_NEXT.collidepoint(pos):
        v['pagina'] += 1
    else:
        for i, (clave, _t) in enumerate(ORIGENES):
            if rect_origen(i).collidepoint(pos):
                v['origen'], v['pagina'] = clave, 0
                return
        for i, (j, _c) in enumerate(_pagina(estado)[0]):
            if rect_candidato(i).collidepoint(pos):
                v['b'] = j
                return


# ════════════════════════════════════════════════════════════ datos de la comparación

def _potencial(a, b, fila) -> tuple:
    """El potencial va con niebla si uno de los dos acaba de subir de la cantera."""
    f = fila("Potencial", pot_orden(a), pot_orden(b), tope=99)
    return (f[0], pot_texto(a), pot_texto(b), *f[3:])


def filas(a, b) -> list:
    """[(nombre, texto de a, texto de b, ganador 0/1/None, fracción de a, fracción de b)]."""
    from alpha_football.negociacion import dinero_exacto

    def fila(nombre, va, vb, texto=str, tope=None, menos=False):
        na, nb = int(va or 0), int(vb or 0)
        gana = None if na == nb else int((nb > na) != menos)
        tope = tope or max(na, nb, 1)
        return (nombre, texto(va), texto(vb), gana, na / tope, nb / tope)
    out = [("Puesto", PS.puesto_de(a), PS.puesto_de(b), None, None, None),
           fila("Edad", a.edad, b.edad, tope=40, menos=True),
           fila("Media", a.overall, b.overall, tope=99),
           _potencial(a, b, fila)]
    out += [fila(nombre, getattr(a, attr, 0), getattr(b, attr, 0), tope=99) for attr, nombre in FJ.NOMBRE_ATRIBUTO]
    out += [fila("Valor", FJ._valor(a), FJ._valor(b), FJ.dinero_corto),
            fila("Sueldo al año", getattr(a, 'salario', 0), getattr(b, 'salario', 0), dinero_exacto, menos=True),
            fila("Contrato (años)", getattr(a, 'contrato_anios', 0), getattr(b, 'contrato_anios', 0))]
    return out


def remate(a, b) -> str:
    if a.overall == b.overall:
        return "Empate técnico. Que lo decida una moneda, o el primo del presidente."
    mejor, otro = (a, b) if a.overall > b.overall else (b, a)
    n = mejor.overall - otro.overall
    frases = ("{m} gana por {n}. {o} ya pidió revisión del VAR.",
              "{m} le saca {n} a {o}. Que no se lo cuente nadie.",
              "Con {n} de diferencia, {o} mejor se pide las aguas.",
              "{m}, por {n}. {o} dice que jugó lesionado toda la vida.") if n > 2 else (
              "Por un pelo: {m} le gana a {o} y ya se cree Balón de Oro.",)
    return frases[(a.id + b.id) % len(frases)].format(m=mejor.apellido, o=otro.apellido, n=n)


# ════════════════════════════════════════════════════════════ dibujo

def dibujar(screen, estado: dict) -> None:
    """Fin del cuadro: la ventana si está abierta; y anota si había una ficha grande debajo."""
    global _ficha, _cuadro_ficha
    _ficha, _cuadro_ficha = _cuadro_ficha, None
    v = estado.get('comparar')
    if v is None:
        return
    try:
        mouse = pygame.mouse.get_pos()
        M.ventana(screen, R_VENTANA, "Comparar jugadores")
        (_elegir if v['b'] is None else _lado_a_lado)(screen, estado, v, mouse)
        M.boton(screen, R_CERRAR, "CERRAR (Esc)", R_CERRAR.collidepoint(mouse), principal=True)
    except Exception as e:
        logger.error(f"No se pudo dibujar la comparación: {e}", exc_info=True)
        cerrar(estado)


def _elegir(screen, estado: dict, v: dict, mouse) -> None:
    a = v['a']
    M.texto(screen, f"¿Contra quién medimos a {a.nombre_completo}?", (R_VENTANA.x + 18, R_VENTANA.y + 74), 30, 'titulo',
            ancla='midleft', ancho=R_VENTANA.width - 36)
    M.pestanas(screen, [(c, t, rect_origen(i)) for i, (c, t) in enumerate(ORIGENES)], v['origen'], mouse)
    lista, p, n = _pagina(estado)
    for i, (j, club) in enumerate(lista):
        r = rect_candidato(i)
        navegacion.registrar(r, j.apellido)
        encima = r.collidepoint(mouse)
        pygame.draw.rect(screen, M.TINTA if encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 1)
        color = M.PAPEL if encima else M.TINTA
        M.texto(screen, j.overall, (r.x + 24, r.centery + 1), 30, 'titulo', color, 'center')
        FJ.chip_puesto(screen, (r.x + 48, r.centery - 12, 46, 24), PS.puesto_de(j))
        nombre = j.nombre_completo if v['origen'] == 'plantilla' else f"{j.nombre_completo}, {club}"
        M.texto(screen, nombre, (r.x + 104, r.centery), 18, 'negrita', color, 'midleft', r.width - 112, 14)
    if not lista:
        M.texto(screen, "Nadie por aquí", (R_VENTANA.centerx, R_VENTANA.centery - 20), 44, 'titulo', ancla='center')
        M.texto(screen, "Marca favoritos en el buscador (tecla F) y vuelve a presumirlos.",
                (R_VENTANA.centerx, R_VENTANA.centery + 22), 18, color=M.GRIS, ancla='center')
    if n > 1:
        M.boton(screen, R_PREV, "◀", R_PREV.collidepoint(mouse))
        M.boton(screen, R_NEXT, "▶", R_NEXT.collidepoint(mouse))
        M.texto(screen, f"{p + 1}/{n}", (R_VENTANA.centerx, R_PREV.centery), 18, 'negrita', ancla='center')


def _club_de(estado: dict, j) -> str:
    from alpha_football.ui.ficha_jugador import equipo_de
    mi = _mi_club(estado, j)
    eq = mi if any(x is j for x in getattr(mi, 'jugadores', None) or []) else equipo_de(j)
    return getattr(eq, 'nombre', 'Agente libre')


def _lado_a_lado(screen, estado: dict, v: dict, mouse) -> None:
    a, b = v['a'], v['b']
    y0 = R_VENTANA.y + 60
    lados = (pygame.Rect(R_VENTANA.x + 18, y0, 236, 250), pygame.Rect(R_VENTANA.right - 254, y0, 236, 250))
    for j, r in zip((a, b), lados):
        club = _club_de(estado, j)
        FJ._retrato(screen, r, j, None, club)
        for n, linea in enumerate((j.nombre, j.apellido)):
            M.texto(screen, linea, (r.centerx, r.bottom + 24 + n * 30), 28, 'titulo', ancla='center', ancho=r.width, minimo=14)
        M.texto(screen, club, (r.centerx, r.bottom + 86), 17, color=M.GRIS, ancla='center', ancho=r.width)

    cx = R_VENTANA.centerx
    for n, (nombre, ta, tb, gana, fa, fb) in enumerate(filas(a, b)):
        yc = y0 + 12 + n * 33
        M.texto(screen, nombre, (cx, yc), 16, 'negrita', ancla='center', ancho=124)
        for lado, (texto, frac) in enumerate(((ta, fa), (tb, fb))):
            signo = -1 if lado == 0 else 1
            suyo = gana == lado
            caja = pygame.Rect(0, yc - 13, 104, 26)
            caja.centerx = cx + signo * 118
            if suyo:
                pygame.draw.rect(screen, M.TINTA, caja)
            M.texto(screen, texto, caja.center, 18, 'negrita' if suyo else 'texto', M.PAPEL if suyo else M.TINTA, 'center',
                    caja.width - 6)
            if frac is None:
                continue
            largo = 122
            x = cx - 176 - largo if lado == 0 else cx + 176
            pygame.draw.rect(screen, M.TONO, (x, yc - 6, largo, 12))
            w = round(largo * max(0.0, min(1.0, frac)))
            pygame.draw.rect(screen, M.TINTA if suyo else M.PISTA, (x + largo - w if lado == 0 else x, yc - 6, w, 12))
    M.texto(screen, remate(a, b), (cx, R_CERRAR.y - 22), 20, 'negrita', ancla='center', ancho=R_VENTANA.width - 60)
    M.boton(screen, R_CAMBIAR, "CAMBIAR EL SEGUNDO", R_CAMBIAR.collidepoint(mouse), px=18)
