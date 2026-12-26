# -*- coding: utf-8 -*-
"""ALPHA FOOTBALL — Diez estadios más (tanda b)."""
import math

from alpha_football.ui import estadio_piezas as P
from alpha_football.ui.estadio_piezas import BLANCO, N, PI, caja, cara, hx, linea, pt
from alpha_football.ui.estadio_piezas_mas import con_cerca, globo, pino, poligono


def _vuelta(c, a, b, col, hay=None, K=N, **k):
    """Banda alrededor: a y b son f(t) -> (cuánto sale del borde, altura)."""
    F, r = c['F'], []
    for i in range(K):
        t, u = 2 * PI * i / K, 2 * PI * (i + 1) / K
        m = (t + u) / 2
        if not c['H'](m) or (hay and not hay(m)):
            continue
        q = [(x, f) for x, f in ((t, a), (u, a), (u, b), (t, b))]
        pts = [pt(F, c['borde'](x) + f(x)[0], x, f(x)[1]) for x, f in q]
        r.append(cara(pts, hx(col(i) if callable(col) else col), i / K, **k))
    return r


def _nivel(c, valores):
    return valores[c['n'] - 1]


def _barra(a, b, ancho, col, cerca):
    """Una tira plana de a a b, con el ancho en horizontal o, si es casi horizontal, en vertical."""
    dx, dz = abs(b[0] - a[0]), abs(b[2] - a[2])
    d = (ancho, 0, 0) if dz > dx else (0, 0, ancho)
    return poligono([a, b, tuple(p + q for p, q in zip(b, d)), tuple(p + q for p, q in zip(a, d))], col, cerca=cerca)


def _disco(x, y, z, r, col, cerca, lados=12, plano='xz'):
    """Círculo plano: parado de frente ('xz') o acostado ('xy')."""
    p = []
    for i in range(lados):
        a = 2 * PI * i / lados
        u, v = r * math.cos(a), r * math.sin(a)
        p.append((x + u, y, z + v) if plano == 'xz' else (x + u, y + v, z))
    return poligono(p, col, cerca=cerca)


# ─── 1. aspirina
def _plato(c):
    """Techo-disco celeste que vuela por fuera de la grada, con radios de acero."""
    if c['n'] < 3:
        return []
    dentro = lambda t: (c['pista'] + _nivel(c, [0, 0, 6, 6, 5]), c['H'](t) + 3.6)
    fuera = lambda t: (_nivel(c, [0, 0, 1.4, 2.4, 2.6]), c['H'](t) + 2.2)
    r = _vuelta(c, dentro, fuera, lambda i: 'bfe8f6' if i % 6 < 3 else 'd4f1fa', dos=1, cerca=3)
    r += _vuelta(c, lambda t: (fuera(t)[0], fuera(t)[1] - 1.1), fuera, 'ffffff', cerca=3.2)
    r += _vuelta(c, dentro, lambda t: (dentro(t)[0], dentro(t)[1] + .8), '9aa6b4', dos=1, cerca=4)
    for i in range(30):
        t = 2 * PI * i / 30
        o, z = dentro(t)
        oo, zz = fuera(t)
        r.append(linea(pt(c['F'], c['borde'](t) + o, t, z + .2), pt(c['F'], c['borde'](t) + oo, t, zz + .2),
                       col=hx('7d8a99'), cerca=4.5))
        if i % 2:
            r.append(linea(pt(c['F'], c['borde'](t) + .3, t, c['H'](t)), pt(c['F'], c['borde'](t) + oo, t, zz - 1),
                           col=hx('7d8a99'), cerca=1.5))
    return r


def _aspirina(c):
    """Pastilla blanca gigante acostada, con su raya en el medio."""
    R, h = _nivel(c, [3, 4, 5.2, 6.4, 7.5]), _nivel(c, [1.2, 1.8, 2.4, 2.8, 3.2])
    x, y = -(c['F'][0] + c['o'] - 3), -(c['F'][1] + c['o'] - 7)
    if c['n'] == 1:
        x, y = -31, 12
    L = 20
    p = [(x + R * math.cos(2 * PI * i / L), y + R * math.sin(2 * PI * i / L)) for i in range(L)]
    r = [cara([(*p[i], .2), (*p[(i + 1) % L], .2), (*p[(i + 1) % L], h), (*p[i], h)], hx('e9e9ee'), cerca=5)
         for i in range(L)]
    r.append(cara([(*q, h) for q in p], BLANCO, cerca=6))
    a, b = math.cos(.8) * R * .9, math.sin(.8) * R * .9
    w = R * .08
    r.append(poligono([(x - a - w, y - b + w, h + .1), (x - a + w, y - b - w, h + .1),
                       (x + a + w, y + b - w, h + .1), (x + a - w, y + b + w, h + .1)], '7d8492', cerca=7))
    return r


# ─── 2. hamburguesa
def _capas(c):
    """Pan de abajo, carne, lechuga ondulada y queso que chorrea."""
    H = c['H']
    en = lambda o, k: (lambda t: (o, H(t) * k))
    onda = lambda o, k, a: (lambda t: (o, H(t) * k + a * math.sin(t * 10)))
    r = _vuelta(c, en(.4, 0), en(2.6, .12), 'd8933c', K=40, cerca=1)
    r += _vuelta(c, en(2.4, .12), en(2.4, .54), lambda i: '6e3418' if i % 3 else '8a461f', K=40, cerca=1.1)
    r += _vuelta(c, onda(3.6, .55, .4), onda(2.3, .7, .6), lambda i: '4fb83a' if i % 2 else '74d84c', K=40, dos=1,
                 cerca=1.7)
    r += _vuelta(c, en(2.4, .66), en(2.4, .9), 'ffcc1f', K=40, cerca=1.4)
    for i in range(20):
        t = 2 * PI * (i + .5) / 20
        if H(t):
            o = c['borde'](t) + 3.3
            largo = (.26, .14, .2)[i % 3] * (.55 if math.sin(t) < -.8 else 1)
            r.append(poligono([pt(c['F'], o - .8, t - .09, H(t) * .84), pt(c['F'], o - .8, t + .09, H(t) * .84),
                               pt(c['F'], o, t, H(t) * (.84 - largo))], 'ffcc1f', cerca=1.8))
    return r


