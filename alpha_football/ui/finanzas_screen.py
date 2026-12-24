# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Finanzas (Pygame)
v2.9.0: saldo, ingresos y gastos de la temporada (taquilla, patrocinio, salarios,
fichajes, ventas, premios), proyección al cierre, masa salarial y aviso de quiebra.
v4.7.0: valor del club, barra de masa salarial y espaldarazo financiero (antes en OBJETIVOS);
los contratos que vencen ya no se muestran aquí.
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

logger = logging.getLogger(__name__)

R_SALDO = pygame.Rect(24, 64, 392, 320)
R_LIBRO = pygame.Rect(428, 64, 828, 320)
R_ESP = pygame.Rect(24, 396, 1232, 300)        # v4.7.0: espaldarazo (antes contratos); termina en y=696
R_ESPALDARAZO = pygame.Rect(R_ESP.x + 20, R_ESP.y + 190, 460, 48)
R_CAMISETAS = pygame.Rect(R_ESP.x + 600, R_ESP.y, 632, 300)     # v0.4.26.0: venta de camisetas (mitad derecha de R_ESP)
R_OVERLAY = pygame.Rect(SCREEN_W // 2 - 360, 180, 720, 340)
R_HISTORIAL = pygame.Rect(778, 14, 318, 36)       # v0.4.27.0: botón HISTORIAL DE TRANSACCIONES (junto a VOLVER)
R_LISTA = pygame.Rect(24, 64, 1232, 632)          # v0.4.27.0: la lista del historial; termina en y=696
FILAS_HISTORIAL, ALTO_FILA = 17, 32


def _rects_espaldarazo() -> list:
    return [pygame.Rect(R_OVERLAY.x + 20, R_OVERLAY.y + 70 + i * 64, R_OVERLAY.width - 40, 54) for i in range(3)]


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
               f"{len(movs)} movimiento{'s' if len(movs) != 1 else ''}  ·  T o ESC vuelven a Finanzas", mi, _volver())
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
        M.texto(screen, ("+" if importe >= 0 else "") + _m(importe), (R_LISTA.right - 30, fila.centery), 20, 'negrita',
                M.TINTA if importe >= 0 else M.ROJO, 'midright')
    M.deslizador(screen, (R_LISTA.right - 12, y, 7, FILAS_HISTORIAL * ALTO_FILA), desde, FILAS_HISTORIAL, len(movs),
                 R_LISTA, lambda n: estado.__setitem__('historial_trans_scroll', n))
    M.texto(screen, "↑ ↓ RePág AvPág o la rueda del ratón desplazan.", (R_LISTA.x + 20, R_LISTA.bottom - 20), 16,
            'texto', M.GRIS, 'midleft')


