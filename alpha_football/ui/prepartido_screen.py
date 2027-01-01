# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Submenú Pre-Partido (Pygame).

Al pulsar "JUGAR JORNADA", jugar Copa o amistoso, se abre este menú con 3 opciones:
  1. Jugar partido          -> simulación en vivo (match_screen)
  2. Simular instantáneamente-> resuelve el partido al instante y cierra la jornada/copa
  3. Dirección equipo        -> team_screen (formación / táctica / once)
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import revision_once, tacticas_guardadas as TG
from alpha_football.ui import estadio_screen
from alpha_football.ui import manga as M, ventanas_comodidad as VC
from alpha_football.ui import navegacion
from alpha_football.ui import partido_aparte as PA
from alpha_football.ui.foco import marcar

logger = logging.getLogger(__name__)

SCREEN_W = M.ANCHO


def _ctx_con_plan(local, visitante, user_eq, ambiente, estado=None):
    """El rival sale con el mismo plan que en vivo (y que cuenta la previa). None si no se pudo armar."""
    try:
        from alpha_football import ordenes
        from alpha_football.engine import _once_titular
        from alpha_football.partido_ctx import nuevo_estado
        ctx = nuevo_estado(local, visitante, _once_titular(local), _once_titular(visitante))
        ctx.ambiente = ambiente
        if estado is not None:
            from alpha_football import charla
            charla.aplicar_previa(estado, ctx)
        ordenes.preparar(ctx, local, visitante, 'l' if getattr(user_eq, 'id', None) == local.id else 'v')
        return ctx
    except Exception as e:
        logger.error(f"El rival se simula sin plan propio: {e}")
        return None


def _simular_instantaneo(estado: dict, local: any, visitante: any) -> None:
    """Resuelve el partido al instante de forma segura y consistente según el match_mode."""
    try:
        # v0.8.4: `or 'liga'` — nueva carrera deja match_mode=None y el default de .get no aplica.
        match_mode = estado.get('match_mode') or 'liga'
        mi_equipo = estado.get('mi_equipo')
        from alpha_football.engine import simular_partido
        
        # Simular el partido usando el motor (v2.5.0: el user con su mentalidad, el rival con IA)
        from alpha_football.ui.match_screen import _ments
        user_eq = (estado.get('amis_mio') or local) if match_mode == 'amistoso' else mi_equipo
        torneo = (PA.info(estado) or {}).get('t')
        # v3.1.0: el físico del user se cierra en vestuario (y el amistoso no gasta nada)
        from alpha_football.engine import _once_titular
        from alpha_football.models import asegurar_ids_unicos
        if user_eq is not None:
            asegurar_ids_unicos(user_eq)
        minutos_user = {j.id: 90 for j in _once_titular(user_eq)} if user_eq is not None else {}
        from alpha_football import prensa as _prensa    # v0.4.23.0: tono agresivo de la prensa (nunca lanza)
        from alpha_football import ambiente as _amb
        ambiente = _amb.para_partido(estado, local, visitante, match_mode)
        from alpha_football.torneo_libre import cancha
        ctx_plan = _ctx_con_plan(local, visitante, user_eq, ambiente, estado)
        from alpha_football.ui import copa_screen as _copa

        def empata(a, b):
            if match_mode == 'copa':
                return _copa.necesita_penales(estado, a, b)
            return bool(torneo) and PA.necesita_penales(estado, a, b)
        if estado.get('reto_partido'):     # los retos pueden arrancar con el partido empezado
            from alpha_football import retos as _retos
            d_reto = estado['reto_partido']
            res = _retos.simular_partido(d_reto['t'], d_reto['ref'], local, visitante, ctx=ctx_plan)
        else:
            with cancha(torneo):
                res = simular_partido(local, visitante, aplicar_fisico=False, factor_tarjetas=_prensa.factor_tarjetas(estado),
                                      ambiente=ambiente, ctx=ctx_plan, si_empata=empata, **_ments(local, visitante, user_eq))
        gl, gv = res.goles_local, res.goles_visitante
        estado['sim_eventos_procesados'] = list(getattr(res, 'eventos', []) or [])      # el álbum mira aquí por quién entró cada debutante
        # v4.0.0: lo que pasó de verdad (goleadores, notas, minutos, lesiones y rojas del partido)
        from alpha_football.partido_ctx import stats_de_equipo, minutos_por_id, incidencias_de, puestos_por_id
        ctx = res.ctx
        prorroga = ctx is not None and ctx.prorroga
        lado_u = 'l' if user_eq is not None and getattr(user_eq, 'id', None) == local.id else 'v'
        lado_r = 'v' if lado_u == 'l' else 'l'
        if ctx is not None:
            minutos_user = minutos_por_id(ctx, lado_u)
        cierre_fisico = ({'incidencias': incidencias_de(ctx, lado_u, local if lado_u == 'l' else visitante), 'incidencias_rival': incidencias_de(ctx, lado_r, local if lado_r == 'l' else visitante),
                          'minutos_rival': minutos_por_id(ctx, lado_r), 'puestos': puestos_por_id(ctx, lado_u)} if ctx is not None else {})
        # v4.1.0: línea de tiempo (goles, tarjetas, lesiones, cambios) y pantalla post-partido
        from alpha_football.ui import postpartido as PP
        linea = PP.linea_de_tiempo(getattr(res, 'eventos', []), local, visitante)
        estado['prepartido_paso'] = 'resumen'
        estado['prepartido_scroll'] = 0
        goles_ev = [e for e in getattr(res, 'eventos', []) if e.get('tipo') == 'gol']
        if match_mode in ('liga', 'copa'):
            from alpha_football import fantasia
            fantasia.tras_partido(estado, ctx, getattr(res, 'eventos', []), local, visitante, gl, gv)
        
        if match_mode == 'liga':
            liga = estado.get('liga')
            partido = estado.get('partido_actual')
            # Intentar recuperar el partido si no está en el estado
            if not partido and liga:
                jornada = getattr(liga, 'jornada_actual', 1)
                partido = next((p for p in liga.calendario if p.jornada == jornada
                                and (p.local_id == local.id or p.visitante_id == local.id)), None)
            if not liga or not partido or getattr(partido, 'jugado', False):
                logger.warning("_simular_instantaneo: falta liga o partido (o ya jugado), no se cierra jornada")
                return
                
            estado['prepartido_resultado'] = {
                'titulo': f"{getattr(local, 'corto', local.nombre)} {gl} - {gv} {getattr(visitante, 'corto', visitante.nombre)}",
                'goles': [f"{PP.fmt_minuto(e.get('minuto', 0))}  {e.get('detalle', 'Gol')}" for e in sorted(goles_ev, key=lambda x: x.get('minuto', 0))],
                'linea': linea, 'marcador': (gl, gv), 'equipos': (local, visitante),
            }
            
            # Desarrollo de la plantilla del usuario
            user_is_local = (mi_equipo.id == local.id)
            gf = gl if user_is_local else gv
            gc = gv if user_is_local else gl
            rep = []
            try:
                from alpha_football.desarrollo import desarrollar_plantilla_post_partido
                rep = desarrollar_plantilla_post_partido(
                    mi_equipo, gf, gc, stats_partido=stats_de_equipo(ctx, res.notas, lado_u) if ctx else None)
            except Exception as e_dev:
                logger.error(f"Error de desarrollo en sim instantánea de liga: {e_dev}")
            try:  # el rival (IA) también juega: sus goles, partidos y progreso deben contar
                from alpha_football.desarrollo import desarrollar_plantilla_post_partido
                rival = visitante if user_is_local else local
                desarrollar_plantilla_post_partido(
                    rival, gc, gf, stats_partido=stats_de_equipo(ctx, res.notas, lado_r) if ctx else None)
            except Exception as e_dev_r:
                logger.error(f"Error de desarrollo del rival en sim instantánea de liga: {e_dev_r}")
            try:  # v3.1.0: físico, moral, correo del partido del user
                from alpha_football.vestuario import post_partido_user
                post_partido_user(estado, mi_equipo, visitante if user_is_local else local, gf, gc,
                                  rep or [], minutos_user, **cierre_fisico)
            except Exception as e_ves:
                logger.error(f"Error de vestuario en sim instantánea de liga: {e_ves}")
                
            # Cierre de jornada en liga
            from alpha_football.ui.match_screen import finalizar_jornada_liga
            pos_antes = PP.posicion_liga(liga, mi_equipo.id)
            finalizar_jornada_liga(estado, liga, mi_equipo, partido, gl, gv)
            PP.armar_datos(estado, 'liga', local, visitante, gl, gv, ctx, res.notas, res.eventos, pos_antes=pos_antes)
            
        elif match_mode == 'copa':
            # v3.8.0: el partido de copa (partido_copa_dict) se registra en el motor de competiciones.
            penales_str = None
            secuencia, cobradores_l, cobradores_v = [], [], []
            if _copa.necesita_penales(estado, gl, gv):
                # Tanda simulada por atributos (final única empatada o global empatado)
                from alpha_football.engine import tanda_penales_jugadores
                from alpha_football.ui.match_screen import once_penales
                cobradores_l = once_penales(local, ctx)
                cobradores_v = once_penales(visitante, ctx)
                _gana_local, penales_str, secuencia = tanda_penales_jugadores(cobradores_l, cobradores_v)
            # Desarrollo de AMBOS equipos sin tocar las estadísticas de liga + stats de copa
            rep_l = _copa.desarrollo_copa(local, gl, gv,
                                          stats_partido=stats_de_equipo(ctx, res.notas, 'l') if ctx else None)
            rep_v = _copa.desarrollo_copa(visitante, gv, gl,
                                          stats_partido=stats_de_equipo(ctx, res.notas, 'v') if ctx else None)
            _copa.registrar_stats_copa(estado, getattr(local, 'nombre', ''), gv, rep_l)
            _copa.registrar_stats_copa(estado, getattr(visitante, 'nombre', ''), gl, rep_v)
            pen_user = None
            if penales_str:
                pl, pv = _copa._marcador_a_tupla(penales_str) or (0, 0)
                pen_user = (pl, pv) if mi_equipo.id == local.id else (pv, pl)
                cierre_fisico['penales'] = pen_user
            _copa.registrar_resultado_copa(estado, gl, gv, pen_user, prorroga)
            try:  # v3.1.0: físico, moral, correo del partido del user
                from alpha_football.vestuario import post_partido_user
                user_is_local = mi_equipo.id == local.id
                post_partido_user(estado, mi_equipo, visitante if user_is_local else local,
                                  gl if user_is_local else gv, gv if user_is_local else gl,
                                  (rep_l if user_is_local else rep_v) or [], minutos_user, **cierre_fisico)
            except Exception as e_ves:
                logger.error(f"Error de vestuario en sim instantánea de copa: {e_ves}")
            try:  # v0.4.11.0: resto del descanso hasta la jornada siguiente y choques del calendario
                from alpha_football import calendario as _cal_copa
                _cal_copa.tras_partido_copa_user(estado)
            except Exception as e_cal:
                logger.error(f"Error con el calendario tras la copa: {e_cal}")

            # v0.8.7: si hubo penales, agregamos la secuencia y los cobradores
            # para que la UI de resultado los muestre ronda a ronda.
            penales_payload = None
            if penales_str:
                penales_payload = {
                    'marcador': penales_str,
                    'secuencia': secuencia or [],
                    'cobrador_l': [getattr(j, 'apellido', '?') for j in cobradores_l[:len(secuencia)]],
                    'cobrador_v': [getattr(j, 'apellido', '?') for j in cobradores_v[:len(secuencia)]],
                }
            estado['prepartido_resultado'] = {
                'titulo': f"{local.corto} {gl} - {gv} {visitante.corto}" + (f" ({penales_str} PEN)" if penales_str else " (prórroga)" if prorroga else ""),
                'goles': [f"{PP.fmt_minuto(e.get('minuto', 0))}  {e.get('detalle', 'Gol')}" for e in sorted(goles_ev, key=lambda x: x.get('minuto', 0))],
                'penales': penales_payload,
                'linea': linea, 'marcador': (gl, gv), 'equipos': (local, visitante),
            }
            PP.armar_datos(estado, 'copa', local, visitante, gl, gv, ctx, res.notas, res.eventos, penales=penales_str)
            
            # Limpiar variables temporales de copa
            estado.pop('partido_copa_dict', None)
            estado.pop('partido_copa_bracket_fase', None)
            
        elif match_mode == 'amistoso':
            # Amistoso no tiene consecuencias de liga/copa ni desarrollo de plantilla. El torneo solo anota.
            pen = None
            if torneo:
                pen = PA.anotar_vivo(estado, gl, gv, ctx, None)
            estado['prepartido_resultado'] = {
                'titulo': f"{local.corto} {gl} - {gv} {visitante.corto}" + (f" ({pen} PEN)" if pen else " (prórroga)" if prorroga else ""),
                'goles': [f"{PP.fmt_minuto(e.get('minuto', 0))}  {e.get('detalle', 'Gol')}" for e in sorted(goles_ev, key=lambda x: x.get('minuto', 0))],
                'linea': linea, 'marcador': (gl, gv), 'equipos': (local, visitante),
            }
            PP.armar_datos(estado, 'amistoso', local, visitante, gl, gv, ctx, res.notas, res.eventos, penales=pen)
            
    except Exception as e:
        logger.error(f"Error en simulación instantánea general: {e}")
    finally:
        estado.pop('sim_eventos_procesados', None)      # que no se cuelen en el próximo partido en vivo


