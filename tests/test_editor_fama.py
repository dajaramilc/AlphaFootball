"""Editor: estatus de jugadores y técnicos (historia, cariño, de la casa y huella)."""
import os
import sys
from types import SimpleNamespace

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import edicion as ED, estatus as ES, entrenadores as EN
from alpha_football.models import Equipo, Jugador


def _jugador(i=1, **kw):
    base = dict(nombre="Ana", apellido=f"Prueba{i}", posicion="MED", ataque=70, defensa=70,
                fisico=70, tecnica=70, mental=70, moral=70, id=i, edad=27)
    base.update(kw)
    return Jugador(**base).to_dict()


def _club(nombre="Club A", jugadores=None, **kw):
    d = {'nombre': nombre, 'ciudad': 'Ciudad', 'estrellas': 3.0, 'estilo_dt': 'cruyffismo',
         'balance': 1_000_000, 'jugadores': list(jugadores or [])}
    d.update(kw)
    return d


def test_fijar_y_volver_a_fabrica_cada_campo():
    j = _jugador(1)
    assert ED.fijar({}, 'jugadores', j, 'historia', 94) == ''
    assert j['legado'] == 94 and j['legado_fijo'] is True
    assert ED.valor({}, 'jugadores', j, 'historia') == 94
    assert ED.editado({}, 'jugadores', j, 'historia')
    assert ED.fijar({}, 'jugadores', j, 'historia', None) == ''
    assert ED.valor({}, 'jugadores', j, 'historia') is None
    assert not ED.editado({}, 'jugadores', j, 'historia')
    assert 'legado_fijo' not in j and j.get('legado') == 0.0 and '_fabrica' not in j

    jn = _jugador(2, legado=12.5)
    assert ED.fijar({}, 'jugadores', jn, 'historia', 88) == ''
    assert ED.fijar({}, 'jugadores', jn, 'historia', None) == ''
    assert jn['legado'] == 12.5 and 'legado_fijo' not in jn and '_fabrica' not in jn

    j0 = {k: v for k, v in _jugador(3).items()
          if k not in ('legado', 'legado_fijo', 'carino_extra', 'carino_de')}
    assert ED.fijar({}, 'jugadores', j0, 'historia', 0) == ''
    assert ED.valor({}, 'jugadores', j0, 'historia') == 0
    assert ED.editado({}, 'jugadores', j0, 'historia')
    assert ED.fijar({}, 'jugadores', j0, 'historia', None) == ''
    assert 'legado' not in j0 and 'legado_fijo' not in j0 and '_fabrica' not in j0

    for v in (40, 20, -20, -40):
        assert ED.fijar({}, 'jugadores', j, 'carino', v) == ''
        assert j['carino_extra'] == v and ED.valor({}, 'jugadores', j, 'carino') == v
        assert ED.editado({}, 'jugadores', j, 'carino')
        assert ED.fijar({}, 'jugadores', j, 'carino', None) == ''
        assert 'carino_extra' not in j and ED.valor({}, 'jugadores', j, 'carino') is None

    assert ED.fijar({}, 'jugadores', j, 'de_casa', True) == ''
    assert j.get('de_casa') is True and ED.valor({}, 'jugadores', j, 'de_casa') is True
    assert ED.editado({}, 'jugadores', j, 'de_casa')
    assert ED.fijar({}, 'jugadores', j, 'de_casa', None) == ''
    assert 'de_casa' not in j and ED.valor({}, 'jugadores', j, 'de_casa') is None

    campos = {c['clave']: c for c in ED.campos({}, 'jugadores', 'fama', _jugador(4))}
    assert campos['historia']['rotulo'] == "Lugar en la historia"
    assert campos['historia']['tipo'] == 'opcion'
    assert campos['historia']['vacio'].startswith("Automático: ")
    assert [o[0] for o in campos['historia']['opciones']] == [99, 94, 88, 80, 68, 52, 34, 0]
    assert campos['carino']['rotulo'] == "Cariño de la hinchada"
    assert [o[0] for o in campos['carino']['opciones']] == [40, 20, -20, -40]
    assert campos['de_casa']['rotulo'] == "Formado en el club"
    assert ('fama', 'Estatus') in ED.paginas('jugadores') and ('fama', 'Estatus') in ED.paginas('dts')
    ney = _jugador(5, nombre='Neymar', apellido='Duro-en-fiesta')
    c_ney = {c['clave']: c for c in ED.campos({}, 'jugadores', 'fama', ney)}
    assert c_ney['historia']['vacio'] == "Automático: Leyenda mundial"

    club = {'nombre': 'Club A', 'jugadores': []}
    assert ED.fijar({}, 'dts', club, 'huella', 95) == ''
    assert club['extras']['dt_huella'] == 95
    assert ED.valor({}, 'dts', club, 'huella') == 95 and ED.editado({}, 'dts', club, 'huella')
    assert ED.fijar({}, 'dts', club, 'huella', None) == ''
    assert 'extras' not in club and ED.valor({}, 'dts', club, 'huella') is None

    libre = {'nombre': 'Libre Uno', 'estilo': 'cruyffismo', 'calif': 60}
    assert ED.fijar({}, 'dts', libre, 'huella', 88) == ''
    assert libre['huella'] == 88 and ED.valor({}, 'dts', libre, 'huella') == 88
    assert ED.fijar({}, 'dts', libre, 'huella', None) == ''
    assert 'huella' not in libre and ED.valor({}, 'dts', libre, 'huella') is None
    c_dt = {c['clave']: c for c in ED.campos({}, 'dts', 'fama', club)}
    assert c_dt['huella']['rotulo'] == "Como jugador fue"
    assert [o[0] for o in c_dt['huella']['opciones']] == [95, 88]


