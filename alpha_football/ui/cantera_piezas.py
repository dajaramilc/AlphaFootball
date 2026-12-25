# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — PIEZAS DE LA CANTERA (Pygame)
Retratos, cartas, barra de potencial, gráfica de evolución y las escenas de los sucesos y del partido juvenil.
Los dibujos caros se piden al taller de vinetas.py y entran con un fundido cuando están.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Optional

import pygame

from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import dos_tintas as D
from alpha_football.ui import fondos
from alpha_football.ui import historia_escenas as HE
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui import vinetas as V

logger = logging.getLogger(__name__)

VERDE, AMBAR, AZUL, PIZARRA = (38, 104, 68), (160, 100, 14), (36, 78, 128), (92, 98, 108)
BANDA, BANDA_BORDE = (199, 214, 230), (122, 152, 186)
COLOR_LINEA = {'POR': AMBAR, 'DEF': AZUL, 'MED': VERDE, 'DEL': M.ROJO}
COLOR_ESTADO = {'listo': VERDE, 'racha': AMBAR, 'casi': AZUL, 'triste': PIZARRA, 'quemado': M.ROJO, 'verde': (60, 60, 60)}
MS_FUNDIDO, MS_BARRA = 200, 420
MAX_DIBUJOS = 120
ESCALA = (40, 99)                       # los extremos de la barra de potencial

_DIBUJOS: dict = {}                     # clave → [Surface, instante en que se vio por primera vez]
_PERSONAS: dict = {}


