# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Cantera (Pygame)
Cuatro pestañas: los chicos (cartas a la izquierda, ficha a la derecha), el equipo juvenil, la captación y los que
salieron de la casa. La lógica vive en cantera.py, cantera_vida.py y cantera_liga.py; los dibujos en cantera_piezas.py y
las ventanas en cantera_ventanas.py. Cada cuadro apunta en `_Z` lo que se puede pulsar; el siguiente atiende el clic.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Optional

import pygame

from alpha_football import cantera as K, cantera_liga as LJ, cantera_vida as VI, posiciones as PS
from alpha_football.data import cantera_banco as B
from alpha_football.ui import cantera_piezas as P, cantera_ventanas as W, manga as M, navegacion, rueda
from alpha_football.ui.theme import draw_gradient_bg

logger = logging.getLogger(__name__)

PESTANAS = (('chicos', "CHICOS"), ('equipo', "EQUIPO JUVENIL"), ('captacion', "CAPTACIÓN"), ('casa', "DE LA CASA"))
R_LISTA = pygame.Rect(24, 104, 764, 592)            # termina en y=696 (barra de atajos)
R_FICHA = pygame.Rect(798, 104, 458, 592)
COLS, FILAS_VISIBLES = 4, 3
CARTA_W, CARTA_H, HUECO = 182, 192, 8
R_SUBIR, R_LIBERAR = pygame.Rect(R_FICHA.x + 12, 604, 214, 38), pygame.Rect(R_FICHA.x + 332, 650, 114, 38)
FILAS_CASA, H_CASA = 8, 62
MS_CAMBIO = 190


class _Zonas:
    """Lo que se puede pulsar en el cuadro: rects con su acción."""

    def __init__(self):
        self.lista, self.quieto, self.mouse, self.screen = [], False, (0, 0), None

    def zona(self, rect, accion: Callable) -> None:
        self.lista.append((pygame.Rect(rect), accion))

    def boton(self, rect, texto: str, accion: Callable, rojo: bool = False, activo: bool = True, marcado: bool = False, px: int = 18, **datos) -> None:
        r = pygame.Rect(rect)
        navegacion.registrar(r, texto, principal=rojo and activo, **datos)
        M.boton(self.screen, r, texto, r.collidepoint(self.mouse), activo=activo, principal=rojo and activo, marcado=marcado, px=px, registrar=False)
        if activo:
            self.zona(r, accion)

    def fila(self, rect, elegida: bool, accion: Callable, texto: str = '', activa: bool = True, principal: Any = '') -> tuple:
        """Una fila que se pulsa. Devuelve (color, color secundario)."""
        r = pygame.Rect(rect)
        if activa:
            navegacion.registrar(r, texto, principal=bool(principal))
            self.zona(r, accion)
        return M.franja(self.screen, r, 0, elegida, activa and r.collidepoint(self.mouse))

    def pulsar(self, pos) -> Optional[str]:
        for r, accion in reversed(self.lista):
            if r.collidepoint(pos):
                return accion()
        return None


_Z = _Zonas()
_VISTA: dict = {'clave': None, 'antes': None, 'desde': 0}


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER), 'subir': R_SUBIR, 'liberar': R_LIBERAR,
            'plan': pygame.Rect(R_FICHA.x + 232, 604, 214, 38), 'prestar': pygame.Rect(R_FICHA.x + 12, 650, 152, 38),
            'contrato': pygame.Rect(R_FICHA.x + 172, 650, 152, 38), 'decidir': pygame.Rect(1060, 62, 196, 34)}


def rect_pestana(i: int) -> pygame.Rect:
    return pygame.Rect(24 + i * 156, 62, 150, 34)


