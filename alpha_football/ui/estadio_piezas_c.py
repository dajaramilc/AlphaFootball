# -*- coding: utf-8 -*-
"""ALPHA FOOTBALL — Diez estadios más (tanda c)."""
import math

from alpha_football.ui import estadio_piezas as P
from alpha_football.ui.estadio_piezas import N, PI, caja, cara, cilindro, hx, linea, pt
from alpha_football.ui.estadio_piezas_mas import anillo_de, con_cerca, globo, montana, palabra, poligono

BLANCO = (255, 255, 255)


def _k(c, v):
    """El valor que toca en cada nivel (cinco valores)."""
    return v[c['n'] - 1]


def _banda(c, fuera, a, b, col, fuera2=None, **k):
    """Banda que sigue la grada; fuera/fuera2 se suman al borde y a/b son (fracción de H, unidades)."""
    o2 = fuera if fuera2 is None else fuera2
    return P._vuelta(c['F'], lambda t: c['borde'](t) + fuera, lambda t: c['H'](t) * a[0] + a[1],
                     lambda t: c['H'](t) * b[0] + b[1], col, o1=lambda t: c['borde'](t) + o2,
                     hay=k.pop('hay', None) or (lambda t: c['H'](t) > 0), **k)


def _bola(x, y, z, r, col, cerca=3):
    return globo(x, y, z, r, col, gajos=10, pisos=6, cerca=cerca)


def _disco(x, y, z, rx, rz, col, cerca, lados=12):
    """Óvalo plano mirando al frente."""
    return poligono([(x + rx * math.cos(2 * PI * i / lados), y, z + rz * math.sin(2 * PI * i / lados))
                     for i in range(lados)], col, cerca=cerca)


def _loma(x, y, w, h, col, cerca, pico=2.0):
    """Silueta de cerro o duna mirando al frente; con `pico` bajo la cima es puntuda."""
    p = [(x + w * (i / 16 - .5), y, h * max(0, 1 - abs(i / 8 - 1) ** pico) ** (1 if pico < 2 else 1.4))
         for i in range(17)]
    return poligono(p, col, cerca=cerca)


# ─── Mineirao Embargado
def _costillas(c):
    """Cuarenta y cuatro costillas que suben y se doblan sobre la grada."""
    F, r = c['F'], []
    for i in range(44):
        t = 2 * PI * (i + .5) / 44
        h, o = c['H'](t), c['borde'](t)
        if not h:
            continue
        s = .5 if c['n'] == 1 else 1
        perfil = [(o + 3.2 * s, 0), (o + 2.6 * s, h * .75), (o + .8 * s, h + 2.6 * s), (o - 3.6 * s, h + 3.2 * s)]
        for j, ((oa, za), (ob, zb)) in enumerate(zip(perfil, perfil[1:])):
            r.append(cara([pt(F, oa, t - .022, za), pt(F, oa, t + .022, za), pt(F, ob, t + .022, zb),
                           pt(F, ob, t - .022, zb)], hx(('d8d4cc', 'e8e5de', 'f4f2ec')[j]), i / 44, dos=1,
                          cerca=1.3 + j))
    return r


def _cinta(c):
    """La cinta de embargo, amarilla y negra, a media altura."""
    if c['n'] == 1:
        return []
    return _banda(c, 3.7, (.48, 0), (.64, .5), lambda i, m: hx('ffd400') if i % 2 else hx('151515'), cerca=4.5)


def _sello(c):
    """El sello rojo de EMBARGADO, plantado a un lado del frente."""
    if c['n'] < 2:
        return []
    s = _k(c, (0, .55, .75, .95, 1))
    x, y, w, h = c['F'][0] + c['o'] - 4, -(c['F'][1] + c['o'] - 3), 7.5 * s, 12 * s
    rect = lambda m, col, ce: poligono([(x - w + m, y, 1 + m), (x + w - m, y, 1 + m), (x + w - m, y, 1 + h - m),
                                        (x - w + m, y, 1 + h - m)], col, cerca=ce)
    alto = (2 * w - 2.4 * s) / (sum(c['ancho'](ch) for ch in 'EMBARGADO') * 1.32)
    return ([rect(0, 'd4141c', 6), rect(.9 * s, 'ffffff', 6.2), rect(1.5 * s, 'd4141c', 6.4)] +
            palabra('EMBARGADO', x, y - .1, 1 + h / 2 - alto / 2, alto, c['ancho'], cerca=13))


# ─── El Palacio Ventilado
def _deco(c):
    """Franjas verticales art déco y cornisa escalonada."""
    r = []
    for t, x, y, h in anillo_de(c, 40, .5):
        o = c['borde'](t) + .45
        r.append(cara([pt(c['F'], o, t - .025, 0), pt(c['F'], o, t + .025, 0), pt(c['F'], o, t + .025, h + 1.4),
                       pt(c['F'], o, t - .025, h + 1.4)], hx('b5793f'), .5, dos=1, cerca=1.2))
    r += _banda(c, .8, (1, 0), (1, .8), hx('fff6da'), cerca=2)
    return r


