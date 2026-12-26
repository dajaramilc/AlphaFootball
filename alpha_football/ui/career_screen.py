# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Tu carrera (OFICINA > HISTORIAL DE CARRERA).
Arriba la vitrina con lo que has ganado y tu cara; debajo, tus temporadas, la de hoy primero; a la derecha, los dos premios del
mundo con la cara del ganador. Botones: LIBRO (B), RIVALES (R) y LOGROS (L, logros_panel.py).
Teclado: ↑ ↓ o rueda pasan las temporadas, V abre la ficha del último ganador, Esc vuelve.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import copas_nacionales as NAC
from alpha_football.ui import (copas, logros_panel, manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O, rueda, torneo,
                               trofeos)

logger = logging.getLogger(__name__)


def _norm_str(s) -> str:
    """Normaliza string removiendo acentos para comparaciones robustas."""
    return (
        str(s).lower()
        .replace('á', 'a').replace('é', 'e').replace('í', 'i')
        .replace('ó', 'o').replace('ú', 'u').replace('ñ', 'n')
    )


def _resumen_historial(historial: list) -> dict:
    """Totales de la carrera a partir del historial por temporada."""
    # v4.7.0: temporadas únicas (cambiar de club a mitad no suma otra)
    tot = {'temporadas': len({h.get('temporada') for h in historial}), 'ligas': 0, 'copas': 0, 'pts': 0, 'gf': 0, 'gc': 0,
           'mejor_pts': 0, 'mejor_temp': '-'}
    for h in historial:
        try:
            if h.get('pos', 99) == 1:
                tot['ligas'] += 1
            lib = _norm_str(h.get('libertadores', ''))
            if 'campeon' in lib and 'sub' not in lib:
                tot['copas'] += 1
            tot['pts'] += h.get('pts', 0)
            tot['gf'] += h.get('gf', 0)
            tot['gc'] += h.get('gc', 0)
            if h.get('pts', 0) > tot['mejor_pts']:
                tot['mejor_pts'] = h.get('pts', 0)
                tot['mejor_temp'] = f"T{h.get('temporada', 1)}"
        except Exception as e_calc:
            logger.error(f"Error procesando registro de historial de carrera: {e_calc}")
    return tot


# v3.9.0: rects expuestos (ayuda H)
R_VOLVER = pygame.Rect(M.R_VOLVER)
R_TOTALES = pygame.Rect(24, 66, 812, 306)              # la vitrina
R_BALON_ORO = pygame.Rect(860, 66, 396, 630)
R_TEMPORADAS = pygame.Rect(24, 390, 812, 306)
ALTO_FILA, VISIBLES = 52, 5
# v0.4.23.0: logros del DT (overlay; botón a la izquierda de VOLVER, tecla L)
R_LIBRO = pygame.Rect(700, 14, 128, 36)        # el libro de tus historias (tecla B)
R_RIVALES = pygame.Rect(836, 14, 128, 36)
R_LOGROS = pygame.Rect(972, 14, 128, 36)
R_MEDALLA = pygame.Rect(684, 82, 134, 222)     # el estante de los logros: también los abre


def _fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_TEMPORADAS.x, R_TEMPORADAS.y + 40 + i * (ALTO_FILA + 1), R_TEMPORADAS.width - 14, ALTO_FILA - 4)


def rect_ganador(k: int, i: int) -> pygame.Rect:
    """La cara del ganador `i` (0 = el último) del premio `k`."""
    y = R_BALON_ORO.y + k * 320
    return pygame.Rect(R_BALON_ORO.x + 14, y + 50, 150, 166) if i == 0 else pygame.Rect(R_BALON_ORO.x + 14 + (i - 1) * 188, y + 228, 56, 68)


def palmares(estado: dict) -> list:
    """v0.4.17.0: [(título, los 3 últimos ganadores, del más nuevo al más viejo)] de los dos premios."""
    dc = estado.get('datos_carrera') or {}
    return [(titulo, list(reversed(list(dc.get(clave) or [])[-3:])))
            for titulo, clave in (("BALÓN DE ORO", 'balon_oro'), ("SUDAMERICANO DEL AÑO", 'sudamericano'))]


def _ganador(estado: dict, b: dict) -> tuple:
    """(datos del ganador, el jugador si sigue en el juego, su club)."""
    g = b.get('ganador') or {}
    return (g, *O.jugador_llamado(estado, g.get('nombre', '')))


