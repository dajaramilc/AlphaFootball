"""Nombres de los estadios: todos los clubes, la marca por contrato, renombrar y partidas viejas."""
import sys, os, glob, json, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import importlib
import logging
logging.disable(logging.DEBUG)

from alpha_football import club_propio, correo, estadios as E, finanzas, logros, noticias, patrocinios as P, save
from alpha_football.data.estadios_nombres import NOMBRES
from test_auditoria_logica import _base


def _estado(idx=1):
    e = _base('laliga', idx)
    e['datos_carrera'] = {}
    return e


def test_todos_los_clubes():
    clubes = set()
    for ruta in glob.glob('alpha_football/data/*.py'):
        m = importlib.import_module('alpha_football.data.' + os.path.basename(ruta)[:-3])
        if hasattr(m, 'DATOS') and isinstance(m.DATOS, dict):
            clubes |= set(m.DATOS)

    def mirar(o):
        if isinstance(o, dict):
            if 'jugadores' in o and 'nombre' in o:
                clubes.add(o['nombre'])
                return
            o = list(o.values())
        if isinstance(o, list):
            for v in o:
                mirar(v)
    base = json.load(open('alpha_football_edited_db.json', encoding='utf-8'))
    mirar([v for k, v in base.items() if k not in ('_ligas', '_otros')])
    faltan = sorted(c for c in clubes if c not in NOMBRES)
    assert not faltan, f"sin nombre: {faltan}"
    largos = [(c, n) for c, n in NOMBRES.items()                       # el de París lo fijó Diego (25)
              if not 0 < len(n) <= E.MAX and c != 'Paris Saint-Gayman']
    assert not largos, largos


def test_marca_con_el_contrato():
    e = _estado()
    mi = e['mi_equipo']
    assert mi.nombre == 'FC Farcelona', mi.nombre
    assert E.partes(e, mi) == ('Spotifai', 'Camp Noob') and E.nombre(e, mi) == 'Spotifai Camp Noob'
    antes = finanzas.popularidad(e)
    mi.balance = 10 ** 10
    assert P.rescindir(e, 'estadio')[0]
    assert E.nombre(e, mi) == 'Camp Noob'
    assert finanzas.popularidad(e) > antes
    assert any('Camp Noob' in n['titular'] for n in noticias.lista(e))
    assert correo.bandeja(e)
    una = finanzas.popularidad(e)
    o = P.generar_ofertas(e, 'estadio')[0]
    assert P.firmar(e, o['id'])[0]
    assert E.nombre(e, mi) == f"{o['marca']} Camp Noob"
    assert finanzas.popularidad(e) == una, "solo una reacción por temporada"
    e['datos_carrera']['patrocinios']['contratos']['estadio']['anios'] = 1
    P.cierre_contratos(e)
    assert E.nombre(e, mi) == 'Camp Noob'


def test_renombrar_y_no_imitar():
    e = _estado()
    mi = e['mi_equipo']
    for malo in ('Spotifai', 'Camp spotifai', 'Spotify Park', 'SPOT IFAI', 'Sp0tifa1', 'x' * 23):
        assert not E.renombrar(e, malo)[0], malo
    assert E.nombre(e, mi) == 'Spotifai Camp Noob'
    ok, msg = E.renombrar(e, '  La   Cueva  ')
    assert ok and E.nombre(e, mi) == 'Spotifai La Cueva', msg
    assert 'padrino_cemento' in logros.logros(e)['obtenidos']
    assert E.renombrar(e, '')[0] and E.nombre(e, mi) == 'Spotifai Camp Noob'
    otro = e['liga'].equipos[0]
    assert not E.puede_renombrar(e, otro) and E.puede_renombrar(e, mi)
    assert not E.puede_renombrar(dict(e, torneo_libre=True), mi)


def test_cambio_de_club():
    e = _estado()
    viejo = e['mi_equipo']
    E.renombrar(e, 'La Cueva')
    nuevo = e['liga'].equipos[0]
    e['mi_equipo'] = nuevo
    assert E.partes(e, viejo)[1] == 'La Cueva'
    assert E.renombrar(e, 'El Nido')[0]
    assert E.partes(e, viejo)[1] == 'La Cueva' and E.partes(e, nuevo)[1] == 'El Nido'


def test_club_propio():
    e = _estado()
    mi = e['mi_equipo']
    mi.nombre, mi.identidad = 'Club Inventado', {'estadio': 'La Olla'}
    e['datos_carrera']['club_propio'] = {'nombre': mi.nombre, 'estadio': 'La Olla', 'historia': 'barrio',
                                         'params': {}, 'pais': 'espana'}
    assert E.propio_original(mi) == 'La Olla' and E.partes(e, mi)[1] == 'La Olla'


def test_partida_vieja_y_rara():
    e = {'mi_equipo': None}
    assert E.nombre(e, None) and E.nombre(None, None)
    e = _estado()
    e.pop('datos_carrera')
    assert E.nombre(e, e['mi_equipo']).endswith('Camp Noob')


def test_guardar_y_cargar():
    e = _estado()
    E.renombrar(e, 'La Cueva')
    with tempfile.TemporaryDirectory() as d:
        from alpha_football.ui.save_slots_screen import estado_juego_actual
        save.guardar_partida(estado_juego_actual(e), os.path.join(d, "slot_1.json"))
        c = save.cargar_slot(1, carpeta=d).to_dict()
    assert c['datos_carrera']['estadio_nombre'] == e['datos_carrera']['estadio_nombre']
    e2 = dict(e, datos_carrera=c['datos_carrera'])
    assert E.nombre(e2, e2['mi_equipo']) == 'Spotifai La Cueva'


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f()
            print('OK', nombre)