def _torre_reloj(c):
    """Torre escalonada de tres cuerpos con reloj, a la izquierda del frente."""
    s = _k(c, (0, .5, .7, .9, 1))
    if not s:
        return []
    x, y = -(c['F'][0] + c['o'] - 4), -(c['F'][1] + c['o'] - 4)
    r, z = [], 0
    for w, h, col in ((9, 13, 'f1e3b8'), (7, 9, 'f7ecca'), (5, 6, 'f1e3b8')):
        r += con_cerca(caja(x, y, w * s, w * s, z, h * s, hx(col), te=hx('b5793f')), 5 + z / 20)
        z += h * s
    r += con_cerca(caja(x, y, 1.2 * s, 1.2 * s, z, 4 * s, hx('b5793f')), 7)
    yf, zr = y - 3.6 * s, 17.5 * s
    r += [_disco(x, yf, zr, 2.9 * s, 2.9 * s, 'b5793f', 7.5), _disco(x, yf - .1, zr, 2.3 * s, 2.3 * s, 'ffffff', 8)]
    r += [linea((x, yf - .2, zr), (x, yf - .2, zr + 1.8 * s), col=(20, 20, 20), cerca=9),
          linea((x, yf - .2, zr), (x + 1.4 * s, yf - .2, zr), col=(20, 20, 20), cerca=9)]
    for dx in (-2.6, 0, 2.6):
        r.append(poligono([(x + (dx + a) * s, y - 4.6 * s, b * s) for a, b in ((-.6, 2), (.6, 2), (.6, 11), (-.6, 11))],
                          'b5793f', cerca=7))
    return r


def _aerostato(c):
    """El globo rojo y blanco sobre la esquina de atrás."""
    s = _k(c, (0, .45, .65, .9, 1))
    if not s:
        return []
    x, y = c['F'][0] + c['o'] - 7, c['F'][1] + c['o'] - 8
    z, R = c['H'](PI / 4) + 13 * s, 7 * s
    r = _bola(x, y, z, R, ('e0252b', 'ffffff'), cerca=10)
    r += con_cerca(caja(x, y, 3 * s, 3 * s, z - R - 4.5 * s, 2.4 * s, hx('9a6a3a')), 11)
    for dx in (-1.4, 1.4):
        r.append(linea((x + dx * s, y - 1.4 * s, z - R - 2.1 * s), (x + dx * 2.6 * s, y - 3 * s, z - R * .6),
                       col=hx('4a3320'), cerca=11))
    return r


