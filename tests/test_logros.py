"""0.4.23.0: logros del DT (cada uno publica una noticia) y su overlay en HISTORIAL DE CARRERA. 0.4.25.0: 29 hitos. 0.4.27.0: 31. 0.6.0.3: 61. Trofeos: 62 (platino)."""
import sys, os, copy, json, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import save
_GUARDAR = save.guardar_en_slot
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402

from alpha_football import noticias as N
from alpha_football import logros as G
from alpha_football.ui import league_screen as L
from alpha_football.ui import career_screen as C
from alpha_football.ui import logros_panel as LP

_BASE = None
IDS = ('titulo_liga', 'final_continental', 'pj_50', 'pj_100', 'pj_200', 'racha_8', 'salvado', 'clasicos_3',
       'fichaje_84')
IDS_NUEVOS = ('bicampeon', 'tricampeon', 'campeon_continental', 'balon_oro', 'pj_300', 'pj_500', 'victorias_50',
              'victorias_100', 'racha_5', 'racha_12', 'invicto_10', 'invicto_20', 'manita', 'muro_5', 'viajero_5',
              'clasicos_5', 'goleador_30', 'millonario', 'temporadas_5', 'temporadas_10',
              'rey_continental', 'el_alpha')                                      # 0.4.27.0
IDS_0603 = ('ascenso', 'campeon_segunda', 'copa_nacional', 'doblete', 'triplete', 'invicto_liga', 'titulo_dos_clubes',
            'victorias_200', 'pj_750', 'tanda_1', 'tanda_5', 'remontada', 'clasico_goleada', 'debut_canterano',
            'canteranos_5', 'canterano_80', 'capitan_trofeo', 'capitan_50', 'capitan_formado', 'capitan_alpha', 'ciudad_3', 'ciudad_5',
            'estadio_5', 'marcas_80', 'sube_escalon', 'club_grande', 'club_gigante', 'cinco_pilares',
            'historia_1', 'historias_12')


def _estado():
    """Carrera de la Premier con el calendario armado y sin clásicos (se copia: cargarla cuesta ~3 s)."""
    global _BASE
    if _BASE is None:
        _BASE = estado_carrera()
        L.inicializar_calendario_liga(_BASE['liga'])
        for x in _BASE['liga'].equipos:
            x.rival = ''
        from alpha_football import ciudad
        c = ciudad.asegurar(_BASE)                                       # club grande: sin ciudad ya cumplida
        c['nivel'] = {k: 1 for k in c['nivel']}
        G.logros(_BASE)['revision'] = G._REVISION                        # las partidas viejas tienen sus pruebas
    return copy.deepcopy(_BASE)


def _rivales(e, n=2):
    from alpha_football.data.clasicos import es_clasico
    return [x for x in e['liga'].equipos if x is not e['mi_equipo'] and not es_clasico(x, e['mi_equipo'])][:n]


def _obtenidos(e):
    return set(G.logros(e)['obtenidos'])


def _poner_posicion(e, pos):
    liga, mi = e['liga'], e['mi_equipo']
    otros = [x for x in liga.equipos if x is not mi]
    orden = otros[:pos - 1] + [mi] + otros[pos - 1:]
    for i, x in enumerate(orden):
        x.puntos, x.gf, x.gc = (len(orden) - i) * 3, 10, 10


def _tecla(k):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0))


def _clic(pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def _rueda(y):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=y, flipped=False))


# ------------------------------------------------------------------ lógica
def test_estructura_y_json():
    d = {}
    est = G.logros({'datos_carrera': d})
    assert set(est['contadores']) >= {'pj', 'racha', 'clasicos_seguidos'} and est['obtenidos'] == {}
    json.dumps(d)
    assert G.logros({})['obtenidos'] == {}                               # sin datos_carrera (guardado viejo)
    assert len(G.LOGROS) == 63 and {x[0] for x in G.LOGROS} == set(IDS) | set(IDS_NUEVOS) | set(IDS_0603) | {'platino', 'padrino_cemento'}
    assert set(G.CATEGORIA) == {x[0] for x in G.LOGROS}
    assert sum(len(v) for v in G._CATEGORIAS.values()) == 63
    assert set(G._CATEGORIAS) == {'titulos', 'partidos', 'plantel', 'club', 'historias'}
    assert len({x[0] for x in G.LOGROS}) == len(G.LOGROS)                # sin ids repetidos
    assert all(titulo and desc for _id, titulo, desc in G.LOGROS)


def test_pj_50_100_200_y_amistoso_no_cuenta():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(49):
        assert 'pj_50' not in G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    G.registrar_partido(e, mi, rival, 0, 0, 'amistoso')                  # no cuenta
    assert G.logros(e)['contadores']['pj'] == 49
    assert 'pj_50' in G.registrar_partido(e, mi, rival, 0, 1, 'copa')    # la copa sí, y justo en la 50ª
    assert 'pj_50' not in G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    for _ in range(48):
        G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    assert 'pj_100' in G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    for _ in range(99):
        G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    assert 'pj_200' in G.registrar_partido(e, mi, rival, 0, 1, 'liga')


