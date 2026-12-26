# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — El reloj del partido, con prórroga. Sin pygame.
El minuto 93 existe dos veces: 90+3 y el tercero de la prórroga. Por dentro la prórroga se cuenta desde PRORROGA
(el 91 es 291), así los eventos quedan en orden; aquí se pasa a los minutos reales y a lo que se lee.
"""
from __future__ import annotations

import random
from typing import Any

PRORROGA = 200
INICIO, CAMBIO_DE_LADO, FINAL = PRORROGA + 90, PRORROGA + 105, PRORROGA + 120
ADICION = (1, 3)


def en_prorroga(minuto: Any) -> bool:
    return int(minuto or 0) >= INICIO


def real(minuto: Any) -> int:
    """El minuto de juego: 291 es el 91."""
    m = int(minuto or 0)
    return m - PRORROGA if m >= INICIO else m


def texto(minuto: Any) -> str:
    """«23», «90+3», «105» o «120+2», sin la comilla."""
    m = int(minuto or 0)
    r = real(m)
    tope = 120 if en_prorroga(m) else 90
    return f"{tope}+{r - tope}" if r > tope else str(r)


def fin_reglamentario(fin: Any) -> int:
    """El último minuto sin adición del tiempo que se juega: 90, o el 120 de la prórroga."""
    return FINAL if en_prorroga(fin) else 90


def sortear_fin(azar: Any = random) -> int:
    return FINAL + azar.randint(*ADICION)
