# -*- coding: utf-8 -*-
"""ALPHA FOOTBALL — Diez estadios más (tanda a)."""
import math

from alpha_football.ui import estadio_piezas as P
from alpha_football.ui.estadio_piezas import (N, PI, _arco, _vuelta, caja, cara, hx, linea, pt)
from alpha_football.ui.estadio_piezas_mas import casa, con_cerca, globo, palabra, poligono

CLUBES, FIG, CUENCOS, TITULOS, NIVELES = {}, {}, {}, {}, {}


def _estadio(club, clave, fig, fila, titulo, niveles):
    CLUBES[club], FIG[clave], CUENCOS[clave], TITULOS[clave], NIVELES[clave] = clave, fig, fila, titulo, niveles


def _esc(n):
    """Tamaño de los adornos grandes según el nivel."""
    return (.4, .55, .72, .88, 1.0)[n - 1]


def _laterales(t):
    return abs(math.sin(t)) > .72


def _bola(x, y, z, rx, ry, rz, col, cerca, gajos=10, pisos=6):
    """Esfera estirada."""
    r = globo(x, y, z, 1, [col], gajos, pisos, cerca)
    for q in r:
        q['p'] = [(x + (a - x) * rx, y + (b - y) * ry, z + (c - z) * rz) for a, b, c in q['p']]
    return r


def _mira(x0, x1, y, z0, z1, col, cerca):
    """Rectángulo que mira al frente (solo se ve desde adelante)."""
    return cara([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], hx(col), .7, cerca=cerca)


def _disco(x, y, z, r, col, cerca, lados=10):
    """Círculo que mira al frente."""
    p = [(x + r * math.cos(2 * PI * i / lados), y, z + r * math.sin(2 * PI * i / lados)) for i in range(lados)]
    return cara(p, hx(col), .7, cerca=cerca)


# ─── 1. La Cerámica Rota
def _azulejos(c):
    """Damero de azulejos con algunos caídos."""
    F, H, r = c['F'], c['H'], []
    filas = 2 if c['n'] < 3 else 4
    tonos = (hx('ffd21f'), hx('f4ae10'), hx('fff0c2'))
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        o, h = c['borde'](m) + .15, H(m)
        if not h:
            continue
        for j in range(filas):
            if (i * 7 + j * 13) % 23 < 2:
                continue
            a, b = h * j / filas, h * (j + 1) / filas
            r.append(cara([pt(F, o, t, a), pt(F, o, u, a), pt(F, o, u, b), pt(F, o, t, b)],
                          tonos[2] if (i + j) % 4 == 3 else tonos[(i + j) % 2], i / N, cerca=.6))
    return r


def _submarino(c):
    """Submarino amarillo gordo, posado en el suelo, con torreta alta y periscopio."""
    n = c['n']
    if n == 1:
        return []
    k = _esc(n) * 1.1
    x, y = 32.5, -(c['F'][1] + c['o'] + 2.6)
    z = 4.6 * k
    r = _bola(x, y, z, 9 * k, 3.6 * k, 4.6 * k, 'ffdd00', 8, 12, 8)
    r += con_cerca(caja(x - 1 * k, y, 6 * k, 4 * k, z + 3.6 * k, 6 * k, hx('ffb800'), te=hx('ffdd00')), 9)
    r += con_cerca(caja(x - 1 * k, y, 6.8 * k, 4.6 * k, z + 9.6 * k, .8 * k, hx('7a4a12')), 9.2)
    r += con_cerca(caja(x - 2 * k, y, 1.2 * k, 1.2 * k, z + 10.4 * k, 6 * k, hx('6d7684')), 9.4)
    r += con_cerca(caja(x - .6 * k, y, 4 * k, 1.4 * k, z + 16 * k, 1.6 * k, hx('6d7684')), 9.6)
    r.append(_disco(x + 1.2 * k, y - .8 * k, z + 16.8 * k, .65 * k, 'bfe6ff', 11))
    r.append(_disco(x - 1 * k, y - 2.1 * k, z + 6.6 * k, 1.2 * k, 'bfe6ff', 11))
    for dx in (-4.6, -.4, 3.8):
        r.append(_disco(x + dx * k, y - 3.8 * k, z, 1.75 * k, '7a4a12', 11))
        r.append(_disco(x + dx * k, y - 3.9 * k, z, 1.25 * k, 'bfe6ff', 11.5))
    r.append(poligono([(x - 8 * k, y, z), (x - 11 * k, y, z + 4 * k), (x - 11 * k, y, z - 3.8 * k)], 'd8271c', cerca=7))
    return r


