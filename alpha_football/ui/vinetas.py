# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS VIÑETAS DEL PARTIDO
Convierte lo que pasa en la cancha en un dibujo de tinta con sus protagonistas (muneco.py): remates, atajadas, tarjetas,
lesiones, cambios y las situaciones absurdas. También hace la insignia de cada club.

- escena(nombre, tam, ...): pide un dibujo. Se hace en un hilo y devuelve None hasta que esté; pedirlo unos minutos antes
  (`escena(...)` sin usar lo que devuelve) hace que ya esté cuando se necesite.
- dibujar(screen, capas, rect, desde, animada): lo pone en pantalla; con `animada` entra con un golpe de cámara y respira.
- insignia(equipo, alto): el escudo con los colores y el diseño del club.
"""
from __future__ import annotations

import itertools
import logging
import math
import queue
import threading
import time
from collections import OrderedDict
from typing import Any, Optional

import pygame

from alpha_football import capitan, identidad
from alpha_football.ciudad import talla_estadio
from alpha_football.ui import escudos
from alpha_football.ui import fondos
from alpha_football.ui import manga as M
from alpha_football.ui import muneco as Y
from alpha_football.ui import personajes as PJ
from alpha_football.ui import porteria
from alpha_football.ui.muneco import PAPEL, POSES, TINTA, TRAMA, ruido

logger = logging.getLogger(__name__)

ROJO, CLARO, MEDIO, CARTA = M.ROJO, 226, 188, (255, 214, 0)
SANGRE = 24                 # lo que sobra a cada lado para mover la cámara sin mostrar el borde
MAX_ESCENAS = 26

# ════════════════════════════════════════════════════════════ quién sale
_DORSALES: dict = {}


def _dorsal(n: Any, camiseta: tuple) -> Optional[pygame.Surface]:
    """El número con filo del color contrario: se lee también sobre rayas."""
    if n in (None, ''):
        return None
    claro = Y._luz(camiseta) <= .45
    clave = (str(n), claro)
    if clave not in _DORSALES:
        letra, borde = (PAPEL, TINTA) if claro else (TINTA, PAPEL)
        f = M.fuente(150, 'titulo')
        dentro, fuera = f.render(str(n), True, letra), f.render(str(n), True, borde)
        s = pygame.Surface((dentro.get_width() + 24, dentro.get_height() + 24), pygame.SRCALPHA)
        for i in range(16):
            s.blit(fuera, (12 + round(math.cos(i * math.pi / 8) * 11), 12 + round(math.sin(i * math.pi / 8) * 11)))
        s.blit(dentro, (12, 12))
        _DORSALES[clave] = s.subsurface(s.get_bounding_rect()).copy()
    return _DORSALES[clave]


def persona(j: Any, ficha: dict, dorsal: Any = None, estado: Optional[dict] = None, portero: Optional[bool] = None,
            evitar: tuple = (), capitan: bool = False) -> Y.Persona:
    """El jugador vestido con `ficha` (la de su club en este partido) y su número; con la cinta si es el `capitan`."""
    portero = getattr(j, 'posicion', '') == 'POR' if portero is None else portero
    ropa = Y.uniforme(ficha, portero, evitar)
    if capitan:
        ropa = Y.con_brazalete(ropa)
    r = Y.rasgos_de(j, PJ.salto_guardado(estado, j))
    return Y.Persona(r, ropa, _dorsal(dorsal, ropa['uno']), (tuple(r.values()), tuple(ropa.values()), str(dorsal)))


def arbitro(nombre: str = '') -> Y.Persona:
    r = {**PJ.rasgos(type('Arbitro', (), {'id': 0, 'nombre_completo': nombre or 'juez'})()), 'pelo': 'corto', 'boca': 'seria', 'extras': ()}
    return Y.Persona(r, dict(Y.ARBITRO), None, ('arbitro', nombre))


def tecnico(estado: dict) -> Y.Persona:
    """Tu técnico, con la cara de MI TÉCNICO y su traje."""
    from alpha_football import tecnico as T
    return _de_traje(T.rasgos(estado))


def _de_traje(r: dict) -> Y.Persona:
    from alpha_football.ui.figuras_tinta import ROPA_DT
    return Y.Persona(r, dict(ROPA_DT), None, ('dt', tuple(r.values())))


def cancha_neutral(estado: Optional[dict]) -> bool:
    """Una final de copa, o un torneo o reto en cancha neutral: el estadio es grande y no es de ninguno."""
    estado = estado or {}
    otro = estado.get('torneo_libre') or estado.get('reto_partido')
    if otro:
        return bool(((otro.get('t') or {}).get('reglas') or {}).get('neutral'))
    p = estado.get('partido_copa_dict') if estado.get('match_mode') == 'copa' else None
    return isinstance(p, dict) and p.get('fase') == 'Final'


class Reparto:
    """Los dos equipos de un partido ya vestidos: reparto.de(jugador, lado) da a cualquiera con su número."""

    def __init__(self, local: Any, visitante: Any, estado: Optional[dict] = None):
        self.fichas = dict(zip('lv', Y.fichas_partido(local, visitante)))
        self.dorsales = {'l': identidad.dorsales(local), 'v': identidad.dorsales(visitante)}
        self.equipos, self.estado, self._hechos = {'l': local, 'v': visitante}, estado, {}
        self.capitanes = {'l': capitan.titular(local), 'v': capitan.titular(visitante)}        # quién lleva la cinta
        self.talla = '' if cancha_neutral(estado) else talla_estadio(estado, local)      # si no, en la casa del local

    def de(self, j: Any, lado: str, portero: Optional[bool] = None) -> Optional[Y.Persona]:
        if j is None:
            return None
        cinta = j is self.capitanes.get(lado)
        clave = (id(j), lado, portero, cinta)
        if clave not in self._hechos:
            otro = self.fichas['v' if lado == 'l' else 'l']
            # se guarda también al jugador: si se fuera de la memoria, otro podría heredar su id() y su cara
            self._hechos[clave] = (j, persona(j, self.fichas[lado], self.dorsal(j, lado), self.estado, portero,
                                              (tuple(otro['principal']),), cinta))
        return self._hechos[clave][1]

    def tecnico(self, lado: str) -> Optional[Y.Persona]:
        """El DT de ese lado: el tuyo con su cara, el rival con la suya. None si no se sabe quién es."""
        clave = ('dt', lado)
        if clave not in self._hechos:
            eq, e, p = self.equipos[lado], self.estado or {}, None
            if getattr(e.get('mi_equipo'), 'id', None) == eq.id:
                p = tecnico(e)
            else:
                from alpha_football import entrenadores
                from alpha_football.ui.laminas import tecnico_rival
                dt = entrenadores.dt_de(e, eq) if e.get('datos_carrera') else None
                p = _de_traje(tecnico_rival(dt, eq.nombre).rasgos) if dt else None
            self._hechos[clave] = (None, p)
        return self._hechos[clave][1]

    def dorsal(self, j: Any, lado: str) -> Any:
        """El que lleva puesto; el id solo sirve si aún no tiene (se repite entre clubes)."""
        return getattr(j, 'dorsal', 0) or self.dorsales[lado].get(getattr(j, 'id', None), '')


# ════════════════════════════════════════════════════════════ fondos y objetos
def _rayos(c, x, y, color=PAPEL, cuantos=40, desde=150, ancho=1.0):
    for i in range(cuantos):
        a = (i + ruido(i + 5) * .6) * 2 * math.pi / cuantos
        g, d = (.012 + ruido(i + 28) * .035) * ancho, desde * (.8 + ruido(i + 10) * .9)
        c.poli([(x + math.cos(a) * d, y + math.sin(a) * d), (x + math.cos(a - g) * 1900, y + math.sin(a - g) * 1900),
                (x + math.cos(a + g) * 1900, y + math.sin(a + g) * 1900)], color)


def _rapido(c, color=TINTA, semilla=3, cuantas=34, y0=-60, y1=740):
    """Líneas de velocidad horizontales."""
    for i in range(cuantas):
        y, x = y0 + ruido(i + semilla) * (y1 - y0), -500 + ruido(i * 3 + semilla) * 1700
        largo, g = 200 + ruido(i + semilla + 40) * 800, 1 + ruido(i + semilla + 80) * 5
        c.poli([(x, y), (x + largo, y - g), (x + largo * 1.05, y), (x + largo, y + g)], color)


def _estallido(c, x, y, r, color=ROJO, puntas=13, w=6, semilla=0):
    p = []
    for i in range(puntas * 2):
        a, k = i * math.pi / puntas + .1, (.8 + ruido(i + 16 + semilla) * .45) if i % 2 == 0 else .52
        p.append((x + math.cos(a) * r * k, y + math.sin(a) * r * k))
    c.poli(p, color)
    if w:
        c.cruda(p, None, w)


def _tribuna(c, noche=False):
    """El público, la valla y el pasto."""
    raya = .6 if noche else .79                                # a qué altura de la foto empieza el pasto
    (x0, y0), (x1, y1) = c._px([(-420, 500 - 1300 * raya), (1660, 500 + 1300 * (1 - raya))])
    if fondos.poner(c.s, 'tribuna_noche' if noche else 'tribuna_dia', (x0, y0, x1 - x0, y1 - y0), (0, 110) if noche else (255, 110)):
        _pasto(c, noche)
        return
    c.poli([(-900, -400), (2200, -400), (2200, 470), (-900, 470)], 40 if noche else 238)
    for f in range(4):
        for i in range(34):
            x, y, s = -420 + i * 62 + f * 23, 178 + f * 62, ruido(i + f * 71)
            g = (62, 78, 94, 70)[int(s * 4)] if noche else (150, 172, 198, 184)[int(s * 4)]
            c.poli([(x - 24, y + 70), (x - 18, y + 8 - s * 10), (x + 18, y + 8 - s * 10), (x + 24, y + 70)], g)
            c.elipse(x, y - 8 - s * 12, 13, 15, g)
            if s > .76:
                c.linea((x - 14, y + 8), (x - 24, y - 44), g, 9)
                c.linea((x + 14, y + 8), (x + 26, y - 40), g, 9)
    c.poli([(-900, 424), (2200, 424), (2200, 500), (-900, 500)], 26 if noche else PAPEL)
    c.linea((-900, 424), (2200, 424), 150 if noche else TINTA, 5)
    _pasto(c, noche)


def _pasto(c, noche=False, y=500):
    c.poli([(-900, y), (2200, y), (2200, 1300), (-900, 1300)], 22 if noche else 246)
    for i in range(-3, 6):
        c.poli([(i * 420, y), (i * 420 + 190, y), (i * 420 + 270, 1300), (i * 420 - 90, 1300)], 36 if noche else 226)
    c.linea((-900, y), (2200, y), 150 if noche else TINTA, 5)
    for i in range(60):
        u = ruido(i + 290)
        x, yy, largo = -500 + ruido(i + 100) * 2100, y + 24 + u * 190, 10 + ruido(i + 200) * 40
        c.linea((x, yy), (x + largo, yy - 2), 110 if noche else 150, 2 + u * 2)


def _sombra(c, x, w=190):
    c.elipse(x, 690, w, 20, TRAMA)
    c.elipse(x, 692, w * .72, 10, TINTA)


def _polvo(c, x, y, n=16, lado=-1):
    for i in range(n):
        r = 5 + ruido(i + 4) * 17
        px, py = x + lado * ruido(i + 9) * 170, y - ruido(i + 14) * 74
        c.elipse(px, py, r + 4, r + 4, TINTA)
        c.elipse(px, py, r, r, PAPEL)


def _estela(c, puntos, ancho=40, color=TINTA):
    """Barrido detrás de un balón o un pie: `puntos` desde la cola hasta la punta."""
    t = Y.Tubo([(x, y, ancho * (.1 + .9 * i / (len(puntos) - 1))) for i, (x, y) in enumerate(puntos)])
    c._rellenar(t.q, color)


def _red(c, x0, x1, y0, y1, color=150, golpe=None):
    """El arco visto de frente, con la red. `golpe`: dónde la hunde el balón."""
    (px0, py0), (px1, py1) = c._px([(x0, y0), (x1, y1)])
    k = (px1 - px0) / (x1 - x0)
    porteria.pintar(c.s, px0, px1, py0, py1, 26 * k, c._px([golpe])[0] if golpe else (0, 0), .8 if golpe else 0, (color,) * 3, mallas=16)


def _gota(c, x, y, s=1.0):
    c.forma([(x, y - 22 * s, 1), (x + 11 * s, y + 4 * s), (x, y + 14 * s), (x - 11 * s, y + 4 * s)], PAPEL, 4)


def _tarjeta(c, x, y, color, giro=12):
    with c.con(x, y, giro):
        c.poli([(-34, -48), (34, -48), (34, 48), (-34, 48)], color)
        c.cruda([(-34, -48), (34, -48), (34, 48), (-34, 48)], None, 8)


def _perro(c, x, y, s=1.0):
    with c.con(x, y, -6, s):
        for px, d in ((-92, -34), (-66, 26), (58, -30), (84, 34)):          # patas al galope
            c.forma([(px - 12, 30), (px + 14, 28), (px + d + 10, 104), (px + d - 12, 104)], PAPEL, 6)
        c.forma([(-112, -8), (-160, -62), (-172, -104, 1), (-138, -76), (-100, -34)], PAPEL, 6)
        c.forma([(-118, -20), (-60, -46), (30, -46), (96, -30), (104, 20), (40, 46), (-60, 48), (-118, 30)], PAPEL, 7,
                lambda: (c.forma([(-90, -60), (-30, -56), (-34, 0), (-84, 4)], TINTA, 0),
                         c.forma([(-120, 24), (110, 14), (110, 80), (-120, 80)], TRAMA, 0)))
        c.forma([(78, -36), (92, -98), (138, -112), (176, -84), (222, -66), (218, -40), (166, -26), (110, -4)], PAPEL, 7)
        c.forma([(98, -98), (72, -124), (52, -70), (76, -42), (100, -62)], TINTA, 4)
        c.elipse(146, -82, 7, 9, TINTA)
        c.elipse(220, -62, 12, 10, TINTA)
        c.forma([(168, -30), (196, -30), (192, 6), (174, 2)], ROJO, 4)


def _gallina(c, x, y, s=1.0):
    with c.con(x, y, 0, s):
        for px in (-16, 22):
            c.linea((px, 50), (px - 4, 104), TINTA, 7)
            c.linea((px - 4, 104), (px + 24, 106), TINTA, 7)
        c.forma([(-110, -58, 1), (-74, -30), (-96, -14, 1), (-60, 30), (0, 56), (58, 34), (74, -20), (92, -84), (72, -112),
                 (44, -100), (28, -50), (-24, -26)], PAPEL, 7, lambda: c.forma([(-60, 20), (80, 10), (70, 80), (-60, 80)], TRAMA, 0))
        c.forma([(-46, -8), (18, -14), (6, 26), (-34, 24)], PAPEL, 5)
        c.forma([(48, -108), (44, -138), (62, -122), (72, -146), (82, -120), (98, -128), (88, -100)], ROJO, 5)
        c.forma([(90, -90, 1), (124, -78, 1), (88, -66, 1)], CARTA, 4)
        c.elipse(74, -88, 6, 7, TINTA)


def _dron(c, x, y, s=1.0):
    with c.con(x, y, -8, s):
        for d in (-1, 1):
            c.linea((0, 0), (d * 104, -22), TINTA, 13)
            c.elipse(d * 104, -40, 78, 10, TRAMA)
            c.linea((d * 104 - 74, -40), (d * 104 + 74, -40), TINTA, 5)
            c.linea((d * 104, -40), (d * 104, -10), TINTA, 9)
        c.forma([(-52, -24), (52, -24), (64, 6), (34, 34), (-34, 34), (-64, 6)], PAPEL, 7)
        c.elipse(0, 8, 21, 21, TINTA)
        c.elipse(0, 8, 9, 9, ROJO)


def _bota(c, x, y, s, giro):
    with c.con(x, y, giro, s):
        Y._botin(c, 0, 0, 1.6, 0)


def _garabato(c, x, y, s=1.0):
    """Enojo de historieta: nubecita con rayos y espirales."""
    with c.con(x, y, 0, s):
        c.forma([(-96, 6), (-88, -40), (-40, -56), (4, -66), (52, -54), (94, -34), (98, 10), (56, 34), (-8, 42), (-60, 36)], PAPEL, 7)
        c.plumas([[(-62, -8), (-44, -30), (-32, -6), (-50, 6), (-52, -10)], [(30, -30), (62, -4)], [(62, -30), (30, -2)]], 7)
        c.forma([(-14, -42, 1), (10, -42, 1), (0, -14, 1), (16, -14, 1), (-12, 26, 1), (-6, -4, 1), (-20, -4, 1)], ROJO, 3)


def _mareo(c, x, y):
    for i in range(5):
        a = i * 1.257
        px, py, p = x + math.cos(a) * 92, y + math.sin(a) * 30, []
        for k in range(10):
            r = 21 if k % 2 == 0 else 9
            p.append((px + math.sin(k * math.pi / 5) * r, py - math.cos(k * math.pi / 5) * r))
        c.poli(p, PAPEL)
        c.cruda(p, None, 5)


# ════════════════════════════════════════════════════════════ escenas
# Cada escena recibe el fondo `f`, las figuras `g` y el reparto: a (protagonista), b (el otro) y n (variante).
class _Tabla:
    def __init__(self, f, g):
        self.f, self.g = f, g

    def figura(self, p, pose, dx=0, dy=0, espejo=False, giro=0, k=1.0, **op):
        """Un muñeco parado en dx, dy (la pose ya trae su sitio); en espejo gira sobre x = 640."""
        if p is None:
            return None
        with self.g.con(640 + dx, 690 + dy, giro, -k if espejo else k, k):
            with self.g.con(-640, -690):
                return Y.dibujar(self.g, p, POSES[pose] if isinstance(pose, str) else pose, espejo=espejo, **op)


def _donde(p, pose, punto, dx=0, dy=0) -> tuple:
    """Dónde queda una parte del cuerpo de `p` al dibujarlo en (dx, dy): así el balón y la tarjeta caen en su sitio."""
    h = Y.huesos(POSES[pose], Y._talla(p))
    x, y = h[punto] if not punto.startswith('suela') else h[punto][1]
    return x + dx, y + dy


REMATES = {   # pose: (dx, dy, con qué le pega, dónde va el balón desde ahí, por dónde viene (desde el balón))
    'zapatazo': (-20, 0, 'suela1', (40, -62), [(-420, 330), (-250, 300), (-100, 170), (-12, 16)]),
    'volea': (60, 0, 'suela1', (30, -66), [(-380, 400), (-190, 320), (-70, 160), (-6, 16)]),
    'chilena': (90, 90, 'suela1', (-52, -30), [(620, -60), (380, -130), (160, -110), (16, -14)]),
    'cabezazo': (-60, 30, 'coronilla', (78, 6), [(-500, -120), (-300, -100), (-120, -60), (-14, -8)]),
}
_ORDEN_REMATES = ('zapatazo', 'volea', 'chilena', 'cabezazo')


def _remate(t, cual, a, red=True, color=ROJO):
    dx, dy, con, (ox, oy), camino = REMATES[cual]
    bx, by = _donde(a, cual, con, dx + ox, dy + oy)
    _estallido(t.f, bx, by, 330, color)
    _rayos(t.f, bx, by, TINTA, 34, 420)
    if cual != 'chilena':
        _estela(t.g, [(bx + x, by + y) for x, y in camino], 46)
    t.figura(a, cual, dx, dy)
    if cual in ('zapatazo', 'volea'):
        _polvo(t.g, 560, 690)
    Y.balon(t.g, bx, by, 62, 20)


def _es_gol(t, a, b, n):
    _red(t.f, 760, 1500, 70, 640, 176)
    _remate(t, _ORDEN_REMATES[n % 4], a)


def _es_festejo(t, a, b, n):
    _rayos(t.f, 660, 330, CLARO, 30, 240, 2.4)
    _estallido(t.f, 670, 330, 420)
    t.figura(a, 'festejo' if n % 2 == 0 else 'puño')       # él solo: con otro al lado no se sabía quién lo hizo


def _es_tiro(t, a, b, n):
    _tribuna(t.f)
    _rapido(t.f, semilla=n + 3, cuantas=16, y0=-40, y1=420)
    if b is not None:
        t.figura(b, 'barrida', 350, 0, espejo=True)
    bx, by = _donde(a, 'zapatazo', 'suela1', -110 + 70, -70)
    _estela(t.g, [(bx - 440, by + 300), (bx - 260, by + 250), (bx - 110, by + 130), (bx - 10, by + 14)], 34)
    _sombra(t.g, 540)
    t.figura(a, 'zapatazo', -110, 0)
    Y.balon(t.g, bx, by, 46, 30)


def _es_ataque(t, a, b, n):
    _tribuna(t.f)
    _rapido(t.f, semilla=n + 11, cuantas=22, y0=-40, y1=430)
    if b is not None:
        t.figura(b, 'carrera', -330, -14, k=.9)
    _sombra(t.g, 720)
    t.figura(a, 'conduce' if n % 2 else 'carrera', 60, 0)
    _polvo(t.g, 560, 690, 14)
    Y.balon(t.g, 1010, 640, 44, 60)


def _es_ocasion(t, a, b, n):
    _tribuna(t.f)
    _red(t.f, 850, 1560, 90, 500, 176)
    _sombra(t.g, 600)
    t.figura(a, 'lamento', -60, 0)
    _gota(t.g, 730, 120, 1.7)
    _gota(t.g, 760, 176, 1.2)
    Y.balon(t.g, 1010, 130, 36, 10)


def _es_atajada(t, a, b, n):
    _red(t.f, 60, 1330, -40, 690, 196)
    x, y = _donde(a, 'vuelo', 'mano2', -90 + 92, 70 - 30)
    _estallido(t.f, x, y, 200, PAPEL, 12, 7)
    _rayos(t.f, x, y, TINTA, 26, 420, .8)
    _estela(t.g, [(x + 360, y + 320), (x + 250, y + 230), (x + 120, y + 110), (x + 20, y + 20)], 40)
    Y.balon(t.g, x, y, 58, 40)
    t.figura(a, 'vuelo', -90, 70)


def _es_defensa(t, a, b, n):
    _tribuna(t.f)
    _rapido(t.f, semilla=n + 21, cuantas=14, y0=60, y1=420)
    if b is not None:
        t.figura(b, 'carrera', 330, 0, k=.94)
    _polvo(t.g, 420, 690, 22)
    t.figura(a, 'barrida', 60, 20)
    Y.balon(t.g, 1010, 610, 44, 10)


def _es_falta(t, a, b, n):
    _tribuna(t.f)
    if b is not None:
        t.figura(b, 'caido', 350, 0)
        _mareo(t.g, 850, 250)
    _polvo(t.g, 560, 690, 20)
    t.figura(a, 'barrida', -110, 10)


def _es_tarjeta(t, a, b, n, roja=False):
    if roja:
        _estallido(t.f, 700, 200, 560, ROJO, 16, 7)
        _rayos(t.f, 700, 200, TINTA, 30, 640)
    else:
        _tribuna(t.f)
        _rayos(t.f, 560, -40, PAPEL, 26, 160, 1.3)
    if a is not None:
        t.figura(a, 'protesta', 330, 0, espejo=True)
        _garabato(t.g, 1130, 60, .95)
    if b is not None:
        x, y = _donde(b, 'tarjeta', 'mano2', -180 + 18, -64)
        _tarjeta(t.g, x, y, ROJO if roja else CARTA)
        t.figura(b, 'tarjeta', -180, 0)


def _es_roja(t, a, b, n):
    _es_tarjeta(t, a, b, n, True)


def _es_lesion(t, a, b, n):
    _tribuna(t.f)
    t.f.poli([(-900, -400), (2200, -400), (2200, 1300), (-900, 1300)], TRAMA)
    _estallido(t.f, 760, 520, 330, PAPEL, 14, 6)
    _sombra(t.g, 640, 270)
    t.figura(a, 'caido', 70, 6)
    _mareo(t.g, 560, 250)


def _es_penal_fallado(t, a, b, n):
    _tribuna(t.f)
    _red(t.f, 800, 1500, 110, 500, 176)
    _estela(t.g, [(880, 420), (960, 250), (1030, 150), (1080, 80)], 30)
    Y.balon(t.g, 1090, 64, 42, 10)
    _sombra(t.g, 600)
    t.figura(a, 'lamento', -70, 0)
    _gota(t.g, 730, 120, 1.7)


def _es_cambio(t, a, b, n):
    _tribuna(t.f)
    _sombra(t.g, 860)
    _sombra(t.g, 420)
    if b is not None:
        t.figura(b, 'camina', 250, 0, espejo=False)
    t.figura(a, 'carrera', -230, 0)


def _es_descanso(t, a, b, n):
    t.f.poli([(-900, -400), (2200, -400), (2200, 1300), (-900, 1300)], 236)
    t.f.poli([(-900, -400), (2200, -400), (2200, 60), (-900, 240)], TRAMA)          # el túnel
    _pasto(t.f)
    for i, x in enumerate((-60, 1340)):
        t.f.poli([(x - 60, -400), (x + 60, -400), (x + 60, 520), (x - 60, 520)], TINTA)
    _sombra(t.g, 380)
    _sombra(t.g, 940)
    if b is not None:
        t.figura(b, 'camina', 300, 0, espejo=True)
    t.figura(a, 'camina', -300, 0)
    _gota(t.g, 520, 110, 1.4)


def _es_inicio(t, a, b, n):
    _tribuna(t.f)
    _rayos(t.f, 640, 330, PAPEL, 28, 330, 1.2)
    _sombra(t.g, 400)
    _sombra(t.g, 880)
    if b is not None:
        t.figura(b, 'pose', 270, 0, espejo=True)
    t.figura(a, 'pose', -270, 0)
    Y.balon(t.g, 640, 640, 52, 15)


def _es_dt(t, a, b, n):
    """Órdenes desde la raya: táctica, mentalidad o aviso del banco."""
    _tribuna(t.f)
    _rayos(t.f, 640, 200, PAPEL, 24, 260, 1.4)
    _sombra(t.g, 650)
    t.figura(a, 'tarjeta', 0, 0)


def _es_furia(t, a, b, n):
    """Envión, poseídos: un equipo en llamas."""
    _estallido(t.f, 640, 380, 620, ROJO, 18, 7)
    _rayos(t.f, 640, 380, TINTA, 40, 700)
    t.figura(a, 'puño', -40, 0)


# ---- situaciones absurdas: un personaje perplejo y la cosa que entró a la cancha
def _con_objeto(pintar, pose='protesta', noche=False, dx=-190):
    def escena_(t, a, b, n):
        _tribuna(t.f, noche)
        _rapido(t.f, 150 if noche else TINTA, n + 7, 9, -40, 300)
        _sombra(t.g, 640 + dx)
        t.figura(a, pose, dx, 0)
        pintar(t, a, b, n)
    return escena_


def _lluvia(t, *_):
    for i in range(110):
        x, y, largo = -300 + ruido(i + 77) * 1900, -200 + ruido(i + 40) * 960, 60 + ruido(i + 5) * 90
        t.g.linea((x, y), (x - largo * .34, y + largo), TINTA if i % 3 else PAPEL, 4)
    for i in range(6):
        t.g.elipse(200 + i * 190, 700 + ruido(i) * 30, 90, 13, 150)
        t.g.elipse(200 + i * 190, 698 + ruido(i) * 30, 70, 8, PAPEL)


def _humo(t, *_):
    for i in range(30):
        x, y, r = 640 + ruido(i + 3) * 720, 690 - ruido(i + 30) * 620, 50 + ruido(i + 60) * 80
        t.g.elipse(x, y, r + 7, r + 7, TINTA)
        t.g.elipse(x, y, r, r, (PAPEL, 214, 236)[i % 3])


def _apagon(t, *_):
    t.f.poli([(560, -300), (700, -300), (1080, 760), (200, 760)], 74)
    t.f.poli([(596, -300), (664, -300), (900, 760), (380, 760)], 120)


def _balon_roto(t, *_):
    c = t.g
    c.forma([(850, 676), (866, 616), (930, 632), (960, 590), (1016, 610), (1050, 676), (950, 694)], PAPEL, 7,
            lambda: (c.forma([(900, 620), (950, 630), (930, 670), (890, 660)], TINTA, 0),
                     c.forma([(1000, 610), (1050, 640), (1010, 690)], TINTA, 0)))
    _estallido(c, 1110, 530, 90, PAPEL, 9, 5)


def _hincha(t, a, b, n):
    p = Y.Persona(PJ.rasgos(type('H', (), {'id': 4421 + n})()),
                  {'uno': (214, 214, 214), 'dos': (90, 90, 90), 'diseno': 'franjas', 'pantalon': (120, 120, 120), 'medias': (255, 255, 255),
                   'guante': False}, None)
    _sombra(t.g, 950)
    t.figura(p, 'brazos', 290, 0, espejo=True)


def _pelea(t, a, b, n):
    if b is not None:
        t.figura(b, 'protesta', 330, 0, espejo=True)
    _humo_chico(t.g, 650, 560)
    _garabato(t.g, 730, 40, .9)


def _humo_chico(c, x, y):
    for i in range(16):
        r = 26 + ruido(i + 60) * 40
        px, py = x + (ruido(i + 3) - .5) * 260, y + (ruido(i + 30) - .5) * 200
        c.elipse(px, py, r + 6, r + 6, TINTA)
        c.elipse(px, py, r, r, PAPEL)


def _signos(t, *_):
    for x, y, s, giro in ((900, 170, 1.0, 10), (1060, 300, .7, 22)):
        with t.g.con(x, y, giro, s):
            t.g.forma([(-26, -120, 1), (30, -120, 1), (14, 30, 1), (-14, 30, 1)], ROJO, 8)
            t.g.elipse(0, 74, 24, 24, TINTA)
            t.g.elipse(0, 74, 17, 17, ROJO)


def _insectos(t, *_):
    for i in range(16):
        x, y = 660 + ruido(i + 3) * 560, 40 + ruido(i + 50) * 460
        t.g.elipse(x - 5, y - 13, 12, 9, PAPEL)
        t.g.cruda([(x - 17, y - 13), (x - 5, y - 23), (x + 7, y - 13), (x - 5, y - 4)], None, 3)
        t.g.elipse(x, y, 17, 11, CARTA)
        t.g.linea((x - 4, y - 10), (x - 4, y + 10), TINTA, 5)
        t.g.linea((x + 6, y - 9), (x + 6, y + 9), TINTA, 5)


def _laser(t, *_):
    t.g.poli([(1500, 40), (1500, 58), (560, 150), (560, 144)], ROJO)
    _estallido(t.g, 556, 146, 60, PAPEL, 8, 4)


def _notas(t, *_):
    for i, (x, y) in enumerate(((850, 180), (1000, 80), (1080, 270), (930, 380))):
        t.g.elipse(x, y, 25, 18, TINTA)
        t.g.linea((x + 21, y), (x + 21, y - 96), TINTA, 9)
        t.g.poli([(x + 18, y - 98), (x + 72, y - 70), (x + 72, y - 40), (x + 18, y - 68)], ROJO if i == 1 else TINTA)


OBJETOS = {
    'perro': _con_objeto(lambda t, *_: (_sombra(t.g, 960, 170), Y.balon(t.g, 1190, 520, 40, 10), _perro(t.g, 950, 580, 1.35)), 'protesta'),
    'gallina': _con_objeto(lambda t, *_: (_sombra(t.g, 940, 110), _gallina(t.g, 940, 540, 1.45)), 'lamento'),
    'dron': _con_objeto(lambda t, *_: _dron(t.g, 940, 150, 1.5), 'protesta'),
    'lluvia': _con_objeto(_lluvia, 'camina', dx=0),
    'humo': _con_objeto(_humo, 'lamento'),
    'apagon': _con_objeto(_apagon, 'protesta', True, dx=0),
    'balon': _con_objeto(_balon_roto, 'protesta'),
    'bota': _con_objeto(lambda t, *_: (_estela(t.g, [(700, 640), (820, 480), (910, 330), (960, 230)], 30),
                                       _bota(t.g, 960, 200, 1.5, -38)), 'lamento'),
    'hincha': _con_objeto(_hincha, 'protesta'),
    'pelea': _con_objeto(_pelea, 'protesta'),
    'abejas': _con_objeto(_insectos, 'lamento'),
    'laser': _con_objeto(_laser, 'protesta', dx=-160),
    'musica': _con_objeto(_notas, 'brazos'),
    'susto': _con_objeto(_signos, 'lamento'),
}
DE_INCIDENTE = {
    'perro_cancha': 'perro', 'cabezazo_mascota': 'perro', 'mascota_baila': 'musica', 'gallina': 'gallina', 'dron': 'dron',
    'lluvia_fuerte': 'lluvia', 'charco': 'lluvia', 'humo': 'humo', 'viento': 'humo', 'apagon': 'apagon', 'balon_pinchado': 'balon',
    'guayo_roto': 'bota', 'hincha_abrazo': 'hincha', 'novia_tribuna': 'hincha', 'ex_tribuna': 'hincha', 'pelea_banco': 'pelea',
    'dt_reclama': 'pelea', 'choque_companeros': 'pelea', 'abejas': 'abejas', 'laser': 'laser', 'banda_papayera': 'musica',
    'himno': 'musica', 'ole': 'musica', 'ola': 'musica',
}

ESCENAS = {
    'inicio': _es_inicio, 'ataque': _es_ataque, 'tiro': _es_tiro, 'ocasion': _es_ocasion, 'gol': _es_festejo, 'remate': _es_gol,
    'atajada': _es_atajada, 'defensa': _es_defensa, 'falta': _es_falta, 'amarilla': _es_tarjeta, 'roja': _es_roja,
    'lesion': _es_lesion, 'penal_fallado': _es_penal_fallado, 'cambio': _es_cambio, 'descanso': _es_descanso, 'dt': _es_dt,
    'furia': _es_furia, **OBJETOS,
}
# (centro x, centro y, zoom) de la cámara en una viñeta apaisada de 300 px de alto
CAMARA = {'gol': (660, 165, .45), 'atajada': (760, 270, .5), 'lesion': (680, 420, .56), 'falta': (660, 400, .46),
          'defensa': (690, 380, .46), 'tiro': (760, 290, .45), 'ataque': (690, 315, .44), 'remate': (730, 270, .45),
          'amarilla': (690, 170, .43), 'roja': (690, 170, .43), 'dt': (650, 190, .46), 'cambio': (650, 300, .44)}
CAMARA_NORMAL = (650, 338, .42)


# ════════════════════════════════════════════════════════════ taller (hilo que dibuja)
_hechas: OrderedDict = OrderedDict()
_pedidas: set = set()
_cola: queue.PriorityQueue = queue.PriorityQueue()       # (turno, orden de llegada, clave, trabajo)
_llegada = itertools.count()
_reposo = [0.0]                         # hasta cuándo el taller no empieza nada nuevo
_hilo: Optional[threading.Thread] = None


def _pintar(nombre: str, tam: tuple, camara: tuple, detalle: float, a, b, n: int, talla: str = '') -> tuple:
    """(fondo, figuras) a tamaño real, con SANGRE a cada lado."""
    w, h = tam[0] + SANGRE * 2, tam[1] + SANGRE * 2
    grande = (round(w * detalle), round(h * detalle))
    cx, cy, z = camara
    k = z * detalle
    m = (k, 0, 0, k, grande[0] / 2 - cx * k, grande[1] / 2 - cy * k)
    f, g = Y.Tinta(grande, m, 14, 3), Y.Tinta(grande, m)
    f.s.fill(PAPEL)
    with fondos.estadio(talla):
        ESCENAS[nombre](_Tabla(f, g), a, b, n)
    figuras = Y.filo(g.s, max(2, round(4 * detalle)))
    return pygame.transform.smoothscale(f.s, (w, h)), pygame.transform.smoothscale(figuras, (w, h))


def _trabajar() -> None:
    while True:
        turno, n, clave, args = _cola.get()
        if time.monotonic() < _reposo[0]:           # la devuelve: al volver puede haber algo más urgente
            _cola.put((turno, n, clave, args))
            time.sleep(.02)
            continue
        if callable(args):
            try:
                args()
            except Exception as e:
                logger.error(f"No se pudo adelantar {clave}: {e}", exc_info=True)
            _pedidas.discard(clave)
            continue
        try:
            capas = _pintar(*args)
        except Exception as e:
            logger.error(f"No se pudo dibujar la viñeta {args[0]}: {e}", exc_info=True)
            capas = ()
        _guardar(clave, capas)


def _guardar(clave, capas) -> None:
    _hechas[clave] = capas
    _pedidas.discard(clave)
    while len(_hechas) > MAX_ESCENAS:
        _hechas.popitem(last=False)


def escena(nombre: str, tam: tuple, a: Optional[Y.Persona] = None, b: Optional[Y.Persona] = None, n: int = 0,
           camara: Optional[tuple] = None, detalle: float = 1.6, ya: bool = False, talla: str = '') -> Optional[tuple]:
    """Las dos capas del dibujo, o None mientras se hace. Con `ya` se dibuja en el acto (pantallas quietas)."""
    nombre = nombre if nombre in ESCENAS else 'ataque'
    camara = camara or CAMARA.get(nombre, CAMARA_NORMAL)
    clave = (nombre, tuple(tam), camara, detalle, a.clave if a else None, b.clave if b else None, n, talla)
    capas = _hechas.get(clave)
    if capas is not None:
        try:
            _hechas.move_to_end(clave)
        except KeyError:            # el hilo la acaba de sacar
            pass
        return capas or None
    args = (nombre, tuple(tam), camara, detalle, a, b, n, talla)
    if ya:
        try:
            _guardar(clave, _pintar(*args))
        except Exception as e:
            logger.error(f"No se pudo dibujar la viñeta {nombre}: {e}", exc_info=True)
            _guardar(clave, ())
        return _hechas.get(clave) or None
    encargar(clave, args)
    return None


def encargar(clave: tuple, trabajo: Any, turno: int = 1) -> None:
    """Deja en la cola del hilo una escena (los datos de `_pintar`) o cualquier función sin argumentos. Primero va el turno menor."""
    global _hilo
    if clave in _pedidas:
        return
    _pedidas.add(clave)
    if _hilo is None or not _hilo.is_alive():
        _hilo = threading.Thread(target=_trabajar, name='vinetas', daemon=True)
        _hilo.start()
    _cola.put((turno, next(_llegada), clave, trabajo))


def descansar(segundos: float = .15) -> None:
    """El taller no empieza otro dibujo en este rato: le deja el procesador a una animación (se llama en cada cuadro)."""
    _reposo[0] = time.monotonic() + segundos


def esperar(limite: float = 5.0) -> None:
    """Espera a que el taller termine (capturas y pruebas)."""
    fin = time.monotonic() + limite
    while _pedidas and time.monotonic() < fin:
        time.sleep(.01)


def fondo(screen, capas: tuple, rect, desde: int = 0) -> None:
    """Solo la capa de atrás, meciéndose un poco (las figuras las mueve vineta_viva.py)."""
    r, antes = pygame.Rect(rect), screen.get_clip()
    screen.set_clip(r.clip(antes))
    screen.blit(capas[0], (r.x - SANGRE + round(14 * math.sin((pygame.time.get_ticks() - desde) / 1500)), r.y - SANGRE))
    screen.set_clip(antes)


def dibujar(screen, capas: tuple, rect, desde: int = 0, animada: bool = True) -> None:
    """Pone las capas en `rect`. `desde`: el instante en que apareció (golpe de cámara de 220 ms y luego respira)."""
    r = pygame.Rect(rect)
    dx = dy = fx = 0.0
    if animada:
        t = pygame.time.get_ticks() - desde
        if t < 220:
            k = (1 - t / 220) ** 2
            dx, dy = -k * (SANGRE - 4), k * 8 * math.sin(t * .09)
        else:
            dx, dy = math.sin((t - 220) / 1500) * 7, math.sin((t - 220) / 1100) * 3
        fx = -dx * .5
    antes = screen.get_clip()
    screen.set_clip(r.clip(antes))
    screen.blit(capas[0], (r.x - SANGRE + round(fx), r.y - SANGRE))
    screen.blit(capas[1], (r.x - SANGRE + round(dx), r.y - SANGRE + round(dy)))
    screen.set_clip(antes)


def figura(p: Y.Persona, pose: str, alto: int, espejo: bool = False, mano: Optional[str] = None) -> pygame.Surface:
    """Un solo muñeco recortado, con su filo de papel, a `alto` px (carteles y figura del partido)."""
    def crear():
        k = 2 * alto / 760
        c = Y.Tinta((round(1500 * k), round(1100 * k)), (-k if espejo else k, 0, 0, k, (1390 if espejo else 110) * k, 260 * k))
        Y.dibujar(c, p, POSES[pose], espejo=espejo, mano=mano)
        s = Y.filo(c.s, max(2, round(8 * k)))
        s = s.subsurface(s.get_bounding_rect())
        return pygame.transform.smoothscale(s, (max(1, round(s.get_width() * alto / s.get_height())), alto))
    return M.capa(('muneco', p.clave, pose, alto, espejo, mano), crear)


# ════════════════════════════════════════════════════════════ insignia
def insignia(equipo: Any, alto: int) -> pygame.Surface:
    """El escudo del club en el partido: sin las letras de las iniciales."""
    return escudos.insignia(equipo, alto, letras=False)
