# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — PIEZAS DE TORNEO
Lo que comparten Otras ligas, la Copa y las pestañas Liga y Copa de Inicio: la tabla con escudos, zonas, forma
y flechas; los marcadores; el cuadro de llaves de dos lados; el cartel de una final y los clubes en carrera.
Solo dibuja y lee: las reglas viven en competiciones.py, intercontinental.py y las ligas.

Lo pesado va en `lienzo(clave, tamaño, dibujar)`: la clave lleva todo lo que cambia el dibujo.
"""
from __future__ import annotations

import logging
import random
from typing import Optional

import pygame

from alpha_football import competiciones as CP
from alpha_football.ui import manga as M, personajes, trofeos

logger = logging.getLogger(__name__)

MINIMO = 14                          # ninguna letra por debajo
MEDIO = (150, 150, 150)              # la zona del medio (repechaje)


# ════════════════════════════════════════════════════════════ dibujar una vez
_LIENZOS: dict = {}


def lienzo(screen, clave: tuple, rect, dibujar) -> None:
    """Dibuja `dibujar(superficie, rect local)` una sola vez por `clave` y lo pega en `rect`."""
    r = pygame.Rect(rect)
    clave = (clave, r.size, tuple(M.LECTURA.values()))
    s = _LIENZOS.get(clave)
    if s is None:
        s = pygame.Surface(r.size)
        s.fill(M.PAPEL)
        dibujar(s, s.get_rect())
        while len(_LIENZOS) >= 8:
            _LIENZOS.pop(next(iter(_LIENZOS)))
        _LIENZOS[clave] = s
    screen.blit(s, r.topleft)


def t(screen, texto, pos, px: int = 17, estilo: str = 'texto', color=M.TINTA, ancla: str = 'topleft', ancho=None):
    return M.texto(screen, texto, pos, px, estilo, color, ancla, ancho, MINIMO)


def nombre_en_lineas(screen, nombre: str, x: int, yc: int, ancho: int, px: int, color=M.TINTA, estilo: str = 'negrita',
                     maximo: int = 2, ancla: str = 'midleft') -> None:
    """Un nombre de club en una o dos líneas, centrado en `yc`; la palabra que no cabe se recorta."""
    ls, p = M.lineas_que_caben(nombre, ancho, px, estilo, maximo, MINIMO)
    paso = round(p * 1.02)
    y = yc - paso * (len(ls) - 1) / 2
    for ln in ls:
        t(screen, ln, (x, y), p, estilo, color, ancla, ancho)
        y += paso


# ════════════════════════════════════════════════════════════ clubes

def club(estado: Optional[dict], nombre: str):
    """El Equipo de ese nombre (o el nombre, que también sirve para su escudo)."""
    if not estado or not nombre:
        return nombre
    try:
        return CP.equipo_por_nombre(estado, nombre) or nombre
    except Exception as e:
        logger.error(f"torneo: no se encontró {nombre}: {e}")
        return nombre


def escudo(screen, equipo, centro, alto: int, apagado: bool = False) -> None:
    if not apagado:
        M.insignia(screen, equipo, centro, alto)
        return
    s = pygame.Surface((alto * 2, alto * 2), pygame.SRCALPHA)
    M.insignia(s, equipo, (alto, alto), alto)
    s.set_alpha(80)
    screen.blit(s, s.get_rect(center=(int(centro[0]), int(centro[1]))))


def busto(screen, estado: dict, jugador, equipo, alto: int, midbottom: tuple, espejo: bool = False, equipos=None) -> bool:
    """La figura de `jugador` apoyada en `midbottom`. False si no se pudo dibujar."""
    if jugador is None or isinstance(equipo, str):
        return False
    try:
        s = personajes.busto(jugador, equipo.nombre, alto, personajes.salto(estado, jugador, equipos or [equipo]))
        if espejo:
            s = pygame.transform.flip(s, True, False)
        screen.blit(s, s.get_rect(midbottom=midbottom))
        return True
    except Exception as e:
        logger.error(f"torneo: sin figura de {getattr(jugador, 'nombre', '?')}: {e}")
        return False


def buscar_jugador(equipo, nombre: str):
    return next((j for j in getattr(equipo, 'jugadores', None) or [] if j.nombre_completo == nombre), None)


# ════════════════════════════════════════════════════════════ tabla
# Zonas: 'campeon', 'alta' (pasa directo, copa o ascenso), 'media' (repechaje), 'baja' (desciende), 'fuera' o ''.

def _tono_zona(zona: str) -> tuple:
    """(fondo, letra) del recuadro del puesto."""
    return {'campeon': (M.TINTA, M.PAPEL), 'alta': (M.TINTA, M.PAPEL), 'media': (MEDIO, M.TINTA),
            'baja': (M.ROJO, M.PAPEL)}.get(zona, (None, M.GRIS))


def puesto(screen, r, n: int, zona: str, mio: bool = False) -> None:
    """El número grande con la marca de su zona (la forma cambia, no solo el tono)."""
    r = pygame.Rect(r)
    fondo, letra = _tono_zona(zona)
    if mio and zona in ('campeon', 'alta'):
        fondo, letra = M.PAPEL, M.TINTA
    elif mio and fondo is None:
        letra = M.PAPEL
    if zona == 'baja' and r.height >= 28:                                # muesca hacia abajo
        k = r.height // 5
        M.poligono(screen, [r.topleft, (r.right - 1, r.y), (r.right - 1, r.bottom - 1 - k), (r.centerx, r.bottom - 1),
                            (r.x, r.bottom - 1 - k)], fondo)
    elif fondo is not None:
        pygame.draw.rect(screen, fondo, r)
    px = min(30, r.height)
    t(screen, n, (r.centerx, r.centery + 1), max(16, px), 'titulo', letra, 'center')
    if zona == 'campeon' and r.height >= 26:
        M.signo(screen, '★', pygame.Rect(r.right, r.y - 5, 12, 12), M.ROJO)


def flecha(screen, centro, cambio: int, color) -> None:
    """Subió (▲), bajó (▼, roja) o sigue igual (raya)."""
    x, y = centro
    if cambio > 0:
        M.poligono(screen, [(x - 5, y + 4), (x + 5, y + 4), (x, y - 5)], color)
    elif cambio < 0:
        M.poligono(screen, [(x - 5, y - 4), (x + 5, y - 4), (x, y + 5)], M.ROJO if color != M.PAPEL else M.ROJO_CLARO)
    else:
        pygame.draw.line(screen, M.GRIS if color != M.PAPEL else M.GRIS_CLARO, (x - 4, y), (x + 3, y), 2)


def forma(screen, x: int, yc: int, letras: str, oscuro: bool = False, lado: int = 17, paso: int = 19) -> None:
    """Los últimos cinco: G en bloque, E en gris y P hueca con la letra roja. El más nuevo, a la derecha."""
    for i, letra in enumerate(letras[-5:].rjust(5)):
        r = pygame.Rect(x + i * paso, yc - lado // 2, lado, lado)
        if letra == ' ':
            pygame.draw.rect(screen, M.GRIS if oscuro else M.PISTA, (r.centerx - 2, r.centery - 1, 4, 3))
            continue
        if oscuro:
            fondo, color, borde = {'G': (M.PAPEL, M.TINTA, M.PAPEL), 'P': (M.TINTA, M.ROJO_CLARO, M.ROJO_CLARO)}.get(
                letra, (M.GRIS, M.PAPEL, M.GRIS))
        else:
            fondo, color, borde = {'G': (M.TINTA, M.PAPEL, M.TINTA), 'P': (M.PAPEL, M.ROJO, M.ROJO)}.get(
                letra, (M.PISTA, M.TINTA, M.PISTA))
        pygame.draw.rect(screen, fondo, r)
        pygame.draw.rect(screen, borde, r, 1)
        t(screen, letra, (r.centerx, r.centery), 14, 'negrita', color, 'center')


def _con_signo(n: int) -> str:
    return f"+{n}" if n > 0 else str(n)


# columna: (clave, título, ancho)
COLS_GRANDE = [('pj', "PJ", 32), ('g', "G", 28), ('e', "E", 28), ('p', "P", 28), ('goles', "GF:GC", 58), ('dif', "DG", 42),
               ('forma', "Últimos 5", 102), ('pts', "PTS", 50)]
COLS_INICIO = [('pj', "PJ", 28), ('g', "G", 26), ('e', "E", 26), ('p', "P", 26), ('goles', "GF:GC", 54), ('dif', "DG", 38),
               ('forma', "Forma", 92), ('pts', "PTS", 44)]
COLS_COPA = [('pj', "PJ", 28), ('goles', "GF:GC", 54), ('dif', "DG", 40), ('forma', "Forma", 92), ('pts', "PTS", 44)]


def tabla(screen, rect, filas: list, columnas: list = COLS_GRANDE, alto_fila: int = 40, cabecera: int = 24,
          con_flecha: bool = True, cortes: tuple = (), px: int = 19) -> int:
    """La tabla de torneo. Cada fila: {'n', 'nombre', 'equipo', 'zona', 'mio', 'cambio', 'forma', 'pj', 'g', 'e',
    'p', 'gf', 'gc', 'dif', 'pts', 'sub'}. Tras los puestos de `cortes` va la línea gruesa. Devuelve la y final."""
    r = pygame.Rect(rect)
    lado = min(alto_fila - 4, 32)
    x_puesto = r.x + 4
    x_flecha = x_puesto + lado + 11
    x_escudo = (x_flecha + 12 if con_flecha else x_puesto + lado + 6) + lado // 2
    x_nombre = x_escudo + lado // 2 + 9
    x_cols = r.right - 6 - sum(c[2] for c in columnas)
    if cabecera:
        pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, cabecera))
        t(screen, "Club", (x_nombre, r.y + cabecera // 2), 15, 'negrita', M.PAPEL, 'midleft')
        x = x_cols
        for _c, titulo, w in columnas:
            t(screen, titulo, (x + w // 2, r.y + cabecera // 2), 15, 'negrita', M.PAPEL, 'center', w)
            x += w
    y = r.y + cabecera
    for i, f in enumerate(filas):
        fila = pygame.Rect(r.x, y, r.width, alto_fila)
        mio = bool(f.get('mio'))
        zona = f.get('zona', '')
        fondo = M.TINTA if mio else (244, 244, 244) if i % 2 else M.PAPEL
        pygame.draw.rect(screen, fondo, fila)
        color, tenue = (M.PAPEL, M.GRIS_CLARO) if mio else (M.GRIS if zona == 'fuera' else M.TINTA, M.GRIS)
        yc = fila.centery
        puesto(screen, (x_puesto, yc - lado // 2, lado, lado), f['n'], zona, mio)
        if con_flecha:
            flecha(screen, (x_flecha, yc), int(f.get('cambio', 0) or 0), color)
        escudo(screen, f.get('equipo') or f['nombre'], (x_escudo, yc), lado)
        ancho = x_cols - x_nombre - 6
        sub = f.get('sub')
        if sub and alto_fila >= 36:
            t(screen, f['nombre'], (x_nombre, yc - 8), px, 'negrita', color, 'midleft', ancho)
            t(screen, sub, (x_nombre, yc + 10), 14, 'texto', tenue, 'midleft', ancho)
        elif alto_fila >= 40:
            nombre_en_lineas(screen, f['nombre'], x_nombre, yc, ancho, px, color)
        else:
            t(screen, f['nombre'], (x_nombre, yc), px, 'negrita', color, 'midleft', ancho)
        x = x_cols
        for clave, _t, w in columnas:
            if clave == 'forma':
                k = min(17, alto_fila - 6)
                paso = k + 2
                forma(screen, x + (w - 5 * paso) // 2 + 1, yc, f.get('forma', ''), mio, k, paso)
            elif clave == 'pts':
                t(screen, f['pts'], (x + w // 2, yc + 1), min(30, alto_fila - 1), 'titulo', color, 'center')
            else:
                v = f"{f['gf']}:{f['gc']}" if clave == 'goles' else _con_signo(f['dif']) if clave == 'dif' else f[clave]
                t(screen, v, (x + w // 2, yc), min(17, px), 'negrita' if clave == 'dif' else 'texto',
                  color if clave == 'dif' else tenue, 'center', w - 2)
            x += w
        y += alto_fila
        if f['n'] in cortes:
            pygame.draw.line(screen, M.TINTA, (r.x, y - 1), (r.right - 1, y - 1), 3)
        else:
            pygame.draw.line(screen, M.PISTA, (r.x, y - 1), (r.right - 1, y - 1))
    return y


def leyenda(screen, x: int, yc: int, partes: list, ancho: int, px: int = 15) -> None:
    """[(zona, texto)] con la marca de cada zona, de izquierda a derecha."""
    f = M.fuente(px)
    while px > MINIMO and sum(30 + f.size(b)[0] + 16 for _a, b in partes) > ancho:
        px -= 1
        f = M.fuente(px)
    fin = x + ancho
    for zona, texto in partes:
        r = pygame.Rect(x, yc - 8, 16, 16)
        fondo, _l = _tono_zona(zona)
        if zona == 'campeon':
            pygame.draw.rect(screen, M.TINTA, r)
            M.signo(screen, '★', r.inflate(-4, -4), M.PAPEL)
        elif zona == 'baja':
            M.poligono(screen, [r.topleft, (r.right - 1, r.y), (r.right - 1, r.bottom - 5), (r.centerx, r.bottom - 1),
                                (r.x, r.bottom - 5)], fondo)
        elif fondo is not None:
            pygame.draw.rect(screen, fondo, r)
        else:
            pygame.draw.rect(screen, M.APAGADO, r, 1)
        d = t(screen, texto, (r.right + 6, yc), px, 'texto', M.TINTA, 'midleft', max(20, fin - r.right - 6))
        x = d.right + 16


# ════════════════════════════════════════════════════════════ filas de una liga

def _clave(eq):
    return (getattr(eq, 'puntos', 0), getattr(eq, 'gf', 0) - getattr(eq, 'gc', 0), getattr(eq, 'gf', 0))


def _resultado(p, eid) -> tuple:
    """(goles a favor, en contra) de ese club en ese partido."""
    gl, gv = int(p.goles_local or 0), int(p.goles_visitante or 0)
    return (gl, gv) if p.local_id == eid else (gv, gl)


def ultima_jornada(liga) -> int:
    return max((p.jornada for p in getattr(liga, 'calendario', []) or [] if p.jugado), default=0)


def liga_cerrada(liga) -> bool:
    cal = getattr(liga, 'calendario', []) or []
    return bool(cal) and all(p.jugado for p in cal)


def cupos(liga) -> int:
    from alpha_football.ui.copa_screen import cupos_copa
    return cupos_copa(getattr(liga, 'tipo', ''))


def zonas_liga(liga) -> dict:
    """{'arriba': cuántos van a copa o suben, 'abajo': cuántos bajan, 'leyenda': [(zona, texto)]}."""
    from alpha_football.paises import copa_de_liga, nombre_copa, tiene_2a
    tipo, segunda = getattr(liga, 'tipo', ''), (getattr(liga, 'division', 1) or 1) == 2
    if segunda:
        return {'arriba': 2, 'abajo': 0, 'leyenda': [('campeon', "Campeón y sube"), ('alta', "También sube")]}
    n, baja = cupos(liga), tiene_2a(tipo)
    partes = [('campeon', "Campeón")]
    if n:
        partes.append(('alta', f"Los {n} primeros, a la {nombre_copa(copa_de_liga(tipo))}"))
    if baja:
        partes.append(('baja', "Bajan los 2 últimos"))
    if not n and not baja:
        partes.append(('', "Ni copa ni descenso: pura vitrina"))
    return {'arriba': n, 'abajo': 2 if baja else 0, 'leyenda': partes}


def filas_liga(estado: dict, liga, con_dt: bool = False) -> list:
    """Las filas de `tabla` para una liga: puestos, cambio respecto a la jornada anterior y forma."""
    equipos = sorted(liga.equipos, key=_clave, reverse=True)
    mi = estado.get('mi_equipo')
    j = ultima_jornada(liga)
    antes, letras = {}, {}
    por_club: dict = {}
    for p in getattr(liga, 'calendario', []) or []:
        if p.jugado:
            for eid in (p.local_id, p.visitante_id):
                por_club.setdefault(eid, []).append(p)
    for eq in equipos:
        ps = sorted(por_club.get(eq.id, []), key=lambda p: p.jornada)
        marcas = [_resultado(p, eq.id) for p in ps]
        letras[eq.id] = ''.join('G' if a > b else 'P' if a < b else 'E' for a, b in marcas[-5:])
        pts, dif, gf = eq.puntos, eq.gf - eq.gc, eq.gf              # la tabla de antes: quitando la última jornada
        for p, (a, b) in zip(ps, marcas):
            if p.jornada == j:
                pts, dif, gf = pts - (3 if a > b else a == b), dif - a + b, gf - a
        antes[eq.id] = (pts, dif, gf)
    previos = {eq.id: i for i, eq in enumerate(sorted(liga.equipos, key=lambda q: antes[q.id], reverse=True), 1)}
    z, n = zonas_liga(liga), len(equipos)
    filas = []
    for i, eq in enumerate(equipos, 1):
        mio = mi is not None and eq.id == mi.id
        fila = {'n': i, 'nombre': eq.nombre, 'equipo': eq, 'mio': mio, 'forma': letras[eq.id],
                'cambio': previos[eq.id] - i if j > 1 else 0, 'pj': eq.pj, 'g': eq.pg, 'e': eq.pe, 'p': eq.pp,
                'gf': eq.gf, 'gc': eq.gc, 'dif': eq.gf - eq.gc, 'pts': eq.puntos,
                'zona': 'campeon' if i == 1 else 'alta' if i <= z['arriba'] else 'baja' if i > n - z['abajo'] else ''}
        if con_dt:
            fila['sub'] = f"DT: {_dt(estado, eq, mio)}"
        filas.append(fila)
    return filas


def _dt(estado: dict, eq, mio: bool) -> str:
    if mio:
        return "tú"
    try:
        from alpha_football.entrenadores import dt_de
        return (dt_de(estado, eq) or {}).get('nombre') or "—"
    except Exception as e:
        logger.error(f"torneo: sin DT de {eq.nombre}: {e}")
        return "—"


def version_liga(estado: dict, liga) -> tuple:
    """Lo que cambia el dibujo de una liga."""
    return (getattr(liga, 'tipo', ''), getattr(liga, 'division', 1), getattr(estado.get('mi_equipo'), 'id', None),
            tuple((e.nombre, e.puntos, e.gf, e.gc, e.pj) for e in liga.equipos), ultima_jornada(liga))


def goleadores(liga, cuantos: int = 3) -> list:
    """[(jugador, equipo, goles)] de la liga."""
    todos = [(j, eq, int(getattr(j, 'goles_liga', 0) or 0)) for eq in liga.equipos for j in eq.jugadores]
    return sorted((x for x in todos if x[2] > 0), key=lambda x: (-x[2], x[0].partidos_jugados, x[0].apellido))[:cuantos]


# ════════════════════════════════════════════════════════════ copas

def tabla_liga_copa(c: dict) -> list:
    return CP.tabla([x['nombre'] for x in c.get('clubes', [])], [p for p in c.get('partidos', []) if p.get('fase') == 'Fase de liga'])


def filas_copa(estado: Optional[dict], c: dict, posiciones: list, user: str, zona, hasta_grupo=None) -> list:
    """Las filas de `tabla` para la fase de liga o un grupo. `zona(puesto)` dice la zona."""
    nombres = {f['nombre'] for f in posiciones}
    ps = sorted((p for p in c.get('partidos', []) if p.get('jugado') and p.get('fase') in ('Fase de liga', 'Fase de grupos')
                 and (p['local'] in nombres or p['visitante'] in nombres)), key=lambda p: p['fecha'])
    letras: dict = {}
    for p in ps:
        a, b = int(p.get('gl', 0) or 0), int(p.get('gv', 0) or 0)
        for n, gf, gc in ((p['local'], a, b), (p['visitante'], b, a)):
            letras[n] = letras.get(n, '') + ('G' if gf > gc else 'P' if gf < gc else 'E')
    ultima = max((p['fecha'] for p in ps), default=0)
    cambio = {}
    if ultima > 0:
        previa = CP.tabla([f['nombre'] for f in sorted(posiciones, key=lambda f: f['nombre'])], [p for p in ps if p['fecha'] < ultima])
        cambio = {f['nombre']: i for i, f in enumerate(previa, 1)}
    return [dict(f, n=i, equipo=club(estado, f['nombre']), mio=bool(user) and f['nombre'] == user, zona=zona(i),
                 forma=letras.get(f['nombre'], '')[-5:], cambio=cambio.get(f['nombre'], i) - i)
            for i, f in enumerate(posiciones, 1)]


def zona_champions(n: int) -> str:
    return 'alta' if n <= 8 else 'media' if n <= 24 else 'fuera'


def zona_grupo(n: int) -> str:
    return 'alta' if n <= 2 else 'fuera'


def version_copa(c: Optional[dict]) -> tuple:
    """Lo que cambia el dibujo de una copa."""
    if not c:
        return ()
    return (c.get('tipo'), c.get('anio'), c.get('temporada'), len(c.get('partidos', [])),
            sum(1 for p in c.get('partidos', []) if p.get('jugado')), tuple(ll.get('ganador') for ll in c.get('llaves', [])),
            c.get('campeon'), tuple(x.get('nombre') for x in c.get('clubes', [])))


def banda_vertical(screen, rect, texto: str, zona: str) -> None:
    """La banda de una zona, con su nombre de abajo arriba."""
    r = pygame.Rect(rect)
    fondo, letra = _tono_zona(zona)

    def crear():
        s = pygame.Surface((r.height, r.width))
        s.fill(fondo or M.PAPEL)
        if fondo is None:
            M.trama(s, s.get_rect(), None, 7, 1.2, (150, 150, 150))
        else:
            letra_ = letra
            t(s, texto, (r.height // 2, r.width // 2), 17, 'negrita', letra_, 'center', r.height - 8)
        if fondo is None:
            w = M.fuente(17, 'negrita').size(texto)[0] + 16
            pygame.draw.rect(s, M.PAPEL, ((r.height - w) // 2, 2, w, r.width - 4))
            t(s, texto, (r.height // 2, r.width // 2), 17, 'negrita', M.TINTA, 'center', r.height - 8)
        return pygame.transform.rotate(s, 90)
    screen.blit(M.capa(('banda', r.size, texto, zona), crear), r.topleft)
    pygame.draw.rect(screen, M.TINTA, r, 1)


# ════════════════════════════════════════════════════════════ ambiente

def fondo_torneo(screen, rect, cual: str) -> None:
    """La banda negra de cada competición con su dibujo: estrellas, diagonales, meridianos o rayas."""
    r = pygame.Rect(rect)

    def crear():
        s = pygame.Surface(r.size)
        s.fill(M.TINTA)
        w, h = r.size
        tono = (58, 58, 58)
        if cual == 'champions':
            az = random.Random(8)
            for i in range(w // 26):
                lado = az.choice((7, 9, 12, 20))
                M.signo(s, '★', pygame.Rect(az.randrange(w), az.randrange(-4, h - 6), lado, lado), tono)
        elif cual == 'libertadores':
            for x in range(-h, w, 46):
                M.poligono(s, [(x + h, 0), (x + h + 12, 0), (x + 12, h), (x, h)], (40, 40, 40))
        elif cual == 'intercontinental':
            for k in range(1, 9):
                pygame.draw.ellipse(s, tono, (w // 2 - k * w // 14, -h * 2, k * w // 7, h * 5), 2)
            for y in (h // 4, h // 2, h * 3 // 4):
                pygame.draw.line(s, tono, (0, y), (w, y), 1)
        else:
            for x in range(-h, w, 26):
                pygame.draw.line(s, (44, 44, 44), (x + h, 0), (x, h), 5)
        return s
    screen.blit(M.capa(('fondo_torneo', cual, r.size), crear), r.topleft)


def halo_texto(screen, texto, pos, px, estilo, ancla, ancho) -> pygame.Rect:
    """Texto en papel con un bloque de tinta detrás, para leerse sobre el dibujo de la banda."""
    x, p = M.caber(str(texto), int(ancho), px, estilo, MINIMO)
    f = M.fuente(p, estilo)
    r = pygame.Rect(0, 0, f.size(x)[0] + 10, round(p * 1.05))
    setattr(r, ancla, (int(pos[0]) - (5 if 'left' in ancla else 0), int(pos[1])))
    pygame.draw.rect(screen, M.TINTA, r)
    return t(screen, x, (r.x + 5, r.centery), p, estilo, M.PAPEL, 'midleft')


# ════════════════════════════════════════════════════════════ marcadores

def caja_goles(screen, centro, texto: str, px: int = 26, jugado: bool = True, oscuro: bool = False) -> pygame.Rect:
    """El marcador: bloque de tinta con los goles, o «VS» hueco si falta jugar."""
    w = max(round(px * 2.3), M.fuente(px, 'titulo').size(texto)[0] + round(px * .7))
    r = pygame.Rect(0, 0, w, round(px * 1.15))
    r.center = (int(centro[0]), int(centro[1]))
    fondo, color = (M.TINTA, M.PAPEL) if jugado != oscuro else (M.PAPEL, M.TINTA)
    pygame.draw.rect(screen, fondo, r)
    pygame.draw.rect(screen, M.PAPEL if oscuro else M.TINTA, r, 2)
    t(screen, texto, (r.centerx, r.centery + max(1, px // 16)), px, 'titulo', color, 'center')
    return r


def marcador(screen, rect, local, visitante, goles: Optional[tuple], pen: Optional[tuple] = None, mio: bool = False,
             letra: str = '', nota: str = '', i: int = 0) -> None:
    """Un partido en una fila: escudo y nombre a cada lado y los goles en el centro. `local` y `visitante`: (nombre, equipo)."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, M.TINTA if mio else (244, 244, 244) if i % 2 else M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 2 if r.height > 44 or mio else 1)
    if mio:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 6, r.height))
    alto = min(112, r.height - 24) if r.height >= 100 else min(64, r.height - 8)
    px = 30 if r.height >= 150 else 26 if r.height >= 80 else 19 if r.height >= 44 else 17 if r.height >= 36 else 15
    base = M.PAPEL if mio else M.TINTA
    abajo = nota or (f"pen. {pen[0]}-{pen[1]}" if pen else '')
    cy = r.centery - (9 if abajo and r.height >= 60 else 0)
    caja = caja_goles(screen, (r.centerx, cy), f"{goles[0]} - {goles[1]}" if goles else "VS",
                      60 if r.height >= 150 else 40 if r.height >= 80 else 27 if r.height >= 44 else 22, goles is not None, mio)
    if abajo:
        if r.height >= 60:
            t(screen, abajo, (r.centerx, caja.bottom + 11), 15, 'negrita', base, 'center', r.width // 2)
        else:
            t(screen, abajo, (caja.right + 5, r.bottom - 3), 14, 'negrita', base, 'bottomleft')
    margen = 12 + (18 if letra else 0)
    if letra:
        t(screen, letra, (r.x + 17, r.centery + 1), 22, 'titulo', base, 'center')
    total = None
    if goles:
        total = goles[0] - goles[1] or (pen[0] - pen[1] if pen else 0)
    for k, (nombre, equipo) in enumerate((local, visitante)):
        gana = total is not None and (total > 0) == (k == 0) and total != 0
        pierde = total is not None and total != 0 and not gana
        color = base if not pierde else (M.GRIS_CLARO if mio else M.GRIS)
        x = r.x + margen + alto // 2 if k == 0 else r.right - 12 - alto // 2
        escudo(screen, equipo, (x, r.centery), alto)
        d = 1 if k == 0 else -1
        x_n = x + d * (alto // 2 + 9)
        ancho = (caja.x - 10 - x_n) if k == 0 else (x_n - caja.right - 10)
        estilo = 'negrita' if gana or total is None or mio else 'texto'
        if r.height >= 44:
            nombre_en_lineas(screen, nombre, x_n, r.centery, ancho, px, color, estilo, 2, 'midleft' if k == 0 else 'midright')
        else:
            t(screen, nombre, (x_n, r.centery), px, estilo, color, 'midleft' if k == 0 else 'midright', ancho)
