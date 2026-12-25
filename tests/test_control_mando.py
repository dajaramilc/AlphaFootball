# -*- coding: utf-8 -*-
"""Control de juego (mapeo, conexión, repetición, zona muerta), foco por dirección, teclado en pantalla,
campos de texto y barra de atajos. Sin aparatos reales: los eventos se simulan."""
import sys, os, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import logging
logging.disable(logging.WARNING)
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
os.chdir(tempfile.mkdtemp())

from alpha_football import mando
from alpha_football.ui import navegacion as NAV, teclado_virtual as OSK, atajos
from alpha_football.ui.theme import draw_button


def E(tipo, **datos):
    return pygame.event.Event(tipo, **datos)


def tecla(k, uni='', **mas):
    return E(pygame.KEYDOWN, key=k, mod=0, unicode=uni, scancode=0, **mas)


class Aparato:
    """Un control simulado (hace de Controller y de Joystick)."""
    def __init__(self, iid, nombre):
        self.iid, self.nombre, self.cerrado = iid, nombre, False

    def get_instance_id(self): return self.iid
    def get_name(self): return self.nombre
    def as_joystick(self): return self
    def quit(self): self.cerrado = True


class SDL:
    def __init__(self, aparatos): self.aparatos = aparatos
    def init(self): pass
    def is_controller(self, i): return self.aparatos[i].nombre != 'genérico'
    def Controller(self, i): return self.aparatos[i]


XBOX, PS, GEN = Aparato(10, 'Xbox Series Controller'), Aparato(11, 'DualSense Wireless Controller'), Aparato(12, 'genérico')
mando._sdl = SDL([XBOX, PS, GEN])
pygame.joystick.Joystick = lambda i: [XBOX, PS, GEN][i]


def conectar(*indices):
    mando.reiniciar()
    e = {}
    mando.procesar([E(pygame.JOYDEVICEADDED, device_index=i) for i in indices], e, 'menu', ahora=0)
    return e


def boton(e, b, pantalla='league_screen', iid=10, ahora=0):
    return mando.procesar([E(pygame.CONTROLLERBUTTONDOWN, instance_id=iid, button=b),
                           E(pygame.CONTROLLERBUTTONUP, instance_id=iid, button=b)], e, pantalla, ahora=ahora)


def test_sin_control_no_toca_nada():
    mando.reiniciar()
    evs = [tecla(pygame.K_a, 'a'), E(pygame.MOUSEBUTTONDOWN, button=1, pos=(1, 1))]
    assert mando.procesar(list(evs), {}, 'menu', ahora=0) == evs
    assert mando.procesar([E(pygame.JOYBUTTONDOWN, instance_id=99, button=0)], {}, 'menu', ahora=0) == []
    assert not mando.hay_control()
    print("  test_sin_control_no_toca_nada: OK")


def test_mapeo_de_botones():
    e = conectar(0)
    esperado = {0: pygame.K_RETURN, 1: pygame.K_ESCAPE, 2: pygame.K_d, 3: pygame.K_h, 4: pygame.K_m,
                6: pygame.K_o, 11: pygame.K_UP, 12: pygame.K_DOWN, 13: pygame.K_LEFT, 14: pygame.K_RIGHT}
    for b, k in esperado.items():
        out = boton(e, b)
        assert [x.key for x in out] == [k], (b, out)
    assert [x.mando for x in boton(e, 9) + boton(e, 10)] == ['LB', 'RB']
    assert boton(e, 2, pantalla='plantilla_screen')[0].key == pygame.K_t      # X cambia con la pantalla
    assert boton(e, 2, pantalla='veredicto_screen') == []          # sin acción secundaria
    assert boton(e, 4, pantalla='options_screen') == []                       # ahí M silencia la música
    # gatillos: RePág / AvPág
    for eje, k in ((4, pygame.K_PAGEUP), (5, pygame.K_PAGEDOWN)):
        out = mando.procesar([E(pygame.CONTROLLERAXISMOTION, instance_id=10, axis=eje, value=32000)], e, 'menu', ahora=0)
        assert [x.key for x in out] == [k]
        mando.procesar([E(pygame.CONTROLLERAXISMOTION, instance_id=10, axis=eje, value=0)], e, 'menu', ahora=0)
    for eje, k in ((4, pygame.K_n), (5, pygame.K_c)):              # en el hub los gatillos son atajos
        out = mando.procesar([E(pygame.CONTROLLERAXISMOTION, instance_id=10, axis=eje, value=32000)], e,
                             'league_screen', ahora=0)
        assert [x.key for x in out] == [k]
        mando.procesar([E(pygame.CONTROLLERAXISMOTION, instance_id=10, axis=eje, value=0)], e, 'menu', ahora=0)
    # el mismo aparato también emite eventos de joystick: no se repiten
    assert mando.procesar([E(pygame.JOYBUTTONDOWN, instance_id=10, button=0)], e, 'menu', ahora=0) == []
    print("  test_mapeo_de_botones: OK")


