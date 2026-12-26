# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — La pantalla negra del arranque: qué música trae el juego y dónde se agrega más.
Sale antes de la intro, con la primera canción sonando. Sigue sola a los pocos segundos o al pulsar cualquier cosa, y con N
(o tocando el aviso) no vuelve a salir. Sin ventana (tests), con ALPHA_SIN_INTRO o si el jugador quitó todas las
canciones del juego, no aparece.
"""
from __future__ import annotations

import logging
import time
from typing import Callable, Optional

import pygame

from alpha_football import audio, mando
from alpha_football.ui import botones_mando as PAD, disco, intro, manga as M

logger = logging.getLogger(__name__)
DURA = 11.0
SALIDA = .35
R_NO_MAS = pygame.Rect(76, 640, 300, 36)


def toca() -> bool:
    return bool(audio.cargar_preferencias().get('presentar_musica', True) and audio.originales())


def _poner(ruta: str) -> bool:
    prefs = audio.cargar_preferencias()
    volumen = float(prefs.get('volumen') or 0) if prefs.get('musica_activada', True) else 0
    try:
        if volumen <= 0 or not pygame.mixer.get_init():
            return False
        pygame.mixer.music.load(ruta)
        pygame.mixer.music.set_volume(volumen)
        pygame.mixer.music.play(fade_ms=700)
        return True
    except Exception as e:
        logger.warning(f"La presentación de la música sale en silencio: {e}")
        return False


def dibujar(screen, canciones: list, t: float, suena: bool, mouse: tuple = (-1, -1)) -> None:
    """Un cuadro a los `t` segundos."""
    if M.LECTURA['quieto']:
        t = DURA
    screen.fill((0, 0, 0))
    centro = (round(1130 + 420 * (1 - intro.suave(t / .9))), 360)
    M.poligono(screen, [(centro[0] - 250, 0), (centro[0] - 60, 0), (centro[0] - 230, 720), (centro[0] - 420, 720)], M.ROJO)
    disco.vinilo(screen, centro, 620, t, gira=suena or t < DURA)
    disco.brazo(screen, (centro[0] - 40, centro[1] - 20), 600, t, suena)

    def entra(desde: float) -> Optional[int]:
        """Cuánto le falta por llegar a su sitio a lo que entra en ese segundo; None si aún no sale."""
        return None if t < desde else round(-60 * (1 - intro.suave((t - desde) / .35)))
    if (dx := entra(.3)) is not None:
        M.texto(screen, "¡Hey!", (76 + dx, 60), 120, 'titulo', M.PAPEL)
    if (dx := entra(.9)) is not None:
        M.texto(screen, "Este juego trae su propia música", (76 + dx, 204), 38, 'titulo', M.PAPEL)
    for i, c in enumerate(canciones[:3]):
        if (dx := entra(1.3 + i * .22)) is None:
            continue
        y = 268 + i * 68
        if i == 0 and suena:
            disco.ecualizador(screen, (78 + dx, y + 6, 34, 34), t, 5, M.ROJO_CLARO)
        else:
            disco.vinilo(screen, (95 + dx, y + 24), 40, gira=False)
        M.texto(screen, c['titulo'], (132 + dx, y + 14), 26, 'negrita', M.PAPEL, 'midleft', 480)
        M.texto(screen, c.get('artista', ''), (132 + dx, y + 40), 18, color=M.GRIS_CLARO, ancla='midleft', ancho=480)
    if (dx := entra(2.4)) is not None:
        M.texto(screen, "¿Prefieres la tuya? Pon la que quieras", (76 + dx, 496), 38, 'titulo', M.PAPEL)
        x = 76 + dx
        for texto, color in (("Opciones", M.ROJO), ("Agregar música", M.ROJO)):
            w = M.fuente(24, 'negrita').size(texto)[0] + 44
            M.tira(screen, (x, 552, w, 42), color, 12)
            M.texto(screen, texto, (x + w // 2, 573), 24, 'negrita', M.PAPEL, 'center')
            x += w + 8
    if (dx := entra(3.0)) is not None:
        encima = R_NO_MAS.collidepoint(mouse)
        M.texto(screen, f"{PAD.signos(('X',)) if PAD.tipo() else 'N'}: no mostrar esto otra vez", (76, R_NO_MAS.centery), 18, 'negrita' if encima else 'texto',
                M.PAPEL if encima else M.GRIS_CLARO, 'midleft')
        M.texto(screen, "Enter: seguir", (430, R_NO_MAS.centery), 18, color=M.GRIS_CLARO, ancla='midleft')


def mostrar(screen, leer_eventos: Optional[Callable] = None, forzar: bool = False, reloj: Callable = time.monotonic) -> bool:
    """La enseña hasta que la salten o se acabe el tiempo. True si se vio."""
    if (intro._sin_ventana() and not forzar) or not toca():
        return False
    leer_eventos = leer_eventos or pygame.event.get
    suena, con_que = False, {}               # con_que: si se está usando teclado o control
    try:
        canciones = audio.originales()
        suena = _poner(canciones[0]['ruta'])
        leer_eventos()                       # lo pulsado antes de que se viera no cuenta
        inicio, tic, fin = reloj(), pygame.time.Clock(), None
        velo = pygame.Surface(screen.get_size())
        while True:
            t = reloj() - inicio
            for ev in mando.procesar(leer_eventos(), con_que, 'menu'):
                if ev.type == pygame.QUIT:
                    pygame.event.post(pygame.event.Event(pygame.QUIT))      # lo atiende el bucle principal
                    return True
                no_mas = (ev.type == pygame.KEYDOWN and (ev.key == pygame.K_n or getattr(ev, 'mando', None) == 'X')) or \
                    (ev.type == pygame.MOUSEBUTTONDOWN and R_NO_MAS.collidepoint(ev.pos))
                if no_mas:
                    audio.guardar_preferencias({'presentar_musica': False})
                if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN) and fin is None:
                    fin = t
            if t >= DURA and fin is None:
                fin = t
            if fin is not None and suena:
                pygame.mixer.music.fadeout(int(SALIDA * 1000))
                suena = False
            dibujar(screen, canciones, t, suena, pygame.mouse.get_pos())
            if fin is not None:
                velo.set_alpha(round(255 * min(1.0, (t - fin) / SALIDA)))
                screen.blit(velo, (0, 0))
            pygame.display.flip()
            if fin is not None and t - fin >= SALIDA:
                return True
            tic.tick(60)
    except Exception as e:
        logger.warning(f"No se pudo presentar la música, el juego sigue: {e}")
        return False
    finally:
        try:
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
        except pygame.error:
            pass
