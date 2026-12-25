# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Despido (Pygame)
v2.8.0: la directiva te echó por no cumplir el objetivo. Eliges uno de los 3 clubes de
menor nivel que te ofrecen y la carrera sigue ahí.
"""
from __future__ import annotations

from alpha_football.ui import navegacion
import logging
from typing import Optional
import pygame

from alpha_football.ciudad import talla_estadio
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui.paginas_temporada import persona_de

from alpha_football import directiva as D

logger = logging.getLogger(__name__)


R_CABECERA = pygame.Rect(20, 14, 1240, 150)             # expuestos (ayuda H)
R_ESCENA = pygame.Rect(20, 14, 300, 150)


def _rects_opciones(n: int) -> list:
    """Tarjetas en una fila; con 4 (renovar + 3 clubes) se angostan para entrar en 1280."""
    gap = 14
    w = min(404, (1240 - gap * max(0, n - 1)) // max(1, n))
    return [pygame.Rect(20 + i * (w + gap), 214, w, 472) for i in range(n)]


RENOVAR = 'renovar'       # primera tarjeta cuando el club mantiene su oferta de renovación


def items(pend: dict) -> list:
    """Tarjetas de la pantalla: RENOVAR (si había oferta sin responder) y los clubes que te quieren."""
    return ([RENOVAR] if pend.get('renovable') else []) + list(pend.get('opciones') or [])


def _liga_de(estado, equipo):
    for clave in ('primera_division', 'segunda_division'):
        for liga in (estado.get(clave) or {}).values():
            if liga is not None and any(e is equipo for e in liga.equipos):
                return liga
    return None


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Elige club y sigue (ascensos/descensos si hay, si no al hub)."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        pend = estado.get('despido_pendiente')
        if not pend:
            return 'league_screen'
        opciones = items(pend)
        rects = _rects_opciones(len(opciones))
        mouse_pos = pygame.mouse.get_pos()
        from alpha_football.ui.foco import traducir_eventos   # v4.2.0: teclado
        foco, eventos = traducir_eventos(estado, 'foco_despido', rects, list(pygame.event.get()))
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if not opciones:
                    estado.pop('despido_pendiente', None)
                    (estado.get('datos_carrera') or {}).pop('despido_pendiente', None)
                    if pend.get('titulo') == "FIN DE CONTRATO":   # v3.2.0: nadie llama → renuevas donde estás
                        estado['contrato_modo'] = 'alta'
                        return 'contrato_dt_screen'
                    return 'promo_releg_screen' if estado.get('promo_releg_data') else 'league_screen'
                for eq, r in zip(opciones, rects):
                    if r.collidepoint(ev.pos) and eq == RENOVAR:
                        # se sigue en el club: contrato de renovación (si lo rechazas vuelves aquí)
                        estado['renovacion_tardia'] = True
                        estado['contrato_modo'] = 'renovacion'
                        return 'contrato_dt_screen'
                    if r.collidepoint(ev.pos):
                        D.cambiar_de_club(estado, eq)
                        estado['contrato_modo'] = 'alta'      # v3.2.0: contrato con el club nuevo
                        return 'contrato_dt_screen'

        M.papel(screen)
        fin = pend.get('titulo') == "FIN DE CONTRATO"
        cab = R_CABECERA
        pygame.draw.rect(screen, M.TINTA, cab)
        escena = L.despedida if fin else L.se_va_con_caja
        L.en_pantalla(screen, R_ESCENA, ('despido', fin, L.dt_de(estado).clave), lambda c: escena(c, L.dt_de(estado), None, 5), estadio=talla_estadio(estado, estado.get('mi_equipo')))
        x, w = R_ESCENA.right + 24, cab.right - R_ESCENA.right - 48
        titulo = str(pend.get('titulo', "¡DESPEDIDO!"))
        M.texto(screen, titulo.capitalize() if titulo[:1].isalpha() else titulo[:1] + titulo[1:].capitalize(), (x, cab.y + 8), 64, 'titulo',
                M.PAPEL, ancho=w)
        ls, px = M.lineas_que_caben(str(pend.get('motivo', '')), w, 20, 'texto', 2, 15)
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (x, cab.y + 86 + k * 26), px, 'texto', M.PAPEL)
        if not opciones:
            r = pygame.Rect(20, 180, 1240, 506)
            L.en_pantalla(screen, r, ('nadie', L.dt_de(estado).clave), lambda c: L.telefono_mudo(c, L.dt_de(estado), None, 1))
            t = pygame.Rect(r.x + 24, r.bottom - 120, 800, 96)
            pygame.draw.rect(screen, M.TINTA, t)
            M.texto(screen, "Nadie más llama", (t.x + 18, t.y + 8), 42, 'titulo', M.PAPEL)
            M.texto(screen, "La directiva te da otra oportunidad. Clic o Enter para seguir.", (t.x + 18, t.y + 60), 20, 'negrita', M.PAPEL,
                    ancho=t.w - 36)
            return None
        M.texto(screen, "Renueva con tu club o elige otra oferta" if pend.get('renovable') else "Te ofrecen el banquillo: elige dónde sigue tu carrera",
                (20, 173), 30, 'titulo', ancho=1240)
        for i, (eq, r) in enumerate(zip(opciones, rects)):
            _tarjeta(screen, estado, r, eq, i == foco, r.collidepoint(mouse_pos))
        return None
    except Exception as e:
        logger.error(f"Error en despido_screen: {e}", exc_info=True)
        return 'league_screen'


def _tarjeta(screen, estado: dict, r: pygame.Rect, eq, en_foco: bool, encima: bool) -> None:
    """Una oferta: la figura del club, su media y su plata. La tarjeta entera se pulsa; en rojo, la que tiene el foco."""
    renovar = eq == RENOVAR
    club = estado.get('mi_equipo') if renovar else eq
    M.vineta(screen, r)
    foto = pygame.Rect(r.x, r.y, r.width, 196)
    if club is not None and club.jugadores:
        p = persona_de(estado, club)
        L.en_pantalla(screen, foto, ('oferta', club.nombre, p.clave), lambda c: L.ESCENAS['portada'](c, p, p, 1, {}), estadio=talla_estadio(estado, club))
    x, w, y = r.x + 18, r.width - 36, foto.bottom + 10
    ls, px = M.lineas_que_caben(getattr(club, 'nombre', "Tu club"), w, 38, 'titulo', 2 if r.width < 350 else 1, 24)
    for ln in ls:
        M.texto(screen, ln, (x, y), px, 'titulo')
        y += round(px * .95)
    liga = _liga_de(estado, club)
    M.texto(screen, f"{getattr(liga, 'nombre', '?')}, {getattr(liga, 'division', 1)}ª división", (x, y + 3), 17, 'texto', M.GRIS, ancho=w)
    y += 34
    if renovar:
        M.etiqueta(screen, "Tu club mantiene su oferta", (x, y), 16, ancho=w)
        M.parrafo(screen, "Sigues con tu plantilla y con sueldo de renovación.", (x, y + 38, w, 60), 18)
    else:
        M.texto(screen, eq.ovr_promedio, (x, y - 6), 56, 'titulo')
        M.texto(screen, "media", (x + 2, y + 54), 16, 'negrita', M.GRIS)
        estrella = max(eq.jugadores, key=lambda j: j.overall, default=None)
        for k, t in enumerate([f"${eq.balance / 1_000_000:.1f}M de presupuesto", f"{len(eq.jugadores)} jugadores"]
                              + ([f"Figura: {estrella.nombre_completo} ({estrella.overall})"] if estrella is not None else [])):
            M.texto(screen, t, (x + 88, y + 1 + k * 25), 17, 'negrita' if k == 0 else 'texto', ancho=w - 88)
    boton = pygame.Rect(r.x + 16, r.bottom - 62, r.width - 32, 48)
    M.boton(screen, boton, "Ver renovación" if renovar else "Aceptar oferta", encima, principal=en_foco, px=22, registrar=False)
    if en_foco:
        pygame.draw.rect(screen, M.TINTA, r.inflate(6, 6), 6)
