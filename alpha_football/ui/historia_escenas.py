# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — ESCENAS DE LAS HISTORIAS
Las composiciones propias de las viñetas (960 × 600, como las láminas) y con qué cara sale cada personaje.
Van centradas para que se puedan recortar en vertical: lo importante queda entre x=330 y x=630.
"""
from __future__ import annotations

import pygame

from alpha_football.ciudad import talla_estadio
from alpha_football.ui import dos_tintas as D
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import fondos
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui.laminas import NOCHE, PAPEL, TINTA, TRAMA, _aura, _cielo, _escenario, _estadio, _haz, _orla, _rayos, _sombra

# fondo pintado → (velo, zoom)
FONDOS = {'oficina': ((0, 40), 1.1), 'vestuario': ((0, 55), 1.1), 'calle': ((0, 45), 1.1), 'callejon': ((0, 70), 1.1),
          'tunel': ((0, 40), 1.1), 'banquillo': ((0, 40), 1.1), 'sala_prensa': ((0, 45), 1.1),
          'tribuna_noche': ((0, 60), 1.15)}
ROPA_CALLE = {'uno': (168, 168, 168), 'dos': (96, 96, 96), 'diseno': 'liso', 'pantalon': (64, 64, 64),
              'medias': (120, 120, 120), 'guantes': False, 'traje': False}


def persona(estado: dict, elenco: dict, rol: str, club: str) -> F.Persona:
    """La cara de ese papel: tú, el presidente, un jugador tuyo, el DT rival o un personaje de la historia."""
    if rol == 'yo':
        return L.dt_de(estado)
    ficha = (elenco or {}).get(rol)
    if rol == 'presi' or not ficha:
        return L.presidente(estado)
    if ficha.get('club'):
        return F.persona(ficha, ficha['club'], traje=True)
    traje = bool(ficha.get('traje'))
    p = F.persona(ficha, club, traje=traje)
    if not ficha.get('real') and int(ficha.get('edad') or 0) >= 56 and p.rasgos['color'] != 'cano':
        p.rasgos = dict(p.rasgos, color='cano')              # a los veteranos inventados se les nota la edad
        p.clave = (tuple(p.rasgos.values()), *p.clave[1:])
    if not ficha.get('real') and not traje:      # todavía no es de ningún equipo: ropa de calle, sin número
        p = F.Persona(p.rasgos, dict(ROPA_CALLE), '', p.nombre, p.club, (p.clave[0], 'calle'))
    return p


def _fondo(c, nombre: str, n: int) -> None:
    velo, zoom = FONDOS.get(nombre, ((0, 50), 1.1))
    if not _escenario(c, nombre, velo, zoom, .5, .5):
        _cielo(c, (120, 120, 120))


def _duo(c, fondo, a, b, n):
    """Los dos de cuerpo entero, frente a frente."""
    _fondo(c, fondo, n)
    _haz(c, 480, -60, 480, 600, 300, 55)
    _aura(c, 480, 260, 340, 110)
    for p, x, espejo, pose in ((a, 372, False, 'muestra'), (b, 590, True, ('jarra', 'cruzado', 'parado')[n % 3])):
        _sombra(c, x, 590, 90)
        F.cuerpo(c, x, 390, 1.45, p, pose, espejo=espejo, boca=1 if not espejo else 0)
    _orla(c, 120)
    return 480, 270


def _cara(c, fondo, a, b, n):
    """Plano corto: dos bustos cruzados."""
    _fondo(c, fondo, n)
    _rayos(c, 480, 230, (190, 190, 190), 26, 260, n, .5)
    _aura(c, 480, 250, 360, 120)
    F.busto(c, 392, 220, 1.12, a, giro=-2, boca=1)
    F.busto(c, 580, 276, 1.18, b, True, giro=2)
    _orla(c, 130)
    return 480, 270


def _solo(c, fondo, a, b, n):
    _fondo(c, fondo, n)
    _haz(c, 480, -60, 480, 600, 250, 90)
    _aura(c, 480, 250, 320, 140)
    _sombra(c, 480, 590, 120)
    F.cuerpo(c, 480, 380, 1.55, a, ('jarra', 'cruzado', 'parado')[n % 3])
    _orla(c, 130)
    return 480, 270


def _tierra(c, a, b, n):
    """La cancha de tierra del barrio: casas, dos piedras por arco y el balón."""
    _cielo(c, (232, 232, 232))
    for i, (x, w, h) in enumerate(((20, 130, 120), (150, 90, 170), (240, 160, 100), (400, 110, 150), (510, 150, 110),
                                   (660, 100, 180), (760, 180, 130))):
        c.mancha([(x, 340 - h), (x + w / 2, 340 - h - 28), (x + w, 340 - h), (x + w, 340), (x, 340)],
                 (168, 168, 168) if i % 2 else (196, 196, 196), 5)
        for k in range(2):
            c.caja(x + 16 + k * (w - 56), 340 - h + 24, 24, 26, (70, 70, 70), 3)
    c.linea((0, 70), (960, 110), 3, TINTA)                                        # los cables
    c.linea((0, 100), (960, 70), 3, TINTA)
    c.mancha([(0, 336), (960, 336), (960, 640), (0, 640)], (150, 150, 150), 6)
    for i in range(130):
        x, y = (i * 191 + n * 37) % 960, 350 + (i * 83) % 250
        c.elipse(x, y, 3 + i % 3, 2 + i % 2, (100, 100, 100), 0)
    for x in (340, 640):
        c.mancha([(x - 30, 500), (x - 14, 470), (x + 20, 476), (x + 32, 502)], (84, 84, 84), 5)
    _sombra(c, 480, 580, 100)
    F.cuerpo(c, 470, 396, 1.45, a, 'domina')
    F.balon(c, 586, 522, 30, 20)
    _orla(c, 90)
    return 480, 270


def _carta(c, a, b, n):
    """La carta sobre la mesa: estrellas, un guayo con alas y quien la escribió."""
    _cielo(c, (60, 60, 60))
    _haz(c, 480, -80, 480, 600, 340, 90)
    F.busto(c, 560, 150, .92, a, giro=6, boca=2)
    with c.en(450, 388, -6):
        c.mancha([(-170, -168), (172, -174), (180, 196), (-164, 200)], PAPEL, 7)
        for i, ancho in enumerate((230, 260, 200, 245, 150)):
            c.pincel([(-130, -90 + i * 36), (-130 + ancho * .5, -95 + i * 36), (-130 + ancho, -88 + i * 36)], 6, (80, 80, 80))
        for x, y, r in ((-124, -134, 22), (110, -138, 16), (130, 40, 24)):
            F.estrella(c, x, y, r, TINTA, 0, x)
        c.mancha([(-60, 128), (10, 124), (44, 148), (78, 154), (76, 176), (-62, 176)], (40, 40, 40), 5)
        for k in (0, 1, 2):
            c.pincel([(-62, 132 + k * 8), (-92 - k * 6, 112 + k * 14), (-124 + k * 8, 116 + k * 20)], 7, TINTA)
    _orla(c, 150)
    return 480, 300


def _banderin(c, a, b, n):
    """El banderín torcido del córner y alguien que mira."""
    if not _escenario(c, 'tribuna_noche', (0, 80), 1.2, .5, .7):
        _estadio(c, n)
    c.mancha([(0, 450), (960, 420), (960, 640), (0, 640)], (172, 172, 172), 6)
    c.linea((0, 520), (600, 500), 10, PAPEL)
    c.linea((600, 500), (660, 640), 10, PAPEL)
    _rayos(c, 560, 200, PAPEL, 30, 110, n, .7)
    c.tubo([(590, 506), (556, 180)], [9, 8], (30, 30, 30), 6)
    c.mancha([(556, 182), (686, 196), (640, 232), (696, 276), (566, 278)], PAPEL, 8)
    F.estrella(c, 610, 232, 24, TINTA, 0, 9)
    _sombra(c, 380, 580, 90)
    F.cuerpo(c, 378, 402, 1.3, a, 'senala')
    _orla(c, 130)
    return 480, 280


def _caja(c, a, b, n):
    """El maletín abierto que brilla, y su dueño detrás."""
    if not _escenario(c, 'oficina', (0, 120), 1.15):
        _cielo(c, (70, 70, 70))
    F.busto(c, 480, 176, 1.05, a, boca=2)
    _rayos(c, 480, 404, PAPEL, 30, 120, n, .8)
    c.mancha([(-10, 480), (970, 480), (970, 640), (-10, 640)], (42, 42, 42), 0)
    c.mancha([(318, 388), (642, 388), (618, 300), (342, 300)], (30, 30, 30), 7)
    c.mancha([(300, 392), (660, 392), (660, 500), (300, 500)], (64, 64, 64), 8)
    c.mancha([(330, 392), (630, 392), (620, 414), (340, 414)], PAPEL, 4)
    with c.en(480, 370):
        c.mancha([(-34, -56), (34, -56), (38, 30), (-38, 30)], (214, 214, 214), 6)
        c.elipse(0, -56, 36, 9, (150, 150, 150), 4)
        c.texto("?", 0, -10, 56, TINTA)
    _orla(c, 160)
    return 480, 300


# láminas con letrero o con gente en las puntas: en un hueco angosto se muestran enteras, enmarcadas
ANCHAS = {'atajada', 'campeones', 'discusion', 'firma', 'gol', 'pizarra', 'placa', 'ronda', 'salen_del_tunel', 'secreto',
          'vitrina'}


def marco(rect, escena: str) -> tuple[pygame.Rect, bool]:
    """Dónde se pinta la escena dentro de `rect` y si va enmarcada sobre tinta."""
    r = pygame.Rect(rect)
    if escena not in ANCHAS or r.width >= r.height * 1.5:
        return r, False
    ancho = r.width - 16
    dentro = pygame.Rect(0, 0, ancho, round(ancho * .625))
    dentro.center = r.center
    return dentro, True


PROPIAS = {'tierra': _tierra, 'carta': _carta, 'banderin': _banderin, 'caja': _caja}
COMPUESTAS = {'duo': _duo, 'cara': _cara, 'bustos': _cara, 'solo': _solo}


def poner(screen, estado: dict, rect, escena: str, quienes: list, elenco: dict, club: str, n: int = 0,
          borde: int = M.BORDE, color=None, forma: list = None, ms: float = None) -> None:
    """Pinta la viñeta `escena` en `rect` con los personajes `quienes` (guardada: se dibuja una vez). Con `color`, los grises
    toman el de la historia y la gente sale a color; `forma`: el corte de la viñeta, en puntos de `rect`; `ms`: lo que lleva
    en pantalla (entra corriéndose)."""
    L.poner_mi_tecnico(estado)
    personas = [persona(estado, elenco, r, club) for r in quienes] or [L.dt_de(estado)]
    a, b = personas[0], personas[1] if len(personas) > 1 else personas[0]
    tipo, _, fondo = escena.partition(':')

    def pintar(c):
        if tipo in COMPUESTAS:
            return COMPUESTAS[tipo](c, fondo, a, b, n)
        if tipo in PROPIAS:
            return PROPIAS[tipo](c, a, b, n)
        datos = {'mi_dt': bool(quienes) and quienes[0] == 'yo', 'habla': None if quienes[:1] == ['yo'] else 'jugador'}
        return L.ESCENAS.get(tipo, L.ESCENAS['centro'])(c, a, b, n, datos)

    dentro, enmarcada = marco(rect, tipo)
    talla = talla_estadio(estado, estado.get('mi_equipo'))
    clave = ('historia', escena, a.clave, b.clave, n)
    if color is None:
        if enmarcada:
            screen.fill(M.TINTA, rect)
        L.en_pantalla(screen, dentro, clave, pintar, 0 if enmarcada else borde, talla)
        if enmarcada:
            pygame.draw.rect(screen, M.PAPEL, dentro, 3)
        return

    r, color = pygame.Rect(rect), tuple(color)
    corte = tuple(forma or ())

    def crear():
        with D.con_piel(), fondos.estadio(talla):
            s = D.duotono(L.encuadrar(pintar, *dentro.size), color)
        if enmarcada:                                        # sobre rayos del color, con su marco de papel
            hoja = D.rayos(r.size, (r.width // 2, r.height // 2), D.oscuro(color, .1), D.oscuro(color, .3), 22).copy()
            foto = dentro.move(-r.x, -r.y)
            pygame.draw.rect(hoja, M.TINTA, foto.move(8, 10))
            hoja.blit(s, foto)
            pygame.draw.rect(hoja, M.PAPEL, foto, 5)
            pygame.draw.rect(hoja, M.TINTA, foto.inflate(4, 4), 3)
            s = hoja
        if corte:
            return D.recortada(s, list(corte), borde + 1)
        if borde:
            pygame.draw.rect(s, M.TINTA, s.get_rect(), borde)
        return s
    s = M.capa(('a color', r.size, talla, color, corte, borde) + clave, crear)
    if ms is None or ms >= 260:
        screen.blit(s, r)
        return
    k = D.frena(max(0.0, ms) / 260)
    s.set_alpha(round(255 * k))
    screen.blit(s, (r.x + round((1 - k) * 46), r.y))
    s.set_alpha(255)
