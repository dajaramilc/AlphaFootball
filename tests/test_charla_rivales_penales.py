"""Charla de vestuario, rivalidades y clásicos, tanda de penales jugada, y la cara de los técnicos."""
import sys, os, random
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
import test_presentacion_v410 as T
from alpha_football import ambiente, charla as CH, rivalidades as RV, tanda as TA, entrenadores
from alpha_football.partido_ctx import clave
from alpha_football.ui import laminas as L, match_screen as MS, penales_vivo as PV, rivales_screen as RS, vinetas as V

screen = T.screen


def _once(eq):
    por = next(j for j in eq.jugadores if j.posicion == 'POR')
    return [por] + sorted([j for j in eq.jugadores if j.posicion != 'POR'], key=lambda j: -j.penales)[:10]


# ---------------------------------------------------------------- charla
def test_charla_cambia_el_animo_y_el_partido():
    e = T.estado_carrera()
    once = _once(e['mi_equipo'])
    for tono, donde in (('calmar', {'defensa'}), ('motivar', {'ataque'}), ('exigir', {'ataque', 'defensa'})):
        ctx = NS(en_cancha={'l': once}, moral={}, efectos=[])
        r = CH.dar(e, ctx, 'l', tono, 'descanso', -1, 0, 45, random.Random(1))
        assert len(r['reacciones']) == 11 and r['texto'] and r['efecto']
        assert all(lado == 'l' and hasta == 45 + CH.MINUTOS and abs(f - 1) <= CH.TOPE_EFECTO + 1e-9 for lado, _d, f, hasta in ctx.efectos)
        assert {d for _l, d, _f, _h in ctx.efectos} in (donde, set())
        assert all(ctx.moral.get(clave(j), 0) == n for j, n in r['reacciones'])


def test_repetir_el_tono_cansa():
    e = T.estado_carrera()
    once = _once(e['mi_equipo'])
    medias = [CH.dar(e, NS(en_cancha={'l': once}, moral={}, efectos=[]), 'l', 'motivar', 'descanso', -1, 0, 45, random.Random(3))['media'] for _ in range(6)]
    assert medias[-1] < medias[0], medias


def test_charla_previa_pasa_una_sola_vez():
    e = T.estado_carrera()
    CH.previa(e, 'l', _once(e['mi_equipo']), 'exigir', 0, random.Random(2))
    guardado = dict(e['charla_previa']['moral'])
    ctx = NS(moral={}, efectos=[])
    CH.aplicar_previa(e, ctx); CH.aplicar_previa(e, ctx)
    assert ctx.moral == guardado and 'charla_previa' not in e


def test_partidos_grandes():
    e = T.estado_carrera()
    e['datos_carrera'] = {}
    a, b = next((a, b) for a in e['liga'].equipos for b in e['liga'].equipos if a is not b and RV.tipo(e, a, b) == 'clasico')
    e['mi_equipo'] = a
    assert CH.es_grande(e, a, b, 'liga') and not CH.es_grande(e, a, b, 'amistoso')


# ---------------------------------------------------------------- rivalidades
def test_historial_racha_y_frase():
    e = T.estado_carrera()
    r = e['liga'].equipos[3].nombre
    assert "primera vez" in RV.frase(e, r)
    for gf, gc in ((2, 0), (1, 1), (0, 1), (0, 2)):
        RV.anotar(e, r, gf, gc)
    RV.anotar(e, r, 1, 1, True, 'copa', (4, 2))
    h = RV.con(e, r)
    assert (h['pj'], h['g'], h['e'], h['p'], h['gf'], h['gc']) == (5, 1, 2, 2, 4, 5)
    assert h['racha'] == ('E', 1) and h['ultimos'][-1]['penales'] == [4, 2]
    for _ in range(15):
        RV.anotar(e, r, 1, 0)
    assert len(RV.con(e, r)['ultimos']) == RV.MAX_ULTIMOS and "ganado 10 seguidos" in RV.frase(e, r)
    import json; json.dumps(e['datos_carrera']['historial_rivales'])
    otro = e['liga'].equipos[5]
    e['mi_equipo'] = otro                                # con otro club se empieza de cero
    assert not RV.con(e, r)['pj']


def test_clasico_saca_mas_tarjetas():
    from alpha_football import engine as E
    e = T.estado_carrera()
    a, b = e['liga'].equipos[:2]

    def cuenta(clasico):
        random.seed(5)
        rs = [E.simular_partido(a, b, aplicar_fisico=False, ambiente=ambiente.Ambiente('X', clasico=clasico)) for _ in range(250)]
        return sum(1 for r in rs for ev in r.eventos if ev.get('tipo') in ('amarilla', 'roja', 'tarjeta'))
    normal, tenso = cuenta(False), cuenta(True)
    assert normal and tenso > normal * 1.1, (normal, tenso)


