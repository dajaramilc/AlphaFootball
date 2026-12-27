# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS LEYENDAS QUE VUELVEN
Una sola vez por partida: las leyendas de hoy que ya se habían retirado (antes colgaban los botines casi todas al cerrar la
primera temporada) vuelven a su club, con los años y el desgaste que les tocan. Desde aquí se retiran más tarde (estatus.aguante).
"""
from __future__ import annotations

import logging
import random
from typing import Any

logger = logging.getLogger(__name__)

MARCA = 'leyendas_de_vuelta'                      # en datos_carrera: ya se revisó esta partida
EDAD_TOPE = 44
CASAS = (('mls', 'Inter Mi Ami'), ('mls', 'Chicago en Llamas'), ('arabia', 'Al-Siuuu'), ('seriea', 'Milan Abuelo'), ('seriea', 'Napoli Pizzeria'),
         ('alemania', 'Bayerna de Munich'), ('argentina', 'Rosario Canalla'), ('betplay', 'Narconal'))


def _real(j: Any) -> str:
    from alpha_football import aspecto
    return (aspecto.ficha(j) or {}).get('real') or ''


def volver(estado: dict, cargar_liga) -> list:
    """`cargar_liga(tipo)` da la primera división como viene en los datos del juego. Devuelve los que volvieron. Nunca falla."""
    dc = estado.setdefault('datos_carrera', {})
    if dc.get(MARCA):
        return []
    dc[MARCA] = True
    anios = int(estado.get('temporada', 1) or 1) - 1
    if anios < 1:
        return []
    from alpha_football import estatus as ES, noticias
    from alpha_football.desarrollo import progresar_pasivo
    from alpha_football.mercado_ia import ligas_de_la_partida
    clubes = [eq for lg, _t, _d in ligas_de_la_partida(estado) for eq in lg.equipos]
    activos = [j for eq in clubes for j in eq.jugadores] + list(estado.get('free_agents_list') or [])
    estan, ids, vueltos = {_real(j) for j in activos}, {j.id for j in activos}, []
    for tipo, donde in CASAS:
        try:
            base = next((eq for eq in getattr(cargar_liga(tipo), 'equipos', []) if eq.nombre == donde), None)
            casa = next((eq for eq in clubes if eq.nombre == donde and eq is not estado.get('mi_equipo')), None)
            for j in list(getattr(base, 'jugadores', []) or []):
                real = _real(j)
                if casa is None or not real or real in estan or ES.historia(j) < ES.GRANDE or j.edad < 35 or j.edad + anios > EDAD_TOPE:
                    continue
                base.jugadores = [j]                          # solo él, para darle los años que pasaron
                progresar_pasivo(base, anios, random.Random(f"vuelve|{real}"))
                j.id = max(ids) + 1
                ids.add(j.id); estan.add(real)
                casa.jugadores.append(j)
                vueltos.append((j, casa))
        except Exception as e:
            logger.error(f"No se pudo traer de vuelta a las leyendas de {donde}: {e}", exc_info=True)
    if vueltos:
        try:
            nombres = [j.nombre_completo for j, _c in vueltos]
            lista = nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]
            noticias.publicar(estado, 'regreso', f"{lista}: el retiro puede esperar" if len(nombres) == 1 else "Las leyendas aplazan su retiro",
                              f"{lista} {'vuelve' if len(nombres) == 1 else 'vuelven'} a las canchas. "
                              + " ".join(f"{j.apellido} sigue en {c.nombre}." for j, c in vueltos), importancia=5, jugadores=[j for j, _c in vueltos])
        except Exception as e:
            logger.error(f"No se pudo contar la vuelta de las leyendas: {e}")
    return vueltos
