# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS CUENTAS PENDIENTES
El historial de tu club contra cada rival y qué partidos se juegan con más tensión: los clásicos de siempre
(data/clasicos.py) y los enemigos que te haces por el camino (enemigos.py).

- anotar(estado, rival, gf, gc, ...): suma el partido que acabas de jugar.
- con(estado, nombre): el historial contra uno. lista(estado): todos.
- tipo(estado, a, b): 'clasico', 'enemigo' o ''. frase(...): el historial en una línea.
Se guarda en datos_carrera['historial_rivales'][tu club][rival]. Sin pygame.
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

MAX_ULTIMOS = 10
NOMBRE_TIPO = {'clasico': "Clásico", 'enemigo': "Enemigo"}


def _mio(estado: dict) -> dict:
    """{rival: historial} de tu club actual. La primera vez cuenta lo ya jugado en la liga de esta temporada."""
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    todos = dc.get('historial_rivales')
    if not isinstance(todos, dict):
        todos = dc['historial_rivales'] = {}
    club = str(getattr(estado.get('mi_equipo'), 'nombre', '') or '')
    if not isinstance(todos.get(club), dict):
        todos[club] = {}
        try:
            mi, liga = estado.get('mi_equipo'), estado.get('liga')
            por_id = {e.id: e.nombre for e in getattr(liga, 'equipos', None) or []}
            for p in sorted(getattr(liga, 'calendario', None) or [], key=lambda p: p.jornada):
                if mi is None or not p.jugado or mi.id not in (p.local_id, p.visitante_id) or p.goles_local is None:
                    continue
                casa = p.local_id == mi.id
                rival = por_id.get(p.visitante_id if casa else p.local_id)
                if rival:
                    gf, gc = (p.goles_local, p.goles_visitante) if casa else (p.goles_visitante, p.goles_local)
                    _sumar(todos[club], rival, int(gf), int(gc), casa, 'liga', None, estado.get('temporada', 1))
        except Exception as e:
            logger.error(f"rivalidades: no se pudo leer lo jugado esta temporada: {e}")
    return todos[club]


def _sumar(d: dict, rival: str, gf: int, gc: int, casa: bool, comp: str, penales, temporada) -> dict:
    h = d.setdefault(rival, {'pj': 0, 'g': 0, 'e': 0, 'p': 0, 'gf': 0, 'gc': 0, 'ultimos': []})
    r = 'G' if gf > gc else 'P' if gf < gc else 'E'
    h['pj'] += 1
    h[r.lower()] += 1
    h['gf'] += gf
    h['gc'] += gc
    h['ultimos'] = (h['ultimos'] + [{'r': r, 'gf': gf, 'gc': gc, 'casa': bool(casa), 'comp': comp, 'temporada': int(temporada or 1),
                                     'penales': list(penales) if penales else None}])[-MAX_ULTIMOS:]
    return h


def anotar(estado: dict, rival: str, gf: int, gc: int, casa: bool = True, comp: str = 'liga', penales: Optional[tuple] = None) -> None:
    """Suma un partido al historial. `penales`: (tuyos, suyos) si hubo tanda. Nunca lanza."""
    try:
        if rival:
            _sumar(_mio(estado), rival, int(gf), int(gc), casa, comp, penales, estado.get('temporada', 1))
    except Exception as e:
        logger.error(f"rivalidades: no se pudo anotar el partido contra {rival}: {e}")


def en_casa(estado: dict, mio) -> bool:
    """¿El partido que se está cerrando es en tu cancha?"""
    if estado.get('match_mode') == 'copa':
        return (estado.get('partido_copa_dict') or {}).get('local') == getattr(mio, 'nombre', None)
    return getattr(estado.get('partido_actual'), 'local_id', None) == getattr(mio, 'id', -1)


def con(estado: dict, nombre: str) -> dict:
    """El historial contra ese club, con 'racha': (letra, cuántos seguidos) de los últimos partidos."""
    try:
        h = dict(_mio(estado).get(nombre) or {'pj': 0, 'g': 0, 'e': 0, 'p': 0, 'gf': 0, 'gc': 0, 'ultimos': []})
    except Exception as e:
        logger.error(f"rivalidades: no se pudo leer el historial contra {nombre}: {e}")
        h = {'pj': 0, 'g': 0, 'e': 0, 'p': 0, 'gf': 0, 'gc': 0, 'ultimos': []}
    letras = [u['r'] for u in h['ultimos']]
    n = 0
    while n < len(letras) and letras[-1 - n] == letras[-1]:
        n += 1
    h['racha'] = (letras[-1], n) if letras else ('', 0)
    return h


def tipo(estado: dict, a, b) -> str:
    """Por qué hay cuentas pendientes entre estos dos. Los enemigos solo cuentan si juega tu club."""
    if a is None or b is None:
        return ''
    try:
        from alpha_football.data.clasicos import es_clasico
        if es_clasico(a, b):
            return 'clasico'
        mi = estado.get('mi_equipo')
        from alpha_football import enemigos as EN
        for yo, otro in ((a, b), (b, a)):
            if mi is not None and getattr(yo, 'id', None) == mi.id and EN.es_enemigo(estado, otro.nombre):
                return 'enemigo'
    except Exception as e:
        logger.error(f"rivalidades: no se pudo saber si hay rivalidad: {e}")
    return ''


def _veces(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def frase(estado: dict, nombre: str) -> str:
    h = con(estado, nombre)
    if not h['pj']:
        return "Es la primera vez que los enfrentas con este club."
    r, n = h['racha']
    cola = {'G': f" Les has ganado {n} seguidos.", 'P': f" Te han ganado {n} seguidos.", 'E': f" Los últimos {n} fueron empates."}[r] if n >= 2 else ""
    return (f"{_veces(h['g'], 'victoria tuya', 'victorias tuyas')}, {_veces(h['e'], 'empate', 'empates')} y "
            f"{_veces(h['p'], 'suya', 'suyas')} en {_veces(h['pj'], 'partido', 'partidos')}.{cola}")


def lista(estado: dict) -> list:
    """[(nombre, historial, tipo, club o None)]: primero clásicos y enemigos, luego los más enfrentados."""
    from alpha_football import enemigos as EN
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    nombres = set(_mio(estado))
    clubes = {e.nombre: e for e in getattr(liga, 'equipos', None) or []}
    nombres |= {n for n, e in clubes.items() if mi is not None and e.id != mi.id}
    nombres |= set(EN.datos(estado)['activos'])
    filas = []
    for n in nombres:
        eq = clubes.get(n) or EN._club(estado, n)
        t = tipo(estado, mi, eq) if eq is not None else 'enemigo' if EN.es_enemigo(estado, n) else ''
        filas.append((n, con(estado, n), t, eq))
    return sorted(filas, key=lambda f: ({'clasico': 0, 'enemigo': 1}.get(f[2], 2), -f[1]['pj'], f[0]))