_estadio('Submarino Oxidado', 'azulejo', (23, 17.5, 8),
         dict(pisos=P._MEDIO, asientos=(('a', 'b', 4), ('b', 'a', 4)), muro=lambda cl: hx('6e2b1f'),
              x=[_azulejos, _submarino], saliente=.8, cerca_letras=7, letras=(.24, .66),
              techo=dict(c='#f3ead2', donde=lambda t: math.sin(t) > -.3, dentro=6.5, za=2.2)),
         'La Cerámica Rota: azulejos que se caen y un submarino aparcado',
         ('El Baño del Barrio', 'Azulejos de Oferta', 'La Alicatada', 'La Cerámica con Goteras',
          'La Cerámica Rota de Lujo'))


# ─── 2. Vallecas sin Fondo
def _vallecas_t(t):
    return math.cos(t) <= .72


def _edificios(c):
    """En el lado sin tribuna: muro con franja roja y tres bloques de pisos con balcones."""
    n = c['n']
    k = (.45, .6, .75, .9, 1.0)[n - 1]
    xm = c['F'][0] + (6 if n == 2 else 1.2)
    largo = 17.0
    r = con_cerca(caja(xm, 0, .8, largo * 2, 0, 6.5 * k, hx('f5f3ee')), .5)
    for x, orden in ((xm - .5, -1), (xm + .5, 1)):
        p = [(x, 16, .1), (x, 5, .1), (x, -16, 6.5 * k), (x, -5, 6.5 * k)]
        r.append(cara(p[::orden * -1], hx('e0141c'), .8, cerca=4))
    for y, h, col in ((-12, 17, 'e8b27d'), (0, 27, 'c86a4f'), (12, 21, 'e9d9a3')):
        h *= k
        x = c['F'][0] + 11
        pisos = max(2, int(h / 3.6))
        q = caja(x, y, 7, 10.6, 0, h, hx(col), v=(3, pisos), te=hx('9a8f86'))
        q += caja(x, y, 3, 4, h, 1.4, hx('b9b2a8'))
        r += con_cerca(q, 1)
        if n > 2:
            for j in range(1, pisos):
                z = h * j / pisos
                for dy in (-2.7, 2.7):
                    r += con_cerca(caja(x - 4, y + dy, 1.4, 3.6, z, .35, hx('5a5f68'), te=hx('d9d6d0')), 2)
                    r.append(linea((x - 4.7, y + dy - 1.8, z + 1.3), (x - 4.7, y + dy + 1.8, z + 1.3),
                                   col=hx('33363d'), cerca=2.4))
    return r


def _franja_frente(c):
    """La franja roja en diagonal sobre la fachada del frente, detrás del nombre."""
    if c['n'] == 1:
        return []
    F, H, r = c['F'], c['H'], []
    a, b, K = -2.35, -.8, 14
    for i in range(K):
        t, u = a + (b - a) * i / K, a + (b - a) * (i + 1) / K
        q = []
        for ang, sube in ((t, i / K), (u, (i + 1) / K)):
            h, o = H(ang), c['borde'](ang) + .25
            q.append((pt(F, o, ang, h * .68 * (1 - sube)), pt(F, o, ang, h * (.68 * (1 - sube) + .32))))
        r.append(cara([q[0][0], q[1][0], q[1][1], q[0][1]], hx('e0141c'), i / K, dos=1, cerca=2))
    return r


_estadio('Rayo Vallecansado', 'vallecas', (23, 17.5, 8),
         dict(pisos=[(*q, _vallecas_t) for q in P._MEDIO], asientos=(('#e0141c', '#ffffff', 3), ('#ffffff', '#e0141c', 3)),
              muro=lambda cl: hx('f4f2ee'), x=[_edificios, _franja_frente]),
         'Vallecas sin Fondo: tres tribunas y los vecinos viendo gratis desde el balcón',
         ('El Solar del Barrio', 'La Tapia Pintada', 'Vallecas con Vecinos', 'El Balcón Preferente',
          'Vallecas sin Fondo de Gala'))


# ─── 3. Falmer Calculadora
def _arcos_calc(c):
    """Dos arcos blancos sobre los laterales, con tirantes hasta el techo."""
    F, H, n = c['F'], c['H'], c['n']
    if n < 3:
        return []
    r = []
    alto = {3: 6, 4: 9, 5: 11}[n]
    x, y = F[0] + c['o'] - 3, F[1] + c['o'] - 2
    z = H(PI / 2) + 2
    for s, a in ((1, alto), (-1, alto * .75)):
        r += _arco((-x, s * y, z * .55), (x, s * y, z * .55), a + z * .45, hx('f4f7fb'), 1.5, 18, cerca=6)
        for i in range(1, 8):
            u = i / 8
            zz = z * .55 + (a + z * .45) * 4 * u * (1 - u)
            r.append(linea((-x + 2 * x * u, s * y, zz), (-x + 2 * x * u, s * y, z), col=hx('cfd6e0'), cerca=5.5))
    return r


