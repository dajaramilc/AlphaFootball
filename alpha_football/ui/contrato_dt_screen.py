# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Contrato del DT (Pygame)
v3.2.0: firma estilo FIFA al llegar a un club ('alta'), oferta de renovación ('renovacion')
y consulta del contrato vigente ('ver', tarjeta MI CONTRATO en OFICINA).
El contrato es un papel: lo que se firma, con el presidente y tú abajo y vuestras firmas. A la derecha, las tres versiones (la
elegida cambia el papel) o, si ya firmaste, lo que has ganado y los clubes por donde pasaste.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import carrera_dt as CD
from alpha_football import directiva as D
from alpha_football import estadios as ES
from alpha_football.ui import manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O, torneo

logger = logging.getLogger(__name__)

R_PAPEL = pygame.Rect(24, 72, 740, 616)
R_VERSIONES = pygame.Rect(796, 72, 460, 616)
R_PLATA = pygame.Rect(796, 72, 460, 218)
R_CLUBES = pygame.Rect(796, 314, 460, 374)
R_RECHAZAR = pygame.Rect(796, 640, 460, 48)
MAX_CLUBES = 5
R_VOLVER = pygame.Rect(M.R_VOLVER)


def _rects(n: int) -> list:
    return [pygame.Rect(796, 122 + i * 170, 460, 156) for i in range(n)]


def modo(estado: dict) -> str:
    """'alta' / 'renovacion' / 'ver' (sin modo explícito: renovación si hay una oferta vigente)."""
    m = estado.get('contrato_modo')
    if m in ('alta', 'renovacion', 'ver'):
        return m
    r = (estado.get('datos_carrera') or {}).get('renovacion_dt') or {}
    if r.get('estado') == 'ofrecida' and r.get('temporada') == int(estado.get('temporada', 1) or 1):
        return 'renovacion'
    return 'ver'


def _m(v) -> str:
    v = int(v or 0)
    return f"${v / 1_000_000:.2f}M" if abs(v) < 100_000_000 else f"${v / 1_000_000:.0f}M"


def _salir(estado: dict, m: str, firmo: bool = False) -> str:
    estado.pop('contrato_modo', None)
    estado.pop('contrato_sel', None)
    if estado.pop('renovacion_tardia', None):
        # renovación elegida en la pantalla de FIN DE CONTRATO
        if not firmo:
            return 'despido_screen'              # no firmó: vuelve a ver las ofertas
        estado.pop('despido_pendiente', None)
        (estado.get('datos_carrera') or {}).pop('despido_pendiente', None)
        return 'promo_releg_screen' if estado.get('promo_releg_data') else 'league_screen'
    if m == 'alta' and estado.get('promo_releg_data'):
        return 'promo_releg_screen'
    return 'league_screen'


def _rechazar(estado: dict) -> None:
    """Rechazar la renovación. En FIN DE CONTRATO además desaparece la tarjeta RENOVAR."""
    if estado.get('renovacion_tardia'):
        pend = estado.get('despido_pendiente') or {}
        pend['renovable'] = False
        guardado = (estado.get('datos_carrera') or {}).get('despido_pendiente')
        if isinstance(guardado, dict):
            guardado['renovable'] = False
        return
    CD.rechazar_renovacion(estado)


