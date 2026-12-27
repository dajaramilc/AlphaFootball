"""El techo de Neymar es 92 en la base, en las bases ya editadas y en las partidas empezadas."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json

from alpha_football.models import Jugador
from alpha_football.ui import editor_datos as D


def _en(db):
    return next(j for eqs in db.values() if isinstance(eqs, list) for e in eqs for j in e['jugadores'] if j['nombre'] == 'Neymar')


def test_base_y_partida():
    j = _en(json.loads(D.base_de_fabrica()))
    assert (j['overall'], j['potencial']) == (85, 92)
    assert Jugador.from_dict(j).potencial == 92
    assert Jugador.from_dict(dict(j, potencial=85)).potencial == 92          # la partida empezada
    assert Jugador.from_dict(dict(j, potencial=89)).potencial == 89          # lo que ponga el editor
    assert Jugador.from_dict(dict(j, nombre='Otro', potencial=85)).potencial == 85


def test_base_editada():
    db = json.loads(D.base_de_fabrica())
    _en(db)['potencial'] = 85
    D._backfill_potenciales(db)
    assert _en(db)['potencial'] == 92


if __name__ == '__main__':
    test_base_y_partida()
    test_base_editada()
    print('ok techo de Neymar')
