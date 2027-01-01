# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Correo (v3.1.0). OFICINA > CORREO.
La bandeja clavada en el corcho (cada mensaje con la cara o el escudo de quien escribe; encima, lo que espera tu
respuesta) y la carta abierta, con su foto, su sello y el botón que lleva a donde se resuelve.
Los mensajes personales (jugadores y presidente) no se leen aquí: tienen su chat (chat_screen.py, ver correo.retorno).
Teclado: ↑/↓ elegir, Enter = acción, V = ficha del jugador, Esc = volver.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import correo as C
from alpha_football.posiciones import texto_puestos
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, noticias_visual as V, oficina_comun as O, rueda
from alpha_football.ui.theme import get_font

logger = logging.getLogger(__name__)

R_CARTA = pygame.Rect(474, 66, 782, 630)       # el papel; termina en y=696 (barra de atajos)
R_MSG = R_CARTA.inflate(-24, 0)                # lo escrito
R_LISTA = pygame.Rect(24, 66, 428, 630)
R_FOTO = pygame.Rect(R_CARTA.x + 30, R_CARTA.y + 22, 132, 148)
R_AVISO = pygame.Rect(R_LISTA.x, R_LISTA.y, R_LISTA.width - 14, 60)       # lo que espera respuesta, encima de la bandeja
ALTO_FILA = 70
Y_CUERPO = R_CARTA.y + 200


def _visibles(hay_aviso: bool) -> int:
    return (R_LISTA.height - (R_AVISO.height + 10 if hay_aviso else 0)) // ALTO_FILA


def _rect_fila(i: int, hay_aviso: bool = False) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x, R_LISTA.y + (R_AVISO.height + 10 if hay_aviso else 0) + i * ALTO_FILA, R_LISTA.width - 14, ALTO_FILA - 7)


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _rect_accion() -> pygame.Rect:
    return pygame.Rect(R_MSG.x + 20, R_MSG.bottom - 70, 400, 50)


R_BORRAR = pygame.Rect(R_MSG.right - 200, R_MSG.bottom - 70, 180, 50)   # v4.7.0
LINEAS_CUERPO = 15
ALTO_LINEA = 23
SALTO_CUERPO = 9            # v0.4.27.0: líneas que mueve RePág / AvPág en un mensaje largo (la rueda mueve 3)
ALTO_OPCION = 50            # v0.4.10.0: botones de decisión de un evento (uno por opción, apilados)


def rects_evento(n: int) -> list:
    base = _rect_accion()
    return [pygame.Rect(base.x, base.y - (n - 1 - i) * ALTO_OPCION, 480, ALTO_OPCION - 6) for i in range(n)]


def _evento_pendiente(m: dict) -> Optional[dict]:
    ev = m.get('evento')
    return ev if O.pendiente(m) else None


def _borrar(estado: dict, m: dict) -> None:
    """v0.4.10.0: borrar un evento sin responder no esquiva la consecuencia: se aplica la de por defecto."""
    if _evento_pendiente(m):
        from alpha_football import eventos as EV
        EV.resolver_pendientes(estado, forzar_rescate=True)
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
    if destino == 'mira_screen':
        from alpha_football.ui import mira_screen
        mira_screen.mostrar(estado, acc.get('trato'))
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


def _abrir_ficha(estado: dict, m: dict) -> None:
    j, club, _ajeno = O.de_quien(estado, m)
    MC.abrir_ficha(estado, j, club)


def _boton_derecho(m: dict, opc: int) -> pygame.Rect:
    """A dónde lleva → desde la bandeja: a la decisión o al botón del mensaje."""
    pend = _evento_pendiente(m)
    if pend:
        return rects_evento(len(pend['opciones']))[max(0, min(opc, len(pend['opciones']) - 1))]
    return _rect_accion() if (m.get('accion') or {}).get('pantalla') else R_BORRAR


