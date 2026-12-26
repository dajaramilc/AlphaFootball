# -*- coding: utf-8 -*-
"""ALPHA FOOTBALL — Seis estadios de Ecuador y Uruguay (tanda d)."""
import math

from alpha_football.ui import estadio_piezas as P
from alpha_football.ui.estadio_piezas import BLANCO, N, PI, caja, cara, hx, linea, pt
from alpha_football.ui.estadio_piezas_mas import anillo_de, con_cerca, globo, montana, palabra, poligono


def _nv(c, valores):
    return valores[c['n'] - 1]


def _k(c):
    """Tamaño de los adornos según el nivel."""
    return _nv(c, [.4, .55, .72, .9, 1.0])


def _torno(x, y, perfil, col, lados=14, cerca=4, tapa=None):
    """Sólido de revolución: perfil [(radio, altura)]; `col` es un color o uno por tramo."""
    r = []
    for j, ((ra, za), (rb, zb)) in enumerate(zip(perfil, perfil[1:])):
        tono = col[j % len(col)] if isinstance(col, (list, tuple)) else col
        for i in range(lados):
            a, b = 2 * PI * i / lados, 2 * PI * (i + 1) / lados
            r.append(cara([(x + ra * math.cos(a), y + ra * math.sin(a), za), (x + ra * math.cos(b), y + ra * math.sin(b), za),
                           (x + rb * math.cos(b), y + rb * math.sin(b), zb), (x + rb * math.cos(a), y + rb * math.sin(a), zb)],
                          hx(tono), i / lados, cerca=cerca))
    if tapa:
        rr, z = perfil[-1]
        r.append(cara([(x + rr * math.cos(2 * PI * i / lados), y + rr * math.sin(2 * PI * i / lados), z)
                       for i in range(lados)], hx(tapa), cerca=cerca + .2))
    return r


def _plano(x, y, z, k, puntos, col, cerca):
    """Figura parada de frente: puntos (u, v) a escala k."""
    return poligono([(x + u * k, y, z + v * k) for u, v in puntos], col, cerca=cerca)


def _cuadro(x0, x1, y, z0, z1, col, cerca):
    return poligono([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], col, cerca=cerca)


# ─── 1. galeon
def _suites(c):
    """Anillo alto de palcos con ventanas sobre los laterales."""
    if c['n'] < 3:
        return []
    F, H, o = c['F'], c['H'], c['borde']
    lado = lambda t: abs(math.sin(t)) < .72
    alto = _nv(c, [0, 0, 3, 4.2, 4.6])
    r = P._vuelta(F, lambda t: o(t) + .2, H, lambda t: H(t) + alto, hx('24344f'), hay=lado, dos=1, cerca=3.2)
    for a, b, col in ((.25, .75, 'bfe8ff'),):
        for i in range(N):
            t, u = 2 * PI * (i + .18) / N, 2 * PI * (i + .82) / N
            if lado(t):
                oo = o(t) + .35
                r.append(cara([pt(F, oo, t, H(t) + alto * a), pt(F, oo, u, H(u) + alto * b * 0 + alto * a),
                               pt(F, oo, u, H(u) + alto * b), pt(F, oo, t, H(t) + alto * b)], hx(col), i / N,
                              dos=1, cerca=3.4))
    r += P._vuelta(F, lambda t: o(t) - 1.4, lambda t: H(t) + alto, lambda t: H(t) + alto + .5, hx('ffd21f'),
                   o1=lambda t: o(t) + 1, hay=lado, dos=1, cerca=3.6)
    return r


def _camiseta(x, y, z, k, cerca):
    """Camiseta amarilla gigante con cuello y franja negros; z es el hombro."""
    forma = ((-2, 0), (-4.2, -.2), (-6.4, -3.4), (-4.4, -4.8), (-3.4, -3.6), (-3.4, -11), (3.4, -11), (3.4, -3.6),
             (4.4, -4.8), (6.4, -3.4), (4.2, -.2), (2, 0), (0, -1.7))
    return [_plano(x, y, z, k, forma, 'ffd900', cerca),
            _plano(x, y - .1, z, k, ((-2.2, 0), (0, -2.6), (2.2, 0), (0, -1.4)), '141414', cerca + .2),
            _plano(x, y - .1, z, k, ((-3.4, -5.4), (3.4, -5.4), (3.4, -7), (-3.4, -7)), '141414', cerca + .2),
            linea((x, y, z), (x, y, z + 1.8 * k), col=hx('444444'), cerca=cerca)]


