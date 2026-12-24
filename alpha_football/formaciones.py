# -*- coding: utf-8 -*-
"""
Alpha Football v0.7 — REGISTRO DE FORMACIONES.

Fuente única de verdad para las formaciones jugables. Cada formación define:
  - cuotas: cuántos jugadores por posición (POR/DEF/MED/DEL) deben alinearse.
  - posiciones: 11 coordenadas relativas (x_frac, y_frac) para dibujar el campo
    (mismo convenio que el antiguo POSICIONES_CAMPO_433: y≈0.88 es el arquero,
    y≈0.22 son los delanteros). Ordenadas POR → DEF → MED → DEL.
  - pref: la táctica (estilo_dt) con la que la formación rinde mejor (sinergia).

Lo usan team_screen (selector + campo + validación), engine (sinergia) y
match_screen (menú táctico). Acceso resiliente vía helpers con fallback a 4-3-3.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)
from alpha_football.sanciones import sancionado as _sancionado  # noqa: E402  sanción de la competición que se juega
from alpha_football import posiciones as _P  # noqa: E402

# Cada entrada: {"cuotas": {...}, "posiciones": [(x,y)*11], "afines": [estilo_dt, ...]}
# v4.7.0: hasta 4 tácticas afines por formación (la 1ª es la principal).
FORMACIONES: dict[str, dict] = {
    "4-3-3": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 3, "DEL": 3},
        "afines": ["anchelottismo", "kloppismo", "cruyffismo", "fullbackismo"],
        "posiciones": [
            (0.50, 0.88),                                              # POR
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),   # DEF
            (0.25, 0.46), (0.50, 0.46), (0.75, 0.46),                 # MED
            (0.22, 0.24), (0.50, 0.24), (0.78, 0.24),                 # DEL
        ],
    },
    "4-4-2": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
        "afines": ["anchelottismo", "choloismo", "haramball"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.16, 0.46), (0.39, 0.46), (0.61, 0.46), (0.84, 0.46),
            (0.35, 0.29), (0.65, 0.24),
        ],
    },
    "4-3-2-1": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 5, "DEL": 1},
        "afines": ["cruyffismo", "artetismo", "anchelottismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.25, 0.52), (0.50, 0.52), (0.75, 0.52),                 # MED base
            (0.38, 0.34), (0.62, 0.34),                               # MED ofensivos
            (0.50, 0.18),                                             # DEL
        ],
    },
    "5-4-1": {
        "cuotas": {"POR": 1, "DEF": 5, "MED": 4, "DEL": 1},
        "afines": ["haramball", "choloismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.12, 0.70), (0.31, 0.70), (0.50, 0.70), (0.69, 0.70), (0.88, 0.70),
            (0.16, 0.46), (0.39, 0.46), (0.61, 0.46), (0.84, 0.46),
            (0.50, 0.22),
        ],
    },
    "3-5-2": {
        "cuotas": {"POR": 1, "DEF": 3, "MED": 5, "DEL": 2},
        "afines": ["cruyffismo", "fullbackismo", "choloismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.27, 0.70), (0.50, 0.70), (0.73, 0.70),
            (0.12, 0.47), (0.32, 0.47), (0.50, 0.47), (0.68, 0.47), (0.88, 0.47),
            (0.35, 0.29), (0.65, 0.24),
        ],
    },
    "3-4-1-2": {
        "cuotas": {"POR": 1, "DEF": 3, "MED": 5, "DEL": 2},
        "afines": ["haramball", "fullbackismo", "choloismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.27, 0.70), (0.50, 0.70), (0.73, 0.70),
            (0.16, 0.50), (0.39, 0.50), (0.61, 0.50), (0.84, 0.50),   # MED base
            (0.50, 0.34),                                             # enganche
            (0.35, 0.20), (0.65, 0.20),
        ],
    },
    "4-2-4": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 2, "DEL": 4},
        "afines": ["flickismo", "kloppismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.35, 0.47), (0.65, 0.47),
            (0.16, 0.24), (0.39, 0.24), (0.61, 0.24), (0.84, 0.24),
        ],
    },
    # v4.6.0: 10 formaciones más; con ellas cada una de las 9 tácticas tiene formación preferida.
    "4-2-2-2": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
        "afines": ["flickismo", "anchelottismo", "kloppismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.38, 0.50), (0.62, 0.50),                               # doble pivote
            (0.22, 0.34), (0.78, 0.34),                               # mediapuntas abiertos
            (0.38, 0.20), (0.62, 0.20),
        ],
    },
    "4-2-3-1": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 5, "DEL": 1},
        "afines": ["kloppismo", "anchelottismo", "flickismo", "artetismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.38, 0.50), (0.62, 0.50),
            (0.20, 0.34), (0.50, 0.34), (0.80, 0.34),
            (0.50, 0.18),
        ],
    },
    "3-4-3": {
        "cuotas": {"POR": 1, "DEF": 3, "MED": 4, "DEL": 3},
        "afines": ["kloppismo", "flickismo", "fullbackismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.27, 0.70), (0.50, 0.70), (0.73, 0.70),
            (0.12, 0.47), (0.39, 0.47), (0.61, 0.47), (0.88, 0.47),
            (0.22, 0.24), (0.50, 0.24), (0.78, 0.24),
        ],
    },
    "4-1-4-1": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 5, "DEL": 1},
        "afines": ["artetismo", "cruyffismo", "choloismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.50, 0.54),                                             # pivote
            (0.16, 0.38), (0.39, 0.38), (0.61, 0.38), (0.84, 0.38),
            (0.50, 0.20),
        ],
    },
    "4-1-2-1-2": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 4, "DEL": 2},
        "afines": ["artetismo", "cruyffismo", "anchelottismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.50, 0.56),                                             # rombo
            (0.30, 0.46), (0.70, 0.46),
            (0.50, 0.34),
            (0.35, 0.20), (0.65, 0.20),
        ],
    },
    "4-4-1-1": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 5, "DEL": 1},
        "afines": ["choloismo", "haramball", "anchelottismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.16, 0.50), (0.39, 0.50), (0.61, 0.50), (0.84, 0.50),
            (0.50, 0.37),                                             # segundo punta
            (0.50, 0.17),
        ],
    },
    "5-3-2": {
        "cuotas": {"POR": 1, "DEF": 5, "MED": 3, "DEL": 2},
        "afines": ["choloismo", "haramball", "fullbackismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.12, 0.70), (0.31, 0.70), (0.50, 0.70), (0.69, 0.70), (0.88, 0.70),
            (0.25, 0.47), (0.50, 0.47), (0.75, 0.47),
            (0.35, 0.29), (0.65, 0.24),
        ],
    },
    "4-2-1-3": {
        "cuotas": {"POR": 1, "DEF": 4, "MED": 3, "DEL": 3},
        "afines": ["dezerbismo", "flickismo", "fullbackismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.18, 0.68), (0.39, 0.68), (0.61, 0.68), (0.82, 0.68),
            (0.29, 0.50), (0.71, 0.50),
            (0.50, 0.38),
            (0.20, 0.17), (0.50, 0.17), (0.80, 0.17),
        ],
    },
    "3-2-4-1": {
        "cuotas": {"POR": 1, "DEF": 3, "MED": 6, "DEL": 1},
        "afines": ["dezerbismo", "artetismo", "cruyffismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.27, 0.70), (0.50, 0.70), (0.73, 0.70),
            (0.38, 0.50), (0.62, 0.50),                               # doble pivote
            (0.12, 0.34), (0.37, 0.34), (0.63, 0.34), (0.88, 0.34),
            (0.50, 0.18),
        ],
    },
    "3-4-2-1": {
        "cuotas": {"POR": 1, "DEF": 3, "MED": 6, "DEL": 1},
        "afines": ["fullbackismo", "dezerbismo", "kloppismo"],
        "posiciones": [
            (0.50, 0.88),
            (0.27, 0.70), (0.50, 0.70), (0.73, 0.70),
            (0.12, 0.52), (0.37, 0.52), (0.63, 0.52), (0.88, 0.52),   # carrileros y doble pivote
            (0.35, 0.30), (0.65, 0.30),                               # interiores por dentro
            (0.50, 0.18),
        ],
    },
}

FORMACION_DEFECTO = "4-3-3"


# Los 11 puestos exactos de cada formación, en el mismo orden que sus coordenadas.
_DETALLE = {
    "4-3-3": "POR LI DFC DFC LD MC MCD MC EI DC ED",
    "4-4-2": "POR LI DFC DFC LD MI MCD MC MD SD DC",
    "4-3-2-1": "POR LI DFC DFC LD MC MCD MC MCO MCO DC",
    "5-4-1": "POR CAI DFC DFC DFC CAD MI MCD MC MD DC",
    "3-5-2": "POR DFC DFC DFC MI MC MCD MC MD SD DC",
    "3-4-1-2": "POR DFC DFC DFC MI MCD MC MD MCO DC DC",
    "4-2-4": "POR LI DFC DFC LD MCD MC EI DC DC ED",
    "4-2-2-2": "POR LI DFC DFC LD MCD MC MI MD DC DC",
    "4-2-3-1": "POR LI DFC DFC LD MCD MC MI MCO MD DC",
    "3-4-3": "POR DFC DFC DFC MI MCD MC MD EI DC ED",
    "4-1-4-1": "POR LI DFC DFC LD MCD MI MC MC MD DC",
    "4-1-2-1-2": "POR LI DFC DFC LD MCD MC MC MCO DC DC",
    "4-4-1-1": "POR LI DFC DFC LD MI MCD MC MD MCO DC",
    "5-3-2": "POR CAI DFC DFC DFC CAD MC MCD MC SD DC",
    "4-2-1-3": "POR LI DFC DFC LD MCD MC MCO EI DC ED",
    "3-2-4-1": "POR DFC DFC DFC MCD MC MI MCO MCO MD DC",
    "3-4-2-1": "POR DFC DFC DFC MI MCD MC MD MCO MCO DC",
}


# Precalculado: se consulta varias veces por partido
_DETALLE_T = {f: tuple(v.split()) for f, v in _DETALLE.items()}
_LINEAS_T = {f: tuple(p for p, n in d["cuotas"].items() for _ in range(n))[:11] for f, d in FORMACIONES.items()}


def puestos_detalle(formacion: str) -> list[str]:
    """Puesto exacto (LD, MCO…) de cada slot (fallback a 4-3-3)."""
    return list(_DETALLE_T.get(formacion) or _DETALLE_T[FORMACION_DEFECTO])


def _repartir(slots: list, cands: list, jugadores: list, puntaje) -> dict:
    """
    {slot: índice} que maximiza la suma de puntaje × rendimiento. `slots` = [(k, puesto)].
    `cands` va del preferido al menos: en empate gana el primero.
    """
    if not slots or not cands:
        return {}
    n = min(len(slots), len(cands))
    pts = {i: puntaje(jugadores[i]) for i in cands}
    valor = {(i, k): pts[i] * _P.rendimiento(jugadores[i], p) for i in cands for k, p in slots}
    # Solo pueden entrar los n mejores de algún slot
    utiles = set()
    for k, _ in slots:
        utiles.update(sorted(cands, key=lambda i: -valor[(i, k)])[:len(slots)])
    mejor = {0: (0, 0.0, ())}    # máscara de slots ocupados: (cuántos, total, pares)
    for i in cands:
        if i not in utiles:
            continue
        for m, (c, t, pares) in list(mejor.items()):
            for b, (k, _) in enumerate(slots):
                if m & (1 << b):
                    continue
                nuevo = (c + 1, t + valor[(i, k)], pares + ((k, i),))
                m2 = m | (1 << b)
                if m2 not in mejor or nuevo[1] > mejor[m2][1] + 1e-9:
                    mejor[m2] = nuevo
    return dict(max((v for v in mejor.values() if v[0] == n), key=lambda v: v[1])[2])


def cubrir(vacios: list, libres: list, jugadores: list, puntaje) -> dict:
    """
    {slot: índice} para huecos [(k, puesto)]: cada uno para quien más rinda ahí. Portero en el campo
    o jugador de campo en el arco solo si no hay otra.
    """
    res: dict = {}
    es_por = lambda i: getattr(jugadores[i], 'posicion', '') == 'POR'   # noqa: E731
    for en_arco, propios in ((False, True), (True, True), (False, False), (True, False)):
        slots = [(k, p) for k, p in vacios if (p == 'POR') == en_arco and k not in res]
        cands = [i for i in libres if i not in res.values() and es_por(i) == (en_arco if propios else not en_arco)]
        res.update(_repartir(slots, cands, jugadores, puntaje))
    return res


def lista_formaciones() -> list[str]:
    """Devuelve los nombres de formación en orden estable para los selectores."""
    return list(FORMACIONES.keys())


def existe(formacion: str) -> bool:
    return formacion in FORMACIONES


def cuotas(formacion: str) -> dict[str, int]:
    """Cuotas por posición de la formación (fallback a 4-3-3 si no existe)."""
    datos = FORMACIONES.get(formacion) or FORMACIONES[FORMACION_DEFECTO]
    return dict(datos["cuotas"])


def posiciones(formacion: str) -> list[tuple[float, float]]:
    """Coordenadas relativas de los 11 puestos (fallback a 4-3-3)."""
    datos = FORMACIONES.get(formacion) or FORMACIONES[FORMACION_DEFECTO]
    return list(datos["posiciones"])


def afines(formacion: str) -> list[str]:
    """v4.7.0: tácticas afines de la formación (1 a 4; fallback a anchelottismo)."""
    datos = FORMACIONES.get(formacion)
    return list(datos["afines"]) if datos else ["anchelottismo"]


def pref(formacion: str) -> str:
    """Táctica principal de la formación (la primera afín)."""
    return afines(formacion)[0]


def mejor_once(jugadores: list, formacion: str, puntaje=None) -> list[int]:
    """
    Devuelve los índices del mejor XI (sin lesionados) que respeta las cuotas de la
    formación; rellena a 11 con los mejores restantes si falta cubrir alguna línea.
    Reutilizado por team_screen ("AUTO ONCE") y por el menú táctico en partido.
    """
    cuo = cuotas(formacion)
    _p = puntaje or (lambda j: getattr(j, "overall", 60))   # v3.1.0: la IA ordena con cansancio
    por_pos: dict[str, list[tuple[int, int]]] = {"POR": [], "DEF": [], "MED": [], "DEL": []}
    for idx, j in enumerate(jugadores):
        if getattr(j, "lesion_dias", 0) == 0 and not _sancionado(j):
            p = getattr(j, "posicion", "MED")
            if p not in por_pos:
                p = "MED"
            por_pos[p].append((_p(j), idx))
    for p in por_pos:
        por_pos[p].sort(reverse=True)

    # Por línea, quiénes y en qué puesto (puntaje × rendimiento)
    detalle = puestos_detalle(formacion)
    orden: list = [None] * len(detalle)
    for pos in cuo:
        slots = [(k, detalle[k]) for k, tipo in enumerate(puestos(formacion)) if tipo == pos]
        for k, idx in _repartir(slots, [i for _, i in por_pos[pos]], jugadores, _p).items():
            orden[k] = idx

    # Huecos (línea corta): cada uno para quien más rinda ahí, sin correr los demás
    vacios = [(k, p) for k, p in enumerate(detalle) if orden[k] is None]
    if vacios:
        sel = {i for i in orden if i is not None}
        restantes = [i for _, i in sorted((x for v in por_pos.values() for x in v if x[1] not in sel), reverse=True)]
        for k, i in cubrir(vacios, restantes, jugadores, _p).items():
            orden[k] = i
    return [i for i in orden if i is not None]


def normalizar_convocados(alin, jugadores: list, n: int = 10) -> list[int]:
    """
    v2.3.5: deja `alin.convocados` con hasta `n` suplentes válidos: índices dentro de la
    plantilla, sin repetir, sin titulares y sin lesionados. Respeta los que ya eligió
    el DT y completa con los mejores disponibles. Arregla los índices corridos tras
    ventas/compras y los convocados que pasaron a titulares al cambiar la formación.
    """
    titulares = set(getattr(alin, 'titulares', []) or [])
    validos: list[int] = []
    for i in getattr(alin, 'convocados', []) or []:
        if (0 <= i < len(jugadores) and i not in titulares and i not in validos
                and getattr(jugadores[i], 'lesion_dias', 0) == 0):
            validos.append(i)
    if len(validos) < n:
        resto = sorted(
            (i for i, j in enumerate(jugadores)
             if i not in titulares and i not in validos and getattr(j, 'lesion_dias', 0) == 0),
            key=lambda i: -getattr(jugadores[i], 'overall', 60),
        )
        validos += resto[:n - len(validos)]
    alin.convocados = validos[:n]
    return alin.convocados


def retirar_no_disponibles(alin, jugadores: list, n: int = 10) -> list:
    """
    Al empezar un partido: los lesionados y sancionados salen del once y del banco (quedan en
    reservas). Cada titular que sale lo cubre el mejor disponible de su puesto (primero del banco);
    el banco se completa con los mejores disponibles. Devuelve los jugadores retirados.
    """
    def disponible(i):
        return (0 <= i < len(jugadores) and getattr(jugadores[i], 'lesion_dias', 0) == 0
                and not _sancionado(jugadores[i]))

    titulares = list(getattr(alin, 'titulares', []) or [])
    convocados = list(getattr(alin, 'convocados', []) or [])
    retirados = [jugadores[i] for i in titulares + convocados if 0 <= i < len(jugadores) and not disponible(i)]
    if not retirados:
        return []
    for slot, i in enumerate(titulares):
        if disponible(i):
            continue
        libres = [k for k in range(len(jugadores)) if disponible(k) and k not in titulares]
        if not libres:
            continue
        puesto = (puestos_detalle(getattr(alin, 'formacion', '')) + [''] * slot)[slot]
        arco = puesto == 'POR'
        mismos = [k for k in libres if (getattr(jugadores[k], 'posicion', '') == 'POR') == arco] or libres
        titulares[slot] = max(mismos, key=lambda k: (
            getattr(jugadores[k], 'overall', 0) * _P.rendimiento(jugadores[k], puesto), k in convocados))
    alin.titulares = titulares
    validos = [i for i in convocados if disponible(i) and i not in titulares]
    resto = sorted((k for k in range(len(jugadores)) if disponible(k) and k not in titulares and k not in validos),
                   key=lambda k: -getattr(jugadores[k], 'overall', 60))
    alin.convocados = (validos + resto)[:n]
    return retirados


def puestos(formacion: str) -> list[str]:
    """Tipo de puesto (POR/DEF/MED/DEL) de cada uno de los 11 slots, en el orden de `posiciones`."""
    return list(_LINEAS_T.get(formacion) or _LINEAS_T[FORMACION_DEFECTO])


def acomodar_en_puestos(titulares: list[int], jugadores: list, formacion: str) -> list[int]:
    """
    v2.3.5: reordena los 11 titulares para que cada uno caiga en un slot de su
    posición (el slot k del campo es titulares[k]). No cambia QUIÉN juega, solo dónde.
    """
    detalle, lineas = puestos_detalle(formacion), puestos(formacion)
    libres = [i for i in titulares if 0 <= i < len(jugadores)]
    orden: list = [None] * len(lineas)
    _ovr = lambda j: getattr(j, "overall", 60)   # noqa: E731
    for pos in ("POR", "DEF", "MED", "DEL"):
        slots = [(k, detalle[k]) for k, tipo in enumerate(lineas) if tipo == pos]
        cands = [i for i in libres if getattr(jugadores[i], 'posicion', 'MED') == pos]
        for k, i in _repartir(slots, cands, jugadores, _ovr).items():
            orden[k] = i
            libres.remove(i)
    vacios = [(k, detalle[k]) for k in range(len(orden)) if orden[k] is None]
    for k, i in _repartir(vacios, list(libres), jugadores, _ovr).items():
        orden[k] = i
        libres.remove(i)
    return [i for i in orden if i is not None] + libres + [i for i in titulares if not 0 <= i < len(jugadores)]


def intercambiar(alin, a: tuple, b: tuple) -> bool:
    """
    v2.3.5 (dirección estilo FIFA): intercambia dos jugadores seleccionados.
    a/b = (zona, i): ('campo', slot en titulares), ('banco', i en convocados) o
    ('reserva', índice del jugador en la plantilla). Nunca quita a nadie: siempre
    quedan los mismos 11 titulares y los mismos 10 convocados en número.
    Retorna False si el intercambio no aplica (mismo jugador, reserva con reserva).
    """
    def _get(z, i):
        if z == 'campo':
            return alin.titulares[i]
        if z == 'banco':
            return alin.convocados[i]
        return i

    def _set(z, i, v):
        if z == 'campo':
            alin.titulares[i] = v
        elif z == 'banco':
            alin.convocados[i] = v

    if a == b or (a[0] == 'reserva' and b[0] == 'reserva'):
        return False
    va, vb = _get(*a), _get(*b)
    _set(a[0], a[1], vb)
    _set(b[0], b[1], va)
    return True
