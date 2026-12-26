"""Compra por cláusula de un jugador recién traspasado."""
import sys
import traceback
from unittest.mock import patch

import pygame
from test_ventana_traspaso import estado_carrera, screen
from alpha_football import album, contraofertas, dia_final, negociacion as N, prestamos, traspasos_pendientes as TP
from alpha_football.ui import negociacion_screen as UI


def preparar():
    e = estado_carrera()
    e['liga'].jornada_actual = 2
    mi, club = e['mi_equipo'], e['liga'].equipos[3]
    mi.balance = 10**10
    j = next(j for j in club.jugadores if j.posicion != 'POR')
    N.registrar_pase(e, j, 'Otro', club.nombre, 1000, False)
    N._clausula(j)
    return e, mi, club, j


def test_oferta_y_clausula():
    e, mi, club, j = preparar()
    with patch('alpha_football.voluntad.opinion', return_value={'quiere': True}):
        resp, msg, contra = N.evaluar_compra(e, j, club, j.clausula - 1)
        assert resp == 'rechaza' and contra == j.clausula
        assert msg == f"{club.nombre} lo acaba de fichar: solo por la cláusula de {N.dinero_exacto(j.clausula)} o a préstamo."
        assert N.evaluar_compra(e, j, club, j.clausula)[0] == 'acepta'
    assert not N.fichar(e, j, club, j.clausula - 1)[0]


def test_boton_compra_y_registros():
    e, mi, club, j = preparar()
    precio, saldo, caja = j.clausula, mi.balance, club.balance
    N.iniciar_negociacion(e, j, club, 'fichaje', 'buscador_screen')
    assert 'solo por la cláusula' in e['neg']['msg'][0]
    with patch('alpha_football.voluntad.opinion', return_value={'quiere': True}):
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=UI._rects()['clausula'].center))
        UI.render(screen, e)
        assert e['neg']['etapa'] == 'jugador' and e['neg']['monto'] == precio
        e['neg']['salario'] = N.salario_pedido(j, 'fichaje', 2.0)
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=UI._rects()['proponer'].center))
        UI.render(screen, e)
    assert e['neg']['etapa'] == 'hecho' and j in mi.jugadores and j not in club.jugadores
    assert mi.balance == saldo - precio and club.balance == caja + precio
    assert j.salario == e['neg']['salario'] and j.contrato_anios == e['neg']['anios']
    pases = [p for p in e['datos_carrera']['historial_pases'] if p['jugador'] == j.nombre_completo]
    assert len(pases) == 2 and pases[-1]['de'] == club.nombre and pases[-1]['a'] == mi.nombre
    assert any(f.get('n') == j.nombre_completo for f in album.sincronizar(e)['jugadores'].values())


def test_sin_dinero_y_contrato_viejo():
    e, mi, club, j = preparar()
    j.clausula = 0
    with patch('alpha_football.voluntad.opinion', return_value={'quiere': True}):
        resp, _, precio = N.evaluar_compra(e, j, club, 1)
    assert resp == 'rechaza' and precio == j.clausula > 0
    mi.balance = 0
    assert not N.fichar(e, j, club, precio)[0] and j in club.jugadores


def test_prestamo_y_no_revender():
    e, mi, club, j = preparar()
    antes = prestamos.evaluar_pedido(e, j, club, 6, 100)
    j.ventana_traspaso = ''
    assert prestamos.evaluar_pedido(e, j, club, 6, 100) == antes
    propio = mi.jugadores[0]
    N.registrar_pase(e, propio, 'Otro', mi.nombre, 1000, True)
    assert not contraofertas.vender(e, {'jugador': propio, 'comprador': club, 'monto': 10**9})


def test_no_quiere():
    e, _, club, j = preparar()
    with patch('alpha_football.voluntad.opinion', return_value={'quiere': False, 'texto': 'No quiero ir'}):
        resp, msg, _ = N.evaluar_compra(e, j, club, j.clausula)
    assert resp == 'rechaza' and 'no quiero ir' in msg


def test_diferido_y_contrato():
    e, mi, club, j = preparar()
    precio, saldo = j.clausula, mi.balance
    with patch.object(TP, 'puede_concretar', return_value=False):
        ok, _ = N.completar_fichaje(e, j, club, precio, 123456, 2, 2.0)
    assert ok and j in club.jugadores and mi.balance == saldo - precio
    assert TP.pendiente_de(e, j) is not None
    assert TP.ejecutar(e) == 1 and j in mi.jugadores and j.salario == 123456


def test_analisis_y_reanudar():
    e, mi, club, j = preparar()
    precio = j.clausula
    compra = {'jugador_id': j.id, 'club_id': club.id, 'monto': precio, 'temporada': 1}
    assert N.reanudar_compra(e, compra) == 'negociacion_screen'
    neg = e['neg']
    neg['salario'] = int(N.salario_pedido(j, 'fichaje', 2.0) * 0.9)
    assert N.analizar_contrato(e, neg)
    with patch.object(dia_final, 'vencido', return_value=True), patch('random.Random.random', return_value=0.0):
        contraofertas.resolver_analisis(e)
    assert j in mi.jugadores and j.salario == neg['salario']


if __name__ == '__main__':
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_')]
    fallos = 0
    for prueba in pruebas:
        try:
            prueba()
            print(f'{prueba.__name__}: OK')
        except Exception:
            fallos += 1
            traceback.print_exc()
    print(f'{len(pruebas) - fallos}/{len(pruebas)} pruebas, {fallos} fallos')
    sys.exit(bool(fallos))
