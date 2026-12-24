# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Noticias (v0.4.23.0). OFICINA > NOTICIAS.
Portada de periódico: a la izquierda la noticia elegida (foto, titular grande, la fecha real "sáb 12 sep 2026" y el
cuerpo; la foto se encoge si el cuerpo es largo) y a la derecha «Más noticias», las vigentes (primero las más recientes,
dentro del mismo día las más importantes). Arriba, la barra de secciones del juego.
Al elegir una noticia se marca leída. Si trae `accion` ({'pantalla', 'texto'}) hay un botón que navega allí.
v0.4.27.0: si la noticia trata de jugadores hay un botón VER FICHA (Enter): abre su ficha en un overlay
(`ui/ficha_jugador.dibujar_ficha`; ← → pasan de un jugador a otro cuando son varios). El cuerpo admite negrita
('**Nombre**') y baja la letra / aprieta las líneas en blanco para que las listas largas quepan.
Teclado: ↑ ↓ elegir · RePág AvPág saltar 10 · Inicio / Fin · Enter ver ficha o ir al botón · Esc volver.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
import logging
from typing import Optional

import pygame

from alpha_football import noticias as N
from alpha_football.ui import noticias_visual as V

try:
    from alpha_football.ui.theme import (SCREEN_W, COLORS, get_font, draw_gradient_bg, draw_panel,
                                         draw_button, draw_text)
except Exception:
    SCREEN_W = 1280
    COLORS = {}
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect)
    def draw_button(screen, rect, text, hover): return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

logger = logging.getLogger(__name__)

R_DETALLE = pygame.Rect(20, 64, 820, 626)
R_LISTA = pygame.Rect(856, 64, 404, 626)
ALTO_FOTO = (150, 400)                                 # la foto de portada: mínimo y máximo
R_TEXTO = pygame.Rect(42, 64 + ALTO_FOTO[0] + 12, 570, 626 - ALTO_FOTO[0] - 24)     # fecha y cuerpo, con la foto mínima
ALTO_FECHA = 28
RENGLONES_PROSA = 2                 # hasta aquí el cuerpo es prosa, no una tabla
R_ACCION = pygame.Rect(636, 634, 184, 42)
R_OVERLAY_FICHA = pygame.Rect(30, 24, 1220, 664)       # la ficha grande de un jugador de la noticia
ALTO_CABECERA = 42
ALTO_FILA = 89
FILAS_VISIBLES = 6
ANCHO_MINI = 118                                       # la foto de cada fila
AVISO_MS = 3000


def _volver() -> pygame.Rect:
    return pygame.Rect(R_LISTA.right - 134, R_LISTA.bottom - 43, 124, 34)


def tiene_jugadores(n: Optional[dict]) -> bool:
    """v0.4.27.0: la noticia trata de al menos un jugador (guarda sus ids)."""
    return bool(n and n.get('jugadores_ids'))


def rect_ver_ficha(n: Optional[dict] = None) -> pygame.Rect:
    """v0.4.27.0: el botón VER FICHA ocupa el sitio del botón de acción; si la noticia trae los dos, va encima."""
    if n and n.get('accion'):
        return pygame.Rect(R_ACCION.x, R_ACCION.y - 50, R_ACCION.width, R_ACCION.height)
    return pygame.Rect(R_ACCION)


def rects_overlay_ficha() -> dict:
    """v0.4.27.0: botones del overlay de la ficha: favoritos, jugador anterior / siguiente y cerrar."""
    r = R_OVERLAY_FICHA
    y = r.bottom - 58
    return {'favorito': pygame.Rect(r.x + 18, y, 300, 44), 'anterior': pygame.Rect(r.right - 368, y, 70, 44),
            'cerrar': pygame.Rect(r.right - 288, y, 190, 44), 'siguiente': pygame.Rect(r.right - 88, y, 70, 44)}


def abrir_ficha(estado: dict, noticia: Optional[dict]) -> bool:
    """v0.4.27.0: abre el overlay con la ficha del primer jugador de la noticia que todavía existe. False (con un
    aviso breve) si ninguno sigue en el juego."""
    if not tiene_jugadores(noticia):
        return False
    try:
        refs = N.jugadores_de(estado, noticia)
    except Exception as e:
        logger.error(f"noticias_screen: no se pudo buscar a los jugadores de la noticia: {e}", exc_info=True)
        refs = []
    if not refs:
        estado['noticias_aviso'] = ("Ese jugador ya no está en el juego.", pygame.time.get_ticks() + AVISO_MS)
        return False
    estado['_noticias_ficha'] = {'refs': refs, 'idx': 0}
    return True


