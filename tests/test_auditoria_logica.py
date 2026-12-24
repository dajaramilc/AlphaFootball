"""v0.5.0.0: arreglos de la auditoría de lógica (fallas 1, 2, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14)."""
import sys, os, random, copy, json, inspect
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None
save.listar_slots = lambda *a, **k: [None] * 5
from alpha_football.ui import pantalla_carga as PC
PC.mostrar = lambda *a, **k: None
PC.cerrar = lambda *a, **k: None

from alpha_football import finanzas as F, mercado_ia as MI, negociacion as N, competiciones as CP
from alpha_football import patrocinios as P, contraofertas as CO, directiva as D
from alpha_football.models import (Equipo, Jugador, Partido, EstadoJuego, alineacion_por_defecto)
from alpha_football.ui.menu import load_league_teams, _ligas_por_division, _aplicar_estado_cargado
from alpha_football.ui.save_slots_screen import estado_juego_actual
from alpha_football.ui import league_screen, resumen_temporada_screen as RS


_BASES = {}


def _base(tipo='premier', idx=0):
    """Estado de carrera en memoria (cargado una vez por tipo y copiado por test)."""
    clave = (tipo, idx)
    if clave not in _BASES:
        liga = load_league_teams(tipo)
        mi = liga.equipos[idx]
        e = dict(liga=liga, mi_equipo=mi, equipos=liga.equipos, temporada=1, jornada=1,
                 historial=[], transfer_log=[], fichajes_realizados=0, dt_nombre='Prueba',
                 dt_nacionalidad='Colombia', datos_carrera={}, selected_country_id=tipo,
                 selected_division=1, liga_usuario_division=1)
        e['primera_division'], e['segunda_division'] = _ligas_por_division(liga, {}, {})
        from alpha_football.nombres import desduplicar
        desduplicar(e)
        from alpha_football.mercado_ia import asignar_presupuestos_realistas
        asignar_presupuestos_realistas(e, incluir_usuario=True)
        e['datos_carrera']['presupuestos_v237'] = True
        e['datos_carrera']['potencial_v238'] = True
        from alpha_football.retiros import asignar_nacionalidades
        asignar_nacionalidades(e)
        mi.division = 1
        mi.estilo_dt = 'anchelottismo'
        e['ofertas_recibidas'] = []
        e['mercado'] = []
        e['free_agents_list'] = []
        e['free_agents_clave'] = []
        from alpha_football.ui.copa_screen import iniciar_copas_temporada
        iniciar_copas_temporada(e, forzar=True)
        from alpha_football import temporadas as TS
        TS.arrancar_desfase(e)
        a = alineacion_por_defecto(mi)
        e['alineacion_activa'] = a
        mi.alineacion_activa = a
        e['contrato_modo'] = 'alta'
        e['slot_activo'] = 1
        try:
            league_screen.render(screen, e)
        except Exception:
            pass
        _BASES[clave] = e
    e = copy.deepcopy(_BASES[clave])
    liga = e['liga']
    e['mi_equipo'] = next((q for q in liga.equipos if q.id == _BASES[clave]['mi_equipo'].id), liga.equipos[idx])
    e['equipos'] = liga.equipos
    e['mi_equipo'].alineacion_activa = e.get('alineacion_activa')
    return e


def _recargar_dict(A):
    e2 = {'slot_activo': 1}
    assert _aplicar_estado_cargado(e2, EstadoJuego.from_dict(copy.deepcopy(A)))
    return e2


def _recargar(e):
    return _recargar_dict(json.loads(json.dumps(estado_juego_actual(e).to_dict())))


def test_falla_1_plantilla_se_rellena_una_sola_vez():
    e = _base(); mi = e['mi_equipo']
    for j in list(mi.jugadores)[:7]:
        F.quitar_de_plantilla(mi, j)
    assert len(mi.jugadores) == 18
    e2 = _recargar(e)
    assert len(e2['mi_equipo'].jugadores) == 25
    assert e2['datos_carrera'].get('plantillas_v250') is True
    for j in list(e2['mi_equipo'].jugadores)[:7]:
        F.quitar_de_plantilla(e2['mi_equipo'], j)
    assert len(_recargar(e2)['mi_equipo'].jugadores) == 18      # con marca ya no rellena
    en = _base()
    en['datos_carrera']['plantillas_v250'] = True              # las nuevas nacen con la marca
    for j in list(en['mi_equipo'].jugadores)[:7]:
        F.quitar_de_plantilla(en['mi_equipo'], j)
    assert len(_recargar(en)['mi_equipo'].jugadores) == 18
    from alpha_football.ui import menu
    assert "plantillas_v250" in inspect.getsource(menu.render)
    print("  test_falla_1: OK")