# ════════════════════════════════════════════════════════════ la bandeja
def _dibujar_aviso(screen, estado: dict, esperan: list, mouse_pos) -> None:
    """El papel rojo que tapa la bandeja mientras alguien espere respuesta."""
    n, m = len(esperan), esperan[0]
    encima = R_AVISO.collidepoint(mouse_pos)
    pygame.draw.rect(screen, O.SOMBRA, R_AVISO.move(4, 5))
    pygame.draw.rect(screen, (206, 14, 52) if encima else M.ROJO, R_AVISO)
    O.remitente(screen, (R_AVISO.x + 6, R_AVISO.y + 6, 48, 48), estado, m, 1.5)
    M.texto(screen, "Espera tu respuesta" if n == 1 else f"{n} esperan tu respuesta", (R_AVISO.x + 68, R_AVISO.y + 20), 28, 'titulo', M.PAPEL,
            'midleft', R_AVISO.width - 80)
    M.texto(screen, "Si no decides, se decide solo. Y mal.", (R_AVISO.x + 68, R_AVISO.y + 44), 16, 'negrita', M.PAPEL, 'midleft', R_AVISO.width - 80,
            MC.minimo())
    navegacion.registrar(R_AVISO, "Espera tu respuesta")
    O.chincheta(screen, R_AVISO.right - 16, R_AVISO.y + 6, M.TINTA)


def _dibujar_fila(screen, estado: dict, m: dict, r: pygame.Rect, elegida: bool, encima: bool) -> None:
    nuevo = not m.get('leido')
    O.tira(screen, r, elegida, encima, O.CREMA if nuevo else O.HUESO)
    O.remitente(screen, (r.x + 8, r.y + 7, 49, 49), estado, m, 1.5)
    if nuevo:
        pygame.draw.circle(screen, M.ROJO, (r.x + 57, r.y + 9), 7)
        pygame.draw.circle(screen, M.PAPEL, (r.x + 57, r.y + 9), 7, 2)
    x, ancho = r.x + 72, r.right - r.x - 80
    if _evento_pendiente(m):
        ancho -= M.etiqueta(screen, "Decide", (r.right - 6, r.y + 6), 15, M.ROJO, 'topright').width + 8
    ls, px = M.lineas_que_caben(str(m['asunto']), ancho, 18, 'negrita', 2, MC.minimo(15))
    y = r.y + (12 if len(ls) > 1 else 20)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, y + i * 18), px, 'negrita', M.TINTA, 'midleft', ancho + 4, MC.minimo())
    M.texto(screen, C.texto_fecha(m), (x, r.bottom - 13), 15, 'texto', O.CAFE, 'midleft', ancho, MC.minimo())


def _dibujar_bandeja(screen, estado: dict, mensajes: list, sel: int, opc: int, inicio: int, esperan: list, mouse_pos) -> None:
    hay, n = bool(esperan), _visibles(bool(esperan))
    if hay:
        _dibujar_aviso(screen, estado, esperan, mouse_pos)
    der, arriba = _boton_derecho(mensajes[sel], opc), _rect_fila(0, hay).y
    M.deslizador(screen, (R_LISTA.right - 7, arriba, 6, R_LISTA.bottom - arriba - 7), inicio, n, len(mensajes), R_LISTA,
                 lambda v: estado.__setitem__('correo_inicio', v))
    for i, m in enumerate(mensajes[inicio:inicio + n]):
        r = _rect_fila(i, hay)
        navegacion.fila(r, 'correo', inicio + i, sel, len(mensajes), enter=True, der=der)
        _dibujar_fila(screen, estado, m, r, inicio + i == sel, r.collidepoint(mouse_pos))


# ════════════════════════════════════════════════════════════ la carta
def _papel_de_carta(screen, dx: int = 0) -> pygame.Rect:
    O.torcida(screen, R_CARTA.move(-3, 0).inflate(-14, -10), O.HUESO, 5)
    r = mundo.hoja(screen, O.SECCION, R_CARTA.move(dx, 0), O.CREMA)
    O.chincheta(screen, r.centerx, r.y + 10)
    return r


