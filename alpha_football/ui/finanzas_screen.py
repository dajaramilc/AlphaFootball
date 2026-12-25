# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Finanzas (Pygame)
v2.9.0: saldo, ingresos y gastos de la temporada (taquilla, patrocinio, salarios,
fichajes, ventas, premios), proyección al cierre, masa salarial y aviso de quiebra.
v4.7.0: valor del club, barra de masa salarial y espaldarazo financiero (antes en OBJETIVOS);
los contratos que vencen ya no se muestran aquí.
Ahora: cuánto puedes gastar hoy, cómo cierras, qué hacer, entradas y salidas con barras, y el espaldarazo como un
trato (te dan, la meta sube, devuelves) que se compara y se confirma. Pestañas en finanzas_comun.py.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
from alpha_football.ui import logos_marcas as LOGOS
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

from alpha_football import finanzas as F
from alpha_football.ui import explicaciones as EXP
from alpha_football.ui import finanzas_comun as FC

logger = logging.getLogger(__name__)

R_VEREDICTO = pygame.Rect(24, 104, 1232, 68)
R_SALDO = pygame.Rect(24, 182, 404, 200)          # puedes gastar hoy
R_PROY = pygame.Rect(440, 182, 404, 200)          # cómo cierras
R_ALERTAS = pygame.Rect(856, 182, 400, 200)       # qué hacer ahora
R_LIBRO = pygame.Rect(24, 392, 620, 304)          # entradas y salidas; termina en y=696 (barra de atajos)
R_ESP = pygame.Rect(656, 392, 600, 144)           # v4.7.0: espaldarazo (antes contratos)
R_ESPALDARAZO = pygame.Rect(R_ESP.x + 16, R_ESP.bottom - 46, 280, 36)
R_CAMISETAS = pygame.Rect(656, 546, 600, 150)     # v0.4.26.0: venta de camisetas
R_OVERLAY = pygame.Rect(90, 118, 1100, 498)
R_FIRMAR = pygame.Rect(R_OVERLAY.right - 320, R_OVERLAY.bottom - 62, 300, 46)
R_CANCELAR = pygame.Rect(R_OVERLAY.right - 520, R_OVERLAY.bottom - 62, 186, 46)
R_HISTORIAL = FC.rects_pestanas()['movimientos']  # v0.4.27.0: HISTORIAL DE TRANSACCIONES, ahora la pestaña Movimientos
R_LISTA = pygame.Rect(24, 104, 1232, 592)         # v0.4.27.0: la lista del historial; termina en y=696
FILAS_HISTORIAL, ALTO_FILA = 16, 32


def _rects_espaldarazo() -> list:
    return [pygame.Rect(R_OVERLAY.x + 20 + i * 358, R_OVERLAY.y + 62, 344, 352) for i in range(3)]


def rect_alerta(i: int) -> pygame.Rect:
    """El botón de la alerta i de «Qué hacer ahora»."""
    return pygame.Rect(R_ALERTAS.x + 16, R_ALERTAS.y + 87 + i * 80, 170, 28)


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _texto_fecha_mov(mov: dict) -> str:
    """'sáb 15 ago 2026' (la fecha real del reloj del juego); sin ella (partida sin reloj), 'T2 · J7'."""
    try:
        if mov.get('fecha'):
            from datetime import date
            from alpha_football.calendario import texto_fecha
            return texto_fecha(date.fromisoformat(str(mov['fecha'])))
    except Exception as e:
        logger.debug(f"finanzas_screen: fecha ilegible en un movimiento: {e}")
    return f"T{mov.get('temporada', '?')} · J{mov.get('jornada', '?')}"


def _paso_scroll(ev) -> int:
    """Cuántas filas mueve este evento la lista del historial (rueda, flechas, RePág/AvPág, Inicio/Fin)."""
    if ev.type == pygame.MOUSEWHEEL:
        return -int(ev.y) * 3
    if ev.type == pygame.KEYDOWN:
        return {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS_HISTORIAL,
                pygame.K_PAGEDOWN: FILAS_HISTORIAL, pygame.K_HOME: -10 ** 9, pygame.K_END: 10 ** 9}.get(ev.key, 0)
    return 0


