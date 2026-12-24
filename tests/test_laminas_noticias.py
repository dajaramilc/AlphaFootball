# -*- coding: utf-8 -*-
"""Láminas de tinta de las noticias (cantidad, la menos usada, club y jugador) y páginas de manga entre temporadas."""
import json
import os
import sys
import threading
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import noticias as N
from alpha_football.ui import laminas as L, pantalla_carga as PC, paginas_temporada as PT
from test_revision_v291 import estado_carrera


def tecla(k):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=''))


def liga_jugada(e):
    """Juega la liga entera: tu primer partido es un 5-0 y el resto queda 1-0 para el local."""
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    lg, mi = e['liga'], e['mi_equipo']
    lg.calendario = []
    inicializar_calendario_liga(lg)
    por_id, mio = {q.id: q for q in lg.equipos}, False
    for p in lg.calendario:
        p.goles_local, p.goles_visitante, p.jugado = 1, 0, True
        if not mio and mi.id in (p.local_id, p.visitante_id):
            mio = True
            p.goles_local, p.goles_visitante = (5, 0) if p.local_id == mi.id else (0, 5)
        a, b = por_id[p.local_id], por_id[p.visitante_id]
        a.pj += 1; b.pj += 1
        a.gf += p.goles_local; a.gc += p.goles_visitante; b.gf += p.goles_visitante; b.gc += p.goles_local
        (a if p.goles_local > p.goles_visitante else b).puntos += 3
    mi.jugadores[7].goles_liga = 44
    return mi.jugadores[7]


def test_hay_suficientes_y_todas_se_dibujan():
    cuenta = {c: len(N.LAMINAS.get(c, ())) + len(N._archivos(c)) for c in N.COLOR}
    assert len(N.LAMINAS['resultado']) >= 10 and len(N.LAMINAS['logro']) >= 8, cuenta
    assert all(v >= 5 for v in cuenta.values()), cuenta
    e = estado_carrera()
    n = N.publicar(e, 'resultado', "Prueba 2-1", "x", equipos=e['liga'].equipos[:2])
    for nombre in {x for v in N.LAMINAS.values() for x in v}:
        assert nombre in L.ESCENAS, nombre
        for w, h in ((384, 240), (118, 88), (407, 100)):
            s = L.dibujar(nombre, n['lamina_datos'], w, h, 3)
            assert s.get_size() == (w, h), nombre
            assert len({tuple(s.get_at((x, y))) for x in range(4, w, 9) for y in range(4, h, 9)}) > 1, f"{nombre} vacía"


def test_sale_la_menos_usada_y_se_guarda():
    e = estado_carrera(); eq = e['liga'].equipos
    total = len(N.LAMINAS['resultado']) + len(N._archivos('resultado'))
    pub = lambda i: N.publicar(e, 'resultado', f"Fecha {i}: 2-1", "Ganó", equipos=[eq[i % 5], eq[6]])['lamina']
    primera = [pub(i) for i in range(total)]
    assert len(set(primera)) == total                       # ninguna se repite hasta que salieron todas
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))      # guardar y cargar
    assert [pub(i) for i in range(total)] == primera        # y vuelven en el mismo orden: la más vieja primero
    e['datos_carrera']['laminas_uso'] = 'dañado'
    assert pub(1)


def test_usa_el_club_y_el_jugador_de_la_noticia():
    e = estado_carrera(); a, b = e['liga'].equipos[3], e['liga'].equipos[5]; j = b.jugadores[6]
    n = N.publicar(e, 'resultado', f"{a.nombre} 0-3 {b.nombre}", "x", equipos=[a, b], jugadores=[j])
    d = n['lamina_datos']
    assert {c['nombre'] for c in d['clubes']} == {a.nombre, b.nombre}
    assert j.id in [x['id'] for x in d['jugadores']], d['jugadores']
    otro = dict(d, clubes=[dict(d['clubes'][0], principal=(1, 200, 3))] + d['clubes'][1:])
    uno, dos = (pygame.image.tobytes(L.dibujar('gol', x, 384, 240, 1), 'RGB') for x in (d, otro))
    assert uno != dos                                       # la camiseta sale con el color del club


