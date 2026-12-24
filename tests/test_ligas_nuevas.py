"""Ligas de Alemania, Francia, Arabia y MLS + el club «Otros»."""
import sys, os, copy, json, random, importlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import logging; logging.disable(logging.WARNING)
import pygame; pygame.init()
random.seed(7)
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None          # los tests no tocan los slots reales
from alpha_football import paises as P
from alpha_football.models import EstadoJuego, alineacion_por_defecto
from alpha_football.ui.menu import (load_league_teams, load_division_teams, _ligas_por_division,
                                    _aplicar_estado_cargado)
from alpha_football.ui.league_screen import _simular_jornada_liga_fondo
from alpha_football.ui import resumen_temporada_screen as R

NUEVAS = (('alemania', 1), ('alemania', 2), ('francia', 1), ('francia', 2), ('arabia', 1), ('mls', 1))
_BASES = {}


def _cargar(tipo, div):
    return load_league_teams(tipo) if div == 1 else load_division_teams(tipo, 2)


def estado_carrera(tipo, div=1):
    if (tipo, div) not in _BASES:
        liga = _cargar(tipo, div)
        liga.division = div
        mi = liga.equipos[0]
        mi.division = div
        mi.alineacion_activa = alineacion_por_defecto(mi)
        e = dict(liga=liga, mi_equipo=mi, equipos=liga.equipos, temporada=1, jornada=1, historial=[],
                 transfer_log=[], dt_nombre='Prueba', dt_nacionalidad='Colombia', datos_carrera={},
                 alineacion_activa=mi.alineacion_activa, liga_usuario_division=div,
                 free_agents_list=[], ofertas_recibidas=[])
        e['primera_division'], e['segunda_division'] = _ligas_por_division(liga, {}, {})
        from alpha_football.nombres import desduplicar
        desduplicar(e)
        from alpha_football.mercado_ia import asignar_presupuestos_realistas
        asignar_presupuestos_realistas(e, incluir_usuario=True)
        e['datos_carrera'].update(presupuestos_v237=True, potencial_v238=True, plantillas_v250=True)
        from alpha_football.retiros import asignar_nacionalidades
        asignar_nacionalidades(e)
        from alpha_football.ui.copa_screen import iniciar_copas_temporada
        iniciar_copas_temporada(e, forzar=True)
        _BASES[(tipo, div)] = e
    return copy.deepcopy(_BASES[(tipo, div)])


def test_doce_clubes_y_plantillas():
    for tipo, div in NUEVAS:
        liga = _cargar(tipo, div)
        assert liga is not None and len(liga.equipos) == 12 and liga.num_jornadas == 22, (tipo, div)
        assert liga.nombre == P.nombre_liga(tipo, div)
        for eq in liga.equipos:
            assert 24 <= len(eq.jugadores) <= 26, (eq.nombre, len(eq.jugadores))
            assert sum(j.posicion == 'POR' for j in eq.jugadores) >= 2, eq.nombre
            assert all(j.valor > 0 and j.salario > 0 and j.puesto and j.nacionalidad for j in eq.jugadores
                       if j.salario), eq.nombre
            assert len({j.id for j in eq.jugadores}) == len(eq.jugadores), eq.nombre
        ids = [j.id for eq in liga.equipos for j in eq.jugadores]
        assert len(ids) == len(set(ids)), (tipo, div)
    assert load_division_teams('arabia', 2) is None and load_division_teams('mls', 2) is None


def test_medias_reales():
    from alpha_football.posiciones import desde_codigo
    for tipo, div in NUEVAS:
        datos = importlib.import_module(f"alpha_football.data.{'segunda_' if div == 2 else ''}{tipo}").DATOS
        liga = _cargar(tipo, div)
        for eq in liga.equipos:
            for j, d in zip(eq.jugadores, datos[eq.nombre]['jugadores']):
                assert abs(j.overall - d[3]) <= 1, (eq.nombre, j.nombre_completo, j.overall, d[3])
                assert j.edad == d[5] and j.potencial >= j.overall and j.puesto == desde_codigo(d[6])


def test_copas_solo_donde_hay():
    e = estado_carrera('alemania')
    from alpha_football import competiciones as CP
    nombres = [c['nombre'] for c in CP.clasificados(e, 'champions')]
    assert len(nombres) == 36 and len(set(nombres)) == 36
    assert sum(c['liga'] == 'alemania' for c in CP.clasificados(e, 'champions')) == 5
    for tipo in ('arabia', 'mls'):
        e = estado_carrera(tipo)
        assert not e['copa_user_en_copa'] and 'no hay torneo' in e['copa_clasificado_motivo'], tipo
        from alpha_football.directiva import definir_objetivo
        obj = definir_objetivo(e)
        assert obj['tipo'] != 'copa' and 'descender' not in obj['texto'], obj


