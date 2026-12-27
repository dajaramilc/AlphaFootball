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
MUEVE_RATON = 12              # px de un tirón: menos puede ser la mesa que tiembla

# Numeración de SDL_GameController (la misma para todos los controles reconocidos)
BOTONES_SDL = {0: 'A', 1: 'B', 2: 'X', 3: 'Y', 4: 'SELECT', 6: 'START', 7: 'L3', 8: 'R3', 9: 'LB', 10: 'RB', 20: 'L3',      # 20: el panel táctil
               11: 'ARRIBA', 12: 'ABAJO', 13: 'IZQUIERDA', 14: 'DERECHA'}
# Respaldo: el orden más común de un joystick genérico (el de XInput)
BOTONES_JOY = {0: 'A', 1: 'B', 2: 'X', 3: 'Y', 4: 'LB', 5: 'RB', 6: 'SELECT', 7: 'START', 8: 'L3', 9: 'R3'}
EJES_SDL = {4: 'LT', 5: 'RT'}
EJES_JOY = {2: 'LT', 5: 'RT'}

TECLAS = {'A': pygame.K_RETURN, 'B': pygame.K_ESCAPE, 'L3': pygame.K_h, 'START': pygame.K_o, 'SELECT': pygame.K_m,
          'ARRIBA': pygame.K_UP, 'ABAJO': pygame.K_DOWN, 'IZQUIERDA': pygame.K_LEFT, 'DERECHA': pygame.K_RIGHT,
          'LT': pygame.K_PAGEUP, 'RT': pygame.K_PAGEDOWN, 'LB': pygame.K_UNKNOWN, 'RB': pygame.K_UNKNOWN,
          'SUBE': pygame.K_PAGEUP, 'BAJA': pygame.K_PAGEDOWN}
REPITEN = ('ARRIBA', 'ABAJO', 'IZQUIERDA', 'DERECHA', 'LT', 'RT', 'SUBE', 'BAJA')
TOQUE_LT = 350               # ms: soltar LT antes, sin usarlo, es pasar página

# X = el atajo más usado de la pantalla: (tecla, cómo se llama). Los demás los reparte ui/botones_mando.py
ACCION_X = {
    'league_screen': ('D', "+1 Día"),
    'copa_screen': ('C', "Copa"),
    'career_screen': ('L', "Logros"),
    'team_screen': ('A', "Auto"),
    'ofertas_screen': ('R', "Rechazar"),
    'stats_screen': ('T', "Mi equipo"),
    'save_slots_screen': ('Supr', "Borrar"),
    'plantilla_screen': ('T', "Vender"),
    'cantera_screen': ('S', "Subir"),
    'ciudad_screen': ('C', "Construir"),
    'mira_screen': ('R', "Rechazar"),
    'favoritos_screen': ('Supr', "Quitar"),
    'ojeador_screen': ('F', "Favorito"),
    'correo_screen': ('Supr', "Borrar"),
    'patrocinios_screen': ('F', "Firmar"),
    'negociacion_screen': ('F', "Favorito"),
    'edit_screen': ('Ctrl+S', "Guardar"),
}

MARCA = 'auto'            # Opciones › Botones del control: 'auto', 'xbox' o 'ps'
MARCAS = ('auto', 'xbox', 'ps')
_aparatos: dict = {}      # instance_id -> {'obj', 'sdl', 'tipo'}
_pulsados: dict = {}      # (instance_id, origen) -> [botón, próxima repetición]
_lt: dict = {}            # instance_id -> {'desde', 'usado'} mientras LT va mantenido como segunda capa de atajos


def iniciar() -> None:
    try:
        pygame.joystick.init()
        if _sdl is not None:
            _sdl.init()
    except Exception as e:
        logger.warning(f"No se pudieron iniciar los controles: {e}")


def tipo_de(nombre: str, guid: str = '') -> str:
    """'ps' o 'xbox' (también los genéricos), por el fabricante que dice el aparato y si no por su nombre."""
    n = (nombre or '').lower()
    fabricante = str(guid or '')[8:12].lower()          # en el GUID de SDL, al revés: 054c es Sony y 045e Microsoft
    if fabricante == '4c05':
        return 'ps'
    if fabricante == '5e04' or any(p in n for p in ('xbox', 'x-box', 'microsoft', 'xinput')):      # «Xbox Wireless Controller»
        return 'xbox'
    ps = ('playstation', 'dualsense', 'dualshock', 'sony', 'ps3', 'ps4', 'ps5', 'wireless controller')
    return 'ps' if any(p in n for p in ps) else 'xbox'


