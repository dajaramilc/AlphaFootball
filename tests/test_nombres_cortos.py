"""El nombre corto de un club nunca sale cortado a mitad de palabra."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from alpha_football.models import Equipo   # noqa: E402


def corto(nombre, dado=''):
    e = Equipo.__new__(Equipo)
    e.nombre, e.nombre_corto = nombre, dado
    return e.corto


CASOS = {'Leicester Milagrito': 'Leicester', 'Middlesbrough-ugh': 'Middlesbrough-ugh', 'Valladolid Sin Fenomeno': 'Valladolid', 'City Rojo': 'City Rojo',
         'Deportivo Morrón': 'Deportivo Morrón', 'Tigre de Victoria B': 'Tigre de Victoria', 'Godoy Cruz y Raya': 'Godoy Cruz'}
for nombre, espera in CASOS.items():
    assert corto(nombre) == espera, (nombre, corto(nombre))
    assert corto(nombre, nombre[:14]) == espera                      # así venían escritos en las partidas de antes
assert corto('Manchester Billete', 'Man Billete') == 'Man Billete'   # el que se escribió a mano manda
print("nombres cortos: OK")
