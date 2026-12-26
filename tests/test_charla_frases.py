# -*- coding: utf-8 -*-
"""Lo que se dice en la charla: hay de sobra, cabe en pantalla, viene al caso y no se repite hasta agotarse."""
import json
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame

pygame.init()
pygame.display.set_mode((1280, 720))
import test_charla_rivales_penales as TC
from alpha_football import charla as CH
from alpha_football.data import charlas as TX
from alpha_football.ui import charla_screen as CS, manga as M


def _todas():
    for g in TX.FRASES.values():
        for fs in g.values():
            yield from fs
    for m in TX.SEGUN.values():
        for c in m.values():
            assert set(c) == set(CH.TONOS)
            for fs in c.values():
                yield from fs


def test_hay_muchas_y_no_se_repiten():
    fs = list(_todas())
    assert len(fs) > 250 and len(set(fs)) == len(fs), (len(fs), [f for f in fs if fs.count(f) > 1])
    assert len({CH._id(f) for f in fs}) == len(fs) <= CH.TOPE_OIDAS
    assert all(len(x) >= 10 for g in TX.FRASES.values() for x in g.values())
    assert not [f for f in fs if '—' in f or '{' in f.replace('{rival}', '')]


def test_caben():
    largo = "Sunderland Til-I-Get-Home"
    for f in _todas():
        t = f.replace('{rival}', largo)
        assert len(M.lineas_que_caben(t, 356 - 36, 24, 'negrita', 4, 17)[0]) <= 4, t
        assert len(M.lineas_que_caben(f"«{t}»", 394 - 56, 19, 'negrita', 3, 16)[0]) <= 3, t
    for d in (TX.GUSTA, TX.MOLESTA):
        assert all(len(set(v)) >= 6 and max(map(len, v)) <= 26 for v in d.values())
    for fs in TX.BALANCE.values():
        assert all(len(M.lineas_que_caben(f, 352, 26, 'negrita', 2, 22)[0]) <= 2 for f in fs)


def test_no_repite_hasta_agotar():
    e = {'datos_carrera': {}}
    vistas = []
    for i in range(10):
        r = CH.elegir_frases(e, 'previa', 0, 0, ['clasico', 'casa'], "Rival", random.Random(i))
        assert set(r) == set(CH.TONOS) and not any('{' in x for x in r.values())
        vistas += r.values()
    assert len(set(vistas)) == len(vistas) == 30
    for i in range(60):                                   # agotadas, sigue y nunca da la misma dos veces seguidas
        antes, r = r, CH.elegir_frases(e, 'previa', 0, 0, ['clasico', 'casa'], "Rival", random.Random(i))
        assert all(r[t] != antes[t] for t in CH.TONOS)
    assert json.loads(json.dumps(e)) == e and len(e['datos_carrera']['charlas']['oidas']) <= CH.TOPE_OIDAS


def test_viene_al_caso():
    def bolsa(momento, dif, fav, de_que):
        return {x for i in range(80) for x in CH.elegir_frases({'datos_carrera': {}}, momento, dif, fav, de_que, "Rival", random.Random(i)).values()}

    def de(m, c):
        return {f.replace('{rival}', "Rival") for fs in TX.SEGUN[m][c].values() for f in fs}
    goleados = bolsa('descanso', -3, 0, [])
    assert goleados & de('descanso', 'goleados') and not goleados & (de('descanso', 'goleando') | de('descanso', 'clasico'))
    final = bolsa('previa', 0, -1, ['final'])
    assert final & de('previa', 'final') and final & de('previa', 'chico') and not final & (de('previa', 'casa') | de('previa', 'favorito'))
    assert bolsa('descanso', 0, 1, []) & de('descanso', 'favorito_atascado') and bolsa('descanso', 0, -1, []) & de('descanso', 'chico_aguanta')


def test_partido_de_verdad_y_partida_vieja():
    e = TC.T.estado_carrera()
    a, b = next((a, b) for a in e['liga'].equipos for b in e['liga'].equipos if a is not b and TC.RV.tipo(e, a, b) == 'clasico')
    e['mi_equipo'], e['datos_carrera'] = a, {'charlas': {'ultimos': ['calmar']}}
    assert {'clasico', 'casa'} <= set(CH.contextos(e, a, b, 'liga')) and 'visita' in CH.contextos(e, b, a, 'liga')
    d = CS.abrir(e, 'previa', TC._once(a), b, de_que=CH.contextos(e, a, b, 'liga'))
    assert set(d['frases']) == set(CH.TONOS) and len(e['datos_carrera']['charlas']['oidas']) == 3
    e['match_mode'] = 'amistoso'
    CS.abrir(e, 'previa', TC._once(a), b)
    assert len(e['datos_carrera']['charlas']['oidas']) == 3


def test_reacciones_variadas():
    for tono in CH.TONOS:
        assert len({CH.que_dijo(None, tono, r, n) for r in (1, -1, 0) for n in range(6)}) == 18


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f()
            print('ok', n)
