# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — volúmenes sencillos vistos por una cámara: lo que usa la ciudad deportiva desde el dron.

El mundo se mide en unidades (una persona mide 2): x hacia el este, y hacia el norte, z hacia arriba. Cada `Solido` es convexo:
las caras que miran a la cámara se pintan sin ordenar. Entre sólidos manda `tapa`: dos cajas que no se tocan siempre tienen un
plano que las separa, y la que está del lado de la cámara es la que tapa. Así la profundidad es exacta y no depende de centros.
"""
from __future__ import annotations

import math
from bisect import bisect_left

import pygame

TINTA = (0, 0, 0)
LUZ = (-.46, -.62, .635)                # de dónde viene el sol
SOMBRA = (.42, .5)                      # cuánto se corre la sombra por cada unidad de alto
CERCA = 4.0                             # más cerca que esto de la cámara no se dibuja
LEJOS_MINIMO = 13.0                     # un volumen más cerca que esto está debajo del dron, fuera de la vista
EPS = 1e-6


def mezcla(a, b, f: float) -> tuple:
    """El color `a` con una parte `f` de `b`."""
    return (round(a[0] + (b[0] - a[0]) * f), round(a[1] + (b[1] - a[1]) * f), round(a[2] + (b[2] - a[2]) * f))


def brillo(c, f: float) -> tuple:
    return (min(255, round(c[0] * f)), min(255, round(c[1] * f)), min(255, round(c[2] * f)))


# ════════════════════════════════════════════════════════════ la cámara

class Camara:
    """Mira a (x, y, z) desde `dist` unidades, girada `giro` e inclinada `caida` (radianes). `foco`: aumento de la lente."""
    __slots__ = ('x', 'y', 'z', 'giro', 'caida', 'dist', 'foco', 'cx', 'cy', 'ojo', 'm', 'aumento')

    def __init__(self, x, y, z, giro, caida, dist, foco, cx, cy, aumento: float = 1.0):
        self.x, self.y, self.z, self.giro, self.caida, self.dist = x, y, z, giro, caida, dist
        self.foco, self.cx, self.cy, self.aumento = foco, cx, cy, aumento          # aumento: 2 al pintar al doble
        cg, sg, cc, sc = math.cos(giro), math.sin(giro), math.cos(caida), math.sin(caida)
        ax, ay, az = -sg * cc, cg * cc, -sc                                         # hacia donde mira
        ux, uy, uz = -sg * sc, cg * sc, cc                                          # arriba
        ex, ey, ez = x - ax * dist, y - ay * dist, z - az * dist
        self.ojo = (ex, ey, ez)
        self.m = (cg * foco, sg * foco, -(cg * ex + sg * ey) * foco,
                  ux * foco, uy * foco, uz * foco, -(ux * ex + uy * ey + uz * ez) * foco,
                  ax, ay, az, -(ax * ex + ay * ey + az * ez))

    def corrida(self, dx: float, dy: float, dz: float = 0) -> 'Camara':
        """La misma cámara para algo dibujado en el origen que en realidad está en (dx, dy, dz)."""
        return Camara(self.x - dx, self.y - dy, self.z - dz, self.giro, self.caida, self.dist, self.foco, self.cx, self.cy, self.aumento)

    def agrandada(self, k: float, dx: float = 0, dy: float = 0) -> 'Camara':
        return Camara(self.x, self.y, self.z, self.giro, self.caida, self.dist, self.foco * k, self.cx * k - dx, self.cy * k - dy,
                      self.aumento * k)

    def punto(self, x, y, z=0.0) -> tuple:
        a, b, c, d, e, f, g, h, i, j, k = self.m
        q = 1 / max(.5, h * x + i * y + j * z + k)
        return self.cx + (a * x + b * y + c) * q, self.cy - (d * x + e * y + f * z + g) * q

    def puntos(self, ps) -> list:
        a, b, c, d, e, f, g, h, i, j, k = self.m
        cx, cy = self.cx, self.cy
        return [(cx + (a * x + b * y + c) * (q := 1 / (h * x + i * y + j * z + k)), cy - (d * x + e * y + f * z + g) * q)
                for x, y, z in ps]

    def hondo(self, x, y, z=0.0) -> float:
        m = self.m
        return m[7] * x + m[8] * y + m[9] * z + m[10]

    def escala(self, x, y, z=0.0) -> float:
        """Píxeles por unidad en ese punto."""
        return self.foco / max(.5, self.hondo(x, y, z))

    def suelo(self, px, py) -> tuple:
        """El punto del suelo que se ve en ese píxel (o None, si es horizonte)."""
        cg, sg, cc, sc = math.cos(self.giro), math.sin(self.giro), math.cos(self.caida), math.sin(self.caida)
        u, v = (px - self.cx) / self.foco, -(py - self.cy) / self.foco
        dx, dy, dz = -sg * cc + cg * u - sg * sc * v, cg * cc + sg * u + cg * sc * v, -sc + cc * v
        if dz >= -1e-4:
            return None
        t = -self.ojo[2] / dz
        return self.ojo[0] + dx * t, self.ojo[1] + dy * t


def entre(a: Camara, b: Camara, f: float) -> Camara:
    """La cámara a una parte `f` del vuelo entre las dos; la altura baja en proporción, no en línea recta."""
    giro = (b.giro - a.giro + math.pi) % (2 * math.pi) - math.pi
    m = lambda p, q: p + (q - p) * f
    dist = a.dist * (b.dist / a.dist) ** f
    # el punto al que mira avanza con el acercamiento: la zona crece sin salirse del cuadro
    g = (a.dist - dist) / (a.dist - b.dist) if abs(a.dist - b.dist) > 1 else f
    n = lambda p, q: p + (q - p) * g
    return Camara(n(a.x, b.x), n(a.y, b.y), n(a.z, b.z), a.giro + giro * f, m(a.caida, b.caida), dist, m(a.foco, b.foco),
                  m(a.cx, b.cx), m(a.cy, b.cy), a.aumento)


def suave(f: float) -> float:
    """Arranca y frena (0 a 1)."""
    f = max(0.0, min(1.0, f))
    return 4 * f ** 3 if f < .5 else 1 - (2 - 2 * f) ** 3 / 2


def rebote(f: float) -> float:
    """0 → 1 pasándose un poquito al llegar."""
    f = max(0.0, min(1.0, f))
    return 1 + 2.6 * (f - 1) ** 3 + 1.6 * (f - 1) ** 2


# ════════════════════════════════════════════════════════════ los sólidos

class Solido:
    """`caras`: (vértices, nx, ny, nz, c, color, adornos, tinta). La caja (x0, y0, x1, y1, z0, z1) dice a quién tapa."""
    __slots__ = ('v', 'caras', 'x0', 'y0', 'x1', 'y1', 'z0', 'z1', 'redondo', 'clase', 'datos', 'sombra', 'n', 'parte')

    def __init__(self, v, caras=(), redondo=False, clase='caja', datos=None, sombra=True, caja=None):
        self.v, self.caras, self.redondo, self.clase, self.datos, self.sombra = v, caras, redondo, clase, datos, sombra
        self.n, self.parte = 0, 1.0
        xs, ys, zs = zip(*v)
        self.x0, self.y0, self.x1, self.y1, self.z0, self.z1 = caja or (min(xs), min(ys), max(xs), max(ys), min(zs), max(zs))


class Bulto:
    """Lo que se mueve (persona, carro, grúa): su caja, su rectángulo en pantalla y cómo se pinta."""
    __slots__ = ('x0', 'y0', 'x1', 'y1', 'z0', 'z1', 'r', 'pintar', 'n', 'quien')

    def __init__(self, x, y, mx, my, z0, z1, r, pintar, quien=None):
        self.x0, self.y0, self.x1, self.y1, self.z0, self.z1 = x - mx, y - my, x + mx, y + my, z0, z1
        self.r, self.pintar, self.quien, self.n = r, pintar, quien, 0


def tapa(a, b, ojo) -> int:
    """1 si `a` puede tapar a `b`, -1 si es `b` la que puede tapar a `a`, 0 si ninguna estorba a la otra.
    Con dos cajas que se cruzan (no hay plano que las separe) manda el orden en que se declararon."""
    ex, ey, ez = ojo
    ab = ba = True
    e = .02
    if a.x0 >= b.x1 - e:
        if ex > b.x1 - e:
            ba = False
        if ex < a.x0:
            ab = False
    elif b.x0 >= a.x1 - e:
        if ex > a.x1 - e:
            ab = False
        if ex < b.x0:
            ba = False
    if a.y0 >= b.y1 - e:
        if ey > b.y1 - e:
            ba = False
        if ey < a.y0:
            ab = False
    elif b.y0 >= a.y1 - e:
        if ey > a.y1 - e:
            ab = False
        if ey < b.y0:
            ba = False
    if a.z0 >= b.z1 - e:                                 # la cámara siempre está más alta
        ba = False
    elif b.z0 >= a.z1 - e:
        ab = False
    if ab and ba:
        if 'estadio' in (getattr(a, 'clase', ''), getattr(b, 'clase', '')):     # en una esquina del lote: manda quién está más cerca
            f = lambda c: math.dist(((c.x0 + c.x1) / 2, (c.y0 + c.y1) / 2), (ex, ey))
            return 1 if f(a) < f(b) else -1
        return 1 if a.n > b.n else -1
    return 1 if ab else -1 if ba else 0


def ordenar(cosas: list, ojo, rects=None) -> list:
    """De atrás hacia delante. Con `rects` (uno por cosa) solo se comparan las que se tocan en la pantalla."""
    n = len(cosas)
    detras = [0] * n                                     # cuántas faltan por pintarse antes que esta
    luego = [[] for _ in range(n)]
    for i, a in enumerate(cosas):
        for j in (range(i + 1, n) if rects is None else rects[i].collidelistall(rects)):
            if j > i:
                t = tapa(a, cosas[j], ojo)
                if t > 0:
                    luego[j].append(i)
                    detras[i] += 1
                elif t < 0:
                    luego[i].append(j)
                    detras[j] += 1
    ex, ey = ojo[0], ojo[1]
    lejos = [-((c.x0 + c.x1) / 2 - ex) ** 2 - ((c.y0 + c.y1) / 2 - ey) ** 2 for c in cosas]
    libres = sorted((i for i in range(n) if not detras[i]), key=lejos.__getitem__, reverse=True)
    salida, puesta = [], [False] * n
    while len(salida) < n:
        if not libres:                                   # un nudo (A tapa a B, B a C y C a A): sale la más lejana
            libres.append(min((i for i in range(n) if not puesta[i]), key=lejos.__getitem__))
        i = libres.pop()
        if puesta[i]:
            continue
        puesta[i] = True
        salida.append(cosas[i])
        for j in luego[i]:
            detras[j] -= 1
            if detras[j] == 0 and not puesta[j]:
                libres.append(j)
    return salida


class Grupo:
    """Los sólidos de un lote. El orden entre ellos solo cambia cuando la cámara cruza una de sus líneas: se guarda."""
    __slots__ = ('solidos', 'x0', 'y0', 'x1', 'y1', 'z0', 'z1', 'n', 'xs', 'ys', 'ordenes', 'clave')

    def __init__(self, solidos: list, caja: tuple, clave=None):
        self.solidos, self.clave, self.n, self.ordenes = solidos, clave, 0, {}
        self.x0, self.y0, self.x1, self.y1 = caja
        self.z0, self.z1 = 0, max([s.z1 for s in solidos] or [1])
        for i, s in enumerate(solidos):
            s.n = i
        self.xs = sorted({v for s in solidos for v in (s.x0, s.x1)})
        self.ys = sorted({v for s in solidos for v in (s.y0, s.y1)})

    def orden(self, ojo) -> list:
        firma = (bisect_left(self.xs, ojo[0]), bisect_left(self.ys, ojo[1]))
        hecho = self.ordenes.get(firma)
        if hecho is None:
            hecho = self.ordenes[firma] = ordenar(self.solidos, ojo)
        return hecho


# ════════════════════════════════════════════════════════════ con qué se arman

def luz_de(nx, ny, nz) -> float:
    """Cuánto le da el sol a una cara: tres o cuatro tonos planos, como en una historieta."""
    d = nx * LUZ[0] + ny * LUZ[1] + nz * LUZ[2]
    return .66 + .4 * max(0.0, d) + .06 * min(0.0, d)


def cara(v, idx, color, adornos=(), tinta=True) -> tuple:
    """Una cara plana (vértices en contra del reloj vistos desde afuera), con su color ya a la luz."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = v[idx[0]], v[idx[1]], v[idx[2]]
    ux, uy, uz, wx, wy, wz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
    nx, ny, nz = uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx
    largo = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
    nx, ny, nz = nx / largo, ny / largo, nz / largo
    return tuple(idx), nx, ny, nz, nx * ax + ny * ay + nz * az, brillo(color, luz_de(nx, ny, nz)), adornos, tinta


