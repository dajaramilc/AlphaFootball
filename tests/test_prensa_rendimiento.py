"""Pruebas de prensa_rendimiento: casos reales, preguntas, efectos, pistas, memoria del banquillo, noticias y límites."""
import json
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado, _situar, _clasico   # noqa: E402 (arma pygame)
from alpha_football import (
    capitan as CAP,
    directiva as D,
    finanzas as F,
    models as M,
    negociacion as NG,
    noticias as N,
    noticias_gen as NG_GEN,
    prensa as P,
    prensa_efectos as E,
    prensa_mercado as PM,
    prensa_rendimiento as PR,
    titulares as T,
)
from alpha_football.posiciones import puesto_de


def _media(j, n):
    for a in ('ataque', 'defensa', 'tecnica', 'mental', 'fisico'):
        setattr(j, a, n)


def _limpiar_notas(e):
    for eq in e['liga'].equipos:
        for j in eq.jugadores:
            j.notas_recientes = []
            j.promedio_nota = 0.0
            j.partidos_jugados = 0
            j.goles = 0
            j.forma = ''
            j.imparable_partidos = 0
            j.racha_notas_altas = 0
            j.lesion_dias = 0
            j.partidos_sancion = 0


def _asegurar_alineacion(mi):
    if mi.alineacion_activa is None:
        mi.alineacion_activa = M.alineacion_por_defecto(mi)
    return mi.alineacion_activa


def _titular_en(mi, posicion=None):
    alin = _asegurar_alineacion(mi)
    for idx in alin.titulares:
        j = mi.jugadores[idx]
        if posicion is None or j.posicion == posicion:
            return j
    j = mi.jugadores[alin.titulares[0]]
    if posicion:
        j.posicion = posicion
    return j


def _suplente_en(mi, posicion=None, puesto=None):
    alin = _asegurar_alineacion(mi)
    tits = set(alin.titulares)
    for i, j in enumerate(mi.jugadores):
        if i not in tits and (posicion is None or j.posicion == posicion):
            if puesto:
                j.puesto = puesto
            return j
    i = next(i for i in range(len(mi.jugadores)) if i not in tits)
    j = mi.jugadores[i]
    if posicion:
        j.posicion = posicion
    if puesto:
        j.puesto = puesto
    return j


def _otro(e):
    return next(eq for eq in e['liga'].equipos if eq is not e['mi_equipo'])


def _responder_q(e, conf, q, tono):
    conf['i'] = conf['preguntas'].index(q)
    conf.update(
        pregunta={k: q[k] for k in ('texto', 'respuestas', 'usa_jugador', 'mercado', 'rendimiento') if k in q},
        jugador=q.get('jugador', ''), jugador_id=q.get('jugador_id', ''), respuesta=None,
    )
    return P.responder(e, conf, tono)


def test_banco_cantidad_longitudes_y_tonos():
    assert 'figura_y_seleccion' not in PR.BANCO
    largos = dict(
        n="Rodríguez-Fernández", club="Leicester Milagrito", rival="Manchester Billete",
        nota="5.2", partidos="9", goles="11", edad="36", suplente="Brazofuerte", precio="$85.5M",
    )
    for tema in PR.TEMAS_MAL:
        assert len(PR.BANCO[tema]) >= 6, (tema, len(PR.BANCO[tema]))
    for tema in PR.TEMAS_BIEN + PR.TEMAS_RIVAL + PR.TEMAS_MEMORIA:
        assert len(PR.BANCO[tema]) >= 4, (tema, len(PR.BANCO[tema]))
    for tema, grupo in PR.BANCO.items():
        assert tema in PR.EFECTOS, tema
        assert len({t for t, _r, *_ in grupo}) == len(grupo), f"pregunta repetida en {tema}"
        for texto, respuestas, *_ in grupo:
            assert '—' not in texto, texto
            assert len(respuestas) == 4 and set(respuestas) <= set(P.TONOS), (tema, texto)
            assert len(texto.format(**largos)) <= 150, (tema, len(texto.format(**largos)), texto)
            for tono, r in respuestas.items():
                assert '—' not in r and len(r.format(**largos)) <= 130, (tema, tono, len(r.format(**largos)), r)
                assert tono in PR.EFECTOS[tema] and any(PR.EFECTOS[tema][tono].values()), (tema, tono)


