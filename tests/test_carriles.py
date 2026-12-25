# -*- coding: utf-8 -*-
"""Carriles, zonas de presión y papeles de banda: el espejo, el DT rival, el segundo entrenador y la partida guardada.
Guion suelto: python tests/test_carriles.py"""
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging  # noqa: E402
logging.disable(50)

from alpha_football import carriles as C  # noqa: E402
from alpha_football import engine as E  # noqa: E402
from alpha_football import ordenes as O  # noqa: E402
from alpha_football import partido_ctx as PC  # noqa: E402
from alpha_football.models import Equipo  # noqa: E402
from test_motor_duelos import gemelos, sano  # noqa: E402

ATRIBUTOS = ('ataque', 'defensa', 'fisico', 'tecnica', 'mental')


def lado(eq, cambios=None):
    return eq, O.plan(eq, eq.estilo_dt, cambios), eq.estilo_dt, E._once_titular(eq)


def de_puesto(eq, puesto):
    once = E._once_titular(eq)
    return next(j for j, p in zip(once, C.puestos_de(eq, once)) if p == puesto)


def poner(j, v):
    for k in ATRIBUTOS:
        setattr(j, k, v)


def parejos():
    """Dos gemelos con las bandas iguales, para que solo mande lo que la prueba cambie."""
    a, b = gemelos()
    for eq in (a, b):
        sano(eq)
        for j in E._once_titular(eq):
            poner(j, 78)
    return a, b


def total(x, y):
    oc, ca = O.ventajas(*x, *y)
    return oc + O.PESO_CALIDAD * ca


def test_sin_nada_de_carriles_todo_da_cero():
    a, b = gemelos()
    once_a, once_b = E._once_titular(a), E._once_titular(b)
    p = O.plan(a, a.estilo_dt)
    assert C.efecto(p, once_a, C.puestos_de(a, once_a), p, once_b, C.puestos_de(b, once_b)) == (0.0, 0.0)
    assert C.robo(p, p) == 0.0 and C.gasto_zonas(p) == 0.0 and C.gasto_de(p, 'LD') == 1.0
    assert O.ventajas(*lado(a), *lado(b)) == (0.0, 0.0)
    ctx = PC.nuevo_estado(a, b, once_a, once_b)
    assert E._tactica(ctx, 'l', a, b) is None


def test_el_espejo():
    a, b = parejos()
    poner(de_puesto(b, 'LI'), 55)                  # su lateral IZQUIERDO es malo: se le ataca por MI derecha
    assert total(lado(a, {'ataque': 1}), lado(b)) > 0 > total(lado(a, {'ataque': -1}), lado(b))
    once, el = E._once_titular(a), E._once_titular(b)
    m = C.margenes(once, C.puestos_de(a, once), None, el, C.puestos_de(b, el), None)
    assert m[1] > m[-1] + 5
    # cargar la defensa: su banda izquierda reforzada frena mi ataque por la derecha, y la otra queda libre
    assert total(lado(a, {'ataque': 1}), lado(b, {'defensa': -1})) < total(lado(a, {'ataque': 1}), lado(b))
    assert total(lado(a, {'ataque': -1}), lado(b, {'defensa': -1})) > total(lado(a, {'ataque': -1}), lado(b))


def test_el_expulsado_y_el_fuera_de_puesto_pesan():
    a, _ = parejos()
    once = E._once_titular(a)
    pos = C.puestos_de(a, once)
    ata, de = C.fuerzas(once, pos)
    sin = [(j, p) for j, p in zip(once, pos) if p != 'LD']
    de_sin = C.fuerzas([j for j, _ in sin], [p for _, p in sin])[1]
    assert de_sin[1] < de[1] - 3 and abs(de_sin[-1] - de[-1]) < .01, "solo se nota en su carril"
    cambiados = ['LD' if p == 'LI' else p for p in pos]       # el lateral izquierdo puesto en la derecha
    k_ld, k_li = pos.index('LD'), pos.index('LI')
    cambiados[k_ld] = 'LI'
    assert C.fuerzas(once, cambiados)[1][1] < de[1]


def test_el_bloque_tapa_su_carril_y_destapa_los_otros():
    a, b = parejos()
    bloque = {'zonas': [[1, 1]]}                              # mi derecha
    assert total(lado(b, {'ataque': -1}), lado(a, bloque)) < total(lado(b, {'ataque': -1}), lado(a)), "viene por ahí"
    assert total(lado(b, {'ataque': 1}), lado(a, bloque)) > total(lado(b, {'ataque': 1}), lado(a)), "viene por el otro"
    alto = {'zonas': [[1, 2]]}
    assert C.robo(O.plan(a, '', alto), O.plan(b, '', {'ataque': -1})) > 0
    assert total(lado(b, {'ataque': -1, 'ritmo': 1}), lado(a, alto)) - total(lado(b, {'ritmo': 1}), lado(a)) > \
        total(lado(b, {'ataque': -1}), lado(a, alto)) - total(lado(b), lado(a)), "el balón largo salta el bloque alto"
    assert C.gasto_de(O.plan(a, '', bloque), 'LD') > 1 == C.gasto_de(O.plan(a, '', bloque), 'LI')
    assert C.gasto_zonas(O.plan(a, '', {'zonas': [[1, 0]]})) < C.gasto_zonas(O.plan(a, '', alto))


