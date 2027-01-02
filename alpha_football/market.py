# -*- coding: utf-8 -*-
"""
Alpha Football v0.4 — MERCADO DE FICHAJES ACTIVO.

Este módulo implementa el mercado activo: bolsa de transferibles, compras/ventas
y la simulación del mercado de pases de los rivales.
Soporta de manera resiliente tanto diccionarios como dataclasses del modelo.
"""

from __future__ import annotations

import logging
import random
import weakref
from typing import Any, Optional
from alpha_football.models import Liga, Equipo, Jugador, OfertaMercado

logger = logging.getLogger(__name__)

# Parámetros del mercado
TAMANO_MERCADO = 12
PLANTILLA_MINIMA = 11
PLANTILLA_MAXIMA = 40   # v2.3 (Fase 5): ampliado a 40 para soportar plantillas de 25 + margen.
RECARGO_COMPRA = 1.10
RETORNO_VENTA = 0.90
# v0.7.1: margen AMPLIO sobre el nivel del club para poder fichar jugadores mejores
# (antes +5, muy estricto). El dinero pasa a ser el límite real para los cracks.
MARGEN_FICHAJE = 15

# Como los valores ahora son realistas (cracks $100M+), se escalan los presupuestos para
# que el mercado siga siendo jugable (clubes grandes pueden fichar; los chicos ahorran).
BUDGET_SCALE = 8


def escalar_presupuestos(liga: Any) -> None:
    """
    Multiplica el presupuesto de cada equipo de la liga para hacerlo compatible con el mercado.
    Aplica una escala de 8 en Europa y una escala menor de 3 en ligas de Latinoamérica para mantener el equilibrio económico.
    Garantiza idempotencia a través de la bandera _presupuesto_escalado.
    """
    try:
        # Detectar el tipo de liga para determinar el factor de escala
        tipo_liga = getattr(liga, "tipo", "")
        from alpha_football.paises import SUDAMERICA   # v3.7.0: uruguay/ecuador también son LatAm
        if tipo_liga in SUDAMERICA:
            factor_escala = 3  # Mantener balanceado con los precios LatAm (0.35)
        else:
            factor_escala = BUDGET_SCALE

        for e in getattr(liga, "equipos", []):
            if not getattr(e, "_presupuesto_escalado", False):
                try:
                    e.balance = int(getattr(e, "balance", 0) * factor_escala)
                    setattr(e, "_presupuesto_escalado", True)
                except Exception as error_individual:
                    logger.error(f"No se pudo escalar el presupuesto del equipo {getattr(e, 'nombre', 'desconocido')}: {error_individual}")
    except Exception as e:
        logger.error(f"Error general al escalar presupuestos de la liga: {e}")

# v0.7: fuerza relativa de cada liga (por tope de OVR). Define qué ligas son "más fuertes"
# para el mercado internacional y las ofertas del exterior.
from alpha_football.paises import FUERZA_LIGA as _FUERZA_PAISES  # noqa: E402
FUERZA_LIGA = {**_FUERZA_PAISES, "libertadores": 82, "champions": 88}


def fuerza_liga(tipo: str) -> int:
    """Devuelve la 'fuerza' (tope OVR) de una liga; 78 por defecto."""
    return FUERZA_LIGA.get(str(tipo or ""), 78)


# --- v0.8.x: Poblado masivo de valor (y potencial) al construir/cargar la liga -----
#
# `Jugador.valor` arranca en 0 y SOLO se recalculaba al jugar, vender o rotar temporada
# → cualquier jugador recién cargado mostraba `Valor $0` en la UI aunque su `calcular_valor`
# diese un número realista. Esto rompía la coherencia de las ofertas del IA
# ("$201M por Nico Billiams · Valor $0"). El helper `asignar_valores_iniciales` se llama
# desde `menu.load_league_teams` y desde `_aplicar_estado_cargado` (carga de save) para
# garantizar que TODO jugador activo tenga un valor coherente desde el turno 0. También
# aprovecha para sembrar `potencial` (techo de OVR), vía `desarrollo.calcular_potencial`.
# Idempotente: reasignar no duplica ni corrompe.

def asignar_valores_iniciales(liga: Any) -> None:
    """
    Puebla `valor` y `potencial` en todos los jugadores de la liga.
    Pensado para invocarse una sola vez por carga de liga / save.
    """
    try:
        # Import perezoso: desarrollo.py también importa market, así evitamos ciclo.
        try:
            from alpha_football.desarrollo import calcular_potencial
        except Exception:
            calcular_potencial = None  # type: ignore
        registrar_region_liga(liga)  # v2.3.7: valorar según la región de SU liga
        for equipo in getattr(liga, "equipos", []) or []:
            for j in getattr(equipo, "jugadores", []) or []:
                try:
                    setattr(j, "valor", calcular_valor(j))
                except Exception as e_v:
                    logger.debug(f"No se pudo calcular valor inicial de {getattr(j, 'nombre', '?')}: {e_v}")
                # Sembrar potencial si todavía no tiene uno (0 = "sin calcular")
                if calcular_potencial is not None and not getattr(j, "potencial", 0):
                    try:
                        ovr = _campo(j, "overall", 50)
                        edad = _campo(j, "edad", 25)
                        # RNG sembrado con el id del jugador → estable entre llamadas
                        rng_id = int(getattr(j, "id", 0)) or 0
                        setattr(j, "potencial", calcular_potencial(ovr, edad, random.Random(rng_id)))
                    except Exception as e_pot:
                        logger.debug(f"No se pudo calcular potencial de {getattr(j, 'nombre', '?')}: {e_pot}")
    except Exception as e:
        logger.error(f"Error en asignar_valores_iniciales: {e}")

# --- Lectura y escritura resiliente de campos ---------------------------------

def _campo(entidad: Any, clave: str, por_defecto: Any) -> Any:
    """Lee una clave del dict o atributo de un objeto tolerando estructuras incompletas."""
    if entidad is None:
        return por_defecto
    try:
        if isinstance(entidad, dict):
            valor = entidad.get(clave, por_defecto)
        else:
            # En models.Equipo el presupuesto es el atributo balance
            if clave == "presupuesto" and hasattr(entidad, "balance"):
                valor = entidad.balance
            else:
                valor = getattr(entidad, clave, por_defecto)
        return por_defecto if valor is None else valor
    except Exception as e:
        logger.warning(f"Error al leer '{clave}' de la entidad: {e}. Usando defecto.")
        return por_defecto

def _escribir_campo(entidad: Any, clave: str, valor: Any) -> None:
    """Escribe un valor en un diccionario o atributo de un objeto."""
    if entidad is None:
        return
    try:
        if isinstance(entidad, dict):
            entidad[clave] = valor
        else:
            if clave == "presupuesto" and hasattr(entidad, "balance"):
                entidad.balance = valor
            else:
                setattr(entidad, clave, valor)
    except Exception as e:
        logger.error(f"Error al escribir '{clave}' en la entidad: {e}")

# --- Helpers de búsqueda y conversión -----------------------------------------

