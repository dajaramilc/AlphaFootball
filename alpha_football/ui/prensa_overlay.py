# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Conferencia de prensa (v0.4.23.0). Overlay modal sobre el prepartido (previa) y el postpartido.
No es una pantalla: no tiene destino ni se registra en main. Quien lo usa le entrega las teclas y el clic de su
cuadro (`manejar`, que los consume) y lo dibuja al final (`dibujar`). Teclado: 1-4 responder (cada pregunta
ofrece cuatro tonos de los ocho: motivador, provocador, humilde, agresivo, irónico, diplomático, elogioso y
"sin comentarios") · S o Esc saltar; tras responder, Enter / Espacio o CONTINUAR pasa a la siguiente pregunta (la
última cierra) y Esc salta.
La lógica (efectos, noticias, tensión) vive en `prensa.py`.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import identidad, prensa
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
        if ov.get('respuesta') is not None:               # ya respondió: ver las consecuencias y seguir
            if pygame.K_ESCAPE in (teclas or []):
                prensa.saltar(estado)
            elif any(k in _TECLAS_CERRAR for k in teclas or []) or (click_pos and R_SALTAR.collidepoint(click_pos)):
                if not prensa.siguiente(estado):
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


def quienes(estado: dict, ov: dict) -> list:
    """[(Persona, boca)] de la mesa: tu técnico, uno de tus jugadores o los dos. Contesta siempre el primero."""
    from alpha_football.ui import figuras_tinta as F, laminas as L
    from alpha_football.aspecto import salto_guardado
    boca = 1 if ov.get('respuesta') is not None else 0
    j = prensa.orador(estado, ov)
    jugador = F.persona(j, estado.get('mi_equipo'), salto_guardado(estado, j)) if j is not None else None
    if jugador is not None and ov.get('habla') == 'jugador':
        return [(jugador, boca)]
    dt = L.dt_de(estado)
    return [(dt, boca), (jugador, 0)] if jugador is not None and ov.get('habla') == 'dos' else [(dt, boca)]


def _sala(screen, estado: dict, ov: dict) -> None:
    """La mesa con los micrófonos y, debajo, quién contesta."""
    from alpha_football.ui import figuras_tinta as F, laminas as L
    r, mio = R_DT, estado.get('mi_equipo')
    club, gente = str(getattr(mio, 'nombre', '') or ov.get('club', '')), quienes(estado, ov)

    def pintar(c):
        ficha = identidad.de(mio or club)
        c.caja(0, 0, 300, 700, M.PAPEL)
        for i in range(4):
            for k in range(6):
                F.escudo(c, 20 + i * 76 + (k % 2) * 38 - 19, 46 + k * 76, 34, tuple(ficha['principal']), tuple(ficha['secundario']), club=club)
        if len(gente) == 1:
            F.busto(c, 136, 210, .92, gente[0][0], boca=gente[0][1])
        else:                                     # el que acompaña, un paso atrás
            F.busto(c, 206, 176, .76, gente[1][0], espejo=True, boca=gente[1][1])
            F.busto(c, 92, 270, .76, gente[0][0], boca=gente[0][1])
        c.caja(-10, 418, 320, 300, M.TINTA)
        c.caja(-10, 428, 320, 4, M.PAPEL)
        for x, alto in ((62, 40), (108, 62), (156, 50), (204, 66)):
            c.linea((x, 426), (x, 426 - alto), 8, M.TINTA)
            c.elipse(x, 426 - alto, 14, 20, M.PAPEL)
            c.elipse(x, 426 - alto, 10, 16, M.TINTA)

    def crear():
        c = F.Lienzo((r.width * 2, r.height * 2), (2, 0, 0, 2, 0, 0), 10)
        c.s.fill((*M.PAPEL, 255))
        pintar(c)
        s = pygame.Surface(r.size)
        s.blit(pygame.transform.smoothscale(c.s, r.size), (0, 0))
        return s
    screen.blit(M.capa(('sala', club, r.size) + tuple((p.clave, b) for p, b in gente), crear), r)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    x, y = r.x + 16, r.y + 446
    es_jugador = ov.get('habla') == 'jugador' and ov.get('orador')
    nombre = ov['orador'] if es_jugador else str(estado.get('dt_nombre') or "Tu técnico")
    M.texto(screen, "Contesta", (x, y + 8), 15, 'texto', M.GRIS_CLARO, 'midleft')
    ls, px = M.lineas_que_caben(nombre, r.width - 32, 26, 'negrita', 2, 17)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, y + 34 + i * round(px * 1.1)), px, 'negrita', M.PAPEL, 'midleft')
    M.texto(screen, ("Jugador" if es_jugador else "Técnico") + f" de {club}", (x, r.bottom - 24), 15, 'texto', M.GRIS_CLARO, 'midleft', r.width - 32, 12)


