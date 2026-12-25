# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO COMÚN DE NEGOCIACIONES
Las cinco pantallas (Negociar, Favoritos, Ofertas, Historial y Ojeador) comparten las pestañas de arriba y la
franja de presupuesto, plantilla y mercado. Aquí viven también la figura del jugador y la comparación con tu
titular, para que todas las digan igual.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football.ui import manga as M, navegacion

logger = logging.getLogger(__name__)

PESTANAS = [('buscador_screen', "Negociar"), ('favoritos_screen', "Favoritos"), ('ofertas_screen', "Ofertas"),
            ('historial_pases_screen', "Historial"), ('ojeador_screen', "Ojeador")]
R_BARRA = pygame.Rect(M.R_CABECERA)
R_ESTADO = pygame.Rect(24, 58, 1232, 38)
Y_CONTENIDO = 104
VIGENCIA_MS = 500


def rects_pestanas() -> dict:
    return {c: pygame.Rect(R_BARRA.x + 8 + i * 196, R_BARRA.y + 4, 190, 36) for i, (c, _t) in enumerate(PESTANAS)}


# ════════════════════════════════════════════════════════════ cambiar de pantalla
def _limpiar(estado: dict) -> None:
    """Lo que no debe quedar abierto al pasar a otra pestaña."""
    for clave in ('ficha_mercado', 'filtros_abierto', 'texto_activo', 'contra_abierta', 'contra_monto',
                  '_ojeador_recs'):
        estado.pop(clave, None)
    for clave in ('busq', 'fav', 'hist'):
        if isinstance(estado.get(clave), dict):
            estado[clave]['texto_activo'] = False
    if isinstance(estado.get('busq'), dict):
        estado['busq'].pop('borrador', None)
        estado['busq'].pop('puestos_abierto', None)


def atender(estado: dict, actual: str, eventos: list) -> tuple:
    """Tab / Mayús+Tab y el clic en una pestaña (LB / RB llegan como ese clic). Devuelve (destino, lo demás)."""
    claves = [c for c, _t in PESTANAS]
    destino, resto = None, []
    for ev in eventos:
        nuevo = None
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_TAB:
            paso = -1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1
            nuevo = claves[(claves.index(actual) + paso) % len(claves)]
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            nuevo = next((c for c, r in rects_pestanas().items() if r.collidepoint(ev.pos)), None)
        if nuevo is None:
            resto.append(ev)
        elif nuevo != actual:
            destino = nuevo
    if destino:
        _limpiar(estado)
    return destino, resto


# ════════════════════════════════════════════════════════════ cabecera
def mercado(estado: dict) -> tuple:
    """(abierto, texto) del mercado; se recalcula como mucho dos veces por segundo."""
    ahora, liga = pygame.time.get_ticks(), estado.get('liga')
    clave = (id(liga), getattr(liga, 'jornada_actual', 0), estado.get('temporada'))
    cache = estado.get('_merc_estado')
    if cache and cache[0] == clave and ahora - cache[1] < VIGENCIA_MS:
        return cache[2]
    try:
        from alpha_football import temporada as T
        dias = T.dias_para_cierre(estado)
        if dias is None:
            falta = (T.proxima_apertura(estado) - T.fecha(estado)).days
            r = (False, (f"Cerrado, abre en {falta} día{'s' if falta != 1 else ''}" if falta > 0 else "Cerrado")
                 + " (negociar sí puedes)")
        elif dias <= 0:
            r = (True, "Abierto, ¡cierra hoy!")
        else:
            r = (True, f"Abierto, queda{'n' if dias != 1 else ''} {dias} día{'s' if dias != 1 else ''}")
    except Exception as e:
        logger.error(f"No se pudo leer el estado del mercado: {e}")
        r = (False, "Sin datos")
    estado['_merc_estado'] = (clave, ahora, r)
    return r


def franja_estado(screen, estado: dict) -> None:
    """Presupuesto, plazas y mercado: siempre en el mismo sitio."""
    from alpha_football.market import PLANTILLA_MAXIMA
    mi = estado.get('mi_equipo')
    r = R_ESTADO
    pygame.draw.rect(screen, M.TONO, r)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE_FINO)
    M.insignia(screen, mi, (r.x + 24, r.centery), 30)

    def dato(x, rotulo, valor, ancho):
        d = M.texto(screen, rotulo, (x, r.centery), 16, 'texto', M.GRIS, 'midleft')
        M.texto(screen, valor, (d.right + 8, r.centery), 22, 'negrita', M.TINTA, 'midleft', ancho)

    saldo = int(getattr(mi, 'balance', 0) or 0)
    dato(r.x + 48, "Presupuesto", M_dinero(saldo), 220)
    dato(r.x + 380, "Plantilla", f"{len(getattr(mi, 'jugadores', []) or [])} de {PLANTILLA_MAXIMA}", 160)
    abierto, texto = mercado(estado)
    dato(r.x + 620, "Mercado", texto, r.right - r.x - 620 - 90)
    pygame.draw.circle(screen, M.TINTA, (r.x + 604, r.centery), 7, 0 if abierto else 2)