def test_noticia_vieja_conserva_su_archivo():
    vieja = {'id': 4, 'categoria': 'resultado', 'tipo': 'resultado'}
    assert L.foto(vieja, 300, 200) is None and N.imagen(vieja) == N.imagen(dict(vieja))


def test_paginas_con_datos_reales():
    e = estado_carrera(); goleador = liga_jugada(e); d = PT.resumen(e)
    assert d['campeon']['nombre'] == max(e['liga'].equipos, key=lambda q: (q.puntos, q.gf - q.gc, q.gf)).nombre
    assert (d['partido']['gf'], d['partido']['gc']) == (5, 0)
    assert d['goleador']['nombre'] == goleador.nombre_completo and d['goleador']['goles'] == 44
    m = PT.movimientos({'ascendidos': [{'nombre': 'Sube FC'}], 'descendidos': [{'nombre': 'Baja FC'}], 'user_descendio': True})
    assert m == {'suben': ['Sube FC'], 'bajan': ['Baja FC'], 'yo': 'baja'}
    for mov in (None, m, PT.movimientos({})):
        for nombre in PT.PAGINAS:
            assert PT.CREAR[nombre](dict(d, movimientos=mov))
    for falta in ('partido', 'goleador'):
        assert PT.CREAR[falta](dict(d, **{falta: None}))


def test_reloj_y_pulsaciones():
    p = PC.Paso(5, 3000)
    assert not p.avanzar(2999, [], True) and p.i == 0
    p.avanzar(3000, [], False); assert p.i == 1
    p.avanzar(3100, ['pasar'], False); assert p.i == 2
    assert not p.avanzar(3200, ['saltar'], False) and p.i == 4       # Esc: a la última, que espera a la carga
    assert not p.avanzar(99000, [], False)
    assert p.avanzar(99001, [], True)
    p = PC.Paso(5, 3000)
    assert p.avanzar(10, ['saltar'], True)                           # con la carga lista, Esc sigue de una


def test_la_carga_corre_detras_y_no_se_pierde_nada():
    e = estado_carrera(); liga_jugada(e); d = PT.resumen(e); hecho, cuadros = [], [0]
    dibujar = PT.dibujar

    def contar(*a):
        cuadros[0] += 1
        return dibujar(*a)

    def tarea():
        assert threading.current_thread() is not threading.main_thread()
        PC.mostrar("Nueva temporada", "Contando balones", .5)
        PC.anotar_movimientos({'ascendidos': [{'nombre': 'Sube FC'}]})
        time.sleep(.5)
        PC.cerrar(3.0)
        hecho.append(1)
    PT.dibujar = contar
    try:
        pygame.event.clear(); tecla(pygame.K_ESCAPE)
        PC.con_paginas(tarea, e, d)
        assert hecho and cuadros[0] > 5 and d['movimientos']['suben'] == ['Sube FC']
        pygame.event.clear(); pygame.event.post(pygame.event.Event(pygame.QUIT))
        PC.con_paginas(tarea, e, d)                                  # cerrar la ventana: termina el cierre y la orden sigue ahí
        assert len(hecho) == 2 and any(ev.type == pygame.QUIT for ev in pygame.event.get())
        tecla(pygame.K_ESCAPE)
        try:
            PC.con_paginas(lambda: 1 / 0, e, d)
            raise AssertionError("el fallo del cierre se perdió")
        except ZeroDivisionError:
            pass
    finally:
        PT.dibujar = dibujar
    assert PC._hilo is None


if __name__ == '__main__':
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_')]
    fallos = 0
    for f in pruebas:
        try:
            f(); print(f"  {f.__name__}: OK")
        except Exception as ex:
            import traceback; traceback.print_exc()
            fallos += 1; print(f"  {f.__name__}: FAIL - {ex}")
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallos else 0)
