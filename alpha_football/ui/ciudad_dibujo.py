# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — los edificios de la ciudad deportiva, a todo color y con tinta gruesa.

Cada edificio tiene un dibujo por nivel (1 a 5) hecho en tonos (G1…G5, P); la paleta de cada uno convierte esos
tonos en sus colores. `sprite` lo pinta una vez (con su sombra y su luz según la hora) y ciudad_escena.py arma con
eso el panorama. Aquí están los siete de siempre; los tres nuevos y las especialidades, en ciudad_edificios.py.
"""
from __future__ import annotations

import logging
import math
import random

import pygame

from alpha_football.ui import manga as M

logger = logging.getLogger(__name__)

ANCHO, ALTO = 916, 636
K = 2                                   # se dibuja al doble y se reduce: bordes suaves
T, P = M.TINTA, M.PAPEL
G1, G2, G3, G4, G5 = (236, 236, 236), (210, 210, 210), (170, 170, 170), (120, 120, 120), (72, 72, 72)
VIDRIO, REFLEJO, BOMBILLO = (126, 188, 218), (206, 234, 244), (255, 216, 122)
PASTO, PASTO_CLARO, TIERRA, AGUA = (92, 164, 84), (118, 188, 98), (196, 150, 98), (92, 178, 206)
PIELES = ((250, 214, 178), (226, 172, 126), (178, 118, 78), (118, 76, 52))

# Los colores de cada edificio: pared, pared en sombra, detalle, metal, techo y molduras
PALETAS = {
    'estadio': ((234, 224, 204), (212, 196, 170), (184, 166, 142), (112, 126, 148), (62, 74, 100), (252, 247, 234)),
    'entrenamiento': ((240, 226, 190), (214, 190, 146), (176, 160, 134), (112, 130, 120), (40, 92, 74), (252, 248, 236)),
    'academia': ((214, 116, 84), (188, 94, 70), (226, 164, 112), (134, 86, 72), (82, 58, 66), (253, 240, 214)),
    'clinica': ((222, 243, 238), (166, 218, 212), (128, 196, 190), (84, 146, 152), (34, 112, 122), (250, 253, 250)),
    'gimnasio': ((250, 194, 84), (232, 162, 60), (236, 134, 58), (150, 98, 56), (98, 60, 50), (255, 244, 214)),
    'tienda': ((198, 160, 214), (170, 128, 192), (222, 178, 208), (128, 92, 146), (88, 52, 110), (252, 242, 250)),
    'ojeadores': ((140, 178, 216), (108, 146, 192), (172, 200, 224), (82, 106, 142), (40, 62, 104), (244, 249, 253)),
    'residencia': ((252, 226, 168), (238, 200, 134), (214, 156, 100), (148, 110, 84), (198, 82, 56), (255, 248, 228)),
    'analisis': ((104, 116, 170), (80, 90, 142), (126, 200, 206), (66, 74, 116), (38, 42, 80), (232, 238, 252)),
    'plaza': ((238, 214, 174), (218, 186, 142), (198, 160, 118), (140, 112, 88), (116, 74, 58), (255, 248, 230)),
}
# medio ancho y alto con que están dibujados
TAMANOS = {'estadio': (250, 275), 'entrenamiento': (156, 146), 'academia': (104, 158), 'clinica': (90, 158),
           'gimnasio': (84, 152), 'tienda': (92, 205), 'ojeadores': (88, 236), 'residencia': (98, 150),
           'analisis': (84, 200), 'plaza': (150, 132)}
HORAS = ('amanecer', 'dia', 'atardecer', 'noche')
TINTES = {'amanecer': (255, 226, 216), 'dia': None, 'atardecer': (255, 206, 172), 'noche': (112, 120, 184)}


def mezcla(a, b, f: float) -> tuple:
    """El color `a` con una parte `f` de `b`."""
    return tuple(round(x + (y - x) * f) for x, y in zip(a[:3], b[:3]))


class Pluma:
    """Dibuja en unidades propias del edificio sobre una superficie `k` veces más grande. `escala` es a cuánto se
    verá al final (para que las letras nunca bajen de 14 px)."""

    def __init__(self, s: pygame.Surface, uno: tuple, dos: tuple, equipo, azar: random.Random, cual: str = 'plaza',
                 k: float = K, escala: float = 1.0, hoja: tuple = PASTO):
        self.k, self.escala, self.hoja = k, escala, hoja
        self.pal = dict(zip((G1, G2, G3, G4, G5, P), PALETAS[cual]))
        self.s, self.uno, self.dos, self.equipo, self.azar = s, uno, dos, equipo, azar
        self.brillo: pygame.Surface | None = None   # de noche: lo encendido; lo que se dibuja encima lo tapa
        self.vivos: list = []           # (qué, x, y, ...): lo que se anima encima
        self.sin_letras = False         # en las miniaturas: al reducirlas, las letras quedarían ilegibles

    def c(self, color):
        """El tono, con el color de este edificio."""
        return self.pal.get(color, color) if isinstance(color, tuple) else color

    def _p(self, pts):
        return [(x * self.k, y * self.k) for x, y in pts]

    def poli(self, pts, relleno=None, borde: float = 2, color=T):
        q = self._p(pts)
        if relleno is not None:
            pygame.draw.polygon(self.s, self.c(relleno), q)
            if self.brillo is not None:
                pygame.draw.polygon(self.brillo, (0, 0, 0, 0), q)
        if borde:
            self.linea_q(q, borde, color, True)

    def linea_q(self, q, w, color, cerrar=False):
        g, color = max(1, round(w * self.k)), self.c(color)
        for a, b in zip(q, q[1:] + ([q[0]] if cerrar else [])):
            pygame.draw.line(self.s, color, a, b, g)
        if g > 3:
            for x, y in q:
                pygame.draw.circle(self.s, color, (x, y), g / 2)

    def linea(self, a, b, w: float = 2, color=T):
        self.linea_q(self._p([a, b]), w, color)

    def trazo(self, pts, w: float = 2, color=T):
        self.linea_q(self._p(pts), w, color)

    def costado(self, x, y, w, h, color, fondo: float = 12):
        """El lado en sombra y la tapa: lo que vuelve bloque a una fachada."""
        color, sube = self.c(color), fondo * .5
        self.poli([(x + w, y), (x + w + fondo, y - sube), (x + w + fondo, y + h - sube), (x + w, y + h)],
                  mezcla(color, (40, 30, 70), .38), 2)
        self.poli([(x, y), (x + fondo, y - sube), (x + w + fondo, y - sube), (x + w, y)], mezcla(color, (255, 255, 255), .35), 2)

    def caja(self, x, y, w, h, relleno=P, borde: float = 2):
        if borde >= 2.4 and w >= 60 and h >= 38 and relleno in (G1, G2, P):       # los cuerpos grandes
            self.costado(x, y, w, h, relleno)
        elif relleno == G5 and w >= 110 and h <= 12:                              # y sus cornisas
            self.costado(x, y, w, h, relleno)
        self.poli([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], relleno, borde)

    def elipse(self, x, y, rx, ry, relleno=P, borde: float = 2):
        r = pygame.Rect((x - rx) * self.k, (y - ry) * self.k, 2 * rx * self.k, 2 * ry * self.k)
        if relleno is not None:
            pygame.draw.ellipse(self.s, self.c(relleno), r)
            if self.brillo is not None:
                pygame.draw.ellipse(self.brillo, (0, 0, 0, 0), r)
        if borde:
            pygame.draw.ellipse(self.s, T, r, max(1, round(borde * self.k)))

    def trama(self, pts, paso: float = 5, radio: float = 1.0, color=T):
        q = self._p(pts)
        xs, ys = [a for a, _ in q], [b for _, b in q]
        caja = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 1, int(max(ys) - min(ys)) + 1)
        caja = caja.clip(self.s.get_rect())
        if caja.w < 1 or caja.h < 1:
            return
        capa = pygame.Surface(caja.size, pygame.SRCALPHA)
        d, r = max(2, round(paso * self.k)), radio * self.k
        for i, y in enumerate(range(0, caja.h, d)):
            for x in range((i % 2) * d // 2, caja.w, d):
                pygame.draw.circle(capa, color, (x, y), r)
        mascara = pygame.Surface(caja.size, pygame.SRCALPHA)
        pygame.draw.polygon(mascara, (255, 255, 255, 255), [(a - caja.x, b - caja.y) for a, b in q])
        capa.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        self.s.blit(capa, caja.topleft)

    def _cabe(self, t, px: int, ancho: float) -> int:
        """El tamaño con que `t` se leerá a 14 px o más; 0 si no cabe en `ancho`."""
        px = math.ceil(max(px, 14 / self.escala) * self.k)
        return px if M.fuente(px, 'negrita').size(t)[0] <= ancho * self.k else 0

    def texto(self, t, x, y, px: int = 14, color=T, ancho: int = 200):
        px = 0 if self.sin_letras else self._cabe(t, px, ancho)
        if px:
            s = M.imagen_texto(t, px, 'negrita', self.c(color))
            self.s.blit(s, s.get_rect(center=(x * self.k, y * self.k)))

    def letrero(self, t, x, y, ancho: int, alto: int = 18, fondo=T, color=P, px: int = 14):
        if self.sin_letras or not self._cabe(t, px, ancho * 1.35):
            return
        px = math.ceil(max(px, 14 / self.escala))
        ancho = max(ancho, M.fuente(math.ceil(px * self.k), 'negrita').size(t)[0] / self.k + 10)
        alto = max(alto, px + 5)
        self.caja(x - ancho / 2, y - alto / 2, ancho, alto, fondo, 2)
        self.texto(t, x, y, px, color, ancho)
        self.encender(x - ancho / 2, y - alto / 2, ancho, alto)

    def luz(self, x, y, w, h):
        if self.brillo is not None:
            pygame.draw.polygon(self.brillo, (*BOMBILLO, 255),
                                self._p([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]))

    def encender(self, x, y, w, h):
        """De noche este pedazo conserva sus colores (letreros y avisos)."""
        if self.brillo is None:
            return
        r = pygame.Rect(x * self.k - 2, y * self.k - 2, w * self.k + 4, h * self.k + 4).clip(self.s.get_rect())
        self.brillo.fill((0, 0, 0, 0), r)
        self.brillo.blit(self.s, r.topleft, r)

    def ventana(self, x, y, w, h, cruz: bool = True):
        self.caja(x, y, w, h, VIDRIO, 1.8)
        self.poli([(x + 1.5, y + h * .7), (x + w * .55, y + 1.5), (x + w * .8, y + 1.5), (x + 1.5, y + h - 2)], REFLEJO, 0)
        if cruz and w > 7:
            self.linea((x + w / 2, y), (x + w / 2, y + h), 1.4, P)
        self.linea((x - 1, y + h + 1), (x + w + 1, y + h + 1), 2.2, P)
        self.luz(x + 1.5, y + 1.5, w - 3, h - 3)

    def escudo(self, x, y, alto: int):
        if self.equipo is None:
            return
        try:
            from alpha_football.ui import escudos
            s = escudos.insignia(self.equipo, int(alto * self.k))
            r = s.get_rect(center=(x * self.k, y * self.k))
            self.s.blit(s, r)
            if self.brillo is not None:
                self.brillo.blit(s, r)
        except Exception as e:
            logger.debug(f"ciudad: sin escudo: {e}")

    def camiseta(self, x, y, k: float = 1.0):
        forma = [(-5, -8), (-11, -4), (-9, 2), (-6, 0), (-6, 10), (6, 10), (6, 0), (9, 2), (11, -4), (5, -8),
                 (0, -5)]
        pts = [(x + a * k, y + b * k) for a, b in forma]
        self.poli(pts, self.uno, 0)
        self.poli([(x - 2 * k, y - 4 * k), (x + 2 * k, y - 4 * k), (x + 2 * k, y + 10 * k),
                   (x - 2 * k, y + 10 * k)], self.dos, 0)
        self.poli(pts, None, 1.5)

    def monito(self, x, y, k: float = 1.0, camisa=None):
        """Una persona chiquita parada con los pies en (x, y)."""
        for s in (-1, 1):
            self.linea((x + s * 2 * k, y - 8 * k), (x + s * 3 * k, y), 2.6 * k, mezcla(T, self.dos, .25))
        self.caja(x - 4.2 * k, y - 18 * k, 8.4 * k, 11 * k, camisa or G2, 1.6)
        self.elipse(x, y - 22 * k, 4 * k, 4 * k, self.azar.choice(PIELES), 1.4)
        self.poli([(x - 4 * k, y - 23 * k), (x, y - 27 * k), (x + 4 * k, y - 23 * k)], (52, 34, 28), 0)

    def bandera(self, x, y_base, alto):
        self.linea((x, y_base), (x, y_base - alto), 2)
        self.elipse(x, y_base - alto, 2, 2, T, 0)
        self.vivos.append(('bandera', x, y_base - alto + 2))

    def arbol(self, x, y, k: float = 1.0):
        arbol(self, x, y, k)


def arbol(p, x, y, k: float = 1.0) -> None:
    """Copa de tres bolas con su luz y su sombra; el color lo pone la estación."""
    hoja = p.hoja
    p.elipse(x + 5 * k, y, 14 * k, 3.4 * k, mezcla(PASTO, T, .35), 0)
    p.linea((x, y), (x, y - 16 * k), 5 * k)
    p.linea((x, y - 1), (x, y - 16 * k), 2.6 * k, (134, 88, 58))
    bolas = ((-9, -21, 10), (9, -22, 10), (0, -31, 12))
    for dx, dy, r in bolas:
        p.elipse(x + dx * k, y + dy * k, (r + 1.6) * k, (r + 1.6) * k, T, 0)
    for dx, dy, r in bolas:
        p.elipse(x + dx * k, y + dy * k, r * k, r * k, mezcla(hoja, (20, 50, 60), .28), 0)
        p.elipse(x + (dx - 2) * k, y + (dy - 2) * k, r * .78 * k, r * .76 * k, hoja, 0)
    p.elipse(x - 4 * k, y - 35 * k, 4 * k, 3 * k, mezcla(hoja, (255, 255, 220), .45), 0)


# ════════════════════════════════════════════════════════════ piezas compartidas

def _cancha(p: Pluma, cx, b, abajo, arriba, alto, pasto=PASTO, lineas=True):
    """Una cancha en perspectiva: `abajo` y `arriba` son los medios anchos; `alto`, su fondo."""
    esquinas = [(cx - abajo, b), (cx + abajo, b), (cx + arriba, b - alto), (cx - arriba, b - alto)]
    p.poli(esquinas, pasto, 2)
    n = 7
    for i in range(0, n, 2):
        x0, x1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
        p.poli([(cx + abajo * x0, b - 1), (cx + abajo * x1, b - 1), (cx + arriba * x1, b - alto + 1),
                (cx + arriba * x0, b - alto + 1)], PASTO_CLARO, 0)
    if lineas:
        medio = b - alto / 2
        am = (abajo + arriba) / 2
        p.poli([(cx - abajo + 8, b - 5), (cx + abajo - 8, b - 5), (cx + arriba - 5, b - alto + 5),
                (cx - arriba + 5, b - alto + 5)], None, 1.6, P)
        p.linea((cx, b - 5), (cx, b - alto + 5), 1.6, P)
        aro = [(cx + am * .17 * math.cos(i * math.pi / 10), medio + alto * .2 * math.sin(i * math.pi / 10)) for i in range(20)]
        p.poli(aro, None, 1.4, P)


def _porteria(p: Pluma, x, y, w: float, h: float, lado: int):
    """Portería de perfil con red; `lado` -1 mira a la derecha."""
    fondo = x + lado * w
    for i in range(1, 4):
        p.linea((x, y - h * i / 4), (fondo, y - h * i / 5), 0.8, G4)
        p.linea((x + lado * w * i / 4, y - h), (x + lado * w * i / 4, y), 0.8, G4)
    p.trazo([(x, y), (x, y - h), (fondo, y - h * .8), (fondo, y - 3)], 2.4)


def _publico(p: Pluma, x, y, w, h, paso: float = 8.0, lleno: float = .85):
    """Gradería con las sillas del club y gente de todos los colores."""
    silla = p.uno if sum(p.uno) > 150 else mezcla(p.uno, P, .25)
    p.poli([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], mezcla(silla, T, .22), 0)
    fila = y + 4
    while fila < y + h - 2:
        p.linea((x, fila + 4.5), (x + w, fila + 4.5), 3, silla)
        cx = x + 4
        while cx < x + w - 3:
            if p.azar.random() < lleno:
                camisa = p.azar.choice((p.uno, p.dos, p.uno, P, (232, 92, 74), (250, 200, 80), (84, 130, 190)))
                p.elipse(cx, fila + 2.5, 2.8, 2.6, camisa, 0.7)
                p.elipse(cx, fila - 1, 2, 2, p.azar.choice(PIELES), 0.7)
            cx += paso * .75
        fila += paso


def _torre_luz(p: Pluma, x, b, alto, focos: int = 3):
    p.linea((x - 4, b), (x - 1.5, b - alto), 2.2)
    p.linea((x + 4, b), (x + 1.5, b - alto), 2.2)
    y = b - 12
    while y > b - alto + 14:
        p.linea((x - 3, y), (x + 3, y - 10), 1)
        y -= 14
    w = 8 * focos
    p.caja(x - w / 2 - 2, b - alto - 16, w + 4, 16, G5, 2)
    for i in range(focos):
        for k in range(2):
            p.elipse(x - w / 2 + 4 + i * 8, b - alto - 12 + k * 7, 2.6, 2.6, G1, 0.8)
    p.vivos.append(('foco', x, b - alto - 8, w))


def _techo(p: Pluma, x0, x1, y, caida=10, grueso=9):
    """Cubierta inclinada con la franja del club en el borde."""
    p.poli([(x0, y), (x1, y - caida), (x1, y - caida + grueso), (x0, y + grueso)], G5, 2)
    p.poli([(x0, y + grueso), (x1, y - caida + grueso), (x1, y - caida + grueso + 4), (x0, y + grueso + 4)],
           p.uno, 1)


# ════════════════════════════════════════════════════════════ ESTADIO

def _estadio_1(p: Pluma, cx, b):
    pts = [(cx - 196, b - 4), (cx - 110, b + 1), (cx + 40, b - 6), (cx + 205, b - 2), (cx + 168, b - 74),
           (cx + 20, b - 82), (cx - 150, b - 76)]
    p.poli(pts, TIERRA, 2.4)
    p.poli([(cx + (x - cx) * .7, b - 40 + (y - b + 40) * .6) for x, y in pts], mezcla(TIERRA, PASTO, .55), 0)
    p.trama(pts, 11, 1.0, mezcla(TIERRA, T, .35))
    p.elipse(cx, b - 40, 34, 12, None, 1.6)
    p.linea((cx - 4, b - 7), (cx + 3, b - 78), 1.6, P)
    _porteria(p, cx - 150, b - 30, 16, 30, -1)
    _porteria(p, cx + 160, b - 30, 16, 30, 1)
    x = cx - 232                                                   # la caseta
    p.caja(x, b - 100, 66, 46, G1)
    p.poli([(x - 7, b - 100), (x + 73, b - 112), (x + 73, b - 104), (x - 7, b - 92)], G4, 2)
    for i in range(1, 8):
        p.linea((x - 7 + i * 10, b - 93 - i * 1.5), (x - 7 + i * 10, b - 99 - i * 1.5), 1)
    p.caja(x + 10, b - 82, 17, 28, G5)
    p.ventana(x + 38, b - 86, 18, 14)
    p.bandera(x + 70, b - 54, 70)
    p.linea((cx + 70, b - 90), (cx + 138, b - 90), 4)               # la banca
    for i in (78, 96, 126):
        p.monito(cx + i, b - 86, 1.1, p.uno if i != 96 else p.dos)
    for i in range(-5, 6):
        p.linea((cx + i * 34, b - 92 - (i % 2) * 2), (cx + i * 34, b - 106), 2.4, G5)
    p.trazo([(cx - 170, b - 101), (cx - 60, b - 99), (cx + 40, b - 102), (cx + 170, b - 100)], 1.2, G5)
    p.letrero("LA CANCHITA", cx - 20, b - 126, 112, 20, P, T)
    p.escudo(cx - 20, b - 154, 30)


def _estadio_2(p: Pluma, cx, b):
    x0, w = cx - 150, 300                                           # tribuna de tablas
    for i in range(5):
        y = b - 90 - i * 13
        p.caja(x0 + i * 6, y - 6, w - i * 12, 7, G1 if i % 2 else G2, 1.6)
        _publico(p, x0 + i * 6 + 4, y - 16, w - i * 12 - 8, 12, 12, .5)
    for x in range(int(x0), int(x0 + w) + 1, 50):
        p.linea((x, b - 78), (x, b - 148), 3, G5)
        p.linea((x, b - 78), (x + 34, b - 130), 1.6, G5)
    p.linea((x0, b - 160), (x0 + w, b - 160), 3)
    _cancha(p, cx, b - 2, 214, 176, 76)
    _porteria(p, cx - 178, b - 28, 15, 32, -1)
    _porteria(p, cx + 178, b - 28, 15, 32, 1)
    p.caja(cx - 238, b - 82, 46, 34, G1)
    p.poli([(cx - 242, b - 82), (cx - 215, b - 98), (cx - 188, b - 82)], G4, 2)
    p.caja(cx - 224, b - 68, 13, 20, G5)
    _torre_luz(p, cx + 222, b - 30, 130, 2)
    p.bandera(x0, b - 158, 34)
    p.bandera(x0 + w, b - 158, 34)
    p.letrero("TRIBUNA DE MADERA", cx, b - 176, 150, 20)
    p.escudo(cx, b - 203, 30)


def _estadio_3(p: Pluma, cx, b):
    x0, w = cx - 180, 360
    p.caja(x0, b - 152, w, 76, G1, 2.4)
    _publico(p, x0 + 4, b - 148, w - 8, 68, 10)
    for x in range(int(x0) + 60, int(x0 + w) - 20, 60):
        p.linea((x, b - 152), (x, b - 78), 2.6, G5)
    for x in (x0 + 4, x0 + 90, x0 + 180, x0 + 270, x0 + w - 4):
        p.linea((x, b - 152), (x, b - 180), 3)
    p.poli([(x0 - 14, b - 180), (x0 + w + 14, b - 180), (x0 + w, b - 194), (x0, b - 194)], G5, 2)
    p.caja(x0 - 14, b - 180, w + 28, 7, p.uno, 1.4)
    for sx, s in ((x0, -1), (x0 + w, 1)):                          # los muros de los costados
        p.poli([(sx, b - 152), (sx + s * 42, b - 112), (sx + s * 42, b - 50), (sx, b - 76)], G2, 2.4)
        p.trama([(sx, b - 152), (sx + s * 42, b - 112), (sx + s * 42, b - 50), (sx, b - 76)], 6, .9, G5)
    _cancha(p, cx, b - 2, 212, 180, 74)
    _porteria(p, cx - 180, b - 27, 15, 32, -1)
    _porteria(p, cx + 180, b - 27, 15, 32, 1)
    _torre_luz(p, cx - 236, b - 10, 188, 3)
    _torre_luz(p, cx + 236, b - 10, 188, 3)
    p.letrero("ESTADIO DEL BARRIO", cx, b - 208, 158, 20)
    p.escudo(cx, b - 236, 34)
    p.bandera(x0 + 20, b - 194, 30)
    p.bandera(x0 + w - 20, b - 194, 30)


def _estadio_4(p: Pluma, cx, b):
    _torre_luz(p, cx - 232, b - 60, 176, 4)
    _torre_luz(p, cx + 232, b - 60, 176, 4)
    x0, w = cx - 205, 410
    p.caja(x0, b - 168, w, 80, G1, 2.4)                              # gradería alta
    _publico(p, x0 + 6, b - 164, w - 12, 72, 9)
    p.linea((x0, b - 130), (x0 + w, b - 130), 6, G5)
    _techo(p, x0 - 16, cx - 4, b - 194, -6, 11)
    _techo(p, cx + 4, x0 + w + 16, b - 188, 6, 11)
    for i in range(9):
        x = x0 + 8 + i * (w - 16) / 8
        p.linea((x, b - 168), (x, b - 186), 2)
        p.linea((x, b - 186), (x + 22 if i < 4 else x - 22, b - 170), 1.2)
    p.caja(x0 - 26, b - 92, w + 52, 88, G2, 2.6)                     # la fachada
    p.caja(x0 - 32, b - 100, w + 64, 10, P, 2)
    p.caja(x0 - 26, b - 90, w + 52, 9, p.uno, 1.4)
    for i in range(11):
        x = x0 - 14 + i * 40
        if i == 5:
            continue
        p.elipse(x + 13, b - 42, 13, 17, G5, 2)
        p.caja(x, b - 42, 26, 38, G5, 0)
        p.linea((x, b - 42), (x, b - 4), 2)
        p.linea((x + 26, b - 42), (x + 26, b - 4), 2)
        p.luz(x + 3, b - 40, 20, 34)
    p.caja(cx - 42, b - 80, 84, 76, P, 2.4)                          # la entrada principal
    p.caja(cx - 32, b - 34, 64, 30, G5, 2)
    p.linea((cx, b - 34), (cx, b - 4), 2, P)
    p.luz(cx - 29, b - 31, 58, 26)
    p.escudo(cx, b - 57, 40)
    p.letrero("ESTADIO", cx, b - 216, 100, 20)
    for x in (x0 - 24, x0 + 120, x0 + w - 120, x0 + w + 24):
        p.bandera(x, b - 100, 40)


def _estadio_5(p: Pluma, cx, b):
    for x, alto in ((cx - 238, 232), (cx + 238, 232), (cx - 190, 214), (cx + 190, 214)):
        _torre_luz(p, x, b - 70, alto - 52, 4)
    cuenco = [(cx - 244, b - 4), (cx - 236, b - 120)]
    cuenco += [(cx - 236 + i * 29.5, b - 120 - math.sin(math.pi * i / 16) * 62) for i in range(1, 16)]
    cuenco += [(cx + 236, b - 120), (cx + 244, b - 4)]
    p.poli(cuenco, G1, 3)
    interior = [(cx - 206, b - 118)]
    interior += [(cx - 206 + i * 25.75, b - 118 - math.sin(math.pi * i / 16) * 46) for i in range(1, 16)]
    interior += [(cx + 206, b - 118)]
    p.poli(interior, G5, 2)
    _publico(p, cx - 150, b - 150, 300, 30, 8, .95)
    for i in range(-11, 12):                                          # las costillas de la fachada
        x = cx + i * 20.5
        techo = b - 118 - max(0.0, math.cos(i / 12.5 * math.pi / 2)) * 4
        p.linea((x * 1 + i * .9, b - 4), (x, techo), 2.2, G5)
    for y, c in ((b - 104, p.uno), (b - 72, P), (b - 66, p.uno)):
        p.poli([(cx - 240, y), (cx + 240, y), (cx + 240, y + 6), (cx - 240, y + 6)], c, 1.2)
    for i in range(-10, 11):
        p.luz(cx + i * 21 - 6, b - 95, 11, 19)
        p.caja(cx + i * 21 - 6, b - 95, 11, 19, G4, 1)
    borde = [(cx - 250, b - 126)]                                     # la cubierta
    borde += [(cx - 250 + i * 31.25, b - 126 - math.sin(math.pi * i / 16) * 82) for i in range(1, 16)]
    borde += [(cx + 250, b - 126)]
    p.trazo(borde, 9, T)
    p.trazo(borde, 5, P)
    for i in (2, 4, 6, 10, 12, 14):
        x, y = borde[i]
        p.linea((x, y), (x + (cx - x) * .06, y - 24), 2)
        p.linea((x + (cx - x) * .06, y - 24), (borde[i - 1 if i < 8 else i + 1]), 1)
        p.linea((x + (cx - x) * .06, y - 24), (borde[i + 2 if i < 8 else i - 2]), 1)
    p.caja(cx - 66, b - 262, 132, 56, T, 3)                           # la pantalla gigante
    p.caja(cx - 60, b - 256, 120, 44, G5, 0)
    p.linea((cx - 40, b - 206), (cx - 40, b - 200), 5)
    p.linea((cx + 40, b - 206), (cx + 40, b - 200), 5)
    p.vivos.append(('pantalla', cx, b - 234))
    p.caja(cx - 58, b - 62, 116, 58, P, 2.6)                           # el pórtico
    p.poli([(cx - 70, b - 62), (cx + 70, b - 62), (cx + 56, b - 76), (cx - 56, b - 76)], p.uno, 2)
    for i in (-42, -14, 14, 42):
        p.caja(cx + i - 11, b - 44, 22, 40, G5, 1.6)
        p.luz(cx + i - 9, b - 42, 18, 36)
    p.escudo(cx, b - 66, 36)
    for i in (2, 4, 12, 14):
        p.bandera(borde[i][0], borde[i][1] - 3, 30)
    p.bandera(cx - 120, b - 4, 40)
    p.bandera(cx + 120, b - 4, 40)


# ════════════════════════════════════════════════════════════ CAMPO DE ENTRENAMIENTO

def _campo_1(p: Pluma, cx, b):
    pts = [(cx - 140, b - 12), (cx - 60, b - 2), (cx + 50, b - 8), (cx + 142, b - 4), (cx + 118, b - 66),
           (cx + 10, b - 78), (cx - 108, b - 70)]
    p.poli(pts, TIERRA, 2.4)
    p.poli([(cx + (x - cx) * .7, b - 38 + (y - b + 38) * .6) for x, y in pts], mezcla(TIERRA, PASTO, .55), 0)
    p.trama(pts, 10, 1.0, mezcla(TIERRA, T, .35))
    for x, y in ((cx - 96, b - 48), (cx - 92, b - 22), (cx + 100, b - 46), (cx + 104, b - 20)):
        p.elipse(x, y, 9, 6, G3, 2)
        p.linea((x - 4, y - 2), (x + 1, y - 4), 1)
    for x, y in ((cx - 40, b - 30), (cx + 36, b - 52), (cx + 2, b - 16)):
        p.trazo([(x - 6, y), (x - 2, y - 7), (x, y), (x + 3, y - 9), (x + 6, y)], 1.4)
    p.arbol(cx - 134, b - 62, 1.3)
    p.monito(cx + 60, b - 30, 1.3, p.uno)
    p.vivos.append(('balon', cx - 12, b - 26, 40, 16))


def _campo_2(p: Pluma, cx, b):
    _cancha(p, cx, b - 4, 142, 112, 74, PASTO, False)
    p.poli([(cx - 130, b - 10), (cx + 130, b - 10), (cx + 104, b - 72), (cx - 104, b - 72)], None, 1.6, P)
    _porteria(p, cx + 112, b - 30, 18, 36, 1)
    p.trazo([(cx + 108, b - 58), (cx + 56, b - 58), (cx + 64, b - 16), (cx + 122, b - 16)], 1.6, P)
    for i in range(5):
        x = cx - 90 + i * 30
        p.poli([(x - 6, b - 8), (x + 6, b - 8), (x, b - 24)], (244, 124, 48), 2)
        p.linea((x - 3, b - 15), (x + 3, b - 15), 2.4, P)
    p.vivos.append(('juego', cx, b - 4, 142, 112, 74, 4))
    p.caja(cx - 144, b - 100, 20, 28, G1)
    p.caja(cx - 140, b - 108, 12, 8, G4)


def _reja(p: Pluma, x0, x1, y, alto):
    for i in range(int((x1 - x0) / 12) + 1):
        p.linea((x0 + i * 12, y), (min(x1, x0 + i * 12 + alto * .8), y - alto), .8, G4)
        p.linea((min(x1, x0 + i * 12 + alto * .8), y), (x0 + i * 12, y - alto), .8, G4)
    for x in range(int(x0), int(x1) + 1, 48):
        p.linea((x, y), (x, y - alto), 2.2)
    p.linea((x0, y - alto), (x1, y - alto), 2.2)


def _campo_3(p: Pluma, cx, b):
    _reja(p, cx - 130, cx + 130, b - 90, 34)
    _cancha(p, cx, b - 4, 152, 122, 84)
    _porteria(p, cx - 134, b - 33, 14, 32, -1)
    _porteria(p, cx + 134, b - 33, 14, 32, 1)
    p.vivos.append(('juego', cx, b - 4, 152, 122, 84, 6))
    p.caja(cx - 46, b - 106, 92, 14, G5)                              # el banco techado
    p.poli([(cx - 52, b - 106), (cx + 52, b - 106), (cx + 44, b - 116), (cx - 44, b - 116)], p.uno, 2)
    for x in (-30, -8, 14, 34):
        p.elipse(cx + x, b - 99, 4, 4, P, 1.4)
    for i in range(4):
        p.poli([(cx - 70 + i * 16, b - 10), (cx - 60 + i * 16, b - 10), (cx - 65 + i * 16, b - 22)], (244, 124, 48), 1.6)


def _campo_4(p: Pluma, cx, b):
    p.caja(cx - 110, b - 126, 120, 40, G1)
    _publico(p, cx - 108, b - 124, 116, 36, 9, .6)
    p.poli([(cx - 118, b - 126), (cx + 18, b - 126), (cx + 6, b - 136), (cx - 106, b - 136)], p.uno, 2)
    _reja(p, cx + 14, cx + 150, b - 84, 46)
    for dx, ancho in ((-80, 74), (80, 74)):
        _cancha(p, cx + dx, b - 4, ancho, ancho - 18, 76)
        _porteria(p, cx + dx - ancho + 12, b - 28, 10, 25, -1)
        _porteria(p, cx + dx + ancho - 12, b - 28, 10, 25, 1)
        p.vivos.append(('juego', cx + dx, b - 4, ancho, ancho - 18, 76, 4))
    _torre_luz(p, cx, b - 6, 106, 2)


def _campo_5(p: Pluma, cx, b):
    domo = [(cx - 128, b - 82)]
    domo += [(cx - 128 + i * 16, b - 82 - math.sin(math.pi * i / 16) ** .7 * 56) for i in range(1, 16)]
    domo += [(cx + 128, b - 82)]
    p.poli(domo, P, 2.6)
    for i in (2, 4, 6, 8, 10, 12, 14):
        p.trazo([(cx - 128 + i * 16, b - 82), domo[i]], 1.2, G4)
        p.luz(cx - 124 + i * 16, b - 98, 8, 10)
    p.caja(cx - 16, b - 104, 32, 22, G5)
    p.escudo(cx, b - 124, 24)
    p.letrero("ALTO NIVEL", cx - 72, b - 100, 92, 18, p.uno, M.PAPEL if sum(p.uno) < 420 else M.TINTA)
    for dx in (-80, 80):
        _cancha(p, cx + dx, b - 4, 74, 58, 72)
        _porteria(p, cx + dx - 62, b - 28, 10, 25, -1)
        _porteria(p, cx + dx + 62, b - 28, 10, 25, 1)
        p.vivos.append(('juego', cx + dx, b - 4, 74, 58, 72, 4))
    _torre_luz(p, cx - 150, b - 6, 112, 2)
    _torre_luz(p, cx + 150, b - 6, 112, 2)
    p.vivos.append(('dron', cx + 62, b - 142))


# ════════════════════════════════════════════════════════════ ACADEMIA

def _academia_1(p: Pluma, cx, b):
    x = cx - 66
    p.caja(x, b - 62, 78, 60, G1)
    p.poli([(x - 10, b - 62), (x + 88, b - 80), (x + 88, b - 70), (x - 10, b - 52)], G4, 2)
    for i in range(1, 6):
        p.linea((x + i * 13, b - 40), (x + i * 13, b - 2), 1.2, G4)
    p.caja(x + 12, b - 40, 22, 38, G5)
    p.ventana(x + 46, b - 42, 22, 18)
    p.letrero("ESCUELITA", cx - 28, b - 92, 92, 20, P, T)
    p.monito(cx + 42, b - 6, 1.25, p.uno)
    p.monito(cx + 70, b - 10, 1.0, G3)
    p.vivos.append(('balon', cx + 58, b - 10, 18, 22))
    p.arbol(cx + 84, b - 28, 1.2)


def _casa(p: Pluma, x, b, w, h, tejado=26, puerta=True):
    p.caja(x, b - h, w, h, G1, 2.4)
    p.poli([(x - 8, b - h), (x + w / 2, b - h - tejado), (x + w + 8, b - h)], G5, 2.4)
    p.linea((x - 8, b - h), (x + w + 8, b - h), 4, p.uno)
    if puerta:
        p.caja(x + w / 2 - 10, b - 30, 20, 30, G5)
        p.elipse(x + w / 2 + 5, b - 15, 1.8, 1.8, P, 0)


def _academia_2(p: Pluma, cx, b):
    _casa(p, cx - 56, b - 4, 112, 66, 34)
    p.ventana(cx - 46, b - 56, 24, 22)
    p.ventana(cx + 22, b - 56, 24, 22)
    p.escudo(cx, b - 84, 22)
    for i in range(-6, 7):
        if abs(i) > 1:
            p.linea((cx + i * 15, b - 2), (cx + i * 15, b - 16), 2)
    p.linea((cx - 92, b - 11), (cx - 30, b - 11), 1.6)
    p.linea((cx + 30, b - 11), (cx + 92, b - 11), 1.6)
    p.monito(cx - 76, b - 4, 1.2, p.uno)
    p.monito(cx + 72, b - 4, 1.2, p.uno)
    p.bandera(cx + 66, b - 18, 82)


def _academia_3(p: Pluma, cx, b):
    x, w = cx - 76, 152
    p.caja(x, b - 108, w, 106, G1, 2.4)
    p.caja(x - 6, b - 118, w + 12, 12, G5)
    p.caja(x, b - 66, w, 8, p.uno, 1.2)
    for i in range(5):
        p.ventana(x + 10 + i * 28, b - 98, 20, 24)
        if i != 2:
            p.ventana(x + 10 + i * 28, b - 48, 20, 26)
    p.caja(cx - 14, b - 46, 28, 44, G5)
    p.linea((cx, b - 46), (cx, b - 2), 1.6, P)
    p.letrero("COLEGIO DE FÚTBOL", cx, b - 132, 148, 20, P, T)
    p.bandera(x + 4, b - 118, 62)
    p.monito(cx - 92, b - 4, 1.15, p.uno)
    p.monito(cx + 90, b - 4, 1.15, p.uno)


def _academia_4(p: Pluma, cx, b):
    p.caja(cx - 98, b - 122, 70, 110, G2, 2.4)                     # el ala
    p.caja(cx - 104, b - 130, 82, 10, G5)
    for f in range(3):
        for i in range(2):
            p.ventana(cx - 90 + i * 30, b - 112 + f * 32, 22, 20)
    p.caja(cx - 30, b - 96, 128, 84, G1, 2.4)
    p.poli([(cx - 38, b - 96), (cx - 14, b - 122), (cx + 82, b - 122), (cx + 106, b - 96)], G5, 2.4)
    p.linea((cx - 38, b - 96), (cx + 106, b - 96), 4, p.uno)
    for i in range(4):
        p.ventana(cx - 20 + i * 30, b - 84, 20, 22)
    for i in (0, 3):
        p.ventana(cx - 20 + i * 30, b - 48, 20, 22)
    p.caja(cx + 18, b - 50, 34, 38, G5)
    p.escudo(cx + 34, b - 108, 22)
    p.poli([(cx - 100, b), (cx + 100, b), (cx + 92, b - 12), (cx - 92, b - 12)], G2, 2)    # el patio
    _porteria(p, cx - 78, b - 2, 12, 22, -1)
    for x in (-48, -8, 62):
        p.monito(cx + x, b - 3, .95, p.uno)
    p.vivos.append(('balon', cx + 24, b - 6, 26, 16))
    p.bandera(cx - 96, b - 130, 30)


def _academia_5(p: Pluma, cx, b):
    p.caja(cx - 100, b - 100, 200, 88, G1, 2.6)
    p.caja(cx - 22, b - 140, 44, 40, G2, 2.4)                      # torre del reloj
    p.poli([(cx - 28, b - 140), (cx, b - 156), (cx + 28, b - 140)], G5, 2.4)
    p.elipse(cx, b - 121, 13, 13, P, 2.4)
    p.linea((cx, b - 121), (cx, b - 130), 2)
    p.linea((cx, b - 121), (cx + 7, b - 119), 2)
    p.luz(cx - 9, b - 130, 18, 18)
    p.poli([(cx - 108, b - 100), (cx - 100, b - 114), (cx - 22, b - 114), (cx - 22, b - 100)], G5, 2)
    p.poli([(cx + 108, b - 100), (cx + 100, b - 114), (cx + 22, b - 114), (cx + 22, b - 100)], G5, 2)
    p.poli([(cx - 46, b - 76), (cx, b - 102), (cx + 46, b - 76)], P, 2.4)          # frontón
    p.escudo(cx, b - 87, 20)
    for i in (-38, -13, 13, 38):
        p.caja(cx + i - 4, b - 76, 8, 62, P, 2)
    p.caja(cx - 14, b - 44, 28, 32, G5)
    for lado in (-1, 1):
        for i in range(2):
            x = cx + lado * (58 + i * 24) - 9
            p.ventana(x, b - 88, 18, 26)
            p.ventana(x, b - 50, 18, 26)
    p.caja(cx - 100, b - 58, 56, 5, p.uno, 1)
    p.caja(cx + 44, b - 58, 56, 5, p.uno, 1)
    p.poli([(cx - 104, b), (cx + 104, b), (cx + 96, b - 12), (cx - 96, b - 12)], G2, 2)
    p.caja(cx - 76, b - 16, 20, 14, G4)                            # la estatua del trofeo
    p.poli([(cx - 74, b - 34), (cx - 58, b - 34), (cx - 62, b - 22), (cx - 70, b - 22)], P, 2)
    p.linea((cx - 66, b - 22), (cx - 66, b - 16), 3)
    for x in (-34, 34, 62, 80):
        p.monito(cx + x, b - 3, .95, p.uno)
    p.bandera(cx - 94, b - 114, 34)
    p.bandera(cx + 94, b - 114, 34)


# ════════════════════════════════════════════════════════════ CLÍNICA

def _cruz(p: Pluma, x, y, r):
    p.caja(x - r - 3, y - r - 3, 2 * r + 6, 2 * r + 6, P, 2)
    a = r * .38
    p.poli([(x - a, y - r), (x + a, y - r), (x + a, y - a), (x + r, y - a), (x + r, y + a), (x + a, y + a),
            (x + a, y + r), (x - a, y + r), (x - a, y + a), (x - r, y + a), (x - r, y - a), (x - a, y - a)],
           M.ROJO, 0)
    p.encender(x - r - 3, y - r - 3, 2 * r + 6, 2 * r + 6)


def _ambulancia(p: Pluma, x, b):
    p.poli([(x, b - 6), (x, b - 28), (x + 36, b - 28), (x + 36, b - 20), (x + 48, b - 17), (x + 54, b - 10),
            (x + 54, b - 6)], P, 2)
    p.ventana(x + 37, b - 24, 10, 8, False)
    p.linea((x + 17, b - 24), (x + 17, b - 12), 3.4, M.ROJO)
    p.linea((x + 11, b - 18), (x + 23, b - 18), 3.4, M.ROJO)
    for dx in (12, 42):
        p.elipse(x + dx, b - 5, 6, 6, T, 0)
        p.elipse(x + dx, b - 5, 2.4, 2.4, P, 0)
    p.vivos.append(('sirena', x + 30, b - 31))


def _clinica_1(p: Pluma, cx, b):
    p.poli([(cx - 62, b - 6), (cx - 8, b - 82), (cx + 46, b - 6)], G1, 2.6)
    p.poli([(cx - 8, b - 82), (cx + 46, b - 6), (cx + 76, b - 20), (cx + 24, b - 90)], G3, 2.6)
    p.poli([(cx - 22, b - 6), (cx - 8, b - 46), (cx + 6, b - 6)], G5, 2)
    _cruz(p, cx - 9, b - 62, 8)
    p.linea((cx - 8, b - 82), (cx - 8, b - 92), 2)
    p.linea((cx - 62, b - 6), (cx - 80, b - 2), 1.4)
    p.caja(cx - 78, b - 24, 20, 20, G3)                            # el balde
    p.trazo([(cx - 76, b - 24), (cx - 68, b - 34), (cx - 60, b - 24)], 1.4)
    p.linea((cx + 46, b - 8), (cx + 86, b - 8), 4)
    p.linea((cx + 50, b - 8), (cx + 50, b - 2), 2)
    p.linea((cx + 82, b - 8), (cx + 82, b - 2), 2)
    p.letrero("BOTIQUÍN", cx - 40, b - 108, 88, 20, P, T)


def _clinica_2(p: Pluma, cx, b):
    _casa(p, cx - 54, b - 4, 100, 62, 28)
    _cruz(p, cx - 4, b - 74, 9)
    p.ventana(cx - 44, b - 52, 24, 20)
    p.ventana(cx + 14, b - 52, 22, 20)
    p.letrero("CONSULTORIO", cx - 4, b - 106, 106, 20, P, T)
    p.caja(cx + 58, b - 16, 28, 5, G4)
    p.linea((cx + 62, b - 11), (cx + 62, b - 2), 2)
    p.linea((cx + 82, b - 11), (cx + 82, b - 2), 2)
    p.monito(cx + 72, b - 12, 1.1, p.uno)
    p.arbol(cx - 76, b - 6, 1.1)


def _clinica_3(p: Pluma, cx, b):
    x, w = cx - 82, 132
    p.caja(x, b - 80, w, 78, P, 2.4)
    p.caja(x - 5, b - 90, w + 10, 12, G4)
    p.caja(x, b - 56, w, 6, p.uno, 1)
    _cruz(p, x + w / 2, b - 106, 11)
    for i in range(3):
        p.ventana(x + 8 + i * 42, b - 74, 30, 14)
    p.ventana(x + 8, b - 42, 30, 24)
    p.ventana(x + 92, b - 42, 30, 24)
    p.caja(x + 50, b - 42, 32, 40, G5)
    p.linea((x + 66, b - 42), (x + 66, b - 2), 1.4, P)
    _ambulancia(p, cx + 34, b)


def _clinica_4(p: Pluma, cx, b):
    x, w = cx - 86, 134
    p.caja(x, b - 126, w, 124, G1, 2.6)
    p.caja(x - 5, b - 136, w + 10, 12, G5)
    for f in range(3):
        for i in range(4):
            if f < 2 or i in (0, 3):
                p.ventana(x + 9 + i * 31, b - 116 + f * 36, 23, 22)
    p.caja(x, b - 86, w, 5, p.uno, 1)
    p.caja(cx - 36, b - 40, 34, 38, G5)
    p.poli([(cx - 46, b - 40), (cx + 8, b - 40), (cx + 2, b - 50), (cx - 40, b - 50)], P, 2)
    _cruz(p, x + w / 2, b - 148, 10)
    p.letrero("CENTRO MÉDICO", x + w / 2, b - 86, 126, 18)
    _ambulancia(p, cx + 36, b)


def _clinica_5(p: Pluma, cx, b):
    x, w = cx - 88, 104
    p.caja(cx + 8, b - 82, 80, 80, G2, 2.4)
    for i in range(3):
        p.ventana(cx + 16 + i * 24, b - 72, 18, 24)
        p.ventana(cx + 16 + i * 24, b - 36, 18, 24)
    p.caja(x, b - 122, w, 120, P, 2.6)
    for f in range(4):
        for i in range(4):
            p.ventana(x + 7 + i * 24, b - 115 + f * 25, 20, 19, False)
    p.caja(cx - 52, b - 30, 32, 28, G5)
    p.luz(cx - 50, b - 28, 28, 24)
    _cruz(p, x + w / 2, b - 65, 12)
    p.elipse(x + w / 2 + 6, b - 124, 56, 9, G4, 2.6)                   # el helipuerto
    p.texto("H", x + w / 2 - 34, b - 124, 16, P, 30)
    hx, hy = x + w / 2 + 12, b - 139
    p.elipse(hx, hy, 17, 11, P, 2.4)
    p.ventana(hx - 13, hy - 7, 11, 9, False)
    p.linea((hx + 15, hy - 2), (hx + 40, hy - 6), 4)
    p.linea((hx + 40, hy - 14), (hx + 40, hy + 2), 2.4)
    p.linea((hx, hy - 11), (hx, hy - 17), 2.4)
    p.linea((hx - 10, hy + 13), (hx + 12, hy + 13), 2.4)
    p.vivos.append(('rotor', hx, hy - 17))
    _ambulancia(p, cx + 30, b)


# ════════════════════════════════════════════════════════════ GIMNASIO

def _pesa(p: Pluma, x, y, ancho, r):
    p.linea((x - ancho / 2, y), (x + ancho / 2, y), 3)
    for s in (-1, 1):
        p.elipse(x + s * ancho / 2, y, r * .55, r, G5, 2)
        p.elipse(x + s * (ancho / 2 - r * .7), y, r * .4, r * .7, G3, 1.6)


def _gimnasio_1(p: Pluma, cx, b):
    p.elipse(cx - 46, b - 20, 24, 20, G5, 2.4)
    p.elipse(cx - 46, b - 20, 11, 9, G1, 2)
    p.linea((cx - 4, b - 10), (cx + 56, b - 10), 3.4)
    for x in (cx - 4, cx + 56):
        p.caja(x - 9, b - 24, 18, 22, G3)
        p.linea((x - 9, b - 17), (x + 9, b - 17), 1.2)
    p.linea((cx + 72, b - 2), (cx + 72, b - 86), 5)
    p.linea((cx + 72, b - 84), (cx + 44, b - 84), 4)
    p.trazo([(cx + 48, b - 82), (cx + 52, b - 66), (cx + 46, b - 52), (cx + 50, b - 36)], 2.4)
    p.monito(cx + 18, b - 24, 1.4, p.uno)
    p.linea((cx + 2, b - 62), (cx + 34, b - 62), 3)
    p.elipse(cx + 2, b - 62, 4, 7, G5, 1.6)
    p.elipse(cx + 34, b - 62, 4, 7, G5, 1.6)
    p.arbol(cx - 66, b - 36, 1.1)


def _gimnasio_2(p: Pluma, cx, b):
    p.caja(cx - 72, b - 76, 144, 74, G3, 2)
    p.trama([(cx - 72, b - 76), (cx + 72, b - 76), (cx + 72, b - 2), (cx - 72, b - 2)], 6, .9, G5)
    for x in (cx - 72, cx - 2, cx + 66):
        p.caja(x, b - 76, 6, 74, P, 2)
    p.poli([(cx - 82, b - 74), (cx - 70, b - 94), (cx + 82, b - 90), (cx + 80, b - 74)], G5, 2.4)
    for y in (b - 54, b - 38):
        p.linea((cx - 58, y), (cx - 12, y), 2)
        for i in range(4):
            _pesa(p, cx - 50 + i * 11, y - 4, 6, 5)
    p.caja(cx + 12, b - 20, 44, 6, G5)
    p.linea((cx + 16, b - 14), (cx + 16, b - 2), 2.4)
    p.linea((cx + 52, b - 14), (cx + 52, b - 2), 2.4)
    _pesa(p, cx + 34, b - 34, 44, 11)
    p.letrero("PESAS", cx, b - 108, 66, 20, P, T)


def _gimnasio_3(p: Pluma, cx, b):
    x, w = cx - 80, 160
    p.caja(x, b - 100, w, 98, G1, 2.6)
    p.caja(x - 4, b - 108, w + 8, 10, G5)
    for i in range(3):
        vx = x + 8 + i * 50
        p.caja(vx, b - 84, 44, 50, P, 2)
        p.luz(vx + 2, b - 82, 40, 46)
    p.monito(x + 30, b - 40, 1.2, p.uno)                             # el de la trotadora
    p.linea((x + 18, b - 38), (x + 44, b - 38), 3)
    p.linea((x + 44, b - 38), (x + 46, b - 56), 2)
    _pesa(p, x + 80, b - 58, 30, 8)
    p.monito(x + 80, b - 40, 1.0, p.dos)
    p.elipse(x + 130, b - 50, 9, 12, G4, 2)
    p.linea((x + 130, b - 84), (x + 130, b - 62), 1.6)
    p.caja(x, b - 26, w, 6, p.uno, 1)
    p.caja(cx - 13, b - 20, 26, 18, G5)
    p.letrero("GIMNASIO", cx, b - 124, 100, 22)


def _gimnasio_4(p: Pluma, cx, b):
    boveda = [(cx - 82, b - 76)]
    boveda += [(cx - 82 + i * 16.4, b - 76 - math.sin(math.pi * i / 10) * 48) for i in range(1, 10)]
    boveda += [(cx + 82, b - 76)]
    p.poli(boveda, G3, 2.6)
    for i in (2, 4, 6, 8):
        p.linea((cx - 82 + i * 16.4, b - 76), boveda[i], 1.6)
    p.caja(cx - 82, b - 76, 164, 74, G1, 2.6)
    for i in range(5):
        p.ventana(cx - 74 + i * 31, b - 66, 24, 34)
    p.caja(cx - 82, b - 26, 164, 5, p.uno, 1)
    p.caja(cx - 15, b - 21, 30, 19, G5)
    p.elipse(cx, b - 98, 15, 15, P, 2.4)
    _pesa(p, cx, b - 98, 18, 7)
    p.letrero("GYM DEL CLUB", cx, b - 140, 112, 20)
    p.monito(cx - 66, b - 2, 1.0, p.uno)
    p.monito(cx + 66, b - 2, 1.0, p.uno)


def _gimnasio_5(p: Pluma, cx, b):
    domo = [(cx - 84, b - 68)]
    domo += [(cx - 84 + i * 14, b - 68 - math.sin(math.pi * i / 12) ** .8 * 72) for i in range(1, 12)]
    domo += [(cx + 84, b - 68)]
    p.poli(domo, P, 2.6)
    for i in (2, 4, 6, 8, 10):
        p.trazo([(cx - 84 + i * 14, b - 68), (cx - 84 + i * 14, domo[i][1])], 1.3, G4)
    for y in (b - 92, b - 116):
        ancho = 72 if y == b - 92 else 56
        p.linea((cx - ancho, y), (cx + ancho, y), 1.3, G4)
    p.luz(cx - 40, b - 110, 80, 26)
    p.caja(cx - 84, b - 68, 168, 42, G1, 2.6)
    for i in range(6):
        p.ventana(cx - 76 + i * 26, b - 62, 20, 28)
    p.caja(cx - 84, b - 30, 168, 5, p.uno, 1)
    p.poli([(cx - 80, b - 2), (cx + 80, b - 2), (cx + 70, b - 22), (cx - 70, b - 22)], AGUA, 2.4)   # la piscina
    for y in (b - 16, b - 9):
        p.trazo([(cx - 66 + i * 11, y + (3 if i % 2 else 0)) for i in range(13)], 1.4, P)
    p.monito(cx - 30, b - 8, .8, p.uno)
    p.escudo(cx, b - 143, 22)
    p.vivos.append(('vapor', cx + 52, b - 122))


# ════════════════════════════════════════════════════════════ TIENDA Y MUSEO

def _toldo(p: Pluma, x0, x1, y, alto=14):
    n = max(3, int((x1 - x0) / 18))
    ancho = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * ancho
        color = p.uno if i % 2 else p.dos
        p.poli([(x + 4, y), (x + ancho + 4, y), (x + ancho, y + alto), (x, y + alto)], color, 1.4)
        p.elipse(x + ancho / 2, y + alto, ancho / 2, 4, color, 1.4)


def _tienda_1(p: Pluma, cx, b):
    p.linea((cx - 66, b - 112), (cx + 26, b - 112), 2)
    p.linea((cx - 66, b - 112), (cx - 66, b - 4), 3)
    p.linea((cx + 26, b - 112), (cx + 26, b - 4), 3)
    for i in range(3):
        p.camiseta(cx - 46 + i * 27, b - 96, 1.25)
    p.caja(cx - 66, b - 52, 92, 30, G1, 2.4)
    p.letrero("A LA ORDEN", cx - 20, b - 37, 88, 18, P, T)
    for x in (cx - 52, cx + 12):
        p.elipse(x, b - 12, 12, 12, P, 2.6)
        p.elipse(x, b - 12, 3, 3, T, 0)
    p.linea((cx + 58, b - 2), (cx + 58, b - 100), 2.6)                # la sombrilla
    p.poli([(cx + 26, b - 88), (cx + 58, b - 118), (cx + 90, b - 88)], p.uno, 2)
    p.poli([(cx + 46, b - 88), (cx + 58, b - 118), (cx + 70, b - 88)], p.dos, 1.4)
    p.monito(cx + 70, b - 4, 1.3, G3)


def _tienda_2(p: Pluma, cx, b):
    x, w = cx - 64, 128
    p.caja(x, b - 100, w, 98, G1, 2.4)
    p.caja(x - 4, b - 110, w + 8, 12, G5)
    p.letrero("TIENDITA", cx, b - 124, 92, 22, P, T)
    p.escudo(cx, b - 84, 26)
    _toldo(p, x - 2, x + w - 2, b - 68)
    p.caja(x + 10, b - 48, 60, 40, P, 2)
    p.luz(x + 12, b - 46, 56, 36)
    p.camiseta(x + 26, b - 28, 1.1)
    p.camiseta(x + 54, b - 28, 1.1)
    p.caja(x + 84, b - 48, 30, 46, G5)
    p.monito(cx + 78, b - 4, 1.2, p.uno)


def _tienda_3(p: Pluma, cx, b):
    x, w = cx - 84, 168
    p.caja(x, b - 122, w, 120, G1, 2.6)
    p.caja(x - 4, b - 132, w + 8, 12, G5)
    p.letrero("TIENDA OFICIAL", cx, b - 148, 134, 22)
    p.escudo(cx, b - 100, 34)
    for i in (-1, 1):
        p.ventana(cx + i * 54 - 16, b - 112, 32, 24)
    _toldo(p, x, x + w - 4, b - 80, 12)
    for vx in (x + 8, x + 104):
        p.caja(vx, b - 62, 56, 54, P, 2.4)
        p.luz(vx + 2, b - 60, 52, 50)
        for i in range(2):
            p.camiseta(vx + 16 + i * 26, b - 40, 1.15)
            p.linea((vx + 16 + i * 26, b - 28), (vx + 16 + i * 26, b - 10), 2)
    p.caja(cx - 14, b - 56, 28, 54, G5)
    p.linea((cx, b - 56), (cx, b - 2), 1.4, P)


def _tienda_4(p: Pluma, cx, b):
    x, w = cx - 88, 176
    p.caja(x, b - 156, w, 154, G1, 2.6)
    p.caja(x - 4, b - 166, w + 8, 12, G5)
    p.letrero("MUSEO", cx, b - 182, 80, 22, P, T)
    for i in range(3):
        vx = x + 12 + i * 54
        p.elipse(vx + 22, b - 130, 22, 14, P, 2)
        p.caja(vx, b - 130, 44, 42, P, 2)
        p.luz(vx + 2, b - 128, 40, 38)
    for vx in (x + 34, x + 142):
        p.camiseta(vx, b - 108, 1.3)
    p.poli([(cx - 12, b - 126), (cx + 12, b - 126), (cx + 6, b - 108), (cx - 6, b - 108)], G3, 2)   # la copa
    p.linea((cx, b - 108), (cx, b - 98), 4)
    p.linea((cx - 9, b - 96), (cx + 9, b - 96), 4)
    p.caja(x, b - 82, w, 16, T, 0)
    p.texto("TIENDA OFICIAL", cx, b - 74, 14, P, 150)
    p.encender(x, b - 82, w, 16)
    for vx in (x + 8, x + 112):
        p.caja(vx, b - 58, 56, 50, P, 2.4)
        p.luz(vx + 2, b - 56, 52, 46)
        p.camiseta(vx + 18, b - 36, 1.15)
        p.camiseta(vx + 42, b - 36, 1.15)
    p.caja(cx - 16, b - 52, 32, 50, G5)
    p.escudo(cx, b - 40, 22)


def _tienda_5(p: Pluma, cx, b):
    x = cx - 92
    p.caja(x, b - 8, 184, 8, G3)
    p.caja(x + 6, b - 16, 172, 8, G2)
    p.caja(x + 10, b - 108, 164, 92, G1, 2.6)
    for i in range(6):
        vx = x + 18 + i * 30
        p.caja(vx, b - 108, 11, 92, P, 2)
        p.linea((vx + 5.5, b - 104), (vx + 5.5, b - 20), .8, G4)
        if i < 5:
            p.luz(vx + 13, b - 90, 15, 68)
    p.caja(x + 2, b - 124, 180, 18, P, 2.4)
    p.texto("TEMPLO DEL HINCHA", cx, b - 115, 14, T, 170)
    p.poli([(x + 2, b - 124), (cx, b - 162), (x + 182, b - 124)], P, 2.8)
    p.escudo(cx, b - 138, 26)
    p.elipse(cx, b - 182, 20, 20, P, 2.8)                             # el balón gigante
    p.poli([(cx, b - 192), (cx + 9, b - 185), (cx + 6, b - 175), (cx - 6, b - 175), (cx - 9, b - 185)], T, 0)
    for a in (-90, -18, 54, 126, 198):
        r = math.radians(a)
        p.linea((cx + 9 * math.cos(r), b - 182 + 9 * math.sin(r)), (cx + 19 * math.cos(r), b - 182 + 19 * math.sin(r)), 1.6)
    for vx in (x + 40, x + 130):
        p.poli([(vx, b - 100), (vx + 16, b - 100), (vx + 16, b - 52), (vx + 8, b - 60), (vx, b - 52)], p.uno, 1.6)
        p.caja(vx + 5, b - 100, 6, 38, p.dos, 0)
    p.camiseta(cx - 30, b - 36, 1.4)
    p.camiseta(cx + 30, b - 36, 1.4)
    p.bandera(x + 6, b - 124, 46)
    p.bandera(x + 178, b - 124, 46)


# ════════════════════════════════════════════════════════════ OJEADORES

def _ojeador_1(p: Pluma, cx, b):
    p.caja(cx - 30, b - 30, 34, 28, G3)
    p.linea((cx - 30, b - 30), (cx + 4, b - 2), 1.4)
    p.linea((cx + 4, b - 30), (cx - 30, b - 2), 1.4)
    p.linea((cx - 14, b - 30), (cx + 8, b - 30), 5)                    # el señor, sentado
    p.linea((cx + 8, b - 30), (cx + 12, b - 4), 5)
    p.caja(cx - 24, b - 58, 16, 28, p.uno, 2)
    p.elipse(cx - 16, b - 68, 10, 10, P, 2.2)
    p.poli([(cx - 28, b - 73), (cx - 4, b - 73), (cx - 8, b - 84), (cx - 22, b - 82)], G5, 2)
    p.linea((cx - 14, b - 52), (cx + 2, b - 62), 3.4)
    p.caja(cx - 10, b - 72, 20, 8, T, 0)
    p.elipse(cx + 12, b - 68, 4, 5, G3, 2)
    p.caja(cx + 34, b - 16, 24, 14, P, 2)                             # la libreta
    p.linea((cx + 38, b - 11), (cx + 54, b - 11), 1.2)
    p.linea((cx + 38, b - 7), (cx + 50, b - 7), 1.2)
    p.linea((cx - 56, b - 2), (cx - 56, b - 96), 2.4)
    p.poli([(cx - 84, b - 84), (cx - 56, b - 108), (cx - 24, b - 92)], G2, 2.2)
    p.arbol(cx + 70, b - 14, 1.3)


def _ojeador_2(p: Pluma, cx, b):
    for s in (-1, 1):
        p.linea((cx + s * 46, b - 2), (cx + s * 30, b - 96), 5)
    for i in range(3):
        y = b - 8 - i * 29
        a, c = 45 - i * 5, 45 - (i + 1) * 5
        p.linea((cx - a, y), (cx + c, y - 27), 2)
        p.linea((cx + a, y), (cx - c, y - 27), 2)
    p.caja(cx - 48, b - 108, 96, 12, G4)
    for i in range(7):
        p.linea((cx - 44 + i * 14.6, b - 108), (cx - 44 + i * 14.6, b - 126), 2)
    p.linea((cx - 46, b - 126), (cx + 46, b - 126), 3)
    p.monito(cx - 6, b - 108, 1.6, p.uno)
    p.caja(cx - 3, b - 147, 16, 7, T, 0)
    for s in (-1, 1):
        p.linea((cx + s * 40, b - 126), (cx + s * 40, b - 164), 3)
    p.poli([(cx - 58, b - 160), (cx, b - 190), (cx + 58, b - 160)], G5, 2.4)
    p.bandera(cx, b - 190, 24)
    for i in range(7):
        p.linea((cx + 46, b - 2 - i * 15), (cx + 62, b - 2 - i * 15), 2)
    p.linea((cx + 62, b - 2), (cx + 62, b - 96), 2)


def _antena(p: Pluma, x, y, alto):
    p.linea((x, y), (x, y - alto), 2.4)
    for i, ancho in enumerate((12, 9, 6)):
        p.linea((x - ancho, y - alto * .55 - i * alto * .18), (x + ancho, y - alto * .55 - i * alto * .18), 1.8)
    p.vivos.append(('baliza', x, y - alto - 2))


def _ojeador_3(p: Pluma, cx, b):
    x = cx - 68
    p.caja(x, b - 98, 136, 96, G1, 2.4)
    p.poli([(x - 8, b - 98), (x + 8, b - 116), (x + 128, b - 116), (x + 144, b - 98)], G5, 2.4)
    p.caja(x + 12, b - 82, 70, 46, P, 2.4)                             # la pared con el mapa
    for pts in (((x + 20, b - 72), (x + 34, b - 76), (x + 40, b - 60), (x + 30, b - 46), (x + 22, b - 58)),
                ((x + 52, b - 74), (x + 72, b - 70), (x + 68, b - 56), (x + 74, b - 44), (x + 54, b - 50))):
        p.poli(list(pts), G3, 1.4)
    for px, py in ((28, 66), (34, 54), (60, 62), (66, 48)):
        p.elipse(x + px, b - py, 2.6, 2.6, M.ROJO, 0)
    p.trazo([(x + 28, b - 66), (x + 60, b - 62), (x + 34, b - 54), (x + 66, b - 48)], .8)
    p.caja(x + 96, b - 46, 26, 44, G5)
    p.ventana(x + 96, b - 82, 26, 22)
    p.luz(x + 14, b - 80, 66, 42)
    p.letrero("OJEADORES", cx - 22, b - 132, 100, 20, P, T)
    _antena(p, x + 118, b - 116, 48)


def _parabolica(p: Pluma, x, y, r):
    p.linea((x, y), (x, y - r * .8), 4)
    cuenco = [(x - r + i * r / 5, y - r * .8 - r * .5 + math.sin(math.pi * i / 10) * r * .55 - i * r * .05)
              for i in range(11)]
    p.poli(cuenco, P, 2.6)
    p.linea((x, y - r * .9), (x - r * .25, y - r * 1.75), 1.8)
    p.elipse(x - r * .25, y - r * 1.75, 3, 3, T, 0)


def _ojeador_4(p: Pluma, cx, b):
    x = cx - 56
    p.caja(x, b - 146, 112, 144, G2, 2.6)
    p.caja(x - 5, b - 156, 122, 12, G5)
    for f in range(3):
        for i in range(3):
            if f < 2 or i != 1:
                p.ventana(x + 10 + i * 34, b - 136 + f * 40, 26, 26)
    p.caja(x, b - 100, 112, 5, p.uno, 1)
    p.caja(cx - 14, b - 50, 28, 48, G5)
    p.escudo(cx, b - 64, 18)
    _parabolica(p, x + 34, b - 156, 30)
    _antena(p, x + 94, b - 156, 46)
    p.monito(cx - 74, b - 4, 1.15, p.uno)


def _ojeador_5(p: Pluma, cx, b):
    p.poli([(cx - 70, b - 2), (cx - 62, b - 42), (cx + 62, b - 42), (cx + 70, b - 2)], G2, 2.6)
    for i in range(5):
        p.ventana(cx - 54 + i * 23, b - 34, 17, 22)
    torre = [(cx - 34, b - 42), (cx - 26, b - 164), (cx + 26, b - 164), (cx + 34, b - 42)]
    p.poli(torre, G1, 2.6)
    for f in range(7):
        y = b - 160 + f * 17
        p.ventana(cx - 20, y, 40, 11)
    p.elipse(cx, b - 172, 44, 12, P, 2.6)
    p.caja(cx - 44, b - 186, 88, 14, G5)
    p.luz(cx - 40, b - 182, 80, 7)
    p.elipse(cx, b - 205, 19, 19, P, 2.6)                             # el globo
    p.elipse(cx, b - 205, 8, 19, None, 1.4)
    p.linea((cx - 19, b - 205), (cx + 19, b - 205), 1.4)
    p.linea((cx, b - 224), (cx, b - 232), 2)
    p.vivos.append(('radar', cx, b - 205))
    p.vivos.append(('baliza', cx, b - 234))
    _antena(p, cx + 36, b - 186, 30)
    p.escudo(cx - 56, b - 60, 26)
    p.monito(cx + 76, b - 4, 1.15, p.uno)


DIBUJOS = {
    'estadio': (_estadio_1, _estadio_2, _estadio_3, _estadio_4, _estadio_5),
    'entrenamiento': (_campo_1, _campo_2, _campo_3, _campo_4, _campo_5),
    'academia': (_academia_1, _academia_2, _academia_3, _academia_4, _academia_5),
    'clinica': (_clinica_1, _clinica_2, _clinica_3, _clinica_4, _clinica_5),
    'gimnasio': (_gimnasio_1, _gimnasio_2, _gimnasio_3, _gimnasio_4, _gimnasio_5),
    'tienda': (_tienda_1, _tienda_2, _tienda_3, _tienda_4, _tienda_5),
    'ojeadores': (_ojeador_1, _ojeador_2, _ojeador_3, _ojeador_4, _ojeador_5),
}


def _dibujos() -> dict:
    from alpha_football.ui import ciudad_edificios as E
    return {**DIBUJOS, **E.DIBUJOS}


def _luz_de_lado(s: pygame.Surface) -> None:
    """Claro a la izquierda y algo más oscuro a la derecha y abajo: da volumen sin tocar la tinta."""
    velo = pygame.Surface((8, 2))
    for x in range(8):
        v = 255 - max(0, x - 3) * 9
        velo.set_at((x, 0), (v, v, min(255, v + 6)))
        velo.set_at((x, 1), (v - 16, v - 16, v - 6))
    s.blit(pygame.transform.smoothscale(velo, s.get_size()), (0, 0), special_flags=pygame.BLEND_RGB_MULT)


def _sombra(s: pygame.Surface, base: int, fuerza: int) -> tuple:
    """La sombra que echa el dibujo en el suelo, hacia atrás y a la derecha: (superficie, dy de su borde de abajo)."""
    w, h = s.get_size()
    alto = max(4, int(base * .3))
    chata = pygame.transform.smoothscale(s.subsurface((0, 0, w, max(1, min(h, base)))), (w, alto))
    chata = pygame.mask.from_surface(chata, 90).to_surface(setcolor=(18, 22, 54, fuerza), unsetcolor=(0, 0, 0, 0))
    salida = pygame.Surface((w + alto, alto), pygame.SRCALPHA)
    for y in range(alto):
        salida.blit(chata, (int((alto - y) * .8), y), (0, y, w, 1))
    return salida, alto


def sprite(k: str, nivel: int, equipo, uno: tuple, dos: tuple, escala: float = 1.0, hora: str = 'dia', ramas: str = '',
           hoja: tuple = PASTO, letras: bool = True) -> dict:
    """El edificio pintado: {'img', 'sombra', 'dx', 'dy' (esquina respecto a su centro y su piso), 'vivos'}."""
    clave = ('ciudad_sprite', k, nivel, getattr(equipo, 'nombre', ''), uno, dos, escala, hora, ramas, hoja, letras)
    hecho = _SPRITES.get(clave)
    if hecho:
        return hecho
    mw, alto = TAMANOS[k]
    w, h, piso = 2 * mw + 90, alto + 60, alto + 44
    s = pygame.Surface((int(w * K * escala), int(h * K * escala)), pygame.SRCALPHA)
    p = Pluma(s, uno, dos, equipo, random.Random(f"ciudad|{k}|{nivel}"), k, K * escala, escala, hoja)
    p.sin_letras = not letras
    if hora in ('noche', 'atardecer'):
        p.brillo = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    from alpha_football.ui import ciudad_edificios as E
    try:
        _dibujos()[k][max(1, min(5, nivel)) - 1](p, w / 2, piso)
        for letra in sorted(set(ramas)):
            E.especialidad(p, k, letra, w / 2, piso, ramas.count(letra) > 1)
    except Exception as e:
        logger.error(f"ciudad: no se pudo dibujar {k} {nivel}: {e}", exc_info=True)
    _luz_de_lado(s)
    if TINTES[hora]:
        s.fill((*TINTES[hora], 255), special_flags=pygame.BLEND_RGBA_MULT)
    if p.brillo is not None:
        s.blit(p.brillo, (0, 0))
    s = pygame.transform.smoothscale(s, (int(w * escala), int(h * escala)))
    usado = s.get_bounding_rect() if s.get_bounding_rect().w else pygame.Rect(0, 0, 2, 2)
    img = s.subsurface(usado).copy()
    base = max(4, int(piso * escala) - usado.y)
    sombra, alto_s = _sombra(img, base, 60 if hora == 'noche' else 88)
    vivos = [(v[0], (v[1] - w / 2) * escala, (v[2] - piso) * escala, *v[3:]) for v in p.vivos]
    if len(_SPRITES) > 120:
        for vieja in list(_SPRITES)[:40]:
            _SPRITES.pop(vieja, None)
    _SPRITES[clave] = hecho = {
        'img': img.convert_alpha() if pygame.display.get_surface() else img,
        'sombra': sombra.convert_alpha() if pygame.display.get_surface() else sombra,
        'dx': usado.x - w * escala / 2, 'dy': usado.y - piso * escala, 'alto_sombra': alto_s, 'vivos': vivos, 'escala': escala}
    return hecho


_SPRITES: dict = {}


def miniatura(k: str, nivel: int, equipo, uno: tuple, dos: tuple, tam: tuple, ramas: str = '') -> pygame.Surface:
    """El edificio solo, a ese nivel, ajustado a `tam` (para comparar antes y después)."""
    def crear():
        img = sprite(k, nivel, equipo, uno, dos, 1.25 if tam[1] > 200 else 1.0, 'dia', ramas, letras=False)['img']
        f = min(tam[0] / img.get_width(), tam[1] / img.get_height(), 1.0)
        return pygame.transform.smoothscale(img, (max(1, int(img.get_width() * f)), max(1, int(img.get_height() * f))))
    clave = (k, nivel, getattr(equipo, 'nombre', ''), uno, dos, tam, ramas)
    if clave not in _MINIS:
        if len(_MINIS) > 120:
            _MINIS.clear()
        _MINIS[clave] = crear()
    return _MINIS[clave]


_MINIS: dict = {}
