"""Entrenamientos personalizados: plan por línea, plan especial, semana y efectos.
Con `tabla` como argumento mide una temporada con cada semana lista (tarda unos minutos)."""
import sys, os, random, json, logging
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
from datetime import timedelta
from test_calendario import _e   # noqa: E402  (deja save.guardar_en_slot sin efecto)
from alpha_football import (calendario as CAL, correo as C, desarrollo as DES, dias as D, entrenamiento as EN,
                            forma as FO, models as M, posiciones as P, simulacion as SIM, temporada as T)


def _nuevo():
    e = _e(); D.hoy(e)
    EN.datos(e)['semilla'] = 7
    return e


def _sano(e, linea='MED'):
    j = next(j for j in e['mi_equipo'].jugadores if j.posicion == linea)
    j.lesion_dias, j.edad, j.potencial = 0, 19, 99
    return j


def _dias_libres(e, n):
    partidos, f, out = EN._dias_de_partido(e), D.hoy(e), []
    while len(out) < n:
        f += timedelta(days=1)
        if f not in partidos:
            out.append(f)
    return out


def _foto(e):
    return [(j.ataque, j.defensa, j.fisico, j.tecnica, j.mental, j.progreso_desarrollo) for j in e['mi_equipo'].jugadores]


def test_partida_vieja_o_danada_carga_en_automatico():
    e = _e()
    for basura in (None, 5, {'lineas': 3, 'semana': ['x'], 'especiales': [{}, 'a', None]}):
        e['datos_carrera']['entrenamiento'] = basura
        d = EN.datos(e)
        assert set(d['lineas'].values()) == {'auto'} and d['especiales'] == []
        assert EN.semana_actual(e) == 'equilibrada'
    assert json.loads(json.dumps(e['datos_carrera']['entrenamiento']))


def test_la_semana_se_edita_y_el_dia_de_partido_queda_bloqueado():
    e = _nuevo()
    while not any(x['partido'] for x in EN.semana(e)):
        D.avanzar_dia(e)
    s = EN.semana(e)
    assert len(s) == 7
    partido = next(x for x in s if x['partido'])
    libre = next(x for x in s if not x['partido'])
    assert not EN.cambiar_dia(e, partido['dia'], 'fuerte')
    assert EN.cambiar_dia(e, libre['dia'], 'fuerte') and EN.datos(e)['semana'][libre['dia']] == 'fuerte'
    assert not EN.cambiar_dia(e, libre['dia'], 'siesta') and not EN.cambiar_dia(e, 9, 'suave')
    antes = _foto(e)
    assert EN.pasar_dia(e, partido['fecha']) == 0 and _foto(e) == antes


def test_el_aviso_de_sobrecarga_solo_sale_cuando_toca():
    e = _nuevo()
    for clave, avisa in (('tranquila', False), ('equilibrada', False), ('a_muerte', True)):
        assert EN.aplicar_semana(e, clave) and EN.semana_actual(e) == clave
        assert bool(EN.aviso_sobrecarga(e)) is avisa, clave
    assert not EN.aplicar_semana(e, 'eterna')


def test_el_plan_automatico_solo_ayuda_a_los_jovenes():
    e = _nuevo()
    jovenes = [j for j in e['mi_equipo'].jugadores if j.edad <= EN.EDAD_JUVENIL]
    e['mi_equipo'].jugadores = [j for j in e['mi_equipo'].jugadores if j not in jovenes]
    antes = _foto(e)
    for f in _dias_libres(e, 1):
        EN.datos(e)['semana'] = ['suave'] * 7
        EN.pasar_dia(e, f)
    assert _foto(e) == antes
    assert jovenes, 'la prueba necesita algún joven'
    e['mi_equipo'].jugadores = [jovenes[0]]
    jovenes[0].potencial, avance = 99, jovenes[0].progreso_desarrollo
    EN.pasar_dia(e, next(iter(_dias_libres(e, 1))))
    assert jovenes[0].progreso_desarrollo > avance or jovenes[0].overall >= 99
    assert sum(EN.PROGRESO_DIA[x] for x in EN.SEMANAS['equilibrada'][1]) == 0
    assert sum(EN.ENERGIA_DIA[x] for x in EN.SEMANAS['equilibrada'][1]) == 0


