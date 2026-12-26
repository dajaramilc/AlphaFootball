# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — MOMENTOS. OFICINA > MOMENTOS.
Las fotos de tu carrera pegadas en el corcho, cada una sacada de su propia escena. La elegida, en grande; clic o Enter la vuelve a ver.
Las fotos se revelan de a poco, una por vez, para que la pantalla no dé tirones.
Teclado: flechas · Enter ver · V ficha del jugador · RePág AvPág página · Esc volver. Los datos salen de momentos.py.
"""
from __future__ import annotations

import logging
import time
from collections import OrderedDict
from typing import Optional

import pygame

from alpha_football import momentos as MO
from alpha_football.ui import copas, manga as M, mercado_comun as MC, momento_screen as MS, momentos_motor as MM, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)
COLS, POR_PAGINA = 2, 6
TAM = (520, 292)                                            # a lo que se guarda cada foto
R_GRANDE = pygame.Rect(24, 72, 640, 616)
R_FOTO = pygame.Rect(R_GRANDE.x + 18, R_GRANDE.y + 18, 604, 339)
R_VER = pygame.Rect(R_GRANDE.x + 26, R_GRANDE.bottom - 68, 260, 48)
R_JUGADOR = pygame.Rect(R_VER.right + 16, R_VER.y, 200, 48)
R_CALENDARIO = R_VER
MS_REVELA = 7                                               # lo que se trabaja por cuadro en las fotos que faltan
FOTO = {'inicio': (0, .8), 'fundacion': (1, .55), 'titulo': (0, .45), 'ascenso': (-1, .6), 'descenso': (0, .32), 'fichaje': (-1, .92), 'debut': (-1, .56),
        'goles': (0, .5), 'partidos': (0, .62), 'leyenda': (0, .4), 'llegada': (0, .52)}      # qué escena y en qué punto
FIESTAS = {'podio': "la copa en alto", 'manteo': "el técnico por los aires", 'vuelta': "la vuelta olímpica", 'travesano': "el travesaño roto", 'casi_cae': "la copa que casi se cae",
           'relevo': "el relevo", 'invasion': "la invasión", 'vestuario': "el vestuario", 'foto': "la foto", 'fuegos': "los fuegos", 'bus': "el bus", 'balcon': "el balcón",
           'aeropuerto': "el aeropuerto", 'asado': "el asado"}
_fotos: OrderedDict = OrderedDict()
_taller: dict = {'clave': None, 'gen': None}


def _carta(i: int) -> pygame.Rect:
    return pygame.Rect(690 + (i % COLS) * 290, 72 + (i // COLS) * 208, 276, 196)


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
    _fotos[_clave(estado, m)] = pygame.transform.smoothscale(s, TAM)
    while len(_fotos) > 40:
        _fotos.popitem(last=False)


def _de_quien(estado: dict, m: dict) -> tuple:
    """(jugador, club) del protagonista, si sigue en el juego."""
    j = m.get('jugador') or {}
    return O.jugador_llamado(estado, f"{j.get('nombre', '')} {j.get('apellido', '')}".strip()) if j else (None, None)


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
        _fotos[_clave(estado, falta)] = pygame.Surface(TAM)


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


def _foto(screen, estado: dict, m: dict, r: pygame.Rect) -> None:
    img = _fotos.get(_clave(estado, m))
    if img is None:
        pygame.draw.rect(screen, M.TINTA, r)
        M.texto(screen, "Revelando…", r.center, 18, 'negrita', M.PAPEL, 'center', r.width - 20)
        return
    chica = M.capa(('foto_momento', _clave(estado, m), r.size, id(img)), lambda: pygame.transform.smoothscale(img, r.size).convert())
    screen.blit(chica, r)


def _chica(screen, estado: dict, m: dict, r: pygame.Rect, viva: bool, i: int) -> None:
    pygame.draw.rect(screen, O.SOMBRA, r.move(4, 5))
    pygame.draw.rect(screen, O.NOTA if viva else M.PAPEL, r)
    _foto(screen, estado, m, pygame.Rect(r.x + 8, r.y + 8, r.width - 16, 146))
    M.etiqueta(screen, MO.TIPOS[m['tipo']], (r.x + 8, r.y + 8), 15)
    O.titular(screen, frase(m), (r.x + 12, r.bottom - 40, r.width - 60, 38), 22, 2, minimo=14)
    M.texto(screen, f"T{m.get('temporada_de', m['temporada'])}", (r.right - 10, r.bottom - 21), 17, 'negrita', O.CAFE, 'midright')
    O.cinta_adhesiva(screen, r.centerx, r.y, sube=4 if i % 2 else -4)


def _grande(screen, estado: dict, m: dict, mouse_pos) -> None:
    from alpha_football.ui import torneo
    r = R_GRANDE
    O.torcida(screen, r.inflate(-12, -8), O.HUESO, -8)
    mundo.hoja(screen, O.SECCION, r, M.PAPEL, r.collidepoint(mouse_pos))
    _foto(screen, estado, m, R_FOTO)
    O.cinta_adhesiva(screen, r.centerx, r.y, 110, 6)
    x, ancho = r.x + 26, r.width - 52
    M.insignia(screen, torneo.club(estado, m['club']), (x + 38, R_FOTO.bottom + 58), 76)
    y = O.titular(screen, frase(m), (x + 92, R_FOTO.bottom + 14, ancho - 92, 56), 50, 1, minimo=20)
    M.texto(screen, f"{m['club']}, temporada {m.get('temporada_de', m['temporada'])}", (x + 92, y + 18), 20, 'negrita', O.CAFE, 'midleft', ancho - 92, MC.minimo())
    O.renglones(screen, _detalle(m), x, R_FOTO.bottom + 108, ancho, 20, 'texto', maximo=3)
    M.boton(screen, R_VER, "VOLVER A VERLO", R_VER.collidepoint(mouse_pos), principal=True)
    if _de_quien(estado, m)[0] is not None:
        M.boton(screen, R_JUGADOR, "SU FICHA (V)", R_JUGADOR.collidepoint(mouse_pos))


def _vacio(screen, estado: dict, mouse_pos) -> None:
    """Sin momentos: los marcos ya están puestos, cada uno con lo que falta pegar."""
    tipo = str(getattr(estado.get('liga'), 'tipo', '') or '')
    r = mundo.hoja(screen, O.SECCION, R_GRANDE, M.PAPEL)
    pygame.draw.rect(screen, M.TINTA, R_FOTO)
    pygame.draw.polygon(screen, (52, 48, 42), [(R_FOTO.centerx - 40, R_FOTO.y), (R_FOTO.centerx + 40, R_FOTO.y), (R_FOTO.centerx + 210, R_FOTO.bottom), (R_FOTO.centerx - 210, R_FOTO.bottom)])
    O.molde(screen, copas.codigo('liga', tipo), R_FOTO.center, 270, (30, 30, 30), O.ACENTO)
    O.cinta_adhesiva(screen, r.centerx, r.y, 110, 6)
    O.titular(screen, "Aquí va tu primera copa", (r.x + 26, R_FOTO.bottom + 14, r.width - 52, 60), 54, 1)
    O.renglones(screen, "Las fotos se pegan solas cuando pasa algo que valga la pena. También cuando desciendes, pero eso no lo decimos.",
                r.x + 26, R_FOTO.bottom + 86, r.width - 52, 21, 'texto', maximo=3)
    M.boton(screen, R_CALENDARIO, "IR AL CALENDARIO", R_CALENDARIO.collidepoint(mouse_pos), principal=True)
    for i, t in enumerate(("Un fichaje que haga ruido", "Un juvenil que debuta", "Un goleador de cifras redondas", "Un ascenso con lágrimas", "La despedida de una leyenda",
                           "Una foto borrosa del asado")):
        q = O.hueco(screen, _carta(i))
        O.cinta_adhesiva(screen, q.centerx, q.y, sube=4 if i % 2 else -4)
        O.renglones(screen, t, q.x + 22, q.y + 70, q.width - 44, 23, 'titulo')


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        lista = MO.lista(estado)
        paginas = max(1, -(-len(lista) // POR_PAGINA))
        pag = estado['momentos_pag'] = max(0, min(int(estado.get('momentos_pag', 0) or 0), paginas - 1))
        vista, mouse_pos, elegido = lista[pag * POR_PAGINA:(pag + 1) * POR_PAGINA], pygame.mouse.get_pos(), None
        eventos = pygame.event.get()
        sel = max(0, min(int(estado.get('momentos_sel', 0) or 0), len(vista) - 1)) if vista else 0
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                    estado['momentos_pag'], estado['momentos_sel'] = pag + (1 if ev.key == pygame.K_PAGEDOWN else -1), 0
                    return None
                if ev.key == pygame.K_v and vista:
                    MC.abrir_ficha(estado, *_de_quien(estado, vista[sel]))
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if M.R_VOLVER.collidepoint(ev.pos):
                    return 'league_screen'
                if not vista:
                    if R_CALENDARIO.collidepoint(ev.pos):
                        return 'calendario_screen'
                    continue
                if R_JUGADOR.collidepoint(ev.pos) and MC.abrir_ficha(estado, *_de_quien(estado, vista[sel])):
                    continue
                elegido = vista[sel] if R_GRANDE.collidepoint(ev.pos) else next((m for i, m in enumerate(vista) if _carta(i).collidepoint(ev.pos)), None)
            elif ev.type == pygame.MOUSEWHEEL and ev.y:
                estado['momentos_pag'], estado['momentos_sel'] = pag - (1 if ev.y > 0 else -1), 0
        if elegido:
            estado.update(momento_ver=elegido, momento_volver='momentos_screen')
            return 'momento_screen'
        mundo.fondo(screen, O.SECCION)
        mundo.cabecera(screen, O.SECCION, "Momentos", mouse_pos, f"Página {pag + 1} de {paginas}" if paginas > 1 else f"{len(lista)} para el recuerdo" if lista else "",
                       estado.get('mi_equipo'))
        if not lista:
            _vacio(screen, estado, mouse_pos)
            return None
        if estado.get('nav_raton'):                         # con el ratón encima de una, se ve en grande
            sel = next((i for i in range(len(vista)) if _carta(i).collidepoint(mouse_pos)), sel)
        estado['momentos_sel'] = sel
        _trabajar(estado, [vista[sel]] + vista)
        for i, m in enumerate(vista):
            navegacion.registrar(_carta(i), frase(m), principal=i == sel, al_enfocar=lambda i=i: estado.__setitem__('momentos_sel', i))
            _chica(screen, estado, m, _carta(i), i == sel, i)
        for i in range(len(vista), POR_PAGINA):
            O.hueco(screen, _carta(i))
        _grande(screen, estado, vista[sel], mouse_pos)
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en momentos_screen: {e}", exc_info=True)
        return 'league_screen'
