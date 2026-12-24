# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Logos de las marcas parodia

Cada patrocinador tiene un logo dibujado por programa (sin imágenes). Las fichas con el dibujo, los
colores y la letra de cada marca están en ui/logos_fichas.py; aquí vive el motor que las pinta.

USO
    from alpha_football.ui.logos_marcas import logo
    screen.blit(logo("Adibas", 200, 80), (x, y))                    # a color, pensado para fondo blanco
    screen.blit(logo("Adibas", 200, 80, 'tinta_blanca'), (x, y))    # una tinta: camisetas y vallas
    screen.blit(logo("Adibas", 18, 18, 'mini'), (x, y))             # listas: solo el símbolo
    screen.blit(logo("Adibas", 110, 18, 'mini'), (x, y))            # símbolo y nombre, si cabe legible

    logo(marca, ancho, alto, modo='color') -> Surface transparente de ancho x alto exactos, con el logo
    centrado y lo más grande posible. Elige solo entre símbolo al lado o arriba y una o dos líneas.
    Modos: 'color', 'tinta_negra', 'tinta_blanca' y 'mini'. En las de una tinta, lo claro queda calado.
    Una marca desconocida (creada en el editor) recibe un logotipo estable a partir de su nombre.

    La Surface viene de una caché compartida: no se pinta encima; si hace falta, usa .copy().