def test_fuerte_cansa_y_hace_crecer_y_descanso_recupera():
    e = _nuevo()
    j = _sano(e)
    j.energia = 80.0
    EN.datos(e)['semana'] = ['fuerte'] * 7
    f1, f2 = _dias_libres(e, 2)
    EN.pasar_dia(e, f1)
    assert j.progreso_desarrollo > 0 or j.lesion_dias
    assert j.energia == 76.0
    j.lesion_dias = 0
    EN.datos(e)['semana'] = ['descanso'] * 7
    EN.pasar_dia(e, f2)
    assert j.energia == 80.0
    j.energia = 20.0
    EN.datos(e)['semana'] = ['fuerte'] * 7
    EN.pasar_dia(e, f1)
    assert j.energia == 20.0                                        # entrenar no hunde a quien ya está fundido


def test_el_ritmo_fuerte_sube_la_forma():
    e = _nuevo()
    j = _sano(e)
    j.notas_recientes, j.forma, j.forma_datos = [], '', {}
    assert FO.nivel(j) == 'normal'
    EN.aplicar_semana(e, 'equilibrada')
    for f in _dias_libres(e, 30):
        j.lesion_dias = 0
        EN.pasar_dia(e, f)
    assert FO.nivel(j) == 'normal'
    EN.aplicar_semana(e, 'a_muerte')
    for f in _dias_libres(e, 20):
        j.lesion_dias = 0
        EN.pasar_dia(e, f)
    assert FO.nivel(j) == 'buena'


def test_aprender_puesto_rasgo_y_atributo_tarda_tres_meses_y_avisa():
    e = _nuevo()
    js = [j for j in e['mi_equipo'].jugadores if j.posicion != 'POR'][:4]
    for j in js:
        j.rasgo, j.puestos_sec, j.lesion_dias = None, [], 0
        j.ataque, j.mental, j.potencial = 60, 60, 99
    from alpha_football import posiciones as P
    puesto = next(o for t, o in EN.opciones_especial(js[0]) if t == 'puesto')
    P.dias_curso, dias_curso = (lambda j, p: EN.DIAS_APRENDER), P.dias_curso      # aquí todos a 90: la cercanía va aparte
    assert EN.pedir_especial(e, js[0], 'puesto', puesto)[0]
    assert EN.pedir_especial(e, js[1], 'rasgo', 'lider')[0]
    assert EN.pedir_especial(e, js[2], 'atributo', 'ataque')[0]
    P.dias_curso = dias_curso
    ok, msg = EN.pedir_especial(e, js[3], 'atributo', 'mental')
    assert not ok and '3' in msg
    assert not EN.pedir_especial(e, js[0], 'puesto', 'POR')[0]
    EN.datos(e)['semana'] = ['suave'] * 7
    dias = _dias_libres(e, EN.DIAS_APRENDER)
    for f in dias[:45]:
        EN.pasar_dia(e, f)
    assert [round(x['avance'], 2) for x in EN.especiales(e)] == [0.5] * 3
    assert js[2].ataque == 61 and js[1].rasgo is None and puesto not in js[0].puestos_sec
    antes = len(C.bandeja(e))
    for f in dias[45:]:
        EN.pasar_dia(e, f)
    assert puesto in js[0].puestos_sec and js[1].rasgo == 'lider' and js[2].ataque == 63
    assert EN.especiales(e) == [] and len(C.bandeja(e)) == antes + 3


def test_el_atributo_no_pasa_el_potencial():
    e = _nuevo()
    j = _sano(e)
    j.ataque = j.defensa = j.fisico = j.tecnica = j.mental = 70
    j.potencial = 70
    for _ in range(10):
        EN._subir_atributo(j, 'ataque')
    assert j.ataque == 80 and j.overall <= 70


