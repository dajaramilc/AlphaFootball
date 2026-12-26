# -*- coding: utf-8 -*-
"""El jugador también decide: que la IA tenga plata no basta para llevárselo."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_mercado_0426 import estado_carrera
from alpha_football import market as M, mercado_ia as MIA, voluntad as V


def _clubes(e):
    return {eq.nombre: (eq, t, d) for liga, t, d in MIA.ligas_de_la_partida(e) for eq in liga.equipos}


def _crack(e, nombre):
    return next((j, c) for c in _clubes(e).values() for j in c[0].jugadores if j.nombre_completo == nombre)


def _contra(e, nombre, destino):
    j, origen = _crack(e, nombre)
    return V.ganas(j, *origen, *_clubes(e)[destino], e)


def test_pecsi_no_va_a_un_club_medio_y_un_crack_no_baja():
    e = estado_carrera()
    werder = 'Stuttgarra'
    p, motivo = _contra(e, 'Lionel Pecsi', werder)
    assert p == 0 and motivo
    assert _contra(e, 'Kylian Mbappenal', werder)[0] == 0
    j, origen = _crack(e, 'Ousmane Dembelesión')
    p_city = V.ganas(j, *origen, *_clubes(e)['Manchester Billete'], e)[0] * V.inquietud(j, *origen, e)
    assert p_city < 0.06, p_city                    # puede pasar algún día, no de primerazo


def test_el_veterano_si_se_va_a_arabia_y_el_joven_no():
    e = estado_carrera()
    j, origen = _crack(e, 'Harry Caña')
    arabia = _clubes(e)['Al-Fatal']
    e['temporada'] = 3
    j.edad = 34
    p_vet = V.ganas(j, *origen, *arabia, e)[0]
    assert p_vet > 0.2
    j.edad = 26
    p_jov = V.ganas(j, *origen, *arabia, e)[0]
    assert 0 < p_jov <= V.PROB_SUELDO_FIGURA_JOVEN and p_jov < p_vet / 5


def test_la_decision_no_cambia_por_insistir():
    e = estado_carrera()
    clubes = list(_clubes(e).values())
    j = clubes[0][0].jugadores[5]
    for c in clubes[1:30]:
        assert len({V.quiere_ir(j, *clubes[0], *c, e) for _ in range(5)}) == 1


def test_una_ventana_entera_con_plata_de_sobra_es_creible():
    e = estado_carrera()
    donde = {id(j): (c[0].nombre, V.cartel(*c)) for c in _clubes(e).values() for j in c[0].jugadores}
    for liga, _t, _d in MIA.ligas_de_la_partida(e):
        for eq in liga.equipos:
            eq.balance = int(eq.balance * 3)
    azar = random.Random(7)
    for _ in range(12):
        MIA.ronda_fichajes_ia(e, 'ventana', azar)
    movidos = [(j, donde[id(j)], c) for c in _clubes(e).values() for j in c[0].jugadores
               if id(j) in donde and donde[id(j)][0] != c[0].nombre]
    figuras = [(j, a, c) for j, a, c in movidos if j.overall >= 85]
    for j, a, c in sorted(movidos, key=lambda m: -m[0].overall)[:25]:
        print(f"    {j.overall} {j.nombre_completo} ({j.edad}): {a[0]} -> {c[0].nombre}")
    print(f"    movidos {len(movidos)}, figuras {len(figuras)}")
    assert len(movidos) > 40                             # el mercado sigue vivo
    assert len(figuras) <= 6
    for j, _a, c in figuras:
        assert V.cartel(*c) >= j.overall - 9 or V.es_retiro(j, c[1]), (j.nombre_completo, c[0].nombre)


def test_las_locuras_son_pocas_y_nunca_en_la_primera_ventana():
    e = estado_carrera()
    figuras = [j for c in _clubes(e).values() for j in c[0].jugadores if j.overall >= V.FIGURA]
    assert not any(V.locura(j, e) for j in figuras)
    por_anio = []
    for t in range(2, 22):
        e['temporada'] = t
        por_anio.append(sum(V.locura(j, e) for j in figuras))
    print("    dispuestos a una locura por verano:", por_anio)
    assert 0.5 <= sum(por_anio) / 20 <= 4


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print(f"  {n}: OK")
