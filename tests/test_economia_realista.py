"""Economía de carrera optativa. Ejecutar como script, --calibrar para ocho cierres por modo."""
import copy
import logging
import random
import sys

from test_auditoria_logica import _base, _recargar
from alpha_football import economia as E, finanzas as F, mercado_ia as MI, directiva as D
from alpha_football import temporadas as TS, nivel_temporada as NT, crecimiento as CRE


def base(modo='realista'):
    e = _base('premier', 1)
    F.asegurar_contratos(e)
    if modo:
        E.elegir(e, modo)
    return e


def test_modos():
    nueva = {}
    E.elegir(nueva, 'realista')
    assert E.realista(nueva)
    holgada = base(None)
    assert E.pendiente(holgada) and not E.realista(holgada)
    elegida = copy.deepcopy(holgada)
    E.elegir(elegida, 'holgada')
    assert not E.pendiente(elegida) and not E.realista(elegida)
    assert F.aplicar_presupuesto_temporada(holgada) == F.aplicar_presupuesto_temporada(elegida)
    assert holgada['mi_equipo'].balance == elegida['mi_equipo'].balance
    e = base()
    assert E.realista(_recargar(e))
    e['torneo_libre'] = True
    assert not E.realista(e) and not E.pendiente(e)
    e.pop('torneo_libre')
    e['reto_partido'] = True
    assert not E.realista(e)


def test_aporte():
    e = base()
    mi = e['mi_equipo']
    e['temporada'] = 2
    for resultado, pct in [('superado', .25), ('cumplido', .15), ('fallado', 0), ('', .15)]:
        mi.balance = -5_000_000
        e['historial'] = [{'temporada': 1, 'equipo': mi.nombre, 'objetivo_resultado': resultado}]
        base_ref, aporte, extra, _ = E.aporte_usuario(e, mi.balance)
        assert aporte == round(base_ref * pct)
        F.aplicar_presupuesto_temporada(e)
        assert mi.balance == -5_000_000 + aporte + extra
    e['historial'][-1].update(objetivo_resultado='superado', campeon_liga=mi.nombre)
    e['datos_carrera']['campeones_copas'] = [{'temporada': 1, 'champions': mi.nombre}]
    b, aporte, _, _ = E.aporte_usuario(e, mi.balance)
    assert aporte == round(b * .35)
    assert E._aporte(100, 'arabia', 'cumplido', False, False) == 30
    assert E._aporte(100, 'mls', 'superado', False, False) == 50


def test_television_y_salarios():
    e = base()
    mi, liga = e['mi_equipo'], e['liga']
    inicial = mi.balance
    salario = mi.jugadores[0].salario
    F.anotar_ascenso(e, [mi], liga.equipos[1:4], liga.tipo)
    assert not e['datos_carrera'].get('fondos_ascenso')
    premio = MI._rango(liga.tipo, 1)[0]
    assert MI.aplicar_ascenso(mi, liga.tipo, e) == premio // 5
    assert mi.jugadores[0].salario == round(salario * 1.4)
    for jornada in range(1, liga.num_jornadas + 1):
        liga.jornada_actual = jornada
        E.jornada_tv(e)
        E.jornada_tv(e)
    assert mi.balance == inicial + premio
    assert not e['datos_carrera']['television_pendiente']
    otro = liga.equipos[0]
    caja = otro.balance
    MI.aplicar_ascenso(otro, liga.tipo, e)
    assert otro.balance == caja + premio
    e['_economia_salarios_movidos'] = set()
    MI.aplicar_descenso(mi, e)
    assert abs(mi.jugadores[0].salario - salario) <= 1
    E.ascenso(e, mi, premio + 3)
    liga.jornada_actual = 1
    E.jornada_tv(e)
    pendiente = e['datos_carrera']['television_pendiente'][mi.nombre]['pendiente']
    e['mi_equipo'] = otro
    previo = mi.balance
    E.liquidar_tv(e, mi)
    assert mi.balance == previo + pendiente


