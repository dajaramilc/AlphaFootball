# -*- coding: utf-8 -*-
"""Aprender otro puesto: jugando (si queda cerca) o con un curso que dura según la distancia; y las partidas viejas pasan una vez
a los puestos reales sin tocar nada más."""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_entrenamiento as TE

from alpha_football import correo as C, entrenamiento as EN, posiciones as P, vestuario as V
from alpha_football.models import Jugador


def _de(e, puesto, sec=()):
    j = next(j for j in e['mi_equipo'].jugadores if j.posicion == P.PUESTOS[puesto][1])
    j.puesto, j.puestos_sec, j.forma_datos, j.lesion_dias = puesto, list(sec), {}, 0
    return j


def test_el_curso_dura_segun_la_cercania():
    e = TE._nuevo()
    j = _de(e, 'LD')
    dias = {p: P.dias_curso(j, p) for p in ('CAD', 'DFC', 'LI', 'MC', 'DC')}
    assert dias['CAD'] == dias['DFC'] < dias['LI'] < dias['MC'] < dias['DC'], dias
    assert EN.pedir_especial(e, j, 'puesto', 'DC')[0]
    c = EN.especiales(e)[0]
    assert c['total'] == dias['DC']
    j.puestos_sec = ['MC']                                  # saber uno del medio acerca a los demás del medio
    assert P.dias_curso(j, 'MCO') < dias['DC']
    EN.datos(e)['especiales'][0].pop('total')               # curso empezado en una versión anterior: sigue a 90
    assert EN.especiales(e)[0]['total'] == EN.DIAS_APRENDER


def test_jugando_se_adapta_solo_a_lo_cercano():
    e = TE._nuevo()
    j = _de(e, 'LD')
    meta = P.partidos_adaptarse(j, 'CAD')
    assert meta and not P.partidos_adaptarse(j, 'DC') and not P.partidos_adaptarse(j, 'POR') and not P.partidos_adaptarse(j, 'LD')
    for n in range(meta * 2 - 1):
        V._adaptaciones(e, e['mi_equipo'], {j.id: 45}, {j.id: 'CAD'})
    assert 'CAD' not in j.puestos_sec and P.rodaje(j)[0][0] == 'CAD'
    antes = len(C.bandeja(e))
    j2 = Jugador.from_dict(j.to_dict())                     # se guarda con la partida
    assert P.rodaje(j2) == P.rodaje(j)
    V._adaptaciones(e, e['mi_equipo'], {j.id: 45}, {j.id: 'CAD'})
    assert j.puestos_sec == ['CAD'] and not P.rodaje(j) and len(C.bandeja(e)) == antes + 1
    assert P.rendimiento(j, 'CAD') == 0.97
    for _ in range(60):
        V._adaptaciones(e, e['mi_equipo'], {j.id: 90}, {j.id: 'DC'})
    assert j.puestos_sec == ['CAD'] and not P.rodaje(j)


def test_una_partida_vieja_pasa_a_los_puestos_reales_una_sola_vez():
    import gzip, json
    from alpha_football.rutas import raiz_juego
    base = json.loads(gzip.decompress((raiz_juego() / 'alpha_football/data/base_de_fabrica.json.gz').read_bytes()))
    real = next(j for v in base.values() if isinstance(v, list) for e in v for j in e.get('jugadores', [])
                if j.get('puesto') == 'DFC' and P._sec_estimados(Jugador.from_dict(j), 'LI'))
    viejo = dict(copy.deepcopy(real), puesto='LI', overall=77, goles=9)
    viejo['puestos_sec'] = P._sec_estimados(Jugador.from_dict(viejo), 'LI') + ['MCO']      # MCO lo aprendió en un curso
    otro = dict(copy.deepcopy(viejo), nombre='Otro')        # mismo id, otra persona
    linea = dict(copy.deepcopy(viejo), posicion='MED', puesto='MC')
    editado = dict(copy.deepcopy(viejo), puestos_sec=['MD', 'SD', 'DC'])      # nadie lo estimó así: lo puso el jugador
    datos = {'ligas': [{'equipos': [{'jugadores': [viejo, otro, linea, editado]}]}], 'datos_carrera': {}}
    assert P.poner_reales(datos) == 1
    assert viejo['puesto'] == 'DFC' and viejo['puestos_sec'] == (real.get('puestos_sec') or []) + ['MCO']
    assert (viejo['overall'], viejo['goles']) == (77, 9)
    assert otro['puesto'] == 'LI' and linea['puesto'] == 'MC' and editado['puesto'] == 'LI'
    viejo['puesto'] = 'LI'
    assert P.poner_reales(datos) == 0 and viejo['puesto'] == 'LI'


if __name__ == '__main__':
    for t in (test_el_curso_dura_segun_la_cercania, test_jugando_se_adapta_solo_a_lo_cercano,
              test_una_partida_vieja_pasa_a_los_puestos_reales_una_sola_vez):
        t()
        print(f"  {t.__name__}: OK")
    print("test_adaptacion_puestos: OK")
