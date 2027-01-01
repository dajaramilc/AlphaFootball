"""La rueda de prensa pregunta por tus fichajes, tus ventas, lo que rechazas y lo que negocias (prensa_mercado)."""
import datetime
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado, _situar   # noqa: E402 (arma pygame)
from alpha_football import negociacion as NG, prensa as P, prensa_efectos as E, prensa_mercado as PM, tratos as T, voluntad as V
from alpha_football.posiciones import puesto_de


def _fichar(e, otro_club, j, monto=5_000_000):
    mi = e['mi_equipo']
    otro_club.jugadores.remove(j)
    mi.jugadores.append(j)
    NG.registrar_pase(e, j, otro_club.nombre, mi.nombre, monto, True)


def _vender(e, j, club, monto=5_000_000):
    e['mi_equipo'].jugadores.remove(j)
    club.jugadores.append(j)
    NG.registrar_pase(e, j, e['mi_equipo'].nombre, club.nombre, monto, True)


def _media(j, n):
    """Deja la media del jugador en `n`."""
    for a in ('ataque', 'defensa', 'tecnica', 'mental', 'fisico'):
        setattr(j, a, n)
    assert j.overall == n, (j.overall, n)


def _otro(e):
    return next(x for x in e['liga'].equipos if x is not e['mi_equipo'])


def _temas(e):
    return {a['tema']: a for a in PM.asuntos(e)}


def _rueda(e, jornada=1):
    _p, local, visit = _situar(e, jornada)
    e['prensa_overlay'] = None
    conf = P.evaluar_pre(e, local, visit, 'liga')
    return conf, next((q for q in conf['preguntas'] if q.get('mercado')), None)


def test_todas_las_preguntas_se_pueden_leer():
    largos = dict(n="Culebra Li de Todos", otro="Brazofuerte Milagroso", club="Leicester Milagrito", de="Volcánico Apagado de Pasto",
                  a="Pincharratas de La Plata", puesto="mediocentro defensivo", monto="$118.5M", cuantos="12", edad="38")
    for tema, grupo in PM.BANCO.items():
        assert tema in PM.EFECTOS, tema
        for texto, respuestas, *_ in grupo:
            assert len(respuestas) == 4 and set(respuestas) <= set(P.TONOS), texto
            assert len(texto.format(**largos)) <= 150, texto
            for r in respuestas.values():
                assert len(r.format(**largos)) <= 130 and '—' not in r, r


def test_pregunta_por_el_que_llega_segun_el_caso():
    e = _estado(); mi, otro = e['mi_equipo'], _otro(e)
    j = next(x for x in otro.jugadores if x.posicion == 'MED')
    propios = [x for x in mi.jugadores if puesto_de(x) == puesto_de(j)] or [next(x for x in mi.jugadores if x.posicion == 'MED')]
    for x in propios:
        x.puesto = puesto_de(j)
        _media(x, 70)
    _media(j, 75)
    _fichar(e, otro, j)
    assert 'salto' in _temas(e)
    _media(j, 70)
    assert 'salto' not in _temas(e) and {'repetido', 'llega'} & set(_temas(e))
    ido = propios[0]
    _vender(e, ido, otro)
    a = _temas(e)['reemplazo']
    assert a['datos']['otro'] in ido.nombre_completo and a['n_id'] == j.id


def test_pregunta_por_el_que_se_va():
    e = _estado(); mi, otro = e['mi_equipo'], _otro(e)
    _vender(e, max(mi.jugadores, key=lambda x: x.overall), otro)
    assert 'se_va_figura' in _temas(e)
    _vender(e, min(mi.jugadores, key=lambda x: x.overall), otro)
    assert 'al_rival' in _temas(e)


def test_cada_asunto_se_pregunta_una_sola_vez():
    e = _estado(); mi, otro = e['mi_equipo'], _otro(e)
    _vender(e, max(mi.jugadores, key=lambda x: x.overall), otro)
    _c, q = _rueda(e)
    assert q and q['mercado']['tema'] == 'se_va_figura'
    _c, otra_vez = _rueda(e)
    assert otra_vez is None or otra_vez['texto'] == q['texto'], "la misma rueda hace la misma pregunta"
    pr = E._datos(e)
    assert PM.pregunta(e, pr, 'otra rueda', mi.nombre) is None or \
        PM.pregunta(e, pr, 'otra rueda', mi.nombre)['mercado']['tema'] != 'se_va_figura'


