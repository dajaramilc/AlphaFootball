"""Pantalla del estadio: entradas, nombre, estadio ajeno, volver, ratón, teclado, control y quietud."""
import pygame

import test_control_pantallas as T
from alpha_football import estadios
from alpha_football.ui import ciudad_screen as CS, estadio_screen as ES, manga as M, prepartido_screen as P, prensa_overlay

NAV = T.NAV
prensa_overlay.activo = lambda *a: False
K = pygame


def ev(tipo, **kw):
    return pygame.event.Event(tipo, **kw)


def paso(e, *evs):
    d = T.cuadro(e, evs)
    if d:
        if d != e['current_screen']:
            e.pop('texto_activo', None)
        e['current_screen'] = d
    return d


def tecla(e, k, **kw):
    return paso(e, T.tecla(k, **kw))


def escribir(e, texto):
    for c in texto:
        paso(e, ev(K.KEYDOWN, key=0, mod=0, unicode=c, scancode=0))


def clic(e, pos):
    e['nav_raton'] = True
    return paso(e, ev(K.MOUSEBUTTONDOWN, button=1, pos=tuple(pos)), ev(K.MOUSEBUTTONUP, button=1, pos=tuple(pos)))


def abrir(nombre, e):
    NAV.reiniciar()
    e['current_screen'] = nombre
    paso(e)
    paso(e)
    assert e['current_screen'] == nombre, e['current_screen']
    return e


def desde_ciudad(**extra):
    e = abrir('ciudad_screen', T.carrera(ciudad_hora=14, animaciones=False, **extra))
    tecla(e, K.K_v)
    assert e['current_screen'] == 'estadio_screen'
    paso(e)
    return e


def test_ciudad_ida_y_vuelta():
    e = desde_ciudad()
    assert e['estadio_ver']['equipo'] is e['mi_equipo']
    tecla(e, K.K_ESCAPE)
    assert e['current_screen'] == 'ciudad_screen'
    paso(e)
    clic(e, CS.R_VER.center)
    assert e['current_screen'] == 'estadio_screen'
    paso(e)
    clic(e, pygame.Rect(M.R_VOLVER).center)
    assert e['current_screen'] == 'ciudad_screen'
    paso(e)
    clic(e, CS.R_VER.center)
    paso(e)
    clic(e, ES.R_CONSTRUIR.center)
    assert e['current_screen'] == 'ciudad_screen' and e['ciudad_sel'] == 'estadio'


def test_prepartido_ida_y_vuelta():
    for visita in (False, True):
        e = T.con_partido()
        e['animaciones'] = False
        local_mio = e['partido_actual'].local_id == e['mi_equipo'].id
        if visita == local_mio:         # se fuerza el otro lado
            p = e['partido_actual']
            p.local_id, p.visitante_id = p.visitante_id, p.local_id
        abrir('prepartido_screen', e)
        partido = e['partido_actual']
        tecla(e, K.K_v)
        assert e['current_screen'] == 'estadio_screen'
        assert e['estadio_ver']['equipo'].id == partido.local_id
        paso(e)
        if visita:                      # ajeno: ni editar ni construir
            for k in (K.K_r, K.K_RETURN):
                tecla(e, k)
                assert e['estadio_ver']['texto'] is None and not e.get('texto_activo')
            clic(e, ES.R_LETRERO.center)
            assert e['estadio_ver']['texto'] is None
            assert 'nombre' not in ES._controles(e, e['estadio_ver'])
        assert 'construir' not in ES._controles(e, e['estadio_ver'])
        tecla(e, K.K_ESCAPE)
        assert e['current_screen'] == 'prepartido_screen' and e['partido_actual'] is partido
    paso(e)
    clic(e, P.R_ESTADIO.center)
    assert e['current_screen'] == 'estadio_screen'


