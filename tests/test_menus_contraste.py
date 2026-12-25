# -*- coding: utf-8 -*-
"""Los menús de inicio: cada sección con su color, su composición y todos sus destinos; casos límite y fluidez."""
import json
import logging
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / 'tests'), str(RAIZ)]
import pygame  # noqa: E402

import test_control_pantallas as T  # noqa: E402
from alpha_football import finanzas, identidad, paises, pendientes  # noqa: E402
from alpha_football.ui import escenas_menu as E, hub_secciones as H, inicio as N, league_screen as L, manga as M, vinetas  # noqa: E402

SECCIONES = ('direccion', 'oficina', 'negociaciones', 'finanzas')


class Errores(logging.Handler):
    def __init__(self):
        super().__init__(logging.ERROR)
        self.lista = []

    def emit(self, r):
        self.lista.append(r.getMessage())


def hub(tab='inicio', **extra):
    T.NAV.reiniciar()
    e = T.carrera(hub_tab=tab, animaciones=False, **extra)
    e['current_screen'] = 'league_screen'
    e['datos_carrera']['aviso_mercado_visto'] = [1, '2026-07-01']
    return e


def pintar(e, veces=2):
    """Pinta y exige que ninguna pieza haya fallado."""
    oido = Errores()
    logging.getLogger().addHandler(oido)
    try:
        for _ in range(veces):
            assert T.cuadro(e) in (None, 'momento_screen')
            if (e['datos_carrera'].get('momentos') or {}).get('cola'):
                e['datos_carrera']['momentos']['cola'] = []
    finally:
        logging.getLogger().removeHandler(oido)
    assert not oido.lista, oido.lista


def test_rects():
    for tab in SECCIONES:
        rs = L.rects_de_pestana(tab)
        assert len(rs) == len(L.TARJETAS[tab]) == len(H.RECTS[tab]) and H.MANDA[tab] in H.RECTS[tab]
        for i, r in enumerate(rs):
            assert pygame.Rect(0, 80, 1280, 616).contains(r), (tab, r)
            assert not any(r.colliderect(o) for o in rs[i + 1:]), (tab, r)
        manda = H.RECTS[tab][H.MANDA[tab]]
        assert manda.w * manda.h == max(r.w * r.h for r in rs), tab            # una cosa manda
        assert len({r.size for r in rs}) >= 3 or tab == 'finanzas', tab          # y las demás no son todas iguales
    piezas = [L.R_RIVAL, L.R_JUGAR, L.R_TABLA, L.R_JORNADA, L.R_CLUB, L.R_AVISOS]
    assert not any(a.colliderect(b) for i, a in enumerate(piezas) for b in piezas[i + 1:])
    print("  test_rects: OK")


def _miniatura():
    return pygame.transform.smoothscale(T.screen, (16, 9))


def test_se_distinguen_con_los_ojos_entrecerrados():
    vistas = {}
    for tab in ('inicio',) + SECCIONES:
        pintar(hub(tab))
        vistas[tab] = _miniatura()
    nombres = list(vistas)
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            d = sum(sum(abs(p - q) for p, q in zip(vistas[a].get_at((x, y))[:3], vistas[b].get_at((x, y))[:3]))
                    for x in range(16) for y in range(1, 9)) / (16 * 8 * 3)
            assert d > 40, (a, b, round(d))
    print("  test_se_distinguen_con_los_ojos_entrecerrados: OK")


def test_teclado_llega_a_todo():
    destinos = {'entrenamiento': 'plantilla_screen', 'contratos': 'plantilla_screen'}
    for tab in SECCIONES:
        e = hub(tab)
        pintar(e)
        T.cuadro(e, [T.tecla(pygame.K_DOWN)])                         # despierta el foco
        blancos = [b for b in T.NAV._anteriores] if hasattr(T.NAV, '_anteriores') else None
        for (_t, _s, destino), r in zip(L.TARJETAS[tab], L.rects_de_pestana(tab)):
            e = hub(tab)
            pintar(e)
            T.NAV.enfocar(r)
            T.cuadro(e)
            sale = T.cuadro(e, [T.tecla(pygame.K_RETURN)])
            assert sale == destinos.get(destino, destino), (tab, destino, sale)
        assert blancos is None or len(blancos) >= len(L.TARJETAS[tab])
    print("  test_teclado_llega_a_todo: OK")


def test_casos_limite():
    listar = pendientes.listar
    try:
        for liga, division in (('betplay', 2), ('argentina', 1), ('mls', 1)):
            for tab in ('inicio',) + SECCIONES:
                e = hub(tab)
                otra = T.load_league_teams(liga, division=division)
                mi = otra.equipos[0]
                mi.alineacion_activa = T.alineacion_por_defecto(mi)
                e.update(liga=otra, mi_equipo=mi, equipos=otra.equipos, alineacion_activa=mi.alineacion_activa)
                mi.nombre = 'Universidad Metropolitana de Barranquilla y Alrededores'
                for j in mi.jugadores:
                    j.apellido = 'Fernández-Etxeberria de la Concepción'
                for i, q in enumerate(otra.equipos[1:]):
                    q.nombre = f'Corporación Deportiva Independiente de Santa Marta {i}'
                mi.balance = -987_600_000
                for _ in range(700):
                    finanzas.anotar_movimiento(e, 'Fichaje', -1_000_000)
                e['datos_carrera']['confianza'] = 0
                e['ofertas_recibidas'] = [{'jugador': j, 'comprador': otra.equipos[2], 'monto': 5_000_000} for j in mi.jugadores[:20]]
                pendientes.listar = lambda _e: [{'texto': f'Asunto larguísimo que nadie quiere leer {i}', 'malo': i % 2 == 0,
                                                 'destino': 'plantilla_screen'} for i in range(20)]
                pintar(e, 3)
    finally:
        pendientes.listar = listar
    print("  test_casos_limite: OK")