def prisma(planta, z, techos, color, tapa_=None, lados=None, tinta=True, redondo=False, sombra=True) -> Solido:
    """Columna sobre `planta` (en contra del reloj). `techos`: el alto, o uno por esquina si el techo es inclinado.
    `lados`: {i: adornos} de la cara que va de la esquina i a la siguiente."""
    n = len(planta)
    altos = techos if isinstance(techos, (list, tuple)) else [techos] * n
    v = [(x, y, z) for x, y in planta] + [(x, y, t) for (x, y), t in zip(planta, altos)]
    lados = lados or {}
    caras = []
    for i in range(n):
        j = (i + 1) % n
        if altos[i] - z < EPS and altos[j] - z < EPS:
            continue
        idx = (i, j, n + j, n + i) if altos[j] - z > EPS and altos[i] - z > EPS else (i, j, n + j) if altos[j] - z > EPS else (i, j, n + i)
        caras.append(cara(v, idx, color, lados.get(i, ()), tinta and not redondo))
    caras.append(cara(v, tuple(range(n, 2 * n)), tapa_ or color, lados.get('techo', ()), tinta))
    return Solido(v, caras, redondo, sombra=sombra)


def planta(x, y, w, d) -> list:
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


def caja(x, y, w, d, z, h, color, tapa_=None, lados=None, **o) -> Solido:
    return prisma(planta(x, y, w, d), z, z + h, color, tapa_, lados, **o)