def botones_menu(dir_hab: bool = True, rival_disponible: bool = True) -> list:
    """v3.6.0: botones numerados del prepartido como (texto, rect), en orden de foco de teclado."""
    x, w = 846, 414
    return [
        ("1. Jugar partido", pygame.Rect(x, 416, w, 68)),
        ("2. Simular al instante", pygame.Rect(x, 490, w, 46)),
        ("3. Dirección de equipo" if dir_hab else "3. Dirección (bloqueada)", pygame.Rect(x, 542, w, 46)),
        ("4. Once rival" if rival_disponible else "4. Sin rival", pygame.Rect(x, 642, 250, 42)),
        ("Volver", pygame.Rect(x + 260, 642, w - 260, 42)),
    ]


def rects_tacticas() -> list:
    """Las tres tácticas guardadas (teclas 5, 6 y 7)."""
    return [pygame.Rect(846 + i * 140, 594, 134, 42) for i in range(TG.TOTAL)]


ORDEN_FOCO = (0, 1, 2, 5, 6, 7, 3, 4)          # de arriba abajo: las tácticas van entre Dirección y el rival


def _aviso(estado: dict, texto: str) -> None:
    estado['prepartido_aviso'] = (texto, pygame.time.get_ticks() + 5000)


def _aplicar_tactica(estado: dict, n: int) -> None:
    avisos = TG.aplicar(estado, n)
    if avisos is None:
        return
    nombre = TG.listar(estado)[n]['nombre']
    _aviso(estado, f"Puesta «{nombre}»" + (": " + " · ".join(avisos) if avisos else ". A sufrir con estilo."))
    estado.pop('revision_ok', None)


def _cerrar_revision(estado: dict, controlado, teclas: list, click_pos) -> Optional[str]:
    """Atiende la ventana de revisión. Devuelve la acción a seguir ('jugar' / 'sim') si se eligió jugar así."""
    accion = estado['revision_once']
    rects = VC.rects_revision(len(revision_once.revisar(controlado)))
    elegido = next((c for c, r in rects.items() if click_pos and r.collidepoint(click_pos)), None)
    for ev in teclas:
        if ev.key == pygame.K_ESCAPE:
            elegido = 'volver'
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            elegido = 'arreglar'
    if elegido is None:
        return None
    estado.pop('revision_once', None)
    if elegido == 'arreglar':
        cambios = revision_once.arreglar(controlado)
        hechos = [f"{entra.apellido} por {sale.apellido}" for sale, entra in cambios if entra is not None]
        _aviso(estado, "Entra " + ", ".join(hechos) if hechos else "No hay relevo para nadie: a rezar")
        estado['revision_ok'] = revision_once.firma(controlado)
    elif elegido == 'jugar':
        estado['revision_ok'] = revision_once.firma(controlado)
        return accion
    return None


