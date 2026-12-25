# -*- coding: utf-8 -*-
"""Comparar dos jugadores, salto rápido (Ctrl+K) y las explicaciones al quedarse quieto."""
import sys, os, time, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_control_pantallas as C
import pygame

from alpha_football import mando, negociacion as N, market
from alpha_football.ui import comparar, salto_rapido as SR, explicaciones as EXP, navegacion as NAV, capas
from alpha_football.ui import ficha_jugador as FJ, plantilla_screen as P, team_screen as T

K = pygame


def nueva(pantalla='plantilla_screen', **extra):
    e = C.carrera(plantilla_tab='jugadores', **extra)
    market.ACTIVE_ESTADO = e
    comparar.cerrar(e); SR.cerrar(e)
    return C.abrir(pantalla, e)


def cuadro(e, eventos=()):
    """El cuadro de main.py con las ventanas de encima."""
    nombre = e['current_screen']
    ev = NAV.procesar(e, list(eventos), nombre)
    ev = capas.filtrar(e, ev)
    C.juego._cached_frame_events = ev
    NAV.empezar()
    destino = C.PANTALLAS[e['current_screen']](C.screen, e) if e['current_screen'] == nombre else None
    capas.dibujar(C.screen, e)
    NAV.terminar(C.screen, e, e['current_screen'])
    return destino


def pulsa(e, k, uni='', mod=0):
    return cuadro(e, [K.event.Event(K.KEYDOWN, key=k, mod=mod, unicode=uni, scancode=0)])


def clic(e, pos):
    return cuadro(e, [K.event.Event(K.MOUSEBUTTONDOWN, button=1, pos=tuple(pos))])


def test_comparar_desde_plantilla():
    e = nueva(); cuadro(e)
    clic(e, P.R_COMPARAR.center)
    v = e['comparar']
    assert v['b'] is None and v['a'] in e['mi_equipo'].jugadores
    assert v['a'] not in [j for j, _c in comparar.candidatos(e)]
    cuadro(e)
    clic(e, comparar.rect_candidato(0).center)
    assert e['comparar']['b'] is not None
    cuadro(e)
    assert pulsa(e, K.K_ESCAPE) is None and e.get('comparar') is None and e['current_screen'] == 'plantilla_screen'


def test_direccion_ficha_completa_y_comparar():
    e = nueva('team_screen'); cuadro(e)
    pulsa(e, K.K_v)                                     # sin elegir a nadie: el del cursor
    assert e.get('team_ficha') in e['mi_equipo'].jugadores
    cuadro(e)
    pulsa(e, K.K_x)                                     # comparar encima de la ficha
    assert e['comparar']['a'] is e['team_ficha']
    pulsa(e, K.K_ESCAPE)
    assert e.get('comparar') is None and e.get('team_ficha') is not None
    assert pulsa(e, K.K_ESCAPE) is None and e.get('team_ficha') is None
    alin = e['alineacion_activa']
    antes = list(alin.titulares)
    clic(e, T.rect_titular(alin.formacion, 0).center)   # el arquero tampoco se queda sin botones
    cuadro(e)
    clic(e, T.R_VER_FICHA.center)
    assert e['team_ficha'] is e['mi_equipo'].jugadores[alin.titulares[0]]
    cuadro(e)
    clic(e, T.rect_titular(alin.formacion, 5).center)   # la ficha tapa la cancha: no hay cambios por debajo
    assert alin.titulares == antes
    e.pop('team_ficha', None); cuadro(e)
    clic(e, T.R_COMPARAR.center)
    assert e['comparar']['a'] is e['mi_equipo'].jugadores[alin.titulares[0]]
    clic(e, comparar.rect_candidato(1).center)
    assert e['comparar']['b'] in e['mi_equipo'].jugadores
    cuadro(e); comparar.cerrar(e)


def test_comparar_desde_la_ficha_con_x_y_boton():
    e = nueva(plantilla_ficha=True); cuadro(e)
    pulsa(e, K.K_x)
    assert e.get('comparar') and e.get('plantilla_ficha')
    pulsa(e, K.K_ESCAPE)
    assert e.get('comparar') is None and e.get('plantilla_ficha'), 'Esc cierra solo la ventana de arriba'
    cuadro(e)
    clic(e, FJ.R_COMPARAR.center)
    assert e.get('comparar')
    pulsa(e, K.K_ESCAPE)
    del e['plantilla_ficha']
    e['plantilla_tab'] = 'prestamos'
    cuadro(e)
    cuadro(e)
    pulsa(e, K.K_x)
    assert e.get('comparar') is None, 'sin ficha abierta, X no hace nada'


def test_comparar_con_favoritos():
    e = nueva()
    ajeno = N.pool_buscador(e)[0][0]
    N.alternar_favorito(e, ajeno)
    comparar.abrir(e, e['mi_equipo'].jugadores[0])
    e['comparar']['origen'] = 'favoritos'
    assert [j for j, _c in comparar.candidatos(e)] == [ajeno]
    cuadro(e)
    clic(e, comparar.rect_candidato(0).center)
    assert e['comparar']['b'] is ajeno and comparar.remate(e['comparar']['a'], ajeno)