def cilindro(x, y, r, z, h, color, tapa_=None, n=14, lados=None, r2=None) -> Solido:
    """De radio `r` abajo y `r2` arriba."""
    r2 = r if r2 is None else r2
    c = [(math.cos(i * 2 * math.pi / n), math.sin(i * 2 * math.pi / n)) for i in range(n)]
    v = [(x + r * a, y + r * b, z) for a, b in c] + [(x + r2 * a, y + r2 * b, z + h) for a, b in c]
    caras = [cara(v, (i, (i + 1) % n, n + (i + 1) % n, n + i), color, (), False) for i in range(n)] if r2 > EPS else \
        [cara(v, (i, (i + 1) % n, n + i), color, (), False) for i in range(n)]
    if r2 > EPS:
        caras.append(cara(v, tuple(range(n, 2 * n)), tapa_ or color, (lados or {}).get('techo', ()), True))
    return Solido(v, caras, True)


def dos_aguas(x, y, w, d, z, h, color, muro, a_lo_largo='x') -> Solido:
    """Techo de dos aguas: la cumbrera va por x o por y; los triángulos de los lados llevan el color del muro."""
    p = planta(x, y, w, d)
    v = [(a, b, z) for a, b in p] + ([(x - w / 2, y, z + h), (x + w / 2, y, z + h)] if a_lo_largo == 'x' else
                                     [(x, y - d / 2, z + h), (x, y + d / 2, z + h)])
    if a_lo_largo == 'x':
        idx = (((0, 1, 5, 4), color), ((2, 3, 4, 5), color), ((3, 0, 4), muro), ((1, 2, 5), muro))
    else:
        idx = (((1, 2, 5, 4), color), ((3, 0, 4, 5), color), ((0, 1, 4), muro), ((2, 3, 5), muro))
    return Solido(v, [cara(v, i, c) for i, c in idx])


