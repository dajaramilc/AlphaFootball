# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Modo Torneo: la copa que se te dé la gana.
Sin pygame. Un torneo es un dict que se guarda entero en `saves/torneos/`: copias de los clubes (la carrera y la base no
se tocan), reglas, fechas, llaves, goleadores y el estado físico de cada jugador entre partidos.
"""
from __future__ import annotations

import json
import logging
import math
import os
import random
import time
from contextlib import contextmanager
from typing import Optional

from alpha_football import engine, formaciones as F, rutas
from alpha_football.energia import puntaje_once, recuperacion
from alpha_football.models import Alineacion, Equipo, asegurar_ids_unicos
from alpha_football.partido_ctx import incidencias_de

from alpha_football.edicion import formacion_de
logger = logging.getLogger(__name__)

CARPETA = None                       # las pruebas la cambian; None = saves/torneos de la carpeta de datos
VERSION = 1
MAX_EQUIPOS, MAX_LIGA, MAX_POR_GRUPO, MAX_GRUPOS = 32, 20, 8, 8
FORMATOS = {'liga': "Liga", 'eliminacion': "Eliminación directa", 'grupos': "Grupos y eliminación"}
AMARILLAS_LIMITE = 3
DIAS_ENTRE_PARTIDOS = 3
REGLAS_DEFECTO = {
    'vueltas': 1, 'final_doble': False, 'tercero': False, 'visitante': False, 'puntos': 3, 'neutral': False,
    'sorteo': 'azar', 'tarjetas': True, 'lesiones': True, 'cansancio': True, 'parejos': False, 'grupos': 0, 'pasan': 2,
}
NOMBRES = (
    "Copa del Tinto Frío", "Torneo Se Armó el Zafarrancho", "Copa Aguacate Maduro", "Liga de los Sin Guayos",
    "Trofeo Empanada de Oro", "Copa del VAR Apagado", "Torneo El Que Pierde Paga", "Copa Suegra Brava",
    "Supercopa del Potrero", "Torneo Relámpago de la Esquina", "Copa Chancla Voladora", "Clásico de Clásicos Inventado",
)
TROFEOS = (('champions', "La Orejona"), ('libertadores', "La Libertadora"), ('intercontinental', "La Mundial"),
           ('liga', "El Platón"))
COLORES = {'rojo': (206, 0, 40), 'naranja': (232, 104, 20), 'dorado': (232, 172, 0), 'verde': (20, 140, 62),
           'turquesa': (0, 146, 150), 'azul': (26, 84, 200), 'morado': (112, 56, 186), 'rosa': (216, 48, 128)}


def color_de(t: dict) -> tuple:
    """El color del torneo (o de su línea en el palmarés). Los de antes no lo tenían: les toca uno fijo por su id."""
    if t.get('color') in COLORES:
        return COLORES[t['color']]
    return list(COLORES.values())[sum(map(ord, str(t.get('id', '')))) % len(COLORES)]


# ════════════════════════════════════════════════════════════ equipos

def media_once(equipo: Equipo) -> float:
    """Media de los once mejores: con eso se siembra, se descansa y se rellena."""
    once = F.mejor_once(equipo.jugadores, formacion_de(equipo))
    return sum(equipo.jugadores[i].overall for i in once) / len(once) if once else 0.0


def copia(equipo: Equipo) -> dict:
    """El club tal como está en la base, sin marcas de ninguna partida."""
    e = Equipo.from_dict(json.loads(json.dumps(equipo.to_dict())))
    asegurar_ids_unicos(e)
    e.es_usuario = False
    for j in e.jugadores:
        j.lesion_dias = j.partidos_sancion = j.sancion_copa = j.amarillas_liga = j.amarillas_copa = 0
        j.energia = 100.0
    return e.to_dict()


def emparejar(dicts: list) -> None:
    """«Todos parejos»: sube o baja los cinco atributos de cada jugador hasta que todos los clubes queden con la media del grupo."""
    equipos = [Equipo.from_dict(d) for d in dicts]
    meta = sum(media_once(e) for e in equipos) / max(1, len(equipos))
    for d, e in zip(dicts, equipos):
        for _vuelta in range(4):        # los topes y el redondeo de la media piden un par de pasadas
            delta = round(meta - media_once(e))
            if not delta:
                break
            for j in e.jugadores:
                for k in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
                    setattr(j, k, max(1, min(99, getattr(j, k) + delta)))
        d['jugadores'] = [j.to_dict() for j in e.jugadores]


# ════════════════════════════════════════════════════════════ formato

def tamanos_grupos(n: int, g: int) -> list:
    base, sobra = divmod(n, g)
    return [base + (1 if i < sobra else 0) for i in range(g)]


def opciones_grupos(n: int) -> list:
    """Cuántos grupos se pueden armar con `n` equipos."""
    if n < 4:
        return [1]
    return list(range(max(2, math.ceil(n / MAX_POR_GRUPO)), min(MAX_GRUPOS, n // 2) + 1))


def opciones_pasan(n: int, g: int) -> list:
    """Cuántos pueden pasar de cada grupo: nunca todos los del grupo más grande, y al menos dos en total."""
    t = tamanos_grupos(n, g)
    tope = max(1, min(min(t), max(t) - 1, 4))
    return [p for p in range(1, tope + 1) if p * g >= 2] or [2]


def ajustar_reglas(formato: str, n: int, reglas: dict) -> dict:
    r = {**REGLAS_DEFECTO, **(reglas or {})}
    if formato == 'grupos':
        opciones = opciones_grupos(n)
        if r['grupos'] not in opciones:
            r['grupos'] = min(opciones, key=lambda g: abs(n / g - 4))
        pasan = opciones_pasan(n, r['grupos'])
        if r['pasan'] not in pasan:
            r['pasan'] = min(pasan, key=lambda p: abs(p - 2))
    return r


def reglas_visibles(formato: str, n: int, reglas: dict) -> list:
    """Las llaves de las reglas que de verdad hacen algo con ese formato y esa cantidad."""
    r = ajustar_reglas(formato, n, reglas)
    llaves = formato != 'liga'
    entran = n if formato == 'eliminacion' else r['grupos'] * r['pasan'] if formato == 'grupos' else 0
    ve = ['grupos', 'pasan'] if formato == 'grupos' else []
    ve.append('vueltas')
    if llaves:
        ve.append('final_doble')
        if entran >= 4:
            ve.append('tercero')
        if (r['vueltas'] == 2 and entran > 2) or r['final_doble']:
            ve.append('visitante')
    if formato != 'eliminacion':
        ve.append('puntos')
    ve.append('neutral')
    if llaves:
        ve.append('sorteo')
    return ve + ['tarjetas', 'lesiones', 'cansancio', 'parejos']


def rondas_liga(nombres: list, vueltas: int = 1) -> list:
    """Todos contra todos (método del círculo): [[(local, visitante)]] por fecha."""
    ls = list(nombres) + ([None] if len(nombres) % 2 else [])
    n, ida = len(ls), []
    for k in range(n - 1):
        fecha = []
        for i in range(n // 2):
            a, b = ls[i], ls[n - 1 - i]
            if a is None or b is None:
                continue
            fecha.append((b, a) if (i == 0 and k % 2) else (a, b))
        ida.append(fecha)
        ls = [ls[0], ls[-1]] + ls[1:-1]
    return ida + ([[(b, a) for a, b in f] for f in ida] if vueltas == 2 else [])


def orden_siembra(p: int) -> list:
    """Las siembras en el orden del cuadro (1 contra p, y el 1 y el 2 solo se cruzan en la final)."""
    orden = [1]
    while len(orden) < p:
        t = len(orden) * 2 + 1
        orden = [x for s in orden for x in (s, t - s)]
    return orden


def descansan(n: int) -> int:
    """Cuántos se saltan la primera ronda."""
    return (1 << max(1, (n - 1).bit_length())) - n


def cruces_primera(sembrados: list) -> list:
    """[[a, b]] de la primera ronda; b = None es que `a` descansa. `sembrados`: del mejor al peor."""
    n = len(sembrados)
    p = n + descansan(n)
    o = orden_siembra(p)
    return [[sembrados[o[i] - 1], sembrados[o[i + 1] - 1] if o[i + 1] <= n else None] for i in range(0, p, 2)]


def sembrar(nombres: list, medias: dict, sorteo: str, rng: random.Random) -> list:
    """El orden de siembra de una eliminación directa: descansan los de mejor media; el resto según el sorteo.
    Con 'mano', `nombres` ya viene en el orden del usuario y se cruzan de dos en dos."""
    fuertes = sorted(nombres, key=lambda n: -medias.get(n, 0))[:descansan(len(nombres))]
    resto = [n for n in nombres if n not in fuertes]
    if sorteo == 'cabezas':
        resto.sort(key=lambda n: -medias.get(n, 0))
    elif sorteo == 'mano':
        resto = resto[0::2] + resto[1::2][::-1]
    else:
        rng.shuffle(resto)
    return fuertes + resto


def repartir_grupos(nombres: list, medias: dict, g: int, sorteo: str, rng: random.Random) -> list:
    tam = tamanos_grupos(len(nombres), g)
    if sorteo == 'mano':
        it = iter(nombres)
        return [[next(it) for _ in range(t)] for t in tam]
    orden = list(nombres)
    if sorteo == 'cabezas':
        orden.sort(key=lambda n: -medias.get(n, 0))
    else:
        rng.shuffle(orden)
    grupos: list = [[] for _ in range(g)]
    vuelta = 0
    while orden:           # por bombos: el 1º bombo da la cabeza de cada grupo
        bombo, orden = orden[:g], orden[g:]
        if sorteo == 'cabezas' and vuelta:
            rng.shuffle(bombo)
        libres = [i for i in range(g) if len(grupos[i]) < tam[i]]
        for i, n in zip(libres, bombo):
            grupos[i].append(n)
        vuelta += 1
    return grupos


def nombre_ronda(equipos: int) -> str:
    return {2: "Final", 4: "Semifinal", 8: "Cuartos de final", 16: "Octavos de final"}.get(equipos, "Primera ronda")


def _partido(l: str, v: str, **mas) -> dict:
    return {'l': l, 'v': v, 'gl': None, 'gv': None, 'pen': None, **mas}


def _fechas_de_ronda(t: dict, k: int) -> list:
    """Las fechas de la ronda `k` de las llaves (ida y vuelta si toca; el tercer puesto va antes de la final)."""
    ronda, r = t['llaves'][k], t['reglas']
    final = len(ronda['cruces']) == 1 and not ronda.get('tercero')
    doble = r['final_doble'] if final else r['vueltas'] == 2
    patas = [[], []] if doble else [[]]
    for i, c in enumerate(ronda['cruces']):
        if c['b'] is None:
            continue
        # el mejor sembrado (a) cierra en casa; a partido único juega de local
        if doble:
            patas[0].append(_partido(c['b'], c['a'], ronda=k, cruce=i, pata=1))
            patas[1].append(_partido(c['a'], c['b'], ronda=k, cruce=i, pata=2))
        else:
            patas[0].append(_partido(c['a'], c['b'], ronda=k, cruce=i, pata=1))
    sufijos = (" · ida", " · vuelta") if doble else ("",)
    return [{'nombre': ronda['nombre'] + s, 'etapa': 'llaves', 'partidos': p} for s, p in zip(sufijos, patas) if p]


def _abrir_llaves(t: dict, sembrados: list) -> None:
    cruces = [{'a': a, 'b': b, 'gana': a if b is None else None} for a, b in cruces_primera(sembrados)]
    t['siembra'] = list(sembrados)
    t['llaves'] = [{'nombre': nombre_ronda(len(cruces) * 2), 'cruces': cruces}]
    t['fechas'] += _fechas_de_ronda(t, 0)


def crear(nombre: str, trofeo: str, formato: str, equipos: list, reglas: dict, mio: Optional[str] = None,
          rng: Optional[random.Random] = None, color: Optional[str] = None) -> dict:
    """`equipos`: objetos Equipo (se copian), sin repetir. Con sorteo 'mano', su orden es el del cuadro."""
    rng = rng or random.Random()
    nombres = [e.nombre for e in equipos]
    n = len(nombres)
    if not 2 <= n <= (MAX_LIGA if formato == 'liga' else MAX_EQUIPOS) or len(set(nombres)) != n:
        raise ValueError(f"Cantidad de equipos no válida: {n}")
    reglas = ajustar_reglas(formato, n, reglas)
    dicts = [copia(e) for e in equipos]
    if reglas['parejos']:
        emparejar(dicts)
    medias = {d['nombre']: media_once(Equipo.from_dict(d)) for d in dicts}
    t = {'version': VERSION, 'id': f"{time.strftime('%Y%m%d-%H%M%S')}-{rng.randrange(10000):04d}",
         'nombre': (nombre or '').strip() or rng.choice(NOMBRES), 'trofeo': trofeo, 'formato': formato,
         'reglas': reglas, 'orden': nombres, 'mio': mio if mio in nombres else None, 'medias': medias,
         'equipos': {d['nombre']: d for d in dicts}, 'once': {}, 'estado': {n_: {} for n_ in nombres},
         'fechas': [], 'llaves': [], 'grupos': [], 'siembra': [], 'goles': {}, 'asistencias': {},
         'podio': [], 'creado': time.time()}
    if color in COLORES:
        t['color'] = color
    if formato == 'liga':
        orden = list(nombres)
        rng.shuffle(orden)
        t['grupos'] = [nombres]
        t['fechas'] = [{'nombre': f"Fecha {i + 1}", 'etapa': 'liga', 'partidos': [_partido(a, b) for a, b in f]}
                       for i, f in enumerate(rondas_liga(orden, reglas['vueltas']))]
    elif formato == 'grupos':
        t['grupos'] = repartir_grupos(nombres, medias, reglas['grupos'], reglas['sorteo'], rng)
        por_grupo = [rondas_liga(g, reglas['vueltas']) for g in t['grupos']]
        for i in range(max(len(x) for x in por_grupo)):
            partidos = [_partido(a, b, grupo=k) for k, x in enumerate(por_grupo) if i < len(x) for a, b in x[i]]
            t['fechas'].append({'nombre': f"Grupos · fecha {i + 1}", 'etapa': 'grupos', 'partidos': partidos})
    else:
        _abrir_llaves(t, sembrar(nombres, medias, reglas['sorteo'], rng))
    return t


# ════════════════════════════════════════════════════════════ consultas

def cuentas(formato: str, n: int, reglas: dict) -> dict:
    """Cuántas fechas y partidos salen con esas reglas, sin crear el torneo."""
    r = ajustar_reglas(formato, n, reglas)
    fechas = partidos = 0
    entran = n
    if formato != 'eliminacion':
        tam = tamanos_grupos(n, r['grupos']) if formato == 'grupos' else [n]
        fechas = max(x - 1 + x % 2 for x in tam) * r['vueltas']
        partidos = sum(x * (x - 1) // 2 for x in tam) * r['vueltas']
        entran = r['grupos'] * r['pasan'] if formato == 'grupos' else 0
    if entran >= 2:
        rondas = (entran - 1).bit_length()
        final = 2 if r['final_doble'] else 1
        fechas += (rondas - 1) * r['vueltas'] + final
        partidos += (entran - 2) * r['vueltas'] + final
        if r['tercero'] and entran >= 4:
            fechas += r['vueltas']
            partidos += r['vueltas']
    return {'fechas': fechas, 'partidos': partidos, 'entran': entran}


def sin_empezar(t: dict) -> bool:
    return not any(jugado(p) for f in t['fechas'] for p in f['partidos'])


def cambiar_mio(t: dict, nombre: Optional[str]) -> bool:
    """Tu club se puede cambiar mientras no se haya jugado nada. None = solo mirar."""
    if not sin_empezar(t) or (nombre is not None and nombre not in t['orden']):
        return False
    t['mio'] = nombre
    return True


def jugado(p: dict) -> bool:
    return p['gl'] is not None


def fecha_actual(t: dict) -> Optional[int]:
    return next((i for i, f in enumerate(t['fechas']) if not all(jugado(p) for p in f['partidos'])), None)


def terminado(t: dict) -> bool:
    return bool(t['podio'])


def campeon(t: dict) -> Optional[str]:
    return t['podio'][0] if t['podio'] else None


def proximo(t: dict) -> Optional[tuple]:
    """(fecha, partido) que toca: el tuyo si tu club juega en la fecha en curso; si no, el primero pendiente."""
    i = fecha_actual(t)
    if i is None or terminado(t):
        return None
    pendientes = [(k, p) for k, p in enumerate(t['fechas'][i]['partidos']) if not jugado(p)]
    k = next((k for k, p in pendientes if t['mio'] in (p['l'], p['v'])), pendientes[0][0])
    return i, k


def partido(t: dict, ref: tuple) -> dict:
    return t['fechas'][ref[0]]['partidos'][ref[1]]


def tabla(t: dict, g: int = 0) -> list:
    """Filas de la tabla del grupo `g` (en liga, la única), de primero a último."""
    filas = {n: {'nombre': n, 'pj': 0, 'g': 0, 'e': 0, 'p': 0, 'gf': 0, 'gc': 0, 'pts': 0} for n in t['grupos'][g]}
    for f in t['fechas']:
        if f['etapa'] == 'llaves':
            continue
        for p in f['partidos']:
            if not jugado(p) or p['l'] not in filas:
                continue
            for n, a, b in ((p['l'], p['gl'], p['gv']), (p['v'], p['gv'], p['gl'])):
                x = filas[n]
                x['pj'] += 1
                x['gf'] += a
                x['gc'] += b
                x['g' if a > b else 'e' if a == b else 'p'] += 1
                x['pts'] += t['reglas']['puntos'] if a > b else 1 if a == b else 0
    return sorted(filas.values(), key=lambda x: (-x['pts'], -(x['gf'] - x['gc']), -x['gf'], -t['medias'][x['nombre']], x['nombre']))


def global_de(t: dict, k: int, i: int) -> tuple:
    """(goles de a, goles de b, goles de visitante de a, de b) del cruce con lo jugado."""
    c = t['llaves'][k]['cruces'][i]
    a = b = va = vb = 0
    for f in t['fechas']:
        for p in f['partidos']:
            if p.get('ronda') == k and p.get('cruce') == i and jugado(p):
                if p['l'] == c['a']:
                    a, b, vb = a + p['gl'], b + p['gv'], vb + p['gv']
                else:
                    a, b, va = a + p['gv'], b + p['gl'], va + p['gv']
    return a, b, va, vb


def necesita_penales(t: dict, p: dict, gl: int, gv: int) -> bool:
    """¿Con ese marcador el cruce queda sin ganador? (solo en el partido que lo decide)."""
    if 'ronda' not in p:
        return False
    k, i = p['ronda'], p['cruce']
    c = t['llaves'][k]['cruces'][i]
    patas = [q for f in t['fechas'] for q in f['partidos'] if q.get('ronda') == k and q.get('cruce') == i]
    if any(q is not p and not jugado(q) for q in patas):
        return False
    a, b, va, vb = global_de(t, k, i)
    if p['l'] == c['a']:
        a, b, vb = a + gl, b + gv, vb + gv
    else:
        a, b, va = a + gv, b + gl, va + gv
    if a != b:
        return False
    return not (len(patas) == 2 and t['reglas']['visitante'] and va != vb)


def _ganador(t: dict, k: int, i: int) -> str:
    c = t['llaves'][k]['cruces'][i]
    a, b, va, vb = global_de(t, k, i)
    if a != b:
        return c['a'] if a > b else c['b']
    if t['reglas']['visitante'] and va != vb:
        ultimo = [q for f in t['fechas'] for q in f['partidos'] if q.get('ronda') == k and q.get('cruce') == i]
        if len(ultimo) == 2:
            return c['a'] if va > vb else c['b']
    for f in t['fechas']:
        for p in f['partidos']:
            if p.get('ronda') == k and p.get('cruce') == i and p.get('pen'):
                gana_local = p['pen'][0] > p['pen'][1]
                return p['l'] if gana_local else p['v']
    raise ValueError("Cruce sin ganador")


def _sembrados_de_grupos(t: dict) -> list:
    """Los clasificados: primero los primeros, luego los segundos…, evitando repetir rival de grupo en la primera ronda."""
    grupos = [tabla(t, g) for g in range(len(t['grupos']))]
    de, sembrados = {}, []
    for puesto in range(t['reglas']['pasan']):
        fila = [(g, x[puesto]) for g, x in enumerate(grupos) if puesto < len(x)]
        fila.sort(key=lambda gx: (-gx[1]['pts'] / max(1, gx[1]['pj']), -(gx[1]['gf'] - gx[1]['gc']), -gx[1]['gf']))
        for g, x in fila:
            de[x['nombre']] = g
            sembrados.append(x['nombre'])
    pares = cruces_primera(sembrados)
    for a, b in pares:
        if b is None or de[a] != de[b]:
            continue
        for c, d in pares:
            if d is not None and d != b and de[d] != de[a] and de[c] != de[b]:
                i, j = sembrados.index(b), sembrados.index(d)
                sembrados[i], sembrados[j] = d, b
                break
        pares = cruces_primera(sembrados)
    return sembrados


def _avanzar(t: dict) -> None:
    """Cuando se acaban las fechas: arma la ronda siguiente o reparte el podio."""
    while fecha_actual(t) is None and not t['podio']:
        if t['formato'] == 'liga':
            t['podio'] = [x['nombre'] for x in tabla(t)[:3]]
        elif t['formato'] == 'grupos' and not t['llaves']:
            _abrir_llaves(t, _sembrados_de_grupos(t))
        else:
            _ronda_siguiente(t)
    if t['podio']:
        _al_palmares(t)


def _ronda_siguiente(t: dict) -> None:
    k = len(t['llaves']) - 1
    cruces = t['llaves'][k]['cruces']
    for i, c in enumerate(cruces):
        if c['gana'] is None:
            c['gana'] = _ganador(t, k, i)
    if t['llaves'][k].get('tercero'):
        k -= 1          # el tercer puesto ya se jugó: la final sale de las semifinales
        cruces = t['llaves'][k]['cruces']
    if len(cruces) == 1:
        c = cruces[0]
        perdio = c['b'] if c['gana'] == c['a'] else c['a']
        t['podio'] = [c['gana'], perdio]
        tercero = next((r['cruces'][0]['gana'] for r in t['llaves'] if r.get('tercero')), None)
        if tercero:
            t['podio'].append(tercero)
        return
    pos = {n: i for i, n in enumerate(t['siembra'])}
    ya_hubo_tercero = any(r.get('tercero') for r in t['llaves'])
    if len(cruces) == 2 and t['reglas']['tercero'] and not ya_hubo_tercero and all(c['b'] for c in cruces):
        a, b = sorted((c['b'] if c['gana'] == c['a'] else c['a'] for c in cruces), key=pos.get)
        ronda = {'nombre': "Tercer puesto", 'tercero': True, 'cruces': [{'a': a, 'b': b, 'gana': None}]}
    else:
        nuevos = []
        for i in range(0, len(cruces), 2):
            a, b = sorted((cruces[i]['gana'], cruces[i + 1]['gana']), key=pos.get)
            nuevos.append({'a': a, 'b': b, 'gana': None})
        ronda = {'nombre': nombre_ronda(len(nuevos) * 2), 'cruces': nuevos}
    t['llaves'].append(ronda)
    t['fechas'] += _fechas_de_ronda(t, len(t['llaves']) - 1)


# ════════════════════════════════════════════════════════════ el partido

def equipo(t: dict, nombre: str) -> Equipo:
    """El club listo para jugar: copia fresca con sus bajas, su cansancio y su alineación."""
    e = Equipo.from_dict(json.loads(json.dumps(t['equipos'][nombre])))
    asegurar_ids_unicos(e)
    estado = t['estado'].get(nombre) or {}
    for j in e.jugadores:
        x = estado.get(str(j.id)) or {}
        j.partidos_sancion = int(x.get('sanc', 0))
        j.lesion_dias = int(x.get('lesion', 0)) * 7
        j.energia = float(x.get('energia', 100.0))
    once = t['once'].get(nombre)
    if nombre == t['mio'] and once:
        alin = Alineacion(titulares=list(once['titulares']), formacion=once['formacion'], convocados=list(once['convocados']))
        for k in ('mentalidad', 'estilo_dt', 'cobra_libres', 'cobra_corners', 'ordenes'):
            if k in once:
                setattr(e, k, once[k])
    else:       # los demás rotan solos: el mejor once con lo que hay hoy
        alin = Alineacion(titulares=F.mejor_once(e.jugadores, formacion_de(e), puntaje_once), formacion=formacion_de(e))
        F.normalizar_convocados(alin, e.jugadores)
    e.alineacion_activa = alin
    return e


def guardar_once(t: dict, e: Equipo) -> None:
    """Recuerda la alineación y la pizarra de tu club para el próximo partido."""
    alin = getattr(e, 'alineacion_activa', None)
    if alin is None or e.nombre != t['mio']:
        return
    t['once'][e.nombre] = {'titulares': list(alin.titulares), 'formacion': alin.formacion,
                           'convocados': list(alin.convocados), 'mentalidad': e.mentalidad, 'estilo_dt': e.estilo_dt,
                           'cobra_libres': e.cobra_libres, 'cobra_corners': e.cobra_corners,
                           'ordenes': json.loads(json.dumps(e.ordenes or {}))}


@contextmanager
def cancha(t: Optional[dict]):
    """En cancha neutral el de la izquierda no tiene ventaja de local mientras se juega."""
    antes = engine.VENTAJA_LOCAL
    if t and t['reglas'].get('neutral'):
        engine.VENTAJA_LOCAL = 1.0
    try:
        yield
    finally:
        engine.VENTAJA_LOCAL = antes


def _fisico(t: dict, nombre: str, e: Equipo, ctx, lado: str) -> None:
    """Sanciones, lesiones y piernas que le quedan al club después del partido, según las reglas."""
    from alpha_football.engine import energia_viva, gasto_de_lado
    r, antes = t['reglas'], t['estado'].get(nombre) or {}
    mult = gasto_de_lado(ctx, lado, e) if ctx is not None else None
    jugaron = {j.id: j for k, j in ctx.jugadores.items() if ctx.lado_jugador.get(k) == lado} if ctx is not None else {}
    nuevo: dict = {}
    for j in e.jugadores:
        x = dict(antes.get(str(j.id)) or {})
        for k in ('sanc', 'lesion'):      # este partido ya se cumplió
            if x.get(k):
                x[k] -= 1
        if r['cansancio']:
            energia = (energia_viva(ctx, lado, e, jugaron[j.id], ctx.fin, mult) if j.id in jugaron else float(j.energia)) + recuperacion(j) * DIAS_ENTRE_PARTIDOS
            x['energia'] = round(min(100.0, energia), 1)
        nuevo[str(j.id)] = x
    for i in (incidencias_de(ctx, lado, e) if ctx is not None else []):
        j = i.get('jugador')
        x = nuevo.get(str(getattr(j, 'id', None)))
        if x is None:
            continue
        if r['lesiones'] and i['tipo'] == 'lesion':
            x['lesion'] = max(x.get('lesion', 0), max(1, math.ceil(int(i.get('dias', 7)) / 7)))
        elif r['tarjetas'] and i['tipo'] == 'sancion':
            x['sanc'] = max(x.get('sanc', 0), int(i.get('partidos', 1)))
        elif r['tarjetas'] and i['tipo'] == 'amarilla':
            x['amar'] = x.get('amar', 0) + 1
            if x['amar'] >= AMARILLAS_LIMITE:
                x['amar'], x['sanc'] = 0, x.get('sanc', 0) + 1
    t['estado'][nombre] = {k: {a: b for a, b in x.items() if b or a == 'energia'}
                           for k, x in nuevo.items() if any(x.values()) or x.get('energia') == 0}


def _anotar_goles(t: dict, ctx, local: str, visitante: str) -> None:
    if ctx is None:
        return
    for llave, fuente in (('goles', ctx.goles), ('asistencias', ctx.asist)):
        for k, n in fuente.items():
            j = ctx.jugadores.get(k)
            if j is None or not n:
                continue
            club = local if ctx.lado_jugador.get(k) == 'l' else visitante
            x = t[llave].setdefault(f"{club}|{j.id}", [j.nombre_completo, club, 0])
            x[2] += n


def anotar(t: dict, ref: tuple, gl: int, gv: int, ctx=None, pen: Optional[tuple] = None,
           locales: Optional[tuple] = None) -> bool:
    """Registra un partido UNA sola vez y hace avanzar el torneo. `pen` es (local, visitante);
    `locales`: los dos Equipo con los que se jugó (para las bajas). False si ya estaba anotado."""
    p = partido(t, ref)
    if jugado(p):
        return False
    if necesita_penales(t, p, gl, gv) and (not pen or pen[0] == pen[1]):
        raise ValueError("Ese partido se define por penales")
    pen = tuple(pen) if pen and necesita_penales(t, p, gl, gv) else None
    local, visitante = locales or (equipo(t, p['l']), equipo(t, p['v']))
    p.update(gl=int(gl), gv=int(gv), pen=list(pen) if pen else None)
    p['prorroga'] = ctx is not None and ctx.prorroga
    _fisico(t, p['l'], local, ctx, 'l')
    _fisico(t, p['v'], visitante, ctx, 'v')
    _anotar_goles(t, ctx, p['l'], p['v'])
    _avanzar(t)
    return True


def cobradores(e: Equipo, ctx) -> list:
    en_cancha = [j for l in 'lv' for j in (ctx.en_cancha.get(l, []) if ctx is not None else []) if j in e.jugadores]
    return sorted(en_cancha or e.jugadores, key=lambda j: j.penales, reverse=True)[:11]


def tanda(local: Equipo, visitante: Equipo, ctx) -> tuple:
    """(penales local, visitante) resueltos por atributos."""
    _g, marcador, _s = engine.tanda_penales_jugadores(cobradores(local, ctx), cobradores(visitante, ctx))
    a, b = marcador.split('-')
    return int(a), int(b)


def simular(t: dict, ref: tuple) -> bool:
    p = partido(t, ref)
    if jugado(p):
        return False
    local, visitante = equipo(t, p['l']), equipo(t, p['v'])
    mentalidad = {('ment_l' if e is local else 'ment_v'): e.mentalidad for e in (local, visitante) if e.nombre == t['mio']}
    with cancha(t):
        res = engine.simular_partido(local, visitante, aplicar_fisico=False,
                                     si_empata=lambda gl, gv: necesita_penales(t, p, gl, gv), **mentalidad)
    gl, gv = res.goles_local, res.goles_visitante
    pen = tanda(local, visitante, res.ctx) if necesita_penales(t, p, gl, gv) else None
    return anotar(t, ref, gl, gv, res.ctx, pen, (local, visitante))


def simular_fecha(t: dict) -> None:
    i = fecha_actual(t)
    if i is None:
        return
    for k in range(len(t['fechas'][i]['partidos'])):
        simular(t, (i, k))


def simular_todo(t: dict, avance=None) -> None:
    while not terminado(t):
        simular_fecha(t)
        if avance:
            avance(t)


def goleadores(t: dict, llave: str = 'goles', cuantos: int = 10) -> list:
    """[(jugador, club, n)] de mayor a menor."""
    return [tuple(x) for x in sorted(t[llave].values(), key=lambda x: (-x[2], x[0]))[:cuantos]]


# ════════════════════════════════════════════════════════════ disco

def carpeta() -> str:
    return str(CARPETA or rutas.carpeta_datos() / 'saves' / 'torneos')


def _escribir(ruta: str, datos) -> None:
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, ruta)


def guardar(t: dict) -> bool:
    try:
        _escribir(os.path.join(carpeta(), f"torneo_{t['id']}.json"), t)
        return True
    except (OSError, TypeError, ValueError) as e:
        logger.error(f"No se pudo guardar el torneo: {e}")
        return False


def cargar(ruta: str) -> Optional[dict]:
    """El torneo de ese archivo; None si está dañado."""
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            t = json.load(f)
        if t['version'] != VERSION or t['formato'] not in FORMATOS or not all(n in t['equipos'] for n in t['orden']):
            return None
        for k in ('id', 'nombre', 'trofeo', 'reglas', 'fechas', 'llaves', 'grupos', 'podio', 'goles', 'asistencias',
                  'estado', 'once', 'medias', 'siembra', 'mio'):
            t[k]
        return t
    except (OSError, ValueError, KeyError, TypeError) as e:
        logger.error(f"Torneo dañado {ruta}: {e}")
        return None


def listar() -> list:
    """[{'ruta', 'torneo' (None si está dañado)}], el más reciente primero."""
    try:
        archivos = [os.path.join(carpeta(), n) for n in os.listdir(carpeta()) if n.startswith('torneo_') and n.endswith('.json')]
    except OSError:
        return []
    archivos.sort(key=lambda r: os.path.getmtime(r), reverse=True)
    return [{'ruta': r, 'torneo': cargar(r)} for r in archivos]


def borrar(ruta: str) -> None:
    try:
        os.remove(ruta)
    except OSError as e:
        logger.error(f"No se pudo borrar {ruta}: {e}")


def palmares() -> list:
    try:
        with open(os.path.join(carpeta(), 'palmares.json'), 'r', encoding='utf-8') as f:
            datos = json.load(f)
        return datos if isinstance(datos, list) else []
    except (OSError, ValueError):
        return []


def _al_palmares(t: dict) -> None:
    lista = palmares()
    if any(x.get('id') == t['id'] for x in lista):
        return
    lista.insert(0, {'id': t['id'], 'nombre': t['nombre'], 'trofeo': t['trofeo'], 'formato': t['formato'],
                     'equipos': len(t['orden']), 'campeon': t['podio'][0], 'segundo': (t['podio'] + [''])[1],
                     'mio': t['mio'], 'color': t.get('color'), 'fecha': time.strftime('%d/%m/%Y')})
    try:
        _escribir(os.path.join(carpeta(), 'palmares.json'), lista[:200])
    except OSError as e:
        logger.error(f"No se pudo guardar el palmarés: {e}")
