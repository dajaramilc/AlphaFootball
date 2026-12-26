# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Correo (v3.1.0). OFICINA > CORREO.
Lista a la izquierda (no leídos en dorado), mensaje a la derecha y botón de acción que lleva a
la pantalla donde se resuelve. Teclado: ↑/↓ elegir, Enter = acción, Esc = volver.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion, rueda
import logging
from typing import Optional
import pygame

try:
    from alpha_football.ui.theme import SCREEN_W, COLORS, get_font, draw_gradient_bg, draw_panel, draw_button, draw_text
except Exception:
    SCREEN_W = 1280
    COLORS = {'blanco': (255, 255, 255)}
    def get_font(size): return pygame.font.Font(None, 24)
    def draw_gradient_bg(screen): screen.fill((10, 14, 26))
    def draw_panel(screen, rect): pygame.draw.rect(screen, (20, 26, 46), rect)
    def draw_button(screen, rect, text, hover): return rect
    def draw_text(screen, text, pos, size='md', color='blanco', shadow=True): pass

from alpha_football import correo as C
from alpha_football.ui import noticias_visual as V      # v0.4.27.0: ajuste y dibujo con negrita
from alpha_football.posiciones import texto_puestos  # noqa: E402

logger = logging.getLogger(__name__)

R_LISTA = pygame.Rect(24, 64, 552, 632)        # v3.6.0: terminan en y=696 (barra de atajos)
R_MSG = pygame.Rect(588, 64, 668, 632)
ALTO_FILA = 56
FILAS = (R_LISTA.height - 44) // ALTO_FILA


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + 3, R_LISTA.y + 40 + i * ALTO_FILA, R_LISTA.width - 14, ALTO_FILA)


def _rect_accion() -> pygame.Rect:
    return pygame.Rect(R_MSG.x + 20, R_MSG.bottom - 70, 360, 50)


R_BORRAR = pygame.Rect(R_MSG.right - 200, R_MSG.bottom - 70, 180, 50)   # v4.7.0
LINEAS_CUERPO = 18
SALTO_CUERPO = 9            # v0.4.27.0: líneas que mueve RePág / AvPág en un mensaje largo (la rueda mueve 3)
ALTO_OPCION = 46            # v0.4.10.0: botones de decisión de un evento (uno por opción, apilados)


def rects_evento(n: int) -> list:
    base = _rect_accion()
    return [pygame.Rect(base.x, base.y - (n - 1 - i) * ALTO_OPCION, 420, ALTO_OPCION - 6) for i in range(n)]


def _evento_pendiente(m: dict) -> Optional[dict]:
    ev = m.get('evento')
    return ev if ev and ev.get('resuelto') is None else None


def _borrar(estado: dict, m: dict) -> None:
    """v0.4.10.0: borrar un evento sin responder no esquiva la consecuencia: se aplica la de por defecto."""
    if _evento_pendiente(m):
        from alpha_football import eventos as EV
        EV.resolver_pendientes(estado)
    C.borrar(estado, m['id'])


def _envolver(texto: str, ancho_px: int, size: str = 'sm') -> list:
    """Parte el texto en líneas que caben en `ancho_px`; v4.7.0: respeta los saltos de párrafo (y las líneas en
    blanco). v0.4.27.0: lo que va entre '**' es negrita (el ajuste lo comparte con las noticias)."""
    return V.envolver(texto, get_font(size), ancho_px, 10 ** 4)


