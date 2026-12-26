# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — El estadio de la ciudad deportiva: el mismo de la pantalla del estadio (tecla V), con su forma, sus
colores y su nombre, visto por la cámara del dron. La geometría es la de estadio_vivo; aquí solo se pone en el lote y se pinta.
"""
from __future__ import annotations

import math

import pygame

from alpha_football.ui import ciudad_volumen as W, estadio_piezas as P, estadio_vivo as V
from alpha_football.ui.ciudad_volumen import Solido, TINTA

MARGEN = .7                                # lo que queda libre entre el estadio y el borde del lote
ESQUINA = 21.1, 15.5                      # desde aquí hacia afuera, las esquinas del lote quedan libres
DE_LEJOS = 5.5                             # con menos píxeles por unidad, la gente va en dos filas y no en cuatro
_LUZ_PRENDIDA = (255, 226, 140)


def ficha(club, partes: tuple = ('', '')) -> tuple:
    """Lo que hace falta para armar el de ese club: (forma, colores, nombre). Sirve de clave de caché."""
    cl = V.colores(club)
    return V._clave_forma(club), (tuple(tuple(c) for c in cl['c']), tuple(cl['b']), tuple(cl['m'])), tuple(partes)


def _de_colores(uno, dos) -> tuple:
    cl = V.colores({'nombre': '', 'identidad': {'principal': tuple(uno), 'secundario': tuple(dos)}})
    return 'general', (tuple(tuple(c) for c in cl['c']), tuple(cl['b']), tuple(cl['m'])), ('', '')


def _geo(quien: tuple, n: int, chico: bool) -> dict:
    forma, (c, b, m), partes = quien
    return V._geometria(forma, n, {'c': list(c), 'b': b, 'm': m}, partes, chico)


_ESCALAS: dict = {}


def _dentro(huella: list, x: float, y: float) -> bool:
    return all((c - a) * (y - b) - (d - b) * (x - a) > 0 for (a, b), (c, d) in zip(huella, huella[1:] + huella[:1]))


def libre(s: Solido, x: float, y: float, r: float) -> bool:
    """Si ese cuadrado del suelo queda fuera del estadio."""
    return not any(_dentro(s.datos[6], x + a, y + b) for a in (-r, 0, r) for b in (-r, 0, r))


def escala(quien: tuple, w: float, d: float) -> float:
    """La misma para los cinco niveles, para que la cancha no cambie de tamaño al ampliar."""
    clave = (quien[0], w, d)
    if clave not in _ESCALAS:
        pts = _geo(quien, 5, True)['pts']
        k = min(.52, (w / 2 - MARGEN) / max(abs(p[0]) for p in pts), (d / 2 - MARGEN) / max(abs(p[1]) for p in pts))
        h, (a, b) = W.casco([(round(p[0], 2), round(p[1], 2)) for p in pts]), ESQUINA
        while any(_dentro(h, sx * a / k, sy * b / k) for sx in (-1, 1) for sy in (-1, 1)):     # las esquinas del lote son de los palcos y los banderones
            k *= .98
        _ESCALAS[clave] = k
    return _ESCALAS[clave]


def crear(x: float, y: float, w: float, d: float, n: int, pal, quien: tuple = None) -> tuple:
    """(el sólido, su escala). `quien` es la `ficha` del club."""
    quien = quien or _de_colores(pal.crudos['fuerte'], pal.crudos['claro'])
    k = escala(quien, w, d)
    pts = [(x + a * k, y + b * k, z * k) for a, b, z in _geo(quien, n, True)['pts']]
    huella = W.casco([(round(a, 2), round(b, 2)) for a, b, _z in pts])
    alto = max(p[2] for p in pts)
    muro: list = [None] * 24                                # por cada rumbo, lo más alto que hay afuera: de ahí sale la sombra
    for a, b, z in pts:
        i, r = int((math.atan2(b - y, a - x) / (2 * math.pi) % 1) * 24) % 24, math.hypot(a - x, b - y)
        r0, z0 = muro[i] or (0, 0)
        muro[i] = max(r0, r), max(z0, z if r > .75 * r0 else 0)
    xs, ys = [p[0] for p in huella], [p[1] for p in huella]
    s = Solido([(a, b, z) for z in (0, alto) for a, b in huella], (), clase='estadio', datos=(x, y, k, quien, n, pal, huella, muro),
               caja=(min(xs), min(ys), max(xs), max(ys), 0, alto))
    return s, k


def focos(s: Solido) -> list:
    """Cuatro puntos del borde del techo, de donde sale el resplandor de noche."""
    x, y, muro = s.datos[0], s.datos[1], s.datos[7]
    puestos = [(math.pi / 12 * (i + .5), muro[i]) for i in (2, 9, 14, 21) if muro[i]]
    return [(x + r * .86 * math.cos(a), y + r * .86 * math.sin(a), z) for a, (r, z) in puestos]


def a_medias(s: Solido, e: float) -> Solido:
    """El mismo, con la obra a una parte `e`: las tribunas van subiendo por turnos y lo que falta está en obra negra."""
    c = Solido(s.v, (), clase='estadio', datos=s.datos, sombra=s.sombra, caja=(s.x0, s.y0, s.x1, s.y1, s.z0, s.z1))
    c.n, c.parte = s.n, max(0.0, min(1.0, e))
    return c


def sombras(s: Solido) -> list:
    """La sombra que echa cada tramo del muro, en polígonos del suelo."""
    x, y, _k, _q, _n, _p, _h, muro = s.datos
    sx, sy = W.SOMBRA
    borde = [(x + r * math.cos((i + .5) * math.pi / 12), y + r * math.sin((i + .5) * math.pi / 12), z * s.parte)
             for i, (r, z) in enumerate(m or (0, 0) for m in muro)]
    salida = []
    for (a, b, z), (c, d, u) in zip(borde, borde[1:] + borde[:1]):
        if not z or not u:                                  # por ahí todavía no hay tribuna
            continue
        q = W.casco([(a, b), (c, d), (a + z * sx, b + z * sy), (c + u * sx, d + u * sy)])
        if len(q) > 2:
            salida.append([(i, j, 0) for i, j in q])
    return salida


def pintar(g: pygame.Surface, cam, x: Solido) -> None:
    """Algoritmo del pintor sobre las piezas del estadio, con la luz de la hora."""
    X, Y, k, quien, n, pal, huella, _muro = x.datos
    if min(cam.hondo(a, b, z) for a, b in huella[::3] for z in (0, x.z1)) < W.CERCA:
        return
    q = cam.puntos(x.v)
    w, h = g.get_size()
    if max(p[0] for p in q) < 0 or min(p[0] for p in q) > w or max(p[1] for p in q) < 0 or min(p[1] for p in q) > h:
        return
    s = cam.escala(X, Y, x.z1 / 2) * k                      # píxeles por unidad del estadio
    volando = W.VOLANDO['si'] and cam.aumento == 1
    t = W.VOLANDO.get('t', 0.0)
    lejos = volando or s / cam.aumento < DE_LEJOS
    geo = _geo(quien, n, lejos)
    m = cam.m
    # la cámara, llevada a las medidas del estadio: así los puntos se proyectan de una vez
    a0, b0, c0 = m[0] * k, m[1] * k, m[0] * X + m[1] * Y + m[2]
    d0, e0, f0, g0 = m[3] * k, m[4] * k, m[5] * k, m[3] * X + m[4] * Y + m[6]
    h0, i0, j0, k0 = m[7] * k, m[8] * k, m[9] * k, m[7] * X + m[8] * Y + m[10]
    cx, cy = cam.cx, cam.cy
    pts, caras = geo['pts'], geo['caras']
    parte, altos = x.parte, None
    if parte < 1:
        altos = []
        for i, c in enumerate(caras):
            fin = caras[i + 1]['ini'] if i + 1 < len(caras) else len(pts)
            altos += [max(0.0, min(1.0, parte * 1.7 - c['f'] * .7))] * (fin - c['ini'])
        pts = [(a, b, z * e) for (a, b, z), e in zip(pts, altos)]
    S = [(cx + (a0 * a + b0 * b + c0) * (r := 1 / (h0 * a + i0 * b + j0 * z + k0)), cy - (d0 * a + e0 * b + f0 * z + g0) * r) for a, b, z in pts]
    items = []
    for i, c in enumerate(caras):
        ini, nv = c['ini'], c['nv']
        if altos and altos[ini] < .02:
            continue
        a = b = z = 0.0
        for p in pts[ini:ini + nv]:
            a, b, z = a + p[0], b + p[1], z + p[2]
        lejos_, q = (h0 * a + i0 * b + j0 * z) / nv, c['cerca']
        if lejos_ < 0 and -30 < q < 0:        # el cerro del fondo, visto desde atrás, queda delante
            q = -q
        items.append((q * k - lejos_, i))
    items.sort()

    tonos: dict = {}

    def tono(c):
        v = tonos.get(c)
        if v is None:
            v = tonos[c] = pal.tono(c)
        return v
    poligono, linea, aalinea, llenar = pygame.draw.polygon, pygame.draw.line, pygame.draw.aaline, g.fill
    filo = 1 if s < 9 * cam.aumento else 2
    filo = max(1, round(filo * cam.aumento * .8))
    lado_w, lado_h = max(1, round(s * .3)), max(1, round(s * .34))
    crudo = pal['crudo'], pal['crudo2']

    def contorno(color, q, ancho):
        a = q[-1]
        for b in q:
            aalinea(g, color, a, b, ancho)
            a = b
    for _d, i in items:
        c = caras[i]
        ini, nv, tipo = c['ini'], c['nv'], c['tipo']
        q = S[ini:ini + nv]
        if tipo == 2:
            aalinea(g, TINTA, q[0], q[1], max(1, round(s * .3)))
            aalinea(g, tono(c['col']), q[0], q[1], max(1, round(s * .13)))
            continue
        area = sum(q[j - 1][0] * q[j][1] - q[j][0] * q[j - 1][1] for j in range(nv))
        if tipo == 1:
            if area >= -.2 or parte < 1:
                continue
            bl, br, tr, tl = q
            ancho, alto = br[0] - bl[0], ((bl[1] - tl[1]) + (br[1] - tr[1])) / 2
            if ancho < 1.5 or alto < 3:
                continue
            letra = (c['l'], tono(c['col']) if not pal.noche else c['col'], c['borde'], round(ancho * 2), round(alto * 2), round((br[1] - bl[1]) * 2),
                     round((bl[0] - tl[0]) * 2))
            img, ox, oy = V._lru(V._GLIFOS, letra, lambda: V._glifo(*letra[:3], *(v / 2 for v in letra[3:])), 900)
            g.blit(img, (round(bl[0] + ox), round(bl[1] + oy)))
            continue
        grada = c['grada']
        if (not c['dos'] and area >= 0) or (grada and -.3 < area < .3):
            continue
        en_obra = altos is not None and altos[ini] < .99
        col = c['col']
        if c['rombo'] and not en_obra:
            u, v = c['rombo']
            on = (math.sin(u * .63 + v * .55 - t * 2.6) + 1) / 2
            col = quien[1][0][0] if on > .55 else (255, 141, 159) if on > .42 else P.BLANCO
            col = col if pal.noche else tono(col)           # de noche, la fachada se enciende
        else:
            col = crudo[i % 2] if en_obra else tono(col)
        poligono(g, col, q)
        if grada:
            if not en_obra:
                for _a, _b, gente in c['filas']:
                    for j, color, _salta in gente[::2] if volando else gente:
                        px, py = S[j]
                        llenar(tono(color), (px - s * .15, py - s * .17, lado_w * c['ancha'], lado_h))
            contorno(V._por(col, .35), q, max(1, round(cam.aumento * .7)))
            continue
        contorno(TINTA, q, filo)
        if en_obra or volando:
            continue
        if 'lamas' in c and s > 5 * cam.aumento:
            osc = V._por(col, .62)
            for a, b in c['lamas']:
                aalinea(g, osc, S[a], S[b])
        if 'banda' in c:
            idx, bc = c['banda']
            r = [S[j] for j in idx]
            poligono(g, tono(bc), r)
            contorno(TINTA, r, 1)
        if 'huecos' in c:
            for j, (idx, hc, _cabezas) in enumerate(c['huecos']):
                prendida = pal.noche and (c['palco'] or j % 3)
                poligono(g, _LUZ_PRENDIDA if prendida else tono(hc), [S[u] for u in idx])


W.PINTORES['estadio'] = pintar