def _puesto(c):
    """Puesto de camisetas piratas: toldo a rayas y dos camisetas enormes."""
    k = _k(c)
    x, y = 42 - 12 * k, 28.0
    w, h = 23 * k, 33 * k
    r = []
    for s in (-1, 1):
        r += caja(x + s * w / 2, y, .8, .8, 0, h, hx('8a5a33'))
    r = con_cerca(r, 4)
    r.append(linea((x - w / 2, y, h - 3 * k), (x + w / 2, y, h - 3 * k), col=hx('444444'), cerca=4.5))
    r.append(_cuadro(x - w / 2, x + w / 2, y + .3, h - 16.5 * k, h - 3 * k, '2b1b4a', 4.6))
    for s in (-1, 1):
        r += _camiseta(x + s * w * .24, y - .4, h - 4.5 * k, k, 5)
    for i in range(8):
        a, b = x - w * .58 + w * 1.16 * i / 8, x - w * .58 + w * 1.16 * (i + 1) / 8
        col = 'ffd900' if i % 2 == 0 else '181818'
        r.append(poligono([(a, y - 3, h - 1), (b, y - 3, h - 1), (b, y + 2, h + 4 * k), (a, y + 2, h + 4 * k)],
                          col, cerca=6))
        r.append(poligono([(a, y - 3, h - 1), (b, y - 3, h - 1), ((a + b) / 2, y - 3, h - 1 - 2.2 * k)], col, cerca=6.2))
    return r


def _etiqueta(c):
    """Etiqueta de cartón colgando que jura ser ORIGINAL."""
    k = _k(c)
    x, y, h = 14 * k - 42, 27.0, 34 * k
    r = con_cerca(caja(x - 10 * k, y + .6, .8, .8, 0, h, hx('6b4326')), 3)
    r.append(linea((x - 10 * k, y + .6, h), (x, y, h), col=hx('6b4326'), cerca=4))
    z = h - 12 * k
    r.append(linea((x, y, h), (x - 9 * k, y, z + 3.5 * k), col=hx('f4f4f4'), cerca=5))
    r.append(_plano(x, y, z, k, ((-12, 0), (-8, -5), (11, -5), (11, 5), (-8, 5)), 'd9a866', 6))
    r.append(_plano(x, y - .1, z, k, ((-9.8, -.9), (-8.9, 0), (-9.8, .9), (-10.7, 0)), '3a2a1a', 6.5))
    r += palabra('ORIGINAL', x + 1.4 * k, y - .3, z - 1.9 * k, 3.8 * k, c['ancho'], col=(196, 20, 28), cerca=7)
    return r