def _responder(e, q, tono):
    conf = e['prensa_overlay']
    conf['i'] = conf['preguntas'].index(q)
    conf.update(pregunta={k: q[k] for k in ('texto', 'respuestas', 'mercado')}, jugador=q.get('jugador', ''),
                jugador_id=q.get('jugador_id', ''), respuesta=None)
    return P.responder(e, conf, tono)


def test_lo_que_dices_le_llega_al_del_puesto():
    e = _estado(); otro = _otro(e)
    j = next(x for x in otro.jugadores if x.posicion == 'MED')
    e['mi_equipo'].jugadores[:] = [x for x in e['mi_equipo'].jugadores if puesto_de(x) != puesto_de(j)] + \
        [x for x in e['mi_equipo'].jugadores if puesto_de(x) == puesto_de(j)][:1]
    rival = next((x for x in e['mi_equipo'].jugadores if puesto_de(x) == puesto_de(j)), None)
    if rival is None:
        rival = next(x for x in e['mi_equipo'].jugadores if x.posicion == 'MED')
        rival.puesto = puesto_de(j)
    _media(rival, 70)
    _media(j, 71)
    rival.moral = 70
    _fichar(e, otro, j)
    conf, q = _rueda(e)
    assert q['mercado']['tema'] == 'repetido' and q['mercado']['otro_id'] == rival.id, q
    e['prensa_overlay'] = conf
    q['respuestas'].setdefault('provocador', "Que despierte.")
    res = _responder(e, q, 'provocador')
    assert rival.moral < 70 and any('toma a mal' in t for t in res['efectos']), res
    assert not any('tarjetas' in t or 'promesa' in t for t in res['efectos'])


def _negociar(e, j, club):
    t = T._nuevo(e, 'fichaje', j.nombre_completo, j.id, club.id, club.nombre)
    return t


def test_si_se_filtra_preguntan_por_el_que_negocias_y_el_te_oye():
    e = _estado(); otro = _otro(e)
    j = max(otro.jugadores, key=lambda x: x.overall)
    _negociar(e, j, otro)
    original, PM._se_filtro = PM._se_filtro, lambda *_a: False
    try:
        assert 'negocia' not in _temas(e), "si no se filtró, nadie pregunta"
        PM._se_filtro = lambda *_a: True
        conf, q = _rueda(e)
        assert q['mercado']['tema'] == 'negocia' and q['mercado']['quien'] == j.nombre_completo, q
    finally:
        PM._se_filtro = original
    e['prensa_overlay'] = conf
    antes = V.opinion(e, j, otro)
    q['respuestas'].update(elogioso="Es un crack.", agresivo="Que se quede.")
    res = _responder(e, q, 'elogioso')
    assert any('menos sueldo' in t for t in res['efectos']), res
    assert PM.exigencia(e, j) < 1
    despues = V.opinion(e, j, otro)
    if antes['quiere']:
        assert despues['exigencia'] < antes['exigencia'], (antes, despues)
    e['temporada'] = int(e.get('temporada', 1)) + 1
    assert PM.exigencia(e, j) == 1.0, "la temporada siguiente ya se olvidó"


def test_oferta_rechazada_y_mercado_en_blanco():
    e = _estado(); mi, otro = e['mi_equipo'], _otro(e)
    t = T._nuevo(e, 'venta', mi.jugadores[0].nombre_completo, mi.jugadores[0].id, None, otro.nombre)
    t.update(estado='caido', nota="Le dijiste que no.")
    assert 'rechazo' in _temas(e)
    original = PM._ventana
    try:
        PM._ventana = lambda _e: ('inicio', False, 3, PM._hoy(e) - datetime.timedelta(days=64))
        assert 'sin_fichar' in _temas(e)
        PM._ventana = lambda _e: ('inicio', False, 40, PM._hoy(e) - datetime.timedelta(days=101))
        assert 'sin_fichar' not in _temas(e), "un mes después ya no es noticia"
        PM._ventana = lambda _e: ('invierno', True, 20, PM._hoy(e) - datetime.timedelta(days=20))
        assert 'sin_moverse' in _temas(e)
    finally:
        PM._ventana = original


