# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Conferencia de prensa (v0.4.23.0). Overlay modal sobre el prepartido (previa) y el postpartido.
No es una pantalla: no tiene destino ni se registra en main. Quien lo usa le entrega las teclas y el clic de su
cuadro (`manejar`, que los consume) y lo dibuja al final (`dibujar`). Teclado: 1-4 responder (cada pregunta
ofrece cuatro tonos de los ocho: motivador, provocador, humilde, agresivo, irónico, diplomático, elogioso y
"sin comentarios") · S o Esc saltar; tras responder, Enter / Espacio / Esc o CONTINUAR cierra.
La lógica (efectos, noticias, tensión) vive en `prensa.py`.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import prensa
from alpha_football.ui import manga as M
from alpha_football.ui import navegacion

logger = logging.getLogger(__name__)

R_PANEL = pygame.Rect(130, 40, 1020, 640)
R_DT = pygame.Rect(R_PANEL.x + 18, R_PANEL.y + 62, 264, R_PANEL.height - 80)      # tú, delante de los micrófonos
_X = R_DT.right + 20
R_SALTAR = pygame.Rect(R_PANEL.right - 208, R_PANEL.bottom - 62, 190, 44)     # Saltar, y Continuar tras responder
_Y_RESPUESTAS = R_PANEL.y + 250
_TECLAS_RESPUESTA = {pygame.K_1: 0, pygame.K_KP1: 0, pygame.K_2: 1, pygame.K_KP2: 1,
                     pygame.K_3: 2, pygame.K_KP3: 2, pygame.K_4: 3, pygame.K_KP4: 3}
_TECLAS_CERRAR = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_BACKSPACE)
_ETIQUETA_TONO = {'motivador': "Motivador", 'provocador': "Provocador", 'humilde': "Humilde", 'agresivo': "Agresivo",
                  'ironico': "Irónico", 'diplomatico': "Diplomático", 'elogioso': "Elogioso", 'evasivo': "Evasivo"}


def tonos_de(ov: dict) -> list:
    """Los tonos que ofrece esta pregunta (cuatro, en el orden del banco): los que encajan con el momento."""
    return [t for t in (ov.get('pregunta') or {}).get('respuestas', {}) if t in prensa.TONOS][:4]


def rect_respuesta(i: int) -> pygame.Rect:
    return pygame.Rect(_X, _Y_RESPUESTAS + i * 78, R_PANEL.right - 18 - _X, 70)


def activo(estado: dict, fase: Optional[str] = None) -> bool:
    """¿Hay una conferencia abierta (de esa fase, si se indica)?"""
    ov = estado.get('prensa_overlay')
    return bool(ov) and (fase is None or ov.get('fase') == fase)


def manejar(estado: dict, teclas: list, click_pos) -> None:
    """Modal: quien llama descarta sus propias teclas y su clic cuando el overlay está activo."""
    ov = estado.get('prensa_overlay')
    if not ov:
        return
    try:
        if ov.get('respuesta') is not None:               # ya respondió: ver las consecuencias y cerrar
            if any(k in _TECLAS_CERRAR for k in teclas or []) or (click_pos and R_SALTAR.collidepoint(click_pos)):
                prensa.saltar(estado)
            return
        for k in teclas or []:
            if k in _TECLAS_RESPUESTA:
                tonos = tonos_de(ov)
                if _TECLAS_RESPUESTA[k] < len(tonos):
                    prensa.responder(estado, ov, tonos[_TECLAS_RESPUESTA[k]])
                    return
            if k in (pygame.K_ESCAPE, pygame.K_s):
                prensa.saltar(estado)
                return
        if click_pos:
            if R_SALTAR.collidepoint(click_pos):
                prensa.saltar(estado)
                return
            for i, tono in enumerate(tonos_de(ov)):
                if rect_respuesta(i).collidepoint(click_pos):
                    prensa.responder(estado, ov, tono)
                    return
    except Exception as e:
        logger.error(f"Error al manejar la conferencia de prensa: {e}", exc_info=True)
        estado.pop('prensa_overlay', None)                # un overlay roto no debe dejar al usuario atrapado


