# -*- coding: utf-8 -*-
"""Ventana de las tres tácticas guardadas, encima de Dirección. El estado vive en estado['team_tacticas']."""
from __future__ import annotations

import pygame

from alpha_football import tacticas_guardadas as TG
from alpha_football.estilos import NOMBRE_ESTILO
from alpha_football.ui import manga as M, navegacion, ordenes_panel as OP

R_VENTANA = pygame.Rect(230, 76, 820, 588)
R_CERRAR = pygame.Rect(R_VENTANA.right - 198, R_VENTANA.bottom - 60, 180, 44)
_FILA_Y0, _FILA_H = R_VENTANA.y + 62, 150


def _fila(n: int) -> pygame.Rect:
    return pygame.Rect(R_VENTANA.x + 18, _FILA_Y0 + n * _FILA_H, R_VENTANA.width - 36, _FILA_H - 10)


def rect_nombre(n: int) -> pygame.Rect:
    return pygame.Rect(_fila(n).x + 58, _fila(n).y + 12, 420, 40)


def rect_boton(n: int, clave: str) -> pygame.Rect:
    f = _fila(n)
    return pygame.Rect(f.right - 222, f.y + (18 if clave == 'aplicar' else 76), 208, 42 if clave == 'aplicar' else 40)


def abrir(estado: dict) -> None:
    estado['team_tacticas'] = {'editando': None, 'texto': ''}


def cerrar(estado: dict) -> None:
    estado.pop('team_tacticas', None)
    estado.pop('texto_activo', None)


def _dejar_de_escribir(estado: dict, guardar: bool) -> None:
    v = estado['team_tacticas']
    if guardar and v['editando'] is not None:
        TG.renombrar(estado, v['editando'], v['texto'])
    v['editando'] = None
    estado.pop('texto_activo', None)


def manejar(estado: dict, teclas: list, click, flash) -> None:
    """`teclas`: eventos KEYDOWN; `flash(estado, texto, segundos)` avisa en Dirección."""
    v = estado['team_tacticas']
    for ev in teclas:
        if v['editando'] is not None:
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                _dejar_de_escribir(estado, True)
            elif ev.key == pygame.K_ESCAPE:
                _dejar_de_escribir(estado, False)
            elif ev.key == pygame.K_BACKSPACE:
                v['texto'] = v['texto'][:-1]
            elif ev.unicode and ev.unicode.isprintable():
                v['texto'] = (v['texto'] + ev.unicode)[:TG.LARGO_NOMBRE]
        elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_t):
            return cerrar(estado)
        elif ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            _aplicar(estado, (pygame.K_1, pygame.K_2, pygame.K_3).index(ev.key), flash)
    if not click or 'team_tacticas' not in estado:
        return
    for n in range(TG.TOTAL):
        if rect_nombre(n).collidepoint(click):
            if v['editando'] != n:
                _dejar_de_escribir(estado, True)
                v['editando'], v['texto'] = n, TG.listar(estado)[n]['nombre']
                estado['texto_activo'] = True
            return
    _dejar_de_escribir(estado, True)
    if R_CERRAR.collidepoint(click) or not R_VENTANA.collidepoint(click):
        return cerrar(estado)
    for n in range(TG.TOTAL):
        if rect_boton(n, 'aplicar').collidepoint(click):
            return _aplicar(estado, n, flash)
        if rect_boton(n, 'guardar').collidepoint(click):
            TG.guardar(estado, n)
            flash(estado, f"Guardada en «{TG.listar(estado)[n]['nombre']}»", 2.0)


def _aplicar(estado: dict, n: int, flash) -> None:
    avisos = TG.aplicar(estado, n)
    if avisos is None:
        flash(estado, "Esa casilla está vacía: primero guarda algo", 2.0)
        return
    estado['team_tacticas']['avisos'] = avisos
    estado['team_sel'] = None
    if not avisos:
        flash(estado, f"«{TG.listar(estado)[n]['nombre']}» puesta. A jugar.", 2.0)
        cerrar(estado)


def _ordenes(t: dict) -> str:
    """Las órdenes que trae la táctica guardada."""
    if 'ordenes' not in t:
        return "Órdenes: es vieja, deja las que tengas puestas"
    partes = OP.resumen(t['ordenes'], t.get('estilo') or '', [f"{i}|{nombre}" for i, nombre in t['once']])
    if len(partes) > 5:
        partes = partes[:4] + [f"{partes[4]} y {len(partes) - 5} más"]
    return "Órdenes: " + (", ".join(partes) if partes else "ninguna, manda el estilo")


def dibujar(screen, estado: dict, mouse_pos) -> None:
    v = estado.get('team_tacticas')
    if v is None:
        return
    M.ventana(screen, R_VENTANA, "Tácticas guardadas")
    for n, t in enumerate(TG.listar(estado)):
        f = _fila(n)
        pygame.draw.rect(screen, M.TINTA, f, M.BORDE_FINO)
        M.texto(screen, n + 1, (f.x + 30, f.y + 34), 48, 'titulo', ancla='center')
        editando = v['editando'] == n
        r = M.campo(screen, rect_nombre(n), v['texto'] if editando else t['nombre'], editando)
        navegacion.registrar(r, 'NOMBRE', campo='texto', ok_enter=True)
        llena = bool(t['once'])
        detalle = (f"{t.get('formacion')}, {NOMBRE_ESTILO.get(t.get('estilo'), 'sin estilo')}, "
                   f"{str(t.get('mentalidad', 'normal')).replace('_', ' ')}" if llena else "Vacía. Como la vitrina de algunos.")
        M.texto(screen, detalle, (f.x + 58, f.y + 72), 18, 'negrita' if llena else 'texto', ancla='midleft', ancho=f.width - 300)
        if llena:
            apellidos = ", ".join(str(nombre).split()[-1] for _i, nombre in t['once'])
            for k, linea in enumerate(M.lineas(apellidos, f.width - 300, 15, maximo=2)):
                M.texto(screen, linea, (f.x + 58, f.y + 84 + k * 17), 15, color=M.GRIS)
            M.texto(screen, _ordenes(t), (f.x + 58, f.y + 127), 16, 'negrita', ancla='midleft', ancho=f.width - 72, minimo=14)
        for clave, texto in (('aplicar', f"APLICAR ({n + 1})"), ('guardar', "GUARDAR AQUÍ")):
            b = rect_boton(n, clave)
            vale = llena or clave == 'guardar'
            M.boton(screen, b, texto, b.collidepoint(mouse_pos), vale, px=18, registrar=vale)     # apagado: sin foco
    avisos = v.get('avisos') or []
    if avisos:
        sobran = len(avisos) - 2 if len(avisos) > 3 else 0
        texto = ". ".join(avisos[:-sobran] if sobran else avisos) + "." + (f" Y {sobran} cambios más." if sobran else "")
        for k, linea in enumerate(M.lineas(texto, R_CERRAR.x - R_VENTANA.x - 34, 15, 'negrita', 3)):
            M.texto(screen, linea, (R_VENTANA.x + 18, R_CERRAR.y - 4 + k * 17), 15, 'negrita', M.ROJO)
    else:
        M.texto(screen, "Clic en el nombre para cambiarlo. Enter lo deja.", (R_VENTANA.x + 18, R_CERRAR.centery), 16,
                color=M.GRIS, ancla='midleft')
    M.boton(screen, R_CERRAR, "CERRAR (Esc)", R_CERRAR.collidepoint(mouse_pos), principal=True)
