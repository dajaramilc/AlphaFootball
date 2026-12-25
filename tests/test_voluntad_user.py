# -*- coding: utf-8 -*-
"""Cuando fichas tú: el jugador puede decir que no, dice por qué, y el ojeador lo tiene en cuenta."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_mercado_0426 import estado_carrera
from test_voluntad import _clubes, _crack
from alpha_football import negociacion as N, voluntad as V


def _con_club(nombre):
    e = estado_carrera()
    eq, tipo, div = _clubes(e)[nombre]
    e['mi_equipo'] = eq
    return e


def test_un_crack_rechaza_a_un_club_chico_aunque_pagues_la_clausula():
    e = _con_club('Mushuc Ruina')
    e['mi_equipo'].balance = 10 ** 10
    j, (club, _t, _d) = _crack(e, 'Kylian Mbappenal')
    V.LOCURA_CONTIGO, antes = 0, V.LOCURA_CONTIGO
    try:
        resp, msg, _ = N.evaluar_compra(e, j, club, 10 ** 10)
        assert resp == 'rechaza' and 'más grande' in msg, msg
        V.LOCURA_CONTIGO = 1
        assert V.opinion(e, j, club)['quiere']              # la excepción existe
    finally:
        V.LOCURA_CONTIGO = antes


def test_un_grande_lo_convence_y_pedir_mas_sueldo_se_nota():
    e = _con_club('Real Vardrid')
    j, (club, _t, _d) = _crack(e, 'Bukayo Sacachispas')
    assert V.opinion(e, j, club)['quiere']
    j.exigencia = 1.0
    base = N.salario_pedido(j, 'fichaje', 2.0)
    j.exigencia = 1.6
    assert N.salario_pedido(j, 'fichaje', 2.0) > base * 1.5
    assert N.salario_pedido(j, 'renovar', 2.0) <= base       # renovar no se encarece por esto


def test_el_ojeador_solo_trae_a_quien_vendria():
    for nombre in ('Real Vardrid', 'Everton Caramelo', 'Once Faldas'):
        e = _con_club(nombre)
        recs = N.recomendar_fichajes(e)
        print("   ", nombre, [(j.nombre_completo, j.overall, V.opinion(e, j, c)['texto']) for j, c, *_ in recs])
        assert recs and all(V.opinion(e, j, c)['quiere'] for j, c, *_ in recs)


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print(f"  {n}: OK")
