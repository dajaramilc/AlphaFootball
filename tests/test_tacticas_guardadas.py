# -*- coding: utf-8 -*-
"""Tres tácticas guardadas: guardar, renombrar, aplicar y qué pasa cuando falta alguien."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_control_pantallas as C                     # carrera() y el cuadro de main.py
import pygame

from alpha_football import tacticas_guardadas as TG, formaciones as F
from alpha_football.save import campos_divisiones
from alpha_football.ui import tacticas_ventana as V, team_screen as T

K = pygame


def nueva():
    e = C.carrera()
    alin, mi = e['alineacion_activa'], e['mi_equipo']
    alin.titulares = F.mejor_once(mi.jugadores, alin.formacion)
    F.normalizar_convocados(alin, mi.jugadores)
    return e


def once(e):
    mi = e['mi_equipo']
    return [mi.jugadores[i] for i in e['alineacion_activa'].titulares]


def test_guardar_y_aplicar_recupera_todo():
    e = nueva()
    mi, alin = e['mi_equipo'], e['alineacion_activa']
    alin.formacion = '4-4-2'
    alin.titulares = F.mejor_once(mi.jugadores, '4-4-2')
    mi.estilo_dt, mi.mentalidad = 'choloismo', 'defensiva'
    mi.cobra_libres = once(e)[5].id
    antes = [j.id for j in once(e)]
    TG.guardar(e, 0)
    alin.formacion = '4-3-3'
    alin.titulares = F.mejor_once(mi.jugadores, '4-3-3')
    mi.estilo_dt, mi.mentalidad, mi.cobra_libres = 'kloppismo', 'ofensiva', 0
    assert TG.aplicar(e, 0) == []
    assert (alin.formacion, mi.estilo_dt, mi.mentalidad) == ('4-4-2', 'choloismo', 'defensiva')
    assert [j.id for j in once(e)] == antes and mi.cobra_libres == antes[5]
    assert mi.alineacion_activa is alin
    assert not set(alin.titulares) & set(alin.convocados)


def test_casilla_vacia_y_partida_vieja():
    e = nueva()
    del e['datos_carrera']
    assert TG.aplicar(e, 1) is None and TG.listar(e)[1]['once'] == []
    e['datos_carrera'] = {'tacticas': 'basura'}
    assert [t['once'] for t in TG.listar(e)] == [[], [], []]


def test_nombre_y_viaja_en_la_partida():
    e = nueva()
    TG.renombrar(e, 2, '  Modo pánico total  ')
    TG.guardar(e, 2)
    guardado = json.loads(json.dumps(campos_divisiones(e)['datos_carrera']))
    otra = nueva()
    otra['datos_carrera'] = guardado
    assert TG.listar(otra)[2]['nombre'] == 'Modo pánico total' and len(TG.listar(otra)[2]['once']) == 11
    TG.renombrar(otra, 2, '   ')
    assert TG.listar(otra)[2]['nombre'] == 'Táctica 3'


def test_ausente_y_lesionado_entra_el_mejor_de_su_puesto_y_avisa():
    e = nueva()
    mi = e['mi_equipo']
    TG.guardar(e, 0)
    portero = next(j for j in once(e) if j.posicion == 'POR')
    herido = next(j for j in once(e) if j.posicion == 'DEL')
    herido.lesion_dias = 20
    mi.jugadores.remove(portero)
    e['alineacion_activa'].titulares = list(range(11))
    avisos = TG.aplicar(e, 0)
    nombres = [j.nombre_completo for j in once(e)]
    assert len(set(e['alineacion_activa'].titulares)) == 11
    assert herido.nombre_completo not in nombres
    assert once(e)[0].posicion == 'POR'
    assert len(avisos) == 2 and any(portero.apellido in a for a in avisos) and any(herido.apellido in a for a in avisos)


def test_ventana_en_direccion():
    e = C.abrir('team_screen', nueva())
    def pulsa(k, uni=''):
        return C.cuadro(e, [K.event.Event(K.KEYDOWN, key=k, mod=0, unicode=uni, scancode=0)])
    def clic(r):
        return C.cuadro(e, [K.event.Event(K.MOUSEBUTTONDOWN, button=1, pos=r.center)])
    clic(T.R_TACTICAS)
    assert e.get('team_tacticas') is not None
    clic(V.rect_boton(0, 'guardar'))
    assert len(TG.listar(e)[0]['once']) == 11
    clic(V.rect_nombre(0))
    assert e.get('texto_activo')
    for _ in range(20):
        pulsa(K.K_BACKSPACE)
    for c in 'Plan B':
        pulsa(K.K_a, c)
    assert pulsa(K.K_RETURN) is None and TG.listar(e)[0]['nombre'] == 'Plan B' and not e.get('texto_activo')
    e['mi_equipo'].mentalidad = 'autobus'
    clic(V.rect_boton(0, 'aplicar'))
    assert e['mi_equipo'].mentalidad == 'normal' and e.get('team_tacticas') is None    # sin avisos se cierra sola
    pulsa(K.K_t)
    assert e.get('team_tacticas') is not None
    assert pulsa(K.K_ESCAPE) is None and e.get('team_tacticas') is None


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f()
            print('ok', n)
