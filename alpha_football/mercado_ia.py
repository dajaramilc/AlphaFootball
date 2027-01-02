# -*- coding: utf-8 -*-
"""
Alpha Football v2.3.7 — ECONOMÍA Y MERCADO DE LA IA.

- Presupuestos realistas por liga, división y prestigio del club.
- Ingresos de fin de temporada para los clubes de la IA (TV, patrocinio) y premio
  por ascenso para todos (también el usuario).
- Ascenso: toda la plantilla +4 de media (y +4 de potencial). Descenso: -2.
- Fichajes entre clubes de la IA de las 10 ligas: cada club busca reforzar su puesto
  más flojo del once con lo que su presupuesto le permite. Pretemporada = ronda grande
  (los recién ascendidos fichan más); ventanas del calendario = rondas pequeñas.
El equipo del usuario nunca compra ni vende aquí (sus ventas van por el buzón de ofertas).
"""
from __future__ import annotations

import logging
import random
from typing import Any, Optional
from alpha_football.posiciones import puesto_de
from alpha_football import economia as ECO

logger = logging.getLogger(__name__)


def _ultimo_portero(equipo: Any, jugador: Any) -> bool:
    """True si `jugador` es el único portero que le queda a `equipo` (no se puede vender)."""
    try:
        if getattr(jugador, 'posicion', '') != 'POR':
            return False
        return sum(1 for j in getattr(equipo, 'jugadores', []) or []
                   if getattr(j, 'posicion', '') == 'POR') <= 1
    except Exception:
        return False

# Rango de presupuesto de fichajes (USD) por (liga, división): club de 2 estrellas → 5 estrellas (paises.ECONOMIA).
from alpha_football.paises import PRESUPUESTO_RANGO  # noqa: E402
INGRESO_TEMPORADA = 0.7        # fracción del presupuesto base que ingresa cada temporada (IA)
PRECIO_REMATE = 0.60           # v4.6.0: un club en quiebra remata a sus figuras al 60% del valor
N_REMATE = (2, 3)
DIAS_REMATE = 7                # v0.4.21.0: plazo en que el user puede fichar a los rematados antes que la IA
COLCHON_QUIEBRA_IA = 0.10      # v4.6.0: quiebra si el rojo supera esta fracción de sus ingresos (calibración)
VARIACION_INGRESOS_IA = (0.75, 1.15)   # v4.6.0: temporadas buenas y malas (taquilla, TV, patrocinios)
BONO_ASCENSO_FRACCION = 1.0    # premio por ascenso = mínimo del rango de 1ª de ese país
SUBE_ASCENSO = 4
BAJA_DESCENSO = 2
_ATRIBUTOS = ("ataque", "defensa", "fisico", "tecnica", "mental")

PLANTILLA_MIN_VENDEDOR = 20    # un club no vende si se queda con menos
PLANTILLA_MIN_IA = 16          # v0.4.20.0: piso absoluto (ventas al user, remate): por debajo, sube juveniles
PLANTILLA_MAX_IA = 30          # por encima, libera a los peores suplentes
PLANTILLA_COMODA_IA = 23       # v0.4.21.0: con menos, el club busca fondo de armario entre los agentes libres
TECHO_LIBRE = 10               # v0.4.21.0: un agente libre firma con un club a ±10 de su media
BRECHA_SANEO = 6               # v0.4.20.0: el suplente que se vende debe estar a ±6 del nivel del comprador
FRACCION_VENTANA = 0.6         # parte del saldo que un club gasta en un fichaje con el mercado abierto
PROB_CLUB_VENTANA = 0.25       # clubes que buscan refuerzo por jornada con el mercado abierto
PROB_CLUB_INICIO = 0.50        # v0.4.11.0: en la ventana de inicio (reemplaza a la ronda de pretemporada)
PROB_CLUB_HORA = 0.006         # v0.4.25.0: por club y por hora del último día de fichajes (la ronda de cierre sigue)
MEJORA_MINIMA = 2             # el fichaje debe superar al titular más flojo por 2+


def _rango(tipo: str, division: int) -> tuple[int, int]:
    return PRESUPUESTO_RANGO.get((tipo, int(division or 1)), (1_000_000, 5_000_000))


def presupuesto_realista(tipo: str, division: int, estrellas: float,
                         rng: Optional[random.Random] = None) -> int:
    """Presupuesto de fichajes según liga, división y prestigio (estrellas 2..5), ±10%."""
    azar = rng or random
    minimo, maximo = _rango(tipo, division)
    t = max(0.0, min(1.0, (float(estrellas or 3.0) - 2.0) / 3.0))
    base = minimo + t * (maximo - minimo)
    if int(division or 1) == 1:
        from alpha_football.paises import economia_editada
        base *= economia_editada(tipo, 'presupuesto', 1.0, 0.5, 5)
    return int(base * azar.uniform(0.9, 1.1))


def ligas_de_la_partida(estado: dict) -> list:
    """[(liga, tipo, division)] de las 10 ligas vivas (1ª y 2ª de los 5 países)."""
    res = []
    for division, clave in ((1, 'primera_division'), (2, 'segunda_division')):
        for tipo, liga in (estado.get(clave) or {}).items():
            if liga is not None and getattr(liga, 'equipos', None):
                res.append((liga, tipo, division))
    return res


def asignar_presupuestos_realistas(estado: dict, incluir_usuario: bool,
                                   rng: Optional[random.Random] = None) -> None:
    """Fija el presupuesto de cada club de las 10 ligas (el del user solo si se pide)."""
    mi_equipo = estado.get('mi_equipo')
    for liga, tipo, division in ligas_de_la_partida(estado):
        for eq in liga.equipos:
            if eq is mi_equipo and not incluir_usuario:
                continue
            try:
                eq.balance = presupuesto_realista(tipo, division, getattr(eq, 'estrellas', 3.0), rng)
                if ECO.realista(estado):
                    ECO.inicial(eq, tipo, estado)
            except Exception as e_bal:
                logger.error(f"No se pudo fijar el presupuesto de {getattr(eq, 'nombre', '?')}: {e_bal}")


