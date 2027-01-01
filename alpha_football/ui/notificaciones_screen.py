# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Notificaciones (v0.4.10.0). OFICINA > NOTIFICACIONES (tecla M).
Lo que hay que hacer, clavado en el corcho: a la izquierda, en grande, lo más urgente; a la derecha, el resto por grupos
(lo que decides tú, lo que tiene arreglo, lo que falta leer y lo último). Abajo, MENSAJES (los chats con jugadores y presidente, en
chat_screen) y el sobre del CORREO del club (correo_screen).
Teclado: flechas, Enter abrir, V ficha del jugador, Esc volver.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import chats, correo as C
from alpha_football.ui import chat_screen, manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)

R_PRIMERO = pygame.Rect(24, 72, 570, 424)
R_GRUPOS = pygame.Rect(622, 66, 634, 630)
CANALES = (('mensaje', "Mensajes"), ('correo', "Correo del club"))
N_PREVIA = 5
ALTO_ITEM, ALTO_CINTA, HUECO = 63, 38, 8
GRUPOS = (('decide', "Decides tú", M.ROJO), ('hacer', "Tiene arreglo", M.TINTA), ('leer', "Sin leer", O.VERDE), ('visto', "Lo último", O.CAFE))
R_CALENDARIO = pygame.Rect(R_PRIMERO.x + 32, R_PRIMERO.bottom - 72, 240, 48)
R_OBJETIVOS = pygame.Rect(R_CALENDARIO.right + 16, R_CALENDARIO.y, 240, 48)


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def rect_todos(canal: int) -> pygame.Rect:
    """El sobre de cada canal."""
    return pygame.Rect(24 + canal * 293, 522, 277, 168)


def rect_ficha() -> pygame.Rect:
    """La foto de lo más urgente."""
    return pygame.Rect(R_PRIMERO.x + 24, R_PRIMERO.y + 28, 190, 236)


def ultimos(estado: dict, canal: str) -> list:
    return C.de_canal(estado, canal)[:N_PREVIA]


def abrir(estado: dict, canal: str, msg: Optional[dict] = None) -> str:
    """Abre la lista completa del canal, con `msg` seleccionado (o el más reciente). Los mensajes acaban en el chat de quien los
    escribe: correo.retorno cambia 'correo_screen' por 'chat_screen'."""
    lista = C.de_canal(estado, canal)
    for k in ('correo_volver_id', 'volver_chat', 'chat_abrir', 'volver_notif', 'volver_notif_tab'):
        estado.pop(k, None)
    if canal == 'mensaje' and msg is not None:
        estado['chat_abrir'] = msg.get('id')
    estado['nav_seguir'] = 'chat' if canal == 'mensaje' else 'correo'
    estado['correo_canal'] = canal
    estado['correo_sel'] = next((i for i, m in enumerate(lista) if m is msg), 0)
    return 'correo_screen'


def grupo_de(m: dict) -> str:
    if O.pendiente(m):
        return 'decide'
    if m.get('leido'):
        return 'visto'
    return 'hacer' if (m.get('accion') or {}).get('pantalla') else 'leer'


def en_orden(estado: dict) -> list:
    """[(grupo, mensaje)]: primero lo que hay que hacer; dentro de cada grupo, el más nuevo arriba."""
    claves = [g for g, _t, _c in GRUPOS]
    return sorted(((grupo_de(m), m) for m in C.bandeja(estado)), key=lambda x: claves.index(x[0]))


def papeles(estado: dict) -> list:
    """[(rect, grupo, mensaje, primero del grupo, cuántos son en su grupo)] de la columna de la derecha, hasta donde quepa."""
    todos = en_orden(estado)
    cuantos: dict = {}
    for g, _m in todos:
        cuantos[g] = cuantos.get(g, 0) + 1
    out, y, antes = [], R_GRUPOS.y, None
    for g, m in todos[1:]:
        nuevo = g != antes
        if nuevo:
            y += ALTO_CINTA + (6 if antes else 0)
        if y + ALTO_ITEM > R_GRUPOS.bottom:
            break
        out.append((pygame.Rect(R_GRUPOS.x, y, R_GRUPOS.width, ALTO_ITEM), g, m, nuevo, cuantos[g]))
        y, antes = y + ALTO_ITEM + HUECO, g
    return out


