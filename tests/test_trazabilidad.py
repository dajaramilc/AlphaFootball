"""Trazabilidad: lo que pasa en una parte del juego se nombra en las demás (estadios, rachas y patrocinadores)."""
import sys, os, json, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import logging
logging.disable(logging.DEBUG)

from alpha_football import estadios as E, noticias as N, noticias_gen as G, patrocinios as P, save
from alpha_football.ui import league_screen as L
from test_auditoria_logica import _base


def _estado():
    e = _base('premier', 1)
    e['datos_carrera'].pop('noticias', None)
    e['datos_carrera'].pop('noticias_gen', None)
    L.inicializar_calendario_liga(e['liga'])
    return e


def _casa(e, equipo):
    """Sus partidos de local, en orden."""
    return sorted((p for p in e['liga'].calendario if p.local_id == equipo.id), key=lambda p: p.jornada)


def _jugar(p, gl, gv):
    p.goles_local, p.goles_visitante, p.jugado = gl, gv, True


def _de(e, **campos):
    return [n for n in N.lista(e) if all(n.get(k) == v for k, v in campos.items())]


def test_local_que_pierde_nombra_su_estadio():
    e = _estado(); mi = e['mi_equipo']
    p = _casa(e, mi)[0]
    _jugar(p, 0, 2)
    G._resultados(e, random.Random(1))
    def mias():
        return [n for n in _de(e, tipo='resultado') if mi.id in n['equipos_ids']]
    n = mias()[0]
    assert E.nombre(e, mi) in n['cuerpo'] and mi.nombre in n['cuerpo'], n
    G._resultados(e, random.Random(1))
    assert len(mias()) == 1


def test_ajenos_y_visita_dicen_donde():
    e = _estado(); liga = e['liga']
    otro = next(x for x in liga.equipos if x.id != e['mi_equipo'].id)
    estadio = E.nombre(e, otro)
    vistos = set()
    for jornada in range(1, 4):
        for gl, gv in ((0, 6), (6, 0), (3, 3)):
            c = {'p': type('P', (), {'jornada': jornada})(), 'loc': otro, 'vis': e['mi_equipo'], 'gl': gl, 'gv': gv,
                 'diff': abs(gl - gv), 'gana': otro if gl > gv else e['mi_equipo'] if gv > gl else None,
                 'pierde': e['mi_equipo'] if gl > gv else otro if gv > gl else None, 'tipo': 'goleada'}
            frase = G._frase_resultado(c, E.en(e, otro))
            assert frase.count(estadio.split(' ', 1)[-1]) == 1, frase
            vistos.add(frase)
    assert len(vistos) == 9


def test_neutral_no_dice_local():
    e = _estado()
    txt = G._fiesta(e, e['mi_equipo'])
    assert E.nombre(e, e['mi_equipo']) in txt and 'local' not in txt and 'en casa' not in txt


def test_rachas_una_sola_vez():
    e = _estado(); mi = e['mi_equipo']
    casa = _casa(e, mi)
    for i, p in enumerate(casa[:8]):
        _jugar(p, 2, 0 if i < 7 else 3)          # siete ganados y el octavo perdido
        for q in e['liga'].calendario:
            if q.jornada == p.jornada and q is not p:
                _jugar(q, 1, 1)
        antes = len(N.lista(e))
        G._casas(e, None); G._casas(e, None)
        nuevas = [n for n in N.lista(e)[:len(N.lista(e)) - antes] if mi.id in n['equipos_ids']]
        if i == 5:
            assert len(nuevas) == 1 and 'fortín' in nuevas[0]['titular'].lower(), nuevas
        elif i == 7:
            assert len(nuevas) == 1 and nuevas[0]['titular'].startswith(('Se cae', 'Cayó')), nuevas
            assert E.nombre(e, mi) in nuevas[0]['cuerpo']
        else:
            assert not nuevas, (i, nuevas)


def test_casa_embrujada():
    e = _estado(); mi = e['mi_equipo']
    for i, p in enumerate(_casa(e, mi)[:5]):
        _jugar(p, 0, 1)
        G._casas(e, None)
        assert len([n for n in _de(e, tipo='crisis') if mi.id in n['equipos_ids']]) == (1 if i >= 3 else 0)


def _noticias_patro(e):
    return [n for n in N.lista(e) if str(n.get('clave', '')).startswith('patro:')]


def test_firma_vence_rescinde_sin_duplicar():
    e = _estado(); mi = e['mi_equipo']
    mi.balance = 10 ** 10
    marca = P.datos(e)['contratos']['camiseta']['marca']
    assert P.rescindir(e, 'camiseta')[0]
    assert len(_noticias_patro(e)) == 1 and marca in _noticias_patro(e)[0]['titular']
    o = P.generar_ofertas(e, 'camiseta', random.Random(2))[0]
    assert P.firmar(e, o['id'])[0]
    ns = _noticias_patro(e)
    assert len(ns) == 1 and o['marca'] in ns[0]['cuerpo'] and marca in ns[0]['cuerpo']      # mismo día: una sola
    assert P.rescindir(e, 'manga')[0]
    assert len(_noticias_patro(e)) == 1 and len(_noticias_patro(e)[0]['cambios']) == 2
    e['datos_carrera']['noticias'] = []
    for esp, c in P.datos(e)['contratos'].items():
        if c:
            c['anios'] = 1
            c['cumplido_ultima'] = False
    P.cierre_contratos(e, random.Random(3))
    ns = _noticias_patro(e)
    assert len(ns) == 1 and {c[0] for c in ns[0]['cambios']} == {'vence'}, ns
    assert not any(c[1] == 'estadio' for c in ns[0]['cambios'])


