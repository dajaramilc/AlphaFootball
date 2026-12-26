# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ciudad deportiva (Pygame)
La ciudad vista desde un dron a la izquierda y la ficha de la instalación elegida a la derecha.
Desde el aire, flechas o ratón eligen y Enter o clic bajan a la zona; abajo, Enter construye, las flechas vuelan a la vecina y Esc
sube. A la derecha del todo se pasa a los botones de la ficha. Encima van las ventanas (obra, especialidad, encargado, suceso,
informe) y la inauguración. La lógica vive en ciudad.py y ciudad_sucesos.py; el dron, en ciudad_vista.py; el dibujo, en
ciudad_dron.py (la escena), ciudad_maquetas.py (los edificios), ciudad_gente.py (gente y carros) y ciudad_volumen.py (la cámara).
"""
from __future__ import annotations

import logging
import math
import time
from datetime import datetime, timedelta
from typing import Optional

import pygame

from alpha_football import calendario as CAL, ciudad as C, ciudad_sucesos as CS, estadios, identidad, sonidos
from alpha_football.ciudad_datos import BUENOS, MALOS, NIVEL_PAREJA, RAMAS, SUCESOS
from alpha_football.ui import ciudad_dron as D, ciudad_estadio, estadio_screen, manga as M, navegacion, vinetas as V
from alpha_football.ui.ciudad_maquetas import LOTES
from alpha_football.ui.ciudad_vista import Vista
from alpha_football.ui.ciudad_volumen import mezcla
from alpha_football.ui.theme import draw_gradient_bg

logger = logging.getLogger(__name__)

R_PANO = pygame.Rect(16, 60, D.ANCHO, 636)             # termina en y=696 (barra de atajos)
R_VISTA = pygame.Rect(R_PANO.x, R_PANO.y, R_PANO.w, D.ALTO)
R_FICHA = pygame.Rect(944, 60, 320, 636)
R_MINIS = pygame.Rect(R_FICHA.x + 14, R_FICHA.y + 50, R_FICHA.w - 28, 118)
R_RAMA = pygame.Rect(R_FICHA.x + 14, 350, R_FICHA.w - 28, 34)
R_ENCARGADO = pygame.Rect(R_FICHA.x + 14, 390, R_FICHA.w - 28, 50)
R_PAREJA = pygame.Rect(R_FICHA.x + 14, 446, R_FICHA.w - 28, 42)
R_CONSTRUIR = pygame.Rect(R_FICHA.x + 14, R_FICHA.bottom - 58, R_FICHA.w - 28, 46)
R_SUCESO = pygame.Rect(R_PANO.right - 176, R_VISTA.bottom + 2, 174, 26)
R_VER = pygame.Rect(R_VISTA.right - 232, R_VISTA.bottom - 48, 218, 36)
R_SUBIR = pygame.Rect(R_VISTA.x + 18, R_VISTA.y + 18, 226, 34)
R_FANTASMA = pygame.Rect(R_VISTA.right - 218, R_VISTA.y + 18, 200, 34)
R_VENTANA = pygame.Rect(250, 62, 780, 620)
R_SI = pygame.Rect(R_VENTANA.right - 320, R_VENTANA.bottom - 62, 300, 46)
R_NO = pygame.Rect(R_VENTANA.x + 20, R_VENTANA.bottom - 62, 300, 46)
MS_AVISO = 4000
BIEN = (28, 122, 72)
AMARILLO = (255, 214, 60)
ARRIBA = D.general()
_VISTA: dict = {}                                       # la del que está jugando: {'de': id del estado, 'vista': Vista}


def rect_rotulo(k: str) -> pygame.Rect:
    """El letrero de una instalación en la vista general."""
    x, y, _w, d = LOTES[k]
    cx, b = ARRIBA.punto(x, y - d / 2 + .3, 0)
    ancho = M.fuente(14, 'negrita').size(C.INSTALACIONES[k]['nombre'])[0] + 18
    r = pygame.Rect(R_VISTA.x + round(cx) - ancho // 2, R_VISTA.y + round(b) - (4 if k == 'estadio' else 22), ancho, 32)
    return r.clamp(R_VISTA.inflate(-12, -8))


def rect_edificio(k: str) -> pygame.Rect:
    """El terreno de una instalación en la vista general, en coordenadas de pantalla."""
    x, y, w, d = LOTES[k]
    q = ARRIBA.puntos([(x + sx * w / 2, y + sy * d / 2, 0) for sx in (-1, 1) for sy in (-1, 1)])
    x0, y0 = min(p[0] for p in q), min(p[1] for p in q)
    r = pygame.Rect(R_VISTA.x + round(x0), R_VISTA.y + round(y0), round(max(p[0] for p in q) - x0), round(max(p[1] for p in q) - y0))
    return r.clip(R_VISTA)


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER), 'construir': R_CONSTRUIR, 'pano': R_PANO, 'ficha': R_FICHA,
            'rama': R_RAMA, 'encargado': R_ENCARGADO, 'suceso': R_SUCESO, 'subir': R_SUBIR, 'fantasma': R_FANTASMA,
            'ver': R_VER, 'edificios': {k: rect_edificio(k) for k in C.ORDEN}}


def _salir(estado: dict) -> str:
    for k in ('ciudad_confirma', 'ciudad_msg', 'ciudad_vent', 'ciudad_foco', 'ciudad_zona', '_ciu_estreno', '_ciu_telon', '_ciu_caras'):
        estado.pop(k, None)
    _VISTA.clear()
    return 'league_screen'


def _hora(estado: dict) -> str:
    hora = estado.get('ciudad_hora')
    return D.hora_de(datetime.now().hour if hora is None else int(hora))


def _vecino(sel: str, dx: int, dy: int) -> Optional[str]:
    centros = {k: ARRIBA.punto(LOTES[k][0], LOTES[k][1], 0) for k in C.ORDEN}
    blancos = [{'rect': pygame.Rect(round(centros[k][0]) - 40, round(centros[k][1]) - 30, 80, 60)} for k in C.ORDEN]
    i = navegacion.vecino(blancos, blancos[C.ORDEN.index(sel)]['rect'], dx, dy)
    if i is None:
        return None
    a, b = centros[sel], centros[C.ORDEN[i]]
    if (dx and abs(b[0] - a[0]) < 80) or (dy and abs(b[0] - a[0]) > 200):      # de lado, a otra columna; arriba y abajo, en la misma
        return None
    return C.ORDEN[i]


def _quieto(estado: dict) -> bool:
    """Sin animaciones: nada vuela ni gira."""
    return not estado.get('animaciones', True) or bool(M.LECTURA.get('quieto'))


def _bajar(estado: dict, k: Optional[str]) -> None:
    """Manda el dron a una instalación, o de vuelta al aire con None."""
    if k:
        estado['ciudad_sel'] = k
    estado['ciudad_zona'] = k


def hay_fantasma(estado: dict) -> bool:
    """¿La zona donde está el dron tiene un nivel siguiente por mostrar?"""
    k = estado.get('ciudad_zona')
    return bool(k) and C.nivel(estado, k) < C.NIVEL_MAX and C.obra_de(estado, k) is None


def _tocar_vista(estado: dict, pos: tuple) -> None:
    """Un clic sobre la ciudad: a una instalación se baja; abajo, en el suelo se vuelve a subir."""
    zona = estado.get('ciudad_zona')
    if zona and R_SUBIR.collidepoint(pos):
        _bajar(estado, None)
        return
    if hay_fantasma(estado) and R_FANTASMA.collidepoint(pos):
        estado['ciudad_fantasma'] = not estado.get('ciudad_fantasma', True)
        return
    k = None if zona else next((k for k in C.ORDEN if rect_rotulo(k).collidepoint(pos)), None)
    vista = _vista(estado)
    if k is None:
        k = vista.en(pos[0] - R_VISTA.x, pos[1] - R_VISTA.y)
    if k and k != zona:
        _bajar(estado, k)
    elif zona and not k:
        _bajar(estado, None)


def _avisar(estado: dict, texto: str, malo: bool = False) -> None:
    estado['ciudad_msg'] = (texto, pygame.time.get_ticks() + MS_AVISO, malo)


def _pedir(estado: dict, sel: str) -> None:
    ok, motivo = C.puede_construir(estado, sel)
    if ok:
        estado['ciudad_confirma'] = {'k': sel, 'si': True}
    else:
        _avisar(estado, motivo, True)


def _resolver(estado: dict, si: bool) -> None:
    conf = estado.pop('ciudad_confirma', None)
    if conf and si:
        ok, texto = C.construir(estado, conf['k'])
        if ok and estado.get('animaciones', True):
            sonidos.tocar('obra')
        _avisar(estado, texto, not ok)


# ════════════════════════════════════════════════════════════ ventanas: especialidad, encargado, suceso e informe

def _abrir(estado: dict, tipo: str, sel: str) -> None:
    if tipo == 'construir':
        _pedir(estado, sel)
    elif tipo == 'rama':
        corte = C.corte_actual(estado, sel)
        if corte is None:
            _avisar(estado, "Las especialidades empiezan en el nivel 3.", True)
        else:
            estado['ciudad_vent'] = {'tipo': 'rama', 'k': sel, 'i': 0, 'corte': corte}
    elif tipo == 'suceso':
        if CS.activo(estado):
            estado['ciudad_vent'] = {'tipo': 'suceso', 'i': 0}
    elif tipo == 'informe':
        if sel == 'analisis':
            estado['ciudad_vent'] = {'tipo': 'informe', 'i': 0}
    else:
        estado['ciudad_vent'] = {'tipo': 'encargado', 'k': sel, 'i': 0}


def _cortes(estado: dict, k: str) -> list:
    return [n for n in C.CORTES_RAMA if n <= C.nivel(estado, k)]


def rects_opciones(estado: dict, v: dict) -> list:
    """Las cajas que se eligen en la ventana abierta."""
    x, y, w = R_VENTANA.x + 20, R_VENTANA.y, R_VENTANA.w - 40
    if v['tipo'] == 'rama':
        return [pygame.Rect(x + i * (w // 2 + 8), y + 116, w // 2 - 8, 410) for i in range(2)]
    if v['tipo'] == 'encargado':
        return [pygame.Rect(x + i * (w // 3 + 4), y + 128, w // 3 - 8, 412) for i in range(3)]
    if v['tipo'] == 'suceso' and 'dice' not in v:
        return [pygame.Rect(x, y + 398 + i * 70, w, 62) for i in range(3)]
    return [pygame.Rect(R_VENTANA.centerx - 150, R_VENTANA.bottom - 62, 300, 46)]


def rects_cortes(estado: dict, k: str) -> dict:
    return {n: pygame.Rect(R_VENTANA.x + 20 + i * 170, R_VENTANA.y + 66, 160, 36) for i, n in enumerate(_cortes(estado, k))}


def _elegir(estado: dict, v: dict) -> None:
    """Enter o clic sobre la caja `v['i']`."""
    if v['tipo'] == 'rama':
        ok, texto = C.elegir_rama(estado, v['k'], v['corte'], 'ab'[v['i']])
    elif v['tipo'] == 'encargado':
        ok, texto = C.contratar(estado, v['k'], C.candidatos(estado, v['k'])[v['i']])
    elif v['tipo'] == 'suceso' and 'dice' not in v:
        cual = (CS.activo(estado) or {}).get('id')
        ok, texto = CS.resolver(estado, v['i'])
        if ok:
            v.update(dice=texto, id=cual, i=0)
            return
    else:
        estado.pop('ciudad_vent', None)
        return
    if ok:
        estado.pop('ciudad_vent', None)
    _avisar(estado, texto, not ok)


def _evento_ventana(estado: dict, v: dict, ev) -> None:
    opciones = rects_opciones(estado, v)
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        for i, r in enumerate(opciones):
            if r.collidepoint(ev.pos):
                v['i'] = i
                _elegir(estado, v)
                return
        if v['tipo'] == 'rama':
            for n, r in rects_cortes(estado, v['k']).items():
                if r.collidepoint(ev.pos):
                    v['corte'] = n
                    return
        if not R_VENTANA.collidepoint(ev.pos):
            estado.pop('ciudad_vent', None)
    elif ev.type == pygame.MOUSEMOTION:
        v['i'] = next((i for i, r in enumerate(opciones) if r.collidepoint(ev.pos)), v['i'])
    elif ev.type == pygame.KEYDOWN:
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            estado.pop('ciudad_vent', None)
        elif ev.key in navegacion.ACEPTAR:
            _elegir(estado, v)
        elif v['tipo'] == 'rama' and ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
            cortes = _cortes(estado, v['k'])
            v['corte'] = cortes[(cortes.index(v['corte']) + 1) % len(cortes)]
        elif ev.key in navegacion.FLECHAS or ev.key == pygame.K_TAB:
            paso = sum(navegacion.FLECHAS.get(ev.key, (1, 0)))
            v['i'] = max(0, min(len(opciones) - 1, v['i'] + paso))


# ════════════════════════════════════════════════════════════ inauguración

def _estreno(estado: dict) -> Optional[dict]:
    """El estreno que toca mostrar (y su reloj), o None."""
    c = C.asegurar(estado)
    if not c['estrenos']:
        estado.pop('_ciu_estreno', None)
        return None
    e = estado.get('_ciu_estreno')
    if not e or (e['k'], e['a']) != (c['estrenos'][0]['k'], c['estrenos'][0]['a']):
        estado['ciudad_sel'], estado['ciudad_foco'] = c['estrenos'][0]['k'], None
        e = estado['_ciu_estreno'] = {**c['estrenos'][0], 'ini': pygame.time.get_ticks()}
    if _quieto(estado):                                 # sin animaciones, directo al final
        e['ini'] = pygame.time.get_ticks() - D.MS_ESTRENO
    return e


def _pasar_estreno(estado: dict, e: dict) -> None:
    """La primera pulsación salta al final; la segunda cierra (y si toca, abre la especialidad)."""
    if pygame.time.get_ticks() - e['ini'] < D.MS_ESTRENO:
        e['ini'] = pygame.time.get_ticks() - D.MS_ESTRENO
        return
    C.asegurar(estado)['estrenos'].pop(0)
    estado.pop('_ciu_estreno', None)
    if _VISTA.get('de') == id(estado):
        _VISTA['vista'].terminar_estreno()
    _bajar(estado, e['k'])
    if C.corte_libre(estado, e['k']):
        _abrir(estado, 'rama', e['k'])


# ════════════════════════════════════════════════════════════ eventos

def _botones(estado: dict, sel: str) -> list:
    """Los botones de la ficha, de arriba abajo, y el del suceso si lo hay."""
    return ((['ver'] if sel == 'estadio' else []) + ['rama', 'encargado'] + (['informe'] if sel == 'analisis' else []) + ['construir']
            + (['suceso'] if CS.activo(estado) else []))


def _elegir_zona(estado: dict, k: str) -> None:
    """Con el teclado: en el aire solo se elige; abajo, el dron vuela hasta allá."""
    estado['ciudad_sel'] = k
    if estado.get('ciudad_zona'):
        _bajar(estado, k)


def _eventos(estado: dict) -> Optional[str]:
    """Atiende teclado, ratón y control. Devuelve la pantalla a la que se va, o None."""
    for ev in pygame.event.get():
        sel, foco = estado['ciudad_sel'], estado.get('ciudad_foco')
        conf, vent = estado.get('ciudad_confirma'), estado.get('ciudad_vent')
        if ev.type == pygame.QUIT:
            return 'menu'
        clic = ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
        estreno = _estreno(estado)
        if estreno and not vent and not conf:
            if clic or ev.type == pygame.KEYDOWN:
                _pasar_estreno(estado, estreno)
            continue
        if vent:
            _evento_ventana(estado, vent, ev)
            continue
        if clic:
            if conf:
                if R_SI.collidepoint(ev.pos):
                    _resolver(estado, True)
                elif R_NO.collidepoint(ev.pos) or not R_VENTANA.collidepoint(ev.pos):
                    _resolver(estado, False)
                continue
            if pygame.Rect(M.R_VOLVER).collidepoint(ev.pos):
                return _salir(estado)
            estado['ciudad_foco'] = None
            rects = {'construir': R_CONSTRUIR, 'rama': R_RAMA, 'encargado': R_ENCARGADO, 'informe': R_PAREJA, 'suceso': R_SUCESO, 'ver': R_VER}
            boton = next((b for b in _botones(estado, sel) if rects[b].collidepoint(ev.pos)), None)
            if boton:
                if boton == 'ver':
                    return estadio_screen.abrir(estado, vuelve='ciudad_screen')
                _abrir(estado, boton, sel)
                continue
            if R_VISTA.collidepoint(ev.pos):
                _tocar_vista(estado, ev.pos)
        elif ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                if conf:
                    _resolver(estado, False)
                elif foco:
                    estado['ciudad_foco'] = None
                elif estado.get('ciudad_zona'):
                    _bajar(estado, None)
                else:
                    return _salir(estado)
            elif conf:
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                    conf['si'] = not conf['si'] if ev.key == pygame.K_TAB else ev.key == pygame.K_RIGHT
                elif ev.key in navegacion.ACEPTAR:
                    _resolver(estado, conf['si'])
            elif ev.key in navegacion.FLECHAS:
                dx, dy = navegacion.FLECHAS[ev.key]
                botones = _botones(estado, sel)
                if foco in botones:
                    if dx < 0:
                        estado['ciudad_foco'] = None
                    elif dy:
                        estado['ciudad_foco'] = botones[(botones.index(foco) + dy) % len(botones)]
                else:
                    k = _vecino(sel, dx, dy)
                    if k:
                        _elegir_zona(estado, k)
                    elif dx > 0:                        # más a la derecha está la ficha
                        estado['ciudad_foco'] = 'construir'
            elif ev.key == pygame.K_TAB:
                paso = -1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1
                _elegir_zona(estado, C.ORDEN[(C.ORDEN.index(sel) + paso) % len(C.ORDEN)])
            elif sel == 'estadio' and (ev.key == pygame.K_v or (foco == 'ver' and ev.key in navegacion.ACEPTAR)):
                return estadio_screen.abrir(estado, vuelve='ciudad_screen')
            elif ev.key in navegacion.ACEPTAR:
                if foco or estado.get('ciudad_zona'):
                    _abrir(estado, foco or 'construir', sel)
                else:
                    _bajar(estado, sel)
            elif ev.key == pygame.K_n and estado.get('ciudad_zona'):
                estado['ciudad_fantasma'] = not estado.get('ciudad_fantasma', True)
            elif ev.key in ATAJOS:
                _abrir(estado, ATAJOS[ev.key], sel)
    return None


ATAJOS = {pygame.K_c: 'construir', pygame.K_x: 'rama', pygame.K_e: 'encargado', pygame.K_s: 'suceso', pygame.K_i: 'informe'}


# ════════════════════════════════════════════════════════════ panorama

def _colores(estado: dict) -> tuple:
    ficha = identidad.de(estado.get('mi_equipo'))
    return tuple(ficha['principal']), tuple(ficha['secundario'])


def _pips(screen, cx: int, y: int, n: int, lado: int = 9, obra: bool = False, lleno: tuple = AMARILLO) -> None:
    x = cx - (5 * (lado + 3) - 3) // 2
    for i in range(5):
        r = pygame.Rect(x + i * (lado + 3), y, lado, lado)
        pygame.draw.rect(screen, lleno if i < n else M.ROJO if obra and i == n else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2)


def _vista(estado: dict) -> Vista:
    """El dron de esta partida, con la ciudad de hoy."""
    datos = _datos(estado)
    if _VISTA.get('de') != id(estado):
        _VISTA.clear()
        _VISTA.update(de=id(estado), vista=Vista(datos))
    vista = _VISTA['vista']
    vista.poner(datos)
    return vista


def _avance(screen, obra: dict, cx: int, y: int) -> None:
    """El avance de la obra, siempre a la vista."""
    c = pygame.Rect(cx - 56, y, 112, 34)
    pygame.draw.rect(screen, AMARILLO, c, border_radius=4)
    pygame.draw.rect(screen, M.TINTA, c, 3, border_radius=4)
    parte, falta = obra['hechos'] / max(1, obra['total']), max(0, obra['total'] - obra['hechos'])
    M.texto(screen, f"{round(parte * 100)}% · {falta} d", (cx, c.y + 13), 16, 'negrita', M.TINTA, 'center', 100, 14)
    M.barra(screen, (c.x + 8, c.bottom - 12, c.w - 16, 7), parte, 1.0, M.ROJO, M.PAPEL)


def _estrella(screen, x: int, y: int) -> None:
    """Hay especialidad por elegir."""
    pygame.draw.circle(screen, M.TINTA, (x, y), 12)
    pygame.draw.circle(screen, BIEN, (x, y), 10)
    M.poligono(screen, [(x + (7 if i % 2 == 0 else 3) * math.sin(i * math.pi / 5), y - (7 if i % 2 == 0 else 3) * math.cos(i * math.pi / 5))
                        for i in range(10)], AMARILLO)


def _rotulo(screen, estado: dict, k: str, elegido: bool, pedido: Optional[dict]) -> None:
    r = rect_rotulo(k)
    cx, nombre, obra = r.centerx, C.INSTALACIONES[k]['nombre'], C.obra_de(estado, k)
    pygame.draw.rect(screen, AMARILLO if elegido else M.PAPEL, r, border_radius=4)
    pygame.draw.rect(screen, M.TINTA, r, 3 if elegido else 2, border_radius=4)
    M.texto(screen, nombre, (cx, r.y + 11), 14, 'negrita', M.TINTA, 'center')
    _pips(screen, cx, r.bottom - 12, C.nivel(estado, k), 8, obra is not None, M.TINTA if elegido else AMARILLO)
    if obra:                                            # el avance va con el nombre: ni la grúa del vecino lo tapa
        _avance(screen, obra, cx, r.y - 33)
    elif pedido and pedido['k'] == k:
        M.etiqueta(screen, "LA PIDEN", (cx, r.y - 8), 14, M.ROJO, 'center')
    elif C.corte_libre(estado, k):
        _estrella(screen, r.right + 8, r.y + 4)


def _tablero(screen, estado: dict, k: str, vista: Vista, pedido: Optional[dict], mouse_pos) -> None:
    """Abajo: el visor del dron, volver al aire, el interruptor del nivel siguiente y el letrero de la zona."""
    r = R_VISTA.inflate(-14, -14)
    for sx, x in ((1, r.x), (-1, r.right - 1)):
        for sy, y in ((1, r.y), (-1, r.bottom - 1)):
            for color, w in ((M.TINTA, 5), (M.PAPEL, 2)):
                pygame.draw.lines(screen, color, False, [(x + sx * 30, y), (x, y), (x, y + sy * 30)], w)
    M.boton(screen, R_SUBIR, "Volver al aire (Esc)", R_SUBIR.collidepoint(mouse_pos), px=16, registrar=False)
    n, obra = C.nivel(estado, k), C.obra_de(estado, k)
    if hay_fantasma(estado):
        prendido, encima = estado.get('ciudad_fantasma', True), R_FANTASMA.collidepoint(mouse_pos)
        pygame.draw.rect(screen, M.TONO if encima else M.PAPEL, R_FANTASMA)
        pygame.draw.rect(screen, M.TINTA, R_FANTASMA, 3)
        c = pygame.Rect(R_FANTASMA.x + 10, R_FANTASMA.centery - 8, 16, 16)
        pygame.draw.rect(screen, M.TINTA, c, 0 if prendido else 2)
        if prendido:
            pygame.draw.lines(screen, AMARILLO, False, [(c.x + 3, c.y + 8), (c.x + 7, c.y + 12), (c.x + 13, c.y + 4)], 3)
        M.texto(screen, "Ver nivel " + str(n + 1) + " (N)", (c.right + 10, R_FANTASMA.centery), 16, 'negrita', M.TINTA, 'midleft', 156, 14)
    M.etiqueta(screen, f"DRON · {round(vista.cam.ojo[2])} m", (R_VISTA.right - 22, R_VISTA.bottom - 26), 14, M.TINTA, 'midright')
    nombre = C.INSTALACIONES[k]['nombre']
    ancho = max(150, M.fuente(20, 'negrita').size(nombre)[0] + 32)
    c = pygame.Rect(R_VISTA.centerx - ancho // 2, R_VISTA.bottom - 62, ancho, 48)
    pygame.draw.rect(screen, AMARILLO, c, border_radius=4)
    pygame.draw.rect(screen, M.TINTA, c, 3, border_radius=4)
    M.texto(screen, nombre, (c.centerx, c.y + 17), 20, 'negrita', M.TINTA, 'center')
    _pips(screen, c.centerx, c.bottom - 17, n, 10, obra is not None, M.TINTA)
    if obra:
        _avance(screen, obra, c.right + 66, c.y + 7)
    elif pedido and pedido['k'] == k:
        M.etiqueta(screen, "LA PIDEN", (c.right + 10, c.centery), 14, M.ROJO, 'midleft')
    elif C.corte_libre(estado, k):
        _estrella(screen, c.right + 8, c.y + 4)


def _estadio(estado: dict) -> tuple:
    """El del club, igual al que se ve con la tecla V."""
    mi = estado.get('mi_equipo')
    return ciudad_estadio.ficha(mi if mi is not None else '', estadios.partes(estado, mi))


def _datos(estado: dict) -> dict:
    (uno, dos), c = _colores(estado), C.asegurar(estado)
    fecha = C.hoy(estado)
    est = estado.get('ciudad_estacion') or D.estacion_de(fecha, getattr(estado.get('liga'), 'tipo', ''))
    return {'uno': uno, 'dos': dos, 'niveles': dict(c['nivel']), 'ramas': {k: C.ramas_dibujo(estado, k) for k in C.ORDEN},
             'obras': [dict(o) for o in c['obras']], 'adornos': tuple(c['adornos']), 'hora': _hora(estado), 'estacion': est,
             'clima': estado.get('ciudad_clima') or D.clima_de(fecha, C.nombre_club(estado), est), 'estadio': _estadio(estado)}


MS_TELON = 420


def _tam_mini(r: pygame.Rect, n: int) -> tuple:
    """Lo que mide cada dibujo al comparar hoy con el nivel que sigue."""
    return (r.w if n == C.NIVEL_MAX else (r.w - 12) // 2, r.h)


def _telon(screen, estado: dict, sel: str, quieto: bool) -> float:
    """Cuánto está abierto el telón (0 a 1). Mientras se pinta la ciudad, cerrado; sin animaciones se pinta de una vez."""
    if quieto:
        return 1.0
    telon = estado.get('_ciu_telon')
    ahora = pygame.time.get_ticks()
    if telon is None:
        telon = estado['_ciu_telon'] = {'lista': None}
        uno, dos = _colores(estado)
        minis = []
        for k in sorted(C.ORDEN, key=lambda x: x != sel):
            n, ramas = C.nivel(estado, k), C.ramas_dibujo(estado, k)
            minis += [(k, x, uno, dos, _tam_mini(R_MINIS, n), ramas, 0, _estadio(estado)) for x in (n, n + 1) if x <= C.NIVEL_MAX]
        datos, de = _datos(estado), id(estado)

        def trabajo():
            """Pinta en el hilo del taller la ciudad y las fichas, para entrar sin tirones."""
            try:
                vista = Vista(datos)
                s = pygame.Surface((D.ANCHO, D.ALTO))
                for _ in range(20):                     # las figuras de la gente en cada paso
                    vista.escena.paso(.05)
                    vista.foto(None).dibujar(s)
                    time.sleep(.001)
                telon['vista'] = (de, vista)
                for args in minis:
                    D.miniatura(*args)
                    time.sleep(.001)
            except Exception as e:
                logger.error(f"ciudad: no se pudo preparar: {e}", exc_info=True)
            finally:
                telon['lista'] = pygame.time.get_ticks()
        V.encargar(('ciudad', id(telon)), trabajo, 0)
    if telon['lista'] is None:
        return 0.0
    if telon.get('vista'):
        de, vista = telon.pop('vista')
        if _VISTA.get('de') != de:
            _VISTA.clear()
            _VISTA.update(de=de, vista=vista)
    f = min(1.0, (ahora - telon['lista']) / MS_TELON)
    return f * f * (3 - 2 * f)


def _dibujar_telon(screen, estado: dict, abierto: float) -> None:
    """Dos hojas del color del club que se corren a los lados."""
    uno, dos = _colores(estado)
    mitad = R_PANO.w // 2
    hoja = M.capa(('ciu_telon', uno, dos), lambda: _hoja_telon(uno, dos))
    corre = round(mitad * abierto)
    antes = screen.get_clip()
    screen.set_clip(R_PANO)
    screen.blit(hoja, (R_PANO.x - corre, R_PANO.y))
    screen.blit(pygame.transform.flip(hoja, True, False), (R_PANO.x + mitad + corre, R_PANO.y))
    if not abierto:
        M.etiqueta(screen, "Barriendo la entrada…", R_PANO.center, 24, M.TINTA, 'center')
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, R_PANO, 3)


def _hoja_telon(uno: tuple, dos: tuple) -> pygame.Surface:
    s = pygame.Surface((R_PANO.w // 2, R_PANO.h))
    s.fill(uno)
    for x in range(0, s.get_width(), 46):
        pygame.draw.rect(s, mezcla(uno, M.TINTA, .22), (x, 0, 20, s.get_height()))
    pygame.draw.rect(s, dos, (0, s.get_height() - 64, s.get_width(), 26))
    pygame.draw.rect(s, M.TINTA, (0, s.get_height() - 64, s.get_width(), 26), 3)
    pygame.draw.line(s, M.TINTA, (s.get_width() - 2, 0), (s.get_width() - 2, s.get_height()), 5)
    return s


def _panorama(screen, estado: dict, sel: str, t: float, quieto: bool) -> None:
    c, mouse_pos = C.asegurar(estado), pygame.mouse.get_pos()
    zona, ahora = estado.get('ciudad_zona'), pygame.time.get_ticks()
    antes = screen.get_clip()
    screen.set_clip(R_VISTA)
    vista = _vista(estado)
    vista.ir(zona, ahora, quieto)
    vista.paso(ahora, quieto)
    if zona and not vista.volando():
        vista.adelantar_foto(_datos(estado))
    libre = zona is None and not vista.volando()
    vista.dibujar(screen, R_VISTA.topleft, ahora, quieto)
    pedido, suceso = C.pedido(estado), CS.activo(estado)
    if libre:
        vista.marcar(screen, R_VISTA.topleft, sel)
        for k in sorted(C.ORDEN, key=lambda k: k == sel):
            _rotulo(screen, estado, k, k == sel, pedido)
    elif zona and not vista.volando():
        mira = estado.get('ciudad_foco') == 'construir' or R_CONSTRUIR.collidepoint(mouse_pos)
        if estado.get('ciudad_fantasma', True) or mira:
            vista.fantasma(screen, R_VISTA.topleft, zona)
        _tablero(screen, estado, zona, vista, pedido, mouse_pos)
    donde = SUCESOS[suceso['id']]['donde'] if suceso else None
    if suceso and (libre or donde == zona) and not vista.volando():     # el globo sobre donde pasa algo
        x, y = vista.cima(donde)
        x, y = R_VISTA.x + x, max(R_VISTA.y + 74, R_VISTA.y + y - 24) + math.sin(t * 4) * 4
        pygame.draw.polygon(screen, M.TINTA, [(x - 12, y + 10), (x + 6, y + 14), (x - 14, y + 30)])
        pygame.draw.circle(screen, M.TINTA, (round(x), round(y)), 21)
        pygame.draw.circle(screen, AMARILLO, (round(x), round(y)), 18)
        M.texto(screen, "!", (round(x), round(y) + 1), 28, 'titulo', M.TINTA, 'center')
    screen.set_clip(antes)
    _franja(screen, estado)


def _franja(screen, estado: dict) -> None:
    """La franja de abajo: obras, lo que pide la directiva y el suceso."""
    c, suceso = C.asegurar(estado), CS.activo(estado)
    franja = pygame.Rect(R_PANO.x, R_VISTA.bottom, R_PANO.w, R_PANO.bottom - R_VISTA.bottom)
    pygame.draw.rect(screen, M.TINTA, franja)
    y, fin = franja.centery, (R_SUCESO.x if suceso else franja.right) - 14
    from alpha_football import directiva as DI
    oc = DI.definir_objetivo_ciudad(estado)
    izq = franja.x + 14
    if c['obras']:
        linea = "En obra: " + ", ".join(f"{C.INSTALACIONES[o['k']]['nombre']} ({C.dias_restantes(o)} d)" for o in c['obras'])
    else:
        linea = "Sin obras. El capataz juega dominó."
    mitad = izq + (fin - izq) * (.52 if c['obras'] else .42)
    M.texto(screen, linea, (izq, y), 15, 'negrita', M.PAPEL, 'midleft', mitad - izq - 12, 14)
    if oc:
        hecho = DI.cumplido_secundario(estado, oc)
        M.texto(screen, ("Cumplido: " if hecho else "Te piden: ") + oc['texto'], (fin, y), 15, 'negrita',
                (150, 232, 170) if hecho else AMARILLO, 'midright', fin - mitad, 14)
    if suceso:
        M.boton(screen, R_SUCESO, "¡PASÓ ALGO! (S)", R_SUCESO.collidepoint(pygame.mouse.get_pos()), principal=True, px=16, registrar=False)
    pygame.draw.rect(screen, M.TINTA, R_PANO, 3)


# ════════════════════════════════════════════════════════════ ficha

def _cara(screen, r: pygame.Rect, e: dict, borde: int = 2) -> None:
    """El retrato del encargado, sobre un fondo de su color."""
    from alpha_football.ui import figuras_tinta as F, laminas as L
    fondo = ((250, 200, 110), (150, 206, 220), (240, 164, 138), (176, 210, 150))[int(e['id']) % 4]

    def pintar(c):
        c.caja(0, 0, 960, 600, fondo)
        F.busto(c, 480, 250, 1.35, F.persona({'id': e['id'], 'nombre': e['nombre']}, '', traje=True), boca=1)
        return 480, 270
    try:
        L.en_pantalla(screen, r, ('encargado', e['id'], e['nombre']), pintar, borde)
    except Exception as ex:
        logger.error(f"ciudad: sin cara de {e.get('nombre')}: {ex}", exc_info=True)
        pygame.draw.rect(screen, fondo, r)


def _comparacion(screen, estado: dict, k: str, n: int, r: pygame.Rect, listas: bool = True) -> None:
    """Hoy a la izquierda y el nivel que sigue a la derecha, dibujados."""
    uno, dos = _colores(estado)
    ramas, tam = C.ramas_dibujo(estado, k), _tam_mini(r, n)
    niveles = [(n, "HOY", M.TINTA)] + ([(n + 1, f"NIVEL {n + 1}", M.ROJO)] if n < C.NIVEL_MAX else [])
    for i, (nivel, titulo, color) in enumerate(niveles):
        caja = pygame.Rect(r.x + i * (tam[0] + 12), r.y, *tam)
        if listas:
            screen.blit(D.miniatura(k, nivel, uno, dos, tam, ramas, 0, _estadio(estado)), caja.topleft)
        else:
            pygame.draw.rect(screen, M.TONO, caja)
        pygame.draw.rect(screen, color, caja, 3)
        M.etiqueta(screen, titulo, (caja.x + 5, caja.y + 13), 14, color, 'midleft')


def _boton_fila(screen, r: pygame.Rect, foco: bool, encima: bool, llama: bool = False) -> None:
    pygame.draw.rect(screen, AMARILLO if llama else M.TONO if encima or foco else M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 2)
    if foco:
        pygame.draw.rect(screen, M.ROJO, r.inflate(8, 8), 3)


def _fila_rama(screen, estado: dict, sel: str, foco: bool, mouse_pos) -> None:
    r, corte = R_RAMA, C.corte_actual(estado, sel)
    _boton_fila(screen, r, foco, bool(corte) and r.collidepoint(mouse_pos), bool(C.corte_libre(estado, sel)))
    if corte is None:
        t, color = "Especialidad: desde el nivel 3", M.GRIS
    elif C.corte_libre(estado, sel):
        t, color = f"¡Elige especialidad del nivel {corte}! (X)", M.TINTA
    else:
        nombres = [RAMAS[sel][x]['nombre'] for x in C.ramas_dibujo(estado, sel)]
        if len(nombres) == 2 and nombres[0] == nombres[1]:
            nombres = [f"{nombres[0]} ×2"]
        t, color = (" + ".join(nombres) + " (X)") if nombres else "Montar una especialidad (X)", M.TINTA
    M.texto(screen, t, (r.x + 10, r.centery), 15, 'negrita', color, 'midleft', r.w - 20, 14)


def _caras_listas(estado: dict, k: str) -> None:
    """Manda a pintar las caras de los tres candidatos de `k`, para que su ventana abra sin tirón."""
    if estado.get('_ciu_caras') == k or not estado.get('animaciones', True):
        return
    estado['_ciu_caras'] = k
    tres, r = C.candidatos(estado, k), rects_opciones(estado, {'tipo': 'encargado'})[0]
    actual = C.encargado(estado, k)

    def trabajo():
        s = pygame.Surface((1280, 720))
        for e in tres:
            _cara(s, pygame.Rect(r.x + 14, r.y + 14, r.w - 28, 142), e, 3)
            _cara(s, pygame.Rect(R_ENCARGADO.x, R_ENCARGADO.y, 66, R_ENCARGADO.h), e)
        if actual:
            _cara(s, pygame.Rect(R_VENTANA.x + 20, R_VENTANA.y + 64, 72, 54), actual)
    V.encargar(('caras ciudad', k), trabajo)


def _fila_encargado(screen, estado: dict, sel: str, foco: bool, mouse_pos) -> None:
    r, e = R_ENCARGADO, C.encargado(estado, sel)
    _boton_fila(screen, r, foco, r.collidepoint(mouse_pos))
    if e is None:
        M.texto(screen, "Sin encargado", (r.x + 10, r.y + 16), 15, 'negrita', M.TINTA, 'midleft')
        M.texto(screen, "Contratar uno entre tres (E)", (r.x + 10, r.y + 35), 14, 'texto', M.GRIS, 'midleft', r.w - 20)
        return
    _cara(screen, pygame.Rect(r.x, r.y, 66, r.h), e)
    x, w = r.x + 76, r.w - 84
    M.texto(screen, e['nombre'], (x, r.y + 15), 15, 'negrita', M.TINTA, 'midleft', w, 14)
    d = M.texto(screen, BUENOS[e['bueno']]['nombre'], (x, r.y + 35), 14, 'negrita', BIEN, 'midleft')
    if e.get('malo') in MALOS:
        M.texto(screen, f"pero {MALOS[e['malo']]['nombre'].lower()}", (d.right + 5, r.y + 35), 14, 'negrita', M.ROJO, 'midleft',
                r.right - d.right - 10)


def _fila_pareja(screen, estado: dict, sel: str, foco: bool, mouse_pos) -> None:
    r = R_PAREJA
    if sel == 'analisis':                               # aquí manda el informe del rival; la pareja va en la ventana
        _boton_fila(screen, r, foco, r.collidepoint(mouse_pos))
        M.texto(screen, "Informe del próximo rival (I)", (r.x + 10, r.centery), 15, 'negrita', M.TINTA, 'midleft', r.w - 20, 14)
        return
    p = C.pareja_de(sel)
    otra, como = p['b'] if p['a'] == sel else p['a'], C.estado_pareja(estado, p)
    color = BIEN if como == 'activa' else M.TINTA
    t = {'activa': f"«{p['nombre']}» en marcha", 'heredada': f"«{p['nombre']}»: ya venía con el club",
         'falta': f"Pareja: {C.INSTALACIONES[otra]['nombre']}"}[como]
    M.texto(screen, t, (r.x, r.y + 10), 14, 'negrita', color, 'midleft', r.w, 14)
    dice = p['dice'] if como != 'falta' else f"Las dos en {NIVEL_PAREJA}: {p['dice']}"
    M.texto(screen, dice, (r.x, r.y + 30), 14, 'texto', color if como == 'activa' else M.GRIS, 'midleft', r.w, 14)


def _ficha(screen, estado: dict, sel: str, mouse_pos, minis: bool = True) -> None:
    info, n, foco = C.INSTALACIONES[sel], C.nivel(estado, sel), estado.get('ciudad_foco')
    r = R_FICHA
    M.vineta(screen, r)
    x, ancho = r.x + 14, r.w - 28
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.w, 42))
    M.texto(screen, info['nombre'], (x, r.y + 22), 28, 'titulo', M.PAPEL, 'midleft', 212, 18)
    _pips(screen, r.right - 46, r.y + 15, n, 11, C.obra_de(estado, sel) is not None)
    _comparacion(screen, estado, sel, n, R_MINIS, minis)
    lados = [(n, x, M.TINTA)] + ([(n + 1, x + ancho // 2 + 6, M.ROJO)] if n < C.NIVEL_MAX else [])
    for nivel, lx, color in lados:
        w = ancho // 2 - 6 if len(lados) == 2 else ancho
        for i, ln in enumerate(M.lineas(info['niveles'][nivel - 1], w, 14, 'negrita', 2)):
            M.texto(screen, ln, (lx + w // 2, r.y + 180 + i * 16), 14, 'negrita', color, 'center')
    y = r.y + 212
    pygame.draw.line(screen, M.TINTA, (x, y), (r.right - 14, y), 2)
    despues = C.efectos(estado, sel, n + 1) if n < C.NIVEL_MAX else None
    for i, (rotulo, valor) in enumerate(C.efectos(estado, sel, n)):
        yy = y + 16 + i * 23
        x1 = r.right - 14
        if despues and despues[i][1] != valor:
            d = M.texto(screen, despues[i][1], (x1, yy), 16, 'negrita', M.ROJO, 'midright')
            d = M.texto(screen, "›", (d.left - 5, yy - 1), 20, 'negrita', M.GRIS, 'midright')
            x1 = d.left - 5
        d = M.texto(screen, valor, (x1, yy), 16, 'negrita', M.TINTA, 'midright')
        M.texto(screen, rotulo, (x, yy), 14, 'texto', M.GRIS, 'midleft', d.left - x - 6)
    _fila_rama(screen, estado, sel, foco == 'rama', mouse_pos)
    _fila_encargado(screen, estado, sel, foco == 'encargado', mouse_pos)
    _fila_pareja(screen, estado, sel, foco == 'informe', mouse_pos)
    _pie_ficha(screen, estado, sel, n, mouse_pos)
    if foco in ('construir', 'suceso'):
        pygame.draw.rect(screen, M.ROJO, (R_CONSTRUIR if foco == 'construir' else R_SUCESO).inflate(8, 8), 3)


def _pie_ficha(screen, estado: dict, sel: str, n: int, mouse_pos) -> None:
    r, x, ancho = R_FICHA, R_FICHA.x + 14, R_FICHA.w - 28
    y = 504
    pygame.draw.line(screen, M.TINTA, (x, y - 8), (r.right - 14, y - 8), 2)
    obra = C.obra_de(estado, sel)
    if obra:
        falta = C.dias_restantes(obra)
        M.texto(screen, f"En obra hacia el nivel {obra['a']}", (x, y + 8), 18, 'negrita', M.ROJO, 'midleft', ancho)
        M.barra(screen, (x, y + 26, ancho, 14), obra['hechos'], obra['total'], M.ROJO)
        M.texto(screen, f"{obra['hechos']} de {obra['total']} días · faltan {falta}", (x, y + 56), 15, 'texto',
                M.TINTA, 'midleft', ancho)
        entrega = CAL.texto_fecha(C.hoy(estado) + timedelta(days=falta))
        M.texto(screen, f"Entrega: {entrega}", (x, y + 78), 15, 'negrita', M.TINTA, 'midleft', ancho)
        M.boton(screen, R_CONSTRUIR, "EN OBRA", False, activo=False, registrar=False)
        return
    if n >= C.NIVEL_MAX:
        M.texto(screen, "Al máximo.", (x, y + 12), 22, 'negrita', M.TINTA, 'midleft', ancho)
        M.parrafo(screen, "Ni el alcalde puede pedirle más a esto. Disfrútela.", (x, y + 32, ancho, 60), 15,
                  'texto', M.GRIS)
        M.boton(screen, R_CONSTRUIR, "AL MÁXIMO", False, activo=False, registrar=False)
        return
    ayuda = C.ayuda_directiva(estado, sel)
    M.texto(screen, C.dinero(C.costo(estado, sel)), (x, y + 14), 30, 'titulo', M.TINTA, 'midleft', 160)
    M.texto(screen, f"{C.texto_duracion(C.dias(estado, sel))} de obra", (r.right - 14, y + 14), 17, 'negrita', M.TINTA,
            'midright', 140)
    mant = C.mantenimiento_de(estado, sel, C.extra(estado, sel) + 1) - C.mantenimiento_de(estado, sel,
                                                                                         C.extra(estado, sel))
    M.texto(screen, f"Mantenimiento: +{C.dinero(mant)} al año", (x, y + 40), 14, 'texto', M.GRIS, 'midleft', ancho)
    if ayuda:
        M.texto(screen, f"La directiva está contenta: pone {C.dinero(ayuda)}.", (x, y + 58), 14, 'negrita', M.ROJO,
                'midleft', ancho)
    ok, motivo = C.puede_construir(estado, sel)
    if not ok:
        M.texto(screen, motivo, (x, y + 68 + (8 if ayuda else 0)), 14, 'negrita', M.ROJO, 'midleft', ancho, 14)
    elif not ayuda:
        for i, ln in enumerate(M.lineas(C.INSTALACIONES[sel]['hace'], ancho, 14, 'texto', 3)):
            M.texto(screen, ln, (x, y + 64 + i * 18), 14, 'texto', M.TINTA, 'midleft')
    M.boton(screen, R_CONSTRUIR, "CONSTRUIR (C)", R_CONSTRUIR.collidepoint(mouse_pos), activo=ok, principal=ok,
            registrar=False)


def _confirmacion(screen, estado: dict, conf: dict, mouse_pos) -> None:
    k = conf['k']
    info, n = C.INSTALACIONES[k], C.nivel(estado, k)
    cuerpo = M.ventana(screen, R_VENTANA, f"Obra: {info['nombre']}")
    navegacion.propio()
    x, w = cuerpo.x, cuerpo.w
    M.texto(screen, f"Nivel {n} › nivel {n + 1}: «{info['niveles'][n]}»", (x, cuerpo.y + 8), 24, 'negrita',
            M.TINTA, 'midleft', w, 16)
    _comparacion(screen, estado, k, n, pygame.Rect(x, cuerpo.y + 28, w, 188))
    y = cuerpo.y + 232
    for (rotulo, antes), (_r, despues) in zip(C.efectos(estado, k, n), C.efectos(estado, k, n + 1)):
        M.texto(screen, rotulo, (x, y), 17, 'texto', M.GRIS, 'midleft', 300)
        M.texto(screen, f"{antes}  ›  {despues}", (x + w, y), 19, 'negrita', M.TINTA, 'midright', w - 320, 14)
        y += 26
    y += 8
    pygame.draw.line(screen, M.TINTA, (x, y - 10), (x + w, y - 10), 2)
    precio, ayuda = C.costo(estado, k), C.ayuda_directiva(estado, k)
    saldo = int(estado['mi_equipo'].balance)
    mant = C.mantenimiento_de(estado, k, C.extra(estado, k) + 1) - C.mantenimiento_de(estado, k, C.extra(estado, k))
    filas = [("Costo", C.dinero(precio))]
    if ayuda:
        filas.append(("Pone la directiva", f"−{C.dinero(ayuda)}"))
    filas += [("Te queda en caja", C.dinero(saldo - precio + ayuda)),
              ("Tiempo", f"{C.texto_duracion(C.dias(estado, k))} (si no llueve cemento)"),
              ("Mantenimiento extra", f"{C.dinero(mant)} al año")]
    for rotulo, valor in filas:
        M.texto(screen, rotulo, (x, y + 8), 17, 'texto', M.GRIS, 'midleft', 260)
        M.texto(screen, valor, (x + w, y + 8), 19, 'negrita', M.TINTA, 'midright', w - 280, 14)
        y += 26
    M.boton(screen, R_NO, "TODAVÍA NO", not conf['si'] or R_NO.collidepoint(mouse_pos), registrar=False)
    M.boton(screen, R_SI, "CONSTRUIR", R_SI.collidepoint(mouse_pos), principal=True, registrar=False)
    foco = R_SI if conf['si'] else R_NO
    pygame.draw.rect(screen, M.TINTA, foco.inflate(12, 12), 4)


def _marco(screen, titulo: str) -> pygame.Rect:
    cuerpo = M.ventana(screen, R_VENTANA, titulo)
    navegacion.propio()
    return cuerpo


def _tarjeta(screen, r: pygame.Rect, elegida: bool) -> None:
    pygame.draw.rect(screen, (255, 246, 206) if elegida else M.PAPEL, r)
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, r, 5 if elegida else 2)


def _pie_tarjeta(screen, r: pygame.Rect, t: str, elegida: bool) -> None:
    b = pygame.Rect(r.x + 14, r.bottom - 52, r.w - 28, 40)
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, b)
    M.texto(screen, t, b.center, 17, 'negrita', M.PAPEL, 'center', b.w - 12, 14)


def _ventana_rama(screen, estado: dict, v: dict) -> None:
    k, corte = v['k'], v['corte']
    _marco(screen, f"Especialidad: {C.INSTALACIONES[k]['nombre']}")
    for n, r in rects_cortes(estado, k).items():
        pygame.draw.rect(screen, M.TINTA if n == corte else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2)
        M.texto(screen, f"Del nivel {n}", r.center, 17, 'negrita', M.PAPEL if n == corte else M.TINTA, 'center')
    precio, actual = C.costo_rama(estado, k, corte), C.rama_de(estado, k, corte)
    M.texto(screen, "La primera es gratis." if not precio else f"Montar o cambiar cuesta {C.dinero(precio)}.",
            (R_VENTANA.right - 24, R_VENTANA.y + 84), 17, 'negrita', BIEN if not precio else M.TINTA, 'midright', 380)
    uno, dos = _colores(estado)
    for i, (r, letra) in enumerate(zip(rects_opciones(estado, v), 'ab')):
        x, elegida = RAMAS[k][letra], v['i'] == i
        _tarjeta(screen, r, elegida)
        foto = pygame.Rect(r.x + 14, r.y + 14, r.w - 28, 206)
        ramas = ''.join(letra if n == corte else (C.rama_de(estado, k, n) or '') for n in _cortes(estado, k))
        screen.blit(D.miniatura(k, C.nivel(estado, k), uno, dos, foto.size, ramas, 0, _estadio(estado)), foto.topleft)
        pygame.draw.rect(screen, M.TINTA, foto, 3)
        M.texto(screen, x['nombre'], (r.centerx, r.y + 250), 26, 'titulo', M.TINTA, 'center', r.w - 28, 18)
        for j, ln in enumerate(M.lineas(x['dice'], r.w - 40, 18, 'negrita', 2)):
            M.texto(screen, ln, (r.centerx, r.y + 284 + j * 22), 18, 'negrita', BIEN, 'center')
        _pie_tarjeta(screen, r, "ES LA DE HOY" if actual == letra else f"ELEGIR · {C.dinero(precio)}" if precio else "ELEGIR", elegida)
    M.texto(screen, "La misma en los dos niveles cuenta doble. Se puede cambiar pagando.", (R_VENTANA.centerx, R_VENTANA.bottom - 54),
            16, 'texto', M.TINTA, 'center')
    M.texto(screen, "← → elige  ·  " + ("↑ ↓ cambia de nivel  ·  " if len(_cortes(estado, k)) > 1 else "") + "Enter confirma  ·  Esc cierra", (R_VENTANA.centerx, R_VENTANA.bottom - 28), 15,
            'texto', M.GRIS, 'center')


def _ventana_encargado(screen, estado: dict, v: dict) -> None:
    k = v['k']
    _marco(screen, f"Encargado: {C.INSTALACIONES[k]['nombre']}")
    actual, y = C.encargado(estado, k), R_VENTANA.y + 90
    if actual:
        _cara(screen, pygame.Rect(R_VENTANA.x + 20, y - 26, 72, 54), actual)
        t = f"Hoy manda {actual['nombre']} ({BUENOS[actual['bueno']]['nombre'].lower()}). Cambiarlo cuesta {C.dinero(C.finiquito(estado, k))}."
        M.texto(screen, t, (R_VENTANA.x + 106, y), 17, 'negrita', M.TINTA, 'midleft', R_VENTANA.w - 130, 14)
    else:
        M.texto(screen, "Tres aspirantes hicieron fila desde las cinco. Uno trajo empanadas.", (R_VENTANA.x + 20, y), 18, 'texto', M.TINTA,
                'midleft', R_VENTANA.w - 40)
    for i, (r, e) in enumerate(zip(rects_opciones(estado, v), C.candidatos(estado, k))):
        elegida = v['i'] == i
        _tarjeta(screen, r, elegida)
        _cara(screen, pygame.Rect(r.x + 14, r.y + 14, r.w - 28, 142), e, 3)
        M.texto(screen, e['nombre'], (r.centerx, r.y + 176), 21, 'titulo', M.TINTA, 'center', r.w - 20, 15)
        yy = r.y + 204
        for x, color in ((BUENOS[e['bueno']], BIEN), (MALOS.get(e['malo']), M.ROJO)):
            if not x:
                M.texto(screen, "Sin mañas conocidas.", (r.x + 14, yy), 15, 'texto', M.GRIS, 'midleft')
                continue
            M.texto(screen, x['nombre'], (r.x + 14, yy), 17, 'negrita', color, 'midleft')
            for ln in M.lineas(x['dice'], r.w - 28, 14, 'texto', 2):
                yy += 18
                M.texto(screen, ln, (r.x + 14, yy), 14, 'texto', M.TINTA, 'midleft')
            yy += 26
        M.texto(screen, f"{C.dinero(e['sueldo'])} al año", (r.centerx, r.bottom - 68), 17, 'negrita', M.TINTA, 'center')
        _pie_tarjeta(screen, r, "CONTRATAR", elegida)
    M.texto(screen, "← → elige  ·  Enter contrata  ·  Esc cierra  ·  Hay cara nueva cada media temporada",
            (R_VENTANA.centerx, R_VENTANA.bottom - 32), 15, 'texto', M.GRIS, 'center')


def _ventana_suceso(screen, estado: dict, v: dict) -> None:
    cual = v.get('id') or (CS.activo(estado) or {}).get('id')
    if cual not in SUCESOS:
        estado.pop('ciudad_vent', None)
        return
    x = SUCESOS[cual]
    _marco(screen, x['titulo'])
    (uno, dos), k = _colores(estado), x['donde']
    foto = pygame.Rect(R_VENTANA.x + 20, R_VENTANA.y + 68, R_VENTANA.w - 40, 200)
    screen.blit(D.miniatura(k, C.nivel(estado, k), uno, dos, foto.size, C.ramas_dibujo(estado, k), 5, _estadio(estado)), foto.topleft)
    M.etiqueta(screen, C.INSTALACIONES[k]['nombre'], (foto.x + 10, foto.y + 18), 16, M.TINTA, 'midleft')
    pygame.draw.rect(screen, M.TINTA, foto, 3)
    if 'dice' in v:
        for i, ln in enumerate(M.lineas(v['dice'], R_VENTANA.w - 80, 26, 'negrita', 4)):
            M.texto(screen, ln, (R_VENTANA.centerx, foto.bottom + 70 + i * 34), 26, 'negrita', M.TINTA, 'center')
        r = rects_opciones(estado, v)[0]
        M.boton(screen, r, "LISTO", r.collidepoint(pygame.mouse.get_pos()), principal=True, registrar=False)
        return
    for i, ln in enumerate(M.lineas(x['texto'], R_VENTANA.w - 40, 18, 'texto', 4)):
        M.texto(screen, ln, (R_VENTANA.x + 20, foto.bottom + 22 + i * 24), 18, 'texto', M.TINTA, 'midleft')
    for i, (r, (texto, ef, _d)) in enumerate(zip(rects_opciones(estado, v), x['salidas'])):
        elegida = v['i'] == i
        _tarjeta(screen, r, elegida)
        M.texto(screen, texto, (r.x + 18, r.y + 20), 20, 'negrita', M.TINTA, 'midleft', r.w - 36, 15)
        M.texto(screen, CS.texto_efectos(estado, ef), (r.x + 18, r.y + 44), 16, 'texto', M.TINTA, 'midleft', r.w - 220, 14)
        if i == 2:
            M.texto(screen, f"Corre sola en {CS.dias_para_responder(estado)} días", (r.right - 16, r.y + 44), 14, 'texto', M.GRIS, 'midright')


def _ventana_informe(screen, estado: dict, v: dict) -> None:
    _marco(screen, "Informe del próximo rival")
    filas = C.informe_rival(estado)
    x, y = R_VENTANA.x + 40, R_VENTANA.y + 96
    if not filas:
        M.texto(screen, "No queda rival de liga por estudiar. Los analistas están viendo telenovelas.", (R_VENTANA.centerx, y + 60), 19, 'negrita',
                M.TINTA, 'center', R_VENTANA.w - 60)
    for i, (rotulo, dato) in enumerate(filas):
        if i % 2 == 0:
            pygame.draw.rect(screen, M.TONO, (x - 14, y - 20 + i * 44, R_VENTANA.w - 52, 42))
        M.texto(screen, rotulo, (x, y + i * 44), 19, 'texto', M.TINTA, 'midleft')
        M.texto(screen, dato, (R_VENTANA.right - 44, y + i * 44), 21, 'negrita', M.TINTA, 'midright', 480, 15)
    n = C.nivel(estado, 'analisis')
    y = R_VENTANA.y + 390
    if n < C.NIVEL_MAX and filas:
        M.texto(screen, f"Con la sala en nivel {n + 1} sabrás un dato más.", (R_VENTANA.centerx, y), 18, 'negrita', M.ROJO, 'center')
    p = C.pareja_de('analisis')
    como = {'activa': "en marcha", 'heredada': "ya venía con el club", 'falta': f"las dos en nivel {NIVEL_PAREJA}"}[C.estado_pareja(estado, p)]
    M.texto(screen, f"Pareja con {C.INSTALACIONES[p['a']]['nombre']}, «{p['nombre']}» ({como}): {p['dice']}.", (R_VENTANA.centerx, y + 40), 17,
            'texto', M.TINTA, 'center', R_VENTANA.w - 50, 14)
    r = rects_opciones(estado, v)[0]
    M.boton(screen, r, "LISTO", r.collidepoint(pygame.mouse.get_pos()), principal=True, registrar=False)


VENTANAS = {'rama': _ventana_rama, 'encargado': _ventana_encargado, 'suceso': _ventana_suceso, 'informe': _ventana_informe}


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        if C.asegurar(estado) is None:
            return 'league_screen'
        C.revisar_jornada(estado)              # las obras al día antes de mirarlas
        if estado.get('ciudad_sel') not in C.ORDEN:
            estado['ciudad_sel'] = 'estadio'
        if estado.get('ciudad_zona'):
            estado['ciudad_zona'] = estado['ciudad_sel']
        destino = _eventos(estado)
        if destino:
            return destino
        sel = estado['ciudad_sel']
        navegacion.propio()
        mouse_pos = pygame.mouse.get_pos()
        quieto = _quieto(estado)
        t = 0.0 if quieto else pygame.time.get_ticks() / 1000.0
        mi, c = estado['mi_equipo'], C.asegurar(estado)

        draw_gradient_bg(screen)
        mant = C.mantenimiento_anual(estado)
        medio = f"{C.nivel_medio(estado):.1f}".replace('.', ',')
        detalle = f"{mi.nombre}  ·  Caja {C.dinero(mi.balance)}  ·  Obras {len(c['obras'])} de {C.MAX_OBRAS}  ·  Nivel medio {medio}"
        if mant:
            detalle += f"  ·  Gastos {C.dinero(mant)} al año"
        M.cabecera(screen, "Ciudad deportiva", mouse_pos, detalle, mi)
        abierto = _telon(screen, estado, sel, quieto)
        conf, vent, e = estado.get('ciudad_confirma'), estado.get('ciudad_vent'), _estreno(estado)
        _ficha(screen, estado, sel, mouse_pos, abierto > 0)
        if abierto == 0:
            if e:
                e['ini'] = pygame.time.get_ticks()      # la inauguración espera a que abra el telón
            _dibujar_telon(screen, estado, 0)
            return None
        if e and not conf and not vent:
            info, ahora = C.INSTALACIONES[e['k']], pygame.time.get_ticks()
            ms = ahora - e['ini']
            estado['ciudad_zona'] = e['k']
            _vista(estado).estreno(screen, R_VISTA.topleft, e['k'], e['a'], f"{info['nombre']} · nivel {e['a']}: {info['niveles'][e['a'] - 1]}",
                                   min(ms, D.MS_ESTRENO), ahora, quieto)
            _franja(screen, estado)
            if not quieto and D.MS_CORTE <= ms < D.MS_ESTRENO:     # se corta la cinta (saltado, no suena)
                sonidos.una_vez(e, 'aplauso', 'aplauso')
                sonidos.una_vez(e, 'cohete', 'cohete', .8)
            if ms >= D.MS_ESTRENO:
                M.etiqueta(screen, "Enter para seguir", (R_VISTA.right - 14, R_VISTA.bottom - 22), 16, M.TINTA, 'midright')
            return None
        _panorama(screen, estado, sel, t, quieto)
        _caras_listas(estado, sel)
        if sel == 'estadio':
            M.boton(screen, R_VER, "Ver estadio (V)", R_VER.collidepoint(mouse_pos), px=18, registrar=False)
            if estado.get('ciudad_foco') == 'ver':
                pygame.draw.rect(screen, M.ROJO, R_VER.inflate(8, 8), 3)
        if abierto < 1:
            _dibujar_telon(screen, estado, abierto)
        if conf:
            _confirmacion(screen, estado, conf, mouse_pos)
        elif vent:
            VENTANAS[vent['tipo']](screen, estado, vent)
        msg = estado.get('ciudad_msg')
        if msg:
            if pygame.time.get_ticks() > msg[1]:
                estado.pop('ciudad_msg', None)
            else:
                M.aviso(screen, msg[0], (R_PANO.centerx, R_PANO.y + 28), msg[2], 18)
        return None
    except Exception as e:
        logger.error(f"Error en ciudad_screen: {e}", exc_info=True)
        return 'league_screen'