def _calculadora(c):
    """El marcador: una calculadora gigante en la esquina."""
    n = c['n']
    if n == 1:
        return []
    k = _esc(n)
    x, y = c['F'][0] + c['o'] + 1 - 3 * k, c['F'][1] + c['o'] * .55
    w, h, z = 14 * k, 22 * k, 8 * k
    r = []
    for s in (-1, 1):
        r += con_cerca(caja(x + s * w * .3, y, .9, .9, 0, z, hx('7d8590')), 6)
    r += con_cerca(caja(x, y, w, 2, z, h, hx('2b2f3a'), te=hx('4a505e')), 7)
    yf = y - 1.1
    r.append(_mira(x - w * .4, x + w * .4, yf, z + h * .7, z + h * .92, '9fe870', 11))
    r += con_cerca(palabra('8008', x, yf - .1, z + h * .73, h * .15, c['ancho'], col=hx('14361a')), 12)
    colores = ('e8e8ec', 'e8e8ec', 'e8e8ec', 'ff9f1c')
    for j in range(4):
        for i in range(4):
            a = x - w * .4 + i * w * .215
            b = z + h * (.06 + j * .15)
            col = 'e5383b' if (i, j) == (3, 3) else '3aa0ff' if (i, j) == (3, 0) else colores[i]
            r.append(_mira(a, a + w * .15, yf, b, b + h * .1, col, 14))
    return r


_estadio('Brighton Algoritmo', 'calculadora', (23.5, 18, 4.5),
         dict(pisos=[(0, 5, .6, 5.5), (5.3, 11, 6.6, 13.5, _laterales)], asientos=(('a', 'b', 3), ('a', 'b', 6)),
              muro=lambda cl: hx('dfe5ec'), v=(2, 2), x=[_arcos_calc, _calculadora], cerca_letras=5,
              techo=dict(c='#f8fafc', donde=_laterales, dentro=5.5, zd=.4, za=2.4, onda=(2, .8))),
         'Falmer Calculadora: aquí hasta los córners salen de una hoja de cálculo',
         ('La Hoja de Cálculo', 'El Ábaco de Playa', 'Falmer con Pilas', 'La Científica',
          'Falmer Calculadora Cuántica'))


# ─── 4. Kenilworth Patio
def _casas(c):
    """Casitas de ladrillo con chimenea a los lados y en las esquinas del frente."""
    F, o, n = c['F'], c['o'], c['n']
    ladr = ('b4533a', '9c3f2c', 'c4694a', 'a85a3c')
    sitios = []
    for s in (-1, 1):
        x = s * (F[0] + o + 3)
        sitios += [(x, -16 + j * 6.4, 'y') for j in range(6)]
        sitios += [(s * (24.5 + j * 5.6), -(F[1] + o + 3.2) + j * 1.4, 'x') for j in range(2)]
    if n == 1:
        sitios = [(s * (F[0] + 7), 4 + j * 7, 'y') for s in (-1, 1) for j in range(3)]
    r = []
    for i, (x, y, eje) in enumerate(sitios):
        h = (3.4, 4.2, 3.0, 3.8)[(i * 3) % 4] * (.8 + .06 * n)
        w, d = (4.6, 5.6) if eje == 'y' else (4.8, 4.4)
        r += casa(x, y, w, d, h, ladr[i % 4], techo=('4d5566', '6b4a44')[i % 2], a_lo_largo=eje, cerca=1.5)
        r += con_cerca(caja(x + (0 if eje == 'y' else 1.3), y + (1.6 if eje == 'y' else 0), 1, 1, h + 1, 3,
                            hx('8c3322'), te=hx('2a2a2a')), 2.6)
    return r


def _techitos(c):
    """Techos bajos, cada tribuna a su altura."""
    F, H, n = c['F'], c['H'], c['n']
    if n < 3:
        return []
    r = []
    for hay, sube, col in ((lambda t: math.sin(t) > .65, 3.6, 'd9dde3'), (lambda t: math.cos(t) > .72, 1.6, 'b7bec9'),
                           (lambda t: math.cos(t) < -.72, 2.8, '9aa4b4')):
        z = lambda t, s=sube: H(t) + s
        r += _vuelta(F, lambda t: c['borde'](t) - 4, z, lambda t, z=z: z(t) + .2, hx(col),
                     hay=hay, o1=lambda t: c['borde'](t) + .6, dos=1, cerca=3)
        r += _vuelta(F, lambda t: c['borde'](t) + .6, lambda t, z=z: z(t) - .8, lambda t, z=z: z(t) + .2,
                     hx('f08a1d'), hay=hay, cerca=3.2)
        for i in range(N):
            t = 2 * PI * (i + .5) / N
            if i % 3 == 0 and hay(t):
                r.append(linea(pt(F, c['borde'](t) + .3, t, H(t)), pt(F, c['borde'](t) + .3, t, z(t)), cerca=2.8))
    return r


