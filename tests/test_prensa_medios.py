"""Rotación de diarios, periodistas y preguntas propias."""
import copy
import json
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado, _declaraciones
from test_prensa_efectos import _pre, _decir
from alpha_football import prensa as P, prensa_efectos as E
from alpha_football.prensa_banco_medios import BANCO_MEDIOS


def _armar(e, numero, fase='pre', motivo='clasico', resultado=None):
    q = {'texto': 'Motivo', 'respuestas': {'humilde': 'Bien', 'evasivo': 'Nada'}}
    conf = {'clave': str(numero), 'fase': fase, 'motivo': motivo, 'resultado': resultado,
            'club': 'Club', 'rival': 'Rival', 'habla': 'dt', 'pregunta': q, 'respuesta': None}
    E.armar(e, conf, {}, q, resultado)
    return conf


def _banco():
    return {m: {fase: [{'texto': f'{m} {fase} {i}', 'respuestas': {'humilde': 'Bien'}} for i in range(2)]
                for fase in ('pre', 'gana', 'empata', 'pierde')} for m in P.MEDIOS}


def test_rotacion_y_rearmado():
    e = _estado(); anteriores = set(); ultimos = {}; vistos = set(); bloque = set()
    for i in range(30):
        conf = _armar(e, i)
        assert len(P.presentes(conf)) == 3 and not anteriores.intersection(conf['medios'])
        antes = copy.deepcopy(e['datos_carrera']['prensa'])
        repetida = _armar(e, i)
        assert (conf['medios'], conf['gente'], conf['preguntas']) == (repetida['medios'], repetida['gente'], repetida['preguntas'])
        assert antes == e['datos_carrera']['prensa']
        for m, j in P.presentes(conf):
            assert ultimos.get(m) != j
            ultimos[m] = j; vistos.add((m, j)); bloque.add(m)
        anteriores = set(conf['medios'])
        if i % 3 == 2:
            assert len(bloque) == 9
            bloque.clear()
    assert len(vistos) == 27
    json.dumps(e['datos_carrera']['prensa'])


def test_molesto_y_saltar():
    e = _estado(); primera = _armar(e, 1)
    molesto = next(m for m in P.MEDIOS if m not in primera['medios'])
    E._datos(e)['medios'][molesto]['trato'] = 20
    segunda = _armar(e, 2)
    assert molesto in segunda['medios']
    reclamos = {E._llenar(q, {'medio': P.MEDIOS[molesto]['nombre']})['texto'] for q in BANCO_MEDIOS['mal_trato']}
    assert any(q['medio'] == molesto and q['texto'] in reclamos for q in segunda['preguntas'])
    tercera = _armar(e, 3)
    assert molesto not in tercera['medios']
    cuarta = _armar(e, 4)
    assert molesto in cuarta['medios']
    antes = P.trato(e); e['prensa_overlay'] = cuarta; P.saltar(e)
    assert P.trato(e) == {m: v - 4 if m in cuarta['medios'] else v for m, v in antes.items()}


def test_preguntas_propias_y_promesa():
    e = _estado()
    with patch.object(E, 'BANCO_DIARIOS', _banco()):
        por_medio = {}
        for i in range(45):
            conf = _armar(e, i)
            propias = [q for q in conf['preguntas'] if q.get('propia')]
            assert len(propias) == 1 and propias[0]['medio'] in conf['medios']
            q = propias[0]; m = q['medio']
            usadas = por_medio.setdefault(m, set())
            if len(usadas) == 2:
                usadas.clear()
            assert q['texto'] not in usadas
            usadas.add(q['texto'])
            assert _armar(e, i)['preguntas'] == conf['preguntas']
        E._datos(e)['resuelta'] = {'clave': 'promesa', 'resultado': 'cumplida', 'frase': 'Vamos a ganar', 'autor': ''}
        conf = _armar(e, 'promesa', fase='post', motivo='debut', resultado='gana')
        assert len(conf['preguntas']) == 2 and conf['preguntas'][1]['recuerda']
        assert not any(q.get('propia') for q in conf['preguntas'])


def test_vieja_y_datos_invalidos():
    e = _estado(); e['datos_carrera']['prensa'] = {'medios': {'serio': {'trato': 27}, 'datos': {'trato': []}},
                                                    'asientos': [], 'visitas': 'mal', 'ultima_rueda': 4}
    vieja = {'preguntas': [{'texto': 'hola', 'medio': 'datos'}], 'gente': {'datos': 8}}
    assert P.presentes(vieja) == [('datos', 0), ('serio', 0), ('sensacionalista', 0)]
    assert P.trato(e)['serio'] == 27 and P.trato(e)['datos'] == 50
    conf = _armar(e, 1)
    conf['medios'] = [None, 'datos', 'datos']; conf['gente'] = {'datos': 'mal'}
    assert len(P.presentes(conf)) == 3 and P.presentes(conf)[0] == ('datos', 0)
    json.dumps(e['datos_carrera']['prensa'])


