"""
ALPHA FOOTBALL — Piezas de los estadios en 3D: gradas, techos, cajas, torres, letreros y las formas de cada club.

Solo geometría (sin pygame). Unidades del mundo: la cancha mide 42 x 27,2 y el origen es el centro.
Cada pieza es un dict: p (vértices), c (color), f (orden de la obra) y lo que el dibujo necesite.
`cl` es el dict de colores del club: c = [principal, fondo, acento], b = segundo color de la tribuna, m = marca.
"""
import math

PI = math.pi
N = 60
NEGRO = (11, 11, 11)
BLANCO = (255, 255, 255)

FIG = {
    'camp': (25, 18, 2.7), 'arena': (25, 18.5, 2.6), 'bombo': (24, 17, 6),
    'general': (24.5, 17.5, 3.4), 'lamas': (25, 18.5, 4.2), 'corona': (25, 19, 2.4), 'ola': (25, 18, 3.2),
    'ladrillo': (24, 17, 8), 'kop': (24, 17, 8), 'vidrio': (25, 19, 2.5), 'muro_vidrio': (25, 18.5, 2.7),
    'amarillo': (24, 17.5, 8), 'torres': (24.5, 18, 4.5), 'aletas': (25, 18.5, 2.4), 'abierta': (26, 20, 2.3),
    'redonda': (23.5, 21, 2.05), 'mastiles': (24.5, 17.5, 6), 'pista': (26, 20, 2.2),
}


def hx(c: str) -> tuple:
    c = c.lstrip('#')
    if len(c) == 3:
        c = ''.join(x * 2 for x in c)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def rad(a, b, n, t):
    c, s = abs(math.cos(t)) / a, abs(math.sin(t)) / b
    return (c ** n + s ** n) ** (-1 / n)


def pt(F, o, t, z):
    r = rad(F[0] + o, F[1] + o, F[2], t)
    return (r * math.cos(t), r * math.sin(t), z)


def _si(t):
    return True


# ════════════════════════════════════════════════════════════ piezas
def cara(p, c, f=0.0, **k):
    d = {'p': list(p), 'c': c, 'f': f}
    d.update(k)
    return d


def caja(x, y, w, d, z, h, c, te=None, **o):
    p = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    r = []
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        r.append(cara([(*a, z), (*b, z), (*b, z + h), (*a, z + h)], c, **o))
    r.append(cara([(*q, z + h) for q in p], te or c))
    return r


def piso(F, o0, o1, z0, z1, col, hay=None, muro=None, frente=BLANCO, v=None, banda=None, base=0,
         bufandas=False, lamas=0, liso=None):
    """Un piso de gradas de (o0,z0) a (o1,z1); hay(t) dice en qué ángulos existe. z1 puede depender del ángulo."""
    r, hay = [], hay or _si
    alto = z1 if callable(z1) else (lambda t, _z=z1: _z)
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        if not hay(m):
            continue
        f = i / N
        c = col(i, m) if callable(col) else col
        za, zb = alto(t), alto(u)
        grada = [pt(F, o0, t, z0), pt(F, o0, u, z0), pt(F, o1, u, zb), pt(F, o1, t, za)]
        grada.reverse()
        r.append(cara(grada, c, f, gente=i + 1, dos=0, bufandas=bufandas))
        if z0 > base + .2:
            zf = max(0, z0 - 1.3)
            r.append(cara([pt(F, o0, u, zf), pt(F, o0, t, zf), pt(F, o0, t, z0), pt(F, o0, u, z0)], frente, f))
        if muro:
            r.append(cara([pt(F, o1, t, base), pt(F, o1, u, base), pt(F, o1, u, zb), pt(F, o1, t, za)], muro, f,
                          v=v, banda=banda, lamas=lamas, liso_muro=liso))
        if not hay(m - 2 * PI / N):
            r.append(cara([pt(F, o1, t, base), pt(F, o1, t, za), pt(F, o0, t, z0), pt(F, o0, t, base)],
                          muro or hx('ddd'), f, dos=1))
        if not hay(m + 2 * PI / N):
            r.append(cara([pt(F, o0, u, base), pt(F, o0, u, z0), pt(F, o1, u, zb), pt(F, o1, u, base)],
                          muro or hx('ddd'), f, dos=1))
    return r


def techo(F, o0, o1, z0, z1, c, hay=None, borde=BLANCO):
    """Techo en anillo. z0 (dentro) y z1 (fuera) pueden depender del ángulo (techos ondulados)."""
    r, hay = [], hay or _si
    z0f = z0 if callable(z0) else (lambda t, _z=z0: _z)
    z1f = z1 if callable(z1) else (lambda t, _z=z1: _z)
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        if not hay(m):
            continue
        col = c(i) if callable(c) else c
        r.append(cara([pt(F, o0, t, z0f(t)), pt(F, o0, u, z0f(u)), pt(F, o1, u, z1f(u)), pt(F, o1, t, z1f(t))],
                      col, i / N, dos=1, cerca=3))
        r.append(cara([pt(F, o1, t, z1f(t) - .9), pt(F, o1, u, z1f(u) - .9), pt(F, o1, u, z1f(u)),
                       pt(F, o1, t, z1f(t))], borde, i / N, cerca=3))
    return r