def test_cada_caso_con_jugador_armado():
    # 1. titular_flojo
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'MED')
    j.notas_recientes = [5.4, 5.5]; j.partidos_jugados = 4
    assert 'titular_flojo' in {a['tema'] for a in PR.asuntos(e)}

    # 2. estrella_apagada
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEL')
    _media(j, 86); j.notas_recientes = [5.3, 5.4, 5.5]; j.partidos_jugados = 5
    assert 'estrella_apagada' in {a['tema'] for a in PR.asuntos(e)}

    # 3. goleador_seco
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEL')
    j.partidos_jugados = 6; j.goles = 0; j.notas_recientes = [5.9, 5.8]
    assert 'goleador_seco' in {a['tema'] for a in PR.asuntos(e)}

    # 4. capitan_flojo
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    cap = CAP.de(mi)
    cap.notas_recientes = [5.5, 5.4]; cap.partidos_jugados = 4
    assert 'capitan_flojo' in {a['tema'] for a in PR.asuntos(e)}

    # 5. veterano_acabado (33+)
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEF')
    j.edad = 35; j.notas_recientes = [5.4, 5.3]; j.partidos_jugados = 5
    assert 'veterano_acabado' in {a['tema'] for a in PR.asuntos(e)}

    # 6. joven_quemado (21 o menos)
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'MED')
    j.edad = 19; j.moral = 48; j.notas_recientes = [5.3, 5.5]; j.partidos_jugados = 4
    assert 'joven_quemado' in {a['tema'] for a in PR.asuntos(e)}

    # 7. portero_dudoso
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'POR')
    j.notas_recientes = [5.2, 5.4]; j.partidos_jugados = 4
    assert 'portero_dudoso' in {a['tema'] for a in PR.asuntos(e)}

    # 8. fichaje_caro_flojo
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']; otro = _otro(e)
    j = _titular_en(mi, 'MED')
    NG.registrar_pase(e, j, otro.nombre, mi.nombre, 25_000_000, True)
    j.notas_recientes = [5.3, 5.4]; j.partidos_jugados = 4
    as_caro = [a for a in PR.asuntos(e) if a['tema'] == 'fichaje_caro_flojo']
    assert as_caro and 'precio' in as_caro[0]['datos'], as_caro

    # 9. silbado
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEF')
    j.pide_salir = True; j.moral = 35; j.promedio_nota = 5.3; j.partidos_jugados = 8
    j.notas_recientes = [5.2, 5.4]
    assert 'silbado' in {a['tema'] for a in PR.asuntos(e)}

    # 10. banco_mejor
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    tit = _titular_en(mi, 'MED')
    sup = _suplente_en(mi, 'MED', puesto=puesto_de(tit))
    tit.notas_recientes = [5.5, 5.4]; tit.partidos_jugados = 5
    sup.notas_recientes = [7.4, 7.6]; sup.partidos_jugados = 3
    as_bm = [a for a in PR.asuntos(e) if a['tema'] == 'banco_mejor']
    assert as_bm and as_bm[0]['n_id'] == tit.id and as_bm[0]['otro_id'] == sup.id and 'suplente' in as_bm[0]['datos']

    # 11. imparable
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEL')
    j.notas_recientes = [7.9, 8.1, 8.3]; j.forma = 'imparable'; j.imparable_partidos = 1; j.partidos_jugados = 5
    assert 'imparable' in {a['tema'] for a in PR.asuntos(e)}

    # 12. goleador_en_racha
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEL')
    j.goles = 6; j.partidos_jugados = 5; j.notas_recientes = [7.3, 7.5]
    assert 'goleador_en_racha' in {a['tema'] for a in PR.asuntos(e)}

    # 13. joven_explota
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'MED')
    j.edad = 19; j.notas_recientes = [7.4, 7.6]; j.partidos_jugados = 4
    assert 'joven_explota' in {a['tema'] for a in PR.asuntos(e)}

    # 14. portero_muro
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'POR')
    j.notas_recientes = [7.4, 7.5]; j.porterias_cero = 3; j.partidos_jugados = 4
    assert 'portero_muro' in {a['tema'] for a in PR.asuntos(e)}

    # 15. suplente_pide_sitio
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    mi.pj = 8
    sup = _suplente_en(mi, 'DEL')
    sup.partidos_jugados = 2; sup.notas_recientes = [7.4, 7.6]
    assert 'suplente_pide_sitio' in {a['tema'] for a in PR.asuntos(e)}

    # 16. renacido
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'MED')
    j.notas_recientes = [5.4, 5.5, 7.4, 7.6]; j.partidos_jugados = 4
    assert 'renacido' in {a['tema'] for a in PR.asuntos(e)}

    # 17 & 18. figura_rival_imparable y figura_rival_apagada (SOLO en previa)
    e = _estado(); _limpiar_notas(e); riv = _otro(e)
    tops = sorted(riv.jugadores, key=lambda x: -x.overall)
    tops[0].notas_recientes = [8.0, 8.2, 7.9]; tops[0].partidos_jugados = 4
    tops[1].notas_recientes = [5.2, 5.3]; tops[1].partidos_jugados = 4
    temas_pre = {a['tema'] for a in PR.asuntos(e, fase='pre', rival=riv)}
    temas_post = {a['tema'] for a in PR.asuntos(e, fase='post', rival=riv)}
    assert 'figura_rival_imparable' in temas_pre and 'figura_rival_apagada' in temas_pre
    assert 'figura_rival_imparable' not in temas_post and 'figura_rival_apagada' not in temas_post


