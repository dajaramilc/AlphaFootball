"""El portero no remata ni cobra. Solo cabecea en el descuento, con pelota parada y perdiendo por uno."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_energia_0426 import _dos_clubes   # noqa: E402 (arma pygame)
from alpha_football import duelos as D, engine as EN, partido_ctx as PC, reloj_partido as RJ


def _portero_ataca(ev):
    quien = ev.get('atacante') if ev['tipo'] in ('atajada', 'defensa') else ev.get('jugador')
    return ev['tipo'] in ('gol', 'tiro', 'ocasion', 'atajada', 'defensa', 'penal_fallado', 'falta') and getattr(quien, 'posicion', '') == 'POR'


def test_solo_en_el_descuento():
    a, b = _dos_clubes()
    for eq in (a, b):
        eq.cobra_libres = eq.cobra_corners = next(j for j in eq.jugadores if j.posicion == 'POR').id     # ni aunque lo pongan a cobrar
    random.seed(11)
    subidas = 0
    for _ in range(700):
        for j in a.jugadores + b.jugadores:
            j.energia, j.lesion_dias = 100.0, 0
        gl = gv = 0
        for ev in EN.simular_partido(a, b, aplicar_fisico=False).eventos:
            if _portero_ataca(ev):
                suyo = ev['lado'] if ev['tipo'] not in ('atajada', 'defensa') else 'v' if ev['lado'] == 'l' else 'l'
                dif = (gl - gv) * (1 if suyo == 'l' else -1)
                assert RJ.real(ev['minuto']) > 90 and ev['jugada'] in ('corner', 'centro') and dif == -1, ev
                assert 'portero' in ev['detalle'], ev['detalle']
                subidas += 1
            if ev['tipo'] == 'gol':
                gl, gv = gl + (ev['lado'] == 'l'), gv + (ev['lado'] == 'v')
    print(f"   el portero subió {subidas} veces en 700 partidos")
    assert 3 <= subidas <= 120


def test_puede_empatar_de_cabeza():
    a, b = _dos_clubes()
    por = next(j for j in EN._once_titular(a) if j.posicion == 'POR')
    antes, D.PROB_SUBE_PORTERO, D.PROB_CORNER, D.PROB_LIBRE = (D.PROB_SUBE_PORTERO, D.PROB_CORNER, D.PROB_LIBRE), 1.0, 1.0, 0.0
    try:
        random.seed(2)
        goles = tiros = 0
        for _ in range(500):
            ctx = PC.nuevo_estado(a, b, EN._once_titular(a), EN._once_titular(b), False, False)
            ctx.fin = 96
            _gl, _gv, evs = EN.simular_rango(a, b, 91, 96, goles_previos=(0, 1), ctx=ctx)
            tiros += sum(_portero_ataca(x) for x in evs)
            goles += sum(x['tipo'] == 'gol' and x['jugador'] is por for x in evs)
        print(f"   {goles} goles en {tiros} subidas")
        assert .01 < goles / tiros < .35
    finally:
        D.PROB_SUBE_PORTERO, D.PROB_CORNER, D.PROB_LIBRE = antes


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
