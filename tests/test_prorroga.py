"""La prórroga: el reloj, el motor, las copas, los retos y el partido en vivo de punta a punta."""
import os, random, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import test_control_pantallas as T   # noqa: E402 (arma pygame)
import pygame
from alpha_football import competiciones as CP, copas_nacionales as NAC, engine, reloj_partido as RJ
from alpha_football.partido_ctx import minutos_jugados
from alpha_football.ui import match_screen as MS, partido_visual as PV, postpartido as PP


def _equipos():
    e = T.con_partido()
    a, b = [x for x in e['liga'].equipos][:2]
    return e, a, b


def test_reloj():
    assert [RJ.texto(m) for m in (7, 90, 93, 290, 291, 305, 320, 322)] == ['7', '90', '90+3', '90', '91', '105', '120', '120+2']
    assert RJ.real(100) == 100 and RJ.real(291) == 91 and not RJ.en_prorroga(105)
    assert PP.fmt_minuto(322) == "120+2'" and PV.reloj(293, 322) == "93'" and PV.partir("Min 321: Gol")[0] == "120+1'"


def test_motor():
    _e, a, b = _equipos()
    random.seed(5)
    con = goles = 0
    for _ in range(40):
        pedidos = []
        r = engine.simular_partido(a, b, aplicar_fisico=False, si_empata=lambda x, y: pedidos.append((x, y)) or x == y)
        assert len(pedidos) == 1
        x, y = pedidos[0]
        assert r.ctx.prorroga == (x == y)
        mins = minutos_jugados(r.ctx)
        extra = [ev for ev in r.eventos if RJ.en_prorroga(ev['minuto'])]
        orden = [ev['minuto'] for ev in r.eventos]
        assert orden == sorted(orden)
        if x == y:
            con += 1
            goles += r.goles_local + r.goles_visitante - x - y
            assert 121 <= RJ.real(r.ctx.fin) <= 135 and max(mins.values()) == r.ctx.fin_90 + r.ctx.fin - RJ.INICIO
            assert all(n <= r.ctx.tope(l) for l, n in r.ctx.cambios.items())
        else:
            assert not extra and max(mins.values()) <= 105 and all(n <= r.ctx.tope(l) for l, n in r.ctx.cambios.items())
        assert sum(ev['tipo'] == 'gol' for ev in r.eventos) == r.goles_local + r.goles_visitante
    assert con >= 4 and goles / con < 3, (con, goles)
    assert not engine.simular_partido(a, b, aplicar_fisico=False).ctx.prorroga


def test_paso_a_la_prorroga():
    from alpha_football import partido_ctx as PCX
    _e, a, b = _equipos()
    once = engine._once_titular(a)
    ctx = PCX.nuevo_estado(a, b, once, engine._once_titular(b))
    ctx.fin = 98
    ctx.envion['l'], ctx.efectos = (1.1, 102), [('l', 'ataque', 1.2, 97), ('v', 'ataque', 1.2, 999)]
    herido, roja = once[5], once[6]
    ctx.cambios['l'] = 5
    PCX.aplicar_evento(ctx, {'tipo': 'roja', 'minuto': 60, 'lado': 'l', 'jugador': roja})
    assert ctx.lesionado_sin_relevo('l') is None                       # por un expulsado no entra nadie
    PCX.aplicar_evento(ctx, {'tipo': 'lesion', 'minuto': 80, 'lado': 'l', 'jugador': herido})
    ctx.a_la_prorroga()
    ctx.fin = 322
    assert ctx.envion['l'][1] == 294 and [x[3] for x in ctx.efectos] == [97, 999] and ctx.tope_cambios == 6
    assert ctx.copia().fin_90 == 98 and ctx.lesionado_sin_relevo('l') is herido
    mins = PCX.minutos_jugados(ctx)
    assert mins[id(once[0])] == 98 + 32 and mins[id(herido)] == 80
    _gl, _gv, evs = engine.simular_rango(a, b, 291, 322, goles_previos=(0, 0), ctx=ctx)
    relevo = next(x for x in evs if x['tipo'] == 'cambio' and x['lado'] == 'l')
    assert relevo['minuto'] == 291 and relevo['sale_obj'] is herido and ctx.cambios['l'] == 6
    assert ctx.lesionado_sin_relevo('l') is None or len(ctx.en_cancha['l']) < 10


