# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla del Partido (Pygame)
Lleva el reloj, las decisiones y el cierre del partido; lo que se ve lo dibuja partido_visual.py.
"""

from __future__ import annotations

import copy
import logging
from typing import Any, Optional

import pygame

from alpha_football import formaciones as F
from alpha_football import reloj_partido as RJ
from alpha_football import sonidos
from alpha_football.ui import gol_animado as GA
from alpha_football.ui import partido_sonido as PSO
from alpha_football.ui import manga, navegacion
from alpha_football.ui import partido_aparte as PA
from alpha_football.ui import partido_visual as PV
from alpha_football.ui import vinetas as V
from alpha_football.ui.partido_visual import (R_CAMBIO, R_DESCANSO, R_DESCANSO_DATOS, R_DESCANSO_EQUIPO, R_DESCANSO_RIVAL,
                                              R_DESCANSO_SEGUIR, R_MARCADOR, R_NUMEROS, R_PENALES, R_PENALES_DEFINIR,
                                              R_PENALES_LISTA, R_RIVAL, R_RIVAL_PANEL, R_RIVAL_VOLVER, R_SEGUNDO, R_SELECTOR, R_TACTICA,
                                              R_TRANSMISION, R_VELOCIDAD, R_VINETA)

logger = logging.getLogger(__name__)

# El reloj en x1: 2 segundos reales = 1 minuto de juego (unos 3 minutos por partido, más las pausas).
MS_POR_MINUTO = 2000

# --- Simulación de otros partidos y Recuento de Tabla ═════════════════════════

def simular_otros_partidos(liga: Any, jornada_actual: int) -> None:
    """Simula los demás partidos de la jornada actual que no sean del usuario."""
    try:
        from alpha_football.engine import simular_partido
        from alpha_football.desarrollo import desarrollar_plantilla_post_partido
        
        partidos_jornada = [p for p in liga.calendario if p.jornada == jornada_actual]
        for p in partidos_jornada:
            if p.jugado:
                continue
            loc_eq = next((e for e in liga.equipos if e.id == p.local_id), None)
            vis_eq = next((e for e in liga.equipos if e.id == p.visitante_id), None)
            if loc_eq and vis_eq:
                res = simular_partido(loc_eq, vis_eq, con_eventos_caoticos=False)
                p.goles_local = res.goles_local
                p.goles_visitante = res.goles_visitante
                p.jugado = True
                
                # Desarrollar los jugadores de ambos equipos de la IA
                try:   # v4.0.0: con goleadores, asistentes y notas reales del partido
                    from alpha_football.partido_ctx import stats_de_equipo
                    desarrollar_plantilla_post_partido(loc_eq, res.goles_local, res.goles_visitante,
                                                       stats_partido=stats_de_equipo(res.ctx, res.notas, 'l'))
                    desarrollar_plantilla_post_partido(vis_eq, res.goles_visitante, res.goles_local,
                                                       stats_partido=stats_de_equipo(res.ctx, res.notas, 'v'))
                except Exception as e_dev_ia:
                    logger.error(f"Error al desarrollar equipo de la IA: {e_dev_ia}")
    except Exception as e:
        logger.error(f"Error al simular otros partidos de la jornada: {e}")

def actualizar_estadisticas_liga(liga: Any) -> None:
    """Recuenta los puntos y estadísticas de la tabla a partir del calendario."""
    try:
        for eq in liga.equipos:
            eq.puntos = -int(getattr(eq, 'sancion_puntos', 0) or 0)   # v4.6.0: quiebra
            eq.pj = 0
            eq.pg = 0
            eq.pe = 0
            eq.pp = 0
            eq.gf = 0
            eq.gc = 0
            
        for p in liga.calendario:
            if not p.jugado:
                continue
            loc_eq = next((e for e in liga.equipos if e.id == p.local_id), None)
            vis_eq = next((e for e in liga.equipos if e.id == p.visitante_id), None)
            if loc_eq and vis_eq:
                loc_eq.pj += 1
                vis_eq.pj += 1
                loc_eq.gf += p.goles_local
                loc_eq.gc += p.goles_visitante
                vis_eq.gf += p.goles_visitante
                vis_eq.gc += p.goles_local
                
                if p.goles_local > p.goles_visitante:
                    loc_eq.pg += 1
                    loc_eq.puntos += 3
                    vis_eq.pp += 1
                elif p.goles_visitante > p.goles_local:
                    vis_eq.pg += 1
                    vis_eq.puntos += 3
                    loc_eq.pp += 1
                else:
                    loc_eq.pe += 1
                    vis_eq.pe += 1
                    loc_eq.puntos += 1
                    vis_eq.puntos += 1
    except Exception as e:
        logger.error(f"Error al actualizar estadísticas de la tabla: {e}")

# v3.8.0: recalcular_standings_copa se fue con la copa vieja (las tablas las calcula competiciones).

# --- v0.7: cierre de jornada de liga reutilizable (live + simulación instantánea) ═══

def _correo_oferta(estado: dict, oferta: dict, prefijo: str) -> None:
    """v3.1.0: cada oferta recibida llega también al correo, con enlace a OFERTAS."""
    try:
        from alpha_football import correo as C
        jo, comp = oferta.get('jugador'), oferta.get('comprador')
        C.enviar(estado, 'club', f"{prefijo} {jo.nombre} {jo.apellido}",
                 f"{getattr(comp, 'nombre', 'Un club')} ofrece ${int(oferta.get('monto', 0)):,} por el jugador"
                 + (" (está en transferibles)" if getattr(jo, 'transferible', False) else "") + ". "
                 "Puede aceptarla, rechazarla o contraofertar desde OFERTAS.",
                 C.accion('ofertas_screen', "VER OFERTAS"))
    except Exception as e:
        logger.error(f"No se pudo enviar el correo de la oferta: {e}")


def _depurar_titulares(user_eq: Any, user_alin: Any) -> None:
    """v3.1.0: un titular lesionado o sancionado no juega: se reemplaza (en su mismo puesto de la
    lista) por el jugador que el motor mete en su lugar, así los minutos y el físico son reales."""
    if user_eq is None or user_alin is None:
        return
    from alpha_football.engine import _once_titular
    from alpha_football.models import asegurar_ids_unicos
    asegurar_ids_unicos(user_eq)
    js = list(getattr(user_eq, 'jugadores', []) or [])
    tit = list(getattr(user_alin, 'titulares', []) or [])
    en_lista = {id(js[i]) for i in tit if 0 <= i < len(js)}
    relevos = [j for j in _once_titular(user_eq) if id(j) not in en_lista]
    for k, i in enumerate(tit):
        if (not (0 <= i < len(js)) or not js[i].disponible) and relevos:
            tit[k] = js.index(relevos.pop(0))
    user_alin.titulares = tit


def finalizar_jornada_liga(estado: dict, liga: Any, mi_equipo: Any, partido: Any,
                           goles_l: int, goles_v: int) -> None:
    """
    Cierra el partido del usuario: guarda goles, simula el resto de la jornada,
    recuenta la tabla, avanza la jornada y genera posibles ofertas (local y exterior).
    Lo usan tanto la pantalla en vivo como la "Simulación instantánea" del pre-partido.
    """
    try:
        # v3.0.0: un partido ya cerrado no se vuelve a cerrar (evita doble jornada/marcador pisado)
        if getattr(partido, 'jugado', False):
            logger.warning("finalizar_jornada_liga: el partido ya estaba jugado, no se cierra otra vez")
            return
        partido.goles_local = goles_l
        partido.goles_visitante = goles_v
        partido.jugado = True
        try:  # v2.8.0: la directiva ajusta su confianza con cada resultado de liga
            from alpha_football.directiva import actualizar_confianza
            es_local = partido.local_id == mi_equipo.id
            actualizar_confianza(estado, goles_l if es_local else goles_v, goles_v if es_local else goles_l)
        except Exception as e_conf:
            logger.error(f"Error al actualizar la confianza de la directiva: {e_conf}")
        try:  # v2.9.0: taquilla, patrocinio, salarios y control de quiebra
            from alpha_football.finanzas import procesar_jornada
            es_local = partido.local_id == mi_equipo.id
            procesar_jornada(estado, es_local, goles_l if es_local else goles_v, goles_v if es_local else goles_l)
        except Exception as e_fin:
            logger.error(f"Error en las finanzas de la jornada: {e_fin}")
        simular_otros_partidos(liga, liga.jornada_actual)
        actualizar_estadisticas_liga(liga)
        if liga.jornada_actual < liga.num_jornadas:
            liga.jornada_actual += 1
        else:
            logger.info("Fin de temporada alcanzado.")
        # v0.4.11.0: descanso según el calendario. Primero los días hasta el próximo partido de
        # cualquier competición; el resto, después de la copa (más abajo).
        descanso = None
        try:
            from alpha_football import calendario as _cal_d
            from alpha_football import dias as _dias_d
            from alpha_football.energia import recuperar_todos as _recuperar_dias
            if _dias_d.activo(estado):
                descanso = (0.0, 0.0)          # v0.4.12.0: con reloj, la energía se recupera cada día que pasa
            else:
                _cal_d.aplicar_descanso_pendiente(estado)      # por si quedó de una fecha de copa sin cerrar
                descanso = _cal_d.descanso_tras_liga(estado, int(getattr(partido, 'jornada', 0) or 1))
                _recuperar_dias(estado, descanso[0])
        except Exception as e_desc:
            logger.error(f"Error calculando el descanso de la jornada: {e_desc}")
            descanso = None
        # v3.8.0: las dos copas juegan sus fechas vencidas tras la jornada (salvo el partido del
        # user, que queda pendiente para JUGAR).
        try:
            from alpha_football.ui.copa_screen import simular_copa_fondo
            simular_copa_fondo(estado)
        except Exception as e_bg:
            logger.error(f"Error al simular copa de fondo: {e_bg}")
        try:   # v0.4.26.0: asegurar el título de liga dispara la moral de la plantilla (una vez por temporada)
            from alpha_football.noticias_gen import estado_del_titulo
            from alpha_football.vestuario import impulso_moral
            est = estado_del_titulo(liga)
            dc = estado.setdefault('datos_carrera', {})
            temporada = int(estado.get('temporada', 1) or 1)
            es_mio = est is not None and getattr(est['lider'], 'id', None) == getattr(mi_equipo, 'id', None)
            if es_mio and dc.get('moral_titulo_liga') != temporada:
                dc['moral_titulo_liga'] = temporada
                impulso_moral(estado, mi_equipo, 25, 'titulo')
        except Exception as e_tit:
            logger.error(f"Error con la moral del título de liga: {e_tit}")
        # v2.3 (Fase 7): avanzar la jornada de TODAS las 2ª divisiones en background.
        # Mismo ritmo que 1ª división: 1 jornada por jornada del user. Si el user
        # descendió, su partido en la 2ª división se salta (lo juega él).
        try:
            from alpha_football.ui.league_screen import simular_jornada_segunda_division
            from alpha_football import temporadas as _temporadas
            # v0.4.16.0: con los continentes desfasados, solo las ligas de TU continente siguen tu jornada;
            # las del otro juegan (y cierran su temporada) por fecha.
            simular_jornada_segunda_division(estado, paises=_temporadas.paises_al_ritmo_del_user(estado))
            _temporadas.revisar_jornada(estado)
        except Exception as e_bg2:
            logger.error(f"Error al simular jornada de 2ª división: {e_bg2}")
        # traspasos acordados con el mercado cerrado: se concretan al abrirse (antes que la IA)
        try:
            from alpha_football import traspasos_pendientes as _tp
            _tp.ejecutar(estado)
            _tp.limpiar_ofertas(estado)
        except Exception as e_tp:
            logger.error(f"Error con los traspasos pendientes: {e_tp}")
        import random as _rnd
        _azar_pr = _rnd.Random()
        try:  # préstamos acordados / regresos: también antes de que fiche la IA
            from alpha_football import prestamos as _pr
            _pr.revisar_jornada(estado, _azar_pr)
        except Exception as e_pr0:
            logger.error(f"Error con los préstamos pendientes: {e_pr0}")
        # v2.3.7: con el mercado abierto, los clubes de la IA fichan entre ellos.
        try:
            from alpha_football import market as _mk
            from alpha_football import dias as _dias_ia      # v0.4.13.0: con reloj, la IA hace sus rondas en días de la ventana
            if _mk.ventana_mercado_abierta(liga.jornada_actual, liga.num_jornadas, estado=estado) and not _dias_ia.activo(estado):
                from alpha_football.mercado_ia import ronda_fichajes_ia
                ronda_fichajes_ia(estado, 'ventana')
        except Exception as e_mia:
            logger.error(f"Error en el mercado de la IA: {e_mia}")
        # Ofertas tras la jornada (IA local + posible oferta del exterior por buen rendimiento)
        try:
            from alpha_football import market
            if mi_equipo:
                from alpha_football import dias as _dias_of      # v0.4.12.0: con reloj, la oferta se sortea ahora y llega otro día
                _en_dias = _dias_of.activo(estado)
                if _en_dias:
                    _dias_of.programar_ofertas(estado)
                rivales = [e for e in liga.equipos if e.id != mi_equipo.id]
                oferta_ia = None if _en_dias else market.crear_oferta_ui(mi_equipo, rivales, liga.jornada_actual, liga.num_jornadas, estado=estado)
                if oferta_ia and market.traspasado_en_ventana(estado, oferta_ia.get('jugador')):
                    oferta_ia = None   # recién llegado: no se lo puede traspasar en esta ventana
                if oferta_ia:
                    estado.setdefault('ofertas_recibidas', []).append(oferta_ia)
                    _correo_oferta(estado, oferta_ia, "Oferta por")
                _crear_ext = None if _en_dias else getattr(market, 'crear_oferta_exterior', None)
                if _crear_ext:
                    oferta_ext = _crear_ext(mi_equipo, estado)
                    if oferta_ext and market.traspasado_en_ventana(estado, oferta_ext.get('jugador')):
                        oferta_ext = None
                    if oferta_ext:
                        estado.setdefault('ofertas_recibidas', []).append(oferta_ext)
                        _correo_oferta(estado, oferta_ext, "Oferta del exterior por")
        except Exception as e_of:
            logger.error(f"Error al generar ofertas tras la jornada: {e_of}")
        try:  # v4.4.0: descontento, pide salir, escalada y ofertas garantizadas (salidas.py)
            from alpha_football.salidas import cierre_jornada as _salidas_cierre
            _salidas_cierre(estado)
        except Exception as e_sal:
            logger.error(f"Error en las salidas de jugadores: {e_sal}")
        try:  # v0.4.10.0: evento aleatorio de vestuario de la jornada (eventos.py)
            from alpha_football.eventos import cierre_jornada as _eventos_cierre
            _eventos_cierre(estado)
        except Exception as e_ev:
            logger.error(f"Error en los eventos de la jornada: {e_ev}")
        try:  # v3.1.0: recuperación física de todos, pedidos de la directiva y cláusulas
            from alpha_football.energia import recuperar_todos
            if descanso is None:
                recuperar_todos(estado)                    # sin calendario: la recuperación fija de siempre
            elif descanso[1] > 0:                          # v0.4.11.0: lo que queda tras la fecha de copa
                from alpha_football import competiciones as _CP_d
                if _CP_d.partido_pendiente_user(estado):   # tu partido de copa va antes: se aplica al cerrarlo
                    estado.setdefault('datos_carrera', {})['descanso_pendiente'] = descanso[1]
                else:
                    recuperar_todos(estado, descanso[1])
            from alpha_football.directiva import revisar_pedido
            revisar_pedido(estado)
            from alpha_football.directiva import avisar_tope_salarial   # v4.6.0
            avisar_tope_salarial(estado)
            from alpha_football.ofertas_dt import revisar_jornada as _ofertas_dt   # v4.6.0
            _ofertas_dt(estado)
            from alpha_football import market as _mk2
            if _mk2.ventana_mercado_abierta(liga.jornada_actual, liga.num_jornadas, estado=estado):
                from alpha_football.mercado_ia import pago_clausulas
                pago_clausulas(estado)
        except Exception as e_v31:
            logger.error(f"Error en el cierre de jornada v3.1.0: {e_v31}")
        try:  # v3.2.0: sueldo y renovación del DT
            from alpha_football import carrera_dt as _cd
            _cd.pagar_jornada(estado)
            _cd.revisar_renovacion(estado)
            _cd.revisar_renovacion_por_hito(estado)     # te negaron renovar pero ganaste algo
        except Exception as e_v32:
            logger.error(f"Error en el cierre de jornada v3.2.0: {e_v32}")
        try:  # v3.4.0: vencen ofertas de banquillo y los clubes IA que van mal echan a su DT
            from alpha_football.entrenadores import revisar_jornada as _dts_jornada
            _dts_jornada(estado)
        except Exception as e_v34:
            logger.error(f"Error en el cierre de jornada v3.4.0: {e_v34}")
        try:  # v3.5.0: respuestas "lo analizamos" (ventas y compras)
            from alpha_football.contraofertas import resolver_analisis
            resolver_analisis(estado)
        except Exception as e_co:
            logger.error(f"Error al resolver contraofertas: {e_co}")
        try:  # préstamos: análisis, ofertas de préstamo y purga de ofertas (idas/vueltas: arriba)
            from alpha_football import prestamos as _pr
            _pr.resolver_analisis(estado, _azar_pr)
            _pr.generar_ofertas(estado, _azar_pr)
            _pr.limpiar_ofertas(estado)
        except Exception as e_pr:
            logger.error(f"Error con los préstamos de la jornada: {e_pr}")
        try:  # v4.3.0: correo cuando la meta de liga ya está asegurada
            from alpha_football.directiva import revisar_objetivo_liga_asegurado
            revisar_objetivo_liga_asegurado(estado)
        except Exception as e_obj:
            logger.error(f"Error al revisar el objetivo de liga: {e_obj}")
        try:  # v4.7.0: Marca y Juveniles (avisa una vez al cumplirse)
            from alpha_football.directiva import revisar_objetivos_secundarios
            revisar_objetivos_secundarios(estado)
        except Exception as e_sec:
            logger.error(f"Error al revisar Marca/Juveniles: {e_sec}")
        try:  # v4.8.0: cantera (renovación al inicio y a mitad de temporada)
            from alpha_football.cantera import revisar_jornada as _cantera_jornada
            _cantera_jornada(estado)
        except Exception as e_can:
            logger.error(f"Error en la renovación de la cantera: {e_can}")
        try:  # v4.9.0: patrocinios (ofertas de invierno y ofertas que vencen con la ventana)
            from alpha_football import patrocinios as _patro
            _patro.revisar_jornada(estado)
        except Exception as e_pat:
            logger.error(f"Error revisando los patrocinios: {e_pat}")
        try:  # v0.4.17.0: partidas sin reloj: la gala del Balón de Oro / Sudamericano se revisa aquí
            from alpha_football import premios as _premios_j
            _premios_j.revisar_jornada(estado, frenar=False)    # sin frenar: esa marca solo la consume el reloj
        except Exception as e_prem:
            logger.error(f"Error revisando los premios: {e_prem}")
        try:  # v0.4.23.0: noticias de la jornada (rumores, generadores y purga), ya con todo lo anterior resuelto
            from alpha_football import noticias as _noticias
            _noticias.cierre_jornada(estado)
        except Exception as e_not:
            logger.error(f"Error en las noticias de la jornada: {e_not}")
        try:  # v0.4.11.0: partidos demasiado pegados → se reprograma uno y se avisa
            from alpha_football import calendario as _cal_ch
            _cal_ch.revisar_choques(estado)
        except Exception as e_cal:
            logger.error(f"Error revisando el calendario: {e_cal}")
        try:  # v0.4.12.0: lo que quedó en la agenda recibe su día (ya con los choques resueltos)
            from alpha_football import dias as _dias_fin
            if _dias_fin.activo(estado):
                _dias_fin.asignar_dias(estado)
        except Exception as e_dia:
            logger.error(f"Error asignando los días de la agenda: {e_dia}")
    except Exception as e:
        logger.error(f"Error en finalizar_jornada_liga: {e}")


# --- v0.7: menú táctico en partido (medio tiempo + cambio en vivo) ═══════════════
# v3.3.0: se borró _TACTICAS_MENU (sin uso); el selector de estilo es el de team_screen.


def _menu_tactico(screen: pygame.Surface, estado: dict, equipo: Any, alin: Any,
                  mouse_pos: tuple, click_pos: Optional[tuple], titulo: str = "",
                  key_events: Optional[list] = None) -> Optional[str]:
    """
    v2.3.6: dirección EN VIVO con la misma pantalla que "Dirección de equipo" (campo con
    los 11, banco de convocados y ficha). Reglas del partido: máx. 5 cambios, el que sale
    no vuelve a entrar, las reservas no entran; formación, táctica y cambios de puesto
    son libres. Devuelve 'reanudar' al pulsar REANUDAR (el reloj sigue en pausa mientras).
    Todo lo que se cambie aquí vale SOLO para este partido: render() restaura la
    alineación, la formación y la táctica de antes del partido al terminar.
    """
    # Foto al abrir: DESHACER vuelve a este punto (no al inicio del partido).
    if not estado.get('sim_dir_snapshot'):
        estado['sim_dir_snapshot'] = True
        estado['_original_alignment'] = list(alin.titulares)
        estado['_original_convocados'] = list(getattr(alin, 'convocados', []) or [])
        estado['_original_formacion'] = alin.formacion
        estado['_original_estilo'] = equipo.estilo_dt
        estado['_original_mentalidad'] = getattr(equipo, 'mentalidad', 'normal')
        estado['_original_subs'] = int(estado.get('sim_subs_realizadas', 0) or 0)
        estado['_original_salieron'] = list(estado.get('sim_salieron', []) or [])
    try:
        from alpha_football.ui.team_screen import _render_direccion
        res = _render_direccion(screen, estado, equipo, alin, False, False, 'reanudar',
                                mouse_pos, click_pos, en_partido=True,
                                key_events=key_events if key_events is not None else [])   # v4.2.0
    except Exception as e_dir:
        logger.error(f"Error en la dirección en vivo: {e_dir}")
        res = 'reanudar'
    if res == 'reanudar':
        estado.pop('sim_dir_snapshot', None)
    return res


def _ments(local: Any, visitante: Any, user_eq: Any) -> dict:
    """v2.5.0: mentalidad para el motor: la del user fija, la del rival la decide la IA."""
    ml = mv = 'ia'
    if user_eq is not None:
        m = getattr(user_eq, 'mentalidad', 'normal') or 'normal'
        uid = getattr(user_eq, 'id', None)
        if user_eq is local or (uid is not None and uid == getattr(local, 'id', None)):
            ml = m
        elif user_eq is visitante or (uid is not None and uid == getattr(visitante, 'id', None)):
            mv = m
    return {'ment_l': ml, 'ment_v': mv}


FILAS_PENALES = 11      # caben once cobradores


def _rects_tira_mentalidad() -> list:
    """v2.5.0: los 5 botones de mentalidad de la columna de mando."""
    return PV.rects_mentalidad()


def _cambiar_mentalidad_en_vivo(estado: dict, user_eq: Any, local: Any, visitante: Any,
                                nueva: str, minuto: int) -> None:
    """
    v2.5.0: cambia la mentalidad del user sin pausar y re-simula el resto de la mitad en
    curso desde el minuto actual (mismo mecanismo que el REANUDAR del ajuste táctico).
    """
    from alpha_football.engine import NOMBRE_MENTALIDAD
    user_eq.mentalidad = nueva
    _resimular(estado, local, visitante, user_eq, minuto)
    estado.setdefault('sim_comentarios', []).append(
        f"Min {minuto}: » DT: mentalidad {NOMBRE_MENTALIDAD.get(nueva, nueva)}")


MINUTOS_BANCA = 5        # cada cuánto vuelve a mirar el segundo entrenador aunque no pase nada
MINUTOS_AVISO_PLAN = 8   # lo que dura el «¡Cambiaron!» con lo que él vio


def _banca(estado: dict, user_eq: Any, local: Any, visitante: Any, minuto: int) -> Optional[dict]:
    """Lo que dice el segundo entrenador. Solo se vuelve a pensar si algo cambió o pasaron unos minutos."""
    lado, ctx = _lado_user(local, user_eq), estado.get('sim_ctx')
    if lado is None or ctx is None:
        return None
    gl, gv = estado.get('sim_goles_l', 0), estado.get('sim_goles_v', 0)
    usados = int(estado.get('sim_consejos', 0) or 0)
    marca = (id(ctx), usados, gl, gv, minuto // MINUTOS_BANCA, repr(ctx.planes), repr(ctx.estilos), repr(getattr(user_eq, 'ordenes', None)),
             user_eq.estilo_dt, getattr(getattr(user_eq, 'alineacion_activa', None), 'formacion', ''),
             tuple(id(j) for l in 'lv' for j in ctx.en_cancha.get(l, [])))
    guardada = estado['sim_banca_vista'] = estado.get('sim_banca')       # lo del cuadro anterior: eso es lo que ve quien pulsa
    if not guardada or guardada['marca'] != marca:
        from alpha_football import ciudad, ordenes
        try:
            datos = ordenes.banca(ctx, local, visitante, lado, gl - gv if lado == 'l' else gv - gl, minuto,
                                  ciudad.nivel_analisis(estado), usados)
        except Exception as e:
            logger.error(f"El segundo entrenador se quedó callado: {e}", exc_info=True)
            datos = {'lectura': ["No les encuentro nada raro."], 'consejos': []}
        guardada = estado['sim_banca'] = {'marca': marca, 'datos': datos}
    return guardada['datos']


def _hacer_caso(estado: dict, user_eq: Any, local: Any, visitante: Any, i: int, minuto: int) -> None:
    """Pone el consejo `i` y vuelve a jugar lo que falta de la mitad. Vale solo para este partido (_restaurar_alineacion)."""
    from alpha_football import ordenes
    lista = ((estado.pop('sim_banca_vista', None) or {}).get('datos') or {}).get('consejos', [])     # lo que se estaba leyendo, no lo recién pensado
    if i >= len(lista) or int(estado.get('sim_consejos', 0) or 0) >= ordenes.max_consejos():
        return
    estado.pop('sim_banca', None)                       # ya se usó: hasta que no se vea el siguiente no se puede volver a pulsar
    ordenes.aplicar(user_eq, lista[i]['cambio'])
    estado['sim_consejos'] = int(estado.get('sim_consejos', 0) or 0) + 1
    _resimular(estado, local, visitante, user_eq, minuto)
    linea = f"Min {minuto}: » DT: {lista[i]['titulo']}"
    estado.setdefault('sim_comentarios', []).append(linea)
    estado.setdefault('sim_filas', {})[linea] = 'orden'
    estado['sim_cambiaron'] = None


def _cambio_pedido(estado: dict, user_eq: Any, local: Any, visitante: Any, minuto: int) -> Optional[dict]:
    """El cambio que pide el segundo entrenador. Se piensa una vez por minuto: el botón hace justo lo que se lee."""
    lado, ctx = _lado_user(local, user_eq), estado.get('sim_ctx')
    if lado is None or ctx is None or getattr(user_eq, 'alineacion_activa', None) is None:
        return None
    subs = int(estado.get('sim_subs_realizadas', 0) or 0)
    marca = (id(ctx), minuto, subs, len(estado.get('sim_eventos_procesados', []) or []), tuple(id(j) for j in ctx.en_cancha.get(lado, [])))
    guardado = estado.get('sim_cambio_pedido')
    if not guardado or guardado['marca'] != marca:
        from alpha_football import ordenes
        try:
            dato = ordenes.cambio_sugerido(ctx, user_eq, lado, minuto, subs)
        except Exception as e:
            logger.error(f"El segundo entrenador no supo qué cambio pedir: {e}", exc_info=True)
            dato = None
        guardado = estado['sim_cambio_pedido'] = {'marca': marca, 'dato': dato}
    return guardado['dato']


def _hacer_cambio_pedido(estado: dict, user_eq: Any, local: Any, visitante: Any, minuto: int) -> None:
    """Tecla 8: hace ese cambio (cuenta entre los cinco) y vuelve a jugar lo que falta de la mitad."""
    pedido = _cambio_pedido(estado, user_eq, local, visitante, minuto)
    if not pedido:
        return
    try:
        alin, js = user_eq.alineacion_activa, list(user_eq.jugadores)
        sale = next(i for i, x in enumerate(js) if x is pedido['sale'])
        entra = next(i for i, x in enumerate(js) if x is pedido['entra'])
        F.intercambiar(alin, ('campo', alin.titulares.index(sale)), ('banco', alin.convocados.index(entra)))
    except Exception as e:
        logger.error(f"No se pudo hacer el cambio pedido: {e}")
        return
    estado['sim_salieron'] = sorted(set(estado.get('sim_salieron', []) or []) | {sale})
    estado['sim_subs_realizadas'] = int(estado.get('sim_subs_realizadas', 0) or 0) + 1
    _resimular(estado, local, visitante, user_eq, minuto)
    linea = f"Min {minuto}: » DT: entra {pedido['entra'].nombre_completo} por {pedido['sale'].nombre_completo}"
    estado.setdefault('sim_comentarios', []).append(linea)
    estado.setdefault('sim_filas', {})[linea] = 'orden'


# v4.1.0: pausas del reloj en vivo. La del gol dura lo que su página (gol_animado.py) y un respiro para volver al partido.
MS_VUELVE_DEL_GOL = 450
MS_ESPERA_GOL = 900      # lo más que espera la página a que estén sus dibujos (un gol al minuto 1)
MS_SIN_SALTAR = 350      # un clic que ya iba en camino cuando cayó el gol no se lo salta
# duración de cada aviso; NO depende de la velocidad del reloj (en x5 duraban 0.2 s y parecían saltarse solos)
PAUSA_MS = {'roja': 3500, 'lesion': 3500, 'amarilla': 2500, 'incidente': 3000}


def _lineas_incidente(minuto: int, ev: dict) -> list:
    """[(línea, clase)] de un incidente: lo que pasó y lo que cambió (el relato las acomoda)."""
    return [(f"Min {minuto}: (!) {ev['detalle']}", 'incidente'), (f"Min {minuto} » {ev['consecuencia']}", 'consecuencia')]


def _poner_velocidad(estado: dict, factor: int) -> None:
    estado['sim_velocidad_factor'] = factor
    estado['sim_speed'] = max(40, MS_POR_MINUTO // factor)


def _lado_user(local: Any, user_eq: Any) -> Optional[str]:
    if user_eq is None:
        return None
    return 'l' if getattr(user_eq, 'id', None) == getattr(local, 'id', None) else 'v'


def _resimular(estado: dict, local: Any, visitante: Any, user_eq: Any, minuto: int,
               fin: Optional[int] = None) -> None:
    """
    v4.1.0: re-simula desde `minuto + 1` hasta el fin de la mitad (o `fin`) partiendo del estado
    REVELADO del partido (estado['sim_ctx']): un expulsado o lesionado ya visto no vuelve. Los
    cambios que el user hizo en el menú táctico entran primero al ctx revelado (eventos 'cambio').
    """
    from alpha_football.engine import simular_rango, _once_titular, evento_cambio
    from alpha_football import partido_ctx as PCX
    fin = fin if fin is not None else (45 if minuto < 45 and estado.get('sim_estado') != 'segundo_tiempo' else int(estado.get('sim_fin', 90)))   # v4.4.0
    ctx = estado.get('sim_ctx')
    previos = [e for e in estado.get('sim_eventos', []) if e['minuto'] <= minuto]
    try:
        lado = _lado_user(local, user_eq)
        if ctx is not None and lado is not None:
            salen, entran = PCX.resincronizar_user(ctx, lado, _once_titular(user_eq), minuto, user_eq)
            for s_, e_ in zip(salen, entran):
                ev = evento_cambio(minuto, lado, user_eq, s_, e_, ya_fuera=True)
                ev['_aplicado'] = True
                ctx.cambios[lado] = ctx.cambios.get(lado, 0) + 1
                previos.append(ev)
                estado.setdefault('sim_eventos_procesados', []).append(ev)
        nuevos = []
        if minuto < fin:
            if ctx is not None:                                  # lo que se había simulado de aquí en adelante ya no va
                ctx.posesion = {m: p for m, p in ctx.posesion.items() if m <= minuto}
            ctx_sim = ctx.copia() if ctx is not None else None
            _gl, _gv, nuevos = simular_rango(
                local, visitante, minuto + 1, fin, mult=estado.get("sim_suerte"),
                goles_previos=(estado.get("sim_goles_l", 0), estado.get("sim_goles_v", 0)),
                ctx=ctx_sim,
                **_ments(local, visitante, user_eq))
            if ctx is not None and ctx_sim is not None:
                ctx.posesion.update(ctx_sim.posesion)        # la pantalla solo enseña hasta el minuto que va
                # los cambios que planea la IA quedan fijos: otra re-simulación no los vuelve a sortear
                for lado_ia, n_cambios in ctx_sim.objetivo_cambios.items():
                    ctx.objetivo_cambios.setdefault(lado_ia, n_cambios)
        estado['sim_eventos'] = previos + nuevos
    except Exception as e_resim:
        logger.error(f"Error al re-simular el partido en vivo: {e_resim}")
    PV.adelantar(estado, local, visitante, minuto, mio=_lado_user(local, user_eq))      # cambió lo que viene: a dibujarlo


def _pausar(estado: dict, tipo: str, texto: str, gol: Optional[dict] = None, previa: Optional[dict] = None) -> None:
    """v4.1.0: detiene el reloj con la viñeta de lo que pasó (Enter/Espacio lo salta). Si ya hay uno en
    pantalla (dos incidencias en el mismo minuto), el nuevo espera su turno en la cola."""
    aviso = {'tipo': tipo, 'texto': texto, 'vineta': estado.get('sim_vineta'), 'gol': gol, 'previa': previa}
    if pygame.time.get_ticks() < estado.get('sim_pausa_hasta', 0) and estado.get('sim_aviso'):
        estado.setdefault('sim_avisos_cola', []).append(aviso)
        return
    _mostrar_aviso(estado, aviso)


def _previa_de(estado: dict, ev: dict, minuto: int) -> Optional[dict]:
    """La jugada de ese gol y lo que se sabía justo antes: mientras se ve, ni el marcador ni el relato la adelantan."""
    try:
        v = PV.vineta_previa(ev, estado.get('sim_ctx'))
    except Exception as e:
        logger.error(f"No se pudo armar la jugada del gol: {e}", exc_info=True)
        return None
    linea = [f"Min {minuto}: {ev['previa']}"] if ev.get('previa') else []
    return {'vineta': v, 'comentarios': estado['sim_comentarios'] + linea, 'eventos': estado['sim_eventos_procesados'][:-1]} if v else None


def _mostrar_aviso(estado: dict, aviso: dict) -> None:
    estado['sim_aviso'] = aviso
    if aviso.get('vineta'):
        estado['sim_vineta'] = aviso['vineta']
    ahora, ms = pygame.time.get_ticks(), PAUSA_MS.get(aviso.get('tipo'), 2500)
    if aviso.get('gol'):                      # se abre su página (si había otro aviso, cuando le toca)
        ms = GA.duracion(aviso['gol'], bool(estado.get('animaciones', True))) + round(MS_VUELVE_DEL_GOL * aviso['gol']['k'])
        estado['sim_flash_goles'], estado['sim_gol_desde'], estado['sim_gol_vineta'] = 1, ahora, aviso['gol']
        previa = aviso.get('previa') if estado.get('animaciones', True) and not manga.LECTURA['quieto'] else None
        estado['sim_gol_previa'] = previa         # primero se ve cómo se armó
        estado['sim_gol_espera'] = ahora + MS_ESPERA_GOL + (PV.dura_previa(estado, previa['vineta']) if previa else 0)
    estado['sim_pausa_hasta'] = ahora + ms
    PSO.aviso(estado, aviso.get('tipo'))


MINUTOS_VINETA = 5       # lo que dura en pantalla una jugada antes de volver al juego corrido
# lo que no merece tapar la viñeta de una jugada del mismo minuto
_VINETA_MENOR = ('mentalidad', 'plan', 'estilo', 'cambio', 'envion', 'ambiente', 'falta')


def _nueva_vineta(estado: dict, ev: dict) -> None:
    v = estado.get('sim_vineta')
    if v and v.get('minuto') == ev.get('minuto') and ev.get('tipo') in _VINETA_MENOR:
        return
    estado['sim_vineta'] = PV.vineta_de(ev, estado.get('sim_ctx'))


def _siguiente_aviso(estado: dict) -> bool:
    """Pasa al próximo aviso de la cola (al vencer o al saltar el actual). True si mostró otro."""
    cola = estado.get('sim_avisos_cola') or []
    if not cola:
        return False
    _mostrar_aviso(estado, cola.pop(0))
    return True


def _selector_cambio(screen: pygame.Surface, estado: dict, user_eq: Any, local: Any, visitante: Any,
                     teclas: list, mouse_pos: tuple, click_pos: Optional[tuple]) -> None:
    """
    v4.1.0: se lesionó un jugador del user y le quedan cambios: elige quién entra (↑/↓ + Enter o
    clic). Aplica el cambio en la alineación, lo suma al ctx revelado y re-simula el resto de la mitad.
    """
    from alpha_football.engine import suplentes_disponibles, evento_cambio
    from alpha_football.partido_ctx import aplicar_evento
    ctx = estado.get('sim_ctx')
    lado = _lado_user(local, user_eq)
    lesionado = ctx.jugadores.get(estado.get('sim_cambio_forzado')) if ctx is not None else None
    cands = suplentes_disponibles(ctx, lado, user_eq) if lesionado is not None else []
    # primero los de su mismo puesto, luego por media
    cands = sorted(cands, key=lambda j: (j.posicion != getattr(lesionado, 'posicion', ''), -j.overall))[:10]
    if lesionado is None or not cands:
        estado['sim_cambio_forzado'] = None
        return
    sel = max(0, min(int(estado.get('sim_cambio_sel', 0) or 0), len(cands) - 1))
    elegido = None
    for k in teclas:
        if k == pygame.K_DOWN:
            sel = (sel + 1) % len(cands)
        elif k == pygame.K_UP:
            sel = (sel - 1) % len(cands)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            elegido = cands[sel]
    for i in range(len(cands)):
        if click_pos and PV.fila_selector(i).collidepoint(click_pos):
            elegido = cands[i]
    estado['sim_cambio_sel'] = sel
    PV.selector(screen, estado, local, visitante, lesionado, lado, cands, sel, mouse_pos)
    if elegido is None:
        return
    try:
        alin = user_eq.alineacion_activa
        js = list(user_eq.jugadores)
        idx_sale = next(i for i, x in enumerate(js) if x is lesionado)
        idx_entra = next(i for i, x in enumerate(js) if x is elegido)
        F.intercambiar(alin, ('campo', alin.titulares.index(idx_sale)), ('banco', alin.convocados.index(idx_entra)))
        salieron = set(estado.get('sim_salieron', []) or [])
        salieron.add(idx_sale)
        estado['sim_salieron'] = sorted(salieron)
        hechos = int(estado.get('sim_subs_realizadas', 0) or 0)
        estado['sim_subs_realizadas'] = hechos + 1
        minuto = estado.get('sim_minuto', 0)
        ev = evento_cambio(minuto, lado, user_eq, lesionado, elegido, ya_fuera=True, extra=hechos >= ctx.tope(lado))
        ev['_aplicado'] = True
        aplicar_evento(ctx, ev)
        estado.setdefault('sim_eventos_procesados', []).append(ev)
        estado['sim_eventos'].append(ev)
        estado.setdefault('sim_comentarios', []).append(f"Min {minuto}: {ev['detalle']}")
    except Exception as e_cf:
        logger.error(f"No se pudo hacer el cambio por lesión: {e_cf}")
    estado['sim_cambio_forzado'] = None
    _resimular(estado, local, visitante, user_eq, estado.get('sim_minuto', 0))
    estado['sim_last_tick'] = pygame.time.get_ticks()


def _snapshot_alineacion(equipo: Any, alin: Any) -> dict:
    """Foto de la alineación y la táctica del usuario ANTES del partido."""
    return {
        'titulares': list(alin.titulares),
        'convocados': list(getattr(alin, 'convocados', []) or []),
        'formacion': alin.formacion,
        'estilo': equipo.estilo_dt,
        'mentalidad': getattr(equipo, 'mentalidad', 'normal'),
        'ordenes': dict(getattr(equipo, 'ordenes', None) or {}),
    }


def _restaurar_alineacion(equipo: Any, alin: Any, foto: Optional[dict]) -> None:
    """v2.3.6: los cambios hechos en vivo solo valen para ese partido."""
    if not foto or equipo is None or alin is None:
        return
    alin.titulares = list(foto['titulares'])
    alin.convocados = list(foto['convocados'])
    alin.formacion = foto['formacion']
    equipo.estilo_dt = foto['estilo']
    equipo.mentalidad = foto.get('mentalidad', 'normal')
    if 'ordenes' in foto:
        equipo.ordenes = foto['ordenes']


def deshacer(estado: dict) -> bool:
    """Se cierra el juego en pleno partido: todo queda como antes del pitazo, con el partido por jugar. True si había uno."""
    foto = estado.pop('sim_alin_partido', None)
    if not foto:
        return False
    equipo, alin = foto['de']
    _restaurar_alineacion(equipo, alin, foto)
    equipo.cobra_libres, equipo.cobra_corners = foto['cobradores']
    if equipo is estado.get('mi_equipo') and foto['charlas'] is not None:      # lo que dijo en el descanso no cuenta
        estado['datos_carrera']['charlas'] = foto['charlas']
    return True


def aptos_penales(equipo: Any, ctx: Any) -> list:
    """Quiénes pueden patear: sin lesionados, sancionados ni los que salieron del partido por roja o lesión."""
    from alpha_football.sanciones import sancionado
    jugadores = list(getattr(equipo, 'jugadores', []) or [])
    fuera = getattr(ctx, 'fuera', set())
    aptos = [j for j in jugadores
             if id(j) not in fuera and not getattr(j, 'lesion_dias', 0) and not sancionado(j)]
    return aptos or jugadores


def once_penales(equipo: Any, ctx: Any) -> list:
    """Los que patean la tanda, del mejor al peor: solo los que terminaron en la cancha (sin partido, los once mejores)."""
    en_cancha = {id(j) for lado in getattr(ctx, 'en_cancha', {}).values() for j in lado}
    aptos = aptos_penales(equipo, ctx)
    return sorted([j for j in aptos if id(j) in en_cancha] or aptos, key=lambda j: getattr(j, 'penales', 0) or 0, reverse=True)[:11]


def _menu_penales(screen: pygame.Surface, estado: dict, user_eq: Any,
                  mouse_pos: tuple, click_pos: Optional[tuple], teclas: Optional[list] = None,
                  equipos: tuple = (None, None)) -> Optional[list]:
    """
    Selección de cobradores antes de la tanda. Pre-selecciona el top-5 por atributo
    `penales`; el usuario puede alternar (máx 5). Devuelve la lista de Jugador al
    pulsar 'DEFINIR EN PENALES'.
    """
    jugadores = list(getattr(user_eq, 'jugadores', []) or [])
    lugar = {id(j): i for i, j in enumerate(jugadores)}
    orden = [lugar[id(j)] for j in once_penales(user_eq, estado.get('sim_ctx'))]

    # Pre-selección por defecto: top-5
    if 'sim_penales_sel' not in estado:
        estado['sim_penales_sel'] = orden[:5]
    sel = estado['sim_penales_sel']

    fila_rects = [(PV.fila_penal(i), idx) for i, idx in enumerate(orden[:FILAS_PENALES])]
    btn_def = R_PENALES_DEFINIR

    # v4.2.0: teclado (cursor sobre la lista, Espacio alterna, A = los 5 mejores, Enter = DEFINIR)
    cursor = max(0, min(int(estado.get('sim_penales_cursor', 0) or 0), len(fila_rects) - 1))
    for k in teclas or []:
        if k == pygame.K_DOWN and fila_rects:
            cursor = (cursor + 1) % len(fila_rects)
        elif k == pygame.K_UP and fila_rects:
            cursor = (cursor - 1) % len(fila_rects)
        elif k == pygame.K_SPACE and fila_rects:
            click_pos = fila_rects[cursor][0].center
        elif k == pygame.K_a:
            sel[:] = orden[:5]
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) and sel:
            click_pos = btn_def.center
    estado['sim_penales_cursor'] = cursor
    PV.penales(screen, estado, *equipos, user_eq, jugadores, orden[:FILAS_PENALES], sel, cursor,
               estado.get('sim_goles_l') == estado.get('sim_goles_v'), mouse_pos)   # en una vuelta puede haber penales sin empate

    if click_pos:
        for r, idx in fila_rects:
            if r.collidepoint(click_pos):
                if idx in sel:
                    sel.remove(idx)
                elif len(sel) < 5:
                    sel.append(idx)
                break
        if btn_def.collidepoint(click_pos) and sel:
            return [jugadores[i] for i in sel]
    return None


# --- Renderizador de la Pantalla ══════════════════════════════════════════════

# v4.1.0: claves del partido en vivo que se limpian al salir
_CLAVES_SIM = ('sim_resultado', 'sim_eventos', 'sim_desarrollo', 'sim_desarrollo_done', 'sim_minuto',
               'sim_goles_l', 'sim_goles_v', 'sim_comentarios', 'sim_eventos_procesados', 'sim_estado',
               'sim_tactico_abierto', 'sim_sub_out', 'sim_ctx', 'sim_pausa_hasta', 'sim_aviso', 'sim_avisos_cola',
               'sim_cambio_forzado', 'sim_cambio_sel', 'postpartido', 'postpartido_tab', 'postpartido_scroll',
               'sim_penales_resuelto', 'sim_penales_marcador', 'sim_penales_gana_user', 'sim_penales_sel',
               'sim_penales_secuencia', 'sim_penales_cobradores_l', 'sim_penales_cobradores_v',
               'sim_ment', 'sim_rival_abierto', 'sim_filas', 'sim_vineta', 'sim_gol_desde', 'sim_gol_vineta', 'sim_gol_espera', 'sim_gol_previa', 'sim_banca', 'sim_banca_vista', 'sim_consejos', 'sim_observa', 'sim_cambio_pedido', 'sim_cambiaron', 'sim_descanso_equipo',
               'sim_penales_cursor', 'sim_charla', 'sim_charla_final', 'sim_entrada', 'sim_tanda', 'sim_pausado', 'sim_pausado_desde',
               'sim_pausado_visto', 'sim_sonido')   # la mentalidad de la IA no pasa al marcador del próximo partido


# ════════════════════════════════════════════════════════════ charla, clásico y tanda jugada
def _alternar_pausa(estado: dict) -> None:
    """Pausa manual (P). No es sim_pausa_hasta, que es la pausa corta de los avisos."""
    estado['sim_pausado'] = not estado.get('sim_pausado')
    estado['sim_pausado_desde'] = estado['sim_pausado_visto'] = pygame.time.get_ticks()


def _correr_relojes(estado: dict, local: Any, visitante: Any) -> None:
    """En pausa, cada cuadro corre las marcas de tiempo lo que acaba de pasar: nada avanza y al seguir
    todo continúa donde iba (reloj, aviso, página del gol y viñeta)."""
    ahora = pygame.time.get_ticks()
    ms = ahora - estado.get('sim_pausado_visto', ahora)
    estado['sim_pausado_visto'] = ahora
    for k in ('sim_last_tick', 'sim_pausa_hasta', 'sim_gol_desde', 'sim_gol_espera'):
        if estado.get(k):
            estado[k] += ms
    if (estado.get('sim_gol_desde') or 0) > ahora:       # el gol empezó a mitad del cuadro anterior: en el futuro se cerraría solo
        estado['sim_gol_desde'] = ahora
    PV.correr(estado, local, visitante, ms)


def _abrir_entrada(estado: dict, local: Any, visitante: Any, match_mode: str) -> None:
    """Clásicos y enemigos entran distinto. Nunca lanza: sin entrada el partido arranca como siempre."""
    try:
        from alpha_football import rivalidades as RV
        tipo = RV.tipo(estado, local, visitante) if match_mode != 'amistoso' else ''
        if tipo:
            from alpha_football.ui import entrada_clasico as EC
            reparto = PV._partido(estado, local, visitante)['reparto']
            estado['sim_entrada'] = EC.abrir(estado, local, visitante, tipo, reparto, tuple(reparto.capitanes[l] for l in 'lv'))
    except Exception as e:
        logger.error(f"No se pudo armar la entrada del clásico: {e}", exc_info=True)


def _eventos_simples() -> tuple:
    """(teclas, clic) del cuadro, para las escenas que ocupan toda la pantalla antes del pitazo."""
    teclas, clic = [], None
    for ev in pygame.event.get():
        if ev.type == pygame.KEYDOWN:
            teclas.append(ev.key)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            clic = ev.pos
        elif ev.type == pygame.QUIT:
            pygame.event.post(ev)
            break
    return teclas, clic


def _entrada_clasico(screen: pygame.Surface, estado: dict) -> bool:
    """Un cuadro de la entrada; True cuando ya se puede jugar."""
    from alpha_football.ui import entrada_clasico as EC
    try:
        listo = EC.paso(screen, estado['sim_entrada'], estado, *_eventos_simples())
    except Exception as e:
        logger.error(f"Error en la entrada del clásico: {e}", exc_info=True)
        listo = True
    if listo:
        estado.pop('sim_entrada', None)
    return bool(listo)


def _abrir_charla(estado: dict, local: Any, visitante: Any, user_eq: Any) -> bool:
    """En los partidos importantes el descanso termina en el vestuario. False si no toca (se sigue al segundo tiempo)."""
    try:
        from alpha_football import charla as CH
        if not CH.es_grande(estado, local, visitante, estado.get('match_mode') or 'liga'):
            return False
        from alpha_football.ui import charla_screen as CS
        lado = _lado_user(local, user_eq)
        rival, ctx = visitante if lado == 'l' else local, estado['sim_ctx']
        dif = (estado['sim_goles_l'] - estado['sim_goles_v']) * (1 if lado == 'l' else -1)
        estado['sim_charla'] = CS.abrir(estado, 'descanso', ctx.en_cancha.get(lado, []), rival, dif, CH.favorito(user_eq, rival),
                                        PV._partido(estado, local, visitante)['reparto'], lado,
                                        CH.contextos(estado, local, visitante, estado.get('match_mode') or 'liga'))
        return True
    except Exception as e:
        logger.error(f"No se pudo abrir la charla: {e}", exc_info=True)
        return False


def _charla_descanso(screen: pygame.Surface, estado: dict, local: Any, visitante: Any, user_eq: Any, teclas: list, clic, mouse_pos) -> bool:
    """Un cuadro de la charla; True cuando el equipo vuelve a la cancha."""
    from alpha_football import charla as CH
    from alpha_football.ui import charla_screen as CS
    d = estado['sim_charla']

    def decir(tono):
        r = CH.dar(estado, estado['sim_ctx'], _lado_user(local, user_eq), tono, 'descanso', d['dif'], d['fav'], 45)
        estado['sim_comentarios'].append(f"Charla del descanso ({CH.NOMBRE[tono].lower()}): {r['texto']}")
        return r
    try:
        listo = CS.paso(screen, d, estado, teclas, clic, mouse_pos, decir)
    except Exception as e:
        logger.error(f"Error en la charla del descanso: {e}", exc_info=True)
        listo = True
    if listo:
        estado['sim_charla'] = None             # la clave queda: solo hay una charla por descanso
    return listo


def _abrir_charla_final(estado: dict, match_mode: str, partido: Any, local: Any, visitante: Any, user_eq: Any) -> bool:
    """Con el descenso encima, antes de irse se habla en el vestuario. False si no toca."""
    try:
        from alpha_football import charla as CH
        from alpha_football import partido_ctx as PCX
        sit = CH.situacion_descenso(estado, partido, match_mode) if user_eq is not None else None
        if not sit:
            return False
        from alpha_football.ui import charla_screen as CS
        lado = _lado_user(local, user_eq)
        rival = visitante if lado == 'l' else local
        ctx = estado.get('sim_ctx')
        minutos = PCX.minutos_por_id(ctx, lado) if ctx is not None else {}
        visibles = sorted(user_eq.jugadores, key=lambda j: (-minutos.get(j.id, 0), -int(getattr(j, 'overall', 0) or 0)))[:12]
        goles = (estado['sim_goles_l'], estado['sim_goles_v'])
        marcador = goles if lado == 'l' else goles[::-1]
        d = CS.abrir_final(estado, sit, visibles, rival, marcador, PV._partido(estado, local, visitante)['reparto'], lado)
        d.update(minutos=minutos, jornada=partido.jornada)
        estado['sim_charla_final'] = d
        CH.marcar_descenso(estado, sit, partido.jornada)
        return True
    except Exception as e:
        logger.error(f"No se pudo abrir la charla final: {e}", exc_info=True)
        return False


def _charla_final(screen: pygame.Surface, estado: dict, user_eq: Any, teclas: list, clic, mouse_pos) -> bool:
    """Un cuadro de la charla final; True cuando toca irse al bus."""
    from alpha_football import charla as CH
    from alpha_football.ui import charla_screen as CS
    d = estado['sim_charla_final']

    def decir(op):
        gf, gc = d['marcador']
        return CH.dar_final(estado, d['sit'], op, user_eq.jugadores, d['once'], d['minutos'], 'g' if gf > gc else 'p' if gf < gc else 'e')
    try:
        return CS.paso(screen, d, estado, teclas, clic, mouse_pos, decir)
    except Exception as e:
        logger.error(f"Error en la charla final: {e}", exc_info=True)
        return True


def _abrir_tanda(estado: dict, local: Any, visitante: Any, user_eq: Any, cobradores: list) -> bool:
    """La tanda jugada: tus cinco primero y luego el resto. False si no se pudo (se resuelve sola, como antes)."""
    try:
        from alpha_football import tanda
        from alpha_football.ui import penales_vivo
        ctx, lado = estado.get('sim_ctx'), _lado_user(local, user_eq)
        rival = visitante if lado == 'l' else local
        mios = list(cobradores) + [j for j in once_penales(user_eq, ctx) if not any(j is c for c in cobradores)]
        portero = lambda l: next((j for j in ctx.en_cancha.get(l, []) if getattr(j, 'posicion', '') == 'POR'), None)
        t = tanda.nueva(mios, once_penales(rival, ctx), portero(lado), portero('v' if lado == 'l' else 'l'))
        estado['sim_tanda'] = penales_vivo.abrir(estado, t, local, visitante, lado, PV._partido(estado, local, visitante)['reparto'])
        estado['sim_tanda']['lluvia'] = PV.llueve(estado)
        return True
    except Exception as e:
        logger.error(f"No se pudo abrir la tanda jugada: {e}", exc_info=True)
        return False


def _jugar_tanda(screen: pygame.Surface, estado: dict, teclas: list, clic, mouse_pos) -> None:
    from alpha_football import tanda
    from alpha_football.ui import penales_vivo
    d = estado['sim_tanda']
    try:
        listo = penales_vivo.paso(screen, d, estado, teclas, clic, mouse_pos)
    except Exception as e:
        logger.error(f"Error en la tanda jugada: {e}", exc_info=True)
        tanda.resolver(d['t'])
        listo = True
    if not listo:
        return
    t = d['t']
    a, b = tanda.marcador(t)
    patearon = lambda mio: list(dict.fromkeys(getattr(x['jugador'], 'apellido', '?') for x in t['tiros'] if x['mio'] is mio))
    estado.update(sim_penales_resuelto=True, sim_penales_marcador=f"{a}-{b}", sim_penales_gana_user=a > b, sim_penales_secuencia=tanda.secuencia(t),
                  sim_penales_cobradores_l=patearon(True), sim_penales_cobradores_v=patearon(False))
    estado.pop('sim_penales_sel', None)
    estado.pop('sim_tanda', None)
    estado['sim_comentarios'].append(f"¡Definición por penales {a}-{b}!")


def _arrancar_a_mitad(estado: dict, local: Any, visitante: Any, user_eq: Any) -> None:
    """Un reto puede arrancar con el partido empezado: minuto, marcador y lo que falta por jugar."""
    from alpha_football import retos as RT
    d = estado['reto_partido']
    p = RT.partido(d['t'], d['ref'])
    a = RT.arranque(p)
    if not a:
        return
    estado['sim_ctx'].posesion.clear()              # lo de antes de que entraras no se jugó
    previos = RT.goles_previos_eventos(d['t'], p, local, visitante)
    mins = {j.id: a['min'] for j in _once_de(user_eq)} if user_eq is not None else {}
    estado.update(sim_eventos=list(previos), sim_eventos_procesados=list(previos), sim_minuto=a['min'],
                  sim_goles_l=a['gl'], sim_goles_v=a['gv'], sim_estado='segundo_tiempo', sim_minuto_por_jugador=mins)
    estado['sim_comentarios'].append(f"Entras en el minuto {a['min']}: {local.corto} {a['gl']} - {a['gv']} {visitante.corto}.")
    _resimular(estado, local, visitante, user_eq, a['min'], int(estado.get('sim_fin', 90)))


def _sin_ganador(estado: dict, match_mode: str, goles_l: int, goles_v: int) -> bool:
    """¿El partido decide una llave y con ese marcador no pasa nadie? A los 90 pide prórroga; al final de ella, penales."""
    try:
        if PA.info(estado):
            return not estado.get('sim_desarrollo_done') and PA.necesita_penales(estado, goles_l, goles_v)
        if match_mode == 'copa':
            from alpha_football.ui.copa_screen import necesita_penales
            return necesita_penales(estado, goles_l, goles_v)
    except Exception as e:
        logger.error(f"No se pudo saber si hay desempate: {e}", exc_info=True)
    return False


def _a_la_prorroga(estado: dict) -> int:
    """Empate a los 90: el reloj queda listo para la media hora extra, con un cambio más. Devuelve el minuto."""
    estado['sim_minuto'] = RJ.INICIO
    estado['sim_ctx'].a_la_prorroga()
    estado['sim_fin'] = estado['sim_ctx'].fin
    estado['sim_comentarios'].append(f"Min {RJ.INICIO}: ¡Empate! Se juega la prórroga: media hora y un cambio más.")
    return RJ.INICIO


def _once_de(equipo: Any) -> list:
    from alpha_football.engine import _once_titular
    return _once_titular(equipo)


def _cerrar_partido_vivo(estado: dict, match_mode: str, liga: Any, mi_equipo: Any, partido: Any,
                         local: Any, visitante: Any, user_eq: Any, user_alin: Any,
                         goles_l: int, goles_v: int) -> None:
    """
    v4.1.0: al terminar el partido en vivo: notas finales, desarrollo de ambos equipos con los
    goleadores/notas reales, físico y correo del user, y el cierre de la jornada (liga) o el
    registro del resultado (copa) ANTES del post-partido, para que la tabla ya muestre dónde quedas.
    """
    from alpha_football import partido_ctx as PCX
    from alpha_football.ui import postpartido as PP
    ctx = estado.get('sim_ctx')
    notas = PCX.notas_finales(ctx, goles_l, goles_v) if ctx is not None else {}
    pos_antes = None

    def restaurar():
        # la alineación de antes del partido vuelve ANTES de cerrar la jornada: una venta por
        # cláusula o quiebra al cerrar reindexa la plantilla y la foto de índices quedaría vieja
        if 'sim_alin_partido' not in estado:
            return
        try:
            _restaurar_alineacion(user_eq, user_alin, estado.pop('sim_alin_partido', None))
        except Exception as e_rest:
            logger.error(f"No se pudo restaurar la alineación previa al partido: {e_rest}")

    try:
        if (match_mode != 'amistoso' and mi_equipo is not None and ctx is not None
                and mi_equipo.id in (local.id, visitante.id)):
            from alpha_football.desarrollo import desarrollar_plantilla_post_partido
            user_is_local = mi_equipo.id == local.id
            lu, lr = ('l', 'v') if user_is_local else ('v', 'l')
            from alpha_football import fantasia
            fantasia.tras_partido(estado, ctx, estado.get('sim_eventos', []), local, visitante, goles_l, goles_v)
            st_l, st_v = PCX.stats_de_equipo(ctx, notas, 'l'), PCX.stats_de_equipo(ctx, notas, 'v')
            if match_mode == 'copa':
                # v3.8.0: en copa no se tocan las estadísticas de liga (van a copa['stats'])
                from alpha_football.ui.copa_screen import desarrollo_copa
                rep_l = desarrollo_copa(local, goles_l, goles_v, stats_partido=st_l)
                rep_v = desarrollo_copa(visitante, goles_v, goles_l, stats_partido=st_v)
            else:
                rep_l = desarrollar_plantilla_post_partido(local, goles_l, goles_v, stats_partido=st_l)
                rep_v = desarrollar_plantilla_post_partido(visitante, goles_v, goles_l, stats_partido=st_v)
            estado['sim_desarrollo'] = rep_l if user_is_local else rep_v
            try:  # v3.1.0: físico, moral y correo del partido del user
                from alpha_football.vestuario import post_partido_user
                post_partido_user(estado, mi_equipo, visitante if user_is_local else local,
                                  goles_l if user_is_local else goles_v,
                                  goles_v if user_is_local else goles_l,
                                  estado['sim_desarrollo'] or [], PCX.minutos_por_id(ctx, lu),
                                  incidencias=PCX.incidencias_de(ctx, lu, mi_equipo),
                                  incidencias_rival=PCX.incidencias_de(ctx, lr, visitante if user_is_local else local),
                                  minutos_rival=PCX.minutos_por_id(ctx, lr), puestos=PCX.puestos_por_id(ctx, lu),
                                  penales=estado.get('sim_penales_marcador') if estado.get('sim_penales_resuelto') else None)
            except Exception as e_ves:
                logger.error(f"Error de vestuario tras el partido en vivo: {e_ves}")
            restaurar()
            if match_mode == 'copa':
                try:
                    from alpha_football.ui.copa_screen import registrar_stats_copa, registrar_resultado_copa
                    registrar_stats_copa(estado, getattr(local, 'nombre', ''), goles_v, rep_l)
                    registrar_stats_copa(estado, getattr(visitante, 'nombre', ''), goles_l, rep_v)
                    pen_user = estado.get('sim_penales_marcador') if estado.get('sim_penales_resuelto') else None
                    registrar_resultado_copa(estado, goles_l, goles_v, pen_user, ctx.prorroga)
                    from alpha_football import calendario as _cal_copa      # v0.4.11.0
                    _cal_copa.tras_partido_copa_user(estado)
                except Exception as e_reg:
                    logger.error(f"Error al registrar el partido de copa: {e_reg}")
            else:
                pos_antes = PP.posicion_liga(liga, mi_equipo.id)
                finalizar_jornada_liga(estado, liga, mi_equipo, partido, goles_l, goles_v)
    except Exception as e_dev:
        logger.error(f"Error al cerrar el partido en vivo: {e_dev}")
    restaurar()   # amistoso o sin carrera: igual se deja la alineación como estaba
    pen = estado.get('sim_penales_marcador') if estado.get('sim_penales_resuelto') else None
    mi_equipo = estado.get('amis_mio') or mi_equipo
    if pen and mi_equipo is not None and mi_equipo.id == visitante.id:
        # el marcador de la tanda está en el punto de vista del user; el título va local-visitante
        partes = str(pen).split('-')
        if len(partes) == 2:
            pen = f"{partes[1].strip()}-{partes[0].strip()}"
    if PA.info(estado):
        pen = PA.anotar_vivo(estado, goles_l, goles_v, ctx, pen)
    PP.armar_datos(estado, match_mode, local, visitante, goles_l, goles_v, ctx, notas,
                   estado.get('sim_eventos', []), penales=pen, pos_antes=pos_antes)


def _salir_partido(estado: dict, match_mode: str) -> str:
    """v4.1.0: limpia el partido en vivo y devuelve la pantalla de destino."""
    for k in _CLAVES_SIM:
        estado.pop(k, None)
    if match_mode == 'amistoso':
        if PA.info(estado):
            return PA.salir(estado)
        # Fase 6: amistoso sin consecuencias; limpiar y volver al menú.
        for k in ('match_mode', 'amis_local', 'amis_visitante', 'amistoso_liga'):
            estado.pop(k, None)
        return "menu"
    if match_mode == 'copa':
        for k in ('match_mode', 'partido_local_obj', 'partido_visitante_obj', 'partido_copa_dict',
                  'partido_copa_bracket_fase'):
            estado.pop(k, None)
        estado['hub_tab'] = 'inicio'   # v2.4.0: la copa se juega desde Inicio
    return "league_screen"


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Con un partido de copa en curso, las sanciones que cuentan son las de copa (sanciones.py)."""
    from alpha_football.sanciones import en_competicion
    from alpha_football.torneo_libre import cancha
    with en_competicion('copa' if estado.get('match_mode') == 'copa' else 'liga'), \
            cancha((PA.info(estado) or {}).get('t')):
        return _render(screen, estado)


