# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA TANDA DE PENALES, JUGADA
En tu turno eliges quién patea y a qué lado; en el del rival, a dónde se tira tu portero. A la izquierda, el que patea de
perfil; a la derecha, el arco de frente. Las reglas están en tanda.py.
Teclado: ← → lado · ↑ ↓ quién patea · Enter o Espacio tira · 1 2 3 izquierda, centro y derecha · A que se resuelva sola.

- abrir(estado, t, ...) · paso(...) atiende y dibuja: True al terminar.
"""
from __future__ import annotations

import logging
import math

import pygame

from alpha_football import sonidos, tanda as T
from alpha_football.ui import fondos, gol_animado as G, manga as M, marioneta, navegacion, vineta_viva as VV
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.gol_animado import _01, _acelera, _entre_poses, _frena, _mix, _rebote, _suave

logger = logging.getLogger(__name__)

W, H = M.ANCHO, M.ALTO
R_MARCADOR = pygame.Rect(20, 12, 1240, 92)
R_PATEA = pygame.Rect(20, 114, 384, 420)
R_ARCO = pygame.Rect(414, 114, 846, 420)
R_ABAJO = pygame.Rect(20, 544, 1240, 164)
R_SOLA = pygame.Rect(1010, 650, 236, 44)
R_SEGUIR = pygame.Rect(W // 2 - 170, 634, 340, 56)
# el arco se pinta en un lienzo propio con el piso donde lo quiere gol_animado._red
ALTO_L, CX, Z = 660, 423, .6
VER = 660 - 420
MEDIO, ALTO = 520 * Z, 560 * Z
ZP = .43                                                    # el portero, a escala del arco
CORRE, PEGA, VUELO, SELLO = 640, 1080, 360, 1600           # 640: la zancada termina con el pie de apoyo plantado
MS_TIRO = 3200
CAMARA = (532, 296, .5)
CAE = {'gol': "¡GOL!", 'ataja': "¡ATAJADA!", 'palo': "¡AL PALO!", 'fuera': "¡AFUERA!"}
SIGNO = {'izq': -1, 'centro': 0, 'der': 1}


def abrir(estado: dict, t: dict, local, visitante, mio: str, reparto) -> dict:
    """`mio`: tu lado en el partido ('l' o 'v')."""
    M.capa(('arco de penales', reparto.talla), lambda: _fondo_arco(reparto.talla))                 # lo pesado, antes del primer cuadro
    return {'t': t, 'fase': 'elige', 'desde': pygame.time.get_ticks(), 'lado': 1, 'equipos': (local, visitante), 'mio': mio, 'su': 'v' if mio == 'l' else 'l',
            'reparto': reparto, 'x': None, 'plan': None}


def _zona(i: int) -> pygame.Rect:
    """Cada tercio del arco, en la pantalla."""
    ancho = 2 * MEDIO / 3
    return pygame.Rect(round(R_ARCO.x + CX - MEDIO + i * ancho), round(R_ARCO.y + G.PISO - ALTO - VER), round(ancho), round(ALTO))


def rect_lado(i: int) -> pygame.Rect:
    return pygame.Rect(R_ABAJO.x + 610 + i * 208, R_ABAJO.y + 34, 198, 58)


def rect_cobrador(i: int) -> pygame.Rect:
    return pygame.Rect(R_ABAJO.x + 14 + (i % 3) * 194, R_ABAJO.y + 58 + (i // 3) * 50, 186, 44)


# ════════════════════════════════════════════════════════════ las figuras
def _pose_pateador(t: float, bien: bool) -> dict:
    return VV._patea(t, CORRE, PEGA, G.ALZA_PUNO if bien else POSES['lamento'])


def _x_pateador(t: float) -> float:
    return _mix(345, 560, _suave(t / PEGA)) + 40 * _frena((t - PEGA) / 500)


def _pose_portero(t: float, vuela: str, listo: bool) -> dict:
    """Se mueve sobre la raya y, cuando le pegan, se tira."""
    if t < PEGA:
        return VV._vaiven(G.ESPERA, G.AGACHADO, t, 300)
    if vuela == 'centro':
        return _entre_poses([(PEGA, G.AGACHADO, _suave), (PEGA + 230, G.ABRE, _frena), (SELLO, G.ABRE2, _suave)], t)
    fin = G.ALZA_PUNO if listo else POSES['caido']
    return _entre_poses([(PEGA, G.AGACHADO, _suave), (PEGA + 150, G.PALOMITA0, _suave), (PEGA + VUELO, G.PALOMITA, _frena), (SELLO + 60, POSES['caido'], _acelera),
                         (SELLO + 700, POSES['caido'], _suave), (SELLO + 1100, fin, _suave)], t)


def _sitio_portero(t: float, vuela: str) -> float:
    d = SIGNO[vuela]
    u = _frena((t - PEGA - 60) / (VUELO + 60)) if t > PEGA else 0
    paso = 26 * math.sin(t / 380) if t < PEGA else 0
    return CX + paso * (1 - u) + d * 150 * u


def _destino(x: dict, portero) -> tuple:
    """Dónde termina el balón, en el lienzo del arco."""
    d, alto = SIGNO[x['lado']], (len(x['jugador'].apellido if x['jugador'] else '') + x['ronda']) % 3
    if x['res'] == 'fuera':
        return (CX + d * (MEDIO + 84), G.PISO - 150) if d else (CX + 30, G.PISO - ALTO - 90)
    if x['res'] == 'palo':
        return (CX + d * MEDIO, G.PISO - 190) if d else (CX - 20, G.PISO - ALTO)
    if x['res'] == 'ataja' and portero is not None:
        t = PEGA + VUELO
        gx = _sitio_portero(t, x['vuela'])
        h = marioneta.de(portero, d < 0).huesos(_pose_portero(t, x['vuela'], False), gx, G.PISO, ZP)
        return h['mano2'] if d else h['cara']
    y = G.PISO - (62, 150, 262)[alto]
    return (CX + d * (MEDIO - 74), y) if d else (CX + 14, G.PISO - (200, 236, 262)[alto])


def _personas(d: dict) -> tuple:
    """(el que patea, el portero que está en el arco)."""
    t, r = d['t'], d['reparto']
    x = d['x'] if d['fase'] != 'elige' else None
    mio = x['mio'] if x else T.turno_mio(t)
    j = x['jugador'] if x else T.cobrador(t)
    de, contra = (d['mio'], d['su']) if mio else (d['su'], d['mio'])
    p = t['porteros'][1 if mio else 0]
    return r.de(j, de) if j is not None else None, r.de(p, contra, True) if p is not None else None, mio


def _alistar(d: dict, pateador, portero) -> None:
    """Pinta de una vez todas las piezas que van a hacer falta con estos dos."""
    def actuar(c, t):
        for bien in (True, False):
            c.muneco(pateador, _pose_pateador(t, bien), 0)
        for vuela in T.LADOS:
            c.muneco(portero, _pose_portero(t, vuela, True), 0, espejo=vuela == 'izq')
    VV.alistar(('penal', pateador.clave if pateador else None, portero.clave if portero else None), actuar, MS_TIRO)


# ════════════════════════════════════════════════════════════ dibujo
def _fondo_arco(talla: str = '') -> pygame.Surface:
    s = pygame.Surface((R_ARCO.width, ALTO_L))
    s.fill((226, 226, 226))
    with fondos.estadio(talla):
        if not fondos.poner(s, 'tribuna_noche', (-60, 150, 960, 600)):
            M.trama(s, s.get_rect(), paso=9, radio=1.6)
    pygame.draw.rect(s, M.PAPEL, (0, G.PISO - 26, R_ARCO.width, 80))
    pygame.draw.line(s, M.TINTA, (0, G.PISO - 26), (R_ARCO.width, G.PISO - 26), 3)
    return s


_lienzo: dict = {'s': None}


def _arco(screen, d: dict, portero, ms: float) -> None:
    if _lienzo['s'] is None:
        _lienzo['s'] = pygame.Surface((R_ARCO.width, ALTO_L)).convert()
    s, x = _lienzo['s'], d['x'] if d['fase'] == 'tiro' else None
    talla = d['reparto'].talla
    s.blit(M.capa(('arco de penales', talla), lambda: _fondo_arco(talla)), (0, 0))
    v = (ms - PEGA) / VUELO if x else -1
    fin = _destino(x, portero) if x else (CX, G.PISO - 100)
    llego = max(0.0, ms - PEGA - VUELO) if x else 0.0
    infla = 1.1 * math.exp(-llego / 330) * math.cos(llego / 150) + .2 if x and x['res'] == 'gol' and v >= 1 else 0
    G._red(s, CX, Z, fin, infla, (120, 120, 120))
    vuela = x['vuela'] if x else 'centro'
    if portero is not None:
        gx = _sitio_portero(ms, vuela) if x else CX + 26 * math.sin(ms / 380)
        pose = _pose_portero(ms, vuela, x['res'] != 'gol') if x else VV._vaiven(G.ESPERA, G.AGACHADO, ms, 300)
        if not x:
            d['venia'] = (gx, pose)
        elif ms < 220 and d.get('venia'):                         # sigue desde donde estaba cuando elegiste
            u = _suave(ms / 220)
            gx, pose = _mix(d['venia'][0], gx, u), VV.E.intermedia(d['venia'][1], pose, u)
        pygame.draw.ellipse(s, (120, 120, 120), (gx - 60, G.PISO - 8, 120, 16))
        marioneta.de(portero, vuela == 'izq').dibujar(s, pose, gx, G.PISO, ZP)
    if x and v > 0:
        u = _01(v)
        bx, by, r = _mix(CX, fin[0], _frena(u)), _mix(ALTO_L + 30, fin[1], u) - 70 * math.sin(u * math.pi) * (1 if x['lado'] != 'centro' else .4), _mix(40, 14, _frena(u))
        if v >= 1:
            q = llego / 1000
            if x['res'] == 'gol':
                by = min(G.PISO - 14, by + 900 * q * q)
            elif x['res'] == 'fuera':
                r = max(4, 14 - 16 * q)
                bx, by = bx + SIGNO[x['lado']] * 120 * q, by - 60 * q
            else:                                                   # el palo o las manos la devuelven
                lado = -SIGNO[x['lado']] or 1
                bx, by, r = bx + lado * 260 * q, min(G.PISO + 40, by - 200 * q + 620 * q * q), 14 + 14 * min(1.0, q)
        G._balon(s, bx, by, r, ms * .6)
        if v >= 1 and llego < 300:
            G._estrella(s, *fin, 130 * _rebote(llego / 170) * (1 - _acelera(llego / 300)), M.PAPEL, 13, .1, 5)
    screen.blit(s, R_ARCO, (0, VER, *R_ARCO.size))
    if d.get('lluvia'):
        G.lluvia(screen, R_ARCO, pygame.time.get_ticks(), 50, R_ARCO.bottom - 40)
    if d['fase'] == 'elige':
        for i in range(3):
            z = _zona(i)
            if i == d['lado']:
                velo = M.capa(('zona', z.size), lambda: _velo(z.size))
                screen.blit(velo, z)
                pygame.draw.rect(screen, M.ROJO, z, 5)
                if i != 1:
                    M.signo(screen, '←→'[i // 2], pygame.Rect(z.centerx - 34, z.y + 18, 68, 60), M.ROJO)
            else:
                pygame.draw.rect(screen, M.TINTA, z, 2)
    pygame.draw.rect(screen, M.TINTA, R_ARCO, M.BORDE)


def _velo(tam: tuple) -> pygame.Surface:
    s = pygame.Surface(tam, pygame.SRCALPHA)
    s.fill((*M.ROJO, 60))
    return s


def _pateador(screen, d: dict, p, ms: float) -> None:
    pygame.draw.rect(screen, M.TONO, R_PATEA)
    antes = screen.get_clip()
    screen.set_clip(R_PATEA)
    c = VV.Cuadro(screen, R_PATEA, CAMARA)
    tiro = d['fase'] == 'tiro'
    suelo = round(c.m(0, 676)[1])
    if tiro and ms < PEGA + 300:
        c.rapidas(ms, .8)
    pygame.draw.rect(screen, M.PAPEL, (R_PATEA.x, suelo, R_PATEA.width, 200))
    pygame.draw.line(screen, M.TINTA, (R_PATEA.x, suelo), (R_PATEA.right, suelo), 3)
    x = _x_pateador(ms) if tiro else 345
    c.sombra(x, 120)
    if tiro and PEGA - 60 < ms < PEGA + 240:
        c.golpe(690, 650, ms - PEGA + 60, 210)
    quieto = VV._vaiven(POSES['pose'], POSES['parado'], ms, 1200)
    pose = VV.E.intermedia(quieto, _pose_pateador(ms, d['x']['res'] == 'gol'), _suave(ms / 200)) if tiro else quieto
    c.muneco(p, pose, x)
    if not tiro or ms < PEGA:
        c.balon(690, 655)
    elif ms < PEGA + 300:
        c.balon(690 + (ms - PEGA) * 3.2, 655 - (ms - PEGA) * .9, ms)
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, R_PATEA, M.BORDE)


def _marcador(screen, d: dict) -> None:
    r, t = R_MARCADOR, d['t']
    pygame.draw.rect(screen, M.TINTA, r)
    tuyos, suyos = T.marcador(t)
    if d['fase'] == 'tiro' and d['x']['res'] == 'gol' and pygame.time.get_ticks() - d['desde'] < SELLO:      # todavía no ha entrado
        tuyos, suyos = tuyos - d['x']['mio'], suyos - (not d['x']['mio'])
    n = max(T.RONDAS, T.ronda(t) if not T.terminada(t) else max(x['ronda'] for x in t['tiros']))
    desde = max(0, n - T.RONDAS)
    for s, mio, goles in ((-1, True, tuyos), (1, False, suyos)):
        eq = d['equipos'][0 if (d['mio'] if mio else d['su']) == 'l' else 1]
        ancla = 'midleft' if s < 0 else 'midright'
        x = r.x + 20 if s < 0 else r.right - 20
        M.insignia(screen, eq, (x - s * 26, r.centery), 58)
        M.texto(screen, eq.nombre, (x - s * 70, r.y + 28), 24, 'negrita', M.PAPEL, ancla, 400, 15)
        M.texto(screen, goles, (r.centerx + s * 62, r.centery + 4), 84, 'titulo', M.PAPEL, 'center')
        tiros = [x_ for x_ in t['tiros'] if x_['mio'] is mio]
        for i in range(T.RONDAS):
            cx, cy = x - s * (82 + i * 34), r.y + 64
            k = desde + i
            if k < len(tiros) and not (d['fase'] == 'tiro' and tiros[k] is d['x'] and pygame.time.get_ticks() - d['desde'] < SELLO):
                gol = tiros[k]['res'] == 'gol'
                pygame.draw.circle(screen, M.PAPEL if gol else M.ROJO, (cx, cy), 12)
                M.signo(screen, '✓' if gol else '✗', pygame.Rect(cx - 6, cy - 6, 12, 12), M.TINTA if gol else M.PAPEL)
            else:
                pygame.draw.circle(screen, M.GRIS_CLARO, (cx, cy), 12, 2)
    M.texto(screen, "-", (r.centerx, r.centery), 60, 'titulo', M.PAPEL, 'center')


def _abajo(screen, d: dict, mio: bool, mouse_pos) -> None:
    r, t = R_ABAJO, d['t']
    M.vineta(screen, r)
    j = T.cobrador(t)
    ronda = "Muerte súbita" if T.ronda(t) > T.RONDAS else f"Ronda {T.ronda(t)} de {T.RONDAS}"
    if mio:
        M.texto(screen, f"{ronda}. ¿Quién patea?", (r.x + 16, r.y + 30), 24, 'negrita', ancla='midleft')
        for i, q in enumerate(T.disponibles(t)[:6]):
            z = rect_cobrador(i)
            M.boton(screen, z, f"{getattr(q, 'apellido', '?')}  {getattr(q, 'penales', 0)}", z.collidepoint(mouse_pos), marcado=q is j, px=18)
    else:
        M.texto(screen, f"{ronda}. Patea {getattr(j, 'nombre_completo', None) or getattr(j, 'apellido', 'el rival')}", (r.x + 16, r.y + 30), 24, 'negrita', ancla='midleft', ancho=580, minimo=16)
        fuerte = T.NOMBRE_LADO[T.lado_fuerte(j)]
        M.parrafo(screen, f"Penales {getattr(j, 'penales', 0)}. Tu segundo entrenador lo tiene visto: casi siempre la busca {'al' if fuerte == 'centro' else 'a la'} {fuerte}.",
                  (r.x + 16, r.y + 56, 570, 80), 19, 'texto')
    M.texto(screen, "¿A dónde la mandas?" if mio else "¿A dónde se tira tu portero?", (rect_lado(0).x, r.y + 18), 19, 'negrita', M.GRIS, 'midleft')
    for i, l in enumerate(T.LADOS):
        z = rect_lado(i)
        M.boton(screen, z, T.NOMBRE_LADO[l].capitalize(), z.collidepoint(mouse_pos), marcado=i == d['lado'], px=23)
    M.texto(screen, "← → lado · ↑ ↓ quién · Enter tira" if mio else "← → lado · Enter se tira", (rect_lado(0).x, R_SOLA.centery), 16, 'texto', M.GRIS, 'midleft', 380)
    M.boton(screen, R_SOLA, "Que se resuelva sola", R_SOLA.collidepoint(mouse_pos), px=18)


def _relato(screen, d: dict, ms: float) -> None:
    """Debajo, qué pasó; sobre el arco, el sello."""
    x = d['x']
    M.vineta(screen, R_ABAJO, M.TINTA)
    quien = getattr(x['jugador'], 'apellido', 'El cobrador')
    if ms < SELLO:
        M.texto(screen, f"{quien} toma carrera…", R_ABAJO.center, 40, 'titulo', M.PAPEL, 'center', 1100)
        return
    lado = {'izq': "a la izquierda", 'centro': "al centro", 'der': "a la derecha"}
    acerto = x['lado'] == x['vuela']
    frase = {'gol': f"{quien} la mandó {lado[x['lado']]}" + (". El portero adivinó y ni así." if acerto else f". El portero se tiró {lado[x['vuela']]}."),
             'ataja': f"El portero adivinó: {lado[x['lado']]} y con las dos manos.", 'palo': f"{quien} le pegó al fierro. Todavía está sonando.",
             'fuera': f"{quien} la mandó a la tribuna. Alguien se lleva balón gratis."}[x['res']]
    M.texto(screen, frase, R_ABAJO.center, 30, 'negrita', M.PAPEL, 'center', 1180, 18)
    bueno = (x['res'] == 'gol') is x['mio']
    s = M.capa(('sello penal', x['res'], bueno), lambda: _sello(CAE[x['res']], M.ROJO if bueno else M.TINTA))
    k = _mix(1.9, .74, _acelera(_01((ms - SELLO) / 200)))
    corre = 190 if x['vuela'] == 'izq' else -190                      # al otro lado del portero: no le tapa la cara
    q = pygame.transform.rotozoom(s, 5, k)
    screen.set_clip(R_ARCO)
    screen.blit(q, q.get_rect(center=(R_ARCO.centerx + corre, R_ARCO.y + 96)))
    screen.set_clip(None)


def _sello(t: str, color) -> pygame.Surface:
    w, h = M.fuente(110, 'titulo').size(t)
    s = pygame.Surface((w + 70, h + 18), pygame.SRCALPHA)
    M.poligono(s, [(20, 0), (s.get_width(), 0), (s.get_width() - 20, s.get_height()), (0, s.get_height())], M.PAPEL)
    M.poligono(s, [(25, 6), (s.get_width() - 8, 6), (s.get_width() - 25, s.get_height() - 6), (8, s.get_height() - 6)], color)
    M.texto(s, t, (s.get_width() // 2, s.get_height() // 2 + 5), 110, 'titulo', M.PAPEL, 'center')
    return s


def _final(screen, d: dict, ms: float, mouse_pos) -> None:
    gane, (a, b) = T.gane(d['t']), T.marcador(d['t'])
    fondo, letra = (M.ROJO, M.PAPEL) if gane else (M.TINTA, M.PAPEL)
    screen.fill(fondo)
    G._rayos(screen, 640, 330, (150, 20, 26) if gane else (40, 40, 40), 30, 420, ms / 5200, 1.0)
    ult = next((x for x in reversed(d['t']['tiros']) if x['mio']), None)
    j = ult['jugador'] if ult else None
    if j is not None:
        p = d['reparto'].de(j, d['mio'])
        pose = VV._vaiven(G.ALZA_PUNO, G.BAJA_PUNO, ms, 260) if gane else VV._vaiven(POSES['abatido'], POSES['lamento'], ms, 1100)
        marioneta.de(p, False).dibujar(screen, pose, 270, 660, .86)
    M.texto(screen, "¡GANASTE LA TANDA!" if gane else "SE ACABÓ", (890, 200), 96, 'titulo', letra, 'center', 720, 50)
    M.texto(screen, f"{a} - {b}", (890, 360), 190, 'titulo', letra, 'center')
    M.texto(screen, "Los penales no son lotería. Hoy sí se notó quién mandó." if gane else "Dicen que los penales son lotería. Tú no compraste boleto.",
            (890, 500), 23, 'negrita', letra, 'center', 720, 15)
    M.boton(screen, R_SEGUIR.move(250, 0), "Continuar", R_SEGUIR.move(250, 0).collidepoint(mouse_pos), px=26)


# ════════════════════════════════════════════════════════════ el turno
def _tirar(d: dict) -> None:
    t, lado = d['t'], T.LADOS[d['lado']]
    d['x'] = T.patear(t, lado) if T.turno_mio(t) else T.atajar(t, lado)
    d['fase'], d['desde'], d['sono'] = 'tiro', pygame.time.get_ticks(), False


def _despues(d: dict, animada: bool) -> None:
    """Se acabó un tiro: el que sigue, la página del gol que define o el final."""
    t, x, ahora = d['t'], d['x'], pygame.time.get_ticks()
    d['desde'], d['lado'] = ahora, 1
    if not T.terminada(t):
        d['fase'] = 'elige'
        return
    d['fase'] = 'fin'
    if x['res'] != 'gol' or not animada or x['jugador'] is None:
        return
    try:
        lado = d['mio'] if x['mio'] else d['su']
        a, b = T.marcador(t)
        antes = (a - 1, b) if x['mio'] else (a, b - 1)
        antes = antes if d['mio'] == 'l' else antes[::-1]
        p = G.plan({'tipo': 'gol', 'minuto': 0, 'penal': True, 'detalle': "panenka" if x['lado'] == 'centro' else "", 'jugador': x['jugador'],
                    'portero': t['porteros'][1 if x['mio'] else 0]}, (x['jugador'], lado), lado, antes, d['mio'])
        p.update(lema="¡DEFINE LA TANDA!", en_tanda=True)
        d['plan'], d['fase'] = p, 'pagina'
    except Exception as e:
        logger.error(f"penales: no se pudo armar la página del último gol: {e}", exc_info=True)


def paso(screen, d: dict, estado: dict, teclas: list, clic, mouse_pos) -> bool:
    """Un cuadro de la tanda. True cuando el jugador cierra el resultado."""
    t, animada = d['t'], bool(estado.get('animaciones', True))
    ms = pygame.time.get_ticks() - d['desde']
    acepta = any(k in navegacion.ACEPTAR for k in teclas)
    if d['fase'] == 'elige':
        mio = T.turno_mio(t)
        if (clic and R_SOLA.collidepoint(clic)) or pygame.K_a in teclas:
            T.resolver(t)
            d['fase'], d['desde'] = 'fin', pygame.time.get_ticks()
            teclas, clic = [], None
        else:
            for i in range(3):
                if clic and (rect_lado(i).collidepoint(clic) or _zona(i).collidepoint(clic)):
                    d['lado'], acepta = i, True
                elif _zona(i).collidepoint(mouse_pos) and mouse_pos != d.get('raton'):
                    d['lado'] = i
            d['raton'] = mouse_pos
            if mio:
                libres = T.disponibles(t)[:6]
                for i, j in enumerate(libres):
                    if clic and rect_cobrador(i).collidepoint(clic):
                        T.elegir(t, j)
                i = next((i for i, j in enumerate(libres) if j is T.cobrador(t)), 0)
                for k in teclas:
                    if k in (pygame.K_UP, pygame.K_DOWN):
                        i = (i + (1 if k == pygame.K_DOWN else -1)) % len(libres)
                        T.elegir(t, libres[i])
            for k in teclas:
                if k in (pygame.K_LEFT, pygame.K_RIGHT):
                    d['lado'] = max(0, min(2, d['lado'] + (1 if k == pygame.K_RIGHT else -1)))
                elif pygame.K_1 <= k <= pygame.K_3:
                    d['lado'], acepta = k - pygame.K_1, True
            if acepta:
                _tirar(d)
                ms = 0
    elif d['fase'] == 'tiro':
        if not animada:
            ms = max(ms, SELLO + 900)
        if ms >= SELLO - 120 and not d['sono']:
            d['sono'] = True
            if d['x']['res'] == 'gol':
                sonidos.gol(d['x']['mio'])
        if ms >= MS_TIRO or ((acepta or clic) and ms > SELLO + 350):
            _despues(d, animada)
            ms = 0
    elif d['fase'] == 'pagina':
        if ms >= G.duracion(d['plan'], animada) or acepta or clic:
            d['fase'], d['desde'], ms = 'fin', pygame.time.get_ticks(), 0
    elif d['fase'] == 'fin' and ms > 350 and (acepta or pygame.K_ESCAPE in teclas or (clic and R_SEGUIR.move(250, 0).collidepoint(clic))):
        return True

    navegacion.modal()
    navegacion.propio()
    if d['fase'] == 'pagina':
        G.dibujar(screen, d['plan'], d['reparto'], d['equipos'], ms, animada)
        return False
    if d['fase'] == 'fin':
        _final(screen, d, ms, mouse_pos)
        return False
    M.papel(screen)
    pateador, portero, mio = _personas(d)
    _alistar(d, pateador, portero)
    _marcador(screen, d)
    _pateador(screen, d, pateador, ms)
    _arco(screen, d, portero, ms)
    if d['fase'] == 'tiro':
        _relato(screen, d, ms)
    else:
        _abajo(screen, d, mio, mouse_pos)
    return False
