# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL EQUIPO JUVENIL (lógica, sin pygame)
Liga Juvenil de ocho clubes (ida y vuelta, 14 fechas) y Copa de los Pelados a mitad de temporada (cuartos, semifinal
y final). Juegan solas por fecha del calendario: cada fecha son cuatro marcadores sorteados. Solo tu partido reparte
minutos, notas y goles; cantera_vida.py los convierte en desarrollo.

vida['liga']   {'temporada', 'clubes': [nombre...] (el tuyo es el 0), 'fuerza', 'ronda', 'tabla': [[pj,g,e,p,gf,gc]...],
                'ultima': [[i, j, gi, gj]...], 'mios': [[rival, gf, gc, en casa]...], 'goles': {clave: [nombre, club, n, id]}}
vida['torneo'] {'temporada', 'fase', 'clubes', 'fuerza', 'llaves': [[[i, j, gi, gj, gana]...]...], 'campeon', 'guion', 'visto'}
"""
from __future__ import annotations

import math
import random
from datetime import timedelta
from typing import Any, Optional

from alpha_football.data import cantera_banco as B

CLUBES, RONDAS = 8, 14
FASES = ("Cuartos de final", "Semifinal", "Final")
DIAS_TORNEO = (10, 16, 22)                       # días después de la mitad de la temporada
CUPOS = {'POR': 1, 'DEF': 4, 'MED': 3, 'DEL': 3}
BRECHA_RIVAL = 20                                # cuánto le falta a un equipo juvenil frente a su once de mayores
BRECHA_RELLENO = 24                              # los compañeros que no están en tu lista
PESO_GOL = {'POR': 0, 'DEF': 1, 'MED': 3, 'DEL': 6}
NOTA_BASE = 6.35


def fechas(estado: dict) -> list:
    """Los días de las 14 fechas de esta temporada."""
    from alpha_football import temporada as T
    a, b = T.inicio(estado) + timedelta(days=45), T.fin(estado) - timedelta(days=35)
    return [a + timedelta(days=round((b - a).days * i / (RONDAS - 1))) for i in range(RONDAS)]


def fechas_torneo(estado: dict) -> list:
    from alpha_football import temporada as T
    return [T.mitad(estado) + timedelta(days=d) for d in DIAS_TORNEO]


def _rivales(estado: dict, az: random.Random, cuantos: int) -> list:
    mi, liga = estado['mi_equipo'], estado.get('liga')
    otros = [e for e in getattr(liga, 'equipos', None) or [] if e is not mi and e.nombre != mi.nombre]
    return az.sample(otros, min(cuantos, len(otros)))


def _nuevos_clubes(estado: dict, az: random.Random) -> tuple:
    from alpha_football.market import nivel_club
    rivales = _rivales(estado, az, CLUBES - 1)
    clubes = [estado['mi_equipo'].nombre] + [e.nombre for e in rivales]
    fuerza = [0] + [int(nivel_club(e)) - BRECHA_RIVAL + az.randint(-3, 3) for e in rivales]
    return clubes, fuerza


def _goleadores(estado: dict, clubes: list, az: random.Random) -> list:
    """Dos nombres por rival: los que harán sus goles."""
    from alpha_football.cantera import _tipo_liga
    from alpha_football.nombres import nombre_unico
    from alpha_football.retiros import PAIS_POR_LIGA
    pais = PAIS_POR_LIGA.get(_tipo_liga(estado, estado['mi_equipo']), '')
    return [[]] + [[' '.join(nombre_unico(pais, az, reservar=False)) for _ in range(2)] for _ in clubes[1:]]


def nueva(estado: dict, az: random.Random) -> dict:
    clubes, fuerza = _nuevos_clubes(estado, az)
    return {'temporada': int(estado.get('temporada', 1) or 1), 'clubes': clubes, 'fuerza': fuerza, 'ronda': 0,
            'tabla': [[0] * 6 for _ in clubes], 'ultima': [], 'mios': [], 'goles': {},
            'nombres': _goleadores(estado, clubes, az)}


def cruces(n: int, ronda: int) -> list:
    """Los partidos de una fecha (método del círculo); en la segunda vuelta se cambia la cancha."""
    if n < 2:
        return []
    ids = list(range(n)) + ([-1] if n % 2 else [])
    m = len(ids)
    r = ronda % (m - 1)
    fila = [ids[0]] + ids[1:][-r:] + ids[1:][:-r] if r else ids
    pares = [(fila[i], fila[m - 1 - i]) for i in range(m // 2)]
    voltea = (ronda % 2 == 1) != (ronda >= m - 1)
    return [(b, a) if voltea else (a, b) for a, b in pares if -1 not in (a, b)]


def _poisson(az: random.Random, media: float) -> int:
    tope, k, p = math.exp(-media), 0, 1.0
    while True:
        p *= az.random()
        if p <= tope or k >= 8:
            return k
        k += 1


def _marcador(az: random.Random, fa: float, fb: float) -> tuple:
    d = (fa - fb) / 15
    return _poisson(az, max(.2, min(4.2, 1.45 * math.exp(d)))), _poisson(az, max(.2, min(4.2, 1.25 * math.exp(-d))))


# ════════════════════════════════════════════════════════════ tu partido
def alinear(chicos: list, fichas: dict) -> dict:
    """{id: minutos}. Juegan los mejores de cada línea; los demás entran un rato. El que descansa casi no juega."""
    minutos = {}
    for linea, cupo in CUPOS.items():
        grupo = sorted((j for j in chicos if j.posicion == linea),
                       key=lambda j: (fichas[j.id].get('foco') == 'descanso', -(j.overall + (fichas[j.id]['animo'] - 65) * .06), j.id))
        for i, j in enumerate(grupo):
            m = 90 if i < cupo else 30 if i < cupo + 3 else 0
            minutos[j.id] = min(m, 20) if fichas[j.id].get('foco') == 'descanso' else m
    return minutos


def fuerza_mia(estado: dict, chicos: list, minutos: dict) -> float:
    from alpha_football.market import nivel_club
    relleno = int(nivel_club(estado['mi_equipo'])) - BRECHA_RELLENO
    suma = sum(j.overall * minutos.get(j.id, 0) / 90 for j in chicos)
    usados = min(11.0, sum(minutos.values()) / 90)
    return (suma + relleno * max(0.0, 11 - usados)) / max(11.0, usados)


def jugar_mio(estado: dict, chicos: list, fichas: dict, fuerza_rival: float, az: random.Random) -> dict:
    """Tu partido: {'gf', 'gc', 'min': {id: minutos}, 'notas': {id: nota}, 'goles': [[minuto, id o 0]...], 'otros': [minuto...]}."""
    minutos = alinear(chicos, fichas)
    gf, gc = _marcador(az, fuerza_mia(estado, chicos, minutos), fuerza_rival)
    en_cancha = [j for j in chicos if minutos.get(j.id)]
    pesos = [PESO_GOL.get(j.posicion, 2) * minutos[j.id] / 90 * max(20, j.ataque) for j in en_cancha]
    faltan = max(0, 11 - sum(1 for j in en_cancha if minutos[j.id] >= 60))
    quienes, pesos = en_cancha + [None], pesos + [faltan * 2.2 * 60 + 1]
    goles = sorted([az.randint(3, 90), getattr(az.choices(quienes, weights=pesos)[0], 'id', 0)] for _ in range(gf))
    media = sum(j.overall for j in en_cancha) / len(en_cancha) if en_cancha else 0
    notas = {}
    for j in en_cancha:
        f = fichas[j.id]
        n = NOTA_BASE + (.45 if gf > gc else -.35 if gf < gc else 0) + az.gauss(0, .55) + (j.overall - media) * .035
        n += sum(.6 for _m, i in goles if i == j.id) + (f['animo'] - 65) * .008
        n += sum(B.RASGOS[r][3] for r in f['rasgos'] if r in B.RASGOS)
        if j.posicion in ('POR', 'DEF'):
            n += .35 if gc == 0 else -.12 * max(0, gc - 1)
        notas[j.id] = round(max(4.0, min(9.8, n)), 1)
    return {'gf': gf, 'gc': gc, 'min': minutos, 'notas': notas, 'goles': goles,
            'otros': sorted(az.randint(3, 90) for _ in range(gc))}


def _apuntar(liga: dict, i: int, j: int, gi: int, gj: int) -> None:
    for k, a, b in ((i, gi, gj), (j, gj, gi)):
        t = liga['tabla'][k]
        t[0] += 1
        t[1 if a > b else 2 if a == b else 3] += 1
        t[4] += a
        t[5] += b


def _anotar_gol(liga: dict, clave: str, nombre: str, club: int, ident: int = 0) -> None:
    fila = liga['goles'].setdefault(clave, [nombre, club, 0, ident])
    fila[2] += 1


def jugar_fecha(estado: dict, liga: dict, chicos: list, fichas: dict, az: random.Random) -> Optional[dict]:
    """Juega la fecha que sigue. Devuelve tu partido con 'rival' (None si no te tocó)."""
    mio, liga['ultima'] = None, []
    por_id = {j.id: j for j in chicos}
    for i, j in cruces(len(liga['clubes']), liga['ronda']):
        if 0 in (i, j):
            rival = i + j
            mio = jugar_mio(estado, chicos, fichas, liga['fuerza'][rival], az)
            mio['rival'], mio['casa'] = liga['clubes'][rival], i == 0
            gi, gj = (mio['gf'], mio['gc']) if i == 0 else (mio['gc'], mio['gf'])
            liga['mios'].append([rival, mio['gf'], mio['gc'], i == 0])
            for _m, ident in mio['goles']:
                if ident in por_id:
                    _anotar_gol(liga, str(ident), por_id[ident].nombre_completo, 0, ident)
        else:
            gi, gj = _marcador(az, liga['fuerza'][i], liga['fuerza'][j])
        for club, goles in ((i, gi), (j, gj)):
            for _ in range(goles if club else 0):
                k = 0 if az.random() < .45 else 1 if az.random() < .5 else 2
                if k < 2:                          # los demás goles los hace cualquiera
                    _anotar_gol(liga, f"{club}|{k}", liga['nombres'][club][k], club)
        _apuntar(liga, i, j, gi, gj)
        liga['ultima'].append([i, j, gi, gj])
    liga['ronda'] += 1
    return mio


def tabla(liga: dict) -> list:
    """[(índice del club, pts, [pj,g,e,p,gf,gc])] ordenada."""
    filas = [(i, t[1] * 3 + t[2], t) for i, t in enumerate(liga['tabla'])]
    return sorted(filas, key=lambda x: (-x[1], -(x[2][4] - x[2][5]), -x[2][4], x[0]))


def goleadores(liga: dict, n: int = 5) -> list:
    return sorted(liga['goles'].values(), key=lambda g: (-g[2], g[1] != 0, g[0]))[:n]


# ════════════════════════════════════════════════════════════ la copa de mitad de año
def torneo_nuevo(estado: dict, az: random.Random) -> dict:
    clubes, fuerza = _nuevos_clubes(estado, az)
    orden = list(range(len(clubes)))
    az.shuffle(orden)
    return {'temporada': int(estado.get('temporada', 1) or 1), 'fase': 0, 'clubes': clubes, 'fuerza': fuerza,
            'vivos': orden, 'llaves': [], 'campeon': None, 'guion': [], 'visto': False}


def jugar_fase(estado: dict, t: dict, chicos: list, fichas: dict, az: random.Random) -> Optional[dict]:
    """Juega cuartos, semifinal o final. Devuelve tu partido o None."""
    mio, pasan, llaves = None, [], []
    v = t['vivos']
    for k in range(0, len(v) - 1, 2):
        i, j = v[k], v[k + 1]
        if j == 0:
            i, j = j, i
        if i == 0:
            mio = jugar_mio(estado, chicos, fichas, t['fuerza'][j], az)
            mio['rival'], gi, gj = t['clubes'][j], mio['gf'], mio['gc']
        else:
            gi, gj = _marcador(az, t['fuerza'][i], t['fuerza'][j])
        gana = i if gi > gj else j if gj > gi else az.choice((i, j))
        if i == 0:
            mio['gana'], mio['penales'] = gana == 0, gi == gj
        llaves.append([i, j, gi, gj, gana])
        pasan.append(gana)
    t['llaves'].append(llaves)
    t['vivos'] = pasan
    if len(v) % 2:
        t['vivos'].append(v[-1])
    if mio is not None:
        mio['fase'] = t['fase']
        t['guion'], t['visto'] = guion(mio, chicos, az), False
        t['guion_fase'], t['guion_rival'] = t['fase'], mio['rival']
    t['fase'] += 1
    if len(t['vivos']) == 1:
        t['campeon'] = t['vivos'][0]
    return mio


def guion(p: dict, chicos: list, az: random.Random) -> list:
    """El partido en 4 a 7 viñetas: [{'tipo', 'min', 'texto', 'quien', 'marcador'}]."""
    por_id = {j.id: j for j in chicos}
    campo = sorted((j for j in chicos if p['min'].get(j.id)), key=lambda j: -p['notas'].get(j.id, 0))
    lider = campo[0] if campo else None

    def linea(tipo: str, quien: Any) -> str:
        return az.choice(B.RELATO[tipo]).format(c=getattr(quien, 'apellido', '') or "el nueve", rival=p['rival'])

    def cuadro(tipo, minuto, quien, gf, gc):
        return {'tipo': tipo, 'min': minuto, 'texto': linea(tipo, quien), 'quien': getattr(quien, 'id', 0), 'marcador': [gf, gc]}
    hechos = [(m, 'gol', por_id.get(i)) for m, i in p['goles']] + [(m, 'gol_otro', None) for m in p['otros']]
    hechos.sort(key=lambda h: h[0])
    if len(hechos) > 4:                                      # en una goleada se cuentan el primero y los últimos
        cuentan = {0, *range(len(hechos) - 3, len(hechos))}
    else:
        cuentan = set(range(len(hechos)))
    out, gf, gc = [cuadro('salida', 0, lider, 0, 0)], 0, 0
    for k, (m, tipo, quien) in enumerate(hechos):
        gf, gc = gf + (tipo == 'gol'), gc + (tipo == 'gol_otro')
        if k in cuentan:
            out.append(cuadro(tipo, m, quien, gf, gc))
    if len(hechos) < 3:
        arquero = next((j for j in campo if j.posicion == 'POR'), None)
        extra = cuadro('atajada', 0, arquero, 0, 0) if az.random() < .5 else cuadro('ocasion', 0, lider, 0, 0)
        m = az.randint(20, 85)
        extra['min'] = m
        extra['marcador'] = [sum(1 for h in hechos if h[1] == 'gol' and h[0] <= m), sum(1 for h in hechos if h[1] != 'gol' and h[0] <= m)]
        out.append(extra)
        out.sort(key=lambda v: v['min'])
    if p.get('penales'):
        out.append(cuadro('penales', 90, lider, gf, gc))
    cierre = 'pierde' if not p.get('gana') else 'campeon' if p.get('fase') == len(FASES) - 1 else 'gana'
    out.append(cuadro(cierre, 90, lider, gf, gc))
    return out