def _dibujar_historial(screen: pygame.Surface, estado: dict, mi, liga, mouse_pos) -> None:
    """v0.4.27.0: HISTORIAL DE TRANSACCIONES: cada movimiento de dinero del club (fecha real, concepto, importe),
    el más reciente arriba y con scroll."""
    movs = F.transacciones(estado)
    maximo = max(0, len(movs) - FILAS_HISTORIAL)
    desde = max(0, min(maximo, int(estado.get('historial_trans_scroll', 0) or 0)))
    estado['historial_trans_scroll'] = desde
    draw_gradient_bg(screen)
    M.cabecera(screen, "Historial de transacciones", mouse_pos,
               f"{len(movs)} movimiento{'s' if len(movs) != 1 else ''}  ·  T o ESC vuelven al resumen", mi, _volver())
    FC.dibujar_pestanas(screen, 'movimientos', mouse_pos)
    navegacion.propio()      # ↑ ↓ desplazan la lista
    M.vineta(screen, R_LISTA)
    y = R_LISTA.y + 36
    M.encabezados(screen, (R_LISTA.x, R_LISTA.y, R_LISTA.width, 36),
                  [("FECHA", R_LISTA.x + 20, 'midleft'), ("CONCEPTO", R_LISTA.x + 250, 'midleft'),
                   ("IMPORTE", R_LISTA.right - 30, 'midright')])
    if not movs:
        M.vacio(screen, R_LISTA, 'dormido', "La caja no se ha movido ni un peso.",
                "Aparecerán aquí desde el próximo pago, cobro o fichaje.")
    for i, mov in enumerate(movs[desde:desde + FILAS_HISTORIAL]):
        fila = pygame.Rect(R_LISTA.x + 3, y + i * ALTO_FILA, R_LISTA.width - 18, ALTO_FILA)
        M.franja(screen, fila, i)
        importe = int(mov.get('importe', 0) or 0)
        M.texto(screen, _texto_fecha_mov(mov), (R_LISTA.x + 20, fila.centery), 18, ancla='midleft', ancho=220)
        M.texto(screen, mov.get('concepto', ''), (R_LISTA.x + 250, fila.centery), 18, ancla='midleft', ancho=780)
        M.texto(screen, ("+" if importe >= 0 else "") + FC.dinero(importe), (R_LISTA.right - 30, fila.centery), 20, 'negrita',
                M.TINTA if importe >= 0 else M.ROJO, 'midright')
    M.deslizador(screen, (R_LISTA.right - 12, y, 7, FILAS_HISTORIAL * ALTO_FILA), desde, FILAS_HISTORIAL, len(movs),
                 R_LISTA, lambda n: estado.__setitem__('historial_trans_scroll', n))
    M.texto(screen, "↑ ↓ RePág AvPág o la rueda del ratón desplazan.", (R_LISTA.x + 20, R_LISTA.bottom - 20), 16,
            'texto', M.GRIS, 'midleft')


def _veredicto(screen, estado, c) -> None:
    nivel, titular, porque = FC.veredicto(estado, c)
    pygame.draw.rect(screen, M.TINTA, R_VEREDICTO)
    color = M.PAPEL if nivel == 'bien' else M.ROJO_CLARO
    M.texto(screen, titular, (R_VEREDICTO.x + 20, R_VEREDICTO.y + 24), 36, 'titulo', color, 'midleft',
            R_VEREDICTO.width - 40, 26)
    M.texto(screen, porque, (R_VEREDICTO.x + 20, R_VEREDICTO.y + 52), 18, 'negrita', M.PAPEL, 'midleft',
            R_VEREDICTO.width - 40, 14)


