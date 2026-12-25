# -*- coding: utf-8 -*-
"""Ningún club real en dos divisiones de la misma liga y medias por liga creíbles en la base. Guion suelto."""
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
from alpha_football.data.procedencia_clubes import LIGAS            # noqa: E402

with open('alpha_football_edited_db.json', 'rb') as f:
    CRUDA = f.read()
DB = json.loads(CRUDA)
# (mínimo, máximo) del promedio del mejor once de cada club de 1ª
ONCE = {'betplay': (63, 75), 'brasil': (70, 79), 'uruguay': (60, 74), 'ecuador': (60, 73)}


def test_ningun_club_real_en_dos_divisiones():
    for liga, clubes in LIGAS.items():
        if not liga.startswith('segunda_'):
            continue
        repetidos = set(LIGAS[liga[8:]].values()) & set(clubes.values())
        assert not repetidos, (liga, repetidos)
        for div in (liga, liga[8:]):
            if div in DB and liga in ('segunda_brasil', 'segunda_argentina'):   # en Europa la base renombra clubes
                assert {c['nombre'] for c in DB[div]} == set(LIGAS[div]), div
    print("  un club real, una división: OK")


def test_medias_creibles():
    for liga, (bajo, alto) in ONCE.items():
        for c in DB[liga]:
            once = sum(sorted((j['overall'] for j in c['jugadores']), reverse=True)[:11]) / 11
            assert bajo <= once <= alto, (liga, c['nombre'], round(once, 1))
            assert max(j['overall'] for j in c['jugadores']) <= (85 if c['nombre'] == 'Santos Dumont' else 81), c['nombre']   # Neymar
            puestos = [j['posicion'] for j in c['jugadores']]
            assert len(puestos) >= 18 and puestos.count('POR') >= 2 and {'DEF', 'MED', 'DEL'} <= set(puestos), c['nombre']
            nombres = [(j['nombre'], j['apellido']) for j in c['jugadores']]
            assert len(set(nombres)) == len(nombres), c['nombre']
    print("  medias y plantillas por liga: OK")


def test_base_de_fabrica_igual():
    with open('alpha_football/data/base_de_fabrica.json.gz', 'rb') as f:
        assert gzip.decompress(f.read()) == CRUDA
    print("  base de fábrica igual: OK")


if __name__ == '__main__':
    test_ningun_club_real_en_dos_divisiones()
    test_medias_creibles()
    test_base_de_fabrica_igual()
    print("OK")