def boveda(x, y, w, d, z, h, color, muro, tiras: int = 8, franja=None) -> Solido:
    """Medio cañón a lo largo de y. `franja`: color de una de cada dos tiras."""
    v, m = [], tiras + 1
    for b in (y - d / 2, y + d / 2):
        for i in range(m):
            a = math.pi - i * math.pi / tiras
            v.append((x + w / 2 * math.cos(a), b, z + h * math.sin(a)))
    caras = [cara(v, (i, i + 1, m + i + 1, m + i), franja if franja and i in (2, tiras - 3) else color, (), False) for i in range(tiras)]
    caras.append(cara(v, tuple(range(m - 1, -1, -1)), muro))
    caras.append(cara(v, tuple(range(m, 2 * m)), muro))
    return Solido(v, caras, True)


def cupula(x, y, r, z, h, color, franja=None, n=12, pisos=3) -> Solido:
    v = []
    for p in range(pisos):
        a = p * math.pi / 2 / pisos
        v += [(x + r * math.cos(a) * math.cos(i * 2 * math.pi / n), y + r * math.cos(a) * math.sin(i * 2 * math.pi / n), z + h * math.sin(a))
              for i in range(n)]
    v.append((x, y, z + h))
    caras = []
    for p in range(pisos):
        for i in range(n):
            j, c = (i + 1) % n, franja if franja and i % 3 == 0 else color
            idx = (p * n + i, p * n + j, (p + 1) * n + j, (p + 1) * n + i) if p < pisos - 1 else (p * n + i, p * n + j, len(v) - 1)
            caras.append(cara(v, idx, c, (), False))
    return Solido(v, caras, True)


