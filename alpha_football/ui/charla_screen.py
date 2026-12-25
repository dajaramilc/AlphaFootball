# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA CHARLA, EN PANTALLA
Tu técnico frente al vestuario: tres tonos, y después cómo le cayó a cada uno. Las reglas están en charla.py.
Teclado: ← → tono · 1 2 3 o Enter lo dice · Esc sin charla.

- abrir(...) arma la charla · paso(screen, d, estado, teclas, clic, ratón, decir) la atiende y la dibuja: True al terminar.
"""
from __future__ import annotations

import logging
import math

import pygame

from alpha_football import charla as CH
from alpha_football.ui import fondos, gol_animado as G, manga as M, marioneta, muneco as Y, navegacion, personajes as PJ, vineta_viva as VV, vinetas as V
from alpha_football.ui.esqueleto import POSES
from alpha_football.ui.muneco import ruido

logger = logging.getLogger(__name__)

R_ESCENA = pygame.Rect(20, 64, 1240, 434)
R_SIN = M.R_VOLVER
R_LISTA = pygame.Rect(20, 508, 836, 198)
R_EFECTO = pygame.Rect(868, 508, 392, 132)
R_SEGUIR = pygame.Rect(868, 650, 392, 56)
# el equipo entero alrededor del técnico: (x, piso, escala) dentro de la escena; los primeros son los mejores
CERCA = ((382, 446, .43), (862, 446, .43), (226, 452, .44), (1018, 452, .44))
FONDO = ((478, 380, .33), (764, 380, .33), (312, 378, .33), (926, 378, .33), (150, 376, .33), (1088, 376, .33))
ESPALDAS = ((64, 640, .80), (1174, 640, .80))
DT = (617, 572, .76)
MS_GENTE = 80                    # cada cuánto se vuelve a pintar al equipo: son muchos y se mueven despacio
QUIETOS = ('cruzado', 'parado', 'pose', 'cruzado', 'parado', 'pose')
GESTO = {None: (POSES['muestra'], POSES['parado'], 900), 'calmar': (POSES['muestra'], G.ESPERA, 700),
         'exigir': (POSES['senala'], POSES['tarjeta'], 330), 'motivar': (G.ALZA_PUNO, G.BAJA_PUNO, 260)}
TITULO = {'ganando': "Vas ganando", 'empate': "Van empatados", 'perdiendo': "Vas perdiendo"}


def rect_tono(i: int) -> pygame.Rect:
    return pygame.Rect(20 + i * 418, 508, 404, 198)


def abrir(estado: dict, momento: str, once: list, rival, dif: int = 0, fav: int = 0, reparto=None, lado: str = 'l') -> dict:
    """`once`: los que están escuchando. `dif`: por cuántos goles vas (en el descanso)."""
    todos = sorted(once, key=lambda j: -int(getattr(j, 'overall', 0) or 0))[:len(CERCA) + len(FONDO) + len(ESPALDAS)]
    todos = todos[:len(CERCA)] + todos[len(CERCA) + len(ESPALDAS):] + todos[len(CERCA):len(CERCA) + len(ESPALDAS)]      # los de espaldas, al final
    return {'momento': momento, 'dif': dif, 'fav': fav, 'rival': getattr(rival, 'nombre', ''), 'cursor': 0, 'res': None, 'desde': pygame.time.get_ticks(),
            'n': len(once) + abs(dif) + int(estado.get('temporada', 1) or 1), 'once': list(once), 'todos': todos, 'dt': V.tecnico(estado),
            'gente': [reparto.de(j, lado) for j in todos] if reparto is not None else []}


def _repartir(d: dict) -> tuple:
    """([(índice, persona, sitio)] de los que se ven de frente, de atrás hacia adelante; y los que están de espaldas)."""
    gente = list(enumerate(d['gente']))
    n = max(0, len(gente) - len(ESPALDAS)) if len(gente) > len(CERCA) + len(ESPALDAS) else len(gente)
    frente = [(i, p, s) for (i, p), s in zip(gente[:n], CERCA + FONDO)]
    return frente[len(CERCA):] + frente[:len(CERCA)], [(i, p, s) for (i, p), s in zip(gente[n:], ESPALDAS)]


def _pose(i: int, r, t: float) -> dict:
    if not r:
        q = POSES[QUIETOS[i % len(QUIETOS)]]
        return VV._vaiven(q, {**q, 'to': q.get('to', 0) + 3, 'ca': q.get('ca', 0) + 4}, t + i * 400, 900)
    if r > 0:
        return VV._vaiven(*((G.ALZA_PUNO, G.BAJA_PUNO) if i % 2 else (G.ABRE, G.ABRE2)), t + i * 130, 300)
    return VV._vaiven(POSES['abatido'], POSES['lamento'], t + i * 300, 1100)


def _actuar(d: dict, tono, reac: dict):
    """Todos los movimientos, para dejar listas las piezas antes de mostrarlas."""
    def f(c, t):
        c.muneco(d['dt'], VV._vaiven(*GESTO[tono][:2], t, GESTO[tono][2]), 0)
        for i, p, (x, _y, _z) in _repartir(d)[0]:
            c.muneco(p, _pose(i, reac.get(i), t), 0, espejo=x > DT[0])
    return f


def _de_espaldas(p, r, espejo: bool) -> pygame.Surface:
    """El compañero que tapa la esquina: de espaldas, en sombra."""
    pose = 'puno' if (r or 0) > 0 else 'abatido' if (r or 0) < 0 else 'pose'
    z = ESPALDAS[0][2]

    def crear():
        k = z * 1.5
        c = Y.Tinta((round(900 * k), round(1000 * k)), (-k if espejo else k, 0, 0, k, 450 * k, 960 * k))
        q = POSES[pose]
        h, talla = Y.huesos({**q, 'x': 0}, Y._talla(p)), Y._talla(p)
        with c.con(0, h['cadera'][1] - Y.PISO, 0, talla * Y.ALTO):
            Y.figura(c, p, q, espejo=espejo, espalda=True, testa=lambda q: PJ.nuca(q, p.rasgos))
        c.s.fill((120, 120, 120, 255), special_flags=pygame.BLEND_RGBA_MULT)
        s = Y.filo(c.s, 5, (225, 225, 225))
        return pygame.transform.smoothscale(s, (round(900 * z), round(1000 * z)))
    return M.capa(('charla espaldas', p.clave, pose, espejo), crear)


def _luz(tam: tuple, x: int, ancho: int, alfa: int) -> pygame.Surface:
    """La lámpara del vestuario: un cono suave que cae sobre el técnico."""
    s = pygame.Surface((tam[0] // 4, tam[1] // 4), pygame.SRCALPHA)
    for k in range(10):
        q, capa = 1 - k * .085, pygame.Surface(s.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(capa, (255, 255, 255, alfa // 10), [((x - 50 * q) / 4, 0), ((x + 50 * q) / 4, 0), ((x + ancho * q) / 4, tam[1] / 4), ((x - ancho * q) / 4, tam[1] / 4)])
        s.blit(capa, (0, 0))
    return pygame.transform.smoothscale(s, tam)


def _vestuario() -> pygame.Surface:
    """El vestuario a media luz: el fondo pintado o, si falta, casilleros con camisetas colgadas."""
    r = R_ESCENA
    s = pygame.Surface(r.size)
    s.fill((40, 40, 40))
    if not fondos.poner(s, 'vestuario', (-30, -190, r.width + 60, (r.width + 60) * .625), (0, 95)):
        for i in range(15):
            x = 8 + i * 84
            pygame.draw.rect(s, (92, 92, 92), (x, 20, 78, 300))
            pygame.draw.rect(s, (30, 30, 30), (x, 20, 78, 300), 3)
            pygame.draw.rect(s, (52, 52, 52), (x + 8, 70, 62, 220))
            M.poligono(s, [(x + 20, 92), (x + 58, 92), (x + 72, 122), (x + 58, 130), (x + 58, 190), (x + 20, 190), (x + 20, 130), (x + 6, 122)], (150, 150, 150))
        pygame.draw.rect(s, (24, 24, 24), (0, 318, r.width, 16))
        pygame.draw.rect(s, (110, 110, 110), (0, 334, r.width, 100))
    s.blit(_luz(r.size, DT[0], 420, 120), (0, 0))
    return s


def _penumbra(tam: tuple) -> pygame.Surface:
    """Los costados y el pie, a oscuras."""
    s = pygame.Surface((62, 22), pygame.SRCALPHA)
    for x in range(62):
        for y in range(22):
            lado = min(1, abs(x - 30.5) / 31)
            s.set_at((x, y), (0, 0, 0, round(min(200, 170 * lado ** 2.2 + 60 * max(0, y - 14) / 8))))
    return pygame.transform.smoothscale(s, tam)


_capas: dict = {}


def _al_dia(cual: str, firma: tuple, tam: tuple, pintar) -> pygame.Surface:
    """La capa `cual`, repintada solo si cambió su firma."""
    s, antes = _capas.get(cual, (None, None))
    if s is None or s.get_size() != tam:
        s, antes = pygame.Surface(tam), None
    if antes != firma:
        pintar(s)
        _capas[cual] = (s, firma)
    return s


def _equipo(d: dict, tam: tuple, tono, reac: dict, t: float) -> pygame.Surface:
    """El vestuario con todos menos el técnico: los de atrás se repintan la mitad de las veces."""
    frente, espaldas = _repartir(d)
    firma, corte = (id(d), tuple(reac.items())), len(frente) - len(CERCA)

    def uno(s, i, p, sitio):
        x, y, z = sitio
        pygame.draw.ellipse(s, (18, 18, 18), (x - 150 * z, y - 9, 300 * z, 20))
        marioneta.de(p, x > DT[0]).dibujar(s, _pose(i, reac.get(i), t), x, y, z)

    def lejos(s):
        s.blit(M.capa(('vestuario',), _vestuario), (0, 0))
        if tono in ('exigir', 'motivar'):
            _fuerza(s, tono, t)
        for q in frente[:max(0, corte)]:
            uno(s, *q)
        s.blit(M.capa(('charla lejos', tam), lambda: _velo(tam, 60)), (0, 0))

    def todos(s):
        s.blit(_al_dia('lejos', firma + (int(t // (2 * MS_GENTE)),), tam, lejos), (0, 0))
        for q in frente[max(0, corte):]:
            uno(s, *q)
        s.blit(M.capa(('charla penumbra', tam), lambda: _penumbra(tam)), (0, 0))
        for i, p, (x, y, z) in espaldas:
            img = _de_espaldas(p, reac.get(i), x > DT[0])
            s.blit(img, (x - img.get_width() // 2, y - round(960 * z) + round(4 * math.sin(t / 700 + i))))
    return _al_dia('todos', firma + (int((t + MS_GENTE / 2) // MS_GENTE),), tam, todos)


def _fuerza(s, tono: str, t: float) -> None:
    """Líneas que salen del técnico cuando aprieta o levanta: nacen de un golpe y tiemblan."""
    x, y = DT[0], 170
    for i in range(34):
        a = 2 * math.pi * (i + ruido(i + 3) * .7) / 34
        de, g = 190 + 110 * ruido(i + 40) + 16 * math.sin(t / 60 + i), .010 + .020 * ruido(i + 9)
        M.poligono(s, [(x + math.cos(a) * de, y + math.sin(a) * de), (x + math.cos(a - g) * 900, y + math.sin(a - g) * 900),
                       (x + math.cos(a + g) * 900, y + math.sin(a + g) * 900)], M.ROJO if tono == 'exigir' and i % 3 == 0 else M.PAPEL)


def _velo(tam: tuple, fuerza: int) -> pygame.Surface:
    s = pygame.Surface(tam, pygame.SRCALPHA)
    s.fill((0, 0, 0, fuerza))
    return s


def _tecnico(screen, r: pygame.Rect, d: dict, tono, t: float) -> None:
    """El técnico en primer plano, con el polvo flotando en la luz."""
    x, y, z = DT
    a, b, ms = GESTO[tono]
    marioneta.de(d['dt'], False).dibujar(screen, VV._vaiven(a, b, t, ms), r.x + x, r.y + y, z)
    for i in range(16):
        u = (t / 9000 + ruido(i + 5)) % 1
        px, py = r.x + x + (ruido(i + 60) - .5) * 420 + 16 * math.sin(t / 900 + i), r.y + r.height * (1 - u)
        pygame.draw.circle(screen, (235, 235, 235), (px, py), 1 + i % 2)


def _globo(screen, t: str) -> None:
    """Lo que dice el técnico."""
    r = pygame.Rect(R_ESCENA.x + 772, R_ESCENA.y + 12, 356, 88)              # arriba de las cabezas, al lado del técnico
    pts = [(r.x + 4, r.y + 40), (r.x - 40, r.y + 84), (r.x + 34, r.bottom - 6)]
    pygame.draw.rect(screen, M.TINTA, r.inflate(8, 8), border_radius=30)
    M.poligono(screen, [(pts[0][0] - 2, pts[0][1] - 7), (pts[1][0] - 11, pts[1][1] + 5), (pts[2][0] + 4, pts[2][1] + 9)], M.TINTA)
    pygame.draw.rect(screen, M.PAPEL, r, border_radius=26)
    M.poligono(screen, pts, M.PAPEL)
    ls, px = M.lineas_que_caben(t, r.width - 36, 24, 'negrita', 4, 17)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.centerx, r.centery + round((i - (len(ls) - 1) / 2) * px * 1.12)), px, 'negrita', ancla='center')


def _tarjeta(screen, i: int, tono: str, d: dict, elegida: bool) -> None:
    r = rect_tono(i)
    M.vineta(screen, r, M.TINTA if elegida else M.PAPEL)
    letra, suave = (M.PAPEL, M.GRIS_CLARO) if elegida else (M.TINTA, M.GRIS)
    if elegida:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 10, r.height))
    navegacion.registrar(r, CH.NOMBRE[tono])
    M.texto(screen, i + 1, (r.right - 34, r.y + 34), 48, 'titulo', suave, 'center')
    M.texto(screen, CH.NOMBRE[tono], (r.x + 28, r.y + 36), 50, 'titulo', letra, 'midleft')
    M.parrafo(screen, CH.PARA_QUE[tono], (r.x + 28, r.y + 66, r.width - 56, 50), 18, 'texto', letra)
    M.parrafo(screen, f"«{CH.frase(d['momento'], d['dif'], tono, d['n'])}»", (r.x + 28, r.y + 120, r.width - 56, 74), 19, 'negrita', letra)


def _resultado(screen, d: dict, mouse_pos) -> None:
    res = d['res']
    M.vineta(screen, R_LISTA)
    ancho, alto = (R_LISTA.width - 20) // 3, (R_LISTA.height - 16) // 4
    for i, (j, r) in enumerate(res['reacciones'][:12]):
        q = pygame.Rect(R_LISTA.x + 10 + (i // 4) * ancho, R_LISTA.y + 8 + (i % 4) * alto, ancho - 6, alto - 4)
        caja = pygame.Rect(q.x + 4, q.centery - 17, 46, 34)
        pygame.draw.rect(screen, M.TINTA if r > 0 else M.ROJO if r < 0 else M.PISTA, caja)
        M.texto(screen, f"{r:+d}" if r else "0", caja.center, 20, 'negrita', M.PAPEL if r else M.TINTA, 'center')
        M.texto(screen, getattr(j, 'apellido', '') or getattr(j, 'nombre', ''), (caja.right + 10, q.centery - 10), 19, 'negrita', ancla='midleft', ancho=q.right - caja.right - 14, minimo=14)
        M.texto(screen, CH.que_dijo(j, res['tono'], r), (caja.right + 10, q.centery + 11), 15, 'texto', M.GRIS, 'midleft', q.right - caja.right - 14, 12)
    e = R_EFECTO
    M.vineta(screen, e, M.TINTA)
    M.parrafo(screen, res['texto'], (e.x + 20, e.y + 12, e.width - 40, 62), 26, 'negrita', M.PAPEL)
    M.parrafo(screen, res['efecto'], (e.x + 20, e.y + 78, e.width - 40, 50), 19, 'texto', M.GRIS_CLARO)
    M.boton(screen, R_SEGUIR, "A la cancha", R_SEGUIR.collidepoint(mouse_pos), principal=True, px=26)


def paso(screen, d: dict, estado: dict, teclas: list, clic, mouse_pos, decir) -> bool:
    """Un cuadro de la charla. `decir(tono)` aplica las reglas y devuelve lo que pasó (charla.dar)."""
    elegido = None
    if d['res'] is None:
        for i in range(3):
            if rect_tono(i).collidepoint(mouse_pos) and mouse_pos != d.get('raton'):
                d['cursor'] = i
            if clic and rect_tono(i).collidepoint(clic):
                elegido = i
        d['raton'] = mouse_pos
        for k in teclas:
            if k in (pygame.K_LEFT, pygame.K_RIGHT):
                d['cursor'] = (d['cursor'] + (1 if k == pygame.K_RIGHT else -1)) % 3
            elif pygame.K_1 <= k <= pygame.K_3:
                elegido = k - pygame.K_1
            elif k in navegacion.ACEPTAR:
                elegido = d['cursor']
            elif k == pygame.K_ESCAPE:
                return True
        if clic and R_SIN.collidepoint(clic):
            return True
        if elegido is not None:
            tono = CH.TONOS[elegido]
            d['res'], d['desde'] = decir(tono), pygame.time.get_ticks()
            d['reac'] = {i: next((r for q, r in d['res']['reacciones'] if q is j), 0) for i, j in enumerate(d['todos'])}
    elif any(k in navegacion.ACEPTAR + (pygame.K_ESCAPE,) for k in teclas) or (clic and R_SEGUIR.collidepoint(clic)):
        return True
    _dibujar(screen, d, estado, mouse_pos)
    return False


def _dibujar(screen, d: dict, estado: dict, mouse_pos) -> None:
    navegacion.modal()
    navegacion.propio()
    M.papel(screen)
    g, res = CH.grupo(d['momento'], d['dif']), d['res']
    detalle = f"Antes de salir contra {d['rival']}" if g == 'previa' else f"Descanso. {TITULO[g]} contra {d['rival']}"
    M.cabecera(screen, "Charla de vestuario", mouse_pos, detalle, r_volver=R_SIN if res is None else None, t_volver="Sin charla")
    M.vineta(screen, R_ESCENA)
    adentro = R_ESCENA.inflate(-6, -6)
    tono, reac = (res['tono'], d['reac']) if res else (None, {})
    actuar = _actuar(d, tono, reac)
    clave = ('charla', d['dt'].clave, tuple(p.clave for p in d['gente']), tono, tuple(reac.items()))
    antes = screen.get_clip()
    screen.set_clip(adentro)
    if VV.alistar(clave, actuar, 2400) or d.get('viva'):
        d['viva'] = True                                          # ya hay algo pintado: desde aquí siempre se mueve
        t = pygame.time.get_ticks() - d['desde'] if estado.get('animaciones', True) else 600
        screen.blit(_equipo(d, adentro.size, tono, reac, t), adentro)
        _tecnico(screen, adentro, d, tono, t)
    else:
        screen.blit(M.capa(('vestuario',), _vestuario), adentro)
    screen.set_clip(antes)
    _globo(screen, CH.frase(d['momento'], d['dif'], tono or CH.TONOS[d['cursor']], d['n']))
    if res is None:
        for i, t in enumerate(CH.TONOS):
            _tarjeta(screen, i, t, d, i == d['cursor'])
    else:
        _resultado(screen, d, mouse_pos)
