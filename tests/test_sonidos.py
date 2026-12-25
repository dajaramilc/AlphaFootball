"""Efectos de sonido de los menús: cuál suena con cada gesto, que siguen el volumen y que se pueden apagar."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import audio, rutas, sonidos as S
from alpha_football.ui import navegacion as N, options_screen as O

guardado = {}
audio.guardar_preferencias = lambda p: guardado.update(p)
audio.cargar_preferencias = lambda: {**audio._PREFS_DEFECTO, **guardado}
oidos = []
_tocar = S.tocar


def limpio():
    S.reiniciar(); N.reiniciar(); guardado.clear(); oidos.clear()
    S.tocar = lambda n, fuerza=1.0: oidos.append(n) or True


def tecla(k, **d):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', **d)


def dibujar(estado, *botones, pantalla='a'):
    N.empezar()
    for rect, datos in botones:
        N.registrar(rect, 'X', **datos)
    N.terminar(screen, estado, pantalla)


def test_archivos():
    for n in S.NOMBRES:
        s = pygame.mixer.Sound(str(rutas.raiz_juego() / 'alpha_football/assets/sonidos' / f'{n}.wav'))
        assert .03 < s.get_length() < .5, (n, s.get_length())


def test_cada_gesto_suena():
    limpio(); e = {}
    dibujar(e, ((10, 10, 100, 40), {}), ((200, 10, 100, 40), {'pestana': 'g'}))
    S.eventos(e, [tecla(pygame.K_DOWN)]); assert oidos == ['mover'], oidos
    S.eventos(e, [tecla(pygame.K_DOWN)]); assert oidos == ['mover'], 'con la flecha sostenida no se amontonan'
    oidos.clear(); S.eventos(e, [tecla(pygame.K_RETURN)]); assert oidos == ['elegir'], oidos
    oidos.clear(); S.eventos(e, [tecla(pygame.K_LEFT, mando='LB')]); assert oidos == ['pestana'], oidos
    clic = lambda pos: pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)
    oidos.clear(); S.eventos(e, [clic((20, 20)), clic((210, 20)), clic((600, 600))])
    assert oidos == ['elegir', 'pestana'], oidos


def test_el_raton_suena_al_llegar_a_un_boton():
    limpio(); e = {}
    dibujar(e, ((10, 10, 100, 40), {}))
    mover = lambda pos: pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(1, 0), buttons=(0, 0, 0))
    S.eventos(e, [mover((20, 20)), mover((30, 20)), mover((40, 20))]); assert oidos == ['mover'], oidos


def test_escribir_un_espacio_no_suena():
    limpio(); S.eventos({'texto_activo': True}, [tecla(pygame.K_SPACE), tecla(pygame.K_a)]); assert oidos == [], oidos


def test_entrar_y_volver():
    limpio()
    for c in ('menu||0', 'menu||0', 'hub||0', 'finanzas||0', 'finanzas||1', 'finanzas||0', 'hub||0', 'menu||0', 'hub||0'):
        S.pantalla(c)
    assert oidos == ['entrar', 'entrar', 'entrar', 'volver', 'volver', 'volver', 'entrar'], oidos
    limpio(); S.pantalla('menu||1'); S.pantalla('menu||0')
    assert oidos == ['volver'], 'cerrar el aviso con el que abre el juego'


def test_volumen_y_apagado():
    limpio(); S.tocar = _tocar; antes = audio.CURRENT_VOLUME
    try:
        audio.CURRENT_VOLUME = .5; assert S.tocar('mover')
        audio.CURRENT_VOLUME = 0; assert not S.tocar('mover'), 'silenciado, nada suena'
        audio.CURRENT_VOLUME = .5
        O._alternar({}, 'sonidos'); assert guardado == {'sonidos': False} and not S.tocar('mover')
        S.reiniciar(); assert not S.tocar('mover'), 'se recuerda al volver a abrir'
        O._alternar({}, 'sonidos'); assert guardado == {'sonidos': True} and S.tocar('mover')
        assert not S.tocar('no_existe')
    finally:
        audio.CURRENT_VOLUME = antes


def test_el_gol_no_se_repite():
    limpio()
    salen = [S.gol() for _ in range(40)]
    assert set(salen) == set(S.GOLES) and all(a != b for a, b in zip(salen, salen[1:])), salen
    assert oidos == salen, oidos
    S.callar_gol()
    for n in S.GOLES:
        s = pygame.mixer.Sound(str(rutas.raiz_juego() / 'alpha_football/assets/sonidos' / f'{n}.wav'))
        assert 4 < s.get_length() < 8, (n, s.get_length())


def test_opciones_cabe():
    r = O.rects_opciones(); cajas = [r[c] for c, _t, _d in O.AJUSTES]
    assert 'sonidos' in O.ITEMS_OPCIONES
    assert all(b.top - a.bottom >= 40 for a, b in zip(cajas, cajas[1:])) and cajas[-1].bottom + 34 <= r['lectura'].bottom
    pygame.event.clear(); O.render(screen, {})
    if os.environ.get('CAPTURA'):
        pygame.image.save(screen, os.environ['CAPTURA'])


if __name__ == '__main__':
    fallas = 0
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in pruebas:
        try:
            t(); print(f"  {t.__name__}: OK")
        except Exception:
            fallas += 1
            import traceback; traceback.print_exc()
    print(f"{len(pruebas) - fallas}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallas else 0)
