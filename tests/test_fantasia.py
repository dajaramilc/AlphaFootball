# -*- coding: utf-8 -*-
"""Jugadas de fantasía: quién se anima, qué pasa si sale o si falla, y que se note en la ficha, las noticias y la prensa."""
import collections
import copy
import json
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging  # noqa: E402
logging.disable(50)

from alpha_football import engine as E, estatus, fantasia as F, partido_ctx as PC  # noqa: E402
from alpha_football.models import Jugador, alineacion_por_defecto  # noqa: E402
from alpha_football.ui.menu import load_league_teams  # noqa: E402

EQS = load_league_teams('premier').equipos
for _e in EQS:
    _e.alineacion_activa = alineacion_por_defecto(_e)


def jugar(n, semilla=1):
    random.seed(semilla)
    for _ in range(n):
        a, b = random.sample(EQS, 2)
        for j in a.jugadores + b.jugadores:
            j.energia, j.lesion_dias, j.partidos_sancion, j.moral = 100.0, 0, 0, 70
        yield a, b, E.simular_partido(a, b, aplicar_fisico=False)


def test_pesa_el_jugador():
    j = copy.deepcopy(next(x for x in EQS[5].jugadores if x.posicion == 'DEL'))
    j.personalidad, j.moral = 'normal', 70
    gustos = []
    for tec in (55, 70, 80, 92):
        j.tecnica = tec
        gustos.append(F.gusto(j))
    assert gustos == sorted(gustos) and gustos[-1] > 3 * gustos[0], gustos
    base = F.gusto(j)
    j.personalidad = 'polemico'
    assert F.gusto(j) > base
    j.personalidad, j.posicion = 'normal', 'DEF'
    assert F.gusto(j) < base / 2
    j.posicion = 'POR'
    assert F.gusto(j) == 0
    facil, dificil = F.POR_CLAVE['freno'], F.POR_CLAVE['escorpion']
    assert F.acierto(j, facil) > F.acierto(j, dificil)


def test_los_lujos_salen_variados_y_se_cuentan():
    claves, rastro = collections.Counter(), 0
    for a, b, r in jugar(150):
        vistos = collections.Counter()
        for e in r.eventos:
            lujo = e.get('lujo')
            if not lujo:
                continue
            claves[lujo['clave']] += 1
            vistos[lujo['clave']] += 1
            assert '{' not in e['detalle'] and '  ' not in e['detalle'], e['detalle']
            assert e['tipo'] in ('gol', 'tiro', 'atajada', 'ocasion', 'defensa')
            if not lujo['sale']:
                assert e['tipo'] in ('tiro', 'defensa'), e
            if e['tipo'] == 'gol':
                assert e['previa'] and e['clase'] in F.POR_CLAVE[lujo['clave']]['clases']
                if F.POR_CLAVE[lujo['clave']]['pase']:
                    assert e['asistente'] is not None and e['asistente'] is not e['jugador']
            rastro += 1
        assert not vistos or max(vistos.values()) == 1 or sum(vistos.values()) > 20, vistos     # no repite en el partido
        assert sum(x + y for x, y in r.ctx.lujos.values()) == sum(vistos.values())
    assert set(claves) == set(F.POR_CLAVE), set(F.POR_CLAVE) - set(claves)
    assert 4 <= rastro / 150 <= 12, rastro / 150


