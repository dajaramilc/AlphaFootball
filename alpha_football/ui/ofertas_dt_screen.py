# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ofertas de banquillo (Pygame)
v3.4.0: clubes que echaron a su DT y te quieren. ACEPTAR = cambio inmediato + contrato;
RECHAZAR = contratan a otro. Las ofertas duran 3 jornadas.
v4.7.0: también la oferta por tu calificación (ofertas_dt, antes en OBJETIVOS) y el motivo de cada una.
"""
from __future__ import annotations

from alpha_football.ui import navegacion
import logging
from typing import Optional
import pygame

from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M

from alpha_football import crecimiento as CR, entrenadores as EN

logger = logging.getLogger(__name__)

R_CABECERA = pygame.Rect(20, 14, 1240, 62)              # expuestos (ayuda H)
R_VOLVER = pygame.Rect(1076, 23, 172, 44)
R_VACIO = pygame.Rect(20, 90, 1240, 596)
MAX_OFERTAS = 4


def _fila(i: int) -> pygame.Rect:
    return pygame.Rect(20, 90 + i * 150, 1240, 142)


def _m(v) -> str:
    return f"${int(v or 0) / 1_000_000:.1f}M"


def _detalle(objetivo: str, presupuesto) -> str:
    return f"Objetivo: {objetivo or '—'}  ·  Presupuesto: {_m(presupuesto)}"


def rect_aceptar(i: int) -> pygame.Rect:
    r = _fila(i)
    return pygame.Rect(r.right - 206, r.y + 16, 190, 50)


def rect_rechazar(i: int) -> pygame.Rect:
    r = _fila(i)
    return pygame.Rect(r.right - 206, r.y + 76, 190, 50)


def filas(estado: dict) -> list:
    """v4.7.0: la oferta por calificación (ofertas_dt) primero y luego las de banquillo; máx. 4."""
    out = []
    try:
        from alpha_football import ofertas_dt as ODT
        from alpha_football.directiva import _jugadas
        of = ODT.oferta_vigente(estado)
        if of is not None:
            liga, mi = estado.get('liga'), estado.get('mi_equipo')
            quedan = max(0, int(of.get('vence', 0)) - _jugadas(liga, mi)) if liga is not None and mi is not None else 0
            out.append({'origen': 'calif', 'club': of['club'], 'liga': of.get('liga', ''), 'club_id': of['club_id'],
                        'motivo': "Por tu calificación como DT", 'plazo': quedan,
                        'detalle': _detalle(of.get('objetivo'), of.get('presupuesto', 0)), 'escalon': of.get('escalon')})
            if 'objetivo' not in of:        # oferta de un save viejo: se calcula del club
                eq, lg = EN._club_por_id(estado, of['club_id'])
                if eq is not None:
                    out[-1]['detalle'] = _detalle(ODT._objetivo_de(eq, lg), getattr(eq, 'balance', 0))
    except Exception as e:
        logger.error(f"No se pudo leer la oferta por calificación: {e}")
    for o in EN.ofertas_activas(estado):
        detalle = ""
        try:   # mismo criterio de objetivo que la oferta por calificación
            from alpha_football.ofertas_dt import _objetivo_de
            eq, lg = EN._club_por_id(estado, o['club_id'])
            if eq is not None:
                detalle = _detalle(_objetivo_de(eq, lg), getattr(eq, 'balance', 0))
        except Exception as e:
            logger.error(f"No se pudo calcular el detalle de la oferta de {o.get('club')}: {e}")
        out.append({'origen': 'banquillo', 'club': o['club'], 'liga': o.get('liga', ''), 'club_id': o['club_id'],
                    'motivo': o.get('causa') or "Despidieron a su DT" + (f" ({o['motivo']})" if o.get('motivo') else ""),
                    'plazo': int(o.get('jornadas', 0)), 'detalle': detalle})
    return out[:MAX_OFERTAS]


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Lista de ofertas (máx. 4) con ACEPTAR / RECHAZAR."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        ofertas = filas(estado)
        mouse_pos = pygame.mouse.get_pos()
        from alpha_football.ui.foco import traducir_eventos, marcar   # v4.2.0: teclado
        rects_foco = [r for i in range(len(ofertas)) for r in (rect_aceptar(i), rect_rechazar(i))] + [R_VOLVER]
        foco, eventos = traducir_eventos(estado, 'foco_ofertas_dt', rects_foco, list(pygame.event.get()), columnas=1)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                return 'league_screen'
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if R_VOLVER.collidepoint(ev.pos):
                    return 'league_screen'
                for i, o in enumerate(ofertas):
                    if rect_aceptar(i).collidepoint(ev.pos):
                        if o['origen'] == 'calif':       # v4.7.0: oferta por calificación (ofertas_dt)
                            from alpha_football import ofertas_dt as ODT
                            estado['espaldarazo_msg'] = ODT.aceptar(estado)
                            estado['contrato_modo'] = 'alta'
                            return 'contrato_dt_screen'
                        if EN.aceptar_oferta(estado, o['club_id']) is not None:
                            estado['contrato_modo'] = 'alta'
                            return 'contrato_dt_screen'
                    if rect_rechazar(i).collidepoint(ev.pos):
                        if o['origen'] == 'calif':
                            from alpha_football import ofertas_dt as ODT
                            ODT.rechazar(estado)
                        else:
                            EN.rechazar_oferta(estado, o['club_id'])
                        return None
        M.papel(screen)
        pygame.draw.rect(screen, M.TINTA, R_CABECERA)
        M.texto(screen, "Ofertas de banquillo", (R_CABECERA.x + 18, R_CABECERA.centery + 3), 44, 'titulo', M.PAPEL, 'midleft')
        if ofertas:
            M.texto(screen, "Clubes sin DT que preguntaron por ti", (R_VOLVER.x - 24, R_CABECERA.centery), 18, 'texto', M.PAPEL, 'midright', 420)
        M.boton(screen, R_VOLVER, "Volver", R_VOLVER.collidepoint(mouse_pos))
        if not ofertas:
            L.en_pantalla(screen, R_VACIO, ('sin_ofertas', L.dt_de(estado).clave), lambda c: L.telefono_mudo(c, L.dt_de(estado), None, 1))
            t = pygame.Rect(R_VACIO.x + 24, R_VACIO.bottom - 128, 740, 104)
            pygame.draw.rect(screen, M.TINTA, t)
            M.texto(screen, "El teléfono no suena", (t.x + 18, t.y + 8), 44, 'titulo', M.PAPEL)
            M.texto(screen, "Cuando un club que va mal eche a su DT y tu calificación alcance, te escribirán.", (t.x + 18, t.y + 66), 20,
                    'negrita', M.PAPEL, ancho=t.w - 36)
        for i, o in enumerate(ofertas):
            _dibujar_oferta(screen, estado, i, o, foco, mouse_pos)
        marcar(screen, rects_foco[foco])
        return None
    except Exception as e:
        logger.error(f"Error en ofertas_dt_screen: {e}", exc_info=True)
        return 'league_screen'


def _dibujar_oferta(screen, estado: dict, i: int, o: dict, foco: int, mouse_pos) -> None:
    r = M.vineta(screen, _fila(i))
    eq, liga = EN._club_por_id(estado, o['club_id'])
    if eq is not None and eq.jugadores:
        screen.blit(L.retrato(L.dt_de(estado), 150, r.height - 2 * M.BORDE), (r.x + M.BORDE, r.y + M.BORDE))
    pygame.draw.line(screen, M.TINTA, (r.x + 153, r.y), (r.x + 153, r.bottom - 1), M.BORDE)
    x, w = r.x + 170, 620
    d = M.texto(screen, o['club'], (x, r.y + 8), 38, 'titulo', ancho=w - 150)
    if o.get('escalon') or eq is not None:                  # las ofertas viejas no lo traen
        M.etiqueta(screen, f"Club {CR.nombre_escalon(o.get('escalon') or CR.escalon(eq)).lower()}", (d.right + 14, d.centery - 2), 17, ancla='midleft')
    if eq is not None:
        M.texto(screen, f"{o['liga']}  ·  media {eq.ovr_promedio}  ·  va {EN.posicion(liga, eq)}º", (x, r.y + 52), 18, 'negrita', ancho=w)
    if o.get('detalle'):
        M.texto(screen, o['detalle'], (x, r.y + 79), 18, 'texto', ancho=w)
    M.texto(screen, o['motivo'], (x, r.y + 106), 17, 'texto', M.GRIS, ancho=w)
    n = int(o['plazo'])
    M.texto(screen, n, (r.right - 330, r.y + 50), 64, 'titulo', ancla='center')
    M.texto(screen, "jornada para decidir" if n == 1 else "jornadas para decidir", (r.right - 330, r.y + 100), 16, 'negrita', M.GRIS, 'center', 210)
    ra, rr = rect_aceptar(i), rect_rechazar(i)
    M.boton(screen, ra, "Aceptar", ra.collidepoint(mouse_pos), principal=foco // 2 == i, px=22)      # rojo solo en la fila con el foco
    M.boton(screen, rr, "Rechazar", rr.collidepoint(mouse_pos), px=20)
