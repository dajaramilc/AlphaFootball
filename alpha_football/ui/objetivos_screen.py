# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Objetivos de la directiva (Pygame)
v2.8.0: objetivo de la temporada, cómo vas, confianza de la directiva, qué pasa si lo
cumples o no, e historial de objetivos de temporadas anteriores.
v4.6.0: objetivos financieros con barras (masa salarial y saldo), reglas en un overlay "?",
barra de calificación de DT, espaldarazo financiero (deuda) y ofertas de otros clubes.
v4.7.0: secciones Local/Internacional/Finanzas/Marca/Juveniles; sin historial ni ofertas (van en OFERTAS DT).
v4.7.0: el botón del espaldarazo se movió a FINANZAS.
Ahora: un veredicto arriba, OBLIGATORIOS (liga y finanzas, cuestan el puesto) y EXTRA (solo calificación), cada uno
con cómo vas, cuánto falta, qué ganas o pierdes y un botón que lleva a arreglarlo.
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
from alpha_football.ui import finanzas_comun as FC

logger = logging.getLogger(__name__)

# veredicto arriba; OBLIGATORIOS en dos tarjetas grandes; EXTRA en cinco; termina en y=696 (barra de atajos)
R_TOP = pygame.Rect(24, 104, 1232, 120)
R_LOCAL = pygame.Rect(24, 258, 610, 232)
R_FIN = pygame.Rect(646, 258, 610, 232)
R_INTER, R_NAC, R_MARCA, R_JUV, R_CIUDAD = (pygame.Rect(24 + i * 248, 518, 240, 178) for i in range(5))
R_AYUDA_META = pygame.Rect(R_LOCAL.right - 48, R_LOCAL.y + 4, 36, 32)
R_REGLAS = pygame.Rect(SCREEN_W // 2 - 380, 150, 760, 368)   # v0.4.11.0: una fila más (antes 330)
# v0.4.17.0: pasarse del tope además trae la sanción de la liga (sancion_liga.py)
TEXTO_REGLA_TOPE = "Pasar el tope o el saldo mínimo = objetivo fallado; el tope, además, un año sin fichar"


def rect_boton(tarjeta: pygame.Rect) -> pygame.Rect:
    """El botón «arréglalo» de una tarjeta: abajo a la derecha."""
    if tarjeta.width > 500:
        return pygame.Rect(tarjeta.right - 202, tarjeta.bottom - 44, 190, 34)
    return pygame.Rect(tarjeta.right - 142, tarjeta.bottom - 42, 130, 32)


def _volver() -> pygame.Rect:
    return pygame.Rect(M.R_VOLVER)


def acciones(estado: dict, c: dict) -> dict:
    """{tarjeta: (texto del botón, adónde)}; la tarjeta sin objetivo no tiene botón."""
    out = {'local': ("MEJORAR EL ONCE", 'equipo'),
           'fin': (("VENDER JUGADORES", 'contratos') if c['saldo'] - c['deuda'] < c['minimo']
                   else ("VER CONTRATOS", 'contratos'))}
    if D.definir_objetivo_copa(estado):
        out['inter'] = ("VER LA COPA", 'copa')
    if D.definir_objetivo_nacional(estado):
        out['nac'] = ("VER LA LLAVE", 'copa_nac')
    om, oj = D.definir_objetivo_marca(estado), D.definir_objetivo_juveniles(estado)
    if om:
        out['marca'] = {'estrella': ("FICHAR", 'buscador'), 'valor': ("PATROCINIOS", 'patrocinios')}.get(
            om.get('tipo'), ("VER FINANZAS", 'resumen'))
    if oj:
        out['juv'] = {'fichar_joven': ("FICHAR", 'buscador'), 'edad': ("VER CONTRATOS", 'contratos')}.get(
            oj.get('tipo'), ("VER CANTERA", 'cantera'))
    if D.definir_objetivo_ciudad(estado):
        out['ciudad'] = ("IR A LA CIUDAD", 'ciudad')
    return out


_RECTS = {'local': R_LOCAL, 'fin': R_FIN, 'inter': R_INTER, 'nac': R_NAC, 'marca': R_MARCA, 'juv': R_JUV, 'ciudad': R_CIUDAD}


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


def _lineas(screen, t: str, x: int, y: int, ancho: int, px: int, estilo: str, maximo: int = 2, color=M.TINTA,
            paso: int = 22) -> None:
    ls, px = M.lineas_que_caben(t, ancho, px, estilo, maximo)
    for i, linea in enumerate(ls):
        M.texto(screen, linea, (x, y + i * paso), px, estilo, color, 'midleft', ancho)


def _veredicto(screen, estado, liga, mi, c) -> None:
    nivel, titular, porque = FC.veredicto(estado, c)
    pygame.draw.rect(screen, M.TINTA, R_TOP)
    x, ancho = R_TOP.x + 22, 740
    M.texto(screen, titular, (x, R_TOP.y + 34), 44, 'titulo', M.PAPEL if nivel == 'bien' else M.ROJO_CLARO,
            'midleft', ancho, 28)
    _lineas(screen, porque, x, R_TOP.y + 70, ancho, 19, 'negrita', 1, M.PAPEL)
    ped = D.pedido_activo(estado)
    M.texto(screen, texto_pedido(ped, D._jugadas(liga, mi), mi.puntos) if ped else "Sin pedido urgente de la directiva.",
            (x, R_TOP.y + 98), 17, 'texto', M.GRIS_CLARO, 'midleft', ancho, 14)
    conf, cal = D.confianza(estado), D.calif_dt(estado)
    x, ancho = R_TOP.x + 800, R_TOP.right - R_TOP.x - 820
    for y, rotulo, valor, sirve, frac, malo, clave in (
            (R_TOP.y + 20, "Confianza", f"{conf}/100 · {D.texto_confianza(conf)}", "Si toca fondo, a la calle.",
             conf / 100, conf < 45, 'confianza'),
            (R_TOP.y + 74, "Calificación de DT", f"{cal}/100", "Tu fama: atrae clubes.", cal / 100, cal < 40,
             'calificacion_dt')):
        M.texto(screen, rotulo, (x, y), 18, 'negrita', M.PAPEL, 'midleft')
        M.texto(screen, valor, (x + ancho, y), 18, 'negrita', M.ROJO_CLARO if malo else M.PAPEL, 'midright', ancho - 150)
        M.barra(screen, (x, y + 12, ancho, 9), frac, 1.0, M.ROJO_CLARO if malo else M.PAPEL, M.GRIS)
        M.texto(screen, sirve, (x, y + 33), 14, 'texto', M.GRIS_CLARO, 'midleft', ancho)
        EXP.registrar((x, y - 12, ancho, 52), clave)


def _marcador(screen, rect: pygame.Rect, total: int, pos: int, meta: int, jugado: bool) -> None:
    """La tabla en casillas: en gris las que cumplen; en tinta (o rojo), dónde vas."""
    ancho = rect.width / max(1, total)
    for i in range(total):
        r = pygame.Rect(rect.x + round(i * ancho), rect.y, max(4, round(ancho) - 3), rect.height)
        mio = jugado and i + 1 == pos
        pygame.draw.rect(screen, (M.TINTA if pos <= meta else M.ROJO) if mio else M.PISTA if i < meta else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 1)
        M.texto(screen, i + 1, r.center, 14, 'negrita', M.PAPEL if mio else M.TINTA, 'center')
    fin = rect.x + round(meta * ancho) - 2
    pygame.draw.line(screen, M.TINTA, (fin, rect.y - 5), (fin, rect.bottom + 4), 4)


def _liga(screen, estado, liga, c) -> None:
    r, obj = R_LOCAL, c['obj']
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Local: liga", "", 36)
    x, ancho = r.x + 18, r.width - 36
    _lineas(screen, f"Te piden: {obj.get('texto', '—')}", x, r.y + 54, ancho, 22, 'negrita', 1)
    if obj.get('escalon'):
        from alpha_football.crecimiento import nombre_escalon
        nombre = nombre_escalon(obj['escalon']).lower()
        M.texto(screen, f"Piden por el nombre, no por el plantel: un club {nombre} no tiene excusas." if obj.get('por_tamano')
                else f"La directiva pide según el tamaño del club: {nombre}.", (x, r.y + 77), 17, 'texto', M.GRIS, 'midleft', ancho, 14)
    pos, meta, jugado = c['puesto'], c['meta'], c['jugados'] > 0
    total = len(liga.equipos)
    if not jugado:
        cifra, que = "", f"La liga aún no empezó. Meta: puesto {meta} o mejor."
    else:
        cifra = f"{pos}º"
        faltan = pos - meta
        que = (f"Te faltan {faltan} puesto{'s' if faltan != 1 else ''} para llegar al {meta}º." if faltan > 0
               else f"Dentro de la meta (puesto {meta} o mejor).")
    d = M.texto(screen, cifra, (x, r.y + 107), 48, 'titulo', M.ROJO if jugado and pos > meta else M.TINTA, 'midleft')
    M.texto(screen, que, (d.right + 14 if cifra else x, r.y + 106), 18, 'negrita', ancla='midleft', ancho=r.right - (d.right if cifra else x) - 32)
    _marcador(screen, pygame.Rect(x, r.y + 134, ancho, 22), total, pos, meta, jugado)
    ref = int(obj.get('presupuesto_ref', 0) or 0)
    ancho = rect_boton(r).x - x - 12
    M.texto(screen, f"Cumplir: +{FC.dinero(ref * D.PREMIO['cumplido'])}. Superar: +{FC.dinero(ref * D.PREMIO['superado'])}.",
            (x, r.bottom - 42), 17, ancla='midleft', ancho=ancho)
    previa = (estado.get('datos_carrera') or {}).get('advertencia_dt')
    M.texto(screen, f"Fallar: −{FC.dinero(abs(ref * D.PREMIO['fallado']))} y " + ("TE ECHAN." if previa else "advertencia."),
            (x, r.bottom - 20), 17, 'negrita', M.ROJO if previa else M.TINTA, 'midleft', ancho)
    M.boton(screen, R_AYUDA_META, "?", R_AYUDA_META.collidepoint(pygame.mouse.get_pos()))


def _finanzas(screen, estado, c) -> None:
    r = R_FIN
    M.vineta(screen, r)
    M.titulo_bloque(screen, r, "Finanzas: sueldos y caja", "", 36)
    x, ancho = r.x + 18, r.width - 36

    def dato(y, rotulo, valor, frac, malo, estado_txt, clave):
        M.texto(screen, rotulo, (x, y), 19, 'negrita', ancla='midleft')
        M.texto(screen, valor, (x + ancho, y), 19, 'negrita', M.ROJO if malo else M.TINTA, 'midright', ancho - 190)
        M.barra(screen, (x, y + 13, ancho, 12), frac, 1.0, M.ROJO if malo else M.TINTA)
        M.texto(screen, estado_txt, (x, y + 40), 17, 'negrita' if malo else 'texto', M.ROJO if malo else M.TINTA,
                'midleft', ancho)
        for k, (clave_exp, alto) in enumerate(clave):
            EXP.registrar((x, y - 12 + 34 * k, ancho, alto), clave_exp)

    masa, tope = c['masa'], c['tope']
    pasado = bool(tope and masa > tope)
    dato(r.y + 52, "Sueldos al año", f"{FC.dinero(masa)} de {FC.dinero(tope)} de tope", masa / tope if tope else 0.0,
         pasado, f"Te pasas por {FC.dinero(masa - tope)}: vende o no renueves." if pasado
         else f"Bien: te quedan {FC.dinero(c['libre'])} para sueldos.", (('tope_salarial', 60),))
    saldo, minimo, deuda = c['saldo'], c['minimo'], c['deuda']
    neto = saldo - deuda
    corto = neto < minimo
    frac = neto / minimo if minimo > 0 else (1.0 if neto >= 0 else 0.0)
    if corto:
        txt = f"Hoy te faltan {FC.dinero(minimo - neto)}."
        if c['proyeccion'] >= minimo:
            txt += f" Al cierre llegarías con {FC.dinero(c['proyeccion'])}."
    else:
        txt = f"Bien: te sobran {FC.dinero(neto - minimo)}."
    if deuda:
        txt += f" (Ya descontada la deuda de {FC.dinero(deuda)}.)"
    dato(r.y + 116, "Caja hoy", f"{FC.dinero(saldo)}, al cierre mínimo {FC.dinero(minimo)}", frac, corto, txt, (('presupuesto', 34), ('saldo_minimo', 26)))
    ancho = rect_boton(r).x - x - 12
    M.texto(screen, "Fallar: advertencia o despido.", (x, r.bottom - 42), 17, ancla='midleft', ancho=ancho)
    M.texto(screen, "Pasar el tope: además, un año sin fichar.", (x, r.bottom - 20), 17, ancla='midleft', ancho=ancho)


def _extra(screen, r, titulo: str, oc, derecha: str, frac: float, como: str, premio: str, vacio: str) -> None:
    M.vineta(screen, r)
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 34))
    hueco = M.fuente(15, 'negrita').size(derecha)[0] + 10 if derecha else 0
    M.texto(screen, titulo, (r.x + 12, r.y + 18), 22, 'titulo', M.PAPEL, 'midleft', r.width - 24 - hueco, 15)
    if derecha:
        M.texto(screen, derecha, (r.right - 10, r.y + 18), 15, 'negrita', M.PAPEL, 'midright')
    x, ancho = r.x + 12, r.width - 24
    if not oc:
        M.parrafo(screen, vacio, (x, r.y + 46, ancho, r.height - 54), 17, 'negrita', M.GRIS)
        return
    _lineas(screen, oc['texto'], x, r.y + 50, ancho, 17, 'negrita', 2, paso=20)
    M.barra(screen, (x, r.y + 86, ancho, 10), frac, 1.0, M.TINTA)
    _lineas(screen, como, x, r.y + 108, ancho, 15, 'texto', 2, paso=17)
    M.texto(screen, premio, (x, r.bottom - 26), 15, 'texto', M.GRIS, 'midleft', rect_boton(r).x - x - 8)


