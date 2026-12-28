# -*- coding: utf-8 -*-
"""El control de volumen: barras que se tocan y se arrastran, silencio y la tarjeta de + y -."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import audio
from alpha_football.ui import options_screen as O, volumen as V

prefs, _guardar = {}, audio.guardar_preferencias
audio.guardar_preferencias = lambda d: prefs.update(d)


def _clic(e, pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    O.render(screen, e)


def test_tocar_las_barras_fija_el_nivel():
    e, r = {}, O.rects_opciones()
    for i in range(10):
        _clic(e, (int(r['barra'].x + (i + .5) * r['barra'].width / 10), r['barra'].centery))
        assert V.nivel(audio.CURRENT_VOLUME) == i + 1 and abs(prefs['volumen'] - (i + 1) / 10) < 1e-6
    _clic(e, (r['barra'].x + 1, r['barra'].centery)); assert audio.CURRENT_VOLUME == 0
    assert V.volumen_en(r['barra'], -50) == 0 and V.volumen_en(r['barra'], 2000) == 1


def test_arrastrar_sigue_al_raton_y_suelta():
    e, r = {}, O.rects_opciones()['barra']
    pulsado, pos, orig = [True], [(r.right - 2, 10)], (pygame.mouse.get_pressed, pygame.mouse.get_pos)
    pygame.mouse.get_pressed, pygame.mouse.get_pos = lambda *a: (pulsado[0], False, False), lambda: pos[0]
    try:
        _clic(e, (r.x + 20, r.centery)); assert audio.CURRENT_VOLUME == 1
        pulsado[0] = False; pygame.event.clear(); O.render(screen, e)
        assert prefs['volumen'] == 1 and 'opt_vol_arrastre' not in e
        pos[0] = (r.x + 40, r.centery); O.render(screen, e); assert audio.CURRENT_VOLUME == 1
    finally:
        pygame.mouse.get_pressed, pygame.mouse.get_pos = orig


def test_silenciar_y_devolver():
    e, r = {}, O.rects_opciones(); audio.set_volume(.7)
    _clic(e, r['mute'].center); assert audio.CURRENT_VOLUME == 0
    _clic(e, r['mute'].center); assert abs(audio.CURRENT_VOLUME - .7) < 1e-6
    _clic(e, r['menos'].center); assert V.nivel(audio.CURRENT_VOLUME) == 6
    _clic(e, r['mas'].center); assert V.nivel(audio.CURRENT_VOLUME) == 7


def test_nada_se_pisa():
    r = O.rects_opciones()
    for fila, k in O.FILAS_VOLUMEN:
        zonas = [r[k + q] for q in ('mute', 'menos', 'barra', 'mas')]
        assert all(r[fila].contains(z) for z in zonas) and O.R_VOLUMEN.contains(r[fila])
        assert all(a.right < b.left for a, b in zip(zonas, zonas[1:]))
    assert not r['volumen'].colliderect(r['efectos'])


def test_la_musica_y_los_efectos_van_aparte():
    e, r = {}, O.rects_opciones(); audio.set_volume(.7); audio.fijar_efectos(.4); O.sonidos.activar(True)
    b = r['ef_barra']
    _clic(e, (int(b.x + 8.5 * b.width / 10), b.centery))
    assert V.nivel(audio.EFFECTS_VOLUME) == 9 and abs(audio.CURRENT_VOLUME - .7) < 1e-6 and abs(prefs['volumen_efectos'] - .9) < 1e-6
    _clic(e, r['menos'].center)
    assert V.nivel(audio.CURRENT_VOLUME) == 6 and V.nivel(audio.EFFECTS_VOLUME) == 9
    _clic(e, r['ef_mute'].center); assert audio.EFFECTS_VOLUME == 0 and V.nivel(audio.CURRENT_VOLUME) == 6
    _clic(e, r['ef_mute'].center); assert V.nivel(audio.EFFECTS_VOLUME) == 9
    O.sonidos.activar(False); _clic(e, r['ef_mas'].center)            # apagados en Ajustes: subirlos los enciende
    assert O.sonidos.activos() and V.nivel(audio.EFFECTS_VOLUME) == 1 and prefs['sonidos']
    e['opt_foco'] = O.ITEMS_OPCIONES.index('efectos'); pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode='')); O.render(screen, e)
    assert V.nivel(audio.EFFECTS_VOLUME) == 2 and V.nivel(audio.CURRENT_VOLUME) == 6


def test_apagados_no_pierden_su_nivel_y_salir_arrastrando_lo_guarda():
    e, r = {}, O.rects_opciones(); audio.fijar_efectos(.8); O.sonidos.activar(False); e['last_non_zero_effects'] = .3
    _clic(e, r['ef_menos'].center); assert abs(audio.EFFECTS_VOLUME - .8) < 1e-6
    _clic(e, r['ef_mute'].center); assert abs(audio.EFFECTS_VOLUME - .8) < 1e-6 and O.sonidos.activos()
    e['opt_vol_arrastre'] = 'efectos'; audio.fijar_efectos(.9); O._elegir(e, 'volver')
    assert 'opt_vol_arrastre' not in e and abs(prefs['volumen_efectos'] - .9) < 1e-6


def test_mover_la_musica_no_arrastra_los_efectos():
    ruta, d = audio._PREFS_PATH, tempfile.TemporaryDirectory()
    audio._PREFS_PATH = os.path.join(d.name, 'preferencias.json')
    try:
        with open(audio._PREFS_PATH, 'w') as f:
            f.write('{"volumen": 0.7}')
        audio.aplicar_volumen_guardado(); audio.set_volume(0); _guardar({'volumen': 0.0})
        audio.fijar_efectos(.1); audio.aplicar_volumen_guardado()              # se cierra y se vuelve a abrir
        assert audio.CURRENT_VOLUME == 0 and abs(audio.EFFECTS_VOLUME - .7) < 1e-6
    finally:
        audio._PREFS_PATH = ruta; d.cleanup()


def test_quien_ya_jugaba_los_oye_igual():
    orig = audio.cargar_preferencias
    try:
        audio.cargar_preferencias = lambda: {'volumen': .3, 'volumen_efectos': None}
        audio.aplicar_volumen_guardado(); assert audio.CURRENT_VOLUME == audio.EFFECTS_VOLUME == .3
        audio.cargar_preferencias = lambda: {'volumen': .3, 'volumen_efectos': .8}
        audio.aplicar_volumen_guardado(); assert (audio.CURRENT_VOLUME, audio.EFFECTS_VOLUME) == (.3, .8)
    finally:
        audio.cargar_preferencias = orig


def test_la_tarjeta_sale_con_mas_y_se_va():
    import main                                     # aquí y no arriba: cambia la lectura de eventos de pygame
    e = {}; audio.set_volume(.5)
    assert not V.tarjeta(screen, e, .5)
    main.procesar_eventos_volumen(e, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PLUS, mod=0, unicode='+')])
    assert V.nivel(audio.CURRENT_VOLUME) == 6 and V.tarjeta(screen, e, audio.CURRENT_VOLUME)
    e['volumen_hasta'] = pygame.time.get_ticks()
    assert not V.tarjeta(screen, e, .6)


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f(); print(f"  {n}: OK")
    print("OK test_volumen")
