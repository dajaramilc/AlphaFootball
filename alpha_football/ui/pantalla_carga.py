# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de carga (guardar, cargar, pasar de temporada, iniciar carrera).
Cada `mostrar` dibuja sobre la pantalla actual, hace flip() y event.pump() para que
Windows no marque la ventana como "no responde". `cerrar` respeta un mínimo visible (0.4 s) para
que no sea un parpadeo. Si algo falla, solo se loggea: el proceso de fondo nunca se corta.
v0.4.23.0: al pasar de temporada pueden desfilar titulares de noticias a la derecha (`fijar_titulares`); como los
pasos largos bloquean sin redibujar, el desfile se anima de verdad en la espera final de `cerrar(minimo=...)`.

Al pasar de temporada, `con_paginas` corre el cierre en un hilo y, delante, pasa las cinco páginas de manga
(paginas_temporada.py). El hilo nunca dibuja ni toca la ventana: allí `mostrar` solo anota el paso y `cerrar` no hace nada.
"""
from __future__ import annotations

import logging
import os
import sys
import threading
import time
from typing import Callable, Optional

import pygame

logger = logging.getLogger(__name__)

# en los tests (SDL dummy) no se espera; el juego real siempre corre con video
MINIMO = 0.0 if os.environ.get('SDL_VIDEODRIVER') == 'dummy' else 0.4
R_BARRA = pygame.Rect(340, 400, 600, 22)
COLOR_BARRA = (179, 0, 36)          # rojo de tinta
_inicio: Optional[float] = None

# v0.4.23.0: titulares que desfilan (una tarjeta 9:16 a la derecha, fuera del título y de la barra, que ocupan 340-940)
R_TITULARES = pygame.Rect(980, 160, 225, 400)
SEGUNDOS_POR_TITULAR = 3.5
SEGUNDOS_FUNDIDO = 0.4
MAX_TITULARES = 10
_titulares: list = []
_t_titulares: Optional[float] = None
_ultimo: Optional[tuple] = None        # (titulo, paso, avance) del último cuadro, para redibujar mientras espera


# Páginas entre temporadas (en las pruebas, con SDL dummy, el cierre corre directo y sin páginas)
MS_PAGINA = 6000                  # con calma: Enter pasa a la siguiente
PAGINAS_ACTIVAS = os.environ.get('SDL_VIDEODRIVER') != 'dummy'
_hilo: Optional[threading.Thread] = None
_tamano: Optional[dict] = None            # y el tamaño definitivo del club
_movimientos: Optional[dict] = None       # lo deja el hilo en cuanto se conocen los ascensos


def _en_hilo() -> bool:
    return _hilo is not None and threading.current_thread() is _hilo


def _minimo_temporada(real: bool) -> float:
    """Mínimo visible de la carga de temporada: 3 s en el juego real (se leen los titulares), 0 en los tests."""
    return 3.0 if real else 0.0


MINIMO_TEMPORADA = _minimo_temporada(os.environ.get('SDL_VIDEODRIVER') != 'dummy')


def fijar_titulares(noticias) -> None:
    """Las noticias (dicts de `noticias.py`) que desfilan durante la carga; None o [] las quita."""
    global _titulares, _t_titulares
    _titulares = [n for n in (noticias or []) if isinstance(n, dict)][:MAX_TITULARES]
    _t_titulares = time.monotonic() if _titulares else None


def titular_vigente(n: int, transcurrido: float) -> tuple:
    """(índice de la noticia que toca, alfa 0-255) a los `transcurrido` segundos: cada una dura
    SEGUNDOS_POR_TITULAR, entra y sale con un fundido de SEGUNDOS_FUNDIDO."""
    if n <= 0:
        return 0, 0
    t = max(0.0, float(transcurrido))
    fase = t % SEGUNDOS_POR_TITULAR
    k = min(1.0, fase / SEGUNDOS_FUNDIDO, (SEGUNDOS_POR_TITULAR - fase) / SEGUNDOS_FUNDIDO)
    return int(t // SEGUNDOS_POR_TITULAR) % n, max(0, min(255, int(255 * k)))


def _dibujar_titulares(screen, transcurrido: Optional[float] = None) -> None:
    """La noticia que toca, en una tarjeta con fundido (superficie cacheada de noticias_visual)."""
    if not _titulares:
        return
    try:
        from alpha_football.ui import noticias_visual as V
        from alpha_football.ui.theme import COLORS, draw_text
        if transcurrido is None:
            transcurrido = time.monotonic() - (_t_titulares if _t_titulares is not None else time.monotonic())
        i, alfa = titular_vigente(len(_titulares), transcurrido)
        draw_text(screen, "ÚLTIMAS NOTICIAS", (R_TITULARES.x, R_TITULARES.y - 34), size='sm', color='dorado')
        tarjeta = V.tarjeta(_titulares[i], R_TITULARES.width, R_TITULARES.height)
        tarjeta.set_alpha(alfa)
        screen.blit(tarjeta, R_TITULARES.topleft)
        tarjeta.set_alpha(None)
        pygame.draw.rect(screen, COLORS['blanco'], R_TITULARES.inflate(6, 6), width=3)
    except Exception as e:
        logger.error(f"No se pudo dibujar el titular de la carga: {e}")


def _dibujar(screen, titulo: str, paso: str, avance: Optional[float], transcurrido: Optional[float] = None) -> None:
    from alpha_football.ui import manga as M
    M.papel(screen)
    w = screen.get_width()
    if titulo:
        M.texto(screen, titulo.capitalize(), (w // 2, 318), 60, 'titulo', ancla='center', ancho=600)
    if paso:
        M.texto(screen, paso, (w // 2, 368), 20, 'negrita', M.GRIS, 'center', 600)
    if avance is not None:
        M.barra(screen, R_BARRA, max(0.0, min(1.0, float(avance))), 1, COLOR_BARRA)
        pygame.draw.rect(screen, M.TINTA, R_BARRA, M.BORDE_FINO)
    _dibujar_titulares(screen, transcurrido)


def mostrar(titulo: str, paso: str = "", avance: Optional[float] = None) -> None:
    """Dibuja la pantalla de carga (avance 0..1 = barra; None = sin barra) y la muestra ya."""
    global _inicio, _ultimo
    if _en_hilo():
        _ultimo = (titulo, paso, avance)
        return
    try:
        screen = pygame.display.get_surface()
        if screen is None:
            return
        if _inicio is None:
            _inicio = time.monotonic()
        _ultimo = (titulo, paso, avance)
        _dibujar(screen, titulo, paso, avance)
        pygame.display.flip()
        pygame.event.pump()
    except Exception as e:
        logger.error(f"No se pudo mostrar la pantalla de carga '{titulo}': {e}")


def _redibujar() -> None:
    """Vuelve a dibujar el último cuadro (con los titulares avanzados) mientras `cerrar` espera."""
    screen = pygame.display.get_surface()
    if screen is not None and _ultimo is not None:
        _dibujar(screen, *_ultimo)
        pygame.display.flip()


def cerrar(minimo: Optional[float] = None) -> None:
    """Fin del proceso: espera lo que falte para el mínimo visible (`minimo` en segundos; sin él, MINIMO) sin
    congelar la ventana: redibuja ~30 veces por segundo, que es lo que anima los titulares."""
    global _inicio, _ultimo
    if _en_hilo():
        return
    try:
        if _inicio is None:
            return
        espera = MINIMO if minimo is None else float(minimo)
        resto = espera - (time.monotonic() - _inicio)
        while resto > 0:
            try:
                _redibujar()
            except Exception as e_dib:
                logger.error(f"No se pudo redibujar la pantalla de carga: {e_dib}")
            pygame.event.pump()
            time.sleep(min(0.033, resto))
            resto = espera - (time.monotonic() - _inicio)
    except Exception as e:
        logger.error(f"Error cerrando la pantalla de carga: {e}")
    finally:
        _inicio = None
        _ultimo = None
        try:    # lo pulsado durante la carga no se ejecuta en la pantalla siguiente (QUIT se conserva)
            pygame.event.clear((pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEBUTTONDOWN,
                                pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL))
        except Exception as e:
            logger.error(f"No se pudo descartar la entrada acumulada: {e}")


# ════════════════════════════════════════════════════════════ páginas entre temporadas
def anotar_movimientos(promo: Optional[dict]) -> None:
    """El cierre ya sabe quién sube y quién baja: la página 4 lo toma de aquí."""
    global _movimientos
    from alpha_football.ui import paginas_temporada as PT
    _movimientos = PT.movimientos(promo)


def anotar_tamano(hecho: Optional[dict]) -> None:
    """El tamaño con el que quedó el club (crecimiento.cerrar_temporada): la página 5 cambia la proyección por lo definitivo."""
    global _tamano
    _tamano = hecho


def _leer_eventos(estado: dict, aparte: list) -> list:
    """Las pulsaciones del cuadro: 'pasar' o 'saltar'. Lo demás (cerrar la ventana, la música) queda en `aparte`.
    Se lee con poll: main.py reemplaza pygame.event.get por los eventos ya leídos de su propio cuadro."""
    crudos = []
    while True:
        ev = pygame.event.poll()
        if ev.type == pygame.NOEVENT:
            break
        crudos.append(ev)
    try:
        from alpha_football import mando
        crudos = mando.procesar(crudos, estado, 'carga_temporada')
    except Exception as e:
        logger.error(f"Error leyendo el control durante la carga: {e}")
    out = []
    for ev in crudos:
        if ev.type == pygame.KEYDOWN:
            out.append('saltar' if ev.key == pygame.K_ESCAPE else 'pasar')
        elif ev.type == pygame.MOUSEBUTTONDOWN:
            if ev.button == 1:
                out.append('pasar')
        elif ev.type not in (pygame.KEYUP, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.MOUSEWHEEL, pygame.TEXTINPUT):
            aparte.append(ev)
    return out


class Paso:
    """En qué página va la carga y cuándo termina (sin dibujar nada, para poder probarlo)."""

    def __init__(self, total: int, ms_pagina: int = 0):
        self.total, self.ms_pagina = total, ms_pagina or MS_PAGINA
        self.i, self.t0, self.salto = 0, 0, False

    def avanzar(self, ahora: int, pulsadas: list, listo: bool) -> bool:
        """Atiende las pulsaciones y el reloj. True cuando ya se puede seguir: páginas vistas (o saltadas) y carga lista."""
        ultima = self.total - 1
        for p in pulsadas:
            if p == 'saltar':
                self.salto = True
                self._ir(ultima, ahora)
            elif self.i < ultima:
                self._ir(self.i + 1, ahora)
            else:
                self.salto = True
        if self.i < ultima and ahora - self.t0 >= self.ms_pagina:
            self._ir(self.i + 1, ahora)
        return self.i == ultima and listo and (self.salto or ahora - self.t0 >= self.ms_pagina)

    def _ir(self, i: int, ahora: int) -> None:
        if i != self.i:
            self.i, self.t0 = i, ahora


def con_paginas(tarea: Callable, estado: dict, datos: dict) -> None:
    """Corre `tarea` en un hilo mientras pasan las páginas de manga. Vuelve cuando la tarea terminó y las páginas se
    vieron o se saltaron. Si las páginas fallan, espera a la tarea igual."""
    global _hilo, _ultimo, _movimientos, _tamano, _inicio
    from alpha_football.ui import manga as M
    from alpha_football.ui import paginas_temporada as PT
    _movimientos = _tamano = _ultimo = None
    aparte, animada, fallo = [], bool(estado.get('animaciones', True)), []

    def cierre():
        try:
            tarea()
        except Exception as e:                    # se relanza abajo, en el hilo de quien llamó
            fallo.append(e)
    piezas = {0: PT.crear(PT.PAGINAS[0], datos)}
    turno = sys.getswitchinterval()
    _hilo = threading.Thread(target=cierre, name="cierre-temporada", daemon=True)
    try:
        sys.setswitchinterval(0.001)              # el dibujo pide turno más seguido
        _hilo.start()
        reloj, inicio, paso, fin = pygame.time.Clock(), pygame.time.get_ticks(), Paso(len(PT.PAGINAS)), False
        while not fin:
            ahora = pygame.time.get_ticks() - inicio
            listo = not _hilo.is_alive()
            pulsadas = _leer_eventos(estado, aparte)
            if any(ev.type == pygame.QUIT for ev in aparte):      # cerró la ventana: se termina de guardar y ya
                break
            fin = paso.avanzar(ahora, pulsadas, listo)
            if _movimientos is not None and datos.get('movimientos') is None:
                datos['movimientos'] = _movimientos
                piezas.pop(PT.PAGINAS.index('movimientos'), None)
            if _tamano is not None and (datos.get('tamano') or {}).get('proyeccion', True):
                datos['tamano'] = PT.tamano_cerrado(_tamano, datos.get('tamano'))
                piezas.pop(PT.PAGINAS.index('tamano'), None)
            if paso.i not in piezas:
                piezas[paso.i] = PT.crear(PT.PAGINAS[paso.i], datos)
            ms = ahora - paso.t0
            screen = pygame.display.get_surface()
            PT.dibujar(screen, piezas[paso.i], ms, animada)
            _t, que, avance = _ultimo or ('', '', 0)
            titulares = _titulares
            titular = titulares[(ms // 2600) % len(titulares)].get('titular', '') if titulares else ''
            PT.pie(screen, paso.i, ms / paso.ms_pagina, avance or 0, listo, ms, que, titular)
            pygame.display.flip()
            sig = paso.i + 1
            if ms > 900 and sig < paso.total and sig not in piezas and (
                    PT.PAGINAS[sig] != 'movimientos' or datos.get('movimientos') is not None):
                piezas[sig] = PT.crear(PT.PAGINAS[sig], datos)     # con la página quieta, la siguiente se dibuja sin que se note
            reloj.tick(60)
        M.empezar_transicion(pygame.display.get_surface(), estado)
    except Exception as e:
        logger.error(f"Fallaron las páginas entre temporadas: {e}", exc_info=True)
    finally:
        sys.setswitchinterval(turno)
        if _hilo.ident is None:                   # ni siquiera arrancó: el cierre no se puede perder
            _hilo = None
            cierre()
        else:
            _hilo.join()
        _hilo = _inicio = _ultimo = None
        for ev in aparte:
            try:
                pygame.event.post(ev)
            except Exception as e:
                logger.debug(f"No se devolvió un evento de la carga: {e}")
    if fallo:
        raise fallo[0]