def test_historia_cero_quita_leyenda_y_no_suma_oro_viejo():
    ney = Jugador(nombre='Neymar', apellido='Duro-en-fiesta', posicion='DEL', ataque=85,
                  defensa=50, fisico=75, tecnica=88, mental=80, id=50, edad=30)
    assert ES.historia(ney) == 97.0 and ES.trato(ney) == "la leyenda mundial"
    ney.legado, ney.legado_fijo = 0, True
    assert ES.historia(ney) == 0.0
    assert ES.trato(ney) != "la leyenda mundial" and "leyenda" not in ES.trato(ney)

    flojo = Jugador('Ana', 'Prueba', 'MED', 48, 48, 48, 48, 48, id=51, edad=27)
    flojo.legado, flojo.legado_fijo = 0, True
    eq = Equipo('Club A', 'X', 3.0, 'cruyffismo', 1_000_000, [flojo])
    liga = SimpleNamespace(equipos=[eq], division=1, tipo='premier')
    oro = [{'ganador': {'nombre': flojo.nombre_completo}} for _ in range(3)]
    estado = {'temporada': 1, 'datos_carrera': {'balon_oro': oro}}
    ES.cerrar_temporada(estado, [liga], [eq.nombre])
    assert flojo.legado == 0

    crecido = Jugador('Ana', 'Crece', 'DEL', 80, 60, 75, 80, 70, id=52, edad=28)
    crecido.legado, crecido.legado_fijo = 94, True
    eq2 = Equipo('Club B', 'X', 3.0, 'cruyffismo', 1_000_000, [crecido])
    liga2 = SimpleNamespace(equipos=[eq2], division=1, tipo='premier')
    ES.cerrar_temporada({'temporada': 1, 'datos_carrera': {}}, [liga2], [eq2.nombre])
    assert crecido.legado > 94 and crecido.legado_fijo is True


def test_historia_fija_94_vuelve_leyenda_mundial_y_sobrevive_guardado():
    d = _jugador(60, ataque=58, defensa=58, fisico=58, tecnica=58, mental=58)
    assert ED.fijar({}, 'jugadores', d, 'historia', 94) == ''
    j = Jugador.from_dict(d)
    assert j.legado_fijo is True and j.legado == 94
    assert ES.trato(j) == "la leyenda mundial"
    r = Jugador.from_dict(j.to_dict())
    assert r.legado_fijo is True and r.legado == 94 and r.carino_extra == 0 and r.carino_de == ''
    assert ES.trato(r) == "la leyenda mundial"