def _dibujar_overlay_ficha(screen, estado: dict, mouse_pos) -> None:
    """v0.4.27.0: velo oscuro, la ficha del jugador y los botones ← CERRAR →."""
    datos = estado.get('_noticias_ficha') or {}
    refs = datos.get('refs') or []
    if not refs:
        return
    idx = max(0, min(int(datos.get('idx', 0) or 0), len(refs) - 1))
    jugador, club = refs[idx]
    M.velo(screen)
    try:
        from alpha_football.ui.ficha_jugador import dibujar_ficha
        dibujar_ficha(screen, R_OVERLAY_FICHA, jugador, club=club, libre=56)
    except Exception as e:
        logger.error(f"noticias_screen: no se pudo dibujar la ficha: {e}", exc_info=True)
    rs = rects_overlay_ficha()
    from alpha_football.ui import ficha_jugador as FJ
    FJ.dibujar_boton_favorito(screen, rs['favorito'], estado, jugador, mouse_pos)      # AGREGAR / QUITAR DE FAVORITOS
    aviso = datos.get('msg')
    pistas = ([f"Jugador {idx + 1} de {len(refs)}", "← → cambiar"] if len(refs) > 1 else []) \
        + (["F favorito"] if FJ.puede_ser_favorito(estado, jugador) else [])
    if aviso and pygame.time.get_ticks() < aviso[1]:
        M.texto(screen, aviso[0], (rs['favorito'].right + 20, rs['cerrar'].centery), 18, 'negrita', ancla='midleft', ancho=500)
    elif pistas:
        M.texto(screen, "  ·  ".join(pistas), (rs['favorito'].right + 20, rs['cerrar'].centery), 17, color=M.GRIS, ancla='midleft',
                ancho=500)
    if len(refs) > 1:
        draw_button(screen, rs['anterior'], "←", rs['anterior'].collidepoint(mouse_pos))
        draw_button(screen, rs['siguiente'], "→", rs['siguiente'].collidepoint(mouse_pos))
    draw_button(screen, rs['cerrar'], "CERRAR (Esc)", rs['cerrar'].collidepoint(mouse_pos))


def _favorito_del_overlay(estado: dict, datos: dict, idx: int) -> None:
    """v0.4.27.0: F / clic en el botón: agrega o quita de favoritos al jugador que muestra la ficha (sin duplicar;
    los de tu plantilla no se siguen) y deja el aviso en la ventana unos segundos."""
    refs = datos.get('refs') or []
    if not refs:
        return
    from alpha_football.ui import ficha_jugador as FJ
    texto = FJ.alternar_favorito(estado, refs[max(0, min(idx, len(refs) - 1))][0])
    if texto:
        datos['msg'] = (texto, pygame.time.get_ticks() + AVISO_MS)


def _manejar_overlay_ficha(estado: dict, tecla=None, click=None) -> None:
    """v0.4.27.0: el overlay de la ficha se come las teclas y los clics: Esc / Enter / clic fuera lo cierran."""
    datos = estado.get('_noticias_ficha') or {}
    n = len(datos.get('refs') or [])
    idx = int(datos.get('idx', 0) or 0)
    rs = rects_overlay_ficha()
    cerrar = False
    if tecla is not None:
        if tecla in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            cerrar = True
        elif tecla in (pygame.K_LEFT, pygame.K_UP) and n > 1:
            idx = (idx - 1) % n
        elif tecla in (pygame.K_RIGHT, pygame.K_DOWN) and n > 1:
            idx = (idx + 1) % n
        elif tecla == pygame.K_f:
            _favorito_del_overlay(estado, datos, idx)
    elif click is not None:
        if n > 1 and rs['anterior'].collidepoint(click):
            idx = (idx - 1) % n
        elif n > 1 and rs['siguiente'].collidepoint(click):
            idx = (idx + 1) % n
        elif rs['favorito'].collidepoint(click):
            _favorito_del_overlay(estado, datos, idx)
        elif rs['cerrar'].collidepoint(click) or not R_OVERLAY_FICHA.collidepoint(click):
            cerrar = True
    if cerrar:
        estado.pop('_noticias_ficha', None)
    else:
        datos['idx'] = idx


def rect_fila(i: int) -> pygame.Rect:
    """Fila visible i de la lista."""
    return pygame.Rect(R_LISTA.x + 3, R_LISTA.y + ALTO_CABECERA + i * ALTO_FILA, R_LISTA.width - 6, ALTO_FILA)