def _render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """
    Simula y anima el partido en vivo.
    Retorna "league_screen" al terminar, o None para seguir en pantalla.
    """
    try:
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')
        # v0.8.4: `or 'liga'` (no el default de .get) porque una nueva carrera deja
        # estado['match_mode'] = None y .get(..., 'liga') devolvería None, no el default.
        match_mode = estado.get('match_mode') or 'liga'

        if match_mode == 'copa':
            local = estado.get('partido_local_obj')
            visitante = estado.get('partido_visitante_obj')
            partido = estado.get('partido_copa_dict')
            if not partido:
                class StubPartido:
                    local_id = local.id if local else "local"
                    visitante_id = visitante.id if visitante else "visitante"
                    goles_local = 0
                    goles_visitante = 0
                    jugado = False
                partido = StubPartido()
        elif match_mode == 'amistoso':
            # Fase 6: partido suelto, sin impacto en liga/copa/carrera.
            local = estado.get('amis_local')
            visitante = estado.get('amis_visitante')
            partido = None
        else:
            partido = estado.get('partido_actual')
            if not liga or not mi_equipo or not partido:
                logger.error("Faltan datos para simular el partido en el estado.")
                return "league_screen"
            local = next((e for e in liga.equipos if e.id == partido.local_id), None)
            visitante = next((e for e in liga.equipos if e.id == partido.visitante_id), None)

        if not local or not visitante:
            logger.error("No se encontraron los equipos del partido.")
            if match_mode == 'copa':
                estado['hub_tab'] = 'inicio'   # v2.4.0
                return "league_screen"
            if match_mode == 'amistoso':
                return "menu"
            return "league_screen"

        # v0.7: equipo que el usuario controla en este partido (menús tácticos / penales).
        user_eq = None
        if mi_equipo and mi_equipo.id in (local.id, visitante.id):
            user_eq = mi_equipo
        elif match_mode == 'amistoso':
            # en un torneo manejas tu club (o ninguno, y solo miras)
            user_eq = estado.get('amis_mio') if PA.info(estado) else local
        user_alin = None
        if user_eq is not None:
            user_alin = getattr(user_eq, 'alineacion_activa', None)
            if user_alin is None:
                from alpha_football.models import alineacion_por_defecto
                user_alin = alineacion_por_defecto(user_eq)
                user_eq.alineacion_activa = user_alin

        # 1. Simulación de la PRIMERA MITAD al entrar. La 2ª mitad se simula DESPUÉS de la
        #    charla de medio tiempo, para que la decisión táctica afecte de verdad al motor.
        if 'sim_resultado' not in estado:
            for k in _CLAVES_SIM:   # restos de un partido que no salió por _salir_partido (cierre de ventana, error)
                estado.pop(k, None)
            if match_mode != 'amistoso':
                try:
                    _depurar_titulares(user_eq, user_alin)
                except Exception as e_dep:
                    logger.error(f"No se pudieron depurar los titulares: {e_dep}")
            from alpha_football.engine import simular_rango
            from alpha_football.engine import evento_poseidos, sortear_suerte
            _poseidos: list = []
            _sl, _sv = sortear_suerte(local, visitante, poseidos=_poseidos)
            estado["sim_suerte"] = {"suerte_l": _sl, "suerte_v": _sv}  # v2.3.6: misma suerte en todo el partido
            # v4.1.0: estado REVELADO del partido; el motor simula sobre copias
            from alpha_football.partido_ctx import nuevo_estado
            from alpha_football.engine import _once_titular
            _lu = _lado_user(local, user_eq)
            estado['sim_ctx'] = nuevo_estado(local, visitante, _once_titular(local), _once_titular(visitante),
                                             auto_l=_lu != 'l', auto_v=_lu != 'v')
            from alpha_football import prensa as _prensa     # v0.4.23.0: tono agresivo de la prensa (nunca lanza)
            estado['sim_ctx'].factor_tarjetas = _prensa.factor_tarjetas(estado)
            from alpha_football import charla as _charla     # lo que dejó la charla de antes de salir
            _charla.aplicar_previa(estado, estado['sim_ctx'])
            from alpha_football import ambiente as _amb      # árbitro y clima (nunca lanza)
            _ambiente = _amb.para_partido(estado, local, visitante, match_mode)
            estado['sim_ctx'].ambiente = _ambiente
            from alpha_football import ordenes as _ordenes   # con qué plan sale el rival
            _ordenes.preparar(estado['sim_ctx'], local, visitante, _lu)
            estado['sim_fin'] = 90 + _ambiente.adicion()     # v4.4.0: minutos de adición
            estado['sim_ctx'].fin = estado['sim_fin']
            _ctx_sim = estado['sim_ctx'].copia()
            _gl1, _gv1, ev1 = simular_rango(local, visitante, 1, 45, mult=estado["sim_suerte"],
                                            ctx=_ctx_sim,
                **_ments(local, visitante, user_eq))
            estado['sim_ctx'].posesion.update(_ctx_sim.posesion)
            if _ambiente.arbitro:
                ev1.insert(0, _ambiente.evento())
            for _lado in _poseidos:
                ev1.append(evento_poseidos(_lado, local if _lado == 'l' else visitante))
                ev1.sort(key=lambda e: e['minuto'])
            estado['sim_resultado'] = True            # marca de inicialización
            estado['sim_eventos'] = ev1               # eventos a revelar (crece con la 2ª mitad)
            estado['sim_minuto'] = 0
            estado['sim_goles_l'] = 0
            estado['sim_goles_v'] = 0
            estado['sim_comentarios'] = []
            estado['sim_filas'] = {}                # línea del comentario -> tipo de evento (color de la fila)
            estado['sim_eventos_procesados'] = []
            estado['sim_estado'] = 'jugando' # 'jugando', 'medio_tiempo', 'segundo_tiempo', 'finalizado'
            estado['sim_flash_goles'] = 0 # 1 mientras se ve la página del gol
            estado['sim_ajuste_realizado'] = False
            estado['sim_pausa_hasta'] = 0          # v4.1.0: pausa con aviso (gol, tarjeta, lesión)
            estado['sim_aviso'] = None
            estado['sim_avisos_cola'] = []
            estado['sim_cambio_forzado'] = None    # v4.1.0: lesión del user pendiente de cambio
            # Velocidad de simulación: factor 1 = normal, 2 = el doble de rápido. Se conserva
            # entre partidos (estado), por eso se lee con get en vez de fijarlo siempre a 1.
            # v0.8.5: una carrera nueva deja sim_velocidad_factor=None (la clave EXISTE), por lo que
            # setdefault no lo reemplaza y `MS_POR_MINUTO // None` reventaba el partido EN VIVO
            # (devolvía al usuario al menú de carrera). Normalizamos con `or 1`.
            factor_vel = estado.get('sim_velocidad_factor') or 1
            estado['sim_velocidad_factor'] = factor_vel
            estado['sim_speed'] = max(40, MS_POR_MINUTO // factor_vel)
            estado['sim_last_tick'] = pygame.time.get_ticks()
            # v0.8.1: tracking de cambios realizados por el usuario (máx 5 por partido, como en el fútbol real).
            estado['sim_subs_realizadas'] = 0
            estado['sim_salieron'] = []
            estado.pop('sim_dir_snapshot', None)
            estado['sim_alin_partido'] = (_snapshot_alineacion(user_eq, user_alin)
                                          if user_eq is not None and user_alin is not None else None)
            if estado['sim_alin_partido']:           # lo que además se deshace si se cierra el juego a la mitad
                estado['sim_alin_partido'].update(de=(user_eq, user_alin), cobradores=(user_eq.cobra_libres, user_eq.cobra_corners),
                                                  charlas=copy.deepcopy((estado.get('datos_carrera') or {}).get('charlas')))
            # v0.8.1: tracking per-jugador para F4 (cansancio y nota).
            estado['sim_minuto_por_jugador'] = {}   # {id_jugador: minutos_en_cancha}
            estado['sim_nota_por_jugador'] = {}     # {id_jugador: nota_actual}
            estado['sim_titulares_iniciales'] = list(getattr(user_alin, 'titulares', []) or []) if user_alin else []
            # v2.3.5: banco válido al arrancar (índices corridos por ventas, lesionados).
            if user_alin and user_eq is not None:
                try:
                    F.normalizar_convocados(user_alin, user_eq.jugadores)
                except Exception as e_conv:
                    logger.error(f"No se pudieron normalizar convocados: {e_conv}")
            _abrir_entrada(estado, local, visitante, match_mode)
            if estado.get('reto_partido'):
                try:
                    _arrancar_a_mitad(estado, local, visitante, user_eq)
                except Exception as e_arr:
                    logger.error(f"No se pudo arrancar el reto a mitad de partido: {e_arr}", exc_info=True)

        if estado.get('sim_entrada'):
            if not _entrada_clasico(screen, estado):
                return None
            estado['sim_last_tick'] = pygame.time.get_ticks()
        minuto = estado['sim_minuto']
        goles_l = estado['sim_goles_l']
        goles_v = estado['sim_goles_v']
        sim_state = estado['sim_estado']
        
        # 2. Lógica del Ticker del Reloj
        if estado.get('sim_pausado'):
            _correr_relojes(estado, local, visitante)
        now = pygame.time.get_ticks()
        if (now >= estado.get('sim_pausa_hasta', 0) and estado['sim_flash_goles'] == 0
                and estado.get('sim_cambio_forzado') is None and not estado.get('sim_pausado')):
            _siguiente_aviso(estado)          # venció el aviso: si hay otro en cola, se muestra
            now = pygame.time.get_ticks()
        if (sim_state in ('jugando', 'segundo_tiempo') and estado['sim_flash_goles'] == 0
                and now >= estado.get('sim_pausa_hasta', 0)                # v4.1.0
                and estado.get('sim_cambio_forzado') is None
                and not estado.get('sim_pausado')                          # pausa manual (P)
                and not estado.get('sim_tactico_abierto')
                and not estado.get('sim_rival_abierto')                    # visor del rival: pausa
                and not estado.get('ayuda_abierta')):          # v3.9.0: con la ayuda H abierta el reloj se pausa
            if now - estado['sim_last_tick'] >= estado['sim_speed']:
                estado['sim_minuto'] += 1
                minuto = estado['sim_minuto']
                estado['sim_last_tick'] = now
                # v0.8.1: acumular minuto jugado por cada titular en cancha del USUARIO
                # (alimenta el medidor de cansancio del menú táctico).
                try:
                    if user_eq is not None and user_alin is not None:
                        mins = estado.setdefault('sim_minuto_por_jugador', {})
                        js = list(getattr(user_eq, 'jugadores', []) or [])
                        fuera = getattr(estado.get('sim_ctx'), 'fuera', set())
                        for idx in user_alin.titulares:
                            if 0 <= idx < len(js) and id(js[idx]) not in fuera:   # v4.1.0: expulsados/lesionados no suman
                                jid = getattr(js[idx], 'id', None)
                                if jid is not None:
                                    mins[jid] = mins.get(jid, 0) + 1
                except Exception:
                    pass
                
                # Comprobar eventos de este minuto
                eventos_este_min = [e for e in estado['sim_eventos'] if e['minuto'] == minuto]
                for e in eventos_este_min:
                    if e not in estado['sim_eventos_procesados']:
                        estado['sim_eventos_procesados'].append(e)
                        
                        # Agregar comentario a la lista de scroll
                        detalle = e['detalle']
                        tipo = e['tipo']
                        # v4.1.0: el ctx revelado sigue exactamente lo que se ve en pantalla
                        if not e.get('_aplicado'):
                            try:
                                from alpha_football.partido_ctx import aplicar_evento as _aplicar
                                _aplicar(estado['sim_ctx'], e)
                            except Exception as e_ap:
                                logger.error(f"No se pudo aplicar el evento revelado: {e_ap}")
                        # los descuentos de los incidentes alargan el partido visto
                        if tipo == 'incidente':
                            estado['sim_fin'] = int(estado['sim_ctx'].fin)
                        lado_ev = e.get('lado') or ('l' if e.get('equipo_id') == local.id else 'v')
                        eq_ev = local if lado_ev == 'l' else visitante
                        j_ev = e.get('jugador')
                        nombre_ev = getattr(j_ev, 'nombre_completo', None) or "Jugador"
                        _nueva_vineta(estado, e)
                        PSO.jugada(estado, e)

                        if tipo == 'gol':
                            # v4.1.0: goleador y asistente vienen del motor (ya no se sortean aquí)
                            plan = PV.plan_gol(estado, e, _lado_user(local, user_eq), (goles_l, goles_v))
                            if lado_ev == 'l':
                                estado['sim_goles_l'] += 1
                                goles_l = estado['sim_goles_l']
                            else:
                                estado['sim_goles_v'] += 1
                                goles_v = estado['sim_goles_v']
                            detalle = f"{e['detalle']} ({goles_l}-{goles_v})"
                            _pausar(estado, 'gol', f"{nombre_ev} ({eq_ev.nombre})", plan, _previa_de(estado, e, minuto))

                        elif tipo in ('amarilla', 'roja', 'lesion'):
                            # v4.1.0: tarjetas y lesiones detienen el reloj con un aviso
                            _pausar(estado, tipo, f"{nombre_ev} ({eq_ev.nombre})")
                            detalle = {'amarilla': "AMARILLA: ", 'roja': "ROJA: ", 'lesion': "LESIÓN: "}[tipo] + detalle
                            if tipo == 'lesion' and lado_ev == _lado_user(local, user_eq):
                                try:
                                    from alpha_football.engine import suplentes_disponibles
                                    from alpha_football.partido_ctx import clave as _clave
                                    if (estado['sim_ctx'].puede_relevar(lado_ev, int(estado.get('sim_subs_realizadas', 0) or 0))
                                            and suplentes_disponibles(estado['sim_ctx'], lado_ev, user_eq)):
                                        estado['sim_cambio_forzado'] = _clave(j_ev)
                                        estado['sim_cambio_sel'] = 0
                                    else:
                                        estado['sim_comentarios'].append(
                                            f"Min {minuto}: Sin cambios disponibles: {eq_ev.nombre} sigue con uno menos")
                                except Exception as e_les:
                                    logger.error(f"Error al preparar el cambio por lesión: {e_les}")
                        elif tipo == 'cambio':
                            detalle = f"CAMBIO: {detalle}"
                        elif tipo == 'incidente':
                            # texto y, debajo en otro color, lo que cambió; el reloj espera para leerlo
                            for linea, clase in _lineas_incidente(minuto, e):
                                estado['sim_comentarios'].append(linea)
                                estado.setdefault('sim_filas', {})[linea] = clase
                            _pausar(estado, 'incidente', "")
                            continue
                        elif tipo in ('caotico', 'poseidos'):
                            detalle = f"(!) {detalle}"   # v4.1.0: sin emoji (la fuente no lo tiene)
                        elif tipo == 'plan' and lado_ev != _lado_user(local, user_eq):
                            from alpha_football.ordenes import observacion
                            estado['sim_cambiaron'] = minuto      # el recuadro del segundo entrenador avisa y dice qué vio
                            estado['sim_observa'] = observacion(e.get('cambio') or {'': 0})
                        elif tipo == 'mentalidad':
                            # v2.5.0: la IA cambió de mentalidad (se ve en el marcador).
                            estado.setdefault('sim_ment', {})[e.get('equipo_id')] = e.get('mentalidad')
                            detalle = f"» {detalle}"
                            
                        estado['sim_comentarios'].append(f"Min {minuto}: {detalle}")
                        estado.setdefault('sim_filas', {})[estado['sim_comentarios'][-1]] = tipo
                
                # v4.1.0: nota en vivo del user desde el ctx (la muestra la dirección en vivo)
                try:
                    from alpha_football.partido_ctx import nota_en_vivo as _nv
                    _c, _lu = estado['sim_ctx'], _lado_user(local, user_eq)
                    estado['sim_nota_por_jugador'] = {getattr(jj, 'id', None): _nv(_c, k)
                                                      for k, jj in _c.jugadores.items() if _c.lado_jugador.get(k) == _lu}
                except Exception as e_nv:
                    logger.error(f"No se pudo actualizar la nota en vivo: {e_nv}")

                PV.adelantar(estado, local, visitante, minuto, mio=_lado_user(local, user_eq))   # los dibujos de los próximos minutos

                # Medio tiempo
                if minuto == 45 and sim_state == 'jugando':
                    estado['sim_estado'] = 'medio_tiempo'
                    sim_state = 'medio_tiempo'
                    
                reglamento = RJ.fin_reglamentario(estado.get('sim_fin', 90))
                if minuto == reglamento and estado.get('sim_fin', 90) > reglamento:   # v4.4.0
                    mas = estado['sim_fin'] - reglamento
                    estado['sim_comentarios'].append(f"Min {minuto}: Se adiciona{'n' if mas > 1 else ''} {mas} minuto{'s' if mas > 1 else ''}.")
                if minuto == RJ.CAMBIO_DE_LADO:
                    estado['sim_comentarios'].append(f"Min {minuto}: Cambio de lado. Quedan quince.")
                # Fin del partido
                if minuto >= estado.get('sim_fin', 90):
                    sim_state = 'finalizado'
                    if not RJ.en_prorroga(minuto) and _sin_ganador(estado, match_mode, goles_l, goles_v):
                        minuto, sim_state = _a_la_prorroga(estado), 'medio_tiempo'
                    estado['sim_estado'] = sim_state
                    
        PSO.reloj(estado, sim_state, minuto, goles_l, goles_v)

        # 3. Dibujar el partido
        mouse_pos = pygame.mouse.get_pos()
        ctx, animado = estado['sim_ctx'], bool(estado.get('animaciones', True))
        en_pausa = pygame.time.get_ticks() < estado.get('sim_pausa_hasta', 0)
        pasados = 0
        if estado['sim_flash_goles'] > 0 and en_pausa and estado.get('sim_gol_espera'):      # ¿ya están sus dibujos?
            ahora = pygame.time.get_ticks()
            listo, previa = PV.gol_listo(estado, local, visitante, estado['sim_gol_vineta']), estado.get('sim_gol_previa')
            if ahora >= estado['sim_gol_espera'] or (listo and (not previa or PV.previa_vista(estado, previa['vineta']))):
                estado['sim_gol_espera'] = 0
            estado['sim_pausa_hasta'] += ahora - estado['sim_gol_desde']
            estado['sim_gol_desde'] = ahora
        if estado['sim_flash_goles'] > 0:      # la página del gol se cierra sola
            pasados = pygame.time.get_ticks() - int(estado.get('sim_gol_desde') or 0)
            if (pasados < 0 or not en_pausa or not estado.get('sim_gol_vineta')
                    or pasados >= GA.duracion(estado['sim_gol_vineta'], animado)):
                estado['sim_flash_goles'] = 0
        # en pausa, la dirección y el rival se abren por encima de un gol congelado
        gol_aparte = estado.get('sim_pausado') and (estado.get('sim_tactico_abierto') or estado.get('sim_rival_abierto'))
        tapado = estado['sim_flash_goles'] > 0 and not gol_aparte and GA.tapa(estado['sim_gol_vineta'], pasados, animado)
        en_descanso = (sim_state == 'medio_tiempo' and user_eq is not None and not en_pausa and estado['sim_flash_goles'] == 0
                       and estado.get('sim_cambio_forzado') is None)
        a_pantalla = en_descanso or (sim_state == 'finalizado' and estado['sim_flash_goles'] <= 0) or estado.get('sim_tactico_abierto')   # la tapa otra vista

        # v2.5.0: mentalidad actual de cada equipo (la del user es la suya; la del rival, la del último
        # cambio revelado o la que decide la IA al empezar).
        debajo = ['', '']
        try:
            from alpha_football.engine import NOMBRE_MENTALIDAD, mentalidad_ia
            ments_vis = estado.setdefault('sim_ment', {})
            for i, (eq, rival, es_local) in enumerate(((local, visitante, True), (visitante, local, False))):
                if user_eq is not None and getattr(eq, 'id', None) == getattr(user_eq, 'id', None):
                    m = getattr(user_eq, 'mentalidad', 'normal')
                else:
                    if eq.id not in ments_vis:
                        ments_vis[eq.id] = mentalidad_ia(eq, rival, 1, 0, 0, es_local)
                    m = ments_vis[eq.id]
                debajo[i] = f"Mentalidad {NOMBRE_MENTALIDAD.get(m, 'NORMAL').lower()}"
        except Exception as e_ment:
            logger.error(f"Error al leer las mentalidades: {e_ment}")

        navegacion.enter_libre()   # Enter salta avisos hasta que se mueva el foco
        mostrar_tactica = (user_eq is not None and sim_state in ('jugando', 'segundo_tiempo')
                           and not estado.get('sim_tactico_abierto')
                           and not estado.get('sim_rival_abierto')
                           and estado.get('sim_cambio_forzado') is None)   # selector de lesión abierto
        if not a_pantalla and not tapado:
            procesados = estado['sim_eventos_procesados']
            v = estado.get('sim_vineta')
            if not v or (not en_pausa and minuto - v['minuto'] > MINUTOS_VINETA):
                v = PV.vineta_libre(ctx, minuto)
            comentarios, gl_vis, gv_vis = estado['sim_comentarios'], goles_l, goles_v
            en_camino = estado['sim_flash_goles'] > 0 and (estado.get('sim_gol_espera') or pasados < GA.MS_ENTRA * estado['sim_gol_vineta']['k'])
            previa = estado.get('sim_gol_previa') if en_camino else None
            sigue = next((a for a in estado.get('sim_avisos_cola') or [] if a.get('gol') and a.get('previa')), None)
            if previa:
                v, comentarios, procesados = previa['vineta'], previa['comentarios'], previa['eventos']
                gl_vis, gv_vis = estado['sim_gol_vineta']['antes']
            elif sigue:                                  # otro gol del mismo minuto espera su turno: tampoco se adelanta
                comentarios, procesados = sigue['previa']['comentarios'], sigue['previa']['eventos']
                gl_vis, gv_vis = sigue['gol']['antes']
            fin = int(estado.get('sim_fin', 90))   # v4.4.0: 90+X' en la adición
            manga.papel(screen)
            PV.marcador(screen, local, visitante, gl_vis, gv_vis, PV.reloj(minuto, fin), tuple(debajo),
                        (PV.goleadores(ctx, procesados, 'l'), PV.goleadores(ctx, procesados, 'v')), RJ.real(minuto) / max(1, RJ.real(fin)))
            PV.vineta(screen, estado, local, visitante, v, animado)
            PA.encima(screen, estado)
            PV.relato(screen, comentarios, estado.get('sim_filas', {}), en_pausa)
            PV.panel(screen, estado, local, visitante, mouse_pos, user_eq is not None,
                     getattr(user_eq, 'mentalidad', 'normal'), int(estado.get('sim_subs_realizadas', 0) or 0),
                     _banca(estado, user_eq, local, visitante, minuto),
                     estado.get('sim_cambiaron') is not None and minuto - estado['sim_cambiaron'] <= MINUTOS_AVISO_PLAN,
                     _cambio_pedido(estado, user_eq, local, visitante, minuto))

        # 4. Render de Modales (Goles y Medio Tiempo)
        click_pos = None
        
        # Procesar eventos
        teclas = []
        teclas_ev = []     # v4.2.0: los eventos completos van al menú táctico (dirección en vivo)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "menu"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                teclas.append(event.key)
                teclas_ev.append(event)

        salta_clic = saltado = False
        # Pausa manual: P la pone y la quita; en pausa, Enter o un clic en el cartel también siguen.
        if (sim_state in ('jugando', 'segundo_tiempo') and not estado.get('sim_tactico_abierto')
                and not estado.get('sim_rival_abierto') and estado.get('sim_cambio_forzado') is None):
            pausado = estado.get('sim_pausado')
            en_cartel = bool(pausado and click_pos and PV.R_PAUSA.collidepoint(click_pos))
            if pygame.K_p in teclas or en_cartel or (
                    pausado and any(k in (pygame.K_RETURN, pygame.K_KP_ENTER) for k in teclas)):
                _alternar_pausa(estado)
            if pausado or estado.get('sim_pausado'):      # en pausa nada salta el aviso ni el gol
                teclas = [k for k in teclas if k not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)]
                teclas_ev = [ev for ev in teclas_ev if ev.key not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)]
                if en_cartel or estado['sim_flash_goles'] > 0:
                    click_pos = None
        if click_pos and estado['sim_flash_goles'] > 0 and not estado.get('sim_pausado'):      # sobre la página del gol, el clic es para saltarla
            salta_clic, click_pos = pasados >= MS_SIN_SALTAR, None
        # v4.1.0: Enter/Espacio salta la pausa del aviso (con el selector abierto, las teclas son suyas)
        if estado.get('sim_cambio_forzado') is not None:
            estado['sim_pausa_hasta'] = 0
        elif (not estado.get('sim_pausado')
              and (any(k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) for k in teclas) or salta_clic)
              and (pygame.time.get_ticks() < estado.get('sim_pausa_hasta', 0) or estado['sim_flash_goles'] > 0)):
            estado['sim_pausa_hasta'] = 0
            estado['sim_flash_goles'], saltado = 0, True
            sonidos.callar_gol()
            _siguiente_aviso(estado)          # Enter salta solo el aviso actual, no toda la cola
            teclas = [k for k in teclas if k not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)]
            teclas_ev = [ev for ev in teclas_ev if ev.key not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)]

        # Clic en x1 / x2 / x5: cambia el ritmo del reloj al instante.
        if click_pos and not a_pantalla and not estado.get('sim_rival_abierto') and estado.get('sim_cambio_forzado') is None:
            for factor, r in zip(PV.VELOCIDADES, PV.rects_velocidad()):
                if r.collidepoint(click_pos):
                    _poner_velocidad(estado, factor)
                    click_pos = None
                    break

        # v4.2.0: teclado en vivo: V velocidad, T táctica, 1-5 mentalidad
        if (sim_state in ('jugando', 'segundo_tiempo') and not estado.get('sim_tactico_abierto')
                and estado.get('sim_cambio_forzado') is None):
            for k in teclas:
                if k == pygame.K_v:
                    _poner_velocidad(estado, {1: 2, 2: 5, 5: 1}.get(estado.get('sim_velocidad_factor', 1), 1))
                elif k == pygame.K_t and mostrar_tactica:
                    estado['sim_tactico_abierto'] = True
                elif k == pygame.K_r and mostrar_tactica:
                    estado['sim_rival_abierto'] = True
                    teclas = []
                elif k in (pygame.K_6, pygame.K_7) and mostrar_tactica:
                    _hacer_caso(estado, user_eq, local, visitante, k - pygame.K_6, minuto)
                elif k == pygame.K_8 and mostrar_tactica:
                    _hacer_cambio_pedido(estado, user_eq, local, visitante, minuto)
                elif pygame.K_1 <= k <= pygame.K_5 and mostrar_tactica:
                    try:
                        from alpha_football.engine import MENTALIDADES
                        nueva_m = MENTALIDADES[k - pygame.K_1]
                        if nueva_m != getattr(user_eq, 'mentalidad', 'normal'):
                            _cambiar_mentalidad_en_vivo(estado, user_eq, local, visitante, nueva_m, minuto)
                    except Exception as e_tm:
                        logger.error(f"Error al cambiar la mentalidad con el teclado: {e_tm}")
        # v2.5.0: clic en MENTALIDAD (sin pausar; re-simula el resto de la mitad).
        if mostrar_tactica and click_pos:
            from alpha_football.engine import MENTALIDADES
            for m, r in zip(MENTALIDADES, _rects_tira_mentalidad()):
                if r.collidepoint(click_pos):
                    click_pos = None
                    if m != getattr(user_eq, 'mentalidad', 'normal'):
                        _cambiar_mentalidad_en_vivo(estado, user_eq, local, visitante, m, minuto)
                    break

        if mostrar_tactica and click_pos and PV.R_CAMBIO_HACER.collidepoint(click_pos):
            click_pos = None
            _hacer_cambio_pedido(estado, user_eq, local, visitante, minuto)
        if mostrar_tactica and click_pos:
            for i, r in enumerate(PV.rects_consejo()):
                if r.collidepoint(click_pos):
                    click_pos = None
                    _hacer_caso(estado, user_eq, local, visitante, i, minuto)
                    break

        # Clic en TÁCTICA: abre el overlay de ajuste táctico en vivo (pausa el reloj).
        if mostrar_tactica and click_pos and R_TACTICA.collidepoint(click_pos):
            estado['sim_tactico_abierto'] = True
            click_pos = None
        if mostrar_tactica and click_pos and R_RIVAL.collidepoint(click_pos):
            estado['sim_rival_abierto'] = True
            click_pos = None

        # A. La página del gol
        if estado['sim_flash_goles'] > 0 and not (estado.get('sim_pausado') and (
                estado.get('sim_tactico_abierto') or estado.get('sim_rival_abierto'))):
            navegacion.modal()
            navegacion.enter_libre()
            if not estado.get('sim_gol_espera'):
                V.descansar()
            try:
                if saltado:                       # acaba de abrirse el siguiente de la cola
                    pasados = 0
                plan = estado['sim_gol_vineta']
                if not estado.get('sim_gol_espera'):
                    PSO.gol(plan, pasados, animado)
                if not estado.get('sim_gol_espera') or not GA.se_mueve(animado):      # mientras espera, su mancha de tinta no asoma
                    PV.pagina_gol(screen, estado, local, visitante, plan, pasados, animado)
            except Exception as e_gol:
                logger.error(f"No se pudo dibujar el gol: {e_gol}", exc_info=True)
                estado['sim_flash_goles'] = 0

        # Visor del rival (botón RIVAL / tecla R) — pausa el reloj.
        elif estado.get('sim_rival_abierto'):
            try:
                lado_rival = 'v' if _lado_user(local, user_eq) == 'l' else 'l'
                if en_descanso:
                    PV.descanso(screen, estado, local, visitante, mouse_pos)
                PV.rival(screen, estado, local, visitante, lado_rival, mouse_pos)
                cerrar = bool(click_pos and R_RIVAL_VOLVER.collidepoint(click_pos))
            except Exception as e_riv:
                logger.error(f"Error en el visor del rival: {e_riv}")
                cerrar = True
            if cerrar or any(k in (pygame.K_r, pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER) for k in teclas):
                estado['sim_rival_abierto'] = False
                estado['sim_last_tick'] = pygame.time.get_ticks()

        # B. Ajuste táctico EN VIVO (botón TÁCTICA durante el juego) — pausa el reloj.
        elif (estado.get('sim_tactico_abierto') and user_eq is not None
              and estado.get('sim_cambio_forzado') is None):   # v4.1.0: primero el cambio por lesión
            res = _menu_tactico(screen, estado, user_eq, user_alin, mouse_pos, click_pos,
                                "AJUSTE TÁCTICO EN VIVO", key_events=teclas_ev)
            if res == 'reanudar':
                estado['sim_tactico_abierto'] = False
                # Re-simular SOLO el tramo restante de la mitad en curso con la nueva config.
                _resimular(estado, local, visitante, user_eq, minuto)   # v4.1.0: desde lo revelado
                estado['sim_last_tick'] = pygame.time.get_ticks()

        # C. Medio tiempo: resumen; desde ahí, la dirección (REANUDAR) o directo al segundo tiempo.
        elif sim_state == 'medio_tiempo' and not en_pausa and estado.get('sim_cambio_forzado') is None:
            seguir = user_eq is None               # sin equipo controlable (caso raro) no hay nada que decidir
            if user_eq is not None and estado.get('sim_charla'):
                seguir = _charla_descanso(screen, estado, local, visitante, user_eq, teclas, click_pos, mouse_pos)
            elif user_eq is not None and estado.get('sim_descanso_equipo'):
                seguir = _menu_tactico(screen, estado, user_eq, user_alin, mouse_pos, click_pos,
                                       "MEDIO TIEMPO — FORMACIÓN / TÁCTICA / DIRECCIÓN", key_events=teclas_ev) == 'reanudar'
            elif user_eq is not None:
                PV.descanso(screen, estado, local, visitante, mouse_pos)
                if pygame.K_t in teclas or (click_pos and R_DESCANSO_EQUIPO.collidepoint(click_pos)):
                    estado['sim_descanso_equipo'] = True
                elif pygame.K_r in teclas or (click_pos and R_DESCANSO_RIVAL.collidepoint(click_pos)):
                    estado['sim_rival_abierto'] = True
                else:
                    seguir = (any(k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) for k in teclas)
                              or bool(click_pos and R_DESCANSO_SEGUIR.collidepoint(click_pos)))
            prorroga = estado['sim_ctx'].prorroga
            if seguir and user_eq is not None and 'sim_charla' not in estado and not prorroga:
                seguir = not _abrir_charla(estado, local, visitante, user_eq)
            if seguir:
                if user_eq is not None:
                    estado['sim_comentarios'].append(
                        f"DT: {user_eq.estilo_dt} en {user_alin.formacion}. {'¡A la prórroga!' if prorroga else '¡A la segunda mitad!'}")
                estado.pop('sim_descanso_equipo', None)
                _resimular(estado, local, visitante, user_eq, minuto if prorroga else 45, int(estado.get('sim_fin', 90)))   # v4.1.0: 2ª mitad desde lo revelado
                estado['sim_estado'] = 'segundo_tiempo'
                estado['sim_last_tick'] = pygame.time.get_ticks()
                if prorroga and user_eq is not None:        # con el cambio extra puede entrar alguien por el lesionado
                    from alpha_football.partido_ctx import clave as _clave
                    herido = estado['sim_ctx'].lesionado_sin_relevo(_lado_user(local, user_eq))
                    if herido is not None and estado['sim_ctx'].puede_relevar(_lado_user(local, user_eq), int(estado.get('sim_subs_realizadas', 0) or 0)):
                        estado['sim_cambio_forzado'], estado['sim_cambio_sel'] = _clave(herido), 0

        # D. Pantalla Finalizada
        elif sim_state == 'finalizado':
            sonidos.una_vez(estado.setdefault('sim_sonido', {}), 'final', 'silbato_final')
            # v3.8.0: definición por penales si el motor lo pide (final empatada o global empatado).
            es_bracket_copa = not estado.get('sim_penales_resuelto') and _sin_ganador(estado, match_mode, goles_l, goles_v)
            if es_bracket_copa and user_eq is not None and not estado.get('sim_penales_resuelto'):
                if estado.get('sim_tanda'):
                    _jugar_tanda(screen, estado, teclas, click_pos, mouse_pos)
                    return None
                cobradores = _menu_penales(screen, estado, user_eq, mouse_pos, click_pos, teclas, (local, visitante))
                if cobradores is not None and _abrir_tanda(estado, local, visitante, user_eq, cobradores):
                    return None
                if cobradores is not None:
                    try:
                        from alpha_football.engine import tanda_penales_jugadores
                        rival_eq = visitante if user_eq.id == local.id else local
                        ctx_pen = estado.get('sim_ctx')
                        rivales_pen = once_penales(rival_eq, ctx_pen)
                        cobradores += [j for j in once_penales(user_eq, ctx_pen) if not any(j is c for c in cobradores)]
                        # v0.8.7: la firma ahora devuelve (gana_user, marcador, secuencia)
                        gana_user, marcador, secuencia = tanda_penales_jugadores(cobradores, rivales_pen)
                        estado['sim_penales_resuelto'] = True
                        estado['sim_penales_marcador'] = marcador
                        estado['sim_penales_gana_user'] = gana_user
                        estado['sim_penales_secuencia'] = secuencia
                        estado['sim_penales_cobradores_l'] = [getattr(j, 'apellido', '?') for j in cobradores[:len(secuencia)]]
                        estado['sim_penales_cobradores_v'] = [getattr(j, 'apellido', '?') for j in rivales_pen[:len(secuencia)]]
                        estado.pop('sim_penales_sel', None)
                        estado['sim_comentarios'].append(f"¡Definición por penales {marcador}!")
                    except Exception as e_pen:
                        logger.error(f"Error en la tanda de penales: {e_pen}")
                        estado['sim_penales_resuelto'] = True
                return None  # mientras se eligen cobradores no se dibuja el panel final

            # v4.1.0: cierre UNA sola vez (desarrollo con lo que pasó en la cancha, físico,
            # jornada o copa) y pantalla post-partido: calificaciones + tabla antes de continuar.
            if not estado.get('sim_desarrollo_done'):
                estado['sim_desarrollo_done'] = True
                _cerrar_partido_vivo(estado, match_mode, liga, mi_equipo, partido, local, visitante,
                                     user_eq, user_alin, goles_l, goles_v)
            if estado.get('sim_charla_final'):
                if _charla_final(screen, estado, user_eq, teclas, click_pos, mouse_pos):
                    return _salir_partido(estado, match_mode)
                return None
            from alpha_football.ui import postpartido as _pp
            if _pp.render(screen, estado, mouse_pos, click_pos, teclas) == 'continuar':
                if _abrir_charla_final(estado, match_mode, partido, local, visitante, user_eq):
                    return None
                return _salir_partido(estado, match_mode)
            return None

        if (estado.get('sim_pausado') and sim_state in ('jugando', 'segundo_tiempo')
                and not estado.get('sim_tactico_abierto') and not estado.get('sim_rival_abierto')):
            PV.cartel_pausa(screen)

        # v4.1.0: selector de cambio por lesión (encima de todo; el aviso ya lo cuentan la viñeta y el relato)
        if estado.get('sim_cambio_forzado') is not None and user_eq is not None and estado['sim_flash_goles'] == 0:
            _selector_cambio(screen, estado, user_eq, local, visitante, teclas, mouse_pos, click_pos)

        return None
    except Exception as e:
        logger.error(f"Error crítico en render de match_screen: {e}")
        return "league_screen"