def test_racha_8():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(7):
        G.registrar_partido(e, mi, rival, 2, 0, 'liga')
    G.registrar_partido(e, mi, rival, 1, 1, 'liga')                      # el empate corta la racha
    for _ in range(7):
        G.registrar_partido(e, mi, rival, 2, 0, 'liga')
    assert 'racha_8' not in _obtenidos(e)
    assert 'racha_8' in G.registrar_partido(e, mi, rival, 2, 0, 'liga')
    assert 'racha_8' in _obtenidos(e)


def test_rachas_y_conteos_nuevos():
    """v0.4.25.0: racha_5 / racha_12, invicto_10 / invicto_20, muro_5, manita, victorias_50 / 100."""
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(4):
        G.registrar_partido(e, mi, rival, 1, 0, 'liga')
    assert 'racha_5' not in _obtenidos(e) and 'muro_5' not in _obtenidos(e)
    assert set(G.registrar_partido(e, mi, rival, 1, 0, 'liga')) >= {'racha_5', 'muro_5'}
    c = G.logros(e)['contadores']
    assert (c['racha'], c['victorias'], c['invicto'], c['porteria_cero']) == (5, 5, 5, 5)
    for _ in range(4):
        G.registrar_partido(e, mi, rival, 1, 1, 'liga')                  # los empates no son victorias pero tampoco derrotas
    c = G.logros(e)['contadores']
    assert (c['racha'], c['invicto'], c['sin_ganar'], c['porteria_cero']) == (0, 9, 4, 0)
    assert 'invicto_10' in G.registrar_partido(e, mi, rival, 2, 1, 'liga')
    G.registrar_partido(e, mi, rival, 0, 1, 'liga')                      # una derrota corta el invicto
    c = G.logros(e)['contadores']
    assert (c['invicto'], c['derrotas_seguidas'], c['sin_ganar']) == (0, 1, 1)
    G.registrar_partido(e, mi, rival, 0, 3, 'liga')
    assert G.logros(e)['contadores']['derrotas_seguidas'] == 2
    G.registrar_partido(e, mi, rival, 2, 0, 'liga')
    assert G.logros(e)['contadores']['derrotas_seguidas'] == 0
    e2 = _estado(); mi2 = e2['mi_equipo']; r2 = _rivales(e2)[0]
    assert 'manita' not in G.registrar_partido(e2, mi2, r2, 4, 0, 'liga')   # 4 goles de diferencia no alcanzan
    assert 'manita' in G.registrar_partido(e2, mi2, r2, 6, 1, 'liga')
    e3 = _estado(); mi3 = e3['mi_equipo']; r3 = _rivales(e3)[0]
    for _ in range(11):
        G.registrar_partido(e3, mi3, r3, 1, 0, 'liga')
    assert 'racha_12' not in _obtenidos(e3) and 'victorias_50' not in _obtenidos(e3)
    assert 'racha_12' in G.registrar_partido(e3, mi3, r3, 1, 0, 'liga')
    for _ in range(37):
        G.registrar_partido(e3, mi3, r3, 1, 0, 'liga')
    assert G.logros(e3)['contadores']['victorias'] == 49 and 'victorias_50' not in _obtenidos(e3)
    assert 'victorias_50' in G.registrar_partido(e3, mi3, r3, 1, 0, 'liga')


def test_invicto_20_y_viajero_5():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(19):
        G.registrar_partido(e, mi, rival, 0, 0, 'liga')
    assert 'invicto_20' not in _obtenidos(e)
    assert 'invicto_20' in G.registrar_partido(e, mi, rival, 0, 0, 'copa')
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(3):
        G.registrar_partido(e, rival, mi, 0, 2, 'liga')                  # visitante y gana
    G.registrar_partido(e, mi, rival, 0, 1, 'liga')                      # un partido en casa, aunque se pierda, no corta
    G.registrar_partido(e, rival, mi, 0, 2, 'liga')
    assert 'viajero_5' not in _obtenidos(e)
    assert 'viajero_5' in G.registrar_partido(e, rival, mi, 0, 2, 'liga')
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(4):
        G.registrar_partido(e, rival, mi, 0, 2, 'liga')
    G.registrar_partido(e, rival, mi, 1, 1, 'liga')                      # un empate de visitante sí corta
    assert G.logros(e)['contadores']['visitante_ganados'] == 0


def test_clasicos_5_seguidos():
    e = _estado(); mi = e['mi_equipo']
    rc, _rn = _rivales(e)
    mi.rival = rc.nombre
    for _ in range(4):
        G.registrar_partido(e, mi, rc, 2, 0, 'liga')
    assert 'clasicos_3' in _obtenidos(e) and 'clasicos_5' not in _obtenidos(e)
    assert 'clasicos_5' in G.registrar_partido(e, mi, rc, 1, 0, 'liga')


