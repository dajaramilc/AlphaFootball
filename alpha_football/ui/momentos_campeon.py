# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS CELEBRACIONES DEL CAMPEÓN
Catorce maneras de festejar un título, cada una con su acción y su encuadre. Cuáles salen en cada copa lo decide momentos.py.
"""
from __future__ import annotations

import math
from typing import Any

import pygame

from alpha_football.ui import copas, esqueleto as E, gol_animado as G, momentos_utileria as U, porteria
from alpha_football.ui.esqueleto import POSES, corriendo
from alpha_football.ui.gol_animado import _01, _acelera, _frena, _mix, _rebote, _suave
from alpha_football.ui.momentos_color import gente
from alpha_football.ui.momentos_motor import (ALTO, CALIDO, ORO, PAPEL, SUELO, TINTA, H, Toma, W, anda, cambia, capa, fiesta, habla, lento, respira, ruido, serie, tramo)

# ════════════════════════════════════════════════════════════ poses propias
ABRAZA = {**POSES['muestra'], 'ca': 14, 'to': 6}                         # la copa contra el pecho
OFRECE = E._pose(pies=(-50, 60, 4), to=8, gi=30, ca=6, a1=0, a2=0, b1=58, c1=26, b2=62, c2=22, manos=('abierta', 'abierta'), delante=True)
TENDIDO = E._pose((), to=-84, pe=-76, gi=30, gp=50, ca=-40, bo=1, a1=1, a2=1, d1=1, d2=1, b1=-150, c1=-20, b2=160, c2=20, m1=104, r1=26, t1=10, m2=82, r2=16,
                  t2=20, manos=('abierta', 'abierta'))
BRAZOS_ARRIBA = {**POSES['alza'], 'ca': -30}
RECIBE = {**E._pose(pies=(-60, 66, 60), to=2, gi=14, ca=-24, bo=1, a1=1, a2=1, mano1=(-60, -330, -1), mano2=(62, -330, 1), manos=('abierta', 'abierta')), 'tras': True}
COLGADO = {**POSES['alza'], 'm1': 14, 'r1': 30, 't1': 40, 'm2': -10, 'r2': 24, 't2': 40, 'd1': 1, 'd2': 1, 'ca': -10}
TIRADO = {**G.PALOMITA, 'altura': 0, 'to': 84, 'pe': 80, 'ca': 10, 'm1': -78, 'r1': 6, 'm2': -86, 'r2': 10, 'b1': 96, 'c1': 6, 'b2': 104, 'c2': 2, 'a1': 0, 'a2': 0}
AGACHA = {**G.AGACHADO, 'ca': 16, 'to': 34}


def nombre_copa(e: Any) -> str:
    return e.m.get('nombre') or "La copa"


def _codigo(e: Any) -> str:
    """La copa que se levanta: la de esa liga o esa copa nacional."""
    return copas.codigo(str(e.m.get('codigo') or 'liga'), pais_de(e))


def pais_de(e: Any) -> str:
    """El país del título; los momentos viejos no lo traen y se toma el de la liga que juega el club."""
    liga = e.estado.get('liga') if e.estado and getattr(e.estado.get('mi_equipo'), 'nombre', '') == e.m.get('club') else None
    return str(e.m.get('pais') or getattr(liga, 'tipo', '') or '')


def remate(e: Any, c: Toma, desde: float, broma: str) -> None:
    """La franja de abajo. La primera escena dice quién ganó; la última, con qué números; la del medio, lo que pasa."""
    m, va = e.m, getattr(e, 'va', 0)
    if getattr(e, 'ultimo', True) and m.get('pj'):
        broma = f"Temporada {m.get('temporada_de', m.get('temporada', 1))}: {m['puntos']} puntos en {m['pj']} partidos, {m['gf']} goles a favor y {m['gc']} en contra"
    if va == 0 or getattr(e, 'ultimo', True):
        c.cinta(desde, f"{nombre_copa(e)} es de {m['club']}", broma)
    else:
        c.cinta(desde, broma)


def _alza(c: Toma, e: Any, p: Any, pose: dict, x: float, sube: float = 0, s: float = 1.0, brillo: float = 1.0, giro: float = 0, por_delante: bool = False) -> None:
    """La copa en las manos levantadas (va detrás de los dedos) o contra el pecho (por delante): hay que llamarla antes o después del muñeco."""
    mx, my = c.manos(p, pose, x, False, sube)
    U.copa(c, _codigo(e), mx, my + (104 if por_delante else 26) * s, s, giro, brillo)


def _cabe(c: Toma, e: Any, p: Any, x: float, sube: float = 0, copa: float = 1.0, desde: float = -999, hasta: float = 9e9, s: float = 1.0) -> tuple:
    """Para `Toma.cam`: hasta dónde llega la copa de `e` cuando `p` la levanta; las internacionales son mucho más altas."""
    y = c.manos(p, POSES['alza'], x, False, sube, s)[1] + 26 * copa
    return desde, hasta, SUELO - y + U.alto_copa(_codigo(e)) * copa


# ════════════════════════════════════════════════════════════ en la cancha
def podio(e, c, t):
    """El capitán se demora, todos esperan… y arriba."""
    A = 1750
    tt = lento(t, A - 60, 760, .28)
    c.cam((0, 640, 1190, 1.36), (1250, 640, 1230, 1.44), (A, 640, 900, 1.0, _acelera), (A + 800, 640, 655, .58, _frena), (6500, 640, 645, .56), golpes=((A + 60, 26),), sitio=A + 2300, cabe=_cabe(c, e, e.p, 640, 92, 1.05, A - 320))
    c.fondo('bengalas', 'fiesta', z0=.6, sube=40)
    c.haces(CALIDO, 4, .22 if t < A else .34, junto=t > A + 10)
    if t > A:
        c.rayos(640, 60, (120, 90, 40), 18, tramo(t, A, 300) * .8)
        c.flashes(12, 40, 330)
    U.podio(c, 640, 1060, 92)
    for i, (x, q) in enumerate(((170, e.otros[0]), (395, e.otros[1]), (885, e.otros[2]), (1110, e.otros[3]))):
        espera = respira({**POSES['pose' if i % 2 else 'cruzado'], 'ca': 6}, i)
        c.actor(q, cambia(A + 60 + i * 60, espera, fiesta(i, 90)), x, 92, i > 1, sombra=False)
    pose = serie((0, ABRAZA), (1050, ABRAZA), (A - 120, {**AGACHA, 'manos': ('puño', 'puño')}), (A + 130, POSES['alza'], _rebote), (A + 1200, {**POSES['alza'], 'ca': -18, 'to': 3}),
                 (A + 2000, POSES['alza']), (A + 2900, {**POSES['alza'], 'ca': -16, 'to': -4}), (A + 3900, POSES['alza']))
    q = pose(tt)
    if tt > A - 60:
        _alza(c, e, e.p, q, 640, 92, 1.05, giro=4 * math.sin(t / 420))
    c.actor(e.p, pose, 640, 92, sombra=False, t=tt)
    if tt <= A - 60:
        _alza(c, e, e.p, q, 640, 92, .86, .5, por_delante=True)
    c.canon(A + 40, 40, 640, 1, 80)
    c.canon(A + 90, 1240, 640, -1, 80)
    c.confeti(A - 200, 150)
    c.publico(780, 1.3, 1.25, 26, desde=A)
    c.destello(A + 60, 460, (255, 246, 214))
    c.tono()
    c.estampa("¡CAMPEONES!", (W // 2, 560), A + 950, 126, 2, hasta=A + 2200)
    remate(e, c, A + 2300, "El capitán no piensa bajar los brazos hasta el martes")


def manteo(e, c, t):
    """El técnico, por los aires: cada vuelo más alto que el anterior."""
    T0, D = 900, 1250
    n = int(max(0, t - T0) // D)
    u = (max(0, t - T0) % D) / D
    alto = (170, 280, 390, 330)[min(3, n)] if t > T0 else 0
    v = _01((u - .2) / .72)
    vuelo = alto * 4 * v * (1 - v) if t > T0 else 0
    c.cam((0, 640, 680, .68), (900, 640, 660, .56), (2600, 640, 655, .5), (6500, 640, 650, .48), golpes=tuple((T0 + D * (i + 1), 9) for i in range(4)), sitio=5000)
    c.cy -= vuelo * .3
    c.fondo('tribuna_noche', 'noche', z0=.6)
    c.haces(CALIDO, 5, .3)
    c.flashes(12, 60, 360, x1=1200)
    c.humo(-120, 690, c.uno, 0, 7, 520, 130)
    c.humo(1400, 690, c.uno, 0, 7, 520, 130)

    def ayuda(i):
        def pose(tt):
            w = (max(0, tt - T0 - i * 18) % D) / D
            if tt < T0:
                return E.intermedia(POSES['parado'], RECIBE, _suave(tt / T0))
            return E.intermedia(RECIBE, BRAZOS_ARRIBA, _frena(w / .2)) if w < .2 else E.intermedia(BRAZOS_ARRIBA, RECIBE, _suave((w - .3) / .6))
        return pose
    for i, x in ((0, 330), (3, 950)):
        c.actor(e.otros[i], ayuda(i), x, 30, i > 1)
    hombro = 520 + 110 * (_frena(u / .2) if u < .2 else 1 - _suave((u - .3) / .6)) if t > T0 else _mix(300, 520, tramo(t, 200, 700))
    gira = {**TENDIDO, 'm1': 104 + 14 * math.sin(t / 170), 'm2': 82 - 14 * math.sin(t / 170), 'b1': -150 + 16 * math.sin(t / 140), 'to': -84 + 8 * math.sin(t / 400)}
    c.sombra(640, 200, vuelo + 300)
    c.actor(e.dt, gira, 660, hombro + vuelo, sombra=False)
    for i, x in ((1, 500), (2, 790)):
        c.actor(e.otros[i], ayuda(i), x, 0, i > 1)
    if t > T0 + D * 2:                                                   # al tercer vuelo se le salen los zapatos
        k = (t - T0 - D * 2) / 1000
        for lado in (-1, 1):
            c.imagen(c.capa(('zapato',), _zapato), 760 + lado * 190 * k, 1 - 900 * k + 900 * k * k * .9, .7, lado * t * .4)
    c.confeti(500, 130)
    c.publico(770, 1.3, 1.25, 24)
    c.tono()
    c.estampa("¡CAMPEONES!", (W // 2, 570), 3500, 118, -2, hasta=4850)
    remate(e, c, 5000, "Lo soltaron tres veces. Lo agarraron dos y media")


def _zapato() -> pygame.Surface:
    s = pygame.Surface((110, 60), pygame.SRCALPHA)
    pygame.draw.polygon(s, PAPEL, [(4, 8), (46, 4), (64, 24), (104, 34), (106, 54), (4, 54)])
    pygame.draw.polygon(s, (36, 32, 44), [(10, 14), (42, 10), (60, 29), (98, 38), (100, 48), (10, 48)])
    return s


def _vallas(c: Toma, y: float, prof: float, textos: tuple) -> None:
    """Las vallas de publicidad, que pasan más rápido que la tribuna."""
    def crear():
        s = pygame.Surface((1920, 96))
        for i in range(4):
            q = pygame.Rect(i * 480, 0, 480, 96)
            pygame.draw.rect(s, TINTA, q)
            pygame.draw.rect(s, (c.uno, PAPEL, c.dos if sum(c.dos) < 700 else (255, 214, 70), PAPEL)[i], q.inflate(-8, -12))
            from alpha_football.ui import manga as M
            fondo = (c.uno, PAPEL, c.dos if sum(c.dos) < 700 else (255, 214, 70), PAPEL)[i]
            M.texto(s, textos[i % len(textos)], q.center, 44, 'titulo', TINTA if sum(fondo) > 380 else PAPEL, 'center', 440)
        return s
    img = c.capa(('vallas', textos, c.uno), crear)
    if img is None:
        return
    k = c.z * prof
    r = pygame.transform.smoothscale(img, (round(1920 * k), round(96 * k)))
    x = (W / 2 - c.cx * k + c.dx * prof) % r.get_width() - r.get_width()
    py = c.m(0, y)[1]
    while x < W:
        c.s.blit(r, (round(x), round(py - r.get_height())))
        x += r.get_width()


def vuelta(e, c, t):
    """La vuelta olímpica: la cámara corre con ellos."""
    v = .62
    X = lambda i: (lambda tt: -200 + tt * v - i * 215 + 26 * math.sin(tt / 700 + i * 2))  # noqa: E731
    frena = 5600
    xc = X(1)(min(t, frena)) + 120
    c.cam((0, xc - 260, 650, .58), (1400, xc - 190, 655, .6), (3600, xc - 200, 668, .67), (6200, xc + 30, 640, .6), vaiven=9, sitio=3900, cabe=_cabe(c, e, e.p, 0, 14, .95))
    c.fondo('tribuna_noche', 'noche', prof=.1, z0=.66, x0=1400)
    c.haces(CALIDO, 5, .3, ritmo=2)
    c.flashes(16, 60, 330)
    c.publico(c.m(0, 500)[1], .6, .62, 14, 2, detras=False)
    _vallas(c, 560, .8, (e.m['club'], "¡Dale, campeón!", "Aquí se corre", "Prohibido llorar"))
    for i in range(16):                                                  # el pasto se va quedando atrás
        x = ((i * 137 - xc * .9) % 1500) - 100
        if c.s is not None:
            y = 540 + ruido(i + 4) * 130
            pygame.draw.line(c.s, (70, 140, 84), (x, y), (x + 60, y), 3)

    def con_copa(tt):
        return {**corriendo(X(1)(tt) / 896 % 1, bo=1, ca=-10, to=8), **{k: POSES['alza'][k] for k in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2')}, 'gi': 34, 'manos': ('abierta', 'abierta'), 'tras': True}

    def con_bandera(tt):
        return {**corriendo(X(0)(tt) / 896 % 1, bo=1, ca=-4, to=10), 'b2': 150 + 10 * math.sin(tt / 260), 'c2': 16, 'a2': 1, 'manos': ('puño', 'puño')}
    for i, q in ((3, e.otros[2]), (2, e.otros[1])):
        c.actor(q, lambda tt, i=i: {**corriendo(X(i)(tt) / 896 % 1, bo=1, ca=-8, to=9), 'b2': 128 + 20 * math.sin(tt / 190 + i), 'c2': 30, 'a2': 1}, X(i), 36)
    q = con_copa(t)
    _alza(c, e, e.p, q, X(1)(t), 14, .95, giro=6 * math.sin(t / 230))
    c.actor(e.p, con_copa, X(1), 14)
    q = con_bandera(t)
    x0 = X(0)(t)
    mx, my = c.parte(e.otros[0], q, 'mano2', x0)
    c.bandera(mx, my, 330, -26 + 14 * math.sin(t / 330), 0, .9)
    c.actor(e.otros[0], con_bandera, X(0))
    c.velocidad(.5 * (1 - tramo(t, 3600, 900)), (236, 240, 255))
    c.confeti(-2500, 120)
    c.publico(790, 1.45, 1.35, 26)
    c.tono()
    c.titular(700, "Una vuelta por cada partido que nos daban por perdido.", hasta=3700)
    remate(e, c, 3900, "La vuelta olímpica duró más que la pretemporada")


def travesano(e, c, t):
    """El arquero se cuelga del travesaño. El travesaño no estaba enterado."""
    ALTO_ARCO, ROMPE = 800, 3700
    tt = lento(t, ROMPE, 700, .3)
    cae = _acelera(_01((tt - ROMPE) / 420))
    c.cam((0, 640, 665, .66), (1500, 700, 655, .62), (ROMPE - 100, 700, 648, .6), (ROMPE + 900, 660, 690, .74), (6800, 640, 650, .62), golpes=((ROMPE + 640, 30),), sitio=5900)
    c.fondo('bengalas', 'noche', z0=.62, sube=20)
    c.haces(CALIDO, 4, .28)
    c.flashes(10, 60, 320)
    dobla = 26 * _suave((t - 1500) / 1500) + 8 * math.sin(t / 160) * (t < ROMPE)
    arco = c.capa(('arco grande',), _arco)
    if cae <= 0:
        c.imagen(arco, 700, SUELO - 50, 1.25, 0, 'midbottom')
    else:                                                                # se va de lado, con todo y red
        c.imagen(arco, 700 + 60 * cae, SUELO - 50 + 26 * cae, 1.25, -9 * cae, 'midbottom')
    for i, x in ((0, 180), (1, 372), (2, 1080)):
        antes = fiesta(i, 80)
        c.actor(e.otros[i], cambia(ROMPE + 500 + i * 60, antes, serie((ROMPE + 760, POSES['lamento'], _frena), (ROMPE + 1700, POSES['lamento']), (ROMPE + 2000, G.ALZA_PUNO))), x, 20, i > 1)
    x = 710
    sube_colgado = ALTO_ARCO - 50 - 732
    if t < 900:
        pose, xf = anda(0, 780, -250, x, {**G.AGACHADO}, True)
        c.actor(e.arquero, pose, xf)
    elif tt < ROMPE:
        def mece(q):
            w = math.sin(q / 300) * min(1, (q - 900) / 900)
            return {**COLGADO, 'm1': 14 + 34 * w, 'm2': -10 + 30 * w, 'r1': 34 - 20 * w, 'to': -6 * w, 'pe': -10 * w, 'bo': 1}
        k = _frena((t - 900) / 260)
        c.sombra(x, 110, 200)
        c.actor(e.arquero, cambia(900, lambda _q: G.AGACHADO, mece, 200), x, _mix(0, sube_colgado + 60, k) - dobla, sombra=False)
    else:
        golpe = ROMPE + 420
        pose = serie((ROMPE, COLGADO), (golpe, {**POSES['caido'], 'bo': 1}, _acelera), (golpe + 900, POSES['caido']), (golpe + 1300, {**POSES['caido'], 'ca': -10, 'bo': 1}))
        c.actor(e.arquero, pose, x + 40 * cae, (sube_colgado + 60) * (1 - cae), t=tt)
        c.polvo(x, 690, tt - golpe, 20, 900)
        if tt > golpe + 500:
            c.mareo(x - 60, 330, t)
    c.golpe(700, SUELO - ALTO_ARCO + 60, tt - ROMPE, 260)
    c.confeti(200, 110)
    c.publico(778, 1.3, 1.25, 24)
    c.tono()
    c.estampa("¡CRAC!", (300, 580), ROMPE + 140, 120, 6, hasta=ROMPE + 1200)
    c.estampa("¡CAMPEONES!", (W // 2, 570), ROMPE + 1500, 112, 2, hasta=5850)
    remate(e, c, 6100, "El arco va por cuenta del club. El arquero, también")


def _arco() -> pygame.Surface:
    s = pygame.Surface((1130, 660), pygame.SRCALPHA)
    porteria.pintar(s, 40, 1090, 20, 640, 20, red=(226, 230, 244))
    return s


def casi_cae(e, c, t):
    """La copa se resbala y el estadio deja de respirar."""
    S = 1500                                                             # se le escapa
    tt = lento(t, S, 2300, .42)
    toca1, toca2, atrapa = S + 420, S + 840, S + 1290
    lista = ((0, 660, 660, .7), (S - 200, 660, 655, .66), (S + 500, 700, 665, .7), (S + 1300, 780, 665, .74), (S + 2200, 980, 720, .9), (S + 2700, 940, 700, .82), (S + 3500, 800, 636, .58), (7600, 800, 632, .56))
    c.cam(*lista, golpes=((S + 2560, 14), (S + 3300, 22)), sitio=S + 4500, cabe=_cabe(c, e, e.p, 600, 0, .9, 700, S + 500))
    c.fondo('tribuna_noche', 'noche', z0=.7, x0=700)
    tenso = tramo(t, S, 300) * (1 - tramo(t, S + 2900, 300))
    c.haces(CALIDO, 4, .3 * (1 - tenso * .7))
    if tenso < .5:
        c.flashes(10, 60, 340)
    c.oscuro(tenso * .38)
    salva = atrapa + 330
    # quién la toca por el camino
    susto = {**G.ESPERA, 'bo': 1, 'ca': -14}
    c.actor(e.otros[0], cambia(S, respira('pose'), cambia(salva + 200, lambda q: susto, fiesta(1, 90))), 330, 26, t=tt)
    c.actor(e.otros[1], cambia(toca1 - 260, respira('brazos'), cambia(toca1, lambda q: POSES['salto'], cambia(salva + 250, lambda q: POSES['lamento'], fiesta(2, 90)))), 860, 14, t=tt)
    c.actor(e.otros[2], cambia(toca2 - 240, respira('cruzado', 2), cambia(toca2, lambda q: G.ESPERA, cambia(salva + 200, lambda q: POSES['lamento'], fiesta(3, 90)))), 1130, 14, True, t=tt)
    q = serie((0, ABRAZA), (900, ABRAZA), (1250, POSES['alza'], _frena), (S, POSES['alza']), (S + 160, {**POSES['alza'], 'bo': 1, 'b1': -150}, _frena), (S + 420, POSES['protesta']), (S + 800, POSES['lamento']),
              (salva + 100, POSES['lamento']), (salva + 500, G.ALZA_PUNO, _rebote), (salva + 1300, G.BAJA_PUNO), (salva + 1800, G.ALZA_PUNO))
    ahora = q(tt)
    if tt < S:
        _alza(c, e, e.p, ahora, 600, 0, .9 if tt > 1000 else .8, por_delante=tt < 1000)
    c.actor(e.p, q, 600, t=tt)
    # el técnico llega volando
    vuela = _01((tt - (atrapa - 360)) / 360)
    xd = _mix(300, 1000, _suave(_01((tt - S - 300) / 990)))
    fin = salva + 700
    if tt < atrapa - 360:
        c.actor(e.dt, lambda s: corriendo((xd + s * .0) / 896 % 1, bo=1, to=18), xd if tt > S + 300 else -900, t=tt)
        manos = None
    else:
        pose = serie((atrapa - 360, corriendo(.9, to=20)), (atrapa - 180, G.PALOMITA0, _frena), (atrapa, {**TIRADO, 'altura': 26}, _suave), (salva, TIRADO), (fin, POSES['rodillas']),
                     (fin + 420, {**POSES['rodillas'], **{k: POSES['alza'][k] for k in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2')}, 'ca': -10, 'tras': True}, _rebote))
        x = _mix(860, 960, _frena(vuela))
        p = pose(tt)
        if tt >= atrapa:
            manos = c.manos(e.dt, p, x)
            arriba = tt > fin + 200
            U.copa(c, _codigo(e), manos[0] + (0 if arriba else 16), manos[1] + (24 if arriba else -8), .9, 12 * math.sin(t / 60) * max(0, 1 - (tt - atrapa) / 300))
        c.actor(e.dt, pose, x, t=tt)
        c.polvo(x + 60, 690, tt - atrapa, 14, 700)
    if S <= tt < atrapa:                                                 # la trayectoria de la copa
        pts = ((S, 600, -60, 0), (toca1, 850, 150, -200), (toca2, 1090, 170, -420), (atrapa, 1236, 600, -730))
        for (t0, x0, y0, g0), (t1, x1, y1, g1) in zip(pts, pts[1:]):
            if t0 <= tt < t1:
                u = (tt - t0) / (t1 - t0)
                U.copa(c, _codigo(e), _mix(x0, x1, u), _mix(y0, y1, u) + 60 - 560 * u * (1 - u), .9, _mix(g0, g1, u))
        c.golpe(850, 60, tt - toca1, 90)
        c.golpe(1130, 80, tt - toca2, 90)
    c.confeti(S + 3300, 150)
    c.canon(S + 3300, 30, 640, 1, 70)
    c.canon(S + 3350, 1250, 640, -1, 70)
    c.publico(778, 1.3, 1.25, 26, desde=S + 3100)
    c.tono((236, 238, 255) if tenso > .5 else (255, 250, 246), .8 + .5 * (tenso > .5))
    c.titular(S + 250, "Nadie respira. Ni los que venden gaseosa.", hasta=S + 2700)
    c.estampa("¡LA SALVÓ!", (W // 2, 580), S + 3300, 112, -3, hasta=S + 4400)
    remate(e, c, S + 4500, f"{e.dt_nombre}, el mejor reflejo del campeonato")


def relevo(e, c, t):
    """El capitán camina hasta el que más la esperó (o hasta el que apenas empieza) y se la entrega."""
    joven = int(e.m.get('id', 0)) % 2 == 1
    otro, q = (e.p_joven, e.joven) if joven else (e.p_viejo, e.viejo)
    PRIMERO, LLEGA, DA, ALZA = 1300, 2800, 3400, 4800                      # primero la levanta él
    c.cam((0, 460, 660, .62), (PRIMERO, 460, 660, .62), (LLEGA, 760, 690, .8), (ALZA - 300, 800, 760, .96), (ALZA, 800, 740, .9, _acelera), (ALZA + 900, 760, 645, .62, _frena), (8700, 760, 640, .59), golpes=((ALZA + 60, 18),), sitio=ALZA + 2300, cabe=_cabe(c, e, otro, 900, 0, 1.0))
    c.fondo('estadio_vacio', 'noche', z0=.7, x0=700, sube=30)
    fuerte = tramo(t, ALZA, 260)
    c.oscuro(.5 * (1 - fuerte))
    c.luz(900, 420, 620, (110, 92, 56), .9)
    c.haces(CALIDO, 5, .32 * fuerte, junto=fuerte > .2)
    if fuerte:
        c.rayos(890, 60, (120, 92, 44), 16, .7 * fuerte)
        c.flashes(12, 60, 360)
    for i, x in ((0, 40), (1, 460)):
        c.actor(e.otros[i], cambia(ALZA + 100, respira('cruzado' if i else 'pose', i), fiesta(i, 90)), x, 34)
    c.actor(e.otros[2], cambia(ALZA + 160, respira('pose', 2), fiesta(3, 90)), 1190, 34, True)
    pose, x = anda(PRIMERO + 200, LLEGA, 250, 660, ABRAZA, to=3)
    alza = serie((0, POSES['alza']), (700, {**POSES['alza'], 'ca': -16}), (PRIMERO - 100, POSES['alza']), (PRIMERO + 200, ABRAZA))
    lleva = serie((LLEGA, ABRAZA), (DA, OFRECE), (DA + 500, OFRECE), (DA + 900, POSES['da_la_mano']), (ALZA, POSES['pose']), (ALZA + 300, G.ALZA_PUNO, _rebote), (ALZA + 1200, G.BAJA_PUNO), (ALZA + 1700, G.ALZA_PUNO))

    def capitan(tt):
        if tt < PRIMERO + 200:
            return alza(tt)
        p = pose(tt) if tt < LLEGA else lleva(tt)
        return {**p, **{k: ABRAZA[k] for k in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2')}, 'manos': ABRAZA['manos'], 'delante': True} if tt < LLEGA else p
    recibe = serie((0, POSES['parado']), (LLEGA, POSES['parado']), (LLEGA + 300, {**POSES['parado'], 'ca': -8}), (DA + 300, OFRECE), (DA + 800, ABRAZA), (ALZA - 160, {**AGACHA, 'manos': ('puño', 'puño')}),
                   (ALZA + 100, POSES['alza'], _rebote), (ALZA + 1300, {**POSES['alza'], 'ca': -18}), (ALZA + 2300, POSES['alza']), (ALZA + 3300, {**POSES['alza'], 'ca': -16, 'to': 3}))
    ro, rc = recibe(t), capitan(t)
    if t < PRIMERO:
        _alza(c, e, e.p, rc, 250, 0, .92, giro=4 * math.sin(t / 300))
    if t > ALZA - 60:
        _alza(c, e, otro, ro, 900, 0, 1.0, giro=4 * math.sin(t / 400))
    c.actor(otro, recibe, 900, espejo=True)
    c.actor(e.p, capitan, x if t < LLEGA else 660)
    if PRIMERO <= t <= ALZA - 60:
        a = c.manos(e.p, rc, x(t) if t < LLEGA else 660)
        b = c.manos(otro, ro, 900, True)
        u = tramo(t, DA + 100, 500)
        U.copa(c, _codigo(e), _mix(a[0], b[0], u), _mix(a[1], b[1], u) + 84, .84, 0, .6)
    c.confeti(ALZA, 150)
    c.publico(780, 1.3, 1.25, 26, desde=ALZA)
    c.destello(ALZA + 40, 420, (255, 246, 214))
    c.tono()
    ap = getattr(q, 'apellido', '') or getattr(q, 'nombre', '')
    edad = getattr(q, 'edad', 20)
    c.titular(LLEGA - 300, f"{e.apellido} la levantó primero. Y se la llevó a {ap}.", hasta=ALZA - 100)
    c.estampa(f"¡{ap.upper()}!", (W // 2, 570), ALZA + 900, 112, 2, hasta=ALZA + 2200)
    remate(e, c, ALZA + 2300, f"{ap}, de {edad} años: {'le quedan muchas, pero ninguna como esta' if joven else 'la esperó toda la vida y no la quería soltar'}")


HINCHAS = (((236, 88, 60), (56, 74, 120)), ((255, 206, 90), (70, 60, 90)), ((90, 170, 140), (60, 66, 84)), ((240, 240, 246), (52, 80, 150)), ((180, 110, 200), (56, 56, 70)))


def _hincha(e: Any, i: int):
    """Gente de la tribuna: la mitad con la camiseta del club."""
    uno, pantalon = HINCHAS[i % 5]
    if i % 2 == 0:
        uno = tuple(e.ficha['principal'])
    return gente(f"hincha {i}", uno, PAPEL, pantalon, edad=22 + i * 7)


def invasion(e, c, t):
    """Se abren las puertas y el césped desaparece bajo la gente."""
    c.cam((0, 640, 600, .44), (1500, 640, 640, .54), (2500, 640, 640, .54), (3000, 640, 640, .47), (7000, 640, 645, .485), golpes=((1500, 14), (2500, 10)), vaiven=10, sitio=5000, cabe=_cabe(c, e, e.p, 640, 462, .9, 2450))
    c.fondo('tribuna_dia' if e.m['id'] % 2 else 'bengalas', 'tarde' if e.m['id'] % 2 else 'fiesta', z0=.52, sube=30)
    c.haces(CALIDO, 3, .2)
    for i, x in enumerate((-260, 380, 1000, 1560)):
        c.humo(x, 660, c.uno if i % 2 == 0 else (c.dos if sum(c.dos) > 120 else ORO), 400 + i * 200, 8, 640, 150)
    c.publico(c.m(0, 560)[1], .75, .7, 16, 2, detras=False, desde=900)
    for i, (x, t0) in enumerate(((60, 500), (1240, 700), (-140, 900), (1440, 1050))):    # los que llegan corriendo
        lado = i % 2 == 1
        pose, xf = anda(t0, t0 + 1700, 2100 if lado else -820, x, fiesta(i + 2, 110), True, bo=1)
        if t > t0 + 1650 and i < 2:
            q = pose(t)
            mx, my = c.parte(_hincha(e, i), q, 'mano2', x, lado)
            c.bandera(mx, my, 260, (20 if lado else -20) + 12 * math.sin(t / 300 + i), i, .9)
        c.actor(_hincha(e, i), pose, xf, 40 - 14 * i % 40, lado)
    # al capitán lo suben a hombros
    sube = tramo(t, 2500, 420, _rebote)
    carga = {**POSES['parado'], 'b1': -150, 'c1': -30, 'a1': 1, 'b2': 150, 'c2': 30, 'a2': 1, 'bo': 1, 'ca': 0}
    paso_ = 10 * abs(math.sin(t / 210))
    arriba = 452 * sube + (paso_ if sube >= 1 else 0)
    encima = cambia(2500, fiesta(0, 70), lambda q: {**POSES['a_hombros'], **{k: POSES['alza'][k] for k in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2')}, 'tras': True, 'ca': -10 + 8 * math.sin(q / 500)}, 360)
    q = encima(t)
    if t > 2700:
        _alza(c, e, e.p, q, 640, arriba, .9 * tramo(t, 2700, 300, _rebote), giro=6 * math.sin(t / 300))
    c.actor(e.p, encima, 640, arriba, sombra=t < 2500)
    for i, x, lado in ((4, 548, False), (5, 732, True)):
        pose, xf = anda(900, 2400, 2000 if lado else -700, x, cambia(2500, respira('brazos'), lambda q, i=i: {**carga, 'to': 3 * math.sin(q / 210 + i)}), True, bo=1)
        c.actor(_hincha(e, i), pose, xf, paso_ if t > 2900 else 0, lado)
    c.confeti(600, 130)
    c.canon(2900, 30, 660, 1, 60)
    c.canon(2980, 1250, 660, -1, 60)
    c.publico(800, 1.4, 1.3, 30, desde=1500)
    c.tono()
    c.titular(300, "La seguridad contó hasta diez. Eran once mil.", hasta=2900)
    c.estampa("¡CAMPEONES!", (W // 2, 570), 3700, 116, -2, hasta=4900)
    remate(e, c, 5000, "El césped se cambia la otra semana. Lo que quede")


# ════════════════════════════════════════════════════════════ puertas adentro
def vestuario(e, c, t):
    """Champaña, charco y un técnico que venía de traje."""
    SALTA, MOJA = 1100, 2500
    c.cam((0, 400, 880, 1.16), (SALTA, 410, 900, 1.2), (SALTA + 700, 640, 655, .7, _frena), (MOJA + 400, 740, 680, .78), (4600, 640, 645, .68), (7000, 640, 640, .64), golpes=((SALTA, 22), (4300, 12)), sitio=4500)
    c.fondo('vestuario', 'dia', z0=.7, sube=-10)
    for i in range(3):
        c.luz(260 + i * 400, 30, 380, (86, 78, 52), .7)
    U.mesa(c, 1130, .8)
    U.copa(c, _codigo(e), 1130, 690 - 118, .9)
    c.actor(e.otros[1], cambia(SALTA, respira('pose', 1), fiesta(2, 70)), 230, 24)
    # el técnico entra a pedir calma
    pose, x = anda(1500, MOJA, 1700, 900, habla('protesta', MOJA - 200, MOJA + 300), to=5)
    empapa = serie((MOJA + 300, POSES['protesta']), (MOJA + 480, {**POSES['lamento'], 'bo': 1}, _frena), (MOJA + 1100, POSES['abatido']), (MOJA + 1700, POSES['brazos']), (MOJA + 2300, POSES['euforia'], _rebote),
                   (MOJA + 3200, G.ALZA_PUNO), (MOJA + 4000, POSES['euforia']))
    c.actor(e.dt, lambda q: pose(q) if q < MOJA + 300 else empapa(q), x if t < MOJA else 900, espejo=True)
    # el de la botella: agita, apunta y dispara
    agita = E._pose(pies=(-58, 60, 14), to=6, gi=26, ca=10, a1=0, a2=0, b1=40, c1=84, b2=56, c2=70, manos=('puño', 'puño'), delante=True)
    apunta = E._pose(pies=(-70, 76, 10), to=-6, gi=30, ca=-4, bo=1, b1=66, c1=32, b2=88, c2=16, manos=('puño', 'puño'), delante=True)

    def tira(q):
        if q < SALTA:
            w = math.sin(q / 45) * min(1, q / 400)
            return {**agita, 'b1': 40 + 14 * w, 'b2': 56 + 14 * w, 'to': 6 + 3 * w}
        return E.intermedia({**agita, 'bo': 1}, {**apunta, 'to': apunta['to'] + 2 * math.sin(q / 90)}, _rebote((q - SALTA) / 260))
    p = tira(t)
    c.actor(e.p, tira, 470)
    bx, by = c.manos(e.p, p, 470)
    giro = _mix(0, -64, tramo(t, SALTA, 220))
    U.botella(c, bx + 10, by - 26, giro, 1.1)
    if t > SALTA:                                                        # el chorro: gotas que siguen una parábola
        a = math.radians(90 - giro)
        ox, oy = bx + 10 - math.sin(math.radians(giro)) * 110, by - 26 - math.cos(math.radians(giro)) * 110
        fuerza = 1 - .5 * tramo(t, 5200, 1500)
        if c.s is not None:
            for i in range(54):
                u = ((t - SALTA) / 760 + i / 54) % 1
                if (t - SALTA) / 760 < u:
                    continue
                d = u * 620 * fuerza * (.85 + .3 * ruido(i))
                px, py = c.m(ox + math.cos(math.radians(26)) * d + 20 * math.sin(i * 9), oy - math.sin(math.radians(26)) * d + 520 * u * u + (ruido(i + 40) - .5) * 130 * u)
                r = (6 + 13 * u) * c.z
                pygame.draw.circle(c.s, (206, 160, 60), (px, py), r + 2)
                pygame.draw.circle(c.s, (255, 246, 206), (px, py), r)
        c.golpe(ox, oy, t - SALTA, 200)
        c.chispas(860, 260, MOJA + 300 + (max(0, t - MOJA - 300) // 420) * 420, 14, .7, (255, 240, 190), 420)
    # el charco crece y alguien lo aprovecha
    k = tramo(t, SALTA + 300, 2600, _frena)
    if c.s is not None and k > 0:
        px, py = c.m(640, SUELO + 22)
        w, h = 1150 * k * c.z, 62 * k * c.z
        pygame.draw.ellipse(c.s, (214, 176, 90), (px - w / 2 - 4, py - h / 2 - 3, w + 8, h + 6))
        pygame.draw.ellipse(c.s, (255, 236, 170), (px - w / 2, py - h / 2, w, h))
        pygame.draw.ellipse(c.s, (255, 250, 224), (px - w * .3, py - h * .28, w * .34, h * .2))
    D = 3700
    xs = _mix(-700, 1960, _01((t - D) / 1900) ** .8)
    if D < t < D + 1900:
        c.actor(e.otros[0], {**TIRADO, 'bo': 1, 'to': 84 + 3 * math.sin(t / 60)}, xs, -34, principal=False)
        c.chispas(xs + 200, SUELO + 20, D + ((t - D) // 160) * 160, 12, .6, (255, 240, 190), 420)
    c.tono((255, 250, 240))
    c.titular(300, "El que pidió calma venía de traje.", hasta=MOJA + 1100)
    remate(e, c, 4500, "La lavandería del club pidió vacaciones")


def _foto_de_equipo(e, c, t, listo: bool) -> None:
    """La formación de la foto; `listo`: ya todos miran."""
    atras = ((210, e.otros[0]), (420, e.arquero), (860, e.otros[3]), (1070, e.p_viejo))
    for i, (x, q) in enumerate(atras):
        c.actor(q, respira('cruzado' if i % 2 else 'pose', i), x, 70, i > 1)
    c.actor(e.dt, respira('puno' if listo else 'senala', 5), 640, 78)
    c.actor(e.p, respira({**POSES['rodillas'], 'b2': 74, 'c2': 10, 'ca': -6, 'bo': 1 if listo else .4}, 4), 530, -16)      # el capitán, con la copa
    for i, (x, q) in enumerate(((280, e.otros[1]), (980, e.otros[2]))):
        c.actor(q, respira({**POSES['rodillas'], 'b1': -20, 'c1': 20, 'b2': 24, 'c2': 30, 'ca': -4, 'bo': 1 if listo else 0, 'manos': ('puño', 'puño')}, i + 7), x, -16, i > 0)
    U.copa(c, _codigo(e), 690, 690 + 6, 1.0)


def foto(e, c, t):
    """Tres, dos, uno… y alguien se atraviesa. Esa es la que sale en la portada."""
    F = 2700
    if t < F + 60:
        c.cam((0, 640, 640, .62), (F, 640, 650, .7))
        c.fondo('estadio_vacio', 'dia', z0=.66, sube=20)
        _foto_de_equipo(e, c, t, t > F - 700)
        xp = _mix(-500, 700, _01((t - F + 1250) / 1250))                 # el perro del estadio
        if t > F - 1250:
            U.cosa(c, 'perro', xp, 640 - abs(math.sin(t / 95)) * 40, .8)
            c.balon(xp + 240, 640, t / 2, .5)
        for i, n in enumerate("321"):
            u = (t - 300 - i * 800) / 800
            if 0 <= u < 1 and c.s is not None:
                img = c.cifra(n, 300)
                k = _mix(1.5, .8, _frena(u * 2.4))
                r = pygame.transform.rotozoom(img, 0, k)
                r.set_alpha(round(255 * (1 - _acelera(u))))
                c.s.blit(r, r.get_rect(center=(190, 200)))
            elif c.s is None:
                c.cifra(n, 300)
        c.tono()
        # el marco de la cámara
        if c.s is not None:
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                x, y = W / 2 + sx * 560, 348 + sy * 270
                pygame.draw.lines(c.s, PAPEL, False, [(x - sx * 70, y), (x, y), (x, y - sy * 70)], 7)
        c.destello(F - 60, 400)
        return
    # la foto se congela, se vuelve tinta y cae en la portada
    ms = t - F - 60
    c.cam((0, 640, 640, .7), (6000, 640, 640, .74))
    c.fondo('oficina', 'tarde', suave=True, z0=.7)
    c.oscuro(.35)

    def tomar():
        s = pygame.Surface((W, H))
        k = Toma(s, e, F - 60)
        k.cam((0, 640, 650, .7), vaiven=0)
        k.fondo('estadio_vacio', 'dia', z0=.66, sube=20)
        _foto_de_equipo(e, k, F - 60, True)
        U.cosa(k, 'perro', 640, 610, .8)
        k.balon(880, 640, 40, .5)
        return s.subsurface((110, 40, 1060, 610)).copy()
    clave = ('foto', e.m['id'], e.m['club'], id(e))
    if c.s is None:
        c.pedidos.append(lambda: capa(clave, tomar))
    hoja = U.periodico(c, None, "¡CAMPEONES!", f"{e.m['club']}, {nombre_copa(e)}. El perro no está en la nómina.", e.club)
    if c.s is not None:
        def portada():
            s = hoja.convert_alpha()
            f = pygame.transform.smoothscale(capa(clave, tomar), (676, 389))
            g = pygame.transform.grayscale(f)
            g.set_alpha(120)
            f.blit(g, (0, 0))
            s.blit(f, (42, 251))
            return s
        img = capa(('portada', *clave), portada)
        u = _01((ms - 200) / 900)
        giro, k = _mix(360, -5, _frena(u)), _mix(.12, .7, _frena(u))
        k *= 1 - .11 * tramo(ms, 1740, 700)
        foto_ = capa(clave, tomar)
        if ms < 200:
            c.s.blit(pygame.transform.smoothscale(foto_, (W, H)), (0, 0))
        else:
            r = pygame.transform.rotozoom(img, giro, k)
            sombra = pygame.mask.from_surface(r).to_surface(setcolor=(0, 0, 0, 110), unsetcolor=(0, 0, 0, 0)) if u >= 1 else None
            q = r.get_rect(center=(W // 2, round(346 - 46 * tramo(ms, 1740, 700))))
            if sombra is not None:
                c.s.blit(sombra, q.move(16, 18))
            c.s.blit(r, q)
    c.destello(F + 60, 260)
    c.tono()
    remate(e, c, F + 2000, "Salió hasta el que cuida el parqueadero")


def fuegos(e, c, t):
    """Se fue la gente. Quedan ellos, la copa en el círculo central y el cielo."""
    c.cam((0, 640, 560, .5), (3200, 640, 660, .66), (8000, 640, 668, .7), vaiven=3, sitio=4500)
    c.fondo('estadio_vacio', 'noche', z0=.55, sube=-60, prof=.45)
    c.oscuro(.5)
    a, b = c.uno if sum(c.uno) > 150 else (120, 150, 255), c.dos if sum(c.dos) > 200 else (255, 214, 90)
    c.fuegos(((900, 330, 170, a, 210), (1500, 930, 130, b, 240), (2300, 640, 190, (255, 206, 96), 280), (3000, 210, 150, b, 200), (3300, 1060, 200, a, 230), (4100, 520, 130, (255, 130, 150), 250),
              (4700, 820, 170, a, 270), (5400, 300, 160, (255, 214, 90), 240), (5700, 1000, 140, b, 240), (6500, 640, 160, a, 290), (7300, 380, 150, b, 230), (7600, 900, 170, (255, 214, 90), 250)))
    c.luz(640, 560, 520, (100, 82, 46), .8)
    mira = {**POSES['parado'], 'ca': -30, 'b1': -14}
    brazo, otro = {**POSES['parado'], 'ca': -28, 'b2': 104, 'c2': -6, 'a2': 1}, {**POSES['parado'], 'ca': -28, 'b1': -100, 'c1': 6, 'a1': 1}
    for i, (x, q, p) in enumerate(((190, e.otros[0], brazo), (372, e.otros[1], otro), (930, e.otros[2], mira), (1110, e.dt, {**POSES['cruzado'], 'ca': -24}))):
        def pose(tt, p=p, i=i):
            r = respira(p, i)(tt)
            susto = max(0, 1 - abs(tt - 2400 - i * 70) / 260)
            return {**r, 'ca': r['ca'] - 6 * susto, 'bo': .9 * tramo(tt, 2300, 200) * (1 - tramo(tt, 3000, 400)), 'to': r['to'] - 4 * susto}
        c.actor(q, pose, x, 10, i > 1)
    U.pedestal(c, 640, 150)
    U.copa(c, _codigo(e), 640, 690 - 146, 1.15)
    c.actor(e.p, respira({**POSES['sentado'], 'ca': -26, 'b1': 20, 'c1': 40}, 3), 770, -20)
    c.tono((246, 240, 255), 1.0)
    c.titular(700, "Se fue la gente. Nadie quiso irse a dormir.", hasta=4300)
    remate(e, c, 4500, "Los fuegos artificiales los pagó el tesorero sin preguntar")


# ════════════════════════════════════════════════════════════ en la ciudad
def bus(e, c, t):
    """El descapotable por el centro. Hay que agacharse con los cables."""
    x = _mix(-1500, 640, _frena(_01(t / 1900))) + 14 * math.sin(t / 900)
    CABLE = 3500
    c.cam((0, 500, 668, .52), (1900, 520, 664, .52), (CABLE - 400, 530, 660, .52), (CABLE + 500, 660, 668, .535), (7400, 640, 664, .52), golpes=((1900, 6),), vaiven=6, sitio=4900)
    corre = t * .3
    c.fondo('calle', 'tarde', prof=.12, z0=.56, x0=640 - 200 + corre * .18, sube=30)
    c.luz(640, 250, 760, (96, 56, 20), .8)
    c.publico(c.m(0, 606)[1], .7, .72, 14, 2, detras=False)
    brinco = 5 * abs(math.sin(t / 190)) + 3 * math.sin(t / 77)
    u = _01((t - CABLE + 900) / 1900)                                    # el cable viene de frente y pasa
    xc = _mix(2300, -1000, u)
    piso = 366 + brinco

    def baja(xi):
        """1 cuando el cable le pasa por encima."""
        return _suave(1 - abs(xc - xi) / 420) if abs(xc - xi) < 420 else 0
    lista = ((-470, e.otros[0]), (-270, e.otros[1]), (-50, e.p), (180, e.dt), (390, e.otros[2]))
    for i, (dx, q) in enumerate(lista):
        xi = x + dx
        libre = (lambda tt: {**POSES['alza'], 'ca': -8 + 6 * math.sin(tt / 420), 'to': 3 * math.sin(tt / 520)}) if i == 2 else \
            (lambda tt, i=i: E.intermedia(POSES['brazos'], POSES['euforia'], .5 - .5 * math.cos(tt / 330 + i))) if i == 3 else fiesta(i, 60)
        abajo = {**AGACHA, 'manos': ('abierta', 'abierta')} if i != 2 else {**AGACHA, **{k: ABRAZA[k] for k in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2')}}
        pose = (lambda tt, f=libre, a=abajo, k=baja(xi): E.intermedia(f(tt), a, k) if k > 0 else f(tt))
        p = pose(t)
        if i == 2:
            k = baja(xi)
            mx, my = c.manos(q, p, xi, False, piso, .86)
            U.copa(c, _codigo(e), mx, my + _mix(26, 100, k), .74, 5 * math.sin(t / 260))
        c.actor(q, pose, xi, piso, i > 2, .86, sombra=False)
    U.bus(c, x, "¡CAMPEONES!", brinco, 1.0, x * .9 + corre)
    if c.s is not None and 0 < u < 1:                                    # banderines de lado a lado
        pts = [c.m(xc + (i - 6) * 120, -210 + 26 * math.sin(i * .5) + 22 * (1 - ((i - 6) / 6) ** 2)) for i in range(13)]
        pygame.draw.lines(c.s, TINTA, False, pts, 4)
        for i, (px, py) in enumerate(pts):
            pygame.draw.polygon(c.s, (c.uno, PAPEL, ORO)[i % 3], [(px - 16, py), (px + 16, py), (px, py + 38)])
            pygame.draw.polygon(c.s, TINTA, [(px - 16, py), (px + 16, py), (px, py + 38)], 2)
    c.confeti(-2600, 150)
    c.canon(1900, 20, 560, 1, 60)
    c.canon(5200, 1260, 560, -1, 60)
    c.publico(796, 1.5, 1.35, 28)
    c.tono((255, 246, 238))
    c.titular(700, "Esa noche la ciudad no durmió. El chofer, tampoco.", hasta=CABLE - 500)
    c.globo(CABLE - 400, "¡Cabezas!", (960, 70, 230, 80), (850, 230), CABLE + 500)
    remate(e, c, 4900, "Doce cuadras en cuatro horas. Récord de lentitud del bus")


def _balcon(c: Toma) -> Any:
    """La fachada con su balcón: 1400 × 1000, la puerta en el centro."""
    def crear():
        from alpha_football.ui import muneco as Y
        t = Y.Tinta((2000, 1080), (1, 0, 0, 1, 1000, 1060))
        piedra, sombra = (238, 210, 178), (204, 166, 146)
        t.poli([(-990, -1050), (990, -1050), (990, 0), (-990, 0)], piedra, 0)
        for y in range(-1000, 0, 70):
            t.linea((-990, y), (990, y), sombra, 4)
        for q in (-600, 600, -930, 930):
            t.poli([(q - 60, -1050), (q + 60, -1050), (q + 60, 0), (q - 60, 0)], (250, 228, 200), 6)
        for q in (-370, 370, -765, 765):
            t.poli([(q - 110, -760), (q + 110, -760), (q + 110, -330), (q - 110, -330)], (70, 74, 120), 10)
            t.poli([(q - 96, -746), (q - 6, -746), (q - 6, -344), (q - 96, -344)], (255, 220, 140))
            t.poli([(q + 6, -746), (q + 96, -746), (q + 96, -344), (q + 6, -344)], (255, 206, 116))
            t.poli([(q - 134, -800), (q + 134, -800), (q + 110, -764), (q - 110, -764)], (250, 228, 200), 6)
        t.poli([(-190, -860), (190, -860), (190, -300), (-190, -300)], (60, 50, 80), 12)
        t.poli([(-170, -840), (170, -840), (170, -300), (-170, -300)], (255, 226, 150))
        t.poli([(-230, -910), (230, -910), (194, -864), (-194, -864)], (250, 228, 200), 8)
        return t.s.convert_alpha()
    return c.capa(('fachada',), crear)


def _baranda(c: Toma) -> Any:
    def crear():
        from alpha_football.ui import muneco as Y
        t = Y.Tinta((1500, 330), (1, 0, 0, 1, 750, 20))
        t.poli([(-700, 0), (700, 0), (700, 34), (-700, 34)], (252, 236, 212), 8)
        for i in range(25):
            q = -672 + i * 56
            t.forma([(q - 12, 36, 1), (q + 12, 36, 1), (q + 20, 90), (q + 10, 140, 1), (q - 10, 140, 1), (q - 20, 90)], (246, 222, 192), 5)
        t.poli([(-720, 138), (720, 138), (690, 200), (-690, 200)], (226, 190, 160), 8)
        t.poli([(-300, 30), (300, 30), (300, 190), (0, 236), (-300, 190)], c.uno, 8)
        t.poli([(-300, 84), (300, 84), (300, 124), (-300, 124)], c.dos)
        return Y.filo(t.s, 5)
    return c.capa(('baranda', c.uno, c.dos), crear)


def balcon(e, c, t):
    """La plaza llena, la puerta que se abre y la copa que sale primero."""
    SALE = 1500
    c.cam((0, 640, 860, .7), (900, 640, 840, .72), (SALE + 700, 640, 722, .7, _suave), (3600, 640, 716, .7), (7600, 640, 704, .66), golpes=((SALE + 900, 14),), cabe=_cabe(c, e, e.p, 640, 210, .82, SALE + 650, s=.84))
    c.fondo('calle', 'noche', prof=.2, z0=.7, suave=True)
    c.oscuro(.3)
    a, b = c.uno if sum(c.uno) > 150 else (120, 150, 255), (255, 206, 96)
    c.fuegos(((2700, 150, 130, a, 170), (3500, 1130, 120, b, 180), (4700, 170, 150, b, 180), (5600, 1120, 130, a, 190), (6600, 160, 120, a, 180)))
    c.imagen(_balcon(c), 640, SUELO + 20, 1, 0, 'midbottom')
    abre = tramo(t, SALE - 500, 700)
    c.luz(640, 130, 420, (150, 116, 56), .6 + .4 * abre)
    for lado in (-1, 1):                                                 # las hojas de la puerta
        w = 170 * (1 - abre)
        if w > 3:
            c.poli([(640 + lado * 170, SUELO - 840), (640 + lado * (170 - w), SUELO - 840 + 18 * abre), (640 + lado * (170 - w), SUELO - 300), (640 + lado * 170, SUELO - 300)], (150, 84, 60), 8)
    piso = 210
    for i, (x, q, t0) in enumerate(((190, e.otros[0], 700), (400, e.otros[1], 450), (880, e.otros[2], 450), (1090, e.dt, 700))):
        pose, xf = anda(SALE + t0, SALE + t0 + 900, 640, x, fiesta(i, 46) if q is not e.dt else serie((SALE + 1700, 'brazos'), (SALE + 2400, 'euforia', _rebote), (SALE + 3200, 'brazos'), (SALE + 4000, 'euforia')))
        if t > SALE + t0 - 200:
            c.actor(q, pose, xf, piso, x < 640, .8, sombra=False)
    if t > SALE - 100:
        k = tramo(t, SALE - 100, 700)
        pose = serie((SALE, ABRAZA), (SALE + 750, ABRAZA), (SALE + 1050, POSES['alza'], _rebote), (SALE + 2200, {**POSES['alza'], 'ca': -18}), (SALE + 3400, POSES['alza']), (SALE + 4600, {**POSES['alza'], 'ca': -16}))
        q, s = pose(t), _mix(.62, .84, k)
        arriba = t > SALE + 900
        mx, my = c.manos(e.p, q, 640, False, piso, s)
        if arriba:
            U.copa(c, _codigo(e), mx, my + 22, .82, 4 * math.sin(t / 380))
        c.actor(e.p, pose, 640, piso, False, s, sombra=False)
        if not arriba:
            U.copa(c, _codigo(e), mx, my + 74, .66, 0, .5)
    img = _baranda(c)
    c.imagen(img, 640, SUELO - 250, 1.0, 0)
    c.confeti(SALE + 900, 150)
    c.publico(704, 1.15, .7, 14, 1)
    c.publico(796, 1.5, 1.3, 28)
    c.haces(CALIDO, 4, .22, y0=-.1)
    c.tono((250, 244, 255))
    c.titular(300, "Primero salió la copa. Después, los que la ganaron.", hasta=SALE + 800)
    remate(e, c, 4300, "El discurso duró diez segundos: «¡Gracias!» y se fue la voz")


PUERTA, BAJADA = 520, 13                                     # el alto de la puerta del avión y los escalones hasta la pista


def _escalon(u: float) -> tuple:
    """(alto, medio ancho, escala) de la escalera, vista de frente: u va de la puerta (0) a la pista (1)."""
    return PUERTA * (1 - u), _mix(200, 440, u), _mix(.6, .98, u)


def _baja(p: Any, u: float, activa: bool) -> dict:
    """La pose de quien baja: un pie por escalón."""
    k = u * BAJADA
    alza = math.sin(math.pi * (k % 1)) if activa else 0
    n = 1 + int(k) % 2
    return {**p, f'm{n}': p[f'm{n}'] + 26 * alza, f'r{n}': p[f'r{n}'] + 46 * alza, 'altura': 5 * alza}


def aeropuerto(e, c, t):
    """Aterriza de madrugada, se abre la puerta y lo primero que se asoma es la copa."""
    TOCA, CORTE, ABRE, SALE, ALZA = 800, 1500, 1750, 2100, 3560
    fin = .64                                                # hasta dónde baja el capitán
    grande = e.m.get('talla') in ('gigante', 'grande')
    alto, _w, talla_p = _escalon(fin)
    if t < CORTE:
        c.cam((0, 380, 520, .5), (TOCA, 640, 560, .5), (CORTE, 900, 560, .54), golpes=((TOCA, 12),))
        _llega_el_avion(e, c, t, TOCA)
        c.tono((250, 240, 250))
        c.titular(150, "4:12 de la mañana. En la pista ya no cabía nadie.")
        return
    c.cam((CORTE, 640, 1010, .92), (SALE + 250, 640, 1020, .95), (ALZA - 150, 640, 800, .8), (ALZA + 100, 640, 740, .68, _acelera), (ALZA + 1000, 640, 640, .5, _frena), (7000, 640, 634, .48),
          golpes=((ABRE, 8), (ALZA + 60, 20)), sitio=ALZA + 1300, cabe=_cabe(c, e, e.p, 640, alto, .84, ALZA - 300, s=talla_p))
    _cielo_pista(c, .35)
    _camiones(c, t, ALZA - 500, grande)
    c.imagen(c.capa(('fuselaje', c.uno, c.dos, e.club.nombre), lambda: _fuselaje(c, e.club)), 600, SUELO - 300, 1.25, 0, 'midbottom')
    c.imagen(U.insignia(c, e.club, 240), 1085, SUELO - 745, .78)
    abre = tramo(t, ABRE, 420)
    if c.s is not None:                                      # la puerta corre a un lado y sale la luz de adentro
        c.poli([(540, SUELO - 875), (740, SUELO - 875), (740, SUELO - PUERTA), (540, SUELO - PUERTA)], (255, 226, 150), 9)
        c.poli([(575, SUELO - 850), (705, SUELO - 850), (705, SUELO - PUERTA), (575, SUELO - PUERTA)], (255, 246, 214))
        x0 = 540 + 215 * abre
        c.poli([(x0, SUELO - 875), (x0 + 200, SUELO - 875), (x0 + 200, SUELO - PUERTA), (x0, SUELO - PUERTA)], (238, 242, 252), 9)
        c.poli([(x0 + 72, SUELO - 800), (x0 + 128, SUELO - 800), (x0 + 128, SUELO - 720), (x0 + 72, SUELO - 720)], (110, 160, 220), 6)
    c.luz(640, SUELO - 690, 460, (150, 116, 60), abre * (1 - .5 * tramo(t, ALZA, 500)))
    c.imagen(c.capa(('escalera de frente', c.uno), lambda: _escalera_de_frente(c)), 640, SUELO + 12, 1, 0, 'midbottom')

    def en(u, lado):
        h, medio, s = _escalon(u)
        return 640 + lado * medio * .86, h, s
    alegre = lambda i: cambia(ALZA, respira(('brazos', 'alza', 'puno')[i % 3], i), fiesta(i, 26))
    fila = [(e.arquero, .2, -1), (e.otros[0], .2, 1), (e.otros[1], .5, -1), (e.otros[2], .5, 1), (e.otros[3], .86, -1), (e.dt, .86, 1)]
    gente_ = []
    for i, (p, meta, lado) in enumerate(fila):
        t0 = SALE + 520 + (5 - i) // 2 * 330
        k = _01((t - t0) / (420 + 900 * meta))
        gente_.append((meta * k, p, i, lado, k, t0))
    k = _01((t - SALE) / (ALZA - 260 - SALE))
    gente_.append((fin * k, e.p, -1, 0, k, SALE))
    for u, p, i, lado, k, t0 in sorted(gente_, key=lambda g: g[0]):
        if t < t0:
            continue
        x, h, s = en(u, lado * _suave(_01(k * 2.2)))
        if i >= 0:
            festeja = serie((0, 'brazos'), (ALZA, 'brazos'), (ALZA + 500, 'euforia', _rebote), (ALZA + 1500, 'brazos'), (ALZA + 2400, 'euforia')) if p is e.dt else alegre(i)
            c.actor(p, _baja(festeja(t), u, k < 1), x, h, lado > 0, s, sombra=False, principal=p is e.dt)
            continue
        pose = _baja(serie((SALE, ABRAZA), (ALZA - 220, ABRAZA), (ALZA - 50, {**AGACHA, 'manos': ('puño', 'puño')}), (ALZA + 130, POSES['alza'], _rebote), (ALZA + 1400, {**POSES['alza'], 'ca': -18}),
                           (ALZA + 2600, POSES['alza']))(t), u, k < 1)
        mx, my = c.manos(p, pose, x, False, h, s)
        if t > ALZA - 40:
            c.luz(mx, my - 130, 420, (150, 120, 50), tramo(t, ALZA, 260))
            U.copa(c, _codigo(e), mx, my + 22, .84, 5 * math.sin(t / 330))
        c.actor(p, pose, x, h, False, s, sombra=False)
        if t <= ALZA - 40:
            U.copa(c, _codigo(e), mx, my + 90 * s, .84 * s, 0, .7)
    c.flashes(12 if grande else 7, 420, 700, 520)
    c.confeti(ALZA, 150)
    for lado in (-1, 1):
        c.canon(ALZA + 40, 640 - lado * 520, 690, lado, 60)
        largo = tramo(t, ABRE + 200 + 150 * lado, 500, _rebote)
        c.bandera(640 + lado * (900 if grande else 800), SUELO + 160 - 250 * largo, 330, -lado * 10 + 9 * math.sin(t / 290 + lado), lado, 1.75)
    U.pancarta(c, -20, SUELO + 60 - 170 * tramo(t, ALZA + 300, 600, _rebote), "¡BIENVENIDOS, CAMPEONES!", 640)
    c.publico(742, 1.2, 1.05, 18, 1)
    c.publico(812, 1.45, 1.35, 26, 2 if grande else 1)
    c.destello(CORTE, 320, (255, 246, 214), .9)
    c.destello(ALZA + 60, 380, (255, 246, 214), .8)
    c.tono((252, 242, 250))
    remate(e, c, ALZA + 1300, "En la aduana preguntaron si traían algo que declarar. Y sí")


def _cielo_pista(c: Toma, prof: float) -> None:
    pista = c.capa(('pista',), _pista)
    if c.s is not None:
        horizonte = min(660, c.m(0, SUELO)[1] - 60)
        c.s.fill((52, 44, 110))
        c.s.blit(pista, (round(-160 - (c.cx - 640) * prof * c.z), round(horizonte - 560)))


def _llega_el_avion(e: Any, c: Toma, t: float, toca: float) -> None:
    """La pista de noche: baja con las luces puestas y toca con humo en las ruedas."""
    _cielo_pista(c, .3)
    k = _01(t / toca)
    x = _mix(-900, 420, k) if t < toca else 420 + 900 * _frena(_01((t - toca) / 1500))
    alto = 90 + 620 * (1 - k) ** 1.6
    c.sombra(x, 520, alto)
    for i in range(4):                                       # las ruedas
        cx = x + (-150, -90, -40, 350)[i]
        if c.s is not None:
            for r, color in ((26, TINTA), (11, (190, 196, 210))):
                px, py = c.m(cx, SUELO - alto + 84)
                pygame.draw.circle(c.s, color, (round(px), round(py)), round(r * c.z))
    U.avion(c, x, SUELO - alto - 20, 1.0, 7 * (1 - k))
    for dx, r in ((560, 520), (90, 260)):
        c.luz(x + dx, SUELO - alto - 20, r, (220, 214, 176), .75 + .15 * math.sin(t / 60))
    c.luz(x - 560, SUELO - alto - 260, 90, (255, 60, 60), float(int(t / 160) % 2))
    if t > toca:
        c.humo(300, SUELO - 10, (236, 232, 244), toca, 9, 190, 90)
        c.humo(420, SUELO - 10, (214, 210, 230), toca + 80, 7, 150, 80)
    for i in range(16):                                      # las luces de la pista
        c.luz(-900 + i * 240, SUELO + 90, 70, (90, 170, 255) if i % 2 else (255, 210, 120), .9)
    c.publico(800, 1.3, 1.2, 20)
    c.flashes(7, 560, 700, 460)


def _fuselaje(c: Toma, club: Any) -> pygame.Surface:
    """El costado del avión, del tamaño de verdad frente a la gente: 3000 × 860 del mundo, a 1 : 1,25."""
    w, h, k = 2400, 690, .8
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    arriba, abajo, morro = 24, 640, 2300                     # el borde de arriba, el de abajo y la punta
    medio = (arriba + abajo) / 2
    casco = [(0, arriba), (morro - 520, arriba)] + [(morro - 520 + 520 * math.sin(a), medio - (medio - arriba) * math.cos(a) ** .8) for a in (i * math.pi / 40 for i in range(1, 20))]
    casco += [(morro, medio + 30)] + [(morro - 520 + 520 * math.cos(a), medio + 30 + (abajo - medio - 30) * math.sin(a) ** .8) for a in (i * math.pi / 40 for i in range(1, 20))]
    casco += [(morro - 520, abajo), (0, abajo)]
    piel = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):                                       # la luz de los focos en un cilindro
        u = (y - arriba) / (abajo - arriba)
        tono = _mix(190, 255, _01(u / .3)) if u < .3 else _mix(255, 170, _01((u - .3) / .7))
        color = (tono * .9, tono * _mix(.86, .78, u), tono * _mix(.98, .92, u))
        if u > .74:
            color = [v * _mix(1, .58, (u - .74) / .26) for v in c.uno]
        elif u > .7:
            color = c.dos
        pygame.draw.line(piel, [round(max(0, min(255, v))) for v in color], (0, y), (w, y))
    mascara = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(mascara, (255, 255, 255, 255), casco)
    piel.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    s.blit(piel, (0, 0))
    for x in (330, 760, 1330, 1760):                         # las uniones de la chapa
        pygame.draw.line(s, (188, 194, 212), (x, arriba + 4), (x, abajo - 6), 3)
    for x in range(36, 1960, 92):
        if 1090 < x < 1290 or 1500 < x < 1660:                                   # el sitio del escudo y de la puerta
            continue
        pygame.draw.rect(s, TINTA, (x - 21, 268, 42, 58), border_radius=18)
        pygame.draw.rect(s, (255, 226, 150) if ruido(x) > .35 else (92, 128, 190), (x - 15, 274, 30, 46), border_radius=13)
    pygame.draw.polygon(s, TINTA, [(2030, 176), (2170, 214), (2232, 296), (2040, 296)])
    pygame.draw.polygon(s, (92, 134, 196), [(2042, 188), (2162, 222), (2210, 286), (2050, 286)])
    pygame.draw.polygon(s, (170, 204, 244), [(2050, 192), (2096, 206), (2074, 286), (2052, 286)])
    from alpha_football.ui import manga as M
    M.texto(s, club.nombre.upper(), (1010, 190), 116, 'titulo', c.uno if sum(c.uno) < 420 else TINTA, 'midright', 800, 40)
    pygame.draw.lines(s, TINTA, False, casco, 9)
    return s


def _escalera_de_frente(c: Toma) -> pygame.Surface:
    """La de bajar del avión, mirando hacia nosotros, con alfombra del club."""
    w, h, piso = 960, 700, 688
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    a_y = lambda alto: round(piso - alto)
    for i in range(BAJADA):
        (h0, m0, _s), (h1, m1, _s1) = _escalon(i / BAJADA), _escalon((i + 1) / BAJADA)
        huella = (h0 - h1) * .42
        pygame.draw.polygon(s, (232, 236, 248), [(w / 2 - m0, a_y(h0)), (w / 2 + m0, a_y(h0)), (w / 2 + m1, a_y(h0 - huella)), (w / 2 - m1, a_y(h0 - huella))])
        pygame.draw.rect(s, (148, 156, 184), (w / 2 - m1, a_y(h0 - huella), m1 * 2, a_y(h1) - a_y(h0 - huella) + 1))
        q0, q1 = m0 * .5, m1 * .5
        pygame.draw.polygon(s, c.uno, [(w / 2 - q0, a_y(h0)), (w / 2 + q0, a_y(h0)), (w / 2 + q1, a_y(h0 - huella)), (w / 2 - q1, a_y(h0 - huella))])
        pygame.draw.rect(s, [round(v * .66) for v in c.uno], (w / 2 - q1, a_y(h0 - huella), q1 * 2, a_y(h1) - a_y(h0 - huella) + 1))
        pygame.draw.line(s, TINTA, (w / 2 - m1, a_y(h1)), (w / 2 + m1, a_y(h1)), 4)
    for lado in (-1, 1):
        tubo = [(w / 2 + lado * (_escalon(i / 12)[1] + 8), a_y(_escalon(i / 12)[0] + 150 * _escalon(i / 12)[2])) for i in range(13)]
        for i, (x, y) in enumerate(tubo):
            if i % 3 == 0:
                pygame.draw.line(s, TINTA, (x, y), (x, a_y(_escalon(i / 12)[0])), 12)
                pygame.draw.line(s, (240, 244, 252), (x, y), (x, a_y(_escalon(i / 12)[0])), 5)
        pygame.draw.lines(s, TINTA, False, tubo, 20)
        pygame.draw.lines(s, (255, 208, 60), False, tubo, 10)
    return s


def _camiones(c: Toma, t: float, desde: float, dos: bool) -> None:
    """El saludo de los bomberos: arcos de agua por encima del avión."""
    def crear():
        s = pygame.Surface((640, 330), pygame.SRCALPHA)
        rojo, hondo = (222, 40, 44), (150, 20, 34)
        pygame.draw.rect(s, TINTA, (6, 60, 628, 220), border_radius=26)
        pygame.draw.rect(s, rojo, (14, 68, 612, 204), border_radius=20)
        pygame.draw.rect(s, hondo, (14, 206, 612, 66), border_radius=16)
        pygame.draw.rect(s, PAPEL, (14, 188, 612, 20))
        for x, an in ((456, 74), (544, 66)):
            pygame.draw.rect(s, TINTA, (x, 88, an, 84), border_radius=10)
            pygame.draw.rect(s, (130, 184, 236), (x + 7, 95, an - 14, 70), border_radius=6)
        for x in range(40, 430, 96):
            pygame.draw.rect(s, TINTA, (x, 92, 82, 80), border_radius=8)
            pygame.draw.rect(s, (206, 212, 226), (x + 6, 98, 70, 68), border_radius=5)
        pygame.draw.rect(s, TINTA, (180, 20, 130, 46), border_radius=10)
        pygame.draw.rect(s, (200, 206, 222), (188, 27, 114, 34), border_radius=7)
        pygame.draw.rect(s, TINTA, (468, 40, 110, 26), border_radius=8)
        for x in (118, 250, 508):
            for r, color in ((54, TINTA), (28, (196, 202, 216)), (12, TINTA)):
                pygame.draw.circle(s, color, (x, 274), r)
        return s
    for lado in (-1, 1) if dos else (1,):
        x = 640 + lado * 1010
        img = c.capa(('bomberos', lado), lambda lado=lado: pygame.transform.flip(crear(), lado > 0, False))
        c.sombra(x, 330)
        c.imagen(img, x, SUELO + 10, 1.15, 0, 'midbottom')
        c.luz(x - lado * 230, SUELO - 340, 260, (255, 50, 50) if int(t / 190 + lado) % 2 else (70, 110, 255), .9)
        k = tramo(t, desde, 700, lambda u: u)
        if c.s is None or k <= 0:
            continue
        x0, x1 = x + lado * 70, 640 + lado * 130              # del cañón al centro, por encima de todo
        for chorro in range(3):
            cima = 1230 + chorro * 70
            punto = lambda u: (_mix(x0, x1 - lado * chorro * 60, u), SUELO - 330 - (cima - 330) * 4 * u * (1 - u) * (1 if u < .5 else 1) - 420 * u * u)
            pts = [c.m(*punto(i / 20 * k)) for i in range(21)]
            pygame.draw.lines(c.s, (150, 200, 244), False, pts, max(2, round((26 - chorro * 7) * c.z)))
            pygame.draw.lines(c.s, (236, 248, 255), False, pts, max(1, round((10 - chorro * 2) * c.z)))
            for i in range(26):                              # las gotas que se sueltan
                u = (i / 26 + t / 1500) % 1 * k
                gx, gy = punto(u)
                cae = 30 + 190 * u * ruido(i + chorro * 30)
                px, py = c.m(gx + 40 * (ruido(i * 3 + chorro) - .5), gy + cae)
                pygame.draw.circle(c.s, (214, 236, 255), (round(px), round(py)), max(1, round((5 + 7 * ruido(i)) * c.z)))


def _pista() -> pygame.Surface:
    s = pygame.Surface((1500, 860))
    arriba, medio, abajo = (52, 44, 110), (232, 120, 110), (255, 200, 130)
    for y in range(500):
        u = y / 500
        a, b, k = (arriba, medio, u / .7) if u < .7 else (medio, abajo, (u - .7) / .3)
        pygame.draw.line(s, [round(p + (q - p) * k) for p, q in zip(a, b)], (0, y), (1500, y))
    for i in range(16):                                                  # la ciudad a lo lejos y la torre de control
        x, h = i * 98 - 20, 40 + ruido(i + 3) * 90
        pygame.draw.rect(s, (70, 48, 104), (x, 500 - h, 80, h))
        for j in range(4):
            if ruido(i * 4 + j) > .4:
                pygame.draw.rect(s, (255, 220, 130), (x + 10 + j * 17, 512 - h, 8, 10))
    pygame.draw.polygon(s, (54, 40, 90), [(1180, 500), (1196, 330), (1236, 330), (1252, 500)])
    pygame.draw.polygon(s, (54, 40, 90), [(1160, 332), (1174, 280), (1258, 280), (1272, 332)])
    pygame.draw.polygon(s, (255, 226, 150), [(1172, 322), (1180, 292), (1252, 292), (1260, 322)])
    pygame.draw.rect(s, (92, 88, 128), (0, 500, 1500, 360))
    for i in range(12):
        pygame.draw.rect(s, (255, 236, 170), (i * 130, 560, 70, 9))
        pygame.draw.circle(s, (120, 200, 255), (i * 130 + 100, 512), 5)
    pygame.draw.rect(s, (112, 106, 146), (0, 640, 1500, 220))
    return s


def asado(e, c, t):
    """La copa terminó de ensaladera."""
    ROBA = 3300
    c.cam((0, 660, 720, .82), (1500, 640, 660, .66), (ROBA, 700, 655, .66), (ROBA + 1500, 700, 650, .64), (7200, 640, 645, .62), sitio=4900)
    c.fondo('entrenamiento', 'tarde', z0=.66, sube=10)
    c.luz(300, 160, 620, (110, 62, 24), .8)
    if c.s is not None:                                                  # bombillos colgados
        pts = [c.m(-300 + i * 160, -140 + 60 * math.sin(i * math.pi / 3) ** 2) for i in range(13)]
        pygame.draw.lines(c.s, TINTA, False, pts, 3)
    for i in range(13):
        c.luz(-300 + i * 160, -120 + 60 * math.sin(i * math.pi / 3) ** 2, 90, (255, 206, 110), .8 + .2 * math.sin(t / 300 + i))
    c.actor(e.otros[0], fiesta(1, 60), 60, 34)
    c.actor(e.otros[1], cambia(ROBA + 200, respira('brazos', 1), lambda q: {**POSES['senala'], 'bo': 1, 'ca': 6 * math.sin(q / 110)}), 1130, 34, True)
    # la parrilla
    c.humo(300, 470, (214, 206, 214), -4000, 8, 560, 90)
    chef = E._pose(pies=(-54, 56, 4), to=10, gi=30, ca=14, b1=-10, c1=30, b2=62, c2=34, manos=('puño', 'puño'))
    c.actor(e.dt, lambda q: {**chef, 'b2': 62 + 14 * math.sin(q / 170), 'c2': 34 + 16 * math.sin(q / 170 + 1), 'ca': 14 + 5 * math.sin(q / 500)}, 160)
    c.imagen(c.capa(('parrilla',), _parrilla), 330, SUELO + 8, .5, 0, 'midbottom')
    c.luz(330, 520, 170, (190, 80, 20), .7 + .25 * math.sin(t / 90))
    # la mesa y la ensalada
    c.actor(e.p, lambda q: {**OFRECE, 'b1': 48 + 10 * math.sin(q / 210), 'b2': 54 - 10 * math.sin(q / 210), 'ca': 12, 'bo': .6 + .4 * math.sin(q / 240)}, 610)
    c.actor(e.p_joven, respira({**POSES['da_la_mano'], 'ca': 12}, 6), 1010, 0, True)
    U.mesa(c, 800, .92)
    U.copa(c, _codigo(e), 800, 690 - 138, 1.05, 2 * math.sin(t / 210), .7)
    alto = U.alto_copa(_codigo(e)) * 1.05
    for i in range(9):                                                   # hojas y tomates que saltan al revolver
        u = (t / 620 + i / 9) % 1
        x, y = 800 + math.sin(i * 2.4) * 56 + (ruido(i) - .5) * 40 * u, 690 - 138 - alto + 14 - (90 + ruido(i + 5) * 60) * 4 * u * (1 - u)
        if c.s is not None:
            px, py = c.m(x, y)
            r = (13 if i % 3 else 11) * c.z
            pygame.draw.circle(c.s, TINTA, (px, py), r + 3)
            pygame.draw.circle(c.s, (110, 200, 84) if i % 3 else (238, 70, 56), (px, py), r)
    # el perro hace su parte
    if t > ROBA:
        xp = _mix(-560, 2200, _01((t - ROBA) / 2300))
        U.cosa(c, 'perro', xp, 650 - abs(math.sin(t / 95)) * 34, .95)
        c.imagen(c.capa(('chorizo',), _chorizo), xp + 236, 590 - abs(math.sin(t / 95)) * 34, .7, 8 * math.sin(t / 90))
    c.confeti(-1500, 60)
    c.tono((255, 244, 232))
    c.titular(500, "La copa no cabía en la vitrina. En la mesa, sí.", hasta=ROBA + 300)
    c.globo(ROBA + 450, "¡El chorizo! ¡Agárrenlo!", (900, 84, 330, 84), (980, 230), ROBA + 2300)
    remate(e, c, 4900, "Salió con sal, limón y un poquito de gloria")


def _parrilla() -> pygame.Surface:
    from alpha_football.ui import muneco as Y
    t = Y.Tinta((560, 500), (2, 0, 0, 2, 280, 480))
    for q in (-90, 90):
        t.linea((q * .6, -110), (q, 0), TINTA, 12)
    t.forma([(-120, -150, 1), (120, -150, 1), (84, -92), (0, -78), (-84, -92)], (70, 66, 84), 7)
    t.poli([(-126, -160), (126, -160), (126, -146), (-126, -146)], (196, 200, 214), 5)
    for i in range(5):
        t.forma([(-100 + i * 44, -178), (-84 + i * 44, -184), (-66 + i * 44, -176), (-70 + i * 44, -162), (-96 + i * 44, -162)], (178, 78, 50), 5)
    return Y.filo(t.s, 6)


def _chorizo() -> pygame.Surface:
    from alpha_football.ui import muneco as Y
    t = Y.Tinta((260, 110), (1, 0, 0, 1, 130, 55))
    for i in range(4):
        t.elipse(-84 + i * 56, 6 * (-1) ** i, 32, 19, TINTA)
        t.elipse(-84 + i * 56, 6 * (-1) ** i, 26, 13, (206, 84, 52))
    return Y.filo(t.s, 4)


ESCENAS = {
    'podio': (podio, 6400, 1800, 'tinta'), 'manteo': (manteo, 6400, 900, 'tinta'), 'vuelta': (vuelta, 6400, 300, 'barrido'), 'travesano': (travesano, 8000, 5250, 'tinta'),
    'casi_cae': (casi_cae, 7600, 4800, 'tinta'), 'relevo': (relevo, 8500, 4840, 'tinta'), 'invasion': (invasion, 7000, 1500, 'barrido'), 'vestuario': (vestuario, 6800, 1100, 'tinta'),
    'foto': (foto, 6600, None, 'tinta'), 'fuegos': (fuegos, 7400, None, 'tinta'), 'bus': (bus, 7000, 1900, 'barrido'), 'balcon': (balcon, 7000, 2550, 'tinta'),
    'aeropuerto': (aeropuerto, 7000, 3560, 'tinta'), 'asado': (asado, 6800, None, 'tinta'),
}
_ = (ALTO, H)
