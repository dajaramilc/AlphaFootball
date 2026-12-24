# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Revisión del once antes del partido
`revisar(equipo)` dice quién del once no está para jugar (baja, cansado, fuera de puesto) y `arreglar` cambia solo
a esos por el mejor disponible. Las sanciones son las de la competición en curso (sanciones.en_competicion).
Sin pygame.
"""
from __future__ import annotations

from alpha_football import formaciones as F, posiciones as PS
from alpha_football.energia import puntaje_once, texto_lesion
from alpha_football.sanciones import sancionado

CANSADO = 60          # energía por debajo de la cual se avisa
FUERA = 0.93          # rendimiento en el puesto por debajo del cual está fuera de sitio (naranja o rojo)


def _baja(j) -> bool:
    return getattr(j, 'lesion_dias', 0) > 0 or sancionado(j)


def _cansado(j) -> bool:
    return float(getattr(j, 'energia', 100)) < CANSADO


def _once(equipo) -> list:
    """[(hueco, índice en la plantilla, puesto)]."""
    alin = getattr(equipo, 'alineacion_activa', None)
    if alin is None:
        return []
    detalle = F.puestos_detalle(getattr(alin, 'formacion', ''))
    return [(k, i, detalle[k]) for k, i in enumerate(alin.titulares[:len(detalle)])
            if 0 <= i < len(equipo.jugadores)]


def revisar(equipo) -> list:
    """[{'hueco', 'indice', 'jugador', 'motivo', 'baja'}] del once."""
    salida = []
    for k, i, puesto in _once(equipo):
        j = equipo.jugadores[i]
        motivos = []
        if getattr(j, 'lesion_dias', 0) > 0:
            motivos.append(f"lesionado, {texto_lesion(j.lesion_dias)}")
        elif sancionado(j):
            motivos.append("sancionado")
        else:
            if _cansado(j):
                motivos.append(f"cansado, energía {int(j.energia)}")
            if PS.rendimiento(j, puesto) < FUERA:
                motivos.append(f"juega de {puesto} y es {PS.puesto_de(j)}")
        if motivos:
            salida.append({'hueco': k, 'indice': i, 'jugador': j, 'motivo': ", ".join(motivos), 'baja': _baja(j)})
    return salida


def firma(equipo) -> tuple:
    """Cambia si cambian el once, la formación o los problemas: para no preguntar dos veces por lo mismo."""
    alin = getattr(equipo, 'alineacion_activa', None)
    return (tuple(getattr(alin, 'titulares', []) or []), getattr(alin, 'formacion', ''),
            tuple((p['indice'], p['motivo']) for p in revisar(equipo)))


def arreglar(equipo) -> list:
    """Cambia a los del `revisar` por el mejor suplente sano, descansado y en su sitio (a una baja la cubre quien
    haya). Devuelve [(sale, entra)]; `entra` es None si no hay con quién."""
    alin = getattr(equipo, 'alineacion_activa', None)
    if alin is None:
        return []
    js, detalle = equipo.jugadores, F.puestos_detalle(getattr(alin, 'formacion', ''))
    titulares, cambios = list(alin.titulares), []
    for p in sorted(revisar(equipo), key=lambda p: not p['baja']):     # primero las bajas
        k, puesto = p['hueco'], detalle[p['hueco']]
        libres = [i for i, j in enumerate(js) if i not in titulares and not _baja(j)]
        buenos = [i for i in libres if not _cansado(js[i]) and PS.rendimiento(js[i], puesto) >= FUERA]
        cands = buenos or (libres if p['baja'] else [])
        if not cands:
            cambios.append((p['jugador'], None))
            continue
        nuevo = max(cands, key=lambda i: puntaje_once(js[i]) * PS.rendimiento(js[i], puesto))
        titulares[k] = nuevo
        cambios.append((p['jugador'], js[nuevo]))
    alin.titulares = titulares
    F.normalizar_convocados(alin, js)
    return cambios
