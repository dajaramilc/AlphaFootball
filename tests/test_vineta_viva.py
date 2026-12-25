"""Las jugadas y las situaciones del partido se mueven: cada una con su animación, sin trabar y con respaldo quieto.
Uso: python tests/test_vineta_viva.py"""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
import test_presentacion_v410 as T
from alpha_football import incidentes_partido as IP
from alpha_football.ui import match_screen as MS
from alpha_football.ui import muneco as Y
from alpha_football.ui import partido_visual as PV
from alpha_football.ui import vineta_viva as VV
from alpha_football.ui import vinetas as V
from alpha_football.ui.esqueleto import POSES

screen = T.screen


def _elenco():
    e = T.estado_carrera()
    a, b = e['liga'].equipos[:2]
    rep = V.Reparto(a, b, e)
    return rep.de(a.jugadores[5], 'l'), rep.de(b.jugadores[6], 'v')


def test_todas_se_mueven_y_no_traban():
    p, q = _elenco()
    tarda = []
    for _ in range(5):
        t0 = time.perf_counter()
        Y.dibujar(Y.Tinta((1280, 720), (1, 0, 0, 1, 0, 0)), p, POSES['pose'])
        tarda.append((time.perf_counter() - t0) * 1000)
    limite = 16 * max(1, min(tarda) / 14)
    lentas = {}
    for nombre in VV.GUIONES:
        for otro in (q, None):                       # el rival puede faltar
            v = {'escena': nombre if nombre in V.ESCENAS else 'susto', 'guion': nombre, 'n': 1}
            VV.preparar(v, (p, otro))
            fotos, ms = set(), []
            for t in range(0, 6000, 250):
                screen.fill((255, 255, 255))
                VV.dibujar(screen, v, (p, otro), PV.R_ESCENA, t)
                t0 = time.perf_counter()
                assert VV.dibujar(screen, v, (p, otro), PV.R_ESCENA, t) and not v.get('guion_roto'), nombre
                ms.append((time.perf_counter() - t0) * 1000)
                fotos.add(pygame.image.tobytes(screen.subsurface(PV.R_ESCENA), 'RGB'))
            assert len(fotos) > 7, (nombre, len(fotos))
            lentas[nombre] = max(lentas.get(nombre, 0), sorted(ms)[-2])
    print("  la más lenta:", max(lentas.items(), key=lambda x: x[1]), f"límite {limite:.1f}")
    assert max(lentas.values()) < limite, lentas


def test_cada_situacion_tiene_su_guion():
    ids = {i['id'] for i in IP.INCIDENTES}
    assert ids == set(VV.DE_INCIDENTE) and set(VV.DE_INCIDENTE.values()) <= set(VV.GUIONES), ids ^ set(VV.DE_INCIDENTE)
    assert len(set(VV.DE_INCIDENTE.values())) >= 30
    assert all(VV.guion({'escena': x}) for x in V.ESCENAS if x not in V.OBJETOS and x != 'remate')


def test_en_el_partido_sale_la_que_toca_y_se_mueve():
    e = T.estado_carrera()
    _p, lado = T._vivo(e)
    ctx = e['sim_ctx']
    j = ctx.en_cancha[lado][8]
    for ident in ('simulacion', 'gallina'):
        v = PV.vineta_de({'minuto': 9, 'tipo': 'incidente', 'incidente': ident, 'lado': lado, 'jugador': j, 'detalle': 'x'}, ctx)
        assert VV.guion(v) == VV.DE_INCIDENTE[ident] and (v['b'] is not None) == (VV.guion(v) in VV.CON_RIVAL)
    e['sim_speed'], e['sim_vineta'] = 10 ** 9, None
    fotos = set()
    for _ in range(60):
        pygame.event.clear()
        MS.render(screen, e)
        V.esperar()
        pygame.time.wait(25)
        fotos.add(pygame.image.tobytes(screen.subsurface(PV.R_ESCENA), 'RGB'))
    assert PV._actual.get('viva') and len(fotos) > 15, len(fotos)


def test_un_guion_que_falla_deja_el_dibujo_quieto():
    p, q = _elenco()
    v = {'escena': 'ataque', 'guion': 'ataque', 'n': 0}
    bueno, VV.GUIONES['ataque'] = VV.GUIONES['ataque'], lambda *x: 1 / 0
    antes = screen.get_clip()
    try:
        assert VV.dibujar(screen, v, (p, q), PV.R_ESCENA, 0) is False and v['guion_roto'] and screen.get_clip() == antes
    finally:
        VV.GUIONES['ataque'] = bueno


if __name__ == '__main__':
    pruebas = [f for n, f in sorted(globals().items()) if n.startswith('test_') and callable(f)]
    for f in pruebas:
        f()
        print("OK", f.__name__)
    print(f"{len(pruebas)}/{len(pruebas)} tests pasaron")
