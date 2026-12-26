# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Historial de pases (Pygame)
El mercado contado: a la izquierda, el fichaje más caro en portada, los dos que le siguen y tu balance de compras y ventas; a la
derecha, la línea de tiempo con cada pase (cara, escudo de donde sale, escudo a donde llega y monto). GENERAL trae los pases de todas las
ligas, incluidos los tuyos; PROPIO, solo tus compras y ventas. Un clic en el título de una columna ordena por ella.
Cada pase abre la ficha del jugador (clic en el elegido, Enter o V).
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import negociacion as N
from alpha_football.ui import ficha_jugador as FJ, manga as M, mercado_comun as MC, mundo, navegacion, rueda

logger = logging.getLogger(__name__)

R_PORTADA = pygame.Rect(24, 160, 340, 290)                   # el más caro
R_CARAS = [R_PORTADA] + [pygame.Rect(24, 460 + i * 58, 340, 52) for i in range(2)]   # los tres pases más caros
R_NETO = pygame.Rect(24, 580, 340, 116)
R_LISTA = pygame.Rect(380, 160, 876, 536)
X_RIEL = 392                                                # la línea de tiempo
FILA_Y0 = 194
FILAS_VISIBLES = 8
FILA_H = (R_LISTA.bottom - 4 - FILA_Y0) // FILAS_VISIBLES
COLUMNAS = [("CUÁNDO", 412), ("JUGADOR", 602), ("POS", 746), ("MEDIA", 794), ("SALE DE", 866),
            ("LLEGA A", 1012), ("MONTO", 1164)]
CLAVES = ['cuando', 'jugador', 'posicion', 'media', 'de', 'a', 'monto']   # el campo de cada columna
NUMERICAS = ('cuando', 'media', 'monto')


def _rect_columna(i: int) -> pygame.Rect:
    x = COLUMNAS[i][1]
    fin = COLUMNAS[i + 1][1] - 8 if i + 1 < len(COLUMNAS) else R_LISTA.right - 8
    return pygame.Rect(x - 4, R_LISTA.y, fin - x, 30)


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
    return {'general': pygame.Rect(24, 114, 130, 36), 'propio': pygame.Rect(160, 114, 130, 36),
            'club': pygame.Rect(306, 114, 300, 36), 'liga': pygame.Rect(616, 114, 210, 36),
            'ventana': pygame.Rect(836, 114, 230, 36), 'limpiar': pygame.Rect(1076, 114, 180, 36),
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


def _quienes(estado: dict, equipos: dict) -> dict:
    """{nombre completo: [(jugador, club o None)]} de todos los que siguen en activo."""
    r: dict = {}
    vistos = set()
    clubes = list(equipos.values()) + [estado.get('mi_equipo')]
    for c in clubes:
        for j in getattr(c, 'jugadores', []) or []:
            if id(j) not in vistos:
                vistos.add(id(j))
                r.setdefault(j.nombre_completo, []).append((j, c))
    for j, club, _et in N.pool_buscador(estado):
        if id(j) not in vistos:
            vistos.add(id(j))
            r.setdefault(j.nombre_completo, []).append((j, club))
    return r


def quien(v: dict, h: dict) -> tuple:
    """(jugador, club) de un pase; (None, None) si se retiró. Entre tocayos, el que sigue donde llegó y juega de lo mismo."""
    los = v['quienes'].get(h.get('jugador')) or []
    if not los:
        return None, None
    return max(los, key=lambda x: (getattr(x[1], 'nombre', '') == h.get('a'), x[0].posicion == h.get('posicion')))


def _datos(estado: dict, tab: str, club: str, liga: str, ventana: str, orden: tuple) -> dict:
    """Lista filtrada y ordenada, los tres más caros, tu balance y las opciones de los filtros. Solo se rehace
    si cambia el historial o un filtro."""
    hist = (estado.get('datos_carrera') or {}).get('historial_pases') or []
    firma = (id(estado.get('mi_equipo')), estado.get('temporada'), id(hist), len(hist), id(hist[-1]) if hist else 0)
    base = estado.get('_hist_base')
    if not base or base[0] != firma:
        ligas = _ligas_de_clubes(estado)
        todos = N.historial(estado, propio=None)
        equipos = {e.nombre: e for clave in ('primera_division', 'segunda_division') for liga_ in (estado.get(clave) or {}).values()
                   for e in getattr(liga_, 'equipos', []) or []}
        base = estado['_hist_base'] = (firma, todos, ligas, {id(h): ventana_de(estado, h) for h in todos}, equipos, _quienes(estado, equipos))
        estado.pop('_hist_vista', None)
    _f, todos, ligas, ventanas, equipos, quienes = base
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
        'caros': sorted((h for h in pases or todos if int(h.get('monto', 0) or 0) > 0), key=lambda h: -int(h['monto']))[:3],
        'balance': balance(mios, mi_nombre),
        'ligas': ['Todas'] + sorted(set(ligas.values())),
        'ventanas': ['Todas'] + list(dict.fromkeys(ventanas[id(h)] for h in todos)),
        'equipos': equipos, 'quienes': quienes, 'propios': len(mios),
    }
    return vista


