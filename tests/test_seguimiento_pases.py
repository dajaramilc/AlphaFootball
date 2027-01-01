"""Seguimiento de pases: cada hecho real sale una sola vez, publica máx. 2 noticias (lo tuyo primero), cabe en 60 letras y aguanta partidas viejas y JSON."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_prensa import _estado   # noqa: E402 (arma pygame)
from alpha_football import negociacion as NG, noticias as N, noticias_gen as G, seguimiento_pases as SP, titulares as T
from alpha_football.posiciones import puesto_de

CLAVES_PASE = (
    'pase_debut', 'pase_primer_gol', 'pase_doblete', 'pase_sequia',
    'pase_revalorizado', 'pase_devaluado', 'pase_suplente', 'pase_lesion',
    'pase_contra_ex', 'pase_gol_ex', 'pase_vendido_brilla', 'pase_vendido_fracasa',
    'pase_reemplazo_rinde', 'pase_reemplazo_falla', 'pase_balance_mitad', 'pase_balance_cierre',
)


def _fichar(e, origen, j, monto=8_000_000, propio=True, destino=None):
    dest = destino or e['mi_equipo']
    origen.jugadores.remove(j)
    dest.jugadores.append(j)
    NG.registrar_pase(e, j, origen.nombre, dest.nombre, monto, propio)
    return j


def _vender(e, j, destino, monto=10_000_000):
    mi = e['mi_equipo']
    mi.jugadores.remove(j)
    destino.jugadores.append(j)
    NG.registrar_pase(e, j, mi.nombre, destino.nombre, monto, True)
    return j


def _media(j, n):
    for a in ('ataque', 'defensa', 'tecnica', 'mental', 'fisico'):
        setattr(j, a, n)


def _marcar_jornadas(liga, hasta):
    for p in liga.calendario:
        if p.jornada <= hasta:
            p.jugado = True
            if p.goles_local is None:
                p.goles_local, p.goles_visitante = 1, 0


def _revisar_y_publicar(e):
    hechos = SP.revisar(e)
    for _ in range((len(hechos) + 1) // 2):
        SP.publicar_jornada(e)
    return hechos


def test_titulares_de_pases_completos_y_caben():
    for clave in CLAVES_PASE:
        assert clave in T.BANCO, clave
        formas, cortas = T.BANCO[clave]
        assert len(set(formas)) >= 8, (clave, len(formas))
        assert len(set(cortas)) >= 3, (clave, len(cortas))
        for f in formas + cortas:
            assert '—' not in f and not f.endswith('.'), (clave, f)


def test_debut_primer_gol_y_doblete_sin_repetir():
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    j = _fichar(e, otro, otro.jugadores[0], monto=9_000_000)
    j.valor = 9_000_000
    mi.pj = 1
    j.partidos_jugados = 1; j.goles = 1; j.promedio_nota = 7.4
    hechos = _revisar_y_publicar(e)
    tipos = {h['tipo'] for h in hechos}
    assert 'pase_debut' in tipos and 'pase_primer_gol' in tipos, tipos
    # Segunda revisión con los mismos datos no repite nada
    assert SP.revisar(e) == []
    # En la siguiente jornada marca 2 goles: salta doblete una sola vez
    mi.pj = 2; j.partidos_jugados = 2; j.goles = 3
    hechos2 = _revisar_y_publicar(e)
    assert [h['tipo'] for h in hechos2] == ['pase_doblete']
    assert SP.revisar(e) == []


def test_sequia_delantero_suplente_y_lesion_al_llegar():
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    delantero = next(x for x in otro.jugadores if x.posicion == 'DEL')
    suplente = next(x for x in otro.jugadores if x is not delantero)
    lesionado = next(x for x in e['liga'].equipos[2].jugadores)
    _fichar(e, otro, delantero, monto=12_000_000)
    _fichar(e, otro, suplente, monto=7_000_000)
    _fichar(e, e['liga'].equipos[2], lesionado, monto=6_000_000)
    mi.pj = 5
    delantero.partidos_jugados = 5; delantero.goles = 0
    suplente.partidos_jugados = 0; suplente.lesion_dias = 0; suplente.partidos_sancion = 0
    lesionado.partidos_jugados = 1; lesionado.lesion_dias = 21
    tipos = {h['tipo'] for h in _revisar_y_publicar(e)}
    assert {'pase_sequia', 'pase_suplente', 'pase_lesion'} <= tipos, tipos
    assert SP.revisar(e) == []


def test_revalorizado_y_devaluado():
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    sube = _fichar(e, otro, otro.jugadores[0], monto=6_000_000)
    baja = _fichar(e, otro, otro.jugadores[0], monto=20_000_000)
    mi.pj = 3
    sube.partidos_jugados = 3; sube.valor = 10_500_000
    baja.partidos_jugados = 3; baja.valor = 11_000_000
    hechos = {h['tipo']: h for h in _revisar_y_publicar(e)}
    assert 'pase_revalorizado' in hechos and 'pase_devaluado' in hechos, hechos
    assert "$6.0M" in hechos['pase_revalorizado']['cuerpo'] and "$10.5M" in hechos['pase_revalorizado']['cuerpo']
    assert "$20.0M" in hechos['pase_devaluado']['cuerpo'] and "$11.0M" in hechos['pase_devaluado']['cuerpo']


def test_contra_ex_y_gol_a_ex():
    e = _estado(); mi = e['mi_equipo']; liga = e['liga']
    # Buscamos el primer partido de liga de mi_equipo para usar a ese rival como ex club
    partido = min((p for p in liga.calendario if mi.id in (p.local_id, p.visitante_id)), key=lambda p: p.jornada)
    rival_id = partido.visitante_id if partido.local_id == mi.id else partido.local_id
    ex_club = next(eq for eq in liga.equipos if eq.id == rival_id)
    j = _fichar(e, ex_club, ex_club.jugadores[0], monto=9_000_000)
    hechos_prev = {h['tipo']: h for h in _revisar_y_publicar(e)}
    assert 'pase_contra_ex' in hechos_prev and ex_club.nombre in hechos_prev['pase_contra_ex']['cuerpo']
    # Ahora se juega ese partido y el refuerzo anota contra su ex club
    partido.jugado = True
    partido.goles_local, partido.goles_visitante = (2, 1) if partido.local_id == mi.id else (1, 2)
    mi.pj = 1; j.partidos_jugados = 1; j.goles = 1
    e['postpartido'] = {'equipos': (mi, ex_club), 'filas_l': [{'nombre': j.nombre_completo, 'g': 1, 'a': 0, 'nota': 7.8}], 'filas_v': []}
    hechos_post = {h['tipo']: h for h in _revisar_y_publicar(e)}
    assert 'pase_gol_ex' in hechos_post and ex_club.nombre in hechos_post['pase_gol_ex']['cuerpo']
    assert SP.revisar(e) == []


def test_vendido_brilla_fracasa_y_reemplazo_rinde_falla():
    e = _estado(); mi = e['mi_equipo']
    club_a, club_b = e['liga'].equipos[1], e['liga'].equipos[2]
    # Vendemos dos jugadores y traemos dos reemplazos en sus mismos puestos
    v_brilla = next(x for x in mi.jugadores if x.posicion == 'DEL')
    v_fracasa = next(x for x in mi.jugadores if x.posicion == 'MED')
    _vender(e, v_brilla, club_a, monto=14_000_000)
    _vender(e, v_fracasa, club_b, monto=11_000_000)
    r_rinde = next(x for x in club_a.jugadores if x.posicion == 'DEL' and x is not v_brilla)
    r_rinde.puesto = puesto_de(v_brilla)
    r_falla = next(x for x in club_b.jugadores if x.posicion == 'MED' and x is not v_fracasa)
    r_falla.puesto = puesto_de(v_fracasa)
    _fichar(e, club_a, r_rinde, monto=10_000_000)
    _fichar(e, club_b, r_falla, monto=9_000_000)

    mi.pj = club_a.pj = club_b.pj = 6
    v_brilla.partidos_jugados = 5; v_brilla.goles = 6; v_brilla.promedio_nota = 7.9
    v_fracasa.partidos_jugados = 5; v_fracasa.goles = 0; v_fracasa.promedio_nota = 5.8
    r_rinde.partidos_jugados = 5; r_rinde.goles = 4; r_rinde.promedio_nota = 7.7
    r_falla.partidos_jugados = 5; r_falla.goles = 0; r_falla.promedio_nota = 5.9

    tipos = {h['tipo'] for h in _revisar_y_publicar(e)}
    assert {'pase_vendido_brilla', 'pase_vendido_fracasa', 'pase_reemplazo_rinde', 'pase_reemplazo_falla'} <= tipos, tipos
    assert SP.revisar(e) == []


def test_balance_mitad_y_cierre():
    e = _estado(); mi = e['mi_equipo']; liga = e['liga']; otro = liga.equipos[1]
    j = _fichar(e, otro, otro.jugadores[0], monto=15_000_000)
    mitad = liga.num_jornadas // 2
    _marcar_jornadas(liga, mitad)
    mi.pj = mitad; j.partidos_jugados = mitad; j.goles = 4; j.promedio_nota = 7.5
    hechos_m = {h['tipo']: h for h in _revisar_y_publicar(e)}
    assert 'pase_balance_mitad' in hechos_m and "$15.0M" in hechos_m['pase_balance_mitad']['cuerpo']
    assert 'pase_balance_cierre' not in hechos_m
    # Al cierre de temporada sale balance_cierre (también desde noticias_gen.generar_cierre_temporada)
    _marcar_jornadas(liga, liga.num_jornadas)
    mi.pj = liga.num_jornadas
    anteriores = set(SP._memoria(e)['vistos'])
    e['temporada'] = 2
    publicadas = G.generar_cierre_temporada(e, 1, mi, {})
    assert publicadas >= 1
    assert any(n.get('clave', '').startswith('segpase:1:pase_balance_cierre:') for n in N.lista(e))
    assert set(SP._memoria(e)['vistos']) - anteriores == {f'1:pase_balance_cierre:{mi.nombre}'}
    # No se repite si se vuelve a llamar
    antes = len(N.lista(e))
    assert SP.publicar_cierre(e, {'temporada': 1}) == 0 and len(N.lista(e)) == antes


def test_tope_2_noticias_por_jornada_y_lo_tuyo_primero():
    e = _estado(); mi = e['mi_equipo']; liga = e['liga']
    eq1, eq2, eq3 = liga.equipos[1], liga.equipos[2], liga.equipos[3]
    # Dos fichajes grandes de la IA en tu liga + dos tuyos en la misma jornada
    ia1, ia2 = eq1.jugadores[0], eq1.jugadores[1]
    _media(ia1, 86); _media(ia2, 85)
    _fichar(e, eq1, ia1, monto=40_000_000, propio=False, destino=eq2)
    _fichar(e, eq1, ia2, monto=35_000_000, propio=False, destino=eq3)
    mio1, mio2 = eq2.jugadores[0], eq3.jugadores[0]
    _fichar(e, eq2, mio1, monto=5_000_000, propio=True)
    _fichar(e, eq3, mio2, monto=4_000_000, propio=True)
    del N.lista(e)[:]
    for eq, j in ((eq2, ia1), (eq3, ia2), (mi, mio1), (mi, mio2)):
        eq.pj = 1; j.partidos_jugados = 1; j.goles = 1
    publicadas = SP.publicar_jornada(e)
    assert publicadas == 2
    notas = [n for n in N.lista(e) if str(n.get('clave', '')).startswith('segpase:')]
    assert len(notas) == 2
    assert all(mi.id in n['equipos_ids'] and len(n['titular']) <= N.MAX_TITULAR and '—' not in n['titular'] for n in notas), notas


def test_partida_vieja_y_json():
    e = _estado(); mi = e['mi_equipo']
    j = mi.jugadores[0]
    # Guardado viejo sin seguimiento_pases y pase sin fecha/puesto/temporada/monto
    e['datos_carrera'] = {'historial_pases': [{'jugador': j.nombre_completo, 'de': "Otro Club", 'a': mi.nombre, 'propio': True}],
                          'seguimiento_pases': None}
    mi.pj = 1; j.partidos_jugados = 1; j.goles = 1
    assert not _revisar_y_publicar(e), "de un pase viejo no se sabe qué hizo desde que llegó"
    j2 = _fichar(e, e['liga'].equipos[1], e['liga'].equipos[1].jugadores[0]); j2.partidos_jugados, mi.pj = j2.partidos_jugados + 1, 2
    assert 'pase_debut' in {h['tipo'] for h in _revisar_y_publicar(e)}, "lo que fiches desde ahora sí"
    # Toda la memoria es JSON puro y tras recargar no repite
    crudo = json.dumps(e['datos_carrera'])
    e['datos_carrera'] = json.loads(crudo)
    assert SP.revisar(e) == []
    # Con datos_carrera vacío no explota
    e['datos_carrera'] = {}
    assert SP.revisar(e) == [] and SP.publicar_jornada(e) == 0


def test_debut_y_goles_de_mitad_de_temporada_y_pendientes():
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    e['liga'].jornada_actual = 10
    mi.pj = 9
    j = otro.jugadores[0]; j.partidos_jugados = 9; j.goles = 4
    _fichar(e, otro, j, monto=0)
    mi.pj = 10; j.partidos_jugados = 10; j.goles = 7
    hechos = SP.revisar(e)
    assert SP._memoria(e)['vistos'] == []
    tipos = {h['tipo']: h for h in hechos}
    assert {'pase_debut', 'pase_primer_gol', 'pase_doblete'} <= tipos.keys()
    assert 'triplete' in tipos['pase_doblete']['cuerpo']
    assert 'm' not in tipos['pase_debut']['titular_datos']
    assert SP.publicar_jornada(e) == 2
    mem = SP._memoria(e)
    assert len(mem['vistos']) == 2 and mem['pendientes']
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))
    mi.pj = 11; j.partidos_jugados = 11
    assert SP.publicar_jornada(e) >= 1
    assert any('pase_debut' in k for k in SP._memoria(e)['vistos'])
    e['temporada'] = 2; mi.pj = j.partidos_jugados = j.goles = 1
    assert not {'pase_debut', 'pase_primer_gol'} & {h['tipo'] for h in _revisar_y_publicar(e)}
    e['temporada'] = 3
    SP.revisar(e)
    assert not SP._memoria(e)['pases']


def test_el_de_la_temporada_pasada_ya_no_es_novedad():
    """Marquinhos llegó en enero del año pasado: su doblete no es «2 goles en 2 partidos desde su llegada»."""
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    j = _fichar(e, otro, otro.jugadores[0], monto=9_686_786)
    SP.revisar(e)
    e['temporada'] = 2; mi.pj = j.partidos_jugados = 1; j.goles = 2
    assert not [h for h in SP.revisar(e) if h['tipo'] not in SP.SIEMPRE]
    assert not [h for h in SP.hechos_prensa(e) if h['tipo'] not in SP.SIEMPRE]


def test_partida_vieja_que_empieza_a_seguir_tarde():
    """El fichaje se hizo en la jornada 3 y el seguimiento empieza en la 11: ni debut ni cuentas inventadas."""
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    e['liga'].jornada_actual = 3
    j = _fichar(e, otro, otro.jugadores[0], monto=9_000_000)
    e['datos_carrera']['seguimiento_pases'] = None
    mi.pj, j.partidos_jugados, j.goles = 10, 10, 15
    SP.revisar(e)
    for pj, goles in ((11, 17), (2, 2), (8, 12)):
        mi.pj, j.partidos_jugados, j.goles = 11, pj, goles
        assert not {h['tipo'] for h in SP.revisar(e)} & {'pase_debut', 'pase_primer_gol', 'pase_doblete', 'pase_revalorizado'}
        assert 'PJ' not in (SP._evaluar_balance(e, mi, SP._pases_vigentes(e, mi.nombre, {}, 1), SP._memoria(e)['pases'],
                                                'pase_balance_mitad', 1, 11) or {})['cuerpo']


def test_primer_gol_solo_si_es_el_primero():
    """Se empezó a seguir cuando ya llevaba 15 goles en 19 partidos: no es su primer gol."""
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    j = _fichar(e, otro, otro.jugadores[0], monto=9_000_000)
    e['datos_carrera']['seguimiento_pases'] = None
    mi.pj, j.partidos_jugados, j.goles = 11, 19, 15
    assert 'pase_primer_gol' not in {h['tipo'] for h in SP.revisar(e)}
    mi.pj, j.partidos_jugados, j.goles = 12, 20, 16
    assert 'pase_primer_gol' not in {h['tipo'] for h in SP.revisar(e)}


def test_lo_que_no_salio_a_tiempo_no_sale():
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    j = _fichar(e, otro, otro.jugadores[0], monto=9_000_000); j.valor = 9_000_000
    mi.pj = j.partidos_jugados = j.goles = 1
    assert 'pase_debut' in {h['tipo'] for h in SP.revisar(e)}
    _marcar_jornadas(e['liga'], SP.JORNADAS_EN_COLA + 2)
    mi.pj, j.partidos_jugados = SP.JORNADAS_EN_COLA + 2, 2              # caducó: no vuelve con su segundo partido
    assert 'pase_debut' not in {h['tipo'] for h in SP.revisar(e)}


def test_ley_del_ex_no_usa_gol_de_copa():
    e = _estado(); mi = e['mi_equipo']; liga = e['liga']
    partido = min((p for p in liga.calendario if mi.id in (p.local_id, p.visitante_id)), key=lambda p: p.jornada)
    ex = next(eq for eq in liga.equipos if eq.id in (partido.local_id, partido.visitante_id) and eq is not mi)
    j = _fichar(e, ex, ex.jugadores[0])
    _marcar_jornadas(liga, partido.jornada)
    mi.pj = j.partidos_jugados = j.goles = 1
    rival_copa = next(eq for eq in liga.equipos if eq not in (mi, ex))
    e['postpartido'] = {'equipos': (mi, rival_copa), 'filas_l': [{'nombre': j.nombre_completo, 'g': 1}]}
    assert 'pase_gol_ex' not in {h['tipo'] for h in _revisar_y_publicar(e)}


def test_balance_libre_singular_y_titular_de_triplete():
    e = _estado(); mi = e['mi_equipo']; otro = e['liga'].equipos[1]
    j = _fichar(e, otro, otro.jugadores[0], monto=0)
    _marcar_jornadas(e['liga'], e['liga'].num_jornadas // 2)
    mi.pj = j.partidos_jugados = 2
    h = next(h for h in SP.revisar(e, False) if h['tipo'] == 'pase_balance_mitad')
    assert '1 refuerzo sin pagar traspasos' in h['cuerpo']
    assert 'm' not in h['titular_datos'] and 'monto' not in h['prensa_datos']
    datos = dict(h['titular_datos']); cortos = datos.pop('cortos')
    for _ in range(12):
        titular = T.elegir(e, 'pase_balance_mitad', cortos=cortos, **datos)
        assert '1 fichajes' not in titular and 'sin gastar' not in titular
        titular = T.elegir(e, 'pase_doblete', n='Pérez', a='Club', v=3)
        assert 'Doblete' not in titular


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
