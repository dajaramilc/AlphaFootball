# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — TECLADO EN PANTALLA (para control)
Se abre al pulsar A sobre un campo (nombre del DT, buscador, filtros, editor) o X donde se escribe un
monto. Cada tecla elegida sale como un KEYDOWN con su `unicode`, igual que la de un teclado real.
Controles: cruceta mueve, A escribe, X borra, Y espacio, B cierra, Start acepta.
"""
from __future__ import annotations

import logging

import pygame

from alpha_football.ui import botones_mando as PAD, manga as M, navegacion

logger = logging.getLogger(__name__)

FILAS = {'texto': ["1234567890", "QWERTYUIOP", "ASDFGHJKLÑ", "ZXCVBNMÁÉÍ", "ÓÚÜ.-'"],
         'num': ["123", "456", "789", "0"]}
EXTRAS = {'texto': ['ESPACIO', 'BORRAR', 'OK'], 'num': ['BORRAR', 'OK']}
ANCHO_TECLA, ALTO_TECLA = 56, 44


def abrir(estado: dict, tipo: str = 'texto', ok_enter: bool = False) -> None:
    estado['osk'] = {'tipo': tipo, 'ok_enter': ok_enter, 'f': 0, 'c': 0, 'mayus': True,
                     'pantalla': estado.get('current_screen', 'menu')}


def cerrar(estado: dict) -> None:
    estado.pop('osk', None)


def rejilla(tipo: str) -> list:
    """[(texto, rect)] por filas."""
    filas = [list(f) for f in FILAS[tipo]] + [EXTRAS[tipo]]
    ancho = max(len(f) for f in FILAS[tipo]) * ANCHO_TECLA
    x0 = 640 - ancho // 2 if tipo == 'texto' else 1060
    y0 = 692 - len(filas) * ALTO_TECLA
    salida = []
    for n, f in enumerate(filas):
        w = ancho // len(f) if f is filas[-1] else ANCHO_TECLA
        salida.append([(t, pygame.Rect(x0 + i * w, y0 + n * ALTO_TECLA, w - 4, ALTO_TECLA - 4))
                       for i, t in enumerate(f)])
    return salida


def _emitir(tecla: int, uni: str = '') -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=tecla, mod=0, unicode=uni, scancode=0, osk=True)


def _pulsar(estado: dict, texto: str, salida: list) -> None:
    osk = estado['osk']
    if texto == 'OK':
        if osk['ok_enter']:
            salida.append(_emitir(pygame.K_RETURN, '\r'))
        cerrar(estado)
    elif texto == 'BORRAR':
        salida.append(_emitir(pygame.K_BACKSPACE, '\b'))
    elif texto == 'ESPACIO':
        salida.append(_emitir(pygame.K_SPACE, ' '))
    else:
        # primera letra y la que sigue a un espacio, en mayúscula (es un nombre)
        letra = texto if osk['mayus'] else texto.lower()
        osk['mayus'] = osk['mayus'] and not letra.isalpha()
        salida.append(_emitir(pygame.key.key_code(letra) if letra.isdigit() else pygame.K_UNKNOWN, letra))
    if texto == 'ESPACIO' and 'osk' in estado:
        osk['mayus'] = True


def procesar(estado: dict, eventos: list, pantalla: str) -> list:
    """Abre el teclado cuando toca y, abierto, se queda con los botones del control."""
    try:
        osk = estado.get('osk')
        if osk and osk['pantalla'] != pantalla:
            cerrar(estado)
            osk = None
        salida: list = []
        for ev in eventos:
            boton = getattr(ev, 'mando', None)
            if not estado.get('osk'):
                b = navegacion.enfocado()
                contra = pantalla == 'ofertas_screen' and estado.get('contra_abierta')
                if boton == 'X' and (contra or (pantalla == 'negociacion_screen'
                                               and (estado.get('neg') or {}).get('etapa') == 'club')):
                    abrir(estado, 'num')
                    continue
                if boton == 'A' and b and b.get('campo'):
                    abrir(estado, b['campo'], b.get('ok_enter', False))
                    salida.append(ev)      # el clic de A activa el campo
                    continue
                salida.append(ev)
                continue
            osk = estado['osk']
            if ev.type == pygame.KEYDOWN and not boton:      # teclado real: se escribe directo
                cerrar(estado)
                salida.append(ev)
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                hit = next((t for fila in rejilla(osk['tipo']) for t, r in fila if r.collidepoint(ev.pos)), None)
                if hit:
                    _pulsar(estado, hit, salida)
                else:
                    cerrar(estado)
                    salida.append(ev)
                continue
            if ev.type != pygame.KEYDOWN:
                salida.append(ev)
                continue
            filas = rejilla(osk['tipo'])
            f, c = osk['f'], osk['c']
            if boton in ('ARRIBA', 'ABAJO'):
                nueva = (f + (1 if boton == 'ABAJO' else -1)) % len(filas)
                x = filas[f][c][1].centerx
                c = min(range(len(filas[nueva])), key=lambda i: abs(filas[nueva][i][1].centerx - x))
                osk['f'], osk['c'] = nueva, c
            elif boton in ('IZQUIERDA', 'DERECHA'):
                osk['c'] = (c + (1 if boton == 'DERECHA' else -1)) % len(filas[f])
            elif boton == 'A':
                _pulsar(estado, filas[f][c][0], salida)
            elif boton == 'B':
                cerrar(estado)
            elif boton == 'X':
                _pulsar(estado, 'BORRAR', salida)
            elif boton == 'Y' and osk['tipo'] == 'texto':
                _pulsar(estado, 'ESPACIO', salida)
            elif boton == 'START':
                _pulsar(estado, 'OK', salida)
        return salida
    except Exception as e:
        logger.error(f"Error en el teclado en pantalla: {e}", exc_info=True)
        cerrar(estado)
        return list(eventos)


def dibujar(screen, estado: dict) -> None:
    osk = estado.get('osk')
    if not osk:
        return
    try:
        filas = rejilla(osk['tipo'])
        caja = filas[0][0][1].unionall([r for f in filas for _t, r in f]).inflate(20, 44)
        caja.y -= 12
        M.vineta(screen, caja)
        pygame.draw.rect(screen, M.TINTA, (caja.x, caja.y, caja.width, 24))
        x = caja.x + 8
        for b, dice in (('A', "Escribir"), ('X', "Borrar"), ('Y', "Espacio"), ('START', "Listo"), ('B', "Cerrar")):
            if osk['tipo'] == 'texto' or b != 'Y':
                corto = osk['tipo'] != 'texto'          # el de números es angosto: solo los dibujos y lo que no se adivina
                x = PAD.pintar(screen, (b,), x, caja.y + 12, 18).right + 4
                x = M.texto(screen, dice, (x, caja.y + 12), 14, 'negrita', M.PAPEL, 'midleft').right + (7 if corto else 14)
        for n, f in enumerate(filas):
            for i, (t, r) in enumerate(f):
                foco = (n, i) == (osk['f'], osk['c'])
                M.boton(screen, r, t if osk['mayus'] or len(t) > 1 else t.lower(), foco, px=20)
                if foco:
                    pygame.draw.rect(screen, M.ROJO, r.inflate(4, 4), 3)
    except Exception as e:
        logger.error(f"No se pudo dibujar el teclado en pantalla: {e}")
