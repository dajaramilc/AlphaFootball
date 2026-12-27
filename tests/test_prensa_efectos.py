"""0.6.0.4: consecuencias de la rueda de prensa (prensa_efectos): varias preguntas, medios, promesas, topes."""
import sys, os, copy, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado, _situar, _clasico, _tabla, _rival, _declaraciones, _morales   # noqa: E402 (arma pygame)
from alpha_football import finanzas as F, directiva as D, noticias as N, charla
from alpha_football import prensa as P
from alpha_football import prensa_efectos as E
from alpha_football.prensa_banco_medios import BANCO_MEDIOS


def _pre(e, jornada=1):
    p, local, visit = _clasico(e, jornada)
    return P.evaluar_pre(e, local, visit, 'liga'), local, visit


def _poner(conf, *tonos):
    """La pregunta actual ofrece exactamente estos tonos."""
    conf['pregunta'] = {'texto': conf['pregunta']['texto'], 'respuestas': {t: f"Vamos a ganar, en tono {t}" for t in tonos or P.TONOS}}


def _decir(e, tono):
    conf = e['prensa_overlay']
    _poner(conf)
    return P.responder(e, conf, tono)


def _jurar(conf):
    """Deja en la pregunta dos respuestas que sí prometen ganar."""
    conf['pregunta']['respuestas'].update(motivador="Vamos a ganar este partido.", provocador="Hoy no hay quien nos pare.")


def _rueda(e, *tonos):
    """Responde la rueda abierta con esos tonos (el último se repite) y devuelve el cierre."""
    conf, i = e['prensa_overlay'], 0
    while True:
        _decir(e, tonos[min(i, len(tonos) - 1)])
        i += 1
        if not P.siguiente(e):
            return conf['cierre']


_FAVORITO = charla.favorito


def _favorito_es(n=None):
    """Fija quién es claramente mejor (1 tú, -1 el rival, 0 parejos); sin valor vuelve al de verdad."""
    charla.favorito = _FAVORITO if n is None else (lambda _a, _b: n)


def test_medios_y_tonos():
    assert len(P.MEDIOS) == 9 and P.MEDIOS is E.MEDIOS
    assert all({'nombre', 'periodistas', 'estilo'} <= set(m) for m in P.MEDIOS.values())
    assert len({m['nombre'] for m in P.MEDIOS.values()}) == 9
    assert all(len(m['periodistas']) == 3 for m in P.MEDIOS.values())
    assert P.trato(_estado()) == {m: 50 for m in P.MEDIOS}


def test_textos_del_banco():
    preguntas = [q for g in BANCO_MEDIOS.values() for q in g]
    assert len(preguntas) >= 12 and len({q['texto'] for q in preguntas}) == len(preguntas)
    respuestas = [t for q in preguntas for t in q['respuestas'].values()]
    assert len(set(respuestas)) == len(respuestas)
    for q in preguntas:
        assert len(q['respuestas']) == 4 and set(q['respuestas']) <= set(P.TONOS), q['texto']
        assert all(len(t) <= 130 and '—' not in t for t in q['respuestas'].values()), q['texto']
    for grupo in ('cumplida', 'rota', 'empate'):
        for q in BANCO_MEDIOS[grupo]:
            for autor in ('', "Nombre Larguísimo Del Jugador"):
                r = {'resultado': grupo, 'frase': "palabra " * 17, 'autor': autor}
                texto = E._de_promesa(random.Random(q['texto']), r, {})['texto']
                assert len(texto) <= 150 and '{' not in texto, texto
    for grupo in ('contradiccion', 'mal_trato', 'racha_mala', 'racha_buena'):
        for q in BANCO_MEDIOS[grupo]:
            largo = E._llenar(q, {'rival': "Manchester Billete", 'club': "Manchester Billete",
                                  'medio': E.MEDIOS['sensacionalista']['nombre'], 'racha': 12})
            assert len(largo['texto']) <= 150 and '{' not in largo['texto'] + " ".join(largo['respuestas'].values()), largo


