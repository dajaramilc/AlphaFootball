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
    'leicester': (23, 17.5, 6), 'urraca': (23.5, 18, 7), 'villa': (24, 17, 8), 'guarderia': (23, 17.5, 10),
    'caramelo': (22.5, 17, 5), 'leon': (23, 17.5, 4.5), 'manque': (23.5, 18, 7), 'mosaico': (23.5, 18, 4.5),
    'murcielago': (23, 17.5, 6), 'membrana': (23, 17.5, 3.6), 'rueda': (23.5, 18.5, 2.2), 'cubo': (24, 18.5, 2.4),
    'columnas': (24, 18, 2.2), 'tapa': (23, 17.5, 7), 'acero': (23.5, 18, 2.5), 'imperio': (27, 18.5, 2.1),
    'violeta': (24, 18, 2.1), 'cuatro_torres': (23, 17, 14), 'olas': (23.5, 18.5, 2.7), 'arcos': (23.5, 18, 4.5),
    'puerto': (23, 17.5, 8), 'disco': (23, 20.5, 2.05), 'celtico': (24, 17, 8), 'tambor': (22.5, 21.5, 2),
    'palmeral': (23.5, 18, 4), 'cerro': (24, 18, 3), 'cemento': (25.5, 19.5, 2.6), 'diablo': (24, 18, 3),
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


# ════════════════════════════════════════════════════════════ cuencos: los treinta con forma propia
# Cada fila dice: forma del óvalo (F), tramos de grada (o0, o1, z0, z1[, dónde]), colores de asientos, fachada,
# techo y los adornos que la hacen reconocible (`x`). Nivel 1: un tramo atrás; 2: vuelta baja; 3: dos tramos;
# 4: todo, con techo; 5: más alto.
def _atras(t):
    return math.sin(t) > .35


def _laterales(t):
    return abs(math.sin(t)) > .72


def _vuelta(F, o, z0, z1, col, hay=None, o1=None, **k):
    """Banda que rodea el óvalo entre dos alturas (fachada, cornisa, zócalo). o, z0, z1 y col pueden variar."""
    fn = lambda v: v if callable(v) else (lambda t, _v=v: _v)
    o, z0, z1, o1 = fn(o), fn(z0), fn(z1), fn(o if o1 is None else o1)
    r = []
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        if hay and not hay(m):
            continue
        za, zb, oa, ob = z0(m), z1(m), o(m), o1(m)
        if zb - za < .1:
            continue
        r.append(cara([pt(F, oa, t, za), pt(F, oa, u, za), pt(F, ob, u, zb), pt(F, ob, t, zb)],
                      col(i, m) if callable(col) else col, i / N, **k))
    return r


def _cuenca_estadio(k, n, cl, nom, ancho):
    d = CUENCOS[k]
    F = FIG[k]
    pista = 3.4 if d.get('pista') and n > 1 else 0
    alto = 1.14 if n == 5 else 1.0
    tramos = d['pisos'][:[1, 1, 2, len(d['pisos']), len(d['pisos'])][n - 1]]
    usados = []
    for i, q in enumerate(tramos):
        o0, o1, z0, z1 = q[:4]
        hay = q[4] if len(q) > 4 else None
        if n == 1:
            o1, z1, hay = min(o1, 5), min(z1, 4.4), _atras
        elif hay and n == 2:
            hay = None if i == 0 else hay
        usados.append((o0 + pista, o1 + pista, z0 * alto, z1 * alto, hay))

    def H(t):
        return max((q[3] for q in usados if not q[4] or q[4](t)), default=0)

    def borde(t):
        return max((q[1] for q in usados if not q[4] or q[4](t)), default=0)

    r = []
    if pista:
        r += piso(F, .2, pista - .2, .05, .05, hx(d['pista']))
        for q in r:
            q.pop('gente', None)
    seguido = d.get('seguido')
    for i, (o0, o1, z0, z1, hay) in enumerate(usados):
        a, b, cada = d['asientos'][i % len(d['asientos'])]
        col = _fila(cl, (a, b, cada))
        r += piso(F, o0, o1, z0, z1, col, hay=hay, frente=_color(cl, a) if seguido else BLANCO, base=z0)
    muro = d.get('muro')
    if muro:
        col = muro(cl) if callable(muro) else _color(cl, muro)
        r += _vuelta(F, borde, 0, H, col, v=d.get('v'), hay=d.get('muro_en'))
    else:
        r += _vuelta(F, borde, 0, H, hx('cfcbc5'))
    techo_ = d.get('techo')
    if techo_ and n > 3:
        r += _techo_cuenco(F, techo_, n, H, borde, pista)
    c = dict(ancho=ancho, F=F, n=n, H=H, borde=borde, cl=cl, pista=pista, o=max(q[1] for q in usados))
    for extra in d.get('x', ()):
        r += extra(c)
    if n == 1:
        return r + cartel(nom, ancho)
    hf = H(-PI / 2)
    o = borde(-PI / 2) + d.get('saliente', .15)
    z0, z1 = max(.4, hf * .16), max(4.6, hf * .7)
    if d.get('letras'):
        z0, z1 = d['letras'][0] * hf, max(4.4, d['letras'][1] * hf)
    L = letrero(F, o, z0, z1, nom, d.get('ancho_letras', 21), ancho)
    for q in L:
        q['cerca'] = d.get('cerca_letras', 4)
    return r + L


def _techo_cuenco(F, t_, n, H, borde, pista):
    col = hx(t_.get('c', '#f3f1ec'))
    o_in = t_.get('dentro', 7.5) + pista
    za, zd = t_.get('za', 2.0), t_.get('zd', 1.6)
    onda = t_.get('onda')
    ondear = (lambda t: onda[1] * math.sin(t * onda[0])) if onda else (lambda t: 0)
    z_fuera = lambda t: H(t) + za + ondear(t)
    z_dentro = lambda t: H(t) + za + zd + t_.get('giro', -.4) * ondear(t)
    hay = t_.get('donde')
    claro = tuple(max(0, v - 24) for v in col)
    franja = (lambda i: col if i % 2 else claro) if n > 4 or t_.get('franjas') else col
    viga = hx(t_.get('viga', '#ffffff'))
    o_out = lambda t: borde(t) + t_.get('vuelo', .8)
    r = []
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        if (hay and not hay(m)) or not H(m):
            continue
        oo, z, zi = o_out(m), H(m) + za, H(m) + za + zd
        a, b = ondear(t), ondear(u)
        g = t_.get('giro', -.4)
        r.append(cara([pt(F, o_in, t, zi + g * a), pt(F, o_in, u, zi + g * b), pt(F, oo, u, z + b),
                       pt(F, oo, t, z + a)], franja(i) if callable(franja) else franja, i / N, dos=1, cerca=3))
        r.append(cara([pt(F, oo, t, z + a - .9), pt(F, oo, u, z + b - .9), pt(F, oo, u, z + b),
                       pt(F, oo, t, z + a)], viga, i / N, cerca=3))
    return r


