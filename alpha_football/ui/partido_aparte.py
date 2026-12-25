# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Partidos que se juegan fuera de la carrera (Copa Alpha y Retos).
El partido usa las pantallas del amistoso; aquí se sabe de quién es y a quién avisarle al terminar.
"""
from __future__ import annotations

from typing import Optional


def info(estado: dict) -> Optional[dict]:
    """El partido aparte en curso ({'t', 'ref', 'equipos', 'carrera', 'rotulo', 'nota'}) o None."""
    return estado.get('torneo_libre') or estado.get('reto_partido')


def dueno(estado: dict):
    """El módulo de pantalla que sabe cerrar ese partido."""
    if estado.get('reto_partido'):
        from alpha_football.ui import retos_screen
        return retos_screen
    from alpha_football.ui import torneo_libre_screen
    return torneo_libre_screen


def necesita_penales(estado: dict, gl: int, gv: int) -> bool:
    d = info(estado)
    if not d:
        return False
    if estado.get('reto_partido'):
        from alpha_football import retos as L
    else:
        from alpha_football import torneo_libre as L
    return L.necesita_penales(d['t'], L.partido(d['t'], d['ref']), gl, gv)


def guardar_once(estado: dict) -> None:
    if info(estado):
        dueno(estado).guardar_once(estado)


def anotar_vivo(estado: dict, gl: int, gv: int, ctx, penales: Optional[str]) -> Optional[str]:
    return dueno(estado).anotar_vivo(estado, gl, gv, ctx, penales) if info(estado) else penales


def salir(estado: dict) -> str:
    """Devuelve la carrera a su sitio y dice a qué pantalla se vuelve."""
    return dueno(estado).salir_de_partido(estado)


def encima(screen, estado: dict) -> None:
    """Lo que el modo dibuja sobre la jugada en vivo: en un reto, qué falta para cada medalla."""
    if estado.get('reto_partido'):
        from alpha_football.ui import retos_arte
        retos_arte.en_vivo(screen, estado)