def texto_lado_flojo(rival) -> str:
    """'Su lado flojo: la izquierda (Fulano, 68)' con el once y la formación del rival ('' si no hay)."""
    from alpha_football.duelos import lado_flojo
    from alpha_football.engine import _once_titular
    if rival is None:
        return ""
    formacion = getattr(getattr(rival, 'alineacion_activa', None), 'formacion', None) or '4-3-3'
    res = lado_flojo(_once_titular(rival), formacion)
    return f"Su lado flojo: {res[0]} ({res[1].apellido}, {res[1].overall})" if res else ""


MAX_LINEAS_PREVIA = 4


def lineas_previa(estado: dict, local, visitante, rival, match_mode: str) -> list:
    """[(texto, color)] del bloque bajo los botones: enemigo, árbitro, clima y lado flojo del rival."""
    from alpha_football import ambiente
    amb = ambiente.para_partido(estado, local, visitante, match_mode)
    lineas = []
    if amb.enemigo:
        lineas.append((f"ENEMIGO: más tarjetas y la moral va al doble.", 'rojo'))
    if amb.arbitro:
        lineas.append((amb.linea_arbitro(), 'blanco'))
    if amb.linea_clima():
        lineas.append((amb.linea_clima(), 'azul'))
    flojo = texto_lado_flojo(rival)
    if flojo:
        lineas.append((flojo, 'dorado'))
    return lineas[:MAX_LINEAS_PREVIA]


def previa_tactica(estado: dict, local, visitante, lado_user: str, match_mode: str) -> dict:
    """Lo que espera el cuerpo técnico, con el mismo ambiente y el mismo plan del partido: {'esperamos': [frases],
    'podria': [lo que podría hacerles daño], 'cuidar': [lo que podría ahorrarnos sustos]}. Es una apuesta: nunca se
    afirma que algo les hace daño."""
    from alpha_football import ambiente, ciudad, ordenes
    amb = ambiente.para_partido(estado, local, visitante, match_mode)
    datos = ordenes.previa(local, visitante, lado_user, amb, ciudad.nivel_analisis(estado))
    vispera = amb.linea_vispera()
    mio = local if lado_user == 'l' else visitante
    plan = ordenes.plan(mio, mio.estilo_dt)
    res = {'esperamos': datos['lectura'][:3] + ([vispera] if vispera else []), 'podria': [], 'cuidar': []}
    for consejo, frase in list(zip(datos['consejos'], datos['puede_doler']))[:2]:
        k, valor = next(iter(consejo['cambio'].items()))
        prudente = (k in ('marca', 'entradas') or (k == 'sin_balon' and valor)
                    or (k in ('linea', 'presion', 'contra') and valor < plan[k]))
        res['cuidar' if prudente else 'podria'].append(frase)
    return res


# v3.9.0: rects expuestos (ayuda H)
R_CARTEL = pygame.Rect(20, 14, 1240, 390)
R_PREVIA = pygame.Rect(20, 416, 814, 268)
R_ESTADIO = pygame.Rect(R_PREVIA.x + 14, R_PREVIA.bottom - 44, 220, 36)
R_ESPERAMOS = pygame.Rect(R_PREVIA.x + 416, R_PREVIA.y + 82, R_PREVIA.width - 430, R_PREVIA.height - 90)


def rects_resultado(con_penales: bool) -> dict:
    """Marcador, línea de tiempo, viñeta o penales y CONTINUAR del resultado instantáneo."""
    d = {'marcador': pygame.Rect(20, 14, 1240, 150), 'goles': pygame.Rect(20, 176, 760, 460),
         'continuar': pygame.Rect(980, 646, 280, 46)}
    d['penales' if con_penales else 'vineta'] = pygame.Rect(792, 176, 468, 460)
    return d


LINEAS_VISIBLES = 12          # filas de la línea de tiempo


def _marca_penal(screen, cx: int, cy: int, mete: bool) -> None:
    """Punto negro = gol, cruz roja = falla."""
    if mete:
        pygame.draw.circle(screen, M.TINTA, (cx, cy), 8)
    else:
        pygame.draw.line(screen, M.ROJO, (cx - 6, cy - 6), (cx + 6, cy + 6), 4)
        pygame.draw.line(screen, M.ROJO, (cx - 6, cy + 6), (cx + 6, cy - 6), 4)


def _dibujar_linea(screen: pygame.Surface, rect: pygame.Rect, linea: list, scroll: int, poner=None) -> None:
    """v4.1.0: línea de tiempo del partido: minuto al centro, local a la izquierda, visitante a la derecha."""
    from alpha_football.ui import postpartido as PP
    M.vineta(screen, rect)
    M.texto(screen, "Cómo fue", (rect.x + 18, rect.y + 28), 32, 'titulo', ancla='midleft')
    if not linea:
        M.texto(screen, "Ni goles ni líos. Los porteros durmieron bien.", (rect.x + 18, rect.y + 70), 20, 'texto', M.GRIS, 'midleft')
        return
    alto, visibles = 33, LINEAS_VISIBLES
    scroll = min(scroll, max(0, len(linea) - visibles))
    y, cx = rect.y + 52, rect.centerx
    ancho = rect.width // 2 - 90
    pygame.draw.line(screen, M.PISTA, (cx, y), (cx, y + min(visibles, len(linea)) * alto), 3)
    for x in linea[scroll:scroll + visibles]:
        cy = y + alto // 2
        gol = x['tipo'] == 'gol'
        q = pygame.Rect(0, 0, 60, 25)
        q.center = (cx, cy)
        pygame.draw.rect(screen, M.TINTA if gol else M.TONO, q)
        M.texto(screen, PP.fmt_minuto(x['minuto']), q.center, 16, 'negrita', M.PAPEL if gol else M.TINTA, 'center', 56)
        s = -1 if x['lado'] == 'l' else 1
        PP.dibujar_icono(screen, x['tipo'], (cx + s * 46, cy))
        M.texto(screen, x['texto'], (cx + s * 62, cy), 18, 'negrita' if gol else 'texto', M.TINTA, 'midright' if s < 0 else 'midleft', ancho, 14)
        y += alto
    M.deslizador(screen, (rect.right - 14, rect.y + 52, 6, visibles * alto), scroll, visibles, len(linea), rect, poner)


