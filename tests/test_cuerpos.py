# -*- coding: utf-8 -*-
"""Los cuerpos de las viñetas y las noticias: anatomía de cada pose y sus intermedios, dorsal pequeño y complexiones.
Uso: python tests/test_cuerpos.py"""
import itertools
import math
import os
import sys
from types import SimpleNamespace

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football import identidad
from alpha_football.ui import esqueleto as E
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import muneco as Y
from alpha_football.ui import vinetas as V

FICHA = dict(identidad.de('Real Vardrid'), principal=(200, 30, 40), secundario=(255, 255, 255), diseno='liso')
JUGADOR = SimpleNamespace(id=11, nombre_completo='Prueba Gómez', posicion='DEL', dorsal=10)


def _dentro(q, poligono) -> bool:
    x, y, d = *q, False
    for (x0, y0), (x1, y1) in zip(poligono, poligono[1:] + poligono[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            d = not d
    return d


def revisar(p: dict, quieta: bool = False) -> list:
    """Lo que un cuerpo no puede hacer, en palabras. `quieta`: además apoya, se equilibra y no se atraviesa."""
    fallas, h, L = [], E.esqueleto(p), E.LIMITES

    def en(que, valor, desde, hasta):
        if not desde - .01 <= valor <= hasta + .01:
            fallas.append(f"{que} en {valor:.0f}° (de {desde:.0f} a {hasta:.0f})")
    en('cuello', p['ca'] - p['to'], *L['cuello'])
    en('columna', p['to'] - p['pe'], *L['columna'])
    for i, afuera in ((1, -1), (2, 1)):
        abierto, atras = p[f'a{i}'], L['hombro'][0]
        en(f'hombro {i}', p[f'b{i}'] + p['to'], atras + (-L['hombro'][1] - atras) * abierto if afuera < 0 else atras, L['hombro'][1])
        en(f'codo {i}', p[f'c{i}'], -L['codo'][1] * abierto, L['codo'][1])
        d = E._mira(p[f'd{i}'])                                              # adelante es hacia donde mira el pie
        en(f'cadera {i}', (p[f'm{i}'] + p['pe']) * (d or 1), L['cadera'][0] - 16 * (1 - max(0, p[f'd{i}'])), L['cadera'][1])
        en(f'rodilla {i}', p[f'r{i}'], *L['rodilla'])
        en(f'tobillo {i}', p[f't{i}'] + h[f's{i}'] * (d or 1), *L['tobillo'])
        for a, b, largo in ((f'hombro{i}', f'codo{i}', E.BRAZO), (f'codo{i}', f'mano{i}', E.ANTEBRAZO),
                            (f'cadera{i}', f'rodilla{i}', E.MUSLO), (f'rodilla{i}', f'pie{i}', E.CANILLA)):
            if abs(math.dist(h[a], h[b]) - largo) > .5:
                fallas.append(f"{a}-{b} mide {math.dist(h[a], h[b]):.0f} y no {largo}")
        # la rodilla queda del lado de la punta del pie respecto a la recta cadera-tobillo
        (cx, cy), (rx, ry), (tx, ty) = h[f'cadera{i}'], h[f'rodilla{i}'], h[f'pie{i}']
        if ((ty - cy) * (rx - cx) - (tx - cx) * (ry - cy)) * (d or 1) < -1:
            fallas.append(f"rodilla {i} al revés")
    if min(h['toca'].values()) < -.01:
        fallas.append("algo se hunde en el piso")
    if not quieta:
        return fallas
    lejos = {k: round(h['toca'][k]) for k in p['apoyo'] if h['toca'][k] > 17 and not (k == 'pie2' and p.get('escalon'))}
    if lejos:
        fallas.append(f"apoyo en el aire: {lejos}")
    if not p['apoyo'] and p['altura'] <= 0 and not p.get('cargado'):
        fallas.append("ni apoya ni vuela")
    planta = [q[0] for i in '12' if 'pie' + i in p['apoyo'] for q in h['suela' + i]]
    if planta and set(p['apoyo']) <= {'pie1', 'pie2'} and not p.get('sentado'):
        x = E.equilibrio(h)
        if not min(planta) - 8 <= x <= max(planta) + 8:
            fallas.append(f"se cae: el peso en {x:.0f} y los pies de {min(planta):.0f} a {max(planta):.0f}")
    pecho = [h['punto'](u, w) for u, w in ((180, -48), (180, 48), (60, 36), (-20, 40), (-20, -40), (60, -36))]
    atras = p['b2'] + p['to'] < -25                                         # el que va hacia atrás se tapa de verdad
    if not p['delante'] and not atras and _dentro(h['mano2'], pecho):
        fallas.append("la mano lejana desaparece dentro del pecho")
    if {'pie1', 'pie2'} <= set(p['apoyo']) and p['gp'] < 50:                 # de perfil van uno al lado del otro
        (a, b), (c, d) = (sorted(q[0] for q in h['suela' + i]) for i in '12')
        if min(b, d) - max(a, c) > 45:
            fallas.append("los pies se pisan")
    return fallas


def test_todas_las_poses_de_los_dos_motores():
    malas = {n: revisar(p, True) for n, p in [*E.POSES.items(), *(('noticias ' + n, p) for n, p in F.POSES.items())]}
    assert not any(malas.values()), {n: f for n, f in malas.items() if f}


def test_los_intermedios_entre_cualquier_par():
    """Los límites son franjas de ángulos: mezclar dos poses buenas da otra buena, salvo que alguien rompa las reglas."""
    for (a, p), (b, q) in itertools.combinations(E.POSES.items(), 2):
        for u in (.2, .4, .6, .8):
            m = E.intermedia(p, q, u)
            volteo = [i for i in '12' if p['d' + i] * q['d' + i] < 0]          # el pie cambia de lado: gira sobre la punta
            fallas = [f for f in revisar(m) if not any(f.startswith((f'cadera {i}', f'tobillo {i}', f'rodilla {i}')) for i in volteo)]
            assert not fallas, f"{a} -> {b} ({u}): {fallas}"


def test_la_carrera_completa():
    for k in range(60):
        f = k / 60
        p, h = E.corriendo(f), E.esqueleto(E.corriendo(f))
        assert not revisar(p), (f, revisar(p))
        if p['apoyo']:
            assert h['toca'][p['apoyo'][0]] < 10, (f, h['toca'])
        # brazo y pierna contrarios van juntos; pecho y cadera giran al revés
        if abs(p['m1'] - p['m2']) > 50:
            assert (p['m1'] - p['m2']) * (p['b1'] - p['b2']) < 0, f
        if abs(p['gi'] - 60) > 6:
            assert (p['gi'] - 60) * (p['gp'] - 60) < 0, f


def test_al_rematar_se_adelanta_el_brazo_contrario():
    for n in ('remate', 'zapatazo', 'volea', 'domina', 'camina', 'escalon', 'salto'):
        p = E.POSES[n]
        assert (p['m1'] - p['m2']) * (p['b1'] - p['b2']) < 0, n


def test_el_verificador_si_ve_los_errores():
    for cambio, dice in (({'r1': -30}, 'rodilla'), ({'c1': -40}, 'codo'), ({'t2': 90}, 'tobillo'), ({'m1': -80}, 'cadera'),
                         ({'ca': 80}, 'cuello'), ({'to': 60, 'pe': 60, 'ca': 60}, 'se cae')):
        assert any(dice in f for f in revisar({**E.POSES['remate'], 'a1': 0, **cambio}, True)), dice


def test_siete_cabezas_y_pies_en_el_piso():
    h = E.esqueleto(E.POSES['parado'])
    alto = h['piso'] - h['coronilla'][1]
    assert 6.5 <= alto / (E.CABEZA * 188) <= 7.5, alto / (E.CABEZA * 188)
    for talla in E.TALLAS.values():
        s = Y.huesos(E.POSES['parado'], talla)
        assert abs(max(q[1] for q in s['suela1']) - Y.PISO) < 1


def _hecho(**rasgos):
    p = V.persona(JUGADOR, FICHA, 10)
    p.rasgos = {**p.rasgos, **rasgos}
    c = Y.Tinta((640, 400), (.5, 0, 0, .5, 0, 30))
    Y.dibujar(c, p, E.POSES['parado'])
    return c.s.get_bounding_rect()


def test_complexion_y_talla():
    normal = _hecho()
    assert _hecho(cuerpo='normal', talla='media') == normal == _hecho(cuerpo='?', talla=None)
    assert _hecho(cuerpo='delgado').w < normal.w < _hecho(cuerpo='fuerte').w
    baja, alta = _hecho(talla='baja'), _hecho(talla='alta')
    assert baja.h < normal.h < alta.h and abs(baja.bottom - alta.bottom) <= 1
    p = F.persona({'id': 3, 'nombre': 'Ana Gil', 'dorsal': 8}, 'Real Vardrid')
    p.rasgos = dict(p.rasgos, cuerpo='fuerte', talla='alta')
    c = F.Lienzo((500, 500), (1, 0, 0, 1, 0, 0))
    F.cuerpo(c, 250, 250, 1, p, 'parado')
    assert abs(c.s.get_bounding_rect().bottom - 250 - F.PISO) < 9          # el filo de papel suma unos pocos


def test_dorsal_pequeno_de_frente():
    for n in (1, 7, 10, 23, 99):
        for img in (V._dorsal(n, (200, 30, 40)), F._numero(F.Persona({}, F.ropa_de(FICHA), n))):
            ancho = Y.alto_dorsal(img, 160) * img.get_width() / img.get_height() / 160
            assert .05 <= ancho <= .18, (n, ancho)


def test_todas_se_dibujan():
    p, q = V.persona(JUGADOR, FICHA, 10), F.persona({'id': 3, 'nombre': 'Ana Gil', 'dorsal': 8}, 'Real Vardrid')
    for n in E.POSES:
        for espejo in (False, True):
            assert V.figura(p, n, 120, espejo).get_height() == 120, n
    for n in F.POSES:
        for op in ({}, {'espejo': True}, {'de_espaldas': True}):
            c = F.Lienzo((300, 300), (.5, 0, 0, .5, 0, 0))
            r = F.cuerpo(c, 300, 340, 1, q, n, **op)
            assert set(r) == {'m1', 'm2', 'p1', 'p2', 'cabeza'} and c.s.get_bounding_rect().h > 60, n


if __name__ == '__main__':
    for nombre, prueba in list(globals().items()):
        if nombre.startswith('test_'):
            prueba()
            print("ok", nombre)
    print("TODO OK")