"""
import logging
import math
import re
import zlib
from functools import lru_cache
from pathlib import Path

import pygame

from alpha_football.ui.logos_fichas import COLORES, FICHAS, PIEZAS, Ficha

logger = logging.getLogger(__name__)

FUENTES = Path(__file__).resolve().parent.parent / 'assets' / 'fuentes'
ARCHIVOS = {'T': 'Teko-Bold.ttf', 'A': 'ArchivoNarrow-Bold.ttf', 'M': 'ArchivoNarrow-Medium.ttf'}
MODOS = ('color', 'tinta_negra', 'tinta_blanca', 'mini')
CUERPO = 96           # tamaño de fuente del original de cada texto, antes de escalarlo
MARGEN = 14           # aire alrededor del texto mientras se deforma
MINI_LETRA = 8.5      # alto mínimo en px del nombre para que el mini lo incluya


# ---------------------------------------------------------------- letras

@lru_cache(maxsize=4)
def _fuente(clave: str) -> pygame.font.Font:
    if not pygame.font.get_init():
        pygame.font.init()
    try:
        return pygame.font.Font(str(FUENTES / ARCHIVOS[clave]), CUERPO)
    except Exception as e:
        logger.warning(f"Falta la fuente de logos {clave}: {e}")
        return pygame.font.Font(None, CUERPO)


@lru_cache(maxsize=512)
def _estilo(texto: str) -> dict:
    """'A w1.2 i12 g3 s4 min' -> fuente, ancho, inclinación, grosor, espaciado, onda, arco, cortes, serifa."""
    e = {'fuente': 'A', 'w': 1.0, 'i': 0.0, 'g': 0.0, 's': 0.0, 'v': 0.0, 'u': 0.0, 'h': 0.0, 'b': 0.0, 'serifa': False, 'caja': ''}
    for t in texto.replace('/', ' ').split():
        if t in ARCHIVOS:
            e['fuente'] = t
        elif t in ('min', 'MAY'):
            e['caja'] = t
        elif t == 'S':
            e['serifa'] = True
        else:
            # las medidas de las fichas están pensadas para un cuerpo de 120
            e[t[0]] = float(t[1:]) * (CUERPO / 120 if t[0] in 'gsvub' else 1)
    # al engordar, las letras se separan lo mismo para que no se peguen
    e['g'] *= 0.75
    e['s'] += 1.5 * e['g'] / e['w']
    e['s'] += 5 if e['serifa'] else 0
    e['g'] += e['b']      # el borde engorda sin separar
    return e


_HAY_TINTA = b'0' * 129 + b'1' * 127


def _poner_serifas(sup: pygame.Surface) -> None:
    """Alarga los pies y las cabezas de los trazos rectos para fingir una letra con serifa."""
    f = _fuente('A')
    may = f.metrics('H')[0][3]
    grueso, vuelo = max(3, may // 17), max(3, may // 15)

    def tramos(y):
        fila = pygame.image.tobytes(sup.subsurface((0, y, sup.get_width(), 1)), 'RGBA')[3::4].translate(_HAY_TINTA)
        salida, fin = [], 0
        while (inicio := fila.find(b'1', fin)) >= 0:
            fin = fila.find(b'0', inicio)
            fin = len(fila) if fin < 0 else fin
            salida.append((inicio, fin))
        return salida

    base = MARGEN + f.get_ascent()
    # pies en la línea base; cabezas a la altura de las mayúsculas y de las letras altas
    for y, dentro in [(base - 1, -1)] + [(base - alto, 1) for alto in {may, f.metrics('d')[0][3]}]:
        filas = [min(sup.get_height() - 1, max(0, y + dentro * d)) for d in (2, 12, -3)]
        cerca, lejos, fuera = (tramos(n) for n in filas)
        for a, b in cerca:
            recto = b - a < may * 0.32 and any(abs(a - c) < 5 and abs(b - d) < 5 for c, d in lejos)
            sigue = any(c < b and d > a for c, d in fuera)
            medio = (a + b) // 2
            if not recto or sigue or any(sup.get_at((medio, y + dentro * d))[3] < 128 for d in range(4, int(may * 0.4), 5)):
                continue      # curva, trazo que continúa o el punto de una i
            sup.fill(sup.get_at((medio, filas[0])), (a - vuelo, y - grueso + 1 if dentro < 0 else y, b - a + 2 * vuelo, grueso))


@lru_cache(maxsize=400)
def _letras(texto: str, estilo: str, colores: tuple = ((255, 255, 255),)) -> pygame.Surface:
    """Texto ya deformado y recortado a su tinta. Con varios colores, uno por letra (el último se repite)."""
    e = _estilo(estilo)
    f = _fuente(e['fuente'])
    if e['caja']:
        texto = texto.lower() if e['caja'] == 'min' else texto.upper()
    margen = MARGEN
    if e['s'] or len(colores) > 1:
        ancho = f.size(texto)[0] + int(max(0, e['s']) * len(texto))
        sup = pygame.Surface((ancho + 2 * margen, f.get_height() + 2 * margen), pygame.SRCALPHA)
        sup.fill((*colores[0], 0))
        n = 0
        for i, letra in enumerate(texto):
            if letra != ' ':
                x = margen + f.size(texto[:i])[0] + int(i * e['s'])
                sup.blit(f.render(letra, True, colores[min(n, len(colores) - 1)]), (x, margen))
                n += 1
    else:
        t = f.render(texto, True, colores[0])
        sup = pygame.Surface((t.get_width() + 2 * margen, t.get_height() + 2 * margen), pygame.SRCALPHA)
        sup.fill((*colores[0], 0))
        sup.blit(t, (margen, margen))
    if e['serifa']:
        _poner_serifas(sup)
    if e['w'] != 1:
        sup = pygame.transform.smoothscale(sup, (max(1, int(sup.get_width() * e['w'])), sup.get_height()))
    if e['g']:
        g, base = e['g'], sup
        extra = int(g) + 2
        sup = pygame.Surface((base.get_width() + 2 * extra, base.get_height() + 2 * extra), pygame.SRCALPHA)
        sup.fill((*colores[0], 0))
        pasos = 8 if g < 4.5 else 12
        for i in range(pasos):
            a = math.tau * i / pasos
            sup.blit(base, (extra + round(g * math.cos(a)), extra + round(g * math.sin(a))))
        sup.blit(base, (extra, extra))
    ancho, alto = sup.get_size()
    if e['v'] or e['u']:      # ondear o arquear la línea
        amp = int(abs(e['v']) + abs(e['u'])) + 1
        nueva = pygame.Surface((ancho, alto + 2 * amp), pygame.SRCALPHA)
        nueva.fill((*colores[0], 0))
        for x in range(0, ancho, 2):
            p = x / ancho
            dy = e['v'] * math.sin(p * math.tau) + e['u'] * (2 * (2 * p - 1) ** 2 - 1)
            nueva.blit(sup, (x, amp + round(dy)), (x, 0, 2, alto))
        sup, alto = nueva, alto + 2 * amp
    if e['i']:
        k = math.tan(math.radians(e['i']))
        extra = int(abs(k) * alto) + 1
        nueva = pygame.Surface((ancho + extra, alto), pygame.SRCALPHA)
        nueva.fill((*colores[0], 0))
        for y in range(alto):
            nueva.blit(sup, (round(k * (alto - y)) if k > 0 else round(extra + k * (alto - y)), y), (0, y, ancho, 1))
        sup = nueva
    caja = sup.get_bounding_rect(40)
    if caja.w < 1 or caja.h < 1:
        caja = pygame.Rect(0, 0, 10, 10)
    sup = sup.subsurface(caja).copy()
    for i in range(int(e['h'])):      # cortes horizontales
        paso = caja.h / (e['h'] + 1)
        sup.fill((*colores[0], 0), (0, int(paso * (i + 1) - caja.h * 0.02), caja.w, max(2, int(caja.h * 0.045))))
    return sup


# ---------------------------------------------------------------- figuras: todo acaba en polígonos y trazos
# Un elemento es ('pol', color, puntos), ('tra', color, puntos, grosor) o ('txt', color, texto, estilo, x, y, w, h).

def _elipse(x, y, rx, ry, giro=0.0, n=44):
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    salida = []
    for i in range(n):
        a = math.tau * i / n
        px, py = rx * math.cos(a), ry * math.sin(a)
        salida.append((x + px * c - py * s, y + px * s + py * c))
    return salida


def _curva(p, cerrada):
    """Curva suave (Catmull-Rom) que pasa por todos los puntos."""
    n, salida = len(p), []
    for i in range(n if cerrada else n - 1):
        if cerrada:
            a, b, c, d = p[i - 1], p[i], p[(i + 1) % n], p[(i + 2) % n]
        else:
            a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(n - 1, i + 2)]
        for k in range(8):
            t = k / 8
            salida.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                                       + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return salida if cerrada else salida + [p[-1]]


def _camino(tokens):
    """Camino al estilo SVG con M, L, Q, C y Z en coordenadas absolutas."""
    puntos, i, orden = [], 0, 'M'
    while i < len(tokens):
        if tokens[i] in 'MLQCZ':
            orden = tokens[i]
            i += 1
            continue
        n = {'M': 2, 'L': 2, 'Q': 4, 'C': 6}[orden]
        v = [float(x) for x in tokens[i:i + n]]
        i += n
        if n == 2:
            puntos.append((v[0], v[1]))
            continue
        control = [puntos[-1]] + list(zip(v[0::2], v[1::2]))
        for k in range(1, 13):
            t, q = k / 12, control
            while len(q) > 1:
                q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
            puntos.append(q[0])
    return puntos


def _girar(p, cx, cy, grados):
    c, s = math.cos(math.radians(grados)), math.sin(math.radians(grados))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in p]


def _cambiar(elem, f, k):
    """Aplica f a los puntos de un elemento y k a sus grosores (los textos se mueven, no giran)."""
    if elem[0] == 'pol':
        return ('pol', elem[1], f(elem[2]))
    if elem[0] == 'tra':
        return ('tra', elem[1], f(elem[2]), elem[3] * k)
    _, color, texto, estilo, x, y, w, h = elem
    (cx, cy), = f([(x + w / 2, y + h / 2)])
    return ('txt', color, texto, estilo, cx - w * k / 2, cy - h * k / 2, w * k, h * k)


def _figura(orden: str) -> list:
    t = orden.replace(',', ' ').split()
    op, color = t[0], t[1]
    if op[0] == '@':      # pieza del catálogo: @pieza color/color x y tamaño [giro]
        colores = color.split('/')
        x, y, tam = (float(v) for v in t[2:5])
        giro = float(t[5]) if len(t) > 5 else 0
        k = tam / 100

        def mover(p):
            p = [(x + (a - 50) * k, y + (b - 50) * k) for a, b in p]
            return _girar(p, x, y, giro) if giro else p
        salida = []
        for e in dibujar(PIEZAS[op[1:]]):
            c = e[1]
            if c in '123':
                c = colores[min(int(c), len(colores)) - 1]
            salida.append(_cambiar((e[0], c) + e[2:], mover, k))
        return salida
    if op == 'z':
        return [('pol', color, _camino(t[2:]))]
    if op == 't':
        x, y, h = float(t[2]), float(t[3]), float(t[4])
        texto, estilo = t[5].replace('_', ' '), t[6] if len(t) > 6 else 'A'
        m = _letras(texto, estilo)
        w = h * m.get_width() / m.get_height()
        return [('txt', color, texto, estilo, x - w / 2, y - h / 2, w, h)]
    v = [float(x) for x in t[2:]]
    if op == 'c':
        return [('pol', color, _elipse(v[0], v[1], v[2], v[2]))]
    if op == 'e':
        return [('pol', color, _elipse(*v[:4], v[4] if len(v) > 4 else 0))]
    if op == 'o':         # anillo: x y rx ry grosor [giro]
        p = _elipse(*v[:4], v[5] if len(v) > 5 else 0)
        return [('tra', color, p + p[:1], v[4])]
    if op == 'r':         # rectángulo: x y w h [radio] [giro]
        x, y, w, h = v[:4]
        r = min(v[4] if len(v) > 4 else 0, w / 2, h / 2)
        p = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        if r > 0:
            p = []
            for cx, cy, a0 in ((x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180), (x + w - r, y + r, 270)):
                p += [(cx + r * math.cos(math.radians(a0 + g)), cy + r * math.sin(math.radians(a0 + g))) for g in range(0, 91, 15)]
        return [('pol', color, _girar(p, x + w / 2, y + h / 2, v[5]) if len(v) > 5 else p)]
    if op in 'pq':
        p = list(zip(v[0::2], v[1::2]))
        return [('pol', color, _curva(p, True) if op == 'q' else p)]
    if op in 'lk':
        p = list(zip(v[1::2], v[2::2]))
        return [('tra', color, _curva(p, False) if op == 'k' else p, v[0])]
    if op == 'a':         # arco: x y radio grosor desde hasta (0 = derecha, 90 = arriba)
        x, y, r, w, a0, a1 = v
        n = max(6, int(abs(a1 - a0) / 9))
        return [('tra', color, [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                                 y - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w)]
    if op in 'sg':        # estrella: x y r puntas interior [giro]; polígono regular: x y r lados [giro]
        x, y, r, n = v[0], v[1], v[2], int(v[3])
        if op == 's':
            giro, radios, m = (v[5] if len(v) > 5 else 0), (r, r * v[4]), 2 * n
        else:
            giro, radios, m = (v[4] if len(v) > 4 else 0), (r, r), n
        return [('pol', color, [(x + radios[i % 2] * math.sin(math.tau * i / m + math.radians(giro)),
                                 y - radios[i % 2] * math.cos(math.tau * i / m + math.radians(giro))) for i in range(m)])]
    if op == 'm':         # pincelada: grosor máximo y tres puntos (curva que empieza y acaba en punta)
        w, a, b, c = v[0], (v[1], v[2]), (v[3], v[4]), (v[5], v[6])
        ida, vuelta = [], []
        for i in range(17):
            k = i / 16
            x = (1 - k) ** 2 * a[0] + 2 * k * (1 - k) * b[0] + k * k * c[0]
            y = (1 - k) ** 2 * a[1] + 2 * k * (1 - k) * b[1] + k * k * c[1]
            dx = 2 * (1 - k) * (b[0] - a[0]) + 2 * k * (c[0] - b[0])
            dy = 2 * (1 - k) * (b[1] - a[1]) + 2 * k * (c[1] - b[1])
            n, g = math.hypot(dx, dy) or 1, w / 2 * math.sin(math.pi * k)
            ida.append((x - dy / n * g, y + dx / n * g))
            vuelta.append((x + dy / n * g, y - dx / n * g))
        return [('pol', color, ida + vuelta[::-1])]
    raise ValueError(f"Orden de logo desconocida: {orden}")


@lru_cache(maxsize=600)
def dibujar(ordenes: str) -> tuple:
    """Convierte las órdenes de una ficha en elementos. 'x n cx cy' repite en giro la orden siguiente e 'y cx' la refleja."""
    salida, repetir = [], None
    for orden in ordenes.split(';'):
        orden = orden.strip()
        if not orden:
            continue
        if orden[0] in 'xy' and orden[1] == ' ':
            repetir = [orden[0]] + [float(v) for v in orden.split()[1:]]
            continue
        elementos = _figura(orden)
        if repetir and repetir[0] == 'x':
            n, cx, cy = int(repetir[1]), repetir[2], repetir[3]
            elementos = [_cambiar(e, lambda p, i=i: _girar(p, cx, cy, 360 * i / n), 1) for i in range(n) for e in elementos]
        elif repetir:
            cx = repetir[1]
            elementos = elementos + [_cambiar(e, lambda p: [(2 * cx - a, b) for a, b in p], 1) for e in elementos]
        repetir = None
        salida += elementos
    return tuple(salida)


def _caja(elementos) -> tuple:
    """(x0, y0, x1, y1) de todo lo dibujado."""
    x0 = y0 = 1e9
    x1 = y1 = -1e9
    for e in elementos:
        if e[0] == 'txt':
            a, b, c, d = e[4], e[5], e[4] + e[6], e[5] + e[7]
        else:
            g = e[3] / 2 if e[0] == 'tra' else 0
            xs, ys = [p[0] for p in e[2]], [p[1] for p in e[2]]
            a, b, c, d = min(xs) - g, min(ys) - g, max(xs) + g, max(ys) + g
        x0, y0, x1, y1 = min(x0, a), min(y0, b), max(x1, c), max(y1, d)
    return (x0, y0, x1, y1) if x1 > x0 else (0, 0, 1, 1)


def _mover(elementos, k, dx, dy) -> list:
    return [_cambiar(e, lambda p: [(x * k + dx, y * k + dy) for x, y in p], k) for e in elementos]


# ---------------------------------------------------------------- composición

def _vestir(caja, ordenes) -> list:
    """Fondos y adornos: x en % del ancho de la caja, y y grosores en % de su alto. Círculos, estrellas y
    piezas conservan su forma. 'R color aire_x aire_y radio [sesgo]' es un marco alrededor, en % del alto."""
    x0, y0, x1, y1 = caja
    kx, ky = (x1 - x0) / 100, (y1 - y0) / 100
    salida, previa = [], ''
    for orden in ordenes.split(';'):
        orden = orden.strip()
        if orden[:2] in ('x ', 'y '):
            previa = orden + ';'
            continue
        t = orden.split()
        if t[0] == 'R':
            ax, ay, radio = (float(v) * ky for v in t[2:5])
            sesgo = float(t[5]) * ky if len(t) > 5 else 0
            for e in _figura(f"r {t[1]} {x0 - ax} {y0 - ay} {x1 - x0 + 2 * ax} {y1 - y0 + 2 * ay} {radio}"):
                medio, alto = (y0 + y1) / 2, y1 - y0 + 2 * ay
                salida.append(('pol', e[1], [(x + sesgo * (medio - y) / alto, y) for x, y in e[2]]))
            continue
        rigida = t[0][0] in 'csgot@'
        elementos = dibujar(previa + orden)
        previa = ''
        cx = sum(_caja(elementos)[0::2]) / 2
        for e in elementos:
            if rigida:
                salida.append(_cambiar(e, lambda p: [(x0 + cx * kx + (a - cx) * ky, y0 + b * ky) for a, b in p], ky))
            else:
                salida.append(_cambiar(e, lambda p: [(x0 + a * kx, y0 + b * ky) for a, b in p], ky))
    return salida


def _nombre(ficha: Ficha, lineas: tuple, escalas: tuple, vestido: bool) -> list:
    """El nombre en una o varias líneas centradas, con su fondo y su adorno. La línea mayor mide 100 de alto."""
    medidas = []
    for texto, k in zip(lineas, escalas):
        s = _letras(texto, ficha.letra)
        medidas.append((s.get_width() * 100 * k / s.get_height(), 100 * k))
    ancho = max(w for w, _ in medidas)
    colores = ficha.color.split('|')
    elementos, y = [], 0
    for i, (texto, (w, h)) in enumerate(zip(lineas, medidas)):
        x = 0 if ficha.izquierda else (ancho - w) / 2
        elementos.append(('txt', colores[min(i, len(colores) - 1)], texto, ficha.letra, x, y, w, h))
        y += h + 20
    if ficha.halo:        # borde de otro color alrededor de las letras
        color, grosor = ficha.halo.split()
        grosor = float(grosor)
        bordes = []
        for _, _, texto, estilo, x, y0, w, h in elementos:
            k = h / _letras(texto, estilo).get_height()
            borde = f"{estilo} b{grosor}"
            m = _letras(texto, borde)
            bw, bh = m.get_width() * k, m.get_height() * k
            bordes.append(('txt', color, texto, borde, x + (w - bw) / 2, y0 + (h - bh) / 2, bw, bh))
        elementos = bordes + elementos
    if vestido:
        elementos = _con_fondo(ficha, elementos, True)
    return elementos


def _con_fondo(ficha: Ficha, elementos: list, adorno: bool) -> list:
    caja = _caja(elementos)
    if ficha.fondo:
        elementos = _vestir(caja, ficha.fondo) + elementos
    if adorno and ficha.adorno:
        elementos = elementos + _vestir(caja, ficha.adorno)
    return elementos


def _partir(nombre: str):
    """Corta el nombre en dos líneas lo más parejas posible, o None si es una sola palabra."""
    palabras = nombre.split()
    if len(palabras) < 2:
        return None
    cortes = [(' '.join(palabras[:i]), ' '.join(palabras[i:])) for i in range(1, len(palabras))]
    return min(cortes, key=lambda c: max(len(c[0]), len(c[1])))


def _siglas(ficha: Ficha, nombre: str) -> str:
    if ficha.siglas:
        return ficha.siglas
    palabras = [p for p in re.split(r"[\s\-']+", nombre) if p]
    return ''.join(p[0] for p in palabras[:2]) if len(palabras) > 1 else nombre[:2]


def _simbolo(ficha: Ficha, nombre: str) -> list:
    """El símbolo de la marca; si solo tiene letras, sus iniciales vestidas con su mismo fondo."""
    if ficha.simbolo:
        return list(dibujar(ficha.simbolo))
    siglas = _siglas(ficha, nombre)
    if ficha.fondo:
        return _con_fondo(ficha, _nombre(ficha, (siglas,), (1,), False), False)
    color = ficha.color.split('|')[-1]
    color = color[1] if color[0] == '=' else color.rstrip('+-')
    elementos = _nombre(ficha._replace(color='W', halo=''), (siglas,), (1,), False)
    x0, y0, x1, y1 = _caja(elementos)
    lado = max(x1 - x0 + 44, 150)
    fondo = dibujar(f"r {color} {(x0 + x1 - lado) / 2} {(y0 + y1) / 2 - 75} {lado} 150 34")
    return list(fondo) + elementos


def _juntar(simbolo: list, nombre: list, tam: float, arriba: bool, derecha: bool) -> list:
    """Pone el símbolo, con 'tam' de alto, al lado o encima del nombre."""
    s, n = _caja(simbolo), _caja(nombre)
    k = tam / (s[3] - s[1])
    ancho, aire = (s[2] - s[0]) * k, 26
    if arriba:
        dx, dy = (n[0] + n[2] - ancho) / 2, n[1] - aire - tam
    else:
        dx, dy = (n[2] + aire if derecha else n[0] - aire - ancho), (n[1] + n[3] - tam) / 2
    return _mover(simbolo, k, dx - s[0] * k, dy - s[1] * k) + nombre


def _componer(ficha: Ficha, nombre: str, ancho: float, alto: float, mini: bool) -> list:
    """Prueba las disposiciones permitidas y devuelve la que mejor llena la caja con el nombre más grande."""
    simbolo = _simbolo(ficha, nombre)
    dentro = 'D' in ficha.comp
    variantes = []
    if ficha.lineas and not mini:
        lineas = tuple(ficha.lineas.split('|'))
        variantes.append((lineas, ficha.escalas or (1,) * len(lineas)))
    if mini or not ficha.escalas:
        variantes.append(((nombre,), (1,)))
        corte = _partir(nombre)
        if corte and not ficha.lineas and not mini and '1' not in ficha.comp:
            variantes.append((corte, (1, 1)))
    mejor, nota_mejor, letra_mejor = None, -1.0, 0.0
    for lineas, escalas in variantes:
        texto = _nombre(ficha, lineas, escalas, not dentro)
        alto_texto = _caja(texto)[3] - _caja(texto)[1]
        opciones = []
        if ficha.simbolo and 'S' not in ficha.comp:
            if 'A' not in ficha.comp or mini:
                opciones += [(alto_texto * k, False) for k in ((1.35, 1.7) if mini else (1.0, 1.25, 1.6, 2.0))]
            if 'L' not in ficha.comp and not mini:
                opciones += [(100 * k, True) for k in (1.4, 2.0, 2.8, 3.8)]
        else:
            opciones.append(None)
        for op in opciones:
            todo = _juntar(simbolo, texto, *op, 'R' in ficha.comp) if op else texto
            if dentro:
                todo = _con_fondo(ficha, todo, True)
            x0, y0, x1, y1 = _caja(todo)
            k = min(ancho / (x1 - x0), alto / (y1 - y0))
            lleno = (x1 - x0) * (y1 - y0) * k * k / (ancho * alto)
            area_simbolo = (op[0] * k) ** 2 / (ancho * alto) if op else 0.2
            nota = (100 * k / alto) ** 0.6 * lleno ** 0.5 * (0.25 + min(0.5, area_simbolo)) ** 0.5
            if nota > nota_mejor:
                mejor, nota_mejor, letra_mejor = todo, nota, 100 * k
    if mini and letra_mejor < MINI_LETRA:
        return _con_fondo(ficha, simbolo, False) if dentro and ficha.simbolo else simbolo
    return mejor


# ---------------------------------------------------------------- pintura

def _rgb(color: str, tinta: bool) -> tuple:
    """Color de una ficha. A una tinta: negro lo que se pinta y blanco lo calado ('-' cala, '+' pinta)."""
    marca = color[-1] if color[-1] in '+-' else ''
    color = color.rstrip('+-')
    if tinta:
        calado = marca == '-' or (color == 'W' and marca != '+')
        return (255, 255, 255) if calado else (0, 0, 0)
    h = COLORES.get(color, color)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _pintar(lienzo: pygame.Surface, elementos: list, tinta: bool) -> None:
    for e in elementos:
        if e[0] == 'txt':
            _, color, texto, estilo, x, y, w, h = e
            varios = color[0] == '='      # '=BRY': un color por letra
            rgb = tuple(_rgb(c, tinta) for c in (color[1:] if varios and not tinta else color.lstrip('=')[0] if varios else [color]))
            s = pygame.transform.smoothscale(_letras(texto, estilo, rgb), (max(1, round(w)), max(1, round(h))))
            lienzo.blit(s, (round(x), round(y)))
            continue
        rgb = _rgb(e[1], tinta)
        if e[0] == 'pol':
            pygame.draw.polygon(lienzo, rgb, e[2])
            continue
        p, g = e[2], e[3] / 2
        for (x0, y0), (x1, y1) in zip(p, p[1:]):
            n = math.hypot(x1 - x0, y1 - y0)
            if n:
                a, b = -(y1 - y0) / n * g, (x1 - x0) / n * g
                pygame.draw.polygon(lienzo, rgb, ((x0 + a, y0 + b), (x1 + a, y1 + b), (x1 - a, y1 - b), (x0 - a, y0 - b)))
        for c in p:
            pygame.draw.circle(lienzo, rgb, c, g)


_NEGADO = bytes(255 - i if i < 252 else 0 for i in range(256))      # el reescalado deja blancos de 254


def _a_una_tinta(sup: pygame.Surface, valor: int) -> pygame.Surface:
    """Dibujo negro sobre blanco -> Surface transparente donde lo negro es tinta del valor pedido."""
    datos = pygame.image.tobytes(sup, 'RGBA')
    salida = bytearray([valor]) * len(datos)
    salida[3::4] = datos[0::4].translate(_NEGADO)
    return pygame.image.frombytes(bytes(salida), sup.get_size(), 'RGBA')


# ---------------------------------------------------------------- marcas sin ficha

_LETRAS_NUEVAS = ('A w1.25 MAY', 'T w1.2 MAY', 'A w1.35 min g3', 'T i12 MAY', 'A S w1.1', 'A w1.2 i14 g2', 'M w1.3 s4 MAY')
_COLORES_NUEVOS = ('R', 'B', 'G', 'O', 'N', 'P', 'E', 'M', 'U', 'K')
_FORMAS_NUEVAS = ('c 1 50 50 50', 'r 1 0 0 100 100 24', '@escudo 1 50 50 108', 'g 1 50 50 56 6', 'r 1 8 8 84 84 10 45',
                  'e 1 50 50 62 46', 'p 1 18 0 116 0 82 100 -16 100', 's 1 50 50 58 12 0.86')


def _ficha_nueva(nombre: str) -> Ficha:
    """Ficha estable para una marca creada en el editor: el mismo nombre da siempre el mismo logo."""
    n = zlib.crc32(nombre.encode('utf-8', 'replace'))
    letra = _LETRAS_NUEVAS[n % len(_LETRAS_NUEVAS)]
    color = _COLORES_NUEVOS[n // 7 % len(_COLORES_NUEVOS)]
    forma = _FORMAS_NUEVAS[n // 70 % len(_FORMAS_NUEVAS)].replace(' 1 ', f' {color} ', 1)
    siglas = _siglas(Ficha(), nombre).upper().replace(';', '').replace('_', '').replace(',', '') or '?'
    return Ficha(letra=letra, color=color, simbolo=f"{forma}; t W 50 50 {52 if len(siglas) < 2 else 44} {siglas} A/w1.15")


def _limpiar(marca) -> str:
    """Nombre dibujable: sin caracteres de control ni los que la fuente no trae."""
    texto = ' '.join(str(marca if marca is not None else '').split())
    f = _fuente('A')
    visibles = [c for c in texto if c.isprintable() and ord(c) < 0xFFFF and (f.metrics(c) or [None])[0]]
    return ' '.join(''.join(visibles).split())[:60] or '?'


# ---------------------------------------------------------------- API

@lru_cache(maxsize=1500)
def _logo(marca: str, ancho: int, alto: int, modo: str) -> pygame.Surface:
    ficha = FICHAS.get(marca)
    nombre = marca if ficha else _limpiar(marca)
    ficha = ficha or _ficha_nueva(nombre)
    tinta = modo.startswith('tinta')
    # 3x en los tamaños normales; menos en los enormes, donde no se nota y sale caro
    s = 4 if alto <= 24 else 3 if ancho * alto <= 130_000 else 2 if ancho * alto <= 500_000 else 1
    borde = 0.5 if modo == 'mini' else max(1.0, min(ancho, alto) * 0.02)
    util_w, util_h = max(0.5, ancho - 2 * borde), max(0.5, alto - 2 * borde)
    elementos = _componer(ficha, nombre, util_w, util_h, modo == 'mini')
    x0, y0, x1, y1 = _caja(elementos)
    k = min(util_w / (x1 - x0), util_h / (y1 - y0)) * s
    elementos = _mover(elementos, k, (ancho * s - (x0 + x1) * k) / 2, (alto * s - (y0 + y1) * k) / 2)
    lienzo = pygame.Surface((ancho * s, alto * s), pygame.SRCALPHA)
    lienzo.fill((255, 255, 255, 255 if tinta else 0))
    _pintar(lienzo, elementos, tinta)
    if s > 1:
        lienzo = pygame.transform.smoothscale(lienzo, (ancho, alto))
    return _a_una_tinta(lienzo, 0 if modo == 'tinta_negra' else 255) if tinta else lienzo


def logo(marca, ancho: int, alto: int, modo: str = 'color') -> pygame.Surface:
    """Logo de la marca en una Surface transparente de ancho x alto. Nunca falla. Ver el encabezado."""
    ancho, alto = max(1, int(ancho)), max(1, int(alto))
    modo = modo if modo in MODOS else 'color'
    marca = '' if marca is None else str(marca)
    try:
        return _logo(marca, ancho, alto, modo)
    except Exception as e:
        logger.warning(f"No se pudo dibujar el logo de {marca!r}: {e}")
        return pygame.Surface((ancho, alto), pygame.SRCALPHA)
