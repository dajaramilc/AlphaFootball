# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ofertas de banquillo (Pygame)
v3.4.0: clubes que echaron a su DT y te quieren. ACEPTAR = cambio inmediato + contrato;
RECHAZAR = contratan a otro. Las ofertas duran 3 jornadas.
v4.7.0: también la oferta por tu calificación (ofertas_dt, antes en OBJETIVOS) y el motivo de cada una.
Un expediente grande para la oferta elegida (escudo, ciudad, sueldo contra el tuyo, qué te piden y con quién contarías) y a la
derecha lo que dejas y las demás ofertas sobre la mesa.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import carrera_dt as CD, crecimiento as CR, directiva as D, entrenadores as EN, estadios as ES
from alpha_football.ui import escenas_menu as E, laminas as L, manga as M, mercado_comun as MC, mundo, navegacion, oficina_comun as O

logger = logging.getLogger(__name__)

R_VOLVER = pygame.Rect(M.R_VOLVER)                      # expuestos (ayuda H)
R_VACIO = pygame.Rect(24, 72, 800, 616)
R_EXP = pygame.Rect(24, 72, 800, 616)                   # el expediente de la oferta elegida
R_DEJAS = pygame.Rect(856, 116, 400, 176)               # tu club de hoy
R_FIGURAS = pygame.Rect(R_EXP.x + 452, R_EXP.y + 328, 324, 164)
R_CALIF = pygame.Rect(R_VACIO.x + 32, R_VACIO.bottom - 74, 260, 48)
MAX_OFERTAS = 4


def _fila(i: int) -> pygame.Rect:
    """Cada oferta sobre la mesa, a la derecha."""
    return pygame.Rect(856, 356 + i * 84, 400, 76)


def _m(v) -> str:
    return f"${int(v or 0) / 1_000_000:.1f}M"


def _detalle(objetivo: str, presupuesto) -> str:
    return f"Objetivo: {objetivo or '—'}  ·  Presupuesto: {_m(presupuesto)}"


def rect_aceptar(i: int) -> pygame.Rect:
    """Los botones van en el expediente: son los mismos para cualquier oferta (manda la elegida)."""
    return pygame.Rect(R_EXP.right - 224, R_EXP.bottom - 72, 200, 48)


def rect_rechazar(i: int) -> pygame.Rect:
    return pygame.Rect(R_EXP.right - 408, R_EXP.bottom - 72, 170, 48)


def rect_figura(k: int) -> pygame.Rect:
    return pygame.Rect(R_FIGURAS.x + k * 110, R_FIGURAS.y + 32, 100, 132)


def figuras(eq) -> list:
    """Los tres mejores del club que te llama."""
    return sorted(getattr(eq, 'jugadores', None) or [], key=lambda j: j.overall, reverse=True)[:3]


