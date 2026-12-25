# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Historial de pases (Pygame)
v2.7.0: GENERAL (todos los pases de las 10 ligas, incluidos los tuyos) y PROPIO (tus
compras y ventas), del más reciente al más viejo, con scroll.
v4.4.0: clic en el título de una columna ordena por ella (otro clic invierte el orden).
"""
from __future__ import annotations

from alpha_football.ui import manga as M, mercado_comun as MC, navegacion
import logging
from typing import Optional
import pygame

try:
    from alpha_football.ui.theme import (
        SCREEN_W, SCREEN_H, COLORS, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
    )
except Exception:
    SCREEN_W, SCREEN_H = 1280, 720
    COLORS = {'bg': (10, 14, 26), 'verde': (0, 255, 136), 'dorado': (255, 215, 0),
              'rojo': (255, 68, 68), 'azul': (0, 191, 255), 'blanco': (255, 255, 255), 'panel': (20, 26, 46)}
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=8)
    def draw_button(screen, rect, text, hover): pygame.draw.rect(screen, (20, 26, 46), rect, border_radius=6); return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

from alpha_football import negociacion as N

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(24, 262, 1232, 434)      # v3.6.0: termina en y=696 (barra de atajos)
FILA_Y0 = 294
FILAS_VISIBLES = 8                                          # v0.4.18.0: 8 por página (antes según la altura del panel)
FILA_H = (R_LISTA.bottom - 6 - FILA_Y0) // FILAS_VISIBLES
R_CARAS = [pygame.Rect(24 + i * 310, 148, 302, 106) for i in range(3)]   # los tres pases más caros
R_NETO = pygame.Rect(954, 148, 302, 106)
COLUMNAS = [("CUÁNDO", 40), ("JUGADOR", 226), ("POS", 464), ("MED", 524), ("DE", 604),
            ("A", 866), ("MONTO", 1150)]                    # v0.4.18.0: más aire, la fecha ocupa dos líneas
CLAVES = ['cuando', 'jugador', 'posicion', 'media', 'de', 'a', 'monto']   # v4.4.0: campo de cada columna
NUMERICAS = ('cuando', 'media', 'monto')


def _rect_columna(i: int) -> pygame.Rect:
    x = COLUMNAS[i][1]
    fin = COLUMNAS[i + 1][1] - 8 if i + 1 < len(COLUMNAS) else R_LISTA.right - 8
    return pygame.Rect(x - 4, R_LISTA.y + 4, fin - x, 30)


def ordenar(pases: list, clave: str, desc: bool) -> list:
    """v4.4.0: `pases` viene del más reciente al más viejo (N.historial); estable ante empates."""
    if clave == 'cuando':
        return list(pases) if desc else list(reversed(pases))
    if clave in NUMERICAS:
        return sorted(pases, key=lambda h: int(h.get(clave, 0) or 0), reverse=desc)
    return sorted(pases, key=lambda h: str(h.get(clave, '') or '').lower(), reverse=desc)


def texto_cuando(h: dict) -> tuple:
    """v0.4.18.0: ('sáb 19 sep 2026', 'T1 · J20') con la fecha real del pase. Un registro anterior a
    v0.4.18.0 (o con la fecha dañada) no la tiene: respalda con ('T1 J20', '')."""
    temporada, jornada = h.get('temporada', '?'), h.get('jornada', '?')
    fecha = h.get('fecha')
    if fecha:
        try:
            from datetime import date
            from alpha_football import calendario as CAL
            return CAL.texto_fecha(date.fromisoformat(str(fecha))), f"T{temporada} · J{jornada}"
        except (ValueError, TypeError) as e:
            logger.error(f"Fecha dañada en el historial de pases ({fecha!r}): {e}")
    return f"T{temporada} J{jornada}", ""


def _rects() -> dict:
    return {'general': pygame.Rect(24, 104, 130, 36), 'propio': pygame.Rect(160, 104, 130, 36),
            'club': pygame.Rect(306, 104, 300, 36), 'liga': pygame.Rect(616, 104, 210, 36),
            'ventana': pygame.Rect(836, 104, 230, 36), 'limpiar': pygame.Rect(1076, 104, 180, 36),
            'volver': pygame.Rect(M.R_VOLVER)}


def _ligas_de_clubes(estado: dict) -> dict:
    """{club: etiqueta de su liga}. Los pases guardan el club, no la liga."""
    r = {}
    for clave, division in (('primera_division', 1), ('segunda_division', 2)):
        for tipo, liga in (estado.get(clave) or {}).items():
            for eq in getattr(liga, 'equipos', []) or []:
                r[eq.nombre] = N.etiqueta_liga(tipo, getattr(liga, 'division', division) or division)
    return r


def ventana_de(estado: dict, h: dict) -> str:
    """'T1 inicio' o 'T1 invierno' según la fecha del pase (o la jornada, en los registros viejos)."""
    t = int(h.get('temporada', 1) or 1)
    try:
        from datetime import date
        from alpha_football import temporada as T
        d = date.fromisoformat(str(h.get('fecha')))
        return f"T{t} {'inicio' if d < T.ventanas(estado, t)['invierno'][0] else 'invierno'}"
    except (ValueError, TypeError, KeyError):
        jornadas = int(getattr(estado.get('liga'), 'num_jornadas', 22) or 22)
        return f"T{t} {'inicio' if int(h.get('jornada', 1) or 1) <= jornadas // 3 else 'invierno'}"


def balance(pases: list, mi_nombre: str) -> tuple:
    """(gastado, ingresado) en los pases de tu club."""
    gastado = sum(int(h.get('monto', 0) or 0) for h in pases if h.get('a') == mi_nombre)
    ingresado = sum(int(h.get('monto', 0) or 0) for h in pases if h.get('de') == mi_nombre)
    return gastado, ingresado


def _datos(estado: dict, tab: str, club: str, liga: str, ventana: str, orden: tuple) -> dict:
    """Lista filtrada y ordenada, los tres más caros, tu balance y las opciones de los filtros. Solo se rehace
    si cambia el historial o un filtro."""
    hist = (estado.get('datos_carrera') or {}).get('historial_pases') or []
    firma = (id(estado.get('mi_equipo')), estado.get('temporada'), id(hist), len(hist), id(hist[-1]) if hist else 0)
    base = estado.get('_hist_base')
    if not base or base[0] != firma:
        ligas = _ligas_de_clubes(estado)
        todos = N.historial(estado, propio=None)
        base = estado['_hist_base'] = (firma, todos, ligas, {id(h): ventana_de(estado, h) for h in todos})
        estado.pop('_hist_vista', None)
    _f, todos, ligas, ventanas = base
    clave = (firma, tab, club, liga, ventana, orden)
    vista = estado.get('_hist_vista')
    if vista and vista['clave'] == clave:
        return vista
    mi_nombre = getattr(estado.get('mi_equipo'), 'nombre', '')
    texto = N._sin_tildes(club).strip()
    pases = [h for h in (N.historial(estado, propio=True) if tab == 'propio' else todos)
             if (not texto or texto in N._sin_tildes(h.get('de', '')) or texto in N._sin_tildes(h.get('a', '')))
             and (liga == 'Todas' or liga in (ligas.get(h.get('de')), ligas.get(h.get('a'))))
             and (ventana == 'Todas' or ventana_de(estado, h) == ventana)]
    mios = [h for h in todos if h.get('propio') and (ventana == 'Todas' or ventanas.get(id(h)) == ventana)]
    vista = estado['_hist_vista'] = {
        'clave': clave, 'pases': ordenar(pases, *orden),
        'caros': sorted((h for h in pases if int(h.get('monto', 0) or 0) > 0), key=lambda h: -int(h['monto']))[:3],
        'balance': balance(mios, mi_nombre),
        'ligas': ['Todas'] + sorted(set(ligas.values())),
        'ventanas': ['Todas'] + list(dict.fromkeys(ventanas[id(h)] for h in todos)),
        'equipos': {e.nombre: e for liga_ in list((estado.get('primera_division') or {}).values())
                    + list((estado.get('segunda_division') or {}).values())
                    for e in getattr(liga_, 'equipos', []) or []},
    }
    return vista


def _dibujar_caros(screen, estado: dict, v: dict, mi_nombre: str) -> None:
    if not v['caros']:
        todo = R_CARAS[0].union(R_CARAS[-1])
        M.vineta(screen, todo, con_trama=True)
        M.texto(screen, "Nadie soltó la billetera.", todo.center, 30, 'titulo', ancla='center')
    for h, r, i in zip(v['caros'], R_CARAS, range(3)):
        M.vineta(screen, r)
        mio = mi_nombre in (h.get('de'), h.get('a'))
        cab = pygame.Rect(r.x, r.y, r.width, 30)
        pygame.draw.rect(screen, M.TINTA, cab)
        M.texto(screen, f"{i + 1}º más caro" + (", tuyo" if mio else ""), (r.x + 12, cab.centery), 16, 'negrita',
                M.PAPEL, 'midleft', r.width - 24)
        d = M.texto(screen, MC.M_dinero(h.get('monto')), (r.right - 12, r.y + 54), 36, 'titulo', ancla='midright')
        M.texto(screen, h.get('jugador', ''), (r.x + 12, r.y + 52), 20, 'negrita', ancla='midleft',
                ancho=d.x - r.x - 20)
        x = r.x + 12
        for nombre, flecha in ((h.get('de', ''), True), (h.get('a', ''), False)):
            eq = v['equipos'].get(nombre)
            if eq is not None:
                M.insignia(screen, eq, (x + 11, r.y + 84), 24)
                x += 26
            x = M.texto(screen, nombre, (x, r.y + 84), 16, 'texto', M.GRIS, 'midleft', 100).right + 6
            if flecha:
                x = M.texto(screen, "→", (x, r.y + 84), 16, 'negrita', ancla='midleft').right + 6

    gastado, ingresado = v['balance']
    neto = gastado - ingresado
    M.vineta(screen, R_NETO, M.TONO)
    M.texto(screen, "Tu gasto neto" if neto >= 0 else "Tu ganancia neta", (R_NETO.x + 14, R_NETO.y + 18), 17,
            'negrita', ancla='midleft')
    M.texto(screen, MC.M_dinero(abs(neto)), (R_NETO.x + 14, R_NETO.y + 52), 42, 'titulo', ancla='midleft',
            ancho=R_NETO.width - 28)
    M.texto(screen, f"Gastaste {MC.M_dinero(gastado)}, cobraste {MC.M_dinero(ingresado)}",
            (R_NETO.x + 14, R_NETO.y + 86), 16, ancla='midleft', ancho=R_NETO.width - 28)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        tab = estado.get('hist_pases_tab') if estado.get('hist_pases_tab') in ('general', 'propio') else 'general'
        orden_col, orden_desc = estado.get('hist_pases_orden') or ('cuando', True)
        scroll = int(estado.get('hist_pases_scroll', 0) or 0)
        f = estado.setdefault('hist', {'club': '', 'liga': 'Todas', 'ventana': 'Todas', 'texto_activo': False})
        rects = _rects()
        mouse_pos = pygame.mouse.get_pos()
        v = _datos(estado, tab, f['club'], f['liga'], f['ventana'], (orden_col, orden_desc))
        destino, eventos = MC.atender(estado, 'historial_pases_screen', list(pygame.event.get()))
        if destino:
            return destino

        def ciclar(clave, opciones):
            actual = opciones.index(f[clave]) if f[clave] in opciones else 0
            f[clave] = opciones[(actual + 1) % len(opciones)]

        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    f['texto_activo'] = rects['club'].collidepoint(ev.pos)
                    if rects['volver'].collidepoint(ev.pos):
                        estado['texto_activo'] = False
                        return 'league_screen'
                    for t in ('general', 'propio'):
                        if rects[t].collidepoint(ev.pos) and t != tab:
                            tab, scroll = t, 0
                    for clave, opciones in (('liga', v['ligas']), ('ventana', v['ventanas'])):
                        if rects[clave].collidepoint(ev.pos):
                            ciclar(clave, opciones)
                            scroll = 0
                    if rects['limpiar'].collidepoint(ev.pos):
                        f.update(club='', liga='Todas', ventana='Todas')
                        scroll = 0
                    for i, k in enumerate(CLAVES):      # v4.4.0: ordenar por columna
                        if _rect_columna(i).collidepoint(ev.pos):
                            orden_desc = (not orden_desc) if k == orden_col else (k in NUMERICAS)
                            orden_col, scroll = k, 0
                elif ev.button in (4, 5):
                    scroll += -3 if ev.button == 4 else 3
            elif ev.type == pygame.KEYDOWN:
                if f['texto_activo']:
                    if ev.key == pygame.K_BACKSPACE:
                        f['club'] = f['club'][:-1]
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        f['texto_activo'] = False
                    elif ev.unicode and ev.unicode.isprintable() and len(f['club']) < 24:
                        f['club'] += ev.unicode
                    scroll = 0
                    continue
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    tab, scroll = ('propio' if tab == 'general' else 'general'), 0
                elif ev.key == pygame.K_UP:
                    scroll -= 1
                elif ev.key == pygame.K_DOWN:
                    scroll += 1
                elif ev.key == pygame.K_PAGEUP:
                    scroll -= FILAS_VISIBLES
                elif ev.key == pygame.K_PAGEDOWN:
                    scroll += FILAS_VISIBLES

        estado['texto_activo'] = bool(f['texto_activo'])
        v = _datos(estado, tab, f['club'], f['liga'], f['ventana'], (orden_col, orden_desc))
        pases = v['pases']
        scroll = max(0, min(scroll, max(0, len(pases) - FILAS_VISIBLES)))
        estado['hist_pases_tab'], estado['hist_pases_scroll'] = tab, scroll
        estado['hist_pases_orden'] = (orden_col, orden_desc)

        draw_gradient_bg(screen)
        mi = estado.get('mi_equipo')
        mi_nombre = getattr(mi, 'nombre', '')
        MC.cabecera(screen, estado, 'historial_pases_screen', mouse_pos, rects['volver'])
        for t, nombre in (('general', "GENERAL"), ('propio', "PROPIO")):
            navegacion.registrar(rects[t], nombre)
            M.boton(screen, rects[t], nombre, rects[t].collidepoint(mouse_pos), marcado=t == tab, registrar=False)
        navegacion.registrar(rects['club'], campo='texto', ok_enter=True)
        M.campo(screen, rects['club'], f['club'], f['texto_activo'], "Filtrar por club...", registrar=False)
        draw_button(screen, rects['liga'], f"LIGA: {f['liga']}", rects['liga'].collidepoint(mouse_pos))
        draw_button(screen, rects['ventana'], f"VENTANA: {f['ventana']}", rects['ventana'].collidepoint(mouse_pos))
        draw_button(screen, rects['limpiar'], "LIMPIAR", rects['limpiar'].collidepoint(mouse_pos))
        _dibujar_caros(screen, estado, v, mi_nombre)

        M.vineta(screen, R_LISTA)
        anclas = []
        for i, (titulo, x) in enumerate(COLUMNAS):
            navegacion.registrar(_rect_columna(i), titulo)
            if CLAVES[i] in ('media', 'monto'):
                anclas.append((titulo, _rect_columna(i).right - (16 if i == len(COLUMNAS) - 1 else 20), 'midright'))
            else:
                anclas.append((titulo, x, 'midleft'))
        M.encabezados(screen, (R_LISTA.x, R_LISTA.y, R_LISTA.width, FILA_Y0 - R_LISTA.y), anclas,
                      CLAVES.index(orden_col), orden_desc)
        if not pases:
            hay = (estado.get('datos_carrera') or {}).get('historial_pases')
            M.vacio(screen, (R_LISTA.x, FILA_Y0, R_LISTA.width, R_LISTA.bottom - FILA_Y0), 'dormido',
                    "Con esos filtros no se movió ni el utilero." if hay
                    else "Ni un solo pase. El mercado está en la siesta.",
                    "Pulsa LIMPIAR para verlos todos." if hay else "Abre una ventana de pases y ficha a alguien.")
        for i, h in enumerate(pases[scroll:scroll + FILAS_VISIBLES]):
            y = FILA_Y0 + i * FILA_H
            franja = pygame.Rect(R_LISTA.x + 3, y, R_LISTA.width - 16, FILA_H)
            M.franja(screen, franja, i)
            entra, sale = h.get('a') == mi_nombre, h.get('de') == mi_nombre
            if entra or sale:       # los tuyos: marca negra si llega, roja si se va
                pygame.draw.rect(screen, M.TINTA if entra else M.ROJO, (franja.x, y, 8, FILA_H))
            m = int(h.get('monto', 0) or 0)
            yc = franja.centery
            fecha, detalle = texto_cuando(h)
            if detalle:                                           # fecha arriba, temporada y jornada debajo
                M.texto(screen, fecha, (COLUMNAS[0][1], yc - 9), 17, 'negrita', ancla='midleft', ancho=176)
                M.texto(screen, detalle, (COLUMNAS[0][1], yc + 11), 14, 'texto', M.GRIS, 'midleft', 176)
            else:
                M.texto(screen, fecha, (COLUMNAS[0][1], yc), 18, 'negrita', ancla='midleft')
            M.texto(screen, h.get('jugador', ''), (COLUMNAS[1][1], yc), 20, 'negrita', ancla='midleft', ancho=228)
            M.texto(screen, h.get('puesto') or h.get('posicion', ''), (COLUMNAS[2][1], yc), 18, ancla='midleft')
            M.texto(screen, h.get('media', ''), (anclas[3][1], yc), 20, 'negrita', ancla='midright')
            for k, col, w in ((4, 'de', 250), (5, 'a', 210)):
                eq = v['equipos'].get(h.get(col))
                x = COLUMNAS[k][1]
                if eq is not None:
                    M.insignia(screen, eq, (x + 13, yc), 28)
                M.texto(screen, h.get(col, ''), (x + 32, yc), 18, 'negrita' if h.get(col) == mi_nombre else 'texto',
                        ancla='midleft', ancho=w - 32)
            M.texto(screen, f"${m / 1_000_000:.1f}M" if m >= 1_000_000 else f"${m / 1000:.0f}K", (anclas[6][1], yc), 20,
                    'negrita', ancla='midright')
        M.deslizador(screen, (R_LISTA.right - 9, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), scroll, FILAS_VISIBLES, len(pases),
                     R_LISTA, lambda n: estado.__setitem__('hist_pases_scroll', n))
        return None
    except Exception as e:
        logger.error(f"Error en historial_pases_screen: {e}", exc_info=True)
        estado['texto_activo'] = False
        return 'league_screen'
