"""Charlas al pitazo con el descenso encima: cuándo salen, cuánto se repiten, qué hacen y que el partido termine igual."""
import sys, os, random
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
import test_presentacion_v410 as T
from alpha_football import charla as CH
from alpha_football.ui import charla_screen as CS, match_screen as MS

screen = T.screen


def _caso(puntos_mios, jornada, abajo=(10, 12), resto=60):
    """Premier: tú con `puntos_mios`, otros dos con `abajo` y los demás con `resto`; el partido de la jornada, perdido 0-1."""
    e = T.estado_carrera()
    liga, mi = e['liga'], e['mi_equipo']
    otros = [x for x in liga.equipos if x is not mi]
    for x, p in zip(otros, list(abajo) + [resto] * len(otros)):
        x.puntos, x.gf, x.gc = p, 0, 0
    mi.puntos, mi.gf, mi.gc = puntos_mios, 0, 0
    liga.calendario = [NS(jornada=jornada, jugado=True, local_id=mi.id, visitante_id=otros[-1].id, goles_local=0, goles_visitante=1)]
    otros[-1].puntos = resto
    return e, liga.calendario[0], liga.num_jornadas


def test_situaciones():
    total = T.estado_carrera()['liga'].num_jornadas
    for esperada, mios, jornada, abajo, resto in (('peligro', 14, total - 5, (10, 12), 60), ('ultima', 14, total - 1, (12, 13), 16),
                                                   ('descendido', 22, total - 2, (30, 30), 60), ('salvado', 30, total - 1, (24, 25), 30)):
        e, p, _ = _caso(mios, jornada, abajo, resto)
        if esperada == 'salvado':
            CH.marcar_descenso(e, 'peligro', total - 8)
        assert CH.situacion_descenso(e, p) == esperada, (esperada, CH.situacion_descenso(e, p))


