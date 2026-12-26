# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — el dron de la ciudad deportiva: dónde está, a dónde vuela y qué se ve desde ahí.

`Vista` guarda la escena (ciudad_dron.py) y la cámara. Arriba y sin animaciones usa la foto fija; volando o girando alrededor de una zona,
la pinta en vivo. `ir` cambia de zona, `estreno` cuenta una inauguración y `en` dice qué instalación hay bajo un punto.
"""
from __future__ import annotations

import logging
import math
import time
from typing import Optional

import pygame

from alpha_football.ui import ciudad_dron as D, ciudad_gente as G, manga as M, vinetas as V
from alpha_football.ui.ciudad_maquetas import LOTES, armar
from alpha_football.ui.ciudad_volumen import Bulto, casco, entre, rebote, suave, tapa

logger = logging.getLogger(__name__)

MS_VUELO = 1000
GIRA = .085                             # radianes por segundo alrededor de la zona
LENTO = 9.5                             # si un cuadro en vivo pasa de estos ms, el giro se repinta uno sí y uno no
AMARILLO = (255, 214, 60)


def _firma(d: dict) -> tuple:
    return (d['uno'], d['dos'], tuple(d['niveles'].items()), tuple(d['ramas'].items()), tuple((o['k'], o['a'], o['hechos'], o['total']) for o in d['obras']),
            tuple(d['adornos']), d['hora'], d['estacion'], d['clima'], d.get('estadio'))


class Vista:
    def __init__(self, datos: dict, zona: Optional[str] = None):
        self.zona, self.escena, self.firma = zona, None, None
        self.arriba = D.general()
        self.cam = self.arriba
        self.vuelo: Optional[tuple] = None                      # (desde qué cámara, cuándo salió)
        self.giro = D.GIRO_ABAJO
        self.fotos: dict = {}
        self.antes: Optional[int] = None
        self.costo, self.salto = 0.0, False
        self.tela = pygame.Surface((D.ANCHO, D.ALTO))
        if pygame.display.get_surface():
            self.tela = self.tela.convert()
        self.poner(datos)

    # ---- la ciudad de hoy
    def poner(self, datos: dict) -> None:
        """Rehace la escena si algo cambió (una obra, una especialidad, la hora…)."""
        firma = _firma(datos)
        if firma == self.firma:
            return
        t = self.escena.t if self.escena else 0.0
        self.firma, self.escena = firma, D.Escena(datos)
        self.escena.t = t
        self.fotos.clear()

    def foto(self, zona: Optional[str]) -> D.Foto:
        f = self.fotos.get(zona)
        if f is None:
            cam = self.arriba if zona is None else self._cerca(zona, D.GIRO_ABAJO)
            f = self.fotos[zona] = D.Foto(self.escena, cam)
        return f

    def adelantar_foto(self, datos: dict) -> None:
        """Abajo, después de un cambio, la foto de arriba se va haciendo en el taller para que subir no dé un tirón."""
        firma, fotos = self.firma, self.fotos
        if None in fotos:
            return
        fotos[None] = None

        def trabajo():
            f = D.Foto(D.Escena(datos), D.general())
            if self.firma == firma:
                f.escena, fotos[None] = self.escena, f
        V.encargar(('ciudad arriba', firma), trabajo, 0)

    def _cerca(self, k: str, giro: float) -> D.Camara:
        return D.cerca(k, self._nivel(k), giro, k in self.escena.obras)

    def _nivel(self, k: str) -> int:
        o = self.escena.obras.get(k)
        return max(1, min(5, o['a'] if o else self.escena.datos['niveles'].get(k, 1)))

    # ---- volar
    def ir(self, zona: Optional[str], ahora: int, quieto: bool = False) -> None:
        if zona == self.zona:
            return
        if quieto:
            self.vuelo = None
        else:
            self.vuelo = (self.cam, ahora)
        self.zona = zona
        if zona:
            self.giro = D.GIRO_ABAJO
            if self.vuelo and self.cam.giro > math.pi:          # que no deshaga la vuelta entera
                c = self.cam
                self.vuelo = (D.Camara(c.x, c.y, c.z, c.giro % (2 * math.pi) - (2 * math.pi if c.giro % (2 * math.pi) > math.pi else 0), c.caida, c.dist, c.foco, c.cx, c.cy), ahora)
        elif self.vuelo:
            c = self.cam
            g = (c.giro + math.pi) % (2 * math.pi) - math.pi
            self.vuelo = (D.Camara(c.x, c.y, c.z, g, c.caida, c.dist, c.foco, c.cx, c.cy), ahora)

    def volando(self) -> bool:
        return self.vuelo is not None

    def quieta(self, quieto: bool) -> bool:
        """¿Se puede usar la foto?"""
        return self.vuelo is None and (quieto or self.zona is None) and not self.escena.estreno

    def paso(self, ahora: int, quieto: bool) -> None:
        dt = 0.0 if quieto or self.antes is None else min(.1, (ahora - self.antes) / 1000)
        self.antes = ahora
        if quieto:
            self.vuelo = None
            self.cam = self.arriba if self.zona is None else self._cerca(self.zona, D.GIRO_ABAJO)
            return
        self.escena.paso(dt)
        meta = self.arriba
        if self.zona:
            self.giro += GIRA * dt
            meta = self._cerca(self.zona, self.giro)
        if self.vuelo:
            f = (ahora - self.vuelo[1]) / MS_VUELO
            if f >= 1:
                self.vuelo = None
            else:
                self.cam = entre(self.vuelo[0], meta, suave(f))
                return
        self.cam = meta

    # ---- pintar
    def dibujar(self, s: pygame.Surface, donde: tuple, ahora: int, quieto: bool) -> None:
        """La ciudad desde donde esté el dron, con el cielo encima."""
        r = pygame.Rect(donde, (D.ANCHO, D.ALTO))
        if self.quieta(quieto):
            self.foto(self.zona).dibujar(s, donde)
        else:
            self.salto = not self.salto and self.costo > LENTO and self.vuelo is None and not self.escena.estreno
            if not self.salto:
                ini = time.perf_counter()
                G.cupo(4)
                self.escena.pintar(self.tela, self.cam, self.vuelo is not None)
                self.costo += ((time.perf_counter() - ini) * 1000 - self.costo) * .1
            s.blit(self.tela, donde)
        alto = min(1.0, max(0.0, (self.cam.dist - 70) / max(1.0, self.arriba.dist - 70)))
        D.cielo(s.subsurface(r), self.escena, self.escena.t, alto)

    def en(self, x: float, y: float) -> Optional[str]:
        """La instalación que hay en ese punto de la vista: primero sus volúmenes (el más cercano), luego su terreno."""
        cam, ojo, mejor = self.cam, self.cam.ojo, None
        for k, g in self.escena.grupos.items():
            for a in g.solidos:
                if cam.hondo((a.x0 + a.x1) / 2, (a.y0 + a.y1) / 2, a.z0) < D.LEJOS_MINIMO or not D.rect_de(cam, a).collidepoint(x, y):
                    continue
                if a.clase == 'caja' and not _dentro(casco(cam.puntos(a.v)), x, y):
                    continue
                d = math.hypot((g.x0 + g.x1) / 2 - ojo[0], (g.y0 + g.y1) / 2 - ojo[1])
                if mejor is None or d < mejor[0]:
                    mejor = (d, k)
                break
        if mejor:
            return mejor[1]
        p = cam.suelo(x, y)
        if p:
            for k, (a, b, w, d) in LOTES.items():
                if abs(p[0] - a) < w / 2 and abs(p[1] - b) < d / 2:
                    return k
        return None

    def ancla(self, k: str) -> tuple:
        """El borde de adelante del terreno, donde va el rótulo en la vista general."""
        x, y, _w, d = LOTES[k]
        return self.arriba.punto(x, y - d / 2 + .4, 0)

    def cima(self, k: str) -> tuple:
        """Un punto por encima del edificio, para el globo de los sucesos."""
        x, y, _w, _d = LOTES[k]
        return self.cam.punto(x, y, D.ALTOS[k][self._nivel(k) - 1] * .8 + 1)

    def marcar(self, s: pygame.Surface, donde: tuple, k: str) -> None:
        """Las cuatro esquinas del terreno elegido, sin pisar los edificios."""
        x, y, w, d = LOTES[k]
        cam, f = self.arriba, self.fotos.get(None)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = x + sx * (w / 2 + .5), y + sy * (d / 2 + .5)
                pts = cam.puntos([(a - sx * 3.2, b, 0), (a, b, 0), (a, b - sy * 3.2, 0)])
                pts = [(p[0] + donde[0], p[1] + donde[1]) for p in pts]
                if f and self._tapado(f, k, sx, sy, a, b):
                    continue
                for color, ancho in ((M.TINTA, 8), (AMARILLO, 4)):
                    pygame.draw.lines(s, color, False, pts, ancho)
                    for p in pts:
                        pygame.draw.circle(s, color, p, ancho / 2)

    def _tapado(self, f, k, sx, sy, a, b) -> bool:
        if not hasattr(f, 'esquinas'):
            f.esquinas = {}
        if (k, sx, sy) not in f.esquinas:
            q = [f.cam.punto(*p, 0) for p in ((a, b), (a - sx * 1.6, b), (a - sx * 3.2, b), (a, b - sy * 1.6), (a, b - sy * 3.2))]
            tapan = 0
            for i, p in enumerate(q):
                m = Bulto(a, b, .2, .2, 0, .1, pygame.Rect(0, 0, 1, 1), None)
                m.n = 1 << 30
                for j in pygame.Rect(int(p[0]), int(p[1]), 1, 1).collidelistall(f.rects):
                    o, r = f.orden[j], f.rects[j]
                    if tapa(m, o, f.cam.ojo) < 0 and f.recorte(j).get_at((min(r.w - 1, int(p[0]) - r.x), min(r.h - 1, int(p[1]) - r.y))).a > 100:
                        tapan += 1
                        break
            f.esquinas[k, sx, sy] = tapan > 0
        return f.esquinas[k, sx, sy]

    def fantasma(self, s: pygame.Surface, donde: tuple, k: str) -> None:
        """El contorno punteado del nivel que sigue."""
        n = self.escena.datos['niveles'].get(k, 1)
        if self.vuelo or n >= 5 or k in self.escena.obras:
            return
        sub = s.subsurface(pygame.Rect(donde, (D.ANCHO, D.ALTO)))
        D.fantasma(sub, self.cam, D.piezas_fantasma(k, n, self.escena.datos['ramas'].get(k, ''), self.escena.pal))

    # ---- la inauguración
    def estrenar(self, k: str, a: int) -> None:
        """Prepara el lote para verlo crecer del nivel anterior al nuevo."""
        esc = self.escena
        ramas = esc.datos['ramas'].get(k, '')
        esc.estreno = {'k': k, 'a': a, 'viejo': armar(k, max(1, a - 1), esc.pal, ramas).s, 'nuevo': armar(k, a, esc.pal, ramas).s, 'solidos': []}
        x, y, w, d = LOTES[k]
        plano, uno, dos = G.Plano((x - w / 2, y - d / 2, x + w / 2, y + d / 2), esc.estreno['nuevo'] + esc.estreno['viejo']), esc.fuerte, esc.claro
        esc.publico = []
        for i in range(26):                                     # los vecinos, en dos filas delante del edificio
            a, b = x + (i % 13 / 12 - .5) * w * .8, y - d / 2 + 1.1 + i // 13 * 1.3 + i % 3 * .25
            if i % 5 != 3 and plano.libre(a, b, .5) and all(math.hypot(a - q[1], b - q[2]) > 1.1 for q in esc.quietos + esc.publico):
                esc.publico.append((G.estilo(400 + i, uno, dos), a, b, 0, math.pi / 2 + (x - a) * .03, 'quieto'))

    def estreno(self, s: pygame.Surface, donde: tuple, k: str, a: int, titulo: str, ms: float, ahora: int, quieto: bool) -> None:
        """La cámara baja, lo viejo se desarma, lo nuevo sube por partes y llueve confeti. Con ms ≥ MS_ESTRENO, el final."""
        r = pygame.Rect(donde, (D.ANCHO, D.ALTO))
        self.ir(k, ahora, quieto)
        fin = ms >= D.MS_CORTE
        if not fin:
            e = self.escena.estreno
            if not e or (e['k'], e['a']) != (k, a):
                self.estrenar(k, a)
                e = self.escena.estreno
            e['solidos'] = D.partes_estreno(e['viejo'], e['nuevo'], ms)
            for i, x in enumerate(e['solidos']):
                x.n = i
        else:
            self.escena.estreno = None
        if ms >= D.MS_ESTRENO:
            self.vuelo = None                                   # saltado: ya está abajo
        self.escena.fiesta = fin
        self.paso(ahora, quieto)
        self.dibujar(s, donde, ahora, quieto)
        sub = s.subsurface(r)
        D.polvareda(sub, self.cam, k, ms)
        if fin:
            uno, dos = self.escena.datos['uno'], self.escena.datos['dos']
            D.confeti(sub, uno, dos, ms)
            f = rebote(min(1.0, (ms - D.MS_CORTE) / 420))
            caja = pygame.Rect(0, 0, 680, 96)
            caja.midtop = (r.centerx, r.y - 104 + round(122 * f))
            antes = s.get_clip()
            s.set_clip(r)
            for m, color in ((0, M.TINTA), (5, AMARILLO)):
                b = caja.inflate(-2 * m, -2 * m)
                M.poligono(s, [(b.x + 14, b.y), (b.right, b.y), (b.right - 14, b.bottom), (b.x, b.bottom)], color)
            M.texto(s, "¡Inaugurado!", (caja.centerx, caja.y + 33), 42, 'titulo', M.TINTA, 'center')
            M.texto(s, titulo, (caja.centerx, caja.y + 72), 20, 'negrita', M.TINTA, 'center', caja.w - 60, 15)
            s.set_clip(antes)

    def terminar_estreno(self) -> None:
        self.escena.estreno, self.escena.fiesta, self.escena.publico = None, False, []


def _dentro(pts: list, x: float, y: float) -> bool:
    dentro, a = False, pts[-1]
    for b in pts:
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            dentro = not dentro
        a = b
    return dentro
