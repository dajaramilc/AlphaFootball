# -*- coding: utf-8 -*-
"""Reglas optativas de la economía de carrera."""
from __future__ import annotations

import copy
import logging
from functools import wraps

logger = logging.getLogger(__name__)

APORTE = {'superado': .25, 'cumplido': .15, 'fallado': 0., '': .15}
BONO_TITULO = .05
APORTE_EXOTICO = {'arabia': 2, 'mls': 2}
TECHO_IA = 1.5
SUELDO_DIVISION = 1.4
TV_INICIAL = .20
PISO_CONVERSION = .30
ESPALDARAZO_PCT = (.15, .30, .50)
RECARGO = 1.25
CALIF_FALLO = -10

# Constantes de la economía estricta (reglas 1 a 10).
FONDO_EXOTICO_ESTRICTA = .10
TOPE_COSTO_PLANTILLA = .70
UMBRAL_SANCION_GRAVE = .85
PUNTOS_EXCESO_85 = 6
AMORT_MAX_ANIOS = 5
VENTAS_ANIOS_MEDIA = 3
GRACIA_70_TEMPORADAS = 2
COMISION_COMPRA = .10
COMISION_LIBRE = .10
COMISION_RENOVACION = .05
FUNCIONAMIENTO_PCT = .25


def funcionamiento_pct() -> float:
    """Porcentaje anual de ingresos que cuesta mantener el club (regla editable)."""
    from alpha_football import reglas
    return reglas.de('mantenimiento') / 100


INTERES_ROJO_ANUAL = .12
MORAL_IMPAGO_NOMINA = -8
INSOLVENCIA_ROJO_PCT = .25
PUNTOS_INSOLVENCIA = 12
INSOLVENCIA_VENTANA_ANIOS = 3
PERDIDA_3_ANIOS_PCT = .35
PUNTOS_PERDIDAS_3_ANIOS = 6
PRESTAMO_PCT = (.10, .20, .30)
PRESTAMO_INTERES_OK = 1.10
PRESTAMO_INTERES_FALLO = 1.25
TOPE_PUNTOS_SANCION = 18

MODOS_VALIDOS = ('holgada', 'realista', 'estricta')


def _texto_mantenimiento(otros: bool = False) -> str:
    """Frase de mantenimiento con el porcentaje vigente."""
    pct = round(funcionamiento_pct() * 100)
    if pct <= 0:
        return ("Mantener el club no tiene gasto fijo al año, y para los demás tampoco."
                if otros else "Mantener el club no tiene gasto fijo al año.")
    return (f"Mantener el club cuesta el {pct} % de los ingresos al año, y a los demás también."
            if otros else f"Mantener el club cuesta el {pct} % de los ingresos al año.")


def _construir_modos() -> dict:
    """Arma las fichas descriptivas de los tres modos a partir de las constantes."""
    return {
        'holgada': {
            'nombre': "Holgada",
            'frase': "El fútbol de siempre: la directiva cubre las cuentas cada año.",
            'reglas': [
                "Presupuesto nuevo al empezar cada temporada según tus resultados.",
                "Fondo de recién ascendido al subir de división.",
                "Espaldarazo con devolución de la mitad al cierre.",
                "Los agentes no cobran comisión.",
            ],
        },
        'realista': {
            'nombre': "Realista",
            'frase': "La caja es tuya: ahorras lo que ganas y los sueldos suben al ascender.",
            'reglas': [
                f"Aporte de la directiva entre {int(round(APORTE['cumplido'] * 100))} y {int(round(APORTE['superado'] * 100))} % de los ingresos.",
                f"Al ascender cobras TV ({int(round(TV_INICIAL * 100))} % al inicio, el resto por jornada) y los sueldos suben {int(round((SUELDO_DIVISION - 1) * 100))} %.",
                _texto_mantenimiento(otros=True),
                f"Espaldarazo del {int(round(ESPALDARAZO_PCT[0] * 100))}/{int(round(ESPALDARAZO_PCT[1] * 100))}/{int(round(ESPALDARAZO_PCT[2] * 100))} % de los ingresos anuales.",
                f"Si fallas el espaldarazo devuelves {int(round(RECARGO * 100))} % y pierdes {abs(CALIF_FALLO)} puntos de calificación.",
            ],
        },
        'estricta': {
            'nombre': "Estricta",
            'frase': "Como en la vida real: nadie pone plata y la liga vigila tus cuentas.",
            'reglas': [
                _texto_mantenimiento(otros=False),
                f"Sueldos, fichajes y agentes ({int(round(COMISION_COMPRA * 100))} % por compra) no pueden pasar del {int(round(TOPE_COSTO_PLANTILLA * 100))} % de los ingresos.",
                f"Perder mucho en {VENTAS_ANIOS_MEDIA} años te quita {PUNTOS_PERDIDAS_3_ANIOS} puntos. Cerrar en rojo, {PUNTOS_INSOLVENCIA} y sin fichar.",
                f"El banco te presta hasta el {int(round(PRESTAMO_PCT[2] * 100))} % de los ingresos, con {int(round((PRESTAMO_INTERES_OK - 1) * 100))} % de interés ({int(round((PRESTAMO_INTERES_FALLO - 1) * 100))} % si fallas).",
            ],
        },
    }


class _ModosVivos(dict):
    """Mantiene forma de dict pero actualiza las fichas con las reglas vigentes al leer."""

    def __getitem__(self, clave):
        return _construir_modos()[clave]

    def get(self, clave, defecto=None):
        return _construir_modos().get(clave, defecto)

    def items(self):
        return _construir_modos().items()

    def values(self):
        return _construir_modos().values()


MODOS = _ModosVivos(_construir_modos())


def _carrera(estado):
    return bool(estado and estado.get('mi_equipo') is not None and estado.get('liga') is not None
                and not estado.get('torneo_libre') and not estado.get('reto_partido'))


def estricta(estado) -> bool:
    """True si la carrera usa economía estricta (excluye torneo libre y retos)."""
    return bool(estado and not estado.get('torneo_libre') and not estado.get('reto_partido')
                and (estado.get('datos_carrera') or {}).get('economia') == 'estricta')


def realista(estado) -> bool:
    """True en economía realista y también en estricta (hereda toda la base realista)."""
    return bool(estado and not estado.get('torneo_libre') and not estado.get('reto_partido')
                and (estado.get('datos_carrera') or {}).get('economia') in ('realista', 'estricta'))


def pendiente(estado) -> bool:
    return _carrera(estado) and 'economia' not in (estado.get('datos_carrera') or {})


def ingresos(estado):
    from alpha_football.finanzas import ingresos_esperados
    liga = estado['liga']
    return ingresos_esperados(estado['mi_equipo'], liga.tipo, liga.division)


def elegir(estado, modo='realista'):
    """Fija el modo de economía de una carrera. De estricta no se vuelve a otra."""
    if modo not in MODOS_VALIDOS:
        raise ValueError("Economía desconocida")
    if estado.get('torneo_libre') or estado.get('reto_partido'):
        return
    if estricta(estado) and modo != 'estricta':
        raise ValueError("De una carrera estricta no se puede volver a otra economía")
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    dc['economia'] = modo
    if modo in ('realista', 'estricta') and _carrera(estado):
        from alpha_football.mercado_ia import ligas_de_la_partida
        for liga, tipo, division in ligas_de_la_partida(estado):
            for equipo in liga.equipos:
                inicial(equipo, tipo, estado)
        if modo == 'estricta':
            _inicializar_estricta_mundo(estado)
        obj = dc.get('objetivo')
        if obj:
            referencias(estado, obj)


