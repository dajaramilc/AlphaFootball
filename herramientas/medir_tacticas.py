# -*- coding: utf-8 -*-
"""
Mide cuánto mueven las tácticas de carriles y zonas la probabilidad de ganar, con dos equipos IGUALES.
Guion suelto: python herramientas/medir_tacticas.py [partidos por caso, 3000 por defecto]
"""
import copy
import os
import random
import sys
from multiprocessing import Pool

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _RAIZ)
sys.path.insert(0, os.path.join(_RAIZ, 'tests'))

import logging  # noqa: E402
logging.disable(50)

from alpha_football import engine as E  # noqa: E402
from test_motor_duelos import gemelos, sano  # noqa: E402

PLANES = {
    'nada': {},
    'por derecha': {'ataque': 1},
    'por izquierda': {'ataque': -1},
    'carga derecha': {'defensa': 1},
    'presión arriba x3': {'zonas': [[-1, 2], [0, 2], [1, 2]]},
    'presión atrás x3': {'zonas': [[-1, 0], [0, 0], [1, 0]]},
    'todo a la derecha': {'ataque': 1, 'defensa': 1, 'zonas': [[1, 2], [1, 1]]},
    'todo a la izquierda': {'ataque': -1, 'defensa': -1, 'zonas': [[-1, 2], [-1, 1]]},
    'centro cerrado': {'zonas': [[0, 1], [0, 0]]},
}
# El rival ataca por su derecha (llega a mi izquierda), carga su banda derecha y presiona en la mitad por ahí
RIVAL = {'ataque': 1, 'defensa': 1, 'zonas': [[1, 1]]}
BUENO = {'ataque': 1, 'defensa': -1, 'zonas': [[-1, 1], [-1, 0]]}     # mi derecha da contra su izquierda, la suelta
MALO = {'ataque': -1, 'defensa': 1, 'zonas': [[1, 2], [1, 1]]}        # me meto en su banda cargada y cuido la otra


def jugar(caso: tuple) -> tuple:
    """(ganados %, empates %, perdidos %, goles a favor, en contra) de A, alternando la localía."""
    plan_a, plan_b, extra, n = caso
    a, b = gemelos()
    for j in a.jugadores:
        for atr in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
            setattr(j, atr, max(1, min(99, getattr(j, atr) + extra)))
    a.ordenes, b.ordenes = copy.deepcopy(plan_a), copy.deepcopy(plan_b)
    random.seed(20261224)
    g = em = p = gf = gc = 0
    for i in range(n):
        sano(a, b)
        casa = i % 2
        r = E.simular_partido(a, b, aplicar_fisico=False) if casa else E.simular_partido(b, a, aplicar_fisico=False)
        mios, suyos = (r.goles_local, r.goles_visitante) if casa else (r.goles_visitante, r.goles_local)
        g, em, p = g + (mios > suyos), em + (mios == suyos), p + (mios < suyos)
        gf, gc = gf + mios, gc + suyos
    return 100 * g / n, 100 * em / n, 100 * p / n, gf / n, gc / n


def main(n: int) -> None:
    casos = [("Sin órdenes los dos", {}, {}, 0),
             ("Rival con plan, yo nada", {}, RIVAL, 0),
             ("Rival con plan, yo BUENO", BUENO, RIVAL, 0),
             ("Rival con plan, yo MALO", MALO, RIVAL, 0),
             ("+4 de media, sin órdenes", {}, {}, 4),
             ("+4 de media con plan MALO contra BUENO", MALO, RIVAL, 4),
             ("-4 de media con plan BUENO", BUENO, RIVAL, -4)]
    nombres = list(PLANES)
    cruces = [(a, b) for i, a in enumerate(nombres) for b in nombres[i + 1:]]
    with Pool(2) as pool:
        res = pool.map(jugar, [(a, b, x, n) for _t, a, b, x in casos])
        todos = pool.map(jugar, [(PLANES[a], PLANES[b], 0, n) for a, b in cruces])
    print(f"Partidos por caso: {n}\n")
    print("| Caso | Gana | Empata | Pierde | Goles |")
    print("|---|---|---|---|---|")
    for (t, *_), (g, e, p, gf, gc) in zip(casos, res):
        print(f"| {t} | {g:.1f} % | {e:.1f} % | {p:.1f} % | {gf:.2f}-{gc:.2f} |")
    print(f"\nPlan bueno contra plan malo (mismo rival): {res[2][0] - res[3][0]:+.1f} puntos de ganar\n")
    saldo = {}                                                    # (ganados - perdidos) de cada plan contra cada otro
    for (a, b), (g, _e, p, _f, _c) in zip(cruces, todos):
        saldo[a, b], saldo[b, a] = g - p, p - g
    print("Todos contra todos: puntos de «gana menos pierde» de la fila contra la columna\n")
    print("| Plan | " + " | ".join(str(i + 1) for i in range(len(nombres))) + " | Media | Le gana a |")
    print("|---|" + "---|" * (len(nombres) + 2))
    for i, a in enumerate(nombres):
        fila = [saldo.get((a, b)) for b in nombres]
        otros = [x for x in fila if x is not None]
        print(f"| {i + 1}. {a} | " + " | ".join('·' if x is None else f"{x:+.1f}" for x in fila)
              + f" | {sum(otros) / len(otros):+.1f} | {sum(x > 2 for x in otros)} de {len(otros)} |")


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3000)
