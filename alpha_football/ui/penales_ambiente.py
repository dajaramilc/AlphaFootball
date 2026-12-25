# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL AMBIENTE DE LA TANDA DE PENALES
Lo que rodea al tiro: el estadio de noche con las dos hinchadas, los compañeros abrazados en la mitad de la cancha, la
tensión que se cierra y los sonidos. Las reglas están en tanda.py y los controles en penales_vivo.py.

- peso(t): cuánto pesa el tiro que viene y, si define, qué se juega.
- Ambiente(...): los colores y las láminas de un partido. `alistar` las pinta en el hilo de vinetas.py.
"""
from __future__ import annotations

import array
import io
import logging
import math
import random
import wave
from types import SimpleNamespace as NS
from typing import Optional

import pygame

from alpha_football import sonidos, tanda as T
from alpha_football.ui import fondos, gol_animado as G, manga as M, marioneta, momentos_color as C, momentos_motor as MM, personajes as PJ, vinetas as V
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.gol_animado import _01, _frena, _mix, _suave
from alpha_football.ui.muneco import ruido

logger = logging.getLogger(__name__)
ORO, CESPED, CESPED2, NOCHE = (255, 200, 60), (96, 168, 98), (84, 152, 88), (16, 18, 52)
NIVELES = 8                                                 # escalones de la viñeta oscura


# ════════════════════════════════════════════════════════════ cuánto pesa el tiro
def _definiria(t: dict, res: str) -> bool:
    return T.terminada({**t, 'tiros': t['tiros'] + [{'mio': T.turno_mio(t), 'res': res}]})


def peso(t: dict) -> tuple:
    """(0 a 1, aviso, si lo que define es a favor tuyo). El aviso va vacío cuando la tanda sigue pase lo que pase."""
    if T.terminada(t):
        return 0.0, '', None
    mio = T.turno_mio(t)
    if _definiria(t, 'gol'):
        return 1.0, "¡Si lo mete, ganas la tanda!" if mio else "¡Si lo mete, se acabó!", mio
    if _definiria(t, 'fuera'):
        return 1.0, "¡Si lo falla, se acabó!" if mio else "¡Si lo atajas, ganas la tanda!", not mio
    ronda = T.ronda(t)
    return (.75 if ronda > T.RONDAS else .15 + .1 * ronda), '', None


# ════════════════════════════════════════════════════════════ sonidos
HZ = 22050


def _onda(dura: float, f) -> pygame.mixer.Sound:
    datos = array.array('h', (int(32000 * max(-1, min(1, f(i / HZ)))) for i in range(int(HZ * dura))))
    caja = io.BytesIO()
    with wave.open(caja, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ)
        w.writeframes(datos.tobytes())
    return pygame.mixer.Sound(file=io.BytesIO(caja.getvalue()))


def _murmullo():
    """La tribuna de lejos: ruido grave que sube y baja, sin un corte al empezar ni al acabar."""
    az, v = random.Random(7), [0.0, 0.0]

    def f(t):
        v[0] += .09 * (az.uniform(-1, 1) - v[0])
        v[1] += .05 * (v[0] - v[1])
        return (v[0] - v[1]) * 1.5 * (.7 + .3 * math.sin(t * 5.1)) * min(1, t * 2, (3 - t) * 2)
    return f


def _hacer_sonidos() -> None:
    """Los que no traía el juego se arman aquí con ondas, como los de herramientas/generar_sonidos.py; suenan con `sonidos.tocar`."""
    if not pygame.mixer.get_init() or 'penal_palo' in sonidos._sonidos:
        return
    seno = lambda hz, t: math.sin(math.tau * hz * t)  # noqa: E731
    receta = {
        'penal_latido': (.34, lambda t: .9 * seno(52, t) * math.exp(-t * 16) + (.6 * seno(46, t - .16) * math.exp(-(t - .16) * 18) if t > .16 else 0)),
        'penal_silbato': (.55, lambda t: .3 * math.sin(math.tau * 2350 * t + 5 * seno(34, t)) * min(1, t * 60, (.55 - t) * 14)),
        'penal_golpe': (.16, lambda t: .9 * math.sin(math.tau * (70 * t + 4.4 * (1 - math.exp(-t * 34)))) * math.exp(-t * 24)),
        'penal_murmullo': (3.0, _murmullo()),
        'penal_palo': (.9, lambda t: .3 * (seno(612, t) + .6 * seno(1490, t) + .4 * seno(2710, t)) * math.exp(-t * 6)),
    }
    for nombre, (dura, f) in receta.items():
        sonidos._sonidos[nombre] = _onda(dura, f)


def suena(d: dict, clave: str, nombre: str, fuerza: float = 1.0) -> None:
    """Una sola vez por turno: `clave` dice cuál."""
    if nombre in sonidos._sonidos and clave not in d['oidos']:
        d['oidos'].add(clave)
        sonidos.tocar(nombre, fuerza)


# ════════════════════════════════════════════════════════════ los compañeros
ABRAZO = {**POSES['brazos'], 'b1': -86, 'c1': -4, 'b2': 86, 'c2': 4, 'ca': 2, 'bo': 0}
NO_MIRA = {**POSES['lamento'], 'ca': 30, 'bo': 0}
HUNDIDO = {**POSES['rodillas'], 'ca': 26, 'to': 14, 'b1': -20, 'c1': 10, 'b2': 20, 'c2': -10}
ANIMOS = {                                                  # ánimo -> las poses que se turnan
    'espera': (ABRAZO, {**ABRAZO, 'to': 4, 'ca': 8}),
    'tenso': ({**ABRAZO, 'to': 9, 'ca': 16}, {**ABRAZO, 'to': 11, 'ca': 20}),
    'no_mira': (NO_MIRA, {**NO_MIRA, 'to': 10}),
    'salta': (G.AGACHADO, POSES['festejo'], POSES['salto'], G.ALZA_PUNO),
    'cae': (HUNDIDO, {**HUNDIDO, 'ca': 38, 'to': 20}),
}
Z_FILA, FILA = .195, 5


def _lamina(titere, pose: dict, z: float) -> tuple:
    """Alguien ya armado en una pose: (imagen, dónde le quedan los pies)."""
    s = pygame.Surface((round(760 * z), round(900 * z)), pygame.SRCALPHA)
    pies = (s.get_width() // 2, round(800 * z))
    titere.dibujar(s, {**pose, 'altura': 0}, *pies, z)
    r = s.get_bounding_rect()
    return s.subsurface(r).copy(), (pies[0] - r.x, pies[1] - r.y)


def _vivo(ficha: dict) -> tuple:
    """El color que mejor se ve de noche de los dos del club."""
    uno, dos = tuple(ficha['principal'])[:3], tuple(ficha['secundario'])[:3]
    gracia = lambda c: max(c) - min(c) + (60 if max(c) > 90 else 0)  # noqa: E731
    r = max((uno, dos), key=gracia)
    return tuple(max(40, v) for v in r) if max(r) > 90 else (150, 150, 170)


class Ambiente:
    """Todo lo que rodea al tiro en este partido. `mio`: tu lado ('l' o 'v'); tú siempre a la izquierda, como en el marcador."""

    def __init__(self, t: dict, reparto, mio: str):
        self.t, self.reparto, self.mio, self.su = t, reparto, mio, 'v' if mio == 'l' else 'l'
        self.talla = reparto.talla
        self.fichas = {True: reparto.fichas[self.mio], False: reparto.fichas[self.su]}
        self.color = {q: _vivo(f) for q, f in self.fichas.items()}
        if sum(abs(a - b) for a, b in zip(self.color[True], self.color[False])) < 90:        # dos rojos: el rival, más claro
            self.color[False] = tuple(round(v + (255 - v) * .6) for v in self.color[False])
        self.ropa = {q: (tuple(f['principal'])[:3], tuple(f['secundario'])[:3]) for q, f in self.fichas.items()}
        self.filas: dict = {}                               # (equipo, id del jugador, ánimo, paso) -> lámina
        self.gente = {q: [j for j in t['mios' if q else 'suyos'] if j is not None][:FILA + 1] for q in (True, False)}
        self.lista = False
        self.ficha = NS(ficha={'principal': self.color[True], 'secundario': self.color[False]}, p=None, dt=None, talla=self.talla)

    def persona(self, j, mio: bool, portero: Optional[bool] = None):
        return C.persona(self.reparto.de(j, self.mio if mio else self.su, portero))

    # ---- lo pesado
    def alistar(self) -> None:
        """Lo que se ve en el primer cuadro, ya; los compañeros, de a poco en el hilo."""
        self.estadio((846, 660), 'arco')
        self.estadio((1000, 420), 'pateador')
        self.estadio((1240, 164), 'fila')
        for mio in (True, False):
            for brazos in (True, False):
                self._hinchas(mio, brazos)
        V.encargar(('compañeros', id(self)), self._pintar_filas)

    def _pintar_filas(self) -> None:
        try:
            _hacer_sonidos()
            for k in range(FILA + 1):
                for mio in (True, False):
                    if k >= len(self.gente[mio]):
                        continue
                    j = self.gente[mio][k]
                    p = self.persona(j, mio)
                    propio = marioneta.Marioneta(p)                     # las mismas piezas, en su propia mesa: la pantalla no espera
                    propio._piezas = marioneta.de(p)._piezas
                    for animo, poses in ANIMOS.items():
                        for i, pose in enumerate(poses):
                            self.filas[(mio, id(j), animo, i)] = _lamina(propio, pose, Z_FILA)
            self.lista = True
        except Exception as e:
            logger.error(f"penales: no se pudieron pintar los compañeros: {e}", exc_info=True)

    def estadio(self, tam: tuple, para: str) -> pygame.Surface:
        """La tribuna y la cancha, a la medida de cada viñeta."""
        colores = (self.color[True], self.color[False])

        def crear():
            img = C.fondo(fondos.de_talla('tribuna_noche', self.talla), 'noche', colores)
            s = pygame.Surface(tam)
            w, h = tam
            # (ancho al que se amplía, qué altura de la imagen queda en qué altura de la viñeta)
            ancho, pasto = {'arco': (1120, 600), 'pateador': (1000, 268), 'fila': (1240, 40)}[para]
            k = ancho / C.ANCHO
            grande = pygame.transform.smoothscale(img, (ancho, round(C.ALTO * k)))
            s.fill(CESPED)
            s.blit(grande, (-(ancho - w) // 2, pasto - round(.625 * C.ALTO * k)))
            _cesped(s, pasto, h, para)
            return s.convert()
        return M.capa(('estadio penales', tam, para, self.talla, colores), crear)

    def panorama(self) -> pygame.Surface:
        """El mismo estadio, ancho: lo recorre la cámara en la página del gol que define (el piso, donde lo pone gol_animado)."""
        colores, w, h, piso, ancho = (self.color[True], self.color[False]), 2300, 720, 474, 1230

        def crear():
            img = C.fondo(fondos.de_talla('tribuna_noche', self.talla), 'noche', colores)
            medio = pygame.transform.smoothscale(img, (ancho, round(ancho * C.ALTO / C.ANCHO)))
            s = pygame.Surface((w, h))
            y = piso - round(.625 * medio.get_height())
            s.blit(medio, (w // 2 - ancho, y))
            s.blit(pygame.transform.flip(medio, True, False), (w // 2, y))
            _cesped(s, piso, h, 'panorama')
            return s.convert()
        return M.capa(('panorama penales', self.talla, colores), crear)

    def _hinchas(self, mio: bool, brazos: bool) -> pygame.Surface:
        """Una fila de una hinchada, de cara, detrás de las vallas."""
        uno, dos = self.color[mio], self.ropa[mio][1]

        def crear():
            from alpha_football.ui import figuras_tinta as F
            n, paso, e = 11, 40, .62
            c = F.Lienzo((n * paso + 30, 130), (1, 0, 0, 1, 0, 0))
            with PJ.con_paleta({**dict(zip(PJ.PIELES, C.PIEL)), 30: (44, 34, 34), 90: (120, 74, 44), 210: (232, 190, 96), 24: (30, 26, 34)}):
                for i in range(n):
                    F.hincha(c, 34 + i * paso, 84 + ruido(i + 4) * 8, e, uno if i % 4 else (244, 244, 250), dos, i * 5 + 31 * mio + 3, brazos, False)
            c.s.fill((206, 208, 232), special_flags=pygame.BLEND_RGB_MULT)                  # la misma luz de la noche
            return c.s.convert_alpha()
        return M.capa(('hinchada penales', uno, dos, brazos, mio), crear)

    # ---- detrás del arco
    def tribuna(self, s, ms: float, piso: int, contento: Optional[bool], desde: float, tension: float) -> None:
        """Las dos hinchadas. `contento`: la que celebra (True la tuya) desde hace `desde` ms; None: todavía nada."""
        w = s.get_width()
        s.set_clip((0, 0, w, piso))
        for mio in (True, False):
            fiesta = contento is mio
            for f in (1, 0):
                img = self._hinchas(mio, fiesta or (contento is None and tension < .6 and f == 1))
                ritmo, alto = (150, 34) if fiesta else (420, 9 * (1 - tension))
                entra = _01(desde / 200) if contento is not None else 1
                dy = abs(math.sin(ms / ritmo + f * 1.4 + mio)) * alto * entra
                if contento is (not mio):                                       # a los otros se les caen los hombros
                    dy = -14 * _frena(desde / 500)
                x = f * 18 - 24 if mio else w - img.get_width() + 24 - f * 18
                s.blit(img, (x, round(piso - 118 - f * 40 - dy)))
        s.set_clip(None)

    def vallas(self, s, piso: int) -> None:
        """La publicidad: tapa los pies de la hinchada."""
        def crear():
            v = pygame.Surface((s.get_width(), 42))
            v.fill(M.TINTA)
            textos = ("Ferretería El Travesaño", "Nervios Díaz, abogados", "Tila La Tanda")
            v.fill(self.color[True], (0, 4, 122, 34))
            v.fill(self.color[False], (v.get_width() - 122, 4, 122, 34))
            n = (v.get_width() - 250) / 3                               # entre los palos: ninguno tapa las letras
            for i, t in enumerate(textos):
                q = pygame.Rect(round(125 + i * n) + 3, 4, round(n) - 6, 34)
                fondo = (self.color[True], (240, 240, 246), self.color[False])[i]
                pygame.draw.rect(v, fondo, q)
                M.texto(v, t, (q.centerx, q.centery + 1), 24, 'titulo', M.TINTA if sum(fondo) > 380 else M.PAPEL, 'center', q.w - 16, 16)
            v.fill((214, 216, 238), special_flags=pygame.BLEND_RGB_MULT)
            return v.convert()
        s.blit(M.capa(('vallas penales', s.get_width(), self.color[True], self.color[False]), crear), (0, piso - 42))

    def toma(self, s, ms: float) -> MM.Toma:
        """La cámara de los grandes momentos, en las medidas de `s`: sus luces y partículas sirven aquí tal cual."""
        c = MM.Toma(s, self.ficha, ms)
        c.cx, c.cy, c.z = MM.W / 2, MM.H / 2, 1.0
        return c

    def bengalas(self, c, w: int, y: int, contento: Optional[bool] = None) -> None:
        for mio, x in ((True, 70), (False, w - 130)):
            n = 11 if contento is mio else 8
            c.humo(x, y, self.color[mio], -5000, n, 330, 92)
            pulso = .55 + .2 * math.sin(c.t / 70 + 2 * mio) + (.25 if contento is mio else 0)
            c.luz(x, y - 10, 150, self.color[mio], pulso, mundo=False)
            c.luz(x, y - 10, 40, (255, 240, 220), pulso, mundo=False)

    def focos(self, c, w: int, y: int = 0) -> None:
        for i, x in enumerate((w * .1, w * .36, w * .64, w * .9)):
            c.luz(x, y, 170, (150, 170, 235), .55 + .06 * math.sin(c.t / 900 + i * 2), mundo=False)

    # ---- la fila de los dos equipos
    def animo(self, mio: bool, x: Optional[dict], ms: float, sello: float, tension: float, i: int) -> str:
        """Cómo está el `i`-ésimo compañero de un equipo en ese instante."""
        if x is None or ms < sello:
            if tension >= .7:
                return 'no_mira' if i == 1 or (i == 3 and tension >= 1) else 'tenso'
            return 'tenso' if x is not None and ms > 500 else 'espera'
        if ms < sello + i % 3 * 70:                                     # no reaccionan todos a la vez
            return 'tenso'
        if ((x['res'] == 'gol') is x['mio']) is mio:
            return 'salta'
        return 'cae' if tension >= .7 or i % 2 else 'no_mira'

    def companeros(self, s, mio: bool, x0: float, piso: int, ms: float, estado, fuera=None, separa: float = 47) -> None:
        """Los cinco, abrazados. `estado(i)`: el ánimo de cada uno; `fuera`: quien está pateando."""
        quienes = [j for j in self.gente[mio] if j is not fuera][:FILA]
        for i, j in enumerate(quienes):
            animo = estado(i)
            ritmo = {'salta': 130, 'cae': 900, 'no_mira': 700}.get(animo, 640)
            n = len(ANIMOS[animo])
            fase = ms / ritmo + (i * .37 if animo == 'salta' else 0)
            hoja = self.filas.get((mio, id(j), animo, int(fase) % n))
            if hoja is None:
                continue
            img, (px, py) = hoja
            sube = abs(math.sin(ms / 165 + i * .8)) * 10 if animo == 'salta' else 1.5 * math.sin(ms / 500)
            x = x0 + i * separa
            pygame.draw.ellipse(s, (44, 88, 58), (round(x - 24), piso - 4, 48, 9))
            s.blit(img, (round(x - px), round(piso - py - sube)))

    # ---- tensión
    def vineta(self, s, r: pygame.Rect, fuerza: float, tono: tuple = (255, 255, 255)) -> None:
        """Las esquinas se oscurecen: `fuerza` de 0 a 1."""
        n = round(_01(fuerza) * NIVELES)
        if n:
            s.blit(M.capa(('viñeta penales', r.size, n, tono), lambda: _cerco(r.size, n / NIVELES, tono)), r, special_flags=pygame.BLEND_RGB_MULT)


def latido(ms: float, tension: float) -> tuple:
    """(golpe de 0 a 1, cuántos van): el corazón se acelera con lo que pesa el tiro."""
    cada = _mix(1150, 560, tension)
    n = int(ms // cada)
    u = (ms % cada) / cada
    return max(math.exp(-u * 9), .7 * math.exp(-(u - .24) * 11) if u > .24 else 0), n


def _cerco(tam: tuple, k: float, tono: tuple) -> pygame.Surface:
    s = pygame.Surface((64, 40))
    for y in range(40):
        for x in range(64):
            d = math.hypot((x - 31.5) / 33, (y - 19.5) / 21)
            v = max(.05, 1 - k * 1.15 * max(0, d - _mix(.85, .42, k)) ** 1.1)
            s.set_at((x, y), [round(c * v) for c in tono])
    return pygame.transform.smoothscale(s, tam).convert()


def _cesped(s, y0: int, h: int, para: str) -> None:
    """Las franjas del corte y las líneas de cal."""
    w = s.get_width()
    if para == 'arco':
        pygame.draw.rect(s, CESPED, (0, y0, w, h - y0))
        pygame.draw.rect(s, CESPED2, (0, y0 + 14, w, 14))
        pygame.draw.rect(s, CESPED2, (0, y0 + 44, w, 60))
        pygame.draw.line(s, (232, 238, 240), (0, G.PISO + 1), (w, G.PISO + 1), 5)
        return
    pygame.draw.rect(s, CESPED, (0, y0, w, h - y0))
    for i in range(-3, w // 130 + 4):
        x, a = i * 130, 65
        pygame.draw.polygon(s, CESPED if i % 2 else CESPED2, [(x + 200, y0), (x + 200 + a, y0), (x + a * 3 - 90, h), (x - 90, h)])
    pygame.draw.rect(s, CESPED2, (0, y0, w, 3))
    if para == 'fila':                                                  # el círculo central, visto casi de lado
        pygame.draw.ellipse(s, (226, 234, 232), (w // 2 - 250, y0 + 18, 500, 104), 4)
        pygame.draw.line(s, (226, 234, 232), (w // 2 + 20, y0), (w // 2 - 40, h), 4)