def _avance_nacional(estado, oc) -> tuple:
    """(fracción, cómo vas, estado) de la meta de la copa nacional."""
    from alpha_football import copas_nacionales as NAC
    fase, fuera = NAC.fase_user(estado), NAC.eliminado(estado)
    if not fase:
        return 0.0, "Todavía no entras en juego.", "En curso"
    ia, im = NAC.ORDEN_FASES.index(fase), NAC.ORDEN_FASES.index(oc['fase'])
    como = f"Llegaste a: {fase}." if fuera or fase == 'Campeón' else f"Vas en: {fase}."
    return min(1.0, ia / im) if im else 1.0, como, "CUMPLIDO" if ia >= im else "FALLADO" if fuera else "En curso"


def _extras(screen, estado) -> None:
    premio = f"+{D.CALIF_SECUNDARIO['cumplido']} / −{abs(D.CALIF_SECUNDARIO['fallado'])} calif."
    oc = D.definir_objetivo_copa(estado)
    frac, como, derecha = 0.0, "", ""
    if oc:
        fase = estado.get('copa_mejor_fase_temp') or 'Fase de liga'
        ia, im = D._indice_fase_copa(fase), D._indice_fase_copa(oc['fase'])
        frac = min(1.0, ia / im) if im else 1.0
        como = f"Vas en: {fase}. " + (f"Faltan {im - ia} ronda{'s' if im - ia != 1 else ''}." if ia < im else "¡Hecho!")
        derecha = "CUMPLIDO" if ia >= im else "En curso"
    _extra(screen, R_INTER, "Internacional", oc, derecha, frac, como,
           f"+{D.CALIF_COPA['cumplido']} / −{abs(D.CALIF_COPA['fallado'])} calif.",
           "Este año, copa por televisión. Clasifica en tu liga para jugar la próxima.")
    oc, (frac, como, derecha) = D.definir_objetivo_nacional(estado), (0.0, "", "")
    if oc:
        frac, como, derecha = _avance_nacional(estado, oc)
    _extra(screen, R_NAC, "Copa nacional", oc, derecha, frac, como,
           f"+{D.CALIF_COPA_NAC['cumplido']} / −{abs(D.CALIF_COPA_NAC['fallado'])} calif.", "Tu país no tiene copa este año.")
    for r, titulo, oc2 in ((R_MARCA, "Marca", D.definir_objetivo_marca(estado)),
                           (R_JUV, "Juveniles", D.definir_objetivo_juveniles(estado)),
                           (R_CIUDAD, "Ciudad deportiva", D.definir_objetivo_ciudad(estado))):
        frac, como, derecha = 0.0, "", ""
        if oc2:
            hecho = D.cumplido_secundario(estado, oc2)
            frac, derecha = D.progreso_secundario(estado, oc2), "CUMPLIDO" if hecho else "En curso"
            como = "¡Hecho!" if hecho else f"Llevas el {round(frac * 100)} %."
            tipo = oc2.get('tipo')
            try:
                if r is R_CIUDAD:
                    from alpha_football import ciudad
                    como = "¡Hecho!" if hecho else ciudad.avance_objetivo(estado, oc2)[1]
                elif tipo == 'camisetas':     # v0.4.27.0: la venta de camisetas, a la vista en Marca
                    from alpha_football.finanzas import cobrado_camisetas
                    como = (f"Llevas {FC.dinero(cobrado_camisetas(estado, oc2.get('temporada')))} de "
                            f"{FC.dinero(oc2.get('meta', 0))} en camisetas")
                elif tipo == 'valor':
                    from alpha_football.finanzas import valor_club
                    valor = valor_club(estado['mi_equipo'], estado) - D.deuda_espaldarazo(estado)
                    como = "¡Hecho!" if hecho else f"Vale {FC.dinero(valor)}; faltan {FC.dinero(oc2['meta'] - valor)}."
                elif tipo == 'partidos_u21':
                    como = f"Llevan {round(frac * oc2['meta'])} de {oc2['meta']} partidos."
                elif tipo == 'edad':
                    como = f"Edad media hoy: {D._edad_media(estado['mi_equipo'])}. Meta: {oc2['meta']}."
                elif not hecho:
                    como = "Todavía no llega el fichaje."
            except Exception as e:
                logger.error(f"No se pudo resumir el objetivo de {titulo}: {e}")
        _extra(screen, r, titulo, oc2, derecha, frac, como, premio, "La directiva no pide nada aquí. Aprovecha.")


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna la siguiente pantalla o None para seguir aquí."""
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if liga is None or mi is None:
            return 'league_screen'
        obj = D.definir_objetivo(estado) or {}
        c = FC.cuentas(estado)
        botones = acciones(estado, c)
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
            pestana = FC.evento_pestana(ev, 'objetivos')
            if pestana:
                return FC.abrir(estado, pestana)
            if (clic and R_AYUDA_META.collidepoint(clic)) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_i):
                estado['objetivos_reglas_abierto'] = reglas = True
            elif clic:
                for clave, (_t, adonde) in botones.items():
                    if rect_boton(_RECTS[clave]).collidepoint(clic):
                        return 'ciudad_screen' if adonde == 'ciudad' else FC.abrir(estado, adonde)

        draw_gradient_bg(screen)
        M.cabecera(screen, "Objetivos", mouse_pos,
                   f"Lo que exige la directiva  ·  {liga.nombre}  ·  Temporada {estado.get('temporada', 1)}", mi, _volver())
        FC.dibujar_pestanas(screen, 'objetivos', mouse_pos)
        _veredicto(screen, estado, liga, mi, c)
        d = M.texto(screen, "Obligatorios", (24, 241), 30, 'titulo', ancla='midleft')
        M.texto(screen, "Te pueden costar el puesto.", (d.right + 14, 241), 17, 'texto', M.GRIS, 'midleft')
        _liga(screen, estado, liga, c)
        _finanzas(screen, estado, c)
        d = M.texto(screen, "Extra", (24, 504), 30, 'titulo', ancla='midleft')
        M.texto(screen, "Solo suben o bajan tu calificación.", (d.right + 14, 504), 17, 'texto', M.GRIS, 'midleft')
        _extras(screen, estado)
        # el rojo, para lo primero que hay que arreglar
        urgente = ('fin' if (c['tope'] and c['masa'] > c['tope']) or c['saldo'] - c['deuda'] < c['minimo']
                   else 'local' if c['jugados'] and c['puesto'] > c['meta'] else None)
        for clave, (t, _adonde) in botones.items():
            rb = rect_boton(_RECTS[clave])
            M.boton(screen, rb, t, rb.collidepoint(mouse_pos), principal=clave == urgente and not reglas, px=18)

        if reglas:      # v4.6.0: reglas del objetivo (antes ocupaban el panel)
            M.ventana(screen, R_REGLAS, "Reglas del objetivo")
            ref = int(obj.get('presupuesto_ref', 0) or 0)
            filas = [(f"Si lo superas: +{int(D.PREMIO['superado'] * 100)}% del presupuesto inicial "
                      f"(+{FC.dinero(ref * D.PREMIO['superado'])})", False),
                     (f"Si lo cumples: +{int(D.PREMIO['cumplido'] * 100)}% (+{FC.dinero(ref * D.PREMIO['cumplido'])})", False),
                     (f"Si fallas: −{abs(int(D.PREMIO['fallado'] * 100))}% (−{FC.dinero(abs(ref * D.PREMIO['fallado']))}) y "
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
