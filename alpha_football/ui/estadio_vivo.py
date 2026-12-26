"""
ALPHA FOOTBALL — Estadios en 3D de líneas de manga: la escena completa de un club, girando y con gente.

Las piezas vienen de estadio_piezas.py; aquí se proyectan y se pintan (algoritmo del pintor).
Los nombres llegan como texto: partes = (marca, propio). La marca puede ir vacía.
"""
import math
import os
from collections import OrderedDict

import pygame

from alpha_football import identidad
from alpha_football.ui import estadio_piezas as P

PI = math.pi
T = P.NEGRO
LIMITE = 24
_PIT = .80
_CP, _SP = math.cos(_PIT), math.sin(_PIT)
_PER = .0045
_FUENTE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'fuentes', 'Teko-Bold.ttf')

# colores exactos de los tres clubes de muestra: (principal, fondo, acento, marca)
MUESTRA = {
    'FC Farcelona': ('a50044', '004d98', 'edbb00', 'edbb00'),
    'Bayerna de Munich': ('c40d2e', '7c1024', 'ffffff', 'ffc93c'),
    'Boca Grande': ('00387e', '001f4a', 'f6b900', 'f6b900'),
}


# ════════════════════════════════════════════════════════════ club: forma, colores, textos
def _nombres(club) -> list:
    if isinstance(club, str):
        return [club]
    leer = club.get if isinstance(club, dict) else (lambda k: getattr(club, k, None))
    return [n for n in (leer('nombre'), leer('nombre_original')) if n]


def _clave_forma(club) -> str:
    return next((P.CLUBES[n] for n in _nombres(club) if n in P.CLUBES), 'general')


def forma(club) -> str:
    return 'general' if _clave_forma(club) == 'general' else 'propia'


def yaw_de(club) -> float:
    return .3 if _clave_forma(club) == 'bombo' else .32


def titulo(club) -> str:
    return P.TITULOS[_clave_forma(club)]


def niveles(club) -> list:
    return list(P.NIVELES[_clave_forma(club)])


def _lum(c):
    return .299 * c[0] + .587 * c[1] + .114 * c[2]