def test_carino_extra_suma_en_su_club_y_deja_de_contar_en_otro():
    j = Jugador.from_dict(_jugador(70, ataque=60, defensa=60, fisico=60, tecnica=60, mental=60))
    j.canterano, j.carino_extra, j.carino_de = '', 0, ''
    otros = [Jugador.from_dict(_jugador(70 + i, ataque=75, defensa=75, fisico=75, tecnica=75, mental=75))
             for i in range(1, 5)]
    eq = Equipo('Club A', 'X', 3.0, 'cruyffismo', 1_000_000, [j] + otros)
    base = ES.carino(j, eq, {})
    j.carino_extra, j.carino_de = 30, eq.nombre
    sube = ES.carino(j, eq, {})
    assert sube > base and sube == min(100, base + 30)
    otro = Equipo('Club B', 'X', 3.0, 'cruyffismo', 1_000_000, [j] + otros)
    j.carino_extra = 0
    base_otro = ES.carino(j, otro, {})
    j.carino_extra = 30
    assert ES.carino(j, otro, {}) == base_otro

    d = _jugador(71, carino_extra=25)
    d['carino_de'] = ''
    e = Equipo.from_dict(_club(nombre='Club X', jugadores=[d]))
    assert e.jugadores[0].carino_de == 'Club X'
    d2 = dict(d, carino_de='Viejo Club')
    e2 = Equipo.from_dict(_club(nombre='Club X', jugadores=[d2]))
    assert e2.jugadores[0].carino_de == 'Viejo Club'


def test_de_casa_llega_como_canterano_con_el_nombre_del_club():
    d = _jugador(80)
    d['canterano'] = ''
    d['de_casa'] = True
    e = Equipo.from_dict(_club(nombre='Club Casa', jugadores=[d]))
    j = e.jugadores[0]
    assert j.canterano == 'Club Casa' and not hasattr(j, 'de_casa')

    d2 = _jugador(81, canterano='')
    assert ED.fijar({}, 'jugadores', d2, 'de_casa', True) == ''
    e2 = Equipo.from_dict(_club(nombre='Club Dos', jugadores=[d2]))
    assert e2.jugadores[0].canterano == 'Club Dos'

    d3 = _jugador(82, canterano='Otro Club')
    d3['de_casa'] = True
    e3 = Equipo.from_dict(_club(nombre='Club Tres', jugadores=[d3]))
    assert e3.jugadores[0].canterano == 'Otro Club'


def test_huella_en_dt_de_club_y_libre():
    club = _club(nombre='Club DT', jugadores=[])
    assert ED.fijar({}, 'dts', club, 'huella', 95) == ''
    eq = Equipo.from_dict(club)
    assert eq.extras.get('dt_huella') == 95
    assert Equipo.from_dict(_club(nombre='Club Malo', extras={'dt_huella': 150})).extras == {}
    assert Equipo.from_dict(_club(nombre='Club Malo', extras={'dt_huella': 'x'})).extras == {}

    libre = {'nombre': 'Libre Huella', 'estilo': 'cruyffismo', 'calif': 60}
    assert ED.fijar({}, 'dts', libre, 'huella', 88) == ''

    from alpha_football.ui.menu import load_league_teams, _ligas_por_division
    liga = load_league_teams('premier')
    mi = liga.equipos[0]
    equipo = liga.equipos[1]
    equipo.extras = {'dt_huella': 95}
    primeras, segunda = _ligas_por_division(liga, {}, {})
    e = {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
         'primera_division': primeras, 'segunda_division': segunda, 'datos_carrera': {}}
    orig = EN._dts_libres_editor
    EN._dts_libres_editor = lambda: [dict(libre)]
    try:
        EN.asegurar_dts(e)
        dt = EN.dt_de(e, equipo)
        assert dt['ex_jugador'] is True and dt['huella'] == 95
        assert ES.trato(dt) == "la leyenda mundial"
        fl = next(x for x in EN.dts(e)['libres'] if x['nombre'] == 'Libre Huella')
        assert fl['ex_jugador'] is True and fl['huella'] == 88
        assert ES.trato(fl) == "el mito"
    finally:
        EN._dts_libres_editor = orig