def _sala(screen, estado: dict, ov: dict) -> None:
    """El DT de tinta ante los micrófonos (la misma cara toda la carrera)."""
    from alpha_football import identidad
    from alpha_football.ui import vinetas as V
    r = R_DT
    M.vineta(screen, r, M.TONO)
    M.velocidad(screen, r.inflate(-6, -6), (r.width // 2, 170), 6, 24, M.PAPEL, .4)
    mio = estado.get('mi_equipo')
    dt = type('DT', (), {'id': 0, 'nombre_completo': str((estado.get('datos_carrera') or {}).get('dt_nombre') or 'el DT'), 'posicion': 'DT'})()
    ficha = {**identidad.de(mio or ov.get('club') or ''), 'pantalon': (26, 26, 26), 'medias': (26, 26, 26)}
    img = V.figura(V.persona(dt, ficha), 'pose' if ov.get('respuesta') is None else 'protesta', 620)
    antes = screen.get_clip()
    screen.set_clip(r.inflate(-6, -6))
    screen.blit(img, img.get_rect(midtop=(r.centerx + 6, r.y + 20)))
    mesa = pygame.Rect(r.x, r.bottom - 150, r.width, 150)
    pygame.draw.rect(screen, M.TINTA, mesa)
    pygame.draw.rect(screen, M.PAPEL, (mesa.x, mesa.y + 8, mesa.width, 3))
    for dx, alto in ((-74, 74), (-26, 98), (24, 88), (72, 68)):               # micrófonos
        x = r.centerx + dx
        pygame.draw.line(screen, M.TINTA, (x, mesa.y + 4), (x, mesa.y - alto + 40), 9)
        q = pygame.Rect(x - 15, mesa.y - alto, 30, 46)
        pygame.draw.rect(screen, M.PAPEL, q.inflate(6, 6), border_radius=17)
        pygame.draw.rect(screen, M.TINTA, q, border_radius=15)
        pygame.draw.line(screen, M.GRIS_CLARO, (q.x + 4, q.centery + 8), (q.right - 5, q.centery + 8), 3)
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    ls, px = M.lineas_que_caben(str(getattr(mio, 'nombre', '') or ov.get('club', '')), mesa.width - 90, 24, 'negrita', 3, 16)
    if mio is not None:
        screen.blit(V.insignia(mio, 60), (mesa.x + 16, mesa.y + 50))
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (mesa.x + 80, mesa.y + 80 + round((i - (len(ls) - 1) / 2) * px * 1.15)), px, 'negrita', M.PAPEL, 'midleft')


def _parrafo(screen, t: str, y: int, ancho: int, px: int, estilo: str, maximo: int, color=M.TINTA, x: int = _X) -> int:
    """`t` en hasta `maximo` líneas, con la letra más grande que quepa; devuelve la y siguiente."""
    ls, px = M.lineas_que_caben(t, ancho, px, estilo, maximo, 15)
    for ln in ls:
        M.texto(screen, ln, (x, y), px, estilo, color)
        y += round(px * 1.2)
    return y


def dibujar(screen, estado: dict, mouse_pos=(0, 0)) -> None:
    """La conferencia: pregunta y cuatro respuestas; tras responder, lo que dijiste y las consecuencias."""
    ov = estado.get('prensa_overlay')
    if not ov:
        return
    try:
        M.ventana(screen, R_PANEL, "Rueda de prensa: " + ("la previa" if ov.get('fase') == 'pre' else "después del partido"))
        ancho = R_PANEL.right - 18 - _X
        _sala(screen, estado, ov)
        motivo = prensa.MOTIVO_TEXTO.get(ov.get('motivo'), "")
        contra = f"{ov.get('club', '')} contra {ov.get('rival', '')}" + (f" ({ov['marcador']})" if ov.get('marcador') else "")
        M.texto(screen, f"{motivo} · {contra}" if motivo else contra, (_X, R_PANEL.y + 76), 17, 'texto', M.GRIS, 'midleft', ancho, 14)
        y = R_PANEL.y + 96
        resp = ov.get('respuesta')
        if ov.get('declaracion') and resp is None:
            y = _parrafo(screen, f"{ov.get('dt_rival', '')}: «{ov['declaracion']}»", y, ancho, 18, 'texto', 2, M.GRIS) + 8
        y = _parrafo(screen, ov.get('pregunta', {}).get('texto', ""), y, ancho, 27, 'negrita', 3)
        if resp is None:
            for i, tono in enumerate(tonos_de(ov)):
                r = rect_respuesta(i)
                encima = r.collidepoint(mouse_pos)
                M.boton(screen, r, "", encima)
                navegacion.registrar(r, _ETIQUETA_TONO[tono])
                color, suave = (M.PAPEL, M.GRIS_CLARO) if encima else (M.TINTA, M.GRIS)
                q = pygame.Rect(r.x + 10, r.y + 12, 44, r.height - 24)
                pygame.draw.rect(screen, M.PAPEL if encima else M.TINTA, q)
                M.texto(screen, i + 1, (q.centerx, q.centery + 3), 36, 'titulo', M.TINTA if encima else M.PAPEL, 'center')
                M.texto(screen, _ETIQUETA_TONO[tono], (r.x + 66, r.y + 14), 15, 'negrita', suave, 'midleft')
                ls, px = M.lineas_que_caben(ov['pregunta']['respuestas'][tono], r.width - 80, 19, 'texto', 2, 15)
                for k, ln in enumerate(ls):
                    M.texto(screen, ln, (r.x + 66, r.y + 45 + round((k - (len(ls) - 1) / 2) * px * 1.08)), px, 'texto', color, 'midleft')
            M.boton(screen, R_SALTAR, "Saltar", R_SALTAR.collidepoint(mouse_pos), px=21)
            M.texto(screen, "1 a 4 responden · S o Esc salta", (_X, R_SALTAR.centery), 16, 'texto', M.GRIS, 'midleft')
        else:
            y = max(y + 14, R_PANEL.y + 200)
            pygame.draw.line(screen, M.TINTA, (_X, y), (_X + ancho, y), 2)
            M.texto(screen, f"Tu respuesta, en tono {_ETIQUETA_TONO.get(resp.get('tono'), '').lower()}", (_X, y + 12), 17, 'texto', M.GRIS)
            y = _parrafo(screen, f"«{resp.get('texto', '')}»", y + 38, ancho, 25, 'negrita', 4)
            M.texto(screen, "Lo que provoca", (_X, y + 18), 17, 'texto', M.GRIS)
            y += 44
            for efecto in resp.get('efectos') or ["Nada. Los periodistas ya guardaron la grabadora."]:
                pygame.draw.rect(screen, M.TINTA, (_X, y + 7, 8, 8))
                y = _parrafo(screen, efecto, y, ancho - 20, 19, 'texto', 2, x=_X + 20) + 4
            M.boton(screen, R_SALTAR, "Continuar", R_SALTAR.collidepoint(mouse_pos), principal=True, px=22)
    except Exception as e:
        logger.error(f"Error al dibujar la conferencia de prensa: {e}", exc_info=True)
