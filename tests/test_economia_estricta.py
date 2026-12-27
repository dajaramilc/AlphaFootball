# -*- coding: utf-8 -*-
"""Pruebas completas de la economía estricta del modo carrera (reglas 1 a 10)."""
import copy
import logging
import random
from unittest.mock import patch

from test_auditoria_logica import _base, _recargar
from alpha_football import (
    contraofertas as CO,
    directiva as D,
    economia as E,
    finanzas as F,
    market as MK,
    mercado_ia as MI,
    negociacion as N,
    prestamos as PR,
    sancion_liga as SL,
    temporadas as TS,
)
from alpha_football.ui import finanzas_comun as FC


def base(modo='estricta', liga='premier', idx=1):
    e = _base(liga, idx)
    F.asegurar_contratos(e)
    if modo:
        E.elegir(e, modo)
    return e


def test_modos_y_no_regreso():
    nueva = {}
    E.elegir(nueva)
    assert E.realista(nueva) and not E.estricta(nueva)

    e = base('estricta')
    assert E.estricta(e) and E.realista(e)
    # De estricta no se vuelve a realista ni a holgada
    for otro in ('realista', 'holgada'):
        fallo = False
        try:
            E.elegir(e, otro)
        except ValueError:
            fallo = True
        assert fallo, f"No debió dejar volver de estricta a {otro}"
        assert not E.convertir(e, modo=otro)
    assert not E.convertir(e, modo='estricta')

    # Torneo libre y retos quedan fuera
    e['torneo_libre'] = True
    assert not E.estricta(e) and not E.realista(e) and E.cuentas_estrictas(e) == {}
    e.pop('torneo_libre')
    e['reto_partido'] = True
    assert not E.estricta(e) and not E.realista(e)
    e.pop('reto_partido')

    # Convertir desde holgada y desde realista a estricta + vista_previa sin mutar
    h = base(None)
    caja_h = h['mi_equipo'].balance
    prev = E.vista_previa(h, modo='estricta')
    assert prev['caja_actual'] == caja_h and 'caja_estricta' in prev
    assert h['mi_equipo'].balance == caja_h and E.pendiente(h)
    assert E.convertir(h, modo='estricta')
    assert E.estricta(h) and not E.convertir(h, modo='realista')

    r = base('realista')
    assert E.convertir(r, modo='estricta')
    assert E.estricta(r)

    # MODOS trae las tres fichas con cifras de las constantes
    for k in ('holgada', 'realista', 'estricta'):
        f = E.MODOS[k]
        assert f['nombre'] and f['frase'] and 3 <= len(f['reglas']) <= 5
    assert f"{int(round(E.FUNCIONAMIENTO_PCT * 100))} %" in " ".join(E.MODOS['estricta']['reglas'])
    assert f"{int(round(E.TOPE_COSTO_PLANTILLA * 100))} %" in " ".join(E.MODOS['estricta']['reglas'])


def test_regla1_duenos_exoticos_y_club_propio():
    e = base('estricta')
    mi = e['mi_equipo']
    e['temporada'] = 2
    e['historial'] = [{'temporada': 1, 'equipo': mi.nombre, 'objetivo_resultado': 'superado',
                       'campeon_liga': mi.nombre}]
    e['datos_carrera']['campeones_copas'] = [{'temporada': 1, 'champions': mi.nombre}]
    # Dueños no ponen plata ni ganando liga y copa
    _, aporte, extra, _ = E.aporte_usuario(e, mi.balance)
    assert aporte == 0 and extra == 0

    # Arabia y MLS: fondo fijo del 10 % x multiplicador actual (2) = 20 %
    for tipo_ex in ('arabia', 'mls'):
        ex = base('estricta', liga=tipo_ex, idx=0)
        b_ex, ap_ex, _, _ = E.aporte_usuario(ex, ex['mi_equipo'].balance)
        assert ap_ex == round(b_ex * E.FONDO_EXOTICO_ESTRICTA * E.APORTE_EXOTICO[tipo_ex])

    # club_propio se respeta
    with patch('alpha_football.club_propio.ajuste_presupuesto', return_value=(12_000_000, 'Cheque del magnate')):
        info = E.presupuesto_usuario(e, 5_000_000)
        assert info['aporte'] == 0 and info['extra'] == 12_000_000 and info['total'] == 17_000_000