def test_fallas_de_la_revision():
    e = _estado()
    mi, hoy = e['mi_equipo'], PM._hoy(e)
    j = mi.jugadores[5]
    viejo = {'fecha': (hoy - datetime.timedelta(days=5)).isoformat(), 'jugador': j.nombre_completo, 'de': "Otro Club", 'a': mi.nombre, 'propio': True}
    e['datos_carrera']['historial_pases'] = [viejo]                       # guardado antes de que se anotara el puesto
    assert any(a['clave'].startswith("1|llega|") or "|llega|" in a['clave'] for a in PM.asuntos(e))
    chico = dict(viejo, jugador="Chico Decantera", de=mi.nombre, a="Otro Club", cantera=True)
    e['datos_carrera']['historial_pases'] = [chico]
    assert not [a for a in PM.asuntos(e) if "|sale|" in a['clave']], "un juvenil vendido no es una baja del primer equipo"
    original = PM._ventana
    try:                                                                  # fichaje de hace 60 días en una ventana de dos meses
        e['datos_carrera']['historial_pases'] = [dict(viejo, fecha=(hoy - datetime.timedelta(days=60)).isoformat())]
        PM._ventana = lambda _e: ('inicio', False, 3, hoy - datetime.timedelta(days=64))
        assert 'sin_fichar' not in _temas(e)
    finally:
        PM._ventana = original


def test_la_pista_dice_lo_que_pasa():
    """Cada aviso corresponde a un efecto real, y si algo se mueve hay aviso."""
    for tema, tonos in PM.EFECTOS.items():
        for tono, mueve in tonos.items():
            for otro in (None, 7):
                conf = {'pregunta': {'mercado': {'tema': tema, 'n_id': None if tema == 'negocia' else 3, 'otro_id': otro, 'n': "Pérez"}}}
                real = {k: v for k, v in mueve.items() if v and not (k == 'otro' and otro is None) and not (k == 'n' and tema == 'negocia')}
                avisos = PM.pista(conf, tono)
                assert bool(avisos) == bool(real or tema == 'negocia' and tono in PM.GUINO), (tema, tono, real, avisos)
                assert len(avisos) <= 2
                if any(v < 0 for v in real.values()):
                    assert "Riesgo" in avisos[0] or "más sueldo" in avisos[0], (tema, tono, avisos)


def test_cantidad_de_preguntas_y_efectos_reales_en_todo_el_banco():
    """Los 18 temas clásicos suben a 4 preguntas, los nuevos tienen 3 y cada respuesta tiene efecto real."""
    clasicos = ('negocia', 'renueva', 'rechazo', 'reemplazo', 'salto', 'repetido', 'joven', 'veterano', 'caro', 'llega',
                'se_va_figura', 'sin_relevo', 'al_rival', 'se_va', 'gratis', 'muchos', 'sin_fichar', 'sin_moverse')
    for tema in clasicos:
        assert len(PM.BANCO[tema]) >= 4, (tema, len(PM.BANCO[tema]))
    nuevos = [t for t in PM.BANCO if t not in clasicos]
    assert len(nuevos) >= 20, nuevos
    for tema in nuevos:
        assert len(PM.BANCO[tema]) >= 3, (tema, len(PM.BANCO[tema]))
    for tema, grupo in PM.BANCO.items():
        assert len({t for t, _r, *_ in grupo}) == len(grupo), f"pregunta repetida en {tema}"
        for texto, respuestas, *_ in grupo:
            assert '—' not in texto, texto
            for tono in respuestas:
                assert tono in PM.EFECTOS[tema] and any(PM.EFECTOS[tema][tono].values()), (tema, tono)
    largos = dict(club="Leicester Milagrito", n="Culebra Li")
    for tono_rep, grupo in PM.REPREGUNTAS.items():
        assert len(grupo) >= 3, tono_rep
        for texto, respuestas, *_ in grupo:
            assert len(respuestas) == 4 and set(respuestas) <= set(P.TONOS) and '—' not in texto
            assert len(texto.format(**largos)) <= 150
            for t_r, r in respuestas.items():
                assert len(r.format(**largos)) <= 130 and '—' not in r
                assert t_r in PM.EFECTOS['repregunta_mercado'] and any(PM.EFECTOS['repregunta_mercado'][t_r].values())