def _pan(c):
    """El pan de arriba: anillo dorado abombado con ajonjolí."""
    n, H = c['n'], c['H']
    ancho = c['o'] - c['pista']
    ini = c['pista'] + _nivel(c, [ancho - 2, ancho - 2.5, ancho - 3.5, 7, 7])
    fin = c['o']
    alto = _nivel(c, [1.6, 2, 2.6, 3.2, 3.8])
    perfil = [(ini - fin, .4), (ini - fin + (fin - ini) * .28, .2 + alto), (-(fin - ini) * .28, .2 + alto),
              (1.6, -.6)]
    r = []
    for k, col in enumerate(('c9822f', 'eeae48', 'dc9636')):
        (oa, za), (ob, zb) = perfil[k], perfil[k + 1]
        r += _vuelta(c, lambda t, o=oa, z=za: (o, H(t) + z), lambda t, o=ob, z=zb: (o, H(t) + z), col, K=40, dos=1,
                     cerca=3 + k * .1)
    total = _nivel(c, [8, 20, 28, 36, 40])
    for i in range(total):
        t = 2 * PI * i / total + .07
        if not H(t):
            continue
        k = 1 + i % 2
        (oa, za), (ob, zb) = perfil[k], perfil[k + 1]
        u = .2 + (i * 5 % 7) / 12
        o, z = c['borde'](t) + oa + (ob - oa) * u, H(t) + za + (zb - za) * u + .3
        x, y, _ = pt(c['F'], o, t, z)
        a, b = (1.1, .5) if i % 3 else (.5, 1.1)
        r.append(poligono([(x - a, y, z), (x, y - b, z), (x + a, y, z), (x, y + b, z)], 'fff3cf', cerca=5))
    return r


