"""0.6.0.3: el tamaño de los clubes: cinco pilares, escalones, cierre de temporada y todo lo que mueven."""
import sys, os, copy, json, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
from test_calendario import _e as _nueva   # noqa: E402  (deja save.guardar_en_slot sin efecto)
from alpha_football import crecimiento as CR, noticias as N, finanzas as F, directiva as D, voluntad as V, logros as G
from alpha_football import patrocinios as P, cantera as K, temporadas as TS
from alpha_football.models import Equipo

_BASES = {}


def _e(tipo='premier', idx=0):
    if (tipo, idx) not in _BASES:
        _BASES[tipo, idx] = _nueva(tipo, idx)
    return copy.deepcopy(_BASES[tipo, idx])


def _tabla(liga, mi, puesto):
    """La tabla final con tu club en ese puesto; los demás, por tamaño."""
    orden = sorted((x for x in liga.equipos if x is not mi), key=CR.tamano, reverse=True)
    if mi in liga.equipos:
        orden.insert(puesto - 1, mi)
    for i, x in enumerate(orden):
        x.puntos, x.pj, x.gf, x.gc = 80 - 3 * i, 22, 40, 20


def _cierre(e, puesto=1, temporada=1, resultado='', nac=False, inter=False):
    mi = e['mi_equipo']
    for mapa in (e['primera_division'], e['segunda_division']):
        for lg in mapa.values():
            _tabla(lg, mi, puesto)
    dc = e['datos_carrera']
    e.setdefault('historial', []).append({'temporada': temporada, 'equipo': mi.nombre, 'pos': puesto, 'objetivo_resultado': resultado})
    if nac:
        dc.setdefault('copas_nac_hist', []).append({'temporada': temporada, 'pais': 'premier', 'campeon': mi.nombre})
    dc.setdefault('campeones_copas', []).append({'temporada': temporada, 'champions': mi.nombre if inter else 'Otro'})
    return CR.cerrar_temporada(e, temporada, [])


def test_escala():
    eq = Equipo("X", "Y", 3.1, "cruyffismo", 0)
    assert CR.tamano(eq) == 36.7 and CR.texto(eq) == "Modesto"
    assert [CR.escalon_de(t) for t in (0, 19.9, 20, 40, 60, 80, 100)] == [1, 1, 2, 3, 4, 5, 5]
    eq.estrellas = 3.2
    assert CR.tamano(eq) == 40 and CR.escalon(eq) == 3
    assert [CR.escalon_pedido(m) for m in (70, 82, 83, 87, 88, 95)] == [1, 1, 3, 3, 4, 4]


def test_los_pilares_arrancan_en_lo_que_el_club_ya_es():
    for tipo in ('premier', 'betplay'):
        for idx in (0, 5, 11):
            e = _e(tipo, idx)
            mi = e['mi_equipo']
            antes = mi.estrellas
            c = CR.asegurar(e)
            assert mi.estrellas == antes and abs(CR.total_de(c['pilares']) - CR.tamano(mi)) < 0.6, (mi.nombre, c)
            assert max(c['pilares'].values()) - min(c['pilares'].values()) <= 21
            assert c is CR.asegurar(e) and json.loads(json.dumps(c)) == c


def test_el_pilar_mas_flojo_pone_el_techo():
    p = dict.fromkeys(CR.PILARES, 90)
    assert CR.total_de(p) == 90
    assert CR.total_de({**p, 'cantera': 30}) == 59.9        # Modesto + 1 = Respetado
    assert CR.total_de({**p, 'cantera': 65}) == 85


def test_ganar_varias_veces_agranda_el_club_y_dejar_de_ganar_lo_achica():
    e = _e('premier', 0)
    mi = e['mi_equipo']
    mi.estrellas = 2.9
    for j in mi.jugadores[:4]:
        j.partidos_jugados = 20
    e['datos_carrera']['cantera_casa'] = {mi.nombre: {'titulos': [], 'chicos': [
        {'id': j.id, 'apellido': j.apellido, 'como': 'subio'} for j in mi.jugadores[:4]]}}
    antes, base = CR.escalon(mi), F.presupuesto_base(mi, 'premier', 1)
    for t in range(1, 5):
        _cierre(e, 1, t, 'superado', nac=True, inter=t > 1)
    sube = CR.escalon(mi)
    assert sube >= antes + 1 and F.presupuesto_base(mi, 'premier', 1) > base and mi.estrellas_inicio == 2.9
    c = CR.asegurar(e)
    assert len(c['historia']) == 4 and c['movs'] == {}
    n = next(x for x in N.lista(e) if x['tipo'] == 'escalon' and x['importancia'] == 5)
    assert mi.nombre in n['titular'] and n['accion']['pantalla'] == 'crecimiento_screen'
    assert 'sube_escalon' in G.logros(e)['obtenidos']
    alto = CR.tamano(mi)
    for t in range(5, 11):
        _cierre(e, 11, t, 'fallado')
    assert CR.tamano(mi) < alto - 5, (alto, CR.tamano(mi))
    assert 0 <= min(c['pilares'].values()) and max(c['pilares'].values()) <= 100


