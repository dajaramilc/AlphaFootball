"""Las jugadas en dos tiempos: siguen lo que dice el relato, todas se dibujan sin trabar y la tanda conserva su ritmo.
Uso: python tests/test_jugadas_vivas.py"""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import test_presentacion_v410 as T
from alpha_football import engine as EN, fantasia as F
from alpha_football.ui import gol_animado as G, jugadas_vivas as J, match_screen as MS, partido_visual as PV, penales_manga as PM, penales_vivo as PE, vineta_viva as VV

screen = T.screen


def _todas():
    """Cada evento posible del motor, con su frase."""
    f = lambda t: t.format(j='Pérez', a='Díaz', d='Gómez', c='Ruiz', eq='X')
    for a in EN._ATAQUE:
        yield from ({'tipo': 'tiro', 'detalle': f"{f(a)} {f(b)}"} for b in EN._FALLO)
        for defensas in EN._FRASES_DEFENSA_POR_POSICION.values():
            yield from ({'tipo': 'defensa', 'detalle': f"{f(a)} {f(b)}"} for b in defensas)
    for tipo, frases in (('atajada', EN._ATAJADA), ('ocasion', EN._PALO), ('penal_fallado', EN._PENAL_FALLO), ('falta', EN._FALTA), ('amarilla', EN._AMARILLA), ('roja', EN._ROJA)):
        for jugada in ('', 'libre', 'corner', 'centro'):
            yield from ({'tipo': tipo, 'detalle': f(b), 'jugada': jugada} for b in frases)
    for t in F.TRUCOS:                                                   # los lujos: el arranque lo manda el motor
        for frase in t['frases']:
            for final in F._ROBADA:
                yield {'tipo': 'defensa', 'detalle': f"{f(frase)} {f(final)}", 'lujo': {'clave': t['clave']}, 'como': t['arranque']}


def test_el_dibujo_sigue_el_relato():
    vistos = set()
    for ev in _todas():
        uno, dos = J.partes(ev)
        assert uno in J.ARRANQUES and dos in J.DESENLACES, ev
        vistos |= {uno, dos}
    vistos |= {'desborde', 'pase'}                                       # estos dos solo salen antes de un gol
    assert vistos == set(J.ARRANQUES) | set(J.DESENLACES), (set(J.ARRANQUES) | set(J.DESENLACES)) - vistos
    de = lambda tipo, frase, **k: J.partes({'tipo': tipo, 'detalle': frase, **k})
    assert len({J._busca(J._DICE_ARRANQUE, a.lower(), '?') for a in EN._ATAQUE} - {'?'}) == len(EN._ATAQUE), "cada arranque del relato, su animación"
    assert de('tiro', "Pérez tira una pared con Díaz en la frontal y encara... Pérez se enreda con el balon") == ('pared', 'enreda')
    assert de('ocasion', "Córner de Ruiz... El travesaño salva al rival", jugada='corner') == ('corner', 'travesano')
    assert de('penal_fallado', "Penal atajado! El portero adivina el remate de Pérez!") == ('penal', 'vuela')
    assert de('tiro', "Pérez corre solo tras un pase filtrado de Díaz...", pasador=object())[0] == 'pase'
    for lista in (EN._GOL_CON_PASE, EN._GOL_SOLO):
        assert all(g[0] == 'filtrado' or g[0] in J.ARRANQUES for g in lista)
        assert all((g[0] in ('filtrado', *J.CON_PASE)) == (lista is EN._GOL_CON_PASE) for g in lista)
    for t in F.TRUCOS:
        assert t['arranque'] in J.ARRANQUES and (t['arranque'] in J.CON_PASE) == t['pase'], t['clave']
        assert set(t["clases"]) <= set(G.DESDE) | set(G.ARCO) | set(G.ENTRA), (t["clave"], t["clases"])
    nuevas = [J._busca(J._DICE_ARRANQUE, a.lower(), '?') for a in EN._ATAQUE[EN._N_ATAQUE:]]
    assert nuevas == ['cambio', 'taco', 'raso', 'lateral', 'saque_largo', 'dos_uno', 'cano', 'sombrero', 'bicicleta', 'ruleta'], nuevas
    f = lambda t: t.format(j='Pérez', d='Gómez')
    for tipo, frases, esperadas in (
            ('tiro', EN._FALLO[EN._N_FALLO:], ['red_lateral', 'al_aire', 'companero', 'se_cae', 'techo']), ('ocasion', EN._PALO[EN._N_PALO:], ['doble_palo']),
            ('atajada', EN._ATAJADA[EN._N_ATAJADA:], ['punos', 'pie', 'unas', 'doble_atajada', 'escorpion_po', 'con_la_cara', 'una_mano']), ('defensa', EN._DEFENSA_POR[4:], ['punos', 'pie', 'unas', 'doble_atajada']),
            ('defensa', EN._DEFENSA[5:], ['bloqueo', 'chilena_defensa', 'barrida']), ('defensa', EN._DEFENSA_MED[3:], ['bloqueo', 'barrida'])):
        assert [de(tipo, f(t))[1] for t in frases] == esperadas, (tipo, [de(tipo, f(t)) for t in frases])
    assert de('gol', "GOOOL") == () and de('cambio', "Sale uno") == ()


