# -*- coding: utf-8 -*-
"""La firma animada al fichar, vender y prestar: sale una vez, suena una vez, no estorba y no se guarda."""
import os, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import pygame
from test_mercado_v350 import estado_carrera, _objetivo_compra, _oferta, screen
from alpha_football import contraofertas as CO, negociacion as N, prestamos as PR, sonidos
from alpha_football.ui import firma_contrato as F

FOTOS = os.environ.get('FOTOS')
oidos = []
sonidos.tocar = lambda n, fuerza=1.0: oidos.append(n) or True


def correr(e, hasta, desde=0, paso=20, foto=''):
    for t in range(desde, hasta, paso):
        screen.fill((40, 60, 90))
        F.dibujar(screen, e, t)
        if FOTOS and foto and t in (120, 700, 1500, 1900):
            pygame.image.save(screen, os.path.join(FOTOS, f'{foto}_{t}.png'))


def test_fichar():
    e = estado_carrera(); e['current_screen'] = 'negociacion_screen'; club, j = _objetivo_compra(e); e['mi_equipo'].balance = 10 ** 9
    ok, msg = N.fichar(e, j, club, 12_000_000); assert ok, msg
    v = e['firmas_cola'][0]; assert v['tipo'] == 'fichaje' and v['de'] is club and v['a'] is e['mi_equipo'] and '12,000,000' in v['detalle']
    oidos.clear(); sonidos.plantel(e, 'negociacion_screen'); e['mi_equipo'].jugadores.pop(0); sonidos.plantel(e, 'negociacion_screen')
    assert oidos == []                                              # ni sello ni monedas: solo el bolígrafo
    correr(e, F.MS_TOTAL, foto='fichaje'); assert oidos == ['firma'] and e['firma_actual']
    F.dibujar(screen, e, F.MS_TOTAL + 1); assert not F.en_curso(e) and oidos == ['firma']


def test_vender_y_prestar():
    e = estado_carrera(); e['current_screen'] = 'ofertas_screen'; of = _oferta(e); j = of['jugador']
    assert CO.vender(e, of) and e['firmas_cola'][-1]['tipo'] == 'venta' and e['firmas_cola'][-1]['a'] is of['comprador']
    j2 = e['mi_equipo'].jugadores[-1]
    PR.iniciar(e, j2, e['mi_equipo'], of['comprador'], 6, 50)
    assert [v['tipo'] for v in e['firmas_cola']] == ['venta', 'prestamo'] and e['firmas_cola'][-1]['detalle'] == '6 meses'
    oidos.clear(); correr(e, F.MS_TOTAL * 2 + 60, foto='venta'); assert oidos == ['firma', 'firma'] and not e['firmas_cola']


def test_espera_y_se_olvida():
    e = estado_carrera(); of = _oferta(e); CO.vender(e, of)
    e['current_screen'] = 'match_screen'; F.dibujar(screen, e, 0); assert e['firmas_cola'] and not e.get('firma_actual')
    e['current_screen'] = 'league_screen'; F.dibujar(screen, e, 10); assert e['firma_actual'] and not e['firmas_cola']
    e['current_screen'] = 'menu'; F.dibujar(screen, e, 20); assert not F.en_curso(e)
    from alpha_football.ui.save_slots_screen import estado_juego_actual
    CO.vender(e, _oferta(e)); assert 'firmas_cola' not in vars(estado_juego_actual(e))


def test_fallida_no_firma():
    e = estado_carrera(); club, j = _objetivo_compra(e); e['mi_equipo'].balance = 0
    assert not N.fichar(e, j, club, 10 ** 8)[0] and not e.get('firmas_cola')


def test_trazos_y_quieto():
    for a in ("Li", "Domínguez Valdivia", "Gyökeres", "O'Higgins", "", "李"):
        pts = F.trazo(a); assert pts == F.trazo(a) and all(20 < x < F.ANCHO - 20 and 140 < y < F.ALTO - 20 for x, y in pts), a
    e = {'animaciones': False}; j = type('J', (), dict(nombre_completo="Juan Pérez", apellido="Pérez", nombre="Juan"))()
    F.anotar(e, 'fichaje', j, None, None, "Llega libre"); oidos.clear(); F.dibujar(screen, e, 0); assert oidos == ['firma']


if __name__ == '__main__':
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_')]; fallos = 0
    for f in pruebas:
        try: f(); print('ok', f.__name__)
        except Exception:
            import traceback; traceback.print_exc(); fallos += 1
    print(f"{len(pruebas) - fallos}/{len(pruebas)}"); sys.exit(bool(fallos))
