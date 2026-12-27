# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO QUE DEJA LA RUEDA DE PRENSA
- balance(...): lo que se movió (vestuario, afición, directiva, rival, medio, tarjetas y promesa) con caras, flechas y
  barras cortas. Sirve para una respuesta y para la rueda entera.
- dibujar(...): el cierre, con la portada del medio (torcida, normal o a favor) y el balance al lado.
"""
from __future__ import annotations

import math
from dataclasses import replace

import pygame

from alpha_football import identidad, prensa
from alpha_football.aspecto import salto_guardado
from alpha_football.prensa_medios import MEDIOS
from alpha_football.ui import manga as M
from alpha_football.ui import prensa_gente as PG
from alpha_football.ui import prensa_sala as PS
from alpha_football.ui import vinetas as V
from alpha_football.ciudad import talla_estadio

R_PORTADA = pygame.Rect(34, 66, 700, 628)
R_BALANCE = pygame.Rect(760, 122, 500, 500)
R_CERRAR = pygame.Rect(976, 634, 284, 62)
TOPES = {'plantel': 5, 'aficion': 2, 'directiva': 3, 'rival': 5, 'medio': 8}


def club_rival(estado: dict, ov: dict, nombre: str = ''):
    """El rival de este partido o, con `nombre`, el que oyó tus palabras."""
    nombre = nombre or str(ov.get('rival') or '')
    for eq in getattr(estado.get('liga'), 'equipos', None) or []:
        if eq.nombre == nombre:
            return eq
    return prensa._buscar_equipo(estado, ov.get('rival_id')) if nombre == ov.get('rival') else None


# ════════════════════════════════════════════════════════════ dibujitos
def carita(s, c: tuple, r: int, animo: int) -> None:
    """Contenta, igual o molesta: se distingue por la boca, no por el color."""
    x, y = c
    pygame.draw.circle(s, M.TINTA, c, r)
    pygame.draw.circle(s, M.PAPEL, c, r - 2)
    for d in (-1, 1):
        pygame.draw.circle(s, M.TINTA, (x + d * r * .36, y - r * .22), max(1, round(r * .14)))
    if animo:
        pts = [(x + k * r * .16, y + r * .36 + animo * r * .24 * (1 - (k / 3) ** 2) - (r * .12 if animo > 0 else -r * .1)) for k in range(-3, 4)]
        pygame.draw.lines(s, M.TINTA, False, pts, max(2, r // 6))
    else:
        pygame.draw.line(s, M.TINTA, (x - r * .4, y + r * .38), (x + r * .4, y + r * .38), max(2, r // 6))


def tipo_de_pista(p: str) -> str:
    if p.startswith("Promet"):
        return 'promesa'
    return 'riesgo' if p.startswith(("Riesgo", "Ojo", "Le molesta", "Suena")) else 'gusta'


def icono_pista(s, cual: str, c: tuple, color: tuple, r: int = 8) -> None:
    x, y = c
    if cual == 'riesgo':
        pygame.draw.polygon(s, color, [(x, y - r), (x + r, y + r - 1), (x - r, y + r - 1)], 2)
        pygame.draw.line(s, color, (x, y - r // 3), (x, y + r // 3), 2)
        pygame.draw.rect(s, color, (x - 1, y + r // 2 + 1, 2, 2))
    elif cual == 'promesa':                                # un papel con su firma
        pygame.draw.rect(s, color, (x - r + 1, y - r, 2 * r - 3, 2 * r), 2)
        for k in (-3, 0):
            pygame.draw.line(s, color, (x - r // 2, y + k), (x + r // 2 - 1, y + k), 1)
        pygame.draw.lines(s, color, False, [(x - 4, y + 5), (x - 1, y + 3), (x + 1, y + 5), (x + 4, y + 2)], 2)
    else:                                                  # un corazón
        for d in (-1, 1):
            pygame.draw.circle(s, color, (x + d * r * .45, y - r * .25), r * .52)
        M.poligono(s, [(x - r * .92, y), (x + r * .92, y), (x, y + r)], color)


def _dibujo(s, cual: str, c: tuple, color: tuple, fondo: tuple) -> None:
    """El dibujo de cada casilla del balance, en unos 40 px."""
    x, y = c
    if cual == 'aficion':                                  # dos hinchas con la bufanda en alto
        for d in (-11, 11):
            pygame.draw.circle(s, color, (x + d, y + 2), 7)
            pygame.draw.rect(s, color, (x + d - 9, y + 10, 18, 11), border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.rect(s, M.TINTA, (x - 22, y - 18, 44, 11))
        for k in range(5):
            pygame.draw.rect(s, M.PAPEL if k % 2 else M.ROJO, (x - 20 + k * 8, y - 16, 8, 7))
    elif cual == 'directiva':                              # el maletín
        pygame.draw.rect(s, color, (x - 8, y - 17, 16, 10), 3, border_radius=3)
        pygame.draw.rect(s, color, (x - 21, y - 10, 42, 28), border_radius=4)
        pygame.draw.line(s, fondo, (x - 21, y + 2), (x + 20, y + 2), 2)
        pygame.draw.rect(s, fondo, (x - 4, y - 2, 8, 8))
    elif cual == 'medio':                                  # el periódico
        pygame.draw.rect(s, color, (x - 19, y - 18, 38, 36), 3)
        pygame.draw.rect(s, color, (x - 14, y - 13, 28, 7))
        pygame.draw.rect(s, color, (x - 14, y - 2, 12, 14))
        for k in range(4):
            pygame.draw.line(s, color, (x + 2, y - 1 + k * 4), (x + 13, y - 1 + k * 4), 2)
    elif cual == 'tarjetas':
        for dx, tono, giro in ((-8, (255, 214, 0), 10), (8, M.ROJO, -8)):
            t = pygame.Surface((22, 32), pygame.SRCALPHA)
            t.fill(M.TINTA)
            pygame.draw.rect(t, tono, (2, 2, 18, 28))
            t = pygame.transform.rotozoom(t, giro, 1)
            s.blit(t, t.get_rect(center=(x + dx, y)))
    elif cual == 'promesa':
        icono_pista(s, 'promesa', c, color, 18)


def _barra(s, x: int, y: int, ancho: int, valor: float, tope: float, u: float, claro: bool) -> None:
    """Del centro hacia la derecha lo que sube; hacia la izquierda, en rojo, lo que baja."""
    base = pygame.Rect(x, y, ancho, 8)
    pygame.draw.rect(s, (90, 90, 90) if claro else M.PISTA, base)
    largo = round(ancho / 2 * min(1, abs(valor) / tope) * u)
    if valor and largo < 5 and u > .5:
        largo = 5
    q = pygame.Rect(base.centerx - (largo if valor < 0 else 0), y, largo, 8)
    pygame.draw.rect(s, (M.ROJO_CLARO if claro else M.ROJO) if valor < 0 else (M.PAPEL if claro else M.TINTA), q)
    pygame.draw.line(s, M.PAPEL if claro else M.TINTA, (base.centerx, y - 3), (base.centerx, y + 10), 2)


def _flecha(s, x: int, y: int, valor: float, color: tuple) -> None:
    if valor:
        M.signo(s, '▲' if valor > 0 else '▼', pygame.Rect(x - 9, y - 9, 18, 18), color if valor > 0 else M.ROJO)
    else:
        pygame.draw.rect(s, M.APAGADO, (x - 8, y - 2, 16, 4))


# ════════════════════════════════════════════════════════════ el balance
def _casilla(s, r: pygame.Rect, cual: str, titulo: str, valor, u: float, equipo=None, nota: str = '') -> None:
    """`valor`: un número con su barra, o True / False (pasa o no pasa)."""
    hay = bool(valor)
    pygame.draw.rect(s, M.PAPEL if hay else M.TONO, r)
    pygame.draw.rect(s, M.TINTA if hay else M.APAGADO, r, 3 if hay else 2)
    color = M.TINTA if hay else M.APAGADO
    c = (r.x + 32, r.y + 34)
    if equipo is not None:
        M.insignia(s, equipo, c, 42)
    elif cual == 'rival':
        M.signo(s, '✗', pygame.Rect(c[0] - 12, c[1] - 12, 24, 24), color)
    elif cual == 'tarjetas' and not hay:
        pygame.draw.rect(s, color, (c[0] - 10, c[1] - 15, 20, 30), 3)
    else:
        _dibujo(s, cual, c, color, M.PAPEL if hay else M.TONO)
    M.texto(s, titulo, (r.x + 62, r.y + 22), 18, 'negrita', M.TINTA if hay else M.GRIS, 'midleft', r.width - 70, 14)
    if isinstance(valor, bool):
        M.texto(s, nota, (r.x + 62, r.y + 45), 16, 'texto', M.ROJO if hay and cual == 'tarjetas' else M.GRIS, 'midleft', r.width - 70, 14)
        return
    _flecha(s, r.x + 72, r.y + 46, valor, M.TINTA)
    M.texto(s, nota or ("sube" if valor > 0 else "baja" if valor < 0 else "igual"), (r.x + 88, r.y + 46), 16, 'texto', M.GRIS, 'midleft', r.right - r.x - 94, 14)
    _barra(s, r.x + 12, r.bottom - 18, r.width - 24, valor, TOPES[cual], u, False)


def _caras(s, estado: dict, nombres: list, r: pygame.Rect, contentos: bool) -> int:
    """Las caras de los que cambiaron de ánimo, con su gesto. Devuelve la x donde sigue."""
    from alpha_football.ui import figuras_tinta as F, laminas as L
    equipo = estado.get('mi_equipo')
    plantel = {prensa._efectos._nombre_corto(j): j for j in reversed(getattr(equipo, 'jugadores', None) or [])}
    x, lado = r.x, r.height - 24
    for n in nombres[:3]:
        q = pygame.Rect(x, r.y, lado, lado)
        j = plantel.get(n)
        pygame.draw.rect(s, M.TONO, q)
        if j is not None:
            p = F.persona(j, equipo, salto_guardado(estado, j))
            boca, mirada = ('sonrisa', 'risuena') if contentos else ('seria', 'fiera')
            p = replace(p, rasgos={**p.rasgos, 'boca': boca, 'mirada': mirada}, clave=p.clave + (boca, mirada))
            s.blit(L.retrato(p, lado, lado), q)
        pygame.draw.rect(s, M.TINTA if contentos else M.ROJO, q, 3)
        v = pygame.Rect(q.right - 24, q.bottom - 24, 24, 24)
        pygame.draw.rect(s, M.TINTA if contentos else M.ROJO, v)
        M.signo(s, '▲' if contentos else '▼', v.inflate(-10, -10), M.PAPEL)
        M.texto(s, n, (q.centerx, q.bottom + 13), 16, 'negrita', ancla='center', ancho=lado + 4, minimo=13)
        x += lado + 10
    return x


def _vestuario(s, estado: dict, re: dict, r: pygame.Rect, u: float) -> None:
    M.vineta(s, r)
    v = float(re.get('plantel') or 0)
    M.texto(s, "El vestuario", (r.x + 16, r.y + 26), 30, 'titulo', ancla='midleft')
    _flecha(s, r.right - 158, r.y + 24, v, M.TINTA)
    _barra(s, r.right - 138, r.y + 20, 120, v, TOPES['plantel'], u, False)
    contentos, molestos = list(re.get('contentos') or []), list(re.get('molestos') or [])
    caja = pygame.Rect(r.x + 16, r.y + 50, r.width - 32, r.height - 60)
    if not contentos and not molestos:
        carita(s, (caja.x + 46, caja.centery), 36, 0)
        M.parrafo(s, "Nadie levantó la vista del celular. El ánimo sigue igual.", (caja.x + 104, caja.centery - 26, caja.width - 110, 60), 20, 'negrita')
        return
    n = len(contentos[:3]) + len(molestos[:3])
    lado = min(caja.height - 24, (caja.width - 18 - 10 * n) // n, 112)          # todas del mismo tamaño y en una sola fila
    fila = pygame.Rect(caja.x, caja.y + (caja.height - lado - 24) // 2, caja.width, lado + 24)
    x = _caras(s, estado, contentos, fila, True)
    if contentos and molestos:
        pygame.draw.line(s, M.TINTA, (x + 2, fila.y), (x + 2, fila.bottom - 4), 3)
        x += 14
    _caras(s, estado, molestos, pygame.Rect(x, fila.y, fila.width, fila.height), False)


def balance(screen, estado: dict, ov: dict, re: dict, rect: pygame.Rect, t: float, apilado: bool = False) -> None:
    """Vestuario y seis casillas; `apilado`: una cosa debajo de la otra (el cierre)."""
    r, u = pygame.Rect(rect), 1 - (1 - min(1.0, t / 520)) ** 3
    if apilado:
        a, b = pygame.Rect(r.x, r.y, r.width, 206), pygame.Rect(r.x, r.y + 216, r.width, r.height - 216)
        columnas, filas = 2, 3
    else:
        a, b = pygame.Rect(r.x, r.y, 420, r.height), pygame.Rect(r.x + 432, r.y, r.width - 432, r.height)
        columnas, filas = 3, 2
    _vestuario(screen, estado, re, a, u)
    ancho, alto = (b.width - 10 * (columnas - 1)) // columnas, (b.height - 10 * (filas - 1)) // filas
    rival = str(re.get('rival_nombre') or '')
    equipo = club_rival(estado, ov, rival) if rival else club_rival(estado, ov)
    dato = float(re.get('rival') or 0)
    casillas = (('aficion', "Afición", float(re.get('aficion') or 0), None, ''),
                ('directiva', "Directiva", float(re.get('directiva') or 0), None, ''),
                ('rival', "Rival", dato, equipo, "se crece" if dato > 0 else "se achica" if dato < 0 else "ni caso"),
                ('medio', "Los medios" if apilado else "El medio", float(re.get('medio') or 0), None, ''),
                ('tarjetas', "Tarjetas", bool(re.get('tarjetas')), None, "saldrán más" if re.get('tarjetas') else "sin cambio"),
                ('promesa', "Promesa", bool(re.get('promesa')), None, "ahora, a ganar" if re.get('promesa') else "ninguna"))
    for i, (cual, titulo, valor, eq, nota) in enumerate(casillas):
        q = pygame.Rect(b.x + (i % columnas) * (ancho + 10), b.y + (i // columnas) * (alto + 10), ancho, alto)
        _casilla(screen, q, cual, titulo, valor, u, eq, nota)


# ════════════════════════════════════════════════════════════ la portada
PAPELES = {k: v['papel'] for k, v in PG.DIARIOS.items()}
LEMAS = {k: v['lema'] for k, v in MEDIOS.items()}
_TITULARES = {
    'serio': (42, 'negrita', False),
    'sensacionalista': (66, 'titulo', True),
    'aficion': (58, 'titulo', False),
    'economia': (40, 'negrita', False),
    'cantera': (56, 'titulo', False),
    'datos': (42, 'negrita', False),
    'historia': (42, 'negrita', False),
    'humor': (62, 'titulo', True),
    'mundo': (54, 'titulo', False),
}


def _cabecera(s, medio: str, w: int, colores: tuple) -> int:
    """El nombre del periódico con el estilo de cada uno. Devuelve la y donde sigue la página."""
    medio = medio if medio in PG.DIARIOS else 'serio'
    m, q = MEDIOS[medio], PG.DIARIOS[medio]
    lema, color, tinta = m['lema'], q['color'], q['tinta']
    if medio == 'serio':
        M.texto(s, m['nombre'], (w // 2, 40), 52, 'negrita', color, 'center', w - 60)
        for y, g in ((72, 4), (79, 1), (101, 1)):
            pygame.draw.line(s, M.TINTA, (22, y), (w - 22, y), g)
        M.texto(s, lema, (w // 2, 91), 16, 'texto', M.GRIS, 'center')
        return 108
    if medio == 'sensacionalista':
        pygame.draw.rect(s, M.ROJO, (0, 0, w, 84))
        puntas = []
        for i in range(28):
            a, largo = i * math.pi / 14, 74 if i % 2 else 52
            puntas.append((w - 74 + math.cos(a) * largo, 48 + math.sin(a) * largo * .78))
        M.poligono(s, puntas, color)
        pygame.draw.polygon(s, M.TINTA, puntas, 3)
        M.texto(s, "¡YA!", (w - 74, 52), 40, 'titulo', M.TINTA, 'center')
        M.texto(s, m['nombre'].upper(), (24, 46), 72, 'titulo', color, 'midleft', w - 190)
        pygame.draw.rect(s, M.TINTA, (0, 84, w - 150, 22))
        M.texto(s, lema, (24, 95), 16, 'negrita', M.PAPEL, 'midleft')
        return 112
    if medio == 'aficion':
        for i in range(24):                                    # la bufanda del club, de lado a lado
            pygame.draw.rect(s, colores[i % 2], (i * w // 24, 0, w // 24 + 1, 14))
        pygame.draw.rect(s, color, (0, 14, w, 66))
        M.texto(s, m['nombre'], (24, 50), 60, 'titulo', M.PAPEL, 'midleft', w - 60)
        M.texto(s, lema, (24, 95), 17, 'negrita', color, 'midleft')
        pygame.draw.line(s, color, (0, 108), (w, 108), 3)
        return 114
    if medio == 'economia':                                    # diario financiero clásico sobre papel salmón
        pygame.draw.line(s, color, (20, 10), (w - 20, 10), 4)
        pygame.draw.line(s, color, (20, 17), (w - 20, 17), 1)
        # Moneda-rombo con signo $ a la izquierda y sello financiero a la derecha
        rombo = [(54, 24), (80, 48), (54, 72), (28, 48)]
        M.poligono(s, rombo, color)
        pygame.draw.polygon(s, M.TINTA, rombo, 2)
        M.texto(s, "$", (54, 49), 30, 'negrita', tinta, 'center')
        M.texto(s, m['nombre'].upper(), (w // 2, 48), 44, 'negrita', color, 'center', w - 210)
        sello = pygame.Rect(w - 112, 30, 90, 36)
        pygame.draw.rect(s, color, sello, 2)
        M.texto(s, "BALANCES", (sello.centerx, sello.y + 11), 13, 'negrita', color, 'center')
        M.texto(s, "▲ MERCADO", (sello.centerx, sello.y + 26), 13, 'texto', M.TINTA, 'center')
        pygame.draw.line(s, color, (20, 80), (w - 20, 80), 2)
        pygame.draw.line(s, color, (20, 104), (w - 20, 104), 2)
        M.texto(s, "EDICIÓN ECONÓMICA", (26, 92), 13, 'negrita', color, 'midleft')
        M.texto(s, lema, (w // 2, 92), 16, 'texto', M.TINTA, 'center')
        M.texto(s, "CAJA", (w - 26, 92), 13, 'negrita', color, 'midright')
        return 112
    if medio == 'cantera':                                     # deportivo juvenil con banderín diagonal y brote
        cinta = [(0, 0), (w, 0), (w, 13), (0, 23)]
        M.poligono(s, cinta, color)
        pygame.draw.line(s, M.TINTA, (0, 23), (w, 13), 3)
        # Emblema redondo con semilla y dos hojas
        cx, cy = 58, 56
        pygame.draw.circle(s, M.TINTA, (cx, cy), 26)
        pygame.draw.circle(s, color, (cx, cy), 22)
        pygame.draw.line(s, M.TINTA, (cx, cy + 11), (cx, cy - 9), 4)
        M.poligono(s, [(cx, cy - 2), (cx - 13, cy - 13), (cx - 9, cy + 2)], M.PAPEL)
        pygame.draw.polygon(s, M.TINTA, [(cx, cy - 2), (cx - 13, cy - 13), (cx - 9, cy + 2)], 2)
        M.poligono(s, [(cx, cy - 5), (cx + 14, cy - 16), (cx + 10, cy - 1)], M.PAPEL)
        pygame.draw.polygon(s, M.TINTA, [(cx, cy - 5), (cx + 14, cy - 16), (cx + 10, cy - 1)], 2)
        pygame.draw.rect(s, color, (98, 63, 286, 13))          # subrayado lima tras el título
        M.texto(s, m['nombre'], (100, 58), 60, 'titulo', M.TINTA, 'midleft', w - 230)
        etiqueta = pygame.Rect(w - 118, 36, 96, 30)
        pygame.draw.rect(s, M.TINTA, etiqueta, border_radius=4)
        M.texto(s, "CANTERA", etiqueta.center, 22, 'titulo', color, 'center')
        for x0 in range(22, w - 22, 18):
            pygame.draw.line(s, color, (x0, 88), (min(w - 22, x0 + 10), 88), 3)
        M.texto(s, lema, (26, 101), 16, 'negrita', (48, 86, 20), 'midleft')
        pygame.draw.line(s, M.TINTA, (22, 112), (w - 22, 112), 2)
        return 116
    if medio == 'datos':                                       # estilo planilla / infografía con cuadrícula y barras
        for gx in range(0, w, 24):
            pygame.draw.line(s, (212, 232, 242), (gx, 0), (gx, 82), 1)
        for gy in range(0, 84, 18):
            pygame.draw.line(s, (212, 232, 242), (0, gy), (w, gy), 1)
        # Logo de gráfico de barras en caja
        caja = pygame.Rect(22, 16, 54, 52)
        pygame.draw.rect(s, M.PAPEL, caja)
        pygame.draw.rect(s, M.TINTA, caja, 3)
        for i, alto in enumerate((14, 28, 20, 36)):
            br = pygame.Rect(caja.x + 6 + i * 11, caja.bottom - 6 - alto, 8, alto)
            pygame.draw.rect(s, color if i % 2 == 0 else M.TINTA, br)
        pygame.draw.line(s, M.TINTA, (88, 14), (88, 70), 4)
        M.texto(s, m['nombre'].upper(), (104, 43), 48, 'negrita', M.TINTA, 'midleft', w - 230)
        pildora = pygame.Rect(w - 114, 26, 92, 32)
        pygame.draw.rect(s, color, pildora, border_radius=4)
        pygame.draw.rect(s, M.TINTA, pildora, 2, border_radius=4)
        M.texto(s, "90' DATOS", pildora.center, 18, 'negrita', tinta, 'center')
        pygame.draw.rect(s, M.TINTA, (0, 82, w, 24))
        for sep in (160, w - 140):
            pygame.draw.line(s, color, (sep, 85), (sep, 103), 2)
        M.texto(s, "ÍNDICE", (24, 94), 14, 'negrita', color, 'midleft')
        M.texto(s, lema, (w // 2, 94), 15, 'texto', M.PAPEL, 'center')
        M.texto(s, "DATOS", (w - 24, 94), 14, 'negrita', color, 'midright')
        return 112
    if medio == 'historia':                                    # gaceta antigua con marco doble, esquinas y balones clásicos
        marco = pygame.Rect(16, 10, w - 32, 96)
        pygame.draw.rect(s, color, marco, 3)
        pygame.draw.rect(s, color, marco.inflate(-10, -10), 1)
        for ex, ey in (marco.topleft, marco.topright, marco.bottomleft, marco.bottomright):
            pygame.draw.rect(s, color, (ex - 5, ey - 5, 10, 10))
        # Dos balones antiguos con costuras a los lados del nombre
        for bx in (56, w - 56):
            pygame.draw.circle(s, (226, 206, 170), (bx, 46), 18)
            pygame.draw.circle(s, color, (bx, 46), 18, 3)
            pygame.draw.line(s, color, (bx - 16, 46), (bx + 16, 46), 2)
            pygame.draw.arc(s, color, (bx - 10, 28, 20, 36), -1.1, 1.1, 2)
            pygame.draw.arc(s, color, (bx - 10, 28, 20, 36), 2.0, 4.2, 2)
        M.texto(s, m['nombre'], (w // 2, 44), 44, 'negrita', color, 'center', w - 180)
        pygame.draw.line(s, (182, 140, 74), (92, 71), (w - 92, 71), 2)
        M.texto(s, f"— {lema} —", (w // 2, 87), 16, 'texto', color, 'center')
        return 114
    if medio == 'humor':                                       # semanario satírico: banda naranja con dientes y logo del caño
        pygame.draw.rect(s, color, (0, 0, w, 70))
        dientes = [(0, 70)]
        for i in range(24):
            x0, x1 = i * w // 24, (i + 1) * w // 24
            dientes.extend([((x0 + x1) // 2, 79), (x1, 70)])
        dientes.extend([(w, 70), (w, 66), (0, 66)])
        M.poligono(s, dientes, color)
        pygame.draw.lines(s, M.TINTA, False, dientes[:-2], 3)
        # Logo del caño: dos piernas abiertas y un balón pasando entre medias con líneas de velocidad
        pygame.draw.circle(s, M.PAPEL, (56, 36), 25)
        pygame.draw.circle(s, M.TINTA, (56, 36), 25, 3)
        pygame.draw.line(s, M.TINTA, (44, 17), (38, 54), 5)
        pygame.draw.line(s, M.TINTA, (68, 17), (74, 54), 5)
        pygame.draw.circle(s, M.PAPEL, (56, 42), 9)
        pygame.draw.circle(s, M.TINTA, (56, 42), 9, 3)
        pygame.draw.circle(s, M.TINTA, (56, 42), 3)
        for dy in (-6, 0, 6):
            pygame.draw.line(s, M.TINTA, (44, 28 + dy // 2), (50, 28 + dy // 2), 2)
        # Título con sombra de historieta
        M.texto(s, m['nombre'].upper(), (104, 40), 68, 'titulo', M.TINTA, 'midleft', 260)
        M.texto(s, m['nombre'].upper(), (100, 36), 68, 'titulo', M.PAPEL, 'midleft', 260)
        # Viñeta con el lema a la derecha
        bocadillo = pygame.Rect(w - 284, 16, 264, 40)
        pygame.draw.rect(s, M.TINTA, bocadillo.inflate(6, 6), border_radius=12)
        pygame.draw.rect(s, M.PAPEL, bocadillo, border_radius=10)
        M.texto(s, lema, bocadillo.center, 16, 'negrita', M.TINTA, 'center', bocadillo.w - 16, 13)
        pygame.draw.line(s, M.TINTA, (22, 105), (w - 22, 105), 2)
        M.texto(s, "EDICIÓN SATÍRICA SEMANAL", (w // 2, 93), 13, 'negrita', (158, 64, 12), 'center')
        return 112
    # mundo: revista internacional con teletipo superior, globo terráqueo y bloque morado
    pygame.draw.rect(s, M.TINTA, (0, 0, w, 20))
    M.texto(s, "EDICIÓN INTERNACIONAL  •  LONDRES  •  MADRID  •  BUENOS AIRES  •  TOKIO", (w // 2, 10), 12, 'negrita', M.PAPEL, 'center', w - 20)
    pygame.draw.rect(s, color, (0, 20, w - 92, 62))
    pygame.draw.rect(s, M.TINTA, (w - 92, 20, 92, 62))
    # Globo terráqueo en blanco sobre el bloque morado
    gx, gy = 48, 51
    pygame.draw.circle(s, M.PAPEL, (gx, gy), 20, 2)
    pygame.draw.ellipse(s, M.PAPEL, (gx - 10, gy - 20, 20, 40), 2)
    pygame.draw.line(s, M.PAPEL, (gx - 20, gy), (gx + 20, gy), 2)
    pygame.draw.arc(s, M.PAPEL, (gx - 18, gy - 14, 36, 16), 3.3, 6.1, 2)
    pygame.draw.arc(s, M.PAPEL, (gx - 18, gy - 2, 36, 16), 0.2, 2.9, 2)
    M.texto(s, "CORRESPONSAL", (84, 53), 56, 'titulo', tinta, 'midleft', w - 190)
    M.texto(s, "90", (w - 46, 54), 56, 'titulo', M.PAPEL, 'center')
    M.texto(s, lema, (24, 96), 16, 'negrita', color, 'midleft', w - 48)
    pygame.draw.line(s, color, (0, 109), (w, 109), 3)
    return 114


def _clave_foto(estado, gente, favorable):
    equipo = estado.get('mi_equipo')
    return ('prensa foto', talla_estadio(estado, equipo), str(getattr(equipo, 'nombre', '')), favorable,
            tuple((p.clave, boca) for p, boca in gente))


def _foto_entera(estado, gente, favorable):
    from alpha_football.ui import fondos, laminas as L
    if favorable:
        cara = {'boca': 'sonrisa', 'mirada': 'risuena'} if favorable > 0 else {'boca': 'dientes', 'mirada': 'tranquila', 'ojos': 'caidos'}
        p, boca = gente[0]
        gente = [(replace(p, rasgos={**p.rasgos, **cara}, clave=p.clave + tuple(cara.values())), 1 if favorable < 0 else 0), *gente[1:]]
    equipo = estado.get('mi_equipo')
    club, talla = str(getattr(equipo, 'nombre', '')), talla_estadio(estado, equipo)
    with fondos.estadio(talla):
        return L.encuadrar(lambda c: L.sala_de_prensa(c, gente, club), L.ANCHO, L.ALTO)


def alistar(estado, gente, favorable, turno=0):
    """Adelanta la foto; el titular decidirá después el recorte que cabe en la portada."""
    clave = _clave_foto(estado, gente, favorable)
    with M._CANDADO:
        if clave in M._CAPAS:
            return True
    V.encargar(clave, lambda: M.capa(clave, lambda: _foto_entera(estado, gente, favorable)), turno)
    return False


def _foto(estado: dict, gente: list, favorable: int, tam: tuple) -> pygame.Surface:
    """La foto de la rueda. Si el medio te tiene ganas, elige la peor: movida, oscura y con los ojos a medio cerrar."""
    clave = _clave_foto(estado, gente, favorable)
    entera = M.capa(clave, lambda: _foto_entera(estado, gente, favorable))
    w, h = (tam[0] + 60, tam[1] + 60) if favorable < 0 else tam
    k = max(w / entera.get_width(), h / entera.get_height())
    vw, vh = round(w / k), round(h / k)
    # El mismo foco de sala_de_prensa y el mismo encuadre que usa laminas.encuadrar.
    x = min(max(0, 480 - vw // 2), entera.get_width() - vw)
    y = min(max(0, round(280 - vh * .46)), entera.get_height() - vh)
    s = pygame.transform.smoothscale(entera.subsurface((x, y, vw, vh)), (w, h))
    if favorable < 0:
        s = pygame.transform.rotozoom(s, 5, 1.08)
        foto = pygame.Surface(tam)
        foto.blit(s, s.get_rect(center=(tam[0] // 2, tam[1] // 2)))
        foto.fill((196, 184, 184), special_flags=pygame.BLEND_RGB_MULT)
        return foto
    if favorable > 0:
        s = s.copy()
        s.fill((255, 240, 205), special_flags=pygame.BLEND_RGB_MULT)
    return s


def _sello(s, favorable: int, c: tuple) -> None:
    """Lo que hizo el medio con tus palabras: un sello rojo torcido o una medalla."""
    x, y = c
    if favorable > 0:
        for d in (-1, 1):
            M.poligono(s, [(x + d * 8, y + 30), (x + d * 44, y + 40), (x + d * 40, y + 92), (x + d * 24, y + 78), (x + d * 6, y + 88)], M.ROJO)
        puntas = [(x + math.cos(i * math.pi / 16) * (58 if i % 2 else 50), y + math.sin(i * math.pi / 16) * (58 if i % 2 else 50)) for i in range(32)]
        M.poligono(s, puntas, (232, 178, 34))
        pygame.draw.polygon(s, M.TINTA, puntas, 3)
        pygame.draw.circle(s, M.PAPEL, c, 40)
        pygame.draw.circle(s, M.TINTA, c, 40, 2)
        M.texto(s, "BIEN", (x, y - 10), 26, 'titulo', ancla='center')
        M.texto(s, "DICHO", (x, y + 12), 26, 'titulo', ancla='center')
        return
    t = pygame.Surface((262, 58), pygame.SRCALPHA)
    pygame.draw.rect(t, M.PAPEL, t.get_rect())
    pygame.draw.rect(t, M.ROJO, t.get_rect(), 5)
    M.texto(t, "FUERA DE CONTEXTO", (131, 31), 38, 'titulo', M.ROJO, 'center', 240)
    t = pygame.transform.rotozoom(t, 9, 1)
    s.blit(t, t.get_rect(center=c))


def _pagina(estado: dict, ov: dict, gente: list) -> pygame.Surface:
    cierre = ov['cierre']
    medio_raw = cierre.get('medio')
    medio = medio_raw if medio_raw in PG.DIARIOS else 'serio'
    favorable = int(cierre.get('favorable') or 0)
    periodista = str(cierre.get('periodista') or '').strip()
    ficha = identidad.de(estado.get('mi_equipo') or str(ov.get('club') or ''))
    w, h = R_PORTADA.width - 26, R_PORTADA.height - 26
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill(PAPELES[medio])
    y = _cabecera(s, medio, w, (tuple(ficha['principal']), tuple(ficha['secundario'])))
    tam_tit, estilo, mayus = _TITULARES[medio]
    t = str(cierre['titular'])
    t = t.upper() if mayus else t
    ls, px = M.lineas_que_caben(t, w - 48, tam_tit, estilo, 2, 26)
    paso = round(px * (.94 if estilo == 'titulo' else 1.12))
    if favorable < 0:
        pygame.draw.rect(s, M.TINTA, (0, y, w, paso * len(ls) + 18))
    color = M.PAPEL if favorable < 0 else M.TINTA
    for i, ln in enumerate(ls):
        M.texto(s, ln, (w // 2, y + 10 + paso // 2 + i * paso), px, estilo, color, 'center')
    y += paso * len(ls) + 24
    firma_h = 20 if periodista else 0
    foto = pygame.Rect(24, y, w - 48, max(110, h - y - 128 - firma_h))
    s.blit(_foto(estado, gente, favorable, foto.size), foto)
    pygame.draw.rect(s, M.TINTA, foto, 4)
    if favorable < 0:                                      # el rotulador del editor
        pygame.draw.ellipse(s, M.ROJO, pygame.Rect(0, 0, 210, 210).move(foto.centerx - 105, foto.y - 4).clip(foto.inflate(-8, -8)), 6)
        _sello(s, -1, (foto.right - 138, foto.bottom - 40))
    elif favorable > 0:
        _sello(s, 1, (foto.right - 72, foto.y + 66))
    y_cuerpo = foto.bottom + 14
    if periodista:
        M.texto(s, f"Por {periodista}", (24, foto.bottom + 13), 15, 'negrita', M.GRIS, 'midleft', w - 48, 13)
        pygame.draw.line(s, M.PISTA, (24, foto.bottom + 24), (w - 24, foto.bottom + 24), 1)
        y_cuerpo = foto.bottom + 30
    cuerpo, col = str(cierre.get('cuerpo') or ''), (w - 48 - 22) // 2
    alto_cuerpo = max(60, h - y_cuerpo - 14)
    for px in range(20, 13, -1):                           # dos columnas, con la letra más grande que quepa
        cabe = max(1, alto_cuerpo // round(px * 1.2))
        ls = M.lineas(cuerpo, col, px, 'texto')
        if len(ls) <= cabe * 2:
            break
    ls = M.lineas(cuerpo, col, px, 'texto', cabe * 2)
    mitad = max(1, math.ceil(len(ls) / 2))
    for i, ln in enumerate(ls):
        M.texto(s, ln, (24 + (i // mitad) * (col + 22), y_cuerpo + (i % mitad) * round(px * 1.2)), px, 'texto')
    pygame.draw.line(s, M.PISTA, (24 + col + 11, y_cuerpo), (24 + col + 11, h - 16), 2)
    pygame.draw.rect(s, M.TINTA, s.get_rect(), 4)
    return s


def dibujar(screen, estado: dict, ov: dict, gente: list, mouse_pos, t: float) -> None:
    """El cierre: la portada cae sobre la mesa y al lado queda el balance de la rueda."""
    cierre = ov['cierre']
    medio_raw = cierre.get('medio')
    medio = medio_raw if medio_raw in PG.DIARIOS else 'serio'
    favorable = int(cierre.get('favorable') or 0)
    equipo = estado.get('mi_equipo')
    club, talla, cuales = str(getattr(equipo, 'nombre', '')), talla_estadio(estado, equipo), PS.marcas(estado)

    def fondo():
        s = pygame.Surface(screen.get_size())
        sala = PS.fondo(talla, club, cuales, equipo)
        chica = pygame.transform.smoothscale(sala.subsurface((0, 0, 700, 394)), (80, 45))      # la sala ya vacía, desenfocada
        s.blit(pygame.transform.smoothscale(chica, s.get_size()), (0, 0))
        s.fill((104, 104, 112), special_flags=pygame.BLEND_RGB_MULT)
        return s
    screen.blit(M.capa(('prensa cierre', talla, club, tuple(cuales)), fondo), (0, 0))
    M.cabecera(screen, "La portada de mañana", mouse_pos, {-1: "Tus palabras salieron torcidas", 0: "Contaron lo que dijiste", 1: "Hoy te trataron bien"}[favorable], r_volver=None)
    clave = ('prensa portada', ov.get('clave'), ov.get('fase'), cierre['titular'], favorable, medio,
             str(cierre.get('periodista') or ''), str(cierre.get('cuerpo') or ''), talla, tuple(p.clave for p, _b in gente))

    def pagina():
        s = _pagina(estado, ov, gente)
        sombra = pygame.Surface((s.get_width() + 14, s.get_height() + 14), pygame.SRCALPHA)
        pygame.draw.rect(sombra, (0, 0, 0, 120), (12, 12, *s.get_size()))
        sombra.blit(s, (0, 0))
        return pygame.transform.rotozoom(sombra, {-1: -2.2, 0: 0, 1: 0}[favorable], {-1: .96, 0: 1, 1: 1}[favorable])
    img, u = M.capa(clave, pagina), 1 - (1 - min(1.0, t / 300)) ** 3
    c = (R_PORTADA.centerx + 4, R_PORTADA.centery + round((1 - u) * 60))
    screen.blit(img, img.get_rect(center=c))
    r = pygame.Rect(R_BALANCE.x, 66, R_BALANCE.width, 48)
    M.tira(screen, r, M.PAPEL, 14)
    M.texto(screen, "Lo que dejó la rueda", (r.x + 26, r.centery + 2), 32, 'titulo', ancla='midleft')
    balance(screen, estado, ov, cierre.get('reacciones') or {}, R_BALANCE, t, True)
    extra = float((cierre.get('reacciones') or {}).get('extra_titular') or 0)
    if extra:
        _flecha(screen, 776, R_CERRAR.centery, extra, M.PAPEL)
        M.parrafo(screen, "El titular te suma simpatía" if extra > 0 else "El titular te cuesta simpatía", (794, R_CERRAR.y + 8, 170, 52), 19, 'negrita', M.PAPEL)
    M.boton(screen, R_CERRAR, "Seguir", R_CERRAR.collidepoint(mouse_pos), principal=True, px=26)