def test_sin_dato_o_una_sola_nota_no_se_pregunta():
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']; riv = _otro(e)
    assert PR.asuntos(e, fase='pre', rival=riv) == []
    # Una sola nota mala o una sola nota altísima NUNCA disparan
    j = _titular_en(mi, 'DEL')
    j.notas_recientes = [4.2]; j.partidos_jugados = 6; j.goles = 0
    assert PR.asuntos(e, fase='pre', rival=riv) == []
    j.notas_recientes = [9.2]; j.goles = 6
    assert PR.asuntos(e, fase='pre', rival=riv) == []
    # Lesionado tampoco dispara
    j.notas_recientes = [4.8, 4.9]; j.lesion_dias = 14
    assert PR.asuntos(e, fase='pre', rival=riv) == []
    assert PR.pregunta(e, E._datos(e), 'sin_dato:pre', mi.nombre, 'pre', riv) is None


def test_pista_coincide_con_lo_que_pasa_y_efectos_reales():
    # 1. Coherencia de pista en todo EFECTOS (y longitud <= 40, sin dígitos)
    for tema, tonos in PR.EFECTOS.items():
        es_rival = tema in PR.TEMAS_RIVAL
        for tono, mueve in tonos.items():
            for otro in (None, 9):
                conf = {'pregunta': {
                    'respuestas': {tono: "Hablamos con calma."},
                    'rendimiento': {'tema': tema, 'n_id': None if es_rival else 4, 'otro_id': otro, 'n': "Pérez", 'n_sensible': False},
                }}
                real = {k: v for k, v in mueve.items() if v and not (k == 'n' and es_rival) and not (k == 'otro' and otro is None)}
                avisos = PR.pista(conf, tono)
                assert bool(avisos) == bool(real), (tema, tono, real, avisos)
                assert len(avisos) <= 2
                assert all(len(x) <= 40 and not any(c.isdigit() for c in x) for x in avisos), (tema, tono, avisos)
                if any(v < 0 for v in real.values()):
                    assert "Riesgo" in avisos[0], (tema, tono, avisos)

    # 2. Defender sube moral y puede molestar a la afición si va mal; señalar baja más al polémico y al joven
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    e['datos_carrera'].setdefault('camisetas', {})['popularidad'] = 60.0
    j_norm = _titular_en(mi, 'MED')
    j_norm.moral = 60; j_norm.edad = 27; j_norm.personalidad = 'normal'
    p, loc, vis = _clasico(e, 1)
    conf = P.evaluar_pre(e, loc, vis, 'liga')
    conf['declaracion'] = None
    q_def = {
        'texto': "¿Por qué insiste con Pérez?",
        'respuestas': {'elogioso': "Confío en él.", 'agresivo': "Tiene que despertar."},
        'usa_jugador': False, 'medio': conf['medios'][0], 'periodista': 'Test', 'recuerda': '',
        'rendimiento': {'tema': 'estrella_apagada', 'n_id': j_norm.id, 'otro_id': None, 'n': j_norm.apellido, 'n_sensible': False},
    }
    conf['preguntas'][1] = q_def
    conf['i'] = 1
    conf['pregunta'] = q_def
    pistas_ui = P.pistas(e, conf, 'elogioso')
    assert 0 < len(pistas_ui) <= 3 and all(len(x) <= 40 and not any(c.isdigit() for c in x) for x in pistas_ui), pistas_ui
    assert any("afición" in x for x in pistas_ui), pistas_ui
    pop_antes = F.popularidad(e)
    res_def = _responder_q(e, conf, q_def, 'elogioso')
    assert j_norm.moral == 63 and F.popularidad(e) < pop_antes, (j_norm.moral, pop_antes, F.popularidad(e), res_def)

    # banco_mejor mueve también al suplente (otro)
    e_bm = _estado(); _limpiar_notas(e_bm); mi_bm = e_bm['mi_equipo']
    tit_bm = _titular_en(mi_bm, 'MED')
    sup_bm = _suplente_en(mi_bm, 'MED', puesto=puesto_de(tit_bm))
    tit_bm.moral = 60; sup_bm.moral = 60; tit_bm.edad = 26; tit_bm.personalidad = 'normal'
    _pbm, lbm, vbm = _clasico(e_bm, 1)
    conf_bm = P.evaluar_pre(e_bm, lbm, vbm, 'liga')
    conf_bm['declaracion'] = None
    q_bm = {
        'texto': "¿Por qué no sienta al titular?",
        'respuestas': {'provocador': "Le abrimos paso al suplente."},
        'usa_jugador': False, 'medio': conf_bm['medios'][0], 'periodista': 'Test', 'recuerda': '',
        'rendimiento': {'tema': 'banco_mejor', 'n_id': tit_bm.id, 'otro_id': sup_bm.id, 'n': tit_bm.apellido, 'n_sensible': False},
    }
    conf_bm['preguntas'][1] = q_bm
    _responder_q(e_bm, conf_bm, q_bm, 'provocador')
    assert tit_bm.moral == 58 and sup_bm.moral == 63, (tit_bm.moral, sup_bm.moral)

    # Comparar caída al señalar: adulto normal (-3) vs polémico (-4) vs joven polémico (-5, tope)
    caidas = []
    for edad, pers in ((27, 'normal'), (27, 'polemico'), (19, 'polemico')):
        e2 = _estado(); _limpiar_notas(e2); mi2 = e2['mi_equipo']
        j2 = _titular_en(mi2, 'MED')
        j2.moral = 60; j2.edad = edad; j2.personalidad = pers
        e2['datos_carrera'].setdefault('camisetas', {})['popularidad'] = 60.0
        _p, l2, v2 = _clasico(e2, 1)
        conf2 = P.evaluar_pre(e2, l2, v2, 'liga')
        conf2['declaracion'] = None
        q2 = {
            'texto': "¿Por qué no lo sienta?",
            'respuestas': {'agresivo': "No está rindiendo y debe despertar."},
            'usa_jugador': False, 'medio': conf2['medios'][0], 'periodista': 'Test', 'recuerda': '',
            'rendimiento': {'tema': 'titular_flojo', 'n_id': j2.id, 'otro_id': None, 'n': j2.apellido, 'n_sensible': edad <= 21 or pers == 'polemico'},
        }
        conf2['preguntas'][1] = q2
        pop0, conf0 = F.popularidad(e2), D.confianza(e2)
        _responder_q(e2, conf2, q2, 'agresivo')
        caidas.append(60 - j2.moral)
        assert F.popularidad(e2) > pop0 and D.confianza(e2) > conf0
    assert caidas == [3, 4, 5], caidas


