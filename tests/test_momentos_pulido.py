# -*- coding: utf-8 -*-
"""El cambio del debut sale del partido de verdad, el tablero dice esos números, la camiseta de la leyenda no cambia de plano y el técnico
del club dormido espera de pie."""
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import test_control_pantallas as T                          # noqa: E402
import test_plantilla_pestanas as TP                        # noqa: E402
from alpha_football import album, identidad, momentos as MO  # noqa: E402
from alpha_football.engine import evento_cambio             # noqa: E402
from alpha_football.ui import momento_screen as MS, momentos_carrera as MC, momentos_motor as MM, momentos_utileria as U  # noqa: E402


def _limpia():
    e = TP.nueva()
    e['datos_carrera'].pop('momentos', None)
    return e


def _debuta(e, eventos):
    """Un canterano juega su primer partido; devuelve (él, el momento anotado)."""
    mi = e['mi_equipo']
    album.vincular(e)
    a = album.sincronizar(e)
    j = min((x for x in mi.jugadores if x.posicion != 'POR'), key=lambda x: x.edad)
    j.edad = 18
    next(f for f in a['jugadores'].values() if f['n'] == j.nombre_completo).update(como='cantera', filas={})
    e['sim_eventos_procesados'] = eventos(mi, j)
    album.anotar_partido(mi, [{'obj': j, 'goles': 0, 'asistencias': 0, 'nota': 7.1}], 0)
    return j, MO.lista(e)[0]


def _escena(e, n, m):
    esc = MS.Escena(e, m)
    esc.escenas, esc.actos = [n], ((MS.ESCENAS[n][1], MS.ESCENAS[n][0], n),)
    return esc


def _tableros(e, m) -> list:
    """Los (entra, sale) que se ven en el tablero durante la escena."""
    vistos, real = [], U.tablero
    U.tablero = lambda c, x, y, n, s=1.0, sale=None: (vistos.append((n, sale)), real(c, x, y, n, s, sale))
    try:
        esc = _escena(e, 'deb_tablero', m)
        for t in range(0, 5600, 400):
            MS.pintar(T.screen, esc, 0, t)
    finally:
        U.tablero = real
    return vistos


def test_el_cambio_sale_del_partido():
    e = _limpia()
    otros = [x for x in e['mi_equipo'].jugadores if x.posicion != 'POR']
    def eventos(mi, j):  # noqa: E306
        a, b, c = [x for x in otros if x is not j][:3]
        return [{'tipo': 'gol', 'minuto': 9, 'jugador': a}, evento_cambio(60, 'l', mi, b, c), evento_cambio(71, 'l', mi, a, j, ya_fuera=True)]
    j, m = _debuta(e, eventos)
    a = next(x for x in otros if x is not j)
    assert m['tipo'] == 'debut' and m['minuto'] == 71 and m['sale']['id'] == a.id and m['sale']['dorsal'] == a.dorsal > 0, m
    json.dumps(m)
    assert set(_tableros(e, m)) == {(j.dorsal, a.dorsal)}
    identidad.poner_dorsal(e['mi_equipo'], j, 77)           # le cambiaron el número en la plantilla
    assert set(_tableros(e, m)) == {(77, a.dorsal)}
    e['mi_equipo'].jugadores.remove(a)                      # y al otro lo vendieron: queda su ficha
    assert set(_tableros(e, m)) == {(77, m['sale']['dorsal'])}


def test_titular_y_partida_vieja_sin_tablero():
    e = _limpia()
    _j, m = _debuta(e, lambda mi, j: [])
    assert 'sale' not in m and 'minuto' not in m
    assert _tableros(e, m) == []


def test_la_camiseta_de_la_leyenda_siempre_delante():
    """En cada cuadro la camiseta se pinta después de todos los jugadores, y mientras la levanta no se le va de las manos."""
    e = _limpia()
    j = e['mi_equipo'].jugadores[5]
    esc = _escena(e, 'ley_adios', {'id': 1, 'tipo': 'leyenda', 'club': e['mi_equipo'].nombre, 'jugador': MO._ficha(j), 'pj': 90, 'g': 3, 'titulos': 1})
    orden, muneco, camiseta, puno = [], MM.Toma.muneco, MC._camiseta, MC._puno
    MM.Toma.muneco = lambda c, p, pose, x, *a, **k: (orden.append(('muñeco', p is esc.p and c.manos(p, pose, x))), muneco(c, p, pose, x, *a, **k))[1]
    MC._camiseta = lambda c, e_, x, y, s, *a, **k: (orden.append(('camiseta', x, y - 168 * s)), camiseta(c, e_, x, y, s, *a, **k))[1]
    MC._puno = lambda *a: (orden.append(('puño',)), puno(*a))[1]
    try:
        for t in range(0, 7000, 50):
            orden.clear()
            MS.pintar(T.screen, esc, 0, t)
            que = [o[0] for o in orden]
            assert que.count('camiseta') == 1 and 'muñeco' not in que[que.index('camiseta'):], (t, que)
            if t <= 1750:
                (mx, my), (_c, x, y) = next(o[1] for o in orden if o[0] == 'muñeco' and o[1]), orden[que.index('camiseta')]
                assert abs(mx - x) < 12 and abs(my - y) < 40, (t, mx, my, x, y)
                assert que[-2:] == ['puño', 'puño'], (t, que)
    finally:
        MM.Toma.muneco, MC._camiseta, MC._puno = muneco, camiseta, puno