def test_ninguna_combinacion_falla_ni_traba():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    ctx = e['sim_ctx']
    a, b = e['liga'].equipos[:2]
    p = PV._partido(e, a, b)
    ms, hechas = [], set()
    for ev in _todas():
        dos = (*J.partes(ev), ev['tipo'] in J.PARTIDAS)
        if dos in hechas:
            continue
        hechas.add(dos)
        for quien in (ctx.en_cancha[lado][8], None):                     # puede faltar el protagonista
            v = PV.vineta_de({**ev, 'minuto': 9, 'lado': lado, 'jugador': quien}, ctx)
            gente = PV._personas(p, v)
            if quien is not None:
                VV.preparar(v, gente)
            for t in (0, 700, 1300, 1420, 1700, 2600, 5200):
                t0 = time.perf_counter()
                assert VV.dibujar(screen, v, gente, PV.R_ESCENA, t) and not v.get('guion_roto'), (dos, t)
                ms.append((time.perf_counter() - t0) * 1000)
    print(f"  {len(hechas)} jugadas distintas; la mayoría por debajo de {sorted(ms)[int(len(ms) * .95)]:.1f} ms")
    assert sorted(ms)[int(len(ms) * .95)] < 16


def test_sin_jugadas_tambien_hay_variedad():
    e = T.estado_carrera()
    T._vivo(e)
    vistos = {VV.guion(PV.vineta_libre(e['sim_ctx'], m)) for m in range(1, 91)}
    assert vistos >= {'ataque', *J.LIBRES}, vistos
    sin_nadie = PV.vineta_libre(None, 33)
    assert VV.guion(sin_nadie) and sin_nadie['a'] is None


def test_la_parada_del_golpe():
    pega = PE.PEGA
    for define, dura in ((False, PM.MS_CONGELA), (True, PM.MS_CONGELA_DEFINE)):
        assert PM.congela(pega - 1, pega, define) == pega - 1
        assert PM.congela(pega + dura - 1, pega, define) == pega
        ts = [PM.congela(t, pega, define) for t in range(0, 4000, 10)]
        assert ts == sorted(ts) and ts[-1] == 3990 - dura


def _goles():
    for lista, pase in ((EN._GOL_CON_PASE, True), (EN._GOL_SOLO, False)):
        for como, clase, _f in lista:
            yield como, clase, pase
    yield from ((None, 'corner', True), (None, 'libre', False), (None, 'penal', False))


def test_cada_gol_se_arma_y_se_mete_como_se_cuenta():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    ctx, otro = e['sim_ctx'], 'v' if lado == 'l' else 'l'
    p = PV._partido(e, *e['liga'].equipos[:2])
    j, a = ctx.en_cancha[lado][9], ctx.en_cancha[lado][7]
    clases = {*G._PEGA}
    for como, clase, pase in _goles():
        ev = {'tipo': 'gol', 'minuto': 30, 'lado': lado, 'jugador': j, 'asistente': a if pase else None, 'cobrador': a if clase == 'corner' else None, 'detalle': 'GOL',
              'jugada': clase if clase in ('corner', 'libre') else '', 'penal': clase == 'penal'}
        if como:
            ev.update(como=como, clase=clase)
            assert G.clase_de(ev, 3) == clase and clase in clases, (como, clase)
        v = PV.vineta_previa(ev, ctx)
        assert v and v['partes'][1] is None and '¡GO' not in v['titulo'], (como, clase)
        if pase and como:
            clave = J.CON_PASE[v['partes'][0]]
            assert v['mas'][clave][0] is a and v['mas']['at'][0] is j, "el pase es del que asistió y el gol del que lo metió"
        gente = PV._personas(p, v)
        VV.preparar(v, gente)
        for t in range(0, J.ARRANQUES[v['partes'][0]][0] + 600, 150):
            assert VV.dibujar(screen, v, gente, PV.R_ESCENA, t), (como, t)
    assert PV.vineta_previa({'tipo': 'gol', 'minuto': 3, 'en_contra': True, 'jugador': j, 'lado': lado, 'como': 'pared'}, ctx) is None
    assert PV.vineta_previa({'tipo': 'gol', 'minuto': 3, 'jugador': j, 'lado': lado, 'detalle': 'x'}, ctx) is None


