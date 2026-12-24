"""Pendientes de Inicio: qué se lista, en qué orden y a dónde lleva cada línea."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_hub_v240 import estado_carrera, league_screen, screen, click   # noqa: E402  (arranca pygame)

from alpha_football import pendientes   # noqa: E402


def test_vacio_y_orden():
    e = estado_carrera()
    mi = e['mi_equipo']
    for j in mi.jugadores:
        j.contrato_anios, j.lesion_dias = 3, 0
    assert pendientes.listar(e) == []
    t = mi.jugadores[e['alineacion_activa'].titulares[0]]
    t.lesion_dias = 3
    e['ofertas_recibidas'] = [{}]
    e['aviso_finanzas'] = "La caja está en rojo"
    e['liga'].jornada_actual = e['liga'].num_jornadas
    mi.jugadores[-1].contrato_anios = 1
    destinos = [p['destino'] for p in pendientes.listar(e)]
    assert destinos == ['team_screen', 'ofertas_screen', 'finanzas_screen', 'contratos'], destinos


def test_cada_linea_lleva_a_su_pantalla():
    e = estado_carrera()
    e['mi_equipo'].jugadores[e['alineacion_activa'].titulares[0]].lesion_dias = 3
    league_screen.render(screen, e)
    click(league_screen.rects_pendientes()[0].center)
    assert league_screen.render(screen, e) == 'team_screen'


if __name__ == '__main__':
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_'):
            f()
            print(f"  {nombre}: OK")