# ════════════════════════════════════════════════════════════ dibujo
def _club(screen, nombre: str, eq, x: int, yc: int, ancho: int, color=M.TINTA, mio: bool = False, escudo: int = 36) -> None:
    """El escudo y, al lado, el nombre en las líneas que haga falta. Fuera de las ligas (el exterior, los libres), solo el nombre."""
    if eq is not None:
        M.insignia(screen, eq, (x + escudo // 2, yc), escudo)
        x, ancho = x + escudo + 6, ancho - escudo - 6
    ls, px = M.lineas_que_caben(nombre or "Sin club", ancho, 16, 'negrita' if mio else 'texto', 3, MC.minimo())
    for k, t in enumerate(ls):
        M.texto(screen, t, (x, yc + round((k * 2 - len(ls) + 1) * 8.5)), px, 'negrita' if mio else 'texto', color, 'midleft', ancho, MC.minimo() - 1)


def _dibujar_portada(screen, estado: dict, v: dict, mi_nombre: str, mouse_pos) -> None:
    """El más caro en grande y los dos que le siguen en tiras."""
    r = R_PORTADA
    if not v['caros']:
        mundo.hoja(screen, MC.SECCION, r.union(R_CARAS[-1]), mundo.MANILA)
        todo = r.union(R_CARAS[-1])
        MC.escena_ojeador(screen, estado, todo, 10, 220)
        M.texto(screen, "Nadie soltó la billetera", (todo.centerx, todo.y + 268), 32, 'titulo', ancla='center', ancho=todo.width - 30)
        M.parrafo(screen, "El primer fichaje con plata de por medio sale aquí, en portada. Ese puedes ser tú.",
                  (todo.x + 24, todo.y + 294, todo.width - 48, 80), 18, 'negrita')
        return
    h = v['caros'][0]
    j, club = quien(v, h)
    destino, origen = v['equipos'].get(h.get('a')), v['equipos'].get(h.get('de'))
    k = MC.entrada(estado, 'portada_pase', id(h), 260)
    mundo.hoja(screen, MC.SECCION, r, M.TINTA)
    navegacion.registrar(r, "FICHA DEL MÁS CARO")
    MC.cara(screen, (r.x, r.y, r.width, 164), estado, j, destino or h.get('a'), 1.05, round((1 - k) * 50))
    M.etiqueta(screen, "EL MÁS CARO" + (", Y ES TUYO" if mi_nombre in (h.get('de'), h.get('a')) else ""), (r.x + 10, r.y + 10), 16, M.ROJO)
    if destino is not None:
        M.insignia(screen, destino, (r.right - 46, r.y + 118), 68)
    MC.nombre(screen, h.get('jugador', ''), (r.x + 14, r.y + 183), 26, 'titulo', MC.CELESTE, 'midleft', r.width - 28, 15)
    M.texto(screen, MC.M_dinero(h.get('monto')), (r.x + 14, r.y + 219), 48, 'titulo', M.PAPEL, 'midleft', r.width - 28)
    _club(screen, h.get('de', ''), origen, r.x + 14, r.y + 264, 138, M.PAPEL)
    M.signo(screen, '→', pygame.Rect(r.x + 158, r.y + 253, 26, 22), M.PAPEL)
    _club(screen, h.get('a', ''), destino, r.x + 192, r.y + 264, 138, M.PAPEL)
    for i, (h, r) in enumerate(zip(v['caros'][1:], R_CARAS[1:])):
        j, club = quien(v, h)
        encima = r.collidepoint(mouse_pos)
        pygame.draw.rect(screen, MC.CELESTE if encima else mundo.MANILA, r)
        navegacion.registrar(r, f"FICHA DEL {i + 2}º")
        MC.cara(screen, (r.x, r.y, 52, r.height), estado, j, v['equipos'].get(h.get('a')) or h.get('a'), 1.4)
        d = M.texto(screen, MC.M_dinero(h.get('monto')), (r.right - 10, r.centery + 1), 28, 'titulo', ancla='midright')
        MC.nombre(screen, h.get('jugador', ''), (r.x + 62, r.y + 15), 18, 'negrita', ancla='midleft', ancho=d.x - r.x - 70, minimo=14)
        x = r.x + 62
        for nombre, flecha in ((h.get('de', ''), True), (h.get('a', ''), False)):      # de escudo a escudo; sin escudo, el nombre
            eq = v['equipos'].get(nombre)
            if eq is not None:
                M.insignia(screen, eq, (x + 11, r.y + 39), 20)
                x += 26
            else:
                x = M.texto(screen, nombre, (x, r.y + 39), 15, 'texto', ancla='midleft', ancho=70, minimo=MC.minimo()).right + 4
            if flecha:
                M.signo(screen, '→', pygame.Rect(x, r.y + 33, 14, 12), M.TINTA)
                x += 18


def _dibujar_balance(screen, estado: dict, v: dict) -> None:
    """Lo que gastaste contra lo que cobraste: dos montones y, al lado, quién gana."""
    r, (gastado, ingresado) = R_NETO, v['balance']
    mundo.hoja(screen, MC.SECCION, r)
    neto = gastado - ingresado
    if not gastado and not ingresado:
        M.texto(screen, "Tu balance: ni un peso", (r.x + 14, r.y + 34), 28, 'titulo', ancla='midleft', ancho=r.width - 28)
        M.parrafo(screen, "Compra o vende y aquí sabrás si eres un genio o un derrochador.", (r.x + 14, r.y + 54, r.width - 28, 50), 17)
        return
    M.texto(screen, "Vas perdiendo" if neto > 0 else "Vas ganando" if neto < 0 else "Vas en tablas", (r.x + 14, r.y + 22), 24, 'titulo', ancla='midleft')
    M.texto(screen, MC.M_dinero(abs(neto)), (r.right - 14, r.y + 23), 34, 'titulo', M.ROJO if neto > 0 else M.TINTA, 'midright')
    tope, k = max(gastado, ingresado, 1), MC.entrada(estado, 'balance_pases', (gastado, ingresado), 400)
    for i, (t, valor, color) in enumerate((("Gastaste", gastado, M.ROJO), ("Cobraste", ingresado, MC.AZUL))):
        y = r.y + 58 + i * 34
        M.texto(screen, t, (r.x + 14, y), 17, 'negrita', ancla='midleft')
        pista = pygame.Rect(r.x + 92, y - 10, 150, 20)
        pygame.draw.rect(screen, M.TONO, pista)
        pygame.draw.rect(screen, color, (pista.x, pista.y, round(pista.width * valor / tope * k), pista.height))
        M.texto(screen, MC.M_dinero(valor), (r.right - 14, y), 19, 'negrita', ancla='midright')


def _dibujar_fila(screen, estado: dict, v: dict, h: dict, y: int, elegida: bool, mi_nombre: str, mouse_pos) -> None:
    fila = rect_fila((y - FILA_Y0) // FILA_H)
    yc, encima = fila.centery, fila.collidepoint(mouse_pos)
    entra, sale = h.get('a') == mi_nombre, h.get('de') == mi_nombre
    pygame.draw.rect(screen, MC.CELESTE if elegida else M.PAPEL if encima else (238, 241, 247), fila)
    marca = mundo.NOTA if entra else M.ROJO_CLARO if sale else M.PAPEL              # los tuyos: amarillo si llega, rojo si se va
    pygame.draw.circle(screen, M.TINTA, (X_RIEL, yc), 10 if entra or sale else 7)
    pygame.draw.circle(screen, marca, (X_RIEL, yc), 7 if entra or sale else 4)
    if entra or sale:
        pygame.draw.rect(screen, marca, (fila.x, fila.y, 6, fila.height))
    gris = (36, 56, 90) if elegida else M.GRIS
    fecha, detalle = texto_cuando(h)
    x = COLUMNAS[0][1]
    M.texto(screen, fecha, (x, yc - (10 if detalle else 0)), 17, 'negrita', ancla='midleft', ancho=130, minimo=14)
    if detalle:
        M.texto(screen, detalle, (x, yc + 12), 15, 'texto', gris, 'midleft', 130, 14)
    j, _club_hoy = quien(v, h)
    MC.cara(screen, (542, fila.y, 52, fila.height), estado, j, v['equipos'].get(h.get('a')) or h.get('a'), 1.4)
    for t in MC.formas_del_nombre(h.get('jugador', '')):
        ls, px = M.lineas_que_caben(t, 138, 19, 'negrita', 2, MC.minimo())
        if not ls[-1].endswith('…'):
            break
    for k, t in enumerate(ls):
        M.texto(screen, t, (COLUMNAS[1][1], yc + round((k * 2 - len(ls) + 1) * 10)), px, 'negrita', ancla='midleft', ancho=140, minimo=MC.minimo())
    FJ.chip_puesto(screen, (744, yc - 13, 44, 26), h.get('puesto') or h.get('posicion', ''))
    MC.caja_media(screen, (794, yc - 18, 46, 36), h.get('media', ''), True, 30)
    _club(screen, h.get('de', ''), v['equipos'].get(h.get('de')), 850, yc, 138, mio=sale, escudo=32)
    M.signo(screen, '→', pygame.Rect(990, yc - 8, 17, 16), M.TINTA)
    _club(screen, h.get('a', ''), v['equipos'].get(h.get('a')), 1012, yc, 138, mio=entra, escudo=32)
    m = int(h.get('monto', 0) or 0)
    M.texto(screen, MC.M_dinero(m) if m else "Gratis", (R_LISTA.right - 20, yc + 1), 26, 'titulo', ancla='midright', ancho=84, minimo=15)


def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(406, FILA_Y0 + i * FILA_H, R_LISTA.right - 12 - 406, FILA_H - 4)


def _dibujar_vacio(screen, estado: dict, hay: bool, mouse_pos) -> None:
    """Sin pases que contar: por qué y qué hacer."""
    r = R_LISTA
    mundo.hoja(screen, MC.SECCION, r, mundo.MANILA)
    if hay:
        MC.escena_ojeador(screen, estado, r, 40, 300)
    else:
        from alpha_football.ui import laminas as L
        dt, presi = L.dt_de(estado), L.presidente(estado)
        from alpha_football.ui import escenas_menu as E
        E.poner(screen, (r.x, r.y, r.width, 370), ('mercado_en_siesta', dt.clave, presi.clave), lambda c: L.apreton(c, dt, presi, 1),
                mundo.MANILA, MC.quieto(estado))
    M.texto(screen, "Con esos filtros no se movió ni el utilero" if hay else "El mercado está en la siesta", (r.centerx, r.y + 412), 42, 'titulo',
            ancla='center', ancho=r.width - 40)
    M.texto(screen, "Quítalos y vuelven todos." if hay else "Aquí quedará cada pase del mundo. Estrena tú la lista.", (r.centerx, r.y + 450), 20, 'negrita',
            ancla='center', ancho=r.width - 40)
    M.boton(screen, R_ACCION, "VER TODOS" if hay else "BUSCAR FICHAJES", R_ACCION.collidepoint(mouse_pos), principal=True)


R_ACCION = pygame.Rect(668, 636, 300, 46)


PASOS = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS_VISIBLES, pygame.K_PAGEDOWN: FILAS_VISIBLES}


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
        sel, pases = int(estado.get('hist_pases_sel', 0) or 0), v['pases']
        eventos = list(pygame.event.get())
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        destino, eventos = MC.atender(estado, 'historial_pases_screen', eventos)
        if destino:
            return destino

        def ver(h) -> None:
            j, club = quien(v, h)
            pie = f"{h.get('de', '')} a {h.get('a', '')} por {MC.M_dinero(h.get('monto')) if h.get('monto') else 'nada'}"
            if not MC.abrir_ficha(estado, j, club, pie):
                estado['hist_pases_msg'] = (f"{h.get('jugador', 'Ese')} ya colgó los botines", pygame.time.get_ticks() + 2500)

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
                            tab, scroll, sel = t, 0, 0
                    for clave, opciones in (('liga', v['ligas']), ('ventana', v['ventanas'])):
                        if rects[clave].collidepoint(ev.pos):
                            ciclar(clave, opciones)
                            scroll = sel = 0
                    if rects['limpiar'].collidepoint(ev.pos):
                        f.update(club='', liga='Todas', ventana='Todas')
                        scroll = sel = 0
                    if not pases and R_ACCION.collidepoint(ev.pos):
                        if not (estado.get('datos_carrera') or {}).get('historial_pases'):
                            return 'buscador_screen'
                        f.update(club='', liga='Todas', ventana='Todas')
                        tab = 'general'
                    for h, r in zip(v['caros'], R_CARAS):
                        if r.collidepoint(ev.pos):
                            ver(h)
                    for i in range(FILAS_VISIBLES):
                        if scroll + i < len(pases) and rect_fila(i).collidepoint(ev.pos):
                            if sel == scroll + i and not getattr(ev, 'nav', False):     # otro clic en el elegido: su ficha
                                ver(pases[sel])
                            sel = scroll + i
                    for i, k in enumerate(CLAVES):      # v4.4.0: ordenar por columna
                        if _rect_columna(i).collidepoint(ev.pos):
                            orden_desc = (not orden_desc) if k == orden_col else (k in NUMERICAS)
                            orden_col, scroll, sel = k, 0, 0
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
                    scroll = sel = 0
                    continue
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    tab, scroll, sel = ('propio' if tab == 'general' else 'general'), 0, 0
                elif ev.key in PASOS and pases:
                    sel = max(0, min(len(pases) - 1, sel + PASOS[ev.key]))
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_v) and pases:
                    ver(pases[min(sel, len(pases) - 1)])

        estado['texto_activo'] = bool(f['texto_activo'])
        v = _datos(estado, tab, f['club'], f['liga'], f['ventana'], (orden_col, orden_desc))
        pases = v['pases']
        sel = max(0, min(sel, len(pases) - 1))
        estado['hist_pases_tab'], estado['hist_pases_sel'], estado['hist_pases_scroll'] = tab, sel, scroll
        scroll = rueda.seguir(estado, 'hist_pases_scroll', sel, FILAS_VISIBLES, len(pases))
        estado['hist_pases_orden'] = (orden_col, orden_desc)

        mi_nombre = getattr(estado.get('mi_equipo'), 'nombre', '')
        MC.cabecera(screen, estado, 'historial_pases_screen', mouse_pos, rects['volver'])
        for t, nombre in (('general', "GENERAL"), ('propio', "PROPIO")):
            navegacion.registrar(rects[t], nombre)
            M.boton(screen, rects[t], nombre, rects[t].collidepoint(mouse_pos), marcado=t == tab, registrar=False)
        navegacion.registrar(rects['club'], campo='texto', ok_enter=True)
        M.campo(screen, rects['club'], f['club'], f['texto_activo'], "Filtrar por club...", registrar=False)
        M.boton(screen, rects['liga'], f"LIGA: {f['liga']}", rects['liga'].collidepoint(mouse_pos), marcado=f['liga'] != 'Todas')
        M.boton(screen, rects['ventana'], f"VENTANA: {f['ventana']}", rects['ventana'].collidepoint(mouse_pos), marcado=f['ventana'] != 'Todas')
        M.boton(screen, rects['limpiar'], "LIMPIAR", rects['limpiar'].collidepoint(mouse_pos))
        _dibujar_portada(screen, estado, v, mi_nombre, mouse_pos)
        _dibujar_balance(screen, estado, v)

        if not pases:
            _dibujar_vacio(screen, estado, bool((estado.get('datos_carrera') or {}).get('historial_pases')), mouse_pos)
        else:
            for i, (titulo, x) in enumerate(COLUMNAS):
                r, activa = _rect_columna(i), CLAVES[i] == orden_col
                navegacion.registrar(r, titulo)
                if activa:
                    titulo += ' ↓' if orden_desc else ' ↑'
                    pygame.draw.rect(screen, MC.CELESTE, (r.x - 2, r.y + 2, M.fuente(16, 'negrita').size(titulo)[0] + 12, 25))
                M.texto(screen, titulo, (x, r.y + 15), 16, 'negrita', M.TINTA if activa else M.PAPEL if r.collidepoint(mouse_pos) else MC.AZUL_CLARO, 'midleft')
            n = min(FILAS_VISIBLES, len(pases) - scroll)
            pygame.draw.line(screen, MC.AZUL, (X_RIEL, FILA_Y0 if scroll == 0 else FILA_Y0 - 6), (X_RIEL, FILA_Y0 + n * FILA_H - 4), 4)
            for i, h in enumerate(pases[scroll:scroll + FILAS_VISIBLES]):
                navegacion.fila(rect_fila(i), 'pases', scroll + i, sel, len(pases), enter=True)
                _dibujar_fila(screen, estado, v, h, FILA_Y0 + i * FILA_H, scroll + i == sel, mi_nombre, mouse_pos)
            if len(pases) <= 5:
                y = FILA_Y0 + len(pases) * FILA_H + 40
                M.texto(screen, "Y hasta ahí llega la historia" if tab == 'general' else "Por ahora, ese es todo tu prontuario", (406, y), 32, 'titulo', M.PAPEL, 'midleft', 840)
                M.texto(screen, "Cada pase nuevo se suma arriba.", (406, y + 32), 19, 'negrita', MC.AZUL_CLARO, 'midleft', 840)
            M.deslizador(screen, (R_LISTA.right - 7, FILA_Y0, 6, FILAS_VISIBLES * FILA_H - 4), scroll, FILAS_VISIBLES, len(pases),
                         R_LISTA, lambda n: estado.__setitem__('hist_pases_scroll', n))
        msg = estado.get('hist_pases_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (M.ANCHO // 2, 668))
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en historial_pases_screen: {e}", exc_info=True)
        estado['texto_activo'] = False
        return 'league_screen'