def _gastar(screen, estado, mi, c) -> None:
    r = R_SALDO
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Puedes gastar hoy", "", 34)
    x, ancho = r.x + 16, r.width - 32
    M.texto(screen, FC.dinero(c['gastable']), (x, r.y + 68), 60, 'titulo', M.TINTA if c['gastable'] else M.ROJO,
            'midleft', ancho)
    M.texto(screen, c['motivo'], (x, r.y + 100), 17, 'negrita', M.TINTA if c['gastable'] else M.ROJO, 'midleft', ancho, 14)
    EXP.registrar((x, r.y + 36, ancho, 76), 'gastar')
    pygame.draw.line(screen, M.TINTA, (x, r.y + 116), (x + ancho, r.y + 116), 2)
    valor = F.valor_club(mi, estado)      # v0.4.26.0: con la venta de camisetas
    for i, (t, v, malo, clave) in enumerate((
            ("En caja", FC.dinero(c['saldo']), c['saldo'] < 0, 'presupuesto'),
            ("Libre para sueldos, al año", FC.dinero(c['libre']), c['libre'] < 0, 'sueldo_libre'),
            ("Lo que vale el club", FC.dinero(valor), valor < 0, 'valor_club'))):
        y = r.y + 134 + i * 24
        M.texto(screen, t, (x, y), 17, ancla='midleft')
        M.texto(screen, v, (x + ancho, y), 20, 'negrita', M.ROJO if malo else M.TINTA, 'midright')
        EXP.registrar((x, y - 11, ancho, 22), clave)


def _proyeccion(screen, c) -> None:
    r = R_PROY
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Cómo cierras", f"Faltan {c['restantes']} fechas" if c['restantes'] else "", 34)
    x, ancho = r.x + 16, r.width - 32
    filas = (("Hoy", c['saldo']), ("Al cierre", c['proyeccion']), ("Mínimo pedido", c['minimo']))
    tope = max(1, max(abs(v) for _t, v in filas))
    for i, (t, v) in enumerate(filas):
        y = r.y + 54 + i * 40
        mal = v < 0 or (t == "Al cierre" and v < c['minimo'])
        M.texto(screen, t, (x, y), 18, 'negrita' if i == 1 else 'texto', ancla='midleft')
        M.texto(screen, FC.dinero(v), (x + ancho, y), 20, 'negrita', M.ROJO if mal else M.TINTA, 'midright')
        color = M.ROJO if mal else M.GRIS if t == "Mínimo pedido" else M.TINTA
        M.barra(screen, (x, y + 12, ancho, 10), abs(v), tope, color)
    M.texto(screen, "Sin contar fichajes, ventas ni premios.", (x, r.bottom - 18), 15, 'texto', M.GRIS, 'midleft', ancho)
    EXP.registrar((x, r.y + 40, ancho, 150), 'proyeccion')


def _alertas(screen, avisos: list, mouse_pos, abierto: bool) -> None:
    r = R_ALERTAS
    M.vineta(screen, r)
    resto = len(avisos) - 2
    M.titulo_bloque(screen, r, "Qué hacer ahora", f"y {resto} más" if resto > 0 else "", 34)
    x, ancho = r.x + 16, r.width - 32
    primero = True
    for i, (t, boton, _adonde) in enumerate(avisos[:2]):
        y = r.y + 48 + i * 80
        ls, px = M.lineas_que_caben(t, ancho, 18, 'negrita', 2)
        for k, linea in enumerate(ls):
            M.texto(screen, linea, (x, y + k * 20), px, 'negrita', ancla='midleft', ancho=ancho)
        if boton:
            rb = rect_alerta(i)
            M.boton(screen, rb, boton, rb.collidepoint(mouse_pos), principal=primero and not abierto, px=17)
            primero = False