def _ir(estado: dict, msg: dict) -> Optional[str]:
    acc = msg.get('accion') or {}
    estado['correo_volver_id'] = msg.get('id')      # al volver, este mensaje aunque hayan llegado otros
    if acc.get('compra'):          # v3.5.0: el club aceptó tu oferta → contrato con el jugador
        from alpha_football.negociacion import reanudar_compra
        destino = reanudar_compra(estado, acc['compra'])
        if destino is None:
            estado['correo_aviso_vis'] = (msg.get('id'), estado.pop('correo_aviso', ''))
        return destino
    if acc.get('renovar'):         # v4.4.0: el jugador pide renovar → negociación de su contrato
        mi = estado.get('mi_equipo')
        j = next((x for x in getattr(mi, 'jugadores', []) or [] if x.id == acc['renovar']), None)
        if j is None:
            estado['correo_aviso_vis'] = (msg.get('id'), "Ese jugador ya no está en tu plantilla.")
            return None
        from alpha_football.negociacion import iniciar_negociacion
        return iniciar_negociacion(estado, j, None, 'renovar', 'correo_screen')
    if not acc.get('pantalla'):
        return None
    from alpha_football.ui.league_screen import _abrir
    destino = _abrir(estado, acc['pantalla'])
    if acc.get('ventana') == 'capitan' and destino == 'team_screen':
        from alpha_football.ui import capitan_ventana
        capitan_ventana.abrir(estado)
    estado['volver_notif'] = destino            # v0.4.11.0: VOLVER/ESC regresa a este mensaje
    if destino == 'league_screen':              # el destino es una pestaña del hub
        estado['volver_notif_tab'] = estado.get('hub_tab')
    if destino == 'plantilla_screen':           # v0.4.14.1: la plantilla abre con el jugador del mensaje elegido
        j = C.jugador_de(estado, msg)
        plantel = getattr(estado.get('mi_equipo'), 'jugadores', []) or []
        idx = next((i for i, x in enumerate(plantel) if x is j), None) if j is not None else None
        if idx is not None:
            estado['plantilla_sel'], estado['plantilla_centrar'] = idx, True
    return destino