def test_falla_2_ofertas_recibidas_sobreviven_a_cargar():
    e = _base(); mi = e['mi_equipo']
    a, b = e['liga'].equipos[1], e['liga'].equipos[2]
    js = list(mi.jugadores[:3])
    e['ofertas_recibidas'] = [
        {'jugador': js[0], 'comprador': a, 'monto': 1_000_000},
        {'jugador': js[1], 'comprador': b, 'monto': 2_000_000, 'prestamo': {'meses': 6, 'pct_ellos': 20}},
        {'jugador': js[2], 'comprador': a, 'monto': 3_000_000, 'exterior': True},
    ]
    e2 = _recargar(e)
    ofs = e2['ofertas_recibidas']
    assert len(ofs) == 3
    for of, j in zip(ofs, js):
        assert of['jugador'] is next(x for x in e2['mi_equipo'].jugadores if x.id == j.id)
        assert of['comprador'] is next(x for x in e2['equipos'] if x.nombre == of['comprador'].nombre)
    assert ofs[1]['prestamo'] == {'meses': 6, 'pct_ellos': 20} and ofs[2].get('exterior') is True
    A = json.loads(json.dumps(estado_juego_actual(e).to_dict()))
    ofertas = A['datos_carrera']['ofertas_recibidas']
    ofertas.append({'jugador_id': 9_999_999, 'jugador_nombre': 'Fantasma', 'club': a.nombre, 'monto': 1})
    ofertas.append({'jugador_id': js[0].id, 'jugador_nombre': js[0].nombre_completo,
                    'club': 'Club Que No Existe', 'monto': 1})
    e3 = _recargar_dict(A)
    assert len(e3['ofertas_recibidas']) == 3                    # las inválidas se descartan sin error
    print("  test_falla_2: OK")


def test_falla_4_rival_suma_goles_partidos_y_progreso_instantaneo():
    e = _base(); mi = e['mi_equipo']; liga = e['liga']
    e['primera_division'] = {'premier': liga}
    e['segunda_division'] = {}
    rival = next(q for q in liga.equipos if q is not mi)
    p = Partido(local_id=mi.id, visitante_id=rival.id, jornada=1, jugado=False)
    liga.calendario = [p]; liga.jornada_actual = 1; liga.num_jornadas = 22
    for c in liga.equipos:
        c.puntos = c.pj = c.pg = c.pe = c.pp = c.gf = c.gc = 0
        for j in c.jugadores:
            j.goles = j.goles_liga = j.partidos_jugados = 0
    mi.alineacion_activa = alineacion_por_defecto(mi)
    e['alineacion_activa'] = mi.alineacion_activa
    rival.alineacion_activa = None
    e['partido_actual'] = p; e['match_mode'] = 'liga'
    from alpha_football.ui.prepartido_screen import _simular_instantaneo
    _simular_instantaneo(e, mi, rival)
    assert rival.pj == 1
    assert max(j.partidos_jugados for j in rival.jugadores) == rival.pj
    assert sum(j.goles for j in rival.jugadores) == rival.gf
    print("  test_falla_4: OK")


def test_falla_5_minimos_por_posicion_y_ultimo_portero():
    e = _base(); mi = e['mi_equipo']
    eq = next(q for q in e['liga'].equipos if q is not mi)
    eq.jugadores[:] = [j for j in eq.jugadores if j.posicion != 'POR'][:20]
    assert len(eq.jugadores) >= 16 and sum(j.posicion == 'POR' for j in eq.jugadores) == 0
    assert eq.nombre in MI.asegurar_minimo_ia(e)
    assert sum(j.posicion == 'POR' for j in eq.jugadores) >= F.MINIMO_POR_POSICION['POR']
    # no se vende al último portero de un club de la IA
    eq2 = next(q for q in e['liga'].equipos if q is not mi and q is not eq)
    eq2.jugadores[:] = [j for j in eq2.jugadores if j.posicion != 'POR']
    por = next(j for j in eq.jugadores if j.posicion == 'POR')
    eq2.jugadores.append(copy.deepcopy(por))
    eq2.jugadores[-1].id = 9_999_991
    mi.balance = 10 ** 10
    ok, msg = N.fichar(e, eq2.jugadores[-1], eq2)
    assert not ok and 'último portero' in msg
    # tampoco el user vende a su último portero
    otros_por = [j for j in mi.jugadores if j.posicion == 'POR'][1:]
    for j in otros_por:
        F.quitar_de_plantilla(mi, j)
    solo = next(j for j in mi.jugadores if j.posicion == 'POR')
    of = {'jugador': solo, 'comprador': eq, 'monto': 1_000_000}
    assert CO.vender(e, of) is False and solo in mi.jugadores
    print("  test_falla_5: OK")


