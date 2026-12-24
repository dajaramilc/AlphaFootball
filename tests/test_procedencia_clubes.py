# -*- coding: utf-8 -*-
"""Trazabilidad de clubes: cada parodia dice qué club real es y ninguna copa mete dos veces al mismo."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
from test_calendario import _e
from alpha_football import competiciones as CP
from alpha_football.data import internacional as I
from alpha_football.data.procedencia_clubes import BANCO, LIGAS, REAL, club_real
from alpha_football.paises import cargar_datos_liga


def test_todo_club_tiene_procedencia():
    for clave, clubes in LIGAS.items():
        lg = cargar_datos_liga(clave.replace('segunda_', ''), 2 if clave.startswith('segunda_') else 1)
        assert {e.nombre for e in lg.equipos} == set(clubes), clave
    assert set(BANCO) == set(I.DATOS_CHAMPIONS) | set(I.DATOS_LIBERTADORES)


def test_el_relleno_no_juega_en_ninguna_liga():
    en_ligas = {r for clubes in LIGAS.values() for r in clubes.values()}
    for nombre in I.RELLENO_CHAMPIONS + I.RELLENO_LIBERTADORES:
        assert club_real(nombre) not in en_ligas, nombre
    assert club_real('Lille Frio') in en_ligas and club_real('Club inventado') == 'Club inventado'


def test_ninguna_copa_repite_club_real():
    for tipo_liga in ('premier', 'francia', 'betplay', 'uruguay'):
        e = _e(tipo_liga)
        for copa, n in (('champions', 36), ('libertadores', 32)):
            reales = [club_real(c['nombre']) for c in CP.clasificados(e, copa)]
            assert len(reales) == n == len(set(reales)), (tipo_liga, copa)


def test_un_repetido_con_otro_nombre_no_entra():
    e = _e(); orig = CP._datos_intl
    CP._datos_intl = lambda t: (['Paris Saint-Germain Sin Champions', 'Lille Frio'] + orig(t)[0], orig(t)[1]) if t == 'champions' else orig(t)
    try:
        nombres = [c['nombre'] for c in CP.clasificados(e, 'champions')]
    finally:
        CP._datos_intl = orig
    assert 'Lille Frio' not in nombres and 'Paris Saint-Germain Sin Champions' not in nombres and len(nombres) == 36


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f(); print(f"  {n}: OK")
    print("OK test_procedencia_clubes")
