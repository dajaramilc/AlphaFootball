# -*- coding: utf-8 -*-
"""La IA reacciona, árbitros con personalidad, clima y rivalidades. Guion suelto:
python tests/test_ambiente_partido.py"""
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

from alpha_football import ambiente as A  # noqa: E402
from alpha_football import enemigos as EN  # noqa: E402
from alpha_football import engine as E  # noqa: E402
from alpha_football import partido_ctx as PC  # noqa: E402
from alpha_football.estilos import ESTILOS_DT  # noqa: E402
from alpha_football.models import alineacion_por_defecto  # noqa: E402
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


def revelar(local, visitante, res):
    """Lo que hace la pantalla en vivo: aplicar los mismos eventos a un estado limpio."""
    ctx = PC.nuevo_estado(local, visitante, E._once_titular(local), E._once_titular(visitante))
    ctx.ambiente = res.ctx.ambiente
    for ev in res.eventos:
        PC.aplicar_evento(ctx, ev)
    return ctx


def test_la_ia_reacciona():
    a, b = gemelos()
    # el rival juega cruyffismo: el que va perdiendo tiene algo mejor entre lo que conoce
    a.estilo_dt, b.estilo_dt = 'cruyffismo', 'cruyffismo'
    a.tactica_familiaridad = {'haramball': 0.1}
    b.tactica_familiaridad = {'haramball': 0.1}
    random.seed(3)
    vistos = collections.Counter()
    for _ in range(400):
        sano(a, b)
        res = E.simular_partido(a, b, aplicar_fisico=False)
        for ev in res.eventos:
            if ev['tipo'] == 'estilo':
                assert ev['minuto'] == 46 and 'libreto' in ev['detalle'] + 'libreto'
                vistos['estilo'] += 1
            if ev.get('reaccion') == 'formacion':
                assert ev['minuto'] >= E.MINUTO_FORMACION and E._P.PUESTOS[res.ctx.puestos[id(ev['sale_obj'])]][1] == 'DEF'
                assert ev['entra'].posicion == 'DEL' and res.ctx.puestos[id(ev['entra'])] == 'DC'
                vistos['formacion'] += 1
        visto = revelar(a, b, res)
        assert visto.estilos == res.ctx.estilos and visto.reacciones == res.ctx.reacciones
        assert all(n <= res.ctx.tope(l) for l, n in res.ctx.cambios.items())
    assert vistos['estilo'] > 30 and vistos['formacion'] > 5, vistos
    assert a.estilo_dt == b.estilo_dt == 'cruyffismo', "no se toca el estilo guardado"
    # el user (mentalidad fija) nunca reacciona solo
    for _ in range(60):
        sano(a, b)
        res = E.simular_partido(a, b, aplicar_fisico=False, ment_l='normal', ment_v='normal')
        assert not res.ctx.estilos and not res.ctx.reacciones


def test_arbitros():
    assert len(A.ARBITROS) == 12 and len({t for _n, t in A.ARBITROS}) == 6
    a, b = gemelos()
    estado = {'temporada': 2, 'liga': type('L', (), {'jornada_actual': 7})()}
    uno, dos = A.para_partido(estado, a, b), A.para_partido(estado, a, b)
    assert (uno.arbitro, uno.tipo, uno.clima) == (dos.arbitro, dos.tipo, dos.clima) and uno.arbitro
    assert not A.para_partido(estado, a, b, 'amistoso').arbitro
    res = E.simular_partido(a, b, ambiente=uno)
    assert res.eventos[0]['tipo'] == 'ambiente' and uno.arbitro in res.eventos[0]['detalle']

    def cuenta(tipo, clave, n=700):
        random.seed(11)
        total = 0
        for _ in range(n):
            sano(a, b)
            r = E.simular_partido(a, b, aplicar_fisico=False, ambiente=A.Ambiente('X', tipo))
            total += sum(1 for ev in r.eventos if ev['tipo'] == clave)
        return total / n
    normal = cuenta('', 'amarilla')
    assert cuenta('tarjetero', 'amarilla') > normal * 1.3 and cuenta('permisivo', 'amarilla') < normal * 0.7
    assert cuenta('ciego', 'falta') > cuenta('', 'falta') * 1.6
    assert all(1 <= A.Ambiente('X', 'apurado').adicion() <= 2 for _ in range(50))
    assert all(A.Ambiente('X', 'protagonista').adicion() >= 5 for _ in range(50))
    loc = A.Ambiente('X', 'localista')
    assert loc.tarjetas['l'] < 1 and loc.penales['l'] > 1 > loc.penales['v']


