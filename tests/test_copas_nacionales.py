"""Copas nacionales: cuadro de los 12 países, fechas sin choques, premios y título, guardar a mitad, partida vieja,
paso de temporada, eliminación, campeón y la pantalla."""
import sys, os, random, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
from test_calendario import screen, key, _e   # noqa: E402  (deja save.guardar_en_slot sin efecto)
from alpha_football import calendario as CAL, competiciones as CP, copas_nacionales as N, correo as C
from alpha_football import directiva as D, simulacion as SIM
from alpha_football.paises import TIPOS_LIGA, nombre_copa


def _nueva(tipo='premier', semilla=1):
    e = _e(tipo)
    N.asegurar(e, random.Random(semilla))
    return e


def test_cuadro_completo_en_los_12_paises():
    e = _nueva()
    assert set(N.copas(e)) == set(TIPOS_LIGA)
    N.simular_todo(e, random.Random(2))
    for pais, c in N.copas(e).items():
        clubes = c['clubes']
        assert len(clubes) == (12 if pais in ('arabia', 'mls') else 24), pais
        rondas = c['rondas']
        previa = rondas[0]['partidos']
        assert rondas[0]['nombre'] == N.PREVIA and len(previa) == (4 if len(clubes) == 12 else 8)
        jugadores_previa = {n for p in previa for n in (p['local'], p['visitante'])}
        exentos = set(clubes) - jugadores_previa
        peor_exento = max((clubes[n][0], -clubes[n][1]) for n in exentos)
        assert all((clubes[n][0], -clubes[n][1]) >= peor_exento for n in jugadores_previa), "exentos: los mejores"
        assert all(clubes[n][0] == 1 for n in exentos), "con 12 en primera, los exentos son de primera"
        for a, b in zip(rondas[1:], rondas[2:]):
            assert len(b['partidos']) * 2 == len(a['partidos'])
            assert {n for p in b['partidos'] for n in (p['local'], p['visitante'])} == {p['ganador'] for p in a['partidos']}
        assert rondas[-1]['nombre'] == 'Final' and c['campeon'] == rondas[-1]['partidos'][0]['ganador']
        for r, ronda in enumerate(rondas):
            for p in ronda['partidos']:
                (dl, ml), (dv, mv) = clubes[p['local']], clubes[p['visitante']]
                if r < len(rondas) - 1:
                    assert dl > dv or (dl == dv and ml <= mv), "en casa juega el de menos cartel"
                if p['gl'] == p['gv']:
                    assert p['penales']['a'] != p['penales']['b']
    assert len(N.historial(e)) == 12


def test_nombres_por_pais_y_editables():
    nombres = [nombre_copa(f"nac_{p}") for p in TIPOS_LIGA]
    assert len(set(nombres)) == 12 and all(0 < len(n) <= 24 and not n.startswith('nac_') for n in nombres)
    from alpha_football.ui import edit_screen, editor_datos
    assert 'copa:nac_premier' in edit_screen.claves_ligas()
    db = {}
    editor_datos.fijar_nombre_copa(db, 'nac_premier', 'Copa Prueba')
    assert editor_datos.nombre_de_copa(db, 'nac_premier') == 'Copa Prueba'


def test_sin_choques_de_fecha():
    for tipo, inter in (('premier', 'champions'), ('betplay', 'libertadores')):
        e = _e(tipo)
        CP.iniciar_temporada(e, random.Random(3))
        N.asegurar(e, random.Random(3))
        ocupadas = set(CP.copa(e, inter)['fechas_jornada'])
        for c in N.copas(e).values():
            if N.calendario_de(c['pais']) == CAL.continente(e):
                assert not set(c['fechas_jornada']) & ocupadas, c['pais']
                assert c['fechas_jornada'] == sorted(set(c['fechas_jornada']))
        c = N.copa_user(e)
        fechas_inter = {CAL.fecha_copa(e, inter, i) for i in range(len(ocupadas))}
        fechas_liga = {CAL.fecha_liga(e, j) for j in range(1, 23)}
        for r in range(len(c['rondas'])):
            f = N.fecha(e, r)
            assert f.weekday() in (1, 2, 3) and f not in fechas_inter and f not in fechas_liga