def filas(estado: dict) -> list:
    """v4.7.0: la oferta por calificación (ofertas_dt) primero y luego las de banquillo; máx. 4."""
    out = []
    try:
        from alpha_football import ofertas_dt as ODT
        from alpha_football.directiva import _jugadas
        of = ODT.oferta_vigente(estado)
        if of is not None:
            liga, mi = estado.get('liga'), estado.get('mi_equipo')
            quedan = max(0, int(of.get('vence', 0)) - _jugadas(liga, mi)) if liga is not None and mi is not None else 0
            out.append({'origen': 'calif', 'club': of['club'], 'liga': of.get('liga', ''), 'club_id': of['club_id'],
                        'motivo': "Por tu calificación como DT", 'plazo': quedan, 'pide': of.get('objetivo') or '', 'presupuesto': of.get('presupuesto', 0),
                        'detalle': _detalle(of.get('objetivo'), of.get('presupuesto', 0)), 'escalon': of.get('escalon')})
            if 'objetivo' not in of:        # oferta de un save viejo: se calcula del club
                eq, lg = EN._club_por_id(estado, of['club_id'])
                if eq is not None:
                    out[-1]['pide'] = ODT._objetivo_de(eq, lg)
                    out[-1]['detalle'] = _detalle(out[-1]['pide'], getattr(eq, 'balance', 0))
    except Exception as e:
        logger.error(f"No se pudo leer la oferta por calificación: {e}")
    for o in EN.ofertas_activas(estado):
        detalle, pide = "", ""
        try:   # mismo criterio de objetivo que la oferta por calificación
            from alpha_football.ofertas_dt import _objetivo_de
            eq, lg = EN._club_por_id(estado, o['club_id'])
            if eq is not None:
                pide = _objetivo_de(eq, lg)
                detalle = _detalle(pide, getattr(eq, 'balance', 0))
        except Exception as e:
            logger.error(f"No se pudo calcular el detalle de la oferta de {o.get('club')}: {e}")
        out.append({'origen': 'banquillo', 'club': o['club'], 'liga': o.get('liga', ''), 'club_id': o['club_id'],
                    'motivo': o.get('causa') or "Despidieron a su DT" + (f" ({o['motivo']})" if o.get('motivo') else ""),
                    'plazo': int(o.get('jornadas', 0)), 'detalle': detalle, 'pide': pide})
    return out[:MAX_OFERTAS]


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Las ofertas (máx. 4): ↑ ↓ elige cuál, ← → el botón, Enter lo pulsa."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        ofertas = filas(estado)
        n = len(ofertas)
        mouse_pos = pygame.mouse.get_pos()
        eventos = list(pygame.event.get())
        if estado.get('ficha_mercado'):
            if MC.atender_ficha(estado, eventos):
                return 'menu'
            eventos = []
        sel = max(0, min(int(estado.get('oferta_dt_sel', 0) or 0), max(0, n - 1)))
        foco = max(0, min(int(estado.get('foco_ofertas_dt', 0) or 0), 2 if n else 1))     # 0 aceptar, 1 rechazar, 2 volver
        eq = EN._club_por_id(estado, ofertas[sel]['club_id'])[0] if n else None
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return 'league_screen'
                if ev.key in (pygame.K_RIGHT, pygame.K_TAB):
                    foco = (foco + 1) % (3 if n else 2)
                elif ev.key == pygame.K_LEFT:
                    foco = (foco - 1) % (3 if n else 2)
                elif ev.key in (pygame.K_UP, pygame.K_DOWN) and n:
                    sel, foco = max(0, min(n - 1, sel + (1 if ev.key == pygame.K_DOWN else -1))), 0
                    eq = EN._club_por_id(estado, ofertas[sel]['club_id'])[0]
                elif ev.key == pygame.K_v and figuras(eq):
                    MC.abrir_ficha(estado, figuras(eq)[0], eq)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    clic = ((rect_aceptar(sel), rect_rechazar(sel), R_VOLVER) if n else (R_CALIF, R_VOLVER))[foco].center
            if not clic:
                continue
            if R_VOLVER.collidepoint(clic):
                return 'league_screen'
            if not n:
                if R_CALIF.collidepoint(clic):
                    return 'objetivos_screen'
                continue
            for i in range(n):
                if _fila(i).collidepoint(clic):
                    sel, foco = i, 0
                    eq = EN._club_por_id(estado, ofertas[sel]['club_id'])[0]
            for k, j in enumerate(figuras(eq)):
                if rect_figura(k).collidepoint(clic):
                    MC.abrir_ficha(estado, j, eq)
            o = ofertas[sel]
            if rect_aceptar(sel).collidepoint(clic):
                if o['origen'] == 'calif':       # v4.7.0: oferta por calificación (ofertas_dt)
                    from alpha_football import ofertas_dt as ODT
                    estado['espaldarazo_msg'] = ODT.aceptar(estado)
                    estado['contrato_modo'] = 'alta'
                    return 'contrato_dt_screen'
                if EN.aceptar_oferta(estado, o['club_id']) is not None:
                    estado['contrato_modo'] = 'alta'
                    return 'contrato_dt_screen'
            if rect_rechazar(sel).collidepoint(clic):
                if o['origen'] == 'calif':
                    from alpha_football import ofertas_dt as ODT
                    ODT.rechazar(estado)
                else:
                    EN.rechazar_oferta(estado, o['club_id'])
                estado['oferta_dt_sel'] = max(0, sel - 1)
                estado['foco_ofertas_dt'] = 0
                return None
        estado['oferta_dt_sel'], estado['foco_ofertas_dt'] = sel, foco

        mundo.fondo(screen, O.SECCION)
        mundo.cabecera(screen, O.SECCION, "Ofertas de banquillo", mouse_pos,
                       f"{n} club{'es' if n != 1 else ''} pregunta{'n' if n != 1 else ''} por ti" if n else "", estado.get('mi_equipo'), r_volver=R_VOLVER)
        if n:
            _expediente(screen, estado, sel, ofertas[sel], foco, mouse_pos)
        else:
            _vacio(screen, estado, foco, mouse_pos)
        _lo_que_dejas(screen, estado)
        mundo.cinta(screen, "Sobre la mesa", R_DEJAS.x, 312, M.TINTA, 26)
        for i in range(MAX_OFERTAS if n else 0):
            if i < n:
                _sobre_la_mesa(screen, estado, ofertas[i], _fila(i), i == sel, mouse_pos)
        if not n:
            O.renglones(screen, "Nada. Ni una servilleta con un número.", O.hueco(screen, _fila(0)).x + 22, _fila(0).y + 14, 356, 20)
            O.renglones(screen, "Llaman los clubes que van mal y echan a su DT, si tu calificación les alcanza.", O.hueco(screen, _fila(1).union(_fila(2))).x + 22,
                        _fila(1).y + 34, 356, 20, maximo=3)
        from alpha_football.ui.foco import marcar
        marcar(screen, ((rect_aceptar(sel), rect_rechazar(sel), R_VOLVER) if n else (R_CALIF, R_VOLVER))[foco])
        MC.dibujar_ficha(screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en ofertas_dt_screen: {e}", exc_info=True)
        return 'league_screen'


def _sueldo(estado: dict, eq) -> int:
    """Lo que te pagarían al año con el contrato del medio."""
    return CD.ofertas_contrato(estado, eq)[1]['sueldo'] if eq is not None else 0


def _lo_que_dejas(screen, estado: dict) -> None:
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    mundo.cinta(screen, "Lo que dejas", R_DEJAS.x, 72, O.CAFE, 26)
    r = mundo.hoja(screen, O.SECCION, R_DEJAS, O.CREMA)
    if mi is None:
        return
    M.insignia(screen, mi, (r.x + 76, r.centery), 124)
    x, ancho = r.x + 152, r.width - 170
    O.titular(screen, mi.nombre, (x, r.y + 12, ancho, 60), 30, 2, minimo=16)
    pos = EN.posicion(liga, mi) if liga is not None else 0
    M.texto(screen, f"Vas {pos}º en la liga" if pos and D._jugadas(liga, mi) else "La liga no arranca", (x, r.y + 94), 19, 'negrita', ancla='midleft', ancho=ancho)
    M.texto(screen, f"La directiva: confianza {D.texto_confianza(D.confianza(estado)).lower()}", (x, r.y + 122), 17, 'texto', O.CAFE, 'midleft', ancho, MC.minimo())
    M.texto(screen, f"Tu calificación: {D.calif_dt(estado)}", (x, r.y + 148), 17, 'texto', O.CAFE, 'midleft', ancho, MC.minimo())


def _sobre_la_mesa(screen, estado: dict, o: dict, r: pygame.Rect, elegida: bool, mouse_pos) -> None:
    eq, _liga = EN._club_por_id(estado, o['club_id'])
    O.tira(screen, r, elegida, r.collidepoint(mouse_pos), O.CREMA, 0)
    M.insignia(screen, eq or o['club'], (r.x + 42, r.centery), 58)
    x = r.x + 84
    MC.nombre(screen, o['club'], (x, r.y + 22), 21, 'negrita', M.TINTA, 'midleft', r.width - 150)
    if o.get('escalon') or eq is not None:                  # las ofertas viejas no lo traen
        M.etiqueta(screen, f"Club {CR.nombre_escalon(o.get('escalon') or CR.escalon(eq)).lower()}", (x, r.y + 52), 16, ancla='midleft')
    M.texto(screen, int(o['plazo']), (r.right - 32, r.y + 32), 40, 'titulo', M.ROJO if int(o['plazo']) <= 1 else M.TINTA, 'center')
    M.texto(screen, "fecha" if int(o['plazo']) == 1 else "fechas", (r.right - 32, r.y + 60), 15, 'negrita', O.CAFE, 'center', 54, MC.minimo())


def _expediente(screen, estado: dict, i: int, o: dict, foco: int, mouse_pos) -> None:
    r = R_EXP
    eq, liga = EN._club_por_id(estado, o['club_id'])
    O.torcida(screen, r.inflate(-14, -10), O.HUESO, -6)
    mundo.hoja(screen, O.SECCION, r, O.CREMA)
    color = MC.color_club(eq) if eq is not None else O.HUESO
    k = MC.entrada(estado, 'oferta', o['club_id'], 220)
    b = pygame.Rect(r.x, r.y, 300, 300)
    pygame.draw.polygon(screen, color, [b.topleft, (b.right, b.y), (b.right - 60, b.bottom), b.bottomleft])
    M.insignia(screen, eq or o['club'], (b.x + 128, b.y + 150), round(210 * (.86 + .14 * k)))
    O.chincheta(screen, r.centerx, r.y + 6, radio=9)
    x, ancho = r.x + 324, r.width - 348
    y = O.titular(screen, o['club'], (x, r.y + 26, ancho, 100), 58, 2, minimo=26, centrado=False)
    if eq is not None:
        donde = f"{eq.ciudad}, {o['liga']}" if o.get('liga') else eq.ciudad
        M.texto(screen, donde, (x, y + 20), 20, 'negrita', ancla='midleft', ancho=ancho)
        M.texto(screen, ES.nombre(estado, eq), (x, y + 45), 18, 'texto', O.CAFE, 'midleft', ancho, MC.minimo())
        y += 45
    y += 26
    # lo que tiene la silla: el puesto, la media y la plata
    if eq is not None:
        paso = ancho // 3
        for c, (v, t) in enumerate(((f"{EN.posicion(liga, eq)}º", "en su liga"), (round(eq.ovr_promedio), "de media"), (_m(o.get('presupuesto') or getattr(eq, 'balance', 0)), "para fichar"))):
            M.texto(screen, v, (x + c * paso, y + 24), 40, 'titulo', ancla='midleft', ancho=paso - 14)
            M.texto(screen, t, (x + c * paso, y + 54), 16, 'texto', O.CAFE, 'midleft', paso - 10, MC.minimo())
    O.renglones(screen, f"{o['motivo']}.".replace("..", "."), x, r.y + 268, ancho, 18, 'negrita', M.ROJO, 1)
    # qué te piden
    izq, w = r.x + 24, 400
    M.texto(screen, "Qué te piden", (izq, r.y + 340), 28, 'titulo', ancla='midleft')
    O.renglones(screen, o.get('pide') or "Todavía no lo dicen. Mala señal.", izq, r.y + 358, w, 22, maximo=2)
    # el sueldo, contra el tuyo
    nuevo, viejo = _sueldo(estado, eq), int((CD.contrato(estado) or {}).get('sueldo', 0) or 0)
    M.texto(screen, "Tu sueldo al año", (izq, r.y + 432), 28, 'titulo', ancla='midleft')
    tope = max(nuevo, viejo, 1)
    for c, (t, v, tinta) in enumerate((("Allá", nuevo, M.TINTA if nuevo >= viejo else M.ROJO), ("Hoy", viejo, O.SOMBRA))):
        yy = r.y + 466 + c * 32
        M.texto(screen, t, (izq, yy), 19, 'negrita', ancla='midleft')
        largo = max(4, round(210 * v / tope * (k if c == 0 else 1)))
        pygame.draw.rect(screen, tinta, (izq + 58, yy - 11, largo, 22))
        M.texto(screen, _sueldo_corto(v), (izq + 58 + largo + 12, yy), 24, 'titulo', M.ROJO if c == 0 and nuevo < viejo else M.TINTA, 'midleft', 110)
    # con quién contarías
    M.texto(screen, "Con quién contarías", (R_FIGURAS.x, r.y + 340), 28, 'titulo', ancla='midleft', ancho=R_FIGURAS.width)
    for q, j in enumerate(figuras(eq)):
        f = rect_figura(q)
        MC.cara(screen, (f.x, f.y, f.width, 100), estado, j, eq, 1.0)
        encima = f.collidepoint(mouse_pos)
        pygame.draw.rect(screen, M.ROJO if encima else M.TINTA, (f.x, f.y + 100, f.width, 32))
        MC.nombre(screen, getattr(j, 'apellido', '') or j.nombre_completo, (f.centerx, f.y + 117), 17, 'negrita', M.PAPEL, 'center', f.width - 8, MC.minimo())
        MC.caja_media(screen, (f.right - 32, f.y, 32, 28), j.overall, px=22)
    n = int(o['plazo'])
    M.texto(screen, "Decides en esta fecha o se enfría" if n <= 1 else f"Tienes {n} fechas para decidir", (izq, rect_aceptar(i).centery), 20, 'negrita',
            M.ROJO if n <= 1 else M.TINTA, 'midleft', 340)
    ra, rr = rect_aceptar(i), rect_rechazar(i)
    M.boton(screen, ra, "Aceptar", ra.collidepoint(mouse_pos), principal=True, px=22)
    M.boton(screen, rr, "Rechazar", rr.collidepoint(mouse_pos), px=20)


def _sueldo_corto(v: int) -> str:
    return f"${v / 1_000_000:.2f}M" if v >= 10_000 else "nada"


def _vacio(screen, estado: dict, foco: int, mouse_pos) -> None:
    """Sin ofertas: tú, en tu despacho, mirando el teléfono."""
    r = mundo.hoja(screen, O.SECCION, R_VACIO, O.CREMA)
    dt = L.dt_de(estado)
    E.poner(screen, pygame.Rect(r.x + 14, r.y + 14, r.width - 28, 400), ('sin_ofertas', dt.clave), lambda c: L.telefono_mudo(c, dt, None, 1), M.TONO,
            MC.quieto(estado))
    O.chincheta(screen, r.centerx, r.y + 6, radio=9)
    M.texto(screen, "El teléfono no suena", (r.x + 32, r.y + 460), 62, 'titulo', ancla='midleft', ancho=r.width - 64)
    M.texto(screen, "Sube tu calificación cumpliendo objetivos y sonará.", (r.x + 32, r.y + 508), 21, 'texto', ancla='midleft', ancho=r.width - 64)
    M.boton(screen, R_CALIF, "VER OBJETIVOS", R_CALIF.collidepoint(mouse_pos), principal=True)