def test_joystick_generico():
    e = conectar(2)
    out = mando.procesar([E(pygame.JOYBUTTONDOWN, instance_id=12, button=1),
                          E(pygame.JOYHATMOTION, instance_id=12, hat=0, value=(0, 1))], e, 'menu', ahora=0)
    assert [x.key for x in out] == [pygame.K_ESCAPE, pygame.K_UP]
    out = mando.procesar([E(pygame.JOYAXISMOTION, instance_id=12, axis=0, value=-0.9)], e, 'menu', ahora=0)
    assert pygame.K_LEFT in [x.key for x in out]
    print("  test_joystick_generico: OK")


def test_zona_muerta_y_repeticion():
    e = conectar(0)
    mover = lambda v, t: [x.key for x in mando.procesar(
        [E(pygame.CONTROLLERAXISMOTION, instance_id=10, axis=1, value=int(v * 32767))] if v is not None else [],
        e, 'menu', ahora=t)]
    assert mover(0.3, 0) == []                      # zona muerta
    assert mover(0.9, 10) == [pygame.K_DOWN]
    assert mover(0.8, 20) == []                     # sigue empujada: no repite todavía
    assert mover(None, 10 + mando.ESPERA_REPETIR) == [pygame.K_DOWN]
    assert mover(None, 10 + mando.ESPERA_REPETIR + mando.CADA_REPETIR) == [pygame.K_DOWN]
    assert mover(0.0, 900) == [] and mover(None, 2000) == []
    print("  test_zona_muerta_y_repeticion: OK")


def test_conectar_y_desconectar():
    e = conectar(0, 1)
    assert mando.hay_control()
    boton(e, 0, iid=11); assert e['dispositivo'] == 'ps'
    boton(e, 0, iid=10); assert e['dispositivo'] == 'xbox'
    mando.procesar([tecla(pygame.K_a, 'a')], e, 'menu', ahora=0); assert e['dispositivo'] == 'teclado'
    mando.procesar([E(pygame.CONTROLLERBUTTONDOWN, instance_id=10, button=12)], e, 'menu', ahora=0)
    out = mando.procesar([E(pygame.JOYDEVICEREMOVED, instance_id=10),
                          E(pygame.JOYDEVICEREMOVED, instance_id=11)], e, 'menu', ahora=5000)
    assert out == [] and not mando.hay_control() and XBOX.cerrado     # al quitarlo deja de repetir
    assert boton(e, 0) == []
    print("  test_conectar_y_desconectar: OK")


# ---------------------------------------------------------------- foco por dirección
R = {'a': pygame.Rect(100, 100, 100, 40), 'b': pygame.Rect(300, 100, 100, 40),
     'c': pygame.Rect(100, 200, 100, 40), 'd': pygame.Rect(300, 200, 100, 40),
     'CONTINUAR': pygame.Rect(200, 400, 100, 40)}


def dibujar(e, rects=R, extra=None, pantalla='x'):
    NAV.empezar()
    for t, r in rects.items():
        draw_button(screen, r, t, False)
    if extra:
        extra()
    NAV.terminar(screen, e, pantalla)


