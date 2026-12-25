"""El gol en vivo: la cara es la del que marcó, cada gol se cuenta según fue, se puede saltar y no traba. Y el rival en vivo.
Uso: python tests/test_gol_en_vivo.py"""
import os
import random
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import test_presentacion_v410 as T
from alpha_football import aspecto
from alpha_football.ui.menu import load_league_teams, _ligas_por_division
from alpha_football import engine
from alpha_football.engine import simular_partido
from alpha_football.partido_ctx import aplicar_evento, clave
from alpha_football.ui import gol_animado as G
from alpha_football.ui import marioneta
from alpha_football.ui import muneco as Y
from alpha_football.ui import match_screen as MS
from alpha_football.ui import partido_visual as PV
from alpha_football.ui import rival_visual as RV
from alpha_football.ui import vinetas as V
from alpha_football.ui.esqueleto import POSES

screen = T.screen


def _estado(r, a, b, extra=None):
    return {'sim_ctx': r.ctx, 'sim_eventos': r.eventos, 'sim_velocidad_factor': 1, 'datos_carrera': {}, **(extra or {})}


def _es_el(e, a, b, ev):
    """La página y la viñeta de `ev` dibujan al que marcó: cara, número, camiseta y club."""
    p = PV._partido(e, a, b)
    j = ev['jugador']
    plan, v = PV.plan_gol(e, ev), PV.vineta_de(ev, e['sim_ctx'])
    suyo = next(l for l, eq in (('l', a), ('v', b)) if any(x is j for x in eq.jugadores))
    for quien in (plan['a'], v['a']):
        assert quien[0] is j and quien[1] == suyo, (j.nombre_completo, quien[1])
    assert v['b'] is None, "en la viñeta del gol sale solo el que marcó"
    persona = G._personas(plan, p['reparto'])[0]
    assert dict(persona.rasgos) == {**dict(persona.rasgos), **aspecto.de(j, aspecto.salto_guardado(e, j))}, j.nombre_completo
    # lo que de verdad se pinta: la marioneta guardada es la de esa cara, ese número y esa camiseta
    m = marioneta.de(persona)
    assert m.p.rasgos == persona.rasgos and m.p.ropa == persona.ropa
    assert persona.clave[2] == str(j.dorsal or p['reparto'].dorsales[suyo].get(j.id)), j.nombre_completo
    return persona


def test_la_cara_es_la_del_que_marco():
    random.seed(11)
    goles = suplentes = 0
    for liga in ('premier', 'laliga', 'betplay'):
        eqs = load_league_teams(liga).equipos
        for _ in range(25):
            a, b = random.sample(eqs, 2)
            r = simular_partido(a, b, aplicar_fisico=False)
            e = _estado(r, a, b)
            vistas = {}
            for ev in r.eventos:
                if ev.get('tipo') != 'gol':
                    continue
                persona = _es_el(e, a, b, ev)
                assert vistas.setdefault(persona.clave, ev['jugador']) is ev['jugador'], "dos goleadores con el mismo dibujo guardado"
                goles += 1
                suplentes += r.ctx.entrada.get(clave(ev['jugador']), 0) > 0
    assert goles > 120 and suplentes > 5, (goles, suplentes)
    print(f"  {goles} goles, {suplentes} de suplentes")


def test_id_repetido_en_otro_club_no_presta_la_cara():
    """El peinado que se le cambió a una figura se guardaba solo por id: el goleador de otro club con ese id lo heredaba."""
    a, b = load_league_teams('premier').equipos[:2]
    j = next(x for x in a.jugadores if x.posicion == 'DEL')
    otro = next(x for x in b.jugadores if x.posicion == 'DEL')
    for x, nombre in ((j, 'Fulano'), (otro, 'Zutano')):
        x.nombre, x.apellido, x.cara = nombre, 'Sinficha', ''
    otro.id = j.id
    assert aspecto.ficha(j) is None
    e = {'datos_carrera': {'caras_salto': {aspecto.llave(otro): 3}}}
    assert aspecto.salto_guardado(e, otro) == 3 and aspecto.salto_guardado(e, j) == 0
    rep = V.Reparto(a, b, e)
    assert rep.de(j, 'l').rasgos['pelo'] == aspecto.de(j, 0)['pelo']
    assert rep.de(j, 'l').clave != rep.de(otro, 'v').clave


def test_en_contra_sale_el_que_la_metio():
    a, b = load_league_teams('premier').equipos[:2]
    r = simular_partido(a, b, aplicar_fisico=False)
    j = next(x for x in r.ctx.en_cancha['v'] if x.posicion == 'DEF')
    ev = {'tipo': 'gol', 'minuto': 30, 'lado': 'l', 'equipo_id': a.id, 'jugador': j, 'detalle': "La mete en su arco", 'en_contra': True}
    e = _estado(r, a, b, {'sim_eventos': [ev]})
    _es_el(e, a, b, ev)
    p = PV.plan_gol(e, ev)
    assert p['clase'] == 'contra' and p['a'] == (j, 'v') and p['despues'] == (1, 0)
    assert "(e. c.)" in PV.goleadores(r.ctx, [ev], 'l')


