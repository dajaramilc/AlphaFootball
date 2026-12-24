# -*- coding: utf-8 -*-
"""
Club «Otros»: jugadores cuyo club real no está en el juego. No compite ni sale en tablas, pero se les compra
como a cualquiera. Los agentes libres de verdad NO van aquí.

El contenido se carga después: en JUGADORES_OTROS (formato de data/liga_generada.py) o en la clave '_otros'
de la base editada (lista de Jugador.to_dict(), que manda sobre esta). Sin jugadores no existe el club.
En la partida vive en estado['club_otros'] y se guarda en datos_carrera['otros'].
"""
from __future__ import annotations

import json
import logging
import os

from alpha_football.models import Equipo, Jugador

logger = logging.getLogger(__name__)

NOMBRE_CLUB = "Otros"
ETIQUETA = "OTROS"
ESTRELLAS = 3.0
ID_BASE = 78000
JUGADORES_OTROS: list = []
RUTA_DB_EDITADA = "alpha_football_edited_db.json"


_leido: tuple = (None, None)          # (ruta y fecha del archivo, '_otros'): la base pesa y esto se consulta a diario


def _de_la_base():
    global _leido
    if not os.path.exists(RUTA_DB_EDITADA):
        return None
    info = os.stat(RUTA_DB_EDITADA)
    clave = (os.path.abspath(RUTA_DB_EDITADA), info.st_mtime_ns, info.st_size)
    if _leido[0] != clave:
        with open(RUTA_DB_EDITADA, 'r', encoding='utf-8') as f:
            _leido = (clave, (json.load(f) or {}).get('_otros'))
    return _leido[1]


def _jugadores_iniciales() -> list:
    try:
        editados = _de_la_base()
        if editados:
            return [Jugador.from_dict(d) for d in editados]
    except Exception as e:
        logger.error(f"No se pudo leer el club «Otros» de la base editada: {e}")
    from alpha_football.data.liga_generada import construir_jugador
    return [construir_jugador(d, ID_BASE + i) for i, d in enumerate(JUGADORES_OTROS)]


def club(estado: dict):
    """El club «Otros» de la partida (lo arma la primera vez); None si no tiene a nadie."""
    if estado.get('club_otros') is not None:
        return estado['club_otros']
    try:
        guardado = (estado.get('datos_carrera') or {}).get('otros')
        if guardado:
            eq = Equipo.from_dict(guardado)
        else:
            jugadores = _jugadores_iniciales()
            if not jugadores:
                return None
            eq = Equipo(nombre=NOMBRE_CLUB, ciudad="Por ahí", estrellas=ESTRELLAS, estilo_dt="anchelottismo",
                        balance=0, jugadores=jugadores, es_usuario=False, nombre_corto=NOMBRE_CLUB)
            from alpha_football.market import calcular_valor
            for j in eq.jugadores:
                j.valor = calcular_valor(j)
        estado['club_otros'] = eq
        return eq
    except Exception as e:
        logger.error(f"No se pudo armar el club «Otros»: {e}")
        return None


def guardar(estado: dict) -> None:
    eq = estado.get('club_otros')
    if eq is not None:
        estado.setdefault('datos_carrera', {})['otros'] = eq.to_dict()