def _dibujar_carta(screen, estado: dict, m: dict, opc: int, mouse_pos) -> None:
    k = MC.entrada(estado, 'carta', m.get('id'))
    dx = round((1 - k) * 22)
    r = _papel_de_carta(screen, dx)
    j, _club, _ajeno = O.de_quien(estado, m)
    foto = R_FOTO.move(dx, 0)
    pygame.draw.rect(screen, O.SOMBRA, foto.inflate(12, 12).move(3, 4))
    pygame.draw.rect(screen, M.PAPEL, foto.inflate(12, 12))
    O.remitente(screen, foto, estado, m)
    if j is not None:
        navegacion.registrar(R_FOTO, "Ficha")
        encima = R_FOTO.collidepoint(mouse_pos)
        pie = pygame.Rect(foto.x, foto.bottom - 24, foto.width, 24)
        pygame.draw.rect(screen, M.ROJO if encima else M.TINTA, pie)
        M.texto(screen, "Ficha (V)", pie.center, 16, 'negrita', M.PAPEL, 'center', pie.width - 6, MC.minimo())
    # membrete: quién, el sello con la fecha y el asunto en grande
    x, fin = foto.right + 28, r.right - 30
    O.matasellos(screen, C.texto_fecha(m), (fin - 80, r.y + 46), 34)
    quien = O.nombre_remitente(estado, m)
    MC.nombre(screen, quien, (x, r.y + 36), 22, 'negrita', M.TINTA, 'midleft', fin - 150 - x)
    cargo = C.REMITENTES.get(m.get('remitente'), '')
    if m.get('remitente') == 'jugador' and j is not None:
        cargo = f"{texto_puestos(j)} · {j.overall}"
    if cargo and cargo != quien:
        M.texto(screen, cargo, (x, r.y + 60), 17, 'texto', O.CAFE, 'midleft', fin - 150 - x, MC.minimo())
    O.titular(screen, m['asunto'], (x, r.y + 90, fin - x, 88), 42, 2, minimo=20)
    pygame.draw.line(screen, M.TINTA, (R_MSG.x + 20 + dx, r.y + 187), (R_MSG.right - 20 + dx, r.y + 187), 3)

    acc, evd = m.get('accion') or {}, m.get('evento')
    if _evento_pendiente(m):
        limite = rects_evento(len(evd['opciones']))[0].y - 30
    else:
        limite = _rect_accion().y - (104 if evd else 14)
    _dibujar_cuerpo(screen, estado, m, R_MSG.x + 20 + dx, limite, quien)

    if acc.get('pantalla') and not _evento_pendiente(m):
        M.boton(screen, _rect_accion(), acc.get('texto', 'IR'), _rect_accion().collidepoint(mouse_pos), principal=True)
    if _evento_pendiente(m):
        rs = rects_evento(len(evd['opciones']))
        M.texto(screen, "Tú decides:", (rs[0].x, rs[0].y - 14), 18, 'negrita', M.ROJO, 'midleft')
        for i, q in enumerate(rs):
            M.boton(screen, q, evd['opciones'][i], q.collidepoint(mouse_pos), marcado=i == opc)
            navegacion.registrar(q, al_enfocar=lambda i=i: estado.__setitem__('correo_opc', i))
    elif evd:
        elegido = evd['opciones'][evd['resuelto']] if 0 <= int(evd['resuelto']) < len(evd['opciones']) else "nada"
        x, y = R_MSG.x + 20, _rect_accion().y - 92
        pygame.draw.rect(screen, O.HUESO, (x, y, R_MSG.width - 40, 80))
        pygame.draw.rect(screen, M.ROJO, (x, y, 6, 80))
        M.texto(screen, f"Decidiste: {elegido}", (x + 20, y + 18), 20, 'negrita', M.TINTA, 'midleft', R_MSG.width - 70)
        for i, ln in enumerate(M.lineas(", ".join(evd.get('resumen') or []), R_MSG.width - 70, 17, maximo=2)):
            M.texto(screen, ln, (x + 20, y + 42 + i * 21), 17, 'texto', O.CAFE, 'midleft')
    M.boton(screen, R_BORRAR, "BORRAR (Supr)", R_BORRAR.collidepoint(mouse_pos), px=18)
    aviso = estado.get('correo_aviso_vis')     # v3.5.0: acuerdo de compra que ya no vale
    if aviso and aviso[0] == m.get('id') and aviso[1]:
        x = _rect_accion().right + 14
        for i, ln in enumerate(M.lineas_que_caben(str(aviso[1]), R_BORRAR.x - x - 12, 16, 'negrita', 3, 14)[0]):
            M.texto(screen, ln, (x, _rect_accion().y + 8 + i * 18), 16, 'negrita', M.ROJO, 'midleft', R_BORRAR.x - x - 8, 14)


