# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — las diez instalaciones en volumen, por nivel y especialidad, y lo que las rodea.

`LOTES` dice dónde queda cada una; `armar` devuelve sus sólidos, su suelo y lo que se anima. Los muros van en materiales neutros
(piedra, concreto, vidrio, ladrillo claro) y los techos, toldos, sillas y franjas, en los dos colores del club (`Paleta`).
"""
from __future__ import annotations

import colorsys
import math
import random

from alpha_football.ui.ciudad_volumen import (Solido, adorno, arbol, boveda, brillo, caja, cara, cilindro, cupula, dos_aguas, en_cara, esfera,
                                              mezcla, panel, pared, planta, prisma)

# centro, ancho y fondo de cada lote
LOTES = {
    'estadio': (0, 21, 48, 36), 'plaza': (0, -10, 26, 16), 'entrenamiento': (-48, -27, 32, 26), 'academia': (-46, 1, 26, 19),
    'residencia': (-46, 28, 24, 18), 'ojeadores': (46, 33, 20, 14), 'analisis': (46, 13, 20, 14), 'clinica': (46, -7, 24, 15),
    'gimnasio': (46, -30, 27, 18), 'tienda': (0, -34, 30, 14),
}
ALTOS = {'estadio': (4, 9, 14, 17, 20), 'plaza': (3, 4, 7, 6, 7), 'entrenamiento': (3, 4, 5, 6, 7), 'academia': (6, 8, 11, 11, 18),
         'residencia': (6, 6, 9, 14, 18), 'ojeadores': (3, 11, 8, 14, 16), 'analisis': (4, 5, 7, 10, 13), 'clinica': (6, 5, 7, 9, 12),
         'gimnasio': (4, 5, 7, 10, 10), 'tienda': (4, 5, 7, 9, 14)}

TINTES = {'amanecer': (1.0, .9, .86), 'dia': (1, 1, 1), 'atardecer': (1.0, .84, .72), 'noche': (.42, .46, .72)}
HOJAS = {'primavera': (104, 178, 82), 'verano': (66, 146, 76), 'otoño': (222, 138, 58), 'invierno': (140, 168, 150)}
CESPED = {'primavera': (136, 200, 104), 'verano': (124, 190, 98), 'otoño': (170, 184, 98), 'invierno': (164, 192, 160)}
BLANCO, NEGRO = (250, 250, 248), (54, 56, 66)


def _lum(c) -> float:
    return c[0] * .299 + c[1] * .587 + c[2] * .114


def distancia(a, b) -> float:
    """Qué tan distintos se ven dos colores (0 a ~760)."""
    r = (a[0] + b[0]) / 2
    return math.sqrt((2 + r / 256) * (a[0] - b[0]) ** 2 + 4 * (a[1] - b[1]) ** 2 + (2 + (255 - r) / 256) * (a[2] - b[2]) ** 2)


def _visible(c) -> tuple:
    """El color del club, lo justo de ajustado para que no se pierda entre el pasto, el asfalto o la tinta."""
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c[:3]))
    if v < .3:                                              # negros y azules noche: se aclaran para que se lean las aristas
        v = .3 + v * .25
        s = min(s, .8)
    elif .2 < h < .45 and s > .25:                          # verdes: más hondos que el pasto
        v = min(v, .5)
        s = max(s, .78)
    elif s < .25 and v < .56:                               # grises de asfalto: más claros que la calle
        v = .62
    elif s > .5:
        v = min(v, .94)
    return tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, s, v))


def colores_club(uno, dos) -> tuple:
    """(fuerte, claro): el que viste los techos y el que los acompaña. Siempre se distinguen entre sí."""
    a, b = _visible(uno), _visible(dos)
    palido = lambda c: _lum(c) > 214
    if palido(a) and not palido(b):                         # un club de blanco: el techo lo pone el otro color
        a, b = b, a
    if palido(a) and palido(b):
        a = mezcla(a, (96, 108, 132), .62)
    if distancia(a, b) < 170:
        b = BLANCO if _lum(a) < 165 else NEGRO
    return a, b


class Paleta:
    """Los colores de la ciudad a esa hora, en esa estación y con ese clima."""

    def __init__(self, uno, dos, hora='dia', estacion='verano', clima='sol'):
        self.hora, self.estacion, self.clima = hora, estacion, clima
        self.noche = hora == 'noche'
        k = TINTES[hora]
        g = (.86, .88, .93) if clima in ('lluvia', 'nieve') else (1, 1, 1)
        self.k = tuple(a * b for a, b in zip(k, g))
        self.nieve = clima == 'nieve'
        fuerte, claro = colores_club(uno, dos)
        self.crudos = {'fuerte': fuerte, 'claro': claro}
        base = {
            'fuerte': fuerte, 'claro': claro, 'piedra': (226, 218, 204), 'concreto': (206, 206, 208), 'gris': (168, 172, 180),
            'ladrillo': (216, 178, 148), 'crema': (240, 228, 204), 'blanco': (246, 246, 244), 'losa': (216, 209, 196), 'arena': (236, 216, 176),
            'tierra': (196, 158, 110), 'madera': (176, 122, 74), 'madera2': (142, 94, 58), 'metal': (188, 194, 204), 'oscuro': (58, 64, 80),
            'vidrio': (134, 186, 212), 'vidrio2': (92, 142, 176), 'agua': (86, 184, 226), 'agua2': (150, 218, 242), 'asfalto': (92, 97, 108),
            'anden': (214, 207, 192), 'raya': (250, 246, 232), 'cancha': (92, 172, 82), 'cancha2': (112, 190, 96), 'pasto': CESPED[estacion],
            'pasto2': mezcla(CESPED[estacion], (255, 255, 190), .16), 'hoja': HOJAS[estacion], 'hoja2': mezcla(HOJAS[estacion], (255, 255, 180), .3),
            'tronco': (122, 80, 52), 'cruz': (214, 34, 52), 'oro': (240, 186, 62), 'amarillo': (252, 206, 64), 'naranja': (246, 142, 52),
            'hielo': (196, 234, 248), 'tela': (232, 214, 172), 'pizarra': (46, 92, 78), 'barro': (164, 122, 84), 'seto': mezcla(HOJAS['verano'], (20, 70, 50), .3),
            'flor': (250, 150, 180), 'crudo': (214, 200, 178), 'crudo2': (196, 182, 160), 'andamio': (150, 158, 172), 'cinta': (252, 206, 64),
        }
        if self.nieve or estacion == 'invierno':
            f = .72 if self.nieve else .2
            for c in ('pasto', 'pasto2', 'seto', 'hoja', 'hoja2'):
                base[c] = mezcla(base[c], (246, 250, 255), f if c != 'hoja' else f * .7)
            if self.nieve:
                for c in ('cancha', 'cancha2', 'losa', 'arena', 'tierra', 'anden'):
                    base[c] = mezcla(base[c], (246, 250, 255), .4)
        self.c = {n: self.tono(v) for n, v in base.items()}
        self.c['luz'] = (255, 222, 132)                     # lo encendido no se oscurece con la noche
        if self.noche:
            self.c['agua2'], self.c['raya'] = self.tono((190, 236, 255)), self.tono((255, 255, 255))

    def tono(self, c) -> tuple:
        k = self.k
        return (min(255, round(c[0] * k[0])), min(255, round(c[1] * k[1])), min(255, round(c[2] * k[2])))

    def __getitem__(self, n) -> tuple:
        return self.c[n] if isinstance(n, str) else n

    def techo(self, n) -> tuple:
        """Un techo: con nieve queda casi blanco, con el color asomando."""
        c = self[n]
        return mezcla(c, self.tono((250, 252, 255)), .62) if self.nieve else c


ESCUDO = ((.0, 1.0), (.0, .45), (.5, 0), (1, .45), (1, 1))


class Taller:
    """Arma un lote. Las medidas son respecto al centro del lote."""

    def __init__(self, k: str, nivel: int, pal: Paleta):
        self.x, self.y, self.w, self.d = LOTES[k]
        self.k, self.nivel, self.p = k, nivel, pal
        self.s: list = []                                   # sólidos
        self.suelo: list = []                               # (puntos, color, tinta, desde)
        self.vivos: list = []                               # (qué, x, y, z, …)
        self.puertas: list = []                             # (x, y) en el suelo, delante de cada puerta al sur
        self.bancas: list = []                              # (x, y, hacia dónde mira)
        self.azar = random.Random(f"{k}|{nivel}")

    # ---- suelo
    def piso(self, x, y, w, d, color, tinta=0.0, desde=0.0):
        self.suelo.append(([(a, b, 0) for a, b in planta(self.x + x, self.y + y, w, d)], self.p[color], tinta, desde))

    def raya(self, pts, ancho=.22, color='raya', cerrar=False):
        q = [(self.x + a, self.y + b, 0) for a, b in pts]
        for a, b in zip(q, q[1:] + (q[:1] if cerrar else [])):
            self.suelo.append(([a, b], self.p[color], ancho, 0))

    def redondo(self, x, y, r, color, tinta=0.0, n=16):
        self.suelo.append(([(self.x + x + r * math.cos(i * 2 * math.pi / n), self.y + y + r * math.sin(i * 2 * math.pi / n), 0) for i in range(n)],
                           self.p[color], tinta, 0))

    def cancha(self, x, y, w, d, arcos=True, tierra=False):
        a, b = ('tierra', 'arena') if tierra else ('cancha', 'cancha2')
        self.piso(x, y, w + 1.6, d + 1.6, a, 1)
        for i in range(0, 8, 2):
            self.piso(x - w / 2 + w / 16 * (2 * i + 1), y, w / 8, d, b)
        ancho = .2
        if not tierra:
            self.raya([(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)], ancho, cerrar=True)
            self.raya([(x, y - d / 2), (x, y + d / 2)], ancho)
            r = min(w, d) * .16
            self.raya([(x + r * math.cos(i * math.pi / 7), y + r * math.sin(i * math.pi / 7)) for i in range(14)], ancho, cerrar=True)
            for s in (-1, 1):
                e = x + s * w / 2
                self.raya([(e, y - d * .3), (e - s * w * .14, y - d * .3), (e - s * w * .14, y + d * .3), (e, y + d * .3)], ancho)
                self.raya([(e, y - d * .16), (e - s * w * .05, y - d * .16), (e - s * w * .05, y + d * .16), (e, y + d * .16)], ancho)
        if arcos:
            for s in (-1, 1):
                self.arco(x + s * (w / 2 + .15), y, min(5.0, d * .3), s, 'madera' if tierra else 'blanco')

    def arco(self, x, y, ancho, s, color='blanco'):
        """Un arco con su red."""
        X, Y, c, red = self.x + x, self.y + y, self.p[color], self.p['gris']
        rayas = [(0, 0, 0, 1, c, .2), (1, 0, 1, 1, c, .2), (0, 1, 1, 1, c, .2)]
        if color == 'blanco':
            rayas = [(i / 8, 0, i / 8, 1, red, .03) for i in range(1, 8)] + [(0, i / 4, 1, i / 4, red, .03) for i in range(1, 4)] + rayas
        self.s.append(panel((X, Y - ancho / 2), (X, Y + ancho / 2), 0, 2.7, rayas))

    # ---- adornos de pared
    def _ventanas(self, q, largo, pisos, abajo=.0, cada=2.9, corrido=False, alto_piso=None) -> list:
        """Filas de ventanas en una pared; de noche, unas con la luz prendida."""
        p, salida = self.p, []
        cols = max(1, round((largo - .8) / cada))
        for f in range(pisos):
            w0, w1 = abajo + (1 - abajo) * (f + .3) / pisos, abajo + (1 - abajo) * (f + .8) / pisos
            if corrido:
                salida.append(adorno(q, ((.05, w0), (.95, w0), (.95, w1), (.05, w1)), p['luz'] if p.noche and self.azar.random() < .7 else p['vidrio'], 1))
                for i in range(1, cols):
                    salida.append(adorno(q, ((.05 + .9 * i / cols, w0), (.05 + .9 * i / cols, w1)), None, .5, 9))
                continue
            for i in range(cols):
                a, b = (i + .2) / cols, (i + .8) / cols
                prendida = p.noche and self.azar.random() < .55
                salida.append(adorno(q, ((a, w0), (b, w0), (b, w1), (a, w1)), p['luz'] if prendida else p['vidrio'], 1))
                if not prendida:
                    salida.append(adorno(q, ((a, w0), (a + (b - a) * .55, w0), (a, w0 + (w1 - w0) * .8)), p['vidrio2'], 0, 11))
        return salida

    @staticmethod
    def _sin_choque(vent, q, largo, u, m, z0, z1) -> list:
        """Las ventanas que no pisan lo que va en esa parte de la pared (y sin ventana tampoco hay reflejo)."""
        salida, fuera = [], False
        for v in vent:
            if len(v[0]) != 3:
                us = [((p[0] - q[0][0]) * (q[1][0] - q[0][0]) + (p[1] - q[0][1]) * (q[1][1] - q[0][1])) / largo ** 2 for p in v[0]]
                zs = [p[2] for p in v[0]]
                fuera = len(v[0]) == 4 and max(us) - min(us) < .85 and min(us) < u + m / largo and max(us) > u - m / largo and min(zs) < z1 and max(zs) > z0
            if not fuera:
                salida.append(v)
        return salida

    def _puerta(self, q, largo, alto, u=.5, ancho=1.8, color='oscuro', doble=True) -> list:
        a, h = ancho / 2 / largo, min(.94, 2.7 / alto)
        r = [adorno(q, ((u - a * 1.18, 0), (u + a * 1.18, 0), (u + a * 1.18, h * 1.07), (u - a * 1.18, h * 1.07)), self.p['blanco'], 1),
             adorno(q, ((u - a, 0), (u + a, 0), (u + a, h), (u - a, h)), self.p['luz'] if self.p.noche else self.p[color], 1)]
        if doble:
            r.append(adorno(q, ((u, 0), (u, h)), None, .6, 9))
        return r

    def _escudo(self, q, largo, alto, u=.5, w=.7, tam=2.0) -> list:
        """El escudo del club, sencillo: mitad y mitad."""
        a, h = tam / largo / 2, tam * 1.1 / alto / 2
        pt = lambda x, y: (u - a + 2 * a * x, w - h + 2 * h * y)
        return [adorno(q, [pt(x, y) for x, y in ESCUDO], self.p['claro'], 1.6),
                adorno(q, [pt(x, y) for x, y in ((0, 1), (0, .45), (.5, 0), (.5, 1))], self.p['fuerte'], 0),
                adorno(q, [pt(x, y) for x, y in ESCUDO], None, 1)]

    def _franja(self, q, w0, w1, color, borde=.6) -> list:
        return [adorno(q, ((0, w0), (1, w0), (1, w1), (0, w1)), self.p[color], borde)]

    # ---- cuerpos
    def edificio(self, x, y, w, d, z, h, muro='piedra', pisos=1, techo=None, puerta=None, escudo=None, franja=None, corrido=False,
                 abajo=.0, cada=2.9, ancho_puerta=1.8, u=.5):
        """Un cuerpo con ventanas en los cuatro lados. `puerta` y `escudo`: en qué lado (0 sur, 1 este, 2 norte, 3 oeste)."""
        if puerta == 0 and z == 0:
            self.puertas.append((self.x + x + (u - .5) * w, self.y + y - d / 2 - .45))
        pl, lados = planta(self.x + x, self.y + y, w, d), {}
        for i in range(4):
            q, largo = pared(pl, i, z, z + h), w if i % 2 == 0 else d
            a = list(self._franja(q, *franja[1:], franja[0])) if franja else []
            vent = self._ventanas(q, largo, pisos, abajo, cada, corrido) if pisos else []
            if puerta == i:                                 # donde va la puerta no hay ventana
                vent = self._sin_choque(vent, q, largo, u, ancho_puerta * .75, z, z + 2.9)
            if escudo and escudo[0] == i:
                eu, ew, et = (*escudo[1:], .5, .7, 2.0)[:3] if len(escudo) == 1 else (tuple(escudo[1:]) + (.5, .7, 2.0)[len(escudo) - 1:])[:3]
                vent = self._sin_choque(vent, q, largo, eu, et * .5, z + h * ew - et * .5, z + h * ew + et * .5)
            a += vent
            if puerta == i:
                a += self._puerta(q, largo, h, u, ancho_puerta)
            if escudo and escudo[0] == i:
                a += self._escudo(q, largo, h, *escudo[1:])
            lados[i] = tuple(a)
        self.s.append(prisma(pl, z, z + h, self.p[muro], self.p.techo(techo or muro), lados))

    def caja(self, x, y, w, d, z, h, color, techo=None, lados=None, sombra=True):
        self.s.append(caja(self.x + x, self.y + y, w, d, z, h, self.p[color], self.p.techo(techo or color), lados, sombra=sombra))

    def losa(self, x, y, w, d, z, color='fuerte', h=.5, ribete='claro'):
        """Techo plano que vuela sobre el muro, con ribete del otro color."""
        pl = planta(self.x + x, self.y + y, w, d)
        techo = tuple((a, b, z + h) for a, b in pl)
        m = [en_cara(techo, *u) for u in ((.05, .07), (.95, .07), (.95, .93), (.05, .93))]
        lados = {'techo': ((m, brillo(self.p.techo(color), .97 if self.p.nieve else .9), .5, 0),)}
        self.s.append(prisma(pl, z, z + h, self.p[ribete], self.p.techo(color), lados))

    def aguas(self, x, y, w, d, z, h, color='fuerte', muro='piedra', largo='x'):
        self.s.append(dos_aguas(self.x + x, self.y + y, w, d, z, h, self.p.techo(color), self.p[muro], largo))

    def cil(self, x, y, r, z, h, color, techo=None, n=14, r2=None):
        self.s.append(cilindro(self.x + x, self.y + y, r, z, h, self.p[color], self.p.techo(techo or color), n, r2=r2))

    def bola(self, x, y, z, r, color, datos=None):
        self.s.append(esfera(self.x + x, self.y + y, z, r, self.p[color], datos=datos))

    def toldo(self, x, y, w, d, z, h=.9, lado=0):
        """Toldo a rayas del club que baja hacia afuera (lado 0: hacia el sur)."""
        pl = planta(self.x + x, self.y + y, w, d)
        altos = [z + .15, z + .15, z + h, z + h] if lado == 0 else [z + h, z + h, z + .15, z + .15]
        techo = tuple((a, b, t) for (a, b), t in zip(pl, altos))
        n = max(3, round(w / 1.3)) | 1
        rayas = tuple(adorno(techo, ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)), brillo(self.p['claro'], 1.0), .3)
                      for i in range(1, n, 2))
        self.s.append(prisma(pl, z, altos, self.p['fuerte'], self.p['fuerte'], {'techo': rayas}))

    def reja(self, a, b, h=1.6, color='metal', cada=2.0):
        A, B = (self.x + a[0], self.y + a[1]), (self.x + b[0], self.y + b[1])
        n = max(1, round(math.hypot(A[0] - B[0], A[1] - B[1]) / cada))
        c = self.p[color]
        self.s.append(panel(A, B, 0, h, [(i / n, 0, i / n, 1, c, .1) for i in range(n + 1)] + [(0, 1, 1, 1, c, .12), (0, .5, 1, .5, c, .07)]))

    def arbol(self, x, y, k=.8):
        p = self.p
        self.s.append(arbol(self.x + x, self.y + y, k, p['hoja'], p['hoja2'], p['tronco']))

    def seto(self, x, y, w, d, h=.8):
        self.caja(x, y, w, d, 0, h, 'seto', 'hoja')

    def matera(self, x, y):
        self.caja(x, y, 1.5, 1.5, 0, .7, 'piedra', 'barro')
        self.bola(x, y, 1.42, .72, 'seto')

    def banca(self, x, y, w=2.6, a_lo='x'):
        self.caja(x, y, *((w, .8) if a_lo == 'x' else (.8, w)), 0, .65, 'madera')
        self.bancas.append((self.x + x, self.y + y, -math.pi / 2 if a_lo == 'x' else math.pi))

    def asta(self, x, y, h=7.0, z=0.0):
        self.caja(x, y, .22, .22, z, h, 'metal')
        self.vivos.append(('bandera', self.x + x, self.y + y, z + h))

    def torre_luz(self, x, y, h):
        self.caja(x, y, .8, .8, 0, h, 'metal')
        self.s.append(caja(self.x + x, self.y + y, 4.2, 1.0, h, 2.3, self.p['oscuro'], None, self._focos(x, y, h)))
        self.vivos.append(('foco', self.x + x, self.y + y, h + 1.1))

    def _focos(self, x, y, h) -> dict:
        pl, lados = planta(self.x + x, self.y + y, 4.2, 1.0), {}
        for i in (0, 2):
            q = pared(pl, i, h, h + 2.3)
            lados[i] = tuple(adorno(q, ((a + .05, b + .1), (a + .2, b + .1), (a + .2, b + .42), (a + .05, b + .42)), (255, 246, 206), 0)
                             for a in (0, .25, .5, .75) for b in (0, .5))
        return lados

    def grada(self, x, y, w, d, h, lado, b=1.0, madera=False):
        """Tribuna que baja hacia `lado` (n, s, e, o: por dónde está la parte alta)."""
        pl = planta(self.x + x, self.y + y, w, d)
        altos = {'n': (b, b, h, h), 's': (h, h, b, b), 'o': (h, b, b, h), 'e': (b, h, h, b)}[lado]
        top = [(a, c, t) for (a, c), t in zip(pl, altos)]
        g = {'n': 0, 's': 2, 'o': 1, 'e': 3}[lado]          # la cara de arriba, leída desde la cancha
        q = tuple(top[(g + i) % 4] for i in range(4))
        filas = max(3, round((d if lado in 'ns' else w) / 1.15))
        largo = w if lado in 'ns' else d
        ads = []
        for f in range(filas):
            c = ('madera' if f % 2 else 'madera2') if madera else ('fuerte' if f % 3 != 1 else 'claro')
            a0, a1 = (f + .12) / filas, (f + .8) / filas
            ads.append(adorno(q, ((.012, a0), (.988, a0), (.988, a1), (.012, a1)), self.p[c], 0))
        if not madera:
            for i in range(1, max(2, round(largo / 7))):    # pasillos y bocas
                u = i / max(2, round(largo / 7))
                e = .45 / largo
                ads.append(adorno(q, ((u - e, 0), (u + e, 0), (u + e, 1), (u - e, 1)), self.p['concreto'], 0))
                ads.append(adorno(q, ((u - e * 2, .42), (u + e * 2, .42), (u + e * 2, .6), (u - e * 2, .6)), self.p['oscuro'], 0))
        muro = 'madera' if madera else 'piedra'
        afuera = {'n': 2, 's': 0, 'o': 3, 'e': 1}[lado]     # la fachada: arcos y franja del club
        lados = {}
        if not madera and h > 5:
            m, n = pared(pl, afuera, 0, h), max(3, round(largo / 3.4))
            arcos = []
            for i in range(n):
                a, c, m0 = (i + .22) / n, (i + .78) / n, .5
                arcos.append(adorno(m, ((a, 0), (c, 0), (c, .3), ((a + c) / 2 + (c - a) * .3, .4), ((a + c) / 2 - (c - a) * .3, .4), (a, .3)),
                                    self.p['luz'] if self.p.noche and i % 2 else self.p['oscuro'], .8))
            lados[afuera] = tuple(arcos + self._franja(m, .56, .68, 'fuerte') + self._franja(m, .68, .74, 'claro', 0)
                                  + (self._escudo(m, largo, h, .5, .5, min(5, h * .55)) if largo > 20 else []))
        lados['techo'] = tuple(ads)
        self.s.append(prisma(pl, 0, altos, self.p[muro], self.p['concreto'], lados))

    def cubierta(self, x, y, w, d, z, afuera):
        """Techo de tribuna: placas del club con un filo claro del lado de la cancha."""
        pl = planta(self.x + x, self.y + y, w, d)
        q = tuple((a, b, z + .8) for a, b in pl)
        largo = w if afuera in 'ns' else d
        n = max(4, round(largo / 4))
        L = []
        for i in range(1, n):
            L.append(adorno(q, ((i / n, 0), (i / n, 1)) if afuera in 'ns' else ((0, i / n), (1, i / n)), None, .5, 4))
        f = {'n': ((0, 0), (1, 0), (1, .2), (0, .2)), 's': ((0, .8), (1, .8), (1, 1), (0, 1)), 'o': ((.8, 0), (1, 0), (1, 1), (.8, 1)),
             'e': ((0, 0), (.2, 0), (.2, 1), (0, 1))}[afuera]
        self.s.append(prisma(pl, z, z + .8, self.p['blanco'], self.p.techo('fuerte'), {'techo': (adorno(q, f, self.p.techo('claro'), .5), *L)}))


# ════════════════════════════════════════════════════════════ las diez instalaciones

def _estadio(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 2 else 'losa', 1)
    t.cancha(0, 0, 25, 15, tierra=n < 2)
    if n == 1:
        t.caja(-18, 13, 6, 4, 0, 2.9, 'madera', lados=None)
        t.aguas(-18, 13, 7, 5, 2.9, 1.5, 'fuerte', 'madera')
        t.banca(4, 11, 5)
        t.banca(-4, 11, 5)
        t.asta(19, 13, 6)
        for x, y in ((-20, -13), (20, -12)):
            t.arbol(x, y, .95)
        return
    alto = (0, 0, 5, 8, 10, 11.5)[n]
    fondo = 8 if n > 4 else 6
    cy = 13.5
    t.grada(0, cy, 30, fondo, alto, 'n', madera=n == 2)
    if n == 2:
        t.edificio(-19, 13, 6, 5, 0, 3.4, 'piedra', 1, puerta=0)
        t.losa(-19, 13, 6.8, 5.8, 3.4)
        t.reja((-15, -10.5), (15, -10.5), 1.3)
        t.asta(19, 13, 8)
        t.arbol(-20, -13), t.arbol(20, -13)
        return
    t.grada(0, -cy, 30, fondo, alto - (0 if n > 4 else 1), 's')
    if n > 3:
        t.grada(-19.2, 0, 8 if n > 4 else 7, 18.6, alto, 'o')
        t.grada(19.2, 0, 8 if n > 4 else 7, 18.6, alto, 'e')
        t.cubierta(0, 14.7 if n > 4 else 14.2, 32, 5.4 if n > 4 else 4.6, alto + 2.6, 'n')
        for x in (-14, 14):
            t.caja(x, 17.75, .5, .4, 0, alto + 2.6, 'metal')
    if n > 4:
        for sx in (-1, 1):
            for sy in (-1, 1):
                t.edificio(sx * 19.2, sy * cy, 8, 8, 0, 10.5, 'piedra', 3, franja=('fuerte', .84, .97), cada=3.6)
            t.cubierta(sx * 21, 0, 4.8, 21, alto + 2.6, 'e' if sx > 0 else 'o')
        t.cubierta(0, -14.9, 32, 5, alto + 2.6, 's')
        t.caja(0, 16.4, 13, 1, alto + 3.4, 5, 'oscuro', lados=_pantalla(t, 0, 16.4, 13, alto + 3.4, 5))
        for x in (-22, 22):
            t.asta(x, 16, 5.5, 10.5)
            t.asta(x, -16, 5.5, 10.5)
    elif n == 3:
        t.edificio(-19.5, 0, 5.5, 9, 0, 3.6, 'concreto', 1, puerta=1)
        t.losa(-19.5, 0, 6.3, 9.8, 3.6)
        t.arbol(20, 3, .9), t.arbol(20, -4, .9)
    if n < 5:
        for x, y in ((-22, 16), (22, 16), (-22, -16), (22, -16))[:2 if n == 3 else 4]:
            t.torre_luz(x, y, 14 if n == 3 else 16)
    if n == 4:
        t.asta(-18, -16.4, 8), t.asta(18, -16.4, 8)


def _pantalla(t: Taller, x, y, w, z, h) -> dict:
    """Tablero con el escudo y dos franjas encendidas."""
    pl, lados = planta(t.x + x, t.y + y, w, 1), {}
    for i in (0, 2):
        q = pared(pl, i, z, z + h)
        lados[i] = (adorno(q, ((.04, .1), (.96, .1), (.96, .9), (.04, .9)), t.p.crudos['fuerte'], .6),
                    adorno(q, ((.08, .22), (.32, .22), (.32, .5), (.08, .5)), (255, 226, 120), 0),
                    adorno(q, ((.68, .22), (.92, .22), (.92, .5), (.68, .5)), (255, 226, 120), 0),
                    adorno(q, ((.08, .62), (.32, .62), (.32, .74), (.08, .74)), (250, 250, 250), 0),
                    adorno(q, ((.68, .62), (.92, .62), (.92, .74), (.68, .74)), (250, 250, 250), 0), *t._escudo(q, w, h, .5, .5, 3.4))
    return lados


def _puesto(t: Taller, x, y, tam=1.0):
    """Puesto de comida con techo del club."""
    t.caja(x, y, 3.2 * tam, 2 * tam, 0, 1.3, 'madera', 'crema')
    for s in (-1, 1):
        t.caja(x + s * 1.4 * tam, y + .75 * tam, .2, .2, 1.3, 1.7, 'metal')
    t.toldo(x, y, 4 * tam, 3 * tam, 3.0, .9)


def _plaza(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'arena', 1)
    if n < 3:
        t.piso(0, 0, 3.4, t.d, 'arena' if n == 2 else 'tierra')
        t.piso(0, -1.5, t.w, 2.6, 'arena' if n == 2 else 'tierra')
        _puesto(t, -8, 4)
        t.vivos.append(('humo', t.x - 8, t.y + 4, 3.6))
    if n == 1:
        t.banca(7.5, 1.4)
        t.arbol(9, 5, .9)
    if n >= 3:
        for i in range(-3, 4):
            if i:
                t.piso(i * 3.6, 0, .16, t.d, 'losa')
        for i in range(-1, 2):
            t.piso(0, i * 4.6, t.w, .16, 'losa')
        t.piso(0, 0, 3.0, t.d, 'fuerte')
        t.piso(0, 0, 2.2, t.d, 'claro')
        t.piso(0, 0, 1.6, t.d, 'fuerte')
    if n == 2:
        for x, y in ((10, 5), (-10.2, -5.4), (10, -5.4)):
            t.arbol(x, y, .85)
        t.banca(5.5, 1.2), t.banca(-5.5, -4.6)
        t.seto(6, 6.6, 4, .9)
    if n >= 3:
        for x, y in ((-11, 5.6), (11, 5.6), (-11, -5.8), (11, -5.8)):
            t.arbol(x, y, .8)
        t.banca(-6.5, -6.4), t.banca(6.5, -6.4)
    if n == 3 or n == 4:                                    # la tarima de la previa
        x = 6.3
        t.caja(x, 4.2, 6.6, 4.4, 0, 1.1, 'madera2', 'madera')
        pl = planta(t.x + x, t.y + 6.7, 6.6, .4)
        q = pared(pl, 0, 0, 5.6)
        t.caja(x, 6.7, 6.6, .4, 0, 5.6, 'oscuro', lados={0: (adorno(q, ((.05, .24), (.95, .24), (.95, .94), (.05, .94)), t.p['fuerte'], .6),
                                                              *t._escudo(q, 6.6, 5.6, .5, .6, 2.6))})
        t.vivos.append(('banda', t.x + x, t.y + 4.2, 1.1))
        _puesto(t, -6.8, 5)
        t.vivos.append(('humo', t.x - 6.8, t.y + 5, 3.6))
    if n >= 4:
        for x in (-9.6, 9.6):
            _puesto(t, x, 0, .95)
        for x in (-4.6, 4.6):
            t.matera(x, -3.4)
    if n == 5:
        X = 6.6
        t.cil(X, 4.6, 2.9, 0, .8, 'piedra', 'agua', 18)
        t.cil(X, 4.6, .7, .8, 2.0, 'piedra', n=10)
        t.cil(X, 4.6, 1.6, 2.8, .35, 'piedra', 'agua2', 14)
        t.bola(X, 4.6, 4.2, 1.05, 'blanco', 'balon')
        t.vivos.append(('fuente', t.x + X, t.y + 4.6, 3.2))
        t.caja(-6.6, 4.8, 3.6, 3.6, 0, 1.0, 'piedra')         # y el héroe del club
        t.cil(-6.6, 4.8, .5, 1.0, 2.2, 'oro', n=8, r2=.75)
        t.bola(-6.6, 4.8, 3.85, .6, 'oro')
        for x in (-4.1, 4.1):
            t.asta(x, -6.8, 7), t.asta(x * .62, 7.2, 7)


def _entrenamiento(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2', 1)
    if n == 1:
        t.piso(-2, -3, 20, 12, 'tierra')
        for x, y in ((-9, -1.4), (-9, -4.6), (6, -1.4), (6, -4.6)):
            t.bola(x, y, .35, .5, 'gris')
        t.arbol(11, 9), t.arbol(-12, 9.5)
        t.vivos.append(('juego', t.x - 1.5, t.y - 3, 14, 9, 4))
        return
    if n == 2:
        t.cancha(-1, -3, 17, 13)
        t.vivos.append(('juego', t.x - 1, t.y - 3, 17, 13, 4))
        t.edificio(-11.5, 9.5, 6, 3.6, 0, 3.0, 'ladrillo', 1, puerta=0)
        t.losa(-11.5, 9.5, 6.8, 4.4, 3.0)
        t.arbol(12, 8.5), t.arbol(12.4, -9)
        return
    if n == 3:
        t.cancha(0, -2.5, 26, 16)
        t.vivos.append(('juego', t.x, t.y - 2.5, 26, 16, 6))
    elif n == 4:
        for i, x in enumerate((-7.2, 7.2)):
            t.cancha(x, -2.5, 12.4, 17)
            t.vivos.append(('juego', t.x + x, t.y - 2.5, 12.4, 17, 6 - 2 * i))
    else:
        t.cancha(-7.6, -2.5, 13.4, 17.4)
        t.vivos.append(('juego', t.x - 7.6, t.y - 2.5, 13.4, 17.4, 6))
        p = t.p
        t.piso(7.4, -2.5, 14, 18.4, 'losa', 1)
        t.s.append(boveda(t.x + 7.4, t.y - 2.5, 12.4, 17, 0, 6.6, p.techo('blanco'), p['vidrio'], 10, p.techo('fuerte')))
    t.edificio(-10, 10.2, 9, 3.8, 0, 3.6, 'piedra', 1, puerta=0, corrido=n > 3)
    t.losa(-10, 10.2, 9.8, 4.4, 3.6)
    if n >= 4:
        t.grada(6.5, 10.4, 15, 3.6, 4.2, 'n')
    else:
        t.banca(3, 7.8, 4), t.banca(9, 7.8, 4)
        t.arbol(13.6, 10), t.arbol(7.5, 10.6, .7)
    if n == 5:
        t.asta(-14.8, 7.4, 8)
        t.vivos.append(('dron', t.x - 7.6, t.y - 2.5, 8.5))


def _academia(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(0, -6.2, 2.4 if n < 4 else 4, 6.6, 'arena')
    if n == 1:
        t.edificio(0, 1.5, 9, 6.5, 0, 3.4, 'crema', 1, puerta=0)
        t.aguas(0, 1.5, 10.4, 7.8, 3.4, 2.4, 'fuerte', 'crema')
        t.arbol(-8.6, 4), t.arbol(9, -3)
        return
    if n == 2:
        t.edificio(0, 2, 13, 8, 0, 4.6, 'ladrillo', 1, puerta=0, escudo=(0, .8, .55, 1.8))
        t.aguas(0, 2, 14.4, 9.2, 4.6, 2.8, 'fuerte', 'ladrillo')
        t.arbol(-10, -4), t.arbol(10, -4)
        t.seto(-5, -3.2, 5, .8), t.seto(5, -3.2, 5, .8)
        return
    alas = n > 3
    t.edificio(0, 3, 13.4, 8, 0, 7, 'ladrillo', 2, franja=('claro', .47, .53))
    t.aguas(0, 3, 14.6, 8.2, 7, 2.6 if n < 5 else 2.2, 'fuerte', 'ladrillo')
    t.edificio(0, -2.6, 5, 2.8, 0, 8.6, 'crema', 0, puerta=0, escudo=(0, .5, .68, 2.7), ancho_puerta=2.2)
    t.aguas(0, -2.7, 5.8, 3.0, 8.6, 1.8, 'fuerte', 'crema', 'y')
    if alas:
        for x in (-9.9, 9.9):
            t.edificio(x, .6, 5.4, 13, 0, 5.4, 'ladrillo', 1, franja=('fuerte', .86, 1.0), cada=2.6)
            t.losa(x, .6, 6.1, 13.7, 5.4)
        t.asta(-4.4, -6.6, 7), t.asta(4.4, -6.6, 7)
    else:
        t.arbol(-10.4, 5), t.arbol(10.4, 5)
        t.asta(-4.4, -6.2, 7)
    if n == 5:                                              # la torre del reloj
        pl = planta(t.x, t.y + 8.35, 3.8, 2.2)
        reloj = []
        for i in range(4):
            q, l = pared(pl, i, 0, 14.4), 3.8 if i % 2 == 0 else 2.2
            r = .95
            reloj.append((adorno(q, [(.5 + r / l * math.cos(a * math.pi / 6), .86 + r / 14.4 * math.sin(a * math.pi / 6)) for a in range(12)], t.p['blanco'], 1.2),
                          adorno(q, ((.5, .86), (.5, .9)), None, .8), adorno(q, ((.5, .86), (.5 + .5 / l, .86)), None, .8)))
        t.caja(0, 8.35, 3.8, 2.2, 0, 14.4, 'crema', lados=dict(enumerate(reloj)))
        t.aguas(0, 8.35, 4.6, 2.3, 14.4, 2.4, 'fuerte', 'crema', 'y')


def _residencia(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(-2, -6.4, 2.4, 5.2, 'arena')
    if n == 1:
        t.s.append(dos_aguas(t.x - 2, t.y + 1, 9, 7, 0, 4.6, t.p.techo('fuerte'), t.p['tela'], 'y'))
        t.cil(6.4, -2, 1.1, 0, .4, 'gris', 'barro')
        t.cil(6.4, -2, .7, .5, .9, 'oscuro', n=10)
        t.vivos.append(('humo', t.x + 6.4, t.y - 2, 1.6))
        t.banca(9.4, -2, 2.6, 'y')
        t.arbol(-9, 5.5)
        return
    pisos = n - 1
    h = pisos * 3.2 + .4
    t.edificio(-2.2, 1.5, 13.4, 8, 0, h, 'crema', pisos, puerta=0, franja=('fuerte', 0, .035), escudo=(1, .5, 1 - 1.4 / h, 1.8) if n > 2 else None)
    if n == 2:
        t.aguas(-2.2, 1.5, 14.6, 9.2, h, 2.4, 'fuerte', 'crema')
        t.arbol(8.4, 4), t.arbol(9, -4.5, .7)
        t.seto(-7, -3.6, 4, .8), t.seto(3, -3.6, 4, .8)
        return
    t.losa(-2.2, 1.5, 14.2, 8.8, h)
    if n > 3:                                               # balcones del club
        for p in range(1, pisos):
            for x in (-6.6, 2.2):
                t.caja(x, -3.0, 3.4, 1, p * 3.2 + .1, .9, 'claro' if p % 2 else 'fuerte', 'concreto')
        t.toldo(-2.2, -3.55, 4, 2, 3.0)
    t.edificio(8.4, 1.6, 6, 6.4, 0, 3.6, 'blanco', 1, puerta=0, corrido=True)      # el comedor
    t.losa(8.4, 1.6, 6.7, 7.2, 3.6, 'claro', ribete='fuerte')
    t.toldo(8.4, -2.8, 6, 1.6, 2.9)
    t.cil(9.8, 3, .5, 4.1, 1.5, 'metal', 'oscuro', 8)
    t.vivos.append(('humo', t.x + 9.8, t.y + 3, 5.8))
    if n == 5:
        t.caja(-2.2, 3.2, 6, 3.6, h + .5, 2.4, 'vidrio', 'claro')
        t.caja(-6.7, 1.5, 2.8, 5, h + .5, .2, 'madera', 'agua')
        t.asta(3.4, -1.6, 5, h + .5)
    t.arbol(-10.4, -5, .75)


def _ojeadores(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(-1, -5, 2.2, 4, 'arena')
    if n == 1:
        t.vivos.append(('mirador', t.x, t.y - .6, 0))
        t.caja(2.6, .2, 1.8, 1.8, 0, 1.3, 'madera')
        t.banca(-3, 1, 2.6)
        t.arbol(-6.5, 3), t.arbol(6.6, 3.4, .7)
        return
    if n == 2:
        for x, y in ((-1.8, -.6), (1.8, -.6), (-1.8, 3), (1.8, 3)):
            t.caja(x, y, .45, .45, 0, 6, 'madera2')
        t.edificio(0, 1.2, 5, 5, 6, 2.8, 'madera', 1, corrido=True)
        t.aguas(0, 1.2, 6.2, 6.2, 8.8, 2.0, 'fuerte', 'madera')
        t.s.append(panel((t.x - 2.7, t.y - 1.9), (t.x - 2.7, t.y + 1), 0, 6, [(0, 0, 0, 1, t.p['madera'], .16), (.3, 0, .3, 1, t.p['madera'], .16)]
                         + [(0, i / 9, .3, i / 9, t.p['madera'], .14) for i in range(1, 9)]))
        t.arbol(-7, -2), t.arbol(7, 3)
        return
    h = (0, 0, 0, 5.2, 8.2, 8.6)[n]
    t.edificio(-1, .8, 11, 7.4, 0, h, 'concreto', 1 if n == 3 else 2, puerta=0, franja=('fuerte', .9, 1.0), escudo=(1, .5, .55, 2))
    t.losa(-1, .8, 11.8, 8.2, h, 'fuerte')
    t.edificio(6.6, .4, 3, 4.6, 0, 3.2, 'vidrio', 0)
    t.losa(6.6, .4, 3.5, 5.2, 3.2, 'claro', ribete='fuerte')
    if n == 3:
        t.caja(-3.6, 2, .3, .3, h + .5, 3.4, 'metal')
        t.vivos.append(('baliza', t.x - 3.6, t.y + 2, h + 4))
    if n == 4:
        t.caja(-4.2, 2.4, .4, .4, h + .5, 5.4, 'metal')
        t.vivos.append(('baliza', t.x - 4.2, t.y + 2.4, h + 6.1))
        _plato(t, 1.6, 1.2, h + .5, 1.8)
    if n == 5:
        t.cil(-1, .8, 2.1, h + .5, 1.6, 'piedra', n=12)
        t.s.append(cupula(t.x - 1, t.y + .8, 3.3, h + 2.1, 4.2, t.p.techo('blanco'), t.p.techo('fuerte'), 14, 4))
        t.vivos.append(('baliza', t.x - 1, t.y + .8, h + 6.6))
        _plato(t, 3.4, -1, h + .5, 1.2)
    t.arbol(-7.8, 4.8, .7)


def _plato(t: Taller, x, y, z, r):
    """Antena de plato que mira al cielo."""
    t.caja(x, y, .5, .5, z, r * .7, 'metal')
    t.cil(x, y, r * .35, z + r * .7, r * .5, 'metal', 'blanco', 14, r2=r)
    t.caja(x, y, .16, .16, z + r * 1.2, r * .6, 'oscuro')


def _analisis(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(-1, -5, 2.2, 4, 'arena')
    if n == 1:
        t.caja(0, 1, 4.4, 2, 0, 1.3, 'madera')
        pl = planta(t.x, t.y + 1, 3, .8)
        t.caja(0, 1, 3, .8, 1.3, 2.1, 'oscuro', lados={0: (adorno(pared(pl, 0, 1.3, 3.4), ((.1, .14), (.9, .14), (.9, .88), (.1, .88)), t.p['cancha2'], .6),)})
        t.banca(-1.4, -2.4), t.banca(2.4, -2.4)
        t.arbol(-6.6, 3), t.arbol(6.8, 3)
        return
    h = (0, 0, 3.6, 5, 7.8, 9.2)[n]
    t.edificio(-1, 1, 11, 7, 0, h, 'vidrio' if n > 3 else 'concreto', (0, 0, 1, 1, 2, 3)[n], puerta=0, corrido=n > 2,
               franja=('fuerte', .9, 1.0), escudo=(1, .5, .5, 1.8) if n < 4 else None)
    t.losa(-1, 1, 11.8, 7.8, h, 'fuerte')
    if n == 2:
        t.arbol(7.2, 3), t.arbol(-8.4, -4.6, .7)
        return
    t.edificio(6.7, .6, 3, 5, 0, 3.4, 'concreto', 1)
    t.losa(6.7, .6, 3.5, 5.6, 3.4, 'claro', ribete='fuerte')
    if n > 3:
        for x in (-4.4, -1, 2.4):
            t.cil(x, 2.4, .95, h + .5, 1.1, 'metal', 'oscuro', 10)
    if n == 5:                                              # el cerebro del club: un cubo de pantallas
        pl = planta(t.x - 1, t.y - 1.1, 7, 1.6)
        t.caja(-1, -1.1, 7, 1.6, h + .5, 3.8, 'oscuro', lados={i: _datos(t, pared(pl, i, h + .5, h + 4.3), i) for i in range(4)})
        for x in (-3.6, 1.6):
            t.vivos.append(('chispa', t.x + x, t.y - 1.1, h + 4.8))
    t.arbol(-8.2, 4.6, .7)


def _datos(t: Taller, q, i) -> tuple:
    """Una pantalla con barras."""
    a = [adorno(q, ((.04, .1), (.96, .1), (.96, .9), (.04, .9)), (34, 46, 74), .5)]
    if i % 2 == 0:
        for j, alto in enumerate((.3, .55, .42, .7, .5)):
            a.append(adorno(q, ((.1 + j * .1, .16), (.17 + j * .1, .16), (.17 + j * .1, .16 + alto), (.1 + j * .1, .16 + alto)), (90, 226, 206) if j % 2 else (255, 214, 96), 0))
        a.append(adorno(q, ((.64, .2), (.92, .2), (.92, .8), (.64, .8)), (84, 176, 104), 0))
    return tuple(a)


def _cruz(t: Taller, x, y, z, k=1.6):
    """La cruz roja, pintada en el techo."""
    return [([(t.x + x + a, t.y + y + b, z) for a, b in planta(0, 0, *m)], t.p['cruz'], 0, 0) for m in ((k * 2.6, k * .86), (k * .86, k * 2.6))]


def _clinica(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(-1, -5.6, 2.4, 3.8, 'arena')
    if n == 1:
        s = dos_aguas(t.x - 1, t.y + 1, 9, 6.6, 0, 4.4, t.p.techo('blanco'), t.p['blanco'], 'y')
        cruz = [([en_cara(tuple(s.v[i] for i in f[0]), u, w) for u, w in uv], t.p['cruz'], .4, 0)
                for f in s.caras[:2] for uv in (((.32, .42), (.68, .42), (.68, .62), (.32, .62)), ((.44, .22), (.56, .22), (.56, .82), (.44, .82)))]
        s.caras = [(*f[:6], tuple(cruz[2 * i:2 * i + 2]), f[7]) if i < 2 else f for i, f in enumerate(s.caras)]
        t.s.append(s)
        t.banca(6.6, -2.4), t.arbol(8.6, 4)
        return
    w, h = (0, 0, 9, 13, 14.4, 14.4)[n], (0, 0, 3.8, 5, 7.6, 9.8)[n]
    t.edificio(-2, 1.4, w, 7.6, 0, h, 'blanco', (0, 0, 1, 1, 2, 3)[n], puerta=0, franja=('fuerte', .9, 1.0), ancho_puerta=2.4)
    pl = planta(t.x - 2, t.y + 1.4, w + .8, 8.4)
    if n < 5:
        ads = tuple(_cruz(t, -2, 1.4, h + .5, 1.7))
    else:
        c, z = (t.x - 4.4, t.y + 1.4), h + .5
        ads = (([(c[0] + 3 * math.cos(i * math.pi / 9), c[1] + 3 * math.sin(i * math.pi / 9), z) for i in range(18)], t.p['oscuro'], .6, 0),
               *[([(c[0] + a, c[1] + b, z) for a, b in planta(*m)], t.p['blanco'], 0, 0) for m in ((-1, 0, .55, 3), (1, 0, .55, 3), (0, 0, 2, .55))],
               *_cruz(t, 1.9, 1.4, z, 1.3))
        t.vivos.append(('baliza', t.x - 8.6, t.y + 4.8, z + .5))
    t.s.append(prisma(pl, h, h + .5, t.p['fuerte'], t.p.techo('blanco'), {'techo': ads}))
    t.toldo(-2, -3.4, 4.4, 1.7, 2.9, .85)
    if n > 2:
        ambulancia(t, 5.4 if n < 4 else 7.4, -4.6)
    if n > 3:
        t.edificio(8.7, 2, 5, 6.4, 0, 3.8, 'vidrio', 0, franja=('blanco', .86, 1.0))
        t.losa(8.7, 2, 5.5, 7.1, 3.8, 'claro', ribete='fuerte')
    else:
        t.arbol(8.4, 4.4, .8)
    t.seto(-7.6, -4.4, 4, .8)


def ambulancia(t: Taller, x, y):
    """Quieta frente a la clínica, con su sirena."""
    pl = planta(t.x + x, t.y + y, 4.2, 2)
    lado = lambda i: (*[([en_cara(pared(pl, i, .4, 2.2), u, w) for u, w in m], t.p['cruz'], 0, 0)
                        for m in (((.16, .42), (.44, .42), (.44, .62), (.16, .62)), ((.26, .24), (.34, .24), (.34, .82), (.26, .82)))],)
    t.caja(x, y, 4.2, 2, .4, 1.8, 'blanco', lados={0: lado(0), 2: lado(2)})
    t.caja(x + 1.4, y, 1.2, 1.7, 2.2, .7, 'vidrio')
    t.caja(x - .6, y, .9, .5, 2.2, .35, 'cruz')
    t.vivos.append(('sirena', t.x + x - .6, t.y + y, 2.7))


def _pesa(t: Taller, x, y, z=0.0, k=1.0):
    t.caja(x, y, 2.3 * k, .22, z + .5 * k, .22, 'metal')
    for s in (-1, 1):
        t.caja(x + s * 1.45 * k, y, .5, 1.3 * k, z, 1.3 * k, 'oscuro')


def _gimnasio(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(-2, -6.4, 2.4, 5.2, 'arena')
    if n == 1:
        t.piso(0, 0, 13, 8, 'tierra')
        t.cil(-3.6, .6, 1.5, 0, .8, 'oscuro', n=14)
        _pesa(t, 1.6, .6)
        for x in (4.6, 6.2):
            t.cil(x, 1.4, .6, 0, 1.4, 'fuerte', 'claro', 10)
        t.reja((-6, 3.8), (6, 3.8), 2.2, 'madera')
        t.arbol(-10, 4), t.arbol(10, 4)
        return
    w = (0, 0, 9, 14, 15, 15)[n]
    h = (0, 0, 3.6, 5.2, 5.4, 5.4)[n]
    t.edificio(-2, 1.6, w, 9.6, 0, h, 'piedra', 1, puerta=0, corrido=n > 2, abajo=.12, franja=('fuerte', .86, 1.0), escudo=(0, .2, .5, 1.9) if n > 3 else None,
               ancho_puerta=2.4)
    if n < 4:
        t.losa(-2, 1.6, w + .8, 10.4, h, 'fuerte')
    else:
        t.s.append(boveda(t.x - 2, t.y + 1.6, w + .6, 10.4, h, 4.4, t.p.techo('fuerte'), t.p['vidrio'], 10, t.p.techo('claro')))
    if n == 3:
        for x in (-5, 1):
            t.cil(x, 2.6, 1, h + .5, .7, 'metal', 'gris', 12)
    if n == 5:                                              # el spa
        t.caja(9.4, .6, 6.8, 11, 0, .45, 'piedra', lados={'techo': _piscina(t, 9.4, .6, 5.2, 9.2, .45)})
        t.vivos.append(('humo', t.x + 9.4, t.y + 1.6, .8))
    else:
        t.arbol(10.4, 5.4), t.arbol(10.4, -3)
    if n > 2:
        _pesa(t, -6.6, -6.2, 0, .9)


def _piscina(t: Taller, x, y, w, d, z) -> tuple:
    q = [(a, b, z) for a, b in planta(t.x + x, t.y + y, w, d)]
    s = [([en_cara(tuple(q), u, v) for u, v in m], t.p['agua2'], 0, 0) for m in (((.12, .2), (.5, .2), (.5, .24), (.12, .24)), ((.4, .55), (.85, .55), (.85, .59), (.4, .59)))]
    return ((q, t.p['agua'], .8, 0), *s)


def _camiseta(t: Taller, q, largo, alto, u, w, tam) -> list:
    """Una camiseta del club en la vitrina."""
    f = ((.0, .82), (.12, .56), (.25, .66), (.25, 0), (.75, 0), (.75, .66), (.88, .56), (1, .82), (.68, 1), (.32, 1))
    a, h = tam / largo, tam / alto
    pts = lambda m: [(u - a / 2 + a * x, w - h / 2 + h * y) for x, y in m]
    return [adorno(q, pts(f), t.p['fuerte'], .8), adorno(q, pts(((.42, 0), (.58, 0), (.58, .98), (.42, .98))), t.p['claro'], 0)]


def _tienda(t: Taller, n: int) -> None:
    t.piso(0, 0, t.w, t.d, 'pasto2' if n < 3 else 'losa', 1)
    t.piso(0, -5.2, 3, 3.6, 'arena')
    if n == 1:
        t.caja(0, 0, 4.4, 2.2, .7, 1.5, 'blanco', lados={0: tuple(_camiseta(t, pared(planta(t.x, t.y, 4.4, 2.2), 0, .7, 2.2), 4.4, 1.5, .3, .5, 1.1)
                                                                  + _camiseta(t, pared(planta(t.x, t.y, 4.4, 2.2), 0, .7, 2.2), 4.4, 1.5, .7, .5, 1.1))})
        for s in (-1, 1):
            t.caja(s * 1.9, .8, .2, .2, 2.2, 1.2, 'metal')
        t.toldo(0, 0, 5.4, 3.4, 3.4, .9)
        t.arbol(-9, 2), t.arbol(9, 2)
        return
    w, h = (0, 0, 8.6, 13, 13, 13)[n], (0, 0, 3.8, 5.2, 7.2, 7.6)[n]
    pl = planta(t.x, t.y + .6, w, 7)
    t.edificio(0, .6, w, 7, 0, h, 'piedra', 2 if n > 3 else 1, puerta=0, franja=('fuerte', .88, 1.0), ancho_puerta=2.4, abajo=.0,
               escudo=(0, .5, .74, 2.4) if n > 3 else None)
    q, s = pared(pl, 0, 0, h), t.s[-1]                      # las camisetas de la vitrina
    v = [a for u in ((.2, .8) if n < 3 else (.14, .3, .7, .86)) for a in _camiseta(t, q, w, h, u, 1.55 / h, 1.5)]
    s.caras[0] = (*s.caras[0][:6], tuple([a for a in s.caras[0][6] if a[0][0][2] > 2.9 or a[1] in (t.p['fuerte'], t.p['oscuro'], t.p['blanco'], t.p['luz'])] + v), s.caras[0][7])
    t.losa(0, .6, w + .8, 7.8, h, 'fuerte')
    t.toldo(0, -3.75, w - .6, 1.6, 2.9, .85)
    if n > 3:
        for x in (-10.3, 10.3):
            t.edificio(x, .6, 6.6, 6.6, 0, 4.6, 'ladrillo', 1, corrido=True, franja=('claro', .88, 1.0))
            t.losa(x, .6, 7.2, 7.2, 4.6, 'fuerte')
    else:
        t.arbol(-11, 3), t.arbol(11, 3)
        t.asta(6.6, -5.6, 7)
    if n == 5:                                              # el templo: cúpula y copa dorada
        t.cil(0, .6, 3.0, h + .5, 1.5, 'piedra', n=16)
        t.s.append(cupula(t.x, t.y + .6, 3.0, h + 2, 2.6, t.p.techo('fuerte'), t.p.techo('claro'), 12, 3))
        t.cil(0, .6, .3, h + 4.6, .7, 'oro', n=8)
        t.cil(0, .6, .4, h + 5.3, 1.3, 'oro', n=10, r2=1.0)
        t.asta(-6.6, -5.6, 7), t.asta(6.6, -5.6, 7)


# ════════════════════════════════════════════════════════════ las especialidades (doble: en los dos niveles)

def _especialidad(t: Taller, k: str, letra: str, doble: bool) -> None:
    n, q = t.nivel, k + letra
    veces = 2 if doble else 1
    if q == 'estadioa':                                     # palcos: cajas de vidrio en las esquinas de atrás
        for s in (-1, 1):
            z = 10.5 if n > 4 else 0
            for i in range(veces):
                t.edificio(s * 18.6, 13.4, 5, 4.4, z + i * 2.9, 2.8, 'vidrio', 0, franja=('oro', .88, 1.0))
            t.losa(s * 18.6, 13.4, 5.5, 4.9, z + veces * 2.9, 'claro', ribete='fuerte')
    elif q == 'estadiob':                                   # banderones de la popular
        z = 10.5 if n > 4 else 0
        for s in (-1, 1):
            for i in range(veces):
                t.caja(s * (17 + i * 2.6), -13, .3, .3, z, 9, 'metal')
                t.vivos.append(('banderon', t.x + s * (17 + i * 2.6), t.y - 13, z + 9))
    elif q == 'entrenamientoa':                             # conos y muñecos para la técnica
        for i in range(5 * veces):
            t.cil(-13 + i * 1.5, -12.2, .34, 0, .9, 'naranja', n=8, r2=.05)
        for i in range(3):
            t.caja(5 + i * 2, -12.2, .8, .3, 0, 2, 'claro' if i % 2 else 'fuerte')
    elif q == 'entrenamientob':                             # pista de arena
        t.piso(15.0, 0, 1.5, 24 if doble else 16, 'arena', 1)
        for i in range(4):
            t.raya([(14.5, -6 + i * 4), (15.5, -6 + i * 4)], .16, 'naranja')
    elif q == 'academiaa':                                  # semillero
        for i in range(veces):
            t.caja(-9.6 + i * 4.4, -7.8, 3.6, 1.9, 0, .6, 'madera', 'barro')
            for j in range(3):
                t.bola(-10.7 + i * 4.4 + j * 1.1, -7.8, 1.02, .42, 'seto')
    elif q == 'academiab':                                  # vitrina con copa
        for i in range(veces):
            x = 9.8 - i * 3
            t.caja(x, -7.7, 2, 1.8, 0, .9, 'piedra')
            t.cil(x, -7.7, .28, .9, 1.4, 'oro', n=8, r2=.7)
    elif q == 'clinicaa':                                   # piscina tibia
        w = 5.4 if doble else 3.6
        t.caja(-9.6 + w / 2 - 1.6, -6.3, w, 2.2, 0, .4, 'piedra', lados={'techo': _piscina(t, -9.6 + w / 2 - 1.6, -6.3, w - .7, 1.5, .4)})
        t.vivos.append(('humo', t.x - 9.4, t.y - 6.3, .6))
    elif q == 'clinicab':                                   # laboratorio
        x = 9.7 if n < 4 else 3.2
        t.edificio(x, -5.2, 3.6, 2, 0, 2.7, 'vidrio', 0, franja=('claro', .8, 1.0))
        for i in range(veces):
            t.cil(x - .8 + i * 1.6, -5.2, .6, 2.7, 1.1, 'agua2', 'agua', 10, r2=.25)
    elif q == 'gimnasioa':                                  # sala de potencia al aire libre
        for i in range(veces):
            _pesa(t, 3.4 + i * 4, -6.6, 0, 1.1)
            _pesa(t, 3.4 + i * 4, -6.6, 1.5, .9)
    elif q == 'gimnasiob':                                  # cubos de hielo
        for i in range(2 * veces):
            t.caja(-11.8, -7.8 + i * 1.9, 1.5, 1.5, 0, 1.5, 'hielo')
    elif q == 'tiendaa':                                    # museo: columnas y una copa
        x = -10.4
        t.caja(x, -5.4, 5.4, 1.8, 0, .5, 'piedra')
        for i in range(3):
            t.cil(x - 2 + i * 2, -5.4, .28, .5, 2.6, 'blanco', n=8)
        t.aguas(x, -5.4, 5.8, 2, 3.1, 1.1, 'oro' if doble else 'claro', 'piedra')
    elif q == 'tiendab':                                    # fábrica de camisetas
        x = 10.4
        t.edificio(x, -5.4, 5, 1.8, 0, 2.6, 'ladrillo', 1)
        for i in range(veces):
            t.cil(x + 1.5 - i * 2.4, -5.4, .42, 2.6, 2.2, 'ladrillo', 'oscuro', 10)
            t.vivos.append(('humo', t.x + x + 1.5 - i * 2.4, t.y - 5.4, 5.0))
    elif q == 'ojeadoresa':                                 # telescopio
        for i in range(veces):
            x = -4.6 - i * 2.6
            t.cil(x, -5.2, .7, 0, 1.2, 'madera2', n=6, r2=.15)
            t.caja(x, -5.2, .6, 1.8, 1.2, .6, 'oro')
    elif q == 'ojeadoresb':                                 # la furgoneta «de los plomeros»
        t.caja(6.2, -5.2, 4.2, 2, .4, 1.9, 'oscuro')
        t.caja(7.4, -5.2, 1.4, 1.7, 2.3, .6, 'vidrio')
        for i in range(veces):
            _plato(t, 4.8 + i * 1.3, -5.2, 2.3, .6)
    elif q == 'residenciaa':                                # las mesas de la abuela
        for i in range(veces):
            x = 7 + i * 3.4
            t.cil(x, -5.8, 1, 0, .9, 'madera', 'crema', 12)
            t.cil(x, -5.8, .42, .9, .5, 'oscuro', n=8)
            t.vivos.append(('humo', t.x + x, t.y - 5.8, 1.6))
    elif q == 'residenciab':                                # hamacas
        for i in range(veces):
            x = -7.4 + i * 9.6
            for s in (-1, 1):
                t.caja(x + s * 1.7, -7.4, .25, .25, 0, 1.9, 'madera2')
            t.s.append(panel((t.x + x - 1.4, t.y - 7.4), (t.x + x + 1.4, t.y - 7.4), .5, 1.6,
                             [(0, 1, .25, .35, t.p['fuerte'], .5), (.25, .35, .75, .35, t.p['fuerte'], .6), (.75, .35, 1, 1, t.p['fuerte'], .5)]))
            t.vivos.append(('zzz', t.x + x, t.y - 7.4, 2.4))
    elif q == 'analisisa':                                  # pizarra gigante
        w = 6.4 if doble else 4.6
        pl = planta(t.x + 5.4, t.y - 5.2, w, .4)
        t.caja(5.4, -5.2, w, .4, 0, 3.6, 'madera2', lados={i: (adorno(pared(pl, i, 0, 3.6), ((.06, .2), (.94, .2), (.94, .93), (.06, .93)), t.p['pizarra'], .5),
                                                               adorno(pared(pl, i, 0, 3.6), ((.2, .4), (.5, .7)), t.p['blanco'], .14, 6),
                                                               adorno(pared(pl, i, 0, 3.6), ((.5, .7), (.8, .45)), t.p['blanco'], .14, 6)) for i in (0, 2)})
    elif q == 'analisisb':                                  # servidores
        for i in range(2 * veces):
            pl = planta(t.x - 8.4 + i * 1.7, t.y - 5.4, 1.3, 1.3)
            t.caja(-8.4 + i * 1.7, -5.4, 1.3, 1.3, 0, 2.8, 'oscuro', lados={j: tuple(adorno(pared(pl, j, 0, 2.8), ((.15, .2 + r * .22), (.85, .2 + r * .22)), (90, 226, 206), .14)
                                                                                     for r in range(4)) for j in range(4)})
    elif q == 'plazaa':                                     # feria de comidas
        for i in range(veces):
            _puesto(t, -7.6 + i * 15.2, -4.2, .8)
            t.vivos.append(('humo', t.x - 7.6 + i * 15.2, t.y - 4.2, 3.6))
    elif q == 'plazab':                                     # tambores de la murga
        for i in range(2 * veces):
            t.cil((-6.6, -5.1, 5.1, 6.6)[i], -1, .6, 0, 1.0, 'fuerte' if i % 2 else 'claro', 'crema', 12)
        t.vivos.append(('notas', t.x - 5.8, t.y - 1, 1.6))


HACEN = {'estadio': _estadio, 'plaza': _plaza, 'entrenamiento': _entrenamiento, 'academia': _academia, 'residencia': _residencia,
         'ojeadores': _ojeadores, 'analisis': _analisis, 'clinica': _clinica, 'gimnasio': _gimnasio, 'tienda': _tienda}


def armar(k: str, nivel: int, pal: Paleta, ramas: str = '') -> Taller:
    """El lote completo de una instalación a ese nivel."""
    n = max(1, min(5, int(nivel)))
    t = Taller(k, n, pal)
    HACEN[k](t, n)
    if n >= 3:
        for letra in sorted(set(ramas)):
            _especialidad(t, k, letra, ramas.count(letra) > 1)
    return t