def _mensajes(estado: dict) -> list:
    """v0.4.10.0: la lista del canal abierto desde NOTIFICACIONES (sin canal: toda la bandeja)."""
    cual = estado.get('correo_canal')
    return C.de_canal(estado, cual) if cual else C.bandeja(estado)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        mensajes = _mensajes(estado)
        volver_id = estado.pop('correo_volver_id', None)
        if volver_id is not None:
            estado['correo_sel'] = next((i for i, m in enumerate(mensajes) if m['id'] == volver_id),
                                        estado.get('correo_sel', 0))
            estado['nav_seguir'] = 'correo'
        sel = max(0, min(int(estado.get('correo_sel', 0) or 0), len(mensajes) - 1))
        opc = int(estado.get('correo_opc', 0) or 0)
        scroll = int(estado.get('correo_scroll', 0) or 0)            # v0.4.27.0: primera línea visible del cuerpo
        mouse_pos = pygame.mouse.get_pos()
        click = None
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEWHEEL:
                scroll -= ev.y * 3
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'notificaciones_screen'
                if ev.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                    scroll += SALTO_CUERPO if ev.key == pygame.K_PAGEDOWN else -SALTO_CUERPO
                    continue
                if ev.key in navegacion.FLECHAS and not estado.get('nav_raton') and \
                        not (navegacion.enfocado() or {'fila': 1}).get('fila'):
                    continue            # el foco está en un botón: la flecha no cambia de mensaje por debajo
                pend = _evento_pendiente(mensajes[sel]) if mensajes else None
                if pend and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):      # v0.4.10.0: elegir opción
                    opc = max(0, min(len(pend['opciones']) - 1, opc + (1 if ev.key == pygame.K_RIGHT else -1)))
                    continue
                if pend and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    from alpha_football import eventos as EV
                    EV.resolver(estado, mensajes[sel]['id'], opc)
                    opc = 0
                    continue
                if ev.key == pygame.K_DOWN:
                    sel = min(len(mensajes) - 1, sel + 1)
                    opc = 0
                elif ev.key == pygame.K_UP:
                    sel = max(0, sel - 1)
                    opc = 0
                elif ev.key == pygame.K_DELETE and mensajes:        # v4.7.0: borrar
                    _borrar(estado, mensajes[sel])
                    mensajes = _mensajes(estado)
                    sel = max(0, min(sel, len(mensajes) - 1))
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and mensajes:
                    destino = _ir(estado, mensajes[sel])
                    if destino:
                        return destino
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
        inicio = rueda.seguir(estado, 'correo_inicio', sel, FILAS, len(mensajes))
        if click:
            if _volver().collidepoint(click):
                return 'notificaciones_screen'
            for i in range(min(FILAS, len(mensajes) - inicio)):
                if _rect_fila(i).collidepoint(click):
                    sel = inicio + i
                    opc = 0
            pend = _evento_pendiente(mensajes[sel]) if (click and mensajes) else None
            if pend:                                          # v0.4.10.0: clic en una opción de la decisión
                for i, r in enumerate(rects_evento(len(pend['opciones']))):
                    if r.collidepoint(click):
                        from alpha_football import eventos as EV
                        EV.resolver(estado, mensajes[sel]['id'], i)
                        opc = 0
                click = None            # con decisión pendiente no hay botón de acción
            if click and mensajes and R_BORRAR.collidepoint(click):     # v4.7.0
                _borrar(estado, mensajes[sel])
                mensajes = _mensajes(estado)
                sel = max(0, min(sel, len(mensajes) - 1))
                click = None
            if click and mensajes and _rect_accion().collidepoint(click):
                destino = _ir(estado, mensajes[sel])
                if destino:
                    return destino
        estado['correo_sel'] = sel
        estado['correo_opc'] = opc
        if mensajes:
            if estado.get('correo_scroll_id') != mensajes[sel]['id']:      # otro mensaje: el cuerpo vuelve al principio
                estado['correo_scroll_id'] = mensajes[sel]['id']
                scroll = 0
            C.marcar_leido(estado, mensajes[sel]['id'])
        estado['correo_scroll'] = max(0, scroll)

        draw_gradient_bg(screen)
        cual = estado.get('correo_canal')
        M.cabecera(screen, {'mensaje': "Mensajes", 'correo': "Correo"}.get(cual, "Correo"), mouse_pos,
                   f"{len(mensajes)} en total  ·  {C.no_leidos(estado, cual)} sin leer",
                   estado.get('mi_equipo'), _volver())
        M.vineta(screen, R_LISTA)
        M.titulo_bloque(screen, R_LISTA, "Bandeja", "Supr borra", 40)
        M.vineta(screen, R_MSG)
        if not mensajes:
            M.vacio(screen, R_LISTA, 'sobre', "Ni una carta. Ni una factura.", "Avanza el día y ya llegarán.")
            M.vacio(screen, R_MSG, 'dormido', "Nada que leer: aprovecha y entrena.")
            return None
        pend = _evento_pendiente(mensajes[sel])        # → desde la lista: a la decisión o al botón del mensaje
        der = rects_evento(len(pend['opciones']))[max(0, min(opc, len(pend['opciones']) - 1))] if pend else \
            _rect_accion() if (mensajes[sel].get('accion') or {}).get('pantalla') else R_BORRAR
        for i, m in enumerate(mensajes[inicio:inicio + FILAS]):
            r = _rect_fila(i)
            navegacion.fila(r, 'correo', inicio + i, sel, len(mensajes), enter=True, der=der)
            color, sec = M.franja(screen, r, i, inicio + i == sel, r.collidepoint(mouse_pos))
            x = r.x + 16
            if not m.get('leido'):
                pygame.draw.circle(screen, M.ROJO, (x + 3, r.y + 38), 5)
                x += 16
            M.texto(screen, f"{C.REMITENTES.get(m['remitente'], m['remitente'])}  ·  {C.texto_fecha(m)}",   # v0.4.14.1
                    (r.x + 16, r.y + 15), 15, 'texto', sec, 'midleft', r.width - 24, 14)
            M.texto(screen, m['asunto'], (x, r.y + 38), 19, 'negrita' if not m.get('leido') else 'texto', color,
                    'midleft', r.right - x - 8, 16)
        M.deslizador(screen, (R_LISTA.right - 9, R_LISTA.y + 40, 6, FILAS * ALTO_FILA), inicio, FILAS, len(mensajes),
                     R_LISTA, lambda n: estado.__setitem__('correo_inicio', n))
        m = mensajes[sel]
        x, y = R_MSG.x + 20, R_MSG.y + 16
        M.texto(screen, f"{C.REMITENTES.get(m['remitente'], m['remitente'])}  ·  {C.texto_fecha(m)}", (x, y), 17,
                'negrita', M.GRIS)
        ancho_ficha = 0                 # v0.4.14.1: el que escribe, con su posición y su media de hoy
        j_msg = C.jugador_de(estado, m) if m.get('remitente') == 'jugador' else None
        if j_msg is not None:
            d = M.etiqueta(screen, f"{texto_puestos(j_msg)} · {j_msg.overall}", (R_MSG.right - 16, y - 2), 18, M.TINTA, 'topright')
            ancho_ficha = d.width + 16
        for k, linea in enumerate(_envolver(m['asunto'], R_MSG.width - 40 - ancho_ficha, 'md')[:2]):
            draw_text(screen, linea, (x, y + 26 + k * 30), size='md', color='dorado')
        pygame.draw.line(screen, M.TINTA, (x, y + 88), (R_MSG.right - 20, y + 88), 2)
        # v0.4.27.0: los mensajes largos (listas de jugadores con línea en blanco) se recorren con RePág / AvPág o la
        # rueda; con texto de más, la última fila del cuerpo lleva el indicador
        cuerpo = _envolver(C.formatear(estado, m), R_MSG.width - 40)
        cupo = LINEAS_CUERPO - (6 if m.get('evento') else 0)
        if len(cuerpo) > cupo:
            cupo -= 1
        scroll = max(0, min(int(estado.get('correo_scroll', 0) or 0), max(0, len(cuerpo) - cupo)))
        estado['correo_scroll'] = scroll
        M.deslizador(screen, (R_MSG.right - 12, y + 100, 6, cupo * 23), scroll, cupo, len(cuerpo),
                     R_MSG, lambda n: estado.__setitem__('correo_scroll', n))
        for k, linea in enumerate(cuerpo[scroll:scroll + cupo]):
            V.dibujar_linea(screen, linea, (x, y + 100 + k * 23), size='sm', color='blanco', shadow=True)
        if len(cuerpo) > cupo:
            M.texto(screen, f"Líneas {scroll + 1}-{min(len(cuerpo), scroll + cupo)} de {len(cuerpo)}  ·  "
                            f"RePág / AvPág o rueda del ratón para seguir", (x, y + 100 + cupo * 23), 16, 'texto', M.GRIS)
        acc = m.get('accion') or {}
        evd = m.get('evento')                              # v0.4.10.0: decisión o su resultado
        if acc.get('pantalla'):
            M.boton(screen, _rect_accion(), acc.get('texto', 'IR'), _rect_accion().collidepoint(mouse_pos),
                    principal=True)
        if evd and evd.get('resuelto') is None:
            for i, r in enumerate(rects_evento(len(evd['opciones']))):
                M.boton(screen, r, evd['opciones'][i], r.collidepoint(mouse_pos), marcado=i == opc)
                navegacion.registrar(r, al_enfocar=lambda i=i: estado.__setitem__('correo_opc', i))
        elif evd:
            elegido = evd['opciones'][evd['resuelto']] if 0 <= int(evd['resuelto']) < len(evd['opciones']) else "—"
            y0 = _rect_accion().y - 4 * 24
            M.texto(screen, f"Decidiste: {elegido}", (x, y0), 19, 'negrita', ancho=R_MSG.width - 40)
            for k, linea in enumerate(M.lineas(" · ".join(evd.get('resumen') or []), R_MSG.width - 40, 17, maximo=2)):
                M.texto(screen, linea, (x, y0 + 26 + k * 21), 17, 'texto', M.GRIS)
        draw_button(screen, R_BORRAR, "BORRAR", R_BORRAR.collidepoint(mouse_pos))
        aviso = estado.get('correo_aviso_vis')     # v3.5.0: acuerdo de compra que ya no vale
        if aviso and aviso[0] == m.get('id') and aviso[1]:
            M.texto(screen, str(aviso[1]), (_rect_accion().right + 16, _rect_accion().centery), 16, 'negrita', M.ROJO,
                    'midleft', R_BORRAR.x - _rect_accion().right - 28, 14)
        return None
    except Exception as e:
        logger.error(f"Error en correo_screen: {e}", exc_info=True)
        return 'league_screen'
