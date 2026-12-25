# -*- coding: utf-8 -*-
"""Reglas de directiva: despidos justos y ultimátum, recién ascendidos, ahorro y juveniles de la IA."""
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pygame; pygame.init()

from alpha_football import cantera as K, correo as C, directiva as D, finanzas as F, save, temporada as T
from alpha_football import temporadas as TS
from alpha_football.formaciones import mejor_once
from alpha_football.models import alineacion_por_defecto
from alpha_football.ui.menu import load_league_teams, _ligas_por_division
from alpha_football.ui.objetivos_screen import texto_pedido

save.guardar_en_slot = lambda *a, **k: None


def estado():
    random.seed(7)
    liga = load_league_teams('premier')
    mi = liga.equipos[0]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segunda = _ligas_por_division(liga, {}, {})
    return {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
            'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras,
            'segunda_division': segunda, 'datos_carrera': {}, 'historial': []}


def _cerrar(e, posicion, confianza, **dc):
    """Evalúa una temporada con meta 'top 4' y devuelve el informe."""
    e['datos_carrera'].pop('despido_pendiente', None)
    e.pop('despido_pendiente', None)
    e['datos_carrera']['objetivo'] = {'temporada': e['temporada'], 'tipo': 'copa', 'pos_max': 4, 'texto': "Top 4",
                                      'presupuesto_ref': 10_000_000, 'tope_salarial': 10 ** 12, 'saldo_minimo': 0}
    e['datos_carrera'].update(confianza=confianza, **dc)
    e['mi_equipo'].balance = 50_000_000
    return D.evaluar_temporada(e, posicion)


def test_confianza_perdona_el_primer_fracaso():
    e = estado()
    info = _cerrar(e, 9, 60, advertencia_dt=False)
    assert not info['despido'] and info['perdon'] == 'confianza' and "confiábamos" in D.texto_evaluacion(info)
    assert _cerrar(e, 9, 59, advertencia_dt=False)['despido']
    assert _cerrar(e, 9, 90, advertencia_dt=True)['despido']          # solo el primero
    assert _cerrar(e, len(e['liga'].equipos) - 1, 90, advertencia_dt=False)['despido']   # descenso


def test_titulo_da_un_ano_de_credito():
    e = estado()
    _cerrar(e, 1, 20, advertencia_dt=True)
    assert e['datos_carrera']['credito_titulo'] == 2
    e['temporada'] = 2
    info = _cerrar(e, 9, 20, advertencia_dt=True)
    assert not info['despido'] and info['perdon'] == 'credito' and "crédito" in D.texto_evaluacion(info)
    assert 'credito_titulo' not in e['datos_carrera']                  # gastado
    e['temporada'] = 3
    assert _cerrar(e, 9, 20, advertencia_dt=True)['despido']
    _cerrar(e, 1, 20); e['temporada'] = 4
    _cerrar(e, 3, 70); e['temporada'] = 5                              # no lo necesitó: igual se pierde
    assert _cerrar(e, 9, 20, advertencia_dt=False)['despido']
    _cerrar(e, 1, 20); e['temporada'] = 6                              # el descenso no lo salva
    assert _cerrar(e, len(e['liga'].equipos), 20)['despido']


def _jornadas(e, n):
    """Deja n partidos del user jugados."""
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    liga, mi = e['liga'], e['mi_equipo']
    if not liga.calendario:
        inicializar_calendario_liga(liga)
    mios = sorted((p for p in liga.calendario if mi.id in (p.local_id, p.visitante_id)), key=lambda p: p.jornada)
    for i, p in enumerate(mios):
        p.jugado = i < n


def test_ultimatum():
    for puntos, despedido in ((7, False), (6, True)):
        e = estado()
        e['datos_carrera']['confianza'] = 14
        _jornadas(e, 5)
        D.revisar_pedido(e)
        assert not D.pedido_activo(e)                                  # antes de la mitad no
        e['datos_carrera']['pedido'] = {'tipo': 'puntos', 'texto': "viejo", 'hasta': 16, 'resuelto': False}
        _jornadas(e, 12)
        D.revisar_pedido(e)
        p = D.pedido_activo(e)
        assert p['tipo'] == 'ultimatum' and p['hasta'] == 17           # reemplaza al pedido
        assert "Ultimátum" in C.bandeja(e)[0]['asunto']
        e['mi_equipo'].puntos += 3
        assert "3/7" in texto_pedido(p, 13, e['mi_equipo'].puntos)
        e['mi_equipo'].puntos += puntos - 3
        _jornadas(e, 17)
        D.revisar_pedido(e)
        assert bool(e.get('despido_pendiente')) == despedido and not D.pedido_activo(e)
        if not despedido:
            assert D.confianza(e) == 40
            e['datos_carrera']['confianza'] = 5
            D.revisar_pedido(e)
            assert not D.pedido_activo(e)                              # uno por temporada
    e = estado()
    e['datos_carrera']['confianza'] = 5
    _jornadas(e, e['liga'].num_jornadas - 4)                           # quedan menos de 5
    D.revisar_pedido(e)
    assert not D.pedido_activo(e)