def test_temporada_terminada_y_plantilla_rota():
    e = hub('inicio')
    pintar(e)
    for p in e['liga'].calendario:
        p.jugado = True
    pintar(e)
    e = hub('direccion')
    e['mi_equipo'].alineacion_activa = e['alineacion_activa'] = None
    pintar(e)
    e['mi_equipo'].jugadores = e['mi_equipo'].jugadores[:2]
    pintar(e)
    print("  test_temporada_terminada_y_plantilla_rota: OK")


def test_grafica_de_caja():
    e = hub('finanzas')
    e['mi_equipo'].balance, e['datos_carrera']['transacciones'], e['temporada'] = 100, [], 2
    assert H.serie_caja(e) == [100]
    e['datos_carrera']['transacciones'] = [{'temporada': 1, 'importe': 999}, {'temporada': 2, 'importe': 30}, {'temporada': 2, 'importe': -50}]
    assert H.serie_caja(e) == [120, 150, 100]
    print("  test_grafica_de_caja: OK")


def test_dos_temporadas_y_guardado():
    """El hub sigue pintando al cambiar de temporada y de jornada, y no deja en la partida nada que no se pueda guardar."""
    e = hub('inicio')
    for temporada in (1, 2):
        e['temporada'] = temporada
        for jornada in (1, 6, 11, 22):
            for p in getattr(e['liga'], 'calendario', []):
                if p.jornada < jornada and not p.jugado:
                    p.jugado, p.goles_local, p.goles_visitante = True, (p.local_id + jornada) % 4, p.visitante_id % 3
            e['liga'].jornada_actual = jornada
            for tab in ('inicio',) + SECCIONES:
                e['hub_tab'] = tab
                pintar(e, 1)
        for p in e['liga'].calendario:
            p.jugado = False
    json.dumps(e['datos_carrera'])
    print("  test_dos_temporadas_y_guardado: OK")


def test_menu_cambia_de_dibujo():
    N._turnos = None
    e = {'menu_step': 'main', 'animaciones': False}
    lista = N.opciones([])
    antes, N.opciones = N.opciones, lambda partidas=None: lista
    try:
        colores, minis = set(), []
        for i, (_t, _a, accion) in enumerate(lista):
            e['menu_foco'] = i
            N.mostrar(T.screen, e, [], (0, 0), None)
            N.mostrar(T.screen, e, [], (0, 0), None)
            r = N.rect_opcion(i)
            assert T.screen.get_at((20, r.centery))[:3] == N.color_modo(accion)[0], accion
            colores.add(N.color_modo(accion)[0])
            minis.append(pygame.image.tobytes(T.screen.subsurface((700, 0, 500, 700)), 'RGB'))
        assert len(colores) == len(lista) == len(set(minis))
        assert set(E.MODOS) == {'continuar'} | {a for _t, _x, a in lista}
        # con animaciones, un cambio rápido de opción acaba siempre en el dibujo de la última
        N.cerrar(e)
        e.update(animaciones=True, menu_foco=0)
        reloj = [0.0]
        for i in range(260):
            reloj[0] += .03
            N.mostrar(T.screen, e, [T.tecla(pygame.K_DOWN)] if 100 <= i < 105 else [], (0, 0), None, lambda: reloj[0])
            time.sleep(.002)
        assert e['_inicio']['modo'] == lista[5][2] and e['_inicio']['cambio'] is None
    finally:
        N.opciones = antes
        N.cerrar(e)
    print("  test_menu_cambia_de_dibujo: OK")


def test_banderas_y_colores():
    for p in paises.PAISES:
        assert p['liga_id'] in E.FRANJAS and E.bandera(p['liga_id'], 200, 90).get_size() == (200, 90)
    equipos = T.load_league_teams('premier').equipos
    for a in equipos:
        for b in equipos:
            if a is not b:
                assert identidad.distancia(E.color_de(a), E.color_rival(a, b)) >= 60, (a.nombre, b.nombre)
    assert E.letra_sobre((250, 214, 192)) == M.TINTA and E.letra_sobre((26, 52, 92)) == M.PAPEL
    print("  test_banderas_y_colores: OK")


def test_fluidez():
    e = hub('inicio')
    e['animaciones'] = True
    for _ in range(60):
        T.cuadro(e)
        time.sleep(.016)
    vinetas.esperar()
    if (e['datos_carrera'].get('momentos') or {}).get('cola'):
        e['datos_carrera']['momentos']['cola'] = []
    for tab in ('inicio',) + SECCIONES:
        e['hub_tab'] = tab
        T.cuadro(e)
        vinetas.esperar()
        ms = []
        for _ in range(60):
            t = time.process_time()
            T.cuadro(e)
            ms.append((time.process_time() - t) * 1000)
        assert sorted(ms)[len(ms) // 2] < 12, (tab, sorted(ms)[30])
    print("  test_fluidez: OK")


if __name__ == '__main__':
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_') and callable(f)]
    for f in pruebas:
        f()
    print(f"{len(pruebas)}/{len(pruebas)} tests pasaron")
    sys.stdout.flush()
    os._exit(0)