def _vitrina(screen, estado: dict, mi, historial: list) -> None:
    """El mueble: tú a la izquierda y, en los estantes, una copa por clase con las veces que la ganaste."""
    from alpha_football.paises import es_sudamerica
    from alpha_football.ui import laminas as L
    r = mundo.hoja(screen, O.SECCION, R_TOTALES, M.TINTA)
    tot = _resumen_historial(historial)
    foto = pygame.Rect(r.x + 12, r.y + 12, 182, 224)
    O.persona(screen, foto, L.dt_de(estado), MC.color_club(mi))
    x, tipo = foto.right + 14, str(getattr(estado.get('liga'), 'tipo', '') or '')
    estantes = (("Liga", "Ligas", tot['ligas'], copas.codigo('liga', tipo)),
                ("Internacional", "Internacionales", tot['copas'], 'libertadores' if es_sudamerica(tipo) else 'champions'),
                ("Copa nacional", "Copas nacionales", len(NAC.titulos(estado)), copas.codigo('nac', tipo)))
    ancho = (R_MEDALLA.x - x) // 3
    pygame.draw.rect(screen, (44, 44, 44), (x - 4, r.y + 12, r.right - x - 8, 224))
    for i, (uno, varios, n, cual) in enumerate(estantes):
        c = x + ancho * i + ancho // 2 - 4
        if n:
            luz = pygame.Rect(0, 0, ancho - 22, 150)
            luz.midbottom = (c, r.y + 186)
            pygame.draw.polygon(screen, (74, 66, 54), [(c - 26, r.y + 12), (c + 26, r.y + 12), luz.bottomright, luz.bottomleft])
            trofeos.trofeo(screen, cual, (c, r.y + 112), 138)
            q = pygame.Rect(c + 20, r.y + 24, 46, 34)
            pygame.draw.rect(screen, M.ROJO, q)
            M.texto(screen, f"×{n}", q.center, 24, 'titulo', M.PAPEL, 'center', 42)
        else:
            O.molde(screen, cual, (c, r.y + 112), 138)
        M.texto(screen, uno if n == 1 else varios, (c, r.y + 214), 19, 'negrita', M.PAPEL if n else M.GRIS_CLARO, 'center', ancho - 8, MC.minimo())
    _estante_logros(screen, estado)
    pygame.draw.rect(screen, O.CORCHO, (x - 4, r.y + 184, r.right - x - 8, 10))                    # la tabla
    pygame.draw.rect(screen, O.SOMBRA, (x - 4, r.y + 194, r.right - x - 8, 4))
    dg = tot['gf'] - tot['gc']
    datos = [(tot['temporadas'], "temporada" if tot['temporadas'] == 1 else "temporadas"), (f"{tot['pts']:,}".replace(",", "."), "puntos"),
             (f"{tot['gf']} a {tot['gc']}", f"en goles ({'+' if dg > 0 else ''}{dg})")]
    if tot['mejor_pts']:
        datos.append((tot['mejor_pts'], f"puntos, tu récord ({tot['mejor_temp']})"))
    if not historial:
        O.renglones(screen, "El polvo ya lo pusimos nosotros. Las copas, tú.", r.x + 16, r.y + 256, r.width - 40, 24, 'titulo', O.ACENTO, 1)
        return
    paso = (r.width - 24) // len(datos)
    for i, (v, t) in enumerate(datos):
        d = M.texto(screen, v, (r.x + 16 + i * paso, r.y + 273), 40, 'titulo', M.PAPEL, 'midleft', 120)
        ls, px = M.lineas_que_caben(t, paso - d.width - 18, 16, 'negrita', 2, MC.minimo())
        for k, ln in enumerate(ls):
            M.texto(screen, ln, (d.right + 8, r.y + 272 + (k - (len(ls) - 1) / 2) * 17), px, 'negrita', M.GRIS_CLARO, 'midleft', paso - d.width - 14, MC.minimo())