def test_recien_ascendido():
    e = estado()
    tipo = 'premier'
    l1, l2 = e['primera_division'][tipo], e['segunda_division'][tipo]
    mi = l2.equipos[0]
    e.update(liga=l2, mi_equipo=mi, equipos=l2.equipos, temporada=2)
    for i, eq in enumerate(l1.equipos):
        eq.puntos = 100 - i
    for i, eq in enumerate(l2.equipos):
        eq.puntos = 100 - i
    salvados = l1.equipos[-5:-2]                                       # los tres últimos que no bajan
    esperado = sum(F.presupuesto_base(x, tipo, 1) for x in salvados) // 3 // 2
    TS.ascensos_descensos(e, (tipo,))
    fondo = e['datos_carrera']['fondos_ascenso'][mi.nombre]
    assert mi in l1.equipos and fondo['monto'] == esperado
    e['liga'] = l1
    obj = D.definir_objetivo(e)
    assert obj['texto'] == "No terminar último" and obj['pos_max'] == len(l1.equipos) - 1
    mi.balance = 1_000_000
    info = F.aplicar_presupuesto_temporada(e)
    assert mi.balance == info['total'] + esperado
    F.registrar(e, 'fichajes', 4_000_000)
    mi.balance -= 4_000_000
    antes = mi.balance
    F.caducar_fondos_ascenso(e)                                        # el mercado sigue abierto
    assert mi.balance == antes
    real = T.fecha
    try:
        T.fecha = lambda _e: T.ventanas(_e)['inicio'][1].replace(month=9, day=1)
        F.caducar_fondos_ascenso(e)
        F.caducar_fondos_ascenso(e)                                    # idempotente
    finally:
        T.fecha = real
    assert mi.balance == antes - (esperado - 4_000_000)
    assert "Caducó" in C.bandeja(e)[0]['asunto'] and mi.nombre not in e['datos_carrera']['fondos_ascenso']


def test_ahorro():
    e = estado()
    mi, liga = e['mi_equipo'], e['liga']
    from alpha_football import crecimiento as CR
    base = int(F.presupuesto_base(mi, liga.tipo, 1) * CR.factor(e, 'chequera'))      # el pilar de la chequera
    for saldo, ahorro in ((-1_000_000, 0), (8_000_000, 2_000_000), (base * 3, int(base * 0.30))):
        mi.balance = saldo
        sin = F.presupuesto_temporada(base, saldo, '')['total']
        assert F.aplicar_presupuesto_temporada(e)['ahorro'] == min(ahorro, F.TECHO_PRESUPUESTO - sin)
        assert mi.balance == min(F.TECHO_PRESUPUESTO, sin + ahorro)


def test_juveniles_de_la_ia():
    e = estado()
    clubes = [q for l, _t, _d in TS.ligas(e) for q in l.equipos if q is not e['mi_equipo']]
    eq = clubes[0]
    once = {id(eq.jugadores[i]) for i in mejor_once(eq.jugadores, "4-3-3")}
    suplente = next(j for j in eq.jugadores if id(j) not in once and j.posicion != 'POR')
    titular = next(j for j in eq.jugadores if id(j) in once)
    cedido = next(j for j in eq.jugadores if id(j) not in once and j is not suplente and j.posicion != 'POR')
    suplente.edad = titular.edad = cedido.edad = 34
    cedido.prestamo = {'dueno': 'Otro', 'pct_dueno': 50}
    n = len(clubes)
    assert len(K.renovar_ia(e, random.Random(1))) == n == len(K.renovar_ia(e, random.Random(2)))   # 2 por temporada
    assert suplente not in eq.jugadores and titular in eq.jugadores and cedido in eq.jugadores
    for q in clubes:
        for pos, minimo in F.MINIMO_POR_POSICION.items():
            assert sum(j.posicion == pos for j in q.jugadores) >= min(minimo, 1)
        assert len(q.jugadores) >= F.PLANTILLA_MINIMA


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f(); print(f"  {nombre}: OK")