def test_los_demas_clubes_tambien_cambian_sin_inflarse():
    e = _e()
    mi = e['mi_equipo']
    clubes = [x for mapa in (e['primera_division'], e['segunda_division']) for lg in mapa.values() for x in lg.equipos if x is not mi]
    media = sum(map(CR.tamano, clubes)) / len(clubes)
    antes = {x.nombre: CR.tamano(x) for x in clubes}
    azar = random.Random(4)
    for t in range(1, 21):
        for mapa in (e['primera_division'], e['segunda_division']):
            for lg in mapa.values():
                orden = sorted(lg.equipos, key=lambda x: -(CR.tamano(x) + azar.gauss(0, 14)))
                for i, x in enumerate(orden):
                    x.puntos, x.pj, x.gf, x.gc = 80 - 3 * i, 22, 0, 0
        CR.cerrar_temporada(e, t, [])
    ahora = sum(map(CR.tamano, clubes)) / len(clubes)
    assert abs(ahora - media) < 6, (media, ahora)
    movidos = [x for x in clubes if abs(CR.tamano(x) - antes[x.nombre]) > 5]
    assert 0.15 < len(movidos) / len(clubes) < 0.95, len(movidos)
    assert all(2 <= x.estrellas <= 5 for x in clubes)
    assert sum(1 for x in clubes if CR.escalon(x) == 5) <= 24


def test_el_cierre_del_otro_continente_solo_toca_lo_suyo():
    e = _e()
    mi = e['mi_equipo']
    for mapa in (e['primera_division'], e['segunda_division']):
        for lg in mapa.values():
            _tabla(lg, mi, 1)
    inglesa, colombiana = e['primera_division']['premier'].equipos, e['primera_division']['betplay'].equipos
    a, b = [x.estrellas for x in inglesa], [x.estrellas for x in colombiana]
    campeon = max(colombiana, key=lambda x: x.puntos)
    r = CR.cerrar_temporada(e, 2026, [], TS.paises_de('sudamerica'), [campeon.nombre])
    assert r['mio'] is None and [x.estrellas for x in inglesa] == a and [x.estrellas for x in colombiana] != b


def test_ascensos_y_descensos_cuentan_en_la_liga_que_jugaron():
    e = _e()
    mi = e['mi_equipo']
    for mapa in (e['primera_division'], e['segunda_division']):
        for lg in mapa.values():
            _tabla(lg, mi, 3)
    uno, dos = e['primera_division']['premier'], e['segunda_division']['premier']
    baja, sube = min(uno.equipos, key=lambda x: x.puntos), max(dos.equipos, key=lambda x: x.puntos)
    a, b = CR.tamano(baja), CR.tamano(sube)
    mov = TS.ascensos_descensos(e, {'premier'}, 1)['movimientos']
    assert baja in dos.equipos and sube in uno.equipos
    CR.cerrar_temporada(e, 1, mov, {'premier'})
    assert CR.tamano(baja) < a and CR.tamano(sube) > b


def test_jugando_se_mueve_poco_y_los_clasicos_mas():
    e = _e()
    mi = e['mi_equipo']
    rival = next(x for x in e['liga'].equipos if x is not mi)
    from alpha_football.data import clasicos
    c = CR.asegurar(e)
    h = c['pilares']['hinchada']
    viejo = clasicos.es_clasico
    try:
        clasicos.es_clasico = lambda a, b: False
        CR.tras_partido(e, rival, 1, 0)
        normal = c['pilares']['hinchada'] - h
        clasicos.es_clasico = lambda a, b: True
        CR.tras_partido(e, rival, 1, 0)
        assert abs(c['pilares']['hinchada'] - h - 4 * normal) < 0.05 and normal > 0
        for _ in range(100):
            CR.tras_partido(e, rival, 1, 0)
        assert c['pilares']['hinchada'] - h <= CR.MAX_VIVO['hinchada'] + 0.01
        for _ in range(200):
            CR.tras_partido(e, rival, 0, 1)
        assert h - c['pilares']['hinchada'] <= CR.MAX_VIVO['hinchada'] + 0.01
    finally:
        clasicos.es_clasico = viejo


