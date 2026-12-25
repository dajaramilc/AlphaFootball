# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL COLOR DE LOS GRANDES MOMENTOS
Los fondos pintados y los muñecos del juego son de tinta; aquí se colorean como una página de cómic a color.

- fondo(nombre, luz, colores): el fondo ya coloreado, de 1600 × 1000. `luz`: 'dia', 'tarde', 'noche', 'alba' o 'gris'.
- persona(p): la misma Persona de muneco.py con piel y pelo a color (la ropa ya traía los colores del club).
- gente(clave, uno, dos): alguien inventado con ropa de calle o de traje.
"""
from __future__ import annotations

import random
from collections import OrderedDict
from types import SimpleNamespace
from typing import Optional

import pygame

from alpha_football.ui import fondos
from alpha_football.ui import muneco as Y
from alpha_football.ui import personajes as PJ

ANCHO, ALTO = 1600, 1000
# ════════════════════════════════════════════════════════════ la gente
PIEL = [(255, 226, 202), (252, 214, 184), (243, 197, 162), (229, 177, 138), (203, 149, 110), (172, 120, 84), (142, 95, 65), (112, 74, 51)]
PELO = {'negro': ((34, 28, 32), (104, 98, 118)), 'castano': ((94, 58, 36), (182, 128, 86)), 'castano_claro': ((152, 100, 56), (232, 184, 128)),
        'rubio': ((243, 204, 98), (178, 126, 42)), 'pelirrojo': ((208, 94, 40), (110, 38, 18)), 'platino': ((255, 250, 232), (196, 180, 140)),
        'cano': ((192, 192, 202), (250, 250, 255))}


def _entre(a, b, u) -> tuple:
    return tuple(max(0, min(255, round(x + (y - x) * u))) for x, y in zip(a, b))


def paleta(rasgos: dict) -> dict:
    """gris -> color, con los mismos tonos derivados que usa personajes.py (labios, luces, pelo cortísimo)."""
    i, piel = rasgos['piel'], PJ.PIELES[max(1, rasgos['piel'])]
    base, luz = PJ.COLORES.get(rasgos.get('color'), PJ.COLORES['negro'])
    c_base, c_luz = PELO.get(rasgos.get('color'), PELO['negro'])
    c = PIEL[i]
    r = {luz: c_luz, base: c_base} if base != 255 else {luz: c_luz}
    tono = min(base, 70) if piel > 150 or base < 100 else base
    r[round(piel * .5 + tono * .5)] = _entre(c, c_base, .5)
    r[round(piel * .8 + min(base, 90) * .2)] = _entre(c, c_base, .2)
    r[round(piel * .38 + base * .62)] = _entre(c, c_base, .62)
    r[round(piel * .84)] = _entre(c, (196, 78, 74), .42)
    r[piel + 62] = _entre(c, (255, 236, 200), .34)
    r[piel] = c
    return r


_gente: OrderedDict = OrderedDict()


TRAJE = {'uno': (74, 88, 150), 'pantalon': (74, 88, 150)}        # el del técnico: azul, que de negro no se le ve ni un pliegue


def persona(p: Optional[Y.Persona]) -> Optional[Y.Persona]:
    if p is None or p.paleta:
        return p
    clave = (p.clave, 'color')
    r = _gente.get(clave)
    if r is None:
        # la piel más clara es el blanco de los dientes: se corre un tono para poder distinguirlos
        r = _gente[clave] = Y.Persona({**p.rasgos, 'piel': max(1, p.rasgos['piel'])}, {**p.ropa, **TRAJE} if p.ropa.get('traje') and sum(p.ropa['uno']) < 200 else p.ropa, p.dorsal, clave, p.espalda, paleta(p.rasgos))
        while len(_gente) > 80:
            _gente.popitem(last=False)
    return r


def gente(clave: str, uno=(96, 128, 160), dos=(255, 255, 255), pantalon=(52, 58, 78), medias=None, traje: bool = False, edad: int = 35, **rasgos) -> Y.Persona:
    r = {**Y.rasgos_de(SimpleNamespace(id=clave, nombre_completo=clave, edad=edad, nacionalidad='', cara='')), 'extras': (), **rasgos}
    ropa = {'uno': uno, 'dos': dos, 'diseno': 'liso', 'pantalon': uno if traje else pantalon, 'medias': medias or (uno if traje else pantalon), 'guante': False,
            'guantes': False, 'traje': traje}
    return persona(Y.Persona(r, ropa, None, ('gente', clave, tuple(map(str, r.values())), tuple(map(str, ropa.values())))))


# ════════════════════════════════════════════════════════════ los fondos, en las medidas del dibujo (960 × 600)
CESPED, CESPED2 = (142, 220, 96), (116, 198, 80)
CIELO, NOCHE = 'cielo', (92, 120, 214)
GRADA, MADERA, PISO = (214, 206, 226), (222, 164, 110), (236, 222, 200)
# nombre -> [(polígono, color)]; 'gente' en vez de color: tribuna salpicada con los colores del club
MAPAS = {
    'tribuna_noche': [([(0, 0), (960, 0), (960, 600), (0, 600)], NOCHE), ([(0, 170), (300, 70), (960, 0), (960, 385), (0, 352)], 'gente'),
                      ([(0, 352), (960, 384), (960, 600), (0, 600)], CESPED), ([(0, 470), (640, 380), (960, 384), (960, 420), (180, 600), (0, 600)], CESPED2)],
    'tribuna_dia': [([(0, 0), (960, 0), (960, 600), (0, 600)], CIELO), ([(0, 125), (80, 108), (92, 48), (898, 250), (960, 300), (960, 490), (0, 476)], GRADA),
                    ([(60, 180), (900, 330), (960, 372), (960, 480), (0, 466), (0, 190)], 'gente'), ([(0, 476), (960, 490), (960, 600), (0, 600)], CESPED)],
    'estadio_vacio': [([(0, 0), (960, 0), (960, 600), (0, 600)], CIELO),
                      ([(0, 40), (62, 104), (204, 192), (434, 268), (624, 268), (767, 184), (885, 104), (960, 34), (960, 430), (0, 430)], (206, 208, 232)),
                      ([(0, 250), (300, 300), (660, 300), (960, 250), (960, 400), (0, 400)], 'asientos'),
                      ([(0, 396), (300, 412), (660, 412), (960, 396), (960, 600), (0, 600)], CESPED)],
    'bengalas': [([(0, 0), (960, 0), (960, 600), (0, 600)], NOCHE), ([(0, 180), (400, 150), (960, 20), (960, 420), (0, 414)], 'gente'),
                 ([(0, 408), (960, 418), (960, 600), (0, 600)], CESPED)],
    'calle': [([(0, 0), (960, 0), (960, 600), (0, 600)], (255, 214, 164)), ([(240, 0), (740, 0), (600, 240), (470, 300), (360, 240)], (150, 208, 255)),
              ([(700, 0), (960, 0), (960, 420), (640, 370), (600, 200)], (250, 178, 150)), ([(0, 250), (200, 270), (380, 330), (380, 370), (0, 440)], (226, 190, 236)),
              ([(400, 352), (560, 352), (960, 520), (960, 600), (0, 600), (0, 520)], (206, 204, 218))],
    'callejon': [([(0, 0), (960, 0), (960, 600), (0, 600)], (104, 128, 214)), ([(0, 0), (690, 0), (690, 330), (0, 420)], (206, 138, 128)),
                 ([(540, 120), (600, 120), (720, 340), (400, 340)], (255, 224, 140))],
    'entrenamiento': [([(0, 0), (960, 0), (960, 600), (0, 600)], CIELO), ([(0, 132), (960, 120), (960, 230), (0, 230)], (196, 226, 170)), ([(108, 150), (112, 80), (160, 56), (214, 84), (222, 150)], (128, 190, 96)),
                      ([(456, 190), (464, 84), (520, 56), (580, 84), (592, 190)], (128, 190, 96)), ([(0, 145), (100, 140), (220, 130), (460, 135), (460, 190), (0, 190)], (250, 206, 160)),
                      ([(0, 206), (960, 196), (960, 600), (0, 600)], (166, 214, 112))],
    'gala': [([(0, 0), (960, 0), (960, 600), (0, 600)], (226, 62, 76)), ([(500, 340), (500, 200), (560, 158), (720, 158), (780, 200), (780, 340)], (255, 206, 120)),
             ([(0, 384), (500, 345), (780, 345), (960, 375), (960, 566), (480, 505), (0, 445)], (255, 218, 160)), ([(0, 446), (480, 506), (960, 567), (960, 600), (0, 600)], (110, 90, 170))],
    'oficina': [([(0, 0), (960, 0), (960, 600), (0, 600)], (244, 206, 164)), ([(50, 50), (560, 62), (560, 300), (50, 356)], NOCHE), ([(60, 262), (556, 236), (556, 296), (60, 342)], (150, 226, 120)),
                ([(655, 130), (800, 90), (800, 350), (655, 330)], (212, 138, 90)), ([(556, 366), (620, 350), (800, 392), (800, 520), (556, 462)], (212, 138, 90))],
    'sala_prensa': [([(0, 0), (960, 0), (960, 600), (0, 600)], (196, 206, 240)), ([(280, 90), (700, 90), (700, 300), (280, 300)], 'club'),
                    ([(0, 330), (960, 330), (960, 600), (0, 600)], (206, 214, 238))],
    'sala_trofeos': [([(0, 0), (960, 0), (960, 600), (0, 600)], (255, 226, 184)), ([(0, 60), (215, 180), (215, 400), (0, 470)], (255, 206, 122)),
                     ([(740, 180), (960, 60), (960, 470), (740, 400)], (255, 206, 122)), ([(150, 330), (800, 330), (960, 600), (0, 600)], (250, 222, 190))],
    'tunel': [([(0, 0), (960, 0), (960, 600), (0, 600)], (150, 160, 214)), ([(390, 170), (470, 136), (650, 136), (740, 170), (740, 292), (430, 292)], (255, 246, 214)),
              ([(426, 290), (720, 290), (752, 346), (420, 336)], (150, 236, 104))],
    'vestuario': [([(0, 0), (960, 0), (960, 600), (0, 600)], (226, 234, 246)), ([(0, 90), (236, 150), (390, 182), (574, 184), (574, 335), (390, 335), (240, 345), (0, 470)], (240, 186, 130)),
                  ([(786, 190), (830, 160), (960, 90), (960, 560), (786, 350)], (240, 186, 130)), ([(0, 470), (240, 345), (390, 335), (786, 340), (960, 560), (960, 600), (0, 600)], (232, 222, 210))],
    'banquillo': [([(0, 0), (960, 0), (960, 600), (0, 600)], (190, 202, 236)), ([(0, 40), (560, 90), (960, 150), (960, 290), (0, 220)], 'gente'),
                  ([(120, 210), (510, 200), (510, 330), (120, 340)], (255, 214, 150)), ([(0, 400), (560, 290), (960, 292), (960, 600), (0, 600)], CESPED)],
    'arco': [([(0, 0), (960, 0), (960, 600), (0, 600)], NOCHE), ([(0, 170), (400, 130), (960, 40), (960, 338), (0, 344)], 'gente'),
             ([(0, 340), (960, 336), (960, 600), (0, 600)], CESPED)],
    'arco_frente': [([(0, 0), (960, 0), (960, 600), (0, 600)], NOCHE), ([(40, 90), (920, 90), (920, 372), (40, 372)], 'gente'),
                    ([(110, 436), (850, 436), (960, 520), (960, 600), (0, 600), (0, 520)], CESPED)],
}
# los mismos en un estadio mediano (_m) o en la cancha de barrio (_p): cielo, árboles y casas, y menos grada
HOJA, HOJA_N = (170, 212, 128), (84, 124, 176)


def _con_grada(piso: list, grada: list, color='gente', arriba=CIELO, hoja=HOJA, alto: int = 170, techo: tuple = ()) -> list:
    r = [([(0, 0), (960, 0), (960, 600), (0, 600)], arriba)]
    for i in range(1, 13):                                      # del cielo a los árboles, sin un corte
        y = -alto + (i - 1) * alto * .055
        r.append(([(0, piso[0][1] + y), (960, piso[-1][1] + y), (960, piso[-1][1]), (0, piso[0][1])], ('mezcla', arriba, hoja, i / 12)))
    r += [(list(techo), GRADA)] if techo else []
    return r + [(grada, color), (piso + [(960, 600), (0, 600)], CESPED)]


_P_DIA, _P_NOCHE, _P_VACIO = [(0, 484), (530, 490), (960, 488)], [(0, 366), (960, 384)], [(0, 440), (255, 420), (660, 420), (960, 432)]
for _n, _hoja, _arriba in (('tribuna_noche', HOJA_N, NOCHE), ('bengalas', HOJA_N, NOCHE)):
    MAPAS[_n + '_m'] = _con_grada(_P_NOCHE, [(0, 294), (290, 295), (560, 276), (960, 248), (960, 384), (0, 366)], 'gente', _arriba, _hoja, 200)
    MAPAS[_n + '_p'] = _con_grada(_P_NOCHE, [(250, 325), (742, 312), (742, 376), (250, 368)], 'gente', _arriba, _hoja, 200, ((250, 274), (742, 260), (734, 242), (258, 256)))
MAPAS['tribuna_dia_m'] = _con_grada(_P_DIA, [(0, 346), (300, 366), (800, 402), (960, 428), (960, 488), (0, 480)], alto=230)
MAPAS['tribuna_dia_p'] = _con_grada(_P_DIA, [(96, 410), (640, 429), (640, 486), (96, 484)], alto=250, techo=((96, 346), (640, 366), (630, 346), (108, 326)))
MAPAS['estadio_vacio_m'] = _con_grada(_P_VACIO, [(0, 356), (290, 378), (350, 386), (610, 386), (700, 376), (960, 356), (960, 432), (660, 420), (255, 420), (0, 440)], 'asientos', alto=250)
MAPAS['estadio_vacio_p'] = _con_grada(_P_VACIO, [(264, 391), (676, 391), (676, 420), (264, 420)], 'asientos', alto=240)
MAPAS['arco_m'] = _con_grada([(0, 342), (960, 338)], [(0, 272), (210, 262), (626, 230), (960, 230), (960, 338), (0, 342)], 'gente', NOCHE, HOJA_N, 190)
MAPAS['arco_p'] = _con_grada([(0, 342), (960, 338)], [(0, 308), (626, 300), (960, 260), (960, 338), (0, 342)], 'gente', NOCHE, HOJA_N, 190)
MAPAS['arco_frente_m'] = _con_grada([(0, 520), (110, 436), (850, 436), (960, 520)], [(40, 240), (920, 240), (920, 372), (40, 372)], 'gente', NOCHE, HOJA_N, 330)
MAPAS['arco_frente_p'] = _con_grada([(0, 520), (110, 436), (850, 436), (960, 520)], [(40, 300), (920, 300), (920, 372), (40, 372)], 'gente', NOCHE, HOJA_N, 330)
MAPAS['banquillo_m'] = _con_grada([(0, 400), (560, 290), (960, 292)], [(0, 128), (120, 158), (300, 196), (552, 240), (960, 232), (960, 292), (500, 296), (0, 290)], 'gente', NOCHE, HOJA_N, 210) + [MAPAS['banquillo'][2]]
MAPAS['banquillo_p'] = _con_grada([(0, 400), (560, 290), (960, 292)], [(0, 212), (120, 226), (552, 268), (960, 272), (960, 292), (500, 296), (0, 290)], 'gente', NOCHE, HOJA_N, 210) + [MAPAS['banquillo'][2]]
MAPAS['tunel_m'] = MAPAS['tunel_p'] = MAPAS['tunel'][:2] + [([(400, 232), (724, 232), (720, 294), (420, 294)], 'gente')] + MAPAS['tunel'][2:]


# ---- los sitios del club, medianos y pequeños
def _cerca(mapa: list, x0: float, y0: float, zoom: float) -> list:
    """El mapa del fondo grande para una versión recortada: la esquina (x0, y0) pasa a ser la de la imagen."""
    return [([((x - x0) * zoom, (y - y0) * zoom) for x, y in pol], color) for pol, color in mapa]


def _caja(x0, y0, x1, y1) -> list:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _cuarto(x0, y0, x1, y1, pared, techo, suelo, vx: int = 480, vy: int = 236) -> list:
    """Un cuarto visto de frente: la pared del fondo, el techo, el piso y los lados."""
    a, b, c, d = [(vx + (x - vx) * 6, vy + (y - vy) * 6) for x, y in _caja(x0, y0, x1, y1)]
    return [(_caja(0, 0, 960, 600), _entre(pared, (150, 140, 170), .16)), ([a, b, (x1, y0), (x0, y0)], techo),
            ([d, c, (x1, y1), (x0, y1)], suelo), (_caja(x0, y0, x1, y1), pared)]


LATA, TABLA, TEJA, HOJAS = (150, 186, 226), (206, 150, 104), (232, 128, 92), (128, 190, 96)
MAPAS['vestuario_m'] = _cerca(MAPAS['vestuario'] + [([(384, 170), (574, 168), (574, 345), (384, 345)], LATA), ([(404, 314), (562, 314), (562, 352), (404, 352)], (240, 186, 130))], 283, 96, 1.42)
MAPAS['vestuario_p'] = _cuarto(150, 62, 806, 346, (250, 236, 200), (226, 224, 214), (220, 208, 190), 470, 232) + [
    ([(0, 220), (150, 226), (150, 346), (0, 404)], (150, 204, 190)), ([(960, 220), (806, 226), (806, 346), (960, 404)], (150, 204, 190)), (_caja(150, 226, 806, 346), (166, 216, 200)),
    ([(860, 110), (960, 72), (960, 402), (858, 370)], TABLA), ([(640, 74), (764, 72), (778, 104), (770, 160), (728, 172), (664, 156)], (226, 142, 112)), ([(0, 56), (74, 80), (74, 158), (0, 146)], (190, 230, 255)),
    (_caja(316, 140, 636, 157), TABLA), (_caja(300, 308, 700, 370), (232, 176, 120)), (_caja(228, 364, 272, 412), LATA)]
MAPAS['vestuario_p'] += [([(x + a * e, 156 + b * e) for a, b in ((-15, 8), (15, 8), (31, 16), (39, 50), (25, 56), (25, 108), (-25, 108), (-25, 56), (-39, 50), (-31, 16))], 'club')
                         for x, e in ((342, 1.02), (396, .95), (504, .98))]
MAPAS['oficina_m'] = [MAPAS['oficina'][0], ([(196, 58), (502, 92), (502, 316), (196, 342)], NOCHE), ([(196, 232), (502, 214), (502, 272), (196, 282)], 'gente'),
                      ([(196, 280), (502, 270), (502, 316), (196, 342)], (150, 226, 120))] + MAPAS['oficina'][3:]
MAPAS['oficina_p'] = _cuarto(96, 48, 850, 352, (246, 226, 178), (206, 196, 190), (222, 170, 122), 440, 226) + [
    (_caja(262, 118, 452, 246), NOCHE), (_caja(262, 176, 452, 198), 'gente'), (_caja(262, 198, 452, 246), (150, 226, 120)), (_caja(250, 104, 462, 166), (250, 240, 214)),
    (_caja(754, 186, 846, 366), LATA), (_caja(592, 146, 742, 164), TABLA), ([(584, 324), (822, 324), (868, 362), (868, 380), (556, 380), (556, 362)], (232, 176, 120)),
    (_caja(776, 376, 854, 440), (232, 176, 120)), (_caja(686, 262, 750, 324), (255, 190, 90)), (_caja(494, 140, 546, 168), (240, 120, 100))]
MAPAS['sala_prensa_m'] = _cerca(MAPAS['sala_prensa'][:1] + MAPAS['sala_prensa'][2:] + [([(278, 100), (316, 100), (316, 304), (278, 304)], (190, 110, 120)), ([(690, 100), (722, 100), (722, 304), (690, 304)], (190, 110, 120)),
                                (_caja(334, 130, 674, 290), 'club'), (_caja(453, 243, 512, 325), (226, 170, 120))], 164, 119, 1.49)
MAPAS['sala_prensa_p'] = _cuarto(118, 64, 846, 344, (220, 236, 214), (226, 230, 224), (222, 212, 196)) + [
    ([(306, 94), (654, 92), (648, 278), (312, 284)], 'club'), (_caja(360, 292, 622, 376), (176, 206, 240)), (_caja(420, 244, 562, 292), (255, 190, 90))]
MAPAS['sala_trofeos_m'] = _cerca(MAPAS['sala_trofeos'][:1] + MAPAS['sala_trofeos'][3:] + [
    ([(218, 200), (326, 236), (326, 366), (218, 396)], (255, 206, 122)), ([(742, 200), (634, 236), (634, 366), (742, 396)], (255, 206, 122)),
    ([(0, 390), (203, 338), (203, 404), (0, 484)], TABLA), ([(960, 390), (757, 338), (757, 404), (960, 484)], TABLA)], 84, 48, 1.2)
MAPAS['sala_trofeos_p'] = _cuarto(126, 58, 834, 346, (250, 232, 196), (226, 220, 212), (226, 178, 130)) + [
    (_caja(126, 270, 834, 346), (214, 170, 130)), (_caja(346, 92, 614, 372), (196, 128, 84)), (_caja(370, 120, 590, 320), (255, 226, 150)),
    (_caja(200, 268, 284, 416), (232, 176, 120)), ([(672, 346), (810, 346), (788, 408), (692, 408)], (224, 176, 124)), ([(647, 142), (696, 138), (700, 192), (675, 213), (652, 196)], 'club')]
MAPAS['entrenamiento_p'] = MAPAS['entrenamiento']
MAPAS['entrenamiento_m'] = MAPAS['entrenamiento'][:4] + [MAPAS['entrenamiento'][-1], (_caja(0, 116, 190, 152), GRADA), (_caja(14, 152, 176, 214), 'asientos'), ([(196, 106), (480, 116), (476, 168), (226, 166), (196, 172)], (255, 238, 206)),
                                                       ([(196, 172), (226, 166), (476, 168), (476, 217), (226, 224), (196, 216)], (232, 150, 118))]
MAPAS['entrenamiento'] = [(_caja(0, 0, 960, 600), CIELO), (_caja(0, 116, 60, 230), HOJAS), (_caja(618, 104, 690, 210), HOJAS), (_caja(900, 100, 960, 210), HOJAS), (_caja(628, 194, 960, 226), (196, 226, 170)),
                          (_caja(672, 100, 918, 122), GRADA), (_caja(684, 136, 906, 197), 'asientos'), ([(58, 78), (548, 50), (622, 76), (622, 212), (548, 220), (58, 226)], (136, 204, 240)),
                          ([(338, 90), (386, 90), (386, 126), (362, 148), (338, 126)], 'club'), ([(0, 246), (300, 234), (482, 224), (630, 218), (960, 222), (960, 600), (0, 600)], (150, 220, 104)),
                          ([(0, 238), (482, 222), (482, 236), (0, 262)], 'club')]
_ASFALTO = [([(0, 443), (396, 386), (440, 380), (520, 380), (560, 386), (960, 449), (960, 600), (0, 600)], (206, 204, 218))]
_FILA = lambda der, *xs: [(960 - x if der else x, y) for x, y in xs]                        # la misma acera, de un lado o del otro
MAPAS['calle_p'] = [(_caja(0, 0, 960, 600), (150, 208, 255)), ([(100, 250), (230, 160), (352, 98), (452, 172), (520, 204), (600, 180), (780, 256), (780, 384), (100, 400)], (156, 196, 176)),
                    ([(432, 330), (462, 300), (498, 300), (528, 330), (528, 384), (432, 384)], (255, 244, 214)), (_caja(462, 236, 498, 330), (255, 244, 214)), ([(456, 238), (504, 238), (480, 200)], TEJA)]
for _d in (False, True):
    MAPAS['calle_p'] += [(_FILA(_d, (0, 258), (392, 344), (392, 387), (0, 441)), (255, 222, 150)), (_FILA(_d, (190, 300), (278, 324), (278, 403), (190, 415)), (170, 214, 236)), (_FILA(_d, (64, 284), (172, 314), (172, 417), (64, 432)), (250, 186, 170)),
                         (_FILA(_d, (0, 222), (60, 246), (172, 280), (278, 300), (396, 344), (396, 350), (172, 312), (0, 266)), TEJA), (_FILA(_d, (146, 262), (176, 238), (212, 256), (222, 300), (200, 344), (160, 340)), HOJAS)]
MAPAS['calle_p'] += _ASFALTO
MAPAS['calle_m'] = [(_caja(0, 0, 960, 600), (150, 208, 255)), (_caja(330, 246, 640, 384), (206, 208, 236)), (_caja(412, 340, 446, 386), HOJAS), (_caja(518, 340, 552, 386), HOJAS)]
for _d, _alto in ((False, (330, 260, 350, 270, 372, 290)), (True, (300, 360, 262, 356, 280, 380))):
    for (_a, _b), _h, _c in zip(((382, 414), (338, 380), (270, 334), (178, 266), (52, 174), (0, 48)), _alto, ((250, 210, 150), (170, 214, 236), (255, 226, 170), (236, 160, 130), (232, 150, 118), (190, 222, 180))):
        MAPAS['calle_m'].append((_FILA(_d, *[(x, 375 + (66 - h) * (480 - x) / 480) for x, h in ((_a, _h + 12), (_b, _h + 12), (_b, 0), (_a, 0))]), _c if not _d else (_c[2], _c[1], _c[0]) if _c[0] < 200 else _entre(_c, (255, 200, 220), .4)))
MAPAS['calle_m'] += _ASFALTO
# con qué se multiplica todo, qué se suma a las sombras (nunca quedan en negro muerto) y el color del cielo
LUCES = {'dia': ((255, 252, 244), (14, 12, 26), (140, 206, 255)), 'tarde': ((255, 222, 190), (36, 14, 40), (255, 168, 118)),
         'noche': ((206, 208, 240), (8, 10, 44), (92, 120, 214)), 'alba': ((255, 234, 222), (26, 20, 46), (255, 196, 190)),
         'gris': ((178, 190, 206), (16, 22, 36), (170, 186, 206)), 'fiesta': ((250, 226, 246), (24, 8, 46), (150, 110, 220))}
MAX_FONDOS = 10
_hechos: OrderedDict = OrderedDict()


def _mapa(nombre: str, colores: tuple, cielo: tuple) -> pygame.Surface:
    m = pygame.Surface((960, 600))
    m.fill((230, 226, 240))
    az = random.Random(nombre)
    for pol, color in MAPAS.get(nombre, ()):
        color = cielo if color == 'cielo' else color
        if color[0] == 'mezcla':
            color = _entre(cielo if color[1] == 'cielo' else color[1], color[2], color[3])
        if color == 'club':
            color = _entre(colores[0], (255, 255, 255), .35)
        if isinstance(color, tuple):
            pygame.draw.polygon(m, color, pol)
            continue
        # gente (o sillas) de los colores del club: manchas sueltas dentro del polígono
        vivos = [_entre(colores[0], (255, 255, 255), .12), _entre(colores[1], (255, 255, 255), .2), (255, 240, 214), _entre(colores[0], (255, 255, 255), .45)]
        capa = pygame.Surface((960, 600))
        capa.set_colorkey((0, 0, 0))
        base = _entre(colores[0], (255, 255, 255), .55)
        pygame.draw.polygon(capa, base, pol)
        r = capa.get_bounding_rect()
        if color == 'gente':
            for _ in range(r.w * r.h // 34):
                x, y = az.randrange(r.x, r.right), az.randrange(r.y, r.bottom)
                if capa.get_at((x, y))[:3] != (0, 0, 0):
                    capa.fill(vivos[az.randrange(4)], (x, y, 5, 5))
        m.blit(capa, (0, 0))
    chico = pygame.transform.smoothscale(m, (480, 300))                      # el color se corre un poco, como la acuarela
    return pygame.transform.smoothscale(chico, (ANCHO, ALTO))


def hecho(nombre: str, luz: str, colores: tuple, suave: bool) -> bool:
    return (nombre, luz, tuple(map(tuple, colores)), suave) in _hechos


def fondo(nombre: str, luz: str = 'noche', colores: tuple = ((200, 40, 50), (255, 255, 255)), suave: bool = False) -> pygame.Surface:
    """El fondo a color. `suave`: desenfocado, para los planos cortos. Se pinta una vez; puede llamarse desde un hilo."""
    clave = (nombre, luz, tuple(map(tuple, colores)), suave)
    s = _hechos.get(clave)
    if s is not None:
        return s
    if suave:
        s = pygame.transform.gaussian_blur(fondo(nombre, luz, colores), 9)
    else:
        img = fondos.abrir(nombre)
        s = pygame.transform.smoothscale(img, (ANCHO, ALTO)) if img is not None else pygame.Surface((ANCHO, ALTO), 0, 32)
        if img is None:
            s.fill((150, 150, 150))
        por, mas, cielo = LUCES[luz]
        s.blit(_mapa(nombre, colores, cielo), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        s.fill(por, special_flags=pygame.BLEND_RGB_MULT)
        s.fill(mas, special_flags=pygame.BLEND_RGB_ADD)
    pantalla = pygame.display.get_surface()
    if pantalla is not None:
        s = s.convert(pantalla)
    _hechos[clave] = s
    while len(_hechos) > MAX_FONDOS:
        _hechos.popitem(last=False)
    return s