def _libro(screen, estado, mi, c) -> None:
    r = R_LIBRO
    lib = F.libro(estado)
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Entradas y salidas de la temporada", "", 34)
    entradas = [("Taquilla", lib['taquilla']), ("Patrocinadores", lib['patrocinio']),
                ("Camisetas", lib.get('camisetas', 0)),      # v0.4.26.0: venta de camisetas
                ("Jugadores vendidos", lib['ventas']), ("Premios", lib['premios']),
                ("Ayuda de la directiva", lib.get('directiva', 0))]      # v3.2.0: espaldarazo
    salidas = [("Sueldos pagados", lib['salarios']), ("Fichajes", lib['fichajes'])]
    mant = c.get('mantenimiento', 0)      # ciudad deportiva: las filas solo salen si hay algo que contar
    if lib.get('obras', 0):
        salidas.append(("Obras de la ciudad", lib['obras']))
    if mant or lib.get('mantenimiento', 0):
        rotulo = f"Mantenimiento ({FC.dinero(mant)}/año)" if mant else "Mantenimiento"
        salidas.append((rotulo, lib.get('mantenimiento', 0)))
    mayor = max(1, max(abs(v) for _t, v in entradas + salidas))
    col = (r.width - 52) // 2
    x1 = r.x + 36 + col
    neto = sum(v for _t, v in entradas) - sum(v for _t, v in salidas)
    for x0, titulo, filas, color in ((r.x + 16, "Entra", entradas, M.TINTA), (x1, "Sale", salidas, M.ROJO)):
        M.texto(screen, titulo, (x0, r.y + 50), 24, 'titulo', ancla='midleft')
        paso = 28 if len(filas) != len(salidas) or len(salidas) < 3 else 23
        for i, (t, v) in enumerate(filas):
            y = r.y + 72 + i * paso
            M.texto(screen, t, (x0, y), 16, ancla='midleft', ancho=col - 80)
            M.texto(screen, FC.dinero(v), (x0 + col, y), 18, 'negrita', ancla='midright')
            M.barra(screen, (x0, y + 10, col, 5), abs(v), mayor, color, M.TONO)
    deuda = c['deuda']      # v4.6.0: deuda del espaldarazo financiero
    bajo = max(r.y + 138, r.y + 72 + len(salidas) * 23 + 6)      # debajo de la última salida
    if deuda:
        M.texto(screen, f"Deuda con la directiva: {FC.dinero(deuda)} (al cierre)", (x1, bajo), 16, 'negrita',
                M.ROJO, 'midleft', col)
    if c['sancion']:   # v0.4.17.0: la sanción de la liga a la vista toda la temporada sancionada
        try:
            from alpha_football import sancion_liga as _SL
            alto = r.y + 236 - (bajo + 12)
            M.parrafo(screen, _SL.texto_corto(c['sancion']), (x1, bajo + (12 if deuda else -8), col,
                      alto + (0 if deuda else 20)), 16 if alto >= 76 else 14, 'negrita', M.ROJO)
        except Exception as e_san:
            logger.error(f"No se pudo mostrar la sanción de la liga: {e_san}")
    r_neto = pygame.Rect(r.x + 16, r.y + 240, r.width - 32, 34 if mi.balance < 0 else 52)
    pygame.draw.rect(screen, M.TINTA, r_neto)
    M.texto(screen, "Ganando plata esta temporada" if neto >= 0 else "Perdiendo plata esta temporada",
            (r_neto.x + 14, r_neto.centery + 1), 26, 'titulo', M.PAPEL if neto >= 0 else M.ROJO_CLARO, 'midleft')
    M.texto(screen, f"{'+' if neto > 0 else ''}{FC.dinero(neto)}", (r_neto.right - 14, r_neto.centery + 2), 34,
            'titulo', M.PAPEL if neto >= 0 else M.ROJO_CLARO, 'midright')
    if mi.balance < 0:
        M.texto(screen, f"¡EN ROJO! {c['en_rojo']}/{F.JORNADAS_ROJO_VENTA} jornadas. A la cuarta venden a tu mejor. "
                        f"Cerrar así: −{F.PUNTOS_QUIEBRA} pts.",
                (r.x + 16, r.bottom - 15), 16, 'negrita', M.ROJO, 'midleft', r.width - 32)


def _motivo_sin_trato(estado: dict, obj: dict) -> str:
    """Por qué hoy no se puede firmar un espaldarazo ('' si se puede); las mismas condiciones de pedir_espaldarazo."""
    from alpha_football import directiva as D, temporada as T
    if obj.get('espaldarazo'):
        return "Ya firmaste un trato esta temporada."
    if T.segunda_mitad(estado):
        return "Solo se firma antes de la mitad de la temporada."
    if D.calif_dt(estado) < D.CALIF_ESPALDARAZO:
        return f"Se niegan: piden calificación {D.CALIF_ESPALDARAZO} y tienes {D.calif_dt(estado)}."
    if int(obj.get('presupuesto_ref', 0) or 0) <= 0:
        return "Empezaste sin presupuesto: no hay sobre qué calcular."
    return ""