def test_numero_de_preguntas_sin_repetidas_y_deterministas():
    e = _estado()
    conf, local, visit = _pre(e)                                         # clásico: partido grande
    assert conf['grande'] and len(conf['preguntas']) == 3 and conf['i'] == 0 and conf['cierre'] is None
    assert len({q['texto'] for q in conf['preguntas']}) == 3
    assert conf['preguntas'][0]['texto'] == conf['pregunta']['texto']
    assert all(q['medio'] in conf['medios'] and q['periodista'] == P.MEDIOS[q['medio']]['periodistas'][conf['gente'][q['medio']]] for q in conf['preguntas'])
    assert all(len(q['texto']) <= 150 and '{' not in q['texto'] for q in conf['preguntas'])
    copia = copy.deepcopy(conf['preguntas'])
    assert P.evaluar_pre(e, local, visit, 'liga') is conf and conf['preguntas'] == copia
    e.pop('prensa_overlay')
    assert P.evaluar_pre(e, local, visit, 'liga')['preguntas'] == copia
    e = _estado()
    p, local, visit = _situar(e, 1)
    _tabla(e, 6, 7)
    conf = P.evaluar_pre(e, local, visit, 'liga')                        # debut: partido normal
    assert conf['motivo'] == 'debut' and not conf['grande'] and len(conf['preguntas']) == 2
    assert len({q['texto'] for q in conf['preguntas']}) == 2
    # con un jugador en la mesa, todas salen del banco del jugador
    e = _estado()
    conf, _l, _v = _pre(e)
    del_jugador = {q['texto'].replace('{rival}', conf['rival']).replace('{club}', conf['club'])
                   for q in P.BANCO_JUGADOR['pre']}
    base = dict(conf, habla='jugador', pregunta=dict(P.BANCO_JUGADOR['pre'][0], usa_jugador=False))
    E.armar(e, base, {}, base['pregunta'])
    assert all(q['texto'] in del_jugador for q in base['preguntas'][1:]) and len(base['preguntas']) == 3


def test_topes_por_rueda():
    e = _estado(); mi = e['mi_equipo']
    for j in mi.jugadores:
        j.moral, j.personalidad = 50, 'lider'
    conf, local, visit = _pre(e)
    conf['declaracion'] = None
    cierre = _rueda(e, 'motivador')                                      # +3 +3 +1: el tope es 5
    assert all(j.moral == 55 for j in mi.jugadores) and cierre['reacciones']['plantel'] == 5.0
    e = _estado(); conf, local, visit = _pre(e)
    conf['acum'] = None
    E._normalizar(conf)
    assert E._popularidad(e, 9.0, conf) == 2.0 and E._popularidad(e, 1.0, conf) == 0.0
    base = D.confianza(e)
    assert E._confianza(e, -9, conf) == -3 and E._confianza(e, 9, conf) == min(5, 100 - base + 3)
    assert E._mover_trato(e, conf, 'serio', 30) == 8 and E._mover_trato(e, conf, 'serio', 4) == 0
    assert E._mover_trato(e, conf, 'aficion', -30) == -8 and P.trato(e)['aficion'] == 42


def test_promesa_ganada_empatada_perdida_una_sola_vez():
    casos = (('motivador', 'gana', 2, .6, 0), ('provocador', 'gana', 3, 1.0, 0), ('motivador', 'empata', 0, 0, 0),
             ('motivador', 'pierde', -1, -.4, 0), ('provocador', 'pierde', -3, -1.2, -2))
    for tono, resultado, moral, pop, confianza in casos:
        e = _estado(); mi = e['mi_equipo']
        conf, local, visit = _pre(e)
        _decir(e, tono)
        P.saltar(e)
        promesa = P.vigente(e)
        assert promesa['tono'] == tono and promesa['clave'] == conf['clave']
        for j in mi.jugadores:
            j.moral = 50
        e['datos_carrera'].setdefault('camisetas', {})['popularidad'] = 60.0      # lejos del piso de la hinchada fiel
        antes = (F.popularidad(e), D.confianza(e))
        assert P.resolver_promesa(e, 'otra clave', resultado, None) is None
        assert P.resolver_promesa(e, conf['clave'], resultado, None)
        assert P.resolver_promesa(e, conf['clave'], resultado, None) is None and P.vigente(e) is None
        assert all(j.moral == 50 + moral for j in mi.jugadores), (tono, resultado)
        assert abs(F.popularidad(e) - antes[0] - pop) < .02, (tono, resultado, F.popularidad(e) - antes[0])
        assert D.confianza(e) - antes[1] == confianza, (tono, resultado)