def test_ia_y_exoticos():
    e = base()
    for liga, tipo, div in MI.ligas_de_la_partida(e):
        if tipo in ('arabia', 'mls'):
            for eq in liga.equipos:
                assert eq.balance >= F.masa_salarial(eq, e) // 2
    exotico = e['primera_division']['arabia'].equipos[0]
    j = exotico.jugadores[0]
    j.salario = 0
    E.inicial(exotico, 'arabia', e)
    assert j.salario == F.salario_mercado(j, 'arabia', 1)
    mi = e['liga'].equipos[0]
    mi.balance = 100_000_000
    assert E.presupuesto_ia(e, mi, 'premier', 10_000_000, 'fallado', False, 0) == 15_000_000
    mi.balance = -300
    assert E.presupuesto_ia(e, mi, 'premier', 10_000_000, 'fallado', False, 100) == 100


def test_espaldarazo():
    e = base()
    mi = e['mi_equipo']
    obj = D.definir_objetivo(e)
    assert obj['presupuesto_ref'] == E.ingresos(e)
    obj['pos_max'] = 8
    op = D.opciones_espaldarazo(e)[1]
    assert op['monto'] == int(E.ingresos(e) * .30)
    assert op['devolucion_ok'] == op['monto'] // 2
    assert op['devolucion_fallo'] == round(op['monto'] * 1.25)
    caja = mi.balance
    assert D.pedir_espaldarazo(e, 1)[0]
    assert mi.balance == caja + op['monto']
    assert E.deuda_cierre(e, obj, obj['pos_max']) == op['devolucion_ok']
    calif = D.calif_dt(e)
    assert E.deuda_cierre(e, obj, obj['pos_max'] + 1) == op['devolucion_fallo']
    assert D.calif_dt(e) == calif - 10
    e['temporada'] += 1
    assert E.bloqueado(e) and E.aporte_usuario(e, mi.balance)[1] == 0
    assert not D.pedir_espaldarazo(e, 0)[0]


def test_convertir():
    e = base(None)
    mi = e['mi_equipo']
    D.definir_objetivo(e)
    F.anotar_movimiento(e, 'Fondo de recién ascendido', 20_000_000, 'directiva')
    F.anotar_movimiento(e, 'Premio de ascenso', 60_000_000, 'premios')
    mi.balance = 150_000_000
    previa = E.vista_previa(e)
    assert previa == {'caja_actual': 150_000_000, 'caja_realista': 82_000_000}
    assert mi.balance == 150_000_000 and E.pendiente(e)
    normal = copy.deepcopy(e)
    assert E.convertir(normal)
    assert normal['mi_equipo'].balance == previa['caja_realista']
    assert E.convertir(e, caja=5_000_000)
    assert e['mi_equipo'].balance == 5_000_000
    assert e['datos_carrera']['objetivo']['saldo_minimo'] <= 5_000_000
    assert e['datos_carrera']['television_pendiente'][mi.nombre]['pendiente'] == 48_000_000
    assert not E.convertir(e, caja=10_000_000)
    cargada = _recargar(e)
    assert E.realista(cargada) and cargada['mi_equipo'].balance == 5_000_000
    assert cargada['datos_carrera']['television_pendiente'] == e['datos_carrera']['television_pendiente']


def test_prestados_y_meta_internacional():
    e = base()
    mi, rival = e['mi_equipo'], e['liga'].equipos[0]
    jugador = mi.jugadores.pop()
    sueldo = jugador.salario
    jugador.prestamo = {'dueno': mi.nombre, 'club': rival.nombre, 'pct_dueno': 50}
    rival.jugadores.append(jugador)
    E.preparar_salarios_division(e)
    E.salarios_division(e, rival, False)
    E.salarios_division(e, mi, True)
    E.cerrar_salarios_division(e)
    assert jugador.salario == round(sueldo * 1.4)

    @E.con_sueldos_ia
    def cuentas_lote(estado):
        assert E.masa_salarial_ia(estado, mi) == F.masa_salarial(mi, estado)
        assert E.masa_salarial_ia(estado, rival) == F.masa_salarial(rival, estado)
    cuentas_lote(e)
    assert '_economia_cedidos_ia' not in e
    obj = D.definir_objetivo(e)
    obj['espaldarazo'] = {'liga': False, 'fase': 'Finalista', 'deuda': 100, 'devolucion_fallo': 250}
    e['copa_mejor_fase_temp'] = 'Semifinal'
    assert E.deuda_cierre(e, obj, 1) == 250