def test_regla2_amortizacion_y_bloqueos_70():
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    mi.balance = 500_000_000
    # Plantilla inicial: amortización 0
    ce0 = E.cuentas_estrictas(e)
    assert ce0['amortizacion'] == 0

    # Comprar jugador por 20M a 4 años -> amortización 5M/año, comisión 2M
    rival = liga.equipos[0] if liga.equipos[0] is not mi else liga.equipos[2]
    j_obj = next(j for j in rival.jugadores if j.posicion != 'POR' and j.overall <= MK.nivel_club(mi) + MK.MARGEN_FICHAJE)
    j_obj.salario = 1_000_000
    caja_antes = mi.balance
    ok, msg = N.completar_fichaje(e, j_obj, rival, monto=20_000_000, salario=1_000_000, anios=4, clausula_mult=2.0)
    assert ok, msg
    assert mi.balance == caja_antes - 20_000_000 - 2_000_000
    ce1 = E.cuentas_estrictas(e)
    assert ce1['amortizacion'] == 5_000_000
    assert ce1['comisiones'] == 2_000_000

    # Venderlo por 12M cuando falta amortizar 20M -> ganancia = -8M (pérdida), amortización vuelve a 0
    CO.acreditar_venta(e, j_obj, rival, 12_000_000)
    ce2 = E.cuentas_estrictas(e)
    assert ce2['amortizacion'] == 0
    assert ce2['ganancia_ventas'] == -8_000_000

    # Tope de 5 años en amortización (contrato de 7 años amortiza en 5)
    j_obj2 = next(j for j in rival.jugadores if j is not j_obj and j.posicion != 'POR')
    cuota = E.registrar_compra_amort(e, mi, j_obj2, 25_000_000, 7)
    assert cuota == 5_000_000
    # Si se va libre (rescisión/fin de contrato), lo pendiente entra como pérdida de una vez
    perd = E.registrar_salida(e, mi, j_obj2, 0)
    assert perd == -25_000_000

    # Bloqueo por 70 %: subir masa hasta rozar el límite y probar compra, libre, préstamo y renovación
    e_lim = base('estricta')
    mi2, liga2 = e_lim['mi_equipo'], e_lim['liga']
    mi2.balance = 500_000_000
    lim, _, _ = E.limite_70_club(e_lim, mi2, liga2.tipo, liga2.division)
    # Poner masa justo en el límite
    diff = lim - F.masa_salarial(mi2, e_lim)
    mi2.jugadores[0].salario += diff
    rival2 = liga2.equipos[0] if liga2.equipos[0] is not mi2 else liga2.equipos[2]
    cand = next(j for j in rival2.jugadores if j.posicion != 'POR' and j.overall <= MK.nivel_club(mi2) + MK.MARGEN_FICHAJE)
    cand.salario = 2_000_000

    # 1) Compra bloqueada, motivo dice la cifra
    ok_c, mot_c = N.completar_fichaje(e_lim, cand, rival2, monto=10_000_000, salario=2_000_000, anios=3, clausula_mult=2.0)
    assert not ok_c and '%' in mot_c and 'M' in mot_c, mot_c

    # 2) Libre bloqueado
    libre = copy.deepcopy(cand)
    libre.id = 999888
    e_lim['free_agents_list'] = [libre]
    ok_l, mot_l = N.completar_fichaje(e_lim, libre, None, monto=0, salario=2_000_000, anios=2, clausula_mult=2.0)
    assert not ok_l and '%' in mot_l, mot_l

    # 3) Préstamo bloqueado
    ok_p, mot_p = PR.cerrar_pedido(e_lim, cand, rival2, 6, 50)
    assert not ok_p and '%' in mot_p, mot_p

    # 4) Subir sueldo bloqueado; bajar sueldo siempre permitido
    sal_actual = mi2.jugadores[0].salario
    ok_sub, mot_sub = N.renovar(e_lim, mi2.jugadores[0], sal_actual + 1_000_000, 3, 2.0)
    assert not ok_sub and '%' in mot_sub and mi2.jugadores[0].salario == sal_actual
    ok_baj, _ = N.renovar(e_lim, mi2.jugadores[0], max(F.SALARIO_MIN, sal_actual - 2_000_000), 3, 2.0)
    assert ok_baj and mi2.jugadores[0].salario == max(F.SALARIO_MIN, sal_actual - 2_000_000)


