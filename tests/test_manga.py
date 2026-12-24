# -*- coding: utf-8 -*-
"""Estilo Manga: contraste, textos que no se salen, transición que no estorba, y caras fijas y sin repetir."""
import os
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame

pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import aspecto, save
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402
from alpha_football.ui import manga as M, personajes as P, theme


def _luz(c):
    v = [x / 255 / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c[:3]]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def _contraste(a, b):
    a, b = sorted((_luz(a), _luz(b)), reverse=True)
    return (a + .05) / (b + .05)


def test_contraste_de_la_paleta():
    for texto, fondo in ((M.TINTA, M.PAPEL), (M.TINTA, M.TONO), (M.GRIS, M.PAPEL), (M.GRIS, M.TONO), (M.ROJO, M.PAPEL),
                         (M.PAPEL, M.ROJO), (M.GRIS_CLARO, M.TINTA), (M.ROJO_CLARO, M.TINTA)):
        assert _contraste(texto, fondo) >= 4.5, (texto, fondo)


def test_draw_text_se_lee_sobre_claro_y_oscuro():
    for fondo in (M.PAPEL, M.TINTA):
        for color in ('blanco', 'verde', 'dorado', 'azul', 'rojo'):
            screen.fill(fondo)
            theme.draw_text(screen, "HOLA", (100, 100), size='md', color=color)
            zona = screen.subsurface((100, 100, 60, 26))
            lejos = max(_contraste(zona.get_at((x, y)), fondo) for x in range(60) for y in range(26))
            assert lejos >= 4.5, (fondo, color)


def test_el_texto_nunca_se_sale():
    largo = "Borussia Mönchengladbach Parodia de los Últimos Días del Mercado"
    for ancho in (60, 140, 300):
        assert M.texto(screen, largo, (0, 0), 20, ancho=ancho).width <= ancho
        lineas, px = M.lineas_que_caben(largo, ancho, 40, 'titulo', 2, 14)
        assert len(lineas) <= 2 and all(M.fuente(px, 'titulo').size(x)[0] <= ancho for x in lineas)


def test_transicion_corta_y_apagable():
    M.empezar_transicion(screen, {'animaciones': True})
    assert M.dibujar_transicion(screen, 1000) and M.dibujar_transicion(screen, 1000 + M.MS_TRANSICION - 1)
    assert not M.dibujar_transicion(screen, 1000 + M.MS_TRANSICION)
    M.empezar_transicion(screen, {'animaciones': False})
    assert not M.dibujar_transicion(screen, 5000)


def test_figuras_de_una_liga_sin_caras_repetidas_y_fijas():
    equipos = estado_carrera('premier')['liga'].equipos
    e = {'datos_carrera': {}}
    figuras = [P.figura(eq) for eq in equipos]
    caras = {j.id: P.rasgos(j, P.salto(e, j, equipos)) for j in figuras}
    fijas = {j.id for j in figuras if aspecto.ficha(j)}          # con ficha llevan su peinado real, aunque coincidan
    peinados = [c['pelo'] for i, c in caras.items() if i not in fijas]
    ocupados = {caras[i]['pelo'] for i in fijas}
    assert len(set(peinados) - ocupados) == min(len(peinados), len(P.PEINADOS) - len(ocupados)), peinados
    for j in reversed(figuras):                             # en otro orden y otra vez: la misma cara
        assert P.rasgos(j, P.salto(e, j, equipos)) == caras[j.id]
    e['datos_carrera']['caras_salto'] = 'dañado'            # un guardado raro no rompe
    P.salto(e, figuras[0], equipos)


def test_busto_se_dibuja_una_vez():
    eq = estado_carrera('premier')['mi_equipo']
    j = P.figura(eq)
    assert P.busto(j, eq.nombre, 200) is P.busto(j, eq.nombre, 200)


if __name__ == '__main__':
    pruebas = [v for k, v in list(globals().items()) if k.startswith('test_') and callable(v)]
    mal = 0
    for t in pruebas:
        try:
            t()
            print(f"  {t.__name__}: OK")
        except Exception as ex:
            import traceback
            traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
            mal += 1
    print(f"\n{len(pruebas) - mal}/{len(pruebas)} tests pasaron")
    sys.exit(1 if mal else 0)
