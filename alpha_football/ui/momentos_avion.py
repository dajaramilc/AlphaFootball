# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA LLEGADA DE LA ESTRELLA EN AVIÓN (fich_aeropuerto)
Tres planos en ~8,5 s con estética manga:
  1. Aterrizaje (0 a 2,3 s): descenso en perspectiva, tren de aterrizaje, humo en las ruedas y líneas de velocidad.
  2. La puerta (2,3 a 5 s): fuselaje de cerca, puerta que se abre con luz, silueta a contraluz, gafas y maleta, hinchas y fotógrafos.
  3. El saludo (5 a 8,5 s): baja los últimos escalones pisándolos, saluda al DT, levanta su camiseta con dorsal, confeti y cinta final.
"""
from __future__ import annotations

import logging
import math
from typing import Any

import pygame

from alpha_football import momentos as MO
from alpha_football.ui import manga as M, momentos_utileria as U, muneco as Y
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.gol_animado import _01, _acelera, _frena, _mix, _rebote, _suave
from alpha_football.ui.momentos_campeon import AGACHA, BAJADA, PUERTA, _baja, _escalon, _hincha
from alpha_football.ui.momentos_motor import ORO, PAPEL, SUELO, TINTA, H, Toma, W, anda, cambia, capa, fiesta, respira, ruido, serie, tramo

logger = logging.getLogger(__name__)

# tiempos principales de la escena (ms)
TOCA = 1480
CORTE1 = 2300
ABRE = 2520
ASOMA = 2960
REVELA = 3560
CORTE2 = 5000
PISA = 5760
SALUDO = 6020
ALZA = 6480
CINTA = 7550

# geometría de los últimos 4 escalones en el plano 3 (tierra firme en x=470, sube=0)
PASOS_FIN = 4
PASO_X, PASO_Y = 64, 52
COLA_X = 760            # lo que sigue el avión hacia atrás en el plano 3: se sale del cuadro aunque la cámara se aleje
ESC_X0, ESC_H0 = 470 - PASOS_FIN * PASO_X, PASOS_FIN * PASO_Y

# poses propias del fichaje
SALUDA_MALETA = {**POSES['pose'], 'b1': -6, 'c1': 12, 'a1': 0, 'b2': 148, 'c2': 22, 'a2': 1, 'manos': ('puño', 'abierta'), 'ca': -6}
CARGA_MALETA = {**POSES['parado'], 'b1': -8, 'c1': 14, 'a1': 0, 'b2': 14, 'c2': 24, 'a2': 0, 'manos': ('puño', 'suelta'), 'ca': 4}
APLAUDE_DT = {**POSES['pose'], 'to': 2, 'gi': 18, 'ca': -4, 'b1': 42, 'c1': 58, 'b2': 48, 'c2': 54, 'a1': 0, 'a2': 0, 'manos': ('abierta', 'abierta'), 'delante': True}

# paletas por hora del día: (cielo arriba, medio, horizonte, ciudad lejana, ciudad cercana, pista, borde pista, tono final)
CIELOS = {
    'dia': ((64, 134, 214), (134, 194, 244), (226, 242, 255), (126, 152, 190), (72, 92, 130), (118, 124, 144), (144, 150, 170), (255, 252, 246)),
    'tarde': ((44, 34, 96), (192, 82, 94), (255, 192, 110), (96, 56, 108), (52, 34, 76), (86, 78, 114), (108, 98, 134), (255, 242, 236)),
    'noche': ((16, 18, 50), (38, 38, 88), (74, 62, 118), (40, 38, 76), (24, 22, 52), (56, 56, 86), (72, 72, 104), (236, 238, 255)),
}


# ════════════════════════════════════════════════════════════ variación por club y jugador
def _talla_fichaje(e: Any) -> str:
    """Lee la talla del club desde el momento con respaldo seguro para partidas viejas."""
    validas = ('gigante', 'grande', 'modesto', 'dormido', 'humilde')
    talla = e.m.get('talla') if isinstance(e.m, dict) else None
    if talla in validas:
        return talla
    try:
        return MO.talla(e.estado)
    except Exception as ex:
        logger.debug(f"momentos_avion: respaldo de talla ({ex})")
        return 'grande' if getattr(e, 'talla_casa', '') == '' else 'modesto'


def _es_grande(e: Any) -> bool:
    return _talla_fichaje(e) in ('gigante', 'grande')


def _momento_dia(e: Any) -> str:
    """Día, atardecer o noche según el nombre del jugador (determinista para que cada fichaje varíe)."""
    clave = str(getattr(e, 'nombre', '') or getattr(e, 'apellido', '') or 'estrella')
    semilla = sum(ord(ch) * (i + 3) for i, ch in enumerate(clave))
    return ('tarde', 'noche', 'dia')[semilla % 3]


def _color_club(c: Toma) -> tuple:
    """Color del club visible sobre blanco cuando el principal es demasiado claro."""
    if Y._luz(c.uno) <= .78:
        return c.uno
    return c.dos if Y._luz(c.dos) < .72 else (44, 62, 118)


def _saluda_maleta(t: float) -> dict:
    return {**SALUDA_MALETA, 'b2': 148 + 15 * math.sin(t / 170), 'c2': 22 - 12 * math.sin(t / 170)}


def _aplaude_dt(t: float) -> dict:
    k = .5 + .5 * math.sin(t / 84)
    return {**APLAUDE_DT, 'b1': 36 + 14 * k, 'b2': 58 - 14 * k, 'ca': -4 + 4 * math.sin(t / 460)}


# ════════════════════════════════════════════════════════════ fondos y piezas cacheadas
def _cielo_pista(luz: str, grande: bool) -> pygame.Surface:
    """Cielo con ciudad, torre de control y pista en perspectiva con luces ya horneadas (rápido al pintar)."""
    w, h, hor = 1600, 880, 444
    arriba, medio, abajo, c_lej, c_cer, pista, pista2, _tono = CIELOS[luz]
    s = pygame.Surface((w, h))

    # degradado del cielo
    for y in range(hor):
        u = y / hor
        a, b, k = (arriba, medio, u / .66) if u < .66 else (medio, abajo, (u - .66) / .34)
        pygame.draw.line(s, [round(p + (q - p) * k) for p, q in zip(a, b)], (0, y), (w, y))

    # trama manga sutil en la franja superior
    for y in range(18, 170, 20):
        for x in range((y // 20 % 2) * 14, w, 28):
            r = max(1, round(3.2 * (1 - y / 180)))
            pygame.draw.circle(s, [max(0, v - 16) for v in arriba], (x, y), r)

    # astros o nubes manga
    if luz == 'noche':
        for i in range(48):
            sx, sy = int(ruido(i + 11) * w), int(ruido(i + 71) * (hor - 130)) + 14
            pygame.draw.circle(s, (240, 244, 255), (sx, sy), 2 if i % 4 else 3)
        pygame.draw.circle(s, (255, 246, 206), (1310, 114), 34)
        pygame.draw.circle(s, arriba, (1326, 104), 30)
    else:
        nube = (255, 252, 248) if luz == 'dia' else (255, 212, 166)
        nube_s = (206, 224, 246) if luz == 'dia' else (218, 134, 130)
        for cx, cy, rx in ((240, 138, 128), (690, 98, 152), (1190, 154, 138), (1460, 108, 110)):
            pygame.draw.ellipse(s, nube_s, (cx - rx, cy - 18, rx * 2, 46))
            pygame.draw.ellipse(s, nube, (cx - rx + 10, cy - 28, rx * 1.85, 42))
            pygame.draw.ellipse(s, nube, (cx - rx * .5, cy - 42, rx * .95, 44))

    # ciudad a lo lejos (dos planos para profundidad)
    for i in range(22):
        bx, bh = i * 78 - 20, 26 + int(ruido(i + 23) * (88 if grande else 46))
        pygame.draw.rect(s, c_lej, (bx, hor - bh, 64, bh))
    for i in range(18):
        bx, bh = i * 94 - 16, 36 + int(ruido(i + 5) * (104 if grande else 56))
        pygame.draw.rect(s, c_cer, (bx, hor - bh, 78, bh))
        pygame.draw.rect(s, TINTA, (bx, hor - bh, 78, bh), 2)
        if luz != 'dia':
            for fila in range(2):
                for col in range(4):
                    if ruido(i * 11 + fila * 5 + col) > .42:
                        pygame.draw.rect(s, (255, 224, 136), (bx + 10 + col * 16, hor - bh + 12 + fila * 18, 8, 10))
        else:
            for col in range(3):
                pygame.draw.rect(s, (166, 194, 224), (bx + 12 + col * 20, hor - bh + 12, 10, max(8, bh - 24)))

    # terminal o hangar según la talla del club
    if grande:
        pygame.draw.polygon(s, c_cer, [(420, hor), (446, hor - 66), (860, hor - 66), (888, hor)])
        pygame.draw.rect(s, (255, 232, 160) if luz != 'dia' else (182, 218, 248), (458, hor - 50, 390, 26))
        pygame.draw.polygon(s, TINTA, [(420, hor), (446, hor - 66), (860, hor - 66), (888, hor)], 3)
    else:
        pygame.draw.arc(s, c_cer, (540, hor - 74, 210, 148), 0, math.pi, 74)
        pygame.draw.rect(s, c_cer, (540, hor - 36, 210, 36))
        pygame.draw.rect(s, TINTA, (540, hor - 36, 210, 36), 3)

    # torre de control
    tx = 1230
    pygame.draw.polygon(s, c_cer, [(tx - 36, hor), (tx - 20, hor - 166), (tx + 20, hor - 166), (tx + 36, hor)])
    pygame.draw.polygon(s, TINTA, [(tx - 36, hor), (tx - 20, hor - 166), (tx + 20, hor - 166), (tx + 36, hor)], 3)
    pygame.draw.polygon(s, c_cer, [(tx - 58, hor - 164), (tx - 44, hor - 216), (tx + 44, hor - 216), (tx + 58, hor - 164)])
    pygame.draw.polygon(s, (255, 228, 152) if luz != 'dia' else (178, 218, 248), [(tx - 44, hor - 174), (tx - 36, hor - 204), (tx + 36, hor - 204), (tx + 44, hor - 174)])
    pygame.draw.polygon(s, TINTA, [(tx - 58, hor - 164), (tx - 44, hor - 216), (tx + 44, hor - 216), (tx + 58, hor - 164)], 3)
    pygame.draw.line(s, TINTA, (tx, hor - 216), (tx, hor - 248), 4)
    pygame.draw.circle(s, (255, 64, 58), (tx, hor - 248), 5)

    # terreno y pista en perspectiva con punto de fuga hacia la izquierda
    pygame.draw.rect(s, pista, (0, hor, w, h - hor))
    pygame.draw.line(s, TINTA, (0, hor), (w, hor), 4)
    asfalto = [max(0, v - 18) for v in pista]
    pygame.draw.polygon(s, asfalto, [(0, hor + 16), (w, hor + 42), (w, hor + 264), (0, hor + 76)])
    pygame.draw.line(s, (242, 244, 250), (0, hor + 22), (w, hor + 52), 4)
    pygame.draw.line(s, (242, 244, 250), (0, hor + 70), (w, hor + 248), 5)

    # línea central discontinua en perspectiva (tramos más largos al acercarse)
    for i in range(11):
        u0 = (i / 11) ** 1.35
        u1 = ((i + .55) / 11) ** 1.35
        x0, x1 = u0 * w, u1 * w
        y0, y1 = _mix(hor + 44, hor + 148, u0), _mix(hor + 44, hor + 148, u1)
        g0, g1 = _mix(2, 9, u0), _mix(2, 9, u1)
        pygame.draw.polygon(s, (255, 242, 186), [(x0, y0 - g0), (x1, y1 - g1), (x1, y1 + g1), (x0, y0 + g0)])

    # balizas luminosas de ambos bordes de la pista en perspectiva (horneadas para 60 fps)
    brillo = 1.0 if luz == 'noche' else .82 if luz == 'tarde' else .42
    halo = pygame.Surface((w, h), pygame.SRCALPHA)
    for borde_y0, borde_y1, col in ((hor + 18, hor + 46, (94, 178, 255)), (hor + 74, hor + 252, (255, 214, 118))):
        for i in range(14):
            u = (i / 13) ** 1.25
            lx, ly = round(u * (w - 40) + 20), round(_mix(borde_y0, borde_y1, u))
            r_h = max(6, round(_mix(10, 34, u)))
            pygame.draw.circle(halo, (*col, round(70 * brillo)), (lx, ly), r_h)
            pygame.draw.circle(halo, (*col, round(130 * brillo)), (lx, ly), max(3, r_h // 2))
            pygame.draw.circle(s, (255, 252, 236), (lx, ly), max(2, round(_mix(2, 5, u))))
    s.blit(halo, (0, 0))

    # zona de plataforma al frente
    pygame.draw.rect(s, pista2, (0, hor + 264, w, h - hor - 264))
    pygame.draw.line(s, TINTA, (0, hor + 264), (w, hor + 264), 3)
    return s


def _pintar_cielo(c: Toma, luz: str, grande: bool, prof: float = .32) -> None:
    pista = c.capa(('cielo_avion_pista', luz, grande), lambda: _cielo_pista(luz, grande))
    if c.s is not None and pista is not None:
        horizonte = min(650, c.m(0, SUELO)[1] - 90)
        c.s.fill(CIELOS[luz][0])
        c.s.blit(pista, (round(-160 - (c.cx - 640) * prof * c.z), round(horizonte - 490)))


def _fuselaje_llegada(c: Toma, club: Any, grande: bool) -> pygame.Surface:
    """Costado del avión de cerca (1600 × 460 escalado ×1,875 -> 3000 × 862 en mundo, muy ágil al escalar)."""
    w, h = 1600, 460
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    uno = _color_club(c)
    dos = c.dos if Y._luz(c.dos) > .2 else (218, 224, 236)
    franja = uno if grande else (56, 98, 174)
    franja2 = dos if grande else (228, 186, 66)
    arriba, abajo, morro = 22 if grande else 14, 428, 1534
    medio = (arriba + abajo) / 2
    casco = [(0, arriba), (morro - 346, arriba)] + [
        (morro - 346 + 346 * math.sin(a), medio - (medio - arriba) * math.cos(a) ** .8)
        for a in (i * math.pi / 40 for i in range(1, 20))
    ]
    casco += [(morro, medio + 20)] + [
        (morro - 346 + 346 * math.cos(a), medio + 20 + (abajo - medio - 20) * math.sin(a) ** .8)
        for a in (i * math.pi / 40 for i in range(1, 20))
    ]
    casco += [(morro - 346, abajo), (0, abajo)]

    piel = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        u = (y - arriba) / (abajo - arriba)
        tono = _mix(196, 255, _01(u / .28)) if u < .28 else _mix(255, 172, _01((u - .28) / .72))
        color = (tono * .92, tono * _mix(.90, .82, u), tono * _mix(.99, .94, u))
        if u > .74:
            color = [v * _mix(1, .6, (u - .74) / .26) for v in franja]
        elif u > .69:
            color = franja2
        pygame.draw.line(piel, [round(max(0, min(255, v))) for v in color], (0, y), (w, y))
    mascara = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(mascara, (255, 255, 255, 255), casco)
    piel.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    s.blit(piel, (0, 0))

    # uniones de chapa y ventanillas
    for x in (214, 500, 894, 1174):
        pygame.draw.line(s, (176, 184, 204), (x, arriba + 4), (x, abajo - 4), 2)
    paso_v = 74 if grande else 58
    for x in range(30, 1306, paso_v):
        if 720 < x < 868 or 992 < x < 1114:                     # espacio para puerta y escudo
            continue
        an_v, al_v = (32, 38) if grande else (26, 38)
        pygame.draw.rect(s, TINTA, (x - an_v // 2, 178, an_v, al_v), border_radius=12)
        vidrio = (255, 228, 154) if (grande or ruido(x) > .45) else (98, 138, 198)
        pygame.draw.rect(s, vidrio, (x - an_v // 2 + 4, 182, an_v - 8, al_v - 8), border_radius=8)

    # cabina de mando con reflejo
    pygame.draw.polygon(s, TINTA, [(1354, 118), (1446, 142), (1488, 198), (1360, 198)])
    pygame.draw.polygon(s, (86, 130, 194), [(1362, 126), (1440, 148), (1474, 190), (1366, 190)])
    pygame.draw.polygon(s, (176, 210, 246), [(1366, 128), (1398, 138), (1382, 190), (1368, 190)])

    # nombre del club (jet privado) o línea regional (club de barrio)
    letrero = club.nombre.upper() if grande else "VUELO REGIONAL"
    color_txt = uno if grande else (42, 66, 126)
    M.texto(s, letrero, (666, 124), 76, 'titulo', color_txt, 'midright', 540, 26)
    pygame.draw.lines(s, TINTA, False, casco, 7)
    return s


def _fuselaje_puerta_lado(c: Toma, club: Any, grande: bool) -> pygame.Surface:
    """Tramo delantero del avión en el plano 3 con la puerta abierta justo sobre los escalones (920 × 440)."""
    w, h = 920, 440
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    uno = _color_club(c)
    dos = c.dos if Y._luz(c.dos) > .2 else (218, 224, 236)
    franja = uno if grande else (56, 98, 174)
    franja2 = dos if grande else (228, 186, 66)
    arriba, abajo, morro = 24, 412, 874
    medio = (arriba + abajo) / 2
    casco = [(0, arriba), (morro - 260, arriba)] + [
        (morro - 260 + 260 * math.sin(a), medio - (medio - arriba) * math.cos(a) ** .8)
        for a in (i * math.pi / 32 for i in range(1, 16))
    ]
    casco += [(morro, medio + 18)] + [
        (morro - 260 + 260 * math.cos(a), medio + 18 + (abajo - medio - 18) * math.sin(a) ** .8)
        for a in (i * math.pi / 32 for i in range(1, 16))
    ]
    casco += [(morro - 260, abajo), (0, abajo)]

    piel = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(h):
        u = (y - arriba) / (abajo - arriba)
        tono = _mix(198, 255, _01(u / .28)) if u < .28 else _mix(255, 174, _01((u - .28) / .72))
        color = (tono * .92, tono * _mix(.90, .82, u), tono * _mix(.99, .94, u))
        if u > .74:
            color = [v * _mix(1, .6, (u - .74) / .26) for v in franja]
        elif u > .69:
            color = franja2
        pygame.draw.line(piel, [round(max(0, min(255, v))) for v in color], (0, y), (w, y))
    mascara = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(mascara, (255, 255, 255, 255), casco)
    piel.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    s.blit(piel, (0, 0))

    # ventanillas de la cabina trasera
    for x in (88, 170, 252, 334):
        pygame.draw.rect(s, TINTA, (x - 16, 152, 32, 42), border_radius=12)
        pygame.draw.rect(s, (255, 228, 154) if grande else (104, 146, 206), (x - 11, 157, 22, 32), border_radius=8)

    # puerta delantera abierta conectada al arranque superior de la escalera (local x ≈ 440..570)
    pygame.draw.rect(s, TINTA, (446, 114, 128, 254), border_radius=14)
    pygame.draw.rect(s, (255, 226, 146), (454, 122, 112, 238), border_radius=10)
    pygame.draw.rect(s, (255, 246, 214), (470, 136, 80, 224), border_radius=6)
    # hoja de la puerta corrida a un lado
    pygame.draw.rect(s, TINTA, (578, 114, 110, 250), border_radius=12)
    pygame.draw.rect(s, (236, 240, 250), (585, 121, 96, 236), border_radius=8)
    pygame.draw.rect(s, TINTA, (614, 166, 38, 52), border_radius=8)
    pygame.draw.rect(s, (104, 154, 216), (619, 171, 28, 42), border_radius=5)

    # cabina de los pilotos en el morro
    pygame.draw.polygon(s, TINTA, [(714, 114), (798, 136), (836, 192), (722, 192)])
    pygame.draw.polygon(s, (86, 130, 194), [(722, 122), (792, 142), (822, 184), (728, 184)])
    pygame.draw.polygon(s, (176, 210, 246), [(728, 124), (754, 134), (742, 184), (730, 184)])

    # escudo junto a la puerta
    esc = U.V.insignia(club, 94 if grande else 66)
    s.blit(esc, esc.get_rect(center=(394, 224)))
    pygame.draw.lines(s, TINTA, False, casco, 8)

    # el resto del avión hacia la cola: la misma chapa, con sus uniones y ventanillas
    todo = pygame.Surface((w + COLA_X, h), pygame.SRCALPHA)
    todo.blit(pygame.transform.scale(s.subsurface((8, 0, 40, h)), (COLA_X + 8, h)), (0, 0))
    todo.blit(s, (COLA_X + 8, 0), (8, 0, w - 8, h))
    for x in range(COLA_X + 6, 0, -82):
        if (COLA_X + 6 - x) // 82 % 4 == 3:
            pygame.draw.line(todo, (176, 184, 204), (x, arriba + 6), (x, abajo - 6), 2)
            continue
        pygame.draw.rect(todo, TINTA, (x - 16, 152, 32, 42), border_radius=12)
        pygame.draw.rect(todo, (255, 228, 154) if grande else (104, 146, 206), (x - 11, 157, 22, 32), border_radius=8)
    return todo


def _escalera_frente(c: Toma, grande: bool) -> pygame.Surface:
    """Escalera de frente (640 × 470 escalada ×1,5 -> mismo tamaño en el mundo, más rápida)."""
    w, h, piso = 640, 470, 460
    k = 1 / 1.5
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    uno = _color_club(c)
    a_y = lambda alto: round(piso - alto * k)
    for i in range(BAJADA):
        (h0, m0, _s), (h1, m1, _s1) = _escalon(i / BAJADA), _escalon((i + 1) / BAJADA)
        m0, m1 = m0 * k, m1 * k
        huella = (h0 - h1) * .42
        pygame.draw.polygon(s, (232, 236, 248), [(w / 2 - m0, a_y(h0)), (w / 2 + m0, a_y(h0)), (w / 2 + m1, a_y(h0 - huella)), (w / 2 - m1, a_y(h0 - huella))])
        pygame.draw.rect(s, (148, 156, 184), (w / 2 - m1, a_y(h0 - huella), m1 * 2, a_y(h1) - a_y(h0 - huella) + 1))
        if grande:
            q0, q1 = m0 * .52, m1 * .52
            pygame.draw.polygon(s, uno, [(w / 2 - q0, a_y(h0)), (w / 2 + q0, a_y(h0)), (w / 2 + q1, a_y(h0 - huella)), (w / 2 - q1, a_y(h0 - huella))])
            pygame.draw.rect(s, [round(v * .66) for v in uno], (w / 2 - q1, a_y(h0 - huella), q1 * 2, a_y(h1) - a_y(h0 - huella) + 1))
        pygame.draw.line(s, TINTA, (w / 2 - m1, a_y(h1)), (w / 2 + m1, a_y(h1)), 3)
    for lado in (-1, 1):
        tubo = [(w / 2 + lado * (_escalon(i / 12)[1] + 8) * k, a_y(_escalon(i / 12)[0] + 150 * _escalon(i / 12)[2])) for i in range(13)]
        for i, (x, y) in enumerate(tubo):
            if i % 3 == 0:
                pygame.draw.line(s, TINTA, (x, y), (x, a_y(_escalon(i / 12)[0])), 8)
                pygame.draw.line(s, (240, 244, 252), (x, y), (x, a_y(_escalon(i / 12)[0])), 3)
        pygame.draw.lines(s, TINTA, False, tubo, 14)
        pygame.draw.lines(s, (255, 208, 60) if grande else (206, 212, 226), False, tubo, 7)
    return s


def _escalera_tierra(c: Toma, grande: bool) -> pygame.Surface:
    """Los últimos escalones vistos de costado (plano 3) con huellas exactas para que los pies pisen de verdad."""
    w, h = 580, 460
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    uno = _color_club(c)
    piso = h - 18
    ox = -20
    x_ini, y_ini = ESC_X0 - 70 + ox, piso - ESC_H0 - 52
    x_fin = 470 + ox
    pygame.draw.polygon(s, (124, 132, 160), [(x_ini, y_ini + 28), (x_fin, piso - 24), (x_fin, piso), (x_ini, piso)])
    pygame.draw.polygon(s, TINTA, [(x_ini, y_ini + 28), (x_fin, piso - 24), (x_fin, piso), (x_ini, piso)], 6)
    for i in range(-1, PASOS_FIN):
        sx = ESC_X0 + i * PASO_X + ox - 32
        sy = piso - (PASOS_FIN - i) * PASO_Y
        pygame.draw.rect(s, (226, 232, 246), (sx, sy, PASO_X + 10, 14))
        pygame.draw.rect(s, (154, 162, 188), (sx, sy + 14, PASO_X + 10, PASO_Y - 12))
        if grande:
            pygame.draw.rect(s, uno, (sx + 6, sy, PASO_X - 4, 10))
        pygame.draw.rect(s, TINTA, (sx, sy, PASO_X + 10, PASO_Y + 2), 4)
    p0 = (ESC_X0 - 72 + ox, piso - ESC_H0 - 170)
    p1 = (464 + ox, piso - 134)
    for i in range(5):
        u = i / 4
        px, py = _mix(p0[0], p1[0], u), _mix(p0[1], p1[1], u)
        base_y = _mix(piso - ESC_H0 - 30, piso, u)
        pygame.draw.line(s, TINTA, (px, py), (px, base_y), 10)
        pygame.draw.line(s, (236, 240, 250), (px, py), (px, base_y), 4)
    pygame.draw.line(s, TINTA, p0, p1, 18)
    pygame.draw.line(s, (255, 208, 60) if grande else (210, 216, 230), p0, p1, 8)
    return s


def _silueta_gradual(c: Toma, p: Any, pose: dict, x: float, sube: float, s: float, fuerza: float) -> None:
    """Pinta al jugador oscurecido a contraluz según `fuerza` (1 = silueta negra, 0 = color normal)."""
    if c.s is None:
        c.muneco(p, pose, x, sube, False, s, principal=False)
        return
    hoja, real = capa(('hoja siluetas',), lambda: pygame.Surface((W, H), pygame.SRCALPHA)), c.s
    hoja.fill((0, 0, 0, 0))
    c.s = hoja
    try:
        c.muneco(p, pose, x, sube, False, s, principal=False)
    finally:
        c.s = real
    k = round(255 - 228 * _01(fuerza))
    hoja.fill((k, k, min(255, k + 18)), special_flags=pygame.BLEND_RGB_MULT)
    c.s.blit(hoja, (0, 0))


def _baja_un_escalon(base: dict, f: float, idx: int) -> dict:
    """Pose para bajar un escalón pisando de verdad: un pie apoya firme y el otro se levanta y baja."""
    alza = math.sin(math.pi * _01(f))
    n = 1 + idx % 2
    otro = 2 if n == 1 else 1
    return {
        **base,
        'to': 8,
        'ca': 10,
        f'm{n}': base[f'm{n}'] + 30 * alza,
        f'r{n}': base[f'r{n}'] + 52 * alza,
        f'm{otro}': base[f'm{otro}'] - 6 * alza,
        f'r{otro}': max(0, base[f'r{otro}'] + 10 * alza),
        'altura': 4 * alza,
    }


def _pancarta_con_palos(c: Toma, x: float, y: float, texto: str, ancho: float, fase: float = 0) -> None:
    """Pancarta sostenida en alto con dos palos hacia el público (nunca queda flotando ni escondida)."""
    if c.s is not None:
        g = max(3, round(8 * c.z))
        for lado in (-1, 1):
            px = x + lado * (ancho * .38)
            pygame.draw.line(c.s, TINTA, c.m(px, y + 10), c.m(px, SUELO + 160), g + 4)
            pygame.draw.line(c.s, (176, 124, 78), c.m(px, y + 10), c.m(px, SUELO + 160), g)
    U.pancarta(c, x, y, texto, ancho, fase)


# ════════════════════════════════════════════════════════════ plano 1: aterrizaje
def _plano_aterrizaje(e: Any, c: Toma, t: float, luz: str, grande: bool, viene_de: str) -> None:
    """0 a 2,3 s: el avión desciende en perspectiva, despliega ruedas, toca con humo y golpe de cámara."""
    c.cam((0, 420, 566, .52), (TOCA, 640, 608, .56), (CORTE1, 860, 616, .60), golpes=((TOCA, 16),))
    _pintar_cielo(c, luz, grande, .28)

    # descenso real en perspectiva: llega chico y alto desde la izquierda, crece y levanta nariz al tocar
    k = _01(t / TOCA)
    if t < TOCA:
        x = _mix(-420, 560, k ** .92)
        s = _mix(.24, .92, k ** 1.15)
        alto = 620 * (1 - k) ** 1.72
        giro = _mix(-3.5, 9.5, _suave(_01((k - .32) / .68)))
    else:
        u = _frena(_01((t - TOCA) / (CORTE1 - TOCA + 420)))
        x = 560 + 780 * u
        s = _mix(.92, 1.08, u)
        alto = 0.0
        giro = 9.5 * (1 - _suave(_01((t - TOCA) / 360)))

    y_pista = SUELO - 16
    y_avion = y_pista - 132 * s - alto

    # sombra en la pista que se junta con las ruedas al tocar
    c.sombra(x, 420 * s, alto)

    # avión con colores y escudo del club
    U.avion_estrella(c, e.club, x, y_avion, s, giro, privado=grande, tren=True)

    # focos de aterrizaje y baliza roja intermitente en la cola
    foco = .88 if luz != 'dia' else .42
    c.luz(x + 480 * s, y_avion + 18 * s, 440 * s, (240, 232, 186), foco + .12 * math.sin(t / 55))
    c.luz(x - 510 * s, y_avion - 220 * s, 96 * s, (255, 58, 54), float(int(t / 150) % 2))

    # humo blanco denso al contacto de las ruedas con el asfalto
    if t >= TOCA:
        c.humo(450, y_pista, (244, 242, 250), TOCA, 9, 210, 110)
        c.humo(550, y_pista, (222, 222, 238), TOCA + 60, 8, 180, 96)
        c.humo(680, y_pista, (236, 236, 246), TOCA + 180, 6, 140, 82)
        c.chispas(520, y_pista, TOCA, 14, .75, (244, 246, 252), 480, math.pi * .8, 420)

    # líneas de velocidad manga durante el descenso y el toque
    vel = tramo(t, 360, 420) * (1 - tramo(t, TOCA + 260, 520)) * .78
    if vel > .04:
        c.velocidad(vel, PAPEL if luz != 'dia' else (246, 250, 255))

    if grande:
        c.publico(814, 1.35, 1.15, 12, 1)
    c.tono(CIELOS[luz][7])
    c.titular(180, viene_de, hasta=CORTE1 - 150)


# ════════════════════════════════════════════════════════════ plano 2: la puerta
def _plano_puerta(e: Any, c: Toma, t: float, luz: str, grande: bool, agarra) -> None:
    """2,3 a 5 s: fuselaje de cerca, puerta que se abre con luz, silueta -> gafas y maleta, hinchas y fotógrafos."""
    c.cam(
        (CORTE1, 640, 1004, .92),
        (REVELA - 120, 640, 996, .95),
        (REVELA + 620, 640, 774, .66, _frena),
        (CORTE2, 640, 756, .63),
        golpes=((ABRE + 360, 7), (REVELA + 40, 9)),
    )
    _pintar_cielo(c, luz, grande, .35)

    # fuselaje de cerca (cacheado a 1600×460 y escalado ×1,875) con escudo del club
    fus = c.capa(('fuselaje_fichaje_v2', c.uno, c.dos, e.club.nombre, grande), lambda: _fuselaje_llegada(c, e.club, grande))
    c.imagen(fus, 600, SUELO - 300, 1.875, 0, 'midbottom')
    c.imagen(U.insignia(c, e.club, 240), 1085, SUELO - 745, .78 if grande else .46)

    # puerta corrediza y luz interior cálida
    abre = tramo(t, ABRE, 440)
    if c.s is not None:
        c.poli([(540, SUELO - 875), (740, SUELO - 875), (740, SUELO - PUERTA), (540, SUELO - PUERTA)], (255, 224, 142), 9)
        c.poli([(572, SUELO - 852), (708, SUELO - 852), (708, SUELO - PUERTA), (572, SUELO - PUERTA)], (255, 248, 218))
        x0 = 540 + 216 * abre
        c.poli([(x0, SUELO - 875), (x0 + 200, SUELO - 875), (x0 + 200, SUELO - PUERTA), (x0, SUELO - PUERTA)], (236, 240, 250), 9)
        c.poli([(x0 + 72, SUELO - 800), (x0 + 128, SUELO - 800), (x0 + 128, SUELO - 720), (x0 + 72, SUELO - 720)], (104, 154, 216), 6)

    brillo_puerta = abre * (1 - .35 * tramo(t, REVELA + 200, 600))
    c.luz(640, SUELO - 690, 480, (186, 146, 72), brillo_puerta)
    c.luz(640, SUELO - 460, 340, (150, 118, 56), brillo_puerta * .65)

    # escalera de frente
    esc_img = c.capa(('escalera_frente_v2', _color_club(c), grande), lambda: _escalera_frente(c, grande))
    c.imagen(esc_img, 640, SUELO + 12, 1.5, 0, 'midbottom')

    # el fichaje se asoma: primero silueta a contraluz, luego a color con gafas y maleta
    if t >= ASOMA:
        u_baja = tramo(t, 4460, 540, lambda v: v) * .18
        u_esc = .02 + u_baja
        h_p, _m, s_p = _escalon(u_esc)
        pose_base = serie(
            (ASOMA, CARGA_MALETA),
            (REVELA - 120, CARGA_MALETA),
            (REVELA + 180, _saluda_maleta, _rebote),
            (4440, _saluda_maleta),
            (4620, CARGA_MALETA),
        )(t)
        pose_p = _baja(pose_base, u_esc, u_baja > 0)
        fuerza_sil = 1.0 - tramo(t, REVELA - 100, 300)
        if fuerza_sil > .05:
            _silueta_gradual(c, e.p, pose_p, 640, h_p, s_p, fuerza_sil)
        else:
            c.actor(e.p, pose_p, 640, h_p, False, s_p, sombra=False, principal=True)
            U.gafas_sol(c, e.p, pose_p, 640, h_p, False, s_p)
            mx, my = c.parte(e.p, pose_p, 'mano1', 640, False, h_p, s_p)
            U.maleta(c, mx - 6 * s_p, my + 124 * s_p, .74 * s_p, 4 * math.sin(t / 320), lujo=grande)
            agarra(c, e.p, pose_p, 640, h_p, False, s_p, (1,))

    # recibimiento abajo: multitud + bengalas + fotógrafos + pancarta (grande) o dos hinchas (barrio)
    uno = _color_club(c)
    cartel = f"¡LLEGÓ {e.apellido.upper()}!"
    sube_cartel = tramo(t, REVELA - 60, 480, _rebote)
    if grande:
        for i, bx in enumerate((110, 1170)):
            c.humo(bx, SUELO - 20, uno if i == 0 else ORO, CORTE1 - 1200 + i * 240, 7, 620, 140)
            c.luz(bx, SUELO - 50, 160, uno if i == 0 else ORO, .65 + .2 * math.sin(t / 130 + i))
        for lado in (-1, 1):
            sube_b = tramo(t, ABRE + 260 + 120 * lado, 460, _rebote)
            c.bandera(640 + lado * 660, SUELO + 140 - 220 * sube_b, 270, -lado * 12 + 10 * math.sin(t / 270 + lado), lado, 1.55)
        # hinchas detrás y fotógrafos visibles al frente; pancarta en alto a la izquierda sobre el público
        c.publico(788, 1.32, 1.18, 20, 1)
        U.fotografos(c, 756, 1.42, 1.18, n=6, desde=CORTE1)
        if sube_cartel > .02:
            _pancarta_con_palos(c, 160, SUELO - 150 - 155 * sube_cartel, cartel, 520)
        c.flashes(16, 420, 660, 420)
    else:
        c.humo(1160, SUELO - 10, uno, CORTE1 - 900, 5, 420, 100)
        if sube_cartel > .02:
            # pancarta en alto sobre las manos alzadas del hincha izquierdo para no taparlo
            _pancarta_con_palos(c, 210, SUELO - 595 - 45 * sube_cartel, cartel, 500)
        for i, hx in enumerate((210, 1070)):
            q = _hincha(e, i)
            p_h = c.actor(q, cambia(REVELA, respira('pose' if i == 0 else 'puno', i), fiesta(i, 48)), hx, 16, i == 1, .82, principal=False)
            if i == 1:
                mx, my = c.parte(q, p_h, 'mano1', hx, True, 16, .82)
                c.bandera(mx, my, 210, -10 + 10 * math.sin(t / 290), i, .85)
        c.flashes(5, 450, 650, 740)
        U.fotografos(c, 766, 1.15, 1.05, n=1, desde=CORTE1)

    c.destello(CORTE1, 280, (255, 246, 214), .85)
    c.destello(REVELA + 20, 260, PAPEL, .55)
    c.tono(CIELOS[luz][7])


# ════════════════════════════════════════════════════════════ plano 3: el saludo
def _plano_saludo(e: Any, c: Toma, t: float, luz: str, grande: bool, agarra, _camiseta, _dorsal, _final_fichaje) -> None:
    """5 a 8,5 s: baja los últimos escalones pisándolos, saluda al DT, levanta la camiseta con dorsal, confeti y cinta."""
    cabe_camiseta = (ALZA - 280, 9e9, 850)
    c.cam(
        (CORTE2, 470, 660, .70),
        (PISA, 610, 672, .74),
        (ALZA - 120, 635, 674, .74),
        (ALZA + 620, 640, 636, .56, _frena),
        (8500, 640, 632, .55),
        golpes=((SALUDO + 20, 8), (ALZA + 40, 16)),
        sitio=CINTA,
        cabe=cabe_camiseta,
    )
    _pintar_cielo(c, luz, grande, .30)

    # tramo delantero del avión con su puerta abierta justo sobre el arranque de los escalones
    fus_lado = c.capa(('fuselaje_lado_v3', c.uno, c.dos, e.club.nombre, grande), lambda: _fuselaje_puerta_lado(c, e.club, grande))
    c.imagen(fus_lado, -285 - COLA_X, SUELO - 220, 1.0, 0, 'bottomleft')
    esc_t = c.capa(('escalera_tierra_fichaje', _color_club(c), grande), lambda: _escalera_tierra(c, grande))
    c.imagen(esc_t, 20, SUELO + 16, 1.0, 0, 'bottomleft')

    # rayos dorados cuando levanta la camiseta
    if t > ALZA:
        c.rayos(610, 220, (124, 96, 44), 18, tramo(t, ALZA, 300) * .72)

    # público en la pista al fondo a la derecha (sin estorbar al DT) + pancarta en alto sobre sus cabezas
    cartel = f"¡LLEGÓ {e.apellido.upper()}!"
    uno = _color_club(c)
    if grande:
        for i, bx in enumerate((20, 1280)):
            c.humo(bx, SUELO + 10, uno if i == 0 else ORO, CORTE2 - 900 + i * 220, 6, 540, 130)
        y_valla = c.m(0, SUELO - 42)[1]
        c.publico(y_valla, .82, .76, 16 if t > ALZA else 8, 1, detras=False)
        for bx, f_b in ((1110, 0), (1320, 1.4)):
            c.bandera(bx, SUELO - 120, 220, -10 + 10 * math.sin(t / 280 + f_b), f_b, .9)
        _pancarta_con_palos(c, 1235, SUELO - 535, cartel, 460, fase=.8)
    else:
        # palos y pancarta bien arriba de las manos alzadas de los dos hinchas fieles
        _pancarta_con_palos(c, 1185, SUELO - 660, cartel, 450, fase=.8)
        for i, hx in enumerate((1105, 1250)):
            q = _hincha(e, i)
            p_h = c.actor(q, cambia(ALZA, respira('pose' if i == 0 else 'puno', i), fiesta(i, 48)), hx, 28, True, .84, principal=False)
            if i == 1:
                mx, my = c.parte(q, p_h, 'mano1', hx, True, 28, .84)
                c.bandera(mx, my, 200, -10 + 10 * math.sin(t / 290), i, .82)

    # ── el DT espera a la derecha, saluda / entrega bufanda y luego aplaude sin tapar la pancarta
    x_dt_sal = 790
    x_dt_fin = 860
    if t < SALUDO + 320:
        x_dt = _mix(820, x_dt_sal, tramo(t, CORTE2 + 300, 620))
        pose_dt = serie(
            (CORTE2, _aplaude_dt),
            (SALUDO - 240, _aplaude_dt),
            (SALUDO, 'da_la_mano', _rebote),
            (SALUDO + 320, 'da_la_mano'),
        )
    else:
        camina_dt, x_dt_fn = anda(SALUDO + 320, ALZA + 180, x_dt_sal, x_dt_fin, serie(
            (ALZA + 180, _aplaude_dt),
            (ALZA + 700, 'brazos', _rebote),
            (ALZA + 1600, _aplaude_dt),
            (9e6, _aplaude_dt),
        ))
        x_dt = x_dt_fn(t)
        pose_dt = camina_dt
    dt_p = c.actor(e.dt, pose_dt, x_dt, 0, True)

    # ── el jugador baja los últimos 4 escalones pisando cada huella, deja la maleta y levanta la camiseta
    if t < PISA:
        u = _01((t - CORTE2) / (PISA - CORTE2))
        k = u * PASOS_FIN
        idx = min(PASOS_FIN - 1, int(k))
        f = k - idx
        x_p = _mix(ESC_X0 + idx * PASO_X, ESC_X0 + (idx + 1) * PASO_X, _suave(f))
        h_p = _mix((PASOS_FIN - idx) * PASO_Y, (PASOS_FIN - idx - 1) * PASO_Y, _acelera(f))
        s_p = _mix(.93, 1.0, u)
        pose_p = _baja_un_escalon(CARGA_MALETA, f, idx)
        c.actor(e.p, pose_p, x_p, h_p, False, s_p, sombra=False)
        U.gafas_sol(c, e.p, pose_p, x_p, h_p, False, s_p)
        mx, my = c.parte(e.p, pose_p, 'mano1', x_p, False, h_p, s_p)
        U.maleta(c, mx - 4 * s_p, my + 120 * s_p, .76 * s_p, 5 * math.sin(f * math.pi), lujo=grande)
        agarra(c, e.p, pose_p, x_p, h_p, False, s_p, (1,))
    else:
        # maleta apoyada en el suelo junto a la escalera con su sombra
        u_deja = tramo(t, PISA, 220, _frena)
        c.sombra(432, 60 * max(.4, u_deja))
        U.maleta(c, _mix(460, 432, u_deja), SUELO + 4, .78, 0, lujo=grande, ancla='midbottom')

        # camina hasta el DT, choca la mano / recibe bufanda y luego levanta la camiseta en el centro
        x_sal, x_alza = 532, 600
        if t < SALUDO - 40:
            cam_p, xp_fn = anda(PISA, SALUDO - 40, 470, x_sal, 'parado')
            x_p, f_pose = xp_fn(t), cam_p
        else:
            x_p = _mix(x_sal, x_alza, tramo(t, SALUDO + 300, 320))
            f_pose = serie(
                (SALUDO - 40, 'parado'),
                (SALUDO, 'da_la_mano', _rebote),
                (SALUDO + 300, 'da_la_mano'),
                (ALZA - 150, AGACHA),
                (ALZA + 140, 'alza', _rebote),
                (ALZA + 1200, {**POSES['alza'], 'ca': -14}),
                (9e6, 'alza'),
            )
        q_p = f_pose(t)
        mx, my = c.manos(e.p, q_p, x_p)
        arriba = tramo(t, ALZA - 140, 260)

        # la camiseta con apellido y dorsal agarrada sobre la cabeza sin tapar la cara
        if t >= ALZA - 140 and arriba >= .45:
            _camiseta(c, e, mx, my - 98, .58 * min(1.0, .6 + .4 * arriba), 2.4 * math.sin(t / 300), e.apellido.upper(), _dorsal(e))

        c.actor(e.p, f_pose, x_p)

        # gafas puestas hasta el saludo; al levantar la camiseta luce la cara completa
        if t < SALUDO + 320:
            U.gafas_sol(c, e.p, q_p, x_p)

        # bufanda del club que entrega el DT en el saludo
        if SALUDO - 120 <= t <= SALUDO + 340:
            buf = U.bufanda_club(c, e.club)
            if buf is not None:
                a = c.parte(e.p, q_p, 'mano2', x_p)
                b = c.parte(e.dt, dt_p, 'mano2', x_dt, True)
                c.imagen(buf, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 10, .46, 5 * math.sin(t / 180))

        if SALUDO + 300 < t < ALZA - 20 and arriba < .45:
            _camiseta(c, e, mx, my + 44, .48 * tramo(t, SALUDO + 300, 160), 0, e.apellido.upper(), _dorsal(e))

        # chispa manga en el apretón de manos
        c.golpe(660, 396, t - SALUDO - 10, 96)

    # estallido de confeti y flashes; el primer plano baja suavemente cuando entra la cinta final
    baja_frente = 180 * tramo(t, CINTA - 160, 380)
    if grande:
        c.canon(ALZA + 30, 40, 640, 1, 70)
        c.canon(ALZA + 70, 1240, 640, -1, 70)
        c.flashes(16, 40, 380, 460)
        if baja_frente < 175:
            U.fotografos(c, 804 + baja_frente, 1.25, 1.04, n=6)
    else:
        c.canon(ALZA + 40, 980, 640, -1, 42)
        c.flashes(6, 80, 380, 760)
        if baja_frente < 175:
            U.fotografos(c, 814 + baja_frente, 1.15, 1.0, n=1)

    c.confeti(ALZA, 130 if grande else 65)
    c.destello(CORTE2, 220, (255, 246, 214), .55)
    c.destello(ALZA + 30, 360, (255, 248, 224), .8)
    c.tono(CIELOS[luz][7])

    # apellido grande y cierre con _final_fichaje (como fich_estadio)
    c.estampa(e.apellido.upper(), (W // 2, 560), ALZA + 180, 122, 2.5, hasta=CINTA - 140)
    _final_fichaje(e, c, CINTA)


# ════════════════════════════════════════════════════════════ entrada de la escena
def fich_aeropuerto(e: Any, c: Toma, t: float, *, agarra, _camiseta, _dorsal, _viene_de, _final_fichaje) -> None:
    """La llegada del fichaje estrella en avión en tres planos (8,5 s)."""
    try:
        grande = _es_grande(e)
        luz = _momento_dia(e)
        if t < CORTE1:
            _plano_aterrizaje(e, c, t, luz, grande, _viene_de(e))
        elif t < CORTE2:
            _plano_puerta(e, c, t, luz, grande, agarra)
        else:
            _plano_saludo(e, c, t, luz, grande, agarra, _camiseta, _dorsal, _final_fichaje)
    except Exception as ex:
        # respaldo de continuidad: si falla un detalle, pinta el cierre seguro con el protagonista
        logger.error(f"momentos_avion: fallo en cuadro t={t}: {ex}", exc_info=True)
        c.cam((0, 640, 650, .62), sitio=CINTA)
        _pintar_cielo(c, 'tarde', True, .2)
        c.actor(e.p, 'alza', 640)
        _final_fichaje(e, c, 0)
