"""v0.4.30.0: catálogo ampliado de eventos de vestuario e incidentes del partido."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402

from alpha_football import correo as C, eventos as EV, incidentes_partido as INC
from alpha_football.eventos_extra import EVENTOS_EXTRA
from test_eventos import _base, _plantel_variado   # noqa: E402

CLASES_EFECTO = {'moral', 'energia', 'forma', 'sancion', 'lesion', 'progreso', 'dinero',
                 'confianza', 'texto', 'azar', 'promesa', 'capitan'}
LADOS = {'propio', 'rival', 'ambos'}
TIPOS_INCIDENTE = {'ataque', 'defensa', 'energia', 'moral', 'amarilla', 'roja', 'lesion', 'descuento'}


def _sin_marcadores(texto):
    return '{' not in texto and '}' not in texto


def _protagonista_extra(ev, e):
    prot = ev['elige'](e, random.Random(11))
    assert prot, f"{ev['id']} no encontró protagonista"
    return prot


def test_eventos_extra_catalogo():
    assert len(EVENTOS_EXTRA) == 40
    ids = [ev['id'] for ev in EVENTOS_EXTRA]
    assert len(set(ids)) == 40
    assert len(EV.EVENTOS) == 61 and len(EV.POR_ID) == 61
    for ev in EVENTOS_EXTRA:
        assert EV.POR_ID[ev['id']] is ev
        assert ev['remitente'] in C.REMITENTES and ev['peso'] > 0
        assert 2 <= len(ev['opciones']) <= 3 and len(ev['variantes']) >= 3
        assert 0 <= ev['defecto'] < len(ev['opciones'])
        for op in ev['opciones']:
            assert op['texto'] == op['texto'].upper() and len(op['texto']) <= 24
            assert op['efectos'] and op['titular'] and op['noticia']
            for ef in op['efectos']:
                assert ef[0] in CLASES_EFECTO, (ev['id'], ef)
                if ef[0] == 'azar':
                    assert len(ef) == 4 and 0 <= ef[1] <= 1
                    for rama in (ef[2], ef[3]):
                        assert isinstance(rama, list)
                        for sub in rama:
                            assert sub[0] in CLASES_EFECTO
                elif ef[0] == 'texto':
                    assert isinstance(ef[1], str) and ef[1]
                elif ef[0] == 'confianza':
                    assert ef[1] is None and isinstance(ef[2], int)
                elif ef[0] == 'promesa':
                    assert {'tipo', 'jornadas', 'falla'} <= set(ef[2])
                else:
                    assert ef[1] in ('j', 'j2', 'plantel') or str(ef[1]).startswith('otros:')


def test_eventos_extra_textos_y_titulares_formatean():
    e = _plantel_variado()
    for ev in EVENTOS_EXTRA:
        prot = _protagonista_extra(ev, e)
        textos = [ev['asunto'], ev['cuerpo']]
        texto_vars = [ev['asunto'], ev['cuerpo']]
        for asunto, cuerpo in ev['variantes']:
            textos += [asunto, cuerpo]
            texto_vars += [asunto, cuerpo]
        for op in ev['opciones']:
            textos += [op['titular'], op['noticia']]
        for t in textos:
            assert _sin_marcadores(EV._fmt(t, e, prot)), (ev['id'], t)
        if len(prot) == 1:
            assert all('{j2}' not in t for t in texto_vars), ev['id']


def test_eventos_extra_cada_opcion_funciona():
    for ev in EVENTOS_EXTRA:
        for i in range(len(ev['opciones'])):
            e = _plantel_variado()
            m = EV.sortear(e, random.Random(7), forzar=ev['id'])
            assert m is not None, ev['id']
            assert _sin_marcadores(m['asunto']) and _sin_marcadores(m['cuerpo'])
            lineas = EV.resolver(e, m['id'], i, random.Random(i))
            assert lineas, (ev['id'], i)
            n = EV.noticias(e)
            assert len(n) == 1 and n[0]['evento'] == ev['id']
            assert _sin_marcadores(n[0]['titular']) and _sin_marcadores(n[0]['cuerpo'])
            for j in e['mi_equipo'].jugadores:
                assert 0 <= j.moral <= 100 and 0 <= j.energia <= 100 and j.lesion_dias >= 0


def test_incidentes_catalogo_y_efectos_validos():
    assert len(INC.INCIDENTES) == 40
    ids = [x['id'] for x in INC.INCIDENTES]
    assert len(set(ids)) == 40
    rojas = lesiones = 0
    for inc in INC.INCIDENTES:
        assert inc['peso'] > 0 and isinstance(inc['casa'], bool)
        assert 2 <= len(inc['textos']) <= 3
        assert len(inc['minutos']) == 2 and 1 <= inc['minutos'][0] < inc['minutos'][1] <= 90
        assert 1 <= len(inc['efectos']) <= 3
        hay_roja = hay_lesion = False
        for ef in inc['efectos']:
            tipo = ef.get('tipo')
            assert tipo in TIPOS_INCIDENTE, (inc['id'], ef)
            if tipo in ('ataque', 'defensa'):
                assert set(ef) == {'tipo', 'lado', 'factor', 'duracion'}, ef
                assert ef['lado'] in LADOS and 0.80 <= ef['factor'] <= 1.20
                assert 5 <= ef['duracion'] <= 20
            elif tipo in ('energia', 'moral'):
                assert set(ef) == {'tipo', 'lado', 'a', 'valor'}, ef
                assert ef['lado'] in LADOS and ef['a'] in ('uno', 'equipo')
                if tipo == 'energia':
                    assert -15 <= ef['valor'] <= 8
                else:
                    assert -8 <= ef['valor'] <= 8
            elif tipo in ('amarilla', 'roja'):
                assert set(ef) == {'tipo', 'lado'} and ef['lado'] in LADOS
                hay_roja = hay_roja or tipo == 'roja'
            elif tipo == 'lesion':
                assert set(ef) == {'tipo', 'lado', 'dias'} and ef['lado'] in LADOS
                assert len(ef['dias']) == 2 and 2 <= ef['dias'][0] <= ef['dias'][1] <= 10
                hay_lesion = True
            elif tipo == 'descuento':
                assert set(ef) == {'tipo', 'minutos'} and 1 <= ef['minutos'] <= 5
        rojas += hay_roja
        lesiones += hay_lesion
    assert rojas <= 2 and lesiones <= 4
    assert rojas >= 1 and lesiones >= 1


def test_incidentes_textos_y_consecuencias():
    for inc in INC.INCIDENTES:
        for t in inc['textos']:
            assert _sin_marcadores(t.format(j='Juan Pérez', club='Club Prueba', rival='Rival FC')), (inc['id'], t)
        c = INC.consecuencia(inc, 'Club Prueba', 'Rival FC', 'Juan Pérez')
        assert c.count(' · ') == len(inc['efectos']) - 1 and _sin_marcadores(c), (inc['id'], c)
    lluvia = next(i for i in INC.INCIDENTES if i['id'] == 'lluvia_fuerte')
    assert INC.consecuencia(lluvia, 'A', 'B') == "Los dos equipos: ataque -12 % por 15 min · Los dos equipos: energía -6"


def test_incidentes_sorteo_sin_repetir_y_con_solo_rng():
    for s in range(50):
        a, b = random.Random(s), random.Random(s)
        ua, ub = set(), set()
        for m in range(1, 91):
            ra, rb = INC.sortear(m, a, ua), INC.sortear(m, b, ub)
            assert (ra is None) == (rb is None)
            if ra:
                assert ra['id'] == rb['id'] and ra['texto'] == rb['texto']
                assert ra['efectos'] and 1 <= len(ra['efectos']) <= 3
    # con el sorteo forzado: nunca repite y al agotarse devuelve None
    viejo = INC.P_MINUTO
    INC.P_MINUTO = 1.0
    try:
        rng = random.Random(4)
        usados = set()
        vistos = []
        for _ in range(100):
            r = INC.sortear(50, rng, usados)
            if r is None:
                break
            vistos.append(r['id'])
        assert len(vistos) == len(set(vistos)) and len(vistos) > 0
    finally:
        INC.P_MINUTO = viejo


def test_incidentes_frecuencia_en_1000_partidos():
    total = 0
    distintos = set()
    for s in range(1000):
        rng = random.Random(s)
        usados = set()
        ids = []
        for m in range(1, 91):
            r = INC.sortear(m, rng, usados)
            if r:
                assert r['id'] not in ids
                ids.append(r['id'])
                distintos.add(r['id'])
                assert r['efectos']
        total += len(ids)
    promedio = total / 1000
    assert 1.0 <= promedio <= 2.0, promedio
    assert len(distintos) >= 30, len(distintos)


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fail = 0
    for t in TESTS:
        try:
            t()
        except Exception as ex:
            fail += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    if fail:
        sys.exit(1)
