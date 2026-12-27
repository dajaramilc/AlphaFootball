# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Finanzas (Pygame, Prensa Salmón)
Primera plana económica del club: la caja manda en grande, el rumbo al cierre con cuánto aguantas a este
ritmo, la balanza visual de entradas contra salidas por concepto, qué hacer ahora, el espaldarazo como trato
de portada y la venta de camisetas con tus marcas. También aloja el libro de Movimientos (historial de
transacciones con fechas reales y escudos).
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import finanzas as F
from alpha_football.ui import explicaciones as EXP
from alpha_football.ui import finanzas_comun as FC
from alpha_football.ui import logos_marcas as LOGOS
from alpha_football.ui import manga as M, mundo, navegacion

logger = logging.getLogger(__name__)

# Zonas de la portada económica (todo por encima de y=696 para respetar la barra de atajos)
R_VEREDICTO = pygame.Rect(24, 104, 1232, 54)
R_SALDO = pygame.Rect(24, 166, 366, 246)          # la caja manda + puedes gastar hoy
R_PROY = pygame.Rect(398, 166, 364, 246)          # cómo cierras + cuánto aguantas a este ritmo
R_LIBRO = pygame.Rect(24, 422, 738, 272)          # balanza y barras de entradas contra salidas
R_ALERTAS = pygame.Rect(774, 166, 482, 164)       # qué hacer ahora (tinta sobre salmón)
R_ESP = pygame.Rect(774, 340, 482, 168)           # espaldarazo: un trato
R_ESPALDARAZO = pygame.Rect(R_ESP.x + 16, R_ESP.bottom - 48, 224, 36)
R_CAMISETAS = pygame.Rect(774, 518, 482, 176)     # venta de camisetas y logos de marcas
# Cuando hay deuda de rescate activa, el bloque de rescate vive arriba de Espaldarazo y Camisetas (compactos)
R_RESCATE = pygame.Rect(774, 338, 482, 134)
R_PAGAR_RESCATE = pygame.Rect(R_RESCATE.x + 16, R_RESCATE.bottom - 44, 210, 36)
R_ESP_COMPACTO = pygame.Rect(774, 478, 482, 104)
R_ESPALDARAZO_COMPACTO = pygame.Rect(R_ESP_COMPACTO.x + 16, R_ESP_COMPACTO.bottom - 40, 224, 32)
R_CAM_COMPACTO = pygame.Rect(774, 588, 482, 106)

# Ventana modal del espaldarazo
R_OVERLAY = pygame.Rect(90, 112, 1100, 504)
R_FIRMAR = pygame.Rect(R_OVERLAY.right - 320, R_OVERLAY.bottom - 62, 300, 46)
R_CANCELAR = pygame.Rect(R_OVERLAY.right - 520, R_OVERLAY.bottom - 62, 186, 46)

# Pestaña de Movimientos (historial de transacciones)
R_HISTORIAL = FC.rects_pestanas()['movimientos']
R_RESUMEN_MOV = pygame.Rect(24, 104, 1232, 50)
R_LISTA = pygame.Rect(24, 162, 1232, 532)
R_MOV_VOLVER = pygame.Rect(520, 586, 240, 44)     # acción útil cuando el libro está vacío
FILAS_HISTORIAL, ALTO_FILA = 14, 32


def _rects_espaldarazo() -> list:
    return [pygame.Rect(R_OVERLAY.x + 20 + i * 358, R_OVERLAY.y + 62, 344, 358) for i in range(3)]


def rect_alerta(i: int) -> pygame.Rect:
    """Botón de acción de la alerta i dentro de «Qué hacer ahora»."""
    return pygame.Rect(R_ALERTAS.right - 156, R_ALERTAS.y + 46 + i * 56, 142, 38)


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _texto_fecha_mov(mov: dict) -> str:
    """'sáb 15 ago 2026' (fecha real del reloj); sin ella (partida sin reloj), 'T2 · J7'."""
    try:
        if mov.get('fecha'):
            from datetime import date
            from alpha_football.calendario import texto_fecha
            return texto_fecha(date.fromisoformat(str(mov['fecha'])))
    except Exception as e:
        logger.debug(f"finanzas_screen: fecha ilegible en un movimiento: {e}")
    return f"T{mov.get('temporada', '?')} · J{mov.get('jornada', '?')}"


def _paso_scroll(ev) -> int:
    """Cuántas filas mueve este evento en la lista del historial."""
    if ev.type == pygame.MOUSEWHEEL:
        return -int(ev.y) * 3
    if ev.type == pygame.KEYDOWN:
        return {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS_HISTORIAL,
                pygame.K_PAGEDOWN: FILAS_HISTORIAL, pygame.K_HOME: -10 ** 9, pygame.K_END: 10 ** 9}.get(ev.key, 0)
    return 0


