# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Bandeja de Ofertas Recibidas (Pygame).

Sección propia para gestionar TODAS las ofertas pendientes por jugadores del usuario
(IA local + clubes del exterior). Cada oferta es un dict {jugador, comprador, monto, exterior?}.
Aceptar traspasa al jugador y cobra; rechazar la descarta.
A la izquierda, las llamadas en espera; a la derecha manda la elegida: quién llama (su escudo), por quién (la cara), cuánto pone frente a lo
que vale y quién taparía el hueco. Sin ofertas, el teléfono mudo y tus joyas sin pretendiente. CONTRAOFERTAR: contraofertas.py.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football.posiciones import puesto_de
from alpha_football.ui import escenas_menu as E, figuras_tinta as F, laminas as L, manga as M, mercado_comun as MC, mundo, navegacion, rueda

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
R_LISTA = pygame.Rect(24, 116, 364, 580)
R_LLAMADA = pygame.Rect(408, 116, 848, 580)      # la oferta elegida
R_CLUB = pygame.Rect(408, 116, 296, 250)         # quién llama
R_FICHA = pygame.Rect(690, 116, 566, 250)        # por quién: un clic abre su ficha
R_TRATO = pygame.Rect(408, 366, 848, 220)        # cuánto y qué pierdes
R_MSG = pygame.Rect(424, 592, 816, 42)
R_ACEPTAR = pygame.Rect(424, 642, 256, 44)
R_RECHAZAR = pygame.Rect(692, 642, 256, 44)
R_CONTRA = pygame.Rect(960, 642, 280, 44)
R_PANEL = pygame.Rect(680, 336, 560, 250)
R_MONTO = pygame.Rect(704, 380, 360, 48)
R_MAS5 = pygame.Rect(704, 444, 120, 44)
R_MAS10 = pygame.Rect(838, 444, 120, 44)
R_MAS25 = pygame.Rect(972, 444, 120, 44)
R_ENVIAR = pygame.Rect(976, 520, 240, 48)
R_VACIO = pygame.Rect(24, 116, 748, 580)         # sin ofertas: el teléfono mudo
R_VENDER = pygame.Rect(48, 632, 300, 46)
R_COTIZADOS = pygame.Rect(792, 150, 464, 546)
N_JOYAS = 6
_COLOR_RESULTADO = {'aceptada': 'verde', 'analizando': 'azul', 'rechazada': 'rojo', 'invalida': 'rojo'}


def rect_oferta(i: int) -> pygame.Rect:
    """Tarjeta visible i de la lista (0 = primera)."""
    return pygame.Rect(24, 116 + i * 116, 350, 108)


def rect_joya(i: int) -> pygame.Rect:
    """Tus más cotizados cuando nadie llama."""
    return pygame.Rect(R_COTIZADOS.x + 10, R_COTIZADOS.y + 10 + i * 89, R_COTIZADOS.width - 20, 82)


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
    estado.pop('contra_campo', None)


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
    if of.get('jugador') is not None:
        from alpha_football import tratos
        tratos.anotar(estado, of['jugador'], 'cesion' if of.get('prestamo') else 'venta', comp, 'caido', "Le dijiste que no.",
                      {'monto': int(of.get('monto', 0) or 0), **{k: v for k, v in (of.get('prestamo') or {}).items() if k == 'meses'}})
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


def _relevo(estado: dict, jug) -> tuple:
    """(si es titular, quién entraría en su sitio o None)."""
    titulares = MC.once(estado)
    if not any(t is jug for t in titulares):
        return False, None
    banca = [x for x in getattr(estado.get('mi_equipo'), 'jugadores', []) or []
             if x.posicion == jug.posicion and not any(x is t for t in titulares)
             and not getattr(x, 'lesion_dias', 0)]
    return True, max(banca, key=lambda x: x.overall, default=None)