def test_el_tecnico_del_dormido_espera_y_los_demas_entrenan_lejos():
    e = _limpia()
    j = e['mi_equipo'].jugadores[5]
    actor = MM.Toma.actor
    for v in 'ab':
        n = f'plantel_dormido_{v}'
        esc = _escena(e, n, {'id': 1, 'tipo': 'inicio', 'talla': 'dormido', 'club': e['mi_equipo'].nombre, 'jugador': MO._ficha(j), 'media': 70, 'caja': 1, 'division': 2})
        pasos = []
        MM.Toma.actor = lambda c, p, f, x, *a, **k: (pasos.append((p is esc.dt, x, a)), actor(c, p, f, x, *a, **k))[1]
        try:
            for t in range(0, 7600, 200):
                MS.pintar(T.screen, esc, 0, t)
        finally:
            MM.Toma.actor = actor
        assert len({x for dt, x, _a in pasos if dt}) == 1, n                    # no se mueve de su sitio
        assert all(a[2] < .5 for dt, _x, a in pasos if not dt), n               # los demás, a menos de la mitad de tamaño


def test_llegada_en_todas_las_tallas():
    e = _limpia()
    MO.llegada(e, 'Otro', e['mi_equipo'].nombre)
    m = MO.lista(e)[0]
    assert m['talla'] == MO.talla(e)
    for talla in (*MO.PRIMER_DIA, None):                                        # None: guardada antes, sin talla
        for n in ('lle_estadio', 'lle_carro'):
            esc = _escena(e, n, {**m, 'talla': talla})
            for t in range(0, 8000, 400):
                rastro = []
                MS.pintar(T.screen, esc, 0, t, rastro)
                assert all(q[1].left >= 0 and q[1].right <= MM.W and q[1].top >= 0 and q[1].bottom <= MM.VISIBLE + 4 for q in rastro if q[0] == 'texto'), (n, talla, t)


def test_fichaje_avion_tallas_horarios_y_estatica():
    """El avión del fichaje varía por talla (gigante vs barrio) y hora del día, soporta partidas viejas sin talla y pinta estampa quieta."""
    from alpha_football.ui import momentos_avion as AV, momentos_sonido as MSON
    e = _limpia()
    j = max((x for x in e['mi_equipo'].jugadores if x.posicion != 'POR'), key=lambda x: x.overall)
    ms = MS.ESCENAS['fich_aeropuerto'][1]
    assert 8000 <= ms <= 9000, ms
    # los sonidos de la escena existen y caen dentro de la duración
    assert MSON.SONIDOS['fich_aeropuerto']
    assert all(0 <= t_s <= ms for t_s, _n, _f in MSON.SONIDOS['fich_aeropuerto'])
    # variación de hora del día según el nombre del jugador
    luces = set()
    for nom, ap in (('Kevin', 'De Bronca'), ('Carlos', 'Vega'), ('Diego', 'Rojas'), ('Mateo', 'Peralta'), ('Lucas', 'Molina')):
        ficha = {**MO._ficha(j), 'nombre': nom, 'apellido': ap}
        m = {'id': 7, 'tipo': 'fichaje', 'club': e['mi_equipo'].nombre, 'jugador': ficha, 'de': 'Club Rival', 'monto': 50_000_000}
        luces.add(AV._momento_dia(_escena(e, 'fich_aeropuerto', m)))
    assert luces == {'dia', 'tarde', 'noche'}, luces
    # pinta en todas las tallas + None (partida vieja) y en modo sin animaciones (ms - 60)
    for talla in ('gigante', 'grande', 'modesto', 'humilde', None):
        m = {'id': 7, 'tipo': 'fichaje', 'club': e['mi_equipo'].nombre, 'jugador': MO._ficha(j), 'de': 'Club Rival', 'monto': 50_000_000}
        if talla is not None:
            m['talla'] = talla
        esc = _escena(e, 'fich_aeropuerto', m)
        for t in (0, 1480, 2300, 3200, 4200, 5200, 6020, 6700, 7800, ms - 60):
            rastro = []
            MS.pintar(T.screen, esc, 0, t, rastro)
            assert all(q[1].left >= 0 and q[1].right <= MM.W and q[1].top >= 0 and q[1].bottom <= MM.VISIBLE + 4 for q in rastro if q[0] == 'texto'), (talla, t)
        # en modo sin animaciones (ms - 60), el protagonista queda entero en pantalla
        rastro = []
        MS.pintar(T.screen, esc, 0, ms - 60, rastro)
        caras = [q[3] for q in rastro if q[0] == 'muneco' and q[1] == esc.p.clave]
        assert caras and all(r * .8 < x < MM.W - r * .8 and r * .8 < y < MM.VISIBLE - r * .5 for x, y, r in caras), (talla, caras)


if __name__ == '__main__':
    for n, f in sorted(globals().items()):
        if n.startswith('test_') and callable(f):
            f()
            print('ok', n, flush=True)