def iterar_equipos(estado: Any):
    """Genera todos los equipos del estado de manera resiliente."""
    ligas = _campo(estado, "ligas", [])
    for liga in ligas:
        equipos = _campo(liga, "equipos", [])
        for equipo in equipos:
            yield equipo

def buscar_equipo(estado: Any, equipo_id: str) -> Optional[Any]:
    """Devuelve el equipo con el id/nombre dado, o None si no existe."""
    for equipo in iterar_equipos(estado):
        nombre = _campo(equipo, "nombre", "")
        identificador = _campo(equipo, "id", "")
        if identificador == equipo_id or nombre == equipo_id or identificador.lower() == equipo_id.lower():
            return equipo
    return None

def _quitar_jugador_de_equipo(equipo: Any, jugador_id: int | str) -> Optional[Any]:
    """Extrae y remueve un jugador de la plantilla de un equipo."""
    try:
        plantilla = _campo(equipo, "jugadores", [])
        for indice, jugador in enumerate(plantilla):
            j_id = _campo(jugador, "id", None)
            if str(j_id) == str(jugador_id):
                return plantilla.pop(indice)
    except Exception as e:
        logger.error(f"Error al quitar jugador {jugador_id} de equipo: {e}")
    return None

# --- Lógica de precios de mercado ---------------------------------------------

ACTIVE_ESTADO: Optional[dict] = None

# v2.3.7: región de cada jugador según la liga de su club (clave = identidad del objeto,
# porque hay `id` de jugador repetidos entre ligas). Antes solo se miraba la liga del
# user: los jugadores de Brasil/Argentina/BetPlay de las ligas de fondo se valoraban
# como europeos (~3x más caros).
from alpha_football.paises import SUDAMERICA as _SUDAMERICA  # noqa: E402
TIPOS_LATAM = _SUDAMERICA + ('libertadores',)   # v3.7.0: del registro de países
_REGION_LATAM: dict = {}
_VIVOS: dict = {}            # {id: referencia débil}: al desaparecer el jugador se borra su región, o la heredaría
                             # el siguiente que ocupe ese sitio en la memoria (con el sueldo y la cláusula al 35 %)


def registrar_region_jugador(jugador: Any, tipo_liga: str) -> None:
    k = id(jugador)
    _REGION_LATAM[k] = tipo_liga in TIPOS_LATAM
    try:
        _VIVOS[k] = weakref.ref(jugador, lambda _r, k=k: (_REGION_LATAM.pop(k, None), _VIVOS.pop(k, None)))
    except TypeError:        # un dict no admite referencias débiles
        pass


def registrar_region_liga(liga: Any) -> None:
    tipo = getattr(liga, 'tipo', '')
    for eq in getattr(liga, 'equipos', []) or []:
        for j in getattr(eq, 'jugadores', []) or []:
            registrar_region_jugador(j, tipo)


def registrar_regiones(estado: dict) -> None:
    """Reconstruye la región de todos los jugadores de las 10 ligas de la partida."""
    _REGION_LATAM.clear()
    _VIVOS.clear()
    ligas = [estado.get('liga')]
    for clave in ('primera_division', 'segunda_division'):
        ligas += list((estado.get(clave) or {}).values())
    for liga in ligas:
        if liga is not None:
            registrar_region_liga(liga)


def es_jugador_latam(jugador: Any) -> bool:
    """Detecta de forma resiliente si un jugador pertenece a un club o pool de Latinoamérica."""
    region = _REGION_LATAM.get(id(jugador))
    if region is not None:
        return region
    try:
        j_id = _campo(jugador, "id", None)
        if j_id is None:
            return False
            
        global ACTIVE_ESTADO
        if ACTIVE_ESTADO and isinstance(ACTIVE_ESTADO, dict):
            # 1. Buscar en la liga activa
            liga = ACTIVE_ESTADO.get('liga')
            if liga:
                es_sud = getattr(liga, "tipo", "") in _SUDAMERICA   # v3.7.0
                for eq in getattr(liga, "equipos", []):
                    for j in getattr(eq, "jugadores", []):
                        if _campo(j, "id", None) == j_id:
                            return es_sud
                            
            # 2. Buscar en todas las ligas cargadas
            ligas = ACTIVE_ESTADO.get('ligas', [])
            for l in ligas:
                try:
                    l_tipo = l.tipo if hasattr(l, "tipo") else l.get("tipo", "")
                    es_sud = l_tipo in _SUDAMERICA   # v3.7.0
                    l_equipos = l.equipos if hasattr(l, "equipos") else l.get("equipos", [])
                    for eq in l_equipos:
                        eq_jugadores = eq.jugadores if hasattr(eq, "jugadores") else eq.get("jugadores", [])
                        for j in eq_jugadores:
                            j_id_cmp = j.id if hasattr(j, "id") else j.get("id")
                            if j_id_cmp == j_id:
                                return es_sud
                except Exception:
                    pass
                    
        # 3. Buscar en el pool de Copa Libertadores
        try:
            from alpha_football.data.internacional import POOL_LIBERTADORES
            for eq in POOL_LIBERTADORES:
                for j in eq.jugadores:
                    if j.id == j_id:
                        return True
        except Exception:
            pass
            
    except Exception as e_latam:
        logger.error(f"Error en es_jugador_latam: {e_latam}")
    return False

# v0.4.26.0: precios regulados. Defensas y porteros valen menos y la caída por edad se acelera desde los 30.
FACTOR_POSICION_VALOR = {'DEF': 0.85, 'POR': 0.75}
CAIDA_EDAD_LINEAL, CAIDA_EDAD_CUADRATICA, PISO_FACTOR_EDAD = 0.08, 0.01, 0.20
# v0.4.27.0: mientras está lesionado un jugador vale menos, según los DÍAS DE BAJA QUE LE QUEDAN (al sanar vuelve a
# su valor). Tramos (días restantes, descuento) con interpolación lineal entre ellos: pocos días casi no pesan, unas
# semanas moderado, meses fuerte; con más de 180 días queda el último descuento (piso de valor: ×0.55).
DESCUENTO_LESION_TRAMOS = ((0, 0.00), (7, 0.03), (28, 0.12), (90, 0.30), (180, 0.45))
VALOR_MINIMO = 50_000


def descuento_por_lesion(dias) -> float:
    """Fracción (0-0.45) que pierde el valor de un jugador al que le quedan `dias` días de lesión (0 = sano)."""
    try:
        d = int(dias or 0)
    except (TypeError, ValueError):
        return 0.0
    if d <= 0:
        return 0.0
    previo = DESCUENTO_LESION_TRAMOS[0]
    for tramo in DESCUENTO_LESION_TRAMOS[1:]:
        if d <= tramo[0]:
            return previo[1] + (d - previo[0]) / (tramo[0] - previo[0]) * (tramo[1] - previo[1])
        previo = tramo
    return DESCUENTO_LESION_TRAMOS[-1][1]


def factor_valor_lesion(dias) -> float:
    """Multiplicador del valor por la lesión: 1.0 sano, bajando con los días que faltan (ver DESCUENTO_LESION_TRAMOS)."""
    return 1.0 - descuento_por_lesion(dias)