def test_memoria_del_banquillo_por_los_dos_lados():
    # Lado A: dices «va al banco» y lo dejas de titular en el siguiente partido -> memoria_puso_titular
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    e['datos_carrera'].setdefault('camisetas', {})['popularidad'] = 60.0
    alin = _asegurar_alineacion(mi)
    j = mi.jugadores[alin.titulares[3]]
    j.notas_recientes = [5.3, 5.4]; j.partidos_jugados = 4; j.moral = 60
    p, loc, vis = _clasico(e, 1)
    conf = P.evaluar_pre(e, loc, vis, 'liga')
    q_mal = {
        'texto': "¿Por qué insiste con él?",
        'respuestas': {'agresivo': "Va al banco sin discusión."},
        'usa_jugador': False, 'medio': conf['medios'][0], 'periodista': 'Test', 'recuerda': '',
        'rendimiento': {'tema': 'titular_flojo', 'n_id': j.id, 'otro_id': None, 'n': j.apellido,
                        'rueda': f"{conf['clave']}:pre", 'partido_clave': conf['clave'], 'fase': 'pre', 'promesas': {'agresivo': 'va_banco'}},
    }
    conf['preguntas'][1] = q_mal
    assert "Prometes dejarlo en el banco" in PR.pista({'pregunta': q_mal}, 'agresivo')
    res = _responder_q(e, conf, q_mal, 'agresivo')
    assert any("va al banco" in t for t in res['efectos']), res

    # Viaje por JSON y sigue en titulares en el siguiente partido -> salta memoria_puso_titular incluso en enfriamiento
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
    pr = E._datos(e)
    assert not any(a['es_memoria'] for a in PR.asuntos(e, 'pre', None, pr, 'otro_partido:pre'))
    e['postpartido'] = {'equipos': (mi, _otro(e)), 'filas_l': [{'nombre': j.nombre_completo, 'entro': None}]}
    q_mem = PR.pregunta(e, pr, 'otro_partido:post', mi.nombre, 'post', None)
    assert q_mem is not None and q_mem['rendimiento']['tema'] == 'memoria_puso_titular', q_mem
    pop_antes = F.popularidad(e)
    conf_m = dict(conf, clave='otro_partido', pregunta=q_mem, preguntas=[q_mem], i=0, respuesta=None, dadas=[], acum=None)
    E._normalizar(conf_m)
    P.responder(e, conf_m, next(iter(q_mem['respuestas'])))
    assert F.popularidad(e) < pop_antes, "romper la palabra de banquillo cuesta afición"
    # Ya cobrada: no vuelve a salir
    assert not any(a['tema'] == 'memoria_puso_titular' for a in PR.asuntos(e, 'pre', None, pr, 'tercer_partido:pre'))

    # Lado B: dices «sigue siendo titular» y lo sientas en el siguiente partido -> memoria_sento_titular
    e2 = _estado(); _limpiar_notas(e2); mi2 = e2['mi_equipo']
    e2['datos_carrera'].setdefault('camisetas', {})['popularidad'] = 60.0
    alin2 = _asegurar_alineacion(mi2)
    j2 = mi2.jugadores[alin2.titulares[3]]
    j2.notas_recientes = [5.3, 5.4]; j2.partidos_jugados = 4; j2.moral = 65
    p2, loc2, vis2 = _clasico(e2, 1)
    conf2 = P.evaluar_pre(e2, loc2, vis2, 'liga')
    q_def = {
        'texto': "¿Seguirá jugando?",
        'respuestas': {'elogioso': "Confío en su calidad. Sigue siendo titular en mi equipo."},
        'usa_jugador': False, 'medio': conf2['medios'][0], 'periodista': 'Test', 'recuerda': '',
        'rendimiento': {'tema': 'titular_flojo', 'n_id': j2.id, 'otro_id': None, 'n': j2.apellido,
                        'rueda': f"{conf2['clave']}:pre", 'partido_clave': conf2['clave'], 'fase': 'pre', 'promesas': {'elogioso': 'sigue_titular'}},
    }
    conf2['preguntas'][1] = q_def
    assert "Prometes que siga titular" in PR.pista({'pregunta': q_def}, 'elogioso')
    _responder_q(e2, conf2, q_def, 'elogioso')
    # Lo sentamos en el banco para el siguiente partido
    suplente_idx = next(i for i in range(len(mi2.jugadores)) if i not in set(alin2.titulares))
    alin2.titulares[3] = suplente_idx
    pr2 = E._datos(e2)
    assert not any(a['es_memoria'] for a in PR.asuntos(e2, 'pre', None, pr2, 'siguiente_partido:pre'))
    e2['postpartido'] = {'equipos': (mi2, _otro(e2)), 'filas_l': [{'nombre': j2.nombre_completo, 'entro': 62}]}
    q_mem2 = PR.pregunta(e2, pr2, 'siguiente_partido:post', mi2.nombre, 'post', None)
    assert q_mem2 is not None and q_mem2['rendimiento']['tema'] == 'memoria_sento_titular', q_mem2
    moral_antes, pop_antes2 = j2.moral, F.popularidad(e2)
    conf_m2 = dict(conf2, clave='siguiente_partido', pregunta=q_mem2, preguntas=[q_mem2], i=0, respuesta=None, dadas=[], acum=None)
    E._normalizar(conf_m2)
    P.responder(e2, conf_m2, next(iter(q_mem2['respuestas'])))
    assert j2.moral < moral_antes and F.popularidad(e2) < pop_antes2

    # Si cumples tu palabra (lo sientas tras decir «va al banco»), NO hay reproche
    e3 = _estado(); _limpiar_notas(e3); mi3 = e3['mi_equipo']
    alin3 = _asegurar_alineacion(mi3)
    j3 = mi3.jugadores[alin3.titulares[4]]
    pr3 = E._datos(e3)
    PR._memoria(pr3)['promesas_banco'][str(j3.id)] = {
        'jugador_id': j3.id, 'nombre': j3.nombre_completo, 'n': j3.apellido,
        'tipo': 'va_banco', 'frase': "Va al banco.", 'rueda': 'j1:pre', 'partido_clave': 'j1', 'fase': 'pre', 'cobrada': False,
    }
    suplente_idx3 = next(i for i in range(len(mi3.jugadores)) if i not in set(alin3.titulares))
    alin3.titulares[4] = suplente_idx3
    e3['postpartido'] = {'equipos': (mi3, _otro(e3)), 'filas_l': [{'nombre': j3.nombre_completo, 'entro': 62}]}
    assert not any(a.get('es_memoria') for a in PR.asuntos(e3, 'post', None, pr3, 'j2:post'))
    assert PR._memoria(pr3)['promesas_banco'][str(j3.id)]['cobrada']