# ─── 2. casa_blanca
def _casa_blanca(c):
    """La Casa Blanca en el fondo: columnata, frontón, cúpula y bandera."""
    k = _nv(c, [.5, .68, .8, .93, 1.0])
    y = c['F'][1] + c['borde'](PI / 2) + 1.2
    y = min(y, 31)
    base = c['H'](PI / 2)
    w, z0, z1 = 30 * k, base + 1, base + 1 + 8 * k
    r = caja(0, y + 1.6, w, 3, 0, z0, hx('f4f2ec'))
    r += caja(0, y + 2.2, w, 2, z0, z1 - z0, hx('b9bfca'))
    r += caja(0, y + .8, w + 1.4, 4.6, z1, 1.6 * k, BLANCO, te=hx('dcd8cf'))
    con_cerca(r, 3.5)
    for i in range(8):
        x = -w / 2 + 1 + (w - 2) * i / 7
        r += con_cerca(caja(x, y - .3, 1.5 * k, 1.2, z0, z1 - z0, BLANCO), 4)
    z = z1 + 1.6 * k
    f = y - 1.6
    r.append(poligono([(-w * .34, f, z), (w * .34, f, z), (0, f, z + 6 * k)], 'ffffff', cerca=5))
    r.append(poligono([(-w * .24, f - .1, z + .8 * k), (w * .24, f - .1, z + .8 * k), (0, f - .1, z + 4.6 * k)],
                      'd5d2ca', cerca=5.2))
    base_c = z + 3 * k
    r += _torno(0, y + 1.6, [(5 * k, z), (5 * k, base_c + 3 * k)], 'e9e6df', cerca=3.8)
    cupula = [(5.4 * k, base_c + 3 * k), (4.8 * k, base_c + 5.8 * k), (3.2 * k, base_c + 8 * k),
              (1.1 * k, base_c + 9.2 * k)]
    r += _torno(0, y + 1.6, cupula, ['ffffff', 'f1efe9', 'e2dfd7'], cerca=4.4, tapa='d5d2ca')
    top = base_c + 9.2 * k
    asta = min(top + 5 * k, 36)
    r.append(linea((0, y + 1.6, top), (0, y + 1.6, asta), col=hx('444444'), cerca=6))
    for i, col in enumerate(('1b3f99', 'ffffff', 'd0202e')):
        zz = asta - i * 1.1 * k
        r.append(_cuadro(0, 6 * k, y + 1.6, zz - 1.1 * k, zz, col, 6.5))
    return r


def _manchas(c):
    """Manchas de barro y tinta sobre la olla blanca."""
    F, H, r = c['F'], c['H'], []
    sitios = ((-2.75, .55, 1.3, '33241a'), (-2.36, .45, 1.1, '1c2444'), (-.66, .5, 1.3, '33241a'), (-.25, .7, 1.0, '1c2444'),
              (.3, .4, 1.3, '4a3320'), (2.9, .55, 1.3, '1c2444'), (3.55, .72, .9, '4a3320'), (.75, .6, 1.0, '33241a'),
              (2.35, .5, 1.0, '33241a'))
    for j, (t, alto, tam, col) in enumerate(sitios):
        if not H(t):
            continue
        h = H(t)
        radio = min(h * .38, 4.6) * tam
        ptos = []
        for i in range(16):
            a = 2 * PI * i / 16
            rr = radio * (1.0, .55, .85, .5, 1.25, .7, .9, .45)[(i + j * 3) % 8]
            u = t + rr * 1.25 * math.cos(a) / 30
            z = min(h * .98, max(.2, h * alto + rr * math.sin(a)))
            ptos.append(pt(F, c['borde'](u) + .45, u, z))
        r.append(poligono(ptos, col, cerca=1.6))
        for d, baja in ((.04, 1.5), (-.035, 1.15)):
            r.append(poligono([pt(F, c['borde'](t) + .5, t + d - .009, h * alto), pt(F, c['borde'](t) + .5, t + d + .009, h * alto),
                               pt(F, c['borde'](t) + .5, t + d, max(.1, h * alto - radio * baja))], col, cerca=1.7))
    return r


def _volcan(c):
    """Volcán nevado con cráter y fumarola, detrás del estadio."""
    k = _k(c)
    x, y = -29.0, 24.0
    r = _torno(x, y, [(11 * k, 0), (8.6 * k, 10 * k), (5 * k, 24 * k)], ['4f6b52', '66727e'], lados=12, cerca=-8)
    r += _torno(x, y, [(5 * k, 24 * k), (2.6 * k, 30 * k)], 'ffffff', lados=12, cerca=-7, tapa='4a3a36')
    for i in range(6):
        a = PI + PI * (i + .5) / 6
        px, py = x + 5.1 * k * math.cos(a), y + 5.1 * k * math.sin(a)
        r.append(poligono([(px - 1.8 * k, py, 24.4 * k), (px + 1.8 * k, py, 24.4 * k), (px, py - 1.2 * k, (19 + i % 2 * 2) * k)],
                          'ffffff', cerca=-6))
    if c['n'] > 2:
        r += globo(x + 1, y, 33 * k, 2.4 * k, ('d9d9de', 'ececf0'), gajos=8, pisos=4, cerca=-5)
    return r + montana(22, 31, 28 * k, 20 * k, col='5f8a55')