_estadio('Luton Towner', 'patio', (23, 17.5, 8),
         dict(pisos=[(0, 3.6, .6, 4.2), (3.9, 7, 4.8, 8)], asientos=(('a', 'b', 4), ('a', '#ffffff', 5)),
              muro=lambda cl: hx('8f4534'), v=(1, 2), x=[_techitos, _casas], saliente=.4, cerca_letras=5,
              letras=(.2, .75)),
         'Kenilworth Patio: se entra por la sala de la señora Margaret',
         ('El Patio de la Abuela', 'Entre Tendederos', 'Kenilworth con Vecinas', 'La Cuadra Techada',
          'Kenilworth Patio Premium'))


# ─── 5. Hipódromo de Cine
def _cerro(c):
    """El cerro seco con las letras gigantes."""
    n = c['n']
    k = (.5, .65, .8, .93, 1.0)[n - 1]
    y, h = 30.0, 32 * k
    xs = (-42, -37, -31, -24, -16, -6, 5, 16, 24, 31, 37, 42)
    zs = (0, .3, .58, .8, .93, .9, 1.0, .91, .78, .55, .28, 0)
    r = []
    for i in range(len(xs) - 1):
        a, b = xs[i] * (.6 + .4 * k), xs[i + 1] * (.6 + .4 * k)
        col = ('98a35a', 'a2a85f')[i % 2]
        r.append(poligono([(a, y, 0), (b, y, 0), (b, y + 4, h * zs[i + 1]), (a, y + 4, h * zs[i])], col, cerca=-12))
    for x, z in ((-30, .3), (-19, .2), (24, .25), (33, .4), (-24, .75), (27, .72)):
        r.append(poligono([(x * k - 1.5, y - .5, z * h), (x * k + 1.5, y - .5, z * h), (x * k, y, z * h + 2.4)],
                          '4f6b34', cerca=-6))
    alto = 7.2 * k
    letras_ = palabra('WREXHAM', 0, y - 1, h * .66, alto, c['ancho'], cerca=2)
    ancho = letras_[-1]['p'][1][0] - letras_[0]['p'][0][0]
    s = min(1.0, 54 * k / ancho)
    for q in letras_:
        q['p'] = [(px * s, py, pz) for px, py, pz in q['p']]
        r.append(linea((q['p'][0][0] + .8, y - .9, h * .66), (q['p'][0][0] + .8, y, h * .5), col=hx('5b5b5b'),
                       cerca=1))
    return r + letras_


def _alfombra(c):
    """Alfombra roja con su estrella y dos reflectores de estreno."""
    F, n = c['F'], c['n']
    if n == 1:
        return []
    y0 = -(F[1] + c['o'] + .5)
    y1 = max(-35.0, y0 - 11)
    r = [poligono([(-5, y0, .1), (5, y0, .1), (6.5, y1, .1), (-6.5, y1, .1)], 'c4101c', cerca=-55)]
    ym = (y0 + y1) / 2
    R = min(4.2, (y0 - y1) * .48)
    estrella = [(math.cos(PI / 2 + i * PI / 5) * R * (1 if i % 2 == 0 else .42),
                 ym + math.sin(PI / 2 + i * PI / 5) * R * (1 if i % 2 == 0 else .42), .2) for i in range(10)]
    r.append(poligono(estrella, 'ffd23f', cerca=-50))
    k = _esc(n)
    for s in (-1, 1):
        x, y = s * (F[0] + c['o'] - 1), y0 - 1.5
        r.append(poligono([(x, y, 3), (x + s * 3, y, 30 * k), (x + s * 8.5, y, 27 * k)], 'fff3a8', cerca=1))
        r += con_cerca(caja(x, y, 3.4, 2.6, 0, 3, hx('3c4049'), te=hx('fff6c2')), 3)
    return r


_estadio('Wrexham Hollywood', 'cine', (23.5, 18, 3.6),
         dict(pisos=P._MEDIO, asientos=(('a', '#ffffff', 3), ('a', 'b', 5)), muro=lambda cl: hx('8e1b22'),
              x=[_cerro, _alfombra], cerca_letras=5,
              techo=dict(c='#f1eee8', donde=lambda t: math.sin(t) > .5 or abs(math.cos(t)) > .9, dentro=6.5,
                         za=1.8, zd=1.0)),
         'Hipódromo de Cine: galés de toda la vida, con guion de Hollywood',
         ('El Corral del Dragón', 'Casting de Barrio', 'Temporada Uno', 'La Superproducción',
          'Hipódromo de Cine y Óscar'))


# ─── 6. Dall'Ara Embutida
def _porticos(c):
    """Fila de arcos de medio punto alrededor."""
    F, H, r = c['F'], c['H'], []
    K = 30
    for i in range(K):
        t = 2 * PI * (i + .5) / K
        h = H(t)
        if not h:
            continue
        o, w = c['borde'](t) + .25, PI / K * .66
        base = h * .36
        rad_ = h * .2
        p = [pt(F, o, t - w, .2), pt(F, o, t + w, .2)]
        p += [pt(F, o, t + w * math.cos(PI * j / 6), base + rad_ * math.sin(PI * j / 6)) for j in range(7)]
        r.append(cara(p, hx('2a1210'), i / K, cerca=3.2))
    if c['n'] > 1:
        r += _vuelta(F, lambda t: c['borde'](t) + .4, lambda t: H(t) * .92, lambda t: H(t) * 1.04, hx('e8d3b0'),
                     cerca=1)
    return r