def test_orden_limites_y_no_desplaza_prioritarios():
    # Partido normal (2 preguntas) con mercado activo: mercado ocupa el hueco 2 y rendimiento NO lo desplaza
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']; otro = _otro(e)
    j_mal = _titular_en(mi, 'MED')
    j_mal.notas_recientes = [5.2, 5.3, 5.4]; j_mal.partidos_jugados = 4
    NG.registrar_pase(e, otro.jugadores[0], otro.nombre, mi.nombre, 10_000_000, True)
    mi.jugadores.append(otro.jugadores.pop(0))
    orig_prob = PR.PROB_RUEDA
    PR.PROB_RUEDA = 1.0
    try:
        _p, loc, vis = _situar(e, 1)
        e.pop('prensa_overlay', None)
        conf_norm = P.evaluar_pre(e, loc, vis, 'liga')
        assert len(conf_norm['preguntas']) == 2
        assert any(q.get('mercado') for q in conf_norm['preguntas'])
        assert not any(q.get('rendimiento') for q in conf_norm['preguntas'])

        # Partido grande (3 preguntas) con mercado activo: mercado en índice 1 y rendimiento en índice 2 (después)
        e2 = _estado(); _limpiar_notas(e2); mi2 = e2['mi_equipo']; otro2 = _otro(e2)
        j_mal2 = _titular_en(mi2, 'MED')
        j_mal2.notas_recientes = [5.1, 5.2, 5.3]; j_mal2.partidos_jugados = 5
        NG.registrar_pase(e2, otro2.jugadores[0], otro2.nombre, mi2.nombre, 10_000_000, True)
        mi2.jugadores.append(otro2.jugadores.pop(0))
        _p2, loc2, vis2 = _clasico(e2, 1)
        e2.pop('prensa_overlay', None)
        conf_gr = P.evaluar_pre(e2, loc2, vis2, 'liga')
        assert len(conf_gr['preguntas']) == 3
        assert conf_gr['preguntas'][1].get('mercado')
        assert conf_gr['preguntas'][2].get('rendimiento')
        assert sum(1 for q in conf_gr['preguntas'] if q.get('rendimiento')) == 1

        # Mal trato en partido normal (2 preguntas): NO es desplazado por rendimiento
        e3 = _estado(); _limpiar_notas(e3); mi3 = e3['mi_equipo']
        _titular_en(mi3, 'MED').notas_recientes = [5.1, 5.2]; _titular_en(mi3, 'MED').partidos_jugados = 4
        for m in E._datos(e3)['medios'].values():
            m['trato'] = 20
        _p3, loc3, vis3 = _situar(e3, 1)
        e3.pop('prensa_overlay', None)
        conf_mt = P.evaluar_pre(e3, loc3, vis3, 'liga')
        assert any(q.get('reclamo') for q in conf_mt['preguntas'])
        assert not any(q.get('rendimiento') for q in conf_mt['preguntas'])

        # Promesa resuelta en postpartido normal (2 preguntas): NO es desplazada por rendimiento
        e4 = _estado(); _limpiar_notas(e4); mi4 = e4['mi_equipo']
        _titular_en(mi4, 'MED').notas_recientes = [5.1, 5.2]; _titular_en(mi4, 'MED').partidos_jugados = 4
        _p4, loc4, vis4 = _situar(e4, 1)
        clave4 = P._clave(e4, loc4, vis4, 'liga')
        E._datos(e4)['resuelta'] = {'clave': clave4, 'tono': 'motivador', 'frase': "Vamos a ganar.", 'rival': vis4.nombre, 'autor': '', 'resultado': 'cumplida', 'contada': False}
        e4.pop('prensa_overlay', None)
        conf_pr = P.evaluar_post(e4, loc4, vis4, 3, 0, 'liga')
        assert conf_pr is not None and any(q.get('recuerda') for q in conf_pr['preguntas'])
        assert not any(q.get('rendimiento') for q in conf_pr['preguntas'])
    finally:
        PR.PROB_RUEDA = orig_prob


