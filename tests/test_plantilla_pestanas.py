# -*- coding: utf-8 -*-
"""Plantilla con pestañas (Jugadores, Entrenamiento, Contratos, Préstamos), la ficha grande compartida
y la ventana de cursos especiales."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_control_pantallas as T                     # carrera() y el cuadro de main.py
import pygame

from alpha_football import entrenamiento as E, market, negociacion as N, prestamos as PR
from alpha_football.ui import atajos, ayuda, ficha_jugador as FJ, entrenamiento_screen as ENT, plantilla_screen as P
from alpha_football.ui import buscador_screen as B, league_screen as L, noticias_screen as NS

K = pygame


def nueva(tab='jugadores', **extra):
    e = T.carrera(plantilla_tab=tab, **extra)
    market.ACTIVE_ESTADO = e
    return T.abrir('plantilla_screen', e)


def clic(e, pos):
    return T.cuadro(e, [K.event.Event(K.MOUSEBUTTONDOWN, button=1, pos=tuple(pos))])


def pulsa(e, k):
    return T.cuadro(e, [T.tecla(k)])


def textos(e):
    """Todo lo que se escribe en un cuadro."""
    out, original = [], P.M.texto
    P.M.texto = lambda s, t, *a, **k: (out.append(str(t)), original(s, t, *a, **k))[1]
    try:
        T.cuadro(e)
    finally:
        P.M.texto = original
    return out


def test_pestanas_con_clic_y_tab():
    e = nueva()
    for clave, r in P.rects_pestanas().items():
        assert clic(e, r.center) is None and e['plantilla_tab'] == clave
    vistas = []
    for _ in P.PESTANAS:
        pulsa(e, K.K_TAB); vistas.append(e['plantilla_tab'])
    assert vistas == [c for c, _t in P.PESTANAS]
    for clave, _t in P.PESTANAS:
        e['plantilla_tab'] = clave
        assert pulsa(e, K.K_ESCAPE) == 'league_screen', clave
        assert clic(e, P._rects()['volver'].center) == 'league_screen', clave


def test_se_llega_a_todo_con_flechas():
    casos = {c: {} for c, _t in P.PESTANAS}
    casos['ficha'] = {'plantilla_ficha': True}
    casos['curso'] = {'plantilla_tab': 'entrenamiento', 'entreno_curso': {}}
    for nombre, extra in casos.items():
        e = nueva(nombre if nombre in dict(P.PESTANAS) else 'jugadores')
        e.update(extra)
        if nombre == 'curso':
            ENT.abrir_curso(e, e['mi_equipo'].jugadores[4])
        n, faltan, foco = T.revisar('plantilla_screen', e)
        assert n >= 4 and not faltan and foco, (nombre, faltan)


def test_filtro_y_orden():
    e = nueva(); js = e['mi_equipo'].jugadores
    for linea in ('POR', 'DEF', 'MED', 'DEL'):
        pulsa(e, K.K_f)
        assert e['plantilla_filtro'] == linea and js[e['plantilla_sel']].posicion == linea
    pulsa(e, K.K_f); assert not e['plantilla_filtro']
    clic(e, P.rects_filtros()['MED'].center); assert e['plantilla_filtro'] == 'MED'
    for clave in ('forma', 'energia', 'moral', 'contrato', 'edad'):
        clic(e, P.rect_columna(clave).center)
        assert e['plantilla_orden'] == (clave, False), clave
        clic(e, P.rect_columna(clave).center)
        assert e['plantilla_orden'] == (clave, True), clave
    # un mensaje que apunta a un jugador lo muestra aunque el filtro lo tape
    e['plantilla_sel'], e['plantilla_centrar'] = next(i for i, j in enumerate(js) if j.posicion == 'POR'), True
    T.cuadro(e)
    assert not e['plantilla_filtro'] and js[e['plantilla_sel']].posicion == 'POR'


def test_estados_visibles():
    e = nueva(); j = e['mi_equipo'].jugadores[5]
    assert not P.estados_de(e, j)
    j.lesion_dias, j.sancion_copa, j.transferible = 12, 1, True
    j.tecnica = 70
    assert E.pedir_especial(e, j, 'atributo', 'tecnica')[0]
    PR.alternar_lista(e, j)
    junto = str(P.estados_de(e, j)).lower()
    for palabra in ('lesi', 'sanci', 'curso'):
        assert palabra in junto, (palabra, junto)
    assert len(P.estados_de(e, j)) >= 4, junto


def test_ficha_grande_y_acciones():
    e = nueva(); js = e['mi_equipo'].jugadores
    e['plantilla_sel'] = 7
    pulsa(e, K.K_v); assert e.get('plantilla_ficha')
    visto = ' '.join(textos(e))
    assert 'Dónde rinde' in visto and js[7].apellido in visto
    pulsa(e, K.K_t); assert js[7].transferible
    pulsa(e, K.K_p); assert PR.en_lista(e, js[7])
    assert pulsa(e, K.K_ESCAPE) is None and not e.get('plantilla_ficha')
    pulsa(e, K.K_v); pulsa(e, K.K_c)
    assert ENT.ventana_abierta(e) and e['entreno_curso']['jugador'] is js[7]
    pulsa(e, K.K_ESCAPE); assert not ENT.ventana_abierta(e)
    e = nueva(); n = len(e['mi_equipo'].jugadores); sale = e['mi_equipo'].jugadores[7]
    e['plantilla_sel'] = 7
    pulsa(e, K.K_l); assert e.get('plantilla_liberar_sel') is not None
    pulsa(e, K.K_ESCAPE); assert len(e['mi_equipo'].jugadores) == n and sale in e['mi_equipo'].jugadores
    assert pulsa(e, K.K_r) not in (None, 'league_screen')


def test_puestos_de_la_canchita():
    from alpha_football import posiciones as PS
    e = nueva()
    for j in e['mi_equipo'].jugadores:
        assert len({FJ.color_puesto(j, p) for p in PS.PUESTOS}) >= 2, j.nombre_completo
    portero = next(j for j in e['mi_equipo'].jugadores if j.posicion == 'POR')
    assert FJ.color_puesto(portero, 'DC') == FJ.color_puesto(portero, 'MC')
    assert FJ.color_puesto(portero, 'DC') != FJ.color_puesto(portero, 'POR')


def test_contratos():
    e = nueva('contratos'); js = e['mi_equipo'].jugadores
    js[9].contrato_anios = 1; js[9].salario = max(j.salario for j in js) + 1      # el primero: vence antes y cobra más
    orden = P.orden_contratos(js)
    anios = [js[i].contrato_anios for i in orden]
    assert anios == sorted(anios) and orden[0] == 9
    clic(e, P.rect_fila_contrato(0).center); assert e['plantilla_sel'] == 9
    for _ in js:
        pulsa(e, K.K_DOWN)
    assert e['plantilla_sel'] == orden[-1] and e['contratos_scroll'] == len(js) - P.FILAS_CONTRATOS
    assert clic(e, P._rects_contratos()['renovar'].center) not in (None, 'league_screen')


def test_prestamos_y_vitrina():
    e = nueva('prestamos'); j = e['mi_equipo'].jugadores[8]
    assert not P._filas_prestamos(e) and not P._vitrina(e)
    PR.alternar_lista(e, j)
    assert P._vitrina(e) == [j]
    b = next(b for b in (T.cuadro(e), T.NAV.blancos())[1] if b['texto'].upper().startswith('QUITAR'))
    clic(e, b['rect'].center); assert not PR.en_lista(e, j)
    clic(e, P.rect_ceder().center); assert e['plantilla_tab'] == 'jugadores'


def test_semana_y_dias():
    e = nueva('entrenamiento')
    for k, clave in ((K.K_1, 'tranquila'), (K.K_3, 'a_muerte')):
        pulsa(e, k); assert E.semana_actual(e) == list(E.SEMANAS)[k - K.K_1], clave
    assert E.aviso_sobrecarga(e)
    clic(e, ENT.rect_semana(1).center); assert E.semana_actual(e) == list(E.SEMANAS)[1]
    libre = next(i for i, d in enumerate(E.semana(e)) if not d.get('partido'))
    vistas = [E.semana(e)[libre]['intensidad']]
    for _ in range(3):
        clic(e, ENT.rect_dia(libre).center); vistas.append(E.semana(e)[libre]['intensidad'])
    assert len(set(vistas[:3])) == 3 and vistas[0] == vistas[3], vistas
    # un día de partido no se toca
    original = E._dias_de_partido
    E._dias_de_partido = lambda _e: {E._hoy(e)}
    try:
        antes = list(E.datos(e)['semana'])
        clic(e, ENT.rect_dia(0).center)
        assert E.datos(e)['semana'] == antes and e.get('entreno_msg')
    finally:
        E._dias_de_partido = original


def test_mas_semana_mas_ganancia_y_mas_riesgo():
    e = nueva('entrenamiento')
    med = []
    for clave in E.SEMANAS:
        E.aplicar_semana(e, clave)
        plan = E.datos(e)['semana']
        med.append([m[1] for m in ENT.medidores(plan, ENT.balance(e, plan))])
    for columna in zip(*med):
        assert list(columna) == sorted(columna) and columna[0] < columna[-1], med


def test_enfoque_por_linea():
    e = nueva('entrenamiento'); enfoques = list(E.ENFOQUES)
    for i, linea in enumerate(E.LINEAS):
        clic(e, ENT.rects_linea(i)['mas'].center); assert E.datos(e)['lineas'][linea] == enfoques[1]
        clic(e, ENT.rects_linea(i)['menos'].center); assert E.datos(e)['lineas'][linea] == enfoques[0]


def test_curso_completo():
    e = nueva('entrenamiento')
    for j in e['mi_equipo'].jugadores:
        j.tecnica = min(j.tecnica, 80)
    clic(e, ENT.rects_curso(0)['elegir'].center); assert ENT.ventana_abierta(e)
    clic(e, ENT.rects_ventana()['confirmar'].center)
    assert ENT.ventana_abierta(e) and not E.especiales(e)              # sin elegir nada no empieza
    clic(e, ENT.rect_fila_curso(2).center); alumno = e['entreno_curso']['jugador']
    clic(e, ENT.rects_objetivos()[('atributo', 'tecnica')].center)
    clic(e, ENT.rects_ventana()['confirmar'].center)
    cursos = E.especiales(e)
    assert not ENT.ventana_abierta(e) and len(cursos) == 1 and cursos[0]['jugador'] is alumno
    boton = ENT.rects_curso(0)['boton'].center
    clic(e, boton); assert len(E.especiales(e)) == 1                   # el primer clic pide confirmar
    clic(e, boton); assert not E.especiales(e)


def test_accesos_del_hub():
    for i, tab in ((1, 'jugadores'), (4, 'entrenamiento')):
        e = T.en_hub(); e['hub_tab'] = 'direccion'
        assert L._abrir(e, L.TARJETAS['direccion'][i][2]) == 'plantilla_screen' and e['plantilla_tab'] == tab
    e = T.en_hub()
    assert L._abrir(e, 'contratos') == 'plantilla_screen' and e['plantilla_tab'] == 'contratos'


def test_ficha_en_mercado():
    e = T.carrera(); market.ACTIVE_ESTADO = e
    T.abrir('buscador_screen', e)
    clic(e, B.rect_ver_ficha().center); assert e.get('ficha_mercado')
    j = e['busq_resultados'][0][0]
    assert 'Dónde rinde' in textos(e) and not N.es_favorito(e, j)
    pulsa(e, K.K_f); assert N.es_favorito(e, j) and e.get('ficha_mercado')     # sigue abierta
    assert pulsa(e, K.K_ESCAPE) is None and not e.get('ficha_mercado')
    pulsa(e, K.K_v); assert e.get('ficha_mercado')
    assert T.revisar('buscador_screen', e)[1] == []
    e['mi_equipo'].balance = 10 ** 10
    fichar = B._acciones_ficha(e, e['busq_resultados'][0])
    assert clic(e, FJ.rects_acciones(len(fichar))[0].center) == 'negociacion_screen'
    assert e['neg']['jugador'] is j and not e.get('ficha_mercado')


def test_ficha_en_favoritos():
    e = T.con_favoritos(); market.ACTIVE_ESTADO = e
    T.abrir('favoritos_screen', e)
    pulsa(e, K.K_v); assert e.get('ficha_mercado') and 'Dónde rinde' in textos(e)
    pulsa(e, K.K_f); T.cuadro(e)                                       # deja de ser favorito: la ficha se cierra
    assert not e.get('ficha_mercado')


def test_ayuda_y_atajos_por_pestana():
    pantalla = pygame.Rect(0, 0, 1280, 720)
    vistos = set()
    for tab in ('jugadores', 'entrenamiento', 'contratos', 'prestamos', 'ficha', 'curso'):
        e = nueva(tab if tab in dict(P.PESTANAS) else 'jugadores')
        if tab == 'ficha': e['plantilla_ficha'] = True
        if tab == 'curso': ENT.abrir_curso(e)
        zonas = ayuda.AYUDA['plantilla_screen'](e)
        assert len(zonas) >= 4 and all(pantalla.contains(r) for r, _t, _x in zonas), tab
        vistos.add(atajos.texto('plantilla_screen', e))
    assert len(vistos) == 6


def test_va_fluido():
    for tab, _t in P.PESTANAS:
        e = nueva(tab)
        t = time.perf_counter()
        for _ in range(30):
            T.cuadro(e)
        ms = (time.perf_counter() - t) / 30 * 1000
        assert ms < 16, (tab, ms)


if __name__ == '__main__':
    for _n, _f in list(globals().items()):
        if _n.startswith('test_') and callable(_f):
            _f(); print(f"  {_n}: OK")
    print("OK test_plantilla_pestanas")