def esfera(x, y, z, r, color, clase='bola', datos=None, sombra=True) -> Solido:
    v = [(x, y, z - r), (x, y, z + r)]
    s = Solido(v, (), clase=clase, datos=(x, y, z, r, color, datos), sombra=sombra, caja=(x - r, y - r, x + r, y + r, z - r, z + r))
    return s


def arbol(x, y, k, hoja, luz, tronco, datos=None) -> Solido:
    r = 1.75 * k
    return Solido([(x, y, 0), (x, y, 5.6 * k)], (), clase='arbol', datos=(x, y, k, hoja, luz, tronco, datos),
                  caja=(x - r, y - r, x + r, y + r, 0, 5.6 * k))


def panel(a, b, z0, z1, rayas, fondo=None, sombra=False, grueso=.12) -> Solido:
    """Algo plano y parado entre dos puntos del suelo: reja, valla, andamio, malla. `rayas`: (u0, w0, u1, w1, color, ancho)
    con u a lo largo y w hacia arriba, de 0 a 1."""
    (ax, ay), (bx, by) = a, b
    p = lambda u, w: (ax + (bx - ax) * u, ay + (by - ay) * u, z0 + (z1 - z0) * w)
    v = [p(0, 0), p(1, 0), p(1, 1), p(0, 1)]
    lineas = [(p(u0, w0), p(u1, w1), c, g) for u0, w0, u1, w1, c, g in rayas]
    return Solido(v, (), clase='panel', datos=(lineas, fondo), sombra=sombra,
                  caja=(min(ax, bx) - grueso, min(ay, by) - grueso, max(ax, bx) + grueso, max(ay, by) + grueso, z0, z1))


# --- adornos: polígonos pegados a una cara de cuatro esquinas -----------------------------------------------------

def en_cara(q, u, w, sale=.0) -> tuple:
    """El punto (u, w) de una pared de esquinas q = (abajo izquierda, abajo derecha, arriba derecha, arriba izquierda)."""
    a, b, c, d = q
    x0, y0, z0 = (a[i] + (b[i] - a[i]) * u for i in range(3))
    x1, y1, z1 = (d[i] + (c[i] - d[i]) * u for i in range(3))
    return x0 + (x1 - x0) * w, y0 + (y1 - y0) * w, z0 + (z1 - z0) * w