def linea(a, b, col=None, f=0.0, cerca=3):
    """Cable, viga o costilla: una línea con su borde negro."""
    return {'lin': 1, 'p': [a, b], 'c': col or hx('e9e6e1'), 'f': f, 'cerca': cerca}


def torre(x, y, h):
    return caja(x, y, .8, .8, 0, h, hx('cfcbc5')) + caja(x, y, 4, 1, h, 2.4, hx('fff3b8'), v=(4, 2), luz=1)


def cilindro(x, y, r, h, c, te, lados=10, cuello=None):
    res = []
    for i in range(lados):
        a, b = 2 * PI * i / lados, 2 * PI * (i + 1) / lados
        p, q = (x + r * math.cos(a), y + r * math.sin(a)), (x + r * math.cos(b), y + r * math.sin(b))
        res.append(cara([(*p, 0), (*q, 0), (*q, h), (*p, h)], c, i / lados, lamas=cuello or 6))
    res.append(cara([(x + r * math.cos(2 * PI * i / lados), y + r * math.sin(2 * PI * i / lados), h)
                     for i in range(lados)], te))
    return res


def mastil(x, y, h, c, grosor=.9):
    return caja(x, y, grosor, grosor, 0, h, c)


def medida(partes, ancho_letra):
    letras_ = [(ch, col) for t, col in partes for ch in t]
    an = [ancho_letra(ch) for ch, _ in letras_]
    return letras_, an


def letras(F, o, z0, z1, partes, ancho_letra, max_=20, lado=-1, dentro=False, cerca=4, borde=True, grada=None):
    """Letras sobre una pared: recorre x de izquierda a derecha."""
    L, an = medida(partes, ancho_letra)
    tot = sum(an)
    if not tot:
        return []
    h = (z1 - z0) * 1.32
    e = min(1.0, 2 * max_ / (tot * h))
    x = -tot * h * e / 2
    r = []

    def y(x_):
        A, B = F[0] + o, F[1] + o
        return lado * B * max(0.0, 1 - (abs(x_) / A) ** F[2]) ** (1 / F[2])

    for i, (ch, c) in enumerate(L):
        w = an[i] * h * e
        s = 1 if dentro else -lado
        a, b = x * s, (x + w) * s
        x += w
        if ch == ' ':
            continue
        m = (z0 + z1) / 2
        H = (z1 - z0) / 2 * max(.62, e)
        p = grada(a, b) if grada else [(a, y(a), m - H), (b, y(b), m - H), (b, y(b), m + H), (a, y(a), m + H)]
        r.append({'l': ch, 'c': c, 'f': .5 + a / 60, 'p': p, 'cerca': cerca, 'borde': borde})
    return r


def en_grada(F, o0, o1, z0, z1):
    def Y(x, o):
        return (F[1] + o) * max(0.0, 1 - (abs(x) / (F[0] + o)) ** F[2]) ** (1 / F[2])
    return lambda a, b: [(a, Y(a, o0), z0 + .15), (b, Y(b, o0), z0 + .15), (b, Y(b, o1), z1 + .15),
                         (a, Y(a, o1), z1 + .15)]


def letrero(F, o, z0, z1, nom, max_, ancho):
    return (letras(F, o, z0, z1, nom, ancho, max_=max_) +
            letras(F, o, z0, z1, nom, ancho, max_=max_, lado=1))


def cartel(nom, ancho, y=-24):
    m = hx('7a4a2b')
    return (caja(-9, y, .5, .5, 0, 2, m) + caja(9, y, .5, .5, 0, 2, m) + caja(0, y, 24, .6, 2, 4, NEGRO) +
            letras((300, -y + .5, 2), 0, 2.5, 5.5, nom, ancho, max_=11, borde=False))