def _torre_mortadela(c):
    """La torre de ladrillo con su arco y la mortadela en la punta."""
    n = c['n']
    k = _esc(n)
    h = (11, 14, 18, 24, 27.5)[n - 1]
    x, y = c['F'][0] + c['o'] + 3, -3.0
    a = 7 * (.6 + .4 * k)
    ladr = hx('b3452f')
    r = caja(x, y, a, a, 0, h, ladr, te=hx('8c3322'))
    r += caja(x, y, a + 1, a + 1, h - 1.6 * k, 1.6 * k, hx('e8d3b0'), te=hx('c9b08a'))
    r = con_cerca(r, 3)
    arco = [(x - a * .3, y - a / 2 - .1, 0), (x + a * .3, y - a / 2 - .1, 0)]
    arco += [(x + a * .3 * math.cos(PI * j / 8), y - a / 2 - .1, h * .38 + a * .3 * math.sin(PI * j / 8))
             for j in range(9)]
    r.append(cara(arco, hx('2a1210'), .7, cerca=6))
    r.append(_mira(x - a * .12, x + a * .12, y - a / 2 - .1, h * .65, h * .8, '2a1210', 6))
    R = 4.2 * k
    zc, yf = h + R, y - a * .55
    aro = [(x + R * math.cos(2 * PI * i / 14), h + R + R * math.sin(2 * PI * i / 14)) for i in range(14)]
    for i in range(14):
        (xa, za), (xb, zb) = aro[i], aro[(i + 1) % 14]
        r.append(cara([(xb, yf, zb), (xa, yf, za), (xa, yf + a * 1.1, za), (xb, yf + a * 1.1, zb)], hx('c9566a'),
                      .8, cerca=6, dos=0))
    r.append(_disco(x, yf - .05, zc, R, 'ff9db0', 8, 14))
    for dx, dz, s in ((-.45, .3, .16), (.25, .5, .13), (.5, -.15, .15), (-.1, -.05, .11), (-.35, -.45, .12),
                      (.2, -.55, .14)):
        r.append(_disco(x + dx * R, yf - .1, zc + dz * R, s * R, 'fff6f2', 9, 8))
    return r


_estadio('Bologna Mortadela', 'portico', (23, 17.5, 7),
         dict(pisos=P._MEDIO, asientos=(('a', 'b', 3), ('b', 'a', 3)), muro=lambda cl: hx('b3452f'),
              x=[_porticos, _torre_mortadela], letras=(.62, .98), saliente=1.2, cerca_letras=7,
              techo=dict(c='#e9e4da', donde=lambda t: math.sin(t) > .6, dentro=5.5, za=2.4)),
         "Dall'Ara Embutida: pórticos de ladrillo y una mortadela de vigía",
         ('La Charcutería', 'El Pórtico del Fiambre', "Dall'Ara en Lonchas", 'La Torre del Embutido',
          "Dall'Ara Embutida Gran Reserva"))


# ─── 7. San Nicola Horneado
def _petalo(t):
    return int((t % (2 * PI)) / (2 * PI) * 60 + 1e-6) % 60 % 3 != 2


def _viseras(c):
    """Una visera blanca triangular sobre cada pétalo."""
    F, H, n = c['F'], c['H'], c['n']
    if n < 4:
        return []
    r = []
    paso = 2 * PI / 60
    for i in range(20):
        a, b = 3 * i * paso, (3 * i + 2) * paso
        m = (a + b) / 2
        z, o = H(m), c['borde'](m)
        p, q = pt(F, o + 1.2, a, z + 2.2), pt(F, o + 1.2, b, z + 2.2)
        punta = pt(F, o - 4.5, m, z + 4.4)
        r.append(cara([p, q, punta], hx('ffffff'), i / 20, dos=1, cerca=3))
        r.append(linea(pt(F, o, m, z), pt(F, o + 1.2, m, z + 2.2), col=hx('b8bec8'), cerca=2.5))
        r.append(linea(punta, pt(F, o + 1.2, m, z + 2.2), col=hx('b8bec8'), cerca=4))
    return r


_estadio('Bari Focaccia', 'petalos', (23, 18, 2.3),
         dict(pisos=[(0, 6, .6, 6.2), (6.4, 13, 7.8, 14.5, _petalo)], asientos=(('a', 'b', 30), ('a', 'b', 3)),
              muro=lambda cl: hx('e3c38d'), x=[_viseras], letras=(.1, .38), saliente=1.6, cerca_letras=8),
         'San Nicola Horneado: veinte porciones de focaccia recién salidas del horno',
         ('La Panadería', 'Masa en Reposo', 'San Nicola al Horno', 'Veinte Porciones',
          'San Nicola Horneado con Tomate'))