def test_pj_300_y_500():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(299):
        G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    assert 'pj_300' not in _obtenidos(e)
    assert 'pj_300' in G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    for _ in range(199):
        G.registrar_partido(e, mi, rival, 0, 1, 'liga')
    assert 'pj_500' in G.registrar_partido(e, mi, rival, 0, 1, 'liga')


def test_racha_cuenta_de_visitante():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    for _ in range(8):
        G.registrar_partido(e, rival, mi, 0, 3, 'liga')                  # el user es visitante y gana 3-0
    assert 'racha_8' in _obtenidos(e)


def test_clasicos_3_seguidos():
    e = _estado(); mi = e['mi_equipo']
    rc, rn = _rivales(e)
    mi.rival = rc.nombre
    G.registrar_partido(e, mi, rc, 2, 0, 'liga')
    G.registrar_partido(e, mi, rc, 1, 0, 'liga')
    G.registrar_partido(e, mi, rn, 0, 1, 'liga')                         # un partido que no es clásico no rompe la cuenta
    assert 'clasicos_3' not in _obtenidos(e)
    assert 'clasicos_3' in G.registrar_partido(e, mi, rc, 3, 1, 'copa')
    e2 = _estado(); mi2 = e2['mi_equipo']
    rc2, _rn2 = _rivales(e2)
    mi2.rival = rc2.nombre
    for gl, gv in ((1, 0), (2, 0), (1, 1), (1, 0), (2, 1)):              # el empate reinicia
        G.registrar_partido(e2, mi2, rc2, gl, gv, 'liga')
    assert 'clasicos_3' not in _obtenidos(e2)
    assert 'clasicos_3' in G.registrar_partido(e2, mi2, rc2, 4, 0, 'liga')


def _ultima_jornada(e, jugada=None):
    liga, mi = e['liga'], e['mi_equipo']
    jornada = liga.num_jornadas if jugada is None else jugada
    p = next(x for x in liga.calendario if x.jornada == jornada and mi.id in (x.local_id, x.visitante_id))
    p.jugado, p.goles_local, p.goles_visitante = True, 1, 0
    return p


def test_salvado_en_la_ultima_jornada():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]; n = len(e['liga'].equipos)
    _ultima_jornada(e)
    _poner_posicion(e, n - 2)                                            # termina fuera del descenso
    assert 'salvado' in G.registrar_partido(e, mi, rival, 1, 0, 'liga', pos_antes=n - 1)
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    _ultima_jornada(e, jugada=10)                                        # no es la última jornada
    _poner_posicion(e, n - 2)
    assert 'salvado' not in G.registrar_partido(e, mi, rival, 1, 0, 'liga', pos_antes=n - 1)
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    _ultima_jornada(e)
    e['liga'].division = 2                                               # en 2ª no cuenta
    _poner_posicion(e, n - 2)
    assert 'salvado' not in G.registrar_partido(e, mi, rival, 1, 0, 'liga', pos_antes=n - 1)
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    _ultima_jornada(e)
    _poner_posicion(e, n - 1)                                            # sigue en la zona: no se salvó
    assert 'salvado' not in G.registrar_partido(e, mi, rival, 1, 0, 'liga', pos_antes=n - 1)
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    _ultima_jornada(e)
    _poner_posicion(e, n - 2)
    assert 'salvado' not in G.registrar_partido(e, mi, rival, 1, 0, 'liga', pos_antes=n - 5)   # no estaba en peligro
    assert 'salvado' not in G.registrar_partido(e, mi, rival, 1, 0, 'liga')                    # sin pos_antes tampoco


def test_titulo_y_final_continental():
    e = _estado(); e['historial'] = [{'temporada': 1, 'pos': 3, 'libertadores': 'Semifinal'}]
    assert G.revisar(e) == []
    e['historial'].append({'temporada': 2, 'pos': 1, 'libertadores': 'No clasificado'})
    assert G.revisar(e) == ['titulo_liga']
    assert G.revisar(e) == []                                            # una sola vez
    for fase, esperado in (("Subcampeón", True), ("Final", True), ("Finalista", True), ("Campeón", True),
                           ("Semifinal", False), ("Cuartos", False), ("Fase de liga", False)):
        e = _estado(); e['historial'] = [{'temporada': 1, 'pos': 5, 'libertadores': fase}]
        assert ('final_continental' in G.revisar(e)) == esperado, fase
    e = _estado(); e['historial'] = []
    e['copa_mejor_fase_temp'] = 'Finalista'
    assert 'final_continental' in G.revisar(e)                           # la temporada en curso también cuenta
    e = _estado(); e['copa_mejor_fase_temp'] = 'Semifinal'
    assert G.revisar(e) == []