@ECO.con_sueldos_ia
def ingresos_fin_temporada(estado: dict, rng: Optional[random.Random] = None, paises=None) -> list:
    """
    v4.6.0: al empezar la temporada cada club de la IA cobra sus ingresos (patrocinio + taquilla,
    como el user) y paga su masa salarial. El que queda en rojo quiebra (quiebra_ia).
    v0.4.26.0: tras cobrar y pagar, todo club reajusta su presupuesto de la temporada como el user (el saldo
    no se arrastra: base × objetivo × salud, con techo y sin bajar de lo que cubre sus sueldos de una temporada
    mala); la quiebra se decide antes, con el saldo real.
    Devuelve los nombres de los clubes que quebraron.
    """
    from alpha_football.finanzas import (ingresos_esperados, presupuesto_nuevo_ia,
                                         entregar_fondo_ascenso)
    from alpha_football.entrenadores import dt_de, sueldo as sueldo_dt
    azar = rng or random.Random()
    mi_equipo = estado.get('mi_equipo')
    quebrados = []
    resultados = (estado.get('datos_carrera') or {}).get('resultados_ia') or {}   # lo guardó nivel_temporada.preparar
    filtro = set(paises) if paises is not None else None     # v0.4.16.0: el cierre de un continente
    try:    # v0.4.20.0: antes de pagar, el que no llega vende suplentes (los recién descendidos, sobre todo)
        sanear_ia(estado, azar, paises)
    except Exception as e_san:
        logger.error(f"Saneamiento de la IA fallido: {e_san}")
    for liga, tipo, division in ligas_de_la_partida(estado):
        if filtro is not None and tipo not in filtro:
            continue
        for eq in liga.equipos:
            for j in eq.jugadores:
                j.remate = False          # el remate dura hasta la temporada siguiente
                j.rebaja_pct = 0          # las rebajas por apuros también se limpian al cerrar
                j.rebaja_motivo = ""
            if eq is mi_equipo:
                continue  # el user cobra por jornada (finanzas.procesar_jornada)
            if ECO.realista(estado):
                ECO.liquidar_tv(estado, eq)
            ing_esp = ingresos_esperados(eq, tipo, division)
            ingreso = int(ing_esp * azar.uniform(*VARIACION_INGRESOS_IA))
            sueldos_eq = ECO.masa_salarial_ia(estado, eq)
            sueldo_dt_eq = sueldo_dt(dt_de(estado, eq))
            eq.balance = int(getattr(eq, 'balance', 0) or 0) + ingreso - sueldos_eq - sueldo_dt_eq
            if ECO.estricta(estado):
                if ECO.cierre_ia_estricta(estado, eq, tipo, division, ingreso, ing_esp, sueldos=sueldos_eq):
                    quebrados.append(eq)
                resultado, campeon = resultados.pop(eq.nombre, ('', False))
                eq.balance = ECO.presupuesto_ia(estado, eq, tipo, ing_esp, resultado, campeon, 0)
            else:
                if ECO.realista(estado):
                    eq.balance -= ECO.funcionamiento_anual(ing_esp)
                if eq.balance < -COLCHON_QUIEBRA_IA * ingreso:
                    quebrados.append(eq)
                try:    # v0.4.26.0: el presupuesto de la temporada nueva (se consume el resultado: no pasa a la siguiente)
                    resultado, campeon = resultados.pop(eq.nombre, ('', False))
                    ing_esp, gasto, _margen = cuentas(estado, eq, tipo, division)
                    hueco = max(0, gasto - int(ing_esp * VARIACION_INGRESOS_IA[0]))    # sueldos de una temporada mala
                    if ECO.realista(estado):
                        eq.balance = ECO.presupuesto_ia(estado, eq, tipo, ing_esp, resultado, campeon, hueco)
                    else:
                        eq.balance = presupuesto_nuevo_ia(eq, tipo, division, resultado, bool(campeon), cobertura=hueco)
                except Exception as e_pres:
                    logger.error(f"No se pudo reajustar el presupuesto de {getattr(eq, 'nombre', '?')}: {e_pres}")
            entregar_fondo_ascenso(estado, eq)     # recién ascendido: aparte del presupuesto
    # v0.4.27.0: sin recorte general aquí: presupuesto_nuevo_ia ya topa el presupuesto de cada club que cierra
    # (un recorte a todos tocaría de paso a los clubes del otro continente, que aún están a mitad de temporada)
    for eq in quebrados:
        try:
            quiebra_ia(estado, eq, azar)
        except Exception as e_q:
            logger.error(f"Quiebra de {getattr(eq, 'nombre', '?')} fallida: {e_q}")
    return [eq.nombre for eq in quebrados]


def quiebra_ia(estado: dict, eq: Any, rng: Optional[random.Random] = None) -> list:
    """v4.6.0: remate de 2-3 figuras al 60%, sin fichajes esta temporada, −6 puntos y noticia.
    v0.4.21.0: las figuras quedan en remate DIAS_REMATE días (el user puede ficharlas antes que nadie);
    vencido el plazo, resolver_remates se las lleva a otro club. Retorna [(jugador, None, precio)]."""
    from datetime import date, timedelta
    from alpha_football.finanzas import PUNTOS_QUIEBRA
    from alpha_football.market import traspasado_en_ventana, calcular_valor, cifra_cerrada
    from alpha_football import correo as C
    azar = rng or random.Random()
    temporada = int(estado.get('temporada', 1) or 1)
    eq.sin_fichajes_hasta = max(int(getattr(eq, 'sin_fichajes_hasta', 0) or 0), temporada)
    if ECO.estricta(estado):
        pts_quiebra = ECO.aplicar_puntos_sancion(eq, ECO.PUNTOS_INSOLVENCIA)
    else:
        pts_quiebra = PUNTOS_QUIEBRA
        eq.puntos = int(getattr(eq, 'puntos', 0) or 0) - PUNTOS_QUIEBRA
        eq.sancion_puntos = int(getattr(eq, 'sancion_puntos', 0) or 0) + PUNTOS_QUIEBRA
    vence = None                  # sin fecha (no debería pasar): se resuelve en la próxima revisión
    try:
        from alpha_football import temporada as T
        # en tu propio cierre el reloj aún marca la temporada que termina: el plazo corre desde que empieza la nueva
        vence = max(date.fromisoformat(C._hoy_iso(estado)), T.inicio(estado)) + timedelta(days=DIAS_REMATE)
    except Exception as e_f:
        logger.error(f"No se pudo fechar el remate de {eq.nombre}: {e_f}")
    figuras = sorted([j for j in eq.jugadores if not getattr(j, 'prestamo', None)
                      and not traspasado_en_ventana(estado, j)], key=lambda j: -j.overall)
    pendientes = estado.setdefault('datos_carrera', {}).setdefault('remates', [])
    rematados = []
    for j in figuras[:azar.randint(*N_REMATE)]:
        if len(eq.jugadores) - len(rematados) <= PLANTILLA_MIN_IA:     # v0.4.20.0 (antes 20): ya vendió suplentes para sanearse
            break
        precio = cifra_cerrada((int(getattr(j, 'valor', 0) or 0) or calcular_valor(j)) * PRECIO_REMATE)   # v0.4.18.0: igual que negociacion.precio_fichaje
        j.remate = True
        rematados.append((j, None, precio))
        pendientes.append({'club': eq.nombre, 'jugador': j.nombre_completo, 'jugador_id': j.id, 'precio': precio,
                           'vence': vence.isoformat() if vence else None})
    try:    # v0.4.23.0: es una noticia (antes, un correo de Prensa)
        from alpha_football.calendario import texto_fecha
        from alpha_football import noticias
        # v0.4.27.0: un jugador por párrafo, con el nombre en negrita
        lineas = [f"{noticias.negrita(j.nombre_completo)} ({puesto_de(j)} {j.overall}) por ${p / 1_000_000:.1f}M"
                  for j, _c, p in rematados]
        plazo = f"hasta el {texto_fecha(vence)}" if vence else "durante unos días"
        noticias.publicar(estado, 'economia', f"Quiebra en {eq.nombre}",
                          f"{eq.nombre} se ha declarado en quiebra. La liga le resta {pts_quiebra} puntos y no podrá "
                          "fichar esta temporada. "
                          + (("Pone en remate a:\n\n" + "\n\n".join(lineas) + f"\n\nPuede ficharlos {plazo}; después se "
                              "irán al club que los pague.") if lineas else "No tenía jugadores para rematar."),
                          importancia=4, equipos=[eq], jugadores=[j for j, _c, _p in rematados],
                          accion=C.accion('buscador_screen', "VER BUSCADOR"))
    except Exception as e_c:
        logger.error(f"No se pudo publicar la noticia de la quiebra: {e_c}")
    logger.info(f"Quiebra de la IA: {eq.nombre} ({len(rematados)} en remate)")
    return rematados


