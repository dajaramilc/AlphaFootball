# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL TAMAÑO DEL CLUB. OFICINA > EL CLUB.
Los cinco pilares (crecimiento.py) sostienen el club: cada columna mide lo que vale, la más floja se agrieta y arriba, en
una escalera de cinco peldaños, está el escudo en el que le toca. A la derecha, el pilar elegido: qué lo movió y cómo mejorarlo.
Otras dos vistas: la historia temporada a temporada y los clubes de tu liga por tamaño.
Teclado: ← → pilar o temporada · Enter ir a arreglarlo · Tab o 1 2 3 vista · Esc volver.
"""
from __future__ import annotations

import logging
import random
from typing import Optional

import pygame

from alpha_football import crecimiento as CR
from alpha_football.ui import figuras_tinta as F, manga as M, navegacion

logger = logging.getLogger(__name__)

VISTAS = (('pilares', "Los pilares"), ('historia', "La historia"), ('liga', "Tu liga"))
DESTINO = {'vitrina': ('copa_nacional_screen', "Ver la copa nacional"), 'hinchada': ('objetivos_screen', "Ver los objetivos"),
           'chequera': ('finanzas_screen', "Ver las finanzas"), 'ciudad': ('ciudad_screen', "Ir a la ciudad deportiva"),
           'cantera': ('cantera_screen', "Ir a la cantera")}

R_ESCENA = pygame.Rect(24, 104, 812, 588)
R_REGLA = pygame.Rect(24, 336, 118, 200)          # los cinco escalones, en la misma escala que las columnas
R_RESUMEN = pygame.Rect(848, 104, 408, 172)
R_PILAR = pygame.Rect(848, 286, 408, 406)
R_IR = pygame.Rect(R_PILAR.x + 16, R_PILAR.bottom - 56, R_PILAR.width - 32, 42)
R_LADO = pygame.Rect(848, 104, 408, 588)          # la ficha de las otras dos vistas
X_PILARES, PASO, FUSTE = 150, 128, 66
Y_PIE, Y_CERO, Y_LOSA, PELDANO = 652, 536, 298, 18
ANCHO_NICHO, ALTO_NICHO = 118, 116
R_TORRES = pygame.Rect(150, 150, 670, 490)
ALTO_FILA, FILAS = 44, 12
MS_ENTRADA, MS_PAUSA = 650, 400                   # cuánto tardan en crecer; sin dibujarse este rato, la pantalla se abrió de nuevo
NOCHE, SOMBRA = (16, 16, 16), (150, 150, 150)


def rects_vistas() -> list:
    return [(c, t, pygame.Rect(24 + i * 176, 62, 168, 34)) for i, (c, t) in enumerate(VISTAS)]


def rect_pilar(i: int) -> pygame.Rect:
    """La columna `i` de arriba abajo, con su placa."""
    return pygame.Rect(X_PILARES + i * PASO + 2, Y_LOSA + 28, PASO - 4, 688 - Y_LOSA - 28)


def rect_torre(i: int, n: int) -> pygame.Rect:
    """La franja de la temporada `i` de `n` en la historia."""
    paso = min(96.0, R_TORRES.width / max(1, n))
    return pygame.Rect(R_TORRES.x + round(i * paso), R_TORRES.y, max(6, round(paso) - 3), R_TORRES.height + 44)


def rect_club(i: int) -> pygame.Rect:
    return pygame.Rect(R_ESCENA.x + 3, R_ESCENA.y + 36 + i * ALTO_FILA, R_ESCENA.width - 18, ALTO_FILA)


def cifra(v: float) -> str:
    """Sin decimales, salvo si al redondear parecería estar ya en el escalón de arriba."""
    v = float(v)
    return f"{v:.0f}" if CR.escalon_de(round(v)) == CR.escalon_de(v) else f"{v:.1f}".replace('.', ',')


def _falta(v: float) -> str:
    return f"{v:.0f}" if v >= 10 or v == int(v) else f"{v:.1f}".replace('.', ',')


def _signo(v: float) -> str:
    return f"{'+' if v >= 0 else '−'}{abs(v):.1f}".replace('.', ',')


def _y(valor: float) -> int:
    return round(Y_CERO - 2 * max(0.0, min(100.0, valor)))


# ════════════════════════════════════════════════════════════ los dibujos de los pilares (256 × 224, el piso abajo)
def _vitrina(c, n: int, p: F.Persona) -> None:
    c.caja(22, 14, 212, 210, (40, 40, 40), 8)
    c.caja(36, 28, 184, 184, (196, 196, 196), 5)
    c.caja(36, 114, 184, 10, (40, 40, 40))
    sitios = ((128, 210), (74, 210), (182, 210), (92, 112), (164, 112))
    for x, y in sitios[:n]:
        F.copa(c, x, y, .5)
    if n == 1:                                       # la telaraña de la que nunca se llena
        for x, y in ((92, 28), (74, 66), (36, 84)):
            c.linea((36, 28), (x, y), 3, (90, 90, 90))
        c.plumas([[(80, 28), (70, 48), (62, 60), (36, 70)]], 3)
    c.mancha([(170, 28), (196, 28), (120, 212), (94, 212)], (236, 236, 236), 0) if n == 1 else None


def _hinchada(c, n: int, p: F.Persona) -> None:
    uno, dos = p.ropa['uno'], p.ropa['dos']
    for i in range(3):
        c.caja(0, 70 + i * 52, 256, 154 - i * 52, (90 + i * 45,) * 3, 5)
    if n >= 4:
        F.bandera(c, 40, 120, 120, uno, dos, -8)
        F.bandera(c, 196, 120, 120, uno, dos, 8)
    por_fila = ((0, 0, 1), (0, 1, 2), (1, 2, 3), (3, 3, 4), (4, 5, 5))[n - 1]
    for fila, cuantos in enumerate(por_fila):
        for k in range(cuantos):
            x = 128 + (k - (cuantos - 1) / 2) * (56 - 4 * (cuantos > 4))
            F.hincha(c, x, 78 + fila * 52, .56 + fila * .06, uno, dos, fila * 11 + k + 3, n > 1)


def _chequera(c, n: int, p: F.Persona) -> None:
    c.caja(38, 26, 150, 180, (70, 70, 70), 9)
    c.caja(54, 42, 118, 148, (200, 200, 200), 6)
    c.elipse(112, 114, 34, 34, M.PAPEL, 7)
    for a, b in (((112, 74), (112, 154)), ((72, 114), (152, 114))):
        c.linea(a, b, 9)
    c.elipse(112, 114, 11, 11, (60, 60, 60), 4)
    c.caja(56, 206, 26, 18, (40, 40, 40))
    c.caja(146, 206, 26, 18, (40, 40, 40))
    if n == 1:                                       # la polilla
        c.elipse(214, 66, 13, 9, M.PAPEL, 4)
        c.elipse(232, 58, 12, 9, M.PAPEL, 4)
        c.linea((222, 58), (224, 76), 5)
        c.elipse(218, 212, 15, 11, (210, 210, 210), 4)
        return
    for i in range(n * 2 - 1):                       # los fajos
        x, y = 196 + (i % 2) * 5, 206 - i * 19
        c.caja(x - 18, y, 62, 17, M.PAPEL, 4)
        c.caja(x + 5, y, 15, 17, (70, 70, 70))


def _ciudad(c, n: int, p: F.Persona) -> None:
    piso = 34
    alto = n * piso
    c.caja(34, 214 - alto, 118, alto + 10, (222, 222, 222), 7)
    for f in range(n):
        for k in range(3):
            c.caja(46 + k * 35, 220 - alto + f * piso + 4, 23, 17, (40, 40, 40) if (f + k) % 3 else M.PAPEL, 3)
    if n >= 3:
        c.caja(152, 158, 82, 66, p.ropa['uno'], 6)
        c.mancha([(146, 158), (240, 158), (226, 134), (160, 134)], (60, 60, 60), 5)
    if n < 5:                                        # la grúa: siempre queda algo por construir
        c.linea((196, 224), (196, 14), 11)
        c.linea((104, 28), (244, 28), 9)
        c.linea((196, 8), (112, 28), 4)
        c.linea((196, 8), (240, 28), 4)
        c.linea((124, 28), (124, 58), 4)
        c.caja(108, 58, 32, 20, M.PAPEL, 5)
    else:
        F.bandera(c, 92, 46, 46, p.ropa['uno'], p.ropa['dos'])


def _cantera(c, n: int, p: F.Persona) -> None:
    c.elipse(128, 214, 124, 12, (120, 120, 120))
    sitios = ((128, 1), (62, .9), (196, .9), (26, .76), (232, .76))
    with F.juveniles():
        for i in reversed(range(n)):
            x, e = sitios[i]
            F.cuerpo(c, x, 124, .5 * e, F.comparsa(p, i + 1), ('domina', 'jarra', 'puno', 'parado', 'festejo')[i], espejo=i % 2 == 1)
    F.balon(c, 166 if n > 1 else 190, 204, 15, 20)


DIBUJOS = {'vitrina': _vitrina, 'hinchada': _hinchada, 'chequera': _chequera, 'ciudad': _ciudad, 'cantera': _cantera}


def dibujo(clave: str, n: int, estado: dict, w: int = ANCHO_NICHO, h: int = ALTO_NICHO) -> pygame.Surface:
    """El dibujo del pilar en su escalón `n` (1 a 5): más copas, más gente, más pisos."""
    from alpha_football.ui import copas
    mi, liga = estado['mi_equipo'], estado['liga']
    p = F.persona({'id': f"pilar {mi.nombre}", 'nombre': '', 'dorsal': 10}, mi)
    copa = copas.de_liga(liga)

    def crear():
        k = 2 * min(w / 256, h / 224)
        c = F.Lienzo((w * 2, h * 2), (k, 0, 0, k, (w * 2 - 256 * k) / 2, h * 2 - 224 * k), 6)
        c.s.fill((*M.TONO, 255))
        with F.trofeo_de(copa):
            DIBUJOS[clave](c, n, p)
        return pygame.transform.smoothscale(c.s, (w, h))
    return M.capa(('pilar', clave, n, w, h, p.clave, copa), crear)


# ════════════════════════════════════════════════════════════ la obra: columnas, losa y escalera
def _fuste(roto: bool) -> pygame.Surface:
    """La columna entera (100 puntos), con estrías; la floja va gris y con grietas desde arriba."""
    def crear():
        k, h = 3, 200
        s = pygame.Surface((FUSTE * k, h * k))
        s.fill((176, 176, 176) if roto else M.PAPEL)
        for x, tono in ((8, 214), (22, 226), (36, 214), (48, 170), (57, 120)):
            pygame.draw.rect(s, (tono - 50 if roto else tono,) * 3, (x * k, 0, 5 * k, h * k))
        if roto:
            az = random.Random(5)
            for y0, x0, lado in ((0, 22, 1), (0, 46, -1), (44, 0, 1), (84, 66, -1), (126, 0, 1), (160, 66, -1)):
                x, y, pts = x0, y0, [(x0 * k, y0 * k)]
                for _ in range(5):
                    x, y = x + lado * az.uniform(2, 11), y + az.uniform(4, 11)
                    pts.append((x * k, y * k))
                    if az.random() < .5:
                        pygame.draw.line(s, M.TINTA, pts[-1], ((x - lado * 9) * k, (y + 7) * k), 4)
                pygame.draw.lines(s, M.TINTA, False, pts, 8)
        return pygame.transform.smoothscale(s, (FUSTE, h))
    return M.capa(('fuste', roto), crear)


def _capitel(screen, x: int, y: int, roto: bool) -> None:
    """El remate de la columna; (x, y) es donde acaba el fuste."""
    tono = (176, 176, 176) if roto else M.PAPEL
    pygame.draw.rect(screen, tono, (x - 38, y - 6, 76, 6))
    if roto:                                                                # le falta una esquina
        M.poligono(screen, [(x - 45, y - 14), (x + 24, y - 14), (x + 32, y - 6), (x - 45, y - 6)], tono)
    else:
        pygame.draw.rect(screen, tono, (x - 45, y - 14, 90, 8))


def _puntal(screen, x: int, y: int) -> None:
    """Lo que no llega a la losa se sostiene con palos."""
    techo = Y_LOSA + 26
    if y - techo < 8:
        return
    for dx in (-22, 22):
        pygame.draw.line(screen, SOMBRA, (x + dx, y), (x + dx, techo), 6)
    if y - techo > 26:
        pygame.draw.line(screen, (110, 110, 110), (x - 22, y - 3), (x + 22, techo + 3), 4)


def _fondo_noche(screen, r: pygame.Rect, foco: tuple) -> None:
    pygame.draw.rect(screen, NOCHE, r)
    M.velocidad(screen, r, foco, 8, 30, (38, 38, 38), .2)


def _regla(screen, r: pygame.Rect, esc: int, faltan: float) -> None:
    """Los cinco escalones a un lado, con el tuyo en papel y lo que falta para el próximo."""
    alto = r.height / 5
    for n in range(1, 6):
        q = pygame.Rect(r.x, round(r.bottom - n * alto), r.width, round(alto))
        aqui, sigue = n == esc, n == esc + 1
        if aqui:
            pygame.draw.rect(screen, M.PAPEL, q)
        pygame.draw.line(screen, (92, 92, 92), (q.x, q.y), (R_ESCENA.right - 1, q.y), 1)
        color = M.TINTA if aqui else M.PAPEL if sigue else (150, 150, 150)
        M.texto(screen, CR.nombre_escalon(n), (q.x + 10, q.centery - (9 if sigue else 0)), 18, 'negrita', color, 'midleft', q.width - 14)
        if sigue:
            M.texto(screen, f"faltan {_falta(faltan)}" if faltan else "ya alcanza", (q.x + 10, q.centery + 10), 15, 'texto', M.GRIS_CLARO, 'midleft', q.width - 14)


def _punteada(screen, y: int, x0: int, x1: int, color) -> None:
    for x in range(x0, x1, 12):
        pygame.draw.line(screen, color, (x, y), (min(x1, x + 6), y), 2)


def _escalera(screen, estado: dict, d: dict) -> None:
    """La losa con el nombre del club y, encima, los cinco peldaños: el escudo está en el suyo."""
    mi = estado['mi_equipo']
    losa = pygame.Rect(X_PILARES - 6, Y_LOSA, PASO * 5 + 12, 26)
    pygame.draw.rect(screen, M.PAPEL, losa)
    pygame.draw.rect(screen, SOMBRA, (losa.x, losa.bottom - 5, losa.width, 5))
    M.texto(screen, mi.nombre, (losa.centerx, losa.y + 11), 20, 'negrita', M.TINTA, 'center', losa.width - 30)
    for n in range(1, 6):
        q = pygame.Rect(X_PILARES + (n - 1) * PASO, Y_LOSA - n * PELDANO, PASO, n * PELDANO)
        aqui = n == d['escalon']
        pygame.draw.rect(screen, M.PAPEL if aqui else (62, 62, 62) if n % 2 else (76, 76, 76), q)
        pygame.draw.line(screen, M.PAPEL, q.topleft, (q.right - 1, q.y), 3)
        M.texto(screen, CR.nombre_escalon(n), (q.centerx, q.y + 11), 15, 'negrita', M.TINTA if aqui else M.PAPEL, 'center', q.width - 8)
    va = CR.escalon_de(d['va'])
    if va != d['escalon']:
        cx, cy = X_PILARES + (va - 1) * PASO + PASO // 2, Y_LOSA - va * PELDANO
        s = M.capa(('sombra_escudo', mi.nombre), lambda: _fantasma(mi, 66))
        screen.blit(s, s.get_rect(midbottom=(cx, cy - 2)))
        M.texto(screen, "Hoy cerraría aquí", (cx, cy - 80), 15, 'negrita', M.ROJO_CLARO if va < d['escalon'] else M.PAPEL, 'center', PASO + 8)
    from alpha_football.ui import escudos
    s = escudos.insignia(mi, 88)
    screen.blit(s, s.get_rect(midbottom=(X_PILARES + (d['escalon'] - 1) * PASO + PASO // 2, Y_LOSA - d['escalon'] * PELDANO - 1)))


def _fantasma(club, alto: int) -> pygame.Surface:
    from alpha_football.ui import escudos
    s = escudos.insignia(club, alto).copy()
    s.set_alpha(110)
    return s


def _pilares(screen, estado: dict, d: dict, sel: int, crece: float, mouse) -> None:
    r = R_ESCENA
    _fondo_noche(screen, r, (X_PILARES - r.x + round((d['escalon'] - .5) * PASO), 130))
    foco = rect_pilar(sel)
    pygame.draw.rect(screen, (58, 58, 58), foco)
    _regla(screen, R_REGLA, d['escalon'], d['faltan'])
    y_hoy, y_va = _y(d['total']), _y(d['va'])
    pygame.draw.line(screen, M.PAPEL, (R_REGLA.right, y_hoy), (r.right - 44, y_hoy), 2)
    M.poligono(screen, [(R_REGLA.right + 2, y_hoy), (R_REGLA.right + 14, y_hoy - 7), (R_REGLA.right + 14, y_hoy + 7)], M.PAPEL)
    if abs(y_va - y_hoy) > 2:
        color = M.ROJO_CLARO if d['va'] < d['total'] else M.PAPEL
        _punteada(screen, y_va, R_REGLA.right + 6, r.right - 44, color)
        for t, y in (("va", y_va - 9), (cifra(d['va']), y_va + 9)):
            M.texto(screen, t, (r.right - 21, y), 16, 'negrita', color, 'center', 40)
    for i, p in enumerate(d['pilares']):
        q, roto = rect_pilar(i), p['clave'] == d['flojo']
        x, alto = q.centerx, max(6, round(2 * p['valor'] * crece))
        y = Y_CERO - alto
        _puntal(screen, x, y - 14)
        screen.blit(_fuste(roto), (x - FUSTE // 2, y), (0, 0, FUSTE, alto))
        _capitel(screen, x, y, roto)
        nicho = pygame.Rect(x - ANCHO_NICHO // 2, Y_CERO, ANCHO_NICHO, ALTO_NICHO)
        screen.blit(dibujo(p['clave'], p['escalon'], estado), nicho)
        pygame.draw.rect(screen, M.TINTA, nicho, 3)
        if roto:                                                            # cascotes al pie
            for dx, dy, g in ((-56, 0, 7), (-46, 3, 5), (50, 1, 8), (38, 4, 5)):
                M.poligono(screen, [(x + dx, Y_PIE + dy - g), (x + dx + g, Y_PIE + dy), (x + dx - g, Y_PIE + dy)], SOMBRA)
        if crece > .5:                                                      # en una columna bajita, el número va sobre el capitel
            t = pygame.Rect(0, 0, 40, 24)
            t.center = (x, y + 18 if alto > 30 else y - 30)
            pygame.draw.rect(screen, M.ROJO if roto else M.TINTA, t)
            M.texto(screen, cifra(p['valor']), t.center, 18, 'negrita', M.PAPEL, 'center', 38)
        placa = pygame.Rect(q.x, Y_PIE + 4, q.width, 32)
        elegido = i == sel
        pygame.draw.rect(screen, M.PAPEL if elegido else (62, 62, 62) if q.collidepoint(mouse) else NOCHE, placa)
        pygame.draw.rect(screen, M.PAPEL, placa, 2)
        M.texto(screen, p['nombre'], placa.center, 18, 'negrita', M.TINTA if elegido else M.PAPEL, 'center', placa.width - 8)
        navegacion.registrar(q, p['nombre'], sel=elegido, al_enfocar=lambda n=i: estado.__setitem__('crece_pilar', n))
    _escalera(screen, estado, d)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


# ════════════════════════════════════════════════════════════ la derecha: cómo va y el pilar elegido
def _resumen(screen, d: dict) -> None:
    r = R_RESUMEN
    pygame.draw.rect(screen, M.TINTA, r)
    x, w = r.x + 18, r.width - 36
    n = M.texto(screen, cifra(d['total']), (r.right - 18, r.y + 34), 58, 'titulo', M.PAPEL, 'midright')
    M.texto(screen, d['nombre'], (x, r.y + 34), 54, 'titulo', M.PAPEL, 'midleft', n.x - x - 12)
    va = f"Si cerrara hoy: {cifra(d['va'])}, {CR.nombre_escalon(CR.escalon_de(d['va'])).lower()}."
    M.texto(screen, va, (x, r.y + 76), 19, 'negrita', M.PAPEL, 'midleft', w)
    M.texto(screen, "El escalón se decide al cerrar la temporada.", (x, r.y + 99), 17, 'texto', M.GRIS_CLARO, 'midleft', w)
    flojo = next(p for p in d['pilares'] if p['clave'] == d['flojo'])
    if d['frena']:
        t, color = (f"Frena la {flojo['nombre'].lower()}: con {cifra(flojo['valor'])}, el club no pasa de "
                    f"{CR.nombre_escalon(flojo['escalon'] + 1).lower()} aunque lo demás sobre."), M.ROJO_CLARO
    elif d['siguiente'] and d['faltan']:
        t, color = f"Le faltan {_falta(d['faltan'])} para ser {d['siguiente'].lower()}. El pilar más flojo: la {flojo['nombre'].lower()}.", M.PAPEL
    elif d['siguiente']:
        t, color = f"Ya le alcanza para ser {d['siguiente'].lower()}: falta llegar así al cierre.", M.PAPEL
    else:
        t, color = f"No hay escalón más alto. Que no se agriete la {flojo['nombre'].lower()}.", M.PAPEL
    ls, px = M.lineas_que_caben(t, w, 18, 'negrita', 2)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, r.y + 126 + i * 22), px, 'negrita', color, 'midleft')


def _movimientos(screen, movs: list, x: int, y: int, w: int, maximo: int) -> int:
    """Lo que sumó y lo que restó, una línea por motivo. Devuelve la y final."""
    sobran = len(movs) - maximo
    for i, (motivo, v) in enumerate(movs[:maximo]):
        yc = y + 12 + i * 25
        ficha = pygame.Rect(x, yc - 11, 50, 22)
        pygame.draw.rect(screen, M.TINTA if v >= 0 else M.ROJO, ficha)
        M.texto(screen, _signo(v), ficha.center, 16, 'negrita', M.PAPEL, 'center', 46)
        resto = f" (y {sobran} más)" if sobran > 0 and i == maximo - 1 else ""
        M.texto(screen, motivo + resto, (x + 60, yc), 18, 'texto', M.TINTA, 'midleft', w - 60, 14)
    return y + 25 * min(len(movs), maximo)


def _pilar(screen, d: dict, p: dict, mouse) -> None:
    r = R_PILAR
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, p['nombre'], f"{cifra(p['valor'])} de 100")
    x, w = r.x + 16, r.width - 32
    M.texto(screen, f"{p['que_es']}.", (x, r.y + 56), 19, 'negrita', ancla='midleft', ancho=w)
    M.texto(screen, f"Da: {p['da'][0].lower()}{p['da'][1:]}.", (x, r.y + 80), 18, 'texto', ancla='midleft', ancho=w)
    if p['antes'] is None:
        t, color = "Todavía no hay una temporada cerrada para comparar.", M.GRIS
    else:
        dif = p['valor'] - p['antes']
        t = (f"La temporada pasada cerró en {cifra(p['antes'])}: " + (f"{'sube' if dif > 0 else 'baja'} {_falta(abs(round(dif, 1)))}." if abs(dif) >= .05 else "sigue igual."))
        color = M.ROJO if dif <= -.05 else M.GRIS
    M.texto(screen, t, (x, r.y + 104), 17, 'texto', color, 'midleft', w)
    pygame.draw.line(screen, M.TINTA, (x, r.y + 122), (x + w, r.y + 122), 2)
    M.texto(screen, "Lo que lo movió esta temporada", (x, r.y + 139), 18, 'negrita', ancla='midleft', ancho=w)
    if p['movs']:
        _movimientos(screen, p['movs'], x, r.y + 154, w, 5)
    else:
        M.parrafo(screen, {'ciudad': "Aquí solo cuentan las obras: cada nivel que construyes lo sube al instante.",
                           'chequera': "Nada todavía. La plata se mira al cerrar la temporada."}.get(
                               p['clave'], "Nada todavía. Lo que más pesa se cuenta al cerrar la temporada."), (x, r.y + 156, w, 66), 18, color=M.GRIS)
    ls, px = M.lineas_que_caben(p['consejo'], w, 19, 'negrita', 2)
    base = R_IR.y - 16 - (len(ls) - 1) * 22
    pygame.draw.line(screen, M.TINTA, (x, base - 18), (x + w, base - 18), 2)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, base + i * 22), px, 'negrita', ancla='midleft')
    M.boton(screen, R_IR, DESTINO[p['clave']][1], R_IR.collidepoint(mouse), principal=True, px=20)


# ════════════════════════════════════════════════════════════ la historia
def torres(d: dict) -> list:
    """Una por temporada cerrada, del principio a hoy: {'t', 'total', 'esc', 'antes', 'esc_antes', 'pilares', 'movs', 'tipo'}."""
    fuera = []
    for h in d['historia']:
        try:
            if not fuera:
                fuera.append({'t': h['t'], 'total': float(h['antes']), 'esc': int(h['esc_antes']), 'antes': None, 'pilares': None, 'movs': {}, 'tipo': 'inicio'})
            fuera.append({'t': h['t'], 'total': float(h['total']), 'esc': int(h['esc']), 'antes': float(h['antes']), 'esc_antes': int(h['esc_antes']),
                          'pilares': h['pilares'], 'movs': h['movs'], 'tipo': 'cierre'})
        except (KeyError, TypeError, ValueError) as e:
            logger.error(f"Temporada ilegible en la historia del club: {e}")
    fuera.append({'t': 0, 'total': d['va'], 'esc': CR.escalon_de(d['va']), 'antes': d['total'], 'esc_antes': d['escalon'],
                  'pilares': {p['clave']: p['valor'] for p in d['pilares']}, 'movs': {p['clave']: dict(p['movs']) for p in d['pilares']}, 'tipo': 'hoy'})
    return fuera


def lo_que_peso(movs: dict) -> list:
    """[(pilar, motivo, puntos)] de una temporada, lo más fuerte primero; un motivo que movió varios pilares va sumado."""
    junto: dict = {}
    for k, m in (movs or {}).items():
        for motivo, v in (m or {}).items():
            pilares, total = junto.get(motivo, ([], 0.0))
            junto[motivo] = (pilares + [CR.NOMBRE.get(k, k).lower()], total + float(v))
    return sorted(((", ".join(p), motivo, v) for motivo, (p, v) in junto.items()), key=lambda x: -abs(x[2]))


def _historia(screen, estado: dict, d: dict, lista: list, sel: int, crece: float, mouse) -> None:
    r, a = R_ESCENA, R_TORRES
    _fondo_noche(screen, r, (r.width - 160, 90))
    _regla(screen, pygame.Rect(r.x, a.y, 118, a.height), d['escalon'], d['faltan'])
    n = len(lista)
    M.texto(screen, "El tamaño del club al cerrar cada temporada", (a.x, r.y + 24), 22, 'negrita', M.PAPEL, 'midleft', a.width)
    for i, t in enumerate(lista):
        q = rect_torre(i, n)
        alto = max(6, round(a.height * t['total'] / 100 * crece))
        b = pygame.Rect(q.x, a.bottom - alto, q.width, alto)
        elegida, hoy = i == sel, t['tipo'] == 'hoy'
        if elegida:
            pygame.draw.rect(screen, (58, 58, 58), q)
        if hoy:                                                             # lo de hoy todavía no es definitivo
            pygame.draw.rect(screen, (70, 70, 70), b)
            for y in range(b.y, b.bottom, 12):
                pygame.draw.line(screen, M.PAPEL, (b.x, y), (b.x, min(b.bottom, y + 6)), 2)
                pygame.draw.line(screen, M.PAPEL, (b.right - 1, y), (b.right - 1, min(b.bottom, y + 6)), 2)
            _punteada(screen, b.y, b.x, b.right, M.PAPEL)
        else:
            pygame.draw.rect(screen, M.PAPEL if elegida else SOMBRA, b)
        if q.width >= 30:
            M.texto(screen, cifra(t['total']), (b.centerx, b.y - 13), 18, 'negrita', M.PAPEL, 'center', q.width + 2)
        cambio = t['esc'] - t.get('esc_antes', t['esc'])
        if cambio and not hoy:
            c = pygame.Rect(0, 0, 18, 18)
            c.center = (b.centerx, b.y - (36 if q.width >= 30 else 14))
            M.signo(screen, '▲' if cambio > 0 else '▼', c, M.PAPEL if cambio > 0 else M.ROJO_CLARO)
        nombre = {'inicio': "Inicio", 'hoy': "Hoy"}.get(t['tipo'], f"T{t['t']}")
        if q.width >= 30 or i in (0, n - 1, sel):
            M.texto(screen, nombre, (q.centerx, a.bottom + 22), 17, 'negrita', M.PAPEL if elegida else M.GRIS_CLARO, 'center', max(44, q.width))
        navegacion.registrar(q, nombre, sel=elegida, al_enfocar=lambda k=i: estado.__setitem__('crece_torre', k))
    pygame.draw.line(screen, M.PAPEL, (a.x - 8, a.bottom), (r.right - 8, a.bottom), 3)
    if n == 1:
        M.parrafo(screen, "Todavía no has cerrado una temporada con este club. Cuando la cierres, aquí se levanta la primera torre.",
                  (a.x + 140, a.y + 60, a.width - 170, 90), 21, 'negrita', M.PAPEL)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    _temporada(screen, lista[sel])


def _temporada(screen, t: dict) -> None:
    """La ficha de la temporada elegida: de dónde a dónde, cada pilar y lo que más pesó."""
    r = R_LADO
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, {'inicio': "Así empezó", 'hoy': "La temporada en curso"}.get(t['tipo'], f"Temporada {t['t']}"))
    x, w = r.x + 16, r.width - 32
    nombre = CR.nombre_escalon(t['esc'])
    n = M.texto(screen, cifra(t['total']), (x + w, r.y + 72), 60, 'titulo', ancla='midright')
    M.texto(screen, nombre, (x, r.y + 72), 48, 'titulo', ancla='midleft', ancho=n.x - x - 10)
    if t['tipo'] == 'inicio':
        M.parrafo(screen, "El tamaño que tenía el club cuando empezaron a contarse los pilares.", (x, r.y + 110, w, 60), 19, 'texto', M.GRIS)
        return
    cambio, dif = t['esc'] - t['esc_antes'], t['total'] - t['antes']
    antes = CR.nombre_escalon(t['esc_antes']).lower()
    hoy = t['tipo'] == 'hoy'
    frase = (f"{'Subiría' if hoy else 'Subió'} un escalón: era {antes}." if cambio > 0 else f"{'Bajaría' if hoy else 'Bajó'} un escalón: era {antes}." if cambio < 0
             else f"{'Seguiría' if hoy else 'Siguió'} en el mismo escalón.")
    M.texto(screen, f"{frase} Antes, {cifra(t['antes'])} ({_signo(dif)}).", (x, r.y + 112), 18, 'negrita', M.ROJO if cambio < 0 else M.TINTA, 'midleft', w)
    M.texto(screen, "Todavía se mueve: se decide al cerrar la temporada." if hoy else "Los pilares, al cierre:", (x, r.y + 138), 17, 'texto', M.GRIS, 'midleft', w)
    for i, k in enumerate(CR.PILARES):
        y, v = r.y + 166 + i * 34, float((t['pilares'] or {}).get(k, 0))
        d = sum((t['movs'].get(k) or {}).values())
        M.texto(screen, CR.NOMBRE[k], (x, y), 18, 'negrita', ancla='midleft', ancho=138)
        M.barra(screen, (x + 146, y - 7, w - 146 - 102, 14), v, 100, M.TINTA)
        M.texto(screen, cifra(v), (x + w - 62, y), 18, 'negrita', ancla='midright')
        M.texto(screen, _signo(d) if abs(d) >= .05 else "igual", (x + w, y), 17, 'texto', M.ROJO if d <= -.05 else M.GRIS, 'midright', 56)
    y = r.y + 336
    pygame.draw.line(screen, M.TINTA, (x, y), (x + w, y), 2)
    M.texto(screen, "Lo que más pesa hasta ahora" if hoy else "Lo que más pesó", (x, y + 20), 22, 'negrita', ancla='midleft', ancho=w)
    peso = lo_que_peso(t['movs'])[:4]
    if not peso:
        M.parrafo(screen, "Nada movió los pilares.", (x, y + 40, w, 40), 18, color=M.GRIS)
    for i, (pilares, motivo, v) in enumerate(peso):
        yc = y + 54 + i * 47
        ficha = pygame.Rect(x, yc - 13, 56, 28)
        pygame.draw.rect(screen, M.TINTA if v >= 0 else M.ROJO, ficha)
        M.texto(screen, _signo(v), ficha.center, 18, 'negrita', M.PAPEL, 'center', 52)
        M.texto(screen, motivo, (x + 68, yc - 8), 19, 'negrita', ancla='midleft', ancho=w - 68)
        M.texto(screen, f"En {pilares}", (x + 68, yc + 13), 16, 'texto', M.GRIS, 'midleft', w - 68, 14)


# ════════════════════════════════════════════════════════════ tu liga
def _elegir_club(estado: dict, n: int, total: int) -> None:
    n = max(0, min(n, total - 1))
    s = int(estado.get('crece_scroll', 0) or 0)
    estado['crece_club'], estado['crece_scroll'] = n, max(n - FILAS + 1, min(s, n))


def _liga(screen, estado: dict, lista: list, sel: int, crece: float, mouse) -> None:
    r, mi, total = R_ESCENA, estado['mi_equipo'], len(lista)
    scroll = estado['crece_scroll'] = max(0, min(int(estado.get('crece_scroll', 0) or 0), max(0, total - FILAS)))
    M.vineta(screen, r)
    M.encabezados(screen, (r.x, r.y, r.width, 36), [("Club", r.x + 104, 'midleft'), ("Tamaño", r.x + 392, 'midleft'), ("Escalón", r.right - 28, 'midright')], px=18)
    for i, (club, t) in enumerate(lista[scroll:scroll + FILAS]):
        k, q = scroll + i, rect_club(i)
        color, suave = M.franja(screen, q, k, k == sel, q.collidepoint(mouse))
        navegacion.fila(q, 'crece_liga', k, sel, total, al_enfocar=lambda n=k: _elegir_club(estado, n, total))
        M.texto(screen, k + 1, (q.x + 30, q.centery), 20, 'negrita', suave, 'center')
        M.insignia(screen, club, (q.x + 74, q.centery), 34)
        M.texto(screen, club.nombre, (q.x + 101, q.centery), 20, 'negrita' if club is mi else 'texto', color, 'midleft', 270)
        if club is mi:
            pygame.draw.rect(screen, M.ROJO, (q.x, q.y, 6, q.height))
        b = pygame.Rect(q.x + 389, q.centery - 8, 210, 16)
        M.barra(screen, b, t * crece, 100, color, (90, 90, 90) if k == sel else M.PISTA)
        for m in range(1, 5):
            pygame.draw.line(screen, M.TINTA if k == sel else M.PAPEL, (b.x + b.width * m // 5, b.y), (b.x + b.width * m // 5, b.bottom - 1), 2)
        M.texto(screen, cifra(t), (b.right + 12, q.centery), 20, 'negrita', color, 'midleft')
        M.texto(screen, CR.nombre_escalon(CR.escalon_de(t)), (q.right - 12, q.centery), 18, 'negrita', color, 'midright', 110)
    M.deslizador(screen, (r.right - 11, r.y + 38, 6, FILAS * ALTO_FILA), scroll, FILAS, total, r, lambda v: estado.__setitem__('crece_scroll', v))
    _club(screen, estado, lista, sel)


def _club(screen, estado: dict, lista: list, sel: int) -> None:
    r, mi, (club, t) = R_LADO, estado['mi_equipo'], lista[sel]
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, club.nombre)
    x, w, esc = r.x + 16, r.width - 32, CR.escalon_de(t)
    M.insignia(screen, club, (r.centerx, r.y + 134), 160)
    M.texto(screen, CR.nombre_escalon(esc), (r.centerx, r.y + 250), 56, 'titulo', ancla='center', ancho=w)
    M.texto(screen, f"{cifra(t)} sobre 100, {sel + 1}º de {len(lista)} en la liga", (r.centerx, r.y + 288), 19, 'negrita', ancla='center', ancho=w)
    pygame.draw.line(screen, M.TINTA, (x, r.y + 314), (x + w, r.y + 314), 2)
    mio, cambio = CR.tamano(mi), CR.ganado(club)
    if club is mi:
        arriba = [c for c, v in lista if v > mio]
        frase = f"El siguiente a alcanzar: {arriba[-1].nombre}." if arriba else "Nadie más grande en la liga. Ahora hay que portarse como tal."
    elif abs(t - mio) < .5:
        frase = "Del mismo tamaño que tú. Aquí alguien sobra."
    else:
        frase = f"Te lleva {_falta(round(t - mio, 1))} puntos de tamaño." if t > mio else f"Le llevas {_falta(round(mio - t, 1))} puntos de tamaño."
    movida = ("No ha cambiado de tamaño desde que empezó tu carrera." if abs(cambio) < .5 else
              f"Ha {'crecido' if cambio > 0 else 'perdido'} {_falta(abs(round(cambio, 1)))} puntos desde que empezó tu carrera.")
    y = M.parrafo(screen, frase, (x, r.y + 330, w, 56), 22, 'negrita')
    y = M.parrafo(screen, movida, (x, y + 8, w, 50), 19, 'texto', M.ROJO if cambio <= -.5 else M.TINTA)
    M.parrafo(screen, "Los demás también crecen y se achican al cerrar la temporada: según terminen por encima o por debajo de lo que "
              "se espera de su tamaño, más títulos, ascensos y descensos.", (x, y + 14, w, 100), 17, 'texto', M.GRIS)


# ════════════════════════════════════════════════════════════ entrada
def _crece(estado: dict) -> float:
    """0 a 1 mientras crecen al abrir la pantalla; cambiar de pilar o de vista no lo repite."""
    ahora = pygame.time.get_ticks()
    if ahora - estado.get('_crece_visto', -10 ** 6) > MS_PAUSA:
        estado['_crece_t0'] = ahora
    if not estado.get('animaciones', True) or M.LECTURA['quieto']:
        return 1.0
    k = min(1.0, (ahora - estado.get('_crece_t0', 0)) / MS_ENTRADA)
    return 1 - (1 - k) ** 3


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        d = CR.info(estado)
        if d is None:
            return 'league_screen'
        crece = _crece(estado)
        vista = estado.get('crece_vista') if estado.get('crece_vista') in dict(VISTAS) else 'pilares'
        lista, temporadas = CR.ranking(estado), torres(d)

        def indice(clave: str, n: int, defecto: int) -> int:
            v = estado.get(clave)
            return max(0, min(n - 1, v if isinstance(v, int) else defecto))
        flojo, al_llegar = CR.PILARES.index(d['flojo']), False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            k = ev.key if ev.type == pygame.KEYDOWN else None
            if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE) or (clic and M.R_VOLVER.collidepoint(clic)):
                return 'league_screen'
            claves, antes = [c for c, _t in VISTAS], vista
            if k == pygame.K_TAB:
                vista = claves[(claves.index(vista) + (-1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1)) % 3]
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3):
                vista = claves[k - pygame.K_1]
            elif clic and any(r.collidepoint(clic) for _c, _t, r in rects_vistas()):
                vista = next(c for c, _t, r in rects_vistas() if r.collidepoint(clic))
            elif vista == 'pilares':
                sel = indice('crece_pilar', 5, flojo)
                sobre = next((i for i in range(5) if clic and rect_pilar(i).collidepoint(clic)), None)
                if (k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_i) or (clic and R_IR.collidepoint(clic))
                        or (sobre == sel and getattr(ev, 'nav', False))):      # Enter sobre el pilar con el foco
                    return DESTINO[CR.PILARES[sel]][0]
                if sobre is not None:
                    estado['crece_pilar'] = sobre
                elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                    estado['crece_pilar'] = (sel + (1 if k == pygame.K_RIGHT else -1)) % 5
            elif vista == 'historia':
                n = len(temporadas)
                if k in (pygame.K_LEFT, pygame.K_RIGHT):
                    estado['crece_torre'] = max(0, min(n - 1, indice('crece_torre', n, n - 1) + (1 if k == pygame.K_RIGHT else -1)))
                for i in range(n):
                    if clic and rect_torre(i, n).collidepoint(clic):
                        estado['crece_torre'] = i
            else:
                sel = indice('crece_club', len(lista), 0)
                if k in (pygame.K_UP, pygame.K_DOWN):
                    _elegir_club(estado, sel + (1 if k == pygame.K_DOWN else -1), len(lista))
                for i in range(min(FILAS, len(lista))):
                    if clic and rect_club(i).collidepoint(clic):
                        _elegir_club(estado, int(estado.get('crece_scroll', 0) or 0) + i, len(lista))
            if vista != antes and (k or getattr(ev, 'nav', False)):        # sin ratón: el foco pasa a lo elegido de la vista nueva
                al_llegar = (navegacion.enfocado() or {}).get('rect') not in [r for _c, _t, r in rects_vistas()]
        estado['crece_vista'] = vista

        mouse = pygame.mouse.get_pos()
        M.papel(screen)
        M.cabecera(screen, "El club", mouse, f"{d['club']}: {d['nombre'].lower()}, {cifra(d['total'])} sobre 100", estado['mi_equipo'])
        M.pestanas(screen, rects_vistas(), vista, mouse, 18, 'crecimiento')
        if vista == 'pilares':
            sel = indice('crece_pilar', 5, flojo)
            _pilares(screen, estado, d, sel, crece, mouse)
            _resumen(screen, d)
            _pilar(screen, d, d['pilares'][sel], mouse)
        elif vista == 'historia':
            _historia(screen, estado, d, temporadas, indice('crece_torre', len(temporadas), len(temporadas) - 1), crece, mouse)
        else:
            mio = next((i for i, (c, _v) in enumerate(lista) if c is estado['mi_equipo']), 0)
            _liga(screen, estado, lista, indice('crece_club', len(lista), mio), crece, mouse)
        if al_llegar:
            n = len(temporadas)
            navegacion.enfocar(rect_pilar(indice('crece_pilar', 5, flojo)) if vista == 'pilares' else rect_torre(indice('crece_torre', n, n - 1), n)
                               if vista == 'historia' else rect_club(max(0, indice('crece_club', len(lista), mio) - int(estado.get('crece_scroll', 0) or 0))))
        estado['_crece_visto'] = pygame.time.get_ticks()
        return None
    except Exception as e:
        logger.error(f"Error en crecimiento_screen: {e}", exc_info=True)
        return 'league_screen'