# ════════════════════════════════════════════════════════════ dibujo
def _nombre(estado: dict, m: dict) -> str:
    return chats.contacto_de(estado, m)['nombre'] if C.canal(m) == 'mensaje' else O.nombre_remitente(estado, m)


def _cara(screen, r: pygame.Rect, estado: dict, m: dict, zoom: float = 1.0) -> None:
    """Quién escribe; si no es jugador ni presidente (un representante), la letra de su chat."""
    contacto = chats.contacto_de(estado, m) if C.canal(m) == 'mensaje' else {'clave': ''}
    if contacto['clave'] and contacto['clave'] != 'presidente' and not contacto['clave'].startswith('jugador:'):
        chat_screen.retrato(screen, pygame.Rect(r), estado, contacto, None, None)
    else:
        O.remitente(screen, r, estado, m, zoom)


def _dibujar_primero(screen, estado: dict, g: str, m: dict, encima: bool) -> None:
    """Lo más urgente, en un papel grande con la cara de quien escribe."""
    r = R_PRIMERO
    O.torcida(screen, r.inflate(-10, -8), O.HUESO, -7)
    mundo.hoja(screen, O.SECCION, r, O.CREMA, encima)
    O.chincheta(screen, r.centerx, r.y + 6, radio=9)
    foto = rect_ficha()
    _cara(screen, foto, estado, m)
    j, _c, _a = O.de_quien(estado, m)
    if j is not None:
        pie = pygame.Rect(foto.x, foto.bottom - 26, foto.width, 26)
        pygame.draw.rect(screen, M.ROJO if foto.collidepoint(pygame.mouse.get_pos()) else M.TINTA, pie)
        M.texto(screen, "Ficha (V)", pie.center, 17, 'negrita', M.PAPEL, 'center')
    x, ancho = foto.right + 26, r.right - foto.right - 50
    MC.nombre(screen, _nombre(estado, m), (x, r.y + 44), 21, 'negrita', M.TINTA, 'midleft', ancho)
    M.texto(screen, C.texto_fecha(m), (x, r.y + 69), 17, 'texto', O.CAFE, 'midleft', ancho, MC.minimo())
    O.titular(screen, m['asunto'], (x, r.y + 88, ancho, foto.bottom - r.y - 88), 46, 4, minimo=20, centrado=False)
    cuerpo = " ".join(C.sin_marcas(m.get('cuerpo', '')).split())
    ls = M.lineas(cuerpo, r.width - 52, 20, 'texto', 3)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.x + 24, foto.bottom + 26 + i * 25), 20, 'texto', M.TINTA, 'midleft', r.width - 40)
    q = pygame.Rect(r.x + 24, r.bottom - 58, 0, 40)
    t = {'decide': "Decidir", 'hacer': "Atender"}.get(g, "Leer")
    q.width = M.fuente(26, 'titulo').size(t)[0] + 60
    M.tira(screen, q, M.ROJO if g == 'decide' else M.TINTA, 12)
    M.texto(screen, t, (q.centerx, q.centery + 2), 26, 'titulo', M.PAPEL, 'center')
    que = {'decide': "Si no contestas, contesta el destino.", 'hacer': "Se arregla en un par de clics.", 'leer': "Recién llegado."}.get(g, "Todo leído. Qué orden.")
    M.texto(screen, que, (q.right + 16, q.centery), 18, 'negrita', O.CAFE, 'midleft', r.right - q.right - 32, MC.minimo())


