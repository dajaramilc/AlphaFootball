# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Hub de carrera (Pygame)
v2.4.0: columnas arriba (INICIO, DIRECCIÓN, NEGOCIACIONES, OFICINA, OPCIONES, GUARDAR).
INICIO es el tablero (JUGAR, tabla, jornada, tu club); las demás muestran tarjetas.
También contiene el fixture de la liga y la simulación de las ligas de fondo.
"""

from __future__ import annotations

import sys
import os
import random
from alpha_football.ui import botones_mando as PAD, rueda
import logging
from typing import Any, Optional
import pygame

# Configuración básica del logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s')
logger = logging.getLogger(__name__)
from alpha_football import pendientes, resumen_vuelta  # noqa: E402

from alpha_football.ui.theme import SCREEN_W, SCREEN_H  # noqa: E402
from alpha_football.models import Partido

# --- Generación de Calendario Round-Robin ═════════════════════════════════════

def generar_fixture(equipos: list[Any]) -> list[list[tuple[Any, Any]]]:
    """Genera un calendario Round-Robin de ida y vuelta de forma resiliente."""
    try:
        n = len(equipos)
        if n % 2 != 0:
            logger.warning("Cantidad de equipos impar al generar fixture. Se requiere número par.")
            return []
        
        lista = list(equipos)
        jornadas = []
        
        for r in range(n - 1):
            jornada = []
            for i in range(n // 2):
                local = lista[i]
                visitante = lista[n - 1 - i]
                if r % 2 == 0:
                    jornada.append((local, visitante))
                else:
                    jornada.append((visitante, local))
            jornadas.append(jornada)
            lista = [lista[0]] + [lista[-1]] + lista[1:-1]
            
        fixture_completo = []
        for j in jornadas:
            fixture_completo.append(j)
        for j in jornadas:
            j_vuelta = [(visitante, local) for (local, visitante) in j]
            fixture_completo.append(j_vuelta)
            
        return fixture_completo
    except Exception as error_fixture:
        logger.error(f"Error al generar fixture: {error_fixture}. Retornando lista vacía como alternativa.")
        return []

def inicializar_calendario_liga(liga: Any) -> None:
    """Rellena el calendario de la liga si está vacío."""
    try:
        if not liga or getattr(liga, "calendario", None):
            return

        fixture = generar_fixture(liga.equipos)
        partidos = []
        for idx_jornada, jornada_partidos in enumerate(fixture, 1):
            for local, visitante in jornada_partidos:
                partidos.append(Partido(
                    local_id=local.id,
                    visitante_id=visitante.id,
                    jornada=idx_jornada,
                    jugado=False
                ))
        liga.calendario = partidos
        logger.info(f"Calendario inicializado para la liga '{liga.nombre}' ({len(partidos)} partidos).")
    except Exception as error_cal:
        logger.error(f"Error al inicializar calendario de liga: {error_cal}")


def _ligas_de_fondo(estado: dict, paises=None) -> list:
    """v2.3.5: ligas que avanzan en background: las 1ª y 2ª de los 5 países.
    Nunca incluye la liga del user (esa la juega él). v0.4.16.0: con `paises`, solo las de esos países."""
    liga_user = estado.get('liga')
    filtro = set(paises) if paises is not None else None
    ligas = (list((estado.get('primera_division') or {}).values())
             + list((estado.get('segunda_division') or {}).values()))
    return [l for l in ligas if l is not None and l is not liga_user
            and len(getattr(l, 'equipos', []) or []) >= 2
            and (filtro is None or getattr(l, 'tipo', None) in filtro)]


def _desarrollar_equipo_fondo(engine, equipo, gf: int, gc: int, stats: Optional[dict] = None) -> None:
    """Desarrollo post-partido de un equipo de fondo con el mismo once que usó el motor.
    v4.0.0: `stats` = partido_ctx.stats_de_equipo (quiénes jugaron, goles y notas reales)."""
    try:
        from alpha_football.desarrollo import desarrollar_plantilla_post_partido
        if stats is not None:
            desarrollar_plantilla_post_partido(equipo, gf, gc, stats_partido=stats)
            return
        pos = {id(j): i for i, j in enumerate(equipo.jugadores)}
        jugaron = [pos[id(j)] for j in engine._once_titular(equipo) if id(j) in pos]
        desarrollar_plantilla_post_partido(equipo, gf, gc, jugaron or None)
    except Exception as e_dev:
        logger.error(f"Error en desarrollo de fondo de {getattr(equipo, 'nombre', '?')}: {e_dev}")


def _simular_jornada_liga_fondo(liga_b) -> bool:
    """Simula la jornada actual de una liga de fondo. Retorna False si ya terminó."""
    from alpha_football import engine  # import perezoso para evitar ciclos

    if not getattr(liga_b, 'calendario', None):
        inicializar_calendario_liga(liga_b)
    pendientes = [p for p in liga_b.calendario if not p.jugado]
    if not pendientes:
        return False
    jornada = min(p.jornada for p in pendientes)
    for p in pendientes:
        if p.jornada != jornada:
            continue
        local = next((e for e in liga_b.equipos if e.id == p.local_id), None)
        visitante = next((e for e in liga_b.equipos if e.id == p.visitante_id), None)
        if not local or not visitante:
            p.jugado = True  # equipo ya no está en la liga: no bloquear el calendario
            continue
        try:
            res = engine.simular_partido(local, visitante)
            p.goles_local = res.goles_local
            p.goles_visitante = res.goles_visitante
            p.jugado = True
            p.ganador_id = (local.id if res.goles_local > res.goles_visitante
                            else visitante.id if res.goles_visitante > res.goles_local else None)
            local.gf += res.goles_local
            local.gc += res.goles_visitante
            visitante.gf += res.goles_visitante
            visitante.gc += res.goles_local
            local.pj += 1
            visitante.pj += 1
            if res.goles_local > res.goles_visitante:
                local.puntos += 3
                local.pg += 1
                visitante.pp += 1
            elif res.goles_local < res.goles_visitante:
                visitante.puntos += 3
                visitante.pg += 1
                local.pp += 1
            else:
                local.puntos += 1
                visitante.puntos += 1
                local.pe += 1
                visitante.pe += 1
            # v2.3.6: en las ligas de fondo los jugadores también suben/bajan partido a
            # partido (antes solo en la liga del user) y acumulan goles/notas (Balón de Oro).
            from alpha_football.partido_ctx import stats_de_equipo
            _desarrollar_equipo_fondo(engine, local, res.goles_local, res.goles_visitante,
                                      stats_de_equipo(res.ctx, res.notas, 'l'))
            _desarrollar_equipo_fondo(engine, visitante, res.goles_visitante, res.goles_local,
                                      stats_de_equipo(res.ctx, res.notas, 'v'))
        except Exception as e_match:
            p.jugado = True
            logger.error(f"Error simulando partido de fondo {liga_b.nombre} j{jornada}: {e_match}")
    liga_b.jornada_actual = min(jornada + 1, getattr(liga_b, 'num_jornadas', jornada + 1))
    return True


def simular_jornada_segunda_division(estado: dict, paises=None) -> None:
    """
    v2.3 (Fase 7) / v2.3.5: avanza UNA jornada de cada liga de fondo (2ª divisiones y,
    si el user está en 2ª, la 1ª de su país) al terminar cada jornada del usuario.
    """
    for liga_b in _ligas_de_fondo(estado, paises):
        try:
            _simular_jornada_liga_fondo(liga_b)
        except Exception as e_liga:
            logger.error(f"Error en simulación de fondo de {getattr(liga_b, 'nombre', '?')}: {e_liga}")


def completar_ligas_de_fondo(estado: dict, paises=None) -> None:
    """v2.3.5: al cerrar la temporada, juega lo que falte de cada liga de fondo para que
    el ascenso/descenso se decida con la tabla final (las ligas tienen distinto largo)."""
    for liga_b in _ligas_de_fondo(estado, paises):
        try:
            for _ in range(200):  # tope de seguridad
                if not _simular_jornada_liga_fondo(liga_b):
                    break
        except Exception as e_liga:
            logger.error(f"Error completando liga de fondo {getattr(liga_b, 'nombre', '?')}: {e_liga}")


# --- Funciones de Dibujo Auxiliares ═══════════════════════════════════════════

from alpha_football.ui import escenas_menu, hub_secciones, hub_tarjetas, manga as M, navegacion, personajes, ventanas_comodidad as VC   # noqa: E402

# --- Hub por secciones (v2.4.0) ══════════════════════════════════════════════

# (clave, texto): las mismas secciones y el mismo orden que la barra. Las 5 primeras son pestañas con
# contenido; OPCIONES abre su pantalla directo.
BARRA_MENU = M.SECCIONES   # v4.2.0: GUARDAR vive dentro de OPCIONES (en carrera)
PESTANAS = [item[0] for item in BARRA_MENU[:5]]
DESTINO_DIRECTO = {'opciones': 'options_screen'}

# Tarjetas de cada pestaña: (título, subtítulo, pantalla destino). Las de sub-proyectos
# futuros se agregan cuando existan.
TARJETAS = {
    'direccion': [
        ("FORMACIÓN", "Once, banco, formación y táctica", 'team_screen'),
        ("PLANTILLA", "Todos tus jugadores, ficha y transferibles", 'plantilla_screen'),
        ("CANTERA", "Juveniles del club: súbelos o libéralos", 'cantera_screen'),   # v4.8.0
        ("CALENDARIO", "Tus partidos de liga y copa, día por día", 'calendario_screen'),   # v0.4.11.0
        ("ENTRENAMIENTO", "La semana, los enfoques y los cursos", 'entrenamiento'),
        ("CIUDAD DEPORTIVA", "Estadio, clínica, academia y más: a construir", 'ciudad_screen'),
    ],
    'negociaciones': [
        ("NEGOCIAR", "Buscador de jugadores de todas las ligas", 'buscador_screen'),
        ("EN LA MIRA", "Ofertas, tratos abiertos, firmas y tus favoritos", 'mira_screen'),
        ("OFERTAS", "Ofertas recibidas por tus jugadores", 'ofertas_screen'),
        ("HISTORIAL", "Pases de todas las ligas y los tuyos", 'historial_pases_screen'),
        ("OJEADOR", "3 fichajes recomendados por ventana", 'ojeador_screen'),
    ],
    'oficina': [
        ("NOTIFICACIONES", "Mensajes de jugadores y presidente, y correo del club", 'notificaciones_screen'),   # v0.4.10.0
        ("NOTICIAS", "Titulares de tu liga y del mundo", 'noticias_screen'),   # v0.4.23.0
        ("ESTADÍSTICAS", "Goleadores, asistencias, vallas", 'stats_screen'),
        ("COPA INTERNACIONAL", "Grupos, llaves y estadísticas", 'copa_screen'),
        ("COPA NACIONAL", "Tu llave y las de los demás países", 'copa_nacional_screen'),
        ("HISTORIAL DE CARRERA", "Tus temporadas y títulos", 'career_screen'),
        ("ÁLBUM DEL CLUB", "Los jugadores que has tenido y lo que hicieron contigo", 'album_screen'),
        ("MOMENTOS", "Títulos, debuts y despedidas para volver a ver", 'momentos_screen'),
        ("HISTORIAS", "Lo que pasa fuera de la cancha y cómo lo decidiste", 'libro_screen'),
        ("OTRAS LIGAS", "Las 22 ligas en vivo", 'otras_ligas_screen'),
        ("OBJETIVOS", "Lo que exige la directiva y su confianza", 'objetivos_screen'),
        ("MI CONTRATO", "Sueldo, años, patrimonio y renovación", 'contrato_dt_screen'),   # v3.2.0
        ("OFERTAS DT", "Clubes que te quieren como DT", 'ofertas_dt_screen'),   # v3.4.0
        ("MI TÉCNICO", "Su cara, su pelo y su edad", 'tecnico_screen'),
        ("EL CLUB", "Su tamaño y los cinco pilares que lo sostienen", 'crecimiento_screen'),
    ],
    'finanzas': [
        ("RESUMEN", "Ingresos, gastos, masa salarial y saldo", 'finanzas_screen'),
        ("CONTRATOS", "Salarios, vencimientos y renovaciones", 'contratos'),
        ("PATROCINIOS", "Marcas, objetivos y ofertas", 'patrocinios_screen'),   # v4.9.0
    ],
}

# Layout de Inicio
Y_CABECERA = 56                                  # línea de liga, club, temporada y fecha, bajo la barra
R_RIVAL = pygame.Rect(20, 86, 620, 300)          # el cartel del próximo partido; JUGAR va pegado debajo
R_JUGAR = pygame.Rect(20, 386, 620, 104)
R_TABLA = pygame.Rect(660, 86, 600, 404)         # noticias, liga, copa y tus partidos
R_HIST = pygame.Rect(R_TABLA.x + 16, R_TABLA.y + 46, R_TABLA.width - 32, R_TABLA.height - 58)   # pestaña PARTIDOS
R_DIA = pygame.Rect(R_JUGAR.right - 150, R_JUGAR.y + 30, 130, 44)        # v0.4.12.0: botón +1 DÍA (dentro de JUGAR)
R_HORA = pygame.Rect(R_JUGAR.right - 216, R_JUGAR.y + 13, 200, 36)       # v0.4.14.0: AVANZAR 1 HORA (último día)
R_CERRAR = pygame.Rect(R_JUGAR.right - 216, R_JUGAR.y + 55, 200, 36)     # v0.4.14.0: CERRAR MERCADO
MS_DIA_AVANCE = 1000      # v0.4.14.1: pausa entre día y día mientras CONTINUAR avanza a la vista; v0.4.18.0: 1 s por día (antes 40 ms)
R_JORNADA = pygame.Rect(20, 502, 740, 136)
R_CLUB = pygame.Rect(796, 502, 464, 136)
R_AVISOS = pygame.Rect(20, 644, 1240, 50)        # termina en y=694 (barra de atajos)
PARTIDOS_VISIBLES = 11                           # renglones de la pestaña PARTIDOS

# v3.6.0: diálogo de salida (ESC en INICIO) y pantallas tras las que el foco vuelve a JUGAR
R_DIALOGO_SALIR = pygame.Rect(290, 250, 700, 230)
R_SALIR_GUARDAR = pygame.Rect(312, 380, 236, 56)
R_SALIR_SIN = pygame.Rect(560, 380, 236, 56)
R_SALIR_CANCELAR = pygame.Rect(808, 380, 160, 56)
VUELVEN_A_JUGAR = ('copa_screen', 'match_screen', 'prepartido_screen')


def _manejar_dialogo_salir(estado, key_events, click_pos) -> Optional[str]:
    """v3.6.0: GUARDAR Y SALIR (Enter) / SALIR SIN GUARDAR (S) / CANCELAR (Esc). Devuelve el destino."""
    accion = None
    for ev in key_events:
        if ev.key == pygame.K_ESCAPE:
            accion = 'cancelar'
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            accion = 'guardar'
        elif ev.key == pygame.K_s:
            accion = 'sin'
        if accion:
            break
    if accion is None and click_pos:
        for rect, acc in ((R_SALIR_GUARDAR, 'guardar'), (R_SALIR_SIN, 'sin'), (R_SALIR_CANCELAR, 'cancelar')):
            if rect.collidepoint(click_pos):
                accion = acc
    if accion is None:
        return None
    estado['dialogo_salir'] = False
    if accion == 'sin':
        return 'menu'
    if accion == 'guardar':
        slot = estado.get('slot_activo')
        if not slot:                                   # sin slot: se elige uno y luego se sale
            estado['salir_tras_guardar'] = True
            estado['save_slots_return'] = 'league_screen'
            return 'save_slots_screen'
        try:
            from alpha_football.ui.save_slots_screen import guardar_slot
            guardar_slot(estado, slot)
            return 'menu'
        except Exception as e_save:
            logger.error(f"No se pudo guardar al salir (slot {slot}): {e_save}", exc_info=True)
            _toast(estado, "No se pudo guardar la partida", color='rojo')
    return None


def _dibujar_dialogo_salir(screen, mouse_pos) -> None:
    """v3.6.0: ventana con las 3 opciones de salida."""
    libre = M.ventana(screen, R_DIALOGO_SALIR, "¿Salir al menú principal?")
    M.texto(screen, "Lo que no guardes se pierde (el autoguardado solo corre al cerrar el juego).",
            libre.topleft, 18, ancho=libre.width)
    for rect, texto, tecla in ((R_SALIR_GUARDAR, "GUARDAR Y SALIR", "Enter"),
                               (R_SALIR_SIN, "SALIR SIN GUARDAR", "S"), (R_SALIR_CANCELAR, "CANCELAR", "Esc")):
        M.boton(screen, rect, texto, rect.collidepoint(mouse_pos), principal=rect is R_SALIR_GUARDAR)
        M.texto(screen, f"({tecla})" if PAD.tipo() else tecla, (rect.centerx, rect.bottom + 14), 15, color=M.GRIS, ancla='center')


R_SOBRE = M.R_CORREO   # v4.2.0: el correo, al final de la barra


def texto_badge(n: int):
    """v4.2.0: número del círculo rojo del sobre (None si no hay no leídos)."""
    return None if n <= 0 else ('9+' if n > 9 else str(n))


def _rects_barra() -> list:
    """Las secciones de la barra, en el orden de BARRA_MENU."""
    return list(M.rects_nav().values())


def _rects_jornada() -> tuple:
    """Botones < > del panel de jornada de Inicio."""
    prev = pygame.Rect(R_JORNADA.right - 84, R_JORNADA.y + 1, 38, 28)
    nxt = pygame.Rect(R_JORNADA.right - 38, R_JORNADA.y + 1, 38, 28)
    return prev, nxt


def partidos_historial(estado: dict) -> list:
    """
    v4.3.0: tus partidos de la temporada, liga y copas, del más reciente al más viejo:
    {'orden': (jornada, 0 liga | 1 copa), 'fecha', 'etiqueta': 'J5' | 'UCL' | 'LIB' | 'COPA' | 'INT', 'local',
    'visitante', 'gl', 'gv', 'es_local', 'penales'}. Van por su día; sin fechas, la copa después de la liga.
    """
    from alpha_football import calendario as CAL
    out = []
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    if liga is None or mi is None:
        return out
    try:
        nombres = {e.id: e.nombre for e in liga.equipos}
        for p in getattr(liga, 'calendario', []) or []:
            if p.jugado and mi.id in (p.local_id, p.visitante_id):
                out.append({'orden': (p.jornada, 0), 'fecha': CAL.fecha_liga(estado, p.jornada), 'etiqueta': f"J{p.jornada}",
                            'local': nombres.get(p.local_id, '?'), 'visitante': nombres.get(p.visitante_id, '?'),
                            'gl': p.goles_local, 'gv': p.goles_visitante,
                            'es_local': p.local_id == mi.id, 'penales': None})
    except Exception as e_l:
        logger.error(f"partidos_historial (liga): {e_l}")
    try:
        from alpha_football import competiciones as CP
        t = CP.tipo_copa_user(estado)
        c = CP.copa(estado, t) if t else None
        if c:
            user = CP._nombre_user(estado)
            fj = c.get('fechas_jornada') or []
            for p in c.get('partidos', []):
                if not p.get('jugado') or user not in (p['local'], p['visitante']):
                    continue
                f = int(p.get('fecha', 0))
                pen = CP._penales_de(p)
                out.append({'orden': (fj[f] if 0 <= f < len(fj) else 0, 1), 'fecha': CAL.fecha_copa(estado, t, f),
                            'etiqueta': 'UCL' if t == 'champions' else 'LIB',
                            'local': p['local'], 'visitante': p['visitante'], 'gl': p['gl'], 'gv': p['gv'],
                            'es_local': p['local'] == user,
                            'penales': (pen[0], pen[1]) if pen else None})
    except Exception as e_c:
        logger.error(f"partidos_historial (copa): {e_c}")
    try:
        from alpha_football import copas_nacionales as NAC
        c = NAC.copa_user(estado)
        for r, p in NAC.partidos_user(estado):
            if not p['jugado']:
                continue
            pen = p.get('penales')
            out.append({'orden': (c['fechas_jornada'][r], 1), 'fecha': NAC.fecha(estado, r), 'etiqueta': 'COPA', 'local': p['local'],
                        'visitante': p['visitante'], 'gl': p['gl'], 'gv': p['gv'],
                        'es_local': p['local'] == mi.nombre, 'penales': (pen['a'], pen['b']) if pen else None})
    except Exception as e_n:
        logger.error(f"partidos_historial (copa nacional): {e_n}")
    try:
        from alpha_football import intercontinental as INT
        ev, reg = INT.evento_user(estado), (estado.get('datos_carrera') or {}).get('intercontinental') or {}
        if ev is not None and ev['jugado']:
            pen = reg.get('penales')
            out.append({'orden': (max((x['orden'][0] for x in out if x['fecha'] and x['fecha'] <= ev['fecha']), default=0), 1),
                        'fecha': ev['fecha'], 'etiqueta': ev['etiqueta'], 'local': reg['local'], 'visitante': reg['visitante'],
                        'gl': reg['gl'], 'gv': reg['gv'], 'es_local': ev['local'], 'penales': (pen['a'], pen['b']) if pen else None})
    except Exception as e_i:
        logger.error(f"partidos_historial (intercontinental): {e_i}")
    con_dia = all(x['fecha'] for x in out)
    out.sort(key=lambda x: ((x['fecha'],) if con_dia else ()) + x['orden'], reverse=True)
    return out


def letra_partido(p: dict) -> str:
    """G, E o P de un partido de partidos_historial. Por penales gana quien pasó."""
    ug, rg = (p['gl'], p['gv']) if p['es_local'] else (p['gv'], p['gl'])
    if p['penales'] and ug == rg:
        a, b = p['penales']
        return 'G' if (a > b) == p['es_local'] else 'P'
    return 'G' if ug > rg else 'P' if ug < rg else 'E'


def rects_historial() -> tuple:
    """v3.9.0: botones ▲ ▼ de la pestaña PARTIDOS."""
    return (pygame.Rect(R_HIST.right - 32, R_HIST.y, 32, 30),
            pygame.Rect(R_HIST.right - 32, R_HIST.bottom - 30, 32, 30))


def _clave_tabla(eq):
    return (getattr(eq, 'puntos', 0), getattr(eq, 'gf', 0) - getattr(eq, 'gc', 0), getattr(eq, 'gf', 0))


def _ultima_jornada_jugada(liga) -> int:
    """Última jornada con partidos jugados (0 si la temporada no empezó)."""
    jugadas = [p.jornada for p in getattr(liga, 'calendario', []) or [] if p.jugado]
    return max(jugadas) if jugadas else 0


def _jornada_por_defecto(liga) -> int:
    """La jornada actual si ya tiene resultados; si no, la última jugada; en la J1, la J1."""
    ja = int(getattr(liga, 'jornada_actual', 1) or 1)
    if any(p.jugado for p in getattr(liga, 'calendario', []) or [] if p.jornada == ja):
        return ja
    ultima = _ultima_jornada_jugada(liga)
    return ultima if ultima > 0 else ja


def _jornada_vista(estado, liga) -> int:
    """Jornada que muestra el panel; vuelve al default cada vez que avanza la liga
    (o se juega la última jornada, donde jornada_actual ya no cambia)."""
    ja = getattr(liga, 'jornada_actual', 1)
    ref = (ja, any(p.jugado for p in getattr(liga, 'calendario', []) or [] if p.jornada == ja))
    if estado.get('hub_jornada_ref') != ref or not estado.get('hub_jornada_vista'):
        estado['hub_jornada_ref'] = ref
        estado['hub_jornada_vista'] = _jornada_por_defecto(liga)
    return int(estado['hub_jornada_vista'])


def _mover_jornada(estado, liga, paso: int) -> None:
    n = int(getattr(liga, 'num_jornadas', 1) or 1)
    estado['hub_jornada_vista'] = max(1, min(n, _jornada_vista(estado, liga) + paso))


def _toast(estado, texto: str, color: str = 'verde', ms: int = 3000) -> None:
    """Aviso temporal que Inicio muestra abajo al centro."""
    estado['hub_toast'] = (texto, pygame.time.get_ticks() + ms, color)


def _guardar_rapido(estado) -> bool:
    """Guarda en la casilla de siempre sin salir de aquí. False si la partida todavía no tiene casilla."""
    slot = estado.get('slot_activo')
    if not slot:
        return False
    try:
        from alpha_football.ui.save_slots_screen import guardar_slot
        guardar_slot(estado, slot)
        _toast(estado, f"Partida guardada en la casilla {slot}")
    except Exception as e:
        logger.error(f"No se pudo guardar con la tecla S (casilla {slot}): {e}", exc_info=True)
        _toast(estado, "No se pudo guardar la partida", color='rojo')
    return True


def _abrir(estado, destino: str) -> str:
    """Prepara el contexto que cada pantalla espera y devuelve su nombre."""
    if destino == 'team_screen':
        estado['team_contexto'] = 'carrera'
    elif destino == 'options_screen':
        estado['options_return'] = 'league_screen'
    elif destino == 'save_slots_screen':
        estado['save_slots_return'] = 'league_screen'
    elif destino == 'contrato_dt_screen':   # v3.2.0: sin modo → 'ver' o 'renovacion'
        estado.pop('contrato_modo', None)
    elif destino in ('plantilla_screen', 'contratos', 'entrenamiento'):      # pestañas de la plantilla
        if destino == 'contratos':                                           # desde Finanzas: sus pestañas
            estado['contratos_finanzas'] = True
        else:
            estado.pop('contratos_finanzas', None)
        estado['plantilla_tab'] = 'jugadores' if destino == 'plantilla_screen' else destino
        if destino == 'contratos' and 'contratos_scroll' not in estado:     # la primera vez
            estado['plantilla_sel'] = None                  # arranca en el que antes se queda sin contrato
        return 'plantilla_screen'
    elif destino in ('negociaciones', 'market_screen'):
        # el mercado es la pestaña NEGOCIACIONES del hub ('market_screen' = correos viejos)
        estado['hub_tab'] = 'negociaciones'
        estado['hub_bar_foco'] = PESTANAS.index('negociaciones')
        estado['hub_foco'] = 0
        return 'league_screen'
    return destino


def _info_partido(estado, liga, mi_equipo) -> tuple:
    """(partido_usuario, esta_finalizada, fase_copa, rival_copa) de la jornada actual."""
    jornada_actual = getattr(liga, "jornada_actual", 1)
    num_jornadas = getattr(liga, "num_jornadas", 14)
    partidos_jornada = [p for p in getattr(liga, "calendario", []) if p.jornada == jornada_actual]
    partido_usuario = next((p for p in partidos_jornada
                            if mi_equipo.id in (p.local_id, p.visitante_id)), None)
    esta_finalizada = (jornada_actual == num_jornadas and all(p.jugado for p in partidos_jornada))
    if esta_finalizada:
        try:   # v0.4.13.0: con reloj, la temporada termina en su fecha (30 jun / 31 dic), no al jugar la última jornada
            from alpha_football import dias as _dias_f, temporada as _T_f
            if _dias_f.activo(estado) and not _T_f.es_fin(estado):
                esta_finalizada = False
        except Exception as e_fin:
            logger.error(f"Error al leer el fin de temporada: {e_fin}")
    fase_copa, rival_copa = None, None
    try:
        from alpha_football.ui.copa_screen import rival_copa_pendiente
        fase_copa, rival_copa = rival_copa_pendiente(estado)
    except Exception as e_copa:
        logger.error(f"Error al consultar la copa pendiente: {e_copa}")
    return partido_usuario, esta_finalizada, fase_copa, rival_copa


def _iniciar_avance(estado) -> None:
    """v0.4.14.1: CONTINUAR ya no corre todos los días de golpe (cruzar una ronda de fichajes de la IA
    congelaba la pantalla varios segundos): los pasa de a uno por cuadro, a la vista."""
    from alpha_football import dias as _dias, calendario as _cal, temporada as _T
    prox = _cal.proximo_evento(estado)
    meta = prox['fecha'] if prox else _T.fin(estado)
    estado['hub_avance'] = {'desde': _dias.hoy(estado).isoformat(), 'meta': meta.isoformat(), 'sig': 0,
                            'total': {'dias': 0, 'correos': 0, 'ofertas': 0, 'eventos': 0}}


def _terminar_avance(estado) -> None:
    """Cierra el avance a la vista y deja el resumen de lo que pasó en el aviso de Inicio."""
    av = estado.pop('hub_avance', None)
    if av:
        from alpha_football import dias as _dias, noticias as _noticias
        _toast(estado, _dias.texto_resumen(av.get('total') or {}), color='azul')
        _noticias.reiniciar_feed(estado)       # v0.4.25.0: cada parada, el feed vuelve a las 3 noticias más recientes


def _paso_avance(estado, ahora: Optional[int] = None) -> bool:
    """Pasa un día más del avance de CONTINUAR, si ya toca. True mientras el avance siga; se detiene con las
    reglas de dias.continuar (llegó tu partido, una oferta, un evento o el último día de fichajes)."""
    av = estado.get('hub_avance')
    if not av:
        return False
    try:
        from alpha_football import dias as _dias
        ahora = pygame.time.get_ticks() if ahora is None else int(ahora)
        if ahora < int(av.get('sig', 0) or 0):
            return True
        r = _dias.avanzar_dia(estado)
        total = av['total']
        for k in ('dias', 'correos', 'ofertas', 'eventos'):
            total[k] = int(total.get(k, 0) or 0) + int(r.get(k, 0) or 0)
        if r.get('hito'):
            total['hito'] = r['hito']
        if r['dias'] and not _dias.debe_parar(r) and _dias.es_dia_de_continuar(estado):
            av['sig'] = ahora + MS_DIA_AVANCE
            return True
    except Exception as e_av:
        logger.error(f"Error en el avance de los días: {e_av}", exc_info=True)
    _terminar_avance(estado)
    return False


def avance_visible(estado) -> Optional[tuple]:
    """(fecha de hoy, días que van, días hasta tu próximo partido) mientras CONTINUAR avanza a la vista."""
    av = estado.get('hub_avance')
    if not av:
        return None
    try:
        from datetime import date
        from alpha_football import dias as _dias
        hoy, desde = _dias.hoy(estado), date.fromisoformat(av['desde'])
        return hoy, (hoy - desde).days, max(1, (date.fromisoformat(av['meta']) - desde).days)
    except Exception as e_av:
        logger.error(f"Avance de los días dañado: {e_av}")
        estado.pop('hub_avance', None)
        return None


def _dibujar_avance(screen, anim: tuple) -> None:
    """v0.4.14.1: tapa el botón grande con el día que va pasando: la fecha, la semana alrededor y el avance."""
    from datetime import timedelta
    from alpha_football import calendario as _cal
    fecha, k, total = anim
    r = R_JUGAR
    pygame.draw.rect(screen, M.TINTA, r)
    M.texto(screen, _cal.texto_fecha(fecha), (r.x + 18, r.y + 8), 36, 'titulo', M.PAPEL, ancho=236)
    M.texto(screen, f"Día {k} de {total}. Una tecla lo detiene", (r.x + 18, r.y + 54), 16, color=M.GRIS_CLARO, ancho=236)
    x0 = r.right - 16 - 7 * 44                 # la semana alrededor del día: la casilla del centro es hoy
    for i in range(7):
        d = fecha + timedelta(days=i - 3)
        rc = pygame.Rect(x0 + i * 44, r.y + 12, 40, 58)
        centro = i == 3
        pygame.draw.rect(screen, M.ROJO if centro else M.PAPEL, rc)
        color = M.PAPEL if centro else M.TINTA
        M.texto(screen, _cal.DIAS_SEM[d.weekday()], (rc.centerx, rc.y + 13), 14, color=color, ancla='center')
        M.texto(screen, d.day, (rc.centerx, rc.y + 38), 28, 'titulo', color, 'center')
    pygame.draw.rect(screen, M.GRIS, (r.x + 18, r.bottom - 12, r.width - 36, 5))
    pygame.draw.rect(screen, M.PAPEL, (r.x + 18, r.bottom - 12, (r.width - 36) * min(k, total) // max(1, total), 5))


def _avanzar_un_dia(estado) -> None:
    """v0.4.12.0: +1 DÍA (tecla D). Pasa un día y avisa lo que llegó; el día de un partido no hace nada."""
    try:
        from alpha_football import dias as _dias
        if _dias.es_dia_de_continuar(estado):
            _toast(estado, _dias.texto_resumen(_dias.avanzar_dia(estado)), color='azul')
            from alpha_football import noticias as _noticias
            _noticias.reiniciar_feed(estado)
    except Exception as e_dias:
        logger.error(f"Error al avanzar un día: {e_dias}")


def _avanzar_hora(estado) -> None:
    """v0.4.14.0: AVANZAR 1 HORA el último día. Cancela una confirmación de cierre pendiente."""
    try:
        from alpha_football import dia_final as _DF
        estado.pop('confirmar_cierre_mercado', None)
        if _DF.activo(estado):
            _toast(estado, _DF.texto_hora(_DF.avanzar_hora(estado)), color='azul')
            from alpha_football import noticias as _noticias
            _noticias.reiniciar_feed(estado)   # v0.4.25.0: cada hora del último día trae noticias nuevas
    except Exception as e_df:
        logger.error(f"Error al avanzar una hora: {e_df}")


def _momento_cierre(estado) -> list:
    """[día, horas que quedan]: el momento del último día en que se pide la confirmación de cierre."""
    from alpha_football import dia_final as _DF
    return [_DF._hoy_iso(estado), _DF.horas(estado)]


def _cierre_pedido(estado) -> bool:
    """v0.4.14.0: ¿sigue en pie la confirmación de CERRAR MERCADO? Solo si no pasó ni una hora ni un día desde
    que se pidió (también la cancelan cambiar de pestaña y salir del hub: render)."""
    try:
        if estado.get('confirmar_cierre_mercado') == _momento_cierre(estado):
            return True
    except Exception as e_df:
        logger.error(f"Error al leer la confirmación de cierre: {e_df}")
    estado.pop('confirmar_cierre_mercado', None)
    return False


def _pedir_cierre(estado) -> None:
    """v0.4.14.0: CERRAR MERCADO: la primera vez pide confirmación; la segunda (Enter, C o clic) cierra."""
    try:
        from alpha_football import dia_final as _DF
        if not _DF.activo(estado):
            return
        if _cierre_pedido(estado):
            estado.pop('confirmar_cierre_mercado', None)
            _DF.cerrar(estado)
            _toast(estado, "Mercado cerrado", color='rojo')
        else:
            estado['confirmar_cierre_mercado'] = _momento_cierre(estado)
    except Exception as e_df:
        logger.error(f"Error al cerrar el mercado: {e_df}")


def _accion_jugar(estado, partido_usuario, esta_finalizada, fase_copa) -> Optional[str]:
    """JUGAR: primero la copa si toca, después la liga o el cierre de temporada."""
    try:   # v0.4.14.0: el último día, JUGAR avanza una hora (o confirma el cierre si estaba pedido)
        from alpha_football import dia_final as _DF
        if _DF.activo(estado):
            if _cierre_pedido(estado):
                _pedir_cierre(estado)
            else:
                _avanzar_hora(estado)
            return None
    except Exception as e_df:
        logger.error(f"Error en el último día: {e_df}")
    try:   # v0.4.12.0: sin partido hoy, JUGAR corre los días hasta que pase algo
        from alpha_football import dias as _dias
        if _dias.es_dia_de_continuar(estado):
            _iniciar_avance(estado)        # v0.4.14.1: los días pasan a la vista, uno por cuadro (render)
            return None
    except Exception as e_dias:
        logger.error(f"Error al continuar los días: {e_dias}")
    if fase_copa:
        from alpha_football.ui.copa_screen import preparar_partido_copa
        if preparar_partido_copa(estado):
            return "prepartido_screen"
        _toast(estado, "No se pudo preparar el partido de copa", color='rojo')
        return None
    if esta_finalizada:
        return "resumen_temporada_screen"
    if partido_usuario is None or partido_usuario.jugado:
        return None
    estado['partido_actual'] = partido_usuario
    estado['match_mode'] = 'liga'
    return "prepartido_screen"


def _nombre_dt_rival(estado: Optional[dict], equipo) -> str:
    """Nombre del DT del club (el del motor de DTs, el puesto en el editor o el estilo como último recurso)."""
    try:
        from alpha_football import entrenadores as EN
        dt = EN.dt_de(estado or {}, equipo)
        if dt and dt.get('nombre'):
            return dt['nombre']
    except Exception as e:
        logger.error(f"No se pudo leer el DT de {getattr(equipo, 'nombre', '?')}: {e}")
    return getattr(equipo, 'dt_nombre', '') or (getattr(equipo, 'estilo_dt', '') or '?').capitalize()


def _nivel(equipo) -> int:
    """Media del mejor once actual (la media de toda la plantilla la bajan los juveniles)."""
    try:
        from alpha_football.market import nivel_club
        return nivel_club(equipo)
    except Exception as e:
        logger.error(f"No se pudo calcular el nivel de {getattr(equipo, 'nombre', '?')}: {e}")
        return int(getattr(equipo, 'ovr_promedio', 0) or 0)


def _textos_jugar(liga, mi_equipo, info, estado: Optional[dict] = None) -> tuple:
    """(línea grande, línea 2, línea 3, habilitado) del botón JUGAR."""
    try:   # v0.4.12.0: sin partido hoy, el botón grande es CONTINUAR
        from alpha_football import dias as _dias
        t = _dias.textos_hub(estado) if estado else None
        if t:
            return t[0], t[1], t[2], True
    except Exception as e_dias:
        logger.error(f"Error en los textos de CONTINUAR: {e_dias}")
    partido_usuario, esta_finalizada, fase_copa, rival_copa = info
    if fase_copa:
        return "JUGAR", f"{fase_copa} vs {(rival_copa or '?')[:26]}", "", True   # v3.8.0
    if esta_finalizada:
        return "AVANZAR TEMPORADA", "La liga terminó: cerrar la temporada", "", True
    if partido_usuario is None or partido_usuario.jugado:
        return "JUGAR", "Sin rival programado", "", False
    es_local = partido_usuario.local_id == mi_equipo.id
    op_id = partido_usuario.visitante_id if es_local else partido_usuario.local_id
    op = next((e for e in liga.equipos if e.id == op_id), None)
    from alpha_football.ui.postpartido import posicion_liga
    puesto = posicion_liga(liga, op_id) if op is not None else 0
    l2 = (f"LIGA · J{partido_usuario.jornada} vs {getattr(op, 'nombre', '?')[:24]}"
          + (f" ({puesto}º)" if puesto else "") + f" · {'LOCAL' if es_local else 'VISITANTE'}")
    l3 = (f"DT {_nombre_dt_rival(estado, op)[:22]}  ·  OVR {_nivel(op) if op is not None else '?'}  ·  "
          f"Tu OVR {_nivel(mi_equipo)}")
    return "JUGAR", l2, l3, True


PESTANAS_TABLA = [('noticias', "Noticias"), ('liga', "Liga"), ('copa', "Copa"), ('partidos', "Partidos")]


R_CUERPO_TABLA = pygame.Rect(R_TABLA.x + 10, R_TABLA.y + 46, R_TABLA.width - 20, R_TABLA.height - 52)     # pestañas LIGA y COPA


def rect_tab_tabla(clave: str) -> pygame.Rect:
    """v3.8.0: pestañas del panel de la derecha, arriba a la derecha (v0.4.23.0: noticias; también tus partidos)."""
    i = [c for c, _t in PESTANAS_TABLA].index(clave)
    return pygame.Rect(R_TABLA.right - 16 - (len(PESTANAS_TABLA) - i) * 92 + 6, R_TABLA.y + 10, 86, 28)


# --- v0.4.23.0: noticias en el panel de la derecha -------------------------------------------------------
INTERVALO_FEED_MS = 5000          # la ventana de tarjetas corre una noticia cada 5 s
FUNDIDO_MS = 180                  # fundido de entrada al cambiar a la pestaña NOTICIAS
VISIBLES_FEED = 3                 # v0.4.25.0: a la vez: la más reciente en grande y dos pequeñas debajo
HUECO_FEED = 12
ALTO_BREVE = 110
R_TARJETA_FEED = pygame.Rect(R_TABLA.x + 16, R_TABLA.y + 46, R_TABLA.width - 32, 224)    # la grande


def rects_feed(n: int) -> list:
    """Los rectángulos de las `n` (0-3) noticias visibles: la grande y, debajo, las pequeñas."""
    n = max(0, min(VISIBLES_FEED, int(n)))
    g = R_TARJETA_FEED
    if n < 2:
        return [g.copy()][:n]
    w = (g.width - (n - 2) * HUECO_FEED) // (n - 1)
    return [g.copy()] + [pygame.Rect(g.x + k * (w + HUECO_FEED), g.bottom + HUECO_FEED, w, ALTO_BREVE)
                         for k in range(n - 1)]


def feed_actual(estado: dict, ahora: int) -> tuple:
    """(noticias del feed, índice de la primera tarjeta visible). Se ven VISIBLES_FEED a la vez, la más reciente a la
    izquierda: arrancan las 3 últimas y, cada INTERVALO_FEED_MS (`ahora` en ms), la ventana corre una hacia las más
    viejas; al llegar a la más vieja vuelve a empezar. Vuelve al principio cuando llega una noticia nueva o cuando el
    juego se detiene (`noticias.reiniciar_feed`). `noticias.para_feed` recorre el calendario, así que la lista se
    guarda en `estado` y solo se recalcula al rotar o si cambia la lista."""
    from alpha_football import noticias as _N
    lista = _N.lista(estado)
    ultima = lista[0]['id'] if lista else None
    if estado.get('_feed_ultima') != ultima:          # llegó una noticia nueva: se empieza por ella
        estado['_feed_ultima'] = ultima
        estado['feed_t0'] = ahora
    t0 = estado.setdefault('feed_t0', ahora)
    paso = max(0, (ahora - t0) // INTERVALO_FEED_MS)
    clave = (len(lista), ultima)
    cache = estado.get('_feed_cache')
    if not cache or cache[0] != clave or cache[1] != paso:
        cache = (clave, paso, _N.para_feed(estado))
        estado['_feed_cache'] = cache
    feed = cache[2]
    posiciones = max(1, len(feed) - VISIBLES_FEED + 1)
    return feed, (paso % posiciones if feed else 0)


def noticia_del_feed_en(estado: dict, pos, ahora: Optional[int] = None) -> Optional[dict]:
    """La noticia cuya tarjeta del feed está en `pos` (None si el clic no cae en ninguna)."""
    feed, s = feed_actual(estado, pygame.time.get_ticks() if ahora is None else int(ahora))
    visibles = feed[s:s + VISIBLES_FEED]
    for n, r in zip(visibles, rects_feed(len(visibles))):
        if r.collidepoint(pos):
            return n
    return None


TABLA_TAB_INICIAL = 'noticias'     # v0.4.26.0: el panel de INICIO abre en NOTICIAS mientras no se elija otra pestaña


def _tabla_tab(estado: dict) -> str:
    """Pestaña activa del panel de la tabla de INICIO: la elegida o, sin elección todavía, NOTICIAS."""
    guardada = estado.get('hub_tabla_tab') or TABLA_TAB_INICIAL
    return guardada if guardada in ('copa', 'noticias', 'partidos') else 'liga'


def alternar_noticias(estado: dict, ahora: Optional[int] = None) -> None:
    """Tecla N: noticias ↔ la pestaña anterior del panel, con fundido."""
    ahora = pygame.time.get_ticks() if ahora is None else int(ahora)
    actual = _tabla_tab(estado)
    if actual == 'noticias':
        estado['hub_tabla_tab'] = estado.get('hub_tabla_prev') if estado.get('hub_tabla_prev') in ('copa', 'partidos') else 'liga'
    else:
        estado['hub_tabla_prev'] = actual
        estado['hub_tabla_tab'] = 'noticias'
    estado['feed_fade_ms'] = ahora
    estado['feed_t0'] = ahora        # la tarjeta arranca desde la primera


def _fijar_tabla_tab(estado: dict, clave: str, ahora: Optional[int] = None) -> None:
    """Clic en una pestaña de la tabla; las demás se recuerdan para volver con la tecla N."""
    if clave == 'noticias':
        if _tabla_tab(estado) != 'noticias':
            alternar_noticias(estado, ahora)
        return
    estado['hub_tabla_tab'] = clave
    estado['hub_tabla_prev'] = clave


def _render_feed(screen, estado: dict, ahora: int) -> None:
    """Pestaña NOTICIAS: la más reciente en grande y dos pequeñas; la ventana corre hacia las más viejas y vuelve a
    empezar en cada parada del juego."""
    from alpha_football.ui import noticias_visual as V
    feed, s = feed_actual(estado, ahora)
    if not feed:
        escenas_menu.poner(screen, (R_TABLA.x + 16, R_TABLA.y + 50, R_TABLA.width - 32, 264), ('kiosco',), escenas_menu.kiosco, M.TONO,
                           not estado.get('animaciones', True))
        M.texto(screen, "Sin noticias todavía", (R_TABLA.x + 18, R_TABLA.bottom - 60), 40, 'titulo', ancla='midleft')
        M.texto(screen, "Salen con cada jornada. El periodista está en eso.", (R_TABLA.x + 18, R_TABLA.bottom - 26), 18, color=M.GRIS,
                ancla='midleft')
    else:
        visibles = feed[s:s + VISIBLES_FEED]
        en_foco = navegacion.enfocado() if navegacion.activa(estado) else None
        if en_foco and en_foco['texto'] == 'NOTICIA':     # con el foco en una noticia, el feed no corre
            estado['feed_t0'] = estado.get('feed_t0', ahora) + max(0, ahora - estado.get('_feed_visto', ahora))
        estado['_feed_visto'] = ahora
        for k, (noticia, r) in enumerate(zip(visibles, rects_feed(len(visibles)))):
            navegacion.registrar(r, 'NOTICIA')
            screen.blit((V.destacada if k == 0 else V.breve)(noticia, r.w, r.h), r.topleft)
    t = ahora - int(estado.get('feed_fade_ms', -FUNDIDO_MS) or 0)
    if 0 <= t < FUNDIDO_MS:          # fundido de entrada: un velo de papel que se va aclarando
        cuerpo = R_TABLA.inflate(-8, -8)
        cuerpo.y, cuerpo.h = R_TABLA.y + 44, R_TABLA.height - 48
        velo = pygame.Surface(cuerpo.size)
        velo.fill(M.PAPEL)
        velo.set_alpha(255 - 255 * t // FUNDIDO_MS)
        screen.blit(velo, cuerpo.topleft)


def _render_tabla_liga(screen, estado, liga, mi_equipo) -> None:
    """Pestaña LIGA: la tabla con escudos, zonas, flechas y forma, y tu club en tinta."""
    from alpha_football.ui import torneo as TO

    def pintar(s, r):
        filas, z = TO.filas_liga(estado, liga), TO.zonas_liga(liga)
        n = max(1, len(filas))
        cortes = ((z['arriba'],) if z['arriba'] else ()) + ((n - z['abajo'],) if z['abajo'] else ())
        y = TO.tabla(s, (r.x, r.y, r.width, 0), filas, TO.COLS_INICIO, min(26, (r.height - 22 - 22) // n), 22, True, cortes, 17)
        TO.leyenda(s, r.x + 4, (y + r.bottom) // 2 + 1, z['leyenda'], r.width - 8)
    TO.lienzo(screen, ('inicio_liga', TO.version_liga(estado, liga), TO.zonas_liga(liga)['leyenda'][-1]), R_CUERPO_TABLA, pintar)


def _render_historial(screen, estado, historial: list, mouse_pos) -> None:
    """Pestaña PARTIDOS (v4.3.0: liga y copa): el resultado de cada uno, del más nuevo al más viejo."""
    from alpha_football.ui import torneo as TO
    maximo = max(0, len(historial) - PARTIDOS_VISIBLES)
    offset = min(estado.setdefault('hist_scroll_offset', 0), maximo)
    estado['hist_scroll_offset'] = offset
    if not historial:
        M.texto(screen, "Aún no has jugado esta temporada", (R_TABLA.centerx, R_TABLA.centery - 14), 28, 'titulo', ancla='center')
        M.texto(screen, "Invicto, técnicamente.", (R_TABLA.centerx, R_TABLA.centery + 18), 17, color=M.GRIS, ancla='center')
        return
    ancho = R_HIST.width - (44 if maximo else 0)
    if maximo:
        r_up, r_down = rects_historial()
        M.boton(screen, r_up, "▲", r_up.collidepoint(mouse_pos), offset > 0)
        M.boton(screen, r_down, "▼", r_down.collidepoint(mouse_pos), offset < maximo)
        M.deslizador(screen, (r_up.centerx - 4, r_up.bottom + 6, 8, r_down.y - r_up.bottom - 12), offset,
                     PARTIDOS_VISIBLES, len(historial), R_TABLA, lambda n: estado.__setitem__('hist_scroll_offset', n), 1)
    alto = R_HIST.height // PARTIDOS_VISIBLES
    for i, p in enumerate(historial[offset:offset + PARTIDOS_VISIBLES]):
        r = pygame.Rect(R_HIST.x, R_HIST.y + i * alto, ancho, alto)
        pygame.draw.line(screen, M.PISTA, (r.x, r.bottom - 1), (r.right, r.bottom - 1))
        letra = letra_partido(p)
        marcador = f"{p['gl']} - {p['gv']}"
        if p['penales']:   # definido por penales: gana quien pasó
            a, b = p['penales']
            marcador += f" ({a}-{b})"
        M.texto(screen, p['etiqueta'], (r.x + 4, r.centery), 16, 'negrita', M.GRIS, 'midleft', 40)
        cx = r.x + 48 + (ancho - 48 - 34) // 2
        medio = 52 if p['penales'] else 34
        for s, nombre in ((-1, p['local']), (1, p['visitante'])):
            M.insignia(screen, TO.club(estado, nombre) or nombre, (cx + s * (medio + 11), r.centery), min(24, alto - 4))
        M.texto(screen, marcador, (cx, r.centery), 18, 'negrita', M.TINTA, 'center', medio * 2 - 4)
        medio += 26
        M.texto(screen, p['local'], (cx - medio, r.centery), 17, 'negrita' if p['es_local'] else 'texto', M.TINTA, 'midright',
                cx - medio - r.x - 48)
        M.texto(screen, p['visitante'], (cx + medio, r.centery), 17, 'texto' if p['es_local'] else 'negrita', M.TINTA, 'midleft',
                r.right - 34 - cx - medio)
        _letra_forma(screen, pygame.Rect(r.right - 27, r.y + 3, 24, alto - 6), letra)


def _letra_forma(screen, r, letra: str, oscuro: bool = False) -> None:
    """G en tinta (papel sobre fondo oscuro), E hueca y P en rojo."""
    fondo, color = {'G': (M.PAPEL, M.TINTA) if oscuro else (M.TINTA, M.PAPEL), 'P': (M.ROJO, M.PAPEL)}.get(
        letra, (M.TINTA, M.PAPEL) if oscuro else (M.PAPEL, M.TINTA))
    pygame.draw.rect(screen, fondo, r)
    pygame.draw.rect(screen, M.PAPEL if oscuro else M.TINTA, r, 1)
    M.texto(screen, letra, r.center, 15, 'negrita', color, 'center')


R_VER_COPA = pygame.Rect(R_TABLA.x + 30, R_TABLA.bottom - 118, 260, 48)    # v0.4.26.0


def _sin_copa_continental(estado: dict) -> bool:
    """v0.4.26.0: True si tu club no juega la copa continental de la temporada (no clasificó o está en 2ª)."""
    try:
        from alpha_football import competiciones as CP
        return CP.tipo_copa_user(estado) is None
    except Exception as e:
        logger.error(f"Error al ver si juegas la copa continental: {e}")
        return False


def _abrir_copa_en_otras_ligas(estado: dict) -> str:
    """v0.4.26.0: VER COPA lleva a Otras ligas › Copas, con la copa de tu continente elegida."""
    from alpha_football.ui import copa_screen as S
    estado['otras_ligas_copas'] = True
    estado['otras_ligas_copa_sel'] = S.copa_de_region(estado)
    return 'otras_ligas_screen'


def _render_tabla_copa(screen, estado, mouse_pos=(0, 0)) -> None:
    """v3.8.0: tabla de la fase de liga (Champions) o tu grupo / los grupos (Libertadores).
    v0.4.26.0: si tu club no juega la copa, solo el botón VER COPA."""
    from alpha_football import competiciones as CP
    from alpha_football.ui import copa_screen as S
    tipo = S.copa_de_region(estado)
    c = CP.copa(estado, tipo)
    user = getattr(estado.get('mi_equipo'), 'nombre', '')
    from alpha_football.ui import torneo as TO, trofeos
    if _sin_copa_continental(estado):
        x = R_TABLA.x + 30
        q = R_CUERPO_TABLA
        M.poligono(screen, [(q.x + 340, R_TABLA.y + 46), (R_TABLA.right - 1, R_TABLA.y + 46), (R_TABLA.right - 1, R_TABLA.bottom - 1),
                            (q.x + 270, R_TABLA.bottom - 1)], escenas_menu.MODOS['torneo'][0])
        trofeos.trofeo(screen, tipo, (R_TABLA.right - 138, R_CUERPO_TABLA.centery), 270, 4)
        for i, ln in enumerate(("Este año", "la copa se ve", "por la tele")):
            M.texto(screen, ln, (x, R_TABLA.y + 98 + i * 44), 50, 'titulo', ancla='midleft', ancho=300)
        if c:
            sub = f"Campeón: {c['campeon']}" if c.get('campeon') else f"Va por: {c.get('fase_actual', '')}"
            M.texto(screen, sub, (x, R_TABLA.y + 230), 18, 'negrita', M.GRIS, 'midleft', 280)
        M.boton(screen, R_VER_COPA, "VER COPA", R_VER_COPA.collidepoint(mouse_pos))
        return
    if not c:
        M.vacio(screen, R_CUERPO_TABLA, 'copa', "La copa todavía no se sorteó")
        return
    r = R_CUERPO_TABLA
    ini = 0
    if c.get('llaves'):                                       # v0.4.27.0: con eliminatorias armadas, el cuadro
        def pintar(s, q):
            S.dibujar_llaves(s, q, c, user, True, estado)
    elif tipo == 'champions':
        filas = TO.filas_copa(estado, c, S.tabla_fase_liga(c), user, TO.zona_champions) if 'hub_copa_scroll' not in estado else None
        if filas is not None:                                 # se abre con tu club en el medio
            estado['hub_copa_scroll'] = S._primera_visible(None, filas, user)
        ini = estado['hub_copa_scroll']

        def pintar(s, q):
            S.dibujar_tabla_liga(s, q, c, user, True, estado)
    else:
        def pintar(s, q):
            S.dibujar_grupos(s, q, c, user, True, S.grupo_de(c, user), estado)
    TO.lienzo(screen, ('inicio_copa', user, ini, TO.version_copa(c)), r, pintar)
    if not c.get('llaves') and tipo == 'champions':
        M.deslizador(screen, (r.right - 9, r.y + 26, 8, r.height - 50), ini, S.VISIBLES_COPA, len(c['clubes']), R_TABLA,
                     lambda n: estado.__setitem__('hub_copa_scroll', n))


def _proximo_rival(estado, liga, mi_equipo, info) -> Optional[dict]:
    """El rival que se ve en grande: {'nombre', 'equipo', 'local', 'que', 'cuando', 'puesto'}; None si no queda partido."""
    partido, _fin, fase_copa, rival_copa = info
    from alpha_football import calendario as CAL, competiciones as CP
    ev = CAL.proximo_evento(estado)
    if fase_copa and rival_copa and (ev is None or ev['tipo'] != 'liga' or ev['rival'] != rival_copa):
        local = ev['local'] if ev is not None and ev['rival'] == rival_copa else None
        d = {'nombre': rival_copa, 'local': local, 'que': fase_copa, 'cuando': CAL.texto_fecha(ev['fecha'], False) if ev else ''}
    elif ev is not None:
        que = (f"Jornada {ev['num']} de {getattr(liga, 'num_jornadas', '?')}" if ev['tipo'] == 'liga'
               else {'UCL': CP.NOMBRE_COPA['champions'], 'LIB': CP.NOMBRE_COPA['libertadores']}.get(
                   ev['etiqueta'], str(ev['etiqueta'])))
        d = {'nombre': ev['rival'], 'local': ev['local'], 'que': que, 'cuando': CAL.texto_fecha(ev['fecha'], False)}
    else:
        return None
    eq = next((e for e in liga.equipos if e.nombre == d['nombre']), None)
    d['puesto'] = 0
    if eq is not None:
        from alpha_football.ui.postpartido import posicion_liga
        d['puesto'] = posicion_liga(liga, eq.id)
    d['equipo'] = eq or CP.equipo_por_nombre(estado, d['nombre'])
    return d


def _figura(estado, club, liga):
    """La figura de un club para el cartel (sin dorsal: el busto lo cortaría)."""
    from alpha_football.ui import figuras_tinta
    j = personajes.figura(club) if club is not None and not isinstance(club, str) else None
    salto = personajes.salto(estado, j, liga.equipos if club in liga.equipos else [club]) if j is not None else 0
    p = figuras_tinta.persona(j, club, salto)
    p.numero = ''
    return p


def _render_rival(screen, estado, liga, mi_equipo, info, l2: str, l3: str) -> None:
    """El cartel: tu figura contra la suya, cada una en el color de su club, y debajo contra quién juegas."""
    r = R_RIVAL
    d = _proximo_rival(estado, liga, mi_equipo, info)
    clave = (id(mi_equipo), d and d['nombre'], getattr(liga, 'jornada_actual', 0), estado.get('temporada'))
    cache = estado.get('_hub_cartel')
    if not cache or cache[0] != clave:                        # la figura se elige una vez por partido
        mia, uno = _figura(estado, mi_equipo, liga), escenas_menu.color_de(mi_equipo)
        if d is None:
            cache = (clave, ('solo', mia.clave, uno), escenas_menu.solo(mia, uno), uno)
        else:
            club = d['equipo'] or d['nombre']
            suya, otro = _figura(estado, club, liga), escenas_menu.color_rival(mi_equipo, club)
            cache = (clave, ('cartel', mia.clave, suya.clave, uno, otro), escenas_menu.cartel(mia, suya, uno, otro), uno)
        estado['_hub_cartel'] = cache
    pie = pygame.Rect(r.x, r.bottom - 100, r.width, 100)
    escenas_menu.poner(screen, (r.x, r.y, r.width, r.height - pie.height), cache[1], cache[2], cache[3],
                       not estado.get('animaciones', True))
    pygame.draw.rect(screen, (26, 26, 28), pie)
    x = r.x + 20
    if d is None:
        M.etiqueta(screen, l2 or "Liga terminada", (r.x, r.y), 18, ancho=r.width)
        M.texto(screen, "Se acabó la temporada", (x, pie.y + 40), 52, 'titulo', M.PAPEL, 'midleft', r.width - 40)
        M.texto(screen, l3 or "Vacaciones: tres días y con el teléfono prendido.", (x, pie.y + 78), 18, 'texto', M.GRIS_CLARO,
                'midleft', r.width - 40)
        return
    donde = "" if d['local'] is None else (", de local" if d['local'] else ", de visitante")
    M.etiqueta(screen, f"{d['que']}{donde}" + (f", {d['cuando']}" if d['cuando'] else ""), (r.x, r.y), 18, ancho=r.width)
    ancho = r.width - 216
    ls, px = M.lineas_que_caben(d['nombre'], ancho, 56, 'titulo', 1, 34)
    if M.fuente(px, 'titulo').size(d['nombre'])[0] > ancho:        # un nombre kilométrico va en dos líneas
        ls, px = M.lineas_que_caben(d['nombre'], ancho, 32, 'titulo', 2, 24)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, pie.y + 38 + (2 * i - len(ls) + 1) * 15), px, 'titulo', M.PAPEL, 'midleft', ancho)
    M.texto(screen, (f"{d['puesto']}º, " if d['puesto'] else "") + f"DT {_nombre_dt_rival(estado, d['equipo'])}", (x, pie.y + 78), 18,
            'texto', M.GRIS_CLARO, 'midleft', ancho, 14)
    for cx, valor, texto, color in ((r.right - 128, _nivel(mi_equipo), "tu once", M.PAPEL),
                                    (r.right - 46, _nivel(d['equipo']) if d['equipo'] else "?", "el suyo", M.GRIS_CLARO)):
        M.texto(screen, valor, (cx, pie.y + 40), 54, 'titulo', color, 'center')
        M.texto(screen, texto, (cx, pie.y + 78), 17, 'texto', M.GRIS_CLARO, 'center')


def _render_jugar(screen, estado, textos, foco: int, mouse_pos) -> None:
    """El botón rojo: JUGAR / CONTINUAR (con +1 DÍA) / ÚLTIMO DÍA (con sus dos botones) / AVANZAR TEMPORADA."""
    l1, l2, _l3, habilitado = textos
    r = R_JUGAR
    sueltos = {'CONTINUAR': [(R_DIA, "+1 DÍA")],
               'ÚLTIMO DÍA': [(R_HORA, "AVANZAR 1 HORA"),
                              (R_CERRAR, "¿CERRAR? ENTER" if _cierre_pedido(estado) else "CERRAR MERCADO")]}.get(l1, [])
    encima = habilitado and (r.collidepoint(mouse_pos) or foco == 0) and not any(b.collidepoint(mouse_pos) for b, _t in sueltos)
    navegacion.registrar(r, l1, principal=True)
    M.boton(screen, r, "", encima, habilitado, principal=True, registrar=False)
    color = M.PAPEL if habilitado else M.APAGADO
    ancho = (sueltos[0][0].x if sueltos else r.right - 100) - r.x - 34
    M.texto(screen, l1, (r.x + 20, r.y + 40), 64, 'titulo', color, 'midleft', ancho, 30)
    M.texto(screen, l2, (r.x + 21, r.bottom - 17), 18, 'negrita', color, 'midleft', ancho, 14)
    if not sueltos and habilitado:                           # la flecha
        x, y = r.right - (78 if encima else 88), r.centery
        pygame.draw.rect(screen, color, (x, y - 2, 46, 5))
        M.poligono(screen, [(x + 32, y - 17), (x + 48, y - 17), (x + 68, y), (x + 48, y + 17), (x + 32, y + 17), (x + 46, y)], color)
    for b, t in sueltos:
        M.boton(screen, b, t, b.collidepoint(mouse_pos), px=19)


def _render_jornada(screen, estado, liga, mi_equipo, foco: int, mouse_pos) -> None:
    """Los partidos de una jornada en dos columnas, sin cajas; solo el tuyo resalta."""
    r = R_JORNADA
    j = _jornada_vista(estado, liga)
    d = M.texto(screen, f"Jornada {j}", (r.x, r.y + 16), 32, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, f"de {getattr(liga, 'num_jornadas', '?')}", (d.right + 10, r.y + 17), 17, 'texto', M.GRIS_CLARO, 'midleft')
    for b, s in zip(_rects_jornada(), "<>"):
        navegacion.registrar(b, s)
        encima = b.collidepoint(mouse_pos)
        pygame.draw.rect(screen, M.PAPEL if encima else (58, 58, 58), b)
        if foco == 1:
            pygame.draw.rect(screen, M.ROJO, b, 3)
        M.texto(screen, "◀" if s == "<" else "▶", b.center, 17, 'negrita', M.TINTA if encima else M.PAPEL, 'center')
    equipos = {e.id: e for e in liga.equipos}
    partidos = sorted((p for p in getattr(liga, 'calendario', []) or [] if p.jornada == j),
                      key=lambda p: mi_equipo.id not in (p.local_id, p.visitante_id))
    if not partidos:
        M.texto(screen, "No hay partidos en esta jornada.", (r.x, r.y + 60), 18, 'texto', M.GRIS_CLARO, 'midleft')
        return
    filas = -(-len(partidos) // 2)
    w, h = (r.width - 20) // 2, min(26, (r.height - 36) // filas)
    px = max(14, min(17, h - 4))
    for i, p in enumerate(partidos):
        c = pygame.Rect(r.x + i // filas * (w + 20), r.y + 36 + i % filas * h, w, h)
        mio = mi_equipo.id in (p.local_id, p.visitante_id)
        if mio:
            pygame.draw.rect(screen, M.PAPEL, c)
        color = M.TINTA if mio else (212, 212, 212)
        medio = c.centerx
        lado = w // 2 - 50
        gl, gv = (int(p.goles_local), int(p.goles_visitante)) if p.jugado else (0, 0)
        for eid, s, ancla, gana in ((p.local_id, -1, 'midright', gl > gv), (p.visitante_id, 1, 'midleft', gv > gl)):
            M.insignia(screen, equipos.get(eid), (medio + s * 34, c.centery), h - 4)
            M.texto(screen, getattr(equipos.get(eid), 'nombre', '?'), (medio + s * 48, c.centery), px, 'negrita' if mio or gana else 'texto', color, ancla, lado, 14)
        M.texto(screen, f"{gl} - {gv}" if p.jugado else "vs", (medio, c.centery), px, 'negrita', color if p.jugado or mio else (150, 150, 150),
                'center')


def _render_club(screen, estado, mi_equipo, historial: list) -> None:
    """Tu club en voz baja: la plata en grande y lo demás en tres renglones."""
    from alpha_football.directiva import calif_dt, confianza                  # v3.1.0
    r = R_CLUB
    saldo = getattr(mi_equipo, 'balance', 0)
    d = M.texto(screen, f"{'-' if saldo < 0 else ''}${abs(saldo) / 1_000_000:.1f}M", (r.x, r.y + 22), 52, 'titulo', M.ROJO_CLARO if saldo < 0 else M.PAPEL, 'midleft')
    M.texto(screen, "de saldo", (d.right + 10, r.y + 28), 17, 'texto', M.GRIS_CLARO, 'midleft')
    fx = r.right - 26 * min(5, len(historial)) + 4             # los últimos cinco, de liga y de copas
    if historial:
        M.texto(screen, "Forma", (fx - 10, r.y + 22), 17, 'texto', M.GRIS_CLARO, 'midright')
    for p in reversed(historial[:5]):
        _letra_forma(screen, pygame.Rect(fx, r.y + 11, 22, 22), letra_partido(p), True)
        fx += 26
    x = r.x
    for valor, texto in ((len(mi_equipo.jugadores), "en plantilla"), (confianza(estado), "de confianza"), (calif_dt(estado), "tu nota de DT")):
        d = M.texto(screen, valor, (x, r.y + 65), 30, 'titulo', M.PAPEL, 'midleft')
        x = M.texto(screen, texto, (d.right + 7, r.y + 66), 17, 'texto', M.GRIS_CLARO, 'midleft').right + 22
    obj = (estado.get('datos_carrera') or {}).get('objetivo') or {}
    if obj:
        M.texto(screen, f"Objetivo: {obj.get('texto', '')}", (r.x, r.y + 96), 18, 'negrita', M.PAPEL, 'midleft', r.width, 14)
    g = max(mi_equipo.jugadores, key=lambda jj: getattr(jj, 'goles', 0), default=None)
    pie = (f"Goleador: {g.nombre} {g.apellido} ({g.goles})" if g is not None and getattr(g, 'goles', 0) > 0
           else "Goleador: vacante. Se aceptan voluntarios.")
    M.texto(screen, pie, (r.x, r.y + 122), 17, 'texto', M.GRIS_CLARO, 'midleft', r.width, 14)


R_PEND_CAB = pygame.Rect(R_AVISOS.x, R_AVISOS.y, 150, R_AVISOS.height)
R_PEND_MAS = pygame.Rect(R_PEND_CAB.x + 8, R_PEND_CAB.y + 27, R_PEND_CAB.width - 16, 20)
R_COPA_LINEA = pygame.Rect(R_AVISOS.right - 330, R_AVISOS.y, 330, R_AVISOS.height)
VISIBLES_PENDIENTES = 4
SIN_PENDIENTES = "Nada pendiente. Sospechoso: revisa que el club siga ahí."


def rects_pendientes() -> list:
    """Las cuatro líneas de pendientes (dos columnas, de arriba abajo)."""
    x0 = R_PEND_CAB.right + 6
    w = (R_COPA_LINEA.x - x0 - 6) // 2
    return [pygame.Rect(x0 + i // 2 * w, R_AVISOS.y + 3 + i % 2 * 22, w - 4, 22) for i in range(VISIBLES_PENDIENTES)]


def pendientes_visibles(estado: dict, lista: list) -> list:
    """Las cuatro que tocan; «y N más» pasa a las siguientes."""
    pagina = int(estado.get('hub_pend_pagina', 0))
    if pagina * VISIBLES_PENDIENTES >= len(lista):
        pagina = estado['hub_pend_pagina'] = 0
    return lista[pagina * VISIBLES_PENDIENTES:(pagina + 1) * VISIBLES_PENDIENTES]


def _render_pendientes(screen, estado, mouse_pos) -> None:
    """La franja de abajo: lo que pide atención (cada línea lleva a su pantalla) y tu copa."""
    from alpha_football.ui.copa_screen import linea_copa_user
    lista = pendientes.listar(estado)
    pygame.draw.rect(screen, (38, 38, 40), R_AVISOS)
    mas = len(lista) - VISIBLES_PENDIENTES
    M.texto(screen, "Pendientes", (R_PEND_CAB.centerx, R_PEND_CAB.y + (15 if mas > 0 else 25)), 26, 'titulo', M.PAPEL,
            'center')
    if mas > 0:
        navegacion.registrar(R_PEND_MAS, "MÁS PENDIENTES")
        encima = R_PEND_MAS.collidepoint(mouse_pos)
        if encima:
            pygame.draw.rect(screen, M.PAPEL, R_PEND_MAS)
        M.texto(screen, f"y {mas} más", R_PEND_MAS.center, 15, 'negrita', M.TINTA if encima else M.PAPEL, 'center')
    if mas > 0:          # la rueda sobre la franja pasa de tanda, como «y N más»
        rueda.zona(R_AVISOS, int(estado.get('hub_pend_pagina', 0)), 1, -(-len(lista) // VISIBLES_PENDIENTES),
                   lambda n: estado.__setitem__('hub_pend_pagina', n), paso=1)
    visibles = pendientes_visibles(estado, lista)
    if not lista:
        M.texto(screen, SIN_PENDIENTES, ((R_PEND_CAB.right + R_COPA_LINEA.x) // 2, R_AVISOS.centery), 18,
                color=M.GRIS_CLARO, ancla='center', ancho=R_COPA_LINEA.x - R_PEND_CAB.right - 24, minimo=14)
    for p, r in zip(visibles, rects_pendientes()):
        navegacion.registrar(r, p['texto'])
        encima = r.collidepoint(mouse_pos)
        color = M.PAPEL if p['malo'] else M.GRIS_CLARO
        if encima:
            pygame.draw.rect(screen, M.PAPEL, r)
            color = M.TINTA
        if p['malo']:                                        # solo lo urgente lleva marca
            pygame.draw.rect(screen, M.ROJO_CLARO, (r.x + 5, r.centery - 5, 10, 10))
        M.texto(screen, p['texto'], (r.x + 22, r.centery), 16, 'negrita' if p['malo'] else 'texto', color, 'midleft',
                r.width - 28, 14)
    linea = linea_copa_user(estado) or "Sin copa este año. Más siesta."
    ancho = R_COPA_LINEA.width - 24
    lineas, px = M.lineas_que_caben(linea, ancho, 16, 'negrita', 2, 14)
    for i, t in enumerate(lineas):
        M.texto(screen, t, (R_COPA_LINEA.x + 14, R_COPA_LINEA.centery + (2 * i - len(lineas) + 1) * 9), px, 'negrita', M.PAPEL, 'midleft',
                ancho)


def _clic_pendientes(estado, pos) -> Optional[str]:
    lista = pendientes.listar(estado)
    if len(lista) > VISIBLES_PENDIENTES and R_PEND_MAS.collidepoint(pos):
        estado['hub_pend_pagina'] = int(estado.get('hub_pend_pagina', 0)) + 1
        return None
    for p, r in zip(pendientes_visibles(estado, lista), rects_pendientes()):
        if r.collidepoint(pos):
            return _abrir(estado, p['destino'])
    return None


def _revisar_resumen(estado, anterior) -> None:
    """Abre «Dónde ibas» al cargar y «Mientras no mirabas» cuando pasaron varios días de golpe."""
    try:
        if estado.pop('resumen_al_cargar', False):
            estado['resumen_ventana'] = {'titulo': "Dónde ibas", 'lineas': resumen_vuelta.donde_ibas(estado)}
            estado.pop('_resumen_foto', None)
        from alpha_football import dias as _dias
        ahora = pygame.time.get_ticks()
        antes = estado.get('_resumen_foto')
        mismo_dia = antes is not None and antes['dia'] == _dias.hoy(estado).isoformat()
        if mismo_dia and anterior is None and 0 <= ahora - antes['ms'] < 500:
            return
        nueva = dict(resumen_vuelta.foto(estado), ms=ahora)
        estado['_resumen_foto'] = nueva
        if (antes and antes['partida'] == nueva['partida'] and anterior not in VUELVEN_A_JUGAR
                and resumen_vuelta.dias_entre(antes, nueva) >= resumen_vuelta.DIAS_MINIMOS):
            lineas = resumen_vuelta.que_paso(estado, antes)
            if lineas:
                estado['resumen_ventana'] = {'titulo': "Mientras no mirabas", 'lineas': lineas}
    except Exception as e:
        logger.error(f"No se pudo armar el resumen: {e}", exc_info=True)


def _render_inicio(screen, estado, liga, mi_equipo, info, mouse_pos, click_pos) -> Optional[str]:
    """Tablero de Inicio: tu rival, JUGAR, noticias / tabla / copa / partidos, la jornada, tu club y los avisos."""
    partido_usuario, esta_finalizada, fase_copa, _rival = info
    foco = -1 if navegacion.activa(estado) else int(estado.get('hub_foco', 0))
    tabla_tab = _tabla_tab(estado)   # v0.4.23.0: + noticias; v0.4.26.0: NOTICIAS es la pestaña inicial
    historial = partidos_historial(estado)
    textos = _textos_jugar(liga, mi_equipo, info, estado)
    l1, l2, l3, habilitado = textos

    def panel():
        pygame.draw.rect(screen, M.PAPEL, R_TABLA)
        titulo = dict(PESTANAS_TABLA)[tabla_tab]
        if tabla_tab == 'copa':
            from alpha_football import competiciones as CP
            from alpha_football.ui import copa_screen as S
            titulo = CP.NOMBRE_COPA.get(S.copa_de_region(estado), "Copa")
        M.texto(screen, titulo, (R_TABLA.x + 16, R_TABLA.y + 25), 34, 'titulo', ancla='midleft', ancho=190)
        M.pestanas(screen, [(c, t, rect_tab_tabla(c)) for c, t in PESTANAS_TABLA], tabla_tab, mouse_pos)
        if tabla_tab == 'noticias':
            _render_feed(screen, estado, pygame.time.get_ticks())
        elif tabla_tab == 'copa':
            _render_tabla_copa(screen, estado, mouse_pos)
        elif tabla_tab == 'partidos':
            _render_historial(screen, estado, historial, mouse_pos)
        else:
            _render_tabla_liga(screen, estado, liga, mi_equipo)

    def jugar():
        _render_jugar(screen, estado, textos, foco, mouse_pos)
        anim = avance_visible(estado)     # v0.4.14.1: los días de CONTINUAR pasando sobre el botón
        if anim:
            _dibujar_avance(screen, anim)

    for nombre, dibujar in (('el rival', lambda: _render_rival(screen, estado, liga, mi_equipo, info, l2, l3)),
                            ('JUGAR', jugar), ('el panel de la derecha', panel),
                            ('la jornada', lambda: _render_jornada(screen, estado, liga, mi_equipo, foco, mouse_pos)),
                            ('tu club', lambda: _render_club(screen, estado, mi_equipo, historial)),
                            ('los pendientes', lambda: _render_pendientes(screen, estado, mouse_pos))):
        try:
            dibujar()
        except Exception as e:
            logger.error(f"Error al dibujar {nombre}: {e}", exc_info=True)

    if estado.get('animaciones', True):
        try:
            hub_secciones.alistar(estado)
        except Exception as e:
            logger.error(f"No se pudieron adelantar las secciones: {e}")

    # --- Clics ---
    if not click_pos:
        return None
    pestana = next((c for c, _t in PESTANAS_TABLA if rect_tab_tabla(c).collidepoint(click_pos)), None)
    r_up, r_down = rects_historial()
    r_prev, r_next = _rects_jornada()
    max_offset = max(0, len(historial) - PARTIDOS_VISIBLES)
    if pestana:
        _fijar_tabla_tab(estado, pestana)
    elif tabla_tab == 'copa' and R_VER_COPA.collidepoint(click_pos) and _sin_copa_continental(estado):
        return _abrir_copa_en_otras_ligas(estado)                  # v0.4.26.0: VER COPA
    elif tabla_tab == 'noticias' and noticia_del_feed_en(estado, click_pos) is not None:
        from alpha_football.ui import noticias_screen as _NS
        return _NS.abrir(estado, noticia_del_feed_en(estado, click_pos)['id'])
    elif tabla_tab == 'partidos' and r_up.collidepoint(click_pos):
        estado['hist_scroll_offset'] = max(0, estado.get('hist_scroll_offset', 0) - 1)
    elif tabla_tab == 'partidos' and r_down.collidepoint(click_pos):
        estado['hist_scroll_offset'] = min(max_offset, estado.get('hist_scroll_offset', 0) + 1)
    elif l1 == "ÚLTIMO DÍA" and R_HORA.collidepoint(click_pos):      # v0.4.14.0
        estado['hub_foco'] = 0
        _avanzar_hora(estado)
    elif l1 == "ÚLTIMO DÍA" and R_CERRAR.collidepoint(click_pos):
        estado['hub_foco'] = 0
        _pedir_cierre(estado)
    elif l1 == "CONTINUAR" and R_DIA.collidepoint(click_pos):      # v0.4.12.0
        estado['hub_foco'] = 0
        _avanzar_un_dia(estado)
    elif R_JUGAR.collidepoint(click_pos):
        estado['hub_foco'] = 0
        if habilitado:
            return _accion_jugar(estado, partido_usuario, esta_finalizada, fase_copa)
    elif r_prev.collidepoint(click_pos):
        estado['hub_foco'] = 1
        _mover_jornada(estado, liga, -1)
    elif r_next.collidepoint(click_pos):
        estado['hub_foco'] = 1
        _mover_jornada(estado, liga, 1)
    else:
        return _clic_pendientes(estado, click_pos)
    return None


def _no_leidas_noticias(estado) -> int:
    """v0.4.23.0: contador de la tarjeta NOTICIAS. `noticias.no_leidas` recorre el calendario, así que solo se
    recalcula cuando cambia la lista (alta, baja o una noticia leída); por cuadro solo se cuentan ≤ 50 dicts."""
    from alpha_football import noticias as _N
    lista = _N.lista(estado)
    clave = (len(lista), lista[0]['id'] if lista else None, sum(1 for n in lista if n.get('leida')))
    cache = estado.get('_hub_no_leidas_noticias')
    if not cache or cache[0] != clave:
        cache = (clave, _N.no_leidas(estado))
        estado['_hub_no_leidas_noticias'] = cache
    return cache[1]


def _pendientes(estado, destino: str) -> int:
    """Lo que espera respuesta en una pantalla (el número rojo de su tarjeta y de su sección)."""
    try:
        if destino == 'ofertas_screen':
            return len(estado.get('ofertas_recibidas') or [])
        if destino == 'mira_screen':                                  # respuestas a lo que ofreciste
            from alpha_football.tratos import por_ver
            return por_ver(estado)
        if destino == 'notificaciones_screen':                        # v3.1.0
            from alpha_football.correo import no_leidos
            return no_leidos(estado)
        if destino == 'ofertas_dt_screen':                            # v3.4.0 (v4.7.0: + la oferta por calificación)
            from alpha_football.ui.ofertas_dt_screen import filas
            return len(filas(estado))
        if destino == 'noticias_screen':                              # v0.4.23.0
            return _no_leidas_noticias(estado)
    except Exception as e:
        logger.error(f"No se pudo contar lo pendiente de {destino}: {e}")
    return 0


def texto_cabecera(estado: dict) -> str:
    """'Premier League, 1ª división · Club · Temporada 1 · 15 ago, jornada 3 de 22' (la línea bajo la barra)."""
    from alpha_football.paises import nombre_liga            # v3.7.0: nombre del editor
    from alpha_football.ui.aviso_mercado import fecha_corta  # v0.4.13.0
    liga, mi = estado['liga'], estado['mi_equipo']
    div = getattr(liga, 'division', 1) or 1
    return (f"{mi.nombre[:26]}  ·  {nombre_liga(liga.tipo, div)[:32]}, {div}ª división  ·  "
            f"Temporada {estado.get('temporada', 1)}  ·  {fecha_corta(estado)}, jornada "
            f"{getattr(liga, 'jornada_actual', 1)} de {getattr(liga, 'num_jornadas', 14)}")


def rects_de_pestana(tab: str) -> list:
    """El sitio de cada tarjeta de una sección, en el orden de TARJETAS."""
    return hub_secciones.rects(tab, [t[2] for t in TARJETAS[tab]]) if tab in TARJETAS else []


def _render_tarjetas(screen, estado, tab, mouse_pos, click_pos) -> Optional[str]:
    """Dirección, Oficina, Negociaciones y Finanzas: cada una con su fondo y sus tarjetas (hub_secciones.py)."""
    tarjetas = TARJETAS.get(tab, [])
    rects = rects_de_pestana(tab)
    foco = -1 if navegacion.activa(estado) else int(estado.get('hub_foco', 0))
    try:
        hub_secciones.adorno(screen, tab)
        datos = hub_tarjetas.datos(estado, [t[2] for t in tarjetas])
        for i, ((titulo, sub, destino), rect) in enumerate(zip(tarjetas, rects)):
            navegacion.registrar(rect, titulo, principal=destino == hub_secciones.MANDA[tab])
            hub_secciones.dibujar(screen, tab, destino, titulo, sub, datos.get(destino), estado,
                                  rect.collidepoint(mouse_pos) or i == foco, _pendientes(estado, destino))
    except Exception as e_tarj:
        logger.error(f"Error al dibujar las tarjetas de {tab}: {e_tarj}")
    if click_pos:
        for i, ((_t, _s, destino), rect) in enumerate(zip(tarjetas, rects)):
            if rect.collidepoint(click_pos):
                estado['hub_foco'] = i
                return _abrir(estado, destino)
    return None


def _color_barra(screen, tab: str, cuentas: dict) -> None:
    """Sobre la barra: la sección abierta, en su color; las demás, con una raya del suyo."""
    for clave, t in M.SECCIONES:
        color, r = hub_secciones.COLORES.get(clave, (None, None, None))[2], M.rects_nav()[clave]
        if color is None:
            continue
        if clave != tab:
            pygame.draw.rect(screen, color, (r.x + 22, r.bottom - 5, r.width - 44, 3))
            continue
        M.tira(screen, r.inflate(0, -6), color, 12)
        d = M.texto(screen, t, r.center, 19, 'negrita', M.TINTA, 'center', r.width - 44)
        if cuentas.get(clave):
            M.punto(screen, (d.right + 14, r.centery), cuentas[clave])


# --- Renderizador del hub ═════════════════════════════════════════════════════

def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """
    Hub de carrera (v2.4.0): columnas arriba y el contenido de la pestaña activa.
    Retorna la siguiente pantalla o None para seguir aquí.
    """
    try:
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')
        if not liga or not mi_equipo:
            logger.error("Error resiliente: No hay liga o equipo cargado en el estado de liga.")
            return "menu"

        try:
            inicializar_calendario_liga(liga)
        except Exception as error_fixtures:
            logger.error(f"Error al inicializar fixtures de liga: {error_fixtures}")

        from alpha_football import ciudad      # recién cargada la partida, la plantilla vuelve a tener su ciudad
        ciudad.marcar(estado)

        try:  # v2.9.1 / v0.5.0: despido, veredicto o ascensos/descensos pendientes (también de un save)
            from alpha_football.ui.resumen_temporada_screen import (
                restaurar_cierre, siguiente_pantalla_tras_temporada)
            from alpha_football.directiva import restaurar_despido
            restaurar_cierre(estado)
            if restaurar_despido(estado):
                return "despido_screen"
            _sig_cierre = siguiente_pantalla_tras_temporada(estado)
            if _sig_cierre in ("veredicto_screen", "promo_releg_screen"):
                return _sig_cierre
        except Exception as e_desp:
            logger.error(f"Error al revisar el cierre pendiente: {e_desp}")

        # v0.4.17.0: gala del Balón de Oro / Sudamericano del Año (solo si alguien del podio es de tu club)
        if (estado.get('datos_carrera') or {}).get('gala_premio_pendiente'):
            return 'gala_balon_screen'
        if (estado.get('datos_carrera') or {}).get('copa_nac_festejo'):     # ganaste la copa de tu país
            return 'copa_nacional_screen'
        try:                                              # un título, un fichaje de cartel, un debut… se cuentan en escena
            from alpha_football import momentos
            _hoy = (estado.get('temporada', 1), getattr(liga, 'jornada_actual', 1), len(getattr(liga, 'equipos', ())),
                    momentos.campeon_de_copa(estado))
            if estado.get('_momentos_copa') != _hoy:
                estado['_momentos_copa'] = _hoy
                momentos.revisar_copa(estado)
            if momentos.pendiente(estado) and not estado.get('hub_avance'):
                return 'momento_screen'
        except Exception as e_mom:
            logger.error(f"Error al buscar grandes momentos: {e_mom}")

        try:    # un capítulo nuevo de tus historias entra solo (una vez; no a mitad de un avance de días)
            from alpha_football import historias
            if not estado.get('hub_avance') and historias.por_mostrar(estado):
                return 'historia_screen'
        except Exception as e_hist:
            logger.error(f"Error al revisar las historias: {e_hist}")

        # v3.8.0: las copas (motor de competiciones) avanzan sin abrir su pantalla. Solo se
        # sincroniza cuando cambia la temporada, la jornada o el club del user.
        try:
            from alpha_football.ui.copa_screen import sincronizar_copa_user

            def _clave_copa():
                return (estado.get('temporada', 1), getattr(liga, 'jornada_actual', 1),
                        getattr(mi_equipo, 'nombre', ''))
            if estado.get('_hub_copa_sync') != _clave_copa():
                sincronizar_copa_user(estado)
                estado['_hub_copa_sync'] = _clave_copa()
        except Exception as e_sync:
            logger.error(f"Error al sincronizar la copa: {e_sync}")

        try:  # v2.9.0: contratos para toda la partida (una vez; saves viejos incluidos)
            dc = estado.setdefault('datos_carrera', {})
            from alpha_football.finanzas import asegurar_contratos, migrar_economia, migrar_sueldos_por_liga
            if not dc.get('contratos_v290'):
                asegurar_contratos(estado)
                dc['contratos_v290'] = True
                dc['economia_v2'] = True          # v4.6.0: carrera nueva: ya nace con los sueldos nuevos
            else:
                migrar_economia(estado)           # v4.6.0: save viejo: sueldos ×1.6 una sola vez
            migrar_sueldos_por_liga(estado)       # v0.6.0.4: Arabia y la MLS pagan más también en partidas empezadas
        except Exception as e_con:
            logger.error(f"Error al asignar contratos: {e_con}")
        # v0.4.27.0: el techo de 350 M$ ya no recorta al cargar: solo el presupuesto nuevo al empezar temporada
        try:  # v2.8.0 (v4.6.0: después de migrar sueldos): objetivo de la temporada (una vez por temporada / club)
            from alpha_football.directiva import definir_objetivo
            definir_objetivo(estado)
        except Exception as e_obj:
            logger.error(f"Error al definir el objetivo: {e_obj}")
        try:  # v3.2.0: contrato del DT (saves viejos) y objetivo internacional
            from alpha_football.carrera_dt import asegurar_contrato
            asegurar_contrato(estado)
            from alpha_football.directiva import definir_objetivo_copa
            definir_objetivo_copa(estado)
            from alpha_football.directiva import definir_objetivo_nacional
            definir_objetivo_nacional(estado)
            from alpha_football.entrenadores import asegurar_dts   # v3.4.0: DT en cada club IA
            asegurar_dts(estado)
        except Exception as e_dt:
            logger.error(f"Error en contrato/objetivo de copa: {e_dt}")

        try:     # la cinta siempre en un brazo: el hub avisa si no hay capitán o si el tuyo se fue
            from alpha_football import capitan
            capitan.revisar(estado)
        except Exception as e_cap:
            logger.error(f"Error al revisar al capitán: {e_cap}")

        info = _info_partido(estado, liga, mi_equipo)
        partido_usuario, esta_finalizada, fase_copa, _rival = info
        max_offset = max(0, len(partidos_historial(estado)) - PARTIDOS_VISIBLES)   # v4.3.0: liga + copa

        tab = estado.get('hub_tab') if estado.get('hub_tab') in PESTANAS else 'inicio'
        # v0.4.11.0: pestaña abierta desde un mensaje; si ya está en otra, no vuelve al correo
        if estado.get('volver_notif') == 'league_screen' and tab != estado.get('volver_notif_tab'):
            estado.pop('volver_notif', None)
        bar_foco = int(estado.get('hub_bar_foco', 0)) % len(BARRA_MENU)
        # Al volver de otra pantalla (o de OPCIONES/GUARDAR) el foco vuelve a la pestaña activa.
        if bar_foco >= len(PESTANAS) or PESTANAS[bar_foco] != tab:
            bar_foco = PESTANAS.index(tab)
        foco = int(estado.get('hub_foco', 0))
        # v3.6.0: al volver de la copa / un partido, el foco queda en JUGAR (y nunca fuera de rango)
        anterior = estado.pop('pantalla_anterior', None)
        if anterior is not None:       # v0.4.14.0: se vuelve de otra pantalla: la confirmación de cierre ya no vale
            estado.pop('confirmar_cierre_mercado', None)
        if tab == 'inicio' and (anterior in VUELVEN_A_JUGAR or foco not in (0, 1)):
            foco, bar_foco = 0, 0
            if anterior in VUELVEN_A_JUGAR:
                navegacion.olvidar(estado, 'league_screen')

        try:  # v0.4.11.0: la primera vez que se ve el calendario de la temporada, revisa los choques
            from alpha_football import calendario as _cal
            _c = _cal.asegurar(estado)
            if not _c.get('revisado'):
                _c['revisado'] = True
                _cal.revisar_choques(estado)
        except Exception as e_cal:
            logger.error(f"Error preparando el calendario: {e_cal}")

        try:  # v0.4.12.0: el reloj del juego (hoy) nace aquí, al abrir el hub de la temporada
            from alpha_football import dias as _dias_r
            _dias_r.hoy(estado)
        except Exception as e_dia:
            logger.error(f"Error creando el reloj del juego: {e_dia}")

        try:  # v0.4.14.0: un save cargado un día de cierre con el mercado abierto arranca con 20 horas
            from alpha_football import dia_final as _DF_r
            _DF_r.abrir(estado)
        except Exception as e_df:
            logger.error(f"Error abriendo el último día: {e_df}")

        # --- Eventos ---
        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        key_events = []
        try:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "menu"
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        click_pos = event.pos
                    elif event.button in (4, 5) and tab == 'inicio' and _tabla_tab(estado) == 'partidos' and R_TABLA.collidepoint(mouse_pos):
                        paso = -1 if event.button == 4 else 1
                        estado['hist_scroll_offset'] = max(0, min(max_offset, estado.get('hist_scroll_offset', 0) + paso))
                elif event.type == pygame.KEYDOWN:
                    key_events.append(event)
        except Exception as e_events:
            logger.error(f"Error al procesar eventos en league_screen: {e_events}")

        def _guardar_foco():
            estado['hub_tab'], estado['hub_bar_foco'], estado['hub_foco'] = tab, bar_foco, foco

        # v3.6.0: con el diálogo de salida abierto, teclas y clics solo van al diálogo
        if estado.get('dialogo_salir'):
            try:
                destino_dlg = _manejar_dialogo_salir(estado, key_events, click_pos)
            except Exception as e_dlg:
                logger.error(f"Error en el diálogo de salida: {e_dlg}", exc_info=True)
                estado['dialogo_salir'], destino_dlg = False, None
            if destino_dlg:
                _guardar_foco()
                return destino_dlg
            key_events, click_pos = [], None
            dialogo_visible = bool(estado.get('dialogo_salir'))
        else:
            dialogo_visible = False

        # v0.4.14.1: CONTINUAR avanza a la vista, un día por cuadro; una tecla o un clic lo detiene ahí
        animando = bool(estado.get('hub_avance'))
        if animando and (key_events or click_pos or tab != 'inicio'):
            _terminar_avance(estado)
            animando, key_events, click_pos = False, [], None
        elif animando:
            animando = _paso_avance(estado)

        if not animando and not estado.get('hub_avance'):
            _revisar_resumen(estado, anterior)
        if estado.get('resumen_ventana') and (key_events or click_pos):     # cualquier tecla la cierra
            estado.pop('resumen_ventana', None)
            key_events, click_pos = [], None

        try:  # v4.4.0: cartel de apertura/cierre del mercado (consume teclas y clics mientras está abierto)
            from alpha_football.ui import aviso_mercado as _am
            destino_am, key_events, click_pos = _am.manejar(estado, key_events, click_pos,
                                                            dialogo_visible or animando)   # espera a la animación
            if destino_am:
                _guardar_foco()
                return _abrir(estado, destino_am)
        except Exception as e_am:
            logger.error(f"Error en el aviso de mercado: {e_am}")

        # --- Teclado ---
        for ev in key_events:
            if navegacion.activa(estado) and ev.key in navegacion.FLECHAS:
                continue                    # en el borde: el foco por dirección no tiene a dónde ir
            if ev.key == pygame.K_TAB:      # pestaña siguiente (Mayús+Tab, la anterior)
                paso = -1 if ev.mod & pygame.KMOD_SHIFT else 1
                bar_foco = (PESTANAS.index(tab) + paso) % len(PESTANAS)
                tab, foco = PESTANAS[bar_foco], 0
                navegacion.enfocar(_rects_barra()[bar_foco])
                continue
            if ev.key == pygame.K_j:
                _guardar_foco()
                return _accion_jugar(estado, partido_usuario, esta_finalizada, fase_copa)
            if pygame.K_1 <= ev.key < pygame.K_1 + len(PESTANAS):      # 1 a 5: directo a la sección
                bar_foco = ev.key - pygame.K_1
                tab, foco = PESTANAS[bar_foco], 0
                navegacion.enfocar(_rects_barra()[bar_foco])
                continue
            if ev.key in (pygame.K_e, pygame.K_p):           # equipo y plantilla, desde cualquier sección
                _guardar_foco()
                return _abrir(estado, 'team_screen' if ev.key == pygame.K_e else 'plantilla_screen')
            if ev.key == pygame.K_s and not ev.mod & pygame.KMOD_CTRL:
                if _guardar_rapido(estado):
                    continue
                _guardar_foco()
                return _abrir(estado, 'save_slots_screen')   # nunca se ha guardado: primero se elige dónde
            if ev.key == pygame.K_n and tab == 'inicio':     # v0.4.23.0: noticias ↔ tabla
                alternar_noticias(estado)
                continue
            if ev.key == pygame.K_d and tab == 'inicio':     # v0.4.12.0: +1 DÍA
                _avanzar_un_dia(estado)
                continue
            if ev.key == pygame.K_c and tab == 'inicio':     # v0.4.14.0: CERRAR MERCADO
                _pedir_cierre(estado)
                navegacion.enfocar(R_CERRAR)                  # Enter confirma ahí
                continue
            if ev.key == pygame.K_r:
                tab, bar_foco, foco = 'inicio', 0, 1
                navegacion.enfocar(_rects_jornada()[0])
            elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                paso = -1 if ev.key == pygame.K_LEFT else 1
                if tab == 'inicio' and foco == 1 and bar_foco == 0:
                    _mover_jornada(estado, liga, paso)
                else:
                    bar_foco = (bar_foco + paso) % len(BARRA_MENU)
                    if bar_foco < len(PESTANAS):
                        tab, foco = PESTANAS[bar_foco], 0
            elif ev.key in (pygame.K_UP, pygame.K_DOWN):
                if tab == 'inicio':
                    foco = 0 if ev.key == pygame.K_UP else 1
                else:
                    n = max(1, len(TARJETAS.get(tab, [])))
                    foco = (foco + (-1 if ev.key == pygame.K_UP else 1)) % n
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                _guardar_foco()
                if bar_foco >= len(PESTANAS):
                    return _abrir(estado, DESTINO_DIRECTO[BARRA_MENU[bar_foco][0]])
                if tab == 'inicio':
                    if foco == 0:
                        return _accion_jugar(estado, partido_usuario, esta_finalizada, fase_copa)
                else:
                    tarjetas = TARJETAS.get(tab, [])
                    if tarjetas:
                        return _abrir(estado, tarjetas[foco % len(tarjetas)][2])
            elif ev.key == pygame.K_ESCAPE:
                if tab != 'inicio' and estado.get('volver_notif') == 'league_screen':   # v0.4.11.0
                    estado.pop('volver_notif', None)
                    tab, bar_foco, foco = 'inicio', 0, 0
                    _guardar_foco()
                    return 'correo_screen'
                if tab != 'inicio':
                    tab, bar_foco, foco = 'inicio', 0, 0
                else:
                    estado['dialogo_salir'] = True       # v3.6.0: ¿salir? en vez de salir directo
                    dialogo_visible = True
                    break

        # v4.2.0: clic en el sobre de correo
        if click_pos and R_SOBRE.collidepoint(click_pos):
            _guardar_foco()
            return 'notificaciones_screen'

        # --- Clic en la barra ---
        rects = _rects_barra()
        if click_pos:
            for i, rect in enumerate(rects):
                if rect.collidepoint(click_pos):
                    if i < len(PESTANAS):
                        tab, bar_foco, foco = PESTANAS[i], i, 0
                        click_pos = None
                    else:
                        bar_foco = i
                        _guardar_foco()
                        return _abrir(estado, DESTINO_DIRECTO[BARRA_MENU[i][0]])
                    break
        _guardar_foco()
        if tab != 'inicio':            # v0.4.14.0: en otra pestaña la confirmación de cierre se cancela
            estado.pop('confirmar_cierre_mercado', None)

        # --- Fondo ---
        try:
            hub_secciones.fondo(screen, tab)
        except Exception as e_fondo:
            logger.error(f"Error al dibujar el fondo de {tab}: {e_fondo}")
            screen.fill(M.PAPEL)

        # --- Barra de secciones y cabecera ---
        try:
            cuentas = {'negociaciones': _pendientes(estado, 'ofertas_screen') + _pendientes(estado, 'mira_screen'), 'oficina': _pendientes(estado, 'ofertas_dt_screen')}
            M.barra_nav(screen, tab, mouse_pos, _pendientes(estado, 'notificaciones_screen'), cuentas)
            _color_barra(screen, tab, cuentas)
            if bar_foco >= len(PESTANAS) and not navegacion.activa(estado):
                pygame.draw.rect(screen, M.ROJO, rects[bar_foco].inflate(-8, -8), 3)
            M.texto(screen, texto_cabecera(estado), (22, Y_CABECERA + 1), 17, 'texto', hub_secciones.COLORES[tab][1])
        except Exception as e_barra:
            logger.error(f"Error al dibujar la barra: {e_barra}")

        if tab == 'inicio':
            destino = _render_inicio(screen, estado, liga, mi_equipo, info, mouse_pos, click_pos)
        else:
            destino = _render_tarjetas(screen, estado, tab, mouse_pos, click_pos)

        # --- Aviso temporal ---
        try:
            toast = estado.get('hub_toast')
            if toast and pygame.time.get_ticks() < toast[1]:
                texto, _hasta, color = (list(toast) + ['verde'])[:3]
                M.aviso(screen, texto, (SCREEN_W // 2, SCREEN_H - 50), malo=color == 'rojo')
            elif toast:
                estado.pop('hub_toast', None)
        except Exception as e_toast:
            logger.error(f"Error al dibujar el aviso: {e_toast}")

        try:  # v4.4.0: franja del mercado abierto y cartel de apertura/cierre
            from alpha_football.ui import aviso_mercado as _am2
            _am2.dibujar(screen, estado, mouse_pos)
        except Exception as e_am2:
            logger.error(f"Error al dibujar el aviso de mercado: {e_am2}")

        if estado.get('resumen_ventana') and not dialogo_visible:
            try:
                VC.dibujar_resumen(screen, estado['resumen_ventana'], mouse_pos)
            except Exception as e_res:
                logger.error(f"Error al dibujar el resumen: {e_res}", exc_info=True)
                estado.pop('resumen_ventana', None)

        if dialogo_visible or estado.get('dialogo_salir'):
            try:
                _dibujar_dialogo_salir(screen, mouse_pos)
            except Exception as e_dlg:
                logger.error(f"Error al dibujar el diálogo de salida: {e_dlg}")
            return None
        return destino
    except Exception as error_general:
        logger.error(f"Error crítico en render de league_screen: {error_general}", exc_info=True)
        try:
            screen.fill(M.PAPEL)
            emerg_rect = pygame.Rect(490, 330, 300, 60)
            pygame.draw.rect(screen, M.ROJO, emerg_rect)
            font = pygame.font.Font(None, 24)
            txt = font.render(f"ERROR: {str(error_general)[:25]}. VOLVER", True, (255, 255, 255))
            screen.blit(txt, txt.get_rect(center=emerg_rect.center))
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return "menu"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if emerg_rect.collidepoint(event.pos):
                        return "menu"
        except Exception as error_emergencia:
            logger.critical(f"Fallo crítico en pantalla de emergencia de liga: {error_emergencia}")
            return "menu"
        return "menu"
