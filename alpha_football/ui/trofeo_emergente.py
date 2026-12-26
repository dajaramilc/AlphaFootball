# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL TROFEO EMERGENTE
El logro recién ganado salta arriba a la derecha, encima de cualquier pantalla, dura 4,2 s y se va solo. No registra
botones ni mira eventos: teclas y clics siguen siendo de la pantalla de abajo. La fila (estado['trofeos_cola']) la llena
logros.desbloquear y no se guarda en la partida.

    actualizar(estado, ahora) · dibujar(screen, estado) · copa(metal, lado)
"""
from __future__ import annotations

import pygame

from alpha_football import sonidos
from alpha_football.logros import NOMBRE_METAL
from alpha_football.ui import manga as M

COLOR = {'bronce': (201, 138, 82), 'plata': (201, 206, 214), 'oro': (245, 179, 1), 'platino': (143, 214, 238)}
CASI_NEGRO, CREMA = (11, 11, 11), (213, 209, 203)
ANCHO, LADO, SOMBRA = 430, 74, 7
DERECHA, ARRIBA = 24, 16
BAJO_MARCADOR, BAJO_OFERTA = 182, 62
MS_VIAJE, MS_VISIBLE, MS_HUECO = 420, 4200, 100


def copa(metal: str, lado: int) -> pygame.Surface:
    """El cuadro del metal con la copa dibujada encima (el mismo dibujo de la muestra, en una caja de 50 × 54)."""
    def crear():
        g = 4 * lado
        s = pygame.Surface((g, g))
        s.fill(COLOR[metal])
        k = g * .68 / 50
        ox, oy = (g - 50 * k) / 2, (g - 54 * k) / 2

        def p(x, y):
            return ox + x * k, oy + y * k

        def curva(a, b, c, d):
            return [p(*[(1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i] + 3 * (1 - t) * t * t * c[i] + t ** 3 * d[i]
                        for i in (0, 1)]) for t in (n / 12 for n in range(13))]

        def linea(pts, grosor, cerrada=False):
            pygame.draw.lines(s, CASI_NEGRO, cerrada, pts, round(grosor * k))
            for q in pts:
                pygame.draw.circle(s, CASI_NEGRO, q, grosor * k / 2)

        def forma(pts):
            pygame.draw.polygon(s, M.PAPEL, pts)
            linea(pts, 4, True)

        linea([p(11, 9), p(3, 9)] + curva((3, 9), (3, 20), (7, 25), (14, 26)), 4)        # las asas
        linea([p(39, 9), p(47, 9)] + curva((47, 9), (47, 20), (43, 25), (36, 26)), 4)
        linea([p(25, 34), p(25, 43)], 4)
        forma([p(10, 3)] + curva((40, 3), (40, 22), (36, 32), (25, 34)) + curva((25, 34), (14, 32), (10, 22), (10, 3)))
        forma([p(13, 50), p(37, 50), p(34, 43), p(16, 43)])
        linea(curva((17, 8), (17, 17), (19, 22), (22, 25)), 3)
        pygame.draw.rect(s, M.PAPEL, (0, 0, g, g), max(8, round(g * 3 / LADO)))
        return pygame.transform.smoothscale(s, (lado, lado))
    return M.capa(('copa_trofeo', metal, lado), crear)


def _tapado(estado: dict) -> bool:
    """El gol, las cinemáticas y los penales no se tapan: el trofeo espera."""
    pantalla = estado.get('current_screen')
    if pantalla in ('momento_screen', 'gala_balon_screen') or estado.get('anim_horas'):
        return True
    if pantalla != 'match_screen':
        return False
    return bool(estado.get('sim_flash_goles') or estado.get('sim_entrada') or estado.get('sim_tanda')
                or (estado.get('sim_estado') == 'finalizado' and estado.get('sim_penales_sel')
                    and not estado.get('sim_penales_resuelto')))


def actualizar(estado: dict, ahora: int):
    """El trofeo que va en pantalla en este momento, o None. Pasa al siguiente de la fila cuando toca."""
    if estado.get('current_screen') == 'menu':          # salió de la carrera: su fila no es de la que abra después
        estado.pop('trofeos_cola', None)
        estado.pop('trofeo_actual', None)
        return None
    v = estado.get('trofeo_actual')
    if v and v['desde'] is not None and ahora - v['desde'] >= MS_VISIBLE + MS_VIAJE + MS_HUECO:
        v = estado['trofeo_actual'] = None
    if not v:
        cola = estado.get('trofeos_cola')
        if not cola:
            return None
        v = estado['trofeo_actual'] = {**cola.pop(0), 'desde': None, 'sonado': False}
    if _tapado(estado):
        v['desde'] = None                               # al destaparse vuelve a entrar y dura completo
        return None
    if v['desde'] is None:
        v['desde'] = ahora
    if not v['sonado']:
        v['sonado'] = True
        sonidos.tocar(f"trofeo_{v['metal']}")
    return v


def _panel(v: dict) -> pygame.Surface:
    def crear():
        x = 3 + 11 + LADO + 14
        w = ANCHO - x - 16
        titulo, px_t = M.lineas_que_caben(v['titulo'], w, 28, 'titulo', 2, 20)
        desc, px_d = M.lineas_que_caben(v['descripcion'], w, 16, 'texto', 3, 14)
        paso_t, paso_d = round(px_t * 1.08), M.fuente(px_d, 'texto').get_linesize()
        texto_alto = 19 + paso_t * len(titulo) + paso_d * len(desc)
        alto = max(LADO, texto_alto) + 28
        s = pygame.Surface((ANCHO + SOMBRA, alto + SOMBRA), pygame.SRCALPHA)
        s.fill((0, 0, 0, 115), (SOMBRA, SOMBRA, ANCHO, alto))
        s.fill(CASI_NEGRO, (0, 0, ANCHO, alto))
        pygame.draw.rect(s, M.PAPEL, (0, 0, ANCHO, alto), 3)
        y = (alto - texto_alto) // 2
        M.texto(s, f"Trofeo de {NOMBRE_METAL[v['metal']].lower()}", (x, y), 15, 'negrita', COLOR[v['metal']], ancho=w,
                minimo=14)
        y += 19
        for ln in titulo:
            M.texto(s, ln, (x, y), px_t, 'titulo', M.PAPEL, ancho=w, minimo=14)
            y += paso_t
        for ln in desc:
            M.texto(s, ln, (x, y), px_d, 'texto', CREMA, ancho=w, minimo=14)
            y += paso_d
        return s
    return M.capa(('trofeo', v['metal'], v['titulo'], v['descripcion']), crear)


def _rebote(u: float) -> float:
    """De 0 a 1 pasándose un poco al final."""
    u -= 1
    return 1 + u * u * (2.4 * u + 1.4)


def rect(estado: dict) -> pygame.Rect:
    """Dónde queda quieto el que está en pantalla."""
    y = BAJO_MARCADOR if estado.get('current_screen') == 'match_screen' else ARRIBA
    if (estado.get('oferta_toast_text') and pygame.time.get_ticks() <= estado.get('oferta_toast_until', 0)
            and not estado.get('ayuda_abierta')):
        y = max(y, BAJO_OFERTA)
    alto = _panel(estado['trofeo_actual']).get_height() - SOMBRA
    return pygame.Rect(M.ANCHO - DERECHA - ANCHO, y, ANCHO, alto)


def dibujar(screen: pygame.Surface, estado: dict, ahora: int = None) -> None:
    ahora = pygame.time.get_ticks() if ahora is None else ahora
    v = actualizar(estado, ahora)
    if v is None:
        return
    t = ahora - v['desde']
    quieto = not estado.get('animaciones', True) or M.LECTURA['quieto']
    if t >= MS_VISIBLE + (0 if quieto else MS_VIAJE):
        return
    r = rect(estado)
    fuera = M.ANCHO - r.x + 10
    if not quieto:
        if t < MS_VIAJE:
            r.x += round(fuera * (1 - _rebote(t / MS_VIAJE)))
        elif t > MS_VISIBLE:
            r.x += round(fuera * ((t - MS_VISIBLE) / MS_VIAJE) ** 2)
    screen.blit(_panel(v), r.topleft)
    centro = (r.x + 14 + LADO // 2, r.y + r.height // 2)
    dibujo = copa(v['metal'], LADO)
    u = 1 if quieto else (t - 250) / 500                # la copa pega un golpe al llegar
    if u < 1:
        if u < 0:
            escala, giro = .4, 25
        elif u < .6:
            escala, giro = .4 + .78 * u / .6, 25 - 31 * u / .6
        else:
            escala, giro = 1.18 - .18 * (u - .6) / .4, -6 * (1 - (u - .6) / .4)
        dibujo = pygame.transform.rotozoom(dibujo.convert_alpha(), giro, escala)
    screen.blit(dibujo, dibujo.get_rect(center=centro))
