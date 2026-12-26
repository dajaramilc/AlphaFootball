# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Calendario (Pygame)
Mundo de Dirección (cancha verde): a la izquierda manda el próximo partido con los dos escudos grandes,
el estadio real (estadios.nombre) y el camino de la temporada (resultados pasados y próximos cruces con escudos);
a la derecha, la cuadrícula mensual para saltar meses y simular hasta cualquier día futuro.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Optional

import pygame

from alpha_football import calendario as CAL, estadios as EST, simulacion as SIM
from alpha_football.ui import direccion_comun as DC, manga as M, mundo, navegacion, rueda

logger = logging.getLogger(__name__)

MESES_LARGO = ('ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE',
               'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE')
DIAS_CABECERA = ('LUN', 'MAR', 'MIÉ', 'JUE', 'VIE', 'SÁB', 'DOM')

R_PROXIMO = pygame.Rect(24, 66, 404, 268)       # tarjeta heroica del próximo partido
R_CAMINO = pygame.Rect(24, 346, 404, 346)       # camino de la temporada: jugados y lo que viene
R_GRILLA = pygame.Rect(442, 108, 814, 584)      # cuadrícula del mes (termina en y=692 <= 696)
R_SIM_PROX = pygame.Rect(R_PROXIMO.x + 16, R_PROXIMO.bottom - 48, R_PROXIMO.width - 32, 36)
CABECERA_H = 28
COLS, FILAS = 7, 6
MS_PASO_SIM, MS_TRAS_PARTIDO = 500, 1000
R_DIALOGO = pygame.Rect(320, 240, 640, 220)
MOTIVOS_FIN = {'llego': "Simulación terminada", 'temporada': "Terminó la temporada",
               'despido': "La directiva detuvo la simulación", 'bloqueo': "La simulación no pudo seguir"}


def _rects() -> dict:
    return {'volver': pygame.Rect(M.R_VOLVER),
            'prev': pygame.Rect(442, 66, 44, 36), 'next': pygame.Rect(492, 66, 44, 36)}


