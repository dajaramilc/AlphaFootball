"""La posesión: sale de la técnica y de las tácticas, se ve en pantalla y pesa en el resultado."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_energia_0426 import _dos_clubes   # noqa: E402 (arma pygame)
from alpha_football import engine as EN, ordenes as O, partido_ctx as PC, posesion as PO, prensa_efectos as PE


def _gemelos():
    """Dos clubes de la misma media en todo."""
    a, b = _dos_clubes()
    for eq in (a, b):
        for j in eq.jugadores:
            for k in ('ataque', 'defensa', 'tecnica', 'mental', 'fisico'):
                setattr(j, k, 75)
        eq.estilo_dt, eq.ordenes = 'anchelottismo', {}
    return a, b


def _sube(eq, n):
    for j in eq.jugadores:
        for k in ('ataque', 'defensa', 'tecnica', 'mental', 'fisico'):
            setattr(j, k, getattr(j, k) + n)


def _jugar(a, b, n=1, semilla=4):
    """[(goles de a, goles de b, posesión de a)] alternando la localía."""
    random.seed(semilla)
    out = []
    for i in range(n):
        for j in a.jugadores + b.jugadores:
            j.energia, j.lesion_dias = 100.0, 0
        r = EN.simular_partido(*((a, b) if i % 2 else (b, a)), aplicar_fisico=False)
        g, p = (r.goles_local, r.goles_visitante), PO.hasta(r.ctx)
        out.append((*(g if i % 2 else g[::-1]), p[0 if i % 2 else 1]))
    return out


def _media(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def test_las_tacticas_mueven_la_pelota():
    a, b = _gemelos()
    normal = _media(p for *_g, p in _jugar(a, b, 60))
    assert 46 <= normal <= 54, normal
    a.ordenes = {'ritmo': -1, 'contra': -1, 'presion': 1}
    cuidarla = _media(p for *_g, p in _jugar(a, b, 60))
    a.ordenes = {'ritmo': 1, 'contra': 1, 'presion': -1}
    regalarla = _media(p for *_g, p in _jugar(a, b, 60))
    assert regalarla < normal - 6 and cuidarla > normal + 6, (regalarla, normal, cuidarla)
    assert PO.tendencia(O.PLAN_ESTILO['cruyffismo']) > 5 and PO.tendencia(O.PLAN_ESTILO['haramball']) < -5


def test_mentalidad_marcador_y_expulsados():
    assert PO.en_minuto(50, 'autobus', 'normal', 0, 10) < PO.en_minuto(50, 'normal', 'normal', 0, 10)
    assert PO.en_minuto(50, 'normal', 'normal', -1, 10) > PO.en_minuto(50, 'normal', 'normal', 1, 10), "el que pierde la busca"
    plan = O.PLAN_ESTILO['anchelottismo']
    assert PO.base(.5, plan, plan, 10, 11) < 50
    assert PO.MINIMO <= PO.en_minuto(0, 'autobus', 'normal', 2, 1) and PO.en_minuto(200, 'normal', 'normal', 0, 1) <= PO.MAXIMO


def test_dominar_ayuda_y_la_contra_es_la_excepcion():
    assert PO.efecto(54, True, True) == (1, 1, 1.0, 1), "parejo no cambia nada"
    mas, menos, _p, filo = PO.efecto(80, False, True)
    assert mas > 1.2 and menos < .8 and filo > PO.efecto(80, False, False)[3] > 1
    a, b = _gemelos()
    a.estilo_dt, b.estilo_dt = 'cruyffismo', 'haramball'
    _sube(a, 8)
    rs = _jugar(a, b, 900)
    pct = _media(p for *_g, p in rs)
    gana, pierde = _media(x > y for x, y, _p in rs), _media(x < y for x, y, _p in rs)
    print(f"   con {pct:.0f} % de posesión gana {gana:.2f} y pierde {pierde:.2f}")
    assert pct > 70 and gana > .55 and .05 < pierde < .30


def test_se_ve_solo_lo_jugado_y_suma_cien():
    a, b = _gemelos()
    ctx = PC.nuevo_estado(a, b, EN._once_titular(a), EN._once_titular(b), False, False)
    assert PO.hasta(ctx) is None
    EN.simular_rango(a, b, 1, 45, ctx=ctx)
    assert set(ctx.posesion) == set(range(1, 46)) and sum(PO.hasta(ctx)) == 100
    ctx.posesion.update({m: 80 for m in range(46, 91)})
    assert PO.hasta(ctx, 45) != PO.hasta(ctx, 90)
    otro = ctx.copia()
    otro.posesion[1] = 0
    assert ctx.posesion[1] != 0, "la copia no toca el original"
    from alpha_football.ui import partido_visual as PV
    filas = PV.estadisticas([], ctx, 45)
    assert filas[0] == ("Posesión", *PO.hasta(ctx, 45))


def test_la_prensa_pregunta_por_la_pelota():
    a, b = _gemelos()
    e = {'mi_equipo': b, 'postpartido': {'posesion': (70, 30), 'equipos': (a, b)}}
    assert PE._de_la_pelota(e, 'gana') == ('gana_sin_pelota', 30)
    assert PE._de_la_pelota(e, 'pierde') == (None, 0)
    e['mi_equipo'] = a
    assert PE._de_la_pelota(e, 'pierde') == ('pierde_con_pelota', 70)
    assert PE._de_la_pelota({'mi_equipo': a}, 'gana') == (None, 0)


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