# ─── 3. apagon
def _torres_apagadas(c):
    """Cuatro torres altísimas con los bombillos apagados y rotos."""
    h = _nv(c, [13, 18, 23, 28, 29.5])
    F, o, r = c['F'], c['o'], []
    k = _k(c)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        if c['n'] == 1 and sy < 0:
            continue
        x, y = sx * (F[0] + o - .5), sy * (F[1] + o - 1)
        q = caja(x, y, 1.6, 1.6, 0, h, hx('8d949e'))
        for j in range(1, 5):
            q.append(linea((x - .8, y - .9, h * (j - 1) / 5), (x + .8, y - .9, h * j / 5), col=hx('3c424c'), cerca=4))
        q += caja(x, y, 8 * k, 1.6, h, 5 * k, hx('4a505c'), te=hx('6a707c'))
        r += con_cerca(q, 3)
        for i in range(4):
            for j in range(2):
                bx, bz = x + (i - 1.5) * 1.85 * k, h + (1.4 + j * 2.2) * k
                chispa = sx == 1 and sy == 1 and i == 1 and j == 1
                forma = [(.85 * math.cos(2 * PI * a / 8), .85 * math.sin(2 * PI * a / 8)) for a in range(8)]
                r.append(_plano(bx, y - .9, bz, k, forma, 'ffe21f' if chispa else '23262d', 6))
                if (i + j + sx) % 3 == 0:
                    r.append(linea((bx - .6 * k, y - 1, bz + .6 * k), (bx + .5 * k, y - 1, bz - .7 * k),
                                   col=hx('c9ced8'), cerca=6.5))
                if chispa:
                    estrella = [((2.7 if a % 2 == 0 else 1) * math.cos(2 * PI * a / 12),
                                 (2.7 if a % 2 == 0 else 1) * math.sin(2 * PI * a / 12)) for a in range(12)]
                    r.append(_plano(bx, y - .95, bz, k, estrella, 'fff27a', 6.2))
                    r.append(_plano(bx, y - 1, bz, k, forma, 'ffc400', 6.4))
    ex, ey = F[0] + o - .5, F[1] + o - 1
    tramos = [((-ex, ey), (ex, ey))]
    if c['n'] > 1:
        tramos += [((-ex, -ey), (-ex, ey)), ((ex, -ey), (ex, ey))]
    for a, b in tramos:
        for base, flecha in ((h, h * .42), (h * .8, h * .28)):
            ptos = [(a[0] + (b[0] - a[0]) * u / 10, a[1] + (b[1] - a[1]) * u / 10,
                     base - flecha * 4 * (u / 10) * (1 - u / 10)) for u in range(11)]
            r += [linea(p, q, col=hx('15161a'), cerca=4) for p, q in zip(ptos, ptos[1:])]
    return r


def _enchufe(c):
    """El enchufe gigante desconectado, al frente a la derecha."""
    if c['n'] < 2:
        return []
    k = _nv(c, [0, .8, .95, 1.1, 1.2])
    x, y = 35.0, -27.0
    r = caja(x, y, 7 * k, 7 * k, 0, 7 * k, hx('1b1c20'), te=hx('3a3c44'))
    r += caja(x + 4.3 * k, y, 1.8 * k, 4 * k, 1.5 * k, 4 * k, hx('2c2e34'))
    con_cerca(r, 7)
    for s in (-1, 1):
        q = caja(x + s * 1.7 * k, y, 1.3 * k, 2.2 * k, 7 * k, 5.5 * k, hx('cfd6df'), te=hx('f4f7fa'))
        r += con_cerca(q, 8)
        r.append(_cuadro(x + s * 1.7 * k - .3, x + s * 1.7 * k + .3, y - 1.15 * k, 10 * k, 11 * k, '666b75', 9))
    ruta = [(x + 5 * k, y, 3 * k), (42.3, y + 2, .4), (40.5, y + 8, .3), (42.3, y + 13, .3), (39, y + 19, .3),
            (35, y + 21, .3)]
    for a, b in zip(ruta, ruta[1:]):
        r.append(poligono([(a[0] - .7, a[1], a[2]), (a[0] + .7, a[1], a[2]), (b[0] + .7, b[1], b[2]), (b[0] - .7, b[1], b[2])],
                          '141416', cerca=5))
    return r