def _por(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def colores(club) -> dict:
    """c = [principal, fondo, acento], b = segundo color de la tribuna, m = color de la marca."""
    ficha = identidad.de(club)
    propia = None if isinstance(club, str) else (
        club.get('identidad') if isinstance(club, dict) else getattr(club, 'identidad', None))
    muestra = next((MUESTRA[n] for n in _nombres(club) if n in MUESTRA), None)
    if muestra and not propia:
        a, f, y, m = (P.hx(v) for v in muestra)
        return {'c': [a, f, y], 'b': f if a == P.hx('a50044') else (255, 255, 255), 'm': m}
    a, b = tuple(ficha['principal'][:3]), tuple(ficha['secundario'][:3])
    if sum(abs(x - y) for x, y in zip(a, b)) < 90:
        b = T if _lum(a) > 128 else P.BLANCO
    fondo = _por(a, .62) if _lum(a) > 55 else tuple(min(255, v + 38) for v in a)
    marca = b if _lum(b) > 140 else (255, 201, 60)
    return {'c': [a, fondo, b], 'b': b, 'm': marca}


# ════════════════════════════════════════════════════════════ utilidades de caché
def _lru(cache: OrderedDict, clave, crear, limite=LIMITE):
    v = cache.get(clave)
    if v is None:
        v = cache[clave] = crear()
        while len(cache) > limite:
            cache.popitem(last=False)
    else:
        try:
            cache.move_to_end(clave)
        except KeyError:                                    # la sacó el hilo del taller, que también pinta estadios
            cache[clave] = v
    return v


_GEO: OrderedDict = OrderedDict()
_FONDOS: OrderedDict = OrderedDict()
_SUELOS: OrderedDict = OrderedDict()
_LAMINAS: OrderedDict = OrderedDict()
_GLIFOS: OrderedDict = OrderedDict()
_BASES: dict = {}
_ARBOLES: dict = {}
_GENTE: dict = {}
_FUENTE_L: list = []
_YAW: dict = {}                 # último giro por vista, para saber si está girando
GIRO = .008                     # radianes entre cuadros a partir de los cuales se quita detalle


def olvidar() -> None:
    for c in (_GEO, _FONDOS, _SUELOS, _LAMINAS, _GLIFOS, _BASES, _ARBOLES, _GENTE, _YAW):
        c.clear()
    _FUENTE_L.clear()


# ════════════════════════════════════════════════════════════ letras
def _fuente():
    if not _FUENTE_L:
        if not pygame.font.get_init():
            pygame.font.init()
        f = pygame.font.Font(_FUENTE, 120)
        m = f.render('H', True, T).get_bounding_rect()
        _FUENTE_L.extend([f, m.top, m.height])
    return _FUENTE_L


def _ancho_letra(ch: str) -> float:
    """Ancho de la letra respecto al alto de su celda (como la fuente del ejemplo)."""
    f, _, cap = _fuente()
    return f.size(ch)[0] / cap * .66


def _base_glifo(ch, color, borde):
    """La letra grande y centrada en su caja: (imagen, avance, margen, línea base, alto de mayúscula)."""
    clave = (ch, color, borde)
    v = _BASES.get(clave)
    if v is None:
        if len(_BASES) > 400:
            _BASES.clear()
        f, arriba, cap = _fuente()
        r = round(cap * .11)
        cara = f.render(ch, True, color)
        adv = f.size(ch)[0]
        s = pygame.Surface((adv + 2 * r, cara.get_height() + 2 * r), pygame.SRCALPHA)
        if borde:
            negra = f.render(ch, True, T)
            for i in range(16):
                a = 2 * PI * i / 16
                s.blit(negra, (r + round(r * math.cos(a)), r + round(r * math.sin(a))))
        s.blit(cara, (r, r))
        v = _BASES[clave] = (s, adv, r, r + arriba + cap, cap)
    return v


def _glifo(ch, color, borde, w, h, sube, inc=0.0):
    """La letra escalada a su celda (w x h) con las columnas corridas `sube` px de izquierda a derecha.
    `inc` es cuánto se corre en horizontal el pie respecto a la cabeza (letras acostadas en la grada)."""
    base, adv, r, linea, cap = _base_glifo(ch, color, borde)
    sx, sy = 2 * w / adv, 2 * h * .92 / cap
    ancho, alto = max(1, round(base.get_width() * sx)), max(1, round(base.get_height() * sy))
    img = pygame.transform.smoothscale(base, (ancho, alto))
    mx, total = r * sx, 2 * sube
    dys = [round(total * (i - mx) / (2 * w)) for i in range(ancho)]
    bajo, sobra = min(dys), max(dys) - min(dys)
    out = pygame.Surface((ancho + (ancho & 1), alto + sobra + ((alto + sobra) & 1)), pygame.SRCALPHA)
    lote, i = [], 0
    while i < ancho:
        j = i
        while j < ancho and dys[j] == dys[i]:
            j += 1
        lote.append((img, (i, dys[i] - bajo), (i, 0, j - i, alto)))
        i = j
    out.blits(lote, False)
    ox, oy = -mx, bajo - linea * sy
    k = inc / h if h else 0.0
    if abs(k) > .06:
        dxs = [round(k * (j + oy)) for j in range(out.get_height())]
        izq = min(dxs)
        torcida = pygame.Surface((out.get_width() + max(dxs) - izq + 1 & ~1, out.get_height()), pygame.SRCALPHA)
        torcida.blits([(out, (d - izq, j), (0, j, out.get_width(), 1)) for j, d in enumerate(dxs)], False)
        out, ox = torcida, ox + izq
    out = pygame.transform.smoothscale(out, (max(1, out.get_width() // 2), max(1, out.get_height() // 2)))
    return out, ox / 2, oy / 2


# ════════════════════════════════════════════════════════════ geometría preparada
def _mezcla(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _azar(i, k):
    v = math.sin(i * 91.7 + k * 37.3) * 4371.3
    return v - math.floor(v)


_M = math.hypot(-.45, -.55, .7)
_LUZ = (-.45 / _M, -.55 / _M, .7 / _M)
_PIELES = [P.hx('f1c7a2'), P.hx('8d5a3b'), P.BLANCO, T]


def _sombrear(c, k):
    return _por(c, k)


def _preparar(piezas, chico):
    """Junta todos los puntos 3D de las piezas en una lista, con sus índices: se proyecta todo de una vez."""
    pts, caras = [], []

    def mas(p):
        pts.append(p)
        return len(pts) - 1

    for q in piezas:
        c = {'f': q.get('f') or 0, 'cerca': q.get('cerca') or 0, 'ini': len(pts)}
        V = q['p']
        for v in V:
            mas(v)
        c['nv'] = len(V)
        if 'l' in q:
            c.update(tipo=1, l=q['l'], col=q['c'], borde=q['borde'])
        elif 'lin' in q:
            c.update(tipo=2, col=q['c'])
        else:
            c.update(tipo=0, dos=q.get('dos') or 0)
            A, B, D = V[0], V[1], V[3] if len(V) > 3 else V[2]
            u = (B[0] - A[0], B[1] - A[1], B[2] - A[2])
            v = (D[0] - A[0], D[1] - A[1], D[2] - A[2])
            nx, ny, nz = u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]
            m = math.hypot(nx, ny, nz) or 1
            k = (nx * _LUZ[0] + ny * _LUZ[1] + nz * _LUZ[2]) / m
            if c['dos']:
                k = abs(k)
            luz = .80 + .3 * max(-.3, k)
            base = q.get('liso') or q.get('liso_muro') or q['c']
            c['col'] = _sombrear(base, max(luz, .95) if q.get('liso') else luz)
            c['rombo'] = q.get('rombo')
            c['grada'] = 'gente' in q

            def E(a, b, V=V):
                return _mezcla(_mezcla(V[0], V[1], a), _mezcla(V[3], V[2], a), b)

            if c['grada']:
                g = q['gente']
                filas = 2 if chico else 4
                largo = math.dist(V[0], V[1])
                nf = []
                for r in range(filas):
                    w0 = (r + .5) / filas
                    a, b = E(0, w0), E(1, w0)
                    gente = []
                    nP = max(2, round(largo / .8))
                    for z in range(nP):
                        a1 = _azar(g * 31 + r * 7, z)
                        if a1 < .16:
                            continue
                        if q.get('bufandas'):
                            col = P.BLANCO if a1 > .55 else P.hx('f6c500') if a1 > .32 else T
                        else:
                            col = _PIELES[0 if a1 > .62 else 1 if a1 > .38 else 2 if a1 > .27 else 3]
                        gente.append((mas(E((z + .5) / nP, w0)), col, a1 > .6))
                    nf.append((mas(a), mas(b), gente))
                c['filas'], c['g'], c['ancha'] = nf, g, 2 if q.get('bufandas') else 1
            if q.get('banda'):
                c['banda'] = ([mas(E(0, .78)), mas(E(1, .78)), mas(E(1, .93)), mas(E(0, .93))],
                              _sombrear(q['banda'], luz + .05))
            if q.get('lamas'):
                k_ = q['lamas']
                c['lamas'] = [(mas(E(0, (j + .5) / k_)), mas(E(1, (j + .5) / k_))) for j in range(k_)]
            palco = q.get('palco') if q.get('palco') and abs(ny) / m > .9 else None
            rej = palco or q.get('v')
            if rej and (q.get('v') or ny < 0):
                C, R = rej
                huecos = []
                for i in range(C):
                    for j in range(R):
                        a0, a1 = (i + .16) / C, (i + .84) / C
                        b0, b1 = (j + .3) / R, (j + .8) / R
                        cuad = [mas(E(a0, b0)), mas(E(a1, b0)), mas(E(a1, b1)), mas(E(a0, b1))]
                        col = (P.hx('fff1b8') if (i + j) % 4 else P.hx('9fd4ea')) if palco else \
                            P.BLANCO if q.get('luz') else T
                        cabezas = []
                        if palco and not chico:
                            cabezas = [mas(E(a0 + (a1 - a0) * (.3 + .4 * z), b0 + (b1 - b0) * .34))
                                       for z in range(2)]
                        huecos.append((cuad, col, cabezas))
                c['huecos'], c['palco'] = huecos, bool(palco)
        caras.append(c)
    return {'pts': pts, 'caras': caras}


def _geometria(clave_forma, n, cl, partes, chico):
    nom = []
    marca, propio = partes
    if marca:
        nom.append((marca + ' ', cl['m']))
    if propio:
        nom.append((propio, P.BLANCO))
    clave = (clave_forma, n, tuple(cl['c']), cl['b'], cl['m'], marca, propio, chico)

    def crear():
        piezas = P.ARMA[clave_forma](n, cl, nom, _ancho_letra)
        g = _preparar(piezas, chico)
        g['alto'] = max(v[2] for v in g['pts'])
        g['borde'] = max((math.hypot(v[0] / 25, v[1] / 18.5) for q in piezas if 'gente' in q for v in q['p']),
                         default=1.2)
        return g

    return _lru(_GEO, clave, crear)


# ════════════════════════════════════════════════════════════ fondo y suelo
def _camara(w, h, yaw, zoom):
    s = min(w / 92, h / 71) * zoom
    X, Y = w / 2, h * .53
    cy, sy = math.cos(yaw), math.sin(yaw)

    def f(x, y, z=0.0):
        a, b = x * cy + y * sy, -x * sy + y * cy
        d = b * _CP - z * _SP
        k = s / (1 + d * _PER)
        return (X + a * k, Y - (b * _SP + z * _CP) * k)

    return f, s, cy, sy


def _fondo(w, h, c0, c1, montes):
    def crear():
        esc = 2
        g = pygame.Surface((w * esc, h * esc))
        g.fill(c0)
        paso = max(9, w / 80)
        y = 0.0
        while y < h * .62:
            x = (int(y / (paso * .87)) % 2) * paso / 2
            R = paso * .55 * (1 - y / (h * .62))
            if R > .6:
                while x < w + paso:
                    pygame.draw.circle(g, c1, (round(x * esc), round(y * esc)), round(R * esc))
                    x += paso
            y += paso * .87
        if montes:
            for k, (col, base, picos) in enumerate((
                    (_por(c1, .9), .42, ((.05, .18), (.27, .09), (.47, .22), (.68, .07), (.9, .2))),
                    (_por((70, 110, 80), 1), .5, ((.0, .34), (.17, .2), (.36, .37), (.6, .24), (.82, .33),
                                                  (1.0, .21))))):
                pts = [(0, h * esc)]
                for i, (x, y) in enumerate(picos):
                    pts.append((x * w * esc, y * h * esc))
                    if i + 1 < len(picos):
                        pts.append(((x + picos[i + 1][0]) / 2 * w * esc, base * h * esc))
                pts.append((w * esc, h * esc))
                pygame.draw.polygon(g, col, pts)
                pygame.draw.lines(g, T, False, pts[1:-1], 3)
        return pygame.transform.smoothscale(g, (w, h))

    return _lru(_FONDOS, (w, h, c0, c1, montes), crear, 6)


def _relleno(g, col, pts, borde=None, grosor=1):
    pygame.draw.polygon(g, col, pts)
    if borde is None:
        pygame.draw.aalines(g, col, True, pts)
    else:
        if grosor > 1:
            pygame.draw.lines(g, borde, True, pts, grosor)
        pygame.draw.aalines(g, borde, True, pts)


def _suelo(g, w, h, yaw, zoom, clave_forma, n, lw):
    f, s, _, _ = _camara(w, h, yaw, zoom)
    el = lambda A, B: [f(A * math.cos(i * PI / 30), B * math.sin(i * PI / 30)) for i in range(60)]
    grueso = max(1, round(lw * 1.6))
    _relleno(g, T, el(62, 54))
    _relleno(g, P.hx('7fb765'), el(61, 53))
    _relleno(g, P.hx('efe7d8'), el(52, 44.5), T, grueso)
    F = P.FIG[clave_forma]
    hmax = [0, 5, 8, 13, 19, 22][n] * .9
    borde = [0, 5, 7, 12, 16, 17][n]
    pts = []
    for i in range(60):
        x, y, _ = P.pt(F, borde, i * PI / 30, 0)
        pts.append(f(x + hmax * .55, y + hmax * .35))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    caja = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 2, int(max(ys) - min(ys)) + 2)
    caja = caja.clip(g.get_rect())
    if caja.w and caja.h:
        sombra = pygame.Surface(caja.size)
        sombra.set_colorkey((255, 0, 255))
        sombra.fill((255, 0, 255))
        pygame.draw.polygon(sombra, (20, 18, 30), [(x - caja.x, y - caja.y) for x, y in pts])
        sombra.set_alpha(77)
        g.blit(sombra, caja)
    _relleno(g, P.hx('4f9a43'), [f(*P.pt(F, 0, i * PI / 30, 0)[:2]) for i in range(60)], T)
    for i in range(10):
        a = -21 + 4.2 * i
        _relleno(g, P.hx('5fae4e') if i % 2 else P.hx('72c05f'),
                 [f(a, -13.6), f(a + 4.2, -13.6), f(a + 4.2, 13.6), f(a, 13.6)])

    def li(q):
        pts_ = [f(*v) for v in q]
        if lw >= 1.5:
            pygame.draw.lines(g, P.BLANCO, True, pts_, 2)
        pygame.draw.aalines(g, P.BLANCO, True, pts_)

    li([(-20, -12.8), (20, -12.8), (20, 12.8), (-20, 12.8)])
    li([(0, -12.8), (0, 12.8)])
    li([(3.6 * math.cos(i * PI / 12), 3.6 * math.sin(i * PI / 12)) for i in range(24)])
    for z in (-1, 1):
        li([(z * 20, -6.5), (z * 13.6, -6.5), (z * 13.6, 6.5), (z * 20, 6.5)])


# ════════════════════════════════════════════════════════════ árboles y gente
def _arbol(g, f, s, x, y, r):
    base, copa = f(x, y, 0), f(x, y, 3.4)
    R = max(2, round(r * s / (1 + 0)))
    img = _ARBOLES.get(R)
    if img is None:
        lado = R * 2 + 4
        big = pygame.Surface((lado * 3, lado * 3), pygame.SRCALPHA)
        c = lado * 3 // 2
        pygame.draw.circle(big, T, (c, c), R * 3 + 2)
        pygame.draw.circle(big, P.hx('2f7d3b'), (c, c), R * 3 - 2)
        pygame.draw.circle(big, P.hx('56a852'), (round(c - R * .84), round(c - R * .9)), round(R * 3 * .58))
        img = _ARBOLES[R] = pygame.transform.smoothscale(big, (lado, lado))
    g.fill(P.hx('6b4326'), (base[0] - s * .3, copa[1], max(1, s * .6), max(1, base[1] - copa[1])))
    g.blit(img, (copa[0] - img.get_width() / 2, copa[1] - img.get_height() / 2))


_PASEO = [(20 + _azar(i, 1) * 4, _azar(i, 2) * 2 * PI, (1 if i % 2 else -1) * (.012 + _azar(i, 3) * .016),
           i % 5, _azar(i, 4)) for i in range(34)]
_ARB = []
for _i in range(30):
    _t = 2 * PI * (_i + .5) / 30
    _ARB.append((56.5 * math.cos(_t), 48.7 * math.sin(_t), 1.6 + _azar(_i, 5) * .8))


def _persona(cl, c, fase, dir_, k):
    """Gente con cabeza, pelo, camiseta y piernas; en caché por paso."""
    clave = (tuple(cl['c']), c, fase, dir_, k)
    img = _GENTE.get(clave)
    if img is None:
        if len(_GENTE) > 1500:
            _GENTE.clear()
        e = 4
        K = k * e
        w, h = round(k * .9) + 4, round(k * 1.12) + 4
        big = pygame.Surface((w * e, h * e), pygame.SRCALPHA)
        x, y = w * e / 2, (h - 2) * e
        t = fase * 2 * PI / 8
        s = math.sin(t) * .16 * K
        bal = abs(math.cos(t)) * .03 * K
        piel = [P.hx('f1c7a2'), P.hx('8d5a3b'), P.hx('d9a072'), P.hx('5e3a26'), P.hx('f1c7a2')][c]
        tela = [cl['c'][0], cl['c'][2], P.BLANCO, cl['c'][1], cl['c'][2]][c]
        pygame.draw.ellipse(big, (0, 0, 0, 64), (x - K * .16, y - K * .09, K * .56, K * .18))

        def L(a, b, co, ancho):
            for col, gr in ((T, ancho + K * .07), (co, ancho)):
                gr = max(1, round(gr))
                pygame.draw.line(big, col, a, b, gr)
                for p in (a, b):
                    pygame.draw.circle(big, col, p, gr / 2)

        cin, hom = y - K * .42 - bal, y - K * .76 - bal
        jean = P.hx('2b3650')
        L((x, cin), (x - s, y), jean, K * .1)
        L((x, cin), (x + s, y), jean, K * .1)
        L((x, hom), (x + s * 1.1, cin + K * .02), piel, K * .07)
        L((x, cin - K * .02), (x, hom), tela, K * .2)
        L((x, hom), (x - s * 1.1, cin + K * .02), piel, K * .07)
        cab = (x + dir_ * K * .02, hom - K * .16)
        pygame.draw.circle(big, T, cab, K * .132)
        pygame.draw.circle(big, piel, cab, K * .11)
        pelo = [P.hx('1b1310'), P.hx('1b1310'), P.hx('6b4326'), P.hx('1b1310'), P.hx('d9a441')][c]
        px, py = x - dir_ * K * .01, hom - K * .19
        pygame.draw.circle(big, pelo, (px, py), K * .12, draw_top_left=True, draw_top_right=True)
        img = _GENTE[clave] = (pygame.transform.smoothscale(big, (w, h)), w / 2, h - 2)
    return img


# ════════════════════════════════════════════════════════════ la escena
def _lim(t):
    return max(0.0, min(1.0, t))


def _rebote(t):
    t = _lim(t)
    c = 1.6
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def _pinta(g, club, nivel, partes, yaw, t, sube, chico, zoom):
    w, h = g.get_size()
    cl = colores(club)
    k_forma = _clave_forma(club)
    n = max(1, min(5, int(nivel)))
    f, s, cy, sy = _camara(w, h, yaw, zoom)
    lw = max(.6, min(2.0, s * .14))
    montes = bool((P.ANILLOS.get(k_forma) or P.CUENCOS.get(k_forma, {})).get('montes'))
    g.blit(_fondo(w, h, tuple(cl['c'][0]), tuple(cl['c'][1]), montes), (0, 0))
    _suelo(g, w, h, yaw, zoom, k_forma, n, lw)
    geo = _geometria(k_forma, n, cl, partes, chico)

    vista = (k_forma, n, w, h)
    gira = not chico and abs(yaw - _YAW.get(vista, yaw)) > GIRO
    if len(_YAW) > 64:
        _YAW.clear()
    _YAW[vista] = yaw

    # proyección de todos los puntos
    X, Y = w / 2, h * .53
    pts, caras = geo['pts'], geo['caras']
    S, D = [None] * len(pts), [0.0] * len(pts)
    esc = None
    if sube < 1:
        esc = [1.0] * len(pts)
        for i, c in enumerate(caras):
            e = _rebote(sube * 1.7 - c['f'] * .7)
            fin = caras[i + 1]['ini'] if i + 1 < len(caras) else len(pts)
            esc[c['ini']:fin] = [e if e > .02 else 0.0] * (fin - c['ini'])
    spcp = s * _SP
    cps = s * _CP
    for i, (x, y, z) in enumerate(pts):
        if esc is not None:
            z *= esc[i]
        a = x * cy + y * sy
        b = y * cy - x * sy
        d = b * _CP - z * _SP
        k = 1 / (1 + d * _PER)
        S[i] = (X + a * s * k, Y - (b * spcp + z * cps) * k)
        D[i] = d

    items = []
    for c in caras:
        if esc is not None and not esc[c['ini']]:
            continue
        ini, nv = c['ini'], c['nv']
        if nv == 4:
            d = (D[ini] + D[ini + 1] + D[ini + 2] + D[ini + 3]) / 4
        else:
            d = sum(D[ini:ini + nv]) / nv
        q = c['cerca']
        if d < 0 and -30 < q < 0:             # los cerros y muros del fondo, vistos desde atrás, quedan delante
            q = -q
        items.append((d - q, 0, c))
    for a in _ARB:
        items.append((a[1] * cy * _CP - a[0] * sy * _CP - 2 * _SP, 1, a))
    if not chico:
        for r, t0, v, color, fase in _PASEO:
            ang = t0 + v * t
            x, y, _ = P.pt((25, 18.5, 2.5), r, ang, 0)
            items.append(((y * cy - x * sy) * _CP - _SP, 2, (x, y, v, color, fase)))
    items.sort(key=lambda it: -it[0])

    poligono, aalines, lineas = pygame.draw.polygon, pygame.draw.aalines, pygame.draw.lines
    aaline, linea = pygame.draw.aaline, pygame.draw.line
    llenar = g.fill
    grueso = 2 if lw >= 1.5 else 1
    lado_w, lado_h = max(1, round(s * .3)), max(1, round(s * .34))
    k_persona = s * 2.1

    for _, tipo, c in items:
        if tipo == 1:
            _arbol(g, f, s, *c)
            continue
        if tipo == 2:
            x, y, v, color, fase = c
            b = f(x, y, 0)
            lado = 1 if f(x + 1, y, 0)[0] > b[0] else -1
            dir_ = (-1 if v > 0 else 1) * lado * (1 if (y or 1) > 0 else -1)
            prof = (y * cy - x * sy) * _CP
            img, ox, oy = _persona(cl, color, int((t * 7 + fase * 9) / (2 * PI) * 8) % 8, dir_,
                                   max(6, round(k_persona / (1 + prof * _PER))))
            g.blit(img, (b[0] - ox, b[1] - oy))
            continue
        ini, nv = c['ini'], c['nv']
        Q = S[ini:ini + nv]
        if c['tipo'] == 2:
            linea(g, T, Q[0], Q[1], max(2, round(lw * 2.4)))
            if lw >= 1.3:
                linea(g, c['col'], Q[0], Q[1], max(1, round(lw * .8)))
            else:
                aaline(g, c['col'], Q[0], Q[1])
            continue
        if nv == 4:
            (ax, ay), (bx, by), (cx_, cy_), (dx, dy) = Q
            area = (ax * by - bx * ay) + (bx * cy_ - cx_ * by) + (cx_ * dy - dx * cy_) + (dx * ay - ax * dy)
        else:
            area = sum(Q[i][0] * Q[(i + 1) % nv][1] - Q[(i + 1) % nv][0] * Q[i][1] for i in range(nv))
        if c['tipo'] == 1:
            if area >= -.2:
                continue
            bl, br, tr, tl = Q
            ancho = br[0] - bl[0]
            alto = ((bl[1] - tl[1]) + (br[1] - tr[1])) / 2
            if ancho < 1.5 or alto < 3:
                continue
            clave = (c['l'], c['col'], c['borde'], round(ancho * 2), round(alto * 2), round((br[1] - bl[1]) * 2),
                     round((bl[0] - tl[0]) * 2))
            img, ox, oy = _lru(_GLIFOS, clave, lambda: _glifo(
                c['l'], c['col'], c['borde'], clave[3] / 2, clave[4] / 2, clave[5] / 2, clave[6] / 2), 900)
            g.blit(img, (round(bl[0] + ox), round(bl[1] + oy)))
            continue
        grada = c['grada']
        if grada:
            if -.3 < area < .3:
                continue
            if not c['dos'] and area >= 0:
                continue
        elif not c['dos'] and area >= 0:
            continue
        col = c['col']
        if c['rombo']:
            i, j = c['rombo']
            on = (math.sin(i * .63 + j * .55 - t * 2.6) + 1) / 2
            col = _por(cl['c'][0] if on > .55 else P.hx('ff8d9f') if on > .42 else P.BLANCO, 1)
        poligono(g, col, Q)
        if grada:
            (ax, ay), _b, _c, (dx, dy) = Q
            sal = 0 if chico else math.sin(t * 3 + c['g'] * .7)
            ox, oy = 0.0, 0.0
            if sal > 0:
                ox, oy = (dx - ax) * .05 * sal, (dy - ay) * .05 * sal
            raya = _por(col, .72)
            for ia, ib, gente in c['filas']:
                if gira:
                    gente = gente[::2]
                else:
                    aaline(g, raya, S[ia], S[ib])
                for i, color, salta in gente:
                    px, py = S[i]
                    if salta:
                        llenar(color, (px - s * .15 + ox, py - s * .17 + oy, lado_w, lado_h))
                    else:
                        llenar(color, (px - s * .15, py - s * .17, lado_w * c['ancha'], lado_h))
        if grada:
            (lineas if gira else aalines)(g, _por(col, .35), True, Q)
        else:
            if grueso > 1 or gira:
                lineas(g, T, True, Q, grueso)
            if not gira:
                aalines(g, T, True, Q)
        if 'lamas' in c and not gira:
            osc = _por(col, .62)
            for ia, ib in c['lamas']:
                aaline(g, osc, S[ia], S[ib])
        if 'banda' in c:
            idx, bc = c['banda']
            q = [S[i] for i in idx]
            poligono(g, bc, q)
            aalines(g, T, True, q)
        if 'huecos' in c:
            palco = c['palco']
            for idx, hc, cabezas in c['huecos']:
                q = [S[i] for i in idx]
                poligono(g, hc, q)
                if palco:
                    if not gira:
                        aalines(g, T, True, q)
                    for i in cabezas:
                        px, py = S[i]
                        llenar(T, (px - s * .17, py - s * .3, max(1, round(s * .34)), max(1, round(s * .5))))
                elif not gira:
                    aalines(g, hc, True, q)


# las formas más anchas que las del ejemplo se miran un poco más de lejos
ZOOM = {'pista': .9, 'abierta': .9, 'kop': .93, 'torres': .93, 'mastiles': .93, 'amarillo': .93, 'ladrillo': .95,
        'leicester': .9, 'urraca': .77, 'villa': .9, 'guarderia': .8, 'caramelo': .87, 'leon': .84, 'manque': .81,
        'mosaico': .86, 'murcielago': .82, 'membrana': .88, 'rueda': .88, 'cubo': .9, 'columnas': .84, 'tapa': .89,
        'acero': .82, 'imperio': .87, 'violeta': .87, 'cuatro_torres': .81, 'olas': .81, 'arcos': .76,
        'puerto': .84, 'disco': .86, 'celtico': .8, 'tambor': .86, 'palmeral': .88, 'cerro': .87, 'cemento': .83,
        'diablo': .81,
        **dict.fromkeys(('general', 'camp', 'arena', 'bombo', 'lamas', 'corona', 'ola', 'vidrio', 'muro_vidrio', 'aletas', 'redonda'), 1.0)}


def _zoom_de(club) -> float:
    """Lo que hay que alejarse para que el nivel 5 quepa entero: lo pone la tabla o, si no está, se mide."""
    k = _clave_forma(club)
    if k not in ZOOM:
        pts = _geometria(k, 5, colores(club), ('', 'A'), True)['pts']
        f, _s, _c, _y = _camara(92, 71, yaw_de(club), 1.0)
        q = [f(*p) for p in pts]
        ZOOM[k] = min(1.0, 36 / max(1, 71 * .53 - min(p[1] for p in q)), 32 / max(1, max(p[1] for p in q) - 71 * .53),
                      45 / max(abs(p[0] - 46) for p in q))
    return ZOOM[k]


def dibujar(surface, rect, club, nivel, partes, yaw, t, sube=1.0, chico=False, zoom=None):
    """La escena completa dentro de `rect`: fondo del club, jardín, plaza, árboles, gente y el estadio."""
    rect = pygame.Rect(rect)
    if rect.w < 2 or rect.h < 2:
        return
    zoom = (zoom or (1.15 if chico else 1.0)) * _zoom_de(club)
    dentro = surface.get_rect().contains(rect)
    g = surface.subsurface(rect) if dentro else pygame.Surface(rect.size, 0, surface)
    _pinta(g, club, nivel, partes, yaw, t, sube, chico, zoom)
    if not dentro:
        surface.blit(g, rect)


def lamina(club, nivel, partes, talla=(352, 242), yaw=None) -> pygame.Surface:
    """El estadio quieto, guardado en caché."""
    yaw = yaw_de(club) if yaw is None else yaw
    cl = colores(club)
    clave = (_clave_forma(club), tuple(cl['c']), cl['b'], cl['m'], int(nivel), tuple(partes), tuple(talla),
             round(yaw, 3))

    def crear():
        s = pygame.Surface(talla)
        chico = talla[0] < 560
        dibujar(s, s.get_rect(), club, nivel, partes, yaw, 2.0, chico=chico)
        return s

    return _lru(_LAMINAS, clave, crear)
