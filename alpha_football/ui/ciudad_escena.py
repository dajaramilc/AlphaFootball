# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — el panorama de la ciudad deportiva: planos, hora, estación, clima, vida, obras e inauguraciones.

De atrás hacia adelante: cielo, montañas y barrio, la loma del estadio, la avenida con la fila del medio, el paseo con el
campo y la plaza, y el follaje que enmarca. Todo fuga a la puerta del estadio (FUGA): el bulevar, las franjas del césped, las
farolas y el costado de los edificios. Cada plano se corre distinto al mover la cámara (paralaje). Todo lo quieto se pinta una vez;
lo vivo va en función de `t` (segundos): con t = 0 queda congelado.
"""
from __future__ import annotations

import logging
import math
import random

import pygame

from alpha_football.ui import manga as M
from alpha_football.ui.ciudad_dibujo import (AGUA, ALTO, ANCHO, G1, G3, G4, G5, HORAS, K, P, PASTO, PIELES, T, TAMANOS, TIERRA, TINTES,
                                             Pluma, mezcla, sprite)

logger = logging.getLogger(__name__)

PISO = 606                              # debajo va la franja de avisos
ESCALA = (.72, .9, 1.02)                # de cada plano: lo de atrás, más pequeño
CORRE = (.55, .95, 1.4)                 # y cuánto se mueve con la cámara
CORRE_FONDO, CORRE_MARCO = .3, 2.4
FUGA = (490, 110)                       # a donde se juntan las líneas
# Dónde va cada uno: (centro, piso, plano)
SITIOS = {
    'ojeadores': (82, 246, 0), 'analisis': (218, 246, 0), 'estadio': (490, 246, 0), 'tienda': (790, 246, 0),
    'academia': (112, 420, 1), 'residencia': (318, 420, 1), 'clinica': (652, 420, 1), 'gimnasio': (818, 420, 1),
    'entrenamiento': (228, 572, 2), 'plaza': (744, 572, 2),
}
PINTAR = ('ojeadores', 'analisis', 'tienda', 'estadio', 'academia', 'residencia', 'clinica', 'gimnasio', 'entrenamiento', 'plaza')
MARGEN = 24                             # lo que sobra a cada lado de los planos para poder correrlos

HOJAS = {'primavera': (132, 194, 92), 'verano': (74, 156, 88), 'otoño': (228, 142, 62), 'invierno': (150, 182, 160)}
CESPED = {'primavera': (130, 196, 98), 'verano': (112, 182, 92), 'otoño': (164, 180, 92), 'invierno': (158, 190, 156)}
AL_REVES = ('argentina', 'uruguay', 'brasil')       # el sur: su verano es en enero
TROPICO = ('betplay', 'ecuador')
CIELOS = {'amanecer': ((120, 150, 214), (255, 206, 178)), 'dia': ((92, 172, 230), (206, 236, 246)),
          'atardecer': ((92, 78, 156), (255, 168, 104)), 'noche': ((16, 20, 54), (52, 62, 116))}
CONFETI = ((232, 74, 82), (252, 206, 84), (96, 176, 108), (82, 142, 212), (255, 255, 255))


_PIEZAS: dict = {}
MAX_PIEZAS = 1400                       # la gente ocupa muchas (camisa, paso, tamaño), pero son diminutas


def capa(clave: tuple, crear) -> pygame.Surface:
    """Como M.capa, en un cajón aparte: aquí caben muchas y al llenarse solo salen las más viejas (sin tirón)."""
    s = _PIEZAS.get(clave)
    if s is None:
        s = crear()
        if len(_PIEZAS) >= MAX_PIEZAS:
            for vieja in list(_PIEZAS)[:MAX_PIEZAS // 4]:
                _PIEZAS.pop(vieja, None)
        _PIEZAS[clave] = s
    return s


# ════════════════════════════════════════════════════════════ hora, estación y clima

def hora_de(h: int) -> str:
    return 'amanecer' if 5 <= h < 8 else 'dia' if 8 <= h < 17 else 'atardecer' if 17 <= h < 19 else 'noche'


def estacion_de(fecha, liga: str) -> str:
    if liga in TROPICO:
        return 'primavera' if fecha.month in (4, 5, 10, 11) else 'verano'
    mes = (fecha.month + 5) % 12 + 1 if liga in AL_REVES else fecha.month
    return ('invierno', 'primavera', 'verano', 'otoño')[mes % 12 // 3]


def clima_de(fecha, club: str, estacion: str) -> str:
    """'sol', 'nubes', 'lluvia' o 'nieve': el mismo todo el día."""
    r = random.Random(f"cielo|{club}|{fecha.toordinal()}").random()
    if r < (.10 if estacion == 'verano' else .2):
        return 'nieve' if estacion == 'invierno' else 'lluvia'
    return 'nubes' if r < .4 else 'sol'


def _tenir(s: pygame.Surface, hora: str, clima: str) -> pygame.Surface:
    if TINTES[hora]:
        s.fill((*TINTES[hora], 255), special_flags=pygame.BLEND_RGBA_MULT)
    if clima in ('lluvia', 'nieve'):
        s.fill((218, 224, 236, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return s


# ════════════════════════════════════════════════════════════ lo quieto

def _cielo(hora: str, clima: str) -> pygame.Surface:
    def crear():
        alto = 262
        a, b = CIELOS[hora]
        if clima in ('lluvia', 'nieve'):
            gris = mezcla((150, 164, 184), (30, 34, 60), .75 if hora == 'noche' else 0)
            a, b = mezcla(a, gris, .6), mezcla(b, gris, .5)
        tira = pygame.Surface((1, 24))
        for y in range(24):                                              # franjas planas, como en una historieta
            tira.set_at((0, y), mezcla(a, b, (y / 23) ** 1.2))
        s = pygame.transform.scale(tira, (ANCHO, alto))
        azar = random.Random(3)
        if hora == 'noche':
            if clima != 'lluvia':
                for _ in range(120):
                    pygame.draw.circle(s, (240, 240, 255), (azar.randrange(ANCHO), azar.randrange(190)), azar.choice((1, 1, 1, 2)))
            pygame.draw.circle(s, T, (668, 52), 27)
            pygame.draw.circle(s, (255, 244, 204), (668, 52), 24)
            for x, y, r in ((660, 45, 5), (677, 60, 4), (674, 42, 3)):
                pygame.draw.circle(s, (232, 216, 170), (x, y), r)
        elif clima in ('sol', 'nubes'):
            x, y, color = {'amanecer': (150, 150, (255, 226, 150)), 'dia': (694, 50, (255, 224, 96)),
                           'atardecer': (690, 150, (255, 122, 84))}[hora]
            halo = pygame.Surface((240, 240), pygame.SRCALPHA)
            for r, alfa in ((118, 34), (86, 44), (56, 60)):
                pygame.draw.circle(halo, (255, 240, 190, alfa), (120, 120), r)
            s.blit(halo, (x - 120, y - 120))
            pygame.draw.circle(s, T, (x, y), 28)
            pygame.draw.circle(s, color, (x, y), 25)
        return s.convert() if pygame.display.get_surface() else s
    return capa(('ciu_cielo', hora, clima), crear)


def _nube(hora: str, clima: str, k: int) -> pygame.Surface:
    def crear():
        s = pygame.Surface((300, 110), pygame.SRCALPHA)
        bolas = ((84, 62, 28), (136, 46, 36), (194, 56, 30), (240, 66, 20), (50, 70, 18))
        claro = {'dia': (255, 255, 255), 'amanecer': (255, 236, 228), 'atardecer': (255, 206, 176), 'noche': (84, 92, 140)}[hora]
        if clima in ('lluvia', 'nieve'):
            claro = mezcla(claro, (120, 130, 156), .5)
        for x, y, r in bolas:
            pygame.draw.circle(s, T, (x, y), r + 3)
        pygame.draw.rect(s, T, (34, 62, 226, 30), border_radius=15)
        for x, y, r in bolas:
            pygame.draw.circle(s, mezcla(claro, (110, 130, 180), .28), (x, y), r)
            pygame.draw.circle(s, claro, (x - 3, y - 4), int(r * .82))
        pygame.draw.rect(s, mezcla(claro, (110, 130, 180), .28), (37, 65, 220, 24), border_radius=12)
        w = (190, 140, 112)[k % 3]
        return pygame.transform.smoothscale(s, (w, int(w * .37)))
    return capa(('ciu_nube', hora, clima, k), crear)


def _lienzo(alto: int) -> tuple:
    s = pygame.Surface(((ANCHO + 2 * MARGEN) * K, alto * K), pygame.SRCALPHA)
    return s, Pluma(s, (0, 0, 0), (0, 0, 0), None, random.Random(7))


def _cerrar(s, alto: int, hora: str, clima: str) -> pygame.Surface:
    s = pygame.transform.smoothscale(_tenir(s, hora, clima), (ANCHO + 2 * MARGEN, alto))
    return s.convert_alpha() if pygame.display.get_surface() else s


W = ANCHO + 2 * MARGEN
Y_FONDO, Y_LOMA, Y_MEDIO, Y_FRENTE = 96, 200, 282, 456


def _fondo(hora: str, estacion: str, clima: str) -> pygame.Surface:
    """Montañas con nieve, lomas y el barrio de colores."""
    def crear():
        alto = 150
        s, p = _lienzo(alto)
        lejos = [(0, 74), (80, 28), (150, 62), (250, 8), (340, 56), (470, 22), (590, 62), (716, 4), (820, 52), (W, 20), (W, 150), (0, 150)]
        p.poli(lejos, (134, 160, 204), 2, (76, 96, 146))
        for x, y in ((250, 8), (716, 4), (80, 28), (470, 22)):              # la nieve de las puntas
            p.poli([(x, y), (x + 26, y + 17), (x + 12, y + 14), (x + 2, y + 23), (x - 9, y + 13), (x - 24, y + 17)], (244, 248, 255), 0)
        p.poli([(0, 90), (110, 62), (240, 92), (400, 66), (560, 94), (700, 58), (830, 88), (W, 62), (W, 150), (0, 150)],
               mezcla(HOJAS[estacion], (120, 160, 196), .5), 2, mezcla(HOJAS[estacion], (40, 60, 90), .6))
        azar, x = random.Random(11), 0
        colores = ((244, 190, 150), (250, 222, 160), (190, 214, 222), (232, 160, 140), (214, 198, 226), (240, 236, 220))
        if hora in ('noche', 'atardecer'):
            p.brillo = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        while x < W:
            w, h = azar.randint(20, 40), azar.randint(18, 44)
            color = mezcla(azar.choice(colores), (180, 200, 226), .25)
            p.caja(x, 126 - h, w, h + 24, color, 1.4)
            if azar.random() < .5:
                p.poli([(x - 2, 126 - h), (x + w / 2, 114 - h), (x + w + 2, 126 - h)], (196, 110, 92), 1.4)
            for yy in range(130 - h, 118, 11):
                for xx in range(x + 4, x + w - 6, 9):
                    p.caja(xx, yy, 5, 6, (92, 120, 156), 0)
                    if azar.random() < .5:
                        p.luz(xx, yy, 5, 6)
            x += w + azar.randint(0, 5)
        _tenir(s, hora, clima)
        if p.brillo is not None:
            s.blit(p.brillo, (0, 0))
        s = pygame.transform.smoothscale(s, (W, alto))
        return s.convert_alpha() if pygame.display.get_surface() else s
    return capa(('ciu_fondo', hora, estacion, clima), crear)


def _pasto(p: Pluma, y0, y1, color, estacion, clima, azar, matas=70):
    """Césped con manchas de luz, matas, flores o nieve según la época."""
    for _ in range(16):
        x, y = azar.uniform(0, W), azar.uniform(y0 + 8, y1 - 4)
        p.elipse(x, y, azar.uniform(40, 90), azar.uniform(4, 9), mezcla(color, (255, 255, 190), .16), 0)
    for _ in range(matas):
        x, y = azar.uniform(4, W - 4), azar.uniform(y0 + 10, y1 - 3)
        p.trazo([(x - 3, y - 4), (x, y), (x + 1, y - 6), (x + 2, y), (x + 5, y - 3)], 1.1, mezcla(color, (20, 70, 50), .45))
        if estacion == 'primavera' and azar.random() < .5:
            p.elipse(x + 7, y - 3, 2.4, 2.4, azar.choice(((255, 236, 120), (250, 150, 180), P)), .8)
        elif estacion == 'otoño' and azar.random() < .5:
            p.elipse(x + 7, y - 1, 3, 1.8, azar.choice(((226, 120, 52), (240, 180, 70))), 0)
    if estacion == 'invierno':
        for _ in range(22 if clima == 'nieve' else 9):
            x, y = azar.uniform(0, W), azar.uniform(y0 + 10, y1 - 4)
            p.elipse(x, y, azar.uniform(18, 60), azar.uniform(3, 7), (246, 250, 255), 0)


def _camino(p: Pluma, pts):
    p.poli(pts, (238, 214, 170), 2, (150, 118, 86))


def borde(y: float) -> float:
    """El medio ancho del bulevar a la altura `y`: 26 en la puerta del estadio y casi cuatro veces más delante."""
    return 26 * (y - FUGA[1]) / 136


def _en_fuga(x: float, y: float) -> float:
    """Dónde cae a la altura `y` lo que en el borde de abajo está en `x`."""
    return FUGA[0] + (x - FUGA[0]) * (y - FUGA[1]) / (PISO - FUGA[1])


def _franjas(p: Pluma, y0: float, y1: float, origen: int, color: tuple) -> None:
    """El césped cortado a franjas que se juntan en el estadio."""
    claro = mezcla(color, (255, 255, 190), .17)
    for i in range(-16, 17, 2):
        a, b = FUGA[0] + i * 116, FUGA[0] + (i + 1) * 116
        p.poli([(_en_fuga(a, y0) + MARGEN, y0 - origen), (_en_fuga(b, y0) + MARGEN, y0 - origen),
                (_en_fuga(b, y1) + MARGEN, y1 - origen), (_en_fuga(a, y1) + MARGEN, y1 - origen)], claro, 0)


def _bulevar(p: Pluma, y0: float, y1: float, origen: int, uno: tuple) -> None:
    """El tramo del bulevar entre dos alturas: andén, losas cada vez más juntas hacia el fondo y la franja del club."""
    cx = FUGA[0] + MARGEN

    def cinta(k, color, grueso=0.0, tinta=T):
        p.poli([(cx - borde(y0) * k, y0 - origen), (cx + borde(y0) * k, y0 - origen), (cx + borde(y1) * k, y1 - origen),
                (cx - borde(y1) * k, y1 - origen)], color, grueso, tinta)
    cinta(1.1, (206, 186, 156), 2, (112, 88, 70))
    cinta(.98, (244, 224, 186), 0)
    y = float(FUGA[1] + 136)
    while y < y1:
        if y > y0:
            p.linea((cx - borde(y) * .98, y - origen), (cx + borde(y) * .98, y - origen), .7 + (y - 246) / 260, (214, 188, 146))
        y = FUGA[1] + (y - FUGA[1]) * 1.075
    for k in (-.5, .5):
        p.linea((cx + borde(y0) * k, y0 - origen), (cx + borde(y1) * k, y1 - origen), 1, (214, 188, 146))
    cinta(.17, mezcla(uno, (244, 224, 186), .22), 0)


FAROLAS = ((266, 0), (330, 1), (374, 1), (436, 1), (494, 2), (562, 2))     # (altura en la pantalla, plano), a cada lado del bulevar


def _farolas(plano: int) -> list:
    """[(x, y, tamaño)] de las farolas de ese plano, de la más lejana a la más cercana."""
    return [(FUGA[0] + lado * borde(y) * 1.16, y, (y - FUGA[1]) / 380) for y, pl in FAROLAS if pl == plano for lado in (-1, 1)]


def _farola(p: Pluma, x: float, y: float, k: float, uno: tuple) -> None:
    p.elipse(x + 6 * k, y, 9 * k, 2.4 * k, (70, 110, 80), 0)
    p.linea((x, y), (x, y - 62 * k), 5.4 * k)
    p.linea((x, y - 1), (x, y - 62 * k), 2.8 * k, (84, 92, 116))
    p.poli([(x + 2 * k, y - 50 * k), (x + 17 * k, y - 48 * k), (x + 17 * k, y - 26 * k), (x + 9.5 * k, y - 31 * k), (x + 2 * k, y - 26 * k)], uno, 1.8 * k)
    p.elipse(x, y - 67 * k, 7 * k, 7 * k, (255, 240, 184), 2 * k)


def _bruma(hora: str, clima: str) -> pygame.Surface:
    """El aire que aclara lo lejano, entre la loma y la avenida."""
    def crear():
        color = mezcla(CIELOS[hora][1], (255, 255, 255), 0 if hora == 'noche' else .25)
        s = pygame.Surface((1, 170), pygame.SRCALPHA)
        for y in range(170):
            s.set_at((0, y), (*color, round((72 if clima in ('lluvia', 'nieve') else 62) * math.sin(math.pi * min(1, (y + 14) / 170)) ** 1.2)))
        return pygame.transform.scale(s, (ANCHO, 170))
    return capa(('ciu_bruma', hora, clima), crear)


def _marco(hora: str, estacion: str, clima: str) -> pygame.Surface:
    """Lo que queda pegado a la cámara: una rama arriba y las matas de las dos esquinas, casi a contraluz."""
    def crear():
        ancho = ANCHO + 120
        s = pygame.Surface((ancho * 2, (PISO + 20) * 2), pygame.SRCALPHA)
        p = Pluma(s, (0, 0, 0), (0, 0, 0), None, random.Random(4), k=2)
        hoja, azar = mezcla(HOJAS[estacion], (18, 44, 58), .52), random.Random(12)
        luz = mezcla(hoja, HOJAS[estacion], .45)

        def mata(cx, cy, rx, ry, n, r):
            bolas = [(cx + azar.uniform(-1, 1) * rx, cy + azar.uniform(-1, 1) * ry, r * azar.uniform(.7, 1.15)) for _ in range(n)]
            for x, y, q in bolas:
                p.elipse(x, y, q + 2.4, q * .82 + 2.4, T, 0)
            for x, y, q in bolas:
                p.elipse(x, y, q, q * .82, hoja, 0)
            for x, y, q in bolas:
                p.elipse(x - q * .25, y - q * .3, q * .5, q * .32, luz, 0)
        p.trazo([(ancho + 10, 4), (ancho - 90, 20), (ancho - 190, 12)], 9, T)
        p.trazo([(ancho + 10, 4), (ancho - 90, 20), (ancho - 190, 12)], 5, (92, 64, 52))
        mata(ancho - 96, 4, 84, 13, 15, 19)
        mata(ancho - 40, 20, 40, 18, 8, 19)
        mata(34, PISO - 2, 42, 20, 10, 23)
        mata(ancho - 34, PISO - 2, 40, 20, 10, 23)
        _tenir(s, hora, clima)
        return pygame.transform.smoothscale(s, (ancho, PISO + 20))
    return capa(('ciu_marco', hora, estacion, clima), crear)


# ---- el costado de los edificios
PLANOS = ('estadio', 'entrenamiento', 'plaza')           # de frente a la cámara: no llevan costado
HONDO = (.075, .1, .1)


def _pared(img: pygame.Surface, k: str, nivel: int, hacia: int) -> list:
    """[(y, izquierda, derecha, color)] del cuerpo del edificio: sin astas, letreros, árboles ni lo que lleve encima."""
    w, h = img.get_size()
    filas = {}
    for y in range(h):
        x, tramos = 0, []
        while x < w:
            while x < w and img.get_at((x, y))[3] < 150:
                x += 1
            a = x
            while x < w and img.get_at((x, y))[3] >= 150:
                x += 1
            if x > a:
                tramos.append((a, x - 1))
        if tramos:
            filas[y] = max(tramos, key=lambda q: q[1] - q[0])
    if not filas:
        return []
    medio = sorted(d - a for a, d in filas.values())[len(filas) * 3 // 4]
    tope = h * TAPADOS.get((k, nivel), 0)
    salida, previo, centro = [], None, None
    for y in sorted(filas, reverse=True):                 # de abajo arriba, hasta donde el cuerpo deja de ser ancho
        a, d = filas[y]
        if d - a < medio * .5 or y < tope:
            if len(salida) > h * .25:
                break
            continue
        borde_, dentro = (d, -1) if hacia > 0 else (a, 1)
        vivas = [c for c in (img.get_at((max(0, min(w - 1, borde_ + dentro * q)), y))[:3] for q in (5, 8, 11, 15)) if sum(c) > 190]
        if vivas:
            color = min(vivas, key=lambda c: sum(abs(i - j) for i, j in zip(c, previo))) if previo else vivas[0]
            if previo is None or sum(abs(i - j) for i, j in zip(color, previo)) > 90:
                previo = color
        if previo:
            salida.append((y, a, d, previo))
    if not salida:
        return []
    iz, de = (sorted(q[i] for q in salida)[len(salida) // 2] for i in (1, 2))      # la valla, el toldo o la piscina de al lado no son pared
    return [(y, a if a >= iz - 11 else iz, d if d <= de + 11 else de, c) for y, a, d, c in salida]


# lo que va encima y no hace pared, como parte del alto (de arriba abajo)
TAPADOS = {('analisis', 5): .8, ('ojeadores', 5): .3}
SIN_COSTADO = {('ojeadores', 2)}


def _costado(sp: dict, k: str, nivel: int):
    """(dibujo, dx, dy): lo que se ve del edificio hacia el fondo, con el color de su propia pared en sombra. None si no tiene."""
    if 'costado' in sp:
        return sp['costado']
    sp['costado'] = None
    img = sp['img']
    w, h = img.get_size()
    cx, b, plano = SITIOS[k]
    hacia = 1 if cx < FUGA[0] else -1                    # el lado que mira al bulevar
    filas = _pared(img, k, nivel, hacia) if nivel > 1 and (k, nivel) not in SIN_COSTADO else []
    if len(filas) < 12:
        return None
    f, z, m = HONDO[plano], 2, 60
    vx, vy = FUGA[0] - (cx + sp['dx']), FUGA[1] - (b + sp['dy'])     # la fuga vista desde la esquina del dibujo

    def lejos(x, y, q=f):
        return ((m + x + (vx - x) * q) * z, (m + y + (vy - y) * q) * z)
    s = pygame.Surface(((w + 2 * m) * z, (h + 2 * m) * z), pygame.SRCALPHA)
    alto = {y: (a, d, c) for y, a, d, c in filas}
    arriba, abajo = min(alto), max(alto)
    lado = [(alto[y][1] if hacia > 0 else alto[y][0], y) for y in sorted(alto)]
    techo = [(alto[arriba][0], arriba), (alto[arriba][1], arriba)]
    gris = mezcla(alto[arriba][2], (255, 255, 255), .1)
    cuerpo = [(alto[y][0], y) for y in sorted(alto, reverse=True)] + [(alto[y][1], y) for y in sorted(alto)]
    fondo = [lejos(*p) for p in cuerpo]
    pygame.draw.polygon(s, mezcla(gris, (24, 24, 62), .3), fondo)      # lo de atrás, con su línea
    pygame.draw.lines(s, T, True, fondo, 5)
    for i in range(len(lado) - 1):              # el costado, a tiras del color de esa altura
        (xa, ya), (xb, yb) = lado[i], lado[i + 1]
        color = mezcla(alto[ya][2], (24, 24, 62), .4)
        q = [lejos(xa, ya, 0), lejos(xb, yb + .8, 0), lejos(xb, yb + .8), lejos(xa, ya)]
        pygame.draw.polygon(s, color, q)
        if abs(xa - xb) > 1:                             # un alero: cara que mira hacia arriba
            pygame.draw.polygon(s, mezcla(alto[yb][2], (24, 24, 62), .16), q)
    tapa = [lejos(*techo[0], 0), lejos(*techo[1], 0), lejos(*techo[1]), lejos(*techo[0])]
    pygame.draw.polygon(s, mezcla(gris, (24, 24, 62), .14), tapa)
    esquina = techo[1] if hacia > 0 else techo[0]
    for p, g in ((esquina, 4), (techo[0] if hacia > 0 else techo[1], 5), (lado[-1], 5)):
        pygame.draw.line(s, T, lejos(*p, 0), lejos(*p), g)
    for p, q in ((techo[0], techo[1]), (lado[0], lado[-1])):
        pygame.draw.line(s, T, lejos(*p), lejos(*q), 4)
    for q in (.36, .68):                                 # dos juntas en la pared, que también fugan
        pygame.draw.line(s, mezcla(alto[lado[len(lado) // 2][1]][2], (24, 24, 62), .56), lejos(*lado[len(lado) // 8], f * q), lejos(*lado[-1], f * q), 2)
    s = pygame.transform.smoothscale(s, (w + 2 * m, h + 2 * m))
    sp['costado'] = (s.convert_alpha() if pygame.display.get_surface() else s, -m, -m)
    return sp['costado']


def _x_abajo(x: float, y: float) -> float:
    """Lo contrario de _en_fuga: por dónde sale abajo la línea que pasa por (x, y)."""
    return FUGA[0] + (x - FUGA[0]) * (PISO - FUGA[1]) / (y - FUGA[1])


def _suelo(plano: int, hora: str, estacion: str, clima: str, uno: tuple = (200, 40, 60)) -> pygame.Surface:
    def crear():
        verde, azar = CESPED[estacion], random.Random(20 + plano)
        m = MARGEN
        if plano == 0:                                                    # la loma del estadio
            alto = 90
            s, p = _lienzo(alto)
            p.hoja = HOJAS[estacion]
            y = lambda v: v - Y_LOMA
            verde = mezcla(verde, (190, 220, 210), .22)
            cima = [(0, y(224)), (140, y(215)), (330, y(221)), (520, y(212)), (720, y(220)), (W, y(213))]
            p.poli(cima + [(W, alto), (0, alto)], verde, 0)
            _franjas(p, 232, Y_LOMA + alto, Y_LOMA, verde)
            p.trazo(cima, 2.4)
            _pasto(p, y(222), alto, verde, estacion, clima, azar, 40)
            for k in ('ojeadores', 'analisis', 'tienda'):                 # las puertas dan a un andén que baja al bulevar
                x, b, _pl = SITIOS[k]
                _camino(p, [(x + m - 13, y(b - 2)), (x + m + 13, y(b - 2)), (_en_fuga(_x_abajo(x + 16, b), 284) + m, alto), (_en_fuga(_x_abajo(x - 16, b), 284) + m, alto)])
            _bulevar(p, 243, Y_LOMA + alto, Y_LOMA, uno)
            for x, k in ((152, .6), (290, .68), (690, .64), (866, .68), (905, .56)):
                p.arbol(x + m, y(238), k)
            p.elipse(636 + m, y(269), 40, 8, mezcla(verde, (90, 90, 60), .3), 0)       # la laguna de los patos
            p.elipse(636 + m, y(268.5), 36, 6.6, AGUA, 1.6)
            p.elipse(628 + m, y(267), 15, 1.8, (170, 220, 236), 0)
            for x in (626, 648):
                p.elipse(x + m, y(267), 3.6, 2.4, P, 1.1)
                p.elipse(x + m + 3, y(264), 1.9, 1.9, P, .9)
            for x, yy, k in _farolas(0):
                _farola(p, x + m, y(yy), k, uno)
        elif plano == 1:                                                  # la avenida y la fila del medio
            alto = 178
            s, p = _lienzo(alto)
            p.hoja = HOJAS[estacion]
            y = lambda v: v - Y_MEDIO
            p.caja(-4, y(282), W + 8, alto, verde, 0)
            p.caja(-4, y(282), W + 8, 5, (232, 220, 200), 0)
            p.caja(-4, y(286), W + 8, 25, (108, 112, 130), 2)
            for x in range(6, W, 44):
                p.caja(x, y(297), 22, 2.6, (255, 226, 130), 0)
            for i in range(-3, 4):                                        # la cebra frente al estadio, en fuga
                a, b = FUGA[0] + m + i * 11.5, FUGA[0] + m + i * 13
                p.poli([(a - 3, y(288)), (a + 3, y(288)), (b + 3.6, y(309)), (b - 3.6, y(309))], P, 0)
            p.caja(-4, y(311), W + 8, 7, (232, 220, 200), 1.6)
            _franjas(p, 318, Y_MEDIO + alto, Y_MEDIO, verde)
            _pasto(p, y(318), alto, verde, estacion, clima, azar, 60)
            for k in ('academia', 'residencia', 'clinica', 'gimnasio'):
                x, b, _pl = SITIOS[k]
                x0, x1 = _x_abajo(x - 20, b), _x_abajo(x + 20, b)
                _camino(p, [(x + m - 20, y(b - 3)), (x + m + 20, y(b - 3)), (_en_fuga(x1, 460) + m, alto), (_en_fuga(x0, 460) + m, alto)])
            _bulevar(p, 318, Y_MEDIO + alto, Y_MEDIO, uno)
            for x, by, k in ((22, 344, .66), (214, 346, .7), (236, 366, .82), (572, 352, .7), (734, 350, .7), (900, 366, .8)):
                p.arbol(x + m, y(by), k)
            for by in (350, 404):                                         # y dos filas de árboles que se van al fondo
                for lado in (-1, 1):
                    p.arbol(FUGA[0] + lado * (borde(by) + 27 * (by - 110) / 300) + m, y(by), (by - 110) / 330)
            for x, yy, k in _farolas(1):
                _farola(p, x + m, y(yy), k, uno)
        else:                                                             # el paseo, el campo y la plaza
            alto = ALTO - Y_FRENTE
            s, p = _lienzo(alto)
            p.hoja = HOJAS[estacion]
            y = lambda v: v - Y_FRENTE
            verde = mezcla(verde, (40, 120, 60), .12)
            p.caja(-4, y(456), W + 8, alto, verde, 0)
            p.caja(-4, y(459), W + 8, 19, (240, 218, 178), 2, )
            for x in range(0, W, 30):
                p.linea((x, y(460)), (x - 6, y(477)), 1.1, (206, 176, 130))
            _franjas(p, 479, PISO + 10, Y_FRENTE, verde)
            _pasto(p, y(480), y(PISO + 8), verde, estacion, clima, azar, 80)
            _camino(p, [(560 + m, y(548)), (612 + m, y(548)), (612 + m, y(568)), (566 + m, y(568))])
            _camino(p, [(376 + m, y(548)), (420 + m, y(548)), (414 + m, y(568)), (376 + m, y(568))])
            _bulevar(p, 478, PISO + 10, Y_FRENTE, uno)
            for x, by, k in ((36, 512, 1.2), (900, 508, 1.15), (606, 508, .95), (384, 506, .95)):
                p.arbol(x + m, y(by), k)
            for x, yy, k in _farolas(2):
                _farola(p, x + m, y(yy), k, uno)
            for x in range(-10, W + 20, 26):                              # el seto del primer plano
                if not 380 < x - m < 600:
                    p.elipse(x, y(PISO + 6), 18, 13, T, 0)
            for x in range(-10, W + 20, 26):
                if not 380 < x - m < 600:
                    p.elipse(x, y(PISO + 7), 16, 11, mezcla(HOJAS[estacion], (20, 60, 60), .35), 0)
                    p.elipse(x - 4, y(PISO + 3), 6, 3, mezcla(HOJAS[estacion], (255, 255, 200), .2), 0)
        return _cerrar(s, alto, hora, clima)
    return capa(('ciu_suelo', plano, hora, estacion, clima, uno), crear)


def _adorno(cual: str, uno: tuple, dos: tuple, hora: str) -> pygame.Surface:
    """Lo que dejaron los sucesos: el mural, la huerta y la estatua (el perro anda suelto)."""
    def crear():
        s = pygame.Surface((90 * K, 80 * K), pygame.SRCALPHA)
        p = Pluma(s, uno, dos, None, random.Random(5))
        if cual == 'mural':
            p.caja(6, 22, 78, 50, G1, 2.4)
            p.poli([(34, 66), (45, 40), (56, 66)], uno, 2)
            p.elipse(45, 36, 8, 9, PIELES[1], 2)
            p.poli([(37, 29), (39, 20), (43, 26), (45, 18), (48, 26), (52, 20), (53, 29)], (252, 206, 84), 1.6)
            for s_ in (-1, 1):
                p.poli([(45 + s_ * 8, 50), (45 + s_ * 34, 32), (45 + s_ * 30, 46), (45 + s_ * 34, 56), (45 + s_ * 12, 62)], P, 1.8)
        elif cual == 'huerta':
            for i in range(3):
                p.poli([(8 + i * 4, 72 - i * 14), (82 - i * 4, 72 - i * 14), (80 - i * 4, 64 - i * 14), (10 + i * 4, 64 - i * 14)], (142, 98, 68), 1.6)
                for x in range(16 + i * 4, 76 - i * 4, 11):
                    p.elipse(x, 62 - i * 14, 4.5, 5, PASTO, 1.2)
                    p.elipse(x + 1, 61 - i * 14, 2, 2, (232, 74, 82), 0)
            p.elipse(60, 62, 15, 11, (244, 134, 48), 2.4)
            p.trazo([(60, 52), (58, 62), (60, 72)], 1.4, (190, 90, 30))
            p.linea((60, 52), (64, 45), 3, (84, 130, 70))
        else:
            p.caja(24, 52, 42, 22, G1, 2.2)
            bronce = (196, 148, 74)
            p.poli([(34, 52), (32, 26), (42, 20), (56, 26), (58, 52)], bronce, 2.4)
            p.poli([(40, 22), (42, 6), (48, 2), (52, 8), (64, 14), (62, 20), (52, 20), (52, 26)], bronce, 2.4)      # cara de caballo
            p.elipse(49, 10, 1.6, 1.6, T, 0)
        _tenir(s, hora, 'sol')
        return pygame.transform.smoothscale(s, (90, 80))
    return capa(('ciu_adorno', cual, uno, dos, hora), crear)


ADORNOS = {'mural': (62, 536), 'huerta': (46, PISO - 4), 'estatua': (490, 548)}


# ════════════════════════════════════════════════════════════ gente y cosas que se mueven

def persona(camisa: tuple, n: int, fase: int, alto: int, hora: str = 'dia', casco: bool = False) -> pygame.Surface:
    """Una personita de `alto` píxeles; `fase` 0-5 es el paso (0 = parada) y 6, con los brazos arriba."""
    def crear():
        k = 4 * alto / 30
        s = pygame.Surface((int(22 * k), int(32 * k)), pygame.SRCALPHA)

        def lin(a, b, w, c=T):
            pygame.draw.line(s, c, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), max(1, round(w * k)))
            for q in (a, b):
                pygame.draw.circle(s, c, (q[0] * k, q[1] * k), w * k / 2)
        piel, abre = PIELES[n % 4], math.sin(fase * math.pi / 3) * 5 if fase < 6 else 2
        pantalon = ((54, 62, 96), (96, 72, 60), (70, 74, 82))[n % 3]
        for d in (-abre, abre):
            lin((11, 20), (11 + d, 30), 4.6)
        for d in (-abre, abre):
            lin((11, 20), (11 + d, 29), 2.6, pantalon)
        manos = ((4, 6), (18, 6)) if fase == 6 else ((11 - abre * .9 - 3, 19), (11 + abre * .9 + 3, 19))
        for mano in manos:
            lin((11, 13), mano, 4)
            lin((11, 13), mano, 2, piel)
        pygame.draw.rect(s, T, (6 * k, 10 * k, 10 * k, 12.5 * k), border_radius=int(3 * k))
        pygame.draw.rect(s, camisa, (7.3 * k, 11.3 * k, 7.4 * k, 9.8 * k), border_radius=int(2 * k))
        pygame.draw.circle(s, T, (11 * k, 6 * k), 5.3 * k)
        pygame.draw.circle(s, piel, (11 * k, 6 * k), 4 * k)
        pelo = (250, 200, 60) if casco else ((52, 34, 28), (30, 28, 34), (150, 92, 50), (206, 170, 96))[n * 7 % 4]
        pygame.draw.circle(s, pelo, (11 * k, 5.2 * k), 4.3 * k, draw_top_left=True, draw_top_right=True)
        if casco:
            lin((5.5, 5.6), (16.5, 5.6), 1.6, pelo)
        _tenir(s, hora, 'sol')
        return pygame.transform.smoothscale(s, (int(22 * alto / 30), int(32 * alto / 30)))
    return capa(('ciu_persona', camisa, n % 12, fase, alto, hora, casco), crear)


def _poner(screen, img, x, y) -> None:
    screen.blit(img, (round(x - img.get_width() / 2), round(y - img.get_height())))


def _paso(t: float, n: int, vel: float = 8.0) -> int:
    return int(t * vel + n) % 6 if t else 1


def _bus(uno: tuple, dos: tuple, hora: str, cual: int) -> pygame.Surface:
    def crear():
        w, h = (76, 32) if cual == 0 else (44, 24)
        s = pygame.Surface((w * 4, h * 4), pygame.SRCALPHA)
        p = Pluma(s, uno, dos, None, random.Random(1), k=4)
        noche = hora == 'noche'
        vidrio = (255, 226, 140) if noche else (170, 218, 238)
        if cual == 0:
            p.poli([(3, 26), (3, 6), (6, 3), (68, 3), (73, 12), (73, 26)], uno, 2)
            p.caja(3, 17, 70, 4, dos, 0)
            for i in range(5):
                p.caja(7 + i * 11, 6, 9, 8, vidrio, 1.4)
            p.poli([(62, 6), (67, 6), (71, 14), (62, 14)], vidrio, 1.4)
            ruedas = (16, 58)
        else:
            c = ((232, 92, 74), (250, 200, 80), (96, 176, 148))[cual % 3]
            p.poli([(2, 20), (3, 12), (10, 11), (15, 4), (29, 4), (35, 11), (41, 13), (42, 20)], c, 2)
            p.poli([(13, 11), (17, 6), (21, 6), (21, 11)], vidrio, 1.2)
            p.poli([(23, 11), (23, 6), (28, 6), (32, 11)], vidrio, 1.2)
            ruedas = (11, 33)
        for x in ruedas:
            p.elipse(x, h - 6, 5, 5, T, 0)
            p.elipse(x, h - 6, 2, 2, G3, 0)
        _tenir(s, hora, 'sol')
        if noche:
            p.elipse(w - 3, h - 13, 2.4, 2.4, (255, 244, 190), 0)
        return pygame.transform.smoothscale(s, (w, h))
    return capa(('ciu_bus', uno, dos, hora, cual), crear)


def _bola(radio: int, color: tuple, alfa: int) -> pygame.Surface:
    def crear():
        s = pygame.Surface((radio * 2 + 2, radio * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*color, alfa), (radio + 1, radio + 1), radio)
        return s
    return capa(('ciu_bola', radio, color, alfa), crear)


def _humo(screen, x, y, t, i, color=(250, 250, 250), sube=34, crece=7) -> None:
    for k in range(4):
        f = (t * .32 + k / 4 + i * .13) % 1
        b = _bola(int(3 + f * crece), color, int(18 * (1 - f)) * 10)
        screen.blit(b, (x + math.sin(f * 5 + i) * 5 + f * 9 - b.get_width() / 2, y - f * sube - b.get_height() / 2))


def _perro(screen, x, y, t, hacia: int, k: float = 1.0) -> None:
    c = (206, 140, 78)
    corre = math.sin(t * 16) * 4 * k if t else 2
    for dx, s in ((-6, 1), (6, -1)):
        pygame.draw.line(screen, T, (x + dx * k, y - 7 * k), (x + dx * k + corre * s, y), 3)
    r = pygame.Rect(0, 0, round(20 * k), round(9 * k))
    r.midbottom = (round(x), round(y - 5 * k))
    pygame.draw.ellipse(screen, T, r.inflate(4, 4))
    pygame.draw.ellipse(screen, c, r)
    cx, cy = round(x + hacia * 11 * k), round(y - 14 * k)
    pygame.draw.circle(screen, T, (cx, cy), round(6.5 * k))
    pygame.draw.circle(screen, c, (cx, cy), round(4.6 * k))
    pygame.draw.circle(screen, T, (cx + round(hacia * 5 * k), cy), 2)
    pygame.draw.line(screen, T, (x - hacia * 10 * k, y - 11 * k), (x - hacia * 16 * k, y - (17 + math.sin(t * 20) * 4) * k), 3)


BASES = ((-.62, .5), (-.2, .22), (-.24, .8), (.62, .5), (.2, .78), (.26, .2))      # 3 contra 3 en el campo (u, v)


def _juego(screen, x, y, abajo, arriba, alto, n, t, i, uno, hora) -> None:
    """Un partidito de entrenamiento de verdad: corren al balón, se la pasan y rematan; el arco cambia cada jugada."""
    ciclo, pases = 8.4, 6
    vuelta, f = divmod(t + i * 2.3, ciclo)
    azar = random.Random(int(vuelta) * 31 + i)
    lado = 1 if int(vuelta) % 2 else -1                                   # hacia dónde ataca
    bando = [k for k in range(n) if (k < n // 2) == (lado > 0)]
    base = BASES if n == 6 else (BASES[0], BASES[2], BASES[3], BASES[5])
    cadena = [bando[0]]
    while len(cadena) < pases:
        cadena.append(azar.choice([k for k in bando if k != cadena[-1]]))

    def lugar(k, cuando):                                                 # el equipo avanza con la jugada
        u, v = base[k]
        av = min(1.0, cuando / ciclo * 1.25)
        return (max(-.86, min(.86, u + lado * (av * .75 - .25) + .06 * math.sin(cuando * 1.7 + k * 2))),
                max(.1, min(.92, v + .09 * math.sin(cuando * 1.1 + k * 1.9))))
    tramo = ciclo * .86 / pases
    j = min(pases - 1, int(f / tramo))
    q = min(1.0, (f - j * tramo) / tramo)
    a = lugar(cadena[j], f)
    if j < pases - 1:
        b = lugar(cadena[j + 1], f)
        vuelo = max(0.0, (q - .45) / .55)                                 # la conduce y la suelta
    else:
        b, vuelo = (lado * .97, .5), min(1.0, max(0.0, (q - .3) / .35))
    g = vuelo * vuelo * (3 - 2 * vuelo)
    bola = (a[0] + (b[0] - a[0]) * g + (0 if vuelo else lado * .05), a[1] + (b[1] - a[1]) * g + (0 if vuelo else .05))
    gol = f > ciclo * .86 or (j == pases - 1 and q > .7)

    def punto(u, v):                                                      # v = 0 cerca, 1 al fondo
        an = abajo + (arriba - abajo) * v
        return x + an * u, y - 4 - (alto - 10) * v
    cosas = []
    for k in range(n):
        u, v = lugar(k, f)
        if k not in bando:                                                # el que defiende sale al balón
            u, v = u + (bola[0] - u) * .38, v + (bola[1] - v) * .38
        cosas.append((v, k, u))
    for v, k, u in sorted(cosas, reverse=True):
        px, py = punto(u, v)
        alto_p = 25 if v < .35 else 23 if v < .7 else 21
        feliz = gol and k in bando
        salto = abs(math.sin(t * 9 + k)) * 6 if feliz and t else 0
        peto = uno if k < n // 2 else (252, 150, 60)
        _poner(screen, persona(peto, k * 5 + i, 6 if feliz else _paso(t, k, 11), alto_p, hora), px, py - salto + 1)
    bx, by = punto(*bola)
    arco = math.sin(math.pi * vuelo) * (13 if j == pases - 1 else 8)
    screen.blit(_bola(4, (20, 40, 30), 90), (bx - 5, by - 3))
    pygame.draw.circle(screen, T, (round(bx), round(by - 4 - arco)), 5)
    pygame.draw.circle(screen, P, (round(bx), round(by - 4 - arco)), 3)


def _vivos(screen, x0, y0, sp: dict, t: float, uno, dos, hora: str) -> None:
    """Banderas, humo, focos, partiditos… de un edificio parado en (x0, y0)."""
    e = sp['escala']
    for i, v in enumerate(sp['vivos']):
        que, x, y = v[0], x0 + v[1], y0 + v[2]
        if que == 'bandera':
            onda = math.sin(t * 5 + i) * 3 * e
            w, h = 26 * e, 14 * e
            pts = [(x, y), (x + w / 2, y + onda * .6), (x + w, y - onda * .6 + 1), (x + w, y + h - onda * .6), (x + w / 2, y + h + onda * .6), (x, y + h)]
            pygame.draw.polygon(screen, uno, pts)
            pygame.draw.line(screen, dos, (x, y + h / 2), (x + w, y + h / 2 - onda * .5), max(3, round(5 * e)))
            pygame.draw.polygon(screen, T, pts, 2)
        elif que == 'juego':
            _juego(screen, x, y, v[3] * e, v[4] * e, v[5] * e, v[6], t, i, uno, hora)
        elif que == 'balon':
            bx = x + math.sin(t * 1.3 + i) * v[3] * e
            sube = abs(math.sin(t * 3.4 + i * 1.7)) * v[4] * e
            pygame.draw.circle(screen, T, (round(bx), round(y - sube)), 5)
            pygame.draw.circle(screen, P, (round(bx), round(y - sube)), 3)
        elif que == 'foco' and hora == 'noche':
            w = v[3] * e
            haz = capa(('ciu_haz', round(w)), lambda: _haz(w))
            screen.blit(haz, (x - haz.get_width() / 2, y - 4))
            for k in range(int(v[3] // 8)):
                pygame.draw.circle(screen, (255, 250, 220), (round(x + (-v[3] / 2 + 4 + k * 8) * e), round(y - 2)), 3)
        elif que in ('baliza', 'sirena'):
            if t and int(t * (2 if que == 'baliza' else 4) + i) % 2 == 0:
                pygame.draw.circle(screen, (255, 72, 72), (round(x), round(y)), 4)
            pygame.draw.circle(screen, T, (round(x), round(y)), 4, 1)
        elif que == 'rotor':
            a = (40 * abs(math.cos(t * 14)) + 6) * e
            pygame.draw.line(screen, T, (x - a, y), (x + a, y), 3)
        elif que == 'radar':
            a = t * 1.6
            pygame.draw.ellipse(screen, T, (x - 27 * e, y - 9 * e, 54 * e, 18 * e), 1)
            pygame.draw.circle(screen, (255, 120, 90), (round(x + 27 * e * math.cos(a)), round(y + 9 * e * math.sin(a))), 4)
        elif que in ('humo', 'vapor'):
            _humo(screen, x, y, t, i)
        elif que == 'dron':
            x, y = x + math.sin(t * .9) * 30 * e, y + math.sin(t * 2.2) * 4
            pygame.draw.rect(screen, T, (x - 6, y - 3, 12, 6))
            for s in (-1, 1):
                pygame.draw.line(screen, T, (x, y), (x + s * 12, y - 5), 2)
                a = 6 * abs(math.cos(t * 18 + s))
                pygame.draw.line(screen, (90, 100, 130), (x + s * 12 - a, y - 6), (x + s * 12 + a, y - 6), 2)
        elif que == 'pantalla':
            if 26 * e >= 14:
                img = M.imagen_texto(("¡VAMOS!", "¡GOL!", "AGUANTE", "¡DALE!")[int(t / 2) % 4], round(26 * e), 'titulo', (255, 226, 120))
                screen.blit(img, img.get_rect(center=(x, y)))
        elif que == 'chispa':
            if t and int(t * 3 + i * 1.7) % 3 == 0:
                pygame.draw.circle(screen, (190, 255, 250), (round(x), round(y)), round(7 * e), 2)
        elif que == 'fuente':
            for k in range(14):
                f = (t * .9 + k / 14) % 1
                a = (k % 7 - 3) * 6 * e
                pygame.draw.circle(screen, (214, 242, 252), (round(x + a * f * 1.5), round(y - math.sin(f * math.pi) * 26 * e + f * 24 * e)), 2)
        elif que == 'banda':
            for k in range(3):
                salto = abs(math.sin(t * 6 + k * 1.3)) * 4 if t else 0
                _poner(screen, persona((uno, (252, 206, 84), dos)[k], k * 3 + 1, 6 if k == 1 else 0, 24, hora), x + (k - 1) * 26 * e, y - salto + 2)
        elif que in ('zzz', 'notas'):
            for k in range(3):
                f = (t * .35 + k / 3) % 1
                xx, yy = x + f * 18 + math.sin(f * 7) * 4, y - f * 28
                if que == 'zzz':
                    a = 3 + f * 4
                    pygame.draw.lines(screen, T, False, [(xx, yy), (xx + a, yy), (xx, yy + a), (xx + a, yy + a)], 2)
                else:
                    pygame.draw.line(screen, T, (xx + 3, yy), (xx + 3, yy - 10), 2)
                    pygame.draw.line(screen, T, (xx + 3, yy - 10), (xx + 8, yy - 8), 2)
                    pygame.draw.circle(screen, T, (round(xx + 1), round(yy)), 3)


def _haz(w) -> pygame.Surface:
    s = pygame.Surface((int(w) + 90, 110), pygame.SRCALPHA)
    cx = s.get_width() / 2
    for k, alfa in ((1.0, 18), (.65, 24), (.35, 30)):
        capa = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(capa, (255, 246, 206, alfa), [(cx - w / 2 * k, 0), (cx + w / 2 * k, 0),
                                                          (cx + (w / 2 + 40) * k, 110), (cx - (w / 2 + 40) * k, 110)])
        s.blit(capa, (0, 0))
    return s


def _pajaros(screen, ox, oy, t) -> None:
    x = (t * 26) % (ANCHO + 420) - 160 if t else 330
    y = 92 + math.sin(t * .5) * 14
    for i in range(5):
        a, b = x - abs(i - 2) * 17, y + (i - 2) * 9
        ala = math.sin(t * 9 + i) * 4
        pygame.draw.lines(screen, T, False, [(ox + a - 7, oy + b - ala), (ox + a, oy + b), (ox + a + 7, oy + b - ala)], 2)


def _llega(screen, x, y, mw, t, i, plano, camisas, hora) -> None:
    """Uno que llega caminando y entra por la puerta, y otro que sale."""
    alto = (18, 22, 25)[plano]
    for quien in range(2):
        ciclo = 9.0 + i % 3
        f = ((t + i * 1.7 + quien * ciclo / 2) % ciclo) / ciclo
        if f > .7:
            continue
        q = f / .7
        s = 1 if (i + quien) % 2 else -1
        d = (1 - q) if quien == 0 else q                                 # 1 = lejos de la puerta
        img = persona(camisas[(i + quien * 2) % len(camisas)], i * 3 + quien, _paso(t, i + quien), alto, hora)
        if d < .16:                                                       # cruzando la puerta se pierde de a poco
            img = pygame.transform.smoothscale(img, (max(1, int(img.get_width() * (.5 + d * 3.1))), max(1, int(img.get_height() * (.7 + d * 1.8)))))
            img.set_alpha(int(255 * d / .16))
        _poner(screen, img, x + s * (mw + 12) * d, y + 1)


def _clima(screen, r: pygame.Rect, clima: str, t: float) -> None:
    if clima == 'lluvia':
        for i in range(70):
            x = (i * 137 + t * 160) % (r.w + 40) - 20
            y = (i * 71 + t * (620 + i % 5 * 40)) % r.h
            pygame.draw.line(screen, (214, 230, 250), (r.x + x, r.y + y), (r.x + x + 4, r.y + y + 13), 1 + i % 2)
    elif clima == 'nieve':
        for i in range(80):
            x = (i * 113 + math.sin(t * .8 + i) * 16 + t * 14) % r.w
            y = (i * 59 + t * (40 + i % 4 * 12)) % r.h
            pygame.draw.circle(screen, P, (round(r.x + x), round(r.y + y)), 2 + i % 2)


# ════════════════════════════════════════════════════════════ la obra

def _crudo(sp: dict) -> pygame.Surface:
    """El edificio nuevo en cemento, antes de la pintura."""
    if 'crudo' not in sp:
        s = pygame.transform.grayscale(sp['img'])
        s.fill((236, 218, 192, 255), special_flags=pygame.BLEND_RGBA_MULT)
        sp['crudo'] = s
    return sp['crudo']


def _obra(screen, x, y, k: str, plano: int, nuevo: dict, falta: int, fraccion: float, t: float, hora: str) -> None:
    """Encima del viejo va subiendo el nuevo según el porcentaje, con andamios, grúa, obreros y polvo."""
    e = ESCALA[plano]
    mw, alto = TAMANOS[k][0] * e, nuevo['img'].get_height()
    fraccion = max(0.0, min(1.0, fraccion))
    sube = int(alto * (.12 + .8 * fraccion))
    crudo = _crudo(nuevo)
    tapa = crudo.get_height() - sube
    screen.blit(crudo, (round(x + nuevo['dx']), round(y + nuevo['dy'] + tapa)), (0, tapa, crudo.get_width(), sube))
    if fraccion > .6:                                                     # ya van pintando desde abajo
        pinta = int(sube * (fraccion - .6) / .4)
        base = crudo.get_height() - pinta
        screen.blit(nuevo['img'], (round(x + nuevo['dx']), round(y + nuevo['dy'] + base)), (0, base, crudo.get_width(), pinta))
    mw = min(mw, 150)
    arriba = y - sube - 6
    madera, acero = (206, 150, 90), (252, 190, 60)
    for i in range(int(2 * mw * .62 // 30) + 1):                          # andamios hasta donde va la obra
        ax = x - mw * .92 + i * 30
        pygame.draw.line(screen, T, (ax, y), (ax, arriba), 4)
        pygame.draw.line(screen, (150, 160, 176), (ax, y), (ax, arriba), 2)
    ancho = int(2 * mw * .62 // 30) * 30
    ay = y - 24
    while ay > arriba:
        pygame.draw.line(screen, T, (x - mw * .92 - 4, ay), (x - mw * .92 + ancho + 4, ay), 6)
        pygame.draw.line(screen, madera, (x - mw * .92 - 3, ay), (x - mw * .92 + ancho + 3, ay), 3)
        ay -= 24
    gx, top = x + mw * .86, y - min(alto + 34, 214 if plano == 0 else 190)     # la grúa
    pygame.draw.line(screen, T, (gx, y), (gx, top - 16), 9)
    pygame.draw.line(screen, acero, (gx, y), (gx, top - 16), 5)
    yy = y
    while yy > top:
        pygame.draw.line(screen, T, (gx - 3, yy), (gx + 3, yy - 9), 1)
        yy -= 9
    largo = mw * 1.3
    pygame.draw.line(screen, T, (gx + 24, top), (gx - largo, top), 9)
    pygame.draw.line(screen, acero, (gx + 23, top), (gx - largo + 1, top), 5)
    pygame.draw.line(screen, T, (gx, top - 16), (gx - largo * .8, top), 2)
    pygame.draw.line(screen, T, (gx, top - 16), (gx + 22, top), 2)
    pygame.draw.rect(screen, T, (gx + 13, top + 2, 15, 14))
    pygame.draw.rect(screen, (150, 160, 176), (gx + 15, top + 4, 11, 10))
    pygame.draw.rect(screen, T, (gx - 9, top + 2, 18, 15))
    pygame.draw.rect(screen, (170, 218, 238), (gx - 6, top + 5, 12, 9))
    carro = gx - largo * (.5 + .32 * math.sin(t * .5))
    gancho = (carro + math.sin(t * 1.7) * 5, top + 34 + 12 * math.sin(t * .8))
    pygame.draw.line(screen, T, (carro, top), gancho, 2)
    carga = pygame.Rect(0, 0, 30, 11)
    carga.midtop = (round(gancho[0]), round(gancho[1]) + 6)
    pygame.draw.line(screen, T, gancho, carga.topleft, 1)
    pygame.draw.line(screen, T, gancho, carga.topright, 1)
    pygame.draw.rect(screen, (214, 110, 78), carga)
    pygame.draw.rect(screen, T, carga, 2)
    for i, dx in enumerate((-.62, .05, .5)):                              # los obreros: dos martillan y uno mira
        px, py = x + mw * dx, y + 1 if i else y - 24
        golpe = int(t * 4 + i) % 2 == 0 and i < 2 and t
        _poner(screen, persona((250, 140, 50), i * 5 + 2, 6 if golpe else 0, (19, 22, 25)[plano], hora, True), px, py)
        if golpe:
            pygame.draw.line(screen, (255, 244, 180), (px + 12, py - 6), (px + 17, py - 10), 2)
            pygame.draw.line(screen, (255, 244, 180), (px + 13, py - 3), (px + 19, py - 3), 2)
    _humo(screen, x - mw * .3, y - 4, t, 1, (222, 200, 168), 22, 10)
    _humo(screen, x + mw * .45, y - 4, t, 4, (222, 200, 168), 18, 9)
    cinta = pygame.Rect(round(x - mw), round(y - 9), round(mw * 1.7), 8)
    pygame.draw.rect(screen, (255, 214, 60), cinta)
    for cx in range(cinta.x, cinta.right - 10, 16):
        pygame.draw.polygon(screen, T, [(cx + 5, cinta.y), (cx + 12, cinta.y), (cx + 7, cinta.bottom - 1), (cx, cinta.bottom - 1)])
    pygame.draw.rect(screen, T, cinta, 1)
    r = pygame.Rect(0, 0, 104, 36)                                        # el letrero con lo que falta
    r.center = (round(x - mw * .28), round(max(top + 74, y - sube * .62)))
    r.bottom = min(r.bottom, round(y) - 4)                                # el nombre del edificio va justo debajo
    pygame.draw.rect(screen, (255, 214, 60), r, border_radius=3)
    pygame.draw.rect(screen, T, r, 3, border_radius=3)
    M.texto(screen, f"{round(fraccion * 100)}% · {falta} d", (r.centerx, r.y + 13), 16, 'negrita', T, 'center', r.w - 8, 14)
    M.barra(screen, (r.x + 8, r.bottom - 13, r.w - 16, 7), fraccion, 1.0, (232, 74, 82), P)


# ════════════════════════════════════════════════════════════ el panorama

def corrimiento(cam: float, plano: int) -> int:
    return round(cam * CORRE[plano])


def panorama(screen, r: pygame.Rect, datos: dict, t: float, cam: float) -> None:
    """`datos`: equipo, uno, dos, niveles, ramas, obras, adornos, hora, estacion, clima, sel."""
    hora, est, clima = datos['hora'], datos['estacion'], datos['clima']
    uno, dos, eq = datos['uno'], datos['dos'], datos['equipo']
    hoja, (ox, oy) = HOJAS[est], r.topleft
    screen.blit(_cielo(hora, clima), (ox, oy))
    for i, (y, vel) in enumerate(((16, 7.0), (74, 4.0), (46, 5.5)) + (((30, 9.0), (8, 6.0)) if clima != 'sol' else ())):
        x = (i * 270 + 60 + t * vel) % (ANCHO + 260) - 200
        screen.blit(_nube(hora, clima, i), (ox + x, oy + y))
    if hora != 'noche' and clima != 'lluvia':
        _pajaros(screen, ox, oy, t)
    screen.blit(_fondo(hora, est, clima), (ox - MARGEN + round(cam * CORRE_FONDO), oy + Y_FONDO))
    camisas = (uno, dos, (232, 92, 74), uno, (250, 200, 80), (84, 130, 190), (96, 176, 148))
    obras = {o['k']: o for o in datos['obras']}
    n = 0
    for plano, y_suelo in enumerate((Y_LOMA, Y_MEDIO, Y_FRENTE)):
        dx = ox + corrimiento(cam, plano)
        if plano == 1:
            screen.blit(_bruma(hora, clima), (ox, oy + 116))
        screen.blit(_suelo(plano, hora, est, clima, uno), (dx - MARGEN, oy + y_suelo))
        _paseantes(screen, dx, oy, plano, t, camisas, hora)
        if hora == 'noche':
            for x, y, k in _farolas(plano):
                for radio, alfa in ((34, 26), (20, 44), (10, 110)):
                    b = _bola(max(2, round(radio * k)), (255, 236, 170), alfa)
                    screen.blit(b, (dx + x - b.get_width() / 2, oy + y - 67 * k - b.get_height() / 2))
        if plano == 1:                                                    # la avenida pasa detrás de esta fila
            for cual, vel, y in ((1, -52, 299), (0, 40, 311), (2, 66, 311), (4, -38, 299)):
                img = _bus(uno, dos, hora, cual)
                x = (cual * 260 + t * vel) % (ANCHO + 300) - 150
                _poner(screen, pygame.transform.flip(img, vel < 0, False), dx + x, oy + y)
            for i in range(5):
                x = (i * 201 + (1 if i % 2 else -1) * t * (15 + i * 2)) % (ANCHO + 60) - 30
                _poner(screen, persona(camisas[i], i, _paso(t, i), 19, hora), dx + x, oy + 319)
        elif plano == 2:                                                  # el paseo
            for i in range(7):
                x = (i * 149 + 40 + (-1 if i % 2 else 1) * t * (18 + i * 3)) % (ANCHO + 60) - 30
                _poner(screen, persona(camisas[(i + 2) % 7], i + 4, _paso(t, i), 23, hora), dx + x, oy + 474 - (i % 3) * 3)
            for cual, (x, y) in ADORNOS.items():
                if cual in datos['adornos']:
                    _poner(screen, _adorno(cual, uno, dos, hora), dx + x, oy + y)
        for k in PINTAR:
            cx, b, pl = SITIOS[k]
            if pl != plano:
                continue
            x, y = dx + cx, oy + b
            sp = sprite(k, datos['niveles'][k], eq, uno, dos, ESCALA[plano], hora, datos['ramas'][k], hoja)
            screen.blit(sp['sombra'], (round(x + sp['dx']), round(y - sp['alto_sombra'])))
            if k not in PLANOS and (lateral := _costado(sp, k, datos['niveles'][k])):
                lado, lx, ly = lateral
                screen.blit(lado, (round(x + sp['dx']) + lx, round(y + sp['dy']) + ly))
            if k == datos.get('sel'):
                borde = _halo(sp)
                borde.set_alpha(205 + int(50 * math.sin(t * 4)))
                screen.blit(borde, (round(x + sp['dx'] - 5), round(y + sp['dy'] - 5)))
            screen.blit(sp['img'], (round(x + sp['dx']), round(y + sp['dy'])))
            _vivos(screen, x, y, sp, t, uno, dos, hora)
            o = obras.get(k)
            if o:
                nuevo = sprite(k, o['a'], eq, uno, dos, ESCALA[plano], hora, datos['ramas'][k], hoja)
                _obra(screen, x, y, k, plano, nuevo, max(0, o['total'] - o['hechos']), o['hechos'] / o['total'], t, hora)
            elif k not in ('entrenamiento', 'plaza'):
                _llega(screen, x, y, TAMANOS[k][0] * ESCALA[plano] * (.6 if k == 'estadio' else 1), t, n, plano, camisas, hora)
            n += 1
    if 'perro' in datos['adornos']:
        f = t * .55
        _perro(screen, ox + corrimiento(cam, 2) + SITIOS['entrenamiento'][0] + math.cos(f) * 120, oy + 542 + math.sin(f) * 22, t, 1 if math.sin(f) < 0 else -1, 1.1)
    else:
        f = (t * 34) % (ANCHO + 900) - 60 if t else 470
        _perro(screen, ox + corrimiento(cam, 2) + f, oy + 477, t, 1)
    screen.blit(_marco(hora, est, clima), (ox - 60 + round(cam * CORRE_MARCO), oy))
    _clima(screen, pygame.Rect(ox, oy, ANCHO, PISO), clima, t)


def _paseantes(screen, dx, oy, plano: int, t: float, camisas, hora: str) -> None:
    """Los que van y vienen por el bulevar: se achican camino al estadio y crecen de vuelta."""
    limites = ((0, 282), (282, 460), (460, 2000))[plano]
    for i in range(7):
        va = i % 2 == 0
        u = (t * (.03 + i % 3 * .006) + i * .146) % 1
        y = FUGA[1] + 142 * 3.55 ** (1 - u if va else u)
        if limites[0] <= y < limites[1]:
            alto = 2 * round((9 + (y - FUGA[1]) * .038) / 2)
            _poner(screen, persona(camisas[(i * 3) % 7], i + 2, _paso(t, i), alto, hora), dx + FUGA[0] + borde(y) * (-.62, .4, -.36, .74)[i % 4], oy + y)


def _halo(sp: dict) -> pygame.Surface:
    """El borde amarillo del edificio elegido."""
    if 'halo' not in sp:
        m = pygame.mask.from_surface(sp['img'], 60).to_surface(setcolor=(255, 214, 40, 255), unsetcolor=(0, 0, 0, 0))
        s = pygame.Surface((m.get_width() + 10, m.get_height() + 10), pygame.SRCALPHA)
        for i in range(16):
            a = i * math.pi / 8
            s.blit(m, (5 + round(5 * math.cos(a)), 5 + round(5 * math.sin(a))))
        sp['halo'] = s
    return sp['halo']


# ════════════════════════════════════════════════════════════ la inauguración

MS_ESTRENO, MS_CORTE = 5200, 2700


def _rebote(f: float) -> float:
    """0 → 1 con un poquito de sobra al llegar."""
    f = max(0.0, min(1.0, f))
    return 1 + 2.2 * (f - 1) ** 3 + 1.2 * (f - 1) ** 2


def estreno(screen, r: pygame.Rect, k: str, a: int, titulo: str, equipo, uno: tuple, dos: tuple, ms: float) -> None:
    """El nuevo aparece sobre el viejo, se corta la cinta y llueve confeti. Con ms ≥ MS_ESTRENO, el final quieto."""
    t = ms / 1000
    antes = screen.get_clip()
    screen.set_clip(r)
    screen.blit(capa(('ciu_estreno', r.size, uno), lambda: _fondo_estreno(r.size, uno)), r.topleft)
    piso, cx = r.bottom - 118, r.centerx
    mw, alto = TAMANOS[k]
    e = round(min(2.1, 700 / (2 * mw), 350 / alto), 2)
    viejo, nuevo = (sprite(k, n, equipo, uno, dos, e, 'dia') for n in (max(1, a - 1), a))
    tiembla = math.sin(ms * .06) * 3 if ms < 1300 else 0
    if ms < 1300:
        f = max(0.0, (ms - 800) / 500)
        img = viejo['img'] if not f else pygame.transform.scale(viejo['img'], (viejo['img'].get_width(), max(1, int(viejo['img'].get_height() * (1 - f * f)))))
        screen.blit(img, (round(cx + viejo['dx'] + tiembla), round(piso + viejo['dy'] + viejo['img'].get_height() - img.get_height())))
    else:
        f = _rebote((ms - 1300) / 700)
        h = nuevo['img'].get_height()
        img = nuevo['img'] if ms >= 2000 else pygame.transform.scale(nuevo['img'], (nuevo['img'].get_width(), max(1, int(h * f))))
        screen.blit(img, (round(cx + nuevo['dx']), round(piso + nuevo['dy'] + h - img.get_height())))
        if ms >= 2000:
            _vivos(screen, cx, piso, {**nuevo, 'vivos': [v for v in nuevo['vivos'] if v[0] != 'juego']}, t, uno, dos, 'dia')
    if ms < 2400:                                                         # la polvareda
        fuerza = min(1.0, ms / 900) * min(1.0, (2400 - ms) / 700)
        for i in range(26):
            radio = int((18 + i * 7 % 26) * fuerza) + 2
            b = _bola(radio, (232, 212, 180), 210)
            screen.blit(b, (cx + (i / 25 - .5) * mw * 2.3 * e + math.sin(t * 3 + i) * 12 - radio, piso - (i * 37 % 60) * fuerza - radio))
    fiesta = ms >= MS_CORTE
    for i in range(16):                                                   # la gente, delante
        x = r.x + 34 + i * (r.w - 68) / 15
        if abs(x - cx) < 116:
            continue
        salto = abs(math.sin(t * 7 + i * 1.3)) * 13 if fiesta and ms < MS_ESTRENO else 0
        _poner(screen, persona((uno, dos, uno, (250, 200, 80), (232, 92, 74))[i % 5], i, 6 if fiesta else 0, 66 + i % 3 * 5), x, r.bottom - 52 - salto + i % 2 * 12)
    y = r.bottom - 84                                                     # la cinta y los dos que la cortan
    rojo = (222, 40, 62)
    if not fiesta:
        tensa = min(1.0, max(0.0, (ms - 1900) / 400))
        if tensa:
            pygame.draw.line(screen, T, (cx - 190 * tensa, y), (cx + 190 * tensa, y), 16)
            pygame.draw.line(screen, rojo, (cx - 189 * tensa, y), (cx + 189 * tensa, y), 11)
    else:
        cae = min(1.0, (ms - MS_CORTE) / 500)
        for s in (-1, 1):
            pts = [(cx + s * (190 - i * 30 * (1 - cae * .55)), y + cae * i * i * 2.6) for i in range(6)]
            pygame.draw.lines(screen, T, False, pts, 16)
            pygame.draw.lines(screen, rojo, False, pts, 11)
    for s, camisa in ((-1, (54, 58, 84)), (1, uno)):
        _poner(screen, persona(camisa, 2 + s, 6 if fiesta else 0, 92), cx + s * 58, r.bottom - 34)
    if 1900 <= ms < MS_CORTE + 500:                                       # las tijeras
        abre = 15 if ms < MS_CORTE - 120 else 3
        for s in (-1, 1):
            pygame.draw.line(screen, T, (cx - s * abre, y - 34), (cx + s * abre * .6, y + 12), 8)
            pygame.draw.line(screen, (214, 224, 236), (cx - s * abre, y - 34), (cx + s * abre * .6, y + 12), 4)
            pygame.draw.circle(screen, T, (round(cx - s * (abre + 3)), round(y - 42)), 11)
            pygame.draw.circle(screen, (252, 206, 84), (round(cx - s * (abre + 3)), round(y - 42)), 8, 4)
    if fiesta:
        azar, tt = random.Random(9), min(ms, MS_ESTRENO) / 1000 - MS_CORTE / 1000
        for i in range(150):
            x, v, fase = azar.uniform(0, r.w), azar.uniform(120, 270), azar.uniform(0, 6)
            yy = -20 - azar.uniform(0, 260) + v * tt * 1.25
            if -10 < yy < r.h:
                ancho = abs(math.cos(tt * 6 + fase)) * 8 + 2
                pygame.draw.rect(screen, CONFETI[i % 5], (r.x + x + math.sin(tt * 3 + fase) * 14, r.y + yy, ancho, 7))
        f = _rebote((ms - MS_CORTE) / 420)
        caja = pygame.Rect(0, 0, min(r.w - 60, 660), 92)
        caja.midtop = (cx, r.y - 100 + round(118 * f))
        M.poligono(screen, [(caja.x + 14, caja.y), (caja.right, caja.y), (caja.right - 14, caja.bottom), (caja.x, caja.bottom)], T)
        M.poligono(screen, [(caja.x + 18, caja.y + 5), (caja.right - 7, caja.y + 5), (caja.right - 18, caja.bottom - 5), (caja.x + 7, caja.bottom - 5)], (255, 214, 60))
        M.texto(screen, "¡Inaugurado!", (caja.centerx, caja.y + 32), 42, 'titulo', T, 'center')
        M.texto(screen, titulo, (caja.centerx, caja.y + 70), 20, 'negrita', T, 'center', caja.w - 60, 15)
    screen.set_clip(antes)
    pygame.draw.rect(screen, T, r, 3)


def _fondo_estreno(tam: tuple, uno: tuple) -> pygame.Surface:
    w, h = tam
    s = pygame.Surface(tam)
    s.fill((126, 198, 238))
    cx, cy = w / 2, h - 190
    for i in range(0, 24, 2):                                             # rayos
        a, b = i * math.pi / 12, (i + 1) * math.pi / 12
        pygame.draw.polygon(s, (164, 218, 244), [(cx, cy), (cx + 1200 * math.cos(a), cy + 1200 * math.sin(a)), (cx + 1200 * math.cos(b), cy + 1200 * math.sin(b))])
    M.trama(s, pygame.Rect(0, 0, w, 150), paso=9, radio=1.4, color=(92, 170, 216))
    pygame.draw.rect(s, (112, 182, 92), (0, h - 150, w, 150))
    pygame.draw.line(s, T, (0, h - 150), (w, h - 150), 4)
    pygame.draw.polygon(s, (240, 218, 178), [(cx - 70, h - 118), (cx + 70, h - 118), (cx + 230, h), (cx - 230, h)])
    pygame.draw.polygon(s, (206, 50, 66), [(cx - 44, h - 118), (cx + 44, h - 118), (cx + 120, h), (cx - 120, h)])
    for i in range(18):                                                   # banderines del club
        x = i * w / 17
        pygame.draw.polygon(s, (uno, (252, 206, 84), P)[i % 3], [(x - 16, 4), (x + 16, 4), (x, 34)])
        pygame.draw.polygon(s, T, [(x - 16, 4), (x + 16, 4), (x, 34)], 2)
    return s.convert() if pygame.display.get_surface() else s