# ─── 4. carbonero
def _locomotora(c):
    """Locomotora de vapor negra y amarilla, con rieles y humo, al lado derecho."""
    if c['n'] == 1:
        return []
    k = _nv(c, [0, .65, .8, .95, 1.0])
    x = c['F'][0] + c['o'] + 4.2
    y0 = -23.0
    largo = 21 * k
    r = []
    for s in (-1, 1):
        r.append(linea((x + s * 2.6 * k, -31, .2), (x + s * 2.6 * k, 16, .2), col=hx('55585f'), cerca=-40))
    for j in range(16):
        yy = -30 + j * 3
        r.append(poligono([(x - 4 * k, yy, .1), (x + 4 * k, yy, .1), (x + 4 * k, yy + 1.1, .1), (x - 4 * k, yy + 1.1, .1)],
                          '7a4a2b', cerca=-45))
    q = caja(x, y0 + largo / 2, 6 * k, largo, 2 * k, 1.6 * k, hx('ffd000'), te=hx('2a2a2e'))
    # caldera acostada a lo largo de y
    R, zc, L, lados = 3.3 * k, 6.8 * k, largo * .62, 14
    cir = [(R * math.cos(2 * PI * i / lados), R * math.sin(2 * PI * i / lados)) for i in range(lados)]
    for tramo in range(5):
        a, b = y0 + .6 + L * tramo / 5, y0 + .6 + L * (tramo + 1) / 5
        col = 'ffd000' if tramo in (1, 3) else '222228'
        for i in range(lados):
            (u, v), (s, t) = cir[i], cir[(i + 1) % lados]
            q.append(cara([(x + u, a, zc + v), (x + u, b, zc + v), (x + s, b, zc + t), (x + s, a, zc + t)], hx(col),
                          i / lados, dos=1))
    q += caja(x, y0 + largo * .82, 7 * k, largo * .34, 3.6 * k, 9 * k, hx('1d1d22'), te=hx('ffd000'), v=(2, 2))
    q += caja(x, y0 + largo * .82, 8 * k, largo * .4, 12.6 * k, 1.1 * k, hx('ffd000'), te=hx('ffe050'))
    r += con_cerca(q, 3)
    f = y0 + .4
    for radio, col, ce in ((1.0, 'ffd000', 5), (.78, '2b2b31', 5.2), (.25, 'ffd000', 5.4)):
        r.append(poligono([(x + u * radio, f - ce * .05, zc + v * radio) for u, v in cir], col, cerca=ce))
    for s in (-1, 1):
        for j, (pos, radio) in enumerate(((.14, 1.7), (.34, 1.7), (.55, 2.3), (.82, 2.6))):
            xx, yy, z = x + s * 3.4 * k, y0 + largo * pos, radio * k + .2
            for rr, col, d in ((radio, '151518', 0), (radio * .62, 'ffd000', .1), (radio * .2, '151518', .2)):
                r.append(poligono([(xx + s * d, yy + rr * k * math.cos(a * PI / 6), z + rr * k * math.sin(a * PI / 6))
                                   for a in range(12)], col, cerca=4 + d))
    r += [poligono([(x - 3.4 * k, f - 1, .4), (x + 3.4 * k, f - 1, .4), (x + 2.6 * k, f, 3 * k), (x - 2.6 * k, f, 3 * k)],
                   'd0202e', cerca=5.6)]
    ych = y0 + 3.4 * k
    r += _torno(x, ych, [(1.1 * k, zc + R - .3), (1.1 * k, 13 * k), (1.9 * k, 15 * k)], ['1d1d22', 'ffd000'],
                lados=10, cerca=6, tapa='0b0b0b')
    for dx, dy, z, rad_ in ((.3, .5, 17, 1.1), (1.4, 3, 19.5, 1.7), (2.2, 6.5, 22.5, 2.3), (2.4, 11, 25.5, 2.8)):
        if c['n'] > 2:
            r += globo(x + dx, ych + dy * k, z * k, rad_ * k, ('e4e4ea', 'f7f7fa'), gajos=9, pisos=5, cerca=7)
    return r