def adorno(q, uv, color, borde=1, desde=0.0) -> tuple:
    """(puntos, color, grosor de la tinta, tamaño mínimo): solo se pinta cuando una unidad mide `desde` píxeles o más."""
    return [en_cara(q, u, w) for u, w in uv], color, borde, desde


def pared(planta_, i, z0, z1) -> tuple:
    (ax, ay), (bx, by) = planta_[i], planta_[(i + 1) % len(planta_)]
    return (ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)


# ════════════════════════════════════════════════════════════ pintar

def grosor(cam: Camara, escala: float) -> float:
    """El ancho de la tinta en ese punto: más gruesa de cerca, nunca borrosa de lejos."""
    k = cam.aumento
    return max(1.1 * k, min(3.0 * k, escala * .1))


def contorno(s, pts, color, w) -> None:
    linea = pygame.draw.aaline
    a = pts[-1]
    w = max(1, round(w))
    for b in pts:
        linea(s, color, a, b, w)
        a = b


def casco(ps) -> list:
    """La envolvente convexa de unos puntos."""
    ps = sorted(set(ps))
    if len(ps) < 3:
        return ps

    def media(orden):
        h = []
        for p in orden:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return media(ps) + media(reversed(ps))


def pintar(s, cam: Camara, x: Solido) -> None:
    """Un sólido con sus adornos. Las caras que no miran a la cámara no se pintan."""
    if x.clase != 'caja':
        if x.clase == 'estadio':
            PINTORES['estadio'](s, cam, x)
            return
        if min(cam.hondo(*p) for p in x.v[:4]) < LEJOS_MINIMO if x.clase == 'panel' else cam.hondo(x.x0, x.y0) < LEJOS_MINIMO:
            return
        PINTORES[x.clase](s, cam, x)
        return
    ex, ey, ez = cam.ojo
    hondo = cam.hondo((x.x0 + x.x1) / 2, (x.y0 + x.y1) / 2, x.z0)
    if hondo < LEJOS_MINIMO:
        return
    q = cam.puntos(x.v)
    ancho, alto = s.get_size()
    x0, x1, y0, y1 = min(q)[0], max(q)[0], min(p[1] for p in q), max(p[1] for p in q)
    if x1 < 0 or x0 > ancho or y1 < 0 or y0 > alto:
        return
    if x0 < -2500 or x1 > 3500 or y0 < -2500 or y1 > 3500:      # pasa rozando la cámara: solo el pedazo que se ve
        _pintar_rozando(s, cam, x)
        return
    escala = cam.foco / hondo
    w = grosor(cam, escala)
    w1 = max(1, round(w))
    de_cerca = escala / cam.aumento
    poli, linea = pygame.draw.polygon, pygame.draw.aaline
    vistas = [f for f in x.caras if f[1] * ex + f[2] * ey + f[3] * ez > f[4]]
    if x.redondo:
        for f in vistas:
            poli(s, f[5], [q[i] for i in f[0]])
        if w1 * 3 < (x.x1 - x.x0 + x.z1 - x.z0) * escala:
            contorno(s, casco(q), TINTA, w)
        for f in vistas:
            if f[7]:
                contorno(s, [q[i] for i in f[0]], TINTA, w)
            for a in f[6]:
                _adorno(s, cam, a, de_cerca, w)
        return
    for idx, _a, _b, _c, _d, color, adornos, tinta in vistas:
        p = [q[i] for i in idx]
        poli(s, color, p)
        for a in adornos:
            if de_cerca >= a[3]:
                _adorno(s, cam, a, de_cerca, w)
        if tinta:
            b = p[-1]
            for c in p:
                linea(s, TINTA, b, c, w1)
                b = c


