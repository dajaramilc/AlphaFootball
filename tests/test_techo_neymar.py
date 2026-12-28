"""El techo de Neymar es 92: en la base de fábrica y, una sola vez, en las bases ya editadas y las partidas empezadas."""
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alpha_football import rutas
from alpha_football.desarrollo import migrar_techo_neymar
from alpha_football.models import Jugador
from alpha_football.ui import editor_datos as D


def _en(db):
    return next(j for eqs in db.values() if isinstance(eqs, list) for e in eqs for j in e['jugadores'] if j['nombre'] == 'Neymar')


def test_base_de_fabrica():
    j = _en(json.loads(D.base_de_fabrica()))
    assert (j['overall'], j['potencial']) == (85, 92) and Jugador.from_dict(dict(j, potencial=85)).potencial == 85


def test_base_editada_una_sola_vez():
    with tempfile.TemporaryDirectory() as d:
        final = Path(d) / rutas.BASE_EDITADA
        db = json.loads(D.base_de_fabrica())
        for techo, queda in ((85, 92), (85, 85)):                  # la segunda vez ya lo decidió quien edita
            _en(db)['potencial'] = techo
            final.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding='utf-8')
            assert rutas.subir_techo_neymar(Path(d)) == (techo != queda)
            nueva = json.loads(final.read_text(encoding='utf-8'))
            assert _en(nueva)['potencial'] == queda
            _en(nueva)['potencial'] = techo
            assert nueva == db                                     # nada más cambió


def test_partida_empezada():
    j = Jugador.from_dict(dict(_en(json.loads(D.base_de_fabrica())), potencial=85))
    otro = Jugador.from_dict(dict(j.to_dict(), nombre='Otro'))
    migrar_techo_neymar([NS(jugadores=[otro, j])])
    assert (j.potencial, otro.potencial) == (92, 85)
    j.potencial = 85
    migrar_techo_neymar([[j]])                                     # libre, sin club
    assert j.potencial == 92
    j.potencial = 89
    migrar_techo_neymar([NS(jugadores=[j])])
    assert j.potencial == 89


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print('ok', nombre)