def _dibujar_penales(screen, rect: pygame.Rect, penales: dict) -> None:
    """La tanda, ronda a ronda, con quien cobró."""
    M.vineta(screen, rect)
    M.texto(screen, f"Penales: {penales.get('marcador', '?')}", (rect.x + 18, rect.y + 28), 32, 'titulo', ancla='midleft')
    seq = penales.get('secuencia') or []
    M.texto(screen, "punto = gol, cruz = falla", (rect.right - 16, rect.y + 28), 15, 'texto', M.GRIS, 'midright')
    muerte = len(seq) > 5
    alto = min(38, (rect.height - 62 - (24 if muerte else 0)) // max(5, min(10, len(seq))))
    y, cx, gl, gv = rect.y + 54, rect.centerx, 0, 0
    for d in seq[:10]:
        gl, gv = gl + bool(d.get('local_mete')), gv + bool(d.get('visitante_mete'))
        cy = y + alto // 2
        M.texto(screen, f"{gl}-{gv}", (cx, cy), 19, 'negrita', ancla='center')
        for s, quien, mete in ((-1, 'cobrador_local', 'local_mete'), (1, 'cobrador_visitante', 'visitante_mete')):
            _marca_penal(screen, cx + s * 42, cy, bool(d.get(mete)))
            M.texto(screen, d.get(quien) or '?', (cx + s * 60, cy), 18, 'texto', ancla='midright' if s < 0 else 'midleft', ancho=rect.width // 2 - 78, minimo=14)
        pygame.draw.line(screen, M.PISTA, (rect.x + 14, y + alto - 1), (rect.right - 14, y + alto - 1))
        y += alto
    if muerte:
        extra = f" y {len(seq) - 10} rondas más" if len(seq) > 10 else ""
        M.texto(screen, f"Muerte súbita desde la sexta{extra}", (rect.x + 18, y + 14), 16, 'negrita', M.ROJO, 'midleft')


def _salir_resultado(estado: dict) -> str:
    """Limpia la simulación instantánea y devuelve la pantalla de destino."""
    estado.pop('prepartido_resultado', None)
    mode = estado.get('match_mode', 'liga')
    estado.pop('match_mode', None)
    # v0.8.7: limpiamos también los datos de penales para no contaminar el estado
    for k in ('sim_penales_resuelto', 'sim_penales_marcador', 'sim_penales_gana_user',
              'sim_penales_secuencia', 'sim_penales_cobradores_l', 'sim_penales_cobradores_v',
              'sim_penales_sel', 'postpartido', 'postpartido_tab', 'postpartido_scroll',   # v4.1.0
              'prepartido_paso', 'prepartido_scroll', 'prepartido_aviso', 'revision_once', 'revision_ok', 'prepartido_charla', 'charla_previa'):
        estado.pop(k, None)
    if mode == 'copa':
        estado['hub_tab'] = 'inicio'   # v2.4.0: la copa se juega desde Inicio
        return "league_screen"
    elif mode == 'amistoso':
        if PA.info(estado):
            return PA.salir(estado)
        return "menu"
    return "league_screen"


def _dibujar_vineta_final(screen, estado: dict, rect: pygame.Rect, equipos, marcador, datos: dict) -> None:
    """La figura festeja (o, si tu equipo perdió, el tuyo se agarra la cabeza)."""
    M.vineta(screen, rect, M.TONO)
    f = datos.get('figura_fila')
    if not equipos or not marcador or not f or f.get('jugador') is None:
        return
    from alpha_football.ui import personajes as PJ
    from alpha_football.ui import vinetas as V
    if datos.get('_reparto') is None:
        datos['_reparto'] = V.Reparto(*equipos, estado)
    gl, gv = marcador
    tuyo = estado.get('amis_mio') if datos.get('modo') == 'amistoso' else estado.get('mi_equipo')
    mio = 'v' if getattr(tuyo, 'id', None) == equipos[1].id else 'l'
    gane = (gl > gv) if mio == 'l' else (gv > gl)
    if gl != gv and not gane:
        eq = equipos[0 if mio == 'l' else 1]
        j, lado, escena, t = PJ.figura(eq), mio, 'ocasion', "Tocó perder"
    else:
        j, lado, escena, t = f['jugador'], f['lado'], 'gol', "¡Ganamos!" if gane else "Empate y a casa"
        if gane and lado != mio:                 # la figura fue del rival: festeja la tuya
            j, lado = PJ.figura(equipos[0 if mio == 'l' else 1]), mio
    capas = V.escena(escena, (rect.width - 6, rect.height - 6), datos['_reparto'].de(j, lado), None, 1,
                     (660, 330, .6) if escena == 'ocasion' else (620, 330, .62), talla=datos['_reparto'].talla)
    if capas:
        V.dibujar(screen, capas, rect.inflate(-6, -6), 0, bool(estado.get('animaciones', True)))
    M.tira(screen, (rect.x - 8, rect.bottom - 70, 330, 56), M.TINTA, 16)
    M.texto(screen, t, (rect.x + 20, rect.bottom - 40), 40, 'titulo', M.PAPEL, 'midleft', 280)


def _render_resultado(screen: pygame.Surface, estado: dict, mouse_pos, click_pos,
                      teclas: Optional[list] = None) -> Optional[str]:
    """Muestra el marcador y los goleadores tras una simulación instantánea.
    v0.8.7: si el partido terminó en empate y se jugó tanda de penales (modo
    copa en eliminación directa), agrega un panel lateral con la secuencia
    ronda a ronda y los nombres de los cobradores.
    """
    navegacion.propio()
    r = estado.get('prepartido_resultado') or {}
    teclas = list(teclas or [])
    # v4.1.0: 2º paso = post-partido (calificaciones + tabla)
    if estado.get('prepartido_paso') == 'post' and estado.get('postpartido'):
        from alpha_football.ui import postpartido as PP
        if PP.render(screen, estado, mouse_pos, click_pos, teclas) == 'continuar':
            return _salir_resultado(estado)
        return None
    linea = r.get('linea')
    for k in teclas:
        if k == pygame.K_DOWN and linea:
            estado['prepartido_scroll'] = min(max(0, len(linea) - LINEAS_VISIBLES), estado.get('prepartido_scroll', 0) + 1)
        elif k == pygame.K_UP:
            estado['prepartido_scroll'] = max(0, estado.get('prepartido_scroll', 0) - 1)
    M.papel(screen)
    penales = r.get('penales')
    con_penales = bool(penales and penales.get('secuencia'))
    rr = rects_resultado(con_penales)      # v3.9.0
    equipos, datos = r.get('equipos'), estado.get('postpartido') or {}
    if equipos and r.get('marcador'):
        from alpha_football.ui import partido_visual as PV
        PV.marcador(screen, *equipos, *r['marcador'], "FINAL", ('', ''), datos.get('goles') or ('', ''), rect=rr['marcador'])
    else:
        M.vineta(screen, rr['marcador'])
        M.texto(screen, r.get('titulo', '0 - 0'), rr['marcador'].center, 64, 'titulo', ancla='center', ancho=rr['marcador'].width - 60)
    _dibujar_linea(screen, rr['goles'], linea or [], estado.get('prepartido_scroll', 0),
                   lambda n: estado.__setitem__('prepartido_scroll', n))
    if con_penales:
        _dibujar_penales(screen, rr['penales'], penales)
    else:
        _dibujar_vineta_final(screen, estado, rr['vineta'], equipos, r.get('marcador'), datos)
    btn = rr['continuar']
    M.boton(screen, btn, "Continuar", btn.collidepoint(mouse_pos), principal=True, px=24)
    avanzar = (click_pos and btn.collidepoint(click_pos)) or any(
        k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) for k in teclas)
    if avanzar:
        if estado.get('postpartido'):   # v4.1.0: antes de salir, calificaciones y tabla
            estado['prepartido_paso'] = 'post'
            return None
        return _salir_resultado(estado)
    return None


def _forma(estado: dict, equipo) -> str:
    """Los últimos cinco de liga: «G E P G G» (el último, a la derecha)."""
    liga = estado.get('liga')
    r = []
    for p in sorted((p for p in getattr(liga, 'calendario', None) or [] if p.jugado and equipo.id in (p.local_id, p.visitante_id)),
                    key=lambda p: p.jornada)[-5:]:
        a, b = (p.goles_local, p.goles_visitante) if p.local_id == equipo.id else (p.goles_visitante, p.goles_local)
        r.append("G" if a > b else "E" if a == b else "P")
    return "".join(r)


def _dt(estado: dict, eq, mio) -> tuple:
    """(nombre del DT, nacionalidad, estilo) del club."""
    from alpha_football import entrenadores as EN
    from alpha_football.data.entrenadores import DT_REALES
    from alpha_football.data.nacionalidades import nacionalidad_dt
    from alpha_football.estilos import NOMBRE_ESTILO
    estilo = NOMBRE_ESTILO.get(getattr(eq, 'estilo_dt', ''), str(getattr(eq, 'estilo_dt', '') or 'Equilibrado').capitalize())
    if eq is mio:
        return "Tú", "", estilo
    dt = EN.dt_de(estado, eq)
    if dt is None and eq.nombre in DT_REALES:        # clubes de copa: DT real de la tabla
        dt = {'nombre': DT_REALES[eq.nombre][0], 'estilo': DT_REALES[eq.nombre][1]}
    if not dt:
        return "Sin DT a la vista", "", estilo
    return dt['nombre'], dt.get('nacionalidad') or nacionalidad_dt(dt['nombre']) or "", NOMBRE_ESTILO.get(dt['estilo'], estilo)


_PREVIA: dict = {'clave': None, 'datos': None}


def _datos_previa(estado: dict, local, visitante, controlado, match_mode: str) -> dict:
    """Todo lo que se cuenta antes de jugar. Se calcula al entrar y cuando cambia el once, el estilo o la forma física."""
    alin = getattr(controlado, 'alineacion_activa', None)
    js = list(getattr(controlado, 'jugadores', []) or [])
    titulares = tuple(getattr(alin, 'titulares', None) or ())
    k = (id(local), id(visitante), match_mode, titulares, getattr(alin, 'formacion', ''), getattr(local, 'estilo_dt', ''),
         getattr(visitante, 'estilo_dt', ''), repr(getattr(controlado, 'ordenes', None)), getattr(estado.get('liga'), 'jornada_actual', 0), len(js),
         sum(int(getattr(js[i], 'energia', 100)) for i in titulares if 0 <= i < len(js)))
    if _PREVIA['clave'] == k:
        return _PREVIA['datos']
    from alpha_football.ui import personajes as PJ
    from alpha_football.ui import vinetas as V
    es_local = getattr(controlado, 'id', None) != getattr(visitante, 'id', None)
    yo, rival = (local, visitante) if es_local else (visitante, local)
    d = {'medias': (0, 0), 'forma': ("", ""), 'dt': (("", "", ""), ("", "", "")), 'fecha': "", 'clasico': False, 'notas': [], 'tactica': {}, 'personas': (None, None)}
    try:
        from alpha_football.market import nivel_club
        d['medias'] = (nivel_club(local), nivel_club(visitante))
        d['dt'] = tuple(_dt(estado, e, estado.get('mi_equipo') if match_mode != 'amistoso' else controlado) for e in (local, visitante))
        if match_mode != 'amistoso':
            from alpha_football import calendario
            d['fecha'] = calendario.texto_proximo(estado)
            d['forma'] = (_forma(estado, local), _forma(estado, visitante))
        from alpha_football.data.clasicos import es_clasico
        d['clasico'] = es_clasico(local, visitante)
        if match_mode != 'amistoso' and estado.get('mi_equipo') is not None:
            from alpha_football import rivalidades
            d['historial'] = rivalidades.frase(estado, rival.nombre)
            d['enemigo'] = rivalidades.tipo(estado, local, visitante) == 'enemigo'
    except Exception as e:
        logger.error(f"Error al reunir los datos del prepartido: {e}")
    notas = []
    try:
        notas += [(t, c == 'rojo') for t, c in lineas_previa(estado, local, visitante, rival, match_mode)]
        from alpha_football.engine import bono_estilo
        bono = bono_estilo(getattr(yo, 'estilo_dt', ''), getattr(rival, 'estilo_dt', ''))
        if bono != 1.0:
            notas.append(("Tu estilo podría complicarles la vida." if bono > 1 else "Su estilo podría complicarte la vida.", bono < 1))
        from alpha_football.energia import piernas
        p = [piernas(js[i]) for i in titulares if 0 <= i < len(js)] if match_mode != 'amistoso' else []
        if p and max(p) > 0:
            notas.append(("Piernas pesadas: entrenaron fuerte antes del partido.", True))
        elif p and min(p) < 0:
            notas.append(("Piernas frescas: descansaron la víspera.", False))
        cansados = [js[i] for i in titulares if 0 <= i < len(js) and float(getattr(js[i], 'energia', 100)) < 60]
        if cansados and match_mode != 'amistoso':
            n = len(cansados)
            quienes = [j.apellido for j in cansados[:3 if n == 3 else 2]] + ([f"{n - 2} más"] if n > 3 else [])
            notas.append((f"Cansados: {', '.join(quienes[:-1])}{' y ' if n > 1 else ''}{quienes[-1]}.", True))
        if match_mode == 'liga':
            from alpha_football import estadios
            d['estadio'] = estadios.nombre(estado, local)
    except Exception as e:
        logger.error(f"No se pudo armar la previa del partido: {e}")
    d['notas'] = notas
    try:
        d['tactica'] = previa_tactica(estado, local, visitante, 'l' if es_local else 'v', match_mode)
    except Exception as e:
        logger.error(f"El cuerpo técnico no trajo informe del rival: {e}")
    d['yo'] = 0 if es_local else 1
    try:
        reparto = V.Reparto(local, visitante, estado)
        d['personas'] = (reparto.de(PJ.figura(local), 'l'), reparto.de(PJ.figura(visitante), 'v'))
        d['figuras'] = (PJ.figura(local), PJ.figura(visitante))
    except Exception as e:
        logger.error(f"No se pudieron vestir las figuras del cartel: {e}")
    _PREVIA.update(clave=k, datos=d)
    return d


def _dibujar_cartel(screen, estado: dict, local, visitante, d: dict) -> None:
    """El cartel de combate: tu figura contra la del rival, con el corte en medio."""
    from alpha_football.ui import vinetas as V
    r = R_CARTEL

    def fondo():
        s = pygame.Surface(r.size)
        M.vineta(s, (0, 0, *r.size), M.PAPEL)
        w, h = r.size
        M.trama(s, (w // 2 - 80, 3, w // 2 + 77, h - 6), [(160, 0), (w // 2 + 77, 0), (w // 2 + 77, h - 6), (0, h - 6)], 9, 1.6, (190, 190, 190))
        M.poligono(s, [(0, 0), (w // 2 + 80, 0), (w // 2 - 80, h - 1), (0, h - 1)], M.TINTA)
        zona = pygame.Surface((w, h), pygame.SRCALPHA)
        M.velocidad(zona, (0, 0, w, h), (300, 170), 4, 40, (62, 62, 62), .3)
        m = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), [(3, 3), (w // 2 + 78, 3), (w // 2 - 82, h - 4), (3, h - 4)])
        zona.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        s.blit(zona, (0, 0))
        M.poligono(s, [(w // 2 + 80, 0), (w // 2 + 92, 0), (w // 2 - 68, h - 1), (w // 2 - 80, h - 1)], M.PAPEL)
        M.poligono(s, [(w // 2 + 92, 0), (w // 2 + 97, 0), (w // 2 - 63, h - 1), (w // 2 - 68, h - 1)], M.TINTA)
        pygame.draw.rect(s, M.TINTA, (0, 0, w, h), M.BORDE)
        return s
    screen.blit(M.capa(('cartel', r.size), fondo), r)
    antes = screen.get_clip()
    screen.set_clip(r.inflate(-6, -6))
    for i, p in enumerate(d['personas']):
        if p is None:
            continue
        img = V.figura(p, 'puño' if i == d['yo'] else 'pose', 500 if i == d['yo'] else 470, espejo=i == 1)
        screen.blit(img, img.get_rect(midtop=(r.x + (400 if i == 0 else r.width - 390), r.y + 12)))
    screen.set_clip(antes)
    for i, eq in enumerate((local, visitante)):
        izq = i == 0
        fig = (d.get('figuras') or (None, None))[i]
        nombre = (getattr(eq, 'corto', None) or eq.nombre).upper()
        x, ancla = (r.x + 26, 'midleft') if izq else (r.right - 27, 'midright')
        color, suave = (M.PAPEL, M.GRIS_CLARO) if izq else (M.TINTA, M.GRIS)
        esc = V.insignia(eq, 92)
        screen.blit(esc, esc.get_rect(**{ancla: (x, r.y + 112)}))
        M.texto(screen, d['medias'][i], (x, r.y + 216), 96, 'titulo', color, ancla)
        M.texto(screen, "media", (x, r.y + 262), 18, 'negrita', suave, ancla)
        ls, px = M.lineas_que_caben(nombre, 520, 70, 'titulo', 1, 34)
        f = M.fuente(px, 'titulo')
        w = f.size(ls[0])[0] + 60
        b = pygame.Rect(0, 0, w, 66)
        b.bottomleft, b.right = (r.x - 6, r.bottom - 34), b.right
        if not izq:
            b.bottomright = (r.right + 5, r.bottom - 34)
        M.tira(screen, b.inflate(8, 8), M.TINTA if izq else M.PAPEL, 16)
        M.tira(screen, b, M.PAPEL if izq else M.TINTA, 16)
        M.texto(screen, ls[0], (b.centerx, b.centery + 5), px, 'titulo', M.TINTA if izq else M.PAPEL, 'center')
        if fig is not None:
            t = M.fuente(16, 'negrita').size(f"Figura: {fig.nombre_completo}")[0] + 20
            q = pygame.Rect(r.x + 14, r.bottom - 32, t, 24) if izq else pygame.Rect(r.right - 14 - t, r.bottom - 32, t, 24)
            M.texto(screen, f"Figura: {fig.nombre_completo}", q.center, 16, 'negrita', color, 'center')

    def contra():
        import math
        s = pygame.Surface((190, 190), pygame.SRCALPHA)
        pts = lambda k: [(95 + math.cos(a * math.pi / 11 + .1) * k * (1 if a % 2 == 0 else .66),
                          95 + math.sin(a * math.pi / 11 + .1) * k * (1 if a % 2 == 0 else .66)) for a in range(22)]
        for k, c in ((94, M.PAPEL), (89, M.TINTA), (81, M.PAPEL)):
            M.poligono(s, pts(k), c)
        M.texto(s, "VS", (95, 101), 74, 'titulo', M.TINTA, 'center')
        return s
    img = M.capa(('contra',), contra)
    screen.blit(img, img.get_rect(center=(r.centerx, r.y + 178)))
    titulo = d['fecha'] or (PA.info(estado) or {}).get('rotulo') or "Amistoso"
    M.etiqueta(screen, titulo, (r.x + 14, r.y + 14), 18, M.GRIS)
    if d['clasico']:
        M.etiqueta(screen, "Clásico: hoy no se saluda a nadie", (r.right - 14, r.y + 14), 18, M.TINTA, 'topright')
    elif d.get('enemigo'):
        M.etiqueta(screen, "Enemigo: aquí hay cuentas pendientes", (r.right - 14, r.y + 14), 18, M.ROJO, 'topright')


def _parrafos(textos: list, ancho: int, alto: int, estilo: str = 'texto') -> tuple:
    """([líneas de cada texto], letra, paso, hueco): la letra más grande con la que todo cabe entero. Nunca corta una
    frase: si ni con la más chica caben todas, se quedan fuera las últimas."""
    for px, paso, hueco in ((17, 21, 3), (16, 20, 3), (15, 19, 3), (14, 18, 2), (14, 17, 1), (14, 16, 0), (13, 15, 0)):
        bloques = [M.lineas(t, ancho, px, estilo) for t in textos]
        if sum(map(len, bloques)) * paso + hueco * len(bloques) <= alto:
            break
    while len(bloques) > 1 and sum(map(len, bloques)) * paso + hueco * len(bloques) > alto:
        bloques.pop()
    return bloques, px, paso, hueco


def _arrancar(estado: dict, local, visitante, accion: str) -> Optional[str]:
    """Al partido en vivo ('jugar') o al resultado directo ('sim')."""
    if accion == 'jugar':
        estado.pop('sim_resultado', None)
        estado.pop('sim_estado', None)
        return "match_screen"
    _simular_instantaneo(estado, local, visitante)
    return None


def _abrir_charla(estado: dict, local, visitante, controlado, match_mode: str, accion: str) -> bool:
    """Antes de un partido grande se habla en el vestuario. False si no toca (o si algo falla)."""
    estado.pop('charla_previa', None)
    try:
        from alpha_football import charla
        if not charla.es_grande(estado, local, visitante, match_mode):
            return False
        from alpha_football.engine import _once_titular
        from alpha_football.ui import charla_screen, vinetas
        mio = controlado.id == local.id
        rival, once = visitante if mio else local, _once_titular(controlado)
        estado['prepartido_charla'] = dict(charla_screen.abrir(estado, 'previa', once, rival, 0, charla.favorito(controlado, rival),
                                                              vinetas.Reparto(local, visitante, estado), 'l' if mio else 'v',
                                                              charla.contextos(estado, local, visitante, match_mode)), accion=accion)
        return True
    except Exception as e:
        logger.error(f"No se pudo abrir la charla previa: {e}", exc_info=True)
        return False


def _paso_charla(screen, estado: dict, local, controlado, teclas: list, clic, mouse_pos) -> Optional[str]:
    """Un cuadro de la charla previa; devuelve la acción pendiente cuando termina."""
    from alpha_football import charla
    from alpha_football.ui import charla_screen
    d = estado['prepartido_charla']
    lado = 'l' if controlado.id == local.id else 'v'
    try:
        listo = charla_screen.paso(screen, d, estado, teclas, clic, mouse_pos, lambda tono: charla.previa(estado, lado, d['once'], tono, d['fav']))
    except Exception as e:
        logger.error(f"Error en la charla previa: {e}", exc_info=True)
        listo = True
    if not listo:
        return None
    estado.pop('prepartido_charla', None)
    return d['accion']


def _dibujar_previa(screen, d: dict) -> None:
    """La comparación (forma, DT y estilo); debajo, lo que hay que saber y cómo se espera que juegue el rival."""
    r = R_PREVIA
    M.vineta(screen, r)
    cx, y, alto = r.centerx, r.y + 9, 32
    filas = [("DT", *(f"{n}{f' ({p})' if p else ''}, {e}" for n, p, e in d['dt']))]
    if any(d['forma']):
        filas.insert(0, ("Forma", d['forma'][0], d['forma'][1]))
    for nombre, a, b in filas:
        cy = y + alto // 2
        M.texto(screen, nombre, (cx, cy), 16, 'negrita', M.GRIS, 'center')
        for s, v in ((-1, a), (1, b)):
            if nombre == "Forma":
                for i, c in enumerate(v if s > 0 else v[::-1]):
                    q = pygame.Rect(0, 0, 25, 25)
                    q.center = (cx + s * (62 + i * 29), cy)
                    pygame.draw.rect(screen, {'G': M.TINTA, 'E': M.PISTA, 'P': M.PAPEL}[c], q)
                    pygame.draw.rect(screen, M.TINTA, q, 2)
                    M.texto(screen, c, (q.centerx, q.centery + 1), 16, 'negrita', M.PAPEL if c == 'G' else M.TINTA, 'center')
                if not v:
                    M.texto(screen, "sin partidos aún", (cx + s * 48, cy), 17, 'texto', M.GRIS, 'midright' if s < 0 else 'midleft')
            else:
                M.texto(screen, v, (cx + s * 48, cy), 19, 'negrita', M.TINTA, 'midright' if s < 0 else 'midleft', r.width // 2 - 62, 14)
        y += alto
        pygame.draw.line(screen, M.PISTA, (r.x + 16, y), (r.right - 17, y))
    if d.get('historial'):
        M.texto(screen, f"Historial: {d['historial']}", (cx, y + 13), 17, 'negrita', M.TINTA, 'center', r.width - 40, 13)
        y += 26
        pygame.draw.line(screen, M.PISTA, (r.x + 16, y), (r.right - 17, y))
    y += 6
    fin, izq = r.bottom - 8, R_ESPERAMOS.x - r.x - 44
    notas = d['notas']
    if not notas:
        M.parrafo(screen, "Sin novedades: árbitro normal, cielo normal, gente normal.", (r.x + 18, y + 4, izq, 60), 17, color=M.GRIS)
    if d.get('estadio'):                                        # al lado del botón que lo muestra
        ancho = R_ESPERAMOS.x - 24 - R_ESTADIO.right - 10
        ls, px = M.lineas_que_caben(d['estadio'], ancho, 16, 'negrita', 2, 13)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (R_ESTADIO.right + 10, R_ESTADIO.centery + (i * 2 - len(ls) + 1) * 9), px, 'negrita', M.TINTA, 'midleft', ancho)
    bloques, px, paso, hueco = _parrafos([t for t, _malo in notas], izq - 18, R_ESTADIO.y - 4 - y, 'negrita')
    yy = y + 2
    for ls, (_t, malo) in zip(bloques, notas):
        pygame.draw.rect(screen, M.ROJO if malo else M.TINTA, (r.x + 18, yy + paso // 2 - 4, 8, 8))
        for linea in ls:
            M.texto(screen, linea, (r.x + 34, yy + paso // 2), px, 'negrita' if malo else 'texto', M.TINTA, 'midleft', izq - 18)
            yy += paso
        yy += hueco
    t = d['tactica']
    if not t:
        return
    x, ancho = R_ESPERAMOS.x, R_ESPERAMOS.width
    pygame.draw.line(screen, M.TINTA, (x - 12, y + 4), (x - 12, fin), 2)
    esperamos = " ".join(t['esperamos'])
    grupos = [("Lo que podría hacerles daño", t['podria']), ("Lo que podría ahorrarnos sustos", t['cuidar'])]
    grupos = [g for g in grupos if g[1]] or [("Lo que podría hacerles daño", ["Nada claro: con lo que tienes puesto vamos bien."])]
    bloques, px, paso, hueco = _parrafos([esperamos] + [f for _t, fs in grupos for f in fs], ancho, fin + 3 - y - 27 * (1 + len(grupos)))
    M.texto(screen, "Cómo los esperamos", (x, y + 13), 23, 'titulo', ancla='midleft')
    yy = y + 26
    titulos = {1: grupos[0][0], 1 + len(grupos[0][1]): grupos[1][0] if len(grupos) > 1 else ''}
    for n, ls in enumerate(bloques):
        if titulos.get(n):
            M.texto(screen, titulos[n], (x, yy + 14), 23, 'titulo', ancla='midleft')
            yy += 27
        for linea in ls:
            M.texto(screen, linea, (x, yy + paso // 2), px, 'texto', M.TINTA, 'midleft', ancho)
            yy += paso
        yy += hueco


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Con un partido de copa en curso, las sanciones que cuentan son las de copa (sanciones.py)."""
    from alpha_football.sanciones import en_competicion
    with en_competicion('copa' if estado.get('match_mode') == 'copa' else 'liga'):
        destino = _render(screen, estado)
    if destino is None and not estado.get('prepartido_resultado'):
        try:   # v0.4.23.0: la conferencia de prensa previa se dibuja encima de todo
            from alpha_football.ui import prensa_overlay as _po
            if _po.activo(estado, 'pre'):
                _po.dibujar(screen, estado, pygame.mouse.get_pos())
        except Exception as e_po:
            logger.error(f"Error al dibujar la conferencia previa: {e_po}")
    return destino


def _render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    try:
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')
        partido = estado.get('partido_actual')
        # v0.8.4: `or 'liga'` — nueva carrera deja match_mode=None y el default de .get no aplica.
        match_mode = estado.get('match_mode') or 'liga'

        # Determinar equipos local y visitante según el ámbito del partido
        if match_mode == 'liga':
            if not liga or not mi_equipo or not partido:
                return "league_screen"
            local = next((e for e in liga.equipos if e.id == partido.local_id), None)
            visitante = next((e for e in liga.equipos if e.id == partido.visitante_id), None)
        elif match_mode == 'copa':
            local = estado.get('partido_local_obj')
            visitante = estado.get('partido_visitante_obj')
        elif match_mode == 'amistoso':
            local = estado.get('amis_local')
            visitante = estado.get('amis_visitante')
        else:
            return "menu"

        if not local or not visitante:
            return "menu"

        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        key_events = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if estado.get('prepartido_resultado'):
                    _salir_resultado(estado)       # que no reaparezca en el siguiente partido
                return "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                key_events.append(event)

        # v0.4.23.0: conferencia de prensa previa (overlay opcional, una vez por partido importante). Mientras
        # está abierta es modal: consume las teclas y el clic y el prepartido no los ve.
        if not estado.get('prepartido_resultado'):
            from alpha_football import prensa as _prensa
            from alpha_football.ui import prensa_overlay as _po
            _prensa.evaluar_pre(estado, local, visitante, match_mode)
            if _po.activo(estado, 'pre'):
                _po.manejar(estado, [ev.key for ev in key_events], click_pos)
                key_events, click_pos = [], None
                if _po.activo(estado, 'pre'):       # llena la pantalla (la dibuja render): lo de abajo no se ve
                    return None

        # Tras una simulación instantánea, mostrar el resultado y los goleadores.
        if estado.get('prepartido_resultado'):
            return _render_resultado(screen, estado, mouse_pos, click_pos, [e.key for e in key_events])

        controlado = (estado.get('amis_mio') or estado.get('amis_local')) if match_mode == 'amistoso' else mi_equipo
        if estado.get('prepartido_charla'):
            accion = _paso_charla(screen, estado, local, controlado, [e.key for e in key_events], click_pos, mouse_pos)
            if accion is None:
                return None
            return _arrancar(estado, local, visitante, accion)
        seguir = None                                   # 'jugar' / 'sim' elegido en la ventana de revisión
        if estado.get('revision_once'):
            seguir = _cerrar_revision(estado, controlado, key_events, click_pos)
            key_events, click_pos = [], None
        M.papel(screen)
        d = _datos_previa(estado, local, visitante, controlado, match_mode)
        _dibujar_cartel(screen, estado, local, visitante, d)
        _dibujar_previa(screen, d)

        # Botones de opción
        # v3.6.0: textos y rects salen de botones_menu() (textos que caben en su botón)
        dir_hab = (local is not None) if match_mode == 'amistoso' else (mi_equipo is not None)
        rival_disponible = visitante is not None and visitante is not local
        ((t_jugar, btn_jugar), (t_sim, btn_sim), (t_dir, btn_dir), (t_rival, btn_ver_rival),
         (t_volver, btn_volver)) = botones_menu(dir_hab, rival_disponible)

        # v2.3.3 (FIX): dir_hab y rival_disponible deben estar definidos ANTES de la
        # lista prepartido_buttons, porque alli los usamos como flag de habilitacion.
        # Antes la lista los referenciaba antes de su definicion -> UnboundLocalError.
        # v0.8.5: en AMISTOSO, dirección gestiona el equipo elegido para el amistoso (local),
        # no la carrera; así se habilita aunque no haya carrera cargada.
        # v0.8.3 (F1): botón extra para VER la alineación del RIVAL (rival_disponible, arriba)

        # v2.3.3: navegacion por teclado. 5 botones en orden:
        # 0=JUGAR, 1=SIMULAR, 2=DIRECCION, 3=VER RIVAL, 4=VOLVER.
        if 'prepartido_kbd_focus' not in estado:
            estado['prepartido_kbd_focus'] = 0
        _pp_kbd = int(estado.get('prepartido_kbd_focus', 0))
        prepartido_buttons = [
            (btn_jugar, 'jugar', True),
            (btn_sim, 'sim', True),
            (btn_dir, 'dir', dir_hab),
            (btn_ver_rival, 'rival', rival_disponible),
            (btn_volver, 'volver', True),
        ]

        for i, ((rect, _n, habilitado), t) in enumerate(zip(prepartido_buttons, (t_jugar, t_sim, t_dir, t_rival, t_volver))):
            M.boton(screen, rect, t, habilitado and rect.collidepoint(mouse_pos), habilitado, principal=i == 0, px=32 if i == 0 else 21,
                    estilo='titulo' if i == 0 else 'negrita')
            if habilitado and i == _pp_kbd and not estado.get('prensa_overlay'):
                marcar(screen, rect)

        # Tácticas guardadas (solo en la carrera)
        tacticas = TG.listar(estado) if match_mode != 'amistoso' else []
        for n, (r_t, t) in enumerate(zip(rects_tacticas(), tacticas)):
            hay = bool(t['once'])
            rotulo = M.caber(f"{5 + n}. {t['nombre'] if hay else 'Libre'}", r_t.width - 16, 15, 'negrita', 15)[0]
            M.boton(screen, r_t, rotulo, hay and r_t.collidepoint(mouse_pos), hay, px=15)
            prepartido_buttons.append((r_t, f"tactica{n}", hay))
            if hay and 5 + n == _pp_kbd and not estado.get('prensa_overlay'):
                marcar(screen, r_t)
        orden = [i for i in ORDEN_FOCO if i < len(prepartido_buttons) and (i < 5 or prepartido_buttons[i][2])]
        orden.append(len(prepartido_buttons))           # ver el estadio: al final, después de Volver
        M.boton(screen, R_ESTADIO, "Ver estadio (V)", R_ESTADIO.collidepoint(mouse_pos), px=18)
        if _pp_kbd == len(prepartido_buttons) and not estado.get('prensa_overlay'):
            marcar(screen, R_ESTADIO)
        prepartido_buttons.append((R_ESTADIO, 'estadio', True))
        if _pp_kbd not in orden:
            _pp_kbd = 0

        navegacion.propio()
        # v2.3.3: navegacion por teclado. ↑↓ mueve el foco entre los 5 botones,
        # Enter dispara el handler del boton enfocado (solo si esta habilitado).
        try:
            for ev in key_events:
                if ev.key == pygame.K_UP:
                    estado['prepartido_kbd_focus'] = orden[(orden.index(_pp_kbd) - 1) % len(orden)]
                elif ev.key == pygame.K_DOWN:
                    estado['prepartido_kbd_focus'] = orden[(orden.index(_pp_kbd) + 1) % len(orden)]
                elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    rect, _n, habilitado = prepartido_buttons[_pp_kbd]
                    if habilitado:
                        click_pos = (rect.x + rect.width // 2, rect.y + rect.height // 2)
                elif ev.key == pygame.K_1:
                    estado['prepartido_kbd_focus'] = 0
                    click_pos = (btn_jugar.x + btn_jugar.width // 2, btn_jugar.y + btn_jugar.height // 2)
                elif ev.key == pygame.K_2:
                    estado['prepartido_kbd_focus'] = 1
                    click_pos = (btn_sim.x + btn_sim.width // 2, btn_sim.y + btn_sim.height // 2)
                elif ev.key == pygame.K_3:
                    if dir_hab:
                        estado['prepartido_kbd_focus'] = 2
                        click_pos = (btn_dir.x + btn_dir.width // 2, btn_dir.y + btn_dir.height // 2)
                elif ev.key == pygame.K_4:
                    if rival_disponible:
                        estado['prepartido_kbd_focus'] = 3
                        click_pos = (btn_ver_rival.x + btn_ver_rival.width // 2, btn_ver_rival.y + btn_ver_rival.height // 2)
                elif ev.key in (pygame.K_5, pygame.K_6, pygame.K_7) and tacticas:
                    _aplicar_tactica(estado, ev.key - pygame.K_5)
                elif ev.key == pygame.K_v:
                    click_pos = R_ESTADIO.center
                elif ev.key == pygame.K_ESCAPE:
                    click_pos = (btn_volver.x + btn_volver.width // 2, btn_volver.y + btn_volver.height // 2)
                    estado['prepartido_kbd_focus'] = 4
        except Exception as e_kbd_pp:
            logger.error(f"Error en teclado de prepartido_screen: {e_kbd_pp}")

        for n, r_t in enumerate(rects_tacticas()[:len(tacticas)]):
            if click_pos and r_t.collidepoint(click_pos):
                _aplicar_tactica(estado, n)

        if click_pos and R_ESTADIO.collidepoint(click_pos):
            return estadio_screen.abrir(estado, local, 'prepartido_screen')

        accion = seguir
        if click_pos and (btn_jugar.collidepoint(click_pos) or btn_sim.collidepoint(click_pos)):
            accion = 'jugar' if btn_jugar.collidepoint(click_pos) else 'sim'
            if (match_mode != 'amistoso' and revision_once.revisar(controlado)
                    and estado.get('revision_ok') != revision_once.firma(controlado)):
                estado['revision_once'] = accion
                accion, click_pos = None, None

        aviso = estado.get('prepartido_aviso')
        if aviso and pygame.time.get_ticks() < aviso[1]:
            M.aviso(screen, aviso[0], (SCREEN_W // 2, 404), px=18)
        if estado.get('revision_once'):
            VC.dibujar_revision(screen, revision_once.revisar(controlado), mouse_pos)

        if accion:
            PA.guardar_once(estado)
            try:  # lesionados y sancionados: fuera del once y del banco (a reservas)
                from alpha_football.formaciones import retirar_no_disponibles
                alin_c = getattr(controlado, 'alineacion_activa', None)
                if alin_c is not None:
                    retirar_no_disponibles(alin_c, list(controlado.jugadores))
            except Exception as e_ret:
                logger.error(f"No se pudo retirar a los no disponibles de la alineación: {e_ret}")
        if accion:
            if _abrir_charla(estado, local, visitante, controlado, match_mode, accion):
                return None
            destino = _arrancar(estado, local, visitante, accion)
            if destino:
                return destino
        if click_pos:
            if btn_jugar.collidepoint(click_pos) or btn_sim.collidepoint(click_pos):
                pass
            elif btn_dir.collidepoint(click_pos) and dir_hab:
                # Limpiar objetivo rival si está activo (vista de MI equipo)
                estado['team_equipo_objetivo'] = None
                # v0.8.5: marcar contexto para que team_screen gestione el equipo correcto
                # (amis_local en amistoso, la carrera en liga/copa) — datos totalmente separados.
                estado['team_contexto'] = 'amistoso' if match_mode == 'amistoso' else 'carrera'
                # v0.8.6 (Tarea 1): modo prepartido — team_screen muestra panel compacto sin HUB
                estado['team_modo_prepartido'] = True
                return "team_screen"
            elif btn_ver_rival.collidepoint(click_pos) and rival_disponible:
                # v0.8.3 (F1): abrir team_screen en modo visor del rival.
                # v0.8.7.5 FIX: el rival es el OPONENTE del equipo que dirige el usuario,
                # no siempre el "visitante". En liga/copa el user juega de local o de
                # visitante según el fixture; si juega de visitante, ese "visitante" ES
                # su propio equipo y abrir team_screen con él dispara el modo EDICIÓN
                # (DIRECCIÓN DE EQUIPO) en vez del visor (view_mode queda en False).
                # Elegimos el equipo que el usuario NO controla.
                controlado = (estado.get('amis_mio') or estado.get('amis_local')) if match_mode == 'amistoso' else mi_equipo
                user_es_visitante = bool(
                    controlado is visitante
                    or (getattr(controlado, 'id', None) is not None
                        and getattr(controlado, 'id', None) == getattr(visitante, 'id', None))
                )
                estado['team_equipo_objetivo'] = local if user_es_visitante else visitante
                # v0.8.7.4: marcar contexto igual que el botón DIRECCIÓN DE EQUIPO,
                # para que team_screen no caiga al menú si liga/mi_equipo están stale.
                estado['team_contexto'] = 'amistoso' if match_mode == 'amistoso' else 'carrera'
                return "team_screen"
            elif btn_volver.collidepoint(click_pos):
                estado.pop('revision_ok', None)
                if match_mode == 'copa':
                    estado['hub_tab'] = 'inicio'   # v2.4.0
                    return "league_screen"
                elif match_mode == 'amistoso':
                    if PA.info(estado):
                        return PA.salir(estado)
                    return "menu"
                return "league_screen"
        return None
    except Exception as e:
        logger.error(f"Error en prepartido_screen: {e}")
        return "menu"