def test_foco_espacial_y_memoria():
    NAV.reiniciar(); e = {}
    dibujar(e)
    assert NAV.enfocado()['texto'] == 'CONTINUAR'                  # arranca en la acción principal
    mover = lambda k: (NAV.procesar(e, [tecla(k)], 'x'), dibujar(e), NAV.enfocado()['texto'])[2]
    assert mover(pygame.K_UP) in ('c', 'd')
    ir = {pygame.K_LEFT: 'c', pygame.K_UP: 'a', pygame.K_RIGHT: 'b', pygame.K_DOWN: 'd'}
    for k, t in ir.items():
        assert mover(k) == t, (k, t, NAV.enfocado()['texto'])
    out = NAV.procesar(e, [tecla(pygame.K_RETURN)], 'x')
    assert out[0].type == pygame.MOUSEBUTTONDOWN and out[0].pos == R['d'].center
    out = NAV.procesar(e, [tecla(pygame.K_RIGHT)], 'x')            # nada más allá: la tecla sigue
    assert out[0].type == pygame.KEYDOWN
    dibujar(e, {'z': pygame.Rect(0, 0, 10, 10)}, pantalla='y')     # otra pantalla…
    dibujar(e)                                                     # …y vuelta: se recuerda el foco
    assert NAV.enfocado()['texto'] == 'd'
    print("  test_foco_espacial_y_memoria: OK")


def test_raton_y_dialogo():
    NAV.reiniciar(); e = {}
    dibujar(e)
    NAV.procesar(e, [E(pygame.MOUSEMOTION, pos=(5, 5), rel=(3, 0), buttons=(0, 0, 0))], 'x')
    assert e['nav_raton']
    assert NAV.procesar(e, [tecla(pygame.K_RETURN)], 'x')[0].type == pygame.KEYDOWN   # con mouse, Enter como antes
    NAV.procesar(e, [E(pygame.MOUSEBUTTONDOWN, button=1, pos=R['b'].center)], 'x')
    NAV.procesar(e, [tecla(pygame.K_DOWN)], 'x')                   # la 1ª flecha solo vuelve a mostrar el foco
    assert not e['nav_raton'] and NAV.enfocado()['texto'] == 'b'
    dibujar(e)

    def aviso():
        NAV.modal()
        draw_button(screen, pygame.Rect(500, 500, 100, 40), 'ACEPTAR', False)
    dibujar(e, extra=aviso)
    assert [b['texto'] for b in NAV.blancos()] == ['ACEPTAR']      # el diálogo captura el foco
    assert NAV.procesar(e, [tecla(pygame.K_ESCAPE)], 'x')[0].key == pygame.K_ESCAPE
    dibujar(e)
    assert NAV.enfocado()['texto'] == 'b'                          # al cerrarlo, donde estaba
    print("  test_raton_y_dialogo: OK")


def test_lb_rb_cambian_de_pestana():
    NAV.reiniciar(); e = {}

    def tabs():
        for i, t in enumerate(('uno', 'dos', 'tres')):
            NAV.registrar((i * 100, 600, 90, 30), t, pestana='p', activa=i == 0)
    dibujar(e, extra=tabs)
    lb = lambda m: NAV.procesar(e, [tecla(pygame.K_UNKNOWN, mando=m)], 'x')[0]
    assert lb('RB').pos == (145, 615) and lb('LB').pos == (245, 615)
    dibujar(e)                                                     # sin pestañas: pasan a ← →
    assert lb('LB').key == pygame.K_LEFT and lb('RB').key == pygame.K_RIGHT
    print("  test_lb_rb_cambian_de_pestana: OK")


# ---------------------------------------------------------------- campos de texto
def test_campo_de_texto_no_dispara_atajos():
    import main
    pygame.event.get = main._original_event_get
    e = {'mi_equipo': object(), 'current_screen': 'league_screen', 'texto_activo': True}
    evs = [tecla(pygame.K_h, 'h'), tecla(pygame.K_m, 'm'), tecla(pygame.K_o, 'o')]
    assert main.filtrar_eventos_ayuda(e, list(evs)) == evs and not e.get('ayuda_abierta')
    assert main.procesar_atajos_globales(e, list(evs)) == evs and e['current_screen'] == 'league_screen'
    # Espacio y Enter llegan al campo aunque haya un botón con foco
    NAV.reiniciar()
    dibujar(e, extra=lambda: NAV.registrar((0, 0, 50, 20), campo='texto', principal=True))
    out = NAV.procesar(e, [tecla(pygame.K_SPACE, ' '), tecla(pygame.K_a, 'a')], 'x')
    assert [x.type for x in out] == [pygame.KEYDOWN] * 2
    print("  test_campo_de_texto_no_dispara_atajos: OK")