def test_salto_busca_sin_tildes_y_con_errores():
    e = nueva()
    indice = SR.Indice(e)
    for consulta, esperado in (('plantila', "Plantilla"), ('favoritos', "Favoritos"), ('direccion', "Dirección"),
                               ('estadisticas', "Estadísticas")):
        assert indice.buscar(consulta)[0].texto == esperado, (consulta, [r.texto for r in indice.buscar(consulta)])
    j, club, _et = next(x for x in N.pool_buscador(e) if len(x[0].apellido) >= 7)
    mal = j.apellido[:3] + j.apellido[4:]
    for consulta in (j.nombre_completo, mal, j.apellido.upper()):
        assert j in [r.dato for r in indice.buscar(consulta)], consulta
    assert club.nombre in [r.texto for r in indice.buscar(club.nombre)]
    assert len(indice.buscar('a')) == 8 and indice.buscar('zzzzqqq') == []


def test_salto_rapido_con_6500_jugadores():
    e = nueva()
    indice = SR.Indice(e)
    random.seed(5)
    letras = 'abcdefghijklmnopqrstuvwxyz'
    base = [r for r in indice.entradas if r.tipo == 'jugador']
    for n in range(max(0, 6500 - len(base))):
        nombre = ''.join(random.choices(letras, k=6)).title() + ' ' + ''.join(random.choices(letras, k=8)).title()
        indice.sumar('jugador', nombre, 'Club de prueba', None)
    indice.cerrar_indice()
    peor = 0.0
    for consulta in ('gonzalez', 'rodrigez', 'mart', 'aaaa', 'santiago mrtinez'):
        for n in range(1, len(consulta) + 1):
            t = time.process_time()
            indice.buscar(consulta[:n])
            peor = max(peor, time.process_time() - t)
    print('   peor tecla: %.1f ms con %d entradas' % (peor * 1000, len(indice.entradas)))
    assert peor < 0.008


def test_ctrl_k_abre_y_lleva():
    e = nueva(); cuadro(e)
    pulsa(e, K.K_k, mod=K.KMOD_CTRL)
    assert e.get('salto') and e.get('texto_activo')
    for c in 'favoritos':
        pulsa(e, K.K_h, c)
    assert pulsa(e, K.K_RETURN) is None and e['current_screen'] == 'favoritos_screen'
    assert e.get('salto') is None and not e.get('texto_activo')
    cuadro(e)
    pulsa(e, K.K_k, mod=K.KMOD_CTRL)
    pulsa(e, K.K_ESCAPE)
    assert e.get('salto') is None and e['current_screen'] == 'favoritos_screen'


def test_salto_a_jugador_y_club():
    e = nueva()
    j = e['mi_equipo'].jugadores[3]
    SR.abrir(e)
    SR.ir(e, next(r for r in e['salto']['indice'].entradas if r.dato is j))
    assert e['current_screen'] == 'plantilla_screen' and e['plantilla_ficha'] and e['mi_equipo'].jugadores[e['plantilla_sel']] is j
    otro, club, _et = N.pool_buscador(e)[5]
    for pantalla, dato, tipo in (('buscador_screen', otro, 'jugador'), ('team_screen', club, 'club')):
        SR.abrir(e)
        SR.ir(e, next(r for r in e['salto']['indice'].entradas if r.tipo == tipo and r.dato is dato))
        assert e['current_screen'] == pantalla
        e.pop('plantilla_ficha', None)
        C.abrir(pantalla, e)
        if tipo == 'jugador':
            assert e['busq_resultados'][e['busq']['sel']][0] is otro and e['ficha_mercado']
        else:
            assert e['team_equipo_objetivo'] is club


def test_donde_no_sale():
    e = nueva()
    for pantalla in ('menu', 'match_screen', 'prepartido_screen'):
        assert not SR.disponible({**e, 'current_screen': pantalla}), pantalla
    e['plantilla_ficha'] = True
    cuadro(e); cuadro(e)
    assert not SR.disponible(e), 'con una ventana abierta'
    del e['plantilla_ficha']
    cuadro(e); cuadro(e)
    assert SR.disponible(e)


def test_boton_del_control():
    ev = mando.tecla(mando.BOTONES_SDL[8], 'plantilla_screen', {})
    assert ev.key == K.K_k and ev.mod & K.KMOD_CTRL


def test_explicacion_tras_quedarse_quieto():
    e = {'nav_raton': True, 'explicaciones': True}
    raton = K.mouse.get_pos
    K.mouse.get_pos = lambda: (110, 110)
    try:
        def paso(ms):
            EXP.registrar((100, 100, 40, 20), 'moral')
            return EXP.dibujar(C.screen, e, ms)
        assert paso(0) is None and paso(500) is None and paso(700) == 'moral'
        e['explicaciones'] = False
        assert paso(5000) is None
        e['explicaciones'] = True
        EXP.registrar((100, 100, 40, 20), 'moral')
        NAV.modal()
        assert EXP.dibujar(C.screen, e, 9000) is None, 'lo tapado por una ventana no se explica'
    finally:
        K.mouse.get_pos = raton


def test_las_pantallas_registran():
    vistas = {}
    original = EXP.registrar
    for nombre, extra in (('plantilla_screen', {}), ('team_screen', {'team_sel': ('campo', 3)})):
        e = nueva(nombre, **extra)
        claves = vistas.setdefault(nombre, set())
        EXP.registrar = lambda r, c: claves.add(c)
        try:
            C.cuadro(e)
        finally:
            EXP.registrar = original
    assert {'media', 'potencial', 'moral', 'forma', 'energia', 'puesto'} <= vistas['plantilla_screen'], vistas
    assert {'media', 'potencial', 'moral', 'forma', 'energia', 'puesto', 'rasgo'} <= vistas['team_screen'], vistas


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f()
            print('ok', n)