def test_la_directiva_pide_segun_el_tamano():
    e = _e()
    mi, liga = e['mi_equipo'], e['liga']
    for x in liga.equipos:
        x.estrellas = 3.0
    assert CR.puesto_pedido(e, 9) == 9 and CR.exigencia(e) == 3
    mi.estrellas = 4.7
    assert CR.puesto_pedido(e, 9) == 2 and CR.exigencia(e) == 4
    mi.estrellas = 4.0
    assert CR.puesto_pedido(e, 9) == 5
    mi.estrellas = 2.1
    assert CR.exigencia(e) == 2
    e['datos_carrera'].pop('objetivo', None)
    assert D.definir_objetivo(e)['escalon'] == 1


def test_las_figuras_miran_el_tamano():
    e = _e()
    mi = e['mi_equipo']
    for j in mi.jugadores:                  # un once de lujo en un club chico
        j.ataque = j.defensa = j.fisico = j.tecnica = j.mental = 90
        j.rasgo, j.personalidad = '', 'normal'      # sin un capitán que lo convenza
    otro = e['primera_division']['laliga'].equipos[3]
    figura = max(otro.jugadores, key=lambda j: j.overall)
    figura.ataque = figura.defensa = figura.fisico = figura.tecnica = figura.mental = 90
    figura.edad, figura.pide_salir, figura.nacionalidad = 25, True, ''
    mi.estrellas = 2.4
    no = V.opinion(e, figura, otro)
    assert not no['quiere'] and 'de barrio' in no['texto'], no
    mi.estrellas = 3.4
    caro = V.opinion(e, figura, otro)
    assert caro['quiere'] and caro['exigencia'] >= 1.2 and 'respetado' in caro['texto'], caro
    mi.estrellas = 4.0
    assert V.opinion(e, figura, otro)['exigencia'] < caro['exigencia']
    mi.estrellas_inicio = 3.0
    base = V.cartel(mi, 'premier')
    mi.estrellas_inicio = 4.0
    assert base > V.cartel(mi, 'premier')


def test_los_pilares_dan_algo():
    e = _e()
    c = CR.asegurar(e)
    assert abs(CR.factor(e, 'hinchada') - 1) <= 0.1
    c['pilares']['hinchada'] = c['ref'] + 25 if c['ref'] < 75 else 100
    assert CR.factor(e, 'hinchada') > 1
    c['pilares']['hinchada'] = 90
    assert F._cambiar_popularidad(e, -100) == 45
    c['pilares']['cantera'] = 90
    alto = [K.generar_canterano(e, e['mi_equipo'], random.Random(i)).potencial for i in range(60)]
    c['pilares']['cantera'] = 10
    bajo = [K.generar_canterano(e, e['mi_equipo'], random.Random(i)).potencial for i in range(60)]
    assert sum(alto) > sum(bajo)
    assert CR.marca_lejana(1, ("A", "r", 'ambiciosa', 'global')) and not CR.marca_lejana(1, ("A", "r", 'ambiciosa', 'europa'))
    assert CR.marca_lejana(5, ("A", "r", 'ambiciosa', 'europa')) and not CR.marca_lejana(3, ("A", "r", 'ambiciosa', 'global'))
    e['mi_equipo'].estrellas = 5.0
    P.datos(e)['contratos']['camiseta'] = None
    region = {m[0]: m[3] for m in P.marcas_para(e)}
    assert {region[o['marca']] for i in range(8) for o in P.generar_ofertas(e, 'camiseta', random.Random(i))} == {'global'}


