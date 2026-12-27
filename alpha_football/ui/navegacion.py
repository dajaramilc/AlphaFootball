# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — NAVEGACIÓN POR DIRECCIÓN (teclado y control)
En cada cuadro los botones que se dibujan se registran aquí (theme.draw_button lo hace solo; las filas,
pestañas y cajas llaman a `registrar`). Con esa lista main.py, antes de la pantalla, convierte las flechas
en movimiento del foco al botón más cercano en esa dirección y Enter/Espacio en un clic sobre él, así
que la lógica de clic de cada pantalla no cambia.

Una pantalla (o parte) que ya mueve su propio foco llama a `propio()`; un diálogo que la tapa llama a
`modal()`: solo quedan sus botones. El mouse, al moverse, toma el control: el foco se oculta y Enter
vuelve a llegar a la pantalla como antes.
"""
from __future__ import annotations

import logging

import pygame

from alpha_football.ui import rueda

from alpha_football.ui.foco import marcar

logger = logging.getLogger(__name__)

FLECHAS = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
ACEPTAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
# Texto de los botones que son la acción principal, de más a menos importante (ahí arranca el foco)
PRINCIPALES = ('CONTINUAR', 'CONFIRMAR', 'REANUDAR', 'APLICAR', 'ENVIAR', 'ENTENDIDO', 'SIMULAR', 'ACEPTAR',
               'BUSCAR', 'FICHAR', 'SUBIR', 'FIRMAR', 'GUARDAR')
VUELTAS = ('VOLVER', 'SALIR', 'CANCELAR', 'DESHACER', 'CERRAR')


class _Cuadro:
    """Lo registrado mientras se dibuja el cuadro actual."""

    def __init__(self):
        self.blancos: list = []
        self.es_propio = False
        self.es_modal = False
        self.enter_pasa = False
        self.rojos: list = []          # los botones principales (rojos): Espacio pulsa el único que haya
        self.teclas: dict = {}         # con el control: las teclas que se ven dibujadas y lo que dicen


_cuadro = _Cuadro()
# Lo del cuadro ya dibujado: con esto se atienden los eventos del siguiente
_vista = {'pantalla': None, 'blancos': [], 'propio': True, 'foco': None, 'enter_pasa': False, 'rojo': None, 'teclas': {}}
# Aquí el rojo gasta plata, firma o decide algo: Espacio sigue siendo como Enter, sobre lo que tenga el foco
SIN_ESPACIO = {'menu', 'edit_screen', 'negociacion_screen', 'ofertas_screen', 'ofertas_dt_screen', 'contrato_dt_screen', 'despido_screen',
               'historia_screen', 'torneo_libre_screen', 'retos_screen', 'options_screen', 'save_slots_screen', 'match_screen'}


# ════════════════════════════════════════════════════════════ registro (mientras se dibuja)

def registrar(rect, texto: str = '', **datos) -> None:
    """Un botón dibujado. Datos: principal, forzar (el foco salta ahí al aparecer), fila=<lista>, sel,
    primera, ultima, enter (Enter llega a la pantalla), al_enfocar (en vez del clic al enfocar la fila),
    informa (solo explica algo: nunca es el foco inicial), pestana=<grupo>, activa, campo='texto'|'num', ok_enter, der=<rect al que lleva →>."""
    try:
        r = pygame.Rect(rect)
        for b in _cuadro.blancos:
            if b['rect'] == r:
                b.update(datos)
                b['texto'] = texto or b['texto']
                return
        if r.width > 0 and r.height > 0:
            _cuadro.blancos.append(dict(datos, rect=r, texto=texto or ''))
    except Exception as e:
        logger.error(f"No se pudo registrar el botón '{texto}': {e}")


def rojo(rect, texto: str = '') -> None:
    """Lo llama manga.boton con cada botón principal."""
    r = pygame.Rect(rect)
    if not any(q == r for q, _t in _cuadro.rojos):
        _cuadro.rojos.append((r, texto or ''))


def boton_rojo(estado: dict, pantalla: str) -> tuple | None:
    """(rect, texto) del botón rojo que pulsa Espacio, si hay uno solo y no compromete nada."""
    if pantalla in SIN_ESPACIO or _cuadro.es_propio or len(_cuadro.rojos) != 1 or estado.get('texto_activo'):
        return None
    r, t = _cuadro.rojos[0]
    return r, t or next((b['texto'] for b in _cuadro.blancos if b['rect'] == r), '')


def fila(rect, lista: str, indice: int, sel: int, total: int, **datos) -> None:
    """Fila de una lista que se mueve con ↑ ↓ en la propia pantalla (la selección sigue al foco)."""
    registrar(rect, fila=lista, sel=indice == sel, primera=indice <= 0, ultima=indice >= total - 1, **datos)


def propio() -> None:
    """La pantalla dibujada mueve su propio foco: las flechas y Enter le llegan sin tocar."""
    _cuadro.es_propio = True


def modal() -> None:
    """Empieza un diálogo encima de la pantalla: lo de abajo deja de poder enfocarse."""
    from alpha_football.ui import explicaciones      # tampoco se explica lo tapado
    explicaciones.limpiar()
    rueda.bloquear()
    _cuadro.blancos = []
    _cuadro.rojos = []
    _cuadro.teclas = {}
    _cuadro.es_modal = True
    _cuadro.es_propio = False      # el diálogo pide `propio()` otra vez si mueve su foco
    _cuadro.enter_pasa = False


def enter_libre() -> None:
    """Enter es un atajo de la pantalla hasta que el jugador mueva el foco (partido en vivo)."""
    _cuadro.enter_pasa = True


def enfocar(rect) -> None:
    """Lleva el foco a ese botón (un atajo que salta a una parte de la pantalla)."""
    _vista['foco'] = pygame.Rect(rect)


def olvidar(estado: dict, pantalla: str) -> None:
    """Al volver a `pantalla` el foco arranca en su acción principal, no donde quedó."""
    memoria = estado.get('nav_memoria') or {}
    for clave in [c for c in memoria if c.startswith(pantalla + '|')]:
        memoria.pop(clave)


def con_ventana() -> bool:
    """¿El cuadro que se está dibujando lleva un diálogo encima?"""
    return _cuadro.es_modal


def tecla_dibujada(tecla: str, dice: str) -> None:
    """Un botón o una etiqueta con su tecla a la vista («VENDER (T)»): el control le busca un botón suyo."""
    dice = str(dice).strip()
    _cuadro.teclas.setdefault(tecla, dice[:1].upper() + dice[1:].lower() if dice.isupper() else dice)


def teclas_dibujadas() -> dict:
    return _vista.get('teclas') or {}


def tiene_foco(rect) -> bool:
    foco = _vista.get('foco')
    return bool(foco) and not _vista.get('propio') and pygame.Rect(rect).collidepoint(foco.center)


def hay_pestanas() -> bool:
    return any(b.get('pestana') for b in _vista['blancos'])


def hay_ventana() -> bool:
    """¿Lo último dibujado tenía un diálogo encima?"""
    return str(_vista.get('clave', '')).endswith('|1')


def activa(estado: dict) -> bool:
    """¿Mueve el foco este módulo en la pantalla dibujada? (para no pintar otro cursor encima)."""
    return bool(estado.get('nav_activa')) and not estado.get('nav_raton')


# ════════════════════════════════════════════════════════════ geometría

def _hueco(a0, a1, b0, b1) -> int:
    return max(0, b0 - a1, a0 - b1)


def vecino(blancos: list, origen: pygame.Rect, dx: int, dy: int):
    """Índice del blanco más cercano desde `origen` en la dirección dada, o None."""
    mejor, mejor_puntos = None, None
    for i, b in enumerate(blancos):
        r = b['rect']
        if r == origen:
            continue
        if dx:
            avance = (r.centerx - origen.centerx) * dx
            borde = r.left - origen.right if dx > 0 else origen.left - r.right
            lado = _hueco(origen.top, origen.bottom, r.top, r.bottom)
            centros = abs(r.centery - origen.centery)
        else:
            avance = (r.centery - origen.centery) * dy
            borde = r.top - origen.bottom if dy > 0 else origen.top - r.bottom
            lado = _hueco(origen.left, origen.right, r.left, r.right)
            centros = abs(r.centerx - origen.centerx)
        if avance <= 0:
            continue
        # primero lo que está en la misma franja (misma fila o columna), luego lo más cerca
        puntos = (max(0, borde) + lado * 3 + centros * 0.2) + (0 if lado == 0 else 200)
        if mejor_puntos is None or puntos < mejor_puntos:
            mejor, mejor_puntos = i, puntos
    return mejor


def _principal(blancos: list) -> int:
    if any(b.get('informa') for b in blancos) and not all(b.get('informa') for b in blancos):      # lo que solo explica no sale elegido al entrar
        utiles = [b for b in blancos if not b.get('informa')]
        return next(i for i, b in enumerate(blancos) if b is utiles[_principal(utiles)])
    for i, b in enumerate(blancos):
        if b.get('principal'):
            return i
    for i, b in enumerate(blancos):
        if b.get('sel') and b.get('enter'):
            return i
    for palabra in PRINCIPALES:
        for i, b in enumerate(blancos):
            if b['texto'].upper().startswith(palabra):
                return i
    for i, b in enumerate(blancos):
        if b.get('sel'):
            return i
    for i, b in enumerate(blancos):
        if not b.get('pestana') and not b['texto'].upper().startswith(VUELTAS):
            return i
    return 0


def _indice(blancos: list, rect) -> int | None:
    """El blanco que está donde estaba `rect` (igual, o el que contiene su centro)."""
    if rect is None:
        return None
    for i, b in enumerate(blancos):
        if b['rect'] == rect:
            return i
    centro = pygame.Rect(rect).center
    hay = [i for i, b in enumerate(blancos) if b['rect'].collidepoint(centro)]
    return min(hay, key=lambda i: blancos[i]['rect'].width * blancos[i]['rect'].height) if hay else None


# ════════════════════════════════════════════════════════════ eventos (antes de la pantalla)

def _clic(pos) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos, nav=True)


def _pestanas(paso: int) -> pygame.event.Event | None:
    """LB / RB: clic en la pestaña anterior / siguiente a la activa."""
    tabs = [b for b in _vista['blancos'] if b.get('pestana')]
    if not tabs:
        return None
    grupo = tabs[0]['pestana']
    tabs = [b for b in tabs if b['pestana'] == grupo]
    actual = next((i for i, b in enumerate(tabs) if b.get('activa')), 0)
    return _clic(tabs[(actual + paso) % len(tabs)]['rect'].center)


def _con_tab(estado: dict, pantalla: str) -> bool:
    from alpha_football.ui import atajos
    return 'Tab ' in atajos.texto_teclado(pantalla, estado)


def _enfocar(estado: dict, b: dict, salida: list) -> None:
    """Pone el foco en `b`; en una fila de lista la selección va con él."""
    _vista['foco'] = b['rect'].copy()
    if b.get('al_enfocar'):
        b['al_enfocar']()
    elif b.get('fila') and not b.get('sel'):
        salida.append(_clic(b['rect'].center))


def procesar(estado: dict, eventos: list, pantalla: str) -> list:
    """Convierte las flechas y Enter del cuadro según lo dibujado en el anterior."""
    eventos = rueda.procesar(eventos)
    try:
        for ev in eventos:
            if ev.type == pygame.MOUSEMOTION and any(getattr(ev, 'rel', (0, 0))):
                estado['nav_raton'] = True
            elif ev.type == pygame.MOUSEBUTTONDOWN and not getattr(ev, 'nav', False) and ev.button == 1:
                estado['nav_raton'] = True
                i = _indice(_vista['blancos'], pygame.Rect(ev.pos, (1, 1)))
                if i is not None:
                    _vista['foco'] = _vista['blancos'][i]['rect'].copy()
        if estado.get('ayuda_abierta') or _vista['pantalla'] != pantalla:
            return list(eventos)

        salida: list = []
        blancos = _vista['blancos']
        for ev in eventos:
            lb_rb = getattr(ev, 'mando', None) in ('LB', 'RB')
            if lb_rb:
                paso = -1 if ev.mando == 'LB' else 1
                clic = _pestanas(paso)
                if clic is None and _con_tab(estado, pantalla):      # sus secciones se pasan con Tab
                    clic = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=pygame.KMOD_SHIFT if paso < 0 else 0,
                                              unicode='', scancode=0)
                salida.append(clic or pygame.event.Event(
                    pygame.KEYDOWN, key=pygame.K_LEFT if paso < 0 else pygame.K_RIGHT, mod=0, unicode='',
                    scancode=0))
                continue
            if ev.type != pygame.KEYDOWN or _vista['propio'] or not blancos:
                salida.append(ev)
                continue
            i = _indice(blancos, _vista['foco'])
            if ev.key in FLECHAS:
                oculto = estado.get('nav_raton')
                estado['nav_raton'] = False
                _vista['enter_pasa'] = False
                if i is None or oculto:            # primera flecha: solo se muestra el foco
                    _enfocar(estado, blancos[_principal(blancos) if i is None else i], salida)
                    continue
                dx, dy = FLECHAS[ev.key]
                b = blancos[i]
                # en una lista, ↑ ↓ los atiende la pantalla (así se desplaza); el foco sigue a la selección
                if dy and b.get('fila') and b.get('sel') and not b.get('ultima' if dy > 0 else 'primera'):
                    estado['nav_seguir'] = b['fila']
                    salida.append(ev)
                    continue
                j = _indice(blancos, b['der']) if dx > 0 and b.get('der') else None
                if j is None:
                    j = vecino(blancos, b['rect'], dx, dy)
                if j is None:                      # nada en esa dirección: la tecla sigue a la pantalla
                    salida.append(ev)
                else:
                    _enfocar(estado, blancos[j], salida)
                continue
            if ev.key == pygame.K_SPACE and _vista.get('rojo') and not estado.get('texto_activo') and not getattr(ev, 'mando', None):
                salida.append(_clic(_vista['rojo'].center))        # Espacio: siempre el botón rojo
                continue
            if ev.key in ACEPTAR:
                pad = getattr(ev, 'mando', None)
                if pad:
                    estado['nav_raton'] = False
                if not pad and (estado.get('nav_raton') or _vista['enter_pasa']):
                    salida.append(ev)
                    continue
                b = blancos[i] if i is not None else blancos[_principal(blancos)]
                escribiendo = estado.get('texto_activo') and not pad
                if (b.get('enter') and ev.key != pygame.K_SPACE) or (escribiendo and (b.get('campo') or i is None)):
                    salida.append(ev)
                else:
                    salida.append(_clic(b['rect'].center))
                continue
            salida.append(ev)
        return salida
    except Exception as e:
        logger.error(f"Error en la navegación de {pantalla}: {e}", exc_info=True)
        return list(eventos)


def clave() -> str:
    """Qué hay en pantalla: 'pantalla|paso del menú|1 si hay una ventana encima'."""
    return _vista.get('clave', '')


def enfocado() -> dict | None:
    """El blanco que tiene el foco (None en pantallas con foco propio)."""
    if _vista['propio']:
        return None
    i = _indice(_vista['blancos'], _vista['foco'])
    return None if i is None else _vista['blancos'][i]


def blancos() -> list:
    """Lo registrado en el último cuadro terminado (lo usan las pruebas)."""
    return list(_vista['blancos'])


# ════════════════════════════════════════════════════════════ cuadro

def empezar() -> None:
    global _cuadro
    rueda.empezar()
    _cuadro = _Cuadro()


def terminar(screen, estado: dict, pantalla: str) -> None:
    """Fin del dibujo: decide dónde queda el foco, lo pinta y lo recuerda por pantalla."""
    rueda.terminar()
    try:
        nuevos = _cuadro.blancos
        es_propio = _cuadro.es_propio
        clave = f"{pantalla}|{estado.get('menu_step', '') if pantalla == 'menu' else ''}|{int(_cuadro.es_modal)}"
        memoria = estado.setdefault('nav_memoria', {})
        misma = _vista.get('clave') == clave
        antes = _vista['blancos'] if misma else []
        rect = None
        if nuevos and not es_propio:
            seguir = estado.pop('nav_seguir', None)
            nuevo_forzado = next((b for b in nuevos if b.get('forzar')
                                  and not any(a.get('forzar') and a['rect'] == b['rect'] for a in antes)), None)
            i = None
            if nuevo_forzado is not None:
                i = nuevos.index(nuevo_forzado)
            elif seguir:
                i = next((k for k, b in enumerate(nuevos) if b.get('fila') == seguir and b.get('sel')), None)
            if i is None and misma:
                i = _indice(nuevos, _vista['foco'])
            if i is None and not _cuadro.es_modal:
                i = _indice(nuevos, memoria.get(clave))
                if i is not None and nuevos[i].get('fila') and not nuevos[i].get('sel'):     # la lista se movió: manda lo elegido
                    lista = nuevos[i]['fila']
                    i = next((k for k, b in enumerate(nuevos) if b.get('fila') == lista and b.get('sel')), i)
            if i is None:
                i = _principal(nuevos)
            rect = nuevos[i]['rect'].copy()
            memoria[clave] = rect
        _vista.update(pantalla=pantalla, clave=clave, blancos=nuevos, teclas=_cuadro.teclas, propio=es_propio, foco=rect,
                      rojo=(boton_rojo(estado, pantalla) or (None,))[0],
                      enter_pasa=_cuadro.enter_pasa if not misma else (_cuadro.enter_pasa and _vista['enter_pasa']))
        estado['nav_activa'] = rect is not None
        if rect is not None and not estado.get('nav_raton') and not estado.get('ayuda_abierta'):
            marcar(screen, rect)
    except Exception as e:
        logger.error(f"No se pudo dibujar el foco en {pantalla}: {e}", exc_info=True)


def reiniciar() -> None:
    """Olvida lo dibujado (pruebas)."""
    rueda.reiniciar()
    empezar()
    _vista.clear()
    _vista.update(pantalla=None, blancos=[], propio=True, foco=None, enter_pasa=False, rojo=None, teclas={})
