# -*- coding: utf-8 -*-
"""Los grandes momentos: qué se anota, que cada escena se pinte entera, la pantalla con teclado y la galería."""
import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import pygame                                               # noqa: E402

import test_control_pantallas as T                          # noqa: E402
import test_plantilla_pestanas as TP                        # noqa: E402
from alpha_football import album, momentos as MO            # noqa: E402
from alpha_football.ui import momento_screen as MS          # noqa: E402


def _limpia():
    e = TP.nueva()
    e['datos_carrera'].pop('momentos', None)
    return e


def test_se_anota_una_vez_y_en_json():
    e = _limpia()
    MO.titulo(e, 'liga')
    MO.titulo(e, 'liga')
    assert len(MO.lista(e)) == 1 and MO.pendiente(e)['tipo'] == 'titulo'
    json.dumps(e['datos_carrera']['momentos'])
    MO.visto(e, MO.pendiente(e))
    assert MO.pendiente(e) is None and len(MO.lista(e)) == 1


def test_fichaje_solo_si_es_figura():
    e = _limpia()
    js = sorted(e['mi_equipo'].jugadores, key=lambda j: j.overall)
    MO.fichaje(e, js[0])
    assert not MO.lista(e)
    MO.fichaje(e, js[-1])
    assert MO.lista(e)[0]['tipo'] == 'fichaje'


def test_el_album_cuenta_debuts_y_cifras():
    e = _limpia()
    mi = e['mi_equipo']
    album.vincular(e)
    a = album.sincronizar(e)
    j = min(mi.jugadores, key=lambda x: x.edad)
    j.edad = 18
    ficha = next(f for f in a['jugadores'].values() if f['n'] == j.nombre_completo)
    ficha.update(como='cantera', filas={})
    album.anotar_partido(mi, [{'obj': j, 'goles': 2, 'asistencias': 0, 'nota': 8.4}], 0)
    assert [m['tipo'] for m in MO.lista(e)] == ['debut'] and MO.lista(e)[0]['goles'] == 2
    fila = f"{e['temporada']}|{mi.nombre}"
    f = album.leer_fila(ficha['filas'][fila])
    f['g'] = 24
    ficha['filas'][fila] = album._escribir_fila(f)
    album.anotar_partido(mi, [{'obj': j, 'goles': 3, 'asistencias': 0, 'nota': 9}], 0)
    assert MO.lista(e)[0]['tipo'] == 'goles' and MO.lista(e)[0]['cifra'] == 25


def test_leyenda_sin_tocar_el_album():
    e = _limpia()
    a = album.sincronizar(e)
    js = e['mi_equipo'].jugadores[:3]
    for j, pj in zip(js, (90, 70, 20)):
        ficha = next(f for f in a['jugadores'].values() if f['n'] == j.nombre_completo)
        ficha['filas'][f"{e['temporada']}|{e['mi_equipo'].nombre}"] = album._escribir_fila({**album.leer_fila(None), 'pj': pj})
    for j in js:
        e['mi_equipo'].jugadores.remove(j)                 # ya lo reemplazó su relevo
        MO.leyenda(e, j)
    assert [m['pj'] for m in MO.lista(e)] == [70, 90]       # el de 20 partidos no es leyenda
    assert len(e['datos_carrera']['momentos']['cola']) == 1     # una despedida en escena por temporada
    assert all(f['sale'] is None for f in a['jugadores'].values())


def test_tallas():
    e = _limpia()
    liga = e['liga']
    orden = sorted(liga.equipos, key=MO._once, reverse=True)
    vistos = set()
    for eq in (orden[0], orden[-1]):
        e['mi_equipo'] = eq
        vistos.add(MO.talla(e))
    assert vistos == {'gigante', 'modesto'}, vistos
    liga.division = 2
    vistos = set()
    for eq in (orden[0], orden[-1]):
        e['mi_equipo'] = eq
        vistos.add(MO.talla(e))
    assert vistos == {'dormido', 'humilde'}, vistos


