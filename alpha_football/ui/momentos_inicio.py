# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL PRIMER DÍA
Tu llegada, la oficina y el primer encuentro con el plantel, según la talla del club (dos versiones de cada una), y la fundación de un club propio
según su historia. Cuál versión sale lo decide momentos.py.
"""
from __future__ import annotations

import math
from typing import Any

import pygame

from alpha_football.ui import copas, esqueleto as E, gol_animado as G, manga as M, momentos_color as C, momentos_utileria as U, vinetas as V
from alpha_football.ui.esqueleto import POSES, corriendo
from alpha_football.ui.gol_animado import _01, _acelera, _frena, _mix, _rebote, _suave
from alpha_football.ui.momentos_campeon import AGACHA, OFRECE, TIRADO, _arco, _hincha, pais_de
from alpha_football.ui.momentos_carrera import _aplaude, _balon, agarra
from alpha_football.ui.momentos_motor import CALIDO, ORO, PAPEL, SUELO, TINTA, H, Toma, W, anda, cambia, fiesta, habla, respira, ruido, serie, tramo

# talla -> versión -> (lo que se lee al llegar, lo que dice el presidente, lo que respondes)
LLEGADAS = {
    'gigante': {'a': ("Cien cámaras y una sola pregunta: ¿cuándo ganamos?", "Aquí segundo es el primero de los que perdieron. Bienvenido.", "¿Y dónde está el baño?"),
                'b': ("Doce fotógrafos vieron el carro antes que tú.", "Esa vitrina tiene un hueco. No me gustan los huecos.", "Lo mido y vuelvo.")},
    'grande': {'a': ("La hinchada fue a recibirte. Y a tomarte la medida.", "Este año queremos pelear arriba. Con la boca cerrada, eso sí.", "Arriba y callados. Entendido."),
               'b': ("Banderazo en la puerta. Los vecinos ya no preguntan.", "¿Oye eso? Son ellos. Y todavía no ha dirigido.", "Mejor firmo rápido.")},
    'modesto': {'a': ("Te esperaba medio barrio y un taxi con el escudo pintado.", "Plata no hay mucha. Ganas, para regalar.", "Con ganas arrancamos."),
                'b': ("Llegaste a pie. El estadio queda a la vuelta de la panadería.", "La camiseta se la cosió mi señora. El número también.", "Se nota el cariño.")},
    'dormido': {'a': ("Segunda división. La placa del estadio todavía dice «campeones».", "Este club no nació para esta división. Sáquenos de aquí.", "Empaquen, que nos vamos."),
                'b': ("La última copa llegó cuando la televisión era en blanco y negro.", "La luz la pagamos ayer. Lo demás es cosa suya.", "Con luz ya se ve el arco.")},
    'humilde': {'a': ("Una cancha, un perro titular y once camisetas casi iguales.", "La nómina cabe en una servilleta. ¿Todavía quiere el puesto?", "El perro se queda. Yo también."),
                'b': ("El arco lleva veinte años de pie. Bueno, llevaba.", "Le presento la oficina. Cuando llueve, sesionamos en la gallera.", "Me encanta la vista.")},
}
# historia -> (lo que se lee, lo que dice el presidente, lo que respondes)
FUNDACIONES = {
    'magnate': ("Un magnate compró una idea entre dos almuerzos.", "Quiero la copa antes de Navidad. ¿Necesita más ceros?", "Con dos ceritos más arrancamos."),
    'cantera': ("Todo empezó con una escuelita y un solo par de guayos.", "No hay para fichar. Pero mire a esos pelados.", "Con esos pelados me alcanza."),
    'tacano': ("La luz se apaga a las seis. En punto.", "Balones hay tres. Cuídelos como si fueran suyos: lo son, si se pierden.", "¿Y las redes van aparte?"),
    'gigante': ("Cien mil hinchas, mil goteras y una vitrina llena de polvo.", "Fuimos grandes. Ayúdenos a que se note otra vez.", "Primero, un balde para la gotera."),
    'barrio': ("Lo fundaron entre la rifa y el asado.", "La tribuna la pintaron los vecinos. El arco lo pone usted.", "Yo traigo la red."),
    'laboratorio': ("El presidente es una hoja de cálculo con zapatos.", "Según el modelo, usted sonríe un 12 % menos de lo ideal.", "Suba la muestra."),
    'personalizada': ("Nadie creía que hiciera falta otro club. Hacía falta este.", "Las reglas las puso usted. Ahora toca cumplirlas.", "Eso me pasa por escribir."),
}
FIRME = {**POSES['cruzado'], 'ca': 0}
ESPERA = {**POSES['cruzado'], 'ca': -4}
RELOJ = E._pose(pies=(-52, 54, 2.5), to=3, gi=18, ca=26, a1=1, a2=1, mano1=(-62, -22, 1), mano2=(14, -150, -1), manos=('puño', 'puño'), delante=True)
SOPLA = {**POSES['pose'], 'to': 22, 'ca': 14, 'bo': .7}


def presidente(e: Any) -> Any:
    if getattr(e, 'presi', None) is None:
        from alpha_football.ui.laminas import tecnico_rival
        e.presi = C.gente(f"presidente de {e.m['club']}", (120, 60, 84), PAPEL, traje=True, edad=63,
                          **{k: v for k, v in tecnico_rival({'nombre': f"Presidente de {e.m['club']}", 'edad': 63}, e.m['club']).rasgos.items() if k != 'extras'})
    return e.presi


def _textos(e: Any, v: str) -> tuple:
    return LLEGADAS.get(e.m.get('talla'), LLEGADAS['modesto'])[v] if e.m['tipo'] == 'inicio' else FUNDACIONES.get(e.m.get('historia'), FUNDACIONES['personalizada'])


def charla(e, c, v: str, t1: float = 1000, t2: float = 3100) -> None:
    """El presidente (a la izquierda) dice lo suyo y tú contestas."""
    _t, dice, responde = _textos(e, v)
    c.globo(t1, dice, (70, 40, 500, 116), (440, 198))
    c.globo(t2, responde, (740, 62, 420, 92), (820, 198))


def ficha_del_dia(e, c, desde: float) -> None:
    m, f = e.m, e.m.get('jugador') or {}
    c.cinta(desde, f"{'Primera' if m.get('division', 1) == 1 else 'Segunda'} división. Once de media {m.get('media')}. ${m.get('caja', 0) / 1e6:,.0f} M en la caja",
            f"Tu figura: {f.get('nombre', '')} {f.get('apellido', '')}, {f.get('overall')}. Desde hoy, todo es culpa tuya.")


def nombre_grande(e, c, desde: float, hasta: float, y: int = 566) -> None:
    c.estampa(e.m['club'].upper(), (W // 2, y), desde, 112, 2, c.uno if sum(c.uno) < 640 else TINTA, PAPEL, 1100, hasta)


def _luces(c, n: int = 3, color: tuple = (86, 78, 52)) -> None:
    for i in range(n):
        c.luz(200 + i * 440, 30, 380, color, .7)


# ════════════════════════════════════════════════════════════ LA LLEGADA
def llegada_gigante_a(e, c, t):
    c.cam((0, 420, 690, .74), (1500, 640, 710, .8), (2300, 640, 780, .94, _frena), (3300, 640, 776, .93), (4200, 640, 668, .74), (5200, 640, 664, .72), golpes=((1700, 9),))
    c.fondo('sala_prensa', 'dia', z0=.8)
    c.haces((255, 250, 255), 4, .14)
    c.flashes(14, 150, 520, 520)
    ciega = {**POSES['lamento'], 'b1': -118, 'c1': -96, 'b2': 20, 'c2': 20, 'to': -8, 'ca': -10}
    pose, x = anda(0, 1700, -140, 640, serie((1700, 'pose'), (1950, ciega, _frena), (3100, ciega), (3500, 'pose'), (4000, 'brazos', _rebote), (5200, 'brazos')))
    c.actor(e.dt, pose, x)
    c.flashes(20, 300, 700, 420, r=120)
    if c.s is not None:                                                  # los micrófonos, que se asoman por abajo
        for i in range(9):
            mx, sube = 70 + i * 142, 70 + ruido(i + 3) * 80 + math.sin(t / 380 + i * 1.3) * 9
            y = H - sube * _rebote(_01((t - 1500 - i * 70) / 420))
            if y < H - 2:
                color = (c.uno, (240, 80, 60), (255, 206, 70), (90, 180, 230))[i % 4]
                pygame.draw.line(c.s, TINTA, (mx, y + 20), (mx + (i - 4) * 16, H + 120), 24)
                pygame.draw.circle(c.s, TINTA, (mx, y), 33)
                pygame.draw.circle(c.s, (92, 92, 108), (mx, y), 27)
                pygame.draw.circle(c.s, (160, 160, 178), (mx - 8, y - 9), 8)
                pygame.draw.rect(c.s, TINTA, (mx - 31, y + 24, 62, 32))
                pygame.draw.rect(c.s, color, (mx - 26, y + 29, 52, 22))
    c.destello(1720, 360)
    c.tono()
    c.titular(400, _textos(e, 'a')[0])


def llegada_gigante_b(e, c, t):
    P = 1500
    xc = _mix(-1100, 470, _frena(_01(t / P)))
    c.cam((0, 300, 660, .58), (P, 640, 668, .66), (3400, 700, 676, .72), (5200, 690, 674, .71), golpes=((P - 60, 14),))
    c.fondo('gala', 'noche', z0=.7, x0=640)
    c.haces(CALIDO, 5, .3)
    c.flashes(16, 120, 420)
    for i, (x0, x1, lado) in enumerate(((-900, 60, False), (2100, 1240, True))):     # los paparazis corren detrás
        q = C.gente(f"fotógrafo {i}", ((255, 190, 70), (110, 190, 170))[i], PAPEL, (64, 60, 84))
        pose, x = anda(300 + i * 300, 2100 + i * 200, x0, x1, respira({**POSES['muestra'], 'ca': 0}, i), True)
        p = c.actor(q, pose, x, 30, lado)
        if t > 2100 + i * 200:
            mx, my = c.manos(q, p, x1, lado, 30)
            c.poli([(mx - 34, my - 24), (mx + 34, my - 24), (mx + 34, my + 24), (mx - 34, my + 24)], (50, 46, 62), 6)
            c.luz(mx + (-40 if lado else 40), my, 130, (255, 255, 255), max(0, 1 - ((t + i * 400) % 900) / 160))
    if t > P + 250:                                                      # sale de detrás del carro
        k = tramo(t, P + 250, 500, _rebote)
        pose, x = anda(P + 900, 2900, 620, 980, serie((2900, 'pose'), (3300, 'brazos', _rebote), (4300, 'brazos'), (4700, 'puno', _rebote)))
        if t < P + 900:
            c.actor(e.dt, respira('pose'), 620, 30 * k + 10, sombra=False)
    frena = 10 * math.sin(max(0, t - P) / 60) * math.exp(-max(0, t - P) / 240) if t > P else 3 * abs(math.sin(t / 70))
    U.carro(c, xc, (74, 70, 104), '', e.club, 1.5, xc * 1.2, frena)
    if t >= P + 900:
        c.actor(e.dt, pose, x)
    c.luz(xc + 410, SUELO - 140, 230, (255, 236, 170), .9)
    c.tono()
    c.flashes(10, 300, 660, 700, r=120)
    c.titular(400, _textos(e, 'b')[0])


def llegada_grande_a(e, c, t):
    AGARRA = 2500
    c.cam((0, 300, 680, .7), (1800, 640, 690, .78), (AGARRA, 640, 720, .84), (AGARRA + 700, 640, 650, .64, _frena), (5200, 640, 650, .63), golpes=((AGARRA + 200, 12),))
    c.fondo('tribuna_dia', 'tarde', z0=.7, sube=20)
    c.haces(CALIDO, 3, .2)
    c.publico(c.m(0, 560)[1], .72, .75, 16, 2, detras=False)
    pose, x = anda(0, 1900, -200, 640, serie((1900, 'parado'), (2200, {**POSES['parado'], 'ca': -24, 'b2': 40}), (AGARRA, {**POSES['parado'], 'b2': 150, 'a2': 1, 'ca': -14}, _frena), (AGARRA + 300, G.ALZA_PUNO, _rebote),
                                            (AGARRA + 1100, {**G.ALZA_PUNO, 'to': 8}), (AGARRA + 1900, G.ALZA_PUNO), (AGARRA + 2700, {**G.ALZA_PUNO, 'to': 8})))
    if t < AGARRA:                                                       # la bandera viene por el aire
        u = tramo(t, AGARRA - 1000, 1000, lambda k: k)
        if t > AGARRA - 1000:
            c.bandera(_mix(1500, 740, u), 200 - 420 * u * (1 - u) * 4 * .5, 230, 200 * (1 - u) + 14, 0, .8)
    q = pose(t)
    if t >= AGARRA:
        mx, my = c.parte(e.dt, q, 'mano2', 640)
        c.bandera(mx, my, 300, 10 + 16 * math.sin((t - AGARRA) / 240), 0, .9)
    c.actor(e.dt, pose, x)
    c.confeti(AGARRA, 110)
    c.canon(AGARRA + 60, 40, 660, 1, 60)
    c.canon(AGARRA + 120, 1240, 660, -1, 60)
    c.publico(790, 1.4, 1.3, 26)
    c.tono((255, 246, 236))
    c.titular(400, _textos(e, 'a')[0])


def llegada_grande_b(e, c, t):
    c.cam((0, 640, 640, .52), (2200, 640, 660, .6), (3000, 640, 664, .64), (5200, 640, 655, .6), golpes=((2900, 14),), vaiven=8)
    c.fondo('calle', 'noche', z0=.58, sube=20)
    c.oscuro(.12)
    for i, x in enumerate((60, 420, 900, 1240)):
        c.humo(x, 660, c.uno if i % 2 == 0 else ORO, -1500 + i * 200, 5, 640, 130)
    for i, (x, lado) in enumerate(((-40, False), (200, False), (1080, True), (1290, True))):
        q = _hincha(e, i)
        p = c.actor(q, fiesta(i, 90), x, 30, lado)
        if i in (0, 3):
            mx, my = c.parte(q, p, 'mano2', x, lado, 30)
            c.bandera(mx, my, 260, (20 if lado else -20) + 14 * math.sin(t / 280 + i), i, .9)
    U.pancarta(c, 640, -150 + 10 * math.sin(t / 500), f"¡DALE, {e.dt_nombre.split()[-1].upper()}!", 760)
    pose, x = anda(300, 2500, -300, 640, serie((2500, 'pose'), (2700, AGACHA), (2950, G.ALZA_PUNO, _rebote), (3700, G.BAJA_PUNO), (4000, G.ALZA_PUNO, _rebote), (4800, 'brazos')))
    c.actor(e.dt, pose, x)
    c.confeti(2900, 120)
    c.publico(792, 1.4, 1.3, 28)
    c.haces((255, 180, 110), 4, .25)
    c.tono((255, 240, 244))
    c.titular(400, _textos(e, 'b')[0], y=626)


def llegada_modesto_a(e, c, t):
    P = 1500
    xc = _mix(-1200, 400, _frena(_01(t / P)))
    c.cam((0, 300, 668, .6), (P, 600, 676, .7), (3000, 720, 678, .72), (5200, 710, 676, .71), golpes=((P - 60, 9),))
    c.fondo('calle', 'dia', z0=.68)
    for i, x in enumerate((1120, 1290)):
        c.actor(_hincha(e, i + 1), cambia(2500, respira('pose', i), fiesta(i, 70)), x, 30, True)
    if t > P + 250:
        pose, x = anda(P + 800, 2600, 600, 920, serie((2600, 'pose'), (2900, 'da_la_mano', _rebote), (3700, 'da_la_mano'), (4100, 'brazos', _rebote)))
        if t < P + 800:
            c.actor(e.dt, respira('pose'), 600, 20, sombra=False)
    tose = 6 * math.sin(t / 45) * (P < t < P + 700)
    U.carro(c, xc, (255, 204, 60), f"TAXI · {e.m['club'].upper()}"[:26], e.club, 1.5, xc * 1.2, tose + 3 * abs(math.sin(t / 80)) * (t < P))
    for i in range(3):                                                   # el escape
        c.humo(xc - 420, SUELO - 50, (150, 146, 160), i * 500, 3, 120, 40)
    if t >= P + 800:
        c.actor(e.dt, pose, x)
    c.confeti(2600, 70)
    c.publico(796, 1.4, 1.2, 20, 1)
    c.tono((255, 250, 240))
    c.titular(400, _textos(e, 'a')[0])


def llegada_modesto_b(e, c, t):
    LLEGA, PATEA = 2300, 3500
    c.cam((0, 200, 672, .66), (LLEGA, 640, 676, .7), (PATEA, 660, 690, .78), (PATEA + 500, 720, 660, .66, _frena), (5200, 720, 656, .65), golpes=((PATEA + 40, 12),))
    c.fondo('calle', 'tarde', z0=.68, x0=560)
    for i, (x1, s) in enumerate(((1040, .68), (1180, .6), (330, .64))):     # los pelados del barrio
        q = C.gente(f"pelado {i}", (c.uno, (255, 206, 90), (240, 120, 90))[i], PAPEL, (70, 80, 120), edad=16, barba='')
        pose, x = anda(200 + i * 150, LLEGA - 200 + i * 80, -500 - i * 170, x1, cambia(PATEA + 200, respira('pose', i), fiesta(i, 110)), True)
        c.actor(q, pose, x, 26, t > LLEGA and x1 > 640, s)
    domina = lambda q: {**POSES['domina'], 'm1': 44 + 14 * math.sin(q / 105), 'r1': 70 + 12 * math.sin(q / 105)}  # noqa: E731
    pose, x = anda(0, LLEGA, -160, 640, cambia(LLEGA + 200, respira('parado'), serie((LLEGA + 460, domina(0)), (PATEA - 260, {**POSES['remate'], 'to': -8}), (PATEA, 'zapatazo', _acelera), (PATEA + 600, 'pose', _suave),
                                                                                     (PATEA + 1000, 'brazos', _rebote))))
    c.actor(e.dt, pose, x)
    if t < LLEGA + 300:
        bx, by = _mix(-460, 700, tramo(t, 200, LLEGA + 100, _suave)), 660 - abs(math.sin(t / 240)) * 70
    elif t < PATEA:
        u = ((t - LLEGA - 300) % 600) / 600
        bx, by = 716, 560 - 260 * u * (1 - u) * 4
    else:
        u = (t - PATEA) / 900
        bx, by = 716 + 900 * u, 600 - 900 * u + 260 * u * u
    c.balon(bx, by, t / 2, .55)
    c.golpe(770, 580, t - PATEA, 90)
    c.confeti(PATEA + 300, 60)
    c.tono((255, 246, 236))
    c.titular(400, _textos(e, 'b')[0])


def llegada_dormido_a(e, c, t):
    TOCA, CAE = 2900, 3400
    c.cam((0, 260, 676, .68), (1900, 640, 680, .72), (TOCA, 700, 684, .74), (CAE + 300, 720, 688, .76), (5200, 720, 676, .72), golpes=((CAE + 240, 10),))
    c.fondo('callejon', 'gris', z0=.7)
    c.luz(860, 140, 380, (110, 96, 50), .5 + .3 * (ruido(int(t / 90)) > .3))
    # la placa cuelga de un solo clavo
    if t < TOCA:
        giro = -17 + 3 * math.sin(t / 480)
    elif t < CAE:
        giro = _mix(-17, 0, tramo(t, TOCA, 300, _rebote))
    else:
        giro = -26 * _acelera(_01((t - CAE) / 240)) + 9 * math.exp(-max(0, t - CAE - 240) / 400) * math.sin((t - CAE) / 90)
    placa = U.rotulo(c, "CAMPEONES 1987", 58, (214, 184, 96), TINTA, 6)
    c.imagen(placa, 952, 36 + max(0, -giro) * 2.4, 1, giro)
    c.poli([(724, 8), (740, 8), (740, 24), (724, 24)], (150, 150, 166), 3)
    pose, x = anda(0, 2000, -160, 560, serie((2000, {**POSES['parado'], 'ca': -22}), (TOCA - 260, {**POSES['parado'], 'ca': -22}), (TOCA, {**POSES['parado'], 'b2': 150, 'a2': 1, 'ca': -18, 'to': 4}, _frena),
                                            (TOCA + 260, 'pose'), (CAE + 200, {**POSES['pose'], 'ca': -10}), (CAE + 500, 'protesta', _rebote), (CAE + 1300, 'cruzado')), to=8)
    c.actor(e.dt, pose, x)
    c.golpe(732, 16, t - CAE, 46)
    c.lluvia(90, 660)
    c.tono((228, 234, 255), 1.1)
    c.titular(400, _textos(e, 'a')[0])


def llegada_dormido_b(e, c, t):
    SOPLO, ACHIS = 2400, 3500
    c.cam((0, 300, 680, .7), (1900, 700, 690, .78), (SOPLO + 200, 760, 696, .84), (ACHIS, 740, 694, .82), (ACHIS + 400, 660, 676, .72, _frena), (5200, 660, 676, .71), golpes=((ACHIS + 40, 22),))
    c.fondo('sala_trofeos', 'alba', z0=.72)
    U.pedestal(c, 980, 230)
    limpia = tramo(t, SOPLO, 900)
    U.copa(c, copas.codigo('liga', pais_de(e)), 980, SUELO - 226, 1.05, 5 * math.sin((t - ACHIS) / 50) * math.exp(-(t - ACHIS) / 500) if t > ACHIS else 0, limpia)
    if limpia < 1:
        c.humo(900, 480, (176, 168, 160), -3000, 5, 150, 80)
    pose, x = anda(0, 1900, -160, 640, serie((1900, 'parado'), (SOPLO - 300, {**POSES['parado'], 'to': -8, 'ca': -10}), (SOPLO, SOPLA, _frena), (SOPLO + 500, SOPLA), (ACHIS - 350, {**POSES['parado'], 'to': -12, 'ca': -34, 'bo': .8}),
                                            (ACHIS, {**AGACHA, 'to': 44, 'bo': 1}, _acelera), (ACHIS + 500, {**AGACHA, 'to': 30}), (ACHIS + 1000, 'pose')))
    c.actor(e.dt, pose, x)
    if t > SOPLO:
        for i in range(5):
            c.humo(840 + i * 40, 420 + i * 20, (206, 196, 180), SOPLO + i * 60, 3, 260 + i * 50, 90)
    if t > ACHIS:
        c.polvo(880, 500, t - ACHIS, 26, 1100)
    c.tono((246, 240, 230), 1.1)
    c.titular(400, _textos(e, 'b')[0], hasta=ACHIS + 1500)
    c.estampa("¡ACHÍS!", (250, 500), ACHIS + 40, 110, 6, hasta=ACHIS + 1400)


def llegada_humilde_a(e, c, t):
    c.cam((0, 400, 668, .66), (1500, 640, 672, .7), (3300, 640, 664, .66), (5400, 640, 676, .74))
    c.fondo('entrenamiento', 'dia', z0=.68, sube=10)
    xp = _mix(-300, 1500, _01((t - 200) / 1500)) if t < 1900 else _mix(1600, -500, _01((t - 2100) / 1900)) if t < 4100 else _mix(-500, 330, _frena(_01((t - 4200) / 800)))
    vuelve = 1900 <= t < 4100
    brinca = abs(math.sin(t / 95)) * 34 * (t < 5000)
    persigue = lambda q: _mix(-700, 1100, _01((q - 200) / 1700)) if q < 1900 else _mix(1700, 640, _frena(_01((q - 2300) / 1300)))  # noqa: E731
    pose = cambia(3500, lambda q: corriendo(persigue(q) / 896 % 1, bo=1, to=16), serie((3700, {**AGACHA, 'manos': ('abierta', 'abierta')}), (4700, {**AGACHA, 'to': 30}), (5000, 'pose'), (5300, 'protesta')))
    c.actor(e.dt, pose, persigue, 20, 1950 < t < 3600, principal=t > 2600)
    U.cosa(c, 'perro', xp, 640 - brinca, .9, espejo=vuelve)
    c.balon(xp + (-232 if vuelve else 232), 650 - brinca, t / 3 * (-1 if vuelve else 1), .5)
    for i in range(3):
        c.polvo(persigue(t) - (90 if t < 1900 else -90), 690, (t + i * 200) % 600, 5, 600) if t < 3400 else None
    c.tono((255, 250, 238))
    c.titular(400, _textos(e, 'a')[0])
    c.globo(4300, "Gana el perro. Uno a cero.", (690, 70, 330, 84), (690, 236)) if t > 4300 else None


def llegada_humilde_b(e, c, t):
    CAE = 2900
    c.cam((0, 260, 668, .62), (2000, 560, 672, .68), (CAE, 600, 676, .7), (CAE + 800, 620, 690, .78), (5300, 640, 672, .7), golpes=((CAE + 420, 26),))
    c.fondo('entrenamiento', 'tarde', z0=.66, sube=10)
    k = _acelera(_01((t - CAE) / 420))
    arco = c.capa(('arco grande',), _arco)
    if arco is not None and c.s is not None:
        tiembla = 1.4 * math.sin(t / 40) * tramo(t, CAE - 700, 600) * (t < CAE)
        if k < 1:
            alto = max(.06, 1 - k)
            c.imagen(pygame.transform.smoothscale(arco, (arco.get_width(), max(4, round(arco.get_height() * alto)))) if k > 0 else arco, 860, SUELO - 20, 1.1, tiembla, 'midbottom')
        else:
            c.imagen(pygame.transform.smoothscale(arco, (arco.get_width(), 40)), 860, SUELO + 14, 1.1, 0, 'midbottom')
    apoya = {**POSES['cruzado'], 'to': 16, 'ca': -8, 'b2': 96, 'c2': 10, 'a2': 1}
    pose, x = anda(0, 1900, -160, 250, serie((1900, 'parado'), (2200, apoya), (CAE, apoya), (CAE + 260, {**POSES['salto'], 'bo': 1}, _frena), (CAE + 520, {**AGACHA, 'bo': 1}), (CAE + 1300, 'protesta', _rebote), (CAE + 2000, 'protesta')))
    c.actor(e.dt, pose, x)
    c.polvo(860, 690, t - CAE - 380, 34, 1300)
    c.polvo(560, 690, t - CAE - 380, 20, 1000)
    c.tono((255, 246, 232))
    c.titular(400, _textos(e, 'b')[0])
    c.estampa("¡PLOF!", (900, 420), CAE + 400, 120, -6, hasta=CAE + 1500)


# ════════════════════════════════════════════════════════════ LA OFICINA
def _camiseta_con_tu_nombre(e, c, t, desde: float, y: float = 380) -> None:
    """La camiseta con tu nombre se abre en primer plano y se queda flotando con su luz."""
    if c.s is not None and t < desde:
        return
    ap = e.dt_nombre.split()[-1].upper()
    img = U.camiseta(c, e.club, ap, 1, 460)
    if img is None:
        return
    k = tramo(t, desde, 420, _rebote)
    c.luz(640, y, 460, (120, 96, 46), k, mundo=False)
    r = pygame.transform.rotozoom(img, 5 * math.sin(t / 500) * k + 40 * (1 - k), max(.05, .98 * k))
    c.s.blit(r, r.get_rect(center=(640, round(y + 6 * math.sin(t / 420)))))


def _llave_grande(e, c, t, desde: float) -> None:
    if t < desde and c.s is not None:
        return
    k = tramo(t, desde, 460, _rebote)
    x, y = 640, SUELO - 430
    c.luz(x, y, 520, (130, 100, 40), k)
    U.llave(c, x, y, max(.02, 1.15 * k), -30 + 10 * math.sin(t / 380) + 300 * (1 - k))


def oficina_gigante_a(e, c, t):
    R = 4600
    c.cam((0, 760, 690, .72), (900, 640, 686, .72), (3000, 640, 700, .76), (R, 640, 690, .72), (6800, 640, 700, .76), golpes=((R + 60, 10),))
    c.fondo('oficina', 'noche', z0=.72)
    for i, x in enumerate((90, 1190)):
        U.pedestal(c, x, 200)
        U.copa(c, ('champions', 'intercontinental')[i], x, SUELO - 196, .8)
    c.actor(presidente(e), serie((0, FIRME), (900, FIRME), (1100, 'senala', _rebote), (2700, 'senala'), (3100, FIRME), (R - 100, 'muestra', _frena), (R + 300, 'brazos', _rebote)), 400)
    c.actor(e.dt, cambia(R + 100, habla('pose', 3100, 4100, 3), serie((R + 200, {**G.ABRE, 'bo': 1}), (R + 900, 'puno', _rebote))), 880, 0, True)
    c.oscuro(.45 * tramo(t, R - 100, 300))
    _camiseta_con_tu_nombre(e, c, t, R)
    c.tono((246, 240, 255))
    if t < R:
        charla(e, c, 'a', 900, 3000)
    c.titular(R + 700, "Ya tiene tu nombre. Ahora falta que tenga una copa al lado.")


def oficina_gigante_b(e, c, t):
    TOCA = 4500
    c.cam((0, -120, 690, .74), (3400, 760, 690, .74), (TOCA, 820, 696, .76), (6800, 810, 694, .75), golpes=((TOCA + 60, 8),))
    c.fondo('sala_trofeos', 'dia', z0=.72, x0=300, prof=.25)
    for i, cod in enumerate(('copa_nacional', 'champions', 'liga', 'intercontinental')):
        x = -420 + i * 330
        U.pedestal(c, x, 190)
        U.copa(c, copas.codigo(cod, pais_de(e)), x, SUELO - 186, .85, 0, .6)
    hueco = 1180                                                         # el sitio vacío de la vitrina
    U.pedestal(c, hueco, 190)
    c.luz(hueco, 380, 280, (120, 96, 40), .5 + .4 * math.sin(t / 300))
    c.imagen(U.rotulo(c, "RESERVADO", 30, ORO, TINTA), hueco, SUELO - 96, 1)
    pa, xa = anda(0, 3300, -260, 660, serie((3300, 'pose'), (3700, 'senala', _rebote), (6000, 'senala')))
    pb, xb = anda(0, 3500, -40, 930, serie((3500, {**POSES['parado'], 'ca': 8}), (TOCA, {**AGACHA, 'manos': ('abierta', 'abierta')}, _suave), (TOCA + 900, 'pose'), (TOCA + 1300, 'puno', _rebote)))
    c.actor(presidente(e), pa, xa, 14)
    c.actor(e.dt, pb, xb)
    c.tono()
    _t, dice, responde = _textos(e, 'b')
    c.globo(1500, dice, (70, 40, 470, 108), (510, 196), 4300)
    c.globo(4700, responde, (740, 62, 330, 84), (775, 176))


def oficina_grande_a(e, c, t):
    F, M_ = 3900, 5300
    c.cam((0, 760, 690, .72), (900, 640, 690, .74), (F - 300, 640, 700, .78), (M_, 640, 690, .74), (7000, 640, 700, .78), golpes=((M_ + 40, 14),))
    c.fondo('oficina', 'tarde', z0=.72)
    c.actor(presidente(e), serie((0, 'pose'), (1000, 'puno', _rebote), (2600, 'pose'), (M_ - 260, 'parado'), (M_, 'da_la_mano', _rebote), (7000, 'da_la_mano')), 400)
    c.actor(e.dt, serie((0, 'parado'), (2900, 'parado'), (3200, 'pose', _rebote), (F, {**OFRECE, 'to': 14}), (M_ - 260, OFRECE), (M_, 'da_la_mano', _rebote), (7000, 'da_la_mano')), 880, 0, True)
    if t > F - 400 or c.s is None:                                       # la firma, de cerca
        k = tramo(t, F - 400, 400, _rebote) * (1 - tramo(t, M_ - 350, 300))
        if k > .02 or c.s is None:
            c.oscuro(.4 * k)
            U.papel_firma(c, 640, SUELO - 420 + 900 * (1 - k), 1.5, tramo(t, F + 100, 800, lambda u: u), -4)
    if t > M_:
        c.rayos(640, SUELO - 400, (110, 90, 50), 16, .8 * (1 - tramo(t, M_ + 500, 900)))
        c.golpe(640, SUELO - 400, t - M_, 200)
    c.tono((255, 246, 236))
    if t < F - 300:
        charla(e, c, 'a', 800, 2500)
    c.titular(M_ + 200, "Firmado. La tinta se seca, los nervios no.")


def oficina_grande_b(e, c, t):
    """El palco: el presidente te muestra la casa y las torres se van prendiendo."""
    c.cam((0, 640, 760, .92), (2600, 640, 700, .8), (6800, 640, 690, .74), vaiven=4)
    c.fondo('estadio_vacio', 'noche', prof=.5, z0=.8, sube=-40)
    prendidas = sum(t > ms for ms in (1000, 1500, 2000, 2500))
    c.oscuro(.55 - .13 * prendidas)
    for i, x in enumerate((110, 430, 850, 1170)):
        if t > 1000 + i * 500:
            q = 1 - .6 * math.exp(-(t - 1000 - i * 500) / 160) * (ruido(int(t / 40)) > .5)
            c.luz(x, 90, 330, (210, 206, 240), q, mundo=False)
            c.luz(x, 90, 90, (255, 255, 255), q, mundo=False)
    c.actor(presidente(e), serie((0, 'pose'), (800, 'brazos', _rebote), (2600, 'brazos'), (3200, 'senala'), (4600, 'pose')), 400)
    c.actor(e.dt, serie((0, {**POSES['parado'], 'ca': -8}), (2600, {**POSES['parado'], 'ca': -20}), (3200, {**G.ABRE, 'bo': .6}), (4300, 'pose', _rebote), (5600, 'puno', _rebote)), 880, 0, True)
    c.poli([(-400, SUELO - 210), (1700, SUELO - 210), (1700, SUELO - 180), (-400, SUELO - 180)], (240, 226, 200), 7)      # la baranda del palco
    c.poli([(-400, SUELO - 180), (1700, SUELO - 180), (1700, SUELO + 140), (-400, SUELO + 140)], c.uno, 7)
    c.imagen(U.insignia(c, e.club, 240), 640, SUELO - 74, .8)
    c.publico(800, 1.4, 1.1, 14, 1, desde=2600)
    c.tono((246, 244, 255))
    charla(e, c, 'b', 1700, 4200)


def oficina_modesto_a(e, c, t):
    SIENTA, CRUJE = 3900, 4500
    c.cam((0, 700, 686, .72), (3000, 660, 690, .74), (CRUJE, 760, 700, .78), (CRUJE + 900, 700, 690, .74), (6600, 700, 690, .74), golpes=((CRUJE + 60, 16),))
    c.fondo('banquillo', 'dia', z0=.72)
    k = _acelera(_01((t - CRUJE) / 160))
    img_x = 900
    U.silla(c, img_x, "DT", 1.6 - .4 * k)
    c.actor(presidente(e), serie((0, 'pose'), (900, 'brazos', _rebote), (2600, 'pose'), (3100, 'senala'), (CRUJE + 100, 'lamento', _frena), (CRUJE + 1300, 'pose')), 420)
    sentado = {**POSES['sentado']}
    c.actor(e.dt, serie((0, 'parado'), (2900, 'pose'), (SIENTA - 300, 'pose'), (SIENTA, sentado, _suave), (CRUJE, sentado), (CRUJE + 160, {**sentado, 'to': -16, 'ca': -20, 'bo': 1, 'b1': -110, 'b2': 110}, _frena),
                        (CRUJE + 1000, sentado), (CRUJE + 1500, {**sentado, 'b2': 130, 'c2': 20, 'a2': 1})), 900, 34 * tramo(t, SIENTA - 300, 300) - 66 * k)
    c.polvo(900, 690, t - CRUJE, 16, 900)
    c.tono((255, 250, 238))
    if t < CRUJE:
        charla(e, c, 'a', 800, 2700)
    c.estampa("¡CRAC!", (980, 200), CRUJE, 100, 8, hasta=CRUJE + 1100)
    c.titular(CRUJE + 900, "La silla del técnico es así: cruje desde el primer día.")


def oficina_modesto_b(e, c, t):
    R = 4400
    c.cam((0, 700, 686, .72), (3000, 640, 690, .74), (R, 640, 690, .72), (6800, 640, 700, .76), golpes=((R + 60, 8),))
    c.fondo('vestuario', 'dia', z0=.72, sube=-10)
    _luces(c)
    c.actor(presidente(e), serie((0, 'pose'), (900, 'muestra', _rebote), (2700, 'muestra'), (R + 200, 'brazos', _rebote)), 400)
    c.actor(e.dt, cambia(R + 100, habla('pose', 2900, 3900, 2), serie((R + 300, 'euforia', _rebote), (R + 1200, 'pose'))), 880, 0, True)
    c.oscuro(.35 * tramo(t, R - 100, 300))
    _camiseta_con_tu_nombre(e, c, t, R)
    c.tono((255, 250, 240))
    if t < R:
        charla(e, c, 'b', 900, 2800)
    c.titular(R + 700, "El 1 se despega con el agua. No la laves en caliente.")


def _goteras(c: Toma, t: float, sitios: tuple) -> None:
    """Gotas del techo a un balde."""
    for i, x in enumerate(sitios):
        u = ((t + i * 370) % 1100) / 1100
        balde = c.capa(('balde', c.uno), lambda: _balde(c.uno))
        c.imagen(balde, x, SUELO + 6, .8, 0, 'midbottom')
        if c.s is not None:
            if u < .55:
                px, py = c.m(x, _mix(-200, SUELO - 90, _acelera(u / .55)))
                pygame.draw.line(c.s, TINTA, (px, py - 22), (px, py), 9)
                pygame.draw.line(c.s, (120, 200, 255), (px, py - 20), (px, py), 5)
            elif u < .8:
                v = (u - .55) / .25
                for lado in (-1, 1):
                    px, py = c.m(x + lado * 50 * v, SUELO - 90 - 60 * v * (1 - v) * 4)
                    pygame.draw.circle(c.s, (120, 200, 255), (px, py), 6)


def _balde(color: tuple) -> pygame.Surface:
    from alpha_football.ui import muneco as Y
    q = Y.Tinta((170, 170), (1, 0, 0, 1, 85, 158))
    q.pincel([(-56, -96), (0, -150), (56, -96)], 7)
    q.poli([(-60, -100), (60, -100), (44, 0), (-44, 0)], color, 7)
    q.elipse(0, -100, 60, 14, TINTA)
    q.elipse(0, -100, 52, 9, (120, 190, 240))
    return Y.filo(q.s, 5)


DA = E._pose(pies=(-52, 54, 3), to=5, gi=26, ca=4, a1=1, a2=1, mano1=(-62, -22, 1), mano2=(186, -150, 1), manos=('puño', 'puño'), delante=True)

EN_ALTO = E._pose(pies=(-52, 54, 3), to=-2, gi=20, ca=-8, bo=1, a1=1, a2=1, mano1=(-62, -22, 1), mano2=(168, -300, 1), manos=('puño', 'puño'))


def _entrega_llave(e, c, t, R: float, pa: dict, pb: dict) -> None:
    """La llave pasa de la mano del presidente a la tuya; nadie la suelta."""
    if t < R - 200 and c.s is not None:
        return
    k = tramo(t, R + 250, 220)
    a, b = c.parte(presidente(e), pa, 'mano2', 430), c.parte(e.dt, pb, 'mano2', 850, True)
    x, y, s = _mix(a[0], b[0], k), _mix(a[1], b[1], k), .62 * tramo(t, R - 200, 160)
    giro = _mix(-62, -80, k)
    c.luz(x, y, 300, (130, 100, 40), tramo(t, R, 500))
    g = math.radians(-giro)                                                # el aro queda dentro del puño
    U.llave(c, x + 110 * s * math.cos(g), y + 110 * s * math.sin(g), max(.02, s), giro)
    if k < 1:
        agarra(c, presidente(e), pa, 430, cuales=(2,))
    if k > 0:
        agarra(c, e.dt, pb, 850, 0, True, cuales=(2,))


def oficina_dormido_a(e, c, t):
    R = 4300
    c.cam((0, 760, 690, .72), (3000, 640, 690, .74), (R, 640, 694, .76), (6600, 640, 696, .77), golpes=((R + 60, 10),))
    c.fondo('oficina', 'gris', z0=.72)
    _goteras(c, t, (150, 1150))
    pa = c.actor(presidente(e), serie((0, 'abatido'), (900, 'protesta', _rebote), (2600, 'pose'), (R - 200, DA, _frena), (R + 500, DA), (R + 1000, _aplaude(1)), (9e6, _aplaude(1))), 430)
    pb = c.actor(e.dt, serie((0, 'parado'), (2900, 'pose', _rebote), (R - 100, 'pose'), (R + 250, DA, _frena), (R + 500, DA), (R + 1000, EN_ALTO, _rebote)), 850, 0, True)
    _entrega_llave(e, c, t, R, pa, pb)
    c.tono((236, 238, 255), 1.05)
    if t < R:
        charla(e, c, 'a', 900, 2800)
    c.titular(R + 600, "La llave del estadio. La puerta hay que empujarla con el hombro.")


def oficina_dormido_b(e, c, t):
    """Todo a oscuras hasta que alguien encuentra el interruptor."""
    P, R = 1500, 4700
    c.cam((0, 640, 700, .8), (P, 640, 690, .76), (R, 640, 694, .76), (6800, 640, 696, .77), golpes=((R + 60, 10),))
    c.fondo('sala_trofeos', 'gris', z0=.74)
    tiembla = P < t < P + 500 and ruido(int(t / 55)) > .5
    pa = c.actor(presidente(e), serie((0, 'parado'), (P - 300, {**POSES['parado'], 'b1': -150, 'a1': 1}, _frena), (P + 200, {**POSES['parado'], 'b1': -150, 'a1': 1}), (P + 700, 'pose'), (2300, 'brazos', _rebote), (3400, 'pose'), (R - 200, DA, _frena), (R + 500, DA), (R + 1000, _aplaude(1)), (9e6, _aplaude(1))), 430)
    pb = c.actor(e.dt, serie((0, {**OFRECE, 'to': 4}), (P, {**OFRECE, 'to': 4}), (P + 300, {**POSES['salto'], 'altura': 10, 'bo': 1}, _frena), (P + 700, 'pose'), (R, 'pose'), (R + 250, DA, _frena), (R + 500, DA), (R + 1000, EN_ALTO, _rebote)), 850, 0, True)
    noche = .9 if t < P or tiembla else .9 * (1 - tramo(t, P + 500, 200))
    c.oscuro(noche)
    c.luz(640, -60, 640, (120, 100, 60), 1 - noche)
    if noche > .5 and c.s is not None:                                  # solo los ojos
        for x in (400, 880):
            px, py = c.m(x, SUELO - 598)
            abre = 0 if (t + x) % 1300 < 120 else 1
            for d in (-15, 15):
                pygame.draw.ellipse(c.s, PAPEL, (px + d - 9, py - 11 * abre - 1, 18, 22 * abre + 3))
                if abre:
                    pygame.draw.circle(c.s, TINTA, (px + d + (3 if x < 640 else -3), py), 5)
    _entrega_llave(e, c, t, R, pa, pb)
    c.tono((250, 244, 236))
    c.globo(200, "¿Quién apagó la luz?", (720, 66, 330, 84), (850, 226), P - 100)
    if t < R:
        charla(e, c, 'b', 2200, 3600)
    c.titular(R + 500, "La llave de la casa. Abre todo menos la caja fuerte.")


def _servilleta() -> pygame.Surface:
    from alpha_football.ui import muneco as Y
    s = pygame.Surface((520, 420), pygame.SRCALPHA)
    pygame.draw.polygon(s, (255, 253, 244), [(16, 20), (500, 10), (508, 404), (10, 410)])
    for x in range(40, 500, 40):
        pygame.draw.line(s, (240, 214, 214), (x, 16), (x, 404), 2)
    pygame.draw.ellipse(s, (206, 168, 120), (380, 290, 100, 96), 7)
    for i in range(11):                                                  # la táctica, a bolígrafo
        fila, n = (0, 1) if i == 0 else (1, 4) if i < 5 else (2, 4) if i < 9 else (3, 2)
        k = i - (0, 1, 5, 9)[fila]
        x, y = 60 + (k + .5) * 400 / n, 350 - fila * 92
        pygame.draw.circle(s, (30, 60, 180), (x, y), 21, 6)
        if i in (2, 6, 9):
            pygame.draw.lines(s, (210, 40, 40), False, [(x + 24, y - 20), (x + 60, y - 56), (x + 36, y - 54), (x + 60, y - 56), (x + 58, y - 32)], 6)
    pygame.draw.polygon(s, TINTA, [(16, 20), (500, 10), (508, 404), (10, 410)], 6)
    return Y.filo(s, 5)


def oficina_humilde_a(e, c, t):
    R = 4300
    c.cam((0, 700, 686, .72), (3000, 640, 690, .74), (R, 640, 700, .78), (6600, 640, 706, .8), golpes=((R + 60, 10),))
    c.fondo('vestuario', 'tarde', z0=.72, sube=-10)
    c.luz(640, 0, 480, (110, 84, 40), .7)
    c.actor(presidente(e), serie((0, 'pose'), (900, 'protesta', _rebote), (2500, 'protesta'), (R - 200, 'muestra', _frena), (R + 900, 'puno', _rebote)), 400)
    c.actor(e.dt, serie((0, 'parado'), (2800, 'puno', _rebote), (3900, 'pose'), (R + 300, 'lamento', _frena), (R + 1100, 'puno', _rebote)), 880, 0, True)
    img = c.capa(('servilleta',), _servilleta)
    if t > R and c.s is not None:
        k = tramo(t, R, 460, _rebote)
        c.oscuro(.35 * min(1, k))
        r = pygame.transform.rotozoom(img, 4 + 2 * math.sin(t / 600) - 60 * (1 - k), max(.04, k))
        c.s.blit(r, r.get_rect(center=(640, 370)))
    c.tono((255, 246, 232))
    if t < R:
        charla(e, c, 'a', 900, 2700)
    c.titular(R + 600, "La nómina, la táctica y la cuenta del almuerzo. Todo en una.")


def oficina_humilde_b(e, c, t):
    """El despacho es una mesa en plena cancha."""
    R = 4500
    c.cam((0, 640, 660, .66), (3000, 640, 680, .74), (R, 640, 694, .76), (6800, 640, 696, .77), golpes=((R + 60, 10),))
    c.fondo('entrenamiento', 'dia', z0=.68, sube=10)
    c.actor(presidente(e), serie((0, 'pose'), (900, 'brazos', _rebote), (2700, 'pose'), (R - 200, OFRECE, _frena), (R + 1200, 'puno', _rebote)), 380)
    c.actor(e.dt, cambia(R, habla('pose', 3000, 4000, 4), serie((R + 300, OFRECE, _frena), (R + 1200, 'puno', _rebote))), 900, 0, True)
    U.mesa(c, 640, .7)
    xg = 640 + 130 * math.sin(t / 900)
    U.cosa(c, 'gallina', xg, SUELO - 92 - 60 - abs(math.sin(t / 130)) * 10, .62, espejo=math.cos(t / 900) < 0)
    _llave_grande(e, c, t, R)
    c.tono((255, 250, 236))
    if t < R:
        charla(e, c, 'b', 900, 2900)
    c.titular(R + 500, "La llave es del candado de los balones. Los balones son dos.")


# ════════════════════════════════════════════════════════════ EL PLANTEL
def _once(e, c, t, desde: float, sube: float = 34, pose: Any = 'cruzado', xs: tuple = (235, 440, 840, 1045), alto: float = 90) -> None:
    for i, x in enumerate(xs):
        c.actor(e.otros[i], cambia(desde + i * 70, respira(pose, i), fiesta(i, alto)), x, sube, i > 1)


def plantel_gigante_a(e, c, t):
    """La salida del túnel: la luz crece, encandila y se abre el estadio."""
    SALE = 2300
    if t < SALE:
        c.cam((0, 640, 690, .74), (SALE, 640, 800, 1.1, _acelera))
        c.fondo('tunel', 'noche', z0=.74, zoom=1 + .5 * _acelera(t / SALE))
        k = _acelera(t / SALE)
        c.luz(640, 330, 260 + 900 * k, (255, 246, 216), .5 + .5 * k, mundo=False)
        c.siluetas(((e.dt, {**POSES['aleja'], 'to': 1.5 * math.sin(t / 260), 'm1': POSES['aleja']['m1'] + 7 * math.sin(t / 260), 'm2': POSES['aleja']['m2'] - 7 * math.sin(t / 260)}, 640, 7 * abs(math.sin(t / 260))),))
        c.tono((250, 246, 255), 1.2)
        c.titular(200, "Al fondo del túnel suena algo. Son ochenta mil.", hasta=SALE - 100)
        c.destello(SALE - 40, 420)
        if c.s is not None and k > .75:
            s = c.capa(('blanco tunel',), lambda: pygame.Surface((W, H)))
            s.fill((255, 250, 234))
            s.set_alpha(round(255 * (k - .75) * 4))
            c.s.blit(s, (0, 0))
        return
    c.cam((SALE, 640, 700, .84), (SALE + 1100, 640, 640, .58, _frena), (7000, 640, 640, .6), golpes=((SALE, 20),), sitio=5100)
    c.fondo('bengalas', 'fiesta', z0=.62, sube=30)
    c.haces(CALIDO, 5, .34)
    c.flashes(16, 40, 330)
    c.humo(-150, 690, c.uno, 0, 8, 620, 150)
    c.humo(1430, 690, c.uno, 0, 8, 620, 150)
    _once(e, c, t, 3300)
    c.actor(e.dt, serie((SALE, {**POSES['parado'], 'ca': -16}), (2900, {**POSES['parado'], 'ca': -20}), (3300, 'brazos', _rebote), (4600, 'brazos'), (5000, G.ALZA_PUNO, _rebote), (6000, 'pose')), 640)
    c.confeti(SALE, 140)
    c.publico(784, 1.4, 1.3, 28)
    c.destello(SALE, 700)
    c.tono()
    nombre_grande(e, c, 3700, 5000)
    ficha_del_dia(e, c, 5100)


def plantel_gigante_b(e, c, t):
    """La cámara pasa revista cara por cara; tú vas dando la mano."""
    T1 = 3600
    xd = _mix(-60, 1180, _suave(_01(t / T1))) if t < T1 else _mix(1180, 640, _suave(_01((t - T1) / 900)))
    c.cam((0, 160, 930, 1.06), (T1 - 300, 1040, 930, 1.06), (T1 + 900, 640, 646, .62, _frena), (7000, 640, 640, .6), golpes=((T1 + 1100, 16),), sitio=5900)
    c.fondo('tribuna_noche', 'noche', prof=.2, z0=.9)
    c.haces(CALIDO, 5, .3)
    c.flashes(12, 60, 340)
    for i, x in enumerate((180, 420, 860, 1100)):
        cerca = max(0, 1 - abs(xd - x + 60) / 170) if t < T1 else 0
        base = respira('cruzado' if i % 2 else 'pose', i)
        c.actor(e.otros[i], cambia(T1 + 1000 + i * 60, lambda q, k=cerca, b=base: G.E.intermedia(b(q), {**POSES['da_la_mano'], 'ca': 8}, _suave(k)), fiesta(i, 90)), x, 30, i > 1 and t > T1)
    c.actor(e.p, cambia(T1 + 1100, respira('pose', 6), fiesta(6, 90)), 640, 34)
    pose = cambia(T1 + 850, lambda q: {**corriendo(xd / 620 % 1), 'b2': 52, 'c2': 22}, serie((T1 + 1100, G.ALZA_PUNO, _rebote), (T1 + 2000, 'pose'), (T1 + 2600, 'puno', _rebote)))
    c.actor(e.dt, pose, xd, -8, T1 + 60 < t < T1 + 860)
    c.confeti(T1 + 1000, 130)
    c.publico(792, 1.4, 1.3, 26, desde=T1 + 700)
    c.tono()
    c.titular(300, "Estrellas de verdad. Dos te pidieron una foto. Tres, más plata.", y=626, hasta=T1)
    nombre_grande(e, c, T1 + 1050, 5850)
    ficha_del_dia(e, c, 5950)


def plantel_grande_a(e, c, t):
    """La ronda: todos adentro, cuenta de tres y al aire."""
    A = 3300
    c.cam((0, 640, 720, .84), (1500, 640, 740, .9), (A - 100, 640, 736, .88), (A + 600, 640, 650, .64, _frena), (7000, 640, 644, .62), golpes=((A + 60, 22),), sitio=5000)
    c.fondo('tribuna_noche', 'noche', z0=.8)
    c.haces(CALIDO, 5, .3)
    ronda = {**OFRECE, 'to': 20, 'ca': 12, 'b1': 52, 'c1': 14, 'b2': 58, 'c2': 10}
    for i, x in enumerate((230, 420, 860, 1050)):
        late = lambda q, i=i: {**ronda, 'to': 20 + 3 * math.sin(q / 240 + i)}  # noqa: E731
        c.actor(e.otros[i], cambia(A - 180, late, serie((A, AGACHA), (A + 170, 'euforia', _rebote), (A + 700, G.BAJA_PUNO), (A + 900, 'euforia', _rebote), (A + 1500, 'pose')), 160) if t < A + 1500 else fiesta(i, 90),
                x + (0 if t < A else (x - 640) * .14 * tramo(t, A, 400)), 30 + (150 * max(0, math.sin((t - A) / 480 * math.pi)) if A < t < A + 480 else 0), i > 1)
    grita = {**G.ABRE, 'to': 4}
    c.actor(e.dt, cambia(A - 160, lambda q: {**grita, 'bo': .5 + .5 * math.sin(q / 60), 'ca': 6 + 6 * math.sin(q / 200)}, serie((A, AGACHA), (A + 180, 'alza', _rebote), (A + 900, G.BAJA_PUNO), (A + 1200, G.ALZA_PUNO, _rebote), (A + 2300, 'pose'))), 640)
    c.confeti(A, 120)
    c.publico(790, 1.4, 1.3, 26, desde=A)
    c.tono()
    for i, n in enumerate(("¡Uno!", "¡Dos!", "¡Tres!")):
        c.globo(700 + i * 830, n, (690 + i * 14, 34, 170 + i * 30, 76 + i * 8), (690, 176), 700 + i * 830 + 640)
    nombre_grande(e, c, A + 300, 4900)
    ficha_del_dia(e, c, 5000)


def plantel_grande_b(e, c, t):
    """El balón va de cabeza en cabeza y termina en la tuya."""
    sitios, T0, D = (190, 430, 850, 1090, 640), 700, 620
    c.cam((0, 300, 668, .7), (T0 + D * 4, 700, 676, .74), (T0 + D * 5 + 500, 640, 650, .64), (7000, 640, 644, .62), golpes=((T0 + D * 5, 12),), sitio=5100)
    c.fondo('tribuna_dia', 'tarde', z0=.7, sube=20)
    c.haces(CALIDO, 3, .2)
    fin = T0 + D * 5
    for i, x in enumerate(sitios):
        q, yo = (e.dt if i == 4 else e.otros[i]), T0 + D * (i + 1)
        salta = serie((0, 'parado'), (yo - 300, AGACHA), (yo - 60, {**POSES['salto'], 'ca': -16, 'altura': 60}, _frena), (yo + 60, {**POSES['salto'], 'ca': 20, 'altura': 50}), (yo + 260, AGACHA), (yo + 520, 'parado'))
        luego = serie((fin + 400, 'pose'), (fin + 700, G.ALZA_PUNO, _rebote), (fin + 1800, 'pose')) if i == 4 else fiesta(i, 80)
        c.actor(q, cambia(fin + 300, salta, luego), x, 0 if i == 4 else 24, i in (2, 3))
    k = (t - T0) / D
    alto = SUELO - 700
    if k < 0:
        bx, by = _mix(-300, 190, _01(t / T0)), alto - 80 + 200 * (_01(t / T0) - 1) ** 2
    elif k < 5:
        i = int(k)
        a, b = sitios[i - 1] if i else 190, sitios[i]
        if i == 0:
            a = 190
        u = k - i
        bx, by = _mix(a, b, u) + 14, alto - (190 if i else 120) * 4 * u * (1 - u)
    else:
        u = (t - fin) / 900
        bx, by = 654 + 460 * u, alto - 700 * u + 1500 * u * u
    if by < SUELO:
        c.balon(bx, by, t / 2, .56)
    for i in range(5):
        c.golpe(sitios[i], alto, t - T0 - D * (i + 1), 110)
    c.confeti(fin, 100)
    c.publico(790, 1.4, 1.3, 24)
    c.tono((255, 248, 236))
    c.titular(300, "La prueba de ingreso: que no se te caiga.", hasta=fin)
    nombre_grande(e, c, fin + 250, 5000, 570)
    ficha_del_dia(e, c, 5150)


def plantel_modesto_a(e, c, t):
    """Vienen trotando, suena el pito y no todos frenan."""
    P = 2300
    c.cam((0, 300, 660, .62), (P, 640, 668, .68), (P + 900, 700, 690, .8), (4400, 640, 650, .64), (7000, 640, 644, .62), golpes=((P + 420, 14), (P + 560, 10)), sitio=5000)
    c.fondo('tribuna_dia', 'dia', z0=.68, sube=20)
    for i in range(4):                                                   # el tren que choca
        para, x1 = P + i * 90, 900 - i * 150
        X = lambda q, i=i, x1=x1, para=para: min(x1, x1 - (para - q) * .5) if q < para else x1  # noqa: E731
        choca = serie((para, AGACHA), (para + 200, {**POSES['parado'], 'to': 18, 'bo': 1, 'b1': -60, 'b2': 70}, _frena), (para + 420, {**POSES['parado'], 'to': -14, 'bo': 1}), (para + 800, 'pose'), (4000 + i * 80, 'pose'), (4300 + i * 80, 'puno', _rebote))
        c.actor(e.otros[i], cambia(para, lambda q, X=X, i=i: corriendo(X(q) / 896 % 1, to=9, ca=-4), choca, 120) if t < 4700 else fiesta(i, 70), X, 26 - i * 6)
        if i:
            c.golpe(x1 + 70, 330, t - para - 160, 90)
    c.actor(e.dt, serie((0, 'cruzado'), (P - 300, 'cruzado'), (P - 120, {**POSES['senala'], 'b1': -130, 'c1': -130, 'a1': 1}, _rebote), (P + 500, {**POSES['senala'], 'b1': -130, 'c1': -130, 'a1': 1}), (P + 1100, 'protesta', _rebote), (4200, 'puno', _rebote), (5400, 'pose')), 1120, 0, True)
    c.confeti(4300, 80)
    c.publico(790, 1.4, 1.2, 20)
    c.tono((255, 250, 240))
    c.titular(300, "Primer entrenamiento. El freno se trabaja mañana.", hasta=P - 200)
    c.estampa("¡PRRRI!", (1010, 165), P - 100, 100, 6, hasta=P + 900)
    nombre_grande(e, c, 4000, 4950)
    ficha_del_dia(e, c, 5050)


def plantel_modesto_b(e, c, t):
    """La foto con medio barrio: tres, dos, uno."""
    F = 3200
    c.cam((0, 640, 640, .54), (F, 640, 655, .62), (7000, 640, 644, .58), sitio=4900)
    c.fondo('calle', 'dia', z0=.6, sube=20)
    c.publico(c.m(0, 600)[1], .8, .8, 14, 2, detras=False)
    U.pancarta(c, 640, -170 - 55 * tramo(t, F + 300, 500) + 6 * math.sin(t / 420), "¡BIENVENIDO, PROFE!", 680)
    for i, x in enumerate((230, 435, 845, 1050)):
        c.actor(e.otros[i], cambia(F - 500 + i * 70, respira(('pose', 'brazos', 'cruzado', 'pose')[i], i), cambia(F + 700, serie((F, G.ALZA_PUNO if i % 2 else POSES['brazos'], _rebote)), fiesta(i, 80))), x, 30, i > 1)
    pose, x = anda(300, 2300, -400, 640, serie((2300, 'pose'), (F - 300, 'puno', _rebote), (F + 900, 'puno'), (F + 1300, 'brazos', _rebote)), True)
    c.actor(e.dt, pose, x)
    c.confeti(F, 100)
    c.destello(F, 620)
    c.tono((255, 250, 240))
    c.titular(300, "El fotógrafo es primo del presidente. Y del panadero.", y=626, hasta=F - 200)
    nombre_grande(e, c, F + 400, 4800)
    ficha_del_dia(e, c, 4900)


def _entrena(e, c, t, hondo: float = 1.0) -> None:
    """El plantel, allá al fondo y más chico: tres trotan de lado a lado, dos se pasan el balón y uno hace jueguitos.
    `hondo`: cuánto sube la cancha en ese fondo, para que todos pisen el pasto."""
    def lejos(q, pose, x, sube, s, espejo=False):
        c.sombra(x, 120 * s, 0, sube)
        c.actor(q, pose, x, sube, espejo, s, sombra=False, principal=False)
    atras, medio, solo = 262 * hondo, 176 * hondo, 190 * hondo
    for i, q in enumerate((e.otros[1], e.otros[2], e.p_joven)):           # ida y vuelta, en fila
        d = (t * .15 + i * 105) % 1500
        ida = d < 750
        lejos(q, {**corriendo((t + i * 140) / 620 % 1, to=8), 'altura': 0}, 630 + (d if ida else 1500 - d) * .3, atras, .3, not ida)
    T, A, B = 1500, 965, 1225
    u = (t % T) / T
    for q, x, toca in ((e.otros[0], A, .02), (e.otros[3], B, .52)):
        cerca = max(0, 1 - abs((u - toca + .5) % 1 - .5) / .09)
        lejos(q, E.intermedia(POSES['parado'], G.TOQUE, _suave(cerca)), x, medio, .43, x > 1050)
    v = _01(u / .5) if u < .5 else 1 - _01((u - .5) / .5)
    _balon(c, _mix(A + 40, B - 40, v), 690 - medio - 12 - 26 * 4 * (u * 2 % 1) * (1 - u * 2 % 1), t * .5, .42)
    w = (t % 640) / 640
    lejos(e.p_viejo, E.intermedia(POSES['pose'], POSES['domina'], max(0, math.cos(w * math.tau)) ** 1.5), 150, solo, .4)
    _balon(c, 196, 690 - solo - 72 - 70 * 4 * w * (1 - w), t * .3, .38)


def _espera(desde: float) -> Any:
    """Cruzado de brazos; de vez en cuando, el reloj."""
    quieto, mira = respira(ESPERA, 2), respira(RELOJ, 2, .5)
    return serie((0, quieto), (desde, quieto), (desde + 260, mira, _suave), (desde + 1000, mira), (desde + 1300, quieto), (9e6, quieto))


def _gorra(c, p: Any, pose: dict, x: float, sube: float = 0) -> None:
    """La del club, calada hasta las cejas."""
    from alpha_football.ui import muneco as Y

    def pintar(t):
        t.forma([(-66, 6, 1), (-68, -34), (-40, -66), (0, -74), (42, -66), (66, -36), (64, 6, 1), (0, -4)], c.uno, 6,
                lambda: t.forma([(-80, -80), (-30, -76), (-40, 10), (-80, 10)], Y._oscuro(c.uno, .74), 0))
        t.forma([(4, -8, 1), (70, -10), (112, 6), (108, 18), (56, 12), (2, 10, 1)], Y._oscuro(c.uno, .82), 6)
        t.elipse(0, -73, 8, 6, TINTA)
        t.elipse(20, -36, 13, 13, c.dos if sum(c.dos) != sum(c.uno) else PAPEL)
    cara, ca = c.parte(p, pose, 'cara', x, sube=sube), math.radians(pose['ca'])
    c.imagen(U._lamina(c, ('gorra', c.uno, c.dos), 260, 150, pintar, 5, 130, 110), cara[0] + 52 * math.sin(ca) + 2, cara[1] - 50 * math.cos(ca), .92 / U._AB, -pose['ca'])


def plantel_dormido_a(e, c, t):
    """De noche y a oscuras se oyen balones. Las torres despiertan una por una y ahí están todos, entrenando; tú los esperabas de pie."""
    P = 1500
    c.cam((0, 460, 680, .8), (P + 300, 500, 674, .78), (P + 2400, 640, 650, .68), (7600, 640, 646, .66), golpes=tuple((P + 300 + i * 450, 7) for i in range(4)), sitio=5300)
    c.fondo('estadio_vacio', 'noche', z0=.7, sube=20)
    c.haces((240, 240, 255), 5, .3 * tramo(t, P + 1700, 500))
    n = sum(t > P + 300 + i * 450 for i in range(4))
    _entrena(e, c, t, .62)
    c.oscuro(.72 - .18 * n)
    for i, x in enumerate((150, 1130, 430, 850)):
        ms = P + 300 + i * 450
        if t > ms:
            q = 1 - .7 * math.exp(-(t - ms) / 170) * (ruido(int(t / 40) + i) > .5)
            c.luz(x, 60, 330, (150, 150, 190), q, mundo=False)
            c.luz(x, 70, 90, (255, 255, 255), q, mundo=False)
    c.actor(e.dt, cambia(P + 1500, _espera(300), serie((P + 1500, ESPERA), (P + 2300, respira(ESPERA, 1)), (P + 2700, respira('pose', 1)), (9e6, respira('pose', 1)))), 470)
    c.confeti(P + 2600, 50)
    c.tono((246, 246, 255))
    c.titular(200, "Nadie prendía estas torres desde la última copa.", hasta=P + 2300)
    nombre_grande(e, c, P + 2700, 5200)
    ficha_del_dia(e, c, 5350)


def plantel_dormido_b(e, c, t):
    """Seis de la mañana y llueve. Esperas de pie, con la gorra puesta; al fondo ya están entrenando y un balón se les escapa hacia ti."""
    PARA = 3500
    c.cam((0, 470, 676, .82), (2600, 540, 664, .74), (4300, 640, 650, .68), (7500, 640, 646, .66), sitio=5300)
    c.fondo('entrenamiento', 'gris', z0=.68, sube=10)
    _entrena(e, c, t)
    m, r = E._dos_huesos(E._tronco(POSES['pose'])['cadera1'], (128, 222), E.MUSLO, E.CANILLA, -1)
    pisa = {**POSES['pose'], 'm1': m, 'r1': abs(r), 't1': 4, 'd1': 1, 'ca': 16, 'apoyo': ('pie2',)}      # la suela, encima del balón
    pose = serie((0, _espera(700)), (PARA - 350, _espera(700)), (PARA, pisa, _suave), (PARA + 900, pisa), (PARA + 1000, {**pisa, 'ca': -6}), (9e6, {**pisa, 'ca': -6}))
    k = _01((t - PARA + 1300) / 1300)
    if k > 0:                                                             # crece al acercarse: viene desde allá
        u = _frena(k)
        x, sube, s = _mix(1000, 618, u), _mix(190, 34, u), _mix(.38, .9, u)
        c.sombra(x, 46 * s, 0, sube - 32 * s)
        atras = lambda: _balon(c, x, 690 - sube - 40 * abs(math.sin(k * 9)) * (1 - k), -900 * u, s)  # noqa: E731
    p = c.actor(e.dt, pose, 470)
    _gorra(c, e.dt, p, 470)
    if k > 0:
        atras()
    c.lluvia(110, 660)
    c.tono((230, 238, 255), 1.05)
    c.titular(300, "Citaste a las seis de la mañana. Con lluvia. Llegaron a las cinco y media.", hasta=4100)
    nombre_grande(e, c, 4300, 5250)
    ficha_del_dia(e, c, 5350)


def plantel_humilde_a(e, c, t):
    """Todos detrás del perro titular."""
    CAE = 2900
    c.cam((0, 500, 660, .62), (2000, 700, 664, .64), (CAE + 300, 700, 690, .76), (4400, 700, 650, .64), (7200, 700, 644, .62), golpes=((CAE + 200, 18),), sitio=5300)
    c.fondo('entrenamiento', 'dia', z0=.66, sube=10)
    xp = _mix(-100, 1900, _01(t / 2500)) if t < 2900 else _mix(-500, 300, _frena(_01((t - 3600) / 900)))
    for i in range(4):
        x1, llega = 900 - i * 170, CAE - 100 + i * 60
        X = lambda q, i=i, x1=x1, llega=llega: x1 - max(0, llega - q) * .56  # noqa: E731
        luego = serie((llega, corriendo(.2, to=24)), (llega + 260, {**TIRADO, 'altura': 0}, _acelera), (llega + 900, TIRADO), (llega + 1300, 'rodillas'), (llega + 1600, 'pose', _rebote))
        c.actor(e.otros[i], cambia(llega, lambda q, X=X: corriendo(X(q) / 896 % 1, bo=1, to=16), luego, 60) if t < 4800 else fiesta(i, 80), X, 26 - 8 * i, principal=t > 1500)
        c.polvo(x1 + 90, 690, t - llega - 240, 10, 700)
    if t < 3300:
        c.actor(e.dt, respira('lamento' if t > CAE else 'cruzado', 3), 1230, 0, True)
    else:
        c.actor(e.dt, serie((3300, 'lamento'), (3700, 'protesta', _rebote), (4600, 'puno', _rebote), (5700, 'pose')), 1230, 0, True)
    brinca = abs(math.sin(t / 95)) * 34 * (t < 4500)
    U.cosa(c, 'perro', xp, 640 - brinca, .9)
    c.balon(xp + 234, 650 - brinca, t / 3, .5)
    c.confeti(4600, 70)
    c.tono((255, 250, 238))
    c.titular(300, "Marca personal al perro. El perro, figura.", hasta=3800)
    nombre_grande(e, c, 4300, 5250)
    ficha_del_dia(e, c, 5350)


def plantel_humilde_b(e, c, t):
    """Pasas lista. No es larga."""
    T0, D = 900, 620
    c.cam((0, 640, 660, .66), (T0 + D * 4, 640, 668, .7), (T0 + D * 5 + 400, 640, 650, .64), (7200, 640, 644, .62), golpes=((T0 + D * 5 + 300, 12),), sitio=5300)
    c.fondo('entrenamiento', 'tarde', z0=.66, sube=10)
    c.haces(CALIDO, 3, .16)
    xs = (430, 640, 850, 1060)
    for i, x in enumerate(xs):
        ms = T0 + D * i
        c.actor(e.otros[i], cambia(T0 + D * 5 + 300, serie((0, 'parado'), (ms, 'parado'), (ms + 180, {**POSES['parado'], 'b1': -164, 'a1': 1, 'bo': 1}, _rebote), (ms + 560, 'pose')), fiesta(i, 90)), x, 26)
        c.globo(ms + 60, str(i + 1), (round(c.m(x, 0)[0]) - 45, 60, 90, 74), (round(c.m(x, 0)[0]), 190), ms + 620)
    cuenta = lambda q: {**POSES['senala'], 'b2': 78 + 8 * math.sin(q / 100), 'ca': 5 * math.sin(q / 300)}  # noqa: E731
    c.actor(e.dt, cambia(T0 + D * 5 + 200, cuenta, serie((T0 + D * 5 + 500, G.ALZA_PUNO, _rebote), (T0 + D * 5 + 1700, 'pose'))), 190)
    ms = T0 + D * 4
    xp = _mix(1700, 1180, _frena(_01((t - ms + 500) / 700)))
    U.cosa(c, 'perro', xp, 640 - 90 * max(0, math.sin(_01((t - ms - 200) / 420) * math.pi)), .85, espejo=True)
    c.globo(ms + 260, "¡Guau!", (1080, 200, 150, 74), (1150, 420), ms + 1100)
    c.confeti(T0 + D * 5 + 300, 80)
    c.tono((255, 246, 234))
    c.titular(200, "Pasaste lista. Faltan siete, pero hay ganas.", y=626, hasta=ms + 900)
    nombre_grande(e, c, T0 + D * 5 + 350, 5200)
    ficha_del_dia(e, c, 5350)


# ════════════════════════════════════════════════════════════ FUNDAR UN CLUB: la idea, según la historia
def _billete() -> pygame.Surface:
    b = pygame.Surface((92, 48), pygame.SRCALPHA)
    b.fill(TINTA)
    pygame.draw.rect(b, (150, 222, 140), (3, 3, 86, 42))
    pygame.draw.rect(b, (70, 150, 80), (8, 8, 76, 32), 2)
    pygame.draw.circle(b, (40, 104, 56), (46, 24), 13)
    M.texto(b, "$", (46, 25), 20, 'negrita', PAPEL, 'center')
    return b


def _billetes(c: Toma, t: float, n: int, clave: int = 0) -> None:
    img = c.capa(('billete',), _billete)
    if c.s is None or t < 0:
        return
    for i in range(n):
        y = -80 - ruido(i + 8 + clave) * 1100 + t * (.24 + ruido(i + 50 + clave) * .2)
        if y > -60:
            y = y % 900 - 60 if y > H + 40 else y
            r = pygame.transform.rotate(img, round((math.sin(t / 300 + i) * 50 + i * 40) / 6) * 6)
            c.s.blit(r, r.get_rect(center=(ruido(i + 13 + clave) * W + math.sin(t / 500 + i) * 40, y)))


def idea_magnate(e, c, t):
    """Firma el cheque y le va sumando ceros."""
    T0 = 1500
    n = 1 + sum(t > T0 + i * 380 for i in range(6))
    c.cam((0, 640, 720, .84), (T0, 640, 700, .78), (5200, 640, 690, .74), golpes=tuple((T0 + i * 380, 7 + i * 2) for i in range(1, 6)))
    c.fondo('gala', 'fiesta', z0=.76)
    c.haces(CALIDO, 5, .3)
    c.rayos(640, 200, (110, 90, 40), 18, .7 * tramo(t, T0, 500))
    _billetes(c, t, 20)
    c.actor(presidente(e), cambia(T0 + 1900, serie((0, 'pose'), (T0 - 200, 'pose'), (T0, 'brazos', _rebote), (T0 + 900, 'puno', _rebote), (T0 + 1500, 'brazos', _rebote)), fiesta(1, 40)), 640)
    _billetes(c, t, 14, 90)
    c.tono((255, 248, 232))
    if t > T0 or c.s is None:
        cifras = ["$1" + "".join(("0" if j % 3 else ".0") for j in range(k)) for k in (0, 3, 3, 6, 6, 9, 9)]
        txt = cifras[min(6, n)] if n else "$1"
        for q in dict.fromkeys(cifras[1:]):                                # cada golpe de ceros, su propio rótulo
            img = c.letrero(q, 104, (60, 160, 84), PAPEL, 1000)
            if q == txt and img is not None:
                nace = T0 + 380 * (min(i for i, s in enumerate(cifras) if s == q) - 1)
                k = 1 + .5 * math.exp(-max(0, t - nace) / 90)
                r = pygame.transform.rotozoom(img, -2, k)
                c.s.blit(r, r.get_rect(center=(W // 2, 580)))
    c.titular(300, FUNDACIONES['magnate'][0])


def idea_cantera(e, c, t):
    """Los pelados persiguen un solo balón y uno pierde el guayo."""
    X = lambda q, i: -700 + q * .47 - i * 170 + 40 * math.sin(q / 500 + i)  # noqa: E731
    xc = X(t, 0)
    c.cam((0, xc + 260, 660, .72), (3200, xc - 160, 668, .78), (5200, xc - 260, 660, .72), vaiven=7)
    c.fondo('entrenamiento', 'tarde', prof=.12, z0=.74, x0=500, sube=10)
    c.haces(CALIDO, 3, .18)
    colores = ((236, 88, 60), c.uno, (255, 206, 90), (90, 170, 140), c.uno, (180, 120, 210))
    for i in (5, 4, 3, 2, 1, 0):
        q = C.gente(f"cantera {i}", colores[i], PAPEL, (64, 74, 116), edad=16, barba='')
        tropieza = i == 2 and 2300 < t < 3100
        c.actor(q, lambda s, i=i: {**corriendo(X(s, i) / 640 % 1, bo=1, to=10 + 16 * (tropieza)), 'b2': 90 + 40 * math.sin(s / 170 + i) if i % 2 else 40}, lambda s, i=i: X(s, i), 26 * (i % 3), False, .66 + .05 * (i % 3), principal=False)
    c.balon(xc + 170, 660 - abs(math.sin(t / 210)) * 90, t, .52)
    if t > 2300:                                                         # el guayo se queda atrás
        u = (t - 2300) / 900
        from alpha_football.ui.momentos_campeon import _zapato
        c.imagen(c.capa(('zapato',), _zapato), X(2300, 2) + 120 * u, SUELO - 20 - (420 * u * (1 - u) * 2 if u < 1 else 0), .7, -t * .5 if u < 1 else 20)
    for i in range(6):
        c.polvo(X(t - (t + i * 100) % 600, i) - 30, 690, (t + i * 100) % 600, 4, 600)
    c.tono((255, 244, 228))
    c.titular(300, FUNDACIONES['cantera'][0])


def idea_tacano(e, c, t):
    """Las seis en punto."""
    S = 2700
    c.cam((0, 700, 700, .8), (S, 640, 706, .82), (5400, 640, 716, .86))
    c.fondo('oficina', 'tarde', z0=.78)
    c.actor(presidente(e), serie((0, 'cruzado'), (S - 700, 'cruzado'), (S - 500, 'senala', _rebote), (S, {**POSES['senala'], 'b2': 150, 'a2': 1}, _acelera), (5400, 'cruzado')), 400)
    c.actor(e.dt, serie((0, 'pose'), (S, 'pose'), (S + 300, {**POSES['salto'], 'altura': 10}, _frena), (S + 700, OFRECE), (5400, {**OFRECE, 'to': 14})), 880, 0, True)
    reloj = c.capa(('reloj',), _reloj)
    c.imagen(reloj, 640, 140, 1)
    if c.s is not None:
        px, py = c.m(640, 140)
        m = min(1, t / S)
        for a, largo, g in ((174 + 6 * m, 40, 9), (354 * m, 62, 6)):
            r = math.radians(a - 90)
            pygame.draw.line(c.s, TINTA, (px, py), (px + math.cos(r) * largo * c.z, py + math.sin(r) * largo * c.z), g)
        pygame.draw.circle(c.s, (220, 50, 50), (px, py), 6)
    c.oscuro(.9 * (t > S))
    if t > S and c.s is not None:
        for x in (400, 880):
            px, py = c.m(x, SUELO - 598)
            abre = 0 if (t + x) % 1500 < 120 else 1
            for d in (-15, 15):
                pygame.draw.ellipse(c.s, PAPEL, (px + d - 9, py - 11 * abre - 1, 18, 22 * abre + 3))
                if abre:
                    pygame.draw.circle(c.s, TINTA, (px + d + (3 if x < 640 else -3), py), 5)
    c.tono((255, 244, 230))
    c.titular(300, FUNDACIONES['tacano'][0], hasta=S + 200)
    c.globo(S + 500, "¿Pagaron el recibo?", (740, 80, 330, 84), (850, 200))
    c.globo(S + 1500, "Está pagado. Hasta las seis.", (110, 80, 400, 84), (430, 200))


def _reloj() -> pygame.Surface:
    s = pygame.Surface((210, 210), pygame.SRCALPHA)
    pygame.draw.circle(s, TINTA, (105, 105), 102)
    pygame.draw.circle(s, (240, 190, 70), (105, 105), 95)
    pygame.draw.circle(s, TINTA, (105, 105), 82)
    pygame.draw.circle(s, (255, 252, 240), (105, 105), 76)
    for i in range(12):
        a = i * math.tau / 12
        pygame.draw.line(s, TINTA, (105 + math.cos(a) * 60, 105 + math.sin(a) * 60), (105 + math.cos(a) * 71, 105 + math.sin(a) * 71), 7 if i % 3 == 0 else 4)
    return s


def idea_gigante(e, c, t):
    """El que fue grande: goteras, polvo y una copa que todavía brilla."""
    c.cam((0, 200, 700, .8), (2600, 640, 700, .8), (3600, 760, 696, .78), (5400, 750, 694, .77))
    c.fondo('sala_trofeos', 'alba', z0=.78)
    _goteras(c, t, (120, 560))
    U.pedestal(c, 1010, 220)
    U.copa(c, copas.codigo('liga', pais_de(e)), 1010, SUELO - 216, 1.1, 0, tramo(t, 2600, 1000))
    for i in range(3):
        c.humo(960 + i * 40, 420, (190, 182, 170), 2500 + i * 120, 3, 280, 80)
    pose, x = anda(300, 2500, 60, 780, serie((2500, {**POSES['parado'], 'b2': 70, 'ca': 6}), (2700, {**POSES['parado'], 'b2': 96, 'c2': 10, 'a2': 1}), (2950, {**POSES['parado'], 'b2': 70}), (3200, {**POSES['parado'], 'b2': 96, 'c2': 10, 'a2': 1}),
                                                                (3800, 'puno', _rebote), (5400, 'puno')))
    c.actor(presidente(e), pose, x)
    c.lluvia(14, 660)
    c.tono((240, 240, 252), 1.1)
    c.titular(300, FUNDACIONES['gigante'][0])


def idea_barrio(e, c, t):
    """Los vecinos pintan el muro: el escudo aparece a brochazos."""
    T0, D = 700, 2600
    k = _01((t - T0) / D)
    c.cam((0, 640, 660, .64), (T0 + D, 640, 664, .66), (5400, 640, 656, .62), golpes=((T0 + D + 100, 12),))
    c.fondo('calle', 'tarde', z0=.66, prof=.3)
    c.poli([(120, -190), (1160, -190), (1160, SUELO - 40), (120, SUELO - 40)], (236, 214, 190), 9)
    img = c.capa(('mural', e.m['club'], c.uno, c.dos), lambda: _mural(e))
    if img is not None and c.s is not None:
        w = img.get_width()
        for i in range(8):                                               # brochazos que van y vienen
            f = _01(k * 8 - i)
            if f > 0:
                y0, y1 = round(i * img.get_height() / 8), round((i + 1) * img.get_height() / 8)
                ancho = max(1, round(w * f))
                q = img.subsurface((0 if i % 2 == 0 else w - ancho, y0, ancho, y1 - y0))
                px, py = c.m(140 + (0 if i % 2 == 0 else w - ancho), -170 + y0)
                c.s.blit(pygame.transform.smoothscale(q, (max(1, round(ancho * c.z) + 1), round((y1 - y0) * c.z) + 1)), (px, py))
    pinta = lambda i: (lambda q: {**POSES['parado'], 'b2': 120 + 34 * math.sin(q / 150 + i), 'c2': 20, 'a2': 1, 'ca': -12})  # noqa: E731
    c.actor(_hincha(e, 1), cambia(T0 + D, pinta(0), fiesta(0, 80)), 230, 0)
    c.actor(_hincha(e, 4), cambia(T0 + D + 80, pinta(2), fiesta(2, 80)), 1050, 0, True)
    pose, x = anda(T0 + D - 700, T0 + D + 200, 2100, 820, fiesta(3, 90), True)
    c.actor(e.dt, pose, x, -6, True)
    c.actor(presidente(e), cambia(T0 + D, respira('senala', 1), fiesta(5, 60)), 450, -6)
    c.humo(1180, 640, (214, 206, 214), -4000, 6, 500, 70)
    c.confeti(T0 + D, 100)
    c.publico(796, 1.4, 1.3, 24, desde=T0 + D - 300)
    c.tono((255, 246, 232))
    c.titular(300, FUNDACIONES['barrio'][0])


def _mural(e: Any) -> pygame.Surface:
    uno, dos = tuple(e.ficha['principal']), tuple(e.ficha['secundario'])
    s = pygame.Surface((1000, 800), pygame.SRCALPHA)
    s.fill(uno)
    for i in range(12):
        a = i * math.tau / 12
        pygame.draw.polygon(s, dos, [(500, 320), (500 + math.cos(a - .11) * 800, 320 + math.sin(a - .11) * 800), (500 + math.cos(a + .11) * 800, 320 + math.sin(a + .11) * 800)])
    esc = V.insignia(e.club, 430)
    s.blit(esc, esc.get_rect(center=(500, 300)))
    return s


def idea_laboratorio(e, c, t):
    """La curva del plan sube, y el balón la usa de rampa."""
    pts = [(-120 + i * 84, 300 - i * 24 - ruido(i + 2) * 120) for i in range(19)]
    u = _01((t - 500) / 2800) * (len(pts) - 1)
    c.cam((0, 500, 690, .74), (3300, 700, 690, .76), (5400, 680, 690, .74), golpes=((3400, 10),))
    c.fondo('oficina', 'noche', z0=.74, suave=True)
    c.oscuro(.4)
    if c.s is not None:
        for i in range(12):                                              # la cuadrícula
            x0, y0 = c.m(-160 + i * 150, -260), c.m(-160 + i * 150, 480)
            pygame.draw.line(c.s, (70, 110, 170), x0, y0, 2)
            pygame.draw.line(c.s, (70, 110, 170), c.m(-160, -260 + i * 67), c.m(1500, -260 + i * 67), 2)
        n = int(u)
        q = [c.m(*p) for p in pts[:n + 1]]
        if n < len(pts) - 1:
            q.append(c.m(_mix(pts[n][0], pts[n + 1][0], u - n), _mix(pts[n][1], pts[n + 1][1], u - n)))
        if len(q) > 1:
            pygame.draw.lines(c.s, TINTA, False, q, 20)
            pygame.draw.lines(c.s, (90, 240, 220), False, q, 10)
        for p in q[:-1]:
            pygame.draw.circle(c.s, TINTA, p, 11)
            pygame.draw.circle(c.s, (255, 230, 90), p, 7)
        bx, by = (q[-1][0], q[-1][1] - 30) if t < 3300 else (q[-1][0] + (t - 3300) * .9, q[-1][1] - 30 - (t - 3300) * .7)
        c.cosa('balon', *(((bx - W / 2 - c.dx) / c.z + c.cx), ((by - H / 2 - c.dy) / c.z + c.cy)), .5, -t / 2)
    c.actor(presidente(e), serie((0, 'senala'), (1500, {**POSES['senala'], 'b2': 110, 'a2': 1}), (3300, 'puno', _rebote), (4400, 'cruzado')), 330)
    c.actor(e.dt, serie((0, 'cruzado'), (2600, {**POSES['cruzado'], 'ca': -14}), (3500, 'protesta', _rebote), (4800, 'pose')), 930, 0, True)
    c.tono((236, 246, 255))
    c.titular(300, FUNDACIONES['laboratorio'][0])
    c.estampa("+12 %", (1040, 210), 3350, 96, 5, (40, 150, 120))


def idea_personalizada(e, c, t):
    """El plano del estadio se dibuja solo sobre el pasto vacío y se vuelve de verdad."""
    L = 3300
    c.cam((0, 640, 620, .5), (L, 640, 668, .68), (5400, 640, 664, .66), golpes=((L, 16),))
    c.fondo('estadio_vacio', 'alba', z0=.6, sube=20)
    real = tramo(t, L, 500)
    if c.s is not None and real < 1:                                     # papel de plano: azul con las líneas del fondo
        s = c.capa(('plano',), lambda: _plano())
        s.set_alpha(round(255 * (1 - real)))
        c.s.blit(s, (0, 0))
        k = _01((t - 300) / 2600)
        trazos = [[(120, 520), (1160, 520)], [(120, 520), (40, 300), (180, 150), (1100, 150), (1240, 300), (1160, 520)], [(240, 470), (1040, 470), (930, 330), (350, 330), (240, 470)], [(640, 330), (640, 470)],
                  [(180, 150), (180, 60)], [(1100, 150), (1100, 60)], [(140, 60), (220, 60)], [(1060, 60), (1140, 60)], [(560 + 80 * (1 + math.cos(a / 3)), 400 + 40 * math.sin(a / 3)) for a in range(20)]]
        for i, tr in enumerate(trazos):
            f = _01(k * len(trazos) * .6 - i * .5)
            largo = [math.dist(a, b) for a, b in zip(tr, tr[1:])]
            queda, q = f * sum(largo), [tr[0]]
            for a, b, d in zip(tr, tr[1:], largo):
                if queda <= 0:
                    break
                v = min(1, queda / max(1, d))
                q.append((_mix(a[0], b[0], v), _mix(a[1], b[1], v)))
                queda -= d
            if len(q) > 1:
                pygame.draw.lines(c.s, [round(v * (1 - real) + 255 * real) for v in (226, 240, 255)], False, q, 5)
    c.haces(CALIDO, 5, .3 * real)
    c.actor(presidente(e), serie((0, 'pose'), (700, 'senala', _rebote), (L - 200, 'senala'), (L + 200, 'brazos', _rebote)), 380)
    c.actor(e.dt, serie((0, 'muestra'), (L - 100, 'muestra'), (L + 250, {**G.ABRE, 'bo': 1}, _rebote), (L + 1100, 'puno', _rebote)), 900, 0, True)
    c.destello(L, 420)
    c.confeti(L + 200, 70)
    c.tono()
    c.titular(300, FUNDACIONES['personalizada'][0])


def _plano() -> pygame.Surface:
    s = pygame.Surface((W, H))
    s.fill((34, 74, 156))
    for i in range(0, W, 40):
        pygame.draw.line(s, (58, 100, 184), (i, 0), (i, H), 3 if i % 200 == 0 else 1)
    for i in range(0, H, 40):
        pygame.draw.line(s, (58, 100, 184), (0, i), (W, i), 3 if i % 200 == 0 else 1)
    return s


# ════════════════════════════════════════════════════════════ FUNDAR UN CLUB: el escudo, la sede y el primer pitazo
def _nace(e, c, desde: float) -> None:
    m = e.m
    c.cinta(desde, f"Nace {m['club']}", f"Ocupa la plaza de {m['plaza']}, que todavía busca el trasteo." if m.get('plaza') else "Desde hoy hay que hacerle un hueco en la tabla.")


def escudo_a(e, c, t):
    """Dos mitades que se buscan y chocan."""
    A = 1200
    c.cam((0, 640, 640, .6), (A, 640, 650, .68), (5600, 640, 640, .6), golpes=((A, 28),), sitio=2900)
    c.fondo('tribuna_noche', 'noche', z0=.62)
    c.haces(CALIDO, 5, .3)
    if t > A:
        c.rayos(640, 170, (130, 100, 46), 20, .9)
    c.flashes(12, 60, 380)
    for i, x in ((0, 130), (3, 1150)):
        c.actor(e.otros[i], cambia(A + 100, serie((0, 'parado'), (A - 200, {**POSES['parado'], 'ca': -20})), fiesta(i, 80)), x, 10, i > 1)
    esc = U.insignia(c, e.club, 380)
    if c.s is not None:
        w, h = esc.get_size()
        if t < A:
            k = _acelera(t / A)
            for lado in (0, 1):
                media = esc.subsurface((lado * (w // 2), 0, w // 2, h))
                x = _mix(-w if lado == 0 else W + w // 2, W // 2 - (w // 2 if lado == 0 else 0), k)
                r = media
                c.s.blit(r, (round(x), round(290 - h // 2 + 60 * math.sin(t / 130 + lado * 3) * (1 - k))))
        else:
            k = 1 + .22 * math.exp(-(t - A) / 160) * math.cos((t - A) / 50) + .02 * math.sin(t / 400)
            r = pygame.transform.rotozoom(esc, 2 * math.sin(t / 700), k)
            c.s.blit(r, r.get_rect(center=(W // 2, 290)))
        c.chispas(640, 160, A, 40, 1.4, ORO, 900)
    c.destello(A, 480)
    c.canon(A + 40, 40, 640, 1, 80)
    c.canon(A + 80, 1240, 640, -1, 80)
    c.confeti(A, 140)
    c.publico(780, 1.4, 1.3, 28, desde=A)
    c.tono()
    _nace(e, c, 2900)


def escudo_b(e, c, t):
    """El escudo cae del cielo y se clava en el punto central."""
    A = 1100
    c.cam((0, 640, 620, .5), (A, 640, 660, .64, _acelera), (A + 200, 640, 668, .68), (5600, 640, 644, .6), golpes=((A, 34), (A + 380, 10)), sitio=3000)
    c.fondo('bengalas', 'fiesta', z0=.58, sube=20)
    c.haces(CALIDO, 5, .32)
    c.publico(c.m(0, 540)[1], .66, .66, 14, 2, detras=False)
    for i, x in enumerate((90, 290, 990, 1190)):
        huye = serie((0, {**POSES['parado'], 'ca': -28}), (A - 100, {**POSES['parado'], 'ca': -20}), (A + 140, {**POSES['salto'], 'altura': 90, 'bo': 1}, _frena), (A + 460, AGACHA), (A + 800, 'pose'))
        c.actor(e.otros[i], cambia(A + 1000 + i * 70, huye, fiesta(i, 100)), x, 24, i > 1)
    esc = U.insignia(c, e.club, 460)
    k = _acelera(_01(t / A))
    y = _mix(-1500, SUELO - 10, k)
    if t > A:
        y -= 46 * abs(math.sin((t - A) / 190 * 1.4)) * math.exp(-(t - A) / 170)
    c.sombra(640, 300, max(0, SUELO - y))
    if t > A:
        c.luz(640, SUELO - 260, 620, (130, 100, 46), .7 + .2 * math.sin(t / 300))
    c.imagen(esc, 640, y, 1.12, (8 * (1 - k) if t < A else 3.5 * math.sin((t - A) / 70) * math.exp(-(t - A) / 320)), 'midbottom')
    if t < A:
        c.velocidad(.6 * k, (255, 240, 210))
    c.polvo(500, 690, t - A, 26, 1200)
    c.polvo(780, 690, t - A, 26, 1200)
    c.golpe(640, 640, t - A, 260)
    c.confeti(A, 130)
    c.publico(790, 1.4, 1.3, 28, desde=A)
    c.tono()
    _nace(e, c, 3000)


def sede_a(e, c, t):
    """La llave, la cinta y la puerta que se abre."""
    CORTA, ABRE = 3700, 4300
    c.cam((0, 640, 690, .74), (3000, 640, 694, .76), (ABRE + 600, 640, 700, .78), (6600, 640, 702, .79), golpes=((CORTA, 8), (ABRE + 100, 12)))
    c.fondo('calle', 'dia', z0=.74, prof=.3)
    k = tramo(t, ABRE, 700)
    c.poli([(300, -260), (980, -260), (980, SUELO - 30), (300, SUELO - 30)], (238, 214, 184), 9)
    c.poli([(420, 40), (860, 40), (860, SUELO - 30), (420, SUELO - 30)], (60, 44, 60), 9)
    if k > 0:
        c.poli([(430, 50), (850, 50), (850, SUELO - 34), (430, SUELO - 34)], (255, 240, 190))
        c.luz(640, 360, 560, (190, 160, 90), k)
    for lado in (-1, 1):
        w = 210 * (1 - k)
        if w > 4:
            c.poli([(640 + lado * 210, 50), (640 + lado * (210 - w), 50 + 24 * k), (640 + lado * (210 - w), SUELO - 34), (640 + lado * 210, SUELO - 34)], c.uno, 8)
    c.imagen(U.rotulo(c, e.m['club'].upper(), 50, c.uno, PAPEL if sum(c.uno) < 420 else TINTA, 6), 640, -30, min(1.0, 440 / max(1, U.rotulo(c, e.m['club'].upper(), 50, c.uno, PAPEL if sum(c.uno) < 420 else TINTA, 6).get_width())) if c.s is not None else 1)
    c.actor(presidente(e), serie((0, 'pose'), (900, 'brazos', _rebote), (2700, 'pose'), (CORTA + 100, 'puno', _rebote), (ABRE + 300, 'brazos', _rebote)), 240)
    if c.s is not None:                                                  # la cinta del club, de lado a lado
        cae = _01((t - CORTA) / 500)
        for lado in (-1, 1):
            a, b = c.m(640 + lado * 330, SUELO - 330), c.m(640 + lado * 330 * cae, SUELO - 300 + 250 * _acelera(cae))
            if cae < 1:
                pygame.draw.line(c.s, TINTA, a, b, 22)
                pygame.draw.line(c.s, (236, 60, 70), a, b, 15)
    corta = {**OFRECE, 'to': 12, 'b2': 66, 'c2': 30}
    c.actor(e.dt, serie((0, 'parado'), (2900, 'pose', _rebote), (CORTA - 260, {**OFRECE, 'b2': 80}), (CORTA, corta, _acelera), (CORTA + 500, 'pose'), (ABRE + 200, G.ABRE, _rebote), (ABRE + 1100, 'puno', _rebote)), 1030, 0, True)
    if ABRE - 700 < t < ABRE + 200:
        q = tramo(t, ABRE - 700, 400, _rebote) * (1 - tramo(t, ABRE, 200))
        U.llave(c, 640, 330, max(.02, 1.1 * q), -20 - 90 * tramo(t, ABRE - 250, 240))
    elif c.s is None:
        U.llave(c, 640, 330, 1)
    c.confeti(CORTA, 90)
    c.tono((255, 250, 240))
    if t < CORTA:
        _t, dice, responde = _textos(e, 'a')
        c.globo(800, dice, (40, 40, 420, 132), (340, 200))
        c.globo(2600, responde, (830, 62, 340, 92), (920, 198))
    c.titular(ABRE + 500, "Primera sede. Huele a pintura fresca y a ilusión.", y=626)


def sede_b(e, c, t):
    """Izan el letrero del club: sube torcido, cae derecho."""
    SUBE, CAE = 3300, 4600
    c.cam((0, 640, 690, .74), (SUBE, 640, 690, .72), (CAE, 640, 674, .66), (6800, 640, 672, .66), golpes=((CAE + 200, 20),))
    c.fondo('callejon', 'tarde', z0=.7, prof=.3)
    c.haces(CALIDO, 3, .16)
    k = tramo(t, SUBE, 1100, _suave)
    cae = _acelera(_01((t - CAE) / 200))
    y = _mix(SUELO - 60, -150, k) + 70 * cae
    giro = (12 * math.sin(t / 260) * (1 - k * .5) - 9 * k) * (1 - cae) + 4 * math.sin((t - CAE) / 60) * math.exp(-max(0, t - CAE - 200) / 260) * (t > CAE)
    letrero = U.rotulo(c, e.m['club'].upper(), 84, c.uno, PAPEL if sum(c.uno) < 420 else TINTA, 8)
    if letrero is not None and (t > SUBE - 200):
        s = min(1.0, 900 / letrero.get_width())
        if t < CAE and c.s is not None:
            for d in (-.4, .4):
                a, b = c.m(640 + d * letrero.get_width() * s, y - 30), c.m(640 + d * 300, -400)
                pygame.draw.line(c.s, TINTA, a, b, 6)
        c.luz(640, y, 520, (120, 96, 46), .8 * cae)
        c.imagen(letrero, 640, y, s * tramo(t, SUBE - 200, 250, _rebote), giro)
    jala = lambda q: {**OFRECE, 'to': -8 + 8 * math.sin(q / 130), 'b1': 70 + 16 * math.sin(q / 130), 'b2': 78 - 16 * math.sin(q / 130), 'bo': 1}  # noqa: E731
    c.actor(presidente(e), cambia(SUBE, serie((0, 'pose'), (900, 'senala', _rebote), (2600, 'pose')), cambia(CAE - 100, jala, serie((CAE + 100, 'lamento'), (CAE + 600, 'brazos', _rebote)))), 380)
    c.actor(e.dt, cambia(SUBE, habla('pose', 2600, 3200, 2), cambia(CAE - 60, jala, serie((CAE + 100, {**AGACHA, 'bo': 1}), (CAE + 700, 'puno', _rebote)))), 900, 0, True)
    c.polvo(640, -20, t - CAE - 180, 20, 900)
    c.golpe(260, -80, t - CAE - 180, 110)
    c.golpe(1020, -80, t - CAE - 180, 110)
    c.confeti(CAE + 200, 100)
    c.publico(796, 1.4, 1.2, 20, 1, desde=CAE)
    c.tono((255, 248, 236))
    if t < SUBE:
        charla(e, c, 'a', 700, 2300)
    c.titular(CAE + 700, "Quedó derecho a la primera. Bueno, a la segunda.", y=626)


def pitazo_a(e, c, t):
    """El primer pitazo: el balón en el punto, silencio… y sale hacia ti."""
    P, G_ = 2300, 3000
    if t < G_ + 620:
        c.cam((0, 640, 640, .56), (P, 640, 900, 1.24), (G_, 640, 920, 1.3), (G_ + 500, 640, 760, .9), golpes=((P, 10), (G_, 26)), vaiven=3)
    else:
        c.cam((G_ + 620, 640, 640, .56), (7400, 640, 640, .6), golpes=((G_ + 640, 20),), sitio=5500)
    c.fondo('tribuna_noche', 'noche', z0=.66, sube=20)
    c.haces(CALIDO, 5, .3)
    c.flashes(12, 60, 340)
    if t < G_ + 620:
        c.oscuro(.3 * tramo(t, 900, 900) * (1 - tramo(t, G_, 150)))
        c.actor(e.p, serie((0, 'parado'), (1500, {**POSES['parado'], 'ca': 14}), (G_ - 420, {**POSES['remate']}, _suave), (G_, 'zapatazo', _acelera), (G_ + 500, 'zapatazo')), 560)
        if t < G_:
            c.balon(700, 652 - 2 * abs(math.sin(t / 60)) * (t > P), 0, .62)
        else:                                                            # viene directo a la pantalla
            u = (t - G_) / 620
            if c.s is not None:
                px, py = c.m(700, 640)
                k = .5 + 7 * u ** 2.2
                c.cosa('balon', *(((_mix(px, 640, u) - W / 2 - c.dx) / c.z + c.cx), ((_mix(py, 330, u) - H / 2 - c.dy) / c.z + c.cy)), k / c.z, -t)
        c.golpe(700, 640, t - G_, 220)
        c.velocidad(.8 * tramo(t, G_, 200))
    else:
        _once(e, c, t, G_ + 700, pose='brazos')
        c.actor(e.dt, serie((G_ + 620, AGACHA), (G_ + 900, 'alza', _rebote), (G_ + 1900, G.BAJA_PUNO), (G_ + 2200, G.ALZA_PUNO, _rebote), (G_ + 3200, 'pose')), 640)
        c.confeti(G_ + 300, 140)
        c.canon(G_ + 640, 40, 640, 1, 70)
        c.canon(G_ + 700, 1240, 640, -1, 70)
        c.publico(784, 1.4, 1.3, 28)
        c.destello(G_ + 620, 420)
    c.tono()
    c.titular(300, "El primer partido de la historia del club. Silencio.", hasta=P - 100)
    c.estampa("¡PRRRI!", (980, 220), P, 104, 6, hasta=G_ - 60)
    nombre_grande(e, c, G_ + 1000, 5400)
    ficha_del_dia(e, c, 5550)


def pitazo_b(e, c, t):
    """Se ponen la primera camiseta, salen del túnel y el estadio se abre."""
    SALE = 2900
    if t < SALE:
        c.cam((0, 640, 700, .8), (1500, 640, 704, .8), (SALE, 640, 800, 1.1, _acelera))
        c.fondo('tunel', 'noche', z0=.8, zoom=1 + .4 * _acelera(t / SALE))
        k = _acelera(t / SALE)
        c.luz(640, 330, 260 + 900 * k, (255, 246, 216), .4 + .6 * k, mundo=False)
        anda_ = lambda i: {**POSES['aleja'], 'to': 1.5 * math.sin(t / 260 + i), 'm1': POSES['aleja']['m1'] + 7 * math.sin(t / 260 + i), 'm2': POSES['aleja']['m2'] - 7 * math.sin(t / 260 + i)}  # noqa: E731
        c.siluetas(tuple((q, anda_(i), x, 7 * abs(math.sin(t / 260 + i))) for i, (q, x) in enumerate(((e.otros[0], 330), (e.otros[1], 950), (e.dt, 640)))))
        c.oscuro(.3 * tramo(t, 200, 300) * (1 - tramo(t, 1900, 300)))
        img = U.camiseta(c, e.club, "FUNDADOR", 1, 460)
        if img is not None and 200 < t < 2300:
            q = tramo(t, 200, 420, _rebote) * (1 - tramo(t, 1950, 260))
            c.luz(640, 360, 460, (120, 96, 46), q, mundo=False)
            r = pygame.transform.rotozoom(img, 4 * math.sin(t / 400), max(.03, .95 * q))
            c.s.blit(r, r.get_rect(center=(640, 366)))
        c.tono((250, 246, 255), 1.2)
        c.titular(500, "La primera camiseta. La guardas o la sudas.", hasta=SALE - 300)
        if c.s is not None and k > .75:
            s = c.capa(('blanco tunel',), lambda: pygame.Surface((W, H)))
            s.fill((255, 250, 234))
            s.set_alpha(round(255 * (k - .75) * 4))
            c.s.blit(s, (0, 0))
        return
    c.capa(('blanco tunel',), lambda: pygame.Surface((W, H)))
    c.cam((SALE, 640, 690, .8), (SALE + 1000, 640, 640, .58, _frena), (7600, 640, 640, .6), golpes=((SALE, 18),), sitio=5700)
    c.fondo('bengalas', 'fiesta', z0=.62, sube=30)
    c.haces(CALIDO, 5, .34)
    c.flashes(14, 40, 330)
    for i, x in enumerate((60, 1220)):
        c.humo(x, 690, c.uno, 0, 8, 620, 150)
    for i, x in enumerate((235, 440, 840, 1045)):
        pose, xf = anda(SALE - 200, SALE + 900 + i * 60, 640 + (x - 640) * .3, x, fiesta(i, 90), True)
        c.actor(e.otros[i], pose, xf, 34, x < 640 and t < SALE + 900 or i > 1 and t > SALE + 900)
    c.actor(e.dt, serie((SALE, {**POSES['parado'], 'ca': -18}), (SALE + 700, 'brazos', _rebote), (SALE + 2000, G.ALZA_PUNO, _rebote), (SALE + 3300, 'pose')), 640)
    c.confeti(SALE, 140)
    c.publico(784, 1.4, 1.3, 28)
    c.destello(SALE, 700)
    c.tono()
    nombre_grande(e, c, SALE + 1200, 5600)
    ficha_del_dia(e, c, 5750)


_LLEGADA = {'gigante': ((5400, 1720), (5400, None)), 'grande': ((5400, 2500), (5400, 2900)), 'modesto': ((5200, None), (5200, None)), 'dormido': ((5400, None), (5400, None)), 'humilde': ((5600, None), (5400, None))}
_PLANTEL = {'gigante': ((7400, 2300), (8000, 4700)), 'grande': ((7200, 3300), (7300, 3800)), 'modesto': ((7300, None), (7200, 3200)), 'dormido': ((7600, 3800), (7500, None)), 'humilde': ((7500, None), (7500, 4300))}
ESCENAS: dict = {}
for _t in LLEGADAS:
    for _i, _v in enumerate('ab'):
        ESCENAS[f'llegada_{_t}_{_v}'] = (globals()[f'llegada_{_t}_{_v}'], *_LLEGADA[_t][_i], 'tinta')
        ESCENAS[f'oficina_{_t}_{_v}'] = (globals()[f'oficina_{_t}_{_v}'], 7000, None, 'barrido' if _v == 'a' else 'tinta')
        ESCENAS[f'plantel_{_t}_{_v}'] = (globals()[f'plantel_{_t}_{_v}'], *_PLANTEL[_t][_i], 'tinta')
for _t in FUNDACIONES:
    ESCENAS[f'idea_{_t}'] = (globals()[f'idea_{_t}'], 5400, None, 'tinta')
ESCENAS.update(escudo_a=(escudo_a, 5600, 1200, 'barrido'), escudo_b=(escudo_b, 5600, 1100, 'destello'), sede_a=(sede_a, 6800, None, 'tinta'), sede_b=(sede_b, 7000, None, 'tinta'),
               pitazo_a=(pitazo_a, 7600, 3650, 'barrido'), pitazo_b=(pitazo_b, 7800, 2900, 'tinta'))