def hay_control() -> bool:
    return bool(_aparatos)


def _tipo(iid) -> str:
    """Los botones que se dibujan para ese control: los suyos, o los que se pidan en Opciones."""
    return MARCA if MARCA in ('xbox', 'ps') else _aparatos[iid]['tipo']


def poner_marca(marca, estado: dict | None = None) -> None:
    global MARCA
    MARCA = marca if marca in MARCAS else 'auto'
    if estado is not None and estado.get('dispositivo') in ('xbox', 'ps') and _aparatos:
        estado['dispositivo'] = _tipo(next(iter(_aparatos)))


def _guid(joy) -> str:
    try:
        return joy.get_guid()
    except Exception:
        return ''


def conectar(indice: int) -> None:
    try:
        sdl = bool(_sdl is not None and _sdl.is_controller(indice))
        if sdl:
            obj = _sdl.Controller(indice)
            joy = obj.as_joystick()
        else:
            obj = joy = pygame.joystick.Joystick(indice)
        _aparatos[joy.get_instance_id()] = {'obj': obj, 'sdl': sdl, 'tipo': tipo_de(joy.get_name(), _guid(joy))}
        logger.info(f"Control conectado: {joy.get_name()} ({'SDL2' if sdl else 'joystick'})")
    except Exception as e:
        logger.warning(f"No se pudo abrir el control {indice}: {e}")


def desconectar(iid: int) -> None:
    aparato = _aparatos.pop(iid, None)
    _lt.pop(iid, None)
    for clave in [c for c in _pulsados if c[0] == iid]:
        _pulsados.pop(clave, None)
    if aparato is not None:
        logger.info("Control desconectado")
        try:
            aparato['obj'].quit()
        except Exception:
            pass


def _evento(k: int, boton: str, mod: int = 0) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode='', scancode=0, mando=boton)


def _de_nombre(t: str) -> tuple:
    """(tecla, modificador) de «T», «Supr», «Ctrl+S» o «0-9» (esa la atiende el teclado de pantalla)."""
    if t == 'Supr':
        return pygame.K_DELETE, 0
    if t.startswith('Ctrl+'):
        return pygame.key.key_code(t[5:].lower()), pygame.KMOD_CTRL
    return (pygame.key.key_code(t.lower()), 0) if len(t) == 1 else (pygame.K_UNKNOWN, 0)


def _mentalidad(boton: str, estado: dict) -> pygame.event.Event | None:
    """LB / RB en el partido: un paso atrás o adelante en la mentalidad."""
    from alpha_football.engine import MENTALIDADES
    actual = getattr(estado.get('mi_equipo'), 'mentalidad', 'normal') or 'normal'
    i = (MENTALIDADES.index(actual) if actual in MENTALIDADES else 2) + (1 if boton == 'RB' else -1)
    return _evento(pygame.K_1 + i, 'MENTALIDAD') if 0 <= i < len(MENTALIDADES) else None


def _desplazar(boton: str) -> bool:
    from alpha_football.ui import navegacion, rueda
    foco = navegacion.enfocado()
    return rueda.desplazar(-1 if boton == 'SUBE' else 1, foco['rect'] if foco else None)


def tecla(boton: str, pantalla: str, estado: dict) -> pygame.event.Event | None:
    """El evento de teclado que equivale a ese botón en esa pantalla ('LT+X': X con LT mantenido)."""
    from alpha_football.ui import atajos, botones_mando
    if estado.get('osk'):                    # el teclado de pantalla lee el botón, no la tecla
        return _evento(TECLAS.get(boton, pygame.K_UNKNOWN), boton)
    if boton == 'R3':                        # palanca derecha: salto rápido (Ctrl+K)
        return _evento(pygame.K_k, boton, pygame.KMOD_CTRL)
    if boton in ('SUBE', 'BAJA') and 'RePág' not in atajos.texto_teclado(pantalla, estado) and _desplazar(boton):
        return None
    if not estado.get('ayuda_abierta'):
        suya = botones_mando.asignacion(pantalla, estado).get(boton)
        if suya:
            return _evento(*(lambda k, mod: (k, boton, mod))(*_de_nombre(suya[0])))
        if boton in ('LB', 'RB') and pantalla == 'match_screen' and atajos.parte_partido(estado) == 'juego':
            return _mentalidad(boton, estado)
    if pantalla in ('options_screen', 'match_screen') and boton in ('SELECT', 'START'):      # ahí M silencia la música
        return None
    k = TECLAS.get(boton)
    return None if k is None else _evento(k, boton)


