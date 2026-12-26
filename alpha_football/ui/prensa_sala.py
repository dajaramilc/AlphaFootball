# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA SALA DE PRENSA
La escena de la rueda: tu técnico (y el jugador, si está) en la mesa, el tablero con las marcas del club y los tres
periodistas en primer plano. Aquí solo se dibuja; las teclas y las tarjetas están en prensa_overlay.py.

- dibujar(screen, estado, ov, t, quieto, …): un cuadro de la escena dentro de R_ESCENA.
- PERIODISTAS: la cara, la ropa y el color fijos de cada medio.
"""
from __future__ import annotations

import logging
import math
from dataclasses import replace

import pygame

from alpha_football import identidad, patrocinios, prensa, tecnico
from alpha_football.ciudad import talla_estadio
from alpha_football.ui import esqueleto as E, fondos, gol_animado as G, logos_marcas, manga as M, marioneta, muneco as Y, personajes as PJ, vineta_viva as VV, vinetas as V
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.muneco import ruido

logger = logging.getLogger(__name__)

R_ESCENA = pygame.Rect(20, 62, 1240, 408)
R_DENTRO = R_ESCENA.inflate(-6, -6)
W, H = R_DENTRO.size
MESA = (668, 312)                       # donde empieza la mesa y a qué altura está su tabla
TABLERO = {'': pygame.Rect(640, -8, 610, 330), 'm': pygame.Rect(690, 14, 500, 280), 'p': pygame.Rect(716, 26, 440, 240)}
IMPRESO = {'m': (226, 0, 786, 278), 'p': (250, 72, 710, 292)}
MICROS = {'p': 1, 'm': 4, '': 9}
PUBLICO = {'p': (), 'm': ((214, 400, .40), (424, 398, .40)),        # los demás periodistas, de espaldas: (x, piso, escala)
           '': ((14, 384, .36), (118, 378, .36), (222, 384, .37), (322, 378, .36), (424, 384, .37), (520, 378, .36), (610, 386, .37))}

_RASGOS = {**tecnico.rasgos_de(tecnico.de_fabrica('Prensa')), 'barba': 'no', 'anos': 0, 'extras': (), 'orejas': 'normales', 'ajuste': (0, 0, 0),
           'mandibula': 'normal', 'ojos': 'normales'}
PERIODISTAS = {
    'serio': {'x': 112, 'color': (38, 72, 128), 'tinta': M.PAPEL, 'ropa': ((58, 84, 130), M.PAPEL, True), 'rasgos': {
        'pelo': 'mono', 'color': 'negro', 'extras': ('gafas', 'aretes'), 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'seria', 'boca': 'seria',
        'cuerpo': 'delgado', 'piel': 1, 'cara': 'normal', 'nariz': 'fina', 'talla': 'media'}},
    'sensacionalista': {'x': 326, 'color': (250, 204, 21), 'tinta': M.TINTA, 'ropa': ((196, 30, 40), (255, 214, 0), True), 'rasgos': {
        'pelo': 'engominado', 'color': 'negro', 'barba': 'manubrio', 'labios': 'normales', 'cejas': 'tupidas', 'mirada': 'risuena', 'boca': 'risa',
        'cuerpo': 'fuerte', 'piel': 2, 'cara': 'normal', 'nariz': 'larga', 'talla': 'media'}},
    'aficion': {'x': 540, 'color': (20, 104, 62), 'tinta': M.PAPEL, 'ropa': ((24, 120, 70), M.PAPEL, False), 'rasgos': {
        'pelo': 'melena_rizada', 'color': 'castano', 'extras': ('aretes', 'vincha'), 'labios': 'gruesos', 'cejas': 'finas', 'mirada': 'risuena',
        'boca': 'sonrisa', 'cuerpo': 'normal', 'piel': 3, 'cara': 'normal', 'nariz': 'fina', 'talla': 'media'}},
}
PISO, ESCALA = 672, .74                 # los tres están sentados: solo se les ve medio cuerpo

ANOTA = E._pose(pies=(-44, 46, 2), gi=30, ca=12, mano1=(20, -96, 1), mano2=(58, -92, -1), manos=('puño', 'abierta'), delante=True)
ANOTA2 = {**ANOTA, 'ca': 17, 'b2': ANOTA['b2'] + 5}
PIDE = E._pose(pies=(-44, 46, 2), gi=24, ca=-4, bo=.7, a2=1, mano2=(132, -286, 1), manos=('suelta', 'índice'))      # la mano al lado de la cara: el globo no la tapa
PIDE2 = {**PIDE, 'to': 3, 'ca': 3, 'bo': .1, 'b2': PIDE['b2'] - 6}
APLAUDE = E._pose(pies=(-44, 46, 2), gi=20, ca=-4, bo=.6, mano1=(10, -150, 1), mano2=(26, -150, -1), manos=('abierta', 'abierta'), delante=True)
APLAUDE2 = E._pose(pies=(-44, 46, 2), gi=20, ca=2, bo=.8, mano1=(-14, -150, 1), mano2=(56, -150, -1), manos=('abierta', 'abierta'), delante=True)
PECHO = E._pose(pies=(-44, 46, 2), gi=18, ca=6, mano1=(6, -115, 1), manos=('abierta', 'suelta'))
OIDO = E._pose(pies=(-44, 46, 2), gi=20, ca=8, mano1=(20, -120, 1), mano2=(40, -124, -1), manos=('puño', 'puño'), delante=True)
# tono: (una pose, la otra, cada cuánto va y viene, boca, mirada)
GESTOS = {
    'motivador': (G.ALZA_PUNO, G.BAJA_PUNO, 300, 'sonrisa', 'fiera'), 'provocador': (POSES['senala'], {**POSES['senala'], 'to': 9, 'ca': 9, 'bo': .3}, 380, 'media', 'fiera'),
    'humilde': (PECHO, {**PECHO, 'ca': 14, 'bo': .4}, 900, 'media', 'tranquila'), 'agresivo': (POSES['puño'], {**POSES['tarjeta'], 'bo': 1}, 260, 'dientes', 'fiera'),
    'ironico': (POSES['protesta'], {**POSES['protesta'], 'ca': -8, 'bo': .2}, 620, 'sonrisa', 'risuena'),
    'diplomatico': ({**OIDO, 'bo': .5}, {**OIDO, 'ca': 2, 'bo': 0}, 760, 'media', 'tranquila'),
    'elogioso': (APLAUDE, APLAUDE2, 230, 'sonrisa', 'risuena'), 'evasivo': (POSES['cruzado'], {**POSES['cruzado'], 'ca': -14}, 1300, 'seria', 'tranquila')}
OYE = (OIDO, {**OIDO, 'ca': 13, 'to': 3}, 1200, None, None)


# ════════════════════════════════════════════════════════════ quién sale
def con_cara(p: Y.Persona, boca, mirada) -> Y.Persona:
    """La misma persona con otro gesto (clave aparte: sus piezas se guardan por clave)."""
    if not boca:
        return p
    return replace(p, rasgos={**p.rasgos, 'boca': boca, 'mirada': mirada}, clave=p.clave + (boca, mirada))


def asientos_de(n: int) -> tuple:
    return (962,) if n == 1 else (850, 1090)


def periodista(medio: str) -> Y.Persona:
    q = PERIODISTAS[medio]
    uno, dos, traje = q['ropa']
    ropa = {'uno': uno, 'dos': dos, 'diseno': 'liso', 'pantalon': (40, 40, 40), 'medias': (40, 40, 40), 'guantes': False, 'guante': False, 'traje': traje}
    return Y.Persona({**_RASGOS, **q['rasgos']}, ropa, None, ('periodista', medio))


def _mesa(estado: dict, ov: dict) -> list:
    """[Persona] de la mesa: el primero es el que contesta."""
    j, mi = prensa.orador(estado, ov), estado.get('mi_equipo')
    dt = V.tecnico(estado)
    if j is None or ov.get('habla') not in ('jugador', 'dos'):
        return [dt]
    dorsal = getattr(j, 'dorsal', 0) or identidad.dorsales(mi).get(getattr(j, 'id', None), '')
    jugador = V.persona(j, identidad.de(mi), dorsal, estado)
    return [jugador] if ov['habla'] == 'jugador' else [dt, jugador]


def _pose_periodista(medio: str, pregunta: bool, gusto, t: float) -> dict:
    """`gusto`: None mientras no hay respuesta; después, cuánto cambió su trato (los demás, 0)."""
    t += {'serio': 0, 'sensacionalista': 410, 'aficion': 830}[medio]
    if gusto is None:
        return VV._vaiven(PIDE, PIDE2, t, 420) if pregunta else VV._vaiven(ANOTA, ANOTA2, t, 700)
    if gusto > 0:
        return VV._vaiven(APLAUDE, APLAUDE2, t, 240) if medio != 'serio' else VV._vaiven(ANOTA, {**ANOTA2, 'ca': 2}, t, 260)
    if gusto < 0:
        return VV._vaiven(POSES['cruzado'], {**POSES['cruzado'], 'ca': 10}, t, 1100) if medio != 'aficion' else VV._vaiven(POSES['protesta'], POSES['cruzado'], t, 1000)
    return VV._vaiven(ANOTA, ANOTA2, t, 330)


def _cara_periodista(medio: str, gusto) -> tuple:
    return ('sonrisa', 'risuena') if (gusto or 0) > 0 else ('dientes', 'fiera') if (gusto or 0) < 0 else (None, None)


# ════════════════════════════════════════════════════════════ lo que no se mueve
def marcas(estado: dict) -> list:
    """Las marcas que de verdad patrocinan al club, sin repetir."""
    try:
        cs = patrocinios.datos(estado)['contratos'] if estado.get('mi_equipo') is not None else {}
        return list(dict.fromkeys(str(c['marca']) for c in cs.values() if c))
    except Exception as e:
        logger.error(f"prensa: no se pudieron leer las marcas del club: {e}")
        return []


def _tablero(s, talla: str, cuales: list, equipo) -> None:
    r = TABLERO[talla]
    if talla == 'p':                                       # una lona colgada de una cuerda, con pinzas y una arruga
        pygame.draw.lines(s, M.TINTA, False, [(r.x - 90, r.y - 24), (r.x, r.y - 2), (r.right, r.y - 4), (r.right + 90, r.y - 22)], 3)
        borde = [(r.x, r.y), (r.right, r.y - 4), (r.right - 8, r.bottom), (r.centerx, r.bottom + 9), (r.x + 6, r.bottom - 6)]
        M.poligono(s, borde, M.PAPEL)
        pygame.draw.polygon(s, M.TINTA, borde, 4)
    else:
        pygame.draw.rect(s, M.PAPEL, r)
        pygame.draw.rect(s, M.TINTA, r, 5)
    columnas, filas = {'': (6, 5), 'm': (5, 4), 'p': (4, 3)}[talla]
    ancho, alto, n = r.width / columnas, r.height / filas, 0
    for k in range(filas):
        for i in range(columnas):
            c = (round(r.x + ancho * (i + .5)), round(r.y + alto * (k + .5)))
            if (i + k) % 2 or not cuales:
                M.insignia(s, equipo, c, round(alto * .7))
            else:
                img = logos_marcas.logo(cuales[n % len(cuales)], round(ancho * .84), round(alto * .62))
                s.blit(img, img.get_rect(center=c))
                n += 1
    if talla == 'p':
        for x in range(r.x + 20, r.right, 100):
            pygame.draw.rect(s, M.TINTA, (x - 6, r.y - 13, 12, 24))
            pygame.draw.rect(s, (222, 180, 110), (x - 4, r.y - 11, 8, 20))
        for x in (r.x + 130, r.x + 300):
            pygame.draw.lines(s, M.PISTA, False, [(x, r.y + 8), (x + 9, r.y + 90), (x - 4, r.bottom - 14)], 3)


def _de_espaldas(n: int, z: float) -> pygame.Surface:
    """Un colega cualquiera, visto por detrás y en sombra."""
    p = V._de_traje(PJ.rasgos(type('Colega', (), {'id': f'colega {n}', 'nombre_completo': f'colega {n}'})()))
    k = z * 1.6
    c = Y.Tinta((round(760 * k), round(900 * k)), (k, 0, 0, k, 380 * k, 860 * k))
    q = POSES['parado']
    h, talla = Y.huesos({**q, 'x': 0}, Y._talla(p)), Y._talla(p)
    with c.con(0, h['cadera'][1] - Y.PISO, 0, talla * Y.ALTO):
        Y.figura(c, p, q, espalda=True, testa=lambda c2: PJ.nuca(c2, p.rasgos))
    c.s.fill((150, 150, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return pygame.transform.smoothscale(Y.filo(c.s, 4, (235, 235, 235)), (round(760 * z), round(900 * z)))


def _fondo(talla: str, cuales: list, equipo) -> pygame.Surface:
    s = pygame.Surface((W, H))
    s.fill((150, 150, 150))
    with fondos.estadio(talla):
        ancho = 1860 if talla != 'p' else 1700
        x0, y0, z = 960 - ancho * .51, {'': -190, 'm': -120, 'p': -150}[talla], ancho / 960
        fondos.poner(s, 'sala_prensa', (x0, y0, ancho, ancho * .625), (0, 50))
    if talla in IMPRESO:                                   # el tablero pintado en el fondo se borra: va el de tu club
        a, b, c, d = IMPRESO[talla]
        pared = pygame.Rect(x0 + a * z, y0 + b * z, (c - a) * z, (d - b) * z)
        pygame.draw.rect(s, (186, 186, 186), pared)
        M.trama(s, pared.clip(s.get_rect()), paso=7, color=(140, 140, 140))
    sombra = pygame.Surface(TABLERO[talla].inflate(14, 14).size, pygame.SRCALPHA)
    sombra.fill((0, 0, 0, 90))
    s.blit(sombra, TABLERO[talla].move(2, 4))
    _tablero(s, talla, cuales, equipo)
    for i, (x, y, z) in enumerate(PUBLICO[talla]):
        img = _de_espaldas(i, z)
        s.blit(img, (x - img.get_width() // 2, y + 170 - round(860 * z)))
    return s


def fondo(talla: str, club: str, cuales: list, equipo) -> pygame.Surface:
    return M.capa(('prensa fondo', talla, club, tuple(cuales)), lambda: _fondo(talla, cuales, equipo))


def _micro(s, x: int, y: int, alto: int, giro: float, cubo, z: float = 1.0) -> None:
    px, py = x + math.sin(giro) * alto, y - math.cos(giro) * alto
    pygame.draw.line(s, M.TINTA, (x, y), (px, py), round(9 * z))
    pygame.draw.line(s, (110, 110, 110), (x, y), (px, py), round(3 * z))
    if cubo:
        q = pygame.Rect(0, 0, round(24 * z), round(20 * z))
        q.center = (px, py + 8)
        pygame.draw.rect(s, M.TINTA, q.inflate(6, 6))
        pygame.draw.rect(s, cubo, q)
    pygame.draw.ellipse(s, M.PAPEL, pygame.Rect(0, 0, round(32 * z), round(38 * z)).move(px - 16 * z, py - 32 * z))
    pygame.draw.ellipse(s, M.TINTA, pygame.Rect(0, 0, round(27 * z), round(33 * z)).move(px - 13.5 * z, py - 29 * z))
    for k in range(3):
        pygame.draw.line(s, (140, 140, 140), (px - 9 * z, py - (20 - k * 7) * z), (px + 9 * z, py - (22 - k * 7) * z), 1)


def _mesa_puesta(talla: str, club: str, nombres: tuple, equipo) -> pygame.Surface:
    """La mesa con su mantel, los micrófonos, el agua y los letreros con el nombre de cada uno."""
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    x, y = MESA
    ficha = identidad.de(equipo or club)
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])
    pygame.draw.rect(s, M.TINTA, (x - 4, y - 6, W - x + 20, H - y + 20))
    pygame.draw.rect(s, uno, (x + 6, y + 14, W - x, H))
    for i in range(12):                                    # los pliegues del mantel
        a = x + 30 + i * 52
        pygame.draw.line(s, tuple(round(v * .62) for v in uno), (a, y + 18), (a - 6 + i % 3 * 5, H), 4)
    pygame.draw.rect(s, M.PAPEL if talla != 'p' else (222, 196, 150), (x, y, W - x + 10, 12))
    pygame.draw.rect(s, dos, (x + 6, y + 16, W, 5))
    asientos = asientos_de(len(nombres))
    for cx, nombre in zip(asientos, nombres):
        q = pygame.Rect(cx - 104, y + 34, 208, 34)
        pygame.draw.rect(s, M.TINTA, q.inflate(6, 6))
        pygame.draw.rect(s, M.PAPEL, q)
        M.texto(s, nombre, q.center, 20, 'negrita', ancla='center', ancho=q.width - 12, minimo=14)
    cubos = (PERIODISTAS['serio']['color'], (196, 30, 40), PERIODISTAS['aficion']['color'], uno, (250, 204, 21))
    n = MICROS[talla]
    for i in range(n):
        d = i - (n - 1) / 2
        abre = 27 if n > 4 else 40
        for cx in asientos if n > 4 else (sum(asientos) // len(asientos),):
            if len(asientos) == 2 and n > 4 and i % 2:
                continue
            _micro(s, round(cx + d * abre), y + 4, 24 + (i * 7) % 14, -d * .07 if n > 1 else -.18, cubos[i % 5] if talla != 'p' else None, .82 if n > 4 else 1.05)
    for bx in ((x + 62, W - 40) if talla != 'p' else (x + 90,)):          # el agua
        pygame.draw.rect(s, M.TINTA, (bx - 12, y - 48, 24, 52), border_radius=6)
        pygame.draw.rect(s, (206, 226, 238), (bx - 9, y - 45, 18, 46), border_radius=4)
        pygame.draw.rect(s, uno, (bx - 9, y - 30, 18, 15))
        pygame.draw.rect(s, M.TINTA, (bx - 6, y - 60, 12, 13))
    return s


def _sombra(foco: int) -> pygame.Surface:
    """La sala a media luz con un claro redondo; se corre hasta quien tiene la palabra."""
    s = pygame.Surface((160, 34), pygame.SRCALPHA)
    for x in range(160):
        for y in range(34):
            d = math.hypot((x - 80) / 13, (y - 21) / 22)
            s.set_at((x, y), (0, 0, 0, round(foco * max(0, min(1, (d - .75) / .9)))))
    return pygame.transform.smoothscale(s, (W * 2, H))


def _haz() -> pygame.Surface:
    s = pygame.Surface((90, 102), pygame.SRCALPHA)
    for k in range(6):
        q, c = 1 - k * .13, pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(c, (255, 250, 225, 9), [(45 - 7 * q, 0), (45 + 7 * q, 0), (45 + 42 * q, 102), (45 - 42 * q, 102)])
        s.blit(c, (0, 0))
    return pygame.transform.smoothscale(s, (360, H))


# ════════════════════════════════════════════════════════════ lo que se mueve
def _utileria(screen, medio: str, p: Y.Persona, pose: dict, x: float, colores: tuple, pide: bool) -> None:
    """Libreta, grabadora o bufanda: lo que distingue a cada uno también de lejos."""
    h = marioneta.de(p).huesos(pose, x, PISO, ESCALA)
    if medio == 'aficion':                                # la bufanda de tu club
        cx, cy = h['cuello']
        uno, dos = colores
        for k in range(7):
            a = [(cx - 48 + k * 14, cy + 4 + abs(k - 3) * -3), (cx - 34 + k * 14, cy + 4 + abs(k - 2) * -3), (cx - 34 + k * 14, cy + 26 + abs(k - 2) * -3), (cx - 48 + k * 14, cy + 26 + abs(k - 3) * -3)]
            pygame.draw.polygon(screen, uno if k % 2 else dos, a)
        pygame.draw.lines(screen, M.TINTA, False, [(cx - 48, cy - 5), (cx, cy + 5), (cx + 50, cy - 5)], 3)
        pygame.draw.lines(screen, M.TINTA, False, [(cx - 48, cy + 17), (cx, cy + 27), (cx + 50, cy + 17)], 3)
        for k in range(4):
            q = pygame.Rect(cx + 20, cy + 20 + k * 15, 24, 15)
            pygame.draw.rect(screen, uno if k % 2 else dos, q)
        pygame.draw.rect(screen, M.TINTA, (cx + 20, cy + 20, 24, 60), 3)
    if pide and medio != 'sensacionalista':
        return
    mx, my = h['mano1'] if pide or medio == 'sensacionalista' else h['mano2']
    if medio == 'sensacionalista':                        # un micrófono amarillo, siempre
        pygame.draw.line(screen, M.TINTA, (mx, my + 16), (mx + 9, my - 26), 13)
        pygame.draw.circle(screen, M.TINTA, (mx + 11, my - 36), 17)
        pygame.draw.circle(screen, PERIODISTAS[medio]['color'], (mx + 11, my - 36), 13)
    elif medio == 'serio':
        q = [(mx - 34, my - 26), (mx + 26, my - 36), (mx + 34, my + 14), (mx - 26, my + 24)]
        M.poligono(screen, q, M.PAPEL)
        pygame.draw.polygon(screen, M.TINTA, q, 4)
        for k in range(3):
            pygame.draw.line(screen, M.GRIS, (mx - 22 + k * 2, my - 14 + k * 11), (mx + 18 + k * 2, my - 21 + k * 11), 2)


def _destellos(screen, t: float) -> None:
    """Las cámaras, justo después de la respuesta: estrellas chicas repartidas, nunca un fogonazo de pantalla."""
    for i in range(9):
        k = (t - 60 - i * 130) / 210
        if 0 < k < 1:
            x, y, r = 40 + ruido(i + 3) * 590, 190 + ruido(i + 21) * 70, 44 * math.sin(math.pi * k)
            for largo, ancho in ((r, r * .16), (r * .62, r * .2)):
                giro = 0 if largo == r else math.pi / 4
                for a in range(4):
                    b = giro + a * math.pi / 2
                    M.poligono(screen, [(x + math.cos(b) * largo, y + math.sin(b) * largo), (x - math.sin(b) * ancho, y + math.cos(b) * ancho),
                                        (x + math.sin(b) * ancho, y - math.cos(b) * ancho)], M.PAPEL)


def _personajes(estado: dict, ov: dict, medio: str, resp, gusto) -> tuple:
    """((persona, x) de la mesa, gesto del que contesta, {medio: persona})."""
    gesto = GESTOS.get((resp or {}).get('tono'), OYE) if resp else OYE
    mesa = _mesa(estado, ov)
    asientos = asientos_de(len(mesa))
    mesa = [(con_cara(p, *(gesto[3:] if i == 0 else (None, None))), x) for i, (p, x) in enumerate(zip(mesa, asientos))]
    return mesa, gesto, {k: con_cara(periodista(k), *_cara_periodista(k, gusto if k == medio else None)) for k in PERIODISTAS}


def _actuar(mesa: list, gesto: tuple, gente: dict, medio: str, resp, gusto):
    """Todas las poses de la escena, para pintar las piezas antes de mostrarlas."""
    def f(c, t):
        for i, (p, _x) in enumerate(mesa):
            q = gesto if i == 0 else OYE
            c.muneco(p, VV._vaiven(*q[:2], t, q[2]), 0, espejo=True)
        for k, p in gente.items():
            c.muneco(p, _pose_periodista(k, k == medio, (gusto if k == medio else 0) if resp else None, t), 0)
    return f


_viva: dict = {}                        # la última escena que ya tenía todas sus piezas: se sigue viendo mientras se pinta la otra


def _escena(estado, ov, medio):
    resp = ov.get('respuesta')
    gusto = ((ov.get('dadas') or [{}])[-1].get('reacciones') or {}).get('medio', 0) if resp else None
    mesa, gesto, gente = _personajes(estado, ov, medio, resp, gusto)
    clave = ('prensa', tuple(p.clave for p, _x in mesa), medio, (resp or {}).get('tono'), (gusto > 0) - (gusto < 0) if resp else None)
    return clave, (mesa, gesto, gente, medio, resp, gusto)


def alistar(estado: dict, ov: dict, medio: str, turno: int = 0) -> bool:
    """Encarga la sala, incluido el público del fondo, sin esperar al taller."""
    equipo = estado.get('mi_equipo')
    club, talla = str(getattr(equipo, 'nombre', '') or ov.get('club', '')), talla_estadio(estado, equipo)
    cuales = marcas(estado)
    fondo_clave = ('prensa fondo', talla, club, tuple(cuales))
    with M._CANDADO:
        fondo_listo = fondo_clave in M._CAPAS
    if not fondo_listo:
        V.encargar(fondo_clave, lambda: fondo(talla, club, cuales, equipo), turno)
    clave, escena = _escena(estado, ov, medio)
    mesa, _gesto, gente, *_ = escena
    # Las piezas pueden haber salido de la memoria desde la última rueda.
    with marioneta._CANDADO:
        if not all((p.clave, espejo) in marioneta._GUARDADAS
                   for p, espejo in [(p, True) for p, _x in mesa] + [(p, False) for p in gente.values()]):
            VV._LISTAS.discard(clave)
    lista = VV.alistar(clave, _actuar(*escena), 2800, turno)
    return fondo_listo and lista


def dibujar(screen, estado: dict, ov: dict, medio: str, t: float, quieto: bool) -> None:
    """La sala completa. `medio`: quién pregunta; `t`: milisegundos desde que apareció esta pregunta o esta respuesta."""
    r, equipo = R_DENTRO, estado.get('mi_equipo')
    M.vineta(screen, R_ESCENA)
    club, talla = str(getattr(equipo, 'nombre', '') or ov.get('club', '')), talla_estadio(estado, equipo)
    resp = ov.get('respuesta')
    cuales = marcas(estado)
    s = screen.subsurface(r)
    s.blit(fondo(talla, club, cuales, equipo), (0, 0))
    clave, escena = _escena(estado, ov, medio)
    rueda = (ov.get('clave'), ov.get('fase'))
    if clave in VV._LISTAS or VV.alistar(clave, _actuar(*escena), 2800):
        _viva.clear()
        _viva[rueda] = escena
    ahora = _viva.get(rueda)
    ms = 500 if quieto else t
    if ahora:
        mesa_v, gesto_v, *_resto = ahora
        for i, (p, x) in reversed(list(enumerate(mesa_v))):
            q = gesto_v if i == 0 else OYE
            callado = not quieto and (i > 0 or not resp)      # al que solo escucha le basta moverse de a ratos
            marioneta.de(p, True).dibujar(s, VV._vaiven(q[0], q[1], ms, q[2]), x, 584, .70, turno=(clave, i, int(ms // 90)) if callado else None)
    letreros = nombres(estado, ov)
    s.blit(M.capa(('prensa mesa', talla, club, letreros), lambda: _mesa_puesta(talla, club, letreros, equipo)), (0, 0))
    if ahora:
        _mesa_v, _gesto_v, gente_v, medio_v, resp_v, gusto_v = ahora
        ficha = identidad.de(equipo or club)
        colores = (tuple(ficha['principal']), tuple(ficha['secundario']))
        for k, p in gente_v.items():
            pide = k == medio_v and not resp_v
            pose = _pose_periodista(k, k == medio_v, (gusto_v if k == medio_v else 0) if resp_v else None, ms)
            x = PERIODISTAS[k]['x']
            marioneta.de(p).dibujar(s, pose, x, PISO, ESCALA, turno=None if k == medio_v or quieto else (clave, int(ms // 90)))
            _utileria(s, k, p, pose, x, colores, pide)
    _luces(s, medio, resp, t, quieto)
    if resp and not quieto:
        _destellos(s, t)


def _luces(s, medio: str, resp, t: float, quieto: bool) -> None:
    """La luz viaja hasta quien habla: el periodista mientras pregunta, la mesa cuando contestas."""
    aqui, desde = PERIODISTAS[medio]['x'], MESA[0] + 280
    if resp:
        aqui, desde = desde, aqui
    u = 1.0 if quieto else min(1.0, t / 380)
    x = round(desde + (aqui - desde) * (1 - (1 - u) ** 3))
    s.blit(M.capa(('prensa sombra',), lambda: _sombra(92)), (x - W, 0))
    s.blit(M.capa(('prensa haz',), _haz), (x - 180, 0))


def nombres(estado: dict, ov: dict) -> tuple:
    dt, orador = str(estado.get('dt_nombre') or "Tu técnico"), str(ov.get('orador') or '')
    if ov.get('habla') == 'jugador' and orador:
        return (orador,)
    return (dt, orador) if ov.get('habla') == 'dos' and orador else (dt,)
