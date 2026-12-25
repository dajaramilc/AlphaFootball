# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — MOMENTOS. OFICINA > MOMENTOS.
Los grandes momentos de tu carrera, cada uno con una foto a color de su propia escena: se elige uno y se vuelve a ver.
Las fotos se revelan de a poco, una por vez, para que la pantalla no dé tirones.
Teclado: flechas · Enter ver · RePág AvPág página · Esc volver. Los datos salen de momentos.py.
"""
from __future__ import annotations

import logging
import time
from collections import OrderedDict
from typing import Optional

import pygame

from alpha_football import momentos as MO
from alpha_football.ui import manga as M, momento_screen as MS, momentos_motor as MM, navegacion

logger = logging.getLogger(__name__)
COLS, POR_PAGINA = 4, 8
MS_REVELA = 7                                               # lo que se trabaja por cuadro en las fotos que faltan
FOTO = {'inicio': (0, .8), 'fundacion': (1, .55), 'titulo': (0, .45), 'ascenso': (-1, .6), 'descenso': (0, .32), 'fichaje': (-1, .92), 'debut': (-1, .56),
        'goles': (0, .5), 'partidos': (0, .62), 'leyenda': (0, .4), 'llegada': (0, .52)}      # qué escena y en qué punto
FIESTAS = {'podio': "la copa en alto", 'manteo': "el técnico por los aires", 'vuelta': "la vuelta olímpica", 'travesano': "el travesaño roto", 'casi_cae': "la copa que casi se cae",
           'relevo': "el relevo", 'invasion': "la invasión", 'vestuario': "el vestuario", 'foto': "la foto", 'fuegos': "los fuegos", 'bus': "el bus", 'balcon': "el balcón",
           'aeropuerto': "el aeropuerto", 'asado': "el asado"}
_fotos: OrderedDict = OrderedDict()
_taller: dict = {'clave': None, 'gen': None}


def _carta(i: int) -> pygame.Rect:
    return pygame.Rect(20 + (i % COLS) * 312, 66 + (i // COLS) * 310, 300, 298)


def frase(m: dict) -> str:
    j = m.get('jugador') or {}
    n = j.get('apellido') or j.get('nombre') or ''
    return {'inicio': "Tu primer día", 'fundacion': f"Nace {m['club']}", 'titulo': m.get('nombre') or "Campeones", 'ascenso': "A primera", 'descenso': "Tocó bajar", 'fichaje': f"Llega {n}", 'debut': f"Debuta {n}",
            'goles': f"{n}: {m.get('cifra')} goles", 'partidos': f"{n}: {m.get('cifra')} partidos", 'leyenda': f"Adiós, {n}",
            'llegada': "Club nuevo"}.get(m['tipo'], MO.TIPOS.get(m['tipo'], ''))


def _clave(estado: dict, m: dict) -> tuple:
    return id(estado), m['id'], m['clave'], m['club']


def _revela(estado: dict, m: dict):
    """Generador: prepara y pinta un cuadro de la escena del momento; cada `next` hace una pieza."""
    e = MS.Escena(estado, m)
    n, k = FOTO.get(m['tipo'], (0, .6))
    n = n % len(e.actos)
    ms, escena, _nombre = e.actos[n]
    e.va, e.ultimo, t = n, n == len(e.actos) - 1, ms * k
    yield
    c = MM.Toma(None, e, t)
    escena(e, c, t)
    for p in c.pedidos:
        if callable(p):
            yield from MM.una_capa(p)
            continue
        while not p[0].adelantar(p[1]):
            yield
        yield
    s = pygame.Surface((MM.W, MM.H))
    MS.pintar(s, e, n, t)
    yield
    _fotos[_clave(estado, m)] = pygame.transform.smoothscale(s, (300, 169))
    while len(_fotos) > MO.MAX_LISTA:
        _fotos.popitem(last=False)


def _trabajar(estado: dict, vista: list) -> None:
    falta = next((m for m in vista if _clave(estado, m) not in _fotos), None)
    if falta is None:
        _taller.update(clave=None, gen=None)
        return
    if _taller['clave'] != _clave(estado, falta):
        _taller.update(clave=_clave(estado, falta), gen=_revela(estado, falta))
    fin = time.perf_counter() + MS_REVELA / 1000
    try:
        while time.perf_counter() < fin:
            if next(_taller['gen']) == 'espera':
                break
    except StopIteration:
        pass
    except Exception as e:                                  # una foto que no sale no puede tumbar el álbum
        logger.error(f"momentos: foto de {falta.get('clave')}: {e}", exc_info=True)
        _fotos[_clave(estado, falta)] = pygame.Surface((300, 169))


def _detalle(m: dict) -> str:
    """Cómo se contó: sirve para acordarse de cuál fiesta fue."""
    if m['tipo'] == 'titulo':
        n = [FIESTAS[x] for x in MO.escenas_de(m) if x in FIESTAS]
        t = ", ".join(n[:-1]) + (" y " if len(n) > 1 else "") + n[-1] if n else ""
        return t[:1].upper() + t[1:]
    j = m.get('jugador') or {}
    if m['tipo'] in ('fichaje', 'debut', 'goles', 'partidos', 'leyenda') and j:
        return f"{j.get('posicion', '')}, {j.get('edad', '')} años, media {j.get('overall', '')}"
    if m['tipo'] == 'llegada' and m.get('de'):
        return f"Venías de {m['de']}"
    return ""


def _dibujar(screen, estado: dict, m: dict, r: pygame.Rect, vivo: bool) -> None:
    foto = pygame.Rect(r.x, r.y, r.width, 169)
    pygame.draw.rect(screen, M.TINTA if vivo else M.PAPEL, r)
    img = _fotos.get(_clave(estado, m))
    if img is not None:
        screen.blit(img, foto)
    else:
        pygame.draw.rect(screen, M.TINTA, foto)
        M.texto(screen, "Revelando…", foto.center, 18, 'negrita', M.PAPEL, 'center')
    pygame.draw.line(screen, M.TINTA, (r.x, foto.bottom), (r.right - 1, foto.bottom), 3)
    pygame.draw.rect(screen, M.ROJO if vivo else M.TINTA, r, 5 if vivo else 3)
    M.etiqueta(screen, MO.TIPOS[m['tipo']], (r.x, r.y), 15)
    letra, suave = M.PAPEL if vivo else M.TINTA, M.GRIS_CLARO if vivo else M.GRIS
    M.texto(screen, frase(m), (r.x + 14, foto.bottom + 30), 27, 'titulo', letra, 'midleft', r.width - 28, 15)
    M.texto(screen, f"Temporada {m.get('temporada_de', m['temporada'])}. {m['club']}", (r.x + 14, foto.bottom + 60), 16, 'texto', suave, 'midleft', r.width - 28, 14)
    for i, ln in enumerate(M.lineas(_detalle(m), r.width - 28, 15, 'texto')[:2]):
        M.texto(screen, ln, (r.x + 14, foto.bottom + 86 + i * 20), 15, 'texto', suave, 'midleft', r.width - 28, 14)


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
        _trabajar(estado, vista)
        foco = navegacion.enfocado()
        for i, m in enumerate(vista):
            r = _carta(i)
            navegacion.registrar(r)
            _dibujar(screen, estado, m, r, r.collidepoint(mouse_pos) or (foco is not None and pygame.Rect(foco['rect']) == r and not estado.get('nav_raton')))
        return None
    except Exception as e:
        logger.error(f"Error en momentos_screen: {e}", exc_info=True)
        return 'league_screen'
