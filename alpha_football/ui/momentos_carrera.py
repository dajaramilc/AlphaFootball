# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO QUE PASA EN UNA CARRERA
Ascenso, descenso, fichaje, debut, cifras redondas, la despedida de una leyenda y tu llegada a otro club. Cada uno tiene dos
versiones con escenas distintas; cuál toca lo decide momentos.py.
"""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import pygame

from alpha_football import momentos as MO
from alpha_football.ui import esqueleto as E, gol_animado as G, manga as M, momentos_color as C, momentos_utileria as U, muneco as Y, personajes as PJ, vinetas as V
from alpha_football.ui.esqueleto import POSES, corriendo
from alpha_football.ui.gol_animado import _01, _acelera, _frena, _mix, _rebote, _suave
from alpha_football.ui.momentos_campeon import AGACHA, OFRECE, _arco, _hincha, _pista, _vallas
from alpha_football.ui.momentos_color import gente
from alpha_football.ui.momentos_motor import CALIDO, ORO, PAPEL, SUELO, TINTA, H, W, anda, cambia, capa, fiesta, habla, lento, paso, respira, ruido, serie, tramo

APAGADO = (74, 82, 120)
SALUDA = {**POSES['pose'], 'b2': 150, 'c2': 20, 'a2': 1, 'manos': ('puño', 'abierta'), 'ca': -8}
APLAUDE = {**OFRECE, 'to': 2, 'gi': 16, 'ca': -4, 'b1': 40, 'c1': 60, 'b2': 46, 'c2': 58}
CUELGA = {**POSES['parado'], 'b2': 120, 'c2': 20, 'a2': 1, 'ca': -14}


# las manos a la altura del pecho, con algo colgado de ellas
SOSTIENE = E._pose(pies=(-50, 52, 2.5), gi=14, ca=4, a1=1, a2=1, mano1=(-62, -128, 1), mano2=(66, -128, -1), manos=('puño', 'puño'), delante=True)


# ════════════════════════════════════════════════════════════ ayudas
def _puno(c, p: Any, giro: float, lejos: bool):
    """El puño de esa persona, suelto, para ponerlo encima de lo que agarra."""
    g = round(giro / 15) * 15

    def pintar(t):
        with PJ.con_paleta(p.paleta):
            Y._mano(t, 'puño', 0, 0, E.LEJOS if lejos else .98, g, PJ.PIELES[p.rasgos['piel']], Y.pulgar(g, lejos))
    return U._lamina(c, ('puño', p.clave, g, lejos), 130, 130, pintar, 0, 65, 65)


@lru_cache(maxsize=256)
def _sujeta(ancho: int, alto: int, ca: int = 0) -> dict:
    """Las dos manos a `ancho` del centro y a esa altura de la cadera, con los codos hacia fuera: lo que cargan no se les suelta al subir."""
    def con(l1, l2):
        return E._pose(pies=(-50, 52, 2.5), gi=14, ca=ca, a1=1, a2=1, mano1=(-ancho, -alto, l1), mano2=(ancho + 3, -alto, l2), manos=('puño', 'puño'), delante=alto < 230)
    a, b = con(1, -1), con(-1, 1)
    ha, hb = E.esqueleto(a), E.esqueleto(b)
    i, d = a if ha['codo1'][0] < hb['codo1'][0] else b, a if ha['codo2'][0] > hb['codo2'][0] else b
    return {**a, 'b1': i['b1'], 'c1': i['c1'], 'b2': d['b2'], 'c2': d['c2'], 'tras': alto >= 230}


def _levanta(desde: float, dura: float, ancho: int, abajo: float, arriba: float, ca: tuple = (0, -8)):
    """pose(t): sube las manos en línea recta entre esas dos alturas."""
    def pose(t):
        u = tramo(t, desde, dura)
        return _sujeta(ancho, round(_mix(abajo, arriba, u) / 4) * 4, round(_mix(*ca, u)))
    return pose


def agarra(c, p: Any, pose: dict, x: float, sube: float = 0, espejo: bool = False, s: float = 1.0, cuales: tuple = (1, 2)) -> None:
    """Los puños otra vez, por encima de lo que se acaba de pintar: así la mano se cierra sobre la cosa y no detrás."""
    for i in cuales:
        img = _puno(c, p, 90 - pose[f'b{i}'] - pose[f'c{i}'], i == 2)
        if img is not None:
            c.imagen(pygame.transform.flip(img, True, False) if espejo else img, *c.parte(p, pose, f'mano{i}', x, espejo, sube, s), s * Y.ALTO / U._AB)


def _colgada(c, e: Any, mx: float, my: float, s: float, nombre: str, dorsal: Any, giro: float = 0) -> None:
    """La camiseta tomada de los hombros: las manos quedan en (mx, my)."""
    _camiseta(c, e, mx, my + 168 * s, s, giro, nombre, dorsal)


def _aplaude(i: int = 0):
    def pose(t):
        k = .5 + .5 * math.sin(t / 82 + i * 1.7)
        return {**APLAUDE, 'b1': 36 + 14 * k, 'b2': 58 - 14 * k, 'ca': -4 + 4 * math.sin(t / 500 + i)}
    return pose


def _saluda(t):
    return {**SALUDA, 'b2': 150 + 16 * math.sin(t / 170), 'c2': 20 - 12 * math.sin(t / 170)}


def _dorsal(e: Any) -> Any:
    return e.dorsal


def _balon(c, x: float, y: float, giro: float = 0, s: float = 1.0) -> None:
    U.cosa(c, 'balon', x, y, s, giro)


def _numero(c, n: Any, x: float, y: float, s: float = 1.0) -> None:
    """La cifra gigante, en la pantalla."""
    img = c.cifra(n)
    if img is None or s <= .02:
        return
    s *= min(1.0, 1000 / img.get_width())
    r = img if abs(s - 1) < .004 else pygame.transform.smoothscale(img, (round(img.get_width() * s), round(img.get_height() * s)))
    c.s.blit(r, r.get_rect(center=(round(x), round(y))))


def _camiseta(c, e: Any, x: float, y: float, s: float, giro: float = 0, nombre: str = '', dorsal: Any = '') -> None:
    """La camiseta de espaldas, en el mundo."""
    c.imagen(U.camiseta(c, e.club, nombre, dorsal, 460), x, y, s, giro)


# ════════════════════════════════════════════════════════════ ascenso
def _final_ascenso(e, c, desde: float) -> None:
    c.cinta(desde, f"{e.m['club']} es de primera", "Los rivales nuevos ya preguntan dónde queda el estadio.")


def asc_escalon(e, c, t):
    """De un escalón al otro, hasta arriba, donde dice PRIMERA."""
    SALTOS, ARRIBA_ = (900, 1650, 2400), 2900
    alturas, bordes = (0, 110, 230, 350), (120, 430, 760, 1210)
    c.cam((0, 200, 668, .72), (900, 330, 668, .62), (2400, 800, 690, .56), (3100, 1060, 690, .54), (4300, 1000, 676, .5, _suave), (5800, 1000, 668, .49), golpes=((ARRIBA_ + 60, 18),))
    c.fondo('estadio_vacio', 'alba', z0=.7, x0=700, sube=20)
    c.haces(CALIDO, 5, .28)
    c.luz(1230, -40, 700, (120, 86, 40), tramo(t, 1500, 1200))
    if t > ARRIBA_:
        c.rayos(1230, 60, (110, 80, 36), 16, tramo(t, ARRIBA_, 300) * .7)
        c.flashes(12, 40, 330)
    U.podio(c, 1250, 760, 350, "PRIMERA")
    U.podio(c, 760, 300, 230)
    U.podio(c, 430, 300, 110, "SEGUNDA")

    def trepa(i, fin):
        T = [s + i * 330 for s in SALTOS]
        xs = (120 - i * 150, 430, 760, fin)

        def donde(q):
            if q < T[0]:
                return _mix(xs[0] - 260, xs[0], _01(q / T[0])), 0, None
            for k, s in enumerate(T):
                u = (q - s) / 480
                if q < s:
                    return xs[k], alturas[k], None
                if u < 1:
                    return _mix(xs[k], xs[k + 1], u), _mix(alturas[k], alturas[k + 1], u) + 520 * u * (1 - u), u
            return fin, alturas[3], None

        def pose(q):
            x, _y, u = donde(q)
            if q < T[0]:
                return E.intermedia(corriendo((x + 900) / 896 % 1, to=12, bo=.6), AGACHA, _suave((q - T[0] + 160) / 160))
            if u is not None:
                return E.intermedia(AGACHA, {**POSES['salto'], 'altura': 0}, _frena(u / .35)) if u < .6 else E.intermedia({**POSES['salto'], 'altura': 0}, AGACHA, _suave((u - .6) / .4))
            if q > T[2] + 480:
                return cambia(T[2] + 480, lambda _q: AGACHA, fiesta(i, 80))(q)
            return AGACHA
        return donde, pose
    for i, (q, fin) in reversed(tuple(enumerate(((e.p, 1330), (e.otros[0], 1160), (e.dt, 1500), (e.otros[1], 1010))))):
        donde, pose = trepa(i, fin)
        x, y, _u = donde(t)
        c.actor(q, pose, x, y, sombra=False)
    c.confeti(ARRIBA_, 130)
    c.canon(ARRIBA_, 40, 640, 1, 60)
    c.canon(ARRIBA_ + 60, 1240, 640, -1, 60)
    c.publico(792, 1.4, 1.3, 26, desde=ARRIBA_ - 200)
    c.tono()
    c.titular(300, "Un escalón a la vez. El último, de un brinco.", hasta=ARRIBA_ - 100)
    c.estampa("¡ASCENSO!", (320, 300), 4100, 128, -4, ancho=600)


def _hoja_segunda() -> pygame.Surface:
    from alpha_football.ui import manga as M
    s = pygame.Surface((900, 620), pygame.SRCALPHA)
    s.fill((250, 244, 226))
    for i in range(9):
        pygame.draw.line(s, (226, 216, 190), (0, i * 70 + 30), (900, i * 70 + 18), 3)
    M.texto(s, "SEGUNDA", (450, 320), 190, 'titulo', (96, 100, 130), 'center', 820)
    pygame.draw.rect(s, TINTA, s.get_rect(), 10)
    return s


def asc_bus(e, c, t):
    """El bus del ascenso atraviesa la categoría de lado a lado. Literalmente."""
    ROMPE = 1500
    x = _mix(-1500, 640, _frena(_01(t / 2300))) + 12 * math.sin(t / 900)
    c.cam((0, 560, 664, .54), (ROMPE, 600, 660, .54), (6400, 640, 660, .53), golpes=((ROMPE, 26),), vaiven=6, sitio=4300)
    corre = t * .3
    c.fondo('calle', 'dia', prof=.12, z0=.56, x0=440 + corre * .18, sube=30)
    c.publico(c.m(0, 606)[1], .7, .72, 14, 2, detras=False)
    brinco = 5 * abs(math.sin(t / 190)) + 3 * math.sin(t / 77)
    piso = 366 + brinco
    for i, (dx, q) in enumerate(((-470, e.otros[0]), (-270, e.otros[1]), (-50, e.p), (180, e.dt), (390, e.otros[2]))):
        libre = cambia(ROMPE + 100, lambda q_, i=i: POSES['euforia' if i % 2 else 'brazos'], fiesta(i, 60)) if q is not e.dt else serie((0, 'senala'), (ROMPE, 'senala'), (ROMPE + 400, 'alza', _rebote), (3400, 'brazos'), (4600, 'alza'))
        c.actor(q, libre, x + dx, piso, i > 2, .86, sombra=False)
    U.bus(c, x, "¡DE PRIMERA!", brinco, 1.0, x * .9 + corre)
    hoja = c.capa(('hoja segunda',), _hoja_segunda)
    if hoja is not None:
        u = (t - ROMPE) / 1100
        if u < 0:                                                        # el papel tiembla antes de que lo rompan
            c.imagen(hoja, 640, 250, 1.12, 1.2 * math.sin(t / 90) * _01(t / ROMPE))
        elif u < 1:
            for k in range(6):                                           # y sale en pedazos
                q = c.capa(('hoja segunda', k), lambda k=k: _hoja_segunda().subsurface((k % 3 * 300, k // 3 * 310, 300, 310)).copy())
                lx, ly = k % 3 - 1, k // 3 - .5
                c.imagen(q, 640 + lx * 336 + (lx * 700 + 420) * _frena(u), 250 + ly * 340 - 520 * u + 1500 * u * u + ly * 160 * u, 1.12, (lx * 2 + ly + .4) * 170 * u)
    c.golpe(640, 200, t - ROMPE, 420)
    c.confeti(ROMPE, 150)
    c.canon(ROMPE + 60, 20, 560, 1, 60)
    c.canon(ROMPE + 90, 1260, 560, -1, 60)
    c.publico(796, 1.5, 1.35, 28)
    c.destello(ROMPE, 360, fuerza=.8)
    c.tono((255, 250, 240))
    c.estampa("¡ASCENSO!", (W // 2, 590), ROMPE + 500, 124, -2, hasta=4150)
    _final_ascenso(e, c, 4300)


def asc_hombros(e, c, t):
    """El técnico no tocó el piso desde el pitazo hasta la madrugada."""
    SUBE, v = 900, .16
    x = 420 + max(0, t - SUBE - 500) * v
    c.cam((0, 440, 668, .6), (SUBE, 460, 668, .6), (SUBE + 900, 520, 668, .58), (5800, 1000, 664, .56), golpes=((SUBE + 200, 12),), vaiven=9)
    c.fondo('tribuna_dia', 'tarde', prof=.22, z0=.6, x0=800, sube=20)
    c.haces((255, 200, 130), 4, .26)
    for i, hx in enumerate((-300, 200, 700, 1200, 1700)):
        c.humo(hx, 660, c.uno if i % 2 else ORO, -1500 + i * 230, 7, 560, 140)
    for i, dx in ((0, -330), (3, 390)):                                   # los que van abriendo paso
        q = _hincha(e, i)
        p = c.actor(q, lambda tt, i=i: {**(paso((x - 420) + i * 90) if tt > SUBE + 500 else POSES['pose']), 'b2': 150 + 12 * math.sin(tt / 240), 'c2': 14, 'a2': 1, 'bo': 1}, x + dx, 46)
        mx, my = c.parte(q, p, 'mano2', x + dx, False, 46)
        c.bandera(mx, my, 280, -16 + 14 * math.sin(t / 290 + i), i, .85)
    k = tramo(t, SUBE - 100, 520, _rebote)
    anda_ = max(0, x - 420)
    vaiven = 14 * math.sin(anda_ / 64)
    monta = serie((0, 'pose'), (SUBE - 260, 'pose'), (SUBE - 60, AGACHA), (SUBE + 260, 'a_hombros', _rebote), (2600, 'a_hombros'), (2900, {**POSES['a_hombros'], 'b2': 160, 'c2': 10}, _rebote), (3700, {**POSES['a_hombros'], 'b1': -160, 'c1': -10}), (4600, 'a_hombros'))

    def carga(lado):
        def pose(tt):
            b = paso(max(0, 420 + max(0, tt - SUBE - 500) * v - 420) + (100 if lado > 0 else 0)) if tt > SUBE + 500 else {**POSES['parado'], 'to': 10 * (tt < SUBE)}
            return {**b, 'bo': 1, ('b2' if lado < 0 else 'b1'): (120 if lado < 0 else -120), ('c2' if lado < 0 else 'c1'): (30 if lado < 0 else -30), ('a2' if lado < 0 else 'a1'): 1}
        return pose
    c.actor(e.otros[0], carga(1), x + 86, 14)
    c.actor(e.dt, monta, x, (250 + vaiven * .5) * k, sombra=k < .3)
    c.actor(e.p, carga(-1), x - 86)
    c.confeti(-1500, 140)
    c.publico(792, 1.4, 1.35, 28)
    c.tono((255, 246, 236))
    c.titular(1700, "El técnico no tocó el piso desde el pitazo hasta la madrugada.", y=626, hasta=3850)
    c.estampa("¡ASCENSO!", (W // 2, 580), 4100, 128, 2)


def asc_puerta(e, c, t):
    """La puerta de primera llevaba años con llave. Alguien trajo los guayos."""
    PATEA, ABRE = 1300, 1560
    abre = _rebote(_01((t - ABRE) / 620))
    c.cam((0, 560, 676, .64), (PATEA, 620, 676, .66), (ABRE + 700, 700, 664, .62, _frena), (6400, 720, 660, .6), golpes=((ABRE, 30),), sitio=4700)
    c.fondo('callejon', 'fiesta', z0=.7, x0=700)
    c.poli([(330, -300), (1270, -300), (1270, SUELO - 10), (330, SUELO - 10)], (92, 84, 130), 10)
    c.poli([(480, -96), (1120, -96), (1120, SUELO - 10), (480, SUELO - 10)], TINTA, 0)
    if abre > .02:
        c.poli([(500, -76), (1100, -76), (1100, SUELO - 10), (500, SUELO - 10)], (255, 246, 208), 0)
        c.rayos(800, 300, (96, 74, 38), 18, _01(abre))
        c.luz(800, 320, 620, (180, 150, 90), _01(abre))
    for lado in (-1, 1):
        w = 300 * max(0, 1 - abre * .86)
        borde = 800 + lado * 300
        c.poli([(borde, -76), (borde - lado * w, -76 + 46 * _01(abre)), (borde - lado * w, SUELO - 10 + 20 * _01(abre)), (borde, SUELO - 10)], c.uno, 8)
        if t < ABRE:
            c.poli([(borde - lado * 40, -30), (borde - lado * 260, -30), (borde - lado * 260, 260), (borde - lado * 40, 260)], tuple(round(v * .82) for v in c.uno), 6)
            c.poli([(borde - lado * 40, 310), (borde - lado * 260, 310), (borde - lado * 260, 640), (borde - lado * 40, 640)], tuple(round(v * .82) for v in c.uno), 6)
    c.imagen(U.rotulo(c, "PRIMERA DIVISIÓN", 74, ORO, TINTA, 8), 800, -190)
    if t < ABRE:
        c.poli([(766, 300), (834, 300), (834, 372), (766, 372)], ORO, 7)
    pose, xf = anda(0, PATEA - 200, -160, 520, serie((PATEA - 200, 'pose'), (PATEA - 60, G.ARMADO), (PATEA + 120, G.ARMADO), (ABRE, 'zapatazo', _acelera), (ABRE + 500, 'zapatazo'), (ABRE + 900, G.ALZA_PUNO, _rebote), (ABRE + 1900, 'brazos')), True)
    for i, x in enumerate((300, 960, 1130, 130)):
        q = e.otros[i] if i != 1 else e.dt
        p2, x2 = anda(ABRE + 350 + i * 120, ABRE + 1250 + i * 120, -300 - i * 130, x, fiesta(i, 80), True)
        if t > ABRE + 350:
            c.actor(q, p2, x2, 26)
    if t < ABRE + 1100:
        c.actor(e.p, pose, xf)
    else:
        c.actor(e.p, fiesta(4, 90) if t > ABRE + 1600 else cambia(ABRE + 1100, pose, fiesta(4, 90), 500), _mix(520, 640, tramo(t, ABRE + 1100, 500)))
    c.golpe(790, 320, t - ABRE, 380)
    c.polvo(800, 690, t - ABRE, 24, 1000)
    c.confeti(ABRE + 200, 140)
    c.canon(ABRE + 700, 30, 640, 1, 60)
    c.publico(794, 1.4, 1.3, 26, desde=ABRE + 900)
    c.destello(ABRE, 420)
    c.tono()
    c.titular(300, "Años tocando esa puerta. Hoy nadie tocó.", hasta=ABRE + 900)
    c.estampa("¡PUM!", (250, 200), ABRE + 60, 120, -8, hasta=ABRE + 1000)
    _final_ascenso(e, c, 4700)


# ════════════════════════════════════════════════════════════ descenso
def _final_descenso(c, desde: float) -> None:
    c.cinta(desde, "De aquí también se vuelve", "Y cuando se vuelve, la gente se acuerda de quién se quedó.")


def desc_lluvia(e, c, t):
    """El pitazo final, la lluvia y el que se queda de pie."""
    c.cam((0, 240, 668, .74), (3000, 760, 672, .74), (5800, 660, 664, .62))
    c.fondo('estadio_vacio', 'gris', z0=.74, x0=640, sube=20)
    c.oscuro(.16)
    c.luz(640, 60, 620, (60, 76, 110), .8)
    c.actor(e.otros[0], serie((0, 'lamento'), (900, 'lamento'), (1700, 'abatido')), 60, 40)
    c.actor(e.otros[1], serie((0, 'parado'), (300, 'parado'), (1000, {**POSES['rodillas'], 'ca': 34, 'bo': 0, 'b1': -14, 'c1': 6, 'b2': 14, 'c2': -6, 'to': 16}, _acelera), (6000, {**POSES['rodillas'], 'ca': 40, 'bo': 0, 'b1': -14, 'c1': 6, 'b2': 14, 'c2': -6, 'to': 20})), 330, 10)
    c.actor(e.arquero, respira({**POSES['abatido'], 'ca': 30}, 3, 1.4), 1130, 36, True)
    c.actor(e.p, serie((0, 'protesta'), (600, 'protesta'), (1400, 'lamento'), (2600, 'lamento'), (3500, 'abatido'), (4500, {**POSES['parado'], 'ca': -10})), 690)
    pose, x = anda(2500, 4200, 1500, 910, serie((4200, 'parado'), (4600, OFRECE), (5400, {**OFRECE, 'b1': 40, 'ca': 0})))
    if t > 2400:
        c.actor(e.dt, pose, x, 0, True)
    c.lluvia(110)
    c.tono((214, 226, 250), 1.1)
    c.titular(300, "El pitazo final sonó más fuerte que nunca.")
    c.estampa("A LA SEGUNDA", (W // 2, 590), 2500, 108, -2, APAGADO, hasta=5000)


def desc_tunel(e, c, t):
    """Se van de a uno. El último se devuelve por el balón."""
    VUELVE = 2900
    c.cam((0, 640, 640, .64), (VUELVE, 640, 660, .74), (VUELVE + 1500, 640, 664, .72), (6800, 640, 660, .7), sitio=4500)
    c.fondo('tunel', 'gris', z0=.68, sube=20)
    c.luz(640, 300, 460, (120, 130, 150), .8)
    lista = []
    for i, x in enumerate((420, 860, 540, 740)):                          # se achican hacia la luz
        u = _01((t - 200 - i * 330) / 2600)
        if 0 <= u < 1:
            s = _mix(.95, .34, _frena(u))
            q = {**POSES['aleja'], 'ca': 20, 'to': 2 * math.sin(t / 210 + i), 'm1': POSES['aleja']['m1'] + 8 * math.sin(t / 210 + i), 'm2': POSES['aleja']['m2'] - 8 * math.sin(t / 210 + i)}
            lista.append((e.otros[i], q, _mix(x, 640, _suave(u)), 250 * _frena(u), s))
    for q, pose, x, sube, s in reversed(lista):
        c.muneco(q, pose, x, sube, False, s, principal=False)
    c.oscuro(.42 * (1 - tramo(t, VUELVE, 900)))
    c.luz(640, 330, 520, (90, 84, 60), tramo(t, VUELVE, 900))
    if t < VUELVE + 1500:
        _balon(c, 800, 672)
    pose = serie((0, respira({**POSES['parado'], 'ca': 26})), (VUELVE, {**POSES['parado'], 'ca': 26}), (VUELVE + 500, {**POSES['parado'], 'ca': 4}), (VUELVE + 1050, {**AGACHA, 'to': 52, 'b1': 60, 'b2': 66, 'a1': 1, 'a2': 1}), (VUELVE + 1500, {**AGACHA, 'to': 52, 'b1': 60, 'b2': 66}),
                 (VUELVE + 2100, 'muestra', _rebote), (6400, {**POSES['muestra'], 'ca': -8}))
    p = c.actor(e.p, pose, 690)
    if t >= VUELVE + 1500:
        mx, my = c.manos(e.p, p, 690)
        k = tramo(t, VUELVE + 1500, 400)
        _balon(c, _mix(800, mx, k), _mix(672, my, k), t * .02)
    c.tono((226, 232, 250), 1.1)
    c.titular(300, "Se fueron de a uno. Nadie apagó la luz.", hasta=VUELVE + 400)
    _final_descenso(c, 4500)


def desc_luces(e, c, t):
    """Las torres se apagan una por una hasta que queda una sola luz."""
    CLAC = (900, 1650, 2400)
    n = sum(t > k for k in CLAC)
    c.cam((0, 640, 650, .56), (2400, 640, 660, .62), (5800, 640, 690, .8, _suave), golpes=tuple((k, 9) for k in CLAC))
    c.fondo('estadio_vacio', 'noche', z0=.62, sube=20)
    for i, x in enumerate((60, 1220, 440, 840)):
        viva = 1 - (tramo(t, CLAC[i], 90) if i < 3 else 0)
        c.luz(x, 80, 330, (190, 194, 230), viva, mundo=False)
    pose = serie((0, 'abatido'), (2400, 'abatido'), (3000, {**POSES['rodillas'], 'ca': 30, 'bo': 0, 'to': 14, 'b1': -12, 'b2': 12, 'c1': 4, 'c2': -4}), (4900, {**POSES['rodillas'], 'ca': 30, 'bo': 0, 'to': 14, 'b1': -12, 'b2': 12, 'c1': 4, 'c2': -4}), (5400, {**POSES['rodillas'], 'ca': -10, 'bo': 0, 'to': 0, 'b1': -16, 'b2': 40, 'c1': 4, 'c2': 30}))
    for i, x in ((0, 180), (1, 400), (2, 900), (3, 1110)):
        if t < CLAC[2] + 60:
            sale = _01((t - CLAC[min(2, i % 3)] + 700) / 1500)
            c.actor(e.otros[i], respira({**POSES['abatido'], 'ca': 22}, i) if sale <= 0 else {**paso(sale * 420), 'ca': 24}, x + (420 * sale if x > 640 else -420 * sale), 30, x < 640)
    c.oscuro((.12, .32, .52, .8)[n] if n < 3 else .52 + .28 * tramo(t, CLAC[2], 90))
    if n == 3:
        s = c.capa(('cono',), _cono)
        if s is not None:
            px, py = c.m(600, SUELO)
            r = pygame.transform.smoothscale(s, (round(760 * c.z), max(8, round(py + 40))))
            c.s.blit(r, (round(px - 380 * c.z), 0), special_flags=pygame.BLEND_RGB_ADD)
    c.actor(e.p, pose, 560)
    if t > 3300:
        p2, x2 = anda(3300, 4600, 1500, 850, serie((4600, 'parado'), (5000, {**OFRECE, 'b1': 26, 'c1': 22, 'b2': 30, 'c2': 20, 'to': 14}, _rebote)))
        c.actor(e.dt, p2, x2, 0, True)
    c.tono((226, 230, 255), 1.0)
    c.titular(300, "Apagaron las torres una por una. A él no lo movió nadie.")
    for i, k in enumerate(CLAC):
        c.estampa("¡CLAC!", ((230, 300), (1040, 300), (330, 250))[i], k, 84, (-6, 6, -4)[i], APAGADO, hasta=k + 480)
    c.estampa("A LA SEGUNDA", (W // 2, 600), 3000, 104, -2, APAGADO, hasta=5000)


def _cono() -> pygame.Surface:
    s = pygame.Surface((190, 180))
    for i in range(24):
        k, v = 1 - i / 24, 6 + i * 2.6
        pygame.draw.polygon(s, (round(v * 1.1), round(v), round(v * .74)), [(95 - 12 * k, 0), (95 + 12 * k, 0), (95 + 92 * k, 168), (95 - 92 * k, 168)])
    for i in range(12):
        k = 1 - i / 12
        pygame.draw.ellipse(s, (70 + i * 5, 64 + i * 5, 44 + i * 4), (95 - 92 * k, 168 - 12 * k, 184 * k, 24 * k))
    return s


def desc_promesa(e, c, t):
    """Lunes, seis de la mañana: la vuelta empieza con uno solo y un balón."""
    c.cam((0, 460, 668, .72), (2400, 560, 664, .68), (4600, 640, 650, .6), (7000, 640, 645, .58), sitio=5000)
    c.fondo('entrenamiento', 'alba', z0=.68)
    sol = tramo(t, 0, 5000)
    c.luz(980, _mix(560, 130, sol), 460, (255, 190, 110), .35 + .5 * sol, mundo=False)
    if t > 1500:
        c.rayos(1080, 100, (90, 58, 26), 14, .6 * tramo(t, 1500, 2500))
    T = 760
    for i, (q, x, sale) in enumerate(((e.otros[0], 170, 2300), (e.p_joven, 850, 2700), (e.otros[1], 1060, 3100), (e.otros[2], 1250, 3500))):
        if t > sale:
            pose, xf = anda(sale, sale + 1200, -300 if x < 640 else 1700, x, cambia(5000, respira('pose', i), fiesta(i, 60)), True)
            c.actor(q, pose, xf, 30, x > 640)
    if t < 3000:
        def domina(q):
            u = (q % T) / T
            return E.intermedia(POSES['parado'], {**POSES['domina'], 'ca': 20}, math.sin(math.pi * _01((u - .55) / .45)) ** .8 if u > .55 else math.sin(math.pi * _01(.5 + u / .5)) if u < .25 else 0)
        c.actor(e.p, domina, 430)
        u = (t % T) / T
        _balon(c, 520, 560 - 960 * u * (1 - u), t * .2)
    else:
        c.actor(e.p, serie((3000, 'parado'), (3500, 'brazos', _rebote), (4600, 'pose'), (5000, G.ALZA_PUNO, _rebote), (5900, 'pose')), 430)
        _balon(c, 520, min(668, 560 + (t - 3000) * .5), t * .05)
    if t > 3600:
        p2, x2 = anda(3600, 4700, -260, 640, serie((4700, 'pose'), (5000, 'puno', _rebote), (6200, 'pose')))
        c.actor(e.dt, p2, x2)
    c.tono((255, 246, 238))
    c.titular(300, "Lunes, seis de la mañana. Nadie los citó.", hasta=4400)
    _final_descenso(c, 5000)


# ════════════════════════════════════════════════════════════ fichaje
def _final_fichaje(e, c, desde: float) -> None:
    monto = int(e.m.get('monto', 0) or 0)
    costo = "Llegó gratis: el mejor precio que hay." if monto <= 0 else f"Costó ${monto / 1e6:,.1f} M. La camiseta ya se agotó.".replace('.0 M', ' M')
    f = e.m.get('jugador') or {}
    c.cinta(desde, f"{e.nombre} ya es de {e.m['club']}", f"{f.get('posicion', '')}, {f.get('edad', '')} años, media {f.get('overall', '')}. {costo}")


def _viene_de(e: Any) -> str:
    de = str(e.m.get('de') or '')
    return "Llega sin club y con hambre." if not de or de.startswith('Libre') else f"Hasta ayer jugaba en {de}."


def _hacia_aqui(t: float, i: float = 0) -> dict:
    """De frente, viniendo hacia la cámara: los pies se turnan."""
    k = math.sin(t / 190 + i)
    return {**POSES['parado'], 'to': 2 * k, 'm1': POSES['parado']['m1'] + 9 * k, 'm2': POSES['parado']['m2'] - 9 * k, 'b1': POSES['parado']['b1'] - 8 * k, 'b2': POSES['parado']['b2'] - 8 * k}


def fich_tunel(e, c, t):
    """Una sombra en el túnel. Nadie sabe quién es. Todos saben quién es."""
    LUZ = 3300
    k = _01(t / LUZ)
    c.cam((0, 640, 660, .6), (LUZ, 640, 690, .8), (4600, 640, 692, .82), golpes=((LUZ, 16),))
    c.fondo('tunel', 'noche', z0=.68, sube=10)
    c.luz(640, 330, 520, (190, 186, 160), .8, mundo=False)
    for i, x in enumerate((250, 1030)):
        c.humo(x, 700, (170, 176, 216), -1200 + i * 500, 7, 420, 170)
    s = _mix(.42, 1, k ** 1.4)
    pose = _hacia_aqui(t) if t < LUZ else serie((LUZ, _hacia_aqui(LUZ)), (LUZ + 350, 'pose', _rebote), (4600, 'pose'))(t)
    y = 7 * abs(math.sin(t / 190)) * (t < LUZ) + 190 * (1 - k ** .7)
    if t < LUZ:
        c.sombra(640, 130 * s, 0, 190 * (1 - k ** .7))
        _silueta(c, e.p, pose, 640, y, s)
    else:
        c.luz(640, 200, 520, (120, 100, 60), 1 - tramo(t, LUZ, 1200) * .5)
        c.actor(e.p, pose, 640)
        c.flashes(16, 60, 480, 420)
    c.destello(LUZ, 520)
    c.tono((236, 238, 255), 1.1)
    c.titular(300, "Se oyen pasos en el túnel. El utilero ya sabe la talla.", hasta=2900)
    c.titular(LUZ + 250, _viene_de(e))


def _silueta(c, p, pose: dict, x: float, sube: float, s: float) -> None:
    """Como `Toma.siluetas`, para uno solo y a otro tamaño."""
    if c.s is None:
        c.muneco(p, pose, x, sube)
        return
    hoja, real = capa(('hoja siluetas',), lambda: pygame.Surface((W, H), pygame.SRCALPHA)), c.s
    hoja.fill((0, 0, 0, 0))
    c.s = hoja
    try:
        c.muneco(p, pose, x, sube, False, s, principal=False)
    finally:
        c.s = real
    hoja.fill((26, 26, 42), special_flags=pygame.BLEND_RGB_MULT)
    c.s.blit(hoja, (0, 0))


def fich_estadio(e, c, t):
    """Con la camiseta en alto y el estadio gritando un apellido."""
    ALZA = 900
    c.cam((0, 640, 730, .88), (ALZA, 640, 726, .86), (ALZA + 700, 640, 664, .57, _frena), (6600, 640, 658, .56), golpes=((ALZA + 60, 18),), sitio=3700)
    c.fondo('bengalas', 'fiesta', z0=.64, sube=30)
    c.haces(CALIDO, 5, .32, junto=t > ALZA + 10)
    if t > ALZA:
        c.rayos(640, 200, (110, 84, 40), 18, tramo(t, ALZA, 300) * .7)
    c.flashes(18, 50, 380)
    for i, x in enumerate((90, 1190)):
        c.humo(x, 690, c.uno if i else ORO, -900, 8, 620, 150)
    c.actor(e.dt, serie((0, _aplaude()), (ALZA + 600, _aplaude()), (3000, 'brazos', _rebote), (4600, _aplaude())), 270, 20)
    pose = serie((0, 'muestra'), (ALZA - 160, AGACHA), (ALZA + 140, 'alza', _rebote), (3400, 'alza'), (3700, {**POSES['alza'], 'ca': -16}), (4800, 'alza'))
    q = pose(t)
    mx, my = c.manos(e.p, q, 640)
    arriba = tramo(t, ALZA - 160, 300)
    if arriba >= .5:                                                      # la sostiene por los hombros, detrás de las manos
        _camiseta(c, e, mx, my - 130, .6, 2.5 * math.sin(t / 300), e.apellido.upper(), _dorsal(e))
    c.actor(e.p, pose, 640)
    if arriba < .5:
        _camiseta(c, e, mx, my + 40, .5, 0, e.apellido.upper(), _dorsal(e))
    c.actor(e.otros[0], cambia(ALZA + 300, respira('cruzado'), fiesta(1, 80)), 1010, 20, True)
    c.canon(ALZA + 40, 40, 640, 1, 70)
    c.canon(ALZA + 80, 1240, 640, -1, 70)
    c.confeti(ALZA, 130)
    c.publico(784, 1.4, 1.3, 28)
    c.destello(ALZA + 40, 420)
    c.tono()
    c.estampa(e.apellido.upper(), (W // 2, 580), 1700, 128, 3, hasta=3550)
    _final_fichaje(e, c, 3700)


def fich_aeropuerto(e, c, t):
    """El avión, la escalerilla y una pancarta con el apellido casi bien escrito."""
    PARA, BAJA, PISA = 1500, 1900, 3700
    xa = _mix(-1900, 60, _frena(_01(t / PARA)))
    c.cam((0, 300, 620, .46), (PARA, 560, 636, .52), (PISA, 860, 660, .6), (5600, 940, 664, .63), golpes=((PARA, 9),))
    pista = c.capa(('pista',), _pista)
    if c.s is not None:
        c.s.blit(pista, (round(-60 - (c.cx - 600) * .06), round(-40 + (c.m(0, SUELO)[1] - 650) * .4)))
    U.avion(c, xa, 330, 1.25, 0)
    k = tramo(t, PARA - 300, 600)
    if k > 0:
        U.escalera(c, _mix(1500, 640, k), 330)
    U.pancarta(c, 1330, -70 + 330 * (1 - tramo(t, PARA - 300, 600, _rebote)), f"¡LLEGÓ {e.apellido.upper()}!", 560)
    for i, x in enumerate((1230, 1390, 1550)):
        q = _hincha(e, i)
        p = c.actor(q, cambia(PISA - 200, respira('pose' if i == 1 else 'puno', i), fiesta(i, 60)), x, 20, True, .9)
        if i == 2:
            mx, my = c.parte(q, p, 'mano1', x, True, 20, .9)
            c.bandera(mx, my, 240, -12 + 10 * math.sin(t / 280), i, .8)
    if t > BAJA:                                                          # escalón por escalón
        u = _01((t - BAJA) / (PISA - BAJA))
        x, y = _mix(650, 990, u), 336 * (1 - u)
        baja = {**POSES['parado'], 'ca': 12}
        pose = (lambda tt: {**paso(_01((tt - BAJA) / (PISA - BAJA)) * 1000, ca=10), 'to': 0}) if t < PISA else serie((PISA, baja), (PISA + 400, _saluda), (5600, _saluda))
        c.actor(e.p, pose, x, y, False, _mix(.8, .95, u), sombra=u >= 1)
    c.flashes(12, 380, 620, 520, x0=500)
    c.confeti(PISA, 90)
    c.publico(798, 1.4, 1.3, 24)
    c.tono((250, 240, 250))
    c.titular(300, _viene_de(e), hasta=PISA)
    c.titular(PISA + 400, "Bajó despacio, para que alcanzaran las fotos.")


def fich_prensa(e, c, t):
    """Firma, apretón de manos y la camiseta con su nombre."""
    FIRMA, FOTO = 500, 2500
    c.cam((0, 640, 700, .8), (FOTO, 640, 690, .76), (6600, 640, 660, .66), golpes=((FOTO, 14),), sitio=4500)
    c.fondo('sala_prensa', 'dia', z0=.74)
    c.haces((200, 220, 255), 4, .16)
    c.flashes(18, 60, 420, 420)
    c.actor(e.dt, serie((0, _aplaude(1)), (FOTO - 400, 'pose'), (FOTO - 100, 'da_la_mano', _rebote), (FOTO + 900, 'da_la_mano'), (FOTO + 1300, 'pose'), (5000, _aplaude(1))), 370)
    pose = serie((0, 'pose'), (FOTO - 400, 'pose'), (FOTO - 100, 'da_la_mano', _rebote), (FOTO + 800, 'da_la_mano'), (FOTO + 1150, 'muestra'), (FOTO + 1500, 'muestra'))
    x = _mix(880, 740, tramo(t, FOTO - 700, 500))
    p = c.actor(e.p, pose, x, 0, True)
    if t > FOTO + 900:
        k = tramo(t, FOTO + 900, 460, _rebote)
        mx, my = c.manos(e.p, p, x, True)
        _camiseta(c, e, mx, my + 60 - 20 * k, .62 * k, 3 * math.sin(t / 400), e.apellido.upper(), _dorsal(e))
    entra, sale = tramo(t, 200, 420, _rebote), tramo(t, FOTO - 800, 300)
    if 0 < entra and sale < 1:
        U.papel_firma(c, 640, _mix(900, 290, entra) - 900 * sale, 1.15, _01((t - FIRMA - 200) / 700))
    c.golpe(560, 330, t - FOTO, 160)
    if c.s is not None:                                                   # los micrófonos, en primer plano
        for i in range(8):
            mx = 60 + i * 166 + math.sin(t / 700 + i) * 5 - (c.cx - 640) * .5
            my = 640 + (i * 37 % 40) + 130 * (1 - tramo(t, 100 + i * 60, 420, _frena)) + 200 * tramo(t, 4200, 500)
            pygame.draw.line(c.s, TINTA, (mx, my), (mx + (8 - i * 2), 760), 18)
            pygame.draw.circle(c.s, TINTA, (mx, my), 27)
            pygame.draw.circle(c.s, (92, 96, 116), (mx, my), 22)
            pygame.draw.rect(c.s, TINTA, (mx - 26, my + 22, 52, 28))
            pygame.draw.rect(c.s, (c.uno, (226, 70, 60), ORO, (80, 170, 220))[i % 4], (mx - 22, my + 26, 44, 20))
    c.confeti(FOTO + 1200, 80)
    c.destello(FOTO, 380)
    c.tono((250, 250, 255))
    c.titular(FOTO + 300, _viene_de(e), hasta=4300)
    _final_fichaje(e, c, 4500)


# ════════════════════════════════════════════════════════════ debut
CONSEJOS = ("Sal y diviértete. Si pierdes el balón, corre como si fuera tu mamá.", "Chico, hoy no hay nada que demostrar. Bueno, un poquito sí.",
            "Juega como en la cancha de tierra. Pero con las medias arriba.", "¿Nervioso? Yo también. Que no se nos note.")


def _final_debut(e, c, desde: float) -> None:
    f, g, nota = e.m.get('jugador') or {}, int(e.m.get('goles', 0) or 0), e.m.get('nota')
    dato = f"y marcó {'su primer gol' if g == 1 else f'{g} goles'}" if g else f"con nota {nota}" if nota else "y no se le notaron los nervios"
    c.cinta(desde, f"{e.nombre} debuta con {f.get('edad', '')} años {dato}", f"Salió de la cantera de {e.m['club']}. Su barrio entero dice que lo vio primero.")


def deb_consejo(e, c, t):
    """El consejo del técnico, justo antes de la luz."""
    VA = 4000
    c.cam((0, 640, 690, .72), (1200, 640, 690, .78), (VA, 660, 690, .8), (5200, 720, 690, .74))
    c.fondo('tunel', 'noche', z0=.72, sube=10)
    c.luz(640, 330, 480, (150, 150, 120), .7, mundo=False)
    c.haces((160, 180, 255), 3, .14)
    c.actor(e.dt, serie((0, 'cruzado'), (500, 'cruzado'), (800, habla('senala', 800, 2500), _rebote), (2500, 'senala'), (3000, 'pose'), (VA - 400, 'pose'), (VA - 150, 'da_la_mano', _acelera), (VA + 300, 'puno', _rebote)), 420)
    nervio = 5 * (1 - tramo(t, 2300, 500))
    pose, x = anda(VA, VA + 900, 830, 1720, 'parado', True)
    quieto = serie((0, lambda q: {**POSES['parado'], 'ca': 18 + 5 * math.sin(q / 60), 'to': 4 + math.sin(q / 47) * nervio * .4}), (2200, lambda q: {**POSES['parado'], 'ca': 18}), (2600, {**POSES['pose'], 'ca': -8}, _rebote), (VA - 200, 'pose'), (VA, AGACHA))
    if t < VA:
        c.actor(e.p, quieto, 830, 0, True)
    else:
        c.actor(e.p, cambia(VA, quieto, pose, 160), x)
        c.velocidad(.5 * (1 - tramo(t, VA + 500, 500)))
    c.golpe(760, 300, t - VA + 120, 110)
    c.tono((240, 240, 255), 1.1)
    c.globo(800, CONSEJOS[int(e.m.get('id', 0) or 0) % len(CONSEJOS)], (60, 34, 520, 104), (440, 164), VA - 100)
    c.globo(2500, "Sí, profe.", (720, 40, 220, 80), (800, 166), VA - 100)


def deb_entra(e, c, t):
    """Sale corriendo, toca el pasto y se queda con el balón."""
    LLEGA, TOCA, SUBE = 1500, 2050, 2600
    c.cam((0, 200, 680, .74), (LLEGA, 640, 684, .78), (TOCA + 100, 660, 720, .92), (SUBE + 500, 640, 660, .66, _frena), (6600, 640, 655, .62), golpes=((SUBE, 14),), sitio=4500)
    c.fondo('tribuna_noche', 'noche', prof=.4, z0=.7, sube=10)
    c.haces(CALIDO, 5, .32, junto=t > SUBE)
    if t > SUBE:
        c.rayos(640, 260, (100, 80, 40), 18, tramo(t, SUBE, 300) * .7)
    c.flashes(14, 60, 360)
    c.publico(c.m(0, 470)[1], .6, .7, 14, 2, detras=False)
    toca = {**AGACHA, 'to': 56, 'gi': 56, 'b1': 40, 'b2': 58, 'c2': 4, 'a1': 1, 'a2': 1, 'ca': 6}
    T = 700

    def domina(q):
        u = (q - SUBE - 700) % T / T
        return E.intermedia(POSES['pose'], {**POSES['domina'], 'ca': 18}, max(0, math.cos(u * math.tau)) ** 1.5)
    pose, x = anda(0, LLEGA, -500, 640, serie((LLEGA, 'parado'), (TOCA, toca, _suave), (TOCA + 250, toca), (SUBE, {**G.ABRE, 'ca': -30}, _rebote), (SUBE + 500, 'pose'), (SUBE + 700, domina), (9e6, domina)), True)
    c.actor(e.p, pose, x)
    if t > SUBE + 100:
        u = _01((t - SUBE - 700) % T / T) if t > SUBE + 700 else 0
        cae = _mix(-420, 0, _01((t - SUBE - 100) / 600)) if t < SUBE + 700 else 0
        _balon(c, 740, 540 + cae - 330 * 4 * u * (1 - u), t * .25)
    c.velocidad(.7 * (1 - tramo(t, LLEGA - 400, 400)))
    if t > TOCA:
        c.chispas(720, 680, TOCA, 14, .6, (120, 210, 90))
    c.confeti(SUBE, 110)
    c.publico(786, 1.4, 1.3, 26, desde=SUBE)
    c.tono()
    c.titular(500, "Tocó el pasto para comprobar que era de verdad.", hasta=SUBE + 200)
    c.estampa("¡DEBUT!", (W // 2, 585), SUBE + 500, 130, -2, hasta=4350)
    _final_debut(e, c, 4500)


def _el_que_sale(e: Any) -> Any:
    """La persona por la que entró, con su cara y su número. None si fue titular (o si la partida es vieja y no lo dice)."""
    if not e.m.get('sale'):
        return None
    if not hasattr(e, 'p_sale'):
        j = MO.jugador_de(e.estado, {'jugador': e.m['sale']})
        r = V.Reparto(e.club, e.club, e.estado)
        e.p_sale, e.n_sale = C.persona(r.de(j, 'l')), r.dorsal(j, 'l') or 14
        e.n_entra = r.dorsal(e.j, 'l') or _dorsal(e) or 99
    return e.p_sale


def deb_tablero(e, c, t):
    """El cuarto árbitro levanta los dos números, el que sale le entrega la cancha y el pelado cruza la raya de cal."""
    viejo = _el_que_sale(e)
    if viejo is None:
        return _deb_titular(e, c, t)
    SUBE, CRUZA, ENTRA = 380, 2700, 3700
    c.cam((0, 520, 612, .7), (SUBE + 900, 520, 612, .72), (CRUZA - 300, 650, 612, .72), (ENTRA, 680, 612, .72), (ENTRA + 1200, 800, 612, .68), (5600, 820, 612, .68), golpes=((SUBE + 260, 7), (CRUZA + 60, 7)))
    c.fondo('banquillo', 'tarde', z0=.72, x0=700)
    c.haces(CALIDO, 4, .2)
    c.flashes(8, 60, 260)
    c.actor(e.dt, serie((0, 'cruzado'), (SUBE + 900, 'cruzado'), (SUBE + 1200, 'senala', _rebote), (CRUZA - 200, 'senala'), (CRUZA + 300, _aplaude()), (9e6, _aplaude())), 70, 24)
    juez = gente('cuarto juez', (30, 34, 44), ORO, (30, 34, 44), edad=44)
    q = c.actor(juez, lambda q: _levanta(SUBE, 420, 130, 40, 372)(q) if q < CRUZA else _levanta(CRUZA + 300, 420, 130, 372, 40, (-8, 0))(q), 390, 12)
    mx, my = c.manos(juez, q, 390, False, 12)
    U.tablero(c, mx, my - 14, e.n_entra, .58, e.n_sale)
    agarra(c, juez, q, 390, 12)
    sale, xs = anda(SUBE + 700, CRUZA - 100, 1700, 900, serie((CRUZA - 100, 'parado'), (CRUZA, 'da_la_mano', _rebote), (CRUZA + 420, 'da_la_mano'), (CRUZA + 800, _aplaude(2)), (9e6, _aplaude(2))), corre=True)
    if t > SUBE + 700:
        c.actor(viejo, sale, xs, 10, True)
    calienta = lambda q: {**corriendo(q / 560 % 1, to=2), 'ca': -4}  # noqa: E731
    corre, xc = anda(ENTRA, ENTRA + 1500, 690, 2100, 'parado', True)
    antes = serie((0, calienta), (CRUZA - 500, calienta), (CRUZA - 200, 'parado'), (CRUZA, 'da_la_mano', _rebote), (CRUZA + 420, 'da_la_mano'), (ENTRA - 300, {**POSES['pose'], 'ca': -16}), (ENTRA, AGACHA))
    c.actor(e.p, antes if t < ENTRA else cambia(ENTRA, antes, corre, 160), 690 if t < ENTRA else xc)
    c.golpe(795, 370, t - CRUZA - 40, 74)
    c.velocidad(.6 * tramo(t, ENTRA, 200) * (1 - tramo(t, ENTRA + 900, 400)))
    c.publico(796, 1.4, 1.3, 22)
    c.tono((255, 248, 238))
    minuto = int(e.m.get('minuto', 0) or 0)
    c.titular(700, (f"Minuto {minuto}: " if minuto else "") + f"sale el {e.n_sale}, entra el {e.n_entra}. En la tribuna gritaron: «¡Ese es mi vecino!».", y=628)


def _deb_titular(e, c, t):
    """Titular desde el pitazo: sin cambio ni tablero del cuarto árbitro, solo su número, el técnico y la cancha."""
    CHOCA, ENTRA = 2300, 3500
    c.cam((0, 520, 616, .8), (CHOCA, 560, 612, .78), (ENTRA, 640, 612, .74), (ENTRA + 1200, 780, 612, .68), (5600, 800, 612, .68), golpes=((CHOCA + 60, 7),))
    c.fondo('banquillo', 'tarde', z0=.72, x0=700)
    c.haces(CALIDO, 4, .2)
    c.flashes(8, 60, 260)
    for i, x in ((0, 90), (1, 1010), (2, 1190)):
        c.actor(e.otros[i], cambia(ENTRA + i * 60, respira('pose', i), _aplaude(i)), x, 30, x > 500)
    c.actor(e.dt, serie((0, habla('senala', 300, 1500)), (1700, 'senala'), (CHOCA - 200, 'parado'), (CHOCA, 'da_la_mano', _rebote), (CHOCA + 420, 'da_la_mano'), (ENTRA, _aplaude()), (9e6, _aplaude())), 380, 8)
    corre, xc = anda(ENTRA, ENTRA + 1500, 590, 2100, 'parado', True)
    antes = serie((0, {**POSES['parado'], 'ca': 14}), (1500, {**POSES['parado'], 'ca': 14}), (1900, {**POSES['pose'], 'ca': -8}), (CHOCA - 160, 'pose'), (CHOCA, 'da_la_mano', _rebote), (CHOCA + 420, 'da_la_mano'), (ENTRA - 300, {**POSES['pose'], 'ca': -16}), (ENTRA, AGACHA))
    c.actor(e.p, antes if t < ENTRA else cambia(ENTRA, antes, corre, 160), 590 if t < ENTRA else xc, 0, t < ENTRA)
    c.golpe(485, 370, t - CHOCA - 40, 74)
    c.velocidad(.6 * tramo(t, ENTRA, 200) * (1 - tramo(t, ENTRA + 900, 400)))
    c.publico(796, 1.4, 1.3, 22)
    c.tono((255, 248, 238))
    c.titular(400, f"Vio el {getattr(e.j, 'dorsal', 0) or _dorsal(e)} en la lista y en la tribuna gritaron: «¡Ese es mi vecino!».", y=628)


def deb_toque(e, c, t):
    """Su primera pelota: la baja, se saca a uno de encima y el estadio aprende el apellido."""
    CAE, PASA = 1500, 2700
    tt = lento(t, CAE - 500, 900, .4)
    c.cam((0, 520, 690, .8), (CAE, 540, 700, .86), (PASA, 640, 684, .74), (PASA + 1300, 860, 660, .62, _frena), (7000, 860, 655, .6), golpes=((CAE + 420, 8), (PASA + 420, 14)), sitio=4900)
    c.fondo('tribuna_noche', 'noche', prof=.3, z0=.7, x0=740)
    c.haces(CALIDO, 5, .32)
    c.flashes(14, 60, 340)
    _vallas(c, 560, .8, (e.m['club'], "¡Dale, pelado!", "Aquí se corre", "Hecho en casa"))
    baja = _01((tt - 200) / (CAE - 500))
    rival = gente('rival del debut', (240, 90, 70) if c.uno[0] < 170 else (80, 110, 220), PAPEL, (40, 40, 52), edad=31)
    regate, xr = anda(PASA - 100, PASA + 1200, 520, 860, serie((PASA + 1200, 'parado'), (PASA + 1600, G.ALZA_PUNO, _rebote), (PASA + 2300, G.BAJA_PUNO), (PASA + 2700, 'brazos', _rebote), (PASA + 4600, 'pose')), True)
    pose = serie((0, {**POSES['parado'], 'ca': -34}), (CAE - 500, {**POSES['parado'], 'ca': -34, 'b1': -50, 'b2': 50}), (CAE - 120, {**POSES['domina'], 'ca': -10}, _frena), (CAE + 300, POSES['domina']), (CAE + 600, G.TOQUE), (CAE + 900, 'parado'))
    if t < PASA - 100:
        c.actor(e.p, pose, 520, t=tt)
    barre = _01((t - PASA + 560) / 760)
    if t > CAE + 200:
        entra, xi = anda(CAE + 200, PASA - 500, 1700, 1080, {**POSES['parado']}, True)
        if t < PASA - 560:
            c.actor(rival, entra, xi, 16, True)
        else:
            c.actor(rival, serie((PASA - 560, corriendo(.3, to=12)), (PASA - 300, 'barrida', _frena), (PASA + 700, 'barrida'), (PASA + 1400, {**POSES['rodillas'], 'ca': 20}), (PASA + 2600, {**POSES['rodillas'], 'ca': 20})), _mix(1080, 560, _frena(barre)), 6, True)
            c.polvo(_mix(1080, 520, _frena(barre)), 690, t - PASA + 300, 18, 800)
    if t >= PASA - 100:
        vuelo = 210 * 4 * (u := _01((t - PASA + 100) / 620)) * (1 - u)
        c.actor(e.p, regate, xr, 24 + vuelo)
    if tt < CAE - 100:
        _balon(c, _mix(900, 632, baja), _mix(-900, 540, baja), t * .2)
    elif t < PASA - 100:
        k = tramo(tt, CAE - 100, 500)
        _balon(c, _mix(632, 600, k), _mix(540, 668, k ** 2), t * .1)
    else:
        x = xr(t) + 80 * (1 - tramo(t, PASA + 1200, 600)) + 90 * tramo(t, PASA + 1200, 600)
        _balon(c, x, 668 - 24 - 250 * 4 * u * (1 - u) * .9, t * .3)
    c.confeti(PASA + 900, 120)
    c.publico(790, 1.4, 1.3, 26, desde=PASA + 500)
    c.tono()
    c.titular(300, "Le cayó un melón del cielo. Lo bajó como si fuera domingo.", hasta=PASA - 200)
    c.estampa("¡DEBUT!", (W // 2, 585), PASA + 1000, 130, -2, hasta=4750)
    _final_debut(e, c, 4900)


# ════════════════════════════════════════════════════════════ cifras redondas
def _final_cifra(e, c, desde: float) -> None:
    goles = e.m.get('tipo') != 'partidos'
    c.cinta(desde, f"{e.nombre}: {e.m.get('cifra', '')} {'goles' if goles else 'partidos'} con {e.m['club']}",
            f"En {e.m.get('pj', 0)} partidos. Las redes piden que alguien piense en ellas." if goles else f"Y {e.m.get('g', 0)} goles. Ya tiene silla propia en el vestuario.")


def _cuenta(e: Any, t: float, dura: float) -> int:
    return round(int(e.m.get('cifra', 0) or 0) * _frena(_01(t / dura)))


def gol_lluvia(e, c, t):
    """Todos los balones que metió, de vuelta y al tiempo."""
    PARA = 1900
    c.cam((0, 640, 720, .74), (PARA, 640, 700, .7), (PARA + 700, 640, 660, .56, _frena), (6000, 640, 656, .55), golpes=((PARA, 22),), sitio=3300)
    c.fondo('tribuna_noche', 'noche', z0=.62, sube=20)
    c.haces(CALIDO, 5, .3, junto=True)
    c.rayos(640, 120, (100, 80, 40), 20, .35 + .4 * tramo(t, PARA, 300), 7000)
    c.flashes(12, 60, 360)
    n = _cuenta(e, t, PARA)
    _numero(c, n, W / 2, 196, (.74 + .2 * max(0, 1 - (t - PARA) / 320) * (t > PARA)) * tramo(t, 0, 300, _frena))
    for atras in (True, False):
        if atras is False:
            for i, x in ((0, 250), (1, 1030)):
                p2, xf = anda(PARA + 100, PARA + 1000, -400 if i == 0 else 1680, x, fiesta(i + 1, 90), True)
                if t > PARA + 100:
                    c.actor(e.otros[i], p2, xf, 16, i == 1)
            c.actor(e.p, cambia(PARA, respira({**POSES['brazos'], 'ca': -20}), fiesta(0, 100)), 640)
        for i in range(26):                                               # caen, rebotan y se quedan rodando
            if (i % 2 == 0) is not atras:
                continue
            nace, x0 = 150 + i * 105, -80 + ruido(i + 11) * 1440
            q = (t - nace) / 1000
            if q < 0:
                continue
            piso, cae, y = SUELO - 26 + (10 if not atras else -26), .82, None
            alto, dur, s = 1050.0, cae, q
            if s < dur:
                y = piso - alto * (1 - (s / dur) ** 2)
            else:
                s -= dur
                alto, dur = 260.0, .8
                while s > dur and alto > 8:
                    s, alto, dur = s - dur, alto * .4, dur * .64
                y = piso - alto * 4 * (s / dur) * (1 - s / dur) if alto > 8 else piso
            lado = 1 if ruido(i + 60) > .5 else -1
            x = x0 + lado * (60 * min(q, 3) + 40 * _frena(min(1, q / 3)))
            if y > -520:
                _balon(c, x, y, -lado * x * .9, .8)
    c.confeti(PARA, 120)
    c.publico(796, 1.4, 1.3, 28, desde=PARA)
    c.destello(PARA, 420)
    c.tono()
    _final_cifra(e, c, 3300)


def gol_red(e, c, t):
    """El mismo zapatazo, una y otra vez, hasta que la red pide el cambio."""
    TIROS = (600, 1200, 1650, 2000, 2700)
    cifra, FIN = int(e.m.get('cifra', 0) or 0), TIROS[-1] + 330
    c.cam((0, 640, 672, .64), (2000, 640, 668, .62), (2700, 600, 690, .72), (FIN + 600, 640, 655, .57, _frena), (6600, 640, 650, .56), golpes=tuple((k + 330, 10 if k < 2700 else 28) for k in TIROS), sitio=4300)
    c.fondo('tribuna_noche', 'noche', z0=.62, sube=20)
    c.haces(CALIDO, 5, .3)
    c.flashes(12, 60, 360)
    van = sum(t >= k + 330 for k in TIROS)
    pega = max([k + 330 for k in TIROS if t >= k + 330], default=-9e9)
    _numero(c, max(0, cifra - len(TIROS) + van), 440, 180, .62 + .16 * max(0, 1 - (t - pega) / 220))
    arco = c.capa(('arco grande',), _arco)
    tiembla = 7 * math.sin((t - pega) / 26) * max(0, 1 - (t - pega) / 340)
    c.imagen(arco, 1080, SUELO - 20, .92, tiembla * .35 - (9 * _rebote(_01((t - FIN - 200) / 500)) if t > FIN + 200 else 0), 'midbottom')
    for k in range(van):                                                  # los que ya entraron, dentro del arco
        q = (t - TIROS[k] - 330) / 1000
        x, y0 = 1010 + k * 62 % 250, 330 + k * 53 % 150
        _balon(c, x, min(664, y0 + 900 * q * q), t * .05 * max(0, 1 - q), .9)

    def tira(q):
        k = next((k for k in TIROS if q < k + 420), None)
        if k is None:
            return serie((FIN + 90, G.PASADO), (FIN + 300, AGACHA), (FIN + 301, AGACHA))(q)
        return serie((k - 260, 'parado'), (k - 110, G.ARMADO, _suave), (k, 'zapatazo', _acelera), (k + 160, G.PASADO), (k + 380, 'parado'))(q)
    c.actor(e.p, cambia(FIN + 200, tira, fiesta(0, 100)), 360)
    for k in TIROS:
        u = (t - k) / 330
        i = TIROS.index(k)
        if 0 <= u < 1:
            _balon(c, _mix(470, 1010 + i * 62 % 250, u), _mix(640, 330 + i * 53 % 150, u) - 150 * u * (1 - u), t * .8, .95)
            c.velocidad(.35)
        elif t < k and k - 420 < t:
            _balon(c, 470, 664, 0, .95)
        c.golpe(1010 + i * 62 % 250, 330 + i * 53 % 150, t - k - 330, 110 if i < 4 else 230)
    for i, x in ((0, 140), (1, 620), (2, 820)):
        p2, xf = anda(FIN + 200, FIN + 1100, -500 - i * 120, x, fiesta(i + 1, 90), True)
        if t > FIN + 200:
            c.actor(e.otros[i], p2, xf, 20 if i else -6, i > 0)
    c.confeti(FIN, 120)
    c.publico(796, 1.4, 1.3, 28, desde=FIN)
    c.destello(FIN, 420)
    c.tono()
    _final_cifra(e, c, 4300)


def par_pasillo(e, c, t):
    """Los compañeros en fila, aplaudiendo, y él por el medio."""
    PARA = 3100
    c.cam((0, 200, 664, .58), (PARA, 640, 666, .6), (PARA + 700, 640, 658, .54, _frena), (6400, 640, 654, .53), golpes=((PARA, 16),), sitio=4300)
    c.fondo('tribuna_dia', 'tarde', z0=.62, x0=700, sube=20)
    c.haces((255, 214, 150), 5, .28)
    c.flashes(12, 60, 320)
    x = lambda q: _mix(-420, 700, _01(q / PARA) * 1.0)  # noqa: E731
    _numero(c, _cuenta(e, t, PARA), W / 2, 138, (.5 + .16 * max(0, 1 - (t - PARA) / 320) * (t > PARA)) * tramo(t, 0, 300, _frena))
    fila = (e.otros[0], e.arquero, e.otros[1], e.otros[2], e.otros[3])
    for i, q in enumerate(fila):                                          # la fila de atrás se inclina cuando pasa
        xi = 40 + i * 250 + (60 if i > 2 else 0)
        venia = lambda tt, xi=xi, i=i: E.intermedia(_aplaude(i)(tt), {**APLAUDE, 'to': 34, 'ca': 26}, _suave(1 - abs(x(tt) - xi) / 190))  # noqa: E731
        c.actor(q, cambia(PARA + 100, venia, fiesta(i, 80)), xi, 60, xi > 700)
    c.actor(e.p, serie((0, lambda q: {**paso(x(q) + 420), **{k: _saluda(q)[k] for k in ('b2', 'c2', 'a2')}, 'ca': -6}), (PARA - 100, lambda q: {**paso(x(q) + 420), **{k: _saluda(q)[k] for k in ('b2', 'c2', 'a2')}, 'ca': -6}), (PARA + 200, 'brazos', _rebote),
                       (PARA + 1100, {**POSES['brazos'], 'ca': -18}), (PARA + 1500, G.ALZA_PUNO, _rebote), (PARA + 2500, 'brazos')), x)
    c.confeti(PARA, 120)
    c.publico(796, 1.4, 1.3, 26)
    c.destello(PARA, 380, fuerza=.8)
    c.tono((255, 246, 232))
    _final_cifra(e, c, 4300)


def par_silla(e, c, t):
    """El vestuario le destapa una silla con su nombre. Cruje, pero es suya."""
    TAPA, SIENTA = 1700, 3000
    c.cam((0, 640, 690, .74), (TAPA, 640, 694, .78), (SIENTA + 500, 640, 690, .76), (6600, 640, 664, .66), golpes=((TAPA, 12), (SIENTA + 240, 9)), sitio=4300)
    c.fondo('vestuario', 'dia', z0=.74)
    c.luz(640, 60, 560, (110, 90, 50), .5 + .5 * tramo(t, TAPA, 300))
    if t > TAPA:
        c.rayos(640, 360, (80, 62, 30), 16, .8 * tramo(t, TAPA, 300))
    _numero(c, _cuenta(e, t - TAPA, 1000), 640, 128, .46 * tramo(t, TAPA, 360, _rebote))
    c.actor(e.otros[0], cambia(TAPA + 300, serie((0, 'senala'), (TAPA - 200, 'senala'), (TAPA + 100, {**POSES['senala'], 'b2': 160}, _rebote)), _aplaude(1)), 330, 20)
    c.actor(e.otros[1], cambia(TAPA + 300, respira('cruzado'), _aplaude(2)), 130, 40)
    c.actor(e.dt, cambia(TAPA + 300, respira('pose'), _aplaude(3)), 1150, 20, True)
    U.silla(c, 640, '', 1.6)
    if t > TAPA + 400:
        c.imagen(U.rotulo(c, e.apellido.upper(), 46, ORO, TINTA), 640, _mix(352, 62, tramo(t, SIENTA + 300, 700)), .82 * tramo(t, TAPA + 400, 300, _rebote))
    llega, x = anda(TAPA + 200, SIENTA - 300, 1500, 700, 'parado')
    sienta = serie((SIENTA - 300, 'parado'), (SIENTA, AGACHA), (SIENTA + 260, 'sentado', _acelera), (SIENTA + 1300, 'sentado'), (SIENTA + 1700, {**POSES['sentado'], 'b2': 150, 'c2': 14, 'a2': 1, 'bo': 1}, _rebote), (SIENTA + 2700, 'sentado'))
    if t > SIENTA - 300:
        c.actor(e.p, sienta, _mix(700, 650, tramo(t, SIENTA - 300, 300)), 34 * tramo(t, SIENTA - 40, 260), sombra=False)
    elif t > TAPA + 200:
        c.actor(e.p, llega, x, 0, True)
    u = _01((t - TAPA) / 620)
    if u < 1 and c.s is not None:                                         # la sábana
        y = -760 * _acelera(u)
        ola = [(-190, 700), (-150, 250), (-90, 214), (90, 214), (150, 250), (190, 700), (120, 684), (60, 704), (0, 686), (-60, 704), (-120, 684)]
        c.poli([(640 + a * (1 + .5 * u) + 10 * math.sin(t / 90 + b), b + y) for a, b in ola], c.uno, 7)
        for q in (-90, 0, 90):
            pygame.draw.line(c.s, TINTA, c.m(640 + q * .7, 270 + y), c.m(640 + q, 640 + y), 4)
    c.confeti(TAPA, 90)
    c.polvo(650, 690, t - SIENTA - 260, 12, 600)
    c.tono((255, 250, 242))
    c.titular(300, "Debajo de la sábana no había un balón.", hasta=TAPA - 200)
    _final_cifra(e, c, 4300)


# ════════════════════════════════════════════════════════════ la despedida
def _final_leyenda(e, c, desde: float) -> None:
    pj, g, tit = (int(e.m.get(k, 0) or 0) for k in ('pj', 'g', 'titulos'))
    copas = f" y {tit} título{'s' if tit != 1 else ''}" if tit else ""
    c.cinta(desde, f"{e.nombre} cuelga los botines", f"{pj} partidos, {g} goles{copas} contigo. El número {_dorsal(e)} va a pesar.")


def ley_vuelta(e, c, t):
    """La última vuelta, caminando: hoy sí hay tiempo."""
    v = .2
    x = lambda q: 60 + q * v  # noqa: E731
    c.cam((0, 300, 668, .68), (5800, 60 + 5800 * v, 668, .68), vaiven=8)
    c.fondo('tribuna_dia', 'tarde', prof=.2, z0=.68, x0=760, sube=10)
    c.luz(1050, 120, 460, (150, 84, 40), .9, mundo=False)
    c.flashes(14, 80, 330)
    c.publico(c.m(0, 520)[1], .6, .66, 10, 2, detras=False)
    _vallas(c, 575, .8, (f"Gracias, {e.apellido}", e.m['club'], "Quédate un año más", "Aquí nadie llora"))
    for i in range(4):
        q, xi = _hincha(e, i), -100 + i * 520
        pose = (lambda tt, i=i: {**_aplaude(i)(tt)}) if i % 2 else (lambda tt, i=i: {**POSES['pose'], 'b2': 156 + 12 * math.sin(tt / 300 + i), 'c2': 10, 'a2': 1, 'ca': -8})
        p = c.actor(q, pose, xi, 100, xi > x(t), .82, principal=False)
        if i % 2 == 0:
            mx, my = c.parte(q, p, 'mano2', xi, xi > x(t), 100, .82)
            c.bandera(mx, my, 230, -12 + 12 * math.sin(t / 330 + i), i, .8)
    c.actor(e.p, lambda q: {**paso(x(q)), **({k: _saluda(q)[k] for k in ('b2', 'c2', 'a2')} if 900 < q < 9e9 else {}), 'ca': -8 + 6 * math.sin(q / 700)}, x)
    for i in range(10):                                                   # flores
        nace = 700 + i * 420
        u = (t - nace) / 900
        if 0 < u:
            xf = 60 + nace * v + 150 + ruido(i + 4) * 240
            y = _mix(300, 684, min(1, u)) - 260 * 4 * min(1, u) * (1 - min(1, u)) * .6
            _flor(c, xf, y, (i % 3 - 1) * 60 + (1 - min(1, u)) * 400, i)
    c.confeti(-2000, 60, lento=.7)
    c.publico(796, 1.4, 1.3, 14)
    c.tono((255, 240, 226), 1.0)
    c.titular(400, "La última vuelta. Nadie se fue antes del final.", y=626, hasta=3700)
    c.estampa("GRACIAS", (W // 2, 590), 3900, 124, -2, c.uno if sum(c.uno) < 640 else ORO)


def _flor(c, x: float, y: float, giro: float, i: int) -> None:
    def crear():
        s = pygame.Surface((120, 60), pygame.SRCALPHA)
        pygame.draw.line(s, TINTA, (6, 34), (80, 30), 9)
        pygame.draw.line(s, (90, 180, 80), (8, 34), (80, 30), 4)
        for k in range(5):
            a = k * math.tau / 5
            pygame.draw.circle(s, TINTA, (92 + math.cos(a) * 13, 30 + math.sin(a) * 13), 13)
        for k in range(5):
            a = k * math.tau / 5
            pygame.draw.circle(s, ((250, 90, 90), (255, 230, 240), (255, 200, 80))[i % 3], (92 + math.cos(a) * 13, 30 + math.sin(a) * 13), 10)
        pygame.draw.circle(s, ORO, (92, 30), 7)
        return s
    c.imagen(c.capa(('flor', i % 3), crear), x, y, 1, giro)


def ley_adios(e, c, t):
    """Mira su camiseta por última vez, la levanta y el techo del estadio se la queda. La camiseta va siempre delante de todos."""
    ALZA, SUELTA = 1100, 1750
    k = _suave(_01((t - SUELTA) / 2200) ** .62)
    c.cam((0, 640, 690, .84), (ALZA, 640, 690, .8), (SUELTA, 640, 684, .7), (SUELTA + 2000, 640, 660, .53), (7200, 640, 656, .52), sitio=4700)
    c.fondo('estadio_vacio', 'fiesta', z0=.66, sube=20)
    c.oscuro(.2)
    c.haces(CALIDO, 5, .3, junto=t > SUELTA)
    sube = _levanta(ALZA - 100, 620, 58, 128, 388, (22, -10))
    pose = serie((0, sube), (SUELTA, sube), (SUELTA + 240, {**POSES['alza'], 'ca': -30}, _frena), (SUELTA + 700, {**POSES['alza'], 'ca': -30}), (SUELTA + 1300, {**POSES['parado'], 'ca': -30}), (SUELTA + 2200, {**POSES['parado'], 'ca': -30}), (SUELTA + 2700, _aplaude()), (9e6, _aplaude()))
    mx, my = c.manos(e.p, pose(min(t, SUELTA) - 55), 640)
    s, y = _mix(.54, .8, k), _mix(my, -500, k)
    if t > SUELTA:
        c.rayos(640, y + 130, (110, 84, 40), 18, .75 * k)
    c.luz(640, y + 130, 420, (120, 96, 50), .5 + .5 * k)
    c.flashes(16, 80, 420, 1000)
    for i, x in ((0, 70), (1, 290), (2, 990), (3, 1210)):
        c.actor(e.otros[i], cambia(400, respira('pose', i), _aplaude(i)), x, 36, x > 640)
    p = c.actor(e.p, pose, 640)
    baja = tramo(t, ALZA - 300, 700)                                      # los cables bajan a buscarla y se enganchan en los hombros
    if c.s is not None and baja > 0:
        for lado in (-1, 1):
            pygame.draw.line(c.s, TINTA, c.m(640 + lado * 104 * s, _mix(-1300, y - 8, baja)), c.m(640 + lado * 170, -1400), max(3, round(6 * c.z)))
    _colgada(c, e, 640 + (mx - 640) * (1 - k), y, s, e.apellido.upper(), _dorsal(e), 3 * math.sin(t / 700) * k)
    if t < SUELTA + 60:
        agarra(c, e.p, p, 640)
    c.confeti(SUELTA + 700, 100, lento=.8)
    c.publico(796, 1.4, 1.3, 16)
    c.tono((250, 242, 255))
    _final_leyenda(e, c, 4700)


def ley_botines(e, c, t):
    """El clavo, los cordones y la luz que nadie quiso apagar."""
    CUELGA_, SALE = 2000, 3300
    c.cam((0, 700, 694, .8), (CUELGA_, 760, 694, .82), (SALE + 1400, 860, 684, .78), (5800, 900, 690, .8))
    c.fondo('vestuario', 'tarde', z0=.78, x0=700)
    c.oscuro(.5 * tramo(t, SALE, 1600))
    c.luz(1020, 330, 420, (150, 116, 60), .5 + .5 * tramo(t, SALE, 1200))
    U.pancarta(c, 480, -30, f"GRACIAS, {e.apellido.upper()}", 560)
    c.poli([(840, 118), (1200, 118), (1200, 146), (840, 146)], (170, 108, 66), 6)
    for q in (900, 1020, 1140):
        c.poli([(q - 9, 140), (q + 9, 140), (q + 9, 172), (q - 9, 172)], ORO, 4)
    pose, x = anda(0, CUELGA_ - 700, 60, 790, serie((CUELGA_ - 700, 'parado'), (CUELGA_, CUELGA, _suave), (CUELGA_ + 400, CUELGA), (CUELGA_ + 900, {**POSES['parado'], 'ca': 14}), (SALE, {**POSES['parado'], 'ca': 14})))
    if t < CUELGA_:
        p = c.actor(e.p, pose, x)
        mx, my = c.parte(e.p, p, 'mano2', x(t))
        k = tramo(t, CUELGA_ - 300, 300)
        U.botines(c, _mix(mx, 1020, k), _mix(my, 168, k), .82, 10 * math.sin(t / 200))
    else:
        U.botines(c, 1020, 168, .82, 16 * math.sin((t - CUELGA_) / 260) * math.exp(-(t - CUELGA_) / 1500))
        if t < SALE:
            c.actor(e.p, pose, x)
        else:                                                             # se va por donde vino, y vuelve a mirar
            sale, xs = anda(SALE, SALE + 2600, 790, -500)
            c.actor(e.p, cambia(SALE, pose, sale, 200), xs, 0, True)
    pj, xj = anda(SALE + 900, SALE + 2000, 1800, 1270, serie((SALE + 2000, {**POSES['parado'], 'ca': -24}), (SALE + 2500, {**POSES['parado'], 'ca': -24})))
    if t > SALE + 900:
        c.actor(e.p_joven, pj, xj, 10, True)
    c.tono((255, 240, 224), 1.1)
    c.titular(300, "Los colgó despacio. El clavo llevaba años esperando.", y=626)


def _pared(e: Any) -> pygame.Surface:
    uno, dos = tuple(e.ficha['principal']), tuple(e.ficha['secundario'])
    s = pygame.Surface((1000, 720), pygame.SRCALPHA)
    s.fill(uno)
    for i in range(12):
        a = i * math.tau / 12
        pygame.draw.polygon(s, dos, [(500, 330), (500 + math.cos(a - .11) * 800, 330 + math.sin(a - .11) * 800), (500 + math.cos(a + .11) * 800, 330 + math.sin(a + .11) * 800)])
    return s


def ley_mural(e, c, t):
    """En el barrio ya le pintaron la pared más grande."""
    P0, D = 400, 2300
    k = _01((t - P0) / D)
    c.cam((0, 640, 676, .7), (P0 + D, 640, 668, .66), (7000, 640, 655, .6), golpes=((P0 + D + 60, 14),), sitio=4500)
    c.fondo('calle', 'tarde', z0=.68)
    c.poli([(120, -130), (1160, -130), (1160, SUELO - 40), (120, SUELO - 40)], (238, 206, 172), 10)
    pared = c.capa(('pared', e.m['club'], c.uno), lambda: _pared(e))
    cam = U.camiseta(c, e.club, e.apellido.upper(), _dorsal(e), 460)
    if pared is not None and cam is not None:
        mural = c.capa(('mural leyenda', e.apellido, c.uno, str(_dorsal(e))), lambda: _junta(pared, cam))
        filas = 6
        for f in range(filas):                                            # brochazo por brochazo, de ida y de vuelta
            u = _01(k * filas - f)
            if u <= 0:
                continue
            w, h = max(1, round(1000 * u)), 120
            parte = mural.subsurface((0 if f % 2 == 0 else 1000 - w, f * h, w, h))
            x0, y0 = c.m(140 if f % 2 == 0 else 1140 - w, -110 + f * h)
            x1, y1 = c.m((140 if f % 2 == 0 else 1140 - w) + w, -110 + (f + 1) * h)
            c.s.blit(pygame.transform.smoothscale(parte, (max(1, round(x1) - round(x0)), max(1, round(y1) - round(y0)))), (round(x0), round(y0)))
    if t > P0 + D:
        c.haces(CALIDO, 4, .22)
    pinta = lambda q, i=0: {**POSES['senala'], 'b2': 128 + 26 * math.sin(q / 150 + i), 'c2': 10, 'a2': 1}  # noqa: E731
    pelado = gente('pelado del mural', c.uno, PAPEL, (70, 80, 120), edad=16, barba='')
    c.actor(_hincha(e, 1), cambia(P0 + D, pinta, _aplaude(1)), 190, 10)
    c.actor(_hincha(e, 3), cambia(P0 + D, lambda q: pinta(q, 2), _aplaude(2)), 1110, 10, True)
    llega, x = anda(P0 + D - 500, P0 + D + 700, -400, 440, serie((P0 + D + 700, {**POSES['parado'], 'ca': -26}), (P0 + D + 1400, {**POSES['parado'], 'ca': -26}), (P0 + D + 1700, 'brazos', _rebote), (P0 + D + 2900, 'pose')))
    if t > P0 + D - 500:
        c.actor(e.p, llega, x)
    pp, xp = anda(P0 + D, P0 + D + 1000, 1700, 880, fiesta(2, 60), True)
    if t > P0 + D:
        c.actor(pelado, pp, xp, 0, True, .72)
        _balon(c, 760, 668, t * .02 * (1 - tramo(t, P0 + D + 1000, 600)))
    c.confeti(P0 + D, 100)
    c.tono((255, 246, 236))
    c.titular(300, "Tres vecinos, nueve tarros de pintura y una sola discusión: la nariz.", y=626, hasta=P0 + D + 300)
    c.estampa("GRACIAS", (W // 2, 590), P0 + D + 500, 116, -2, hasta=4350)
    _final_leyenda(e, c, 4500)


def _junta(pared: pygame.Surface, cam: pygame.Surface) -> pygame.Surface:
    s = pared.copy()
    k = min(1.0, 640 / cam.get_height())
    r = pygame.transform.smoothscale(cam, (round(cam.get_width() * k), round(cam.get_height() * k)))
    s.blit(r, r.get_rect(center=(500, 330)))
    return s


# ════════════════════════════════════════════════════════════ tu llegada a otro club
def _final_llegada(e, c, desde: float) -> None:
    de = str(e.m.get('de') or '')
    c.cinta(desde, f"{e.m['club']} es tu nueva casa", f"En {de} todavía guardan tu taza. Por si acaso." if de else "La taza nueva ya tiene tu nombre. Casi bien escrito.")


def _caja(c, x: float, y: float, s: float = 1.0) -> None:
    """La caja de la mudanza: una planta, un balón y tres libretas."""
    def crear():
        q = pygame.Surface((300, 260), pygame.SRCALPHA)
        pygame.draw.polygon(q, TINTA, [(56, 120), (40, 20), (92, 60), (104, 6), (126, 64), (170, 26), (150, 120)])
        pygame.draw.polygon(q, (90, 190, 96), [(66, 114), (54, 40), (94, 74), (105, 26), (120, 76), (156, 46), (140, 114)])
        pygame.draw.rect(q, TINTA, (176, 60, 74, 70))
        pygame.draw.rect(q, (226, 70, 60), (182, 66, 28, 60))
        pygame.draw.rect(q, (80, 130, 220), (214, 74, 30, 52))
        pygame.draw.polygon(q, TINTA, [(14, 108), (286, 108), (270, 254), (30, 254)])
        pygame.draw.polygon(q, (214, 160, 100), [(24, 118), (276, 118), (262, 246), (38, 246)])
        pygame.draw.rect(q, (244, 214, 160), (128, 118, 44, 128))
        return q
    c.imagen(c.capa(('caja mudanza',), crear), x, y, s)


# talla -> (letrero del túnel, lo que se lee en el pasillo, fondo y luz de la cancha, lo que se lee al recibir la camiseta)
CASAS = {
    'gigante': ("AQUÍ SE GANA", "Pasillo nuevo, caja vieja, el mismo susto.", 'bengalas', 'fiesta', "Tu apellido, cosido en oro. Ya no hay excusas."),
    'grande': ("AQUÍ SE CORRE", "Pasillo nuevo, caja vieja, el mismo susto.", 'bengalas', 'fiesta', "Tu apellido en la espalda. Y todo el estadio leyéndolo."),
    'modesto': ("CUIDADO CON EL ESCALÓN", "El túnel es corto. El recibimiento, no tanto.", 'tribuna_dia', 'tarde', "La cosió la señora de la tienda. Le quedó derechita."),
    'dormido': ("CAMPEONES 1987", "Aquí hubo fiestas. Alguien guardó los adornos.", 'estadio_vacio', 'noche', "Prendieron las torres para ti. Hacía años."),
    'humilde': ("GOLPEE ANTES DE ENTRAR", "El túnel también es la bodega. Permiso.", 'tribuna_dia', 'dia', "El número es de cinta. El cariño, no."),
}


CAJA = _sujeta(104, 60)


def _casa(e: Any) -> str:
    return e.m.get('talla') if e.m.get('talla') in CASAS else 'modesto'


def _apodo(e: Any) -> str:
    return e.dt_nombre.split()[-1].upper()


def _pasillo(e, c, t, SALE: float) -> None:
    """Camina hacia la luz con la caja en las manos."""
    letrero, texto = CASAS[_casa(e)][:2]
    k = _acelera(t / SALE)
    c.cam((0, 640, 640, .6), (SALE, 640, 700, .84))
    c.fondo('tunel', 'noche', z0=.62, sube=10)
    c.luz(640, 330, 280 + 900 * k, (255, 246, 216), .5 + .5 * k, mundo=False)
    c.imagen(U.rotulo(c, letrero, 44, c.uno if sum(c.uno) < 560 else (40, 44, 80), PAPEL, 5), 640, c.cy + (62 - H / 2) / c.z, (.74 + .1 * k) / c.z)     # pegado al arco, que casi no se mueve
    p = {**_hacia_aqui(t), **{q: CAJA[q] for q in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2', 'manos', 'delante')}, 'ca': -4}
    sube = 7 * abs(math.sin(t / 190))
    c.actor(e.dt, p, 640, sube)
    mx, my = c.manos(e.dt, p, 640, False, sube)
    _caja(c, mx, my - 36, .72)
    agarra(c, e.dt, p, 640, sube)
    c.tono((236, 238, 255), 1.1)
    c.titular(250, texto, y=628, hasta=SALE - 250)
    if c.s is not None and k > .75:
        s = c.capa(('blanco tunel',), lambda: pygame.Surface((W, H)))
        s.fill((255, 250, 234))
        s.set_alpha(round(255 * (k - .75) * 4))
        c.s.blit(s, (0, 0))


def _fiesta_de_casa(e, c, t, DA: float) -> None:
    """Lo propio de cada club, detrás de todos, cuando la camiseta cambia de manos."""
    casa = _casa(e)
    if casa in ('gigante', 'grande'):
        for i, x in enumerate((-40, 1320)):
            c.humo(x, 690, c.uno, 0, 8, 620, 150)
        if casa == 'gigante':
            c.fuegos(tuple((DA + 200 + i * 420, x, y, color, 170) for i, (x, y, color) in enumerate(((250, 150, ORO), (1030, 130, (120, 190, 255)), (640, 90, (255, 120, 120)), (380, 110, (150, 240, 160)), (930, 170, ORO)))))
    elif casa == 'modesto':
        for x in (222, 1058):                                             # los palos que la sostienen
            c.poli([(x - 7, -214), (x + 7, -214), (x + 7, 634), (x - 7, 634)], (170, 108, 66), 4)
        U.pancarta(c, 640, -150, f"ESTA ES TU CASA, {_apodo(e)}", 860)
    elif casa == 'dormido':
        n = sum(t > DA + i * 260 for i in range(4))
        c.oscuro(.6 - .15 * n)
        for i, x in enumerate((130, 1150, 400, 880)):
            ms = DA + i * 260
            if t > ms:
                q = 1 - .7 * math.exp(-(t - ms) / 170) * (ruido(int(t / 40) + i) > .5)
                c.luz(x, 70, 300, (150, 150, 190), q, mundo=False)
                c.luz(x, 76, 80, (255, 255, 255), q, mundo=False)


def lle_estadio(e, c, t):
    """El túnel, la luz y el capitán que cruza la cancha con una camiseta: lleva tu nombre."""
    SALE, DA = 1900, 3500
    if t < SALE:
        return _pasillo(e, c, t, SALE)
    casa = _casa(e)
    _l, _t, fondo, luz, texto = CASAS[casa]
    c.capa(('blanco tunel',), lambda: pygame.Surface((W, H)))
    c.cam((SALE, 640, 690, .86), (SALE + 1000, 660, 640, .66, _frena), (DA, 660, 640, .7), (DA + 700, 620, 644, .7), (5100, 620, 644, .7), (5900, 640, 640, .62), (7800, 640, 640, .6), golpes=((SALE, 14), (DA + 200, 9)), sitio=5400)
    c.fondo(fondo, luz, z0=.66, sube=30)
    if luz in ('fiesta', 'noche'):
        c.haces(CALIDO, 5, .3 if casa != 'dormido' else .3 * tramo(t, DA + 800, 500), junto=t > DA)
    if t > DA:
        c.rayos(600, 330, (110, 86, 40), 16, .6 * tramo(t, DA, 400))
    _fiesta_de_casa(e, c, t, DA)
    if casa in ('gigante', 'grande'):
        c.flashes(16, 40, 340)
    for i, x in ((0, 130), (1, 320), (2, 1010), (3, 1200)):               # el plantel, un paso atrás
        c.actor(e.otros[i], cambia(DA + 250 + i * 80, _aplaude(i), _aplaude(i + 1) if casa == 'modesto' else fiesta(i, 70)), x, 60, x > 640, .84, principal=False)
    DEJA = SALE + 700                                                     # la caja, al piso, para tener las manos libres
    pose = serie((SALE, {**CAJA, 'ca': -20}), (DEJA - 300, {**CAJA, 'ca': -20}), (DEJA, {**AGACHA, 'to': 44, **{q: CAJA[q] for q in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2', 'manos', 'delante')}}), (DEJA + 120, AGACHA), (DEJA + 420, 'parado'), (DA - 300, {**POSES['parado'], 'ca': -4}), (DA, {**SOSTIENE, 'ca': 18}, _frena),
                 (DA + 700, {**SOSTIENE, 'ca': 18}), (DA + 1000, {**SOSTIENE, 'ca': -8, 'bo': 1}), (9e6, {**SOSTIENE, 'ca': -8, 'bo': 1}))
    izq = t < DEJA + 420                                                   # se inclina hacia la izquierda para dejarla
    p = c.actor(e.dt, pose, 560, 0, izq)
    mx, my = c.manos(e.dt, p, 560, izq)
    baja = tramo(t, DEJA - 40, 160, _acelera)
    _caja(c, _mix(mx, 400, baja), _mix(my - 36, SUELO - 84, baja), .72)
    if baja <= 0:
        agarra(c, e.dt, p, 560, 0, izq)
    if casa == 'humilde':
        xp = _mix(-500, 190, _frena(_01((t - SALE - 500) / 1500)))
        c.sombra(xp, 110)
        U.cosa(c, 'perro', xp, 612 - 26 * abs(math.sin(t / 95)) * (xp < 186), .62, 0)
    trae = lambda tt: {**paso(abs(1700 - xc(tt))), **{q: SOSTIENE[q] for q in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2', 'manos', 'delante')}}  # noqa: E731
    _p, xc = anda(SALE + 300, DA - 350, 1700, 830)
    capi = serie((DA - 350, trae), (DA - 200, SOSTIENE), (DA, SOSTIENE), (DA + 350, respira('pose', 3)), (9e6, respira('pose', 3)))
    f = trae if t < DA - 350 else capi
    pc = c.actor(e.p, f, xc, 0, True)
    ax, ay = c.manos(e.p, pc, xc(t), True)
    k = tramo(t, DA - 160, 320)
    _colgada(c, e, _mix(ax, mx, k), _mix(ay, my, k), .54, _apodo(e), 1)
    if k <= 0:
        agarra(c, e.p, pc, xc(t), 0, True)
    elif k >= 1:
        agarra(c, e.dt, p, 560)
    if t > DA:
        c.confeti(DA, 130 if casa in ('gigante', 'grande') else 60)
    if casa in ('gigante', 'grande'):
        c.canon(DA + 60, 40, 640, 1, 60)
        c.canon(DA + 90, 1240, 640, -1, 60)
    c.publico(796, 1.4, 1.3, 28 if t > DA else 12, 2 if casa in ('gigante', 'grande') else 1)
    c.destello(SALE, 620)
    c.tono((255, 248, 240) if luz != 'noche' else (240, 242, 255))
    c.titular(DA + 200, texto, y=628, hasta=5250)
    _final_llegada(e, c, 5450)


# talla -> (color del carro o None si es el del club, letrero del techo, luz de la calle, lo que se lee)
CARROS = {
    'gigante': ((44, 48, 64), '', 'tarde', "Toda una carrera cabe en un baúl. La planta, no."),
    'grande': (None, '', 'dia', "Toda una carrera cabe en un baúl. La planta, no."),
    'modesto': ((250, 200, 50), 'TAXI', 'tarde', "El taxista no cobró. Pidió un lateral izquierdo."),
    'dormido': ((126, 120, 128), '', 'gris', "El carro del club salió campeón en 1987. Todavía arranca."),
    'humilde': ((214, 120, 84), '', 'dia', "El carro llegó. Con ayuda, pero llegó."),
}


def _bufanda(c, e: Any):
    """La del club, abierta: rayas en las puntas, flecos y el nombre en el medio."""
    nombre = (getattr(e.club, 'nombre_corto', '') or e.m['club']).upper()

    def crear():
        s = pygame.Surface((900, 150), pygame.SRCALPHA)
        letra = PAPEL if Y._luz(c.uno) < .55 else TINTA
        for i in range(12):
            for x in (4, 868):
                pygame.draw.rect(s, TINTA, (x, 14 + i * 10, 30, 9))
                pygame.draw.rect(s, c.dos, (x + 2, 16 + i * 10, 26, 5))
        pygame.draw.rect(s, TINTA, (28, 6, 844, 134), border_radius=8)
        pygame.draw.rect(s, c.uno, (36, 14, 828, 118), border_radius=4)
        for x in (60, 104, 762, 806):
            pygame.draw.rect(s, c.dos, (x, 14, 26, 118))
        M.texto(s, nombre, (450, 76), 84, 'titulo', letra, 'center', 600, 30)
        return s
    return c.capa(('bufanda', nombre, c.uno, c.dos), crear)


def _estira(c, e, p, pose: dict, x: float, espejo: bool = False, s: float = 1.0, sobra: float = 90) -> tuple:
    """La bufanda de mano a mano, con los puños cerrados encima. Devuelve (centro, ancho, giro)."""
    a, b = sorted(c.parte(p, pose, m, x, espejo, 0, s) for m in ('mano1', 'mano2'))
    ancho, giro = math.hypot(b[0] - a[0], b[1] - a[1]) + sobra * s, math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))
    c.imagen(_bufanda(c, e), (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 14 * s, ancho / 900, giro)
    agarra(c, p, pose, x, 0, espejo, s)


def _baja_del_carro(e, c, t, casa: str, PARA: float) -> None:
    """El carro con la mudanza en el techo; en el club humilde lo empuja un compañero."""
    color, letrero, _luz, _texto = CARROS[casa]
    color = color or (c.uno if sum(c.uno) < 700 else (236, 92, 74))
    xc = _mix(-1300, 250, _frena(_01(t / PARA)))
    brinco = (9 if casa in ('dormido', 'humilde') else 4) * abs(math.sin(t / 80)) * (t < PARA)
    if casa == 'humilde':
        empuja = {**POSES['da_la_mano'], 'to': 56, 'gi': 40, 'ca': -14, 'b1': 34, 'c1': 14, 'b2': 40, 'c2': 10, 'manos': ('abierta', 'abierta')}
        c.actor(e.p_viejo, lambda q: {**paso(xc + 1300, to=56, ca=-14), **{k: empuja[k] for k in ('b1', 'c1', 'b2', 'c2', 'manos')}} if t < PARA else E.intermedia(empuja, _saluda(q), tramo(q, PARA + 200, 500)), xc - 650, 8)
    if casa == 'dormido':
        c.humo(xc - 440, 640, (150, 146, 150), -3000, 7, 260, 70)
    for i, (dx, s) in enumerate(((-150, .7), (40, .8)) if not letrero else ((-190, .66), (120, .6))):      # la mudanza, amarrada con fe
        _caja(c, xc + dx, 690 - 322 - 86 * s - brinco * 2 + (4 * math.sin(t / 60 + i) if t < PARA else 0), s)
    U.carro(c, xc, color, letrero, e.club, 1.5, xc * 1.2, brinco)


def lle_carro(e, c, t):
    """Se baja del carro con la mudanza encima; alguien muy chiquito le entrega su bufanda, y con eso ya es del club."""
    PARA, BAJA, DA, ALZA = 1400, 1500, 3000, 3900
    casa = _casa(e)
    c.cam((0, 240, 640, .56), (PARA, 520, 640, .62), (DA, 780, 640, .68), (ALZA - 200, 780, 640, .69), (ALZA + 500, 700, 640, .6, _frena), (7800, 620, 640, .575), golpes=((PARA, 6), (ALZA + 200, 9)), sitio=5400)
    c.fondo('calle', CARROS[casa][2], z0=.66)
    if casa == 'gigante':
        c.flashes(12, 200, 480, 700)
    if t > ALZA:
        c.rayos(770, 60, (110, 86, 40), 16, .55 * tramo(t, ALZA, 400))
    if casa != 'dormido':
        for x in (270, 870):                                             # la pancarta cuelga de los balcones
            if c.s is not None:
                pygame.draw.line(c.s, TINTA, c.m(x, -230), c.m(x + (x - 570) * 2, -420), max(2, round(5 * c.z)))
        U.pancarta(c, 570, -190, f"ESTA ES TU CASA, {_apodo(e)}", 640)
    for i, x in ((0, 1130), (1, 1280)):
        q = _hincha(e, i * 2)
        pose = c.actor(q, cambia(ALZA + i * 90, respira('pose', i), fiesta(i, 60)) if i else {**POSES['pose'], 'b2': 150, 'c2': 12, 'a2': 1, 'manos': ('puño', 'puño')}, x, 60, True, .86, principal=False)
        if i == 0:
            mx, my = c.parte(q, pose, 'mano2', x, True, 60, .86)
            c.bandera(mx, my, 230, -10 + 12 * math.sin(t / 280), 0, .85)
            agarra(c, q, pose, x, 60, True, .86, (2,))
    c.actor(e.otros[0], cambia(ALZA + 200, _aplaude(1), fiesta(2, 60)), 1430, 60, True, .86, principal=False)
    X = 770
    camina, x = anda(BAJA, DA - 300, 420, X, 'parado')
    pose = serie((DA - 300, camina), (DA - 50, {**POSES['da_la_mano'], 'to': 20, 'ca': 24}), (DA + 250, _sujeta(122, 128, 20), _frena), (9e6, _sujeta(122, 128, 20)))
    f = camina if t < DA - 300 else pose if t < ALZA - 200 else _levanta(ALZA - 200, 460, 122, 128, 380, (20, -14))
    if BAJA <= t < BAJA + 700:                                            # sale por el otro lado, por detrás del carro
        c.actor(e.dt, f, x, 14)
    _baja_del_carro(e, c, t, casa, PARA)
    peque = gente('el más chiquito del barrio', c.uno, PAPEL, (60, 70, 110), edad=17, barba='nada')
    N = .62
    corre, xk = anda(DA - 1300, DA - 250, 1750, 985, 'parado', True)
    trae = lambda tt: {**corre(tt), **{q: _sujeta(122, 110)[q] for q in ('b1', 'c1', 'a1', 'b2', 'c2', 'a2', 'manos', 'delante')}}  # noqa: E731
    despues = serie((DA - 250, trae), (DA, _sujeta(122, 110, -26)), (DA + 300, {**POSES['pose'], 'ca': -26}), (ALZA + 100, {**POSES['pose'], 'ca': -26}), (ALZA + 400, fiesta(3, 90)), (9e6, fiesta(3, 90)))
    dt = c.actor(e.dt, f, x) if t >= BAJA + 700 else None
    if t > DA - 1300:
        pn = c.actor(peque, trae if t < DA - 250 else despues, xk, 0, True, N)
        if t < DA + 60:
            _estira(c, e, peque, pn, xk(t), True, N)
    if t >= DA + 60 and dt is not None:
        _estira(c, e, e.dt, dt, X)
    c.confeti(ALZA, 110 if casa in ('gigante', 'grande') else 60)
    if casa == 'dormido':
        c.lluvia(60, 660)
    c.publico(796, 1.4, 1.2, 22, 2 if casa in ('gigante', 'grande') else 1)
    c.tono((255, 250, 240))
    c.titular(300, CARROS[casa][3], y=628, hasta=ALZA - 100)
    _final_llegada(e, c, 5450)


ESCENAS = {
    'asc_escalon': (asc_escalon, 5800, 2960, 'tinta'), 'asc_bus': (asc_bus, 6400, 1500, 'barrido'),
    'asc_hombros': (asc_hombros, 5800, 1100, 'tinta'), 'asc_puerta': (asc_puerta, 6600, 1700, 'barrido'),
    'desc_lluvia': (desc_lluvia, 5800, None, 'tinta'), 'desc_tunel': (desc_tunel, 6800, None, 'tinta'),
    'desc_luces': (desc_luces, 5800, None, 'tinta'), 'desc_promesa': (desc_promesa, 7000, None, 'destello'),
    'fich_tunel': (fich_tunel, 4800, None, 'tinta'), 'fich_estadio': (fich_estadio, 6200, 950, 'destello'),
    'fich_aeropuerto': (fich_aeropuerto, 5600, 3700, 'tinta'), 'fich_prensa': (fich_prensa, 6600, None, 'destello'),
    'deb_consejo': (deb_consejo, 5000, None, 'tinta'), 'deb_entra': (deb_entra, 6600, 2650, 'destello'),
    'deb_tablero': (deb_tablero, 5600, 3700, 'tinta'), 'deb_toque': (deb_toque, 7000, 3200, 'barrido'),
    'gol_lluvia': (gol_lluvia, 6000, 1950, 'tinta'), 'gol_red': (gol_red, 6600, 3060, 'tinta'),
    'par_pasillo': (par_pasillo, 6400, 3150, 'tinta'), 'par_silla': (par_silla, 6600, 1750, 'tinta'),
    'ley_vuelta': (ley_vuelta, 5800, None, 'tinta'), 'ley_adios': (ley_adios, 7000, 2300, 'destello'),
    'ley_botines': (ley_botines, 5800, None, 'tinta'), 'ley_mural': (ley_mural, 7000, 2800, 'tinta'),
    'lle_estadio': (lle_estadio, 7400, 3500, 'tinta'), 'lle_carro': (lle_carro, 7400, 4000, 'tinta'),
}
