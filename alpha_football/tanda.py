# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA TANDA DE PENALES, TIRO A TIRO
Tú eliges quién patea y a qué lado, y a dónde se tira tu portero. Cinco por equipo, se corta cuando ya no alcanza, y muerte
súbita. La probabilidad media de cada cobrador es la misma de siempre (engine._prob_penal): lo que cambia es que adivinar
el lado del otro vale mucho.

- nueva(mios, suyos, ...) · turno_mio(t) · cobrador(t) · patear(t, lado) · atajar(t, lado) · resolver(t)
- terminada(t), marcador(t) = (tú, rival), secuencia(t) con la forma de engine.tanda_penales_jugadores
Sin pygame.
"""
from __future__ import annotations

import random
import zlib
from typing import Optional

LADOS = ('izq', 'centro', 'der')
NOMBRE_LADO = {'izq': "izquierda", 'centro': "centro", 'der': "derecha"}
RONDAS = 5
MAX_TIROS = 60
GUSTO = .52                     # cuánto se inclina un cobrador por su lado
EXTRA_LIBRE = .17               # si el portero va a otro lado
CENTRO_RIESGO = .07             # al medio se queda parada más de una


def nueva(mios: list, suyos: list, portero_mio=None, portero_suyo=None, rng: Optional[random.Random] = None, empiezo: Optional[bool] = None) -> dict:
    azar = rng or random
    return {'mios': list(mios) or [None], 'suyos': list(suyos) or [None], 'porteros': (portero_mio, portero_suyo), 'rng': azar,
            'empiezo': azar.random() < .5 if empiezo is None else bool(empiezo), 'tiros': [], 'elegido': None}


def turno_mio(t: dict) -> bool:
    return (len(t['tiros']) % 2 == 0) == t['empiezo']


def ronda(t: dict) -> int:
    return len(t['tiros']) // 2 + 1


def marcador(t: dict) -> tuple:
    return tuple(sum(1 for x in t['tiros'] if x['mio'] is quien and x['res'] == 'gol') for quien in (True, False))


def _cuantos(t: dict, mio: bool) -> int:
    return sum(1 for x in t['tiros'] if x['mio'] is mio)


def terminada(t: dict) -> bool:
    a, b = marcador(t)
    na, nb = _cuantos(t, True), _cuantos(t, False)
    if len(t['tiros']) >= MAX_TIROS:
        return a != b
    if max(na, nb) <= RONDAS:
        return a > b + (RONDAS - nb) or b > a + (RONDAS - na)
    return na == nb and a != b


def gane(t: dict) -> bool:
    a, b = marcador(t)
    return a > b


def disponibles(t: dict, mio: bool = True) -> list:
    """Quiénes faltan por patear en esta vuelta (nadie repite hasta que pasen todos)."""
    fila = t['mios' if mio else 'suyos']
    hechos = [x['jugador'] for x in t['tiros'] if x['mio'] is mio]
    vuelta = hechos[len(hechos) - len(hechos) % len(fila):]
    return [j for j in fila if not any(j is h for h in vuelta)] or list(fila)


def cobrador(t: dict):
    mio = turno_mio(t)
    libres = disponibles(t, mio)
    if mio and t['elegido'] is not None and any(j is t['elegido'] for j in libres):
        return t['elegido']
    return libres[0]


def elegir(t: dict, j) -> None:
    if turno_mio(t) and any(j is x for x in disponibles(t)):
        t['elegido'] = j


def lado_fuerte(j) -> str:
    """A dónde le gusta patear: tu segundo entrenador lo sabe."""
    s = f"penal|{getattr(j, 'nombre', '')}|{getattr(j, 'apellido', '')}"
    return ('izq', 'der', 'izq', 'der', 'centro')[zlib.crc32(s.encode()) % 5]


def _sortear(azar, pesos: dict) -> str:
    return azar.choices(LADOS, [pesos[x] for x in LADOS])[0]


def _probabilidad(j, lado: str, vuela: str, portero) -> float:
    from alpha_football.engine import _prob_penal
    p = _prob_penal(j) if j is not None else .55
    libre = min(.97, p + EXTRA_LIBRE)
    if lado != vuela:
        return libre - (CENTRO_RIESGO if lado == 'centro' else 0)
    adivina = 2.5 * p - 1.5 * libre - (int(getattr(portero, 'overall', 75) or 75) - 75) * .004
    return max(.08, min(.85, adivina))


def _tirar(t: dict, lado: str, vuela: str) -> dict:
    azar, mio, j = t['rng'], turno_mio(t), cobrador(t)
    portero = t['porteros'][1 if mio else 0]
    if azar.random() < _probabilidad(j, lado, vuela, portero):
        res = 'gol'
    elif lado == vuela:
        res = 'ataja' if azar.random() < .85 else 'palo'
    else:
        res = 'fuera' if lado == 'centro' or azar.random() < .6 else 'palo'
    x = {'mio': mio, 'jugador': j, 'lado': lado, 'vuela': vuela, 'res': res, 'ronda': ronda(t)}
    t['tiros'].append(x)
    t['elegido'] = None
    return x


def patear(t: dict, lado: str) -> dict:
    """Tu penal. El portero rival adivina, y aprende del lado que más repites."""
    pesos = {'izq': 2.0, 'centro': 1.0, 'der': 2.0}
    for x in t['tiros']:
        if x['mio']:
            pesos[x['lado']] += .7
    return _tirar(t, lado, _sortear(t['rng'], pesos))


def atajar(t: dict, vuela: str) -> dict:
    """El penal del rival: `vuela` es a dónde mandas a tu portero."""
    fuerte = lado_fuerte(cobrador(t))
    return _tirar(t, _sortear(t['rng'], {x: GUSTO if x == fuerte else (1 - GUSTO) / 2 for x in LADOS}), vuela)


def resolver(t: dict) -> None:
    """Lo que falte se patea solo."""
    while not terminada(t):
        if turno_mio(t):
            patear(t, lado_fuerte(cobrador(t)))
        else:
            atajar(t, _sortear(t['rng'], {'izq': 2, 'centro': 1, 'der': 2}))


def secuencia(t: dict) -> list:
    """Ronda a ronda, contigo como «local» (igual que engine.tanda_penales_jugadores). None = no hizo falta patear."""
    filas: dict = {}
    for x in t['tiros']:
        f = filas.setdefault(x['ronda'], {'ronda': x['ronda'], 'local_mete': None, 'visitante_mete': None, 'cobrador_local': None, 'cobrador_visitante': None})
        q = 'local' if x['mio'] else 'visitante'
        f[f'{q}_mete'] = x['res'] == 'gol'
        f[f'cobrador_{q}'] = getattr(x['jugador'], 'apellido', None)
    return [filas[k] for k in sorted(filas)]
