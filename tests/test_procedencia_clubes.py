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
    assert not {club_real(n) for n in list(I.DATOS_CHAMPIONS) + list(I.DATOS_LIBERTADORES)} & en_ligas
    assert club_real('Club inventado') == 'Club inventado'


def test_el_editor_no_repite_en_las_copas():
    """Una base vieja con clubes de liga metidos en las copas: quedan solo los de relleno, con lo editado."""
    import json
    from alpha_football.ui import editor_datos as D
    fabrica = json.loads(D.base_de_fabrica())
    editado = {**fabrica['champions'][0], 'ciudad': 'Mi ciudad'}
    vieja = {'champions': [{'nombre': 'Bayerna de Munich', 'jugadores': []}, editado], 'libertadores': []}
    D._backfill_internacionales(vieja)
    for db in (fabrica, vieja):
        assert [c['nombre'] for c in db['champions']] == list(I.DATOS_CHAMPIONS)
        assert [c['nombre'] for c in db['libertadores']] == list(I.DATOS_LIBERTADORES)
    assert vieja['champions'][0]['ciudad'] == 'Mi ciudad'


def test_los_nombres_viejos_pasan_al_de_su_liga():
    from alpha_football.data import renombrados
    en_ligas = {n for clubes in LIGAS.values() for n in clubes}
    for viejo in ('Paris Saint-Germain Sin Champions', 'Lille Frio', 'Peñaroloso', 'Boca Amargo'):
        assert renombrados.texto(viejo) in en_ligas, viejo


def test_ninguna_copa_repite_club_real():
    for tipo_liga in ('premier', 'francia', 'betplay', 'uruguay'):
        e = _e(tipo_liga)
        for copa, n in (('champions', 36), ('libertadores', 32)):
            reales = [club_real(c['nombre']) for c in CP.clasificados(e, copa)]
            assert len(reales) == n == len(set(reales)), (tipo_liga, copa)


def test_un_repetido_con_otro_nombre_no_entra():
    e = _e(); orig = CP._datos_intl
    CP._datos_intl = lambda t: (['Bayerna de Munich', 'Lila'] + orig(t)[0], orig(t)[1]) if t == 'champions' else orig(t)
    try:
        nombres = [c['nombre'] for c in CP.clasificados(e, 'champions')]
    finally:
        CP._datos_intl = orig
    assert nombres.count('Bayerna de Munich') <= 1 and nombres.count('Lila') <= 1 and len(nombres) == 36


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f(); print(f"  {n}: OK")
    print("OK test_procedencia_clubes")
