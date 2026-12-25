# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Efectos de sonido de los menús
main.py llama a `eventos()` con lo que hizo el jugador en el cuadro y a `pantalla()` con lo que quedó dibujado; ninguna
pantalla tiene que pedir su sonido. Suenan al volumen del juego y se apagan en OPCIONES (preferencia 'sonidos').
Los .wav salen de herramientas/generar_sonidos.py.
El grito de gol lo pide el partido con `gol()`: hay tres, de herramientas/generar_goles.py.
"""
from __future__ import annotations

import logging
import random

import pygame

from alpha_football import rutas

logger = logging.getLogger(__name__)

NOMBRES = ('mover', 'elegir', 'entrar', 'volver', 'pestana')
GOLES = ('gol_tribuna', 'gol_estallido', 'gol_ronco')
FLECHAS = (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN)
ACEPTAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
ENTRE_PASOS = 55            # ms: con la flecha sostenida no se amontonan
MAX_CAMINO = 40

_sonidos: dict = {}
_v = {'activos': None, 'ultimo': -1000, 'encima': None, 'clave': None, 'camino': [], 'gol': None, 'canal_gol': None}


def activos() -> bool:
    if _v['activos'] is None:
        from alpha_football import audio
        _v['activos'] = bool(audio.cargar_preferencias().get('sonidos', True))
    return _v['activos']


def activar(si: bool) -> None:
    _v['activos'] = bool(si)


def tocar(nombre: str, fuerza: float = 1.0) -> bool:
    """Suena una vez. Nunca lanza: sin tarjeta de sonido el juego sigue callado."""
    try:
        from alpha_football import audio
        if not activos() or audio.CURRENT_VOLUME <= 0 or not pygame.mixer.get_init():
            return False
        if nombre not in _sonidos:
            ruta = rutas.raiz_juego() / 'alpha_football' / 'assets' / 'sonidos' / f'{nombre}.wav'
            _sonidos[nombre] = pygame.mixer.Sound(str(ruta))
        canal = pygame.mixer.find_channel()
        if canal is None:
            return False
        canal.set_volume(min(1.0, audio.CURRENT_VOLUME * fuerza))
        canal.play(_sonidos[nombre])
        if nombre in GOLES:
            _v['canal_gol'] = canal
        return True
    except Exception as e:
        logger.debug(f"No sonó «{nombre}»: {e}")
        return False


def gol(mio: bool = True) -> str:
    """La hinchada grita el gol: uno de los tres gritos, nunca el mismo dos veces seguidas. El del rival se oye más lejos."""
    callar_gol(150)
    _v['gol'] = random.choice([g for g in GOLES if g != _v['gol']])
    tocar(_v['gol'], 1.0 if mio else .5)
    return _v['gol']


def callar_gol(ms: int = 700) -> None:
    """El grito se apaga de a poco (se saltó la página del gol o el partido sigue)."""
    canal, _v['canal_gol'] = _v['canal_gol'], None
    try:
        if canal is not None and canal.get_sound() in [_sonidos.get(g) for g in GOLES]:
            canal.fadeout(ms)
    except Exception as e:
        logger.debug(f"No se pudo callar el gol: {e}")


def _paso(fuerza: float = 1.0) -> None:
    ahora = pygame.time.get_ticks()
    if ahora - _v['ultimo'] >= ENTRE_PASOS:
        _v['ultimo'] = ahora
        tocar('mover', fuerza)


def eventos(estado: dict, evs: list) -> None:
    """Moverse y elegir. Va con los eventos ya traducidos del control y antes de que la navegación los cambie."""
    from alpha_football.ui import navegacion
    try:
        blancos = navegacion.blancos()
        for ev in evs:
            if ev.type == pygame.KEYDOWN:
                pad = getattr(ev, 'mando', None)
                if pad in ('LB', 'RB'):
                    tocar('pestana')
                elif ev.key in FLECHAS:
                    _paso()
                elif ev.key in ACEPTAR and (pad or not (estado.get('texto_activo') and ev.key == pygame.K_SPACE)):
                    foco = navegacion.enfocado()
                    tocar('pestana' if foco and foco.get('pestana') and not estado.get('nav_raton') else 'elegir')
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                b = _bajo(blancos, ev.pos)
                if b is not None:
                    tocar('pestana' if b.get('pestana') else 'elegir')
            elif ev.type == pygame.MOUSEMOTION and any(getattr(ev, 'rel', (0, 0))):
                b = _bajo(blancos, ev.pos)
                rect = tuple(b['rect']) if b else None
                if rect != _v['encima']:
                    _v['encima'] = rect
                    if rect:
                        _paso(.55)
    except Exception as e:
        logger.debug(f"Sonidos del menú: {e}")


def _bajo(blancos: list, pos):
    """El botón más chico que está bajo `pos`."""
    hay = [b for b in blancos if b['rect'].collidepoint(pos)]
    return min(hay, key=lambda b: b['rect'].width * b['rect'].height) if hay else None


def pantalla(clave) -> None:
    """Tras dibujar: si cambió la pantalla (o se abrió o cerró una ventana), suena entrar o volver.
    `camino` son las que se dejaron atrás: regresar a una de ellas es volver."""
    antes, camino = _v['clave'], _v['camino']
    if clave == antes or not clave:
        return
    _v['clave'], _v['encima'] = clave, None
    if antes is None:                      # la primera pantalla del juego no avisa
        return
    if clave in camino:
        del camino[camino.index(clave):]
        tocar('volver')
    elif antes == clave[:-1] + '1':        # se cerró la ventana con la que se abrió el juego
        tocar('volver')
    else:
        camino.append(antes)
        del camino[:-MAX_CAMINO]
        tocar('entrar')


def reiniciar() -> None:
    """Olvida dónde se estaba (pruebas)."""
    _v.update(activos=None, ultimo=-1000, encima=None, clave=None, camino=[])