def _post(e, local, visit, gano: bool):
    es_local = local.id == e['mi_equipo'].id
    g = (2, 0) if es_local == gano else (0, 2)
    p = e['partido_actual']
    p.jugado, p.goles_local, p.goles_visitante = True, *g
    from alpha_football.ui import postpartido as PP
    from alpha_football import partido_ctx as PC
    PP.armar_datos(e, 'liga', local, visit, *g, PC.nuevo_estado(local, visit, [], []), {}, [], pos_antes=3)
    return e.get('prensa_overlay')


def test_la_rueda_posterior_recuerda_la_promesa():
    for gano, grupo in ((True, 'Y se cumpli'), (False, '')):
        e = _estado()
        conf, local, visit = _pre(e)
        frase = _decir(e, 'motivador')['texto']
        P.saltar(e)
        post = _post(e, local, visit, gano)
        assert P.vigente(e) is None and post['fase'] == 'post' and post['habla'] != 'jugador'
        recuerdo = post['preguntas'][1]
        assert recuerdo['recuerda'] == frase and frase.rstrip('.')[:20] in recuerdo['texto']
        assert recuerdo['texto'] not in {q['texto'] for q in post['preguntas'] if q is not recuerdo}
        assert not [n for n in _declaraciones(e) if 'promesa' in str(n.get('clave', '')).split(':')[-1]]


def test_sin_rueda_posterior_sale_noticia_corta_una_vez():
    e = _estado()
    p, local, visit = _situar(e, 6)
    _tabla(e, 6, 7)
    clave = P._clave(e, local, visit, 'liga')
    P._prensa(e)['promesa'] = {'clave': clave, 'tono': 'motivador', 'frase': "Vamos a ganar", 'rival': "X", 'autor': ''}
    assert _post(e, local, visit, False) is None or e['prensa_overlay']['fase'] != 'post'
    notas = [n for n in _declaraciones(e) if "Vamos a ganar" in n['cuerpo']]
    assert len(notas) == 1
    P.evaluar_post(e, local, visit, 0, 2, 'liga')
    assert len([n for n in _declaraciones(e) if "Vamos a ganar" in n['cuerpo']]) == 1


def test_copa_la_promesa_la_decide_la_eliminatoria():
    from test_prensa import _estado_llave
    e, yo, rival = _estado_llave((0, 2), (0, 1), ganador='Yo')            # pierdes la vuelta pero pasas
    assert E.datos_del_partido(e, yo, rival, 0, 1, 'copa')[1:] == ('pierde', True)
    e, yo, rival = _estado_llave((0, 1), (0, 1), penales=(2, 3), ganador='Rival')
    assert E.datos_del_partido(e, yo, rival, 0, 1, 'copa')[1:] == ('pierde', False)
    e = {'mi_equipo': yo, 'partido_copa_dict': {'id': 'n-1', 'fase': 'Octavos', 'unico': True}}
    assert E.datos_del_partido(e, yo, rival, 1, 1, 'copa', '5-4')[1:] == ('empata', True)


def test_contradiccion():
    e = _estado()
    conf, _l, _v = _pre(e)
    _decir(e, 'humilde')
    assert P.siguiente(e)
    antes = P.trato(e)
    medio = conf['preguntas'][1]['medio']
    morales = _morales(e['mi_equipo'])
    r = _decir(e, 'provocador')
    reaccion = conf['dadas'][-1]['reacciones']
    assert reaccion['contradice'] and "Te contradices y lo anotan" in r['efectos']
    assert all(b <= a for a, b in zip(morales, _morales(e['mi_equipo'])))         # no suma moral
    gusto = 4 if 'provocador' in P.MEDIOS[medio]['gustan'] else -3 if 'provocador' in P.MEDIOS[medio]['molestan'] else 0
    assert P.trato(e)[medio] - antes[medio] == gusto - 4
    assert conf['preguntas'][2]['texto'] in {E._llenar(q, {'rival': conf['rival'], 'club': conf['club']})['texto']
                                             for q in BANCO_MEDIOS['contradiccion']}