def resolver_remates(estado: dict, rng: Optional[random.Random] = None) -> list:
    """
    v0.4.21.0: vencido el plazo del remate, los que el user no fichó se van a un club de 1ª que pueda
    pagarlos; el que no encuentra comprador sigue en remate. Retorna [(jugador, comprador o None, precio)].
    """
    from alpha_football import correo as C
    from alpha_football.noticias import negrita
    dc = estado.get('datos_carrera') or {}
    pendientes = dc.get('remates') or []
    if not pendientes:
        return []
    hoy = C._hoy_iso(estado)
    vencidos = [r for r in pendientes if not r.get('vence') or not hoy or r['vence'] <= hoy]
    if not vencidos:
        return []
    dc['remates'] = [r for r in pendientes if r not in vencidos]
    azar = rng or random.Random()
    mi_equipo = estado.get('mi_equipo')
    ligas = ligas_de_la_partida(estado)
    resueltos, por_club, jugadores_club = [], {}, {}
    for r in vencidos:
        try:
            eq = next((c for liga, _t, _d in ligas for c in liga.equipos if c.nombre == r.get('club')), None)
            j = next((x for x in getattr(eq, 'jugadores', []) or [] if str(x.id) == str(r.get('jugador_id'))
                      and x.nombre_completo == r.get('jugador')), None)
            if j is None or not getattr(j, 'remate', False) or len(eq.jugadores) <= PLANTILLA_MIN_IA:
                continue              # ya lo fichaste tú, o el club quedó en el mínimo
            precio = int(r.get('precio', 0) or 0)
            pueden = [(c, t) for liga, t, d in ligas if d == 1 for c in liga.equipos
                      if c is not eq and c is not mi_equipo and int(getattr(c, 'balance', 0) or 0) >= precio
                      and len(c.jugadores) < PLANTILLA_MAX_IA
                      and (not ECO.estricta(estado)
                           or ECO.puede_comprar_ia(estado, c, t, 1, precio, _sueldo_en_destino(j, t, 1, estimado=True)))]
            comprador = None
            if pueden:
                from alpha_football.voluntad import elegir_destino, liga_de
                comprador, tipo_c = elegir_destino(j, eq, *liga_de(estado, eq), pueden, azar, estado)
                _traspasar(j, eq, comprador, precio, tipo_c, estado)
                try:
                    from alpha_football.negociacion import registrar_pase
                    registrar_pase(estado, j, eq.nombre, comprador.nombre, precio, False)
                except Exception as e_h:
                    logger.error(f"No se pudo registrar el remate: {e_h}")
            resueltos.append((j, comprador, precio))
            por_club.setdefault(eq.nombre, []).append(      # v0.4.27.0: nombre en negrita, un jugador por párrafo
                f"{negrita(j.nombre_completo)} ({puesto_de(j)} {j.overall}) → "
                + (f"{comprador.nombre} por ${precio / 1_000_000:.1f}M" if comprador is not None
                   else f"sin comprador: sigue disponible por ${precio / 1_000_000:.1f}M"))
            jugadores_club.setdefault(eq.nombre, []).append(j)
        except Exception as e_r:
            logger.error(f"No se pudo resolver el remate de {r.get('jugador', '?')}: {e_r}")
    for club, lineas in por_club.items():
        try:    # v0.4.23.0: es una noticia (antes, un correo de Prensa)
            from alpha_football import noticias
            noticias.publicar(estado, 'economia', f"Remate de {club}",
                              f"Se cerró el plazo del remate de {club}:\n\n" + "\n\n".join(lineas), importancia=3,
                              equipos=[c for liga, _t, _d in ligas for c in liga.equipos if c.nombre == club][:1],
                              jugadores=jugadores_club.get(club, []),
                              accion=C.accion('buscador_screen', "VER BUSCADOR"))
        except Exception as e_c:
            logger.error(f"No se pudo publicar la noticia del remate: {e_c}")
    return resueltos


# --- v0.4.20.0: la IA cuida sus cuentas y su plantilla ──────────────────────────

def _sueldo_en_destino(jugador: Any, tipo_c: str, div_c: int = 1, estimado: bool = False,
                       mult: Optional[float] = None) -> int:
    """Sueldo anual que cobrará el jugador en la liga compradora. Con `estimado=True`, contempla
    que un jugador de Sudamérica revaloriza al pasar a una liga fuera de LatAm (Arabia/MLS)."""
    try:
        from alpha_football.finanzas import salario_mercado
        from alpha_football.voluntad import sueldo_liga
        from alpha_football.market import es_jugador_latam, TIPOS_LATAM
        actual = int(getattr(jugador, 'salario', 0) or 0)
        mult = sueldo_liga(tipo_c, div_c) if mult is None else mult
        sube = 0.35 if estimado and es_jugador_latam(jugador) and tipo_c not in TIPOS_LATAM else 1.0
        if mult != 1.0:
            return int(salario_mercado(jugador, tipo_c, div_c, mult) / sube)
        base = int(salario_mercado(jugador) / sube)
        if actual > int(base * 1.6):
            return base
        return actual or base
    except Exception as e_s:
        logger.debug(f"No se pudo estimar sueldo en destino: {e_s}")
        return int(getattr(jugador, 'salario', 0) or 0)


def cuentas(estado: dict, eq: Any, tipo: str, division: int) -> tuple[int, int, int]:
    """(ingresos esperados, sueldos del año con el DT, margen). El margen es lo que le queda tras pagar
    los sueldos en una temporada mala (el piso de VARIACION_INGRESOS_IA): solo con eso ficha."""
    if ECO.estricta(estado):
        return ECO.cuentas_ia_estricta(estado, eq, tipo, division)[:3]
    from alpha_football.finanzas import ingresos_esperados
    from alpha_football.entrenadores import dt_de, sueldo as sueldo_dt
    ingresos = ingresos_esperados(eq, tipo, division)
    gasto = ECO.masa_salarial_ia(estado, eq) + sueldo_dt(dt_de(estado, eq))
    if ECO.realista(estado):
        gasto += ECO.funcionamiento_anual(ingresos)
    margen = int(getattr(eq, 'balance', 0) or 0) + int(ingresos * VARIACION_INGRESOS_IA[0]) - gasto
    return ingresos, gasto, margen


def en_apuros(estado: dict, eq: Any, tipo: str, div: int) -> bool:
    """True si un club de la IA tiene caja negativa o margen negativo (con caché por jornada)."""
    from alpha_football import rebajas as _REB
    return _REB.en_apuros(estado, eq, tipo, div)