def _papel(screen, estado: dict, mi, sueldo: int, desde: int, hasta: int, firmado: bool, k: float = 1.0) -> None:
    """El contrato: membrete, lo que dice y las dos firmas. `k`: la tuya, a medio hacer."""
    from alpha_football.ui import laminas as L
    r = R_PAPEL
    O.torcida(screen, r.inflate(-14, -10), O.HUESO, -6)
    mundo.hoja(screen, O.SECCION, r, O.CREMA)
    O.chincheta(screen, r.centerx, r.y + 6, radio=9)
    x, ancho = r.x + 32, r.width - 64
    M.insignia(screen, mi, (x + 50, r.y + 76), 100)
    O.titular(screen, mi.nombre, (x + 124, r.y + 26, ancho - 124, 58), 50, 1, minimo=22)
    M.texto(screen, f"{mi.ciudad}. {ES.nombre(estado, mi)}", (x + 124, r.y + 102), 19, 'texto', O.CAFE, 'midleft', ancho - 124, MC.minimo())
    pygame.draw.rect(screen, M.TINTA, (x, r.y + 138, ancho, 4))
    anios = hasta - desde + 1
    nombre = str(estado.get('dt_nombre') or "El míster")
    O.renglones(screen, f"{nombre} dirigirá al equipo {f'de la temporada {desde} a la {hasta}' if anios > 1 else f'en la temporada {desde}'}"
                ", ganará a veces, perderá otras y no discutirá con el utilero.", x, r.y + 158, ancho, 22, 'texto', M.TINTA, 2)
    M.texto(screen, "Por cada temporada", (x, r.y + 240), 20, 'negrita', O.CAFE, 'midleft')
    M.texto(screen, _m(sueldo), (x, r.y + 306), 94, 'titulo', ancla='midleft', ancho=390)
    # las temporadas que cubre, una casilla por cada una; la de hoy, en negro
    hoy = int(estado.get('temporada', 1) or 1)
    n = min(anios, 6)
    lado = min(74, (r.right - 32 - (x + 420)) // max(1, n) - 8)
    M.texto(screen, "Temporadas" if n > 1 else "Temporada", (r.right - 32, r.y + 240), 20, 'negrita', O.CAFE, 'midright')
    for i in range(n):
        t = hasta - n + 1 + i
        q = pygame.Rect(r.right - 32 - (n - i) * (lado + 8) + 8, r.y + 262, lado, 74)
        pygame.draw.rect(screen, M.TINTA if t == hoy else O.CREMA, q)
        pygame.draw.rect(screen, M.TINTA, q, 3)
        M.texto(screen, t, (q.centerx, q.centery + 2), 44, 'titulo', M.PAPEL if t == hoy else M.TINTA, 'center', lado - 8)
        if t < hoy:                                              # ya cumplida
            pygame.draw.line(screen, M.ROJO, (q.x + 8, q.bottom - 10), (q.right - 9, q.y + 9), 5)
    for i, (p, quien, cargo) in enumerate(((L.presidente(estado), "El presidente", "Firmó sin leer"),
                                           (L.dt_de(estado), nombre, "Tu firma" if firmado else "Falta tu firma"))):
        q = pygame.Rect(x + i * (ancho // 2 + 8), r.y + 372, 130, 156)
        O.persona(screen, q, p, MC.color_club(mi) if i == 0 else O.ACENTO)
        pygame.draw.rect(screen, M.TINTA, q, 3)
        lx, fin = q.right + 14, q.x + ancho // 2 - 8
        if i == 0:
            O.firma(screen, lx + 6, q.y + 74, fin - lx - 20, mi.nombre)
        elif firmado:
            O.firma(screen, lx + 6, q.y + 74, fin - lx - 20, nombre, k)
        else:
            O.hueco(screen, (lx, q.y + 34, fin - lx, 62))
            M.texto(screen, "Aquí", ((lx + fin) // 2, q.y + 66), 24, 'titulo', M.ROJO, 'center')
        pygame.draw.line(screen, M.TINTA, (lx, q.y + 106), (fin, q.y + 106), 3)
        MC.nombre(screen, quien, (lx, q.y + 122), 19, 'negrita', M.TINTA, 'midleft', fin - lx)
        M.texto(screen, cargo, (lx, q.y + 144), 17, 'texto', O.CAFE if firmado or i == 0 else M.ROJO, 'midleft', fin - lx, MC.minimo())
    M.texto(screen, "Romperlo sale caro. Sobre todo si lo rompe el equipo.", (x, r.bottom - 34), 18, 'texto', O.CAFE, 'midleft', ancho, MC.minimo())


def _versiones(screen, ofertas: list, rects: list, sel: int, mouse_pos) -> None:
    mundo.cinta(screen, "Elige cuánto te quedas", R_VERSIONES.x, 72, M.TINTA, 26)
    mayor = max(of['sueldo'] * of['anios'] for of in ofertas) or 1
    for i, (of, r) in enumerate(zip(ofertas, rects)):
        n, activo = of['anios'], i == sel
        O.tira(screen, r, activo, r.collidepoint(mouse_pos), O.CREMA, 0)
        M.texto(screen, n, (r.x + 52, r.centery + 3), 116, 'titulo', ancla='center')
        x = r.x + 104
        M.texto(screen, "año" if n == 1 else "años", (x, r.y + 30), 28, 'titulo', ancla='midleft')
        M.texto(screen, "Más sueldo" if n == 1 else "Más calma" if n == 3 else "Ni tan tan", (r.right - 18, r.y + 30), 20, 'negrita', O.CAFE, 'midright', 200)
        ancho, total = r.right - x - 18, of['sueldo'] * n
        for a in range(n):                                       # un taco por año: así se ve cuánto suma el total
            w = ancho * of['sueldo'] / mayor
            pygame.draw.rect(screen, M.TINTA, (round(x + a * w), r.y + 54, round(w) - 4, 18))
        M.texto(screen, f"{_m(total)} en total", (x, r.y + 92), 20, 'negrita', ancla='midleft', ancho=ancho)
        M.boton(screen, pygame.Rect(x, r.bottom - 46, ancho, 36), "FIRMAR", r.collidepoint(mouse_pos), principal=activo, px=18)


def _ya_firmado(screen, estado: dict, mi) -> None:
    """A la derecha del contrato vigente: tu plata, cómo va la renovación y por dónde has pasado."""
    dc = estado.get('datos_carrera') or {}
    r = mundo.hoja(screen, O.SECCION, R_PLATA, M.TINTA)
    x, ancho = r.x + 24, r.width - 48
    M.texto(screen, "Tu alcancía", (x, r.y + 34), 28, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, _m(CD.patrimonio(estado)), (x, r.y + 100), 88, 'titulo', O.ACENTO, 'midleft', ancho)
    ren = (dc.get('renovacion_dt') or {}).get('estado')
    t = {'ofrecida': "Hay oferta de renovación esperando.", 'aceptada': "Renovación firmada. Hay míster para rato.",
         'rechazada': "Rechazaste renovar: te vas al final."}.get(str(ren), "De renovar, nadie ha dicho nada.")
    pygame.draw.line(screen, (90, 90, 90), (x, r.y + 156), (x + ancho, r.y + 156), 2)
    O.renglones(screen, t, x, r.y + 170, ancho, 20, 'negrita', M.PAPEL, 1)
    clubes = dc.get('clubes_dirigidos') or []
    q = R_CLUBES
    if not clubes:
        mundo.hoja(screen, O.SECCION, q, O.CREMA)
        M.insignia(screen, mi, (q.centerx, q.y + 126), 176)
        O.titular(screen, "Hombre de un solo club", (q.x + 24, q.y + 226, q.width - 48, 50), 42, 1)
        O.renglones(screen, "Acepta una oferta de banquillo y aquí se irán pegando los escudos.", q.x + 24, q.y + 286, q.width - 48, 20, 'texto')
        return
    d = mundo.cinta(screen, "Por donde pasaste", q.x, q.y, M.TINTA, 26)
    resto = len(clubes) - MAX_CLUBES
    if resto > 0:
        M.texto(screen, f"y {resto} más", (q.right, d.centery), 19, 'negrita', ancla='midright')
    for i, c in enumerate(clubes[-MAX_CLUBES:]):
        f = pygame.Rect(q.x, q.y + 48 + i * 65, q.width, 58)
        mundo.hoja(screen, O.SECCION, f, O.CREMA)
        M.insignia(screen, torneo.club(estado, str(c.get('de') or '')), (f.x + 36, f.centery), 44)
        M.insignia(screen, torneo.club(estado, str(c.get('a') or '')), (f.x + 100, f.centery), 44)
        pygame.draw.polygon(screen, M.ROJO, [(f.x + 62, f.centery - 8), (f.x + 62, f.centery + 8), (f.x + 74, f.centery)])
        MC.nombre(screen, str(c.get('a') or ''), (f.x + 136, f.y + 20), 20, 'negrita', M.TINTA, 'midleft', f.width - 150)
        M.texto(screen, f"T{c.get('temporada', '?')}, desde {c.get('de') or 'casa'}", (f.x + 136, f.y + 42), 16, 'texto', O.CAFE, 'midleft',
                f.width - 150, MC.minimo())


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return 'league_screen'
        m = modo(estado)
        ofertas = CD.ofertas_contrato(estado, mi, renovacion=(m == 'renovacion')) if m != 'ver' else []
        sel = max(0, min(int(estado.get('contrato_sel', 1) or 0), max(0, len(ofertas) - 1)))
        rects = _rects(len(ofertas))
        mouse_pos = pygame.mouse.get_pos()
        elegido = None
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_LEFT, pygame.K_UP):
                    sel = max(0, sel - 1)
                elif ev.key in (pygame.K_RIGHT, pygame.K_DOWN):
                    sel = min(max(0, len(ofertas) - 1), sel + 1)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and ofertas:
                    elegido = sel
                elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE) and m != 'alta':
                    return _salir(estado, m)
                elif ev.key == pygame.K_r and m == 'renovacion':   # v4.2.0: R = RECHAZAR
                    _rechazar(estado)
                    return _salir(estado, m)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                for i, r in enumerate(rects):
                    if r.collidepoint(ev.pos):
                        elegido = i
                if m == 'renovacion' and R_RECHAZAR.collidepoint(ev.pos):
                    _rechazar(estado)
                    return _salir(estado, m)
                if m != 'alta' and R_VOLVER.collidepoint(ev.pos):
                    return _salir(estado, m)
        estado['contrato_sel'] = sel
        if elegido is not None:
            CD.firmar(estado, mi, ofertas[elegido], renovacion=(m == 'renovacion'))
            return _salir(estado, m, firmo=True)

        mundo.fondo(screen, O.SECCION)
        titulo = {'alta': "Contrato de DT", 'renovacion': "Renovación", 'ver': "Mi contrato"}[m]
        mundo.cabecera(screen, O.SECCION, titulo, mouse_pos, f"Tu calificación: {D.calif_dt(estado)}", mi, r_volver=R_VOLVER if m != 'alta' else None)
        temporada = int(estado.get('temporada', 1) or 1)
        c = CD.contrato(estado) or {}
        if m == 'ver':
            desde = int(c.get('desde', temporada) or temporada)
            _papel(screen, estado, mi, int(c.get('sueldo', 0) or 0), desde, max(desde, int(c.get('hasta', temporada) or temporada)), bool(c),
                   MC.entrada(estado, 'firma', 'ver', 700))
            _ya_firmado(screen, estado, mi)
            return None
        encima = next((i for i, r in enumerate(rects) if r.collidepoint(mouse_pos)), sel)       # con el ratón encima, el papel la muestra
        of = ofertas[encima]
        if m == 'renovacion' and c:
            desde = int(c['hasta']) + 1
        else:
            desde = temporada
        _papel(screen, estado, mi, of['sueldo'], desde, desde + of['anios'] - 1, False)
        _versiones(screen, ofertas, rects, sel, mouse_pos)
        if m == 'renovacion':
            M.boton(screen, R_RECHAZAR, "RECHAZAR (ver otras ofertas)" if estado.get('renovacion_tardia')
                    else "RECHAZAR (me voy al final)", R_RECHAZAR.collidepoint(mouse_pos))
        else:
            M.texto(screen, "La firma no se deshace.", (R_RECHAZAR.x, R_RECHAZAR.centery), 20, 'negrita', ancla='midleft')
        return None
    except Exception as e:
        logger.error(f"Error en contrato_dt_screen: {e}", exc_info=True)
        return 'league_screen'
