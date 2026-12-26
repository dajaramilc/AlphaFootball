"""v0.6.0.4: las teclas dibujadas, Espacio = botón rojo, 1 a 5 = secciones, K = ir a cualquier parte y guardar con S."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
import test_control_pantallas as T
import test_auditoria_logica as A
from alpha_football.ui import atajos, ayuda, league_screen as L, manga as M, navegacion as N, teclas

screen = T.screen


def carrera():
    e = A._base('premier', 1)
    e['animaciones'] = False
    e['datos_carrera']['aviso_mercado_visto'] = [1, '2026-07-01']
    return e


def tocar(e, k, uni='', mod=0):
    return T.cuadro(e, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=uni, scancode=0)])


def abrir(e, nombre):
    N.reiniciar(); e['current_screen'] = nombre
    T.cuadro(e); T.cuadro(e)


def sin_ventanas(e):
    """El hub sin los avisos del primer día."""
    abrir(e, 'league_screen')
    for _ in range(6):
        if not N.con_ventana():
            return
        tocar(e, pygame.K_ESCAPE); T.cuadro(e)
    raise AssertionError('no se cierra la ventana')


def test_partir_y_separar():
    assert teclas.partir("↑ ↓ RePág AvPág Rival") == (['↑', '↓', 'RePág', 'AvPág'], "Rival")
    assert teclas.partir("Flechas y Enter Elegir") == (['Flechas', 'Enter'], "Elegir")
    assert teclas.partir("Clic en un día Simular")[0] == [] and teclas.partir("Solo libres")[0] == []
    assert teclas.partir("[ ] Dibujo") == (['[', ']'], "Dibujo") and teclas.partir("- = Estilo") == (['-', '='], "Estilo")
    assert teclas.separar("VENDER (T)") == ("VENDER", 'T') and teclas.separar("CERRAR (ESC)") == ("CERRAR", 'Esc')
    assert teclas.separar("Uruguay (URU)") == ("Uruguay (URU)", '')


def test_la_barra_cabe_en_todas():
    """Ninguna tecla ni letrero se sale ni se monta sobre H y Esc, con teclado y con los dos controles."""
    puestas = []
    original = teclas.pista

    def anotar(s, ks, t, x, *a, **k):
        fin = original(s, ks, t, x, *a, **k)
        puestas.append((x, fin))
        return fin
    teclas.pista = anotar
    try:
        for disp in ('teclado', 'xbox', 'ps'):
            for nombre in atajos.ATAJOS:
                puestas.clear(); N.empezar()
                e = {'dispositivo': disp, 'mi_equipo': None}
                atajos.dibujar(screen, nombre, e)
                assert puestas, (disp, nombre)
                orden = sorted(puestas)
                assert orden[0][0] >= 0 and orden[-1][1] <= 1280, (disp, nombre, orden)
                assert all(a[1] < b[0] for a, b in zip(orden, orden[1:])), (disp, nombre, orden)
    finally:
        teclas.pista = original


def test_espacio_pulsa_el_rojo():
    e = carrera()
    sin_ventanas(e)
    r, t = N.boton_rojo(e, 'league_screen')
    assert r == L.R_JUGAR and t in ('JUGAR', 'CONTINUAR'), t
    tocar(e, pygame.K_RIGHT); tocar(e, pygame.K_DOWN)                   # con el foco en otro lado también
    destino = tocar(e, pygame.K_SPACE, ' ')
    assert destino or e.get('hub_avance'), 'Espacio juega'

    e = carrera()
    e['team_contexto'] = 'carrera'
    abrir(e, 'team_screen')
    tocar(e, pygame.K_DOWN)
    assert N.boton_rojo(e, 'team_screen')[1] == 'CONFIRMAR'
    assert tocar(e, pygame.K_SPACE, ' ') == 'league_screen', 'confirma la alineación'


def test_espacio_no_firma_ni_gasta():
    N.empezar(); M.boton(screen, (10, 10, 200, 40), "OFERTAR", principal=True)
    assert N.boton_rojo({}, 'plantilla_screen')
    for nombre in ('negociacion_screen', 'ofertas_dt_screen', 'contrato_dt_screen', 'despido_screen', 'historia_screen', 'ofertas_screen'):
        assert N.boton_rojo({}, nombre) is None, nombre
    assert N.boton_rojo({'texto_activo': True}, 'plantilla_screen') is None, 'escribiendo, el espacio es un espacio'
    M.boton(screen, (10, 60, 200, 40), "OTRO", principal=True)
    assert N.boton_rojo({}, 'plantilla_screen') is None, 'con dos rojos no adivina'
    N.modal(); M.boton(screen, (10, 60, 200, 40), "SEGURO", principal=True)
    assert N.boton_rojo({}, 'plantilla_screen')[1] == 'SEGURO', 'manda la ventana de encima'
    N.empezar(); M.boton(screen, (10, 10, 200, 40), "CONFIRMAR", activo=False, principal=True)
    assert N.boton_rojo({}, 'plantilla_screen') is None, 'apagado no se pulsa'


def test_secciones_y_saltos():
    e = carrera()
    sin_ventanas(e)
    for n, clave in enumerate(L.PESTANAS):
        tocar(e, pygame.K_1 + n, str(n + 1))
        assert e['hub_tab'] == clave, (n, e['hub_tab'])
    assert tocar(e, pygame.K_e, 'e') == 'team_screen' and e['team_contexto'] == 'carrera'
    abrir(e, 'league_screen')
    assert tocar(e, pygame.K_p, 'p') == 'plantilla_screen' and e['plantilla_tab'] == 'jugadores'
    from alpha_football.ui import salto_rapido as SR
    abrir(e, 'plantilla_screen')
    k = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_k, mod=0, unicode='k', scancode=0)
    e['texto_activo'] = True
    assert not SR.manejar_evento(e, k), 'escribiendo, la k es una letra'
    e['texto_activo'] = False
    assert SR.manejar_evento(e, k) and e['salto']['texto'] == ''
    assert SR.manejar_evento(e, k) and e['salto']['texto'] == 'k', 'ya abierto, se escribe'


def test_guardar_con_s():
    from alpha_football.ui import save_slots_screen as SS
    e, guardadas = carrera(), []
    sin_ventanas(e)
    original, SS.guardar_slot = SS.guardar_slot, lambda est, n: guardadas.append(n)
    try:
        e['slot_activo'] = None
        assert tocar(e, pygame.K_s, 's') == 'save_slots_screen' and not guardadas, 'sin casilla, a elegir'
        abrir(e, 'league_screen'); e['slot_activo'] = 2
        assert tocar(e, pygame.K_s, 's') is None and guardadas == [2] and 'casilla 2' in e['hub_toast'][0]
        SS.guardar_slot = lambda est, n: 1 / 0
        assert tocar(e, pygame.K_s, 's') is None and 'No se pudo' in e['hub_toast'][0]
    finally:
        SS.guardar_slot = original


def test_ayuda_con_todas_las_teclas():
    e = carrera()
    for nombre in ('team_screen', 'plantilla_screen', 'league_screen', 'cantera_screen'):
        abrir(e, nombre)
        e['ayuda_abierta'], e['ayuda_pagina'] = True, 0
        n = ayuda._paginas(len(ayuda.items(nombre, e)))
        for _ in range(n + 3):
            ayuda.manejar_evento(e, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode=''), nombre)
        assert e['ayuda_pagina'] == n, 'la última es la de las teclas'
        ayuda.dibujar(screen, nombre, e)
        assert e['ayuda_pagina'] == n
        e['ayuda_abierta'] = False


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