def test_logros_del_historial_y_del_estado():
    """v0.4.25.0: bicampeón, tricampeón, campeón continental, temporadas, goleador de 30 y caja fuerte."""
    e = _estado()
    e['historial'] = [{'temporada': 1, 'pos': 1, 'libertadores': 'Cuartos'}]
    assert G.revisar(e) == ['titulo_liga']
    e['historial'].append({'temporada': 2, 'pos': 1, 'libertadores': 'Subcampeón'})
    nuevos = G.revisar(e)
    assert 'bicampeon' in nuevos and 'final_continental' in nuevos and 'campeon_continental' not in nuevos
    e['historial'].append({'temporada': 3, 'pos': 1, 'libertadores': 'Campeón'})
    nuevos = G.revisar(e)
    assert set(nuevos) == {'tricampeon', 'campeon_continental'}
    assert G.revisar(e) == []                                            # cada uno, una sola vez
    e = _estado()
    e['historial'] = [{'temporada': t, 'pos': 6, 'libertadores': ''} for t in range(1, 5)]
    assert G.revisar(e) == []
    e['historial'].append({'temporada': 5, 'pos': 6, 'libertadores': ''})
    assert G.revisar(e) == ['temporadas_5']
    e['historial'] += [{'temporada': t, 'pos': 6, 'libertadores': ''} for t in range(6, 11)]
    assert G.revisar(e) == ['temporadas_10']
    e = _estado(); mi = e['mi_equipo']
    mi.jugadores[0].goles = 29
    assert 'goleador_30' not in G.revisar(e)
    mi.jugadores[0].goles = 30
    assert 'goleador_30' in G.revisar(e)
    mi.balance = 549_999_999                                             # 0.4.27.0: la caja fuerte baja a 550 M
    assert 'millonario' not in G.revisar(e)
    mi.balance = 550_000_000
    assert 'millonario' in G.revisar(e)


def test_rey_continental_y_el_alpha():
    """0.4.27.0: Rey Continental = ganar la Champions y la Libertadores (en temporadas distintas, la copa de cada
    temporada se pisa con la siguiente); El Alpha = ganar la Intercontinental."""
    e = _estado(); mi = e['mi_equipo']
    dc = e.setdefault('datos_carrera', {})
    dc['copas'] = {'champions': {'campeon': mi.nombre, 'clubes': []}}
    assert 'rey_continental' not in G.revisar(e)
    dc['copas'] = {'libertadores': {'campeon': mi.nombre, 'clubes': []}}
    assert 'rey_continental' in G.revisar(e)
    assert 'el_alpha' not in G.revisar(e)
    dc['intercontinental'] = {'historial': [{'anio': 2027, 'campeon': mi.nombre, 'finalista': 'Otro',
                                             'marcador': '1-0'}]}
    assert 'el_alpha' in G.revisar(e)


def test_balon_de_oro_de_tu_club_desbloquea_su_logro():
    from alpha_football import premios as PR
    e = _estado(); mi = e['mi_equipo']
    ajeno = {'nombre': "Otro Jugador", 'equipo': "Club Ajeno", 'liga': 'X', 'goles': 20, 'asistencias': 5, 'nota': 7.4}
    PR._entregar(e, {'premio': 'balon_oro', 'datos': {'ganador': ajeno, 'podio': [ajeno], 'temporada': 1}}, gala=False)
    assert 'balon_oro' not in _obtenidos(e)
    propio = dict(ajeno, nombre="Tu Crack", equipo=mi.nombre)
    PR._entregar(e, {'premio': 'balon_oro', 'datos': {'ganador': propio, 'podio': [propio], 'temporada': 1}}, gala=False)
    assert 'balon_oro' in _obtenidos(e)
    premio = [n for n in N.lista(e) if n['tipo'] == 'premio'][0]
    assert "2026/27" in premio['cuerpo'] and "temporada 1" not in premio['cuerpo']   # año real, no el número


def _pase(e, media, de, a, propio=True):
    e['datos_carrera'].setdefault('historial_pases', []).append(
        {'temporada': 1, 'jornada': 1, 'jugador': "Jugador Prueba", 'posicion': 'DEL', 'media': media,
         'de': de, 'a': a, 'monto': 1_000_000, 'propio': propio})


def test_fichaje_84_lee_el_historial_de_pases():
    e = _estado(); mi = e['mi_equipo']
    assert 'fichaje_84' not in G.revisar(e)                              # guardado viejo, sin historial de pases
    j = mi.jugadores[0]                                                  # un 84 que ya estaba en la plantilla
    j.ataque = j.defensa = j.fisico = j.tecnica = j.mental = 84
    j.ventana_traspaso, j.canterano = '1:1', ''
    assert 'fichaje_84' not in G.revisar(e)                              # estar en la plantilla no es un fichaje
    _pase(e, 80, "Otro FC", mi.nombre)                                   # llegó con 80 y creció hasta 84
    assert 'fichaje_84' not in G.revisar(e)
    _pase(e, 90, mi.nombre, "Otro FC")                                   # venta de un 90: no es un fichaje
    assert 'fichaje_84' not in G.revisar(e)
    _pase(e, 90, "Otro FC", "Tercero FC", propio=False)                  # pase entre clubes de la IA
    assert 'fichaje_84' not in G.revisar(e)
    _pase(e, 84, "Otro FC", mi.nombre)                                   # compra de un 84
    assert 'fichaje_84' in G.revisar(e)
    ob = G.logros(e)['obtenidos']['fichaje_84']
    assert ob['temporada'] == e['temporada']
    e2 = _estado()
    _pase(e2, 86, "Libre", e2['mi_equipo'].nombre)                       # un agente libre también es fichar
    assert 'fichaje_84' in G.revisar(e2)


