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


def _carrera(estado):
    return bool(estado and estado.get('mi_equipo') is not None and estado.get('liga') is not None
                and not estado.get('torneo_libre') and not estado.get('reto_partido'))


def realista(estado) -> bool:
    return bool(estado and not estado.get('torneo_libre') and not estado.get('reto_partido')
                and (estado.get('datos_carrera') or {}).get('economia') == 'realista')


def pendiente(estado) -> bool:
    return _carrera(estado) and 'economia' not in (estado.get('datos_carrera') or {})


def ingresos(estado):
    from alpha_football.finanzas import ingresos_esperados
    liga = estado['liga']
    return ingresos_esperados(estado['mi_equipo'], liga.tipo, liga.division)


def elegir(estado, modo):
    if modo not in ('realista', 'holgada'):
        raise ValueError("Economía desconocida")
    if estado.get('torneo_libre') or estado.get('reto_partido'):
        return
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    dc['economia'] = modo
    if modo == 'realista' and _carrera(estado):
        from alpha_football.mercado_ia import ligas_de_la_partida
        for liga, tipo, division in ligas_de_la_partida(estado):
            for equipo in liga.equipos:
                inicial(equipo, tipo, estado)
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


def aporte_usuario(estado, saldo):
    from alpha_football import crecimiento as CRE, club_propio as CPR
    dc = estado.get('datos_carrera') or {}
    mi, liga = estado['mi_equipo'], estado['liga']
    temporada = int(estado.get('temporada', 1))
    reg = (estado.get('historial') or [{}])[-1]
    propio = reg.get('equipo') == mi.nombre and reg.get('temporada') == temporada - 1
    copas = (dc.get('campeones_copas') or [{}])[-1]
    copa = (copas.get('temporada') == temporada - 1
            and mi.nombre in [v for k, v in copas.items() if k != 'temporada'])
    copa = copa or any(c.get('temporada') == temporada - 1 and c.get('club') == mi.nombre
                       for c in dc.get('titulos_copa_nacional', []))
    base = int(CRE.factor(estado, 'chequera') * ingresos(estado))
    aporte = _aporte(base, liga.tipo, reg.get('objetivo_resultado', '') if propio else '',
                     propio and reg.get('campeon_liga') == mi.nombre, copa)
    if dc.get('espaldarazo_bloqueado') == temporada:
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
    """Las rondas de mercado no mueven cedidos. Indexarlos una vez evita recorrer el mundo por comprador."""
    @wraps(funcion)
    def ejecutar(estado, *args, **kwargs):
        if not realista(estado) or '_economia_cedidos_ia' in estado:
            return funcion(estado, *args, **kwargs)
        from alpha_football.finanzas import _todos_los_equipos
        cedidos = {}
        for equipo in _todos_los_equipos(estado):
            for jugador in equipo.jugadores:
                prestamo = getattr(jugador, 'prestamo', None)
                if prestamo:
                    cedidos.setdefault(prestamo['dueno'], []).append(jugador)
        estado['_economia_cedidos_ia'] = cedidos
        try:
            return funcion(estado, *args, **kwargs)
        finally:
            estado.pop('_economia_cedidos_ia', None)
    return ejecutar


def masa_salarial_ia(estado, equipo):
    from alpha_football.finanzas import masa_salarial
    if not realista(estado):
        return masa_salarial(equipo)
    cedidos = estado.get('_economia_cedidos_ia')
    if cedidos is None:
        return masa_salarial(equipo, estado)
    return masa_salarial(equipo) + sum(int(j.salario) * int(j.prestamo['pct_dueno']) // 100
                                      for j in cedidos.get(equipo.nombre, ()))


def presupuesto_ia(estado, equipo, tipo, ingreso, resultado, campeon, cobertura):
    from alpha_football import competiciones as CP, copas_nacionales as NAC
    from alpha_football.finanzas import TECHO_PRESUPUESTO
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
    return (realista(estado) and (estado.get('datos_carrera') or {}).get('espaldarazo_bloqueado')
            == int(estado.get('temporada', 1)))


def oferta(estado, op):
    op['pct'] = ESPALDARAZO_PCT[op['nivel']]
    op['monto'] = int(ingresos(estado) * op['pct'])
    op['devolucion_ok'] = op['monto'] // 2
    op['devolucion_fallo'] = int(round(op['monto'] * RECARGO))
    op['texto'] = op['texto'].split(', y se')[0]
    op['disponible'] = op['monto'] > 0 and not bloqueado(estado)


def firmar(estado, obj, op):
    obj['espaldarazo'].update(deuda=op['devolucion_ok'], devolucion_fallo=op['devolucion_fallo'],
                             liga=bool(op['liga']) or not op['fase'], fase=op['fase'])
    return texto_espaldarazo(op)