def test_teclado_en_pantalla():
    NAV.reiniciar(); e = {'current_screen': 'x'}
    campo = lambda: NAV.registrar((10, 10, 200, 30), campo='texto', ok_enter=True, principal=True)
    dibujar(e, {}, campo)
    A = tecla(pygame.K_RETURN, mando='A')
    assert OSK.procesar(e, [A], 'x') == [A] and e['osk']['tipo'] == 'texto'     # A abre y activa el campo
    pulsa = lambda m: OSK.procesar(e, [tecla(pygame.K_UNKNOWN, mando=m)], 'x')
    escrito = ''
    for m in ('ABAJO', 'A', 'DERECHA', 'A', 'Y', 'A'):
        escrito += ''.join(x.unicode for x in pulsa(m))
    assert escrito == 'Qw W', repr(escrito)
    assert pulsa('X')[0].key == pygame.K_BACKSPACE
    out = pulsa('START')
    assert out[0].key == pygame.K_RETURN and 'osk' not in e
    OSK.abrir(e, 'num'); e['osk']['pantalla'] = 'x'
    assert pulsa('A')[0].unicode == '1'
    assert pulsa('B') == [] and 'osk' not in e                                  # B cierra sin salir
    # un clic en una tecla escribe; el teclado real cierra el de pantalla
    OSK.abrir(e, 'num'); e['osk']['pantalla'] = 'x'
    nueve = OSK.rejilla('num')[2][2][1]
    assert OSK.procesar(e, [E(pygame.MOUSEBUTTONDOWN, button=1, pos=nueve.center)], 'x')[0].unicode == '9'
    OSK.dibujar(screen, e)
    assert OSK.procesar(e, [tecla(pygame.K_5, '5')], 'x')[0].unicode == '5' and 'osk' not in e
    # montos: X abre el teclado numérico
    e['neg'] = {'etapa': 'club'}
    assert OSK.procesar(e, [tecla(pygame.K_f, mando='X')], 'negociacion_screen') == [] and e['osk']['tipo'] == 'num'
    print("  test_teclado_en_pantalla: OK")


def test_nombre_del_dt_con_control():
    """De punta a punta: en el alta, A sobre el nombre abre el teclado y lo escrito queda."""
    from alpha_football.ui import menu as M
    from alpha_football.ui.menu import load_league_teams
    import main
    pygame.event.get = main._custom_event_get
    liga = load_league_teams('premier')
    e = {'menu_step': 'dt_setup', 'selected_liga_obj': liga, 'pending_equipo': liga.equipos[0],
         'current_screen': 'menu'}
    NAV.reiniciar()

    def cuadro(evs):
        evs = OSK.procesar(e, list(evs), 'menu')
        main._cached_frame_events = NAV.procesar(e, evs, 'menu')
        NAV.empezar(); M.render(screen, e); NAV.terminar(screen, e, 'menu')
    cuadro([]); cuadro([])
    cuadro([tecla(pygame.K_RETURN, mando='A')])
    assert e.get('osk'), 'no abrió el teclado'
    cuadro([tecla(pygame.K_RETURN, mando='A')])                    # escribe la 1ª tecla: «1»
    cuadro([tecla(pygame.K_DOWN, mando='ABAJO')]); cuadro([tecla(pygame.K_RETURN, mando='A')])
    assert e['dt_nombre'] == '1Q', e.get('dt_nombre')
    cuadro([tecla(pygame.K_ESCAPE, mando='B')])
    assert not e.get('osk') and e['menu_step'] == 'dt_setup'
    cuadro([tecla(pygame.K_ESCAPE, mando='B')])
    assert e['menu_step'] == 'select_team'
    print("  test_nombre_del_dt_con_control: OK")


def test_barra_segun_el_dispositivo():
    e = {'dispositivo': 'teclado'}
    assert atajos.texto('plantilla_screen', e).startswith('Enter Ficha · X Comparar')
    e['dispositivo'] = 'xbox'
    t = atajos.texto('plantilla_screen', e)
    assert t.startswith('A Elegir · B Volver · X Transferible') and t.endswith('Y Ayuda'), t
    e['dispositivo'] = 'ps'
    t = atajos.texto('plantilla_screen', e)
    assert t.startswith('Cruz Elegir · Círculo Volver · Cuadrado Transferible') and 'Triángulo Ayuda' in t, t
    print("  test_barra_segun_el_dispositivo: OK")


if __name__ == '__main__':
    for _n, _f in list(globals().items()):
        if _n.startswith('test_') and callable(_f):
            _f()
    print("OK test_control_mando")