def test_cuando_no_sale():
    total = T.estado_carrera()['liga'].num_jornadas
    e, p, _ = _caso(14, total - 5)
    assert not CH.situacion_descenso(e, p, 'copa') and not CH.situacion_descenso(e, p, 'amistoso')
    e['reto_partido'] = {'t': 1}
    assert not CH.situacion_descenso(e, p)
    for campo, valor in (('division', 2), ('tipo', 'arabia')):
        e, p, _ = _caso(14, total - 5)
        setattr(e['liga'], campo, valor)
        assert not CH.situacion_descenso(e, p), campo
    e, p, _ = _caso(14, total // 2)                       # aún no es el último tercio
    assert not CH.situacion_descenso(e, p)
    e, p, _ = _caso(70, total - 5)                        # tranquilo arriba
    assert not CH.situacion_descenso(e, p)
    e, p, _ = _caso(0, total - 1, (30, 30))               # ya estaba descendido antes de jugar
    assert not CH.situacion_descenso(e, p)
    e, p, _ = _caso(14, total - 5)
    p.jugado = False
    assert not CH.situacion_descenso(e, p)


def test_no_cansa():
    total = T.estado_carrera()['liga'].num_jornadas
    e, p, _ = _caso(14, total - 6)
    del e['datos_carrera']                                # partida vieja
    assert CH.situacion_descenso(e, p) == 'peligro' and 'datos_carrera' not in e
    CH.marcar_descenso(e, 'peligro', p.jornada)
    for salto, toca in ((1, None), (2, None), (3, 'peligro')):
        p.jornada = total - 6 + salto
        assert CH.situacion_descenso(e, p) == toca, salto
    e['temporada'] = 2
    p.jornada = total - 5
    assert CH.situacion_descenso(e, p) == 'peligro'
    e, p, _ = _caso(5, total - 2, (30, 30))
    CH.marcar_descenso(e, 'descendido', p.jornada)
    assert not CH.situacion_descenso(e, p)
    import json; json.dumps(e['datos_carrera'])


def test_opciones_variadas_y_con_riesgo():
    for sit, ops in CH.OPCIONES_FINAL.items():
        assert len(set(ops)) == 4
        for op in ops:
            fs = CH.FRASES_FINAL[sit][op]
            assert len(set(fs)) >= 4 and CH.FINALES[op] and op in CH._PEGA
    e = T.estado_carrera()
    plantel = e['mi_equipo'].jugadores
    vistas = []
    for k in range(6):
        vistas.append(CH.frase_final(e, 'peligro', 'cara'))
        CH.dar_final(e, 'peligro', 'cara', plantel, plantel[:12], {}, 'p', random.Random(k))
    assert all(a != b for a, b in zip(vistas, vistas[1:])) and len(set(vistas)) == 4
    for sit, ops in CH.OPCIONES_FINAL.items():             # ninguna gana siempre
        for op in ops:
            medias = []
            for k in range(60):
                for j in plantel:
                    j.moral = 60
                medias.append(CH.dar_final(e, sit, op, plantel, [], {}, 'gep'[k % 3], random.Random(k))['media'])
            assert min(medias) < 0 < max(medias), (sit, op, min(medias), max(medias))


def test_la_moral_cambia():
    e = T.estado_carrera()
    plantel = e['mi_equipo'].jugadores
    for j in plantel:
        j.moral = 60
    r = CH.dar_final(e, 'salvado', 'abrazo', plantel, plantel[:12], {j.id: 90 for j in plantel[:11]}, 'g', random.Random(4))
    assert any(j.moral != 60 for j in plantel) and all(abs(j.moral - 60) <= CH.TOPE_FINAL for j in plantel)
    assert len(r['reacciones']) == 12 and all(j.moral - 60 == n for j, n in r['reacciones'])
    assert CH.que_dijo(plantel[0], 'abrazo', 1) == "se sintió parte"


def test_el_animo_cuadra():
    for i in range(12):
        for r in (None, -2, 0, 3):
            for t in (0, 400, 900):
                q = CS._pose_final('descendido', i, r, t)
                assert q['altura'] == 0 and q['bo'] < 1, (i, r)      # ni saltos ni gritos de fiesta
        assert abs(CS._pose_final('salvado', i, None, 0)['b2']) > 60
    for op in CH.FINALES:
        for r in (2, -2):
            assert len({CH.que_dijo(None, op, r, n) for n in range(3)}) == 3, op


def _final(e, forzar):
    """Juega un partido entero, pulsa continuar y devuelve adónde lleva (None si se abrió la charla)."""
    T._vivo(e)
    T._avanzar(e, 45)
    for _ in range(60):
        if e['sim_estado'] == 'segundo_tiempo':
            break
        e['sim_last_tick'] = -10 ** 9; e['sim_pausa_hasta'] = 0
        T.key(pygame.K_RETURN); MS.render(screen, e)
    T._avanzar(e, e['sim_fin'])
    antes, CH.situacion_descenso = CH.situacion_descenso, forzar
    try:
        for _ in range(60):
            e['sim_pausa_hasta'] = 0; e['sim_flash_goles'] = 0; e['sim_last_tick'] = -10 ** 9
            e.pop('prensa_overlay', None)                 # la conferencia se prueba aparte
            T.key(pygame.K_RETURN)
            destino = MS.render(screen, e)
            if destino or e.get('sim_charla_final'):
                return destino
    finally:
        CH.situacion_descenso = antes
    raise AssertionError(e.get('sim_estado'))


def test_el_partido_sale_igual():
    e = T.estado_carrera()
    assert _final(e, lambda *a: None) == 'league_screen' and 'sim_charla_final' not in e


def test_charla_tras_el_partido():
    for tecla, habla in ((pygame.K_4, True), (pygame.K_ESCAPE, False)):
        random.seed(3)
        e = T.estado_carrera()
        assert _final(e, lambda *a: 'peligro') is None
        d = e['sim_charla_final']
        assert d['opciones'] == CH.OPCIONES_FINAL['peligro'] and e['datos_carrera']['charla_descenso']['dichas'] == ['peligro']
        d['adentro'] = True                               # la entrada a oscuras se prueba en test_charla_rivales_penales
        T.key(tecla)
        destino = MS.render(screen, e)
        if habla:
            assert destino is None and d['res']['tono'] == 'telefonos'
            T.key(pygame.K_RETURN); destino = MS.render(screen, e)
        assert destino == 'league_screen' and 'sim_charla_final' not in e and 'sim_resultado' not in e


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print(f"  {nombre}: OK")
