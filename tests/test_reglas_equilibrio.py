# -*- coding: utf-8 -*-
"""Reglas de equilibrio: estilos ±6%, autobús que se cansa, todo o nada, poseídos y retención de ventas."""
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from types import SimpleNamespace as NS

from alpha_football import contraofertas as CO, engine as EN, traspasos_pendientes as TP
from alpha_football.models import Jugador


def test_mentalidades_segun_el_minuto():
    normal = EN.EFECTO_MENTALIDAD
    assert EN._efecto_mentalidad('autobus', 60, 0)['def'] == normal['autobus']['def']
    assert abs(EN._efecto_mentalidad('autobus', 61, 0)['def'] - 1.15) < 1e-9
    assert EN._efecto_mentalidad('todo_o_nada', 74, -1) == normal['todo_o_nada']
    assert EN._efecto_mentalidad('todo_o_nada', 75, 0) == normal['todo_o_nada']
    assert abs(EN._efecto_mentalidad('todo_o_nada', 75, -1)['prob'] - 1.35 * 1.15) < 1e-9
    assert normal['autobus']['def'] == 1.30 and normal['todo_o_nada']['prob'] == 1.35
    assert EN._efecto_mentalidad('inventada', 80, -1) == normal['normal']


def test_poseidos_es_el_chico_y_sale_en_el_relato():
    rng, veces = random.Random(4), 0
    for i in range(3000):
        lados = []
        EN.sortear_suerte(None, None, rng, brecha=5 if i % 2 else -5, poseidos=lados)
        assert lados in ([], ['v' if i % 2 else 'l'])
        veces += len(lados)
    assert 0.12 < veces / 3000 < 0.18
    lados = []
    for _ in range(200):
        EN.sortear_suerte(None, None, rng, brecha=1, poseidos=lados)
    assert lados == []
    ev = EN.evento_poseidos('v', NS(id=3, nombre="Everton"))
    assert "poseídos" in ev['detalle'] and "Everton" in ev['detalle'] and ev['equipo_id'] == 3


def test_retencion_segun_el_origen():
    e = {'temporada': 4, 'mi_equipo': NS(nombre="Mi Club")}
    casos = ((dict(), .25), (dict(llegada=4), .35), (dict(llegada=3), .25),
             (dict(canterano="Mi Club", llegada=2), .15), (dict(canterano="Mi Club", llegada=3), .25),
             (dict(canterano="Mi Club"), .15), (dict(canterano="Otro", llegada=4), .35))
    for datos, esperado in casos:
        j = Jugador(nombre="A", apellido="B", posicion="MED", ataque=60, defensa=60, fisico=60, tecnica=60, mental=60, **datos)
        assert CO.retencion_venta(e, j) == esperado, datos
        assert CO.retencion_venta(e, Jugador.from_dict(j.to_dict())) == esperado      # viaja con la partida


def test_venta_aplazada_anulada_devuelve_lo_cobrado():
    mi, comp = NS(nombre="Mi Club", balance=100, jugadores=[]), NS(nombre="Rico", balance=50, jugadores=[])
    e = {'temporada': 4, 'mi_equipo': mi, '_compradores_pendientes': {'A B': comp}, 'datos_carrera': {}}
    TP._anular_venta(e, {'jugador': 'A B', 'origen': 'Mi Club', 'destino': 'Rico', 'monto': 1000, 'retencion': .35}, mi)
    assert mi.balance == 100 - 650 and comp.balance == 1050


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f(); print(f"  {nombre}: OK")