def _estante_logros(screen, estado: dict) -> None:
    from alpha_football import logros
    ya = logros.logros(estado)['obtenidos']           # solo cuáles tienes: medir el avance de todos en cada cuadro costaba 6 ms
    hechos = [i for i, _t, _d in logros.LOGROS if i in ya]
    ultimo = max(hechos, key=lambda i: (int((ya[i] or {}).get('temporada', 0) or 0), int((ya[i] or {}).get('jornada', 0) or 0)), default=logros.LOGROS[0][0])
    q = R_MEDALLA
    img = logros_panel.medalla(logros.CATEGORIA[ultimo], bool(hechos), 118)
    screen.blit(img, img.get_rect(center=(q.centerx, q.y + 100)))
    if q.collidepoint(pygame.mouse.get_pos()):
        pygame.draw.rect(screen, M.PAPEL, q, 3)
    M.texto(screen, f"{len(hechos)} de {len(logros.LOGROS)} logros", (q.centerx, q.y + 198), 19, 'negrita', M.PAPEL if hechos else M.GRIS_CLARO, 'center', q.width - 6,
            MC.minimo())


def _premios(screen, estado: dict, mi, mouse_pos) -> None:
    """El Balón de Oro y el Sudamericano: el último ganador en grande y los dos de antes al pie."""
    for k, (titulo, ganadores) in enumerate(palmares(estado)):
        r = pygame.Rect(R_BALON_ORO.x, R_BALON_ORO.y + k * 320, R_BALON_ORO.width, 310)
        mundo.hoja(screen, O.SECCION, r, O.CREMA)
        O.chincheta(screen, r.right - 22, r.y + 18)
        M.texto(screen, titulo.capitalize().replace(" oro", " Oro"), (r.x + 14, r.y + 27), 30, 'titulo', ancla='midleft', ancho=r.width - 60)
        if not ganadores:
            f = rect_ganador(k, 0)
            O.hueco(screen, f)
            M.texto(screen, "?", f.center, 110, 'titulo', O.SOMBRA, 'center')
            t = ("Se entrega en octubre", "Goles, nota y media alta. El discurso lo escribe otro.") if k == 0 else (
                "Se entrega en enero", "Para el mejor que juegue en Sudamérica. Que no lo vendan antes.")
            y = O.titular(screen, t[0], (f.right + 16, f.y, r.right - f.right - 30, 66), 32, 2, centrado=False)
            O.renglones(screen, t[1], f.right + 16, y + 10, r.right - f.right - 30, 18, 'texto', O.CAFE, 4)
            for i in (1, 2):
                O.hueco(screen, rect_ganador(k, i))
            continue
        for i in range(len(ganadores), 3):
            O.hueco(screen, rect_ganador(k, i))
        for i, b in enumerate(ganadores):
            g, j, club = _ganador(estado, b)
            f = rect_ganador(k, i)
            es_mio = g.get('equipo') == mi.nombre
            if j is not None:
                MC.cara(screen, f, estado, j, club if not isinstance(club, str) else None, 1.0 if i == 0 else 1.5)
            else:                                                  # se retiró: queda el escudo de entonces
                pygame.draw.rect(screen, O.HUESO, f)
                M.insignia(screen, torneo.club(estado, str(g.get('equipo') or '')), f.center, round(f.width * .72))
            pygame.draw.rect(screen, M.ROJO if es_mio or (j is not None and f.collidepoint(mouse_pos)) else M.TINTA, f, 4 if es_mio else 2)
            nombre, temporada = str(g.get('nombre', '?')), b.get('temporada', '?')
            if i:
                MC.nombre(screen, nombre, (f.right + 8, f.y + 24), 17, 'negrita', M.TINTA, 'midleft', 114, MC.minimo())
                M.texto(screen, f"Temporada {temporada}", (f.right + 8, f.y + 46), 16, 'texto', O.CAFE, 'midleft', 114, MC.minimo())
                continue
            x, ancho = f.right + 16, r.right - f.right - 30
            y = O.titular(screen, nombre, (x, f.y - 2, ancho, 66), 30, 2, centrado=False)
            M.insignia(screen, torneo.club(estado, str(g.get('equipo') or '')), (x + 14, y + 22), 28)
            MC.nombre(screen, str(g.get('equipo', '?')), (x + 34, y + 22), 18, 'negrita', M.ROJO if es_mio else M.TINTA, 'midleft', ancho - 34, MC.minimo())
            d = M.texto(screen, g.get('goles', 0), (x, f.bottom - 40), 40, 'titulo', ancla='midleft')
            M.texto(screen, "goles", (d.right + 6, f.bottom - 36), 16, 'texto', O.CAFE, 'midleft')
            d = M.texto(screen, f"{float(g.get('nota', 0) or 0):.1f}", (x + 96, f.bottom - 40), 40, 'titulo', ancla='midleft')
            M.texto(screen, "de nota", (d.right + 5, f.bottom - 36), 16, 'texto', O.CAFE, 'midleft', 50, MC.minimo())
            M.texto(screen, f"Temporada {temporada}", (x, f.bottom - 8), 16, 'negrita', O.CAFE, 'midleft')