def _trato(screen, estado, obj, mouse_pos, abierto: bool) -> None:
    from alpha_football import directiva as D
    r = R_ESP
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Espaldarazo: un trato", "", 34)
    x, ancho = r.x + 16, r.width - 32
    M.texto(screen, "Te dan plata ahora, te exigen más y al cierre devuelves una parte.", (x, r.y + 52), 18, 'negrita',
            ancla='midleft', ancho=ancho)
    motivo = _motivo_sin_trato(estado, obj)
    M.texto(screen, motivo or f"Una vez por temporada, con calificación {D.CALIF_ESPALDARAZO}+. Sube también el tope.", (x, r.y + 76), 16, 'texto',
            M.ROJO if motivo else M.GRIS, 'midleft', ancho)
    pedido = bool(obj.get('espaldarazo'))
    M.boton(screen, R_ESPALDARAZO, "TRATO YA FIRMADO" if pedido else "VER LAS 3 OFERTAS",
            (not pedido and not abierto) and R_ESPALDARAZO.collidepoint(mouse_pos), activo=not pedido, px=18)
    EXP.registrar((x, r.y + 40, ancho, 24), 'espaldarazo')
    EXP.registrar((x, r.y + 66, ancho, 22), 'calificacion_dt')
    msg = estado.get('espaldarazo_msg')
    if msg:
        M.parrafo(screen, msg, (R_ESPALDARAZO.right + 12, R_ESPALDARAZO.y - 2, r.right - R_ESPALDARAZO.right - 22, 44),
                  14, 'negrita', M.TINTA if msg.startswith(("Aprobado", "Ahora")) else M.ROJO)


def _camisetas(screen, estado) -> None:
    r = R_CAMISETAS
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Venta de camisetas", "", 34)
    x, ancho = r.x + 16, r.width - 32
    try:   # v0.4.26.0: venta de camisetas: popularidad e ingreso
        cam = F.info_camisetas(estado)
        sube = cam['tendencia']
        tendencia = "subiendo" if sube > 0.05 else "bajando" if sube < -0.05 else "estable"
        M.texto(screen, f"Popularidad {cam['popularidad']:.0f}/100, {tendencia}", (x, r.y + 52), 18, 'negrita',
                M.TINTA if sube >= -0.05 else M.ROJO, 'midleft', 250)
        M.barra(screen, (x + 262, r.y + 46, ancho - 262, 12), cam['popularidad'], 100, M.TINTA)
        M.texto(screen, f"Cobrado esta temporada: {FC.dinero(cam['cobrado'])}. Al ritmo de hoy: "
                        f"{FC.dinero(cam['ingreso_anual'])} al año.", (x, r.y + 76), 17, ancla='midleft', ancho=ancho)
        EXP.registrar((x, r.y + 40, ancho, 46), 'popularidad')
    except Exception as e_cam:
        logger.error(f"No se pudo mostrar la venta de camisetas: {e_cam}")
    try:    # las marcas que ponen la plata, con su logo
        from alpha_football import patrocinios as _P
        contratos = _P.datos(estado)['contratos']
        w = (ancho - 16) // 3
        for i, (esp, _w) in enumerate(_P.ESPACIOS):
            caja = pygame.Rect(x + i * (w + 8), r.y + 92, w, 50)
            pygame.draw.rect(screen, M.TINTA, caja, 1)
            contrato = contratos.get(esp)
            if contrato:
                s = LOGOS.logo(contrato['marca'], w - 12, 42, 'color')
                screen.blit(s, s.get_rect(center=caja.center))
            else:
                M.texto(screen, f"{_P.NOMBRE_ESPACIO[esp]}: libre", caja.center, 16, 'negrita', M.GRIS, 'center', w - 8)
    except Exception as e_pat:
        logger.error(f"No se pudieron mostrar los patrocinadores: {e_pat}")