# ─── adornos (se reparten entre varios estadios)
def _arco(a, b, alto, col, grueso=1.4, partes=14, cerca=7):
    """Arco de acero de a=(x,y,z) a b: una cinta vertical curva."""
    p = []
    for i in range(partes + 1):
        u = i / partes
        p.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u,
                  a[2] + (b[2] - a[2]) * u + alto * 4 * u * (1 - u)))
    return [cara([p[i], p[i + 1], (*p[i + 1][:2], p[i + 1][2] + grueso), (*p[i][:2], p[i][2] + grueso)], col,
                 i / partes, dos=1, cerca=cerca) for i in range(partes)]


def _laminas_fachada(c, num, col, giro=0.0, fuera=1.2, abajo=.4, arriba=1.0, ancho=.012, hay=None):
    """Láminas alrededor de la fachada; con `giro` quedan torcidas."""
    F, H, r = c['F'], c['H'], []
    for i in range(num):
        t = 2 * PI * (i + .5) / num
        if (hay and not hay(t)) or not H(t):
            continue
        o, z = c['borde'](t) + .25, H(t) + arriba
        a, b = pt(F, o, t - ancho - giro, abajo), pt(F, o, t + ancho - giro, abajo)
        e, g = pt(F, o + fuera, t + ancho + giro, z), pt(F, o + fuera, t - ancho + giro, z)
        r.append(cara([a, b, e, g], col, i / num, dos=1, cerca=1.2))
    return r


def _postes(c, num, col, fuera, alto, grueso=.9, dintel=True, hay=None):
    F, H, r = c['F'], c['H'], []
    for i in range(num):
        t = 2 * PI * (i + .5) / num
        if (hay and not hay(t)) or not H(t):
            continue
        x, y, _ = pt(F, c['borde'](t) + fuera, t, 0)
        q = caja(x, y, grueso, grueso, 0, H(t) * alto, col)
        for p in q:
            p['cerca'] = 1.5
        r += q
    if dintel:
        r += _vuelta(F, lambda t: c['borde'](t) + fuera + .5, lambda t: H(t) * alto, lambda t: H(t) * alto + 1.2,
                     col, hay=hay or (lambda t: H(t) > 0), cerca=1.8)
    return r


def _atriles(c):
    """Leicester: la fachada principal de vidrio azul entre pilastras de ladrillo claro y cerchas en el techo."""
    F, H, n, r = c['F'], c['H'], c['n'], []
    lad, vid = hx('dcb48a'), hx('2f86d6')
    frente = lambda t: math.sin(t) < -.62
    o = c['borde']
    if n == 1:
        r += _vuelta(F, 2.5, 7.1, 7.5, BLANCO, o1=6, hay=lambda t: math.sin(t) > .8, dos=1, cerca=3)
        for t in (1.25, 1.45, 1.7, 1.9):
            r.append(linea(pt(F, 5.4, t, 0), pt(F, 5.4, t, 7.4), col=lad, cerca=1))
        return r
    r += _vuelta(F, lambda t: o(t) + .3, lambda t: H(t) * .2, lambda t: H(t) * .93, vid, hay=frente, v=(2, 3),
                 cerca=.6)
    r += _vuelta(F, lambda t: o(t) + .5, lambda t: H(t) * .93, lambda t: H(t) * 1.04, BLANCO, cerca=1)
    r += _vuelta(F, lambda t: o(t) + .5, 0, lambda t: H(t) * .14, hx('b86b4b'), cerca=1)
    r += _postes(c, 20, lad, .7, 1.0, grueso=1.2, dintel=False)
    if n > 3:
        for i in range(20):
            t = 2 * PI * (i + .5) / 20
            z = H(t)
            r.append(linea(pt(F, o(t) + .8, t, z + 2.5), pt(F, c['pista'] + 7.5, t, z + 1.4), f=i / 20, cerca=4))
    if n == 5:
        y = -(F[1] + o(-PI / 2) + 1.6)
        r += caja(0, y, 15, 2.4, 0, H(-PI / 2) * .27, vid, v=(7, 1), te=BLANCO)
        for s in (-1, 1):
            r += caja(s * 18, y + 1, 3, 3, 0, H(-PI / 2) * 1.12, lad, v=(1, 5), te=hx('b86b4b'))
        for q in r[-15:]:
            q['cerca'] = 3
    return r


def _viga_urraca(c):
    F, H, r = c['F'], c['H'], []
    if c['n'] < 4:
        return r
    alta = lambda t: H(t) > 12
    r += _vuelta(F, c['o'] + 1.6, lambda t: H(t) + 2.2, lambda t: H(t) + 4.0, BLANCO, hay=alta, cerca=3.5, dos=1)
    for i in range(24):
        t = 2 * PI * (i + .5) / 24
        if alta(t):
            r.append(linea(pt(F, c['o'] + 1.6, t, H(t) + 4), pt(F, c['o'] - 7, t, H(t) + 3.4), f=i / 24, cerca=4.5))
    return r


