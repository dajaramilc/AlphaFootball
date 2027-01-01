# -*- coding: utf-8 -*-
"""Motor: la media pesa, el arquero ataja, las estrellas piden el balón, bandas, envión y balón parado.
Guion suelto: python tests/test_motor_duelos.py"""
import collections
import copy
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging  # noqa: E402
logging.disable(50)

from alpha_football import duelos as D  # noqa: E402
from alpha_football import engine as E  # noqa: E402
from alpha_football import partido_ctx as PC  # noqa: E402
from alpha_football.models import Equipo, alineacion_por_defecto  # noqa: E402
from alpha_football.ui.menu import load_league_teams  # noqa: E402


def sano(*equipos):
    for eq in equipos:
        for j in eq.jugadores:
            j.energia, j.lesion_dias, j.partidos_sancion, j.moral = 100.0, 0, 0, 70


def gemelos():
    a = copy.deepcopy(load_league_teams('premier').equipos[5])
    a.estilo_dt = 'anchelottismo'
    a.alineacion_activa = alineacion_por_defecto(a)
    b = copy.deepcopy(a)
    b.nombre = 'Copia'
    return a, b


def arquero_de(eq):
    return next(j for j in E._once_titular(eq) if j.posicion == 'POR')


def partidos(a, b, n):
    for i in range(n):
        sano(a, b)
        yield (E.simular_partido(a, b, aplicar_fisico=False), 'l') if i % 2 else \
              (E.simular_partido(b, a, aplicar_fisico=False), 'v')


def test_la_media_pesa():
    a, b = gemelos()
    for j in a.jugadores:
        for atr in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
            setattr(j, atr, min(99, getattr(j, atr) + 5))
    for j in b.jugadores:
        for atr in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
            setattr(j, atr, max(1, getattr(j, atr) - 4))
    g = p = 0
    n = 800
    for r, lado in partidos(a, b, n):      # `lado` = dónde juega `a`
        propios, ajenos = (r.goles_local, r.goles_visitante) if lado == 'l' else (r.goles_visitante, r.goles_local)
        g += propios > ajenos
        p += propios < ajenos
    assert 0.49 < g / n < 0.76, g / n      # ronda 0,70 (medido con 4000; con 800 el azar mueve ±0,05)
    assert 0.09 < p / n < 0.28, p / n      # ronda 0,145


def goles_recibidos(mejora: int, tapado: bool = False, n: int = 1500) -> float:
    a, b = gemelos()
    por = arquero_de(a)
    for atr in ('defensa', 'fisico', 'tecnica', 'mental'):
        setattr(por, atr, getattr(por, atr) + mejora)
    if tapado:      # sin portero: un defensa se pone los guantes
        for j in [x for x in a.jugadores if x.posicion == 'POR']:
            j.posicion, j.puesto = 'DEF', 'DFC'
    total = 0
    for r, lado in partidos(a, b, n):
        total += r.goles_visitante if lado == 'l' else r.goles_local
    return total / n


def test_el_arquero_ataja():
    random.seed(2)
    base = goles_recibidos(0)
    mejor = goles_recibidos(10)
    tapando = goles_recibidos(0, tapado=True)
    assert 0.08 < 1 - mejor / base < 0.26, (base, mejor)
    assert tapando > base * 1.4, (base, tapando)
    a, b = gemelos()
    for r, _ in partidos(a, b, 20):
        for ev in r.eventos:
            if ev['tipo'] == 'atajada':
                assert ev['jugador'].posicion == 'POR' and ev['jugador'].nombre_completo in ev['detalle']
            if ev['tipo'] == 'defensa':
                assert ev['jugador'].posicion != 'POR'
        assert sum(r.ctx.atajadas.values()) == sum(ev['tipo'] == 'atajada' for ev in r.eventos)


def test_las_estrellas_piden_el_balon():
    random.seed(3)
    goleadores, partes = [], []
    for _ in range(3):
        equipos = load_league_teams('premier').equipos
        goles, del_equipo = collections.Counter(), collections.Counter()
        for x in equipos:
            for y in equipos:
                if x is y:
                    continue
                sano(x, y)
                r = E.simular_partido(x, y, aplicar_fisico=False)
                for ev in r.eventos:
                    if ev['tipo'] == 'gol':
                        eq = x.nombre if ev['lado'] == 'l' else y.nombre
                        goles[(eq, ev['jugador'].id)] += 1
                        del_equipo[eq] += 1
        goleadores.append(max(goles.values()))
        partes += [max(v for k, v in goles.items() if k[0] == eq) / del_equipo[eq] for eq in del_equipo]
    assert 14 <= sum(goleadores) / len(goleadores) <= 24, goleadores
    assert sum(partes) / len(partes) < 0.45, sum(partes) / len(partes)


