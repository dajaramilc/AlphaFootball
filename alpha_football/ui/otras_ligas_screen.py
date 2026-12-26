# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla "OTRAS LIGAS" (v2.3.5).

Las ligas de la carrera, todas simuladas en vivo. A la izquierda, país (con su bandera) y división, primero
los tuyos; en el centro, la tabla con zonas, forma y flechas; a la derecha, el líder con su figura, los
goleadores y la última jornada. La tecla C pasa a las copas: Europa, Sudamérica y la Intercontinental.
"""
from __future__ import annotations

from alpha_football.paises import COPAS_DEFECTO, nombre_copa, titulo_copa
from alpha_football.ui import copas, manga as M, navegacion, personajes, torneo as T, trofeos
import logging
from typing import Optional

import pygame

from alpha_football.ui.theme import draw_gradient_bg
from alpha_football.ui.menu import PAISES_DISPONIBLES, TIPOS_LIGA
from alpha_football import paises as _paises

logger = logging.getLogger(__name__)


def ligas_disponibles(estado: dict) -> list:
    """[(etiqueta, liga)] de las 16 ligas (v3.7.0); primero las del país del user."""
    liga_user = estado.get('liga')
    tipo_user = getattr(liga_user, 'tipo', None)
    primeras = estado.get('primera_division') or {}
    segunda = estado.get('segunda_division') or {}
    pais = {p['liga_id']: p['nombre'] for p in PAISES_DISPONIBLES}
    orden = sorted(TIPOS_LIGA, key=lambda t: t != tipo_user)
    res = []
    for tipo in orden:
        for div, mapa in ((1, primeras), (2, segunda)):
            liga = mapa.get(tipo)
            if liga is not None:
                marca = "  (tu liga)" if liga is liga_user else ""
                res.append((f"{pais.get(tipo, tipo)} {div}ª{marca}", liga))
    return res


R_LISTA = pygame.Rect(24, 62, 192, 632)          # división y países
R_PANEL = pygame.Rect(226, 62, 654, 632)         # la tabla
R_LIDER = pygame.Rect(890, 62, 366, 226)         # el primero, con su figura
R_GOLEADORES = pygame.Rect(890, 298, 366, 118)
R_RESULTADOS = pygame.Rect(890, 426, 366, 268)
R_COPA = pygame.Rect(24, 134, 1232, 558)         # la copa elegida
FILA = 42


def rect_division(k: int) -> pygame.Rect:
    """v3.7.0: pestaña 1ª (k=0) / 2ª (k=1) arriba de la lista de países."""
    return pygame.Rect(R_LISTA.x + k * 98, R_LISTA.y, 94, 38)


def rect_pais(i: int) -> pygame.Rect:
    """Fila del país i (12 países)."""
    return pygame.Rect(R_LISTA.x, 108 + i * 49, R_LISTA.width, 46)


def rect_copa(i: int) -> pygame.Rect:
    """v0.4.28.0: la pestaña de cada copa, de lado a lado."""
    return pygame.Rect(24 + i * 414, 60, 404, 66)


def rect_tab_copas() -> pygame.Rect:
    """v3.8.0: pestaña COPAS (Champions y Libertadores) arriba a la derecha."""
    return pygame.Rect(876, 14, 220, 36)


COPAS_OTRAS = ('champions', 'libertadores', 'intercontinental')     # v0.4.26.0: + Intercontinental
R_VOLVER = pygame.Rect(M.R_VOLVER)


def _nombre_copa(tipo: str) -> str:
    from alpha_football import competiciones as CP
    if tipo == 'intercontinental':
        return "Intercontinental" if nombre_copa(tipo) == COPAS_DEFECTO[tipo] else nombre_copa(tipo)
    return CP.NOMBRE_COPA[tipo]


def _texto_intercontinental(estado: dict) -> str:
    """v0.4.26.0: línea corta de la Intercontinental para la lista (última edición o la próxima final)."""
    from alpha_football import intercontinental as INT, calendario as CAL
    reg = (estado.get('datos_carrera') or {}).get('intercontinental') or {}
    if reg.get('jugado') and reg.get('campeon'):
        return f"Campeón {reg.get('anio')}: {reg['campeon']}"
    f = INT.fecha(estado) if reg.get('anio') else None
    return f"Final: {CAL.texto_fecha(f, False)}" if f else "Se juega en diciembre"


def _premio(monto: int) -> str:
    return f"${monto // 1_000_000} M"


def _render_intercontinental(screen, estado: dict, r: pygame.Rect) -> None:
    """La gran final: el cartel si ya hay finalistas (o el resultado) y, si no, quiénes siguen vivos. Al lado, el palmarés."""
    from alpha_football import competiciones as CP, intercontinental as INT, calendario as CAL, temporadas
    from alpha_football.ui import cuadro_copa
    reg = (estado.get('datos_carrera') or {}).get('intercontinental') or {}
    palmares = pygame.Rect(r.right - 300, r.y, 300, r.height)
    escena = pygame.Rect(r.x, r.y, palmares.x - 10 - r.x, r.height)
    lib, ucl = nombre_copa('libertadores'), nombre_copa('champions')
    vigente = reg.get('anio') and (not reg.get('jugado') or reg['anio'] >= temporadas.anio(estado, 'sudamerica'))
    if vigente:
        f = INT.fecha(estado)
        pen = reg.get('penales') if reg.get('jugado') and isinstance(reg.get('penales'), dict) else None
        cuadro_copa.cartel(
            screen, escena, estado, 'intercontinental', reg['local'], reg['visitante'],
            (f"Campeón de la {lib}", f"Campeón de la {ucl}"),
            (int(reg.get('gl', 0) or 0), int(reg.get('gv', 0) or 0)) if reg.get('jugado') else None,
            (pen['a'], pen['b']) if pen else None, reg.get('campeon') if reg.get('jugado') else None,
            CAL.texto_fecha(f) if f else "Fecha por definir",
            f"Campeón: {_premio(INT.PREMIO_CAMPEON)}  ·  Finalista: {_premio(INT.PREMIO_FINALISTA)}"
            + ("" if reg.get('jugado') else "  ·  Un solo partido; si empatan, prórroga y penales"),
            f"Gran final {reg['anio']}")
    else:
        user = getattr(estado.get('mi_equipo'), 'nombre', '')
        w = (escena.width - 10) // 2
        europa = INT._campeon_champions(estado)
        ya = (((estado.get('datos_carrera') or {}).get('mundo') or {}).get('campeones') or {}).get('champions')
        alto = escena.height - 48
        cuadro_copa.vivos(screen, (escena.x, escena.y, w, alto), estado, 'libertadores', user, lib,
                          "Su campeón juega la gran final")
        nota = f"Por Europa iría {europa}, el último campeón" if ya else "Por Europa va el último campeón"
        if not ya and europa in cuadro_copa.en_carrera(CP.copa(estado, 'champions')):
            nota = f"Si fuera hoy, por Europa iría {europa}"
        cuadro_copa.vivos(screen, (escena.right - w, escena.y, w, alto), estado, 'champions', user, ucl, nota)
        z = pygame.Rect(escena.x, escena.bottom - 38, escena.width, 38)
        pygame.draw.rect(screen, M.TINTA, z)
        T.t(screen, f"Se juega en diciembre: un partido, {_premio(INT.PREMIO_CAMPEON)} al campeón y {_premio(INT.PREMIO_FINALISTA)} al finalista",
            z.center, 19, 'negrita', M.PAPEL, 'center', z.width - 24)
    _palmares(screen, palmares, estado, reg)


def _palmares(screen, r: pygame.Rect, estado: dict, reg: dict) -> None:
    """Los campeones, del último al primero: año, escudo y a quién le ganaron."""
    historial = [h for h in reg.get('historial') or [] if isinstance(h, dict)][::-1][:7]
    pygame.draw.rect(screen, M.PAPEL, r)
    y = M.titulo_bloque(screen, r, "Palmarés", "", 40)
    if not historial:
        trofeos.trofeo(screen, 'intercontinental', (r.centerx, r.centery - 50), 190)
        M.etiqueta(screen, "Vitrina sin estrenar", (r.centerx, r.centery + 70), 19, ancla='center')
        T.t(screen, "El primero en ganarla", (r.centerx, r.centery + 104), 17, 'texto', M.GRIS, 'center')
        T.t(screen, "estrena esta pared.", (r.centerx, r.centery + 126), 17, 'texto', M.GRIS, 'center')
    h = (r.bottom - y) // 7
    for k, x in enumerate(historial):
        q = pygame.Rect(r.x, y + k * h, r.width, h)
        pygame.draw.rect(screen, (244, 244, 244) if k % 2 else M.PAPEL, q)
        T.escudo(screen, T.club(estado, x.get('campeon', '')), (q.x + 34, q.centery), 46)
        T.t(screen, x.get('anio'), (q.right - 12, q.y + 20), 26, 'titulo', M.TINTA, 'midright')
        T.t(screen, x.get('campeon', ''), (q.x + 64, q.y + 19), 18, 'negrita', M.TINTA, 'midleft', q.width - 122)
        for i, ln in enumerate(M.lineas(_resumen_final(x), q.width - 76, 15, 'texto', 2)):
            T.t(screen, ln, (q.x + 64, q.y + 39 + i * 16), 15, 'texto', M.GRIS, 'midleft')
        pygame.draw.line(screen, M.PISTA, (q.x, q.bottom - 1), (q.right, q.bottom - 1))
    if historial and len(historial) < 6:                            # la pared que falta por llenar
        libre = pygame.Rect(r.x, y + len(historial) * h, r.width, r.bottom - y - len(historial) * h)
        trofeos.trofeo(screen, 'intercontinental', libre.center, min(210, libre.height - 30))
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _resumen_final(h: dict) -> str:
    """«2-1 a Boca Grande» a partir del marcador guardado («Local 2-1 Visitante (4-5 en penales)»)."""
    import re
    m = re.search(r" (\d+)-(\d+) (?=\D)", str(h.get('marcador', '')))
    if not m:
        return f"a {h.get('finalista', '')}"
    a, b = int(m.group(1)), int(m.group(2))
    pen = re.search(r"\((\d+)-(\d+) en penales\)", str(h['marcador']))
    goles = f"{max(a, b)}-{min(a, b)}"
    if pen:
        p = sorted((int(pen.group(1)), int(pen.group(2))), reverse=True)
        goles += f" y {p[0]}-{p[1]} en penales"
    elif 'prórroga' in str(h['marcador']):
        goles += " en la prórroga"
    return f"{goles} a {h.get('finalista', '')}"


def _opcion(screen, r: pygame.Rect, t: str, activo: bool, encima: bool, tipo: str = '', marca: str = '') -> None:
    """Una fila del selector de país (con su bandera y, debajo, `marca`) o una pestaña de división."""
    pygame.draw.rect(screen, M.TINTA if activo else M.TONO if encima else M.PAPEL, r)
    pygame.draw.rect(screen, M.TINTA, r, 2)
    color = M.PAPEL if activo else M.TINTA
    if not tipo:
        M.texto(screen, t, r.center, 19, 'negrita', color, 'center', r.width - 10)
        return
    if activo:
        pygame.draw.rect(screen, M.ROJO, (r.x, r.y, 6, r.height))
    b = pygame.Rect(r.x + 14, r.centery - 14, 42, 28)
    trofeos.bandera(screen, tipo, b)
    if activo:
        pygame.draw.rect(screen, M.PAPEL, b, 2)
    M.texto(screen, t, (b.right + 10, r.centery - (8 if marca else 0)), 18, 'negrita', color, 'midleft', r.right - b.right - 16, 14)
    if marca:
        M.texto(screen, marca, (b.right + 10, r.centery + 11), 14, 'texto', M.GRIS_CLARO if activo else M.GRIS, 'midleft')


def _pestana_copa(screen, estado: dict, i: int, tipo: str, activa: bool, encima: bool, user: str) -> None:
    """La pestaña de una copa: su banda, su trofeo, cómo va y si es la tuya."""
    from alpha_football import competiciones as CP
    r = rect_copa(i)
    reg = (estado.get('datos_carrera') or {}).get('intercontinental') or {}
    if tipo == 'intercontinental':
        tuya = bool(user) and user in (reg.get('local'), reg.get('visitante')) and not reg.get('jugado')
        sub = _texto_intercontinental(estado)
    else:
        c = CP.copa(estado, tipo) or {}
        tuya = CP.tipo_copa_user(estado) == tipo
        sub = f"Campeón: {c['campeon']}" if c.get('campeon') else f"En juego: {c.get('fase_actual', '—')}"
    if activa:
        T.fondo_torneo(screen, r, tipo)
        pygame.draw.rect(screen, M.ROJO, (r.x, r.bottom - 6, r.width, 6))
    else:
        pygame.draw.rect(screen, M.TONO if encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2)
    trofeos.trofeo(screen, tipo, (r.x + 38, r.centery - (2 if activa else 0)), 54, 1 if activa else 0)
    nombre = _nombre_copa(tipo)
    ancho = r.width - 90 - (78 if tuya else 0)
    if activa:
        T.halo_texto(screen, nombre, (r.x + 78, r.y + 22), 30, 'titulo', 'midleft', ancho)
        T.halo_texto(screen, sub, (r.x + 78, r.y + 46), 17, 'negrita', 'midleft', r.width - 92)
    else:
        T.t(screen, nombre, (r.x + 78, r.y + 23), 30, 'titulo', M.TINTA, 'midleft', ancho)
        T.t(screen, sub, (r.x + 78, r.y + 47), 17, 'texto', M.GRIS, 'midleft', r.width - 92)
    if tuya:
        q = pygame.Rect(r.right - 80, r.y + 8, 70, 24)
        pygame.draw.rect(screen, M.PAPEL if activa else M.TINTA, q)
        T.t(screen, "Tu copa", q.center, 15, 'negrita', M.TINTA if activa else M.PAPEL, 'center')


def _render_copas(screen, estado: dict, mouse_pos, click_pos, teclas: list) -> None:
    """v3.8.0: las copas internacionales: arriba se elige cuál; abajo, su tabla, sus grupos o sus llaves.
    v0.4.26.0: + la Copa Intercontinental (la gran final, los que siguen vivos y el palmarés)."""
    from alpha_football import competiciones as CP
    from alpha_football.ui import copa_screen as S
    sel = estado.get('otras_ligas_copa_sel') if estado.get('otras_ligas_copa_sel') in COPAS_OTRAS else 'champions'
    for k in teclas:
        if k in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
            paso = -1 if k in (pygame.K_UP, pygame.K_LEFT) else 1
            sel = COPAS_OTRAS[(COPAS_OTRAS.index(sel) + paso) % len(COPAS_OTRAS)]
    user = getattr(estado.get('mi_equipo'), 'nombre', '')
    for i, tipo in enumerate(COPAS_OTRAS):
        if click_pos and rect_copa(i).collidepoint(click_pos):
            sel = tipo
    for i, tipo in enumerate(COPAS_OTRAS):
        _pestana_copa(screen, estado, i, tipo, tipo == sel, rect_copa(i).collidepoint(mouse_pos), user)
    estado['otras_ligas_copa_sel'] = sel
    if sel == 'intercontinental':
        from alpha_football import intercontinental as INT
        reg = (estado.get('datos_carrera') or {}).get('intercontinental') or {}
        clave = ('int', user, str(INT.fecha(estado)), reg.get('anio'), reg.get('jugado'), len(reg.get('historial') or []),
                 tuple(T.version_copa(CP.copa(estado, x)) for x in ('champions', 'libertadores')))
        T.lienzo(screen, clave, R_COPA, lambda s, r: _render_intercontinental(s, estado, r))
        return
    c = CP.copa(estado, sel)
    if not c:
        M.vacio(screen, R_COPA, 'copa', "Las bolillas siguen en la urna.", "La copa todavía no se sorteó.")
        return
    T.lienzo(screen, ('otras_copa', user, T.version_copa(c)), R_COPA,
             lambda s, r: S.dibujar_resumen_copa(s, r, c, user, False, estado))


# ════════════════════════════════════════════════════════════ la liga elegida

def _render_tabla(screen, estado: dict, liga, r: pygame.Rect) -> None:
    """La tabla: cabecera con el nombre, filas grandes y la leyenda de las zonas."""
    tipo, division = getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1
    cab = pygame.Rect(r.x, r.y, r.width, 62)
    T.fondo_torneo(screen, cab, 'liga')
    trofeos.trofeo(screen, copas.de_liga(liga), (cab.x + 34, cab.centery), 56, 1)
    j, n = T.ultima_jornada(liga), getattr(liga, 'num_jornadas', '?')
    d = T.halo_texto(screen, "Terminada" if T.liga_cerrada(liga) else f"Jornada {j} de {n}", (cab.right - 14, cab.centery), 18,
                     'negrita', 'midright', 170)
    T.halo_texto(screen, _paises.nombre_liga(tipo, division) or getattr(liga, 'nombre', ''), (cab.x + 70, cab.centery + 1), 36, 'titulo',
                 'midleft', d.x - cab.x - 88)
    filas = T.filas_liga(estado, liga, con_dt=True)
    z = T.zonas_liga(liga)
    alto = min(FILA, (r.height - 62 - 24 - 28) // max(1, len(filas)))
    cortes = ((z['arriba'],) if z['arriba'] else ()) + ((len(filas) - z['abajo'],) if z['abajo'] else ())
    y = T.tabla(screen, (r.x, cab.bottom, r.width, 0), filas, T.COLS_GRANDE, alto, 24, True, cortes)
    T.leyenda(screen, r.x + 10, (y + r.bottom) // 2, z['leyenda'], r.width - 20)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _render_lider(screen, estado: dict, liga, r: pygame.Rect) -> None:
    """El primero de la tabla con su figura; con la liga terminada, el campeón y su trofeo."""
    equipos = sorted(liga.equipos, key=_clave_tabla, reverse=True)
    eq, cerrada = equipos[0], T.liga_cerrada(liga)
    pygame.draw.rect(screen, M.PAPEL, r)
    M.poligono(screen, [(r.x + 210, r.y), (r.right, r.y), (r.right, r.bottom), (r.x + 130, r.bottom)], M.TONO)
    M.trama(screen, r, [(210, 0), (r.width, 0), (r.width, r.height), (130, r.height)])
    antes = screen.get_clip()
    screen.set_clip(r.clip(antes))
    M.velocidad(screen, r, (r.width - 96, 90), 7, 15)
    T.busto(screen, estado, personajes.figura(eq), eq, r.height - 8, (r.right - 98, r.bottom), equipos=liga.equipos)
    if cerrada:
        trofeos.trofeo(screen, copas.de_liga(liga), (r.right - 46, r.bottom - 58), 100, 3)
    screen.set_clip(antes)
    empezo = T.ultima_jornada(liga) > 0
    M.etiqueta(screen, "Campeón" if cerrada else "Líder" if empezo else "Primero por orden de lista", (r.x + 12, r.y + 12), 17, ancho=200)
    T.escudo(screen, eq, (r.x + 46, r.y + 82), 68)
    ls, px = M.lineas_que_caben(eq.nombre, 172, 32, 'titulo', 2, 20)
    y = r.y + 136
    for ln in ls:
        w = min(178, M.fuente(px, 'titulo').size(ln)[0])
        pygame.draw.rect(screen, M.PAPEL, (r.x + 8, y - px // 2, w + 10, px))
        T.t(screen, ln, (r.x + 13, y + 2), px, 'titulo', M.TINTA, 'midleft', 176)
        y += px
    ventaja = eq.puntos - equipos[1].puntos if len(equipos) > 1 else 0
    texto = f"{eq.puntos} puntos" + (f", {ventaja} más que el 2º" if ventaja else ", empatado arriba") if empezo else "Aún no rueda la pelota"
    texto, p = M.caber(texto, 200, 17, 'negrita', 14)
    pygame.draw.rect(screen, M.TINTA, (r.x + 8, r.bottom - 34, M.fuente(p, 'negrita').size(texto)[0] + 14, 26))
    T.t(screen, texto, (r.x + 15, r.bottom - 21), p, 'negrita', M.PAPEL, 'midleft')
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _render_goleadores(screen, estado: dict, liga, r: pygame.Rect) -> None:
    pygame.draw.rect(screen, M.TINTA, r)
    top = T.goleadores(liga, 3)
    if not top:
        T.t(screen, "Goleador", (r.x + 16, r.y + 28), 30, 'titulo', M.PAPEL, 'midleft')
        T.t(screen, "Nadie la ha metido todavía.", (r.x + 16, r.y + 62), 18, 'texto', M.GRIS_CLARO, 'midleft', r.width - 32)
        return
    j, eq, goles = top[0]
    caja = pygame.Rect(r.x + 4, r.y + 4, 104, r.height - 8)
    pygame.draw.rect(screen, M.PAPEL, caja)
    M.trama(screen, caja)
    antes = screen.get_clip()
    screen.set_clip(caja.clip(antes))
    T.busto(screen, estado, j, eq, 116, (caja.centerx, caja.bottom + 8), equipos=liga.equipos)
    screen.set_clip(antes)
    x = caja.right + 12
    n = T.t(screen, goles, (r.right - 14, r.y + 32), 50, 'titulo', M.PAPEL, 'midright')
    T.t(screen, "Goleador", (x, r.y + 16), 15, 'negrita', M.GRIS_CLARO, 'midleft')
    T.t(screen, j.nombre_completo, (x, r.y + 35), 20, 'negrita', M.PAPEL, 'midleft', n.x - x - 8)
    T.t(screen, eq.nombre, (x, r.y + 54), 15, 'texto', M.GRIS_CLARO, 'midleft', n.x - x - 8)
    pygame.draw.line(screen, M.GRIS, (x, r.y + 68), (r.right - 12, r.y + 68))
    for i, (j2, eq2, g2) in enumerate(top[1:]):
        yc = r.y + 82 + i * 21
        T.escudo(screen, eq2, (x + 9, yc), 19)
        T.t(screen, j2.nombre_completo, (x + 24, yc), 16, 'texto', M.PAPEL, 'midleft', r.right - 60 - x)
        T.t(screen, g2, (r.right - 14, yc), 18, 'negrita', M.PAPEL, 'midright')


def _render_resultados(screen, estado: dict, liga, r: pygame.Rect) -> None:
    """Los marcadores de la última jornada jugada (o los de la primera, si aún no arranca)."""
    pygame.draw.rect(screen, M.PAPEL, r)
    j, mi = T.ultima_jornada(liga), estado.get('mi_equipo')
    y = M.titulo_bloque(screen, r, f"Jornada {j}" if j else "Jornada 1", "" if j else "Por jugar", 34)
    ps = [p for p in getattr(liga, 'calendario', []) or [] if p.jornada == (j or 1)]
    if not ps:
        M.vacio(screen, (r.x, y, r.width, r.bottom - y), 'balon', "Todavía no se jugó nada")
    por_id = {e.id: e for e in liga.equipos}
    h = (r.bottom - y - 2) // max(6, len(ps))
    for k, p in enumerate(ps):
        q = pygame.Rect(r.x, y + k * h, r.width, h)
        mio = mi is not None and mi.id in (p.local_id, p.visitante_id)
        pygame.draw.rect(screen, M.TINTA if mio else (244, 244, 244) if k % 2 else M.PAPEL, q)
        a, b = (int(p.goles_local or 0), int(p.goles_visitante or 0)) if p.jugado else (0, 0)
        caja = T.caja_goles(screen, q.center, f"{a} - {b}" if p.jugado else "VS", 23, p.jugado, mio)
        for eid, d, gano in ((p.local_id, 1, a > b), (p.visitante_id, -1, b > a)):
            eq = por_id.get(eid)
            x = q.x + 20 if d > 0 else q.right - 20
            T.escudo(screen, eq, (x, q.centery), 28)
            T.nombre_en_lineas(screen, getattr(eq, 'nombre', '?'), x + d * 17, q.centery, caja.x - 3 - q.x - 37, 16, M.PAPEL if mio else M.TINTA,
                               'negrita' if gano or not p.jugado else 'texto', 2, 'midleft' if d > 0 else 'midright')
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)


def _tipos_en_orden(ligas: list) -> list:
    orden = []
    for _e, l in ligas:
        t = getattr(l, 'tipo', None)
        if t not in orden:
            orden.append(t)
    return orden


def _indice(ligas: list, tipo, division: int) -> int:
    """v3.7.0: índice de (tipo, división) en `ligas`; si esa división no existe, la otra del país."""
    alt = None
    for i, (_e, l) in enumerate(ligas):
        if getattr(l, 'tipo', None) == tipo:
            if (getattr(l, 'division', 1) or 1) == division:
                return i
            alt = i if alt is None else alt
    return alt if alt is not None else 0


def _mover_pais(ligas: list, sel: int, paso: int) -> int:
    tipos = _tipos_en_orden(ligas)
    l = ligas[sel][1]
    t = getattr(l, 'tipo', None)
    i = tipos.index(t) if t in tipos else 0
    return _indice(ligas, tipos[(i + paso) % len(tipos)], getattr(l, 'division', 1) or 1)


def _cambiar_division(ligas: list, sel: int) -> int:
    l = ligas[sel][1]
    return _indice(ligas, getattr(l, 'tipo', None), 2 if (getattr(l, 'division', 1) or 1) == 1 else 1)


def _clave_tabla(eq):
    return (getattr(eq, 'puntos', 0), getattr(eq, 'gf', 0) - getattr(eq, 'gc', 0), getattr(eq, 'gf', 0))


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        ligas = ligas_disponibles(estado)
        if not ligas:
            return "league_screen"
        liga_user = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')

        # Por defecto: la otra división de tu país (lo primero que no es tu liga)
        if 'otras_ligas_sel' not in estado:
            estado['otras_ligas_sel'] = next((i for i, (_e, l) in enumerate(ligas) if l is not liga_user), 0)
        sel = max(0, min(int(estado['otras_ligas_sel']), len(ligas) - 1))

        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        teclas = []
        modo_copas = bool(estado.get('otras_ligas_copas'))
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "menu"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    estado.pop('otras_ligas_sel', None)
                    return "league_screen"
                teclas.append(event.key)
                if event.key == pygame.K_c:                  # v3.8.0: C alterna LIGAS / COPAS
                    modo_copas = not modo_copas
                    continue
                if modo_copas:
                    continue
                # v3.7.0: flechas arriba/abajo cambian de país; izquierda/derecha o Tab, de división.
                if event.key in (pygame.K_UP, pygame.K_DOWN):
                    sel = _mover_pais(ligas, sel, -1 if event.key == pygame.K_UP else 1)
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                    sel = _cambiar_division(ligas, sel)

        # v3.8.0: pestaña COPAS
        if click_pos and rect_tab_copas().collidepoint(click_pos):
            modo_copas = not modo_copas
            click_pos = None
        estado['otras_ligas_copas'] = modo_copas

        draw_gradient_bg(screen)
        r_copas = rect_tab_copas()
        M.cabecera(screen, "Otras ligas", mouse_pos, f"{len(ligas)} ligas en paralelo  ·  C copas", mi_equipo, R_VOLVER,
                   r_copas.x - 12)
        M.boton(screen, r_copas, "VER LIGAS" if modo_copas else "COPAS", r_copas.collidepoint(mouse_pos),
                px=19, registrar=False)
        if modo_copas:
            _render_copas(screen, estado, mouse_pos, click_pos, [k for k in teclas if k != pygame.K_c])
            btn_volver = R_VOLVER
            if click_pos and btn_volver.collidepoint(click_pos):
                estado.pop('otras_ligas_sel', None)
                return "league_screen"
            return None
        # --- División (1ª / 2ª) y país ---
        div_sel = getattr(ligas[sel][1], 'division', 1) or 1
        divisiones = (1, 2) if _paises.tiene_2a(getattr(ligas[sel][1], 'tipo', '')) else (1,)
        for k, div in enumerate(divisiones):
            r = rect_division(k)
            if click_pos and r.collidepoint(click_pos) and div != div_sel:
                sel = _cambiar_division(ligas, sel)
        for i, tipo in enumerate(_tipos_en_orden(ligas)):
            if click_pos and rect_pais(i).collidepoint(click_pos):
                sel = _indice(ligas, tipo, div_sel)
        estado['otras_ligas_sel'] = sel
        liga = ligas[sel][1]
        tipo_sel, div_sel = getattr(liga, 'tipo', None), getattr(liga, 'division', 1) or 1
        for k, div in enumerate((1, 2) if _paises.tiene_2a(tipo_sel or '') else (1,)):
            _opcion(screen, rect_division(k), f"{div}ª", div == div_sel, rect_division(k).collidepoint(mouse_pos))
        tipo_user = getattr(liga_user, 'tipo', None)
        nombres_pais = {p['liga_id']: p['nombre'] for p in PAISES_DISPONIBLES}
        for i, tipo in enumerate(_tipos_en_orden(ligas)):
            r = rect_pais(i)
            _opcion(screen, r, nombres_pais.get(tipo, tipo), tipo == tipo_sel, r.collidepoint(mouse_pos), tipo,
                    "tu país" if tipo == tipo_user else "")

        nombre_l = _paises.nombre_liga(tipo_sel or '', div_sel)
        zona = R_PANEL.union(R_RESULTADOS)

        def pintar(s, _r):
            for r, dibujar in ((R_PANEL, _render_tabla), (R_LIDER, _render_lider), (R_GOLEADORES, _render_goleadores),
                               (R_RESULTADOS, _render_resultados)):
                try:
                    dibujar(s, estado, liga, r.move(-zona.x, -zona.y))
                except Exception as e_d:
                    logger.error(f"Error al dibujar {dibujar.__name__}: {e_d}", exc_info=True)
        T.lienzo(screen, ('liga', nombre_l, T.version_liga(estado, liga), getattr(estado.get('liga'), 'jornada_actual', 0)), zona, pintar)

        btn_volver = R_VOLVER
        if click_pos and btn_volver.collidepoint(click_pos):
            estado.pop('otras_ligas_sel', None)
            return "league_screen"
        return None
    except Exception as e:
        logger.error(f"Error en otras_ligas_screen: {e}", exc_info=True)
        return "league_screen"