def calcular_valor(jugador: Any, con_lesion: bool = True) -> int:
    """
    Valor de mercado realista (anclado a la vida real): limitado a un máximo inicial
    de $220M (en OVR 93). A partir de OVR 93, crece de forma equivalente/lineal
    pero no de forma descabellada. En LatAm se aplica un factor corrector de reducción (0.35)
    para ajustarse a su realidad de mercado.
    v0.4.26.0: × FACTOR_POSICION_VALOR (defensas ×0.85, porteros ×0.75) y veteranos más baratos.
    v0.4.27.0: × factor_valor_lesion(lesion_dias) mientras está lesionado (más días de baja, menos vale);
    `con_lesion=False` da el valor "sano" (la base de sueldos y cláusulas: un lesionado no renueva más barato).
    """
    try:
        overall = _campo(jugador, "overall", 50)
        edad = _campo(jugador, "edad", 27)

        # Base con OVR <= 93 cap en 220M
        if overall <= 93:
            # rate = 1.13328 (da 220M a OVR 93 con base 1M)
            valor_base = 1_000_000 * (1.13328 ** (max(1, overall) - 50))
        else:
            # Crecimiento lineal/moderado para OVR > 93
            valor_base = 180_000_000 + (overall - 93) * 15_000_000

        # Reducción en Latinoamérica
        if es_jugador_latam(jugador):
            valor_base = valor_base * 0.35

        # Factor de edad
        if edad < 23:
            factor_edad = 1.10
        elif edad <= 29:
            factor_edad = 1.0
        else:
            anios = edad - 29     # v0.4.26.0: antes 1 − 0.06/año; ahora se acelera (30: 0.91, 32: 0.67, 34: 0.35, 35+: 0.20)
            factor_edad = max(PISO_FACTOR_EDAD, 1.0 - CAIDA_EDAD_LINEAL * anios - CAIDA_EDAD_CUADRATICA * anios * anios)

        factor_pos = FACTOR_POSICION_VALOR.get(str(_campo(jugador, "posicion", "") or ""), 1.0)
        factor_lesion = factor_valor_lesion(_campo(jugador, "lesion_dias", 0)) if con_lesion else 1.0
        return max(VALOR_MINIMO, int(valor_base * factor_edad * factor_pos * factor_lesion))
    except Exception as e:
        logger.error(f"Error al calcular valor del jugador: {e}. Usando valor por defecto resiliente.")
        try:
            ovr = _campo(jugador, "overall", 50)
            return max(50_000, int(ovr * ovr * 1000))
        except Exception:
            return 50000


def sincronizar_valor_lesionados(estado: dict) -> int:
    """v0.4.27.0 (lo llama dias.revisar_dia cada día): `Jugador.valor` es un valor guardado que solo se recalcula
    al jugar, así que el que se lesiona (o sana) fuera de un partido seguiría con el valor viejo en los precios.
    Cada día, el lesionado vale su valor sano × factor_valor_lesion(días que le quedan): el descuento se afloja a
    medida que pasan los días, y al sanar vuelve al valor normal. El valor sano de cada lesionado se calcula una
    sola vez (al lesionarse) y se recuerda en datos_carrera['valor_lesion'] = {clave: valor_sano}; así el barrido
    diario no repite el cálculo caro. Tolerante: una lista vieja o sin datos recalcula el sano una vez.
    Devuelve cuántos jugadores cambiaron de valor."""
    try:
        from alpha_football.finanzas import _todos_los_equipos
        dc = estado.setdefault('datos_carrera', {})
        previo = dc.get('valor_lesion')
        marcados = previo if isinstance(previo, dict) else {k: None for k in (previo or []) if isinstance(k, str)}
        jugadores = [j for eq in _todos_los_equipos(estado) for j in getattr(eq, 'jugadores', []) or []]
        jugadores += list(estado.get('free_agents_list') or [])
        lesionados_hoy, recalculados = {}, 0
        for j in jugadores:
            dias = int(getattr(j, 'lesion_dias', 0) or 0)
            if dias <= 0 and not marcados:
                continue
            clave = f"{getattr(j, 'id', 0)}|{getattr(j, 'nombre', '')} {getattr(j, 'apellido', '')}"
            if dias > 0:
                sano = marcados.get(clave) or int(calcular_valor(j, con_lesion=False))
                lesionados_hoy[clave] = int(sano)
                nuevo = max(VALOR_MINIMO, int(sano * factor_valor_lesion(dias)))
                if int(getattr(j, 'valor', 0) or 0) != nuevo:
                    j.valor = nuevo
                    recalculados += 1
            elif clave in marcados:         # sanó: vuelve a su valor normal
                j.valor = int(calcular_valor(j))
                recalculados += 1
        dc['valor_lesion'] = lesionados_hoy
        return recalculados
    except Exception as e:
        logger.error(f"No se pudo sincronizar el valor de los lesionados: {e}")
        return 0

DESCUENTO_ULTIMO_ANIO = 0.75

PASO_CIFRA_CERRADA = 10_000      # v0.4.18.0: unidades, decenas, centenas y unidad de mil en cero