def test_duelos_por_banda():
    a, b = gemelos()
    once = E._once_titular(b)
    ctx = PC.nuevo_estado(a, b, E._once_titular(a), once)
    assert D.zona_rival('ED') == 'izq' and D.zona_rival('EI') == 'der' and D.zona_rival('DC') is None
    por, _ = D.arquero(ctx, once)
    gusto = D.inclinacion(ctx, 'v', once)
    marcas = collections.Counter(D.puesto(ctx, D.elegir_marca(ctx, once, 'ED', gusto, por)[0]) for _ in range(600))
    assert marcas['LI'] > 300 and marcas['LD'] == 0, marcas
    flojo = next(j for j in once if D.puesto(ctx, j) == 'LI')
    for atr in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
        setattr(flojo, atr, 55)
    ctx.bonos.clear()
    gusto = D.inclinacion(ctx, 'v', once)
    assert gusto['izq'] > 1.2 > gusto['der'], gusto
    assert D.lado_flojo(once, '4-3-3') == ('la izquierda', flojo)
    from alpha_football.ui.prepartido_screen import texto_lado_flojo
    assert texto_lado_flojo(b) == f"Su lado flojo: la izquierda ({flojo.apellido}, 55)"


def test_envion():
    a, b = gemelos()
    ctx = PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b))
    j = ctx.en_cancha['l'][10]
    gol = {'tipo': 'gol', 'lado': 'l', 'jugador': j, 'minuto': 20, 'envion': (E.ENVION_FACTOR, 25)}
    PC.aplicar_evento(ctx, gol)
    PC.aplicar_evento(ctx, dict(gol, minuto=22, envion=(E.ENVION_FACTOR, 27)))
    assert ctx.envion == {'l': (E.ENVION_FACTOR, 27)}           # no se acumula
    PC.aplicar_evento(ctx, dict(gol, minuto=80, envion=(E.ENVION_TRIBUNA, 999)))
    PC.aplicar_evento(ctx, dict(gol, minuto=82, envion=(E.ENVION_FACTOR, 87)))
    assert ctx.envion['l'] == (E.ENVION_TRIBUNA, 999) and ctx.copia().envion == ctx.envion
    random.seed(4)
    tribuna = 0
    for r, _ in partidos(a, b, 300):
        gl = gv = 0
        for ev in r.eventos:
            if ev['tipo'] != 'gol':
                continue
            gl, gv = gl + (ev['lado'] == 'l'), gv + (ev['lado'] == 'v')
            empata_local = ev['lado'] == 'l' and gl == gv and ev['minuto'] >= E.ENVION_TRIBUNA_DESDE
            assert ev['envion'][0] == (E.ENVION_TRIBUNA if empata_local else E.ENVION_FACTOR)
        tribuna += sum(ev['tipo'] == 'envion' and '!' in ev['detalle'] for ev in r.eventos)
    assert tribuna > 0


def test_balon_parado():
    random.seed(5)
    a, b = gemelos()
    once = E._once_titular(a)
    mejor = max((j for j in once if j.posicion != 'POR'), key=lambda j: j.tecnica)
    assert D.cobrador(a, once, 'cobra_libres') is mejor
    elegido = next(j for j in once if j.posicion == 'DEF')
    a.cobra_libres, a.cobra_corners = elegido.id, elegido.id
    assert D.cobrador(a, once, 'cobra_libres') is elegido
    guardado = Equipo.from_dict(a.to_dict())
    assert (guardado.cobra_libres, guardado.cobra_corners) == (elegido.id, elegido.id)
    viejo = a.to_dict()
    del viejo['cobra_libres'], viejo['cobra_corners']
    assert Equipo.from_dict(viejo).cobra_libres == 0
    jugadas, cabezas, total = collections.Counter(), collections.Counter(), 0
    for r, lado in partidos(a, b, 400):
        for ev in r.eventos:
            if 'jugada' not in ev:
                continue
            total += 1
            jugadas[ev['jugada']] += 1
            if ev['jugada'] and (ev['equipo_id'] == a.id) == (ev['tipo'] not in ('atajada', 'defensa')):
                cabezas['suyo'] += ev['cobrador'] is elegido
                cabezas['paradas'] += 1
                if ev['jugada'] == 'corner':
                    cabezas[ev['defensor'].posicion] += 1
                    assert ev.get('atacante', ev['jugador']) is not elegido
    parado = (jugadas['libre'] + jugadas['corner']) / total
    assert 0.12 < parado < 0.18, parado
    assert cabezas['DEF'] > cabezas['MED'], cabezas
    assert cabezas['suyo'] > cabezas['paradas'] * 0.8, cabezas        # salvo cuando ya lo cambiaron


if __name__ == '__main__':
    fallos = 0
    for nombre, fn in list(globals().items()):
        if nombre.startswith('test_'):
            try:
                fn()
                print('OK  ', nombre)
            except Exception as e:
                fallos += 1
                print('FALLA', nombre, repr(e))
    sys.exit(1 if fallos else 0)
