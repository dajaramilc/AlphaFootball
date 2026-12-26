"""Trofeos emergentes: metal de cada logro, la fila, el platino y que no estorben a la pantalla de abajo."""
import os
import sys
import tempfile
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(__file__), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import pygame

import test_auditoria_logica as A
from alpha_football import logros as G, noticias as N, save
from alpha_football.ui import manga as M, navegacion, save_slots_screen, trofeo_emergente as T

pygame.init()
screen = pygame.display.set_mode((1280, 720))


def estado(**extra):
    e = A._base('premier', 1)
    e.update(current_screen='league_screen', animaciones=True, **extra)
    G.logros(e)['revision'] = G._REVISION
    return e


def test_cada_logro_tiene_metal():
    assert set(G.METALES) == {x[0] for x in G.LOGROS} and set(G.METALES.values()) == set(G.NOMBRE_METAL)
    assert [i for i in G.METALES if G.metal(i) == 'platino'] == ['platino'] and G.LOGROS[-1][0] == 'platino'


def test_cola_y_orden():
    e = estado()
    antes = len(N.lista(e))
    G.desbloquear(e, 'manita')
    G.desbloquear(e, 'ascenso')
    G.desbloquear(e, 'manita')
    G.desbloquear(e, 'doblete', avisar=False)
    assert [(x['id'], x['metal']) for x in e['trofeos_cola']] == [('manita', 'bronce'), ('ascenso', 'plata')]
    assert len(N.lista(e)) == antes + 2
    T.dibujar(screen, e, 1000)
    assert e['trofeo_actual']['id'] == 'manita'
    T.dibujar(screen, e, 1000 + T.MS_VISIBLE)
    assert e['trofeo_actual']['id'] == 'manita'
    T.dibujar(screen, e, 1000 + T.MS_VISIBLE + T.MS_VIAJE + T.MS_HUECO)
    assert e['trofeo_actual']['id'] == 'ascenso' and not e['trofeos_cola']


def test_reconocidos_de_golpe_un_solo_aviso():
    e = estado()
    del G.logros(e)['revision']
    G.logros(e)['contadores']['victorias'] = 120
    nuevos = G.revisar(e)
    assert len(nuevos) >= 2 and len(e['trofeos_cola']) == 1
    assert e['trofeos_cola'][0]['titulo'] == f"{len(nuevos)} trofeos reconocidos"
    assert e['trofeos_cola'][0]['metal'] == 'plata'


def test_platino():
    e = estado()
    ids = [x[0] for x in G.LOGROS if x[0] != 'platino']
    for i in ids[:-1]:
        G.desbloquear(e, i, avisar=False)
    assert 'platino' not in G.logros(e)['obtenidos']
    G.desbloquear(e, ids[-1])
    assert 'platino' in G.logros(e)['obtenidos']
    assert [x['id'] for x in e['trofeos_cola']] == [ids[-1], 'platino']
    e = estado()                                             # partida con todo menos el platino
    for i in ids:
        G.logros(e)['obtenidos'][i] = {'temporada': 1, 'jornada': 1}
    assert G.revisar(e) == ['platino'] and e['trofeos_cola'][0]['metal'] == 'platino'


def test_no_se_guarda_en_la_partida():
    e = estado()
    G.desbloquear(e, 'manita')
    T.dibujar(screen, e, 1000)
    G.desbloquear(e, 'ascenso')
    with tempfile.TemporaryDirectory() as d:
        save.guardar_partida(save_slots_screen.estado_juego_actual(e), save.ruta_slot(1, d))     # A anula guardar_en_slot
        texto = open(save.ruta_slot(1, d), encoding='utf-8').read()
    assert 'datos_carrera' in texto and 'trofeos_cola' not in texto and 'trofeo_actual' not in texto


def test_espera_en_el_gol_penales_y_cinematicas():
    for tapa in ({'sim_flash_goles': 1}, {'sim_entrada': object()}, {'sim_tanda': object()},
                 {'sim_estado': 'finalizado', 'sim_penales_sel': [1]}):
        e = estado(**tapa)
        e['current_screen'] = 'match_screen'
        G.desbloquear(e, 'manita')
        assert T.actualizar(e, 1000) is None and T.actualizar(e, 60000) is None
        for k in tapa:
            e.pop(k)
        assert T.actualizar(e, 61000)['desde'] == 61000
    assert T.rect(e).y == T.BAJO_MARCADOR
    e['current_screen'] = 'momento_screen'
    assert T.actualizar(e, 61100) is None


def test_no_toca_teclas_ni_clics():
    e = estado()
    G.desbloquear(e, 'manita')
    navegacion.reiniciar()
    navegacion.empezar()
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(1100, 60)))
    blancos = list(navegacion.blancos())
    T.dibujar(screen, e, 1000)
    T.dibujar(screen, e, 2000)
    assert [x.type for x in pygame.event.get((pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN))] == [pygame.KEYDOWN,
                                                                                            pygame.MOUSEBUTTONDOWN]
    assert navegacion.blancos() == blancos


def _foto(e, ms):
    screen.fill((120, 30, 30))
    T.dibujar(screen, e, ms)
    return pygame.image.tobytes(screen, 'RGB')


def test_animaciones_apagadas_no_se_mueve():
    for animadas in (True, False):
        e = estado()
        e['animaciones'] = animadas
        G.desbloquear(e, 'manita')
        primero, quieto = _foto(e, 1000), _foto(e, 3000)
        assert (primero == quieto) != animadas
        fin = _foto(e, 1000 + T.MS_VISIBLE + 100)
        assert (fin == quieto) is False


def test_textos_largos_caben():
    for grande in (False, True):
        M.fijar_lectura(texto_grande=grande, daltonicos=grande)
        for i, titulo, desc in G.LOGROS:
            v = {'id': i, 'metal': G.metal(i), 'titulo': titulo, 'descripcion': desc}
            s = T._panel(v)
            assert s.get_height() <= 190 and s.get_width() == T.ANCHO + T.SOMBRA, (i, s.get_size())
            for t, px, est, n in ((titulo, 28, 'titulo', 2), (desc, 16, 'texto', 3)):
                ls, _p = M.lineas_que_caben(t, T.ANCHO - 118, px, est, n, 20 if n == 2 else 14)
                assert not ls[-1].endswith('…'), (i, ls)
    M.fijar_lectura(texto_grande=False, daltonicos=False)


def test_cuesta_menos_de_2_ms():
    e = estado()
    G.desbloquear(e, 'platino')
    T.dibujar(screen, e, 1000)
    T.dibujar(screen, e, 2000)
    t = time.perf_counter()
    for i in range(200):
        T.dibujar(screen, e, 2000 + i)
    assert (time.perf_counter() - t) / 200 < .002
    t = time.perf_counter()
    for i in range(200):                                    # con la copa girando
        T.dibujar(screen, e, 1250 + i * 2)
    assert (time.perf_counter() - t) / 200 < .002


def test_sonidos():
    from alpha_football import sonidos
    for metal in G.NOMBRE_METAL:
        ruta = sonidos.rutas.raiz_juego() / 'alpha_football' / 'assets' / 'sonidos' / f'trofeo_{metal}.wav'
        assert ruta.stat().st_size <= 90 * 1024


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f()
            print('ok', nombre)