def ciclo(colores, cada, desfase=0):
    """Franjas: `cada` sectores de cada color."""
    return lambda i, m: colores[((i + desfase) // cada) % len(colores)]


# ════════════════════════════════════════════════════════════ los tres del ejemplo
def camp(n, cl, nom, ancho):
    F = FIG['camp']
    g, a, y = cl['c']
    cem = hx('e6ddcf')
    raya = lambda i, m: g if i % 6 < 3 else a
    r = []
    if n == 1:
        r += piso(F, 0, 5, .6, 4, raya, hay=lambda t: math.sin(t) > .35, muro=cem)
    if n == 2:
        r += piso(F, 0, 7, .6, 5.5, raya, muro=cem, v=(1, 1))
    if n > 2:
        r += piso(F, 0, 6.5, .6, 4.6, raya)
        r += piso(F, 6.8, 12, 6, 10.5, lambda i, m: a if i % 10 < 5 else g,
                  muro=cem if n == 3 else None, v=(1, 3), base=0 if n == 3 else 5)
    if n > 3:
        r += piso(F, 12.2, 17, 12, 18.5 if n > 4 else 17, lambda i, m: g if i % 4 < 2 else a,
                  muro=hx('f7f5f1') if n > 4 else cem, v=(1, 4), frente=y)
    if n == 4:
        r += techo(F, 8, 17.8, 20.5, 18, hx('f3f1ec'), hay=lambda t: math.sin(t) < -.72)
    if n == 5:
        r += techo(F, 11.2, 18.5, 22, 20, lambda i: hx('ffffff') if i % 2 else hx('dfe6ee'))
    if n > 2:
        r += letras(F, 0, 0, 5, [('MÁS QUE UN MEME', y)], ancho, lado=1, dentro=True, max_=17, cerca=6,
                    grada=en_grada(F, 7.4, 11.6, 6.6, 10.2) if n > 3 else en_grada(F, 7.2, 11.6, 6.4, 10.2))
    o, z0, z1 = [(0, 0, 0), (5.4, 1.2, 2.4), (7.4, 1.6, 4.4), (12.4, 3.6, 7.6), (17.4, 8.4, 14),
                 (17.4, 8.6, 14.6)][n]
    r += letrero(F, o, z0, z1, nom, 21, ancho) if n > 1 else cartel(nom, ancho)
    return r


def arena(n, cl, nom, ancho):
    F = FIG['arena']
    R = cl['c'][0]
    cem = hx('d9d6d0')
    r = piso(F, 0, 5, .6, 3.6, lambda i, m: R if i % 8 < 6 else BLANCO,
             muro=cem if n == 1 else None, v=(1, 1) if n == 1 else None)
    if n > 1:
        r += piso(F, 5.2, 9, 4.8, 8, lambda i, m: hx('b9b6b2') if i % 10 < 8 else R,
                  muro=cem if n == 2 else None, v=(1, 2), base=0 if n == 2 else 4)
    if n > 2:
        r += piso(F, 9.2, 12.6, 9.2, 13, lambda i, m: R if i % 6 < 5 else BLANCO,
                  muro=hx('a9a59f') if n == 3 else None, v=(1, 3), base=0 if n == 3 else 8)
    P = [(13.4, .8), (15.4, 3), (16.6, 5.6), (17, 8.2), (16.6, 10.8), (15.2, 13.2), (12.8, 15), (10, 16), (7, 16.4)]
    if n > 2:
        K = 30

        def q(i, j):
            w = P[max(0, min(len(P) - 1, j))]
            return pt(F, w[0], 2 * PI * i / K, w[1])

        if n == 3:
            for i in range(K):
                for j in range(len(P) - 1):
                    d = i + .5 * (-1 if j % 2 else 1) + (.5 if j % 2 else 0)
                    r.append(linea(q(i, j), q(d, j + 1), f=i / K, cerca=2))
        else:
            for j in range(-1, len(P) - 1):
                for i in range(K):
                    s = .5 if j & 1 else 0
                    p = [q(i + s, j), q(i + s + .5, j + 1), q(i + s, j + 2), q(i + s - .5, j + 1)]
                    liso = R if (i * 7 + j * 3) % 5 == 0 else hx('fbfafa')
                    r.append(cara(p, hx('fbfafa'), i / K, rombo=(i + s, j) if n == 5 else None, liso=liso,
                                  cerca=2 if j > 4 else 1))
    o, z0, z1 = [(0, 0, 0), (5.5, 1, 2.8), (9.6, 2.4, 5.6), (17.4, 5, 9.4), (17.8, 5, 10), (17.8, 5, 10)][n]
    return r + letrero(F, o, z0, z1, nom, 22, ancho)


def bombo(n, cl, nom, ancho):
    F = FIG['bombo']
    a, _, y = cl['c']
    U = lambda t: not math.sin(t) > .62
    col = lambda k: (lambda i, m: a if (i + k) % 5 < 3 else y)
    r = []
    if n == 1:
        r += piso(F, 0, 5, .8, 5, col(0), hay=lambda t: math.cos(t) < -.72, muro=hx('c79a5e'))
    if n > 1:
        r += piso(F, 0, 3.8 if n > 2 else 5.5, .8, 5.2 if n > 2 else 7, col(0), hay=U,
                  muro=a if n == 2 else None, banda=y, v=(1, 1))
    if n > 2:
        r += piso(F, 3.4, 7, 6.8, 12, col(2), hay=U, muro=a if n == 3 else None, banda=y, v=(1, 2), frente=y,
                  base=0 if n == 3 else 6)
    if n > 3:
        r += piso(F, 6.6, 10, 13.4, 19, col(4), hay=U, muro=a, banda=y, v=(1, 4), frente=y)
        h, w = (20, 46) if n > 4 else (15.5, 47)
        r += caja(0, 20.4, w, 4, 0, h, a, palco=(15, 7) if n > 4 else (15, 5), te=hx('e9e6df'))
        if n > 4:
            for s in (-1, 1):
                r += caja(s * 25, 20.4, 5, 6, 0, 24, y, v=(2, 7), te=a)
            r += caja(0, 18.8, 46, 7, 21, .9, BLANCO)
    elif n > 1:
        r += caja(0, 19, 36, 1.2, 0, 3, BLANCO, banda=y)
    if n > 2:
        for x, yy in ((-33, 22), (33, 22)):
            r += torre(x, yy, 27 if n > 4 else 21)
    d = [None, None, (5.9, 1.6, 4.2), (7.4, 3, 7.4), (10.5, 7, 13), (10.5, 7, 13)][n]
    r += letrero(F, d[0], d[1], d[2], nom, 24, ancho) if n > 1 else cartel(nom, ancho)
    return r


# ════════════════════════════════════════════════════════════ los demás famosos y la forma general
# Anillo: un estadio de hasta tres pisos. Cada fila de la tabla solo dice en qué se distingue.
#   asientos: color de cada piso ('a' principal, 'b' segundo, 'c' acento, '#hex' fijo) y sectores por franja
#   muro: color de la fachada · v/lamas: ventanas o lamas de la fachada
#   techo: (color, dónde a nivel 4: 'lado' | 'anillo' | 'cerrado' | None)
ANILLOS = {
    'general': dict(muro='#e6ddcf', asientos=(('a', 'b', 6), ('b', 'a', 5), ('a', 'b', 3)), v=(1, 3),
                    techo=('#f3f1ec', 'lado'), torres=True),
    'lamas': dict(muro='#c4cad3', asientos=(('a', '#c9ced6', 5), ('b', 'a', 6), ('a', 'b', 4)), lamas=6,
                  techo=('#dfe3e9', 'cerrado'), pantalla=True),
    'corona': dict(muro='#d9d6d0', asientos=(('a', 'b', 4), ('a', 'b', 10), ('a', '#ffffff', 2)), v=(2, 4),
                   techo=('#fbfafa', 'anillo'), onda=(14, 1.5), alto=1.12),
    'ola': dict(muro='#cdd6de', asientos=(('a', '#ffffff', 8), ('a', '#ffffff', 8), ('b', 'a', 8)), v=(2, 3),
                techo=('#eef1f4', 'anillo'), ola=True, mastiles='cables'),
    'vidrio': dict(muro='#9fd4ea', asientos=(('a', '#ffffff', 10), ('a', '#ffffff', 10), ('a', 'b', 6)), v=(3, 4),
                   techo=('#f4f6f8', 'anillo'), hundido=True),
    'muro_vidrio': dict(muro='#a7c9dc', asientos=(('b', '#ffffff', 9), ('b', '#ffffff', 9), ('#ffffff', 'b', 3)),
                        v=(3, 4), techo=('#eef1f4', 'anillo'), cabecera='gigante'),
    'amarillo': dict(muro='#8f939a', asientos=(('b', 'a', 4), ('a', 'b', 4), ('b', 'a', 4)), v=(1, 2),
                     techo=('#c9ced6', 'anillo'), cabecera='entera', mastiles='ocho'),
    'torres': dict(muro='#b9b6b2', asientos=(('a', 'b', 5), ('a', 'b', 10), ('b', 'a', 5)), lamas=4,
                   techo=('#8f939a', 'anillo'), cilindros=True),
    'aletas': dict(muro='#8a8782', asientos=(('a', 'b', 10), ('a', '#ffffff', 10), ('a', 'b', 4)),
                   techo=('#d9d6d0', 'anillo'), aletas=True),
    'abierta': dict(muro='#e9e6df', asientos=(('a', 'b', 5), ('b', 'a', 5), ('a', 'b', 5)), v=(1, 2),
                    techo=('#f3f1ec', None), ancha=1.18),
    'redonda': dict(muro='#c9c5bd', asientos=(('a', 'b', 6), ('b', 'a', 6), ('a', 'b', 3)), v=(2, 2),
                    techo=('#fbfafa', 'anillo'), vuelo=1.3),
    'mastiles': dict(muro='#f7f5f1', asientos=(('b', '#ffffff', 3), ('#ffffff', 'b', 3), ('b', '#ffffff', 3)),
                     v=(2, 2), techo=('#2a2a2e', 'anillo'), mastiles='dos'),
    'pista': dict(muro='#b3afa7', asientos=(('a', 'b', 6), ('a', '#ffffff', 6), ('a', 'b', 4)), v=(1, 1),
                  techo=('#e6e3de', 'lado'), pista=True, montes=True, alto=.62),
}


def _color(cl, k):
    return hx(k) if k.startswith('#') else {'a': cl['c'][0], 'b': cl['b'], 'c': cl['c'][2]}[k]


def _fila(cl, fila):
    a, b, cada = fila
    a, b = _color(cl, a), _color(cl, b)
    return lambda i, m: a if i % (cada * 2) < cada else b


def anillo(forma_, n, cl, nom, ancho):
    d = ANILLOS[forma_]
    a0, b0, nn = FIG[forma_]
    F = (a0, b0, nn)
    muro = hx(d['muro'])
    madera = hx('c79a5e')
    alto = d.get('alto', 1.0)
    ancha = d.get('ancha', 1.0)
    pista = 3.2 if d.get('pista') and n > 1 else 0
    O = lambda o: o * ancha + pista
    Z = lambda z: z * alto
    fachada = dict(v=d.get('v'), lamas=d.get('lamas', 0))
    lado = lambda t: math.sin(t) > .35
    r = []
    if pista:
        r += piso(F, .2, pista - .2, .05, .05, hx('c4603f'))
        for q in r:
            q.pop('gente', None)
    cabecera = d.get('cabecera')
    cab = (lambda t: math.cos(t) < -.74) if cabecera else (lambda t: False)
    resto = lambda t: not cab(t)

    def forma_alta(z):
        if d.get('ola') and n > 3:
            return lambda t: Z(z) * (.56 + .44 * math.sin(t) ** 2)
        return Z(z)

    if n == 1:
        r += piso(F, O(0), O(5), .6, Z(4.4), _fila(cl, d['asientos'][0]), hay=lado,
                  muro=muro if forma_ != 'general' else madera)
        if d.get('aletas'):
            r += _aletas(F, O(5.1), Z(4.4), muro, lado)
        r += cartel(nom, ancho)
    else:
        solo = n == 2
        r += piso(F, O(0), O(7 if solo else 6), .6, Z(6 if solo else 4.8), _fila(cl, d['asientos'][0]),
                  muro=muro if solo else None, **(fachada if solo else {}))
        if n > 2:
            corto = n == 3
            r += piso(F, O(6.3), O(11), Z(6.2), forma_alta(10.8), _fila(cl, d['asientos'][1]),
                      hay=None if corto else resto, muro=muro if corto else None, base=0 if corto else Z(5),
                      **(fachada if corto else {}))
        if n > 3:
            z1 = 18.6 if n > 4 else 16
            r += piso(F, O(11.3), O(15.5), Z(12), forma_alta(z1), _fila(cl, d['asientos'][2]), hay=resto,
                      muro=muro, frente=cl['c'][2], **fachada)
        if cabecera and n > 3:
            gr = cl['c'][0] if cabecera == 'entera' else None
            col = gr if gr else _fila(cl, ('b', '#ffffff', 2))
            r += piso(F, O(6.3), O(14.5), Z(6.2), Z(18 if n > 4 else 16.5), col, hay=cab, muro=muro,
                      frente=cl['b'], **fachada)
        borde_o = O([0, 0, 7, 11, 15.5, 15.5][n])
        borde_z = [0, 0, 6, 10.8, 16, 18.6][n]
        if d.get('aletas') and n > 2:
            r += _aletas(F, borde_o + .1, Z(borde_z), muro)
        r += _cubierta(d, F, n, cl, borde_o, Z(borde_z), O)
        o, z0, z1 = [None, None, (7, 1.6, 4.8), (11, 3, 7.4), (15.5, 6, 11.4), (15.5, 7, 13)][n]
        r += letrero(F, O(o) + (1.1 if d.get('aletas') else .1), Z(z0) if alto > .8 else 1,
                     Z(z1) if alto > .8 else max(4.4, Z(z1)), nom, 22, ancho)
    borde = O([0, 5, 7, 11, 15.5, 15.5][n])
    if d.get('torres') and n > 2:
        for sx in (-1, 1):
            for sy in (-1, 1):
                r += torre(sx * (F[0] + borde - 3), sy * (F[1] + borde - 1), Z(27 if n > 4 else 21))
    if d.get('cilindros') and n > 2:
        r += _cilindros(F, borde, Z([0, 0, 0, 13, 20, 23][n]), cl, n)
    if d.get('mastiles') and n > 2:
        r += _mastiles(d['mastiles'], F, borde, n, cl)
    return r


def _aletas(F, o, z, muro, hay=None):
    r = []
    for i in range(44):
        t = 2 * PI * i / 44
        if hay and not hay(t):
            continue
        a, b = pt(F, o - .4, t, 0), pt(F, o + 1.3, t + .035, 0)
        r.append(cara([a, b, (b[0], b[1], z * .9), (a[0], a[1], z + .8)], hx('d9d6d0'), i / 44, dos=1, cerca=.5))
    return r


def _cubierta(d, F, n, cl, borde_o, borde_z, O):
    col, donde = d['techo']
    col = hx(col)
    if donde is None or n < 4:
        return []
    z_fuera = borde_z + 2.2
    hay = None
    o_dentro = O(8.5)
    if donde == 'lado' and n == 4:
        hay = lambda t: math.sin(t) < -.7
    if donde == 'cerrado':
        o_dentro = O(4.5)
    elif n > 4:
        o_dentro = O(8)
    o_fuera = borde_o + d.get('vuelo', .8)
    z_dentro = z_fuera + 1.8
    col_fn = col
    if n > 4:
        claro = tuple(max(0, v - 22) for v in col)
        col_fn = lambda i: col if i % 2 else claro
    if d.get('hundido'):
        z_dentro, z_fuera = borde_z - 1.2, lambda t, _z=z_fuera: _z + 1.6 * math.cos(t * 6)
    elif d.get('onda'):
        k, amp = d['onda']
        alt = z_fuera
        z_fuera = lambda t: alt + amp * math.sin(t * k)
        z_dentro = lambda t: alt + 1.8 - amp * .6 * math.sin(t * k)
    elif d.get('ola'):
        alt = z_fuera
        z_fuera = lambda t: alt * (.56 + .44 * math.sin(t) ** 2) + .8
        z_dentro = lambda t: alt * (.56 + .44 * math.sin(t) ** 2) + 1.8
    r = techo(F, o_dentro, o_fuera, z_dentro, z_fuera, col_fn, hay=hay)
    if d.get('pantalla'):
        zz = borde_z + 3.4
        for i in range(N):
            t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
            a, b = pt(F, o_dentro, t, zz), pt(F, o_dentro, u, zz)
            r.append(cara([(*a[:2], zz - 3.6), (*b[:2], zz - 3.6), b, a], hx('141a2c'), i / N, dos=1, cerca=3.6,
                          banda=cl['b'] if i % 3 else BLANCO))
    if d.get('cilindros'):
        rojo = hx('c8102e')
        zv = borde_z + 4.6
        for y_ in (-F[1] + 3, F[1] - 3):
            r += caja(0, y_, 2 * (F[0] + borde_o - 4), 1.3, zv, 1.2, rojo)
        for x_ in (-F[0] + 4, F[0] - 4):
            r += caja(x_, 0, 1.3, 2 * (F[1] + borde_o - 3), zv + .6, 1.2, rojo)
        for q in r[-20:]:
            q['cerca'] = 5
    return r


def _cilindros(F, borde, h, cl, n):
    r = []
    # once: cuatro esquinas, dos por lado largo y uno por cabecera (más el de la tribuna principal)
    for i in range(11):
        t = 2 * PI * i / 11 + PI / 2
        x, y, _ = pt(F, borde + 1.2, t, 0)
        r += cilindro(x, y, 2.5, h, hx('d5d1cb'), hx('c8102e'), cuello=max(3, int(h / 2.4)))
    return r


def _mastiles(tipo, F, borde, n, cl):
    r = []
    h = 31 if n > 4 else 26 if n > 3 else 19
    A, B = F[0] + borde, F[1] + borde
    if tipo == 'dos':
        for s in (-1, 1):
            x = s * (A + 4)
            r += mastil(x, 0, h + 4, BLANCO, 1.4)
            for y_ in (-B * .7, 0, B * .7):
                r.append(linea((x, 0, h + 4), (x - s * 9, y_, h * .72), f=.5))
        return r
    if tipo == 'ocho':
        col = hx('fde100')
        sitios = [(x, s * (B + 1.6)) for s in (-1, 1) for x in (-A * .92, -A * .68, A * .68, A * .92)]
    else:
        col = BLANCO
        sitios = [(sx * A * .86, sy * B * .92) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in sitios:
        r += mastil(x, y, h, col, 1.2)
        dx = 4 if tipo == 'ocho' else 8
        for k in (-1, 1):
            r.append(linea((x, y, h), (x * .9 + k * dx * .7, y * .62, h * .66), col=col, f=.5))
    return r


# ─── cuatro tribunas rectas (City Rojo y Pool de Higado) ───
def recta(lado, largo, o0, o1, z0, z1, col, muro, f0, K=10, bufandas=False, borde_cancha=(24, 17), **ex):
    """Una tribuna recta. lado: 'n','s' (largas) o 'o','e' (cabeceras)."""
    ax, ay = borde_cancha
    def p(u, o, z):
        x = -largo / 2 + largo * u
        if lado == 's':
            return (x, -ay - o, z)
        if lado == 'n':
            return (-x, ay + o, z)
        if lado == 'o':
            return (-ax - o, -x, z)
        return (ax + o, x, z)
    r = []
    for i in range(K):
        a, b = i / K, (i + 1) / K
        f = (f0 + i / K / 4) % 1
        c = col(i) if callable(col) else col
        g = [p(a, o0, z0), p(b, o0, z0), p(b, o1, z1), p(a, o1, z1)]
        g.reverse()
        r.append(cara(g, c, f, gente=i + 1, dos=0, bufandas=bufandas))
        r.append(cara([p(a, o1, 0), p(b, o1, 0), p(b, o1, z1), p(a, o1, z1)], muro, f, **ex))
    for u, inv in ((0, False), (1, True)):
        q = [p(u, o1, 0), p(u, o1, z1), p(u, o0, z0), p(u, o0, 0)]
        r.append(cara(q[::-1] if inv else q, muro, f0, dos=1))
    return r, p


def techo_recto(p, o0, o1, z0, z1, col, viga, K=8):
    r = []
    for i in range(K):
        a, b = i / K, (i + 1) / K
        r.append(cara([p(a, o0, z0), p(b, o0, z0), p(b, o1, z1), p(a, o1, z1)], col, a, dos=1, cerca=3))
        r.append(cara([p(a, o0, z0 - .9), p(b, o0, z0 - .9), p(b, o0, z0), p(a, o0, z0)], viga, a, dos=1, cerca=3.2))
    for i in range(K + 1):
        r.append(linea(p(i / K, o0, z0), p(i / K, o1 + 1.2, z1 + 1.6), col=viga, f=i / K, cerca=4))
    return r


def rectas(forma_, n, cl, nom, ancho):
    F = FIG[forma_]
    kop = forma_ == 'kop'
    a, b = cl['c'][0], cl['b']
    ladr = hx('9c4a36')
    gris = hx('e6e3de')
    viga = hx('c8102e')
    asientos = lambda i: a if i % 5 < 4 else b
    r = []
    ex = dict(v=(2, 2))
    if n == 1:
        t, p = recta('n', 34, 0, 5, .8, 4.6, asientos, ladr if not kop else hx('c79a5e'), 0)
        r += t + cartel(nom, ancho)
        return r
    # (fondo de la grada, alto) de cada tribuna por nivel: s = principal (frente), n, o, e
    tam = {2: {'s': (5, 5), 'n': (5, 5), 'o': (5, 5), 'e': (4, 3.5)},
           3: {'s': (7, 8), 'n': (8, 9), 'o': (7, 7.5), 'e': (6, 6)},
           4: {'s': (9, 12), 'n': (10, 14), 'o': (9, 11), 'e': (8, 10)},
           5: {'s': (11, 15), 'n': (12, 18), 'o': (10, 13), 'e': (10, 13)}}[n]
    if kop and n > 2:
        tam = dict(tam, n=(tam['n'][0] + 4, tam['n'][1] + 6), o=(tam['o'][0] + 1, tam['o'][1] + 1))
    for k, (lado, largo) in enumerate((('s', 50), ('n', 50), ('o', 34), ('e', 34))):
        prof, h = tam[lado]
        llena = kop and lado == 'o' and n > 2
        col = (lambda i: viga) if llena else asientos
        t, p = recta(lado, largo if not llena else 38, .6, .6 + prof, .8, h, col, ladr, k / 4,
                     bufandas=llena, **ex)
        r += t
        if n > 2 and (n > 3 or lado in 'sn') and not llena:
            r += techo_recto(p, .6 + prof * .35, .6 + prof + .8, h + 3.6, h + 2.4, gris, viga)
    o = .6 + tam['s'][0]
    z = tam['s'][1]
    F2 = (24 + o + .1, 17 + o + .1, 14)
    r += letrero(F2, 0, z * .2, z * .72 if n > 2 else max(4.4, z * .8), nom, 22, ancho)
    if n > 4:
        for sx in (-1, 1):
            for sy in (-1, 1):
                r += torre(sx * 38, sy * 30, 26)
    return r


# ════════════════════════════════════════════════════════════ qué club es de qué forma
ARMA = {'camp': camp, 'arena': arena, 'bombo': bombo}
ARMA.update({k: (lambda n, cl, nom, ancho, _k=k: anillo(_k, n, cl, nom, ancho)) for k in ANILLOS})
ARMA.update({k: (lambda n, cl, nom, ancho, _k=k: rectas(_k, n, cl, nom, ancho)) for k in ('ladrillo', 'kop')})

CLUBES = {
    'FC Farcelona': 'camp', 'Bayerna de Munich': 'arena', 'Boca Grande': 'bombo', 'Real Vardrid': 'lamas',
    'Patetico de Madriz': 'corona', 'Manchester Billete': 'ola', 'City Rojo': 'ladrillo', 'Pool de Higado': 'kop',
    'Arsenal Pechofrio': 'vidrio', 'Spurs sin Copas': 'muro_vidrio', 'Borussia Dormund': 'amarillo',
    'Milan Abuelo': 'torres', 'Inter de Milan Roto': 'torres', 'Paris Saint-Gayman': 'aletas',
    'River Au': 'abierta', 'Flamenguito': 'redonda', 'Flumando': 'redonda', 'Piamonte Calcio': 'mastiles',
    'Narconal': 'pista', 'Poderoso de la Montaña Rusa': 'pista',
}

TITULOS = {
    'camp': 'El Camp Noob: una olla gigante con techo en una sola tribuna',
    'arena': 'La Arenosa: la dona de rombos que se enciende',
    'bombo': 'La Caramelera: tres tribunas empinadas y una pared de palcos',
    'general': 'La cancha del barrio que quiere ser coloso',
    'lamas': 'La lata de lujo: lamas de metal, techo cerrado y pantalla en anillo',
    'corona': 'El anillo alto con sombrero de olas',
    'ola': 'La ola: laterales en las nubes y cabeceras agachadas',
    'ladrillo': 'Cuatro tribunas de ladrillo y vigas rojas',
    'kop': 'Cuatro tribunas, una enorme y una cabecera de bufandas',
    'vidrio': 'El óvalo de vidrio con techo que se asoma hacia dentro',
    'muro_vidrio': 'Óvalo de vidrio con una cabecera que no se acaba',
    'amarillo': 'La caja de ocho mástiles y el muro amarillo',
    'torres': 'Once torres cilíndricas y vigas rojas encima',
    'aletas': 'El óvalo de concreto con aletas',
    'abierta': 'La olla abierta, ancha y con todo el cielo',
    'redonda': 'La olla redonda con su aro blanco',
    'mastiles': 'El rectángulo blanco y negro de dos mástiles',
    'pista': 'La olla de concreto con pista y montañas',
}

_NIVELES = ['Una grada y mucha fe', 'El anillo de un piso', 'Segundo piso', 'Tercer piso y su techo', 'La ampliación soñada']
NIVELES = {
    'camp': ['Una grada y mucha fe', 'La olla de un piso', 'Segundo piso', 'Tres pisos y la tribuna con techo',
             'Techo completo en anillo'],
    'arena': ['Un anillo de cemento', 'Dos anillos', 'Tres anillos y el esqueleto', 'La piel de rombos',
              'Rombos con luces que corren'],
    'bombo': ['Una cabecera de tablones', 'La herradura', 'Segunda bandeja', 'Tres bandejas y los palcos',
              'Torres de palcos y luces nuevas'],
    'general': ['Una grada y mucha fe', 'Vuelta completa', 'Segundo piso y torres de luz',
                'Tres pisos y tribuna techada', 'Techo en anillo'],
    'lamas': ['Una grada de cemento', 'La olla de un piso', 'Segundo piso y fachada', 'Lamas, techo y pantalla',
              'Más alto y más brillante'],
    'corona': ['Una grada y mucha fe', 'El anillo de abajo', 'Segundo piso', 'El sombrero ondulado',
               'Ondas más altas'],
    'ola': ['Una grada y mucha fe', 'Vuelta completa', 'Segundo piso y mástiles', 'La ola con cables',
            'La ola gigante'],
    'ladrillo': ['Una tribuna de ladrillo', 'Cuatro lados', 'Techos a los lados largos', 'Techos en los cuatro lados',
                 'Gradas nuevas y torres'],
    'kop': ['Una tribuna de tablones', 'Cuatro lados', 'La cabecera roja', 'La tribuna enorme', 'Aún más grande'],
    'vidrio': ['Una grada y mucha fe', 'Vuelta completa', 'Segundo piso de vidrio', 'El techo ondulado',
               'Techo nuevo a franjas'],
    'muro_vidrio': ['Una grada y mucha fe', 'Vuelta completa', 'Segundo piso de vidrio', 'La cabecera gigante',
                    'Cabecera todavía más alta'],
    'amarillo': ['Una grada y mucha fe', 'El rectángulo', 'Segundo piso y mástiles', 'El muro amarillo',
                 'Mástiles más altos'],
    'torres': ['Una grada y mucha fe', 'Vuelta completa', 'Nacen las torres', 'Once torres y vigas rojas',
               'Torres más altas'],
    'aletas': ['Una grada con aletas', 'El óvalo bajo', 'Segundo piso y aletas', 'El techo continuo',
               'Techo a franjas'],
    'abierta': ['Una grada y mucha fe', 'La olla baja', 'Segundo anillo', 'La olla inmensa', 'Techo para todos'],
    'redonda': ['Una grada y mucha fe', 'La olla redonda', 'Segundo anillo', 'El aro blanco', 'Aro más ancho'],
    'mastiles': ['Una grada y mucha fe', 'El rectángulo', 'Segundo piso y mástiles', 'Techo negro y cables',
                 'Mástiles de récord'],
    'pista': ['Una grada y mucha fe', 'Olla con pista', 'Segundo anillo', 'La tribuna techada',
              'Techo completo'],
}