def _dibujar_papel(screen, estado: dict, r: pygame.Rect, g: str, m: dict, elegido: bool, encima: bool) -> None:
    O.tira(screen, r, elegido, encima, O.HUESO if g == 'visto' else O.CREMA, 0)
    pygame.draw.rect(screen, dict((k, c) for k, _t, c in GRUPOS)[g], (r.x, r.y, 6, r.height))
    _cara(screen, (r.x + 14, r.y + 7, 49, 49), estado, m, 1.5)
    M.texto(screen, C.texto_fecha(m), (r.right - 14, r.y + 45), 16, 'texto', O.CAFE, 'midright', 130, MC.minimo())
    x = r.x + 80
    M.texto(screen, str(m['asunto']), (x, r.y + 21), 21, 'negrita', M.TINTA, 'midleft', r.right - x - 14, MC.minimo())
    MC.nombre(screen, _nombre(estado, m), (x, r.y + 45), 17, 'texto', O.CAFE, 'midleft', r.right - x - 150, MC.minimo())


def _dibujar_sobre(screen, estado: dict, i: int, encima: bool) -> None:
    """El sobre de un canal: rojo y con su número si trae algo sin leer. Los mensajes van en globos."""
    if CANALES[i][0] == 'mensaje':
        _dibujar_chats(screen, estado, encima)
        return
    canal, titulo = CANALES[i]
    r, nuevos, total = rect_todos(i), C.no_leidos(estado, canal), len(C.de_canal(estado, canal))
    color, letra = (M.ROJO, M.PAPEL) if nuevos else (O.CREMA, M.TINTA)
    mundo.hoja(screen, O.SECCION, r, color)
    pygame.draw.lines(screen, letra, False, [(r.x + 4, r.y + 4), (r.centerx, r.y + 58), (r.right - 5, r.y + 4)], 4)
    if encima:
        pygame.draw.rect(screen, M.TINTA, r, 4)
    d = M.texto(screen, nuevos or total, (r.x + 20, r.y + 104), 72, 'titulo', letra, 'midleft', 110)
    M.texto(screen, "sin leer" if nuevos else "carta" if total == 1 else "cartas" if total else "nada de nada", (d.right + 12, r.y + 114), 19, 'negrita', letra, 'midleft',
            r.right - d.right - 24)
    M.texto(screen, titulo, (r.x + 20, r.y + 148), 24, 'titulo', letra, 'midleft', 200)
    M.texto(screen, "ver todo", (r.right - 16, r.y + 148), 17, 'negrita', letra, 'midright')


def _dibujar_chats(screen, estado: dict, encima: bool) -> None:
    """La tarjeta de Mensajes: un globo con lo que falta leer, rojo si hay algo, y el tuyo asomado abajo."""
    nuevos, n = C.no_leidos(estado, 'mensaje'), len(chats.lista(estado))
    r = rect_todos(0)
    color, letra = (M.ROJO, M.PAPEL) if nuevos else (O.CREMA, M.TINTA)
    g, mio = pygame.Rect(r.x + 14, r.y, r.width - 14, 112), pygame.Rect(r.x + 34, r.bottom - 48, r.width - 48, 46)
    pico = [(g.x + 24, g.y + 1), (g.x - 14, g.y + 1), (g.x + 4, g.y + 26)]
    for d, c in ((5, O.SOMBRA), (0, color)):
        pygame.draw.rect(screen, c, g.move(d, d), border_radius=22)
    pygame.draw.polygon(screen, color, pico)
    if encima or not nuevos:
        pygame.draw.rect(screen, M.TINTA, g, 4, border_radius=22)
        pygame.draw.polygon(screen, color, pico)
        pygame.draw.lines(screen, M.TINTA, False, pico, 4)
        pygame.draw.line(screen, color, (g.x + 7, g.y + 20), (g.x + 22, g.y + 6), 7)
    d = M.texto(screen, nuevos or n, (g.x + 24, g.y + 50), 72, 'titulo', letra, 'midleft', 100)
    M.texto(screen, "sin leer" if nuevos else "chat" if n == 1 else "chats" if n else "nadie escribe", (d.right + 12, g.y + 58), 19, 'negrita', letra,
            'midleft', g.right - d.right - 24)
    for i in range(3):
        pygame.draw.circle(screen, letra, (g.x + 30 + i * 16, g.bottom - 16), 4)
    pygame.draw.rect(screen, M.TINTA, mio, border_radius=18)
    pygame.draw.polygon(screen, M.TINTA, [(mio.right - 22, mio.y), (mio.right + 12, mio.y), (mio.right - 2, mio.y + 20)])
    M.texto(screen, CANALES[0][1], (mio.x + 18, mio.centery + 2), 24, 'titulo', M.PAPEL, 'midleft', 130)
    M.texto(screen, "ver todo", (mio.right - 16, mio.centery + 1), 17, 'negrita', M.PAPEL, 'midright')