def test_enfriamiento_sin_repetir_y_medida_en_40_ruedas():
    # 1. Ningún jugador se repite en 4 ruedas
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    j = _titular_en(mi, 'DEL')
    j.notas_recientes = [5.2, 5.3]; j.partidos_jugados = 4
    pr = E._datos(e)
    orig_prob = PR.PROB_RUEDA
    PR.PROB_RUEDA = 1.0
    try:
        salidas = [PR.pregunta(e, pr, f"enf:{k}:pre", mi.nombre, 'pre', None) for k in range(1, 7)]
        assert salidas[0] is not None
        assert salidas[1] is None and salidas[2] is None and salidas[3] is None, "enfriamiento de 4 ruedas"
        assert salidas[4] is not None and salidas[4]['texto'] != salidas[0]['texto'], "no repite pregunta mientras haya otras"
    finally:
        PR.PROB_RUEDA = orig_prob

    # 2. Medida real en 40 ruedas con varios casos en el plantel y rival (probabilidad ~45 %)
    e40 = _estado(); _limpiar_notas(e40); mi40 = e40['mi_equipo']; riv40 = _otro(e40)
    alin = _asegurar_alineacion(mi40)
    # Armamos varios jugadores en situaciones distintas para tener casos reales en las 40 ruedas
    t = [mi40.jugadores[i] for i in alin.titulares]
    t[0].notas_recientes = [5.2, 5.3, 5.4]; t[0].partidos_jugados = 6                  # portero_dudoso
    t[1].edad = 35; t[1].notas_recientes = [5.3, 5.4]; t[1].partidos_jugados = 6      # veterano_acabado
    t[2].edad = 19; t[2].notas_recientes = [5.4, 5.5]; t[2].partidos_jugados = 5      # joven_quemado
    t[3].notas_recientes = [7.9, 8.1, 8.2]; t[3].forma = 'imparable'; t[3].partidos_jugados = 6
    t[4].notas_recientes = [5.4, 5.5, 7.4, 7.5]; t[4].partidos_jugados = 6            # renacido
    t[5].posicion = 'DEL'; t[5].goles = 7; t[5].partidos_jugados = 6; t[5].notas_recientes = [7.4, 7.6]
    t[6].posicion = 'DEL'; t[6].goles = 0; t[6].partidos_jugados = 7; t[6].notas_recientes = [5.6, 5.7]
    _media(t[7], 86); t[7].notas_recientes = [5.3, 5.4]; t[7].partidos_jugados = 6    # estrella_apagada
    t[8].edad = 20; t[8].notas_recientes = [7.5, 7.6]; t[8].partidos_jugados = 5      # joven_explota
    sup = _suplente_en(mi40, 'MED')
    mi40.pj = 10; sup.partidos_jugados = 2; sup.notas_recientes = [7.5, 7.7]          # suplente_pide_sitio
    riv40.jugadores[0].notas_recientes = [8.0, 8.1]; riv40.jugadores[0].partidos_jugados = 6

    pr40 = E._datos(e40)
    con_rend, distintas = 0, set()
    ultimo_por_jugador = {}
    for k in range(1, 41):
        q = PR.pregunta(e40, pr40, f"med40:{k}:pre", mi40.nombre, 'pre', riv40)
        if q is not None:
            con_rend += 1
            distintas.add(q['texto'])
            clave_j = q['rendimiento'].get('n_id') or q['rendimiento'].get('n')
            if clave_j in ultimo_por_jugador:
                assert k - ultimo_por_jugador[clave_j] >= PR.ENFRIAMIENTO_JUGADOR, (clave_j, k, ultimo_por_jugador[clave_j])
            ultimo_por_jugador[clave_j] = k
    print(f"    40 ruedas: {con_rend}/40 con rendimiento ({con_rend * 100 / 40:.1f} %), {len(distintas)} preguntas distintas")
    assert 10 <= con_rend <= 26, f"se esperaba ~45 % en 40 ruedas, salieron {con_rend}"
    assert len(distintas) == con_rend, "no repite preguntas mientras haya otras"