@ECO.con_sueldos_ia
def sanear_ia(estado: dict, rng: Optional[random.Random] = None, paises=None) -> list[str]:
    """
    El club de la IA que no llega a pagar sus sueldos (más sueldos que ingresos, o sin margen para una
    temporada mala; típico tras descender) vende a sus suplentes más caros a precio de mercado, a clubes
    que sí pueden pagarlos, hasta sanearse o quedar en PLANTILLA_MIN_VENDEDOR. Retorna el log.
    """
    from alpha_football.formaciones import mejor_once
    from alpha_football.market import precio_compra, traspasado_en_ventana, cambio_reciente, FACTOR_CAMBIO_RECIENTE
    azar = rng or random.Random()
    mi_equipo = estado.get('mi_equipo')
    temporada = int(estado.get('temporada', 1) or 1)
    filtro = set(paises) if paises is not None else None
    clubes = [(eq, tipo, div) for liga, tipo, div in ligas_de_la_partida(estado) for eq in liga.equipos
              if eq is not mi_equipo]
    ficha = {}                    # comprador -> (ingresos, gasto, margen, nivel): se calcula si hace falta
    log = []
    es_est = ECO.estricta(estado)
    por_nivel = {}
    for c, tipo_c, div_c in clubes:
        if len(c.jugadores) >= PLANTILLA_MAX_IA or int(getattr(c, 'sin_fichajes_hasta', 0) or 0) >= temporada:
            continue
        if int(getattr(c, 'balance', 0) or 0) <= 0:
            continue
        niv = _nivel(c)
        por_nivel.setdefault(niv, []).append((c, tipo_c, div_c, niv))
    for vendedor, tipo_v, div_v in clubes:
        if filtro is not None and tipo_v not in filtro:
            continue
        try:
            if es_est:
                ingresos, gasto, margen, costo_70, limite_70 = ECO.cuentas_ia_estricta(estado, vendedor, tipo_v, div_v)
                ing_disp_v = ingresos + ECO._aporte_estricta(ingresos, tipo_v)
                if gasto <= ing_disp_v and margen >= 0 and costo_70 <= limite_70:
                    continue
            else:
                ingresos, gasto, margen = cuentas(estado, vendedor, tipo_v, div_v)
                if gasto <= ingresos and margen >= 0:
                    continue
            once = {id(vendedor.jugadores[i]) for i in mejor_once(vendedor.jugadores, "4-3-3")}
            suplentes = sorted((j for j in vendedor.jugadores if id(j) not in once
                                and not getattr(j, 'prestamo', None)
                                and not (getattr(j, 'ventana_traspaso', '') and traspasado_en_ventana(estado, j))
                                and not _ultimo_portero(vendedor, j)),
                               key=lambda j: -int(getattr(j, 'salario', 0) or 0))
            for j in suplentes:
                if len(vendedor.jugadores) <= PLANTILLA_MIN_VENDEDOR:
                    break
                if es_est:
                    if gasto <= ing_disp_v and margen >= 0 and costo_70 <= limite_70:
                        break
                elif gasto <= ingresos and margen >= 0:
                    break
                if cambio_reciente(estado, j) and azar.random() >= FACTOR_CAMBIO_RECIENTE:
                    continue      # v0.4.26.0: el recién llegado se vende menos (se saca a otro suplente)
                precio, sueldo_j = precio_compra(j), int(getattr(j, 'salario', 0) or 0)
                com_p = int(round(precio * ECO.COMISION_COMPRA)) if es_est else 0
                amort_p = precio // 3 if es_est else 0
                pueden = []
                sueldos_cache = {}
                ovr_j = j.overall
                for niv_c in range(ovr_j - BRECHA_SANEO, ovr_j + BRECHA_SANEO + 1):
                    for c, tipo_c, div_c, nivel_c in por_nivel.get(niv_c, ()):
                        if (c is vendedor or len(c.jugadores) >= PLANTILLA_MAX_IA
                                or precio + com_p > int(getattr(c, 'balance', 0) or 0) * FRACCION_VENTANA):
                            continue
                        if id(c) not in ficha:
                            if es_est:
                                ficha[id(c)] = ECO.cuentas_ia_estricta(estado, c, tipo_c, div_c)
                            else:
                                ficha[id(c)] = cuentas(estado, c, tipo_c, div_c)
                        if es_est:
                            ing_c, gasto_c, margen_c, costo_c, lim_c = ficha[id(c)]
                            if costo_c > lim_c:
                                continue
                            clave_s = (tipo_c, div_c)
                            sueldo_c = sueldos_cache.get(clave_s)
                            if sueldo_c is None:
                                sueldo_c = sueldos_cache[clave_s] = _sueldo_en_destino(j, tipo_c, div_c, estimado=True)
                            if precio + com_p + sueldo_c > margen_c or costo_c + sueldo_c + amort_p + com_p > lim_c:
                                continue
                        else:
                            ing_c, gasto_c, margen_c = ficha[id(c)]
                            clave_s = (tipo_c, div_c)
                            sueldo_c = sueldos_cache.get(clave_s)
                            if sueldo_c is None:
                                sueldo_c = sueldos_cache[clave_s] = _sueldo_en_destino(j, tipo_c, div_c, estimado=True)
                            if gasto_c + sueldo_c > ing_c or precio + sueldo_c > margen_c:
                                continue
                        pueden.append((c, tipo_c))
                if not pueden:
                    continue
                comprador, tipo_c = azar.choice(pueden)
                _traspasar(j, vendedor, comprador, precio, tipo_c, estado)
                ficha.pop(id(comprador), None)
                ficha.pop(id(vendedor), None)
                gasto -= sueldo_j
                margen += precio + sueldo_j
                if es_est:
                    costo_70 = max(0, costo_70 - sueldo_j)
                    limite_70 = int(round((ingresos + ECO.ganancia_media_ventas(estado, vendedor.nombre)) * ECO.TOPE_COSTO_PLANTILLA))
                try:
                    from alpha_football.negociacion import registrar_pase
                    registrar_pase(estado, j, vendedor.nombre, comprador.nombre, precio, False)
                except Exception as e_hist:
                    logger.error(f"No se pudo registrar la venta por saneamiento: {e_hist}")
                log.append(f"{comprador.nombre} ficha a {j.nombre_completo} ({puesto_de(j)} {j.overall}) "
                           f"de {vendedor.nombre} (saneamiento) por ${precio:,}")
        except Exception as e_san:
            logger.error(f"Saneamiento de {getattr(vendedor, 'nombre', '?')} fallido: {e_san}")
    if log:
        historial = estado.setdefault('mercado_ia_log', [])
        historial.extend(log)
        del historial[:-60]
        logger.info(f"Saneamiento de la IA: {len(log)} ventas.")
    return log


def asegurar_minimo_ia(estado: dict) -> list[str]:
    """Ningún club de la IA se queda con menos de PLANTILLA_MIN_IA: el que baja sube juveniles de su
    cantera (primero los mínimos por posición). Retorna los clubes que subieron a alguien."""
    from alpha_football.cantera import generar_canterano
    from alpha_football.finanzas import MINIMO_POR_POSICION, contrato_inicial
    from alpha_football.market import calcular_valor, registrar_region_jugador
    azar = random.Random()
    mi_equipo = estado.get('mi_equipo')
    completados = []
    for liga, tipo, _div in ligas_de_la_partida(estado):
        for eq in liga.equipos:
            if eq is mi_equipo:
                continue
            faltan = []
            for pos, minimo in MINIMO_POR_POSICION.items():
                faltan += [pos] * max(0, minimo - sum(1 for j in eq.jugadores if j.posicion == pos))
            faltan += [None] * max(0, PLANTILLA_MIN_IA - len(eq.jugadores) - len(faltan))
            if not faltan:
                continue
            try:
                for pos in faltan:
                    nuevo = generar_canterano(estado, eq, azar, posicion=pos)
                    registrar_region_jugador(nuevo, tipo)
                    nuevo.valor = calcular_valor(nuevo)
                    nuevo.salario, nuevo.contrato_anios, nuevo.clausula = contrato_inicial(nuevo, tipo=tipo, division=_div)
                    nuevo.contrato_anios = max(2, nuevo.contrato_anios)
                    eq.jugadores.append(nuevo)
                eq.alineacion_activa = None      # la IA rearma su once
                completados.append(eq.nombre)
            except Exception as e_min:
                logger.error(f"No se pudo completar la plantilla de {getattr(eq, 'nombre', '?')}: {e_min}")
    try:    # los del banco internacional (Champions / Libertadores): con juveniles fijos por temporada
        from alpha_football.competiciones import completar_club_intl
        from alpha_football.negociacion import clubes_internacionales
        completados += [eq.nombre for eq, _et in clubes_internacionales(estado) if completar_club_intl(estado, eq)]
    except Exception as e_intl:
        logger.error(f"No se pudo completar el banco internacional: {e_intl}")
    if completados:
        logger.info(f"Plantillas de la IA completadas hasta {PLANTILLA_MIN_IA}: {', '.join(completados)}")
    return completados


