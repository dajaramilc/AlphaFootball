"""Antes de un gol nada asoma a la izquierda, y dos hilos dibujando a la vez no se dañan los polígonos."""
import os
import sys
import threading
import time
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame

import test_gol_en_vivo as TG
from alpha_football.ui import manga as M, match_screen as MS, partido_visual as PV


def test_la_mancha_no_asoma_mientras_espera():
    e = TG.T.estado_carrera()
    _p, lado = TG.T._vivo(e)
    reloj = [pygame.time.get_ticks()]

    def anda():                                            # cada consulta gasta un poco, como en un PC ocupado
        reloj[0] += 3
        return reloj[0]
    with patch.object(PV, 'gol_listo', lambda *a: False), patch.object(pygame.time, 'get_ticks', anda):
        TG._abre_gol(e, lado)
        for _ in range(15):
            pygame.event.clear(); MS.render(TG.screen, e)
            assert e['sim_flash_goles'] and e['sim_gol_espera']
            esquina = [TG.screen.get_at((x, y))[:3] for x in range(8) for y in (0, 3, 40, 100, 300)]
            assert (17, 17, 17) not in esquina and min(map(sum, esquina)) > 600, esquina


def test_poligonos_en_dos_hilos():
    def dibujo():
        s = pygame.Surface((600, 400))
        M.poligono(s, [(20, 76), (392, 76), (304, 375), (20, 375)], (255, 255, 255))
        return pygame.image.tobytes(s, 'RGB')
    bien, sigue = dibujo(), [True]

    def otro():
        s = pygame.Surface((900, 900), pygame.SRCALPHA)
        while sigue[0]:
            M.poligono(s, [(0, 0), (800, 30), (600, 800), (300, 200), (30, 700)], (9, 9, 9, 255))
    hilo = threading.Thread(target=otro); hilo.start()
    try:
        fin = time.time() + 3
        while time.time() < fin:
            assert dibujo() == bien
    finally:
        sigue[0] = False; hilo.join()


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print('ok', nombre)
