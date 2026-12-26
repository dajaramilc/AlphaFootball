# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — la gente y los carros de la ciudad deportiva.

Las personas son esqueletos sencillos (cabeza chica, codos y rodillas) vistos desde el ángulo del dron, no recortes de frente.
`Vida` mueve todo: caminan por andenes, senderos y cebras buscando paso entre lo construido, esperan a los carros en la cebra y los
carros les ceden el paso. Las medidas van en unidades del mundo: un adulto mide 2 y una puerta, 2,7.
"""
from __future__ import annotations

import heapq
import math
import random
from collections import OrderedDict

import pygame

from alpha_football.ui.ciudad_volumen import Bulto, Camara, TINTA, brillo, caja, casco, mezcla, pintar, prisma

PIELES = ((248, 212, 178), (226, 174, 130), (182, 122, 82), (122, 80, 56))
PELOS = ((44, 32, 30), (78, 50, 36), (142, 92, 54), (208, 170, 96), (150, 150, 156))
ROPA = ((236, 234, 228), (88, 98, 118), (120, 134, 150), (206, 196, 176), (58, 64, 82), (170, 178, 188))
TELAS = ((56, 72, 108), (70, 74, 86), (128, 108, 86), (38, 42, 54), (96, 110, 134))
ALTO, MEDIO = 2.0, .32                  # lo que mide un adulto y su medio ancho
PASO = 1.75                             # lo que avanza en un ciclo completo de piernas
FASES = 8


def estilo(n: int, uno: tuple, dos: tuple, **fijo) -> dict:
    """Cómo se ve la persona número `n`: siempre igual para el mismo club."""
    r = random.Random(f"persona|{n}")
    e = {'n': n, 'piel': PIELES[r.choice((0, 1, 1, 2, 2, 3))], 'pelo': PELOS[r.choice((0, 0, 1, 1, 2, 3, 4))], 'k': r.uniform(.94, 1.04),
         'largo': r.random() < .42, 'arriba': r.choice((uno, uno, dos, *ROPA)), 'abajo': r.choice(TELAS), 'corto': False, 'falda': False,
         'manga': r.random() < .4, 'gorra': None, 'mochila': None, 'casco': False, 'franja': None, 'zapato': (40, 40, 48)}
    if e['arriba'] in (uno, dos):                           # la camiseta del club, con su franja
        e['franja'] = dos if e['arriba'] == uno else uno
        e['corto'] = r.random() < .35
    if e['largo'] and r.random() < .5:
        e['falda'], e['abajo'] = True, r.choice((uno, dos, *TELAS))
    if r.random() < .3:
        e['gorra'] = r.choice((uno, dos))
    if r.random() < .28:
        e['mochila'] = r.choice((dos, uno, (74, 82, 100)))
    if n % 6 == 5:                                          # un niño
        e.update(k=r.uniform(.6, .72), corto=True, pelo=PELOS[n % 4])
    e.update(fijo)
    return e


def jugador(n: int, peto: tuple, contra: tuple) -> dict:
    return estilo(n, peto, contra, k=1.0, arriba=peto, franja=None, abajo=contra, corto=True, falda=False, gorra=None, mochila=None, manga=False,
                  zapato=(30, 30, 36), medias=peto)


def obrero(n: int, uno, dos) -> dict:
    return estilo(n, uno, dos, k=1.0, arriba=(250, 196, 70), franja=(240, 240, 236), abajo=(56, 72, 108), corto=False, falda=False, gorra=None,
                  mochila=None, casco=True, manga=True, largo=False)


def _pose(pose: str, fase: int) -> dict:
    """Dónde van las articulaciones: (adelante, al lado, altura)."""
    a = fase * 2 * math.pi / FASES
    s, c = math.sin(a), math.cos(a)
    p = {'cadera': 1.0, 'pecho': (0, 1.6), 'cabeza': (.03, 1.83)}

    def pierna(lado, s, c, largo, alza):
        pie = (largo * s, lado * .1, .06 + alza * max(0.0, c))
        rodilla = (largo * s * .5 + .06 + .16 * max(0.0, c) * alza * 4, lado * .11, .54 + .05 * max(0.0, c))
        return (0, lado * .1, p['cadera']), rodilla, pie

    def brazo(lado, s, abre=.0, sube=.0, codo=.0):
        return (0, lado * .24, 1.55), (.2 * s - .04, lado * (.29 + abre), 1.24 + sube * .5), (.36 * s + codo, lado * (.27 + abre), 1.0 + sube)
    if pose == 'anda':
        p['piernas'] = [pierna(-1, s, c, .4, .13), pierna(1, -s, -c, .4, .13)]
        p['brazos'] = [brazo(-1, -s, codo=.06), brazo(1, s, codo=.06)]
        p['sube'] = .03 * abs(c)
    elif pose == 'corre':
        p['piernas'] = [pierna(-1, s, c, .62, .34), pierna(1, -s, -c, .62, .34)]
        p['brazos'] = [brazo(-1, -s * 1.1, .03, .28, .14), brazo(1, s * 1.1, .03, .28, .14)]
        p.update(pecho=(.14, 1.57), cabeza=(.24, 1.8), sube=.09 * abs(c))
    elif pose == 'patea':
        p['piernas'] = [((0, -.1, 1.0), (.08, -.11, .54), (-.06, -.1, .06)), ((0, .1, 1.0), (.34, .11, .66), (.72, .1, .34))]
        p['brazos'] = [brazo(-1, 1.2, .24, .36), brazo(1, -1.2, .24, .36)]
        p.update(pecho=(-.1, 1.58), cabeza=(-.06, 1.82))
    elif pose == 'sentado':
        p['cadera'] = .16
        p.update(pecho=(-.02, .78), cabeza=(.02, 1.02))
        p['piernas'] = [((0, l * .1, .16), (.42, l * .13, .16), (.46, l * .13, -.5)) for l in (-1, 1)]
        p['brazos'] = [((0, l * .24, .73), (.08, l * .3, .44), (.34, l * .16, .3)) for l in (-1, 1)]
    elif pose == 'festeja':
        q = .1 * s
        p['piernas'] = [((0, l * .1, 1.0), (.03, l * .14, .54), (0, l * .16, .06)) for l in (-1, 1)]
        p['brazos'] = [((0, l * .24, 1.55), (.04, l * (.4 + q * .4), 1.8), (.04, l * (.36 - q), 2.2)) for l in (-1, 1)]
        p['sube'] = .3 * max(0.0, s)
    else:
        p['piernas'] = [((0, l * .1, 1.0), (.03, l * .12, .54), (.03, l * .13, .06)) for l in (-1, 1)]
        der = brazo(1, 0)
        if pose == 'charla':                                # una mano que explica
            der = (0, .24, 1.55), (.12, .32, 1.28), (.38, .26 + .08 * s, 1.36 + .14 * c)
        elif pose == 'martilla':
            der = (0, .24, 1.55), (.26, .3, 1.6 + .16 * c), (.44, .2, 1.6 + .42 * c)
        elif pose == 'mira':                                # binóculos
            der = (0, .24, 1.55), (.26, .34, 1.52), (.24, .08, 1.8)
        izq = tuple((x, -y, z) for x, y, z in der) if pose == 'mira' else brazo(-1, .1)
        p['brazos'] = [izq, der]
    return p


_GENTE: OrderedDict = OrderedDict()
MAX_GENTE = 2600
_cupo = [99]                                                # cuántas figuras nuevas se pueden pintar en este cuadro


def cupo(n: int) -> None:
    _cupo[0] = n


def _dibujar(e: dict, pose: str, fase: int, giro: float, caida: float, px: float, tono) -> tuple:
    """(imagen, x, y de los pies dentro de ella). `giro`: hacia dónde mira, respecto a la cámara."""
    K = 4 if px < 30 else 3
    u = px * K * e['k']                                     # píxeles por unidad en el lienzo grande
    cg, sg, cc, sc = math.cos(giro), math.sin(giro), math.cos(caida), math.sin(caida)
    w, h = int(2.3 * u) + 8, int((3.05 * cc + 1.7 * sc) * u) + 8
    ox, oy = w / 2, h - (.9 * sc + .3 * cc) * u - 4
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    p = _pose(pose, fase)
    alza = p.get('sube', 0)
    oscuro = max(.5 * K, min(1.5 * K, .05 * u))             # la tinta

    def en(a, b, z):                                        # adelante, al lado derecho, altura -> pantalla y qué tan lejos
        z += alza
        x, d = a * cg + b * sg, a * sg - b * cg
        return ox + x * u, oy - (d * sc + z * cc) * u, d * cc - z * sc
    colores = {k: tono(e[k]) if e.get(k) else None for k in ('piel', 'pelo', 'arriba', 'abajo', 'franja', 'gorra', 'mochila', 'zapato', 'medias')}
    partes = []

    def hueso(a, b, g, color):
        A, B = en(*a), en(*b)

        def pinta(grueso, c):
            r = max(1, g * u / 2 + grueso)
            pygame.draw.line(s, c, A[:2], B[:2], max(1, round(2 * r)))
            pygame.draw.circle(s, c, A[:2], r)
            pygame.draw.circle(s, c, B[:2], r)
        return pinta, color, (A[2] + B[2]) / 2

    def poli(pts, color):
        q = casco([en(*x)[:2] for x in pts])

        def pinta(grueso, c):
            if grueso and len(q) > 2:
                pygame.draw.polygon(s, c, q)
                for a, b in zip(q, q[1:] + q[:1]):
                    pygame.draw.line(s, c, a, b, max(1, round(2 * grueso)))
                    pygame.draw.circle(s, c, a, grueso)
            elif len(q) > 2:
                pygame.draw.polygon(s, c, q)
        return pinta, color

    def bola(c, r, color):
        A = en(*c)
        return lambda grueso, col: pygame.draw.circle(s, col, A[:2], r * u + grueso), color

    def poner(hondo, *cosas):
        partes.append((hondo, cosas))
    piel, arriba, abajo = colores['piel'], colores['arriba'], colores['abajo']
    de_espaldas = sg > .25
    for i, (cad, rod, pie) in enumerate(p['piernas']):
        if e['falda']:
            m, b = hueso(cad, rod, .15, piel), hueso(rod, pie, .13, piel)
        elif e['corto']:
            m, b = hueso(cad, rod, .2, abajo), hueso(rod, pie, .13, colores['medias'] or piel)
        else:
            m, b = hueso(cad, rod, .2, abajo), hueso(rod, pie, .16, abajo)
        z = hueso((pie[0] - .03, *pie[1:]), (pie[0] + .16, *pie[1:]), .12, colores['zapato'])
        hondo = (en(*cad)[2] + en(*rod)[2]) / 2
        if pose == 'sentado' and de_espaldas:               # la banca le tapa las piernas
            poner(hondo, m[:2])
        else:
            poner(hondo + .4, z[:2], b[:2], m[:2])
    pecho, cad = p['pecho'], p['cadera']
    ax, az = pecho
    torso = [(ax + d, l * .23, az) for d in (-.1, .1) for l in (-1, 1)] + [(d, l * .17, cad - .04) for d in (-.1, .1) for l in (-1, 1)]
    T = poli(torso, arriba)
    medio = en(ax / 2, 0, (az + cad) / 2)[2]
    cosas = [T]
    if colores['franja']:
        z0, z1 = cad + (az - cad) * .42, cad + (az - cad) * .66
        cosas.append((poli([(ax * .5 + d, l * .2, z) for d in (-.11, .11) for l in (-1, 1) for z in (z0, z1)], None)[0], colores['franja'], 0))
    if e['falda']:
        cosas.append(poli([(d, l * .16, cad + .06) for d in (-.12, .12) for l in (-1, 1)] + [(d, l * .27, cad - .4) for d in (-.2, .2) for l in (-1, 1)], abajo))
    poner(medio, *cosas)
    if colores['mochila']:
        m = poli([(ax - d, l * .16, z) for d in (.13, .32) for l in (-1, 1) for z in (az - .42, az - .04)], colores['mochila'])
        poner(en(ax - .26, 0, az - .24)[2], m)
    for hombro, codo, mano in p['brazos']:
        hombro, codo = (hombro[0] + ax, *hombro[1:]), (codo[0] + ax, *codo[1:])
        A = hueso(hombro, codo, .14, arriba)
        B = hueso(codo, mano, .115, arriba if e['manga'] else piel)
        poner((A[2] + B[2]) / 2 - .02, B[:2], A[:2])
    cx, cz = p['cabeza']
    r = .165 if e['k'] > .8 else .21                        # los niños, cabezones
    cab = [bola((cx * .5 + ax * .5, 0, az + .06), .075, piel), bola((cx, 0, cz), r, piel)]
    if e['casco'] or colores['gorra']:
        c = (250, 206, 66) if e['casco'] else colores['gorra']
        c = tono(c) if e['casco'] else c
        cab.append(bola((cx - .015, 0, cz + .055), r * 1.04, c))
        cab.append((bola((cx + .06, 0, cz - .04), r * .86, piel)[0], piel, 0))
        cab.append(poli([(cx + .08, l * .13, cz + .07) for l in (-1, 1)] + [(cx + .3, l * .09, cz + .05) for l in (-1, 1)], c))
        if e['largo'] and not e['casco']:
            cab.insert(0, bola((cx - .1, 0, cz - .13), r * .8, colores['pelo']))
    else:
        if e['largo']:
            cab.insert(1, bola((cx - .09, 0, cz - .12), r * .95, colores['pelo']))
        cab.append((bola((cx - .035, 0, cz + .045), r * 1.03, None)[0], colores['pelo'], .5))
        if not de_espaldas:                                 # la cara asoma por delante del pelo
            cab.append((bola((cx + .075, 0, cz - .035), r * .8, None)[0], piel, 0))
    if pose == 'mira':
        cab.append(hueso((cx + .16, -.08, cz), (cx + .34, -.08, cz), .1, (40, 42, 50))[:2])
        cab.append(hueso((cx + .16, .08, cz), (cx + .34, .08, cz), .1, (40, 42, 50))[:2])
    poner(en(cx, 0, cz + .3)[2] - .3, *cab)
    for _h, cosas in sorted(partes, key=lambda q: -q[0]):
        for q in cosas:
            if len(q) < 3 or q[2]:
                q[0](oscuro * (q[2] if len(q) > 2 else 1), TINTA)
            q[0](0, q[1])
    caja_ = s.get_bounding_rect().inflate(2 * K, 2 * K)
    caja_.x -= caja_.x % K
    caja_.y -= caja_.y % K
    caja_ = pygame.Rect(max(0, caja_.x), max(0, caja_.y), caja_.w, caja_.h).clip(s.get_rect())
    tam = (max(1, math.ceil(caja_.w / K)), max(1, math.ceil(caja_.h / K)))
    lienzo = pygame.Surface((tam[0] * K, tam[1] * K), pygame.SRCALPHA)
    lienzo.blit(s, (0, 0), caja_)
    img = pygame.transform.smoothscale(lienzo, tam)
    if pygame.display.get_surface():
        img = img.convert_alpha()
    return img, (ox - caja_.x) / K, (oy - caja_.y) / K


def persona(e: dict, pose: str, fase: int, mira: float, cam: Camara, px: float, tono, luz: str):
    """La figura lista para pegar, o None si en este cuadro ya no hay cupo para pintar otra nueva."""
    g = round((mira - cam.giro) / (math.pi / 8)) % 16
    talla = round(math.log(max(2.0, px)) * 13)
    ca = round(cam.caida * 8)
    clave = (e['n'], e['arriba'], e['casco'], pose, fase % FASES, g, talla, ca, luz)
    hecho = _GENTE.get(clave)
    if hecho is not None:
        _GENTE.move_to_end(clave)
        return hecho
    if _cupo[0] <= 0:
        for d in (1, -1, 2, -2):                            # una parecida de otro tamaño sirve mientras tanto
            hecho = _GENTE.get((*clave[:6], talla + d, ca, luz))
            if hecho is not None:
                return hecho
        return None
    _cupo[0] -= 1
    hecho = _GENTE[clave] = _dibujar(e, pose, fase % FASES, g * math.pi / 8, ca / 8, math.exp(talla / 13), tono)
    while len(_GENTE) > MAX_GENTE:
        _GENTE.popitem(last=False)
    return hecho


_SOMBRAS: dict = {}


def _sombra(px: float) -> pygame.Surface:
    n = max(3, round(px * .5))
    if n not in _SOMBRAS:
        s = pygame.Surface((n * 8, n * 5), pygame.SRCALPHA)
        pygame.draw.polygon(s, (14, 22, 44, 96), casco([(n * 1.6 + n * 1.2 * math.cos(a), n * 3.6 + n * .8 * math.sin(a)) for a in (i * .5 for i in range(13))]
                                                       + [(n * 6 + n * .9 * math.cos(a), n * 1.2 + n * .7 * math.sin(a)) for a in (i * .5 for i in range(13))]))
        _SOMBRAS[n] = pygame.transform.smoothscale(s, (n * 2, max(1, round(n * 1.25))))
    return _SOMBRAS[n]


def rapida(s, cam: Camara, e: dict, x, y, z, mira, fase, tono) -> None:
    """La persona en cinco trazos: para cuando la cámara va volando."""
    k = e['k']
    px = cam.escala(x, y, z)
    a = math.sin(fase * 2 * math.pi / FASES) * .3 * k
    dx, dy = math.cos(mira) * a, math.sin(mira) * a
    pie1, pie2 = cam.punto(x + dx, y + dy, z), cam.punto(x - dx, y - dy, z)
    cad, cue, cab = cam.punto(x, y, z + k), cam.punto(x, y, z + 1.55 * k), cam.punto(x, y, z + 1.83 * k)
    linea, g = pygame.draw.aaline, max(1, round(.2 * px * k))
    t = max(1, round(px * .05)) * 2
    for p in (pie1, pie2):
        linea(s, TINTA, cad, p, g + t)
    linea(s, TINTA, cad, cue, 2 * g + t)
    for p in (pie1, pie2):
        linea(s, tono(e['abajo']), cad, p, g)
    linea(s, tono(e['arriba']), cad, cue, 2 * g)
    pygame.draw.aacircle(s, TINTA, cab, max(1.0, .17 * px * k + t / 2))
    pygame.draw.aacircle(s, tono(e['piel'] if not e['casco'] else (250, 206, 66)), cab, max(.8, .16 * px * k))


def bulto_persona(cam: Camara, e: dict, x, y, z, mira, pose, fase, tono, luz, volando=False, alfa=255, quien=None) -> Bulto:
    """La persona como algo que tapa y se deja tapar."""
    px = cam.escala(x, y, z)
    fx, fy = cam.punto(x, y, z)
    hecho = None if volando else persona(e, pose, fase, mira, cam, px, tono, luz)
    if hecho is None:
        r = pygame.Rect(int(fx - .6 * px), int(fy - 2.2 * px * math.cos(cam.caida) - .3 * px), int(1.2 * px) + 2, int(2.7 * px) + 2)
        f = lambda s: rapida(s, cam, e, x, y, z, mira, fase, tono)
    else:
        img, ox, oy = hecho
        r = img.get_rect(topleft=(round(fx - ox), round(fy - oy)))
        som = _sombra(px * e['k']) if z < .1 and px > 5 else None
        donde = r.topleft
        if som is not None:
            q = som.get_rect(topleft=(round(fx - som.get_width() * .2), round(fy - som.get_height() * .74)))
            r = r.union(q)

        def f(s):
            if som is not None:
                s.blit(som, q)
            if alfa < 255:
                c = img.copy()
                c.set_alpha(alfa)
                s.blit(c, donde)
            else:
                s.blit(img, donde)
    b = Bulto(x, y, MEDIO, MEDIO, z, z + ALTO * e['k'] * (.6 if pose == 'sentado' else 1), r, f, quien)
    return b


# ════════════════════════════════════════════════════════════ por dónde se camina

class Plano:
    """Una cuadrícula de lo que está ocupado a la altura de una persona en un pedazo del suelo."""

    def __init__(self, caja_: tuple, solidos: list, margen: float = .5, celda: float = .5, vetado=()):
        self.x0, self.y0, x1, y1 = caja_
        self.c = celda
        self.w, self.h = max(1, int((x1 - self.x0) / celda)), max(1, int((y1 - self.y0) / celda))
        self.lleno = bytearray(self.w * self.h)
        for a, b, c, d in [(s.x0, s.y0, s.x1, s.y1) for s in solidos if s.z0 < ALTO + .1 and s.clase != 'estadio'] + list(vetado):
            for j in range(max(0, int((b - margen - self.y0) / celda)), min(self.h, math.ceil((d + margen - self.y0) / celda))):
                i0, i1 = max(0, int((a - margen - self.x0) / celda)), min(self.w, math.ceil((c + margen - self.x0) / celda))
                if i1 > i0:
                    self.lleno[j * self.w + i0:j * self.w + i1] = b'\1' * (i1 - i0)
        for s in solidos:                                       # el estadio no es cuadrado: las esquinas del lote quedan libres
            if s.clase == 'estadio':
                self._ovalo(s.datos[6], margen)

    def _ovalo(self, huella: list, margen: float) -> None:
        m = margen + self.c / 2
        for j in range(self.h):
            y, xs = self.y0 + (j + .5) * self.c, []
            for (a, b), (c, d) in zip(huella, huella[1:] + huella[:1]):
                for v in (y - m, y, y + m):
                    if min(b, d) <= v <= max(b, d) and b != d:
                        xs.append(a + (c - a) * (v - b) / (d - b))
            if xs:
                i0, i1 = max(0, int((min(xs) - m - self.x0) / self.c)), min(self.w, math.ceil((max(xs) + m - self.x0) / self.c))
                self.lleno[j * self.w + i0:j * self.w + i1] = b'\1' * (i1 - i0)

    def _celda(self, p) -> tuple:
        return (max(0, min(self.w - 1, int((p[0] - self.x0) / self.c))), max(0, min(self.h - 1, int((p[1] - self.y0) / self.c))))

    def libre(self, x, y, r=0.0) -> bool:
        for a, b in ((x, y), (x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)) if r else ((x, y),):
            i, j = int((a - self.x0) / self.c), int((b - self.y0) / self.c)
            if not (0 <= i < self.w and 0 <= j < self.h) or self.lleno[j * self.w + i]:
                return False
        return True

    def recta(self, a, b) -> bool:
        n = max(1, int(math.dist(a, b) / (self.c * .4)))
        return all(self.libre(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1))

    def camino(self, a, b) -> list:
        """El camino más corto de `a` a `b` sin pisar lo ocupado, con las esquinas alisadas. [] si no hay."""
        ini, fin = self._cerca(a), self._cerca(b)
        if ini is None or fin is None:
            return []
        W, lleno = self.w, self.lleno
        costo, viene, cola = {ini: 0.0}, {}, [(0.0, ini)]
        while cola:
            _f, p = heapq.heappop(cola)
            if p == fin:
                break
            for dx, dy, l in ((1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.42), (1, -1, 1.42), (-1, 1, 1.42), (-1, -1, 1.42)):
                q = (p[0] + dx, p[1] + dy)
                if not (0 <= q[0] < W and 0 <= q[1] < self.h) or lleno[q[1] * W + q[0]] or (dx and dy and (lleno[p[1] * W + q[0]] or lleno[q[1] * W + p[0]])):
                    continue
                n = costo[p] + l
                if n < costo.get(q, 1e9):
                    costo[q], viene[q] = n, p
                    heapq.heappush(cola, (n + math.dist(q, fin), q))
        if fin not in costo:
            return []
        pts, p = [], fin
        while p in viene:
            pts.append(p)
            p = viene[p]
        pts = [self._mundo(q) for q in [p] + pts[::-1]]
        salida, i = [pts[0]], 0
        while i < len(pts) - 1:
            j = len(pts) - 1
            while j > i + 1 and not self.recta(pts[i], pts[j]):
                j -= 1
            salida.append(pts[j])
            i = j
        return salida

    def _mundo(self, q) -> tuple:
        return self.x0 + (q[0] + .5) * self.c, self.y0 + (q[1] + .5) * self.c

    def _cerca(self, p):
        """La casilla libre más próxima (hasta 2,5 unidades)."""
        i, j = self._celda(p)
        mejor = None
        for r in range(6):
            for a in range(max(0, i - r), min(self.w, i + r + 1)):
                for b in range(max(0, j - r), min(self.h, j + r + 1)):
                    if not self.lleno[b * self.w + a]:
                        d = math.dist(self._mundo((a, b)), p)
                        if mejor is None or d < mejor[0]:
                            mejor = d, (a, b)
            if mejor:
                return mejor[1]
        return None


class Caminante:
    __slots__ = ('e', 'ruta', 'largos', 'total', 's', 'v', 'sentido', 'pausa', 'mira', 'x', 'y', 'puertas', 'cebras', 'andado', 'espera')

    def __init__(self, e, ruta, v, s, puertas=(False, False), cebras=()):
        self.e, self.ruta, self.v, self.puertas, self.cebras = e, ruta, v, puertas, cebras
        self.largos = [0.0]
        for a, b in zip(ruta, ruta[1:]):
            self.largos.append(self.largos[-1] + math.dist(a, b))
        self.total = self.largos[-1]
        self.s, self.sentido, self.pausa, self.andado, self.espera = s * self.total, 1, 0.0, s * 9, False
        self.x = self.y = self.mira = 0.0
        self._ubicar()

    def _ubicar(self):
        s = max(0.0, min(self.total, self.s))
        i = 1
        while i < len(self.largos) - 1 and self.largos[i] < s:
            i += 1
        a, b = self.ruta[i - 1], self.ruta[i]
        f = (s - self.largos[i - 1]) / max(1e-6, self.largos[i] - self.largos[i - 1])
        self.x, self.y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        meta = math.atan2(b[1] - a[1], b[0] - a[0]) + (0 if self.sentido > 0 else math.pi)
        return meta

    def paso(self, dt, carros):
        if self.pausa > 0:
            self.pausa -= dt
            return
        antes = (self.x, self.y)
        nuevo = self.s + self.v * dt * self.sentido
        self.espera = False
        for z in self.cebras:                               # antes de bajar del andén mira si viene un carro
            entra = z.dentro(*self._en(nuevo), .3)
            if entra and not z.dentro(*antes, .3) and any(z.viene(c) for c in carros):
                self.espera = True
                return
        self.s = nuevo
        self.andado += self.v * dt
        if not 0 <= self.s <= self.total:
            fin = 1 if self.s > self.total else 0
            self.s = max(0.0, min(self.total, self.s))
            self.sentido = -self.sentido
            self.pausa = 2.5 + (self.e['n'] * 37 % 40) / 10 if self.puertas[fin] else .4
        meta = self._ubicar()
        d = (meta - self.mira + math.pi) % (2 * math.pi) - math.pi
        self.mira += d * min(1.0, dt * 9)

    def _en(self, s):
        x, y = self.x, self.y
        guarda = self.s
        self.s = s
        self._ubicar()
        r = self.x, self.y
        self.s, self.x, self.y = guarda, x, y
        return r

    def alfa(self) -> int:
        """Al cruzar una puerta se pierde de a poco; adentro no se ve."""
        fin = self.puertas[1] and self.s > self.total - .5, self.puertas[0] and self.s < .5
        if self.pausa > 0 and any(fin):
            return 0
        d = min(self.total - self.s if self.puertas[1] else 9, self.s if self.puertas[0] else 9)
        return 255 if d > .5 else int(510 * max(0.0, d))


class Cebra:
    """El paso de peatones: (centro, medio ancho, medio fondo) y por dónde pasan los carros."""

    def __init__(self, x, y, mx, my):
        self.x, self.y, self.mx, self.my = x, y, mx, my

    def dentro(self, x, y, m=0.0) -> bool:
        return abs(x - self.x) < self.mx + m and abs(y - self.y) < self.my + m

    def viene(self, c) -> bool:
        """Un carro que ya no alcanza a frenar o que está encima."""
        dx, dy = self.x - c.x, self.y - c.y
        frente = dx * math.cos(c.mira) + dy * math.sin(c.mira)
        lado = abs(-dx * math.sin(c.mira) + dy * math.cos(c.mira))
        return lado < 4 and -(c.largo / 2 + 2.4) < frente < c.largo / 2 + (6.5 if c.vel > 1 else 1.4)


class Carro:
    __slots__ = ('cual', 'color', 'largo', 'ancho', 'alto', 's', 'vel', 'tope', 'x', 'y', 'mira', 'via')

    def __init__(self, cual, color, via, s):
        self.cual, self.color, self.via, self.s = cual, color, via, s
        self.largo, self.ancho, self.alto = {'bus': (8.4, 2.2, 3.1), 'carro': (4.1, 1.9, 1.75), 'camioneta': (4.8, 2.1, 2.4)}[cual]
        self.tope = 5.2 if cual == 'bus' else 6.4
        self.vel = self.tope
        self.x, self.y, self.mira = via.en(s)

    def paso(self, dt, otros, cebras, gente):
        libre = 99.0
        for o in otros:
            if o is not self and o.via is self.via:
                libre = min(libre, (o.s - self.s) % self.via.total - (o.largo + self.largo) / 2 - 1.6)
        for z in cebras:
            dx, dy = z.x - self.x, z.y - self.y
            frente = dx * math.cos(self.mira) + dy * math.sin(self.mira) - self.largo / 2 - 2.0
            if abs(-dx * math.sin(self.mira) + dy * math.cos(self.mira)) < 4 and -.6 < frente < 14 and any(z.dentro(p.x, p.y, .4) for p in gente):
                libre = min(libre, frente)
        meta = self.tope * max(0.0, min(1.0, libre / 7))
        self.vel += max(-14 * dt, min(4 * dt, meta - self.vel))
        self.s = (self.s + max(0.0, self.vel) * dt) % self.via.total
        self.x, self.y, self.mira = self.via.en(self.s)


class Via:
    """Un carril que da la vuelta a la manzana, con las esquinas redondas."""

    def __init__(self, x0, y0, x1, y1, r, sentido=1):
        pts = []
        for cx, cy, a in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
            pts += [(cx + r * math.cos(a + i * math.pi / 16), cy + r * math.sin(a + i * math.pi / 16)) for i in range(9)]
        self.pts = pts if sentido > 0 else pts[::-1]
        self.pts.append(self.pts[0])
        self.largos = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.largos.append(self.largos[-1] + math.dist(a, b))
        self.total = self.largos[-1]

    def en(self, s) -> tuple:
        lo, hi = 0, len(self.largos) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if self.largos[m] <= s else (lo, m)
        a, b = self.pts[lo], self.pts[lo + 1]
        f = (s - self.largos[lo]) / max(1e-6, self.largos[lo + 1] - self.largos[lo])
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, math.atan2(b[1] - a[1], b[0] - a[0])


_CARROS: dict = {}
GIROS = 48


def _carroceria(cual, color, dos, g, pal) -> list:
    """Los volúmenes de un carro en el origen, girado."""
    clave = (cual, color, dos, g, pal.hora, pal.clima)
    if clave in _CARROS:
        return _CARROS[clave]
    a = g * 2 * math.pi / GIROS
    ca, sa = math.cos(a), math.sin(a)

    def pieza(x, w, d, z, h, c, techo=None, lados=None, dz=None):
        pl = [(x + u * w / 2, v * d / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        pl = [(p * ca - q * sa, p * sa + q * ca) for p, q in pl]
        return prisma(pl, z, z + h if dz is None else [z + k for k in dz], c, techo, lados(pl, z, h) if lados else None)
    from alpha_football.ui.ciudad_volumen import adorno, pared
    vid, c, osc = pal['luz'] if pal.noche else pal['vidrio'], pal.tono(color), pal['oscuro']

    def llantas(pl, z, h):
        r = {}
        for i in (0, 2):
            q = pared(pl, i, z, z + h)
            r[i] = tuple(adorno(q, ((u - .09, 0), (u + .09, 0), (u + .09, .5), (u - .09, .5)), osc, .6) for u in (.2, .8))
        q = pared(pl, 1, z, z + h)
        r[1] = tuple(adorno(q, ((u, .45), (u + .2, .45), (u + .2, .75), (u, .75)), (255, 246, 200), 0) for u in (.06, .74))
        q = pared(pl, 3, z, z + h)
        r[3] = tuple(adorno(q, ((u, .45), (u + .18, .45), (u + .18, .75), (u, .75)), (222, 50, 56), 0) for u in (.06, .76))
        return r

    def ventanas(n, franja=None):
        def f(pl, z, h):
            r = {}
            for i in range(4):
                q, m = pared(pl, i, z, z + h), n if i % 2 == 0 else 1
                r[i] = tuple(adorno(q, ((j / m + .1 / m, .2), ((j + 1) / m - .1 / m, .2), ((j + 1) / m - .1 / m, .88), (j / m + .1 / m, .88)), vid, .7)
                             for j in range(m))
                if franja:
                    r[i] += (adorno(q, ((0, 0), (1, 0), (1, .1), (0, .1)), franja, 0),)
            return r
        return f
    if cual == 'bus':
        s = [pieza(0, 8.4, 2.2, .25, 1.2, c, None, llantas), pieza(-.05, 8.2, 2.1, 1.45, 1.45, c, pal.tono(dos), ventanas(6, pal.tono(dos)))]
    elif cual == 'camioneta':
        s = [pieza(0, 4.8, 2.1, .25, .95, c, None, llantas), pieza(-.5, 3.6, 1.95, 1.2, 1.15, c, None, ventanas(3))]
    else:
        s = [pieza(0, 4.1, 1.9, .25, .8, c, None, llantas), pieza(-.25, 2.3, 1.65, 1.05, .7, vid, c)]
    if len(_CARROS) > 400:
        _CARROS.clear()
    _CARROS[clave] = s
    return s


def bulto_carro(cam: Camara, c: Carro, dos, pal) -> Bulto:
    ca, sa = abs(math.cos(c.mira)), abs(math.sin(c.mira))
    mx, my = (c.largo * ca + c.ancho * sa) / 2, (c.largo * sa + c.ancho * ca) / 2
    qs = cam.puntos([(c.x + a * mx, c.y + b * my, z) for a in (-1, 1) for b in (-1, 1) for z in (0, c.alto)])
    x0, y0 = min(p[0] for p in qs) - 5, min(p[1] for p in qs) - 5
    r = pygame.Rect(int(x0), int(y0), int(max(p[0] for p in qs) + 6 - x0), int(max(p[1] for p in qs) + 6 - y0))

    def f(s):
        cam2 = cam.corrida(c.x, c.y)
        g = round(c.mira / (2 * math.pi) * GIROS) % GIROS
        px = cam.escala(c.x, c.y)
        som = _sombra_carro(c, g, px, cam)
        if som:
            s.blit(som[0], (round(som[1]), round(som[2])))
        for x in _carroceria(c.cual, c.color, dos, g, pal):
            pintar(s, cam2, x)
    return Bulto(c.x, c.y, mx, my, 0, c.alto, r, f, c)


_SOMBRA_CARRO: dict = {}


def _sombra_carro(c, g, px, cam):
    """La mancha debajo del carro."""
    a = g * 2 * math.pi / GIROS
    ca, sa = math.cos(a), math.sin(a)
    q = cam.puntos([(c.x + u * c.largo * .54 * ca - v * c.ancho * .6 * sa + .35, c.y + u * c.largo * .54 * sa + v * c.ancho * .6 * ca + .4, 0)
                    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    x0, y0 = min(p[0] for p in q), min(p[1] for p in q)
    w, h = int(max(p[0] for p in q) - x0) + 2, int(max(p[1] for p in q) - y0) + 2
    if w < 2 or h < 2 or w > 700 or h > 700:
        return None
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(s, (14, 22, 44, 90), [(x - x0, y - y0) for x, y in q])
    return s, x0, y0


# ════════════════════════════════════════════════════════════ el partidito del entrenamiento

BASES = ((-.62, .5), (-.2, .22), (-.24, .8), (.62, .5), (.2, .78), (.26, .2))


def partidito(t: float, n: int, i: int) -> tuple:
    """([(u, v, bando, fase de carrera, contento)], (balón u, v, alto)) con u y v de -1 a 1 en la cancha."""
    ciclo, pases = 9.6, 6
    vuelta, f = divmod(t + i * 2.3, ciclo)
    azar = random.Random(int(vuelta) * 31 + i)
    lado = 1 if int(vuelta) % 2 else -1
    bando = [k for k in range(n) if (k < n // 2) == (lado > 0)]
    base = BASES if n == 6 else (BASES[0], BASES[2], BASES[3], BASES[5])
    cadena = [bando[0]]
    while len(cadena) < pases:
        cadena.append(azar.choice([k for k in bando if k != cadena[-1]]))

    def lugar(k, cuando):
        u, v = base[k]
        av = min(1.0, cuando / ciclo * 1.25)
        return (max(-.84, min(.84, u + lado * (av * .75 - .25) + .06 * math.sin(cuando * 1.7 + k * 2))),
                max(.1, min(.9, v + .09 * math.sin(cuando * 1.1 + k * 1.9))))
    tramo = ciclo * .86 / pases
    j = min(pases - 1, int(f / tramo))
    q = min(1.0, (f - j * tramo) / tramo)
    a = lugar(cadena[j], f)
    if j < pases - 1:
        b, vuelo = lugar(cadena[j + 1], f), max(0.0, (q - .45) / .55)
    else:
        b, vuelo = (lado * .97, .5), min(1.0, max(0.0, (q - .3) / .35))
    g = vuelo * vuelo * (3 - 2 * vuelo)
    bola = (a[0] + (b[0] - a[0]) * g + (0 if vuelo else lado * .05), a[1] + (b[1] - a[1]) * g + (0 if vuelo else .03))
    gol = f > ciclo * .86 or (j == pases - 1 and q > .7)
    gente = []
    for k in range(n):
        u, v = lugar(k, f)
        if k not in bando:
            u, v = u + (bola[0] - u) * .38, v + (bola[1] - v) * .38
        gente.append((u, 2 * v - 1, k < n // 2, gol and k in bando))
    alto = math.sin(math.pi * vuelo) * (1.5 if j == pases - 1 else .7)
    return gente, (bola[0], 2 * bola[1] - 1, alto)


__all__ = ['ALTO', 'Bulto', 'Caminante', 'Carro', 'Cebra', 'FASES', 'MEDIO', 'PASO', 'Plano', 'Via', 'brillo', 'bulto_carro', 'bulto_persona',
           'caja', 'cupo', 'estilo', 'jugador', 'mezcla', 'obrero', 'partidito', 'persona']
