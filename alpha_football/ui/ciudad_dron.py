# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — la ciudad deportiva vista desde el dron.

`Escena` arma el mundo (suelo, lotes, árboles, gente, carros, obras) y lo pinta desde cualquier cámara, de atrás hacia delante.
Con la cámara quieta se usa `Foto`: todo lo que no se mueve se pinta una vez al doble y se reduce; en cada cuadro solo va lo vivo, y
sobre cada persona se vuelve a pegar lo que la tapa. En vuelo o girando se pinta entero (`Escena.pintar`), a pocos trazos por cara.
"""
from __future__ import annotations

import logging
import math
import random
from typing import Optional

import pygame

from alpha_football.ui import ciudad_estadio, ciudad_gente as G, ciudad_maquetas as Q
from alpha_football.ui.ciudad_gente import Bulto, Caminante, Carro, Cebra, Plano, Via, bulto_carro, bulto_persona, estilo, jugador, obrero
from alpha_football.ui.ciudad_maquetas import ALTOS, LOTES, Paleta, armar
from alpha_football.ui.ciudad_volumen import (CERCA, LEJOS_MINIMO, VOLANDO, Camara, Grupo, Solido, TINTA, adorno, caja, cara, casco, contorno, grosor, en_pantalla,
                                              mezcla, ordenar, panel, pared, pintar, planta, rebote, recortar, rect_de, sombra_de, tapa)

logger = logging.getLogger(__name__)

ANCHO, ALTO = 916, 606                  # la vista, sin la franja de avisos
FOCO = 1250.0
CAIDA = 1.0                             # cuánto se inclina la cámara en la vista general
GIRO_ABAJO = .5                         # y desde dónde llega a cada zona
CAIDAS = {'estadio': .74, 'entrenamiento': .7, 'plaza': .62}
MUNDO = (-65.0, -44.5, 64.0, 47.0)
VEREDA = 31.5                           # x de los dos andenes largos
Y_PASEO = .5                            # el paseo entre el estadio y la plaza
CONFETI = ((255, 255, 255), (252, 206, 84))

AL_REVES = ('argentina', 'uruguay', 'brasil')       # el sur: su verano es en enero
TROPICO = ('betplay', 'ecuador')


# ════════════════════════════════════════════════════════════ hora, estación y clima

def hora_de(h: int) -> str:
    return 'amanecer' if 5 <= h < 8 else 'dia' if 8 <= h < 17 else 'atardecer' if 17 <= h < 19 else 'noche'


def estacion_de(fecha, liga: str) -> str:
    if liga in TROPICO:
        return 'primavera' if fecha.month in (4, 5, 10, 11) else 'verano'
    mes = (fecha.month + 5) % 12 + 1 if liga in AL_REVES else fecha.month
    return ('invierno', 'primavera', 'verano', 'otoño')[mes % 12 // 3]


def clima_de(fecha, club: str, estacion: str) -> str:
    """'sol', 'nubes', 'lluvia' o 'nieve': el mismo todo el día."""
    r = random.Random(f"cielo|{club}|{fecha.toordinal()}").random()
    if r < (.10 if estacion == 'verano' else .2):
        return 'nieve' if estacion == 'invierno' else 'lluvia'
    return 'nubes' if r < .4 else 'sol'


# ════════════════════════════════════════════════════════════ encuadres

def encuadrar(pts, x, y, z, giro, caida, r: pygame.Rect, foco: float = FOCO) -> Camara:
    """La cámara más cercana que mete todos los puntos en el recuadro."""
    cam = Camara(x, y, z, giro, caida, 120, foco, r.centerx, r.centery)
    for _ in range(6):
        q = cam.puntos(pts)
        xs, ys = [p[0] for p in q], [p[1] for p in q]
        f = max((max(xs) - min(xs)) / r.w, (max(ys) - min(ys)) / r.h)
        cam = Camara(x, y, z, giro, caida, max(16, cam.dist * f), foco, cam.cx + r.centerx - (min(xs) + max(xs)) / 2,
                     cam.cy + r.centery - (min(ys) + max(ys)) / 2)
    return cam


def general(ancho: int = ANCHO, alto: int = ALTO) -> Camara:
    """Toda la ciudad desde arriba."""
    x0, y0, x1, y1 = MUNDO
    return encuadrar([(a, b, 0) for a in (x0, x1) for b in (y0, y1)], 0, 0, 0, 0.0, CAIDA, pygame.Rect(-6, 4, ancho + 12, alto + 6))


_CERCA: dict = {}


def cerca(k: str, nivel: int, giro: float, obra: bool = False) -> Camara:
    """La zona de una instalación, vista desde cualquier lado a la misma distancia."""
    x, y, w, d = LOTES[k]
    alto = ALTOS[k][max(1, min(5, nivel)) - 1]
    clave = (k, nivel, obra)
    if clave not in _CERCA:
        r = max(w, d) * (.5 if k in CAIDAS else .43) + 1
        pts = [(x + r * math.cos(i * math.pi / 6), y + r * math.sin(i * math.pi / 6), 0) for i in range(12)]
        pts += [(x + r * .55 * math.cos(i * math.pi / 3), y + r * .55 * math.sin(i * math.pi / 3), alto + (7 if obra else 0)) for i in range(6)]
        c = encuadrar(pts, x, y, alto * .3, 0, CAIDAS.get(k, .56), pygame.Rect(26, 52, ANCHO - 52, ALTO - 112))
        _CERCA[clave] = (c.dist, c.cx, c.cy)
    dist, cx, cy = _CERCA[clave]
    return Camara(x, y, alto * .3, giro, CAIDAS.get(k, .56), dist, FOCO, cx, cy)


# ════════════════════════════════════════════════════════════ obras y partes

def _parecido(a, b) -> float:
    """Qué parte de la huella comparten dos sólidos."""
    w, d = min(a.x1, b.x1) - max(a.x0, b.x0), min(a.y1, b.y1) - max(a.y0, b.y0)
    if w <= 0 or d <= 0:
        return 0.0
    total = (a.x1 - a.x0) * (a.y1 - a.y0) + (b.x1 - b.x0) * (b.y1 - b.y0) - w * d
    return w * d / max(1e-6, total)


def pareja(s: Solido, viejos: list) -> Optional[Solido]:
    """El sólido de antes que ocupa el mismo sitio."""
    mejor = max((v for v in viejos if v.clase == s.clase and abs(v.z0 - s.z0) < .7), key=lambda v: _parecido(s, v), default=None)
    return mejor if mejor is not None and _parecido(s, mejor) > .5 else None


def a_medias(s: Solido, e: float, crudo: Optional[tuple] = None) -> Optional[Solido]:
    """El sólido subido hasta una parte `e` de su alto (en obra negra si se da el color)."""
    if e <= .02:
        return None
    if s.clase == 'estadio':
        return s if e >= 1 else ciudad_estadio.a_medias(s, e)
    if s.clase != 'caja':
        if e < .6:
            return None
        return s
    if abs(e - 1) < 1e-3 and crudo is None:
        return s
    z0 = s.z0
    v = [(x, y, z0 + (z - z0) * e) for x, y, z in s.v]
    caras = [cara(v, f[0], crudo, (), f[7]) if crudo else
             (*f[:4], f[1] * v[f[0][0]][0] + f[2] * v[f[0][0]][1] + f[3] * v[f[0][0]][2], f[5],
              [([(x, y, z0 + (z - z0) * e) for x, y, z in a[0]], *a[1:]) for a in f[6]], f[7]) for f in s.caras if len(f[0]) >= 3]
    if not crudo and any(f[3] for f in s.caras):              # la inclinación de los techos cambia al estirarlos
        caras = [f if abs(f[3]) < 1e-6 or f[3] > .999 else (*cara(v, f[0], (0, 0, 0))[:5], f[5], f[6], f[7]) for f in caras]
    n = Solido(v, caras, s.redondo, sombra=s.sombra)
    n.n = s.n
    return n


def en_obra(viejo: list, nuevo: list, f: float, pal: Paleta) -> list:
    """Lo que hay en el lote con la obra a una parte `f`: primero se desmonta, luego sube por piezas desde el suelo."""
    if f < .06:
        return list(viejo)
    f = (f - .06) / .94
    orden = sorted(range(len(nuevo)), key=lambda i: (nuevo[i].z0, i))
    turno, m, salida = {i: j for j, i in enumerate(orden)}, len(nuevo), []
    for i, s in enumerate(nuevo):
        v = pareja(s, viejo)
        e0 = min(1.0, (v.z1 - v.z0) / max(.1, s.z1 - s.z0)) if v is not None else 0.0
        a = turno[i] / m * .72
        e = max(e0, min(1.0, (f - a) / .28 + .06)) if s.clase != 'estadio' else .3 + .7 * f
        if e >= .995:
            pieza = s
        else:
            pieza = a_medias(s, e, pal['crudo'] if i % 2 else pal['crudo2'])
        if pieza is not None:
            salida.append(pieza)
    return salida


def _cruza(a, b, m: float = .02) -> bool:
    return (a.x0 < b.x1 - m and b.x0 < a.x1 - m and a.y0 < b.y1 - m and b.y0 < a.y1 - m and a.z0 < b.z1 - m and b.z0 < a.z1 - m)


def andamios(solidos: list, caja_: tuple, pal: Paleta) -> tuple:
    """([paneles], [(x, y, z) donde se para un obrero]) alrededor del cuerpo más grande."""
    cuerpo = max((s for s in solidos if s.clase == 'caja' and s.z0 < .1), key=lambda s: (s.x1 - s.x0) * (s.y1 - s.y0) * (s.z1 - s.z0), default=None)
    if cuerpo is None:
        return [], []
    alto = max(3.4, max(s.z1 for s in solidos if _parecido(s, cuerpo) > .3) + 1.2)
    c, madera, m, salida, sitios = pal['andamio'], pal['madera'], .8, [], []
    x0, y0, x1, y1 = cuerpo.x0 - m, cuerpo.y0 - m, cuerpo.x1 + m, cuerpo.y1 + m
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0 + .4), (x1, y1)), ((x0, y0 + .4), (x0, y1)), ((x0 + .4, y1), (x1 - .4, y1))):
        largo = math.dist(a, b)
        n, pisos = max(2, round(largo / 2.6)), max(1, int(alto / 2.7))
        rayas = [(i / n, 0, i / n, 1, c, .13) for i in range(n + 1)] + [(0, j * 2.7 / alto, 1, j * 2.7 / alto, madera, .24) for j in range(1, pisos + 1)]
        rayas += [(i / n, 0, (i + 1) / n, min(1, 2.7 / alto), c, .07) for i in range(0, n, 2)]
        p = panel(a, b, 0, alto, rayas)
        if p.x0 < caja_[0] or p.x1 > caja_[2] or p.y0 < caja_[1] or p.y1 > caja_[3] or any(_cruza(p, s) for s in solidos):
            continue
        salida.append(p)
        if a[1] == b[1] and a[1] < cuerpo.y0:
            sitios += [(a[0] + (b[0] - a[0]) * u, a[1] - .5, 2.72 * min(j, pisos)) for u, j in ((.28, 1), (.7, 2))]
        if len(salida) == 2:
            break
    return salida, sitios


def vallas(k: str, pal: Paleta) -> list:
    x, y, w, d = LOTES[k]
    p, c, salida = planta(x, y, w - .3, d - .3), pal['cinta'], []
    for i in range(4):
        a, b = p[i], p[(i + 1) % 4]
        if i % 2:                                               # las esquinas no se montan
            a, b = (a[0], a[1] + (.3 if i == 1 else -.3)), (b[0], b[1] - (.3 if i == 1 else -.3))
        n = max(3, round(math.dist(a, b) / 2.6))
        s = panel(a, b, 0, 1.3, [(j / n, 0, j / n, 1, pal['oscuro'], .12) for j in range(n + 1)] + [(0, .74, 1, .74, c, .42), (0, .25, 1, .25, pal['blanco'], .22)]
                  + [((j + .3) / n, .74, (j + .6) / n, .74, pal['oscuro'], .4) for j in range(n)])
        salida.append(s)
    return salida


# ════════════════════════════════════════════════════════════ la escena

PORTON = {'academia': -6.0, 'residencia': -5.4, 'entrenamiento': 7.6, 'ojeadores': -5.4, 'analisis': -5.6, 'clinica': -6.6, 'gimnasio': -4.6}
ARBOLES = ((-37, 14.8), (-55, 14.8), (-37, -11.2), (-57, -11.2), (-37, 41.4), (-57, 41.4), (37, 23), (57, 23), (37, 3.1), (57, 3.1), (37, -17.8), (57, -17.8),
           (-17, -5), (-21.6, -15), (-16.4, -16.6), (21.6, -15), (16.4, -16.6), (22.2, -5.4), (-19.4, -29), (-21.4, -38), (19.4, -29), (21.4, -38),
           (-62, 4), (62, 13), (62, -7), (-62, 30))
FAROLAS = tuple((s * 30.4, y) for s in (-1, 1) for y in (-37, -20, -7, 9, 24, 38)) + tuple((x, 2.35) for x in (-20, -8, 8, 20))


class Escena:
    """`datos`: uno, dos, niveles, ramas, obras, adornos, hora, estacion, clima."""

    def __init__(self, datos: dict, solo: Optional[str] = None):
        self.datos = datos
        self.pal = p = Paleta(datos['uno'], datos['dos'], datos['hora'], datos['estacion'], datos['clima'])
        p.estadio = datos.get('estadio')
        self.fuerte, self.claro = p.crudos['fuerte'], p.crudos['claro']
        self.t = 0.0
        self.suelo: list = []                                   # (puntos, color, tinta, desde, cx, cy, radio)
        self.sombras: list = []
        self.grupos: dict = {}
        self.vivos: list = []
        self.lotes: dict = {}
        self.obreros: list = []
        self.gruas: list = []
        self.publico: list = []                                 # quienes vienen a una inauguración
        self.fiesta = False
        self.obras = {o['k']: o for o in datos.get('obras', ())}
        self.estreno: Optional[dict] = None                     # {'k', 'viejo', 'nuevo', 'ms'} mientras se inaugura
        self._mascara: dict = {}
        self.equipos = [(jugador(200 + i, self.fuerte, self.claro), jugador(220 + i, (250, 226, 90) if Q.distancia(self.fuerte, (250, 226, 90)) > 200 else (240, 240, 240), (60, 66, 84))) for i in range(6)]
        if solo is None:
            self._calles()
        for k in LOTES if solo is None else (solo,):
            self._lote(k)
        self.sueltos = self._sueltos() if solo is None else []
        for s in self.sueltos:
            self._sombra(s)
        self.gente, self.carros, self.cebras, self.quietos, self.canchas = [], [], [], [], []
        if solo is None:
            try:
                self._poblar()
            except Exception as e:                              # sin gente se ve igual
                logger.error(f"ciudad: no se pudo poblar: {e}", exc_info=True)

    # ---- el suelo
    def _piso(self, x, y, w, d, color, tinta=0.0, desde=0.0) -> None:
        self._poner_suelo([(a, b, 0) for a, b in planta(x, y, w, d)], self.pal[color], tinta, desde)

    def _poner_suelo(self, pts, color, tinta=0.0, desde=0.0) -> None:
        cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        self.suelo.append((pts, color, tinta, desde, cx, cy, max(math.hypot(p[0] - cx, p[1] - cy) for p in pts)))

    def _calles(self) -> None:
        azar = random.Random(4)
        for i in range(-4, 5):                                  # el pasto cortado a franjas
            self._piso(i * 22, 0, 11, 190, 'pasto2')
        for x in (-47, 46):
            self._piso(x, 0, 30.5, 92, 'pasto2')
        for _ in range(46):                                     # matas, flores u hojas caídas
            x, y = azar.uniform(-64, 64), azar.uniform(-46, 50)
            c = {'primavera': azar.choice(('flor', 'amarillo', 'blanco')), 'otoño': 'hoja', 'invierno': 'blanco', 'verano': 'seto'}[self.pal.estacion]
            if any(abs(x - a) < w / 2 + 1 and abs(y - b) < d / 2 + 1 for a, b, w, d in LOTES.values()):
                continue
            r = azar.uniform(1, 2.6) if self.pal.estacion == 'invierno' else azar.uniform(.25, .5)
            for dx, dy in ((0, 0), (.9, .3), (.3, -.8)):
                self._poner_suelo([(x + dx + r * math.cos(a), y + dy + r * .8 * math.sin(a), 0) for a in (0, 1.05, 2.1, 3.14, 4.2, 5.25)], self.pal[c], 0, 6)
        for s in (-1, 1):
            self._piso(s * 31.3, 0, 2.8, 190, 'anden', .7)
        self._piso(0, Y_PASEO, 50, 2.6, 'anden', .7)
        self._piso(0, -18.6, 26, 1.8, 'anden', .7)
        self._piso(0, -26, 30, 2.4, 'anden', .7)
        self._piso(0, 43, 220, 5, 'asfalto', 1)
        for s in (-1, 1):
            self._piso(s * 27.5, 0, 5, 190, 'asfalto', 1)
        self._piso(0, -22, 60, 5, 'asfalto', 1)
        for s in (-1, 1):
            self._piso(s * 27.5, 0, 4.7, 190, 'asfalto')
        self._piso(0, 43, 220, 4.7, 'asfalto')
        for x in range(-21, 24, 6):
            self._piso(x, -22, 2.8, .32, 'raya', 0, 3)
        for x in range(-105, 106, 6):
            if abs(abs(x) - 27.5) > 4:
                self._piso(x, 43, 2.8, .32, 'raya', 0, 3)
        for y in range(-91, 92, 6):
            for s in (-1, 1):
                if abs(y - 43) > 4 and abs(y + 22) > 4 and abs(y - Y_PASEO) > 3:
                    self._piso(s * 27.5, y, .32, 2.8, 'raya', 0, 3)
        for i in range(6):                                      # las cebras
            self._piso(-2.25 + i * .9, -22, .5, 4.4, 'raya')
            for s in (-1, 1):
                self._piso(s * 27.5, Y_PASEO - 1.5 + i * .62, 4.4, .36, 'raya')
        for k, dy in PORTON.items():                            # de cada lote al andén
            x, y, w, _d = LOTES[k]
            s = 1 if x > 0 else -1
            borde = abs(x) - w / 2
            self._piso(s * (borde + 32.6) / 2, y + dy, borde - 32.6 + .4, 2.4, 'anden', .5)
        self._piso(0, 2.4, 6, 1.4, 'anden')
        self._piso(0, -1.4, 5, 1.4, 'anden')

    def _sombra(self, s: Solido) -> None:
        for pts in sombras_de(s) if s.sombra else ():
            if len(pts) > 2:
                cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
                self.sombras.append((pts, cx, cy, max(math.hypot(p[0] - cx, p[1] - cy) for p in pts), None))

    # ---- los lotes
    def _lote(self, k: str) -> None:
        d, p = self.datos, self.pal
        n = max(1, min(5, int(d['niveles'].get(k, 1))))
        t = armar(k, n, p, d['ramas'].get(k, ''))
        solidos, o = t.s, self.obras.get(k)
        x, y, w, h = LOTES[k]
        borde = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if o:
            f = max(0.0, min(1.0, o['hechos'] / max(1, o['total'])))
            nuevo = armar(k, o['a'], p, d['ramas'].get(k, ''))
            solidos = en_obra(t.s, nuevo.s, f, p)
            t.vivos = [v for v in t.vivos if v[0] == 'baliza'] if f < .06 else []
            t.puertas = []
            extra, sitios = andamios(solidos, borde, p)
            alto = max([s.z1 for s in solidos] + [4])
            solidos = solidos + extra + vallas(k, p)
            plano = Plano(borde, solidos, .5)
            libres = [(a, b) for a, b in ((x + sx * (w / 2 - m), y + sy * (h / 2 - m)) for m in (1.4, 2.4, 3.6) for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)))
                      if plano.libre(a, b, .5)]
            if libres:
                gx, gy = libres[0]
                H = alto + 5.5
                acero = p['cinta']
                mastil = caja(gx, gy, .7, .7, 0, H, acero, None, {i: tuple(adorno(pared(planta(gx, gy, .7, .7), i, 0, H), ((j % 2, j / 14), (1 - j % 2, (j + 1) / 14)),
                                                                                  None, .6, 4) for j in range(14)) for i in range(4)})
                solidos.append(mastil)
                self.gruas.append((k, gx, gy, H, max(6.0, min(w, h) * .62), math.atan2(y - gy, x - gx), alto))
            azar = random.Random(k)
            for i, (a, b, z) in enumerate(sitios):
                self.obreros.append((obrero(300 + i, self.fuerte, self.claro), a, b, z, math.pi / 2, 'martilla'))
            puestos = 0
            for _ in range(60):
                a, b = azar.uniform(borde[0] + 1, borde[2] - 1), azar.uniform(borde[1] + 1, borde[3] - 1)
                if plano.libre(a, b, .6) and puestos < 3:
                    self.obreros.append((obrero(310 + puestos, self.fuerte, self.claro), a, b, 0, math.atan2(y - b, x - a), ('charla', 'martilla', 'quieto')[puestos]))
                    puestos += 1
        for g in t.suelo:
            self._poner_suelo(*g)
        for s in solidos:
            van = len(self.sombras)
            self._sombra(s)
            self.sombras[van:] = [(*q[:4], k) for q in self.sombras[van:]]
        self.lotes[k] = t
        self.vivos += [(k, *v) for v in t.vivos]
        self.grupos[k] = Grupo(solidos, borde, k)

    def _sueltos(self) -> list:
        p, salida = self.pal, []
        from alpha_football.ui.ciudad_volumen import arbol, dos_aguas, esfera
        azar = random.Random(9)
        for i, (x, y) in enumerate(ARBOLES):
            salida.append(arbol(x, y, .78 + .1 * (i % 3), p['hoja'], p['hoja2'], p['tronco']))
        for x, y in FAROLAS:
            salida.append(caja(x, y, .22, .22, 0, 5.2, p['oscuro'], sombra=False))
            salida.append(esfera(x, y, 5.6, .42, (255, 240, 190) if p.noche else p['blanco'], sombra=False))
        salida.append(caja(33.4, 23, .3, 4, 0, 2.6, p['vidrio']))                      # el paradero
        salida.append(caja(33.2, 23, 1.5, 4.8, 2.6, .3, p['claro'], p.techo('fuerte')))
        # el barrio, alrededor y en colores callados
        muros = [p.tono(c) for c in ((228, 220, 206), (212, 208, 202), (220, 206, 186), (202, 206, 212))]
        techos = [p.tono(mezcla((168, 150, 138), (250, 252, 255), .7 if p.nieve else 0)), p.tono(mezcla((138, 142, 152), (250, 252, 255), .7 if p.nieve else 0))]
        sitios = [(x, 53 + azar.uniform(0, 3)) for x in range(-84, 90, 13) if abs(abs(x) - 27.5) > 8]
        sitios += [(x, 67 + azar.uniform(0, 3)) for x in range(-78, 90, 15) if abs(abs(x) - 27.5) > 8]
        sitios += [(s * (74 + azar.uniform(0, 4)), y) for s in (-1, 1) for y in range(-40, 40, 14)]
        sitios += [(x, -56 - azar.uniform(0, 3)) for x in range(-84, 90, 14) if abs(abs(x) - 27.5) > 8]
        for i, (x, y) in enumerate(sitios):
            w, d, h = azar.uniform(7, 9.4), azar.uniform(6, 8), azar.choice((3.4, 3.6, 6.4))
            pl = planta(x, y, w, d)
            lados = {}
            for j in range(4):
                q = pared(pl, j, 0, h)
                lados[j] = tuple(adorno(q, ((u, .3), (u + .2, .3), (u + .2, .75), (u, .75)), p['luz'] if p.noche and (i + j) % 3 else p['vidrio2'], 0, 5)
                                 for u in (.15, .62))
            muro = muros[i % 4]
            salida.append(caja(x, y, w, d, 0, h, muro, None, lados))
            salida.append(dos_aguas(x, y, w + 1, d + 1, h, 2.4, techos[i % 2], muro))
        for x, y in ((-92, 48), (-70, 60), (-46, 60), (-10, 60), (12, 74), (52, 60), (70, 48), (90, 60), (70, 30), (72, 8), (-70, 20), (-71, -6), (70, -50), (-45, -52), (46, -52),
                     (-8, -50), (10, -51)):
            if all(x < c.x0 - 1.8 or x > c.x1 + 1.8 or y < c.y0 - 1.8 or y > c.y1 + 1.8 for c in salida):
                salida.append(arbol(x, y, 1.05, p['hoja'], p['hoja2'], p['tronco']))
        for cual in self.datos.get('adornos', ()):
            salida += self._adorno(cual)
        for i, s in enumerate(salida):
            s.n = i
        return salida

    def _adorno(self, cual: str) -> list:
        """Lo que dejaron los sucesos: el mural, la huerta y la estatua (el perro anda suelto)."""
        from alpha_football.ui.ciudad_volumen import esfera
        p = self.pal
        if cual == 'mural':
            x, y, h = -18.4, -10, 4.2
            pl = planta(x, y, 6.4, .5)
            q = pared(pl, 0, 0, h)
            ala = lambda s: [(.5 + s * u, w) for u, w in ((.1, .5), (.36, .8), (.32, .56), (.4, .42), (.28, .36), (.12, .3))]
            pinta = (adorno(q, ((.03, .06), (.97, .06), (.97, .94), (.03, .94)), p['agua2'], .5), adorno(q, ala(-1), p['blanco'], .8),
                     adorno(q, ala(1), p['blanco'], .8), adorno(q, ((.38, .06), (.62, .06), (.58, .52), (.42, .52)), p['fuerte'], .8),
                     adorno(q, [(.5 + .075 * math.cos(a * .7), .64 + .12 * math.sin(a * .7)) for a in range(9)], p.tono(G.PIELES[1]), .8),
                     adorno(q, ((.42, .74), (.41, .9), (.46, .83), (.5, .92), (.54, .83), (.59, .9), (.58, .74)), p['oro'], .7))
            return [caja(x, y, 6.4, .5, 0, h, p['piedra'], None, {0: pinta})]
        if cual == 'huerta':
            s = [caja(18.4, -8.2 - i * 2.2, 5.4, 1.3, 0, .5, p['madera'], p['barro']) for i in range(2)]
            for i in range(2):
                s += [esfera(16.6 + j * 1.2, -8.2 - i * 2.2, .5 + .42, .42, p['seto'] if (i + j) % 2 else p['cruz']) for j in range(4)]
            return s + [esfera(13.9 + 4.6, -13.4, .8, .95, p['naranja'])]
        if cual == 'estatua':
            b, x, y = p['oro'], 17.4, -3.6
            return [caja(x, y, 2.6, 1.8, 0, 1.2, p['piedra']), caja(x - .5, y, .3, .8, 1.2, 1.0, b), caja(x + .5, y, .3, .8, 1.2, 1.0, b),
                    caja(x, y, 1.7, .9, 2.2, 1.0, b), caja(x + .7, y, .5, .55, 3.2, 1.0, b), caja(x + .95, y, 1.1, .55, 4.2, .55, b)]
        return []

    # ---- la gente
    def _poblar(self) -> None:
        niv, uno, dos = self.datos['niveles'], self.fuerte, self.claro
        azar = random.Random(21)
        caminos = {}
        for k, t in self.lotes.items():
            if k in self.obras:
                continue
            g = self.grupos[k]
            plano = t.plano = Plano((g.x0, g.y0, g.x1, g.y1), g.solidos)
            x, y, w, d = LOTES[k]
            if k in PORTON:
                s = 1 if x > 0 else -1
                puerta = t.puertas[0] if t.puertas else None
                ini = puerta or self._rincon(plano, k, azar)
                c = plano.camino(ini, (x - s * (w / 2 - .6), y + PORTON[k]))
                if c:
                    if puerta and math.dist(c[0], puerta) < 1.5:
                        c[0] = puerta
                    caminos[k] = (c + [(s * VEREDA, c[-1][1])], puerta is not None)
            elif k == 'tienda':
                puerta = t.puertas[0] if t.puertas else None
                c = plano.camino(puerta or (x, y - 3), (2.2, y + d / 2 - .4))
                if c:
                    if puerta and math.dist(c[0], puerta) < 1.5:
                        c[0] = puerta
                    caminos[k] = (c + [(1.6, -25.8), (.6, -24.9), (.6, -19)], puerta is not None)
        plaza = getattr(self.lotes.get('plaza'), 'plano', None)
        centro = plaza.camino((0, -17.6), (0, -2.6)) if plaza else []
        puerta_estadio = 'estadio' not in self.obras and niv.get('estadio', 1) >= 3

        def al_paseo(k, o) -> list:
            """De la puerta de `k` al cruce del paseo, corrido `o` para que no vayan en fila."""
            if k == 'estadio':
                return [(2.4 + o, 2.75), (o * 2, Y_PASEO + o)]
            c = caminos[k][0]
            if k == 'tienda':
                return [*c[:-1], (.6 + o, -19), *[(a + o, b) for a, b in centro[1:-1]], (o, -2.4), (o, Y_PASEO)]
            s = 1 if c[-1][0] > 0 else -1
            return [*c[:-1], (s * (VEREDA + o * .5), c[-1][1]), (s * (VEREDA + o * .5), Y_PASEO + o), (s * 12, Y_PASEO + o), (o, Y_PASEO + o)]
        lugares = [k for k in caminos if k != 'tienda' or centro] + (['estadio'] if 'estadio' not in self.obras else [])
        puertas = {k: v[1] for k, v in caminos.items()}
        puertas['estadio'] = puerta_estadio
        self.cebras = [Cebra(-27.5, Y_PASEO, 2.5, 1.9), Cebra(27.5, Y_PASEO, 2.5, 1.9), Cebra(0, -22, 2.9, 2.5)]
        cuantos = 16 + 2 * round(sum(niv.values()) / max(1, len(niv)) * 3) if len(lugares) > 1 else 0
        for i in range(cuantos):
            a, b = azar.sample(lugares, 2)
            if i % 3 == 0 and 'estadio' in lugares and a != 'estadio':
                b = 'estadio'
            o = azar.uniform(-.75, .75)
            ida, vuelta = al_paseo(a, o), al_paseo(b, o)
            lado = lambda k: 0 if k in ('estadio', 'tienda') else (1 if LOTES[k][0] > 0 else -1)
            if lado(a) and lado(a) == lado(b):                  # vecinos: no hace falta llegar al paseo
                ruta = ida[:-3] + vuelta[:-3][::-1]
            else:
                ruta = ida[:-1] + vuelta[::-1]
            ruta = [q for j, q in enumerate(ruta) if j == 0 or math.dist(q, ruta[j - 1]) > .05]
            e = estilo(i, uno, dos)
            self.gente.append(Caminante(e, ruta, azar.uniform(1.35, 1.95) * (1.0 if e['k'] > .8 else .95), azar.random(), (puertas[a], puertas[b]), self.cebras))
        # los que no van a ninguna parte
        n = 100
        for k, corros in (('plaza', 3), ('estadio', 2), ('academia', 1), ('tienda', 1), ('entrenamiento', 1), ('residencia', 1), ('gimnasio', 1), ('clinica', 1)):
            t = self.lotes.get(k)
            if t is None or k in self.obras:
                continue
            for _ in range(corros):
                q = self._rincon(t.plano, k, azar, 1.3)
                if q is None:
                    continue
                m, a0 = azar.choice((2, 2, 3)), azar.uniform(0, 6)
                for j in range(m):
                    a = a0 + j * 2 * math.pi / m
                    fijo = {'arriba': uno, 'franja': dos} if k == 'academia' else {}
                    if k == 'academia':
                        fijo['k'] = .7
                    self.quietos.append((estilo(n, uno, dos, **fijo), q[0] + .8 * math.cos(a), q[1] + .8 * math.sin(a), 0, a + math.pi, 'charla' if j == 0 else 'quieto'))
                    n += 1
            for j, (a, b, mira) in enumerate(t.bancas[:2]):
                self.quietos.append((estilo(n, uno, dos, falda=False), a + (.5 if mira < 0 else 0) * (1 if j else -1), b, .66, mira, 'sentado'))
                n += 1
        for i, y in enumerate((21.9, 24.4)):                    # los del paradero
            self.quietos.append((estilo(n + i, uno, dos), 32.4, y, 0, math.pi, 'quieto'))
        colores = ((206, 210, 216), uno, (74, 84, 104), dos, (232, 230, 224))
        fuera, dentro = Via(-28.7, -23.2, 28.7, 44.2, 4), Via(-26.3, -20.8, 26.3, 41.8, 2.2, -1)
        self.carros = [Carro('bus', uno, fuera, 20), Carro('carro', colores[0], fuera, 78), Carro('camioneta', colores[2], fuera, 150),
                       Carro('carro', colores[1], dentro, 30), Carro('carro', colores[4], dentro, 92), Carro('camioneta', colores[3], dentro, 160)]

    def _rincon(self, plano: Plano, k: str, azar, r: float = .8) -> Optional[tuple]:
        """Un punto libre del lote, fuera de la cancha y del paso."""
        x, y, w, d = LOTES[k]
        for _ in range(80):
            a, b = azar.uniform(x - w / 2 + r + .5, x + w / 2 - r - .5), azar.uniform(y - d / 2 + r + .5, y + d / 2 - r - .5)
            if k == 'estadio' and (abs(a) < 15 and abs(b - y) < 9.5 or abs(a) < 3 and b < 6):
                continue
            if k == 'entrenamiento' and b - y < 7:
                continue
            if k in ('plaza', 'tienda') and abs(a) < 3.2:
                continue
            if plano.libre(a, b, r) and all(math.hypot(q[1] - a, q[2] - b) > 2.6 for q in getattr(self, 'quietos', ())):
                return a, b
        return None

    def paso(self, dt: float) -> None:
        """Deja pasar `dt` segundos."""
        dt = max(0.0, min(.1, dt))
        self.t += dt
        for c in self.carros:
            c.paso(dt, self.carros, self.cebras, self.gente)
        for p in self.gente:
            p.paso(dt, self.carros)

    # ---- lo que se mueve
    def bultos(self, cam: Camara, w: int, h: int, volando: bool = False) -> list:
        """Todo lo vivo que cae dentro de la vista."""
        t, pal, tono, luz = self.t, self.pal, self.pal.tono, self.pal.hora + self.pal.clima[:2]
        salida, vista = [], pygame.Rect(-20, -20, w + 40, h + 40)

        def ve(x, y, z=1.0, m=40) -> bool:
            if cam.hondo(x, y, z) < CERCA:
                return False
            a, b = cam.punto(x, y, z)
            return -m < a < w + m and -m < b < h + m
        persona = lambda e, x, y, z, mira, pose, fase, alfa=255, quien=None: salida.append(
            bulto_persona(cam, e, x, y, z, mira, pose, fase, tono, luz, volando, alfa, quien))
        for p in self.gente:
            alfa = p.alfa()
            if alfa and ve(p.x, p.y):
                parado = p.espera or p.pausa > 0
                persona(p.e, p.x, p.y, 0, p.mira, 'quieto' if parado else 'anda', 0 if parado else int(p.andado / (G.PASO * p.e['k']) * G.FASES), alfa, 'gente')
        for i, (e, x, y, z, mira, pose) in enumerate(self.quietos + self.publico):
            if self.fiesta and i >= len(self.quietos) and ve(x, y):         # los que vinieron a la inauguración
                persona(e, x, y, z, mira, 'festeja', int(t * 7 + i * 3), quien='gente')
            elif ve(x, y):
                persona(e, x, y, z, mira, pose, int(t * 1.6 + i) if pose == 'charla' else 0, quien='gente')
        for i, (e, x, y, z, mira, pose) in enumerate(self.obreros):
            if ve(x, y):
                persona(e, x, y, z, mira, pose, int(t * (9 if pose == 'martilla' else 1.6) + i * 3), quien='obrero')
        for c in self.carros:
            if ve(c.x, c.y, 1, 90):
                salida.append(bulto_carro(cam, c, self.claro, pal))
        for i, (k, que, x, y, *resto) in enumerate(self.vivos):
            if self.estreno and self.estreno['k'] == k:
                continue
            if not ve(x, y, resto[0] if que not in ('juego',) else 0, 260 if que == 'juego' else 60):
                continue
            try:
                VIVOS[que](self, cam, salida, persona, i, x, y, *resto)
            except Exception as e:
                logger.error(f"ciudad: no se pudo animar {que}: {e}", exc_info=True)
        for g in self.gruas:
            salida.append(_grua(self, cam, *g))
        if self.gente:
            self._perro(cam, salida, ve)
        return [b for b in salida if b.r.colliderect(vista)]

    def _perro(self, cam, salida, ve) -> None:
        if 'perro' in self.datos.get('adornos', ()) and 'entrenamiento' not in self.obras:
            x0, y0, *_ = LOTES['entrenamiento']
            a = self.t * .5
            x, y, mira = x0 + 9.5 * math.cos(a), y0 - 2.5 + 5 * math.sin(a), math.atan2(5 * math.cos(a), -9.5 * math.sin(a))
        else:
            f = (self.t * 4.2) % 190 - 95 if self.t else -14
            x, y, mira = -33.0, f, math.pi / 2
            if abs(y) > 46:
                return
        if ve(x, y):
            salida.append(_bulto_perro(cam, x, y, mira, self.t, self.pal))

    # ---- pintar
    def _se_ve(self, cam: Camara, x, y, r, w, h) -> bool:
        d = cam.hondo(x, y, 0)
        if d + r < CERCA:
            return False
        a, b = cam.punto(x, y, 0)
        m = r * cam.foco / max(CERCA, d - r * .7)
        return a + m > 0 and a - m < w and b + m > 0 and b - m < h if d > r else True

    def pintar_suelo(self, s: pygame.Surface, cam: Camara) -> None:
        w, h = s.get_size()
        s.fill(self.pal['pasto'])
        e0 = cam.foco / cam.dist / cam.aumento
        tope = cam.foco / max(4.0, cam.ojo[2] * .8)            # más grande que esto, una raya del suelo ya no está en la vista
        poli, linea = pygame.draw.polygon, pygame.draw.aaline
        for pts, color, tinta, desde, x, y, r in self.suelo:
            if e0 < desde or not self._se_ve(cam, x, y, r, w, h):
                continue
            if cam.hondo(x, y) < r + CERCA:
                pts = recortar(cam, pts)
                if len(pts) < 2:
                    continue
            q = cam.puntos(pts)
            if len(q) == 2:
                linea(s, color, q[0], q[1], max(1, round(tinta * min(tope, cam.escala(x, y)))))
                continue
            if r > 6:
                q = en_pantalla(q, w, h)
                if not q:
                    continue
            poli(s, color, q)
            if tinta:
                contorno(s, q, TINTA, grosor(cam, cam.escala(x, y)) * tinta)
        self._pintar_sombras(s, cam, w, h)
        if self.pal.noche:
            if any(v[1] == 'foco' for v in self.vivos):         # la cancha, bajo las torres
                x, y = LOTES['estadio'][:2]
                if self._se_ve(cam, x, y, 18, w, h) and cam.hondo(x, y) > 30:
                    a, b = cam.punto(x, y, 0)
                    m = _brillo(round(21 * cam.escala(x, y)), (84, 92, 70), .74)
                    s.blit(m, (a - m.get_width() / 2, b - m.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)
            for x, y in FAROLAS if self.sueltos else ():
                if self._se_ve(cam, x, y, 3, w, h):
                    a, b = cam.punto(x, y, 0)
                    px = cam.escala(x, y)
                    m = _brillo(max(2, round(4.4 * px)), (96, 82, 44), .74)
                    s.blit(m, (a - m.get_width() / 2, b - m.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)

    def _pintar_sombras(self, s, cam, w, h) -> None:
        m = self._mascara.get((w, h))
        if m is None:
            m = pygame.Surface((w, h), pygame.SRCALPHA)
            if pygame.display.get_surface():
                m = m.convert_alpha()
            if self.solo_mascara:
                self._mascara[w, h] = m
        else:
            m.fill((0, 0, 0, 0))
        nublado = self.pal.clima in ('lluvia', 'nieve', 'nubes')
        color = (10, 20, 46, 74 if self.pal.noche else 52 if nublado else 80)
        saltar = self.estreno['k'] if self.estreno else ''
        for pts, x, y, r, k in self.sombras:
            if k != saltar and self._se_ve(cam, x, y, r, w, h) and cam.hondo(x, y) > r + CERCA:
                q = cam.puntos(pts)
                if r > 5:
                    q = en_pantalla(q, w, h)
                if q:
                    pygame.draw.polygon(m, color, q)
        if self.estreno:
            for x in self._solidos_estreno():
                for pts in sombras_de(x):
                    if len(pts) > 2:
                        pygame.draw.polygon(m, color, cam.puntos(pts))
        s.blit(m, (0, 0))

    solo_mascara = True                                         # la máscara de sombras se reutiliza entre cuadros

    def _nodos(self, cam, w, h) -> tuple:
        """Los lotes y las cosas sueltas que caen en la vista, con su rectángulo."""
        nodos, rects = [], []
        for g in self.grupos.values():
            x, y, r = (g.x0 + g.x1) / 2, (g.y0 + g.y1) / 2, math.hypot(g.x1 - g.x0, g.y1 - g.y0) / 2 + 4
            if not self._se_ve(cam, x, y, r, w, h) or cam.hondo(x, y) < CERCA + 6:
                continue
            q = cam.puntos([(a, b, z) for a in (g.x0, g.x1) for b in (g.y0, g.y1) for z in (0, g.z1 + 1)])
            a, b = min(p[0] for p in q), min(p[1] for p in q)
            r = pygame.Rect(int(a), int(b), int(max(p[0] for p in q) - a) + 2, int(max(p[1] for p in q) - b) + 2)
            if r.right > 0 and r.x < w and r.bottom > 0 and r.y < h:
                nodos.append(g)
                rects.append(r)
        for x in self.sueltos:
            a, b = (x.x0 + x.x1) / 2, (x.y0 + x.y1) / 2
            if cam.hondo(a, b) > LEJOS_MINIMO and self._se_ve(cam, a, b, 9, w, h):
                r = rect_de(cam, x)
                if r.right > 0 and r.x < w and r.bottom > 0 and r.y < h:
                    nodos.append(x)
                    rects.append(r)
        return nodos, rects

    def pintar(self, s: pygame.Surface, cam: Camara, volando: bool = False) -> None:
        """Todo, en vivo, de atrás hacia delante."""
        VOLANDO['si'], VOLANDO['t'] = volando, self.t
        w, h = s.get_size()
        self.pintar_suelo(s, cam)
        nodos, rects = self._nodos(cam, w, h)
        dentro: dict = {}
        for b in self.bultos(cam, w, h, volando):
            for k, g in self.grupos.items():
                if b.x1 > g.x0 and b.x0 < g.x1 and b.y1 > g.y0 and b.y0 < g.y1:
                    dentro.setdefault(k, []).append(b)
                    break
            else:
                nodos.append(b)
                rects.append(b.r)
        for i, x in enumerate(nodos):
            x.n = i
        for x in ordenar(nodos, cam.ojo, rects):
            if isinstance(x, Grupo):
                self._pintar_lote(s, cam, x, dentro.get(x.clave, ()))
            elif isinstance(x, Solido):
                pintar(s, cam, x)
            else:
                x.pintar(s)
        self.encima(s, cam)

    def _solidos_estreno(self) -> list:
        return self.estreno['solidos']

    def _pintar_lote(self, s, cam, g: Grupo, vivos) -> None:
        if self.estreno and self.estreno['k'] == g.clave:
            orden = ordenar(self._solidos_estreno(), cam.ojo)
        else:
            orden = g.orden(cam.ojo)
        if not vivos:
            for x in orden:
                pintar(s, cam, x)
            return
        sitio, otra_vez = colocar(orden, [rect_de(cam, x) for x in orden], vivos, cam.ojo)
        for i in range(len(orden) + 1):
            for b in sitio.get(i, ()):
                b.pintar(s)
                for x in otra_vez.get(id(b), ()):
                    clip = s.get_clip()
                    s.set_clip(clip.clip(b.r))
                    pintar(s, cam, x)
                    s.set_clip(clip)
            if i < len(orden):
                pintar(s, cam, orden[i])

    def encima(self, s, cam) -> None:
        """Lo que flota sobre todo: el resplandor de las luces, de noche."""
        if not self.pal.noche:
            return
        w, h = s.get_size()
        luces = [(x, y, 5.6, 1.5, (120, 104, 60)) for x, y in FAROLAS] if self.sueltos else []
        luces += [(x, y, z, 4.6, (120, 116, 96)) for _k, que, x, y, z, *_ in self.vivos if que == 'foco']
        for x, y, z, r, color in luces:
            if cam.hondo(x, y, z) > CERCA + 4:
                a, b = cam.punto(x, y, z)
                m = _brillo(max(3, round(r * cam.escala(x, y, z))), color, 1)
                if -m.get_width() < a < w + m.get_width() and -m.get_height() < b < h + m.get_height():
                    s.blit(m, (a - m.get_width() / 2, b - m.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)


def colocar(orden: list, rects: list, vivos, ojo) -> tuple:
    """En qué puesto del orden va cada cosa viva: después de todo lo que tiene detrás. Si algo que la tapa quedó pintado antes, se
    repite encima de ella. Devuelve ({puesto: [bultos]}, {id del bulto: [sólidos a repetir]})."""
    sitio, otra_vez, puestos = {}, {}, []
    ex, ey = ojo[0], ojo[1]
    n = len(orden)
    for b in sorted(vivos, key=lambda b: -((b.x0 + b.x1) / 2 - ex) ** 2 - ((b.y0 + b.y1) / 2 - ey) ** 2):
        b.n = 1 << 30
        pos, frente = 0, []
        for i in b.r.collidelistall(rects):
            t = tapa(b, orden[i], ojo)
            if t > 0:
                pos = i + 1
            elif t < 0:
                frente.append(i)
        for otro, p in puestos:                                 # los de más atrás ya pintados quedan debajo
            if p > pos and otro.r.colliderect(b.r):
                pos = p
        frente = [orden[i] for i in frente if i < pos]
        if frente:
            otra_vez[id(b)] = frente
        sitio.setdefault(min(pos, n), []).append(b)
        puestos.append((b, pos))
    return sitio, otra_vez


# ════════════════════════════════════════════════════════════ la foto: cámara quieta

class Foto:
    """La escena desde una cámara fija: lo quieto se pinta una vez, con los bordes suaves."""

    def __init__(self, escena: Escena, cam: Camara, tam: tuple = (ANCHO, ALTO)):
        self.escena, self.cam, self.tam = escena, cam, tam
        w, h = tam
        s = pygame.Surface((w * 2, h * 2))
        cam2 = cam.agrandada(2)
        propia, escena.solo_mascara = escena.solo_mascara, False   # la del doble de grande no se guarda
        escena.pintar_suelo(s, cam2)
        escena.solo_mascara = propia
        nodos, rects = escena._nodos(cam, w, h)
        for i, x in enumerate(nodos):
            x.n = i
        self.orden = []
        for x in ordenar(nodos, cam.ojo, rects):
            self.orden += x.orden(cam.ojo) if isinstance(x, Grupo) else [x]
        for x in self.orden:
            pintar(s, cam2, x)
        self.base = pygame.transform.smoothscale(s, tam)
        if pygame.display.get_surface():
            self.base = self.base.convert()
        self.rects = [rect_de(cam, x) for x in self.orden]
        self.recortes: dict = {}

    def recorte(self, i: int) -> pygame.Surface:
        """Ese sólido solo, para volverlo a poner encima de alguien."""
        s = self.recortes.get(i)
        if s is None:
            r = self.rects[i]
            grande = pygame.Surface((r.w * 2, r.h * 2), pygame.SRCALPHA)
            pintar(grande, self.cam.agrandada(2, r.x * 2, r.y * 2), self.orden[i])
            s = pygame.transform.smoothscale(grande, r.size)
            self.recortes[i] = s = s.convert_alpha() if pygame.display.get_surface() else s
        return s

    def dibujar(self, s: pygame.Surface, donde: tuple = (0, 0), extra=()) -> None:
        """Pega la foto y, encima, lo vivo; a cada cosa viva se le repone lo que la tapa."""
        s.blit(self.base, donde)
        sub = s.subsurface(pygame.Rect(donde, self.tam))
        ojo = self.cam.ojo
        ex, ey = ojo[0], ojo[1]
        cosas = self.escena.bultos(self.cam, *self.tam) + list(extra)
        for b in sorted(cosas, key=lambda b: -((b.x0 + b.x1) / 2 - ex) ** 2 - ((b.y0 + b.y1) / 2 - ey) ** 2):
            b.n = 1 << 30
            b.pintar(sub)
            for i in b.r.collidelistall(self.rects):
                if tapa(b, self.orden[i], ojo) < 0:
                    r = self.rects[i]
                    z = r.clip(b.r)
                    sub.blit(self.recorte(i), z.topleft, z.move(-r.x, -r.y))
        self.escena.encima(sub, self.cam)


# ════════════════════════════════════════════════════════════ lo que se anima

_BRILLOS: dict = {}


def _brillo(r: int, color: tuple, chato: float) -> pygame.Surface:
    """Un resplandor suave para sumar."""
    r = min(1300, r)
    r = r if r < 12 else r // 4 * 4 if r < 100 else r // 40 * 40
    if (r, color, chato) not in _BRILLOS:
        chico = pygame.Surface((32, 32))
        for i in range(16, 0, -1):
            f = (1 - i / 16) ** 1.6
            pygame.draw.circle(chico, tuple(round(c * f) for c in color), (16, 16), i)
        s = pygame.transform.smoothscale(chico, (2 * r, max(2, round(2 * r * chato))))
        if len(_BRILLOS) > 160:
            _BRILLOS.clear()
        _BRILLOS[r, color, chato] = s.convert() if pygame.display.get_surface() else s
    return _BRILLOS[r, color, chato]


_NUBES: dict = {}


def _puf(r: int, color: tuple, alfa: int) -> pygame.Surface:
    r, alfa = max(1, r), max(0, min(255, alfa // 12 * 12))
    if (r, color, alfa) not in _NUBES:
        s = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
        pygame.draw.aacircle(s, (*color, alfa), (r + 2, r + 2), r)
        if len(_NUBES) > 900:
            _NUBES.clear()
        _NUBES[r, color, alfa] = s
    return _NUBES[r, color, alfa]


def _caja_px(cam, x, y, z, mx, arriba, abajo=0.0) -> pygame.Rect:
    """Un rectángulo en pantalla alrededor de algo de medio ancho `mx`."""
    px = cam.escala(x, y, z)
    a, b = cam.punto(x, y, z)
    return pygame.Rect(int(a - mx * px) - 4, int(b - arriba * px) - 4, int(2 * mx * px) + 8, int((arriba + abajo) * px) + 8)


def _v_bandera(esc, cam, salida, persona, i, x, y, z, w=2.5, h=1.5):
    t, pal = esc.t, esc.pal

    def f(s):
        arriba, abajo = [], []
        for j in range(5):
            u = j / 4
            onda = math.sin(t * 5 + i - u * 4) * .26 * u
            arriba.append((x + .12 + w * u, y + onda, z - .1 + onda * .25))
            abajo.append((x + .12 + w * u, y + onda, z - .1 - h + onda * .25))
        a, b = cam.puntos(arriba), cam.puntos(abajo)
        m = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(a, b)]
        pygame.draw.polygon(s, pal['fuerte'], a + m[::-1])
        pygame.draw.polygon(s, pal['claro'], m + b[::-1])
        contorno(s, a + b[::-1], TINTA, grosor(cam, cam.escala(x, y, z)))
    b = Bulto(x + .14 + w / 2, y, w / 2, .3, z - h - .2, z + .1, _caja_px(cam, x + w / 2, y, z, w * .8, .7, h + .6), f, 'bandera')
    salida.append(b)


def _v_banderon(esc, cam, salida, persona, i, x, y, z):
    _v_bandera(esc, cam, salida, persona, i, x, y, z, 5.4, 3.2)


def _v_humo(esc, cam, salida, persona, i, x, y, z):
    t = esc.t
    color = esc.pal.tono((250, 250, 250))

    def f(s):
        for k in range(4):
            q = (t * .3 + k / 4 + i * .13) % 1
            a, b = cam.punto(x + q * 1.1 + .25 * math.sin(q * 5 + i), y + q * .5, z + q * 3.4)
            m = _puf(round((.28 + q * .6) * cam.escala(x, y, z)), color, int(170 * (1 - q)))
            s.blit(m, (a - m.get_width() / 2, b - m.get_height() / 2))
    salida.append(Bulto(x, y, .3, .3, z, z + 4, _caja_px(cam, x + .6, y, z, 1.8, 4, .6), f, 'humo'))


def _v_foco(esc, cam, salida, persona, i, x, y, z):
    return None                                                 # el resplandor va al final (`encima`)


def _v_baliza(esc, cam, salida, persona, i, x, y, z, ritmo=2, r=.3):
    prende = esc.t and int(esc.t * ritmo + i) % 2 == 0

    def f(s):
        a, px = cam.punto(x, y, z), cam.escala(x, y, z)
        pygame.draw.aacircle(s, TINTA, a, max(1.5, r * px + 1))
        pygame.draw.aacircle(s, (255, 84, 84) if prende else (150, 30, 44), a, max(1, r * px))
        if prende:
            m = _brillo(max(4, round(r * 5 * px)), (150, 30, 30), 1)
            s.blit(m, (a[0] - m.get_width() / 2, a[1] - m.get_height() / 2), special_flags=pygame.BLEND_RGB_ADD)
    salida.append(Bulto(x, y, .3, .3, z - .2, z + .4, _caja_px(cam, x, y, z, 1.7, 1.7, 1.7), f, 'luz'))


def _v_sirena(esc, cam, salida, persona, i, x, y, z):
    _v_baliza(esc, cam, salida, persona, i, x, y, z, 4, .24)


def _v_fuente(esc, cam, salida, persona, i, x, y, z):
    t, color = esc.t, esc.pal['agua2']

    def f(s):
        px = cam.escala(x, y, z)
        for k in range(24):
            q = (t * .8 + k / 24 * 3) % 1
            a = k * math.pi / 6
            p = cam.punto(x + 2.2 * q * math.cos(a), y + 2.2 * q * math.sin(a), z + 1.2 * math.sin(q * math.pi) - 2.1 * q * q)
            pygame.draw.aacircle(s, color, p, max(1, .12 * px))
    salida.append(Bulto(x, y, 2.3, 2.3, .85, z + 1.6, _caja_px(cam, x, y, z, 3, 2.4, 3.6), f, 'agua'))


def _v_juego(esc, cam, salida, persona, i, x, y, w, d, n):
    gente, (bu, bv, bz) = G.partidito(esc.t, n, i)
    antes, _b = G.partidito(max(0.0, esc.t - .12), n, i)
    bx, by = x + bu * w / 2, y + bv * d / 2
    for j, ((u, v, propio, feliz), (u0, v0, *_)) in enumerate(zip(gente, antes)):
        px, py = x + u * w / 2, y + v * d / 2
        dx, dy = (u - u0) * w / 2, (v - v0) * d / 2
        vel = math.hypot(dx, dy) / .12
        cerca_ = math.hypot(bx - px, by - py)
        pose = 'festeja' if feliz else 'patea' if cerca_ < 1.1 and .05 < bz < .5 else 'corre' if vel > .8 else 'quieto'
        mira = math.atan2(dy, dx) if vel > .8 else math.atan2(by - py, bx - px)
        persona(esc.equipos[j % 6][0 if propio else 1], px, py, 0, mira, pose, int(esc.t * (11 if pose == 'corre' else 7) + j * 3), quien='gente')

    def f(s):
        px = cam.escala(bx, by)
        p, q = cam.punto(bx, by, .26 + bz), cam.punto(bx + .2, by + .2, 0)
        m = _puf(max(1, round(.3 * px)), (14, 24, 40), 96)
        s.blit(m, (q[0] - m.get_width() / 2, q[1] - m.get_height() / 2))
        pygame.draw.aacircle(s, TINTA, p, max(1.6, .3 * px + 1))
        pygame.draw.aacircle(s, (255, 255, 255), p, max(1, .3 * px))
    salida.append(Bulto(bx, by, .25, .25, 0, .6 + bz, _caja_px(cam, bx, by, 0, .8, 2.4, .8), f, 'balon'))


def _v_banda(esc, cam, salida, persona, i, x, y, z):
    for j in range(3):
        persona(estilo(240 + j, esc.fuerte, esc.claro, mochila=None, falda=False, arriba=(esc.fuerte, esc.claro, esc.fuerte)[j], franja=None),
                x + (j - 1) * 1.9, y - .4 + (j % 2) * .7, z, -math.pi / 2, ('charla', 'festeja', 'martilla')[j], int(esc.t * 6 + j * 2), quien='gente')


def _v_mirador(esc, cam, salida, persona, i, x, y, z):
    persona(estilo(250, esc.fuerte, esc.claro, gorra=esc.fuerte, k=1.0, largo=False), x, y, z, -math.pi / 2 + math.sin(esc.t * .5) * .9, 'mira', 0, quien='gente')


def _v_dron(esc, cam, salida, persona, i, x, y, z):
    x, y, z = x + 4 * math.sin(esc.t * .7), y + 3 * math.cos(esc.t * .5), z + .3 * math.sin(esc.t * 2)

    def f(s):
        px, c = cam.escala(x, y, z), cam.punto(x, y, z)
        for a in range(4):
            q = cam.punto(x + .8 * math.cos(a * math.pi / 2 + .8), y + .8 * math.sin(a * math.pi / 2 + .8), z + .1)
            pygame.draw.aaline(s, TINTA, c, q, max(1, round(.14 * px)))
            pygame.draw.ellipse(s, (120, 128, 146), (q[0] - .45 * px, q[1] - .2 * px, .9 * px + 1, .4 * px + 1), 1)
        pygame.draw.aacircle(s, TINTA, c, max(1.6, .32 * px))
        pygame.draw.aacircle(s, esc.pal['claro'], c, max(1, .2 * px))
    salida.append(Bulto(x, y, 1, 1, z - .3, z + .4, _caja_px(cam, x, y, z, 1.6, 1.2, 1.2), f, 'dron'))


def _v_chispa(esc, cam, salida, persona, i, x, y, z):
    if not esc.t or int(esc.t * 3 + i * 1.7) % 3:
        return
    f = lambda s: pygame.draw.aacircle(s, (170, 255, 244), cam.punto(x, y, z), max(3, .8 * cam.escala(x, y, z)), 2)
    salida.append(Bulto(x, y, .3, .3, z, z + 1, _caja_px(cam, x, y, z, 1.2, 1.2, 1.2), f, 'luz'))


def _v_letras(que):
    def v(esc, cam, salida, persona, i, x, y, z):
        px = cam.escala(x, y, z)
        if px < 10:
            return

        def f(s):
            for k in range(3):
                q = (esc.t * .35 + k / 3) % 1
                a, b = cam.punto(x + q * 1.2, y, z + q * 2.2)
                g = (.24 + q * .3) * px
                if que == 'zzz':
                    pygame.draw.lines(s, TINTA, False, [(a, b), (a + g, b), (a, b + g), (a + g, b + g)], 2)
                else:
                    pygame.draw.line(s, TINTA, (a + g * .5, b), (a + g * .5, b - g * 1.3), 2)
                    pygame.draw.line(s, TINTA, (a + g * .5, b - g * 1.3), (a + g * 1.1, b - g), 2)
                    pygame.draw.aacircle(s, TINTA, (a + g * .2, b), max(2, g * .34))
        salida.append(Bulto(x, y, .3, .3, z, z + 2.6, _caja_px(cam, x + .6, y, z, 1.6, 3.2, .8), f, 'aire'))
    return v


VIVOS = {'bandera': _v_bandera, 'banderon': _v_banderon, 'humo': _v_humo, 'foco': _v_foco, 'baliza': _v_baliza, 'sirena': _v_sirena, 'fuente': _v_fuente,
         'juego': _v_juego, 'banda': _v_banda, 'mirador': _v_mirador, 'dron': _v_dron, 'chispa': _v_chispa, 'zzz': _v_letras('zzz'), 'notas': _v_letras('notas')}


def _bulto_perro(cam, x, y, mira, t, pal) -> Bulto:
    c, px = pal.tono((206, 140, 78)), cam.escala(x, y)
    ca, sa = math.cos(mira), math.sin(mira)

    def f(s):
        en = lambda a, b, z: cam.punto(x + a * ca - b * sa, y + a * sa + b * ca, z)
        w, g = max(1, round(.05 * px)), max(1, round(.13 * px))
        corre = math.sin(t * 15) * .26 if t else .1
        for a, b, k in ((-.38, -.14, 1), (-.38, .14, -1), (.38, -.14, -1), (.38, .14, 1)):
            p, q = en(a, b, .5), en(a + corre * k, b, .04)
            pygame.draw.aaline(s, TINTA, p, q, g + 2 * w)
            pygame.draw.aaline(s, c, p, q, g)
        cola = en(-.5, 0, .66), en(-.85, math.sin(t * 18) * .16, 1.0)
        pygame.draw.aaline(s, TINTA, *cola, g + w)
        cuerpo = [en(a, 0, .62) for a in (-.42, -.2, 0, .2, .42)]
        cabeza, hocico = en(.72, 0, .92), en(.95, 0, .84)
        for color, extra in ((TINTA, w), (c, 0)):
            for p in cuerpo:
                pygame.draw.aacircle(s, color, p, max(1, .25 * px + extra))
            pygame.draw.aacircle(s, color, cabeza, max(1, .22 * px + extra))
            pygame.draw.aacircle(s, color, hocico, max(1, .12 * px + extra))
        pygame.draw.aacircle(s, TINTA, hocico, max(.8, .06 * px))
    return Bulto(x, y, .4, .4, 0, 1.2, _caja_px(cam, x, y, 0, 1.3, 1.6, .8), f, 'perro')


def _grua(esc, cam, k, x, y, H, L, hacia, alto) -> Bulto:
    """La pluma de la grúa, con su carga: gira despacio por encima de la obra."""
    t, pal = esc.t, esc.pal
    a = hacia + .7 * math.sin(t * .22)
    dx, dy = math.cos(a), math.sin(a)
    lejos = L * (.6 + .28 * math.sin(t * .31))
    baja = alto + 2.6 + 2.4 * (.5 + .5 * math.sin(t * .5))

    def f(s):
        px = cam.escala(x, y, H)
        w, g = grosor(cam, px), max(2, round(.5 * px))
        P = lambda d, z: cam.punto(x + dx * d, y + dy * d, z)
        punta, cola, torre = P(L, H), P(-3.4, H), P(0, H + 2.4)
        for p, q in ((torre, P(L * .8, H)), (torre, cola)):
            pygame.draw.aaline(s, TINTA, p, q, max(1, round(w)))
        for c, extra in ((TINTA, 2 * w), (pal['cinta'], 0)):
            pygame.draw.aaline(s, c, cola, punta, round(g + extra))
            pygame.draw.aaline(s, c, P(0, H - .2), torre, round(g + extra))
        n = 9
        for i in range(n):
            pygame.draw.aaline(s, TINTA, P(L * i / n, H - .18), P(L * (i + .5) / n, H + .18), 1)
        cubo = lambda d, z, m, alto_, color: [pintar(s, cam, q) for q in (caja(x + dx * d, y + dy * d, m, m, z, alto_, pal[color], sombra=False),)]
        cubo(-2.8, H - 1.6, 1.3, 1.4, 'gris')
        cubo(0, H - 1.8, 1.4, 1.6, 'vidrio')
        pygame.draw.aaline(s, TINTA, P(lejos, H), P(lejos, baja + 1.6), max(1, round(w)))
        for m in (-.9, .9):
            pygame.draw.aaline(s, TINTA, P(lejos, baja + 1.6), P(lejos + m, baja + .7), max(1, round(w * .7)))
        cubo(lejos, baja, 1.7, .7, 'ladrillo')
    q = cam.puntos([(x + u * dx * L * 1.02 - (1 - u) * dx * 4, y + u * dy * L * 1.02 - (1 - u) * dy * 4, z) for u in (0, 1) for z in (alto + 2, H + 2.6)])
    x0, y0 = min(p[0] for p in q) - 24, min(p[1] for p in q) - 24
    r = pygame.Rect(int(x0), int(y0), int(max(p[0] for p in q) + 24 - x0), int(max(p[1] for p in q) + 24 - y0))
    b = Bulto(x, y, .5, .5, alto + 2.4, H + 2.5, r, f, 'grua')
    return b


# ════════════════════════════════════════════════════════════ el nivel que sigue, punteado

def sombras_de(s: Solido) -> list:
    """Los polígonos de su sombra: uno, menos el estadio, que tiene la cancha al sol en el medio."""
    return ciudad_estadio.sombras(s) if s.clase == 'estadio' else [sombra_de(s)]


def _tramos(s, a, b, w, color=(255, 255, 255)) -> None:
    largo = math.dist(a, b)
    if largo < 5 or largo > 4000:
        return
    n = max(1, round(largo / 15))
    ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    for i in range(n):
        p, q = (a[0] + ux * (i + .16), a[1] + uy * (i + .16)), (a[0] + ux * (i + .74), a[1] + uy * (i + .74))
        pygame.draw.aaline(s, TINTA, p, q, w + 2)
        pygame.draw.aaline(s, color, p, q, w)


_FANTASMAS: dict = {}


def piezas_fantasma(k: str, nivel: int, ramas: str, pal: Paleta) -> list:
    """Lo que el nivel siguiente tiene de nuevo o de más alto: los cuerpos principales, no cada poste."""
    clave = (k, nivel, ramas, pal.hora, pal.clima, pal.estadio if k == 'estadio' else None)
    if k == 'estadio' and clave not in _FANTASMAS:          # la silueta del que sigue
        s = next(s for s in armar(k, nivel + 1, pal, ramas).s if s.clase == 'estadio')
        _FANTASMAS[clave] = [(Solido(s.v, (), True), set())]
    if clave not in _FANTASMAS:
        viejo, nuevo = armar(k, nivel, pal, ramas).s, armar(k, nivel + 1, pal, ramas).s
        volumen = lambda s: (s.x1 - s.x0) * (s.y1 - s.y0) * max(1.2, s.z1 - s.z0)
        lista = []
        for s in nuevo:
            v = pareja(s, viejo) if s.clase == 'caja' else s
            if s.clase == 'caja' and volumen(s) > 9 and s.z1 - s.z0 > .8 and (v is None or s.z1 > v.z1 + 1.5 or volumen(s) > volumen(v) * 1.6):
                lista.append(s)
        lista.sort(key=volumen, reverse=True)
        tope = volumen(lista[0]) * .035 if lista else 0
        if len(_FANTASMAS) > 60:
            _FANTASMAS.clear()
        lista = [s for s in lista[:5] if volumen(s) > tope]
        # cada arista una vez, y ninguna que casi coincida con otra o con lo que ya está construido: si no, es una maraña
        hechas = [(s.v[i], s.v[j]) for s in viejo for f in s.caras if len(f[0]) < 7 for i, j in zip(f[0], f[0][1:] + f[0][:1]) if not s.redondo]
        salida = []
        for s in lista:
            propias = set()
            for f in s.caras if not s.redondo else ():
                for i, j in zip(f[0], f[0][1:] + f[0][:1]):
                    a, b = s.v[i], s.v[j]
                    if (min(i, j), max(i, j)) in propias or max(a[2], b[2]) < .05:       # lo que va en el piso ya lo dice el lote
                        continue
                    if not any((math.dist(a, c) < .9 and math.dist(b, e) < .9) or (math.dist(a, e) < .9 and math.dist(b, c) < .9) for c, e in hechas):
                        propias.add((min(i, j), max(i, j)))
                        hechas.append((a, b))
            salida.append((s, propias))
        _FANTASMAS[clave] = salida
    return _FANTASMAS[clave]


def fantasma(s: pygame.Surface, cam: Camara, piezas: list) -> None:
    """Contorno punteado de esas piezas: solo las aristas que se verían, cada una una vez."""
    ex, ey, ez = cam.ojo
    for x, aristas in piezas:
        q = cam.puntos(x.v)
        if x.redondo:
            h = casco(q)
            for a, b in zip(h, h[1:] + h[:1]):
                _tramos(s, a, b, 2)
            continue
        vistas = set()
        for f in x.caras:
            if f[1] * ex + f[2] * ey + f[3] * ez > f[4]:
                vistas.update((min(i, j), max(i, j)) for i, j in zip(f[0], f[0][1:] + f[0][:1]))
        for i, j in vistas & aristas:
            _tramos(s, q[i], q[j], 2)


# ════════════════════════════════════════════════════════════ cielo: nubes, lluvia y nieve

def _mancha(k: int) -> pygame.Surface:
    """La sombra blanda de una nube sobre el suelo."""
    clave = ('mancha', k)
    if clave not in _NUBES:
        azar = random.Random(k)
        s = pygame.Surface((40, 24), pygame.SRCALPHA)
        for _ in range(7):
            pygame.draw.circle(s, (16, 26, 60, 44), (azar.randint(10, 30), azar.randint(8, 16)), azar.randint(4, 8))
        s = pygame.transform.smoothscale(s, (320, 170))
        _NUBES[clave] = s.convert_alpha() if pygame.display.get_surface() else s
    return _NUBES[clave]


def cielo(s: pygame.Surface, escena: Escena, t: float, cuanto: float = 1.0) -> None:
    """Las sombras de las nubes que pasan, y la lluvia o la nieve. `cuanto`: 1 arriba, 0 abajo (allí no hay nubes de por medio)."""
    w, h = s.get_size()
    clima = escena.pal.clima
    if clima != 'lluvia' and not escena.pal.noche and cuanto > .05:
        for i in range(3 if clima == 'sol' else 5):
            m = _mancha(i % 3)
            x = (i * 410 + 120 + t * (11 + i * 2)) % (w + 360) - 330
            y = (30, 330, 190, 430, 90)[i]
            if cuanto < 1:
                m = m.copy()
                m.set_alpha(int(255 * cuanto))
            s.blit(m, (round(x), y))
    if clima == 'lluvia':
        for i in range(80):
            x = (i * 137 + t * 160) % (w + 40) - 20
            y = (i * 71 + t * (620 + i % 5 * 40)) % h
            pygame.draw.line(s, (214, 230, 250), (x, y), (x + 4, y + 13), 1 + i % 2)
    elif clima == 'nieve':
        for i in range(90):
            x = (i * 113 + math.sin(t * .8 + i) * 16 + t * 14) % w
            y = (i * 59 + t * (40 + i % 4 * 12)) % h
            pygame.draw.circle(s, (255, 255, 255), (round(x), round(y)), 2 + i % 2)


# ════════════════════════════════════════════════════════════ miniaturas para la ficha y las ventanas

_MINIS: dict = {}


def miniatura(k: str, nivel: int, uno: tuple, dos: tuple, tam: tuple, ramas: str = '', curiosos: int = 0,
              estadio: Optional[tuple] = None) -> pygame.Surface:
    """El lote solo, a ese nivel, llenando un recuadro de `tam`; con `curiosos`, unos cuantos parados delante."""
    estadio = estadio if k == 'estadio' else None
    clave = (k, nivel, uno, dos, tam, ramas, curiosos, estadio)
    s = _MINIS.get(clave)
    if s is None:
        esc = Escena({'uno': uno, 'dos': dos, 'niveles': {k: nivel}, 'ramas': {k: ramas}, 'hora': 'dia', 'estacion': 'verano', 'clima': 'sol',
                      'estadio': estadio}, solo=k)
        x, y, w, d = LOTES[k]
        m = 1.0 if k in ('estadio', 'entrenamiento', 'plaza') else .86
        pts = [(a, b, 0) for a, b in planta(x, y, w * m, d * m)] + [(x + a * w * m / 2, y + d * .42, max(ALTOS[k][nivel - 1] * .9, 3)) for a in ((-1, 1) if k == 'estadio' else (0,))]
        if curiosos:
            pts += [(x - w / 2, y - d / 2 - 3.4, 0), (x + w / 2, y - d / 2 - 3.4, 0)]
        foto = Foto(esc, encuadrar(pts, x, y, 0, .42, .66, pygame.Rect(3, 5, tam[0] - 6, tam[1] - 8)), tam)
        for i in range(curiosos):
            a, b = x + w * (i / max(1, curiosos - 1) - .5) * .8, y - d / 2 - 1.2 - i % 2 * 1.1
            esc.quietos.append((estilo(60 + i, uno, dos), a, b, 0, math.atan2(y - b, x - a), 'charla' if i % 2 else 'quieto'))
        s = foto.base.copy()
        foto.dibujar(s)
        if len(_MINIS) > 90:
            for vieja in list(_MINIS)[:30]:
                _MINIS.pop(vieja, None)
        _MINIS[clave] = s
    return s


# ════════════════════════════════════════════════════════════ la inauguración

MS_VUELO, MS_CORTE, MS_ESTRENO = 1100, 3300, 5600


def partes_estreno(viejo: list, nuevo: list, ms: float) -> list:
    """El lote en ese momento: lo que cambia se desarma, y lo nuevo sube por piezas, de abajo arriba."""
    if ms < MS_VUELO:
        return viejo
    if ms >= MS_CORTE:
        return nuevo
    f = (ms - MS_VUELO) / (MS_CORTE - MS_VUELO)
    salida = []
    quedan = {id(p) for p in (pareja(s, viejo) for s in nuevo) if p is not None}
    if f < .22:
        baja = 1 - (f / .22) ** 2
        return [p for p in (s if id(s) in quedan else a_medias(s, baja) for s in viejo) if p is not None]
    orden = sorted(range(len(nuevo)), key=lambda i: (nuevo[i].z0, i))
    turno, m = {i: j for j, i in enumerate(orden)}, max(1, len(nuevo))
    for i, s in enumerate(nuevo):
        v = pareja(s, viejo)
        e0 = min(1.0, (v.z1 - v.z0) / max(.1, s.z1 - s.z0)) if v is not None and s.clase != 'estadio' else 0.0
        q = (f - .22 - turno[i] / m * .5) / .26
        e = e0 + (rebote(q) - e0) * (1 if q > 0 else 0) if e0 < .97 else 1.0
        p = a_medias(s, e)
        if p is not None:
            salida.append(p)
    return salida


def polvareda(s, cam, k: str, ms: float) -> None:
    """La nube de polvo que levanta la obra al subir."""
    f = (ms - MS_VUELO) / (MS_CORTE + 300 - MS_VUELO)
    if not 0 < f < 1:
        return
    x, y, w, d = LOTES[k]
    fuerza = min(1.0, f * 6) * min(1.0, (1 - f) * 3)
    ex, ey, _z = cam.ojo
    lado = math.atan2(ey - y, ex - x)
    bolas = []
    for i in range(30):                                         # solo por delante y a los lados: lo de atrás lo tapa el edificio
        a, q = lado + (i / 29 - .5) * 3.9, (f * 3 + i * .37) % 1
        p = cam.punto(x + w * (.4 + .12 * q) * math.cos(a), y + d * (.4 + .12 * q) * math.sin(a), .5 + 2.4 * q)
        r = (.7 + 1.4 * math.sin(math.pi * min(1, q * 1.1 + .12))) * cam.escala(x, y) * fuerza
        if r > 3:
            bolas.append((p, r))
    for color, dx, k, mas in ((TINTA, 0, 1, 2.5), ((228, 210, 180), 0, 1, 0), ((246, 234, 212), .22, .62, 0)):      # una sola nube, no bolas sueltas
        for p, r in bolas:
            pygame.draw.aacircle(s, color, (p[0] - r * dx, p[1] - r * dx), r * k + mas)


def confeti(s, uno, dos, ms: float) -> None:
    """Papelitos en los colores del club."""
    tt = (min(ms, MS_ESTRENO) - MS_CORTE) / 1000
    if tt < 0:
        return
    w, h = s.get_size()
    azar, colores = random.Random(9), (uno, dos, uno, *CONFETI)
    for i in range(170):
        x, v, fase = azar.uniform(0, w), azar.uniform(150, 330), azar.uniform(0, 6)
        y = -20 - azar.uniform(0, 300) + v * tt * 1.3
        if -10 < y < h:
            a = tt * 5 + fase
            g, l = abs(math.cos(a)) * 5 + 1.5, 5
            c, z = math.cos(fase + tt * 2), math.sin(fase + tt * 2)
            px = x + math.sin(tt * 3 + fase) * 16
            pts = [(px + u * g * c - q * l * z, y + u * g * z + q * l * c) for u, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            pygame.draw.polygon(s, colores[i % 5], pts)
            pygame.draw.aalines(s, TINTA, True, pts)
