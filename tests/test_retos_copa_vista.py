# -*- coding: utf-8 -*-
"""
Retos y Copa Alpha, pantallas nuevas: qué falta para cada medalla, portada con filtros y transición, plantillas, cambio
de club, color por torneo (y los torneos viejos sin color), vista previa, cuadro animado y celebración.
Uso: SDL_VIDEODRIVER=dummy PYTHONPATH=. python tests/test_retos_copa_vista.py
"""
import json
import logging
import os
import random
import sys
import tempfile

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
logging.disable(logging.ERROR)

import pygame

pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import plantillas_torneo as PT, retos as R, torneo_libre as TL
from alpha_football.ui import atajos, ayuda, copa_arte as A, navegacion as NAV, retos_arte as RA, retos_screen as RS, torneo_libre_screen as S

CARPETA = tempfile.mkdtemp()
TL.CARPETA = CARPETA
R.ruta = lambda: os.path.join(CARPETA, 'retos.json')
RELOJ = [10000]
pygame.time.get_ticks = lambda: RELOJ[0]
pygame.mouse.get_pos = lambda: (0, 0)
CLUBES = S._cargar_clubes()
PANTALLAS = {'retos_screen': RS.render, 'torneo_libre_screen': S.render}


def cuadro(e, eventos=(), ms=16):
    RELOJ[0] += ms
    nombre = e['current_screen']
    pygame.event.clear()
    for x in NAV.procesar(e, list(eventos), nombre):
        pygame.event.post(x)
    NAV.empezar()
    destino = PANTALLAS[nombre](screen, e)
    NAV.terminar(screen, e, nombre)
    atajos.dibujar(screen, nombre, e)
    for b in NAV.blancos():
        assert screen.get_rect().contains(b['rect']), (nombre, b['texto'], b['rect'])
    assert destino is None, (nombre, destino)


def tecla(e, k):
    cuadro(e, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0)])


def ir_a(e, texto):
    """Con las flechas hasta el blanco de ese texto y Enter."""
    cuadro(e)
    destino = next((b for b in NAV.blancos() if b['texto'].upper().startswith(texto.upper())), None)
    assert destino, (texto, [b['texto'] for b in NAV.blancos()])
    rect, blancos = destino['rect'], NAV.blancos()
    camino, vistos = [(NAV.enfocado()['rect'], [])], set()
    while camino:
        r, teclas = camino.pop(0)
        if r == rect:
            break
        if tuple(r) in vistos:
            continue
        vistos.add(tuple(r))
        for k, dx, dy in ((pygame.K_RIGHT, 1, 0), (pygame.K_LEFT, -1, 0), (pygame.K_DOWN, 0, 1), (pygame.K_UP, 0, -1)):
            i = NAV.vecino(blancos, r, dx, dy)
            if i is not None:
                camino.append((blancos[i]['rect'], teclas + [k]))
    else:
        raise AssertionError(f"no se llega a {texto} con las flechas")
    for k in teclas:
        tecla(e, k)
    assert NAV.enfocado()['rect'] == rect, (texto, NAV.enfocado())
    tecla(e, pygame.K_RETURN)


def test_avance():
    """Lo que dice «qué falta» coincide con las medallas que se dan al final."""
    fijos = {n: v[0] for n, v in R.clubes_fijos(lambda: CLUBES).items()}
    assert set(R.METAS) == set(R.RETOS) == set(RA.COLOR) == set(RA.VINETAS)
    for rid in R.RETOS:
        for semilla in range(6):
            random.seed(semilla)
            t = R.nueva_corrida(rid, fijos, '2026-12-25')
            if rid == 'mercado':
                R.poner_once(t, R.once_listo(R.oferta_de(t), random.Random(semilla)))
            while not R.terminado(t):
                antes = R.avance(t)
                R.simular_tanda(t) if rid == 'penales' else R.simular(t)
                fin, t['fin'] = t['fin'], None
                despues, t['fin'] = R.avance(t), fin
                assert all(a['posible'] or not b['va'] for a, b in zip(antes, despues)), rid
            if not any(p.get('pen') for f in t['fechas'] for p in f['partidos']):
                assert [x['va'] for x in despues] == t['fin'], (rid, despues, t['fin'])
    t = R.nueva_corrida('minuto60', fijos, '2026-12-25')
    assert [x['va'] for x in R.avance(t, (2, 2))] == [True, True, False] and not any(x['va'] for x in R.avance(t, (0, 2)))
    assert t['fechas'][0]['partidos'][0]['gl'] is None, "mirar el avance no anota nada"
    print("  test_avance: OK")