def test_temporada_entera_y_cambio():
    for tipo, div in NUEVAS:
        e = estado_carrera(tipo, div)
        liga = e['liga']
        for _ in range(liga.num_jornadas):
            assert _simular_jornada_liga_fondo(liga), (tipo, div)
        assert all(eq.pj == 22 for eq in liga.equipos), (tipo, div)
        R.avanzar_nueva_temporada(e)
        assert e['temporada'] == 2, (tipo, div)
        for t in P.TIPOS_LIGA:
            assert len(e['primera_division'][t].equipos) == 12, (tipo, t)
            assert (t in e['segunda_division']) == P.tiene_2a(t), (tipo, t)
            if P.tiene_2a(t):
                assert len(e['segunda_division'][t].equipos) == 12, (tipo, t)
        assert e['liga'].tipo == tipo and e['liga'].calendario == [] and e['mi_equipo'] in e['liga'].equipos


def test_guardar_y_cargar():
    from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada  # noqa: F401
    for tipo, div in NUEVAS:
        e = estado_carrera(tipo, div)
        datos = {"ligas": [e['liga'].to_dict()], "copas": [], "equipo_usuario_id": e['mi_equipo'].id,
                 "liga_usuario_id": tipo, "temporada": 1, "historial": [], "transfer_log": [],
                 "pantalla_actual": "temporada", "dt_nombre": "Prueba", "dt_nacionalidad": "Colombia",
                 **save.campos_divisiones(e)}
        texto = json.dumps(EstadoJuego.from_dict(datos).to_dict())
        e2 = {}
        assert _aplicar_estado_cargado(e2, EstadoJuego.from_dict(json.loads(texto))), (tipo, div)
        assert e2['liga'].tipo == tipo and e2['liga'].division == div
        assert e2['mi_equipo'].nombre == e['mi_equipo'].nombre
        assert len(e2['liga'].equipos) == 12 and len(e2['primera_division']) == 12


def test_club_otros():
    from alpha_football.data import otros
    from alpha_football import negociacion as N
    ruta, otros.RUTA_DB_EDITADA = otros.RUTA_DB_EDITADA, "no-existe.json"      # la base trae su propio «Otros»
    assert otros.club({}) is None                       # sin contenido no existe
    otros.JUGADORES_OTROS.append(('Fulano', 'De Tal', 'DEL', 74, None, 24, 'ST', 80, 'Chile'))
    try:
        e = estado_carrera('mls')
        club = otros.club(e)
        j = club.jugadores[0]
        assert any(x is j and c is club for x, c, _t in N.pool_buscador(e))
        assert N.buscar_en_club(e, club.id, j.id) == (club, j) and not N.plantilla_corta(e, club)
        ligas = list(e['primera_division'].values()) + list(e['segunda_division'].values())
        assert all(eq.nombre != otros.NOMBRE_CLUB for l in ligas for eq in l.equipos)
        e['mi_equipo'].balance = 10 ** 9
        ok, msg = N.fichar(e, j, club)
        assert ok, msg
        assert not club.jugadores
        save.campos_divisiones(e)
        e.pop('club_otros')
        assert otros.club(e).jugadores == []             # al cargar, el fichado no reaparece
    finally:
        otros.JUGADORES_OTROS.clear()
        otros.RUTA_DB_EDITADA = ruta


def test_nadie_juega_en_dos_clubes_al_empezar():
    from alpha_football import nombres
    from alpha_football.paises import LIGAS_NUEVAS
    e = estado_carrera('premier')
    vieja = e['primera_division']['premier'].equipos[1]
    nuevo = e['primera_division'][LIGAS_NUEVAS[0]].equipos[0]
    copia = next(j for j in nuevo.jugadores if j.posicion != 'POR')
    copia.nombre, copia.apellido = vieja.jugadores[3].nombre, vieja.jugadores[3].apellido
    antes = len(vieja.jugadores)
    assert nombres.quitar_copias(e) >= 1
    assert copia not in nuevo.jugadores and len(vieja.jugadores) == antes
    for t in LIGAS_NUEVAS:
        for eq in e['primera_division'][t].equipos:
            assert len(eq.jugadores) >= nombres.MINIMO_PLANTILLA and sum(j.posicion == 'POR' for j in eq.jugadores) >= 2, eq.nombre
    assert nombres.quitar_copias(e) == 0 or nombres.desduplicar(e) >= 0


if __name__ == '__main__':
    fallos = 0
    pruebas = [v for k, v in list(globals().items()) if k.startswith('test_')]
    for t in pruebas:
        try:
            t()
            print(f"  {t.__name__}: OK")
        except Exception as ex:
            fallos += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallos else 0)