def _dibujar_vacio(screen, mouse_pos) -> None:
    """Nadie escribe: el buzón con su telaraña y dónde se cuecen las noticias."""
    r = mundo.hoja(screen, O.SECCION, R_PRIMERO, O.CREMA)
    O.chincheta(screen, r.centerx, r.y + 6, radio=9)
    b = pygame.Rect(r.right - 206, r.y + 78, 158, 104)                  # el buzón, abierto y sin nada
    pygame.draw.rect(screen, M.TINTA, (b.centerx - 9, b.bottom, 18, 82))
    pygame.draw.rect(screen, M.TINTA, b, border_top_left_radius=48, border_top_right_radius=48)
    hueco = b.inflate(-26, -26)
    pygame.draw.rect(screen, O.HUESO, hueco, border_top_left_radius=36, border_top_right_radius=36)
    c = (hueco.right - 4, hueco.y + 6)
    puntas = [(hueco.x + 26, hueco.y + 8), (hueco.x + 34, hueco.centery + 8), (hueco.centerx + 8, hueco.bottom - 8), (hueco.right - 6, hueco.bottom - 6)]
    for p in puntas:
        pygame.draw.line(screen, M.APAGADO, c, p, 2)
    for k in (.35, .65, .95):
        pygame.draw.lines(screen, M.APAGADO, False, [(c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k) for x, y in puntas], 2)
    pygame.draw.rect(screen, M.ROJO, (b.right - 4, b.y + 30, 26, 14))
    pygame.draw.rect(screen, M.ROJO, (b.right - 4, b.y + 30, 7, 46))
    for i, t in enumerate(("Nadie te escribe.", "Ni el presidente.")):
        M.texto(screen, t, (r.x + 32, r.y + 92 + i * 52), 50, 'titulo', M.TINTA, 'midleft', b.x - r.x - 44, 26)
    M.parrafo(screen, "El correo llega con los días: lesiones, ofertas, quejas y algún elogio despistado.", (r.x + 32, r.y + 188, 300, 100), 20)
    M.boton(screen, R_CALENDARIO, "AVANZAR EL DÍA", R_CALENDARIO.collidepoint(mouse_pos), principal=True)
    M.boton(screen, R_OBJETIVOS, "VER OBJETIVOS", R_OBJETIVOS.collidepoint(mouse_pos))
    y = R_GRUPOS.y
    for (_g, t, color), chiste in zip(GRUPOS, ("Peleas, perros en la práctica, caprichos.", "Renovaciones, ofertas, lesionados.", "Lo que todavía no abres.",
                                               "Lo que ya viste, por si quieres volver.")):
        mundo.cinta(screen, t, R_GRUPOS.x, y, color, 24)
        q = O.hueco(screen, (R_GRUPOS.x, y + ALTO_CINTA, R_GRUPOS.width, ALTO_ITEM + 26))
        M.texto(screen, chiste, (q.x + 24, q.centery), 21, 'negrita', M.TINTA, 'midleft', q.width - 40)
        y = q.bottom + 26


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        todos = en_orden(estado)
        fichas = papeles(estado)
        sel = max(0, min(int(estado.get('notif_sel', 0) or 0), len(fichas)))         # 0: lo más urgente; 1…: los papeles
        mouse_pos = pygame.mouse.get_pos()
        click = None
        eventos = pygame.event.get()
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        elegido = todos[0][1] if todos and not sel else fichas[sel - 1][2] if todos else None
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key == pygame.K_v and elegido:
                    MC.abrir_ficha(estado, *O.de_quien(estado, elegido)[:2])
                elif ev.key in (pygame.K_DOWN, pygame.K_RIGHT):
                    sel = min(len(fichas), sel + 1)
                elif ev.key in (pygame.K_UP, pygame.K_LEFT):
                    sel = max(0, sel - 1)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return abrir(estado, C.canal(elegido), elegido) if elegido else 'calendario_screen'
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
        estado['notif_sel'] = sel
        if click:
            if _volver().collidepoint(click):
                return 'league_screen'
            for i, (canal, _t) in enumerate(CANALES):
                if rect_todos(i).collidepoint(click):
                    return abrir(estado, canal)
            if todos:
                if rect_ficha().collidepoint(click) and MC.abrir_ficha(estado, *O.de_quien(estado, todos[0][1])[:2]):
                    pass
                elif R_PRIMERO.collidepoint(click):
                    return abrir(estado, C.canal(todos[0][1]), todos[0][1])
                for i, (r, _g, m, _n, _c) in enumerate(fichas):
                    if r.collidepoint(click):
                        estado['notif_sel'] = i + 1
                        return abrir(estado, C.canal(m), m)
            elif R_CALENDARIO.collidepoint(click):
                return 'calendario_screen'
            elif R_OBJETIVOS.collidepoint(click):
                return 'objetivos_screen'

        mundo.fondo(screen, O.SECCION)
        decide = sum(1 for g, _m in todos if g == 'decide')
        nuevos = C.no_leidos(estado)
        mundo.cabecera(screen, O.SECCION, "Notificaciones", mouse_pos,
                       (f"{decide} por decidir" if decide else "Nada urgente") + (f", {nuevos} sin leer" if nuevos else "") if todos else "",
                       estado.get('mi_equipo'), r_volver=_volver())
        if todos:
            _dibujar_primero(screen, estado, *todos[0], R_PRIMERO.collidepoint(mouse_pos))
            navegacion.registrar(R_PRIMERO, "Lo más urgente", principal=not sel, al_enfocar=lambda: estado.__setitem__('notif_sel', 0))
            k = MC.entrada(estado, 'notif', len(todos), 260)
            for i, (r, g, m, primero, cuantos) in enumerate(fichas):
                if primero:
                    mundo.cinta(screen, dict((c, t) for c, t, _x in GRUPOS)[g], r.x, r.y - ALTO_CINTA + 2, dict((c, x) for c, _t, x in GRUPOS)[g], 24)
                    if g != 'visto' and cuantos > 1:
                        M.texto(screen, f"{cuantos} en total", (r.right, r.y - 16), 18, 'negrita', M.TINTA, 'midright')
                navegacion.registrar(r, m['asunto'], principal=sel == i + 1, al_enfocar=lambda i=i: estado.__setitem__('notif_sel', i + 1))
                _dibujar_papel(screen, estado, r.move(round((1 - k) * 12 * (i + 1)), 0), g, m, sel == i + 1 and navegacion.activa(estado), r.collidepoint(mouse_pos))
        else:
            _dibujar_vacio(screen, mouse_pos)
        for i, (_c, t) in enumerate(CANALES):
            navegacion.registrar(rect_todos(i), t)
            _dibujar_sobre(screen, estado, i, rect_todos(i).collidepoint(mouse_pos))
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en notificaciones_screen: {e}", exc_info=True)
        return 'league_screen'