def _cara_rival(estado: dict, ov: dict, w: int, h: int) -> pygame.Surface:
    """El técnico rival que declaró, por su nombre."""
    from alpha_football import entrenadores
    from alpha_football.ui import laminas as L
    nombre = str(ov.get('dt_rival') or '')
    dt = next((d for d in entrenadores.dts(estado)['por_club'].values() if isinstance(d, dict) and d.get('nombre') == nombre), {'nombre': nombre})
    return L.retrato(L.tecnico_rival(dt, str(ov.get('rival') or '')), w, h)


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
        titulo = "Rueda de prensa: " + ("la previa" if ov.get('fase') == 'pre' else "después del partido")
        preguntas, i_actual = ov.get('preguntas') or [], int(ov.get('i') or 0)
        if i_actual < len(preguntas):
            medio = prensa.MEDIOS.get(preguntas[i_actual].get('medio'), {}).get('nombre', '')
            titulo += f" · Pregunta {i_actual + 1} de {len(preguntas)} · {medio}"
        M.ventana(screen, R_PANEL, titulo)
        ancho = R_PANEL.right - 18 - _X
        _sala(screen, estado, ov)
        motivo = prensa.MOTIVO_TEXTO.get(ov.get('motivo'), "")
        contra = f"{ov.get('club', '')} contra {ov.get('rival', '')}" + (f" ({ov['marcador']})" if ov.get('marcador') else "")
        M.texto(screen, f"{motivo} · {contra}" if motivo else contra, (_X, R_PANEL.y + 76), 17, 'texto', M.GRIS, 'midleft', ancho, 14)
        y = R_PANEL.y + 96
        resp = ov.get('respuesta')
        if ov.get('declaracion') and resp is None and not ov.get('i'):
            q = pygame.Rect(_X, y, 62, 62)
            screen.blit(_cara_rival(estado, ov, q.width, q.height), q)
            pygame.draw.rect(screen, M.TINTA, q, 2)
            _parrafo(screen, f"{ov.get('dt_rival', '')}: «{ov['declaracion']}»", y + 8, ancho - 76, 18, 'texto', 2, M.GRIS, x=_X + 76)
            y = q.bottom + 8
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
            M.texto(screen, ("Su respuesta" if ov.get('habla') == 'jugador' else "Tu respuesta") + f", en tono {_ETIQUETA_TONO.get(resp.get('tono'), '').lower()}", (_X, y + 12), 17, 'texto', M.GRIS)
            y = _parrafo(screen, f"«{resp.get('texto', '')}»", y + 38, ancho, 25, 'negrita', 4)
            M.texto(screen, "Lo que provoca", (_X, y + 18), 17, 'texto', M.GRIS)
            y += 44
            for efecto in resp.get('efectos') or ["Nada. Los periodistas ya guardaron la grabadora."]:
                pygame.draw.rect(screen, M.TINTA, (_X, y + 7, 8, 8))
                y = _parrafo(screen, efecto, y, ancho - 20, 19, 'texto', 2, x=_X + 20) + 4
            M.boton(screen, R_SALTAR, "Continuar", R_SALTAR.collidepoint(mouse_pos), principal=True, px=22)
    except Exception as e:
        logger.error(f"Error al dibujar la conferencia de prensa: {e}", exc_info=True)