def test_cansancio_y_memoria_de_seis_ruedas():
    e = _estado(); mi = e['mi_equipo']
    conf, _l, _v = _pre(e)
    conf['declaracion'] = None
    for j in mi.jugadores:
        j.moral = 40
    _decir(e, 'motivador'); P.siguiente(e)
    _decir(e, 'motivador'); P.siguiente(e)
    antes = _morales(mi)
    r = _decir(e, 'motivador')                                           # la tercera: la mitad
    assert "Suena a lo de siempre" in r['efectos'] and conf['dadas'][-1]['reacciones']['cansado']
    assert all(b - a == 1 for a, b in zip(antes, _morales(mi)))
    for i in range(2, 12):
        e.pop('prensa_overlay', None)
        _pre(e, i)
        _decir(e, 'humilde')
        P.saltar(e)
    assert len(e['datos_carrera']['prensa']['tonos']) == 6


def test_personalidades():
    def cambios(tono, fase='pre', resultado=None, marcador=None):
        e = _estado(); mi = e['mi_equipo']
        conf, local, visit = _pre(e)
        _favorito_es(0)
        conf.update(fase=fase, resultado=resultado, marcador=marcador, declaracion=None)
        for j, per in zip(mi.jugadores, ('normal', 'lider', 'profesional', 'polemico', 'mercenario')):
            j.personalidad = per
        for j in mi.jugadores:
            j.moral = 50
        _decir(e, tono)
        _favorito_es()
        return [j.moral - 50 for j in mi.jugadores[:5]], e
    assert cambios('motivador')[0] == [2, 3, 1, 2, 1]
    assert cambios('humilde')[0] == [1, 1, 2, 0, 1]
    assert cambios('provocador')[0] == [0, 1, -1, 2, 0]
    assert cambios('agresivo')[0] == [0, 1, 0, 2, 0]
    assert cambios('ironico')[0] == [1, 1, 0, 1, 1]
    assert cambios('diplomatico')[0] == [1] * 5
    assert cambios('evasivo')[0] == [0] * 5
    morales, e = cambios('ironico', 'post', 'pierde', '0-3')
    assert morales == [-1] * 5 and e['prensa_overlay']['dadas'][-1]['reacciones']['aficion'] < 0
    _m, e = cambios('agresivo', 'post', 'pierde', '0-1')
    assert e['prensa_overlay']['dadas'][-1]['reacciones']['directiva'] == -1
    _m, e = cambios('evasivo', 'post', 'pierde', '0-1')
    assert abs(e['prensa_overlay']['dadas'][-1]['reacciones']['aficion'] + .3) < .02
    e = _estado()
    conf, _l, _v = _pre(e)
    e['datos_carrera'].setdefault('logros', {}).setdefault('contadores', {})['derrotas_seguidas'] = 3
    for j in e['mi_equipo'].jugadores:
        j.moral = 50
    conf['declaracion'] = None
    _decir(e, 'motivador')
    assert all(j.moral == 51 for j in e['mi_equipo'].jugadores)


def test_celos_del_elogio():
    e = _estado(); mi = e['mi_equipo']
    conf, local, visit = _pre(e)
    from alpha_football.engine import _once_titular
    once = _once_titular(mi)
    figura = min(once, key=lambda j: j.overall)
    for j in once:
        j.personalidad = 'polemico'
    conf.update(declaracion=None, jugador=figura.apellido, jugador_id=str(figura.id))
    for j in mi.jugadores:
        j.moral = 50
    _decir(e, 'elogioso')
    assert figura.moral == 53 and 1 <= sum(1 for j in mi.jugadores if j.moral < 50) <= 2


def test_rival_mejor_se_crece_y_se_le_devuelve():
    e = _estado(); mi = e['mi_equipo']
    conf, local, visit = _pre(e)
    rival = _rival(e, local, visit)
    _favorito_es(-1)
    for j in rival.jugadores:
        j.moral = 70
    assert "Riesgo: el rival es mejor" in P.pistas(e, conf, 'provocador')
    _decir(e, 'provocador')
    assert all(j.moral == 72 for j in rival.jugadores) and conf['dadas'][0]['reacciones']['rival'] == 2
    _favorito_es()
    assert P.consumir_tension(e) is None
    assert all(j.moral == 70 for j in rival.jugadores)