def _dibujar_cuerpo(screen, estado: dict, m: dict, x: int, limite: int, quien: str) -> None:
    """El texto: el corto, con letra cómoda y firmado; el largo se recorre con RePág / AvPág o la rueda."""
    texto, ancho = C.formatear(estado, m), R_MSG.width - 40
    grande = _envolver(texto, ancho, 'md')
    paso = get_font('md').get_linesize()
    if Y_CUERPO + len(grande) * paso <= limite:
        for i, ln in enumerate(grande):
            V.dibujar_linea(screen, ln, (x, Y_CUERPO + i * paso), size='md')
        y = Y_CUERPO + len(grande) * paso + 34
        if y + 24 <= limite:
            O.firma(screen, x + 8, y, 150, quien)
        estado['correo_scroll'] = 0
        return
    cuerpo = _envolver(texto, ancho)
    paso = max(ALTO_LINEA, get_font('sm').get_linesize())
    cupo = max(1, (limite - Y_CUERPO) // paso)
    if len(cuerpo) > cupo:
        cupo -= 1
    scroll = estado['correo_scroll'] = max(0, min(int(estado.get('correo_scroll', 0) or 0), max(0, len(cuerpo) - cupo)))
    M.deslizador(screen, (R_CARTA.right - 14, Y_CUERPO, 6, cupo * paso), scroll, cupo, len(cuerpo),
                 R_MSG, lambda n: estado.__setitem__('correo_scroll', n))
    for i, ln in enumerate(cuerpo[scroll:scroll + cupo]):
        V.dibujar_linea(screen, ln, (x, Y_CUERPO + i * paso), size='sm')
    if len(cuerpo) > cupo:
        resto = len(cuerpo) - scroll - cupo
        M.texto(screen, f"Sigue {resto} renglones más abajo: rueda o AvPág" if resto else "Fin de la carta", (x, Y_CUERPO + cupo * paso + 10), 16,
                'negrita', M.ROJO if resto else O.CAFE, 'midleft')


def _dibujar_vacia(screen, estado: dict, mouse_pos) -> None:
    """Sin correo: el sitio que tiene guardado cada uno en el corcho y una carta del propio buzón."""
    mejor = max(getattr(estado.get('mi_equipo'), 'jugadores', None) or [None], key=lambda j: getattr(j, 'overall', 0))
    huecos = (({'remitente': 'presidente'}, "El presidente", "Escribe cuando ganas tres. O cuando pierdes dos."),
              ({'remitente': 'jugador', 'asunto': getattr(mejor, 'nombre_completo', '')}, "El que quiere aumento", "Suele ser el mejor. Suele tener razón."),
              ({'remitente': 'medico'}, "El médico", "Nunca trae buenas noticias."),
              ({'remitente': 'club'}, "Los que te quieren comprar", "Llaman el último día, a última hora."))
    alto = R_LISTA.height // len(huecos)
    for i, (m, t, chiste) in enumerate(huecos):
        q = O.hueco(screen, (R_LISTA.x, R_LISTA.y + i * alto, R_LISTA.width, alto - 14))
        foto = pygame.Rect(q.x + 18, q.y + 18, 90, q.height - 36)
        pygame.draw.rect(screen, M.PAPEL, foto.inflate(10, 10))
        O.remitente(screen, foto, estado, m, 1.1)
        O.chincheta(screen, foto.centerx, foto.y - 4)
        M.texto(screen, t, (foto.right + 22, q.centery - 26), 26, 'titulo', M.TINTA, 'midleft', q.right - foto.right - 34, 18)
        O.renglones(screen, chiste, foto.right + 22, q.centery - 6, q.right - foto.right - 38, 18)
    r = _papel_de_carta(screen)
    M.texto(screen, "Ni una carta. Ni una factura.", (r.x + 40, r.y + 78), 58, 'titulo', M.TINTA, 'midleft', r.width - 80, 30)
    pygame.draw.line(screen, M.TINTA, (r.x + 40, r.y + 126), (r.right - 40, r.y + 126), 3)
    nombre = str(estado.get('dt_nombre') or '').split()
    for i, ln in enumerate((f"Estimado míster{' ' + nombre[-1] if nombre else ''}:", "", "Hoy no hay nada para usted. Avance el día y ya le",
                            "contarán quién se lesionó y quién pide aumento.", "", "Atentamente,", "El buzón")):
        M.texto(screen, ln, (r.x + 40, r.y + 170 + i * 34), 26, 'texto', M.TINTA, 'midleft')
    O.firma(screen, r.x + 48, r.y + 430, 170, 'El buzón')
    M.boton(screen, _rect_accion(), "IR AL CALENDARIO", _rect_accion().collidepoint(mouse_pos), principal=True)


def _elegir(estado: dict, mensajes: list, m: dict) -> int:
    return next((i for i, x in enumerate(mensajes) if x is m), 0)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        estado.pop('volver_chat', None)                 # ya no se vuelve a un chat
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
        eventos = pygame.event.get()
        if estado.get('ficha_mercado'):                    # la ficha abierta se queda con todo
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        for ev in eventos:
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
                if ev.key == pygame.K_v and mensajes:
                    _abrir_ficha(estado, mensajes[sel])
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
                    sel = max(0, min(len(mensajes) - 1, sel + 1))
                    opc = 0
                elif ev.key == pygame.K_UP:
                    sel = max(0, sel - 1)
                    opc = 0
                elif ev.key == pygame.K_DELETE and mensajes:        # v4.7.0: borrar
                    _borrar(estado, mensajes[sel])
                    mensajes = _mensajes(estado)
                    sel = max(0, min(sel, len(mensajes) - 1))
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if not mensajes:
                        return 'calendario_screen'
                    destino = _ir(estado, mensajes[sel])
                    if destino:
                        return destino
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
        esperan = [m for m in mensajes if _evento_pendiente(m)]
        inicio = rueda.seguir(estado, 'correo_inicio', sel, _visibles(bool(esperan)), len(mensajes))
        if click:
            if _volver().collidepoint(click):
                return 'notificaciones_screen'
            if not mensajes and _rect_accion().collidepoint(click):
                return 'calendario_screen'
            for i in range(min(_visibles(bool(esperan)), len(mensajes) - inicio)):
                if _rect_fila(i, bool(esperan)).collidepoint(click):
                    sel = inicio + i
                    opc = 0
            if esperan and R_AVISO.collidepoint(click):       # de uno en uno por los que esperan
                n = next((i for i, m in enumerate(esperan) if m is mensajes[sel]), -1)
                sel, opc = _elegir(estado, mensajes, esperan[(n + 1) % len(esperan)]), 0
                estado['nav_seguir'] = 'correo'
                click = None
            if click and mensajes and R_FOTO.collidepoint(click):
                _abrir_ficha(estado, mensajes[sel])
                click = None
            pend = _evento_pendiente(mensajes[sel]) if (click and mensajes) else None
            if pend:                                          # v0.4.10.0: clic en una opción de la decisión
                for i, r in enumerate(rects_evento(len(pend['opciones']))):
                    if r.collidepoint(click):
                        from alpha_football import eventos as EV
                        EV.resolver(estado, mensajes[sel]['id'], i)
                        opc, click = 0, None                  # con decisión pendiente no hay botón de acción
                        break
            if click and mensajes and R_BORRAR.collidepoint(click):     # v4.7.0
                _borrar(estado, mensajes[sel])
                mensajes = _mensajes(estado)
                sel = max(0, min(sel, len(mensajes) - 1))
                click = None
            if click and not pend and mensajes and _rect_accion().collidepoint(click):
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

        cual = estado.get('correo_canal')
        mundo.fondo(screen, O.SECCION)
        total, nuevos = len(mensajes), C.no_leidos(estado, cual)
        detalle = "" if not total else (f"{total} carta{'s' if total != 1 else ''}, " + (f"{nuevos} sin leer" if nuevos else "todas leídas"))
        mundo.cabecera(screen, O.SECCION, {'mensaje': "Mensajes", 'correo': "Correo"}.get(cual, "Correo"), mouse_pos, detalle,
                       estado.get('mi_equipo'), r_volver=_volver())
        if not mensajes:
            _dibujar_vacia(screen, estado, mouse_pos)
            return None
        esperan = [m for m in mensajes if _evento_pendiente(m)]
        inicio = rueda.seguir(estado, 'correo_inicio', sel, _visibles(bool(esperan)), total)
        _dibujar_carta(screen, estado, mensajes[sel], opc, mouse_pos)
        _dibujar_bandeja(screen, estado, mensajes, sel, opc, inicio, esperan, mouse_pos)
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en correo_screen: {e}", exc_info=True)
        return 'league_screen'
