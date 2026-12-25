# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Bandeja de Ofertas Recibidas (Pygame).

Sección propia para gestionar TODAS las ofertas pendientes por jugadores del usuario
(IA local + clubes del exterior). Cada oferta es un dict {jugador, comprador, monto, exterior?}.
Aceptar traspasa al jugador y cobra; rechazar la descarta.
v3.5.0: lista a la izquierda, ficha del jugador a la derecha y CONTRAOFERTAR (contraofertas.py).
"""
from __future__ import annotations

from alpha_football.ui import rueda
from alpha_football.ui import manga as M, mercado_comun as MC, navegacion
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
from alpha_football.posiciones import texto_puestos  # noqa: E402

logger = logging.getLogger(__name__)

# v0.8.x: import tolerante de `calcular_valor` para mostrar el valor real cuando el
# campo guardado del jugador sigue en 0 (p.ej. un jugador que nunca jugó).
try:
    from alpha_football.market import calcular_valor
except Exception:
    def calcular_valor(_jugador):
        """Fallback local si `market` no se puede importar."""
        try:
            return max(50_000, int(_jugador.overall) * 1000)
        except Exception:
            return 50_000


def _aceptar(estado: dict, of: dict) -> bool:
    """Acepta una oferta. v3.5.0: la lógica vive en contraofertas.vender."""
    if of.get('prestamo'):          # oferta de préstamo: se va cedido (prestamos.aceptar_oferta)
        from alpha_football import prestamos as PR
        if of.get('jugador') not in getattr(estado.get('mi_equipo'), 'jugadores', []):
            return False
        estado['oferta_msg'] = (PR.aceptar_oferta(estado, of), 'verde')   # con la jornada si espera la ventana
        return True
    from alpha_football.contraofertas import vender
    return vender(estado, of)


# --- v3.5.0: lista de ofertas + ficha del jugador + contraoferta ────────────────

MAX_VISIBLES = 5
R_VOLVER = pygame.Rect(M.R_VOLVER)
R_LISTA = pygame.Rect(24, 104, 756, 592)
R_FICHA = pygame.Rect(792, 104, 464, 440)
R_MSG = pygame.Rect(792, 552, 464, 84)
R_ACEPTAR = pygame.Rect(792, 644, 136, 50)       # anchos según el texto (CONTRAOFERTAR es el largo)
R_RECHAZAR = pygame.Rect(938, 644, 140, 50)
R_CONTRA = pygame.Rect(1088, 644, 168, 50)
R_PANEL = pygame.Rect(680, 300, 560, 264)
R_MONTO = pygame.Rect(704, 360, 360, 48)
R_MAS5 = pygame.Rect(704, 424, 120, 44)
R_MAS10 = pygame.Rect(838, 424, 120, 44)
R_MAS25 = pygame.Rect(972, 424, 120, 44)
R_ENVIAR = pygame.Rect(892, 494, 240, 48)
R_VACIO = pygame.Rect(24, 104, 756, 592)         # v3.9.0: aviso sin ofertas
R_COTIZADOS = pygame.Rect(792, 104, 464, 592)
_COLOR_RESULTADO = {'aceptada': 'verde', 'analizando': 'azul', 'rechazada': 'rojo', 'invalida': 'rojo'}


def rect_oferta(i: int) -> pygame.Rect:
    """Tarjeta visible i de la lista (0 = primera)."""
    return pygame.Rect(24, 104 + i * 119, 742, 114)


def _dinero(v) -> str:
    try:
        from alpha_football.negociacion import dinero_exacto
        return dinero_exacto(v)
    except Exception:
        return f"${int(v or 0):,}"


def _abrir_contra(estado: dict, of: dict) -> None:
    estado['contra_abierta'] = True
    if of.get('prestamo'):          # préstamo: se pide un % del sueldo más alto (arranca en +10 puntos)
        estado['contra_monto'] = min(100, int(of['prestamo']['pct_ellos']) + 10)
        return
    estado['contra_monto'] = int(int(of.get('monto', 0) or 0) * 1.10)    # arranca en +10%


def _cerrar_contra(estado: dict) -> None:
    estado['contra_abierta'] = False
    estado.pop('contra_monto', None)


def _aceptar_sel(estado: dict, of: dict) -> None:
    jug, comp = of.get('jugador'), of.get('comprador')
    if _aceptar(estado, of):
        if not of.get('prestamo'):          # el de préstamo ya dejó su mensaje en _aceptar
            estado['oferta_msg'] = (f"Vendiste a {jug.nombre_completo} a {comp.nombre} por {_dinero(of.get('monto', 0))}.", 'verde')
    else:
        estado['ofertas_recibidas'] = [o for o in (estado.get('ofertas_recibidas') or []) if o is not of]
        estado['oferta_msg'] = ("La oferta ya no es válida: el jugador no está en tu plantilla.", 'rojo')
    _cerrar_contra(estado)


def _rechazar_sel(estado: dict, of: dict) -> None:
    estado['ofertas_recibidas'] = [o for o in (estado.get('ofertas_recibidas') or []) if o is not of]
    comp = getattr(of.get('comprador'), 'nombre', 'el club')
    estado['oferta_msg'] = (f"Rechazaste la oferta de {comp}.", 'blanco')
    _cerrar_contra(estado)
    if of.get('prestamo'):          # rechazar un préstamo no es rechazar una venta: sin moral ni escalón
        return
    try:  # v4.4.0: rechazar por un jugador que pide salir enoja al jugador y a la directiva
        from alpha_football.salidas import oferta_rechazada
        oferta_rechazada(estado, of.get('jugador'))
    except Exception as e_sal:
        logger.error(f"No se pudo registrar el rechazo: {e_sal}")


def _enviar_contra(estado: dict, of: dict) -> None:
    if of.get('prestamo'):          # préstamo: el valor es el % del sueldo que pides que paguen
        from alpha_football import prestamos as PR
        resultado, msg = PR.contraofertar(estado, of, int(estado.get('contra_monto', 0) or 0))
    else:
        from alpha_football import contraofertas as CO
        resultado, msg = CO.contraofertar(estado, of, int(estado.get('contra_monto', 0) or 0))
    estado['oferta_msg'] = (msg, _COLOR_RESULTADO.get(resultado, 'blanco'))
    if resultado != 'invalida':
        _cerrar_contra(estado)


def _valor_de(jug) -> int:
    return int(getattr(jug, 'valor', 0) or calcular_valor(jug))


def hueco_en_once(estado: dict, jug) -> str:
    """Qué le pasa a tu once si se va: quién entra en su sitio y cuánta media pierdes."""
    titulares = MC.once(estado)
    if not any(t is jug for t in titulares):
        return "Es suplente: el once ni se entera."
    mi = estado.get('mi_equipo')
    banca = [x for x in getattr(mi, 'jugadores', []) or []
             if x.posicion == jug.posicion and not any(x is t for t in titulares)
             and not getattr(x, 'lesion_dias', 0)]
    if not banca:
        return "Titular sin relevo: suerte con eso."
    entra = max(banca, key=lambda x: x.overall)
    d = entra.overall - jug.overall
    return f"Titular: entra {entra.apellido or entra.nombre} ({entra.overall}, {d:+d})"


def texto_vence(estado: dict) -> str:
    """Las ofertas caen al cerrar el mercado (dia_final.cerrar); no tienen otro plazo."""
    try:
        from alpha_football import temporada as T
        dias = T.dias_para_cierre(estado)
        if dias is None:
            return "Sin fecha límite"
        if dias <= 0:
            return "Vence hoy con el mercado"
        return f"Vence con el mercado: {dias} día{'s' if dias != 1 else ''}"
    except Exception as e:
        logger.error(f"No se pudo saber cuándo vence la oferta: {e}")
        return "Sin fecha límite"


def _datos_tarjeta(estado: Optional[dict], of: dict) -> tuple:
    """(valor, hueco, vence), una vez por oferta mientras no cambie la plantilla."""
    jug = of['jugador']
    if estado is None:
        return _valor_de(jug), "", ""
    mi = estado.get('mi_equipo')
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    clave = (id(jug), len(mi.jugadores), tuple(getattr(alin, 'titulares', None) or ()),
             getattr(estado.get('liga'), 'jornada_actual', 0), MC.mercado(estado)[1])
    cache = estado.setdefault('_ofertas_datos', {})
    r = cache.get(clave)
    if r is None:
        if len(cache) > 60:
            cache.clear()
        r = cache[clave] = (_valor_de(jug), hueco_en_once(estado, jug), texto_vence(estado))
    return r


def _dibujar_tarjeta(screen, r: pygame.Rect, of: dict, seleccionada: bool, mouse_pos, i: int = 0,
                     estado: Optional[dict] = None) -> None:
    jug, comp, monto = of.get('jugador'), of.get('comprador'), of.get('monto', 0)
    if not jug or not comp:
        return
    color, sec = M.franja(screen, r, 0, seleccionada, r.collidepoint(mouse_pos))
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    foto = pygame.Rect(r.x + 14, r.y + 8, 88, r.height - 16)
    MC.figura(screen, foto, estado or {}, jug, (estado or {}).get('mi_equipo'))
    x = foto.right + 14
    pr = of.get('prestamo')
    valor, hueco, vence = _datos_tarjeta(estado, of)
    M.texto(screen, jug.nombre_completo, (x, r.y + 18), 23, 'negrita', color, 'midleft', 350)
    M.texto(screen, f"préstamo {pr['meses']} meses, paga {pr['pct_ellos']}%" if pr else _dinero(monto),
            (r.right - 14, r.y + 22), 20 if pr else 38, 'negrita' if pr else 'titulo', color, 'midright', 260)
    donde = "Exterior" if of.get('exterior') else "Local"
    M.insignia(screen, comp, (x + 12, r.y + 43), 24)
    M.texto(screen, f"{'Lo pide' if pr else 'Ofrece'} {comp.nombre}, {donde.lower()}", (x + 30, r.y + 43), 17, 'texto',
            sec, 'midleft', 340)
    M.texto(screen, f"{texto_puestos(jug)}, media {jug.overall}, {jug.edad} años", (r.right - 14, r.y + 50), 16, 'texto',
            sec, 'midright', 240)
    # frente a su valor: la marca es el 100 %
    pct = round(int(monto or 0) / max(1, valor) * 100)
    if pr:
        M.texto(screen, f"Vale {_dinero(valor)}: se va un rato y vuelve.", (x, r.y + 68), 16, 'texto', sec,
                'midleft', r.right - x - 14)
    else:
        barra = pygame.Rect(x, r.y + 61, 260, 14)
        pygame.draw.rect(screen, M.PISTA, barra)
        pygame.draw.rect(screen, M.ROJO if pct < 100 else M.GRIS, (barra.x, barra.y, min(260, pct * 260 // 200),
                                                                   barra.height))
        pygame.draw.rect(screen, color, barra, 1)
        pygame.draw.rect(screen, color, (barra.centerx - 1, barra.y - 3, 3, barra.height + 6))
        M.texto(screen, f"{pct}% de su valor ({MC.M_dinero(valor)})", (barra.right + 14, barra.centery), 17,
                'negrita', color, 'midleft', r.right - barra.right - 26)
    fin = r.right - 12
    if getattr(jug, 'transferible', False):     # v4.7.0: la oferta es por un jugador que pusiste en venta
        fin = M.etiqueta(screen, "TRANSFERIBLE", (fin, r.y + 96), 14, M.ROJO, 'midright').x - 8
    c = of.get('contra') or {}
    pie = hueco
    if c.get('estado') == 'analizando':
        pedido = f"{c.get('pedido', 0)}%" if pr else _dinero(c.get('pedido', 0))
        pie = f"Analizando: pediste {pedido}"
    d = M.texto(screen, vence, (fin, r.y + 96), 15, 'texto', sec, 'midright', 220) if vence else None
    M.texto(screen, pie, (x, r.y + 96), 17, 'negrita', color, 'midleft', (d.x if d else fin) - x - 12)


def _en_analisis(of: Optional[dict]) -> bool:
    return bool(of) and (of.get('contra') or {}).get('estado') == 'analizando'


def _texto_respuesta_club(of: dict) -> str:
    """v0.4.26.0: cuándo responde el club a la contraoferta (por hora el último día, por fecha o, sin reloj, por jornada)."""
    c = (of or {}).get('contra') or {}
    try:
        if c.get('hora_resp') is not None:
            return "El club responde en pocas horas."
        if c.get('fecha_resp'):
            from datetime import date
            from alpha_football import calendario as CAL
            return f"El club responde por correo el {CAL.texto_fecha(date.fromisoformat(str(c['fecha_resp'])), False)}."
    except Exception as e:
        logger.error(f"No se pudo leer cuándo responde el club: {e}")
    return "El club responde por correo la próxima jornada."


def _dibujar_panel_contra(screen, estado: dict, of: dict, mouse_pos) -> None:
    navegacion.modal()
    M.velo(screen, 120)
    M.vineta(screen, R_PANEL)
    pr = of.get('prestamo')
    titulo = (f"Contraoferta de préstamo (pagan {pr['pct_ellos']}%)" if pr
              else f"Contraoferta (ofrecen {_dinero(of.get('monto', 0))})")
    M.titulo_bloque(screen, R_PANEL, titulo)
    pygame.draw.rect(screen, M.TONO, R_MONTO)
    pygame.draw.rect(screen, M.TINTA, R_MONTO, 2)
    valor = f"{estado.get('contra_monto', 0)}%" if pr else _dinero(estado.get('contra_monto', 0))
    M.texto(screen, valor, R_MONTO.center, 32, 'titulo', ancla='center', ancho=R_MONTO.width - 16)
    M.texto(screen, "← → ajusta" if pr else "Escribe la cifra", (R_MONTO.right + 14, R_MONTO.centery), 17, 'texto',
            M.GRIS, 'midleft', R_PANEL.right - R_MONTO.right - 24)
    botones = (("+10", "+20", "+30") if pr else ("+5%", "+10%", "+25%"))
    for r, t in zip((R_MAS5, R_MAS10, R_MAS25), botones):
        draw_button(screen, r, t, r.collidepoint(mouse_pos))
    M.texto(screen, "Esc cierra", (R_PANEL.x + 24, R_ENVIAR.centery), 17, 'texto', M.GRIS, 'midleft')
    M.boton(screen, R_ENVIAR, "ENVIAR (Enter)", R_ENVIAR.collidepoint(mouse_pos), principal=True)


def _cotizados(estado: dict) -> list:
    mi = estado.get('mi_equipo')
    clave = (id(mi), len(getattr(mi, 'jugadores', []) or []), getattr(estado.get('liga'), 'jornada_actual', 0))
    cache = estado.get('_ofertas_cotizados')
    if not cache or cache[0] != clave:
        filas = sorted(((j, _valor_de(j)) for j in getattr(mi, 'jugadores', []) or []), key=lambda x: -x[1])[:7]
        cache = estado['_ofertas_cotizados'] = (clave, filas)
    return cache[1]


def _dibujar_vacio(screen, estado: dict) -> None:
    M.vineta(screen, R_VACIO)
    M.vacio(screen, R_VACIO, 'dormido', "Nadie quiere a tus jugadores. Todavía.",
            "Pon alguno como transferible en la plantilla y que suene el teléfono.")
    M.vineta(screen, R_COTIZADOS)
    y = M.titulo_bloque(screen, R_COTIZADOS, "Tus joyas sin pretendiente", "", 40)
    for i, (j, valor) in enumerate(_cotizados(estado)):
        r = pygame.Rect(R_COTIZADOS.x + 3, y + 3 + i * 76, R_COTIZADOS.width - 6, 76)
        M.franja(screen, r, i)
        MC.figura(screen, (r.x + 10, r.y + 6, 58, 64), estado, j, estado.get('mi_equipo'))
        M.texto(screen, j.nombre_completo, (r.x + 82, r.y + 26), 20, 'negrita', ancla='midleft', ancho=240)
        M.texto(screen, f"{texto_puestos(j)}, media {j.overall}, {j.edad} años", (r.x + 82, r.y + 52), 16, 'texto', M.GRIS,
                'midleft', 240)
        M.texto(screen, MC.M_dinero(valor), (r.right - 14, r.centery), 30, 'titulo', ancla='midright')


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        from alpha_football.ui.entrada_monto import editar_valor
        mi_equipo = estado.get('mi_equipo')
        ofertas = estado.setdefault('ofertas_recibidas', [])
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        key_events = []
        eventos = list(pygame.event.get())
        if not estado.get('contra_abierta'):
            destino, eventos = MC.atender(estado, 'ofertas_screen', eventos)
            if destino:
                return destino
        for event in eventos:
            if event.type == pygame.QUIT:
                return "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                key_events.append(event)

        sel = max(0, min(int(estado.get('oferta_sel', 0) or 0), len(ofertas) - 1))
        of = ofertas[sel] if ofertas else None
        if of is None:
            _cerrar_contra(estado)

        # --- Teclado ---
        for ev in key_events:
            if estado.get('contra_abierta') and of is not None:
                if ev.key == pygame.K_ESCAPE:
                    _cerrar_contra(estado)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    _enviar_contra(estado, of)
                elif of.get('prestamo'):     # préstamo: ← → restan/suman 10 puntos (no se teclea)
                    if ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                        paso = 10 if ev.key == pygame.K_RIGHT else -10
                        estado['contra_monto'] = max(10, min(100, int(estado.get('contra_monto', 0) or 0) + paso))
                else:
                    estado['contra_monto'] = editar_valor(estado.get('contra_monto', 0), ev)
                continue
            if ev.key == pygame.K_ESCAPE:
                return "league_screen"
            if of is None:
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "league_screen"
                continue
            if ev.key == pygame.K_DOWN:
                sel = min(len(ofertas) - 1, sel + 1)
            elif ev.key == pygame.K_UP:
                sel = max(0, sel - 1)
            elif ev.key == pygame.K_a and not _en_analisis(of):
                _aceptar_sel(estado, of)
            elif ev.key == pygame.K_r and not _en_analisis(of):
                _rechazar_sel(estado, of)
            elif ev.key == pygame.K_c and not of.get('contra'):
                _abrir_contra(estado, of)
            ofertas = estado.get('ofertas_recibidas') or []
            sel = max(0, min(sel, len(ofertas) - 1))
            of = ofertas[sel] if ofertas else None

        # --- Mouse ---
        inicio = rueda.seguir(estado, 'ofertas_ini', sel, MAX_VISIBLES, len(ofertas))
        if click_pos:
            if R_VOLVER.collidepoint(click_pos):
                return "league_screen"
            if of is not None and estado.get('contra_abierta') and R_PANEL.collidepoint(click_pos):
                base = int(of.get('monto', 0) or 0)
                for r, pct, puntos in ((R_MAS5, 0.05, 10), (R_MAS10, 0.10, 20), (R_MAS25, 0.25, 30)):
                    if r.collidepoint(click_pos):
                        if of.get('prestamo'):      # préstamo: +10/+20/+30 puntos de % (tope 100)
                            estado['contra_monto'] = min(100, int(estado.get('contra_monto', 0) or 0) + puntos)
                        else:
                            estado['contra_monto'] = int(estado.get('contra_monto', 0) or 0) + int(base * pct)
                if R_ENVIAR.collidepoint(click_pos):
                    _enviar_contra(estado, of)
            elif of is not None and R_ACEPTAR.collidepoint(click_pos) and not _en_analisis(of):
                _aceptar_sel(estado, of)
            elif of is not None and R_RECHAZAR.collidepoint(click_pos) and not _en_analisis(of):
                _rechazar_sel(estado, of)
            elif of is not None and R_CONTRA.collidepoint(click_pos):
                if not of.get('contra'):
                    _abrir_contra(estado, of)
            else:
                for i in range(min(MAX_VISIBLES, len(ofertas) - inicio)):
                    if rect_oferta(i).collidepoint(click_pos) and inicio + i != sel:
                        sel = inicio + i
                        _cerrar_contra(estado)
            ofertas = estado.get('ofertas_recibidas') or []
            sel = max(0, min(sel, len(ofertas) - 1))
            of = ofertas[sel] if ofertas else None
            inicio = rueda.seguir(estado, 'ofertas_ini', sel, MAX_VISIBLES, len(ofertas))
        estado['oferta_sel'] = sel

        # --- Dibujo ---
        draw_gradient_bg(screen)
        MC.cabecera(screen, estado, 'ofertas_screen', mouse_pos, R_VOLVER)
        msg = estado.get('oferta_msg')

        def mensaje(r):
            ls, px = M.lineas_que_caben(str(msg[0]), r.width - 28, 19, 'negrita', 3, 14)
            pygame.draw.rect(screen, M.ROJO if msg[1] == 'rojo' else M.TINTA, r)
            for k, t in enumerate(ls):
                M.texto(screen, t, (r.x + 14, r.centery + (k * 2 - len(ls) + 1) * 11), px, 'negrita', M.PAPEL,
                        'midleft')

        if of is None:
            navegacion.registrar(R_VOLVER, "VOLVER", principal=True)   # sin ofertas, Enter se va
            _dibujar_vacio(screen, estado)
            if msg:
                mensaje(pygame.Rect(R_VACIO.x + 20, R_VACIO.bottom - 80, R_VACIO.width - 40, 62))
            return None

        for i, o in enumerate(ofertas[inicio:inicio + MAX_VISIBLES]):
            _dibujar_tarjeta(screen, rect_oferta(i), o, inicio + i == sel, mouse_pos, i, estado)
            navegacion.fila(rect_oferta(i), 'ofertas', inicio + i, sel, len(ofertas))
        M.deslizador(screen, (R_LISTA.right - 8, rect_oferta(0).y, 6, rect_oferta(MAX_VISIBLES - 1).bottom - rect_oferta(0).y),
                     inicio, MAX_VISIBLES, len(ofertas), R_LISTA, lambda n: estado.__setitem__('ofertas_ini', n))

        try:
            from alpha_football.ui.ficha_jugador import dibujar_ficha
            dibujar_ficha(screen, R_FICHA, of['jugador'], f"Oferta de {getattr(of.get('comprador'), 'nombre', '?')}"[:34],
                          None, mi_equipo)     # con el club a mano no lo busca en todas las ligas cada cuadro
        except Exception as e_ficha:
            logger.error(f"No se pudo dibujar la ficha de la oferta: {e_ficha}")
        if msg:
            mensaje(R_MSG)
        if _en_analisis(of):
            # el club está pensando tu contraoferta: no se puede aceptar ni rechazar mientras tanto
            M.texto(screen, _texto_respuesta_club(of), (R_ACEPTAR.x, R_ACEPTAR.centery), 17, 'negrita',
                    ancla='midleft', ancho=R_CONTRA.x - R_ACEPTAR.x - 12, minimo=14)
        else:
            M.boton(screen, R_ACEPTAR, "ACEPTAR", R_ACEPTAR.collidepoint(mouse_pos),
                    principal=not estado.get('contra_abierta'))
            draw_button(screen, R_RECHAZAR, "RECHAZAR", R_RECHAZAR.collidepoint(mouse_pos))
        if of.get('contra'):
            draw_button(screen, R_CONTRA, "EN ANÁLISIS", False)
        else:
            draw_button(screen, R_CONTRA, "CONTRAOFERTAR", R_CONTRA.collidepoint(mouse_pos))
        if estado.get('contra_abierta'):
            _dibujar_panel_contra(screen, estado, of, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en ofertas_screen: {e}", exc_info=True)
        return "league_screen"
