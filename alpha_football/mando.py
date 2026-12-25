# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — CONTROL DE JUEGO (Xbox, PlayStation y genéricos)
main.py pasa por aquí los eventos de cada cuadro: los botones del control salen como eventos de teclado
(con el atributo `mando`), así las pantallas no distinguen de dónde vienen. Usa la API de controles de
SDL2 (botones ya nombrados) y, si no está o no reconoce el aparato, pygame.joystick.
Sin control conectado no hace nada.
"""
from __future__ import annotations

import logging

import pygame

logger = logging.getLogger(__name__)

try:
    from pygame._sdl2 import controller as _sdl
except Exception as e_sdl:       # API privada de pygame-ce: puede no estar
    logger.info(f"Sin la API de controles de SDL2, se usa joystick: {e_sdl}")
    _sdl = None

ZONA_PULSA, ZONA_SUELTA = 0.55, 0.35
ESPERA_REPETIR, CADA_REPETIR = 400, 110      # ms

# Numeración de SDL_GameController (la misma para todos los controles reconocidos)
BOTONES_SDL = {0: 'A', 1: 'B', 2: 'X', 3: 'Y', 4: 'SELECT', 6: 'START', 9: 'LB', 10: 'RB',
               8: 'R3', 11: 'ARRIBA', 12: 'ABAJO', 13: 'IZQUIERDA', 14: 'DERECHA'}
# Respaldo: el orden más común de un joystick genérico (el de XInput)
BOTONES_JOY = {0: 'A', 1: 'B', 2: 'X', 3: 'Y', 4: 'LB', 5: 'RB', 6: 'SELECT', 7: 'START', 9: 'R3'}
EJES_SDL = {4: 'LT', 5: 'RT'}
EJES_JOY = {2: 'LT', 5: 'RT'}

TECLAS = {'A': pygame.K_RETURN, 'B': pygame.K_ESCAPE, 'Y': pygame.K_h, 'START': pygame.K_o, 'SELECT': pygame.K_m,
          'ARRIBA': pygame.K_UP, 'ABAJO': pygame.K_DOWN, 'IZQUIERDA': pygame.K_LEFT, 'DERECHA': pygame.K_RIGHT,
          'LT': pygame.K_PAGEUP, 'RT': pygame.K_PAGEDOWN, 'LB': pygame.K_UNKNOWN, 'RB': pygame.K_UNKNOWN}
REPITEN = ('ARRIBA', 'ABAJO', 'IZQUIERDA', 'DERECHA', 'LT', 'RT')

# X = la acción secundaria de cada pantalla: (tecla, cómo se llama en la barra)
ACCION_X = {
    'menu': (pygame.K_DELETE, "Borrar"),            # borrar un slot en CARGAR PARTIDA
    'league_screen': (pygame.K_d, "+1 Día"),
    'match_screen': (pygame.K_v, "Velocidad"),
    'copa_screen': (pygame.K_c, "Copa"),
    'career_screen': (pygame.K_l, "Logros"),
    'team_screen': (pygame.K_a, "Auto"),
    'ofertas_screen': (pygame.K_r, "Rechazar"),
    'stats_screen': (pygame.K_t, "Mi equipo"),
    'save_slots_screen': (pygame.K_DELETE, "Borrar"),
    'plantilla_screen': (pygame.K_t, "Transferible"),
    'cantera_screen': (pygame.K_s, "Subir"),
    'ciudad_screen': (pygame.K_x, "Especialidad"),
    'crecimiento_screen': (pygame.K_i, "Ir a mejorarlo"),
    'favoritos_screen': (pygame.K_DELETE, "Quitar"),
    'ojeador_screen': (pygame.K_f, "Favorito"),
    'objetivos_screen': (pygame.K_i, "Reglas"),
    'correo_screen': (pygame.K_DELETE, "Borrar"),
    'noticias_screen': (pygame.K_f, "Favorito"),
    'finanzas_screen': (pygame.K_t, "Historial"),
    'patrocinios_screen': (pygame.K_f, "Firmar"),
    'negociacion_screen': (pygame.K_f, "Favorito"),
    'contrato_dt_screen': (pygame.K_r, "Rechazar"),
    'otras_ligas_screen': (pygame.K_c, "Copas"),
    'tecnico_screen': (pygame.K_a, "Al azar"),
    'edit_screen': (pygame.K_TAB, "Sección"),
}

# En el hub los gatillos (sin páginas que pasar) hacen lo que ahí solo tenía tecla
GATILLOS_HUB = {'LT': pygame.K_n, 'RT': pygame.K_c}       # noticias ↔ tabla, cerrar mercado

_aparatos: dict = {}      # instance_id -> {'obj', 'sdl', 'tipo'}
_pulsados: dict = {}      # (instance_id, origen) -> [botón, próxima repetición]


def iniciar() -> None:
    try:
        pygame.joystick.init()
        if _sdl is not None:
            _sdl.init()
    except Exception as e:
        logger.warning(f"No se pudieron iniciar los controles: {e}")


def tipo_de(nombre: str) -> str:
    n = (nombre or '').lower()
    ps = ('playstation', 'dualsense', 'dualshock', 'sony', 'ps3', 'ps4', 'ps5', 'wireless controller')
    return 'ps' if any(p in n for p in ps) else 'xbox'


def hay_control() -> bool:
    return bool(_aparatos)


def conectar(indice: int) -> None:
    try:
        sdl = bool(_sdl is not None and _sdl.is_controller(indice))
        if sdl:
            obj = _sdl.Controller(indice)
            joy = obj.as_joystick()
        else:
            obj = joy = pygame.joystick.Joystick(indice)
        _aparatos[joy.get_instance_id()] = {'obj': obj, 'sdl': sdl, 'tipo': tipo_de(joy.get_name())}
        logger.info(f"Control conectado: {joy.get_name()} ({'SDL2' if sdl else 'joystick'})")
    except Exception as e:
        logger.warning(f"No se pudo abrir el control {indice}: {e}")


def desconectar(iid: int) -> None:
    aparato = _aparatos.pop(iid, None)
    for clave in [c for c in _pulsados if c[0] == iid]:
        _pulsados.pop(clave, None)
    if aparato is not None:
        logger.info("Control desconectado")
        try:
            aparato['obj'].quit()
        except Exception:
            pass


def tecla(boton: str, pantalla: str, estado: dict) -> pygame.event.Event | None:
    """El evento de teclado que equivale a ese botón en esa pantalla."""
    if boton == 'R3':          # palanca derecha: salto rápido (Ctrl+K)
        return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_k, mod=pygame.KMOD_CTRL, unicode='', scancode=0,
                                  mando=boton)
    if boton == 'X':
        k = ACCION_X.get(pantalla, (None, ''))[0]
    elif pantalla == 'league_screen' and boton in GATILLOS_HUB:
        k = GATILLOS_HUB[boton]
    else:
        k = TECLAS.get(boton)
    if pantalla == 'options_screen' and boton == 'SELECT':     # ahí M silencia la música
        k = None
    if k is None:
        return None
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0, mando=boton)


def _pulsar(iid, origen, boton, ahora, salida, estado, pantalla):
    _pulsados[(iid, origen)] = [boton, ahora + ESPERA_REPETIR]
    ev = tecla(boton, pantalla, estado)
    estado['dispositivo'] = _aparatos[iid]['tipo']
    if ev is not None:
        salida.append(ev)


def _eje(iid, eje, valor, sdl, ahora, salida, estado, pantalla):
    if eje in (0, 1):          # palanca izquierda
        lados = ('IZQUIERDA', 'DERECHA') if eje == 0 else ('ARRIBA', 'ABAJO')
        for signo, boton in zip((-1, 1), lados):
            origen = ('eje', eje, signo)
            v = valor * signo
            if v >= ZONA_PULSA and (iid, origen) not in _pulsados:
                _pulsar(iid, origen, boton, ahora, salida, estado, pantalla)
            elif v < ZONA_SUELTA:
                _pulsados.pop((iid, origen), None)
        return
    boton = (EJES_SDL if sdl else EJES_JOY).get(eje)
    if boton is None:
        return
    origen = ('gatillo', eje)
    # en joystick genérico el gatillo va de -1 (suelto) a 1; en SDL2 de 0 a 1
    fuerza = valor if sdl else (valor + 1) / 2
    if fuerza >= 0.6 and (iid, origen) not in _pulsados:
        _pulsar(iid, origen, boton, ahora, salida, estado, pantalla)
    elif fuerza < 0.4:
        _pulsados.pop((iid, origen), None)


def procesar(eventos: list, estado: dict, pantalla: str, ahora: int | None = None) -> list:
    """Eventos del cuadro con los del control ya traducidos a teclado."""
    try:
        ahora = pygame.time.get_ticks() if ahora is None else ahora
        salida: list = []
        for ev in eventos:
            t = ev.type
            if t == pygame.JOYDEVICEADDED:        # llega una vez por aparato, sea o no «controller»
                conectar(ev.device_index)
            elif t == pygame.JOYDEVICEREMOVED:
                desconectar(ev.instance_id)
            elif t in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP, pygame.CONTROLLERAXISMOTION,
                       pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYHATMOTION, pygame.JOYAXISMOTION):
                iid = getattr(ev, 'instance_id', None)
                aparato = _aparatos.get(iid)
                es_sdl = t in (pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERBUTTONUP, pygame.CONTROLLERAXISMOTION)
                # un control de SDL2 también emite eventos de joystick: se ignoran para no repetir
                if aparato is None or aparato['sdl'] != es_sdl:
                    continue
                if t in (pygame.CONTROLLERBUTTONDOWN, pygame.JOYBUTTONDOWN):
                    boton = (BOTONES_SDL if es_sdl else BOTONES_JOY).get(ev.button)
                    if boton:
                        _pulsar(iid, ('boton', ev.button), boton, ahora, salida, estado, pantalla)
                elif t in (pygame.CONTROLLERBUTTONUP, pygame.JOYBUTTONUP):
                    _pulsados.pop((iid, ('boton', ev.button)), None)
                elif t == pygame.JOYHATMOTION:
                    x, y = ev.value
                    for origen, on, boton in (('h-', x < 0, 'IZQUIERDA'), ('h+', x > 0, 'DERECHA'),
                                              ('v+', y > 0, 'ARRIBA'), ('v-', y < 0, 'ABAJO')):
                        if on and (iid, origen) not in _pulsados:
                            _pulsar(iid, origen, boton, ahora, salida, estado, pantalla)
                        elif not on:
                            _pulsados.pop((iid, origen), None)
                else:
                    valor = ev.value / 32767 if es_sdl else ev.value
                    _eje(iid, ev.axis, valor, es_sdl, ahora, salida, estado, pantalla)
            else:
                if t == pygame.KEYDOWN and not getattr(ev, 'mando', None):
                    estado['dispositivo'] = 'teclado'
                elif t == pygame.MOUSEBUTTONDOWN and not getattr(ev, 'nav', False):
                    estado['dispositivo'] = 'teclado'
                salida.append(ev)
        for clave, dato in _pulsados.items():       # repetición al mantener
            boton, proxima = dato
            if boton in REPITEN and ahora >= proxima and not (pantalla == 'league_screen' and boton in GATILLOS_HUB):
                dato[1] = ahora + CADA_REPETIR
                rep = tecla(boton, pantalla, estado)
                if rep is not None:
                    salida.append(rep)
        return salida
    except Exception as e:
        logger.error(f"Error al leer el control: {e}", exc_info=True)
        return list(eventos)


def reiniciar() -> None:
    """Olvida los aparatos (pruebas)."""
    _aparatos.clear()
    _pulsados.clear()
