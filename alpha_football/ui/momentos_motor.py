# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL MOTOR DE LOS GRANDES MOMENTOS
Una escena es una función `escena(e, c, t)`: `e` es quién sale (Elenco), `c` la cámara con todo lo que sabe pintar (Toma) y
`t` los milisegundos desde que empezó. Todo sale del reloj: cualquier instante se puede pintar suelto.

- c.cam(...): por dónde va la cámara; c.fondo y c.publico se mueven con ella a distinta profundidad.
- c.actor(...): un muñeco con su sombra; brazos y cabeza llegan un poco después que el cuerpo.
- anda / corre / fiesta / respira: movimientos. Al caminar, la pose sale de la distancia: los pies no patinan.
- lento(t, desde, dura, factor): el reloj de la cámara lenta.
- preparar(e, i): generador que deja pintadas las piezas de un acto, de a poco y sin otro hilo (dos hilos pintando dan tirones).
- c.rastro: si es una lista, apunta dónde quedó cada texto y cada muñeco (lo usa la prueba para vigilar que nada salga cortado).
"""
from __future__ import annotations

import math
import threading
import time
from collections import OrderedDict
from functools import partial
from typing import Any, Callable, Optional

import pygame

from alpha_football.ui import esqueleto as E
from alpha_football.ui import fondos
from alpha_football.ui import gol_animado as G
from alpha_football.ui import manga as M
from alpha_football.ui import marioneta
from alpha_football.ui import momentos_color as C
from alpha_football.ui import muneco as Y
from alpha_football.ui import personajes as PJ
from alpha_football.ui import vineta_viva as VV
from alpha_football.ui import vinetas as V
from alpha_football.ui.esqueleto import POSES, corriendo
from alpha_football.ui.gol_animado import _01, _acelera, _entre_poses, _estrella, _frena, _mix, _poli, _rebote, _suave
from alpha_football.ui.muneco import PAPEL, TINTA, ruido

W, H = M.ANCHO, M.ALTO
SUELO, ALTO = VV.SUELO, Y.ALTO
ROJO, ORO, CALIDO = M.ROJO, (255, 200, 60), (255, 214, 140)
VISIBLE = 696                                   # debajo va la barra de atajos

# ════════════════════════════════════════════════════════════ lo que se pinta una vez
_capas: OrderedDict = OrderedDict()
MAX_CAPAS = 420


def capa(clave: tuple, crear: Callable) -> pygame.Surface:
    s = _capas.get(clave)
    if s is None:
        s = _capas[clave] = crear()
        while len(_capas) > MAX_CAPAS:
            _capas.popitem(last=False)
    else:
        _capas.move_to_end(clave)
    return s


# ════════════════════════════════════════════════════════════ tiempo
def lento(t: float, desde: float, dura: float, factor: float = .25) -> float:
    """El reloj de la acción cuando la cámara va lenta entre `desde` y `desde + dura`; entra y sale con suavidad."""
    if t <= desde:
        return t
    borde = dura * .25

    def area(x):                                # lo que se pierde: la rampa de entrada, el centro y la de salida
        x = max(0, min(x, dura))
        a = min(x, borde)
        r = a * a / (2 * borde)
        r += max(0, min(x, dura - borde) - borde)
        if x > dura - borde:
            y = x - (dura - borde)
            r += y - y * y / (2 * borde)
        return r
    return t - (1 - factor) * area(t - desde)


def tramo(t: float, desde: float, dura: float, curva=_suave) -> float:
    return curva(_01((t - desde) / dura))


def _llega(u: float) -> float:
    """Velocidad pareja y frenado al final: así camina la gente."""
    u, k = _01(u), 1 / .85
    return u * k if u < .7 else .7 * k + k * ((u - .7) - (u - .7) ** 2 / .6)


# ════════════════════════════════════════════════════════════ cuerpos en movimiento
CICLO, APOYO = 400, .58                         # lo que avanza una zancada caminando y qué parte pisa cada pie
CICLO_CORRE = 896


def paso(d: float, **k) -> dict:
    """La pose de quien ha caminado `d`: el pie que pisa se queda en su sitio mientras el cuerpo pasa por encima."""
    f, medio = d / CICLO, CICLO * APOYO / 2 / ALTO

    def pie(g):
        g -= math.floor(g)
        if g < APOYO:
            u = g / APOYO
            return medio * (1 - 2 * u), 0, _mix(-16, 0, _01(u * 5)) if u < .5 else 26 * _acelera((u - .5) * 2)
        u = (g - APOYO) / (1 - APOYO)
        return -medio + 2 * medio * _suave(u), 40 * math.sin(math.pi * u), _mix(30, -16, _suave(u))
    c = math.cos(2 * math.pi * f)
    p = E._pose(**{**dict(to=4, pe=2, gi=34 - 8 * c, gp=62 + 6 * c, ca=3, d1=1, d2=1, b1=-4 - 24 * c, c1=20 - 8 * c, b2=6 + 24 * c, c2=22 + 8 * c), **k})
    t = E._tronco(p)
    for i, g in ((1, f), (2, f + .5)):
        x, sube, punta = pie(g)
        m, r = E._dos_huesos(t[f'cadera{i}'], (x, 312 - sube), E.MUSLO, E.CANILLA, -1)
        p.update({f'm{i}': m, f'r{i}': abs(r), f't{i}': punta})
    return p


def anda(t0: float, t1: float, x0: float, x1: float, luego: Any = 'parado', corre: bool = False, **k) -> tuple:
    """(pose(t), x(t)) de quien va de `x0` a `x1` y se queda en `luego` (nombre, pose o función del tiempo). Hacia la izquierda, en espejo."""
    final = luego if callable(luego) else (lambda t, p=POSES[luego] if isinstance(luego, str) else luego: p)
    cerca = 150 if corre else 80

    def x(t):
        return _mix(x0, x1, _llega((t - t0) / (t1 - t0)))

    def pose(t):
        falta = abs(x1 - x(t))
        if t >= t1 or falta < .5:
            return final(t)
        d = abs(x(t) - x0)
        va = corriendo(d / CICLO_CORRE % 1, **{'to': 12, **k}) if corre else paso(d, **k)
        return va if falta > cerca else E.intermedia(final(t), va, _suave(falta / cerca))
    return pose, x


def respira(p: Any, i: int = 0, fuerza: float = 1.0) -> Callable:
    """Quieto, pero vivo: el pecho y la cabeza se mueven despacio y sin ir a la par."""
    p = POSES[p] if isinstance(p, str) else p

    def pose(t):
        a, b = math.sin(t / 620 + i * 1.9), math.sin(t / 1130 + i * 2.7)
        return {**p, 'to': p['to'] + 1.6 * a * fuerza, 'ca': p['ca'] + 4.5 * b * fuerza, 'b1': p['b1'] - 2.4 * a * fuerza, 'b2': p['b2'] + 2.4 * a * fuerza}
    return pose


def habla(p: Any, desde: float, hasta: float, i: int = 0) -> Callable:
    quieto = respira(p, i)

    def pose(t):
        q = quieto(t)
        if desde < t < hasta:
            q = {**q, 'bo': .5 + .5 * math.sin(t / 58 + 2 * math.sin(t / 170)), 'ca': q['ca'] + 5 * math.sin(t / 210)}
        return q
    return pose


def serie(*claves) -> Callable:
    """Poses en orden: (ms, pose o función, curva)."""
    def pose(t):
        return _entre_poses([(ms, POSES[p] if isinstance(p, str) else p(t) if callable(p) else p, *(r or (_suave,))) for ms, p, *r in claves], t)
    return pose


ARRIBA = (POSES['festejo'], POSES['salto'], {**POSES['festejo'], 'm1': 44, 'r1': 96, 'm2': -6, 'r2': 70, 'b1': -164, 'c1': -8, 'b2': 128, 'c2': 40},
          {**POSES['salto'], 'b1': -150, 'c1': -20, 'a1': 1, 'm1': 34, 'r1': 70, 'm2': 40, 'r2': 80, 't2': 60})


def fiesta(i: int = 0, alto: float = 120, ritmo: float = 1.0) -> Callable:
    """Alguien que celebra: salta, sacude el puño o abre los brazos, nunca dos veces igual seguidas."""
    T = (880 + 70 * (i % 4)) / ritmo

    def pose(t):
        t += i * 330
        n, u = int(t // T), (t % T) / T
        que = ruido(n * 3 + i * 7 + 2)
        base = G.BAJA_PUNO
        if que < .62:
            v = _01((u - .24) / .5)
            p = _entre_poses([(0, base, _suave), (.18, G.AGACHADO, _suave), (.34, ARRIBA[int(que * 97) % 4], _frena), (.68, ARRIBA[int(que * 97) % 4], _suave),
                              (.8, G.AGACHADO, _suave), (1, base, _suave)], u)
            return {**p, 'altura': alto * (.75 + ruido(n + i) * .5) * 4 * v * (1 - v)}
        if que < .82:
            return _entre_poses([(0, base, _suave), (.28, G.ALZA_PUNO, _frena), (.5, base, _suave), (.78, G.ALZA_PUNO, _frena), (1, base, _suave)], u)
        return _entre_poses([(0, base, _suave), (.3, G.ABRE, _frena), (.65, G.ABRE2, _suave), (1, base, _suave)], u)
    return pose


def _mezcla(a: dict, b: dict, u: float) -> dict:
    return E.intermedia(a, b, u) if 0 < u < 1 else a if u <= 0 else b


def cambia(ms: float, antes: Callable, luego: Callable, dura: float = 260) -> Callable:
    """De un movimiento a otro sin salto."""
    return lambda t: antes(t) if t <= ms else luego(t) if t >= ms + dura else _mezcla(antes(t), luego(t), _suave((t - ms) / dura))


# ════════════════════════════════════════════════════════════ luz (se suma a lo que haya)
def _brillo(r: int, color: tuple) -> pygame.Surface:
    def crear():
        s = pygame.Surface((64, 64))
        for i in range(32, 0, -1):
            k = (1 - i / 32) ** 2
            pygame.draw.circle(s, [round(v * k) for v in color], (32, 32), i)
        return pygame.transform.smoothscale(s, (r * 2, r * 2))
    return capa(('brillo', r, color), crear)


def _filtro(tono: tuple, fuerza: float) -> pygame.Surface:
    """Esquinas más oscuras y un tono parejo: se multiplica al final."""
    def crear():
        s = pygame.Surface((80, 45))
        for y in range(45):
            for x in range(80):
                d = math.hypot((x - 39.5) / 40, (y - 22) / 24)
                k = 1 - fuerza * max(0, d - .55) ** 1.5
                s.set_at((x, y), [round(v * max(.2, k)) for v in tono])
        return pygame.transform.smoothscale(s, (W, H))
    return capa(('filtro', tono, fuerza), crear)


def _trozo(color: tuple, fase: int, r: int) -> pygame.Surface:
    def crear():
        g = fase * math.pi / 10
        lado, ancho = r * 4, max(.18, abs(math.cos(g)))
        s = pygame.Surface((lado * 3, lado * 3), pygame.SRCALPHA)
        k, a = lado * 1.5, g * .7 + .4
        pts = [(k + (x * math.cos(a) - y * math.sin(a)) * r * 3, k + (x * math.sin(a) + y * math.cos(a)) * r * 3)
               for x, y in ((-1, -.55 * ancho), (1, -.55 * ancho), (1, .55 * ancho), (-1, .55 * ancho))]
        tono = [round(v * (.72 + .28 * ancho)) for v in color]
        pygame.draw.polygon(s, tono, pts)
        pygame.draw.polygon(s, TINTA, pts, 4)
        return pygame.transform.smoothscale(s, (lado, lado))
    return capa(('trozo', color, fase, r), crear)


# ════════════════════════════════════════════════════════════ la cámara
PISO_CINTA = 598                         # dónde quedan los pies cuando entra la franja de abajo
MARGEN = 34                                                 # aire que queda por encima de una copa levantada

class Toma(VV.Cuadro):
    """Un cuadro de la escena. Sin pantalla solo anota qué hay que preparar."""

    def __init__(self, screen, e: Any, t: float, rastro: Optional[list] = None):
        super().__init__(screen, (0, 0, W, H), (640, SUELO - 280 / .8, .8))
        self.e, self.t, self.rastro = e, t, rastro
        self.dx = self.dy = 0.0
        self.van, self.lienzo = 0, None                     # muñecos pintados; luces por pintar
        self.pedidos: list = []                             # sin pantalla: [(marioneta, pose)] y funciones que pintan una capa
        self.uno, self.dos = tuple(e.ficha['principal']), tuple(e.ficha['secundario'])

    # ---- cámara
    def cam(self, *claves, golpes: tuple = (), vaiven: float = 5, sitio: float = 9e9, cabe: Optional[tuple] = None) -> None:
        """Claves (ms, x del mundo, altura en pantalla del piso, zoom[, curva]). `golpes`: (ms, fuerza) sacude la cámara.
        `sitio`: cuándo entra la cinta de abajo; la cámara se abre un poco para que no tape los pies.
        `cabe`: (desde, hasta, alto) no se acerca tanto que se corte lo que llega a `alto` del piso."""
        t = self.t
        a = b = claves[0]
        u = 0.0
        for p, q in zip(claves, claves[1:]):
            if t >= p[0]:
                a, b = p, q
                u = (q[4] if len(q) > 4 else _suave)(_01((t - p[0]) / (q[0] - p[0])))
        piso = _mix(a[2], b[2], u)
        self.cx, self.z = _mix(a[1], b[1], u), a[3] * (b[3] / a[3]) ** u
        if t > sitio - 250 and piso > PISO_CINTA:
            v = _suave(_01((t - sitio + 250) / 800))
            self.z *= 1 + (PISO_CINTA / piso - 1) * v
            piso = _mix(piso, PISO_CINTA, v)
        if cabe:
            v = _suave(_01((t - cabe[0]) / 260)) * _suave(_01((cabe[1] - t) / 260))
            self.z = _mix(self.z, min(self.z, (piso - MARGEN) / cabe[2]), v)
        self.cy = SUELO - (piso - H / 2) / self.z
        self.dx, self.dy = math.sin(t / 1300) * vaiven, math.sin(t / 970 + 1) * vaiven * .6       # nunca del todo quieta: cámara en mano
        for ms, f in golpes:
            k = 1 - (t - ms) / 460
            if 0 < k < 1:
                self.dx += math.sin((t - ms) * .085) * f * k * k
                self.dy += math.cos((t - ms) * .11) * f * k * k

    def m(self, x: float, y: float, prof: float = 1.0) -> tuple:
        z = self.z ** prof if prof != 1 else self.z
        return W / 2 + (x - self.cx) * z * (prof if prof != 1 else 1) + self.dx * prof, H / 2 + (y - self.cy) * self.z + self.dy * prof

    def capa(self, clave: tuple, crear: Callable) -> Optional[pygame.Surface]:
        if self.s is None:
            self.pedidos.append(lambda: capa(clave, crear))
            return None
        return capa(clave, crear)

    # ---- fondo y público
    def fondo(self, nombre: str, luz: str = 'noche', prof: float = .35, z0: float = .8, x0: float = 640, sube: float = 0, zoom: float = 1.0, suave: bool = False) -> None:
        colores, nombre = (self.uno, self.dos), fondos.de_talla(nombre, getattr(self.e, 'talla_casa' if nombre in fondos.SITIOS else 'talla', ''))
        if self.s is None:
            self.pedidos.append(partial(C.fondo, nombre, luz, colores, suave))
            return
        img = C.fondo(nombre, luz, colores, suave)
        k = max(1.0, 1.05 * zoom * (self.z / z0) ** prof)
        ancho, alto = C.ANCHO / k, C.ANCHO / k * H / W
        px = (C.ANCHO / W) / k
        x = C.ANCHO / 2 - ancho / 2 + ((self.cx - x0) * self.z * prof - self.dx * prof) * px
        piso = H / 2 + (SUELO - self.cy) * self.z
        y = (C.ALTO - alto) * .5 - ((piso - 640) * prof + sube + self.dy * prof) * px
        x, y = max(0, min(C.ANCHO - ancho, x)), max(0, min(C.ALTO - alto, y))
        ix, iy = int(x), int(y)
        w, h = min(C.ANCHO - ix, math.ceil(ancho) + 2), min(C.ALTO - iy, math.ceil(alto) + 2)
        r = pygame.transform.smoothscale(img.subsurface((ix, iy, w, h)), (math.ceil(w / px), math.ceil(h / px)))
        self.s.blit(r, (round((ix - x) / px), round((iy - y) / px)))

    def publico(self, y: float, prof: float = 1.35, escala: float = 1.3, salto: float = 24, filas: int = 2, colores: Optional[tuple] = None, detras: bool = True,
                desde: float = -9e9) -> None:
        """Filas de hinchas en primer plano (de espaldas) o al otro lado de la valla (`detras=False`, de cara)."""
        uno, dos = colores or (self.uno, self.dos)
        ancho_i = round(66 * escala)
        for f in range(filas):
            def crear(f=f):
                from alpha_football.ui import figuras_tinta as F
                n = 24
                c = F.Lienzo((n * ancho_i, round(270 * escala)), (1, 0, 0, 1, 0, 0))
                with PJ.con_paleta({**dict(zip(PJ.PIELES, C.PIEL)), 30: (44, 34, 34), 90: (120, 74, 44), 210: (232, 190, 96), 24: (30, 26, 34)}):
                    for i in range(n):
                        F.hincha(c, (i + .5) * ancho_i, 138 * escala, escala * (.92 + ruido(i + f * 40) * .16), uno if i % 5 else (255, 255, 255), dos, i * 5 + f * 31, True, detras)
                return c.s
            img = self.capa(('publico', uno, dos, f, escala, detras), crear)
            if img is None:
                continue
            sube = (1 - _rebote(_01((self.t - desde - f * 130) / 520))) * 320
            if sube > 318:
                continue
            dy = abs(math.sin(self.t / (290 + 34 * f) + f * 1.7)) * salto
            ancho = img.get_width()
            x = (-(self.cx - 640) * self.z * prof - f * 46 + self.dx * prof) % ancho - ancho
            while x < W:
                self.s.blit(img, (round(x), round(y - 138 * escala + f * 34 - dy + sube + self.dy * prof)))
                x += ancho

    # ---- muñecos
    def muneco(self, p, pose: dict, x: float, sube: float = 0, espejo: bool = False, s: float = 1.0, principal: bool = True) -> None:
        if p is None:
            return
        if self.s is None:
            self.pedidos.append((marioneta.de(p, espejo), pose))
            return
        px, py = self.m(x, SUELO - sube)
        self.van += 1
        # a los de atrás se les cambia la postura cada dos cuadros, por turnos; el sitio y la cámara siguen a toda velocidad
        turno = None if p is self.e.p or p is self.e.dt else (id(self.e), getattr(self.e, 'va', 0), self.van, int((self.t + self.van % 2 * 17) // 34))
        if self.rastro is not None and principal:
            h = marioneta.de(p, espejo).huesos(pose, px, py, self.z * s)
            r = 62 * self.z * s
            xs, ys = [q[0] for n, q in h.items() if n in ('cara', 'mano1', 'mano2')], [h['cara'][1] - r * 1.15, h['mano1'][1] - r * .3, h['mano2'][1] - r * .3]
            self.rastro.append(('muneco', p.clave, pygame.Rect(min(xs) - r, min(ys), max(xs) - min(xs) + 2 * r, py - min(ys)), (h['cara'][0], h['cara'][1], r)))
        marioneta.de(p, espejo).dibujar(self.s, pose, px, py, self.z * s, True, turno)

    def actor(self, p, f: Any, x: Any, sube: float = 0, espejo: bool = False, s: float = 1.0, sombra: bool = True, principal: bool = True, t: Optional[float] = None) -> dict:
        """`f`: pose(t), pose o nombre; `x`: número o x(t). Devuelve la pose que quedó."""
        t = self.t if t is None else t
        if p is None:
            return POSES['parado']
        if callable(f):
            pose, q, w = f(t), f(t - 55), f(t - 34)
            if q['manos'] == pose['manos'] and all(abs(q[k] - pose[k]) < 150 for k in ('b1', 'b2')):
                pose = {**pose, **{k: q[k] for k in ('b1', 'c1', 'b2', 'c2')}, 'ca': w['ca']}
        else:
            pose = POSES[f] if isinstance(f, str) else f
        x = x(t) if callable(x) else x
        if sombra:
            self.sombra(x, 120 * s, sube if sube > 60 else 0, sube if sube <= 60 else 0, pose['altura'])
        self.muneco(p, pose, x, sube, espejo, s, principal)
        return pose

    def siluetas(self, lista: tuple, fuerza: float = 1.0) -> None:
        """[(persona, pose, x, sube)] a contraluz: no se sabe si van o vienen."""
        if self.s is None:
            for p, pose, x, sube in lista:
                self.muneco(p, pose, x, sube)
            return
        hoja, real = capa(('hoja siluetas',), lambda: pygame.Surface((W, H), pygame.SRCALPHA)), self.s
        hoja.fill((0, 0, 0, 0))
        self.s = hoja
        try:
            for p, pose, x, sube in lista:
                self.muneco(p, pose, x, sube)
        finally:
            self.s = real
        k = round(255 - 225 * fuerza)
        hoja.fill((k, k, min(255, k + 14)), special_flags=pygame.BLEND_RGB_MULT)
        self.s.blit(hoja, (0, 0))

    def parte(self, p, pose: dict, cual: str, x: float, espejo: bool = False, sube: float = 0, s: float = 1.0) -> tuple:
        q = marioneta.de(p, espejo).huesos(pose, x, SUELO - sube, s)[cual]
        return q if not isinstance(q[0], tuple) else q[1]

    def manos(self, p, pose: dict, x: float, espejo: bool = False, sube: float = 0, s: float = 1.0) -> tuple:
        a, b = (self.parte(p, pose, n, x, espejo, sube, s) for n in ('mano1', 'mano2'))
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2

    def sombra(self, x: float, w: float = 120, aire: float = 0, piso: float = 0, altura: float = 0) -> None:
        img = self.capa(('sombra',), lambda: _mancha_sombra())
        if img is None:
            return
        k = 1 / (1 + (aire + max(0, altura)) / 260)
        px, py = self.m(x, SUELO - piso + 4)
        an, al = round(2 * w * self.z * (.6 + .4 * k)), round(44 * self.z * (.6 + .4 * k))
        if an > 4 and al > 2 and -an < px < W + an:
            r = pygame.transform.scale(img, (an, al))
            r.set_alpha(round(150 * k))
            self.s.blit(r, r.get_rect(center=(round(px), round(py))))

    # ---- cosas
    def imagen(self, img: Optional[pygame.Surface], x: float, y: float, s: float = 1.0, giro: float = 0, ancla: str = 'center', prof: float = 1.0, alfa: int = 255) -> None:
        """Una lámina puesta en el mundo. Girada, gira sobre su ancla ('center' o 'midbottom')."""
        if img is None or self.s is None or s <= .01 or alfa <= 0:
            return
        k = s * self.z
        px, py = self.m(x, y, prof)
        w, h = img.get_size()
        if px + w * k < -60 or px - w * k > W + 60:
            return
        if abs(giro) < .05:
            r = img if abs(k - 1) < .004 else pygame.transform.smoothscale(img, (max(1, round(w * k)), max(1, round(h * k))))
            q = r.get_rect(**{ancla: (round(px), round(py))})
        else:
            r = pygame.transform.rotozoom(img, giro, k)
            if ancla == 'midbottom':
                a = math.radians(giro)
                px, py = px - math.sin(a) * h * k / 2, py - math.cos(a) * h * k / 2
            q = r.get_rect(center=(round(px), round(py)))
        if alfa < 255:
            r = r.copy() if r is img else r
            r.set_alpha(alfa)
        self.s.blit(r, q)

    def poli(self, pts: list, color: tuple, borde: int = 0) -> None:
        if self.s is not None:
            q = [self.m(*p) for p in pts]
            pygame.draw.polygon(self.s, color, q)
            if borde:
                pygame.draw.lines(self.s, TINTA, True, q, max(1, round(borde * self.z)))

    # ---- luces
    def luz(self, x: float, y: float, r: float, color: tuple = CALIDO, fuerza: float = 1.0, mundo: bool = True) -> None:
        if self.s is None or fuerza <= .02:
            return
        if mundo:
            (x, y), r = self.m(x, y), r * self.z
        r = max(16, round(r / 24) * 24)
        img = _brillo(r, tuple(round(v * round(min(1, fuerza) * 12) / 12) for v in color))
        self.s.blit(img, (round(x - r), round(y - r)), special_flags=pygame.BLEND_RGB_ADD)

    def haces(self, color: tuple = CALIDO, n: int = 4, fuerza: float = .3, abre: float = .5, y0: float = -.1, ritmo: float = 1.0, junto: bool = False) -> None:
        """Los reflectores que barren la escena desde arriba. `junto`: se pintan de una vez con los `rayos` que vienen enseguida."""
        if self.s is None or fuerza <= .01:
            return
        s = capa(('lienzo haces',), lambda: pygame.Surface((320, 180)))
        s.fill((0, 0, 0))
        for i in range(n):
            x = (i + .5) / n * 320 - (self.cx - 640) * self.z * .05
            a = math.sin(self.t / 1500 * ritmo + i * 2.1) * abre
            for ancho, k in ((.16, .35), (.09, .35), (.04, .3)):
                pts = [(x - 3, y0 * 180), (x + 3, y0 * 180), (x + math.tan(a + ancho) * 230, 210), (x + math.tan(a - ancho) * 230, 210)]
                tono = [min(255, round(v * fuerza * (.45 + k * (1 if ancho < .1 else .5)))) for v in color]
                pygame.draw.polygon(s, tono, pts)
        if junto:
            self.lienzo = s
            return
        g = pygame.transform.smoothscale(pygame.transform.box_blur(s, 2), (W, H))      # desenfocado, para que no salgan escalones al agrandarlo
        self.s.blit(g, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def rayos(self, x: float, y: float, color: tuple = CALIDO, n: int = 16, fuerza: float = .3, gira: float = 9000) -> None:
        """Luz que sale de un punto del mundo, por detrás de lo que venga después."""
        if self.s is None or fuerza <= .01:
            return
        s, self.lienzo = self.lienzo, None
        if s is None:
            s = capa(('rayos',), lambda: pygame.Surface((320, 180)))
            s.fill((0, 0, 0))
        px, py = self.m(x, y)
        px, py, tono = px / 4, py / 4, [round(v * min(1, fuerza)) for v in color]
        for i in range(n):
            a, g = i * math.tau / n + self.t / gira * math.tau / 4, math.tau / n * (.18 + ruido(i + 3) * .2)
            pts = [(px, py), (px + math.cos(a - g) * 420, py + math.sin(a - g) * 420), (px + math.cos(a + g) * 420, py + math.sin(a + g) * 420)]
            pygame.draw.polygon(s, tono, pts)
        self.s.blit(pygame.transform.smoothscale(pygame.transform.box_blur(s, 2), (W, H)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)

    def flashes(self, n: int = 10, y0: float = 60, y1: float = 380, ritmo: float = 900, x0: float = 0, x1: float = W, r: float = 74) -> None:
        """Las cámaras de la tribuna."""
        for i in range(n):
            f = self.t / ritmo + ruido(i + 5)
            u, k = f % 1, int(f)
            if u < .2:
                x = x0 + ruido(i * 7 + k) * (x1 - x0)
                v = math.sin(u / .2 * math.pi)
                self.luz(x, y0 + ruido(i * 3 + k + 50) * (y1 - y0), r * (.6 + .6 * v), (255, 250, 235), v, mundo=False)

    def destello(self, desde: float, ms: float = 420, color: tuple = PAPEL, fuerza: float = 1.0) -> None:
        u = (self.t - desde) / ms
        if self.s is not None and 0 <= u < 1:
            s = capa(('blanco',), lambda: pygame.Surface((W, H)))
            s.fill(color)
            s.set_alpha(round(255 * fuerza * (1 - u) ** 1.7))
            self.s.blit(s, (0, 0))

    def tono(self, color: tuple = (255, 250, 246), fuerza: float = .8) -> None:
        img = self.capa(('filtro', color, fuerza), lambda: _filtro(color, fuerza))
        if img is not None:
            self.s.blit(img, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def oscuro(self, u: float, color: tuple = (8, 8, 26)) -> None:
        if self.s is not None and u > .01:
            s = capa(('negro',), lambda: pygame.Surface((W, H)))
            s.fill(color)
            s.set_alpha(round(255 * _01(u)))
            self.s.blit(s, (0, 0))

    # ---- partículas
    def colores(self) -> tuple:
        return self.uno, self.dos if sum(self.dos) > 90 else (240, 240, 240), (255, 214, 70), PAPEL, self.uno

    def confeti(self, desde: float, n: int = 120, colores: Optional[tuple] = None, y1: float = H, lento: float = 1.0) -> None:
        """Lluvia de papel que entra desde arriba; no aparece de golpe."""
        ms = self.t - desde
        if self.s is None or ms <= 0:
            return
        colores, lista = colores or self.colores(), []
        for i in range(n):
            v = (.15 + ruido(i + 3) * .16) * lento
            r = 3 + int(ruido(i + 90) * 4)
            y = ms * v * (.7 + r / 8) - 30 - ruido(i + 60) * 760
            if y < -30:
                continue
            y %= y1 + 60
            x = (ruido(i + 11) * 1500 + math.sin(ms / 520 + i) * 30 - (self.cx - 640) * self.z * (.3 + r / 12)) % 1400 - 60
            lista.append((_trozo(colores[i % len(colores)], int(ms / (52 + i % 5 * 11) + i) % 20, r), (round(x), round(y - 30))))
        self.s.blits(lista, False)

    def canon(self, desde: float, x: float, y: float, lado: float = 1, n: int = 60, fuerza: float = 1.0, colores: Optional[tuple] = None) -> None:
        """Un cañón de papel: sale disparado, se frena con el aire y cae."""
        ms = self.t - desde
        if self.s is None or not 0 < ms < 5200:
            return
        colores, lista, s = colores or self.colores(), [], ms / 1000
        for i in range(n):
            a = -math.pi / 2 + lado * (.18 + ruido(i + 9) * .75)
            v, k = (900 + ruido(i + 21) * 1300) * fuerza, 2.6
            d = v * (1 - math.exp(-k * s)) / k
            px = x + math.cos(a) * d + math.sin(ms / 300 + i) * 22 * min(1, s)
            py = y + math.sin(a) * d + 150 * max(0, s - .25) ** 1.35
            r = 3 + int(ruido(i + 90) * 4)
            if -20 < px < W and -20 < py < H:
                lista.append((_trozo(colores[i % len(colores)], int(ms / 45 + i) % 20, r), (round(px), round(py))))
        self.s.blits(lista, False)

    def fuegos(self, lista: tuple, piso: float = 700) -> None:
        """Fuegos artificiales: (ms en que revienta, x, y, color, tamaño), en la pantalla."""
        if self.s is None:
            return
        for k, (ms, x, y, color, r) in enumerate(lista):
            t = self.t - ms
            x -= (self.cx - 640) * self.z * .15
            if -620 < t < 0:                                   # sube silbando
                u = 1 + t / 620
                yy, vivo = _mix(piso, y, _frena(u)), 1 - u * .5
                pygame.draw.line(self.s, (255, 236, 190), (x + math.sin(u * 9) * 5, yy), (x + math.sin(u * 9 - .6) * 5, yy + 60 * vivo), 4)
                self.luz(x, yy, 48, CALIDO, .8, mundo=False)
            elif 0 <= t < 1900:
                u = t / 1900
                self.luz(x, y, r * 2.4, color, .95 * (1 - _01(t / 300)) + .5 * (1 - _01(t / 1500)), mundo=False)
                d = r * (1 - math.exp(-4.2 * u)) * 1.02
                for i in range(54):
                    a = i * math.tau / 54 + k
                    v = d * (.62 + .38 * ruido(i + k * 9)) if i % 3 else d * .5
                    px, py = x + math.cos(a) * v, y + math.sin(a) * v + 120 * u * u
                    largo = 46 * (1 - u) ** 2 + 6
                    if u > .55 and (int(t / 60) + i) % 3 == 0:      # se apagan titilando
                        continue
                    tono = [min(255, round(q + (255 - q) * max(0, .6 - u))) for q in color]
                    tono = [round(q * (1 - u ** 3)) for q in tono]
                    if sum(tono) > 60:
                        pygame.draw.line(self.s, tono, (px, py), (px - math.cos(a) * largo, py - math.sin(a) * largo - 6 * u), 6 if u < .3 else 5 if u < .6 else 4)

    def humo(self, x: float, y: float, color: tuple, desde: float = 0, n: int = 9, alto: float = 420, r: float = 90) -> None:
        """Bengala: bocanadas de color que suben y se abren."""
        img = self.capa(('humo', color), lambda: _bocanada(color))
        if img is None or self.t < desde:
            return
        for i in range(n):
            f = (self.t - desde) / 2600 - i / n
            if f < 0:
                continue
            u = f % 1
            px, py = self.m(x + math.sin(u * 5 + i * 2) * 46 * u + 60 * u, y - alto * u)
            lado = round(2 * r * (.35 + u) * self.z)
            q = pygame.transform.scale(img, (lado, lado))
            q.set_alpha(round(150 * math.sin(math.pi * min(1, u * 1.1 + .06))))
            self.s.blit(q, (round(px - lado / 2), round(py - lado / 2)))

    def chispas(self, x: float, y: float, desde: float, n: int = 18, fuerza: float = 1.0, color: tuple = (120, 200, 255), dura: float = 700, abre: float = math.pi, cae: float = 700) -> None:
        """Salpicadura (agua, champaña, pasto) desde un punto del mundo."""
        ms = self.t - desde
        if self.s is None or not 0 < ms < dura:
            return
        s, u = ms / 1000, ms / dura
        for i in range(n):
            a, v = -math.pi / 2 + (ruido(i + 5) - .5) * abre, (260 + ruido(i + 31) * 620) * fuerza
            px, py = self.m(x + math.cos(a) * v * s, y + math.sin(a) * v * s + cae * s * s)
            r = (4 + ruido(i + 60) * 9) * (1 - u) * self.z + 1
            pygame.draw.circle(self.s, TINTA, (px, py), r + 2)
            pygame.draw.circle(self.s, color, (px, py), r)

    def lluvia(self, n: int = 90, piso: float = 640) -> None:
        if self.s is None:
            return
        for i in range(n):
            v, largo = 1.1 + ruido(i + 5) * .6, 30 + ruido(i + 9) * 44
            y = (ruido(i + 40) * 880 + self.t * v) % 880 - 80
            x = ruido(i + 77) * (W + 200) - y * .26
            pygame.draw.line(self.s, (170, 200, 240) if i % 3 else (226, 238, 255), (x, y), (x - largo * .26, y + largo), 2 if i % 4 else 3)
        for i in range(12):
            u = (self.t / 520 + ruido(i + 3)) % 1
            pygame.draw.ellipse(self.s, (170, 196, 230), (50 + i * 106 - 30 * u, piso + ruido(i + 60) * 44 - 7 * u, 60 * u + 2, 14 * u + 2), 2)

    def velocidad(self, fuerza: float = 1.0, color: tuple = PAPEL, izq: bool = True) -> None:
        """Líneas de carrera que cruzan la pantalla."""
        if self.s is None or fuerza <= .03:
            return
        for i in range(20):
            largo, v = (160 + ruido(i + 40) * 460) * fuerza, 1.6 + ruido(i + 3) * 1.8
            x, y = (ruido(i * 3 + 1) * 2200 + self.t * v) % 2300 - 500, 30 + ruido(i + 9) * 620
            x = W - x if izq else x
            g = (1.5 + ruido(i + 80) * 3) * fuerza
            _poli(self.s, [(x, y), (x + largo, y - g), (x + largo * 1.04, y), (x + largo, y + g)], color)

    def bandera(self, x: float, y: float, largo: float = 300, giro: float = 0, fase: float = 0, asta: float = 1.0, uno: Optional[tuple] = None, dos: Optional[tuple] = None) -> None:
        """Una bandera del club que ondea; (x, y) es donde la agarran."""
        if self.s is None:
            return
        uno, dos = uno or self.uno, dos or self.dos
        a = math.radians(giro)
        ux, uy = math.sin(a), -math.cos(a)                      # hacia la punta del asta
        px, py = math.cos(a), math.sin(a)
        alto = largo * .62

        def q(u, v):
            onda = math.sin(self.t / 150 + fase - u * 5.2) * largo * .055 * (.2 + u)
            b = largo * asta - v * alto + onda
            return self.m(x + ux * b + px * u * largo * .95, y + uy * b + py * u * largo * .95 + u * u * largo * .06)
        n = 9
        for i in range(n):
            u, w = i / n, (i + 1) / n
            sombra = .86 + .14 * math.sin(self.t / 150 + fase - u * 5.2 + 1)
            for v0, v1, color in ((0, .34, uno), (.34, .67, dos), (.67, 1, uno)):
                pygame.draw.polygon(self.s, [round(k * sombra) for k in color], [q(u, v0), q(w, v0), q(w, v1), q(u, v1)])
        orilla = [q(i / n, 0) for i in range(n + 1)] + [q(i / n, 1) for i in range(n, -1, -1)]
        g = max(2, round(6 * self.z))
        pygame.draw.lines(self.s, TINTA, True, orilla, g)
        pygame.draw.line(self.s, TINTA, self.m(x - ux * 40, y - uy * 40), self.m(x + ux * largo * (asta + .04), y + uy * largo * (asta + .04)), g * 2)

    # ---- letras
    def _anota(self, que: str, r) -> None:
        if self.rastro is not None:
            self.rastro.append((que, pygame.Rect(r)))

    def letrero(self, t: str, px: int = 130, fondo: tuple = ROJO, letra: tuple = PAPEL, ancho: int = 1160) -> Optional[pygame.Surface]:
        def crear():
            p = px
            while p > 40 and M.fuente(p, 'titulo').size(t)[0] > ancho - 100:
                p -= 4
            w, h = M.fuente(p, 'titulo').size(t)
            s = pygame.Surface((w + 100, h + 30), pygame.SRCALPHA)
            q = s.get_rect()
            M.poligono(s, [(30, 0), (q.w - 1, 0), (q.w - 30, q.h - 1), (0, q.h - 1)], TINTA)
            M.poligono(s, [(34, 6), (q.w - 9, 6), (q.w - 33, q.h - 7), (8, q.h - 7)], PAPEL)
            M.poligono(s, [(40, 12), (q.w - 18, 12), (q.w - 39, q.h - 13), (17, q.h - 13)], fondo)
            f = M.fuente(p, 'titulo')
            sombra = f.render(t, True, TINTA)
            for d in (3, 6):
                s.blit(sombra, sombra.get_rect(center=(q.centerx + d, q.centery + 4 + d)))
            M.texto(s, t, (q.centerx, q.centery + 4), p, 'titulo', letra, 'center')
            return s
        return self.capa(('letrero', t, px, tuple(fondo), ancho), crear)

    def estampa(self, t: str, centro: tuple, desde: float, px: int = 130, giro: float = 3, fondo: tuple = ROJO, letra: tuple = PAPEL, ancho: int = 1160, hasta: float = 9e9) -> None:
        """Un rótulo que cae sobre la página; al irse sigue de largo."""
        img = self.letrero(t, px, fondo, letra, ancho)
        ms = self.t - desde
        if img is None or ms < 0 or self.t > hasta + 200:
            return
        u = _01(ms / 230)
        k = _mix(2.7, 1, _acelera(u)) if u < 1 else 1 + .05 * math.exp(-(ms - 230) / 130) * math.cos((ms - 230) / 38)
        r = pygame.transform.rotozoom(img, giro, k)
        d = 11 * max(0, 1 - (ms - 230) / 300) if u >= 1 else 0
        x = centro[0] + math.sin(ms * .1) * d - 1700 * _acelera((self.t - hasta) / 200)
        if u < 1:
            r.set_alpha(round(255 * _01(u * 2.2)))
        q = r.get_rect(center=(round(x), round(centro[1] + math.cos(ms * .13) * d)))
        self.s.blit(r, q)
        if ms > 600 and self.t < hasta:
            self._anota('texto', q)

    def cinta(self, desde: float, grande: str, chico: str = '', y: int = 626) -> None:
        """La franja de abajo que dice qué pasó, con los colores del club."""
        if self.s is None or self.t < desde:
            return
        dy = round((1 - _rebote(_01((self.t - desde) / 460))) * 190)
        for k, color in ((20, PAPEL), (14, self.uno), (5, TINTA)):
            pygame.draw.polygon(self.s, color, [(0, y - k + 8 + dy), (W, y - k - 8 + dy), (W, H + 60), (0, H + 60)])
        n = _01((self.t - desde - 120) / 380)
        r = M.texto(self.s, grande, (W // 2, y + (23 if chico else 36) + dy), 36, 'titulo', PAPEL, 'center', 1200, 20)
        self._anota('texto', r.move(0, -dy))
        if chico and n > 0:
            r = M.texto(self.s, chico, (W // 2, y + 57 + dy), 19, 'texto', (232, 232, 238), 'center', 1200, 15)
            self._anota('texto', r.move(0, -dy))

    def titular(self, desde: float, texto: str, x: int = 40, y: int = 40, hasta: float = 9e9) -> None:
        """Cartela de narrador; las letras salen de a poco."""
        if self.s is None or not desde <= self.t < hasta + 240:
            return
        t = self.t
        f = M.fuente(24, 'negrita')
        w = min(880, f.size(texto)[0] + 52)
        fuera = _acelera((t - hasta) / 240) * (w + x + 20)
        r = pygame.Rect(round(x - fuera), y, round(w * _frena(_01((t - desde) / 280))), 54)
        pygame.draw.rect(self.s, TINTA, r.move(5, 5))
        pygame.draw.rect(self.s, (255, 250, 226), r)
        pygame.draw.rect(self.s, self.uno, (r.x, r.y, min(r.w, 10), r.h))
        pygame.draw.rect(self.s, TINTA, r, 3)
        if r.width > w - 4:
            n = int((t - desde - 180) / 20)
            if n > 0:
                M.texto(self.s, texto[:n], (r.x + 26, r.centery), 24, 'negrita', ancla='midleft', ancho=w - 38, minimo=16)
            self._anota('texto', r.move(round(fuera), 0))

    def globo(self, desde: float, texto: str, r: tuple, punta: tuple, hasta: float = 9e9) -> None:
        """Lo que alguien dice. `punta`: hacia dónde señala, en la pantalla."""
        if self.s is None or not desde <= self.t < hasta + 160:
            return
        k = _rebote(_01((self.t - desde) / 280)) * (1 - _acelera((self.t - hasta) / 160))
        r = pygame.Rect(r)
        q = pygame.Rect(0, 0, max(2, round(r.width * k)), max(2, round(r.height * k)))
        q.center = r.center
        base = min(max(punta[0], q.x + 44), q.right - 44)
        y = q.bottom - 6 if punta[1] > q.centery else q.y + 6
        if k > .5:
            _poli(self.s, [(base - 25, y), (base + 25, y), punta], TINTA)
        pygame.draw.rect(self.s, TINTA, q.inflate(9, 9), border_radius=32)
        pygame.draw.rect(self.s, PAPEL, q, border_radius=28)
        if k > .5:
            _poli(self.s, [(base - 17, y - 2), (base + 17, y - 2), (_mix(base, punta[0], .82), _mix(y, punta[1], .82))], PAPEL)
        if k > .9:
            px = 25
            while px > 16 and len(M.lineas(texto, r.width - 44, px, 'negrita')) * px * 1.22 > r.height - 16:
                px -= 1
            ls = M.lineas(texto, r.width - 44, px, 'negrita')
            for i, ln in enumerate(ls):
                M.texto(self.s, ln, (r.centerx, r.centery + (i - (len(ls) - 1) / 2) * px * 1.2), px, 'negrita', ancla='center')
            self._anota('texto', r)

    def cifra(self, n: Any, px: int = 430, color: Optional[tuple] = None) -> Optional[pygame.Surface]:
        """Número gigante de los colores del club, dígito a dígito para que contar no cueste."""
        color = color or self.uno
        partes = [self.capa(('digito', d, px, color), lambda d=d: _digito(d, px, color)) for d in str(n)]
        if self.s is None:
            for d in '0123456789':
                self.capa(('digito', d, px, color), lambda d=d: _digito(d, px, color))
            return None
        junta = round(px * .07)
        s = pygame.Surface((sum(p.get_width() for p in partes) - junta * (len(partes) - 1), partes[0].get_height()), pygame.SRCALPHA)
        x = 0
        for p in partes:
            s.blit(p, (x, 0))
            x += p.get_width() - junta
        return s


def _digito(d: str, px: int, color: tuple) -> pygame.Surface:
    f = M.fuente(px, 'titulo')
    w, h = f.size(str(d))
    s = pygame.Surface((w + 60, h + 60), pygame.SRCALPHA)
    negro, blanco = f.render(str(d), True, TINTA), f.render(str(d), True, PAPEL)
    for i in range(24):
        a = i * math.tau / 24
        s.blit(negro, (30 + math.cos(a) * 20 + 5, 30 + math.sin(a) * 20 + 6))
    for i in range(24):
        a = i * math.tau / 24
        s.blit(blanco, (30 + math.cos(a) * 11, 30 + math.sin(a) * 11))
    s.blit(f.render(str(d), True, color), (30, 30))
    return s


def _mancha_sombra() -> pygame.Surface:
    s = pygame.Surface((160, 50), pygame.SRCALPHA)
    for i in range(12):
        pygame.draw.ellipse(s, (10, 8, 34, 40 + i * 18), (i * 5, i * 1.6, 160 - i * 10, 50 - i * 3.2))
    return s


def _bocanada(color: tuple) -> pygame.Surface:
    s = pygame.Surface((128, 128), pygame.SRCALPHA)
    for i in range(16):
        k = i / 16
        pygame.draw.circle(s, (*[round(v + (255 - v) * k * .4) for v in color], round(14 + 200 * k * k)), (64 - 6 * k, 64 - 8 * k), 62 * (1 - k * .8))
    return s


# ════════════════════════════════════════════════════════════ preparar de a poco
def una_capa(p: Callable):
    """Generador: hace una lámina. Los fondos tardan varios cuadros y no usan letras: van en un hilo y mientras tanto devuelve 'espera'."""
    if getattr(p, 'func', None) is not C.fondo or C.hecho(*p.args):
        p()
        yield
        return
    h = threading.Thread(target=p, daemon=True)
    h.start()
    while h.is_alive():
        h.join(.002)
        yield 'espera'


def preparar_capas(e: Any, escenas: list):
    """Generador: los fondos, rótulos y decorados de todas las escenas (lo que tarda), con la pantalla tapada."""
    for escena, ms in escenas:
        for t in range(0, int(ms) + 1, 120):
            c = Toma(None, e, t)
            escena(e, c, t)
            for p in c.pedidos:
                if callable(p):
                    yield from una_capa(p)


def preparar(e: Any, escena: Callable, hasta: float):
    """Generador: las piezas de los muñecos de una escena; cada `next` pinta a lo sumo una."""
    for t in range(0, int(hasta) + 1, 24):
        c = Toma(None, e, t)
        escena(e, c, t)
        for p in c.pedidos:
            if not callable(p):
                while not p[0].adelantar(p[1]):
                    yield
        yield
