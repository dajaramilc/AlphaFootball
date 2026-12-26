"""Revisión del once antes del partido: detectar, arreglar solo a los señalados y la ventana del prepartido."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_hub_v240 import estado_carrera, screen, key   # noqa: E402  (arranca pygame)

import pygame   # noqa: E402
from alpha_football import revision_once as R, tacticas_guardadas as TG   # noqa: E402
from alpha_football.ui import league_screen, prepartido_screen as P, ventanas_comodidad as VC   # noqa: E402


def preparado():
    e = estado_carrera()
    mi = e['mi_equipo']
    for j in mi.jugadores:
        j.energia, j.lesion_dias = 100, 0
    R.arreglar(mi)
    return e, mi


def test_detecta_y_arregla_solo_a_esos():
    e, mi = preparado()
    antes = list(mi.alineacion_activa.titulares)
    base = {p['indice'] for p in R.revisar(mi)}
    mi.jugadores[antes[5]].energia = 30
    mi.jugadores[antes[8]].lesion_dias = 10
    assert {antes[5], antes[8]} <= {p['indice'] for p in R.revisar(mi)}
    R.arreglar(mi)
    ahora = mi.alineacion_activa.titulares
    cambiados = {antes[k] for k in range(11) if antes[k] != ahora[k]}
    assert antes[8] in cambiados and cambiados <= base | {antes[5], antes[8]}, cambiados
    assert not any(p['baja'] for p in R.revisar(mi))


def con_partido(e):
    e['partido_actual'] = league_screen._info_partido(e, e['liga'], e['mi_equipo'])[0]
    e['match_mode'] = 'liga'
    e['prensa_overlay'] = None


def pulsar(e, k):
    from alpha_football.ui import prensa_overlay as PO
    P.render(screen, e)
    if PO.activo(e, 'pre'):                           # la conferencia previa es modal: se salta antes
        while PO._al_dia(e['prensa_overlay'])['desde'] is None:      # «Cargando»: todavía no contesta teclas
            pygame.time.wait(15)
            P.render(screen, e)
        key(pygame.K_ESCAPE)
        P.render(screen, e)
    key(k)
    return P.render(screen, e)


def test_ventana_del_prepartido():
    e, mi = preparado()
    league_screen.inicializar_calendario_liga(e['liga'])
    con_partido(e)
    P.render(screen, e)
    mi.jugadores[mi.alineacion_activa.titulares[3]].energia = 20
    pulsar(e, pygame.K_1)
    assert e.get('revision_once') == 'jugar'
    pulsar(e, pygame.K_ESCAPE)                        # Volver: no juega
    assert 'revision_once' not in e
    pulsar(e, pygame.K_1)
    r = VC.rects_revision(len(R.revisar(mi)))['jugar']
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r.center))
    assert P.render(screen, e) == 'match_screen'


def test_tactica_guardada_desde_el_prepartido():
    e, mi = preparado()
    league_screen.inicializar_calendario_liga(e['liga'])
    con_partido(e)
    TG.guardar(e, 0)
    guardado = list(mi.alineacion_activa.titulares)
    mi.alineacion_activa.titulares = guardado[::-1]
    P.render(screen, e)
    pulsar(e, pygame.K_5)
    assert sorted(mi.alineacion_activa.titulares) == sorted(guardado)
    assert 'Puesta' in e['prepartido_aviso'][0]


if __name__ == '__main__':
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_'):
            f()
            print(f"  {nombre}: OK")
