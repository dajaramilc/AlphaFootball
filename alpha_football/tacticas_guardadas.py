# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Tres tácticas guardadas
Formación, estilo, mentalidad, once (por jugador) y cobradores, en datos_carrera['tacticas'] para que viajen
con la partida. `aplicar(estado, n)` las pone sobre la alineación: la usa Dirección y la podrá usar el partido
antes de empezar (no lleva la cuenta de los cambios de un partido en marcha).
"""
from __future__ import annotations

import logging
from typing import Optional

from alpha_football import formaciones as F, posiciones as PS
from alpha_football.sanciones import sancionado

logger = logging.getLogger(__name__)

TOTAL = 3
LARGO_NOMBRE = 24


def _vacia(n: int) -> dict:
    return {'nombre': f"Táctica {n + 1}", 'once': []}


def listar(estado: dict) -> list:
    """Las tres casillas; las libres traen `once` vacío. Aguanta partidas viejas y datos rotos."""
    guardadas = (estado.get('datos_carrera') or {}).get('tacticas')
    guardadas = guardadas if isinstance(guardadas, list) else []
    salida = []
    for n in range(TOTAL):
        t = guardadas[n] if n < len(guardadas) and isinstance(guardadas[n], dict) else {}
        salida.append({**_vacia(n), **t, 'once': t.get('once') if isinstance(t.get('once'), list) else []})
    return salida


def _escribir(estado: dict, n: int, datos: dict) -> None:
    todas = listar(estado)
    todas[n] = datos
    if not isinstance(estado.get('datos_carrera'), dict):
        estado['datos_carrera'] = {}
    estado['datos_carrera']['tacticas'] = todas


def renombrar(estado: dict, n: int, nombre: str) -> None:
    nombre = ' '.join(str(nombre or '').split())[:LARGO_NOMBRE]
    _escribir(estado, n, {**listar(estado)[n], 'nombre': nombre or _vacia(n)['nombre']})


def _alineacion(estado: dict, equipo):
    alin = estado.get('alineacion_activa') or getattr(equipo, 'alineacion_activa', None)
    if alin is None:
        from alpha_football.models import alineacion_por_defecto
        alin = alineacion_por_defecto(equipo)
    estado['alineacion_activa'] = equipo.alineacion_activa = alin
    return alin


def guardar(estado: dict, n: int) -> None:
    """Guarda en la casilla n lo que hay puesto ahora (conserva el nombre)."""
    mi = estado['mi_equipo']
    alin = _alineacion(estado, mi)
    once = [mi.jugadores[i] for i in alin.titulares if 0 <= i < len(mi.jugadores)]
    _escribir(estado, n, {
        'nombre': listar(estado)[n]['nombre'], 'formacion': alin.formacion, 'estilo': mi.estilo_dt,
        'mentalidad': getattr(mi, 'mentalidad', 'normal'), 'ordenes': dict(getattr(mi, 'ordenes', None) or {}),
        'once': [[j.id, j.nombre_completo] for j in once],
        'cobra_libres': getattr(mi, 'cobra_libres', 0), 'cobra_corners': getattr(mi, 'cobra_corners', 0)})


def _buscar(jugadores: list, jid, nombre: str, usados: set) -> Optional[int]:
    """El índice del jugador guardado: por id y nombre; si cambió el id, por nombre."""
    libres = [i for i in range(len(jugadores)) if i not in usados]
    return next((i for i in libres if jugadores[i].id == jid and jugadores[i].nombre_completo == nombre),
                next((i for i in libres if jugadores[i].nombre_completo == nombre), None))


def _puede(j) -> bool:
    return getattr(j, 'lesion_dias', 0) <= 0 and not sancionado(j)


def aplicar(estado: dict, n: int) -> Optional[list]:
    """Pone la táctica n. None si la casilla está vacía; si no, los avisos de quién entra por quién."""
    t = listar(estado)[n]
    mi = estado.get('mi_equipo')
    if mi is None or not t['once']:
        return None
    jugadores = mi.jugadores
    alin = _alineacion(estado, mi)
    formacion = t.get('formacion') if F.existe(t.get('formacion', '')) else F.FORMACION_DEFECTO
    detalle = F.puestos_detalle(formacion)

    once, usados, faltan = [None] * len(detalle), set(), {}
    for k, guardado in enumerate(t['once'][:len(detalle)]):
        try:
            jid, nombre = guardado
        except (TypeError, ValueError):
            continue
        i = _buscar(jugadores, jid, nombre, usados)
        if i is None:
            faltan[k] = f"{nombre} ya no está"
        elif not _puede(jugadores[i]):
            faltan[k] = f"{nombre} no puede jugar"
        else:
            once[k] = i
            usados.add(i)

    vacios = [(k, p) for k, p in enumerate(detalle) if once[k] is None]
    libres = [i for i, j in enumerate(jugadores) if i not in usados and _puede(j)]
    for k, i in F.cubrir(vacios, libres, jugadores, lambda j: j.overall).items():
        once[k] = i
    avisos = [f"{motivo}: entra {jugadores[once[k]].apellido} de {PS.puesto_de(jugadores[once[k]])}"
              if once[k] is not None else f"{motivo} y no hay quién lo cubra" for k, motivo in faltan.items()]

    alin.formacion = formacion
    alin.titulares = [i for i in once if i is not None]
    F.normalizar_convocados(alin, jugadores)
    mi.estilo_dt = t.get('estilo') or mi.estilo_dt
    mi.mentalidad = t.get('mentalidad') or 'normal'
    if 'ordenes' in t:
        from alpha_football.ordenes import limpias
        mi.ordenes = limpias(t['ordenes'])
    ids = {j.id for j in jugadores}
    for atributo in ('cobra_libres', 'cobra_corners'):
        setattr(mi, atributo, t.get(atributo) if t.get(atributo) in ids else 0)
    return avisos