def cabecera(screen, estado: dict, actual: str, mouse_pos, r_volver=M.R_VOLVER) -> None:
    """Las pestañas, VOLVER y la franja de estado."""
    pygame.draw.rect(screen, M.TINTA, R_BARRA)
    pendientes = len(estado.get('ofertas_recibidas') or [])
    for clave, t in PESTANAS:
        r = rects_pestanas()[clave]
        aqui = clave == actual
        navegacion.registrar(r, t, pestana='mercado', activa=aqui)
        if aqui:
            M.tira(screen, r, M.PAPEL, 14)
        elif r.collidepoint(mouse_pos):
            M.tira(screen, r, M.GRIS, 14)
        d = M.texto(screen, t, r.center, 28, 'titulo', M.TINTA if aqui else M.PAPEL, 'center', r.width - 50)
        if clave == 'ofertas_screen' and pendientes:
            M.punto(screen, (d.right + 18, r.centery), pendientes)
    M.boton(screen, r_volver, "VOLVER", pygame.Rect(r_volver).collidepoint(mouse_pos))
    franja_estado(screen, estado)


def M_dinero(v) -> str:
    """$212.8M / $850K."""
    v = int(v or 0)
    signo, v = "-" if v < 0 else "", abs(v)
    if v >= 1_000_000:
        return f"{signo}${v / 1_000_000:.1f}M"
    return f"{signo}${v / 1000:.0f}K" if v else "$0"


# ════════════════════════════════════════════════════════════ el jugador
def figura(screen, rect, estado: dict, j, club) -> None:
    """El busto de tinta del jugador con la camiseta de su club."""
    from alpha_football.ui import ficha_jugador as FJ
    FJ._retrato(screen, pygame.Rect(rect), j, club if hasattr(club, 'jugadores') else None, club)


def once(estado: dict) -> list:
    """Tu once titular (el que tienes puesto; si no hay, el mejor 4-3-3)."""
    mi = estado.get('mi_equipo')
    if mi is None:
        return []
    jugadores = list(getattr(mi, 'jugadores', []) or [])
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    idx = [i for i in (getattr(alin, 'titulares', None) or []) if 0 <= i < len(jugadores)]
    if not idx:
        try:
            from alpha_football.formaciones import mejor_once
            idx = mejor_once(jugadores, "4-3-3")
        except Exception as e:
            logger.error(f"No se pudo armar el once para comparar: {e}")
    return [jugadores[i] for i in idx]


def _puesto(j) -> str:
    try:
        from alpha_football.posiciones import puesto_de
        return puesto_de(j)
    except Exception:
        return j.posicion


def titular_de(estado: dict, j, titulares: Optional[list] = None):
    """El titular contra el que se mide a `j`: el más flojo de su puesto exacto y, si no hay, de su línea."""
    titulares = once(estado) if titulares is None else titulares
    linea = [t for t in titulares if t.posicion == j.posicion and t is not j]
    exactos = [t for t in linea if _puesto(t) == _puesto(j)]
    return min(exactos or linea, key=lambda t: t.overall, default=None)


def comparacion(estado: dict, j) -> tuple:
    """('+4 sobre Peluca (82)', 4). Se calcula una vez por jugador y once."""
    mi = estado.get('mi_equipo')
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    firma = (id(mi), len(getattr(mi, 'jugadores', []) or []), tuple(getattr(alin, 'titulares', None) or ()))
    cache = estado.get('_merc_comp')
    if not cache or cache[0] != firma:
        cache = estado['_merc_comp'] = (firma, once(estado), {})
    r = cache[2].get((id(j), j.overall))
    if r is None:
        t = titular_de(estado, j, cache[1])
        if t is None:
            r = ("Nadie ocupa su puesto", 0)
        else:
            d = j.overall - t.overall
            nombre = t.apellido or t.nombre
            r = (f"{d:+d} sobre {nombre} ({t.overall})" if d else f"Igual que {nombre} ({t.overall})", d)
        cache[2][(id(j), j.overall)] = r
    return r