def _ventana_trato(screen, estado, obj, c, mouse_pos) -> None:
    """Las tres ofertas lado a lado: te dan, la meta sube, devuelves. Firmar pide confirmación."""
    from alpha_football import directiva as D
    M.ventana(screen, R_OVERLAY, "Espaldarazo: elige tu trato")
    motivo = _motivo_sin_trato(estado, obj)
    sel = estado.get('espaldarazo_sel')
    for op, r in zip(D.opciones_espaldarazo(estado), _rects_espaldarazo()):
        disp = op['disponible'] and not motivo
        elegido = disp and sel == op['nivel']
        if disp:
            navegacion.registrar(r, f"Trato {op['nivel'] + 1}")
        M.vineta(screen, r, M.TONO if not disp else M.PAPEL, borde=6 if elegido or (disp and r.collidepoint(mouse_pos)) else 2)
        cab = pygame.Rect(r.x, r.y, r.width, 40)
        pygame.draw.rect(screen, M.TINTA if elegido else M.GRIS, cab)
        M.texto(screen, f"{op['nivel'] + 1}) Trato {('chico', 'mediano', 'grande')[op['nivel']]}",
                (cab.x + 14, cab.centery + 1), 28, 'titulo', M.PAPEL, 'midleft')
        if elegido:
            M.texto(screen, "ELEGIDO", (cab.right - 12, cab.centery), 17, 'negrita', M.PAPEL, 'midright')
        x, ancho = r.x + 14, r.width - 28
        devuelve = int(op['monto'] * (1.0 if op['sin_subir'] else D.DEVOLUCION_ESPALDARAZO))
        M.texto(screen, "Te dan ahora", (x, r.y + 62), 17, 'texto', M.GRIS, 'midleft')
        M.texto(screen, f"+{FC.dinero(op['monto'])}", (x, r.y + 100), 52, 'titulo', ancla='midleft', ancho=ancho)
        M.texto(screen, "La meta pasa a ser", (x, r.y + 138), 17, 'texto', M.GRIS, 'midleft')
        meta = op['texto'].split(', y se')[0]
        ls, px = M.lineas_que_caben(meta, ancho, 19, 'negrita', 3)
        for k, linea in enumerate(ls):
            M.texto(screen, linea, (x, r.y + 162 + k * 22), px, 'negrita', ancla='midleft', ancho=ancho)
        M.texto(screen, "Devuelves al cierre", (x, r.y + 240), 17, 'texto', M.GRIS, 'midleft')
        M.texto(screen, FC.dinero(devuelve), (x, r.y + 274), 40, 'titulo', M.ROJO, 'midleft', ancho)
        if op['fase'] and not op['sin_subir']:
            nota = f"Si fallas la copa, devuelves {FC.dinero(op['monto'])}."
        elif op['sin_subir']:
            nota = "No queda meta que subir: se devuelve todo."
        else:
            nota = "La mitad de lo que te dan."
        M.texto(screen, nota, (x, r.y + 304), 15, 'texto', M.TINTA, 'midleft', ancho, 14)
        tope = c['tope'] + int(c['tope'] * op['pct'])
        M.texto(screen, f"Tope salarial: {FC.dinero(c['tope'])} → {FC.dinero(tope)}", (x, r.y + 330), 16, 'negrita',
                ancla='midleft', ancho=ancho)
    pie = motivo or ("Toca una oferta y confirma. Nada se firma sin tu permiso." if sel is None
                     else "Revisa las cifras: el trato no se deshace.")
    M.texto(screen, pie, (R_OVERLAY.x + 20, R_OVERLAY.bottom - 39), 18, 'negrita', M.ROJO if motivo else M.TINTA,
            'midleft', R_CANCELAR.x - R_OVERLAY.x - 36)
    M.boton(screen, R_CANCELAR, "CERRAR (ESC)", R_CANCELAR.collidepoint(mouse_pos), px=18)
    listo = sel is not None and not motivo
    M.boton(screen, R_FIRMAR, "FIRMAR EL TRATO (Enter)", listo and R_FIRMAR.collidepoint(mouse_pos), activo=listo,
            principal=listo)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna la siguiente pantalla o None para seguir aquí."""
    try:
        mi, liga = estado.get('mi_equipo'), estado.get('liga')
        if mi is None or liga is None:
            return 'league_screen'
        from alpha_football import directiva as D
        obj = D.definir_objetivo(estado) or {}
        mouse_pos = pygame.mouse.get_pos()
        abierto = bool(estado.get('espaldarazo_abierto'))
        historial = bool(estado.get('historial_trans_abierto'))      # v0.4.27.0
        c = FC.cuentas(estado)
        avisos = FC.alertas(estado, c)
        firmar = None

        def cerrar_trato():
            estado.pop('espaldarazo_abierto', None)
            estado.pop('espaldarazo_sel', None)
            return False

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            tecla = ev.key if ev.type == pygame.KEYDOWN else None
            esc = tecla in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
            if abierto:       # la ventana del trato: elegir (1/2/3 o clic) y confirmar
                puede = not _motivo_sin_trato(estado, obj)
                nivel = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2}.get(tecla)
                if clic:
                    nivel = next((i for i, r in enumerate(_rects_espaldarazo()) if r.collidepoint(clic)), None)
                if esc or (clic and R_CANCELAR.collidepoint(clic)):
                    abierto = cerrar_trato()
                elif nivel is not None and puede:
                    if D.opciones_espaldarazo(estado)[nivel]['disponible']:
                        estado['espaldarazo_sel'] = nivel
                elif puede and estado.get('espaldarazo_sel') is not None and (
                        tecla in (pygame.K_RETURN, pygame.K_KP_ENTER) or (clic and R_FIRMAR.collidepoint(clic))):
                    firmar = estado['espaldarazo_sel']
                    abierto = cerrar_trato()
                continue
            pestana = FC.evento_pestana(ev, 'movimientos' if historial else 'resumen')
            if historial:     # v0.4.27.0: HISTORIAL DE TRANSACCIONES (T, ESC o VOLVER cierran; scroll con rueda/flechas)
                if esc or tecla == pygame.K_t or (clic and _volver().collidepoint(clic)):
                    estado.pop('historial_trans_abierto', None)
                    estado.pop('historial_trans_scroll', None)
                    historial = False
                elif pestana:
                    destino = FC.abrir(estado, pestana)
                    if destino != 'finanzas_screen':
                        return destino
                    historial = False
                else:
                    paso = _paso_scroll(ev)
                    if paso:
                        estado['historial_trans_scroll'] = max(0, int(estado.get('historial_trans_scroll', 0) or 0) + paso)
                continue
            if tecla == pygame.K_t:
                pestana = 'movimientos'
            if pestana:
                destino = FC.abrir(estado, pestana)
                if destino != 'finanzas_screen':
                    return destino
                historial = True
                continue
            if esc or (clic and _volver().collidepoint(clic)):
                estado.pop('espaldarazo_msg', None)
                return 'league_screen'
            if clic and R_ESPALDARAZO.collidepoint(clic) and not obj.get('espaldarazo'):
                estado['espaldarazo_abierto'] = abierto = True
                estado.pop('espaldarazo_sel', None)
            elif clic:
                for i, (_t, boton, adonde) in enumerate(avisos[:2]):
                    if boton and rect_alerta(i).collidepoint(clic):
                        return FC.abrir(estado, adonde)
        if firmar is not None:
            try:
                _ok, estado['espaldarazo_msg'] = D.pedir_espaldarazo(estado, firmar)
            except Exception as e_esp:
                logger.error(f"Error al pedir el espaldarazo: {e_esp}")
            obj = D.definir_objetivo(estado) or {}
            c = FC.cuentas(estado)
            avisos = FC.alertas(estado, c)

        if historial:     # v0.4.27.0: la pantalla del historial ocupa FINANZAS entera
            _dibujar_historial(screen, estado, mi, liga, mouse_pos)
            return None

        draw_gradient_bg(screen)
        M.cabecera(screen, "Finanzas", mouse_pos, f"{liga.nombre}  ·  Temporada {estado.get('temporada', 1)}", mi,
                   _volver())
        FC.dibujar_pestanas(screen, 'resumen', mouse_pos)
        _veredicto(screen, estado, c)
        _gastar(screen, estado, mi, c)
        _proyeccion(screen, c)
        _alertas(screen, avisos, mouse_pos, abierto)
        _libro(screen, estado, mi, c)
        _trato(screen, estado, obj, mouse_pos, abierto)
        _camisetas(screen, estado)
        if abierto:
            _ventana_trato(screen, estado, obj, c, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en finanzas_screen: {e}", exc_info=True)
        return 'league_screen'
