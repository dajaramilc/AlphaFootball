# -*- coding: utf-8 -*-
"""Clubes que cambiaron de nombre entre versiones. Se aplica al abrir partidas y bases guardadas con el nombre viejo:
muchas cosas (escudo, colores, clásicos, historial) se buscan por nombre."""
from __future__ import annotations

from typing import Any

CLUBES = {"Manchester Desunido": "City Rojo", "Man Desunido": "City Rojo"}


def hay_viejos(crudo: bytes) -> bool:
    return any(v.encode() in crudo for v in CLUBES)


def texto(t: str) -> str:
    for viejo, nuevo in CLUBES.items():
        t = t.replace(viejo, nuevo)
    return t


def al_dia(x: Any) -> Any:
    """La misma estructura con los nombres nuevos, también en las claves y dentro de los textos."""
    if isinstance(x, str):
        return texto(x)
    if isinstance(x, list):
        return [al_dia(y) for y in x]
    if isinstance(x, dict):
        return {(texto(k) if isinstance(k, str) else k): al_dia(v) for k, v in x.items()}
    return x
