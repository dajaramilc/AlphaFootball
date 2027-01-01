# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO COMÚN DE OFICINA
El corcho por dentro: chinchetas, papeles torcidos, sellos y firmas, y quién escribe cada mensaje (su cara, su escudo o su dibujo).
La cara de un jugador, la ficha completa y el movimiento corto son los de Negociaciones (mercado_comun.py).
"""
from __future__ import annotations

import logging
import math
import random
from typing import Any, Optional

import pygame

from alpha_football import correo as C
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, vinetas

logger = logging.getLogger(__name__)

SECCION = 'oficina'
CORCHO, SOMBRA = mundo.color(SECCION), mundo.SOMBRAS[SECCION]
CREMA, HUESO = (250, 246, 236), (232, 222, 204)              # el papel de carta y la hoja ya leída
NOTA, MANILA, ACENTO = mundo.NOTA, mundo.MANILA, mundo.acento(SECCION)
CAFE = (96, 62, 30)                                          # letra de apoyo directo sobre papel o corcho
TINTA_AZUL = (26, 52, 140)
VERDE = (34, 122, 104)
_TITULARES: dict = {}


# ════════════════════════════════════════════════════════════ papeles
def chincheta(screen, x: int, y: int, color: tuple = M.ROJO, radio: int = 8) -> None:
    pygame.draw.circle(screen, (110, 74, 42), (x + 3, y + 4), radio)
    pygame.draw.circle(screen, color, (x, y), radio)
    pygame.draw.circle(screen, M.PAPEL, (x - radio // 3, y - radio // 3), max(2, radio // 4))


def torcida(screen, rect, color: tuple = CREMA, sube: int = 6, sombra: bool = True) -> None:
    """Una hoja mal puesta: el lado derecho `sube` píxeles (o baja, si es negativo). Va detrás de otra, sin texto."""
    r = pygame.Rect(rect)
    pts = [(r.x, r.y + sube), (r.right, r.y - sube), (r.right + sube // 2, r.bottom - sube), (r.x + sube // 2, r.bottom + sube)]
    if sombra:
        M.poligono(screen, [(x + 5, y + 6) for x, y in pts], SOMBRA)
    M.poligono(screen, pts, color)


def firma(screen, x: int, y: int, ancho: int, de: str, k: float = 1.0, color: tuple = TINTA_AZUL, alto: int = 14) -> None:
    """Un garabato que siempre es el mismo para el mismo nombre; con `k` menor que 1, a medio firmar."""
    az = random.Random(str(de))
    a, b, c = az.uniform(.42, .7), az.uniform(.08, .16), az.uniform(0, 3)
    n = max(3, round(ancho / 3 * k))
    pts = [(x + i * 3, y - alto * math.sin(i * a + c) * math.cos(i * b)) for i in range(n)]
    pygame.draw.lines(screen, color, False, pts, 3)
    if k >= 1:
        pygame.draw.line(screen, color, (x - 6, y + alto + 4), (x + ancho * .8, y + alto - 2), 2)


def sello(screen, t: str, centro: tuple, px: int = 34, color: tuple = M.ROJO) -> pygame.Rect:
    """Un sello de caucho: la palabra en su marco doble."""
    w, h = M.fuente(px, 'titulo').size(t)[0] + 28, px + 14
    r = pygame.Rect(0, 0, w, h)
    r.center = centro
    pygame.draw.rect(screen, color, r, 4)
    pygame.draw.rect(screen, color, r.inflate(-12, -12), 1)
    M.texto(screen, t, (r.centerx, r.centery + 2), px, 'titulo', color, 'center')
    return r


def matasellos(screen, fecha: str, centro: tuple, radio: int = 40, color: tuple = CAFE) -> None:
    """La fecha de una carta («sáb 15 ago 2026») en su sello redondo."""
    x, y = centro
    pygame.draw.circle(screen, color, centro, radio, 2)
    pygame.draw.circle(screen, color, centro, radio - 6, 1)
    partes = str(fecha).split()
    if len(partes) == 4:
        M.texto(screen, partes[1], (x, y + 1), 30, 'titulo', color, 'center')
        M.texto(screen, partes[2], (x, y - 18), 14, 'negrita', color, 'center', minimo=MC.minimo())
        M.texto(screen, partes[3], (x, y + 19), 14, 'negrita', color, 'center', minimo=MC.minimo())
    else:
        M.texto(screen, fecha, centro, 18, 'negrita', color, 'center', radio * 2 - 14)
    for i in range(3):
        pygame.draw.lines(screen, color, False, [(x + radio + a, y - 12 + i * 12 + 4 * math.sin(a / 6)) for a in range(0, 46, 3)], 2)


def hueco(screen, rect) -> pygame.Rect:
    """El sitio de un papel que todavía no llega: su contorno a trazos sobre el corcho."""
    r = pygame.Rect(rect)
    for a in range(0, r.width, 18):
        for y in (r.y, r.bottom - 3):
            pygame.draw.line(screen, SOMBRA, (r.x + a, y), (min(r.x + a + 10, r.right), y), 3)
    for a in range(0, r.height, 18):
        for x in (r.x, r.right - 3):
            pygame.draw.line(screen, SOMBRA, (x, r.y + a), (x, min(r.y + a + 10, r.bottom)), 3)
    return r


def molde(screen, cual: str, centro: tuple, alto: int, fondo: tuple = (66, 66, 66), filo: tuple = (128, 128, 128)) -> None:
    """El sitio vacío de una copa: su silueta."""
    from alpha_football.ui import copas, trofeos

    def crear():
        s = (copas.imagen(cual, alto) if copas.de_quien(cual) else trofeos.imagen(cual, alto)).copy()
        borde = pygame.mask.from_surface(s, 90)
        img = borde.to_surface(setcolor=fondo, unsetcolor=(0, 0, 0, 0))
        pts = borde.outline(3)
        if len(pts) > 2:
            pygame.draw.lines(img, filo, True, pts, 2)
        return img
    img = M.capa(('molde', cual, alto, fondo, filo), crear)
    screen.blit(img, img.get_rect(center=centro))


def cinta_adhesiva(screen, x: int, y: int, ancho: int = 64, sube: int = 8) -> None:
    """Un trozo de cinta que sujeta una foto por arriba."""
    M.poligono(screen, [(x - ancho // 2, y - 8 + sube), (x + ancho // 2, y - 8 - sube), (x + ancho // 2 + 4, y + 10 - sube), (x - ancho // 2 + 4, y + 10 + sube)], NOTA)


# ════════════════════════════════════════════════════════════ quién escribe
def _indice(estado: dict) -> dict:
    """{'jugadores': {nombre: (jugador, club)}, 'clubes': {nombre: Equipo}, 'de': lo ya averiguado}; vale una jornada."""
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    clave = (id(mi), estado.get('temporada'), getattr(liga, 'jornada_actual', 0), len(getattr(mi, 'jugadores', []) or []))
    cache = estado.get('_ofi_indice')
    if not cache or cache['clave'] != clave:
        from alpha_football import album as A
        try:
            jugadores, clubes = A.indice_mundo(estado), {e.nombre: e for e in A._clubes(estado)}
        except Exception as e:
            logger.error(f"No se pudo armar el índice de remitentes: {e}")
            jugadores, clubes = {}, {}
        cache = estado['_ofi_indice'] = {'clave': clave, 'jugadores': jugadores, 'clubes': clubes, 'de': {}}
    return cache


def jugador_llamado(estado: dict, nombre: str) -> tuple:
    """(jugador, su club) de quien sigue en el juego con ese nombre completo; (None, None) si no está."""
    ix = _indice(estado)
    j, club = ix['jugadores'].get(str(nombre), (None, None))
    return (j, ix['clubes'].get(club, club)) if j is not None else (None, None)


def _mas_largo(t: str, nombres) -> Optional[str]:
    return max((n for n in nombres if n and n in t), key=len, default=None)


def de_quien(estado: dict, m: dict) -> tuple:
    """(jugador del que trata o None, club del jugador, club que escribe si no es el tuyo)."""
    ix = _indice(estado)
    clave = (m.get('id'), m.get('asunto'))
    if clave in ix['de']:
        return ix['de'][clave]
    mi, asunto = estado.get('mi_equipo'), str(m.get('asunto', ''))
    j, club = C.jugador_de(estado, m), mi
    if j is None:
        n = _mas_largo(asunto, ix['jugadores'])
        if n and ' ' in n:
            j, club = jugador_llamado(estado, n)
    ajeno = None
    if m.get('remitente') not in ('jugador', 'presidente'):
        n = _mas_largo(f"{m.get('firma') or ''} {asunto} {str(m.get('cuerpo', ''))[:300]}", [x for x in ix['clubes'] if x != getattr(mi, 'nombre', '')])
        ajeno = ix['clubes'].get(n)
    ix['de'][clave] = (j, club, ajeno)
    return ix['de'][clave]


def nombre_remitente(estado: dict, m: dict) -> str:
    j, _club, ajeno = de_quien(estado, m)
    if m.get('remitente') == 'jugador' and j is not None:
        return j.nombre_completo
    if m.get('remitente') == 'club':
        return getattr(ajeno or estado.get('mi_equipo'), 'nombre', '') or "Club"
    return C.REMITENTES.get(m.get('remitente'), str(m.get('remitente') or ''))


def pendiente(m: dict) -> bool:
    """¿Pide una decisión que todavía no tomaste?"""
    ev = m.get('evento')
    return bool(ev) and ev.get('resuelto') is None


def persona(screen, rect, p, fondo: tuple) -> None:
    """La cara de un señor de traje (el presidente, un técnico), pintada en el hilo de dibujo."""
    from alpha_football.ui import laminas as L
    r = pygame.Rect(rect)
    clave = ('retrato', p.clave, r.w, r.h, fondo, False, 0)          # la misma de laminas.retrato
    if clave not in M._CAPAS:
        vinetas.encargar(clave, lambda: L.retrato(p, r.w, r.h, fondo), 0)
        pygame.draw.rect(screen, fondo, r)
        return
    screen.blit(L.retrato(p, r.w, r.h, fondo), r)


def _cruz(screen, r: pygame.Rect) -> None:
    pygame.draw.rect(screen, M.PAPEL, r)
    g, l = max(4, r.width // 5), round(r.width * .62)
    for q in (pygame.Rect(0, 0, g, l), pygame.Rect(0, 0, l, g)):
        q.center = r.center
        pygame.draw.rect(screen, M.ROJO, q)


def remitente(screen, rect, estado: dict, m: dict, zoom: float = 1.0) -> None:
    """Quién escribe, dibujado: el jugador del que se habla, el escudo del otro club, el presidente o la cruz del médico."""
    from alpha_football.ui import laminas as L
    r = pygame.Rect(rect)
    j, club, ajeno = de_quien(estado, m)
    quien, mi = m.get('remitente'), estado.get('mi_equipo')
    if j is not None:
        MC.cara(screen, r, estado, j, club if not isinstance(club, str) else None, zoom)
        if quien == 'medico':
            lado = max(16, r.width // 3)
            _cruz(screen, pygame.Rect(r.right - lado, r.bottom - lado, lado, lado))
        return
    if quien == 'medico':
        _cruz(screen, r)
        return
    if quien in ('directiva', 'presidente'):
        persona(screen, r, L.presidente(estado), MC.color_club(mi))
        return
    if quien == 'prensa':
        pygame.draw.rect(screen, HUESO, r)
        k = r.width / 48
        pygame.draw.rect(screen, M.TINTA, (r.x + 8 * k, r.y + 9 * k, 32 * k, 7 * k))
        pygame.draw.rect(screen, M.APAGADO, (r.x + 8 * k, r.y + 20 * k, 15 * k, 19 * k))
        for i in range(4):
            pygame.draw.rect(screen, M.TINTA, (r.x + 26 * k, r.y + (20 + i * 5) * k, 14 * k, max(1, 2 * k)))
        return
    pygame.draw.rect(screen, HUESO, r)
    M.insignia(screen, ajeno or mi, r.center, round(min(r.size) * .78))


# ════════════════════════════════════════════════════════════ piezas de lista
def tira(screen, rect, elegida: bool, encima: bool, color: tuple = CREMA, punta: int = 16) -> pygame.Rect:
    """Una tira de papel sobre el corcho; la elegida, amarilla y con una punta hacia lo que abre."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, SOMBRA, r.move(3, 4))
    if not elegida:
        pygame.draw.rect(screen, M.PAPEL if encima else color, r)
    elif punta:
        M.poligono(screen, [r.topleft, (r.right, r.y), (r.right + punta, r.centery), (r.right, r.bottom - 1), (r.x, r.bottom - 1)], NOTA)
    else:
        pygame.draw.rect(screen, NOTA, r)
    return r