def test_regla2_bordes_70_85_y_gracia_y_no_duplicar():
    def _evaluar_en_ratio(ratio_objetivo: float, pasar_tope_dir: bool = False):
        e = base('estricta')
        mi, liga = e['mi_equipo'], e['liga']
        mi.balance = 200_000_000
        obj = D.definir_objetivo(e)
        ing = E.ingresos(e)
        objetivo_costo = int(round(ing * ratio_objetivo))
        actual = F.masa_salarial(mi, e)
        mi.jugadores[0].salario += objetivo_costo - actual
        if not pasar_tope_dir:
            obj['tope_salarial'] = objetivo_costo + 50_000_000
        else:
            obj['tope_salarial'] = int(ing * 0.65)
        caja_antes = mi.balance
        ev = D.evaluar_temporada(e, obj['pos_max'])
        # Simular avance a temporada 2 para ver puntos aplicados
        e['temporada'] = 2
        TS.reiniciar_ligas([liga])
        F.cierre_temporada(e)
        return e, mi, ev, caja_antes

    # Borde 70 % exacto: sin multa ni sanción
    e70, mi70, ev70, _ = _evaluar_en_ratio(0.70)
    assert SL.activa(e70) is None and mi70.sancion_puntos == 0
    assert not any('70 %' in f for f in ev70['fallos_financieros'])

    # Entre 70 y 85 % (80 %): multa = exceso, sin puntos ni veto de fichajes
    e80, mi80, ev80, _ = _evaluar_en_ratio(0.80)
    ing80 = E.ingresos(e80)
    exceso80 = int(round(ing80 * 0.80)) - int(round(ing80 * 0.70))
    assert SL.activa(e80) is None and mi80.sancion_puntos == 0
    mov_multa = [t for t in F.transacciones(e80) if '70 %' in t['concepto']]
    assert mov_multa and abs(mov_multa[0]['importe']) == exceso80

    # Borde 85 % exacto: multa = exceso, sin puntos ni veto
    e85, mi85, _, _ = _evaluar_en_ratio(0.85)
    assert SL.activa(e85) is None and mi85.sancion_puntos == 0

    # Por encima de 85 % (90 %): multa + 6 pts + veto de 1 temporada en sancion_liga
    e90, mi90, _, _ = _evaluar_en_ratio(0.90)
    assert SL.activa(e90) is not None and mi90.sancion_puntos == E.PUNTOS_EXCESO_85

    # Si coincide con tope de la directiva: una sola sanción (no duplica puntos ni multas)
    e_dup, mi_dup, _, _ = _evaluar_en_ratio(0.90, pasar_tope_dir=True)
    assert SL.activa(e_dup) is not None and mi_dup.sancion_puntos == E.PUNTOS_EXCESO_85

    # Gracia inicial: Paris Saint-Gayman nace sobre 70 %, no recibe sanción en T1 ni T2 sin subir costo
    e_psg = base(None, liga='francia', idx=0)
    psg = max(e_psg['liga'].equipos, key=lambda c: F.masa_salarial(c, e_psg) / E.ingresos({**e_psg, 'mi_equipo': c}))
    e_psg['mi_equipo'] = psg
    E.elegir(e_psg, 'estricta')
    ce_psg = E.cuentas_estrictas(e_psg)
    assert ce_psg['porcentaje'] > 70.0 and ce_psg['en_gracia']
    obj_psg = D.definir_objetivo(e_psg)
    ev1 = D.evaluar_temporada(e_psg, obj_psg['pos_max'])
    assert not any('70 %' in f for f in ev1['fallos_financieros']) and ev1['sancion'] is None
    # Mientras está en gracia no puede subir su costo
    assert not E.puede_renovar(e_psg, psg.jugadores[0], psg.jugadores[0].salario + 500_000, 3)[0]
    # En T3 ya venció la gracia: si sigue > 70 %, sanciona
    e_psg['temporada'] = 3
    e_psg['datos_carrera'].pop('objetivo', None)
    obj3 = D.definir_objetivo(e_psg)
    ev3 = D.evaluar_temporada(e_psg, obj3['pos_max'])
    assert any('70 %' in f for f in ev3['fallos_financieros'])


