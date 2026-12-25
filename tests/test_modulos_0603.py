# -*- coding: utf-8 -*-
"""Casos raros de los módulos de la 0.6.0.3: plantilla llena, cambio de temporada, técnico rival despedido, retos con
clubes renombrados, once cambiado, reto que arranca al minuto 30 y libro de momentos lleno."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_historias import nueva, H                       # noqa: E402  (pantalla dummy y main.py)
from alpha_football import (retos as R, momentos, club_propio, entrenadores as EN, market,
                            cantera as K)
from alpha_football.ui import match_screen as MS, retos_screen as RS, torneo_libre_screen as TS


def base():
    return {n: v[0] for n, v in R.clubes_fijos(TS._cargar_clubes).items()}


def test_fichar_con_plantilla_llena():
    e = nueva()
    mi = e['mi_equipo']
    while len(mi.jugadores) < market.PLANTILLA_MAXIMA:
        mi.jugadores.append(K.generar_canterano(e, mi, random.Random(len(mi.jugadores)), posicion='DEF'))
    inst = H.empezar(e, 'cancha_de_tierra', random.Random(1))
    antes, ident = len(K.cantera(e)), inst['elenco']['j']['id']
    H._fichar(e, inst, 'j')
    H._fichar(e, inst, 'j')
    assert len(K.cantera(e)) == antes + 1, 'un solo canterano'
    assert H.jugador(e, inst, 'j') is None
    mi.jugadores.pop()
    ok, msg = K.subir(e, ident)
    assert ok and H.jugador(e, inst, 'j') is not None, msg


def test_goles_despues_de_cambiar_de_temporada():
    e = nueva()
    inst = H.empezar(e, 'ultimo_baile', random.Random(1))
    j = H.jugador(e, inst, 'j')
    inst['foto'] = {'j': [12, 22]}
    j.goles, j.partidos_jugados = 1, 1
    assert {'gol', 'juega'} <= H._hechos_de(e, inst, set())


def test_tecnico_rival_despedido():
    e = nueva()
    inst = H.empezar(e, 'viejos_amigos', random.Random(1))
    H.revisar(e)
    assert inst in H.datos(e)['activas'], 'si nada cambia, sigue'
    club = next(x for x in e['liga'].equipos if x.nombre == inst['vars']['rival'])
    viejo = EN.dt_de(e, club)['nombre']
    EN.asignar(e, club, dict(EN.dt_de(e, club), nombre='Otro Profe'))
    H.revisar(e)
    fin = H.datos(e)['terminadas'][-1]
    assert fin['final'] == 'otro_dt' and viejo in fin['textos']['texto'] and '{' not in fin['textos']['texto'], fin


def test_la_salida_nombra_al_que_se_fue():
    e = nueva()
    inst = H.empezar(e, 'dos_que_no_se_hablan', random.Random(1))
    j2 = H.jugador(e, inst, 'j2')
    e['mi_equipo'].jugadores.remove(j2)
    H.revisar(e)
    assert inst['elenco']['j2']['nombre'] in H.datos(e)['terminadas'][-1]['textos']['texto']


def test_retos_con_clubes_renombrados():
    clubes = {}
    for i, eq in enumerate(base().values()):       # el editor les cambió el nombre a todos
        eq.nombre = f"Club {i}"
        clubes[eq.nombre] = eq
    for clave in R.RETOS:
        armar = getattr(R, f'_armar_{clave}', None)
        if armar is None:
            continue
        t = armar(clubes, 5)
        for f in t['fechas']:
            assert all(p['l'] != p['v'] for p in f['partidos']), clave
        if clave in ('colista', 'relampago', 'gigantes', 'cerrojo', 'mercado', 'nacionalidad', 'juveniles'):
            rivales = {n for f in t['fechas'] for p in f['partidos'] for n in (p['l'], p['v'])} - {t['mio']}
            assert len(rivales) == len(t['equipos']) - 1, (clave, rivales)


def test_cambiar_el_once_comprado_no_repite():
    t = R._armar_mercado(base(), 5)
    of = R.oferta_de(t)
    once = [j for linea, n in (('POR', 1), ('DEF', 4), ('MED', 3), ('DEL', 3)) for j in sorted(of[linea], key=lambda j: j.overall)[:n]]
    for _ in range(3):
        R.poner_once(t, once)
        nombres = [f"{j['nombre']} {j['apellido']}" for j in t['equipos'][t['mio']]['jugadores']]
        assert len(nombres) == len(set(nombres)), nombres


def test_reto_diario_deja_los_que_dice():
    clubes, vistos = base(), 0
    for d in range(1, 200):
        t = R.reto_del_dia(clubes, f"2027-{d % 12 + 1:02d}-{d % 28 + 1:02d}")
        if not {"Juegas con diez", "Sin tu figura"} <= set(t['regla_dia']):
            continue
        vistos += 1
        plantel, est = R._ids(t['equipos'][t['mio']]), t['estado'][t['mio']]
        libres = [j for j in plantel if not any((est.get(k) or {}).get(c) for k in (j.id, str(j.id)) for c in ('lesion', 'sanc'))]
        assert len(libres) == 10 and any(j.posicion == 'POR' for j in libres), (len(libres), est)
        if vistos == 3:
            return
    assert vistos


def test_tactica_en_un_reto_que_arranca_al_30():
    clubes = list(base().values())
    e = {'sim_estado': 'segundo_tiempo', 'sim_fin': 90, 'sim_eventos': []}
    pedidos, real = [], MS.PV.adelantar
    import alpha_football.engine as E
    sr = E.simular_rango
    E.simular_rango = lambda l, v, a, b, **k: (pedidos.append((a, b)), (0, 0, []))[1]
    MS.PV.adelantar = lambda *a, **k: None
    try:
        MS._resimular(e, clubes[0], clubes[1], None, 35)
        e['sim_estado'] = 'jugando'
        MS._resimular(e, clubes[0], clubes[1], None, 35)
    finally:
        E.simular_rango, MS.PV.adelantar = sr, real
    assert pedidos == [(36, 90), (36, 45)], pedidos


def test_libro_de_momentos_lleno():
    e = nueva()
    for i in range(momentos.MAX_LISTA + 5):
        momentos.anotar(e, 'debut', f"x{i}")
    for eq in e['liga'].equipos:
        eq.puntos = 0
    e['mi_equipo'].puntos = 60
    assert momentos.campeon_de_liga(e) is True and momentos.campeon_de_liga(e) is False


def test_la_charla_de_la_carrera_no_se_gasta_en_un_reto():
    for S in (RS, TS):
        assert {'charla_previa', 'prepartido_charla', 'postpartido'} <= set(S.CARRERA)


def test_ciudad_sin_mapa():
    b = {'pais': 'Atlántida', 'ciudad': ''}
    for _ in range(3):
        club_propio.sortear_ciudad(b, random.Random(1))
    assert b['ciudad'] == 'Villa Gol'


if __name__ == '__main__':
    import traceback
    fallas = 0
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            try:
                f()
                print(f"  {n}: OK")
            except Exception:
                fallas += 1
                print(f"  {n}: FAIL")
                traceback.print_exc()
    sys.exit(1 if fallas else 0)