def test_falla_6_pool_internacional_no_envejece_sin_recambio():
    e = _base(); e['temporada'] = 12; e.pop('_copas_pool', None)
    pool = CP._pool(e, 'champions')
    js = [j for eq in pool.values() for j in eq.jugadores]
    assert js and max(j.edad for j in js) <= 40
    assert sum(j.edad for j in js) / len(js) <= 30
    print("  test_falla_6: OK")


def test_falla_7_saldo_positivo_pequeno_no_se_multiplica():
    assert Equipo.from_dict({'nombre': 'X', 'balance': 600, 'jugadores': []}).balance == 600
    assert Equipo.from_dict({'nombre': 'X', 'balance': -50000000, 'jugadores': []}).balance == -50000000
    assert Equipo.from_dict({'nombre': 'X', 'presupuesto': 50, 'jugadores': []}).balance == 50_000_000
    e = _base(); e['mi_equipo'].balance = 600
    assert _recargar(e)['mi_equipo'].balance == 600
    print("  test_falla_7: OK")


def test_falla_8_empate_total_desciende_el_de_la_tabla():
    from types import SimpleNamespace as S
    from alpha_football.ui.resumen_temporada_screen import _swap_promocion
    k = lambda i, p: S(nombre=f'C{i}', id=i, puntos=p, gf=20, gc=20, division=1)
    l1 = S(equipos=[k(i, 30 - i) for i in range(1, 10)] + [k(10, 10), k(11, 10), k(12, 5)])
    l2 = S(equipos=[k(20 + i, 30 - i) for i in range(12)])
    vis = [x.nombre for x in sorted(l1.equipos, key=lambda q: (q.puntos, q.gf - q.gc, q.gf), reverse=True)]
    assert vis[-3:] == ['C10', 'C11', 'C12']
    assert [x.nombre for x in _swap_promocion(l1, l2)[1]] == ['C11', 'C12']
    print("  test_falla_8: OK")


def test_falla_9_sin_ganancia_con_prima_y_rescision():
    e = _base(); mi = e['mi_equipo']; liga = e['liga']
    liga.num_jornadas = 22
    liga.calendario = [Partido(local_id=mi.id, visitante_id=e['liga'].equipos[1].id, jornada=i + 1,
                               jugado=True) for i in range(11)]
    p = P.datos(e)
    p['contratos']['camiseta'] = None
    p['ofertas'] = []
    of = None
    for seed in range(60):
        nuevas = P.generar_ofertas(e, 'camiseta', random.Random(seed))
        of = next((o for o in nuevas if o.get('anios') == 1), None)
        if of:
            break
    assert of is not None
    b0 = mi.balance
    assert P.firmar(e, of['id'], True)[0]
    assert mi.balance > b0
    assert P.multa_rescision(e, 'camiseta') >= mi.balance - b0
    assert P.rescindir(e, 'camiseta', random.Random(1))[0]
    assert mi.balance <= b0                                      # ya no hay ganancia
    assert P.ofertas_de(e, 'camiseta') == []                     # sin ofertas nuevas en el acto
    print("  test_falla_9: OK")


def test_falla_11_cierre_no_deja_once_incompleto_ni_sin_portero():
    e = _base(); mi = e['mi_equipo']
    alin = alineacion_por_defecto(mi)
    alin.titulares = [i for i, j in enumerate(mi.jugadores) if j.posicion != 'POR'][:10]
    mi.alineacion_activa = alin
    e['alineacion_activa'] = alin
    F.cierre_temporada(e)
    a = e['alineacion_activa']
    assert len(a.titulares) == 11 and a is mi.alineacion_activa
    assert any(mi.jugadores[i].posicion == 'POR' for i in a.titulares if 0 <= i < len(mi.jugadores))
    print("  test_falla_11: OK")


