# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL CUADRO, EL CARTEL Y LOS QUE SIGUEN VIVOS
- `cuadro`: las llaves de los dos lados hacia la final, con el trofeo en el centro. Ganador en tinta, perdedor
  apagado y el camino de tu club en rojo. Lo que falta muestra quién puede llegar (escudos o puestos).
- `cartel`: una final a página: figuras enfrentadas, escudos, marcador o fecha, y premio.
- `vivos`: los clubes que siguen en carrera en una copa.
"""
from __future__ import annotations

from typing import Optional

import pygame

from alpha_football import competiciones as CP
from alpha_football.ui import manga as M, personajes, torneo as T, trofeos

SIGUIENTES = {'Playoff': 'Octavos', 'Octavos': 'Cuartos', 'Cuartos': 'Semifinal', 'Semifinal': 'Final'}


# ════════════════════════════════════════════════════════════ quién se cruza con quién

def alimentan(tipo: str, etapa: str, i: int) -> list:
    """[(etapa anterior, índice)] de las llaves de donde salen los dos de la llave `i` ([] en la primera ronda).
    En los octavos de Europa solo hay una: el otro entró directo."""
    if etapa == 'Octavos':
        return [('Playoff', 7 - i)] if tipo == 'champions' else []
    previa = {'Cuartos': 'Octavos', 'Semifinal': 'Cuartos', 'Final': 'Semifinal'}.get(etapa)
    return [(previa, k) for k in CP.CUADRO[tipo][etapa][i]] if previa else []


def orden(tipo: str) -> dict:
    """{etapa: índices de arriba abajo}, primero los del lado izquierdo y luego los del derecho."""
    res = {'Final': [0]}
    for etapa in ('Final', 'Semifinal', 'Cuartos', 'Octavos'):
        previos = [x for i in res[etapa] for x in alimentan(tipo, etapa, i)]
        if previos:
            res[previos[0][0]] = [k for _e, k in previos]
    return res


def _llave(c: dict, etapa: str, i: int) -> Optional[dict]:
    lls = [ll for ll in c.get('llaves', []) if ll.get('fase') == etapa]
    return lls[i] if i < len(lls) else None


def aspirantes(c: dict, etapa: str, i: int) -> list:
    """Los dos lugares de una llave sin armar: ['nombre'] si ya se sabe, ['uno', 'otro'] si sale de un cruce en
    juego, un texto con el puesto del que sale o (puesto, club) con quien lo ocupa hoy."""
    tipo = c['tipo']
    lugares = []
    if etapa in ('Playoff', 'Octavos') and not c.get('llaves') and any(p.get('jugado') for p in c.get('partidos', [])):
        from alpha_football.ui.copa_screen import tabla_fase_liga, tablas_grupos
        if tipo == 'champions':
            tb = tabla_fase_liga(c)
            puestos = (8 + i, 23 - i) if etapa == 'Playoff' else (i,)
            lugares = [(f"{n + 1}º", tb[n]['nombre']) for n in puestos if n < len(tb)]
        else:
            tbs, g = tablas_grupos(c), i // 2 * 2
            a, b = (g, g + 1) if i % 2 == 0 else (g + 1, g)
            lugares = [(f"1º {chr(65 + a)}", tbs[a][0]['nombre']), (f"2º {chr(65 + b)}", tbs[b][1]['nombre'])]
        return lugares + [""] * (2 - len(lugares))
    if etapa == 'Playoff':
        return [f"{9 + i}º", f"{24 - i}º"]
    if etapa == 'Octavos' and tipo == 'libertadores':
        g = i // 2 * 2
        a, b = (g, g + 1) if i % 2 == 0 else (g + 1, g)
        return [f"1º del {chr(65 + a)}", f"2º del {chr(65 + b)}"]
    if etapa == 'Octavos':
        directos = sorted(c.get('ranking') or {}, key=(c.get('ranking') or {}).get)
        lugares.append([directos[i]] if len(directos) > i else f"{i + 1}º")
    for previa, k in alimentan(tipo, etapa, i):
        ll = _llave(c, previa, k)
        lugares.append([ll['ganador']] if ll and ll.get('ganador') else [ll['a'], ll['b']] if ll else "")
    return lugares


# ════════════════════════════════════════════════════════════ una llave

def _piernas(c: dict, ll: dict) -> str:
    """«ida 2-1 · vta 0-0» desde el lado de A."""
    por_id = {p['id']: p for p in c.get('partidos', [])}
    partes = []
    for pid, nombre in ((ll.get('ida'), "ida"), (ll.get('vuelta'), "vta")):
        p = por_id.get(pid) if pid else None
        if p and p.get('jugado'):
            a, b = int(p.get('gl', 0) or 0), int(p.get('gv', 0) or 0)
            partes.append(f"{nombre} {a}-{b}" if p['local'] == ll['a'] else f"{nombre} {b}-{a}")
    return " · ".join(partes) if ll.get('vuelta') else ""


def _caja(screen, r: pygame.Rect, c: dict, etapa: str, i: int, user: str, estado, mini: bool) -> None:
    from alpha_football.ui.copa_screen import global_llave
    ll = _llave(c, etapa, i)
    pie = 0 if mini else 20
    h = (r.height - pie) // 2
    lado = min(h - 4, 28 if r.width < 140 else 34)
    if ll is None:
        _hueco(screen, r, c, etapa, i, estado, mini, h, lado)
        return
    ga, gb, pen, jugado = global_llave(c, ll)
    es_mia = bool(user) and user in (ll['a'], ll['b'])
    pygame.draw.rect(screen, M.PAPEL, r)
    for k, (n, g) in enumerate(((ll['a'], ga), (ll['b'], gb))):
        f = pygame.Rect(r.x, r.y + k * h, r.width, h)
        gano, perdio = ll.get('ganador') == n, bool(ll.get('ganador')) and ll['ganador'] != n
        if gano:
            pygame.draw.rect(screen, M.TINTA, f)
        color = M.PAPEL if gano else M.GRIS if perdio else M.ROJO if es_mia and n == user else M.TINTA
        T.escudo(screen, T.club(estado, n), (f.x + 5 + lado // 2, f.centery), lado, perdio)
        x_g = f.right - (13 if not mini else r.width // 4)
        if jugado:
            T.t(screen, g, (x_g, f.centery + 1), 26 if not mini else 22, 'titulo', color, 'center')
        elif mini:
            pygame.draw.line(screen, M.GRIS, (x_g - 4, f.centery), (x_g + 4, f.centery), 2)
        if not mini:
            x = f.x + lado + 8
            T.nombre_en_lineas(screen, n, x, f.centery, f.right - (24 if jugado else 4) - x, 16, color,
                               'texto' if perdio else 'negrita')
    pygame.draw.line(screen, M.TINTA, (r.x, r.y + h), (r.right - 1, r.y + h))
    if pie:
        z = pygame.Rect(r.x, r.y + 2 * h, r.width, r.height - 2 * h)
        pygame.draw.rect(screen, M.TONO, z)
        texto = f"pen. {pen[0]}-{pen[1]}" if pen else _piernas(c, ll) or ("partido único" if etapa == 'Final' else "ida y vuelta")
        T.t(screen, texto, (z.centerx, z.centery), 14, 'negrita' if pen else 'texto', M.TINTA, 'center', z.width - 6)
    elif pen:                                                            # en pequeño: la P de los penales
        q = pygame.Rect(r.centerx - 6, r.y + h - 8, 14, 17)
        pygame.draw.rect(screen, M.PAPEL, q)
        pygame.draw.rect(screen, M.TINTA, q, 1)
        T.t(screen, "p", q.center, 14, 'negrita', M.TINTA, 'center')
    pygame.draw.rect(screen, M.ROJO if es_mia else M.TINTA, r, 3 if es_mia else 2)


def _hueco(screen, r, c, etapa, i, estado, mini, h, lado) -> None:
    """Una llave que aún no se arma: borde punteado y quién puede llegar."""
    pygame.draw.rect(screen, (246, 246, 246), r)
    for k, lugar in enumerate(aspirantes(c, etapa, i)[:2]):
        yc = r.y + k * h + h // 2
        if isinstance(lugar, list) and len(lugar) == 1:
            T.escudo(screen, T.club(estado, lugar[0]), (r.x + 5 + lado // 2, yc), lado)
            if not mini:
                x = r.x + lado + 10
                T.nombre_en_lineas(screen, lugar[0], x, yc, r.right - 5 - x, 16)
        elif isinstance(lugar, tuple):                               # quién lo ocupa si acabara hoy
            T.escudo(screen, T.club(estado, lugar[1]), (r.centerx + (12 if mini else 26), yc), lado)
            T.t(screen, lugar[0], (r.centerx - (4 if mini else 6), yc), 14 if mini else 19, 'negrita', M.GRIS, 'midright')
        elif isinstance(lugar, list):
            d = lado * (.62 if mini else .95)
            for s, n in ((-1, lugar[0]), (1, lugar[1])):
                T.escudo(screen, T.club(estado, n), (r.centerx + s * d, yc), lado - 2)
            T.t(screen, "/", (r.centerx, yc), 14 if mini else 16, 'negrita', M.GRIS, 'center')
        elif lugar and (not mini or len(lugar) < 5):
            T.t(screen, lugar, (r.centerx, yc), 18 if not mini else 15, 'negrita', M.GRIS, 'center', r.width - 8)
        else:
            T.t(screen, "?", (r.centerx, yc), 24 if not mini else 18, 'titulo', M.APAGADO, 'center')
    if not mini and r.height > 2 * h:
        T.t(screen, "si acabara hoy" if any(isinstance(x, tuple) for x in aspirantes(c, etapa, i)) else "por jugar", (r.centerx, r.bottom - (r.height - 2 * h) // 2 - 1), 14, 'texto', M.GRIS, 'center')
    for lado_ in ((r.topleft, r.topright), (r.bottomleft, r.bottomright)):   # borde a trazos
        for x in range(lado_[0][0], lado_[1][0], 9):
            pygame.draw.line(screen, M.APAGADO, (x, lado_[0][1]), (min(x + 5, lado_[1][0]), lado_[0][1]), 2)
    for x in (r.x, r.right - 1):
        for y in range(r.y, r.bottom, 9):
            pygame.draw.line(screen, M.APAGADO, (x, y), (x, min(y + 5, r.bottom)), 2)


def _union(screen, a: pygame.Rect, b: pygame.Rect, d: int, estilo: str) -> None:
    """La línea que lleva de la llave `a` a la siguiente `b` (d = 1 hacia la derecha)."""
    x0, x1 = (a.right, b.x) if d > 0 else (a.x - 1, b.right)
    xm = (x0 + x1) // 2
    color, g = {'mio': (M.ROJO, 5), 'hecho': (M.TINTA, 3)}.get(estilo, (M.PISTA, 2))
    pygame.draw.lines(screen, color, False, [(x0, a.centery), (xm, a.centery), (xm, b.centery), (x1, b.centery)], g)


# ════════════════════════════════════════════════════════════ el cuadro

def llave_de(c: dict, user: str) -> Optional[dict]:
    """La llave más avanzada de ese club."""
    return next((ll for ll in reversed(c.get('llaves', [])) if user and user in (ll['a'], ll['b'])), None)


def cuadro(screen, rect, c: dict, user: str, estado: Optional[dict] = None, mini: bool = False) -> None:
    from alpha_football.ui.copa_screen import global_llave
    r, tipo = pygame.Rect(rect), c['tipo']
    etapas = [e for e, _f in CP.ETAPAS[tipo][1:-1]]
    if mini and 'Playoff' in etapas and _llave(c, 'Octavos', 0):
        etapas.remove('Playoff')
    mia = llave_de(c, user) if mini else None
    alto = r.height - (62 if mia else 0)
    n, hueco = len(etapas), 8
    centro = (116 if n > 3 else 150) if mini else (108 if n > 3 else 230)
    w = (r.width - centro - 2 * n * hueco) // (2 * n)
    y0 = r.y + (20 if mini else 26)
    libre = r.y + alto - y0
    caja_h = min(libre // 4 - 8, 54 if mini else 104)
    filas, cajas = orden(tipo), {}
    for col, etapa in enumerate(etapas):
        ids = filas[etapa]
        mitad = len(ids) // 2
        for lado in (0, 1):
            x = r.x + col * (w + hueco) if lado == 0 else r.right - w - col * (w + hueco)
            T.t(screen, etapa if len(etapa) * 9 < w or not mini else {'Semifinal': "Semis"}.get(etapa, etapa),
                (x + w // 2, r.y + 10), 15 if mini else 18, 'negrita', M.TINTA, 'center', w + 6)
            for k, i in enumerate(ids[lado * mitad:(lado + 1) * mitad]):
                yc = y0 + libre * (2 * k + 1) // (2 * mitad)
                cajas[(etapa, i)] = pygame.Rect(x, yc - caja_h // 2, w, caja_h)
    for (etapa, i), a in cajas.items():                                     # primero las líneas, debajo de las cajas
        sig = SIGUIENTES[etapa]
        destino = next((k for k in range(len(filas[sig])) if (etapa, i) in alimentan(tipo, sig, k)), None)
        b = cajas.get((sig, destino))
        if b is None:
            continue
        ll = _llave(c, etapa, i)
        gana = ll.get('ganador') if ll else None
        _union(screen, a, b, 1 if a.x < r.centerx else -1, 'mio' if gana and gana == user else 'hecho' if gana else '')

    for (etapa, i), a in cajas.items():
        _caja(screen, a, c, etapa, i, user, estado, mini)

    cx, cy = r.centerx, y0 + libre // 2
    fin = _llave(c, 'Final', 0)
    arriba = pygame.Rect(cx - centro // 2 - w + 6, y0, centro + 2 * w - 12, cy - caja_h // 2 - y0 - 6)
    M.velocidad(screen, arriba, (arriba.width // 2, arriba.height // 2 + 20), 5, 18, (206, 206, 206), .5)
    alto_trofeo = (min(120, libre // 2 - 14)) if mini else 206 if n > 3 else 250
    trofeos.trofeo(screen, tipo, (cx, y0 + alto_trofeo // 2 + (0 if mini else (250 - alto_trofeo) // 2 + 4)), alto_trofeo, 3)
    for lado in (0, 1):                                                      # de las semifinales a la final
        i = filas['Semifinal'][lado]
        ll, a = _llave(c, 'Semifinal', i), cajas[('Semifinal', i)]
        gana = ll.get('ganador') if ll else None
        color, g = (M.ROJO, 5) if gana and gana == user else (M.TINTA, 3) if gana else (M.PISTA, 2)
        pygame.draw.line(screen, color, (a.centerx, a.bottom), (a.centerx, cy + caja_h // 2 + (30 if mini else 50)), g)
    fw = centro + 2 * w - (4 if mini else 10)
    fh = 58 if mini else 112
    f = pygame.Rect(cx - fw // 2, cy + caja_h // 2 + (14 if mini else 34), fw, fh)
    datos = aspirantes(c, 'Final', 0)
    goles = pen = None
    if fin:
        ga, gb, pen, jugado = global_llave(c, fin)
        lados = [fin['a'], fin['b']]
        izquierda = _llave(c, 'Semifinal', filas['Semifinal'][0])
        if izquierda and izquierda.get('ganador') == fin['b']:                # cada finalista, del lado del que viene
            lados, ga, gb, pen = lados[::-1], gb, ga, pen[::-1] if pen else None
        goles = (ga, gb) if jugado else None
        datos = [[n_] for n_ in lados]
    campeon = c.get('campeon')
    pygame.draw.rect(screen, M.PAPEL, f)
    pygame.draw.rect(screen, M.ROJO if fin and user in (fin['a'], fin['b']) else M.TINTA, f, 4)
    if not mini:
        M.etiqueta(screen, "La final", (f.centerx, f.y), 17, ancla='center')
    caja = T.caja_goles(screen, (f.centerx, f.centery + (0 if mini else -4 if pen else 4)), f"{goles[0]} - {goles[1]}" if goles else "VS",
                        26 if mini else 42, bool(goles))
    if pen:
        T.t(screen, f"pen. {pen[0]}-{pen[1]}", (f.centerx, f.bottom - (9 if mini else 18)), 14 if mini else 17, 'negrita',
            M.TINTA, 'center')
    e_alto = 40 if mini else 58
    for k, lugar in enumerate(datos[:2]):
        borde = f.x + 8 if k == 0 else f.right - 8
        medio = (borde + (caja.x if k == 0 else caja.right)) // 2
        if isinstance(lugar, list) and len(lugar) == 1:
            pierde = bool(campeon) and campeon != lugar[0]
            T.escudo(screen, T.club(estado, lugar[0]), (medio, f.y + (fh // 2 if mini else 44)), e_alto, pierde)
            if not mini:
                T.nombre_en_lineas(screen, lugar[0], medio, f.bottom - 21, abs(borde - (caja.x if k == 0 else caja.right)) - 4, 16,
                                   M.GRIS if pierde else M.TINTA, 'negrita', 2, 'center')
        elif isinstance(lugar, list):
            for s, nom in ((-1, lugar[0]), (1, lugar[1])):
                T.escudo(screen, T.club(estado, nom), (medio + s * (17 if mini else 30), f.centery), 26 if mini else 44)
            T.t(screen, "/", (medio, f.centery), 14 if mini else 17, 'negrita', M.GRIS, 'center')
        else:
            T.t(screen, "?", (medio, f.centery + 2), 32 if mini else 54, 'titulo', M.APAGADO, 'center')
    if campeon and not mini:
        z = pygame.Rect(f.x, f.bottom + 10, f.width, min(46, r.y + alto - f.bottom - 12))
        M.tira(screen, z, M.TINTA, 14)
        T.t(screen, f"★ {campeon}", (z.centerx, z.centery + 1), 32, 'titulo', M.PAPEL, 'center', z.width - 40)
    elif campeon:
        z = pygame.Rect(f.x, f.bottom + 4, f.width, 24)
        pygame.draw.rect(screen, M.TINTA, z)
        T.t(screen, f"★ {campeon}", z.center, 16, 'negrita', M.PAPEL, 'center', z.width - 8)
    if mia:
        _franja_mia(screen, pygame.Rect(r.x, r.bottom - 56, r.width, 56), c, mia, estado)


def _franja_mia(screen, r, c, ll, estado) -> None:
    """Tu cruce, con los nombres enteros, debajo del cuadro pequeño."""
    from alpha_football.ui.copa_screen import global_llave
    ga, gb, pen, jugado = global_llave(c, ll)
    et = pygame.Rect(r.x, r.y, 104, r.height)
    pygame.draw.rect(screen, M.TINTA, et)
    T.t(screen, "Tu cruce", (et.centerx, et.y + 18), 17, 'negrita', M.PAPEL, 'center')
    T.t(screen, ll['fase'], (et.centerx, et.y + 38), 15, 'texto', M.GRIS_CLARO, 'center', 96)
    T.marcador(screen, (et.right - 2, r.y, r.right - et.right + 2, r.height), (ll['a'], T.club(estado, ll['a'])),
               (ll['b'], T.club(estado, ll['b'])), (ga, gb) if jugado else None, pen)


# ════════════════════════════════════════════════════════════ cartel de una final

def cartel(screen, rect, estado: dict, cual: str, local: str, visitante: str, titulos: tuple, goles=None, pen=None,
           campeon: Optional[str] = None, cuando: str = '', pie: str = '', titulo: str = '',
           remate: tuple = ("★ Campeón", "Finalista")) -> None:
    """La final a página. `titulos`: lo que es cada uno («Campeón de la Libertadores»);
    `remate`: lo que pasa a ser cada uno al acabar (ganador, perdedor)."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, M.PAPEL, r)
    antes = screen.get_clip()
    screen.set_clip(r)
    nombres_h, pie_h = 104, 38 if pie else 0
    escena = pygame.Rect(r.x, r.y, r.width, r.height - nombres_h - pie_h)
    m = escena.width // 2
    M.poligono(screen, [(escena.x + m + 40, escena.y), (escena.right, escena.y), (escena.right, escena.bottom),
                        (escena.x + m - 40, escena.bottom)], M.TONO)
    M.trama(screen, escena, [(m + 40, 0), (escena.width, 0), (escena.width, escena.height), (m - 40, escena.height)], 9, 1.5)
    M.velocidad(screen, escena, (m, escena.height // 2), 9, 26, desde=.55)
    alto = escena.height - 6
    for k, nombre in enumerate((local, visitante)):
        eq = T.club(estado, nombre)
        j = personajes.figura(eq) if not isinstance(eq, str) else None
        x = escena.x + round(escena.width * (.2 if k == 0 else .8))
        pierde = bool(campeon) and nombre != campeon
        if not T.busto(screen, estado, j, eq, alto, (x, escena.bottom + 2), k == 1):
            T.escudo(screen, eq, (x, escena.centery), alto // 2)
        if pierde:                                                      # el que perdió queda en la niebla
            s = pygame.Surface((round(alto * .95), escena.height), pygame.SRCALPHA)
            s.fill((255, 255, 255, 150) if k == 0 else (229, 229, 229, 150))
            screen.blit(s, s.get_rect(midbottom=(x, escena.bottom)))
        lado = 88 if r.width > 700 else 60
        margen = lado // 2 + 12
        T.escudo(screen, eq, (escena.x + margen if k == 0 else escena.right - margen, escena.y + margen + 2), lado)
    t_alto = round(escena.height * (.5 if goles else .6))
    trofeos.trofeo(screen, cual, (escena.centerx, escena.y + 40 + t_alto // 2), t_alto, 4)
    if titulo:
        M.etiqueta(screen, titulo, (escena.centerx, escena.y + 10), 19, ancla='midtop', ancho=300)
    if goles:
        px = 84
        w = M.fuente(px, 'titulo').size(f"{goles[0]} - {goles[1]}")[0] + 48
        z = pygame.Rect(0, 0, w, 78)
        z.midbottom = (escena.centerx, escena.bottom - (38 if pen else 14))
        M.tira(screen, z.inflate(12, 10), M.PAPEL, 18)
        M.tira(screen, z, M.TINTA, 16)
        T.t(screen, f"{goles[0]} - {goles[1]}", (z.centerx, z.centery + 4), px, 'titulo', M.PAPEL, 'center')
        if pen:
            M.etiqueta(screen, f"Penales: {pen[0]}-{pen[1]}", (escena.centerx, escena.bottom - 8), 18, ancla='midbottom')
    else:
        z = pygame.Rect(0, 0, 118, 62)
        z.midbottom = (escena.centerx, escena.bottom - 14)
        M.tira(screen, z.inflate(12, 10), M.PAPEL, 18)
        M.tira(screen, z, M.ROJO, 16)
        T.t(screen, "VS", (z.centerx, z.centery + 3), 62, 'titulo', M.PAPEL, 'center')
    screen.set_clip(antes)
    b = pygame.Rect(r.x, escena.bottom, r.width, nombres_h)
    pygame.draw.rect(screen, M.TINTA, b)
    w_centro = 216 if cuando else 24
    lado = (b.width - w_centro) // 2
    for k, nombre in enumerate((local, visitante)):
        x = b.x + 20 if k == 0 else b.right - 20
        ancla = 'midleft' if k == 0 else 'midright'
        gana = campeon == nombre
        px = 44 if r.width > 700 else 34
        if M.fuente(px, 'titulo').size(nombre)[0] > lado - 30:
            px = min(px, 36)
        T.nombre_en_lineas(screen, nombre, x, b.y + 41, lado - 30, px, M.PAPEL if gana or not campeon else M.APAGADO, 'titulo', 2, ancla)
        T.t(screen, (remate[0] if gana else remate[1]) if campeon else titulos[k], (x, b.bottom - 14), 17, 'negrita',
            M.PAPEL if gana else M.GRIS_CLARO, ancla, lado - 30)
    if cuando:
        T.nombre_en_lineas(screen, cuando, b.centerx, b.centery, w_centro - 20, 28, M.PAPEL, 'titulo', 3, 'center')
    if pie:
        z = pygame.Rect(r.x, b.bottom, r.width, pie_h)
        T.t(screen, pie, (z.centerx, z.centery), 18, 'negrita', M.TINTA, 'center', z.width - 24)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


# ════════════════════════════════════════════════════════════ quiénes siguen vivos

def en_carrera(c: Optional[dict]) -> list:
    """Los nombres que todavía pueden ganar esa copa, los mejores primero."""
    if not c:
        return []
    if c.get('campeon'):
        return [c['campeon']]
    medias = {x['nombre']: float(x.get('ovr', 0) or 0) for x in c.get('clubes', [])}
    return sorted((n for n in medias if not CP._eliminado(c, n)), key=lambda n: -medias[n])


def vivos(screen, rect, estado: dict, tipo: str, user: str, titulo: str, nota: str = '') -> None:
    """Una viñeta por copa: el trofeo, la fase y los escudos de los que siguen; con pocos, también el nombre."""
    r = pygame.Rect(rect)
    c = CP.copa(estado, tipo)
    nombres = en_carrera(c)
    pygame.draw.rect(screen, M.PAPEL, r)
    cab = pygame.Rect(r.x, r.y, r.width, 92)
    T.fondo_torneo(screen, cab, tipo)
    trofeos.trofeo(screen, tipo, (cab.x + 48, cab.centery), 82, 2)
    ancho = cab.width - 112
    T.halo_texto(screen, titulo, (cab.x + 96, cab.y + 32), 32, 'titulo', 'midleft', ancho)
    if not c:
        sub = "Todavía no se sorteó"
    elif c.get('campeon'):
        sub = "Ya tiene campeón"
    else:
        n = len(c.get('clubes', []))
        sub = f"{c.get('fase_actual', '')}: " + (f"los {n} siguen vivos" if n == len(nombres) else f"siguen {len(nombres)} de {n}")
    T.halo_texto(screen, sub, (cab.x + 96, cab.y + 64), 18, 'negrita', 'midleft', ancho)
    cuerpo = pygame.Rect(r.x + 14, cab.bottom + 10, r.width - 28, r.bottom - cab.bottom - 20 - (30 if nota else 0))
    if not nombres:
        M.vacio(screen, cuerpo, 'copa', "Las bolillas siguen en la urna.")
    elif len(nombres) == 1:
        eq = T.club(estado, nombres[0])
        antes = screen.get_clip()
        screen.set_clip(cuerpo.clip(antes))
        M.velocidad(screen, cuerpo, (cuerpo.width // 2, cuerpo.height // 2), 4, 18, M.PISTA)
        T.busto(screen, estado, personajes.figura(eq) if not isinstance(eq, str) else None, eq, cuerpo.height - 64,
                (cuerpo.centerx, cuerpo.bottom - 58))
        screen.set_clip(antes)
        T.escudo(screen, eq, (cuerpo.x + 50, cuerpo.y + 54), 88)
        z = pygame.Rect(cuerpo.x, cuerpo.bottom - 60, cuerpo.width, 56)
        M.tira(screen, z, M.TINTA, 14)
        T.t(screen, f"★ {nombres[0]}", (z.centerx, z.centery + 1), 36, 'titulo', M.PAPEL, 'center', z.width - 44)
    elif len(nombres) <= 4:                                              # pocos: cada uno con su figura
        cols = 1 if len(nombres) == 2 else 2
        w, h = cuerpo.width // cols, cuerpo.height // 2
        for i, n in enumerate(nombres):
            _tarjeta_viva(screen, pygame.Rect(cuerpo.x + i % cols * w, cuerpo.y + i // cols * h, w, h).inflate(-6, -6), estado, n,
                          bool(user) and n == user, i)
    else:
        con_nombre = len(nombres) <= 16
        cols = 2 if len(nombres) <= 8 else 4 if con_nombre else 6
        filas = -(-len(nombres) // cols)
        w, h = cuerpo.width // cols, min(cuerpo.height // filas, 96)
        y0 = cuerpo.y + (cuerpo.height - h * filas) // 2
        for i, n in enumerate(nombres):
            q = pygame.Rect(cuerpo.x + i % cols * w, y0 + i // cols * h, w, h).inflate(-6, -6)
            mio = bool(user) and n == user
            if mio:
                pygame.draw.rect(screen, M.ROJO, q, 3)
            elif cols < 6:
                pygame.draw.rect(screen, M.PISTA, q, 1)
            if cols == 2:
                lado = min(q.height - 10, 58)
                T.escudo(screen, T.club(estado, n), (q.x + 10 + lado // 2, q.centery), lado)
                T.nombre_en_lineas(screen, n, q.x + lado + 20, q.centery, q.width - lado - 28, 19)
            elif con_nombre:
                T.escudo(screen, T.club(estado, n), (q.centerx, q.y + 25), 42)
                T.nombre_en_lineas(screen, n, q.centerx, q.bottom - 18, q.width - 6, 14, M.TINTA, 'negrita', 2, 'center')
            else:
                T.escudo(screen, T.club(estado, n), q.center, min(q.size) - 6)
    if nota:
        T.t(screen, nota, (r.centerx, r.bottom - 20), 16, 'texto', M.GRIS, 'center', r.width - 24)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _tarjeta_viva(screen, q: pygame.Rect, estado: dict, nombre: str, mio: bool, i: int) -> None:
    """Un semifinalista o finalista: su figura, su escudo y su nombre."""
    eq = T.club(estado, nombre)
    pygame.draw.rect(screen, M.TONO if i % 2 else M.PAPEL, q)
    pie = 34
    escena = pygame.Rect(q.x, q.y, q.width, q.height - pie)
    M.trama(screen, escena, [(escena.width // 2, 0), (escena.width, 0), (escena.width, escena.height), (escena.width // 3, escena.height)])
    antes = screen.get_clip()
    screen.set_clip(escena.clip(antes))
    ancha = q.width > 300
    T.busto(screen, estado, personajes.figura(eq) if not isinstance(eq, str) else None, eq, escena.height - 4,
            (q.x + round(q.width * (.7 if ancha else .62)), escena.bottom + 1))
    screen.set_clip(antes)
    lado = min(84 if ancha else 52, escena.height - 20)
    T.escudo(screen, eq, (q.x + 12 + lado // 2, q.y + 12 + lado // 2), lado)
    z = pygame.Rect(q.x, q.bottom - pie, q.width, pie)
    pygame.draw.rect(screen, M.TINTA, z)
    T.t(screen, nombre, (z.centerx, z.centery + 1), 26, 'titulo', M.PAPEL, 'center', z.width - 16)
    pygame.draw.rect(screen, M.ROJO if mio else M.TINTA, q, 3 if mio else 2)