def test_medio_molesto_y_titulares():
    for nivel, favorable in ((20, -1), (50, 0), (80, 1)):
        e = _estado()
        P.trato(e)
        for m in E._datos(e)['medios'].values():
            m['trato'] = nivel
        conf, _l, _v = _pre(e)
        reclamos = {E._llenar(x, {'medio': m['nombre']})['texto'] for x in BANCO_MEDIOS['mal_trato']
                    for m in P.MEDIOS.values()}
        assert any(q['texto'] in reclamos for q in conf['preguntas']) == (nivel <= 30)
        antes = F.popularidad(e)
        _decir(e, 'evasivo')
        texto = conf['dadas'][0]['texto']
        P.saltar(e)
        nota = next(n for n in _declaraciones(e) if str(n.get('clave', '')).endswith(':pre'))
        assert texto in nota['cuerpo']
        assert abs(F.popularidad(e) - antes - {-1: -.5, 0: 0, 1: .3}[favorable]) < .02


def test_saltar_normal_grande_y_a_medias():
    e = _estado()
    p, local, visit = _situar(e, 1)
    _tabla(e, 6, 7)
    P.evaluar_pre(e, local, visit, 'liga')
    P.saltar(e)
    assert set(P.trato(e).values()) == {50} and not _declaraciones(e)
    e = _estado()
    conf, _, _ = _pre(e)
    P.saltar(e)
    assert P.trato(e) == {k: 46 if k in conf['medios'] else 50 for k in P.MEDIOS} and not _declaraciones(e) and 'prensa_overlay' not in e
    e = _estado()
    conf, _l, _v = _pre(e)
    conf['declaracion'] = None
    _decir(e, 'evasivo')
    medio = conf['preguntas'][0]['medio']
    P.saltar(e)
    assert P.trato(e) == {k: (43 if k == medio else 48 if k in conf['medios'] else 50) for k in P.MEDIOS}
    assert len(_declaraciones(e)) == 1 and conf['cierre']['tonos'] == ['evasivo']


def test_una_noticia_por_rueda():
    e = _estado()
    conf, _l, _v = _pre(e)
    cierre = _rueda(e, 'humilde', 'provocador', 'diplomatico')
    mias = [n for n in _declaraciones(e) if str(n.get('clave', '')).endswith(':pre')]
    assert len(mias) == 1 and len(_declaraciones(e)) == 2                # la tuya y la del DT rival
    assert mias[0]['importancia'] == 4 and all(d['texto'] in mias[0]['cuerpo'] for d in conf['dadas'])
    assert set(cierre) >= {'titular', 'medio', 'favorable', 'cuerpo', 'reacciones', 'tonos'}
    assert not P.siguiente(e)
    P.saltar(e)
    assert len(_declaraciones(e)) == 2


def test_partida_vieja_y_overlay_vieja():
    e = _estado()
    e['datos_carrera'] = {'prensa': {'hechas': {}, 'tension': 0}}
    e['prensa_overlay'] = {'fase': 'pre', 'clave': '1:liga:1:2:1', 'motivo': 'clasico', 'club': "A", 'rival': "B",
                           'declaracion': None, 'respuesta': None,
                           'pregunta': {'texto': "¿Qué tal?", 'respuestas': {'humilde': "Bien."}}}
    assert P.responder(e, e['prensa_overlay'], 'humilde')['efectos']
    conf = e['prensa_overlay']
    assert P.siguiente(e) is False and conf['cierre']['tonos'] == ['humilde']
    e['prensa_overlay'] = {'fase': 'pre', 'clave': 'k', 'pregunta': {'texto': "¿?", 'respuestas': {}}, 'respuesta': None}
    P.saltar(e)
    assert 'prensa_overlay' not in e


def test_amistoso_no_cambia_nada():
    e = _estado()
    p, local, visit = _clasico(e, 1)
    assert P.evaluar_pre(e, local, visit, 'amistoso') is None and P.evaluar_post(e, local, visit, 1, 0, 'amistoso') is None
    assert 'medios' not in e['datos_carrera'].get('prensa', {}) and P.vigente(e) is None