def test_temas_de_seguimiento_salen_en_la_rueda():
    e = _estado(); mi = e['mi_equipo']; otro = _otro(e)
    j = next(x for x in otro.jugadores if x.posicion == 'DEL')
    _fichar(e, otro, j, monto=12_000_000)
    mi.pj = 5; j.partidos_jugados = 5; j.goles = 0; j.valor = 6_000_000
    temas = _temas(e)
    assert 'pase_sequia' in temas and 'pase_devaluado' in temas, temas
    pr = E._datos(e)
    # Agotamos el asunto inicial de llegada para que la siguiente rueda pregunte por seguimiento
    PM.pregunta(e, pr, 'rueda_inicial', mi.nombre)
    q_seg = PM.pregunta(e, pr, 'rueda_seguimiento', mi.nombre)
    assert q_seg and q_seg['mercado']['tema'] in ('pase_sequia', 'pase_devaluado'), q_seg


def test_memoria_de_respuesta_a_cinco_jornadas():
    """Decir que un refuerzo hará 15 goles o necesita tiempo se cobra 5 jornadas después según cómo le fue."""
    import json
    from test_prensa import _clasico
    for frase, g_despues, esperado in (
        ("Va a hacer 15 goles esta temporada, anótelo.", 4, 'recuerdo_apuesta_ok'),
        ("Va a hacer 15 goles esta temporada, anótelo.", 0, 'recuerdo_apuesta_mal'),
        ("Necesita tiempo para adaptarse. Hay que tener paciencia.", 3, 'recuerdo_tiempo_ok'),
        ("Necesita tiempo para adaptarse. Hay que tener paciencia.", 0, 'recuerdo_tiempo_mal'),
    ):
        e = _estado(); mi = e['mi_equipo']; otro = _otro(e)
        j = next(x for x in otro.jugadores if x.posicion == 'DEL')
        _fichar(e, otro, j, monto=10_000_000)
        p, loc, vis = _clasico(e, 1)
        e.pop('prensa_overlay', None)
        conf = P.evaluar_pre(e, loc, vis, 'liga')
        q = next(x for x in conf['preguntas'] if x.get('mercado'))
        q['respuestas']['motivador'] = frase
        q['mercado']['promesas'] = {'motivador': 'apuesta' if esperado.startswith('recuerdo_apuesta') else 'tiempo'}
        e['prensa_overlay'] = conf
        res = _responder(e, q, 'motivador')
        assert any('La prensa anota' in t for t in res['efectos']), res
        # Antes de 5 jornadas no se cobra
        assert esperado not in _temas(e)
        # Avanzan 5 jornadas reales en el calendario + viaje por JSON
        for par in e['liga'].calendario:
            if par.jornada <= 5:
                par.jugado = True; par.goles_local, par.goles_visitante = 1, 0
        j.partidos_jugados = 5; j.goles = g_despues
        j.promedio_nota = 7.6 if g_despues > 0 else 5.8
        e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
        assert esperado in _temas(e), (esperado, list(_temas(e)))
        # Se pregunta y al responder queda cobrada (no vuelve a salir)
        pr = E._datos(e)
        q_rec = PM.pregunta(e, pr, 'rueda_j6', mi.nombre)
        assert q_rec and q_rec['mercado']['tema'] == esperado, q_rec
        conf2 = dict(conf, pregunta=q_rec, respuesta=None, preguntas=[q_rec], i=0)
        P.responder(e, conf2, next(iter(q_rec['respuestas'])))
        assert esperado not in _temas(e), "una memoria cobrada no vuelve a salir"


