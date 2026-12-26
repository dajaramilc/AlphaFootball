# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — ESCENAS DE LOS MENÚS
Los dibujos grandes del menú principal y de las secciones de la carrera, cada uno con el color de lo suyo: el fondo
pintado va en dos tonos (`_fondo`) y las figuras, encima, a todo color. Mismas medidas que laminas.py: 960 × 600.

`poner` las pinta en el hilo de vinetas.py y las hace aparecer; con las animaciones apagadas se dibujan en el acto.
Las del menú principal (MODOS) se mueven: `alistar` pinta sus capas una vez y `mover` las acomoda en cada cuadro.
"""
from __future__ import annotations

import logging
import math
from collections import OrderedDict
from typing import Any, Callable, Optional

import pygame

from alpha_football.ui import esqueleto as E, figuras_tinta as F, fondos, laminas as L, manga as M, vinetas

logger = logging.getLogger(__name__)
PAPEL, TINTA = M.PAPEL, M.TINTA
MS_APARECER = 200
_MAX = 48
_hechas: OrderedDict = OrderedDict()          # clave -> [imagen, instante en que se vio por primera vez]


# ════════════════════════════════════════════════════════════ poner en pantalla
def _pintar(clave: tuple, w: int, h: int, pintar: Callable) -> None:
    try:
        img = L.encuadrar(pintar, w, h)
    except Exception as e:
        logger.error(f"No se pudo dibujar la escena {clave[0]}: {e}", exc_info=True)
        img = None
    _hechas[clave] = [img, None]
    while len(_hechas) > _MAX:
        _hechas.popitem(last=False)


def preparar(clave: tuple, tam: tuple, pintar: Callable, turno: int = 3) -> None:
    """La deja pintándose para cuando haga falta."""
    k = (*clave, *tam)
    if k not in _hechas:
        vinetas.encargar(('menú', *k), lambda: _pintar(k, *tam, pintar), turno)


def lista(clave: tuple, tam: tuple) -> bool:
    return (*clave, *tam) in _hechas


def imagen(clave: tuple, tam: tuple, pintar: Callable, ya: bool = False) -> tuple:
    """(imagen o None si aún no está, 0-1 de cuánto ha aparecido)."""
    k = (*clave, *tam)
    if ya and k not in _hechas:
        _pintar(k, *tam, pintar)
    d = _hechas.get(k)
    if d is None:
        preparar(clave, tam, pintar, 0)
        return None, 0.0
    ahora = pygame.time.get_ticks()
    if d[1] is None:
        d[1] = ahora - (MS_APARECER if ya else 0)
    return d[0], min(1.0, (ahora - d[1]) / MS_APARECER)


def poner(screen, rect, clave: tuple, pintar: Callable, fondo: tuple = M.TONO, ya: bool = False) -> None:
    """La escena en `rect`; mientras se pinta, el color `fondo`."""
    r = pygame.Rect(rect)
    img, k = imagen(clave, r.size, pintar, ya)
    if img is None or k < 1:
        pygame.draw.rect(screen, fondo, r)
    if img is not None:
        img.set_alpha(None if k >= 1 else round(255 * k))
        screen.blit(img, r.topleft)


# ════════════════════════════════════════════════════════════ piezas
def _fondo(c, nombre: str, oscuro: tuple, claro: tuple, zoom: float = 1.0, cx: float = .5, cy: float = .5) -> None:
    """El fondo pintado en dos tonos: su negro pasa a `oscuro` y su blanco a `claro`."""
    L._escenario(c, nombre, (), zoom, cx, cy) or L._cielo(c, (150, 150, 150))
    c.s.fill([max(0, b - a) for a, b in zip(oscuro, claro)], special_flags=pygame.BLEND_RGB_MULT)
    c.s.fill(oscuro, special_flags=pygame.BLEND_RGB_ADD)


def _quien(clave: str, uno: tuple, dos: tuple, dorsal: int = 10, diseno: str = 'liso') -> F.Persona:
    club = {'nombre': clave, 'principal': uno, 'secundario': dos, 'diseno': diseno, 'pantalon': dos, 'medias': uno}
    return F.persona({'id': clave, 'nombre': clave, 'dorsal': dorsal}, club)


def _camiseta(c, x: float, y: float, e: float, uno: tuple, dos: tuple, n: Any = '', giro: float = 0) -> None:
    with c.en(x, y, giro, e):
        ropa = {'uno': uno, 'dos': dos, 'diseno': 'liso'}
        c.forma([(-34, -44, 1), (-78, -22), (-68, 14, 1), (-42, 4), (-42, 90, 1), (42, 90, 1), (42, 4), (68, 14, 1),
                 (78, -22), (34, -44, 1), (0, -30)], uno, 4,
                lambda: (c.forma([(-90, -30), (-30, -44), (-26, 100), (-90, 100)], L.TRAMA, 0),))
        c.linea((-40, 84), (40, 84), 8, dos)
        if n != '':
            c.texto(n, 0, 34, 70, F._color_numero(ropa)[0])


# ════════════════════════════════════════════════════════════ los modos del menú principal
# Cada escena son capas pintadas una sola vez en el taller (`_capas_…`) y una función que en cada cuadro solo las mueve
# (`_mover_…`). Miden 810 × 720 y se piensan en las unidades de las láminas (600 de alto), desde la X0.
TAM = (810, 720)
K, X0 = TAM[1] / 600, 128


def _px(x: float, y: float) -> tuple:
    return (x - X0) * K, y * K


class Pieza:
    """Una capa recortada a lo que tiene pintado. `pon` la deja con su origen en (x, y), en unidades."""

    def __init__(self, img: pygame.Surface, dx: float = 0, dy: float = 0):
        self.img, self.dx, self.dy = img, dx, dy

    def esquina(self, x: float, y: float) -> tuple:
        px, py = _px(x, y)
        return round(px + self.dx), round(py + self.dy)

    def pon(self, s, x: float, y: float) -> None:
        s.blit(self.img, self.esquina(x, y))

    def silueta(self, color: tuple) -> 'Pieza':
        return Pieza(pygame.mask.from_surface(self.img, 100).to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0)), self.dx, self.dy)


def pieza(pintar: Callable, caja: tuple, giro: float = 0, k: float = K) -> Pieza:
    """Lo que pinta `pintar(c)` alrededor de su origen; `caja`: (x0, y0, x1, y1) en unidades, ya con el giro."""
    x0, y0, x1, y1 = caja
    z = 2 * k
    c = F.Lienzo((math.ceil((x1 - x0) * z), math.ceil((y1 - y0) * z)), (z, 0, 0, z, -x0 * z, -y0 * z), round(12 * k / K))
    with c.en(0, 0, giro):
        pintar(c)
    r = c.s.get_bounding_rect().inflate(4, 4).clip(c.s.get_rect())
    img = pygame.transform.smoothscale(c.s.subsurface(r), (max(1, round(r.w / 2)), max(1, round(r.h / 2))))
    return Pieza(img, x0 * k + r.x / 2, y0 * k + r.y / 2)


def _lamina(pintar: Callable) -> pygame.Surface:
    return L.encuadrar(pintar, *TAM, foco=(X0 + TAM[0] / K / 2, 300)).convert()


def _01(x: float) -> float:
    return max(0.0, min(1.0, x))


def _suave(x: float) -> float:
    x = _01(x)
    return x * x * (3 - 2 * x)


# ---- movimientos que comparten
def mecer(s, img: pygame.Surface, x: int, y: int, lado: float) -> None:
    """Cuelga `img` de su borde de arriba: abajo queda corrida `lado` píxeles."""
    w, h, n = *img.get_size(), abs(round(lado))
    for i in range(n + 1):
        y0, y1 = h * i // (n + 1), h * (i + 1) // (n + 1)
        s.blit(img, (x + (i if lado > 0 else -i), y + y0), (0, y0, w, y1 - y0))


def brillo(s, silueta: pygame.Surface, x: int, y: int, u: float, ancho: int = 60, caida: float = .5) -> None:
    """Una franja de luz que cruza la silueta de izquierda a derecha mientras `u` va de 0 a 1."""
    w, h = silueta.get_size()
    if not 0 < u < 1:
        return
    x0 = -ancho + (w + ancho + h * caida) * u
    for fila in range(0, h, 3):
        a = max(0, int(x0 - fila * caida))
        b = min(w, int(x0 - fila * caida) + ancho)
        if b > a:
            s.blit(silueta, (x + a, y + fila), (a, fila, b - a, 3))


def trozos(colores: tuple) -> list:
    """Papelitos ya pintados: por color, dando la vuelta en 10 pasos."""
    from alpha_football.ui import momentos_motor as MM
    return [[MM._trozo(tuple(c), f, r) for f in range(10)] for c in colores for r in (6, 9)]


def papelitos(s, lista: list, t: float, n: int = 40, zona: tuple = (0, 0, *TAM), prisa: float = 1.0) -> None:
    """Confeti que cae sin parar. Todo sale de `t`: el mismo instante da siempre el mismo dibujo."""
    x0, y0, w, h = zona
    for i in range(n):
        a, b = i * .6180339 % 1, i * .7548776 % 1
        y = (b * (h + 60) + t * (70 + 70 * a) * prisa) % (h + 60) - 30
        x = a * w + math.sin(t * (.8 + b) + i) * 26
        img = lista[i % len(lista)][int(t * (6 + 8 * b) + i) % 10]
        s.blit(img, (x0 + x - img.get_width() / 2, y0 + y - img.get_height() / 2))


def rayos(s, cx: float, cy: float, color: tuple, giro: float, n: int = 18, desde: float = 60, ancho: float = .5) -> None:
    """Rayos que giran alrededor de (cx, cy), en píxeles. No todos miden igual."""
    for i in range(n):
        a = 2 * math.pi * i / n + giro
        g = math.pi / n * ancho * (.6 + .7 * (i * .6180339 % 1))
        p = [(cx + math.cos(a) * desde, cy + math.sin(a) * desde), (cx + math.cos(a - g) * 1100, cy + math.sin(a - g) * 1100),
             (cx + math.cos(a + g) * 1100, cy + math.sin(a + g) * 1100)]
        pygame.draw.polygon(s, color, p)
        pygame.draw.aalines(s, color, True, p)


def _bola(r: float) -> list:
    """El balón en 24 giros."""
    return [pieza(lambda c: F.balon(c, 0, 0, r), (-r * 1.3, -r * 1.3, r * 1.3, r * 1.3), i * 15) for i in range(24)]


def _pica(t: float, dura: float) -> float:
    """0 en el piso y 1 en lo más alto de un bote que dura `dura`."""
    u = t / dura % 1
    return 4 * u * (1 - u)


def _sombra(s, x: float, y: float, rx: float) -> None:
    px, py = _px(x, y)
    pygame.draw.ellipse(s, TINTA, (px - rx * K, py - rx * .13 * K, rx * 2 * K, rx * .26 * K))


class _Titere:
    """Un muñeco de marioneta.py en unidades de lámina: `alto` es la misma escala de figuras_tinta.cuerpo."""

    def __init__(self, clave: str, uno: tuple, dos: tuple, dorsal: int, alto: float, espejo: bool = False):
        from alpha_football.ui import marioneta, muneco as Y
        p = _quien(clave, uno, dos, dorsal)
        ropa = Y.uniforme({'principal': uno, 'secundario': dos, 'diseno': 'liso', 'pantalon': dos, 'medias': uno})
        self.m = marioneta.Marioneta(Y.Persona(p.rasgos, ropa, vinetas._dorsal(dorsal, uno), ('menú', clave)), espejo)
        self.zoom, self.lado = alto * F.ESCALA * K / Y.ALTO, -1 if espejo else 1
        self.k = self.zoom * self.m.talla * Y.ALTO

    def huesos(self, pose: dict, x: float, y: float) -> dict:
        return self.m.huesos(pose, *_px(x, y), self.zoom)

    def pon(self, s, pose: dict, x: float, y: float, turno: Optional[tuple] = None) -> None:
        self.m.dibujar(s, pose, *_px(x, y), self.zoom, turno=turno)

    def alcanza(self, pose: dict, x: float, y: float, meta: tuple) -> dict:
        """La pose con la mano 2 en `meta` (en unidades) y los pies en (x, y)."""
        h = E.esqueleto(pose)
        (cx, cy), (mx, my) = _px(x, y), _px(*meta)
        punto = ((mx - cx) * self.lado / self.k, (my - cy) / self.k + h['piso'])
        b, c = E._dos_huesos(h['hombro2'], punto, E.BRAZO, E.ANTEBRAZO, 1)
        return {**pose, 'b2': b, 'c2': c}


# ---- cargar: el vestuario, con las camisetas colgadas
_COLGADAS = ((262, 2.0, (240, 196, 60), TINTA, 7), (742, 2.0, PAPEL, (179, 0, 36), 9), (500, 2.7, (46, 104, 178), PAPEL, 10))


def _capas_cargar() -> dict:
    def fondo(c):
        _fondo(c, 'vestuario', (12, 30, 62), (150, 188, 232), 1.25, .5, .2)
        c.tubo([(-20, 90), (980, 90)], [9, 9], (120, 120, 120), 6)

    def colgada(e, uno, dos, n):
        def pintar(c):
            c.tubo([(0, e * 6 + 2), (14, 16), (0, 210 - e * 60), (0, 210 - e * 34)], [6, 6, 6, 6], (225, 225, 225), 4)
            _camiseta(c, 0, 210, e, uno, dos, n)
        return pieza(pintar, (-230, -10, 230, 480))
    ropa = [colgada(*q[1:]) for q in _COLGADAS]
    return {'fondo': _lamina(fondo), 'ropa': ropa, 'sombra': [p.silueta((6, 16, 40, 90)) for p in ropa],
            'luz': [p.silueta((255, 255, 255, 120)) for p in ropa]}


def _mover_cargar(s, q: dict, t: float) -> None:
    s.blit(q['fondo'], (0, 0))
    turno, u = divmod(t / 2.4, 1)                         # cada tanto alguien le da un tirón a una
    for i, (x, e, *_r) in enumerate(_COLGADAS):
        lado = math.sin(t * 1.9 + i * 1.7) * 9 * e / 2
        if int(turno) % 3 == (i + 2) % 3:
            lado += math.sin(u * math.pi * 5) * 46 * (1 - u) ** 2 * min(1, u * 8)
        p = q['ropa'][i]
        px, py = p.esquina(x, 90)
        mecer(s, q['sombra'][i].img, px + 34, py + 18, lado * .7)
        mecer(s, p.img, px, py, lado)
        if int(turno) % 3 == (i + 2) % 3 and abs(lado) < 90:
            brillo(s, q['luz'][i].img, px + round(lado / 2), py, (u - .3) / .5, 44)


# ---- amistoso: el apretón de manos y el balón que pica
def _capas_amistoso() -> dict:
    uno = _Titere('amigo uno', (238, 120, 44), PAPEL, 8, 1.35)
    dos = _Titere('amigo dos', PAPEL, (20, 104, 118), 5, 1.35, True)
    q = {'fondo': _lamina(lambda c: _fondo(c, 'entrenamiento', (14, 82, 92), (206, 240, 238), 1.1, .5, .4)), 'bola': _bola(34),
         'uno': uno, 'dos': dos}
    for i in range(40):
        for x in _amigos(q, i * .17):
            x[0].m.preparar([x[1]])
    return q


def _amigos(q: dict, t: float) -> list:
    """[(títere, pose, x)]: se sacuden la mano, asienten y hablan por turnos."""
    sacude = max(0, math.sin(t * .9)) ** .6 * math.sin(t * 9) * 15
    res = []
    for i, (cual, x) in enumerate((('uno', 352), ('dos', 628))):
        habla = math.sin(t * 1.05 + i * math.pi) > .25
        a = math.sin(t * 1.7 + i)
        pose = {**E.POSES['da_la_mano'], 'to': 5 + 1.6 * a, 'ca': 4 + 5 * math.sin(t * 2.3 + i * 2), 'b1': -10 + 3 * a,
                'bo': .5 + .5 * math.sin(t * 13 + i) if habla else 0}
        res.append((q[cual], q[cual].alcanza(pose, x, 566, (478 + 24 * i, 292 + sacude)), x))
    return res


def _mover_amistoso(s, q: dict, t: float) -> None:
    s.blit(q['fondo'], (0, 0))
    alto = _pica(t, .92)
    for x in (352, 628):
        _sombra(s, x, 566, 110)
    for titere, pose, x in reversed(_amigos(q, t)):
        titere.pon(s, pose, x, 566)
    _sombra(s, 490, 588, 40 - 18 * alto)
    x, y = _px(490, 590)
    u = t / .92 % 1
    if u < .3:                                            # el pasto que levanta
        for i in range(7):
            a = math.pi * (1.12 + .76 * i / 6)
            d, g = 34 + 60 * u / .3, 12 * (1 - u / .3)
            pygame.draw.line(s, PAPEL, (x + math.cos(a) * d * 1.5, y + math.sin(a) * d * .6),
                             (x + math.cos(a) * (d + g) * 1.5, y + math.sin(a) * (d + g) * .6), 4)
    q['bola'][int(t * 14) % 24].pon(s, 490, 552 - 118 * alto)


# ---- torneo: la copa
def _capas_torneo() -> dict:
    def piso(c):
        c.mancha([(0, 520), (960, 500), (960, 620), (0, 620)], (120, 80, 10), 0)
        c.mancha([(330, 500), (650, 500), (680, 620), (300, 620)], TINTA, 8)
        F.estrella(c, 490, 562, 28, (232, 178, 44), 0)
    copa = pieza(lambda c: F.copa(c, 0, 0, 2.75), (-230, -460, 230, 20))
    return {'piso': pieza(piso, (X0, 480, X0 + 675, 600)), 'copa': copa, 'luz': copa.silueta((255, 246, 200, 190)),
            'halo': copa.silueta((*PAPEL, 255)), 'papel': trozos((PAPEL, (179, 0, 36), TINTA)),
            'chispa': [pieza(lambda c, r=r: F.estrella(c, 0, 0, r, PAPEL, 5), (-50, -50, 50, 50)) for r in (12, 20, 30, 38)]}


def _mover_torneo(s, q: dict, t: float) -> None:
    s.fill((232, 178, 44))
    rayos(s, *_px(490, 250), (250, 214, 110), t * .16, 20, 60, .62)
    papelitos(s, q['papel'], t, 26)
    q['piso'].pon(s, 0, 0)
    u = t / 3.4 % 1                                       # salta, cae y la recorre la luz
    alto = 26 * _pica(u, .16) if u < .16 else 7 * _pica(u - .16, .07) if u < .23 else 0
    x, y = q['copa'].esquina(490, 504 - alto)
    for dx, dy in ((-5, 0), (5, 0), (0, -5), (-4, -4), (4, -4)):
        s.blit(q['halo'].img, (x + dx, y + dy))
    s.blit(q['copa'].img, (x, y))
    brillo(s, q['luz'].img, x, y, (u - .25) / .4, 74)
    brillo(s, q['luz'].img, x, y, (u - .31) / .4, 18)
    for i, (cx, cy, cuando) in enumerate(((372, 96, .36), (614, 140, .56), (420, 300, .72), (560, 78, .88))):
        v = (u - cuando) / .13
        if 0 < v < 1:
            q['chispa'][min(3, int(4 * math.sin(v * math.pi)))].pon(s, cx, cy - alto)
    papelitos(s, q['papel'], t * 1.25 + 40, 14, (0, 0, *TAM), 1.4)


# ---- retos: el gigante respira y el chico salta a cabecear
_SALTO = 1.05


def _bocanada(r: float) -> Pieza:
    nube = [(x * r, y * r, k * r) for x, y, k in ((-.7, .1, .6), (0, -.3, .75), (.7, .1, .55), (0, .35, .6))]
    p = pieza(lambda c: [c.elipse(x, y, k + borde, k + borde, col) for borde, col in ((2.5, TINTA), (0, PAPEL)) for x, y, k in nube], (-40, -40, 40, 40))
    p.img.set_alpha(215)
    return p


def _capas_retos() -> dict:
    from alpha_football.ui import gol_animado as G
    gigante = _Titere('el gigante', (28, 28, 28), (236, 110, 34), 4, 1.56, True)
    chico = _Titere('el chico', PAPEL, (179, 0, 36), 10, .9)
    base = {**G.AGACHADO, 'bo': 0}
    arriba = {**E.POSES['salto'], 'altura': 0, 'ca': -14}
    q = {'fondo': _lamina(lambda c: _fondo(c, 'tribuna_noche', (74, 22, 8), (250, 160, 96), 1.2, .5, .5)), 'bola': _bola(26),
         'gigante': gigante, 'chico': chico, 'poses': (E.POSES['pose'], base, arriba),
         'vapor': [_bocanada(r) for r in (7, 11, 15, 19)],
         'flash': [pieza(lambda c, r=r: F.estrella(c, 0, 0, r, PAPEL, 0), (-20, -20, 20, 20)) for r in (5, 9, 13)]}
    for i in range(60):
        gigante.m.preparar([_pose_gigante(q, i * .2)])
        chico.m.preparar([_pose_chico(q, i / 60 * _SALTO)])
    return q


def _pose_gigante(q: dict, t: float) -> dict:
    a, p = math.sin(t * 1.5), q['poses'][0]
    return {**p, 'to': p['to'] + 3 * a, 'ca': 9 + 5 * math.cos(2 * math.pi * t / _SALTO), 'b1': p['b1'] - 5 * a, 'b2': p['b2'] + 5 * a}


def _pose_chico(q: dict, t: float) -> dict:
    u, (_p, base, arriba) = t / _SALTO % 1, q['poses']
    aire = _01((u - .2) / .6)
    pose = E.intermedia(base, arriba, _suave(u / .3) if u < .5 else 1 - _suave((u - .7) / .3))
    return {**pose, 'altura': 190 * 4 * aire * (1 - aire)}


def _mover_retos(s, q: dict, t: float) -> None:
    s.blit(q['fondo'], (0, 0))
    for i in range(7):                                    # las cámaras de la tribuna
        n, v = divmod(t * 1.3 + i * .37, 1)
        if v < .22:
            a = (n * 7 + i * 13) * .6180339 % 1
            q['flash'][int(v / .22 * 3)].pon(s, X0 + 90 + a * 570, 120 + (a * 37 % 1) * 200)
    u = t / _SALTO % 1
    aire = 4 * _01((u - .2) / .6) * (1 - _01((u - .2) / .6))
    _sombra(s, 648, 592, 150)
    _sombra(s, 338, 584, 80 - 26 * aire)
    gigante, chico = _pose_gigante(q, t), _pose_chico(q, t)
    q['gigante'].pon(s, gigante, 648, 592, (int(t * 30),))        # respira despacio: le basta un cuadro de cada dos
    w = t * 1.5 / (2 * math.pi) % 1                       # bota el aire por la nariz cuando se le baja el pecho
    if .28 < w < .72:
        v, cara = (w - .28) / .44, q['gigante'].huesos(gigante, 648, 592)['cara']
        for i in range(3):
            d = _01(v * 1.3 - i * .13)
            if 0 < d < 1:
                img = q['vapor'][min(3, int(4 * math.sin(d * math.pi)))]
                s.blit(img.img, (cara[0] - 54 - d * 95 + img.dx, cara[1] + 34 + (i - 1) * 16 * d + d * 14 + img.dy))
    q['chico'].pon(s, chico, 338, 584)
    # el balón cae justo cuando el chico está en lo más alto, y vuelve a subir
    v = (u - .5) % 1
    q['bola'][int(t * 9) % 24].pon(s, 352, 146 - 118 * 4 * v * (1 - v))


# ---- editor: el lápiz pinta la camiseta y le cambia los colores
_PINTAS = ((PAPEL, (92, 62, 138), 'liso'), ((246, 190, 60), (24, 24, 24), 'rayas'), ((46, 104, 178), PAPEL, 'banda'),
           ((34, 140, 84), PAPEL, 'franjas'), ((222, 60, 84), (28, 40, 96), 'mitades'))
_PINTA, _LISTA, _PASADAS = 4.2, 1.0, 6


def _capas_editor() -> dict:
    def tela(uno, dos, diseno):
        def pintar(c):
            c.forma([(-34, -44, 1), (-78, -22), (-68, 14, 1), (-42, 4), (-42, 90, 1), (42, 90, 1), (42, 4), (68, 14, 1), (78, -22), (34, -44, 1),
                     (0, -30)], uno, 4, lambda: (F._diseno_plano(c, {'uno': uno, 'dos': dos, 'diseno': diseno}),
                                                 c.forma([(-90, -30), (-30, -44), (-26, 100), (-90, 100)], L.TRAMA, 0)))
        return pieza(lambda c: _con_escala(c, 3.5, pintar), (-300, -180, 300, 340))

    def cuadricula(c):
        c.caja(0, 0, 960, 700, (92, 62, 138))
        for i in range(0, 960, 50):
            c.linea((i, 0), (i, 700), 2, (108, 78, 154))
            c.linea((0, i), (960, i), 2, (108, 78, 154))
    c = F.Lienzo((TAM[0] + 60, TAM[1] + 60), (K, 0, 0, K, 0, 0))
    cuadricula(c)
    return {'fondo': c.s.convert(), 'telas': [tela(*p) for p in _PINTAS], 'lapiz': [pieza(_lapiz(p[0]), (-40, -390, 330, 40), 38) for p in _PINTAS],
            'chispa': [pieza(lambda c, r=r: F.estrella(c, 0, 0, r, PAPEL, 5), (-50, -50, 50, 50)) for r in (14, 24, 34)]}


def _con_escala(c, e: float, pintar: Callable) -> None:
    with c.en(0, 0, 0, e):
        pintar(c)


def _lapiz(color: tuple) -> Callable:
    """Con la punta en el origen."""
    def pintar(c):
        with c.en(0, 0, 0, 1.35):
            with c.en(0, -134):
                c.mancha([(-24, -110), (24, -110), (24, 80), (-24, 80)], (179, 0, 36), 6)
                c.mancha([(-8, -110), (8, -110), (8, 80), (-8, 80)], (222, 60, 84), 0)
                c.mancha([(-24, -146), (24, -146), (24, -110), (-24, -110)], (246, 176, 190), 6)
                c.mancha([(-24, 80), (24, 80), (0, 134)], (246, 222, 184), 6)
                c.mancha([(-10, 110), (10, 110), (0, 134)], color, 4)
    return pintar


def _mover_editor(s, q: dict, t: float) -> None:
    corre = int(t * 14) % 60
    s.blit(q['fondo'], (-corre, -corre))
    n, u = divmod(t, _PINTA + _LISTA)
    i = int(n) % len(_PINTAS)
    j = (i + 1) % len(_PINTAS)
    vieja, nueva, (cx, cy) = q['telas'][i], q['telas'][j], (490, 262)
    x, y = nueva.esquina(cx, cy)
    w, h = nueva.img.get_size()
    if u >= _PINTA:                                       # terminada: un brinco y destellos
        v = (u - _PINTA) / _LISTA
        nueva.pon(s, cx, cy - 16 * _pica(min(v, .4), .4))
        for k, (dx, dy) in enumerate(((-200, -90), (196, -110), (170, 220), (-170, 180))):
            z = (v - k * .08) / .5
            if 0 < z < 1:
                q['chispa'][min(2, int(3 * math.sin(z * math.pi)))].pon(s, cx + dx, cy + dy)
        a = _suave(v)
        q['lapiz'][j].pon(s, cx + 150 + 60 * math.sin(a * math.pi), cy + 316 - 480 * a)
        return
    pasada, k = divmod(u / _PINTA * _PASADAS, 1)
    ida, alto, k = int(pasada) % 2 == 0, h / _PASADAS, _suave(k)
    punta = k if ida else 1 - k
    vieja.pon(s, cx, cy)
    for col in range(0, w, 3):                            # lo pintado llega más abajo por donde ya pasó la punta
        hecho = _01((punta * w - col) / 60 + .5) if ida else _01((col - punta * w) / 60 + .5)
        baja = min(h, round((pasada + _suave(hecho)) * alto + 5 * math.sin(col * .09 + pasada * 2)))
        if baja > 0:
            s.blit(nueva.img, (x + col, y), (col, 0, 3, baja))
    q['lapiz'][j].pon(s, X0 + (x + punta * w) / K, (y + (pasada + .5) * alto + 9 * math.sin(t * 24)) / K)


# ---- opciones: el control, que se juega solo
_CONTROL = (480, 306)
_BOTONES = ((154, -42, (246, 190, 60)), (190, -8, (179, 0, 36)), (118, -8, (46, 104, 178)), (154, 26, (34, 140, 84)))
_CRUZ = ((-154, -38), (-182, -6), (-126, -6), (-154, 26))
_JUGADA = (0, 1, 3, 1, 2, 0, 3, 2)                        # qué botón cae en cada tiempo
_TIEMPO = .42


def _capas_opciones() -> dict:
    def cuerpo(c):
        with c.en(0, 0, -8, 1.25):
            c.forma([(-150, -104), (0, -90), (150, -104), (214, -40), (240, 110), (196, 158), (140, 110), (84, 54), (0, 62), (-84, 54),
                     (-140, 110), (-196, 158), (-240, 110), (-214, -40)], PAPEL, 9,
                    lambda: c.forma([(-260, 40), (-140, 60), (0, 40), (140, 60), (260, 40), (240, 220), (-240, 220)], (214, 218, 222), 0))
            c.mancha([(-170, -50), (-138, -50), (-138, -22), (-110, -22), (-110, 10), (-138, 10), (-138, 38), (-170, 38), (-170, 10),
                      (-198, 10), (-198, -22), (-170, -22)], TINTA, 0)
            for x, y, _c in _BOTONES:
                c.elipse(x, y + 5, 19, 19, TINTA)
            for x in (-62, 62):
                c.elipse(x, 28, 38, 38, (60, 60, 60), 7)
            c.caja(-26, -58, 52, 26, TINTA, 5)

    def boton(col, r=17):
        return pieza(lambda c: (c.elipse(0, 0, r * 1.25, r * 1.25, col, 6), c.elipse(-6, -8, 5, 4, PAPEL)), (-40, -40, 40, 40))
    return {'cuerpo': pieza(cuerpo, (-330, -230, 330, 260)), 'boton': [boton(b[2]) for b in _BOTONES],
            'hundido': [boton(tuple(v * 3 // 5 for v in b[2]), 16) for b in _BOTONES],
            'palanca': pieza(lambda c: (c.elipse(0, 0, 32, 32, (120, 120, 120), 6), c.elipse(0, 0, 18, 18, (150, 150, 150), 3)), (-50, -50, 50, 50)),
            'flecha': [pieza(lambda c, g=g: c.mancha([(-11, 8), (11, 8), (0, -11)], (246, 190, 60), 0), (-30, -30, 30, 30), g - 8)
                       for g in (0, -90, 90, 180)],
            'luz': [pieza(lambda c, col=col: c.caja(-26, -13, 52, 26, col, 5), (-50, -40, 50, 40), -8) for col in ((179, 0, 36), (255, 96, 96))]}


def _mover_opciones(s, q: dict, t: float) -> None:
    s.fill((96, 104, 112))
    rayos(s, *_px(490, 290), (112, 120, 128), -t * .12, 18, 50, .6)
    cx, cy = _CONTROL[0] + 5 * math.sin(t * 1.3), _CONTROL[1] + 9 * math.sin(t * 2.1)
    co, se = math.cos(math.radians(-8)) * 1.25, math.sin(math.radians(-8)) * 1.25

    def en(x, y):
        return cx + x * co - y * se, cy + x * se + y * co
    (x0, y0), (x1, y1) = _px(*en(0, -90)), _px(660, -20)      # el cable, que se sacude con el control
    for i in range(41):
        u = i / 40
        x = x0 + (x1 - x0) * _suave(u) + math.sin(u * 9 - t * 4) * 16 * u * (1 - u) * 3
        pygame.draw.circle(s, TINTA, (x, y0 + (y1 - y0) * u), 9)
    q['cuerpo'].pon(s, cx, cy)
    n, u = divmod(t / _TIEMPO, 1)
    toca = _JUGADA[int(n) % len(_JUGADA)]
    for i, (x, y, col) in enumerate(_BOTONES):
        abajo = i == toca and u < .55
        px, py = en(x, y + (5 if abajo else -2))
        q['hundido' if abajo else 'boton'][i].pon(s, px, py)
        if i == toca:
            a = _px(*en(x, y))
            pygame.draw.circle(s, col, a, (26 + 34 * u) * K, max(1, round(9 * (1 - u))))
    if int(n) % 2 == 0 and u < .7:
        cual = _JUGADA[int(n) // 2 % len(_JUGADA)]
        q['flecha'][cual].pon(s, *en(*_CRUZ[cual]))
    for i, x in enumerate((-62, 62)):
        a = t * (3.1 if i else 2.3) + i
        r = 15 * abs(math.sin(t * .8 + i * 1.3)) ** .5
        q['palanca'].pon(s, *en(x + math.cos(a) * r, 26 + math.sin(a) * r))
    q['luz'][int(t * 2.5) % 2].pon(s, *en(0, -45))


# ---- salir: se va por el túnel, y sale otro detrás
_CAMINA, _PASOS, _ALTO_SALIDA = 8.0, 12, 1.45
_SALEN = (((60, 60, 66), PAPEL, 10), ((179, 0, 36), PAPEL, 7))


def _capas_salir() -> dict:
    def paso(uno, dos, n, i):
        g = 2 * math.pi * i / _PASOS
        s, pose = math.sin(g), dict(F.POSES['aleja'])
        h = E.esqueleto(pose)
        for lado, x, sube in ((1, -36, max(0, s)), (2, 38, max(0, -s))):
            m, r = E._dos_huesos(h[f'cadera{lado}'], (x * .8, 337 - 8 * sube), E.MUSLO, E.CANILLA, 1 if x < 0 else -1)
            pose.update({f'm{lado}': m, f'r{lado}': abs(r), f't{lado}': 26 * sube})
        pose.update(to=2.5 * s, pe=-2.5 * s, ca=-1.5 * s, b1=-16 - 10 * s, b2=14 - 10 * s)
        return pieza(lambda c: F.cuerpo(c, 5 * s, -F.PISO * _ALTO_SALIDA, _ALTO_SALIDA, _quien('', uno, dos, n), pose, de_espaldas=True),
                     (-170, -560, 170, 30))
    luz = pygame.Surface((64, 64))
    for r in range(32, 0, -1):
        luz.fill((0, 0, 0)) if r == 32 else None
        pygame.draw.circle(luz, [round(v * (1 - r / 32) ** 2) for v in (190, 200, 220)], (32, 32), r)
    negro = pygame.Surface(TAM)
    return {'fondo': _lamina(lambda c: _fondo(c, 'tunel', (6, 6, 8), (170, 176, 188), 1.05, .5, .5)), 'negro': negro,
            'pasos': [[paso(*q, i) for i in range(_PASOS)] for q in _SALEN],
            'luz': [pygame.transform.smoothscale(luz, (w, h)) for w, h in ((620, 330), (660, 352), (700, 374))],
            'foco': pygame.transform.smoothscale(luz, (300, 150))}


def _mover_salir(s, q: dict, t: float) -> None:
    s.blit(q['fondo'], (0, 0))
    n, u = divmod(t + .5, _CAMINA)                        # la primera vez entra con la luz prendida
    img = q['luz'][round(1 + math.sin(t * 2.2))]          # la cancha, que late al fondo
    x, y = _px(486, 265)
    s.blit(img, (x - img.get_width() / 2, y - img.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)
    for i, (fx, fy) in enumerate(((330, 60), (640, 60))):  # las lámparas del techo
        falla = math.sin(t * 2.7 + i * 2) > .72 and int(t * 17 + i) % 2
        if not falla:
            x, y = _px(fx, fy)
            s.blit(q['foco'], (x - 150, y - 75), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.rect(s, PAPEL, (x - 44, y - 5, 88, 9))
    lejos = 1 / (1 + .36 * u)                             # a paso parejo se achica cada vez más despacio
    piso = 408 + 176 * lejos
    p = q['pasos'][int(n) % len(q['pasos'])][int(t * 13) % _PASOS]
    w, h = p.img.get_size()
    x, y = _px(484, piso)
    pygame.draw.ellipse(s, TINTA, (x - 130 * lejos, y - 15 * lejos, 260 * lejos, 32 * lejos))
    fig = pygame.transform.smoothscale(p.img, (max(1, round(w * lejos)), max(1, round(h * lejos))))
    s.blit(fig, (round(x + p.dx * lejos), round(y + p.dy * lejos)))
    orilla = min(u, _CAMINA - u)                          # se va la luz un momento, y cuando vuelve ya sale el siguiente
    if orilla < .5 and (orilla < .14 or int(orilla * 22) % 2):
        q['negro'].set_alpha(235 if orilla < .14 else 150)
        s.blit(q['negro'], (0, 0))


# acción: (color de la franja, color de la letra, (pintar las capas, moverlas, el instante que se ve sin animaciones)).
# «Continuar» la dibuja inicio_resumen.py y «Nueva partida» enseña a los jugadores (inicio.Turnos)
MODOS = {
    'continuar': ((179, 0, 36), PAPEL, None),
    'nueva': ((24, 122, 74), PAPEL, None),
    'cargar': ((40, 94, 166), PAPEL, (_capas_cargar, _mover_cargar, 2.3)),
    'amistoso': ((20, 128, 140), PAPEL, (_capas_amistoso, _mover_amistoso, 3.3)),
    'torneo': ((240, 188, 52), TINTA, (_capas_torneo, _mover_torneo, 1.6)),
    'retos': ((214, 88, 28), PAPEL, (_capas_retos, _mover_retos, .53)),
    'editor': ((122, 84, 176), PAPEL, (_capas_editor, _mover_editor, 2.5)),
    'opciones': ((206, 212, 218), TINTA, (_capas_opciones, _mover_opciones, .1)),
    'salir': (PAPEL, TINTA, (_capas_salir, _mover_salir, 1.6)),
}
_capas: dict = {}                             # modo -> sus capas ({} si no se pudieron pintar)


def _pintar_modo(modo: str) -> None:
    try:
        _capas[modo] = MODOS[modo][2][0]()
    except Exception as e:
        logger.error(f"No se pudo dibujar la escena {modo}: {e}", exc_info=True)
        _capas[modo] = {}


def modo_listo(modo: str) -> bool:
    return MODOS[modo][2] is None or modo in _capas


def alistar(modo: str, turno: int = 3, ya: bool = False) -> None:
    """Deja pintándose las capas de un modo; con `ya`, las pinta ahora mismo."""
    if modo_listo(modo):
        return
    if ya:
        _pintar_modo(modo)
    else:
        vinetas.encargar(('modo', modo), lambda: modo_listo(modo) or _pintar_modo(modo), turno)


def mover(s: pygame.Surface, modo: str, t: float, quieto: bool = False) -> None:
    """El cuadro del instante `t` (en segundos) de un modo, llenando `s`, que mide TAM."""
    q, (_pintar_, cuadro, foto) = _capas.get(modo), MODOS[modo][2]
    if not q:
        s.fill(MODOS[modo][0])
        return
    try:
        cuadro(s, q, foto if quieto else t)
    except Exception as e:                    # una escena rota no se lleva el menú: queda su color
        logger.error(f"No se pudo mover la escena {modo}: {e}", exc_info=True)
        _capas[modo] = {}


# ════════════════════════════════════════════════════════════ la carrera
def color_de(club) -> tuple:
    from alpha_football import identidad
    return tuple(identidad.de(club)['principal'])


def color_rival(mio, club) -> tuple:
    """El color del rival en el cartel: el segundo suyo si el primero se confunde con el tuyo."""
    from alpha_football import identidad
    ficha, base = identidad.de(club), color_de(mio)
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])
    if identidad.distancia(uno, base) >= 110:
        return uno
    return dos if identidad.distancia(dos, base) >= 110 else (34, 34, 38) if sum(base) > 300 else (214, 214, 214)


def cartel(mio, rival, uno: tuple, otro: tuple) -> Callable:
    """El cartel del próximo partido: las dos figuras frente a frente, cada una sobre el color de su club."""
    def pintar(c):
        c.caja(0, 0, 960, 600, uno)
        c.mancha([(0, 330), (960, 330), (960, 620), (0, 620)], L.TRAMA, 0)
        c.mancha([(548, -10), (980, -10), (980, 620), (412, 620)], otro, 0,
                 lambda: c.mancha([(0, 330), (960, 330), (960, 620), (0, 620)], L.TRAMA, 0))
        F.busto(c, 236, 290, .92, mio, boca=0)
        F.busto(c, 730, 290, .92, rival, True, boca=0)
        c.mancha([(536, -10), (566, -10), (430, 620), (400, 620)], PAPEL, 8)
        return 480, 290
    return pintar


def solo(mio, uno: tuple) -> Callable:
    """Sin partido por jugar: tu figura, celebrando que hay vacaciones."""
    def pintar(c):
        c.caja(0, 0, 960, 600, uno)
        L._rayos(c, 480, 260, PAPEL, 22, 260, 2, .8)
        F.busto(c, 480, 290, .92, mio, boca=2)
        L._confeti(c, 5, 50, (PAPEL, TINTA, (240, 188, 52)))
        return 480, 290
    return pintar


def trio(personas: list, uno: tuple) -> Callable:
    """Las tres figuras de tu plantilla."""
    def pintar(c):
        c.caja(0, 0, 960, 600, uno)
        c.mancha([(0, 300), (960, 300), (960, 620), (0, 620)], L.TRAMA, 0)
        for i in (1, 2, 0):
            if i < len(personas):
                F.busto(c, (500, 250, 760)[i], (270, 300, 300)[i], (1.35, 1.1, 1.1)[i], personas[i], espejo=i == 2, boca=(2, 0, 0)[i])
        return 500, 300
    return pintar


def telefono(dt) -> Callable:
    """Negociaciones: tú, de noche, con el teléfono en la oreja y la mesa llena de carpetas."""
    def pintar(c):
        _fondo(c, 'oficina', (6, 18, 40), (112, 158, 214), 1.1, .25, .3)
        L._aura(c, 520, 240, 330, 90)
        F.busto(c, 520, 262, 1.25, dt, boca=1)
        with c.en(614, 272, 10):
            c.tubo([(-6, -78), (16, -40), (16, 40), (-6, 78)], [22, 13, 13, 22], (179, 0, 36), 7)
        c.forma([(630, 268), (662, 274), (672, 308), (658, 344), (622, 350), (602, 324)], L_piel(dt), 7)
        c.pincel([(612, 352), (630, 420), (580, 440), (660, 446)], 9, TINTA)
        c.mancha([(-10, 470), (970, 470), (970, 620), (-10, 620)], (24, 44, 78), 0)
        c.mancha([(-10, 462), (970, 462), (970, 482), (-10, 482)], (70, 108, 160), 5)
        for i in range(5):
            y = 462 - i * 30
            c.mancha([(170 + i % 2 * 14, y), (356 + i % 2 * 10, y - 4), (356 + i % 2 * 10, y - 32), (170 + i % 2 * 14, y - 28)],
                     (240, 214, 154) if i % 2 else PAPEL, 5)
        with c.en(722, 456, 0, .9):                                    # la base del teléfono
            c.mancha([(-84, 14), (84, 14), (60, -54), (-60, -54)], (179, 0, 36), 7)
            c.elipse(0, -20, 28, 22, PAPEL, 5)
            c.elipse(0, -20, 11, 9, TINTA)
        return 500, 290
    return pintar


def L_piel(p) -> tuple:
    from alpha_football.ui import personajes
    return personajes.PIELES[p.rasgos['piel']]


def estadio(color: tuple, talla: str = '') -> Callable:
    """La ciudad deportiva: tu estadio, de su tamaño, con una grúa trabajando."""
    def pintar(c):
        with fondos.estadio(talla):
            _fondo(c, 'tribuna_dia', (20, 56, 40), (222, 244, 226), 1.0, .5, .5)
        c.tubo([(720, 600), (720, 60)], [10, 10], (246, 190, 60), 6)
        c.tubo([(570, 96), (930, 96)], [8, 8], (246, 190, 60), 6)
        c.linea((720, 40), (570, 92), 5)
        c.linea((720, 40), (920, 92), 5)
        c.linea((600, 100), (600, 230), 5)
        c.caja(556, 230, 88, 62, color, 7)
        return 560, 250
    return pintar


def lupa(p, uno: tuple) -> Callable:
    """El ojeador: una cara dentro de la lupa."""
    def pintar(c):
        c.caja(0, 0, 960, 600, (240, 214, 154))
        for i in range(8):
            c.linea((60, 90 + i * 62), (900, 90 + i * 62), 5, (206, 176, 112))
        redonda = [(480 + 140 * math.cos(i * math.pi / 24), 290 + 140 * math.sin(i * math.pi / 24)) for i in range(48)]
        c.tubo([(580, 390), (690, 500)], [15, 21], (40, 40, 40), 8)
        c.mancha(redonda, uno, 18, lambda: F.busto(c, 480, 282, .92, p, boca=0))
        return 520, 320
    return pintar


def cantera(chico, color: tuple) -> Callable:
    """Un juvenil dominando el balón."""
    def pintar(c):
        c.caja(0, 0, 960, 600, color)
        c.elipse(500, 566, 180, 22, (214, 186, 84))
        F.cuerpo(c, 480, 356, 1.4, chico, 'domina', boca=2)
        return 490, 300
    return pintar


def festejo(p, talla: str = '') -> Callable:
    """Un gol entre bengalas, para la foto de Momentos."""
    def pintar(c):
        with fondos.estadio(talla):
            _fondo(c, 'bengalas', (52, 24, 74), (240, 196, 220), 1.2, .5, .4)
        F.cuerpo(c, 480, 352, 1.5, p, 'festejo', boca=1)
        return 480, 300
    return pintar


def division(cual: int) -> Callable:
    """1ª: la copa entre focos. 2ª: el barro, la lluvia y las ganas."""
    if cual == 1:
        def pintar(c):
            c.caja(0, 0, 960, 600, (232, 178, 44))
            L._rayos(c, 700, 300, (250, 214, 110), 26, 60, 3, 1.6)
            F.copa(c, 700, 432, 1.7)
            return 480, 300
        return pintar

    def pintar(c):
        _fondo(c, 'entrenamiento', (62, 36, 18), (206, 162, 116), 1.1, .5, .4)
        c.mancha([(0, 400), (960, 380), (960, 620), (0, 620)], (112, 70, 36), 0)
        for i in range(26):
            x, y = (i * 211) % 960, (i * 97) % 420
            c.linea((x, y), (x - 14, y + 46), 4, (232, 214, 190))
        F.cuerpo(c, 700, 310, .95, _quien('el del barro', (236, 110, 34), PAPEL, 9), 'corre', boca=1)
        F.balon(c, 826, 440, 22, 10)
        return 480, 300
    return pintar


def kiosco(c):
    """Sin noticias: el periodista, dormido sobre el teclado de la sala de prensa."""
    _fondo(c, 'sala_prensa', (40, 44, 52), (232, 236, 242), 1.0, .5, .5)
    p = _quien('el periodista', (128, 178, 240), PAPEL)
    p.numero = ''
    c.mancha([(220, 470), (740, 470), (780, 620), (180, 620)], (84, 56, 34), 8)
    with c.en(480, 400, 74, 1):
        F.busto(c, 0, 0, .8, p, boca=0)
    for i, e in enumerate((34, 46, 60)):
        c.texto("Z", 640 + i * 62, 290 - i * 70, e * 1.6, TINTA)
    return 480, 330


def letra_sobre(color: tuple) -> tuple:
    return TINTA if color[0] * .3 + color[1] * .59 + color[2] * .11 > 140 else PAPEL


# ════════════════════════════════════════════════════════════ banderas
_B, _R, _AZ, _AM, _V, _CEL = (250, 250, 250), (204, 26, 44), (22, 60, 140), (252, 208, 32), (20, 132, 74), (116, 184, 232)
FRANJAS = {                                   # liga: ('h' | 'v', [(color, peso)])
    'premier': ('h', [(_B, 1)]), 'laliga': ('h', [(_R, 1), (_AM, 2), (_R, 1)]), 'seriea': ('v', [(_V, 1), (_B, 1), (_R, 1)]),
    'brasil': ('h', [(_V, 1)]), 'argentina': ('h', [(_CEL, 1), (_B, 1), (_CEL, 1)]), 'betplay': ('h', [(_AM, 2), (_AZ, 1), (_R, 1)]),
    'uruguay': ('h', [(_B, 1), (_AZ, 1)] * 4 + [(_B, 1)]), 'ecuador': ('h', [(_AM, 2), (_AZ, 1), (_R, 1)]),
    'alemania': ('h', [(TINTA, 1), (_R, 1), (_AM, 1)]), 'francia': ('v', [(_AZ, 1), (_B, 1), (_R, 1)]),
    'arabia': ('h', [((14, 110, 62), 1)]), 'mls': ('h', [(_R, 1), (_B, 1)] * 6 + [(_R, 1)]),
}


def bandera(tipo: str, w: int, h: int) -> pygame.Surface:
    """La bandera del país de una liga, a color y llenando w × h."""
    def crear():
        z = 2
        s = pygame.Surface((w * z, h * z))
        W, H = s.get_size()
        sentido, franjas = FRANJAS.get(tipo, ('h', [(M.TONO, 1)]))
        total, a, largo = sum(p for _c, p in franjas), 0, W if sentido == 'v' else H
        for color, p in franjas:
            x0, x1 = round(largo * a / total), round(largo * (a + p) / total)
            s.fill(color, (x0, 0, x1 - x0, H) if sentido == 'v' else (0, x0, W, x1 - x0))
            a += p
        cx, cy, u = W // 2, H // 2, H / 40

        def sol(x, y, r):
            for i in range(12):
                g = i * math.pi / 6
                pygame.draw.line(s, (222, 156, 30), (x, y), (x + math.cos(g) * r * 1.9, y + math.sin(g) * r * 1.9), max(2, round(u)))
            pygame.draw.circle(s, _AM, (x, y), r)
            pygame.draw.circle(s, (222, 156, 30), (x, y), r, max(1, round(u * .6)))
        if tipo == 'premier':
            s.fill(_R, (0, cy - 4 * u, W, 8 * u))
            s.fill(_R, (cx - 4 * u, 0, 8 * u, H))
        elif tipo == 'laliga':
            pygame.draw.rect(s, (150, 20, 34), (W * .24, H * .36, 9 * u, 11 * u), border_bottom_left_radius=round(4 * u), border_bottom_right_radius=round(4 * u))
        elif tipo == 'brasil':
            pygame.draw.polygon(s, _AM, [(cx, 4 * u), (W - 6 * u, cy), (cx, H - 4 * u), (6 * u, cy)])
            pygame.draw.circle(s, _AZ, (cx, cy), 9 * u)
            pygame.draw.arc(s, _B, (cx - 14 * u, cy - 4 * u, 26 * u, 24 * u), .9, 2.4, max(2, round(1.6 * u)))
        elif tipo == 'argentina':
            sol(cx, cy, 3.6 * u)
        elif tipo == 'uruguay':
            s.fill(_B, (0, 0, W * .36, H * 5 / 9))
            sol(W * .18, H * 5 / 18, 4.6 * u)
        elif tipo == 'ecuador':
            pygame.draw.ellipse(s, (128, 84, 44), (cx - 6 * u, cy - 6 * u, 12 * u, 14 * u))
            pygame.draw.ellipse(s, _CEL, (cx - 4 * u, cy - 4 * u, 8 * u, 10 * u))
            pygame.draw.polygon(s, (90, 60, 34), [(cx - 13 * u, cy - 9 * u), (cx, cy - 5 * u), (cx + 13 * u, cy - 9 * u), (cx, cy - 11 * u)])
        elif tipo == 'arabia':
            pygame.draw.line(s, _B, (cx - 16 * u, cy + 8 * u), (cx + 16 * u, cy + 8 * u), max(2, round(2 * u)))
            pygame.draw.line(s, _B, (cx - 12 * u, cy + 5 * u), (cx - 12 * u, cy + 11 * u), max(2, round(2 * u)))
            for i in range(5):
                pygame.draw.arc(s, _B, (cx - 16 * u + i * 6 * u, cy - 9 * u, 8 * u, 11 * u), 3.2, 6.2, max(2, round(1.8 * u)))
        elif tipo == 'mls':
            s.fill(_AZ, (0, 0, W * .42, H * 7 / 13))
            for i in range(12):
                F_x, F_y = W * .42 * (i % 4 + .5) / 4, H * 7 / 13 * (i // 4 + .5) / 3
                pygame.draw.polygon(s, _B, [(F_x + math.sin(k * math.pi / 5) * u * (2.4 if k % 2 == 0 else 1),
                                             F_y - math.cos(k * math.pi / 5) * u * (2.4 if k % 2 == 0 else 1)) for k in range(10)])
        return pygame.transform.smoothscale(s, (w, h))
    return M.capa(('bandera a color', tipo, w, h), crear)