def renglones(screen, t: Any, x: int, y: int, ancho: int, px: int, estilo: str = 'negrita', color: tuple = M.TINTA, maximo: int = 2,
              minimo: int = 14, salto: float = 1.12) -> int:
    """El texto en hasta `maximo` renglones desde (x, y), con la letra que quepa. Devuelve la y donde acaba."""
    ls, px = M.lineas_que_caben(str(t), ancho, px, estilo, maximo, MC.minimo(minimo))
    paso = round(px * salto)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, y + paso * i + paso // 2), px, estilo, color, 'midleft', ancho + 4, MC.minimo(minimo))
    return y + paso * len(ls)


def titular(screen, t: Any, rect, px: int, maximo: int = 2, color: tuple = M.TINTA, minimo: int = 15, centrado: bool = True,
            letra: str = 'titulo') -> int:
    """Un titular que llena `rect`: la letra más grande con la que cabe en `maximo` renglones. Devuelve la y donde acaba."""
    r = pygame.Rect(rect)
    clave = ('titular', str(t), r.w, r.h, px, maximo, letra, M.LECTURA['texto_grande'])
    if clave not in _TITULARES:
        for n in range(px, minimo - 1, -1):
            ls = M.lineas(str(t), r.w, n, letra)
            if len(ls) <= maximo and len(ls) * n <= r.h + n * .1 and all(M.fuente(n, letra).size(x)[0] <= r.w for x in ls):
                break
        else:
            ls = M.lineas(str(t), r.w, n, letra, max(1, min(maximo, r.h // n)))
        if len(_TITULARES) > 400:
            _TITULARES.clear()
        _TITULARES[clave] = (ls, n)
    ls, n = _TITULARES[clave]
    y = r.y + (r.h - len(ls) * n) / 2 if centrado else r.y
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.x, y + n * i + n / 2 + 1), n, letra, color, 'midleft')
    return round(y + len(ls) * n)
