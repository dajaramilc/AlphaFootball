# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — La economía de tu carrera: holgada, realista o estricta.
Sale una vez, al llegar a la oficina en una carrera que todavía no eligió (nueva o empezada antes de la 0.6.0.4).
Se escoge una hoja y se firma abajo. VOLVER la deja para la próxima vez que se cargue la partida.
Las reglas y las cifras salen de economia.MODOS.
"""
from __future__ import annotations

import logging

import pygame

from alpha_football import economia as ECO, sonidos
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)

ORDEN = ('holgada', 'realista', 'estricta')
NIVEL = {'holgada': "Para jugar tranquilo", 'realista': "La que recomendamos", 'estricta': "Para sufrir"}
R_HOJAS = {m: pygame.Rect(32 + i * 412, 92, 392, 476) for i, m in enumerate(ORDEN)}
R_FIRMAR = pygame.Rect(864, 616, 384, 58)
R_VOLVER = pygame.Rect(M.R_VOLVER)


def toca(estado: dict) -> bool:
    """¿Hay que preguntar ya? Espera a que la oficina haya puesto contratos y objetivo."""
    dc = estado.get('datos_carrera') or {}
    return bool(ECO.pendiente(estado) and dc.get('objetivo') and not estado.get('_economia_luego'))


def recien_empezada(estado: dict) -> bool:
    return int(estado.get('temporada', 1) or 1) == 1 and not any(p.jugado for p in estado['liga'].calendario)


def _previa(estado: dict, modo: str) -> tuple:
    """(caja de hoy, caja que queda). Se calcula una vez por modo."""
    hoy = int(estado['mi_equipo'].balance)
    if modo == 'holgada' or recien_empezada(estado):
        return hoy, hoy
    guardadas = estado.setdefault('_economia_previa', {})
    if modo not in guardadas:
        guardadas[modo] = ECO.vista_previa({k: v for k, v in estado.items() if not k.startswith('_')}, modo).get(f'caja_{modo}', hoy)
    return hoy, int(guardadas[modo])


def _firmar(estado: dict, modo: str) -> bool:
    if modo == 'holgada' or recien_empezada(estado):
        ECO.elegir(estado, modo)
        hecho = True
    else:
        hecho = ECO.convertir(estado, modo=modo)
    if hecho:
        for k in ('_economia_previa', '_economia_modo', '_economia_msg'):
            estado.pop(k, None)
        sonidos.tocar('firma')
    return hecho


def render(screen, estado: dict):
    mouse = pygame.mouse.get_pos()
    modo = estado.get('_economia_modo') if estado.get('_economia_modo') in ORDEN else 'realista'
    clic = None
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            return 'quit'
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            clic = ev.pos
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            clic = R_VOLVER.center
        elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            clic = R_HOJAS[ORDEN[ev.key - pygame.K_1]].center
    if clic:
        if R_VOLVER.collidepoint(clic):
            estado['_economia_luego'] = True
            return 'league_screen'
        if R_FIRMAR.collidepoint(clic):
            if _firmar(estado, modo):
                return 'league_screen'
            estado['_economia_msg'] = "No se pudo cambiar la economía. Tu partida sigue igual."
        for m, r in R_HOJAS.items():
            if r.collidepoint(clic):
                modo = estado['_economia_modo'] = m

    mundo.fondo(screen, O.SECCION)
    mundo.cabecera(screen, O.SECCION, "Las cuentas del club", mouse, "Elige cómo se maneja la plata", estado.get('mi_equipo'))
    for i, m in enumerate(ORDEN):
        r, ficha, sel = R_HOJAS[m], ECO.MODOS[m], m == modo
        encima = r.collidepoint(mouse)
        navegacion.registrar(r, ficha['nombre'])
        if sel:
            O.torcida(screen, r.inflate(6, 6), M.ROJO, (-5, 4, 6)[i])
        mundo.hoja(screen, O.SECCION, r)
        pygame.draw.rect(screen, M.ROJO if sel else M.TINTA, r, 5 if sel else 4 if encima else 2)
        pygame.draw.rect(screen, M.ROJO if sel else M.TINTA, (r.x, r.y, r.width, 64))
        M.texto(screen, ficha['nombre'], (r.x + 20, r.y + 34), 42, 'titulo', M.PAPEL, 'midleft', 210)
        M.texto(screen, NIVEL[m], (r.right - 16, r.y + 34), 16, 'negrita', M.PAPEL, 'midright', 160, MC.minimo())
        y = M.parrafo(screen, ficha['frase'], (r.x + 20, r.y + 82, r.width - 40, 76), 20, 'negrita') + 14
        for regla in ficha['reglas']:
            pygame.draw.rect(screen, M.ROJO, (r.x + 20, y + 7, 9, 9))
            y = M.parrafo(screen, regla, (r.x + 40, y, r.width - 60, 80), 18) + 11
        if sel:
            O.sello(screen, "Elegida", (r.right - 82, r.bottom - 40), 28)

    hoy, queda = _previa(estado, modo)
    if estado.get('_economia_msg'):
        nota, color = estado['_economia_msg'], M.ROJO
    elif queda != hoy:
        nota, color = f"Tu caja pasa de {MC.M_dinero(hoy)} a {MC.M_dinero(queda)}, porque ahí la plata vale distinto.", M.ROJO
    else:
        nota, color = f"Tu caja sigue en {MC.M_dinero(hoy)}.", M.TINTA
    pie = pygame.Rect(32, 610, 804, 70)
    mundo.hoja(screen, O.SECCION, pie)
    M.texto(screen, nota, (pie.x + 18, pie.y + 23), 20, 'negrita', color, 'midleft', pie.width - 36, MC.minimo())
    M.texto(screen, "De la estricta no hay regreso en esta carrera." if modo == 'estricta' else "Queda fija para esta carrera.",
            (pie.x + 18, pie.y + 49), 17, 'texto', M.TINTA, 'midleft', pie.width - 36, MC.minimo())
    M.boton(screen, R_FIRMAR, f"Firmar la {ECO.MODOS[modo]['nombre'].lower()}", R_FIRMAR.collidepoint(mouse), principal=True, px=26)
    return None