def hueco_en_once(estado: dict, jug) -> str:
    """Qué le pasa a tu once si se va: quién entra en su sitio y cuánta media pierdes."""
    titular, entra = _relevo(estado, jug)
    if not titular:
        return "Es suplente: el once ni se entera."
    if entra is None:
        return "Titular sin relevo: suerte con eso."
    return f"Titular: entra {entra.apellido or entra.nombre} ({entra.overall}, {entra.overall - jug.overall:+d})"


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
    """(valor, hueco, vence, quién entra), una vez por oferta mientras no cambie la plantilla."""
    jug = of['jugador']
    if estado is None:
        return _valor_de(jug), "", "", None
    mi = estado.get('mi_equipo')
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    clave = (id(jug), len(mi.jugadores), tuple(getattr(alin, 'titulares', None) or ()),
             getattr(estado.get('liga'), 'jornada_actual', 0), MC.mercado(estado)[1])
    cache = estado.setdefault('_ofertas_datos', {})
    r = cache.get(clave)
    if r is None:
        if len(cache) > 60:
            cache.clear()
        r = cache[clave] = (_valor_de(jug), hueco_en_once(estado, jug), texto_vence(estado), _relevo(estado, jug)[1])
    return r


def _tu_club(estado: Optional[dict]):
    return (estado or {}).get('mi_equipo')


def _frente_al_valor(monto: int, valor: int, corto: bool = False) -> str:
    pct = round(monto / max(1, valor) * 100)
    if corto and pct >= 300:
        return f"{round(pct / 100)} × su valor"
    return f"{pct}% de su valor" if pct < 300 else f"{round(pct / 100)} veces lo que vale"


def _monto_corto(of: dict) -> str:
    pr = of.get('prestamo')
    return f"{pr['meses']} meses" if pr else MC.M_dinero(of.get('monto', 0))


def _dibujar_tarjeta(screen, r: pygame.Rect, of: dict, seleccionada: bool, mouse_pos, i: int = 0,
                     estado: Optional[dict] = None) -> None:
    """Una llamada en espera: la cara de tu jugador, el escudo de quien llama y lo que pone."""
    jug, comp = of.get('jugador'), of.get('comprador')
    if not jug or not comp:
        return
    MC.fila_de_lista(screen, r, seleccionada, r.collidepoint(mouse_pos), MC.entrada(estado, 'llamada', id(of), 140) if seleccionada and estado else 1)
    MC.cara(screen, (r.x, r.y, 86, r.height), estado or {}, jug, _tu_club(estado), 1.3)
    M.insignia(screen, comp, (r.x + 118, r.y + 34), 48)
    x, w = r.x + 150, r.right - r.x - 160
    MC.nombre(screen, jug.apellido or jug.nombre, (x, r.y + 22), 26, 'titulo', ancla='midleft', ancho=w, minimo=17)
    M.texto(screen, comp.nombre, (x, r.y + 46), 16, 'negrita', ancla='midleft', ancho=w, minimo=MC.minimo() - 1)
    pr = of.get('prestamo')
    pie = f"a préstamo, paga {pr['pct_ellos']}%" if pr else ""
    d = M.texto(screen, _monto_corto(of), (r.x + 98, r.y + 78), 38 if not pr else 28, 'titulo', ancla='midleft', ancho=130)
    if _en_analisis(of):
        pie = "Se lo está pensando"
    elif not pr:
        pie = _frente_al_valor(int(of.get('monto', 0) or 0), _datos_tarjeta(estado, of)[0], True)
    M.texto(screen, pie, (d.right + 10, r.y + 72), 16, 'negrita', ancla='midleft', ancho=r.right - d.right - 14, minimo=MC.minimo())
    if of.get('rebaja_caja_pct'):
        M.texto(screen, f"−{of['rebaja_caja_pct']}% caja", (d.right + 10, r.y + 92), 14, 'negrita', M.ROJO, 'midleft', r.right - d.right - 18, 14)
    elif getattr(jug, 'transferible', False):     # la oferta es por un jugador que pusiste en venta
        M.texto(screen, "TRANSFERIBLE", (d.right + 10, r.y + 92), 14, 'negrita', M.ROJO, 'midleft', r.right - d.right - 18, 14)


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
    mundo.carpeta(screen, MC.SECCION, R_PANEL, "Tu contraoferta")
    pr, pide = of.get('prestamo'), int(estado.get('contra_monto', 0) or 0)
    M.texto(screen, f"Pagan el {pr['pct_ellos']}% de su sueldo. ¿Cuánto pides?" if pr else f"Ofrecen {_dinero(of.get('monto', 0))}. ¿Cuánto pides?",
            (R_MONTO.x, R_PANEL.y + 24), 19, 'negrita', ancla='midleft', ancho=R_PANEL.width - 48)
    campo = estado.get('contra_campo')
    if campo and not pr:
        campo.dibujar(screen, R_MONTO, pide, px=38)
    else:
        pygame.draw.rect(screen, M.TINTA, R_MONTO)
        M.texto(screen, f"{pide}%" if pr else _dinero(pide), (R_MONTO.centerx, R_MONTO.centery + 1), 38, 'titulo', M.PAPEL, 'center', R_MONTO.width - 16)
    M.texto(screen, "← → ajusta" if pr else "o escríbela", (R_MONTO.right + 14, R_MONTO.centery), 18, 'negrita', ancla='midleft',
            ancho=R_PANEL.right - R_MONTO.right - 24)
    botones = (("+10", "+20", "+30") if pr else ("+5%", "+10%", "+25%"))
    for r, t in zip((R_MAS5, R_MAS10, R_MAS25), botones):
        M.boton(screen, r, t, r.collidepoint(mouse_pos))
    if not pr:
        if of.get('rebaja_caja_pct') and of.get('techo_caja'):
            aviso_c = f"Sabemos cómo está tu caja: techo {_dinero(of['techo_caja'])}."
            col_c = M.ROJO
        else:
            aviso_c = f"{_frente_al_valor(pide, _valor_de(of['jugador']))}. Si te pasas, cuelgan."
            col_c = M.TINTA
        M.texto(screen, aviso_c, (R_MONTO.x, R_ENVIAR.y + 12), 17,
                'negrita', col_c, ancla='midleft', ancho=R_ENVIAR.x - R_MONTO.x - 12, minimo=14)
    M.texto(screen, "Esc cierra", (R_MONTO.x, R_ENVIAR.y + 36), 17, ancla='midleft')
    M.boton(screen, R_ENVIAR, "ENVIAR (Enter)", R_ENVIAR.collidepoint(mouse_pos), principal=True)


