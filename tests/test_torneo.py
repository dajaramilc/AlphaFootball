"""Ligas, copas e Intercontinental: el cuadro, la forma y las flechas, los trofeos y que cada estado se dibuje sin errores
ni letra por debajo de 14 px."""
import sys, os, random, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logging
import pygame
from test_competiciones_v380 import screen, estado_carrera    # noqa: E402  (deja los slots reales a salvo)
from alpha_football import competiciones as CP, paises
from alpha_football.models import Partido
from alpha_football.ui import copa_screen as S, cuadro_copa, league_screen as L, manga as M, otras_ligas_screen as O, torneo as T, trofeos

errores = []


class _Oido(logging.Handler):
    def emit(self, r):
        errores.append(r.getMessage())


logging.getLogger().addHandler(_Oido(level=logging.ERROR))


def _pintar_todo(e):
    del errores[:]
    for vista in ('champions', 'libertadores'):
        for p in S.PESTANAS:
            pygame.event.clear()
            e['copa_vista'], e['copa_pestana'] = vista, p
            assert S.render(screen, e) is None
    for copas, clave, valores in ((True, 'otras_ligas_copa_sel', O.COPAS_OTRAS), (False, 'otras_ligas_sel', range(0, 24, 5))):
        for v in valores:
            pygame.event.clear()
            e['otras_ligas_copas'], e[clave] = copas, v
            assert O.render(screen, e) is None
    L._render_tabla_liga(screen, e, e['liga'], e['mi_equipo'])
    L._render_tabla_copa(screen, e)
    assert not errores, errores[:3]


def _copa_jugada(tipo='champions', hasta=99, semilla=3):
    e = estado_carrera('premier')
    CP.iniciar_temporada(e, random.Random(semilla))
    CP._avanzar_copa(e, CP.copa(e, tipo), random.Random(semilla), hasta, True)
    return e, CP.copa(e, tipo)


def test_todos_los_estados():
    e = estado_carrera('premier')
    _pintar_todo(e)                                                    # sin copas o recién sorteadas
    for hasta in (6, 14, 99):
        e, c = _copa_jugada(hasta=hasta)
        CP._avanzar_copa(e, CP.copa(e, 'libertadores'), random.Random(1), hasta, True)
        _pintar_todo(e)
    assert c['campeon']
    print("  test_todos_los_estados: OK")


def test_intercontinental_estados():
    e, _ = _copa_jugada()
    a, b = e['mi_equipo'].nombre, e['liga'].equipos[-1].nombre
    base = {'anio': 2090, 'fecha': None, 'local': a, 'visitante': b, 'jugado': False, 'historial': []}
    hist = [{'anio': 2090 - i, 'campeon': a, 'finalista': b, 'marcador': f"{a} 2-2 {b} (4-5 en penales)"} for i in range(12)]
    for cambio in ({}, {'jugado': True, 'gl': 2, 'gv': 2, 'penales': {'a': 5, 'b': 4}, 'campeon': a, 'historial': hist},
                   {'visitante': 'Club Que Ya No Existe'}):
        e['datos_carrera']['intercontinental'] = {**base, **cambio}
        _pintar_todo(e)
    assert O._resumen_final(hist[0]) == f"2-2 y 5-4 en penales a {b}"
    assert O._resumen_final({'marcador': f"{a} 0-3 {b}", 'finalista': a}) == f"3-0 a {a}"
    print("  test_intercontinental_estados: OK")


def test_cuadro():
    """Cada llave sale una sola vez, y el que gana está entre los dos de la llave a la que lleva su línea."""
    for tipo in ('champions', 'libertadores'):
        e, c = _copa_jugada(tipo)
        filas = cuadro_copa.orden(tipo)
        for et, fila in filas.items():
            de_etapa = [ll for ll in c['llaves'] if ll['fase'] == et]
            assert sorted(fila) == list(range(len(de_etapa))), (tipo, et, fila)
            for i in fila:
                for previa, k in cuadro_copa.alimentan(tipo, et, i):
                    gana = [ll for ll in c['llaves'] if ll['fase'] == previa][k]['ganador']
                    assert gana in (de_etapa[i]['a'], de_etapa[i]['b']), (tipo, et, i, gana)
        assert cuadro_copa.en_carrera(c) == [c['campeon']]
    print("  test_cuadro: OK")


def test_tabla_forma_y_flechas():
    e = estado_carrera('premier')
    liga = e['liga']
    a, resto = liga.equipos[5], liga.equipos[6:]
    liga.calendario = []
    for j, (gl, gv) in ((1, (0, 1)), (2, (3, 0))):                    # pierde la primera y golea en la segunda
        liga.calendario.append(Partido(a.id, resto[j].id, j, gl, gv, jugado=True))
    a.pj, a.pg, a.pp, a.gf, a.gc, a.puntos = 2, 1, 1, 3, 1, 3
    filas = {f['nombre']: f for f in T.filas_liga(e, liga)}
    assert filas[a.nombre]['forma'] == 'PG' and filas[a.nombre]['cambio'] > 0
    assert sorted(f['n'] for f in filas.values()) == list(range(1, len(liga.equipos) + 1))
    assert sum(f['mio'] for f in filas.values()) == 1
    print("  test_tabla_forma_y_flechas: OK")


def test_trofeos():
    assert len({pygame.image.tobytes(trofeos.imagen(t, 120), 'RGBA') for t in trofeos.TROFEOS}) == 4
    print("  test_trofeos: OK")


def test_nada_por_debajo_de_14():
    """También con nombres larguísimos de liga y copa."""
    e, _ = _copa_jugada(hasta=16)
    vistos, original, ov = set(), M.fuente, paises._overrides
    M.fuente = lambda px, *a, **k: (vistos.add(px), original(px, *a, **k))[1]
    largo = "Superliga Interplanetaria del Balón Eterno"
    paises._overrides = lambda clave='ligas': {t: largo for t in ('champions', 'libertadores', 'intercontinental')} if clave == 'copas' \
        else {'premier': {'nombre': largo}} if clave == 'ligas' else {}
    M._CABE.clear()
    T._LIENZOS.clear()
    try:
        _pintar_todo(e)
    finally:
        M.fuente, paises._overrides = original, ov
    print("   letras:", sorted(vistos)[:4])
    assert min(vistos) >= 14, sorted(vistos)
    print("  test_nada_por_debajo_de_14: OK")


def test_cuadros_por_segundo():
    e, _ = _copa_jugada(hasta=16)
    for poner in ({'otras_ligas_copas': False, 'otras_ligas_sel': 0}, {'otras_ligas_copas': True, 'otras_ligas_copa_sel': 'champions'}):
        e.update(poner)
        O.render(screen, e)
        t = time.perf_counter()
        for _k in range(30):
            pygame.event.clear()
            O.render(screen, e)
        ms = (time.perf_counter() - t) / 30 * 1000
        print(f"   {ms:.1f} ms por cuadro")
        assert ms < 16
    print("  test_cuadros_por_segundo: OK")


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f) and f.__module__ == '__main__':
            f()
    print("TODO OK")
