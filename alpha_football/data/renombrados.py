# -*- coding: utf-8 -*-
"""Clubes que cambiaron de nombre entre versiones. Se aplica al abrir partidas y bases guardadas con el nombre viejo:
muchas cosas (escudo, colores, clásicos, historial) se buscan por nombre, y el calendario por el código que sale de él."""
from __future__ import annotations

import re
from typing import Any

CLUBES = {"Manchester Desunido": "City Rojo", "Man Desunido": "City Rojo", "Santos Dumont B": "Santos Dumont",
          "Real Madriz": "Real Vardrid", "Real Vadrid": "Real Vardrid", "R. Madriz": "R. Vardrid",
          # clubes que solo existían de relleno en las copas: hoy son el de su liga
          "Paris Saint-Germain Sin Champions": "Paris Saint-Gayman", "Lata Bull Leipzig": "Leipzig Te Da Alas",
          "Olympique Bullabesa": "Olympique Marsellesa", "AS Paraiso Fiscal": "Mónaco Casino", "Lille Frio": "Lila",
          "Peñaroloso": "Penarol Roto", "Boca Amargo": "Boca Grande", "Palmeirras": "Palmerinha"}


def _codigo(nombre: str) -> str:
    """El mismo que arma models.Equipo.id."""
    return nombre.lower().replace(" ", "_")


_CAMBIOS = {**CLUBES, **{_codigo(v): _codigo(n) for v, n in CLUBES.items()}}
_VIEJOS = re.compile(r"\b(?:" + "|".join(map(re.escape, _CAMBIOS)) + r")\b")


def hay_viejos(crudo: bytes) -> bool:
    return any(v.encode() in crudo for v in _CAMBIOS)


def texto(t: str) -> str:
    return _VIEJOS.sub(lambda m: _CAMBIOS[m[0]], t)


def al_dia(x: Any) -> Any:
    """La misma estructura con los nombres nuevos, también en las claves y dentro de los textos."""
    if isinstance(x, str):
        return texto(x)
    if isinstance(x, list):
        return [al_dia(y) for y in x]
    if isinstance(x, dict):
        return {(texto(k) if isinstance(k, str) else k): al_dia(v) for k, v in x.items()}
    return x