def test_ida_y_vuelta_por_json():
    e = _estado()
    conf, local, visit = _pre(e)
    _decir(e, 'provocador')
    e['prensa_overlay'] = json.loads(json.dumps(conf))
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
    assert P.siguiente(e)
    conf = e['prensa_overlay']
    _rueda(e, 'agresivo')
    json.dumps(conf); json.dumps(e['datos_carrera'])
    assert P.vigente(e) and P.resolver_promesa(e, conf['clave'], 'gana', None)


def test_pistas():
    e = _estado()
    conf, _l, _v = _pre(e)
    for tono in P.TONOS:
        ps = P.pistas(e, conf, tono)
        assert 0 < len(ps) <= 3 and len(set(ps)) == len(ps), tono
        assert all(len(x) <= 40 and not any(c.isdigit() for c in x) for x in ps), (tono, ps)
    _jurar(conf)
    assert "Prometes ganar" in P.pistas(e, conf, 'motivador')


def test_solo_promete_quien_habla_de_ganar():
    assert E.promete('pre', 'motivador', "Vamos a salir a ganar sin miedos.") and E.promete('pre', 'provocador', "Hoy no hay quien nos pare.")
    assert not E.promete('post', 'motivador', "Vamos a ganar.") and not E.promete('pre', 'humilde', "Vamos a ganar.")
    for frase in ("El sueño me lo quita mi vecino.", "Con orgullo y con los pies en el suelo.", "Que disfruten: se ganaron estar aquí."):
        assert not E.promete('pre', 'motivador', frase), frase
    e = _estado()
    conf, _l, _v = _pre(e)
    conf['pregunta']['respuestas']['motivador'] = "Con orgullo y con los pies en el suelo."
    P.responder(e, conf, 'motivador')
    assert P.vigente(e) is None and "Prometes ganar" not in P.pistas(e, conf, 'motivador')


def simulacion(n: int = 300) -> tuple:
    """Ruedas al azar (previa y postpartido): (moral media por rueda, |popularidad| media)."""
    azar, base = random.Random(7), _estado()
    pers = random.Random(3)
    for j in base['mi_equipo'].jugadores:
        j.personalidad = pers.choices(('normal', 'lider', 'profesional', 'polemico', 'mercenario'), (70, 8, 10, 7, 5))[0]
    p, local, visit = _clasico(base, 1)
    plantilla = P.evaluar_pre(base, local, visit, 'liga')
    base.pop('prensa_overlay')
    morales, pops = [], []
    e = copy.deepcopy(base)
    for i in range(n):
        for j in e['mi_equipo'].jugadores:
            j.moral = 60
        conf = e['prensa_overlay'] = copy.deepcopy(plantilla)
        conf['clave'] = f"sim:{i}"
        fase = azar.choice(('pre', 'post'))
        if fase == 'post':
            gf, gc = azar.randint(0, 4), azar.randint(0, 4)
            conf.update(fase='post', declaracion=None, marcador=f"{gf}-{gc}",
                        resultado='gana' if gf > gc else 'pierde' if gf < gc else 'empata')
        antes = (sum(_morales(e['mi_equipo'])), F.popularidad(e))
        while True:
            P.responder(e, conf, azar.choice(list(conf['pregunta']['respuestas'])))
            if not P.siguiente(e):
                break
        P.saltar(e)
        morales.append((sum(_morales(e['mi_equipo'])) - antes[0]) / len(e['mi_equipo'].jugadores))
        pops.append(abs(F.popularidad(e) - antes[1]))
    return sum(morales) / n, sum(pops) / n


def test_simulacion_no_es_fabrica_de_moral():
    moral, pop = simulacion()
    print(f"    simulación de 300 ruedas: moral media {moral:.3f}, |popularidad| media {pop:.3f}")
    assert -.5 <= moral <= 2 and pop < .6, (moral, pop)


if __name__ == '__main__':
    fallos = 0
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_') and callable(f) and f.__module__ == '__main__':
            try:
                f(); print(f"  {nombre}: OK")
            except Exception as ex:
                fallos += 1; print(f"  {nombre}: FALLA {type(ex).__name__}: {ex}")
    sys.exit(1 if fallos else 0)