def test_primer_dia_con_noticias():
    from alpha_football import noticias as N
    vistos = set()
    for clase in MO.PRIMER_DIA:
        e = _limpia()
        e['datos_carrera'].pop('noticias', None)
        e['dt_nombre'] = "Bartolomé Rodríguez de la Santísima Trinidad"
        real, MO.talla = MO.talla, lambda _e, c=clase: c
        try:
            MO.inicio(e)
        finally:
            MO.talla = real
        ns = N.lista(e)
        assert len(ns) == 3 and ns[0]['tipo'] == 'dt_cambio' and MO.pendiente(e)['talla'] == clase
        assert not any('{' in n['titular'] + n['cuerpo'] or n['titular'].endswith('…') for n in ns), ns
        vistos.add(ns[0]['cuerpo'])
        json.dumps(ns)
    assert len(vistos) == len(MO.PRIMER_DIA)


def _todos(e):
    j = e['mi_equipo'].jugadores[5]
    for t in MS.LLEGADAS:
        MO.anotar(e, 'inicio', t, j, talla=t, media=80, caja=10 ** 7, division=1)
    for h in MS.FUNDACIONES:
        MO.anotar(e, 'fundacion', h, j, talla='humilde', media=60, caja=10 ** 6, division=2, historia=h, plaza='Un Club De Nombre Larguísimo')
    MO.titulo(e, 'liga')
    MO.titulo(e, 'copa_nacional')
    MO.titulo(e, 'ascenso')
    MO.descenso(e, 1)
    MO.anotar(e, 'fichaje', 'x', j, de='Libre', monto=0)
    MO.anotar(e, 'debut', 'x', j, goles=0, nota=0)
    MO.anotar(e, 'goles', 'x', j, cifra=300, pj=400, g=300)
    MO.anotar(e, 'partidos', 'x', j, cifra=100, pj=100, g=0)
    MO.anotar(e, 'leyenda', 'x', j, pj=90, g=1, titulos=1)
    MO.llegada(e, 'Otro', e['mi_equipo'].nombre)


def test_todas_las_escenas_se_pintan():
    e = _limpia()
    _todos(e)
    tipos = set()
    for m in MO.lista(e):
        tipos.add(m['tipo'])
        m = json.loads(json.dumps(m))
        m['jugador'] and m['jugador'].update(id=-5, apellido='Desconocido')         # ya no está en el juego
        esc = MS.Escena(e, m)
        for a, (ms, _x, _y) in enumerate(esc.actos):
            for t in (0, ms * .3, ms * .6, ms * 3):
                MS.pintar(T.screen, esc, a, t)
    assert tipos == set(MO.TIPOS) == set(MS.ACTOS)


def test_pantalla_con_teclado():
    for anim in (True, False):
        e = _limpia()
        e['animaciones'] = anim
        MO.titulo(e, 'liga')
        MO.descenso(e, 1)
        e['current_screen'] = 'momento_screen'
        T.NAV.reiniciar()
        assert T.cuadro(e) is None
        for _ in range(2):                                  # tres actos: dos Enter pasan, el tercero cierra
            assert T.cuadro(e, [T.tecla(pygame.K_RETURN)]) is None
        assert T.cuadro(e, [T.tecla(pygame.K_RETURN)]) == 'momento_screen'         # sigue el otro de la cola
        assert T.cuadro(e) is None
        assert T.cuadro(e, [T.tecla(pygame.K_ESCAPE)]) == 'league_screen'
        assert MO.pendiente(e) is None


def test_el_menu_de_la_carrera_lo_abre():
    e = _limpia()
    MO.descenso(e, 1)
    e['current_screen'] = 'league_screen'
    assert T.cuadro(e) == 'momento_screen'


def test_galeria():
    e = _limpia()
    e['current_screen'] = 'momentos_screen'
    T.NAV.reiniciar()
    assert T.cuadro(e) is None                              # vacía
    _todos(e)
    e['datos_carrera']['momentos']['cola'] = []
    T.NAV.reiniciar()
    e.pop('nav_memoria', None)
    T.cuadro(e)
    T.cuadro(e)
    assert T.cuadro(e, [T.tecla(pygame.K_RETURN)]) == 'momento_screen'
    e['current_screen'] = 'momento_screen'
    T.cuadro(e)
    assert T.cuadro(e, [T.tecla(pygame.K_ESCAPE)]) == 'momentos_screen'


if __name__ == '__main__':
    for n, f in sorted(globals().items()):
        if n.startswith('test_') and callable(f):
            f()
            print('ok', n)