def test_el_plan_de_linea_reparte_sin_cambiar_la_media():
    e = _nuevo()
    j = _sano(e, 'DEF')
    fisico = j.fisico = 60
    total = j.ataque + j.defensa + j.fisico + j.tecnica + j.mental
    assert EN.fijar_linea(e, 'DEF', 'fisico') and not EN.fijar_linea(e, 'DEF', 'magia')
    EN.datos(e)['semana'] = ['suave'] * 7
    for f in _dias_libres(e, EN.DIAS_ENFOQUE):
        EN.pasar_dia(e, f)
    assert j.fisico == fisico + 1
    assert j.ataque + j.defensa + j.fisico + j.tecnica + j.mental == total
    antes = j.fisico
    for _ in range(10):
        DES.subir_media(j, random.Random(_))
    assert j.fisico == antes + 10                                   # el enfoque entra en cada subida
    EN.fijar_linea(e, 'DEF', 'auto')
    assert 'foco' not in j.forma_datos


def test_a_muerte_lesiona_mas_y_avisa_por_correo():
    cuenta = {}
    for clave in ('equilibrada', 'a_muerte'):
        e = _nuevo()
        EN.aplicar_semana(e, clave)
        n = 0
        for f in _dias_libres(e, 250):
            for j in e['mi_equipo'].jugadores:
                j.lesion_dias, j.energia = 0, 100.0
            n += EN.pasar_dia(e, f)
        cuenta[clave] = n
    assert cuenta['a_muerte'] > 3 * max(1, cuenta['equilibrada']), cuenta
    assert any('entrenamiento' in m['asunto'] for m in C.bandeja(e))


def test_avanzar_los_dias_entrena_y_se_guarda():
    e = _nuevo()
    EN.aplicar_semana(e, 'a_muerte')
    EN.fijar_linea(e, 'DEL', 'ataque')
    D.continuar(e, parar=False)
    assert any((j.forma_datos or {}).get('ritmo', 0) > 0.3 for j in e['mi_equipo'].jugadores)
    j = _sano(e, 'DEL')
    otro = M.Jugador.from_dict(j.to_dict())
    assert otro.forma_datos.get('foco') == 'ataque' and 'ritmo' in otro.forma_datos


# --- Tabla de una temporada con cada semana ───────────────────────────────────

def temporada(semana, semilla):
    """Una temporada entera (partidos, días y cierre). `semana` None = sin entrenamiento (como antes)."""
    random.seed(semilla)
    e = _e('premier', semilla % 4); D.hoy(e)
    original = EN.pasar_dia
    if semana is None:
        EN.pasar_dia = lambda *a: 0
    else:
        EN.aplicar_semana(e, semana)
        EN.datos(e)['semilla'] = semilla
    mi = e['mi_equipo']
    antes = [(j, j.overall, j.edad) for j in mi.jugadores]
    baja = {id(j): j.lesion_dias for j in mi.jugadores}
    lesiones, energia, pasos = 0, 0.0, 0
    try:
        for _ in range(800):
            r = SIM.paso(e, T.fin(e))
            for j in mi.jugadores:
                lesiones += j.lesion_dias > baja.get(id(j), 0)
                baja[id(j)] = j.lesion_dias
            energia += sum(j.energia for j in mi.jugadores) / len(mi.jugadores)
            pasos += 1
            if r['tipo'] == 'fin':
                break
    finally:
        EN.pasar_dia = original
    DES.progresar_pasivo(mi, 1, random.Random(semilla))
    grupos = ([j.overall - o for j, o, ed in antes if ed <= 23], [j.overall - o for j, o, ed in antes if ed > 30],
              [j.overall - o for j, o, _ed in antes])
    return [sum(g) / max(1, len(g)) for g in grupos] + [lesiones, energia / pasos]