def test_pantalla_de_rivales():
    e = T.estado_carrera()
    RV.anotar(e, e['liga'].equipos[4].nombre, 3, 1)
    pygame.event.clear()
    assert RS.render(screen, e) is None
    T.key(pygame.K_PAGEDOWN); assert RS.render(screen, e) is None and e['rivales_sel'] > 0
    T.key(pygame.K_END); T.key(pygame.K_UP); assert RS.render(screen, e) is None
    T.key(pygame.K_ESCAPE); assert RS.render(screen, e) == 'career_screen'
    from alpha_football.ui import ayuda, career_screen as CA
    assert ayuda.items('rivales_screen', e)
    T.key(pygame.K_r); assert CA.render(screen, e) == 'rivales_screen'


# ---------------------------------------------------------------- penales
def _tanda(semilla, empiezo=True):
    e = T.estado_carrera()
    a, b = e['liga'].equipos[:2]
    x, y = _once(a), _once(b)
    return e, a, b, TA.nueva(x[1:] + x[:1], y[1:] + y[:1], x[0], y[0], random.Random(semilla), empiezo)


def test_tanda_siempre_termina_y_es_justa():
    goles, tiros, ganadas = 0, 0, 0
    base = _tanda(0)[3]
    for s in range(300):
        t = TA.nueva(base['mios'], base['suyos'], *base['porteros'], random.Random(s), s % 2 == 0)
        TA.resolver(t)
        a, b = TA.marcador(t)
        assert TA.terminada(t) and a != b and TA.gane(t) == (a > b)
        primeros = [id(x['jugador']) for x in t['tiros'] if x['mio']][:5]
        assert len(primeros) == len(set(primeros)), "repite cobrador antes de tiempo"
        goles += sum(x['res'] == 'gol' for x in t['tiros']); tiros += len(t['tiros']); ganadas += a > b
    assert .5 < goles / tiros < .85, goles / tiros
    assert .3 < ganadas / 300 < .75, ganadas


