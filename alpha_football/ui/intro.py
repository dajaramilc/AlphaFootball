# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Intro animada al abrir el juego.
Seis variantes (A clásica, B tiro libre, C contragolpe, D fantasía, E el túnel, F la pizarra): cada vez sale una
distinta de la última. Los cuadros (cuadros*.zip) y el sonido salen de assets/intro (herramientas/exportar_intro.py). Se lee un cuadro a la vez y el que toca lo
dice el reloj: un equipo lento salta cuadros, pero nunca se atrasa respecto al sonido.

main.py llama a `reproducir` antes del menú y luego a `fundir` en cada cuadro del menú hasta que devuelve True.
Sin ventana (SDL dummy, como en los tests), con ALPHA_SIN_INTRO=1 o si falta algo, el juego abre directo.
"""
from __future__ import annotations

import io
import json
import logging
import os
import random
import time
import zipfile
from pathlib import Path
from typing import Callable, Optional

import pygame

from alpha_football import audio, mando, rutas

logger = logging.getLogger(__name__)

CARPETA = rutas.raiz_juego() / 'alpha_football' / 'assets' / 'intro'
VARIANTES = ('A', 'B', 'C', 'D', 'E', 'F')
FUNDIDO_NEGRO = 1.0            # del negro a la primera toma
FUNDIDO_FINAL = 1.1            # lo que tarda en apagarse el sonido al terminar
FUNDIDO_SALTO = 0.25           # y al saltarla; también, lo que tarda el último cuadro en dejar ver el menú
RETRASO_AUDIO = 2048 / 44100   # lo que tarda en oírse el sonido (el buffer que pide main.py)

_cierre: Optional[dict] = None     # último cuadro visto, que falta apagar para que salga el menú


def elegir(ultima: Optional[str]) -> str:
    """Una variante al azar que no sea la última vista."""
    return random.choice([v for v in VARIANTES if v != ultima])


def _archivo(variante: str) -> Path:
    """El zip que trae los cuadros de esa variante."""
    for ruta in sorted(CARPETA.glob('cuadros*.zip')):
        with zipfile.ZipFile(ruta) as z:
            if variante in json.loads(z.read('datos.json'))['variantes']:
                return ruta
    raise FileNotFoundError(f'sin cuadros de la variante {variante}')


def suave(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _sin_ventana() -> bool:
    return bool(pygame.display.get_driver() in ('dummy', 'offscreen') or os.environ.get('ALPHA_SIN_INTRO'))


def _sonar(ruta: Path, prefs: dict) -> Optional[pygame.mixer.Channel]:
    """Pone el sonido con el volumen de los ajustes; None si está silenciado o no se puede."""
    try:
        volumen = float(prefs.get('volumen', 0.5)) if prefs.get('musica_activada', True) else 0.0
        if volumen <= 0 or not pygame.mixer.get_init():
            return None
        sonido = pygame.mixer.Sound(str(ruta))
        sonido.set_volume(volumen)
        return sonido.play()
    except Exception as e:
        logger.warning(f"La intro sale sin sonido: {e}")
        return None


def _saltar(leer_eventos: Callable) -> bool:
    """True si se pulsó una tecla, un clic o un botón del control, o si se cerró la ventana."""
    eventos = leer_eventos()
    if any(ev.type == pygame.QUIT for ev in eventos):
        pygame.event.post(pygame.event.Event(pygame.QUIT))      # lo atiende el bucle principal
        return True
    return any(ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN) for ev in mando.procesar(eventos, {}, 'menu'))


def reproducir(screen: pygame.Surface, leer_eventos: Optional[Callable] = None, forzar: bool = False,
               reloj: Callable = time.monotonic) -> bool:
    """Muestra la intro completa o hasta que la salten. True si se vio algo: entonces queda pendiente `fundir`."""
    global _cierre
    _cierre = None
    if _sin_ventana() and not forzar:
        return False
    leer_eventos = leer_eventos or pygame.event.get
    canal, visto, duracion = None, False, FUNDIDO_SALTO
    try:
        prefs = audio.cargar_preferencias()
        variante = elegir(prefs.get('ultima_intro'))
        with zipfile.ZipFile(_archivo(variante)) as z:
            datos = json.loads(z.read('datos.json'))
            fps, entrada, cuadros = datos['fps'], datos['entrada'], datos['variantes'][variante]
            audio.guardar_preferencias({'ultima_intro': variante})
            screen.fill((0, 0, 0))
            pygame.display.flip()
            velo = pygame.Surface(screen.get_size())
            tic = pygame.time.Clock()
            _saltar(leer_eventos)              # lo pulsado antes de empezar no cuenta (pero conecta los controles)
            canal = _sonar(CARPETA / f'{variante}.ogg', prefs)
            inicio = reloj() + (RETRASO_AUDIO if canal else 0.0)
            actual, cuadro = -1, None
            while True:
                t = max(0.0, reloj() - inicio)
                if _saltar(leer_eventos):
                    break
                i = max(0, int((t - entrada) * fps))      # el primer cuadro se sostiene mientras aclara
                if i >= len(cuadros):
                    duracion = FUNDIDO_FINAL
                    break
                aclarando = t < FUNDIDO_NEGRO + 0.1
                if i != actual or aclarando:
                    if i != actual:
                        actual, cuadro = i, pygame.image.load(io.BytesIO(z.read(cuadros[i])), 'cuadro.webp')
                    screen.blit(cuadro, (0, 0))
                    if aclarando:
                        velo.set_alpha(round(255 * (1 - suave(t / FUNDIDO_NEGRO))))
                        screen.blit(velo, (0, 0))
                    pygame.display.flip()
                    visto = True
                tic.tick(60)
    except Exception as e:
        logger.warning(f"No se pudo mostrar la intro, el juego sigue: {e}")
    if canal:
        canal.fadeout(int(duracion * 1000))
    if visto:
        _cierre = {'cuadro': screen.copy(), 'duracion': duracion, 'inicio': None}
    return visto


def pendiente() -> bool:
    """True mientras falte desvanecer la intro sobre el menú."""
    return _cierre is not None


def tapando(reloj: Callable = time.monotonic) -> bool:
    """True mientras el último cuadro de la intro siga a la vista: el menú espera quieto debajo."""
    return _cierre is not None and (_cierre['inicio'] is None or reloj() - _cierre['inicio'] < FUNDIDO_SALTO)


def fundir(screen: pygame.Surface, reloj: Callable = time.monotonic) -> bool:
    """Desvanece el último cuadro de la intro sobre el menú recién dibujado, que arranca con el logo en el mismo sitio.
    True una sola vez, cuando ya se apagó también el sonido.
    El reloj arranca en la primera llamada, así lo que tarde en cargar el menú no se come el fundido."""
    global _cierre
    if _cierre is None:
        return False
    if _cierre['inicio'] is None:
        _cierre['inicio'] = reloj()
    pasado = reloj() - _cierre['inicio']
    if pasado >= _cierre['duracion']:
        _cierre = None
        return True
    if pasado < FUNDIDO_SALTO:
        _cierre['cuadro'].set_alpha(round(255 * (1 - suave(pasado / FUNDIDO_SALTO))))
        screen.blit(_cierre['cuadro'], (0, 0))
    return False