# ─── 3. frasco
def _torres_luz(c):
    """Cuatro torres cuadradas de rejilla en las esquinas, con la cabeza amarilla y cables al techo."""
    h = _nivel(c, [9, 13, 19, 26, 31])
    F, o, r = c['F'], c['o'], []
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        if c['n'] == 1 and sy < 0:
            continue
        x, y = sx * (F[0] + o), sy * (F[1] + o)
        q = caja(x, y, 3.4, 3.4, 0, h, hx('ffe680'), v=(1, max(3, int(h // 3))))
        q += caja(x, y, 5.6, 5.6, h, 4, hx('fff3a0'), v=(3, 2), te=hx('c9c5bc'), luz=1)
        q += caja(x, y, 4, 4, h + 4, .8, hx('8a8f99'))
        r += con_cerca(q, 2.5)
        if c['n'] > 3:
            for dx, dy in ((-sx * 16, -sy * 3), (-sx * 3, -sy * 12)):
                t = math.atan2(y + dy, x + dx)
                r.append(linea((x, y, h), pt(F, o + .5, t, c['H'](t) + 2), col=hx('d9d6d0'), cerca=3.5))
    return r


def _perfume(c):
    """El frasco gigante: vidrio turquesa, etiqueta y tapa dorada."""
    k = _nivel(c, [.4, .55, .78, 1.0, 1.15])
    x, y = c['F'][0] + c['o'] + 1.5, c['F'][1] + c['o'] - 22
    if c['n'] == 1:
        x, y = 30, 16
    oro = hx('e8b423')
    r = caja(x, y, 11 * k, 6 * k, 0, 19 * k, hx('22c4c0'), te=hx('8ae8e4'))
    r += caja(x, y, 8.6 * k, 4.8 * k, 19 * k, 1.8 * k, hx('5ad8d4'), te=hx('8ae8e4'))
    r += caja(x, y, 3.4 * k, 3 * k, 20.8 * k, 3 * k, oro)
    r += caja(x, y, 6.6 * k, 5 * k, 23.8 * k, 6 * k, oro, te=hx('ffd964'))
    con_cerca(r, 5)
    f = y - 3 * k - .1
    for x0, x1, z0, z1, col, ce in ((-4, 4, 9, 17, 'fff8e8', 7), (-3, 3, 13.5, 14.7, 'd50000', 8),
                                    (-2.2, 2.2, 11.1, 11.9, 'b8902a', 8), (-4.9, -4.1, 1.5, 18, 'd8fbfa', 8)):
        r.append(poligono([(x + x0 * k, f, z0 * k), (x + x1 * k, f, z0 * k), (x + x1 * k, f, z1 * k),
                           (x + x0 * k, f, z1 * k)], col, cerca=ce))
    return r


# ─── 4. cabana
def _techos_madera(c):
    """Cubiertas bajas de madera sobre las tribunas del frente y de los lados."""
    if c['n'] < 2:
        return []
    H, sin_fondo = c['H'], lambda t: math.sin(t) < .7
    alero = lambda t: (-3.6, H(t) + 3.4)
    cumbre = lambda t: (1.4, H(t) + 1.8)
    r = _vuelta(c, alero, cumbre, lambda i: 'a8713d' if i % 2 else '8f5c30', hay=sin_fondo, dos=1, cerca=3)
    r += _vuelta(c, lambda t: (1.4, H(t) + 1), cumbre, '5f3b1e', hay=sin_fondo, cerca=3.2)
    for i in range(28):
        t = 2 * PI * (i + .5) / 28
        if sin_fondo(t):
            r.append(linea(pt(c['F'], c['borde'](t) + .5, t, H(t)), pt(c['F'], c['borde'](t) + .9, t, H(t) + 1.6),
                           col=hx('6b4326'), cerca=2.5))
    return r


def _cabana(c):
    """La cabaña de troncos detrás del fondo: techo a dos aguas y chimenea."""
    w = _nivel(c, [15, 22, 28, 34, 38])
    d = 7.0
    h = c['H'](PI / 2) + _nivel(c, [2, 2.5, 3.5, 4.5, 5])
    y = c['F'][1] + c['borde'](PI / 2) + d / 2 + .3
    r, K = [], 8
    for i in range(K):
        par = i % 2
        r += caja(0, y, w + (1.6 if par else 0), d + (0 if par else 1), h * i / K, h / K,
                  hx('a86b35' if par else '8a5428'), te=hx('c58a4e'))[:4]
    frente = y - d / 2 - .7
    for x in (-w * .36, -w * .18, w * .18, w * .36):
        r += [poligono([(x - a, frente, h - b), (x + a, frente, h - b), (x + a, frente, h - b + e),
                        (x - a, frente, h - b + e)], col, cerca=ce)
              for a, b, e, col, ce in ((1.6, 3.6, 2.8, 'f4e9d0', 2), (1.2, 3.2, 2, 'ffd54a', 2.5))]
    alto = _nivel(c, [4, 5, 6, 7, 8])
    a, b = w / 2 + 1.6, d / 2 + 1.6
    r += [cara([(-a, y - b, h), (a, y - b, h), (a, y, h + alto), (-a, y, h + alto)], hx('8c3322'), dos=1, cerca=2.6),
          cara([(a, y + b, h), (-a, y + b, h), (-a, y, h + alto), (a, y, h + alto)], hx('6e271a'), dos=1, cerca=1)]
    for k in (.33, .66):
        r.append(linea((-a, y - b * (1 - k), h + alto * k), (a, y - b * (1 - k), h + alto * k), col=hx('5f2014'),
                       cerca=3))
    for s in (-1, 1):
        r.append(poligono([(s * w / 2, y - d / 2, h), (s * w / 2, y + d / 2, h), (s * w / 2, y, h + alto - 1)],
                          'a86b35', cerca=2.4))
    q = caja(w * .3, y + .5, 3, 2.6, h + 1, alto + 2.5, hx('9c4a36'), v=(2, 3))
    q += caja(w * .3, y + .5, 3.8, 3.4, h + alto + 3.5, 1, hx('cfcbc5'))
    r += con_cerca(q, 4.5)
    for i, (dx, dz, rad_) in enumerate(((0, 6, 1), (1.4, 8.2, 1.4), (3.4, 10.4, 1.8))):
        if c['n'] > 2:
            r.append(_disco(w * .3 + dx, y, h + alto + dz, rad_, 'e8e8ee', 5 + i * .1, lados=10))
    return r


def _bosque(c):
    """Pinos alrededor, sin tapar el frente."""
    F, o = c['F'], c['o']
    ex, ey = F[0] + o + 4, F[1] + o + 3
    sitios = [(sx * (ex + dx), y) for sx in (-1, 1)
              for dx, y in ((0, -15), (4.5, -8), (0, -1), (5, 5), (.5, 12), (5.5, 19), (0, ey - 3))]
    sitios += [(sx * x, ey + dy) for sx in (-1, 1) for x, dy in ((23, 1), (29, -2))]
    k = _nivel(c, [.6, .75, .85, .95, 1.05])
    r = []
    for i, (x, y) in enumerate(sitios):
        r += pino(x, min(y, 33.5), (9, 12, 10.5)[i % 3] * k, col=('2f7d3b', '256b33', '3c9147')[i % 3])
    return r


# ─── 5. pirata
def _calavera(x, y, z, k, cerca):
    """Calavera con huesos cruzados, de frente."""
    r = []
    for s in (-1, 1):
        a, b = (x - 3 * k, y, z - 2.6 * k * s), (x + 3 * k, y, z + 2.6 * k * s)
        r.append(poligono([(a[0], y, a[2] - .45 * k), (b[0], y, b[2] - .45 * k), (b[0], y, b[2] + .45 * k),
                           (a[0], y, a[2] + .45 * k)], BLANCO, cerca=cerca))
        r += [_disco(p[0], y, p[2], .75 * k, BLANCO, cerca + .1, lados=8) for p in (a, b)]
    r.append(_disco(x, y - .1, z + .6 * k, 2.2 * k, BLANCO, cerca + .5))
    r.append(poligono([(x - 1.1 * k, y - .1, z - 2.1 * k), (x + 1.1 * k, y - .1, z - 2.1 * k),
                       (x + 1.3 * k, y - .1, z - .4 * k), (x - 1.3 * k, y - .1, z - .4 * k)], BLANCO, cerca=cerca + .5))
    r += [_disco(x + s * .9 * k, y - .2, z + .5 * k, .65 * k, '111111', cerca + 1, lados=8) for s in (-1, 1)]
    return r


def _vela(x, y, z0, z1, w):
    """Una vela negra inflada: un solo paño de costados curvos, con su verga."""
    h, y = z1 - z0, y - 1.6
    puntos = ((-.5, 1), (.5, 1), (.54, .72), (.56, .45), (.52, .2), (.42, 0), (.2, .12), (0, .15), (-.2, .12),
              (-.42, 0), (-.52, .2), (-.56, .45), (-.54, .72))
    r = [poligono([(x + u * w, y, z0 + v * h) for u, v in puntos], '24242c', cerca=5)]
    r.append(linea((x - w * .6, y - .1, z1), (x + w * .6, y - .1, z1), col=hx('a8713d'), cerca=5.5))
    r.append(linea((x - w * .45, y - .1, z0 + h * .3), (x - w * .4, y - .1, z0 + h * .85), col=hx('6a6a76'), cerca=5.6))
    return r


def _mastiles(c):
    """Mástiles de barco con velas negras sobre las dos cabeceras."""
    if c['n'] < 2:
        return []
    alto = _nivel(c, [0, 10, 13, 17, 19])
    r = []
    for s in (-1, 1):
        x = s * (c['F'][0] + c['o'] * .68)
        base = c['H'](0 if s > 0 else PI)
        r += con_cerca(caja(x, 1, .9, .9, base, alto, hx('8a5a33')), 4)
        r += _vela(x, 0, base + 2, base + alto * .66, alto * .95)
        r += _vela(x, .5, base + alto * .76, base + alto * .96, alto * .55)
        if s < 0:
            r += _calavera(x, -3.6, base + alto * .36, alto / 12, 9)
        else:
            r += [poligono([(x, 1, base + alto), (x + 4, 1, base + alto - .9), (x, 1, base + alto - 1.8)],
                           'd50000', cerca=6)]
    return r


def _bandera(c):
    """La bandera negra en una esquina de atrás."""
    k = _nivel(c, [.55, .7, .8, .9, 1.0])
    x, y = -(c['F'][0] + c['o'] - 3), c['F'][1] + c['o'] - 2
    if c['n'] == 1:
        x = -28
    h = c['H'](2.4) + 17 * k
    r = con_cerca(caja(x, y, .7, .7, 0, h, hx('8a5a33')), 3)
    r.append(poligono([(x, y, h), (x + 13 * k, y, h - 1), (x + 13 * k, y, h - 8 * k), (x, y, h - 8 * k - .5)],
                      '1d1d24', cerca=6))
    return r + _calavera(x + 6.5 * k, y - .4, h - 4.4 * k, k, 7)


def _proa(c):
    """La proa de madera que sale por el lado derecho."""
    if c['n'] < 2:
        return []
    x0 = c['F'][0] + c['borde'](0) + .2
    largo = _nivel(c, [0, 5, 6, 6.5, 7.2])
    h = c['H'](0) * .8 + 1
    r, ancho = [], _nivel(c, [0, 6, 7, 9, 10])
    tablas = ('6b4326', '8a5a33', '7a4a2b', '9c6a3c')
    for s in (-1, 1):
        for j in range(4):
            a, b = j / 4, (j + 1) / 4
            r.append(poligono([(x0, s * ancho * (.5 + .5 * a), h * a), (x0 + largo * (.45 + .55 * a), 0, h * a * 1.25),
                               (x0 + largo * (.45 + .55 * b), 0, h * b * 1.25), (x0, s * ancho * (.5 + .5 * b), h * b)],
                              tablas[j], cerca=2))
    r.append(poligono([(x0, -ancho, h), (x0 + largo, 0, h * 1.25), (x0, ancho, h)], 'c58a4e', cerca=3))
    r.append(linea((x0 + largo * .5, 0, h), (x0 + largo + 1, 0, h * 1.8), col=hx('8a5a33'), cerca=5))
    return r


# ─── 6. mosaico_verde
def _azulejos(c):
    """Toda la fachada forrada de azulejos de baño en desorden."""
    H, r, F = c['H'], [], c['F']
    tonos = [hx(v) for v in ('00804a', 'ffffff', '2faa5e', 'f4c430', '00804a', '9ed6ae', '005a34')]
    K, R = 56, 4
    for i in range(K):
        t, u = 2 * PI * i / K, 2 * PI * (i + 1) / K
        m = (t + u) / 2
        if not H(m):
            continue
        o = c['borde'](m) + .3
        for j in range(R):
            za, zb = H(m) * j / R, H(m) * (j + 1) / R
            r.append(cara([pt(F, o, t, za), pt(F, o, u, za), pt(F, o, u, zb), pt(F, o, t, zb)],
                          tonos[(i * i * 3 + j * 5 + i * j * 2 + j * j) % 7], i / K, cerca=1))
    return r


def _mastiles_verdes(c):
    """Cuatro mástiles amarillos inclinados con los cables del techo."""
    F, o, r = c['F'], c['o'], []
    h = _nivel(c, [10, 14, 20, 28, 33])
    ama = 'ffd21f'
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        if c['n'] == 1 and sy < 0:
            continue
        t = math.atan2(sy * F[1], sx * F[0])
        pie = pt(F, o + 1, t, 0)
        pico = (pie[0] + sx * 5, pie[1] + sy * 3.5, h)
        for d in ((1.6, 0), (0, 1.6)):
            r.append(poligono([pie, (pie[0] + sx * d[0], pie[1] + sy * d[1], 0),
                               (pico[0] + sx * d[0] * .5, pico[1] + sy * d[1] * .5, h), pico], ama, cerca=3.5))
        r.append(_disco(pico[0] + sx * .4, pico[1], h + .5, 1.1, ama, 6, lados=8))
        for da in (-.5, -.22, 0, .22, .5):
            a = t + da
            r.append(linea(pico, pt(F, c['pista'] + _nivel(c, [3, 5, 7, 6, 6]), a, c['H'](a) + 3.4),
                           col=hx('ffe36a'), cerca=5))
    return r


# ─── 7. banera
def _porcelana(c):
    """Las paredes blancas que se abren y el borde redondeado grueso."""
    H = c['H']
    en = lambda o, k, d=0: (lambda t: (o, H(t) * k + d))
    r = _vuelta(c, en(.2, 0), en(.2, 0, 1.8), '7f8794', K=40, cerca=.5)
    perfil = [((.3, 0, 1.8), (2.0, .18, 2.2), 'e3e9f0'), ((2.0, .18, 2.2), (3.0, .5, 1.2), 'f4f7fa'),
              ((3.0, .5, 1.2), (3.6, 1, .4), 'ffffff')]
    for a, b, col in perfil:
        r += _vuelta(c, en(*a), en(*b), col, K=40, cerca=1)
    borde = [(3.6, .4), (5.0, 1.0), (4.6, 2.2), (3.0, 2.6), (1.6, 1.4)]
    for k, col in enumerate(('dfe6ee', 'ffffff', 'ffffff', 'e8eef4')):
        (oa, za), (ob, zb) = borde[k], borde[k + 1]
        r += _vuelta(c, en(oa, 1, za), en(ob, 1, zb), col, K=40, dos=1, cerca=1.6 + k * .1)
    return r


def _patas(c):
    """Cuatro patas doradas de garra."""
    F, r = c['F'], []
    k = _nivel(c, [.6, .7, .85, 1.0, 1.15])
    for t in (-2.4, -.74, .74, 2.4):
        if not c['H'](t):
            continue
        o = c['borde'](t)
        p = lambda d, z, a=0: pt(F, o + d, t + a, z)
        tramo = [(.6, 7.5, .14), (4.6, 5.6, .11), (4.0, 3.0, .055), (5.0, 1.4, .08)]
        for j in range(3):
            (da, za, wa), (db, zb, wb) = tramo[j], tramo[j + 1]
            r.append(poligono([p(da, za * k, -wa * k), p(da, za * k, wa * k), p(db, zb * k, wb * k),
                               p(db, zb * k, -wb * k)], ('eab530', 'ffcf4a', 'd9a020')[j], cerca=4 + j * .1))
        for a in (-.075, 0, .075):
            r.append(poligono([p(4.6, 1.8 * k, a * .5), p(5.8, 0, a - .028), p(6, 0, a + .028)], 'ffd964', cerca=5))
    return r


def _grifo(c):
    """El grifo dorado en la cabecera izquierda, con dos llaves y gotas."""
    n = c['n']
    F = c['F']
    x = -(F[0] + c['o'] + 4.6)
    base = c['H'](PI)
    if n == 1:
        x, base = -27, 0
    y = 5 if n > 1 else 13
    k = _nivel(c, [.55, .65, .8, .92, 1.0])
    h = base + 13 * k
    oro, claro = hx('e8ac1c'), hx('ffd250')
    q = caja(x + 1.2, y, 3 * k, 3 * k, 0, h, oro, te=claro)
    q += caja(x + 1.2 + 4.8 * k, y, 12 * k, 3 * k, h - 3 * k, 3 * k, oro, te=claro)
    boca = x + 1.2 + 10 * k
    q += caja(boca, y, 3 * k, 3.2 * k, h - 6 * k, 3 * k, oro, te=claro)
    q += caja(boca, y, 3.8 * k, 4 * k, h - 7 * k, 1 * k, claro)
    r = con_cerca(q, 8)
    for s in (-1, 1):
        cy = y + s * 5.2 * k
        r += con_cerca(caja(x + 1.2, y + s * 2.6 * k, k, 3.4 * k, h - 3 * k, k, oro), 8.5)
        for dx, dz in ((3.2, .8), (.8, 3.2)):
            r.append(poligono([(x + 1.2 - dx * k, cy, h - 2.5 * k - dz * k), (x + 1.2 + dx * k, cy, h - 2.5 * k - dz * k),
                               (x + 1.2 + dx * k, cy, h - 2.5 * k + dz * k), (x + 1.2 - dx * k, cy, h - 2.5 * k + dz * k)],
                              claro, cerca=10))
        r.append(_disco(x + 1.2, cy - .2, h - 2.5 * k, 1.4 * k, 'd50000' if s < 0 else '1f6fd0', 11, lados=10))
    for i, (dx, dz, s) in enumerate(((0, 9, 1), (-.6, 11.6, 1.25), (.7, 14.4, 1.5))):
        z, s = h - dz * k, s * k
        r.append(poligono([(boca + dx, y - .5, z + s * 1.7), (boca + dx - s * .8, y - .5, z), (boca + dx, y - .5, z - s * .8),
                           (boca + dx + s * .8, y - .5, z)], '2f9ae8', cerca=12))
    return r


def _burbujas(c):
    """Espuma en el borde de la bañera."""
    r = []
    k = _nivel(c, [.7, .75, .85, 1.0, 1.1])
    for t, rad_, dz in ((1.0, 2.4, 0), (1.15, 1.5, .4), (.86, 1.2, 0), (2.25, 1.8, 0), (2.12, 1.0, 1.2),
                        (-.45, 1.7, 0), (-.58, 1.0, .2)):
        if c['H'](t):
            x, y, z = pt(c['F'], c['borde'](t) + 3, t, c['H'](t) + 3)
            for i, (dx, dz_, m) in enumerate(((0, 0, 1), (-.95, -.35, .7), (.95, -.3, .75), (.3, .75, .55))):
                r.append(_disco(x + dx * rad_ * k, y - i * .1, z + (rad_ * .4 + dz + dz_ * rad_) * k, rad_ * k * m,
                                ('ffffff', 'e4f6ff', 'd5f0ff', 'ffffff')[i], 4 + dz + i * .1, lados=9))
    return r


# ─── 8. parrilla
def _rombos(c):
    """Fachada roja y amarilla en rombos."""
    H, F, r, K = c['H'], c['F'], [], 30
    for i in range(2 * K):
        t = PI * i / K
        d = PI / K
        k = .26 if i % 2 == 0 else .74
        if H(t):
            o = c['borde'](t) + .35
            r.append(poligono([pt(F, o, t - d, H(t) * k), pt(F, o, t, H(t) * (k - .26)), pt(F, o, t + d, H(t) * k),
                               pt(F, o, t, H(t) * (k + .26))], 'fdb912', cerca=1))
    return r


def _llamas(c):
    """Fuego por todo el borde de arriba."""
    F, H, r = c['F'], c['H'], []
    K = 34
    alto = _nivel(c, [2.4, 3, 3.6, 4.4, 5.2])
    sube = 2 if c['n'] > 3 else 0
    for i in range(K):
        t = 2 * PI * (i + .5) / K
        if not H(t):
            continue
        o, z = c['borde'](t) + .9, H(t) + sube
        h = alto * (1, .65, .82)[i % 3]
        d = PI / K * 1.1
        ce = 4.5 + .1 * (i % 2)
        r.append(poligono([pt(F, o, t - d, z), pt(F, o, t + d, z), pt(F, o + .5, t + d * .4, z + h)], 'ff6a13', cerca=ce))
        r.append(poligono([pt(F, o + .2, t - d * .6, z), pt(F, o + .2, t + d * .5, z),
                           pt(F, o + .4, t - d * .3, z + h * .65)], 'ffd21f', cerca=ce + .3))
    return r


def _kebab(c):
    """La varilla de kebab gigante: capas de carne en cono, atrás a la derecha."""
    k = _nivel(c, [.5, .62, .75, .9, 1.0])
    x, y = c['F'][0] + c['o'] + 1, c['F'][1] + c['o'] - 6
    if c['n'] == 1:
        x, y = 30, 15
    r = con_cerca(caja(x, y, 9 * k, 9 * k, 0, 2 * k, hx('b8bec6'), te=hx('dde2e8')), 2)
    r += con_cerca(caja(x, y, k, k, 2 * k, 32 * k, hx('cfd5dc')), 4)
    L, K = 10, 8
    tonos = ('8a4a22', 'a65c2a', '6f3717', 'b96f33')
    for j in range(K):
        z0, z1 = (6 + 2.7 * j) * k, (6 + 2.7 * (j + 1)) * k
        ra, rb = (2.0 + .42 * j) * k, (2.95 + .42 * j) * k
        for i in range(L):
            a, b = 2 * PI * i / L, 2 * PI * (i + 1) / L
            r.append(cara([(x + ra * math.cos(a), y + ra * math.sin(a), z0), (x + ra * math.cos(b), y + ra * math.sin(b), z0),
                           (x + rb * math.cos(b), y + rb * math.sin(b), z1), (x + rb * math.cos(a), y + rb * math.sin(a), z1)],
                          hx(tonos[(j + (i % 3 == 0)) % 4]), cerca=5 + j * .1))
    r.append(_disco(x, y, z1, rb, 'c58043', 7, lados=L, plano='xy'))
    r += con_cerca(caja(x, y, 1.2 * k, 1.2 * k, z1, 5 * k, hx('cfd5dc')), 8)
    r.append(_disco(x, y - .7 * k, z1 + 6 * k, 1.8 * k, 'cfd5dc', 9))
    r.append(_disco(x, y - .8 * k, z1 + 6 * k, .9 * k, '6b1020', 10))
    return r


# ─── 9. red_madera
def _red(c):
    """Vigas de madera en X que suben por la fachada y siguen por el techo."""
    F, H, n, r = c['F'], c['H'], c['n'], []
    K = 18
    mad = 'b9772f'
    za = 2.0
    for i in range(K):
        for s in (-1, 1):
            t = 2 * PI * (i + .5) / K
            paso = s * 2 * PI / K * 1.5
            camino = [(t + paso * u, c['borde'](t + paso * u) + .5, H(t + paso * u) * u) for u in (0, .34, .67, 1)]
            d = .022
            for (a, oa, z), (b, ob, w) in zip(camino, camino[1:]):
                if H(a) and H(b):
                    r.append(poligono([pt(F, oa, a - d, z), pt(F, oa, a + d, z), pt(F, ob, b + d, w),
                                       pt(F, ob, b - d, w)], mad, cerca=1.5))
            a, b = t + paso, t + paso * 1.7
            if n > 3 and H(a) and H(b):
                onda = lambda x: 1.1 * math.sin(x * 9)
                r.append(poligono([pt(F, c['borde'](a) + 1, a - d * .7, H(a) + za + onda(a) + .2),
                                   pt(F, c['borde'](a) + 1, a + d * .7, H(a) + za + onda(a) + .2),
                                   pt(F, c['pista'] + 6, b + d * .7, H(b) + 3.6 - .4 * onda(b) + .2),
                                   pt(F, c['pista'] + 6, b - d * .7, H(b) + 3.6 - .4 * onda(b) + .2)], mad, cerca=4.5))
    return r


def _balonazo(c):
    """Balón gigante estrellado contra un palo de arco torcido, atrás a la izquierda."""
    k = _nivel(c, [.5, .65, .8, .9, 1.0])
    x, y = -(c['F'][0] + c['o']), c['F'][1] + c['o'] - 9
    if c['n'] == 1:
        x, y = -30, 15
    palo = [(x + 4 * k, 0), (x + 4 * k, 9 * k), (x + k, 15 * k), (x + 3 * k, 24 * k), (x + 13 * k, 25 * k)]
    r = []
    for (xa, za), (xb, zb) in zip(palo, palo[1:]):
        r.append(_barra((xa, y, za), (xb, y, zb), 1.5 * k, BLANCO, 6))
    for a, b in (((13, 25), (13, 2)), ((5, 25), (13, 15)), ((10, 25), (13, 21))):
        r.append(linea((x + a[0] * k, y + 2, a[1] * k), (x + b[0] * k, y + 2, b[1] * k), col=hx('e8e8ee'), cerca=5))
    bx, bz, R = x - 3.4 * k, 15.5 * k, 5 * k
    for i in range(10):
        a = 2 * PI * i / 10 + .2
        u, v = math.cos(a), math.sin(a)
        lejos = R * (1.75 if i % 2 else 1.45)
        r.append(poligono([(x + 1.6 * k - v, y - .2, bz + u), (x + 1.6 * k + u * lejos, y - .2, bz + v * lejos),
                           (x + 1.6 * k + v, y - .2, bz - u)], 'ffd21f', cerca=6.5))
    r += globo(bx, y - 1, bz, R, ('ffffff',) * 5, gajos=12, pisos=6, cerca=7)
    for dx, dz, s in ((0, 0, 1.8), (-3.4, 2.2, 1), (3, 2.6, 1), (-2.4, -3.2, 1), (2.8, -2.8, 1)):
        r.append(_disco(bx + dx * k, y - 1 - R - .2, bz + dz * k, s * k, '16161c', 11, lados=5))
    return r


# ─── 10. hojas
def _hojas_blancas(c):
    """Veinticuatro hojas de membrana que se abomban y se cierran en punta."""
    F, H, r = c['F'], c['H'], []
    punta = _nivel(c, [2, 2.5, 4, 5.5, 5.5])
    for i in range(24):
        t = 2 * PI * i / 24 + PI / 24
        if not H(t):
            continue
        o, h = c['borde'](t), H(t)
        perfil = [(.6, .3, .06), (3.0, h * .3, .1), (3.3, h * .65, .097), (1.4, h + 1.2, .07),
                  (-_nivel(c, [1, 1.5, 3, 4.5, 4.5]), h + punta, 0)]
        for j in range(4):
            (da, za, wa), (db, zb, wb) = perfil[j], perfil[j + 1]
            q = [pt(F, o + da, t - wa, za), pt(F, o + da, t + wa, za), pt(F, o + db, t + wb, zb),
                 pt(F, o + db, t - wb, zb)]
            r.append(poligono(q[:3] if j == 3 else q, ('e4e4ea', 'f7f7fa', 'ffffff', 'ffffff')[j], f=i / 24,
                              cerca=(1.5, 1.8, 2.5, 4)[j]))
        r.append(linea(pt(F, o + .7, t, .3), pt(F, o + 3.2, t, h * .3), col=hx('b9bcc6'), cerca=2.1))
        r.append(linea(pt(F, o + 3.2, t, h * .3), pt(F, o + 3.5, t, h * .65), col=hx('b9bcc6'), cerca=2.8))
    return r


def _charcos(c):
    """Charcos azules alrededor con dos patitos."""
    F, o, r = c['F'], c['o'], []
    ex, ey = F[0] + o, F[1] + o
    for x, y, a, b in ((-ex, -ey + 6, 6.5, 7), (ex, -ey + 7, 6.5, 7.5), (-ex - 1, 9, 5, 8), (ex + 1, 12, 5, 7),
                       (-12, -ey - 2, 8, 3), (17, -ey - 1, 7, 3)):
        p = [(x + a * math.cos(2 * PI * i / 14) * (1 + .18 * math.sin(i * 2.3)),
              y + b * math.sin(2 * PI * i / 14) * (1 + .18 * math.cos(i * 1.7)), .1) for i in range(14)]
        r.append(poligono(p, '3f8fd0', cerca=-60))
        r.append(_disco(x - a * .25, y, .15, min(a, b) * .35, '7fc0ee', -59, plano='xy'))
    k = _nivel(c, [.7, .8, .95, 1.15, 1.3])
    for s in (-1, 1):
        x, y = s * ex, -ey + 5
        if c['n'] == 1:
            x, y = s * 24, 10
        p = lambda u, v, d=0: (x - s * u * k, y - d, v * k)
        r.append(poligono([p(*q) for q in ((-4.4, 4.8), (-2.6, 3), (1, 3.4), (3, 2.4), (2.4, .6), (0, .2), (-2.6, .7))],
                          'ffd21f', cerca=3))
        r.append(_disco(*p(2.2, 4.8, .2), 2 * k, 'ffdf4a', 4, lados=10))
        r.append(poligono([p(3.8, 5.2, .3), p(6.2, 4.4, .3), p(3.8, 3.8, .3)], 'ff8c1a', cerca=5))
        r.append(_disco(*p(2.8, 5.5, .4), .45 * k, '111111', 6, lados=6))
        r.append(poligono([p(-2.2, 2.4, .3), p(.6, 2.6, .3), p(-.4, 1.2, .3)], 'f0b400', cerca=4))
    return r


CLUBES = {
    'Bayer Neverkusen': 'aspirina', 'Hamburguesa SV': 'hamburguesa', 'Colonia Perfume': 'frasco',
    'Unión Sin Muro': 'cabana', 'Sankt Pirata': 'pirata', 'Sporting Sin Gyokeres': 'mosaico_verde',
    'Feyenoord de Rottendam': 'banera', 'Galatasaray Kebab': 'parrilla', 'Nice Try': 'red_madera',
    'Colorado Desteñido': 'hojas',
}

FIG = {
    'aspirina': (23.5, 18.8, 2.05), 'hamburguesa': (23.5, 18, 2.4), 'frasco': (23, 17.5, 8), 'cabana': (23, 17, 9),
    'pirata': (23, 17.5, 8), 'mosaico_verde': (23, 17.5, 4), 'banera': (23, 17.5, 3.6), 'parrilla': (23.5, 18, 3.5),
    'red_madera': (23.5, 18.5, 2.6), 'hojas': (23.5, 18, 2.3),
}

_DOS = [(0, 5.5, .6, 5.5), (5.8, 11.5, 6.8, 13)]
_AB = (('a', 'b', 4), ('a', 'b', 8))


def _sin_esquinas(t):
    return abs(abs(math.atan2(math.sin(t), math.cos(t))) - PI / 2) < .9 or abs(math.sin(t)) < .47


def _nada(t):
    return False


CUENCOS = {
    'aspirina': dict(pisos=_DOS, asientos=_AB, muro='#c9ced6', v=(2, 3), x=[_plato, _aspirina], saliente=.6,
                     cerca_letras=7, letras=(.2, .68)),
    'hamburguesa': dict(pisos=_DOS, asientos=(('b', 'a', 4), ('b', 'a', 8)), muro='#6e3418', x=[_capas, _pan],
                        saliente=4.2, cerca_letras=7, letras=(.16, .56)),
    'frasco': dict(pisos=_DOS, asientos=_AB, muro='#b7bcc6', v=(3, 3), x=[_torres_luz, _perfume],
                   techo=dict(c='#eef1f4', dentro=6, za=2), cerca_letras=6, saliente=.6),
    'cabana': dict(pisos=[(0, 6.5, .6, 6)], asientos=(('a', 'b', 4),), muro='#8a5a33', v=(2, 1),
                   x=[_techos_madera, _cabana, _bosque], saliente=1.6, cerca_letras=4.5, letras=(.14, .8)),
    'pirata': dict(pisos=[(0, 5.5, .6, 5.5, _sin_esquinas), (5.8, 11.5, 6.8, 13, _sin_esquinas)], asientos=_AB,
                   muro='#a0503a', v=(2, 3), x=[_mastiles, _bandera, _proa], saliente=.4, cerca_letras=6),
    'mosaico_verde': dict(pisos=_DOS, asientos=_AB, muro='#00804a', muro_en=_nada, x=[_azulejos, _mastiles_verdes],
                          techo=dict(c='#f7f7f4', dentro=6, za=2), saliente=.8, cerca_letras=7, letras=(.25, .66)),
    'banera': dict(pisos=_DOS, asientos=_AB, muro='#ffffff', muro_en=_nada,
                   x=[_porcelana, _patas, _grifo, _burbujas], saliente=4.0, cerca_letras=9, letras=(.3, .7)),
    'parrilla': dict(pisos=_DOS, asientos=_AB, muro='#c8102e', x=[_rombos, _llamas, _kebab],
                     techo=dict(c='#4a3a3c', viga='#2c2224', dentro=6.5, za=2, zd=1.2), saliente=1.0,
                     cerca_letras=7, letras=(.2, .66)),
    'red_madera': dict(pisos=_DOS, asientos=_AB, muro='#d5e6f5', x=[_red, _balonazo],
                       techo=dict(c='#e3f1fc', dentro=6, za=2, onda=(9, 1.1), franjas=True, viga='#b9772f'),
                       saliente=1.2, cerca_letras=8, letras=(.2, .66)),
    'hojas': dict(pisos=_DOS, asientos=_AB, muro='#d50000', x=[_hojas_blancas, _charcos], saliente=3.9,
                  cerca_letras=9, letras=(.22, .64)),
}

TITULOS = {
    'aspirina': 'Arena Movediza: plato volador encima y una aspirina para el dolor de cabeza',
    'hamburguesa': 'Volksparque Con Queso: pan, carne, lechuga y la grada chorreando cheddar',
    'frasco': 'Estadio Agotado: cuatro torres de luz y un frasco que huele desde la autopista',
    'cabana': 'La Vieja Cabaña: troncos, pinos y una chimenea que humea en el descuento',
    'pirata': 'Millerntor al Abordaje: ladrillo, velas negras y el rival caminando por la tabla',
    'mosaico_verde': 'Alvalade Sin Goles: azulejos de baño por fuera y sequía por dentro',
    'banera': 'La Bañera de Rotterdam: porcelana fina, grifo de oro y nadie cierra la llave',
    'parrilla': 'Infierno a la Parrilla: fuego en el techo y kebab para toda la tribuna',
    'red_madera': 'Arena Buen Intento: vigas cruzadas, techo de olas y un balonazo al palo',
    'hojas': 'Beira-Charco: hojas blancas, rojo desteñido y dos patos de socios',
}

NIVELES = {
    'aspirina': ('Media pastilla', 'La caja de aspirinas', 'El platillo asoma', 'Plato de acero y cristal',
                 'Arena Movediza sin receta'),
    'hamburguesa': ('El puesto de perros', 'Hamburguesa sencilla', 'Con queso', 'Doble carne y ajonjolí',
                    'Volksparque Con Todo'),
    'frasco': ('La muestra gratis', 'Agua de colonia', 'Las torres se prenden', 'Perfume de marca',
               'Estadio Agotado en tamaño familiar'),
    'cabana': ('El refugio del leñador', 'Tablones entre pinos', 'La casa crece', 'Cabaña con chimenea',
               'La Vieja Cabaña de gala'),
    'pirata': ('La balsa', 'El bote con bandera', 'El bergantín', 'El galeón de ladrillo',
               'Millerntor al Abordaje'),
    'mosaico_verde': ('El baño de la casa', 'Azulejos sueltos', 'Mosaico y mástiles', 'El techo colgado',
                      'Alvalade Sin Goles y sin grietas'),
    'banera': ('El balde', 'La tina del patio', 'Bañera con patas', 'Grifo de oro', 'La Bañera de Rotterdam'),
    'parrilla': ('El asador de la esquina', 'Brasas encendidas', 'La parrilla crece', 'Fuego por todo el techo',
                 'Infierno a la Parrilla'),
    'red_madera': ('Cuatro tablas', 'La primera equis', 'Red de carpintero', 'Techo de olas',
                   'Arena Buen Intento (casi entra)'),
    'hojas': ('El charco', 'Las primeras hojas', 'Flor de membrana', 'Corona blanca', 'Beira-Charco en flor'),
}