def test_regla3_agentes_y_puede_fichar():
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    assert E.comision_agente(e, 'compra', precio=10_000_000) == 1_000_000
    assert E.comision_agente(e, 'libre', salario=2_000_000, anios=3) == 600_000
    assert E.comision_agente(e, 'renovacion', salario=2_000_000, anios=4) == 400_000
    # En realista y holgada es 0
    assert E.comision_agente(base('realista'), 'compra', precio=10_000_000) == 0
    assert E.comision_agente(base('holgada'), 'libre', salario=2_000_000, anios=3) == 0

    # puede_fichar cuenta la comisión en la caja
    rival = liga.equipos[0] if liga.equipos[0] is not mi else liga.equipos[2]
    cand = next(j for j in rival.jugadores if j.posicion != 'POR' and j.overall <= MK.nivel_club(mi) + MK.MARGEN_FICHAJE)
    cand.salario = 500_000
    mi.balance = 10_500_000   # alcanza para 10M pero NO para 10M + 1M de comisión
    ok, mot = MK.puede_fichar(mi, cand, 10_000_000, estado=e, salario=500_000, anios=3)
    assert not ok and 'comisión' in mot.lower(), mot
    mi.balance = 11_000_000
    ok2, _ = MK.puede_fichar(mi, cand, 10_000_000, estado=e, salario=500_000, anios=3)
    assert ok2

    # Movimiento propio al firmar compra, libre y renovación
    assert N.completar_fichaje(e, cand, rival, monto=10_000_000, salario=500_000, anios=3, clausula_mult=2.0)[0]
    assert any('Comisión de agente (fichaje)' in t['concepto'] and t['importe'] == -1_000_000 for t in F.transacciones(e))

    mi.balance = 50_000_000
    ok_r, _ = N.renovar(e, mi.jugadores[0], mi.jugadores[0].salario, 2, 2.0)
    assert ok_r
    com_r = E.comision_agente(e, 'renovacion', salario=mi.jugadores[0].salario, anios=2)
    assert any('Comisión de agente (renovación)' in t['concepto'] and t['importe'] == -com_r for t in F.transacciones(e))


def test_regla4_funcionamiento_sin_perdida():
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    esperado = int(round(E.ingresos(e) * E.FUNCIONAMIENTO_PCT))
    cobrado = 0
    for j in range(1, liga.num_jornadas + 1):
        liga.jornada_actual = j
        res = E.jornada_estricta(e, liga.num_jornadas)
        cobrado += res['funcionamiento']
        # Idempotente en la misma jornada
        res_rep = E.jornada_estricta(e, liga.num_jornadas)
        assert res_rep['funcionamiento'] == 0
    assert cobrado == esperado, (cobrado, esperado)


