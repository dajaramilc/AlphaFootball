# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Retos: situaciones ya armadas para jugar en 15 a 60 minutos.
Sin pygame. Una «corrida» es un dict con la misma forma que un torneo (equipos copiados, reglas, fechas, estado físico),
así que el partido, las bajas y la cancha son los de la Copa Alpha. Nada de esto toca la carrera. El avance y las medallas
se guardan en `saves/torneos/retos.json`.
"""
from __future__ import annotations

import json
import logging
import os
import random
import time
import zlib
from datetime import date
from typing import Optional

from alpha_football import engine, formaciones as F, reloj_partido as RJ, tanda as TD, torneo_libre as TL
from alpha_football.models import Equipo

logger = logging.getLogger(__name__)

VERSION = 1
SEMILLA_BASE = 1906          # con esta se rellenan los planteles de los retos
METALES = ('bronce', 'plata', 'oro')
NOMBRE_METAL = {'bronce': "Bronce", 'plata': "Plata", 'oro': "Oro"}
TOTAL_MEDALLAS = 0          # se calcula al final, con la lista de retos


# ════════════════════════════════════════════════════════════ armar equipos

def clubes_fijos(cargar) -> dict:
    """La base con los suplentes de relleno siempre iguales. Al cargarla, los planteles cortos se completan al azar
    y con nombres que no se hayan usado en la sesión: sin esto, el reto del día saldría distinto en cada computador."""
    from alpha_football import nombres, paises
    for tipo in paises.TIPOS_LIGA:      # los módulos de datos gastan azar al importarse: primero, para que no cuente
        for division in (1, 2):
            paises.cargar_datos_liga(tipo, division)
    azar, usados = random.getstate(), set(nombres._USADOS)
    random.seed(SEMILLA_BASE)
    nombres._USADOS.clear()
    try:
        return cargar()
    finally:
        random.setstate(azar)
        nombres._USADOS.clear()
        nombres._USADOS.update(usados)


def buscar(clubes: dict, nombre: str, media: float = 75.0, fuera: tuple = ()) -> Equipo:
    """El club pedido; si el editor le cambió el nombre, el de media más parecida (nunca falla)."""
    from alpha_football.data.escudos_clubes import ALIAS
    for n in (nombre, ALIAS.get(nombre)):             # el nombre de fábrica y el de siempre son el mismo club
        if n in clubes and n not in fuera:
            return clubes[n]
    libres = [e for n, e in clubes.items() if n not in fuera]
    return min(libres, key=lambda e: abs(TL.media_once(e) - media))


def buscar_varios(clubes: dict, pedidos, fuera: tuple = ()) -> list:
    """Varios clubes de (nombre, media), siempre distintos entre sí y de los de `fuera`."""
    out = []
    for n, m in pedidos:
        out.append(buscar(clubes, n, m, tuple(fuera) + tuple(e.nombre for e in out)))
    return out


def _copia(e: Equipo) -> dict:
    return TL.copia(e)


def pais_del_jugador(j) -> str:
    return str(getattr(j, 'nacionalidad', '') or '')


def mejores_de(clubes: dict, criterio, cupos: dict, clave=None) -> list:
    """Los mejores de toda la base que cumplen `criterio`, por línea (`cupos`: {'POR': 2, …}), sin repetir nombre."""
    todos = sorted((j for e in clubes.values() for j in e.jugadores if criterio(j)),
                   key=clave or (lambda j: (-j.overall, j.apellido)))
    elegidos, vistos, faltan = [], set(), dict(cupos)
    for j in todos:
        if faltan.get(j.posicion, 0) > 0 and (j.nombre, j.apellido) not in vistos:
            vistos.add((j.nombre, j.apellido))
            elegidos.append(j)
            faltan[j.posicion] -= 1
    return elegidos


def _con_plantel(club: dict, jugadores: list) -> dict:
    """El club `club` (ya copiado) vistiendo a otros jugadores."""
    d = json.loads(json.dumps(club))
    d['jugadores'] = [json.loads(json.dumps(j.to_dict())) for j in jugadores]
    d['cobra_libres'] = d['cobra_corners'] = d['capitan'] = 0
    d['ordenes'] = {}
    e = TL.copia(Equipo.from_dict(d))
    return e


def figura(e: Equipo):
    """El de mayor media: el que sale en la foto."""
    return max(e.jugadores, key=lambda j: (j.overall, j.posicion != 'POR'))


def fisico(t: dict, nombre: str, jugadores, **datos) -> None:
    """Marca estado físico inicial (lesion en semanas, sanc, energia) a esos jugadores (por id)."""
    for j in jugadores:
        t['estado'][nombre].setdefault(str(j.id), {}).update(datos)


def _ids(e_dict: dict) -> list:
    return Equipo.from_dict(json.loads(json.dumps(e_dict))).jugadores


# ════════════════════════════════════════════════════════════ la corrida

def _corrida(reto_id: str, equipos: list, mio: str, semilla: int, **mas) -> dict:
    """`equipos`: dicts de club ya copiados (el primero suele ser el tuyo)."""
    reglas = {'tarjetas': True, 'lesiones': True, 'cansancio': True, 'neutral': False, 'puntos': 3, 'visitante': False}
    reglas.update(mas.pop('reglas', {}))
    t = {'version': VERSION, 'reto': reto_id, 'semilla': semilla, 'mio': mio, 'reglas': reglas,
         'equipos': {d['nombre']: d for d in equipos}, 'estado': {d['nombre']: {} for d in equipos}, 'once': {},
         'medias': {d['nombre']: TL.media_once(Equipo.from_dict(json.loads(json.dumps(d)))) for d in equipos},
         'grupos': [[d['nombre'] for d in equipos]], 'fechas': [], 'fin': None, 'goles': {}, 'asistencias': {},
         'podio': [], 'mejor': 0, 'tandas': [], 'formato': 'reto'}
    t.update(mas)
    return t


def _fecha(t: dict, nombre: str, partidos: list, etapa: str = 'reto') -> None:
    t['fechas'].append({'nombre': nombre, 'etapa': etapa, 'partidos': partidos})


def _p(l: str, v: str, **mas) -> dict:
    return TL._partido(l, v, **mas)


def mi_partido(t: dict, i: int) -> Optional[dict]:
    return next((p for p in t['fechas'][i]['partidos'] if t['mio'] in (p['l'], p['v'])), None)


def mis_partidos(t: dict) -> list:
    """[(gf, gc, pen_mio, pen_rival, partido)] de los que ya jugaste."""
    out = []
    for i in range(len(t['fechas'])):
        p = mi_partido(t, i)
        if p is None or not TL.jugado(p):
            continue
        local = p['l'] == t['mio']
        gf, gc = (p['gl'], p['gv']) if local else (p['gv'], p['gl'])
        pen = p.get('pen')
        a, b = (pen if local else pen[::-1]) if pen else (None, None)
        out.append((gf, gc, a, b, p))
    return out


def gano(x: tuple) -> bool:
    """Ganó ese partido (en los 90 o en la tanda). Con global, manda la llave."""
    gf, gc, a, b, p = x
    previo = p.get('previo')
    if previo:
        mio, suyo = _global(p, gf, gc)
        return mio > suyo if mio != suyo else a is not None and a > b
    return gf > gc if gf != gc else a is not None and a > b


def _global(p: dict, gf: int, gc: int) -> tuple:
    """El global desde tu lado: `previo` es [tus goles, los suyos] de la ida."""
    antes = p.get('previo') or (0, 0)
    return gf + antes[0], gc + antes[1]


def puntos(partidos: list) -> int:
    return sum(3 if x[0] > x[1] else 1 if x[0] == x[1] else 0 for x in partidos)


def puesto(t: dict) -> int:
    return next(i for i, f in enumerate(TL.tabla(t, 0)) if f['nombre'] == t['mio']) + 1


def terminado(t: dict) -> bool:
    return t['fin'] is not None


def fecha_actual(t: dict) -> Optional[int]:
    if terminado(t):
        return None
    return TL.fecha_actual(t)


def _descansos(t: dict) -> None:
    """Las fechas en las que no juegas (liga de cinco) se juegan solas antes de llegar a la tuya."""
    while True:
        i = TL.fecha_actual(t)
        if i is None or mi_partido(t, i) is not None:
            return
        for k, p in enumerate(t['fechas'][i]['partidos']):
            if not TL.jugado(p):
                _simular_ajeno(t, (i, k))


def proximo(t: dict) -> Optional[tuple]:
    """(fecha, partido) que te toca."""
    i = fecha_actual(t)
    if i is None:
        return None
    for k, p in enumerate(t['fechas'][i]['partidos']):
        if t['mio'] in (p['l'], p['v']) and not TL.jugado(p):
            return i, k
    return None


def partido(t: dict, ref: tuple) -> dict:
    return TL.partido(t, ref)


def equipo(t: dict, nombre: str) -> Equipo:
    e = TL.equipo(t, nombre)
    if nombre == t['mio'] and nombre not in t['once'] and t.get('mentalidad'):
        e.mentalidad = t['mentalidad']
    return e


# ════════════════════════════════════════════════════════════ el partido

def arranque(p: dict) -> Optional[dict]:
    a = p.get('arranque')
    return a if isinstance(a, dict) else None


def necesita_penales(t: dict, p: dict, gl: int, gv: int) -> bool:
    """¿Con ese marcador no hay ganador y el reto lo exige?"""
    if not p.get('desempate') or (t.get('fin') is not None):
        return False
    previo = p.get('previo')
    if previo:
        local = p['l'] == t['mio']
        gf, gc = (gl, gv) if local else (gv, gl)
        a, b = _global(p, gf, gc)
        return a == b
    return gl == gv


def goles_previos_eventos(t: dict, p: dict, local: Equipo, visitante: Equipo) -> list:
    """Los goles que ya iban cuando arrancas a mitad de partido (para el resumen del final)."""
    a = arranque(p)
    if not a:
        return []
    azar = random.Random(t['semilla'] * 7 + 3)
    eventos = []
    for lado, eq, n in (('l', local, a.get('gl', 0)), ('v', visitante, a.get('gv', 0))):
        once = engine._once_titular(eq)
        atacan = [j for j in once if j.posicion in ('DEL', 'MED')] or once
        for i in range(n):
            j = azar.choice(atacan)
            minuto = min(a['min'] - 1, 8 + azar.randrange(20) + i * 22)
            eventos.append({'minuto': minuto, 'tipo': 'gol', 'lado': lado, 'equipo_id': eq.id, 'jugador': j,
                            'jugador_id': j.id, 'detalle': f"Gol de {j.nombre_completo}", '_aplicado': True})
    return sorted(eventos, key=lambda e: e['minuto'])


def simular_partido(t: dict, ref: tuple, local: Equipo, visitante: Equipo, ctx=None, **extra) -> engine.Resultado:
    """Juega el partido al instante, con su marcador y minuto de arranque. `extra`: lo que pide el motor (ambiente…)."""
    p = partido(t, ref)
    mio = local if t['mio'] == p['l'] else visitante
    ments = {'ment_l' if mio is local else 'ment_v': getattr(mio, 'mentalidad', 'normal') or 'normal'}
    a = arranque(p)

    def empata(gl, gv):
        return necesita_penales(t, p, gl, gv)
    with TL.cancha(t):
        if not a:
            return engine.simular_partido(local, visitante, aplicar_fisico=False, ctx=ctx, si_empata=empata, **ments, **extra)
        from alpha_football import partido_ctx as PCX
        if ctx is None:
            ctx = PCX.nuevo_estado(local, visitante, engine._once_titular(local), engine._once_titular(visitante))
        ctx.fin = 90 + random.randint(*engine.ADICION)
        dgl, dgv, eventos = engine.simular_rango(local, visitante, a['min'] + 1, ctx.fin,
                                                 goles_previos=(a['gl'], a['gv']), ctx=ctx, **ments)
        if empata(a['gl'] + dgl, a['gv'] + dgv):
            ctx.a_la_prorroga()
            pgl, pgv, mas = engine.simular_rango(local, visitante, RJ.INICIO + 1, ctx.fin,
                                                 goles_previos=(a['gl'] + dgl, a['gv'] + dgv), ctx=ctx, **ments)
            dgl, dgv, eventos = dgl + pgl, dgv + pgv, eventos + mas
    gl, gv = a['gl'] + dgl, a['gv'] + dgv
    return engine.Resultado(local.nombre, visitante.nombre, gl, gv, ctx=ctx, notas=PCX.notas_finales(ctx, gl, gv),
                            eventos=goles_previos_eventos(t, p, local, visitante) + eventos)


def anotar(t: dict, ref: tuple, gl: int, gv: int, ctx=None, pen: Optional[tuple] = None,
           locales: Optional[tuple] = None) -> bool:
    """Registra tu partido UNA vez: bajas, resto de la fecha y, si ya no queda nada, las medallas."""
    p = partido(t, ref)
    if TL.jugado(p) or terminado(t):
        return False
    hace_falta = necesita_penales(t, p, gl, gv)
    if hace_falta and (not pen or pen[0] == pen[1]):
        raise ValueError("Ese partido se define por penales")
    local, visitante = locales or (equipo(t, p['l']), equipo(t, p['v']))
    p.update(gl=int(gl), gv=int(gv), pen=list(pen) if pen and hace_falta else None)
    p['prorroga'] = ctx is not None and ctx.prorroga
    TL._fisico(t, p['l'], local, ctx, 'l')
    TL._fisico(t, p['v'], visitante, ctx, 'v')
    TL._anotar_goles(t, ctx, p['l'], p['v'])
    for k, q in enumerate(t['fechas'][ref[0]]['partidos']):      # los otros partidos de la fecha se juegan solos
        if not TL.jugado(q):
            _simular_ajeno(t, (ref[0], k))
    _descansos(t)
    _cerrar(t)
    return True


def _simular_ajeno(t: dict, ref: tuple) -> None:
    p = partido(t, ref)
    a, b = equipo(t, p['l']), equipo(t, p['v'])
    with TL.cancha(t):
        res = engine.simular_partido(a, b, aplicar_fisico=False)
    p.update(gl=res.goles_local, gv=res.goles_visitante)
    TL._fisico(t, p['l'], a, res.ctx, 'l')
    TL._fisico(t, p['v'], b, res.ctx, 'v')


def simular(t: dict, ref: Optional[tuple] = None) -> bool:
    """Juega solo tu próximo partido (botón de prueba y calibración)."""
    ref = ref or proximo(t)
    if ref is None:
        return False
    p = partido(t, ref)
    local, visitante = equipo(t, p['l']), equipo(t, p['v'])
    res = simular_partido(t, ref, local, visitante)
    gl, gv = res.goles_local, res.goles_visitante
    pen = TL.tanda(local, visitante, res.ctx) if necesita_penales(t, p, gl, gv) else None
    return anotar(t, ref, gl, gv, res.ctx, pen, (local, visitante))


def simular_todo(t: dict) -> None:
    if t['reto'] == 'penales':
        while not terminado(t):
            simular_tanda(t)
        return
    while not terminado(t) and simular(t):
        pass


def _cerrar(t: dict) -> None:
    """Si ya no queda nada por jugar (o ya no se puede sacar ni bronce), reparte las medallas."""
    if t['fin'] is not None:
        return
    reto = RETOS[t['reto']]
    if proximo(t) is None or (reto.get('eliminado') and reto['eliminado'](t)):
        t['fin'] = medallas_de(t)


def medallas_de(t: dict) -> list:
    """[bronce, plata, oro] ganadas con lo jugado. Ganar una de arriba trae las de abajo."""
    logro = [bool(cond(t)) for _texto, cond in RETOS[t['reto']]['medallas']]
    return [any(logro[i:]) for i in range(3)]


# ════════════════════════════════════════════════════════════ la tanda de penales

def portero_de(e: Equipo):
    return max((j for j in e.jugadores if j.posicion == 'POR'), key=lambda j: j.overall, default=None)


def nueva_tanda(t: dict, rng=None) -> dict:
    """La tanda que toca: tus once mejores pateadores contra el portero de turno."""
    n = len(t['tandas'])
    rival = equipo(t, t['rivales'][n])
    mio = equipo(t, t['mio'])
    mejores = lambda e: sorted(e.jugadores, key=lambda j: (-j.penales, -j.overall))
    return TD.nueva(mejores(mio)[:11], mejores(rival)[:11], portero_de(mio), portero_de(rival), rng)


def anotar_tanda(t: dict, a: int, b: int) -> bool:
    """Registra la tanda que acaba de terminar. Perder una cierra el reto."""
    if terminado(t) or a == b:
        return False
    t['tandas'].append([int(a), int(b)])
    if a < b or len(t['tandas']) >= len(t['rivales']):
        t['fin'] = medallas_de(t)
    return True


def tandas_ganadas(t: dict) -> int:
    return sum(1 for a, b in t['tandas'] if a > b)


def simular_tanda(t: dict) -> None:
    tn = nueva_tanda(t)
    TD.resolver(tn)
    anotar_tanda(t, *TD.marcador(tn))


# ════════════════════════════════════════════════════════════ el mercado de oferta

PRESUPUESTO = 120           # millones de mentira
FORMACION_OFERTA = (('POR', 1), ('DEF', 4), ('MED', 3), ('DEL', 3))
OPCIONES_LINEA = {'POR': 6, 'DEF': 9, 'MED': 8, 'DEL': 8}


def precio(j) -> int:
    """El precio crece rápido con la media: la estrella cuesta lo que un equipo entero de baratos."""
    return max(1, round(1.2 * 1.19 ** (j.overall - 66)))


def oferta(clubes: dict, semilla: int) -> dict:
    """{línea: [jugador…]} de la lista con precios: variada y siempre con opciones baratas."""
    azar, out = random.Random(semilla), {}
    for linea, n in OPCIONES_LINEA.items():
        pozo = sorted((j for e in clubes.values() for j in e.jugadores if j.posicion == linea),
                      key=lambda j: (-j.overall, j.apellido))
        vistos, unicos = set(), []
        for j in pozo:
            if (j.nombre, j.apellido) not in vistos:
                vistos.add((j.nombre, j.apellido))
                unicos.append(j)
        tramos = [[j for j in unicos if a <= j.overall < b] for a, b in ((85, 100), (80, 85), (75, 80), (70, 75), (60, 70))]
        cuantos = {6: (1, 1, 1, 1, 2), 9: (1, 2, 2, 2, 2), 8: (1, 2, 2, 1, 2)}[n]
        fila = []
        for tramo, k in zip(tramos, cuantos):
            fila += azar.sample(tramo, min(k, len(tramo)))
        falta = n - len(fila)
        if falta > 0:
            fila += azar.sample([j for j in unicos if j not in fila and j.overall < 85], falta)
        out[linea] = sorted(fila, key=lambda j: -j.overall)
    return out


def once_barato(of: dict) -> list:
    """El once más barato posible (para comprobar que siempre hay algo que comprar)."""
    return [j for linea, n in FORMACION_OFERTA for j in sorted(of[linea], key=lambda j: (precio(j), -j.overall))[:n]]


def once_listo(of: dict, rng: random.Random) -> list:
    """Un once sensato dentro del presupuesto: sube de nivel donde más rinde por cada millón."""
    elegido = once_barato(of)
    while True:
        gasto = sum(precio(j) for j in elegido)
        mejoras = []
        for i, j in enumerate(elegido):
            for c in of[j.posicion]:
                sube = precio(c) - precio(j)
                if c not in elegido and c.overall > j.overall and gasto + sube <= PRESUPUESTO:
                    mejoras.append(((c.overall - j.overall) / max(1, sube) + rng.random() * .2, i, c))
        if not mejoras:
            return elegido
        _r, i, c = max(mejoras, key=lambda x: x[0])
        elegido[i] = c


def poner_once(t: dict, jugadores: list) -> None:
    """Guarda el once comprado como la plantilla del club (con un banco de relleno sin precio)."""
    base = t['equipos'][t['mio']]
    relleno = [Equipo.from_dict(json.loads(json.dumps(base))).jugadores]
    comprados = {j.nombre_completo for j in jugadores}      # al cambiar el once, los de antes no se repiten en el banco
    baratos = sorted((j for j in relleno[0] if j.overall < 76 and j.nombre_completo not in comprados), key=lambda j: j.overall)[:6]
    nuevo = _con_plantel(base, list(jugadores) + baratos)
    once = [i for i in F.mejor_once(Equipo.from_dict(json.loads(json.dumps(nuevo))).jugadores[:11], "4-3-3")]
    t['equipos'][t['mio']] = nuevo
    t['once'][t['mio']] = {'titulares': once, 'formacion': "4-3-3", 'convocados': list(range(11, len(nuevo['jugadores'])))}
    t['estado'][t['mio']] = {}
    t['medias'][t['mio']] = TL.media_once(Equipo.from_dict(json.loads(json.dumps(nuevo))))
    t['comprado'] = True


def listo_para_jugar(t: dict) -> bool:
    return t['reto'] != 'mercado' or bool(t.get('comprado'))


# ════════════════════════════════════════════════════════════ los retos

def _liga_contra(t: dict, rivales: list, casa_alternada: bool = True, rotulo: str = "Fecha") -> None:
    for i, r in enumerate(rivales):
        l, v = (t['mio'], r) if i % 2 == 0 or not casa_alternada else (r, t['mio'])
        _fecha(t, f"{rotulo} {i + 1} de {len(rivales)}", [_p(l, v)])


def _armar_colista(clubes, semilla):
    rivales = buscar_varios(clubes, (("Colonia Perfume", 74.5), ("Hamburguesa SV", 74.4), ("Unión Sin Muro", 75),
                                                  ("Mönchen-Trabalenguas", 75), ("Salchicha de Frankfurt", 75), ("Bayer Neverkusen", 79.5)))
    yo = buscar(clubes, "Schalke Cero Puntos", 73.0, tuple(e.nombre for e in rivales))
    t = _corrida('colista', [_copia(yo)] + [_copia(e) for e in rivales], yo.nombre, semilla)
    _liga_contra(t, [e.nombre for e in rivales])
    return t


def _armar_remontada(clubes, semilla):
    yo, rival = buscar_varios(clubes, (("Real Vardrid", 86.6), ("Manchester Billete", 85.5)))
    t = _corrida('remontada', [_copia(yo), _copia(rival)], yo.nombre, semilla)
    _fecha(t, "Semifinal · vuelta", [_p(yo.nombre, rival.nombre, previo=[0, 3], desempate=True)])
    return t


def _armar_minuto60(clubes, semilla):
    yo, rival = buscar_varios(clubes, (("Pool de Higado", 84.5), ("Milan Abuelo", 81.5)))
    t = _corrida('minuto60', [_copia(yo), _copia(rival)], yo.nombre, semilla, reglas={'neutral': True}, mentalidad='ofensiva')
    _fecha(t, "Final · faltan treinta", [_p(yo.nombre, rival.nombre, arranque={'min': 60, 'gl': 0, 'gv': 2}, desempate=True)])
    return t


def _armar_nueve(clubes, semilla):
    yo, rival = buscar_varios(clubes, (("Boca Grande", 75.9), ("Flamenguito", 77.3)))
    t = _corrida('nueve', [_copia(yo), _copia(rival)], yo.nombre, semilla, reglas={'neutral': True})
    plantel = _ids(t['equipos'][yo.nombre])
    once = [plantel[i] for i in F.mejor_once(plantel, "4-3-3")]
    disponibles = [j for j in once if j.posicion == 'POR'][:1]
    for linea, n in (('DEF', 4), ('MED', 3), ('DEL', 1)):
        disponibles += [j for j in once if j.posicion == linea][:n]
    fisico(t, yo.nombre, [j for j in plantel if not any(j.id == x.id for x in disponibles)], lesion=99)
    _fecha(t, "Final · nueve contra once", [_p(yo.nombre, rival.nombre, desempate=True)])
    return t


def _armar_sin_energia(clubes, semilla):
    yo, rival = buscar_varios(clubes, (("Inter de Milan Roto", 84.0), ("Napoli Pizzeria", 81.8)))
    t = _corrida('sin_energia', [_copia(yo), _copia(rival)], yo.nombre, semilla, reglas={'neutral': True})
    fisico(t, yo.nombre, _ids(t['equipos'][yo.nombre]), energia=28.0)
    _fecha(t, "Final · sin piernas", [_p(yo.nombre, rival.nombre, desempate=True)])
    return t


def _armar_juveniles(clubes, semilla):
    base = buscar(clubes, "FC Farcelona", 86.5)
    rivales = buscar_varios(clubes, fuera=(base.nombre,), pedidos=(("Rayo Vallecansado", 76.7), ("Sevilla Sin Monchi", 75.0),
                                                                   ("Gordona", 75.2)))
    chicos = mejores_de(clubes, lambda j: j.edad < 21 and j.posicion != 'POR', {'DEF': 6, 'MED': 6, 'DEL': 5},
                        clave=lambda j: (-j.overall, j.apellido))
    arqueros = mejores_de(clubes, lambda j: j.edad < 23 and j.posicion == 'POR', {'POR': 2})
    yo = _con_plantel(_copia(base), arqueros + chicos)
    t = _corrida('juveniles', [yo] + [_copia(e) for e in rivales], base.nombre, semilla)
    _liga_contra(t, [e.nombre for e in rivales], rotulo="Copa de los adultos ·")
    return t


def _armar_nacionalidad(clubes, semilla):
    base = buscar(clubes, "Penarol Roto", 72.0)
    rivales = buscar_varios(clubes, fuera=(base.nombre,), pedidos=(("River Au", 76.5), ("Palmerinha", 76.8), ("Flaco de bilbao", 80.6)))
    charruas = mejores_de(clubes, lambda j: pais_del_jugador(j) == "Uruguay", {'POR': 2, 'DEF': 6, 'MED': 6, 'DEL': 4})
    yo = _con_plantel(_copia(base), charruas)
    t = _corrida('nacionalidad', [yo] + [_copia(e) for e in rivales], base.nombre, semilla, reglas={'neutral': True})
    for i, (rotulo, r) in enumerate(zip(("Cuartos de final", "Semifinal", "Final"), rivales)):
        _fecha(t, rotulo, [_p(base.nombre, r.nombre, desempate=True)])
    return t


def _armar_gigantes(clubes, semilla):
    yo = buscar(clubes, "Flaco de bilbao", 80.6)
    rivales = buscar_varios(clubes, fuera=(yo.nombre,), pedidos=(("Pool de Higado", 84.5), ("FC Farcelona", 86.5), ("Real Vardrid", 86.6)))
    t = _corrida('gigantes', [_copia(yo)] + [_copia(e) for e in rivales], yo.nombre, semilla, reglas={'neutral': True})
    for rotulo, r in zip(("Cuartos de final", "Semifinal", "Final"), rivales):
        _fecha(t, rotulo, [_p(yo.nombre, r.nombre, desempate=True)])
    return t


def _armar_cerrojo(clubes, semilla):
    yo = buscar(clubes, "Patetico de Madriz", 82.7)
    rivales = buscar_varios(clubes, fuera=(yo.nombre,), pedidos=(("Flaco de bilbao", 80.6), ("FC Farcelona", 86.5),
                                                               ("Real Vardrid", 86.6)))
    t = _corrida('cerrojo', [_copia(yo)] + [_copia(e) for e in rivales], yo.nombre, semilla, mentalidad='autobus')
    _liga_contra(t, [e.nombre for e in rivales], rotulo="Cerrojo")
    return t


def _armar_clasico(clubes, semilla):
    yo, rival = buscar_varios(clubes, (("FC Farcelona", 86.5), ("Real Vardrid", 86.6)))
    t = _corrida('clasico', [_copia(yo), _copia(rival)], yo.nombre, semilla)
    plantel = _ids(t['equipos'][yo.nombre])
    crack = max(plantel, key=lambda j: (j.overall, j.ataque))
    fisico(t, yo.nombre, [crack], sanc=99)
    fisico(t, yo.nombre, [j for j in plantel if j.id != crack.id], energia=78.0)
    t['figura_fuera'] = crack.nombre_completo
    _fecha(t, "El clásico", [_p(rival.nombre, yo.nombre)])
    return t


def _armar_penales(clubes, semilla):
    yo = buscar(clubes, "Boca Grande", 75.9)
    todos = sorted((e for e in clubes.values() if e.nombre != yo.nombre and portero_de(e)),
                   key=lambda e: (portero_de(e).overall, e.nombre))
    azar = random.Random(semilla)
    tramos = [todos[int(len(todos) * a):max(int(len(todos) * a) + 1, int(len(todos) * b))]
              for a, b in ((.15, .25), (.40, .50), (.65, .72), (.85, .90), (.97, 1.0))]
    rivales = []
    for tramo in tramos:
        rivales.append(azar.choice([e for e in tramo if e not in rivales] or tramo))
    t = _corrida('penales', [_copia(yo)] + [_copia(e) for e in rivales], yo.nombre, semilla,
                 rivales=[e.nombre for e in rivales])
    return t


def _armar_relampago(clubes, semilla):
    rivales = buscar_varios(clubes, (("Boca Grande", 75.9), ("River Au", 76.5), ("Pincharratas de La Plata", 74.5),
                                                  ("Rosario Canalla", 73.3)))
    yo = buscar(clubes, "San Lorenzont", 70.5, tuple(e.nombre for e in rivales))
    t = _corrida('relampago', [_copia(yo)] + [_copia(e) for e in rivales], yo.nombre, semilla)
    nombres = [yo.nombre] + [e.nombre for e in rivales]
    for i, fecha in enumerate(TL.rondas_liga(nombres)):
        _fecha(t, f"Fecha {i + 1} de 5", [_p(a, b) for a, b in fecha], etapa='liga')
    return t


def _armar_mercado(clubes, semilla):
    base = buscar(clubes, "Brighton Algoritmo", 78.5)
    rivales = buscar_varios(clubes, fuera=(base.nombre,), pedidos=(("Rayo Vallecansado", 76.7), ("Sevilla Sin Monchi", 75.0),
                                                                ("Gordona", 75.2)))
    t = _corrida('mercado', [_copia(base)] + [_copia(e) for e in rivales], base.nombre, semilla, comprado=False)
    _liga_contra(t, [e.nombre for e in rivales], rotulo="Jornada")
    of = oferta(clubes, semilla)
    t['oferta'] = {linea: [json.loads(json.dumps(j.to_dict())) for j in js] for linea, js in of.items()}
    return t


def oferta_de(t: dict) -> dict:
    """La lista de precios de la corrida, como jugadores."""
    from alpha_football.models import Jugador
    return {linea: [Jugador.from_dict(dict(d)) for d in js] for linea, js in t['oferta'].items()}


# ─────────────────────────── el reto del día

REGLAS_DIA = (
    ('cansados', "Tu equipo llega con media pila", 'mente'),
    ('sin_figura', "Sin tu figura", 'mente'),
    ('abajo', "Arrancas al minuto 30 perdiendo 0-1", 'marcador'),
    ('abajo_tarde', "Arrancas al minuto 60 perdiendo 0-1", 'marcador'),
    ('diez', "Juegas con diez", 'plantel'),
    ('visita', "De visitante", 'cancha'),
)


def reto_del_dia(clubes: dict, hoy: Optional[str] = None) -> dict:
    """La combinación de la fecha: la misma para todos los que juegan ese día. Devuelve el dict de la corrida."""
    hoy = hoy or date.today().isoformat()
    semilla = zlib.crc32(f"alpha-reto|{hoy}".encode())
    azar = random.Random(semilla)
    lista = sorted(clubes.values(), key=lambda e: e.nombre)
    yo = azar.choice(lista)
    media = TL.media_once(yo)
    parejos = sorted((e for e in lista if e.nombre != yo.nombre), key=lambda e: (abs(TL.media_once(e) - media), e.nombre))
    rival = azar.choice(parejos[:6])
    if TL.media_once(rival) > TL.media_once(yo):  # posible siempre: tú nunca eres el más flojo de los dos
        rival, yo = yo, rival
    reglas = []       # una regla dura (marcador o plantel) y una de ambiente: difícil, nunca imposible
    for familia in (azar.choice(['marcador', 'plantel']), azar.choice(['mente', 'cancha'])):
        reglas.append(azar.choice([r for r in REGLAS_DIA if r[2] == familia]))
    claves = [r[0] for r in reglas]
    t = _corrida('diario', [_copia(yo), _copia(rival)], yo.nombre, semilla, fecha=hoy,
                 reglas={'neutral': 'visita' not in claves}, regla_dia=[r[1] for r in reglas])
    plantel = _ids(t['equipos'][yo.nombre])
    if 'cansados' in claves:
        fisico(t, yo.nombre, plantel, energia=65.0)
    crack = None
    if 'sin_figura' in claves:
        crack = max(plantel, key=lambda j: (j.overall, j.ataque))
        fisico(t, yo.nombre, [crack], sanc=99)
    if 'diez' in claves:
        sanos = [j for j in plantel if j is not crack]      # sin la figura también son diez, no nueve
        once = [sanos[i] for i in F.mejor_once(sanos, "4-3-3")]
        fuera = [j for j in sanos if j.id not in {x.id for x in once}]
        quitar = [j for j in once if j.posicion == 'MED'][:1] or once[-1:]
        fisico(t, yo.nombre, fuera + quitar, lesion=99)
    extra = {}
    if 'abajo' in claves:
        extra['arranque'] = {'min': 30, 'gl': 0, 'gv': 1}
    if 'abajo_tarde' in claves:
        extra['arranque'] = {'min': 60, 'gl': 0, 'gv': 1}
    visita = 'visita' in claves
    if extra and visita:                        # el marcador se escribe local-visitante
        extra['arranque'] = dict(extra['arranque'], gl=1, gv=0)
    l, v = (rival.nombre, yo.nombre) if visita else (yo.nombre, rival.nombre)
    _fecha(t, "Reto del día", [_p(l, v, **extra)])
    return t


def _mia(t, i=0):
    x = mis_partidos(t)
    return x[i] if len(x) > i else None


def _r(t):
    """Tu único partido (gf, gc, pen, pen, p) o None."""
    return _mia(t, 0)


def _gana(t):
    x = _r(t)
    return x is not None and gano(x)


def _dif(t):
    x = _r(t)
    return x[0] - x[1] if x else -99


def _sin_goles(t):
    return sum(1 for x in mis_partidos(t) if x[1] == 0)


def _ganadas(t):
    return sum(1 for x in mis_partidos(t) if gano(x))


def _pts(t):
    return puntos(mis_partidos(t))


def _global_dif(t):
    x = _r(t)
    if not x:
        return -99
    a, b = _global(x[4], x[0], x[1])
    return a - b


def _fila_liga(t):
    return puesto(t) if TL.fecha_actual(t) is None else 99


def _reto(titulo, bajada, historia, dificultad, reglas, medallas, armar, lamina, **mas):
    return dict(titulo=titulo, bajada=bajada, historia=historia, dificultad=dificultad, reglas=reglas,
                medallas=medallas, armar=armar, lamina=lamina, **mas)


RETOS = {
    'colista': _reto(
        "Cero puntos y contando", "Salva al colista",
        "Al Schalke Cero Puntos le pusieron ese nombre por algo. Quedan seis fechas y el presidente ya está vendiendo las sillas. Tú decides si se compran de vuelta.",
        3, ["Seis fechas en Alemania", "Con cansancio, lesiones y tarjetas", "Suma puntos: tres por victoria, uno por empate"],
        [("Suma 5 puntos", lambda t: _pts(t) >= 5), ("Suma 8 puntos", lambda t: _pts(t) >= 8), ("Suma 11 puntos", lambda t: _pts(t) >= 11)],
        _armar_colista, 'hundido', clubes=('Schalke Cero Puntos', 'Bayer Neverkusen')),
    'remontada': _reto(
        "La noche de la remontada", "Tres goles abajo",
        "Ida: 0-3. El Manchester Billete ya pidió las camisetas de la final. El estadio lleno huele a cosa rara: aquí han pasado cosas peores.",
        4, ["Un partido: la vuelta", "La ida quedó 0-3", "Si empata el global, prórroga y penales"],
        [("Gana la vuelta", lambda t: _r(t) is not None and _r(t)[0] > _r(t)[1]),
         ("Iguala el global", lambda t: _global_dif(t) >= 0),
         ("Clasifica", _gana)], _armar_remontada, 'chilena', clubes=('Real Vardrid', 'Manchester Billete')),
    'minuto60': _reto(
        "Treinta minutos para Estambul", "Perdiendo 0-2 al 60",
        "Pool de Higado está sentado, deprimido y abajo por dos. El Milan Abuelo ya pidió champaña. Alguien en la banca dice «fe», y le tiran una botella.",
        4, ["Entras al minuto 60 con el marcador 0-2", "Cancha neutral; sales atacando", "Empate al final: penales"],
        [("Descuenta al menos una vez", lambda t: _r(t) is not None and _r(t)[0] >= 1),
         ("Empata en los 90", lambda t: _r(t) is not None and _r(t)[0] >= _r(t)[1]),
         ("Levanta la copa", _gana)], _armar_minuto60, 'marcador', clubes=('Pool de Higado', 'Milan Abuelo'), portada='le_gana_al_reloj'),
    'nueve': _reto(
        "Nueve y un milagro", "Final con 9",
        "Al Boca Grande le expulsaron a dos en el bus. Los otros no están para nada. Nueve muchachos, un portero y muchísima garganta.",
        4, ["Solo 9 disponibles (sin banco)", "Final en cancha neutral", "Empate: penales"],
        [("No pierdas por más de uno", lambda t: _r(t) is not None and _dif(t) >= -1),
         ("Llega a los penales o gana", lambda t: _r(t) is not None and _dif(t) >= 0),
         ("Campeón con nueve", _gana)], _armar_nueve, 'tarjeta_roja', clubes=('Boca Grande', 'Flamenguito')),
    'sin_energia': _reto(
        "Las piernas de gelatina", "Final sin energía",
        "Semana con tres viajes, un jet lag y un asado. El Inter llega a la final caminando. El árbitro pita y ya dos piden el cambio.",
        3, ["Todos arrancan con poca energía", "Final en cancha neutral", "Los cambios importan"],
        [("No pierdas por más de uno", lambda t: _r(t) is not None and _dif(t) >= -1),
         ("No pierdas en los 90", lambda t: _r(t) is not None and _dif(t) >= 0),
         ("Campeón sin aire", _gana)], _armar_sin_energia, 'en_el_piso', clubes=('Inter de Milan Roto', 'Napoli Pizzeria')),
    'juveniles': _reto(
        "Con acné y sin miedo", "Solo menores de 21",
        "La junta se gastó la plata en otra cosa y te tocó la guardería. Los rivales traen señores con bigote. Los tuyos traen permiso de la mamá.",
        3, ["Tu plantel: menores de 21 (dos porteros jóvenes)", "Tres partidos contra adultos", "Con cansancio y lesiones"],
        [("Saca 4 puntos", lambda t: _pts(t) >= 4), ("Saca 7 puntos", lambda t: _pts(t) >= 7), ("Gana los tres", lambda t: _pts(t) >= 9)],
        _armar_juveniles, 'maestro', clubes=('FC Farcelona', 'Rayo Vallecansado')),
    'nacionalidad': _reto(
        "Garra charrúa", "Solo uruguayos",
        "Once tipos que se conocen desde el colegio, un mate en el banco y cero paciencia. Enfrente están los grandes, y uno que se coló desde España. Qué problema, para ellos.",
        3, ["Tu plantel: solo uruguayos", "Tres rondas a partido único", "Cancha neutral; empate: penales"],
        [("Pasa los cuartos", lambda t: _ganadas(t) >= 1), ("Llega a la final", lambda t: _ganadas(t) >= 2),
         ("Campeón charrúa", lambda t: _ganadas(t) >= 3)], _armar_nacionalidad, 'hinchada', clubes=('Penarol Roto', 'River Au'),
        eliminado=lambda t: _ganadas(t) < len(mis_partidos(t))),
    'gigantes': _reto(
        "David contra tres Goliats", "Chico contra gigantes",
        "El Flaco de bilbao, con su bus del colegio, contra tres señores con yate propio. Lo bueno: nadie espera nada de ti.",
        5, ["Tres rondas contra las mejores plantillas", "Cancha neutral; empate: penales", "Si caes, se acaba"],
        [("Gana los cuartos", lambda t: _ganadas(t) >= 1), ("Llega a la final", lambda t: _ganadas(t) >= 2),
         ("Campeón contra todos", lambda t: _ganadas(t) >= 3)], _armar_gigantes, 'chico_y_gigante', clubes=('Flaco de bilbao', 'Real Vardrid'),
        eliminado=lambda t: _ganadas(t) < len(mis_partidos(t))),
    'cerrojo': _reto(
        "Nadie puede marcarte", "Tres arcos en cero",
        "El Patetico de Madriz juega como siempre: once detrás de la pelota y la mirada de quien cobra por hora. Tres partidos. Ni un gol en contra.",
        3, ["Tres partidos; arrancas con mentalidad de autobús", "Cuenta las vallas invictas", "Los goles que hagas suman orgullo"],
        [("1 valla invicta", lambda t: _sin_goles(t) >= 1), ("2 vallas invictas", lambda t: _sin_goles(t) >= 2),
         ("3 vallas invictas", lambda t: _sin_goles(t) >= 3)], _armar_cerrojo, 'muro', clubes=('Patetico de Madriz', 'Real Vardrid')),
    'clasico': _reto(
        "El clásico con todo en contra", "De visita y sin la figura",
        "Vardrid, noche de lluvia, árbitro que ve doble y tu mejor hombre en la tribuna comiendo maní. Si ganas, te ponen estatua.",
        3, ["Juegas de visitante", "Tu figura está suspendida", "El equipo llega con la energía justa"],
        [("No pierdas", lambda t: _r(t) is not None and _dif(t) >= 0), ("Gana", lambda t: _dif(t) >= 1),
         ("Gana por dos o más", lambda t: _dif(t) >= 2)], _armar_clasico, 'cartel_grande', clubes=('FC Farcelona', 'Real Vardrid')),
    'penales': _reto(
        "La tanda eterna", "Cinco tandas seguidas",
        "Noventa minutos no existen: solo doce pasos. Cinco porteros en fila, cada uno más alto, más largo y más antipático que el anterior.",
        3, ["Cinco tandas jugadas por ti", "Cada portero es mejor que el anterior", "Perder una te saca"],
        [("Gana 2 tandas", lambda t: tandas_ganadas(t) >= 2), ("Gana 3 tandas", lambda t: tandas_ganadas(t) >= 3),
         ("Gana las 5", lambda t: tandas_ganadas(t) >= 5)], _armar_penales, 'mano_a_mano', clubes=('Boca Grande', 'Bayerna de Munich')),
    'relampago': _reto(
        "Liga relámpago", "Cinco equipos, una vuelta",
        "Una liga entera en una tarde. Cuatro partidos, sin tiempo para llorar el primero. El San Lorenzont no gana nada desde que se inventó la televisión.",
        3, ["Cinco clubes, todos contra todos a una vuelta", "Tú juegas cuatro; el resto se juega solo", "Con cansancio y lesiones"],
        [("Termina en el podio", lambda t: _fila_liga(t) <= 3), ("Termina segundo o mejor", lambda t: _fila_liga(t) <= 2),
         ("Campeón relámpago", lambda t: _fila_liga(t) == 1)], _armar_relampago, 'estampida', clubes=('San Lorenzont', 'Boca Grande')),
    'mercado': _reto(
        "Once de oferta", "Arma el once con lo justo",
        "Ciento veinte millones de mentira y una lista de jugadores con precio. Las estrellas valen un ojo de la cara. El otro ojo lo vas a necesitar para mirar.",
        3, [f"Presupuesto: {PRESUPUESTO} millones para once titulares", "1 portero, 4 defensas, 3 medios y 3 delanteros", "Tres partidos contra equipos de media tabla"],
        [("Saca 4 puntos", lambda t: _pts(t) >= 4), ("Saca 6 puntos", lambda t: _pts(t) >= 6), ("Gana los tres", lambda t: _pts(t) >= 9)],
        _armar_mercado, 'bolsillos_vacios', clubes=('Brighton Algoritmo', 'Gordona')),
    'diario': _reto(
        "Reto del día", "Cambia cada medianoche",
        "Lo que dicta el calendario: dos clubes, dos reglas y un montón de suerte. Mañana es otro problema.",
        3, ["Sale de la fecha de hoy: igual para todos", "Dos reglas especiales al azar"],
        [("Pierde por uno como mucho", lambda t: _r(t) is not None and _dif(t) >= -1),
         ("Empata o gana", lambda t: _r(t) is not None and _dif(t) >= 0), ("Gana", lambda t: _dif(t) >= 1)],
        None, 'dias_tachados', clubes=()),
}
TOTAL_MEDALLAS = len(RETOS) * 3


def nueva_corrida(reto_id: str, clubes: dict, hoy: Optional[str] = None) -> dict:
    """Arma la corrida de un reto. Cada vez la misma situación (el del día cambia con la fecha)."""
    if reto_id == 'diario':
        return reto_del_dia(clubes, hoy)
    semilla = zlib.crc32(f"reto|{reto_id}".encode())
    t = RETOS[reto_id]['armar'](clubes, semilla)
    _descansos(t)
    return t


# ════════════════════════════════════════════════════════════ qué falta para cada medalla

# Lo mismo que las condiciones de RETOS, en números: (tipo, cuánto) de bronce, plata y oro. test_retos.py las compara.
METAS = {
    'colista': (('puntos', 5), ('puntos', 8), ('puntos', 11)),
    'remontada': (('dif', 1), ('dif', 3), ('pasa', 4)),
    'minuto60': (('goles', 1), ('dif', 0), ('pasa', 1)),
    'nueve': (('dif', -1), ('dif', 0), ('pasa', 1)),
    'sin_energia': (('dif', -1), ('dif', 0), ('pasa', 1)),
    'juveniles': (('puntos', 4), ('puntos', 7), ('puntos', 9)),
    'nacionalidad': (('rondas', 1), ('rondas', 2), ('rondas', 3)),
    'gigantes': (('rondas', 1), ('rondas', 2), ('rondas', 3)),
    'cerrojo': (('vallas', 1), ('vallas', 2), ('vallas', 3)),
    'clasico': (('dif', 0), ('dif', 1), ('dif', 2)),
    'penales': (('tandas', 2), ('tandas', 3), ('tandas', 5)),
    'relampago': (('puesto', 3), ('puesto', 2), ('puesto', 1)),
    'mercado': (('puntos', 4), ('puntos', 6), ('puntos', 9)),
    'diario': (('dif', -1), ('dif', 0), ('dif', 1)),
}
_COSAS = {'puntos': ("punto", "puntos"), 'rondas': ("victoria", "victorias"), 'vallas': ("arco en cero", "arcos en cero"),
          'tandas': ("tanda", "tandas"), 'goles': ("gol", "goles")}


def _faltan(n: int, cosa: str) -> str:
    uno, varios = _COSAS[cosa]
    return f"Falta 1 {uno}" if n == 1 else f"Faltan {n} {varios}"


def avance(t: dict, vivo: Optional[tuple] = None) -> list:
    """Cómo va cada medalla: [{'va', 'posible', 'falta'}] de bronce a oro. `va`: con lo que hay ahora ya es tuya;
    `vivo`: (tus goles, los del rival) del partido que se está jugando."""
    if t['fin'] is not None:
        return [{'va': bool(x), 'posible': bool(x), 'falta': ""} for x in t['fin']]
    ref = proximo(t)
    if vivo is not None and ref is not None:                       # como si el partido acabara ya mismo
        t = {**t, 'fechas': json.loads(json.dumps(t['fechas']))}
        p = partido(t, ref)
        p['gl'], p['gv'] = vivo if p['l'] == t['mio'] else vivo[::-1]
    else:
        vivo = None
    xs = mis_partidos(t)
    total = sum(1 for i in range(len(t['fechas'])) if mi_partido(t, i) is not None)
    quedan = total - len(xs) + (1 if vivo else 0)                  # el que se juega todavía puede cambiar
    hechos = xs[:-1] if vivo else xs
    out = []
    for tipo, meta in METAS[t['reto']]:
        va, posible, falta = False, True, ""
        if tipo in ('dif', 'pasa', 'goles'):
            a = arranque(partido(t, ref)) if ref is not None and not xs else None
            if a:
                gf, gc = (a['gl'], a['gv']) if partido(t, ref)['l'] == t['mio'] else (a['gv'], a['gl'])
            else:
                gf, gc = xs[-1][:2] if xs else (0, 0)
            n = meta - (gf if tipo == 'goles' else gf - gc)
            va = n <= 0
            falta = _faltan(n, 'goles') + (" o los penales" if tipo == 'pasa' and n == 1 else "") if n > 0 else ""
        elif tipo == 'puesto':
            lugar = puesto(t)
            va = bool(xs) and lugar <= meta
            falta = "" if va else f"Vas {lugar}.º: hay que ser {meta}.º" if xs else f"Hay que acabar {meta}.º"
        else:
            cuenta = {'puntos': puntos, 'rondas': lambda ys: sum(1 for y in ys if gano(y)), 'vallas': lambda ys: sum(1 for y in ys if y[1] == 0),
                      'tandas': lambda ys: tandas_ganadas(t)}[tipo]
            n = meta - cuenta(xs)
            tope = cuenta(hechos) + quedan * (3 if tipo == 'puntos' else 1)
            if tipo == 'vallas' and vivo and vivo[1]:
                tope -= 1                                          # en este ya te marcaron
            va, posible = n <= 0, tipo == 'tandas' or tope >= meta
            falta = _faltan(n, tipo) if n > 0 else ""
        out.append({'va': va, 'posible': posible or va, 'falta': falta if posible or va else "Ya no se puede"})
    for i in range(2):                                             # la de arriba trae las de abajo
        if any(x['va'] for x in out[i + 1:]):
            out[i].update(va=True, posible=True, falta="")
    return out


# ════════════════════════════════════════════════════════════ disco

def ruta() -> str:
    return os.path.join(TL.carpeta(), 'retos.json')


def _vacio() -> dict:
    return {'version': VERSION, 'medallas': {}, 'curso': {}}


def cargar() -> dict:
    """El avance. Un archivo dañado o viejo se trata como vacío (sin tumbar nada)."""
    try:
        with open(ruta(), 'r', encoding='utf-8') as f:
            d = json.load(f)
        if d['version'] != VERSION or not isinstance(d['medallas'], dict) or not isinstance(d['curso'], dict):
            return _vacio()
        return d
    except FileNotFoundError:
        return _vacio()
    except (OSError, ValueError, KeyError, TypeError) as e:
        logger.error(f"Retos: archivo dañado {ruta()}: {e}")
        try:
            os.replace(ruta(), ruta() + '.malo')
        except OSError:
            pass
        return _vacio()


def guardar(d: dict) -> bool:
    try:
        TL._escribir(ruta(), d)
        return True
    except (OSError, TypeError, ValueError) as e:
        logger.error(f"No se pudieron guardar los retos: {e}")
        return False


def valida(t) -> bool:
    return isinstance(t, dict) and t.get('version') == VERSION and t.get('reto') in RETOS and 'fechas' in t and 'equipos' in t


def ganadas(d: dict, reto_id: str) -> list:
    m = d['medallas'].get(reto_id) or {}
    return [k in m for k in METALES]


def cuantas(d: dict) -> int:
    return sum(sum(ganadas(d, r)) for r in RETOS)


def registrar_fin(d: dict, t: dict) -> list:
    """Anota las medallas de una corrida terminada. Devuelve las que son NUEVAS [índices]."""
    if not t.get('fin'):
        return []
    hechas = d['medallas'].setdefault(t['reto'], {})
    nuevas = []
    for i, (k, ok) in enumerate(zip(METALES, t['fin'])):
        if ok and k not in hechas:
            hechas[k] = time.strftime('%d/%m/%Y')
            nuevas.append(i)
    d['curso'].pop(t['reto'], None)
    if not hechas:
        d['medallas'].pop(t['reto'], None)
    return nuevas