def test_cada_gol_a_su_manera():
    def plan(antes=(0, 0), lado='l', minuto=30, vel=1, mio='l', abajo=0, suyos=1, n=0, **ev):
        return G.plan({'minuto': minuto, 'detalle': '', **ev}, None, lado, antes, mio, vel, abajo, suyos, n)
    assert plan(penal=True)['clase'] == 'penal' and plan(jugada='libre')['clase'] == 'libre' and plan(jugada='corner')['clase'] == 'cabezazo'
    assert {plan(n=n)['clase'] for n in range(12)} == {'remate', 'volea', 'chilena', 'contragolpe'}
    assert {plan(n=n, asistente=None)['clase'] for n in range(12)} == {'remate', 'lejos', 'angulo', 'cruzado', 'chilena', 'rincon'}
    assert {plan(n=n, jugada='centro')['clase'] for n in range(12)} == {'cabezazo', 'palomita'}
    # el relato manda: cada frase del motor que dice cómo fue lleva a su animación, y el apellido del goleador no confunde
    def de(frase, **ev):
        return plan(detalle=frase.format(j='Freddy Rincón Palomino', eq='Palo FC'), **ev)['clase']
    dichas = [de(f) for f in engine._GOL]
    assert {'palo', 'regate', 'rincon', 'angulo', 'empujada', 'cruzado', 'lejos', 'vaselina'} <= set(dichas), dichas
    assert dichas.count('rincon') == dichas.count('palo') == 1, dichas
    assert {de(f, penal=True) for f in engine._PENAL_GOL} == {'penal', 'panenka'}
    for clase in set(dichas) | {'palomita', 'contragolpe', 'panenka'}:
        assert clase in G.ENTRA and clase in G.CORRE and clase in G._PEGA, clase
    normal, rival, epico, cuarto = plan(), plan(lado='v'), plan((1, 1), minuto=92), plan((3, 0))
    assert [p['tono'] for p in (normal, rival, epico, cuarto)] == ['normal', 'rival', 'epico', 'corto']
    assert 5500 <= normal['ms'] <= 6000 and 5500 <= epico['ms'] <= 6000
    assert cuarto['ms'] < rival['ms'] < normal['ms']
    assert plan(vel=5)['ms'] < plan(vel=2)['ms'] < normal['ms']
    assert plan(mio=None, lado='v')['tono'] == 'normal'                       # sin equipo propio nadie es «el rival»
    assert G.duracion(normal, False) < G.duracion(normal)
    assert plan((2, 2), abajo=2)['lema'] == "¡REMONTADA COMPLETA!" and plan((0, 1), minuto=93)['lema'] == "¡EMPATE AL 90+3'!"
    assert plan(suyos=3)['lema'] == "¡TRIPLETE!" and plan()['lema'] == ""


def _abre_gol(e, lado, cuantos=1):
    ctx = e['sim_ctx']
    e['sim_eventos'] = []
    js = [j for j in ctx.en_cancha[lado] if j.posicion != 'POR']
    evs = [{'minuto': 5, 'tipo': 'gol', 'lado': lado, 'equipo_id': ctx.ids_equipo[lado], 'jugador': js[-1 - i], 'jugador_id': js[-1 - i].id,
            'detalle': f"¡Gol {i}!", 'asistente': None, 'defensor': None, 'penal': False} for i in range(cuantos)]
    e['sim_eventos'] = evs
    e['sim_minuto'], e['sim_pausa_hasta'], e['sim_last_tick'] = 4, 0, -10 ** 9
    pygame.event.clear()
    MS.render(screen, e)
    e['sim_speed'] = 10 ** 9
    return evs


def _clic(e, pos=(640, 300)):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    MS.render(screen, e)


def test_clic_lo_salta_y_dos_seguidos_salen_los_dos():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    uno, dos = _abre_gol(e, lado, 2)
    assert e['sim_flash_goles'] and e['sim_gol_vineta']['a'][0] is uno['jugador']
    assert e['sim_pausa_hasta'] - e['sim_gol_desde'] >= e['sim_gol_vineta']['ms']      # el reloj espera a que termine
    velocidad = e['sim_velocidad_factor'] if 'sim_velocidad_factor' in e else 1
    _clic(e, PV.rects_velocidad()[2].center)
    assert e['sim_flash_goles'], "un clic que ya venía en camino no se lo salta"
    e['sim_gol_espera'], e['sim_gol_desde'] = 0, e['sim_gol_desde'] - 1000
    _clic(e, PV.rects_velocidad()[2].center)
    assert e['sim_flash_goles'] and e['sim_gol_vineta']['a'][0] is dos['jugador'], "falta el segundo gol del minuto"
    assert e['sim_gol_vineta']['antes'] != e['sim_gol_vineta']['despues'] and sum(e['sim_gol_vineta']['despues']) == 2
    assert e.get('sim_velocidad_factor', 1) == velocidad, "el clic que salta el gol no toca lo de abajo"
    e['sim_gol_espera'], e['sim_gol_desde'] = 0, e['sim_gol_desde'] - 1000
    _clic(e)
    assert not e['sim_flash_goles'] and e['sim_pausa_hasta'] == 0