def cifra_cerrada(monto: Any, abajo: bool = False) -> int:
    """v0.4.18.0: redondea un monto a múltiplo de 10.000. Un monto positivo no baja de 10.000
    (salvo con `abajo=True`, que nunca sube: para lo que topa el balance del comprador)."""
    try:
        monto = int(monto or 0)
    except (TypeError, ValueError) as e:
        logger.error(f"Monto inválido al cerrar la cifra ({monto!r}): {e}")
        return 0
    if monto <= 0:
        return 0
    if abajo:
        return monto // PASO_CIFRA_CERRADA * PASO_CIFRA_CERRADA
    return max(PASO_CIFRA_CERRADA, (monto + PASO_CIFRA_CERRADA // 2) // PASO_CIFRA_CERRADA * PASO_CIFRA_CERRADA)



def factor_contrato(jugador: Any) -> float:
    """v3.5.0: en el último año de contrato el jugador vale 25% menos (la cláusula no cambia)."""
    try:
        return DESCUENTO_ULTIMO_ANIO if int(getattr(jugador, 'contrato_anios', 0) or 0) == 1 else 1.0
    except Exception:
        return 1.0


def precio_compra(jugador: Any) -> int:
    """Precio de fichaje (valor + recargo)."""
    valor = _campo(jugador, "valor", 0) or calcular_valor(jugador)
    return int(valor * RECARGO_COMPRA)

def precio_venta(jugador: Any) -> int:
    """Precio que recibe el vendedor."""
    valor = _campo(jugador, "valor", 0) or calcular_valor(jugador)
    return int(valor * RETORNO_VENTA)

def calcular_precio(jugador: Any) -> int:
    """Exposición pública de precio de compra para compatibilidad."""
    return precio_compra(jugador)

# --- Generación y renovación del mercado --------------------------------------

def generar_mercado(estado: Any, cantidad: int = TAMANO_MERCADO,
                    rng: Optional[random.Random] = None) -> list[Any]:
    """Construye y guarda la bolsa de transferibles vigente en el estado."""
    azar = rng or random.Random()
    candidatos = []
    
    mi_equipo_id = _campo(estado, "equipo_usuario_id", _campo(estado, "equipo_usuario", None))

    for equipo in iterar_equipos(estado):
        eq_id = _campo(equipo, "id", _campo(equipo, "nombre", ""))
        # El equipo del usuario no vende de manera automática
        if eq_id == mi_equipo_id:
            continue

        plantilla = _campo(equipo, "jugadores", [])
        excedente = len(plantilla) - PLANTILLA_MINIMA
        if excedente <= 0:
            continue

        # Ordenar de menor a mayor overall para liberar los más flojos
        ordenados = sorted(plantilla, key=lambda j: _campo(j, "overall", 50))
        candidatos.extend(ordenados[:excedente])

    # Agentes libres del estado (si existen)
    libres = _campo(estado, "agentes_libres", [])
    candidatos.extend(libres)

    vistos = set()
    unicos = []
    for jugador in candidatos:
        j_id = _campo(jugador, "id", None)
        if j_id is None or j_id in vistos:
            continue
        vistos.add(j_id)
        # Recalcular e inyectar valor
        val = calcular_valor(jugador)
        _escribir_campo(jugador, "valor", val)
        unicos.append(jugador)

    azar.shuffle(unicos)
    mercado = unicos[:max(0, cantidad)]
    _escribir_campo(estado, "mercado", mercado)
    
    logger.info(f"Mercado generado con {len(mercado)} jugadores.")
    return mercado

# --- Operaciones de Fichajes --------------------------------------------------

class ErrorMercado(Exception):
    """Excepción para violaciones de reglas de negocio en el mercado."""

def fichar_jugador(estado: Any, equipo_id: str, jugador_id: int | str) -> Any:
    """Ficha un jugador de la bolsa de mercado para un equipo."""
    equipo = buscar_equipo(estado, equipo_id)
    if equipo is None:
        raise ErrorMercado(f"Equipo inexistente: {equipo_id}")

    mercado = _campo(estado, "mercado", [])
    jugador = next(
        (j for j in mercado if str(_campo(j, "id", None)) == str(jugador_id)), None
    )
    if jugador is None:
        raise ErrorMercado(f"Jugador no está en el mercado: {jugador_id}")

    costo = precio_compra(jugador)
    presupuesto = _campo(equipo, "presupuesto", 0)
    if costo > presupuesto:
        raise ErrorMercado(f"Presupuesto insuficiente: cuesta {costo}, hay {presupuesto}")

    # Transacción
    _escribir_campo(equipo, "presupuesto", presupuesto - costo)
    _escribir_campo(jugador, "equipo_id", equipo_id)
    
    plantilla = _campo(equipo, "jugadores", [])
    plantilla.append(jugador)
    _escribir_campo(equipo, "jugadores", plantilla)

    # Remover del mercado
    nuevas_ofertas = [j for j in mercado if str(_campo(j, "id", None)) != str(jugador_id)]
    _escribir_campo(estado, "mercado", nuevas_ofertas)

    logger.info(f"Fichaje exitoso: {str(_campo(jugador, 'nombre_completo', jugador_id))} al {equipo_id}")
    return jugador

def vender_jugador(estado: Any, equipo_id: str, jugador_id: int | str) -> int:
    """Vende un jugador enviándolo al mercado y sumando balance."""
    equipo = buscar_equipo(estado, equipo_id)
    if equipo is None:
        raise ErrorMercado(f"Equipo inexistente: {equipo_id}")

    plantilla = _campo(equipo, "jugadores", [])
    if len(plantilla) <= PLANTILLA_MINIMA:
        raise ErrorMercado(f"No se puede vender: plantilla mínima es {PLANTILLA_MINIMA}")

    jugador = _quitar_jugador_de_equipo(equipo, jugador_id)
    if jugador is None:
        raise ErrorMercado(f"El equipo no tiene al jugador: {jugador_id}")

    ingreso = precio_venta(jugador)
    presupuesto = _campo(equipo, "presupuesto", 0)
    
    _escribir_campo(equipo, "presupuesto", presupuesto + ingreso)
    _escribir_campo(jugador, "equipo_id", None)
    
    val = calcular_valor(jugador)
    _escribir_campo(jugador, "valor", val)

    # Añadir a mercado
    mercado = _campo(estado, "mercado", [])
    mercado.append(jugador)
    _escribir_campo(estado, "mercado", mercado)

    logger.info(f"Venta exitosa: {str(_campo(jugador, 'nombre_completo', jugador_id))} por {ingreso}")
    return ingreso

# --- Simulación de IA y Fichajes entre Rivales --------------------------------

def simular_movimientos_ia(estado: Any, rng: Optional[random.Random] = None) -> list[str]:
    """Simula los movimientos automáticos de los equipos controlados por la IA."""
    azar = rng or random.Random()
    movimientos = []
    mi_equipo_id = _campo(estado, "equipo_usuario_id", _campo(estado, "equipo_usuario", None))

    for equipo in list(iterar_equipos(estado)):
        eq_id = _campo(equipo, "id", _campo(equipo, "nombre", ""))
        if eq_id == mi_equipo_id:
            continue

        prestigio = int(_campo(equipo, "estrellas", 3.0) * 20.0) # Escala prestigio
        probabilidad = 0.15 + (prestigio / 300.0)
        
        if azar.random() > probabilidad:
            continue

        plantilla = _campo(equipo, "jugadores", [])
        try:
            if len(plantilla) > PLANTILLA_MAXIMA and plantilla:
                peor = min(plantilla, key=lambda j: _campo(j, "overall", 50))
                ingreso = vender_jugador(estado, eq_id, _campo(peor, "id", ""))
                movimientos.append(f"{_campo(equipo, 'nombre', eq_id)} vendió a {_campo(peor, 'nombre_completo', '?')} (+${ingreso:,})")
                continue

            # Buscar mejor objetivo asequible
            objetivo = _mejor_objetivo_asequible(estado, equipo, azar)
            if objetivo is not None:
                costo = precio_compra(objetivo)
                fichar_jugador(estado, eq_id, _campo(objetivo, "id", ""))
                movimientos.append(f"{_campo(equipo, 'nombre', eq_id)} fichó a {_campo(objetivo, 'nombre_completo', '?')} (-${costo:,})")
        except Exception as e:
            logger.debug(f"Movimiento IA omitido para {eq_id}: {e}")

    return movimientos

def _mejor_objetivo_asequible(estado: Any, equipo: Any, azar: random.Random) -> Optional[Any]:
    presupuesto = _campo(equipo, "presupuesto", 0)
    asequibles = [
        j for j in _campo(estado, "mercado", [])
        if precio_compra(j) <= presupuesto
    ]
    if not asequibles:
        return None

    if azar.random() < 0.25:
        return azar.choice(asequibles)
    return max(asequibles, key=lambda j: _campo(j, "overall", 50))

# --- Nuevas funciones del contrato de datos ----------------------------------

def simular_mercado_rivales(liga: Liga, jornada: int) -> list[str]:
    """
    Cada jornada, 30% prob de que 2-3 clubes rivales hagan fichajes
    ENTRE SÍ (el de más balance compra al mejor de un rival con déficit).
    Retorna las descripciones del log.
    """
    try:
        if random.random() > 0.30:
            return []
            
        transacciones = []
        equipos_ia = [e for e in liga.equipos if not getattr(e, "es_usuario", False)]
        if len(equipos_ia) < 2:
            return []
            
        num_fichajes = random.randint(2, 3)
        for _ in range(num_fichajes):
            comprador = max(equipos_ia, key=lambda e: e.balance)
            vendedores = [e for e in equipos_ia if e != comprador and e.balance < comprador.balance and len(e.jugadores) > 11]
            if not vendedores:
                break
                
            vendedor = random.choice(vendedores)
            if not vendedor.jugadores:
                continue
                
            mejor_jugador = max(vendedor.jugadores, key=lambda j: j.overall)
            precio = precio_compra(mejor_jugador)
            
            if comprador.balance >= precio:
                comprador.balance -= precio
                vendedor.balance += precio
                
                vendedor.jugadores.remove(mejor_jugador)
                comprador.jugadores.append(mejor_jugador)
                
                transacciones.append(
                    f"{comprador.nombre} fichó a {mejor_jugador.nombre_completo} de {vendedor.nombre} por ${precio:,}"
                )
        return transacciones
    except Exception as e:
        logger.error(f"Error al simular mercado de rivales: {e}")
        return []

def mercado_de_pases(mi_equipo: Equipo, liga: Liga) -> None:
    """Ventana de transferencias. En Pygame la UI se maneja por separado."""
    pass


# --- Fase 4: Ofertas recibidas por jugadores del usuario (IA compradora) -------

PROB_OFERTA_POR_JORNADA = 0.15  # 15% por jornada con mercado abierto
# v2.6.0: con transferibles la IA oferta mucho más y casi siempre por ellos.
PROB_OFERTA_CON_TRANSFERIBLES = 0.90      # v0.4.26.0: el doble de ofertas por tus transferibles (antes 0.45)
PROB_OFERTA_POR_TRANSFERIBLE = 0.75


DURACION_VENTANA = 3     # jornadas que dura cada ventana (≈ 1 mes en una liga de 22)


def ventanas_mercado(num_jornadas: int) -> list:
    """[(primera, última, nombre)] de las ventanas de la temporada: inicio (1-3) e invierno a mitad
    de temporada (J n/2 a n/2+2). El invierno se omite si no entra. v0.4.11.0: sin ventana de cierre."""
    n = max(1, int(num_jornadas or 22))
    d = DURACION_VENTANA
    ventanas = [(1, min(d, n), 'inicio')]
    medio = n // 2
    if medio > d + 1 and medio + d - 1 < n - d:
        ventanas.append((medio, medio + d - 1, 'invierno'))
    return ventanas


def _con_fechas(estado) -> bool:
    """v0.4.13.0: con una partida que ya tiene liga las ventanas se deciden por fecha (temporada.py)."""
    return isinstance(estado, dict) and estado.get('liga') is not None and estado.get('mi_equipo') is not None


def ventana_actual(jornada: int, num_jornadas: int, estado: Any = None) -> Optional[tuple]:
    """La ventana abierta en esa jornada (primera, última, nombre) o None. Con `estado`, por fecha."""
    if _con_fechas(estado):
        from alpha_football import temporada as T
        nombre = T.ventana_actual(estado)
        if nombre is None:
            return None
        primera, ultima = T.ventana_jornadas(estado, nombre)
        return (primera, ultima, nombre)
    return next((v for v in ventanas_mercado(num_jornadas) if v[0] <= int(jornada) <= v[1]), None)


def proxima_apertura(jornada: int, num_jornadas: int, estado: Any = None) -> int:
    """Jornada en que abre la próxima ventana (1 = la de inicio de la temporada siguiente). Con `estado`, por fecha."""
    if _con_fechas(estado):
        from alpha_football import temporada as T
        a = T.proxima_apertura(estado)
        return 1 if a > T.fin(estado) else T.jornada_de(estado, a)
    return next((v[0] for v in ventanas_mercado(num_jornadas) if v[0] > int(jornada)), 1)


def clave_ventana_traspaso(temporada: int, jornada: int, num_jornadas: int, estado: Any = None) -> str:
    """Ventana de traspasos en curso ('<T>-verano' = inicio, '<T>-invierno'). '' con el mercado cerrado."""
    v = ventana_actual(jornada, num_jornadas, estado)
    if v is None:
        return ''
    return f"{int(temporada)}-{'invierno' if v[2] == 'invierno' else 'verano'}"


def traspasado_en_ventana(estado: Any, jugador: Any, de_hoy: Optional[dict] = None) -> bool:
    """True si el jugador ya cambió de club en la ventana abierta (no se lo puede volver a traspasar). `de_hoy`: un dict
    vacío que se reutiliza al revisar a muchos el mismo día, para mirar el calendario una sola vez."""
    try:
        marca = getattr(jugador, 'ventana_traspaso', '') or ''
        if not marca or not isinstance(estado, dict):
            return False
        de_hoy = {} if de_hoy is None else de_hoy
        if 'ventana' not in de_hoy:
            liga = estado.get('liga')
            de_hoy['ventana'] = clave_ventana_traspaso(int(estado.get('temporada', 1) or 1),
                                                       int(getattr(liga, 'jornada_actual', 1) or 1),
                                                       int(getattr(liga, 'num_jornadas', 22) or 22), estado)
        return marca == de_hoy['ventana']
    except Exception as e:
        logger.error(f"No se pudo revisar la ventana de traspaso: {e}")
        return False


# v0.4.26.0: quien cambió de club hace menos de un año se vuelve a mover con 1/5 de la probabilidad, y los
# 3 mejores de un club de la IA salen con 0.35 de la probabilidad (siguen pudiendo irse: se baja, no se anula)
DIAS_CAMBIO_RECIENTE = 365
FACTOR_CAMBIO_RECIENTE = 0.2
FACTOR_FIGURA_IA = 0.35


def cambio_reciente(estado: Any, jugador: Any, de_hoy: Optional[dict] = None) -> bool:
    """v0.4.26.0: ¿el jugador cambió de club en los últimos 12 meses? negociacion.registrar_pase anota la fecha en
    datos_carrera['ultimo_pase']; una partida vieja, sin esa nota, usa la marca de la ventana en que se movió
    (cada ventana es medio año: la misma o la anterior cuentan). `de_hoy`: como en traspasado_en_ventana."""
    try:
        if not isinstance(estado, dict):
            return False
        nombre = getattr(jugador, 'nombre_completo', None)
        fecha = ((estado.get('datos_carrera') or {}).get('ultimo_pase') or {}).get(nombre) if nombre else None
        if fecha:
            from datetime import date
            from alpha_football.correo import _hoy_iso
            de_hoy = {} if de_hoy is None else de_hoy
            if 'hoy' not in de_hoy:
                de_hoy['hoy'] = _hoy_iso(estado)
            hoy = de_hoy['hoy']
            if hoy:
                return (date.fromisoformat(hoy) - date.fromisoformat(str(fecha))).days < DIAS_CAMBIO_RECIENTE
        marca = str(getattr(jugador, 'ventana_traspaso', '') or '')
        if '-' not in marca or estado.get('liga') is None:
            return False
        from alpha_football import temporada as T
        t_marca, nombre_v = marca.split('-', 1)
        marcada = int(t_marca) * 2 + (1 if nombre_v == 'invierno' else 0)
        ahora = int(estado.get('temporada', 1) or 1) * 2 + (1 if T.segunda_mitad(estado) else 0)
        return ahora - marcada <= 1
    except Exception as e:
        logger.error(f"No se pudo saber si el jugador cambió de club hace poco: {e}")
        return False


def ventana_mercado_abierta(jornada: int, num_jornadas: int, estado: Any = None) -> bool:
    """El mercado está abierto en las jornadas 1-3 y en el invierno (mitad de temporada). v0.4.13.0:
    con `estado`, abierto en los días de las ventanas (temporada.py), no en las jornadas."""
    try:
        return ventana_actual(jornada, num_jornadas, estado) is not None
    except Exception:
        return False


def generar_ofertas_recibidas(
    estado: Any,
    jornada: int,
    num_jornadas: int,
    rng: Optional[random.Random] = None,
    prob: float = PROB_OFERTA_POR_JORNADA,
) -> list:
    """
    Con mercado abierto, 'prob' (15% por defecto) de que la IA oferte por un jugador
    nuestro. monto = valor_jugador * Random(0.95, 1.5). La oferta se anexa a
    estado.mercado_ofertas (lista de OfertaMercado) y también se devuelve.
    """
    azar = rng or random.Random()
    nuevas: list = []
    try:
        if not ventana_mercado_abierta(jornada, num_jornadas, estado):
            return []
        if azar.random() > prob:
            return []

        mi_equipo_id = _campo(estado, "equipo_usuario_id", _campo(estado, "equipo_usuario", None))
        mi_equipo = buscar_equipo(estado, mi_equipo_id) if mi_equipo_id else None
        if mi_equipo is None:
            return []

        plantilla = _campo(mi_equipo, "jugadores", [])
        if len(plantilla) <= PLANTILLA_MINIMA:
            return []  # no ofertan si nos dejarían bajo la plantilla mínima

        objetivo = azar.choice(plantilla)
        valor = _campo(objetivo, "valor", 0) or calcular_valor(objetivo)
        monto = cifra_cerrada(valor * azar.uniform(0.95, 1.5))      # v0.4.18.0: cifra cerrada
        if isinstance(estado, dict):
            from alpha_football import rebajas as _REB
            f_caja, _m = _REB.factor_oferta_user(estado, objetivo)
            if f_caja < 1.0:
                monto = max(50_000, cifra_cerrada(monto * f_caja))

        # Oferente: un rival (IA) al azar con balance suficiente; si ninguno, el de más balance.
        rivales = [
            e for e in iterar_equipos(estado)
            if _campo(e, "id", "") != mi_equipo_id
        ]
        if not rivales:
            return []
        candidatos = [e for e in rivales if _campo(e, "presupuesto", 0) >= monto]
        oferente = azar.choice(candidatos) if candidatos else max(rivales, key=lambda e: _campo(e, "presupuesto", 0))

        oferta = OfertaMercado(
            jugador_id=int(_campo(objetivo, "id", 0)),
            equipo_origen_id=str(_campo(mi_equipo, "id", mi_equipo_id)),
            equipo_destino_id=str(_campo(oferente, "id", "")),
            monto=monto,
        )
        ofertas = _campo(estado, "mercado_ofertas", [])
        ofertas.append(oferta)
        _escribir_campo(estado, "mercado_ofertas", ofertas)
        nuevas.append(oferta)
        logger.info(f"Oferta recibida: {_campo(oferente,'nombre','IA')} ofrece ${monto:,} por {_campo(objetivo,'nombre_completo','?')}")
    except Exception as e:
        logger.error(f"Error al generar ofertas recibidas: {e}")
    return nuevas


def prob_oferta_ia(mi_equipo: Any, prob: Optional[float] = None) -> float:
    """v0.4.12.0: probabilidad de que la IA oferte esta jornada, la misma que usa crear_oferta_ui
    (más alta si tienes transferibles o jugadores que piden salir)."""
    base = PROB_OFERTA_POR_JORNADA if prob is None else prob
    propios = [j for j in getattr(mi_equipo, "jugadores", []) or [] if not getattr(j, "prestamo", None)]
    hay = any(getattr(j, "transferible", False) or getattr(j, "pide_salir", False) for j in propios)
    return max(base, PROB_OFERTA_CON_TRANSFERIBLES) if hay else base


def crear_oferta_ui(mi_equipo: Any, rivales: list, jornada: int, num_jornadas: int,
                    rng: Optional[random.Random] = None, prob: float = PROB_OFERTA_POR_JORNADA,
                    estado: Any = None) -> Optional[dict]:
    """
    Variante para la UI en runtime (trabaja con OBJETOS directos, no con el modelo persistido).
    Con mercado abierto, 'prob' de que un rival oferte por un jugador nuestro.
    Devuelve un dict {jugador, comprador, monto} o None. La UI lo guarda en
    estado['ofertas_recibidas'] y lo procesa con los mismos objetos.
    """
    azar = rng or random.Random()
    try:
        if not ventana_mercado_abierta(jornada, num_jornadas, estado):
            return None
        # a préstamo o recién llegado en esta ventana: no reciben ofertas de traspaso
        propios = [j for j in getattr(mi_equipo, "jugadores", []) or []
                   if not getattr(j, "prestamo", None)
                   and not (isinstance(estado, dict) and traspasado_en_ventana(estado, j))]
        transferibles = [j for j in propios
                         if getattr(j, "transferible", False) or getattr(j, "pide_salir", False)]   # v3.1.0
        from alpha_football import club_propio as CPR      # el laboratorio vende más y mejor
        prob *= CPR.factor_ofertas(estado)
        if azar.random() > (max(prob, PROB_OFERTA_CON_TRANSFERIBLES) if transferibles else prob):
            return None
        if not mi_equipo or len(getattr(mi_equipo, "jugadores", [])) <= PLANTILLA_MINIMA:
            return None
            
        # Variedad de ofertas: evitar jugadores recientemente ofertados
        recent_ids = []
        global ACTIVE_ESTADO
        if ACTIVE_ESTADO and isinstance(ACTIVE_ESTADO, dict):
            recent_ids = ACTIVE_ESTADO.setdefault('recent_offers_player_ids', [])
        candidatos = [j for j in propios if j.id not in recent_ids]
        if not candidatos:
            if isinstance(recent_ids, list):
                recent_ids.clear()
            candidatos = list(propios)
        if not candidatos:
            return None
        objetivo = azar.choice(candidatos)
        if transferibles and azar.random() < PROB_OFERTA_POR_TRANSFERIBLE:
            objetivo = azar.choice(transferibles)
        elif cambio_reciente(estado, objetivo) and azar.random() >= FACTOR_CAMBIO_RECIENTE:
            # v0.4.26.0: el que llegó hace menos de un año atrae pocas ofertas (se sortea otro, si lo hay)
            otros = [j for j in candidatos if not cambio_reciente(estado, j)]
            if otros:
                objetivo = azar.choice(otros)
        if isinstance(recent_ids, list):
            recent_ids.append(objetivo.id)
            if len(recent_ids) > 4:
                recent_ids.pop(0)

        valor = getattr(objetivo, "valor", 0) or calcular_valor(objetivo)
        # Coherencia: persistir el valor calculado en el propio jugador para que la
        # tarjeta de oferta muestre el mismo valor base que el monto (sin "Valor $0").
        try:
            setattr(objetivo, "valor", valor)
        except Exception:
            pass
        monto = cifra_cerrada(valor * azar.uniform(0.95, 1.5) * factor_contrato(objetivo)    # v3.5.0; v0.4.18.0: cifra cerrada
                              * CPR.factor_venta(estado, objetivo))
        from alpha_football.data.clasicos import es_clasico    # v3.5.0: el clásico solo paga cláusula
        if getattr(objetivo, 'moral', 70) >= 40:
            rivales = [r for r in rivales if not es_clasico(r, mi_equipo)]
        if isinstance(estado, dict):       # solo ofertan clubes a los que él se iría
            from alpha_football.voluntad import interesados
            rivales = interesados(objetivo, mi_equipo, rivales, estado)
        rivales_ok = [r for r in rivales if getattr(r, "balance", 0) >= monto] or list(rivales)
        if not rivales_ok:
            return None
        comprador = azar.choice(rivales_ok)
        of = {"jugador": objetivo, "comprador": comprador, "monto": monto}
        if isinstance(estado, dict):
            from alpha_football import rebajas as _REB
            _REB.aplicar_oferta_user(estado, of)
        return of
    except Exception as e:
        logger.error(f"Error al crear oferta de la IA (UI): {e}")
        return None


def aceptar_oferta(estado: Any, oferta: OfertaMercado) -> int:
    """Acepta una oferta recibida: traspasa el jugador al oferente y suma el monto a nuestro balance."""
    mi_equipo = buscar_equipo(estado, oferta.equipo_origen_id)
    comprador = buscar_equipo(estado, oferta.equipo_destino_id)
    if mi_equipo is None or comprador is None:
        raise ErrorMercado("Equipos de la oferta inexistentes")

    jugador = _quitar_jugador_de_equipo(mi_equipo, oferta.jugador_id)
    if jugador is None:
        raise ErrorMercado(f"El jugador {oferta.jugador_id} ya no está en la plantilla")

    _escribir_campo(mi_equipo, "presupuesto", _campo(mi_equipo, "presupuesto", 0) + oferta.monto)
    saldo_comprador = _campo(comprador, "presupuesto", 0)
    _escribir_campo(comprador, "presupuesto", max(0, saldo_comprador - oferta.monto))
    plantilla_comprador = _campo(comprador, "jugadores", [])
    plantilla_comprador.append(jugador)
    _escribir_campo(comprador, "jugadores", plantilla_comprador)

    oferta.aceptada = True
    _retirar_oferta(estado, oferta)
    logger.info(f"Oferta aceptada: {_campo(jugador,'nombre_completo','?')} -> {_campo(comprador,'nombre','?')} por ${oferta.monto:,}")
    return oferta.monto


def rechazar_oferta(estado: Any, oferta: OfertaMercado) -> None:
    """Rechaza (descarta) una oferta recibida."""
    oferta.aceptada = False
    _retirar_oferta(estado, oferta)


def _retirar_oferta(estado: Any, oferta: OfertaMercado) -> None:
    """Quita una oferta de la bandeja estado.mercado_ofertas."""
    ofertas = _campo(estado, "mercado_ofertas", [])
    restantes = [
        o for o in ofertas
        if not (getattr(o, "jugador_id", None) == oferta.jugador_id
                and getattr(o, "equipo_destino_id", None) == oferta.equipo_destino_id)
    ]
    _escribir_campo(estado, "mercado_ofertas", restantes)


# --- v0.7: factibilidad de fichaje (nivel del club) y mercado internacional --------

def nivel_club(equipo: Any) -> int:
    """Nivel del club = promedio de OVR de su mejor XI (referencia para fichar)."""
    js = _campo(equipo, "jugadores", [])
    try:
        medias = [j.overall for j in js]          # el mercado de la IA pregunta esto cientos de miles de veces
    except AttributeError:
        medias = [_campo(j, "overall", 50) for j in js]
    if not medias:
        return 50
    medias.sort(reverse=True)
    medias = medias[:11]
    return sum(medias) // len(medias)


def puede_fichar(equipo: Any, jugador: Any, precio: Optional[int] = None,
                 estado: Optional[dict] = None, salario: Optional[int] = None,
                 anios: Optional[int] = None) -> tuple[bool, str]:
    """
    Reglas para que el usuario pueda fichar a un jugador:
    - plantilla < 32 (si no, vender primero),
    - OVR del jugador <= nivel del club + MARGEN_FICHAJE,
    - presupuesto suficiente (en economía estricta incluye comisión de agente, bloqueo por rojo y regla del 70 %).
    Devuelve (permitido, motivo).
    """
    try:
        plantilla = _campo(equipo, "jugadores", [])
        if len(plantilla) >= PLANTILLA_MAXIMA:
            return False, f"Plantilla llena ({PLANTILLA_MAXIMA}). Debes vender a un jugador para comprarlo."
        nivel = nivel_club(equipo)
        ovr = _campo(jugador, "overall", 50)
        if ovr > nivel + MARGEN_FICHAJE:
            return False, f"Nivel muy superior (OVR {ovr} > tope {nivel + MARGEN_FICHAJE})."
        if precio is None:
            precio = precio_compra(jugador)
        precio = int(precio or 0)
        if estado is not None:
            from alpha_football import economia as ECO
            if ECO.estricta(estado):
                bloq = ECO.motivo_bloqueo_rojo(estado)
                if bloq:
                    return False, bloq
                es_libre = precio <= 0
                sal = int(salario) if salario is not None else int(getattr(jugador, 'salario', 0) or 0)
                if sal <= 0:
                    from alpha_football.finanzas import salario_mercado
                    liga = estado.get('liga')
                    sal = salario_mercado(jugador, getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1)
                plazo = int(anios) if anios is not None else max(1, int(getattr(jugador, 'contrato_anios', 3) or 3))
                com = ECO.comision_agente(estado, 'libre' if es_libre else 'compra',
                                          precio=precio, salario=sal, anios=plazo)
                total = precio + com
                if _campo(equipo, "presupuesto", 0) < total:
                    return False, (f"Presupuesto insuficiente (necesitas ${total:,} con comisión de agente de ${com:,}).")
                ok70, mot70 = ECO.verificar_70_fichaje(estado, precio=precio, salario=sal, anios=plazo, libre=es_libre)
                if not ok70:
                    return False, mot70
                return True, "OK"
        if _campo(equipo, "presupuesto", 0) < precio:
            return False, "Presupuesto insuficiente (puedes ahorrar)."
        return True, "OK"
    except Exception as e:
        logger.error(f"Error en puede_fichar: {e}")
        return False, "No disponible."


def pool_internacional(estado: Any) -> list:
    """
    Lista de (jugador, club, tipo_liga) de ligas MÁS FUERTES que la del usuario, para
    ojear/ahorrar y fichar en el mercado internacional. Se construye una vez y se cachea
    en estado['_pool_internacional'] (los clubes son instancias nuevas, no las activas).
    """
    cache = _campo(estado, "_pool_internacional", None)
    if cache:
        return cache

    user_liga = _campo(estado, "liga", None)
    user_fuerza = fuerza_liga(getattr(user_liga, "tipo", "betplay") if user_liga else "betplay")
    candidatos: list = []

    # Ligas domésticas más fuertes
    from alpha_football.paises import TIPOS_LIGA as fuentes   # v3.7.0: los 8 países
    for tipo in fuentes:
        if fuerza_liga(tipo) <= user_fuerza:
            continue
        try:
            mod = __import__(f"alpha_football.data.{tipo}", fromlist=["get_liga"])
            lg = mod.get_liga()
            for eq in getattr(lg, "equipos", []):
                for j in getattr(eq, "jugadores", []):
                    candidatos.append((j, eq, tipo))
        except Exception as e_src:
            logger.debug(f"No se pudo cargar la liga internacional {tipo}: {e_src}")

    # Pools de copa (élite internacional)
    try:
        from alpha_football.data.internacional import POOL_LIBERTADORES, POOL_CHAMPIONS
        for eq in POOL_LIBERTADORES:
            if fuerza_liga("libertadores") > user_fuerza:
                for j in getattr(eq, "jugadores", []):
                    candidatos.append((j, eq, "libertadores"))
        for eq in POOL_CHAMPIONS:
            if fuerza_liga("champions") > user_fuerza:
                for j in getattr(eq, "jugadores", []):
                    candidatos.append((j, eq, "champions"))
    except Exception as e_pool:
        logger.debug(f"No se pudieron cargar los pools de copa: {e_pool}")

    # Recalcular valor y ordenar por OVR descendente
    for j, _eq, _t in candidatos:
        try:
            _escribir_campo(j, "valor", calcular_valor(j))
        except Exception:
            pass
    candidatos.sort(key=lambda t: _campo(t[0], "overall", 0), reverse=True)
    _escribir_campo(estado, "_pool_internacional", candidatos)
    logger.info(f"Mercado internacional: {len(candidatos)} jugadores de ligas más fuertes.")
    return candidatos


def crear_oferta_exterior(mi_equipo: Any, estado: Any,
                          rng: Optional[random.Random] = None, prob: float = 0.25) -> Optional[dict]:
    """
    Si un jugador del usuario rinde muy bien, un club de una liga MÁS FUERTE puede ofertar
    (monto mayor: valor * Random(1.3, 2.2)). Devuelve dict {jugador, comprador, monto, exterior}.
    """
    azar = rng or random.Random()
    try:
        jugadores = getattr(mi_equipo, "jugadores", [])
        if len(jugadores) <= PLANTILLA_MINIMA:
            return None
        buenos = [
            j for j in jugadores
            if not getattr(j, "prestamo", None)
            and not (isinstance(estado, dict) and traspasado_en_ventana(estado, j))
            and (getattr(j, "promedio_nota", 0) >= 7.2
                 or (getattr(j, "goles", 0) + getattr(j, "asistencias", 0)) >= 4)
        ]
        # v3.5.0: además de los que rinden, tus 3 mejores por media siempre interesan afuera
        for j in sorted(jugadores, key=lambda x: -getattr(x, 'overall', 0))[:3]:
            if (j not in buenos and not getattr(j, "prestamo", None)
                    and not (isinstance(estado, dict) and traspasado_en_ventana(estado, j))):
                buenos.append(j)
        if not buenos or azar.random() > prob:
            return None

        # Variedad de ofertas del exterior: evitar recientemente ofertados y elegir de los mejores
        recent_ids = estado.setdefault('recent_offers_player_ids', []) if estado and isinstance(estado, dict) else []
        candidatos = [j for j in buenos if j.id not in recent_ids]
        if not candidatos:
            candidatos = list(buenos)

        def _rend(j):
            return getattr(j, "promedio_nota", 0) + (getattr(j, "goles", 0) + getattr(j, "asistencias", 0)) * 0.3

        # Ordenar y seleccionar de forma aleatoria de los mejores
        candidatos.sort(key=lambda j: (_rend(j), getattr(j, 'overall', 0)), reverse=True)   # v3.5.0
        top_candidates = candidatos[:max(1, min(3, len(candidatos)))]
        objetivo = azar.choice(top_candidates)
        
        if isinstance(recent_ids, list):
            recent_ids.append(objetivo.id)
            if len(recent_ids) > 4:
                recent_ids.pop(0)

        clubes = []
        vistos = set()
        propio = getattr(mi_equipo, "nombre", None)
        for _j, club, _t in pool_internacional(estado):
            if getattr(club, "nombre", None) == propio:
                continue
            cid = getattr(club, "id", getattr(club, "nombre", ""))
            if cid not in vistos:
                vistos.add(cid)
                clubes.append(club)
        if not clubes:
            return None
        from alpha_football.voluntad import MARGEN_FIGURA
        # a la altura del jugador; si es tan bueno que ninguno llega, los tres más fuertes
        a_su_altura = [c for c in clubes if not getattr(c, 'jugadores', None)
                       or nivel_club(c) >= getattr(objetivo, 'overall', 0) - MARGEN_FIGURA]
        clubes = a_su_altura or sorted(clubes, key=nivel_club, reverse=True)[:3]
        comprador = azar.choice(clubes)
        # el pool trae clubes recién creados: si ese club juega en la partida, compra el de verdad
        if isinstance(estado, dict):
            from alpha_football.traspasos_pendientes import _club
            comprador = _club(estado, comprador.nombre) or comprador
        valor = getattr(objetivo, "valor", 0) or calcular_valor(objetivo)
        # Coherencia: persistir el valor calculado en el propio jugador para que la
        # tarjeta de oferta muestre el mismo valor base que el monto (sin "Valor $0").
        try:
            setattr(objetivo, "valor", valor)
        except Exception:
            pass
        monto = cifra_cerrada(valor * azar.uniform(1.3, 2.2) * factor_contrato(objetivo))   # v3.5.0; v0.4.18.0: cifra cerrada
        of = {"jugador": objetivo, "comprador": comprador, "monto": monto, "exterior": True}
        if isinstance(estado, dict):
            from alpha_football import rebajas as _REB
            _REB.aplicar_oferta_user(estado, of)
        return of
    except Exception as e:
        logger.error(f"Error al crear oferta del exterior: {e}")
        return None