def _hotel(c):
    F, n = c['F'], c['n']
    if n < 3:
        return []
    x = F[0] + c['o'] + 4.2
    h = [0, 0, 0, 13, 20, 25][n]
    r = caja(x, 2, 6, 20, 0, h, hx('e8d9bd'), v=(5, max(2, h // 4)), te=hx('9c4a36'))
    r += caja(x, 2, 6.6, 20.6, h, 1.2, hx('9c4a36'))
    for q in r:
        q['cerca'] = 2
    return r


def _agua(c):
    r, m = [], c['F'][0] + c['o'] + 3
    for i in range(3):
        for j in range(10):
            x, y = m + i * 4.5, -30 + j * 6
            r.append(cara([(x, y, .1), (x + 4.5, y, .1), (x + 4.5, y + 6, .1), (x, y + 6, .1)],
                          hx('3f8fd0') if (i + j) % 3 else hx('6fb4e6'), 0, dos=1, cerca=-60, liso=None))
    for j in range(5):
        r.append(linea((m, -24 + j * 12, .2), (m, -20 + j * 12, 2.2), col=hx('7a4a2b'), cerca=-10))
    return r


def _barril(c):
    F, H, o, n = c['F'], c['H'], c['o'], c['n']
    if n < 4:
        return []
    r, extra = [], 1.6 if n == 5 else 0
    perfil = [(5.5, 1.4), (7.4, 3.2 + extra), (9.8, 3.9 + extra), (o - .4, 3.0 + extra), (o + 1.4, .8)]
    for k in range(len(perfil) - 1):
        (oa, za), (ob, zb) = perfil[k], perfil[k + 1]
        r += _vuelta(F, oa, lambda t, z=za: H(t) + z, lambda t, z=zb: H(t) + z,
                     lambda i, m, k=k: hx('aab6c2') if i % 3 == 0 else hx('e3e9ee') if k < 2 else hx('c3ccd5'),
                     o1=ob, dos=1, cerca=3 + k * .1)
    return r


def _aletas_leon(c):
    n, F, H = c['n'], c['F'], c['H']
    if n == 1:
        return _laminas_fachada(c, 30, hx('f4f4f4'), giro=.06, fuera=1.6, hay=_atras)
    r = _vuelta(F, lambda t: c['borde'](t) + .15, lambda t: H(t) * .25, lambda t: H(t) * .9, hx('d5101f'), cerca=.5)
    r += _laminas_fachada(c, 34 if n > 3 else 24, hx('f6f6f4'), giro=.075, fuera=2.2, arriba=1.6 if n > 3 else .6,
                          ancho=.03, abajo=.6)
    return r


def _mosaico(c):
    F, H, r = c['F'], c['H'], []
    tonos = [hx(v) for v in ('ffffff', 'f2c14e', '1f5fbf', 'ffffff', '16803c')]
    for i in range(N):
        t, u = 2 * PI * i / N, 2 * PI * (i + 1) / N
        m = (t + u) / 2
        if math.sin(m) > .2 or not H(m) or c['n'] == 1:
            continue
        o, z = c['borde'](m) + .3, H(m)
        r.append(cara([pt(F, o, t, z * .72), pt(F, o, u, z * .72), pt(F, o, u, z * .95), pt(F, o, t, z * .95)],
                      tonos[i % 5], i / N, cerca=1))
    return r


def _siluetas(c):
    F, H, r = c['F'], c['H'], []
    naranja = hx('f57c00')
    for i in range(0, 40):
        t = 2 * PI * (i + .5) / 40
        if not H(t):
            continue
        o, z = c['borde'](t) + .5, H(t) * (.86 + .14 * (i % 3) / 2)
        w = .085
        for p in ([pt(F, o, t - w, .3), pt(F, o, t + w, .3), pt(F, o, t + w * .5, z * .66),
                   pt(F, o, t - w * .5, z * .66)],
                  [pt(F, o, t - w * .38, z * .7), pt(F, o, t, z * .66), pt(F, o, t + w * .38, z * .7),
                   pt(F, o, t, z * .9)]):
            if i % 2 == 0:
                r.append(cara(p, naranja, i / 40, cerca=1.2))
    return r


def _membrana(c):
    F, H, n = c['F'], c['H'], c['n']
    if n == 1:
        return _vuelta(F, lambda t: c['borde'](t) + .3, 0, lambda t: H(t) * (.7 + .3 * math.sin(t * 16)),
                       hx('4aa8e8'), hay=_atras)
    amp = .24 if n > 3 else .14
    arr = lambda t: H(t) * (1.04 + amp * math.sin(t * 9))
    panza = lambda t: c['borde'](t) + 2.4 + .9 * math.sin(t * 9)
    col = lambda i, m: hx('8fd0f4') if i % 4 == 0 else hx('3d8fe0') if i % 2 else hx('55a9ee')
    r = _vuelta(F, lambda t: c['borde'](t) + .3, 0, lambda t: H(t) * .52, col, o1=panza, cerca=.6)
    r += _vuelta(F, panza, lambda t: H(t) * .52, arr, col, o1=lambda t: c['borde'](t) + .4, cerca=.8)
    return r


def _lona(c):
    """Rueda de bicicleta: gajos de lona con la cresta en el medio, radios y aro interior."""
    F, H, n = c['F'], c['H'], c['n']
    if n < 3:
        return []
    r, K = [], 24
    o_in = 7.5 if n > 3 else c['o'] - 4
    o_out = c['o'] + 1.2
    for i in range(K):
        t, m, u = [2 * PI * (i + k / 2) / K for k in range(3)]
        z = H(m) + 2
        cresta = 2.6 if n > 4 else 2.0
        for a, b, za, zb, col in ((t, m, 0, cresta, 'ffffff'), (m, u, cresta, 0, 'd3dbe4')):
            r.append(cara([pt(F, o_in, a, z + 1 + za), pt(F, o_in, b, z + 1 + zb), pt(F, o_out, b, z + zb),
                           pt(F, o_out, a, z + za)], hx(col), i / K, dos=1, cerca=3))
        r.append(linea(pt(F, o_in, t, z + 1.3), pt(F, o_out + .6, t, z + .6), col=hx('8a93a0'), f=i / K, cerca=4))
        r.append(linea(pt(F, o_out + .6, t, z + .6), pt(F, o_out, t, 0), col=hx('d9d6d0'), f=i / K, cerca=1))
    return r


def _cubo(c):
    F, H, n = c['F'], c['H'], c['n']
    if n < 3:
        return []
    z = c['o'] * .25 + H(PI / 2) * .5 + 7
    lado = 6 if n < 4 else 8 if n < 5 else 9.5
    r = []
    for i in range(8):
        t = 2 * PI * (i + .5) / 8
        a = pt(F, c['o'] + .8, t, H(t) + 3.5)
        r.append(linea(a, (math.copysign(lado / 2, a[0]), math.copysign(lado / 2, a[1]), z + 3), col=hx('3a3f4a'),
                       f=.6, cerca=11))
        r.append(linea(pt(F, c['o'] + .8, t, 0), a, f=.3, cerca=1))
    cubo = caja(0, 0, lado, lado, z - 1, 4, hx('141a2c'), v=(3, 2), te=cl_o(c), luz=1)
    cubo += caja(0, 0, lado + .8, lado + .8, z + 3, .7, cl_o(c))
    for q in cubo:
        q['cerca'] = 13
    return r + cubo


def cl_o(c):
    return c['cl']['c'][0]


def _columnas(c):
    piedra = hx('d8c7a0')
    abierto = lambda t: math.cos(t) > -.86
    if c['n'] == 1:
        return _postes(c, 36, piedra, 1.2, 1.4, hay=_atras)
    return _postes(c, 46, piedra, 2.0, 1.25 if c['n'] > 3 else 1.1, grueso=1.3, hay=abierto)


def _exoesqueleto(c):
    F, H, n = c['F'], c['H'], c['n']
    r, K = [], 28
    acero = hx('3d5a80')
    for i in range(K):
        t, u = 2 * PI * (i + .5) / K, 2 * PI * (i + 1.5) / K
        if not H(t) or n < 3 and i % 2:
            continue
        o = c['borde'](t)
        pie, pico = pt(F, o + 4.5, t, 0), pt(F, o + 1.2, t, H(t) + 4.5)
        r.append(cara([pie, pt(F, o + 4.5, t + .03, 0), pt(F, o + 1.2, t + .03, H(t) + 4.5), pico], acero, i / K,
                      dos=1, cerca=1.5))
        if n > 2:
            r.append(linea(pico, pt(F, o - 4, t, H(t) + 2.8), col=acero, f=i / K, cerca=4.5))
            if H(u):
                r.append(linea(pico, pt(F, o + 1.2, u, H(u) + 4.5), col=acero, f=i / K, cerca=4.5))
    return r


def _torres_cuadradas(c):
    F, n = c['F'], c['n']
    h = [7, 10, 15, 21, 26][n - 1]
    r = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (F[0] + c['o'] - 1), sy * (F[1] + c['o'] - 1)
            q = caja(x, y, 6, 6, 0, h, hx('b4472f'), v=(1, max(2, h // 4)), te=hx('8c3322'))
            q += caja(x, y, 7, 7, h, 1.4, hx('e8d9bd'), te=hx('8c3322'))
            for p in q:
                p['cerca'] = 2.5
            r += q
    return r


def _cuatro_arcos(c):
    F, H, n = c['F'], c['H'], c['n']
    rojo = hx('e0101c')
    ax, by = F[0] + c['o'] + 1.4, F[1] + c['o'] + 1.4
    z = H(PI / 2) + 1
    if n < 3:
        return _arco((-12, by, z * .5), (12, by, z * .5), 5, rojo)
    alto = 8 if n == 3 else 11 if n == 4 else 14
    r = []
    for s in (-1, 1):
        r += _arco((-ax * .9, s * by, z), (ax * .9, s * by, z), alto, rojo, 1.8, 18)
        r += _arco((s * ax, -by * .82, z), (s * ax, by * .82, z), alto * .75, rojo, 1.8)
    return r


def _ciudad(c):
    F, o = c['F'], c['o']
    r = []
    tonos = ('e8a87c', '9fc3d9', 'f0d27a', 'c97b63', 'e9e4da')
    for j, (sx, sy) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        for k in range(3):
            x = sx * (F[0] + o - 1 + (k == 1) * 3.4 - (k == 2) * 3.4)
            y = sy * (F[1] + o - 1 - (k == 1) * 2 + (k == 2) * 4)
            h = (4 + (j * 3 + k * 5) % 7) * (1 if sy > 0 else .55)
            q = caja(x, y, 3.8, 3.8, 0, h * 1.5, hx(tonos[(j + k) % 5]), v=(2, max(2, int(h) // 2)), te=hx('b0553d'))
            r += q
    return r


def _dos_arcos(c):
    F, H, n = c['F'], c['H'], c['n']
    if n < 3:
        return []
    blanco = hx('eef1f4')
    z = H(0) + 3
    x = F[0] + c['o'] - 1
    alto = 7 if n == 3 else 10 if n == 4 else 13
    r = []
    for y in (-9, 9):
        r += _arco((-x, y, z), (x, y, z), alto, hx('c8102e') if n > 3 else blanco, 1.8, 18, cerca=12)
        for i in (-2, -1, 0, 1, 2):
            u = .5 + i / 6
            zz = z + alto * 4 * u * (1 - u)
            r.append(linea((-x + 2 * x * u, y, z - .4), (-x + 2 * x * u, y, zz), f=.7, cerca=12))
    if n > 3:
        for s in (-1, 1):
            q = caja(s * 13.5, 0, 9, 17, z - .6, .7, hx('dfe6ee'), te=hx('f7f9fb'))
            for p in q:
                p['cerca'] = 8
            r += q
    return r


def _torre_alta(c):
    F, n = c['F'], c['n']
    h = [9, 14, 22, 32, 38][n - 1]
    x, y = F[0] + c['o'] + 3.5, 4
    r = caja(x, y, 2.6, 2.6, 0, h, hx('d5d1cb'), v=(1, max(3, h // 4)))
    r += caja(x, y, 4.6, 4.6, h, 2, hx('b3afa7'), te=hx('e6e3de'))
    r.append(linea((x, y, h + 2), (x, y, h + 7), cerca=4))
    for q in r:
        q['cerca'] = max(q.get('cerca') or 0, 2)
    return r


def _metal(c):
    n = c['n']
    abierto = lambda t: math.cos(t) > -.82
    plata = hx('c7cfd8')
    r = _laminas_fachada(c, 24 if n < 3 else 54, plata, fuera=.7, ancho=.028, arriba=1.6, abajo=1.2,
                         hay=(lambda t: _atras(t)) if n == 1 else abierto)
    if n < 3:
        return r
    x = -(c['F'][0] + c['pista'] + 6)
    q = caja(x, 0, 7, 15, 0, 1.6, hx('222228'), te=hx('44444c'))
    for y in (-7, 7):
        q += caja(x - 2, y, .8, .8, 0, 11, hx('9aa0a8'))
    q += caja(x - 2, 0, .8, 15, 11, 1, hx('9aa0a8'))
    q += caja(x - 3, 0, .5, 12, 3, 6.5, cl_o(c), te=BLANCO, v=(1, 2))
    for p in q:
        p['cerca'] = 2.5
    return r + q


def _cemento(c):
    """Junior daddy: rampas, columnas en V y palmeras."""
    F, H, n = c['F'], c['H'], c['n']
    r, K = [], 22
    conc = hx('efe9dc')
    for i in range(K):
        t = 2 * PI * (i + .5) / K
        if not H(t):
            continue
        o, z = c['borde'](t) + .5, H(t)
        pie = pt(F, o + 2.4, t, 0)
        for s in (-.09, .09):
            r.append(cara([pie, pt(F, o + 2.4, t + .025, 0), pt(F, o, t + s + .025, z), pt(F, o, t + s, z)], conc,
                          i / K, dos=1, cerca=1.4))
    if n > 2:
        for a, b in ((-2.5, -1.95), (-1.19, -.64), (.3, .85)):
            for k in range(8):
                t, u = a + (b - a) * k / 8, a + (b - a) * (k + 1) / 8
                za, zb = H(t) * k / 8, H(t) * (k + 1) / 8
                r.append(cara([pt(F, c['borde'](t) + 1, t, za), pt(F, c['borde'](u) + 1, u, zb),
                               pt(F, c['borde'](u) + 3.6, u, zb), pt(F, c['borde'](t) + 3.6, t, za)],
                              hx('c9b99a'), k / 8, dos=1, cerca=2.2))
    for i in range([3, 5, 7, 10, 12][n - 1]):
        t = -2.75 + i * (1.37 if i % 2 else 1.71)
        x, y, _ = pt(F, c['o'] + 6.5, t, 0)
        r.append(linea((x, y, 0), (x + .5, y, 7), col=hx('8a5a33'), cerca=2))
        for k in range(6):
            a = k * PI / 3 + .3
            p = (x + .5, y, 7.4)
            r.append(cara([p, (x + .5 + 3 * math.cos(a - .28), y + 3 * math.sin(a - .28), 7.3),
                           (x + .5 + 3.8 * math.cos(a), y + 3.8 * math.sin(a), 5.8)], hx('2f8f46'), .9, dos=1,
                          cerca=3))
    return r


def _diablo(c):
    """Dos techos curvos a los lados y torres de luz muy altas."""
    F, H, n = c['F'], c['H'], c['n']
    r = []
    if n > 3:
        o = c['o']
        sube = 1.6 if n == 5 else 0
        perfil = [(4.5, 3.8), (7.5, 4.6 + sube), (o - 2.5, 4.4 + sube), (o + 1.2, 1.8)]
        for k in range(3):
            (oa, za), (ob, zb) = perfil[k], perfil[k + 1]
            r += _vuelta(F, oa, lambda t, z=za: H(t) + z, lambda t, z=zb: H(t) + z,
                         hx('f7f5f1') if k < 2 else cl_o(c), o1=ob, hay=_laterales, dos=1, cerca=3 + k * .1)
    if n > 1:
        for sx in (-1, 1):
            for sy in (-1, 1):
                r += torre(sx * (F[0] + c['o'] + 1), sy * (F[1] + c['o'] - 3), [0, 17, 23, 29, 34][n - 1])
    return r


def _faroles(c):
    if c['n'] < 2:
        return []
    F = c['F']
    r = []
    for sx in (-1, 1):
        r += torre(sx * (F[0] + c['o'] + 2), F[1] + c['o'] - 8, 9 + 2 * c['n'])
    return r


def _cresta_morada(c):
    """Fiorentina: la torre delgada y las escaleras en espiral."""
    F, n = c['F'], c['n']
    h = [10, 16, 22, 30, 36][n - 1]
    y = -(F[1] + c['o'] + 3)
    r = caja(-19, y, 1.8, 1.8, 0, h, hx('efe9dc'))
    r += caja(-19, y, 4.2, 1.2, h * .72, 1, hx('efe9dc')) + caja(-19, y, 3, 3, h, 1.6, hx('7b3fa0'), te=BLANCO)
    if n > 2:
        for x in (-2.55, -.6):
            cx, cy, _ = pt(F, c['o'] + 3.4, x, 0)
            r += cilindro(cx, cy, 2.2, 11, hx('cfcbc5'), hx('7b3fa0'), lados=10)
            for k in range(20):
                a, b, z = k * PI / 7, (k + 1) * PI / 7, k * .5
                r.append(cara([(cx + 2.2 * math.cos(a), cy + 2.2 * math.sin(a), z),
                               (cx + 3.4 * math.cos(a), cy + 3.4 * math.sin(a), z),
                               (cx + 3.4 * math.cos(b), cy + 3.4 * math.sin(b), z + .5),
                               (cx + 2.2 * math.cos(b), cy + 2.2 * math.sin(b), z + .5)],
                              hx('f7f5f1'), k / 20, dos=1, cerca=2.6))
    for q in r:
        q['cerca'] = max(q.get('cerca') or 0, 1.5)
    return r


def _recta_norte(c):
    """El lado recto de la D."""
    n = c['n']
    h = [4.4, 6, 9, 13, 16][n - 1]
    prof = [5, 6, 8, 10, 11][n - 1]
    col = lambda i: cl_o(c) if i % 4 < 2 else c['cl']['b']
    t, _ = recta('n', 52, .4, .4 + prof, .8, h, col, hx('d9cdb8'), 0, K=12, borde_cancha=(21, 14.2), v=(2, 2))
    return t


_CUBIERTA = (0, 4.5, .6, 4.8), (4.8, 9, 6, 10.4), (9.3, 13, 11.6, 16.5)
_MEDIO = (0, 5.5, .6, 5.5), (5.8, 11.5, 6.8, 13)

CUENCOS = {
    'leicester': dict(pisos=[(0, 4.4, .6, 4.8), (4.4, 8.4, 4.8, 9), (8.4, 12, 9, 13)], seguido=True,
                      asientos=(('a', '#ffffff', 9),), muro='#dcb48a', v=(1, 3), x=[_atriles],
                      muro_en=lambda t: math.sin(t) >= -.62, cerca_letras=5,
                      techo=dict(c='#f4f6f8', za=2.6, zd=-1.6, dentro=6.5, vuelo=1.4), letras=(.34, .72),
                      saliente=1.1),
    'urraca': dict(pisos=[(0, 5, .6, 5), (5.3, 10, 6.2, 12.5, lambda t: math.sin(t) > .45 or math.cos(t) < -.78),
                          (10.3, 15, 13.6, 21, lambda t: math.sin(t) > .45 or math.cos(t) < -.78)],
                   asientos=(('a', 'b', 3), ('b', 'a', 3), ('a', 'b', 3)), muro='#6f747c', v=(2, 3), x=[_viga_urraca],
                   techo=dict(c='#a9d8ef', donde=lambda t: math.sin(t) > .45 or math.cos(t) < -.78, franjas=True,
                              dentro=8, zd=2)),
    'guarderia': dict(pisos=[(0, 4.5, .6, 4.8), (4.8, 8.5, 5.8, 9.6), (8.8, 13, 11, 18, lambda t: math.sin(t) > .6)],
                      asientos=(('a', 'b', 15), ('a', 'b', 15), ('a', '#ffffff', 3)), muro='#e9e4da', v=(3, 3),
                      x=[_hotel], techo=dict(c='#eef1f4', dentro=5.5)),
    'caramelo': dict(pisos=_MEDIO, asientos=(('a', 'b', 30), ('a', 'b', 30)), muro='#9c4a36', v=(3, 3),
                     x=[_barril, _agua]),
    'leon': dict(pisos=_CUBIERTA, asientos=(('a', '#ffffff', 30),), muro='#4a0d12', x=[_aletas_leon],
                 techo=dict(c='#f7f5f1', dentro=8), cerca_letras=6, saliente=2.0, letras=(.3, .62)),
    'manque': dict(pisos=[(0, 5, .6, 5), (5.3, 10, 6.2, 11.6, lambda t: math.sin(t) > -.6),
                          (10.3, 14.5, 12.8, 18, lambda t: math.sin(t) > -.6)],
                   asientos=(('a', 'b', 2), ('b', 'a', 2), ('a', 'b', 2)), muro=lambda cl: hx('0f7a3c'), v=(2, 2),
                   x=[_faroles]),
    'mosaico': dict(pisos=_MEDIO, asientos=(('a', 'b', 15), ('a', 'b', 4)), muro=lambda cl: hx('c4101c'), v=(1, 2),
                    x=[_mosaico], letras=(.18, .66), techo=dict(c='#f7f5f1', donde=lambda t: math.sin(t) > .6,
                                                                  dentro=6, za=3)),
    'murcielago': dict(pisos=[(0, 3, .6, 6), (3.2, 6, 7, 13), (6.2, 9, 14, 20)],
                       asientos=(('a', 'b', 3), ('#f57c00', 'b', 5), ('b', 'a', 3)), muro='#4a4440', x=[_siluetas],
                       techo=dict(c='#e6e3de', donde=lambda t: math.sin(t) > .6, dentro=2.5, za=2.6),
                       saliente=.9, cerca_letras=5, letras=(.3, .6)),
    'membrana': dict(pisos=_MEDIO, asientos=(('a', 'b', 4), ('b', 'a', 4)), muro='#3d8fe0', x=[_membrana],
                     techo=dict(c='#cfe8fb', dentro=6, onda=(9, 1.6), franjas=True), saliente=3.6, cerca_letras=6,
                     letras=(.22, .6)),
    'rueda': dict(pisos=_MEDIO, asientos=(('a', 'b', 30), ('a', '#ffffff', 3)), muro='#cfcbc5', v=(1, 2), x=[_lona]),
    'cubo': dict(pisos=_MEDIO, asientos=(('a', 'b', 3), ('a', 'b', 6)), muro='#aeb6c0', v=(3, 3), x=[_cubo],
                 techo=dict(c='#dfe6ee', dentro=8, franjas=True)),
    'columnas': dict(pisos=[(0, 5.5, .6, 5.5), (5.8, 11.5, 6.8, 13, lambda t: math.cos(t) > -.86)], asientos=(('a', '#ffffff', 5), ('a', '#ffffff', 3)), pista='2f6fc4',
                     muro='#8d8266', x=[_columnas], saliente=3.3, cerca_letras=6, letras=(.25, .66),
                     techo=dict(c='#f3f1ec', donde=lambda t: math.cos(t) > -.86, dentro=6, za=3.4)),
    'tapa': dict(pisos=_MEDIO, asientos=(('a', 'b', 4), ('b', 'a', 4)), muro='#5d6a7a', v=(3, 2),
                 techo=dict(c='#cddbe8', dentro=-3, franjas=True, za=1.6, zd=1.0, viga='#8a93a0')),
    'acero': dict(pisos=_MEDIO, asientos=(('a', 'b', 7), ('a', '#ffffff', 2)), pista='c4603f', muro='#b9b6b2',
                  v=(1, 1), x=[_exoesqueleto], saliente=4.8, cerca_letras=6, letras=(.1, .5),
                  techo=dict(c='#c9ced6', dentro=6, za=2.4, viga='#3d5a80')),
    'imperio': dict(pisos=[(0, 4.5, .6, 3.6), (4.8, 9, 4.6, 8.2)], asientos=(('a', 'b', 6), ('a', '#ffffff', 4)),
                    pista='c4603f', muro='#d9cdb8', v=(1, 1), x=[_faroles],
                    techo=dict(c='#ffffff', dentro=4.5, za=3.2, zd=.4, vuelo=2.2, viga='#cfcbc5'),
                    letras=(.12, .9)),
    'violeta': dict(pisos=[(0, 4.5, .6, 4.4, lambda t: math.sin(t) < .45),
                           (4.8, 9.5, 5.6, 10.5, lambda t: math.sin(t) < .45)],
                    asientos=(('a', 'b', 4), ('b', 'a', 4)), muro='#e8dcc4', v=(1, 2),
                    x=[_recta_norte, _cresta_morada]),
    'cuatro_torres': dict(pisos=_MEDIO, asientos=(('a', 'b', 4), ('b', 'a', 4)), muro='#d9b99a', v=(2, 3),
                          x=[_torres_cuadradas], techo=dict(c='#b4472f', donde=_laterales, dentro=5, viga='#e8d9bd')),
    'olas': dict(pisos=_MEDIO, asientos=(('a', 'b', 4), ('a', '#ffffff', 8)), muro='#9fb4c8', v=(2, 2),
                 techo=dict(c='#ffffff', dentro=5.5, onda=(5, 3.6), giro=-.2, vuelo=3, za=4.6, viga='#cfd6dd')),
    'arcos': dict(pisos=_MEDIO, asientos=(('a', 'b', 30), ('a', '#ffffff', 3)), muro='#e9e4da', v=(2, 2),
                  x=[_cuatro_arcos], techo=dict(c='#eef1f4', dentro=7)),
    'puerto': dict(pisos=[(0, 5.5, .6, 5.5), (5.8, 11.5, 6.8, 13,
                          lambda t: not (.42 < abs(math.sin(t)) < .9))],
                   asientos=(('a', 'b', 4), ('b', 'a', 4)), muro='#c9d3dc', v=(2, 2), x=[_ciudad],
                   techo=dict(c='#bfe3f2', dentro=6, onda=(10, 1.3), franjas=True,
                              donde=lambda t: not (.42 < abs(math.sin(t)) < .9))),
    'disco': dict(pisos=_MEDIO, asientos=(('a', '#ffffff', 5), ('#ffffff', 'a', 5)), muro='#8f97a2', v=(3, 2),
                  x=[_dos_arcos], techo=dict(c='#c9ced6', dentro=2, za=1.6, zd=1, franjas=True)),
    'tambor': dict(pisos=_MEDIO, asientos=(('a', 'b', 10), ('b', 'a', 10)), muro='#c2beb5', x=[_torre_alta],
                   techo=dict(c='#e6e3de', dentro=7, za=1.4, zd=0, vuelo=2, viga='#8a8782'), letras=(.2, .75)),
    'palmeral': dict(pisos=[(0, 5.5, .6, 5.5), (5.8, 11.5, 6.8, 13, lambda t: math.cos(t) > -.82)],
                     asientos=(('a', 'b', 4), ('a', '#ffffff', 6)), muro='#2c3a34', x=[_metal], saliente=1.4,
                     cerca_letras=6, techo=dict(c='#eef1f4', dentro=6, donde=lambda t: math.cos(t) > -.82)),
    'cerro': dict(pisos=_MEDIO, asientos=(('a', 'b', 6), ('b', 'a', 3)), muro='#b9b6b2', v=(1, 1), montes=True,
                  techo=dict(c='#8f939a', donde=_laterales, dentro=4, za=3, viga='#d9d6d0'), x=[_faroles]),
    'cemento': dict(pisos=[(0, 6, .6, 5.5), (6.3, 13, 6.8, 13.5)], asientos=(('a', 'b', 3), ('b', 'a', 7)),
                    muro='#a9a294', x=[_cemento], saliente=3.0, cerca_letras=6, letras=(.3, .72)),
    'diablo': dict(pisos=_MEDIO, asientos=(('a', 'b', 30), ('a', '#ffffff', 4)), muro='#e6e3de', v=(2, 2),
                   x=[_diablo]),
}


# ─── tribunas rectas de ladrillo: Aston Villano y el Celtic
def _villa(n, cl, nom, ancho):
    ladr, crema = hx('a4452f'), hx('f0e2c4')
    a, b = cl['c'][0], cl['b']
    col = lambda i: a if i % 5 < 4 else b
    prof, h = [(5, 4.4), (5, 5.5), (7, 9), (9, 13), (11, 17)][n - 1]
    r = []
    lados = (('n', 46),) if n == 1 else (('s', 46), ('n', 46), ('o', 30), ('e', 30))
    for k, (lado, largo) in enumerate(lados):
        alto = h * (.7 if lado == 's' else 1)
        t, p = recta(lado, largo, .6, .6 + prof, .8, alto, col, ladr, k / 4, v=(2, 2) if n > 1 else None)
        r += t
        if n > 2:
            r += techo_recto(p, .6 + prof * .3, .6 + prof + .6, alto + 3.4, alto + 1.6, hx('8d9096'), crema)
    hf = h * (.7 if n > 1 else 1)
    lado, y = ('s', -(17 + .7 + prof)) if n > 1 else ('n', 17 + .7 + prof)
    s = -1 if n > 1 else 1
    for x, w, alto in ((0, 7, 6), (-14, 4.5, 3.6), (14, 4.5, 3.6))[:1 if n < 3 else 3]:
        z = hf + (alto if n > 2 else alto * .6)
        r += caja(x, y + s * .5, w * 2, 1, 0, hf, ladr, te=crema, v=(3, max(1, int(hf) // 3)))
        r.append(cara([(x - w, y, hf), (x + w, y, hf), (x, y, z)], ladr, .6, dos=1, cerca=3))
        for q in ((x - w, hf), (x + w, hf)):
            r.append(linea((q[0], y, q[1]), (x, y, z), col=crema, f=.6, cerca=4))
    if n > 1:
        for k in range(3 if n < 4 else 5):
            yy = y - 1.6 - k * 1.1
            r += caja(0, yy, 8 + k * 2.6, 1.2, 0, max(.3, 2.4 - k * .55), crema)
        for q in r[-(5 * (3 if n < 4 else 5)):]:
            q['cerca'] = 4
    if n == 1:
        return r + cartel(nom, ancho)
    L = letrero((24.6 + prof + 1.3, 17.6 + prof + 1.3, 14), 0, hf * .5, max(4.6, hf * .95), nom, 20, ancho)
    for q in L:
        q['cerca'] = 6
    if n > 4:
        for sx in (-1, 1):
            r += torre(sx * 38, 28, 27)
    return r + L


def _celtico(n, cl, nom, ancho):
    ladr = hx('9c4a36')
    a, b = cl['c'][0], cl['b']
    col = lambda i: a if i % 4 < 2 else b
    prof, h = [(5, 4.4), (6, 7), (8, 12), (11, 19), (13, 23)][n - 1]
    r = []
    altas = (('n', 46),) if n == 1 else (('n', 48), ('o', 32), ('e', 32))
    for k, (lado, largo) in enumerate(altas):
        t, p = recta(lado, largo, .6, .6 + prof, .8, h, col, hx('b9b6b2'), k / 4, v=(2, 3))
        r += t
        if n > 2:
            r += techo_recto(p, .6 + prof * .3, .6 + prof + 1, h + 4, h + 3, hx('5d636c'), BLANCO)
            z = h + 7 if n > 3 else h + 5.5
            esq = [p(u, .6 + prof + 1.4, z) for u in (0, .25, .5, .75, 1)]
            for i in range(4):
                r.append(linea(esq[i], esq[i + 1], f=k / 4, cerca=4.5))
                r.append(linea(esq[i], p((i + .5) / 4, .6 + prof + 1, h + 3), f=k / 4, cerca=4.5))
                r.append(linea(p((i + .5) / 4, .6 + prof + 1, h + 3), esq[i + 1], f=k / 4, cerca=4.5))
            for u in (0, 1):
                q = p(u, .6 + prof + 1.4, z)
                r.append(linea((q[0], q[1], 0), q, f=k / 4, cerca=4.5))
    if n == 1:
        return r + cartel(nom, ancho)
    baja = min(6.5, h)
    t, p = recta('s', 48, .6, 6, .8, baja, col, ladr, .5, v=(2, 2))
    r += t
    if n > 2:
        r += techo_recto(p, 3, 6.6, baja + 2.8, baja + 2, hx('7a3527'), BLANCO)
    L = letrero((30, 23.2, 14), 0, 1.2, max(4.6, baja * .85), nom, 21, ancho)
    for q in L:
        q['cerca'] = 6
    return r + L


# ════════════════════════════════════════════════════════════ qué club es de qué forma
ARMA = {'camp': camp, 'arena': arena, 'bombo': bombo}
ARMA.update({k: (lambda n, cl, nom, ancho, _k=k: anillo(_k, n, cl, nom, ancho)) for k in ANILLOS})
ARMA.update({k: (lambda n, cl, nom, ancho, _k=k: rectas(_k, n, cl, nom, ancho)) for k in ('ladrillo', 'kop')})
ARMA.update({k: (lambda n, cl, nom, ancho, _k=k: _cuenca_estadio(_k, n, cl, nom, ancho)) for k in CUENCOS})
ARMA.update(villa=_villa, celtico=_celtico)

CLUBES = {
    'FC Farcelona': 'camp', 'Bayerna de Munich': 'arena', 'Boca Grande': 'bombo', 'Real Vardrid': 'lamas',
    'Patetico de Madriz': 'corona', 'Manchester Billete': 'ola', 'City Rojo': 'ladrillo', 'Pool de Higado': 'kop',
    'Arsenal Pechofrio': 'vidrio', 'Spurs sin Copas': 'muro_vidrio', 'Borussia Dormund': 'amarillo',
    'Milan Abuelo': 'torres', 'Inter de Milan Roto': 'torres', 'Paris Saint-Gayman': 'aletas',
    'River Au': 'abierta', 'Flamenguito': 'redonda', 'Flumando': 'redonda', 'Piamonte Calcio': 'mastiles',
    'Narconal': 'pista', 'Poderoso de la Montaña Rusa': 'pista',
    'Boca Amargo': 'bombo',
    'Leicester Milagrito': 'leicester', 'Newcastle Petrodolar': 'urraca', 'Aston Villano': 'villa',
    'Chelsea Guarderia': 'guarderia', 'Everton Caramelo': 'caramelo', 'Flaco de bilbao': 'leon',
    'Betis Manque Pierda': 'manque', 'Sevilla Sin Monchi': 'mosaico', 'Valencia Sin Estadio': 'murcielago',
    'Real Suciedad': 'membrana', 'Stuttgarra': 'rueda', 'Salchicha de Frankfurt': 'cubo',
    'Berlina Rellena': 'columnas', 'Schalke Cero Puntos': 'tapa', 'Napoli Pizzeria': 'acero',
    'Roma Imperio Caido': 'imperio', 'Lazio Aguila Calva': 'imperio', 'Fiorentina Violeta Marchita': 'violeta',
    'Genoa Pesto': 'cuatro_torres', 'Sampdoria Sin Mancini': 'cuatro_torres', 'Olympique Marsellesa': 'olas',
    'Benfica Maldito': 'arcos', 'Puerto FC': 'puerto', 'Ajax de Amsterdamnada': 'disco',
    'Celtic de Glasgow Lluvioso': 'celtico', 'Corriendo': 'tambor', 'Palmerinha': 'palmeral',
    'Palmeirras': 'palmeral', 'Pobres Vagos': 'cerro', 'Independiente Chanda fe': 'cerro',
    'Junior daddy': 'cemento', 'ABerica de Cali': 'diablo',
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
    'leicester': 'El Cajón del Milagro: un piso, techo parejo y vidrio azul',
    'urraca': 'El Petrocastillo: media cancha en las nubes y media en el suelo',
    'villa': 'La Villa Ladrillo: frontones, escalinata y mucha abuela orgullosa',
    'guarderia': 'El Jardín de Niños: tres pisos a un lado y hotel con siesta incluida',
    'caramelo': 'El Barril del Muelle: ladrillo, chapa curva y olor a pescado',
    'leon': 'La Caja de las Aletas: blanco torcido y brillo rojo',
    'manque': 'La Olla del Manque Pierda: tres lados altos y uno de consuelo',
    'mosaico': 'La Bombonera de Mosaico: roja, con azulejos y sombra para pocos',
    'murcielago': 'La Cueva Empinada: tribunas de vértigo y siluetas naranjas',
    'membrana': 'La Pecera: membrana azul que sube y baja como las ilusiones',
    'rueda': 'La Rueda de Bici: lona blanca en gajos y radios',
    'cubo': 'El Cubo Colgante: cables, pantallas y salchicha',
    'columnas': 'El Coliseo Relleno: columnas de piedra, pista azul y un mordisco',
    'tapa': 'La Olla con Tapa: cerrada, para que no se escapen los puntos',
    'acero': 'La Jaula de la Pizza: concreto, pista y andamio eterno',
    'imperio': 'El Óvalo del Imperio: ancho, bajo y con aro blanco',
    'violeta': 'La Letra D: sin techo, con torre y caracoles',
    'cuatro_torres': 'Las Cuatro Torres: una caja con esquinas de castillo',
    'olas': 'El Mar Picado: un techo blanco que marea',
    'arcos': 'Los Cuatro Arcos: rojos y por encima de cualquier maldición',
    'puerto': 'El Mirador del Puerto: techo ondulado y esquinas con vista',
    'disco': 'El Disco Volador: redondo, con dos arcos y techo que corre',
    'celtico': 'Las Tres Murallas: altísimas, y una bajita por la lluvia',
    'tambor': 'El Tambor: cilindro perfecto y torre de vigilancia',
    'palmeral': 'La Lata Ventilada: láminas de metal y escenario para conciertos',
    'cerro': 'La Olla del Cerro: dos pisos, dos viseras y montaña al fondo',
    'cemento': 'El Coloso del Calor: concreto, rampas, columnas en V y palmeras',
    'diablo': 'El Infiernillo: dos techos curvos y faroles altísimos',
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
    'leicester': ['Una grada y el sueño intacto', 'La vuelta completa', 'El cuenco crece',
        'El Cajón del Milagro', 'La puerta grande de los campeones'],
    'urraca': ['Una grada de urraca', 'La vuelta baja', 'Primeros ladrillos de petróleo',
        'El muro y el techo de vidrio', 'Más barriles, más altura'],
    'villa': ['Una tribuna de ladrillo', 'Cuatro lados y escalones', 'Techos y frontones',
        'La casona completa', 'La mansión ampliada'],
    'guarderia': ['Una grada y pañales', 'La vuelta baja', 'Segundo piso y hotelito',
        'La tribuna grande', 'Hotel con más camas'],
    'caramelo': ['Una grada en el muelle', 'La vuelta de ladrillo', 'Segundo piso',
        'El techo de barril', 'Barril con más curva'],
    'leon': ['Cuatro aletas y ganas', 'La caja baja', 'Aletas y brillo',
        'La envoltura completa', 'Más alta y más torcida'],
    'manque': ['Una grada verdiblanca', 'La vuelta baja', 'Se levantan tres lados',
        'La olla a cielo abierto', 'Todavía más alta'],
    'mosaico': ['Una grada y sin Monchi', 'La vuelta roja', 'Segundo piso y azulejos',
        'La visera del lateral', 'Más alta y más azulejos'],
    'murcielago': ['Una grada y el plano', 'El primer anillo', 'Segundo anillo, ahora sí',
        'La pared de vértigo', 'La obra terminada (en serio)'],
    'membrana': ['Una ola de plástico', 'El cuenco bajo', 'La membrana aparece',
        'La pecera azul', 'Olas más grandes'],
    'rueda': ['Una grada en dos ruedas', 'La vuelta baja', 'Primeros radios',
        'La rueda completa', 'Rueda de competición'],
    'cubo': ['Una grada y mostaza', 'El óvalo bajo', 'El cubo cuelga',
        'Techo y cables', 'Pantallas tamaño salchicha'],
    'columnas': ['Cuatro columnas', 'El óvalo con pista', 'Segundo anillo',
        'Las columnas y el techo', 'Piedra para otro siglo'],
    'tapa': ['Una grada y cero puntos', 'La vuelta baja', 'Segundo piso',
        'Le ponen la tapa', 'Tapa más alta'],
    'acero': ['Una grada y masa', 'El óvalo con pista', 'Los fierros asoman',
        'El esqueleto y el techo', 'Horno ampliado'],
    'imperio': ['Una grada romana', 'El óvalo con pista', 'Segundo anillo',
        'El aro blanco', 'El imperio contraataca'],
    'violeta': ['Una grada marchita', 'La D chiquita', 'Torre y escaleras',
        'La D completa', 'La D en mayúscula'],
    'cuatro_torres': ['Una grada y cuatro pilotes', 'La caja baja', 'Torres que asoman',
        'Techos y torreones', 'Torres de récord'],
    'olas': ['Una grada con brisa', 'La olla baja', 'Segundo anillo',
        'El techo en olas', 'Marejada total'],
    'arcos': ['Una grada y un arquito', 'La vuelta baja', 'Aparecen los arcos',
        'Arcos y techo', 'Arcos hasta el cielo'],
    'puerto': ['Una grada con vista', 'La vuelta baja', 'Segundo piso y barrio',
        'El techo de cristal', 'Más pisos sobre el puerto'],
    'disco': ['Una grada en órbita', 'El disco bajo', 'Los dos arcos',
        'El techo corredizo', 'Listo para despegar'],
    'celtico': ['Una tribuna bajo la lluvia', 'Cuatro lados', 'Vigas y techos',
        'Las tres murallas', 'Murallas hasta las nubes'],
    'tambor': ['Una grada en círculo', 'El cilindro bajo', 'Segundo piso y torre',
        'El aro de techo', 'Torre que ve el futuro'],
    'palmeral': ['Cuatro latas y un sueño', 'La vuelta baja', 'Láminas y escenario',
        'La envoltura de metal', 'Gira mundial'],
    'cerro': ['Una grada y el cerro', 'La olla baja', 'Segundo piso',
        'Techo en los laterales', 'La olla crecida'],
    'cemento': ['Una grada y una palmera', 'La olla baja', 'Rampas y segundo piso',
        'El coloso abierto', 'Coloso con más sombra de palma'],
    'diablo': ['Una grada con tridente', 'El óvalo bajo', 'Segundo piso y faroles',
        'Los techos curvos', 'Faroles para verlo desde el cielo'],
}


# ════════════════════════════════════════════════════════════ la tercera tanda (estadio_piezas_a, _b, _c y _d)
def _sumar():
    from alpha_football.ui import estadio_piezas_mas as X
    X.reunir()
    for destino, nuevos in ((CLUBES, X.CLUBES), (FIG, X.FIG), (CUENCOS, X.CUENCOS), (TITULOS, X.TITULOS), (NIVELES, X.NIVELES)):
        destino.update(nuevos)
    ARMA.update({k: (lambda n, cl, nom, ancho, _k=k: _cuenca_estadio(_k, n, cl, nom, ancho)) for k in X.CUENCOS})


_sumar()