def _cotizados(estado: dict) -> list:
    """Tus jugadores más caros sin oferta encima: [(jugador, valor)]."""
    mi, pedidos = estado.get('mi_equipo'), {id(o.get('jugador')) for o in estado.get('ofertas_recibidas') or []}
    clave = (id(mi), len(getattr(mi, 'jugadores', []) or []), getattr(estado.get('liga'), 'jornada_actual', 0), tuple(sorted(pedidos)))
    cache = estado.get('_ofertas_cotizados')
    if not cache or cache[0] != clave:
        filas = sorted(((j, _valor_de(j)) for j in getattr(mi, 'jugadores', []) or [] if id(j) not in pedidos), key=lambda x: -x[1])[:N_JOYAS]
        cache = estado['_ofertas_cotizados'] = (clave, filas)
    return cache[1]


# ════════════════════════════════════════════════════════════ dibujo
ROJO_TELEFONO = (179, 0, 36)


def _mudo(dt):
    """Tú, de noche, mirando un teléfono que no suena (ya le salió telaraña)."""
    def pintar(c):
        E._fondo(c, 'oficina', (6, 18, 40), (112, 158, 214), 1.1, .7, .3)
        L._aura(c, 290, 250, 330, 90)
        F.busto(c, 290, 236, 1.3, dt)
        c.mancha([(-10, 470), (970, 470), (970, 620), (-10, 620)], (24, 44, 78), 0)
        c.mancha([(-10, 462), (970, 462), (970, 482), (-10, 482)], (70, 108, 160), 5)
        with c.en(690, 432, 0, 1.75):
            c.mancha([(-84, 24), (84, 24), (60, -40), (-60, -40)], ROJO_TELEFONO, 7)
            c.elipse(0, -8, 28, 22, M.PAPEL, 5)
            c.elipse(0, -8, 11, 9, M.TINTA)
            c.tubo([(-84, -50), (-58, -66), (58, -66), (84, -50)], [19, 12, 12, 19], ROJO_TELEFONO, 7)
        for a, b in (((838, 340), (930, 470)), ((800, 330), (948, 400)), ((838, 340), (960, 330)), ((862, 372), (892, 336)), ((884, 402), (926, 332)),
                     ((906, 434), (956, 332))):
            c.linea(a, b, 3, (206, 222, 244))
        return 500, 300
    return pintar


