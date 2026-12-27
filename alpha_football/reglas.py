# -*- coding: utf-8 -*-
"""Reglas editables del juego (sin pygame). Leen `db['_reglas']` vía paises._overrides."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# clave: (defecto, mínimo, máximo)
REGLAS: dict[str, tuple[int, int, int]] = {
    'consejos': (5, 0, 15),        # veces que se le puede hacer caso al segundo entrenador en un partido
    'pizarra': (1, 0, 2),          # cuánto cambia de táctica el rival: 0 poco, 1 normal, 2 mucho
    'mantenimiento': (25, 0, 60),  # % de los ingresos que cuesta mantener el club al año (realista y estricta)
    'ultimo_baile': (1, 0, 1),     # si una estrella mayor o en mal nivel acepta un club más modesto
    'camisetas': (100, 0, 300),    # % de lo que venden de más las estrellas mundiales
}


def de(clave: str):
    """Valor editado de una regla si tiene tipo y rango válidos; si no, su defecto. Nunca falla."""
    try:
        if clave not in REGLAS:
            logger.warning(f"Regla desconocida: {clave!r}")
            return None
        defecto, minimo, maximo = REGLAS[clave]
        from alpha_football import paises
        datos = paises._overrides('reglas')
        if not isinstance(datos, dict):
            return defecto
        valor = datos.get(clave)
        if valor is None:
            return defecto
        if not isinstance(valor, bool) and isinstance(valor, int) and minimo <= valor <= maximo:
            return valor
        logger.warning(f"Regla «{clave}» inválida o fuera de rango, se usa el defecto: {valor!r}")
        return defecto
    except Exception as error:
        logger.error(f"No se pudo leer la regla «{clave}»: {error}")
        return REGLAS[clave][0] if clave in REGLAS else None