def _jugar_temporada(e, hasta_copa=10 ** 6):
    """Simula (con el camino real de los partidos) hasta `hasta_copa` partidos de copa nacional o el fin."""
    from datetime import date
    hechos, t0 = [], time.time()
    for _ in range(600):
        r = SIM.paso(e, date(2100, 1, 1))
        if r['tipo'] == 'fin':
            break
        if r['tipo'] == 'partido' and r['partido']['etiqueta'] == 'COPA':
            hechos.append(r['partido'])
            if len(hechos) >= hasta_copa:
                break
    return hechos, time.time() - t0


def test_el_user_juega_cobra_y_es_campeon():
    from alpha_football.ui import league_screen as L
    for semilla in range(8):
        random.seed(semilla)
        e = _e('premier')
        N.asegurar(e, random.Random(semilla))
        D.definir_objetivo_nacional(e)
        antes = e['mi_equipo'].balance
        hechos, _t = _jugar_temporada(e)
        c = N.copa_user(e)
        if c['campeon'] == e['mi_equipo'].nombre:
            break
    assert c['campeon'] == e['mi_equipo'].nombre, "con un grande, en 8 temporadas alguna se gana"
    assert len(hechos) >= 3, "los partidos de copa se juegan de verdad, por el calendario"
    assert N.linea_user(e) == "¡campeón!" and N.fase_user(e) == 'Campeón'
    assert N.titulos(e)[-1]['pais'] == 'premier'
    premios = [t for t in (e['datos_carrera'].get('transacciones') or []) if N.nombre('premier') in str(t)]
    assert premios or e['mi_equipo'].balance != antes
    assert any(N.nombre('premier') in m['asunto'] and 'Campeones' in m['asunto'] for m in C.bandeja(e))
    assert 'copa_nacional' in json.dumps(e['datos_carrera'].get('album'))
    assert e['datos_carrera']['copa_nac_festejo']['premio'] == N.premio_campeon('premier')
    partidos = L.partidos_historial(e)
    assert sum(1 for p in partidos if p['etiqueta'] == 'COPA') == len(hechos)
    # el cartel de festejo se muestra una vez y se cierra
    from alpha_football.ui import copa_nacional_screen as S
    assert L.render(screen, e) in ('copa_nacional_screen', 'resumen_temporada_screen', 'veredicto_screen')
    key(pygame.K_RETURN)
    assert S.render(screen, e) is None and not S.festejo_pendiente(e)


def test_quedar_eliminado_no_deja_partidos_pendientes():
    e = _nueva()
    c = N.copa_user(e)
    e['liga'].jornada_actual = c['fechas_jornada'][-1] + 1
    for _ in range(8):
        p = N.pendiente_user(e)
        if p is None:
            break
        mi_es_local = p['local'] == e['mi_equipo'].nombre
        N.registrar_resultado(e, p['id'], 0 if mi_es_local else 3, 3 if mi_es_local else 0)
        break
    assert N.eliminado(e) and N.pendiente_user(e) is None
    assert N.linea_user(e).startswith("eliminado en")
    assert not N.titulos(e)


def test_penales_y_etiqueta_de_partido_unico():
    from alpha_football.ui import copa_screen as S
    e = _nueva()
    CP.iniciar_temporada(e, random.Random(1))
    CP.copa(e, 'champions')['campeon'] = 'Otro'          # sin copa internacional en medio
    p = None
    for j in range(1, 23):
        e['liga'].jornada_actual = j
        p = N.pendiente_user(e)
        if p:
            break
    assert p and p['tipo'] == 'nacional' and p['unico']
    assert S.preparar_partido_copa(e) and e['partido_copa_dict']['id'] == p['id']
    assert S.necesita_penales(e, 1, 1) and not S.necesita_penales(e, 1, 0)
    assert S.etiqueta_partido(p).startswith(N.nombre('premier'))
    S.registrar_resultado_copa(e, 1, 1, (5, 4))
    hecho = next(x for _r, x in N.partidos_user(e) if x['id'] == p['id'])
    assert hecho['jugado'] and hecho['ganador'] == e['mi_equipo'].nombre