def test_renovar_no_es_cambio_y_no_renovar_se_cuenta_al_cerrar_la_ventana():
    e = _estado()
    for c in P.datos(e)['contratos'].values():
        if c:
            c['anios'], c['cumplido_ultima'] = 1, True
    vieja = P.datos(e)['contratos']['camiseta']['marca']
    P.cierre_contratos(e, random.Random(4))
    renovaciones = {o['espacio']: o for o in P.datos(e)['ofertas'] if o.get('renovacion')}
    assert 'camiseta' in renovaciones and not _noticias_patro(e)
    assert P.firmar(e, renovaciones['camiseta']['id'])[0]
    n = _noticias_patro(e)[0]
    assert n['cambios'][0][0] == 'renueva' and vieja in n['titular']
    e['datos_carrera']['noticias'] = []
    anterior = P._ventana
    P._ventana = lambda estado: None
    try:
        P.revisar_jornada(e)
        P.revisar_jornada(e)
    finally:
        P._ventana = anterior
    ns = _noticias_patro(e)
    assert len(ns) == 1 and ('manga' in renovaciones) == any(c[1] == 'manga' for c in ns[0]['cambios']), ns


def test_cambio_ajeno_se_ve_en_el_estadio_y_sobrevive_al_guardado():
    e = _estado(); mi = e['mi_equipo']
    otro = next(x for x in e['liga'].equipos if x.id != mi.id)
    antes = E.nombre(e, otro)

    class _Estadio(random.Random):
        def choice(self, seq):
            return 'estadio' if seq == ('camiseta', 'estadio') else super().choice(seq)
    c = P._cambiar_marca(e, otro, e['liga'].tipo, _Estadio(1))
    assert c['estadio_antes'] == antes and c['estadio'] == E.nombre(e, otro) != antes
    assert c['marca'] in E.nombre(e, otro)
    from alpha_football.ui.save_slots_screen import estado_juego_actual
    with tempfile.TemporaryDirectory() as d:
        save.guardar_partida(estado_juego_actual(e), os.path.join(d, "slot_1.json"))
        cargado = save.cargar_slot(1, carpeta=d).to_dict()
    assert cargado['datos_carrera']['patrocinios_mundo'] == e['datos_carrera']['patrocinios_mundo']


def test_temporada_nueva_noticias_y_club_editado():
    e = _estado(); mi = e['mi_equipo']
    editado = next(x for x in e['liga'].equipos if x.id != mi.id)
    editado.patrocinios = {'camiseta': 'Adibas'}
    hechos = P.mundo_nueva_temporada(e, random.Random(5))
    mundo = P.mundo(e)
    assert hechos >= 5 and editado.nombre not in mundo and mi.nombre not in mundo
    assert 1 <= len([n for n in N.lista(e) if n['tipo'] == 'economia']) <= P.MAX_NOTICIAS_MUNDO
    assert P.mundo_nueva_temporada(e, random.Random(5)) == 0                    # una vez por temporada
    json.dumps(mundo)
    ropa = {P.nombre_marca(m[0]) for m in P.MARCAS if m[1] == 'ropa deportiva'}
    for club in mundo.values():
        assert not ropa & {P.nombre_marca(m) for m in club.values()}


def test_partida_vieja_sin_la_clave():
    e = _estado()
    e['datos_carrera'].pop('patrocinios_mundo', None)
    for club in e['liga'].equipos:
        assert E.nombre(e, club)
    assert P.mundo(e) == {} and P.mundo(None) == {}


def test_al_cambiar_de_club_el_que_dejas_conserva_sus_marcas():
    e = _estado(); mi = e['mi_equipo']
    estadio = E.nombre(e, mi)
    e['mi_equipo'] = next(x for x in e['liga'].equipos if x.id != mi.id)
    P.datos(e)
    assert E.nombre(e, mi) == estadio


def test_torneo_libre_sin_noticias():
    e = _estado(); e['torneo_libre'] = True
    P._noticia(e, 'firma', 'camiseta', 'Adibas')
    assert not _noticias_patro(e)


def test_subir_un_canterano_es_noticia():
    from alpha_football import cantera as C
    e = _estado(); mi = e['mi_equipo']
    j = C.cantera(e)[0]
    del mi.jugadores[-3:]
    assert C.subir(e, j.id)[0]
    n = _de(e, tipo='cantera')[0]
    assert j.apellido in n['titular'] and E.nombre(e, mi) in n['cuerpo']