def test_el_motor_cuenta_la_jugada_del_gol():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    a, b = e['liga'].equipos[:2]
    ja, vistos = e['sim_ctx'].en_cancha[lado], 0
    for _ in range(60):
        for ev in [EN._evento_jugada(20, 'gol', a, b, ja[9], b.jugadores[3], b.jugadores[0], ja, lado)]:
            if ev['penal']:
                continue
            vistos += 1
            assert ev['previa'] in ev['detalle'] and ev['jugador'].nombre_completo in ev['previa'] + ev['detalle']
            con_pase = ev.get('asistente') is not None
            assert (ev['como'], ev['clase']) in {x[:2] for x in (EN._GOL_CON_PASE if con_pase else EN._GOL_SOLO)}
            if con_pase:
                assert ev['asistente'].nombre_completo in ev['previa']
    assert vistos > 3, vistos


def test_el_pase_cuenta():
    import random
    e = T.estado_carrera()
    T._vivo(e)
    a, b = e['liga'].equipos[:2]
    ctx = e['sim_ctx']
    ja = list(ctx.en_cancha['l'])
    goles = pases = 0
    for partido in range(200):
        random.seed(partido)
        atacante = random.choice([j for j in ja if j.posicion != 'POR'])
        for resultado in ('gol', 'tiro', 'atajada', 'defensa'):
            antes = dict(ctx.asist)
            ev = EN._evento_jugada(1 + partido % 89, resultado, a, b, atacante, b.jugadores[3], b.jugadores[0], ja, 'l', ctx)
            sumadas = {k: n - antes.get(k, 0) for k, n in ctx.asist.items() if n != antes.get(k, 0)}
            if ev['tipo'] == 'gol':
                goles += 1
                assert 'pasador' not in ev
                como, asis = ev.get('como'), ev['asistente']
                assert sumadas == ({id(asis): 1} if asis is not None else {}), "la asistencia es del que dio el pase"
                if not como:
                    continue
                assert (asis is not None) == (como == 'filtrado' or como in J.CON_PASE), ev['detalle']
                v = PV.vineta_previa(ev, ctx)
                if asis is None:
                    assert v['partes'][0] not in J.CON_PASE
                    continue
                pases += 1
                assert any(x is asis for x in ja) and asis is not atacante and asis.nombre_completo in ev['previa']
                assert ev['asistente_id'] == asis.id and v['mas'][J.CON_PASE[v['partes'][0]]][0] is asis, (como, ev['detalle'])
            else:
                assert not sumadas
                v = PV.vineta_de(ev, ctx)
                uno, p = v['partes'][0], ev.get('pasador')
                if p is None:
                    assert uno not in J.CON_PASE, (uno, ev['detalle'])
                else:
                    assert any(x is p for x in ja) and p is not atacante and p.nombre_completo in ev['detalle']
                    assert uno in J.CON_PASE and v['mas'][J.CON_PASE[uno]][0] is p, (uno, ev['detalle'])
    assert goles >= 180 and pases > 80, (goles, pases)


def test_ni_el_marcador_ni_el_relato_adelantan_el_gol():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    ctx = e['sim_ctx']
    ev = {'tipo': 'gol', 'minuto': 30, 'lado': lado, 'jugador': ctx.en_cancha[lado][9], 'asistente': ctx.en_cancha[lado][7], 'como': 'desborde', 'clase': 'cabezazo',
          'previa': "Uno corre y centra...", 'detalle': "Uno corre y centra... GOOOL!", 'equipo_id': 1, '_aplicado': True}
    e.update(sim_eventos=[ev], sim_minuto=29, sim_estado='jugando', sim_speed=1, sim_pausa_hasta=0, sim_last_tick=0)
    vio, relatos, marca, cuenta = [], [], PV.marcador, PV.relato
    PV.marcador = lambda s, l, v, gl, gv, *k, **q: (vio.append((gl + gv, bool(e.get('sim_gol_espera')))), marca(s, l, v, gl, gv, *k, **q))[1]
    PV.relato = lambda s, c, *k: (relatos.append((c[-1] if c else '', bool(e.get('sim_gol_espera')))), cuenta(s, c, *k))[1]
    try:
        pygame.event.clear()
        fin = time.monotonic() + 12
        while time.monotonic() < fin and not (e.get('sim_flash_goles') and not e.get('sim_gol_espera')):
            MS.render(screen, e)
            pygame.time.wait(12)
    finally:
        PV.marcador, PV.relato = marca, cuenta
    antes = [n for n, espera in vio if espera]
    assert len(antes) > 30 and set(antes) == {0}, ("mientras se arma la jugada el marcador no cambia", len(antes), set(antes), bool(e.get('sim_gol_previa')))
    assert all('GOOOL' not in t for t, espera in relatos if espera) and any(t.endswith("centra...") for t, _ in relatos)
    assert e['sim_flash_goles'] and not e['sim_gol_espera'], "después se abre la página"
    assert e['sim_goles_l'] + e['sim_goles_v'] == 1


if __name__ == '__main__':
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for f in pruebas:
        f()
        print("OK", f.__name__)
    print(f"{len(pruebas)}/{len(pruebas)} tests pasaron")
