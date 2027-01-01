# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL ESQUELETO DE LOS MUÑECOS
Los huesos y las poses que comparten las viñetas del partido (muneco.py) y las figuras de las noticias (figuras_tinta.py).
Una pose son ángulos de articulaciones, no puntos sueltos: brazos y piernas miden siempre lo mismo y pasar de una pose a
otra (`intermedia`) también da cuerpos posibles.

- Medidas: un futbolista de unas 7 cabezas; la cadera es el origen, mira a la derecha y `y` crece hacia abajo.
- Ángulos en grados desde «colgando»: 0 abajo, 90 al frente, 180 arriba, -90 atrás. El codo suma y la rodilla resta.
- _pose(...): admite manos (`mano1`, `mano2`) y pies (`pies`) como puntos y saca de ahí los ángulos.
- esqueleto(pose): dónde queda cada articulación; la altura de la cadera sale de lo que toca el piso.
- LIMITES: hasta dónde dobla cada articulación. Los vigila tests/test_cuerpos.py.

El lado 1 es el cercano a quien mira (derecho del jugador) y el 2, el lejano. Aquí no se dibuja nada.
"""
from __future__ import annotations

import math

BRAZO, ANTEBRAZO, MUSLO, CANILLA = 130, 106, 172, 168
CINTURA, CUELLO, HOMBROS = 70, 200, 172                 # alturas sobre la cadera
HOMBRO, CADERA = 78, 34                                 # medio ancho de frente
CABEZA = .54                                            # escala de la cara de personajes.py (unos 188 de alto)
SUELA, LEJOS = 40, .94                                  # del tobillo al piso; cuánto se achica el lado lejano
FONDO = 8                                               # el pie lejano pisa un poco más arriba
NALGA, RODILLA = 50, 28

LIMITES = {
    'hombro': (-60, 188),       # al frente y atrás; abierto hacia fuera llega a -188
    'codo': (0, 146),           # hacia el frente; con el brazo abierto (el hombro rota) también al otro lado
    'cadera': (-36, 128),       # abierta hacia fuera, hasta -52
    'rodilla': (0, 146),        # la canilla solo va hacia atrás
    'tobillo': (-32, 58),       # punta arriba y punta abajo
    'cuello': (-45, 45),
    'columna': (-32, 48),       # pecho respecto a la cadera
}
CUERPOS = {'delgado': (.84, .92), 'normal': (1.0, 1.0), 'fuerte': (1.2, 1.12)}      # grosor, ancho de hombros
TALLAS = {'baja': .94, 'media': 1.0, 'alta': 1.06}

# Lo que se puede mezclar entre dos poses. to: pecho, pe: cadera, gi y gp: cuánto giran pecho y cadera (0 de frente,
# 90 de perfil), ca: cabeza, bo: boca; brazo: b (hombro), c (codo), a (0 al frente, 1 abierto hacia fuera);
# pierna: m (muslo), r (rodilla), t (punta del pie, 0 plano), d (hacia dónde mira el pie: 1 derecha, -1 izquierda).
CANALES = ('x', 'altura', 'to', 'pe', 'gi', 'gp', 'ca', 'bo', 'b1', 'c1', 'a1', 'b2', 'c2', 'a2',
           'm1', 'r1', 't1', 'd1', 'm2', 'r2', 't2', 'd2')


def _dir(a: float) -> tuple:
    return math.sin(math.radians(a)), math.cos(math.radians(a))


def _mas(o, a, largo) -> tuple:
    s, k = _dir(a)
    return o[0] + s * largo, o[1] + k * largo


def _dos_huesos(o, meta, l1, l2, lado) -> tuple:
    """(ángulo del primero, doblez) para que dos huesos lleguen de `o` a `meta`; si no alcanza, quedan casi rectos."""
    dx, dy = meta[0] - o[0], meta[1] - o[1]
    d = min(max(math.hypot(dx, dy), abs(l1 - l2) + 1), (l1 + l2) * .9995)
    f = math.acos((d * d - l1 * l1 - l2 * l2) / (2 * l1 * l2))
    return (math.degrees(math.atan2(dx, dy) - lado * math.atan2(l2 * math.sin(f), l1 + l2 * math.cos(f))),
            lado * math.degrees(f))


def _tronco(p: dict) -> dict:
    """Columna, hombros y caderas."""
    cintura = _mas((0, 0), 180 - p['pe'], CINTURA)

    def punto(u, ancho=0.0):
        """Un punto del tronco: `u` de alto sobre la cadera y `ancho` hacia el frente."""
        a, o, r = (p['pe'], (0, 0), u) if u < CINTURA else (p['to'], cintura, u - CINTURA)
        x, y = _mas(o, 180 - a, r)
        s, k = _dir(a)
        return x + k * ancho, y + s * ancho

    def hombro(lado, b):
        sube = max(0, abs(b + p['to']) - 70) / 110            # al levantar el brazo sube el omoplato
        x, y = punto(HOMBROS + 18 * sube, lado * (HOMBRO * math.cos(math.radians(p['gi'])) - 8 * sube))
        return x, y + (4 if lado < 0 else -4)
    ancho = CADERA * math.cos(math.radians(p['gp']))
    return {'punto': punto, 'cuello': punto(CUELLO), 'hombro1': hombro(-1, p['b1']), 'hombro2': hombro(1, p['b2']),
            'cadera1': punto(0, -ancho), 'cadera2': punto(0, ancho)}


def _mira(d: float) -> float:
    """Hacia dónde dobla la rodilla: del lado contrario a la punta del pie."""
    return max(-1, min(1, d * 3))


def suela(p: dict, lado: int, tobillo: tuple) -> tuple:
    """(talón, punta) de la suela en la pose."""
    d, g, z = p[f'd{lado}'], math.radians(p[f't{lado}']), 1 if lado == 1 else LEJOS
    s = 1 if d >= 0 else -1
    return tuple((tobillo[0] + s * (x * abs(d) * math.cos(g) - y * math.sin(g)) * z,
                  tobillo[1] + (x * abs(d) * math.sin(g) + y * math.cos(g)) * z) for x, y in ((-26, SUELA), (80, SUELA - 1)))


def esqueleto(p: dict) -> dict:
    """Las articulaciones con la cadera en (0, 0). `piso`: a qué altura queda el suelo; `toca`: qué tan lejos está cada parte."""
    h = _tronco(p)
    for i in (1, 2):
        b, z = p[f'b{i}'], 1 if i == 1 else LEJOS
        h[f'codo{i}'] = _mas(h[f'hombro{i}'], b, BRAZO)
        h[f'mano{i}'] = _mas(h[f'codo{i}'], b + p[f'c{i}'], ANTEBRAZO)
        h[f'giro{i}'] = 90 - b - p[f'c{i}']
        h[f'rodilla{i}'] = _mas(h[f'cadera{i}'], p[f'm{i}'], MUSLO)
        h[f's{i}'] = p[f'm{i}'] - p[f'r{i}'] * _mira(p[f'd{i}'])
        h[f'pie{i}'] = _mas(h[f'rodilla{i}'], h[f's{i}'], CANILLA)
        h[f'suela{i}'] = suela(p, i, h[f'pie{i}'])
    c = (p['to'] * .4 + p['ca'] * .6)
    h['cara'] = _mas(h['cuello'], 180 - c, 62)
    h['coronilla'] = _mas(h['cara'], 180 - p['ca'], 54)
    abajo = {'pie1': max(q[1] for q in h['suela1']), 'pie2': max(q[1] for q in h['suela2']) + FONDO,
             'rodilla1': h['rodilla1'][1] + RODILLA, 'rodilla2': h['rodilla2'][1] + RODILLA + FONDO, 'cola': NALGA,
             'mano1': h['mano1'][1] + 26, 'codo1': h['codo1'][1] + 20, 'mano2': h['mano2'][1] + 26 + FONDO,
             'espalda': h['punto'](150)[1] + 44}
    h['piso'] = max(abajo.values()) + p['altura']
    h['toca'] = {k: h['piso'] - v for k, v in abajo.items()}
    return h


def equilibrio(h: dict) -> float:
    """La `x` del centro de gravedad."""
    def medio(a, b):
        return (h[a][0] + h[b][0]) / 2
    x = h['punto'](105)[0] * .50 + h['cara'][0] * .08
    for i in '12':
        x += medio('hombro' + i, 'codo' + i) * .028 + medio('codo' + i, 'mano' + i) * .022
        x += medio('cadera' + i, 'rodilla' + i) * .10 + medio('rodilla' + i, 'pie' + i) * .06
    return x


def intermedia(a: dict, b: dict, u: float) -> dict:
    """El instante `u` (0 a 1) entre dos poses."""
    cerca = a if u < .5 else b
    return {**cerca, **{k: a[k] + (b[k] - a[k]) * u for k in CANALES}}


# ════════════════════════════════════════════════════════════ poses
def _pose(apoyo=('pie1', 'pie2'), pies=None, mano1=None, mano2=None, manos=('suelta', 'suelta'), delante=False, tras=False,
          frente=False, **o) -> dict:
    """Una pose. `pies`: (x del cercano, x del lejano, cuánto se agacha) con los dos plantados; `mano1`, `mano2`: (x, y, lado del
    codo) para llevar la mano a un punto. `delante`: el brazo lejano tapa el pecho; `tras`: el cercano va detrás de la
    cabeza; `frente`: la pierna cercana tapa la camiseta. Lo demás son canales, o avisos para la prueba: `sentado` y
    `cargado` descansan en otra cosa y `escalon` tiene el pie lejano más arriba."""
    p = dict.fromkeys(CANALES, 0.0)
    p.update(x=640, gi=28, gp=28, b1=-10, c1=14, b2=8, c2=16, d1=-.6, d2=.9)
    p['pe'] = o.get('to', 0) * .5
    p.update(o)
    p.update(apoyo=apoyo, manos=manos, delante=delante, tras=tras, frente=frente)
    t = _tronco(p)
    if pies:
        for i, x in ((1, pies[0]), (2, pies[1])):
            meta = (x, MUSLO + CANILLA - pies[2] - (0 if i == 1 else FONDO - SUELA * (1 - LEJOS)))
            lado = -1 if p[f'd{i}'] > 0 else 1
            p[f'm{i}'], r = _dos_huesos(t[f'cadera{i}'], meta, MUSLO, CANILLA, lado)
            p[f'r{i}'] = abs(r)
    for i, m in ((1, mano1), (2, mano2)):
        if m:
            for _ in range(3):                                    # el hombro sube con el brazo: se afina
                p[f'b{i}'], p[f'c{i}'] = _dos_huesos(_tronco(p)[f'hombro{i}'], m[:2], BRAZO, ANTEBRAZO, m[2])
                if i == 1 and p['a1'] and p['b1'] > 120:          # abierto hacia fuera se cuenta en negativo
                    p['b1'] -= 360
                elif i == 2 and p['b2'] < -120:
                    p['b2'] += 360
    return p


# instante, muslo, rodilla y punta del pie en una zancada: pisa (0), empuja (.3), recoge (.45) y vuelve a adelantar
_ZANCADA = ((0, 26, 16, 0), (.13, 4, 30, 0), (.30, -27, 10, 56), (.45, -14, 84, 104), (.60, 30, 112, 84), (.76, 66, 92, 22),
            (.89, 54, 38, -20), (1, 26, 16, 0))


def corriendo(f: float, x: float = 640, to: float = 14, bo: float = .3, ca: float = 4) -> dict:
    """Un instante de la carrera (`f`: 0 a 1). Brazo y pierna contrarios van juntos; pecho y cadera giran al revés."""
    def pierna(g):
        g -= math.floor(g)
        a, b = next((a, b) for a, b in zip(_ZANCADA, _ZANCADA[1:]) if b[0] >= g)
        u = (g - a[0]) / (b[0] - a[0])
        return [a[i] + (b[i] - a[i]) * u for i in (1, 2, 3)]
    k, g = math.cos(2 * math.pi * (f - .82)), (f % .5 - .3) / .2
    (m1, r1, t1), (m2, r2, t2) = pierna(f), pierna(f + .5)
    return _pose(('pie1',) if f % 1 < .3 else ('pie2',) if .5 <= f % 1 < .8 else (), x=x, to=to, pe=to * .6, ca=ca, bo=bo,
                 altura=24 * math.sin(math.pi * g) if g > 0 else 0, gi=60 - 18 * k, gp=60 + 12 * k, manos=('puño', 'puño'),
                 b1=-12 - 44 * k, c1=88 - 12 * k, b2=-8 + 44 * k, c2=88 + 12 * k, m1=m1, r1=r1, t1=t1, d1=1, m2=m2, r2=r2,
                 t2=t2, d2=1)


_AB = dict(a1=1, a2=1)
_PIE = dict(d1=1, d2=1)

POSES = {
    # ---- con el balón
    'carrera': corriendo(.90),
    'conduce': corriendo(.40, ca=12, bo=.1),
    'remate': _pose(('pie2',), x=640, to=-8, gi=20, gp=52, ca=10, bo=1, **_AB, **_PIE, b1=-48, c1=-34, b2=62, c2=38, m1=46, r1=10,
                    t1=-14, m2=-4, r2=16, manos=('abierta', 'abierta')),
    'zapatazo': _pose(('pie2',), x=640, to=-22, pe=-14, gi=16, gp=58, ca=-2, bo=1, **_AB, **_PIE, b1=-56, c1=-32, b2=88, c2=36,
                      m1=76, r1=8, t1=-34, m2=0, r2=16, manos=('abierta', 'abierta')),
    'volea': _pose(('pie2',), x=560, to=-44, pe=-34, gi=22, gp=60, ca=-12, bo=1, **_AB, **_PIE, b1=-72, c1=-18, b2=84, c2=26,
                   m1=98, r1=6, t1=-52, m2=-2, r2=13, manos=('abierta', 'abierta')),
    'chilena': _pose((), x=640, altura=120, to=-112, pe=-96, gi=34, gp=60, ca=-72, bo=1, a1=1, a2=1, **_PIE, b1=-26, c1=-30, b2=148,
                     c2=22, m1=170, r1=6, t1=-132, m2=98, r2=74, t2=10, manos=('abierta', 'abierta')),
    'cabezazo': _pose((), x=690, altura=70, to=16, pe=-4, gi=36, gp=54, ca=26, bo=1, **_AB, **_PIE, b1=-66, c1=-52, b2=58, c2=62,
                      m1=-14, r1=76, t1=112, m2=18, r2=48, t2=62, manos=('puño', 'puño')),
    'domina': _pose(('pie2',), to=-4, gi=24, gp=44, ca=18, **_AB, **_PIE, b1=-52, c1=-30, b2=56, c2=30, m1=74, r1=66, t1=-2, m2=-5,
                    r2=8, manos=('suelta', 'suelta')),
    # ---- por el suelo y por el aire
    'barrida': _pose(('cola', 'mano1', 'pie1'), x=440, to=-46, pe=-28, gi=34, gp=60, ca=-14, bo=1, a1=1, a2=1, **_PIE, m1=89, r1=3,
                     t1=-66, m2=145, r2=133, t2=4, mano1=(-238, 34, 1), b2=108, c2=44, manos=('abierta', 'abierta')),
    'caido': _pose(('cola', 'pie1', 'pie2'), x=520, to=-24, pe=-14, gi=38, gp=58, ca=10, bo=1, a1=1, **_PIE, m1=88, r1=4, t1=-72,
                   m2=134, r2=100, t2=0, mano1=(-176, 34, 1), mano2=(112, -146, 1), manos=('abierta', 'puño'), delante=False),
    'vuelo': _pose((), x=640, altura=330, to=76, pe=62, gi=14, gp=40, ca=52, bo=1, tras=True, **_PIE, b1=92, c1=10, b2=106, c2=4, a1=0, m1=-42,
                   r1=34, t1=112, m2=-72, r2=30, t2=142, manos=('abierta', 'abierta')),
    'rodillas': _pose(('rodilla1', 'rodilla2'), to=-10, pe=-2, gi=24, gp=40, ca=-14, bo=1, **_AB, **_PIE, b1=-116, c1=-34, b2=114,
                      c2=34, m1=-2, r1=86, t1=138, m2=4, r2=92, t2=138, manos=('abierta', 'abierta')),
    # ---- celebraciones
    'salto': _pose((), x=660, altura=120, to=6, gi=30, gp=52, ca=0, bo=1, a2=1, **_PIE, b1=-46, c1=84, b2=158, c2=14, m1=72, r1=88,
                   t1=26, m2=-14, r2=62, t2=100, manos=('puño', 'puño')),
    'festejo': _pose((), x=660, altura=60, to=-4, gi=22, gp=48, ca=-12, bo=1, **_AB, **_PIE, b1=-148, c1=-22, b2=146, c2=24, m1=12,
                     r1=84, t1=92, m2=30, r2=62, t2=52, manos=('abierta', 'abierta')),
    'euforia': _pose(pies=(-62, 62, 3), to=-3, gi=20, ca=-8, bo=1, **_AB, b1=-128, c1=-44, b2=128, c2=44, manos=('abierta', 'abierta')),
    'puño': _pose(x=650, pies=(-88, 92, 26), to=-6, gi=16, gp=34, ca=-10, bo=1, a2=1, b1=-34, c1=112, b2=112, c2=66,
                  manos=('puño', 'puño')),
    'puno': _pose(pies=(-56, 58, 3), to=-3, gi=20, ca=-6, bo=1, a1=1, a2=1, mano1=(-62, -22, 1), b2=160, c2=12, manos=('puño', 'puño')),
    'brazos': _pose(x=650, pies=(-66, 70, 3), to=-4, gi=14, ca=-8, bo=1, **_AB, b1=-98, c1=-18, b2=98, c2=18,
                    manos=('abierta', 'abierta')),
    'alza': _pose(pies=(-54, 56, 3), gi=14, ca=-8, bo=1, **_AB, mano1=(-52, -388, -1), mano2=(54, -388, 1), manos=('abierta', 'abierta'),
                  tras=True),
    # ---- gestos
    'protesta': _pose(x=650, pies=(-64, 66, 6), to=5, gi=18, ca=6, bo=.9, **_AB, b1=-32, c1=-84, b2=34, c2=82,
                      manos=('abierta', 'abierta')),
    'lamento': _pose(x=650, pies=(-52, 54, 7), to=6, pe=0, gi=20, ca=16, bo=.5, **_AB, mano1=(-66, -296, -1), mano2=(92, -292, 1),
                     manos=('abierta', 'abierta')),
    'tarjeta': _pose(x=640, pies=(-50, 54, 2.5), gi=26, ca=0, bo=.7, a2=1, b1=-12, c1=20, b2=158, c2=10, manos=('puño', 'puño')),
    'senala': _pose(pies=(-58, 60, 3), to=4, gi=26, ca=4, bo=1, a1=1, a2=1, mano1=(-62, -22, 1), b2=94, c2=4, manos=('puño', 'índice'),
                    delante=True),
    'da_la_mano': _pose(pies=(-48, 62, 3), to=5, gi=34, gp=34, ca=4, b1=-10, c1=18, b2=42, c2=44, manos=('suelta', 'suelta'),
                        delante=True),
    'muestra': _pose(pies=(-48, 50, 2.5), gi=16, ca=4, **_AB, mano1=(-62, -84, 1), mano2=(66, -84, -1), manos=('puño', 'puño'), delante=True),
    # ---- quietos
    'parado': _pose(pies=(-44, 46, 2), gi=24),
    'abatido': _pose(pies=(-42, 44, 3), to=9, pe=2, gi=30, ca=30, b1=-4, c1=12, b2=2, c2=12),
    'pose': _pose(x=650, pies=(-58, 60, 2.5), gi=20, ca=-3, **_AB, mano1=(-62, -22, 1), mano2=(64, -24, -1), manos=('puño', 'puño')),
    'cruzado': _pose(pies=(-54, 56, 2.5), to=-2, gi=16, ca=-3, a1=1, a2=1, b1=-12, c1=112, b2=14, c2=-106, manos=('puño', 'puño'),
                     delante=True),
    'camina': _pose(x=650, to=4, gi=38, gp=68, ca=10, **_PIE, b1=-26, c1=18, b2=24, c2=24, m1=23, r1=4, t1=-5, m2=-14, r2=20,
                    t2=16),
    'aleja': _pose(gi=14, gp=14, **_AB, b1=-16, c1=16, b2=14, c2=-10, pies=(-36, 38, 2), d1=-.42, d2=.42),
    'escalon': _pose(escalon=True, to=16, pe=8, gi=44, gp=70, ca=0, bo=.3, **_PIE, b1=30, c1=84, b2=-46, c2=78, m1=-10, r1=10, m2=80,
                     r2=78, manos=('puño', 'puño')),
    'sentado': _pose(sentado=True, to=-4, gi=34, gp=54, ca=6, **_PIE, m1=86, r1=80, m2=84, r2=96, mano1=(112, -34, 1),
                     mano2=(146, -42, 1)),
    'a_hombros': _pose((), cargado=True, to=-3, gi=16, gp=16, ca=-6, bo=1, **_AB, b1=-128, c1=-44, b2=128, c2=44, m1=-46, r1=40, t1=14, d1=-.8, m2=46,
                       r2=40, t2=14, d2=.8, manos=('abierta', 'abierta')),
    # ---- de fantasía. En la rabona la cadera gira de más (gp pasa de 90): la pierna que pega queda cruzada por detrás de la de apoyo
    'rabona_arma': _pose(('pie1',), to=-6, pe=-4, gi=40, gp=102, ca=12, bo=.4, **_AB, **_PIE, b1=-70, c1=-24, b2=72, c2=30, m1=-2, r1=16, t1=18,
                         m2=-30, r2=92, t2=96, manos=('abierta', 'abierta')),
    'rabona': _pose(('pie1',), to=-18, pe=-10, gi=24, gp=102, ca=14, bo=1, **_AB, **_PIE, b1=-92, c1=-20, b2=98, c2=24, m1=-4, r1=10, t1=14,
                    m2=48, r2=22, t2=6, manos=('abierta', 'abierta')),
    'trivela': _pose(('pie2',), to=-16, pe=-10, gi=10, gp=60, ca=8, bo=1, **_AB, **_PIE, b1=-84, c1=-30, b2=104, c2=20, m1=58, r1=26, t1=24,
                     m2=-6, r2=12, manos=('abierta', 'abierta')),
    'talonazo': _pose(('pie2',), to=14, pe=8, gi=30, gp=56, ca=-4, bo=.8, **_AB, **_PIE, b1=-56, c1=-28, b2=52, c2=34, m1=-32, r1=10, t1=34,
                      m2=6, r2=20, t2=14, manos=('abierta', 'abierta')),
    'escorpion': _pose((), altura=120, to=62, pe=72, gi=30, gp=54, ca=24, bo=1, **_AB, **_PIE, b1=-30, c1=-40, b2=46, c2=40, m1=-106, r1=116,
                       t1=226, m2=-98, r2=90, t2=200, manos=('abierta', 'abierta')),
    'tijera': _pose((), altura=170, to=-84, pe=-72, gi=10, gp=40, ca=-46, bo=1, **_AB, **_PIE, b1=-66, c1=-24, b2=130, c2=24, m1=98, r1=4,
                    t1=-70, m2=44, r2=70, t2=40, manos=('abierta', 'abierta')),
    'pechazo': _pose((), altura=46, to=-20, pe=-2, gi=34, gp=50, ca=-4, bo=1, **_AB, **_PIE, b1=-72, c1=-40, b2=-22, c2=-40, m1=-16, r1=60,
                     t1=92, m2=22, r2=40, t2=44, manos=('puño', 'puño')),
    'espaldazo': _pose(pies=(-58, 84, 60), to=62, pe=36, gi=50, gp=56, ca=30, bo=.4, **_AB, **_PIE, t1=10, b1=-96, c1=-20, b2=-60, c2=-16,
                       manos=('abierta', 'abierta')),
    'pisa': _pose(('pie2',), to=6, pe=2, gi=22, gp=44, ca=20, bo=.2, **_AB, **_PIE, b1=-62, c1=-24, b2=64, c2=30, m1=56, r1=66, t1=-4, m2=-4,
                  r2=12, manos=('abierta', 'abierta')),
    'abierto': _pose(pies=(-118, 122, 44), to=14, pe=6, gi=14, gp=20, ca=22, bo=.5, **_AB, b1=-64, c1=-24, b2=64, c2=26,
                     manos=('abierta', 'abierta')),
    'de_frente': _pose(pies=(-64, 66, 30), to=2, pe=0, gi=8, gp=8, ca=6, bo=.3, **_AB, b1=-58, c1=-26, b2=58, c2=26, d1=-.5, d2=.5,
                       manos=('abierta', 'abierta')),
    'una_mano': _pose((), altura=150, to=12, pe=6, gi=18, gp=44, ca=-16, bo=.6, a1=1, a2=0, **_PIE, b1=-50, c1=94, b2=160, c2=6, m1=-22, r1=70,
                      t1=104, m2=10, r2=22, t2=46, manos=('puño', 'abierta')),
    'patas_arriba': _pose((), altura=70, to=-62, pe=-44, gi=26, gp=50, ca=-28, bo=1, **_AB, **_PIE, b1=-84, c1=-22, b2=110, c2=20, m1=118, r1=24,
                          t1=-62, m2=92, r2=40, t2=-20, manos=('abierta', 'abierta')),
    'amarra': _pose(('rodilla1', 'pie2'), to=46, pe=22, gi=44, gp=56, ca=46, bo=0, **_PIE, a2=1, m1=-6, r1=84, t1=146, m2=100, r2=112, t2=10,
                    mano1=(132, 108, 1), mano2=(150, 112, 1), manos=('puño', 'puño'), delante=True),
    'bebe': _pose(x=650, pies=(-52, 56, 3), to=-10, pe=-3, gi=24, ca=-34, bo=.5, a1=1, a2=1, mano1=(-62, -22, 1), mano2=(88, -268, 1),
                  manos=('puño', 'puño')),
    'ordena': _pose(pies=(-66, 70, 6), to=-4, pe=-2, gi=20, ca=-4, bo=1, **_AB, b1=-96, c1=-6, b2=60, c2=78, manos=('índice', 'abierta')),
}