# ─── Monumental de la U
def _palcos(c):
    """El anillo de edificios de palcos sobre la última fila, partido en las esquinas."""
    alto = _k(c, (2.5, 4, 5.5, 8.5, 9.5))
    lado = lambda t: c['H'](t) > 0 and abs(abs(math.cos(t)) - .74) > .13
    r = []
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        if not lado(m):
            continue
        h, o, F = c['H'](m), c['borde'](m), c['F']
        a = alto * (.35 if math.sin(m) < -.55 else 1)
        for d, col, ce in ((-2.2, 'e9dcb8', 3), (.6, 'f6ecd0', 3.4)):
            q = [pt(F, o + d, t, h), pt(F, o + d, u, h), pt(F, o + d, u, h + a), pt(F, o + d, t, h + a)]
            r.append(cara(q, hx(col), i / N, dos=1, cerca=ce, v=(2, max(1, int(a // 2)))))
        r.append(cara([pt(F, o - 2.6, t, h + a), pt(F, o - 2.6, u, h + a), pt(F, o + 1, u, h + a),
                       pt(F, o + 1, t, h + a)], hx('a8553a'), i / N, dos=1, cerca=3.6))
        for v, w in ((t, m - (u - t)), (u, m + (u - t))):
            if not lado(w):
                r.append(cara([pt(F, o - 2.2, v, h), pt(F, o + .6, v, h), pt(F, o + .6, v, h + a),
                               pt(F, o - 2.2, v, h + a)], hx('cdbb90'), i / N, dos=1, cerca=3.5))
    return r


def _cerros(c):
    """Cerros pelados color arena detrás."""
    s = _k(c, (.45, .6, .8, 1, 1))
    y = c['F'][1] + c['o'] + 2
    return [_loma(x * min(1, .5 + s / 2), y + dy, w * s, h * s, col, -8 + ce, 1.6)
            for x, dy, w, h, col, ce in ((-22, 3, 42, 33, 'c9a46c', 0), (20, 4, 46, 36, 'bd955f', 0),
                                         (0, 2, 44, 24, 'ddc08c', 1))]


# ─── Palmaseca Casi Lleno
def _bloques(c):
    """Dos bloques largos de palcos blancos en los laterales."""
    alto = _k(c, (0, 3, 4, 5.5, 6))
    if not alto:
        return []
    r = []
    for s in (-1, 1):
        x = s * (c['F'][0] + c['o'] - 2.5)
        r += con_cerca(caja(x, 0, 5, 26, 0, c['H'](0) + alto, hx('f6f6f2'), te=hx('ffffff'), v=(8, 3)), 2.5)
        r += con_cerca(caja(x, 0, 6, 27, c['H'](0) + alto, .8, hx('c9d0d6'), te=hx('eef1f4')), 3)
    return r


def _cana(c):
    """Matas de caña de azúcar por atrás y los lados."""
    r, F = [], c['F']
    n = _k(c, (14, 22, 28, 34, 40))
    for i in range(n):
        t = -.45 + (PI + .9) * i / (n - 1)
        x, y, _ = pt(F, c['o'] + 3 + (i % 2) * 1.2, t, 0)
        for k in range(4):
            dx, dy = (k - 1.5) * .7, ((k * 7) % 3 - 1) * .5
            h = _k(c, (4, 5, 6.5, 7.5, 8)) + (i + k) % 3
            r.append(linea((x + dx, y + dy, 0), (x + dx * 1.4, y + dy, h), col=hx('a7b83c'), cerca=1.2))
            r.append(poligono([(x + dx * 1.4, y + dy, h - 1), (x + dx * 1.4 + (2.4 if k % 2 else -2.4), y + dy, h - .2),
                               (x + dx * 1.4 + (1.1 if k % 2 else -1.1), y + dy, h + 1.4)], '3c9a3f' if k % 2 else '5cb548', cerca=1.3))
    return r


def _vaso(c):
    """El vaso de vidrio casi lleno de agua, con pitillo."""
    s = _k(c, (.35, .5, .65, .9, 1))
    x, y = c['F'][0] + c['o'] - 4.5, c['F'][1] + c['o'] - 5
    R = lambda z: (4.6 + 2.2 * z / 34) * s
    r = []
    for i in range(14):
        a, b = 2 * PI * i / 14, 2 * PI * (i + 1) / 14
        for z0, z1, col, ce in ((0, 1.5, 'bfe6f5', 8), (1.5, 27, '2c95e0' if i % 7 else '8fd0ff', 8.2),
                                (27, 34, 'e4f8ff', 8.4)):
            q = [(x + R(z) * math.cos(w), y + R(z) * math.sin(w), z * s) for w, z in
                 ((a, z0), (b, z0), (b, z1), (a, z1))]
            r.append(cara(q, hx(col), .6, cerca=ce))
    aro = [(x + R(34) * math.cos(2 * PI * i / 14), y + R(34) * math.sin(2 * PI * i / 14), 34 * s) for i in range(14)]
    r.append(cara([(p[0], p[1], 27 * s) for p in aro], hx('6cc0f5'), .6, dos=1, cerca=8.5))
    r += [linea(aro[i - 1], aro[i], col=hx('ffffff'), cerca=11) for i in range(14)]
    for dx in (0, .5, 1):
        r.append(linea((x + (dx - 1) * s, y, 27 * s), (x + (dx + 3.5) * s, y, 36 * s), col=hx('e0252b'), cerca=12))
    return r


# ─── Palogrande Friolento
def _nevado_(c):
    """El nevado de punta blanca, con su humito."""
    s = _k(c, (.4, .55, .75, .95, 1))
    y = c['F'][1] + c['o'] + 2
    W, H = 70 * s, 34 * s
    r = [_loma(0, y, W, H, '6c7f99', -8, 1.25), _loma(-20 * s, y - 1, 30 * s, H * .6, '8696ad', -7, 1.3)]
    falda = lambda u: H * (1 - abs(u) ** 1.25)
    nieve = [(W / 2 * u, y - .3, falda(u)) for u in (-.44, -.3, -.15, 0, .15, .3, .44)]
    nieve += [(W / 2 * u, y - .3, falda(.44) + dz * s) for u, dz in ((.3, -2), (.17, 3), (.03, -3), (-.12, 2.5), (-.28, -2.5))]
    r.append(poligono(nieve, 'ffffff', cerca=-6))
    for dx, dz, R in ((2, 33.5, 1.5), (5, 34.2, 2), (9, 33.8, 2.4)):
        r.append(_disco(dx * s, y - .5, dz * s, R * s * 1.3, R * s, 'e4e6ea', -5))
    return r


def _bufanda(c):
    """La bufanda a rayas enrollada en la fachada, con nudo, punta colgando y flecos."""
    a, b = c['cl']['c'][0], c['cl']['b']
    col = lambda i, m: a if i % 4 < 2 else b
    s = .4 if c['n'] == 1 else 1
    r = _banda(c, .6, (.5, 0), (.58, 0), col, fuera2=3 * s, cerca=2.3)
    r += _banda(c, 3 * s, (.58, 0), (.86, .2), col, cerca=2.5)
    r += _banda(c, 3 * s, (.86, .2), (.96, .4), col, fuera2=.6, cerca=2.7)
    if c['n'] == 1:
        return r
    t = -.75
    x, y, _ = pt(c['F'], c['borde'](t) + 3.6, t, 0)
    h = c['H'](t)
    punto = lambda dx, k, d=0: (x + dx + k * .5, y - 1 - d, h * (.82 - .14 * k))
    for k in range(5):
        r.append(poligono([punto(-3.6, k + 1), punto(3.6, k + 1), punto(3.6, k), punto(-3.6, k)],
                          a if k % 2 == 0 else b, cerca=8))
    for k in range(8):
        for d in (0, .25):
            px, py, pz = punto(-3.2 + k * .9 + d, 5)
            r.append(linea((px, py, pz), (px, py, pz - 2), col=a if k % 2 else b, cerca=9))
    r.append(_disco(x - .2, y - 1.4, h * .8, 4, h * .17, a, 10))
    r.append(_disco(x - .2, y - 1.5, h * .8, 1.4, h * .17, b, 10.5))
    return r


def _nieve(c):
    """Nieve en el borde de arriba."""
    return _banda(c, -1.8, (1, 1.1), (1, .5), BLANCO, fuera2=.9, dos=1, cerca=3) + \
        _banda(c, .9, (1, -.7), (1, .5), hx('e6f4ff'), cerca=3.1)


# ─── Domo Cada Quien
def _aspas(c):
    """Ocho aspas de techo que giran como obturador y dejan un octágono."""
    n, F = c['n'], c['F']
    if n < 3:
        return []
    cl = c['cl']['c'][0]
    z = c['H'](0) + 1.8
    o = c['o'] + .8
    ang = lambda k: 2 * PI * (k + .5) / 8
    if n == 3:
        hueco = lambda k: pt(F, o - 5, ang(k) + .5, z + 1.5)
    else:
        rx, ry = (20, 14) if n == 4 else (12, 8.5)
        hueco = lambda k: (rx * math.cos(ang(k) + .95), ry * math.sin(ang(k) + .95), z + 4)
    r = []
    for k in range(8):
        arco = [pt(F, o, ang(k) + (ang(1) - ang(0)) * j / 4, z) for j in range(5)]
        dentro, sig = hueco(k), hueco(k + 1)
        col = hx('f7f7f5') if k % 2 else hx('c4c9d1')
        r.append(cara(arco + [sig, dentro], col, k / 8, dos=1, cerca=4))
        r.append(linea(arco[0], dentro, col=cl, cerca=5))
        r.append(linea((arco[0][0], arco[0][1], z + .35), (dentro[0], dentro[1], dentro[2] + .35), col=cl, cerca=5))
        r.append(linea(dentro, sig, col=cl, cerca=5))
    return r


def _facetas(c):
    """Vidrio facetado y anillo de pantalla debajo del techo."""
    r = []
    tonos = [hx(v) for v in ('5f97c4', '8fc3e6', '3f6f9e', 'b4dcf2')]
    for t, x, y, h in anillo_de(c, 36, 0):
        d, o = PI / 36, c['borde'](t) + .5
        a, b = pt(c['F'], o, t - d, 0), pt(c['F'], o, t + d, 0)
        e, g = pt(c['F'], o, t + d, h * .82), pt(c['F'], o, t - d, h * .82)
        m = pt(c['F'], o + .9, t, h * .42)
        for k, q in enumerate(([a, b, m], [b, e, m], [e, g, m], [g, a, m])):
            r.append(cara(q, tonos[(k + int(t * 36 / PI / 2)) % 4 if k % 2 else k], .5, dos=1, cerca=1.2))
    r += _banda(c, .9, (.83, 0), (1, .7), lambda i, m: c['cl']['c'][0] if i % 6 < 3 else hx('15192b'), cerca=2)
    return r


# ─── Soldado Extintor
def _columnata(c):
    """Columnas blancas con dintel y un pórtico con frontón en cada lateral."""
    s = .5 if c['n'] == 1 else 1
    r = []
    for t, x, y, h in anillo_de(c, 24 if c['n'] > 1 else 20, 4.6 * s):
        r += con_cerca(caja(x, y, 1.3 * s, 1.3 * s, 0, h * .55, hx('fbf9f2')), 3)
    r += _banda(c, 5.2 * s, (.53, 0), (.62, .2), hx('ffffff'), cerca=3.2)
    if c['n'] > 1:
        h = c['H'](0)
        for sx in (-1, 1):
            x = sx * (c['F'][0] + c['o'] + 7.5)
            for y in (-8, -3, 3, 8):
                r += con_cerca(caja(x, y, 1.4, 1.4, 0, h * .62, hx('fbf9f2')), 8)
            r += con_cerca(caja(x - sx * 1, 0, 3.6, 19, h * .62, 1.4, hx('ffffff')), 8.5)
            z = h * .62 + 1.4
            r.append(poligono([(x, -10, z), (x, 10, z), (x, 0, z + 7)], 'ffffff', cerca=9))
            r.append(poligono([(x + sx * .1, -6.5, z + 1), (x + sx * .1, 6.5, z + 1), (x + sx * .1, 0, z + 5.3)],
                              'd5c49c', cerca=9.2))
    return r


def _plato(c):
    """El cuenco plateado que aterrizó encima, con luces en el borde."""
    if c['n'] == 1:
        return _banda(c, 1.6, (.62, 0), (1, 1.4), hx('c3ced9'), fuera2=3, cerca=2.6)
    panza = lambda i, m: hx('6f8398') if i % 2 else hx('8b9fb4')
    vid = lambda i, m: hx('ffffff') if i % 6 == 0 else hx('cfdbe6') if i % 2 else hx('b7c6d6')
    r = _banda(c, 1, (.62, .2), (.8, 0), panza, fuera2=5, cerca=2.2)
    r += _banda(c, 5, (.8, 0), (1, 3), vid, fuera2=2, cerca=2.8, dos=1)
    r += _banda(c, 0, (1, 1), (1, 3), hx('98a4b1'), fuera2=2, cerca=2.7, dos=1)
    for t, x, y, h in anillo_de(c, 24, 5.4):
        r.append(_disco(x, y, h * .875, .65, .65, 'ffe14a', 5, lados=8))
    return r


def _extintor(c):
    """El extintor rojo gigante con su manguera negra."""
    s = _k(c, (0, .5, .7, .9, 1))
    if not s:
        return []
    x, y = c['F'][0] + c['o'] + 2, -(c['F'][1] + c['o'] - 2)
    r = con_cerca(cilindro(x, y, 4.2 * s, 17 * s, hx('dd1b22'), hx('f04a4f'), lados=12, cuello=1), 6)
    r += globo(x, y, 17 * s, 4.1 * s, ('dd1b22', 'e8343a'), gajos=8, pisos=4, cerca=6.3)
    r += con_cerca(caja(x, y, 2.4 * s, 2.4 * s, 20.6 * s, 2.6 * s, hx('2b2b2f')), 7)
    r += con_cerca(caja(x + 1 * s, y, 6 * s, 1.4 * s, 23.2 * s, 1.3 * s, hx('2b2b2f')), 7.2)
    r.append(poligono([(x + dx * s, y - 4.4 * s, z * s) for dx, z in ((-2.4, 6), (2.4, 6), (2.4, 12), (-2.4, 12))],
                      'ffffff', cerca=8))
    tubo = [(x - 1, 22), (x - 4.5, 23.5), (x - 6.8, 19), (x - 6.4, 11), (x - 5.6, 7)]
    for (xa, za), (xb, zb) in zip(tubo, tubo[1:]):
        xa, xb = x + (xa - x) * s, x + (xb - x) * s
        for d in (0, .35, .7):
            r.append(linea((xa + d, y - 3, za * s), (xb + d, y - 3, zb * s), col=(20, 20, 22), cerca=9))
    r.append(poligono([(x - 6.6 * s, y - 3, 7.6 * s), (x - 4 * s, y - 3, 3.6 * s), (x - 7.4 * s, y - 3, 3.6 * s)],
                      '1c1c20', cerca=9))
    return r


# ─── La Nevera del BC
def _mastiles(c):
    """Veinticuatro mástiles blancos inclinados hacia afuera, con cables."""
    F, r = c['F'], []
    s = _k(c, (.4, .55, .7, .9, 1))
    for i in range(24):
        t = 2 * PI * (i + .5) / 24
        h, o = c['H'](t), c['borde'](t)
        if not h:
            continue
        pie, pico = (o + .6, h), (o + 5 * s, h + 12 * s)
        r.append(cara([pt(F, pie[0], t - .022, pie[1]), pt(F, pie[0], t + .022, pie[1]),
                       pt(F, pico[0], t + .008, pico[1]), pt(F, pico[0], t - .008, pico[1])], BLANCO, i / 24, dos=1,
                      cerca=6))
        r.append(linea(pt(F, o + .8, t, 0), pt(F, o + .8, t, h), col=hx('ffffff'), cerca=1.5))
        if c['n'] > 3:
            r.append(linea(pt(F, *(pico[0], t, pico[1])), pt(F, 3, t, h + 4), col=hx('59636e'), cerca=5))
    return r


def _cojines(c):
    """Techo de cojines blancos y celestes."""
    F, n, r = c['F'], c['n'], []
    if n < 3:
        return r
    dentro = _k(c, (0, 0, 6.5, 4.5, 3))
    for i in range(36):
        t, m, u = [2 * PI * (i + k / 2) / 36 for k in range(3)]
        h, o = c['H'](m), c['borde'](m) + .8
        for a, b, za, zb in ((t, m, 0, 1.3), (m, u, 1.3, 0)):
            col = hx('ffffff') if i % 2 else hx('a9ddf5')
            r.append(cara([pt(F, dentro, a, h + 3 + za), pt(F, dentro, b, h + 3 + zb), pt(F, o, b, h + .8 + zb),
                           pt(F, o, a, h + .8 + za)], col, i / 36, dos=1, cerca=3))
    return r


def _carambanos(c):
    """Carámbanos colgando de todo el borde."""
    F, r = c['F'], []
    s = .6 if c['n'] == 1 else 1
    for i in range(64):
        t = 2 * PI * (i + .5) / 64
        h = c['H'](t)
        if h:
            o, z = c['borde'](t) + 1, h + .9
            r.append(cara([pt(F, o, t - .045, z), pt(F, o, t + .045, z), pt(F, o, t, z - (2.2, 4.2, 3)[i % 3] * s)],
                          hx('8fd8ff'), i / 64, dos=1, cerca=3.5))
    return r + _banda(c, 1, (1, .5), (1, 1.3), hx('d8f3ff'), cerca=3.4)


def _pinguino(c):
    """El pingüino grande, atrás a la izquierda."""
    s = _k(c, (.4, .55, .7, .9, 1))
    x, y = -(c['F'][0] + c['o'] - 3), c['F'][1] + c['o'] - 12
    z = lambda v: v * s
    ov = lambda dx, dz, rx, rz, col, ce, dy=0: _disco(x + dx * s, y - dy, z(dz), rx * s, rz * s, col, ce, lados=16)
    r = [ov(0, 14, 8, 14, '15181f', 9), ov(0, 27, 6, 6.5, '15181f', 9.2), ov(0, 13, 5.6, 11, 'ffffff', 12, 1),
         ov(-2.3, 28.5, 1.7, 1.9, 'ffffff', 12.5, 1.2), ov(2.3, 28.5, 1.7, 1.9, 'ffffff', 12.5, 1.2),
         ov(-2, 28.3, .7, .8, '000000', 13, 1.4), ov(2, 28.3, .7, .8, '000000', 13, 1.4),
         ov(-3.6, 1, 3.6, 1.3, 'ff9d1e', 13.5, 1.4), ov(3.6, 1, 3.6, 1.3, 'ff9d1e', 13.5, 1.4)]
    r.append(poligono([(x - 2.4 * s, y - .5, z(26.5)), (x + 2.4 * s, y - .5, z(26.5)), (x, y - .5, z(23.4))],
                      'ff9d1e', cerca=13.5))
    for d in (-1, 1):
        r.append(poligono([(x + d * 6.8 * s, y, z(21)), (x + d * 11 * s, y, z(9)), (x + d * 7.4 * s, y, z(12))],
                          '15181f', cerca=9.1))
    for q in r:
        q['cerca'] += 14
    return r


# ─── La Perla Regada
def _celosia(c):
    """Celosía árabe de triángulos blancos y verdes."""
    F, r = c['F'], []
    for i in range(44):
        t, m, u = [2 * PI * (i + k / 2) / 44 for k in range(3)]
        h = c['H'](m)
        if not h:
            continue
        o = c['borde'](m) + .5
        for k in range(3):
            z0, z1 = h * k / 3, h * (k + 1) / 3
            verde = hx('13834a') if k % 2 == 0 else hx('35b06c')
            for q, col in (([(t, z0), (u, z0), (m, z1)], verde), ([(t, z0), (m, z1), (t, z1)], BLANCO),
                           ([(m, z1), (u, z0), (u, z1)], BLANCO)):
                r.append(cara([pt(F, o, a, z) for a, z in q], col, i / 44, dos=1, cerca=1.3))
    return r + _banda(c, .8, (1, 0), (1, 1), hx('d9b65a'), cerca=2)


def _concha(c):
    """La concha de ostra abierta en abanico detrás de la tribuna."""
    s = _k(c, (.4, .55, .72, .92, 1))
    y, z = c['F'][1] + c['o'] + 1.5, c['H'](PI / 2)
    borde = lambda a, k: (k * 25 * s * math.cos(a), y + 3.5 * k * math.sin(a), z + k * 19 * s * math.sin(a))
    r, K = [], 11
    for i in range(K):
        a, b = .06 + (PI - .12) * i / K, .06 + (PI - .12) * (i + 1) / K
        m = (a + b) / 2
        col = ('f6e9f2', 'e2d3ee', 'fdf3e6', 'd6e6f4')[i % 4]
        r.append(poligono([(0, y, z), borde(a, .93), borde(m, 1.04), borde(b, .93)], col, cerca=1))
        r.append(linea((0, y - .2, z), borde(m, 1.0), col=hx('b795b8'), cerca=1.5))
        r.append(linea((0, y - .2, z), borde(a, .93), col=hx('b795b8'), cerca=1.5))
    r.append(poligono([(-7 * s, y - .5, z - 1), (7 * s, y - .5, z - 1), (4 * s, y - .5, z + 4 * s),
                       (-4 * s, y - .5, z + 4 * s)], 'c9a9c9', cerca=1.8))
    return r


def _perla(x, y, z, R, cerca):
    """Una perla lisa: disco nacarado con sombra y brillo."""
    Z = R * 1.45
    return [_disco(x, y, z * 1.4, R, Z, 'd9c9de', cerca, lados=18),
            _disco(x - R * .1, y - .1, z * 1.4 + Z * .1, R * .84, Z * .84, 'fbf4f8', cerca + .2, lados=18),
            _disco(x - R * .38, y - .2, z * 1.4 + Z * .42, R * .24, Z * .2, 'ffffff', cerca + .4, lados=8)]


def _perlas(c):
    """Una perla enorme a la derecha y otras regadas por el frente."""
    s = _k(c, (.4, .55, .7, .9, 1))
    r = _perla(c['F'][0] + c['o'] + 1.5, -12, 7.5 * s, 7.2 * s, 7)
    yf = -(c['F'][1] + c['o'] + 3)
    for px, dy, R in ((-33, 7, 2.4), (-24, -1, 1.9), (-13, -2, 1.5), (9, -2.5, 2.1), (19, -1.5, 1.4),
                      (28, 0, 2.6), (37, 9, 1.7))[:_k(c, (0, 3, 5, 7, 7))]:
        r += _perla(px * (.7 + .3 * s), yf + dy if c['n'] > 3 else -19 - dy / 2, R * s, R * s, 8)
    return r


# ─── La Línea Sin Terminar
def _muro(c):
    """El muro de espejo: media línea terminada, media en andamio con grúa."""
    s = _k(c, (.45, .6, .75, .95, 1))
    y = c['F'][1] + c['o'] + 3
    L, H, r = 42 * s, 26 * s, []
    nx, nz = 7, 6
    for i in range(nx):
        for j in range(nz):
            a, b = -L + L * i / nx, -L + L * (i + 1) / nx
            z0, z1 = H * j / nz, H * (j + 1) / nz
            brillo = (i * 2 + j) % 7
            col = 'f0fbff' if brillo == 0 else 'b9e4fa' if brillo == 1 else ('6db8ea', '82c6ef')[(i + j) % 2]
            r.append(poligono([(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], col, cerca=-6))
    r.append(poligono([(-L, y, H), (0, y, H), (0, y + 2, H), (-L, y + 2, H)], 'e4f5ff', cerca=-5))
    gris, nx = hx('5b6068'), 6
    for i in range(nx + 1):
        x = L * i / nx
        r.append(linea((x, y, 0), (x, y, H * (1 - .08 * (i % 3))), col=gris, cerca=-5))
    for j in range(1, 6):
        z = H * j / 5.5
        r.append(linea((0, y, z), (L, y, z), col=gris, cerca=-5))
        for i in range(nx):
            if (i + j) % 2:
                r.append(linea((L * i / nx, y, z), (L * (i + 1) / nx, y, z - H / 5.5), col=gris, cerca=-5))
    am, x = hx('ffc61a'), L * .62
    for d in (-.7, .7):
        r.append(linea((x + d, y - 1, 0), (x + d, y - 1, H + 8 * s), col=am, cerca=-3))
    for k in range(9):
        z = (H + 8 * s) * k / 9
        r.append(linea((x - .7, y - 1, z), (x + .7, y - 1, z + (H + 8 * s) / 9), col=am, cerca=-3))
    z = H + 8 * s
    r += con_cerca(caja(x - 7 * s, y - 1, 25 * s, .9, z, 1.3 * s, am), -2)
    r += con_cerca(caja(x + 7 * s, y - 1, 3 * s, 2, z - 1.5 * s, 2.5 * s, hx('6b7079')), -1.8)
    r += con_cerca(caja(x + 1.2, y - 1, 2 * s, 2, z - 2.4 * s, 2.4 * s, am, v=(1, 1)), -1.8)
    r.append(linea((x - 17 * s, y - 1, z), (x - 17 * s, y - 1, z - 6 * s), col=gris, cerca=-1))
    r += con_cerca(caja(x - 17 * s, y - 1, 3 * s, 1.5, z - 8 * s, 2 * s, hx('9fd4f2')), -1)
    return r


def _dunas(c):
    """Dunas de arena a los lados."""
    s = _k(c, (.45, .6, .8, 1, 1))
    x = c['F'][0] + c['o']
    r = []
    for sx in (-1, 1):
        for dx, y, w, h, col in ((2, 20, 17, 16, 'd9ac63'), (6, 9, 16, 13, 'efca80'), (4, -4, 15, 10, 'e3b96f'),
                                 (7, -15, 13, 8, 'f6d995')):
            xx = sx * min(x + dx, 43 - w / 2)
            r.append(_loma(xx, y, w, h * s, col, 1 - y / 30, 1.7))
            r.append(poligono([(xx, y - .2, h * s), (xx + w * .46, y - .2, 0), (xx + w * .05, y - .2, 0),
                               (xx + w * .12, y - .2, h * s * .5)], 'c4964f', cerca=1.2 - y / 30))
    return r


def _neon(c):
    """Luces de neón cian y magenta en el borde."""
    r = _banda(c, .5, (1, .2), (1, 1.2), hx('00f0ff'), dos=1, cerca=3)
    r += _banda(c, .9, (.55, 0), (.55, 1), hx('ff2bd0'), cerca=2)
    r += _banda(c, -.6, (1, 1.2), (1, 1.6), hx('ff2bd0'), fuera2=.5, dos=1, cerca=3.2)
    return r


CLUBES = {
    'Cruzeiro Endeudado': 'costillas', 'Huracán Brisa': 'globo', 'Universitario de la U': 'palcos',
    'Deportivo Casi': 'vaso', 'Once Faldas': 'nevado', 'Atlanta Desunida': 'molinete',
    'Chicago en Llamas': 'platillo', 'Vancouver Bajo Cero': 'hielo', 'Al-Alhelí': 'perla', 'Neón': 'linea',
}
FIG = {
    'costillas': (24, 18, 2.2), 'globo': (23.5, 18, 4), 'palcos': (23.5, 18.5, 2.6), 'vaso': (23, 17.5, 4),
    'nevado': (23.5, 18, 3), 'molinete': (23.5, 18.5, 3), 'platillo': (23, 17.5, 3.6), 'hielo': (23.5, 18, 2.4),
    'perla': (23, 18, 3), 'linea': (24, 17.5, 5),
}
_AB = (('a', 'b', 6), ('b', 'a', 6))


def _fila(muro, x, **k):
    d = dict(pisos=P._MEDIO, asientos=_AB, muro=muro, x=x)
    d.update(k)
    return d


CUENCOS = {
    'costillas': _fila('#8d8a85', [_costillas, _cinta, _sello], saliente=3.8, cerca_letras=7, letras=(.06, .45), ancho_letras=17.5),
    'globo': _fila('#efe0b4', [_deco, _torre_reloj, _aerostato], v=(2, 2), saliente=1.3, cerca_letras=5),
    'palcos': _fila('#a9523a', [_palcos, _cerros], v=(2, 2)),
    'vaso': _fila('#c9cdd2', [_bloques, _cana, _vaso], v=(2, 2)),
    'nevado': _fila('#7d8794', [_nevado_, _bufanda, _nieve], v=(2, 2), saliente=3.4, cerca_letras=7,
                    letras=(.03, .56), ancho_letras=18),
    'molinete': _fila('#3f6f9e', [_facetas, _aspas], saliente=1.8, cerca_letras=6, letras=(.2, .74)),
    'platillo': _fila('#8c8578', [_columnata, _plato, _extintor], saliente=6.0, cerca_letras=7,
                      letras=(.7, 1.04)),
    'hielo': _fila('#5d86a8', [_mastiles, _cojines, _carambanos, _pinguino], v=(3, 2), saliente=1.6,
                   cerca_letras=6, letras=(.18, .66)),
    'perla': _fila('#f4f1e8', [_celosia, _concha, _perlas], saliente=1.4, cerca_letras=5, letras=(.2, .68)),
    'linea': dict(pisos=((0, 4.5, .6, 4.2), (4.8, 9, 5.2, 9)), asientos=_AB, muro='#232844', v=(3, 1),
                  x=[_muro, _dunas, _neon], saliente=1.5, cerca_letras=5),
}
TITULOS = {
    'costillas': 'Mineirao Embargado: puro hueso de concreto y un sello que nadie despega',
    'globo': 'El Palacio Ventilado: art déco, reloj puntual y un globo que se escapa',
    'palcos': 'Monumental de la U: más palcos que hinchas, con cerro de vista',
    'vaso': 'Palmaseca Casi Lleno: caña, palcos y un vaso que nunca rebosa',
    'nevado': 'Palogrande Friolento: el nevado fuma y el estadio va con bufanda',
    'molinete': 'Domo Cada Quien: ocho aspas que jamás se ponen de acuerdo',
    'platillo': 'Soldado Extintor: un platillo sobre columnas griegas, por si arde',
    'hielo': 'La Nevera del BC: carámbanos, cojines y un pingüino de abonado',
    'perla': 'La Perla Regada: celosía, ostra abierta y perlas por el piso',
    'linea': 'La Línea Sin Terminar: medio espejo, medio andamio, todo desierto',
}
NIVELES = {
    'costillas': ['Potrero con orden judicial', 'Primeras costillas', 'Óvalo a medio pagar',
                  'Coloso con cinta amarilla', 'Mineirao embargado de gala'],
    'globo': ['Tablón con brisa', 'Torrecita con reloj', 'Salón ventilado', 'Palacio art déco',
              'El Palacio Ventilado'],
    'palcos': ['Grada frente al cerro', 'Palquitos de estreno', 'Olla con balcones', 'Torre de palcos en ronda',
               'Monumental de los palcos'],
    'vaso': ['Cañaduzal con grada', 'Vasito servido', 'Olla entre cañas', 'Palmaseca con palcos',
             'Casi lleno de verdad'],
    'nevado': ['Tribuna con ruana', 'Primer gorro de lana', 'Olla abrigada', 'Palogrande emponchado',
               'Friolento de postal'],
    'molinete': ['Grada sin techo ni acuerdo', 'Vidrios en obra', 'Aspas asomadas', 'Domo medio abierto',
                 'Domo Cada Quien'],
    'platillo': ['Cuatro columnas y un balde', 'Pórtico con extintor', 'Platillo en aproximación',
                 'Nave aterrizada', 'Soldado Extintor de gala'],
    'hielo': ['Banca escarchada', 'Primeros carámbanos', 'Cojines inflados', 'Corona de mástiles',
              'La Nevera a tope'],
    'perla': ['Ostra cerrada', 'Celosía de estreno', 'Concha entreabierta', 'Joyero verde y blanco',
              'La Perla Regada'],
    'linea': ['Un pedacito de espejo', 'Línea en promesa', 'Muro con grúa', 'Espejo del desierto',
              'La Línea (todavía sin terminar)'],
}