def test_plantillas():
    assert len(PT.PLANTILLAS) >= 6
    for cual, m in PT.PLANTILLAS.items():
        for semilla in range(4):
            t = PT.crear(cual, CLUBES, random.Random(semilla))
            assert len(t['orden']) == m['n'] == len(set(t['orden'])) and t['mio'] in t['orden'] and t['color'] == m['color'], cual
        cuentas = TL.cuentas(t['formato'], len(t['orden']), t['reglas'])
        assert json.loads(json.dumps(t)) == t
        TL.simular_todo(t)
        assert TL.terminado(t) and cuentas['fechas'] == len(t['fechas']), cual
        assert cuentas['partidos'] == sum(len(f['partidos']) for f in t['fechas']), cual
    sur = PT.crear('suramericanos', CLUBES, random.Random(1))
    assert all(S.P.PAISES[CLUBES[n][1]]['region'] == 'sudamerica' for n in sur['orden'])
    pocos = dict(list(CLUBES.items())[:20])                 # una base recortada no la tumba
    assert all(len(PT.crear(k, pocos, random.Random(2))['orden']) == m['n'] for k, m in PT.PLANTILLAS.items())
    print("  test_plantillas: OK")


def test_color_y_mi_club():
    t = TL.crear('Vieja', 'liga', 'liga', [CLUBES[n][0] for n in list(CLUBES)[:4]], {})
    assert 'color' not in t and TL.guardar(t)               # como los guardados de antes
    leido = next(x['torneo'] for x in TL.listar() if x['torneo']['id'] == t['id'])
    assert TL.color_de(leido) == TL.color_de(t) in TL.COLORES.values()
    a, b = t['orden'][:2]
    assert TL.cambiar_mio(t, a) and t['mio'] == a and not TL.cambiar_mio(t, 'Nadie FC') and TL.cambiar_mio(t, None)
    TL.simular(t, TL.proximo(t))
    assert not TL.cambiar_mio(t, b) and t['mio'] is None
    print("  test_color_y_mi_club: OK")


def test_piel_natural():
    """Al teñir una escena, la piel se queda en su color: nadie sale verde."""
    from alpha_football.ui import dos_tintas as D
    from alpha_football.ui import personajes as PJ
    for gris in PJ.PIELES[1:]:
        with D.con_piel():
            tono = PJ._gris(gris)
        s = pygame.Surface((8, 8))
        s.fill(tono)
        assert max(tono) - min(tono) > 20 and D.duotono(s, (54, 150, 84)).get_at((4, 4))[:3] == tuple(tono), gris
    assert PJ._gris(108) == (108, 108, 108)                 # fuera del bloque todo sigue en tinta
    print("  test_piel_natural: OK")