def rect_celda(i: int) -> pygame.Rect:
    w = R_GRILLA.width // COLS
    h = (R_GRILLA.height - CABECERA_H) // FILAS
    return pygame.Rect(R_GRILLA.x + (i % COLS) * w, R_GRILLA.y + CABECERA_H + (i // COLS) * h, w - 3, h - 3)


def celdas_mes(anio: int, mes: int) -> list:
    """Los 42 días (6 semanas de lunes a domingo) de la cuadrícula de ese mes."""
    primero = date(anio, mes, 1)
    inicio = primero - timedelta(days=primero.weekday())
    return [inicio + timedelta(days=k) for k in range(COLS * FILAS)]


def eventos_por_dia(estado: dict) -> dict:
    out: dict = {}
    for ev in CAL.eventos_user(estado):
        out.setdefault(ev['fecha'], []).append(ev)
    return out


def limites(estado: dict) -> tuple:
    """((año, mes) del inicio de la temporada o del primer partido, (año, mes) del fin o del último partido)."""
    from alpha_football import temporada as T
    fechas = [ev['fecha'] for ev in CAL.eventos_user(estado)]
    h = T.hitos(estado)
    fechas += [h['inicio'], h['fin']]
    return (min(fechas).year, min(fechas).month), (max(fechas).year, max(fechas).month)


def _zona_meses(estado: dict) -> None:
    """La rueda pasa de mes, dentro de la temporada."""
    (a0, m0), (a1, m1) = limites(estado)
    a, m = estado['cal_mes']

    def poner(n):
        estado['cal_mes'] = [a0 + (m0 - 1 + n) // 12, (m0 - 1 + n) % 12 + 1]
    rueda.zona(pygame.Rect(442, 60, 838, 636), (a - a0) * 12 + m - m0, 1, (a1 - a0) * 12 + m1 - m0 + 1, poner, paso=1)


def _mover(estado: dict, paso: int) -> None:
    a, m = estado['cal_mes']
    m += paso
    if m < 1:
        a, m = a - 1, 12
    elif m > 12:
        a, m = a + 1, 1
    lo, hi = limites(estado)
    if lo <= (a, m) <= hi:
        estado['cal_mes'] = [a, m]


def _texto_evento(ev: dict) -> tuple:
    """(línea 1, línea 2, color) de un partido dentro de su celda; el color es el resultado o el tipo."""
    l1 = f"{ev['etiqueta']} {'vs' if ev['local'] else 'en'} {ev['rival']}"
    if ev['jugado']:
        gf, gc = int(ev['gf'] or 0), int(ev['gc'] or 0)
        return l1, f"{gf}-{gc}", 'verde' if gf > gc else 'rojo' if gf < gc else 'blanco'
    return l1, "LOCAL" if ev['local'] else "VISITANTE", 'dorado' if ev['tipo'] == 'copa' else 'azul'


def _salir(estado: dict) -> str:
    estado.pop('cal_mes', None)
    estado.pop('cal_sim', None)
    return 'league_screen'


# ════════════════════════════════════════════════════════════ simulación hasta el día elegido
def rects_dialogo() -> dict:
    return {'si': pygame.Rect(R_DIALOGO.x + 40, R_DIALOGO.bottom - 68, 260, 46),
            'no': pygame.Rect(R_DIALOGO.right - 300, R_DIALOGO.bottom - 68, 260, 46)}


def _dia_en(estado: dict, pos) -> Optional[date]:
    """El día de la cuadrícula que está bajo ese punto (None si no hay ninguno)."""
    a, m = estado['cal_mes']
    return next((d for i, d in enumerate(celdas_mes(a, m)) if rect_celda(i).collidepoint(pos)), None)


def _aviso(estado: dict, texto: str, ms: int = 7000) -> None:
    estado['cal_msg'] = (texto, pygame.time.get_ticks() + ms)


def _empezar(estado: dict, sim: dict) -> None:
    estado['cal_sim'] = {'fase': 'corriendo', 'hasta': sim['hasta'], 'sig': 0,
                         'dias': 0, 'pj': 0, 'g': 0, 'e': 0, 'p': 0}


def texto_resumen(sim: dict, cabecera: str) -> str:
    """'Simulación terminada: 12 días, 2 partidos (1G 1E 0P)'."""
    d, pj = int(sim.get('dias', 0) or 0), int(sim.get('pj', 0) or 0)
    partes = [f"{d} día{'s' if d != 1 else ''}"]
    if pj:
        partes.append(f"{pj} partido{'s' if pj != 1 else ''} "
                      f"({sim.get('g', 0)}G {sim.get('e', 0)}E {sim.get('p', 0)}P)")
    return f"{cabecera}: {', '.join(partes)}"


def _terminar(estado: dict, sim: dict, cabecera: str) -> None:
    estado.pop('cal_sim', None)
    _aviso(estado, texto_resumen(sim, cabecera))


def _paso_sim(estado: dict, sim: dict) -> Optional[str]:
    """Un paso de la simulación, si ya toca. Devuelve la pantalla a la que hay que salir (solo si la
    directiva te despidió por el camino) o None."""
    ahora = pygame.time.get_ticks()
    if ahora < int(sim.get('sig', 0) or 0):
        return None
    r = SIM.paso(estado, date.fromisoformat(sim['hasta']))
    if r['tipo'] == 'dia':
        sim['dias'] = int(sim.get('dias', 0) or 0) + 1
        sim['sig'] = ahora + MS_PASO_SIM
    elif r['tipo'] == 'partido':
        pt = r['partido']
        gf, gc = int(pt.get('gf') or 0), int(pt.get('gc') or 0)
        clave = 'g' if gf > gc else 'p' if gf < gc else 'e'
        sim['pj'], sim[clave] = int(sim.get('pj', 0) or 0) + 1, int(sim.get(clave, 0) or 0) + 1
        sim['ultimo'] = f"{pt['etiqueta']} {'vs' if pt['local'] else 'en'} {str(pt['rival'])[:16]} {gf}-{gc}"
        sim['sig'] = ahora + MS_TRAS_PARTIDO
    else:
        _terminar(estado, sim, MOTIVOS_FIN.get(r.get('motivo'), MOTIVOS_FIN['bloqueo']))
        if r.get('motivo') == 'despido':
            return _salir(estado)
    from alpha_football import dias as DIAS
    hoy = DIAS.hoy(estado)
    estado['cal_mes'] = [hoy.year, hoy.month]
    return None


# ════════════════════════════════════════════════════════════ paneles de Dirección
def _estadio_partido(estado: dict, ev: dict, mi_equipo, rival_club) -> str:
    """Nombre del estadio donde se disputa el partido (el local manda)."""
    anfitrion = mi_equipo if ev.get('local') else rival_club
    if anfitrion is not None:
        try:
            return EST.nombre(estado, anfitrion)
        except Exception as error:
            logger.error(f"No se pudo obtener el nombre del estadio para el calendario: {error}")
    return f"Estadio de {ev.get('rival', 'rival')}"


def _dibujar_proximo(screen: pygame.Surface, estado: dict, hoy: date, eventos: list,
                     proximo: Optional[dict], mouse_pos) -> None:
    """Tarjeta heroica superior izquierda: el próximo partido con escudos grandes y su estadio."""
    mi = estado['mi_equipo']
    DC.hoja(screen, R_PROXIMO, M.PAPEL, banda_top=None)
    cab = pygame.Rect(R_PROXIMO.x, R_PROXIMO.y, R_PROXIMO.width, 44)
    pygame.draw.rect(screen, M.TINTA, cab)

    if proximo is None:
        # Estado sin partidos pendientes: balance final de la temporada
        M.texto(screen, "TEMPORADA CERRADA", (cab.x + 14, cab.centery + 1), 24, 'titulo', DC.ACENTO, 'midleft')
        cancha_fin = pygame.Rect(R_PROXIMO.x + 16, cab.bottom + 14, R_PROXIMO.width - 32, 118)
        DC.cancha_verde(screen, cancha_fin)
        M.insignia(screen, mi, (cancha_fin.centerx, cancha_fin.y + 44), 62)
        pie_fin = pygame.Rect(cancha_fin.x + 4, cancha_fin.bottom - 30, cancha_fin.width - 8, 26)
        pygame.draw.rect(screen, DC.VERDE_OSC, pie_fin)
        M.texto(screen, mi.nombre, pie_fin.center, 15, 'negrita', M.PAPEL, 'center', pie_fin.width - 16, DC.minimo(14))
        jugados = [e for e in eventos if e.get('jugado')]
        g = sum(1 for e in jugados if int(e['gf'] or 0) > int(e['gc'] or 0))
        em = sum(1 for e in jugados if int(e['gf'] or 0) == int(e['gc'] or 0))
        p = len(jugados) - g - em
        M.texto(screen, f"{len(jugados)} partidos · {g}G · {em}E · {p}P",
                (R_PROXIMO.centerx, cancha_fin.bottom + 34), 24, 'titulo', M.TINTA, 'center', R_PROXIMO.width - 28)
        M.texto(screen, "Ya no quedan fechas en esta temporada.",
                (R_PROXIMO.centerx, cancha_fin.bottom + 66), 15, 'texto', DC.VERDE_TINTA, 'center', R_PROXIMO.width - 28, DC.minimo(14))
        return

    # Encabezado: competición + cuenta atrás
    faltan = (proximo['fecha'] - hoy).days
    comp = f"PRÓXIMO · {proximo['etiqueta']}"
    M.texto(screen, comp, (cab.x + 14, cab.centery + 1), 23, 'titulo', M.PAPEL, 'midleft', 240)
    etq_dias = "¡ES HOY!" if faltan <= 0 else ("MAÑANA" if faltan == 1 else f"EN {faltan} DÍAS")
    M.etiqueta(screen, etq_dias, (cab.right - 12, cab.centery), 14,
               M.ROJO if faltan <= 1 else DC.CESPED, 'midright')

    # Escena de cancha con ambos escudos grandes
    rival_nom = proximo['rival']
    rival_club = DC.club_por_nombre(estado, rival_nom)
    local_eq = mi if proximo['local'] else (rival_club or rival_nom)
    visita_eq = (rival_club or rival_nom) if proximo['local'] else mi
    local_nom = mi.nombre if proximo['local'] else rival_nom
    visita_nom = rival_nom if proximo['local'] else mi.nombre

    escena = pygame.Rect(R_PROXIMO.x + 12, cab.bottom + 10, R_PROXIMO.width - 24, 114)
    DC.cancha_verde(screen, escena)
    cx_l, cx_v = escena.x + 92, escena.right - 92
    cy_esc = escena.y + 44
    M.insignia(screen, local_eq, (cx_l, cy_esc), 66)
    M.insignia(screen, visita_eq, (cx_v, cy_esc), 66)
    vs_box = pygame.Rect(escena.centerx - 24, cy_esc - 16, 48, 32)
    pygame.draw.rect(screen, M.TINTA, vs_box)
    pygame.draw.rect(screen, DC.ACENTO, vs_box, 2)
    M.texto(screen, "VS", (vs_box.centerx, vs_box.centery + 1), 22, 'titulo', M.PAPEL, 'center')

    # Nombres de local y visitante sobre banda oscura legible al pie de la cancha
    pie_esc = pygame.Rect(escena.x + 4, escena.bottom - 30, escena.width - 8, 26)
    pygame.draw.rect(screen, DC.VERDE_OSC, pie_esc)
    M.texto(screen, local_nom, (pie_esc.x + 8, pie_esc.centery), 14, 'negrita',
            DC.ACENTO if proximo['local'] else M.PAPEL, 'midleft', pie_esc.width // 2 - 14, DC.minimo(14))
    M.texto(screen, visita_nom, (pie_esc.right - 8, pie_esc.centery), 14, 'negrita',
            DC.ACENTO if not proximo['local'] else M.PAPEL, 'midright', pie_esc.width // 2 - 14, DC.minimo(14))

    # Fecha y estadio real (estadios.nombre)
    y_info = escena.bottom + 14
    estadio_txt = _estadio_partido(estado, proximo, mi, rival_club)
    donde = "En casa" if proximo['local'] else "Visitante"
    M.texto(screen, f"{CAL.texto_fecha(proximo['fecha'])}  ·  {donde}",
            (R_PROXIMO.x + 16, y_info), 15, 'negrita', M.TINTA, 'midleft', R_PROXIMO.width - 32, DC.minimo(14))
    M.texto(screen, f"Estadio: {estadio_txt}", (R_PROXIMO.x + 16, y_info + 22), 15, 'negrita',
            DC.VERDE_TINTA, 'midleft', R_PROXIMO.width - 32, DC.minimo(14))

    # Acción directa: simular hasta el próximo partido (si está en el futuro)
    puede_sim = SIM.puede_simular_hasta(estado, proximo['fecha'])
    M.boton(screen, R_SIM_PROX,
            "SIMULAR HASTA EL PARTIDO" if puede_sim else "DÍA DE PARTIDO: VUELVE AL HUB",
            R_SIM_PROX.collidepoint(mouse_pos), activo=puede_sim, principal=puede_sim, px=16)


def _dibujar_camino(screen: pygame.Surface, estado: dict, eventos: list, proximo: Optional[dict],
                    mouse_pos) -> list:
    """Camino de la temporada: cinta visual de resultados + últimos jugados y próximos partidos con escudos.
    Devuelve [(rect_fila, fecha)] para saltar al mes del partido al hacer clic."""
    DC.hoja(screen, R_CAMINO, M.PAPEL, banda_top=M.TINTA)
    cab = pygame.Rect(R_CAMINO.x, R_CAMINO.y + 4, R_CAMINO.width, 38)
    pygame.draw.rect(screen, DC.HOJA_SUAVE, cab)
    pygame.draw.line(screen, M.TINTA, (cab.x, cab.bottom), (cab.right, cab.bottom), 2)
    M.texto(screen, "Camino de la temporada", (cab.x + 14, cab.centery), 22, 'titulo', M.TINTA, 'midleft', 235)

    jugados = [e for e in eventos if e.get('jugado')]
    g = sum(1 for e in jugados if int(e['gf'] or 0) > int(e['gc'] or 0))
    em = sum(1 for e in jugados if int(e['gf'] or 0) == int(e['gc'] or 0))
    p = len(jugados) - g - em
    M.texto(screen, f"{g}G · {em}E · {p}P" if jugados else f"{len(eventos)} partidos",
            (cab.right - 12, cab.centery), 15, 'negrita', DC.VERDE_TINTA, 'midright')

    # Cinta visual de toda la temporada (cada partido = un bloque en el camino)
    cinta = pygame.Rect(R_CAMINO.x + 14, cab.bottom + 10, R_CAMINO.width - 28, 16)
    if eventos:
        n_ev = len(eventos)
        paso = cinta.width / n_ev
        for idx, ev in enumerate(eventos):
            bx = round(cinta.x + idx * paso)
            bw = max(4, round(paso) - 2)
            r_b = pygame.Rect(bx, cinta.y, bw, cinta.height)
            if ev.get('jugado'):
                gf, gc = int(ev['gf'] or 0), int(ev['gc'] or 0)
                col_b = DC.CESPED if gf > gc else (M.ROJO if gf < gc else M.GRIS)
            elif proximo is not None and ev['clave'] == proximo['clave']:
                col_b = M.TINTA
            else:
                col_b = DC.LINEA_SUAVE
            pygame.draw.rect(screen, col_b, r_b)
            if proximo is not None and ev['clave'] == proximo['clave']:
                pygame.draw.rect(screen, DC.ACENTO, r_b, 2)
    else:
        pygame.draw.rect(screen, DC.HOJA_SUAVE, cinta)

    # Lista combinada: últimos 2 jugados + próximos 4 (6 filas en total)
    pendientes = [e for e in eventos if not e.get('jugado')]
    ultimos = jugados[-2:]
    siguientes = pendientes[:6 - len(ultimos)]
    muestra = ultimos + siguientes
    clics_camino = []
    if not muestra:
        M.texto(screen, "Sin partidos programados.", (R_CAMINO.centerx, R_CAMINO.centery + 24),
                17, 'negrita', DC.VERDE_TINTA, 'center')
        return clics_camino

    y0 = cinta.bottom + 12
    alto_f = 42
    for i, ev in enumerate(muestra):
        rf = pygame.Rect(R_CAMINO.x + 10, y0 + i * (alto_f + 3), R_CAMINO.width - 20, alto_f)
        es_prox = proximo is not None and ev['clave'] == proximo['clave']
        encima = rf.collidepoint(mouse_pos)
        fondo_f = M.TINTA if es_prox else (DC.HOJA_SUAVE if encima else (M.PAPEL if i % 2 == 0 else (246, 250, 247)))
        pygame.draw.rect(screen, fondo_f, rf)
        pygame.draw.rect(screen, DC.ACENTO if es_prox else DC.LINEA_SUAVE, rf, 2 if es_prox else 1)
        color = M.PAPEL if es_prox else M.TINTA
        segundo = DC.TIZA if es_prox else DC.VERDE_TINTA
        clics_camino.append((rf, ev['fecha']))

        # Escudo del rival al lado de su nombre
        rival_club = DC.club_por_nombre(estado, ev['rival'])
        M.insignia(screen, rival_club or ev['rival'], (rf.x + 20, rf.centery), 28)
        M.texto(screen, ev['rival'], (rf.x + 40, rf.y + 13), 16, 'negrita', color, 'midleft', rf.width - 144, DC.minimo(14))
        sub = f"{CAL.texto_fecha(ev['fecha'], False)} · {ev['etiqueta']} · {'Casa' if ev['local'] else 'Fuera'}"
        M.texto(screen, sub, (rf.x + 40, rf.y + 30), 14, 'texto', segundo, 'midleft', rf.width - 144, DC.minimo(14))

        # Marcador si jugado, o etiqueta L/V si pendiente
        if ev.get('jugado'):
            gf, gc = int(ev['gf'] or 0), int(ev['gc'] or 0)
            col_r = DC.CESPED if gf > gc else (M.ROJO if gf < gc else M.GRIS)
            res_txt = f"{gf}-{gc}"
            if M.LECTURA['daltonicos']:
                res_txt = f"{'G' if gf > gc else 'P' if gf < gc else 'E'} {res_txt}"
            pill = pygame.Rect(rf.right - 76, rf.centery - 13, 68, 26)
            pygame.draw.rect(screen, col_r, pill)
            M.texto(screen, res_txt, pill.center, 16, 'titulo', M.PAPEL, 'center', pill.width - 6, 14)
        else:
            pill = pygame.Rect(rf.right - 76, rf.centery - 13, 68, 26)
            pygame.draw.rect(screen, DC.ACENTO if es_prox else (M.TINTA if ev['tipo'] == 'copa' else DC.HOJA_SUAVE), pill)
            if not es_prox and ev['tipo'] != 'copa':
                pygame.draw.rect(screen, M.TINTA, pill, 1)
            col_p = M.TINTA if es_prox or ev['tipo'] != 'copa' else M.PAPEL
            M.texto(screen, "LOCAL" if ev['local'] else "FUERA", pill.center, 14, 'negrita', col_p, 'center', pill.width - 6, DC.minimo(14))
    return clics_camino


def _dibujar_dialogo(screen: pygame.Surface, estado: dict, sim: dict, mouse_pos) -> None:
    navegacion.modal()
    hasta = date.fromisoformat(sim['hasta'])
    M.ventana(screen, R_DIALOGO, f"¿Simular hasta el {CAL.texto_fecha(hasta)}?")
    x, y = R_DIALOGO.x + 28, R_DIALOGO.y + 70
    n = SIM.partidos_hasta(estado, hasta)
    M.texto(screen, f"El segundo entrenador arma el once y dirige {n} partido{'s' if n != 1 else ''}." if n
            else "No juegas antes de ese día: solo pasan los días.", (x, y), 19, 'negrita', ancho=R_DIALOGO.width - 56, minimo=DC.minimo(14))
    M.texto(screen, "Las ofertas quedan en tu bandeja. Una tecla detiene la simulación.", (x, y + 32), 17, 'texto',
            M.GRIS, ancho=R_DIALOGO.width - 56, minimo=DC.minimo(14))
    r = rects_dialogo()
    M.boton(screen, r['si'], "SIMULAR (Enter)", r['si'].collidepoint(mouse_pos), principal=True)
    M.boton(screen, r['no'], "CANCELAR (Esc)", r['no'].collidepoint(mouse_pos))


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        if estado.get('liga') is None or estado.get('mi_equipo') is None:
            return 'league_screen'
        from alpha_football import dias as DIAS
        hoy = DIAS.hoy(estado)
        if not estado.get('cal_mes'):
            estado['cal_mes'] = [hoy.year, hoy.month]
        r = _rects()
        mouse_pos = pygame.mouse.get_pos()
        eventos = CAL.eventos_user(estado)
        proximo = CAL.proximo_evento(estado)
        clics_camino = estado.get('_cal_clics_camino') or []

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'menu'
            sim = estado.get('cal_sim')
            tecla = ev.key if ev.type == pygame.KEYDOWN else None
            clic = ev.pos if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 else None
            if sim and sim.get('fase') == 'confirmar':
                rd = rects_dialogo()
                if tecla in (pygame.K_RETURN, pygame.K_KP_ENTER) or (clic and rd['si'].collidepoint(clic)):
                    _empezar(estado, sim)
                elif tecla in (pygame.K_ESCAPE, pygame.K_BACKSPACE) or (clic and rd['no'].collidepoint(clic)):
                    estado.pop('cal_sim', None)
                continue
            if sim:
                if tecla is not None or clic:
                    _terminar(estado, sim, "Simulación detenida")
                continue
            if ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    return _salir(estado)
                if ev.key == pygame.K_LEFT:
                    _mover(estado, -1)
                elif ev.key == pygame.K_RIGHT:
                    _mover(estado, 1)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if r['volver'].collidepoint(ev.pos):
                    return _salir(estado)
                if r['prev'].collidepoint(ev.pos):
                    _mover(estado, -1)
                elif r['next'].collidepoint(ev.pos):
                    _mover(estado, 1)
                elif proximo is not None and R_SIM_PROX.collidepoint(ev.pos) and SIM.puede_simular_hasta(estado, proximo['fecha']):
                    estado['cal_sim'] = {'fase': 'confirmar', 'hasta': proximo['fecha'].isoformat()}
                else:
                    # Clic en una fila del camino salta al mes de ese partido
                    saltado = next((f for rf, f in clics_camino if rf.collidepoint(ev.pos)), None)
                    if saltado is not None:
                        estado['cal_mes'] = [saltado.year, saltado.month]
                    else:
                        dia = _dia_en(estado, ev.pos)
                        if dia is not None and SIM.puede_simular_hasta(estado, dia):
                            estado['cal_sim'] = {'fase': 'confirmar', 'hasta': dia.isoformat()}

        sim = estado.get('cal_sim')
        if sim and sim.get('fase') == 'corriendo':
            destino = _paso_sim(estado, sim)
            if destino:
                return destino
            hoy = DIAS.hoy(estado)
            sim = estado.get('cal_sim')
            eventos = CAL.eventos_user(estado)
            proximo = CAL.proximo_evento(estado)
        try:
            destino_sim = date.fromisoformat(sim['hasta']) if sim else None
        except Exception as e_sim:
            logger.error(f"Simulación del calendario dañada: {e_sim}")
            estado.pop('cal_sim', None)
            sim, destino_sim = None, None

        a, m = estado['cal_mes']
        DC.cabecera(screen, estado, "Calendario", mouse_pos,
                    f"Hoy: {CAL.texto_fecha(hoy)}  ·  Próximo: {CAL.texto_proximo(estado) or 'Fin de temporada'}",
                    r_volver=r['volver'])

        # Columna izquierda: Próximo partido + Camino de la temporada
        _dibujar_proximo(screen, estado, hoy, eventos, proximo, mouse_pos)
        estado['_cal_clics_camino'] = _dibujar_camino(screen, estado, eventos, proximo, mouse_pos)

        # Barra superior del mes (sobre el fondo verde: letra en mundo.letra('direccion'))
        M.boton(screen, r['prev'], "◀", r['prev'].collidepoint(mouse_pos))
        M.boton(screen, r['next'], "▶", r['next'].collidepoint(mouse_pos))
        d_mes = M.texto(screen, f"{MESES_LARGO[m - 1]} {a}", (548, 84), 34, 'titulo',
                        mundo.letra(DC.SECCION), 'midleft', 260, 22)
        aviso = estado.get('cal_msg')
        texto_av = None
        if sim and sim.get('fase') == 'corriendo':
            ultimo = f" · {sim['ultimo']}" if sim.get('ultimo') else ""
            texto_av = f"Simulando hasta el {CAL.texto_fecha(destino_sim, False)}{ultimo} · tecla detiene"
        elif aviso and pygame.time.get_ticks() < aviso[1]:
            texto_av = str(aviso[0])
        if texto_av:
            M.etiqueta(screen, texto_av, (1256, 84), 15, M.ROJO if sim else M.TINTA, 'midright', 1256 - d_mes.right - 20)
        else:
            M.texto(screen, "Clic en un día futuro para simular hasta ahí.", (1256, 84), 16, 'negrita',
                    DC.TIZA, 'midright', 1256 - d_mes.right - 20, DC.minimo(14))

        # Cuadrícula del mes sobre hoja blanca con sombra dura
        DC.hoja(screen, R_GRILLA, M.PAPEL, banda_top=None)
        por_dia = eventos_por_dia(estado)
        dias_cierre = set(CAL.cierres(CAL.continente(estado), CAL.anio(estado)))
        ancho = R_GRILLA.width // COLS
        pygame.draw.rect(screen, M.TINTA, (R_GRILLA.x, R_GRILLA.y, R_GRILLA.width, CABECERA_H))
        for c, nombre in enumerate(DIAS_CABECERA):
            M.texto(screen, nombre, (R_GRILLA.x + c * ancho + ancho // 2, R_GRILLA.y + CABECERA_H // 2),
                    14, 'negrita', DC.ACENTO if c >= 5 else M.PAPEL, 'center')
        if not sim:
            _zona_meses(estado)
        for i, d in enumerate(celdas_mes(a, m)):
            rc = rect_celda(i)
            navegacion.registrar(rc, principal=d == hoy)
            del_mes = d.month == m
            encima = rc.collidepoint(mouse_pos) and SIM.puede_simular_hasta(estado, d)
            fondo_c = DC.HOJA_SUAVE if encima else ((234, 240, 236) if not del_mes else M.PAPEL)
            pygame.draw.rect(screen, fondo_c, rc)
            pygame.draw.rect(screen, DC.LINEA_SUAVE if del_mes else (210, 220, 214), rc, 1)
            M.texto(screen, d.day, (rc.x + 6, rc.y + 15), 19, 'titulo',
                    M.TINTA if del_mes else M.GRIS, 'midleft')
            y = rc.y + 27
            try:
                from alpha_football import temporada as _T
                if _T.ventana_en(estado, d):
                    pygame.draw.rect(screen, DC.CESPED, (rc.x, rc.y, rc.width, 4))
                if d == _T.fin(estado):
                    M.texto(screen, "FIN TEMP.", (rc.right - 5, rc.y + 14), 14, 'negrita', M.ROJO, 'midright', rc.width - 30, DC.minimo(14))
            except Exception as e_vent:
                logger.error(f"Error al marcar las ventanas en el calendario: {e_vent}")
            if d == hoy:
                M.etiqueta(screen, "HOY", (rc.right - 4, rc.y + 4), 14, M.TINTA, 'topright')
            if d in dias_cierre:
                M.etiqueta(screen, "CIERRE", (rc.x + 4, y), 14, M.ROJO, 'topleft', rc.width - 8)
                y += 22
            for ev in por_dia.get(d, [])[:1 if d in dias_cierre else 2]:
                _l1, l2, col = _texto_evento(ev)
                bloque = pygame.Rect(rc.x + 3, y, rc.width - 6, 30)
                rival = DC.club_por_nombre(estado, ev['rival']) or ev['rival']
                if ev['jugado']:
                    fondo_ev = {'verde': DC.CESPED, 'rojo': M.ROJO}.get(col, M.GRIS)
                    pygame.draw.rect(screen, fondo_ev, bloque)
                    txt_res = l2
                    if M.LECTURA['daltonicos']:
                        txt_res = f"{ {'verde': 'G', 'rojo': 'P'}.get(col, 'E')} {l2}"
                    M.texto(screen, ev['rival'], (bloque.x + 26, bloque.y + 8), 14, 'negrita', M.PAPEL, 'midleft', bloque.width - 30, DC.minimo(14))
                    M.texto(screen, f"{ev['etiqueta']} · {txt_res}", (bloque.x + 26, bloque.y + 22), 14, 'negrita',
                            DC.NOTA if col == 'verde' else M.PAPEL, 'midleft', bloque.width - 30, DC.minimo(14))
                else:
                    pygame.draw.rect(screen, DC.VERDE_OSC if ev['tipo'] == 'copa' else DC.HOJA_SUAVE, bloque)
                    pygame.draw.rect(screen, M.TINTA, bloque, 2 if ev['tipo'] == 'copa' else 1)
                    col_t = M.PAPEL if ev['tipo'] == 'copa' else M.TINTA
                    M.texto(screen, ev['rival'], (bloque.x + 28, bloque.y + 9), 14, 'negrita', col_t, 'midleft', bloque.width - 32, DC.minimo(14))
                    M.texto(screen, f"{ev['etiqueta']} · {'L' if ev['local'] else 'V'}",
                            (bloque.x + 28, bloque.y + 22), 14, 'texto',
                            DC.ACENTO if ev['tipo'] == 'copa' else DC.VERDE_TINTA, 'midleft', bloque.width - 32, DC.minimo(14))
                M.insignia(screen, rival, (bloque.x + 14, bloque.centery), 22)
                y += 31
            if d == hoy:
                pygame.draw.rect(screen, M.TINTA, rc, width=4)
                pygame.draw.rect(screen, DC.ACENTO, rc.inflate(-4, -4), width=2)
            elif d == destino_sim:
                pygame.draw.rect(screen, M.ROJO, rc, width=4)
        if sim and sim.get('fase') == 'confirmar':
            _dibujar_dialogo(screen, estado, sim, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en calendario_screen: {e}", exc_info=True)
        return 'league_screen'