# ─── 5. parque_central
def _arboles(c):
    """Árboles de parque de copa redonda alrededor, sin tapar el frente."""
    F, o, r = c['F'], c['o'], []
    k = _nv(c, [.65, .75, .85, .95, 1.0])
    ex, ey = min(F[0] + o + 3.5, 40), min(F[1] + o + 2, 29.5)
    sitios = [(sx * (ex + (i % 2) * 1.5), -22 + i * 9.4) for sx in (-1, 1) for i in range(6)]
    sitios += [(x, ey + 1) for x in (-10, 1, 12, 23, 34)]
    for i, (x, y) in enumerate(sitios):
        if x < -20 and y > 14:
            continue
        h, rr = (5.5, 7, 6.2)[i % 3] * k, (3, 3.5, 2.7)[i % 3] * k
        r.append(linea((x, y, 0), (x, y, h), col=hx('6b4326'), cerca=2))
        r += globo(x, y, h + rr * .6, rr, (('2f8f3c', '3aa347'), ('257a34', '2f8f3c'), ('4bae45', '3c9c3e'))[i % 3],
                   gajos=7, pisos=3, cerca=2)
    return r


def _mate(c):
    """El mate gigante con yerba y bombilla, y el termo al lado."""
    k = _k(c)
    x, y = -32.0, 27.0
    R = 6.8 * k
    perfil = [(R * a, b * k) for a, b in ((.45, 0), (.85, 2), (1.05, 6), (.95, 10), (.72, 13), (.74, 16), (.86, 18))]
    r = _torno(x, y, perfil, '8a4a22', cerca=5)
    r += _torno(x, y, [(R * .9, 18 * k), (R * .92, 20 * k)], 'cfd6df', cerca=5.5, tapa='5f9e32')
    r += _torno(x - 1.4 * k, y, [(R * .42, 20.1 * k), (R * .1, 22.6 * k)], '74b53a', lados=8, cerca=6, tapa='8fcf4a')
    a, b = (x + 1.6 * k, y - 1, 20 * k), (x + 7 * k, y - 2, 31 * k)
    for p, q, g in ((a, b, 1.0), (b, (b[0] + 3.8 * k, b[1], b[2] + .6 * k), 1.0)):
        r.append(poligono([(p[0] - g * k, p[1], p[2]), (p[0] + g * k, p[1], p[2]), (q[0] + g * k, q[1], q[2] - g * k),
                           (q[0] - g * k, q[1], q[2] + g * k)], 'e4e9f0', cerca=7))
    tx = x + 10.5 * k
    r += _torno(tx, y - 2, [(3 * k, 0), (3 * k, 5 * k), (3 * k, 13 * k), (3 * k, 17 * k), (1.9 * k, 19 * k)],
                ['c3cbd4', '1f4fb0', 'c3cbd4', 'e4e9f0'], cerca=6)
    r += _torno(tx, y - 2, [(1.9 * k, 19 * k), (1.9 * k, 22 * k)], '1d1d22', cerca=6.5, tapa='333338')
    return r


# ─── 6. faro
def _rio(c):
    """El río por el lado derecho, con olitas."""
    r, x0 = [], c['F'][0] + c['o'] + 1.5
    paso = (43 - x0) / 3
    for i in range(3):
        for j in range(10):
            x, y = x0 + i * paso, -30 + j * 6
            r.append(cara([(x, y, .1), (x + paso, y, .1), (x + paso, y + 6, .1), (x, y + 6, .1)],
                          hx('2f86cc' if (i + j) % 3 else '4a9fe0'), 0, dos=1, cerca=-60))
            if (i + j) % 2:
                onda = [(x + paso * u / 4, y + 3 + (.8 if u % 2 else -.2), .25) for u in range(5)]
                r += [linea(a, b, col=hx('ffffff'), cerca=-40) for a, b in zip(onda, onda[1:])]
    return r


