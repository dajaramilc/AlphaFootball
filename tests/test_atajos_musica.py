"""Los atajos de la música: se anuncian en Opciones y en la ayuda, y hacen lo que dicen en cada pantalla."""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import test_control_pantallas as T   # noqa: E402 (arma pygame)
import pygame
import main
from alpha_football import audio
from alpha_football.ui import atajos, ayuda, options_screen as O, teclas


def _s(mod):
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s, mod=mod, unicode='', scancode=0)


def _cuenta(hacer):
    antes, veces = audio.next_track, []
    audio.next_track = lambda *a, **k: veces.append(1)
    try:
        hacer()
    finally:
        audio.next_track = antes
    return len(veces)


def test_se_anuncian():
    todas = {k for ks, _t in O.ATAJOS_MUSICA for k in ks}
    assert todas == {'+', '−', 'Ctrl+S', 'M'} and all(teclas.es_tecla(k) for k in todas)
    en_barra = {k for ks, _t in (teclas.partir(p) for p in atajos.ATAJOS['options_screen'].split(' · ')) for k in ks}
    assert todas <= en_barra, en_barra
    assert {'+', '−', 'Ctrl+S'} <= {k for ks, _t in ayuda.SIEMPRE for k in ks}


def test_opciones_cambia_de_cancion():
    e = T.abrir('options_screen', T.con_partido())
    def pulsar(mod):
        T.cuadro(e, [_s(mod)])
    assert _cuenta(lambda: pulsar(pygame.KMOD_LCTRL)) == 1
    assert _cuenta(lambda: pulsar(pygame.KMOD_LSHIFT)) == 1
    assert _cuenta(lambda: pulsar(0)) == 0


def test_el_editor_guarda_con_ctrl_s():
    ev = _s(pygame.KMOD_LCTRL)
    assert _cuenta(lambda: main.procesar_eventos_volumen({'current_screen': 'edit_screen'}, [ev])) == 0
    assert main.procesar_eventos_volumen({'current_screen': 'edit_screen'}, [ev]) == []
    assert _cuenta(lambda: main.procesar_eventos_volumen({'current_screen': 'league_screen'}, [ev])) == 1


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print(f"  {n}: OK")
    print("OK test_atajos_musica")