def test_desbloquear_publica_noticia_y_una_sola_vez():
    e = _estado()
    n = G.desbloquear(e, 'pj_50')
    assert n and n['tipo'] == 'logro' and n['importancia'] == 5
    assert n['accion'] == {'pantalla': 'career_screen', 'texto': "VER LOGROS"}
    assert n['titular'].startswith("Logro") and len(n['titular']) <= 60
    ob = G.logros(e)['obtenidos']['pj_50']
    assert ob['temporada'] == e['temporada'] and ob['jornada'] == e['liga'].jornada_actual
    antes = len(N.lista(e))
    assert G.desbloquear(e, 'pj_50') is None and len(N.lista(e)) == antes
    assert G.desbloquear(e, 'no_existe') is None
    assert G.desbloquear(e, 'racha_8', temporada=7, jornada=12)
    assert G.logros(e)['obtenidos']['racha_8'] == {'temporada': 7, 'jornada': 12}


def test_para_overlay_orden():
    e = _estado()
    assert [f['obtenido'] for f in G.para_overlay(e)] == [False] * len(G.LOGROS)
    G.desbloquear(e, 'pj_50', temporada=1, jornada=10)
    G.desbloquear(e, 'racha_8', temporada=2, jornada=3)
    filas = G.para_overlay(e)
    assert len(filas) == len(G.LOGROS) and [f['id'] for f in filas[:2]] == ['racha_8', 'pj_50']   # el más reciente arriba
    assert all(f['obtenido'] for f in filas[:2]) and not any(f['obtenido'] for f in filas[2:])
    assert all(f['titulo'] and f['descripcion'] for f in filas)
    assert (filas[0]['temporada'], filas[0]['jornada']) == (2, 3)


# ------------------------------------------------------------------ enganches
def test_armar_datos_registra_el_partido():
    from alpha_football.ui import postpartido as PP
    from alpha_football import partido_ctx as PC
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    e['liga'].jornada_actual = 1
    ctx = PC.nuevo_estado(mi, rival, [], [])
    PP.armar_datos(e, 'liga', mi, rival, 1, 0, ctx, {}, [])
    assert G.logros(e)['contadores']['pj'] == 1
    PP.armar_datos(e, 'amistoso', mi, rival, 1, 0, ctx, {}, [])
    assert G.logros(e)['contadores']['pj'] == 1


def test_generar_jornada_revisa_los_logros():
    from alpha_football import noticias_gen as NG
    e = _estado(); e['historial'] = [{'temporada': 1, 'pos': 1}]
    import random
    NG.generar_jornada(e, rng=random.Random(1))
    assert 'titulo_liga' in _obtenidos(e)


def test_el_cierre_de_temporada_revisa_los_logros():
    from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada
    e = _estado(); _poner_posicion(e, 1)
    avanzar_nueva_temporada(e)
    ob = G.logros(e)['obtenidos']
    assert e['temporada'] == 2 and ob.get('titulo_liga', {}).get('temporada') == 1


# ------------------------------------------------------------------ 0.6.0.3
def _campana(e, temporada=1, pos=1, division=1, fase='', derrotas=3, **mas):
    e.setdefault('historial', []).append(dict({'temporada': temporada, 'equipo': e['mi_equipo'].nombre, 'pos': pos,
                                               'division': division, 'derrotas': derrotas, 'libertadores': fase}, **mas))


def _copa_nacional(e, temporada=1, club=None):
    e['datos_carrera'].setdefault('titulos_copa_nacional', []).append(
        {'temporada': temporada, 'pais': 'premier', 'club': club or e['mi_equipo'].nombre})


def test_la_segunda_no_es_la_liga():
    e = _estado()
    for t in (1, 2, 3):
        _campana(e, t, division=2)
    assert G.revisar(e) == ['campeon_segunda']
    e = _estado()                                                        # registro viejo sin división
    e['historial'] = [{'temporada': 1, 'equipo': e['mi_equipo'].nombre, 'pos': 1}]
    e['datos_carrera']['ascendidos'] = {e['mi_equipo'].nombre: 2}
    assert set(G.revisar(e)) == {'campeon_segunda', 'ascenso'}
    G.desbloquear(e, 'titulo_liga')                                      # lo ya obtenido no se quita
    G.revisar(e)
    assert 'titulo_liga' in _obtenidos(e)


def test_ascenso_y_copa_nacional():
    e = _estado(); _campana(e, pos=2, division=2)
    assert G.revisar(e) == []
    e['historial'][-1]['ascenso'] = True
    assert G.revisar(e) == ['ascenso']
    e = _estado(); e['datos_carrera']['momentos'] = {'lista': [{'tipo': 'ascenso', 'temporada': 1}]}
    assert G.revisar(e) == ['ascenso']
    e = _estado(); _copa_nacional(e)
    assert G.revisar(e) == ['copa_nacional']


