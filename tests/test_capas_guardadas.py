"""Los dibujos guardados salen de a uno, por antigüedad: nunca se botan todos de golpe (era un tirón a mitad de una animación).
Uso: python tests/test_capas_guardadas.py"""
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame

pygame.init()
pygame.display.set_mode((1280, 720))
from alpha_football.ui import manga as M


def test_salen_los_viejos_y_queda_lo_que_se_usa():
    hechas = []

    def pide(i):
        return M.capa(('prueba', i), lambda: hechas.append(i) or pygame.Surface((1280, 720)))
    M.olvidar_capas()
    for i in range(200):
        pide(i)
        pide(0)                                    # esta se usa en cada cuadro
    assert hechas.count(0) == 1, "se botó un dibujo que estaba en uso"
    assert hechas == list(range(200)), "se rehizo alguno sin necesidad"
    assert M._peso <= M.MAX_CAPAS and 40 < len(M._CAPAS) < 120, (M._peso, len(M._CAPAS))
    assert M._peso == sum(M._bytes(s) for s in M._CAPAS.values())
    M.olvidar_capas()
    pide(500)
    assert M._peso == 1280 * 720 * 4


def test_dos_hilos_no_descuadran_la_cuenta():
    import threading
    M.olvidar_capas()

    def pide(semilla):
        for i in range(400):
            M.capa(('hilo', (i * semilla) % 90), lambda: pygame.Surface((900, 700)))
    hilos = [threading.Thread(target=pide, args=(k,)) for k in (1, 7, 11)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert M._peso == sum(M._bytes(s) for s in M._CAPAS.values()) <= M.MAX_CAPAS
    M.fijar_lectura(quieto=not M.LECTURA['quieto'])
    assert M._peso == 0 and not M._CAPAS


if __name__ == '__main__':
    test_dos_hilos_no_descuadran_la_cuenta()
    test_salen_los_viejos_y_queda_lo_que_se_usa()
    print("OK")
