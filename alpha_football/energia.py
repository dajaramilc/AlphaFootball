# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Energía, resistencia, lesiones y sanciones (v3.1.0)
Sin UI y sin importar models (models importa de aquí los factores de rendimiento).
La energía (0-100) baja minuto a minuto según la resistencia y se recupera cada día que pasa
(v0.4.26.0: cantidad fija por día). Por debajo de 60 se lesiona más; el rendimiento baja desde 70 (barra amarilla)
y el doble de rápido desde 55 (barra roja).
"""
from __future__ import annotations

import logging
import random
from typing import Optional

logger = logging.getLogger(__name__)

# Un titular de buena resistencia (83) gasta ~40 en los 90 minutos: desde el 65 entra en amarillo y acaba cerca del 60 %.
# Con resistencia 68 acaba en rojo; el arquero apenas corre.
GASTO_BASE = 0.66
GASTO_ARQUERO = 0.4
PESO_CANSANCIO = 400        # puntos de energía por debajo del umbral que valen el 100 % del rendimiento
UMBRAL = 60                 # lesiones
AVISO_AMARILLO = 75         # la barra se pone amarilla un poco antes de que empiece a rendir menos
UMBRAL_AMARILLO = 70        # v4.4.0: desde aquí rinde menos
UMBRAL_ROJO = 55            # v4.4.0: desde aquí cae el doble de rápido (barra roja)
# Entrenar fuerte justo antes de un partido (piernas = 1; la mitad si fue dos días antes) o descansar la víspera (-1)
PESADAS_RINDE = 0.03
PESADAS_GASTO = 0.10
PESADAS_LESION = 0.50
FRESCAS_GASTO = 0.05
BONUS_RASGO_RES = {'pulmon_de_hierro': 15, 'rustico': 8, 'regateador': -5}
PROB_LESION_90 = 0.012
PROB_ROJA_90 = 0.004
# v0.4.26.0: recuperación fija POR DÍA = base + 0.025 × resistencia (−0.4 con más de 30 años):
# resistencia 40 → 5.8/día (41/semana), 60 → 6.3 (44), 80 → 6.8 (48), 99 → 7.3 (51). Un partido gasta ~40:
# de semana en semana se llega bien; jugando cada tres o cuatro días hay que rotar.
RECUP_BASE_DIA = 4.8
RECUP_RES_DIA = 0.025
RECUP_VETERANO_DIA = 0.4
DIAS_SIN_CALENDARIO = 7.0   # descanso que se asume cuando no se sabe cuántos días pasaron (una semana)
# v0.4.19.0: la lesión dura DÍAS (se cura con el calendario): (mínimo, máximo, peso) por gravedad.
# Leve 6-13 días, moderada 2-4 semanas, seria 1-2 meses, grave 2 meses y medio a 4, de las que cambian la temporada 5-8 meses.
# Media: mes y medio de baja (antes, tres semanas y media).
DURACION_LESION = ((6, 13, 22), (14, 28, 30), (30, 60, 28), (75, 120, 13), (150, 240, 7))


def duracion_lesion(azar=None) -> int:
    """Días de baja de una lesión nueva (sorteo por gravedad). Gasta UN solo número aleatorio (como antes), para no
    mover la corriente de los tests calibrados con semilla: elige la gravedad y, con lo que sobra, el día."""
    azar = azar or random
    u = azar.random() * sum(t[2] for t in DURACION_LESION)
    for minimo, maximo, peso in DURACION_LESION:
        if u < peso:
            return minimo + min(maximo - minimo, int(u / peso * (maximo - minimo + 1)))
        u -= peso
    return DURACION_LESION[-1][1]


def texto_lesion(dias, corto: bool = False) -> str:
    """Los días de baja como los dice un médico: "5 días", "3 semanas", "2 meses" (corto: "5 d", "3 sem", "2 m")."""
    d = max(0, int(dias or 0))
    if d < 14:
        return f"{d} d" if corto else f"{d} día{'s' if d != 1 else ''}"
    if d < 56:
        n = round(d / 7)
        return f"{n} sem" if corto else f"{n} semanas"
    n = max(2, round(d / 30))
    return f"{n} m" if corto else f"{n} meses"


def _edad(j) -> int:
    return int(getattr(j, 'edad', 25) or 25)


def _res(j) -> int:
    return int(getattr(j, 'resistencia', 50) or 50)


def resistencia_inicial(fisico: int, edad: int, rasgo: Optional[str], semilla: str) -> int:
    azar = random.Random(f"res|{semilla}")
    r = int(fisico) + azar.randint(-8, 8)
    if int(edad) > 30:
        r -= 2 * (int(edad) - 30)
    r += BONUS_RASGO_RES.get(rasgo or '', 0)
    return max(1, min(99, r))


def piernas(j) -> float:
    """Cómo dejó el entrenamiento de la víspera (entrenamiento.pasar_dia): 1 pesadas, 0 normal, -1 frescas."""
    datos = getattr(j, 'forma_datos', None)
    try:
        return max(-1.0, min(1.0, float(datos.get('piernas', 0) or 0))) if isinstance(datos, dict) else 0.0
    except (TypeError, ValueError):
        return 0.0


def factor_piernas(j) -> float:
    """Lo que rinde de menos en el partido con las piernas pesadas."""
    return 1.0 - PESADAS_RINDE * max(0.0, piernas(j))


def gasto_por_minuto(j) -> float:
    p = piernas(j)
    g = GASTO_BASE * (1.5 - _res(j) / 100) * (1.0 + (PESADAS_GASTO if p > 0 else FRESCAS_GASTO) * p)
    if getattr(j, 'posicion', '') == 'POR':
        g *= GASTO_ARQUERO
    return g * 1.10 if _edad(j) > 30 else g


def energia_en_minuto(j, minutos: int, mult: float = 1.0) -> float:
    # v3.3.0: `mult` = multiplicador del gasto por estilo (Kloppismo ×1.2).
    return max(0.0, float(getattr(j, 'energia', 100.0)) - gasto_por_minuto(j) * mult * max(0, int(minutos)))


def energia_actual(j) -> float:
    vivo = getattr(j, 'energia_vivo', None)
    return float(getattr(j, 'energia', 100.0)) if vivo is None else float(vivo)


def factor_energia(e: float) -> float:
    e = float(e)
    return 1.0 - (max(0.0, UMBRAL_AMARILLO - e) + max(0.0, UMBRAL_ROJO - e)) / PESO_CANSANCIO


def factor_lesion(e: float, j=None) -> float:
    base = 1.0 + max(0.0, UMBRAL - float(e)) / 30.0
    if j is None:
        return base
    return base * (1.0 + PESADAS_LESION * max(0.0, piernas(j))) * getattr(j, 'f_clinica_prob', 1.0)   # clínica


def factor_moral(m: float) -> float:
    return 1.0 + (float(m) - 70.0) * 0.004


def puntaje_once(j) -> float:
    """Media ajustada por cansancio para que la IA rote (−0.3 por punto de energía bajo 70)."""
    return float(getattr(j, 'overall', 60)) - max(0.0, 70.0 - float(getattr(j, 'energia', 100.0))) * 0.3


def recuperacion(j) -> float:
    """v0.4.26.0: energía que recupera en UN día de descanso (fija, no depende de la duración de la temporada).
    Antes era lo de una jornada repartido en `dias_por_jornada` (13-17 días con el calendario real): en 17 días
    un jugador recuperaba solo 26-34 y llegaba cansado al siguiente partido. Ahora ≈ 41-51 por semana."""
    r = RECUP_BASE_DIA + RECUP_RES_DIA * _res(j)
    r = r - RECUP_VETERANO_DIA if _edad(j) > 30 else r
    return r * getattr(j, 'f_gimnasio', 1.0)          # ciudad deportiva: el gimnasio


def recuperar(j, dias: float = DIAS_SIN_CALENDARIO) -> None:
    """v0.4.26.0: `dias` = días de descanso (antes `factor`, parte de una jornada). Sin dato, una semana."""
    j.energia = min(100.0, float(getattr(j, 'energia', 100.0)) + recuperacion(j) * max(0.0, float(dias)))


def recuperar_todos(estado: dict, dias: Optional[float] = None) -> list:
    """Cierre de jornada de liga: recuperan todos los clubes de las 10 ligas y los de la copa.
    v0.4.11.0: con `dias` la recuperación es proporcional a los días de descanso (calendario.py).
    v0.4.26.0: la energía recupera `recuperacion(j)` POR DÍA (fija); sin `dias`, una semana (DIAS_SIN_CALENDARIO).
    v0.4.19.0: también pasan esos días para las lesiones (sin `dias`, los de una jornada). Devuelve los
    jugadores de tu club que se recuperaron y avisa al DT por correo (Cuerpo médico)."""
    dias_energia = DIAS_SIN_CALENDARIO if dias is None else max(0.0, float(dias))
    dias_lesion = 7.0                                 # sin calendario: una semana por jornada
    try:
        from alpha_football.calendario import dias_por_jornada
        dias_lesion = dias_por_jornada(estado) if dias is None else max(0.0, float(dias))
    except Exception as e:
        logger.error(f"No se pudo calcular el descanso por días: {e}")
        if dias is not None:
            dias_lesion = max(0.0, float(dias))
    equipos = []
    for clave in ('primera_division', 'segunda_division'):
        for liga in (estado.get(clave) or {}).values():
            equipos += list(getattr(liga, 'equipos', []) or [])
    # v3.8.0: clubes del banco internacional que juegan las copas (cache del motor)
    for cache in (estado.get('_copas_pool') or {}).values():
        equipos += list((cache or {}).get('equipos', {}).values())
    equipos += list((estado.get('_copas_generados') or {}).values())
    vistos = set()
    mi = estado.get('mi_equipo')
    altas = []
    n_lesion = int(round(dias_lesion))
    for eq in equipos:
        if id(eq) in vistos:
            continue
        vistos.add(id(eq))
        for j in getattr(eq, 'jugadores', []) or []:
            recuperar(j, dias_energia)
            if n_lesion > 0 and int(getattr(j, 'lesion_dias', 0) or 0) > 0:
                j.lesion_dias = max(0, int(j.lesion_dias) - n_lesion)
                if j.lesion_dias == 0 and eq is mi:
                    altas.append(j)
    _avisar_altas(estado, altas)
    return altas


def _avisar_altas(estado: dict, altas: list) -> None:
    """v0.4.19.0: un correo del Cuerpo médico por cada jugador tuyo que termina su lesión."""
    if not altas:
        return
    try:
        from alpha_football import correo as C
        for j in altas:
            C.enviar(estado, 'medico', f"Alta médica: {j.nombre} {j.apellido}",
                     f"{j.nombre} {j.apellido} terminó su recuperación y ya está a su disposición para entrenar y "
                     "jugar.", C.accion('team_screen', "VER DIRECCIÓN DE EQUIPO"), jugador=j)
    except Exception as e:
        logger.error(f"No se pudo avisar el alta médica: {e}")


def cerrar_partido(equipo, minutos: dict, rng: Optional[random.Random] = None,
                   incidencias: Optional[list] = None) -> list:
    """
    Cierre físico de un partido de `equipo`. `minutos` = {jugador.id: minutos jugados}.
    Gasta energía de los que jugaron, descuenta 1 a los sancionados que no jugaron
    y sortea lesiones y rojas (las lesiones se curan con los días, no con los partidos). Retorna las incidencias nuevas.
    v4.0.0: con `incidencias` (las del partido: {'tipo','jugador','partidos'|'dias'}) NO se sortea:
    se aplican esas (lesión → lesion_dias, sanción → partidos_sancion).
    """
    from alpha_football import sanciones as S
    propios = {id(j) for j in getattr(equipo, 'jugadores', []) or []}
    azar = rng or random.Random()
    lista = []
    # v3.3.0: Kloppismo gasta más energía.
    from alpha_football.estilos import factor_gasto_estilo
    mult = factor_gasto_estilo(getattr(equipo, 'estilo_dt', ''))
    extra: dict = {}                # energía ganada o perdida por los incidentes, el clima y las órdenes del partido
    for i in incidencias or []:
        if i.get('tipo') == 'energia':
            extra[id(i.get('jugador'))] = extra.get(id(i.get('jugador')), 0.0) + i['valor']
    for j in list(getattr(equipo, 'jugadores', []) or []):
        try:
            j.energia_vivo = None
            m = int(minutos.get(getattr(j, 'id', None), 0) or 0)
            if m <= 0:
                S.descontar(j)          # cumple una fecha de la competición que se jugó
                if id(j) in extra:
                    j.energia = max(0.0, min(100.0, float(getattr(j, 'energia', 100.0)) + extra[id(j)]))
                continue
            antes = float(getattr(j, 'energia', 100.0))
            # todo junto y con un solo tope: así termina con la misma energía que mostraba la barra
            j.energia = max(0.0, min(100.0, antes - gasto_por_minuto(j) * mult * m + extra.pop(id(j), 0.0)))
            media = (antes + j.energia) / 2
            if incidencias is not None:
                continue
            if azar.random() < PROB_LESION_90 * m / 90 * factor_lesion(media, j):
                j.lesion_dias = dias_con_clinica(j, duracion_lesion(azar))
                lista.append({'tipo': 'lesion', 'jugador': j, 'dias': j.lesion_dias})
            elif azar.random() < PROB_ROJA_90 * m / 90:
                S.sumar_sancion(j, 2 if azar.random() < 0.2 else 1)
                lista.append({'tipo': 'sancion', 'jugador': j, 'partidos': S.partidos_sancion(j),
                              'competicion': S.competicion_actual()})
        except Exception as e:
            logger.error(f"cerrar_partido: error con {getattr(j, 'apellido', '?')}: {e}")
    for j in getattr(equipo, 'jugadores', []) or []:       # las piernas de la víspera valen para un solo partido
        if isinstance(getattr(j, 'forma_datos', None), dict):
            j.forma_datos.pop('piernas', None)
    if incidencias is not None:
        return aplicar_incidencias([i for i in incidencias if id(i.get('jugador')) in propios])
    return lista


def dias_con_clinica(j, dias: int) -> int:
    """Los días de baja de una lesión nueva con la clínica del club (ciudad.marcar); sin clínica, los mismos."""
    return max(1, int(round(int(dias) * getattr(j, 'f_clinica_dias', 1.0))))


def aplicar_incidencias(incidencias: list) -> list:
    """v4.0.0: escribe en los jugadores las lesiones/sanciones del partido; devuelve
    [{'tipo', 'jugador', 'partidos'|'dias'}] (el formato que usa el vestuario para el correo).
    Las sanciones van a la competición que se jugó (sanciones.py). Las amarillas se acumulan:
    al llegar al límite devuelve una 'sancion' con motivo 'acumulacion'; a una del límite, un
    'aviso_amarillas'."""
    from alpha_football import sanciones as S
    comp = S.competicion_actual()
    out = []
    for inc in incidencias or []:
        try:
            j = inc.get('jugador')
            if j is None or inc.get('tipo') == 'energia':      # la energía la aplica cerrar_partido
                continue
            if inc.get('tipo') == 'moral':
                j.moral = max(0, min(100, int(j.moral) + int(inc['valor'])))
                continue
            if inc.get('tipo') == 'lesion':      # v0.4.19.0: las lesiones van en días
                n = dias_con_clinica(j, int(inc.get('dias', 1) or 1))
                j.lesion_dias = max(int(getattr(j, 'lesion_dias', 0) or 0), n)
                out.append({'tipo': 'lesion', 'jugador': j, 'dias': n, 'competicion': comp})
                continue
            n = int(inc.get('partidos', 1) or 1)
            if inc.get('tipo') == 'amarilla':
                r = S.sumar_amarilla(j)
                if r == 'sancion':
                    out.append({'tipo': 'sancion', 'jugador': j, 'partidos': 1, 'motivo': 'acumulacion',
                                'competicion': comp})
                elif r == 'aviso':
                    out.append({'tipo': 'aviso_amarillas', 'jugador': j, 'partidos': 0, 'competicion': comp})
                continue
            S.sumar_sancion(j, n)
            out.append({'tipo': inc.get('tipo'), 'jugador': j, 'partidos': n, 'competicion': comp})
        except Exception as e:
            logger.error(f"aplicar_incidencias: incidencia inválida {inc}: {e}")
    return out