def test_marca_vigente_tras_dejar_club_editado():
    e = _estado(); mi = e['mi_equipo']
    mi.patrocinios = {'camiseta': 'Adibas'}
    contratos = P.datos(e)['contratos']
    contratos['camiseta']['marca'] = 'Marca vigente'
    e['mi_equipo'] = next(x for x in e['liga'].equipos if x.id != mi.id)
    P.datos(e)
    assert P.marca_vigente(e, mi, 'camiseta') == 'Marca vigente'


def test_noticias_patrocinio_separadas_por_club():
    e = _estado(); primero = e['mi_equipo']
    P._noticia(e, 'firma', 'camiseta', 'Primera')
    e['mi_equipo'] = next(x for x in e['liga'].equipos if x.id != primero.id)
    P._noticia(e, 'firma', 'camiseta', 'Segunda')
    assert len(_noticias_patro(e)) == 2


def test_rescindir_y_volver_a_firmar_es_regreso():
    e = _estado(); e['mi_equipo'].balance = 10 ** 10
    contrato = dict(P.datos(e)['contratos']['camiseta'])
    assert P.rescindir(e, 'camiseta')[0]
    oferta = dict(contrato, id=987654)
    P.datos(e)['ofertas'].append(oferta)
    assert P.firmar(e, oferta['id'])[0]
    n = _noticias_patro(e)[0]
    assert n['cambios'][0][0] == 'regresa' and 'vuelve' in n['cuerpo'].lower()


def test_rachas_simultaneas_se_cuentan_todas():
    e = _estado(); liga = e['liga']
    jornada = 10
    equipos = []
    for eq in liga.equipos:
        partidos = [p for p in _casa(e, eq) if p.jornada <= jornada]
        if partidos and partidos[-1].jornada == jornada and len(partidos) >= 4:
            equipos.append(eq)
            for p in partidos[-4:]:
                _jugar(p, 0, 1)
    assert len(equipos) >= 2
    G._casas(e, None)
    noticia = N.lista(e)[0]
    assert all(eq.id in noticia['equipos_ids'] and eq.nombre in noticia['cuerpo'] for eq in equipos)


def test_racha_sustituye_derrota_local_ordinaria():
    e = _estado(); mi = e['mi_equipo']; partidos = _casa(e, mi)
    for p in partidos[:4]:
        _jugar(p, 0, 1)
    e['primera_division'] = {}; e['segunda_division'] = {}
    from alpha_football.data import clasicos
    nivel, clasico = G._nivel, clasicos.es_clasico
    G._nivel, clasicos.es_clasico = lambda equipo: 70, lambda a, b: False
    try:
        G._resultados(e, None); G._casas(e, None)
    finally:
        G._nivel, clasicos.es_clasico = nivel, clasico
    noticias = [n for n in N.lista(e) if mi.id in n['equipos_ids'] and n['tipo'] in ('crisis', 'resultado')]
    assert len(noticias) == 1
    rival = next(x for x in e['liga'].equipos if x.id == partidos[3].visitante_id)
    assert rival.nombre in noticias[0]['cuerpo'] and '1-0' in noticias[0]['cuerpo']


def test_resultado_purgado_no_reaparece():
    e = _estado(); mi = e['mi_equipo']; p = _casa(e, mi)[0]
    _jugar(p, 0, 5)
    ligas = G._ligas
    G._ligas = lambda estado: [(e['liga'], False)]
    try:
        G._resultados(e, None)
        assert _de(e, tipo='resultado')
        e['datos_carrera']['noticias'] = []
        G._resultados(e, None)
        assert not _de(e, tipo='resultado')
        json.dumps(e['datos_carrera']['noticias_gen'])
    finally:
        G._ligas = ligas


def test_titulares_largos_no_cortan_rival():
    e = _estado(); liga = e['liga']; loc, vis = liga.equipos[:2]
    loc.nombre = 'Wolverhampton Metropolitano W'
    vis.nombre = 'Real Deportivo Internacional Largo'
    p = type('P', (), {'jornada': 1})()
    for tipo in ('clasico', 'goleada'):
        c = {'p': p, 'loc': loc, 'vis': vis, 'gl': 5, 'gv': 0, 'diff': 5,
             'gana': loc, 'pierde': vis, 'tipo': tipo}
        titular, cuerpo = G._texto_resultado(e, liga, c, 'el estadio')
        assert len(titular) <= N.MAX_TITULAR
        assert vis.nombre in cuerpo


def test_patrocinios_se_mueven_en_su_continente():
    from alpha_football import temporadas as TS, calendario as CAL
    e = _estado(); propio = CAL.continente(e); otro = TS.otro(propio)
    P.mundo_nueva_temporada(e, random.Random(5))
    mundo = P.mundo(e)
    ligas_otras = [liga for tipo, liga in e['primera_division'].items() if TS.continente_de(tipo) == otro]
    assert not any(eq.nombre in mundo for liga in ligas_otras for eq in liga.equipos)
    assert P.mundo_nueva_temporada(e, random.Random(6), continente=otro) > 0
    assert any(eq.nombre in mundo for liga in ligas_otras for eq in liga.equipos)
    assert P.mundo_nueva_temporada(e, random.Random(6), continente=otro) == 0


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f()
            print('OK', nombre)
