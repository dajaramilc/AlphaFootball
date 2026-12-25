# -*- coding: utf-8 -*-
"""
Los fondos pintados (assets/fondos/<nombre>.png) que van detrás de los muñecos en noticias y en el partido.
Los de estadio y los sitios del club existen en tres tallas: el grande, el mediano (_m) y el de barrio (_p). La talla sale
de ciudad.talla_estadio; quien pinta la pone con `with fondos.estadio(talla):`.
"""
from __future__ import annotations

import logging
import threading
from contextlib import contextmanager
from typing import Optional

import pygame

from alpha_football import rutas

logger = logging.getLogger(__name__)
RESERVA = {'bengalas': 'tribuna_noche', 'estadio_vacio': 'tribuna_noche'}      # si falta uno, cuál lo reemplaza
SITIOS = {'vestuario', 'oficina', 'sala_prensa', 'sala_trofeos', 'entrenamiento', 'calle'}                 # los del club, juegue donde juegue
CON_TALLA = {'tribuna_dia', 'tribuna_noche', 'bengalas', 'estadio_vacio', 'arco', 'arco_frente', 'banquillo', 'tunel'} | SITIOS
_abiertos: dict = {}
_ahora = threading.local()                                  # cada hilo pinta en su propio estadio


@contextmanager
def estadio(talla: Optional[str]):
    """Lo que se pinte dentro con `poner` usa los fondos de esa talla ('p', 'm' o '' el grande)."""
    antes = getattr(_ahora, 'talla', '')
    _ahora.talla = talla or ''
    try:
        yield
    finally:
        _ahora.talla = antes


def talla_actual() -> str:
    return getattr(_ahora, 'talla', '')


def de_talla(nombre: str, talla: Optional[str]) -> str:
    return f"{nombre}_{talla}" if talla in ('p', 'm') and nombre in CON_TALLA else nombre


def abrir(nombre: str) -> Optional[pygame.Surface]:
    if nombre not in _abiertos:
        try:
            ruta = rutas.raiz_juego() / 'alpha_football' / 'assets' / 'fondos' / f'{nombre}.png'
            _abiertos[nombre] = pygame.image.load(str(ruta)).convert(24) if ruta.is_file() else None
        except Exception as e:
            logger.error(f"No se pudo abrir el fondo {nombre}: {e}")
            _abiertos[nombre] = None
    img = _abiertos[nombre]
    if img is None and nombre[-2:] in ('_p', '_m'):
        return abrir(nombre[:-2])
    return abrir(RESERVA[nombre]) if img is None and nombre in RESERVA else img


def poner(s: pygame.Surface, nombre: str, caja: tuple, velo: tuple = (), espejo: bool = False) -> bool:
    """Lo pinta en `caja` (x, y, ancho, alto; puede salirse de `s`). `velo`: (gris, 0-255) para apagarlo. False si no hay imagen."""
    img = abrir(de_talla(nombre, talla_actual()))
    if img is None:
        return False
    x, y, w, h = caja
    if w <= 8:                                                # el primer pase de laminas.py, de 2 px, solo busca el foco
        return True
    # solo el trozo que se ve: ampliar la imagen entera saldría carísimo
    e, visto = w / img.get_width(), s.get_rect().clip(pygame.Rect(round(x), round(y), round(w), round(h)))
    if visto.w < 1 or visto.h < 1:
        return True
    trozo = pygame.Rect(int((visto.x - x) / e), int((visto.y - y) / e), max(1, round(visto.w / e)), max(1, round(visto.h / e))).clip(img.get_rect())
    parte = pygame.transform.smoothscale(img.subsurface(trozo), visto.size)
    if espejo:
        parte = pygame.transform.flip(parte, True, False)
    if velo:
        capa = pygame.Surface(visto.size)
        capa.fill((velo[0],) * 3)
        capa.set_alpha(velo[1])
        parte.blit(capa, (0, 0))
    s.blit(parte, visto)
    return True
