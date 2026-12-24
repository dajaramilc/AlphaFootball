# -*- coding: utf-8 -*-
"""
Rivalidades que crecen: un contador por club en datos_carrera['enemigos']. Sube cuando te eliminan de una
copa, te ganan un título, te golean o te quitan un jugador (y cuando tú se lo haces). Baja un poco cada
temporada. Al llegar al umbral el club es ENEMIGO. Los clásicos de siempre no cuentan. Sin pygame.
"""
from __future__ import annotations

import logging
import random

logger = logging.getLogger(__name__)

UMBRAL = 6               # puntos para volverse enemigo
UMBRAL_PAZ = 4           # un enemigo que baja de aquí deja de serlo
TOPE = 10
MAX_ENEMIGOS = 3
PUNTOS = {"copa": 3, "titulo": 4, "goleada": 2, "fichaje": 2}
GOLES_GOLEADA = 3        # diferencia para que un partido sea goleada
BAJA_POR_TEMPORADA = 1

_AVISOS = (
    "Míster, lo de {r} ya es personal. El utilero quemó una camiseta suya en el parqueadero.",
    "Míster, declaré a {r} enemigo oficial del club. Ya les quitamos el saludo y el wifi.",
    "Míster, la hinchada no quiere ver a {r} ni en pintura. Los partidos contra ellos van en serio.",
)


def datos(estado: dict) -> dict:
    """datos_carrera['enemigos'] (se crea; se reinicia si cambias de club)."""
    dc = estado.get("datos_carrera")
    if not isinstance(dc, dict):
        dc = estado["datos_carrera"] = {}
    club = str(getattr(estado.get("mi_equipo"), "nombre", ""))
    d = dc.get("enemigos")
    if not isinstance(d, dict) or d.get("club") != club:
        d = dc["enemigos"] = {"club": club, "puntos": {}, "activos": []}
    d.setdefault("puntos", {})
    d.setdefault("activos", [])
    return d


def es_enemigo(estado: dict, nombre: str) -> bool:
    return nombre in datos(estado)["activos"]


def _club(estado: dict, nombre: str):
    """Solo clubes que existen (competiciones.equipo_por_nombre inventaría uno para 'Libre')."""
    from alpha_football import competiciones as CP
    for liga in CP._ligas_vivas(estado):
        for eq in getattr(liga, "equipos", None) or []:
            if eq.nombre == nombre:
                return eq
    for tipo in ("champions", "libertadores"):
        eq = CP._pool(estado, tipo).get(nombre)
        if eq is not None:
            return eq
    return None


def sumar(estado: dict, nombre: str, motivo: str) -> None:
    """Sube la rivalidad con `nombre`. Nunca lanza: es un adorno sobre otras reglas."""
    try:
        mi = estado.get("mi_equipo")
        otro = _club(estado, nombre) if nombre else None
        if mi is None or otro is None or otro.nombre == mi.nombre:
            return
        from alpha_football.data.clasicos import es_clasico
        if es_clasico(mi, otro):
            return
        d = datos(estado)
        d["puntos"][otro.nombre] = min(TOPE, int(d["puntos"].get(otro.nombre, 0)) + PUNTOS[motivo])
        if (d["puntos"][otro.nombre] >= UMBRAL and otro.nombre not in d["activos"]
                and len(d["activos"]) < MAX_ENEMIGOS):
            d["activos"].append(otro.nombre)
            from alpha_football import correo as C
            C.enviar(estado, "presidente", f"Nuevo enemigo: {otro.nombre}",
                     random.choice(_AVISOS).format(r=otro.nombre))
    except Exception as e:
        logger.error(f"enemigos: no se pudo sumar la rivalidad con {nombre}: {e}")


def por_pase(estado: dict, de: str, a: str) -> None:
    """Un traspaso entre tu club y otro (en cualquiera de los dos sentidos)."""
    mio = str(getattr(estado.get("mi_equipo"), "nombre", ""))
    if mio and mio in (de, a):
        sumar(estado, a if de == mio else de, "fichaje")


def por_copa(estado: dict, llave: dict) -> None:
    """Una llave recién definida en la que jugaba tu club (la final vale como título)."""
    mio = str(getattr(estado.get("mi_equipo"), "nombre", ""))
    if mio in (llave.get("a"), llave.get("b")):
        otro = llave["b"] if llave["a"] == mio else llave["a"]
        sumar(estado, otro, "titulo" if llave.get("fase") == "Final" else "copa")


def cierre_temporada(estado: dict) -> None:
    """Antes de reiniciar las tablas: los rencores se enfrían y la pelea por el título deja huella."""
    try:
        d = datos(estado)
        d["puntos"] = {n: p - BAJA_POR_TEMPORADA for n, p in d["puntos"].items() if p > BAJA_POR_TEMPORADA}
        d["activos"] = [n for n in d["activos"] if d["puntos"].get(n, 0) >= UMBRAL_PAZ]
        mi, liga = estado.get("mi_equipo"), estado.get("liga")
        if mi is None or liga is None:
            return
        tabla = sorted(liga.equipos, key=lambda e: (getattr(e, "puntos", 0), e.gf - e.gc, e.gf), reverse=True)
        primeros = [e.nombre for e in tabla[:2]]
        if len(primeros) == 2 and mi.nombre in primeros and getattr(tabla[0], "pj", 0):
            sumar(estado, primeros[1 - primeros.index(mi.nombre)], "titulo")
    except Exception as e:
        logger.error(f"enemigos: no se pudo cerrar la temporada: {e}")
