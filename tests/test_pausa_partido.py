"""Pausa manual del partido en vivo (tecla P): reloj, gol congelado, táctica y dónde no aplica."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame

from test_presentacion_v410 import MS, screen, estado_carrera, key, click, _vivo, _avanzar, _inyectar
from alpha_football.ui import partido_visual as PV


def pulsar(e, k):
    key(k); MS.render(screen, e)


def cuadros(e, n=4, ms=200):
    for _ in range(n):
        pygame.time.wait(ms); pygame.event.clear(); MS.render(screen, e)


def _gol(e, lado, minuto=5):
    ctx = e['sim_ctx']; j = ctx.en_cancha[lado][9]
    _inyectar(e, {'minuto': minuto, 'tipo': 'gol', 'lado': lado, 'equipo_id': ctx.ids_equipo[lado], 'jugador': j,
                  'jugador_id': j.id, 'asistente': None, 'defensor': None, 'penal': False, 'detalle': 'gol'})
    while e['sim_minuto'] < minuto:
        e['sim_last_tick'] = -10**9; e['sim_pausa_hasta'] = 0; e['sim_flash_goles'] = 0
        e.pop('sim_cambio_forzado', None); pygame.event.clear(); MS.render(screen, e)
    assert e['sim_flash_goles'] == 1


def test_p_detiene_y_reanuda_sin_saltos():
    e = estado_carrera(); _vivo(e); _avanzar(e, 3)
    e['sim_pausa_hasta'] = 0; e['sim_flash_goles'] = 0; e['sim_avisos_cola'] = []
    e['sim_eventos'] = [x for x in e['sim_eventos'] if x['minuto'] <= 3]
    e['sim_speed'] = 400; e['sim_last_tick'] = pygame.time.get_ticks()
    pulsar(e, pygame.K_p)
    assert e['sim_pausado']
    m = e['sim_minuto']; cuadros(e)                      # 800 ms: el doble de un minuto de juego
    assert e['sim_minuto'] == m
    pulsar(e, pygame.K_p)
    assert not e['sim_pausado']
    pygame.event.clear(); MS.render(screen, e)
    assert e['sim_minuto'] == m                          # el tiempo en pausa no se cobra
    cuadros(e, 1, 450)
    assert e['sim_minuto'] == m + 1
    print("  test_p_detiene_y_reanuda_sin_saltos: OK")


def test_pausa_durante_un_gol():
    e = estado_carrera(); _, lado = _vivo(e); _gol(e, lado)
    pulsar(e, pygame.K_p)
    m, queda = e['sim_minuto'], e['sim_pausa_hasta'] - pygame.time.get_ticks()
    visto = pygame.time.get_ticks() - e['sim_gol_desde']
    cuadros(e)
    pulsar(e, pygame.K_SPACE); click((640, 600)); MS.render(screen, e)     # ni Espacio ni un clic lo saltan
    assert e['sim_pausado'] and e['sim_flash_goles'] == 1 and e['sim_minuto'] == m
    assert abs((e['sim_pausa_hasta'] - pygame.time.get_ticks()) - queda) < 150
    assert abs((pygame.time.get_ticks() - e['sim_gol_desde']) - visto) < 150
    pulsar(e, pygame.K_RETURN)                           # Enter reanuda, no salta el gol
    assert not e['sim_pausado'] and e['sim_flash_goles'] == 1
    print("  test_pausa_durante_un_gol: OK")


def test_clic_en_el_cartel_y_captura():
    e = estado_carrera(); _vivo(e); _avanzar(e, 3)
    e['sim_pausa_hasta'] = 0; e['sim_flash_goles'] = 0
    pulsar(e, pygame.K_p); cuadros(e, 1, 20)
    destino = os.environ.get('CAPTURA_PAUSA')
    if destino:
        pygame.image.save(screen, destino)
    click(PV.R_PAUSA.center); MS.render(screen, e)
    assert not e['sim_pausado']
    print("  test_clic_en_el_cartel_y_captura: OK")


def test_tactica_y_rival_en_pausa():
    e = estado_carrera(); _, lado = _vivo(e); _gol(e, lado)     # también sobre un gol congelado
    pulsar(e, pygame.K_p); m = e['sim_minuto']
    pulsar(e, pygame.K_t)
    assert e['sim_tactico_abierto'] and e['sim_pausado']
    pulsar(e, pygame.K_p)                                # dentro de la dirección P no toca la pausa
    assert e['sim_pausado']
    e['sim_tactico_abierto'] = False
    pulsar(e, pygame.K_r)
    assert e['sim_rival_abierto']
    pulsar(e, pygame.K_RETURN)                           # Enter cierra el rival a la primera
    assert not e['sim_rival_abierto'] and e['sim_pausado']
    pulsar(e, pygame.K_v); cuadros(e, 2)
    assert e['sim_minuto'] == m and e['sim_flash_goles'] == 1
    print("  test_tactica_y_rival_en_pausa: OK")


def test_no_pausa_en_el_descanso():
    e = estado_carrera(); _vivo(e); _avanzar(e, 45)
    assert e['sim_estado'] == 'medio_tiempo'
    e['sim_pausa_hasta'] = 0; e['sim_flash_goles'] = 0; e['sim_avisos_cola'] = []
    pulsar(e, pygame.K_p)
    assert not e.get('sim_pausado')
    assert 'sim_pausado' in MS._CLAVES_SIM
    print("  test_no_pausa_en_el_descanso: OK")


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f) and f.__module__ == __name__:
            f()
