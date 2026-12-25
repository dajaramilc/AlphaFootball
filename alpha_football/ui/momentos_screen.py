# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — MOMENTOS. OFICINA > MOMENTOS.
Los grandes momentos de tu carrera como páginas sueltas de un manga: se elige uno y se vuelve a ver.
Teclado: flechas · Enter ver · RePág AvPág página · Esc volver. Los datos salen de momentos.py.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import momentos as MO
from alpha_football.ui import figuras_tinta as F, laminas as L, manga as M, navegacion

logger = logging.getLogger(__name__)
COLS, POR_PAGINA = 4, 8
LAMINA = {'inicio': 'dt_raya', 'fundacion': 'primera_bandera', 'titulo': 'copa_arriba', 'ascenso': 'bus_campeon', 'descenso': 'derrota', 'fichaje': 'camiseta_puesta', 'debut': 'estrella_nace',
          'goles': 'sube_escalera', 'partidos': 'medalla_oro', 'leyenda': 'aplausos', 'llegada': 'dt_presentado'}


def _carta(i: int) -> pygame.Rect:
    return pygame.Rect(20 + (i % COLS) * 312, 66 + (i // COLS) * 310, 300, 298)


def frase(m: dict) -> str:
    j = m.get('jugador') or {}
    n = j.get('apellido') or j.get('nombre') or ''
    return {'inicio': "Tu primer día", 'fundacion': f"Nace {m['club']}", 'titulo': m.get('nombre') or "Campeones", 'ascenso': "A primera", 'descenso': "Tocó bajar", 'fichaje': f"Llega {n}", 'debut': f"Debuta {n}",
            'goles': f"{n}: {m.get('cifra')} goles", 'partidos': f"{n}: {m.get('cifra')} partidos", 'leyenda': f"Adiós, {n}",
            'llegada': "Club nuevo"}.get(m['tipo'], MO.TIPOS.get(m['tipo'], ''))


def _dibujar(screen, estado: dict, m: dict, r: pygame.Rect, vivo: bool) -> None:
    foto = pygame.Rect(r.x, r.y, r.width, 214)

    def crear(c):
        eq = estado['mi_equipo']
        if eq.nombre != m['club']:
            from alpha_football import competiciones as CP
            eq = CP.equipo_por_nombre(estado, m['club']) or eq
        a = F.persona(MO.jugador_de(estado, m) or max(eq.jugadores, key=lambda j: (j.posicion != 'POR', j.overall)), eq)
        return L.ESCENAS[LAMINA[m['tipo']]](c, a, F.comparsa(a, m['id']), m['id'], {'club': m['club']})
    pygame.draw.rect(screen, M.TINTA if vivo else M.PAPEL, r)
    L.en_pantalla(screen, foto, ('momentos', m['id'], m['clave']), crear)
    pygame.draw.rect(screen, M.ROJO if vivo else M.TINTA, r, 5 if vivo else 3)
    M.etiqueta(screen, MO.TIPOS[m['tipo']], (r.x, r.y), 15)
    letra = M.PAPEL if vivo else M.TINTA
    M.texto(screen, frase(m), (r.x + 14, foto.bottom + 28), 26, 'titulo', letra, 'midleft', r.width - 28, 15)
    M.texto(screen, f"Temporada {m.get('temporada_de', m['temporada'])}. {m['club']}", (r.x + 14, foto.bottom + 60), 16, 'texto',
            M.GRIS_CLARO if vivo else M.GRIS, 'midleft', r.width - 28, 14)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        lista = MO.lista(estado)
        paginas = max(1, -(-len(lista) // POR_PAGINA))
        pag = estado['momentos_pag'] = max(0, min(int(estado.get('momentos_pag', 0) or 0), paginas - 1))
        vista, mouse_pos, elegido = lista[pag * POR_PAGINA:(pag + 1) * POR_PAGINA], pygame.mouse.get_pos(), None
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                    estado['momentos_pag'] = pag + (1 if ev.key == pygame.K_PAGEDOWN else -1)
                    return None
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if M.R_VOLVER.collidepoint(ev.pos):
                    return 'league_screen'
                elegido = next((m for i, m in enumerate(vista) if _carta(i).collidepoint(ev.pos)), None)
            elif ev.type == pygame.MOUSEWHEEL and ev.y:
                estado['momentos_pag'] = pag - (1 if ev.y > 0 else -1)
        if elegido:
            estado.update(momento_ver=elegido, momento_volver='momentos_screen')
            return 'momento_screen'
        M.papel(screen)
        M.cabecera(screen, "Momentos", mouse_pos, f"Página {pag + 1} de {paginas}" if paginas > 1 else f"{len(lista)} para el recuerdo" if lista else "",
                   estado.get('mi_equipo'))
        if not lista:
            M.vacio(screen, (20, 64, 1240, 620), 'copa', "Todavía no hay momentos.", "Un título, una figura que llega, el debut de un juvenil… quedan aquí para volver a verlos.")
            return None
        foco = navegacion.enfocado()
        for i, m in enumerate(vista):
            r = _carta(i)
            navegacion.registrar(r)
            _dibujar(screen, estado, m, r, r.collidepoint(mouse_pos) or (foco is not None and pygame.Rect(foco['rect']) == r and not estado.get('nav_raton')))
        return None
    except Exception as e:
        logger.error(f"Error en momentos_screen: {e}", exc_info=True)
        return 'league_screen'