def test_previa():
    """Todos los tamaños caben en su panel, con o sin clubes elegidos."""
    nombres = list(CLUBES)
    medias = {n: CLUBES[n][3] for n in nombres}
    for r in (S.R_PREVIA, S.R_PREVIA_CHICA):
        zona = r.inflate(-20, -60)
        for formato, tope in (('liga', 20), ('eliminacion', 32), ('grupos', 32)):
            for n in range(2, tope + 1):
                for sorteo in ('azar', 'cabezas', 'mano'):
                    reglas = TL.ajustar_reglas(formato, n, {'sorteo': sorteo})
                    for puestos in (0, n // 2, n):
                        d = A.plano(formato, n, reglas, nombres[:puestos], medias, zona)
                        assert len(d['puestos']) == n == len({x[0] for x in d['puestos']}), (formato, n, sorteo)
                        assert all(zona.inflate(8, 8).collidepoint(x, y) and lado > 4 for _q, x, y, lado in d['puestos']), (formato, n)
    print("  test_previa: OK")


def test_portada_retos():
    e = {'current_screen': 'retos_screen', 'animaciones': True}
    cuadro(e)
    ui = e['retos']
    assert ui['hero'] == 'diario'
    ui['datos']['medallas']['colista'] = {'bronce': '2026-12-20', 'plata': '2026-12-20', 'oro': '2026-12-20'}
    ir_a(e, "Me falta el oro")
    assert not any(b['texto'] == R.RETOS['colista']['titulo'] for b in NAV.blancos())
    ir_a(e, "Todos")
    ir_a(e, R.RETOS['cerrojo']['titulo'])                    # el foco lo hace protagonista; Enter abre su página
    assert ui['vista'] == 'reto' and ui['sel'] == 'cerrojo'
    tecla(e, pygame.K_ESCAPE)
    assert ui['vista'] == 'galeria' and ui['hero'] == 'cerrojo'
    RS._elegir(ui, 'penales')
    for _ in range(40):
        cuadro(e)
    assert ui['cambio'] is None
    for x in ayuda.items('retos_screen', e):
        assert screen.get_rect().contains(pygame.Rect(x[0])), x
    t = RS._corrida(ui, 'nueve')
    R.simular(t)
    RS._terminar(ui, t)
    cuadro(e)
    tecla(e, pygame.K_RETURN)                                # la caída se adelanta
    cuadro(e)
    ir_a(e, "Siguiente reto")
    assert ui['vista'] == 'reto' and ui['sel'] not in ('nueve', 'colista')
    print("  test_portada_retos: OK")


def test_ayudas_cortas():
    """Cada vista tiene ayuda y ninguna frase pasa del largo que cabe en su globo."""
    for pantalla, clave, vistas in (('torneo_libre_screen', 'tl', S.VISTAS), ('retos_screen', 'retos', RS.VISTAS)):
        for vista in vistas:
            for x in ayuda.items(pantalla, {clave: {'vista': vista}}):
                assert len(x[2]) <= 110, (pantalla, vista, x[1], len(x[2]))
    print("  test_ayudas_cortas: OK")


def test_copa_con_teclado():
    e = {'current_screen': 'torneo_libre_screen', 'menu_step': 'main', 'animaciones': True}
    random.seed(3)
    cuadro(e)
    ui = e['tl']
    ir_a(e, PT.PLANTILLAS['dieciseis']['titulo'])
    t = ui['t']
    assert ui['vista'] == 'torneo' and t['mio'] and len(t['orden']) == 16
    ir_a(e, "Cambiar mi club")
    otro = next(n for n in t['orden'] if n != t['mio'])
    ir_a(e, otro)
    assert ui['vista'] == 'torneo' and t['mio'] == otro
    cuadro(e)
    ir_a(e, "Simular la fecha")
    cuadro(e)
    assert len(ui['vuelos']) == 8                             # los ocho que pasaron vuelan a cuartos
    for _ in range(120):
        cuadro(e)
    assert not ui['vuelos']
    ir_a(e, "Simular hasta el final")
    assert TL.terminado(t)
    cuadro(e)
    assert ui['vista'] == 'celebra' and ui['tab'] == 'campeon'
    tecla(e, pygame.K_RETURN)
    assert ui['vista'] == 'celebra'
    ir_a(e, "CONTINUAR")
    assert ui['vista'] == 'torneo'
    cuadro(e)
    tecla(e, pygame.K_ESCAPE)
    S._abrir_torneo(ui, t)                                    # uno ya terminado no repite la fiesta
    cuadro(e)
    assert ui['vista'] == 'torneo'
    for vista in ('club', 'palmares', 'lista'):
        ui['vista'] = vista
        cuadro(e)
        for x in ayuda.items('torneo_libre_screen', e):
            assert screen.get_rect().contains(pygame.Rect(x[0])), (vista, x)
    e['animaciones'] = False                                  # sin animaciones no hay fiesta que esperar
    t = PT.crear('relampago', CLUBES, random.Random(1))
    S._abrir_torneo(ui, t)
    TL.simular_todo(t)
    cuadro(e)
    assert ui['vista'] == 'torneo' and ui['tab'] == 'campeon'
    print("  test_copa_con_teclado: OK")


def test_equilibrar():
    ui = {**S._borrador(), 'clubes': CLUBES, 'n': 8}
    ui['elegidos'], ui['mio'] = [list(CLUBES)[0]], list(CLUBES)[0]
    S._equilibrar(ui)
    medias = [CLUBES[n][3] for n in ui['elegidos']]
    assert len(set(ui['elegidos'])) == 8 and ui['mio'] in ui['elegidos'] and max(medias) - min(medias) < 8, medias
    print("  test_equilibrar: OK")


if __name__ == '__main__':
    for nombre_prueba, prueba in list(globals().items()):
        if nombre_prueba.startswith('test_') and callable(prueba):
            prueba()
    print("OK: retos y Copa Alpha, pantallas")
