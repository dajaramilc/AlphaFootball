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
        for texto, respuestas in grupo:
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


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