def _pintar_rozando(s, cam, x) -> None:
    ex, ey, ez = cam.ojo
    ancho, alto = s.get_size()
    for f in x.caras:
        if f[1] * ex + f[2] * ey + f[3] * ez > f[4]:
            for pts, color, tinta in [([x.v[i] for i in f[0]], f[5], f[7])] + [(a[0], a[1], 0) for a in f[6] if a[1] and len(a[0]) > 2]:
                pts = recortar(cam, pts)
                q = en_pantalla(cam.puntos(pts), ancho, alto) if len(pts) > 2 else ()
                if q:
                    pygame.draw.polygon(s, color, q)
                    if tinta:
                        contorno(s, q, TINTA, 2 * cam.aumento)


VOLANDO = {'si': False, 't': 0.0}                    # en pleno vuelo, solo lo que se alcanza a ver: sin reflejos ni filos de ventana


def _adorno(s, cam, a, de_cerca, w) -> None:
    pts, color, borde, desde = a
    ligero = VOLANDO['si'] and cam.aumento == 1
    if de_cerca < desde or (ligero and desde >= 9):
        return
    p = cam.puntos(pts)
    if color is None:                                    # solo una raya
        contorno(s, p, TINTA, w * borde) if len(p) > 2 else pygame.draw.aaline(s, TINTA, p[0], p[1], max(1, round(w * borde)))
        return
    if len(p) == 2:                                      # una raya de color: `borde` es su ancho en unidades
        pygame.draw.aaline(s, color, p[0], p[1], max(1, round(borde * de_cerca * cam.aumento)))
        return
    pygame.draw.polygon(s, color, p)
    if ligero:
        return
    if borde and de_cerca > (5 if cam.aumento > 1 else 12):
        contorno(s, p, TINTA, w * .55)
    elif cam.aumento == 1 and de_cerca > 16:
        contorno(s, p, color, 1)


def _pintar_arbol(s, cam, x) -> None:
    X, Y, k, hoja, luz, tronco, _d = x.datos
    e = cam.escala(X, Y, 2 * k)
    w = grosor(cam, e)
    a, b = cam.punto(X, Y, 0), cam.punto(X, Y, 2.6 * k)
    g = max(1, round(.55 * k * e))
    pygame.draw.aaline(s, TINTA, a, b, round(g + 2 * w))
    pygame.draw.aaline(s, tronco, a, b, g)
    cg, sg = math.cos(cam.giro), math.sin(cam.giro)
    bolas = ((0, 0, 3.45, 1.65), (.72, .1, 3.0, 1.05), (-.7, -.1, 3.1, 1.1), (.05, 0, 4.4, 1.12))
    pts = [(*cam.punto(X + dx * k * cg, Y + dx * k * sg, dz * k), r * k * e) for dx, dy, dz, r in bolas]
    circulo = pygame.draw.aacircle
    if cam.aumento == 1 and (e < 11 or VOLANDO['si']):                       # de lejos y en movimiento, sin tanto detalle
        pts = pts[:3]
        circulo = pygame.draw.circle
    for px, py, r in pts:
        circulo(s, TINTA, (px, py), r + w)
    for px, py, r in pts:
        circulo(s, hoja, (px, py), r)
    for px, py, r in pts:
        circulo(s, luz, (px - r * .24, py - r * .3), r * .56)


def _pintar_bola(s, cam, x) -> None:
    X, Y, Z, r, color, datos = x.datos
    e = cam.escala(X, Y, Z)
    w, (px, py), r = grosor(cam, e), cam.punto(X, Y, Z), r * e
    pygame.draw.aacircle(s, TINTA, (px, py), r + w)
    pygame.draw.aacircle(s, brillo(color, .84), (px, py), max(1, r))
    pygame.draw.aacircle(s, brillo(color, 1.06), (px - r * .2, py - r * .24), max(1, r * .72))
    if datos == 'balon':
        for i in range(5):
            a = i * 2 * math.pi / 5 + .3
            pygame.draw.aacircle(s, TINTA, (px + math.cos(a) * r * .72, py + math.sin(a) * r * .72), max(1, r * .18))
        pygame.draw.aacircle(s, TINTA, (px, py), max(1, r * .27))