def _hoy(estado: dict, liga, mi) -> dict:
    """La temporada que se está jugando, como una fila más."""
    from alpha_football.entrenadores import posicion
    return {'temporada': estado.get('temporada', 1), 'equipo': mi.nombre, 'pos': posicion(liga, mi), 'pts': mi.puntos, 'gf': mi.gf, 'gc': mi.gc, 'hoy': True}


def _temporada(screen, estado: dict, r: pygame.Rect, h: dict, mi, tope: int) -> None:
    """Una temporada: puesto en grande, escudo, los puntos en barra y quién ganó la liga y hasta dónde llegaste en la copa."""
    pos, hoy = h.get('pos', h.get('posicion', '?')), h.get('hoy')
    equipo, pts = str(h.get('equipo') or mi.nombre), int(h.get('pts', h.get('puntos', 0)) or 0)
    O.tira(screen, r, bool(hoy), False, O.CREMA, 0)
    pygame.draw.rect(screen, M.TINTA if pos != 1 or hoy else M.ROJO, (r.x, r.y, 50, r.height))
    M.texto(screen, f"T{h.get('temporada', '?')}", (r.x + 25, r.centery + 1), 24, 'titulo', M.PAPEL, 'center', 44)
    M.insignia(screen, torneo.club(estado, equipo), (r.x + 78, r.centery), 38)
    MC.nombre(screen, equipo, (r.x + 106, r.centery - 10), 18, 'negrita', M.TINTA, 'midleft', 176, MC.minimo())
    pygame.draw.rect(screen, (214, 204, 184), (r.x + 106, r.centery + 7, 116, 8))
    pygame.draw.rect(screen, M.TINTA, (r.x + 106, r.centery + 7, round(116 * min(1, pts / max(1, tope))), 8))
    M.texto(screen, f"{pts} pts", (r.x + 228, r.centery + 11), 16, 'negrita', O.CAFE, 'midleft', 60, MC.minimo())
    M.texto(screen, f"{pos}º", (r.x + 322, r.centery + 1), 36, 'titulo', M.ROJO if pos == 1 else M.TINTA, 'center', 60)
    M.texto(screen, f"{h.get('gf', 0)}-{h.get('gc', 0)}", (r.x + 392, r.centery), 21, 'negrita', ancla='center', ancho=76)
    if hoy:
        M.texto(screen, "Se está jugando. Aquí todavía cabe una copa.", (r.x + 442, r.centery), 18, 'negrita', ancla='midleft', ancho=r.width - 456)
        return
    campeon = str(h.get('campeon_liga') or '—')
    if campeon in ('—', '-'):
        M.texto(screen, "Te fuiste antes del final", (r.x + 442, r.centery), 17, 'texto', O.CAFE, 'midleft', 220, MC.minimo())
    else:
        M.insignia(screen, torneo.club(estado, campeon), (r.x + 456, r.centery), 32)
        M.texto(screen, "Campeón", (r.x + 480, r.centery - 11), 15, 'texto', O.CAFE, 'midleft', 150, MC.minimo())
        MC.nombre(screen, "Tú" if campeon == equipo else campeon, (r.x + 480, r.centery + 9), 17, 'negrita', M.TINTA, 'midleft', 146, MC.minimo())
    copa = str(h.get('libertadores') or '-')
    if copa not in ('-', '—'):
        M.texto(screen, "Copa", (r.x + 640, r.centery - 11), 15, 'texto', O.CAFE, 'midleft', minimo=MC.minimo())
        gana = 'campeon' in _norm_str(copa) and 'sub' not in _norm_str(copa)
        M.texto(screen, copa, (r.x + 640, r.centery + 9), 17, 'negrita', M.ROJO if gana else M.TINTA, 'midleft', r.width - 650, 13)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        historial = [h for h in (estado.get('historial') or []) if isinstance(h, dict)]
        if not liga or not mi:
            logger.error("No hay liga o equipo cargado en el estado de carrera.")
            return "menu"
        mouse_pos = pygame.mouse.get_pos()
        clic, baja, eventos = None, 0, pygame.event.get()
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'quit'
            eventos = []
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return "quit"
            if estado.get('career_logros'):       # v0.4.23.0: el overlay de logros consume todo
                logros_panel.manejar(estado, ev)
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                clic = ev.pos
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN):
                    estado.pop('career_scroll_offset', None)
                    return "volver"
                if ev.key == pygame.K_r:
                    return 'rivales_screen'
                if ev.key == pygame.K_b:
                    estado['libro_volver'] = 'career_screen'
                    return 'libro_screen'
                if ev.key == pygame.K_v:
                    ultimo = next((b for _t, bs in palmares(estado) for b in bs if _ganador(estado, b)[1] is not None), None)
                    if ultimo:
                        MC.abrir_ficha(estado, *_ganador(estado, ultimo)[1:])
                if ev.key == pygame.K_l:
                    logros_panel.abrir(estado)
                baja += {pygame.K_UP: -1, pygame.K_DOWN: 1}.get(ev.key, 0)
        if clic:
            if R_VOLVER.collidepoint(clic):
                estado.pop('career_scroll_offset', None)
                return "volver"
            if R_LIBRO.collidepoint(clic):
                estado['libro_volver'] = 'career_screen'
                return 'libro_screen'
            if R_RIVALES.collidepoint(clic):
                return 'rivales_screen'
            if R_LOGROS.collidepoint(clic) or R_MEDALLA.collidepoint(clic):
                logros_panel.abrir(estado)
            for k, (_t, ganadores) in enumerate(palmares(estado)):
                for i, b in enumerate(ganadores):
                    if rect_ganador(k, i).collidepoint(clic):
                        MC.abrir_ficha(estado, *_ganador(estado, b)[1:])

        mundo.fondo(screen, O.SECCION)
        mundo.cabecera(screen, O.SECCION, "Carrera", mouse_pos, f"{estado.get('dt_nombre') or 'Míster'}, temporada {estado.get('temporada', 1)}", mi,
                       r_volver=R_VOLVER, fin_detalle=R_LIBRO.x - 12)
        for rb, t in ((R_LIBRO, "LIBRO (B)"), (R_RIVALES, "RIVALES (R)"), (R_LOGROS, "LOGROS (L)")):
            M.boton(screen, rb, t, rb.collidepoint(mouse_pos))
        _vitrina(screen, estado, mi, historial)
        _premios(screen, estado, mi, mouse_pos)

        filas = [_hoy(estado, liga, mi)] + historial[::-1]
        d = mundo.cinta(screen, "Temporada por temporada", R_TEMPORADAS.x, R_TEMPORADAS.y - 2, M.TINTA, 24)
        desde = max(0, min(len(filas) - VISIBLES, int(estado.get('career_scroll_offset', 0) or 0) + baja))
        estado['career_scroll_offset'] = desde
        if len(filas) > VISIBLES:
            M.texto(screen, f"{desde + 1} a {min(len(filas), desde + VISIBLES)} de {len(filas)}", (R_TEMPORADAS.right - 14, d.centery), 18, 'negrita', ancla='midright')
        tope = max([int(h.get('pts', h.get('puntos', 0)) or 0) for h in filas] + [1])
        for i, h in enumerate(filas[desde:desde + VISIBLES]):
            try:
                _temporada(screen, estado, _fila(i), h, mi, tope)
            except Exception as e:
                logger.error(f"Error al dibujar una temporada del historial: {e}")
        for i in range(len(filas), VISIBLES):
            q = O.hueco(screen, _fila(i))
            if i == len(filas):
                M.texto(screen, "Aquí se pegará cada temporada cuando termine", (q.x + 20, q.centery), 20, 'negrita', ancla='midleft', ancho=q.width - 40)
        M.deslizador(screen, (R_TEMPORADAS.right - 7, _fila(0).y, 6, VISIBLES * (ALTO_FILA + 1) - 5), desde, VISIBLES, len(filas), R_TEMPORADAS,
                     lambda n: estado.__setitem__('career_scroll_offset', n))
        if estado.get('career_logros'):
            rueda.bloquear()
            logros_panel.dibujar(screen, estado)
        MC.dibujar_ficha(screen, estado, mouse_pos)
    except Exception as e:
        logger.error(f"Error en career_screen: {e}", exc_info=True)
        return "volver"
    return None