def test_repreguntas_de_mercado_respetan_tope_y_periodista():
    from test_prensa import _clasico
    disparos, intentos = 0, 30
    for k in range(1, intentos + 1):
        e = _estado(); mi = e['mi_equipo']; otro = _otro(e)
        _fichar(e, otro, otro.jugadores[0], monto=10_000_000)
        p, loc, vis = _clasico(e, 1)
        e.pop('prensa_overlay', None)
        conf = P.evaluar_pre(e, loc, vis, 'liga')
        assert conf['grande'] and len(conf['preguntas']) == 3
        # Forzamos distinta clave para probar 30 ruedas deterministas
        conf['clave'] = f"repreg_test:{k}"
        q_m = next((q for q in conf['preguntas'] if q.get('mercado')), None)
        assert q_m is not None and conf['preguntas'].index(q_m) == 1
        q_m['respuestas']['evasivo'] = "Sin comentarios."
        e['prensa_overlay'] = conf
        _responder(e, q_m, 'evasivo')
        assert len(conf['preguntas']) == 3, "nunca supera el total de preguntas de la rueda"
        assert len({q['texto'] for q in conf['preguntas']}) == 3, "no repite pregunta en la misma rueda"
        sig = conf['preguntas'][2]
        if (sig.get('mercado') or {}).get('repregunta'):
            disparos += 1
            assert sig['medio'] == q_m['medio'] and sig['periodista'] == q_m['periodista'], "mismo periodista"
            # Responder la repregunta no dispara una segunda repregunta
            assert PM.repreguntar(e, dict(conf, i=2, pregunta=sig), 'evasivo') is False
    assert 4 <= disparos <= 18, f"se esperaba ~1/3 de repreguntas en {intentos}, salieron {disparos}"

    # Si la pregunta de mercado es la última de una rueda normal (total 2), NO cabe repregunta
    e2 = _estado(); otro2 = _otro(e2)
    _fichar(e2, otro2, otro2.jugadores[0], monto=10_000_000)
    conf2, q2 = _rueda(e2, jornada=1)
    assert not conf2['grande'] and len(conf2['preguntas']) == 2
    idx2 = conf2['preguntas'].index(q2)
    assert idx2 == 1
    assert PM.repreguntar(e2, dict(conf2, i=1, pregunta=q2), 'provocador') is False


def test_variedad_en_20_ruedas_sube_frente_a_antes():
    """En 20 ruedas con mercado activo y evolución post-pase, las preguntas distintas superan claramente el base (41 / 2.05)."""
    from test_prensa import _clasico
    e = _estado(); mi = e['mi_equipo']; liga = e['liga']
    otros = [x for x in liga.equipos if x is not mi]
    comprados = []
    for idx in range(3):
        j = otros[idx].jugadores[0]
        _fichar(e, otros[idx], j, monto=8_000_000 + idx * 4_000_000)
        comprados.append(j)
    for idx in range(2):
        _vender(e, mi.jugadores[0], otros[idx + 3], monto=10_000_000)
    distintas, mercado_q = set(), 0
    for jor in range(1, 21):
        mi.pj = jor
        comprados[0].partidos_jugados = jor; comprados[0].goles = jor; comprados[0].valor = 16_000_000; comprados[0].promedio_nota = 7.8
        comprados[1].posicion = 'DEL'; comprados[1].partidos_jugados = jor; comprados[1].goles = 0; comprados[1].valor = 4_000_000; comprados[1].promedio_nota = 5.9
        if jor == 2:
            comprados[2].lesion_dias = 20
        else:
            comprados[2].lesion_dias = 0; comprados[2].jornadas_sin_jugar = max(0, jor - 2)
        for par in liga.calendario:
            if par.jornada <= jor:
                par.jugado = True; par.goles_local, par.goles_visitante = 1, 0
        p, loc, vis = _clasico(e, jor)
        e.pop('prensa_overlay', None)
        conf = P.evaluar_pre(e, loc, vis, 'liga')
        if conf:
            assert len({q['texto'] for q in conf['preguntas']}) == len(conf['preguntas']), "sin repetidas en una rueda"
            for q in conf['preguntas']:
                distintas.add(q['texto'])
                if q.get('mercado'):
                    mercado_q += 1
            P.saltar(e)
    prom = len(distintas) / 20
    print(f"    20 ruedas AHORA: distintas={len(distintas)}, de_mercado={mercado_q}, prom={prom:.2f} (antes: 41 / 2.05)")
    assert len(distintas) > 41 and prom > 2.05 and mercado_q >= 10, (len(distintas), mercado_q, prom)