def tabla(n=16):
    from multiprocessing import Pool
    print(f"{'semana':<14}{'jóvenes':>9}{'vet 31+':>9}{'todos':>8}{'lesiones':>10}{'energía':>9}")
    with Pool(4) as pool:
        for semana in (None, 'tranquila', 'equilibrada', 'a_muerte'):
            rs = pool.starmap(temporada, [(semana, s) for s in range(n)])
            m = [sum(c) / n for c in zip(*rs)]
            print(f"{semana or 'como antes':<14}{m[0]:>9.2f}{m[1]:>9.2f}{m[2]:>8.2f}{m[3]:>10.1f}{m[4]:>9.1f}",
                  flush=True)


def _al_partido(plan_vispera, plan_dos=None):
    """Una carrera parada en el día del primer partido, con ese entrenamiento la víspera (y dos días antes)."""
    e = _nuevo()
    partidos = EN._dias_de_partido(e)
    EN.datos(e).update(semana=['suave'] * 7, cuida=[])
    while D.hoy(e) not in partidos:
        f = D.hoy(e) + timedelta(days=1)
        cerca = EN._cerca(f, partidos)
        EN.datos(e)['semana'][f.weekday()] = {1: plan_vispera, 2: plan_dos or 'suave'}.get(cerca, 'suave')
        D.avanzar_dia(e)
    return e


def test_la_vispera_deja_las_piernas_pesadas_o_frescas():
    from alpha_football import energia as EG
    casos = {('fuerte', None): 1.0, ('suave', None): 0.0, ('descanso', None): -1.0, ('suave', 'fuerte'): 0.5,
             ('fuerte', 'fuerte'): 1.0, ('descanso', 'fuerte'): -0.5}
    for (uno, dos), valor in casos.items():
        e = _al_partido(uno, dos)
        assert {EG.piernas(j) for j in e['mi_equipo'].jugadores} == {valor}, (uno, dos)
    e = _al_partido('fuerte')
    j = e['mi_equipo'].jugadores[5]
    con = (j.poder_ataque_efectivo(), EG.gasto_por_minuto(j), EG.factor_lesion(90, j))
    EG.cerrar_partido(e['mi_equipo'], {}, incidencias=[])               # solo dura un partido
    sin = (j.poder_ataque_efectivo(), EG.gasto_por_minuto(j), EG.factor_lesion(90, j))
    assert EG.piernas(j) == 0
    assert abs(con[0] / sin[0] - .97) < 1e-6 and abs(con[1] / sin[1] - 1.10) < 1e-6 and abs(con[2] / sin[2] - 1.5) < 1e-6


def test_la_semana_equilibrada_cuida_la_vispera_y_la_mano_manda():
    e = _nuevo()
    vistos = 0
    for _ in range(40):
        for x in EN.semana(e):
            if not x['partido'] and EN._cerca(x['fecha'], EN._dias_de_partido(e)):
                assert x['intensidad'] != 'fuerte'
                vistos += 1
        assert EN.aviso_vispera(e) == ''
        if not D.avanzar_dia(e)['dias']:
            break
    assert vistos
    e = _nuevo()
    while not any(EN._cerca(x['fecha'], EN._dias_de_partido(e)) == 1 and k for k, x in enumerate(EN.semana(e))):
        D.avanzar_dia(e)
    x = next(x for k, x in enumerate(EN.semana(e)) if k and EN._cerca(x['fecha'], EN._dias_de_partido(e)) == 1)
    assert EN.cambiar_dia(e, x['dia'], 'fuerte')
    assert next(y for y in EN.semana(e) if y['dia'] == x['dia'])['intensidad'] == 'fuerte' and 'pesadas' in EN.aviso_vispera(e)


if __name__ == '__main__':
    logging.disable(logging.CRITICAL)
    if 'tabla' in sys.argv:
        tabla()
    else:
        for nombre, f in list(globals().items()):
            if nombre.startswith('test_') and callable(f):
                f()
                print('OK', nombre)
