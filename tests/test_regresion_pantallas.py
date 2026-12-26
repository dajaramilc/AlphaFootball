"""Regresiones de pantallas: CANCELAR deshace el estilo y la rueda del ratón desplaza las listas."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
random.seed(5)
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402


def cuadro(modulo, estado, *eventos):
    """Un cuadro con esos eventos (como en main.py: todo el que los pida en el cuadro ve los mismos)."""
    real = pygame.event.get
    pygame.event.get = lambda *a, **k: list(eventos)
    try:
        return modulo.render(screen, estado)
    finally:
        pygame.event.get = real


def tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0)


def test_cancelar_deshace_el_estilo():
    from alpha_football.ui import team_screen as T
    e = estado_carrera(); mi = e['mi_equipo']
    antes = mi.estilo_dt
    cuadro(T, e, tecla(pygame.K_EQUALS))
    assert mi.estilo_dt != antes
    assert cuadro(T, e, tecla(pygame.K_ESCAPE)) == 'league_screen'
    assert mi.estilo_dt == antes
    assert '_original_estilo' not in e
    print("  test_cancelar_deshace_el_estilo: OK")


def _rueda(modulo, estado, datos, por_fila=1):
    real = pygame.mouse.get_pos
    pygame.mouse.get_pos = lambda: modulo.R_LISTA.center if hasattr(modulo, 'R_LISTA') else (400, 400)
    try:
        def girar(boton):
            cuadro(modulo, estado, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=boton, pos=(400, 400)))
        for _ in range(3):
            girar(5)
        assert datos()['scroll'] == 3
        assert datos()['sel'] == 3 * por_fila                     # la selección queda a la vista
        girar(4)
        assert datos()['scroll'] == 2
    finally:
        pygame.mouse.get_pos = real


def test_rueda_desplaza_el_buscador():
    from alpha_football.ui import buscador_screen as B
    e = estado_carrera()
    cuadro(B, e)
    cuadro(B, e, tecla(pygame.K_RETURN))               # buscar sin filtros: lista larga
    assert len(e['busq_resultados']) > B.FILAS_VISIBLES + 3
    _rueda(B, e, lambda: e['busq'])
    print("  test_rueda_desplaza_el_buscador: OK")


def test_rueda_desplaza_favoritos():
    from alpha_football.ui import favoritos_screen as F
    from alpha_football import negociacion as N
    e = estado_carrera()
    for j, _club, _et in N.pool_buscador(e)[:(F.FILAS_VISIBLES + 6) * F.COLUMNAS]:
        N.alternar_favorito(e, j)
    cuadro(F, e)
    _rueda(F, e, lambda: e['fav'], F.COLUMNAS)               # tablero: la rueda baja una fila de tarjetas
    print("  test_rueda_desplaza_favoritos: OK")


if __name__ == '__main__':
    pruebas = [v for k, v in list(globals().items()) if k.startswith('test_') and callable(v)]
    fallos = 0
    for p in pruebas:
        try:
            p()
        except Exception as ex:
            fallos += 1
            print(f"  {p.__name__}: FAIL {type(ex).__name__}: {ex}")
    print(f"{len(pruebas) - fallos}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallos else 0)