def test_doblete_triplete_e_invicto():
    e = _estado(); _campana(e, 1); _copa_nacional(e, 2)                  # en temporadas distintas no hay doblete
    assert not {'doblete', 'triplete', 'invicto_liga'} & set(G.revisar(e))
    _copa_nacional(e, 1)
    nuevos = G.revisar(e)
    assert 'doblete' in nuevos and 'triplete' not in nuevos
    e['datos_carrera']['campeones_copas'] = [{'temporada': 1, 'champions': e['mi_equipo'].nombre}]
    assert 'triplete' in G.revisar(e)
    e = _estado(); _campana(e, derrotas=1)
    assert 'invicto_liga' not in G.revisar(e)
    _campana(e, 2, division=2, derrotas=0)                               # invicto en segunda no cuenta
    assert 'invicto_liga' not in G.revisar(e)
    _campana(e, 3, derrotas=0)
    assert 'invicto_liga' in G.revisar(e)


def test_titulo_con_dos_clubes():
    e = _estado(); _campana(e, 1); _copa_nacional(e, 2)
    assert 'titulo_dos_clubes' not in G.revisar(e)
    _copa_nacional(e, 3, club="Otro FC")
    assert 'titulo_dos_clubes' in G.revisar(e)


def test_umbrales_nuevos_y_tandas():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    c = G.logros(e)['contadores']
    c['victorias'], c['pj'] = 198, 748
    nuevos = G.registrar_partido(e, mi, rival, 1, 0, 'liga')
    assert 'victorias_200' not in nuevos and 'pj_750' not in nuevos
    nuevos = G.registrar_partido(e, mi, rival, 1, 0, 'liga')
    assert 'victorias_200' in nuevos and 'pj_750' in nuevos
    assert 'tanda_1' not in G.registrar_partido(e, mi, rival, 1, 1, 'copa', penales='3-4')     # perdida
    assert 'tanda_1' not in G.registrar_partido(e, rival, mi, 1, 1, 'copa', penales='4-3')     # perdida de visitante
    assert 'tanda_1' in G.registrar_partido(e, rival, mi, 0, 0, 'copa', penales='2-4')
    for _ in range(3):
        assert 'tanda_5' not in G.registrar_partido(e, mi, rival, 1, 1, 'copa', penales='5-4')
    assert 'tanda_5' in G.registrar_partido(e, mi, rival, 1, 1, 'copa', penales='5-4')


def _goles(local, visitante, orden):
    return [{'tipo': 'gol', 'minuto': 10 * (i + 1), 'equipo_id': (local if x == 'l' else visitante).id}
            for i, x in enumerate(orden)]


def test_remontada_y_goleada_en_el_clasico():
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    ev = _goles(mi, rival, 'vllv l'.replace(' ', ''))                    # nunca dos abajo
    assert 'remontada' not in G.registrar_partido(e, mi, rival, 3, 2, 'liga', eventos=ev)
    ev = _goles(mi, rival, 'vvll')                                       # empata, no gana
    assert 'remontada' not in G.registrar_partido(e, mi, rival, 2, 2, 'liga', eventos=ev)
    ev = _goles(rival, mi, 'llvvv')                                      # de visitante
    assert 'remontada' in G.registrar_partido(e, rival, mi, 2, 3, 'liga', eventos=ev)
    assert 'clasico_goleada' not in G.registrar_partido(e, mi, rival, 4, 0, 'liga')            # no es clásico
    mi.rival = rival.nombre
    assert 'clasico_goleada' not in G.registrar_partido(e, mi, rival, 2, 0, 'liga')
    assert 'clasico_goleada' in G.registrar_partido(e, mi, rival, 3, 0, 'liga')


def test_canteranos():
    from alpha_football import partido_ctx as PC
    e = _estado(); mi = e['mi_equipo']; rival = _rivales(e)[0]
    once = mi.jugadores[:11]
    for j in once[:4]:
        j.canterano = mi.nombre
    ctx = PC.nuevo_estado(mi, rival, once, rival.jugadores[:11])
    assert 'canteranos_5' not in G.registrar_partido(e, mi, rival, 0, 0, 'liga', ctx=ctx)
    once[4].canterano = mi.nombre
    assert 'canteranos_5' in G.registrar_partido(e, mi, rival, 0, 0, 'liga', ctx=ctx)

    e = _estado(); mi = e['mi_equipo']; j = mi.jugadores[0]
    j.ataque = j.defensa = j.fisico = j.tecnica = j.mental = 79
    j.canterano = mi.nombre
    assert not {'canterano_80', 'debut_canterano'} & set(G.revisar(e))
    j.ataque = j.defensa = j.fisico = j.tecnica = j.mental = 80
    assert G.revisar(e) == ['canterano_80']
    e['datos_carrera']['album'] = {'jugadores': {'x': {'como': 'cantera', 'filas': {}}}}
    assert 'debut_canterano' not in G.revisar(e)
    e['datos_carrera']['album']['jugadores']['x']['filas'] = {f"1|{mi.nombre}": "1,0,0,0,6,1"}
    assert 'debut_canterano' in G.revisar(e)


