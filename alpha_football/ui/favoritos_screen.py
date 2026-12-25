# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — NEGOCIACIONES > FAVORITOS (Pygame)
Lista de los jugadores que marcaste en NEGOCIAR para ficharlos después: búsqueda por nombre,
su ficha, NEGOCIAR (fichaje con su club y con el jugador) y QUITAR DE FAVORITOS.
Teclado: ↑ ↓ elegir · Enter negociar · Supr quitar · clic en la caja para escribir · Esc volver.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, mercado_comun as MC, navegacion
import logging
from typing import Optional

import pygame

from alpha_football import negociacion as N
from alpha_football.ui import buscador_screen as B
from alpha_football.ui.buscador_screen import (
    SCREEN_W, draw_gradient_bg, draw_button,
    R_LISTA, R_FICHA, FILA_H, dibujar_boton_favorito,
)
from alpha_football.posiciones import texto_puestos  # noqa: E402

logger = logging.getLogger(__name__)

R_VOLVER = pygame.Rect(M.R_VOLVER)
R_NOMBRE = pygame.Rect(24, 104, 400, 36)
N_PROPUESTAS = 3
FILA_Y0 = B.FILA_Y0
FILAS_VISIBLES = B.FILAS_VISIBLES
COLUMNAS = B.COLUMNAS


def _rect_fila(i: int) -> pygame.Rect:
    return B._rect_fila(i)


def rects_propuestas() -> list:
    """Las tarjetas de «para empezar a seguir» (sin favoritos)."""
    return [pygame.Rect(40 + i * 408, 236, 384, 372) for i in range(N_PROPUESTAS)]


def rects_seguir() -> list:
    return [pygame.Rect(r.x + 16, r.bottom - 60, r.width - 32, 46) for r in rects_propuestas()]


R_IR = pygame.Rect(490, 632, 300, 48)


def cambios(estado: dict, items: list) -> dict:
    """{id(jugador): [frases]} con lo que cambió desde que lo sigues. Al que no tiene foto (partida vieja) se la
    toma hoy y se compara desde ahora."""
    fotos, r = N.fotos_favoritos(estado), {}
    for j, club, _et in items:
        antes = fotos.get(j.nombre_completo)
        if antes is None:
            antes = fotos[j.nombre_completo] = N.foto_favorito(j, club)
        frases = []
        dif = N.precio_fichaje(j) - int(antes.get('precio', 0) or 0)
        if abs(dif) >= 100_000:
            frases.append(f"{'+' if dif > 0 else '-'}{B._dinero(abs(dif))}")
        media = j.overall - int(antes.get('media', j.overall) or j.overall)
        if media:
            frases.append(f"{media:+d} media")
        ahora = getattr(club, 'nombre', '') or ''
        if antes.get('club') and ahora != antes['club']:
            frases.append("otro club" if ahora else "quedó libre")
        if club is not None and 0 < int(getattr(j, 'contrato_anios', 0) or 0) <= 1:
            frases.append("acaba contrato")
        r[id(j)] = frases
    return r


def propuestas(estado: dict) -> list:
    """Sin favoritos: los del ojeador para esta ventana (o, si no encontró nada, los mejores que puedes pagar)."""
    mi = estado.get('mi_equipo')
    clave = (tuple(N._clave_ventana(estado)), int(mi.balance), len(mi.jugadores))
    cache = estado.get('_fav_prop')
    if not cache or cache[0] != clave:
        try:
            lista_ = [(j, c, e) for j, c, e, _p, _m in N.recomendaciones_ojeador(estado)]
            if not lista_:
                pool = [x for x in N.pool_buscador(estado) if N.precio_fichaje(x[0]) <= mi.balance]
                lista_ = N.mejores(pool, N_PROPUESTAS)
        except Exception as e:
            logger.error(f"No se pudieron armar las propuestas de favoritos: {e}")
            lista_ = []
        cache = estado['_fav_prop'] = (clave, lista_[:N_PROPUESTAS])
    return cache[1]


def _estado(estado: dict) -> dict:
    return estado.setdefault('fav', {'nombre': '', 'texto_activo': False, 'sel': 0, 'scroll': 0})


def lista(estado: dict) -> list:
    """Favoritos vigentes filtrados por el texto de búsqueda (sin tildes ni mayúsculas)."""
    f = _estado(estado)
    favs = N.favoritos(estado)
    if not f['nombre'].strip():
        return favs
    return N.filtrar(favs, {'nombre': f['nombre']})


def _mensaje(estado, texto, color='verde') -> None:
    estado['fav_msg'] = (texto, pygame.time.get_ticks() + 3000, color)


def _negociar(estado: dict, item) -> Optional[str]:
    j, club, _et = item
    try:
        from alpha_football.market import puede_fichar
        ok, motivo = puede_fichar(estado['mi_equipo'], j, 0)
    except Exception as e:
        logger.error(f"puede_fichar falló en favoritos: {e}")
        ok, motivo = True, ""
    if ok:
        return N.iniciar_negociacion(estado, j, club, 'fichaje', 'favoritos_screen')
    _mensaje(estado, motivo, 'rojo')
    return None