def test_gustos_pistas_y_firma():
    for tono, cambio in [('humilde', 4), ('motivador', -3), ('evasivo', -5)]:
        e = _estado(); conf, _, _ = _pre(e)
        conf['medios'][0] = 'datos'; conf['gente']['datos'] = 1
        conf['preguntas'][0]['medio'] = 'datos'; conf['preguntas'][0]['periodista'] = P.MEDIOS['datos']['periodistas'][1]
        conf['pregunta']['respuestas'][tono] = 'Respuesta'
        pistas = P.pistas(e, conf, tono)
        assert any(('Le gusta a ' if cambio > 0 else 'Le molesta a ') + 'La Planilla' == p for p in pistas)
        antes = P.trato(e)['datos']; P.responder(e, conf, tono)
        assert P.trato(e)['datos'] == antes + cambio
    e = _estado(); conf, _, _ = _pre(e); medio = conf['medios'][0]
    E._datos(e)['medios'][medio]['trato'] = 90
    _decir(e, 'humilde'); P.saltar(e)
    cierre = conf['cierre']; firma = f" ({P.MEDIOS[medio]['nombre']}, {cierre['periodista']})"
    assert cierre['favorable'] == 1 and cierre['cuerpo'].endswith(firma)
    assert any(n['cuerpo'].endswith(firma) for n in _declaraciones(e))


def test_titulares_propios_y_de_tono():
    titulares = {m: {'bueno': ['Exclusiva de {q}'], 'malo': ['Crítica de {q}']} for m in P.MEDIOS}
    vistos = set()
    with patch.object(E, 'TITULARES', titulares):
        for i in range(20):
            e = _estado(); conf = _armar(e, i)
            medio = conf['medios'][0]
            E._datos(e)['medios'][medio]['trato'] = 90
            e['prensa_overlay'] = conf
            _decir(e, 'humilde'); P.saltar(e)
            vistos.add(conf['cierre']['titular'].startswith('Exclusiva de'))
        assert vistos == {False, True}


def test_hablan_todos_y_el_molesto_no_abre():
    e = _estado()
    with patch.object(E, 'BANCO_DIARIOS', _banco()):
        for i in range(30):
            conf = _armar(e, i)
            if len(conf['preguntas']) == 3:
                assert {q['medio'] for q in conf['preguntas']} == set(conf['medios'])
            for m in P.MEDIOS:
                e['datos_carrera']['prensa']['medios'][m]['trato'] = 10 if i % 2 else 50
            reclamo = e['datos_carrera']['prensa']['asientos'][f'{i}:pre']['reclamo']
            assert not reclamo or conf['preguntas'][0]['medio'] != reclamo


def test_copa_por_penales_no_es_un_empate():
    e = _estado()
    q = {'texto': 'Motivo', 'respuestas': {'humilde': 'Bien'}}
    conf = {'clave': 'copa', 'fase': 'post', 'motivo': 'copa_final', 'resultado': 'empata', 'club': 'Club', 'rival': 'Rival',
            'habla': 'dt', 'pregunta': q, 'respuesta': None}
    with patch.object(E, 'BANCO_DIARIOS', _banco()):
        E.armar(e, conf, {}, q, 'gana')
    assert [' gana ' in x['texto'] for x in conf['preguntas'] if x.get('propia')] == [True]


def test_si_habla_un_jugador_nadie_reclama():
    e = _estado(); _armar(e, 0)
    for m in P.MEDIOS:
        e['datos_carrera']['prensa']['medios'][m]['trato'] = 10
    conf = {'clave': '1', 'fase': 'pre', 'habla': 'jugador'}
    assert E._asientos(e['datos_carrera']['prensa'], conf, E.random.Random(1))[2] == ''


def test_periodista_se_recupera_por_su_nombre():
    from alpha_football.ui import prensa_sala as PS
    conf = {'medios': ['datos'], 'preguntas': [{'medio': 'datos', 'periodista': "Iker Porcentaje"}, {'medio': 'humor', 'periodista': "Lola Carcajada"}]}
    assert PS.presentes(conf) == P.presentes(conf) and P.presentes(conf)[:2] == [('datos', 2), ('humor', 1)]


if __name__ == '__main__':
    fallos = 0
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_') and callable(f):
            try:
                f(); print(f'  {nombre}: OK')
            except Exception as ex:
                fallos += 1; print(f'  {nombre}: FALLA {type(ex).__name__}: {ex}')
    sys.exit(1 if fallos else 0)
