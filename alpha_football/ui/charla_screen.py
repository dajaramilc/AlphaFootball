# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA CHARLA, EN PANTALLA
Tu técnico frente al vestuario: tres tonos, y después cómo le cayó a cada uno. Las reglas están en charla.py.
Teclado: ← → tono · 1 2 3 o Enter lo dice · Esc sin charla.

- abrir(...) arma la charla · paso(screen, d, estado, teclas, clic, ratón, decir) la atiende y la dibuja: True al terminar.
"""
from __future__ import annotations

import logging

import pygame

from alpha_football import charla as CH
from alpha_football.ui import gol_animado as G, manga as M, navegacion, vineta_viva as VV, vinetas as V
from alpha_football.ui.esqueleto import POSES

logger = logging.getLogger(__name__)

R_ESCENA = pygame.Rect(20, 64, 1240, 404)
R_SIN = M.R_VOLVER
R_LISTA = pygame.Rect(20, 480, 836, 226)
R_EFECTO = pygame.Rect(868, 480, 392, 160)
R_SEGUIR = pygame.Rect(868, 650, 392, 56)
CAMARA = (1240, 296, .42)
SITIOS = (1240, 1610, 1980, 2350)
X_DT = 330
QUIETOS = ('cruzado', 'parado', 'pose', 'cruzado')
GESTO = {None: (POSES['muestra'], POSES['parado'], 900), 'calmar': (POSES['muestra'], G.ESPERA, 700),
         'exigir': (POSES['senala'], POSES['tarjeta'], 330), 'motivar': (G.ALZA_PUNO, G.BAJA_PUNO, 260)}
TITULO = {'ganando': "Vas ganando", 'empate': "Van empatados", 'perdiendo': "Vas perdiendo"}


def rect_tono(i: int) -> pygame.Rect:
    return pygame.Rect(20 + i * 418, 480, 404, 226)


def abrir(estado: dict, momento: str, once: list, rival, dif: int = 0, fav: int = 0, reparto=None, lado: str = 'l') -> dict:
    """`once`: los que están escuchando. `dif`: por cuántos goles vas (en el descanso)."""
    cuatro = sorted(once, key=lambda j: -int(getattr(j, 'overall', 0) or 0))[:4]
    return {'momento': momento, 'dif': dif, 'fav': fav, 'rival': getattr(rival, 'nombre', ''), 'cursor': 0, 'res': None, 'desde': pygame.time.get_ticks(),
            'n': len(once) + abs(dif) + int(estado.get('temporada', 1) or 1), 'once': list(once), 'cuatro': cuatro, 'dt': V.tecnico(estado),
            'gente': [reparto.de(j, lado) for j in cuatro] if reparto is not None else []}


def _actuar(d: dict, tono, reac: dict):
    def f(c, t):
        a, b, ms = GESTO[tono]
        c.sombra(X_DT, 150)
        c.muneco(d['dt'], VV._vaiven(a, b, t, ms), X_DT)
        for i, (p, x) in enumerate(zip(d['gente'], SITIOS)):
            r = reac.get(i)
            c.sombra(x, 140)
            if r is None or r == 0:
                q = POSES[QUIETOS[i]]
                c.muneco(p, VV._vaiven(q, {**q, 'to': q.get('to', 0) + 3, 'ca': q.get('ca', 0) + 4}, t + i * 400, 900), x, espejo=True)
            elif r > 0:
                c.muneco(p, VV._vaiven(*((G.ALZA_PUNO, G.BAJA_PUNO) if i % 2 else (G.ABRE, G.ABRE2)), t + i * 130, 300), x, espejo=True)
            else:
                c.muneco(p, VV._vaiven(POSES['abatido'], POSES['lamento'], t + i * 300, 1100), x, espejo=True)
    return f


def _vestuario() -> pygame.Surface:
    """Casilleros, banca y piso."""
    r = R_ESCENA
    s = pygame.Surface(r.size)
    s.fill(M.TONO)
    from alpha_football.ui import fondos
    if not fondos.poner(s, 'vestuario', (0, -120, r.width, r.width * .625), (255, 110)):
        for i in range(15):
            x = 8 + i * 84
            pygame.draw.rect(s, M.PAPEL, (x, 26, 76, 262))
            pygame.draw.rect(s, M.TINTA, (x, 26, 76, 262), 2)
            for k in range(3):
                pygame.draw.line(s, M.TINTA, (x + 20, 46 + k * 9), (x + 56, 46 + k * 9), 2)
            pygame.draw.circle(s, M.TINTA, (x + 64, 160), 3)
        pygame.draw.rect(s, M.TINTA, (0, 300, r.width, 14))
        M.trama(s, (0, 26, r.width, 262), paso=9, radio=1.2)
    pygame.draw.rect(s, M.PAPEL, (0, 340, r.width, 70))
    pygame.draw.line(s, M.TINTA, (0, 340), (r.width, 340), 3)
    return s


def _globo(screen, t: str) -> None:
    """Lo que dice el técnico."""
    r = pygame.Rect(R_ESCENA.x + 288, R_ESCENA.y + 14, 278, 112)            # entre el técnico y el arquero: no tapa cabezas
    pts = [(r.x + 26, r.bottom - 4), (r.x - 2, r.bottom + 26), (r.x + 80, r.bottom - 4)]
    pygame.draw.rect(screen, M.TINTA, r.inflate(8, 8), border_radius=30)
    M.poligono(screen, [(pts[0][0] - 6, pts[0][1]), (pts[1][0] - 7, pts[1][1] + 7), (pts[2][0] + 8, pts[2][1])], M.TINTA)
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
    M.texto(screen, i + 1, (r.right - 34, r.y + 40), 52, 'titulo', suave, 'center')
    M.texto(screen, CH.NOMBRE[tono], (r.x + 28, r.y + 42), 54, 'titulo', letra, 'midleft')
    M.parrafo(screen, CH.PARA_QUE[tono], (r.x + 28, r.y + 78, r.width - 56, 56), 18, 'texto', letra)
    M.parrafo(screen, f"«{CH.frase(d['momento'], d['dif'], tono, d['n'])}»", (r.x + 28, r.y + 142, r.width - 56, 76), 19, 'negrita', letra)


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
    M.parrafo(screen, res['texto'], (e.x + 20, e.y + 16, e.width - 40, 70), 26, 'negrita', M.PAPEL)
    M.parrafo(screen, res['efecto'], (e.x + 20, e.y + 92, e.width - 40, 56), 19, 'texto', M.GRIS_CLARO)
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
            d['reac'] = {i: next((r for q, r in d['res']['reacciones'] if q is j), 0) for i, j in enumerate(d['cuatro'])}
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
    screen.blit(M.capa(('vestuario',), _vestuario), adentro, (3, 3, *adentro.size))
    tono, reac = (res['tono'], d['reac']) if res else (None, {})
    actuar = _actuar(d, tono, reac)
    clave = ('charla', d['dt'].clave, tuple(p.clave for p in d['gente']), tono, tuple(reac.items()))
    if VV.alistar(clave, actuar, 2400) or d.get('viva'):
        d['viva'] = True                                          # ya hay algo pintado: desde aquí siempre se mueve
        t = pygame.time.get_ticks() - d['desde'] if estado.get('animaciones', True) else 600
        antes = screen.get_clip()
        screen.set_clip(adentro)
        actuar(VV.Cuadro(screen, adentro, CAMARA), t)
        screen.set_clip(antes)
    _globo(screen, CH.frase(d['momento'], d['dif'], tono or CH.TONOS[d['cursor']], d['n']))
    if res is None:
        for i, t in enumerate(CH.TONOS):
            _tarjeta(screen, i, t, d, i == d['cursor'])
    else:
        _resultado(screen, d, mouse_pos)