def suave(t: float) -> float:
    """Arranca y frena."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def frena(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


# ════════════════════════════════════════════════════════════ dibujos que llegan del taller
def _pedir(clave: tuple, crear: Callable, turno: int) -> Optional[list]:
    hecho = _DIBUJOS.get(clave)
    if hecho is None:
        def trabajo():
            try:
                s = crear()
            except Exception as e:
                logger.error(f"No se pudo dibujar {clave[0]}: {e}", exc_info=True)
                s = pygame.Surface((8, 8))
                s.fill(M.TONO)
            while len(_DIBUJOS) >= MAX_DIBUJOS:
                _DIBUJOS.pop(next(iter(_DIBUJOS)), None)
            _DIBUJOS[clave] = [s, None]
        V.encargar(('cantera',) + clave, trabajo, turno)
    return hecho


def poner(screen, rect, clave: tuple, crear: Callable, quieto: bool = False, fondo=M.TONO, turno: int = 1) -> bool:
    """El dibujo `clave` en `rect`; mientras llega, su hueco. True si ya está entero."""
    r = pygame.Rect(rect)
    hecho = _pedir(clave + (r.size,), crear, turno)
    if hecho is None:
        pygame.draw.rect(screen, fondo, r)
        return False
    ahora = pygame.time.get_ticks()
    if hecho[1] is None:
        hecho[1] = ahora
    s, t = hecho[0], 1.0 if quieto else (ahora - hecho[1]) / MS_FUNDIDO
    if s.get_size() != r.size:
        pygame.draw.rect(screen, fondo, r)
        return True
    if t >= 1:
        s.set_alpha(None)
        screen.blit(s, r)
        return True
    pygame.draw.rect(screen, fondo, r)
    s.set_alpha(round(255 * suave(t)))
    screen.blit(s, r)
    return False


def persona(estado: dict, j: Any, calle: bool = False) -> F.Persona:
    """Un chico con la camiseta del club (sin número: todavía se la prestan) o con ropa de calle."""
    club = getattr(estado.get('mi_equipo'), 'nombre', '')
    clave = (j.id, j.nombre_completo, club, calle)
    p = _PERSONAS.get(clave)
    if p is None:
        if len(_PERSONAS) > 200:
            _PERSONAS.clear()
        p = F.persona(j, estado.get('mi_equipo'))
        ropa = dict(HE.ROPA_CALLE) if calle else p.ropa
        p = _PERSONAS[clave] = F.Persona(p.rasgos, ropa, '', p.nombre, p.club, (p.clave[0], 'calle' if calle else p.clave[1], ''))
    return p


def retrato(screen, estado: dict, rect, j: Any, quieto: bool, calle: bool = False, fondo=M.TONO) -> None:
    p, r = persona(estado, j, calle), pygame.Rect(rect)
    poner(screen, r, ('retrato', p.clave, fondo), lambda: L.retrato(p, *r.size, fondo), quieto, fondo, 0)


# ════════════════════════════════════════════════════════════ escenas
def _telefono(c, a, b, n):
    HE._fondo(c, 'oficina', n)
    L._haz(c, 300, -60, 300, 600, 260, 80)
    L._aura(c, 300, 300, 260, 130)
    c.mancha([(186, 120), (372, 96), (420, 474), (234, 500)], M.TINTA, 6)
    c.mancha([(206, 146), (360, 126), (400, 444), (246, 466)], M.PAPEL, 0)
    F.balon(c, 300, 250, 52, 12)
    for i in range(4):
        c.linea((238 + i * 4, 338 + i * 28), (378 - i * 16, 320 + i * 28), 9, (150, 150, 150))
    for x, y, g in ((150, 100, -1), (120, 190, -1), (440, 90, 1), (470, 180, 1)):
        c.linea((x, y), (x + g * 44, y - 26), 9, M.PAPEL)
    L._aura(c, 640, 260, 280, 130)
    F.busto(c, 620, 256, 1.2, a, True, -3, 1)
    L._orla(c, 120)
    return 440, 270


def _entreno(c, a, b, n):
    if not L._escenario(c, 'entrenamiento', (0, 25), 1.1):
        L._estadio(c, n)
    L._aura(c, 520, 270, 320, 120)
    for x, y, k in ((160, 520, 1.0), (300, 556, 1.2), (760, 540, 1.1), (880, 500, .9)):
        c.mancha([(x - 34 * k, y), (x + 34 * k, y), (x + 9 * k, y - 82 * k), (x - 9 * k, y - 82 * k)], (120, 120, 120), 6)
        c.mancha([(x - 24 * k, y - 26 * k), (x + 24 * k, y - 26 * k), (x + 17 * k, y - 46 * k), (x - 17 * k, y - 46 * k)], M.PAPEL, 0)
    L._sombra(c, 500, 590, 120)
    F.cuerpo(c, 500, 380, 1.5, a, ('domina', 'corre', 'jarra')[n % 3])
    if n % 3 == 0:
        F.balon(c, 624, 520, 34, 20)
    L._orla(c, 110)
    return 500, 270


def _pelea(c, a, b, n):
    HE._fondo(c, 'vestuario', n)
    L._rayos(c, 480, 260, (200, 200, 200), 22, 250, n, .6)
    F.busto(c, 292, 268, 1.22, a, False, 6, 1)
    F.busto(c, 676, 268, 1.22, b, True, -6, 1)
    L._estallido(c, 484, 196, 74, M.PAPEL, 11, n, 6)
    c.linea((484, 158), (484, 206), 16, M.TINTA)
    c.elipse(484, 230, 9, 9, M.TINTA)
    L._orla(c, 120)
    return 480, 270


def _espera(c, a, b, n):
    """Solo en la banca, con el partido allá lejos."""
    if not L._escenario(c, 'banquillo', (0, 40), 1.05):
        L._estadio(c, n)
    L._haz(c, 470, -60, 470, 600, 230, 90)
    L._aura(c, 470, 300, 260, 120)
    c.caja(150, 444, 660, 28, (70, 70, 70), 6)
    c.caja(190, 472, 22, 90, (50, 50, 50), 5)
    c.caja(740, 472, 22, 90, (50, 50, 50), 5)
    F.cuerpo(c, 470, 424, 1.42, a, 'sentado')
    F.balon(c, 640, 552, 32, 20)
    L._orla(c, 130)
    return 480, 290


def _tunel(c, a, b, n):
    HE._fondo(c, 'tunel', n)
    L._haz(c, 480, -40, 480, 600, 280, 90)
    L._aura(c, 480, 250, 330, 130)
    for i, (x, e) in enumerate(((250, 1.12), (710, 1.12))):
        L._sombra(c, x, 560, 80)
        F.cuerpo(c, x, 388, e, F.comparsa(a, n + i), 'camina', espejo=bool(i))
    L._sombra(c, 480, 592, 110)
    F.cuerpo(c, 480, 380, 1.5, a, 'jarra')
    L._orla(c, 120)
    return 480, 260


def _bus(c, a, b, n):
    """El bus de los ojeadores por la carretera."""
    if not L._escenario(c, 'calle', (0, 30), 1.15, .5, .4):
        L._cielo(c, (120, 120, 120))
    c.mancha([(0, 480), (960, 470), (960, 600), (0, 600)], (54, 54, 54), 5)
    for i in range(6):
        c.mancha([(i * 180 + 10, 546), (i * 180 + 100, 544), (i * 180 + 94, 556), (i * 180 + 4, 558)], M.PAPEL, 0)
    c.mancha([(214, 220), (770, 210), (806, 330), (810, 486), (204, 496)], a.ropa['uno'], 9)
    c.mancha([(204, 400), (810, 392), (810, 430), (204, 438)], a.ropa['dos'], 5)
    for i in range(5):
        x = 240 + i * 100
        c.caja(x, 252, 82, 92, (216, 226, 236), 6)
    F.busto(c, 381, 304, .26, a, filo=2)
    F.busto(c, 581, 304, .26, b, True, filo=2)
    c.mancha([(207, 345), (806, 340), (808, 396), (206, 404)], a.ropa['uno'], 0)          # la lata tapa los hombros
    c.linea((208, 345), (806, 341), 6)
    for x in (320, 690):
        c.elipse(x, 494, 50, 50, M.TINTA)
        c.elipse(x, 494, 24, 24, (170, 170, 170))
    for i in range(5):
        c.linea((40, 270 + i * 48), (150 - i * 12, 268 + i * 48), 8, M.PAPEL)
    L._orla(c, 110)
    return 500, 330


def _avion(c, a, b, n):
    L._cielo(c, (150, 164, 180))
    for i, (x, y, k) in enumerate(((170, 130, 1.2), (760, 90, 1.0), (640, 470, 1.6), (120, 440, 1.3), (900, 300, 1.0))):
        for dx, dy, r in ((-60, 8, 44), (0, -14, 60), (62, 6, 46)):
            c.elipse(x + dx * k, y + dy * k, r * k, r * .62 * k, (236, 240, 244))
    with c.en(500, 290, -9, 1.25):
        c.mancha([(-60, 8), (-190, 150), (-130, 156), (70, 26)], (120, 120, 120), 7)
        c.mancha([(-300, -14), (-352, -124), (-300, -124), (-222, -26)], a.ropa['uno'], 7)
        c.forma([(-320, -10), (-200, -44), (120, -52), (250, -30), (292, 6), (240, 34), (60, 44), (-200, 34)], M.PAPEL, 8)
        c.mancha([(-316, 0), (290, 6), (262, 22), (-280, 16)], a.ropa['uno'], 0)
        for i in range(9):
            c.elipse(-170 + i * 38, -16, 9, 11, M.TINTA)
        c.mancha([(206, -30), (250, -26), (268, -8), (214, -8)], M.TINTA, 0)
    c.linea((20, 420), (170, 392), 8, M.PAPEL)
    c.linea((60, 470), (190, 444), 8, M.PAPEL)
    return 500, 290


def _de_laminas(nombre: str) -> Callable:
    return lambda c, a, b, n: L.ESCENAS[nombre](c, a, b, n, {})


ESCENAS = {
    'telefono': _telefono, 'entreno': _entreno, 'pelea': _pelea, 'banca': _espera, 'tunel': _tunel, 'bus': _bus, 'avion': _avion,
    'oficina': lambda c, a, b, n: HE._duo(c, 'oficina', a, b, n), 'solo': lambda c, a, b, n: HE._solo(c, 'vestuario', a, b, n),
    'idolo': lambda c, a, b, n: HE._duo(c, 'tunel', a, b, n), 'estrella': _de_laminas('estrella_nace'),
    'barrio': lambda c, a, b, n: HE._tierra(c, a, b, n), 'copa': _de_laminas('vitrina'),
    # el partido juvenil
    'salida': _tunel, 'gol': _de_laminas('gol'), 'gol_otro': lambda c, a, b, n: L.ESCENAS['gol'](c, b, a, n, {}), 'atajada': _de_laminas('atajada'),
    'ocasion': _de_laminas('chilena'), 'penales': _de_laminas('duelo'), 'gana': _de_laminas('abrazo'),
    'campeon': _de_laminas('copa_arriba'), 'pierde': lambda c, a, b, n: L.ESCENAS['derrota'](c, b, a, n, {}),
}


VERDE, NARANJA, AZUL, MORADO, DORADO, TEJA = (54, 150, 84), (232, 126, 34), (44, 112, 200), (124, 74, 178), (226, 164, 22), (196, 74, 52)
TINTAS = {'telefono': NARANJA, 'entreno': VERDE, 'pelea': TEJA, 'banca': AZUL, 'tunel': AZUL, 'bus': NARANJA, 'avion': (74, 158, 216),
          'oficina': DORADO, 'solo': MORADO, 'idolo': DORADO, 'estrella': DORADO, 'barrio': NARANJA, 'copa': DORADO,
          'salida': AZUL, 'gol': VERDE, 'gol_otro': TEJA, 'atajada': VERDE, 'ocasion': VERDE, 'penales': MORADO, 'gana': DORADO,
          'campeon': DORADO, 'pierde': AZUL}


def escena(screen, rect, nombre: str, a: F.Persona, b: F.Persona, n: int = 0, quieto: bool = False, turno: int = 0) -> bool:
    r = pygame.Rect(rect)

    def crear():
        with D.con_piel(), fondos.estadio('p'):                  # los pelados juegan en la cancha auxiliar
            s = L.encuadrar(lambda c: ESCENAS[nombre](c, a, b, n), *r.size)
        return D.duotono(s, TINTAS.get(nombre, VERDE))
    return poner(screen, r, ('escena', nombre, a.clave, b.clave, n), crear, quieto, (40, 40, 40), turno)


# ════════════════════════════════════════════════════════════ datos dibujados
def chip(screen, rect, puesto: str, linea: str, px: int = 16) -> None:
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, COLOR_LINEA.get(linea, PIZARRA), r)
    M.texto(screen, puesto, (r.centerx, r.centery + 1), px, 'negrita', M.PAPEL, 'center', r.width - 4)


def barra_potencial(screen, rect, media: int, desde: int, hasta: int, t: float = 1.0) -> None:
    """De 40 a 99: lo que ya es (tinta) y la franja donde puede quedar el techo."""
    r = pygame.Rect(rect)
    a, b = ESCALA

    def x(v):
        return r.x + round(r.width * max(0, min(1, (v - a) / (b - a))))
    pygame.draw.rect(screen, M.PAPEL, r)
    hoy, x0, x1 = x(media), x(desde), x(hasta)
    pygame.draw.rect(screen, M.PISTA, r.inflate(0, -4))
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y + 2, round((hoy - r.x) * t), r.height - 4))
    ancho = max(4, round((x1 - max(x0, hoy)) * t))
    pygame.draw.rect(screen, AMBAR, (max(x0, hoy), r.y + 2, ancho, r.height - 4))
    pygame.draw.rect(screen, M.TINTA, r, 2)


def grafica(screen, rect, evo: list) -> None:
    """La media (línea) y entre qué valores se creía que estaba su techo (franja), de cuando llegó a hoy."""
    r = pygame.Rect(rect)
    datos = tuple((float(p[0]), int(p[1]), int(p[2])) for p in evo[-30:])

    def crear():
        z = 2
        s = pygame.Surface((r.width * z, r.height * z))
        s.fill(M.PAPEL)
        x0, x1, y0, y1 = 34 * z, (r.width - 64) * z, 10 * z, (r.height - 12) * z
        bajo, alto = min(p[0] for p in datos) - 3, max(p[2] for p in datos) + 2
        puntos = datos if len(datos) > 1 else datos * 2

        def y(v):
            return y1 - (y1 - y0) * (v - bajo) / max(1, alto - bajo)
        xs = [x0 + (x1 - x0) * i / (len(puntos) - 1) for i in range(len(puntos))]
        arriba, abajo = [(a, y(p[2])) for a, p in zip(xs, puntos)], [(a, y(p[1])) for a, p in zip(xs, puntos)]
        for v in range(int(bajo) // 10 * 10, int(alto) + 1, 10):
            if v > bajo:
                pygame.draw.line(s, (214, 214, 214), (x0, y(v)), (x1, y(v)), z)
        pygame.draw.polygon(s, BANDA, arriba + abajo[::-1])
        pygame.draw.lines(s, BANDA_BORDE, False, arriba, 2 * z)
        pygame.draw.lines(s, BANDA_BORDE, False, abajo, 2 * z)
        linea = [(a, y(p[0])) for a, p in zip(xs, puntos)]
        pygame.draw.lines(s, M.TINTA, False, linea, 3 * z)
        pygame.draw.circle(s, M.TINTA, linea[-1], 5 * z)
        s = pygame.transform.smoothscale(s, r.size)
        for v in range(int(bajo) // 10 * 10, int(alto) + 1, 10):
            if v > bajo:
                M.texto(s, v, (28, y(v) / z), 14, 'texto', M.GRIS, 'midright')
        media, a, b = puntos[-1]
        ym, yb = y(media) / z, (y(a) + y(b)) / 2 / z
        if abs(ym - yb) < 18:                       # que los dos números no se pisen
            yb = ym - 18
        M.texto(s, round(media), (x1 / z + 10, ym), 17, 'negrita', M.TINTA, 'midleft')
        M.texto(s, f"{a}-{b}" if a != b else b, (x1 / z + 10, max(10, yb)), 16, 'negrita', AZUL, 'midleft')
        return s
    screen.blit(M.capa(('cantera_grafica', datos, r.size, M.LECTURA['texto_grande']), crear), r)
    pygame.draw.rect(screen, M.TINTA, r, 2)