def reparar_saldos(estado: dict) -> list[str]:
    """Saves dañados por el bug del saldo (al cargar, un rojo se multiplicaba por un millón): el club de
    la IA con un rojo mayor que una temporada entera de ingresos vuelve a saldo 0. Retorna los reparados."""
    from alpha_football.finanzas import ingresos_esperados
    mi_equipo = estado.get('mi_equipo')
    reparados = []
    for liga, tipo, division in ligas_de_la_partida(estado):
        for eq in liga.equipos:
            if eq is not mi_equipo and int(getattr(eq, 'balance', 0) or 0) < -ingresos_esperados(eq, tipo, division):
                eq.balance = 0
                reparados.append(eq.nombre)
    if reparados:
        logger.info(f"Saldos reparados: {', '.join(reparados)}")
    return reparados


def _mover_media(jugador: Any, delta: int) -> None:
    """Mueve la media exactamente `delta` repartiendo 5*delta puntos entre los atributos
    que tienen margen (un crack con varios 99 igual sube lo que le toca)."""
    paso = 1 if delta > 0 else -1
    pendientes = abs(int(delta)) * 5
    while pendientes > 0:
        movibles = [a for a in _ATRIBUTOS if 10 <= int(getattr(jugador, a)) + paso <= 99]
        if not movibles:
            break
        for attr in movibles:
            if pendientes == 0:
                break
            setattr(jugador, attr, int(getattr(jugador, attr)) + paso)
            pendientes -= 1


def aplicar_ascenso(equipo: Any, tipo: str, estado: Optional[dict] = None) -> int:
    """v4.4.0: +3 a +6 según rendimiento (techo 83, nivel_temporada) y premio por ascenso."""
    if ECO.realista(estado):
        ECO.salarios_division(estado, equipo, True)
    try:
        from alpha_football.nivel_temporada import aplicar
        aplicar(equipo, 'ascenso', estado)
    except Exception as e_niv:
        logger.error(f"Error aplicando el ascenso de {getattr(equipo, 'nombre', '?')}: {e_niv}")
    premio = int(_rango(tipo, 1)[0] * BONO_ASCENSO_FRACCION)
    if ECO.realista(estado):
        return ECO.ascenso(estado, equipo, premio)
    equipo.balance = int(getattr(equipo, 'balance', 0) or 0) + premio
    return premio


def aplicar_descenso(equipo: Any, estado: Optional[dict] = None) -> None:
    """v4.4.0: −2 a −5 según rendimiento (nivel_temporada)."""
    if ECO.realista(estado):
        ECO.salarios_division(estado, equipo, False)
    try:
        from alpha_football.nivel_temporada import aplicar
        aplicar(equipo, 'descenso', estado)
    except Exception as e_niv:
        logger.error(f"Error aplicando el descenso de {getattr(equipo, 'nombre', '?')}: {e_niv}")


def _recalcular_valores(equipo: Any) -> None:
    try:
        from alpha_football.market import calcular_valor
        for j in equipo.jugadores:
            j.valor = calcular_valor(j)
    except Exception as e_val:
        logger.debug(f"No se pudieron recalcular valores de {getattr(equipo, 'nombre', '?')}: {e_val}")


# --- Fichajes entre clubes de la IA ─────────────────────────────────────────────

def _riqueza_liga(tipo: str, division: int) -> int:
    return _rango(tipo, division)[1]


def _nivel(equipo: Any) -> int:
    from alpha_football.market import nivel_club
    return nivel_club(equipo)


def _puesto_mas_flojo(equipo: Any, rng: random.Random) -> Optional[tuple[str, int]]:
    """(posición, OVR) del titular más flojo del mejor 4-3-3 del club."""
    from alpha_football.formaciones import mejor_once
    js = equipo.jugadores
    once = [js[i] for i in mejor_once(js, "4-3-3") if 0 <= i < len(js)]
    if not once:
        return None
    peor = min(once, key=lambda j: (j.overall, rng.random()))
    return peor.posicion, peor.overall


def _buscar_refuerzo(comprador: Any, tipo_c: str, div_c: int, equipos: list, mi_equipo: Any,
                     limite: float, ascendido: bool, rng: random.Random,
                     estado: Optional[dict] = None, margen: Optional[int] = None,
                     tope_sueldo: Optional[int] = None, margen_70: Optional[int] = None) -> Optional[tuple]:
    """v0.4.20.0: con `margen` y `tope_sueldo`, el fichaje (precio + sueldo) tiene que caber en lo que le
    sobra tras pagar los sueldos, y su sueldo no puede dejar la masa salarial sobre los ingresos."""
    from alpha_football.market import (precio_compra, traspasado_en_ventana, cambio_reciente,
                                       FACTOR_CAMBIO_RECIENTE, FACTOR_FIGURA_IA)
    from alpha_football.voluntad import es_retiro, locura, quiere_ir, sueldo_liga, EDAD_TENTACION
    flojo = _puesto_mas_flojo(comprador, rng)
    if flojo is None:
        return None
    posicion, ovr_flojo = flojo
    nivel_c = _nivel(comprador)
    riqueza_c = _riqueza_liga(tipo_c, div_c)
    sueldo_c_liga = sueldo_liga(tipo_c, div_c)
    tolerancia = 10 if ascendido else 6
    mejores = []
    de_hoy: dict = {}
    for vendedor, tipo_v, div_v in equipos:
        if vendedor is comprador or vendedor is mi_equipo:
            continue
        if len(vendedor.jugadores) <= PLANTILLA_MIN_VENDEDOR:
            continue
        atrae_sueldo = sueldo_c_liga > sueldo_liga(tipo_v, div_v)
        top3 = None   # v3.7.0: perezoso (16 ligas: ordenar cada plantilla para cada comprador era lo más caro)
        nivel_v = None
        for j in vendedor.jugadores:
            # primero lo barato: casi todos caen aquí y lo de abajo (ventana, portero) cuesta mucho con 22 ligas
            if j.posicion != posicion or j.overall < ovr_flojo + MEJORA_MINIMA:
                continue
            if getattr(j, 'prestamo', None):   # a préstamo: no se toca
                continue
            if _ultimo_portero(vendedor, j):    # no se vende al último portero
                continue
            if getattr(j, 'remate', False):    # v0.4.21.0: en remate: primero el user (resolver_remates)
                continue
            es_rebaja = int(getattr(j, 'rebaja_pct', 0) or 0) > 0
            if es_rebaja:
                from alpha_football import rebajas as _REB
                if _REB.en_ventaja_usuario(estado, j):   # días de ventaja para el usuario antes de que la IA compre
                    continue
            if traspasado_en_ventana(estado, j, de_hoy):   # ya cambió de club en esta ventana
                continue
            if getattr(j, 'lesion_dias', 0) > 0:
                continue
            # Nadie ficha a alguien muy por encima de su nivel, salvo a un veterano de vuelta a casa, de retiro
            # o tentado por los sueldos de Arabia/MLS (el jugador igual decide en voluntad.quiere_ir)
            if (j.overall > nivel_c + tolerancia and not es_retiro(j, tipo_c, tipo_v) and not locura(j, estado)
                    and not (atrae_sueldo and int(getattr(j, 'edad', 27) or 27) >= EDAD_TENTACION
                             and j.overall <= nivel_c + tolerancia + 8)):
                continue
            # v0.4.26.0: quien cambió de club hace menos de un año se mueve poco (no se anula: ×FACTOR_CAMBIO_RECIENTE)
            if cambio_reciente(estado, j, de_hoy) and rng.random() >= FACTOR_CAMBIO_RECIENTE:
                continue
            precio = precio_compra(j)
            if es_rebaja:
                from alpha_football import rebajas as _REB
                precio = _REB.precio_con_rebaja(j, precio)
            if top3 is None:
                top3 = sorted(vendedor.jugadores, key=lambda x: x.overall, reverse=True)[:3]
            if not es_rebaja and any(j is t for t in top3):
                # v0.4.26.0: el club vende a sus 3 mejores con ×FACTOR_FIGURA_IA de la probabilidad
                if rng.random() >= FACTOR_FIGURA_IA:
                    continue
                # las figuras solo se van a un club más grande, y con sobreprecio
                nivel_v = nivel_v if nivel_v is not None else _nivel(vendedor)
                if nivel_c < nivel_v and riqueza_c <= _riqueza_liga(tipo_v, div_v) and not (
                        es_retiro(j, tipo_c, tipo_v) or locura(j, estado) or atrae_sueldo):
                    continue
                precio = int(precio * 1.25)
            if margen_70 is not None:
                com_p = int(round(precio * ECO.COMISION_COMPRA))
                if precio + com_p > limite:
                    continue
                sueldo_j = _sueldo_en_destino(j, tipo_c, div_c, estimado=True, mult=sueldo_c_liga)
                if margen is not None and precio + com_p + sueldo_j > margen:
                    continue
                plazo_j = max(2, min(ECO.AMORT_MAX_ANIOS, int(getattr(j, 'contrato_anios', 3) or 3)))
                if sueldo_j + precio // plazo_j + com_p > margen_70:
                    continue
            else:
                if precio > limite:
                    continue
                sueldo_j = _sueldo_en_destino(j, tipo_c, div_c, estimado=True, mult=sueldo_c_liga)
                if tope_sueldo is not None and sueldo_j > tope_sueldo:
                    continue
                if margen is not None and precio + sueldo_j > margen:
                    continue
            mejora = j.overall - ovr_flojo
            edad = int(getattr(j, 'edad', 27) or 27)
            puntaje = mejora * 10 - (precio / max(1.0, limite)) * 6 - max(0, edad - 30) * 2 + rng.random() * 4
            mejores.append((puntaje, j, vendedor, precio, tipo_v, div_v))
    mejores.sort(key=lambda m: m[0], reverse=True)
    # la plata no basta: el jugador también decide. Se le pregunta del mejor al peor, hasta que uno diga que sí
    for _p, j, vendedor, precio, tipo_v, div_v in mejores:
        if quiere_ir(j, vendedor, tipo_v, div_v, comprador, tipo_c, div_c, estado):
            return j, vendedor, precio
    return None


