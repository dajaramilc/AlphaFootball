# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL ÁLBUM DE LOGROS
La ventana que se abre en Carrera (botón LOGROS o tecla L): una medalla por logro, por secciones, con lo que llevas de cada uno.
Los ganados van en tinta con su medalla dorada y su sello de fecha; los pendientes, del que tienes más cerca al más lejano.

    abrir(estado) · manejar(estado, event) · dibujar(screen, estado)
"""
from __future__ import annotations

import math

import pygame

from alpha_football.logros import NOMBRE_METAL, metal
from alpha_football.ui import manga as M, rueda
from alpha_football.ui.trofeo_emergente import copa

R_PANEL = pygame.Rect(50, 26, 1180, 668)
SECCIONES = (('todos', "Todos"), ('titulos', "Títulos"), ('partidos', "Partidos"), ('plantel', "Plantel"), ('club', "Club"),
             ('historias', "Historias"))
COLUMNAS, FILAS = 3, 4
ANCHO, ALTO, HUECO = 372, 116, 10
Y_REJA = R_PANEL.y + 142
ORO, ORO_OSCURO = (232, 178, 44), (150, 104, 8)
CERCA = .75                                     # desde aquí un pendiente dice «¡Casi!»


def _filas(estado: dict) -> list:
    from alpha_football import logros
    return logros.para_overlay(estado)


def _avance(f: dict) -> float:
    if f['obtenido']:
        return 1.0
    hecho, meta = f.get('progreso') or (0, 1)
    return max(0.0, min(1.0, float(hecho) / (meta or 1)))


def seccion(estado: dict) -> str:
    s = estado.get('career_logros_seccion')
    return s if s in dict(SECCIONES) else 'todos'


def visibles(estado: dict, filas: list = None) -> list:
    """Los de la sección abierta: los ganados (el último primero) y después los pendientes, del más cercano al más lejano."""
    s = seccion(estado)
    filas = [f for f in (_filas(estado) if filas is None else filas) if s == 'todos' or f['categoria'] == s]
    return [f for f in filas if f['obtenido']] + sorted((f for f in filas if not f['obtenido']), key=lambda f: -_avance(f))


def renglones(n: int) -> int:
    return -(-n // COLUMNAS)


def tope(estado: dict, filas: list = None) -> int:
    return max(0, renglones(len(visibles(estado, filas))) - FILAS)


def rect_logro(i: int) -> pygame.Rect:
    return pygame.Rect(R_PANEL.x + 20 + i % COLUMNAS * (ANCHO + HUECO), Y_REJA + i // COLUMNAS * (ALTO + HUECO), ANCHO, ALTO)


def rects_secciones() -> list:
    w = (R_PANEL.w - 40 - 5 * 8) // 6
    return [(k, pygame.Rect(R_PANEL.x + 20 + i * (w + 8), R_PANEL.y + 92, w, 38)) for i, (k, _t) in enumerate(SECCIONES)]


def abrir(estado: dict) -> None:
    estado['career_logros'], estado['career_logros_scroll'] = True, 0


def _pasar(estado: dict, clave: str) -> None:
    estado['career_logros_seccion'], estado['career_logros_scroll'] = clave, 0


def manejar(estado: dict, event) -> None:
    """Con la ventana abierta consume todos los eventos: Esc, Retroceso, Enter, L o un clic fuera la cierran."""
    paso = 0
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        if not R_PANEL.collidepoint(event.pos):
            estado['career_logros'] = False
        for k, r in rects_secciones():
            if r.collidepoint(event.pos):
                _pasar(estado, k)
    elif event.type == pygame.MOUSEWHEEL:
        paso = -event.y
    elif event.type == pygame.KEYDOWN:
        claves = [k for k, _t in SECCIONES]
        if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_l):
            estado['career_logros'] = False
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            _pasar(estado, claves[(claves.index(seccion(estado)) + (1 if event.key == pygame.K_RIGHT else -1)) % len(claves)])
        else:
            paso = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS, pygame.K_PAGEDOWN: FILAS}.get(event.key, 0)
    if paso:
        estado['career_logros_scroll'] = max(0, min(tope(estado), int(estado.get('career_logros_scroll', 0) or 0) + paso))


# ════════════════════════════════════════════════════════════ dibujo
def _icono(s, cual: str, k: float, color) -> None:
    """La figura del centro de la medalla, en un lienzo de 100 × 100 por `k`."""
    def pl(*pts):
        pygame.draw.polygon(s, color, [(x * k, y * k) for x, y in pts])

    def li(a, b, g):
        pygame.draw.line(s, color, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), round(g * k))
    if cual == 'titulos':                       # copa
        pl((33, 28), (67, 28), (63, 50), (54, 59), (46, 59), (37, 50))
        for x in (31, 69):
            pygame.draw.circle(s, color, (x * k, 38 * k), 8 * k, round(3.5 * k))
        pl((47, 58), (53, 58), (55, 67), (45, 67))
        pl((36, 67), (64, 67), (64, 74), (36, 74))
    elif cual == 'partidos':                    # balón
        pygame.draw.circle(s, color, (50 * k, 50 * k), 24 * k, round(4 * k))
        pl(*[(50 + 9 * math.sin(i * math.tau / 5), 50 - 9 * math.cos(i * math.tau / 5)) for i in range(5)])
        for i in range(5):
            a = i * math.tau / 5
            li((50 + 9 * math.sin(a), 50 - 9 * math.cos(a)), (50 + 22 * math.sin(a), 50 - 22 * math.cos(a)), 4)
    elif cual == 'plantel':                     # camiseta
        pl((38, 28), (45, 33), (55, 33), (62, 28), (78, 38), (71, 51), (64, 47), (64, 74), (36, 74), (36, 47), (29, 51), (22, 38))
    elif cual == 'club':                        # estadio con banderas
        for x in (34, 50, 66):
            li((x, 46), (x, 24), 3)
            pl((x, 24), (x + 11, 28), (x, 33))
        pygame.draw.ellipse(s, color, (20 * k, 38 * k, 60 * k, 36 * k), round(9 * k))
        pygame.draw.rect(s, color, (38 * k, 51 * k, 24 * k, 10 * k))
    else:                                       # libro abierto
        pl((48, 36), (24, 30), (24, 66), (48, 73))
        pl((52, 36), (76, 30), (76, 66), (52, 73))


def medalla(cual: str, ganada: bool, lado: int) -> pygame.Surface:
    """La medalla de una sección: dorada con cinta roja si ya es tuya; si no, el molde en gris."""
    def crear():
        k = 4 * lado / 100
        s = pygame.Surface((lado * 4, lado * 4), pygame.SRCALPHA)
        c = (50 * k, 50 * k)
        if ganada:
            for x in (-1, 1):
                pygame.draw.polygon(s, M.ROJO, [((50 + x * a) * k, b * k) for a, b in ((4, 60), (30, 74), (22, 82), (24, 97), (4, 84))])
            borde = [(50 + r * math.sin(i * math.tau / 40), 48 - r * math.cos(i * math.tau / 40))
                     for i in range(40) for r in ((45,) if i % 2 else (40,))]
            pygame.draw.polygon(s, ORO, [(x * k, y * k) for x, y in borde])
            pygame.draw.circle(s, ORO_OSCURO, (50 * k, 48 * k), 36 * k)
            pygame.draw.circle(s, (250, 214, 104), (50 * k, 48 * k), 34 * k)
            t = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            _icono(t, cual, k, M.TINTA)
            s.blit(t, (0, -2 * k))
        else:
            pygame.draw.circle(s, M.TONO, c, 40 * k)
            for i in range(24):                 # contorno a trazos: el hueco donde irá
                a, b = i * math.tau / 24, (i + .55) * math.tau / 24
                pygame.draw.line(s, M.APAGADO, *[(50 * k + 42 * k * math.sin(q), 50 * k - 42 * k * math.cos(q)) for q in (a, b)], round(3.4 * k))
            _icono(s, cual, k, (150, 150, 150))
        return pygame.transform.smoothscale(s, (lado, lado))
    return M.capa(('medalla', cual, ganada, lado), crear)


def _numero(n) -> str:
    n = int(n)
    if n >= 1_000_000:
        return f"{n / 1e6:.1f}".rstrip('0').rstrip('.').replace('.', ',') + " M"
    return f"{n:,}".replace(',', '.')


def _tarjeta(screen, r: pygame.Rect, f: dict) -> None:
    ganado = f['obtenido']
    M.vineta(screen, r, M.TINTA if ganado else M.PAPEL, borde=M.BORDE if ganado else M.BORDE_FINO)
    if ganado:                                  # rayos detrás de la medalla
        antes = screen.get_clip()
        screen.set_clip(r.inflate(-6, -6).clip(antes))
        for i in range(12):
            a = i * math.tau / 12
            M.poligono(screen, [(r.x + 54, r.centery)] + [(r.x + 54 + 120 * math.cos(a + d), r.centery + 120 * math.sin(a + d)) for d in (-.09, .09)], (44, 44, 44))
        pygame.draw.rect(screen, M.TINTA, (r.x + 108, r.y + 3, r.w - 111, r.h - 6))
        screen.set_clip(antes)
    lado = 88
    screen.blit(medalla(f['categoria'], ganado, lado), (r.x + 12, r.centery - lado // 2))
    de_que = metal(f['id'])
    screen.blit(copa(de_que, 36), (r.x + 68, r.bottom - 42))
    nombre = NOMBRE_METAL[de_que]
    x, w = r.x + 112, r.w - 124
    M.texto(screen, f['titulo'], (x, r.y + 9), 25, 'titulo', M.PAPEL if ganado else M.TINTA, ancho=w)
    M.parrafo(screen, f['descripcion'], (x, r.y + 38, w, 40), 16, 'texto', M.GRIS_CLARO if ganado else M.GRIS)
    y = r.bottom - 25
    if ganado:
        if f['temporada']:
            t = f"Temporada {f['temporada']}" + (f", jornada {f['jornada']}" if f['jornada'] else '')
        else:
            t = "Conseguido"
        M.texto(screen, f"{nombre}  ·  {t}", (x, y + 7), 16, 'negrita', ORO, 'midleft', w)
        return
    v = _avance(f)
    hecho, meta = f.get('progreso') or (0, 1)
    if meta <= 1:
        M.texto(screen, f"{nombre}  ·  Pendiente", (x, y + 7), 16, 'negrita', M.GRIS, 'midleft', w)
        return
    t = f"{nombre}  ·  {_numero(hecho)} de {_numero(meta)}"
    d = M.texto(screen, t, (r.right - 14, y + 7), 16, 'negrita', M.TINTA, 'midright').width
    M.barra(screen, (x, y + 2, w - d - 14, 10), v, 1, M.ROJO if v >= CERCA else M.TINTA)
    if v >= CERCA:
        M.etiqueta(screen, "¡Casi!", (r.right - 8, r.y - 4), 15, M.ROJO, 'topright')


def dibujar(screen: pygame.Surface, estado: dict) -> None:
    todas = _filas(estado)
    filas = visibles(estado, todas)
    maximo = max(0, renglones(len(filas)) - FILAS)
    scroll = estado['career_logros_scroll'] = max(0, min(maximo, int(estado.get('career_logros_scroll', 0) or 0)))
    raton = pygame.mouse.get_pos()
    M.velo(screen)
    M.vineta(screen, R_PANEL)
    ganados = sum(f['obtenido'] for f in todas)
    pygame.draw.rect(screen, M.TINTA, (R_PANEL.x, R_PANEL.y, R_PANEL.w, 78))
    M.texto(screen, "Logros del DT", (R_PANEL.x + 22, R_PANEL.y + 41), 46, 'titulo', M.PAPEL, 'midleft')
    n = M.texto(screen, f"{ganados} de {len(todas)}", (R_PANEL.right - 22, R_PANEL.y + 41), 46, 'titulo', ORO, 'midright')
    M.barra(screen, (R_PANEL.x + 330, R_PANEL.y + 32, n.x - R_PANEL.x - 352, 14), ganados, len(todas), ORO, (60, 60, 60))
    cuantos = {k: [f for f in todas if k in ('todos', f['categoria'])] for k, _t in SECCIONES}
    M.pestanas(screen, [(k, f"{t}  {sum(f['obtenido'] for f in cuantos[k])}/{len(cuantos[k])}", r)
                        for (k, t), (_k, r) in zip(SECCIONES, rects_secciones())], seccion(estado), raton, 18)
    for i, f in enumerate(filas[scroll * COLUMNAS:(scroll + FILAS) * COLUMNAS]):
        _tarjeta(screen, rect_logro(i), f)
    alto = FILAS * (ALTO + HUECO) - HUECO
    M.deslizador(screen, (R_PANEL.right - 15, Y_REJA, 7, alto), scroll, FILAS, renglones(len(filas)), R_PANEL,
                 lambda n: estado.__setitem__('career_logros_scroll', n))
    M.texto(screen, "← → cambian de sección  ·  ↑ ↓ o la rueda bajan  ·  Esc cierra", (R_PANEL.x + 22, R_PANEL.bottom - 14), 16, 'texto',
            M.GRIS, 'midleft')
    x = R_PANEL.right - 22                      # cuántos van de cada metal
    for de_que, nombre in reversed(NOMBRE_METAL.items()):
        suyos = [f['obtenido'] for f in todas if metal(f['id']) == de_que]
        x = M.texto(screen, f"{nombre} {sum(suyos)}/{len(suyos)}", (x, R_PANEL.bottom - 16), 16, 'negrita',
                    M.TINTA, 'midright').x - 6
        screen.blit(copa(de_que, 24), (x - 24, R_PANEL.bottom - 28))
        x -= 40