def test_noticias_rendimiento_inicio_limite_y_titulares():
    # Claves nuevas en titulares.BANCO: 8 formas y 3 cortas cada una
    for clave in ('rendimiento_mal', 'rendimiento_seco', 'rendimiento_imparable', 'rendimiento_goleador'):
        formas, cortas = T.BANCO[clave]
        assert len(formas) == 8 and len(cortas) == 3, (clave, len(formas), len(cortas))

    # Cuando empieza un caso fuerte publica una noticia (tuya primero), con notas reales y <= 60 chars, y no repite la jornada siguiente
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']; otro = _otro(e)
    mio = _titular_en(mi, 'DEL')
    mio.notas_recientes = [8.0, 8.2, 8.1]; mio.forma = 'imparable'; mio.goles = 6; mio.partidos_jugados = 5
    ajeno = max(otro.jugadores, key=lambda x: x.overall)
    _media(ajeno, 86); ajeno.notas_recientes = [5.1, 5.2, 5.3]; ajeno.partidos_jugados = 5

    # Jornada 1: publica solo 1 noticia (la tuya primero)
    p = next(x for x in e['liga'].calendario if x.jornada == 1)
    p.jugado = True; p.goles_local, p.goles_visitante = 1, 0
    antes = len(N.lista(e))
    PR.publicar_jornada(e)
    nuevas = N.lista(e)[:len(N.lista(e)) - antes]
    assert len(nuevas) == 1, nuevas
    nota = nuevas[0]
    assert len(nota['titular']) <= N.MAX_TITULAR and '—' not in nota['titular']
    assert mio.apellido in nota['titular'] + nota['cuerpo']
    assert "8.0" in nota['cuerpo'] or "8.2" in nota['cuerpo'] or "6 goles" in nota['cuerpo'], nota['cuerpo']

    # Jornada 2: los mismos casos siguen activos -> NO vuelve a publicar
    p2 = next(x for x in e['liga'].calendario if x.jornada == 2)
    p2.jugado = True; p2.goles_local, p2.goles_visitante = 1, 0
    assert PR.publicar_jornada(e) == 0

    # Caso ajeno (figura conocida de la liga) cuando no hay caso tuyo nuevo
    e2 = _estado(); _limpiar_notas(e2); otro2 = _otro(e2)
    estrella = max(otro2.jugadores, key=lambda x: x.overall)
    _media(estrella, 86); estrella.notas_recientes = [5.1, 5.2, 5.3]; estrella.partidos_jugados = 5
    assert NG_GEN._rendimiento(e2, random.Random(1)) == 1
    nota_ajena = N.lista(e2)[0]
    assert estrella.apellido in nota_ajena['titular'] + nota_ajena['cuerpo'] and len(nota_ajena['titular']) <= N.MAX_TITULAR