def test_nombre():
    e = desde_ciudad()
    mi, v = e['mi_equipo'], e['estadio_ver']
    antes = estadios.nombre(e, mi)
    marca = estadios.partes(e, mi)[0]

    def vaciar():
        for _ in range(estadios.MAX):
            tecla(e, K.K_BACKSPACE)

    tecla(e, K.K_r)
    assert v['texto'] is not None and e['texto_activo']
    vaciar()
    escribir(e, "Hm o 12345 rv")             # H, M, O, números y R se escriben
    assert v['texto'] == "Hm o 12345 rv" and e['current_screen'] == 'estadio_screen' and v['nivel'] is None
    tecla(e, K.K_ESCAPE)
    assert v['texto'] is None and estadios.nombre(e, mi) == antes and e['current_screen'] == 'estadio_screen'
    tecla(e, K.K_RETURN)
    vaciar()
    escribir(e, "x" * 40)
    assert len(v['texto']) == estadios.MAX
    if marca:
        vaciar()
        escribir(e, marca)
        tecla(e, K.K_RETURN)
        assert v['msg'][1] and v['texto'] is not None and estadios.nombre(e, mi) == antes
    vaciar()
    escribir(e, "La Caldera")
    tecla(e, K.K_RETURN)
    assert v['texto'] is None and not e['texto_activo'] and estadios.partes(e, mi)[1] == "La Caldera", v['msg']
    paso(e)
    clic(e, ES.R_ORIGINAL.center)
    assert estadios.partes(e, mi)[1] == estadios.original(e, mi)
    from alpha_football.ui import laminas
    foto = next(n for n in e['datos_carrera']['noticias'] if n.get('lamina') == 'estadio_vivo')
    assert laminas.foto(foto, 400, 260).get_size() == (400, 260)


def test_niveles_raton_teclado_control():
    e = desde_ciudad()
    v = e['estadio_ver']
    tecla(e, K.K_1)
    assert v['nivel'] == 1
    clic(e, ES.rect_nivel(5).center)
    assert v['nivel'] == 5
    g = v['giro']
    tecla(e, K.K_RIGHT)
    assert v['giro'] > g
    tecla(e, K.K_LEFT)
    tecla(e, K.K_LEFT)
    assert v['giro'] < g
    g = v['giro']
    a = ES.R_ESTADIO.center
    paso(e, ev(K.MOUSEBUTTONDOWN, button=1, pos=a))
    paso(e, ev(K.MOUSEMOTION, pos=(a[0] + 80, a[1]), rel=(80, 0), buttons=(1, 0, 0)))
    paso(e, ev(K.MOUSEBUTTONUP, button=1, pos=a))
    assert v['giro'] > g and v['arrastre'] is None
    # control: cruceta, A y B
    e['dispositivo'] = 'xbox'
    for _ in range(12):
        tecla(e, K.K_DOWN, mando='DPAD')
        if v['foco'] == 'n2':
            break
    tecla(e, K.K_RETURN, mando='A')
    assert v['nivel'] == 2
    v['foco'] = 'nombre'
    tecla(e, K.K_RETURN, mando='A')
    assert v['texto'] is not None and e.get('osk')
    tecla(e, K.K_ESCAPE)
    tecla(e, K.K_ESCAPE, mando='B')
    assert e['current_screen'] == 'ciudad_screen'


def test_quieto_y_animado():
    e = desde_ciudad()
    paso(e)
    a = T.screen.subsurface(ES.R_ESTADIO).copy()
    pygame.time.wait(120)
    paso(e)
    assert e['estadio_ver']['auto'] == 0
    assert pygame.image.tobytes(a, 'RGB') == pygame.image.tobytes(T.screen.subsurface(ES.R_ESTADIO).copy(), 'RGB')
    e['animaciones'] = True
    paso(e)
    pygame.time.wait(120)
    paso(e)
    assert e['estadio_ver']['auto'] > 0


def test_obra():
    from alpha_football import ciudad as C
    e = desde_ciudad()
    c = C.asegurar(e)
    c['nivel']['estadio'] = 2
    c['obras'] = [{'k': 'estadio', 'de': 2, 'a': 3, 'hechos': 10, 'total': 100}]
    C.revisar_jornada = lambda *a: None
    paso(e)
    assert e['current_screen'] == 'estadio_screen' and C.obra_de(e, 'estadio')


if __name__ == '__main__':
    fallos = 0
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            try:
                f()
                print('ok', nombre)
            except Exception:
                import traceback
                traceback.print_exc()
                print('FALLA', nombre)
                fallos += 1
    raise SystemExit(1 if fallos else 0)
