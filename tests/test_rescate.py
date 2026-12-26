# -*- coding: utf-8 -*-
"""Pruebas completas de Parte 1: Rescate del presidente en lugar de venta forzada."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import (
    ciudad,
    contraofertas as CO,
    correo as C,
    directiva as D,
    eventos as EV,
    finanzas as F,
    negociacion as N,
    noticias as NO,
    prensa,
    prensa_efectos as PE,
    rescate as RES,
    save,
)
from alpha_football.models import alineacion_por_defecto
from alpha_football.ui import finanzas_comun as FC, finanzas_screen as FS, menu as MENU

save.guardar_en_slot = lambda *a, **k: None


def _estado(modo='realista', tipo='premier', idx=0):
    liga = MENU.load_league_teams(tipo)
    mi = liga.equipos[idx]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segundas = MENU._ligas_por_division(liga, {}, {})
    dc = {}
    if modo is not None:
        dc['economia'] = modo
    e = {
        'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
        'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras,
        'segunda_division': segundas, 'datos_carrera': dc, 'historial': [],
    }
    F.asegurar_contratos(e)
    return e


def _forzar_rescate(e, rojo=-20_000_000):
    mi = e['mi_equipo']
    mi.balance = rojo
    for _ in range(4):
        F.procesar_jornada(e, es_local=False, gf=0, gc=0)


def test_avisos_sin_repetir_y_rescate_en_j4():
    e = _estado('realista')
    mi, liga = e['mi_equipo'], e['liga']
    estrella = max(mi.jugadores, key=F._valor)
    mi.balance = -30_000_000

    # Jornadas 1, 2, 3: avisos del presidente (sin 'Estimado'), sin vender a nadie
    for paso in range(1, 4):
        F.procesar_jornada(e, es_local=False, gf=0, gc=0)
        assert e['datos_carrera']['jornadas_en_rojo'] == paso
        assert estrella in mi.jugadores and not RES.tiene_deuda(e)
        msg = C.bandeja(e)[0]
        assert msg['remitente'] == 'presidente'
        assert 'Estimado' not in C.formatear(e, msg)

    # Cálculo exacto esperado antes de J4
    n_j = max(1, int(liga.num_jornadas))
    sueldo_j = F.masa_salarial(mi, e) // n_j
    saldo_antes = mi.balance
    # En J4 entran patrocinio + camisetas - salarios - mantenimiento antes del rescate
    F.procesar_jornada(e, es_local=False, gf=0, gc=0)
    assert estrella in mi.jugadores
    assert RES.tiene_deuda(e) and mi.balance >= 0
    assert e['datos_carrera']['jornadas_en_rojo'] == 0

    # Movimiento propio 'Préstamo del presidente' redondeado a 0.1 M
    mov_p = next(t for t in F.transacciones(e) if t['concepto'] == 'Préstamo del presidente')
    capital = int(mov_p['importe'])
    assert capital > 0 and capital % 100_000 == 0
    assert capital >= 4 * sueldo_j
    inf = RES.info(e)
    assert inf['deuda'] == capital + int(round(capital * 0.10))   # realista = 10%
    assert inf['cuotas_restantes'] == 20
    assert inf['sin_recargo'] is True and inf['pago_hoy'] == capital

    # Mensaje con cifras y decisión; noticia de economía
    msg_r = C.bandeja(e)[0]
    assert msg_r['remitente'] == 'presidente' and msg_r.get('evento', {}).get('id') == RES.EVENTO_ID
    assert 'Cuota:' in msg_r['cuerpo'] and 'Préstamo pedido:' in msg_r['cuerpo']
    assert '—' not in msg_r['cuerpo']
    assert any(n['tipo'] == 'economia' and 'Rescate' in n['titular'] for n in NO.lista(e))

    # Datos en datos_carrera['rescate'] son JSON puro
    json.dumps(e['datos_carrera']['rescate'])
    print("  test_avisos_sin_repetir_y_rescate_en_j4: OK")


def test_bancos_minimo_6_sin_repetir():
    for esc in (1, 2, 3):
        assert len(RES.AVISOS_ROJO[esc]) >= 6
        for t in RES.AVISOS_ROJO[esc]:
            assert '—' not in t
    for causa in ('fichajes', 'sueldos', 'obras', 'resultados', 'compensacion', 'recien_llegado', 'reincidente', 'general'):
        assert len(RES.REGAIN_CAUSA[causa]) >= 6, causa
        for t in RES.REGAIN_CAUSA[causa]:
            assert '—' not in t
    reg = RES._reg_por_defecto()
    rng = random.Random(7)
    vistos = [RES._elegir_texto(reg, 'aviso_1', RES.AVISOS_ROJO[1], rng) for _ in range(len(RES.AVISOS_ROJO[1]))]
    assert len(set(vistos)) == len(RES.AVISOS_ROJO[1])      # sin repetir hasta agotar
    print("  test_bancos_minimo_6_sin_repetir: OK")


def test_causas_reales_diagnostico():
    # Fichajes: nombra al más caro
    e = _estado('realista')
    e['datos_carrera']['rescate'] = {e['mi_equipo'].nombre: dict(RES._reg_por_defecto(), jornadas_club=12)}
    F.registrar(e, 'fichajes', 40_000_000, concepto="Fichaje de Lionel Parodia (de Otro)")
    e['datos_carrera'].setdefault('historial_pases', []).append({
        'temporada': 1, 'jornada': 3, 'jugador': 'Lionel Parodia',
        'de': 'Otro', 'a': e['mi_equipo'].nombre, 'monto': 40_000_000, 'propio': True,
    })
    causa, datos = RES._diagnosticar_causa(e, RES._datos_club(e, True), 10_000_000, 1)
    assert causa == 'fichajes' and datos['caro'] == 'Lionel Parodia'

    # Obras
    e2 = _estado('realista')
    e2['datos_carrera']['rescate'] = {e2['mi_equipo'].nombre: dict(RES._reg_por_defecto(), jornadas_club=12)}
    F.registrar(e2, 'obras', 8_000_000, concepto="Obra: Estadio nivel 3")
    causa2, _ = RES._diagnosticar_causa(e2, RES._datos_club(e2, True), 10_000_000, 1)
    assert causa2 == 'obras'

    # Compensación
    e3 = _estado('realista')
    e3['datos_carrera']['rescate'] = {e3['mi_equipo'].nombre: dict(RES._reg_por_defecto(), jornadas_club=12)}
    F.anotar_movimiento(e3, "Indemnización por rescisión de contrato", -5_000_000, 'directiva')
    causa3, _ = RES._diagnosticar_causa(e3, RES._datos_club(e3, True), 10_000_000, 1)
    assert causa3 == 'compensacion'

    # Recién llegado (< 8 jornadas)
    e4 = _estado('realista')
    causa4, _ = RES._diagnosticar_causa(e4, RES._datos_club(e4, True), 10_000_000, 1)
    assert causa4 == 'recien_llegado'

    # Reincidente
    causa5, _ = RES._diagnosticar_causa(e4, RES._datos_club(e4, True), 10_000_000, 2)
    assert causa5 == 'reincidente'
    print("  test_causas_reales_diagnostico: OK")


def test_cuotas_sin_redondeo_pasan_temporada_y_corren_si_dejan_rojo():
    e = _estado('realista')
    _forzar_rescate(e, -12_345_678)
    mi = e['mi_equipo']
    deuda_inicial = RES.info(e)['deuda']
    assert deuda_inicial > 0

    # Si pagar la cuota dejaría en rojo, se corre a la jornada siguiente y comenta el vestuario
    mi.balance = 100      # tras sueldo/ingresos podría quedar bajo o alto: forzamos cuota directa
    reg = RES._datos_club(e, False)
    mi.balance = RES.cuota_actual(e) - 10
    cobrado = RES._cobrar_cuota(e, reg, random.Random(1))
    assert cobrado == 0 and mi.balance >= 0 and reg['deuda'] == deuda_inicial
    assert any(m['remitente'] == 'jugador' and 'cuota' in m['asunto'].lower() for m in C.bandeja(e))

    # Pagar las 20 cuotas exactas sin perder pesos por redondeo (cruzando cierre de temporada)
    total_pagado = 0
    for i in range(20):
        if i == 10:
            e['temporada'] = 2
            RES.al_cerrar_temporada(e)
            assert RES.tiene_deuda(e)                         # no se borra al cerrar temporada
            assert RES.costo_liquidacion(e)[1] is False       # ya caducó el perdón del recargo
        mi.balance = 500_000_000
        total_pagado += RES._cobrar_cuota(e, reg, random.Random(2))
    assert total_pagado == deuda_inicial and not RES.tiene_deuda(e)
    assert any(n['tipo'] == 'economia' and 'salda' in n['titular'].lower() for n in NO.lista(e))
    print("  test_cuotas_sin_redondeo_pasan_temporada_y_corren_si_dejan_rojo: OK")


def test_pagar_todo_sin_recargo_y_con_recargo():
    e = _estado('realista')
    _forzar_rescate(e, -15_000_000)
    mi = e['mi_equipo']
    inf = RES.info(e)
    assert inf['sin_recargo'] is True and inf['pago_hoy'] < inf['deuda']
    mi.balance = inf['pago_hoy'] + 1_000_000
    ok, msg = RES.pagar_todo(e)
    assert ok and 'sin recargo' in msg and not RES.tiene_deuda(e)
    assert mi.balance == 1_000_000

    # Después de cerrar temporada se paga con recargo completo
    e2 = _estado('realista')
    _forzar_rescate(e2, -15_000_000)
    deuda2 = RES.info(e2)['deuda']
    e2['temporada'] = 2
    RES.al_cerrar_temporada(e2)
    pago2, sin_rec2 = RES.costo_liquidacion(e2)
    assert not sin_rec2 and pago2 == deuda2
    e2['mi_equipo'].balance = deuda2 + 500_000
    ok2, _ = RES.pagar_todo(e2)
    assert ok2 and e2['mi_equipo'].balance == 500_000
    print("  test_pagar_todo_sin_recargo_y_con_recargo: OK")


def test_restricciones_fichajes_obras_y_mitad_venta():
    e = _estado('realista')
    mi = e['mi_equipo']
    # Empezar una obra ANTES del rescate -> debe seguir avanzando
    mi.balance = 100_000_000
    ok_ob, _ = ciudad.construir(e, 'clinica')
    assert ok_ob and ciudad.obra_de(e, 'clinica') is not None

    _forzar_rescate(e, -25_000_000)
    mi.balance = 100_000_000
    deuda_antes = RES.info(e)['deuda']

    # Obra nueva bloqueada con la cifra de la deuda; la que iba sigue viva
    ok_new, mot_ob = ciudad.puede_construir(e, 'gimnasio')
    assert not ok_new and '$' in mot_ob
    assert ciudad.obra_de(e, 'clinica') is not None

    # Fichaje pago bloqueado con la cifra porque bolsa_ventas == 0
    otro_eq = e['liga'].equipos[1]
    j_obj = otro_eq.jugadores[0]
    ok_f, mot_f = N.fichar(e, j_obj, otro_eq, precio=2_000_000)
    assert not ok_f and '$' in mot_f and 'ventas' in mot_f.lower()

    # Venta de un jugador: mitad del neto va a deuda, la otra mitad a bolsa_ventas
    j_mio = next(j for j in mi.jugadores if j.posicion != 'POR')
    comp = e['liga'].equipos[2]
    comp.balance = 50_000_000
    neto = CO.acreditar_venta(e, j_mio, comp, 10_000_000)
    abono_esperado = min(deuda_antes, neto // 2)
    assert RES.info(e)['deuda'] == deuda_antes - abono_esperado
    bolsa = RES.bolsa_ventas(e)
    assert bolsa == neto - abono_esperado and bolsa > 0

    # Ahora sí puede fichar por <= bolsa_ventas y se descuenta de bolsa_ventas
    ok_f2, _ = N.fichar(e, j_obj, otro_eq, precio=min(bolsa, 1_000_000))
    assert ok_f2 and RES.bolsa_ventas(e) == bolsa - min(bolsa, 1_000_000)
    print("  test_restricciones_fichajes_obras_y_mitad_venta: OK")


def test_modos_reincidencia_sueldo_y_ultimatum():
    # Holgada (y sin clave): sin recargo
    e_h = _estado(None)
    _forzar_rescate(e_h, -10_000_000)
    mov_h = next(t for t in F.transacciones(e_h) if t['concepto'] == 'Préstamo del presidente')
    assert RES.info(e_h)['deuda'] == mov_h['importe']      # 0% recargo

    # Realista: 2.º rescate suma al primero, recargo 20% y bloquea subir sueldo al renovar; 3.º = ultimátum
    e_r = _estado('realista')
    _forzar_rescate(e_r, -10_000_000)
    deuda1 = RES.info(e_r)['deuda']
    _forzar_rescate(e_r, -10_000_000)
    assert RES.info(e_r)['deuda'] > deuda1 and RES.info(e_r)['bloqueo_sueldo'] is True
    j_ren = e_r['mi_equipo'].jugadores[0]
    ok_c, msg_c, _ = N.evaluar_contrato(j_ren, j_ren.salario + 100_000, 2, 2.0, 'renovar', estado=e_r)
    assert not ok_c and '$' in msg_c
    # 3.º rescate -> ultimátum 5 jornadas
    _forzar_rescate(e_r, -10_000_000)
    assert RES.ultimatum_activo(e_r) is not None and RES.ultimatum_activo(e_r)['restantes'] == 5
    # Si sale del rojo se cancela y avisa
    e_r['mi_equipo'].balance = 50_000_000
    F.procesar_jornada(e_r, es_local=True, gf=2, gc=0)
    assert RES.ultimatum_activo(e_r) is None
    assert any('cancelado' in m['asunto'].lower() for m in C.bandeja(e_r))

    # Estricta: 20% en el 1.º, y el 2.º ya es ultimátum -> 5 jornadas en rojo = despido
    e_s = _estado('estricta')
    _forzar_rescate(e_s, -10_000_000)
    mov_s = next(t for t in F.transacciones(e_s) if t['concepto'] == 'Préstamo del presidente')
    assert RES.info(e_s)['deuda'] == int(round(mov_s['importe'] * 1.20))
    _forzar_rescate(e_s, -30_000_000)
    assert RES.ultimatum_activo(e_s) is not None
    for _ in range(5):
        e_s['mi_equipo'].balance = -30_000_000
        F.procesar_jornada(e_s, es_local=False, gf=0, gc=0)
    assert e_s.get('despido_pendiente') is not None
    print("  test_modos_reincidencia_sueldo_y_ultimatum: OK")


def test_respuestas_decision_y_timeout():
    # Opción 0: Asumir la culpa (-3)
    e0 = _estado('realista'); e0['datos_carrera']['confianza'] = 70
    _forzar_rescate(e0, -10_000_000)
    msg0 = next(m for m in C.bandeja(e0) if (m.get('evento') or {}).get('id') == RES.EVENTO_ID)
    EV.resolver(e0, msg0['id'], 0)
    assert D.confianza(e0) == 67

    # Opción 1: Prometer un plan (-5, 30 cuotas; volver al rojo antes de pagar -> -15)
    e1 = _estado('realista'); e1['datos_carrera']['confianza'] = 70
    _forzar_rescate(e1, -10_000_000)
    msg1 = next(m for m in C.bandeja(e1) if (m.get('evento') or {}).get('id') == RES.EVENTO_ID)
    EV.resolver(e1, msg1['id'], 1)
    assert D.confianza(e1) == 65 and RES.info(e1)['cuotas_restantes'] == 30
    e1['mi_equipo'].balance = -5_000_000
    F.procesar_jornada(e1, es_local=False, gf=0, gc=0)
    assert D.confianza(e1) == 50

    # Opción 2: Culpar a otro (0 o -14 con noticia)
    e2 = _estado('realista'); e2['datos_carrera']['confianza'] = 70
    _forzar_rescate(e2, -10_000_000)
    msg2 = next(m for m in C.bandeja(e2) if (m.get('evento') or {}).get('id') == RES.EVENTO_ID)
    # Semilla que da < 0.5 y >= 0.5
    class _Fijo:
        def __init__(self, v): self.v = v
        def random(self): return self.v
    EV.resolver(e2, msg2['id'], 2, rng=_Fijo(0.2))
    assert D.confianza(e2) == 70
    e3 = _estado('realista'); e3['datos_carrera']['confianza'] = 70
    _forzar_rescate(e3, -10_000_000)
    msg3 = next(m for m in C.bandeja(e3) if (m.get('evento') or {}).get('id') == RES.EVENTO_ID)
    EV.resolver(e3, msg3['id'], 2, rng=_Fijo(0.8))
    assert D.confianza(e3) == 56 and any('culpa' in n['titular'].lower() for n in NO.lista(e3))

    # Sin responder en 3 jornadas -> -8
    e4 = _estado('realista'); e4['datos_carrera']['confianza'] = 70
    _forzar_rescate(e4, -10_000_000)
    e4['mi_equipo'].balance = 100_000_000
    for _ in range(2):
        F.procesar_jornada(e4, es_local=True, gf=1, gc=0)
        assert D.confianza(e4) == 70         # aún tiene plazo
    F.procesar_jornada(e4, es_local=True, gf=1, gc=0)
    assert D.confianza(e4) == 62             # 3.ª jornada sin responder -> -8
    print("  test_respuestas_decision_y_timeout: OK")


def test_cambio_club_torneo_libre_partida_vieja_y_prensa_ui():
    # Al cambiar de club, la deuda queda en el viejo
    e = _estado('realista')
    viejo = e['mi_equipo']
    nuevo = e['liga'].equipos[1]
    _forzar_rescate(e, -15_000_000)
    assert RES.tiene_deuda(e)
    D.cambiar_de_club(e, nuevo)
    assert not RES.tiene_deuda(e)
    assert e['datos_carrera']['rescate'][viejo.nombre]['deuda'] > 0

    # Torneo libre y retos: no existe nada de esto
    for bandera in ('torneo_libre', 'reto_partido'):
        et = _estado('realista'); et[bandera] = True; et['mi_equipo'].balance = -50_000_000
        for _ in range(5):
            RES.procesar_jornada(et)
        assert not RES.tiene_deuda(et) and 'rescate' not in et['datos_carrera']

    # Partida vieja con jornadas_en_rojo=2 sigue la cuenta
    ev = _estado('realista')
    ev['datos_carrera']['jornadas_en_rojo'] = 2
    ev['mi_equipo'].balance = -20_000_000
    F.procesar_jornada(ev, es_local=False, gf=0, gc=0)
    assert ev['datos_carrera']['jornadas_en_rojo'] == 3 and not RES.tiene_deuda(ev)
    F.procesar_jornada(ev, es_local=False, gf=0, gc=0)
    assert RES.tiene_deuda(ev)

    # Pregunta de rueda de prensa mientras debas
    ev['datos_carrera'].setdefault('prensa', {})['ultimo_en_hablar'] = 'jugador'
    rival = ev['liga'].equipos[1]
    conf = prensa.evaluar_pre(ev, ev['mi_equipo'], rival, 'liga')
    assert conf is not None
    assert any('rescate' in q['texto'].lower() for q in conf.get('preguntas', []))

    # UI Finanzas con bloque de rescate y tecla P / clic PAGAR TODO
    ev['mi_equipo'].balance = RES.info(ev)['pago_hoy'] + 2_000_000
    pygame.event.clear()
    FS.render(screen, ev)
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_p, mod=0, unicode='p'))
    FS.render(screen, ev)
    assert not RES.tiene_deuda(ev)
    print("  test_cambio_club_torneo_libre_partida_vieja_y_prensa_ui: OK")


if __name__ == '__main__':
    print("=== test_rescate ===")
    test_avisos_sin_repetir_y_rescate_en_j4()
    test_bancos_minimo_6_sin_repetir()
    test_causas_reales_diagnostico()
    test_cuotas_sin_redondeo_pasan_temporada_y_corren_si_dejan_rojo()
    test_pagar_todo_sin_recargo_y_con_recargo()
    test_restricciones_fichajes_obras_y_mitad_venta()
    test_modos_reincidencia_sueldo_y_ultimatum()
    test_respuestas_decision_y_timeout()
    test_cambio_club_torneo_libre_partida_vieja_y_prensa_ui()
    print("=== TODOS LOS TESTS DE RESCATE OK ===")