def test_los_papeles_de_banda():
    a, _ = parejos()
    once = E._once_titular(a)
    pos = C.puestos_de(a, once)
    assert set(O.roles_de('ED')) == {'abre', 'adentro', 'ayuda', 'presiona'}
    assert 'cae' in O.roles_de('DC') and 'tapa' in O.roles_de('DFC') and 'barre_i' in O.roles_de('MC')
    base_a, base_d = C.fuerzas(once, pos)

    def con(puesto, rol, **plan):
        j = once[pos.index(puesto)]
        ata, de = C.fuerzas(once, pos, {'roles': {O.llave(j): rol}, **plan})
        return {c: ata[c] - base_a[c] for c in C.CARRILES}, {c: de[c] - base_d[c] for c in C.CARRILES}
    assert con('ED', 'abre')[0][1] > 0 > con('ED', 'abre')[0][0]
    assert con('ED', 'ayuda')[1][1] > 0 > con('ED', 'ayuda')[0][1]
    assert con('LI', 'sube')[0][-1] > 0 > con('LI', 'sube')[1][-1]
    assert con('MC', 'barre_i')[1][-1] > 0 and con('MC', 'barre_d')[1][1] > 0
    assert con('DC', 'cae', ataque=-1)[0][-1] > 0 and con('DC', 'cae', ataque=-1)[0][1] == 0
    assert con('DFC', 'tapa', defensa=1)[1][1] > 0 > con('DFC', 'tapa', defensa=1)[1][0]
    # un papel guardado de antes en un extremo sigue valiendo
    j = once[pos.index('ED')]
    assert O.limpias({'roles': {O.llave(j): 'espera'}})['roles'] == {O.llave(j): 'espera'}


def test_el_atacante_sale_mas_del_lado_elegido_y_se_cuenta():
    a, b = gemelos()

    def cuenta(ordenes):
        a.ordenes = ordenes
        random.seed(4)
        n, textos = {-1: 0, 0: 0, 1: 0}, []
        for _ in range(600):
            sano(a, b)
            for e in E.simular_partido(a, b, aplicar_fisico=False).eventos:
                if 'carril' in e and (e.get('atacante') or e.get('jugador')) in a.jugadores:
                    n[e['carril']] += 1
                    textos.append(e['detalle'])
        return n, ' '.join(textos)
    nada, _ = cuenta({})
    der, textos = cuenta({'ataque': 1})
    assert der[1] / sum(der.values()) > nada[1] / sum(nada.values()) + .05, (nada, der)
    assert "Por la derecha:" in textos
    _, textos = cuenta({'zonas': [[0, 2], [1, 2]]})
    assert "¡Robo arriba!" in textos


def test_el_rival_tambien_lo_usa_y_el_segundo_lo_explica():
    a, b = parejos()
    poner(de_puesto(b, 'LI'), 50)
    claves = {next(iter(c)) for c in O.opciones(lado(a), lado(b))}
    assert {'ataque', 'defensa', 'zonas', 'roles'} <= claves
    cs = O.consejos(lado(a), lado(b), n=8)
    ataque = next(c for c in cs if 'ataque' in c['cambio'])
    assert ataque['cambio']['ataque'] == 1 and ataque['titulo'] == "Ataquemos por la derecha"
    assert "lateral izquierdo" in ataque['porque'], ataque['porque']
    de_puesto(b, 'LI').energia = 40
    ataque = next(c for c in O.consejos(lado(a), lado(b), n=8) if 'ataque' in c['cambio'])
    assert "fundido" in ataque['porque'], ataque['porque']
    # y si yo le llego por un lado, él carga la defensa allí
    mejores = O.ordenadas(lado(b), lado(a, {'ataque': 1}))
    assert next(c for m, c in mejores if 'defensa' in c)['defensa'] == -1
    for c in (c for _m, c in O.ordenadas(lado(a), lado(b))):
        assert O.frase(c) != "mueve la pizarra" and '{' not in O.frase(c), c
    assert any("banda" in t for t in O.lectura(O.plan(b, '', {'ataque': 1, 'defensa': -1}), ''))


def test_se_guardan_y_las_partidas_viejas_siguen():
    a, _ = gemelos()
    a.ordenes = {'ataque': 1, 'defensa': -1, 'zonas': [[0, 2], [1, 0]]}
    assert Equipo.from_dict(a.to_dict()).ordenes == a.ordenes
    d = a.to_dict()
    d['ordenes'] = {'ataque': 5, 'defensa': 'x', 'zonas': [[0, 1], [0, 1], [7, 1], 'y', [1, 1], [-1, 0], [1, 2]]}
    assert Equipo.from_dict(d).ordenes == {'zonas': [[0, 1], [1, 1], [-1, 0]]}
    p = O.plan(Equipo.from_dict({**d, 'ordenes': {'linea': 1}}), '')
    assert p['ataque'] == 0 and p['defensa'] == 0 and p['zonas'] == []
    a.ordenes = {}
    O.aplicar(a, {'ataque': 1, 'zonas': [[1, 1]]})
    O.aplicar(a, {'ataque': 0, 'zonas': []})
    assert a.ordenes == {}


def test_pospartido_por_donde():
    from alpha_football.ui import postpartido as PP
    class L: id = 'a'
    ev = [{'tipo': 'gol', 'lado': 'l', 'carril': 1, 'robo': True}, {'tipo': 'defensa', 'lado': 'v', 'carril': 1},
          {'tipo': 'atajada', 'lado': 'l', 'carril': -1}, {'tipo': 'tiro', 'equipo_id': 'b', 'carril': 0}, {'tipo': 'amarilla', 'lado': 'l'}]
    c = PP.por_carril(ev, L)
    assert c['l'][1] == [2, 1, 1] and c['l']['robos'] == 1
    assert c['v'][-1] == [1, 1, 0] and c['v'][0] == [1, 1, 0]
    assert 'la derecha' in PP.lectura_carriles(c['l'])
    assert PP.lectura_carriles(PP.por_carril([], L)['l'])


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