def abrir(estado: dict, noticia_id=None) -> str:
    """Abre la pantalla; con `noticia_id` esa noticia queda elegida (y leída)."""
    if noticia_id is not None:
        estado['noticias_sel_id'] = noticia_id
    estado.pop('_noticias_activas', None)
    estado.pop('_noticias_ficha', None)
    return 'noticias_screen'


def _activas(estado: dict) -> list:
    """Las noticias vigentes, recalculadas solo cuando cambia la lista (recorrer el calendario cuesta)."""
    lista = N.lista(estado)
    clave = (len(lista), lista[0]['id'] if lista else None)
    cache = estado.get('_noticias_activas')
    if not cache or cache[0] != clave:
        cache = (clave, N.activas(estado))
        estado['_noticias_activas'] = cache
    return cache[1]


def _a_la_vista(estado: dict, sel: int, total: int) -> None:
    desde = int(estado.get('noticias_scroll', 0) or 0)
    if sel < desde:
        desde = sel
    elif sel >= desde + FILAS_VISIBLES:
        desde = sel - FILAS_VISIBLES + 1
    estado['noticias_scroll'] = max(0, min(desde, max(0, total - FILAS_VISIBLES)))


def _dibujar_lista(screen, estado: dict, lista: list, sel: int, mouse_pos) -> None:
    M.vineta(screen, R_LISTA)
    cab = pygame.Rect(R_LISTA.x, R_LISTA.y, R_LISTA.width, ALTO_CABECERA)
    pygame.draw.rect(screen, M.TINTA, cab)
    M.texto(screen, "Más noticias", (cab.x + 14, cab.centery), 28, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, f"{sum(1 for n in lista if not n.get('leida'))} sin leer", (cab.right - 14, cab.centery), 17,
            'negrita', M.PAPEL, 'midright')
    draw_button(screen, _volver(), "VOLVER", _volver().collidepoint(mouse_pos))
    if not lista:
        M.parrafo(screen, "No hay noticias vigentes. Caducan a las 3 jornadas y llegan nuevas con cada jornada.",
                  (R_LISTA.x + 16, cab.bottom + 18, R_LISTA.width - 32, 120), 19)
        return
    desde = int(estado.get('noticias_scroll', 0) or 0)
    for fila, n in enumerate(lista[desde:desde + FILAS_VISIBLES]):
        r = rect_fila(fila)
        if desde + fila == sel or r.collidepoint(mouse_pos):
            pygame.draw.rect(screen, M.TONO, r)
        screen.blit(V.foto(n, ANCHO_MINI, r.height), r.topleft)
        if desde + fila == sel:
            pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 7, r.height))
        pygame.draw.line(screen, M.TINTA, (r.x + ANCHO_MINI, r.y), (r.x + ANCHO_MINI, r.bottom - 1), 2)
        pygame.draw.line(screen, M.TINTA, (r.x, r.bottom - 1), (r.right - 1, r.bottom - 1), 2)
        x = r.x + ANCHO_MINI + 10
        d = M.etiqueta(screen, N.etiqueta(n), (x, r.y + 6), 13, ancho=160)
        draw_text(screen, N.fecha_texto(n, largo=False), (d.right + 8, r.y + 8), size='xs', color='azul', shadow=False)
        ls, px = M.lineas_que_caben(N.sin_marcas(n.get('titular')), r.right - x - 10, 21, 'titulo', 2, 16)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (x, r.y + 33 + i * 24), px, 'titulo')
        if not n.get('leida'):
            pygame.draw.circle(screen, M.ROJO, (r.right - 14, r.y + 17), 6)
    M.deslizador(screen, (R_LISTA.right - 7, rect_fila(0).y, 5, FILAS_VISIBLES * ALTO_FILA), desde, FILAS_VISIBLES,
                 len(lista), R_LISTA, lambda n: estado.__setitem__('noticias_scroll', n))
    pie = R_LISTA.bottom - 26
    M.texto(screen, f"{desde + 1}-{min(len(lista), desde + FILAS_VISIBLES)} de {len(lista)}", (R_LISTA.x + 14, pie), 16,
            'negrita', ancla='midleft')
    M.texto(screen, "RePág AvPág: saltar", (R_LISTA.x + 100, pie), 15, 'texto', M.GRIS, 'midleft')