def _telefono(tam: int):
    """El teléfono rojo con el auricular en el aire."""
    def crear():
        c = F.Lienzo((tam * 2, tam * 2), (tam / 120, 0, 0, tam / 120, 0, 0))
        with c.en(120, 176, 0, 1.0):
            c.mancha([(-84, 24), (84, 24), (60, -44), (-60, -44)], ROJO_TELEFONO, 8)
            c.elipse(0, -8, 27, 22, M.PAPEL, 6)
            c.elipse(0, -8, 10, 8, M.TINTA)
        with c.en(120, 104, -12):
            c.tubo([(-84, 22), (-56, 0), (56, 0), (84, 22)], [21, 13, 13, 21], ROJO_TELEFONO, 8)
        return pygame.transform.smoothscale(c.s, (tam, tam))
    return M.capa(('telefono_rojo', tam), crear)


def _suena(screen, estado: dict, of: dict, centro: tuple) -> None:
    """El teléfono, con sus rayas; al llegar a una llamada tiembla un momento y se calla."""
    k = MC.entrada(estado, 'suena', id(of), 900)
    s = _telefono(88)
    if k < 1:
        s = pygame.transform.rotate(s, 9 * (1 - k) * (1 if pygame.time.get_ticks() // 55 % 2 else -1))
    x, y = centro
    screen.blit(s, s.get_rect(center=centro))
    for lado in (-1, 1):
        for i, (dx, dy) in enumerate(((38, -46), (50, -28), (52, -6))):
            pygame.draw.line(screen, M.PAPEL, (x + lado * dx, y + dy), (x + lado * (dx + 13), y + dy - 9 + i * 5), 4)


def _barra_valor(screen, r: pygame.Rect, pct: int, valor: int) -> None:
    """Lo que ponen frente a lo que vale: la raya del medio es el precio justo."""
    pygame.draw.rect(screen, M.TONO, r)
    lleno = pygame.Rect(r.x, r.y, min(r.width, pct * r.width // 200), r.height)
    pygame.draw.rect(screen, M.ROJO if pct < 100 else MC.CELESTE, lleno)
    if pct < 100 and M.LECTURA['daltonicos']:
        M.rayas(screen, lleno)
    pygame.draw.rect(screen, M.TINTA, (r.centerx - 2, r.y - 6, 4, r.height + 12))
    M.texto(screen, f"vale {MC.M_dinero(valor)}", (r.centerx, r.bottom + 17), 18, 'negrita', ancla='center')
    M.texto(screen, "regalado", (r.x, r.bottom + 17), 17, 'texto', M.GRIS, 'midleft')
    M.texto(screen, "el doble", (r.right, r.bottom + 17), 17, 'texto', M.GRIS, 'midright')


def _dibujar_llamada(screen, estado: dict, of: dict, mouse_pos) -> None:
    """La oferta elegida, en grande."""
    jug, comp, mi, pr = of['jugador'], of['comprador'], estado.get('mi_equipo'), of.get('prestamo')
    monto = int(of.get('monto', 0) or 0)
    valor, hueco, vence, entra = _datos_tarjeta(estado, of)
    k = MC.entrada(estado, 'escena_oferta', id(of), 240)
    mundo.hoja(screen, MC.SECCION, R_LLAMADA)
    # por quién: la foto y, en tinta, lo que es
    foto = pygame.Rect(R_FICHA.x, R_FICHA.y, 280, R_FICHA.height)
    MC.cara(screen, foto, estado, jug, mi, 1.04, round((1 - k) * 40))
    navegacion.registrar(R_FICHA, "VER FICHA")
    y0, y1, der = R_FICHA.y, R_FICHA.bottom - 1, R_FICHA.right - 1
    M.poligono(screen, [(956, y0), (der, y0), (der, y1), (914, y1)], M.TINTA)
    M.poligono(screen, [(946, y0), (956, y0), (914, y1), (904, y1)], M.PAPEL)
    x, w = 974, der - 988
    M.etiqueta(screen, "FICHA (V)", (der - 11, y0 + 10), 15, M.ROJO if R_FICHA.collidepoint(mouse_pos) else MC.AZUL, 'topright')
    M.texto(screen, jug.nombre, (x, y0 + 24), 19, 'negrita', M.GRIS_CLARO, 'midleft', w - 92)
    MC.nombre(screen, jug.apellido or jug.nombre, (x, y0 + 58), 44, 'titulo', M.PAPEL, 'midleft', w, 22)
    M.texto(screen, f"{puesto_de(jug)}, {jug.edad} años", (x, y0 + 94), 20, 'negrita', MC.CELESTE, 'midleft', w)
    d = M.texto(screen, jug.overall, (x - 22, y0 + 172), 112, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, "de media", (d.right + 12, y0 + 190), 19, 'negrita', M.PAPEL, 'midleft')
    if getattr(jug, 'transferible', False):
        M.etiqueta(screen, "TRANSFERIBLE", (d.right + 12, y0 + 208), 15, M.ROJO)
    # quién llama
    color = MC.color_club(comp)
    pts = [(R_CLUB.x, y0), (R_CLUB.right + 14, y0), (R_CLUB.right - 28, y1), (R_CLUB.x, y1)]
    M.poligono(screen, pts, color)
    M.poligono(screen, [(R_CLUB.right + 4, y0), (R_CLUB.right + 14, y0), (R_CLUB.right - 28, y1), (R_CLUB.right - 38, y1)], M.PAPEL)
    M.insignia(screen, comp, (R_CLUB.x + 88, y0 + 100), round(136 * (.8 + .2 * k)))
    _suena(screen, estado, of, (R_CLUB.x + 202, y0 + 142))
    pie = pygame.Rect(R_CLUB.x, y1 - 49, 256, 50)
    M.poligono(screen, [pie.topleft, (R_CLUB.right - 28 + 8, pie.y), (R_CLUB.right - 28, y1), (pie.x, y1)], M.TINTA)
    M.texto(screen, comp.nombre, (pie.x + 14, pie.y + 17), 21, 'negrita', M.PAPEL, 'midleft', 238, 15)
    M.texto(screen, ("lo pide prestado" if pr else "lo quiere") + (", llama del exterior" if of.get('exterior') else ", llama de aquí nomás"), (pie.x + 14, pie.y + 37), 16,
            'negrita', MC.AZUL_CLARO, 'midleft', 238, 14)
    # cuánto
    x, w, y = R_TRATO.x + 16, R_TRATO.width - 32, R_TRATO.y
    if pr:
        d = M.texto(screen, f"{pr['meses']} meses", (x, y + 38), 62, 'titulo', ancla='midleft')
        M.texto(screen, f"Pagan el {pr['pct_ellos']}% de su sueldo", (d.right + 20, y + 28), 24, 'negrita', ancla='midleft', ancho=x + w - d.right - 20)
        M.texto(screen, f"Vale {MC.M_dinero(valor)}: se va un rato y vuelve.", (d.right + 20, y + 54), 18, 'texto', ancla='midleft', ancho=x + w - d.right - 20)
        barra = pygame.Rect(x, y + 80, w, 20)
        pygame.draw.rect(screen, M.TONO, barra)
        pygame.draw.rect(screen, MC.CELESTE, (barra.x, barra.y, barra.width * int(pr['pct_ellos']) // 100, barra.height))
        M.texto(screen, "lo que pagan ellos", (barra.x, barra.bottom + 17), 17, 'texto', M.GRIS, 'midleft')
        M.texto(screen, "lo que sigues pagando tú", (barra.right, barra.bottom + 17), 17, 'texto', M.GRIS, 'midright')
    else:
        pct = round(monto / max(1, valor) * 100)
        d = M.texto(screen, _dinero(monto), (x, y + 38), 62, 'titulo', ancla='midleft', ancho=460)
        if of.get('rebaja_caja_pct') and of.get('monto_normal'):
            mot_caja = str(of.get('rebaja_caja_motivo') or "Caja en rojo")
            normal_t = _dinero(of['monto_normal'])
            M.texto(screen, f"−{of['rebaja_caja_pct']}% (normal {normal_t}) · {mot_caja}",
                    (d.right + 20, y + 28), 20, 'negrita', M.ROJO, 'midleft', x + w - d.right - 20, 14)
        else:
            frase = "Se burlan de ti" if pct < 70 else "Tiran a la baja" if pct < 95 else "Precio justo" if pct <= 110 else "Pagan de más" if pct < 150 else "Se volvieron locos"
            M.texto(screen, f"{frase}: {_frente_al_valor(monto, valor)}", (d.right + 20, y + 28), 24, 'negrita', M.ROJO if pct < 95 else M.TINTA, 'midleft', x + w - d.right - 20)
        try:
            from alpha_football.contraofertas import retencion_venta
            ret = retencion_venta(estado, jug)
            neto = f"A tu caja entran {MC.M_dinero(monto - int(monto * ret))}: el club se queda el {round(ret * 100)}%"
        except Exception as e:
            logger.error(f"No se pudo saber cuánto retiene el club: {e}")
            neto = ""
        M.texto(screen, neto, (d.right + 20, y + 54), 18, 'texto', ancla='midleft', ancho=x + w - d.right - 20)
        _barra_valor(screen, pygame.Rect(x, y + 80, w, 20), pct, valor)
    # qué pierdes y hasta cuándo
    y += 140
    cara = pygame.Rect(x, y, 72, 72)
    MC.cara(screen, cara, estado, jug, mi, 1.5)
    pygame.draw.line(screen, M.ROJO, cara.topleft, cara.bottomright, 5)
    titular = not hueco.startswith("Es suplente")
    xt = cara.right + 16
    if titular:
        M.signo(screen, '→', pygame.Rect(cara.right + 12, cara.centery - 14, 34, 28), M.TINTA)
        MC.cara(screen, cara.move(130, 0), estado, entra, mi, 1.5)
        xt = cara.x + 130 + 72 + 16
    M.texto(screen, "Si se va" if titular else "Si se va, nada", (xt, cara.y + 20), 28, 'titulo', ancla='midleft')
    M.texto(screen, hueco, (xt, cara.y + 50), 19, 'negrita', ancla='midleft', ancho=R_TRATO.right - 250 - xt, minimo=14)
    if vence:
        r = pygame.Rect(R_TRATO.right - 236, cara.y + 6, 220, 60)
        pygame.draw.rect(screen, mundo.NOTA, r)
        partes = vence.split(': ')
        M.texto(screen, partes[-1] if len(partes) > 1 else vence, (r.centerx, r.y + 20), 26, 'titulo', ancla='center', ancho=r.width - 16)
        M.texto(screen, "para responder" if len(partes) > 1 else "tú decides", (r.centerx, r.y + 44), 16, 'negrita', ancla='center', ancho=r.width - 16)


def _dibujar_vacio(screen, estado: dict, mouse_pos) -> None:
    r, dt = R_VACIO, L.dt_de(estado)
    mundo.hoja(screen, MC.SECCION, r, M.TINTA)
    E.poner(screen, (r.x, r.y, r.width, 420), ('telefono_mudo', dt.clave), _mudo(dt), mundo.color(MC.SECCION), MC.quieto(estado))
    M.texto(screen, "Nadie llama. Ofende.", (r.x + 24, r.y + 454), 52, 'titulo', M.PAPEL, 'midleft', r.width - 48)
    M.texto(screen, "Pon a alguno como transferible y que suene el teléfono.", (r.x + 24, r.y + 492), 20, 'negrita', MC.AZUL_CLARO, 'midleft', r.width - 48)
    M.boton(screen, R_VENDER, "PONER EN VENTA", R_VENDER.collidepoint(mouse_pos))
    c = mundo.carpeta(screen, MC.SECCION, R_COTIZADOS, "Tus joyas sin pretendiente")
    joyas = _cotizados(estado)
    tope = max((v for _j, v in joyas), default=1) or 1
    for i, (j, valor) in enumerate(joyas):
        _dibujar_joya(screen, rect_joya(i), estado, j, valor, tope, mouse_pos)
    if not joyas:
        M.texto(screen, "Sin plantilla no hay joyas.", c.center, 24, 'negrita', ancla='center')


def _dibujar_joya(screen, r: pygame.Rect, estado: dict, j, valor: int, tope: int, mouse_pos, fondo=M.PAPEL, letra=M.TINTA) -> None:
    navegacion.registrar(r, f"FICHA {j.apellido}")
    encima = r.collidepoint(mouse_pos)
    pygame.draw.rect(screen, MC.CELESTE if encima else fondo, r)
    letra = M.TINTA if encima else letra
    cara = pygame.Rect(r.x, r.y, 78, r.height)
    MC.cara(screen, cara, estado, j, estado.get('mi_equipo'), 1.35)
    x = cara.right + 12
    d = M.texto(screen, MC.M_dinero(valor), (r.right - 12, r.y + 24), 32, 'titulo', letra, 'midright')
    MC.nombre(screen, j.apellido or j.nombre, (x, r.y + 24), 26, 'titulo', letra, 'midleft', d.x - x - 10, 16)
    M.texto(screen, f"{puesto_de(j)}, {j.edad} años, media {j.overall}", (x, r.y + 47), 16, 'negrita', letra, 'midleft', r.right - x - 12, 14)
    pygame.draw.rect(screen, M.PISTA if letra == M.TINTA else MC.AZUL, (x, r.bottom - 17, r.right - 12 - x, 7))
    pygame.draw.rect(screen, letra, (x, r.bottom - 17, round((r.right - 12 - x) * valor / tope), 7))


def _ver_ficha(estado: dict, j) -> None:
    MC.abrir_ficha(estado, j, estado.get('mi_equipo'))


def _en_espera(estado: dict, ofertas: list) -> list:
    """Con pocas ofertas, tus más cotizados ocupan los huecos de la lista: [(sitio, (jugador, valor))]."""
    n = len(ofertas)
    return [] if n > 3 else [(i, x) for i, x in zip(range(n + 1, MAX_VISIBLES), _cotizados(estado))]


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        from alpha_football.ui.entrada_monto import CampoMonto
        mi_equipo = estado.get('mi_equipo')
        ofertas = estado.setdefault('ofertas_recibidas', [])
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        key_events = []
        eventos = list(pygame.event.get())
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return "menu"
            eventos = []
        elif not estado.get('contra_abierta'):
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
        campo = None
        if estado.get('contra_abierta') and of is not None and not of.get('prestamo'):
            campo = estado.setdefault('contra_campo', CampoMonto())
            if not campo.activo:
                campo.abrir(estado.get('contra_monto', 0))      # abre con la cifra elegida: el primer dígito la reemplaza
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
                    if campo:
                        campo.tecla(ev)
                        estado['contra_monto'] = campo.valor()
                continue
            if ev.key == pygame.K_ESCAPE:
                return "league_screen"
            if of is None:
                if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "league_screen"
                continue
            if ev.key == pygame.K_v:
                _ver_ficha(estado, of['jugador'])
            elif ev.key == pygame.K_DOWN:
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
                            campo.abrir(estado['contra_monto'], sel=False)
                if campo and R_MONTO.collidepoint(click_pos):
                    campo.pulsar(estado['contra_monto'])
                if R_ENVIAR.collidepoint(click_pos):
                    _enviar_contra(estado, of)
            elif of is None:
                if R_VENDER.collidepoint(click_pos):
                    estado['plantilla_tab'] = 'jugadores'
                    return 'plantilla_screen'
                for i, (j, _v) in enumerate(_cotizados(estado)):
                    if rect_joya(i).collidepoint(click_pos):
                        _ver_ficha(estado, j)
            elif not estado.get('contra_abierta') and R_FICHA.collidepoint(click_pos):
                _ver_ficha(estado, of['jugador'])
            elif of is not None and R_ACEPTAR.collidepoint(click_pos) and not _en_analisis(of):
                _aceptar_sel(estado, of)
            elif of is not None and R_RECHAZAR.collidepoint(click_pos) and not _en_analisis(of):
                _rechazar_sel(estado, of)
            elif of is not None and R_CONTRA.collidepoint(click_pos):
                if not of.get('contra'):
                    _abrir_contra(estado, of)
            else:
                for i in range(min(MAX_VISIBLES, len(ofertas) - inicio)):
                    if rect_oferta(i).collidepoint(click_pos):
                        if inicio + i == sel and not estado.get('contra_abierta'):       # otro clic en la elegida: la ficha
                            _ver_ficha(estado, of['jugador'])
                        elif inicio + i != sel:
                            sel = inicio + i
                            _cerrar_contra(estado)
                for i, (j, _v) in _en_espera(estado, ofertas):
                    if rect_oferta(i).collidepoint(click_pos) and not estado.get('contra_abierta'):
                        _ver_ficha(estado, j)
            ofertas = estado.get('ofertas_recibidas') or []
            sel = max(0, min(sel, len(ofertas) - 1))
            of = ofertas[sel] if ofertas else None
            inicio = rueda.seguir(estado, 'ofertas_ini', sel, MAX_VISIBLES, len(ofertas))
        estado['oferta_sel'] = sel

        # --- Dibujo ---
        MC.cabecera(screen, estado, 'ofertas_screen', mouse_pos, R_VOLVER)
        msg = estado.get('oferta_msg')

        def mensaje(r):
            ls, px = M.lineas_que_caben(str(msg[0]), r.width - 28, 19, 'negrita', 2, 14)
            pygame.draw.rect(screen, M.ROJO if msg[1] == 'rojo' else M.TINTA, r)
            for k, t in enumerate(ls):
                M.texto(screen, t, (r.x + 14, r.centery + round((k * 2 - len(ls) + 1) * 9)), px, 'negrita', M.PAPEL, 'midleft')

        if of is None:
            navegacion.registrar(R_VOLVER, "VOLVER", principal=True)   # sin ofertas, Enter se va
            _dibujar_vacio(screen, estado, mouse_pos)
            if msg:
                mensaje(pygame.Rect(R_VENDER.right + 16, R_VENDER.y, R_VACIO.right - R_VENDER.right - 40, R_VENDER.height))
            MC.dibujar_ficha(screen, estado, mouse_pos)
            return None

        for i, o in enumerate(ofertas[inicio:inicio + MAX_VISIBLES]):
            _dibujar_tarjeta(screen, rect_oferta(i), o, inicio + i == sel, mouse_pos, i, estado)
            navegacion.fila(rect_oferta(i), 'ofertas', inicio + i, sel, len(ofertas))
        espera = _en_espera(estado, ofertas)
        if espera:
            r = rect_oferta(espera[0][0] - 1)
            M.texto(screen, "También podrían llamar por", (r.x, r.bottom - 38), 28, 'titulo', M.PAPEL, 'midleft', r.width)
            M.texto(screen, "si se enteran de que los tienes", (r.x, r.bottom - 12), 17, 'negrita', MC.AZUL_CLARO, 'midleft', r.width)
            for i, (j, v) in espera:
                _dibujar_joya(screen, rect_oferta(i), estado, j, v, max(1, espera[0][1][1]), mouse_pos, (40, 72, 118), M.PAPEL)
        M.deslizador(screen, (R_LISTA.x - 12, rect_oferta(0).y, 6, rect_oferta(MAX_VISIBLES - 1).bottom - rect_oferta(0).y),
                     inicio, MAX_VISIBLES, len(ofertas), R_LISTA, lambda n: estado.__setitem__('ofertas_ini', n))
        _dibujar_llamada(screen, estado, of, mouse_pos)
        if msg:
            mensaje(R_MSG)
        if _en_analisis(of):
            # el club está pensando tu contraoferta: no se puede aceptar ni rechazar mientras tanto
            M.texto(screen, _texto_respuesta_club(of), (R_ACEPTAR.x, R_ACEPTAR.centery), 17, 'negrita',
                    ancla='midleft', ancho=R_CONTRA.x - R_ACEPTAR.x - 12, minimo=14)
        else:
            M.boton(screen, R_ACEPTAR, "ACEPTAR", R_ACEPTAR.collidepoint(mouse_pos),
                    principal=not estado.get('contra_abierta'))
            M.boton(screen, R_RECHAZAR, "RECHAZAR", R_RECHAZAR.collidepoint(mouse_pos))
        if of.get('contra'):
            M.boton(screen, R_CONTRA, "EN ANÁLISIS", activo=False)
        else:
            M.boton(screen, R_CONTRA, "CONTRAOFERTAR", R_CONTRA.collidepoint(mouse_pos))
        if estado.get('contra_abierta'):
            _dibujar_panel_contra(screen, estado, of, mouse_pos)
        else:
            MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en ofertas_screen: {e}", exc_info=True)
        return "league_screen"
