# -*- coding: utf-8 -*-
"""Sueldos de Arabia (3x) y MLS (2x): atractivo económico, negociación ida y vuelta, equilibrio y economía sana."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame  # noqa: E402
pygame.init()

from test_mercado_0426 import estado_carrera  # noqa: E402
from test_voluntad import _clubes, _crack  # noqa: E402
from alpha_football import (  # noqa: E402
    finanzas as F,
    mercado_ia as MIA,
    negociacion as N,
    noticias as NO,
    paises as P,
    voluntad as V,
)


def _nuevo_estado(tipo='premier', idx=0):
    e = estado_carrera(tipo, idx)
    F.asegurar_contratos(e)
    return e


def test_constante_y_sueldo_liga():
    assert P.SUELDO_LIGA == {'arabia': 3.0, 'mls': 2.0}
    assert V.sueldo_liga('arabia') == 3.0
    assert V.sueldo_liga('mls') == 2.0
    assert V.sueldo_liga('premier') == 1.0
    assert V.sueldo_liga('betplay') == 1.0
    assert V.sueldo_liga('arabia', 2) == 1.0   # solo 1.ª división
    assert V.sueldo_liga('mls', 2) == 1.0


def test_sueldos_medios_por_liga_y_partida_vieja():
    e = _nuevo_estado()
    ratios = {}
    for tipo in ('premier', 'laliga', 'arabia', 'mls'):
        lg = e['primera_division'][tipo]
        r = [j.salario / max(1, F.salario_mercado(j)) for eq in lg.equipos for j in eq.jugadores]
        ratios[tipo] = sum(r) / len(r)
    print("    ratios iniciales:", {k: round(v, 2) for k, v in ratios.items()})
    assert ratios['arabia'] >= 2.5, ratios['arabia']
    assert ratios['mls'] >= 1.7, ratios['mls']
    assert 0.9 <= ratios['premier'] <= 1.1
    assert 0.9 <= ratios['laliga'] <= 1.1

    # Partida vieja: asegurar_contratos no reescribe contratos existentes; sube al renovar la IA
    eq_ar = e['primera_division']['arabia'].equipos[0]
    j_viejo = eq_ar.jugadores[0]
    base_1x = F.salario_mercado(j_viejo)
    j_viejo.salario = base_1x
    j_viejo.contrato_anios = 2
    j_viejo.edad = 25          # titular joven: la IA lo renueva
    F.asegurar_contratos(e)
    assert j_viejo.salario == base_1x          # no reescribe de golpe
    e['temporada'] = 2
    F.cierre_temporada(e)
    assert j_viejo.salario == base_1x          # todavía le queda 1 año
    e['temporada'] = 3
    F.cierre_temporada(e)
    assert j_viejo.salario >= int(base_1x * 2.5), (j_viejo.salario, base_1x)

    # Traspaso de la IA hacia Arabia y MLS ajusta el sueldo al nivel de esa liga
    eq_eu = e['primera_division']['laliga'].equipos[1]
    j_eu = eq_eu.jugadores[5]
    sal_antes = F.salario_mercado(j_eu)
    MIA._traspasar(j_eu, eq_eu, eq_ar, 1_000_000, 'arabia', e)
    assert j_eu.salario >= int(sal_antes * 2.5), (j_eu.salario, sal_antes)
    eq_mls = e['primera_division']['mls'].equipos[0]
    MIA._traspasar(j_eu, eq_ar, eq_mls, 1_000_000, 'mls', e)
    assert int(sal_antes * 1.7) <= j_eu.salario <= int(sal_antes * 2.3), (j_eu.salario, sal_antes)


def test_partida_empezada_sube_una_vez_y_respeta_tu_club():
    e = _nuevo_estado('mls')
    mi, dc = e['mi_equipo'], e['datos_carrera']
    dc.pop('sueldos_por_liga', None)
    clubes = [q for t in ('arabia', 'mls', 'premier') for q in e['primera_division'][t].equipos]
    for q in clubes:
        for j in q.jugadores:
            j.salario = F.salario_mercado(j)
    antes = {id(j): j.salario for q in clubes for j in q.jugadores}
    assert F.migrar_sueldos_por_liga(e)
    for tipo, mult in (('arabia', 3), ('mls', 2), ('premier', 1)):
        for q in e['primera_division'][tipo].equipos:
            r = sum(j.salario for j in q.jugadores) / sum(antes[id(j)] for j in q.jugadores)
            assert abs(r - (1 if q is mi else mult)) < 0.1, (tipo, q.nombre, r)
    foto = [j.salario for q in clubes for j in q.jugadores]
    assert not F.migrar_sueldos_por_liga(e) and foto == [j.salario for q in clubes for j in q.jugadores]


def test_voluntad_figuras_jovenes_vs_veteranos_y_factores():
    e = _nuevo_estado()
    clubes = _clubes(e)
    arabia = clubes['Al-Hilo']
    mls = clubes['Inter Mi Ami']
    normal = clubes['Stuttgarra']
    e['temporada'] = 3

    # Figura joven (<27, 83+) en club de élite casi nunca se va
    j_jov, orig_jov = _crack(e, 'Kylian Mbappenal')
    j_jov.edad = 25
    j_jov.personalidad = 'normal'
    p_jov_ar, mot_jov = V.ganas(j_jov, *orig_jov, *arabia, e)
    p_jov_mls, _ = V.ganas(j_jov, *orig_jov, *mls, e)
    assert 0 < p_jov_ar <= V.PROB_SUELDO_FIGURA_JOVEN and mot_jov
    assert 0 < p_jov_mls <= p_jov_ar
    assert p_jov_ar * V.inquietud(j_jov, *orig_jov, e) < 0.01

    # Misma figura con 31 años (no es_retiro todavía): el sueldo abre la puerta con prob moderada
    j_jov.edad = 31
    assert not V.es_retiro(j_jov, 'arabia', orig_jov[1])
    p_vet_ar, mot_ar = V.ganas(j_jov, *orig_jov, *arabia, e)
    p_vet_mls, mot_mls = V.ganas(j_jov, *orig_jov, *mls, e)
    p_vet_norm, _ = V.ganas(j_jov, *orig_jov, *normal, e)
    assert p_vet_norm == 0.0
    assert 0.20 <= p_vet_ar <= 0.40 and 'sueldo' in mot_ar
    assert 0.12 <= p_vet_mls < p_vet_ar and 'sueldo' in mot_mls

    # Mercenario pesa más
    j_jov.personalidad = 'mercenario'
    assert V.ganas(j_jov, *orig_jov, *arabia, e)[0] > p_vet_ar

    # es_retiro sigue igual (33+)
    j_jov.edad = 33
    assert V.es_retiro(j_jov, 'arabia', orig_jov[1]) and V.es_retiro(j_jov, 'mls', orig_jov[1])
    j_jov.edad = 32
    assert not V.es_retiro(j_jov, 'arabia', orig_jov[1])

    # Jugador normal: a igual club, Arabia > MLS > liga normal; veterano (30+) > joven; club chico > élite
    eq_elite = clubes['Manchester Billete']
    eq_bajo = clubes['Once Faldas']
    j_n = next(x for x in eq_elite[0].jugadores if 75 <= x.overall <= 81)
    j_n.edad = 25
    j_n.personalidad = 'normal'
    p_norm = V.ganas(j_n, *eq_elite, arabia[0], 'alemania', 1, e)[0]
    p_mls_25 = V.ganas(j_n, *eq_elite, arabia[0], 'mls', 1, e)[0]
    p_ar_25 = V.ganas(j_n, *eq_elite, arabia[0], 'arabia', 1, e)[0]
    assert p_ar_25 > p_mls_25 > p_norm, (p_ar_25, p_mls_25, p_norm)
    j_n.edad = 31
    assert V.ganas(j_n, *eq_elite, *arabia, e)[0] > p_ar_25
    j_chico = next(x for x in eq_bajo[0].jugadores if 70 <= x.overall <= 77)
    j_chico.edad = 27
    assert V.ganas(j_chico, *eq_bajo, *arabia, e)[0] > p_ar_25


def test_opinion_y_sueldo_ida_y_vuelta():
    e = _nuevo_estado()
    clubes = _clubes(e)

    # 1) Tú diriges un club de Arabia: fichajes piden sueldo mayor (~3x), aceptan fácil y la opinión lo dice
    al_hilo = clubes['Al-Hilo'][0]
    e['mi_equipo'] = al_hilo
    e['liga'] = e['primera_division']['arabia']
    eq_eu = clubes['Aston Villano'][0]
    j_eu = next(x for x in eq_eu.jugadores if 77 <= x.overall <= 82)
    j_eu.edad = 30
    op_ar = V.opinion(e, j_eu, eq_eu)
    sal_ar = N.salario_pedido(j_eu, 'fichaje', 2.0)
    base_eu = F.salario_mercado(j_eu)
    assert op_ar['quiere'] and op_ar['texto'] == "Le brillaron los ojos con el sueldo", op_ar
    assert sal_ar >= int(base_eu * 2.5), (sal_ar, base_eu)

    # 2) Tú diriges Premier (liga más fuerte) y fichas de Arabia: pide cerca de lo de allá con pequeño descuento
    e2 = _nuevo_estado('premier', 0)
    eq_ar = e2['primera_division']['arabia'].equipos[0]
    j_ar = next(x for x in eq_ar.jugadores if 80 <= x.overall <= 86 and 25 <= x.edad <= 31)
    op_pr = V.opinion(e2, j_ar, eq_ar)
    assert op_pr['quiere'], op_pr
    sal_vuelta_pr = N.salario_pedido(j_ar, 'fichaje', 2.0)
    assert int(j_ar.salario * 0.75) <= sal_vuelta_pr < int(j_ar.salario * 1.05), (sal_vuelta_pr, j_ar.salario, op_pr)
    assert sal_vuelta_pr > F.salario_mercado(j_ar) * 2.0

    # 3) Tú diriges BetPlay (liga menos fuerte) y fichas de Arabia: sin descuento por vuelta a liga más fuerte
    e3 = _nuevo_estado('betplay', 0)
    eq_ar3 = e3['primera_division']['arabia'].equipos[0]
    j_ar3 = next(x for x in eq_ar3.jugadores if x.nombre_completo == j_ar.nombre_completo)
    j_ar3.exigencia = 1.0
    sal_vuelta_bp = N.salario_pedido(j_ar3, 'fichaje', 2.0, estado=e3, club=eq_ar3)
    assert sal_vuelta_bp >= j_ar3.salario, (sal_vuelta_bp, j_ar3.salario)
    assert sal_vuelta_pr < sal_vuelta_bp


def test_textos_en_noticias_y_clausula():
    assert V.texto_sueldo('arabia', 'premier') == "le triplican el sueldo"
    assert V.texto_sueldo('mls', 'premier') == "le duplican el sueldo"
    assert V.texto_sueldo('premier', 'arabia') == ""

    e = _nuevo_estado('premier', 0)
    mi = e['mi_equipo']
    al_hilo = e['primera_division']['arabia'].equipos[0]
    j = next(x for x in mi.jugadores if x.overall >= 82)
    N.registrar_pase(e, j, mi.nombre, al_hilo.nombre, 50_000_000, True)
    ultima = NO.lista(e)[0]
    assert "le triplican el sueldo" in ultima['cuerpo'], ultima['cuerpo']

    # Pago de cláusula desde Arabia: correo menciona el sueldo
    e2 = _nuevo_estado('premier', 0)
    mi2 = e2['mi_equipo']
    al_hilo2 = e2['primera_division']['arabia'].equipos[0]
    al_hilo2.balance = 10 ** 10
    for t, lg in e2['primera_division'].items():
        if t != 'arabia':
            for eq in lg.equipos:
                if eq is not mi2:
                    eq.balance = 0
    for eq in e2['primera_division']['arabia'].equipos[1:]:
        eq.balance = 0
    for x in mi2.jugadores:
        x.clausula = 10_000_000
        x.edad = 31
        x.personalidad = 'mercenario'
    res = MIA.pago_clausulas(e2, random.Random(3), prob=1.0)
    assert res is not None and not res['rechazo']
    correos = e2['datos_carrera'].get('correo') or []
    assert any("triplican el sueldo" in (m.get('cuerpo') or '').lower() for m in correos), correos


def test_equilibrio_cinco_ventanas_y_economia_sana():
    e = _nuevo_estado('premier', 0)
    MIA.asignar_presupuestos_realistas(e, False, random.Random(42))
    azar = random.Random(77)

    origen = {id(j): (eq.nombre, t) for l, t, d in MIA.ligas_de_la_partida(e) for eq in l.equipos for j in eq.jugadores}
    ovr_eu_antes = {t: sum(MIA._nivel(eq) for eq in e['primera_division'][t].equipos) / 12
                    for t in P.EUROPA}

    quiebras = {'arabia': 0, 'mls': 0}
    fichajes = {'arabia': 0, 'mls': 0}
    ventanas = 0
    for temp in range(1, 4):
        e['temporada'] = temp
        for v_idx in range(2):
            if ventanas < 5:
                e['liga'].jornada_actual = 1 if v_idx == 0 else 12
                for _ in range(5):
                    log = MIA.ronda_fichajes_ia(e, 'ventana', azar)
                    for l in log:
                        for t in ('arabia', 'mls'):
                            if any(l.startswith(eq.nombre + ' ficha a ') for eq in e['primera_division'][t].equipos):
                                fichajes[t] += 1
                ventanas += 1
        e['temporada'] = temp + 1
        F.cierre_temporada(e)
        qb = MIA.ingresos_fin_temporada(e, azar)
        for t in ('arabia', 'mls'):
            nombres = {eq.nombre for eq in e['primera_division'][t].equipos}
            quiebras[t] += sum(1 for q in qb if q in nombres)

    movs = {'arabia': [], 'mls': []}
    for t in ('arabia', 'mls'):
        for eq in e['primera_division'][t].equipos:
            for j in eq.jugadores:
                orig = origen.get(id(j))
                if orig and orig[1] not in ('arabia', 'mls'):
                    movs[t].append((orig[1], j.overall, j.edad, j.nombre_completo))

    for t in ('arabia', 'mls'):
        sub = movs[t]
        figs = [m for m in sub if m[1] >= V.FIGURA]
        jov_figs = [m for m in figs if m[2] < V.EDAD_FIGURA_JOVEN]
        vet_figs = [m for m in figs if m[2] >= V.EDAD_TENTACION]
        eu = [m for m in sub if m[0] in P.EUROPA]
        edad_med = sum(m[2] for m in sub) / max(1, len(sub))
        ovr_med = sum(m[1] for m in sub) / max(1, len(sub))
        print(f"    5 ventanas -> {t}: {len(sub)} llegados (Europa {len(eu)}), edad {edad_med:.1f}, "
              f"media {ovr_med:.1f}, figs {len(figs)} (30+: {len(vet_figs)}, <27: {len(jov_figs)})")
        assert len(jov_figs) <= 2, f"demasiadas figuras jóvenes a {t}: {jov_figs}"

    print(f"    3 temporadas economía: quiebras={quiebras}, fichajes={fichajes}")
    assert quiebras['arabia'] == 0 and quiebras['mls'] == 0, quiebras
    assert fichajes['arabia'] >= 20 and fichajes['mls'] >= 20, fichajes

    # Sueldos siguen altos tras 3 temporadas y clubes siguen con margen positivo
    for t, minimo in (('arabia', 2.5), ('mls', 1.7)):
        lg = e['primera_division'][t]
        r = [j.salario / max(1, F.salario_mercado(j)) for eq in lg.equipos for j in eq.jugadores]
        assert sum(r) / len(r) >= minimo, (t, sum(r) / len(r))
        con_margen = sum(1 for eq in lg.equipos if MIA.cuentas(e, eq, t, 1)[2] > 0)
        assert con_margen >= 10, (t, con_margen)

    # Ligas europeas no se vacían
    for t in P.EUROPA:
        ovr_desp = sum(MIA._nivel(eq) for eq in e['primera_division'][t].equipos) / 12
        assert ovr_desp >= ovr_eu_antes[t] - 3.0, (t, ovr_eu_antes[t], ovr_desp)


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f()
            print(f"  {n}: OK")
