# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA MARIONETA
El muñeco de muneco.py partido en piezas ya pintadas (cabeza, torso, brazos, piernas), para moverlo a 60 cuadros por
segundo: dibujarlo entero tarda unos 15 ms; armarlo con las piezas, unos 3.

- Marioneta(persona, espejo): las piezas de alguien. Se pintan al pedirlas; `preparar(poses)` las deja listas antes.
- dibujar(screen, pose, x, y, zoom): lo pone con los pies en (x, y). Devuelve los huesos ya en la pantalla.
- de(persona, espejo): la misma marioneta si ya se armó una.
"""
from __future__ import annotations

import math
import threading
from collections import OrderedDict
from typing import Optional

import pygame

from alpha_football.ui import esqueleto as E
from alpha_football.ui import muneco as Y
from alpha_football.ui import personajes as PJ
from alpha_football.ui.muneco import PAPEL

FINO = 2                        # se pinta al doble y se reduce: bordes suaves
PASO_TORSO, PASO_BOCA, PASO_PIE = 8, .25, .25
FILO = 4                        # el borde de papel que lo despega del fondo
MAX_GUARDADAS = 26


def _a(v: float, paso: float) -> float:
    return round(v / paso) * paso


class _Basta(Exception):
    """Ya se pintó la pieza que tocaba (ver Marioneta.adelantar)."""


class Marioneta:
    def __init__(self, p: Y.Persona, espejo: bool = False):
        self.espejo, self.talla = espejo, E.TALLAS.get(p.rasgos.get('talla'), 1.0)
        if espejo and p.dorsal is not None:               # el dibujo entero se voltea al final: el número va al revés
            p = Y.Persona(p.rasgos, p.ropa, pygame.transform.flip(p.dorsal, True, False), p.clave, paleta=p.paleta)
        self.p, self.g = p, E.CUERPOS.get(p.rasgos.get('cuerpo'), (1, 1))[0]
        self._piezas: dict = {}
        self._foto: Optional[tuple] = None                    # (turno, la figura con su filo, dónde va respecto a los pies)
        self._tela: Optional[pygame.Surface] = None
        self._llave = threading.RLock()
        self._cupo: Optional[int] = None                  # cuántas piezas nuevas se pueden pintar ahora (None: las que sean)

    # ════════════════════════════════════════════════════════ piezas
    def _pieza(self, clave: tuple, medida: tuple, pintar) -> tuple:
        """(imagen, a cuánto queda su centro de la articulación). `medida`: (x0, y0, x1, y1) alrededor de ella."""
        r = self._piezas.get(clave)
        if r is None:
            if self._cupo is not None:
                if self._cupo <= 0:
                    raise _Basta
                self._cupo -= 1
            x0, y0, x1, y1 = medida
            c = Y.Tinta(((x1 - x0) * FINO, (y1 - y0) * FINO), (FINO, 0, 0, FINO, -x0 * FINO, -y0 * FINO))
            with PJ.con_paleta(self.p.paleta):
                pintar(c)
            caja = c.s.get_bounding_rect().inflate(FINO * 4, FINO * 4).clip(c.s.get_rect())
            if caja.w < 2 or caja.h < 2:
                r = (None, (0, 0))
            else:
                s = pygame.transform.smoothscale(c.s.subsurface(caja), (max(1, round(caja.w / FINO)), max(1, round(caja.h / FINO))))
                r = (s, (x0 + caja.centerx / FINO, y0 + caja.centery / FINO))
            self._piezas[clave] = r
        return r

    def _brazo(self, i: int, cual: str, tipo: str = '', vuelta: int = 1) -> tuple:
        def pintar(c):
            o, e = (0, 0) if cual != 'bajo' else (0, -E.BRAZO), (0, E.BRAZO) if cual != 'bajo' else (0, 0)
            m = (e[0], e[1] + E.ANTEBRAZO)
            h = {f'hombro{i}': o, f'codo{i}': e, f'mano{i}': m, f'giro{i}': 90, 'punto': lambda u, ancho=0: (0, -20)}
            Y._brazo(c, self.p, h, i, tipo or 'suelta', self.g, cual, vuelta)
        return self._pieza(('brazo', i, cual, tipo, vuelta), (-90, -60, 90, 230), pintar)

    def _pierna(self, i: int, cual: str, mira: float) -> tuple:
        def pintar(c):
            o, r = ((0, 0), (0, E.MUSLO)) if cual == 'alta' else ((0, -E.MUSLO), (0, 0)) if cual == 'baja' else ((0, -9), (0, -5))
            m = (0, 0) if cual == 'pie' else (r[0], r[1] + E.CANILLA)
            Y._pierna(c, self.p, {f'cadera{i}': o, f'rodilla{i}': r, f'pie{i}': m}, {f'd{i}': mira, f't{i}': 0}, i, self.g, cual)
        return self._pieza(('pierna', i, cual, mira), (-130, -70, 130, 240), pintar)

    def _torso(self, pose: dict) -> tuple:
        gi, gp, dobla = (_a(pose['gi'], PASO_TORSO), _a(pose['gp'], PASO_TORSO), _a(pose['to'] - pose['pe'], PASO_TORSO))

        def pintar(c):
            v = {**pose, 'gi': gi, 'gp': gp, 'pe': 0, 'to': dobla}
            Y._torso(c, self.p, E._tronco(v), v, False, False)
        return self._pieza(('torso', gi, gp, dobla), (-200, -270, 200, 90), pintar)

    def _cabeza(self, cual: str, boca: float = 0) -> tuple:
        boca = _a(boca, PASO_BOCA)

        def pintar(c):
            with c.con(0, 0, 0, E.CABEZA / self.talla ** .7):
                Y.cabeza(c, self.p.rasgos, boca) if cual == 'cara' else PJ.pelo_atras(c, self.p.rasgos)
        return self._pieza((cual, boca), (-130, -130, 130, 150), pintar)

    def _cuello(self) -> tuple:
        def pintar(c):
            Y._nudo(c, self.p, {'punto': lambda u, ancho=0: (0, 0), 'cuello': (0, -56), 'cara': (0, -56)})
        return self._pieza(('cuello',), (-60, -100, 60, 40), pintar)

    # ════════════════════════════════════════════════════════ armado
    def _montaje(self, pose: dict, h: dict) -> list:
        """[(pieza, articulación, giro)] de atrás hacia adelante, en el orden de muneco.figura."""
        def brazo(i):
            b, giro = pose[f'b{i}'], h[f'giro{i}']
            r = [(self._brazo(i, 'alto'), h[f'hombro{i}'], b),
                 (self._brazo(i, 'bajo', pose['manos'][i - 1], Y.pulgar(giro, i == 2)), h[f'codo{i}'], 90 - giro)]
            return r if Y._largas(self.p.ropa) else r + [(self._brazo(i, 'manga'), h[f'hombro{i}'], b)]

        def pierna(i):
            d = pose[f'd{i}']
            lado, mira = (1 if d >= 0 else -1), max(PASO_PIE, _a(abs(d), PASO_PIE))
            return [(self._pierna(i, 'pie', lado * mira), h[f'pie{i}'], -pose[f't{i}'] * lado),
                    (self._pierna(i, 'baja', lado), h[f'rodilla{i}'], h[f's{i}']),
                    (self._pierna(i, 'alta', lado), h[f'cadera{i}'], pose[f'm{i}'])]
        a, b = h['punto'](176, 0), h['cuello']
        medio = ((b[0] + h['cara'][0]) / 2, (b[1] + h['cara'][1]) / 2)
        cuerpo = [(self._cabeza('pelo'), h['cara'], -pose['ca']),
                  (self._cuello(), a, math.degrees(math.atan2(-(medio[0] - a[0]), -(medio[1] - a[1])))),
                  (self._torso(pose), (0, 0), -pose['pe']), (self._cabeza('cara', pose['bo']), h['cara'], -pose['ca'])]
        pasos = [brazo(2), pierna(2), [None], pierna(1), cuerpo, brazo(1)]
        if pose['frente']:
            pasos.insert(5, pasos.pop(3))
        if pose['tras']:
            pasos.insert(1, pasos.pop())
        if pose['delante']:
            pasos.insert(len(pasos) - 1, pasos.pop(0))
        return [x for paso in pasos for x in paso]

    def preparar(self, poses) -> None:
        """Pinta ya las piezas que piden esas poses (se puede llamar desde otro hilo)."""
        for pose in poses:
            with self._llave:                                 # de a una: la pantalla no espera a que termine
                self._montaje(pose, E.esqueleto(pose))

    def adelantar(self, pose: dict) -> bool:
        """Pinta a lo sumo una pieza de las que le faltan a esa pose. True si ya están todas: así se prepara sin tirones entre cuadros."""
        with self._llave:
            self._cupo = 1
            try:
                self._montaje(pose, E.esqueleto(pose))
                return True
            except _Basta:
                return False
            finally:
                self._cupo = None

    def huesos(self, pose: dict, x: float, y: float, zoom: float) -> dict:
        """Las articulaciones en la pantalla con los pies en (x, y)."""
        h, k, s = E.esqueleto(pose), zoom * self.talla * Y.ALTO, -1 if self.espejo else 1
        y -= h['piso'] * k
        r = {n: (x + s * q[0] * k, y + q[1] * k) for n, q in h.items() if isinstance(q, tuple) and not isinstance(q[0], tuple)}
        for n in ('suela1', 'suela2'):
            r[n] = tuple((x + s * q[0] * k, y + q[1] * k) for q in h[n])
        r['cadera'] = (x, y)
        return r

    def dibujar(self, screen, pose: dict, x: float, y: float, zoom: float = 1.0, guarda: bool = False, turno: Optional[tuple] = None) -> None:
        """`guarda`: redondea giro y tamaño (medio grado, menos de un 1 %) para reusar las piezas ya giradas: con mucha gente en escena
        cuesta bastante menos. `turno`: mientras sea el mismo, se repite la figura ya armada en su nuevo sitio (los de atrás, un cuadro sí y otro no)."""
        if turno is not None and self._foto is not None and self._foto[0] == turno:
            screen.blit(self._foto[1], (round(x) + self._foto[2], round(y) + self._foto[3]))
            return
        h, k = E.esqueleto(pose), zoom * self.talla * Y.ALTO
        cadera = y - h['piso'] * k
        puntos = [h[n] for n in ('cara', 'mano1', 'mano2', 'codo1', 'codo2', 'rodilla1', 'rodilla2', 'pie1', 'pie2', 'cuello')] + [(0, 0)]
        aire = 118 * k + FILO
        x0, x1 = min(p[0] for p in puntos) * k - aire, max(p[0] for p in puntos) * k + aire
        y0, y1 = min(p[1] for p in puntos) * k - aire, max(p[1] for p in puntos) * k + aire
        w, alto = int(x1 - x0) + 2, int(y1 - y0) + 2
        izq = x - x1 if self.espejo else x + x0
        if not screen.get_rect().colliderect((izq, cadera + y0, w, alto)):
            return
        # en los planos cortos solo se arma lo que se ve (con un margen, para que el filo del corte quede fuera)
        visto = pygame.Rect(round(izq), round(cadera + y0), w, alto).clip(screen.get_rect().inflate(48, 48))
        if visto.w < w or visto.h < alto:
            corre = visto.x - round(izq)
            x0 += (w - corre - visto.w) if self.espejo else corre
            y0 += visto.y - round(cadera + y0)
            izq, w, alto = visto.x, visto.w, visto.h
        if self._tela is None or self._tela.get_width() < w or self._tela.get_height() < alto:
            self._tela = pygame.Surface((max(w, 700), max(alto, 760)), pygame.SRCALPHA)
        s = self._tela.subsurface((0, 0, w, alto))
        s.fill((0, 0, 0, 0))
        with self._llave:
            montaje = self._montaje(pose, h)
        for paso in montaje:
            if paso is None:
                self._pelvis(s, h, k, x0, y0)
                continue
            (img, (ox, oy)), (jx, jy), giro = paso
            if img is None:
                continue
            sn, cs = math.sin(math.radians(giro)), math.cos(math.radians(giro))
            cx, cy = (jx + ox * cs + oy * sn) * k - x0, (jy - ox * sn + oy * cs) * k - y0
            radio = math.hypot(*img.get_size()) * k / 2 + 2
            if cx + radio < 0 or cy + radio < 0 or cx - radio > w or cy - radio > alto:
                continue
            r = _girada(img, giro, k) if guarda else pygame.transform.rotozoom(img, giro, k)
            s.blit(r, r.get_rect(center=(round(cx), round(cy))))
        if self.espejo:
            s = pygame.transform.flip(s, True, False)
        pos = (round(izq), round(cadera + y0))
        borde = pygame.mask.from_surface(s, 100).outline(3)
        donde = screen
        if turno is not None:
            donde = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            self._foto = (turno, donde, pos[0] - round(x), pos[1] - round(y))
            aqui, pos = pos, (0, 0)
        if len(borde) > 2:
            pts = [(px + pos[0], py + pos[1]) for px, py in borde]
            pygame.draw.lines(donde, PAPEL, True, pts, FILO * 2 + 1)
            for q in pts[::2]:
                pygame.draw.circle(donde, PAPEL, q, FILO)
        donde.blit(s, pos)
        if donde is not screen:
            screen.blit(donde, aqui)

    def _pelvis(self, s, h: dict, k: float, x0: float, y0: float) -> None:
        """El pantalón entre las dos piernas (muneco._pelvis, sin curvas: queda tapado)."""
        pt, g, a = h['punto'], self.g, abs(h['cadera2'][0] - h['cadera1'][0]) / 2
        q = [pt(34, -a - 18 * g), pt(34, a + 18 * g), (h['cadera2'][0] + 18 * g, h['cadera2'][1] + 14), pt(-50, 0),
             (h['cadera1'][0] - 18 * g, h['cadera1'][1] + 14)]
        pygame.draw.polygon(s, self.p.ropa['pantalon'], [(px * k - x0, py * k - y0) for px, py in q])


# ════════════════════════════════════════════════════════════ guardadas
_giradas: OrderedDict = OrderedDict()                   # (pieza, giro, tamaño) -> (la pieza, ya girada)
MAX_GIRADAS = 1600


def _girada(img: pygame.Surface, giro: float, k: float) -> pygame.Surface:
    g, paso = round(giro) % 360, round(math.log(k) * 62)
    clave = (id(img), g, paso)
    r = _giradas.get(clave)
    if r is None:                                        # se guarda también la pieza: su id() no se puede repetir mientras esté aquí
        r = _giradas[clave] = (img, pygame.transform.rotozoom(img, g, math.exp(paso / 62)))
        if len(_giradas) > MAX_GIRADAS:
            _giradas.popitem(last=False)
    else:
        _giradas.move_to_end(clave)
    return r[1]


_GUARDADAS: OrderedDict = OrderedDict()
_CANDADO = threading.Lock()


def de(p: Y.Persona, espejo: bool = False) -> Marioneta:
    with _CANDADO:
        clave = (p.clave, espejo)
        if clave not in _GUARDADAS:
            _GUARDADAS[clave] = Marioneta(p, espejo)
            while len(_GUARDADAS) > MAX_GUARDADAS:
                _GUARDADAS.popitem(last=False)
        _GUARDADAS.move_to_end(clave)
        return _GUARDADAS[clave]