def test_capitanes():
    e = _estado()
    assert not {'capitan_trofeo', 'capitan_50', 'capitan_formado'} & set(G.revisar(e))
    assert 'capitania' not in e['datos_carrera']                         # solo se lee
    e['datos_carrera']['capitania'] = {'partidos': {'7': 49, '8': 3}, 'trofeos': {}, 'formados': 0}
    assert G.revisar(e) == []
    e['datos_carrera']['capitania'] = {'partidos': {'7': 50}, 'trofeos': {'7': 1}, 'formados': 1}
    assert set(G.revisar(e)) == {'capitan_trofeo', 'capitan_50', 'capitan_formado'}


def test_club_e_historias():
    from alpha_football import ciudad, patrocinios
    e = _estado(); c = ciudad.asegurar(e); p = patrocinios.datos(e)

    def niveles(n, estadio):
        c['nivel'] = {k: n for k in c['nivel']}
        c['nivel']['estadio'] = estadio

    niveles(2, 4); p['reputacion'] = 79
    assert G.revisar(e) == []
    niveles(3, 4); p['reputacion'] = 80
    assert set(G.revisar(e)) == {'ciudad_3', 'marcas_80'}
    niveles(5, 5)
    assert set(G.revisar(e)) == {'ciudad_5', 'estadio_5'}
    d = e['datos_carrera']['historias'] = {'terminadas': []}
    assert G.revisar(e) == []
    d['terminadas'] = [{'id': 'h0'}]
    assert G.revisar(e) == ['historia_1']
    d['terminadas'] = [{'id': f'h{i}'} for i in range(11)] + [{'id': 'h0'}]        # repetida no suma
    assert G.revisar(e) == []
    d['terminadas'].append({'id': 'h11'})
    assert G.revisar(e) == ['historias_12']


def test_copa_alpha_y_retos_no_suman():
    for clave in ('torneo_libre', 'reto_partido'):
        e = _estado(); mi = e['mi_equipo']; _campana(e); e[clave] = {'t': 1}
        assert G.revisar(e) == [] and G.registrar_partido(e, mi, _rivales(e)[0], 9, 0, 'liga') == []
        assert G.logros(e)['contadores']['pj'] == 0


def test_partida_vieja_un_solo_resumen():
    e = _estado(); del G.logros(e)['revision']
    for t in range(1, 6):
        _campana(e, t)
    G.logros(e)['contadores']['victorias'] = 200
    antes = len(N.lista(e))
    nuevos = G.revisar(e)
    assert {'titulo_liga', 'tricampeon', 'temporadas_5', 'victorias_200'} <= set(nuevos)
    assert len(N.lista(e)) == antes + 1
    n = N.lista(e)[0]
    assert n['titular'].startswith("Logros reconocidos") and "Tricampeón" in n['cuerpo']
    assert G.revisar(e) == [] and len(N.lista(e)) == antes + 1
    _copa_nacional(e, 1)                                                 # lo que venga después sí se avisa solo
    assert set(G.revisar(e)) == {'copa_nacional', 'doblete'} and len(N.lista(e)) == antes + 3
    e = _estado(); del G.logros(e)['revision']; _copa_nacional(e)        # si es uno solo, va con su noticia
    antes = len(N.lista(e))
    assert G.revisar(e) == ['copa_nacional']
    assert len(N.lista(e)) == antes + 1 and N.lista(e)[0]['titular'].startswith("Logro:")


def test_progreso_y_categoria():
    e = _estado(); G.logros(e)['contadores']['victorias'] = 36
    filas = {f['id']: f for f in G.para_overlay(e)}
    assert filas['victorias_50']['progreso'] == (36, 50) and filas['victorias_50']['categoria'] == 'partidos'
    assert filas['titulo_liga']['progreso'] is None and filas['historia_1']['progreso'] is None
    assert filas['historias_12']['progreso'] == (0, 12) and filas['ciudad_3']['progreso'] == (1, 3)
    G.logros(e)['contadores']['victorias'] = 70
    G.desbloquear(e, 'pj_50')
    filas = {f['id']: f for f in G.para_overlay(e)}
    assert filas['victorias_50']['progreso'] == (50, 50) and filas['pj_50']['progreso'] == (50, 50)


def test_el_cierre_reconoce_el_ascenso():
    from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada
    e = _estado(); arriba = e['liga']
    abajo = e['segunda_division'][arriba.tipo]
    mi = abajo.equipos[0]
    e['liga'], e['mi_equipo'], e['liga_usuario_division'] = abajo, mi, 2
    L.inicializar_calendario_liga(abajo)
    _poner_posicion(e, 1)
    avanzar_nueva_temporada(e)
    assert e['historial'][-1]['ascenso'] and e['historial'][-1]['division'] == 2
    assert {'ascenso', 'campeon_segunda'} <= _obtenidos(e) and 'titulo_liga' not in _obtenidos(e)