def _rect_fila(i: int) -> pygame.Rect:
    """La carta `i` de las que se ven."""
    return pygame.Rect(R_LISTA.x + i % COLS * (CARTA_W + HUECO), R_LISTA.y + i // COLS * (CARTA_H + HUECO), CARTA_W, CARTA_H)


def ordenar(jugadores: list) -> list:
    """De mayor a menor media; a igual media, el más joven."""
    return sorted(jugadores, key=lambda j: (-j.overall, j.edad, j.id))


def _salir(estado: dict) -> str:
    for k in ('cantera_msg', 'cantera_malo', 'cantera_confirma', 'cantera_ventana'):
        estado.pop(k, None)
    return 'league_screen'


def _decir(estado: dict, texto: str, malo: bool = False) -> None:
    estado['cantera_msg'], estado['cantera_malo'] = texto, malo


# ════════════════════════════════════════════════════════════ acciones
def _elegido(estado: dict) -> Any:
    js = ordenar(K.cantera(estado))
    return js[max(0, min(int(estado.get('cantera_sel', 0) or 0), len(js) - 1))] if js else None


def _elegir(estado: dict, i: int) -> None:
    if estado.get('cantera_sel') != i:
        estado['cantera_sel'], estado['cantera_confirma'] = i, None
        estado.pop('cantera_msg', None)


def _subir(estado: dict) -> None:
    j = _elegido(estado)
    estado['cantera_confirma'] = None
    if j:
        ok, msg = K.subir(estado, j.id)
        _decir(estado, msg + (" El día que debute quedará en Momentos." if ok else ""), not ok)


def _liberar(estado: dict) -> None:
    j = _elegido(estado)
    if j is None:
        return
    if estado.get('cantera_confirma') == j.id:
        K.liberar(estado, j.id)
        estado['cantera_confirma'] = None
        _decir(estado, f"{j.nombre_completo} deja la cantera.")
    else:
        estado['cantera_confirma'] = j.id
        _decir(estado, f"¿Liberar a {j.nombre_completo}? CONFIRMAR lo saca del club; ESC cancela.", True)


def _contrato(estado: dict) -> None:
    j = _elegido(estado)
    if j:
        ok, msg = VI.firmar_contrato(estado, j.id)
        _decir(estado, msg, not ok)


def _abrir(estado: dict, tipo: str) -> None:
    j = _elegido(estado)
    if tipo == 'decision':
        s = VI.sucesos(estado)
        if s:
            estado['cantera_ventana'] = {'tipo': 'decision', 's': s[0]}
    elif tipo == 'partido':
        if ((VI.vida(estado) or {}).get('torneo') or {}).get('guion'):
            estado['cantera_ventana'] = {'tipo': 'partido'}
    elif j:
        estado['cantera_ventana'] = {'tipo': tipo, 'id': j.id}


def _ir(estado: dict, tab: str) -> None:
    if estado.get('cantera_tab', 'chicos') != tab:
        estado['cantera_tab'], estado['cantera_confirma'] = tab, None
        navegacion.enfocar(rect_pestana([k for k, _t in PESTANAS].index(tab)))
        estado.pop('cantera_msg', None)


def _buscar(estado: dict) -> None:
    ok, msg = VI.buscar(estado, estado.get('cantera_zona', 'barrio'), estado.get('cantera_linea', ''))
    _decir(estado, msg, not ok)


def _marcar(estado: dict, i: int) -> None:
    marcados = estado.setdefault('cantera_marcados', [])
    if i in marcados:
        marcados.remove(i)
    elif len(marcados) < VI.ELIGES:
        marcados.append(i)
    else:
        _decir(estado, f"Solo hay {VI.ELIGES} cupos. Quita uno antes.", True)


def _quedarse(estado: dict) -> None:
    ok, msg = VI.elegir(estado, estado.get('cantera_marcados') or [])
    _decir(estado, msg, not ok)
    if ok:
        estado.pop('cantera_marcados', None)


def _ver_debut(estado: dict, m: dict) -> str:
    estado['momento_ver'], estado['momento_volver'] = m, 'cantera_screen'
    return 'momento_screen'


# ════════════════════════════════════════════════════════════ los chicos
def _carta(screen, estado: dict, r: pygame.Rect, j: Any, elegida: bool, encima: bool, t: float) -> None:
    f = VI.ficha(estado, j)
    clave, texto = VI.estado_de(estado, j, f)
    pygame.draw.rect(screen, M.PAPEL if not encima else (240, 240, 240), r)
    foto = pygame.Rect(r.x + 3, r.y + 3, 96, 96)
    P.retrato(screen, estado, foto, j, _Z.quieto)
    pygame.draw.rect(screen, P.COLOR_LINEA[j.posicion], (r.x + 99, r.y + 3, r.width - 102, 30))
    M.texto(screen, PS.puesto_de(j), (r.x + 139, r.y + 19), 20, 'negrita', M.PAPEL, 'center')
    M.texto(screen, j.overall, (r.x + 139, r.y + 59), 50, 'titulo', M.TINTA, 'center')
    M.texto(screen, f"{j.edad} años", (r.x + 139, r.y + 86), 16, 'texto', M.GRIS, 'center')
    pygame.draw.line(screen, M.TINTA, (r.x, r.y + 99), (r.right, r.y + 99), 3)
    cabe = M.fuente(14, 'negrita').size(j.nombre_completo)[0] <= r.width - 18
    M.texto(screen, j.nombre_completo if cabe else j.nombre_corto, (r.x + 9, r.y + 113), 17, 'negrita', M.TINTA, 'midleft', r.width - 18, 14)
    a, b = VI.rango(estado, j)
    P.barra_potencial(screen, (r.x + 9, r.y + 126, r.width - 18, 12), j.overall, a, b, t)
    M.texto(screen, "Potencial", (r.x + 9, r.y + 150), 15, 'texto', M.GRIS, 'midleft')
    M.texto(screen, f"{a} a {b}" if a != b else b, (r.right - 9, r.y + 150), 17, 'negrita', M.TINTA, 'midright')
    pie = pygame.Rect(r.x, r.bottom - 29, r.width, 29)
    pygame.draw.rect(screen, P.COLOR_ESTADO[clave], pie)
    M.texto(screen, texto, (pie.x + 10, pie.centery), 16, 'negrita', M.PAPEL, 'midleft', r.width - (74 if j.joya else 18))
    if j.joya:
        M.texto(screen, "JOYA", (pie.right - 10, pie.centery), 16, 'negrita', (255, 214, 110), 'midright')
    pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, r, 5 if elegida else 2)
    if any(s['chico'] == j.id for s in VI.sucesos(estado)):
        c = pygame.Rect(r.x + 8, r.y + 8, 24, 26)
        pygame.draw.rect(screen, M.ROJO, c)
        M.texto(screen, "!", (c.centerx, c.centery + 1), 24, 'titulo', M.PAPEL, 'center')


