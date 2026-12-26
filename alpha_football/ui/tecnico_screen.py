# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Mi técnico: el editor de la cara de tu DT (Oficina, o al crear la carrera).
A la izquierda, cómo va quedando; en el medio, qué se cambia; a la derecha, las opciones dibujadas sobre su propia cara.
Nada se guarda hasta pulsar Guardar. Los datos viven en alpha_football/tecnico.py.
"""
from __future__ import annotations

import logging

import pygame

from alpha_football import tecnico as T
from alpha_football.ui import figuras_tinta as F, laminas as L, manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)

R_RETRATO = pygame.Rect(38, 82, 302, 340)               # la foto, dentro de su marco blanco
R_MARCO = pygame.Rect(24, 68, 330, 414)
R_AZAR = pygame.Rect(24, 500, 330, 42)
R_ORIGINAL = pygame.Rect(24, 550, 330, 42)
R_GUARDAR = pygame.Rect(24, 606, 330, 54)
R_CAMPOS = pygame.Rect(372, 66, 268, 620)
R_OPCIONES = pygame.Rect(658, 66, 598, 620)
R_VOLVER = pygame.Rect(M.R_VOLVER)
ALTO_CAMPO = R_CAMPOS.height / len(T.CAMPOS)
POR_CUADRO = 3                           # caras nuevas que se dibujan en cada cuadro: la rejilla se llena sin trabar el juego
_CARAS: dict = {}
_MAX_CARAS = 420


def rect_campo(i: int) -> pygame.Rect:
    y = R_CAMPOS.y + round(i * ALTO_CAMPO)
    return pygame.Rect(R_CAMPOS.x, y, R_CAMPOS.width, R_CAMPOS.y + round((i + 1) * ALTO_CAMPO) - y - 3)


def rects_opciones(n: int) -> list:
    """La rejilla más grande en la que caben `n` opciones."""
    zona = pygame.Rect(R_OPCIONES.x, R_OPCIONES.y + 44, R_OPCIONES.width, R_OPCIONES.height - 44)
    columnas = 2 if n <= 2 else 3 if n <= 9 else 4 if n <= 16 else 5 if n <= 35 else 6 if n <= 36 else 8
    filas = max(2, -(-n // columnas))
    w, h = zona.width // columnas, min(zona.height // filas, round(zona.width / columnas * 1.12))
    return [pygame.Rect(zona.x + (i % columnas) * w, zona.y + (i // columnas) * h, w - 6, h - 6) for i in range(n)]


def cara(f: dict, w: int, h: int, crear: bool = True):
    """Cabeza y hombros a w × h, con aire arriba para el peinado más alto. None si falta dibujarla y `crear` es falso."""
    r = T.rasgos_de(f)
    clave = (tuple(r.values()), w, h)
    s = _CARAS.get(clave)
    if s is None and crear:
        z = 2 if w > 200 else 3
        c = F.Lienzo((w * z, h * z), (z, 0, 0, z, 0, 0), round(5 * z))
        c.s.fill((*M.TONO, 255))
        F.busto(c, w / 2, h * .57, h / 275, L.tecnico_como(r))
        s = pygame.Surface((w, h))
        s.blit(pygame.transform.smoothscale(c.s, (w, h)), (0, 0))
        if len(_CARAS) >= _MAX_CARAS:
            _CARAS.clear()
        _CARAS[clave] = s
    return s


def _al_crear(estado: dict) -> bool:
    """¿Se abrió desde el alta de la carrera? Ahí todavía no hay partida donde guardar."""
    return estado.get('tecnico_retorno') == 'menu'


def _inicial(estado: dict) -> dict:
    if _al_crear(estado):
        return dict(estado.get('tecnico_borrador') or T.de_fabrica(str(estado.get('dt_nombre') or '').strip()))
    return T.ficha(estado)


def _salir(estado: dict) -> str:
    destino = estado.pop('tecnico_retorno', None) or 'league_screen'
    for k in ('tecnico_ficha', 'tecnico_campo', 'tecnico_salir', 'tecnico_antes'):
        estado.pop(k, None)
    return destino


def _guardar(estado: dict, f: dict) -> None:
    if _al_crear(estado):
        estado['tecnico_borrador'], estado['dt_empezar'] = dict(f), True        # el menú crea la carrera con esta cara
    else:
        T.guardar(estado, f)


def render(screen, estado: dict):
    mouse = pygame.mouse.get_pos()
    f = estado.get('tecnico_ficha')
    if not isinstance(f, dict):
        f = estado['tecnico_ficha'] = _inicial(estado)
        estado['tecnico_antes'], estado['tecnico_campo'] = dict(f), 'pelo'
    nombre = str(estado.get('dt_nombre') or '').strip() or "Tu técnico"
    clic, volver = None, False
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            return 'quit'
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            clic = ev.pos
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                volver = True
            elif ev.key == pygame.K_a:
                clic = R_AZAR.center
            elif ev.key == pygame.K_g:
                clic = R_GUARDAR.center
    campos = [c for c, _r, _v in T.CAMPOS]
    campo = estado.get('tecnico_campo') if estado.get('tecnico_campo') in campos else 'pelo'
    _c, rotulo, valores = T.CAMPOS[campos.index(campo)]
    casillas = rects_opciones(len(valores))
    if clic:
        antes = dict(f)
        if R_VOLVER.collidepoint(clic):
            volver = True
        elif R_GUARDAR.collidepoint(clic):
            _guardar(estado, f)
            return _salir(estado)
        elif R_AZAR.collidepoint(clic):
            f.update(T.al_azar())
        elif R_ORIGINAL.collidepoint(clic):
            f.update(T.de_fabrica(str(estado.get('dt_nombre') or '').strip()))
        for i, c in enumerate(campos):
            if rect_campo(i).collidepoint(clic):
                campo = estado['tecnico_campo'] = c
                _c, rotulo, valores = T.CAMPOS[i]
                casillas = rects_opciones(len(valores))
                clic = None
                break
        for (v, _n), r in zip(valores, casillas):
            if clic and r.collidepoint(clic):
                f[campo] = v
        if f != antes:
            estado.pop('tecnico_salir', None)
    cambios = f != estado.get('tecnico_antes')
    if volver and _al_crear(estado):                 # vuelve al nombre sin perder lo que llevaba
        estado['tecnico_borrador'] = dict(f)
        return _salir(estado)
    if volver:
        if not cambios or estado.get('tecnico_salir'):
            return _salir(estado)
        estado['tecnico_salir'] = True               # la primera vez avisa; la segunda sale sin guardar

    # ---- dibujo
    mundo.fondo(screen, O.SECCION)
    detalle = "Tienes cambios sin guardar: vuelve a pulsar para salir sin ellos" if estado.get('tecnico_salir') else nombre
    mundo.cabecera(screen, O.SECCION, "La cara de tu técnico" if _al_crear(estado) else "Mi técnico", mouse, detalle,
                   None if _al_crear(estado) else estado.get('mi_equipo'))
    O.torcida(screen, R_MARCO.inflate(-6, -4), O.HUESO, -6)
    mundo.hoja(screen, O.SECCION, R_MARCO)
    screen.blit(cara(f, *R_RETRATO.size), R_RETRATO)
    O.cinta_adhesiva(screen, R_MARCO.centerx, R_MARCO.y, 90, 5)
    O.titular(screen, nombre, (R_RETRATO.x, R_RETRATO.bottom + 8, R_RETRATO.width - 84, 44), 30, 2, minimo=15)
    M.texto(screen, f"{f['edad']} años", (R_RETRATO.right, R_RETRATO.bottom + 31), 20, 'negrita', O.CAFE, 'midright', 80)
    M.boton(screen, R_AZAR, "Al azar", R_AZAR.collidepoint(mouse))
    M.boton(screen, R_ORIGINAL, "Volver al original", R_ORIGINAL.collidepoint(mouse))
    M.boton(screen, R_GUARDAR, "Empezar carrera" if _al_crear(estado) else "Guardar", R_GUARDAR.collidepoint(mouse), principal=True, px=26)
    M.texto(screen, "Luego la cambias en Oficina." if _al_crear(estado) else "Sale en las noticias y en las ruedas de prensa.", (R_GUARDAR.centerx, R_GUARDAR.bottom + 20), 16, 'negrita', M.TINTA, 'center',
            R_GUARDAR.width, MC.minimo())

    for i, (c, r_campo, _v) in enumerate(T.CAMPOS):
        r, sel = rect_campo(i), c == campo
        encima = r.collidepoint(mouse)
        navegacion.registrar(r, r_campo)
        O.tira(screen, r, sel, encima, O.CREMA, 12)
        d = M.texto(screen, r_campo, (r.x + 10, r.centery), 16, 'negrita', M.TINTA, 'midleft', 160, MC.minimo())
        M.texto(screen, T.nombre_opcion(c, f[c]), (r.right - 8, r.centery), 15, 'texto', O.CAFE, 'midright', r.right - d.right - 16, MC.minimo())

    mundo.cinta(screen, rotulo, R_OPCIONES.x, R_OPCIONES.y, M.TINTA, 26)
    faltan = POR_CUADRO
    for (v, n), r in zip(valores, casillas):
        elegido, encima = f[campo] == v, r.collidepoint(mouse)
        navegacion.registrar(r, f"{rotulo}: {n}")
        if campo == 'edad':
            M.boton(screen, r, n, encima, marcado=elegido, px=22, registrar=False)
            continue
        pie = 24 if r.height > 80 else 20
        suya, tam = dict(f, **{campo: v}), (r.width, r.height - pie)
        img = cara(suya, *tam, crear=False)
        if img is None and faltan:
            img, faltan = cara(suya, *tam), faltan - 1
        if img is None:
            pygame.draw.rect(screen, M.TONO, r)
        else:
            screen.blit(img, r)
        q = pygame.Rect(r.x, r.bottom - pie, r.width, pie)
        pygame.draw.rect(screen, O.NOTA if elegido else M.TINTA if encima else O.CREMA, q)
        M.texto(screen, n, q.center, 15, 'negrita', M.PAPEL if encima and not elegido else M.TINTA, 'center', r.width - 4, MC.minimo())
        pygame.draw.rect(screen, M.ROJO if elegido else M.TINTA, r, 4 if elegido else 2)
    return None