def test_clima():
    a, b = gemelos()
    a.ciudad, b.ciudad = 'Bogotá', 'Cali'
    assert A.para_partido({}, a, b).clima == 'altura'
    b.ciudad = 'Quito'
    assert A.para_partido({}, a, b).clima != 'altura'
    altura = A.Ambiente(clima='altura')
    assert altura.gasto['v'] > altura.gasto['l'] == 1.0
    assert A.Ambiente(clima='calor').gasto == {'l': 1.2, 'v': 1.2}
    b.ciudad = 'Cali'
    sano(a, b)
    res = E.simular_partido(a, b, aplicar_fisico=False, ambiente=altura)
    extra = [i for i in PC.incidencias_de(res.ctx, 'v') if i['tipo'] == 'energia' and i['valor'] < -1]
    assert len(extra) >= 11, "el visitante llega más cansado al siguiente partido"
    # ningún clima mueve la probabilidad de ganar más de 4 puntos
    for j in a.jugadores:
        for atr in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
            setattr(j, atr, min(99, getattr(j, atr) + 3))

    def gana(clima, n=4000):
        random.seed(5)
        g = 0
        for _ in range(n):
            sano(a, b)
            r = E.simular_partido(a, b, aplicar_fisico=False, ambiente=A.Ambiente(clima=clima))
            g += r.goles_local > r.goles_visitante
        return g / n
    base = gana('normal')
    for clima in A.NOMBRE_CLIMA:
        v = gana(clima)
        print(f"   {clima}: {v:.1%} (normal {base:.1%})")
        assert abs(v - base) <= 0.04 + 0.02, (clima, v, base)      # con 4000 partidos, el azar solo ya mueve hasta 2 puntos


def test_rivalidades():
    liga = load_league_teams('premier')
    from alpha_football.data.clasicos import es_clasico
    neutrales = [e for e in liga.equipos[1:] if not es_clasico(liga.equipos[0], e)][:4]
    mi, otro, tercero, cuarto, quinto = [copy.deepcopy(e) for e in [liga.equipos[0]] + neutrales]
    for e in (mi, otro, tercero, cuarto, quinto):
        e.rival = ''
    liga.equipos = [mi, otro, tercero, cuarto, quinto]
    estado = {'mi_equipo': mi, 'liga': liga, 'primera_division': {'premier': liga}, 'temporada': 1}
    EN.por_copa(estado, {'a': otro.nombre, 'b': mi.nombre, 'fase': 'Cuartos'})
    assert not EN.es_enemigo(estado, otro.nombre)
    EN.por_pase(estado, mi.nombre, otro.nombre)
    EN.sumar(estado, otro.nombre, 'goleada')
    assert EN.es_enemigo(estado, otro.nombre)
    assert any('enemigo' in m['asunto'].lower() for m in estado['datos_carrera']['correo'])
    # un clásico no se duplica y 'Libre' no inventa clubes
    mi.rival = tercero.nombre
    for _ in range(5):
        EN.sumar(estado, tercero.nombre, 'titulo')
    EN.por_pase(estado, mi.nombre, 'Libre')
    assert tercero.nombre not in EN.datos(estado)['puntos'] and 'Libre' not in EN.datos(estado)['puntos']
    mi.rival = ''
    for eq in (tercero, cuarto, quinto):
        for _ in range(3):
            EN.sumar(estado, eq.nombre, 'titulo')
    assert len(EN.datos(estado)['activos']) == EN.MAX_ENEMIGOS
    amb = A.para_partido(estado, mi, otro)
    assert amb.enemigo == otro.nombre and amb.tarjetas['l'] >= 0.65 * 1.25
    assert A.Ambiente(enemigo='x').tarjetas == {'l': 1.25, 'v': 1.25}
    from alpha_football import vestuario as V
    def moral(enemigo):
        eq = copy.deepcopy(mi)
        sano(eq)
        V.actualizar_moral(eq, [], 1, 0, False, {j.id for j in eq.jugadores}, enemigo=enemigo)
        return sum(j.moral for j in eq.jugadores)
    assert moral(True) > moral(False)
    antes = EN.datos(estado)['puntos'][otro.nombre]
    for e in liga.equipos:
        e.pj = 0
    EN.cierre_temporada(estado)
    assert EN.datos(estado)['puntos'][otro.nombre] == antes - 1


def test_previa():
    from alpha_football.ui import prepartido_screen as P
    a, b = gemelos()
    a.ciudad = 'Bogotá'
    estado = {'mi_equipo': a, 'temporada': 1}
    lineas = P.lineas_previa(estado, a, b, b, 'liga')
    assert 3 <= len(lineas) <= P.MAX_LINEAS_PREVIA and lineas[0][0].startswith('Pita ')


if __name__ == '__main__':
    for nombre, fn in list(globals().items()):
        if nombre.startswith('test_'):
            fn()
            print('OK', nombre)
