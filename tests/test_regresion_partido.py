# -*- coding: utf-8 -*-
"""Regresiones de la zona de partido y temporada."""
import os
import subprocess
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, RAIZ)

from alpha_football import directiva as D

HUELLA_POOL = """
import logging, random; logging.disable(logging.CRITICAL)
random.seed(0)    # data/internacional reparte atributos con el azar global: fijo, se mide solo el envejecimiento
from alpha_football import competiciones as C
p = C._pool({'temporada': 4}, 'champions')
print(sum(j.overall * (i + 1) for i, j in enumerate(j for n in sorted(p) for j in p[n].jugadores)))
"""


def _huella(semilla: str) -> str:
    env = dict(os.environ, PYTHONHASHSEED=semilla, PYTHONPATH=RAIZ)
    return subprocess.run([sys.executable, '-c', HUELLA_POOL], cwd=RAIZ, env=env, check=True,
                          capture_output=True, text=True, timeout=120).stdout.split()[-1]


def test_clubes_internacionales_iguales_en_cada_arranque():
    assert _huella('1') == _huella('2'), "las medias de los clubes de copa cambian al reabrir el juego"


class _Obj:
    pass


def test_espaldarazo_en_rojo_no_quita_dinero():
    mi = _Obj()
    mi.balance, mi.id, mi.nombre = -10_000_000, 1, 'X'
    liga = _Obj()
    liga.jornada_actual, liga.num_jornadas, liga.calendario, liga.equipos = 1, 22, [], [mi]
    obj = {'temporada': 1, 'pos_max': 8, 'presupuesto_ref': -10_000_000, 'tope_salarial': 20_000_000,
           'saldo_minimo': 0, 'texto': 'x'}
    estado = {'temporada': 1, 'liga': liga, 'mi_equipo': mi, 'datos_carrera': {'objetivo': obj, 'calif_dt': 60}}
    assert not any(o['disponible'] for o in D.opciones_espaldarazo(estado))
    ok, _msg = D.pedir_espaldarazo(estado, 2)
    assert not ok and mi.balance == -10_000_000 and obj['pos_max'] == 8 and not obj.get('espaldarazo')


TESTS = [test_clubes_internacionales_iguales_en_cada_arranque, test_espaldarazo_en_rojo_no_quita_dinero]

if __name__ == '__main__':
    fallos = 0
    for t in TESTS:
        try:
            t()
            print(f"OK   {t.__name__}")
        except Exception as e:
            fallos += 1
            print(f"FAIL {t.__name__}: {e!r}")
    print(f"{len(TESTS) - fallos}/{len(TESTS)}")
    sys.exit(1 if fallos else 0)
