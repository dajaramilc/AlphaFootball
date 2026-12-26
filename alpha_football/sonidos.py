# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Efectos de sonido de los menús
main.py llama a `eventos()` con lo que hizo el jugador en el cuadro y a `pantalla()` con lo que quedó dibujado; ninguna
pantalla tiene que pedir su sonido. Suenan al volumen del juego y se apagan en OPCIONES (preferencia 'sonidos').
Los .wav salen de herramientas/generar_sonidos.py; los .ogg son grabaciones de hinchadas (assets/sonidos/CREDITOS.txt).
El grito de gol lo pide el partido con `gol()`: hay tres, de herramientas/generar_goles.py.
Las animaciones piden los suyos con `una_vez()`, y `ambiente()` es el murmullo de fondo: main.py llama a `cuadro()` una vez
por cuadro, que lo calla si ya nadie lo pide.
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
SIN_PEDIDO = 400            # ms: el ambiente que nadie pide se apaga
MERCADO = ('negociacion_screen', 'ofertas_screen', 'buscador_screen', 'favoritos_screen', 'ojeador_screen',
           'notificaciones_screen', 'correo_screen')   # donde cambiar de plantel es fichar o vender

_sonidos: dict = {}
_v = {'activos': None, 'ultimo': -1000, 'encima': None, 'clave': None, 'camino': [], 'gol': None, 'canal_gol': None,
      'ambiente': None, 'canal_amb': None, 'pedido': 0, 'cola': [], 'ultimos': {}, 'plantel': None}


def activos() -> bool:
    if _v['activos'] is None:
        from alpha_football import audio
        _v['activos'] = bool(audio.cargar_preferencias().get('sonidos', True))
    return _v['activos']


def activar(si: bool) -> None:
    _v['activos'] = bool(si)


def _cargar(nombre: str):
    if nombre not in _sonidos:
        _sonidos[nombre] = pygame.mixer.Sound(str(ruta_de(nombre)))
    return _sonidos[nombre]


def ruta_de(nombre: str):
    """El archivo de ese sonido: la grabación .ogg si la hay; si no, el .wav."""
    carpeta = rutas.raiz_juego() / 'alpha_football' / 'assets' / 'sonidos'
    ogg = carpeta / f'{nombre}.ogg'
    return ogg if ogg.exists() else carpeta / f'{nombre}.wav'


def tocar(nombre: str, fuerza: float = 1.0) -> bool:
    """Suena una vez. Nunca lanza: sin tarjeta de sonido el juego sigue callado."""
    try:
        from alpha_football import audio
        if not activos() or audio.CURRENT_VOLUME <= 0 or not pygame.mixer.get_init():
            return False
        sonido = _cargar(nombre)
        canal = pygame.mixer.find_channel()
        if canal is None:
            return False
        canal.set_volume(min(1.0, audio.CURRENT_VOLUME * fuerza))
        canal.play(sonido)
        if nombre in GOLES:
            _v['canal_gol'] = canal
        return True
    except Exception as e:
        logger.debug(f"No sonó «{nombre}»: {e}")
        return False


def una_vez(donde: dict, clave: str, nombre: str, fuerza: float = 1.0) -> bool:
    """Suena una sola vez por `clave`; lo que ya sonó queda en donde['oidos']."""
    oidos = donde.setdefault('oidos', set())
    if clave in oidos:
        return False
    oidos.add(clave)
    return tocar(nombre, fuerza)


def seguido(nombre: str, fuerza: float = 1.0, cada: int = 600) -> bool:
    """Para lo que puede repetirse muy rápido: no suena si el mismo sonó hace menos de `cada` ms."""
    ahora = pygame.time.get_ticks()
    if 0 <= ahora - _v['ultimos'].get(nombre, -cada) < cada:
        return False
    _v['ultimos'][nombre] = ahora
    return tocar(nombre, fuerza)


def ambiente(nombre, fuerza: float = 1.0) -> bool:
    """El fondo en bucle, en canal propio. Hay que pedirlo en cada cuadro; None lo apaga."""
    try:
        from alpha_football import audio
        if not nombre or not activos() or audio.CURRENT_VOLUME <= 0 or not pygame.mixer.get_init():
            _callar_ambiente()
            return False
        if _v['canal_amb'] is None:
            pygame.mixer.set_reserved(1)                # find_channel() ya no lo da
            _v['canal_amb'] = pygame.mixer.Channel(0)
        canal = _v['canal_amb']
        canal.set_volume(min(1.0, audio.CURRENT_VOLUME * fuerza))
        if _v['ambiente'] != nombre or not canal.get_busy():
            canal.play(_cargar(nombre), loops=-1, fade_ms=700)
            _v['ambiente'] = nombre
        _v['pedido'] = pygame.time.get_ticks()
        return True
    except Exception as e:
        logger.debug(f"No sonó el ambiente «{nombre}»: {e}")
        return False


def _callar_ambiente(ms: int = 350) -> None:
    sonaba, _v['ambiente'] = _v['ambiente'], None
    try:
        if sonaba and _v['canal_amb'] is not None:
            _v['canal_amb'].fadeout(ms)
    except Exception as e:
        logger.debug(f"No se pudo callar el ambiente: {e}")


def luego(ms: int, nombre: str, fuerza: float = 1.0) -> None:
    _v['cola'].append((pygame.time.get_ticks() + ms, nombre, fuerza))


def cuadro() -> None:
    """Una vez por cuadro: apaga el ambiente que nadie pidió y suena lo que quedó para `luego`."""
    try:
        ahora = pygame.time.get_ticks()
        if _v['ambiente'] and (ahora - _v['pedido'] > SIN_PEDIDO or not activos()):
            _callar_ambiente()
        for x in [x for x in _v['cola'] if x[0] <= ahora]:
            _v['cola'].remove(x)
            tocar(x[1], x[2])
    except Exception as e:
        logger.debug(f"Sonidos del cuadro: {e}")


def plantel(estado: dict, pantalla: str) -> None:
    """Fichaje cerrado o venta: sello y monedas. Se ve en el plantel, así las pantallas del mercado no piden nada."""
    try:
        mi = estado.get('mi_equipo')
        ahora = (id(mi), frozenset(id(j) for j in getattr(mi, 'jugadores', ()) or ()))
        antes, _v['plantel'] = _v['plantel'], ahora
        if (pantalla in MERCADO and antes and antes[0] == ahora[0] and antes[1] != ahora[1]
                and estado.get('animaciones', True)):
            tocar('sello')
            luego(330, 'monedas', .8)
    except Exception as e:
        logger.debug(f"Sonido del fichaje: {e}")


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
    _callar_ambiente(0)
    _v.update(activos=None, ultimo=-1000, encima=None, clave=None, camino=[], pedido=0, cola=[], ultimos={}, plantel=None)
