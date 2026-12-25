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
    for t in MO.PRIMER_DIA:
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
        assert 1 <= len(esc.actos) <= 4
    assert tipos == set(MO.TIPOS)


def test_el_catalogo_y_las_escenas_cuadran():
    """Todo lo que momentos.py puede elegir existe, no sobra ninguna escena y hay al menos dos maneras de contar cada cosa."""
    posibles = set(MO.CELEBRACIONES)
    for t in MO.PRIMER_DIA:
        ops = MO.escenas_posibles({'tipo': 'inicio', 'talla': t})
        assert len(ops) >= 2
        posibles |= {n for o in ops for n in o}
    for h in MS.FUNDACIONES:
        posibles |= {n for o in MO.escenas_posibles({'tipo': 'fundacion', 'historia': h}) for n in o}
    for tipo, ops in MO.VERSIONES.items():
        assert len(ops) >= 2 and not set(ops[0]) & set(ops[1]), tipo
        posibles |= {n for o in ops for n in o}
    assert len(MO.CELEBRACIONES) >= 10
    assert posibles == set(MS.ESCENAS), posibles ^ set(MS.ESCENAS)


def test_los_titulos_no_se_repiten_hasta_agotar():
    e = _limpia()
    vistas = []
    for i in range(6):
        e['temporada'] = i + 1
        MO.titulo(e, 'liga')
        m = MO.lista(e)[0]
        assert 2 <= len(m['escenas']) <= 3 and len(set(m['escenas'])) == len(m['escenas'])
        vistas.append(m['escenas'])
    for parte in range(3):
        fila = [v[parte] for v in vistas]
        assert all(a != b for a, b in zip(fila, fila[1:])), fila
    abren = [v[0] for v in vistas]
    assert len(set(abren)) >= 5, abren                      # seis títulos seguidos: casi todos abren distinto
    e = _limpia()
    por_copa = {}
    for cod in ('liga', 'copa_nacional', 'champions'):
        MO.titulo(e, cod)
        por_copa[cod] = MO.lista(e)[0]['escenas']
    todas = [n for v in por_copa.values() for n in v]
    assert len(set(todas)) == len(todas), por_copa          # tres copas el mismo año, ninguna fiesta repetida


def test_las_otras_versiones_se_turnan():
    e = _limpia()
    salen = []
    for i in range(4):
        e['temporada'] = i + 1
        MO.descenso(e, i + 1)
        salen.append(tuple(MO.lista(e)[0]['escenas']))
    assert salen[0] != salen[1] and salen[1] != salen[2] and set(salen) == set(MO.VERSIONES['descenso'])


def test_cada_carrera_empieza_distinto():
    salen = set()
    for _ in range(40):
        e = _limpia()
        MO.inicio(e)
        salen.add(tuple(MO.lista(e)[0]['escenas']))
    assert len(salen) == 2, salen


def test_el_numero_de_la_camiseta():
    """El que se ve en la camiseta es el que lleva puesto, aunque la ficha se haya guardado sin número."""
    e = _limpia()
    j = e['mi_equipo'].jugadores[5]
    puesto, j.dorsal = getattr(j, 'dorsal', 0), 0
    m = {'id': 1, 'tipo': 'fichaje', 'club': e['mi_equipo'].nombre, 'jugador': MO._ficha(j), 'de': 'Otro', 'monto': 9}
    assert 1 <= int(MS.Escena(e, m).dorsal) <= 99
    j.dorsal = puesto


def test_sobrevive_guardar_y_cargar():
    e = _limpia()
    MO.titulo(e, 'liga')
    antes = MO.lista(e)[0]['escenas']
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
    assert MO.escenas_de(MO.lista(e)[0]) == antes
    e['temporada'] = 2
    MO.titulo(e, 'liga')
    assert not set(MO.lista(e)[0]['escenas']) & set(antes)  # la memoria también viaja


def test_partidas_viejas():
    """Los momentos guardados antes no traen escenas ni memoria: se cuentan igual, y siempre de la misma manera."""
    e = _limpia()
    _todos(e)
    libro = e['datos_carrera']['momentos']
    libro.pop('usadas')
    for m in libro['lista']:
        m.pop('escenas')
        for k in ('talla', 'primero', 'codigo') if m['tipo'] == 'titulo' else ():
            m.pop(k, None)
        esc = MS.Escena(e, m)
        assert esc.actos and esc.escenas == MS.Escena(e, m).escenas, m['tipo']
        MS.pintar(T.screen, esc, 0, 900)
    libro['lista'][0]['escenas'] = ['una_que_ya_no_existe']
    assert MS.Escena(e, libro['lista'][0]).actos
    e['temporada'] = 9
    MO.descenso(e, 9)
    assert MO.lista(e)[0]['escenas']


def test_en_vivo_de_principio_a_fin():
    """La función completa con reloj de verdad simulado: cortina, escenas encadenadas solas y la última esperando."""
    e = _limpia()
    e['animaciones'] = True
    MO.anotar(e, 'inicio', 'x', e['mi_equipo'].jugadores[5], talla='humilde', media=60, caja=10 ** 6, division=2)
    e['current_screen'] = 'momento_screen'
    T.NAV.reiniciar()
    real, reloj, gritos = pygame.time.get_ticks, [1000], []
    gol, MS.sonidos.gol = MS.sonidos.gol, lambda *a, **k: gritos.append(reloj[0])
    pygame.time.get_ticks = lambda: reloj[0]
    try:
        actos = []
        for _ in range(3000):
            reloj[0] += 17
            assert T.cuadro(e) is None
            f = MS._v['f']
            if not actos or actos[-1] != f.acto:
                actos.append(f.acto)
        assert actos == [0, 1, 2], actos
        assert T.cuadro(e, [T.tecla(pygame.K_RETURN)]) == 'league_screen'
    finally:
        pygame.time.get_ticks, MS.sonidos.gol = real, gol


def test_dos_temporadas_simuladas():
    """Los avisos de siempre (títulos, ascenso, descenso, fichajes) durante dos años no se estorban."""
    e = _limpia()
    js = sorted(e['mi_equipo'].jugadores, key=lambda j: -j.overall)
    for i in (1, 2):
        e['temporada'] = i
        MO.fichaje(e, js[i - 1])
        for cod in ('liga', 'copa_nacional'):
            MO.titulo(e, cod)
        MO.descenso(e, i)
    ms = MO.lista(e)
    assert len(ms) == 8 and all(m['escenas'] for m in ms) and len(e['datos_carrera']['momentos']['cola']) <= MO.MAX_COLA
    for a, b in zip(ms[:4], ms[4:]):
        assert a['tipo'] == b['tipo'] and a['escenas'] != b['escenas']
    json.dumps(e['datos_carrera'])


def test_pantalla_con_teclado():
    for anim in (True, False):
        e = _limpia()
        e['animaciones'] = anim
        MO.titulo(e, 'liga')
        MO.descenso(e, 1)
        e['current_screen'] = 'momento_screen'
        T.NAV.reiniciar()
        assert T.cuadro(e) is None
        for _ in range(len(MO.pendiente(e)['escenas']) - 1):         # cada Enter pasa una escena; el último cierra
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