def test_conversion_atomica_y_ref():
    from unittest.mock import patch
    e = base(None)
    caja = e['mi_equipo'].balance
    with patch.object(E, 'aporte_usuario', side_effect=RuntimeError("prueba de conversión")):
        assert not E.convertir(e)
    assert E.pendiente(e) and e['mi_equipo'].balance == caja
    assert E.convertir(e, caja=5_000_000)
    obj = e['datos_carrera']['objetivo']
    assert obj['presupuesto_ref'] == E.ingresos(e)
    assert obj['saldo_minimo'] == min(5_000_000, int(E.ingresos(e) * D.SALDO_MIN_PCT))
    assert obj['tope_salarial'] >= F.masa_salarial(e['mi_equipo'], e)


def test_club_propio_y_piso():
    from unittest.mock import patch
    e = base()
    mi = e['mi_equipo']
    mi.balance = -5_000_000
    with patch('alpha_football.club_propio.ajuste_presupuesto', return_value=(-10_000_000, 'Deuda')):
        info = E.presupuesto_usuario(e, mi.balance)
    assert info['total'] == mi.balance + info['aporte'] - 10_000_000
    e = base(None)
    e['mi_equipo'].balance = 1000
    F.anotar_movimiento(e, 'Fondo de recién ascendido', 50_000_000)
    assert E.convertir(e)
    assert e['mi_equipo'].balance == 1000


def calibrar(modo):
    """Misma semilla, tablas de resultados por nivel y cuatro rondas de mercado por cierre."""
    from alpha_football.formaciones import mejor_once
    from alpha_football import negociacion as N
    pagos = []
    registrar = N.registrar_pase

    def contabilizar(estado, jugador, de, a, monto, propio, confirmado=False):
        if not propio and monto > 0:
            pagos.append(a)
        return registrar(estado, jugador, de, a, monto, propio, confirmado)
    N.registrar_pase = contabilizar
    random.seed(3407)
    e = base(modo)
    MI.asignar_presupuestos_realistas(e, True, random.Random(3407))
    mi = e['mi_equipo']
    e['datos_carrera'].pop('desfase_temporadas', None)
    for t in range(1, 9):
        pagos.clear()
        e['temporada'] = t + 1
        azar = random.Random(3407 + t)
        for liga, tipo, div in MI.ligas_de_la_partida(e):
            for club in liga.equipos:
                club.puntos = int(club.ovr_promedio * 2 + azar.gauss(0, 12))
        NT.preparar(e)
        promo = TS.ascensos_descensos(e)
        e['liga'] = next(l for l, _, _ in MI.ligas_de_la_partida(e) if any(c is mi for c in l.equipos))
        CRE.cerrar_temporada(e, t, promo['movimientos'])
        NT.aplicar_objetivos(e)
        TS.reiniciar_ligas([l for l, _, _ in MI.ligas_de_la_partida(e)])
        NT.aplicar_topes(e)
        quiebras = MI.ingresos_fin_temporada(e, random.Random(5407+t))
        cajas = [c.balance / F.ingresos_esperados(c, 'premier', 1)
                 for c in e['primera_division']['premier'].equipos if c is not mi]
        compras = []
        for i, ventana in enumerate(['pretemporada', 'ventana', 'ventana', 'ventana']):
            compras.extend(MI.ronda_fichajes_ia(e, ventana, random.Random(6407+t*10+i)))
        exotic = {}
        for tipo in ('arabia', 'mls'):
            nombres = {c.nombre for c in e['primera_division'][tipo].equipos}
            exotic[tipo] = (sum(n in nombres for n in pagos), sum(n in nombres for n in quiebras))
        niveles = {}
        for liga, tipo, div in MI.ligas_de_la_partida(e):
            niveles[f'{tipo}/{div}'] = round(sum(sum(c.jugadores[i].overall for i in mejor_once(c.jugadores, "4-3-3")) /
                                              max(1, len(mejor_once(c.jugadores, "4-3-3"))) for c in liga.equipos) /
                                          len(liga.equipos), 2)
        NT.foto_objetivos_ia(e)
        print(modo, t, 'quiebras', len(quiebras), 'caja Premier', round(sum(cajas)/len(cajas), 3),
              'fichajes', sum(' ficha a ' in s for s in compras), 'compras', len(pagos), 'exoticos', exotic, 'niveles', niveles, flush=True)