def test_respaldo():
    """Si el motor falla, la llave empatada también juega media hora antes de los penales."""
    real, engine.simular_partido = engine.simular_partido, lambda *a, **k: 1 / 0
    try:
        e = T.carrera()
        a, b = [x.nombre for x in e['liga'].equipos[:2]]
        vistos = set()
        for i in range(60):
            p = {'id': 'f', 'fase': 'Final', 'local': a, 'visitante': b}
            CP._simular(e, {'partidos': [p], 'stats': {}}, p, random.Random(i))
            vistos.add((p['prorroga'], p['gl'] == p['gv']))
        assert {(True, False), (True, True), (False, False)} == vistos, vistos
    finally:
        engine.simular_partido = real


def test_llaves():
    ida = {'id': 'i', 'local': 'A', 'visitante': 'B', 'gl': 2, 'gv': 0, 'jugado': True}
    c = {'partidos': [ida]}
    vuelta = {'id': 'v', 'local': 'B', 'visitante': 'A', 'ida_de': 'i', 'fase': 'Semifinal'}
    assert CP.sin_ganador(c, vuelta, 2, 0) and not CP.sin_ganador(c, vuelta, 1, 0) and not CP.sin_ganador(c, vuelta, 3, 0)
    assert not CP.sin_ganador(c, {'id': 'g', 'local': 'A', 'visitante': 'B'}, 1, 1)          # grupos o ida
    assert CP.sin_ganador(None, {'fase': 'Final'}, 1, 1) and CP.sin_ganador(None, {'unico': True}, 0, 0)
    assert NAC.marcador({'local': 'A', 'gl': 2, 'gv': 1, 'visitante': 'B', 'prorroga': True}) == "A 2-1 B (en la prórroga)"


def test_en_vivo():
    from alpha_football.ui import copa_screen
    real, registrados = engine.simular_rango, []
    reg = copa_screen.registrar_resultado_copa
    copa_screen.registrar_resultado_copa = lambda e, gl, gv, pen=None, prorroga=False: registrados.append((gl, gv, pen, prorroga))

    for gana in (True, False):
        def rango(local, visitante, ini, fin, **k):
            if gana and ini <= RJ.PRORROGA + 110 <= fin:
                j = local.jugadores[9]
                return 1, 0, [{'minuto': RJ.PRORROGA + 110, 'tipo': 'gol', 'lado': 'l', 'equipo_id': local.id, 'jugador': j,
                               'jugador_id': j.id, 'detalle': "Gol"}]
            return 0, 0, []
        engine.simular_rango = rango
        try:
            e = T.con_partido()
            mia, rival = e['mi_equipo'], next(x for x in e['liga'].equipos if x is not e['mi_equipo'])
            e.update(match_mode='copa', partido_local_obj=mia, partido_visitante_obj=rival,
                     partido_copa_dict={'id': 'nac-x', 'unico': True, 'fase': 'Final', 'local': mia.nombre, 'visitante': rival.nombre})
            T.abrir('match_screen', e)
            s, vistos = pygame.display.get_surface(), []
            for _ in range(600):
                e['sim_last_tick'], e['sim_pausa_hasta'], e['sim_flash_goles'] = -10 ** 6, 0, 0
                e.pop('sim_entrada', None)
                fase = e.get('sim_estado')
                if fase == 'medio_tiempo':
                    assert MS._once_de(e['mi_equipo'])
                    vistos.append(RJ.texto(e['sim_minuto']) + ('p' if e['sim_ctx'].prorroga else ''))
                    if e['sim_ctx'].prorroga:
                        assert e['sim_ctx'].tope_cambios == 6
                        pygame.image.save(s, os.environ['FOTO']) if os.environ.get('FOTO') and len(vistos) > 3 else None
                    e['sim_charla'] = None
                    if len(vistos) % 3 == 0:
                        T.cuadro(e, [T.tecla(pygame.K_RETURN)])
                        continue
                T.cuadro(e)
                if e.get('sim_estado') == 'finalizado':
                    break
            assert e['sim_estado'] == 'finalizado' and RJ.real(e['sim_minuto']) >= 121, (e['sim_estado'], e['sim_minuto'])
            assert vistos[0] == '45' and vistos[-1] == '90p', vistos
            assert any('Se juega la prórroga' in c for c in e['sim_comentarios']) and any('Cambio de lado' in c for c in e['sim_comentarios'])
            T.cuadro(e)
            if gana:
                assert registrados[-1] == (1, 0, None, True), registrados
                assert '(prórroga)' in e['postpartido']['titulo']
            else:
                assert e.get('sim_penales_sel') is not None and len(registrados) == 1       # sigue igual: a los penales
        finally:
            engine.simular_rango = real
    copa_screen.registrar_resultado_copa = reg


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print(f"  {n}: OK")
    print("OK test_prorroga")
