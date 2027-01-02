# -*- coding: utf-8 -*-
"""La rebaja latina (35 %) no la hereda quien ocupa en la memoria el sitio de otro jugador, y la base editada leída por
partes da lo mismo que leerla entera, sin que nadie le pueda cambiar lo guardado a los demás."""
import json
import os
import sys
import tempfile

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from alpha_football import base_editada, market as M         # noqa: E402


class _Jugador:
    pass


def test_la_region_se_va_con_el_jugador():
    M._REGION_LATAM.clear()
    M._VIVOS.clear()
    repetidos = 0
    for _ in range(300):
        j = _Jugador()
        k = id(j)
        M.registrar_region_jugador(j, 'argentina')
        assert M.es_jugador_latam(j)
        del j
        otro = _Jugador()                                    # casi siempre cae en el mismo sitio de la memoria
        repetidos += id(otro) == k
        assert not M.es_jugador_latam(otro), 'heredó la región de otro'
    assert repetidos > 0, 'la prueba no llegó a repetir ningún sitio'
    assert not M._REGION_LATAM and not M._VIVOS


def test_cambiar_de_region_vale_lo_ultimo():
    j = _Jugador()
    M.registrar_region_jugador(j, 'argentina')
    M.registrar_region_jugador(j, 'premier')
    assert not M.es_jugador_latam(j)
    M.registrar_region_jugador(j, 'argentina')
    assert M.es_jugador_latam(j)


def test_base_por_partes():
    ruta = os.path.join(tempfile.mkdtemp(), 'base.json')
    db = {'premier': [{'nombre': 'Uno', 'x': [1, 2.5, None, True, 'ñ']}], '_ligas': {}}
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(db, f)
    a = base_editada.parte(ruta, 'premier')
    assert a == db['premier'] and base_editada.parte(ruta, 'nada') is None and base_editada.parte(ruta, '_ligas') == {}
    a[0]['nombre'] = 'Dañado'
    assert base_editada.parte(ruta, 'premier') == db['premier']
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump({'premier': [{'nombre': 'Otro nombre'}]}, f)
    assert base_editada.parte(ruta, 'premier')[0]['nombre'] == 'Otro nombre'
    os.remove(ruta)
    try:
        base_editada.parte(ruta, 'premier')
    except FileNotFoundError:
        return
    raise AssertionError('sin archivo debe fallar, como json.load')


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
