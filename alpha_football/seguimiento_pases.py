# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Seguimiento de pases: qué pasó DESPUÉS de cada traspaso (tuyo o grande de tu liga).

Lee `datos_carrera['historial_pases']`, los planteles vivos y el calendario para detectar hechos reales:
debut, primer gol, doblete, sequía de delantero, revalorización/devaluación, suplencias seguidas,
lesión al llegar, duelo o gol ante su ex club, cómo le va al vendido, si el reemplazo rinde o falla,
y balance del mercado a mitad y cierre de temporada.

Cada hecho sale una sola vez (memoria JSON en `datos_carrera['seguimiento_pases']`).
"""
from __future__ import annotations

import logging
from typing import Any, Optional

from alpha_football import noticias as N, titulares as T
from alpha_football.posiciones import PUESTOS, puesto_de

logger = logging.getLogger(__name__)

MAX_NOTICIAS_JORNADA = 2        # tope de noticias de seguimiento por jornada (lo tuyo primero)
MAX_VISTOS = 400                # tope de claves recordadas en memoria JSON
MAX_RECIENTES = 45              # hechos recientes guardados para la rueda de prensa
JORNADAS_VIGENCIA_PRENSA = 8    # cuántas jornadas sigue fresco un hecho para la prensa
OVR_GRANDE = 78                 # media mínima para seguir un pase ajeno de tu liga
MONTO_GRANDE = 10_000_000       # o monto mínimo para seguir un pase ajeno de tu liga
PARTIDOS_SEQUIA = 5             # partidos sin marcar de un delantero fichado
PARTIDOS_SUPLENTE = 4           # partidos seguidos sin jugar estando disponible
MIN_DIAS_LESION = 7             # lesión al llegar que merece mención
MAX_PJ_LESION_LLEGAR = 3        # máximo de partidos jugados para considerarse recién llegado
FACTOR_REVALORIZADO = 1.25      # vale al menos 25 % más de lo que costó
FACTOR_DEVALUADO = 0.72         # vale al menos 28 % menos de lo que costó
MIN_PJ_VALOR = 2                # mínimo de partidos con el club nuevo para hablar del valor
MAX_PJ_PRIMER_GOL = 3           # partidos (con copas) entre dos revisiones: con más no se sabe si fue el primero
VERSION_COLA = 2                # las noticias en cola de antes de la 0.6.0.9 salían de cuentas equivocadas
JORNADAS_EN_COLA = 3            # una noticia que no salió en estas jornadas ya es vieja: no sale
VENTANA_MITAD = 3               # margen de jornadas para publicar el balance de mitad de temporada

# Prioridad para ordenar los hechos de la jornada (mayor = sale primero dentro de tuyo / ajeno)
PRIORIDAD = {
    'pase_gol_ex': 95,
    'pase_balance_cierre': 92,
    'pase_balance_mitad': 90,
    'pase_doblete': 88,
    'pase_contra_ex': 84,
    'pase_reemplazo_rinde': 82,
    'pase_reemplazo_falla': 82,
    'pase_vendido_brilla': 80,
    'pase_vendido_fracasa': 78,
    'pase_sequia': 76,
    'pase_lesion': 74,
    'pase_suplente': 72,
    'pase_revalorizado': 70,
    'pase_devaluado': 70,
    'pase_primer_gol': 68,
    'pase_debut': 60,
}

# Tipo y categoría de noticia para cada clave de hecho
TIPO_NOTICIA = {
    'pase_primer_gol': ('goleador', 'goleador'),
    'pase_doblete': ('goleador', 'goleador'),
    'pase_lesion': ('lesion', 'lesion'),
    'pase_suplente': ('vestuario', 'vestuario'),
    'pase_contra_ex': ('previa', 'previa'),
    'pase_revalorizado': ('economia', 'economia'),
    'pase_devaluado': ('economia', 'economia'),
    'pase_balance_mitad': ('fichaje', 'fichaje'),
    'pase_balance_cierre': ('fichaje', 'fichaje'),
}


def _corto_persona(nombre: str) -> str:
    """Devuelve el apellido para textos cortos y titulares ajustados."""
    partes = str(nombre or '').strip().split(' ', 1)
    return partes[-1] if partes else ''


def _corto_club(eq, nombre_respaldo: str = '') -> str:
    """Nombre abreviado del club con respaldo seguro si no hay objeto Equipo."""
    if eq is not None:
        corto = getattr(eq, 'corto', '') or getattr(eq, 'nombre_corto', '') or getattr(eq, 'nombre', '')
        if corto:
            return str(corto)
    return str(nombre_respaldo or '')[:14]


def _dinero(monto: int) -> str:
    """Formatea un monto con el estilo del juego ($12M, $450k), o 'libre' si es 0."""
    try:
        valor = int(monto or 0)
        if valor <= 0:
            return "libre"
        from alpha_football.negociacion import _dinero as fmt_dinero
        return fmt_dinero(valor)
    except Exception as error:
        logger.warning(f"seguimiento_pases: no se pudo formatear monto {monto}: {error}")
        return f"${int(monto or 0):,}"


def _memoria(estado: dict) -> dict:
    """Inicializa y valida la estructura JSON en datos_carrera['seguimiento_pases']."""
    dc = estado.setdefault('datos_carrera', {})
    mem = dc.get('seguimiento_pases')
    if not isinstance(mem, dict):
        mem = dc['seguimiento_pases'] = {}
    if not isinstance(mem.get('pases'), dict):
        mem['pases'] = {}
    if not isinstance(mem.get('vistos'), list):
        mem['vistos'] = []
    if not isinstance(mem.get('recientes'), list):
        mem['recientes'] = []
    if not isinstance(mem.get('pendientes'), list):
        mem['pendientes'] = []
    return mem


def _jornada_actual(estado: dict) -> int:
    """Partidos de liga ya jugados en la liga del usuario (respaldo seguro si falta calendario)."""
    liga = estado.get('liga')
    if liga is None:
        return 0
    try:
        jugados = [int(p.jornada) for p in getattr(liga, 'calendario', None) or [] if getattr(p, 'jugado', False)]
        if jugados:
            return max(jugados)
        return max(0, int(getattr(liga, 'jornada_actual', 1) or 1) - 1)
    except Exception as error:
        logger.warning(f"seguimiento_pases: no se pudo leer jornada actual: {error}")
        return 0


def _jornada_abs(estado: dict) -> int:
    """Jornada acumulada a lo largo de toda la carrera para calcular vigencias."""
    liga = estado.get('liga')
    num_j = int(getattr(liga, 'num_jornadas', 0) or 0) or 22
    temp = int(estado.get('temporada', 1) or 1)
    return (temp - 1) * num_j + _jornada_actual(estado)


def _valor_actual(jugador) -> int:
    """Valor de mercado actual del jugador; calcula un respaldo si viene en 0."""
    try:
        val = int(getattr(jugador, 'valor', 0) or 0)
        if val > 0:
            return val
        from alpha_football.market import calcular_valor
        return int(calcular_valor(jugador) or 0)
    except Exception as error:
        logger.warning(f"seguimiento_pases: sin valor para {getattr(jugador, 'apellido', '?')}: {error}")
        return 0


def _promedio_nota(jugador) -> float:
    """Nota media del jugador usando promedio_nota o el promedio de notas_recientes."""
    try:
        nota = float(getattr(jugador, 'promedio_nota', 0) or 0)
        if nota > 0:
            return nota
        recientes = [float(x) for x in (getattr(jugador, 'notas_recientes', None) or []) if x]
        return sum(recientes) / len(recientes) if recientes else 0.0
    except Exception as error:
        logger.warning(f"seguimiento_pases: sin nota para {getattr(jugador, 'apellido', '?')}: {error}")
        return 0.0


def _mapa_clubes(estado: dict) -> tuple[dict, dict]:
    """Devuelve ({nombre: Equipo} de tu liga, {nombre: Equipo} de todas las ligas)."""
    liga = estado.get('liga')
    de_liga = {e.nombre: e for e in getattr(liga, 'equipos', None) or [] if getattr(e, 'nombre', None)}
    todos = dict(de_liga)
    try:
        from alpha_football.mercado_ia import ligas_de_la_partida
        for lg, _t, _d in ligas_de_la_partida(estado):
            for e in getattr(lg, 'equipos', None) or []:
                if getattr(e, 'nombre', None) and e.nombre not in todos:
                    todos[e.nombre] = e
    except Exception as error:
        logger.warning(f"seguimiento_pases: no se pudieron leer todas las ligas, usando solo la liga local: {error}")
    return de_liga, todos


def _buscar_jugador(equipo, nombre: str):
    """Busca un jugador por nombre completo dentro de un club."""
    if equipo is None or not nombre:
        return None
    objetivo = str(nombre).strip()
    for j in getattr(equipo, 'jugadores', None) or []:
        completo = getattr(j, 'nombre_completo', None) or f"{getattr(j, 'nombre', '')} {getattr(j, 'apellido', '')}".strip()
        if completo == objetivo:
            return j
    return None


def _goles_en_postpartido(estado: dict, club, jugador) -> tuple[Optional[int], str]:
    """Lee los goles reales de `jugador` en estado['postpartido'] si corresponde a `club`."""
    try:
        pp = estado.get('postpartido')
        if not isinstance(pp, dict):
            return None, ''
        equipos = pp.get('equipos') or ()
        if len(equipos) != 2:
            return None, ''
        nombres = [getattr(e, 'nombre', '') for e in equipos]
        if club.nombre not in nombres:
            return None, ''
        rival = nombres[1] if nombres[0] == club.nombre else nombres[0]
        nombre_j = getattr(jugador, 'nombre_completo', '')
        for fila in list(pp.get('filas_l') or []) + list(pp.get('filas_v') or []):
            if isinstance(fila, dict) and fila.get('nombre') == nombre_j:
                return int(fila.get('g', 0) or 0), rival
        return 0, rival
    except Exception as error:
        logger.warning(f"seguimiento_pases: no se pudo leer postpartido: {error}")
    return None, ''


def _ultimo_partido(liga, club, clubes_por_id: dict) -> tuple[Optional[Any], Optional[Any], str]:
    """Último partido jugado de `club` en `liga`: (partido, rival, marcador desde la vista de club)."""
    if liga is None or club is None:
        return None, None, ''
    jugados = [p for p in getattr(liga, 'calendario', None) or []
               if getattr(p, 'jugado', False) and club.id in (p.local_id, p.visitante_id)]
    if not jugados:
        return None, None, ''
    partido = max(jugados, key=lambda p: int(getattr(p, 'jornada', 0) or 0))
    rival_id = partido.visitante_id if partido.local_id == club.id else partido.local_id
    rival = clubes_por_id.get(rival_id)
    if partido.goles_local is not None and partido.goles_visitante is not None:
        marcador = (f"{partido.goles_local}-{partido.goles_visitante}" if partido.local_id == club.id
                    else f"{partido.goles_visitante}-{partido.goles_local}")
    else:
        marcador = ''
    return partido, rival, marcador


def _proximo_partido(liga, club, clubes_por_id: dict) -> tuple[Optional[Any], Optional[Any]]:
    """Próximo partido pendiente de `club` en `liga`: (partido, rival)."""
    if liga is None or club is None:
        return None, None
    pendientes = [p for p in getattr(liga, 'calendario', None) or []
                  if not getattr(p, 'jugado', False) and club.id in (p.local_id, p.visitante_id)]
    if not pendientes:
        return None, None
    partido = min(pendientes, key=lambda p: int(getattr(p, 'jornada', 0) or 0))
    rival_id = partido.visitante_id if partido.local_id == club.id else partido.local_id
    return partido, clubes_por_id.get(rival_id)


def _clave_pase(h: dict, temp_defecto: int) -> str:
    """Identificador estable para un pase en el diccionario de snapshots."""
    return (f"{int(h.get('temporada') or temp_defecto)}|{h.get('jugador', '')}|"
            f"{h.get('de', '')}|{h.get('a', '')}|{h.get('fecha', '') or h.get('jornada', 0)}")


def _pases_vigentes(estado: dict, mi_nombre: str, de_liga: dict, temp: int, guardar: bool = False) -> list[dict]:
    """Filtra pases de la temporada actual (tuyos o grandes de tu liga), dejando el más reciente por jugador."""
    hist = (estado.get('datos_carrera') or {}).get('historial_pases') or []
    ultimo_por_jugador = {}
    for idx, crudo in enumerate(hist):
        if not isinstance(crudo, dict) or crudo.get('cantera'):
            continue
        nombre = str(crudo.get('jugador') or '').strip()
        destino = str(crudo.get('a') or '').strip()
        origen = str(crudo.get('de') or '').strip()
        if not nombre or not destino or destino.startswith('Libre'):
            continue
        temp_h = int(crudo.get('temporada') or temp)
        if guardar and not crudo.get('temporada'):
            crudo['temporada'] = temp_h
        if not temp - 1 <= temp_h <= temp:
            continue
        propio = bool(crudo.get('propio')) and mi_nombre in (origen, destino)
        media = int(crudo.get('media', 0) or 0)
        monto = int(crudo.get('monto', 0) or 0)
        grande_liga = (destino in de_liga) and (media >= OVR_GRANDE or monto >= MONTO_GRANDE)
        if not propio and not grande_liga:
            continue
        normalizado = {
            'temporada': temp_h,
            'jornada': int(crudo.get('jornada', 0) or 0),
            'fecha': str(crudo.get('fecha') or ''),
            'jugador': nombre,
            'posicion': str(crudo.get('posicion') or ''),
            'puesto': str(crudo.get('puesto') or ''),
            'media': media,
            'de': origen,
            'a': destino,
            'monto': monto,
            'propio': propio,
            '_idx': idx,
        }
        ultimo_por_jugador[nombre] = normalizado
    return sorted(ultimo_por_jugador.values(), key=lambda x: x['_idx'])


# Lo único que se cuenta de un fichaje de la temporada pasada, o de uno que se empezó a seguir tarde
SIEMPRE = {'pase_gol_ex', 'pase_balance_mitad', 'pase_balance_cierre'}
SIN_CUENTAS = SIEMPRE | {'pase_contra_ex', 'pase_sequia', 'pase_suplente'}      # no dicen qué hizo «desde su llegada»


def _permitidos(pases: list, mem_pases: dict, de_liga: dict, temp: int) -> dict:
    """{(jugador, destino): tipos que se pueden contar, o None si son todos}. Solo es novedad lo fichado esta temporada,
    y solo se sabe qué hizo desde que llegó si se siguió desde el primer día (en una partida vieja no)."""
    salida = {}
    for h in pases:
        snap = mem_pases.get(_clave_pase(h, temp)) or {}
        tarde = h['a'] in de_liga and h['jornada'] > 0 and int(snap.get('club_pj0', 0) or 0) > h['jornada']
        salida[(h['jugador'], h['a'])] = SIEMPRE if h['temporada'] != temp else SIN_CUENTAS if tarde else None
    return salida


def _se_puede(permitidos: dict, tipo: str, jugador: str, destino: str) -> bool:
    if tipo in SIEMPRE:
        return True
    tipos = permitidos.get((jugador, destino), SIEMPRE)
    return tipos is None or tipo in tipos


def registrar_base(estado: dict, h: dict, jugador) -> None:
    """Guarda las estadísticas anteriores al estreno, aunque llegue de otro club de la liga."""
    if h.get('cantera') or h['a'].startswith('Libre'):
        return
    de_liga = {e.nombre: e for e in getattr(estado.get('liga'), 'equipos', []) or []}
    if not h['propio'] and (h['a'] not in de_liga or
                            (h['media'] < OVR_GRANDE and h['monto'] < MONTO_GRANDE)):
        return
    eq = de_liga.get(h['a'])
    if eq is None and h['propio']:
        _, clubes = _mapa_clubes(estado)
        eq = clubes.get(h['a'])
    if eq is None:
        return
    pj = int(getattr(jugador, 'partidos_jugados', 0) or 0)
    g = int(getattr(jugador, 'goles', 0) or 0)
    a = int(getattr(jugador, 'asistencias', 0) or 0)
    club_pj = int(getattr(eq, 'pj', 0) or 0)
    _memoria(estado)['pases'].setdefault(_clave_pase(h, h['temporada']), {
        'pj0': pj, 'g0': g, 'a0': a, 'club_pj0': club_pj,
        'pj_prev': pj, 'g_prev': g, 'club_pj_prev': club_pj,
        'temporada': h['temporada'],
    })


def _snapshot_pase(mem_pases: dict, clave: str, h: dict, eq, j, guardar: bool) -> dict:
    """Lee o inicializa el snapshot del jugador en su nuevo club y calcula deltas de esta revisión."""
    pj_j = int(getattr(j, 'partidos_jugados', 0) or 0)
    g_j = int(getattr(j, 'goles', 0) or 0)
    a_j = int(getattr(j, 'asistencias', 0) or 0)
    club_pj = int(getattr(eq, 'pj', 0) or 0)
    prev = mem_pases.get(clave)
    es_nuevo = not isinstance(prev, dict)

    if es_nuevo:
        h_jorn = int(h.get('jornada', 0) or 0)
        if h_jorn <= 1:
            pj0, g0, a0, club_pj0 = 0, 0, 0, 0
        elif club_pj < h_jorn:
            pj0, g0, a0, club_pj0 = pj_j, g_j, a_j, club_pj
        else:
            posibles = max(1, club_pj - h_jorn + 1)
            if pj_j <= posibles:
                pj0, g0, a0, club_pj0 = 0, 0, 0, max(0, h_jorn - 1)
            else:
                pj0, g0, a0, club_pj0 = pj_j, g_j, a_j, club_pj
        pj_prev, g_prev, club_pj_prev = pj0, g0, club_pj0
        racha_sup = 0
        racha_sin_gol = max(0, pj_j - pj0) if (g_j - g0) == 0 else 0
    else:
        pj0 = int(prev.get('pj0', 0) or 0)
        g0 = int(prev.get('g0', 0) or 0)
        a0 = int(prev.get('a0', 0) or 0)
        club_pj0 = int(prev.get('club_pj0', 0) or 0)
        pj_prev = int(prev.get('pj_prev', pj0) or 0)
        g_prev = int(prev.get('g_prev', g0) or 0)
        club_pj_prev = int(prev.get('club_pj_prev', club_pj0) or 0)
        racha_sup = int(prev.get('racha_sup', 0) or 0)
        racha_sin_gol = int(prev.get('racha_sin_gol', 0) or 0)
        # Cambio de temporada: las estadísticas del jugador vuelven a cero
        if pj_j < pj_prev or club_pj < club_pj_prev:
            pj0 = g0 = a0 = club_pj0 = 0
            pj_prev = g_prev = club_pj_prev = 0
            racha_sup = racha_sin_gol = 0

    delta_pj = max(0, pj_j - pj_prev)
    delta_g = max(0, g_j - g_prev)
    delta_club_pj = max(0, club_pj - club_pj_prev)

    if not getattr(j, 'disponible', True):
        racha_sup = 0
    elif delta_pj > 0:
        racha_sup = 0
    elif delta_club_pj > 0:
        racha_sup += delta_club_pj

    if delta_g > 0:
        racha_sin_gol = 0
    elif delta_pj > 0 and not es_nuevo:
        racha_sin_gol += delta_pj

    if guardar:
        mem_pases[clave] = {
            'pj0': pj0, 'g0': g0, 'a0': a0, 'club_pj0': club_pj0,
            'pj_prev': pj_j, 'g_prev': g_j, 'club_pj_prev': club_pj,
            'racha_sup': racha_sup, 'racha_sin_gol': racha_sin_gol,
            'temporada': int(h.get('temporada', 1) or 1),
            'hitos': list(prev.get('hitos', [])) if isinstance(prev, dict) else [],
        }

    return {
        'es_nuevo': es_nuevo,
        'club_pj0': club_pj0,
        'pj_club': max(0, pj_j - pj0),
        'g_club': max(0, g_j - g0),
        'a_club': max(0, a_j - a0),
        'club_pj_trans': max(0, club_pj - club_pj0),
        'delta_pj': delta_pj,
        'delta_g': delta_g,
        'delta_club_pj': delta_club_pj,
        'g_prev_club': max(0, g_prev - g0),
        'racha_sup': racha_sup,
        'racha_sin_gol': racha_sin_gol,
    }


def _armar_hecho(clave: str, tipo: str, propio: bool, media: int, monto: int,
                 titular_datos: dict, cuerpo: str, prensa_datos: dict,
                 equipos: list, jugadores: list, n_id: Any = None, otro_id: Any = None,
                 dato: Optional[int] = None, importancia: int = 3) -> dict:
    """Empaqueta un hecho con todo lo necesario para noticias y rueda de prensa."""
    return {
        'clave': clave,
        'tipo': tipo,
        'clave_titular': tipo,
        'propio': bool(propio),
        'prioridad': PRIORIDAD.get(tipo, 50),
        'media': int(media or 0),
        'monto': int(monto or 0),
        'titular_datos': titular_datos,
        'cuerpo': cuerpo,
        'prensa_datos': prensa_datos,
        'equipos': [e for e in equipos if e is not None],
        'jugadores': [j for j in jugadores if j is not None],
        'n_id': n_id,
        'otro_id': otro_id,
        'dato': dato,
        'importancia': importancia,
    }


def _buscar_vendido_reemplazado(salidas_mias: list[dict], puesto_nuevo: str, pos_nueva: str, nombre_nuevo: str) -> Optional[dict]:
    """Encuentra el jugador que vendiste en el mismo puesto (o línea) al que reemplaza el fichaje."""
    for s in reversed(salidas_mias):
        if s['jugador'] == nombre_nuevo:
            continue
        puesto_s = s.get('puesto') or ''
        if puesto_nuevo in PUESTOS and puesto_s in PUESTOS and puesto_s == puesto_nuevo:
            return s
    for s in reversed(salidas_mias):
        if s['jugador'] != nombre_nuevo and pos_nueva and s.get('posicion') == pos_nueva:
            return s
    return None


def _evaluar_balance(estado: dict, mi, pases: list[dict], mem_pases: dict, tipo: str,
                     temp: int, jornada: int) -> Optional[dict]:
    """Calcula el balance real del mercado de tu club a mitad de temporada o al cierre."""
    llegadas = [h for h in pases if h['propio'] and h['a'] == mi.nombre and h['temporada'] == temp]
    if not llegadas:
        return None
    salidas = [h for h in pases if h['propio'] and h['de'] == mi.nombre and h['temporada'] == temp]
    gastado = sum(int(h['monto'] or 0) for h in llegadas)
    ingresado = sum(int(h['monto'] or 0) for h in salidas)

    evaluados = []
    for h in llegadas:
        j = _buscar_jugador(mi, h['jugador'])
        if j is None:
            continue
        snap = mem_pases.get(_clave_pase(h, temp)) or {}
        pj = max(0, int(getattr(j, 'partidos_jugados', 0) or 0) - int(snap.get('pj0', 0) or 0))
        goles = max(0, int(getattr(j, 'goles', 0) or 0) - int(snap.get('g0', 0) or 0))
        asist = max(0, int(getattr(j, 'asistencias', 0) or 0) - int(snap.get('a0', 0) or 0))
        nota = _promedio_nota(j)
        puntaje = (nota if nota > 0 else 6.4) + goles * 0.15 + asist * 0.10 - (0.6 if pj == 0 else 0.0)
        evaluados.append((puntaje, nota, pj, goles, asist, j, h))

    if not evaluados:
        return None
    evaluados.sort(key=lambda x: (x[0], x[2], x[3]), reverse=True)
    mejor_p, mejor_nota, mejor_pj, mejor_g, _ma, mejor_j, _mh = evaluados[0]
    peor_p, peor_nota, peor_pj, _pg, _pa, peor_j, _ph = evaluados[-1]
    nota_media = sum(x[1] for x in evaluados if x[1] > 0) / max(1, sum(1 for x in evaluados if x[1] > 0))
    veredicto = "aprobado con nota alta" if nota_media >= 7.0 else "parejo, con luces y sombras" if nota_media >= 6.4 else "cuesta arriba por ahora"

    gasto_txt = _dinero(gastado) if gastado > 0 else ""
    ing_txt = f" e ingresó {_dinero(ingresado)} en ventas" if ingresado > 0 else ""
    etapa = "A mitad de temporada" if tipo == 'pase_balance_mitad' else "Al cierre de la temporada"
    goles_mejor = f", {mejor_g} gol{'es' if mejor_g != 1 else ''}" if mejor_g > 0 and mejor_j.posicion not in ('POR', 'DEF') else ""
    mejor_txt = (f"El que mejor responde es {mejor_j.nombre_completo} "
                 f"({mejor_pj} PJ{goles_mejor}" + (f", nota {mejor_nota:.1f}" if mejor_nota > 0 else "") + ").")
    peor_txt = ""
    if len(evaluados) >= 2 and peor_j is not mejor_j and (peor_pj <= 1 or (0 < peor_nota <= 6.3)):
        peor_txt = f" A {peor_j.nombre_completo} todavía le cuesta arrancar ({peor_pj} PJ)."

    cuerpo = (f"{etapa}, {mi.nombre} suma {len(llegadas)} refuerzo{'s' if len(llegadas) != 1 else ''} "
              f"{('por ' + gasto_txt) if gastado else 'sin pagar traspasos'}{ing_txt}. Balance: {veredicto}. {mejor_txt}{peor_txt}")
    titular_datos = {
        'g': mi.nombre, 'a': mi.nombre, 'n': mejor_j.nombre_completo,
        **({'m': gasto_txt} if gastado else {}), 'v': len(llegadas),
        'cortos': {'g': _corto_club(mi), 'a': _corto_club(mi), 'n': _corto_persona(mejor_j.nombre_completo)},
    }
    prensa_datos = {
        'n': _corto_persona(mejor_j.nombre_completo),
        'otro': _corto_persona(peor_j.nombre_completo) if peor_j is not mejor_j else '',
        **({'monto': gasto_txt} if gastado else {}),
        'cuantos': str(len(llegadas)),
    }
    return _armar_hecho(
        clave=f"{temp}:{tipo}:{mi.nombre}",
        tipo=tipo,
        propio=True,
        media=mejor_j.overall,
        monto=gastado,
        titular_datos=titular_datos,
        cuerpo=cuerpo,
        prensa_datos=prensa_datos,
        equipos=[mi],
        jugadores=[mejor_j],
        n_id=getattr(mejor_j, 'id', None),
        dato=len(llegadas),
        importancia=4,
    )


def _serializar_para_prensa(h: dict, temp: int, jornada_abs: int) -> dict:
    """Convierte un hecho en un diccionario JSON puro para consulta posterior en prensa_mercado."""
    return {
        'clave': h['clave'],
        'tipo': h['tipo'],
        'propio': bool(h['propio']),
        'temporada': int(h.get('temporada_hecho', temp)),
        'jornada_abs': int(h.get('jornada_abs_hecho', jornada_abs)),
        'prioridad': int(h['prioridad']),
        'datos': {k: str(v) for k, v in (h.get('prensa_datos') or {}).items() if v not in (None, '')},
        'n_id': h.get('n_id'),
        'nombre_completo': h.get('titular_datos', {}).get('n', ''),
        'otro_id': h.get('otro_id'),
    }


def revisar(estado: dict, registrar_vistos: bool = True, incluir_cierre: bool = False,
            temporada: Optional[int] = None) -> list[dict]:
    """Analiza los pases y devuelve todos los hechos nuevos ordenados (lo tuyo primero).

    Si `registrar_vistos` es True (defecto), actualiza los snapshots y conserva los hechos pendientes.
    Solo las noticias publicadas se registran como vistas. False consulta sin consumir la memoria.
    """
    liga = estado.get('liga')
    mi = estado.get('mi_equipo')
    if liga is None or mi is None:
        return []
    try:
        mem = _memoria(estado)
        vistos = set(mem['vistos'])
        temp = int(temporada or estado.get('temporada', 1) or 1)
        guardar = registrar_vistos and not incluir_cierre
        if guardar:
            for clave, snap in list(mem['pases'].items()):
                if not isinstance(snap, dict) or int(snap.get('temporada', temp) or temp) < temp - 1:
                    del mem['pases'][clave]
        jornada = _jornada_actual(estado)
        j_abs = _jornada_abs(estado)
        num_j = int(getattr(liga, 'num_jornadas', 0) or 0) or 22

        de_liga, todos_clubes = _mapa_clubes(estado)
        clubes_por_id = {e.id: e for e in getattr(liga, 'equipos', None) or []}
        pases = _pases_vigentes(estado, mi.nombre, de_liga, temp, guardar)
        salidas_mias = [h for h in pases if h['propio'] and h['de'] == mi.nombre and h['temporada'] == temp]
        hechos: list[dict] = []
        permitidos = _permitidos(pases, mem['pases'], de_liga, temp)
        if not incluir_cierre:
            for pendiente in mem.get('pendientes', []):
                if (not isinstance(pendiente, dict) or pendiente.get('version') != VERSION_COLA or pendiente.get('clave') in vistos or
                        j_abs - int(pendiente.get('jornada_abs_hecho', j_abs) or 0) > JORNADAS_EN_COLA):
                    continue
                datos = pendiente.get('titular_datos') or {}
                if not _se_puede(permitidos, pendiente['tipo'], datos.get('n'), datos.get('a')):
                    continue
                if pendiente['tipo'] == 'pase_contra_ex':
                    datos = pendiente['prensa_datos']
                    _, rival = _proximo_partido(liga, todos_clubes.get(datos['a']), clubes_por_id)
                    if getattr(rival, 'nombre', None) != datos['de']:
                        continue
                h_pend = dict(pendiente)
                h_pend['equipos'] = [todos_clubes.get(e['nombre'], e) for e in pendiente['equipos']]
                h_pend['jugadores'] = [
                    next((j for eq in todos_clubes.values()
                          if (j := _buscar_jugador(eq, d['nombre_completo'])) is not None), d)
                    for d in pendiente['jugadores']]
                hechos.append(h_pend)
        claves = vistos | {h['clave'] for h in hechos}

        def sumar(hecho: Optional[dict]) -> None:
            if hecho is None or hecho['clave'] in claves:
                return
            datos = hecho['titular_datos']
            if not _se_puede(permitidos, hecho['tipo'], datos.get('n'), datos.get('a')):
                return
            if hecho['tipo'] in ('pase_debut', 'pase_primer_gol'):
                hecho['pase_clave'] = clave_p
            hechos.append(hecho)
            claves.add(hecho['clave'])

        for h in ([] if incluir_cierre else pases):
            try:
                nombre = h['jugador']
                destino = h['a']
                origen = h['de']
                monto = int(h['monto'] or 0)
                es_mi_compra = h['propio'] and destino == mi.nombre
                es_mi_venta = h['propio'] and origen == mi.nombre
                es_en_mi_liga = destino in de_liga
                eq_dest = todos_clubes.get(destino)
                j = _buscar_jugador(eq_dest, nombre)
                if eq_dest is None or j is None:
                    continue

                clave_p = _clave_pase(h, temp)
                snap = _snapshot_pase(mem['pases'], clave_p, h, eq_dest, j, guardar=guardar)
                permitidos.update(_permitidos([h], mem['pases'] if guardar else {clave_p: snap}, de_liga, temp))
                pj_club = snap['pj_club']
                g_club = snap['g_club']
                a_club = snap['a_club']
                club_pj_trans = snap['club_pj_trans']
                nota = _promedio_nota(j)
                goles_txt = f", {g_club} gol{'es' if g_club != 1 else ''}" if g_club > 0 and j.posicion not in ('POR', 'DEF') else ""
                asist_txt = f", {a_club} asistencia{'s' if a_club != 1 else ''}" if a_club > 0 else ""
                costo_txt = _dinero(monto)
                llegada_txt = f"fichado por {costo_txt}" if monto > 0 else "llegado libre"
                salida_txt = f"por {costo_txt}" if monto > 0 else "sin costo de traspaso"
                ex_real = '' if origen.startswith('Libre') else origen
                eq_ex = todos_clubes.get(ex_real) if ex_real else None
                n_corto = _corto_persona(nombre)
                c_dest = _corto_club(eq_dest, destino)
                c_ex = _corto_club(eq_ex, ex_real) if ex_real else ''
                puesto_j = h['puesto'] if h['puesto'] in PUESTOS else puesto_de(j)
                imp_base = 4 if h['propio'] else 3

                base_tit = {'n': nombre, 'a': destino, 'd': ex_real, 'e': destino, **({'m': costo_txt} if monto > 0 else {}),
                            'cortos': {'a': c_dest, 'e': c_dest, 'd': c_ex, 'n': n_corto}}
                base_prensa = {'n': n_corto, 'de': ex_real, 'a': destino, **({'monto': costo_txt} if monto > 0 else {}), 'puesto': puesto_j}
                n_id_propio = getattr(j, 'id', None) if es_mi_compra else None

                hitos = list((mem['pases'].get(clave_p) or {}).get('hitos', []))
                for tipo_hito in ('pase_debut', 'pase_primer_gol'):
                    if any(f"{t}:{tipo_hito}:{nombre}:{destino}" in vistos
                           for t in range(h['temporada'], temp + 1)):
                        if tipo_hito not in hitos:
                            hitos.append(tipo_hito)
                if guardar:
                    mem['pases'][clave_p]['hitos'] = hitos

                # --- Hechos de llegadas tuyas o pases grandes de tu liga ---
                if es_mi_compra or (es_en_mi_liga and not es_mi_venta):
                    g_pp, rival_pp = _goles_en_postpartido(estado, eq_dest, j)

                    # 1. Debut con el club nuevo
                    if 'pase_debut' not in hitos and 1 <= pj_club <= 2 and (snap['delta_pj'] >= 1 or snap['es_nuevo']):
                        extra_g = f" y además marcó {g_club} gol{'es' if g_club != 1 else ''}" if g_club > 0 else ""
                        extra_n = f" (nota {nota:.1f})" if nota > 0 else ""
                        precio_txt = f", fichado por {costo_txt}," if monto > 0 else ", llegado libre,"
                        cuerpo = (f"{nombre}{precio_txt} se estrenó con la camiseta de {destino}"
                                  f"{f' tras salir de {ex_real}' if ex_real else ''}{extra_g}{extra_n}.")
                        sumar(_armar_hecho(
                            f"{h['temporada']}:pase_debut:{clave_p}", 'pase_debut', es_mi_compra, j.overall, monto,
                            dict(base_tit), cuerpo, dict(base_prensa, cuantos=str(g_club)),
                            [eq_dest], [j], n_id=n_id_propio, importancia=imp_base))

                    # 2. Primer gol con el club nuevo
                    if 'pase_primer_gol' not in hitos and pj_club >= 1 and g_club >= 1 and snap['g_prev_club'] == 0 and \
                            (snap['delta_pj'] <= MAX_PJ_PRIMER_GOL and g_club - snap['delta_g'] == 0):
                        cuando = (f"en su partido número {pj_club}" if snap['delta_pj'] <= 1 else
                                  f"en sus primeros {pj_club} partidos" if pj_club <= 4 else f"después de {pj_club - snap['delta_pj']} partidos sin marcar")
                        cuerpo = (f"{nombre} celebró su primer grito con {destino} {cuando} "
                                  f"con el club" + (f" (llegó por {costo_txt})." if monto > 0 else " (llegó libre)."))
                        sumar(_armar_hecho(
                            f"{h['temporada']}:pase_primer_gol:{clave_p}", 'pase_primer_gol', es_mi_compra, j.overall, monto,
                            dict(base_tit, v=pj_club), cuerpo, dict(base_prensa, cuantos=str(pj_club)),
                            [eq_dest], [j], n_id=n_id_propio, dato=1, importancia=imp_base))

                    # 3. Doblete (o más) con el club nuevo
                    g_partido = (g_pp if g_pp is not None else
                                 snap['delta_g'] if snap['delta_pj'] == 1 else
                                 g_club if (snap['es_nuevo'] and pj_club == 1) else 0)
                    if g_partido >= 2:
                        tipo_g = "doblete" if g_partido == 2 else "triplete" if g_partido == 3 else f"festival de {g_partido} goles"
                        ante = f" ante {rival_pp}" if rival_pp else ""
                        cuerpo = (f"{nombre} firmó un {tipo_g} con {destino}{ante}. "
                                  f"Ya suma {g_club} gol{'es' if g_club != 1 else ''} en {pj_club} partido{'s' if pj_club != 1 else ''} "
                                  f"desde su llegada ({costo_txt}).")
                        sumar(_armar_hecho(
                            f"{temp}:pase_doblete:{nombre}:{destino}", 'pase_doblete', es_mi_compra, j.overall, monto,
                            dict(base_tit, v=g_partido), cuerpo, dict(base_prensa, cuantos=str(g_partido)),
                            [eq_dest], [j], n_id=n_id_propio, dato=g_partido, importancia=4))

                    # 4. 5 partidos sin marcar (delantero)
                    if getattr(j, 'posicion', '') == 'DEL' and snap['racha_sin_gol'] >= PARTIDOS_SEQUIA:
                        sin_g = snap['racha_sin_gol']
                        cuerpo = (f"{nombre} ({destino}, {llegada_txt}) acumula {sin_g} partidos seguidos "
                                  f"sin anotar. En la tribuna ya miran el reloj esperando su gol.")
                        sumar(_armar_hecho(
                            f"{temp}:pase_sequia:{nombre}:{destino}", 'pase_sequia', es_mi_compra, j.overall, monto,
                            dict(base_tit, v=sin_g), cuerpo, dict(base_prensa, cuantos=str(sin_g)),
                            [eq_dest], [j], n_id=n_id_propio, dato=sin_g, importancia=imp_base))

                    # 5. Ya vale más o menos de lo que costó
                    val = _valor_actual(j)
                    if monto > 0 and val > 0 and pj_club >= MIN_PJ_VALOR:
                        val_txt = _dinero(val)
                        if val >= int(monto * FACTOR_REVALORIZADO):
                            cuerpo = (f"{destino} pagó {costo_txt} por {nombre} y hoy el mercado lo tasa en {val_txt} "
                                      f"tras {pj_club} partidos{goles_txt}. Negocio redondo.")
                            sumar(_armar_hecho(
                                f"{temp}:pase_revalorizado:{nombre}:{destino}", 'pase_revalorizado', es_mi_compra, j.overall, monto,
                                dict(base_tit, m=val_txt, x=costo_txt), cuerpo, dict(base_prensa, monto=val_txt),
                                [eq_dest], [j], n_id=n_id_propio, importancia=imp_base))
                        elif val <= int(monto * FACTOR_DEVALUADO):
                            cuerpo = (f"{destino} desembolsó {costo_txt} por {nombre}, pero su valor ya cayó a {val_txt} "
                                      f"en {pj_club} partidos. Los números no cierran.")
                            sumar(_armar_hecho(
                                f"{temp}:pase_devaluado:{nombre}:{destino}", 'pase_devaluado', es_mi_compra, j.overall, monto,
                                dict(base_tit, m=val_txt, x=costo_txt), cuerpo, dict(base_prensa, monto=val_txt),
                                [eq_dest], [j], n_id=n_id_propio, importancia=imp_base))

                    # 6. Suplente 4 partidos seguidos (estando disponible)
                    sup_real = snap['racha_sup']
                    if es_mi_compra and getattr(j, 'disponible', True):
                        sup_real = max(sup_real, int(getattr(j, 'jornadas_sin_jugar', 0) or 0))
                    if getattr(j, 'disponible', True) and sup_real >= PARTIDOS_SUPLENTE:
                        cuerpo = (f"{nombre} lleva {sup_real} partidos seguidos sin jugar en {destino} pese a estar sano. "
                                  f"Llegó {salida_txt} y por ahora calienta el banco.")
                        sumar(_armar_hecho(
                            f"{temp}:pase_suplente:{nombre}:{destino}", 'pase_suplente', es_mi_compra, j.overall, monto,
                            dict(base_tit, v=sup_real), cuerpo, dict(base_prensa, cuantos=str(sup_real)),
                            [eq_dest], [j], n_id=n_id_propio, dato=sup_real, importancia=imp_base))

                    # 7. Se lesionó al llegar
                    dias_les = int(getattr(j, 'lesion_dias', 0) or 0)
                    if dias_les >= MIN_DIAS_LESION and pj_club <= MAX_PJ_LESION_LLEGAR:
                        cuerpo = (f"Mala pata en {destino}: {nombre} ({llegada_txt}) cayó lesionado con apenas "
                                  f"{pj_club} partido{'s' if pj_club != 1 else ''} jugado{'s' if pj_club != 1 else ''} "
                                  f"y estará unos {dias_les} días afuera.")
                        sumar(_armar_hecho(
                            f"{temp}:pase_lesion:{nombre}:{destino}", 'pase_lesion', es_mi_compra, j.overall, monto,
                            dict(base_tit, v=dias_les), cuerpo, dict(base_prensa, cuantos=str(dias_les)),
                            [eq_dest], [j], n_id=n_id_propio, dato=dias_les, importancia=imp_base))

                # --- 8 y 9. Se enfrenta a su ex club / Marcó contra su ex club (compras tuyas, ventas tuyas en tu liga y pases grandes) ---
                if es_en_mi_liga and ex_real and ex_real in de_liga and ex_real != destino:
                    es_propio_ex = es_mi_compra or es_mi_venta
                    prox, rival_prox = _proximo_partido(liga, eq_dest, clubes_por_id)
                    if prox is not None and rival_prox is not None and rival_prox.nombre == ex_real and getattr(j, 'disponible', True):
                        cuerpo = (f"Morbo en la jornada {prox.jornada}: {nombre} ({destino}, {llegada_txt}) "
                                  f"se mide por primera vez a su ex club, {ex_real}.")
                        sumar(_armar_hecho(
                            f"{temp}:pase_contra_ex:{nombre}:{destino}:{ex_real}", 'pase_contra_ex', es_propio_ex, j.overall, monto,
                            dict(base_tit, p=ex_real, cortos={**base_tit['cortos'], 'p': c_ex}),
                            cuerpo, dict(base_prensa, de=ex_real, a=destino),
                            [eq_dest, rival_prox], [j], n_id=n_id_propio, importancia=4 if es_propio_ex else 3))

                    ult, rival_ult, marcador_ult = _ultimo_partido(liga, eq_dest, clubes_por_id)
                    if ult is not None and rival_ult is not None and rival_ult.nombre == ex_real and int(ult.jornada) == jornada:
                        g_pp_ex, _r_ex = _goles_en_postpartido(estado, eq_dest, j)
                        marco_ex = ((g_pp_ex >= 1 and _r_ex == ex_real) if g_pp_ex is not None else
                                    ((not _r_ex or _r_ex == ex_real) and (snap['delta_g'] >= 1 or (snap['es_nuevo'] and pj_club == 1 and g_club >= 1))))
                        if marco_ex:
                            m_txt = f" ({marcador_ult})" if marcador_ult else ""
                            cuerpo = (f"Ley del ex en {liga.nombre}: {nombre} le marcó a {ex_real} jugando para {destino}{m_txt}. "
                                      f"Había salido {salida_txt} y no perdonó.")
                            sumar(_armar_hecho(
                                f"{temp}:pase_gol_ex:{nombre}:{destino}:{ex_real}", 'pase_gol_ex', es_propio_ex, j.overall, monto,
                                dict(base_tit, p=ex_real, cortos={**base_tit['cortos'], 'p': c_ex}),
                                cuerpo, dict(base_prensa, de=ex_real, a=destino),
                                [eq_dest, rival_ult], [j], n_id=n_id_propio, importancia=4))

                # --- 10. El que vendiste está brillando o fracasando ---
                if es_mi_venta:
                    brilla = (pj_club >= 4 and (
                        (getattr(j, 'posicion', '') == 'DEL' and g_club >= 4)
                        or (getattr(j, 'posicion', '') != 'DEL' and (g_club + a_club) >= 3)
                        or nota >= 7.4))
                    fracasa = (not brilla and (
                        (pj_club >= 5 and 0 < nota <= 6.2 and (getattr(j, 'posicion', '') != 'DEL' or g_club <= 1))
                        or (club_pj_trans >= 6 and pj_club <= 1 and getattr(j, 'disponible', True))))
                    if brilla:
                        cuerpo = (f"{nombre}, tras salir de {mi.nombre} a {destino} {salida_txt}, la está rompiendo: "
                                  f"lleva {pj_club} partidos{goles_txt}{asist_txt}"
                                  + (f" (nota {nota:.1f})." if nota > 0 else "."))
                        sumar(_armar_hecho(
                            f"{temp}:pase_vendido_brilla:{nombre}:{destino}", 'pase_vendido_brilla', True, j.overall, monto,
                            dict(base_tit, v=g_club), cuerpo, dict(base_prensa, cuantos=str(g_club)),
                            [eq_dest, mi], [j], n_id=None, importancia=4))
                    elif fracasa:
                        detalle = (f"apenas jugó {pj_club} partido{'s' if pj_club != 1 else ''} de {club_pj_trans}"
                                   if pj_club <= 1 else f"promedia {nota:.1f} en {pj_club} partidos{goles_txt}")
                        cuerpo = (f"En {destino} no encuentran al {nombre} que salió de {mi.nombre} {salida_txt}: "
                                  f"{detalle}. En tu club respiran tranquilos.")
                        sumar(_armar_hecho(
                            f"{temp}:pase_vendido_fracasa:{nombre}:{destino}", 'pase_vendido_fracasa', True, j.overall, monto,
                            dict(base_tit, v=pj_club), cuerpo, dict(base_prensa, cuantos=str(pj_club)),
                            [eq_dest, mi], [j], n_id=None, importancia=3))

                # --- 11. El que reemplazó al vendido rinde o no ---
                if es_mi_compra and salidas_mias:
                    vendido = _buscar_vendido_reemplazado(salidas_mias, puesto_j, getattr(j, 'posicion', ''), nombre)
                    if vendido is not None:
                        nom_v = vendido['jugador']
                        corto_v = _corto_persona(nom_v)
                        rinde = (pj_club >= 4 and (
                            (getattr(j, 'posicion', '') == 'DEL' and g_club >= 3)
                            or (getattr(j, 'posicion', '') != 'DEL' and (g_club + a_club) >= 2)
                            or nota >= 7.2))
                        falla = (not rinde and (
                            (pj_club >= 5 and 0 < nota <= 6.2 and (getattr(j, 'posicion', '') != 'DEL' or g_club == 0))
                            or (club_pj_trans >= 6 and pj_club <= 1 and getattr(j, 'disponible', True))))
                        if rinde:
                            cuerpo = (f"{nombre} ({costo_txt}) hace olvidar a {nom_v} en {mi.nombre}: lleva {pj_club} partidos{goles_txt}{asist_txt}" + (f" (nota {nota:.1f})." if nota > 0 else "."))
                            sumar(_armar_hecho(
                                f"{temp}:pase_reemplazo_rinde:{nombre}:{nom_v}", 'pase_reemplazo_rinde', True, j.overall, monto,
                                dict(base_tit, d=corto_v, cortos={**base_tit['cortos'], 'd': corto_v}),
                                cuerpo, dict(base_prensa, otro=corto_v, cuantos=str(g_club)),
                                [mi], [j], n_id=getattr(j, 'id', None), importancia=4))
                        elif falla:
                            cuerpo = (f"A {nombre} ({costo_txt}) le pesa la camiseta que dejó {nom_v} en {mi.nombre}: "
                                      f"suma {pj_club} partido{'s' if pj_club != 1 else ''}{goles_txt}"
                                      + (f" (nota {nota:.1f})." if nota > 0 else ".") + " La tribuna empieza a extrañar al anterior.")
                            sumar(_armar_hecho(
                                f"{temp}:pase_reemplazo_falla:{nombre}:{nom_v}", 'pase_reemplazo_falla', True, j.overall, monto,
                                dict(base_tit, d=corto_v, cortos={**base_tit['cortos'], 'd': corto_v}),
                                cuerpo, dict(base_prensa, otro=corto_v, cuantos=str(pj_club)),
                                [mi], [j], n_id=getattr(j, 'id', None), importancia=4))
            except Exception as error_pase:
                logger.error(f"seguimiento_pases: fallo revisando pase de {h.get('jugador', '?')}: {error_pase}", exc_info=True)

        # --- 12. Balance del mercado a mitad de temporada y al cierre ---
        mitad = max(1, num_j // 2)
        if not incluir_cierre and mitad <= jornada < mitad + VENTANA_MITAD:
            sumar(_evaluar_balance(estado, mi, pases, mem['pases'], 'pase_balance_mitad', temp, jornada))
        if incluir_cierre or jornada >= num_j:
            sumar(_evaluar_balance(estado, mi, pases, mem['pases'], 'pase_balance_cierre', temp, jornada))

        # Ordenar: lo tuyo primero, luego mayor prioridad, media y monto
        hechos.sort(key=lambda x: (not x['propio'], -x['prioridad'], -x['media'], -x['monto']))

        if guardar:
            mem['pendientes'] = [
                dict(h, version=VERSION_COLA, temporada_hecho=h.get('temporada_hecho', temp),
                     jornada_hecho=h.get('jornada_hecho', jornada),
                     jornada_abs_hecho=h.get('jornada_abs_hecho', j_abs),
                     equipos=[{'id': e.id, 'nombre': e.nombre} if not isinstance(e, dict) else e for e in h['equipos']],
                     jugadores=[{'id': j.id, 'nombre_completo': j.nombre_completo} if not isinstance(j, dict) else j
                                for j in h['jugadores']])
                for h in hechos]

        return hechos
    except Exception as error:
        logger.error(f"seguimiento_pases: fallo general al revisar pases: {error}", exc_info=True)
        return []


def _registrar_hecho(estado: dict, h: dict, temp: int, j_abs: int) -> None:
    mem = _memoria(estado)
    if h['clave'] not in mem['vistos']:
        mem['vistos'].append(h['clave'])
        if h['propio']:
            mem['recientes'].append(_serializar_para_prensa(h, temp, j_abs))
    if h.get('pase_clave') in mem['pases']:
        hitos = mem['pases'][h['pase_clave']].setdefault('hitos', [])
        if h['tipo'] not in hitos:
            hitos.append(h['tipo'])
    del mem['vistos'][:-MAX_VISTOS]
    del mem['recientes'][:-MAX_RECIENTES]


def hechos_prensa(estado: dict) -> list[dict]:
    """Hechos recientes de seguimiento (propios) listos para armar asuntos en prensa_mercado.

    Combina los ya registrados en memoria con una consulta sin consumo de los hechos nuevos,
    por si la rueda de prensa se abre antes del cierre de jornada.
    """
    try:
        mem = _memoria(estado)
        j_abs = _jornada_abs(estado)
        temp = int(estado.get('temporada', 1) or 1)
        vigentes = []
        vistas = set()
        mi = estado.get('mi_equipo')
        de_liga, _todos = _mapa_clubes(estado)
        permitidos = _permitidos(_pases_vigentes(estado, getattr(mi, 'nombre', ''), de_liga, temp), mem['pases'], de_liga, temp)

        # Primero los nuevos detectados ahora mismo sin consumir vistos de noticias
        for h in revisar(estado, registrar_vistos=False):
            if h['propio'] and h['clave'] not in vistas and j_abs - h.get('jornada_abs_hecho', j_abs) <= JORNADAS_VIGENCIA_PRENSA:
                vistas.add(h['clave'])
                vigentes.append(_serializar_para_prensa(h, temp, j_abs))

        # Luego los guardados recientemente en memoria que sigan frescos
        for rec in reversed(mem.get('recientes') or []):
            if not isinstance(rec, dict):
                continue
            clave = rec.get('clave')
            if not clave or clave in vistas:
                continue
            if not _se_puede(permitidos, rec.get('tipo', ''), rec.get('nombre_completo'), (rec.get('datos') or {}).get('a')):
                continue
            if abs(j_abs - int(rec.get('jornada_abs', j_abs) or 0)) <= JORNADAS_VIGENCIA_PRENSA:
                vistas.add(clave)
                vigentes.append(rec)

        vigentes.sort(key=lambda x: (-int(x.get('prioridad', 0) or 0), -int(x.get('jornada_abs', 0) or 0)))
        return vigentes
    except Exception as error:
        logger.error(f"seguimiento_pases: no se pudieron leer hechos para prensa: {error}", exc_info=True)
        return []


def _publicar_hecho(estado: dict, h: dict, kw_extra: Optional[dict] = None) -> int:
    """Publica un hecho individual usando titulares.elegir y datos reales."""
    try:
        clave_noticia = f"segpase:{h['clave']}"
        if any(n.get('clave') == clave_noticia for n in N.lista(estado)):
            return 0
        tit_datos = dict(h['titular_datos'])
        cortos = tit_datos.pop('cortos', None)
        jugador_obj = h['jugadores'][0] if h.get('jugadores') else None
        if isinstance(jugador_obj, dict):
            jugador_obj = None
        titular = T.elegir(estado, h['clave_titular'], jugador=jugador_obj, cortos=cortos, **tit_datos)
        tipo_n, cat_n = TIPO_NOTICIA.get(h['tipo'], ('fichaje', 'fichaje'))
        kw = dict(kw_extra or {})
        if h.get('dato') is not None:
            kw['dato'] = h['dato']
        N.publicar(estado, tipo_n, titular, h['cuerpo'], importancia=h['importancia'], categoria=cat_n,
                   equipos=h['equipos'], jugadores=h['jugadores'], clave=clave_noticia, **kw)
        return 1
    except Exception as error:
        logger.error(f"seguimiento_pases: no se pudo publicar hecho {h.get('clave', '?')}: {error}", exc_info=True)
        return 0


def publicar_jornada(estado: dict, rng=None) -> int:
    """Publica hasta MAX_NOTICIAS_JORNADA (2) noticias de seguimiento en la jornada, lo tuyo primero."""
    try:
        hechos = revisar(estado)
        if not hechos:
            return 0
        elegidos = hechos[:MAX_NOTICIAS_JORNADA]
        total = 0
        mem = _memoria(estado)
        temp = int(estado.get('temporada', 1) or 1)
        # Se publican en orden inverso para que la más importante quede arriba en el feed
        for h in reversed(elegidos):
            publicado = _publicar_hecho(estado, h, {'temporada': h.get('temporada_hecho', temp), 'jornada': h.get('jornada_hecho', _jornada_actual(estado))})
            if publicado or any(n.get('clave') == f"segpase:{h['clave']}" for n in N.lista(estado)):
                _registrar_hecho(estado, h, temp, _jornada_abs(estado))
            total += publicado
        mem['pendientes'] = [h for h in mem['pendientes'] if h['clave'] not in mem['vistos']]
        return total
    except Exception as error:
        logger.error(f"seguimiento_pases: fallo en publicar_jornada: {error}", exc_info=True)
        return 0


def publicar_cierre(estado: dict, kw: Optional[dict] = None) -> int:
    """Publica el balance de cierre del mercado al terminar la temporada si aún no salió."""
    try:
        temp = int((kw or {}).get('temporada') or estado.get('temporada', 1) or 1)
        hechos = revisar(estado, registrar_vistos=False, incluir_cierre=True, temporada=temp)
        balances = [h for h in hechos if h['tipo'] == 'pase_balance_cierre']
        if not balances:
            return 0
        publicado = _publicar_hecho(estado, balances[0], kw_extra=kw)
        if publicado:
            j_abs = (temp - 1) * estado['liga'].num_jornadas + _jornada_actual(estado)
            _registrar_hecho(estado, balances[0], temp, j_abs)
        return publicado
    except Exception as error:
        logger.error(f"seguimiento_pases: fallo en publicar_cierre: {error}", exc_info=True)
        return 0