def test_guardar_y_cargar_a_mitad():
    e = _nueva()
    e['liga'].jornada_actual = 12
    N.avanzar(e, random.Random(5))
    antes = json.loads(json.dumps(e['datos_carrera']['copas_nac']))
    assert antes == e['datos_carrera']['copas_nac']
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
    N.asegurar(e)
    assert e['datos_carrera']['copas_nac'] == antes           # no se vuelve a sortear
    N.simular_todo(e, random.Random(6))
    assert all(c['campeon'] for c in N.copas(e).values())


def test_partida_vieja_a_media_temporada():
    e = _e('premier')
    e['datos_carrera'].pop('copas_nac', None)
    e['liga'].jornada_actual = 9
    N.asegurar(e)
    c = N.copa_user(e)
    if c is None:                                             # ya no cabe: la tuya arranca la temporada que viene
        assert N.copas(e)['premier']['omitida'] and N.pendiente_user(e) is None
    else:
        assert c['fechas_jornada'][0] >= 9
    e = _e('premier')
    e['liga'].jornada_actual = 22                             # casi sin fechas libres
    N.asegurar(e)
    assert N.copas(e)['premier'].get('omitida') and N.copa(e, 'premier') is None
    N.simular_todo(e)
    assert N.copa(e, 'laliga')['campeon']


def test_pasar_de_temporada():
    from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada
    e = _nueva()
    D.definir_objetivo(e)                                    # como lo deja Inicio
    obj = D.definir_objetivo_nacional(e)
    assert obj['fase'] in N.ORDEN_FASES
    for p in e['liga'].calendario:
        p.jugado = True
        p.goles_local, p.goles_visitante = 1, 0
    e['liga'].jornada_actual = e['liga'].num_jornadas
    t = e['temporada']
    avanzar_nueva_temporada(e)
    assert e['temporada'] == t + 1
    assert len([h for h in N.historial(e) if h['temporada'] == t]) >= 12
    info = e['datos_carrera']['directiva_ultimo']
    assert info['copa_nac'] and info['copa_nac']['resultado'] in ('superado', 'cumplido', 'fallado')
    nuevas = N.copas(e)
    assert set(nuevas) == set(TIPOS_LIGA)
    assert all(not c.get('campeon') and c.get('temporada') == e['temporada'] for c in nuevas.values())


def test_pantalla_de_todos_los_paises():
    from alpha_football.ui import copa_nacional_screen as S
    e = _nueva()
    for p in TIPOS_LIGA:
        e['copa_nac_pais'] = p
        pygame.event.clear()
        assert S.render(screen, e) is None
    e['liga'].jornada_actual = 22
    N.simular_todo(e, random.Random(2))
    e['datos_carrera'].pop('copa_nac_festejo', None)
    assert S.render(screen, e) is None
    key(pygame.K_ESCAPE)
    assert S.render(screen, e) == 'league_screen'
    from alpha_football.ui import hub_tarjetas
    assert hub_tarjetas.DATOS['copa_nacional_screen'](e, e['mi_equipo'])[0] in ('Dentro', 'Fuera', 'Campeón')


def test_final_del_partido_muestra_la_copa_nacional():
    """El final de un partido de copa nacional enseña esa copa, aunque no se juegue ninguna internacional."""
    from alpha_football.ui import postpartido as PP
    e = _nueva()
    e['liga'].jornada_actual = 22
    pend = None
    for _ in range(8):
        pend = N.pendiente_user(e)
        if pend:
            break
    assert pend, "tu club no tiene partido de copa nacional"
    N.registrar_resultado(e, pend['id'], 3, 0)
    e['partido_copa_dict'] = pend
    datos = {'modo': 'copa', 'resultados_ref': PP._ref_resultados(e, 'copa', None, None)}
    assert datos['resultados_ref'] == {'tipo': 'nacional', 'fecha': pend['fecha']}
    linea = PP.consecuencias(e, datos)[0]
    assert N.nombre(pend['pais']) in linea and 'internacional' not in linea, linea
    vacios, real = [], PP._vacio
    PP._vacio = lambda s, t: vacios.append(t)
    try:
        PP._dibujar_tabla_copa(screen, e, datos)
        PP._dibujar_resultados(screen, e, datos)
    finally:
        PP._vacio = real
    assert not vacios, vacios
    filas = PP.resultados_fecha(e, datos['resultados_ref'])
    assert any(f[4] and f[5] and (f[1], f[2]) == (3, 0) for f in filas)


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f()
            print(f"  {nombre}: OK", flush=True)