def instalar_en_liga(jugador: Any, tipo_c: str, div_c: int = 1) -> None:
    """Al llegar a otro club: vale y cobra lo de su liga nueva (Arabia y la MLS pagan más; al volver, lo normal)."""
    from alpha_football.market import calcular_valor, registrar_region_jugador
    registrar_region_jugador(jugador, tipo_c)
    jugador.valor = calcular_valor(jugador)
    try:
        jugador.salario = _sueldo_en_destino(jugador, tipo_c, div_c)
    except Exception as e_sal:
        logger.debug(f"No se pudo ajustar el sueldo al cambiar de liga: {e_sal}")


def _traspasar(jugador: Any, vendedor: Any, comprador: Any, precio: int, tipo_c: str,
               estado: Optional[dict] = None) -> None:
    comprador.balance -= precio
    vendedor.balance += precio
    vendedor.jugadores.remove(jugador)
    comprador.jugadores.append(jugador)
    instalar_en_liga(jugador, tipo_c, int(getattr(comprador, 'division', 1) or 1))
    if estado is not None:
        ECO.invalidar_masa_ia(estado, vendedor, comprador)
        if ECO.estricta(estado):
            ECO.registrar_salida(estado, vendedor, jugador, precio=precio)
            ECO.registrar_compra_ia(estado, comprador, jugador, precio=precio)
        if getattr(jugador, 'goles_liga', 0):
            from alpha_football.models import ajustar_goles_por_liga
            ajustar_goles_por_liga(jugador, estado, vendedor, comprador)
    jugador.salida_forzada = False      # v4.4.0: ya salió del club que descendió (no se revende)
    jugador.rebaja_pct = 0              # al cambiar de club se borra la rebaja
    jugador.rebaja_motivo = ""
    # Los índices de una alineación guardada ya no valen: la IA vuelve a su mejor once.
    for eq in (vendedor, comprador):
        if getattr(eq, 'alineacion_activa', None) is not None:
            eq.alineacion_activa = None


def _liberar_sobrantes(equipo: Any, estado: Optional[dict] = None) -> None:
    """Deja la plantilla en PLANTILLA_MAX_IA liberando a los peores que no son titulares.
    v0.4.21.0: con `estado`, los liberados van a la bolsa de agentes libres (antes desaparecían)."""
    from alpha_football.formaciones import mejor_once
    while len(equipo.jugadores) > PLANTILLA_MAX_IA:
        titulares = {id(equipo.jugadores[i]) for i in mejor_once(equipo.jugadores, "4-3-3")}
        suplentes = [j for j in equipo.jugadores if id(j) not in titulares
                     and not getattr(j, 'prestamo', None) and not _ultimo_portero(equipo, j)]   # a préstamo: no se toca
        if not suplentes:
            break
        sobrante = min(suplentes, key=lambda j: (j.overall, -int(getattr(j, 'edad', 25) or 25)))
        equipo.jugadores.remove(sobrante)
        if estado is not None:
            ECO.invalidar_masa_ia(estado, equipo)
            if ECO.estricta(estado):
                ECO.registrar_salida(estado, equipo, sobrante, precio=0)
            try:
                from alpha_football.negociacion import liberar, registrar_pase
                liberar(estado, sobrante)
                registrar_pase(estado, sobrante, equipo.nombre, 'Libre', 0, False)
            except Exception as e_lib:
                logger.error(f"No se pudo pasar a {getattr(sobrante, 'nombre', '?')} a la bolsa de libres: {e_lib}")


def _fichar_libre(estado: dict, club: Any, tipo_c: str, div_c: int, rng: random.Random) -> Optional[str]:
    """
    v0.4.21.0: el club se lleva al mejor agente libre que le sirve (solo paga su sueldo): el que mejora a
    su titular más flojo o, si tiene la plantilla corta, uno de su nivel. Respeta las mismas cuentas que un
    fichaje y no toca al que está negociando contigo. Retorna la línea del log (None si no fichó).
    """
    from alpha_football.negociacion import libres_reales, registrar_pase, LIBRES_PASE
    from alpha_football.finanzas import contrato_inicial, salario_mercado
    from alpha_football.market import calcular_valor, registrar_region_jugador
    from alpha_football.voluntad import ganas
    if len(club.jugadores) >= PLANTILLA_MAX_IA:
        return None
    from alpha_football.market import traspasado_en_ventana
    contigo = {(str(a.get('jugador_id')), a.get('jugador'))
               for a in (estado.get('datos_carrera') or {}).get('analisis_contratos', []) if a.get('club_id') is None}
    libres = [j for j in libres_reales(estado) if (str(j.id), j.nombre_completo) not in contigo
              and not traspasado_en_ventana(estado, j)]      # v0.4.26.0: ni al que acabas de fichar el último día
    if not libres:
        return None
    es_est = ECO.estricta(estado)
    if es_est:
        ingresos, gasto, margen, costo_70, limite_70 = ECO.cuentas_ia_estricta(estado, club, tipo_c, div_c)
        if costo_70 > limite_70 or margen <= 0:
            return None
    else:
        ingresos, gasto, margen = cuentas(estado, club, tipo_c, div_c)
    nivel_c = _nivel(club)
    flojo = _puesto_mas_flojo(club, rng)
    corta = len(club.jugadores) < PLANTILLA_COMODA_IA
    sirven = []
    for j in libres:
        if j.overall > nivel_c + TECHO_LIBRE:          # demasiado bueno para este club: espera algo mejor
            continue
        if ganas(j, None, '', 1, club, tipo_c, div_c, estado)[0] <= 0:
            continue
        mejora = flojo is not None and j.posicion == flojo[0] and j.overall >= flojo[1] + MEJORA_MINIMA
        if not mejora and not (corta and j.overall >= nivel_c - TECHO_LIBRE and j.edad < 33):
            continue
        sueldo_j = salario_mercado(j, tipo_c, div_c)
        if es_est:
            if not ECO.puede_comprar_ia(estado, club, tipo_c, div_c, 0, sueldo_j, anios=3, libre=True):
                continue
        elif gasto + sueldo_j > ingresos or sueldo_j > margen:
            continue
        sirven.append(j)
    if not sirven:
        return None
    j = max(sirven, key=lambda x: (x.overall, rng.random()))
    estado['free_agents_list'].remove(j)
    j.fin_de_contrato = False
    registrar_region_jugador(j, tipo_c)
    j.valor = calcular_valor(j)
    j.salario, j.contrato_anios, j.clausula = contrato_inicial(j, tipo=tipo_c, division=div_c)
    if es_est:
        ECO.registrar_compra_ia(estado, club, j, 0, anios=j.contrato_anios, libre=True)
    club.jugadores.append(j)
    ECO.invalidar_masa_ia(estado, club)
    club.alineacion_activa = None
    registrar_pase(estado, j, LIBRES_PASE, club.nombre, 0, False)
    return f"{club.nombre} ficha a {j.nombre_completo} ({puesto_de(j)} {j.overall}), que estaba libre"