def texto_espaldarazo(op):
    return (f"Si cumples, devuelves ${op['devolucion_ok'] / 1e6:.1f}M. Si fallas, "
            f"devuelves ${op['devolucion_fallo'] / 1e6:.1f}M, pierdes 10 puntos de calificación, "
            "no recibes aporte al cierre y no puedes pedir otro la próxima temporada.")


def deuda_cierre(estado, obj, posicion):
    from alpha_football import directiva as D
    esp = obj.get('espaldarazo') or {}
    fallo_liga = esp.get('liga') and posicion > obj['pos_max']
    fase = esp.get('fase')
    fallo_copa = fase and D._indice_fase_copa(estado.get('copa_mejor_fase_temp') or 'Fase de liga') < D._indice_fase_copa(fase)
    if fallo_liga or fallo_copa:
        estado['datos_carrera']['espaldarazo_bloqueado'] = int(obj['temporada']) + 1
        D.ajustar_calif(estado, CALIF_FALLO)
        deuda = esp['devolucion_fallo']
        try:
            from alpha_football import correo as C
            C.enviar(estado, 'directiva', "Espaldarazo incumplido",
                     f"Debes devolver ${deuda / 1e6:.1f}M con el recargo. Pierdes 10 puntos de calificación. "
                     "No habrá aporte al cierre ni otro espaldarazo durante la próxima temporada.",
                     C.accion('finanzas_screen', "VER FINANZAS"))
        except Exception as exc:
            logger.error("No se pudo avisar el espaldarazo incumplido: %s", exc)
        return deuda
    return int(esp.get('deuda', 0))


def _convertir(estado, caja=None):
    from alpha_football import directiva as D, finanzas as F, mercado_ia as MI
    mi = estado['mi_equipo']
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    temporada = int(estado.get('temporada', 1))
    saldo = mi.balance
    movimientos = [t for t in F.transacciones(estado) if t.get('temporada') == temporada]
    cambio_club = any(c.get('temporada') == temporada for c in dc.get('clubes_dirigidos', []))

    def suma(prefijo):
        return sum(int(t['importe']) for t in movimientos if t['concepto'].startswith(prefijo))
    dc['economia'] = 'realista'
    obj = D.definir_objetivo(estado)
    referencias(estado, obj)
    premio = 0 if cambio_club else suma("Premio de ascenso")
    esp = obj.get('espaldarazo')
    correcto = int(ingresos(estado) * esp['pct']) if esp else 0
    if esp:
        oc = dc.get('objetivo_copa') or {}
        fase = oc.get('fase') if oc.get('recargo_espaldarazo') or 'espaldarazo' in oc.get('texto', '') else None
        esp.update(deuda=correcto // 2, devolucion_fallo=int(round(correcto * RECARGO)),
                   fase=fase, liga='espaldarazo' in obj.get('texto', '') or not fase)
    television = premio - int(premio * TV_INICIAL)
    if television:
        _television(estado)[mi.nombre] = {'pendiente': television}
    if caja is None:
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
    F.anotar_movimiento(estado, "Ajuste a la economía realista", mi.balance - saldo, 'presupuesto')
    from alpha_football import correo as C
    mensaje = (f"La caja queda en ${mi.balance / 1e6:.1f}M. El saldo mínimo exigido es "
               f"${obj['saldo_minimo'] / 1e6:.1f}M.")
    if television:
        mensaje += f" Cobrarás ${television / 1e6:.1f}M de televisión en las jornadas de liga que quedan."
    if esp:
        mensaje += " " + texto_espaldarazo({'devolucion_ok': esp['deuda'],
                                          'devolucion_fallo': esp['devolucion_fallo']})
    C.enviar(estado, 'directiva', "Economía realista", mensaje,
             C.accion('finanzas_screen', "VER FINANZAS"))


def convertir(estado, caja=None):
    if not _carrera(estado) or realista(estado):
        return False
    try:
        if caja is not None and (isinstance(caja, bool) or not isinstance(caja, int)):
            raise ValueError("La caja debe ser un importe entero en dólares")
        copia = copy.deepcopy(estado)
        _convertir(copia, caja)
    except Exception as exc:
        logger.error("No se pudo convertir la economía: %s", exc)
        return False
    estado.clear()
    estado.update(copia)
    return True


def vista_previa(estado):
    if not _carrera(estado):
        return {}
    saldo = estado['mi_equipo'].balance
    try:
        copia = copy.deepcopy(estado)
        if not realista(copia):
            _convertir(copia)
        return {'caja_actual': saldo, 'caja_realista': copia['mi_equipo'].balance}
    except Exception as exc:
        logger.error("No se pudo preparar la vista previa: %s", exc)
        return {}