def inicial(equipo, tipo, estado):
    from alpha_football.finanzas import asegurar_contrato, masa_salarial, TECHO_PRESUPUESTO
    if tipo in APORTE_EXOTICO:
        for jugador in equipo.jugadores:
            asegurar_contrato(jugador, tipo, 1)
        equipo.balance = min(TECHO_PRESUPUESTO, max(equipo.balance, masa_salarial(equipo, estado) // 2))


def _aporte(base, tipo, resultado, liga, copa):
    pct = APORTE.get(resultado, APORTE['']) + BONO_TITULO * (bool(liga) + bool(copa))
    return int(round(base * pct * APORTE_EXOTICO.get(tipo, 1)))


def _aporte_estricta(base, tipo):
    """Regla 1: dueños no ponen plata; Arabia y MLS reciben un fondo fijo del 10 % x multiplicador."""
    mult = APORTE_EXOTICO.get(tipo, 0)
    return int(round(base * FONDO_EXOTICO_ESTRICTA * mult)) if mult else 0


def aporte_usuario(estado, saldo):
    from alpha_football import crecimiento as CRE, club_propio as CPR
    dc = estado.get('datos_carrera') or {}
    mi, liga = estado['mi_equipo'], estado['liga']
    temporada = int(estado.get('temporada', 1))
    base = int(CRE.factor(estado, 'chequera') * ingresos(estado))
    if estricta(estado):
        aporte = _aporte_estricta(base, liga.tipo)
    else:
        reg = (estado.get('historial') or [{}])[-1]
        propio = reg.get('equipo') == mi.nombre and reg.get('temporada') == temporada - 1
        copas = (dc.get('campeones_copas') or [{}])[-1]
        copa = (copas.get('temporada') == temporada - 1
                and mi.nombre in [v for k, v in copas.items() if k != 'temporada'])
        copa = copa or any(c.get('temporada') == temporada - 1 and c.get('club') == mi.nombre
                           for c in dc.get('titulos_copa_nacional', []))
        aporte = _aporte(base, liga.tipo, reg.get('objetivo_resultado', '') if propio else '',
                         propio and reg.get('campeon_liga') == mi.nombre, copa)
    if bloqueado(estado):
        aporte = 0
    extra, concepto = CPR.ajuste_presupuesto(estado, base, temporada, saldo)
    return base, aporte, extra, concepto


def presupuesto_usuario(estado, saldo):
    from alpha_football.finanzas import TECHO_PRESUPUESTO
    base, aporte, extra, concepto = aporte_usuario(estado, saldo)
    total = min(TECHO_PRESUPUESTO, saldo + aporte + extra)
    return {'base': base, 'saldo': saldo, 'total': total, 'ahorro': 0, 'aporte': aporte,
            'extra': extra, 'concepto_extra': concepto, 'deuda': 0, 'salud': 1,
            'objetivo': aporte / max(1, base), 'bonos': 0, 'mult': aporte / max(1, base)}


def con_sueldos_ia(funcion):
    """Indexa cedidos y masa salarial (y en estricta, amortizaciones y medias de venta) una vez por ronda/cierre."""
    @wraps(funcion)
    def ejecutar(estado, *args, **kwargs):
        if not realista(estado) or '_economia_cedidos_ia' in estado:
            return funcion(estado, *args, **kwargs)
        from alpha_football.finanzas import _todos_los_equipos, asegurar_contrato
        cedidos = {}
        masas = {}
        for equipo in _todos_los_equipos(estado):
            total_eq = 0
            for jugador in equipo.jugadores:
                asegurar_contrato(jugador)
                prestamo = getattr(jugador, 'prestamo', None)
                if prestamo:
                    cedidos.setdefault(prestamo['dueno'], []).append(jugador)
                    total_eq += int(jugador.salario) * (100 - int(prestamo['pct_dueno'])) // 100
                else:
                    total_eq += int(jugador.salario)
            masas[equipo.nombre] = total_eq
        for dueno, lista in cedidos.items():
            if dueno in masas:
                masas[dueno] += sum(int(j.salario) * int(j.prestamo['pct_dueno']) // 100 for j in lista)
        estado['_economia_cedidos_ia'] = cedidos
        estado['_economia_masa_ia'] = masas
        if estricta(estado):
            _construir_indices_estricta(estado)
        try:
            return funcion(estado, *args, **kwargs)
        finally:
            estado.pop('_economia_cedidos_ia', None)
            estado.pop('_economia_masa_ia', None)
            estado.pop('_economia_amort_ia', None)
            estado.pop('_economia_ventas_media_ia', None)
            estado.pop('_economia_comisiones_ia', None)
            estado.pop('_economia_dt_sueldo_ia', None)
    return ejecutar


def invalidar_masa_ia(estado, *equipos) -> None:
    """Invalida la caché de masa salarial solo para los clubes que movieron jugadores."""
    masas = estado.get('_economia_masa_ia') if isinstance(estado, dict) else None
    if masas is None:
        return
    for eq in equipos:
        if eq is not None:
            masas.pop(getattr(eq, 'nombre', None), None)


def masa_salarial_ia(estado, equipo):
    from alpha_football.finanzas import masa_salarial
    if not realista(estado):
        return masa_salarial(equipo)
    masas = estado.get('_economia_masa_ia')
    if masas is not None:
        val = masas.get(equipo.nombre)
        if val is not None:
            return val
    cedidos = estado.get('_economia_cedidos_ia')
    if cedidos is None:
        return masa_salarial(equipo, estado)
    total = masa_salarial(equipo) + sum(int(j.salario) * int(j.prestamo['pct_dueno']) // 100
                                        for j in cedidos.get(equipo.nombre, ()))
    if masas is not None:
        masas[equipo.nombre] = total
    return total


def presupuesto_ia(estado, equipo, tipo, ingreso, resultado, campeon, cobertura):
    from alpha_football import competiciones as CP, copas_nacionales as NAC
    from alpha_football.finanzas import TECHO_PRESUPUESTO
    if estricta(estado):
        total = int(getattr(equipo, 'balance', 0) or 0) + _aporte_estricta(ingreso, tipo)
        return min(TECHO_PRESUPUESTO, int(TECHO_IA * ingreso), total)
    copa = any(CP.campeon(estado, t) == equipo.nombre for t in CP.N_FECHAS)
    copa = copa or (NAC.copa(estado, tipo) or {}).get('campeon') == equipo.nombre
    total = equipo.balance + _aporte(ingreso, tipo, resultado, campeon, copa)
    return min(TECHO_PRESUPUESTO, int(TECHO_IA * ingreso), max(total, cobertura))


def anotar_ascendidos(estado, ascendidos):
    dc = estado.setdefault('datos_carrera', {})
    for equipo in ascendidos:
        dc.setdefault('ascendidos', {})[equipo.nombre] = int(estado.get('temporada', 1))


def _television(estado):
    return estado.setdefault('datos_carrera', {}).setdefault('television_pendiente', {})


def _cobrar_tv(estado, equipo, monto):
    from alpha_football.finanzas import registrar
    equipo.balance += monto
    if equipo is estado.get('mi_equipo'):
        registrar(estado, 'directiva', monto, concepto="Derechos de televisión")
        if estricta(estado):
            act = _actual_club(estado, equipo.nombre)
            act['tv'] = int(act.get('tv', 0) or 0) + int(monto)


def liquidar_tv(estado, equipo):
    """Liquida el resto si termina la temporada o el club pasa a la IA."""
    datos = _television(estado).pop(equipo.nombre, None)
    if datos:
        _cobrar_tv(estado, equipo, datos['pendiente'])


def ascenso(estado, equipo, premio):
    from alpha_football import correo as C
    if equipo is not estado.get('mi_equipo'):
        _cobrar_tv(estado, equipo, premio)
        return premio
    inicial = int(premio * TV_INICIAL)
    _cobrar_tv(estado, equipo, inicial)
    _television(estado)[equipo.nombre] = {'pendiente': premio - inicial}
    C.enviar(estado, 'directiva', "Derechos de televisión por el ascenso",
             f"El club recibe ${inicial / 1e6:.1f}M al inicio. Los ${(premio-inicial) / 1e6:.1f}M restantes "
             "se pagan en las jornadas de liga de esta temporada.",
             C.accion('finanzas_screen', "VER FINANZAS"))
    return inicial


def jornada_tv(estado):
    liga, equipo = estado['liga'], estado['mi_equipo']
    datos = _television(estado).get(equipo.nombre)
    if not datos:
        return
    jornada = int(liga.jornada_actual)
    if datos.get('ultima_jornada') == jornada:
        return
    jornadas = max(1, int(liga.num_jornadas) - jornada + 1)
    monto = datos['pendiente'] // jornadas
    datos['pendiente'] -= monto
    datos['ultima_jornada'] = jornada
    _cobrar_tv(estado, equipo, monto)
    if not datos['pendiente']:
        _television(estado).pop(equipo.nombre, None)


def preparar_salarios_division(estado):
    from alpha_football.finanzas import asegurar_contratos
    asegurar_contratos(estado)
    estado['_economia_cambios_division'] = []
    estado['_economia_salarios_movidos'] = set()


def salarios_division(estado, equipo, sube):
    lote = estado.get('_economia_cambios_division')
    if lote is not None:
        lote.append((equipo, sube))
        return
    _ajustar_salarios(estado, [(equipo, sube)])


def cerrar_salarios_division(estado):
    _ajustar_salarios(estado, estado.pop('_economia_cambios_division', []))


def _ajustar_salarios(estado, movimientos):
    from alpha_football import finanzas as F, correo as C, prestamos
    mi = estado.get('mi_equipo')
    masa = F.masa_salarial(mi, estado) if mi is not None else 0
    cambios = {equipo.nombre: sube for equipo, sube in movimientos}
    vistos = {}
    for equipo, sube in movimientos:
        jugadores = list(equipo.jugadores) + [j for j, _ in prestamos.cedidos(estado, equipo.nombre)]
        for j in jugadores:
            dueno = (getattr(j, 'prestamo', None) or {}).get('dueno')
            vistos[id(j)] = (j, cambios.get(dueno, sube))
    for j, sube in vistos.values():
        F.asegurar_contrato(j)
        j.salario = int(round(j.salario * SUELDO_DIVISION if sube else j.salario / SUELDO_DIVISION))
    estado['_economia_salarios_movidos'] = set(vistos)
    if mi is not None and mi.nombre in cambios:
        nueva = F.masa_salarial(mi, estado)
        C.enviar(estado, 'directiva', "Sueldos por cambio de división",
                 f"La masa salarial anual pasa de ${masa / 1e6:.1f}M a ${nueva / 1e6:.1f}M.",
                 C.accion('finanzas_screen', "VER FINANZAS"))


def titulo_segunda(estado, ascendidos):
    if ascendidos:
        resultados = (estado.get('datos_carrera') or {}).get('resultados_ia') or {}
        nombre = ascendidos[0].nombre
        if nombre in resultados:
            resultados[nombre] = [resultados[nombre][0], True]


def referencias(estado, obj):
    from alpha_football import directiva as D
    obj['presupuesto_ref'] = ingresos(estado)
    obj.pop('saldo_minimo', None)
    obj.pop('tope_salarial', None)
    D.completar_financieros(estado, obj)
    if obj.get('espaldarazo'):
        extra = int(obj['tope_salarial'] * obj['espaldarazo']['pct'])
        obj['tope_espaldarazo'] = extra
        obj['tope_salarial'] += extra


def bloqueado(estado):
    if not realista(estado):
        return False
    temporada = int(estado.get('temporada', 1))
    if estricta(estado) and estado.get('mi_equipo') is not None:
        club = _club_datos(estado, estado['mi_equipo'].nombre, crear=False)
        if club and club.get('prestamo_bloqueado') == temporada:
            return True
    return (estado.get('datos_carrera') or {}).get('espaldarazo_bloqueado') == temporada


def oferta(estado, op):
    if estricta(estado):
        op['pct'] = PRESTAMO_PCT[op['nivel']]
        op['monto'] = int(ingresos(estado) * op['pct'])
        op['devolucion_ok'] = int(round(op['monto'] * PRESTAMO_INTERES_OK))
        op['devolucion_fallo'] = int(round(op['monto'] * PRESTAMO_INTERES_FALLO))
        op['texto'] = op['texto'].split(', y se')[0]
        op['disponible'] = op['monto'] > 0 and not bloqueado(estado)
        op['es_prestamo_banco'] = True
        return
    op['pct'] = ESPALDARAZO_PCT[op['nivel']]
    op['monto'] = int(ingresos(estado) * op['pct'])
    op['devolucion_ok'] = op['monto'] // 2
    op['devolucion_fallo'] = int(round(op['monto'] * RECARGO))
    op['texto'] = op['texto'].split(', y se')[0]
    op['disponible'] = op['monto'] > 0 and not bloqueado(estado)


def firmar(estado, obj, op):
    obj['espaldarazo'].update(deuda=op['devolucion_ok'], devolucion_fallo=op['devolucion_fallo'],
                             monto=op['monto'],
                             liga=bool(op['liga']) or not op['fase'], fase=op['fase'])
    return texto_espaldarazo(op, es_estricta=estricta(estado))


def texto_espaldarazo(op, es_estricta: bool = False):
    if es_estricta:
        return (f"Si cumples, devuelves ${op['devolucion_ok'] / 1e6:.1f}M (+10 %). Si fallas, "
                f"devuelves ${op['devolucion_fallo'] / 1e6:.1f}M (+25 %), pierdes 10 puntos de calificación, "
                "no recibes fondo al cierre y no puedes pedir otro préstamo del banco la próxima temporada.")
    return (f"Si cumples, devuelves ${op['devolucion_ok'] / 1e6:.1f}M. Si fallas, "
            f"devuelves ${op['devolucion_fallo'] / 1e6:.1f}M, pierdes 10 puntos de calificación, "
            "no recibes aporte al cierre y no puedes pedir otro la próxima temporada.")


def deuda_cierre(estado, obj, posicion):
    from alpha_football import directiva as D
    esp = obj.get('espaldarazo') or {}
    if not esp:
        return 0
    es_est = estricta(estado)
    fallo_liga = esp.get('liga') and posicion > obj['pos_max']
    fase = esp.get('fase')
    fallo_copa = fase and D._indice_fase_copa(estado.get('copa_mejor_fase_temp') or 'Fase de liga') < D._indice_fase_copa(fase)
    if fallo_liga or fallo_copa:
        temp_bloq = int(obj['temporada']) + 1
        estado['datos_carrera']['espaldarazo_bloqueado'] = temp_bloq
        if es_est and estado.get('mi_equipo') is not None:
            _club_datos(estado, estado['mi_equipo'].nombre)['prestamo_bloqueado'] = temp_bloq
        D.ajustar_calif(estado, CALIF_FALLO)
        deuda = int(esp['devolucion_fallo'])
        try:
            from alpha_football import correo as C
            if es_est:
                C.enviar(estado, 'directiva', "Préstamo del banco incumplido",
                         f"Debes devolver ${deuda / 1e6:.1f}M (+25 %). Pierdes 10 puntos de calificación. "
                         "No podrás pedir otro préstamo del banco durante la próxima temporada.",
                         C.accion('finanzas_screen', "VER FINANZAS"))
            else:
                C.enviar(estado, 'directiva', "Espaldarazo incumplido",
                         f"Debes devolver ${deuda / 1e6:.1f}M con el recargo. Pierdes 10 puntos de calificación. "
                         "No habrá aporte al cierre ni otro espaldarazo durante la próxima temporada.",
                         C.accion('finanzas_screen', "VER FINANZAS"))
        except Exception as exc:
            logger.error("No se pudo avisar el incumplimiento del financiamiento: %s", exc)
    else:
        deuda = int(esp.get('deuda', 0))
    if es_est and estado.get('mi_equipo') is not None:
        monto_orig = int(esp.get('monto', 0) or 0)
        interes = max(0, deuda - monto_orig) if monto_orig > 0 else 0
        if interes:
            act = _actual_club(estado, estado['mi_equipo'].nombre)
            act['intereses'] = int(act.get('intereses', 0) or 0) + interes
    return deuda


def _convertir(estado, caja=None, modo='realista'):
    from alpha_football import directiva as D, finanzas as F, mercado_ia as MI
    mi = estado['mi_equipo']
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    ya_realista = dc.get('economia') == 'realista'
    temporada = int(estado.get('temporada', 1))
    saldo = mi.balance
    movimientos = [t for t in F.transacciones(estado) if t.get('temporada') == temporada]
    cambio_club = any(c.get('temporada') == temporada for c in dc.get('clubes_dirigidos', []))

    def suma(prefijo):
        return sum(int(t['importe']) for t in movimientos if t['concepto'].startswith(prefijo))

    dc['economia'] = modo
    es_est = modo == 'estricta'
    obj = D.definir_objetivo(estado)
    referencias(estado, obj)
    premio = 0 if (cambio_club or ya_realista) else suma("Premio de ascenso")
    esp = obj.get('espaldarazo')
    if esp:
        if es_est:
            # Mapeo de nivel si venía de holgada/realista
            pct_v = float(esp.get('pct', 0.15) or 0.15)
            idx = 0 if pct_v <= 0.15 else 1 if pct_v <= 0.30 else 2
            pct_n = PRESTAMO_PCT[idx]
            correcto = int(ingresos(estado) * pct_n)
            esp['pct'] = pct_n
            esp['monto'] = correcto
            deuda_ok = int(round(correcto * PRESTAMO_INTERES_OK))
            deuda_fallo = int(round(correcto * PRESTAMO_INTERES_FALLO))
        else:
            correcto = int(ingresos(estado) * esp['pct'])
            deuda_ok = correcto // 2
            deuda_fallo = int(round(correcto * RECARGO))
        oc = dc.get('objetivo_copa') or {}
        fase = oc.get('fase') if oc.get('recargo_espaldarazo') or 'espaldarazo' in oc.get('texto', '') else None
        esp.update(deuda=deuda_ok, devolucion_fallo=deuda_fallo,
                   fase=fase, liga='espaldarazo' in obj.get('texto', '') or 'préstamo' in obj.get('texto', '') or not fase)
    else:
        correcto = 0
    television = premio - int(premio * TV_INICIAL)
    if television:
        _television(estado)[mi.nombre] = {'pendiente': television}
    if caja is None:
        if ya_realista:
            mi.balance = saldo
        else:
            previo = (dc.get('presupuesto_temporada') or {}).get('saldo', 0)
            _, aporte, extra, _ = aporte_usuario(estado, previo)
            presupuesto = 0 if cambio_club else suma("Presupuesto de la temporada")
            fondo = 0 if cambio_club else suma("Fondo de recién ascendido") + suma("Caduca el fondo de recién ascendido")
            prestado = suma("Espaldarazo financiero")
            if cambio_club:
                # El objetivo vigente se recrea al cambiar de club. Solo su último trato le pertenece.
                prestado = next((int(t['importe']) for t in movimientos
                                 if esp and t['concepto'].startswith("Espaldarazo financiero")), 0)
            exceso = (presupuesto - aporte - extra if presupuesto else 0) + fondo + television + prestado - correcto
            piso = max(int(PISO_CONVERSION * ingresos(estado)), obj['saldo_minimo'])
            mi.balance = min(saldo, max(piso, saldo - max(0, exceso)))
    else:
        mi.balance = caja
    obj['saldo_minimo'] = min(obj['saldo_minimo'], max(0, mi.balance))
    dc.pop('fondos_ascenso', None)
    for liga, tipo, div in MI.ligas_de_la_partida(estado):
        for equipo in liga.equipos:
            if equipo is not mi:
                equipo.balance = min(equipo.balance, int(TECHO_IA * F.ingresos_esperados(equipo, tipo, div)),
                                     F.TECHO_PRESUPUESTO)
    if es_est:
        _inicializar_estricta_mundo(estado)
    nombre_modo = "estricta" if es_est else "realista"
    F.anotar_movimiento(estado, f"Ajuste a la economía {nombre_modo}", mi.balance - saldo, 'presupuesto')
    from alpha_football import correo as C
    mensaje = (f"La caja queda en ${mi.balance / 1e6:.1f}M. El saldo mínimo exigido es "
               f"${obj['saldo_minimo'] / 1e6:.1f}M.")
    if television:
        mensaje += f" Cobrarás ${television / 1e6:.1f}M de televisión en las jornadas de liga que quedan."
    if esp:
        mensaje += " " + texto_espaldarazo({'devolucion_ok': esp['deuda'],
                                            'devolucion_fallo': esp['devolucion_fallo']},
                                           es_estricta=es_est)
    C.enviar(estado, 'directiva', f"Economía {nombre_modo}", mensaje,
             C.accion('finanzas_screen', "VER FINANZAS"))


def convertir(estado, caja=None, modo='realista'):
    """Convierte una partida empezada a 'realista' o 'estricta'. De estricta no se sale."""
    if not _carrera(estado) or modo not in ('realista', 'estricta'):
        return False
    if estricta(estado):
        return False
    if modo == 'realista' and realista(estado):
        return False
    try:
        if caja is not None and (isinstance(caja, bool) or not isinstance(caja, int)):
            raise ValueError("La caja debe ser un importe entero en dólares")
        copia = copy.deepcopy(estado)
        _convertir(copia, caja, modo=modo)
    except Exception as exc:
        logger.error("No se pudo convertir la economía: %s", exc)
        return False
    estado.clear()
    estado.update(copia)
    return True


def vista_previa(estado, modo='realista'):
    """Calcula la caja resultante sin modificar el estado. Acepta 'realista' o 'estricta'."""
    if not _carrera(estado) or modo not in ('realista', 'estricta'):
        return {}
    saldo = estado['mi_equipo'].balance
    try:
        copia = copy.deepcopy(estado)
        ya_en_modo = estricta(copia) or (modo == 'realista' and realista(copia))
        if not ya_en_modo:
            _convertir(copia, modo=modo)
        res = {'caja_actual': saldo, 'caja_realista': copia['mi_equipo'].balance}
        if modo == 'estricta':
            res['caja_estricta'] = copia['mi_equipo'].balance
        return res
    except Exception as exc:
        logger.error("No se pudo preparar la vista previa: %s", exc)
        return {}


# ═══════════════════════════════════════════════════════════════════════════════
# ECONOMÍA ESTRICTA: almacén por club, amortización, 70 %, comisiones, rojo,
# insolvencia, pérdidas a 3 años, IA y datos para pantallas.
# ═══════════════════════════════════════════════════════════════════════════════

def _estricta_datos(estado, crear: bool = True) -> dict:
    dc = estado.setdefault('datos_carrera', {}) if crear else (estado.get('datos_carrera') or {})
    if not isinstance(dc, dict):
        return {}
    if crear:
        est = dc.get('estricta')
        if not isinstance(est, dict):
            est = dc['estricta'] = {'clubes': {}}
        est.setdefault('clubes', {})
        return est
    est = dc.get('estricta')
    return est if isinstance(est, dict) else {}


def _club_datos(estado, nombre: str, crear: bool = True) -> dict:
    """Datos financieros estrictos atados a un club (JSON puro)."""
    est = _estricta_datos(estado, crear=crear)
    clubes = est.get('clubes')
    if not isinstance(clubes, dict):
        if not crear:
            return {}
        clubes = est['clubes'] = {}
    datos = clubes.get(nombre)
    if not isinstance(datos, dict):
        if not crear:
            return {}
        datos = clubes[nombre] = {
            'amortizaciones': {},
            'actual': _nuevo_actual(int(estado.get('temporada', 1) or 1)),
            'cuentas_hist': [],
            'insolvencias': [],
            'gracia_70': None,
            'gracia_revisada': False,
            'jornadas_en_rojo': 0,
            'pendiente_puntos': 0,
            'pendiente_puntos_temp': 0,
            'sancion': None,
            'prestamo_bloqueado': 0,
            'deuda_banco_pendiente': 0,
            'aviso_perdidas_temp': 0,
            'cierre_evaluado_temp': 0,
            'cierre_cerrado_temp': 0,
        }
    return datos


def _nuevo_actual(temporada: int) -> dict:
    return {
        'temporada': int(temporada),
        'ganancia_ventas': 0,
        'comisiones': 0,
        'funcionamiento': 0,
        'intereses': 0,
        'multas': 0,
        'tv': 0,
        'ingresos_esperados': 0,
    }


def _actual_club(estado, nombre: str, crear: bool = True) -> dict:
    club = _club_datos(estado, nombre, crear=crear)
    if not club:
        return _nuevo_actual(int(estado.get('temporada', 1) or 1))
    act = club.get('actual')
    if not isinstance(act, dict):
        if not crear:
            return _nuevo_actual(int(estado.get('temporada', 1) or 1))
        act = club['actual'] = _nuevo_actual(int(estado.get('temporada', 1) or 1))
    return act


def _clave_jugador(jugador) -> str:
    nombre = getattr(jugador, 'nombre_completo', None)
    if nombre:
        return str(nombre)
    return f"{getattr(jugador, 'nombre', '')} {getattr(jugador, 'apellido', '')}".strip()


def _construir_indices_estricta(estado) -> None:
    """Indexa amortización anual, comisiones, media de ventas y sueldo de DT en O(N)."""
    clubes = _estricta_datos(estado, crear=False).get('clubes') or {}
    amort_idx, ventas_idx, com_idx = {}, {}, {}
    for nombre, c in clubes.items():
        if not isinstance(c, dict):
            continue
        amort_idx[nombre] = _sumar_amortizacion(c)
        act = c.get('actual') or {}
        com_idx[nombre] = int(act.get('comisiones', 0) or 0)
        ventas_idx[nombre] = _media_ventas_de(c)
    estado['_economia_amort_ia'] = amort_idx
    estado['_economia_ventas_media_ia'] = ventas_idx
    estado['_economia_comisiones_ia'] = com_idx
    try:
        from alpha_football.entrenadores import sueldo as sueldo_dt
        dts = (estado.get('datos_carrera') or {}).get('entrenadores') or {}
        estado['_economia_dt_sueldo_ia'] = {nombre: int(sueldo_dt(dt)) for nombre, dt in dts.items() if isinstance(dt, dict)}
    except Exception as exc:
        logger.debug("No se pudo indexar sueldos de DT: %s", exc)
        estado['_economia_dt_sueldo_ia'] = {}


def _refrescar_indice_club(estado, nombre: str) -> None:
    if '_economia_amort_ia' not in estado:
        return
    c = _club_datos(estado, nombre, crear=False)
    estado['_economia_amort_ia'][nombre] = _sumar_amortizacion(c)
    estado['_economia_comisiones_ia'][nombre] = int((c.get('actual') or {}).get('comisiones', 0) or 0)
    estado['_economia_ventas_media_ia'][nombre] = _media_ventas_de(c)


def _cuota_amortizacion(entrada: dict) -> int:
    pendiente_val = max(0, int(entrada.get('pendiente', 0) or 0))
    anios = max(1, int(entrada.get('anios', 1) or 1))
    if pendiente_val <= 0:
        return 0
    return pendiente_val if anios <= 1 else pendiente_val // anios


def _sumar_amortizacion(club_datos: dict) -> int:
    amorts = club_datos.get('amortizaciones') if isinstance(club_datos, dict) else None
    if not isinstance(amorts, dict) or not amorts:
        return 0
    return sum(_cuota_amortizacion(e) for e in amorts.values() if isinstance(e, dict))


def amortizacion_anual_club(estado, nombre: str) -> int:
    """Amortización anual vigente del club (usa índice en lotes de IA)."""
    if not estricta(estado):
        return 0
    idx = estado.get('_economia_amort_ia')
    if idx is not None:
        return int(idx.get(nombre, 0) or 0)
    return _sumar_amortizacion(_club_datos(estado, nombre, crear=False))


def comisiones_club(estado, nombre: str) -> int:
    if not estricta(estado):
        return 0
    idx = estado.get('_economia_comisiones_ia')
    if idx is not None:
        return int(idx.get(nombre, 0) or 0)
    return int((_club_datos(estado, nombre, crear=False).get('actual') or {}).get('comisiones', 0) or 0)


def _media_ventas_de(club_datos: dict) -> int:
    """Media de ganancia de ventas de las 3 últimas temporadas (incluye actual), nunca < 0."""
    if not isinstance(club_datos, dict):
        return 0
    hist = [int(h.get('ganancia_ventas', 0) or 0) for h in (club_datos.get('cuentas_hist') or []) if isinstance(h, dict)]
    actual_g = int((club_datos.get('actual') or {}).get('ganancia_ventas', 0) or 0)
    ventana = hist[-(VENTAS_ANIOS_MEDIA - 1):] + [actual_g]
    return max(0, sum(ventana) // VENTAS_ANIOS_MEDIA)


def ganancia_media_ventas(estado, nombre: str) -> int:
    if not estricta(estado):
        return 0
    idx = estado.get('_economia_ventas_media_ia')
    if idx is not None:
        return int(idx.get(nombre, 0) or 0)
    return _media_ventas_de(_club_datos(estado, nombre, crear=False))


def _asegurar_gracia_club(estado, equipo, tipo: str, division: int) -> None:
    """Si un club nace sobre el 70 % sin haber fichado, recibe 2 temporadas para bajar."""
    if not estricta(estado) or equipo is None:
        return
    c = _club_datos(estado, equipo.nombre)
    if c.get('gracia_revisada'):
        return
    c['gracia_revisada'] = True
    if c.get('amortizaciones') or int((c.get('actual') or {}).get('comisiones', 0) or 0) > 0:
        return
    from alpha_football.finanzas import ingresos_esperados
    ing_esp = ingresos_esperados(equipo, tipo, division)
    masa = masa_salarial_ia(estado, equipo)
    limite = int(round(ing_esp * TOPE_COSTO_PLANTILLA))
    if masa > limite:
        temp = int(estado.get('temporada', 1) or 1)
        c['gracia_70'] = {'hasta': temp + GRACIA_70_TEMPORADAS - 1, 'techo': int(masa)}


def _inicializar_estricta_mundo(estado) -> None:
    """Revisa todos los clubes al activar economía estricta para fijar periodos de gracia iniciales."""
    try:
        from alpha_football.mercado_ia import ligas_de_la_partida
        from alpha_football.finanzas import asegurar_contratos
        asegurar_contratos(estado)
        for liga, tipo, division in ligas_de_la_partida(estado):
            for eq in liga.equipos:
                _asegurar_gracia_club(estado, eq, tipo, division)
    except Exception as exc:
        logger.error("No se pudo inicializar el periodo de gracia estricto: %s", exc)


def _en_gracia(club_datos: dict, temporada: int, costo: int, limite: int) -> bool:
    """True si el club nació sobre el 70 %, está dentro de sus 2 temporadas y no subió su costo."""
    if not isinstance(club_datos, dict):
        return False
    gracia = club_datos.get('gracia_70')
    if not isinstance(gracia, dict):
        return False
    if costo <= limite:
        club_datos['gracia_70'] = None
        return False
    return int(temporada) <= int(gracia.get('hasta', 0) or 0) and int(costo) <= int(gracia.get('techo', 0) or 0)


def limite_70_club(estado, equipo, tipo: str, division: int) -> tuple[int, int, int]:
    """(limite_70, base_70, media_ventas) para un club."""
    from alpha_football.finanzas import ingresos_esperados
    ing_esp = int(ingresos_esperados(equipo, tipo, division))
    media = ganancia_media_ventas(estado, equipo.nombre)
    base_70 = ing_esp + media
    return int(round(base_70 * TOPE_COSTO_PLANTILLA)), base_70, media


def costo_plantilla_club(estado, equipo) -> tuple[int, int, int, int]:
    """(costo_total, sueldos, amortizacion, comisiones) del año en curso para un club."""
    sueldos = int(masa_salarial_ia(estado, equipo))
    amort = amortizacion_anual_club(estado, equipo.nombre)
    coms = comisiones_club(estado, equipo.nombre)
    return sueldos + amort + coms, sueldos, amort, coms


def registrar_compra_amort(estado, equipo, jugador, precio: int, anios: int) -> int:
    """Registra la amortización de un fichaje (precio repartido en años firmados, máx. 5)."""
    if not estricta(estado) or equipo is None or jugador is None:
        return 0
    precio = int(precio or 0)
    if precio <= 0:
        return 0
    plazo = max(1, min(AMORT_MAX_ANIOS, int(anios or 1)))
    c = _club_datos(estado, equipo.nombre)
    clave = _clave_jugador(jugador)
    c['amortizaciones'][clave] = {'precio': precio, 'pendiente': precio, 'anios': plazo}
    _refrescar_indice_club(estado, equipo.nombre)
    return _cuota_amortizacion(c['amortizaciones'][clave])


def actualizar_amortizacion_renovacion(estado, equipo, jugador, anios: int) -> None:
    """Al renovar un jugador con amortización pendiente, reparte el saldo en el nuevo plazo (máx. 5)."""
    if not estricta(estado) or equipo is None or jugador is None:
        return
    c = _club_datos(estado, equipo.nombre, crear=False)
    amorts = c.get('amortizaciones') if isinstance(c, dict) else None
    clave = _clave_jugador(jugador)
    if isinstance(amorts, dict) and clave in amorts:
        amorts[clave]['anios'] = max(1, min(AMORT_MAX_ANIOS, int(anios or 1)))
        _refrescar_indice_club(estado, equipo.nombre)


def registrar_salida(estado, equipo, jugador, precio: int = 0) -> int:
    """Al vender o salir un jugador: da de baja lo pendiente por amortizar y suma ganancia = precio - pendiente."""
    if not estricta(estado) or equipo is None or jugador is None:
        return 0
    precio = int(precio or 0)
    c = _club_datos(estado, equipo.nombre, crear=precio > 0)
    if not c:
        return 0
    amorts = c.get('amortizaciones')
    clave = _clave_jugador(jugador)
    entrada = amorts.pop(clave, None) if isinstance(amorts, dict) else None
    pendiente_val = int(entrada.get('pendiente', 0) or 0) if isinstance(entrada, dict) else 0
    if precio == 0 and pendiente_val == 0:
        return 0
    ganancia = precio - pendiente_val
    act = _actual_club(estado, equipo.nombre)
    act['ganancia_ventas'] = int(act.get('ganancia_ventas', 0) or 0) + ganancia
    _refrescar_indice_club(estado, equipo.nombre)
    return ganancia


def _avanzar_amortizacion_club(estado, nombre: str) -> int:
    """Cierre anual: consume 1 año de cada amortización activa y devuelve el total del año."""
    c = _club_datos(estado, nombre, crear=False)
    amorts = c.get('amortizaciones') if isinstance(c, dict) else None
    if not isinstance(amorts, dict) or not amorts:
        return 0
    total = 0
    for clave in list(amorts):
        e = amorts[clave]
        cuota = _cuota_amortizacion(e)
        total += cuota
        e['pendiente'] = max(0, int(e.get('pendiente', 0) or 0) - cuota)
        e['anios'] = int(e.get('anios', 1) or 1) - 1
        if e['pendiente'] <= 0 or e['anios'] <= 0:
            amorts.pop(clave, None)
    _refrescar_indice_club(estado, nombre)
    return total


# --- Regla 3: comisiones de agentes -------------------------------------------

def comision_agente(estado, operacion: str, precio: int = 0, salario: int = 0, anios: int = 1) -> int:
    """Devuelve la comisión de agente antes de confirmar (0 fuera de economía estricta).
    operacion: 'compra' (10 % del precio), 'libre' (10 % del contrato), 'renovacion' (5 % del contrato)."""
    if not estricta(estado):
        return 0
    anios = max(1, int(anios or 1))
    if operacion == 'compra':
        return int(round(max(0, int(precio or 0)) * COMISION_COMPRA))
    if operacion == 'libre':
        return int(round(max(0, int(salario or 0)) * anios * COMISION_LIBRE))
    if operacion == 'renovacion':
        return int(round(max(0, int(salario or 0)) * anios * COMISION_RENOVACION))
    return 0


def cobrar_comision(estado, equipo, operacion: str, jugador, precio: int = 0,
                    salario: int = 0, anios: int = 1) -> int:
    """Cobra la comisión del agente al firmar, con movimiento propio en finanzas."""
    com = comision_agente(estado, operacion, precio=precio, salario=salario, anios=anios)
    if com <= 0 or equipo is None:
        return 0
    equipo.balance = int(getattr(equipo, 'balance', 0) or 0) - com
    act = _actual_club(estado, equipo.nombre)
    act['comisiones'] = int(act.get('comisiones', 0) or 0) + com
    _refrescar_indice_club(estado, equipo.nombre)
    if equipo is estado.get('mi_equipo'):
        try:
            from alpha_football.finanzas import anotar_movimiento
            etiqueta = {'compra': "fichaje", 'libre': "agente libre", 'renovacion': "renovación"}.get(operacion, operacion)
            anotar_movimiento(estado, f"Comisión de agente ({etiqueta}) · {_clave_jugador(jugador)}",
                              -com, 'comisiones')
        except Exception as exc:
            logger.error("No se pudo anotar la comisión de agente: %s", exc)
    return com


def antes_de_firmar(estado, operacion: str, jugador, precio: int = 0, salario: int = 0, anios: int = 1) -> tuple:
    """(comisión del agente, % de los ingresos en que quedaría la plantilla) para verlo antes de firmar. () si no es estricta."""
    if not estricta(estado) or not _carrera(estado):
        return ()
    mi, liga = estado['mi_equipo'], estado['liga']
    com = comision_agente(estado, operacion, precio=precio, salario=salario, anios=anios)
    _limite, base, _ = limite_70_club(estado, mi, liga.tipo, liga.division)
    costo = costo_plantilla_club(estado, mi)[0] + int(salario) + com
    if operacion == 'renovacion':
        costo -= int(getattr(jugador, 'salario', 0) or 0)
    elif operacion == 'compra':
        costo += int(precio) // max(1, min(AMORT_MAX_ANIOS, int(anios or 1)))
    return com, costo / max(1, base) * 100


# --- Bloqueos de Regla 2 (70 %) y Regla 5 (caja en rojo) ----------------------

def motivo_bloqueo_rojo(estado) -> str | None:
    """Regla 5: con caja en rojo (desde la 1.ª jornada), no se puede fichar ni pedir préstamos."""
    if not estricta(estado):
        return None
    mi = estado.get('mi_equipo')
    if mi is not None and int(getattr(mi, 'balance', 0) or 0) < 0:
        return "Caja en rojo: no puedes fichar ni pedir préstamos hasta volver a positivo."
    return None


def _motivo_exceso_70(nuevo_costo: int, limite: int, base_70: int) -> str:
    pct = nuevo_costo / max(1, base_70) * 100.0
    return (f"Regla del {int(round(TOPE_COSTO_PLANTILLA * 100))} %: el costo de plantilla subiría a "
            f"{pct:.1f} % (${nuevo_costo / 1e6:.1f}M sobre el límite de ${limite / 1e6:.1f}M).")


def verificar_70_fichaje(estado, precio: int = 0, salario: int = 0, anios: int = 3,
                         libre: bool = False) -> tuple[bool, str]:
    """Comprueba si fichar (compra o libre) mantiene el costo de plantilla <= 70 %."""
    if not estricta(estado) or not _carrera(estado):
        return True, ""
    mi, liga = estado['mi_equipo'], estado['liga']
    _asegurar_gracia_club(estado, mi, liga.tipo, liga.division)
    limite, base_70, _ = limite_70_club(estado, mi, liga.tipo, liga.division)
    costo_actual, _, _, _ = costo_plantilla_club(estado, mi)
    plazo = max(1, min(AMORT_MAX_ANIOS, int(anios or 1)))
    precio = max(0, int(precio or 0))
    salario = max(0, int(salario or 0))
    amort_nueva = (precio // plazo) if (not libre and precio > 0) else 0
    com = comision_agente(estado, 'libre' if (libre or precio == 0) else 'compra',
                          precio=precio, salario=salario, anios=plazo)
    nuevo_costo = costo_actual + salario + amort_nueva + com
    if nuevo_costo > limite:
        return False, _motivo_exceso_70(nuevo_costo, limite, base_70)
    return True, ""


def verificar_70_prestamo(estado, jugador, pct_user: int) -> tuple[bool, str]:
    """Comprueba si pedir un jugador a préstamo mantiene el costo de plantilla <= 70 %."""
    if not estricta(estado) or not _carrera(estado):
        return True, ""
    mi, liga = estado['mi_equipo'], estado['liga']
    _asegurar_gracia_club(estado, mi, liga.tipo, liga.division)
    limite, base_70, _ = limite_70_club(estado, mi, liga.tipo, liga.division)
    costo_actual, _, _, _ = costo_plantilla_club(estado, mi)
    from alpha_football.finanzas import asegurar_contrato
    asegurar_contrato(jugador)
    delta_sueldo = int(getattr(jugador, 'salario', 0) or 0) * max(0, min(100, int(pct_user or 0))) // 100
    nuevo_costo = costo_actual + delta_sueldo
    if nuevo_costo > limite:
        return False, _motivo_exceso_70(nuevo_costo, limite, base_70)
    return True, ""


def puede_renovar(estado, jugador, salario_nuevo: int, anios_nuevos: int) -> tuple[bool, str]:
    """Regla 2: bajar (o mantener) sueldo siempre se puede; subir sueldo no puede pasar del 70 %."""
    if not estricta(estado) or not _carrera(estado):
        return True, ""
    mi, liga = estado['mi_equipo'], estado['liga']
    _asegurar_gracia_club(estado, mi, liga.tipo, liga.division)
    salario_viejo = int(getattr(jugador, 'salario', 0) or 0)
    salario_nuevo = int(salario_nuevo or 0)
    anios_nuevos = max(1, int(anios_nuevos or 1))
    if salario_nuevo <= salario_viejo:
        return True, ""
    limite, base_70, _ = limite_70_club(estado, mi, liga.tipo, liga.division)
    costo_actual, _, _, _ = costo_plantilla_club(estado, mi)
    com = comision_agente(estado, 'renovacion', salario=salario_nuevo, anios=anios_nuevos)
    # Diferencia de amortización si el jugador aún tiene saldo pendiente
    delta_amort = 0
    c = _club_datos(estado, mi.nombre, crear=False)
    amorts = c.get('amortizaciones') if isinstance(c, dict) else None
    clave = _clave_jugador(jugador)
    if isinstance(amorts, dict) and clave in amorts:
        e = amorts[clave]
        cuota_antes = _cuota_amortizacion(e)
        cuota_despues = _cuota_amortizacion({'pendiente': e.get('pendiente', 0),
                                             'anios': min(AMORT_MAX_ANIOS, anios_nuevos)})
        delta_amort = cuota_despues - cuota_antes
    nuevo_costo = costo_actual + (salario_nuevo - salario_viejo) + com + delta_amort
    if nuevo_costo > limite:
        return False, _motivo_exceso_70(nuevo_costo, limite, base_70)
    return True, ""


# --- Reglas 4, 5, 6 y 7 por jornada -------------------------------------------

def _plan_funcionamiento(estado, mi, liga) -> dict:
    """Plan anual de gastos de funcionamiento (funcionamiento_pct() de los ingresos esperados), sin perder pesos."""
    dc = estado.setdefault('datos_carrera', {})
    c = _club_datos(estado, mi.nombre) if estricta(estado) else dc.setdefault('funcionamiento', {})
    temp = int(estado.get('temporada', 1) or 1)
    plan = c.get('funcionamiento_plan')
    if not isinstance(plan, dict) or plan.get('temporada') != temp or plan.get('club', mi.nombre) != mi.nombre:
        total_anual = int(round(ingresos(estado) * funcionamiento_pct()))
        n = max(1, int(getattr(liga, 'num_jornadas', 10) or 10))
        jornada = max(1, int(getattr(liga, 'jornada_actual', 1) or 1))
        # Si llega a mitad de temporada por cambio de club, prorratea las jornadas restantes
        pend = total_anual if jornada <= 1 else int(round(total_anual * max(1, n - jornada + 1) / n))
        plan = c['funcionamiento_plan'] = {
            'temporada': temp, 'club': mi.nombre, 'total': total_anual, 'pendiente': pend, 'pagado': 0, 'ultima_jornada': 0
        }
    return plan


def cobrar_funcionamiento(estado, n_jornadas: int) -> int:
    """Lo que cuesta operar el club (personal, viajes, luz) en una jornada: realista y estricta. Una vez por jornada."""
    if not realista(estado) or not _carrera(estado):
        return 0
    from alpha_football.finanzas import anotar_movimiento
    mi, liga = estado['mi_equipo'], estado['liga']
    jornada = int(getattr(liga, 'jornada_actual', 1) or 1)
    n = max(1, int(n_jornadas or getattr(liga, 'num_jornadas', 10) or 10))
    estrena = not estricta(estado) and 'funcionamiento' not in estado['datos_carrera']
    plan = _plan_funcionamiento(estado, mi, liga)
    if plan.get('ultima_jornada') == jornada or int(plan.get('pendiente', 0) or 0) <= 0:
        return 0
    cobro = int(plan['pendiente']) // max(1, n - jornada + 1)
    plan.update(pendiente=int(plan['pendiente']) - cobro, pagado=int(plan.get('pagado', 0) or 0) + cobro, ultima_jornada=jornada)
    mi.balance = int(mi.balance) - cobro
    anotar_movimiento(estado, f"Funcionamiento del club · jornada {jornada}", -cobro, 'funcionamiento')
    if estrena:
        try:
            from alpha_football import correo as C
            C.enviar(estado, 'directiva', "Lo que cuesta abrir el club",
                     f"Personal, viajes, luz y agua: mantener el club cuesta ${plan['total'] / 1e6:.1f}M al año, el "
                     f"{round(funcionamiento_pct() * 100)} % de lo que se espera que gane. Sale de la caja en cada jornada de liga, "
                     f"unos ${cobro / 1e6:.1f}M. Los demás clubes también lo pagan.",
                     C.accion('finanzas_screen', "VER FINANZAS"))
        except Exception as exc:
            logger.error("No se pudo avisar el gasto de funcionamiento: %s", exc)
    return cobro


def funcionamiento_info(estado) -> tuple[int, int]:
    """(lo que cuesta al año, lo pagado esta temporada); (0, 0) en holgada."""
    if not realista(estado) or not _carrera(estado):
        return 0, 0
    if estricta(estado):
        plan = _plan_funcionamiento(estado, estado['mi_equipo'], estado['liga'])
        return int(plan['total']), int(_actual_club(estado, estado['mi_equipo'].nombre).get('funcionamiento', 0) or 0)
    plan = (estado['datos_carrera'].get('funcionamiento') or {}).get('funcionamiento_plan') or {}
    if plan.get('temporada') != int(estado.get('temporada', 1) or 1) or plan.get('club') != estado['mi_equipo'].nombre:
        return funcionamiento_anual(ingresos(estado)), 0
    return int(plan['total']), int(plan.get('pagado', 0) or 0)


def jornada_estricta(estado, n_jornadas: int) -> dict:
    """Reglas 4 y 5: cobra el funcionamiento por jornada (sin perder pesos) y los intereses del rojo."""
    if not estricta(estado) or not _carrera(estado):
        return {'funcionamiento': 0, 'intereses': 0}
    from alpha_football.finanzas import anotar_movimiento
    mi, liga = estado['mi_equipo'], estado['liga']
    _asegurar_gracia_club(estado, mi, liga.tipo, liga.division)
    jornada = int(getattr(liga, 'jornada_actual', 1) or 1)
    n = max(1, int(n_jornadas or getattr(liga, 'num_jornadas', 10) or 10))
    act = _actual_club(estado, mi.nombre)
    act['ingresos_esperados'] = ingresos(estado)

    # Regla 4: funcionamiento del club, repartido sin pérdida por redondeo
    func_cobrado = cobrar_funcionamiento(estado, n)
    act['funcionamiento'] = int(act.get('funcionamiento', 0) or 0) + func_cobrado

    # Regla 5: intereses del 12 % anual por jornada si la caja está en rojo
    interes = 0
    if int(mi.balance) < 0:
        interes = int(round(abs(int(mi.balance)) * INTERES_ROJO_ANUAL / n))
        if interes > 0:
            mi.balance = int(mi.balance) - interes
            act['intereses'] = int(act.get('intereses', 0) or 0) + interes
            anotar_movimiento(estado, f"Intereses por caja en rojo · jornada {jornada}", -interes, 'intereses')
    return {'funcionamiento': func_cobrado, 'intereses': interes}


def despues_jornada_estricta(estado) -> None:
    """Reglas 5, 6 y 7 tras actualizar jornadas_en_rojo en procesar_jornada."""
    if not estricta(estado) or not _carrera(estado):
        return
    mi, liga = estado['mi_equipo'], estado['liga']
    dc = estado.setdefault('datos_carrera', {})
    c = _club_datos(estado, mi.nombre)
    n_rojo = int(dc.get('jornadas_en_rojo', 0) or 0)
    c['jornadas_en_rojo'] = n_rojo

    # Regla 5: 2.ª jornada seguida en rojo -> impago de nómina, baja moral de la plantilla
    if int(mi.balance) < 0 and n_rojo >= 2:
        try:
            from alpha_football.prensa import mover_moral
            mover_moral(mi.jugadores, MORAL_IMPAGO_NOMINA)
        except Exception as exc:
            logger.error("No se pudo bajar la moral por impago de nómina: %s", exc)
        try:
            from alpha_football import correo as C
            C.enviar(estado, 'directiva', "Impago de nómina",
                     f"Tras {n_rojo} jornadas seguidas en rojo, el club no pagó la nómina a tiempo. "
                     "La moral de la plantilla ha caído.",
                     C.accion('finanzas_screen', "VER FINANZAS"))
        except Exception as exc:
            logger.error("No se pudo avisar el impago de nómina: %s", exc)

    # Regla 6: insolvencia en curso si el rojo supera el 25 % de los ingresos anuales
    ing_esp = ingresos(estado)
    if int(mi.balance) < -int(ing_esp * INSOLVENCIA_ROJO_PCT):
        aplicar_insolvencia(estado, al_cierre=False)

    # Regla 7: aviso a mitad de temporada si las 3 últimas van camino a perder > 35 %
    _revisar_aviso_perdidas(estado)


def _revisar_aviso_perdidas(estado) -> None:
    mi, liga = estado['mi_equipo'], estado['liga']
    temp = int(estado.get('temporada', 1) or 1)
    c = _club_datos(estado, mi.nombre)
    if c.get('aviso_perdidas_temp') == temp:
        return
    n = max(1, int(getattr(liga, 'num_jornadas', 10) or 10))
    jornada = int(getattr(liga, 'jornada_actual', 1) or 1)
    if jornada < max(1, n // 2):
        return
    proy = _resultado_proyectado(estado)
    anteriores = [int(h.get('resultado', 0) or 0) for h in (c.get('cuentas_hist') or [])[-2:]]
    suma_3 = sum(anteriores) + proy
    permitida = int(round(ingresos(estado) * PERDIDA_3_ANIOS_PCT))
    if suma_3 < -permitida:
        c['aviso_perdidas_temp'] = temp
        try:
            from alpha_football import correo as C
            C.enviar(estado, 'directiva', "Aviso por pérdidas acumuladas",
                     f"Con este ritmo el acumulado de 3 temporadas llegaría a −${abs(suma_3) / 1e6:.1f}M, "
                     f"por encima del límite permitido de ${permitida / 1e6:.1f}M. Si cierras así, "
                     f"perderás {PUNTOS_PERDIDAS_3_ANIOS} puntos.",
                     C.accion('finanzas_screen', "VER FINANZAS"))
        except Exception as exc:
            logger.error("No se pudo enviar el aviso de pérdidas a 3 años: %s", exc)


# --- Reglas 6 y 10: tope de 18 puntos, insolvencia y sanción de liga ----------

def aplicar_puntos_sancion(equipo, puntos: int) -> int:
    """Regla 10: resta puntos sin superar el tope de 18 por temporada en el club."""
    if equipo is None or int(puntos or 0) <= 0:
        return 0
    actual = int(getattr(equipo, 'sancion_puntos', 0) or 0)
    restar = max(0, min(int(puntos), TOPE_PUNTOS_SANCION - actual))
    if restar <= 0:
        return 0
    equipo.puntos = int(getattr(equipo, 'puntos', 0) or 0) - restar
    equipo.sancion_puntos = actual + restar
    return restar


def _registrar_ban_club(estado, club_nombre: str, desde: int, hasta: int, motivo: str,
                        multa: int = 0, salud_mala: bool = False, multa_estado: str | None = None,
                        puntos: int = 0) -> dict:
    """Guarda o fusiona la prohibición de fichar en el club y en datos_carrera['sancion_liga']."""
    c = _club_datos(estado, club_nombre)
    prev = c.get('sancion') if isinstance(c.get('sancion'), dict) else None
    dc = estado.setdefault('datos_carrera', {})
    sl = dc.get('sancion_liga') if isinstance(dc.get('sancion_liga'), dict) and dc['sancion_liga'].get('club') == club_nombre else None
    base_s = sl or prev or {}
    nuevo_desde = min(int(base_s.get('temporada') or desde), int(desde)) if base_s else int(desde)
    nuevo_hasta = max(int(base_s.get('hasta') or base_s.get('temporada') or hasta), int(hasta)) if base_s else int(hasta)
    s = {
        'club': club_nombre,
        'temporada': nuevo_desde,
        'hasta': nuevo_hasta,
        'masa': int(base_s.get('masa', 0) or 0),
        'tope': int(base_s.get('tope', 0) or 0),
        'salud_mala': bool(salud_mala or base_s.get('salud_mala')),
        'multa': max(int(multa or 0), int(base_s.get('multa', 0) or 0)),
        'multa_estado': multa_estado or base_s.get('multa_estado'),
        'puntos': max(int(puntos or 0), int(base_s.get('puntos', 0) or 0)),
        'origen': 'estricta',
        'motivo': motivo,
    }
    c['sancion'] = dict(s)
    if getattr(estado.get('mi_equipo'), 'nombre', None) == club_nombre:
        dc['sancion_liga'] = s
    return s


def aplicar_insolvencia(estado, al_cierre: bool = False, temporada_insolvencia: int | None = None) -> bool:
    """Regla 6: −12 pts (una vez por temporada; si es al cierre, en la siguiente) y sin fichar
    hasta terminar la temporada siguiente. 2.ª insolvencia en 3 temporadas con el mismo club: despido."""
    if not estricta(estado) or not _carrera(estado):
        return False
    mi = estado['mi_equipo']
    temp_actual = int(estado.get('temporada', 1) or 1)
    temp_hecho = int(temporada_insolvencia if temporada_insolvencia is not None
                     else (temp_actual - 1 if al_cierre else temp_actual))
    c = _club_datos(estado, mi.nombre)
    hist = [int(t) for t in (c.get('insolvencias') or [])]
    if temp_hecho in hist:
        return False
    hist.append(temp_hecho)
    c['insolvencias'] = hist[-5:]

    # Los puntos se aplican ahora: si es en curso, en la actual; si es al cierre, ya estamos en la siguiente
    restados = aplicar_puntos_sancion(mi, PUNTOS_INSOLVENCIA)
    hasta_ban = temp_actual if al_cierre else temp_actual + 1
    _registrar_ban_club(estado, mi.nombre, temp_actual, hasta_ban,
                        motivo="Insolvencia financiera", puntos=restados)

    recientes = [t for t in hist if temp_hecho - t < INSOLVENCIA_VENTANA_ANIOS]
    if len(recientes) >= 2:
        try:
            from alpha_football.directiva import marcar_despido
            marcar_despido(estado, f"Insolvencia reiterada: segunda en {INSOLVENCIA_VENTANA_ANIOS} temporadas "
                                   f"con {mi.nombre} (${mi.balance / 1e6:.1f}M).")
        except Exception as exc:
            logger.error("No se pudo marcar despido por insolvencia reiterada: %s", exc)
    elif not estado.get('despido_pendiente'):
        try:
            from alpha_football import correo as C
            cuando = "esta temporada" if al_cierre else "esta temporada y la próxima"
            C.enviar(estado, 'directiva', "Insolvencia financiera",
                     f"El club entró en insolvencia (−${abs(mi.balance) / 1e6:.1f}M). "
                     f"La liga resta {restados} puntos y prohíbe fichar durante {cuando}. "
                     f"Una segunda insolvencia en {INSOLVENCIA_VENTANA_ANIOS} temporadas supone el despido.",
                     C.accion('finanzas_screen', "VER FINANZAS"))
        except Exception as exc:
            logger.error("No se pudo avisar la insolvencia: %s", exc)
    return True


# --- Reglas 2 y 7 al cierre del usuario ---------------------------------------

def _resultado_temporada_datos(estado, temporada: int, nombre: str) -> tuple[int, dict]:
    """Calcula el resultado contable de `temporada` (sin obras de ciudad ni cantera)."""
    from alpha_football.finanzas import libro_de
    lib = libro_de(estado, temporada)
    c = _club_datos(estado, nombre, crear=False)
    act = c.get('actual') if isinstance(c.get('actual'), dict) else {}
    ing_reales = (int(lib.get('taquilla', 0) or 0) + int(lib.get('patrocinio', 0) or 0)
                  + int(lib.get('camisetas', 0) or 0) + max(0, int(lib.get('premios', 0) or 0))
                  + int(act.get('tv', 0) or 0))
    sueldos_pagados = int(lib.get('salarios', 0) or 0)
    amort = amortizacion_anual_club(estado, nombre)
    comisiones = int(act.get('comisiones', 0) or 0)
    func = int(act.get('funcionamiento', 0) or 0)
    intereses = int(act.get('intereses', 0) or 0)
    multas = int(act.get('multas', 0) or 0)
    ganancia_ventas = int(act.get('ganancia_ventas', 0) or 0)
    resultado = ing_reales + ganancia_ventas - sueldos_pagados - amort - comisiones - func - intereses - multas
    detalle = {
        'temporada': int(temporada),
        'ingresos': ing_reales,
        'ganancia_ventas': ganancia_ventas,
        'sueldos': sueldos_pagados,
        'amortizacion': amort,
        'comisiones': comisiones,
        'funcionamiento': func,
        'intereses': intereses,
        'multas': multas,
        'resultado': resultado,
    }
    return resultado, detalle


def _resultado_proyectado(estado) -> int:
    """Proyecta el resultado contable al cierre de la temporada en curso."""
    mi, liga = estado['mi_equipo'], estado['liga']
    temp = int(estado.get('temporada', 1) or 1)
    n = max(1, int(getattr(liga, 'num_jornadas', 10) or 10))
    jornada = max(0, int(getattr(liga, 'jornada_actual', 1) or 1))
    restantes = max(0, n - jornada)
    res_hoy, det = _resultado_temporada_datos(estado, temp, mi.nombre)
    ing_esp = ingresos(estado)
    from alpha_football.finanzas import masa_salarial
    masa = masa_salarial(mi, estado)
    ing_rest = int(ing_esp * restantes / n)
    sueldos_rest = int(masa * restantes / n)
    plan = _plan_funcionamiento(estado, mi, liga)
    func_rest = int(plan.get('pendiente', 0) or 0)
    return res_hoy + ing_rest - sueldos_rest - func_rest


def evaluar_cierre_usuario(estado, obj: dict, posicion: int, monto_dir: int,
                           fallos_fin: list, sancion_prev: dict | None) -> dict | None:
    """Cierre en directiva.evaluar_temporada: evalúa 70 %/85 % y unifica con sancion_liga."""
    if not estricta(estado) or not _carrera(estado):
        return sancion_prev
    mi, liga = estado['mi_equipo'], estado['liga']
    temp_fin = int(obj.get('temporada') or estado.get('temporada', 1) or 1)
    c = _club_datos(estado, mi.nombre)
    if c.get('cierre_evaluado_temp') == temp_fin:
        return sancion_prev
    c['cierre_evaluado_temp'] = temp_fin
    _asegurar_gracia_club(estado, mi, liga.tipo, liga.division)
    act = _actual_club(estado, mi.nombre)
    act['ingresos_esperados'] = ingresos(estado)
    if int(monto_dir or 0) < 0:
        act['multas'] = int(act.get('multas', 0) or 0) + abs(int(monto_dir))

    limite, base_70, _ = limite_70_club(estado, mi, liga.tipo, liga.division)
    costo, _, _, _ = costo_plantilla_club(estado, mi)
    ratio = costo / max(1, base_70)
    en_gracia = _en_gracia(c, temp_fin, costo, limite)

    sancion_final = sancion_prev
    multa_sl = int((sancion_prev or {}).get('multa', 0) or 0)
    multa_70 = max(0, costo - limite) if (not en_gracia and costo > limite) else 0
    umbral_85 = int(round(base_70 * UMBRAL_SANCION_GRAVE))
    grave_85 = (not en_gracia) and (costo > umbral_85)

    if multa_70 > 0:
        fallos_fin.append(f"costo de plantilla {ratio * 100:.1f} % sobre el límite del {int(TOPE_COSTO_PLANTILLA * 100)} %")
        multa_total = max(multa_70, multa_sl)
        # Se cobra una sola multa, la mayor
        if multa_70 >= multa_sl:
            mi.balance = int(mi.balance) - multa_70
            act['multas'] = int(act.get('multas', 0) or 0) + multa_70
            try:
                from alpha_football.finanzas import anotar_movimiento
                anotar_movimiento(estado, f"Multa por exceso del {int(TOPE_COSTO_PLANTILLA * 100)} %", -multa_70, 'multas')
            except Exception as exc:
                logger.error("No se pudo anotar la multa del 70 %%: %s", exc)
            if sancion_prev is not None:
                sancion_prev['multa'] = multa_70
                sancion_prev['salud_mala'] = False
                sancion_prev['multa_estado'] = 'pagada'
        else:
            # Gana la multa de sancion_liga; se cobrará en cobrar_multa sin duplicar
            act['multas'] = int(act.get('multas', 0) or 0) + multa_sl

        if grave_85:
            c['pendiente_puntos'] = int(c.get('pendiente_puntos', 0) or 0) + PUNTOS_EXCESO_85
            c['pendiente_puntos_temp'] = temp_fin + 1
            sancion_final = _registrar_ban_club(
                estado, mi.nombre, temp_fin + 1, temp_fin + 1,
                motivo=f"Costo de plantilla {ratio * 100:.1f} % (>{int(UMBRAL_SANCION_GRAVE * 100)} %)",
                multa=multa_total,
                salud_mala=bool(sancion_prev and multa_sl > multa_70),
                multa_estado='pagada' if multa_70 >= multa_sl else None,
                puntos=PUNTOS_EXCESO_85,
            )
            try:
                from alpha_football import correo as C
                C.enviar(estado, 'directiva', "Sanción por superar el 85 %",
                         f"Tu costo de plantilla cerró en {ratio * 100:.1f} %. Se impone multa de "
                         f"${multa_total / 1e6:.1f}M, −{PUNTOS_EXCESO_85} puntos y una temporada sin fichar.",
                         C.accion('finanzas_screen', "VER FINANZAS"))
            except Exception as exc:
                logger.error("No se pudo avisar la sanción del 85 %%: %s", exc)
        else:
            try:
                from alpha_football import correo as C
                C.enviar(estado, 'directiva', "Multa por regla del 70 %",
                         f"Tu costo de plantilla cerró en {ratio * 100:.1f} %. "
                         f"Se aplica una multa igual al exceso: ${multa_total / 1e6:.1f}M.",
                         C.accion('finanzas_screen', "VER FINANZAS"))
            except Exception as exc:
                logger.error("No se pudo avisar la multa del 70 %%: %s", exc)
    elif sancion_prev is not None:
        # Solo falló el tope de la directiva: respaldamos la sanción en el club
        c['sancion'] = dict(sancion_prev)
        if multa_sl > 0:
            act['multas'] = int(act.get('multas', 0) or 0) + multa_sl
    return sancion_final


def cerrar_temporada_usuario(estado, cerrada: int) -> None:
    """Cierre en finanzas.cierre_temporada (tras reiniciar_ligas): guarda cuentas a 3 años,
    avanza amortización, aplica puntos pendientes (>85 % y pérdidas 3 años) e insolvencia al cierre."""
    if not estricta(estado) or not _carrera(estado):
        return
    mi = estado['mi_equipo']
    temp_nueva = int(estado.get('temporada', 1) or 1)
    c = _club_datos(estado, mi.nombre)
    if c.get('cierre_cerrado_temp') == cerrada:
        return
    c['cierre_cerrado_temp'] = cerrada

    # 1. Guardar resultado contable de la temporada cerrada (solo las 3 últimas)
    res_anio, detalle = _resultado_temporada_datos(estado, cerrada, mi.nombre)
    hist = [h for h in (c.get('cuentas_hist') or []) if isinstance(h, dict) and h.get('temporada') != cerrada]
    hist.append(detalle)
    c['cuentas_hist'] = hist[-VENTAS_ANIOS_MEDIA:]
    ing_ref = int((c.get('actual') or {}).get('ingresos_esperados', 0) or 0) or ingresos(estado)

    # 2. Avanzar amortización anual y reiniciar acumuladores para la nueva temporada
    _avanzar_amortizacion_club(estado, mi.nombre)
    c['actual'] = _nuevo_actual(temp_nueva)
    c.pop('funcionamiento_plan', None)
    _refrescar_indice_club(estado, mi.nombre)

    # 3. Aplicar puntos pendientes de >85 % (respetando tope de 18)
    if int(c.get('pendiente_puntos', 0) or 0) > 0 and int(c.get('pendiente_puntos_temp', 0) or 0) == temp_nueva:
        aplicar_puntos_sancion(mi, int(c['pendiente_puntos']))
        c['pendiente_puntos'] = 0
        c['pendiente_puntos_temp'] = 0

    # 4. Regla 7: pérdidas acumuladas de las 3 últimas temporadas > 35 % de ingresos de un año
    suma_3 = sum(int(h.get('resultado', 0) or 0) for h in c['cuentas_hist'][-VENTAS_ANIOS_MEDIA:])
    permitida = int(round(ing_ref * PERDIDA_3_ANIOS_PCT))
    if suma_3 < -permitida:
        restados = aplicar_puntos_sancion(mi, PUNTOS_PERDIDAS_3_ANIOS)
        if restados and not estado.get('despido_pendiente'):
            try:
                from alpha_football import correo as C
                C.enviar(estado, 'directiva', "Sanción por pérdidas en tres años",
                         f"El acumulado de las últimas {len(c['cuentas_hist'])} temporadas es "
                         f"−${abs(suma_3) / 1e6:.1f}M (límite: ${permitida / 1e6:.1f}M). "
                         f"La liga resta {restados} puntos esta temporada.",
                         C.accion('finanzas_screen', "VER FINANZAS"))
            except Exception as exc:
                logger.error("No se pudo avisar la sanción por pérdidas en 3 años: %s", exc)

    # 5. Regla 6: cerrar la temporada en rojo -> insolvencia (reemplaza los 6 pts de quiebra)
    if int(mi.balance) < 0:
        aplicar_insolvencia(estado, al_cierre=True, temporada_insolvencia=cerrada)


# --- Regla 10: cambio de club -------------------------------------------------

def al_cambiar_club(estado, viejo, nuevo) -> None:
    """Guarda cuentas, deudas y sanciones en el club viejo y carga las del club nuevo."""
    if not estricta(estado):
        return
    dc = estado.setdefault('datos_carrera', {})
    if viejo is not None:
        cv = _club_datos(estado, viejo.nombre)
        cv['jornadas_en_rojo'] = int(dc.get('jornadas_en_rojo', 0) or 0)
        sl = dc.get('sancion_liga')
        if isinstance(sl, dict) and sl.get('club') == viejo.nombre:
            cv['sancion'] = dict(sl)
        if dc.get('espaldarazo_bloqueado'):
            cv['prestamo_bloqueado'] = int(dc.get('espaldarazo_bloqueado', 0) or 0)
        esp = ((dc.get('objetivo') or {}).get('espaldarazo')) or {}
        if esp.get('deuda'):
            cv['deuda_banco_pendiente'] = int(cv.get('deuda_banco_pendiente', 0) or 0) + int(esp['deuda'])

    if nuevo is not None:
        cn = _club_datos(estado, nuevo.nombre)
        dc['jornadas_en_rojo'] = int(cn.get('jornadas_en_rojo', 0) or 0)
        if isinstance(cn.get('sancion'), dict):
            dc['sancion_liga'] = dict(cn['sancion'])
        elif isinstance(dc.get('sancion_liga'), dict) and dc['sancion_liga'].get('club') != nuevo.nombre:
            dc.pop('sancion_liga', None)
        if cn.get('prestamo_bloqueado'):
            dc['espaldarazo_bloqueado'] = int(cn['prestamo_bloqueado'])
        else:
            dc.pop('espaldarazo_bloqueado', None)


# --- Regla 9: economía estricta para clubes de la IA --------------------------

def funcionamiento_anual(ing_esp: int) -> int:
    return int(round(int(ing_esp or 0) * funcionamiento_pct()))


def cuentas_ia_estricta(estado, eq, tipo: str, division: int) -> tuple[int, int, int, int, int]:
    """(ingresos_esp, gasto_operativo, margen, costo_70, limite_70) de un club de la IA."""
    from alpha_football.finanzas import ingresos_esperados
    from alpha_football.mercado_ia import VARIACION_INGRESOS_IA
    nombre = eq.nombre
    ing_esp = int(ingresos_esperados(eq, tipo, division))
    sueldos = int(masa_salarial_ia(estado, eq))
    dt_idx = estado.get('_economia_dt_sueldo_ia')
    if dt_idx is not None:
        s_dt = int(dt_idx.get(nombre, 0) or 0)
    else:
        from alpha_football.entrenadores import dt_de, sueldo as sueldo_dt
        s_dt = int(sueldo_dt(dt_de(estado, eq)))
    func = funcionamiento_anual(ing_esp)
    gasto = sueldos + s_dt + func
    fondo = _aporte_estricta(ing_esp, tipo)
    margen = int(getattr(eq, 'balance', 0) or 0) + int(ing_esp * VARIACION_INGRESOS_IA[0]) + fondo - gasto
    amort = amortizacion_anual_club(estado, nombre)
    coms = comisiones_club(estado, nombre)
    costo_70 = sueldos + amort + coms
    media = ganancia_media_ventas(estado, nombre)
    limite_70 = int(round((ing_esp + media) * TOPE_COSTO_PLANTILLA))
    return ing_esp, gasto, margen, costo_70, limite_70


def necesita_sanear_ia(estado, eq, tipo: str, division: int) -> bool:
    """En estricta, la IA sanea si no llega a gastos o si supera el 70 %."""
    ing_esp, gasto, margen, costo_70, limite_70 = cuentas_ia_estricta(estado, eq, tipo, division)
    return gasto > ing_esp + _aporte_estricta(ing_esp, tipo) or margen < 0 or costo_70 > limite_70


def puede_comprar_ia(estado, comprador, tipo_c: str, div_c: int, precio: int, sueldo_j: int,
                     anios: int = 3, libre: bool = False) -> bool:
    """Comprueba reglas 2 y 3 (70 % + comisión + caja) para una compra o libre de la IA."""
    if not estricta(estado):
        return True
    ing_esp, gasto, margen, costo_70, limite_70 = cuentas_ia_estricta(estado, comprador, tipo_c, div_c)
    if costo_70 > limite_70:
        return False
    plazo = max(1, min(AMORT_MAX_ANIOS, int(anios or 3)))
    precio = max(0, int(precio or 0))
    sueldo_j = max(0, int(sueldo_j or 0))
    com = comision_agente(estado, 'libre' if (libre or precio == 0) else 'compra',
                          precio=precio, salario=sueldo_j, anios=plazo)
    if precio + com > int(getattr(comprador, 'balance', 0) or 0):
        return False
    if precio + com + sueldo_j > margen:
        return False
    amort_nueva = (precio // plazo) if (not libre and precio > 0) else 0
    if costo_70 + sueldo_j + amort_nueva + com > limite_70:
        return False
    return True


def registrar_compra_ia(estado, comprador, jugador, precio: int, anios: int | None = None,
                        libre: bool = False) -> int:
    """Aplica comisiones y amortización cuando un club de la IA ficha (compra o libre)."""
    if not estricta(estado) or comprador is None or jugador is None:
        return 0
    if anios is None:
        anios = max(2, int(getattr(jugador, 'contrato_anios', 3) or 3))
    plazo = max(1, min(AMORT_MAX_ANIOS, int(anios)))
    if not libre and int(precio or 0) > 0:
        jugador.contrato_anios = max(int(getattr(jugador, 'contrato_anios', 0) or 0), plazo)
    com = cobrar_comision(estado, comprador, 'libre' if (libre or int(precio or 0) <= 0) else 'compra',
                          jugador, precio=int(precio or 0),
                          salario=int(getattr(jugador, 'salario', 0) or 0), anios=plazo)
    if not libre and int(precio or 0) > 0:
        registrar_compra_amort(estado, comprador, jugador, int(precio), plazo)
    return com


def cierre_ia_estricta(estado, eq, tipo: str, division: int, ingreso_real: int, ing_esp: int,
                       sueldos: int | None = None) -> bool:
    """Cierre anual de un club de la IA en estricta (reglas 1, 2, 4 y 6). Devuelve True si entra en insolvencia."""
    _asegurar_gracia_club(estado, eq, tipo, division)
    temporada = int(estado.get('temporada', 1) or 1)
    temp_cerrada = max(1, temporada - 1)
    c = _club_datos(estado, eq.nombre)
    if sueldos is None:
        sueldos = int(masa_salarial_ia(estado, eq))

    # Regla 4: gasto anual de funcionamiento + deuda bancaria pendiente si cambió de técnico
    func = funcionamiento_anual(ing_esp)
    deuda_pend = int(c.pop('deuda_banco_pendiente', 0) or 0)
    eq.balance = int(getattr(eq, 'balance', 0) or 0) - func - deuda_pend

    # Regla 2: auditoría 70 % / 85 % (con periodo de gracia inicial)
    media = ganancia_media_ventas(estado, eq.nombre)
    base_70 = int(ing_esp) + media
    limite_70 = int(round(base_70 * TOPE_COSTO_PLANTILLA))
    costo_70 = sueldos + amortizacion_anual_club(estado, eq.nombre) + comisiones_club(estado, eq.nombre)
    if not _en_gracia(c, temp_cerrada, costo_70, limite_70) and costo_70 > limite_70:
        exceso = costo_70 - limite_70
        eq.balance -= exceso
        if costo_70 > int(round(base_70 * UMBRAL_SANCION_GRAVE)):
            aplicar_puntos_sancion(eq, PUNTOS_EXCESO_85)
            eq.sin_fichajes_hasta = max(int(getattr(eq, 'sin_fichajes_hasta', 0) or 0), temporada)

    # Guardar ganancia de ventas del año (3 últimas) y avanzar amortización
    act = _actual_club(estado, eq.nombre)
    hist = list(c.get('cuentas_hist') or [])
    hist.append({'temporada': temp_cerrada, 'ganancia_ventas': int(act.get('ganancia_ventas', 0) or 0),
                 'resultado': int(ingreso_real) + int(act.get('ganancia_ventas', 0) or 0) - sueldos - func})
    c['cuentas_hist'] = hist[-VENTAS_ANIOS_MEDIA:]
    _avanzar_amortizacion_club(estado, eq.nombre)
    c['actual'] = _nuevo_actual(temporada)
    _refrescar_indice_club(estado, eq.nombre)

    # Regla 6: cerrar en rojo (o rojo > 25 %) -> insolvencia
    return int(eq.balance) < 0


# --- Datos para pantallas y helpers de finanzas_comun -------------------------

def deuda_estimada(estado) -> int:
    """Devolución esperada del préstamo del banco (125 % si hoy incumple la meta, 110 % si cumple)."""
    if not estricta(estado) or not _carrera(estado):
        from alpha_football import directiva as D
        return D.deuda_espaldarazo(estado)
    from alpha_football import directiva as D
    dc = estado.get('datos_carrera') or {}
    obj = dc.get('objetivo') or {}
    esp = obj.get('espaldarazo') or {}
    if not esp:
        return 0
    mi, liga = estado['mi_equipo'], estado['liga']
    mios = [p for p in getattr(liga, 'calendario', []) or [] if mi.id in (p.local_id, p.visitante_id)]
    jugados = sum(1 for p in mios if p.jugado)
    fallo_liga = False
    if jugados > 0 and esp.get('liga'):
        orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
        pos = next((i + 1 for i, e in enumerate(orden) if e is mi or e.id == mi.id), len(orden))
        fallo_liga = pos > int(obj.get('pos_max', 99))
    fase = esp.get('fase')
    fallo_copa = False
    if fase and not D._copa_en_juego(estado):
        fallo_copa = D._indice_fase_copa(estado.get('copa_mejor_fase_temp') or 'Fase de liga') < D._indice_fase_copa(fase)
    if fallo_liga or fallo_copa:
        return int(esp.get('devolucion_fallo', esp.get('deuda', 0)) or 0)
    return int(esp.get('deuda', 0) or 0)


def ajuste_proyeccion(estado, saldo: int, restantes: int, n_jornadas: int) -> int:
    """Ajuste neto a la proyección de caja: +TV pendiente − funcionamiento − intereses (estos, solo en estricta)."""
    if not realista(estado) or not _carrera(estado):
        return 0
    mi, liga = estado['mi_equipo'], estado['liga']
    tv_pend = int((_television(estado).get(mi.nombre) or {}).get('pendiente', 0) or 0)
    if estricta(estado) or funcionamiento_info(estado)[1]:
        func_pend = int(_plan_funcionamiento(estado, mi, liga).get('pendiente', 0) or 0)
    else:                                                # aún no se ha cobrado: solo las jornadas que faltan
        func_pend = funcionamiento_anual(ingresos(estado)) * int(restantes) // max(1, int(n_jornadas))
    intereses_est = 0
    if estricta(estado) and int(saldo) < 0 and int(restantes) > 0:
        intereses_est = int(round(abs(int(saldo)) * INTERES_ROJO_ANUAL * int(restantes) / max(1, int(n_jornadas))))
    return tv_pend - func_pend - intereses_est


def cuentas_estrictas(estado) -> dict:
    """Resumen completo de cuentas estrictas para las pantallas. {} si no es estricta."""
    if not estricta(estado) or not _carrera(estado):
        return {}
    mi, liga = estado['mi_equipo'], estado['liga']
    _asegurar_gracia_club(estado, mi, liga.tipo, liga.division)
    temp = int(estado.get('temporada', 1) or 1)
    c = _club_datos(estado, mi.nombre)
    ing_esp = ingresos(estado)
    limite, base_70, media_ventas = limite_70_club(estado, mi, liga.tipo, liga.division)
    costo, sueldos, amort, comisiones = costo_plantilla_club(estado, mi)
    porcentaje = round(costo / max(1, base_70) * 100.0, 1)
    margen_fichar = max(0, limite - costo)
    plan = _plan_funcionamiento(estado, mi, liga)
    func_anual = int(plan.get('total', funcionamiento_anual(ing_esp)) or 0)
    res_actual, det = _resultado_temporada_datos(estado, temp, mi.nombre)
    anteriores = [int(h.get('resultado', 0) or 0) for h in (c.get('cuentas_hist') or [])[-2:]]
    perdida_permitida = int(round(ing_esp * PERDIDA_3_ANIOS_PCT))
    jornadas_rojo = int((estado.get('datos_carrera') or {}).get('jornadas_en_rojo', 0) or 0)

    sanciones = []
    try:
        from alpha_football import sancion_liga as SL
        sl = SL.activa(estado)
        if sl:
            sanciones.append({'tipo': 'sin_fichar', 'motivo': sl.get('motivo') or "Sanción de la liga",
                              'hasta': int(sl.get('hasta') or sl.get('temporada') or temp)})
    except Exception as exc:
        logger.error("No se pudo leer la sanción vigente para cuentas_estrictas: %s", exc)
    pts_sanc = int(getattr(mi, 'sancion_puntos', 0) or 0)
    if pts_sanc > 0:
        sanciones.append({'tipo': 'puntos', 'puntos': pts_sanc, 'motivo': f"−{pts_sanc} puntos esta temporada"})
    if jornadas_rojo >= 1 or int(mi.balance) < 0:
        sanciones.append({'tipo': 'rojo', 'jornadas': jornadas_rojo, 'motivo': "Caja en rojo: sin fichajes"})

    return {
        'ingresos': ing_esp,
        'ingresos_reales': det['ingresos'],
        'sueldos': sueldos,
        'amortizacion': amort,
        'comisiones': comisiones,
        'funcionamiento': func_anual,
        'funcionamiento_pagado': det['funcionamiento'],
        'funcionamiento_pendiente': int(plan.get('pendiente', 0) or 0),
        'intereses': det['intereses'],
        'multas': det['multas'],
        'ganancia_ventas': det['ganancia_ventas'],
        'ganancia_ventas_media': media_ventas,
        'costo_plantilla': costo,
        'porcentaje': porcentaje,
        'limite': limite,
        'margen_fichar': margen_fichar,
        'resultado_temporada': res_actual,
        'resultados_anteriores': anteriores,
        'resultado_tres_anios': sum(anteriores) + res_actual,
        'perdida_permitida': perdida_permitida,
        'jornadas_en_rojo': jornadas_rojo,
        'en_gracia': _en_gracia(c, temp, costo, limite),
        'sanciones': sanciones,
    }
