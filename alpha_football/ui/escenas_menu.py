# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — ESCENAS DE LOS MENÚS
Los dibujos grandes del menú principal y de las secciones de la carrera, cada uno con el color de lo suyo: el fondo
pintado va en dos tonos (`_fondo`) y las figuras, encima, a todo color. Mismas medidas que laminas.py: 960 × 600.

`poner` las pinta en el hilo de vinetas.py y las hace aparecer; con las animaciones apagadas se dibujan en el acto.
"""
from __future__ import annotations

import logging
import math
from collections import OrderedDict
from typing import Any, Callable, Optional

import pygame

from alpha_football.ui import figuras_tinta as F, fondos, laminas as L, manga as M, vinetas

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
def _nueva(c):
    _fondo(c, 'calle', (12, 52, 36), (150, 214, 170), 1.15, .5, .5)
    dt = F.persona({'id': 'profe-nuevo', 'nombre': 'Profe'}, 'Alpha', traje=True)
    for x, k in ((200, 1), (330, 2), (650, 3), (780, 4)):
        F.hincha(c, x, 440 + k % 2 * 20, 1.4, (34, 140, 84), PAPEL, 7 + k, True)
    L._sombra(c, 490, 588, 130)
    F.cuerpo(c, 490, 366, 1.55, dt, 'camina', boca=2)
    c.mancha([(566, 440), (664, 440), (668, 566), (562, 566)], (179, 0, 36), 8)
    c.tubo([(594, 440), (594, 394), (638, 394), (638, 440)], [5, 5, 5, 5], (90, 90, 90), 4)
    c.linea((570, 500), (660, 500), 7)
    return 470, 300


def _cargar(c):
    _fondo(c, 'vestuario', (12, 30, 62), (150, 188, 232), 1.25, .5, .2)
    c.tubo([(-20, 90), (980, 90)], [9, 9], (120, 120, 120), 6)
    for i, (x, e, uno, dos, n) in enumerate(((270, 2.0, (240, 196, 60), TINTA, 7), (500, 2.7, (46, 104, 178), PAPEL, 10),
                                             (742, 2.0, PAPEL, (179, 0, 36), 9))):
        c.tubo([(x, 90 + e * 6), (x + 14, 106), (x, 300 - e * 60), (x, 300 - e * 34)], [6, 6, 6, 6], (225, 225, 225), 4)
        _camiseta(c, x, 300, e, uno, dos, n, (-3, 0, 3)[i])
    return 500, 300


def _amistoso(c):
    _fondo(c, 'entrenamiento', (14, 82, 92), (206, 240, 238), 1.1, .5, .4)
    L._sombra(c, 330, 566, 120)
    L._sombra(c, 640, 566, 120)
    F.cuerpo(c, 340, 372, 1.35, _quien('amigo uno', (238, 120, 44), PAPEL, 8), 'da_la_mano', boca=2)
    F.cuerpo(c, 610, 372, 1.35, _quien('amigo dos', PAPEL, (20, 104, 118), 5), 'da_la_mano', espejo=True, boca=2)
    F.balon(c, 474, 556, 34, 12)
    return 480, 320


def _torneo(c):
    c.caja(0, 0, 960, 600, (232, 178, 44))
    L._rayos(c, 490, 250, (250, 214, 110), 26, 60, 3, 1.6)
    c.mancha([(0, 520), (960, 500), (960, 620), (0, 620)], (120, 80, 10), 0)
    c.mancha([(330, 500), (650, 500), (680, 620), (300, 620)], TINTA, 8)
    F.copa(c, 490, 504, 2.75)
    F.estrella(c, 490, 562, 28, (232, 178, 44), 0)
    L._confeti(c, 4, 46, (PAPEL, (179, 0, 36), TINTA))
    return 480, 300


def _retos(c):
    _fondo(c, 'tribuna_noche', (74, 22, 8), (250, 160, 96), 1.2, .5, .5)
    L._sombra(c, 650, 590, 180)
    F.cuerpo(c, 650, 352, 1.78, _quien('el gigante', (28, 28, 28), (236, 110, 34), 4), 'jarra', espejo=True, boca=0)
    L._sombra(c, 330, 584, 80)
    F.cuerpo(c, 330, 456, .9, _quien('el chico', PAPEL, (179, 0, 36), 10), 'puno', boca=1)
    F.balon(c, 440, 556, 30, 10)
    return 510, 320


def _editor(c):
    c.caja(0, 0, 960, 600, (92, 62, 138))
    for i in range(0, 960, 48):
        c.linea((i, 0), (i, 600), 2, (108, 78, 154))
        c.linea((0, i), (960, i), 2, (108, 78, 154))
    _camiseta(c, 470, 262, 3.5, PAPEL, (92, 62, 138))
    with c.en(470, 262, 0, 3.5):                                        # lo que ya está pintado
        c.mancha([(-40, 44), (-14, 34), (12, 46), (40, 32), (40, 88), (-40, 88)], (246, 190, 60), 0)
    with c.en(650, 330, 38, 1.5):                                       # el lápiz
        c.mancha([(-24, -190), (24, -190), (24, 80), (-24, 80)], (179, 0, 36), 6)
        c.mancha([(-8, -190), (8, -190), (8, 80), (-8, 80)], (222, 60, 84), 0)
        c.mancha([(-24, -226), (24, -226), (24, -190), (-24, -190)], (246, 176, 190), 6)
        c.mancha([(-24, 80), (24, 80), (0, 134)], (246, 222, 184), 6)
        c.mancha([(-9, 114), (9, 114), (0, 134)], TINTA, 0)
    
    return 490, 300


def _opciones(c):
    c.caja(0, 0, 960, 600, (96, 104, 112))
    L._rayos(c, 490, 290, (112, 120, 128), 22, 60, 2, 1.8)
    with c.en(490, 300, -8, 1.25):
        c.tubo([(0, -110), (10, -170), (90, -190), (140, -330)], [7, 7, 7, 7], TINTA, 0)
        c.forma([(-150, -104), (0, -90), (150, -104), (214, -40), (240, 110), (196, 158), (140, 110), (84, 54), (0, 62), (-84, 54),
                 (-140, 110), (-196, 158), (-240, 110), (-214, -40)], PAPEL, 9,
                lambda: c.forma([(-260, 40), (-140, 60), (0, 40), (140, 60), (260, 40), (240, 220), (-240, 220)], (214, 218, 222), 0))
        c.mancha([(-170, -50), (-138, -50), (-138, -22), (-110, -22), (-110, 10), (-138, 10), (-138, 38), (-170, 38), (-170, 10),
                  (-198, 10), (-198, -22), (-170, -22)], TINTA, 0)
        for x, y, col in ((154, -42, (246, 190, 60)), (190, -8, (179, 0, 36)), (118, -8, (46, 104, 178)), (154, 26, (34, 140, 84))):
            c.elipse(x, y, 17, 17, col, 6)
        for x in (-62, 62):
            c.elipse(x, 28, 36, 36, (60, 60, 60), 7)
            c.elipse(x, 24, 22, 22, (120, 120, 120), 4)
        c.caja(-26, -58, 52, 26, (179, 0, 36), 5)
    return 490, 300


def _salir(c):
    _fondo(c, 'tunel', (6, 6, 8), (170, 176, 188), 1.05, .5, .5)
    L._sombra(c, 480, 566, 110)
    F.cuerpo(c, 480, 372, 1.3, _quien('', (60, 60, 66), PAPEL, 10), 'aleja', de_espaldas=True)
    return 480, 320


# acción: (color de la franja, color de la letra, escena); el primero de la lista enseña a los jugadores en movimiento
MODOS = {
    'continuar': ((179, 0, 36), PAPEL, None),
    'nueva': ((24, 122, 74), PAPEL, _nueva),
    'cargar': ((40, 94, 166), PAPEL, _cargar),
    'amistoso': ((20, 128, 140), PAPEL, _amistoso),
    'torneo': ((240, 188, 52), TINTA, _torneo),
    'retos': ((214, 88, 28), PAPEL, _retos),
    'editor': ((122, 84, 176), PAPEL, _editor),
    'opciones': ((206, 212, 218), TINTA, _opciones),
    'salir': (PAPEL, TINTA, _salir),
}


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