def test_nadie_repite_hasta_que_cobran_los_once():
    from types import SimpleNamespace
    from alpha_football import engine, torneo_libre
    from alpha_football.ui import match_screen as MS
    e = T.estado_carrera()
    a, b = e['liga'].equipos[:2]
    for q in (a, b):
        for j in q.jugadores:
            j.lesion_dias = 0
    x, y = _once(a), _once(b)
    ctx = SimpleNamespace(en_cancha={'l': x, 'v': y}, fuera=set())
    for q, once in ((a, x), (b, y)):                       # patean los que terminaron el partido, no la banca
        assert {id(j) for j in MS.once_penales(q, ctx)} == {id(j) for j in once}
        assert {id(j) for j in torneo_libre.cobradores(q, ctx)} == {id(j) for j in once}
    ctx.fuera.add(id(x[3]))
    assert len(MS.once_penales(a, ctx)) == 10, "el expulsado no patea"
    assert len(MS.once_penales(a, None)) == 11
    ctx.fuera.clear()
    mios, suyos = MS.once_penales(a, ctx), MS.once_penales(b, ctx)
    largas = 0
    for s in range(400):
        t = TA.nueva(mios, suyos, None, None, random.Random(s), True)
        TA.resolver(t)
        for quien in (True, False):
            fila = [id(k['jugador']) for k in t['tiros'] if k['mio'] is quien]
            for i in range(0, len(fila), 11):
                assert len(set(fila[i:i + 11])) == len(fila[i:i + 11]), "repite antes de que pasen los once"
    for j in mios + suyos:
        j.apellido = f"J{id(j)}"
    for s in range(400):                                   # la simulada, igual
        _g, _m, sec = engine.tanda_penales_jugadores(mios, suyos, random.Random(s))
        largas += len(sec) > 5
        for k in ('cobrador_local', 'cobrador_visitante'):
            fila = [r[k] for r in sec]
            for i in range(0, len(fila), 11):
                assert len(set(fila[i:i + 11])) == len(fila[i:i + 11]), "la simulada repite cobrador"
        a_, b_ = map(int, _m.split('-'))
        if len(sec) < 30:                                  # el marcador es lo que de verdad entró
            assert (a_, b_) == (sum(r['local_mete'] for r in sec), sum(r['visitante_mete'] for r in sec)), (_m, sec)
    # aunque la tanda pase de 60 tiros, siempre patean los dos
    t = TA.nueva(mios, suyos, None, None, random.Random(1), True)
    t['tiros'] = [{'mio': i % 2 == 0, 'jugador': None, 'res': 'gol', 'lado': 'izq', 'vuela': 'der', 'ronda': i // 2 + 1} for i in range(61)]
    assert not TA.terminada(t), "falta que responda el otro"
    assert largas > 40, "hace falta probar la muerte súbita"


def test_tanda_jugada_con_teclado():
    e, a, b, t = _tanda(5)
    e['mi_equipo'] = a
    d = PV.abrir(e, t, a, b, 'l', V.Reparto(a, b, e))
    ahora = [0]
    pygame.time.get_ticks, antes = (lambda: ahora[0]), pygame.time.get_ticks
    try:
        listo, i = False, 0
        while not listo:
            i += 1; assert i < 2000, d['fase']
            ahora[0] += 400
            teclas = [pygame.K_1 + i % 3] if d['fase'] == 'elige' else [pygame.K_RETURN] if i % 9 == 0 else []
            listo = PV.paso(screen, d, e, teclas, None, (0, 0))
    finally:
        pygame.time.get_ticks = antes
    assert TA.terminada(t)


# ---------------------------------------------------------------- en el partido
def test_clasico_en_vivo_entrada_y_charla_del_descanso():
    e = T.estado_carrera()
    e['datos_carrera'] = {}
    a, b = next((a, b) for a in e['liga'].equipos for b in e['liga'].equipos if a is not b and RV.tipo(e, a, b) == 'clasico')
    e['mi_equipo'] = a
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    inicializar_calendario_liga(e['liga'])
    p = next(p for p in e['liga'].calendario if {p.local_id, p.visitante_id} == {a.id, b.id})
    e['liga'].jornada_actual = p.jornada
    T._vivo(e)
    assert e.get('sim_entrada'), "el clásico no tiene su entrada"
    for _ in range(4):
        T.key(pygame.K_RETURN); MS.render(screen, e)
        if not e.get('sim_entrada'):
            break
    assert not e.get('sim_entrada')
    T._avanzar(e, 45)
    for _ in range(60):
        if e.get('sim_charla'):
            break
        e['sim_last_tick'] = -10 ** 9; e['sim_pausa_hasta'] = 0
        T.key(pygame.K_RETURN); MS.render(screen, e)
    assert e.get('sim_charla'), e.get('sim_estado')
    MS.render(screen, e); d = e['sim_charla']; assert not d.get('adentro')       # primero se apaga la pantalla
    d['entrada']['desde'] -= 800; pygame.event.clear(); MS.render(screen, e); assert screen.get_at((5, 5))[:3] == (0, 0, 0)
    T.key(pygame.K_2); MS.render(screen, e)
    fin = pygame.time.get_ticks() + 12_000
    while not d.get('adentro') and pygame.time.get_ticks() < fin:      # espera a oscuras a que estén todos dibujados
        assert screen.get_at((5, 5))[:3] == (0, 0, 0); pygame.time.wait(20); MS.render(screen, e)
    assert d['adentro'] and d['res'] is None                       # la tecla solo salta la entrada
    T.key(pygame.K_2); MS.render(screen, e)
    assert any('Charla del descanso' in c for c in e['sim_comentarios'])
    for _ in range(6):
        T.key(pygame.K_RETURN); MS.render(screen, e)
        if e['sim_charla'] is None:
            break
    assert e['sim_charla'] is None
    T._avanzar(e, 90)


def test_partido_normal_no_tiene_charla():
    e = T.estado_carrera()
    T._vivo(e)
    ctx_l, ctx_v = e['sim_ctx'].ids_equipo['l'], e['sim_ctx'].ids_equipo['v']
    eq = {x.id: x for x in e['liga'].equipos}
    assert not CH.es_grande(e, eq[ctx_l], eq[ctx_v], 'liga'), "este partido debía ser uno cualquiera"
    T._avanzar(e, 45)
    for _ in range(60):
        if e['sim_estado'] == 'segundo_tiempo':
            break
        assert not e.get('sim_charla')
        e['sim_last_tick'] = -10 ** 9; e['sim_pausa_hasta'] = 0
        T.key(pygame.K_RETURN); MS.render(screen, e)
    assert e['sim_estado'] == 'segundo_tiempo' and 'sim_charla' not in e
    assert not any('Charla del descanso' in c for c in e['sim_comentarios'])


# ---------------------------------------------------------------- técnicos
def test_cada_club_tiene_su_dt_dibujado():
    from alpha_football import aspecto, noticias as N
    e = T.estado_carrera()
    entrenadores.asegurar_dts(e)
    mi, otro = e['mi_equipo'], e['liga'].equipos[4]
    r = V.Reparto(mi, otro, e)
    assert r.tecnico('l') is not None
    assert entrenadores.dt_de(e, otro) and r.tecnico('v').clave == V.Reparto(mi, otro, e).tecnico('v').clave
    for nombre, f in aspecto.FICHAS_DT.items():
        assert nombre == aspecto.normal(nombre) and f['real'], nombre
        for rasgo, valor in f.items():
            if rasgo in aspecto.VOCABULARIO:
                assert valor in aspecto.VOCABULARIO[rasgo], (nombre, rasgo, valor)
    if aspecto.FICHAS_DT:
        nombre, f = next((n, f) for n, f in aspecto.FICHAS_DT.items() if f.get('color'))
        assert L.tecnico_rival({'nombre': nombre, 'edad': 50}).rasgos['color'] == f['color']


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print(f"  {nombre}: OK")