def test_regla5_caja_en_rojo_intereses_y_moral():
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    ing = E.ingresos(e)
    # Rojo leve (< 25 % para no disparar insolvencia todavía)
    mi.balance = -int(ing * 0.10)
    moral_antes = sum(j.moral for j in mi.jugadores) / len(mi.jugadores)

    # 1.ª jornada en rojo: cobra interés del 12 % anual / n, bloquea fichajes, aún no baja moral por nómina
    liga.jornada_actual = 1
    res1 = F.procesar_jornada(e, False, 0, 1)
    assert res1['intereses'] > 0
    assert E.motivo_bloqueo_rojo(e) is not None
    rival = liga.equipos[0] if liga.equipos[0] is not mi else liga.equipos[2]
    assert not N.fichar(e, rival.jugadores[0], rival, precio=0)[0]
    assert not PR.cerrar_pedido(e, rival.jugadores[0], rival, 6, 50)[0]
    moral_j1 = sum(j.moral for j in mi.jugadores) / len(mi.jugadores)
    assert moral_j1 == moral_antes

    # 2.ª jornada seguida en rojo: impago de nómina baja la moral
    mi.balance = -int(ing * 0.10)
    liga.jornada_actual = 2
    F.procesar_jornada(e, False, 0, 1)
    moral_j2 = sum(j.moral for j in mi.jugadores) / len(mi.jugadores)
    assert moral_j2 < moral_j1


def test_regla6_insolvencia_y_despido():
    # Insolvencia en curso (> 25 % de ingresos en rojo)
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    ing = E.ingresos(e)
    mi.balance = -int(ing * 0.30)
    liga.jornada_actual = 3
    F.procesar_jornada(e, False, 0, 1)
    assert mi.sancion_puntos == E.PUNTOS_INSOLVENCIA
    assert SL.activa(e) is not None
    # Sigue sin poder fichar en la temporada siguiente
    e['temporada'] = 2
    assert SL.activa(e) is not None
    e['temporada'] = 3
    assert SL.activa(e) is None

    # Una sola vez por temporada
    e['temporada'] = 1
    mi.balance = -int(ing * 0.40)
    liga.jornada_actual = 4
    E.aplicar_insolvencia(e, al_cierre=False)
    assert mi.sancion_puntos == E.PUNTOS_INSOLVENCIA

    # Insolvencia al cierre (en rojo al cerrar T1 -> -12 en T2, no suma los 6 de quiebra)
    e2 = base('estricta')
    mi2, liga2 = e2['mi_equipo'], e2['liga']
    mi2.balance = -500_000
    e2['temporada'] = 2
    TS.reiniciar_ligas([liga2])
    F.cierre_temporada(e2)
    assert mi2.sancion_puntos == E.PUNTOS_INSOLVENCIA
    assert not e2.get('despido_pendiente')
    assert SL.activa(e2) is not None

    # 2.ª insolvencia en 3 temporadas (en T3 con el mismo club) -> despido
    mi2.balance = -500_000
    e2['temporada'] = 4
    TS.reiniciar_ligas([liga2])
    F.cierre_temporada(e2)
    assert e2.get('despido_pendiente')


def test_regla7_perdidas_tres_anios_sin_ciudad():
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    ing = E.ingresos(e)
    # Cargar obras y mantenimiento de ciudad deportiva enormes: NO deben contar para pérdidas 3 años
    lib = F.libro(e)
    lib['taquilla'] = ing
    res_antes, _ = E._resultado_temporada_datos(e, 1, mi.nombre)
    lib['obras'] = ing * 5
    lib['mantenimiento'] = ing * 3
    res, _ = E._resultado_temporada_datos(e, 1, mi.nombre)
    assert res == res_antes and res >= ing

    # Simular 2 temporadas previas con pérdidas fuertes y 3.ª en curso -> aviso a mitad de temporada
    c = E._club_datos(e, mi.nombre)
    c['cuentas_hist'] = [
        {'temporada': 1, 'ganancia_ventas': 0, 'resultado': -int(ing * 0.25)},
        {'temporada': 2, 'ganancia_ventas': 0, 'resultado': -int(ing * 0.25)},
    ]
    e['temporada'] = 3
    liga.jornada_actual = liga.num_jornadas // 2
    F.procesar_jornada(e, False, 0, 1)
    assert c['aviso_perdidas_temp'] == 3

    # Al cierre de T3, el acumulado < -35 % -> -6 puntos en T4 y solo guarda 3 últimas
    mi.balance = 50_000_000   # en positivo para aislar la sanción de pérdidas a 3 años
    e['temporada'] = 4
    TS.reiniciar_ligas([liga])
    F.cierre_temporada(e)
    assert mi.sancion_puntos == E.PUNTOS_PERDIDAS_3_ANIOS
    assert len(c['cuentas_hist']) == 3


