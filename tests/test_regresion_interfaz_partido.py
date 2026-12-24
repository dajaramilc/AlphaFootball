# -*- coding: utf-8 -*-
"""Regresiones de la interfaz de partido y temporada."""
import logging
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, RAIZ)
logging.disable(logging.CRITICAL)

import pygame

pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save
from alpha_football.ui.menu import load_league_teams, _ligas_por_division
from alpha_football.models import alineacion_por_defecto
from alpha_football.ui import match_screen as M
from alpha_football.ui import resumen_temporada_screen as R
from alpha_football.ui.menu import _ligas_por_division


def estado_carrera():
    liga = load_league_teams('premier')
    mi = liga.equipos[0]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segunda = _ligas_por_division(liga, {}, {})
    return {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
            'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras,
            'segunda_division': segunda, 'datos_carrera': {}, 'historial': []}


def test_autoguardado_de_temporada_sin_slot_no_pisa_otra_partida():
    e = estado_carrera()                       # carrera nueva que nunca se guardó: sin slot_activo
    usados = []
    orig = save.guardar_en_slot, save.listar_slots
    save.guardar_en_slot = lambda estado, n, nombre, *a, **k: usados.append(n)
    save.listar_slots = lambda *a, **k: [{'nombre_partida': 'otra'}, None, None, None, None]
    try:
        R.avanzar_nueva_temporada(e)
    finally:
        save.guardar_en_slot, save.listar_slots = orig
    assert usados == [2] and e['slot_activo'] == 2, f"guardó en {usados}"


def test_partido_en_vivo_nuevo_no_hereda_restos_del_anterior():
    e = estado_carrera()
    a, b = e['liga'].equipos[0], e['liga'].equipos[1]
    e.update(match_mode='amistoso', amis_local=a, amis_visitante=b,
             sim_desarrollo_done=True, sim_penales_resuelto=True, sim_penales_sel=None,
             postpartido={'titulo': 'viejo'})
    pygame.event.clear()
    M.render(screen, e)
    assert 'sim_resultado' in e
    for k in ('sim_desarrollo_done', 'sim_penales_resuelto', 'sim_penales_sel', 'postpartido'):
        assert k not in e, f"quedó {k} del partido anterior"


TESTS = [test_autoguardado_de_temporada_sin_slot_no_pisa_otra_partida,
         test_partido_en_vivo_nuevo_no_hereda_restos_del_anterior]

if __name__ == '__main__':
    fallos = 0
    for t in TESTS:
        try:
            t()
            print(f"OK   {t.__name__}")
        except Exception as ex:
            fallos += 1
            print(f"FAIL {t.__name__}: {ex!r}")
    print(f"{len(TESTS) - fallos}/{len(TESTS)}")
    sys.exit(1 if fallos else 0)