def test_ficha_sin_nada_nuevo_da_el_mismo_dict_de_equipo():
    old = _jugador(90)
    for k in ('legado', 'legado_fijo', 'carino_extra', 'carino_de'):
        old.pop(k, None)
    e_old = Equipo.from_dict(_club(nombre='Club Viejo', jugadores=[old]))
    j = e_old.jugadores[0]
    assert j.legado_fijo is False and j.carino_extra == 0 and j.carino_de == '' and j.canterano == ''
    nuevo = dict(old, legado=0.0, legado_fijo=False, carino_extra=0, carino_de='')
    e_new = Equipo.from_dict(_club(nombre='Club Viejo', jugadores=[nuevo]))
    assert e_old.to_dict() == e_new.to_dict()


def test_datos_danados_no_rompen():
    d = _jugador(100)
    d.update(legado='roto', legado_fijo='texto', carino_extra='abc', carino_de=None)
    j = Jugador.from_dict(d)
    assert j.nombre == 'Ana' and j.legado == 0.0 and j.legado_fijo is False
    assert j.carino_extra == 0 and j.carino_de == ''

    d2 = _jugador(101)
    d2.update(legado=250, carino_extra=500, carino_de='Club A', de_casa='texto')
    j2 = Equipo.from_dict(_club(nombre='Club A', jugadores=[d2])).jugadores[0]
    assert j2.legado == 100.0 and j2.carino_extra == 40 and j2.carino_de == 'Club A'
    assert j2.canterano == ''

    d3 = _jugador(102)
    d3.update(legado=-50, carino_extra=-500, carino_de=123, de_casa=True)
    j3 = Equipo.from_dict(_club(nombre='Club B', jugadores=[d3])).jugadores[0]
    assert j3.legado == 0.0 and j3.carino_extra == -40 and j3.carino_de == 'Club B'
    assert j3.canterano == 'Club B'

    d4 = _jugador(103)
    d4.update(legado_fijo=1, legado=0)
    j4 = Jugador.from_dict(d4)
    assert j4.legado_fijo is True and ES.historia(j4) == 0.0

    for malo in ('mucho', 150, -3, None, True):
        assert Equipo.from_dict(_club(nombre='Club X', extras={'dt_huella': malo})).extras == {}


def test_devolver_un_puesto_sin_editar_no_borra_nada():
    j = _jugador(1)
    antes = dict(j)
    assert ED.fijar({}, 'jugadores', j, 'puesto', None) == ''
    assert j == antes
    ED.fijar({}, 'jugadores', j, 'historia', 94)
    ED.fijar({}, 'jugadores', j, 'puesto', None)
    assert j['posicion'] == 'MED' and ED.valor({}, 'jugadores', j, 'historia') == 94


def test_el_pasado_viaja_con_el_tecnico():
    from alpha_football.ui import editor_datos as D
    club, db = _club(dt_nombre="Pepe Prueba", dt_calif=70), {'_dts_libres': []}
    ED.fijar(db, 'dts', club, 'huella', 95)
    D.quitar_dt(db, club)
    assert db['_dts_libres'][0]['huella'] == 95 and ED.valor(db, 'dts', club, 'huella') is None
    D.asignar_dt(db, club, 0)
    assert ED.valor(db, 'dts', club, 'huella') == 95


def test_un_libre_no_tiene_hinchada():
    j = _jugador(1)
    assert [c['clave'] for c in ED.campos({'_libres': [j]}, 'jugadores', 'fama', j)] == ['historia', 'lider']
    assert len(ED.campos({}, 'jugadores', 'fama', j)) == 4


def test_la_regla_de_camisetas_manda():
    from alpha_football import paises
    eq, viejo = Equipo.from_dict(_club(jugadores=[_jugador(1)])), paises._overrides
    try:
        normal = ES.aporte(97, eq)
        for pct in (0, 200):
            paises._overrides = lambda clave='ligas', pct=pct: {'camisetas': pct} if clave == 'reglas' else {}
            assert abs(ES.aporte(97, eq) - normal * pct / 100) < 1e-9
    finally:
        paises._overrides = viejo


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fallos = 0
    for t in TESTS:
        try:
            t()
            print("ok", t.__name__)
        except Exception as ex:
            fallos += 1
            import traceback
            traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fallos}/{len(TESTS)} tests pasaron")
    if fallos:
        sys.exit(1)
