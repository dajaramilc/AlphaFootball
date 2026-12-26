# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA FIRMA DEL CONTRATO
Al cerrar un fichaje, una venta o un préstamo, un contrato sube al centro de la pantalla, el bolígrafo firma y se va.
Dura 2,3 s, no registra botones ni mira eventos: se puede seguir jugando debajo. La fila (estado['firmas_cola']) la
llenan negociacion.fichar, contraofertas.vender y prestamos.iniciar con `anotar`, y no se guarda en la partida.
"""
from __future__ import annotations

import math
import random

import pygame

from alpha_football import sonidos
from alpha_football.ui import manga as M

ANCHO, ALTO, SOMBRA = 460, 300, 9
MS_ENTRA, MS_FIRMA, MS_QUIETO, MS_SALE = 260, 1150, 620, 260
MS_TOTAL = MS_ENTRA + MS_FIRMA + MS_QUIETO + MS_SALE
MAX_FILA = 3                       # varios cierres en la misma jornada: no más de tres seguidas
TINTA_AZUL = (24, 52, 148)
TITULO = {'fichaje': "Contrato", 'venta': "Venta", 'prestamo': "Préstamo"}
R_FIRMA = pygame.Rect(130, 196, 200, 52)
ALTAS, BAJAS = 'bdfhklt', 'gjpqy'


def anotar(estado: dict, tipo: str, jugador, de, a, detalle: str = '') -> None:
    """Pone una firma en la fila. `de` y `a` son clubes, o None si estaba libre."""
    cola = estado.setdefault('firmas_cola', [])
    if len(cola) < MAX_FILA:
        cola.append({'tipo': tipo, 'nombre': jugador.nombre_completo, 'apellido': jugador.apellido or jugador.nombre,
                     'de': de, 'a': a, 'detalle': detalle})


def en_curso(estado: dict) -> bool:
    return bool(estado.get('firmas_cola') or estado.get('firma_actual'))


def _tapado(estado: dict) -> bool:
    from alpha_football.ui.trofeo_emergente import _tapado as cinematica
    return estado.get('current_screen') == 'match_screen' or bool(estado.get('ayuda_abierta')) or cinematica(estado)


def actualizar(estado: dict, ahora: int):
    """La firma que va en pantalla ahora, o None. Pasa a la siguiente cuando toca."""
    if estado.get('current_screen') == 'menu':
        estado.pop('firmas_cola', None)
        estado.pop('firma_actual', None)
        return None
    v = estado.get('firma_actual')
    if v and v['desde'] is not None and ahora - v['desde'] >= MS_TOTAL:
        v = estado['firma_actual'] = None
    if not v:
        if not estado.get('firmas_cola') or _tapado(estado):
            return None
        v = estado['firma_actual'] = {**estado['firmas_cola'].pop(0), 'desde': ahora, 'sonado': False}
    return v


def trazo(apellido: str) -> list:
    """La firma como una línea de puntos dentro de R_FIRMA: un bucle por letra y una rúbrica. La misma para cada apellido."""
    letras = [c for c in apellido.lower() if c.isalpha()][:9] or list('dt')
    r, pts, n = random.Random(apellido), [], len(letras)
    paso = 150 / n
    for i, c in enumerate(letras):
        alto = 34 if i == 0 else 27 if c in ALTAS else 13
        baja = 13 if c in BAJAS else 0
        alto *= r.uniform(.85, 1.12)
        for k in range(14):
            u = k / 14
            x = i * paso + u * paso - (.42 if i else .7) * paso * math.sin(2 * math.pi * u)
            y = -alto * (1 - math.cos(2 * math.pi * u)) / 2 + baja * math.sin(math.pi * u) ** 4
            pts.append((x + 12, y + 36 - i * .8))
    x, y = pts[-1]
    for k in range(1, 23):                                      # la rúbrica: vuelve por debajo y sale disparada
        u = k / 22
        pts.append(((1 - u) ** 3 * x + 3 * (1 - u) ** 2 * u * (x + 60) + 3 * (1 - u) * u * u * -30 + u ** 3 * 190,
                    (1 - u) ** 3 * y + 3 * (1 - u) ** 2 * u * (y + 6) + 3 * (1 - u) * u * u * 58 + u ** 3 * 40))
    return [(R_FIRMA.x + a, R_FIRMA.y + b) for a, b in pts]


def _hoja(v: dict) -> pygame.Surface:
    """El contrato sin firmar."""
    de, a = v['de'], v['a']
    nombres = getattr(de, 'nombre', "Libre"), getattr(a, 'nombre', "Libre")

    def crear():
        s = pygame.Surface((ANCHO + SOMBRA, ALTO + SOMBRA), pygame.SRCALPHA)
        s.fill((0, 0, 0, 120), (SOMBRA, SOMBRA, ANCHO, ALTO))
        s.fill(M.PAPEL, (0, 0, ANCHO, ALTO))
        pygame.draw.rect(s, M.TINTA, (0, 0, ANCHO, ALTO), 4)
        s.fill(M.TINTA, (0, 0, ANCHO, 46))
        M.texto(s, TITULO[v['tipo']], (ANCHO // 2, 24), 30, 'titulo', M.PAPEL, 'center')
        M.texto(s, v['nombre'], (ANCHO // 2, 76), 32, 'titulo', M.TINTA, 'center', ANCHO - 60, 18)
        from alpha_football.ui import camiseta
        for eq, x in ((de, 34), (a, ANCHO - 34 - 54)):
            if eq is not None:
                s.blit(camiseta.insignia(eq, 54), (x, 102))
        M.texto(s, nombres[0], (100, 131), 16, 'negrita', M.TINTA, 'midleft', 112, 14)
        M.texto(s, nombres[1], (ANCHO - 100, 131), 16, 'negrita', M.TINTA, 'midright', 112, 14)
        M.poligono(s, [(218, 126), (232, 126), (232, 118), (246, 131), (232, 144), (232, 136), (218, 136)], M.ROJO)
        if v['detalle']:
            M.texto(s, v['detalle'], (ANCHO // 2, 176), 20, 'negrita', M.ROJO, 'center', ANCHO - 60, 14)
        pygame.draw.line(s, M.TINTA, (R_FIRMA.x - 6, R_FIRMA.bottom), (R_FIRMA.right + 14, R_FIRMA.bottom), 2)
        M.texto(s, "Firma del jugador", (ANCHO // 2, 268), 15, 'texto', M.GRIS, 'center')
        return s
    return M.capa(('hoja_firma', v['tipo'], v['nombre'], nombres, v['detalle']), crear)


def _boligrafo() -> pygame.Surface:
    """El bolígrafo inclinado, con la punta en la esquina de abajo a la izquierda."""
    def crear():
        g = 3
        s = pygame.Surface((110 * g, 110 * g), pygame.SRCALPHA)

        def p(largo, lado):                                     # a lo largo del bolígrafo desde la punta, y a los lados
            c = math.sqrt(.5)
            return ((4 + (largo + lado) * c) * g, (106 - (largo - lado) * c) * g)
        for color, forma in ((M.TINTA, [p(0, 0), p(18, -9), p(136, -9), p(136, 9), p(18, 9)]),
                             ((214, 214, 214), [p(5, 0), p(19, -6), p(28, -6), p(28, 6), p(19, 6)]),
                             (M.ROJO, [p(31, -6), p(104, -6), p(104, 6), p(31, 6)]),
                             (M.PAPEL, [p(107, -6), p(133, -6), p(133, 6), p(107, 6)]),
                             ((255, 120, 140), [p(35, -4), p(100, -4), p(100, -1), p(35, -1)])):
            pygame.draw.polygon(s, color, forma)
        return pygame.transform.smoothscale(s, (110, 110))
    return M.capa(('boligrafo',), crear)


def dibujar(screen: pygame.Surface, estado: dict, ahora: int = None) -> None:
    ahora = pygame.time.get_ticks() if ahora is None else ahora
    v = actualizar(estado, ahora)
    if v is None:
        return
    t = ahora - v['desde']
    quieto = not estado.get('animaciones', True) or M.LECTURA['quieto']
    if not v['sonado'] and (quieto or t >= MS_ENTRA):
        v['sonado'] = True
        sonidos.tocar('firma')
    x, y = (M.ANCHO - ANCHO) // 2, (M.ALTO - ALTO) // 2
    sale = MS_TOTAL - MS_SALE
    if not quieto:
        if t < MS_ENTRA:
            y += round((M.ALTO - y) * (1 - t / MS_ENTRA) ** 3)
        elif t > sale:
            y -= round((y + ALTO + SOMBRA) * ((t - sale) / MS_SALE) ** 2)
    screen.blit(_hoja(v), (x, y))
    pts = v.setdefault('_trazo', trazo(v['apellido']))
    u = 1 if quieto else max(0, min(1, (t - MS_ENTRA) / MS_FIRMA))
    n = round(u * (len(pts) - 1)) + 1
    en = [(x + a, y + b) for a, b in pts[:n]]
    if n > 1 and u > 0:
        pygame.draw.lines(screen, TINTA_AZUL, False, en, 3)
        pygame.draw.aalines(screen, TINTA_AZUL, False, en)
    if not quieto and t <= sale:
        px, py = en[-1]
        lejos = max(0, (t - MS_ENTRA - MS_FIRMA) / MS_QUIETO)     # al terminar levanta la mano
        screen.blit(_boligrafo(), (round(px - 4 + 50 * lejos), round(py - 106 - 34 * lejos)))