def _tarda(hacer) -> float:
    t = time.perf_counter()
    hacer()
    return (time.perf_counter() - t) * 1000


def test_todas_las_versiones_se_dibujan_y_no_traban():
    a, b = load_league_teams('premier').equipos[:2]
    rep = V.Reparto(a, b, {})
    j, g = next(x for x in a.jugadores if x.posicion == 'DEL'), next(x for x in b.jugadores if x.posicion == 'POR')
    defensas = [x for x in b.jugadores if x.posicion == 'DEF']
    # con el PC ocupado todo tarda más: el límite se estira con lo que tarde ahora un muñeco entero (9 ms con el PC libre)
    quien = rep.de(j, 'l')
    medir = lambda quien=quien: min(_tarda(lambda: Y.dibujar(Y.Tinta((1280, 720), (1, 0, 0, 1, 0, 0)), quien, POSES['pose'])) for _ in range(5))
    ref = medir()
    limite = 16 * max(1, ref / 9)
    peores, vistas = [], set()
    for ev in ({}, {'penal': True}, {'jugada': 'libre'}, {'jugada': 'corner'}, {'detalle': 'chilena'}, {'en_contra': True},
               {'penal': True, 'detalle': 'panenka'}, {'detalle': 'picándola ante'}, {'detalle': 'palo... y entra'}, {'detalle': 'al portero — pura'},
               {'detalle': 'un defensor de encima'}, {'minuto': 41, 'n': 2}):
        quien = (defensas[0], 'v') if ev.get('en_contra') else (j, 'l')
        n = ev.pop('n', 0)
        p = G.plan({'minuto': 40, 'portero': g, 'detalle': '', 'defensor': defensas[1], **ev}, quien, 'l', (0, 0), 'l', barrera=defensas, n=n)
        vistas.add(p['clase'])
        G.preparar(p, rep)
        mejor = {}
        for _ in range(3):
            for ms in range(0, p['ms'], 60):
                mejor[ms] = min(mejor.get(ms, 99), _tarda(lambda: G.dibujar(screen, p, rep, (a, b), ms)))
        for ms in [m for m, v in mejor.items() if v >= limite]:      # otro proceso se metió en medio: se mide otra vez, con el mismo límite
            for _ in range(12):
                mejor[ms] = min(mejor[ms], _tarda(lambda: G.dibujar(screen, p, rep, (a, b), ms)))
        peores.append(max(mejor.values()))
        G.dibujar(screen, p, rep, (a, b), 500, False)
    limite = 16 * max(1, max(ref, medir()) / 9)
    print("  peor cuadro de cada uno (ms):", [round(x, 1) for x in peores], f"límite {limite:.1f}")
    assert len(vistas) == 12, vistas
    assert max(peores) < limite, peores


def test_rival_en_vivo_lee_el_partido():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    r, ctx = 'v' if lado == 'l' else 'l', e['sim_ctx']
    eq = next(x for x in e['liga'].equipos if x.id == ctx.ids_equipo[r])
    e['sim_minuto'], e['sim_eventos_procesados'] = 50, []
    d = RV.leer(e, eq, r)
    assert len([q for q in d['lugares'] if q[3]]) == 11 and not d['huecos'] and sum(d['parte']) in (99, 100, 101)
    lateral = next(j for j in ctx.en_cancha[r] if ctx.puestos[clave(j)] == 'LD')
    ariete = next(j for j in ctx.en_cancha[r] if j.posicion == 'DEL')
    base = {'minuto': 50, 'lado': r, 'equipo_id': eq.id}
    for ev in ({**base, 'tipo': 'roja', 'jugador': lateral}, {**base, 'tipo': 'gol', 'jugador': ariete}, {**base, 'tipo': 'gol', 'jugador': ariete}):
        aplicar_evento(ctx, ev)
        e['sim_eventos_procesados'].append(ev)
    d = RV.leer(e, eq, r)
    assert d['flojo'] == 2 and lateral.apellido in d['porque'], d['porque']
    assert [b['j'] for b in d['huecos'].values()] == [lateral]
    assert d['figura']['j'] is ariete and d['figura']['goles'] == 2
    e['sim_rival_abierto'] = True
    for _ in range(2):
        pygame.event.clear()
        MS.render(screen, e)
        V.esperar(9)
    assert e['sim_rival_abierto']


if __name__ == '__main__':
    mal = 0
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in pruebas:
        try:
            f()
            print("OK", n)
        except Exception as ex:
            mal += 1
            import traceback
            traceback.print_exc()
            print("FALLO", n, ex)
    print(f"{len(pruebas) - mal}/{len(pruebas)} tests pasaron")
    sys.exit(1 if mal else 0)