# ════════════════════════════════════════════════════════════ movimientos (libro diario)
def _escena_libro_vacio(screen: pygame.Surface, r: pygame.Rect, estado: dict, mi, mouse_pos) -> None:
    """Escena editorial cuando todavía no hay transacciones: muestra la caja inicial y qué la moverá."""
    c = FC.cuentas(estado)
    caja_r = pygame.Rect(r.x + 28, r.y + 52, 420, r.height - 96)
    pygame.draw.rect(screen, FC.CREMA, caja_r)
    pygame.draw.rect(screen, M.TINTA, caja_r, 3)

    # Dibujo de libro contable abierto en tinta manga
    bx, by, bw, bh = caja_r.x + 34, caja_r.y + 24, caja_r.width - 68, 178
    mid = bx + bw // 2
    pygame.draw.rect(screen, FC.SALMON_MEDIO, (bx + 6, by + 8, bw, bh))
    pygame.draw.rect(screen, M.PAPEL, (bx, by, bw, bh))
    pygame.draw.rect(screen, M.TINTA, (bx, by, bw, bh), 3)
    pygame.draw.line(screen, M.TINTA, (mid, by), (mid, by + bh), 3)
    for k in range(5):
        ly = by + 34 + k * 26
        pygame.draw.line(screen, FC.LINEA, (bx + 18, ly), (mid - 16, ly), 2)
        pygame.draw.line(screen, FC.LINEA, (mid + 16, ly), (bx + bw - 18, ly), 2)
    M.texto(screen, "ENTRA", (bx + (mid - bx) // 2, by + 18), 18, 'titulo', FC.SEPIA, 'center')
    M.texto(screen, "SALE", (mid + (mid - bx) // 2, by + 18), 18, 'titulo', M.ROJO, 'center')
    sello = pygame.Rect(mid - 64, by + 72, 128, 52)
    pygame.draw.rect(screen, FC.CREMA, sello)
    pygame.draw.rect(screen, M.TINTA, sello, 3)
    M.texto(screen, "$0", sello.center, 44, 'titulo', M.TINTA, 'center')

    M.texto(screen, "Arrancas con esta caja", (caja_r.centerx, caja_r.y + 234), 17, 'negrita', FC.SEPIA, 'center')
    M.texto(screen, FC.dinero(c['saldo']), (caja_r.centerx, caja_r.y + 286), 68, 'titulo',
            M.ROJO if c['saldo'] < 0 else M.TINTA, 'center', caja_r.width - 28, 36)
    M.texto(screen, f"Mínimo pedido al cierre: {FC.dinero(c['minimo'])}",
            (caja_r.centerx, caja_r.bottom - 28), 16, 'negrita', FC.SEPIA, 'center', caja_r.width - 24, FC.minimo(14))

    # Columna derecha: titular, explicación útil y botón para volver al resumen
    tx, tw = caja_r.right + 44, r.right - caja_r.right - 72
    M.texto(screen, "La caja no se ha movido ni un peso.", (tx, r.y + 104), 46, 'titulo', M.TINTA, 'midleft', tw, 28)
    M.texto(screen, "Aquí quedará anotado cada pago, cobro, taquilla, sueldo o fichaje con su fecha real.",
            (tx, r.y + 150), 19, 'negrita', FC.SEPIA, 'midleft', tw, FC.minimo(14))

    # Qué esperar en las próximas fechas
    flujo = FC.ritmo_caja(estado, c)
    notas = [
        ("Patrocinios y camisetas", "Se cobran cada fecha de liga según tus marcas y popularidad."),
        ("Taquilla", "Entra en los partidos de local; depende de tu estadio y el resultado."),
        ("Sueldos", f"Tu nómina anual ({FC.dinero(c['masa'])}) se paga repartida en cada jornada."),
        ("Tu ritmo previsto", flujo['resumen']),
    ]
    for i, (etq, desc) in enumerate(notas):
        ny = r.y + 196 + i * 52
        pygame.draw.rect(screen, M.TINTA if i < 3 else (M.ROJO if flujo['urgente'] else M.TINTA), (tx, ny - 6, 5, 34))
        M.texto(screen, etq, (tx + 14, ny), 18, 'negrita', M.TINTA, 'midleft', tw - 16, FC.minimo(14))
        M.texto(screen, desc, (tx + 14, ny + 22), 16, 'texto',
                M.ROJO if (i == 3 and flujo['urgente']) else FC.SEPIA, 'midleft', tw - 16, FC.minimo(14))

    rb = pygame.Rect(tx, r.bottom - 74, 240, 44)
    R_MOV_VOLVER.update(rb)
    M.boton(screen, R_MOV_VOLVER, "VOLVER AL RESUMEN", R_MOV_VOLVER.collidepoint(mouse_pos), principal=True, px=18)


def _dibujar_historial(screen: pygame.Surface, estado: dict, mi, liga, mouse_pos) -> None:
    """Libro diario de transacciones con resumen superior, fechas reales, escudos y scroll."""
    movs = F.transacciones(estado)
    maximo = max(0, len(movs) - FILAS_HISTORIAL)
    desde = max(0, min(maximo, int(estado.get('historial_trans_scroll', 0) or 0)))
    estado['historial_trans_scroll'] = desde

    FC.cabecera(screen, estado, 'movimientos', mouse_pos, "Historial de transacciones", _volver(),
                f"{len(movs)} movimiento{'s' if len(movs) != 1 else ''}  ·  T o ESC vuelven al resumen",
                edicion=f"{liga.nombre} · T{estado.get('temporada', 1)}")
    navegacion.propio()      # ↑ ↓ desplazan la lista

    # Franja de resumen contable arriba del libro
    total_in = sum(int(m.get('importe', 0) or 0) for m in movs if int(m.get('importe', 0) or 0) > 0)
    total_out = sum(abs(int(m.get('importe', 0) or 0)) for m in movs if int(m.get('importe', 0) or 0) < 0)
    neto = total_in - total_out
    FC.hoja_prensa(screen, R_RESUMEN_MOV, FC.CREMA, barra_top=False)
    pygame.draw.rect(screen, M.TINTA, (R_RESUMEN_MOV.x, R_RESUMEN_MOV.y, 6, R_RESUMEN_MOV.height))
    bloques = (
        ("MOVIMIENTOS", str(len(movs)), M.TINTA),
        ("ENTRADAS", f"+{FC.dinero(total_in)}", M.TINTA),
        ("SALIDAS", f"−{FC.dinero(total_out)}" if total_out else "$0", M.ROJO if total_out else FC.SEPIA),
        ("BALANCE", f"{'+' if neto > 0 else ''}{FC.dinero(neto)}", M.ROJO if neto < 0 else M.TINTA),
    )
    ancho_b = (R_RESUMEN_MOV.width - 36) // 4
    for i, (etq, val, col) in enumerate(bloques):
        bx = R_RESUMEN_MOV.x + 22 + i * ancho_b
        if i:
            pygame.draw.line(screen, FC.LINEA, (bx - 12, R_RESUMEN_MOV.y + 8), (bx - 12, R_RESUMEN_MOV.bottom - 8), 1)
        M.texto(screen, etq, (bx, R_RESUMEN_MOV.centery), 15, 'negrita', FC.SEPIA, 'midleft', 110, FC.minimo(14))
        M.texto(screen, val, (bx + 112, R_RESUMEN_MOV.centery + 2), 30, 'titulo', col, 'midleft', ancho_b - 124, 18)

    # Cuerpo del libro diario
    FC.hoja_prensa(screen, R_LISTA, M.PAPEL)
    y = R_LISTA.y + 38
    M.encabezados(screen, (R_LISTA.x, R_LISTA.y + 4, R_LISTA.width, 34),
                  [("FECHA", R_LISTA.x + 20, 'midleft'), ("CONCEPTO", R_LISTA.x + 240, 'midleft'),
                   ("IMPORTE", R_LISTA.right - 30, 'midright')])

    if not movs:
        _escena_libro_vacio(screen, R_LISTA, estado, mi, mouse_pos)
        return

    for i, mov in enumerate(movs[desde:desde + FILAS_HISTORIAL]):
        fila = pygame.Rect(R_LISTA.x + 4, y + i * ALTO_FILA, R_LISTA.width - 20, ALTO_FILA)
        pygame.draw.rect(screen, M.PAPEL if i % 2 == 0 else FC.CREMA, fila)
        importe = int(mov.get('importe', 0) or 0)
        # Indicador visual de signo (útil también para daltónicos)
        pygame.draw.rect(screen, M.TINTA if importe >= 0 else M.ROJO, (fila.x, fila.y + 4, 4, fila.height - 8))
        M.texto(screen, _texto_fecha_mov(mov), (R_LISTA.x + 20, fila.centery), 17, 'negrita', FC.SEPIA,
                'midleft', 210, FC.minimo(14))

        concepto = str(mov.get('concepto', '') or '')
        x_con = R_LISTA.x + 240
        club_ref = FC.club_en_texto(estado, concepto)
        if club_ref is not None:
            M.insignia(screen, club_ref, (x_con + 13, fila.centery), 24)
            x_con += 32
        M.texto(screen, concepto, (x_con, fila.centery), 18, 'texto', M.TINTA,
                'midleft', R_LISTA.right - 160 - x_con, FC.minimo(14))
        M.texto(screen, ("+" if importe >= 0 else "") + FC.dinero(importe),
                (R_LISTA.right - 30, fila.centery + 1), 22, 'titulo',
                M.TINTA if importe >= 0 else M.ROJO, 'midright', 130, 16)

    M.deslizador(screen, (R_LISTA.right - 12, y, 7, FILAS_HISTORIAL * ALTO_FILA), desde, FILAS_HISTORIAL, len(movs),
                 R_LISTA, lambda n: estado.__setitem__('historial_trans_scroll', n))

    # Con muy pocos movimientos (arranque de temporada), aprovecha el espacio con una guía de flujo previsto
    if len(movs) <= 4 and desde == 0:
        c = FC.cuentas(estado)
        ritmo = FC.ritmo_caja(estado, c)
        y_guia = y + len(movs) * ALTO_FILA + 22
        guia = pygame.Rect(R_LISTA.x + 24, y_guia, R_LISTA.width - 48, min(148, R_LISTA.bottom - y_guia - 36))
        if guia.height >= 96:
            pygame.draw.rect(screen, FC.CREMA, guia)
            pygame.draw.rect(screen, M.TINTA, (guia.x, guia.y, 6, guia.height))
            M.texto(screen, "Recién arranca el libro de caja", (guia.x + 22, guia.y + 26), 28, 'titulo',
                    M.TINTA, 'midleft', guia.width - 40, 20)
            M.texto(screen, f"Saldo actual: {FC.dinero(c['saldo'])}  ·  Previsto al cierre: {FC.dinero(c['proyeccion'])}  ·  Mínimo pedido: {FC.dinero(c['minimo'])}",
                    (guia.x + 22, guia.y + 58), 17, 'negrita', FC.SEPIA, 'midleft', guia.width - 40, FC.minimo(14))
            M.texto(screen, ritmo['resumen'], (guia.x + 22, guia.y + 88), 18, 'negrita',
                    M.ROJO if ritmo['urgente'] else M.TINTA, 'midleft', guia.width - 40, FC.minimo(14))

    M.texto(screen, f"{desde + 1} a {min(len(movs), desde + FILAS_HISTORIAL)} de {len(movs)}  ·  ↑ ↓ RePág AvPág o rueda para desplazar.",
            (R_LISTA.x + 20, R_LISTA.bottom - 18), 15, 'negrita', FC.SEPIA, 'midleft', R_LISTA.width - 40, FC.minimo(14))


# ════════════════════════════════════════════════════════════ bloques de portada
def _veredicto(screen: pygame.Surface, estado: dict, c: dict) -> None:
    """Titular de primera plana: veredicto de la directiva si la temporada cerrara hoy."""
    nivel, titular, porque = FC.veredicto(estado, c)
    mundo.hoja(screen, FC.SECCION, R_VEREDICTO, M.TINTA)
    if nivel != 'bien':
        pygame.draw.rect(screen, M.ROJO, (R_VEREDICTO.x, R_VEREDICTO.y, 10, R_VEREDICTO.height))
    color_tit = M.PAPEL if nivel == 'bien' else M.ROJO_CLARO
    x = R_VEREDICTO.x + 22
    M.texto(screen, titular, (x, R_VEREDICTO.y + 20), 32, 'titulo', color_tit, 'midleft',
            R_VEREDICTO.width - 44, 22)
    M.texto(screen, porque, (x, R_VEREDICTO.y + 42), 16, 'negrita', M.PAPEL, 'midleft',
            R_VEREDICTO.width - 44, FC.minimo(14))


def _caja_hero(screen: pygame.Surface, estado: dict, mi, c: dict) -> None:
    """La caja manda en enorme, acompañada por lo gastable hoy, el margen de sueldos y el valor del club."""
    r = R_SALDO
    FC.hoja_prensa(screen, r, FC.CREMA)
    x, ancho = r.x + 18, r.width - 36

    # Cifra protagonista: En caja hoy (animada al cambiar)
    saldo_vis = FC.contar(estado, 'saldo_caja', c['saldo'])
    M.texto(screen, "EN ROJO" if c['saldo'] < 0 else "EN CAJA HOY", (x, r.y + 19), 16, 'negrita',
            M.ROJO if c['saldo'] < 0 else FC.SEPIA, 'midleft', ancho)
    M.texto(screen, FC.dinero(saldo_vis), (x - 2, r.y + 68), 72, 'titulo',
            M.ROJO if c['saldo'] < 0 else M.TINTA, 'midleft', ancho, 44)
    EXP.registrar((x, r.y + 10, ancho, 92), 'presupuesto')

    # Franja destacada: Puedes gastar hoy
    banda = pygame.Rect(x, r.y + 108, ancho, 58)
    pygame.draw.rect(screen, M.PAPEL, banda)
    pygame.draw.rect(screen, M.ROJO if not c['gastable'] else M.TINTA, (banda.x, banda.y, 5, banda.height))
    M.texto(screen, "Puedes gastar hoy", (banda.x + 14, banda.y + 18), 16, 'negrita', FC.SEPIA, 'midleft', 160)
    gast_vis = FC.contar(estado, 'gastable', c['gastable'])
    M.texto(screen, FC.dinero(gast_vis), (banda.right - 12, banda.y + 20), 34, 'titulo',
            M.TINTA if c['gastable'] else M.ROJO, 'midright', 165, 22)
    M.texto(screen, c['motivo'], (banda.x + 14, banda.y + 43), 15, 'negrita',
            FC.TINTA_SUAVE if c['gastable'] else M.ROJO, 'midleft', banda.width - 24, FC.minimo(14))
    EXP.registrar(banda, 'gastar')

    # Pie dividido en dos columnas: libre para sueldos (con mini barra de tope) y valor del club
    pygame.draw.line(screen, FC.LINEA, (x, r.y + 178), (x + ancho, r.y + 178), 1)
    col_w = (ancho - 16) // 2
    x_der = x + col_w + 16
    pygame.draw.line(screen, FC.LINEA, (x_der - 8, r.y + 184), (x_der - 8, r.bottom - 12), 1)

    ce = c.get('estricta')
    if ce:                                    # estricta: lo que manda es el tope del 70 %
        from alpha_football import economia as ECO
        pasado = ce['costo_plantilla'] > ce['limite']
        M.texto(screen, f"Plantilla (tope {ECO.TOPE_COSTO_PLANTILLA * 100:.0f} %)", (x, r.y + 190), 15, 'negrita', FC.SEPIA, 'midleft', col_w, FC.minimo(14))
        M.texto(screen, f"{ce['porcentaje']:.0f} %", (x, r.y + 213), 26, 'titulo', M.ROJO if pasado else M.TINTA, 'midleft', col_w, 18)
        M.barra(screen, (x, r.bottom - 14, col_w, 6), ce['costo_plantilla'], ce['limite'], M.ROJO if pasado else M.TINTA, FC.SALMON_SUAVE)
    else:
        M.texto(screen, "Libre p/ sueldos", (x, r.y + 190), 15, 'negrita', FC.SEPIA, 'midleft', col_w, FC.minimo(14))
        M.texto(screen, FC.dinero(c['libre']), (x, r.y + 213), 26, 'titulo',
                M.ROJO if c['libre'] < 0 else M.TINTA, 'midleft', col_w, 18)
    if c['tope'] > 0 and not ce:
        M.barra(screen, (x, r.bottom - 14, col_w, 6), c['masa'], c['tope'],
                M.ROJO if c['masa'] > c['tope'] else M.TINTA, FC.SALMON_SUAVE)
    EXP.registrar((x, r.y + 180, col_w, 58), 'sueldo_libre')

    valor = F.valor_club(mi, estado)
    M.texto(screen, "Valor del club", (x_der, r.y + 190), 15, 'negrita', FC.SEPIA, 'midleft', col_w, FC.minimo(14))
    M.texto(screen, FC.dinero(valor), (x_der, r.y + 213), 26, 'titulo',
            M.ROJO if valor < 0 else M.TINTA, 'midleft', col_w, 18)
    EXP.registrar((x_der, r.y + 180, col_w, 58), 'valor_club')


def _proyeccion_y_aguante(screen: pygame.Surface, estado: dict, c: dict) -> None:
    """Cómo cierras (gráfica de temporada estilo portada) y cuánto aguantas a este ritmo."""
    r = R_PROY
    FC.hoja_prensa(screen, r, M.PAPEL)
    x, ancho = r.x + 16, r.width - 32
    M.texto(screen, "Rumbo al cierre", (x, r.y + 22), 26, 'titulo', M.TINTA, 'midleft', 190, 20)
    etq_f = f"Faltan {c['restantes']} fechas" if c['restantes'] else "Sin fechas pendientes"
    M.texto(screen, etq_f, (x + ancho, r.y + 22), 16, 'negrita', FC.SEPIA, 'midright', 150, FC.minimo(14))

    avance = FC.entrada(estado, 'fin_grafica', (id(estado.get('liga')), c['jugados'], c['saldo']), 320)
    r_graf = pygame.Rect(x, r.y + 42, ancho, 114)
    FC.grafica_caja(screen, r_graf, estado, c, avance)

    # Cifras de cierre y mínimo
    y_num = r.y + 178
    pygame.draw.line(screen, FC.LINEA, (x, y_num - 14), (x + ancho, y_num - 14), 1)
    mal_cierre = c['proyeccion'] < c['minimo'] or c['proyeccion'] < 0
    M.texto(screen, "Al cierre:", (x, y_num), 16, 'negrita', FC.SEPIA, 'midleft')
    M.texto(screen, FC.dinero(c['proyeccion']), (x + 76, y_num + 2), 28, 'titulo',
            M.ROJO if mal_cierre else M.TINTA, 'midleft', 110, 18)
    M.texto(screen, f"Mínimo {FC.dinero(c['minimo'])}", (x + ancho, y_num), 16, 'negrita',
            M.ROJO if c['saldo'] < c['minimo'] else FC.SEPIA, 'midright', 146, FC.minimo(14))

    # Cuánto aguantas a este ritmo
    ritmo = FC.ritmo_caja(estado, c)
    banda = pygame.Rect(x, r.bottom - 50, ancho, 40)
    pygame.draw.rect(screen, FC.CREMA, banda)
    pygame.draw.rect(screen, M.ROJO if ritmo['urgente'] else M.TINTA, (banda.x, banda.y, 4, banda.height))
    ls, px = M.lineas_que_caben(ritmo['resumen'], banda.width - 18, 16, 'negrita', 2, FC.minimo(14))
    for k, ln in enumerate(ls):
        yc = banda.centery if len(ls) == 1 else banda.y + 12 + k * 17
        M.texto(screen, ln, (banda.x + 10, yc), px, 'negrita',
                M.ROJO if ritmo['urgente'] else M.TINTA, 'midleft', banda.width - 18, FC.minimo(14))
    EXP.registrar((x, r.y + 38, ancho, r.height - 46), 'proyeccion')


def _libro(screen: pygame.Surface, estado: dict, mi, c: dict) -> None:
    """Balanza visual de entradas contra salidas por concepto; al inicio sin movimientos da contexto útil."""
    r = R_LIBRO
    lib = F.libro(estado)
    FC.hoja_prensa(screen, r, M.PAPEL)
    x, ancho = r.x + 18, r.width - 36

    entradas = [
        ("Taquilla", int(lib.get('taquilla', 0) or 0)),
        ("Patrocinadores", int(lib.get('patrocinio', 0) or 0)),
        ("Camisetas", int(lib.get('camisetas', 0) or 0)),
        ("Ventas", int(lib.get('ventas', 0) or 0)),
        ("Premios", int(lib.get('premios', 0) or 0)),
        ("Directiva", int(lib.get('directiva', 0) or 0)),
    ]
    salidas = [
        ("Sueldos", int(lib.get('salarios', 0) or 0)),
        ("Fichajes", int(lib.get('fichajes', 0) or 0)),
    ]
    mant = int(c.get('mantenimiento', 0) or 0)
    if int(lib.get('obras', 0) or 0):
        salidas.append(("Obras ciudad", int(lib['obras'])))
    if mant or int(lib.get('mantenimiento', 0) or 0):
        rotulo = f"Mantenimiento ({FC.dinero(mant)}/año)" if mant else "Mantenimiento"
        salidas.append((rotulo, int(lib.get('mantenimiento', 0) or 0)))

    from alpha_football import economia as ECO
    func_anual, func_pagado = ECO.funcionamiento_info(estado)
    if func_anual:
        salidas.append((f"Funcionamiento ({FC.dinero(func_anual)}/año)", func_pagado))

    # Un rubro que cerró en contra (la multa a una marca) pesa del lado que sale
    salidas += [(t, -v) for t, v in entradas if v < 0]
    entradas = [(t, max(0, v)) for t, v in entradas]
    total_in = sum(v for _t, v in entradas)
    total_out = sum(v for _t, v in salidas)
    neto = total_in - total_out
    sin_movs = (total_in == 0 and total_out == 0)

    # Cabecera del bloque con balance neto
    M.texto(screen, "Entradas contra salidas", (x, r.y + 24), 28, 'titulo', M.TINTA, 'midleft', 340, 22)
    etq_neto = ("Sin movimientos todavía" if sin_movs
                else f"Ganando +{FC.dinero(neto)}" if neto > 0
                else "A mano ($0)" if neto == 0
                else f"Perdiendo {FC.dinero(neto)}")
    M.etiqueta(screen, etq_neto, (x + ancho, r.y + 24), 16,
               FC.SEPIA if sin_movs else (M.ROJO if neto < 0 else M.TINTA), 'midright')

    # Balanza superior (tira visual proporcional de Entra vs Sale)
    bal_r = pygame.Rect(x, r.y + 44, ancho, 24)
    avance = FC.entrada(estado, 'fin_libro', (total_in, total_out), 280)
    if sin_movs:
        pygame.draw.rect(screen, FC.CREMA, bal_r)
        pygame.draw.rect(screen, FC.LINEA, bal_r, 1)
        n_j = max(1, int(getattr(estado.get('liga'), 'num_jornadas', 22) or 22))
        sueldo_j = c['masa'] // n_j
        M.texto(screen, f"Aún no rueda el balón: por fecha pagarás ~{FC.dinero(sueldo_j)} en sueldos y cobrarás tus marcas y taquilla.",
                bal_r.center, 15, 'negrita', FC.SEPIA, 'center', bal_r.width - 16, FC.minimo(14))
    else:
        suma = max(1, total_in + total_out)
        w_in = round(bal_r.width * (total_in / suma) * avance)
        w_out = round(bal_r.width * (total_out / suma) * avance)
        pygame.draw.rect(screen, FC.CREMA, bal_r)
        if w_in > 0:
            pygame.draw.rect(screen, M.TINTA, (bal_r.x, bal_r.y, w_in, bal_r.height))
        if w_out > 0:
            pygame.draw.rect(screen, M.ROJO, (bal_r.right - w_out, bal_r.y, w_out, bal_r.height))
            if M.LECTURA['daltonicos']:
                for rx in range(bal_r.right - w_out + 4, bal_r.right, 10):
                    pygame.draw.line(screen, M.PAPEL, (rx, bal_r.y + 2), (rx - 4, bal_r.bottom - 2), 2)
        if w_in >= 110:
            M.texto(screen, f"ENTRA {FC.dinero(total_in)}", (bal_r.x + 10, bal_r.centery),
                    15, 'negrita', M.PAPEL, 'midleft', w_in - 16, FC.minimo(14))
        if w_out >= 110:
            M.texto(screen, f"SALE {FC.dinero(total_out)}", (bal_r.right - 10, bal_r.centery),
                    15, 'negrita', M.PAPEL, 'midright', w_out - 16, FC.minimo(14))

    # Dos columnas de conceptos a la misma escala
    mayor = max(1, max(abs(v) for _t, v in entradas + salidas))
    col = (ancho - 30) // 2
    x1 = x + col + 30
    pygame.draw.line(screen, FC.LINEA, (x + col + 15, r.y + 78), (x + col + 15, r.bottom - (36 if mi.balance < 0 else 14)), 1)

    for x0, titulo, filas, color_b in ((x, f"Entra ({FC.dinero(total_in)})", entradas, M.TINTA),
                                       (x1, f"Sale ({FC.dinero(total_out)})", salidas, M.ROJO)):
        M.texto(screen, titulo, (x0, r.y + 80), 20, 'titulo', color_b, 'midleft', col, 16)
        # Cuando el club está en rojo se deja sitio abajo para la banda de advertencia
        paso = 22 if mi.balance < 0 else (26 if len(filas) <= 6 else 22)
        for i, (t, v) in enumerate(filas):
            fy = r.y + 102 + i * paso
            M.texto(screen, t, (x0, fy), 16, 'texto' if v == 0 else 'negrita',
                    FC.SEPIA if v == 0 else M.TINTA, 'midleft', col - 86, FC.minimo(14))
            M.texto(screen, FC.dinero(v), (x0 + col, fy), 17, 'negrita',
                    FC.SEPIA if v == 0 else (M.ROJO if color_b == M.ROJO else M.TINTA), 'midright', 82, FC.minimo(14))
            M.barra(screen, (x0, fy + 10, col, 3), abs(v) * avance, mayor, color_b, FC.CREMA)

    # Avisos extra debajo de Salidas (deuda del espaldarazo y sanción de la liga)
    deuda = int(c.get('deuda', 0) or 0)
    paso_s = 22 if mi.balance < 0 else 26
    bajo = max(r.y + 162, r.y + 102 + len(salidas) * paso_s + 8)
    if deuda:
        M.texto(screen, f"Deuda directiva: {FC.dinero(deuda)} (al cierre)", (x1, bajo), 15, 'negrita',
                M.ROJO, 'midleft', col, FC.minimo(14))
        bajo += 22
    if c.get('sancion'):
        try:
            from alpha_football import sancion_liga as _SL
            alto_s = max(24, (r.bottom - (36 if mi.balance < 0 else 10)) - bajo)
            M.parrafo(screen, _SL.texto_corto(c['sancion']), (x1, bajo, col, alto_s),
                      15, 'negrita', M.ROJO)
        except Exception as e_san:
            logger.error(f"No se pudo mostrar la sanción de la liga: {e_san}")

    if mi.balance < 0:
        av = pygame.Rect(x, r.bottom - 30, ancho, 24)
        pygame.draw.rect(screen, M.ROJO, av)
        ult = (c.get('rescate') or {}).get('ultimatum')
        if ult:
            q = int(ult.get('restantes', 0) or 0)
            txt_rojo = f"¡ULTIMÁTUM! Queda{'n' if q != 1 else ''} {q} fecha{'s' if q != 1 else ''} para salir del rojo o despido."
        else:
            txt_rojo = f"¡EN ROJO! {c['en_rojo']}/{F.JORNADAS_ROJO_VENTA} fechas. A la cuarta entra el rescate. Cerrar así: −{F.PUNTOS_QUIEBRA} pts."
        M.texto(screen, txt_rojo, av.center, 15, 'negrita', M.PAPEL, 'center', av.width - 14, FC.minimo(14))


def _alertas(screen: pygame.Surface, avisos: list, mouse_pos, abierto: bool) -> None:
    """Hoja negra editorial (como Contratos en la portada): qué hacer ahora con acción directa."""
    r = R_ALERTAS
    mundo.hoja(screen, FC.SECCION, r, M.TINTA)
    x, ancho = r.x + 16, r.width - 32
    resto = len(avisos) - 2
    M.texto(screen, "Qué hacer ahora", (x, r.y + 22), 28, 'titulo', M.PAPEL, 'midleft', 280, 20)
    if resto > 0:
        M.etiqueta(screen, f"+{resto} más", (r.right - 16, r.y + 22), 15, M.ROJO, 'midright')

    primero = True
    for i, (t, boton, _adonde) in enumerate(avisos[:2]):
        rb = rect_alerta(i)
        if i:
            pygame.draw.line(screen, (60, 60, 60), (x, rb.y - 8), (r.right - 16, rb.y - 8), 1)
        w_txt = (rb.x - x - 12) if boton else ancho
        ls, px = M.lineas_que_caben(t, w_txt, 17, 'negrita', 2, FC.minimo(14))
        for k, ln in enumerate(ls):
            yc = rb.centery if len(ls) == 1 else rb.y + 10 + k * 19
            M.texto(screen, ln, (x, yc), px, 'negrita', M.PAPEL, 'midleft', w_txt, FC.minimo(14))
        if boton:
            M.boton(screen, rb, boton, rb.collidepoint(mouse_pos), principal=primero and not abierto, px=16)
            primero = False


def _motivo_sin_trato(estado: dict, obj: dict) -> str:
    """Por qué hoy no se puede firmar un espaldarazo ('' si se puede)."""
    from alpha_football import directiva as D, temporada as T
    if obj.get('espaldarazo'):
        return "Ya firmaste un trato esta temporada."
    from alpha_football import economia as ECO
    if ECO.bloqueado(estado):
        return "No puedes firmar por incumplir el trato anterior."
    if T.segunda_mitad(estado):
        return "Solo se firma antes de la mitad de la temporada."
    if D.calif_dt(estado) < D.CALIF_ESPALDARAZO:
        return f"Se niegan: piden calificación {D.CALIF_ESPALDARAZO} y tienes {D.calif_dt(estado)}."
    if int(obj.get('presupuesto_ref', 0) or 0) <= 0:
        return "Empezaste sin presupuesto: no hay sobre qué calcular."
    return ""


def _rescate(screen: pygame.Surface, estado: dict, c: dict, mouse_pos, abierto: bool) -> None:
    """Bloque del préstamo del presidente: deuda, cuota, cuántas faltan y botón PAGAR TODO (P)."""
    res = c.get('rescate') or {}
    r = R_RESCATE
    FC.hoja_prensa(screen, r, FC.CREMA)
    pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 6, r.height))
    x, ancho = r.x + 16, r.width - 32
    M.texto(screen, "Préstamo del presidente", (x, r.y + 22), 25, 'titulo', M.TINTA, 'midleft', 280, 18)
    etq = "Sin recargo hoy" if res.get('sin_recargo') else ("2.º rescate" if res.get('bloqueo_sueldo') else f"{res['cuotas_restantes']} cuotas")
    M.etiqueta(screen, etq, (r.right - 16, r.y + 22), 14, M.TINTA if res.get('sin_recargo') else M.ROJO, 'midright')

    linea1 = f"Debes {FC.dinero(res['deuda'])}  ·  Cuota {FC.dinero(res['cuota'])}  ·  Faltan {res['cuotas_restantes']}"
    M.texto(screen, linea1, (x, r.y + 49), 16, 'negrita', M.ROJO, 'midleft', ancho, FC.minimo(14))
    regla = f"Solo fichas con ventas ({FC.dinero(res['bolsa_ventas'])}) · Sin obras"
    if res.get('bloqueo_sueldo'):
        regla += " · Sin subir sueldos"
    M.texto(screen, regla, (x, r.y + 71), 15, 'texto', FC.SEPIA, 'midleft', ancho, FC.minimo(14))

    pago_hoy = int(res.get('pago_hoy', res.get('deuda', 0)) or 0)
    puede = int(c.get('saldo', 0) or 0) >= pago_hoy and not abierto
    M.boton(screen, R_PAGAR_RESCATE, "PAGAR TODO (P)",
            puede and R_PAGAR_RESCATE.collidepoint(mouse_pos), principal=puede, activo=puede, px=16)

    msg = estado.get('rescate_msg')
    der_x, der_w = R_PAGAR_RESCATE.right + 12, r.right - R_PAGAR_RESCATE.right - 22
    if msg:
        M.texto(screen, str(msg), (der_x, R_PAGAR_RESCATE.centery), 14, 'negrita',
                M.TINTA if str(msg).startswith("Deuda liquidada") else M.ROJO, 'midleft', der_w, FC.minimo(14))
    elif puede:
        txt_hoy = f"Pagas {FC.dinero(pago_hoy)}" + (" sin recargo" if res.get('sin_recargo') else "")
        M.texto(screen, txt_hoy, (der_x, R_PAGAR_RESCATE.centery), 15, 'negrita', M.TINTA, 'midleft', der_w, FC.minimo(14))
    else:
        falta = max(0, pago_hoy - int(c.get('saldo', 0) or 0))
        M.texto(screen, f"Faltan {FC.dinero(falta)} en caja", (der_x, R_PAGAR_RESCATE.centery), 15, 'negrita',
                M.ROJO, 'midleft', der_w, FC.minimo(14))


def _trato(screen: pygame.Surface, estado: dict, obj: dict, c: dict, mouse_pos, abierto: bool,
           compacto: bool = False) -> None:
    """Tarjeta de Espaldarazo en crema salmón: plata ahora a cambio de meta más alta."""
    from alpha_football import directiva as D
    r = R_ESP_COMPACTO if compacto else R_ESP
    r_btn = R_ESPALDARAZO_COMPACTO if compacto else R_ESPALDARAZO
    FC.hoja_prensa(screen, r, FC.CREMA)
    x, ancho = r.x + 16, r.width - 32
    calif = D.calif_dt(estado)

    from alpha_football import economia as ECO
    es_est = ECO.estricta(estado)
    frase = ("Plata ahora: devuelves 10 % más si cumples y 25 % más si fallas." if es_est else
             "Plata ahora, meta más alta y devolución al cierre." if ECO.realista(estado) else
             "Plata ahora, meta más alta y devuelves una parte al cierre.")
    M.texto(screen, "Préstamo del banco" if es_est else "Espaldarazo: un trato", (x, r.y + (20 if compacto else 24)), 24 if compacto else 26,
            'titulo', M.TINTA, 'midleft', 280, 18)
    r_cal = M.etiqueta(screen, f"Calif. {calif}/{D.CALIF_ESPALDARAZO}+", (r.right - 16, r.y + (20 if compacto else 24)),
                       14 if compacto else 15, M.TINTA if calif >= D.CALIF_ESPALDARAZO else M.ROJO, 'midright')
    EXP.registrar(r_cal, 'calificacion_dt')

    motivo = _motivo_sin_trato(estado, obj)
    if compacto:
        nota = motivo or frase
        M.texto(screen, nota, (x, r.y + 46), 15, 'negrita' if motivo else 'texto',
                M.ROJO if motivo else FC.SEPIA, 'midleft', ancho, FC.minimo(14))
    else:
        M.texto(screen, frase, (x, r.y + 56), 16, 'negrita', M.TINTA, 'midleft', ancho, FC.minimo(14))
        EXP.registrar((x, r.y + 42, ancho, 28), 'espaldarazo')
        nota = motivo or "Una vez por temporada. Sube también el tope salarial."
        M.texto(screen, nota, (x, r.y + 82), 15, 'negrita' if motivo else 'texto',
                M.ROJO if motivo else FC.SEPIA, 'midleft', ancho, FC.minimo(14))

    pedido = bool(obj.get('espaldarazo'))
    M.boton(screen, r_btn, "TRATO YA FIRMADO" if pedido else "VER LAS 3 OFERTAS",
            (not pedido and not abierto) and r_btn.collidepoint(mouse_pos), activo=not pedido, px=16 if compacto else 17)

    msg = estado.get('espaldarazo_msg')
    if msg:
        M.parrafo(screen, msg, (r_btn.right + 12, r_btn.y - 2,
                                r.right - r_btn.right - 22, r_btn.height + 6),
                  14, 'negrita', M.TINTA if msg.startswith(("Aprobado", "Ahora")) else M.ROJO)
    elif pedido and c.get('deuda'):
        M.texto(screen, f"Devuelves {FC.dinero(c['deuda'])} al cierre",
                (r_btn.right + 12, r_btn.centery), 15, 'negrita', M.ROJO,
                'midleft', r.right - r_btn.right - 22, FC.minimo(14))


def rect_ver_camisetas(compacto: bool = False) -> pygame.Rect:
    r = R_CAM_COMPACTO if compacto else R_CAMISETAS
    return pygame.Rect(r.x + 186, r.y + (6 if compacto else 9), 124, 28 if compacto else 30)


def _camisetas(screen: pygame.Surface, estado: dict, compacto: bool = False) -> None:
    """Venta de camisetas (popularidad, ritmo anual y cobrado) y placas de tus tres marcas."""
    r = R_CAM_COMPACTO if compacto else R_CAMISETAS
    FC.hoja_prensa(screen, r, M.PAPEL)
    x, ancho = r.x + 16, r.width - 32
    M.texto(screen, "Camisetas", (x, r.y + (20 if compacto else 24)), 24 if compacto else 26,
            'titulo', M.TINTA, 'midleft', 164, 18)
    rb = rect_ver_camisetas(compacto)      # quién las vende: estatus_ventana
    M.boton(screen, rb, "¿DE QUIÉN? (Z)", rb.collidepoint(pygame.mouse.get_pos()), px=15)

    try:
        cam = F.info_camisetas(estado)
        sube = cam['tendencia']
        tendencia = "subiendo" if sube > 0.05 else "bajando" if sube < -0.05 else "estable"
        M.texto(screen, f"{FC.dinero(cam['ingreso_anual'])}/año", (r.right - 16, r.y + (20 if compacto else 24)),
                22 if compacto else 24, 'titulo', M.TINTA, 'midright', 170, 16)
        M.texto(screen, f"Popularidad {cam['popularidad']:.0f}/100, {tendencia}", (x, r.y + (42 if compacto else 52)),
                15 if compacto else 17, 'negrita', M.TINTA if sube >= -0.05 else M.ROJO, 'midleft', 240, FC.minimo(14))
        M.barra(screen, (x + 246, r.y + (36 if compacto else 46), ancho - 246, 10 if compacto else 12),
                cam['popularidad'], 100, M.TINTA, FC.CREMA)
        if not compacto:
            M.texto(screen, f"Cobrado esta temporada: {FC.dinero(cam['cobrado'])}.",
                    (x, r.y + 76), 16, 'texto', FC.SEPIA, 'midleft', ancho, FC.minimo(14))
            EXP.registrar((x, r.y + 38, ancho, 48), 'popularidad')
    except Exception as e_cam:
        logger.error(f"No se pudo mostrar la venta de camisetas: {e_cam}")

    # Placas de las tres marcas activas
    try:
        from alpha_football import patrocinios as _P
        contratos = _P.datos(estado)['contratos']
        w = (ancho - 16) // 3
        y_box = r.y + (56 if compacto else 96)
        h_box = 42 if compacto else 66
        for i, (esp, _w) in enumerate(_P.ESPACIOS):
            caja = pygame.Rect(x + i * (w + 8), y_box, w, h_box)
            pygame.draw.rect(screen, FC.CREMA, caja)
            pygame.draw.rect(screen, FC.LINEA, caja, 1)
            contrato = contratos.get(esp)
            if contrato:
                s = LOGOS.logo(contrato['marca'], w - 12, 24 if compacto else 40, 'color')
                screen.blit(s, s.get_rect(center=(caja.centerx, caja.y + (15 if compacto else 24))))
            else:
                M.texto(screen, "Libre", (caja.centerx, caja.y + (15 if compacto else 24)), 18 if compacto else 22,
                        'titulo', M.ROJO, 'center', w - 8)
            M.texto(screen, _P.NOMBRE_ESPACIO[esp], (caja.centerx, caja.bottom - (9 if compacto else 12)), 14, 'negrita',
                    FC.SEPIA, 'center', w - 8, FC.minimo(14))
    except Exception as e_pat:
        logger.error(f"No se pudieron mostrar los patrocinadores: {e_pat}")


# ════════════════════════════════════════════════════════════ overlay espaldarazo
def _ventana_trato(screen: pygame.Surface, estado: dict, obj: dict, c: dict, mouse_pos) -> None:
    """Las tres ofertas lado a lado como contratos de prensa: te dan, la meta sube, devuelves."""
    from alpha_football import directiva as D, economia as ECO
    es_est = ECO.estricta(estado)
    M.ventana(screen, R_OVERLAY, "Préstamo del banco: elige el monto" if es_est else "Espaldarazo: elige tu trato")
    motivo = _motivo_sin_trato(estado, obj)
    sel = estado.get('espaldarazo_sel')

    for op, r in zip(D.opciones_espaldarazo(estado), _rects_espaldarazo()):
        disp = op['disponible'] and not motivo
        elegido = disp and sel == op['nivel']
        encima = disp and r.collidepoint(mouse_pos)
        if disp:
            navegacion.registrar(r, f"Trato {op['nivel'] + 1}")
        fondo_t = M.TONO if not disp else (FC.CREMA if elegido else M.PAPEL)
        pygame.draw.rect(screen, fondo_t, r)
        pygame.draw.rect(screen, M.ROJO if elegido else M.TINTA, r, 5 if (elegido or encima) else 2)

        cab = pygame.Rect(r.x, r.y, r.width, 40)
        pygame.draw.rect(screen, M.TINTA if elegido else (FC.SEPIA if disp else M.GRIS), cab)
        M.texto(screen, f"{op['nivel'] + 1}) Trato {('chico', 'mediano', 'grande')[op['nivel']]}",
                (cab.x + 14, cab.centery + 1), 28, 'titulo', M.PAPEL, 'midleft')
        if elegido:
            M.texto(screen, "ELEGIDO", (cab.right - 12, cab.centery), 16, 'negrita', M.ROJO_CLARO, 'midright')

        x, ancho = r.x + 16, r.width - 32
        devuelve = op.get('devolucion_ok', int(op['monto'] * (1.0 if op['sin_subir'] else D.DEVOLUCION_ESPALDARAZO)))
        M.texto(screen, "Te dan ahora", (x, r.y + 62), 16, 'negrita', FC.SEPIA, 'midleft')
        M.texto(screen, f"+{FC.dinero(op['monto'])}", (x, r.y + 100), 54, 'titulo', M.TINTA, 'midleft', ancho, 30)

        pygame.draw.line(screen, FC.LINEA, (x, r.y + 124), (x + ancho, r.y + 124), 1)
        M.texto(screen, "La meta pasa a ser", (x, r.y + 142), 16, 'negrita', FC.SEPIA, 'midleft')
        meta = op['texto'].split(', y se')[0]
        ls, px = M.lineas_que_caben(meta, ancho, 19, 'negrita', 3, FC.minimo(14))
        for k, linea in enumerate(ls):
            M.texto(screen, linea, (x, r.y + 166 + k * 22), px, 'negrita', M.TINTA, 'midleft', ancho, FC.minimo(14))

        pygame.draw.line(screen, FC.LINEA, (x, r.y + 230), (x + ancho, r.y + 230), 1)
        M.texto(screen, "Si cumples, devuelves" if 'devolucion_ok' in op else "Devuelves al cierre", (x, r.y + 246), 16, 'negrita', FC.SEPIA, 'midleft')
        M.texto(screen, FC.dinero(devuelve), (x, r.y + 280), 40, 'titulo', M.ROJO, 'midleft', ancho, 24)
        if 'devolucion_fallo' in op:
            nota = f"Si fallas: {FC.dinero(op['devolucion_fallo'])}, -10 de calificación."
        elif op['fase'] and not op['sin_subir']:
            nota = f"Si fallas la copa, devuelves {FC.dinero(op['monto'])}."
        elif op['sin_subir']:
            nota = "No queda meta que subir: se devuelve todo."
        else:
            nota = "La mitad de lo que te dan."
        M.texto(screen, nota, (x, r.y + 310), 15, 'texto', M.TINTA, 'midleft', ancho, FC.minimo(14))

        tope = c['tope'] + int(c['tope'] * op['pct'])
        M.texto(screen, f"Tope salarial: {FC.dinero(c['tope'])} → {FC.dinero(tope)}", (x, r.y + 336), 16, 'negrita',
                M.TINTA, 'midleft', ancho, FC.minimo(14))

    pie = motivo or ("Toca una oferta y confirma. Nada se firma sin tu permiso." if sel is None
                     else "Revisa las cifras: el trato no se deshace.")
    if 'devolucion_fallo' in op and not motivo:
        pie = "Si fallas: sin aporte al cierre ni otro trato la próxima temporada."
    M.texto(screen, pie, (R_OVERLAY.x + 20, R_OVERLAY.bottom - 39), 18, 'negrita', M.ROJO if motivo else M.TINTA,
            'midleft', R_CANCELAR.x - R_OVERLAY.x - 36, FC.minimo(14))
    M.boton(screen, R_CANCELAR, "CERRAR (ESC)", R_CANCELAR.collidepoint(mouse_pos), px=18)
    listo = sel is not None and not motivo
    M.boton(screen, R_FIRMAR, "FIRMAR EL TRATO (Enter)", listo and R_FIRMAR.collidepoint(mouse_pos), activo=listo,
            principal=listo)


# ════════════════════════════════════════════════════════════ entrada principal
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
        historial = bool(estado.get('historial_trans_abierto'))
        c = FC.cuentas(estado)
        avisos = FC.alertas(estado, c)
        hay_rescate = bool((c.get('rescate') or {}).get('activo'))
        r_btn_esp = R_ESPALDARAZO_COMPACTO if hay_rescate else R_ESPALDARAZO
        firmar = None
        pagar_rescate = False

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
            if abierto:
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
            if historial:
                movs_vacio = not F.transacciones(estado)
                if esc or tecla == pygame.K_t or (clic and (_volver().collidepoint(clic)
                                                            or (movs_vacio and R_MOV_VOLVER.collidepoint(clic)))):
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
                estado.pop('rescate_msg', None)
                return 'league_screen'
            if hay_rescate and (tecla == pygame.K_p or (clic and R_PAGAR_RESCATE.collidepoint(clic))):
                pagar_rescate = True
            elif tecla == pygame.K_z or (clic and rect_ver_camisetas(hay_rescate).collidepoint(clic)):
                from alpha_football.ui import estatus_ventana
                estatus_ventana.abrir(estado, mi)
            elif clic and r_btn_esp.collidepoint(clic) and not obj.get('espaldarazo'):
                estado['espaldarazo_abierto'] = abierto = True
                estado.pop('espaldarazo_sel', None)
            elif clic:
                for i, (_t, boton, adonde) in enumerate(avisos[:2]):
                    if boton and rect_alerta(i).collidepoint(clic):
                        return FC.abrir(estado, adonde)

        if pagar_rescate:
            try:
                from alpha_football import rescate as RES
                _ok, estado['rescate_msg'] = RES.pagar_todo(estado)
            except Exception as e_pag:
                logger.error(f"Error al liquidar el rescate: {e_pag}")
            c = FC.cuentas(estado)
            avisos = FC.alertas(estado, c)
            hay_rescate = bool((c.get('rescate') or {}).get('activo'))

        if firmar is not None:
            try:
                _ok, estado['espaldarazo_msg'] = D.pedir_espaldarazo(estado, firmar)
            except Exception as e_esp:
                logger.error(f"Error al pedir el espaldarazo: {e_esp}")
            obj = D.definir_objetivo(estado) or {}
            c = FC.cuentas(estado)
            avisos = FC.alertas(estado, c)

        if historial:
            _dibujar_historial(screen, estado, mi, liga, mouse_pos)
            return None

        FC.cabecera(screen, estado, 'resumen', mouse_pos, "Finanzas", _volver(),
                    f"{liga.nombre}  ·  Temporada {estado.get('temporada', 1)}",
                    edicion=f"{mi.nombre} · Faltan {c['restantes']} fechas" if c['restantes'] else mi.nombre)
        _veredicto(screen, estado, c)
        _caja_hero(screen, estado, mi, c)
        _proyeccion_y_aguante(screen, estado, c)
        _libro(screen, estado, mi, c)
        _alertas(screen, avisos, mouse_pos, abierto)
        if hay_rescate:
            _rescate(screen, estado, c, mouse_pos, abierto)
        _trato(screen, estado, obj, c, mouse_pos, abierto, compacto=hay_rescate)
        _camisetas(screen, estado, compacto=hay_rescate)
        if abierto:
            _ventana_trato(screen, estado, obj, c, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en finanzas_screen: {e}", exc_info=True)
        return 'league_screen'