# ─── 8. Penzo a Remo
def _andamio(c):
    """Postes y diagonales a la vista, tablones por debajo y la pancarta del frente."""
    F, H, n = c['F'], c['H'], c['n']
    r, K = [], 40
    metal = hx('aeb7c2')
    for i in range(K):
        t, u = 2 * PI * i / K, 2 * PI * (i + 1) / K
        if not H(t) or not H(u):
            continue
        a, b = c['borde'](t) + .4, c['borde'](u) + .4
        r.append(linea(pt(F, a, t, 0), pt(F, a, t, H(t)), col=metal, cerca=.8))
        r.append(linea(pt(F, a, t, 0), pt(F, b, u, H(u)), col=metal, cerca=.7))
        r.append(linea(pt(F, b, u, 0), pt(F, a, t, H(t)), col=metal, cerca=.7))
        for z in (.5, 1.0):
            r.append(linea(pt(F, a, t, H(t) * z), pt(F, b, u, H(u) * z), col=metal, cerca=.9))
    r += _vuelta(F, c['pista'] + .5, .2, lambda t: H(t) - .3, hx('5a4a3c'), o1=lambda t: c['borde'](t) - .1,
                 hay=lambda t: H(t) > 0 and math.sin(t) < .3, cerca=-.5)
    if n > 1:
        r += _vuelta(F, lambda t: c['borde'](t) + .7, .5, lambda t: max(5.2, H(t) * .72), hx('1f4e5a'),
                     hay=lambda t: math.sin(t) < -.72, cerca=2)
    return r


def _gondola(x, y, largo, eje, k):
    """Góndola negra con remero y pértiga; eje 'x' o 'y'."""
    def p(a, b, z):
        return (x + a, y + b, z) if eje == 'x' else (x - b, y + a, z)
    k *= 1.25
    L, w, negro = largo / 2 * k, 1.5 * k, '17171c'
    r = []
    for s in (-1, 1):
        r.append(poligono([p(-L, 0, 2.6 * k), p(-L * .65, s * w, 1.2 * k), p(L * .65, s * w, 1.2 * k),
                           p(L, 0, 3.0 * k), p(L * .6, s * w * .4, .2), p(-L * .6, s * w * .4, .2)], negro, cerca=3))
    r.append(poligono([p(-L * .65, -w, 1.2 * k), p(L * .65, -w, 1.2 * k), p(L * .65, w, 1.2 * k),
                       p(-L * .65, w, 1.2 * k)], '8a1f1f', cerca=2.8))
    px, py, _ = p(-L * .45, 0, 0)
    r += con_cerca(caja(px, py, 1.1 * k, 1.1 * k, 1.2 * k, 2.6 * k, hx('f2f2f2')), 4)
    r += globo(px, py, 4.6 * k, .75 * k, ['f1c7a2'], 8, 4, cerca=4.5)
    r += con_cerca(caja(px, py, 1.9 * k, 1.9 * k, 5.1 * k, .35 * k, hx('e9c46a')), 4.8)
    r.append(linea(p(-L * .45, -.8 * k, 4.4 * k), p(-L * .1, -2.6 * k, .1), col=hx('b98a52'), cerca=5))
    return r