def test_regla8_prestamo_banco():
    e = base('estricta')
    mi = e['mi_equipo']
    obj = D.definir_objetivo(e)
    obj['pos_max'] = 8
    ops = D.opciones_espaldarazo(e)
    ing = E.ingresos(e)
    for i, pct in enumerate(E.PRESTAMO_PCT):
        assert ops[i]['monto'] == int(ing * pct)
        assert ops[i]['devolucion_ok'] == round(ops[i]['monto'] * E.PRESTAMO_INTERES_OK)
        assert ops[i]['devolucion_fallo'] == round(ops[i]['monto'] * E.PRESTAMO_INTERES_FALLO)
    ok, msg = D.pedir_espaldarazo(e, 1)
    assert ok and 'préstamo del banco' in msg.lower()
    assert any('Préstamo del banco' in t['concepto'] for t in F.transacciones(e))
    # Cumple -> devuelve +10 %
    assert E.deuda_cierre(e, obj, obj['pos_max']) == ops[1]['devolucion_ok']
    # Falla -> devuelve +25 %, -10 calif y bloqueado la siguiente
    calif = D.calif_dt(e)
    assert E.deuda_cierre(e, obj, obj['pos_max'] + 1) == ops[1]['devolucion_fallo']
    assert D.calif_dt(e) == calif - 10
    e['temporada'] += 1
    assert E.bloqueado(e)
    ok2, msg2 = D.pedir_espaldarazo(e, 0)
    assert not ok2 and 'préstamo del banco' in msg2.lower()


def test_regla9_ia_estricta():
    e = base('estricta')
    liga = e['primera_division']['premier']
    eq = liga.equipos[0] if liga.equipos[0] is not e['mi_equipo'] else liga.equipos[2]
    ing = F.ingresos_esperados(eq, 'premier', 1)
    # Poner a la IA por encima del 70 %: no puede comprar y necesita sanear
    lim_70 = int(ing * E.TOPE_COSTO_PLANTILLA)
    eq.jugadores[0].salario += max(0, lim_70 - F.masa_salarial(eq, e)) + 5_000_000
    eq.balance = 100_000_000
    assert E.necesita_sanear_ia(e, eq, 'premier', 1)
    assert not E.puede_comprar_ia(e, eq, 'premier', 1, 5_000_000, 1_000_000)

    # Cierre de IA en rojo -> insolvencia (-12 pts en quiebra_ia)
    eq.balance = -1_000_000
    insolv = E.cierre_ia_estricta(e, eq, 'premier', 1, ing, ing)
    assert insolv
    eq.sancion_puntos = 0
    MI.quiebra_ia(e, eq, random.Random(1))
    assert eq.sancion_puntos == E.PUNTOS_INSOLVENCIA