def _pintar_panel(s, cam, x) -> None:
    lineas, fondo = x.datos
    e = cam.escala((x.x0 + x.x1) / 2, (x.y0 + x.y1) / 2, x.z0)
    w = grosor(cam, e)
    if fondo:
        p = cam.puntos(x.v)
        pygame.draw.polygon(s, fondo, p)
        contorno(s, p, TINTA, w)
    ps = [(*cam.puntos((a, b)), c, g) for a, b, c, g in lineas]
    for a, b, c, g in ps:
        if c is not None and g * e > cam.aumento:
            pygame.draw.aaline(s, TINTA, a, b, max(1, round(g * e + 1.5 * w)))
    for a, b, c, g in ps:
        pygame.draw.aaline(s, c or TINTA, a, b, max(1, round(g * e)))


PINTORES = {'arbol': _pintar_arbol, 'bola': _pintar_bola, 'panel': _pintar_panel}


def rect_de(cam: Camara, x) -> pygame.Rect:
    """Lo que ocupa en pantalla (con su tinta)."""
    if x.clase in ('caja', 'panel', 'estadio'):
        q = cam.puntos(x.v)
        m = 3 * cam.aumento
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        a, b = min(xs) - m, min(ys) - m
        return pygame.Rect(int(a), int(b), int(max(xs) + m - a) + 1, int(max(ys) + m - b) + 1)
    e = cam.escala(x.datos[0], x.datos[1], 0)
    if x.clase == 'arbol':
        k = x.datos[2] * e * 1.12
        a, b = cam.punto(x.datos[0], x.datos[1], 0), cam.punto(x.datos[0], x.datos[1], 5.6 * x.datos[2])
        return pygame.Rect(int(a[0] - 2.1 * k), int(b[1] - .8 * k), int(4.2 * k) + 1, int(a[1] - b[1] + 1.4 * k) + 1)
    (px, py), r = cam.punto(*x.datos[:3]), x.datos[3] * e * 1.15 + 4
    return pygame.Rect(int(px - r), int(py - r), int(2 * r) + 1, int(2 * r) + 1)


# ════════════════════════════════════════════════════════════ el suelo

def recortar(cam: Camara, pts: list) -> list:
    """El pedazo del polígono (en el suelo) que queda delante de la cámara."""
    d = [cam.hondo(*p) - CERCA for p in pts]
    if min(d) >= 0:
        return pts
    salida = []
    for i, p in enumerate(pts):
        q, dp, dq = pts[(i + 1) % len(pts)], d[i], d[(i + 1) % len(pts)]
        if dp >= 0:
            salida.append(p)
        if (dp >= 0) != (dq >= 0):
            f = dp / (dp - dq)
            salida.append(tuple(a + (b - a) * f for a, b in zip(p, q)))
    return salida


def en_pantalla(q: list, w: float, h: float, m: float = 12) -> list:
    """El pedazo de un polígono ya proyectado que cae en la vista (con un margen, para que la tinta del corte no se vea)."""
    for eje, tope, signo in ((0, -m, 1), (0, w + m, -1), (1, -m, 1), (1, h + m, -1)):
        if all((p[eje] - tope) * signo >= 0 for p in q):
            continue
        salida, a = [], q[-1]
        da = (a[eje] - tope) * signo
        for b in q:
            db = (b[eje] - tope) * signo
            if (da >= 0) != (db >= 0):
                f = da / (da - db)
                salida.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            if db >= 0:
                salida.append(b)
            a, da = b, db
        q = salida
        if len(q) < 3:
            return []
    return q


def sombra_de(x: Solido) -> list:
    """El polígono (en el suelo) de la sombra que echa un sólido."""
    sx, sy = SOMBRA
    if x.clase in ('arbol', 'bola'):
        if x.clase == 'arbol':
            X, Y, z, r = x.datos[0], x.datos[1], 3.5 * x.datos[2], 1.7 * x.datos[2]
        else:
            X, Y, z, r = x.datos[:4]
        return [(X + z * sx + r * math.cos(i * math.pi / 6), Y + z * sy + r * math.sin(i * math.pi / 6), 0) for i in range(12)]
    return [(a, b, 0) for a, b in casco([(round(a + c * sx, 3), round(b + c * sy, 3)) for a, b, c in x.v])]