@ECO.con_sueldos_ia
def ronda_fichajes_ia(estado: dict, modo: str = 'ventana',
                      rng: Optional[random.Random] = None) -> list[str]:
    """
    Una ronda de fichajes entre los clubes de la IA de las 16 ligas (v3.7.0).
    modo='pretemporada': todos buscan (hasta 2 fichajes; 3 los recién ascendidos) con el 90%
    del presupuesto. modo='ventana': 25% de los clubes (50% en la ventana de inicio; los recién
    ascendidos, 2 intentos), con el 60%.
    Retorna el log de movimientos (también se acumula en estado['mercado_ia_log']).
    """
    azar = rng or random.Random()
    mi_equipo = estado.get('mi_equipo')
    try:
        from alpha_football.market import registrar_regiones
        registrar_regiones(estado)
    except Exception as e_reg:
        logger.error(f"No se pudieron registrar las regiones de los jugadores: {e_reg}")
    equipos = [(eq, tipo, div) for liga, tipo, div in ligas_de_la_partida(estado) for eq in liga.equipos]
    ascendidos = set(estado.get('_recien_ascendidos') or [])
    compradores = [c for c in equipos if c[0] is not mi_equipo]
    azar.shuffle(compradores)
    en_inicio = False              # v0.4.11.0
    try:
        from alpha_football import temporada as _T      # v0.4.13.0: por fecha
        en_inicio = _T.ventana_actual(estado) == 'inicio'
    except Exception as e_v:
        logger.error(f"No se pudo leer la ventana de mercado: {e_v}")
    log = []
    saneo = []
    try:    # v0.4.20.0: antes de comprar, plantillas completas y los que no llegan a fin de año venden
        if modo != 'hora':
            asegurar_minimo_ia(estado)
            resolver_remates(estado, azar)       # v0.4.21.0: sin reloj, los plazos vencen aquí
            saneo = sanear_ia(estado, azar)      # ya quedó en mercado_ia_log
            from alpha_football import rebajas as _REB
            _REB.actualizar_mercado(estado, azar)
    except Exception as e_san:
        logger.error(f"No se pudo sanear a la IA antes de la ronda: {e_san}")
    for comprador, tipo_c, div_c in compradores:
        if int(getattr(comprador, 'sin_fichajes_hasta', 0) or 0) >= int(estado.get('temporada', 1) or 1):
            continue   # v4.6.0: quebró esta temporada
        es_asc = getattr(comprador, 'nombre', '') in ascendidos
        if modo == 'pretemporada':
            intentos, fraccion = (3 if es_asc else 2), 0.9
        else:
            if azar.random() > (PROB_CLUB_HORA if modo == 'hora' else PROB_CLUB_INICIO if en_inicio else PROB_CLUB_VENTANA):
                continue
            intentos, fraccion = (2 if es_asc and en_inicio else 1), FRACCION_VENTANA
        try:    # v0.4.21.0: primero mira la bolsa de agentes libres (gratis); si firma a uno, ya hizo su movimiento
            linea = _fichar_libre(estado, comprador, tipo_c, div_c, azar)
            if linea:
                log.append(linea)
                continue
        except Exception as e_lib:
            logger.error(f"Fichaje de un libre fallido para {getattr(comprador, 'nombre', '?')}: {e_lib}")
        for _ in range(intentos):
            try:
                limite = max(0, int(getattr(comprador, 'balance', 0) or 0)) * fraccion
                if limite <= 0:
                    break
                if ECO.estricta(estado):
                    ingresos, gasto, margen, costo_70, limite_70 = ECO.cuentas_ia_estricta(estado, comprador, tipo_c, div_c)
                    margen_70 = limite_70 - costo_70
                    if margen <= 0 or margen_70 <= 0:
                        break
                    hallado = _buscar_refuerzo(comprador, tipo_c, div_c, equipos, mi_equipo, limite, es_asc, azar, estado,
                                               margen, None, margen_70=margen_70)
                else:
                    ingresos, gasto, margen = cuentas(estado, comprador, tipo_c, div_c)     # v0.4.20.0
                    if margen <= 0 or gasto >= ingresos:
                        break
                    hallado = _buscar_refuerzo(comprador, tipo_c, div_c, equipos, mi_equipo, limite, es_asc, azar, estado,
                                               margen, ingresos - gasto)
                if hallado is None:
                    break
                jugador, vendedor, precio = hallado
                _traspasar(jugador, vendedor, comprador, precio, tipo_c, estado)
                try:  # v2.7.0: historial general de pases
                    from alpha_football.negociacion import registrar_pase
                    registrar_pase(estado, jugador, vendedor.nombre, comprador.nombre, precio, False)
                except Exception as e_hist:
                    logger.error(f"No se pudo registrar el pase de la IA: {e_hist}")
                log.append(f"{comprador.nombre} ficha a {jugador.nombre_completo} ({puesto_de(jugador)} "
                           f"{jugador.overall}) de {vendedor.nombre} por ${precio:,}")
            except Exception as e_fichaje:
                logger.error(f"Fichaje de la IA fallido para {getattr(comprador, 'nombre', '?')}: {e_fichaje}")
                break
        if len(comprador.jugadores) > PLANTILLA_MAX_IA:
            _liberar_sobrantes(comprador, estado)
    if log:
        historial = estado.setdefault('mercado_ia_log', [])
        historial.extend(log)
        del historial[:-60]
        logger.info(f"Mercado IA ({modo}): {len(log)} fichajes.")
    return saneo + log


