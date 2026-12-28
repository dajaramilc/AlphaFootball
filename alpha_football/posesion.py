# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — La posesión: quién tiene la pelota en cada minuto y qué le hace eso al partido.

Sale de la técnica y la cabeza de los que juegan, del plan (el del estilo más tus órdenes), la mentalidad, los expulsados y
el marcador. Un reparto parejo no cambia nada; un dominio claro da más llegadas al que la tiene. Al que juega sin ella le
quedan menos llegadas, pero si sale a la contra encuentra al rival abierto: de ahí el 1-0 con el 25 % de la pelota, que pasa
pero no es lo normal. Sin pygame.
"""
from __future__ import annotations

from typing import Any, Optional

TECNICA = 220                   # puntos de posesión por cada punto de reparto de técnica y cabeza (55-45 -> 11 puntos)
PALANCA = {'ritmo': -4, 'contra': -4, 'presion': 3, 'linea': 2}         # puntos por nivel de cada orden
MENTALIDAD = {'autobus': -9, 'defensiva': -4, 'ofensiva': 3, 'todo_o_nada': 4}
POR_HOMBRE = 4                  # por cada jugador de menos
PIERDE = 3                      # el que va perdiendo se queda con la pelota: por gol, hasta dos
OLEAJE = 6                      # lo que sube y baja de un minuto a otro
MINIMO, MAXIMO = 17, 83
PAREJO = 5                      # hasta 55-45 el reparto no le cambia nada al partido
LLEGADAS = .014                 # por cada punto de más allá de PAREJO
PELIGRO, PELIGRO_CONTRA = .0003, .0014      # lo que gana en calidad cada ataque del que no la tiene


def tendencia(plan: dict) -> int:
    """Cuánta pelota pide un plan: positivo la quiere, negativo la regala."""
    return sum(p * int(plan.get(k, 0) or 0) for k, p in PALANCA.items())


def sale_a_la_contra(plan: dict) -> bool:
    return int(plan.get('contra', 0) or 0) > 0


def base(parte_l: float, plan_l: dict, plan_v: dict, hombres_l: int = 11, hombres_v: int = 11, k_tecnica: float = 1.0) -> float:
    """Posesión del local (0-100) antes de mirar el minuto. `parte_l`: su parte de la técnica y la cabeza (0-1)."""
    return (50 + (parte_l - .5) * TECNICA * k_tecnica + tendencia(plan_l) - tendencia(plan_v)
            + POR_HOMBRE * (hombres_l - hombres_v))


def en_minuto(base_l: float, ment_l: str, ment_v: str, ventaja_l: int, minuto: int, semilla: int = 0) -> float:
    """La del local en ese minuto, con la mentalidad, el marcador y el vaivén del partido."""
    x = base_l + MENTALIDAD.get(ment_l, 0) - MENTALIDAD.get(ment_v, 0) - PIERDE * max(-2, min(2, ventaja_l))
    x += (minuto * 37 + semilla) % (2 * OLEAJE + 1) - OLEAJE
    return max(MINIMO, min(MAXIMO, x))


def efecto(pos_l: float, contra_l: bool, contra_v: bool) -> tuple:
    """(llegadas local, llegadas visitante, peligro local, peligro visitante): por cuánto se multiplican."""
    d = pos_l - 50
    x = max(0.0, abs(d) - PAREJO)
    mas, menos = 1 + LLEGADAS * x, 1 - LLEGADAS * x
    filo = 1 + (PELIGRO_CONTRA if (contra_v if d > 0 else contra_l) else PELIGRO) * x
    return (mas, menos, 1.0, filo) if d > 0 else (menos, mas, filo, 1.0)


def hasta(ctx: Any, minuto: Optional[int] = None) -> Optional[tuple]:
    """(local, visitante) en %, sumando 100, de lo jugado hasta `minuto` (todo, si falta). None si aún no se jugó."""
    minutos = [p for m, p in (getattr(ctx, 'posesion', None) or {}).items() if minuto is None or m <= minuto]
    if not minutos:
        return None
    n = round(sum(minutos) / len(minutos))
    return n, 100 - n