def test_partida_vieja_cuenta_lo_ya_ganado():
    e = _e('premier', 0)
    mi = e['mi_equipo']
    t = CR.tamano(mi)
    e['historial'] = [{'temporada': 1, 'equipo': mi.nombre, 'pos': 1, 'campeon_liga': mi.nombre, 'division': 1},
                      {'temporada': 2, 'equipo': 'Otro club', 'pos': 1, 'campeon_liga': 'Otro club'}]
    e['datos_carrera']['titulos_copa_nacional'] = [{'temporada': 1, 'pais': 'premier', 'club': mi.nombre}]
    c = CR.asegurar(e)
    assert CR.tamano(mi) > t and c['pilares']['vitrina'] > t
    fijo = CR.tamano(mi)
    CR.asegurar(e)
    assert CR.tamano(mi) == fijo
    e = _e('premier', 0)                       # en la primera temporada, lo que va cuenta para la hinchada y no mueve el tamaño
    mi = e['mi_equipo']
    mi.pj, mi.puntos = 15, 36
    c = CR.asegurar(e)
    assert "Lo que va de temporada" in c['movs']['hinchada'] and CR.tamano(mi) == t


def test_volver_a_un_club_que_cambio_sin_ti():
    e = _e()
    mi = e['mi_equipo']
    c = CR.asegurar(e)
    antes = dict(c['pilares'])
    CR._poner(mi, CR.tamano(mi) - 12)
    c = CR.asegurar(e)
    assert all(abs(antes[k] - c['pilares'][k] - 12) < 0.3 for k in CR.PILARES) and c['ref'] == CR.tamano(mi)


def test_guardado_y_datos_rotos():
    e = _e()
    mi = e['mi_equipo']
    CR._poner(mi, 55)
    otro = Equipo.from_dict(json.loads(json.dumps(mi.to_dict())))
    assert otro.estrellas == mi.estrellas and otro.estrellas_inicio == mi.estrellas_inicio
    viejo = mi.to_dict(); viejo.pop('estrellas_inicio')
    assert Equipo.from_dict(viejo).estrellas_inicio == 0
    for basura in ([], {mi.nombre: 3}, {mi.nombre: {'pilares': {}}}, None):
        e['datos_carrera']['crecimiento'] = basura
        assert CR._valida(CR.asegurar(e))
    assert CR.asegurar({}) is None and CR.info({}) is None and CR.factor({}, 'hinchada') == 1.0
    i = CR.info(e)
    assert [p['clave'] for p in i['pilares']] == list(CR.PILARES) and i['nombre'] in CR.ESCALONES
    assert CR.ranking(e)[0][1] >= CR.ranking(e)[-1][1]


def test_la_ciudad_de_una_partida_vieja_no_regala_puntos():
    from alpha_football import ciudad
    e = _e()
    unos = dict.fromkeys(ciudad.ORDEN[:7], 1)                   # sin 'propia': de antes de que cada club tuviera la suya
    e['datos_carrera']['ciudad'] = {e['mi_equipo'].nombre: {'nivel': dict(unos), 'ref': dict(unos)}}
    e['datos_carrera'].pop('crecimiento', None)
    antes = CR.asegurar(e)['pilares']['ciudad']
    ciudad.nivel(e, 'estadio')
    assert CR.asegurar(e)['pilares']['ciudad'] == antes


def test_fallas_de_la_revision():
    e = _e()
    mi = e['mi_equipo']
    # un ascenso viejo sin división guardada, y la ciudad completa no deja el pilar trancado
    e['datos_carrera'].pop('crecimiento', None)
    e['historial'] = [{'temporada': 1, 'equipo': mi.nombre, 'pos': 2, 'ascenso': True}]
    assert CR.asegurar(e)['toma'] == CR.escalon(mi)
    assert CR._pilar_ciudad(5.0, [5.0, -78.5]) == 100
    # cerrar dos veces la misma temporada no mueve nada la segunda
    CR.cerrar_temporada(e, 7, [])
    tams = {x.nombre: CR.tamano(x) for x in e['liga'].equipos}
    n = len(CR.asegurar(e)['historia'])
    assert CR.cerrar_temporada(e, 7, []) == {'mio': None, 'otros': []}
    assert tams == {x.nombre: CR.tamano(x) for x in e['liga'].equipos} and len(CR.asegurar(e)['historia']) == n
    # club nuevo a mitad de temporada: no trae regalos de lo que hizo el técnico anterior
    e['mi_equipo'] = otro = next(x for x in e['liga'].equipos if x is not mi)
    otro.pj, otro.puntos = 12, 33
    assert not CR.asegurar(e)['movs']
    json.dumps(e['datos_carrera']['crecimiento'])


