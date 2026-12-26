# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS PÁGINAS DE MANGA ENTRE TEMPORADAS
Seis páginas que pasan mientras se cierra la temporada: el campeón, tu mejor partido, tu goleador, quién sube y
quién baja, el tamaño del club (proyectado hasta que el cierre lo decide) y la temporada que empieza. `resumen(estado)` toma los datos ANTES del cierre (que reinicia las tablas);
los ascensos llegan después, con `movimientos(...)`. El reloj, las teclas y el hilo los lleva pantalla_carga.py.

Para que no salga siempre igual: la escena, la frase y el lado de cada página dependen de la temporada y del club.
"""
from __future__ import annotations

import logging
import math
import zlib
from typing import Any, Optional

import pygame

from alpha_football import capitan, crecimiento, identidad
from alpha_football.ciudad import talla_estadio
from alpha_football.ui import copas
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import fondos
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui import personajes

logger = logging.getLogger(__name__)

PAGINAS = ('campeon', 'partido', 'goleador', 'movimientos', 'tamano', 'nueva')
MS_ENTRADA, MS_ESCALON = 480, 260            # lo que tarda en entrar cada viñeta y cuánto espera a la anterior
R_PIE = pygame.Rect(20, 684, 1240, 24)


# ════════════════════════════════════════════════════════════ datos
def _tabla(liga) -> list:
    return sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)


def persona_de(estado: dict, club: Any, j: Any = None, vecinos: Optional[list] = None) -> F.Persona:
    """El jugador (o la figura del club) vestido con su camiseta, con la misma cara que en el resto del juego."""
    cap = capitan.de(club)
    j = j or personajes.figura(club)
    if j is not None and not j.dorsal:
        identidad.dorsales(club)
    salto = personajes.salto(estado, j, vecinos or [club]) if j is not None else 0
    return F.persona(j, club, salto, capitan=j is not None and j is cap)


def mejor_partido(liga, mi) -> Optional[dict]:
    """El partido de liga que mejor te salió: por diferencia y luego por goles. None si no jugaste ninguno."""
    por_id, mejor = {e.id: e for e in liga.equipos}, None
    for p in liga.calendario or []:
        if not p.jugado or p.goles_local is None or p.goles_visitante is None or mi.id not in (p.local_id, p.visitante_id):
            continue
        local = p.local_id == mi.id
        gf, gc = (p.goles_local, p.goles_visitante) if local else (p.goles_visitante, p.goles_local)
        rival = por_id.get(p.visitante_id if local else p.local_id)
        if rival is not None and (mejor is None or (gf - gc, gf) > (mejor['gf'] - mejor['gc'], mejor['gf'])):
            mejor = {'gf': int(gf), 'gc': int(gc), 'rival': rival, 'jornada': p.jornada, 'local': local}
    return mejor


def resumen(estado: dict) -> dict:
    """Lo que cuentan las páginas, tomado de la temporada que acaba."""
    liga, mi = estado['liga'], estado['mi_equipo']
    temporada = int(estado.get('temporada', 1) or 1)
    tabla = _tabla(liga)
    campeon = tabla[0]
    d = {'temporada': temporada, 'liga': liga.nombre, 'copa': copas.de_liga(liga), 'n': zlib.crc32(f"{temporada}|{mi.nombre}|{campeon.nombre}".encode()) % 9973,
         'mi': mi.nombre, 'yo': persona_de(estado, mi, None, liga.equipos),
         'campeon': {'nombre': campeon.nombre, 'pts': campeon.puntos, 'dg': campeon.gf - campeon.gc, 'gf': campeon.gf,
                     'soy': campeon.id == mi.id, 'p': persona_de(estado, campeon, capitan.de(campeon), liga.equipos)},
         'puesto': next((i + 1 for i, e in enumerate(tabla) if e.id == mi.id), 0), 'pts': mi.puntos,
         'partido': None, 'goleador': None, 'movimientos': None, 'tamano': tamano_proyectado(estado),
         'tallas': {'mia': talla_estadio(estado, mi), 'campeon': talla_estadio(estado, campeon)}}
    mejor = mejor_partido(liga, mi)
    if mejor:
        rival = mejor.pop('rival')
        d['tallas']['partido'] = talla_estadio(estado, mi if mejor['local'] else rival)
        d['partido'] = dict(mejor, rival=rival.nombre, p=persona_de(estado, rival, None, liga.equipos))
    g = max(mi.jugadores, key=lambda j: (j.goles_liga, j.goles, j.overall), default=None)
    if g is not None:
        d['goleador'] = {'nombre': g.nombre_completo, 'goles': g.goles_liga, 'asist': g.asistencias, 'nota': g.promedio_nota,
                         'pj': g.partidos_jugados, 'p': persona_de(estado, g and mi, g, liga.equipos)}
    return d


def movimientos(promo: Optional[dict]) -> dict:
    """Los que suben y bajan en tu país, listos para la página (nombres; `yo`: 'sube', 'baja' o None)."""
    p = promo or {}
    return {'suben': [x['nombre'] for x in p.get('ascendidos') or []], 'bajan': [x['nombre'] for x in p.get('descendidos') or []],
            'yo': 'sube' if p.get('user_ascendio') else 'baja' if p.get('user_descendio') else None}


def tamano_proyectado(estado: dict) -> dict:
    """Antes del cierre solo se sabe lo que el club lleva: la página lo dice así."""
    i = crecimiento.info(estado)
    return {'proyeccion': True, 'antes': i['total'], 'total': i['va'], 'esc_antes': i['escalon'], 'esc': crecimiento.escalon_de(i['va']),
            'pilares': [(p['clave'], p['nombre'], p['valor'] if p['antes'] is None else p['antes'], p['valor']) for p in i['pilares']]}


def tamano_cerrado(hecho: dict, previo: Optional[dict]) -> dict:
    """Lo que decidió crecimiento.cerrar_temporada, con los pilares de antes que ya tenía la proyección."""
    pilares = [(k, nombre, antes, hecho['pilares'].get(k, ahora)) for k, nombre, antes, ahora in (previo or {}).get('pilares') or ()]
    return dict({k: hecho[k] for k in ('antes', 'total', 'esc_antes', 'esc')}, proyeccion=False, pilares=pilares)


# ════════════════════════════════════════════════════════════ piezas
def corte(w: int, h: int, izq: int, der: int, pintar, borde: int = 5) -> pygame.Surface:
    """Viñeta de w × h con los lados inclinados `izq` y `der` px (positivo: el borde de arriba entra)."""
    img = L.encuadrar(pintar, w, h)
    pts = [(max(0, izq), 0), (w - 1 - max(0, -der), 0), (w - 1 - max(0, der), h - 1), (max(0, -izq), h - 1)]
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(s, (255, 255, 255, 255), pts)
    s.blit(img, (0, 0), special_flags=pygame.BLEND_RGB_MIN)
    pygame.draw.polygon(s, M.PAPEL, pts, borde)
    return s


def _escena(nombre: str, a: F.Persona, b: F.Persona, n: int, d: Optional[dict] = None):
    return lambda c: L.ESCENAS[nombre](c, a, b, n, d or {})


def _bloque(w: int, h: int, fondo=None) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if fondo is not None:
        s.fill(fondo)
    return s


def _titulo(t: str, w: int, px: int, maximo: int = 3, color=M.PAPEL, minimo: int = 30) -> pygame.Surface:
    ls, px = M.lineas_que_caben(t, w - 8, px, 'titulo', maximo, minimo)
    paso = round(px * .92)
    s = _bloque(w, paso * len(ls) + round(px * .2))
    for i, ln in enumerate(ls):
        M.texto(s, ln, (0, i * paso), px, 'titulo', color)
    return s


def _dato(valor, t: str, w: int = 180) -> pygame.Surface:
    s = _bloque(w, 96)
    M.texto(s, valor, (0, -4), 68, 'titulo', M.PAPEL, ancho=w)
    M.texto(s, t, (2, 68), 18, 'negrita', M.GRIS_CLARO, ancho=w)
    return s


def _cinta(t: str, px: int = 20, color=M.PAPEL, letra=M.TINTA, ancho: int = 460) -> pygame.Surface:
    t, px = M.caber(t, ancho - 44, px, 'negrita')
    w, h = M.fuente(px, 'negrita').size(t)[0] + 44, px + 18
    s = _bloque(w, h)
    M.tira(s, (0, 0, w, h), color, 12)
    M.texto(s, t, (w // 2, h // 2), px, 'negrita', letra, 'center')
    return s


# ════════════════════════════════════════════════════════════ páginas: listas de (imagen, x, y, lado por el que entra)
def _columna(x: int, y: int, piezas: list, aire: int = 14) -> list:
    """Piezas una debajo de otra, entrando desde la derecha."""
    out = []
    for s in piezas:
        out.append((s, x, y, 1))
        y += s.get_height() + aire
    return out


def _campeon(d: dict) -> list:
    c, n = d['campeon'], d['n']
    otro = F.comparsa(d['yo'], n)
    nombre = ('copa_arriba', 'beso_copa', 'dt_en_hombros', 'reverencia')[n % 4]
    grande = corte(800, 652, 0, 90, _escena(nombre, c['p'], otro, n))
    if c['soy']:
        frase = ("Y el DT eres tú. Que lo sepan en tu casa.", "La vitrina ya no era de adorno.", "Hoy no se duerme en el barrio.")[n % 3]
    else:
        frase = {1: "", 2: "Tú, segundo. El primero de los que lloran."}.get(d['puesto']) or (
            f"Tú quedaste {d['puesto']}º. Aplaude, que es gratis." if n % 2 else f"Tú, {d['puesto']}º. Desde ahí también se ve la copa.")
    col = _columna(812, 60, [_cinta(d['liga'], 20, ancho=440), _titulo("¡Campeones!" if c['soy'] else "El campeón", 440, 58, 1),
                             _titulo(c['nombre'], 440, 92, 3)], 6)
    y = max(col[-1][2] + col[-1][0].get_height() + 18, 330)
    datos = [(_dato(c['pts'], "puntos"), 800, y, 1), (_dato(f"{c['dg']:+d}", "diferencia de gol"), 960, y, 1)]
    pie = _bloque(410, 120)
    for i, ln in enumerate(M.lineas(frase, 410, 24, 'negrita', 3)):
        M.texto(pie, ln, (0, i * 31), 24, 'negrita', M.PAPEL)
    alto = 40 + 31 * (len(M.lineas(frase, 410, 24, 'negrita', 3)) - 1)
    yo = y + 128 + alto + 6
    fuera = [(grande, 16, 16, -1)] + col + datos + [(pie, 790, y + 128, 1)]
    if not c['soy'] and 668 - yo >= 90:                        # abajo, tú: mirando la copa ajena
        fuera.append((corte(1264 - 752, 668 - yo, 14, 0, _escena('cara_a_cara', d['yo'], c['p'], n)), 752, yo, 1))
    return fuera


def _partido(d: dict) -> list:
    p, n = d['partido'], d['n']
    if not p:
        s = corte(1248, 652, 0, 0, _escena('silla_caliente', d['yo'], d['yo'], n))
        return [(s, 16, 16, -1), (_titulo("Tu mejor partido: ninguno", 760, 72, 2), 60, 470, 1)]
    gana = p['gf'] > p['gc']
    escena = (('gol', 'chilena', 'rodillas', 'pelotera') if gana else ('duelo', 'duelo', 'lluvia_heroica', 'duelo') if p['gf'] == p['gc']
              else ('lluvia_heroica',) * 4)[n % 4]
    ficha_a, ficha_b = dict(identidad.de(d['mi']), nombre=d['mi']), dict(identidad.de(p['rival']), nombre=p['rival'])
    marcador = {'clubes': [ficha_a, ficha_b], 'goles': [p['gf'], p['gc']]}
    arriba = corte(760, 300, 0, 60, _escena('marcador', d['yo'], p['p'], n, marcador))
    abajo = corte(840, 340, 0, -70, _escena(escena, d['yo'], p['p'], n))
    lado = corte(446, 366, -40, 0, _escena('abrazo' if gana else 'derrota', d['yo'] if gana else p['p'], d['yo'], n + 1))
    dif = p['gf'] - p['gc']
    frase = ("Rival en terapia" if dif >= 4 else "Paliza con todas las letras" if dif == 3 else "Se ganó y punto" if gana
             else "Un empate que supo a gloria" if dif == 0 else "Perdiste por poquito. Algo es algo")
    donde = "de local" if p['local'] else "de visitante"
    return [(arriba, 16, 16, -1), (abajo, 16, 328, -1), (lado, 818, 302, 1), (_cinta(f"Jornada {p['jornada']}, {donde}", 19), 790, 34, 1),
            (_titulo("Tu mejor partido", 460, 62, 1), 790, 80, 1), (_titulo(f"{frase}.", 460, 44, 2), 790, 150, 1),
            (_cinta(f"{p['gf']}-{p['gc']} a {p['rival']}" if dif else f"{p['gf']}-{p['gc']} con {p['rival']}", 21, ancho=460), 790, 252, 1)]


def _goleador(d: dict) -> list:
    g, n = d['goleador'], d['n']
    if not g:
        return _nueva(d)
    if not g['goles']:
        frase = "Cero goles. El arco rival, un mito."
    else:
        frase = ("Los arqueros lo bloquearon de todos los chats.", "Si respira en el área, es gol.", "Patea primero y saluda después.",
                 "La red pidió vacaciones.")[(n // 3) % 4]
    escena = ('portada', 'estrella_nace', 'primera_plana')[n % 3]
    pintar = _escena(escena, g['p'], d['yo'], n) if escena != 'primera_plana' else lambda c: _plana(c, g['p'], n)
    grande = corte(780, 652, -80, 0, pintar)
    apellidos = g['nombre'].split(' ', 1)
    col = _columna(40, 50, [_cinta("Tu goleador", 20), _titulo(apellidos[0], 400, 52, 1), _titulo(apellidos[-1], 430, 96, 2)], 4)
    y = max(col[-1][2] + col[-1][0].get_height() + 16, 330)
    pie = _bloque(400, 110)
    for i, ln in enumerate(M.lineas(frase, 390, 24, 'negrita', 3)):
        M.texto(pie, ln, (0, i * 31), 24, 'negrita', M.PAPEL)
    datos = [(_dato(g['goles'], "gol" if g['goles'] == 1 else "goles", 130), 40, y, -1),
             (_dato(g['asist'], "asistencias", 130), 180, y, -1), (_dato(f"{g['nota']:.1f}", "nota media", 130), 320, y, -1)]
    return [(grande, 484, 16, 1)] + [(s, x, yy, -1) for s, x, yy, _l in col] + datos + [(pie, 40, y + 122, -1)]


def _plana(c, a: F.Persona, n: int) -> tuple:
    """El goleador de cuerpo entero sobre su dorsal gigante."""
    L._cielo(c, M.PAPEL)
    L._rayos(c, 480, 300, M.TINTA, 40, 300, n, 1.3)
    if a.numero:
        c.texto(a.numero, 300, 320, 560, (214, 214, 214), 430)
    F.cuerpo(c, 520, 372, 1.3, a, 'cruzado' if n % 2 else 'puno')
    return 480, 280


def _celebra(c, a: F.Persona, n: int) -> tuple:
    L._cielo(c, L.NOCHE)
    L._rayos(c, 480, 330, (80, 80, 80), 40, 120, n, 1.5)
    c.mancha([(660, 330), (660, 190), (590, 190), (740, 30), (890, 190), (820, 190), (820, 330)], M.PAPEL, 0)
    for i, x in enumerate((250, 690)):
        F.cuerpo(c, x, 450, 1.15, F.comparsa(a, n + i), 'festejo' if i else 'salto', espejo=i == 1)
    F.cuerpo(c, 470, 425, 1.4, a, ('salto', 'puno', 'festejo')[n % 3])
    return 480, 280


def _se_va(c, a: F.Persona, n: int) -> tuple:
    L._cielo(c, M.PAPEL)
    c.caja(0, 0, 960, 600, F.TRAMA)
    c.mancha([(220, 60), (330, 60), (330, 180), (390, 180), (275, 310), (160, 180), (220, 180)], L.NOCHE, 0)
    L._lluvia(c, n, L.NOCHE, 60)
    F.cuerpo(c, 680, 440, 1.15, F.comparsa(a, n + 5), 'aleja', de_espaldas=True)
    F.cuerpo(c, 450, 425, 1.4, a, 'lamento')
    return 470, 280


def _movimientos(d: dict) -> list:
    m, n = d['movimientos'], d['n']
    if m is None:
        return [(_titulo("Quién sube y quién baja", 900, 84, 2), 60, 250, -1), (_cinta("Contando puntos con los dedos…", 24), 60, 350, 1)]
    if not m['suben'] and not m['bajan']:
        s = corte(1248, 652, 0, 0, _escena('estadio_lleno', d['yo'], F.comparsa(d['yo'], n), n))
        return [(s, 16, 16, -1), (_titulo("Este año nadie sube ni baja", 760, 72, 2), 60, 440, 1)]

    def figura(lista, mio):
        if m['yo'] == mio:
            return d['yo']
        return F.persona({'id': f"{(lista or ['?'])[0]}", 'nombre': '', 'dorsal': 2 + n % 21}, (lista or ['?'])[0])

    def lista(nombres, ancho):
        s = _bloque(ancho, 128)
        for i, t in enumerate(nombres[:2] or ["Nadie"]):
            M.tira(s, (0, i * 64, ancho, 58), M.PAPEL, 14, M.TINTA)
            M.texto(s, t, (24, i * 64 + 31), 38, 'titulo', M.ROJO if t == d['mi'] and m['yo'] == 'baja' else M.TINTA, 'midleft', ancho - 50)
        return s
    sube = corte(676, 500, 0, 100, lambda c: _celebra(c, figura(m['suben'], 'sube'), n))
    baja = corte(676, 500, 100, 0, lambda c: _se_va(c, figura(m['bajan'], 'baja'), n))
    return [(sube, 16, 90, -1), (baja, 588, 168, 1), (_titulo("Suben a Primera", 560, 70, 1), 30, 14, -1),
            (_titulo("Bajan a Segunda", 520, 70, 1), 750, 90, 1), (lista(m['suben'], 460), 30, 542, -1),
            (lista(m['bajan'], 460), 784, 542, 1)]


def _tamano(d: dict) -> list:
    t, n = d['tamano'], d['n']
    paso = t['esc'] - t['esc_antes']
    escena = ('antes_y_ahora', 'izan_el_escudo', 'no_hay_boletas')[n % 3] if paso > 0 else ('tribuna_a_oscuras', 'trasteo')[n % 2] if paso < 0 else 'estadio_lleno'
    lado = corte(590, 652, 0, 70, _escena(escena, d['yo'], F.comparsa(d['yo'], n), n))
    nombre = crecimiento.nombre_escalon(t['esc'])
    if t['proyeccion']:
        titulo = f"Va para {nombre.lower()}" if paso else f"Sigue {nombre.lower()}"
        nota = "Es una proyección: lo que llevaría si cerrara hoy. El tamaño definitivo se decide al cerrar la temporada."
    else:
        titulo = f"{'Sube' if paso > 0 else 'Baja'} a {nombre.lower()}" if paso else f"Sigue {nombre.lower()}"
        nota = "Ya es definitivo: con este tamaño empieza la temporada que viene."
    tabla = _bloque(620, 236)
    for i, (_k, pilar, antes, ahora) in enumerate(t['pilares']):
        y, dif = i * 47 + 20, round(ahora) - round(antes)
        M.texto(tabla, pilar, (0, y), 21, 'negrita', M.PAPEL, 'midleft', 160)
        barra = pygame.Rect(166, y - 11, 280, 22)
        pygame.draw.rect(tabla, (70, 70, 70), barra)
        menor, mayor = sorted((antes, ahora))
        pygame.draw.rect(tabla, M.PAPEL, (barra.x, barra.y, round(barra.w * menor / 100), barra.h))
        tramo = pygame.Rect(barra.x + round(barra.w * menor / 100), barra.y, round(barra.w * (mayor - menor) / 100), barra.h)
        pygame.draw.rect(tabla, M.GRIS_CLARO if dif >= 0 else M.ROJO, tramo)
        M.texto(tabla, f"{antes:.0f} a {ahora:.0f}", (460, y), 20, 'negrita', M.PAPEL, 'midleft', 96)
        M.texto(tabla, f"{'+' if dif > 0 else '−'}{abs(dif)}" if dif else "igual", (618, y), 20, 'negrita', M.ROJO_CLARO if dif < 0 else M.PAPEL, 'midright', 56)
    pie_nota = _bloque(620, 60)
    for i, ln in enumerate(M.lineas(nota, 610, 20, 'negrita', 2)):
        M.texto(pie_nota, ln, (0, i * 27), 20, 'negrita', M.GRIS_CLARO)
    return [(lado, 16, 16, -1), (_cinta("El tamaño del club", 20), 626, 34, 1), (_titulo(titulo, 620, 84, 1), 626, 84, 1),
            (_dato(f"{t['antes']:.0f}", "antes", 150), 626, 200, 1),
            (_dato(f"{t['total']:.0f}", "proyección" if t['proyeccion'] else "ahora", 150), 800, 200, 1),
            (tabla, 626, 318, 1), (pie_nota, 626, 584, 1)]


def _salida(c, a: F.Persona, n: int) -> tuple:
    """Tu equipo sale del túnel, de espaldas, hacia la cancha."""
    L._cielo(c)
    c.mancha([(330, 90), (870, 90), (930, 420), (270, 420)], M.PAPEL, 0)
    L._rayos(c, 600, 250, M.PAPEL, 26, 270, n, 1.2)
    c.mancha([(270, 420), (930, 420), (1150, 600), (90, 600)], (120, 120, 120), 0)
    for i, x in enumerate((420, 790)):
        F.cuerpo(c, x, 330, .95, F.comparsa(a, n + i), 'aleja', de_espaldas=True, espejo=i == 1)
    F.cuerpo(c, 610, 325, 1.15, a, 'aleja', de_espaldas=True)
    return 480, 280


def _nueva(d: dict) -> list:
    n = d['n']
    grande = corte(1248, 652, 0, 0, _escena(('centro', 'dt_espaldas')[n % 2], d['yo'], F.comparsa(d['yo'], n), n) if n % 3 else lambda c: _salida(c, d['yo'], n))
    t = _bloque(560, 136)
    M.poligono(t, [(22, 0), (559, 0), (537, 135), (0, 135)], M.TINTA)
    M.texto(t, f"Temporada {d['temporada'] + 1}", (280, 74), 108, 'titulo', M.PAPEL, 'center', 500)
    frase = ("Todos con cero puntos. Hoy eres líder.", "Mismo banco, mismos nervios.", "Prometer no cuesta nada: promete el título.",
             "La pretemporada se corre. Con pulmones ajenos.")[(n // 2) % 4]
    return [(grande, 16, 16, -1), (t, 40, 466, -1), (_cinta(frase, 22, ancho=600), 46, 612, 1)]


CREAR = {'campeon': _campeon, 'partido': _partido, 'goleador': _goleador, 'movimientos': _movimientos, 'tamano': _tamano, 'nueva': _nueva}


def crear(nombre: str, d: dict) -> list:
    """Las piezas ya dibujadas de una página. Si algo falla, un letrero: la carga nunca se detiene."""
    try:
        with fondos.estadio((d.get('tallas') or {}).get(nombre, (d.get('tallas') or {}).get('mia'))), F.trofeo_de(d.get('copa')):
            return CREAR[nombre](d)
    except Exception as e:
        logger.error(f"No se pudo dibujar la página '{nombre}': {e}", exc_info=True)
        return [(_titulo(f"Temporada {d.get('temporada', 0) + 1}", 900, 110, 1), 60, 280, -1)]


def dibujar(screen, piezas: list, ms: int, animada: bool = True) -> None:
    """La página a los `ms` de abierta: cada viñeta entra corriendo desde su lado."""
    screen.fill(M.TINTA)
    for i, (s, x, y, lado) in enumerate(piezas):
        k = max(0.0, min(1.0, (ms - i * MS_ESCALON) / MS_ENTRADA)) if animada else 1.0
        if k > 0:
            screen.blit(s, (x + round(lado * (1 - k) ** 3 * 900), y))


def pie(screen, actual: int, fraccion: float, avance: float, listo: bool, ms: int, paso: str = '', titular: str = '') -> None:
    """Abajo: las rayas de las páginas, qué tecla pulsar y, si la carga sigue, el balón que rueda y lo que se hace."""
    r = R_PIE
    for i in range(len(PAGINAS)):
        t = pygame.Rect(r.x + i * 46, r.y + 8, 40, 7)
        pygame.draw.rect(screen, (90, 90, 90), t)
        k = 1 if i < actual else min(1, fraccion) if i == actual else 0
        pygame.draw.rect(screen, M.PAPEL, (t.x, t.y, round(t.w * k), t.h))
    M.texto(screen, "Enter o clic: pasar página  ·  Esc: saltar todo", (r.right, r.centery), 17, 'texto', M.GRIS_CLARO, 'midright')
    if actual == len(PAGINAS) - 1:
        b = pygame.Rect(700, 648, 530, 10)
        caja = pygame.Rect(676, 560, 578, 106)
        pygame.draw.rect(screen, M.TINTA, caja)
        t = "Todo listo" if listo else paso or "Preparando la temporada"
        M.texto(screen, t, (b.x, caja.y + 12), 19, 'negrita', M.PAPEL, ancho=b.w)
        if titular:
            M.texto(screen, titular, (b.x, caja.y + 38), 18, 'texto', M.GRIS_CLARO, ancho=b.w)
        pygame.draw.rect(screen, (90, 90, 90), b)
        lleno = round(b.w * max(0, min(1, avance)))
        pygame.draw.rect(screen, M.ROJO, (b.x, b.y, lleno, b.h))
        bola = _bola((ms // 40) % 12)
        salto = abs(math.sin(ms / 170)) * 14
        screen.blit(bola, bola.get_rect(midbottom=(b.x + lleno, b.y + 3 - salto)))


def _bola(giro: int) -> pygame.Surface:
    def crear():
        c = F.Lienzo((90, 90), (1, 0, 0, 1, 0, 0), 9)
        F.balon(c, 45, 45, 39, giro * 30)
        return pygame.transform.smoothscale(c.s, (30, 30))
    return M.capa(('bola_carga', giro), crear)
