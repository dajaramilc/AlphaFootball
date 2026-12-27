# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA TANDA DE PENALES, JUGADA
En tu turno eliges quién patea y a qué lado; en el del rival, a dónde se tira tu portero. A la izquierda, el que patea de
perfil; a la derecha, el arco de frente; tras el tiro, abajo, los compañeros. Las reglas están en tanda.py y lo que rodea al
tiro (estadio, hinchadas, tensión y sonidos) en penales_ambiente.py.
Teclado: ← → lado · ↑ ↓ quién patea · Enter o Espacio tira · 1 2 3 izquierda, centro y derecha · A que se resuelva sola.

- abrir(estado, t, ...) · paso(...) atiende y dibuja: True al terminar.
"""
from __future__ import annotations

import logging
import math

import pygame

from alpha_football import sonidos, tanda as T
from alpha_football.ui import gol_animado as G, manga as M, marioneta, momentos_motor as MM, navegacion, penales_ambiente as A, penales_manga as PM, vineta_viva as VV, vinetas as V
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.gol_animado import _01, _acelera, _entre_poses, _frena, _mix, _rebote, _suave

logger = logging.getLogger(__name__)

W, H = M.ANCHO, M.ALTO
R_MARCADOR = pygame.Rect(20, 8, 1240, 100)
R_PATEA = pygame.Rect(20, 114, 384, 420)
R_ARCO = pygame.Rect(414, 114, 846, 420)
R_ABAJO = pygame.Rect(20, 544, 1240, 164)
R_SOLA = pygame.Rect(1010, 650, 236, 44)
R_CERRAR = pygame.Rect(768, 580, 340, 56)
R_PIE_FINAL = pygame.Rect(640, 650, 596, 36)                  # bajo «Continuar», dentro de la página del marcador
# el arco se pinta en un lienzo propio con el piso donde lo quiere gol_animado._red
ALTO_L, CX, Z = 660, 423, .6
VER = 660 - 420
MEDIO, ALTO = 520 * Z, 560 * Z
ZP = .43                                                    # el portero, a escala del arco
CORRE, PEGA, VUELO, SELLO = 640, 1080, 360, 1600           # 640: la zancada termina con el pie de apoyo plantado
MS_TIRO = 3200
CENTRO, PISO_P = 532, 197                                  # la cámara del que patea: a dónde mira y a qué altura le queda el piso
ANDA, PONE, LISTO = 1300, 1850, 2600                        # viene del centro, acomoda el balón y toma distancia
TARJA = 40                                                  # la franja de texto bajo los compañeros
CAE = {'gol': "¡GOL!", 'ataja': "¡ATAJADA!", 'palo': "¡AL PALO!", 'fuera': "¡AFUERA!"}
SIGNO = {'izq': -1, 'centro': 0, 'der': 1}


def abrir(estado: dict, t: dict, local, visitante, mio: str, reparto) -> dict:
    """`mio`: tu lado en el partido ('l' o 'v')."""
    amb = A.Ambiente(t, reparto, mio)
    amb.alistar()                                                   # lo pesado, antes del primer cuadro
    return {'t': t, 'fase': 'elige', 'desde': pygame.time.get_ticks(), 'lado': 1, 'equipos': (local, visitante), 'mio': mio, 'su': 'v' if mio == 'l' else 'l',
            'reparto': reparto, 'x': None, 'plan': None, 'amb': amb, 'peso': A.peso(t), 'oidos': set(), 'pedidos': set()}


def _zona(i: int) -> pygame.Rect:
    """Cada tercio del arco, en la pantalla."""
    ancho = 2 * MEDIO / 3
    return pygame.Rect(round(R_ARCO.x + CX - MEDIO + i * ancho), round(R_ARCO.y + G.PISO - ALTO - VER), round(ancho), round(ALTO))


def rect_lado(i: int) -> pygame.Rect:
    return pygame.Rect(R_ABAJO.x + 610 + i * 208, R_ABAJO.y + 34, 198, 58)


def rect_cobrador(i: int) -> pygame.Rect:
    return pygame.Rect(R_ABAJO.x + 14 + (i % 3) * 194, R_ABAJO.y + 58 + (i // 3) * 50, 186, 44)


# ════════════════════════════════════════════════════════════ las figuras
AGACHA = {**G.AGACHADO, 'to': 48, 'ca': 18, 'b1': 10, 'c1': 14, 'b2': 26, 'c2': 14, 'manos': ('abierta', 'abierta')}
HUNDIDO = A.HUNDIDO
# cómo queda cada uno según lo que pasó: dos poses que van y vienen
TRAS_PATEAR = {'gol': (G.ALZA_PUNO, G.BAJA_PUNO), 'ataja': (HUNDIDO, {**HUNDIDO, 'ca': 10}), 'palo': (POSES['lamento'], G.LAMENTO2),
               'fuera': (POSES['protesta'], {**POSES['protesta'], 'ca': 24, 'to': 12})}
TRAS_VOLAR = {'gol': (HUNDIDO, {**HUNDIDO, 'ca': 34}), 'ataja': (G.ALZA_PUNO, G.BAJA_PUNO), 'palo': (G.APUNTA, G.APUNTA2), 'fuera': (G.ABRE, G.ABRE2)}


def _pose_pateador(t: float, res: str) -> dict:
    a, b = TRAS_PATEAR[res]
    return VV._patea(t, CORRE, PEGA, a) if t < PEGA + 900 else VV._vaiven(a, b, t - PEGA - 900, 260 if res == 'gol' else 700)


def _x_pateador(t: float) -> float:
    return _mix(345, 560, _suave(t / PEGA)) + 40 * _frena((t - PEGA) / 500)


def _x_viene(t: float) -> float:
    """Del centro al punto penal y, ya con el balón puesto, unos pasos atrás sin darle la espalda al arco."""
    return _mix(-420, 610, MM._llega(t / ANDA)) if t < PONE else _mix(610, 345, _suave((t - PONE) / (LISTO - PONE)))


def _pose_viene(t: float, tension: float = 0) -> dict:
    quieto = MM.respira('pose', 0, 1 + tension)(t)
    if t >= LISTO:
        return quieto
    if t < ANDA:
        va, falta = MM.paso(_x_viene(t) + 420), _suave((ANDA - t) / 200)
        return VV.E.intermedia(AGACHA, va, falta) if falta < 1 else va
    if t < PONE:
        return AGACHA if t < PONE - 150 else VV.E.intermedia(AGACHA, MM.paso(0), _suave((t - PONE + 150) / 150))
    falta = _suave((LISTO - t) / 200)
    return VV.E.intermedia(quieto, MM.paso(_x_viene(t) - 610), falta)


def _amague(n: int, t: float) -> tuple:
    """(pose, cuánto se corre) del portero que quiere poner nervioso al que patea; cada tiro, una maña distinta."""
    if n % 4 == 1:                                                  # se hace grande y salta en la raya
        u = abs(math.sin(t / 260))
        return {**VV._vaiven(G.ABRE, G.ABRE2, t, 260), 'altura': 46 * u}, 20 * math.sin(t / 700)
    if n % 4 == 2:                                                  # se corre a un lado y deja el hueco servido
        return VV._vaiven(G.ESPERA, G.AGACHADO, t, 200), 92 * math.sin(t / 640)
    if n % 4 == 3:                                                  # señala a dónde se va a tirar (mentira)
        u = (t % 2800) / 2800
        return _entre_poses([(0, G.ESPERA, _suave), (.18, POSES['senala'], _frena), (.55, POSES['senala'], _suave), (.72, G.AGACHADO, _suave), (1, G.ESPERA, _suave)], u), 24 * math.sin(t / 500)
    return VV._vaiven(G.ESPERA, G.AGACHADO, t, 300), 34 * math.sin(t / 380)


def _pose_portero(t: float, vuela: str, res: str) -> dict:
    """Se mueve sobre la raya y, cuando le pegan, se tira. Después, lo que siente."""
    if t < PEGA:
        return VV._vaiven(G.ESPERA, G.AGACHADO, t, 300)
    a, b = TRAS_VOLAR[res]
    if t > SELLO + 1100:
        return VV._vaiven(a, b, t - SELLO - 1100, 300 if res == 'ataja' else 620)
    if vuela == 'centro':
        return _entre_poses([(PEGA, G.AGACHADO, _suave), (PEGA + 230, G.ABRE, _frena), (SELLO, G.ABRE2, _suave), (SELLO + 500, a, _suave)], t)
    return _entre_poses([(PEGA, G.AGACHADO, _suave), (PEGA + 150, G.PALOMITA0, _suave), (PEGA + VUELO, G.PALOMITA, _frena), (SELLO + 60, POSES['caido'], _acelera),
                         (SELLO + 500, POSES['caido'], _suave), (SELLO + 1100, a, _suave)], t)


def _sitio_portero(t: float, vuela: str) -> float:
    d = SIGNO[vuela]
    u = _frena((t - PEGA - 60) / (VUELO + 60)) if t > PEGA else 0
    paso = 26 * math.sin(t / 380) if t < PEGA else 0
    return CX + paso * (1 - u) + d * 150 * u


def _destino(x: dict, portero) -> tuple:
    """Dónde termina el balón, en el lienzo del arco."""
    d, alto = SIGNO[x['lado']], (len(x['jugador'].apellido if x['jugador'] else '') + x['ronda']) % 3
    if x['res'] == 'fuera':
        return (CX + d * (MEDIO + 84), G.PISO - 150) if d else (CX + 30, G.PISO - ALTO - 90)
    if x['res'] == 'palo':
        return (CX + d * MEDIO, G.PISO - 190) if d else (CX - 20, G.PISO - ALTO)
    if x['res'] == 'ataja' and portero is not None:
        t = PEGA + VUELO
        gx = _sitio_portero(t, x['vuela'])
        h = marioneta.de(portero, d < 0).huesos(_pose_portero(t, x['vuela'], 'ataja'), gx, G.PISO, ZP)
        return h['mano2'] if d else h['cara']
    y = G.PISO - (62, 150, 262)[alto]
    return (CX + d * (MEDIO - 74), y) if d else (CX + 14, G.PISO - (200, 236, 262)[alto])


def _duelo(d: dict, j, mio: bool) -> tuple:
    """(el que patea, el portero que le toca), a color."""
    p = d['t']['porteros'][1 if mio else 0]
    return d['amb'].persona(j, mio), d['amb'].persona(p, not mio, True)


def _personas(d: dict) -> tuple:
    """(el que patea, el portero que está en el arco, si el tiro es tuyo)."""
    t, x = d['t'], d['x'] if d['fase'] != 'elige' else None
    mio = x['mio'] if x else T.turno_mio(t)
    return *_duelo(d, x['jugador'] if x else T.cobrador(t), mio), mio


def _alistar(d: dict, pateador, portero) -> None:
    """Pinta de una vez todas las piezas que van a hacer falta con estos dos."""
    clave = ('penal', pateador.clave if pateador else None, portero.clave if portero else None)
    if clave in d['pedidos']:                                       # una sola vez: el ensayo le quita tiempo a la pantalla
        return
    d['pedidos'].add(clave)

    def actuar(c, t):
        c.muneco(pateador, _pose_viene(t), 0)
        for res in CAE:
            c.muneco(pateador, _pose_pateador(t, res), 0)
            for vuela in T.LADOS:
                c.muneco(portero, _pose_portero(t, vuela, res), 0, espejo=vuela == 'izq')
        for n in range(4):
            c.muneco(portero, _amague(n, t)[0], 0)
    VV.alistar(clave, actuar, MS_TIRO)


def _adelantar(d: dict) -> None:
    """Mientras se ve este tiro, el hilo va pintando a los del siguiente (o a los del final)."""
    t = d['t']
    if T.terminada(t):
        if 'llegan' not in d:
            d['llegan'] = None
            _alistar_final(d)
    else:
        mio = T.turno_mio(t)
        _alistar(d, *_duelo(d, T.cobrador(t), mio))


def _suena(d: dict, ms: float) -> None:
    amb, x, tension = d['amb'], d['x'] if d['fase'] == 'tiro' else None, d['peso'][0]
    if not amb.lista:
        return
    callados = ms < SELLO if x else ms > LISTO and tension >= 1
    sonidos.ambiente('murmullo', .08 if callados else .22)
    if tension >= .5 and (ms > LISTO if not x else ms < PEGA):
        n = A.latido(ms, tension)[1]
        A.suena(d, f'latido {n}', 'latido', .4 + .5 * tension)
    if not x:
        return
    A.suena(d, 'silbato', 'silbato', .5)
    if PEGA <= ms < SELLO:
        A.suena(d, 'golpe', 'patada', .9)
    if x['res'] == 'palo' and PEGA + VUELO <= ms < SELLO + 200:
        A.suena(d, 'palo', 'palo', .9)
    if ms >= SELLO and x['res'] != 'gol':                           # nadie grita gol, pero la tribuna ruge
        A.suena(d, 'ruge', 'aplauso', .8)


# ════════════════════════════════════════════════════════════ dibujo
_lienzo: dict = {'s': None}


def _contento(x) -> bool:
    """Quién celebra ese tiro: True tu gente, False la del rival."""
    return (x['res'] == 'gol') is x['mio']


def _arco(screen, d: dict, portero, ms: float) -> None:
    if _lienzo['s'] is None:
        _lienzo['s'] = pygame.Surface((R_ARCO.width, ALTO_L)).convert()
    s, x, amb, aire = _lienzo['s'], d['x'] if d['fase'] == 'tiro' else None, d['amb'], pygame.time.get_ticks()
    tension, quieto = d['peso'][0], M.LECTURA['quieto']
    paso_ya = x is not None and ms >= SELLO - 100
    contento = _contento(x) if paso_ya else None
    s.blit(amb.estadio((R_ARCO.width, ALTO_L), 'arco'), (0, 0))
    c = amb.toma(s, aire)
    amb.focos(c, R_ARCO.width, VER + 4)
    amb.tribuna(s, aire, G.PISO - 24, contento, ms - SELLO + 100, tension if ms > 500 or x else 0)
    amb.bengalas(c, R_ARCO.width, G.PISO - 170, contento)
    amb.vallas(s, G.PISO - 26)
    if not quieto:
        c.flashes(9 if paso_ya or tension >= .7 else 4, VER + 20, G.PISO - 180, 420 if paso_ya else 1100, 0, R_ARCO.width, 44)
    v = (ms - PEGA) / VUELO if x else -1
    fin = _destino(x, portero) if x else (CX, G.PISO - 100)
    llego = max(0.0, ms - PEGA - VUELO) if x else 0.0
    infla = 1.1 * math.exp(-llego / 330) * math.cos(llego / 150) + .2 if x and x['res'] == 'gol' and v >= 1 else 0
    G._red(s, CX, Z, fin, infla, (206, 214, 240))
    vuela = x['vuela'] if x else 'centro'
    if portero is not None:
        if x:
            gx, pose = _sitio_portero(ms, vuela), _pose_portero(ms, vuela, x['res'])
        else:
            pose, corre = _amague(len(d['t']['tiros']), ms)
            gx = CX + corre
        if not x:
            d['venia'] = (gx, pose)
        elif ms < 220 and d.get('venia'):                         # sigue desde donde estaba cuando elegiste
            u = _suave(ms / 220)
            gx, pose = _mix(d['venia'][0], gx, u), VV.E.intermedia(d['venia'][1], pose, u)
        pygame.draw.ellipse(s, (52, 104, 68), (gx - 60, G.PISO - 8, 120, 16))
        marioneta.de(portero, vuela == 'izq').dibujar(s, pose, gx, G.PISO, ZP)
    if x and v > 0:
        _vuelo_balon(s, x, fin, v, llego, ms)
    if contento is not None:
        colores = (amb.color[contento], M.PAPEL, A.ORO, amb.color[contento])
        c.t = ms
        c.canon(SELLO - 60, 10 if contento else R_ARCO.width - 10, G.PISO - 60, 1 if contento else -1, 60, .8, colores)
    else:
        c.confeti(-9000, 26, (M.PAPEL, amb.color[True], amb.color[False]))
    _mostrar_arco(screen, s, x, ms, tension)
    if d.get('lluvia'):
        G.lluvia(screen, R_ARCO, aire, 50, R_ARCO.bottom - 40)
    late = 0 if quieto else A.latido(ms, tension)[0]
    cierra = (tension * .75 + .18 * late) * (1 - _suave((ms - PEGA - VUELO) / 200) if x else _suave(ms / 700))
    amb.vineta(screen, R_ARCO, cierra, (255, 236, 240) if tension >= 1 else (255, 255, 255))
    if d['fase'] == 'elige':
        _zonas(screen, d)
    if d['peso'][1] and not paso_ya:
        _cartel(screen, d, ms, late)
    pygame.draw.rect(screen, M.TINTA, R_ARCO, M.BORDE)


def _vuelo_balon(s, x: dict, fin: tuple, v: float, llego: float, ms: float) -> None:
    u = _01(v)

    def donde(u):
        return _mix(CX, fin[0], _frena(u)), _mix(ALTO_L + 30, fin[1], u) - 70 * math.sin(u * math.pi) * (1 if x['lado'] != 'centro' else .4), _mix(40, 14, _frena(u))
    bx, by, r = donde(u)
    if v < 1:                                                       # la estela
        for i in range(4, 0, -1):
            px, py, pr = donde(max(0, u - i * .06))
            pygame.draw.circle(s, _tono(M.PAPEL, A.ORO, i / 4), (px, py), pr * (1 - i * .17))
    else:
        q = llego / 1000
        if x['res'] == 'gol':
            by = min(G.PISO - 14, by + 900 * q * q)
        elif x['res'] == 'fuera':
            r = max(4, 14 - 16 * q)
            bx, by = bx + SIGNO[x['lado']] * 120 * q, by - 60 * q
        else:                                                       # el palo o las manos la devuelven
            lado = -SIGNO[x['lado']] or 1
            bx, by, r = bx + lado * 260 * q, min(G.PISO + 40, by - 200 * q + 620 * q * q), 14 + 14 * min(1.0, q)
    G._balon(s, bx, by, r, ms * .6)
    if v >= 1 and llego < 300:
        k = _rebote(llego / 170) * (1 - _acelera(llego / 300))
        G._estrella(s, *fin, 150 * k, A.ORO if x['res'] in ('gol', 'palo') else M.PAPEL, 13, .1, 5)
        G._estrella(s, *fin, 84 * k, M.PAPEL, 11, .4)


def _tono(a: tuple, b: tuple, u: float) -> tuple:
    return tuple(round(_mix(p, q, u)) for p, q in zip(a, b))


def _mostrar_arco(screen, s, x, ms: float, tension: float) -> None:
    """El lienzo en su viñeta: en el tiro que define la cámara se acerca, y con el palo tiembla."""
    k = 1 + .13 * _suave(ms / PEGA) * (1 - _suave((ms - SELLO + 200) / 300)) if x and tension >= 1 else 1
    tiembla = 0
    if x and x['res'] in ('palo', 'gol') and not M.LECTURA['quieto']:
        q = ms - PEGA - VUELO
        tiembla = round(12 * math.exp(-q / 110) * abs(math.sin(q / 22))) if 0 <= q < 500 else 0
    if k <= 1.004:
        screen.blit(s, R_ARCO, (0, VER - tiembla, *R_ARCO.size))
        return
    w, h = round(R_ARCO.width / k), round(R_ARCO.height / k)
    parte = pygame.Rect((R_ARCO.width - w) // 2, ALTO_L - h - tiembla, w, h)
    screen.blit(pygame.transform.smoothscale(s.subsurface(parte), R_ARCO.size), R_ARCO)


def _zonas(screen, d: dict) -> None:
    for i in range(3):
        z = _zona(i)
        if i == d['lado']:
            screen.blit(M.capa(('zona', z.size), lambda: _velo(z.size)), z)
            pygame.draw.rect(screen, M.TINTA, z.inflate(4, 4), 9)
            pygame.draw.rect(screen, A.ORO, z, 5)
            if i != 1:
                q = pygame.Rect(z.centerx - 34, z.y + 18, 68, 60)
                M.signo(screen, '←→'[i // 2], q.move(3, 3), M.TINTA)
                M.signo(screen, '←→'[i // 2], q, A.ORO)
        else:
            pygame.draw.rect(screen, (214, 220, 240), z, 2)


def _velo(tam: tuple) -> pygame.Surface:
    s = pygame.Surface(tam, pygame.SRCALPHA)
    s.fill((*A.ORO, 46))
    return s


def _cartel(screen, d: dict, ms: float, late: float) -> None:
    """Lo que se juega en este tiro, sobre el arco."""
    _p, aviso, bueno = d['peso']
    baja = _rebote(ms / 380) if d['fase'] == 'elige' else 1
    r = pygame.Rect(R_ARCO.centerx - 270, round(R_ARCO.y + 8 - 60 * (1 - baja)), 540, 48)
    screen.set_clip(R_ARCO)
    M.poligono(screen, [(r.x, r.y), (r.right + 14, r.y), (r.right, r.bottom), (r.x - 14, r.bottom)], A.ORO if late > .4 else M.PAPEL)
    M.poligono(screen, [(r.x + 5, r.y + 4), (r.right + 7, r.y + 4), (r.right - 5, r.bottom - 4), (r.x - 7, r.bottom - 4)], M.ROJO if bueno else M.TINTA)
    M.texto(screen, aviso, (r.centerx, r.centery + 2), 38, 'titulo', M.PAPEL, 'center', 500, 24)
    screen.set_clip(None)


def _camara(d: dict, ms: float) -> tuple:
    """Sigue al que viene del centro; cuanto más pesa el tiro, más cerca."""
    tension, tiro = d['peso'][0], d['fase'] == 'tiro'
    cerca = (.04 * tension if tension < 1 else .34) * (1 - _suave(ms / 420) if tiro else _suave((ms - LISTO + 500) / 1100))
    late = 0 if M.LECTURA['quieto'] or (tiro and ms > PEGA) else A.latido(ms, tension)[0]
    lejos = .1 * _suave((ms - PEGA) / 400) if tiro else 0             # para que quepan los brazos en alto
    z = .5 * (1 + cerca - lejos + .012 * tension * late)
    x = CENTRO if tiro else _mix(-330, CENTRO, _suave(ms / 1250))
    baja = max(0, z - .52) * 680                                      # al acercarse sale el piso, nunca la cabeza
    return _mix(x, 345, _01(cerca * 3)), VV.SUELO - (PISO_P + baja) / z, z


def _pateador(screen, d: dict, p, ms: float) -> None:
    antes, amb, tension = screen.get_clip(), d['amb'], d['peso'][0]
    screen.set_clip(R_PATEA)
    cam = _camara(d, ms)
    c = VV.Cuadro(screen, R_PATEA, cam)
    tiro = d['fase'] == 'tiro'
    fondo = amb.estadio((1000, 420), 'pateador')
    corre = (cam[0] - CENTRO) * .125
    screen.blit(fondo, R_PATEA, (round(308 + corre), 0, *R_PATEA.size))
    if not tiro and ms < 1250:                                      # sale del abrazo de los suyos
        mio = T.turno_mio(d['t'])
        amb.companeros(screen, mio, R_PATEA.centerx + (-830 - cam[0]) * .3, R_PATEA.y + 330, pygame.time.get_ticks(), lambda i: 'espera', T.cobrador(d['t']))
    if tiro and ms < PEGA + 300:
        c.rapidas(ms, .8, M.PAPEL)
    x = _x_pateador(ms) if tiro else _x_viene(ms)
    px, py = c.m(x, VV.SUELO)
    pygame.draw.ellipse(screen, (52, 104, 68), (px - 62, py - 5, 124, 14))
    if tiro and PEGA - 60 < ms < PEGA + 240:
        c.golpe(690, 650, ms - PEGA + 60, 210, A.ORO)
    if tiro:
        quieto = VV._vaiven(POSES['pose'], POSES['parado'], ms, 1200)
        pose = VV.E.intermedia(quieto, _pose_pateador(ms, d['x']['res']), _suave(ms / 200))
        alza = d['x']['res'] == 'gol' and ms > PEGA + 900
        c.muneco(p, pose, x, 26 * abs(math.sin((ms - PEGA - 900) / 170)) if alza else 0)
    else:
        pose = _pose_viene(ms, tension)
        c.muneco(p, pose, x)
    _balon_pateador(c, p, pose, x, ms, tiro)
    if tension >= .7 and (ms > LISTO if not tiro else ms < CORRE):
        c.gotas(x + 20, 190, pygame.time.get_ticks(), 3)
    amb.vineta(screen, R_PATEA, tension * .6 * (1 - _suave((ms - PEGA) / 300) if tiro else 1))
    if tiro and d.get('corte') and ms < 160:                       # se le cortó la caminada
        screen.fill(_tono(M.PAPEL, M.TINTA, ms / 160), R_PATEA, special_flags=pygame.BLEND_RGB_ADD)
    _letrero_pateador(screen, d)
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, R_PATEA, M.BORDE)


def _balon_pateador(c, p, pose: dict, x: float, ms: float, tiro: bool) -> None:
    """En la mano mientras camina, en el piso cuando lo acomoda y, si ya pateó, saliendo de la viñeta."""
    if tiro:
        if ms < PEGA:
            c.balon(690, 655)
        elif ms < PEGA + 300:
            c.balon(690 + (ms - PEGA) * 3.2, 655 - (ms - PEGA) * .9, ms)
        return
    if ms >= ANDA + 250 or p is None:
        c.balon(690, 655)
        return
    mx, my = c.parte(p, pose, 'mano2', x)
    u = _suave((ms - ANDA + 100) / 350)
    c.balon(_mix(mx + 14, 690, u), _mix(my + 26, 655, u))


def _letrero_pateador(screen, d: dict) -> None:
    """Quién patea, con el color de su equipo."""
    x = d['x'] if d['fase'] == 'tiro' else None
    mio, j = (x['mio'], x['jugador']) if x else (T.turno_mio(d['t']), T.cobrador(d['t']))
    r = pygame.Rect(R_PATEA.x, R_PATEA.y, R_PATEA.width, 40)
    pygame.draw.rect(screen, M.TINTA, r)
    pygame.draw.rect(screen, d['amb'].color[mio], (r.x, r.y, 10, r.height))
    M.texto(screen, f"Patea {getattr(j, 'apellido', None) or 'el rival'}", (r.x + 22, r.centery + 1), 24, 'negrita', M.PAPEL, 'midleft', r.width - 36, 16)


def _marcador(screen, d: dict) -> None:
    r, t, amb = R_MARCADOR, d['t'], d['amb']
    tuyos, suyos = T.marcador(t)
    tapado = d['fase'] == 'tiro' and d.get('ms', 0) < SELLO                        # todavía no se sabe
    if tapado and d['x']['res'] == 'gol':
        tuyos, suyos = tuyos - d['x']['mio'], suyos - (not d['x']['mio'])
    n = max(T.RONDAS, T.ronda(t) if not T.terminada(t) else max(x['ronda'] for x in t['tiros']))
    desde = max(0, n - T.RONDAS)
    turno = d['x']['mio'] if d['fase'] == 'tiro' else T.turno_mio(t)
    screen.blit(M.capa(('marcador penales', amb.color[True], amb.color[False]), lambda: _base_marcador(amb)), r)
    for s, mio, goles in ((-1, True, tuyos), (1, False, suyos)):
        eq = d['equipos'][0 if (d['mio'] if mio else d['su']) == 'l' else 1]
        ancla = 'midleft' if s < 0 else 'midright'
        x = r.x + 16 if s < 0 else r.right - 16
        M.insignia(screen, eq, (x - s * 38, r.centery), 74)
        M.texto(screen, eq.nombre, (x - s * 104, r.y + 27), 28, 'negrita', M.PAPEL, ancla, 340, 16)
        M.texto(screen, goles, (r.centerx + s * 64, r.centery + 6), 104, 'titulo', M.PAPEL, 'center')
        tiros = [x_ for x_ in t['tiros'] if x_['mio'] is mio]
        hechos = len(tiros) - (tapado and turno is mio)
        for i in range(T.RONDAS):
            _circulo(screen, (x - s * (122 + i * 44), r.y + 70), tiros[desde + i]['res'] if desde + i < hechos else '', turno is mio and desde + i == hechos and (tapado or d['fase'] == 'elige'))
        if turno is mio:                                            # la flecha de a quién le toca
            q = pygame.Rect(0, 0, 26, 30)
            q.center = (r.centerx + s * 128, r.centery + round(3 * math.sin(pygame.time.get_ticks() / 180)))
            M.signo(screen, '◀' if s < 0 else '▶', q, A.ORO)
    M.texto(screen, "-", (r.centerx, r.centery + 2), 60, 'titulo', M.PAPEL, 'center')


def _base_marcador(amb) -> pygame.Surface:
    s = pygame.Surface(R_MARCADOR.size)
    w, h = s.get_size()
    s.fill(M.TINTA)
    for mio, color in amb.color.items():
        q = [(0, 0), (106, 0), (84, h), (0, h)]
        M.poligono(s, q if mio else [(w - 1 - a, b) for a, b in q], color)
    return s.convert()


def _circulo(screen, centro: tuple, res: str, toca: bool) -> None:
    """Un tiro de la tanda: blanco con visto si entró, rojo con equis si no; con aro dorado, el que viene."""
    cx, cy = centro
    if res:
        gol = res == 'gol'
        pygame.draw.circle(screen, M.PAPEL, centro, 17)
        pygame.draw.circle(screen, M.PAPEL if gol else M.ROJO, centro, 15)
        M.signo(screen, '✓' if gol else '✗', pygame.Rect(cx - 9, cy - 9, 18, 18), M.TINTA if gol else M.PAPEL)
    elif toca:
        r = 15 + round(1.6 * math.sin(pygame.time.get_ticks() / 180))
        pygame.draw.circle(screen, A.ORO, centro, r, 4)
        pygame.draw.circle(screen, A.ORO, centro, 5)
    else:
        pygame.draw.circle(screen, (120, 122, 134), centro, 15, 2)


def _abajo(screen, d: dict, mio: bool, mouse_pos) -> None:
    r, t = R_ABAJO, d['t']
    M.vineta(screen, r)
    j = T.cobrador(t)
    ronda = "Muerte súbita" if T.ronda(t) > T.RONDAS else f"Ronda {T.ronda(t)} de {T.RONDAS}"
    if mio:
        M.texto(screen, f"{ronda}. ¿Quién patea?", (r.x + 16, r.y + 30), 24, 'negrita', ancla='midleft')
        for i, q in enumerate(T.disponibles(t)[:6]):
            z = rect_cobrador(i)
            M.boton(screen, z, f"{getattr(q, 'apellido', '?')}  {getattr(q, 'penales', 0)}", z.collidepoint(mouse_pos), marcado=q is j, px=18)
    else:
        M.texto(screen, f"{ronda}. Patea {getattr(j, 'nombre_completo', None) or getattr(j, 'apellido', 'el rival')}", (r.x + 16, r.y + 30), 24, 'negrita', ancla='midleft', ancho=580, minimo=16)
        fuerte = T.NOMBRE_LADO[T.lado_fuerte(j)]
        M.parrafo(screen, f"Penales {getattr(j, 'penales', 0)}. Tu segundo entrenador lo tiene visto: casi siempre la busca {'al' if fuerte == 'centro' else 'a la'} {fuerte}.",
                  (r.x + 16, r.y + 56, 570, 80), 19, 'texto')
    M.texto(screen, "¿A dónde la mandas?" if mio else "¿A dónde se tira tu portero?", (rect_lado(0).x, r.y + 18), 19, 'negrita', M.GRIS, 'midleft')
    for i, l in enumerate(T.LADOS):
        z = rect_lado(i)
        M.boton(screen, z, T.NOMBRE_LADO[l].capitalize(), z.collidepoint(mouse_pos), marcado=i == d['lado'], px=23)
    M.texto(screen, "← → lado · ↑ ↓ quién · Enter tira" if mio else "← → lado · Enter se tira", (rect_lado(0).x, R_SOLA.centery), 16, 'texto', M.GRIS, 'midleft', 380)
    M.boton(screen, R_SOLA, "Que se resuelva sola", R_SOLA.collidepoint(mouse_pos), px=18)


def _relato(screen, d: dict, ms: float) -> None:
    """Debajo, los compañeros de los dos y qué pasó; sobre el arco, el sello."""
    x, amb, aire, tension = d['x'], d['amb'], pygame.time.get_ticks(), d['peso'][0]
    r = R_ABAJO
    screen.set_clip(r)
    screen.blit(amb.estadio(r.size, 'fila'), r)
    for mio, x0 in ((True, r.x + 200), (False, r.right - 388)):
        amb.companeros(screen, mio, x0, r.y + 156, aire, lambda i, mio=mio: amb.animo(mio, x, ms, SELLO, tension, i), x['jugador'])
    amb.vineta(screen, r, tension * .6 if ms < SELLO else 0)
    pygame.draw.rect(screen, M.TINTA, (r.x, r.bottom - TARJA, r.width, TARJA))
    screen.set_clip(None)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    quien, centro = getattr(x['jugador'], 'apellido', 'El cobrador'), (r.centerx, r.bottom - TARJA // 2)
    if ms < SELLO:
        M.texto(screen, f"{quien} toma carrera…", (centro[0], centro[1] + 2), 34, 'titulo', M.PAPEL, 'center', 1100)
        return
    lado = {'izq': "a la izquierda", 'centro': "al centro", 'der': "a la derecha"}
    acerto = x['lado'] == x['vuela']
    frase = {'gol': f"{quien} la mandó {lado[x['lado']]}" + (". El portero adivinó y ni así." if acerto else f". El portero se tiró {lado[x['vuela']]}."),
             'ataja': f"El portero adivinó: {lado[x['lado']]} y con las dos manos.", 'palo': f"{quien} le pegó al fierro. Todavía está sonando.",
             'fuera': f"{quien} la mandó a la tribuna. Alguien se lleva balón gratis."}[x['res']]
    M.texto(screen, frase, centro, 28, 'negrita', M.PAPEL, 'center', 1180, 18)
    bueno = _contento(x)
    s = M.capa(('sello penal', x['res'], bueno), lambda: _sello(CAE[x['res']], M.ROJO if bueno else M.TINTA))
    k = _mix(1.9, .74 if x['vuela'] != 'centro' else .62, _acelera(_01((ms - SELLO) / 200)))
    corre = {'izq': 190, 'der': -190}.get(x['vuela'], -250)           # al otro lado del portero: no le tapa la cara
    q = pygame.transform.rotozoom(s, 5, k)
    screen.set_clip(R_ARCO)
    screen.blit(q, q.get_rect(center=(R_ARCO.centerx + corre, R_ARCO.y + 96)))
    screen.set_clip(None)


def _sello(t: str, color) -> pygame.Surface:
    w, h = M.fuente(110, 'titulo').size(t)
    s = pygame.Surface((w + 70, h + 18), pygame.SRCALPHA)
    M.poligono(s, [(20, 0), (s.get_width(), 0), (s.get_width() - 20, s.get_height()), (0, s.get_height())], M.PAPEL)
    M.poligono(s, [(25, 6), (s.get_width() - 8, 6), (s.get_width() - 25, s.get_height() - 6), (8, s.get_height() - 6)], color)
    M.texto(s, t, (s.get_width() // 2, s.get_height() // 2 + 5), 110, 'titulo', M.PAPEL, 'center')
    return s


CORRE_ZF = .62                                              # la cámara del final
SITIOS = ((-330, -700), (160, 1500), (-170, -900), (290, 1300))         # dónde se para cada compañero y desde dónde llega


def _elenco(d: dict) -> dict:
    """Quiénes salen en el final: el héroe (o el que quedó tirado) y los suyos."""
    if 'elenco' not in d:
        t, amb = d['t'], d['amb']
        gane, ult = T.gane(t), t['tiros'][-1]
        propios = [x for x in t['tiros'] if x['mio']]
        portero = gane and not ult['mio'] and ult['res'] == 'ataja'
        metio = [x for x in propios if (x['res'] == 'gol') is gane] or propios
        heroe = t['porteros'][0] if portero else metio[-1]['jugador'] if metio else None
        otros = [j for j in amb.gente[True] if j is not heroe][:len(SITIOS)]
        d['elenco'] = {'gane': gane, 'portero': portero, 'heroe': amb.persona(heroe, True, True if portero else None), 'otros': [amb.persona(j, True) for j in otros],
                       'nombre': getattr(heroe, 'apellido', '')}
    return d['elenco']


def _figuras_final(e: dict, desde: float) -> list:
    """[(persona, pose(t), x(t), espejo)] de atrás hacia adelante; los compañeros arrancan en `desde`."""
    r = []
    for i, p in enumerate(e['otros']):
        x1, x0 = SITIOS[i]
        if not e['gane'] and x1 > 0:                                # ese lado es de los que sí celebran
            continue
        if e['gane']:
            pose, x = MM.anda(desde, desde + 900 + i * 130, x0, x1, MM.fiesta(i, 90), True)
        else:
            triste = VV._vaiven
            a, b = ((POSES['abatido'], POSES['parado']), (POSES['lamento'], G.LAMENTO2), (POSES['abatido'], POSES['pose']), (HUNDIDO, POSES['rodillas']))[i % 4]
            pose, x = MM.anda(desde, desde + 1900 + i * 200, x0, x1, lambda t, a=a, b=b: triste(a, b, t, 1300))
        r.append((p, pose, x, x0 > x1))
    if e['gane']:
        abre = lambda t: VV._vaiven(G.ABRE, G.ABRE2, t, 300)  # noqa: E731
        r.append((e['heroe'], MM.cambia(desde + 900, abre, MM.fiesta(5, 130)), lambda t: 0, False))
    else:
        r.append((e['heroe'], lambda t: VV._vaiven(HUNDIDO, {**HUNDIDO, 'ca': 36}, t, 1100), lambda t: 0, False))
    return r


def _alistar_final(d: dict) -> bool:
    e, amb = _elenco(d), d['amb']

    def actuar(c, t):
        _telon_final(amb, e['gane'])
        for p, pose, _x, espejo in _figuras_final(e, 0):
            c.muneco(p, pose(t), 0, espejo=espejo)
    return VV.alistar(('final de penales', id(d['t']), e['gane']), actuar, 5200)


def _telon_final(amb, gane: bool) -> pygame.Surface:
    return M.capa(('final de penales', gane, amb.talla, amb.color[True], amb.color[False]), lambda: _fondo_final(amb, gane))


def _fondo_final(amb, gane: bool) -> pygame.Surface:
    """El estadio en la mitad izquierda; a la derecha, la página del marcador."""
    s = pygame.Surface((W, H))
    colores = (amb.color[True], amb.color[True] if gane else amb.color[False])
    img = A.C.fondo(A.fondos.de_talla('bengalas', amb.talla), 'fiesta' if gane else 'noche', colores)
    s.blit(pygame.transform.smoothscale(img, (1152, 720)), (-260, 0))
    if not gane:
        s.fill((150, 156, 190), special_flags=pygame.BLEND_RGB_MULT)
    return s.convert()


def _pagina_final(gane: bool) -> pygame.Surface:
    """El lado del marcador, con sus rayos; transparente donde se ve el estadio."""
    s = pygame.Surface((W - 540, H))
    s.fill(M.ROJO if gane else M.TINTA)
    G._rayos(s, 350, 330, (150, 20, 26) if gane else (40, 40, 40), 30, 300, 0, 1.0)
    M.poligono(s, [(0, 0), (84, 0), (14, H), (0, H)], (1, 2, 3))
    s.set_colorkey((1, 2, 3))
    M.poligono(s, [(74, 0), (90, 0), (20, H), (4, H)], M.PAPEL)
    return s.convert()


def _final(screen, d: dict, ms: float, mouse_pos) -> None:
    gane, (a, b), amb, e = T.gane(d['t']), T.marcador(d['t']), d['amb'], _elenco(d)
    if d.get('llegan') is None and (_alistar_final(d) or ms > 1500):
        d['llegan'] = ms
    desde = d['llegan'] if d.get('llegan') is not None else 9e9
    screen.blit(_telon_final(amb, gane), (0, 0))
    c = amb.toma(screen, ms)
    amb.focos(c, 700, 0)
    if gane:
        c.humo(60, 560, amb.color[True], -5000, 6, 420, 90)
        c.humo(560, 560, amb.color[True], -5000, 6, 420, 90)
        if not M.LECTURA['quieto']:
            c.flashes(7, 60, 380, 420, 0, 620, 60)
    else:                                                           # al fondo, los otros sí celebran
        amb.companeros(screen, False, 392, 520, ms, lambda i: 'salta', separa=42)
    c.cx, c.cy, c.z = (W / 2 - 300) / CORRE_ZF, VV.SUELO - (672 - H / 2) / CORRE_ZF, CORRE_ZF
    for p, pose, x, espejo in _figuras_final(e, desde):
        if p is e['heroe'] or ms >= desde:
            c.actor(p, pose, x, 0 if p is e['heroe'] else 22, espejo)
    if gane:
        c.cx, c.z = W / 2, 1.0
        c.canon(80, 0, 700, 1, 60)
        c.confeti(0, 90)
    pagina = M.capa(('página final penales', gane), lambda: _pagina_final(gane))
    entra = _frena(ms / 320) if d['animada'] else 1
    screen.blit(pagina, (round(_mix(W, 540, entra)), 0))
    if entra < 1:
        return
    letra = M.PAPEL
    M.texto(screen, "¡GANASTE LA TANDA!" if gane else "SE ACABÓ", (938, 170), 92, 'titulo', letra, 'center', 580, 50)
    M.texto(screen, f"{a} - {b}", (938, 340), 210, 'titulo', letra, 'center')
    M.texto(screen, _quien_fue(e), (938, 462), 28, 'negrita', A.ORO if gane else M.GRIS_CLARO, 'center', 580, 16)
    M.texto(screen, "Los penales no son lotería. Hoy sí se notó quién mandó." if gane else "Dicen que los penales son lotería. Tú no compraste boleto.",
            (938, 512), 23, 'negrita', letra, 'center', 580, 15)
    M.boton(screen, R_CERRAR, "Continuar", R_CERRAR.collidepoint(mouse_pos), px=26)


def _quien_fue(e: dict) -> str:
    if not e['nombre']:
        return ""
    if e['portero']:
        return f"{e['nombre']} atajó el último. Que alguien le haga una estatua."
    return f"{e['nombre']} metió el suyo y hoy no paga la cena." if e['gane'] else f"A {e['nombre']} hoy no le pidan que hable."


# ════════════════════════════════════════════════════════════ el turno
def _lo_manga(screen, d: dict, pateador, portero, ms: float, real: float) -> None:
    """Las miradas mientras corre, y con el golpe las líneas y el «¡PUM!»."""
    x, amb, define = d['x'], d['amb'], d['peso'][0] >= 1
    PM.miradas(screen, R_ARCO, ms, PEGA - 130, define, pateador, portero, (amb.color[x['mio']], amb.color[not x['mio']]))
    if ms >= PEGA:
        fin = _destino(x, portero)
        bajo = 64 if d['peso'][1] else 0                            # el cartel de arriba no se raya
        PM.lineas(screen, pygame.Rect(R_ARCO.x, R_ARCO.y + bajo, R_ARCO.width, R_ARCO.height - bajo), (R_ARCO.x + fin[0], R_ARCO.y + fin[1] - VER), real - PEGA, VUELO + 160, define)
        PM.pum(screen, R_PATEA, (R_PATEA.right - 122, R_PATEA.bottom - 92), real - PEGA, define, A.ORO)
    for r in (R_ARCO, R_PATEA):
        pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _tirar(d: dict) -> None:
    t, lado = d['t'], T.LADOS[d['lado']]
    d['peso'], d['corte'] = A.peso(t), pygame.time.get_ticks() - d['desde'] < LISTO
    d['x'] = T.patear(t, lado) if T.turno_mio(t) else T.atajar(t, lado)
    d['fase'], d['desde'], d['sono'], d['oidos'] = 'tiro', pygame.time.get_ticks(), False, set()


def _despues(d: dict, animada: bool) -> None:
    """Se acabó un tiro: el que sigue, la página del gol que define o el final."""
    t, x, ahora = d['t'], d['x'], pygame.time.get_ticks()
    d['desde'], d['lado'] = ahora, 1
    if not T.terminada(t):
        d.update(fase='elige', peso=A.peso(t), oidos=set())
        return
    d['fase'] = 'fin'
    if x['res'] != 'gol' or not animada or x['jugador'] is None:
        return
    try:
        lado = d['mio'] if x['mio'] else d['su']
        a, b = T.marcador(t)
        antes = (a - 1, b) if x['mio'] else (a, b - 1)
        antes = antes if d['mio'] == 'l' else antes[::-1]
        p = G.plan({'tipo': 'gol', 'minuto': 0, 'penal': True, 'en_tanda': True, 'detalle': "panenka" if x['lado'] == 'centro' else "", 'jugador': x['jugador'],
                    'portero': t['porteros'][1 if x['mio'] else 0]}, (x['jugador'], lado), lado, antes, d['mio'])
        p.update(lema="¡DEFINE LA TANDA!", en_tanda=True, fondo=d['amb'].panorama())
        d['plan'], d['fase'] = p, 'pagina'
    except Exception as e:
        logger.error(f"penales: no se pudo armar la página del último gol: {e}", exc_info=True)


def paso(screen, d: dict, estado: dict, teclas: list, clic, mouse_pos) -> bool:
    """Un cuadro de la tanda. True cuando el jugador cierra el resultado."""
    t, animada = d['t'], bool(estado.get('animaciones', True))
    ms, d['animada'] = pygame.time.get_ticks() - d['desde'], animada
    real = ms                                                       # sin la parada del golpe
    if d['fase'] == 'tiro':
        ms = PM.congela(ms, PEGA, d['peso'][0] >= 1)
    acepta = any(k in navegacion.ACEPTAR for k in teclas)
    if d['fase'] == 'elige':
        mio = T.turno_mio(t)
        if (clic and R_SOLA.collidepoint(clic)) or pygame.K_a in teclas:
            T.resolver(t)
            d['fase'], d['desde'] = 'fin', pygame.time.get_ticks()
            teclas, clic = [], None
        else:
            for i in range(3):
                if clic and (rect_lado(i).collidepoint(clic) or _zona(i).collidepoint(clic)):
                    d['lado'], acepta = i, True
                elif _zona(i).collidepoint(mouse_pos) and mouse_pos != d.get('raton'):
                    d['lado'] = i
            d['raton'] = mouse_pos
            if mio:
                libres = T.disponibles(t)[:6]
                for i, j in enumerate(libres):
                    if clic and rect_cobrador(i).collidepoint(clic):
                        T.elegir(t, j)
                i = next((i for i, j in enumerate(libres) if j is T.cobrador(t)), 0)
                for k in teclas:
                    if k in (pygame.K_UP, pygame.K_DOWN):
                        i = (i + (1 if k == pygame.K_DOWN else -1)) % len(libres)
                        T.elegir(t, libres[i])
            for k in teclas:
                if k in (pygame.K_LEFT, pygame.K_RIGHT):
                    d['lado'] = max(0, min(2, d['lado'] + (1 if k == pygame.K_RIGHT else -1)))
                elif pygame.K_1 <= k <= pygame.K_3:
                    d['lado'], acepta = k - pygame.K_1, True
            if acepta:
                _tirar(d)
                ms = real = 0
    elif d['fase'] == 'tiro':
        if not animada:
            ms = max(ms, SELLO + 900)
        if ms >= SELLO - 120 and not d['sono']:
            d['sono'] = True
            if d['x']['res'] == 'gol':
                sonidos.gol(d['x']['mio'], 'agonico' if T.terminada(t) else 'normal', getattr(d['reparto'], 'talla', ''))      # el que define, a grito roto
        if real >= MS_TIRO or ((acepta or clic) and ms > SELLO + 350):
            _despues(d, animada)
            ms = 0
    elif d['fase'] == 'pagina':
        if ms >= G.duracion(d['plan'], animada) or acepta or clic:
            d['fase'], d['desde'], ms = 'fin', pygame.time.get_ticks(), 0
    elif d['fase'] == 'fin' and ms > 350 and (acepta or pygame.K_ESCAPE in teclas or (clic and R_CERRAR.collidepoint(clic))):
        return True

    navegacion.modal()
    navegacion.propio()
    if d['fase'] == 'pagina':
        G.dibujar(screen, d['plan'], d['reparto'], d['equipos'], ms, animada)
        return False
    if d['fase'] == 'fin':
        _final(screen, d, ms, mouse_pos)
        return False
    M.papel(screen)
    pateador, portero, mio = _personas(d)
    _alistar(d, pateador, portero)
    for p, suyo in ((pateador, mio), (portero, not mio)):
        PM.alistar(p, R_ARCO.width, d['peso'][0] >= 1, d['amb'].color[suyo], p is portero)
    if d['fase'] == 'tiro':
        _adelantar(d)
    elif not animada:
        ms += LISTO                                                 # sin animaciones ya está parado frente al balón
    d['ms'] = ms
    _suena(d, ms)
    _marcador(screen, d)
    _pateador(screen, d, pateador, ms)
    _arco(screen, d, portero, ms)
    if d['fase'] == 'tiro' and animada:
        _lo_manga(screen, d, pateador, portero, ms, real)
    if d['fase'] == 'tiro':
        _relato(screen, d, ms)
    else:
        _abajo(screen, d, mio, mouse_pos)
    return False