def test_si_falla_el_rival_sale_a_la_contra():
    a, b = EQS[0], EQS[1]
    ctx = PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b))
    j = ctx.en_cancha['l'][-1]
    for sale in (False, True):
        antes, nota = len(ctx.efectos), ctx.notas.get(PC.clave(j), 0)
        PC.aplicar_evento(ctx, {'tipo': 'defensa', 'minuto': 10, 'lado': 'v', 'jugador': ctx.en_cancha['v'][3],
                                'lujo': {'clave': 'elastica', 'nombre': 'la elástica', 'sale': sale, 'autor': j}})
        assert (len(ctx.efectos) > antes) is not sale
        assert (ctx.notas[PC.clave(j)] > nota) is sale
    assert ctx.efectos[-1][:2] == ('v', 'ataque') and ctx.moral[PC.clave(j)] == 0
    for _ in range(9):
        PC.aplicar_evento(ctx, {'tipo': 'tiro', 'minuto': 20, 'lado': 'l', 'jugador': j,
                                'lujo': {'clave': 'elastica', 'nombre': 'la elástica', 'sale': True, 'autor': j}})
    assert ctx.moral[PC.clave(j)] == F.TOPE_MORAL
    assert ctx.lujos[PC.clave(j)] == (10, 1) and ctx.copia().lujos == ctx.lujos


def test_suman_fama_y_carino_con_tope_y_se_guardan():
    eq = EQS[5]
    j = next(x for x in eq.jugadores if x.posicion == 'DEL')
    j.lujos = 0
    c0, f0 = estatus.carino(j, eq), estatus.fama(j, eq)
    j.lujos = 80
    assert estatus.carino(j, eq) > c0 and estatus.fama(j, eq) >= f0
    j.lujos = 9999
    assert F.fama(j) == F.TOPE_FAMA and F.carino(j) == F.TOPE_CARINO
    j.lujos = 12
    d = json.loads(json.dumps(j.to_dict()))
    assert Jugador.from_dict(d).lujos == 12
    d.pop('lujos')
    assert Jugador.from_dict(d).lujos == 0          # partida vieja
    j.lujos = 0


def test_noticia_y_prensa():
    from alpha_football.noticias import MAX_TITULAR
    from alpha_football.prensa_banco_medios import BANCO_MEDIOS
    temas = collections.Counter()
    for a, b, r in jugar(120, 3):
        estado = {'mi_equipo': a, 'datos_carrera': {}, 'temporada': 1}
        caso = F.tras_partido(estado, r.ctx, r.eventos, a, b, r.goles_local, r.goles_visitante)
        if caso:
            n = estado['datos_carrera']['noticias'][0]
            assert len(n['titular']) <= MAX_TITULAR and '{' not in n['titular'] + n['cuerpo'], n
            temas[caso['tema'], caso['mio']] += 1
            grupo = BANCO_MEDIOS[f"lujo_{caso['tema']}_{'mio' if caso['mio'] else 'rival'}"]
            for q in grupo:
                q['texto'].format(n=caso['nombre'], truco=caso['truco'], veces=caso['veces'], rival=b.nombre)
                for t in q['respuestas'].values():
                    t.format(n=caso['nombre'], rival=b.nombre)
    assert 15 <= sum(temas.values()) <= 75, temas
    assert len(temas) >= 3, temas


def test_lo_ya_visto_no_se_repite_y_el_lujo_es_de_quien_lo_hizo():
    ctx, j = PC.EstadoPartido({'l': [], 'v': []}, {}, {}), EQS[0].jugadores[9]
    F.aplicar(ctx, {'lujo': {'clave': 'rabona', 'nombre': 'la rabona', 'sale': True, 'autor': j}}, 10)
    assert 'rabona' in ctx.lujos_vistos
    for _a, _b, r in jugar(300):
        for ev in r.eventos:
            lujo = ev.get('lujo')
            if ev.get('tipo') == 'gol' and lujo and lujo['sale'] and lujo['autor'] is not ev['jugador'] and F.POR_CLAVE[lujo['clave']]['dif'] >= F.GOLAZO:
                class Ctx:
                    lujos = {F.ctx_clave(lujo['autor']): (1, 0)}
                    jugadores = {F.ctx_clave(x): x for x in (lujo['autor'], ev['jugador'])}
                    lado_jugador = {k: 'l' for k in jugadores}
                assert not [x for x in F.resumen(Ctx, [ev]) if x['gol']]
                return
    raise AssertionError("ningún gol con pase de lujo")


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('OK', k)
