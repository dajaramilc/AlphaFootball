# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Identidad de cada club: colores, uniforme alterno y dorsales. Sin pygame.

de(equipo) acepta un Equipo, el dict de un club de la base editada o un nombre. Manda lo guardado
en su campo opcional 'identidad' (principal, secundario, diseno, pantalon, medias, dorsal; los
colores como '#RRGGBB' o [r, g, b]); luego la ficha por nombre o por el nombre original; y si el
club es nuevo, una generada a partir del nombre (siempre la misma).
"""
from __future__ import annotations

import colorsys
import hashlib
import logging
import unicodedata

from alpha_football.data.identidad_clubes import ALIAS, DISENOS, FICHAS, FIGURAS

logger = logging.getLogger(__name__)

CAMPOS = ('principal', 'secundario', 'diseno', 'pantalon', 'medias', 'dorsal')
CAMPOS_COLOR = ('principal', 'secundario', 'pantalon', 'medias')
BLANCO, NEGRO = (255, 255, 255), (17, 17, 17)
FONDO_CLARO, FONDO_OSCURO = (255, 255, 255), (10, 14, 26)
CONTRASTE_MINIMO = 3.0          # contra el fondo (WCAG para figuras y letra grande)
PASO_ACLARAR = 0.08
CASI_NEGRO = 40                 # un principal así no se ve de noche: se muestra el secundario
DISTANCIA_MINIMA = 170          # por debajo, local y visitante "se parecen"
DORSAL_PORTERO, DORSAL_MAXIMO, DORSAL_FIGURA_DEFECTO = 1, 99, 10

MARGEN_FIGURA = 3               # puntos de media
MARGEN_FIGURA_REAL = 8          # si la figura real ya bajó más que esto, manda el nuevo mejor

PREFERIDOS_PUESTO = {
    'POR': (13, 25, 12, 31), 'DFC': (4, 5, 3, 15, 24), 'LD': (2, 22, 12), 'CAD': (2, 22, 12),
    'LI': (3, 23, 12), 'CAI': (3, 23, 12), 'MCD': (6, 5, 16), 'MC': (8, 6, 14, 16, 18),
    'MCO': (10, 8, 20), 'MD': (7, 17, 21), 'ED': (7, 17, 21), 'MI': (11, 17, 21), 'EI': (11, 17, 21),
    'SD': (10, 19, 11), 'DC': (9, 19, 18, 11),
}
PREFERIDOS_LINEA = {'POR': (13, 25), 'DEF': (2, 3, 4, 5), 'MED': (6, 8, 10), 'DEL': (9, 11, 7)}


def _plano(nombre: str) -> str:
    """Nombre sin tildes, mayúsculas ni signos, para comparar."""
    t = unicodedata.normalize('NFKD', str(nombre or '')).encode('ascii', 'ignore').decode()
    return ''.join(c for c in t.lower() if c.isalnum())


_POR_PLANO = {_plano(n): f for n, f in FICHAS.items()}
_POR_PLANO.update({_plano(a): FICHAS[n] for a, n in ALIAS.items() if n in FICHAS})


def _rgb(valor):
    """'#RRGGBB' o [r, g, b] -> tupla; None si no se entiende."""
    try:
        if isinstance(valor, str):
            v = valor.strip().lstrip('#')
            if len(v) != 6:
                return None
            return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
        r, g, b = (int(x) for x in valor)
        return (r, g, b) if all(0 <= x <= 255 for x in (r, g, b)) else None
    except (TypeError, ValueError):
        return None


def _dato(equipo, clave: str):
    if isinstance(equipo, dict):
        return equipo.get(clave)
    return getattr(equipo, clave, None)


def _nombres(equipo) -> list:
    if isinstance(equipo, str):
        return [equipo]
    return [n for n in (_dato(equipo, 'nombre'), _dato(equipo, 'nombre_original')) if n]


# --- color ---------------------------------------------------------------------------------

def _luminancia(c) -> float:
    lin = [(v / 255 / 12.92) if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contraste(a, b) -> float:
    la, lb = sorted((_luminancia(a), _luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def distancia(a, b) -> float:
    """Distancia de color aproximada a como la ve el ojo (redmean); 0 a unos 765."""
    rm = (a[0] + b[0]) / 2
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return ((2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db) ** 0.5


def legible(color, fondo, minimo: float = CONTRASTE_MINIMO) -> tuple:
    """El mismo tono, aclarado u oscurecido lo justo para leerse sobre `fondo`."""
    destino = (0, 0, 0) if _luminancia(fondo) > 0.5 else (255, 255, 255)
    c, f = tuple(color), 0.0
    while contraste(c, fondo) < minimo and f < 1.0:
        f += PASO_ACLARAR
        c = tuple(round(v + (d - v) * min(f, 1.0)) for v, d in zip(color, destino))
    return c


def sobre_blanco(color) -> tuple:
    return legible(color, FONDO_CLARO)


def sobre_negro(color) -> tuple:
    return legible(color, FONDO_OSCURO)


# --- ficha ---------------------------------------------------------------------------------

def _generada(nombre: str) -> dict:
    """Club sin ficha: tono sacado del nombre (estable) y secundario que contrasta."""
    h = hashlib.md5(_plano(nombre).encode()).digest()
    principal = tuple(round(v * 255) for v in colorsys.hls_to_rgb(h[0] / 256, 0.30 + h[1] % 5 * 0.07, 0.75))
    secundario = max((BLANCO, NEGRO), key=lambda c: contraste(c, principal))
    diseno = DISENOS[h[2] % len(DISENOS)]
    return {'principal': principal, 'secundario': secundario, 'diseno': diseno,
            'pantalon': secundario, 'medias': principal, 'dorsal': DORSAL_FIGURA_DEFECTO}


_PROPIAS: dict = {}           # {nombre: identidad puesta a mano} de los clubes vistos en juego


def de(equipo) -> dict:
    """Ficha del club: colores RGB, diseño de la camiseta y dorsal de la figura."""
    nombres = _nombres(equipo)
    fila = next((FICHAS[n] for n in nombres if n in FICHAS), None) \
        or next((_POR_PLANO[_plano(n)] for n in nombres if _plano(n) in _POR_PLANO), None)
    if fila is None:
        ficha = _generada(nombres[-1] if nombres else '')
    else:
        ficha = {k: (_rgb(v) if k in CAMPOS_COLOR else v) for k, v in zip(CAMPOS, fila)}
    if isinstance(equipo, str):               # quien solo tiene el nombre ve lo último que trajo ese club
        propia = _PROPIAS.get(equipo)
    else:
        propia = _dato(equipo, 'identidad')
        if not isinstance(equipo, dict) and nombres:     # los dicts del editor aún no son un club en juego
            if propia:
                _PROPIAS[nombres[0]] = propia
            else:
                _PROPIAS.pop(nombres[0], None)
    for clave, valor in (propia.items() if isinstance(propia, dict) else ()):
        if clave in CAMPOS_COLOR and _rgb(valor):
            ficha[clave] = _rgb(valor)
        elif clave == 'diseno' and valor in DISENOS:
            ficha[clave] = valor
        elif clave == 'alterna' and isinstance(valor, (list, tuple)) and len(valor) == 2 and all(map(_rgb, valor)):
            ficha[clave] = (_rgb(valor[0]), _rgb(valor[1]))
        elif clave == 'dorsal' and str(valor).isdigit() and DORSAL_PORTERO < int(valor) <= DORSAL_MAXIMO:
            ficha[clave] = int(valor)
    return ficha


def color_marcador(ficha: dict) -> tuple:
    """El color con el que se reconoce al club sobre el fondo oscuro del juego."""
    base = ficha['principal']
    if max(base) < CASI_NEGRO and max(ficha['secundario']) >= CASI_NEGRO:
        base = ficha['secundario']
    return sobre_negro(base)


def alterna(local: dict, visitante: dict) -> dict:
    """Uniforme del visitante: el suyo, o el alterno si se parece al del local."""
    mio = color_marcador(local)
    if distancia(mio, color_marcador(visitante)) >= DISTANCIA_MINIMA:
        return visitante
    propia = (visitante['alterna'],) if visitante.get('alterna') else ()      # la que elegiste al crear tu club
    candidatas = [dict(visitante, principal=p, secundario=s, diseno='liso', pantalon=p, medias=p)
                  for p, s in (*propia, (visitante['secundario'], visitante['principal']),
                               (BLANCO, visitante['principal']), ((255, 215, 0), NEGRO),
                               ((0, 190, 255), NEGRO))]
    return next((c for c in candidatas if distancia(mio, color_marcador(c)) >= DISTANCIA_MINIMA),
                max(candidatas, key=lambda c: distancia(mio, color_marcador(c))))


def colores_partido(local, visitante) -> tuple:
    """(color del local, color del visitante) listos para el marcador."""
    fl = de(local)
    return color_marcador(fl), color_marcador(alterna(fl, de(visitante)))


# --- dorsales ------------------------------------------------------------------------------

def figura_de(equipo, candidatos=None):
    """La figura del club: la real si sigue ahí; si no, entre los que están a la altura del mejor, quien juega donde
    se usa el dorsal principal (el 9, un delantero centro). None si no hay jugadores de campo."""
    de_campo = sorted((j for j in (getattr(equipo, 'jugadores', []) if candidatos is None else candidatos)
                       if j.posicion != 'POR'), key=lambda j: (-j.overall, j.id, j.nombre, j.apellido))
    if not de_campo:
        return None
    reales = {_plano(n) for club in _nombres(equipo) for n in FIGURAS.get(club, ())}
    mejor, principal = de_campo[0], de(equipo)['dorsal']
    return (next((j for j in de_campo if _plano(j.nombre_completo) in reales
                  and j.overall >= mejor.overall - MARGEN_FIGURA_REAL), None)
            or next((j for j in de_campo if j.overall >= mejor.overall - MARGEN_FIGURA
                     and principal in PREFERIDOS_PUESTO.get(j.puesto, ())), mejor))


def dorsales(equipo) -> dict:
    """
    Asigna y devuelve {id del jugador: dorsal}. Queda en j.dorsal (se guarda con la partida):
    quien ya estaba no cambia; el que llega conserva el suyo si está libre. La primera vez, el
    mejor jugador de campo lleva el dorsal principal del club.
    """
    jugadores = list(getattr(equipo, 'jugadores', []) or [])
    club = getattr(equipo, 'nombre', '')
    principal = de(equipo)['dorsal']
    usados, pendientes = set(), []

    def poner(j, n):
        j.dorsal, j.dorsal_club = n, club
        usados.add(n)

    antiguos = [j for j in jugadores if j.dorsal_club == club and j.dorsal]
    nuevos = [j for j in jugadores if not (j.dorsal_club == club and j.dorsal)]
    for j in antiguos:
        if DORSAL_PORTERO <= j.dorsal <= DORSAL_MAXIMO and j.dorsal not in usados:
            usados.add(j.dorsal)
        else:
            pendientes.append(j)
    orden = lambda j: (-j.overall, j.id, j.nombre, j.apellido)  # noqa: E731
    de_campo = sorted((j for j in nuevos if j.posicion != 'POR'), key=orden)
    figura = figura_de(equipo, de_campo)
    # la figura estrena el principal si está libre y en el club no hay otro mejor de campo
    if figura and principal not in usados and all(
            j.overall <= figura.overall + MARGEN_FIGURA for j in antiguos if j.posicion != 'POR'):
        poner(figura, principal)
        nuevos = [j for j in nuevos if j is not figura]
    for j in nuevos:
        portero = j.posicion == 'POR'
        if j.dorsal and j.dorsal not in usados and (portero or j.dorsal != DORSAL_PORTERO) \
                and DORSAL_PORTERO <= j.dorsal <= DORSAL_MAXIMO:
            poner(j, j.dorsal)
        else:
            pendientes.append(j)
    for j in sorted(pendientes, key=orden):
        portero = j.posicion == 'POR'
        preferidos = ((DORSAL_PORTERO,) if portero else ()) + PREFERIDOS_PUESTO.get(j.puesto, ()) \
            + PREFERIDOS_LINEA.get(j.posicion, ())
        libres = (n for n in (*preferidos, *range(2, DORSAL_MAXIMO + 1)) if n not in usados)
        poner(j, next(libres, DORSAL_MAXIMO))
    return {j.id: j.dorsal for j in jugadores}


def poner_dorsal(equipo, jugador, n: int):
    """Le da el dorsal `n` a un jugador del club. Si ya tenía dueño, los dos lo cambian; devuelve ese otro jugador (o None)."""
    dorsales(equipo)
    n = max(DORSAL_PORTERO, min(DORSAL_MAXIMO, int(n)))
    otro = next((q for q in equipo.jugadores if q is not jugador and q.dorsal == n), None)
    if otro is not None:
        otro.dorsal = jugador.dorsal
    jugador.dorsal = n
    return otro
