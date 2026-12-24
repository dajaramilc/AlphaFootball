"""Incidentes del partido conectados al motor: efectos reales, visto = simulado, topes y equilibrio."""
import sys, os, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI)); sys.path.insert(0, AQUI)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

from alpha_football import engine as E, partido_ctx as PC, incidentes_partido as I, energia as EN
from test_posiciones import _plantel, _equipo


def _par(k=0):
    return (_equipo(f"l{k}", _plantel(k * 100, azar=True)), _equipo(f"v{k}", _plantel(k * 100 + 50, azar=True)))


def _ctx(a, b):
    return PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b))


def _forzar(ident, a, b, ctx, m=30, casa_l=True):
    """Lanza ese incidente en el minuto m (propio = local si casa_l)."""
    inc = next(i for i in I.INCIDENTES if i['id'] == ident)
    real, azar = I.sortear, random.random
    I.sortear = lambda *_: {**inc, 'casa': casa_l, 'texto': inc['textos'][0]}
    evs: list = []
    try:
        E._incidente_minuto(m, a, b, ctx, evs)
    finally:
        I.sortear = real
    return evs


def test_cada_efecto_cambia_algo():
    vistos = set()
    for inc in I.INCIDENTES:
        a, b = _par()
        ctx = _ctx(a, b)
        antes = ctx.copia()
        evs = _forzar(inc['id'], a, b, ctx)
        assert evs and evs[0]['tipo'] == 'incidente' and evs[0]['detalle'] and evs[0]['consecuencia'], inc['id']
        assert '{' not in evs[0]['detalle'] and inc['id'] in ctx.incidentes_usados
        for ef in inc['efectos']:
            t = ef['tipo']
            vistos.add(t)
            if t in ('ataque', 'defensa'):
                assert any(x[1] == t and x[3] == 30 + ef['duracion'] for x in ctx.efectos), inc['id']
            elif t in ('energia', 'moral'):
                assert getattr(ctx, t), inc['id']
            elif t == 'descuento':
                assert ctx.fin > antes.fin, inc['id']
            else:
                assert any(e['tipo'] == t for e in evs), (inc['id'], t)
        for j in ctx.jugadores.values():
            j.energia_vivo = None
    assert vistos == {'ataque', 'defensa', 'energia', 'moral', 'descuento', 'amarilla', 'roja', 'lesion'}


def test_factor_dura_lo_que_dice():
    a, b = _par()
    ctx = _ctx(a, b)
    ctx.efectos.append(('l', 'ataque', 0.0, 40))
    ctx.efectos.append(('v', 'defensa', 1.0, 40))
    vistos, real = [], E.resolver_choque
    E.resolver_choque = lambda atk, *x: (vistos.append(atk), 'defensa')[1]
    try:
        for minuto, anulado in ((40, True), (41, False)):
            del vistos[:]
            for k in range(40):                     # hay ataques que acaban en balón parado, sin choque
                random.seed(k)
                E.procesar_minuto(minuto, a, b, [], [], 0, 0, False, eventos_acumulados=[], probs=(2.0, 0.0),
                                  ctx=ctx.copia())
                if vistos:
                    break
            assert vistos and (vistos[0] <= 1.0) == anulado, (minuto, vistos)
    finally:
        E.resolver_choque = real


def test_energia_y_moral_al_cierre():
    a, b = _par()
    ctx = _ctx(a, b)
    ev = _forzar('empanada', a, b, ctx)[0]
    j = ev['jugador']
    assert ctx.energia[PC.clave(j)] == 6 and ctx.moral[PC.clave(j)] == 2
    j.energia_vivo = None
    moral, mins = j.moral, {j.id: 90}
    j.energia = 100.0
    base = EN.energia_en_minuto(j, 90, 1.0)
    assert j.moral == moral                       # nada antes del cierre
    EN.cerrar_partido(a, mins, incidencias=PC.incidencias_de(ctx, 'l'))
    assert j.moral == min(100, moral + 2) and j.energia > base and j.partidos_sancion == 0
    ctx.moral[PC.clave(j)], j.moral = 50, 90
    EN.aplicar_incidencias(PC.incidencias_de(ctx, 'l'))
    assert j.moral == 100


def test_amistoso_no_toca_nada():
    random.seed(3)
    for k in range(60):
        a, b = _par()
        antes = [(j.moral, j.energia, j.lesion_dias, j.partidos_sancion) for j in a.jugadores + b.jugadores]
        E.simular_partido(a, b, aplicar_fisico=False)
        assert antes == [(j.moral, j.energia, j.lesion_dias, j.partidos_sancion) for j in a.jugadores + b.jugadores]


