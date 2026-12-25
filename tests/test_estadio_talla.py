# -*- coding: utf-8 -*-
"""El estadio y los sitios del club se dibujan del tamaño que tiene, y cada copa internacional es la suya y cabe en la pantalla."""
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame

pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football import ciudad, momentos as MO, noticias as N
from alpha_football.paises import nombre_copa
from alpha_football.ui import figuras_tinta as F, fondos, gol_animado as GA, laminas as L, momento_screen as MS, momentos_campeon as MC
from alpha_football.ui import momentos_color as C, momentos_motor as MM, momentos_utileria as U, copas, vinetas as V
from test_momentos_escenas import momento
from test_revision_v291 import estado_carrera


def pone(e, nivel):
    ciudad.asegurar(e)['nivel']['estadio'] = nivel


def test_estan_los_tres_tamanos():
    for nombre in fondos.CON_TALLA:
        vistos = {pygame.image.tobytes(fondos.abrir(fondos.de_talla(nombre, t)), 'RGB') for t in ('', 'm', 'p')}
        assert len(vistos) == 3, nombre
        for t in ('m', 'p'):
            assert fondos.abrir(f'{nombre}_{t}').get_size() == (960, 600)
            assert C.MAPAS[f'{nombre}_{t}'], nombre
    assert fondos.de_talla('callejon', 'p') == 'callejon' and fondos.de_talla('gala', 'm') == 'gala'      # estos son de cualquiera
    assert fondos.de_talla('vestuario', 'p') == 'vestuario_p' and fondos.de_talla('oficina', '') == 'oficina'


def test_la_talla_sale_del_estadio_y_crece():
    e = estado_carrera()
    mi = e['mi_equipo']
    for nivel, talla in ((1, 'p'), (2, 'm'), (3, ''), (5, '')):
        pone(e, nivel)
        assert ciudad.talla_estadio(e, mi) == talla
        assert V.Reparto(mi, e['liga'].equipos[1], e).talla == talla
    assert ciudad.talla_estadio(None, None) == '' and ciudad.talla_estadio({}, mi) in ('', 'm', 'p')
    assert all(ciudad.talla_estadio(e, q) in ('', 'm', 'p') for q in e['liga'].equipos)


def test_cada_hilo_vuelve_a_su_estadio():
    with fondos.estadio('p'):
        with fondos.estadio('m'):
            assert fondos.talla_actual() == 'm'
        assert fondos.talla_actual() == 'p'
    assert fondos.talla_actual() == ''


def test_se_nota_en_la_noticia_y_en_el_gol():
    d = {'clubes': [{'nombre': 'Alpha'}], 'jugadores': [], 'n': 3}
    fotos = [pygame.image.tobytes(L.dibujar('estadio_lleno', dict(d, estadio=t), 384, 240, 3), 'RGB') for t in ('', 'm', 'p')]
    assert len(set(fotos)) == 3
    assert fotos[0] == pygame.image.tobytes(L.dibujar('estadio_lleno', d, 384, 240, 3), 'RGB'), "las noticias guardadas de antes no cambian"
    assert len({pygame.image.tobytes(GA._fondo(t), 'RGB') for t in ('', 'm', 'p')}) == 3


def test_los_sitios_del_club_tambien_cambian():
    c = F.Lienzo((384, 240), (.4, 0, 0, .4, 0, 0))
    for nombre in ('vestuario', 'oficina', 'sala_prensa', 'sala_trofeos', 'entrenamiento', 'calle'):
        fotos = []
        for t in ('', 'm', 'p'):
            with fondos.estadio(t):
                assert L._escenario(c, nombre), nombre
            fotos.append(pygame.image.tobytes(c.s, 'RGB'))
        assert len(set(fotos)) == 3, nombre
        assert len({pygame.image.tobytes(C.fondo(fondos.de_talla(nombre, t), 'dia'), 'RGB') for t in ('', 'm', 'p')}) == 3, nombre


