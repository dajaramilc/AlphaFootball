"""Logos de las marcas parodia: todas tienen, ninguno se repite ni se corta, el mini se lee y salen rápido."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football.data.patrocinadores import MARCAS
from alpha_football.ui import logos_marcas as L
from alpha_football.ui.logos_fichas import FICHAS

NOMBRES = [m[0] for m in MARCAS]
MODOS = ('color', 'tinta_negra', 'tinta_blanca')
RAROS = ['Zapatería Doña Rosa', 'X', '', '   ', None, 1234, 'a;b,c_d @ñ', '\x00\n', '日本', '⚽ Fútbol', 'Ñ' * 80,
         'Marca Con Un Nombre Larguísimo Que No Cabe En Ningún Lado']


def pixeles(s):
    return pygame.image.tobytes(s, 'RGBA')


def test_todas_tienen_ficha_y_logo():
    assert set(NOMBRES) == set(FICHAS), set(NOMBRES) ^ set(FICHAS)
    for m in NOMBRES:
        for modo in MODOS:
            s = L._logo(m, 200, 80, modo)      # sin la red de seguridad de logo(): aquí un fallo debe verse
            assert s.get_size() == (200, 80)
            assert pygame.mask.from_surface(s, 60).count() > 200 * 80 * 0.04, (m, modo)


def test_tamano_exacto_y_nada_cortado():
    for m in NOMBRES:
        for ancho, alto in ((200, 80), (90, 90), (400, 50), (60, 120)):
            s = L._logo(m, ancho, alto, 'color')
            assert s.get_size() == (ancho, alto)
            borde = pygame.mask.from_surface(s, 200)
            toca = any(borde.get_at((x, y)) for x in range(ancho) for y in (0, alto - 1)) \
                or any(borde.get_at((x, y)) for y in range(alto) for x in (0, ancho - 1))
            assert not toca, (m, ancho, alto)


def test_no_hay_dos_identicos():
    for ancho, alto, modo in ((200, 80, 'color'), (200, 80, 'tinta_negra'), (18, 18, 'mini'), (110, 18, 'mini')):
        vistos = {}
        for m in NOMBRES:
            clave = pixeles(L.logo(m, ancho, alto, modo))
            assert clave not in vistos, (m, vistos.get(clave), modo, ancho)
            vistos[clave] = m


def test_una_tinta():
    for m in NOMBRES:
        for modo, valor in (('tinta_negra', 0), ('tinta_blanca', 255)):
            datos = pixeles(L.logo(m, 160, 60, modo))
            assert set(datos[0::4]) | set(datos[1::4]) | set(datos[2::4]) == {valor}, (m, modo)
            alfa = datos[3::4]
            assert min(alfa) == 0 and max(alfa) > 200, (m, modo)
        # el nombre no puede perderse dentro de un bloque macizo
        lleno = sum(1 for a in alfa if a > 200) / len(alfa)
        caja = L.logo(m, 160, 60, modo).get_bounding_rect(60)
        assert lleno * 160 * 60 / (caja.w * caja.h) < 0.93, (m, lleno)


def test_mini_legible():
    for m in NOMBRES:
        s = L._logo(m, 18, 18, 'mini')
        sobre_blanco = pygame.Surface((18, 18)); sobre_blanco.fill((255, 255, 255)); sobre_blanco.blit(s, (0, 0))
        tinta = sum(1 for x in range(18) for y in range(18) if min(sobre_blanco.get_at((x, y))[:3]) < 190)
        assert tinta >= 28, (m, tinta)
    # con sitio, el nombre entra; sin sitio, queda solo el símbolo
    assert L.logo('Adibas', 110, 18, 'mini').get_bounding_rect(60).w > 60
    assert L.logo('Adibas', 18, 18, 'mini').get_bounding_rect(60).w <= 18


def test_marcas_desconocidas():
    for m in RAROS:
        for modo in L.MODOS:
            s = L._logo('' if m is None else str(m), 150, 50, modo)
            assert s.get_size() == (150, 50) and pygame.mask.from_surface(s, 60).count() > 20, (m, modo)
    for ancho, alto in ((0, 0), (1, 1), (-5, 20), (3, 200), (1280, 4)):
        for modo in L.MODOS:
            assert L.logo('Adibas', ancho, alto, modo).get_size() == (max(1, ancho), max(1, alto))
    antes = pixeles(L.logo('Tienda Pepe', 150, 50))
    limpiar()
    assert antes == pixeles(L.logo('Tienda Pepe', 150, 50)), 'debe ser estable'
    assert antes != pixeles(L.logo('Tienda Pepa', 150, 50))
    assert L.logo('Adibas', 50, 50, 'inventado') is L.logo('Adibas', 50, 50, 'color')


def limpiar():
    for f in (L._logo, L._letras, L.dibujar, L._estilo):
        f.cache_clear()


def test_cache_y_tiempo():
    assert L.logo('Naik', 200, 80) is L.logo('Naik', 200, 80)
    inicio = time.process_time()
    for _ in range(2000):
        L.logo('Naik', 200, 80)
    assert (time.process_time() - inicio) / 2000 < 0.0001
    for clave in L.ARCHIVOS:
        L._fuente(clave)
    peor = (0, '')
    total = 0
    for m in NOMBRES + ['Tienda Pepe']:
        for ancho, alto, modo in ((240, 90, 'color'), (240, 90, 'tinta_blanca'), (110, 18, 'mini')):
            mejor = 9.0
            for _ in range(3):        # el mejor de tres: que otra tarea del PC no falsee la medida
                limpiar()
                t = time.process_time()
                L.logo(m, ancho, alto, modo)
                mejor = min(mejor, time.process_time() - t)
            peor = max(peor, (mejor, f'{m} {modo}'))
            total += mejor
    print(f"  peor {peor[0] * 1000:.1f} ms ({peor[1]}), media {total / (len(NOMBRES) + 1) / 3 * 1000:.1f} ms")
    assert peor[0] < 0.030, peor      # con holgura: la suite corre varias pruebas a la vez


if __name__ == '__main__':
    fallos = 0
    for nombre, prueba in list(globals().items()):
        if nombre.startswith('test_'):
            try:
                prueba()
                print('OK ', nombre)
            except AssertionError as e:
                fallos += 1
                print('MAL', nombre, e)
    sys.exit(1 if fallos else 0)