def test_partida_del_leicester():
    from alpha_football.ui.menu import _aplicar_estado_cargado
    from alpha_football.ui.save_slots_screen import estado_juego_actual
    copia = os.path.expanduser('~/.cache/afx/leicester/slot_1.json')
    if not os.path.exists(copia):
        return
    with tempfile.TemporaryDirectory() as carpeta:
        shutil.copy(copia, save.ruta_slot(1, carpeta))

        def cargar():
            e = {}
            assert _aplicar_estado_cargado(e, save.cargar_slot(1, carpeta))
            return e

        e = cargar()
        antes = len(N.lista(e))
        nuevos = G.revisar(e)
        print(f"    Leicester reconoce: {nuevos}")
        assert len(N.lista(e)) <= antes + 1 and len(G.para_overlay(e)) == len(G.LOGROS)
        obtenidos = _obtenidos(e)
        _GUARDAR(estado_juego_actual(e), 1, "Leicester", carpeta)
        e = cargar()
        assert _obtenidos(e) == obtenidos and G.logros(e)['revision'] == G._REVISION
        assert G.revisar(e) == []


# ------------------------------------------------------------------ interfaz
def test_career_overlay():
    e = _estado()
    pygame.event.clear()
    assert C.render(screen, e) is None                                   # sin overlay, sin logros obtenidos
    assert not e.get('career_logros')
    _clic(C.R_LOGROS.center)
    assert C.render(screen, e) is None and e['career_logros'] is True    # el botón lo abre
    pygame.event.clear()
    assert C.render(screen, e) is None                                   # con 0 obtenidos dibuja
    _tecla(pygame.K_ESCAPE)
    assert C.render(screen, e) is None and not e['career_logros']        # ESC lo cierra sin volver
    _tecla(pygame.K_ESCAPE)
    assert C.render(screen, e) == 'volver'                               # cerrado, ESC sí vuelve
    _tecla(pygame.K_l)
    assert C.render(screen, e) is None and e['career_logros'] is True    # la tecla L lo abre
    _clic((5, 5))                                                        # clic fuera del panel lo cierra
    assert C.render(screen, e) is None and not e['career_logros']
    _tecla(pygame.K_l); C.render(screen, e)
    _clic((LP.R_PANEL.centerx, LP.R_PANEL.bottom - 6))                     # clic dentro no lo cierra
    assert C.render(screen, e) is None and e['career_logros'] is True
    for _ in range(len(G.LOGROS)):                                            # la rueda desplaza sin pasarse
        _rueda(-1); C.render(screen, e)
    assert e['career_logros_scroll'] == LP.tope(e) == LP.renglones(len(G.LOGROS)) - LP.FILAS
    for _ in range(len(G.LOGROS)):
        _rueda(1); C.render(screen, e)
    assert e['career_logros_scroll'] == 0
    _tecla(pygame.K_DOWN); C.render(screen, e)
    assert e['career_logros_scroll'] == 1
    vistos = []                                                          # las secciones, con flechas y con clic
    for k, r in LP.rects_secciones()[1:]:
        _tecla(pygame.K_RIGHT); C.render(screen, e)
        assert LP.seccion(e) == k and e['career_logros_scroll'] == 0
        vistos += [f['id'] for f in LP.visibles(e)]
        assert all(f['categoria'] == k for f in LP.visibles(e))
    assert sorted(vistos) == sorted(i for i, _t, _d in G.LOGROS)                                 # ninguno se queda sin sección
    _clic(LP.rects_secciones()[0][1].center); C.render(screen, e)
    assert LP.seccion(e) == 'todos'
    avances = [LP._avance(f) for f in LP.visibles(e) if not f['obtenido']]
    assert avances == sorted(avances, reverse=True)                      # el más cercano, primero
    assert all(LP.R_PANEL.contains(LP.rect_logro(i)) for i in range(LP.FILAS * LP.COLUMNAS))
    for i in IDS[:4]:
        G.desbloquear(e, i)
    pygame.event.clear()
    assert C.render(screen, e) is None                                   # con obtenidos y pendientes dibuja


def test_registro_ayuda_y_atajos():
    from alpha_football.ui import ayuda, atajos
    items = ayuda.AYUDA['career_screen']({})
    assert len(items) >= 3
    for rect, titulo, texto in items:
        assert pygame.Rect(0, 0, 1280, 720).contains(rect) and titulo and 0 < len(texto) <= 110, (titulo, texto)
    assert any(tuple(r) == tuple(C.R_LOGROS) for r, _t, _x in items)
    a = atajos.ATAJOS['career_screen']
    assert "L Logros" in a and "H Ayuda" in a and len(a) <= 150


if __name__ == '__main__':
    fallos = 0
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_') and callable(f):
            try:
                f(); print(f"  {nombre}: OK")
            except Exception as ex:
                fallos += 1; print(f"  {nombre}: FALLA {type(ex).__name__}: {ex}")
    sys.exit(1 if fallos else 0)