def test_seguimiento_no_pregunta_por_vendidos_ni_lesionados():
    from alpha_football import seguimiento_pases as SP
    e = _estado(); mi = e['mi_equipo']; otro = _otro(e)
    j = next(x for x in otro.jugadores if x.posicion == 'DEL')
    _fichar(e, otro, j)
    mi.pj = j.partidos_jugados = j.goles = 1
    SP.publicar_jornada(e)
    assert 'pase_debut' in _temas(e) or 'pase_primer_gol' in _temas(e)
    j.lesion_dias = 12
    reg = {'tipo': 'apuesta', 'temporada': e['temporada'], 'jornada_abs': 1}
    PM._memoria(E._datos(e))['promesas'][j.nombre_completo] = reg
    for p in e['liga'].calendario:
        if p.jornada <= 6:
            p.jugado = True
    assert 'recuerdo_apuesta_mal' not in _temas(e)
    j.lesion_dias = 0
    _vender(e, j, otro)
    assert not {'pase_debut', 'pase_primer_gol'} & set(_temas(e))


def test_guinos_pasados_se_podan():
    e = _estado()
    mem = PM._memoria(E._datos(e))
    mem['guinos'] = {'Viejo': [.9, 1], 'Actual': [.9, 2]}
    e['temporada'] = 2
    PM.asuntos(e)
    assert set(mem['guinos']) == {'Actual'}


def test_elogio_seguimiento_solo_una_vez():
    e = _estado(); mi = e['mi_equipo']; j = mi.jugadores[0]; j.moral = 60
    from test_prensa import _clasico
    _, loc, vis = _clasico(e, 1)
    conf = P.evaluar_pre(e, loc, vis, 'liga')
    q = {'texto': '¿Qué opina?', 'respuestas': {'elogioso': 'Jugó bien.'}, 'jugador': j.apellido,
         'jugador_id': j.id, 'mercado': {'tema': 'pase_debut', 'n_id': j.id, 'n': j.apellido},
         'medio': conf['medios'][0], 'periodista': 'Test', 'recuerda': ''}
    conf['preguntas'] = [q]
    conf['declaracion'] = ''
    e['prensa_overlay'] = conf
    res = _responder(e, q, 'elogioso')
    assert j.moral == 63, res
    assert not any('lo agradece' in t for t in res['efectos'])


def test_reencuentro_caduca_al_jugarlo():
    from alpha_football import seguimiento_pases as SP
    e = _estado(); mi = e['mi_equipo']; liga = e['liga']; j = mi.jugadores[0]
    p, ex = SP._proximo_partido(liga, mi, {eq.id: eq for eq in liga.equipos})
    NG.registrar_pase(e, j, ex.nombre, mi.nombre, 5_000_000, True)
    SP._memoria(e)['recientes'] = [{'tipo': 'pase_contra_ex', 'clave': 'previa_ex', 'version': SP.VERSION_COLA, 'nombre_completo': j.nombre_completo,
        'n_id': j.id, 'jornada_abs': SP._jornada_abs(e), 'propio': True,
        'datos': {'n': SP._corto_persona(j.nombre_completo), 'de': ex.nombre, 'a': mi.nombre}}]
    assert 'pase_contra_ex' in _temas(e)
    p.jugado = True
    assert 'pase_contra_ex' not in _temas(e)


def test_pronostico_de_portero_o_defensa():
    e = _estado(); mi = e['mi_equipo']; otro = _otro(e)
    for posicion in ('POR', 'DEF'):
        j = next(x for x in otro.jugadores if x.posicion == posicion)
        _fichar(e, otro, j, monto=0)
        for tema in ('llega', 'caro', 'pase_debut'):
            for _, respuestas, *_ in PM.BANCO[tema]:
                assert not any('15 goles' in frase for frase in respuestas.values())


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