def test_falla_12_goles_por_liga_sin_borrar_el_total():
    e = _base(); mi = e['mi_equipo']
    j = mi.jugadores[0]; j.goles = 5; j.goles_liga = 5
    otra = next(l for l in e['primera_division'].values() if l is not e['liga'])
    MI._traspasar(j, mi, otra.equipos[0], 1000, otra.tipo, e)
    assert j.goles == 5 and j.goles_liga == 0                    # la nueva liga arranca sin sus goles viejos
    k = mi.jugadores[1]; k.goles = 4; k.goles_liga = 4
    rival = next(q for q in e['liga'].equipos if q is not mi)
    MI._traspasar(k, mi, rival, 1000, 'premier', e)
    assert k.goles == 4 and k.goles_liga == 4                    # misma liga: se conservan
    viejo = {'nombre': 'A', 'apellido': 'B', 'posicion': 'DEL', 'ataque': 50, 'defensa': 50,
             'fisico': 50, 'tecnica': 50, 'mental': 50, 'goles': 3}
    assert Jugador.from_dict(viejo).goles_liga == 3              # save viejo: sin campo, usa el total
    nuevo = dict(viejo, goles_liga=1)
    assert Jugador.from_dict(nuevo).goles == 3 and Jugador.from_dict(nuevo).goles_liga == 1
    print("  test_falla_12: OK")


def test_falla_13_veredicto_y_promo_sobreviven_a_cargar():
    e = _base(); mi = e['mi_equipo']
    D.definir_objetivo(e)['pos_max'] = 6
    D.evaluar_temporada(e, 6)
    assert e.get('veredicto_pendiente') and e['datos_carrera'].get('veredicto_pendiente')
    e2 = _recargar(e)
    assert e2.get('veredicto_pendiente')
    assert e2['veredicto_pendiente']['tipo'] == e['veredicto_pendiente']['tipo']
    pygame.event.clear()
    assert league_screen.render(screen, e2) == 'veredicto_screen'
    from alpha_football.ui import veredicto_screen as VS
    VS._siguiente(e2)
    assert 'veredicto_pendiente' not in e2 and 'veredicto_pendiente' not in e2['datos_carrera']
    # ascensos y descensos guardados
    e3 = _base()
    payload = {'ascendidos': [{'nombre': 'X', 'ovr': 80, 'origen': 2, 'destino': 1, 'es_user': False}],
               'descendidos': [], 'user_ascendio': False, 'user_descendio': False}
    e3.pop('veredicto_pendiente', None)
    e3['datos_carrera'].pop('veredicto_pendiente', None)
    e3['promo_releg_data'] = payload
    e3['datos_carrera']['promo_releg_data'] = payload
    e4 = _recargar(e3)
    assert e4.get('promo_releg_data') == payload
    pygame.event.clear()
    assert league_screen.render(screen, e4) == 'promo_releg_screen'
    from alpha_football.ui import promo_releg_screen as PRS
    r = PRS.rects_promo()['continuar'].center
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r))
    assert PRS.render(screen, e4) == 'league_screen'
    assert 'promo_releg_data' not in e4 and 'promo_releg_data' not in e4['datos_carrera']
    # el cierre real guarda promo_releg_data en datos_carrera
    e5 = _base('betplay')
    for liga in [e5['liga']] + list(e5['primera_division'].values()) + list(e5['segunda_division'].values()):
        if liga is None:
            continue
        if not getattr(liga, 'calendario', None):
            from alpha_football.ui.league_screen import inicializar_calendario_liga
            inicializar_calendario_liga(liga)
        for p in liga.calendario:
            p.jugado = True
    RS.avanzar_nueva_temporada(e5)
    assert e5['datos_carrera'].get('promo_releg_data') or e5.get('promo_releg_data')
    print("  test_falla_13: OK")


def test_falla_14_ids_unicos_en_reemplazos():
    e = _base(); eq = e['liga'].equipos[2]
    eq.jugadores[:] = eq.jugadores[:18]
    F.completar_plantilla(eq)
    ids = [j.id for j in eq.jugadores]
    assert len(ids) == len(set(ids)) and all(i != 0 for i in ids)
    print("  test_falla_14: OK")


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fail = 0
    for t in TESTS:
        try:
            t()
        except Exception as ex:
            fail += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    if fail:
        sys.exit(1)