def _cuerpo_ajustado(cuerpo, ancho: int, disponible: int) -> tuple:
    """v0.4.27.0: (tamaño de letra, líneas, alto de una línea en blanco) para que el cuerpo quepa en `disponible`
    px de alto. Prueba 'sm', 'xs' y 'xs' con las líneas en blanco a la mitad: se queda con la primera donde todo
    cabe sin partir ningún renglón; si en ninguna, con la primera donde cabe aunque parta renglones; y si ni así,
    recorta con "…". (Antes: solo 'sm' → 'xs', con las líneas en blanco a altura completa.)"""
    if len(str(cuerpo or '').splitlines()) <= RENGLONES_PROSA:          # prosa corta: letra cómoda aunque parta renglones
        for tam in ('md', 'sm'):
            f = get_font(tam)
            lineas = V.envolver(cuerpo, f, ancho, 10 ** 4)
            if len(lineas) * f.get_linesize() <= disponible:
                return tam, lineas, f.get_linesize()
    primera = None
    for tam, mitad in (('sm', False), ('xs', False), ('xs', True)):
        f = get_font(tam)
        paso = f.get_linesize()
        blanco = max(1, paso // 2) if mitad else paso
        lineas = V.envolver(cuerpo, f, ancho, 10 ** 4)
        propias = len(V.envolver(cuerpo, f, 10 ** 6, 10 ** 4))        # renglones del texto sin partir ninguno
        alto = sum(paso if ln else blanco for ln in lineas)
        if alto <= disponible:
            if len(lineas) == propias:
                return tam, lineas, blanco
            if primera is None:
                primera = (tam, lineas, blanco)
    if primera is not None:
        return primera
    f = get_font('xs')
    paso, blanco = f.get_linesize(), max(1, f.get_linesize() // 2)
    lineas, alto, quedan = V.envolver(cuerpo, f, ancho, 10 ** 4), 0, []
    for ln in lineas:
        alto += paso if ln else blanco
        if alto > disponible:
            break
        quedan.append(ln)
    if quedan and len(quedan) < len(lineas):
        quedan[-1] = V._con_elipsis(quedan[-1], f, ancho) if quedan[-1] else "…"
    return 'xs', quedan or lineas[:1], blanco


def _dibujar_detalle(screen, n: Optional[dict], mouse_pos) -> None:
    M.vineta(screen, R_DETALLE)
    if not n:
        M.texto(screen, "Hoy no hay portada.", (R_DETALLE.x + 24, R_DETALLE.y + 24), 34, 'titulo')
        M.texto(screen, "El periodista se fue a almorzar. Juega una jornada y vuelve.", (R_DETALLE.x + 24, R_DETALLE.y + 74), 19)
        return
    ficha, accion = tiene_jugadores(n), n.get('accion')
    ancho = R_TEXTO.width if ficha or accion else R_DETALLE.width - 44
    tam_c, lineas, hueco = _cuerpo_ajustado(n.get('cuerpo'), ancho, R_TEXTO.height - ALTO_FECHA)
    paso = get_font(tam_c).get_linesize()
    alto_cuerpo = sum(paso if ln else hueco for ln in lineas)
    sobra = R_TEXTO.height - ALTO_FECHA - alto_cuerpo
    alto = max(ALTO_FOTO[0], min(ALTO_FOTO[1], ALTO_FOTO[0] + sobra))
    marco = pygame.Rect(R_DETALLE.x + 3, R_DETALLE.y + 3, R_DETALLE.width - 6, alto)
    screen.blit(V.foto(n, marco.width, marco.height), marco.topleft)
    pygame.draw.line(screen, M.TINTA, (marco.x, marco.bottom), (marco.right - 1, marco.bottom), 3)
    # el titular, en un corte de papel sobre la foto
    ls, px = M.lineas_que_caben(N.sin_marcas(n.get('titular')), 640, 46 if alto > 230 else 34, 'titulo', 2, 22)
    renglon = M.fuente(px, 'titulo').get_linesize()
    ancho_t = max(M.fuente(px, 'titulo').size(x)[0] for x in ls) if ls else 0
    hoja = pygame.Rect(marco.x, marco.bottom - renglon * len(ls) - 12, ancho_t + 64, renglon * len(ls) + 12)
    M.poligono(screen, [hoja.topleft, (hoja.right, hoja.y), (hoja.right - 26, hoja.bottom - 1), (hoja.x, hoja.bottom - 1)],
               M.PAPEL)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (R_TEXTO.x, hoja.y + 8 + i * renglon), px, 'titulo')
    M.etiqueta(screen, N.etiqueta(n), marco.topleft, 16)
    x, y = R_TEXTO.x, marco.bottom + 12
    draw_text(screen, N.fecha_texto(n), (x, y), size='sm', color='azul')
    y += ALTO_FECHA
    for ln in lineas:
        plano = N.sin_marcas(ln)
        es_seccion = N.NEGRITA not in ln and 0 < len(plano) <= 16 and plano.isupper()   # PORTERO, DEFENSAS...
        V.dibujar_linea(screen, f"{N.NEGRITA}{plano}{N.NEGRITA}" if es_seccion else ln, (x, y), size=tam_c)
        y += paso if ln else hueco
    if ficha:
        r_f = rect_ver_ficha(n)
        M.boton(screen, r_f, "Ver ficha (Enter)", r_f.collidepoint(mouse_pos), px=18)
    if accion:
        M.boton(screen, R_ACCION, str(accion.get('texto') or "Abrir"), R_ACCION.collidepoint(mouse_pos), principal=True, px=18)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        lista = _activas(estado)
        total = len(lista)
        sel = int(estado.get('noticias_sel', 0) or 0)
        objetivo = estado.pop('noticias_sel_id', None)
        if objetivo is not None:
            sel = next((i for i, n in enumerate(lista) if n.get('id') == objetivo), sel)
        mouse_pos = pygame.mouse.get_pos()
        click = None
        rueda = 0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if estado.get('_noticias_ficha') and ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                # v0.4.27.0: con la ficha abierta, ella se queda con las teclas y los clics
                if ev.type == pygame.KEYDOWN:
                    _manejar_overlay_ficha(estado, tecla=ev.key)
                elif ev.button == 1:
                    _manejar_overlay_ficha(estado, click=ev.pos)
                continue
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key == pygame.K_UP:
                    sel -= 1
                elif ev.key == pygame.K_DOWN:
                    sel += 1
                elif ev.key == pygame.K_PAGEUP:
                    sel -= 10
                elif ev.key == pygame.K_PAGEDOWN:
                    sel += 10
                elif ev.key == pygame.K_HOME:
                    sel = 0
                elif ev.key == pygame.K_END:
                    sel = total - 1
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    elegida = lista[max(0, min(sel, total - 1))] if total else None
                    if abrir_ficha(estado, elegida):              # v0.4.27.0: la noticia de un jugador abre su ficha
                        continue
                    accion = elegida.get('accion') if elegida else None
                    if accion and accion.get('pantalla'):
                        estado['noticias_sel'] = max(0, min(sel, total - 1))
                        return accion['pantalla']
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
            elif ev.type == pygame.MOUSEWHEEL:
                rueda -= ev.y
        sel = max(0, min(sel, max(0, total - 1)))
        if objetivo is not None or sel != int(estado.get('noticias_sel', 0) or 0):
            _a_la_vista(estado, sel, total)
        if rueda:
            estado['noticias_scroll'] = max(0, min(int(estado.get('noticias_scroll', 0) or 0) + rueda,
                                                   max(0, total - FILAS_VISIBLES)))
        if click:
            if _volver().collidepoint(click):
                return 'league_screen'
            seccion = M.seccion_en(click)
            if seccion:
                return M.ir_a_seccion(estado, seccion, 'noticias_screen')
            desde = int(estado.get('noticias_scroll', 0) or 0)
            for fila in range(min(FILAS_VISIBLES, max(0, total - desde))):
                if rect_fila(fila).collidepoint(click):
                    sel = desde + fila
                    break
            else:
                elegida = lista[sel] if total else None
                if tiene_jugadores(elegida) and rect_ver_ficha(elegida).collidepoint(click):
                    abrir_ficha(estado, elegida)                  # v0.4.27.0: botón VER FICHA
                else:
                    accion = elegida.get('accion') if elegida else None
                    if accion and accion.get('pantalla') and R_ACCION.collidepoint(click):
                        estado['noticias_sel'] = sel
                        return accion['pantalla']
        estado['noticias_sel'] = sel
        if click:
            _a_la_vista(estado, sel, total)
        actual = lista[sel] if total else None
        if actual:
            N.marcar_leida(estado, actual['id'])

        draw_gradient_bg(screen)
        from alpha_football import correo
        M.barra_nav(screen, 'oficina', mouse_pos, correo.no_leidos(estado))
        _dibujar_lista(screen, estado, lista, sel, mouse_pos)
        _dibujar_detalle(screen, actual, mouse_pos)
        aviso = estado.get('noticias_aviso')
        if aviso and pygame.time.get_ticks() < aviso[1]:
            M.aviso(screen, aviso[0], (R_DETALLE.centerx, 660), malo=True)
        if estado.get('_noticias_ficha'):
            _dibujar_overlay_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en noticias_screen: {e}", exc_info=True)
        return 'league_screen'