def _pulsar(iid, origen, boton, ahora, salida, estado, pantalla):
    from alpha_football.ui import botones_mando
    _pulsados[(iid, origen)] = [boton, ahora + ESPERA_REPETIR]
    estado['dispositivo'] = _tipo(iid)
    if boton == 'LT' and not estado.get('osk') and botones_mando.con_capa(botones_mando.asignacion(pantalla, estado)):
        _lt[iid] = {'desde': ahora, 'usado': False}
        return
    if iid in _lt and boton in ('A', 'B', 'X', 'Y', 'LB', 'RB', 'RT', 'START', 'SELECT'):
        _lt[iid]['usado'] = True
        boton = f'LT+{boton}'
    ev = tecla(boton, pantalla, estado)
    if ev is not None:
        salida.append(ev)


def _soltar(iid, origen, ahora, salida, estado, pantalla):
    boton = (_pulsados.pop((iid, origen), None) or ('',))[0]
    lt = _lt.pop(iid, None) if boton == 'LT' else None
    if lt and not lt['usado'] and ahora - lt['desde'] < TOQUE_LT:
        salida.append(_evento(TECLAS['LT'], 'LT'))


def _con_teclado(estado: dict) -> None:
    estado['dispositivo'] = 'teclado'


def _eje(iid, eje, valor, sdl, ahora, salida, estado, pantalla):
    if eje in (0, 1) or eje == (3 if sdl else 4):          # palanca izquierda; la derecha, arriba y abajo
        lados = ('IZQUIERDA', 'DERECHA') if eje == 0 else ('ARRIBA', 'ABAJO') if eje == 1 else ('SUBE', 'BAJA')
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
        _soltar(iid, origen, ahora, salida, estado, pantalla)


def _es_atajo(boton: str, pantalla: str, estado: dict) -> bool:
    from alpha_football.ui import botones_mando
    return boton in botones_mando.asignacion(pantalla, estado)


def _dibujar_como(estado: dict, pantalla: str) -> None:
    """Avisa a la interfaz con qué se está jugando. Un control ya conectado al abrir cuenta desde el principio."""
    from alpha_football.ui import botones_mando
    if not _aparatos:
        if estado.get('dispositivo') in ('xbox', 'ps'):      # lo desconectaron
            _con_teclado(estado)
    elif 'dispositivo' not in estado:
        estado['dispositivo'] = _tipo(next(iter(_aparatos)))
    estado['mando_capa'] = bool(_lt)
    botones_mando.fijar(estado, pantalla)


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
                if (t == pygame.KEYDOWN and not getattr(ev, 'mando', None)) or (t == pygame.MOUSEBUTTONDOWN and not getattr(ev, 'nav', False)) \
                        or (t == pygame.MOUSEMOTION and sum(map(abs, getattr(ev, 'rel', (0, 0)))) >= MUEVE_RATON):
                    _con_teclado(estado)
                salida.append(ev)
        for (iid, _origen), dato in _pulsados.items():       # repetición al mantener
            boton, proxima = dato
            if boton in REPITEN and ahora >= proxima and iid not in _lt and not (boton == 'RT' and _es_atajo(boton, pantalla, estado)):
                dato[1] = ahora + CADA_REPETIR
                rep = tecla(boton, pantalla, estado)
                if rep is not None:
                    salida.append(rep)
        _dibujar_como(estado, pantalla)
        return salida
    except Exception as e:
        logger.error(f"Error al leer el control: {e}", exc_info=True)
        return list(eventos)


def reiniciar() -> None:
    """Olvida los aparatos (pruebas)."""
    _aparatos.clear()
    _pulsados.clear()
    _lt.clear()
