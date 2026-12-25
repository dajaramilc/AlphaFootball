# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LOS GRANDES MOMENTOS, EN ESCENA
Cada momento de momentos.py se cuenta en dos o tres actos a pantalla completa con los muñecos animados del juego.
Enter, clic o espacio: siguiente acto · Esc: saltar. El último acto espera a que sigas.
`momentos_screen` (render_lista) guarda todos los que has vivido para volver a verlos.
"""
from __future__ import annotations

import logging
import math
from typing import Any, Optional

import pygame

from alpha_football import identidad, momentos as MO, sonidos
from alpha_football.ui import camiseta as CA, fondos, manga as M, marioneta, muneco as Y, navegacion, vineta_viva as VV
from alpha_football.ui import vinetas as V
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.gol_animado import _01, _acelera, _estrella, _frena, _mix, _papelitos, _rayos, _rebote, _suave, lluvia

logger = logging.getLogger(__name__)
W, H = M.ANCHO, M.ALTO
ruido = Y.ruido
_v: dict = {'id': None}
PISO = 640


# ════════════════════════════════════════════════════════════ piezas
def _fondo(screen, nombre: str, t: float = 0, velo: tuple = (), desde: tuple = (0, 0), hasta: tuple = (0, 0), z0: float = 1.12,
           z1: float = 1.0, dura: float = 6000, arriba: float = .5) -> None:
    """El fondo pintado con la cámara que se mueve despacio (se prepara una vez, algo más grande que la pantalla)."""
    g = 1.16

    def crear():
        img = fondos.abrir(nombre)
        s = pygame.Surface((round(W * g), round(H * g)))
        s.fill((60, 60, 60))
        if img is not None:
            k = max(s.get_width() / img.get_width(), s.get_height() / img.get_height())
            w, h = round(img.get_width() * k) + 1, round(img.get_height() * k) + 1
            fondos.poner(s, nombre, ((s.get_width() - w) // 2, round((s.get_height() - h) * arriba), w, h), velo)
        return s
    s = M.capa(('momento fondo', nombre, velo, arriba), crear)
    u = _suave(_01(t / dura))
    mx, my = (s.get_width() - W) / 2, (s.get_height() - H) / 2
    screen.blit(s, (round(-mx - _mix(desde[0], hasta[0], u) * mx), round(-my - _mix(desde[1], hasta[1], u) * my)))


def _letrero(t: str, px: int, fondo=M.ROJO, letra=M.PAPEL, ancho: int = 1160) -> pygame.Surface:
    def crear():
        p = px
        while p > 40 and M.fuente(p, 'titulo').size(t)[0] > ancho - 90:
            p -= 4
        w, h = M.fuente(p, 'titulo').size(t)
        s = pygame.Surface((w + 96, h + 26), pygame.SRCALPHA)
        q = s.get_rect()
        M.poligono(s, [(28, 0), (q.w - 1, 0), (q.w - 28, q.h - 1), (0, q.h - 1)], M.TINTA)
        M.poligono(s, [(32, 5), (q.w - 8, 5), (q.w - 31, q.h - 6), (7, q.h - 6)], M.PAPEL)
        M.poligono(s, [(38, 11), (q.w - 17, 11), (q.w - 37, q.h - 12), (16, q.h - 12)], fondo)
        M.texto(s, t, (q.centerx, q.centery + 4), p, 'titulo', letra, 'center')
        return s
    return M.capa(('momento letrero', t, px, tuple(fondo), ancho), crear)


def _estampa(screen, img: pygame.Surface, centro: tuple, t: float, desde: float, giro: float = 3) -> bool:
    """Cae sobre la página y la sacude. True desde que tocó."""
    if t < desde:
        return False
    u = _01((t - desde) / 220)
    r = pygame.transform.rotozoom(img, giro, _mix(2.6, 1, _acelera(u)))
    d = 10 * max(0, 1 - (t - desde - 220) / 280) if u >= 1 else 0
    screen.blit(r, r.get_rect(center=(centro[0] + round(math.sin(t * .1) * d), centro[1] + round(math.cos(t * .13) * d))))
    return u >= 1


def _cinta(screen, t: float, desde: float, grande: str, chico: str = '', y: int = 596) -> None:
    """La franja de abajo con lo que pasó."""
    if t < desde:
        return
    dy = round((1 - _rebote(_01((t - desde) / 420))) * 170)
    pygame.draw.rect(screen, M.PAPEL, (0, y - 8 + dy, W, H - y + 180))
    pygame.draw.rect(screen, M.TINTA, (0, y + dy, W, H - y + 180))
    M.texto(screen, grande, (W // 2, y + (40 if chico else 58) + dy), 38, 'titulo', M.PAPEL, 'center', 1160, 20)
    if chico:
        M.texto(screen, chico, (W // 2, y + 80 + dy), 20, 'texto', (214, 214, 214), 'center', 1160, 14)


def _titular(screen, t: float, desde: float, texto: str, x: int = 40, y: int = 44) -> None:
    """Cartela de narrador arriba a la izquierda; las letras salen de a poco."""
    if t < desde:
        return
    n = int((t - desde) / 24)
    w = min(1100, M.fuente(24, 'negrita').size(texto)[0] + 44)
    r = pygame.Rect(x, y, round(w * _frena(_01((t - desde) / 260))), 54)
    pygame.draw.rect(screen, M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 3)
    if r.width > w - 4:
        M.texto(screen, texto[:n], (r.x + 20, r.centery), 24, 'negrita', ancla='midleft', ancho=w - 30, minimo=16)


def _flashes(screen, t: float, cuantos: int = 9, y0: int = 60, y1: int = 420, ritmo: float = 900) -> None:
    """Las cámaras de la tribuna."""
    for i in range(cuantos):
        u = (t / ritmo + ruido(i + 5)) % 1
        if u < .16:
            k = int(t / ritmo + ruido(i + 5))
            x, y = 40 + ruido(i * 7 + k) * (W - 80), y0 + ruido(i * 3 + k + 50) * (y1 - y0)
            _estrella(screen, x, y, 46 * math.sin(u / .16 * math.pi), M.PAPEL, 4, .2 + i)


def _destello(screen, t: float, desde: float, ms: float = 420) -> None:
    u = (t - desde) / ms
    if 0 <= u < 1:
        s = M.capa(('momento blanco',), lambda: pygame.Surface((W, H)))
        s.fill(M.PAPEL)
        s.set_alpha(round(255 * (1 - u) ** 1.6))
        screen.blit(s, (0, 0))


def _copa_img(alto: int = 210) -> pygame.Surface:
    def crear():
        from alpha_football.ui import figuras_tinta as F
        from alpha_football.ui.figuras_tinta import Lienzo
        c = Lienzo((330, 380), (1, 0, 0, 1, 0, 0))
        F.copa(c, 165, 350, 2.05)
        return Y.filo(c.s, 6)
    s = M.capa(('momento copa',), crear)
    return M.capa(('momento copa', alto), lambda: pygame.transform.smoothscale(s, (round(s.get_width() * alto / s.get_height()), alto)))


def _hinchada(screen, ficha: dict, t: float, y: int = 742, escala: float = 1.7, salto: float = 26) -> None:
    """Dos filas de hinchas de espaldas que saltan a destiempo."""
    from alpha_football.ui import figuras_tinta as F
    from alpha_football.ui.figuras_tinta import Lienzo
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])

    def fila(f):
        def crear():
            c = Lienzo((W + 120, 460), (1, 0, 0, 1, 0, 0))
            for i in range(17):
                F.hincha(c, 20 + i * 84 + f * 42, 290, escala * (.92 + ruido(i + f * 40) * .2), uno, dos, i * 5 + f * 31, True, True)
            return c.s
        return M.capa(('momento hinchas', uno, dos, f, escala), crear)
    for f in (0, 1):
        dy = abs(math.sin(t / 300 + f * 1.7)) * salto
        screen.blit(fila(f), (-60, round(y - 290 + f * 44 - dy)))


def _bus(ficha: dict, letrero: str) -> pygame.Surface:
    uno, dos = tuple(ficha['principal']), tuple(ficha['secundario'])

    def crear():
        s = pygame.Surface((1000, 330), pygame.SRCALPHA)
        r = pygame.Rect(10, 10, 980, 268)
        pygame.draw.rect(s, M.TINTA, r, border_radius=18)
        pygame.draw.rect(s, uno, r.inflate(-12, -12), border_radius=13)
        pygame.draw.rect(s, dos, (16, 118, 968, 34))
        pygame.draw.rect(s, M.TINTA, (16, 118, 968, 34), 3)
        pygame.draw.rect(s, M.PAPEL, (4, 4, 992, 20), border_radius=6)
        pygame.draw.rect(s, M.TINTA, (4, 4, 992, 20), 4, border_radius=6)
        claro = sum(uno) > 380
        M.texto(s, letrero, (500, 74), 66, 'titulo', M.TINTA if claro else M.PAPEL, 'center', 900, 30)
        for i in range(6):
            q = pygame.Rect(40 + i * 146, 164, 124, 78)
            pygame.draw.rect(s, (52, 52, 52), q)
            M.poligono(s, [(q.x + 18, q.bottom - 3), (q.x + 60, q.y + 3), (q.x + 88, q.y + 3), (q.x + 46, q.bottom - 3)], (150, 150, 150))
            pygame.draw.rect(s, M.TINTA, q, 5)
        pygame.draw.circle(s, M.PAPEL, (960, 222), 17)
        pygame.draw.circle(s, M.TINTA, (960, 222), 17, 5)
        return s
    return M.capa(('momento bus', uno, dos, letrero), crear)


def _rueda(giro: float) -> pygame.Surface:
    def crear():
        s = pygame.Surface((108, 108), pygame.SRCALPHA)
        pygame.draw.circle(s, M.TINTA, (54, 54), 52)
        pygame.draw.circle(s, (190, 190, 190), (54, 54), 28)
        for i in range(5):
            a = i * math.tau / 5
            pygame.draw.circle(s, M.TINTA, (54 + math.cos(a) * 17, 54 + math.sin(a) * 17), 5)
        return s
    return pygame.transform.rotozoom(M.capa(('momento rueda',), crear), giro % 72, 1)


class Escena:
    """Quién sale y de qué colores: se arma una vez por momento."""

    def __init__(self, estado: dict, m: dict):
        self.estado, self.m, self.t0, self.acto, self.pedida, self.grito = estado, m, None, 0, None, -1
        mi = estado['mi_equipo']
        self.club = mi if mi.nombre == m['club'] else self._buscar(estado, m['club'])
        self.ficha = identidad.de(self.club if self.club is not None else mi)
        eq = self.club or mi
        reparto = V.Reparto(eq, eq, estado)
        self.j = MO.jugador_de(estado, m)
        propios = sorted((x for x in eq.jugadores if x.posicion != 'POR'), key=lambda x: -x.overall)
        if self.j is None:
            self.j = propios[0] if propios else None
        self.p = reparto.de(self.j, 'l')
        self.otros = [reparto.de(x, 'l') for x in propios if x is not self.j and getattr(x, 'apellido', '') != getattr(self.j, 'apellido', '')][:4]
        while len(self.otros) < 4:
            self.otros.append(self.p)
        try:
            self.dt = V.tecnico(estado)
        except Exception:
            self.dt = None
        self.dt = self.dt or self.p
        self.nombre = getattr(self.j, 'nombre_completo', '') or ''
        self.apellido = getattr(self.j, 'apellido', '') or self.nombre
        self.actos = ACTOS[m['tipo']]

    @staticmethod
    def _buscar(estado: dict, nombre: str) -> Any:
        try:
            from alpha_football import competiciones as CP
            return CP.equipo_por_nombre(estado, nombre)
        except Exception as e:
            logger.debug(f"momento: club {nombre}: {e}")
            return None


def _cuadro(screen, zoom: float = .8, piso: int = PISO) -> VV.Cuadro:
    return VV.Cuadro(screen, (0, 0, W, H), (640, 690 - (piso - H / 2) / zoom, zoom))


# ════════════════════════════════════════════════════════════ los actos: (duración, actúan, dibujar)
#  actúan(e, c, t): mueve a los muñecos (sin pantalla solo prepara sus piezas) · dibujar(e, screen, t, actuar): el cuadro
def _brinca(t: float, i: int) -> dict:
    return VV._salta(t + i * 230, 780 + i * 40, POSES[('festejo', 'salto', 'festejo', 'salto')[i % 4]])


ALZA = 1500


def _a_copa(e, c, t):
    for i, x in enumerate((250, 450, 850, 1040)):
        p = _brinca(t, i) if t > ALZA else VV._vaiven(POSES['parado'], {**POSES['parado'], 'ca': 8, 'to': 4}, t + i * 300, 500)
        c.muneco(e.otros[i], p, x, 26, espejo=i > 1)
    abajo = {**POSES['muestra'], 'ca': 16, 'to': 8}
    pose = VV._poses(t, (900, abajo, _suave), (ALZA, POSES['alza'], _rebote))
    if t > ALZA:
        pose = VV._vaiven(POSES['alza'], {**POSES['alza'], 'to': 5, 'ca': -14}, t - ALZA, 520)
    if c.s is not None:
        q, r = c.parte(e.p, pose, 'mano1', 640), c.parte(e.p, pose, 'mano2', 640)
        img = _copa_img(168)
        px, py = c.m((q[0] + r[0]) / 2, (q[1] + r[1]) / 2)
        # con los brazos arriba la copa va detrás de las manos; abajo, delante del pecho
        if t > ALZA - 200:
            screen_y = py + 54
            c.s.blit(img, img.get_rect(midbottom=(round(px), round(screen_y))))
    c.muneco(e.p, pose, 640)
    if c.s is not None and t <= ALZA - 200:
        c.s.blit(img, img.get_rect(center=(round(px), round(py) - 10)))


def _d_copa(e, s, t, actuar):
    _fondo(s, 'bengalas', t, (0, 70), (0, .6), (0, -.4), dura=5000)
    if t > ALZA:
        _rayos(s, W // 2, 250, M.PAPEL, 22, 250, t / 3600, .55, 900)
        _flashes(s, t, 12)
    actuar(_cuadro(s, .68, 610))
    if t > ALZA:
        _papelitos(s, t - ALZA, 130, e.ficha)
    _destello(s, t, ALZA)
    _estampa(s, _letrero("¡CAMPEONES!", 140), (W // 2, 506), t, ALZA + 500)
    _cinta(s, t, ALZA + 1000, e.m.get('nombre') or "¡Es nuestra!", f"{e.m['club']}, temporada {e.m.get('temporada_de', e.m['temporada'])}")


def _x_bus(t: float) -> float:
    return _mix(-1150, 140, _frena(_01(t / 2200))) + math.sin(t / 900) * 10


def _a_bus(e, c, t):
    dx, brinco = _x_bus(t), abs(math.sin(t / 210)) * 5
    gente = [e.otros[0], e.otros[1], e.p, e.dt, e.otros[2], e.otros[3]]
    for i, p in enumerate(gente):
        x = (dx + 110 + i * 156 - W / 2) / c.z + 640
        pose = POSES['alza'] if i == 2 else _brinca(t, i) if i != 3 else VV._vaiven(POSES['brazos'], POSES['euforia'], t, 460)
        if i == 2 and c.s is not None:
            q = c.parte(p, pose, 'mano1', x), c.parte(p, pose, 'mano2', x)
            px, py = c.m((q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2)
            img = _copa_img(100)
            if e.m['tipo'] == 'titulo':
                c.s.blit(img, img.get_rect(midbottom=(round(px), round(py + 36 - brinco))))
        c.muneco(p, pose, x, brinco / c.z, espejo=i > 3)


def _d_bus(e, s, t, actuar):
    _fondo(s, 'calle', t, (255, 40), (.9, 0), (-.9, 0), dura=7000, arriba=.4)
    c = _cuadro(s, .4, 344)
    actuar(c)
    dx, dy = _x_bus(t), abs(math.sin(t / 210)) * 5
    s.blit(_bus(e.ficha, "¡DE PRIMERA!" if e.m['tipo'] == 'ascenso' else "¡CAMPEONES!"), (round(dx), round(318 - dy)))
    for x in (190, 800):
        r = _rueda(-dx * .9 - t / 9)
        s.blit(r, r.get_rect(center=(round(dx + x), 590)))
    _hinchada(s, e.ficha, t, 800, 1.35)
    _papelitos(s, t + 1500, 120, e.ficha)
    _titular(s, t, 900, "Esa noche la ciudad no durmió. El chofer, tampoco.", y=628)


def _a_vitrina(e, c, t):
    c.muneco(e.dt, VV._vaiven(POSES['pose'], {**POSES['pose'], 'ca': -9, 'to': -3}, t, 900), 250)


def _d_vitrina(e, s, t, actuar):
    _fondo(s, 'sala_trofeos', t, (0, 60), (0, .5), (0, -.2))
    k = _01(t / 520)
    img = _copa_img(330)
    y = _mix(-300, 330, _acelera(k)) if k < 1 else 330 - abs(math.sin((t - 520) / 90)) * 26 * max(0, 1 - (t - 520) / 420)
    if t > 520:
        _rayos(s, 640, 300, M.PAPEL, 18, 190, t / 5200, .5, 760)
    q = pygame.Rect(540, 494, 200, 200)                    # el pedestal
    M.poligono(s, [(q.x - 16, q.y), (q.right + 16, q.y), (q.right + 16, q.y + 22), (q.x - 16, q.y + 22)], M.TINTA)
    pygame.draw.rect(s, (70, 70, 70), (q.x, q.y + 22, q.w, q.h))
    pygame.draw.rect(s, (120, 120, 120), (q.x, q.y + 22, 34, q.h))
    pygame.draw.rect(s, M.TINTA, (q.x, q.y + 22, q.w, q.h), 5)
    s.blit(img, img.get_rect(center=(640, round(y))))
    actuar(_cuadro(s, .8, 660))
    m, r = e.m, pygame.Rect(850, 150, 390, 330)
    if t > 800:
        r.x += round((1 - _frena(_01((t - 800) / 360))) * 460)
        M.vineta(s, r)
        M.insignia(s, e.club or e.estado['mi_equipo'], (r.x + 56, r.y + 60), 74)
        M.texto(s, m['club'], (r.x + 106, r.y + 44), 28, 'titulo', ancla='midleft', ancho=r.width - 120, minimo=16)
        M.texto(s, f"Temporada {m.get('temporada_de', m['temporada'])}", (r.x + 106, r.y + 76), 18, 'texto', M.GRIS, 'midleft')
        filas = [("Puntos", m['puntos']), ("Partidos", m['pj']), ("Goles a favor", m['gf']), ("Goles en contra", m['gc'])] if m.get('pj') else \
            [("Jugadores en la foto", len(getattr(e.club, 'jugadores', None) or [])), ("Copas que caben al lado", "Muchas"), ("Resaca", "Dos días")]
        for i, (a, b) in enumerate(filas):
            yy = r.y + 136 + i * 46
            pygame.draw.line(s, M.PISTA, (r.x + 20, yy + 20), (r.right - 20, yy + 20), 2)
            M.texto(s, a, (r.x + 22, yy), 19, 'texto', ancla='midleft')
            cuenta = round(b * _frena(_01((t - 900) / 1100))) if isinstance(b, int) else b
            M.texto(s, cuenta, (r.right - 22, yy), 27, 'negrita', ancla='midright')
    _cinta(s, t, 1300, f"{m.get('nombre') or 'La copa'} ya tiene sitio en la vitrina", "Hay que limpiarla los martes. Eso también es de campeones.")


# ---- ascenso
def _a_ascenso(e, c, t):
    for i, x in enumerate((190, 410, 870, 1090)):
        c.muneco(e.otros[i], _brinca(t, i), x, espejo=i > 1)
    # tu técnico, por los aires
    u = (t % 1500) / 1500
    sube = 60 + 230 * 4 * u * (1 - u)
    c.muneco(e.dt, VV._vaiven(POSES['festejo'], POSES['salto'], t, 750), 640, sube)


def _d_ascenso(e, s, t, actuar):
    _fondo(s, 'bengalas', t, (0, 50), (.5, .4), (-.5, -.2), dura=5200)
    _rayos(s, W // 2, 330, M.PAPEL, 20, 300, t / 4200, .5, 900)
    actuar(_cuadro(s, .66, 600))
    _hinchada(s, e.ficha, t, 850, 1.3)
    _papelitos(s, t, 120, e.ficha)
    _estampa(s, _letrero("¡ASCENSO!", 150), (W // 2, 610), t, 700)


def _d_ascenso_fin(e, s, t, actuar):
    _d_bus(e, s, t, actuar)
    _cinta(s, t, 2400, f"{e.m['club']} es de primera", "Los rivales nuevos ya preguntan dónde queda el estadio.")


# ---- descenso
def _a_descenso(e, c, t):
    c.muneco(e.otros[0], POSES['rodillas'] | {'ca': 26, 'bo': 0}, 250)
    c.muneco(e.otros[1], VV._vaiven(POSES['abatido'], {**POSES['abatido'], 'ca': 38}, t, 1300), 450)
    c.muneco(e.otros[2], VV._vaiven(POSES['lamento'], {**POSES['lamento'], 'to': 11}, t, 1100), 1030, espejo=True)
    c.muneco(e.p, VV._vaiven(POSES['abatido'], {**POSES['abatido'], 'to': 13, 'ca': 36}, t, 1500), 740, espejo=True)


def _d_descenso(e, s, t, actuar):
    _fondo(s, 'estadio_vacio', t, (0, 120), (0, .5), (0, -.5), dura=7000)
    actuar(_cuadro(s, .8))
    lluvia(s, pygame.Rect(0, 0, W, H), t, 110, PISO)
    _titular(s, t, 500, "El pitazo final sonó más fuerte que nunca.")
    _estampa(s, _letrero("A LA SEGUNDA", 130, M.TINTA), (W // 2, 590), t, 2200, -3)


def _a_vuelve(e, c, t):
    c.muneco(e.dt, VV._corre(t, .7) if t < 2100 else VV._poses(t, (2100, VV._corre(2100, .7), _suave), (2600, POSES['puno'], _rebote)), _mix(-120, 640, _01(t / 2100)))


def _d_vuelve(e, s, t, actuar):
    _fondo(s, 'tunel', t, (0, 40), (0, .3), (0, -.3))
    actuar(_cuadro(s, .92, 650))
    _cinta(s, t, 2600, "De aquí también se vuelve", "Y cuando se vuelve, la gente se acuerda de quién se quedó.")


# ---- fichaje
def _a_tunel(e, c, t):
    c.muneco(e.p, VV._corre(t, .72), _mix(-60, 1500, t / 3600))


def _d_tunel(e, s, t, actuar):
    _fondo(s, 'tunel', t, (0, 130), (-.4, 0), (.4, 0), dura=3600)
    capa = M.capa(('momento silueta',), lambda: pygame.Surface((W, H), pygame.SRCALPHA))
    capa.fill((0, 0, 0, 0))
    actuar(_cuadro(capa, .8, 660))
    # a contraluz: solo se le ve la silueta hasta el estadio
    m = pygame.mask.from_surface(capa, 90)
    s.blit(m.to_surface(setcolor=(0, 0, 0, 255), unsetcolor=(0, 0, 0, 0)), (0, 0))
    _flashes(s, t, 7, 120, 380, 700)
    de = str(e.m.get('de') or '')
    _titular(s, t, 300, "Llega sin club y con hambre." if not de or de.startswith('Libre') else f"Hasta ayer jugaba en {de}.")
    if t > 3150:
        _destello(s, 420 - (t - 3150), 0)


MUESTRA = 1500


def _a_presenta(e, c, t):
    if t < MUESTRA:
        pose = VV._vaiven(POSES['pose'], {**POSES['pose'], 'ca': -8}, t, 700)
    elif t < 3300:
        pose = VV._poses(t, (MUESTRA, POSES['pose'], _suave), (MUESTRA + 260, POSES['muestra'], _rebote))
    else:
        pose = VV._vaiven(POSES['puno'], {**POSES['puno'], 'to': -9, 'ca': -14}, t - 3300, 420)
    c.muneco(e.p, pose, 640)
    if c.s is not None and MUESTRA < t < 3300:
        u = _rebote(_01((t - MUESTRA) / 320))
        img = CA.camiseta(e.club or e.estado['mi_equipo'], 250, getattr(e.j, 'dorsal', 0) or None)
        img = pygame.transform.rotozoom(img, 3 * math.sin(t / 300), max(.05, u))
        px, py = c.m(640, 690 - 320)
        c.s.blit(img, img.get_rect(center=(round(px), round(py))))


def _d_presenta(e, s, t, actuar):
    _fondo(s, 'estadio_vacio', t, (255, 40), (0, .8), (0, -.2), dura=5200)
    n = getattr(e.j, 'dorsal', 0) or ''
    if n and t > 200:
        num = M.capa(('momento numero', n, tuple(e.ficha['principal'])), lambda: _numero(n, e.ficha))
        z = _rebote(_01((t - 200) / 380))
        s.blit(num, num.get_rect(center=(round(_mix(1700, 1010, z)), 300)))
    actuar(_cuadro(s, .92, 650))
    _flashes(s, t, 14, 40, 460, 620)
    _papelitos(s, t - 3300, 90, e.ficha) if t > 3300 else None
    _destello(s, t, 0, 500)
    _estampa(s, _letrero(e.apellido.upper(), 128, ancho=560), (300, 492), t, 700, 4)
    monto = int(e.m.get('monto', 0) or 0)
    costo = "Llegó gratis: el mejor precio que hay." if monto <= 0 else f"Costó ${monto / 1e6:,.1f} M. La camiseta ya se agotó.".replace('.0 M', ' M')
    f = e.m['jugador']
    _cinta(s, t, 1200, f"{e.nombre} ya es de {e.m['club']}", f"{f['posicion']}, {f['edad']} años, media {f['overall']}. {costo}")


def _numero(n, ficha: dict) -> pygame.Surface:
    f = M.fuente(430, 'titulo')
    w, h = f.size(str(n))
    s = pygame.Surface((w + 40, h + 40), pygame.SRCALPHA)
    for i in range(24):
        a = i * math.tau / 24
        s.blit(f.render(str(n), True, M.TINTA), (20 + math.cos(a) * 12, 20 + math.sin(a) * 12))
    s.blit(f.render(str(n), True, tuple(ficha['principal'])), (20, 20))
    return s


# ---- debut
def _a_consejo(e, c, t):
    c.muneco(e.dt, VV._poses(t, (400, POSES['pose'], _suave), (800, POSES['senala'], _rebote)), 440)
    c.muneco(e.p, VV._vaiven(POSES['parado'], {**POSES['parado'], 'ca': 10}, t, 420), 860, espejo=True)


def _globo(screen, t: float, desde: float, texto: str, r: tuple, punta: tuple) -> None:
    if t < desde:
        return
    k = _rebote(_01((t - desde) / 260))
    r = pygame.Rect(r)
    q = pygame.Rect(0, 0, round(r.width * k), round(r.height * k))
    q.center = r.center
    base = min(max(punta[0], q.x + 40), q.right - 40)
    y = q.bottom - 6 if punta[1] > q.centery else q.y + 6
    M.poligono(screen, [(base - 24, y), (base + 24, y), punta], M.TINTA)
    pygame.draw.rect(screen, M.TINTA, q.inflate(8, 8), border_radius=30)
    pygame.draw.rect(screen, M.PAPEL, q, border_radius=26)
    M.poligono(screen, [(base - 17, y - 2), (base + 17, y - 2), (_mix(base, punta[0], .84), _mix(y, punta[1], .84))], M.PAPEL)
    if k > .9:
        ls = M.lineas(texto, r.width - 44, 24, 'negrita')
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (r.centerx, r.centery + (i - (len(ls) - 1) / 2) * 29), 24, 'negrita', ancla='center')


CONSEJOS = ("Sal y diviértete. Si pierdes el balón, corre como si fuera tu mamá.", "Chico, hoy no hay nada que demostrar. Bueno, un poquito sí.",
            "Juega como en la cancha de tierra. Pero con las medias arriba.", "¿Nervioso? Yo también. Que no se nos note.")


def _d_consejo(e, s, t, actuar):
    _fondo(s, 'tunel', t, (0, 60), (0, .4), (0, -.4))
    actuar(_cuadro(s, .74, 680))
    _globo(s, t, 800, CONSEJOS[e.m['id'] % len(CONSEJOS)], (70, 40, 500, 124), (470, 214))
    _globo(s, t, 2300, "Sí, profe.", (960, 150, 210, 74), (900, 290))


def _a_entra(e, c, t):
    if t < 1300:
        c.muneco(e.p, VV._corre(t, 1.2), _mix(-300, 640, _frena(t / 1300)))
        return
    pose = VV._vaiven(POSES['domina'], {**POSES['domina'], 'm1': 52, 'r1': 80, 'ca': 24}, t - 1300, 330)
    c.muneco(e.p, pose, 640)
    if c.s is not None:
        u = ((t - 1300) % 660) / 660
        q = c.parte(e.p, pose, 'pie2', 640)
        c.balon(q[0] + 14, q[1] - 40 - 190 * 4 * u * (1 - u), t / 3)


def _d_entra(e, s, t, actuar):
    _fondo(s, 'tribuna_noche', t, (0, 40), (.6, 0), (-.3, 0), dura=4200)
    if t < 1300:
        for i in range(16):
            y, largo = ruido(i + 3) * 600, 200 + ruido(i + 40) * 500
            x = (ruido(i + 9) * 1800 - t * 1.9) % 1900 - 300
            pygame.draw.line(s, M.PAPEL, (x, y), (x + largo, y), 2 + i % 4)
    else:
        _rayos(s, W // 2, 360, M.PAPEL, 20, 320, t / 4400, .5, 900)
    actuar(_cuadro(s, .9))
    _flashes(s, t, 9)
    _estampa(s, _letrero("¡DEBUT!", 140), (330, 480), t, 1700)
    f, g, nota = e.m['jugador'], int(e.m.get('goles', 0) or 0), e.m.get('nota')
    dato = f"y marcó {'su primer gol' if g == 1 else f'{g} goles'}" if g else f"con nota {nota}" if nota else "y no se le notaron los nervios"
    _cinta(s, t, 2100, f"{e.nombre} debuta con {f['edad']} años {dato}", f"Salió de la cantera de {e.m['club']}. Su barrio entero dice que lo vio primero.")


# ---- cifras redondas
def _a_cifra(e, c, t):
    c.muneco(e.p, _brinca(t, 0), 640)
    for i, x in enumerate((300, 980)):
        if t > 1700:
            c.muneco(e.otros[i], VV._corre(t, 1.1) if t < 2500 else _brinca(t, i + 1), _mix(-200 if i == 0 else 1480, x, _frena(_01((t - 1700) / 800))), espejo=i == 1)


def _d_cifra(e, s, t, actuar):
    _fondo(s, 'tribuna_noche', t, (0, 90), (0, .5), (0, -.5))
    _rayos(s, W // 2, 260, M.PAPEL, 26, 260, t / 3000, .6, 1000)
    n = round(e.m['cifra'] * _frena(_01(t / 1500)))
    num = _numero_suelto(n, e.ficha)
    z = 1 + (.22 * max(0, 1 - (t - 1500) / 300) if t > 1500 else 0)
    r = pygame.transform.rotozoom(num, 0, z) if z != 1 else num
    s.blit(r, r.get_rect(center=(W // 2, 230)))
    if e.m['tipo'] == 'goles':
        img = VV._cosa('balon')
        for i in range(26):
            y = -80 - ruido(i + 4) * 1400 + t * (.34 + ruido(i + 30) * .2)
            if -80 < y < 660:
                b = pygame.transform.rotozoom(img, t / 4 + i * 50, .34 + ruido(i + 70) * .2)
                s.blit(b, b.get_rect(center=(ruido(i + 11) * W, y)))
    actuar(_cuadro(s, .78))
    _destello(s, t, 1500)
    if t > 1500:
        _papelitos(s, t - 1500, 110, e.ficha)
    que = "goles" if e.m['tipo'] == 'goles' else "partidos"
    chico = {'goles': f"En {e.m.get('pj', 0)} partidos. Las redes piden que alguien piense en ellas.",
             'partidos': f"Y {e.m.get('g', 0)} goles. Ya tiene silla propia en el vestuario."}[e.m['tipo']]
    _cinta(s, t, 1800, f"{e.nombre}: {e.m['cifra']} {que} con {e.m['club']}", chico)


def _numero_suelto(n: int, ficha: dict) -> pygame.Surface:
    """Cifra a cifra, para no pintar cada número entero mientras cuenta."""
    partes = [M.capa(('momento numero', d, tuple(ficha['principal'])), lambda d=d: _numero(d, ficha)) for d in str(n)]
    s = pygame.Surface((sum(p.get_width() for p in partes) - 26 * (len(partes) - 1), partes[0].get_height()), pygame.SRCALPHA)
    x = 0
    for p in partes:
        s.blit(p, (x, 0))
        x += p.get_width() - 26
    return s


# ---- despedida
def _a_pasillo(e, c, t):
    for i, x in enumerate((130, 370, 910, 1150)):
        c.muneco(e.otros[i], VV._vaiven(POSES['da_la_mano'], {**POSES['da_la_mano'], 'b2': 62, 'c2': 58, 'ca': 10}, t + i * 90, 190), x, 40, espejo=i > 1)
    c.muneco(e.p, VV._poses(t, (0, VV._corre(0, .45), _suave), (1, VV._corre(t, .45), _suave)) if t < 3000 else
             VV._vaiven(POSES['puno'], {**POSES['puno'], 'ca': 4}, t, 900), _mix(-150, 640, _suave(_01(t / 3000))))


def _d_pasillo(e, s, t, actuar):
    _fondo(s, 'tribuna_noche', t, (0, 60), (.5, 0), (-.2, 0))
    actuar(_cuadro(s, .8))
    _flashes(s, t, 8)
    _papelitos(s, t, 60, e.ficha)
    _titular(s, t, 500, "La última vuelta. Nadie se fue antes del final.", y=640)


def _de_espaldas(e) -> pygame.Surface:
    def crear():
        from alpha_football.ui import figuras_tinta as F
        c = F.Lienzo((620, 1040), (1, 0, 0, 1, 0, 0))
        F.cuerpo(c, 310, 590, 1.6, F.persona(e.j, e.club or e.estado['mi_equipo']), 'aleja', de_espaldas=True)
        return Y.filo(c.s, 5)
    return M.capa(('momento espalda', e.p.clave), crear)


def _a_adios(e, c, t):
    pass                                                    # de espaldas no hay marioneta: va dibujado entero


def _d_adios(e, s, t, actuar):
    _fondo(s, 'estadio_vacio', t, (255, 60), (0, -.4), (0, .6), dura=6000)
    u, img = _suave(_01(t / 5200)), _de_espaldas(e)
    z = _mix(.68, .46, u)
    r = pygame.transform.smoothscale(img, (round(img.get_width() * z), round(img.get_height() * z)))
    s.blit(r, r.get_rect(midbottom=(W // 2, round(_mix(760, 580, u) - abs(math.sin(t / 260)) * 7))))
    _papelitos(s, t * .6 + 1200, 40, e.ficha)
    _estampa(s, _letrero("GRACIAS", 120, M.TINTA), (270, 490), t, 1500, 2)
    m = e.m
    tit = f" y {m['titulos']} {'título' if m['titulos'] == 1 else 'títulos'}" if m.get('titulos') else ""
    _cinta(s, t, 2200, f"{e.nombre} cuelga los botines", f"{m.get('pj', 0)} partidos, {m.get('g', 0)} goles{tit} contigo. El número {(m['jugador'] or {}).get('dorsal') or 'suyo'} va a pesar.")


# ---- llegada a otro club
def _a_llega(e, c, t):
    c.muneco(e.dt, VV._corre(t, .62) if t < 2200 else VV._poses(t, (2200, VV._corre(2200, .62), _suave), (2600, POSES['brazos'], _rebote)), _mix(-160, 640, _frena(_01(t / 2200))))


def _d_llega(e, s, t, actuar):
    _fondo(s, 'tribuna_dia', t, (255, 20), (.8, 0), (-.4, 0))
    _flashes(s, t, 12, 40, 380)
    actuar(_cuadro(s, .92, 650))
    if t > 2500:
        _papelitos(s, t - 2500, 90, e.ficha)
    _hinchada(s, e.ficha, t, 850, 1.3, 18)
    from alpha_football.ui.vinetas import insignia
    esc = M.capa(('momento escudo', e.m['club']), lambda: insignia(e.club or e.estado['mi_equipo'], 230))
    z = _rebote(_01((t - 300) / 420))
    s.blit(esc, esc.get_rect(center=(round(_mix(1500, 1080, z)), 220)))
    _estampa(s, _letrero("CLUB NUEVO", 110, ancho=700), (300, 500), t, 2600, 4)
    _cinta(s, t, 3000, f"Bienvenido a {e.m['club']}", f"En {e.m.get('de') or 'tu club anterior'} todavía guardan tu taza. Por si acaso.", 610)


# ---- el primer día: cambia con el tamaño del club
LLEGADAS = {   # talla -> (fondo, lo que se lee, lo que dice el presidente, lo que respondes)
    'gigante': ('sala_prensa', "Cien cámaras y una sola pregunta: ¿cuándo ganamos?", "Aquí segundo es el primero de los que perdieron. Bienvenido.",
                "¿Y dónde está el baño?"),
    'grande': ('tribuna_dia', "La hinchada fue a recibirte. Y a tomarte la medida.", "Este año queremos pelear arriba. Con la boca cerrada, eso sí.",
               "Arriba y callados. Entendido."),
    'modesto': ('calle', "Te esperaba medio barrio y un taxi con el escudo pintado.", "Plata no hay mucha. Ganas, para regalar.",
                "Con ganas arrancamos."),
    'dormido': ('callejon', "Segunda división. La placa del estadio todavía dice «campeones».", "Este club no nació para esta división. Sáquenos de aquí.",
                "Empaquen, que nos vamos."),
    'humilde': ('entrenamiento', "Una cancha, un perro titular y once camisetas casi iguales.", "La nómina cabe en una servilleta. ¿Todavía quiere el puesto?",
                "El perro se queda. Yo también."),
}


def _presidente(e):
    from alpha_football.ui.laminas import tecnico_rival
    if getattr(e, 'presi', None) is None:
        e.presi = V._de_traje(tecnico_rival({'nombre': f"Presidente de {e.m['club']}", 'edad': 63}, e.m['club']).rasgos)
    return e.presi


def _a_llegas(e, c, t):
    fin = {'gigante': 'brazos', 'grande': 'puno', 'modesto': 'da_la_mano', 'dormido': 'cruzado', 'humilde': 'protesta'}[e.m['talla']]
    c.muneco(e.dt, VV._corre(t, .58) if t < 2300 else VV._poses(t, (2300, VV._corre(2300, .58), _suave), (2700, POSES[fin], _rebote)),
             _mix(-160, 640, _frena(_01(t / 2300))))
    if e.m['talla'] == 'humilde':                                    # el perro titular cruza la cancha con el balón
        x = _mix(1500, -300, _01((t - 700) / 3600))
        c.cosa('perro', x, 640 - abs(math.sin(t / 110)) * 22, .8, espejo=True)
        c.balon(x - 230, 650, -t / 3, .5)


def _d_llegas(e, s, t, actuar):
    m = e.m['talla']
    fondo, texto, _p, _r = LLEGADAS[m]
    velo = {'dormido': (0, 90), 'gigante': (0, 60), 'humilde': (255, 40)}.get(m, (255, 20))
    _fondo(s, fondo, t, velo, (.9, 0), (-.4, 0))
    if m == 'gigante':
        _flashes(s, t, 26, 60, 520, 520)
    elif m == 'grande':
        _flashes(s, t, 8)
    actuar(_cuadro(s, .8 if m != 'humilde' else .74, 640))
    if m == 'gigante':
        _micros(s, t)
    elif m == 'grande':
        _hinchada(s, e.ficha, t, 850, 1.3, 20)
        _papelitos(s, t, 70, e.ficha)
    elif m == 'modesto':
        _papelitos(s, t, 26, e.ficha)
    elif m == 'dormido':
        lluvia(s, pygame.Rect(0, 0, W, H), t, 60, PISO)
    _titular(s, t, 500, texto, y=36)


def _micros(s, t: float) -> None:
    """Los micrófonos de la prensa, que se asoman por abajo."""
    for i in range(9):
        x, sube = 70 + i * 142, 60 + ruido(i + 3) * 70 + math.sin(t / 380 + i * 1.3) * 9
        y = H - sube * _rebote(_01((t - 1500 - i * 70) / 420))
        if y >= H - 2:
            continue
        pygame.draw.line(s, M.TINTA, (x, y + 20), (x + (i - 4) * 16, H + 120), 22)
        pygame.draw.circle(s, M.TINTA, (x, y), 31)
        pygame.draw.circle(s, (120, 120, 120) if i % 2 else M.PAPEL, (x, y), 25)
        pygame.draw.rect(s, M.ROJO if i % 3 == 0 else M.PAPEL, (x - 27, y + 26, 54, 25))
        pygame.draw.rect(s, M.TINTA, (x - 27, y + 26, 54, 25), 4)


def _a_oficina(e, c, t):
    c.muneco(_presidente(e), VV._poses(t, (500, POSES['pose'], _suave), (900, POSES['da_la_mano'], _rebote)), 420)
    c.muneco(e.dt, VV._poses(t, (900, POSES['parado'], _suave), (1300, POSES['da_la_mano'], _rebote)), 850, espejo=True)


def _d_oficina(e, s, t, actuar):
    lugar = {'dormido': 'sala_trofeos', 'modesto': 'banquillo', 'humilde': 'vestuario'}.get(e.m['talla'], 'oficina') if e.m['tipo'] == 'inicio' else \
        {'cantera': 'entrenamiento', 'gigante': 'sala_trofeos', 'barrio': 'vestuario', 'magnate': 'sala_prensa'}.get(e.m['historia'], 'oficina')
    _fondo(s, lugar, t, (0, 40), (0, .3), (0, -.3))
    if 1300 < t < 1700:
        _rayos(s, 640, 430, M.PAPEL, 14, 90, 0, .7, 420)
    actuar(_cuadro(s, .74, 690))
    dice, responde = LLEGADAS[e.m['talla']][2:] if e.m['tipo'] == 'inicio' else FUNDACIONES[e.m['historia']][2:]
    _globo(s, t, 1200, dice, (100, 40, 480, 128), (478, 232))
    _globo(s, t, 3000, responde, (760, 56, 400, 104), (820, 236))


def _a_equipo(e, c, t):
    for i, x in enumerate((250, 445, 835, 1030)):
        c.muneco(e.otros[i], VV._vaiven(POSES['cruzado'], {**POSES['cruzado'], 'ca': 3, 'to': 1}, t + i * 340, 900) if t < 1900 else _brinca(t, i), x, 34, espejo=i > 1)
    c.muneco(e.dt, VV._vaiven(POSES['pose'], {**POSES['pose'], 'ca': -8}, t, 900) if t < 1900 else VV._poses(t, (1900, POSES['pose'], _suave), (2150, POSES['puno'], _rebote)), 640)


def _d_equipo(e, s, t, actuar):
    m = e.m
    _fondo(s, {'gigante': 'bengalas', 'grande': 'tribuna_noche', 'modesto': 'tribuna_dia', 'dormido': 'estadio_vacio', 'humilde': 'entrenamiento'}[m['talla']], t,
           (0, 50), (0, .4), (0, -.4))
    esc = M.capa(('momento escudo grande', m['club']), lambda: V.insignia(e.club or e.estado['mi_equipo'], 470))
    esc.set_alpha(150)
    s.blit(esc, esc.get_rect(center=(W // 2, 250)))
    actuar(_cuadro(s, .7, 620))
    _estampa(s, _letrero(m['club'].upper(), 112, tuple(e.ficha['principal']), M.PAPEL if sum(e.ficha['principal']) < 420 else M.TINTA, 1100), (W // 2, 512), t, 1700, 2)
    f = m.get('jugador') or {}
    _cinta(s, t, 2300, f"{'Primera' if m.get('division', 1) == 1 else 'Segunda'} división. Once de media {m.get('media')}. ${m.get('caja', 0) / 1e6:,.0f} M en la caja",
           f"Tu figura: {f.get('nombre', '')} {f.get('apellido', '')}, {f.get('overall')}. Desde hoy, todo es culpa tuya.")


# ---- la fundación de tu club: cambia con su historia
FUNDACIONES = {   # historia -> (fondo, lo que se lee, lo que dice el presidente, lo que respondes)
    'magnate': ('gala', "Un magnate compró una idea entre dos almuerzos.", "Quiero la copa antes de Navidad. ¿Necesita más ceros?", "Con dos ceritos más arrancamos."),
    'cantera': ('entrenamiento', "Todo empezó con una escuelita y un solo par de guayos.", "No hay para fichar. Pero mire a esos pelados.", "Con esos pelados me alcanza."),
    'tacano': ('oficina', "La luz se apaga a las seis. En punto.", "Balones hay tres. Cuídelos como si fueran suyos: lo son, si se pierden.", "¿Y las redes van aparte?"),
    'gigante': ('sala_trofeos', "Cien mil hinchas, mil goteras y una vitrina llena de polvo.", "Fuimos grandes. Ayúdenos a que se note otra vez.", "Primero, un balde para la gotera."),
    'barrio': ('calle', "Lo fundaron entre la rifa y el asado.", "La tribuna la pintaron los vecinos. El arco lo pone usted.", "Yo traigo la red."),
    'laboratorio': ('oficina', "El presidente es una hoja de cálculo con zapatos.", "Según el modelo, usted sonríe un 12 % menos de lo ideal.", "Suba la muestra."),
    'personalizada': ('estadio_vacio', "Nadie creía que hiciera falta otro club. Hacía falta este.", "Las reglas las puso usted. Ahora toca cumplirlas.", "Eso me pasa por escribir."),
}


def _a_idea(e, c, t):
    h = e.m['historia']
    if h == 'cantera':
        for i in range(4):
            c.muneco(e.otros[i], VV._corre(t + i * 170, 1.1), _mix(-900 + i * 230, 1500 + i * 230, t / 4200), 30 * (i % 2))
        c.balon(_mix(150, 2100, t / 4200) - 300, 650 - abs(math.sin(t / 260)) * 60, t / 2)
        return
    quien = {'magnate': 'brazos', 'tacano': 'cruzado', 'gigante': 'lamento', 'barrio': 'puno', 'laboratorio': 'senala', 'personalizada': 'pose'}[h]
    c.muneco(_presidente(e), VV._vaiven(POSES[quien], {**POSES[quien], 'ca': POSES[quien]['ca'] + 7, 'to': POSES[quien]['to'] + 3}, t, 620), 640 if h != 'barrio' else 460)
    if h == 'barrio':
        c.muneco(e.dt, _brinca(t, 1), 860, espejo=True)


def _billete() -> pygame.Surface:
    def crear():
        b = pygame.Surface((92, 48), pygame.SRCALPHA)
        b.fill(M.TINTA)
        pygame.draw.rect(b, M.PAPEL, (3, 3, 86, 42))
        pygame.draw.rect(b, (150, 150, 150), (8, 8, 76, 32), 2)
        pygame.draw.circle(b, M.TINTA, (46, 24), 13)
        M.texto(b, "$", (46, 25), 20, 'negrita', M.PAPEL, 'center')
        return b
    return M.capa(('momento billete',), crear)


def _d_idea(e, s, t, actuar):
    h = e.m['historia']
    fondo, texto = FUNDACIONES[h][:2]
    _fondo(s, fondo, t, {'gigante': (0, 80), 'personalizada': (0, 60)}.get(h, (0, 30)), (.6, .2), (-.6, -.2))
    if h == 'laboratorio':                                                    # la curva del plan, que sube
        pts = [(80 + i * 62, 470 - i * 17 - ruido(i + 2) * 90) for i in range(19)]
        n = max(2, int(len(pts) * _01(t / 2600)))
        pygame.draw.lines(s, M.PAPEL, False, pts[:n], 18)
        pygame.draw.lines(s, M.ROJO, False, pts[:n], 9)
        for q in pts[:n]:
            pygame.draw.circle(s, M.TINTA, q, 9)
            pygame.draw.circle(s, M.PAPEL, q, 5)
    actuar(_cuadro(s, .8, 660))
    if h == 'magnate':
        for i in range(34):
            y = -80 - ruido(i + 8) * 900 + t * (.2 + ruido(i + 50) * .16)
            if -60 < y < H + 40:
                b = pygame.transform.rotozoom(_billete(), math.sin(t / 300 + i) * 50 + i * 40, .8 + ruido(i + 21) * .7)
                s.blit(b, b.get_rect(center=(ruido(i + 13) * W + math.sin(t / 500 + i) * 40, y)))
    elif h == 'gigante':
        lluvia(s, pygame.Rect(0, 0, W, H), t, 26, 660)
    elif h == 'barrio':
        _hinchada(s, e.ficha, t, 850, 1.3)
        _papelitos(s, t, 60, e.ficha)
    elif h == 'tacano' and t > 2300:                                       # las seis en punto
        s.blit(M.capa(('momento apagado',), lambda: _oscuro(225)), (0, 0))
        _globo(s, t, 2700, "¿Pagaron el recibo?", (470, 300, 340, 90), (640, 470))
    _titular(s, t, 400, texto, y=36)


def _oscuro(alfa: int) -> pygame.Surface:
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    s.fill((0, 0, 0, alfa))
    return s


def _d_escudo(e, s, t, actuar):
    m = e.m
    _fondo(s, 'tribuna_noche', t, (0, 110), (0, .3), (0, -.3))
    esc = M.capa(('momento escudo fundación', m['club']), lambda: V.insignia(e.club or e.estado['mi_equipo'], 380))
    if t > 900:
        _rayos(s, W // 2, 270, M.PAPEL, 28, 210, t / 3400, .7, 1000)
        _estrella(s, W // 2, 270, 300 * _rebote(_01((t - 900) / 360)), M.ROJO, 18, t / 6000, 8)
    if t < 900:                                                               # dos mitades que chocan
        k = _acelera(_01(t / 900))
        w, h = esc.get_size()
        for lado in (0, 1):
            media = esc.subsurface((lado * (w // 2), 0, w // 2, h))
            x = _mix(-w if lado == 0 else W + w // 2, W // 2 - (w // 2 if lado == 0 else 0), k)
            s.blit(media, (round(x), 270 - h // 2))
    else:
        tiembla = 12 * max(0, 1 - (t - 900) / 420)
        s.blit(esc, esc.get_rect(center=(W // 2 + round(math.sin(t * .1) * tiembla), 270 + round(math.cos(t * .13) * tiembla))))
    _destello(s, t, 900)
    _hinchada(s, e.ficha, t, 880, 1.2, 22)
    if t > 900:
        _papelitos(s, t - 900, 110, e.ficha)
    _cinta(s, t, 1700, f"Nace {m['club']}", f"Ocupa la plaza de {m['plaza']}, que todavía busca el trasteo." if m.get('plaza') else "Desde hoy hay que hacerle un hueco en la tabla.")


ACTOS = {
    'inicio': ((4400, _a_llegas, _d_llegas), (5200, _a_oficina, _d_oficina), (4600, _a_equipo, _d_equipo)),
    'fundacion': ((4400, _a_idea, _d_idea), (4600, _a_adios, _d_escudo), (5200, _a_oficina, _d_oficina), (4600, _a_equipo, _d_equipo)),
    'titulo': ((5600, _a_copa, _d_copa), (5600, _a_bus, _d_bus), (4200, _a_vitrina, _d_vitrina)),
    'ascenso': ((4600, _a_ascenso, _d_ascenso), (5600, _a_bus, _d_ascenso_fin)),
    'descenso': ((4800, _a_descenso, _d_descenso), (4200, _a_vuelve, _d_vuelve)),
    'fichaje': ((3600, _a_tunel, _d_tunel), (5200, _a_presenta, _d_presenta)),
    'debut': ((4200, _a_consejo, _d_consejo), (4600, _a_entra, _d_entra)),
    'goles': ((5000, _a_cifra, _d_cifra),), 'partidos': ((5000, _a_cifra, _d_cifra),),
    'leyenda': ((4600, _a_pasillo, _d_pasillo), (5600, _a_adios, _d_adios)),
    'llegada': ((5200, _a_llega, _d_llega),),
}

GRITOS = {('inicio', 2): 1900, ('fundacion', 1): 900, ('titulo', 0): ALZA, ('ascenso', 0): 300, ('fichaje', 1): 200, ('debut', 1): 1300, ('goles', 0): 1500, ('partidos', 0): 1500, ('llegada', 0): 2600}


def pintar(screen, e: Escena, acto: int, t: float) -> None:
    """Un cuadro del acto en el milisegundo `t`."""
    _ms, actuar, dibujar = e.actos[acto]
    dibujar(e, screen, t, lambda c: actuar(e, c, t))


def _listo(e: Escena, acto: int) -> bool:
    ms, actuar, _d = e.actos[acto]
    return VV.alistar(('momento', id(e), acto), lambda c, t: actuar(e, c, t), ms)


def _pie(screen, e: Escena, mouse_pos, ultimo: bool) -> tuple:
    """Los puntos de los actos y los dos botones."""
    a, b = pygame.Rect(W - 210, 12, 190, 40), pygame.Rect(W - 330, 12, 110, 40)
    M.boton(screen, a, "Continuar" if ultimo else "Siguiente", a.collidepoint(mouse_pos), principal=True, px=20)
    if not ultimo:
        M.boton(screen, b, "Saltar", b.collidepoint(mouse_pos), px=18)
    return a, b


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """El momento pendiente (o el que se eligió en la lista). Al terminar vuelve a donde iba."""
    destino = estado.get('momento_volver') or 'league_screen'
    try:
        elegido = estado.get('momento_ver')
        m = elegido or MO.pendiente(estado)
        if not m:
            estado.pop('momento_volver', None)
            return destino
        if _v['id'] != (id(estado), m['id']):
            _v.update(id=(id(estado), m['id']), e=Escena(estado, m))
        e: Escena = _v['e']
        ahora = pygame.time.get_ticks()
        ultimo = e.acto == len(e.actos) - 1
        pasa = salta = False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'quit'
            if ev.type == pygame.KEYDOWN:
                salta |= ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
                pasa |= ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_RIGHT)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if not ultimo and pygame.Rect(W - 330, 12, 110, 40).collidepoint(ev.pos):
                    salta = True
                else:
                    pasa = True
        navegacion.propio()
        if e.t0 is None:
            e.pedida = e.pedida or ahora
            if _listo(e, e.acto) or ahora - e.pedida > 1800:
                e.t0 = ahora
        t = ahora - e.t0 if e.t0 is not None else 0
        ms = e.actos[e.acto][0]
        if not estado.get('animaciones', True):
            t = ms - 60
        elif not ultimo and t > ms:
            pasa = True
        if not ultimo:                                      # el siguiente se prepara mientras se ve este
            _listo(e, e.acto + 1)
        if pasa and not ultimo and not salta:
            M.empezar_transicion(screen, estado)
            e.acto, e.t0, e.pedida = e.acto + 1, None, None
            t = 0 if estado.get('animaciones', True) else e.actos[e.acto][0] - 60
        elif salta or pasa:
            _v.update(id=None, e=None)
            estado.pop('momento_ver', None)
            estado.pop('momento_volver', None)
            if not elegido:
                MO.visto(estado, m)
                if MO.pendiente(estado):                    # hay otro en cola: sigue de una vez
                    estado['momento_volver'] = destino
                    return 'momento_screen'
            return destino
        suena = GRITOS.get((m['tipo'], e.acto))
        if suena is not None and t >= suena and e.grito != e.acto:
            e.grito = e.acto
            sonidos.gol()
        pintar(screen, e, e.acto, t)
        _pie(screen, e, pygame.mouse.get_pos(), e.acto == len(e.actos) - 1)
        return None
    except Exception as ex:
        logger.error(f"Error en momento_screen: {ex}", exc_info=True)
        _v.update(id=None, e=None)
        try:
            MO.visto(estado, estado.pop('momento_ver', None) or MO.pendiente(estado) or {})
        except Exception:
            estado.get('datos_carrera', {}).pop('momentos', None)
        estado.pop('momento_volver', None)
        return destino