def test_el_capitan_convence_y_pesa():
    from alpha_football import capitan as K, voluntad as V
    e = _e()
    mi = e['mi_equipo']
    CR._poner(mi, 50)                                           # respetado; la figura busca uno grande
    otro = next(x for x in e['liga'].equipos if x is not mi)
    figura = max(otro.jugadores, key=lambda j: j.overall)
    figura.ataque = figura.defensa = figura.fisico = figura.tecnica = figura.mental = 90
    figura.edad, figura.pide_salir, figura.nacionalidad = 25, True, ''
    for j in mi.jugadores:
        j.rasgo, j.personalidad, j.lider_fijo = '', 'normal', 0
    cap = mi.jugadores[0]
    mi.capitan = cap.id
    res = {'quiere': True, 'exigencia': 1.0, 'texto': 'Le gusta tu club'}
    V._mirar_escalon(figura, mi, sin := dict(res))
    cap.lider_fijo, cap.edad, cap.mental, cap.partidos_jugados = 4, 33, 90, 30
    assert K.convence(cap)
    V._mirar_escalon(figura, mi, con := dict(res))
    assert sin['exigencia'] > 1 and con['exigencia'] == 1.0 and cap.apellido in con['texto'], (sin, con)
    K.capitania(e)
    K.nombrar(e, cap, avisar=False)
    antes = CR.asegurar(e)['pilares']['hinchada']
    mi.jugadores.remove(cap)
    e['datos_carrera'].setdefault('historial_pases', []).append({'jugador': K._nombre(cap), 'de': mi.nombre, 'a': 'Otro'})
    K.revisar(e)
    assert CR.asegurar(e)['pilares']['hinchada'] < antes


def test_pase_de_figuras():
    e = _e()
    mi = e['mi_equipo']
    CR.asegurar(e)['pilares']['hinchada'] = 50.0             # lejos del tope de 100
    j = max(mi.jugadores, key=lambda x: x.overall)
    CR.por_pase(e, j, mi.nombre, "Otro")
    m = CR.asegurar(e)['movs']['hinchada']
    assert m["Ventas que dolieron"] == -1.5
    CR.por_pase(e, j, "Otro", mi.nombre)
    assert m["Fichajes que ilusionan"] == 1


def test_la_prensa_y_las_noticias_hablan_del_tamano():
    from alpha_football import prensa as PR, noticias_temporada as NT, historias as H
    e = _e()
    mi = e['mi_equipo']
    ctx = {'n': 12, 'puesto': 6, 'rival_puesto': 9, 'jornada': 2, 'quedan': 20, 'derrotas': 0, 'sin_ganar': 0, 'racha': 0,
           'lesionados': 0, 'goles_figura': 0}
    assert PR._motivo_contextual(ctx, 'pre') is None
    assert PR._motivo_contextual({**ctx, 'salto': 1}, 'pre') == 'club_crece'
    assert PR._motivo_contextual({**ctx, 'salto': -1}, 'pre') == 'club_mengua'
    assert PR._motivo_contextual({**ctx, 'salto': 1, 'jornada': 9}, 'pre') is None
    c = CR.asegurar(e)
    c['historia'] = [{'t': 1, 'antes': 50, 'total': 62, 'esc_antes': 3, 'esc': 4, 'pilares': dict(c['pilares']), 'movs': {}}]
    assert CR.salto_reciente(e) == 0
    e['temporada'] = 2
    assert CR.salto_reciente(e) == 1
    for p in e['liga'].calendario:
        p.jugado = p.jornada <= 12
    c['pilares'] = dict.fromkeys(CR.PILARES, CR.tamano(mi) - 30)
    c['ciudad'][1] -= 40
    m = NT._memoria(e)
    salida = list(NT._del_tamano(e, m, random.Random(1)))
    assert len(salida) == 1 and salida[0][2] == 'escalon' and 'puede dejar de ser' in salida[0][3][0], salida
    h = c['pilares']['hinchada']
    H.aplicar(e, {}, [('hinchada', 10)], random.Random(1))
    assert abs(CR.asegurar(e)['pilares']['hinchada'] - h - 3) < 0.01


if __name__ == '__main__':
    fallos = 0
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            try:
                f(); print('ok', nombre)
            except Exception as ex:
                import traceback; traceback.print_exc(); print('FALLA', nombre, ex); fallos += 1
    sys.exit(1 if fallos else 0)