def _faro(c):
    """Faro a rayas violetas y blancas con su haz de luz."""
    k = _nv(c, [.45, .6, .75, .92, 1.0])
    x, y = 37.0, 23.0
    r = _torno(x, y, [(5.4 * k, 0), (4.8 * k, 2 * k)], '8d929c', cerca=3, tapa='b4b9c2')
    perfil = [((4.2 - 1.9 * j / 6) * k, (2 + j * 3.8) * k) for j in range(7)]
    r += _torno(x, y, perfil, ['6a2c9c', 'ffffff'], cerca=4)
    z = 24.8 * k
    r += _torno(x, y, [(3.6 * k, z), (3.6 * k, z + .9 * k)], '3a2150', cerca=5, tapa='55337a')
    r += _torno(x, y, [(2.2 * k, z + .9 * k), (2.2 * k, z + 4.4 * k)], 'ffe45a', lados=10, cerca=6)
    r += _torno(x, y, [(3.1 * k, z + 4.4 * k), (.3, z + 8 * k)], '6a2c9c', cerca=7)
    zl = z + 2.6 * k
    for dx, dz, col in ((-24, 5, 'fff6a8'), (-21, -2, 'ffef7a')):
        r.append(poligono([(x - 2 * k, y - 2.3, zl), (x + dx * k, y - 2.3, zl + (dz + 2.2) * k),
                           (x + dx * k, y - 2.3, zl + (dz - 1.6) * k)], col, cerca=6.5))
    return r


def _banderines(c):
    """Banderines violetas en el borde, todos doblados por el viento."""
    r = []
    k = _nv(c, [.7, .8, .9, 1.0, 1.1])
    for i, (t, x, y, h) in enumerate(anillo_de(c, 26, .2)):
        frente = math.sin(t) < -.55
        alto = (2.2 if frente else 4) * k
        top = (x + 1.1 * k, y, h + alto)
        ce = 3 if math.sin(t) < 0 else 2
        r.append(linea((x, y, h), top, col=hx('e9e6e1'), cerca=ce))
        r.append(poligono([top, (top[0] + 3.8 * k, y, top[2] - .2 * k), (x + .7 * k, y, h + alto - 1.7 * k)],
                          ('7a2fb8', 'ffffff', '7a2fb8')[i % 3], cerca=ce + .4))
    return r


def _sombrilla(c):
    """La sombrilla que se llevó el viento."""
    if c['n'] == 1:
        return []
    k = _nv(c, [0, .7, .85, 1.0, 1.1])
    x, y, z = -33.0, -6.0, 23 * k
    R = 7 * k
    borde = [(x + R * math.cos(a * PI / 5), y + R * math.sin(a * PI / 5), z - 3.4 * k * math.cos(a * PI / 5))
             for a in range(10)]
    punta = (x + 2.6 * k, y, z + 3.6 * k)
    r = [poligono([borde[i], borde[(i + 1) % 10], punta], 'f4358a' if i % 2 else 'ffe02a', cerca=11) for i in range(10)]
    r.append(linea(punta, (x - 4 * k, y, z - 8 * k), col=hx('5a3a22'), cerca=10))
    for d in (-2.5, 0, 2.5):
        r.append(linea((x - 10 * k, y, z + d * k - 3 * k), (x - 7 * k, y, z + d * k - 2 * k), col=hx('ffffff'), cerca=11))
    return r


# ─── filas
_LADOS = lambda t: math.cos(t) < -.72
_FONDO = lambda t: math.sin(t) > .55
_U = lambda t: math.sin(t) > -.55


def _muro_penarol(cl):
    return lambda i, m: hx('ffd000') if i % 2 else hx('161616')


def _muro_parque(cl):
    return lambda i, m: hx('d0202e' if math.sin(m) > .55 else '1b3f99' if math.sin(m) > -.55 else 'f4f4f4')


CLUBES = {
    'Barcelona Falso de Guayaquil': 'galeon', 'Liga de Quito Rota': 'casa_blanca', 'Emelec Sin Luz': 'apagon',
    'Penarol Roto': 'carbonero', 'Nacionall de Montevideo': 'parque_central', 'Defensor Esporting': 'faro',
}