def vender_salidas_forzadas(estado: dict, rng: Optional[random.Random] = None) -> list[str]:
    """v4.4.0: los clubes de la IA venden a los que pidieron salir tras descender (a clubes de 1ª)."""
    from alpha_football.market import traspasado_en_ventana
    azar = rng or random.Random()
    mi_equipo = estado.get('mi_equipo')
    primeras = [(eq, tipo) for liga, tipo, div in ligas_de_la_partida(estado) if div == 1 for eq in liga.equipos
                if eq is not mi_equipo]
    log = []
    for liga, _tipo, _div in ligas_de_la_partida(estado):
        for vendedor in list(liga.equipos):
            if vendedor is mi_equipo:
                continue
            for j in [x for x in vendedor.jugadores if getattr(x, 'salida_forzada', False)
                      and not getattr(x, 'prestamo', None)     # a préstamo: no se toca
                      and not traspasado_en_ventana(estado, x)
                      and not _ultimo_portero(vendedor, x)]:
                if len(vendedor.jugadores) <= PLANTILLA_MIN_VENDEDOR:
                    break   # no se desarma la plantilla: los que quedan salen en la próxima ventana
                try:
                    from alpha_football.market import calcular_valor
                    valor = int(getattr(j, 'valor', 0) or 0) or calcular_valor(j)
                    cands = [(eq, t) for eq, t in primeras if eq is not vendedor]
                    # primero los que tienen lugar en la plantilla
                    cands = [(eq, t) for eq, t in cands if len(eq.jugadores) < PLANTILLA_MAX_IA] or cands
                    if not cands:
                        continue
                    pueden = [(eq, t) for eq, t in cands if int(getattr(eq, 'balance', 0) or 0) >= valor]
                    if pueden:
                        from alpha_football.voluntad import elegir_destino
                        comprador, tipo_c = elegir_destino(j, vendedor, _tipo, _div, pueden, azar, estado)
                        precio = valor
                    else:
                        comprador, tipo_c = max(cands, key=lambda c: int(getattr(c[0], 'balance', 0) or 0))
                        precio = min(int(valor * 0.8), max(0, int(getattr(comprador, 'balance', 0) or 0)))
                    _traspasar(j, vendedor, comprador, precio, tipo_c, estado)
                    j.salida_forzada = False
                    if len(comprador.jugadores) > PLANTILLA_MAX_IA:
                        _liberar_sobrantes(comprador, estado)
                    try:
                        from alpha_football.negociacion import registrar_pase
                        registrar_pase(estado, j, vendedor.nombre, comprador.nombre, precio, False)
                    except Exception as e_hist:
                        logger.error(f"No se pudo registrar la salida forzada: {e_hist}")
                    log.append(f"{comprador.nombre} ficha a {j.nombre_completo} de {vendedor.nombre} (descenso) por ${precio:,}")
                except Exception as e_sf:
                    logger.error(f"Salida forzada fallida de {getattr(j, 'nombre', '?')}: {e_sf}")
    if log:
        estado.setdefault('mercado_ia_log', []).extend(log)
    return log


# --- v3.1.0: clubes de la IA que pagan la cláusula de un jugador del user ---
PROB_CLAUSULA = 0.10          # por jornada con la ventana abierta
PROB_NEGATIVA = 0.40


def pago_clausulas(estado: dict, rng: Optional[random.Random] = None, prob: float = PROB_CLAUSULA) -> Optional[dict]:
    """Un club de 1ª de la IA paga la cláusula de un jugador del user (el user no puede negarse)."""
    try:
        from alpha_football import correo as C
        from alpha_football.finanzas import quitar_de_plantilla, PLANTILLA_MINIMA, completar_plantilla
        azar = rng or random.Random()
        mi = estado.get('mi_equipo')
        if mi is None or azar.random() > prob or len(mi.jugadores) <= PLANTILLA_MINIMA:
            return None
        compradores = [(eq, tipo) for tipo, liga in (estado.get('primera_division') or {}).items()
                       if liga is not None for eq in liga.equipos if eq is not mi and eq.id != mi.id]
        cands, margenes = [], {}

        def _margen(eq, t):
            if id(eq) not in margenes:
                margenes[id(eq)] = cuentas(estado, eq, t, 1)[2]
            return margenes[id(eq)]
        from alpha_football.market import traspasado_en_ventana
        from alpha_football.market import cambio_reciente, FACTOR_CAMBIO_RECIENTE
        from alpha_football.voluntad import interesados
        for j in mi.jugadores:
            if getattr(j, 'prestamo', None) or traspasado_en_ventana(estado, j):   # a préstamo / recién llegado
                continue
            if cambio_reciente(estado, j) and azar.random() >= FACTOR_CAMBIO_RECIENTE:
                continue      # v0.4.26.0: llegó hace menos de un año: casi nadie paga su cláusula
            c = int(getattr(j, 'clausula', 0) or 0)
            ricos = [(eq, t) for eq, t in compradores if c > 0 and eq.balance >= c
                     and (_margen(eq, t) >= c + _sueldo_en_destino(j, t, 1, estimado=True))
                     and (not ECO.estricta(estado)
                          or ECO.puede_comprar_ia(estado, eq, t, 1, c, _sueldo_en_destino(j, t, 1, estimado=True)))]      # la cláusula y su sueldo
            escucha = {id(eq) for eq in interesados(j, mi, [eq for eq, _t in ricos], estado)}
            ricos = [(eq, t) for eq, t in ricos if id(eq) in escucha]      # tú no puedes negarte; él sí
            if ricos:
                cands.append((j, c, ricos))
        if not cands:
            return None
        j, c, ricos = azar.choices(cands, weights=[jj.overall / max(0.1, cc / 1_000_000) for jj, cc, _ in cands])[0]
        comprador, tipo_c = azar.choices(ricos, weights=[1.5 if eq.ovr_promedio > mi.ovr_promedio else 1.0
                                                         for eq, _ in ricos])[0]
        from alpha_football.voluntad import liga_de, sueldo_liga, texto_sueldo
        tipo_mi, div_mi = liga_de(estado, mi)
        frase_sueldo = texto_sueldo(tipo_c, tipo_mi, 1, div_mi)
        prob_neg = PROB_NEGATIVA * (0.35 if frase_sueldo else 1.0)
        if (j.personalidad != 'mercenario' and j.moral >= 70 and comprador.ovr_promedio < mi.ovr_promedio
                and azar.random() < prob_neg):
            j.moral = min(100, j.moral + 5)
            C.enviar(estado, 'jugador', f"{j.nombre} {j.apellido} rechazó irse a {comprador.nombre}",
                     f"Míster, {comprador.nombre} pagó mi cláusula (${c:,}), pero yo quiero seguir aquí. "
                     "Estoy a gusto en este club y quiero seguir peleando con este grupo.",
                     C.accion('plantilla_screen', "VER PLANTILLA"), jugador=j)
            return {'jugador': j, 'comprador': comprador, 'monto': c, 'rechazo': True}
        from alpha_football.market import registrar_region_jugador
        from alpha_football.negociacion import registrar_pase
        from alpha_football.finanzas import salario_mercado
        comprador.balance -= c
        quitar_de_plantilla(mi, j)
        completar_plantilla(mi, tipo_mi, div_mi)                 # v3.1.0: nunca sin porteros ni por debajo del mínimo
        comprador.jugadores.append(j)
        comprador.alineacion_activa = None
        j.transferible = j.pide_salir = False
        try:  # v4.4.0: se borra la escalada de salida
            from alpha_football.salidas import limpiar as _limpiar_salida
            _limpiar_salida(j)
        except Exception as e_lim:
            logger.error(f"No se pudo limpiar la salida: {e_lim}")
        registrar_region_jugador(j, tipo_c)
        if sueldo_liga(tipo_c, 1) != 1.0:
            j.salario = max(int(getattr(j, 'salario', 0) or 0), salario_mercado(j, tipo_c, 1))
        registrar_pase(estado, j, mi.nombre, comprador.nombre, c, True)
        from alpha_football.contraofertas import acreditar_venta   # v4.4.0: 25% para el club + correo
        extra_sueldo = f"{frase_sueldo[0].upper()}{frase_sueldo[1:]}." if frase_sueldo else ""
        acreditar_venta(estado, j, comprador, c, f"{comprador.nombre} pagó la cláusula de {j.nombre} {j.apellido}",
                        extra=extra_sueldo)
        return {'jugador': j, 'comprador': comprador, 'monto': c, 'rechazo': False}
    except Exception as e:
        logger.error(f"Error en el pago de cláusulas de la IA: {e}")
        return None
