# -*- coding: utf-8 -*-
"""Lo que va encima de cualquier pantalla (salto rápido, comparar, camisetas y cariño, explicaciones y el aviso de copia
recuperada). main.py solo llama a `filtrar` antes de la pantalla y a `dibujar` después."""
from __future__ import annotations

import logging

import pygame

from alpha_football import save
from alpha_football.ui import comparar, estatus_ventana, explicaciones, manga as M, salto_rapido

logger = logging.getLogger(__name__)

AVISO_MS = 7000
_aviso = ('', 0)


def filtrar(estado: dict, eventos: list) -> list:
    """Los eventos que no se quedó ninguna ventana de encima."""
    quedan, cerro = [], False
    for ev in eventos:
        try:
            if any(v.manejar_evento(estado, ev) for v in (salto_rapido, estatus_ventana, comparar)):
                cerro = True
                continue
            if cerro and ev.type == pygame.MOUSEBUTTONDOWN:      # el clic doble que cerró la ventana no toca lo de abajo
                continue
        except Exception as e:
            logger.error(f"Error en una ventana de encima: {e}", exc_info=True)
        quedan.append(ev)
    return quedan


def dibujar(screen, estado: dict) -> None:
    """Las ventanas; va antes de navegacion.terminar para que se lleven el foco."""
    comparar.dibujar(screen, estado)
    estatus_ventana.dibujar(screen, estado)
    salto_rapido.dibujar(screen, estado)


def dibujar_avisos(screen, estado: dict) -> None:
    """Explicaciones y avisos, encima del foco."""
    global _aviso
    explicaciones.dibujar(screen, estado)
    texto = save.tomar_aviso()
    if texto:
        _aviso = (texto, pygame.time.get_ticks() + AVISO_MS)
    if pygame.time.get_ticks() < _aviso[1]:
        M.aviso(screen, _aviso[0], (640, 76), True, px=18)
