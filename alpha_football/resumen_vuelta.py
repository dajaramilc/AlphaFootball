# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Resumen al volver
`donde_ibas(estado)`: las líneas de la ventana al cargar una partida. `foto` y `que_paso`: qué cambió entre dos
momentos cuando pasaron varios días (resultados, lesiones, ofertas, fichajes; máximo 6 líneas). Sin pygame.
"""
from __future__ import annotations

import logging
from datetime import date

from alpha_football import calendario as CAL
from alpha_football import pendientes
from alpha_football.energia import texto_lesion

logger = logging.getLogger(__name__)

MAX_LINEAS = 6
DIAS_MINIMOS = 2          # desde cuántos días de golpe vale la pena contarlo


def _nombres(lista: list, n: int = 3) -> str:
    return ", ".join(lista[:n]) + (f" y {len(lista) - n} más" if len(lista) > n else "")


def _verbo(ev: dict) -> str:
    return "Ganaste" if ev['gf'] > ev['gc'] else "Perdiste" if ev['gf'] < ev['gc'] else "Empataste"


def _marcador(ev: dict) -> str:
    return f"{_verbo(ev)} {ev['gf']}-{ev['gc']} {'contra' if ev['local'] else 'en casa de'} {ev['rival']}"


def _puesto(estado: dict) -> str:
    liga, mi = estado['liga'], estado['mi_equipo']
    orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
    n = next((i for i, e in enumerate(orden, 1) if e.id == mi.id), 0)
    if not n:
        return ""
    if not any(e.pj for e in liga.equipos):
        return "La tabla está en blanco: todos sois campeones"
    return f"Vas {n}º de {len(orden)}, con {mi.puntos} puntos"


def donde_ibas(estado: dict) -> list:
    """[(rótulo, texto)] de «Dónde ibas»."""
    lineas = []
    try:
        eventos = CAL.eventos_user(estado)
        jugados = [e for e in eventos if e['jugado']]
        lineas.append(("Último", _marcador(jugados[-1]) if jugados else "Todavía no has jugado: invicto"))
        puesto = _puesto(estado)
        if puesto:
            lineas.append(("Tabla", puesto))
        prox = next((e for e in eventos if not e['jugado']), None)
        lineas.append(("Próximo", f"{'Contra' if prox['local'] else 'En casa de'} {prox['rival']}, "
                                  f"{CAL.texto_fecha(prox['fecha'], False)}" if prox else "Sin partidos a la vista"))
    except Exception as e:
        logger.error(f"Resumen: no se pudo armar «Dónde ibas»: {e}")
    lista = pendientes.listar(estado)
    for i, p in enumerate(lista[:3]):
        lineas.append(("Pendiente" if i == 0 else "", p['texto']))
    if len(lista) > 3:
        lineas.append(("", f"y {len(lista) - 3} más en Inicio"))
    return lineas


def foto(estado: dict) -> dict:
    """Lo que hace falta recordar para saber después qué cambió."""
    from alpha_football import dias
    mi = estado['mi_equipo']
    return {'partida': (estado.get('slot_activo'), getattr(mi, 'nombre', ''), estado.get('temporada', 1)),
            'dia': dias.hoy(estado).isoformat(),
            'jugados': {e['clave'] for e in CAL.eventos_user(estado) if e['jugado']},
            'lesionados': {j.id for j in mi.jugadores if getattr(j, 'lesion_dias', 0) > 0},
            'plantilla': {j.id: j.apellido for j in mi.jugadores},
            'ofertas': [_clave_oferta(o) for o in estado.get('ofertas_recibidas') or []]}


def _clave_oferta(o: dict) -> tuple:
    return (getattr(o.get('jugador'), 'id', None), getattr(o.get('comprador'), 'nombre', ''))


def dias_entre(antes: dict, despues: dict) -> int:
    return (date.fromisoformat(despues['dia']) - date.fromisoformat(antes['dia'])).days


def que_paso(estado: dict, antes: dict) -> list:
    """[(rótulo, texto)] de lo que pasó desde la foto `antes`: máximo 6 líneas."""
    mi = estado['mi_equipo']
    lineas = []
    partidos = [e for e in CAL.eventos_user(estado) if e['jugado'] and e['clave'] not in antes['jugados']]
    if len(partidos) > 2:
        g = sum(e['gf'] > e['gc'] for e in partidos)
        p = sum(e['gf'] < e['gc'] for e in partidos)
        lineas.append(("Partidos", f"{len(partidos)} jugados: {g} ganados, {len(partidos) - g - p} empatados, "
                                   f"{p} perdidos"))
        lineas.append(("El último", _marcador(partidos[-1])))
    else:
        lineas += [("Partido", _marcador(e)) for e in partidos]
    lesiones = [f"{j.apellido} ({texto_lesion(j.lesion_dias, corto=True)})" for j in mi.jugadores
                if getattr(j, 'lesion_dias', 0) > 0 and j.id not in antes['lesionados'] and j.id in antes['plantilla']]
    if lesiones:
        lineas.append(("Enfermería", _nombres(lesiones)))
    ofertas = [o for o in estado.get('ofertas_recibidas') or [] if _clave_oferta(o) not in antes['ofertas']]
    if ofertas:
        quienes = [getattr(o.get('jugador'), 'apellido', 'alguien') for o in ofertas]
        lineas.append(("Ofertas", f"Te preguntan por {_nombres(quienes)}"))
    ahora = {j.id: j.apellido for j in mi.jugadores}
    llegan = [n for i, n in ahora.items() if i not in antes['plantilla']]
    salen = [n for i, n in antes['plantilla'].items() if i not in ahora]
    if llegan:
        lineas.append(("Llegan", _nombres(llegan)))
    if salen:
        lineas.append(("Se van", _nombres(salen)))
    return lineas[:MAX_LINEAS]
