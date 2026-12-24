# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Objetivos de la directiva (Pygame)
v2.8.0: objetivo de la temporada, cómo vas, confianza de la directiva, qué pasa si lo
cumples o no, e historial de objetivos de temporadas anteriores.
v4.6.0: objetivos financieros con barras (masa salarial y saldo), reglas en un overlay "?",
barra de calificación de DT, espaldarazo financiero (deuda) y ofertas de otros clubes.
v4.7.0: secciones Local/Internacional/Finanzas/Marca/Juveniles; sin historial ni ofertas (van en OFERTAS DT).
v4.7.0: el botón del espaldarazo se movió a FINANZAS.
"""
from __future__ import annotations

from alpha_football.ui import manga as M, navegacion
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

from alpha_football import directiva as D

from alpha_football.ui import explicaciones as EXP

logger = logging.getLogger(__name__)

# v4.7.0: franja de directiva arriba; fila 1 Local/Internacional/Finanzas; fila 2 Marca/Juveniles.
# Sin historial ni ofertas de otros clubes (van en OFERTAS DT).
R_TOP = pygame.Rect(24, 64, 1232, 96)
R_LOCAL = pygame.Rect(24, 172, 402, 256)
R_INTER = pygame.Rect(438, 172, 404, 256)
R_FIN = pygame.Rect(854, 172, 402, 256)
R_MARCA = pygame.Rect(24, 440, 610, 256)
R_JUV = pygame.Rect(646, 440, 610, 256)          # termina en y=696 (barra de atajos)
R_AYUDA_META = pygame.Rect(R_LOCAL.right - 48, R_LOCAL.y + 4, 36, 32)
R_REGLAS = pygame.Rect(SCREEN_W // 2 - 380, 150, 760, 368)   # v0.4.11.0: una fila más (antes 330)
# v0.4.17.0: pasarse del tope además trae la sanción de la liga (sancion_liga.py)
TEXTO_REGLA_TOPE = "Pasar el tope o el saldo mínimo = objetivo fallado; el tope, además, un año sin fichar"


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def _m(v: int) -> str:
    return f"${abs(v) / 1_000_000:.1f}M"


def _posicion_actual(liga, mi) -> int:
    orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
    return next((i + 1 for i, e in enumerate(orden) if e is mi or e.id == mi.id), len(orden))


def texto_pedido(ped: dict, jugados: int, puntos: int = 0) -> str:
    """v3.1.0: el plazo de un pedido se cuenta en partidos de liga del user."""
    quedan = max(0, int(ped.get('hasta', 0)) - int(jugados))
    if ped.get('tipo') == 'ultimatum':
        llevas = int(puntos) - int(ped.get('puntos_ini', 0))
        return f"ULTIMÁTUM: {llevas}/{ped.get('puntos')} puntos (quedan {quedan} partido{'s' if quedan != 1 else ''})"
    return f"Pedido: {ped['texto']} (quedan {quedan} partido{'s' if quedan != 1 else ''})"


def color_barra_tope(frac: float) -> str:
    """v4.6.0: verde hasta el 85% del tope, dorado hasta el 100%, rojo por encima."""
    return 'verde' if frac < 0.85 else 'dorado' if frac <= 1.0 else 'rojo'


def barra(screen, rect: pygame.Rect, frac: float, color: str) -> None:
    pygame.draw.rect(screen, COLORS['pista'], rect)
    lleno = rect.copy(); lleno.width = int(rect.width * max(0.0, min(1.0, frac)))
    pygame.draw.rect(screen, COLORS[color], lleno)


def _velo(screen) -> None:
    velo = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    velo.fill((0, 0, 0, 170))
    screen.blit(velo, (0, 0))


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if liga is None or mi is None:
            return 'league_screen'
        obj = D.definir_objetivo(estado) or {}
        mouse_pos = pygame.mouse.get_pos()
        reglas = bool(estado.get('objetivos_reglas_abierto'))
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            esc = ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
            if reglas:        # v4.6.0: overlay "?" con las reglas del objetivo
                if esc or clic:
                    estado.pop('objetivos_reglas_abierto', None)
                    reglas = False
                continue
            if esc or (clic and _volver().collidepoint(clic)):
                estado.pop('espaldarazo_msg', None)
                return 'league_screen'
            if (clic and R_AYUDA_META.collidepoint(clic)) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_i):
                estado['objetivos_reglas_abierto'] = reglas = True

        draw_gradient_bg(screen)
        M.cabecera(screen, "Objetivos", mouse_pos,
                   f"Lo que exige la directiva  ·  {liga.nombre}  ·  Temporada {estado.get('temporada', 1)}", mi, _volver())

        def _titulo(r, t, derecha=""):
            M.vineta(screen, r)
            M.titulo_bloque(screen, r, t, derecha, 40)

        def _dato(x, y, rotulo, valor, frac, ancho, malo):
            M.texto(screen, rotulo, (x, y), 19, 'negrita', ancla='midleft', ancho=ancho // 2)
            M.texto(screen, valor, (x + ancho, y), 19, 'negrita', M.ROJO if malo else M.TINTA, 'midright', ancho // 2 + 20)
            M.barra(screen, (x, y + 16, ancho, 16), frac, 1.0, M.ROJO if malo else M.TINTA)

        # --- Directiva: confianza, calificación y pedido ---
        M.vineta(screen, R_TOP)
        c, cal = D.confianza(estado), D.calif_dt(estado)
        tx, ty, ancho = R_TOP.x + 20, R_TOP.y + 34, 370
        _dato(tx, ty, "Confianza", f"{c}/100 · {D.texto_confianza(c)}", c / 100, ancho, c < 45)
        _dato(tx + 410, ty, "Calificación de DT", f"{cal}/100", cal / 100, ancho, cal < 40)
        EXP.registrar((tx, ty - 12, ancho, 46), 'confianza')
        EXP.registrar((tx + 410, ty - 12, ancho, 46), 'calificacion_dt')
        ped = D.pedido_activo(estado)
        r_ped = pygame.Rect(R_TOP.x + 840, R_TOP.y + 12, R_TOP.width - 852, R_TOP.height - 24)
        urge = bool(ped and ped.get('tipo') == 'ultimatum')
        pygame.draw.rect(screen, M.ROJO if urge else M.TINTA if ped else M.TONO, r_ped)
        ls, px = M.lineas_que_caben(texto_pedido(ped, D._jugadas(liga, mi), mi.puntos) if ped
                                    else "Sin pedido de la directiva", r_ped.width - 24, 21, 'negrita', 3, 15)
        for i, t in enumerate(ls):
            M.texto(screen, t, (r_ped.centerx, r_ped.centery + (i * 2 - len(ls) + 1) * 12), px, 'negrita',
                    M.PAPEL if ped else M.GRIS, 'center')

        # --- Local ---
        _titulo(R_LOCAL, "Local: liga")
        x, y, ancho = R_LOCAL.x + 20, R_LOCAL.y + 40, R_LOCAL.width - 40
        ls, px = M.lineas_que_caben(str(obj.get('texto', '—')), ancho, 24, 'negrita', 2, 17)
        for i, linea in enumerate(ls):
            M.texto(screen, linea, (x, y + 14 + i * 28), px, 'negrita')
        M.boton(screen, R_AYUDA_META, "?", R_AYUDA_META.collidepoint(mouse_pos))
        pos, meta = _posicion_actual(liga, mi), int(obj.get('pos_max', 99))
        jugado = any(p.jugado for p in getattr(liga, 'calendario', []) or [])
        if jugado:
            d = M.texto(screen, f"{pos}º", (x, y + 134), 84, 'titulo', M.TINTA if pos <= meta else M.ROJO, 'midleft')
            M.texto(screen, f"de {len(liga.equipos)} en la tabla", (d.right + 12, y + 140), 20, 'texto', M.GRIS, 'midleft',
                    ancho - d.width - 12)
        else:
            M.texto(screen, "La liga aún no empezó", (x, y + 134), 24, 'negrita', M.GRIS, 'midleft', ancho)
        M.texto(screen, f"Meta: puesto {meta} o mejor", (x, R_LOCAL.bottom - 22), 19, 'negrita', ancla='midleft')

        # --- Internacional ---
        _titulo(R_INTER, "Copas")
        x, ancho = R_INTER.x + 20, R_INTER.width - 40
        nac = D.definir_objetivo_nacional(estado)
        if nac:      # copa nacional: una línea fija al pie de la viñeta
            ls, px = M.lineas_que_caben(f"Nacional: {nac['texto']}", ancho, 18, 'negrita', 2, 14)
            for i, linea in enumerate(ls):
                M.texto(screen, linea, (x, R_INTER.bottom - 44 + i * 20), px, 'negrita')
        oc = D.definir_objetivo_copa(estado)
        if oc:
            ls, px = M.lineas_que_caben(oc['texto'], ancho, 24, 'negrita', 3, 17)
            for i, linea in enumerate(ls):
                M.texto(screen, linea, (x, R_INTER.y + 54 + i * 28), px, 'negrita')
            M.texto(screen, "Internacional: vas en", (x, R_INTER.y + 144), 19, 'texto', M.GRIS, 'midleft')
            M.texto(screen, estado.get('copa_mejor_fase_temp') or 'Fase de liga', (x, R_INTER.y + 178), 40, 'titulo',
                    ancla='midleft', ancho=ancho)
        else:
            M.vacio(screen, (R_INTER.x, R_INTER.y + 40, R_INTER.width, R_INTER.height - (90 if nac else 40)), 'copa',
                    "Este año, copa por televisión.", "Clasifica en tu liga para jugar la próxima.")

        # --- Finanzas ---
        _titulo(R_FIN, "Finanzas")
        x, ancho = R_FIN.x + 20, R_FIN.width - 40
        from alpha_football.finanzas import masa_salarial
        masa, tope = masa_salarial(mi, estado), int(obj.get('tope_salarial', 0) or 0)
        frac_m = masa / tope if tope else 0.0
        _dato(x, R_FIN.y + 70, "Masa salarial", f"{_m(masa)} / {_m(tope)}", frac_m, ancho, frac_m > 1.0)
        minimo, saldo = int(obj.get('saldo_minimo', 0) or 0), int(mi.balance)
        frac_s = saldo / minimo if minimo > 0 else (1.0 if saldo >= 0 else 0.0)
        _dato(x, R_FIN.y + 138, "Saldo y mínimo", f"{'−' if saldo < 0 else ''}{_m(saldo)} / {_m(minimo)}", frac_s, ancho,
              frac_s < 0.5)
        EXP.registrar((x, R_FIN.y + 126, ancho, 46), 'presupuesto')
        deuda = D.deuda_espaldarazo(estado)
        if deuda:
            M.texto(screen, f"Deuda espaldarazo: {_m(deuda)} (al cierre)", (x, R_FIN.y + 214), 18, 'negrita', M.ROJO,
                    'midleft', ancho)

        # --- v4.7.0: Marca y Juveniles ---
        for r, titulo, oc2 in ((R_MARCA, "Marca", D.definir_objetivo_marca(estado)),
                               (R_JUV, "Juveniles", D.definir_objetivo_juveniles(estado))):
            if not oc2:
                _titulo(r, titulo)
                M.vacio(screen, (r.x, r.y + 40, r.width, r.height - 40), 'balon', "La directiva no pide nada aquí.")
                continue
            hecho = D.cumplido_secundario(estado, oc2)
            _titulo(r, titulo, "CUMPLIDO" if hecho else "En curso")
            x2, ancho = r.x + 20, r.width - 40
            ls, px = M.lineas_que_caben(oc2['texto'], ancho, 24, 'negrita', 2, 17)
            for i, linea in enumerate(ls):
                M.texto(screen, linea, (x2, r.y + 52 + i * 28), px, 'negrita')
            M.barra(screen, (x2, r.y + 120, ancho, 18), D.progreso_secundario(estado, oc2), 1.0, M.TINTA)
            if oc2.get('tipo') == 'camisetas':     # v0.4.27.0: la venta de camisetas, a la vista en Marca
                try:
                    from alpha_football.finanzas import cobrado_camisetas
                    cobrado = cobrado_camisetas(estado, oc2.get('temporada'))
                    M.texto(screen, f"Llevas {_m(cobrado)} de {_m(oc2.get('meta', 0))} en camisetas",
                            (x2, r.y + 166), 19, ancla='midleft', ancho=ancho)
                except Exception as e_cam:
                    logger.error(f"No se pudo mostrar lo cobrado en camisetas: {e_cam}")
            M.texto(screen, f"Cumplir: +{D.CALIF_SECUNDARIO['cumplido']} de calificación. Fallar: "
                            f"{D.CALIF_SECUNDARIO['fallado']}.", (x2, r.bottom - 26), 17, 'texto', M.GRIS, 'midleft', ancho)

        if reglas:      # v4.6.0: reglas del objetivo (antes ocupaban el panel)
            M.ventana(screen, R_REGLAS, "Reglas del objetivo")
            ref = int(obj.get('presupuesto_ref', 0) or 0)
            filas = [(f"Si lo superas: +{int(D.PREMIO['superado'] * 100)}% del presupuesto inicial "
                      f"(+{_m(ref * D.PREMIO['superado'])})", False),
                     (f"Si lo cumples: +{int(D.PREMIO['cumplido'] * 100)}% (+{_m(ref * D.PREMIO['cumplido'])})", False),
                     (f"Si fallas: −{abs(int(D.PREMIO['fallado'] * 100))}% (−{_m(ref * D.PREMIO['fallado'])}) y "
                      + ("TE ECHAN (ya tenías advertencia)" if (estado.get('datos_carrera') or {}).get('advertencia_dt')
                         else "advertencia (segunda oportunidad)"), True),
                     ("Descenso = despido; 4+ puestos bajo la meta, también si la confianza es menor de 60", True),
                     (TEXTO_REGLA_TOPE, True),
                     (f"Ranking de tu plantilla al empezar: {obj.get('ranking_inicial', '?')}º por media", False),
                     ("Del saldo pasa el 25% a la temporada siguiente (tope: 30% del presupuesto base)", False)]
            for i, (t, malo) in enumerate(filas):
                M.texto(screen, t, (R_REGLAS.x + 20, R_REGLAS.y + 76 + i * 36), 19, 'negrita' if malo else 'texto',
                        M.ROJO if malo else M.TINTA, 'midleft', R_REGLAS.width - 40)
            M.texto(screen, "Clic o ESC para cerrar", (R_REGLAS.x + 20, R_REGLAS.bottom - 24), 17, 'texto', M.GRIS,
                    'midleft')
        return None
    except Exception as e:
        logger.error(f"Error en objetivos_screen: {e}", exc_info=True)
        return 'league_screen'