def _quitar(estado: dict, item) -> None:
    N.quitar_favorito(estado, item[0])
    _mensaje(estado, f"{item[0].nombre_completo} quitado de favoritos")


def _dibujar_propuestas(screen, estado: dict, mouse_pos) -> None:
    M.texto(screen, "Todavía no le echas el ojo a nadie.", (40, 148), 40, 'titulo', ancla='midleft')
    M.texto(screen, "Estos te convienen: síguelos y aquí verás si suben, bajan o se mudan.", (40, 196), 20, 'texto',
            M.GRIS, 'midleft', 1200)
    lista_ = propuestas(estado)
    for (j, club, etiqueta), r, bs in zip(lista_, rects_propuestas(), rects_seguir()):
        M.vineta(screen, r)
        foto = pygame.Rect(r.x + 16, r.y + 16, 140, 168)
        MC.figura(screen, foto, estado, j, club)
        x, w = foto.right + 14, r.right - foto.right - 28
        M.texto(screen, j.nombre, (x, r.y + 30), 18, 'negrita', M.GRIS, 'midleft', w)
        M.texto(screen, j.apellido or j.nombre, (x, r.y + 58), 32, 'titulo', ancla='midleft', ancho=w, minimo=20)
        M.texto(screen, f"{texto_puestos(j)}, {j.edad} años", (x, r.y + 90), 18, ancla='midleft', ancho=w)
        M.insignia(screen, club, (x + 14, r.y + 128), 30)
        M.texto(screen, getattr(club, 'nombre', 'Agente libre'), (x + (36 if club else 0), r.y + 128), 17,
                'negrita', ancla='midleft', ancho=w - 36)
        M.texto(screen, f"Media {j.overall}", (r.x + 16, r.y + 214), 34, 'titulo', ancla='midleft')
        M.texto(screen, B._dinero(N.precio_fichaje(j)), (r.right - 16, r.y + 214), 34, 'titulo', ancla='midright')
        M.texto(screen, MC.comparacion(estado, j)[0], (r.x + 16, r.y + 258), 20, 'negrita', ancla='midleft',
                ancho=r.width - 32)
        M.boton(screen, bs, "SEGUIR", bs.collidepoint(mouse_pos))
    M.boton(screen, R_IR, "IR A NEGOCIAR", R_IR.collidepoint(mouse_pos), principal=True)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Pantalla de favoritos. Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        f = _estado(estado)
        estado['texto_activo'] = bool(f['texto_activo'])     # H y los atajos no se comen las letras
        res = lista(estado)
        rects = B._rects()
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        ficha_grande, teclas_ficha = bool(estado.get('ficha_mercado')), []

        eventos = list(pygame.event.get())
        if not ficha_grande:
            destino, eventos = MC.atender(estado, 'favoritos_screen', eventos)
            if destino:
                return destino
        vacia = not N._favs(estado)
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            if ficha_grande:                             # la ficha grande lo consume todo
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    click_pos = ev.pos
                elif ev.type == pygame.KEYDOWN:
                    teclas_ficha.append(ev.key)
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    click_pos = ev.pos
                elif ev.button in (4, 5) and R_LISTA.collidepoint(mouse_pos):
                    tope = max(0, len(res) - FILAS_VISIBLES)
                    f['scroll'] = max(0, min(f['scroll'] + (-1 if ev.button == 4 else 1), tope))
                    # la selección acompaña a la rueda; si no, el ajuste de abajo deshace el desplazamiento
                    f['sel'] = max(f['scroll'], min(f['sel'], f['scroll'] + FILAS_VISIBLES - 1))
            elif ev.type == pygame.KEYDOWN:
                if f['texto_activo']:
                    if ev.key == pygame.K_BACKSPACE:
                        f['nombre'] = f['nombre'][:-1]
                    elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        f['texto_activo'] = False
                    elif ev.unicode and ev.unicode.isprintable() and len(f['nombre']) < 24:
                        f['nombre'] += ev.unicode
                    f['sel'] = 0
                    continue
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    estado['texto_activo'] = False
                    return 'league_screen'
                if vacia and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    return 'buscador_screen'
                if ev.key == pygame.K_v and res:
                    estado['ficha_mercado'] = True
                elif ev.key == pygame.K_UP:
                    f['sel'] = max(0, f['sel'] - 1)
                elif ev.key == pygame.K_DOWN:
                    f['sel'] = min(max(0, len(res) - 1), f['sel'] + 1)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and res:
                    destino = _negociar(estado, res[min(f['sel'], len(res) - 1)])
                    if destino:
                        return destino
                elif ev.key == pygame.K_DELETE and res:
                    _quitar(estado, res[min(f['sel'], len(res) - 1)])
                    res = lista(estado)

        if ficha_grande:
            click_pos = B.atender_ficha(estado, res[min(f['sel'], len(res) - 1)] if res else None, teclas_ficha, click_pos)
        if click_pos:
            f['texto_activo'] = R_NOMBRE.collidepoint(click_pos)
            if R_VOLVER.collidepoint(click_pos):
                estado['texto_activo'] = False
                return 'league_screen'
            if vacia:
                if R_IR.collidepoint(click_pos):
                    return 'buscador_screen'
                for (j, _c, _e), r in zip(propuestas(estado), rects_seguir()):
                    if r.collidepoint(click_pos):
                        N.alternar_favorito(estado, j)
                        _mensaje(estado, f"Ahora sigues a {j.nombre_completo}")
                res = lista(estado)
            elif res and rects['fichar'].collidepoint(click_pos):
                destino = _negociar(estado, res[min(f['sel'], len(res) - 1)])
                if destino:
                    estado['texto_activo'] = False
                    return destino
            elif res and rects['prestamo'].collidepoint(click_pos):      # pedir a préstamo
                j, club, _et = res[min(f['sel'], len(res) - 1)]
                if club is None:
                    _mensaje(estado, "Un agente libre no se pide a préstamo: fíchalo.", 'rojo')
                else:
                    estado['texto_activo'] = False
                    return N.iniciar_negociacion(estado, j, club, 'prestamo', 'favoritos_screen')
            elif res and B.rect_ver_ficha().collidepoint(click_pos):
                estado['ficha_mercado'] = True
            elif res and rects['favorito'].collidepoint(click_pos):
                estado.pop('ficha_mercado', None)        # el que se veía ya no está en la lista
                _quitar(estado, res[min(f['sel'], len(res) - 1)])
                res = lista(estado)
            else:
                for i in range(FILAS_VISIBLES):
                    if f['scroll'] + i < len(res) and _rect_fila(i).collidepoint(click_pos):
                        f['sel'] = f['scroll'] + i

        f['sel'] = max(0, min(f['sel'], len(res) - 1))
        if f['sel'] < f['scroll']:
            f['scroll'] = f['sel']
        elif f['sel'] >= f['scroll'] + FILAS_VISIBLES:
            f['scroll'] = f['sel'] - FILAS_VISIBLES + 1
        f['scroll'] = max(0, min(f['scroll'], max(0, len(res) - FILAS_VISIBLES)))

        # --- Dibujo ---
        draw_gradient_bg(screen)
        MC.cabecera(screen, estado, 'favoritos_screen', mouse_pos, R_VOLVER)
        item = None
        if not N._favs(estado):
            _dibujar_propuestas(screen, estado, mouse_pos)
        else:
            navegacion.registrar(R_NOMBRE, campo='texto', ok_enter=True)
            M.campo(screen, R_NOMBRE, f['nombre'], f['texto_activo'], "Buscar entre tus favoritos...",
                    registrar=False)
            M.texto(screen, f"{len(N._favs(estado))} en la mira. Enter negocia, Supr lo olvida.", (24, 160), 18,
                    'texto', M.GRIS, 'midleft', 800)
            nuevos = cambios(estado, res)
            titulos = [c[0] for c in B.COLUMNAS]
            titulos[6] = "CAMBIOS"
            B.dibujar_tabla(screen, estado, res, f['sel'], f['scroll'], mouse_pos, 'favoritos', titulos,
                            extra={k: (v[0] if v else "igual") for k, v in nuevos.items()}, enter=True)
            M.deslizador(screen, (B.R_LISTA.right - 10, FILA_Y0, 6, FILAS_VISIBLES * FILA_H), f['scroll'],
                         FILAS_VISIBLES, len(res), B.R_LISTA,
                         lambda n: f.update(scroll=n, sel=max(n, min(f['sel'], n + FILAS_VISIBLES - 1))))
            if not res:
                M.vacio(screen, B.R_LISTA, 'lupa', "Ese nombre no está en tu lista negra ni en la rosa.",
                        "Borra la búsqueda para ver todos.")
            item = res[f['sel']] if res else None
            frases = nuevos.get(id(item[0])) if item else None
            B._dibujar_ficha(screen, estado, item, mouse_pos,
                             ("Desde que lo sigues", ", ".join(frases) if frases else "todo igual") if item else None)

        if estado.get('ficha_mercado'):
            B.dibujar_ficha_grande(screen, estado, item, mouse_pos)

        msg = estado.get('fav_msg')
        if msg and pygame.time.get_ticks() < msg[1]:
            M.aviso(screen, msg[0], (SCREEN_W // 2, 668), msg[2] == 'rojo')
        return None
    except Exception as e:
        logger.error(f"Error en favoritos_screen: {e}", exc_info=True)
        estado['texto_activo'] = False
        return 'league_screen'