FIG = {'galeon': (23.5, 18, 2.4), 'casa_blanca': (23.5, 17.5, 4), 'apagon': (22.5, 17, 8),
       'carbonero': (22.5, 17.5, 8), 'parque_central': (23, 17, 6), 'faro': (22.5, 17.5, 3.2)}

CUENCOS = {
    'galeon': dict(pisos=[(0, 5.5, .6, 5.6), (6, 12, 7, 14)], asientos=(('a', 'b', 30), ('a', 'b', 30)),
                   muro='#ffc800', x=[_suites, _puesto, _etiqueta]),
    'casa_blanca': dict(pisos=[(0, 5, .6, 5.4), (5.4, 10, 6.4, 12)], asientos=(('#ffffff', 'a', 12), ('a', '#ffffff', 6)),
                        muro='#f6f4ee', x=[_manchas, _casa_blanca, _volcan]),
    'apagon': dict(pisos=[(0, 4.4, .8, 7), (4.6, 9, 8, 15)], asientos=(('a', 'b', 5), ('b', 'a', 5)),
                   muro='#6f7e94', v=(3, 3), x=[_torres_apagadas, _enchufe],
                   techo=dict(c='#2459b8', donde=lambda t: abs(math.sin(t)) < .6, dentro=4, za=2.6, zd=.4)),
    'carbonero': dict(pisos=[(0, 4.6, .6, 5.2), (4.9, 9, 6.2, 11.5), (9.3, 12, 12.6, 19, _LADOS)],
                      asientos=(('a', 'b', 4), ('b', 'a', 4), ('a', 'b', 4)), muro=_muro_penarol,
                      x=[_locomotora], techo=dict(c='#1c1c20', viga='#ffd000', dentro=4.5, za=2.2, zd=.8)),
    'parque_central': dict(pisos=[(0, 4.4, .6, 4.8), (4.7, 8.4, 5.8, 10, _U), (8.7, 13, 11.2, 19.5, _FONDO)],
                           asientos=(('#ffffff', '#1b3f99', 8), ('#1b3f99', '#d0202e', 8), ('#d0202e', '#ffffff', 5)),
                           muro=_muro_parque, v=(2, 2), x=[_arboles, _mate]),
    'faro': dict(pisos=[(0, 4.5, .6, 4.8), (4.8, 8.4, 5.6, 9.4)], asientos=(('a', 'b', 4), ('b', 'a', 4)),
                 muro='#7a2fb8', v=(3, 2), x=[_rio, _banderines, _faro, _sombrilla]),
}

TITULOS = {
    'galeon': 'El Monumental Pirata: amarillo de verdad, camisetas de mentira',
    'casa_blanca': 'La Casa Blanca Manchada: columnas, cúpula y barro que no sale',
    'apagon': 'El Capwell a Oscuras: torres gigantes y nadie pagó el recibo',
    'carbonero': 'El Campeón del Ciclo: rayas, hollín y pitazo de locomotora',
    'parque_central': 'El Gran Parque Torcido: tres colores, mucho árbol y mate listo',
    'faro': 'El Franzini al Viento: faro, río y sombrillas que no vuelven',
}

NIVELES = {
    'galeon': ('Tablón de contrabando', 'La olla de imitación', 'Palcos casi legales', 'Monumental de segunda copia',
               'Monumental Pirata «original»'),
    'casa_blanca': ('La caseta blanqueada', 'Paredes recién manchadas', 'La residencia de altura',
                    'Columnata con goteras', 'La Casa Blanca Manchada'),
    'apagon': ('Una grada con velas', 'La caja sin fusibles', 'Torres sin bombillos', 'Capwell en penumbra',
               'Capwell a Oscuras'),
    'carbonero': ('El andén', 'El galpón del tren', 'La estación a rayas', 'El coloso del carbón',
                  'El Campeón del Ciclo'),
    'parque_central': ('El potrero del parque', 'La tribuna entre árboles', 'Tres colores a medias',
                       'El Parque con mate', 'El Gran Parque Torcido'),
    'faro': ('La tribunita del muelle', 'El Franzini despeinado', 'Banderines al río', 'El faro encendido',
             'El Franzini al Viento'),
}