def _pestana_chicos(screen, estado: dict, js: list, t: float) -> None:
    sel, n = estado['cantera_sel'], len(js)
    if not js:
        M.vineta(screen, R_LISTA)
        M.vacio(screen, R_LISTA, 'balon', "La cantera está seca. Ni un pibe con pelota.", "Llegarán con el próximo informe.")
        M.vineta(screen, R_FICHA)
        M.vacio(screen, R_FICHA, 'dormido', "Sin ficha que mirar.")
        return
    filas = (n + COLS - 1) // COLS
    ini = rueda.seguir(estado, 'cantera_ini', sel // COLS, FILAS_VISIBLES, filas)
    for i, j in enumerate(js[ini * COLS:(ini + FILAS_VISIBLES) * COLS], ini * COLS):
        r = _rect_fila(i - ini * COLS)
        navegacion.registrar(r, j.apellido, fila='cantera', sel=i == sel, primera=i < COLS, ultima=i // COLS == filas - 1)
        _Z.zona(r, lambda i=i: _elegir(estado, i))
        _carta(screen, estado, r, j, i == sel, r.collidepoint(_Z.mouse), t)
    M.deslizador(screen, (R_LISTA.right - 7, R_LISTA.y, 7, R_LISTA.height), ini, FILAS_VISIBLES, filas, R_LISTA,
                 lambda k: estado.__setitem__('cantera_ini', k))
    _ficha(screen, estado, js[sel], t)


def _ficha(screen, estado: dict, j: Any, t: float) -> None:
    f, r, rs = VI.ficha(estado, j), R_FICHA, _rects()
    M.vineta(screen, r)
    foto = pygame.Rect(r.x + 3, r.y + 3, 112, 112)
    P.retrato(screen, estado, foto, j, _Z.quieto)
    pygame.draw.rect(screen, M.TINTA, (foto.right, r.y, 3, 115))
    x, ancho = foto.right + 14, r.right - foto.right - 28
    M.texto(screen, j.nombre_completo, (x, r.y + 22), 26, 'negrita', M.TINTA, 'midleft', ancho, 16)
    P.chip(screen, (x, r.y + 42, 50, 26), PS.puesto_de(j), j.posicion)
    otros = PS.secundarios_de(j)
    M.texto(screen, f"{j.edad} años, {j.nacionalidad or 'de por aquí'}" + (f". También {', '.join(otros)}" if otros else ""), (x + 60, r.y + 56), 17,
            'texto', M.TINTA, 'midleft', ancho - 60, 14)
    a, b = VI.rango(estado, j)
    M.texto(screen, j.overall, (x, r.y + 95), 40, 'titulo', M.TINTA, 'midleft')
    P.barra_potencial(screen, (x + 52, r.y + 84, 128, 16), j.overall, a, b, t)
    M.texto(screen, f"Puede llegar a {a}-{b}" if a != b else f"Llegará a {b}", (r.right - 12, r.y + 92), 16, 'negrita', P.AMBAR, 'midright', 130, 14)
    pygame.draw.line(screen, M.TINTA, (r.x, r.y + 116), (r.right - 1, r.y + 116), 3)
    # quién es
    y, w = r.y + 124, r.width - 28
    nombre, frase = VI.origen(f)
    ls, px = M.lineas_que_caben(f"{nombre}. {frase}", w, 17, 'texto', 2, 15)
    for ln in ls:
        M.texto(screen, ln, (r.x + 14, y), px)
        y += 21
    y = r.y + 170
    for k in f['rasgos']:
        e = M.etiqueta(screen, B.RASGOS[k][0], (r.x + 14, y), 15, M.TINTA)
        M.texto(screen, B.RASGOS[k][1], (e.right + 8, e.centery), 15, 'texto', M.GRIS, 'midleft', r.right - e.right - 20, 14)
        y += 30
    # atributos
    y = r.y + 236
    for i, (attr, corto) in enumerate((('ataque', "ATA"), ('defensa', "DEF"), ('fisico', "FÍS"), ('tecnica', "TÉC"), ('mental', "MEN"))):
        c = r.x + 14 + i * 87
        v = int(getattr(j, attr))
        suya = attr in B.FOCOS.get(f['foco'], B.FOCOS['libre'])[2]
        M.texto(screen, corto, (c, y + 8), 15, 'negrita' if suya else 'texto', P.VERDE if suya else M.GRIS, 'midleft')
        M.texto(screen, v, (c + 78, y + 8), 18, 'negrita', M.TINTA, 'midright')
        M.barra(screen, (c, y + 20, 78, 7), v * t, 99, P.VERDE if suya else M.TINTA)
    # la temporada juvenil
    y = r.y + 274
    nota = VI.nota_reciente(f)
    for i, (v, que) in enumerate(((f['pj'], "Partidos"), (f['min'], "Minutos"), (f['g'], "Goles"), (f"{nota:.1f}" if nota else "—", "Nota"),
                                  (round(f['animo']), "Ánimo"))):
        c = pygame.Rect(r.x + 14 + i * 87, y, 80, 44)
        color = (P.VERDE if f['animo'] >= 55 else P.AMBAR if f['animo'] >= 34 else M.ROJO) if que == "Ánimo" else M.TINTA
        pygame.draw.rect(screen, M.TONO, c)
        M.texto(screen, v, (c.centerx, c.y + 15), 26, 'titulo', color, 'center')
        M.texto(screen, que, (c.centerx, c.bottom - 10), 14, 'texto', M.GRIS, 'center')
    P.grafica(screen, (r.x + 14, r.y + 326, w, 106), f['evo'])
    # el plan
    m = VI.mentor_de(estado, f)
    plan = B.FOCOS[f['foco']][0] + (f" ({f['puesto']})" if f['foco'] == 'puesto' else "")
    M.texto(screen, "Plan:", (r.x + 14, r.y + 448), 16, 'texto', M.GRIS, 'midleft')
    M.texto(screen, plan, (r.x + 58, r.y + 448), 16, 'negrita', ancla='midleft', ancho=140)
    M.texto(screen, "Mentor:", (r.x + 206, r.y + 448), 16, 'texto', M.GRIS, 'midleft')
    M.texto(screen, f"{m.apellido}. {VI.texto_quimica(estado, j, f)}" if m else "nadie", (r.x + 264, r.y + 448), 16, 'negrita', ancla='midleft',
            ancho=r.right - r.x - 276, minimo=14)
    con = VI.con_contrato(estado, f)
    M.texto(screen, f"Contrato juvenil hasta la temporada {f['contrato']}" if con else "Sin contrato: en cada renovación puede irse", (r.x + 14, r.y + 474), 16,
            'negrita' if con else 'texto', P.VERDE if con else M.GRIS, 'midleft')
    confirma = estado.get('cantera_confirma') is not None
    _Z.boton(rs['subir'], "SUBIR (S)", lambda: _subir(estado), rojo=not confirma)
    _Z.boton(rs['plan'], "PLAN Y MENTOR (P)", lambda: _abrir(estado, 'plan'))
    _Z.boton(rs['prestar'], "PRESTAR (T)", lambda: _abrir(estado, 'prestamo'))
    _Z.boton(rs['contrato'], "CON CONTRATO" if con else "CONTRATO (C)", lambda: _contrato(estado), activo=not con)
    _Z.boton(rs['liberar'], "CONFIRMAR" if confirma else "LIBERAR (L)", lambda: _liberar(estado), rojo=confirma)
    if confirma:
        navegacion.registrar(rs['liberar'], forzar=True, principal=True)


# ════════════════════════════════════════════════════════════ el equipo juvenil
def _fecha_corta(d) -> str:
    from alpha_football.calendario import MESES
    return f"{d.day} {MESES[d.month - 1]}"


def _pestana_equipo(screen, estado: dict, js: list, t: float) -> None:
    v = VI.vida(estado)
    liga = v.get('liga')
    izq, der = pygame.Rect(24, 104, 600, 592), pygame.Rect(634, 104, 622, 592)
    if not liga:
        M.vineta(screen, izq.union(der))
        M.vacio(screen, izq.union(der), 'calendario', "La Liga Juvenil todavía no arranca.", "Los chicos ya están calentando en el pasillo.")
        return
    # la tabla
    M.vineta(screen, (izq.x, izq.y, izq.width, 336))
    hoy, fechas = VI._hoy(estado), LJ.fechas(estado)
    proxima = f"Próxima: {_fecha_corta(fechas[liga['ronda']])}" if liga['ronda'] < LJ.RONDAS else "Terminada"
    y = M.titulo_bloque(screen, izq, f"Liga Juvenil, fecha {liga['ronda']} de {LJ.RONDAS}", proxima)
    xs = {'#': 44, 'eq': 70, 'PJ': 372, 'G': 412, 'E': 448, 'P': 484, 'DG': 534, 'PTS': 600}
    for k in ('PJ', 'G', 'E', 'P', 'DG', 'PTS'):
        M.texto(screen, k, (xs[k], y + 15), 15, 'negrita', M.GRIS, 'midright')
    equipos = {e.nombre: e for e in estado['liga'].equipos}
    for i, (k, pts, d) in enumerate(LJ.tabla(liga)):
        fila = pygame.Rect(izq.x + 3, y + 28 + i * 33, izq.width - 6, 33)
        color, _seg = M.franja(screen, fila, i, False)
        if k == 0:
            pygame.draw.rect(screen, (221, 233, 224), fila)
            pygame.draw.rect(screen, P.VERDE, (fila.x, fila.y, 6, fila.height))
        yc, est = fila.centery, 'negrita' if k == 0 else 'texto'
        M.texto(screen, i + 1, (xs['#'], yc), 18, 'negrita', color, 'center')
        if liga['clubes'][k] in equipos:
            M.insignia(screen, equipos[liga['clubes'][k]], (xs['eq'] + 12, yc), 24)
        M.texto(screen, liga['clubes'][k], (xs['eq'] + 32, yc), 18, est, color, 'midleft', 236)
        for clave, val in (('PJ', d[0]), ('G', d[1]), ('E', d[2]), ('P', d[3]), ('DG', f"{d[4] - d[5]:+d}" if d[4] != d[5] else "0"), ('PTS', pts)):
            M.texto(screen, val, (xs[clave], yc), 18, 'negrita' if clave == 'PTS' else est, color, 'midright')
    # nuestros partidos y la última fecha
    caja = pygame.Rect(izq.x, izq.y + 346, izq.width, izq.bottom - izq.y - 346)
    M.vineta(screen, caja)
    y = M.titulo_bloque(screen, caja, "Así vamos", "Los resultados de esta temporada")
    ancho = (caja.width - 28) / LJ.RONDAS
    for i in range(LJ.RONDAS):
        c = pygame.Rect(round(caja.x + 14 + i * ancho), y + 12, round(ancho) - 4, 40)
        if i < len(liga['mios']):
            _riv, gf, gc, _casa = liga['mios'][i]
            pygame.draw.rect(screen, P.VERDE if gf > gc else M.ROJO if gf < gc else P.PIZARRA, c)
            M.texto(screen, f"{gf}-{gc}", c.center, 17, 'negrita', M.PAPEL, 'center', c.width - 2, 14)
        else:
            pygame.draw.rect(screen, M.TONO, c)
            M.texto(screen, i + 1, c.center, 15, 'texto', M.GRIS, 'center')
    y += 66
    if liga['ultima']:
        M.texto(screen, f"La fecha {liga['ronda']}", (caja.x + 14, y + 8), 17, 'negrita', ancla='midleft')
        for i, (a, b, ga, gb) in enumerate(liga['ultima']):
            yc = y + 34 + i * 27
            est = 'negrita' if 0 in (a, b) else 'texto'
            M.texto(screen, liga['clubes'][a], (caja.centerx - 46, yc), 17, est, M.TINTA, 'midright', 230)
            M.etiqueta(screen, f"{ga}-{gb}", (caja.centerx, yc), 16, M.TINTA if 0 not in (a, b) or ga == gb else P.VERDE if (ga > gb) == (a == 0) else M.ROJO, 'center')
            M.texto(screen, liga['clubes'][b], (caja.centerx + 46, yc), 17, est, M.TINTA, 'midleft', 230)
    else:
        M.texto(screen, f"La primera fecha se juega el {_fecha_corta(fechas[0])}. Hay nervios y hay sánduches.", (caja.x + 14, y + 30), 17, 'texto', M.GRIS,
                'midleft', caja.width - 28)
    # goleadores y notas
    w = (der.width - 10) // 2
    for i, (titulo, filas) in enumerate((
            ("Goleadores", [(g[0], liga['clubes'][g[1]], g[2], g[1] == 0) for g in LJ.goleadores(liga)]),
            ("Nuestras notas", [(j.nombre_completo, f"{VI.ficha(estado, j)['pj']} partidos", f"{VI.nota_reciente(VI.ficha(estado, j)):.1f}", True)
                                for j in sorted((x for x in js if VI.ficha(estado, x)['notas']), key=lambda x: -VI.nota_reciente(VI.ficha(estado, x)))[:5]]))):
        c = pygame.Rect(der.x + i * (w + 10), der.y, w, 246)
        M.vineta(screen, c)
        y = M.titulo_bloque(screen, c, titulo)
        for k, (n, sub, val, mio) in enumerate(filas):
            yc = y + 21 + k * 40
            M.texto(screen, n, (c.x + 12, yc - 9), 17, 'negrita', P.VERDE if mio and not i else M.TINTA, 'midleft', w - 70, 14)
            M.texto(screen, sub, (c.x + 12, yc + 10), 15, 'texto', M.GRIS, 'midleft', w - 70)
            M.texto(screen, val, (c.right - 14, yc + 1), 30, 'titulo', M.TINTA, 'midright')
        if not filas:
            M.texto(screen, "Todavía no hay nada que contar.", (c.centerx, c.centery + 14), 16, 'texto', M.GRIS, 'center', w - 20)
    _copa(screen, estado, pygame.Rect(der.x, der.y + 256, der.width, der.height - 256), v, js, hoy)


def _copa(screen, estado: dict, r: pygame.Rect, v: dict, js: list, hoy) -> None:
    from alpha_football.ui import figuras_tinta as F
    tor, dias = v.get('torneo'), LJ.fechas_torneo(estado)
    M.vineta(screen, r)
    falta = next((d for d in dias if d > hoy), None)
    fin = "" if tor and tor['campeon'] is not None else f"{LJ.FASES[dias.index(falta)]}: {_fecha_corta(falta)}" if falta else ""
    y = M.titulo_bloque(screen, r, "Copa de los Pelados", fin)
    if not tor:
        foto = pygame.Rect(r.x + 3, y, r.width - 6, r.bottom - y - 3)
        a = P.persona(estado, js[0]) if js else F.persona(None, estado['mi_equipo'])
        P.escena(screen, foto, 'copa', a, a, 0, _Z.quieto)
        pie = pygame.Rect(r.x + 3, r.bottom - 43, r.width - 6, 40)
        pygame.draw.rect(screen, M.PAPEL, pie)
        pygame.draw.line(screen, M.TINTA, pie.topleft, pie.topright, 3)
        M.texto(screen, "Ocho equipos, tres noches y una copa a mitad de temporada. El trofeo pesa más que varios de los chicos.", (pie.x + 12, pie.centery), 16,
                'texto', M.TINTA, 'midleft', pie.width - 24, 14)
        return
    ancho = (r.width - 28) // 3
    equipos = {e.nombre: e for e in estado['liga'].equipos}
    alto = r.bottom - 58 - y - 26
    for fase in range(3):
        x = r.x + 14 + fase * ancho
        M.texto(screen, LJ.FASES[fase], (x + ancho // 2 - 6, y + 15), 16, 'negrita', M.GRIS, 'center')
        cuantos = 4 >> fase
        llaves = tor['llaves'][fase] if fase < len(tor['llaves']) else []
        for k in range(cuantos):
            c = pygame.Rect(x, 0, ancho - 12, 50)
            c.centery = round(y + 26 + alto * (k + .5) / cuantos)
            ll = llaves[k] if k < len(llaves) else None
            pygame.draw.rect(screen, M.PAPEL if ll else M.TONO, c)
            if ll and 0 in ll[:2]:
                pygame.draw.rect(screen, (221, 233, 224), c)
            for n in range(2 if ll else 0):
                club, gana, yc = tor['clubes'][ll[n]], ll[4] == ll[n], c.y + 13 + n * 24
                if club in equipos:
                    M.insignia(screen, equipos[club], (c.x + 15, yc), 20)
                M.texto(screen, club, (c.x + 30, yc), 16, 'negrita' if gana else 'texto', M.TINTA if gana else M.GRIS, 'midleft', c.width - 62, 14)
                M.texto(screen, f"{ll[2 + n]}" + ("*" if gana and ll[2] == ll[3] else ""), (c.right - 8, yc), 17, 'negrita', M.TINTA if gana else M.GRIS, 'midright')
            pygame.draw.rect(screen, P.VERDE if ll and 0 in ll[:2] else M.TINTA, c, 3 if ll and 0 in ll[:2] else 2)
    texto = (f"Campeón: {tor['clubes'][tor['campeon']]}" if tor['campeon'] is not None else "Seguimos vivos" if 0 in tor['vivos'] else "Ya nos fuimos a casa")
    M.texto(screen, texto + ("  (* por penales)" if any(x[2] == x[3] for f in tor['llaves'] for x in f) else ""), (r.x + 14, r.bottom - 28), 17, 'negrita',
            P.VERDE if tor['campeon'] == 0 else M.TINTA, 'midleft', r.width - 270, 14)
    if tor.get('guion'):
        nombre = {0: "CUARTOS", 1: "SEMIFINAL", 2: "FINAL"}[tor['guion_fase']]
        _Z.boton((r.right - 236, r.bottom - 49, 222, 38), f"VER {'LA' if tor['guion_fase'] else 'LOS'} {nombre} (V)", lambda: _abrir(estado, 'partido'),
                 rojo=not tor.get('visto'))


# ════════════════════════════════════════════════════════════ la captación
ESCENA_ZONA = {'barrio': 'barrio', 'region': 'bus', 'extranjero': 'avion'}
LINEAS = (('', "Lo que haya"), ('POR', "Arquero"), ('DEF', "Defensa"), ('MED', "Volante"), ('DEL', "Delantero"))


def _pestana_captacion(screen, estado: dict, js: list, t: float) -> None:
    from alpha_football.ciudad import dinero
    from alpha_football.ui import figuras_tinta as F
    cap = (VI.vida(estado) or {}).get('captacion')
    todo = pygame.Rect(24, 104, 1232, 592)
    a = P.persona(estado, js[0]) if js else F.persona(None, estado['mi_equipo'])
    b, calle = P.persona(estado, js[-1]) if js else a, P.persona(estado, js[0], True) if js else a
    if cap and cap['estado'] == 'prueba':
        return _dia_de_pruebas(screen, estado, cap, todo)
    if cap:
        M.vineta(screen, todo)
        foto = pygame.Rect(todo.x + 3, todo.y + 3, 720, todo.height - 6)
        P.escena(screen, foto, ESCENA_ZONA[cap['zona']] if cap['estado'] == 'buscando' else 'entreno', a, b, 0, _Z.quieto)
        pygame.draw.line(screen, M.TINTA, foto.topright, foto.bottomright, 3)
        x, w = foto.right + 26, todo.right - foto.right - 50
        if cap['estado'] == 'buscando':
            from datetime import date
            faltan = max(0, (date.fromisoformat(cap['dia']) - VI._hoy(estado)).days)
            M.texto(screen, "Los ojeadores andan por fuera", (x, todo.y + 60), 34, 'titulo', M.TINTA, 'midleft', w)
            M.texto(screen, faltan, (x, todo.y + 160), 130, 'titulo', M.ROJO, 'midleft')
            M.texto(screen, "día para la prueba" if faltan == 1 else "días para la prueba", (x, todo.y + 240), 22, 'negrita', ancla='midleft')
            M.parrafo(screen, f"Buscan en {B.ZONAS[cap['zona']][0].lower()}: {dict(LINEAS)[cap['linea']].lower()}. Traerán {VI.PROSPECTOS} chicos y hay "
                      f"cupo para {VI.ELIGES}. Sigue jugando: el aviso llega por correo.", (x, todo.y + 276, w, 160), 19)
        else:
            chicos = [p[0] for p in VI.prospectos(estado)]
            M.texto(screen, "La prueba ya pasó", (x, todo.y + 60), 34, 'titulo', M.TINTA, 'midleft', w)
            M.parrafo(screen, "Se quedaron estos. Los demás se llevaron un sánduche y una historia. La próxima salida es la otra temporada.",
                      (x, todo.y + 96, w, 100), 19)
            for i, k in enumerate(cap['elegidos'][:VI.ELIGES]):
                j, c = chicos[k], pygame.Rect(x, todo.y + 216 + i * 140, 120, 120)
                P.retrato(screen, estado, c, j, _Z.quieto)
                pygame.draw.rect(screen, M.TINTA, c, 3)
                M.texto(screen, j.nombre_completo, (c.right + 16, c.y + 34), 22, 'negrita', M.TINTA, 'midleft', w - 140, 15)
                P.chip(screen, (c.right + 16, c.y + 56, 50, 26), PS.puesto_de(j), j.posicion)
                M.texto(screen, f"{j.edad} años", (c.right + 78, c.y + 69), 18, 'texto', ancla='midleft')
        return
    zona, linea = estado.setdefault('cantera_zona', 'barrio'), estado.setdefault('cantera_linea', '')
    w = (todo.width - 24) // 3
    for i, (k, (nombre, que, frac)) in enumerate(B.ZONAS.items()):
        c = pygame.Rect(todo.x + i * (w + 12), todo.y, w, 466)
        foto = pygame.Rect(c.x + 3, c.y + 3, w - 6, 334)
        elegida = k == zona
        pygame.draw.rect(screen, M.PAPEL if elegida or not c.collidepoint(_Z.mouse) else (240, 240, 240), c)
        P.escena(screen, foto, ESCENA_ZONA[k], calle if k == 'barrio' else a, b, 0, _Z.quieto)
        pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, (c.x, foto.bottom, w, 44))
        M.texto(screen, nombre, (c.x + 16, foto.bottom + 23), 30, 'titulo', M.PAPEL, 'midleft')
        M.texto(screen, dinero(VI.precio(estado, frac)), (c.right - 16, foto.bottom + 23), 26, 'titulo', M.PAPEL, 'midright')
        M.parrafo(screen, que, (c.x + 16, foto.bottom + 56, w - 32, 70), 19)
        pygame.draw.rect(screen, M.ROJO if elegida else M.TINTA, c, 5 if elegida else 3)
        navegacion.registrar(c, nombre)
        _Z.zona(c, lambda k=k: estado.__setitem__('cantera_zona', k))
    y = todo.y + 482
    M.texto(screen, "Qué puesto buscas", (todo.x, y + 21), 19, 'negrita', ancla='midleft')
    for i, (k, nombre) in enumerate(LINEAS):
        _Z.boton((todo.x + 160 + i * 138, y, 130, 42), nombre, lambda k=k: estado.__setitem__('cantera_linea', k), marcado=k == linea)
    ok, motivo = VI.puede_buscar(estado, zona)
    _Z.boton((todo.right - 330, y, 330, 48), "MANDAR A LOS OJEADORES", lambda: _buscar(estado), rojo=True, activo=ok, px=20)
    M.texto(screen, motivo or f"En {VI.DIAS_PRUEBA} días llegan {VI.PROSPECTOS} chicos a una prueba y eliges {VI.ELIGES}. Una salida por temporada; mejores Ojeadores, "
            "menos ojo de tuerto.", (todo.x, y + 78), 18, 'negrita' if motivo else 'texto', M.ROJO if motivo else M.GRIS, 'midleft', todo.width)


def _dia_de_pruebas(screen, estado: dict, cap: dict, r: pygame.Rect) -> None:
    marcados = estado.setdefault('cantera_marcados', [])
    chicos = VI.prospectos(estado)
    w, h = (r.width - 24) // 3, 256
    for i, (j, frase, hoy) in enumerate(chicos):
        c = pygame.Rect(r.x + i % 3 * (w + 12), r.y + i // 3 * (h + 12), w, h)
        va = i in marcados
        pygame.draw.rect(screen, (221, 233, 224) if va else (240, 240, 240) if c.collidepoint(_Z.mouse) else M.PAPEL, c)
        foto = pygame.Rect(c.x + 3, c.y + 3, 150, 172)
        P.retrato(screen, estado, foto, j, _Z.quieto, True)
        pygame.draw.line(screen, M.TINTA, (c.x, foto.bottom), (c.right - 1, foto.bottom), 3)
        x = foto.right + 14
        ls = M.lineas(j.nombre_completo, c.right - x - 10, 21, 'negrita', 2)
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (x, c.y + 14 + k * 25), 21, 'negrita', ancho=c.right - x - 10)
        P.chip(screen, (x, c.y + 72, 50, 26), PS.puesto_de(j), j.posicion)
        M.texto(screen, f"{j.edad} años", (x + 62, c.y + 85), 18, 'texto', ancla='midleft')
        M.texto(screen, j.nacionalidad, (x, c.y + 114), 17, 'texto', M.GRIS, 'midleft', c.right - x - 10)
        M.texto(screen, f"Hoy juega para {hoy[0]}-{hoy[1]}", (x, c.y + 146), 18, 'negrita', ancla='midleft', ancho=c.right - x - 10)
        ls, px = M.lineas_que_caben(f"«{frase}»", w - 28 - (100 if va else 0), 20, 'texto', 2, 15)
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (c.x + 14, (foto.bottom + c.bottom) // 2 + round((k - (len(ls) - 1) / 2) * 27)), px, ancla='midleft')
        pygame.draw.rect(screen, P.VERDE if va else M.TINTA, c, 5 if va else 3)
        if va:
            M.etiqueta(screen, "SE QUEDA", (c.right - 5, c.bottom - 5), 16, P.VERDE, 'bottomright')
        navegacion.registrar(c, j.apellido, principal=i == 0)
        _Z.zona(c, lambda i=i: _marcar(estado, i))
    M.texto(screen, f"Hay {VI.ELIGES} cupos. El ojeador dice lo que vio, no lo que va a pasar.", (r.x, r.bottom - 24), 18, 'texto', M.GRIS, 'midleft', 800)
    _Z.boton((r.right - 330, r.bottom - 46, 330, 46), f"SE QUEDAN {len(marcados)} DE {VI.ELIGES}" if marcados else "ELIGE A UNO O A DOS", lambda: _quedarse(estado),
             rojo=True, activo=bool(marcados), px=20)


# ════════════════════════════════════════════════════════════ de la casa
COMO = {'subio': ("Subió", P.VERDE), 'vendido': ("Vendido", P.AZUL), 'se_fue': ("Se fue", P.PIZARRA), 'liberado': ("Liberado", P.PIZARRA)}


def _pestana_casa(screen, estado: dict, js: list, t: float) -> None:
    from alpha_football.ciudad import dinero
    todos, res = VI.de_la_casa(estado), VI.resumen_casa(estado)
    izq, der = pygame.Rect(24, 104, 792, 592), pygame.Rect(826, 104, 430, 592)
    M.vineta(screen, izq)
    M.vineta(screen, der)
    y = M.titulo_bloque(screen, izq, "Los que salieron de aquí", f"{res['subieron']} al primer equipo" + (f", {dinero(res['plata'])} en ventas" if res['plata'] else ""))
    if not todos:
        M.vacio(screen, izq, 'copa', "Todavía no ha salido nadie de esta casa.", "Sube a un chico y empieza la historia.")
        M.vacio(screen, der, 'dormido', "El álbum está en blanco.")
        return
    sel = estado['cantera_casa_sel'] = max(0, min(int(estado.get('cantera_casa_sel', 0) or 0), len(todos) - 1))
    ini = rueda.seguir(estado, 'cantera_casa_ini', sel, FILAS_CASA, len(todos))
    M.encabezados(screen, (izq.x, y, izq.width, 28), [("QUIÉN", izq.x + 72, 'midleft'), ("DÓNDE ANDA", izq.x + 330, 'midleft'),
                                                     ("SALIÓ", izq.x + 656, 'center'), ("HOY", izq.x + 734, 'center')])
    y += 30
    for i, x in enumerate(todos[ini:ini + FILAS_CASA], ini):
        fila = pygame.Rect(izq.x + 3, y + (i - ini) * H_CASA, izq.width - 16, H_CASA - 2)
        navegacion.fila(fila, 'casa', i, sel, len(todos))
        _Z.zona(fila, lambda i=i: estado.__setitem__('cantera_casa_sel', i))
        color, seg = M.franja(screen, fila, i, i == sel, fila.collidepoint(_Z.mouse))
        P.chip(screen, (fila.x + 14, fila.centery - 13, 46, 26), x['pos'], x['linea'])
        M.texto(screen, f"{x['nombre']} {x['apellido']}", (izq.x + 72, fila.centery - 11), 19, 'negrita', color, 'midleft', 244, 14)
        M.texto(screen, f"{COMO[x['como']][0]} en la temporada {x['t']}", (izq.x + 72, fila.centery + 13), 15, 'texto', seg, 'midleft', 244)
        M.texto(screen, x['donde'], (izq.x + 330, fila.centery - 11), 18, 'negrita', color, 'midleft', 280, 14)
        M.texto(screen, x['como_va'], (izq.x + 330, fila.centery + 13), 15, 'texto', seg, 'midleft', 280, 14)
        M.texto(screen, x['media'], (izq.x + 656, fila.centery + 1), 26, 'titulo', seg, 'center')
        M.texto(screen, x['hoy'] or "—", (izq.x + 734, fila.centery + 1), 32, 'titulo', color, 'center')
    M.deslizador(screen, (izq.right - 11, y, 7, FILAS_CASA * H_CASA), ini, FILAS_CASA, len(todos), izq, lambda n: estado.__setitem__('cantera_casa_ini', n))
    x = todos[sel]
    j = x['j']
    foto = pygame.Rect(der.x + 3, der.y + 3, der.width - 6, 210)
    from types import SimpleNamespace
    from alpha_football.ui import figuras_tinta as F
    club = next((e for e in (estado['liga'].equipos if j else []) if e.nombre == x['club']), estado['mi_equipo'])
    p = F.persona(j or SimpleNamespace(id=x['id'], nombre_completo=f"{x['nombre']} {x['apellido']}", dorsal='', posicion=x['linea'], nacionalidad=x['nac'],
                                       edad=x['edad']), club)
    if j is None:
        p = F.Persona(p.rasgos, dict(P.HE.ROPA_CALLE), '', p.nombre, '', (p.clave[0], 'calle'))
    nombre = 'solo' if j is None else 'salida'
    P.escena(screen, foto, nombre, p, p, 0, _Z.quieto)
    pygame.draw.line(screen, M.TINTA, (der.x, foto.bottom), (der.right - 1, foto.bottom), 3)
    M.etiqueta(screen, COMO[x['como']][0], (foto.x + 8, foto.y + 8), 16, COMO[x['como']][1])
    y, w = foto.bottom + 26, der.width - 32
    M.texto(screen, f"{x['nombre']} {x['apellido']}", (der.x + 16, y), 25, 'negrita', M.TINTA, 'midleft', w, 16)
    M.texto(screen, x['donde'], (der.x + 16, y + 30), 19, 'negrita', COMO[x['como']][1], 'midleft', w)
    yt = y + 46
    for t_, color in ((x.get('frase', ''), M.GRIS), (x['como_va'], M.TINTA)):
        for ln in M.lineas_que_caben(t_, w, 17, 'texto', 2, 15)[0] if t_ else ():
            M.texto(screen, ln, (der.x + 16, yt), 17, 'texto', color, ancho=w)
            yt += 23
        yt += 4
    for i, (v, que) in enumerate(((x['media'], "Al salir"), (x['hoy'] or "—", "Hoy"), (x['pj'], "Partidos"), (x['g'], "Goles"))):
        c = pygame.Rect(der.x + 16 + i * (w + 8) // 4, y + 152, (w - 24) // 4, 58)
        pygame.draw.rect(screen, M.TONO, c)
        M.texto(screen, v, (c.centerx, c.y + 21), 32, 'titulo', M.TINTA, 'center')
        M.texto(screen, que, (c.centerx, c.bottom - 11), 14, 'texto', M.GRIS, 'center')
    y += 232
    tit = res['titulos']
    M.texto(screen, "Copas de los juveniles", (der.x + 16, y), 17, 'negrita', ancla='midleft')
    M.texto(screen, ", ".join(f"{c} (T{a})" for a, c in tit[-3:][::-1]) if tit else "Ninguna. Hay un estante limpiecito esperando.", (der.x + 16, y + 24), 16, 'texto',
            P.AMBAR if tit else M.GRIS, 'midleft', w, 14)
    if x['debut']:
        _Z.boton((der.x + 16, der.bottom - 56, w, 42), "VER SU DEBUT (V)", lambda: _ver_debut(estado, x['debut']), rojo=True)


DIBUJAR = {'chicos': _pestana_chicos, 'equipo': _pestana_equipo, 'captacion': _pestana_captacion, 'casa': _pestana_casa}


# ════════════════════════════════════════════════════════════ el cuadro
def _teclas(estado: dict, k: int, tab: str) -> Optional[str]:
    if estado.get('cantera_ventana'):
        return W.tecla(estado, k)
    if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
        if estado.get('cantera_confirma') is None:
            return _salir(estado)
        estado['cantera_confirma'] = None
        estado.pop('cantera_msg', None)
    elif k == pygame.K_TAB:
        claves = [c for c, _t in PESTANAS]
        paso = -1 if pygame.key.get_mods() & pygame.KMOD_SHIFT else 1
        _ir(estado, claves[(claves.index(tab) + paso) % len(claves)])
    elif k == pygame.K_d:
        _abrir(estado, 'decision')
    elif tab == 'chicos':
        n, sel = len(K.cantera(estado)), int(estado.get('cantera_sel', 0) or 0)
        if k == pygame.K_UP and sel >= COLS:
            _elegir(estado, sel - COLS)
        elif k == pygame.K_DOWN and sel // COLS < (n - 1) // COLS:
            _elegir(estado, min(n - 1, sel + COLS))
        elif k == pygame.K_s:
            _subir(estado)
        elif k == pygame.K_l or (k == pygame.K_RETURN and estado.get('cantera_confirma') is not None):
            _liberar(estado)
        elif k == pygame.K_c:
            _contrato(estado)
        elif k in (pygame.K_p, pygame.K_t):
            _abrir(estado, 'plan' if k == pygame.K_p else 'prestamo')
    elif tab == 'casa':
        todos = VI.de_la_casa(estado)
        sel = int(estado.get('cantera_casa_sel', 0) or 0)
        if k in (pygame.K_UP, pygame.K_DOWN):
            estado['cantera_casa_sel'] = max(0, min(len(todos) - 1, sel + (1 if k == pygame.K_DOWN else -1)))
        elif k == pygame.K_v and todos and todos[sel]['debut']:
            return _ver_debut(estado, todos[sel]['debut'])
    elif tab == 'equipo' and k == pygame.K_v:
        _abrir(estado, 'partido')
    return None


def _fundido(screen, estado: dict, clave: tuple) -> None:
    """Al cambiar de pestaña o abrir una ventana, lo anterior se desvanece encima."""
    if _VISTA['antes'] is None:
        return
    t = (pygame.time.get_ticks() - _VISTA['desde']) / MS_CAMBIO
    if t >= 1 or _Z.quieto:
        _VISTA['antes'] = None
        return
    _VISTA['antes'].set_alpha(round(255 * (1 - P.suave(t))))
    screen.blit(_VISTA['antes'], (0, 0))


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        tab = estado.setdefault('cantera_tab', 'chicos')
        for ev in pygame.event.get():
            destino = None
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if not estado.get('cantera_ventana') and pygame.Rect(M.R_VOLVER).collidepoint(ev.pos):
                    return _salir(estado)
                destino = _Z.pulsar(ev.pos)
            elif ev.type == pygame.KEYDOWN:
                destino = _teclas(estado, ev.key, tab)
            if isinstance(destino, str):
                return destino
            tab = estado['cantera_tab']

        js = ordenar(K.cantera(estado))
        estado['cantera_sel'] = max(0, min(int(estado.get('cantera_sel', 0) or 0), len(js) - 1))
        estado.setdefault('cantera_confirma', None)
        ventana, ahora = estado.get('cantera_ventana'), pygame.time.get_ticks()
        clave = (id(estado), tab, (ventana or {}).get('tipo'), bool((ventana or {}).get('fin')))
        if _VISTA['clave'] != clave:
            misma = _VISTA['clave'] is not None and _VISTA['clave'][0] == clave[0] and ahora - _VISTA.get('visto', 0) < 400
            _VISTA.update(antes=screen.copy() if misma else None, desde=ahora, tab_desde=ahora if not misma or _VISTA['clave'][1] != tab else _VISTA['tab_desde'],
                          clave=clave)
        _VISTA['visto'] = ahora
        _Z.lista, _Z.screen, _Z.mouse, _Z.quieto = [], screen, pygame.mouse.get_pos() if not ventana else (-1, -1), not estado.get('animaciones', True)
        t = 1.0 if _Z.quieto else P.frena((ahora - _VISTA['tab_desde']) / P.MS_BARRA)

        draw_gradient_bg(screen)
        M.cabecera(screen, "Cantera", _Z.mouse, f"{len(js)} canteranos  ·  Próximo informe: {K.proximo_informe(estado)}", estado.get('mi_equipo'),
                   pygame.Rect(M.R_VOLVER))
        M.pestanas(screen, [(k, n, rect_pestana(i)) for i, (k, n) in enumerate(PESTANAS)], tab, _Z.mouse, grupo='cantera')
        for i, (k, _n) in enumerate(PESTANAS):
            _Z.zona(rect_pestana(i), lambda k=k: _ir(estado, k))
        esperan = VI.sucesos(estado)
        if (VI.vida(estado).get('captacion') or {}).get('estado') == 'prueba':
            M.punto(screen, (rect_pestana(2).right - 8, rect_pestana(2).y + 4), VI.ELIGES)
        fin = _rects()['decidir'].x - 14 if esperan else 1256
        msg = estado.get('cantera_msg') or ("" if esperan else "Todo tranquilo por aquí. Sospechosamente tranquilo.")
        if esperan and not estado.get('cantera_msg'):
            msg = VI.textos(estado, esperan[0])['titulo']
        ls, px = M.lineas_que_caben(msg, fin - 662, 18, 'negrita' if estado.get('cantera_msg') else 'texto', 2, 14)
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (662, 79 + (k - (len(ls) - 1) / 2) * 18), px, 'negrita' if estado.get('cantera_msg') else 'texto',
                    M.ROJO if estado.get('cantera_msg') and estado.get('cantera_malo') else M.TINTA if estado.get('cantera_msg') else M.GRIS, 'midleft')
        if esperan:
            _Z.boton(_rects()['decidir'], f"DECIDIR (D) · {len(esperan)}", lambda: _abrir(estado, 'decision'), rojo=estado.get('cantera_confirma') is None)
        DIBUJAR[tab](screen, estado, js, t)
        if ventana:
            _Z.lista, _Z.mouse = [], pygame.mouse.get_pos()
            W.dibujar(screen, estado, _Z)
        _fundido(screen, estado, clave)
        return None
    except Exception as e:
        logger.error(f"Error en cantera_screen: {e}", exc_info=True)
        return _salir(estado)
