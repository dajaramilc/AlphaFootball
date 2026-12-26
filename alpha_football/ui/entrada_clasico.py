# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA ENTRADA DE LOS CLÁSICOS
Antes del pitazo de un clásico o contra un enemigo: los dos capitanes entran corriendo, se frenan cara a cara y cae el
título con el historial. Dura MS y se salta con cualquier tecla o clic.
"""
from __future__ import annotations

import math

import pygame

from alpha_football import identidad, rivalidades as RV, sonidos
from alpha_football.ui import manga as M, marioneta, navegacion, vineta_viva as VV
from alpha_football.ui.esqueleto import POSES, intermedia
from alpha_football.ui.gol_animado import _01, _acelera, _estrella, _frena, _mix, _rayos, _rebote, _suave

MS = 5600
W, H = M.ANCHO, M.ALTO
PISO, ZOOM = 640, .86
LLEGAN, FRENAN, SELLO = 850, 1150, 1500
TITULO = {'clasico': "CLÁSICO", 'enemigo': "ENEMIGOS"}
LETRA = {'G': M.TINTA, 'E': M.PISTA, 'P': M.ROJO}


def abrir(estado: dict, local, visitante, tipo: str, reparto, capitanes: tuple) -> dict:
    mi = estado.get('mi_equipo')
    rival = visitante if getattr(mi, 'id', None) == local.id else local
    return {'desde': None, 'tipo': tipo, 'equipos': (local, visitante), 'personas': tuple(reparto.de(j, l) if j is not None else None for j, l in zip(capitanes, 'lv')),
            'nombres': tuple(getattr(j, 'apellido', '') for j in capitanes), 'historial': RV.con(estado, rival.nombre), 'frase': RV.frase(estado, rival.nombre), 'rival': rival.nombre}


def _pose(t: float, i: int) -> dict:
    if t < LLEGAN:
        return VV._corre(t, 1.25)
    if t < FRENAN:
        return intermedia(VV._corre(LLEGAN, 1.25), POSES['cruzado'], _suave((t - LLEGAN) / (FRENAN - LLEGAN)))
    q = POSES['cruzado']
    return VV._vaiven(q, {**q, 'to': q.get('to', 0) + 7, 'ca': q.get('ca', 0) + 6}, t - FRENAN + i * 260, 620)


def _x(t: float, i: int) -> float:
    lejos, cerca = (-260, 440) if i == 0 else (W + 260, W - 440)
    empuje = 16 * math.sin(max(0, t - FRENAN) / 620 * math.pi) * (1 if i == 0 else -1)
    return _mix(lejos, cerca, _frena(_01(t / FRENAN))) + empuje


def _actuar(d: dict):
    def f(c, t):
        for i, p in enumerate(d['personas']):
            c.muneco(p, _pose(t, i), 0, espejo=i == 1)
    return f


def _telon(d: dict) -> pygame.Surface:
    """La pantalla partida en diagonal con el color de cada uno."""
    s = pygame.Surface((W, H))
    a, b = (tuple(identidad.de(e)['principal']) for e in d['equipos'])
    if sum(abs(x - y) for x, y in zip(a, b)) < 90:
        b = M.TINTA if sum(a) > 300 else M.PAPEL
    s.fill(a)
    M.poligono(s, [(W // 2 + 90, 0), (W, 0), (W, H), (W // 2 - 90, H)], b)
    M.trama(s, (0, 0, W, H), paso=10, radio=1.6)
    pts = [(W // 2 + 96, -10), (W // 2 + 24, 230), (W // 2 + 70, 240), (W // 2 - 26, 480), (W // 2 + 14, 490), (W // 2 - 96, H + 10)]
    pygame.draw.lines(s, M.TINTA, False, pts, 26)
    pygame.draw.lines(s, M.PAPEL, False, pts, 12)
    return s


def paso(screen, d: dict, estado: dict, teclas: list, clic) -> bool:
    """Un cuadro. True cuando terminó o la saltaron."""
    actuar, claves = _actuar(d), tuple(p.clave if p else None for p in d['personas'])
    lista = VV.alistar(('entrada', *claves), actuar, 3000)
    ahora = pygame.time.get_ticks()
    if d['desde'] is None:
        d.setdefault('pedida', ahora)
        if lista or ahora - d['pedida'] > 1500:                     # el reloj arranca cuando los capitanes están pintados
            d['desde'] = ahora
    t = ahora - d['desde'] if d['desde'] is not None else 0
    if teclas or clic or t >= MS:
        return True
    if not estado.get('animaciones', True):
        t = 3000
    elif t >= 700:                                                  # ya están los dos escudos
        sonidos.una_vez(d, 'aplauso', 'aplauso')
    navegacion.modal()
    navegacion.propio()
    screen.blit(M.capa(('entrada', d['equipos'][0].nombre, d['equipos'][1].nombre), lambda: _telon(d)), (0, 0))
    if t > SELLO:
        _rayos(screen, W // 2, 330, M.PAPEL, 26, 520, t / 5200, .7)
    for i, eq in enumerate(d['equipos']):
        from alpha_football.ui import vinetas as V
        esc = V.insignia(eq, 150)
        k = _frena(_01(t / 700))
        screen.blit(esc, esc.get_rect(center=(_mix(-120, 120, k) if i == 0 else _mix(W + 120, W - 120, k), 120)))
    for i, p in enumerate(d['personas']):
        if p is not None and d['desde'] is not None:
            x = _x(t, i)
            pygame.draw.ellipse(screen, M.TINTA, (x - 130, PISO - 14, 260, 26))
            marioneta.de(p, i == 1).dibujar(screen, _pose(t, i), x, PISO, ZOOM)
    if t > FRENAN:
        u = _01((t - FRENAN) / 420)
        if u < 1:
            _estrella(screen, W // 2, 330, 40 + 210 * _rebote(u) * (1 - _acelera(u)), M.PAPEL, 15, .1, 6)
    _pie(screen, d, t)
    if t > SELLO:
        u = _01((t - SELLO) / 240)
        z = _mix(2.4, 1, _acelera(u))
        s = M.capa(('sello', d['tipo']), lambda: _sello(TITULO[d['tipo']]))
        r = pygame.transform.rotozoom(s, 4, z)
        tiembla = 9 * max(0, 1 - (t - SELLO - 240) / 260) if u >= 1 else 0
        screen.blit(r, r.get_rect(center=(W // 2 + round(math.sin(t * .1) * tiembla), 470 + round(math.cos(t * .13) * tiembla))))


def _sello(t: str) -> pygame.Surface:
    w, h = M.fuente(150, 'titulo').size(t)
    s = pygame.Surface((w + 90, h + 24), pygame.SRCALPHA)
    q = s.get_rect()
    M.poligono(s, [(26, 0), (q.w, 0), (q.w - 26, q.h), (0, q.h)], M.PAPEL)
    M.poligono(s, [(32, 7), (q.w - 10, 7), (q.w - 32, q.h - 7), (10, q.h - 7)], M.ROJO)
    M.texto(s, t, (q.centerx, q.centery + 6), 150, 'titulo', M.PAPEL, 'center')
    return s


def _pie(screen, d: dict, t: float) -> None:
    """El historial, en una franja de tinta que sube."""
    dy = round((1 - _rebote(_01((t - FRENAN) / 420))) * 170) if t > FRENAN else 170
    pygame.draw.rect(screen, M.PAPEL, (0, 584 + dy, W, 140))
    pygame.draw.rect(screen, M.TINTA, (0, 592 + dy, W, 140))
    h = d['historial']
    for i, (n, x, ancla) in enumerate(zip(d['nombres'], (24, W - 24), ('midleft', 'midright'))):
        M.texto(screen, n, (x, 614 + dy), 26, 'negrita', M.PAPEL, ancla, 300, 16)
        M.texto(screen, d['equipos'][i].nombre, (x, 640 + dy), 17, 'texto', M.GRIS_CLARO, ancla, 300, 13)
    M.texto(screen, d['frase'], (W // 2, 622 + dy), 23, 'negrita', M.PAPEL, 'center', 640, 15)
    ultimos = h['ultimos'][-5:]
    for i, u in enumerate(ultimos):
        q = pygame.Rect(W // 2 - len(ultimos) * 41 + i * 82, 646 + dy, 74, 40)
        pygame.draw.rect(screen, M.PAPEL, q)
        pygame.draw.rect(screen, LETRA[u['r']], (q.x, q.y, 24, q.height))
        M.texto(screen, u['r'], (q.x + 12, q.centery + 1), 18, 'negrita', M.PAPEL if u['r'] != 'E' else M.TINTA, 'center')
        M.texto(screen, f"{u['gf']}-{u['gc']}", (q.x + 49, q.centery + 1), 21, 'negrita', ancla='center')
