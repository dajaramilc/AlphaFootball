# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Gala de premios (Pygame, v0.4.17.0)
Balón de Oro (octubre) y Jugador Sudamericano del Año (enero). Solo se abre si el ganador o alguien
del podio juega en tu club: el hub la muestra una vez por gala (datos_carrera['gala_premio_pendiente']).
Enter, Espacio o clic pasa a la siguiente gala o vuelve al hub.
"""
from __future__ import annotations

from alpha_football import sonidos
from alpha_football.ui import navegacion
import logging
from datetime import date
from typing import Optional
import pygame

from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui.paginas_temporada import persona_de

logger = logging.getLogger(__name__)

MESES = ('enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
         'noviembre', 'diciembre')
R_PREMIO = pygame.Rect(20, 14, 1240, 84)         # expuestos (ayuda H)
R_ESCENA = pygame.Rect(20, 110, 660, 576)
R_GANADOR = pygame.Rect(696, 110, 564, 290)
R_PODIO = pygame.Rect(696, 412, 564, 186)
R_CONTINUAR = pygame.Rect(886, 610, 374, 76)


def _pendientes(estado: dict) -> list:
    dc = estado.setdefault('datos_carrera', {})
    if not isinstance(dc.get('gala_premio_pendiente'), list):
        dc['gala_premio_pendiente'] = []
    return dc['gala_premio_pendiente']


def _valida(g) -> bool:
    return isinstance(g, dict) and bool(((g.get('datos') or {}).get('ganador') or {}).get('nombre'))


def _fecha_larga(txt) -> str:
    try:
        d = date.fromisoformat(str(txt))
        return f"Gala del {d.day} de {MESES[d.month - 1]} de {d.year}"
    except Exception:
        return ""


def es_tuyo(gala: dict, x: dict, mi: Optional[str]) -> bool:
    """¿Juega contigo? Manda `tuyos` (los de tu club hoy); una gala guardada sin la clave se mira por club."""
    tuyos = gala.get('tuyos')
    return x.get('nombre') in tuyos if isinstance(tuyos, list) else bool(mi and x.get('equipo') == mi)


def _persona(estado: dict, x: dict):
    """El premiado con su cara y su camiseta (si ya no está en el juego, uno con su nombre)."""
    from alpha_football import noticias as N
    try:
        hallado = N.jugadores_de(estado, {'jugadores_ids': [x.get('id', -1)], 'jugadores_nombres': [x.get('nombre')]})
        if hallado:
            j, club = hallado[0]
            eq = next((e for e in [estado.get('mi_equipo')] + list(getattr(estado.get('liga'), 'equipos', None) or [])
                       if e is not None and e.nombre == club), None)
            if eq is not None:
                return persona_de(estado, eq, j)
            return F.persona(j, str(x.get('equipo') or club))
    except Exception as e:
        logger.error(f"No se encontró al premiado {x.get('nombre')}: {e}")
    return F.persona({'id': x.get('nombre'), 'nombre': x.get('nombre')}, str(x.get('equipo') or ''))


def _con_balon(c, a, n) -> tuple:
    """El ganador levanta el balón bajo los reflectores."""
    L._cielo(c)
    for x in (200, 760):
        c.mancha([(x - 50, -10), (x + 50, -10), (660 if x < 480 else 520, 600), (440 if x < 480 else 300, 600)], (64, 64, 64), 0)
    L._rayos(c, 480, 110, F.PAPEL, 40, 130, n, 1.1)
    c.caja(300, 530, 360, 100, F.PAPEL, 8)
    F.cuerpo(c, 480, 378, .98, a, 'alza', sostiene=lambda c, q: F.balon_oro(c, *L._en_alto(q), .74))
    L._confeti(c, n, 46)
    return 480, 290


_sonado: dict = {}                      # premios que ya se anunciaron con fanfarria


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        pend = _pendientes(estado)
        while pend and not _valida(pend[0]):         # gala dañada: se descarta y no traba el hub
            pend.pop(0)
        if not pend:
            return 'league_screen'
        avanzar = False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE,
                                                        pygame.K_ESCAPE):
                avanzar = True
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                avanzar = True
        if avanzar:
            pend.pop(0)
            while pend and not _valida(pend[0]):
                pend.pop(0)
            return None if pend else 'league_screen'

        from alpha_football.premios import PREMIOS
        gala = pend[0]
        datos = gala['datos']
        g = datos['ganador']
        nombre = (PREMIOS.get(gala.get('premio')) or {}).get('nombre', "Premio de la temporada")
        mi = getattr(estado.get('mi_equipo'), 'nombre', None)
        M.papel(screen)
        if estado.get('animaciones', True):
            sonidos.una_vez(_sonado, f"{id(gala)}:{gala.get('premio')}", 'fanfarria')
        cab = R_PREMIO
        pygame.draw.rect(screen, M.TINTA, cab)
        M.texto(screen, nombre, (cab.x + 20, cab.centery + 3), 60, 'titulo', M.PAPEL, 'midleft', 780)
        M.texto(screen, f"Temporada {datos.get('temporada', '?')}", (cab.right - 20, cab.y + 26), 20, 'negrita', M.PAPEL, 'midright', 380)
        M.texto(screen, _fecha_larga(gala.get('fecha')), (cab.right - 20, cab.y + 56), 18, 'texto', M.GRIS_CLARO, 'midright', 380)
        clave = ('gala', gala.get('premio'), datos.get('temporada'), g.get('nombre'))
        L.en_pantalla(screen, R_ESCENA, clave, lambda c: _con_balon(c, _persona(estado, g), 7))

        r = M.vineta(screen, R_GANADOR)
        x, w = r.x + 22, r.width - 44
        M.etiqueta(screen, "Ganó uno de los tuyos" if es_tuyo(gala, g, mi) else "El ganador", (r.x, r.y), 17)
        ls, px = M.lineas_que_caben(str(g.get('nombre', '?')), w, 60, 'titulo', 2, 32)
        y = r.y + 40
        for ln in ls:
            M.texto(screen, ln, (x, y), px, 'titulo')
            y += round(px * .9)
        M.texto(screen, f"{g.get('equipo', '?')}, {g.get('liga', '?')}", (x, y + 12), 19, 'negrita', ancho=w)
        M.texto(screen, f"{g.get('posicion', '?')}, media {g.get('ovr', '?')}", (x, y + 38), 18, 'texto', M.GRIS, ancho=w)
        for i, (v, t) in enumerate(((g.get('goles', 0), "goles"), (g.get('asistencias', 0), "asistencias"),
                                    (f"{float(g.get('nota', 0) or 0):.2f}", "nota"), (g.get('pj', 0), "partidos"))):
            M.texto(screen, v, (x + i * w // 4, r.bottom - 76), 44, 'titulo', ancho=w // 4 - 8)
            M.texto(screen, t, (x + i * w // 4, r.bottom - 30), 16, 'negrita', M.GRIS, ancho=w // 4 - 8)

        r = M.vineta(screen, R_PODIO)
        otros = [x for x in (datos.get('podio') or [])[1:3] if isinstance(x, dict)]
        if not otros:
            L.en_pantalla(screen, r, clave + ('solo',), lambda c: L.ESCENAS['estadio_lleno'](c, _persona(estado, g), _persona(estado, g), 3, {}))
            M.etiqueta(screen, "Sin más candidatos: arrasó", (r.x, r.y), 17)
        for i, x_ in enumerate(otros):
            f = pygame.Rect(r.x + 3, r.y + 3 + i * 90, r.width - 6, 90)
            suyo = es_tuyo(gala, x_, mi)
            pygame.draw.rect(screen, M.TINTA if suyo else M.PAPEL, f)
            if i:
                pygame.draw.line(screen, M.TINTA, f.topleft, f.topright, 2)
            screen.blit(M.capa(('podio',) + clave + (i, x_.get('nombre')), lambda x_=x_: L.retrato(_persona(estado, x_), 96, 90)), f.topleft)
            color, apoyo = (M.PAPEL, M.GRIS_CLARO) if suyo else (M.TINTA, M.GRIS)
            M.texto(screen, f"{i + 2}º", (f.x + 112, f.centery + 3), 44, 'titulo', color, 'midleft')
            M.texto(screen, str(x_.get('nombre', '?')), (f.x + 172, f.y + 14), 28, 'titulo', color, ancho=f.width - 188)
            M.texto(screen, f"{x_.get('equipo', '?')}: {x_.get('goles', 0)} goles, nota {float(x_.get('nota', 0) or 0):.2f}",
                    (f.x + 172, f.y + 52), 17, 'negrita', apoyo, ancho=f.width - 188)
        M.boton(screen, R_CONTINUAR, "Siguiente premio" if len(pend) > 1 else "Continuar", R_CONTINUAR.collidepoint(pygame.mouse.get_pos()),
                principal=True, px=36, estilo='titulo')
        return None
    except Exception as e:
        logger.error(f"Error en gala_balon_screen: {e}", exc_info=True)
        estado.setdefault('datos_carrera', {})['gala_premio_pendiente'] = []
        return 'league_screen'