def test_funcionamiento():
    """Mantener el club se cobra por jornada, una sola vez, y también a la IA; en holgada no existe."""
    from alpha_football.ui import finanzas_comun as FC
    e = base()
    mi, liga = e['mi_equipo'], e['liga']
    anual = E.funcionamiento_anual(E.ingresos(e))
    cobrado = 0
    for j in range(1, liga.num_jornadas + 1):
        liga.jornada_actual = j
        antes = mi.balance
        cobro = E.cobrar_funcionamiento(e, liga.num_jornadas)
        assert cobro > 0 and mi.balance == antes - cobro and E.cobrar_funcionamiento(e, liga.num_jornadas) == 0
        cobrado += cobro
    assert cobrado == anual and E.funcionamiento_info(e) == (anual, anual)
    # una partida que ya iba empezada paga solo lo que falta
    e = base()
    liga = e['liga']
    liga.jornada_actual = liga.num_jornadas // 2 + 1
    con = FC.cuentas(e)['proyeccion']
    cobro = E.cobrar_funcionamiento(e, liga.num_jornadas)
    assert abs(cobro - anual / liga.num_jornadas) <= 2
    assert e['datos_carrera']['funcionamiento']['funcionamiento_plan']['pendiente'] < anual / 2
    assert 'estricta' not in e['datos_carrera']
    e['datos_carrera']['economia'] = 'holgada'
    assert E.cobrar_funcionamiento(e, liga.num_jornadas) == 0 and E.funcionamiento_info(e) == (0, 0)
    assert FC.cuentas(e)['proyeccion'] > con
    club = e['liga'].equipos[3]
    holgado = MI.cuentas(e, club, 'premier', 1)
    e['datos_carrera']['economia'] = 'realista'
    assert MI.cuentas(e, club, 'premier', 1)[1] == holgado[1] + E.funcionamiento_anual(holgado[0])


def calibrar_usuario():
    from alpha_football import patrocinios as P
    from alpha_football.paises import BONO_LIGA
    for tipo, caso in [('premier', 'media tabla'), ('betplay', 'chico')]:
        random.seed(3407)
        inicial = _base(tipo, 1)
        liga = inicial['liga']
        orden = sorted(liga.equipos, key=lambda club: -club.ovr_promedio)
        elegido = orden[len(orden) // 2] if caso == 'media tabla' else orden[-1]
        idx = next(i for i, club in enumerate(liga.equipos) if club is elegido)
        e = _base(tipo, idx)
        F.asegurar_contratos(e)
        E.elegir(e, 'realista')
        mi, liga = e['mi_equipo'], e['liga']
        ingreso = E.ingresos(e)
        e['datos_carrera']['patrocinios'] = P._nuevo(e, random.Random(3407))
        obj = D.definir_objetivo(e)
        inicio = mi.balance
        minimo = inicio
        for j in range(1, liga.num_jornadas + 1):
            liga.jornada_actual = e['jornada'] = j
            F.procesar_jornada(e, j % 2 == 1, 1, 1)
            minimo = min(minimo, mi.balance)
        caja_liga = mi.balance
        posicion = obj['pos_max']
        bonos = BONO_LIGA[tipo]
        mi.balance += bonos[min(posicion - 1, len(bonos) - 1)]
        D.evaluar_temporada(e, posicion)
        P.evaluar_temporada(e, posicion, 1)
        e['historial'].append({'temporada': 1, 'equipo': mi.nombre, 'objetivo_resultado': 'cumplido'})
        e['temporada'] = 2
        F.aplicar_presupuesto_temporada(e)
        print(caso, mi.nombre, 'ingresos', ingreso, 'inicio', inicio, 'minimo', minimo,
              'caja tras jornadas', caja_liga, 'caja tras cierre', mi.balance,
              'crecimiento anual en ingresos', round((mi.balance - inicio) / ingreso, 3), flush=True)


if __name__ == '__main__':
    logging.disable(logging.CRITICAL)
    if '--calibrar' in sys.argv:
        calibrar(sys.argv[-1])
    elif '--usuario' in sys.argv:
        calibrar_usuario()
    else:
        for nombre, prueba in sorted(globals().copy().items()):
            if nombre.startswith('test_') and callable(prueba):
                prueba()
                print(nombre, 'OK')