def test_json_y_partida_vieja():
    e = _estado(); _limpiar_notas(e); mi = e['mi_equipo']
    mi.alineacion_activa = None
    for roto in ({}, {'prensa': None}, {'prensa': {'rendimiento': None}},
                 {'prensa': {'rendimiento': {'turno': 'mal', 'ruedas': [], 'promesas_banco': [], 'por_jugador': None}}}):
        e['datos_carrera'] = roto
        pr = E._datos(e)
        assert PR.pregunta(e, pr, 'vieja:pre', mi.nombre, 'pre', None) is None
        json.dumps(e['datos_carrera'])

    j = mi.jugadores[0]
    j.notas_recientes = [5.2, 5.3]; j.partidos_jugados = 4
    orig_prob = PR.PROB_RUEDA
    PR.PROB_RUEDA = 1.0
    try:
        pr = E._datos(e)
        q = PR.pregunta(e, pr, 'json_ok:pre', mi.nombre, 'pre', None)
        assert q is not None
        e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
        q_otra = PR.pregunta(e, E._datos(e), 'json_ok:pre', mi.nombre, 'pre', None)
        assert q_otra is not None and q_otra['texto'] == q['texto']
    finally:
        PR.PROB_RUEDA = orig_prob


def test_promesas_etiquetadas_y_suplentes():
    e = _estado(); mi = e['mi_equipo']; _limpiar_notas(e)
    j = _suplente_en(mi, 'DEL')
    j.notas_recientes = [5.1, 5.2]; j.partidos_jugados = 8; j.edad = 19; j.moral = 30
    assert not any(a['tema'] in PR.TEMAS_MAL and a['n_id'] == j.id for a in PR.asuntos(e))
    q = PR._armar_dict_pregunta('titular_flojo', 0, {'n': j.apellido, 'nota': '5.1'}, {'n_id': j.id})
    assert 'Prometes dejarlo en el banco' not in PR.pista({'pregunta': q}, 'agresivo')
    q = PR._armar_dict_pregunta('goleador_seco', 4, {'n': j.apellido}, {'n_id': j.id})
    assert 'Prometes dejarlo en el banco' in PR.pista({'pregunta': q}, 'humilde')


def test_memoria_respeta_sancion_y_once_real():
    e = _estado(); mi = e['mi_equipo']; j = _titular_en(mi)
    pr = E._datos(e)
    reg = {'tipo': 'sigue_titular', 'rueda': 'j1:post', 'partido_clave': 'j1', 'fase': 'post'}
    PR._memoria(pr)['promesas_banco'][str(j.id)] = reg
    e['postpartido'] = {'modo': 'copa', 'equipos': (mi, _otro(e)),
                       'filas_l': [{'nombre': mi.jugadores[1].nombre_completo, 'entro': None}]}
    j.sancion_copa = 1
    PR.anotar_bajas(e, 'j2', 'copa')
    assert not reg.get('cobrada')
    j.sancion_copa = 0  # cumplió la sanción durante el partido
    assert not any(a['es_memoria'] for a in PR.asuntos(e, 'post', None, pr, 'j2:post'))
    assert reg['cobrada']
    reg['cobrada'] = False; j.sancion_copa = 0
    assert any(a['tema'] == 'memoria_sento_titular' for a in PR.asuntos(e, 'post', None, pr, 'j3:post'))


def test_titular_rendimiento_no_provoca_al_rival():
    from unittest.mock import patch
    e = _estado(); mi = e['mi_equipo']; _limpiar_notas(e)
    _, loc, vis = _clasico(e, 1)
    conf = P.evaluar_pre(e, loc, vis, 'liga')
    j = _titular_en(mi)
    q = {'texto': '¿Qué opina?', 'respuestas': {'agresivo': 'Debe mejorar.'},
         'rendimiento': {'tema': 'titular_flojo', 'n_id': j.id, 'n': j.apellido},
         'medio': conf['medios'][0], 'periodista': 'Test', 'recuerda': ''}
    conf['preguntas'] = [q]
    _responder_q(e, conf, q, 'agresivo')
    with patch.object(T, 'con_cita', return_value=[]), patch.object(T, 'elegir', wraps=T.elegir) as elegir:
        E._cerrar(e, conf)
    assert any(c.args[1] == 'dice_rendimiento' for c in elegir.call_args_list)


def test_elogio_rendimiento_no_inventa_aumento():
    e = _estado(); mi = e['mi_equipo']; j = _titular_en(mi)
    _, loc, vis = _clasico(e, 1)
    conf = P.evaluar_pre(e, loc, vis, 'liga')
    conf['declaracion'] = ''
    j.moral = 100
    q = {'texto': '¿Qué opina?', 'respuestas': {'elogioso': 'Confío en él.'}, 'jugador_id': j.id,
         'rendimiento': {'tema': 'titular_flojo', 'n_id': j.id, 'n': j.apellido},
         'medio': conf['medios'][0], 'periodista': 'Test', 'recuerda': ''}
    conf['preguntas'] = [q]
    res = _responder_q(e, conf, q, 'elogioso')
    assert j.moral == 100
    assert not any('Sube la moral de' in t or 'agradece el respaldo' in t for t in res['efectos'])


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
