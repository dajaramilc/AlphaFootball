# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Plantillas de la Copa Alpha: torneos listos para jugar con un botón (sin pygame).
Los clubes se eligen por criterio (país, región, media, clásicos), nunca por nombre fijo: así siguen sirviendo aunque
el editor cambie la base, y cada vez salen otros.

- PLANTILLAS: {id: {titulo, gancho, detalle, formato, trofeo, color, reglas, armar}}
- crear(id, clubes, rng): el torneo hecho. `clubes`: {nombre: (Equipo, índice de país, división, media)}.
"""
from __future__ import annotations

import random
from typing import Optional

from alpha_football import paises as P, torneo_libre as TL
from alpha_football.data.clasicos import CLASICOS


def _mejores(clubes: dict, cuales=None) -> list:
    return sorted(cuales if cuales is not None else clubes, key=lambda n: -clubes[n][3])


def _clasicos(clubes: dict, cuantos: int, rng: random.Random, minimo: float = 70) -> list:
    """`cuantos` clásicos sin repetir club: [(a, b)], con equipos de media decente."""
    pares, usados = [], set()
    lista = list(CLASICOS)
    rng.shuffle(lista)
    for corte in (minimo, 0):
        for fa, fb in lista:
            a = next((n for n in clubes if fa in n.lower() and n not in usados), None)
            b = next((n for n in clubes if fb in n.lower() and n not in usados and n != a), None)
            if a and b and min(clubes[a][3], clubes[b][3]) >= corte:
                pares.append((a, b))
                usados.update((a, b))
            if len(pares) == cuantos:
                return pares
    return pares


def _completar(clubes: dict, elegidos: list, n: int) -> list:
    """Por si la base editada no alcanza: se llena con los mejores que falten."""
    elegidos = list(dict.fromkeys(elegidos))[:n]
    return elegidos + [x for x in _mejores(clubes) if x not in elegidos][:n - len(elegidos)]


def _unos(rng, lista: list, cuantos: int) -> list:
    return rng.sample(lista, min(cuantos, len(lista)))


def _mundialito(clubes, rng):
    paises = list(range(len(P.PAISES)))
    rng.shuffle(paises)
    return [rng.choice(_mejores(clubes, [n for n, x in clubes.items() if x[1] == i])[:3]) for i in paises
            if any(x[1] == i for x in clubes.values())]


def _liga_clasicos(clubes, rng):
    return [n for par in _clasicos(clubes, 3, rng) for n in par]


def _relampago(clubes, rng):
    return _unos(rng, _mejores(clubes)[:30], 4)


def _dieciseis(clubes, rng):
    return _unos(rng, _mejores(clubes)[:48], 16)


def _suramericanos(clubes, rng):
    sur = [n for n, x in clubes.items() if P.PAISES[x[1]]['region'] == 'sudamerica']
    return _unos(rng, _mejores(clubes, sur)[:24], 8)


def _gigantes(clubes, rng):
    """Un gigante contra un chico en cada llave (el sorteo es a mano: van de dos en dos)."""
    orden = _mejores(clubes)
    grandes, chicos = _unos(rng, orden[:10], 4), _unos(rng, orden[len(orden) // 2:len(orden) // 2 + 40], 4)
    return [n for par in zip(grandes, chicos) for n in par]


def _parejos(clubes, rng):
    centro = clubes[rng.choice(_mejores(clubes)[20:120] or list(clubes))][3]
    return _unos(rng, sorted(clubes, key=lambda n: abs(clubes[n][3] - centro))[:20], 8)


def _final(clubes, rng):
    return [n for par in _clasicos(clubes, 1, rng, 76) for n in par]


PLANTILLAS = {
    'mundialito': {'titulo': "Mundialito", 'gancho': "Ocho países, un avión", 'n': 8, 'formato': 'grupos', 'trofeo': 'intercontinental',
                   'color': 'azul', 'reglas': {'grupos': 2, 'neutral': True}, 'armar': _mundialito},
    'clasicos': {'titulo': "Liga de clásicos", 'gancho': "Todos se odian con todos", 'n': 6, 'formato': 'liga', 'trofeo': 'liga',
                 'color': 'rojo', 'reglas': {}, 'armar': _liga_clasicos},
    'relampago': {'titulo': "Copa relámpago", 'gancho': "Dos partidos y a la vitrina", 'n': 4, 'formato': 'eliminacion', 'trofeo': 'champions',
                  'color': 'dorado', 'reglas': {'neutral': True}, 'armar': _relampago},
    'dieciseis': {'titulo': "La de dieciséis", 'gancho': "Octavos: aquí se llora", 'n': 16, 'formato': 'eliminacion', 'trofeo': 'champions',
                  'color': 'morado', 'reglas': {'sorteo': 'cabezas', 'tercero': True}, 'armar': _dieciseis},
    'suramericanos': {'titulo': "Suramericanos", 'gancho': "Solo del sur: con mañas", 'n': 8, 'formato': 'grupos', 'trofeo': 'libertadores',
                      'color': 'verde', 'reglas': {'grupos': 2, 'final_doble': True}, 'armar': _suramericanos},
    'gigantes': {'titulo': "Gigantes y chicos", 'gancho': "El bus contra el avión privado", 'n': 8, 'formato': 'eliminacion', 'trofeo': 'champions',
                 'color': 'naranja', 'reglas': {'sorteo': 'mano'}, 'armar': _gigantes, 'mio': 1},
    'parejos': {'titulo': "Todos parejos", 'gancho': "Sin excusas de presupuesto", 'n': 8, 'formato': 'eliminacion', 'trofeo': 'intercontinental',
                'color': 'turquesa', 'reglas': {'parejos': True, 'vueltas': 2}, 'armar': _parejos},
    'final': {'titulo': "Final eterna", 'gancho': "Un clásico, ida y vuelta", 'n': 2, 'formato': 'eliminacion', 'trofeo': 'libertadores',
              'color': 'rosa', 'reglas': {'final_doble': True, 'visitante': True}, 'armar': _final},
}


def crear(cual: str, clubes: dict, rng: Optional[random.Random] = None) -> dict:
    """El torneo de esa plantilla, sorteado y con un club para ti (se puede cambiar antes del primer partido)."""
    rng = rng or random.Random()
    m = PLANTILLAS[cual]
    nombres = _completar(clubes, m['armar'](clubes, rng), m['n'])
    mio = nombres[m['mio']] if 'mio' in m else rng.choice(nombres)
    nombre = m['titulo'] if rng.random() < .5 else rng.choice(TL.NOMBRES)
    return TL.crear(nombre, m['trofeo'], m['formato'], [clubes[n][0] for n in nombres], m['reglas'], mio, rng, m['color'])
