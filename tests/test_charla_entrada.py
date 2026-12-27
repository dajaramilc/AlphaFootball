"""La luz del vestuario no se prende hasta que el técnico y todos los jugadores están dibujados."""
import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame

import test_charla_rivales_penales as TC
from alpha_football.ui import charla_screen as CS, marioneta, vineta_viva as VV, vinetas as V

pantalla = pygame.display.set_mode((1280, 720))


def _charla(**estado):
    e = TC.T.estado_carrera()
    a = e['mi_equipo']
    b = next(x for x in e['liga'].equipos if x is not a)
    e.update(estado)
    from alpha_football.ui import partido_visual as PV
    return e, CS.abrir(e, 'previa', TC._once(a), b, reparto=PV._partido(e, a, b)['reparto'])


def _entrar(e, d, tarda, teclas=(), limite=9000):
    """Entra con un taller que tarda `tarda` ms; devuelve [(ms, escena dibujada, luz del centro)]."""
    pantalla.fill((200, 60, 60))
    reloj, vistos, real = [1000], [], CS._dibujar

    def dibujar(*x):
        vistos.append(reloj[0] - 1000)
        return real(*x)
    with patch.object(pygame.time, 'get_ticks', lambda: reloj[0]), patch.object(CS, '_dibujar', dibujar), \
            patch.object(CS, '_alistar', lambda _d: reloj[0] - 1000 >= tarda):
        while reloj[0] < 1000 + limite:
            t = reloj[0] - 1000
            if CS._entrar(pantalla, d, e, list(teclas) if 200 <= t < 250 else [], None, (0, 0)):
                return t, vistos
            if CS.APAGA < t < min(tarda, CS.TOPE):
                assert pantalla.get_at((30, 100))[:3] == (0, 0, 0), t      # sigue a oscuras
            reloj[0] += 50
    return None, vistos


def test_espera_en_negro():
    e, d = _charla()
    fin, vistos = _entrar(e, d, 4000)
    assert vistos and min(vistos) >= 4000 and 4000 < fin < 5500


def test_rapida_dura_lo_de_siempre():
    e, d = _charla()
    fin, vistos = _entrar(e, d, 0)
    assert min(vistos) == CS.PRENDE and fin == CS.LISTO


def test_saltarla_tampoco_muestra_el_vacio():
    e, d = _charla()
    fin, vistos = _entrar(e, d, 3000, [pygame.K_RETURN])
    assert fin == 3000 and vistos == [3000]


def test_sin_animaciones_y_con_tope():
    e, d = _charla(animaciones=False)
    assert _entrar(e, d, 2000)[0] == 2000
    e, d = _charla()
    assert _entrar(e, d, 10 ** 9, limite=14_000)[0]                 # un taller averiado no encierra a nadie


def test_de_verdad_estan_todos():
    e, d = _charla()
    marioneta._GUARDADAS.clear()
    d2 = dict(d)
    VV._LISTAS.add(CS._escena(d)[0])                                # estuvo lista antes, pero sus piezas ya no están
    fin = pygame.time.get_ticks() + 30_000
    assert not CS._alistar(d2)
    while not CS._alistar(d2):
        assert pygame.time.get_ticks() < fin
        pygame.time.wait(20)
    frente, _espaldas = CS._repartir(d2)
    assert len(frente) >= 6
    for _i, p, (x, _y, _z) in frente:
        assert (p.clave, x > CS.DT[0]) in marioneta._GUARDADAS


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print('ok', nombre)
