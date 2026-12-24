# -*- coding: utf-8 -*-
"""Copias de la partida: rotan al cambiar el día, una dañada no pisa nada y se carga la más nueva sana."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logging
logging.disable(logging.ERROR)

from alpha_football import save as S
from alpha_football.models import EstadoJuego


def estado(dia, marca=0):
    return EstadoJuego.from_dict({'temporada': 1 + marca, 'datos_carrera': {'calendario': {'dia': dia}}})


def marca(e):
    return e.temporada - 1


def guardar(c, dia, m):
    S.guardar_en_slot(estado(dia, m), 1, 'x', c)


def daniar(ruta):
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write('{"estado": {')


def test_rotan_solo_al_cambiar_el_dia():
    c = tempfile.mkdtemp()
    guardar(c, 'd1', 1); guardar(c, 'd1', 2)
    assert S.copias(1, c) == []
    for n, d in enumerate(('d2', 'd3', 'd4', 'd5'), 3):
        guardar(c, d, n)
    guardar(c, 'd5', 9)
    assert [marca(S.cargar_partida(x['ruta'])) for x in S.copias(1, c)] == [5, 4, 3]
    assert all(x['sana'] for x in S.copias(1, c))


def test_danada_no_pisa_y_se_carga_la_mas_nueva_sana():
    c = tempfile.mkdtemp()
    for n, d in enumerate(('d1', 'd2', 'd3'), 1):
        guardar(c, d, n)
    ruta = S.ruta_slot(1, c)
    daniar(ruta)
    S.tomar_aviso()
    assert marca(S.cargar_slot(1, c)) == 2          # el .bak (d2) es lo más nuevo que está sano
    assert 'copia' in S.tomar_aviso().lower() and S.tomar_aviso() == ''
    assert S.listar_slots(c)[0] is not None
    antes = open(ruta + '.bak', 'rb').read()
    guardar(c, 'd4', 4)                              # guardar encima de una dañada
    assert open(ruta + '.bak', 'rb').read() == antes
    assert all(x['sana'] for x in S.copias(1, c))
    assert marca(S.cargar_slot(1, c)) == 4 and S.tomar_aviso() == ''


def test_sin_principal_ni_bak_usa_la_copia():
    c = tempfile.mkdtemp()
    for n, d in enumerate(('d1', 'd2', 'd3'), 1):
        guardar(c, d, n)
    ruta = S.ruta_slot(1, c)
    daniar(ruta); daniar(ruta + '.bak')
    assert S.existe_partida(ruta) and marca(S.cargar_slot(1, c)) == 2
    assert S.listar_slots(c)[0]['danada'] is True


def test_restaurar():
    c = tempfile.mkdtemp()
    for n, d in enumerate(('d1', 'd2', 'd3'), 1):
        guardar(c, d, n)
    assert S.restaurar(1, 2, c) and marca(S.cargar_slot(1, c)) == 1
    assert marca(S.cargar_partida(S.ruta_slot(1, c) + '.bak')) == 3      # lo que había no se pierde
    daniar(S.copias(1, c)[0]['ruta'])
    assert not S.restaurar(1, 1, c) and marca(S.cargar_slot(1, c)) == 1
    assert not S.restaurar(1, 3, c)


def test_borrar_la_casilla_borra_las_copias():
    c = tempfile.mkdtemp()
    for d in ('d1', 'd2', 'd3'):
        guardar(c, d, 1)
    S.eliminar_slot(1, c)
    assert os.listdir(c) == [] and S.listar_slots(c)[0] is None


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f()
            print('ok', n)