def _laguna(c):
    """Agua al frente y a la izquierda, góndolas, postes rayados y el campanile."""
    F, o, n = c['F'], c['o'], c['n']
    k = _esc(n)
    r = []
    A, B = F[0] + o, F[1] + o
    zona = [(-40, -34, 40, -B - .3), (-42, -B - .3, -A - .3, B - 2)]
    for x0, y0, x1, y1 in zona:
        nx, ny = max(1, int((x1 - x0) / 6)), max(1, int((y1 - y0) / 6))
        for i in range(nx):
            for j in range(ny):
                a, b = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                d, e = a + (x1 - x0) / nx, b + (y1 - y0) / ny
                r.append(cara([(a, b, .1), (d, b, .1), (d, e, .1), (a, e, .1)],
                              hx('2f9fae') if (i + j) % 3 else hx('57bcc6'), 0, dos=1, cerca=-60))
    if n > 1:
        r += _gondola(29, -(B + 4), 13, 'x', k)
        r += _gondola(-29, -(B + 4), 13, 'x', k)
        r += _gondola(-(A + 4), -6, 13, 'y', k)
    postes = [(23, -(B + 2.5)), (40, -(B + 2)), (-22, -(B + 3)), (-41, -(B + 1.5)), (-(A + 2.5), 6),
              (-(A + 5), 12)]
    for x, y in postes:
        for j in range(6):
            r += con_cerca(caja(x, y, .9, .9, j * .9 * k, .9 * k, hx('d5202a' if j % 2 else 'f7f7f7')), 3)
    h = (10, 14, 19, 24, 27)[n - 1]
    x, y, a = -(A + 1.5), B - 4, 5.5 * (.6 + .4 * k)
    q = caja(x, y, a, a, 0, h, hx('b0533a'), v=(1, 4))
    q += caja(x, y, a + .9, a + .9, h, .8, hx('efe9dc'))
    q += caja(x, y, a * .85, a * .85, h + .8, 3 * k, hx('efe9dc'), v=(2, 1))
    z = h + .8 + 3 * k
    base = [(x + sx * a * .55, y + sy * a * .55, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    q += [cara([base[i], base[(i + 1) % 4], (x, y, z + 6.5 * k)], hx('2e9e6b')) for i in range(4)]
    return r + con_cerca(q, 2.5)


_estadio('Venezia Inundada', 'canales', (22.5, 17, 6),
         dict(pisos=[(0, 4.5, .6, 5), (4.8, 8.5, 5.8, 10.5)], asientos=(('a', 'b', 5), ('b', 'a', 3)),
              muro_en=lambda t: False, muro='#999999', x=[_andamio, _laguna], saliente=1.0, cerca_letras=7,
              letras=(.18, .66)),
         'Penzo a Remo: andamios, góndolas y los saques de banda con salvavidas',
         ('El Muelle Mojado', 'Andamios a Flote', 'Penzo con Botas', 'La Grada Anfibia',
          'Penzo a Remo Serenísimo'))


# ─── 9. Luis II Apuesta Todo
def _arcada(c):
    """Los nueve arcos altos con teja en la cabecera izquierda."""
    F, n = c['F'], c['n']
    h = (7, 10, 13, 16, 19)[n - 1]
    ocre = hx('e0ad4f')
    o = max(c['borde'](PI) + 1.2, c['pista'] + 6)
    ts = [PI - .9 + 1.8 * i / 9 for i in range(10)]
    pies = [pt(F, o, t, 0)[:2] for t in ts]
    r = []
    for x, y in pies:
        r += con_cerca(caja(x, y, 1.1, 1.1, 0, h, ocre, te=hx('b98a34')), 2)
    for i in range(9):
        a, b = pies[i], pies[i + 1]
        arco, techo_ = [], []
        for j in range(9):
            u = j / 8
            x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            arco.append((x, y, h - 3 + 2.4 * math.sin(PI * u)))
        r.append(poligono(arco + [(*b, h + .6), (*a, h + .6)], ocre, cerca=2.5))
        p, q = pt(F, o + 1.1, ts[i], h + .4), pt(F, o + 1.4, ts[i + 1], h + .4)
        e, g = pt(F, o - 1.4, ts[i + 1], h + 2.6), pt(F, o - 1.4, ts[i], h + 2.6)
        r.append(poligono([p, q, e, g], 'c4512f' if i % 2 else 'a83f24', cerca=3.5))
    return r


def _dado(x, y, a, unos, otros, arriba):
    """Un dado: cara del frente, de la derecha y de arriba con sus puntos."""
    sitios = {1: ((0, 0),), 2: ((-1, -1), (1, 1)), 3: ((-1, -1), (0, 0), (1, 1)),
              4: ((-1, -1), (1, -1), (1, 1), (-1, 1)), 5: ((-1, -1), (1, -1), (0, 0), (1, 1), (-1, 1)),
              6: ((-1, -1), (1, -1), (-1, 0), (1, 0), (1, 1), (-1, 1))}
    r = con_cerca(caja(x, y, a, a, 0, a, hx('fbfbfb')), 3)
    d = a / 2 + .08
    caras_ = ((unos, lambda u, v: (x + u, y - d, a / 2 + v)), (otros, lambda u, v: (x + d, y + u, a / 2 + v)),
              (arriba, lambda u, v: (x + u, y + v, a + .08)))
    for num, f in caras_:
        for i, j in sitios[num]:
            p = [f(i * a * .27 + a * .11 * math.cos(k * PI / 4), j * a * .27 + a * .11 * math.sin(k * PI / 4))
                 for k in range(8)]
            r.append(cara(p, hx('111111'), .8, cerca=8))
    return r


def _dados(c):
    if c['n'] == 1:
        return []
    k = _esc(c['n'])
    return (_dado(c['F'][0] + c['o'] - 7, -(c['F'][1] + c['o'] + 1), 7 * k, 5, 3, 6) +
            _dado(c['F'][0] + c['o'] + .5, -(c['F'][1] + c['o'] - 7), 6 * k, 6, 4, 2))


_estadio('Mónaco Casino', 'casino', (23.5, 18, 2.3),
         dict(pisos=[(0, 4.5, .6, 5), (4.8, 10, 6, 12, lambda t: math.cos(t) > -.62)], pista='c4603c',
              asientos=(('a', '#ffffff', 3), ('a', '#ffffff', 3)), muro=lambda cl: hx('d99b3c'),
              x=[_arcada, _dados], saliente=3.4, cerca_letras=9,
              techo=dict(c='#c4603c', donde=lambda t: math.sin(t) > .55, dentro=6, za=2.2)),
         'Luis II Apuesta Todo: nueve arcos, dos dados y el sueldo al rojo',
         ('La Ruleta del Puerto', 'La Primera Ficha', 'Luis II Dobla', 'El Gran Casino',
          'Luis II Apuesta Todo y Gana'))


# ─── 10. La Jaulama
def _jaula(c):
    """Barrotes en la fachada y puntales en zigzag hasta el borde del techo."""
    F, H, n = c['F'], c['H'], c['n']
    r = []
    for i in range(72):
        t = 2 * PI * (i + .5) / 72
        if H(t):
            o = c['borde'](t) + .5
            r.append(linea(pt(F, o, t, 0), pt(F, o, t, H(t)), col=hx('dfe3e8'), cerca=.8))
    if n < 4:
        return r
    K = 26
    for i in range(K):
        t = 2 * PI * i / K
        pie = pt(F, c['borde'](t) + 3.2, t, 0)
        for s in (-.5, .5):
            u = t + s * 2 * PI / K
            alto = pt(F, c['borde'](u) + 4.6, u, H(u) + 2)
            r.append(cara([pie, pt(F, c['borde'](t) + 3.2, t + .022, 0),
                           pt(F, c['borde'](u) + 4.6, u + .022, H(u) + 2), alto], hx('f4f6f8'), i / K, dos=1,
                          cerca=1.6))
    return r


def _llama(c):
    """La llama gigante de perfil, con la cabeza por encima del techo."""
    n = c['n']
    k = (.42, .55, .72, .9, 1.0)[n - 1]
    x, y = c['F'][0] + c['o'] - 8, min(30.0, c['F'][1] + c['o'] + 3)
    blanco, sombra = hx('fdfbf5'), hx('d9d0bd')

    def p(a, z, dy=0.0):
        return (x + a * k, y + dy, z * k)

    def placa(puntos, col, cerca, dy=-1.6):
        return poligono([p(a, z, dy * k) for a, z in puntos], col, cerca=cerca)

    r = []
    for a in (1.5, 4, 9, 11.5):
        r += con_cerca(caja(x + a * k, y, 1.7 * k, 2 * k, 0, 13 * k, sombra), 4)
    r += _bola(x + 6.5 * k, y, 15 * k, 7.5 * k, 3.4 * k, 4.6 * k, 'fdfbf5', 5, 12, 7)
    r += con_cerca(caja(x + 1 * k, y, 3.8 * k, 3 * k, 14 * k, 15 * k, blanco), 6)
    r.append(placa([(11.5, 17), (15, 20.5), (14.5, 16), (12.5, 14.5)], 'fdfbf5', 6, 0))
    r += con_cerca(caja(x - .2 * k, y, 7 * k, 4.2 * k, 26 * k, 5.6 * k, blanco), 8)
    r += con_cerca(caja(x - 5 * k, y, 3.4 * k, 3.4 * k, 26 * k, 3.4 * k, sombra), 8.5)
    for a, punta, col, dy in ((2.4, 3.6, 'e8e1d2', .6), (.2, .6, 'fdfbf5', -2.2)):
        r.append(placa([(a - 1, 31), (a + 1.1, 31), (punta + .5, 34), (punta - .4, 36), (a - .9, 33.6)], col, 8, dy))
        r.append(placa([(a - .3, 31.6), (a + .5, 31.6), (punta, 34.4)], 'e79aa6', 9, dy - .2))
    r.append(_disco(x - 1 * k, y - 2.25 * k, 29.8 * k, .75 * k, '111111', 11, 8))
    r.append(_disco(x - 5.4 * k, y - 1.85 * k, 28.4 * k, .4 * k, '111111', 11, 6))
    r.append(linea(p(-6.6, 26.9, -1.9 * k), p(-3.4, 27.2, -1.9 * k), col=hx('111111'), cerca=11))
    return r


_estadio('Olympique Leonés', 'jaula', (23, 17.5, 3),
         dict(pisos=P._MEDIO, asientos=(('a', 'b', 4), ('a', '#ffffff', 3)), muro=lambda cl: hx('384358'),
              x=[_jaula, _llama], saliente=1.0, cerca_letras=7, letras=(.24, .66),
              techo=dict(c='#fbfcfd', dentro=6.5, vuelo=4.8, za=1.8, zd=1.6)),
         'La Jaulama: barrotes para la hinchada y una llama que no escupe gratis',
         ('El Corral de la Llama', 'La Jaulita', 'La Jaulama con Reja', 'El Zoológico Techado',
          'La Jaulama Imperial'))