def _m(v) -> str:
    v = int(v or 0)
    signo = "−" if v < 0 else ""
    v = abs(v)
    return f"{signo}${v / 1_000_000:.1f}M" if v >= 1_000_000 else f"{signo}${v / 1000:.0f}K"


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        mi, liga = estado.get('mi_equipo'), estado.get('liga')
        if mi is None or liga is None:
            return 'league_screen'
        from alpha_football import directiva as D
        obj = D.definir_objetivo(estado) or {}
        mouse_pos = pygame.mouse.get_pos()
        abierto = bool(estado.get('espaldarazo_abierto'))
        historial = bool(estado.get('historial_trans_abierto'))      # v0.4.27.0
        nivel = None
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            esc = ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
            tecla_t = ev.type == pygame.KEYDOWN and ev.key == pygame.K_t
            if historial:     # v0.4.27.0: HISTORIAL DE TRANSACCIONES (T, ESC o VOLVER cierran; scroll con rueda/flechas)
                if esc or tecla_t or (clic and _volver().collidepoint(clic)):
                    estado.pop('historial_trans_abierto', None)
                    estado.pop('historial_trans_scroll', None)
                    historial = False
                else:
                    paso = _paso_scroll(ev)
                    if paso:
                        estado['historial_trans_scroll'] = max(0, int(estado.get('historial_trans_scroll', 0) or 0) + paso)
                continue
            if not abierto and (tecla_t or (clic and R_HISTORIAL.collidepoint(clic))):
                estado['historial_trans_abierto'] = historial = True
                estado['historial_trans_scroll'] = 0
                continue
            if abierto:       # overlay del espaldarazo (1/2/3 o clic; ESC cierra)
                if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    nivel = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2}[ev.key]
                elif esc:
                    estado.pop('espaldarazo_abierto', None)
                    abierto = False
                elif clic:
                    nivel = next((i for i, r in enumerate(_rects_espaldarazo()) if r.collidepoint(clic)), None)
                continue
            if esc or (clic and _volver().collidepoint(clic)):
                estado.pop('espaldarazo_msg', None)
                return 'league_screen'
            if clic and R_ESPALDARAZO.collidepoint(clic) and not obj.get('espaldarazo'):
                estado['espaldarazo_abierto'] = abierto = True
        if abierto and nivel is not None:
            try:
                _ok, estado['espaldarazo_msg'] = D.pedir_espaldarazo(estado, nivel)
            except Exception as e_esp:
                logger.error(f"Error al pedir el espaldarazo: {e_esp}")
            estado.pop('espaldarazo_abierto', None)
            abierto = False
            obj = D.definir_objetivo(estado) or {}

        if historial:     # v0.4.27.0: la pantalla del historial ocupa FINANZAS entera
            _dibujar_historial(screen, estado, mi, liga, mouse_pos)
            return None

        lib = F.libro(estado)
        n = max(1, int(liga.num_jornadas or 10))
        restantes = max(0, n - sum(1 for p in liga.calendario if p.jugado and mi.id in (p.local_id, p.visitante_id)))
        medio = F.presupuesto_medio(liga)
        masa = F.masa_salarial(mi, estado)
        try:   # v4.9.0: el patrocinio por jornada sale de los contratos
            from alpha_football import patrocinios as _P
            patro_jornada = _P.cobro_jornada(estado)
        except Exception:
            patro_jornada = int(medio * F.PATROCINIO_FRAC / n)
        por_jornada = patro_jornada + int(medio * F.TAQUILLA_FRAC / n) - masa // n
        proyeccion = mi.balance + por_jornada * restantes
        dc = estado.get('datos_carrera') or {}

        draw_gradient_bg(screen)
        M.cabecera(screen, "Finanzas", mouse_pos, f"{liga.nombre}  ·  Temporada {estado.get('temporada', 1)}", mi,
                   _volver(), R_HISTORIAL.x - 12)
        M.boton(screen, R_HISTORIAL, "HISTORIAL DE TRANSACCIONES",     # v0.4.27.0
                (not abierto) and R_HISTORIAL.collidepoint(mouse_pos), px=18)

        def rojo_si(v):
            return M.TINTA if v >= 0 else M.ROJO

        # --- Saldo ---
        M.vineta(screen, R_SALDO)
        M.titulo_bloque(screen, R_SALDO, "Saldo", "", 36)
        x, y = R_SALDO.x + 20, R_SALDO.y + 36
        ancho = R_SALDO.width - 40
        M.texto(screen, _m(mi.balance), (x, y + 40), 68, 'titulo', rojo_si(mi.balance), 'midleft', ancho)
        EXP.registrar((x, y + 8, ancho, 64), 'presupuesto')
        M.texto(screen, f"Proyección al cierre ({restantes} jornadas): {_m(proyeccion)}", (x, y + 88), 18, 'negrita',
                rojo_si(proyeccion), 'midleft', ancho)
        # v4.7.0: valor del club = valor de mercado de la plantilla + saldo
        valor = F.valor_club(mi, estado)      # v0.4.26.0: con la venta de camisetas
        pygame.draw.line(screen, M.TINTA, (x, y + 110), (x + ancho, y + 110), 2)
        M.texto(screen, "Valor del club", (x, y + 134), 18, 'texto', M.GRIS, 'midleft')
        M.texto(screen, _m(valor), (x + ancho, y + 134), 36, 'titulo', rojo_si(valor), 'midright')
        proy_valor = valor - mi.balance + proyeccion
        M.texto(screen, "Proyección al cierre", (x, y + 168), 18, 'texto', M.GRIS, 'midleft')
        M.texto(screen, _m(proy_valor), (x + ancho, y + 168), 20, 'negrita', rojo_si(proy_valor), 'midright')
        try:   # v4.7.0: barra de masa salarial contra el tope de la directiva
            tope = int(obj.get('tope_salarial', 0) or 0)
            frac_m = masa / tope if tope else 0.0
            M.texto(screen, "Masa salarial", (x, y + 214), 19, 'negrita', ancla='midleft')
            M.texto(screen, f"{_m(masa)} de {_m(tope)}", (x + ancho, y + 214), 19, 'negrita', ancla='midright')
            M.barra(screen, (x, y + 232, ancho, 18), frac_m, 1.0, M.ROJO if frac_m > 1.0 else M.TINTA)
        except Exception as e_masa:
            logger.error(f"No se pudo mostrar la barra de masa salarial: {e_masa}")

        # --- Libro de la temporada ---
        M.vineta(screen, R_LIBRO)
        M.titulo_bloque(screen, R_LIBRO, "Ingresos y gastos de la temporada", "", 36)
        ingresos = [("Taquilla", lib['taquilla']), ("Patrocinio", lib['patrocinio']),
                    ("Camisetas", lib.get('camisetas', 0)),      # v0.4.26.0: venta de camisetas
                    ("Ventas", lib['ventas']), ("Premios", lib['premios']),
                    ("Directiva", lib.get('directiva', 0))]      # v3.2.0: espaldarazo
        gastos = [("Salarios", lib['salarios']), ("Fichajes", lib['fichajes'])]
        col = (R_LIBRO.width - 60) // 2
        neto = sum(v for _t, v in ingresos) - sum(v for _t, v in gastos)
        for x0, titulo, filas, signo, color in ((R_LIBRO.x + 20, "Entra", ingresos, "+", M.TINTA),
                                                (R_LIBRO.x + 40 + col, "Sale", gastos, "−", M.ROJO)):
            M.texto(screen, titulo, (x0, R_LIBRO.y + 56), 26, 'titulo', ancla='midleft')
            pygame.draw.line(screen, M.TINTA, (x0, R_LIBRO.y + 72), (x0 + col, R_LIBRO.y + 72), 2)
            for i, (t, v) in enumerate(filas):
                r_f = pygame.Rect(x0, R_LIBRO.y + 74 + i * 27, col, 27)
                M.franja(screen, r_f, i)
                M.texto(screen, t, (x0 + 10, r_f.centery), 18, ancla='midleft')
                M.texto(screen, signo + _m(v), (r_f.right - 10, r_f.centery), 20, 'negrita', color, 'midright')
        x0 = R_LIBRO.x + 40 + col
        deuda = D.deuda_espaldarazo(estado)      # v4.6.0: deuda del espaldarazo financiero
        if deuda:
            M.texto(screen, f"Deuda con la directiva: {_m(deuda)} (se descuenta al cierre)", (x0, R_LIBRO.y + 146), 17,
                    'negrita', M.ROJO, 'midleft', col)
        try:   # v0.4.17.0: la sanción de la liga a la vista toda la temporada sancionada
            from alpha_football import sancion_liga as _SL
            sancion = _SL.activa(estado)
            if sancion:
                M.parrafo(screen, _SL.texto_corto(sancion), (x0, R_LIBRO.y + 164, col, 66), 17, 'negrita', M.ROJO)
        except Exception as e_san:
            logger.error(f"No se pudo mostrar la sanción de la liga: {e_san}")
        r_neto = pygame.Rect(R_LIBRO.x + 20, R_LIBRO.y + 242, R_LIBRO.width - 40, 40 if mi.balance < 0 else 58)
        pygame.draw.rect(screen, M.ROJO if neto < 0 else M.TINTA, r_neto)
        M.texto(screen, "Neto de la temporada", (r_neto.x + 16, r_neto.centery + 1), 30, 'titulo', M.PAPEL, 'midleft')
        M.texto(screen, f"{'+' if neto >= 0 else ''}{_m(neto)}", (r_neto.right - 16, r_neto.centery + 2), 40, 'titulo',
                M.PAPEL, 'midright')
        if mi.balance < 0:
            rojo = int(dc.get('jornadas_en_rojo', 0) or 0)
            M.texto(screen, f"¡EN ROJO! {rojo}/{F.JORNADAS_ROJO_VENTA} jornadas: al llegar a {F.JORNADAS_ROJO_VENTA} "
                            f"venden a tu mejor jugador. Cerrar así: −{F.PUNTOS_QUIEBRA} pts.",
                    (R_LIBRO.x + 20, R_LIBRO.bottom - 20), 17, 'negrita', M.ROJO, 'midleft', R_LIBRO.width - 40)

        # --- v4.7.0: espaldarazo financiero (antes en OBJETIVOS) ---
        M.vineta(screen, R_ESP)
        M.titulo_bloque(screen, (R_ESP.x, R_ESP.y, R_CAMISETAS.x - R_ESP.x, R_ESP.height), "Espaldarazo financiero", "", 36)
        ex, ancho = R_ESP.x + 20, 560
        M.parrafo(screen, "Dinero de la directiva ahora a cambio de una meta de liga más alta. La mitad se descuenta "
                          "de las ganancias al cierre.", (ex, R_ESP.y + 48, ancho, 50), 19)
        EXP.registrar((ex, R_ESP.y + 100, ancho, 46), 'calificacion_dt')
        M.parrafo(screen, f"Una vez por temporada, hasta la mitad de la liga, con calificación de DT de "
                          f"{D.CALIF_ESPALDARAZO} o más.", (ex, R_ESP.y + 100, ancho, 46), 17, color=M.GRIS)
        M.texto(screen, f"Meta de liga actual: {obj.get('texto', '—')}", (ex, R_ESP.y + 166), 19, 'negrita',
                ancla='midleft', ancho=ancho)
        pedido_esp = bool(obj.get('espaldarazo'))
        M.boton(screen, R_ESPALDARAZO, "ESPALDARAZO YA PEDIDO" if pedido_esp else "PEDIR ESPALDARAZO FINANCIERO",
                (not pedido_esp) and R_ESPALDARAZO.collidepoint(mouse_pos), activo=not pedido_esp,
                principal=not abierto)
        msg_esp = estado.get('espaldarazo_msg')
        if msg_esp:
            M.parrafo(screen, msg_esp, (ex, R_ESPALDARAZO.bottom + 8, ancho, 46), 16, 'negrita',
                      M.TINTA if msg_esp.startswith(("Aprobado", "Ahora")) else M.ROJO)

        try:   # v0.4.26.0: venta de camisetas: popularidad, ingreso y lo que suma al valor del club
            cam = F.info_camisetas(estado)
            M.titulo_bloque(screen, R_CAMISETAS, "Venta de camisetas", "", 36)
            pygame.draw.line(screen, M.TINTA, R_CAMISETAS.topleft, R_CAMISETAS.bottomleft, 3)
            cx, cy, ancho = R_CAMISETAS.x + 20, R_CAMISETAS.y + 48, R_CAMISETAS.width - 40
            sube = cam['tendencia']
            tendencia = f"subiendo {sube:+.1f}" if sube > 0.05 else f"bajando {sube:+.1f}" if sube < -0.05 else "estable"
            M.texto(screen, f"Popularidad {cam['popularidad']:.0f}/100, {tendencia}", (cx, cy + 10), 22, 'negrita',
                    M.TINTA if sube >= 0 else M.ROJO, 'midleft', ancho)
            M.barra(screen, (cx, cy + 30, ancho, 16), cam['popularidad'], 100, M.TINTA)
            M.texto(screen, f"Con la de hoy: {_m(cam['ingreso_anual'])} al año. Cobrado esta temporada: "
                            f"{_m(cam['cobrado'])}.", (cx, cy + 66), 18, ancla='midleft', ancho=ancho)
            # v0.4.27.0: sin las dos líneas de abajo ("Suma X al valor del club…", "Se dispara si rindes…")
        except Exception as e_cam:
            logger.error(f"No se pudo mostrar la venta de camisetas: {e_cam}")

        try:    # las marcas que ponen la plata, con su logo
            from alpha_football import patrocinios as _P
            contratos = _P.datos(estado)['contratos']
            cx, y0 = R_CAMISETAS.x + 20, R_CAMISETAS.y + 144
            M.texto(screen, "Quién pone la plata", (cx, y0), 24, 'titulo', ancla='midleft')
            for i, (esp, _w) in enumerate(_P.ESPACIOS):
                c = pygame.Rect(cx + i * 201, y0 + 20, 190, 112)
                pygame.draw.rect(screen, M.TINTA, c, 2)
                contrato = contratos.get(esp)
                M.texto(screen, _P.NOMBRE_ESPACIO[esp], (c.centerx, c.bottom - 16), 16, 'negrita', ancla='center')
                if contrato:
                    s = LOGOS.logo(contrato['marca'], 170, 70, 'color')
                    screen.blit(s, s.get_rect(center=(c.centerx, c.y + 44)))
                else:
                    M.texto(screen, "Libre", (c.centerx, c.y + 44), 30, 'titulo', M.GRIS, 'center')
        except Exception as e_pat:
            logger.error(f"No se pudieron mostrar los patrocinadores: {e_pat}")

        if abierto:     # overlay con las 3 opciones del espaldarazo
            M.ventana(screen, R_OVERLAY, "Pedir espaldarazo financiero")
            for op, r in zip(D.opciones_espaldarazo(estado), _rects_espaldarazo()):
                disp = op['disponible']
                navegacion.registrar(r, principal=op['nivel'] == 0)
                t = (f"{op['nivel'] + 1}) +{int(op['pct'] * 100)}% (${op['monto'] / 1_000_000:.1f}M) → meta "
                     f"{op['puestos']} puesto{'s' if op['puestos'] > 1 else ''} más alta"
                     + ("" if disp else " (no disponible)"))
                M.boton(screen, r, t, disp and r.collidepoint(mouse_pos), activo=disp, px=24, registrar=False)
            M.texto(screen, "También sube el tope de masa salarial, en el mismo porcentaje.",     # v0.4.26.0
                    (R_OVERLAY.x + 20, R_OVERLAY.bottom - 56), 18, 'negrita', ancla='midleft')
            M.texto(screen, "La mitad se descuenta de las ganancias al cerrar la temporada. ESC cierra.",
                    (R_OVERLAY.x + 20, R_OVERLAY.bottom - 28), 17, 'texto', M.GRIS, 'midleft')
        return None
    except Exception as e:
        logger.error(f"Error en finanzas_screen: {e}", exc_info=True)
        return 'league_screen'