def test_la_charla_y_la_final_usan_lo_del_club():
    from alpha_football.ui import charla_screen as CS
    e = estado_carrera()
    vistos = set()
    for nivel, talla in ((1, 'p'), (2, 'm'), (5, '')):
        pone(e, nivel)
        d = CS.abrir(e, 'previa', e['mi_equipo'].jugadores[:11], None)
        assert d['talla'] == talla
        vistos.add(pygame.image.tobytes(CS._vestuario(d['talla']), 'RGB'))
    assert len(vistos) == 3
    pone(e, 1)                                                  # la final se gana en campo neutral, pero la oficina sigue siendo la tuya
    m = {'id': 1, 'tipo': 'titulo', 'codigo': 'champions', 'club': e['mi_equipo'].nombre, 'nombre': "Champions", 'temporada': 1}
    from alpha_football.ui import momento_screen as MS
    x = next(c for c in vars(MS).values() if isinstance(c, type) and c.__module__ == MS.__name__)(e, m)
    assert (x.talla, x.talla_casa) == ('', 'p')


def test_la_final_es_neutral():
    e = estado_carrera()
    pone(e, 1)
    e['match_mode'] = 'copa'
    for p, neutral in (({'fase': 'Final'}, True), ({'fase': 'Semifinal'}, False), ({}, False)):
        e['partido_copa_dict'] = p
        assert V.cancha_neutral(e) is neutral
        assert V.Reparto(e['mi_equipo'], e['liga'].equipos[1], e).talla == ('' if neutral else 'p')
    e['match_mode'], e['partido_copa_dict'] = 'liga', {'fase': 'Final'}
    assert not V.cancha_neutral(e)
    for k in ('torneo_libre', 'reto_partido'):
        for neutral in (True, False):
            assert V.cancha_neutral({k: {'t': {'reglas': {'neutral': neutral}}}}) is neutral


def test_la_noticia_sabe_que_copa_es():
    e = estado_carrera()
    pone(e, 1)
    mi = e['mi_equipo']
    for cual in ('champions', 'libertadores', 'intercontinental'):
        n = N.publicar(e, 'logro', f"¡{mi.nombre} gana la {nombre_copa(cual)}!", "x", equipos=[mi])
        assert n['lamina_datos'].get('copa') == cual and not n['lamina_datos'].get('estadio')
    n = N.publicar(e, 'resultado', "Prueba 2-1", "x", equipos=[mi])
    assert n['lamina_datos']['copa'] == f"liga:{e['liga'].tipo}" and n['lamina_datos']['estadio'] == 'p'       # la de su liga
    d = {'clubes': [{'nombre': 'Alpha'}], 'jugadores': [], 'n': 3}
    assert len({pygame.image.tobytes(L.dibujar('copa_arriba', dict(d, copa=c), 384, 240, 3), 'RGB') for c in (None, 'champions', 'libertadores', 'intercontinental')}) == 4
    assert getattr(F._trofeo, 'cual', None) is None


def test_la_copa_es_la_suya_y_no_se_sale():
    assert copas.de_quien('libertadores') is not copas.de_quien('champions')
    e = estado_carrera()
    mi, tops = e['mi_equipo'], []
    pone(e, 1)
    j = max((x for x in mi.jugadores if x.posicion != 'POR'), key=lambda x: x.overall)
    real = U.copa

    def copa(c, codigo, x, y, s=1.0, giro=0, brillo=1.0):
        px, py = c.m(x, y - U.alto_copa(codigo) * s)
        if 0 < px < MS.W:
            tops.append(py)
    U.copa = copa
    try:
        for codigo in ('champions', 'libertadores', 'liga'):
            m = momento('podio', j, mi.nombre, codigo=codigo, talla=MO.talla(e), nombre='Prueba')
            E = MS.Escena(e, m)
            assert E.talla == ('p' if codigo == 'liga' else ''), "las internacionales se ganan en campo neutral"
            E.va, E.ultimo = 0, True
            for nombre, (f, ms, *_r) in MC.ESCENAS.items():
                fuera = 0
                for t in range(0, int(ms), 100):
                    tops.clear()
                    f(E, MM.Toma(None, E, t), t)
                    fuera += bool(tops) and min(tops) < 0
                assert fuera <= 1, f"{nombre} corta la copa {codigo} en {fuera} momentos"
    finally:
        U.copa = real


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f()
            print('OK', nombre)
