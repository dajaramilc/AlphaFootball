"""Resumen al cargar («Dónde ibas») y tras pasar varios días («Mientras no mirabas»)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_hub_v240 import estado_carrera, league_screen, screen, key   # noqa: E402  (arranca pygame)

import pygame   # noqa: E402
from alpha_football import dias, resumen_vuelta as RV   # noqa: E402


def test_que_paso_en_seis_lineas():
    e = estado_carrera()
    league_screen.inicializar_calendario_liga(e['liga'])
    mi = e['mi_equipo']
    antes = RV.foto(e)
    assert RV.que_paso(e, antes) == []
    for p in e['liga'].calendario:
        if p.jornada <= 3 and mi.id in (p.local_id, p.visitante_id):
            p.jugado, p.goles_local, p.goles_visitante = True, 1, 1
    mi.jugadores[0].lesion_dias = 20
    e['ofertas_recibidas'] = [{'jugador': mi.jugadores[1], 'comprador': None}]
    mi.jugadores.pop()
    lineas = RV.que_paso(e, antes)
    assert [r for r, _t in lineas] == ['Partidos', 'El último', 'Enfermería', 'Ofertas', 'Se van'], lineas
    assert len(lineas) <= RV.MAX_LINEAS


def test_al_cargar_se_abre_y_cierra_con_cualquier_tecla():
    e = estado_carrera()
    e['resumen_al_cargar'] = True
    pygame.event.clear()
    league_screen.render(screen, e)
    assert e['resumen_ventana']['titulo'] == "Dónde ibas"
    assert any(r == 'Próximo' for r, _t in e['resumen_ventana']['lineas'])
    key(pygame.K_j)                                   # la tecla solo cierra: no juega
    assert league_screen.render(screen, e) is None and 'resumen_ventana' not in e


def test_varios_dias_de_golpe():
    e = estado_carrera()
    pygame.event.clear()
    league_screen.render(screen, e)
    e['mi_equipo'].jugadores[0].lesion_dias = 30
    from datetime import timedelta
    e['_resumen_foto']['dia'] = (dias.hoy(e) - timedelta(days=4)).isoformat()
    league_screen.render(screen, e)
    assert e['resumen_ventana']['titulo'] == "Mientras no mirabas"


if __name__ == '__main__':
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_'):
            f()
            print(f"  {nombre}: OK")