def test_regla10_tope_18_cambio_club_y_guardar_cargar():
    e = base('estricta')
    mi, liga = e['mi_equipo'], e['liga']
    # Tope de 18 puntos por temporada aunque se acumulen sanciones (12 + 6 + 6 = 18)
    assert E.aplicar_puntos_sancion(mi, 12) == 12
    assert E.aplicar_puntos_sancion(mi, 6) == 6
    assert E.aplicar_puntos_sancion(mi, 6) == 0
    assert mi.sancion_puntos == E.TOPE_PUNTOS_SANCION

    # Cambio de club: cuentas, deudas, rojo y sanciones pertenecen al club viejo
    e2 = base('estricta')
    viejo = e2['mi_equipo']
    nuevo = e2['liga'].equipos[0] if e2['liga'].equipos[0] is not viejo else e2['liga'].equipos[2]
    E.registrar_compra_amort(e2, viejo, viejo.jugadores[0], 15_000_000, 3)
    e2['datos_carrera']['jornadas_en_rojo'] = 2
    E._registrar_ban_club(e2, viejo.nombre, 1, 2, "Insolvencia financiera")
    assert SL.activa(e2) is not None

    D.cambiar_de_club(e2, nuevo)
    assert e2['mi_equipo'] is nuevo
    assert SL.activa(e2) is None
    assert e2['datos_carrera']['jornadas_en_rojo'] == 0
    assert E.cuentas_estrictas(e2)['amortizacion'] == 0

    # Al volver al club viejo, conserva sus sanciones, amortizaciones y rojo
    D.cambiar_de_club(e2, viejo)
    assert SL.activa(e2) is not None
    assert e2['datos_carrera']['jornadas_en_rojo'] == 2
    assert E.cuentas_estrictas(e2)['amortizacion'] == 5_000_000

    # Guardar y cargar conserva todo intacto (JSON puro)
    cargada = _recargar(e2)
    assert E.estricta(cargada)
    assert SL.activa(cargada) is not None
    assert E.cuentas_estrictas(cargada)['amortizacion'] == 5_000_000


def test_cuentas_estrictas_y_finanzas_comun():
    # Realista y holgada devuelven {}
    assert E.cuentas_estrictas(base('realista')) == {}
    assert E.cuentas_estrictas(base('holgada')) == {}

    e = base('estricta')
    ce = E.cuentas_estrictas(e)
    for clave in ('ingresos', 'sueldos', 'amortizacion', 'comisiones', 'funcionamiento',
                  'costo_plantilla', 'porcentaje', 'limite', 'margen_fichar',
                  'resultado_temporada', 'resultados_anteriores', 'perdida_permitida',
                  'jornadas_en_rojo', 'sanciones'):
        assert clave in ce, clave

    # finanzas_comun en estricta refleja proyección con funcionamiento y gastable acotado por 70 % + 10 % comisión
    c_est = FC.cuentas(e)
    e['datos_carrera']['economia'] = 'realista'          # el mismo club: también paga el funcionamiento
    c_real = FC.cuentas(e)
    e['datos_carrera']['economia'] = 'holgada'
    assert c_real['proyeccion'] < FC.cuentas(e)['proyeccion']
    e['datos_carrera']['economia'] = 'estricta'
    assert c_est['gastable'] <= c_real['gastable']

    # Préstamo del banco reflejado en deuda de finanzas_comun
    obj = D.definir_objetivo(e)
    obj['pos_max'] = 5
    D.pedir_espaldarazo(e, 0)
    c_prest = FC.cuentas(e)
    assert c_prest['deuda'] == obj['espaldarazo']['deuda']


def test_holgada_y_realista_sin_cambios():
    h = base('holgada')
    r = base('realista')
    assert not E.estricta(h) and not E.realista(h)
    assert not E.estricta(r) and E.realista(r)
    assert E.comision_agente(h, 'compra', precio=10_000_000) == 0
    assert E.comision_agente(r, 'compra', precio=10_000_000) == 0
    # Realista sigue dando aporte de directiva 15 % sin dato
    b_r, ap_r, _, _ = E.aporte_usuario(r, r['mi_equipo'].balance)
    assert ap_r == round(b_r * E.APORTE[''])


if __name__ == '__main__':
    logging.disable(logging.CRITICAL)
    for nombre, prueba in sorted(globals().copy().items()):
        if nombre.startswith('test_') and callable(prueba):
            prueba()
            print(nombre, 'OK')