def _foto(ctx):
    por = lambda d: sorted((ctx.jugadores[k].id, ctx.lado_jugador[k], v) for k, v in d.items())   # noqa: E731
    return (por(ctx.moral), por(ctx.energia), por(ctx.amarillas), por(ctx.goles), ctx.fin, ctx.efectos,
            ctx.incidentes_usados, ctx.expulsados, ctx.cambios,
            [[j.id for j in ctx.en_cancha[s]] for s in 'lv'])


def test_visto_igual_que_simulado():
    real = I.P_MINUTO
    I.P_MINUTO = 0.15
    try:
        for k in range(40):
            random.seed(k)
            a, b = _par(k % 5)
            visto = _ctx(a, b)
            visto.fin = 94
            sim = visto.copia()
            _, _, evs = E.simular_rango(a, b, 1, 45, ctx=sim)
            _, _, evs = E.simular_rango(a, b, 46, sim.fin, eventos=evs, ctx=sim)
            for ev in evs:
                PC.aplicar_evento(visto, ev)
            assert _foto(visto) == _foto(sim), k
            assert sim.fin <= 105 and max(e['minuto'] for e in evs) <= sim.fin
            assert all(len(sim.en_cancha[s]) >= 8 for s in 'lv') or sum(sim.expulsados.values()) > 3
    finally:
        I.P_MINUTO = real


def test_tope_de_descuento_y_partido_alargado():
    a, b = _par()
    ctx = _ctx(a, b)
    ctx.fin = 100
    for ident in ('abejas', 'apagon', 'humo'):
        _forzar(ident, a, b, ctx)
    assert ctx.fin == 105
    real = I.P_MINUTO
    I.P_MINUTO = 0.5
    try:
        random.seed(1)
        res = E.simular_partido(a, b, aplicar_fisico=False)
    finally:
        I.P_MINUTO = real
    ds = sum(ef['minutos'] for e in res.eventos if e['tipo'] == 'incidente' for ef in e['efectos']
             if ef['tipo'] == 'descuento')
    assert ds > 0 and 93 + ds <= res.ctx.fin <= 105
    assert any(e['minuto'] > res.ctx.fin - ds for e in res.eventos)


def test_minimo_de_ocho():
    a, b = _par()
    ctx = _ctx(a, b)
    ctx.en_cancha['l'] = ctx.en_cancha['l'][:8]
    ctx.auto_cambios = {'l': False, 'v': False}
    for ident in ('mordisco', 'golpe_palo', 'choque_companeros'):
        evs = _forzar(ident, a, b, ctx)
        assert not any(e['tipo'] in ('roja', 'lesion') for e in evs)
        assert 'roja' not in evs[0]['consecuencia'] and 'lesionado' not in evs[0]['consecuencia']
    assert len(ctx.en_cancha['l']) == 8


def _medir(n=12000):
    a, b = _equipo("a", _plantel(0)), _equipo("b", _plantel(0))     # idénticos
    random.seed(11)
    gl = gv = goles = 0
    for _ in range(n):
        r = E.simular_partido(a, b, aplicar_fisico=False)
        gl += r.goles_local > r.goles_visitante
        gv += r.goles_visitante > r.goles_local
        goles += r.goles_local + r.goles_visitante
    return (gl - gv) * 100 / n, goles / n


def test_equilibrio_y_goles():
    con = _medir()
    real = I.P_MINUTO
    I.P_MINUTO = 0.0
    try:
        sin = _medir()
    finally:
        I.P_MINUTO = real
    print(f"    ventaja local (pp) con {con[0]:.2f} / sin {sin[0]:.2f}; goles con {con[1]:.3f} / sin {sin[1]:.3f}")
    assert abs(con[0] - sin[0]) <= 2.0
    assert abs(con[1] - sin[1]) <= 0.05 * sin[1]


if __name__ == "__main__":
    fallos = 0
    for nombre, fn in list(globals().items()):
        if nombre.startswith("test_"):
            try:
                fn(); print(f"OK  {nombre}")
            except Exception as e:
                import traceback; traceback.print_exc()
                fallos += 1; print(f"FALLO {nombre}: {type(e).__name__}: {e}")
    sys.exit(1 if fallos else 0)
