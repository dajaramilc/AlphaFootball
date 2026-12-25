"""Un club que cambia de nombre lo cambia también en las partidas y bases ya guardadas.
Uso: python tests/test_renombrados.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_presentacion_v410 as T
from alpha_football import identidad, rutas, save
from alpha_football.data import renombrados as R
from alpha_football.data.clasicos import es_clasico
from alpha_football.data.escudos_clubes import __dict__ as _ESCUDOS
from alpha_football.ui import menu, save_slots_screen as SS


def test_estructura():
    x = {'Manchester Desunido': [1, 'gana el Manchester Desunido 2-0'], 'n': None, 'c': 'Atlanta Desunida'}
    assert R.al_dia(x) == {'City Rojo': [1, 'gana el City Rojo 2-0'], 'n': None, 'c': 'Atlanta Desunida'}


def test_partida_vieja():
    e = T.estado_carrera()
    u = next(q for q in e['liga'].equipos if q.nombre == 'City Rojo')
    assert u.nombre_corto == 'City Rojo' and es_clasico(u, e['mi_equipo'])
    assert any('City Rojo' in t for t in _ESCUDOS.values() if isinstance(t, dict))
    assert identidad.de('City Rojo') != identidad.de('Un club inventado')
    u.nombre, u.nombre_corto = 'Manchester Desunido', 'Man Desunido'
    for p in e['liga'].calendario:          # el calendario guarda el código del club
        p.local_id = 'manchester_desunido' if p.local_id == 'city_rojo' else p.local_id
        p.visitante_id = 'manchester_desunido' if p.visitante_id == 'city_rojo' else p.visitante_id
    e['mi_equipo'].rival = 'Manchester Desunido'
    e['datos_carrera'] = {'rivales': {'Manchester Desunido': {'pj': 3}}}
    ruta = os.path.join(tempfile.mkdtemp(), 'vieja.json')
    save.guardar_partida(SS.estado_juego_actual(e), ruta)
    f = {}
    assert menu._aplicar_estado_cargado(f, save.cargar_partida(ruta))
    assert any(q.nombre == q.nombre_corto == 'City Rojo' for q in f['liga'].equipos)
    ids = {q.id for q in f['liga'].equipos}
    assert all({p.local_id, p.visitante_id} <= ids for p in f['liga'].calendario)
    assert f['mi_equipo'].rival == 'City Rojo' and f['datos_carrera']['rivales']['City Rojo']['pj'] == 3
    save.guardar_partida(SS.estado_juego_actual(f), ruta)
    assert not R.hay_viejos(Path(ruta).read_bytes())


def test_santos_en_primera():
    from alpha_football.data import brasil, segunda_brasil
    assert R.texto('Santos Dumont B empata; Santos Dumont Bravo') == 'Santos Dumont empata; Santos Dumont Bravo'
    una, dos = brasil.get_liga(), segunda_brasil.get_liga()
    santos = next(q for q in una.equipos if q.nombre == 'Santos Dumont')
    assert len(una.equipos) == len(dos.equipos) == 12 and any(q.nombre == 'Vasco da Goma' for q in dos.equipos)
    mejor = max(santos.jugadores, key=lambda j: j.overall)
    assert mejor.nombre == 'Neymar' and mejor.overall == 85


def test_real_vardrid():
    for viejo in ('Real Madriz', 'Real Vadrid'):
        assert R.texto(f'{viejo} golea') == 'Real Vardrid golea'
    assert R.texto('R. Madriz') == 'R. Vardrid' and R.texto('Patetico de Madriz') == 'Patetico de Madriz'
    from alpha_football.data import laliga
    assert [q.nombre for q in laliga.get_liga().equipos].count('Real Vardrid') == 1


def test_base_editada():
    carpeta = Path(tempfile.mkdtemp())
    base = carpeta / rutas.BASE_EDITADA
    base.write_text(json.dumps({'premier': [{'nombre': 'Manchester Desunido', 'balance': 7}]}), encoding='utf-8')
    assert rutas.renombrar_clubes(carpeta)
    assert json.loads(base.read_text(encoding='utf-8')) == {'premier': [{'nombre': 'City Rojo', 'balance': 7}]}
    assert not rutas.renombrar_clubes(carpeta) and not rutas.renombrar_clubes(carpeta / 'no_existe')


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f()
            print('OK', nombre)
