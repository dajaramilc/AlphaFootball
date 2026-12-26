# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — RUEDA Y BARRA DE DESPLAZAMIENTO
Todo lo que no cabe se mueve aquí: cada pantalla, al dibujar, declara su zona con `zona()` (o pasando
`lista` y `poner` a `M.deslizador`) y este módulo atiende la rueda y el arrastre de la barra antes de que
los eventos lleguen a la pantalla. navegacion.py llama a empezar, procesar, terminar y bloquear.
La rueda mueve la vista: no hace clic ni cambia la selección.
"""
from __future__ import annotations

import logging

import pygame

logger = logging.getLogger(__name__)

TOQUE = 16                 # ancho mínimo de la zona de toque de la barra
ENSANCHE = 4               # cuánto engorda la barra bajo el puntero

_nuevas: list = []         # lo declarado en el cuadro que se está dibujando
_zonas: list = []          # lo del cuadro ya dibujado: con esto se atienden los eventos
_arrastre = None           # {'id', 'agarre'} mientras se arrastra una manija


def paso_de(visibles: int, total: int) -> int:
    """3 filas por muesca en listas largas, 1 en las cortas."""
    return 3 if total - visibles > 6 else 1


def zona_toque(barra) -> pygame.Rect:
    r = pygame.Rect(barra)
    extra = max(0, TOQUE - r.width)
    return pygame.Rect(r.x - extra // 2, r.y, r.width + extra, r.height)


def _id(barra) -> tuple:
    return tuple(pygame.Rect(barra))


def encima(barra) -> bool:
    """¿Hay que dibujar la barra ensanchada? (puntero encima o manija agarrada)."""
    if _arrastre is not None:
        return _arrastre['id'] == _id(barra)
    return zona_toque(barra).collidepoint(pygame.mouse.get_pos())


def manija(barra, desde: int, visibles: int, total: int) -> pygame.Rect:
    """El rect de la manija dentro del carril."""
    r = pygame.Rect(barra)
    alto = min(r.height, max(18, r.height * visibles // max(1, total)))
    y = r.y + (r.height - alto) * desde // max(1, total - visibles)
    return pygame.Rect(r.x, y, r.width, alto)


def zona(lista, desde: int, visibles: int, total: int, poner, barra=None, paso: int = None) -> None:
    """Declara algo desplazable. `lista`: dónde atiende la rueda (None: solo la barra); `poner(n)` recibe la
    nueva primera fila, ya dentro de 0..total-visibles. Con páginas, meses o fechas: visibles=1."""
    if total <= visibles:
        return
    _nuevas.append({'lista': None if lista is None else pygame.Rect(lista),
                    'barra': None if barra is None else pygame.Rect(barra),
                    'desde': int(desde), 'visibles': visibles, 'total': total, 'poner': poner,
                    'paso': paso or paso_de(visibles, total)})


def seguir(estado: dict, clave: str, sel: int, visibles: int, total: int) -> int:
    """Primera fila de una lista que sigue a la selección: la rueda la mueve libremente (estado[clave]) y
    solo vuelve a buscar a la elegida cuando la selección cambia."""
    ini = int(estado.get(clave, 0) or 0)
    if estado.get(clave + '_sel') != sel:
        ini = sel if sel < ini else max(ini, sel - visibles + 1)
        estado[clave + '_sel'] = sel
    ini = max(0, min(ini, total - visibles))
    estado[clave] = ini
    return ini


def _mover(z: dict, nuevo: int) -> None:
    nuevo = max(0, min(z['total'] - z['visibles'], int(nuevo)))
    if nuevo != z['desde']:
        z['desde'] = nuevo
        z['poner'](nuevo)


def _bajo_puntero(pos):
    """La zona de encima (la última declarada) que atiende la rueda en `pos`."""
    for z in reversed(_zonas):
        if (z['lista'] is not None and z['lista'].collidepoint(pos)) or \
                (z['barra'] is not None and zona_toque(z['barra']).collidepoint(pos)):
            return z
    return None


def desplazar(paso: int, cerca=None) -> bool:
    """La palanca derecha del control: mueve la lista del foco o, si no hay, la más grande. False si nada se desplaza."""
    listas = [z for z in _zonas if z['lista'] is not None]
    if not listas:
        return False
    z = next((z for z in reversed(listas) if cerca is not None and z['lista'].colliderect(cerca)), None)
    z = z or max(listas, key=lambda z: z['lista'].width * z['lista'].height)
    _mover(z, z['desde'] + paso * z['paso'])
    return True


def hay() -> bool:
    return any(z['lista'] is not None for z in _zonas)


def _barra_en(pos):
    return next((z for z in reversed(_zonas) if z['barra'] is not None and zona_toque(z['barra']).collidepoint(pos)),
                None)


def _a_la_altura(z: dict, y: int, agarre: int) -> None:
    r, m = z['barra'], manija(z['barra'], z['desde'], z['visibles'], z['total'])
    libre = max(1, r.height - m.height)
    _mover(z, round((y - agarre - r.y) * (z['total'] - z['visibles']) / libre))


def procesar(eventos: list) -> list:
    """Se queda con la rueda sobre una zona y con el arrastre de una barra; el resto pasa a la pantalla."""
    global _arrastre
    quedan = []
    for ev in eventos:
        try:
            if ev.type == pygame.MOUSEWHEEL:
                z = _bajo_puntero(getattr(ev, 'pos', None) or pygame.mouse.get_pos())
                if z is not None:
                    if ev.y:
                        _mover(z, z['desde'] + (-1 if ev.y > 0 else 1) * max(1, abs(int(ev.y))) * z['paso'])
                    continue
            elif ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and ev.button in (4, 5):
                if _bajo_puntero(ev.pos) is not None:      # SDL manda además estos: ya movió MOUSEWHEEL
                    continue
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and not getattr(ev, 'nav', False):
                z = _barra_en(ev.pos)
                if z is not None:
                    m = manija(z['barra'], z['desde'], z['visibles'], z['total'])
                    dentro = m.top <= ev.pos[1] < m.bottom
                    agarre = ev.pos[1] - m.y if dentro else m.height // 2
                    _arrastre = {'id': _id(z['barra']), 'agarre': agarre}
                    if not dentro:                          # tocar el carril: la manija salta ahí
                        _a_la_altura(z, ev.pos[1], agarre)
                    continue
            elif ev.type == pygame.MOUSEMOTION and _arrastre is not None:
                z = next((z for z in _zonas if z['barra'] is not None and _id(z['barra']) == _arrastre['id']), None)
                if z is None or not getattr(ev, 'buttons', (1,))[0]:
                    _arrastre = None
                else:
                    _a_la_altura(z, ev.pos[1], _arrastre['agarre'])
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and _arrastre is not None:
                _arrastre = None
                continue
        except Exception as e:
            logger.error(f"Error con la rueda o la barra: {e}", exc_info=True)
        quedan.append(ev)
    return quedan


def empezar() -> None:
    _nuevas.clear()


def bloquear() -> None:
    """Hay un diálogo encima: lo de abajo deja de desplazarse."""
    _nuevas.clear()


def terminar() -> None:
    _zonas[:] = _nuevas


def zonas() -> list:
    """Lo declarado en el último cuadro terminado (lo usan las pruebas)."""
    return list(_zonas)


def reiniciar() -> None:
    global _arrastre
    _arrastre = None
    _nuevas.clear()
    _zonas.clear()
