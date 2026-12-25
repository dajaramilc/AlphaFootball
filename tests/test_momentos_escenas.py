# -*- coding: utf-8 -*-
"""Recorre TODAS las escenas de los grandes momentos cada 50 ms: sin errores, sin letras fuera de la pantalla ni debajo de los
botones o de la barra de atajos, con las caras de los protagonistas enteras, y con cada cuadro dentro del tiempo pedido."""
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import pygame                                               # noqa: E402

import test_control_pantallas as T                          # noqa: E402
import test_plantilla_pestanas as TP                        # noqa: E402
from alpha_football import momentos as MO                   # noqa: E402
from alpha_football.ui import momento_screen as MS, momentos_motor as MM  # noqa: E402

PASO = 50
MEDIO, PEOR = 16, 45                                        # ms de procesador; el peor es el primer cuadro, que va debajo del telón
TIPO = {n: tipo for tipo, versiones in MO.VERSIONES.items() for v in versiones for n in v}
# quién cruza el borde a propósito (llega corriendo, se va, o la cámara lo busca): esos pueden salir cortados un rato
RATO = .34                                                  # parte de la escena en que el protagonista puede no estar entero
SIN_EL = {'idea_barrio': .5, 'ley_botines': .5}             # la pintan los vecinos; la termina un juvenil frente a los botines


def momento(n: str, j, club: str, **extra) -> dict:
    tipo = TIPO.get(n) or ('titulo' if n in MO.CELEBRACIONES else 'fundacion' if n.split('_')[0] in ('idea', 'escudo', 'sede', 'pitazo') else 'inicio')
    m = dict(id=3, tipo=tipo, temporada=1, jornada=1, club=club, clave='x', jugador=MO._ficha(j), temporada_de=1)
    propios = {'titulo': dict(codigo='liga', nombre="Premier League Parodia", puntos=88, pj=38, gf=91, gc=30, primero=True, talla='grande'),
               'fichaje': dict(de="Real Sociedad Deportiva de Santo Domingo", monto=142_500_000), 'debut': dict(goles=2, nota=7.8),
               'goles': dict(cifra=100, pj=133, g=100), 'partidos': dict(cifra=200, pj=200, g=88), 'leyenda': dict(pj=233, g=101, titulos=13),
               'llegada': dict(de="Real Sociedad Deportiva de Santo Domingo"),
               'inicio': dict(talla=n.split('_')[1] if '_' in n else 'grande', media=81, caja=1_042_000_000, division=1),
               'fundacion': dict(talla='modesto', media=66, caja=9_000_000, division=2, historia=n.split('_')[1] if n.startswith('idea') else 'barrio', plaza="Burgos de Morcilla")}
    return {**m, **propios.get(tipo, {}), **extra}


def _escena(e, n, m):
    esc = MS.Escena(e, m)
    esc.escenas, esc.actos, esc.va = [n], ((MS.ESCENAS[n][1], MS.ESCENAS[n][0], n),), 0
    return esc


def _prepara(esc, ms):
    esc.ultimo = True
    for _ in MM.preparar_capas(esc, [(esc.actos[0][1], ms)]):
        pass
    for _ in MM.preparar(esc, esc.actos[0][1], ms + 1200):
        pass


def _faltas(esc, ms) -> tuple:
    """(textos mal puestos, parte del tiempo en que ningún protagonista tiene la cara entera)"""
    s, mal, sin_cara, n = T.screen, set(), 0, 0
    suyas = {q.clave for q in (esc.p, esc.dt) if q is not None}
    botones = (MS.R_SIGUE, MS.R_SALTA)
    for t in range(0, ms + 1200, PASO):
        rastro = []
        MS.pintar(s, esc, 0, t, rastro)
        caras = [q[3] for q in rastro if q[0] == 'muneco' and q[1] in suyas]
        n += 1
        if caras and not any(r * .8 < x < MM.W - r * .8 and r * .8 < y < MM.VISIBLE - r * .5 for x, y, r in caras):
            sin_cara += 1
        for q in rastro:
            if q[0] == 'texto' and (q[1].left < 0 or q[1].right > MM.W or q[1].top < 0 or q[1].bottom > MM.VISIBLE + 4 or q[1].collidelist(botones) >= 0):
                mal.add((t, tuple(q[1])))
    return sorted(mal), sin_cara / n


def test_todas_las_escenas_cada_50_ms():
    e = TP.nueva()
    mi = e['mi_equipo']
    j = max((x for x in mi.jugadores if x.posicion != 'POR'), key=lambda x: x.overall)
    e['dt_nombre'] = "Bartolomé Rodríguez de la Santísima Trinidad"
    fallas = []
    for n in MS.ESCENAS:
        esc = _escena(e, n, momento(n, j, mi.nombre))
        ms = esc.actos[0][0]
        _prepara(esc, ms)
        mal, sin_cara = _faltas(esc, ms)
        if mal:
            fallas.append(f"{n}: texto fuera de sitio {mal[:3]} ({len(mal)})")
        if sin_cara > SIN_EL.get(n, RATO):
            fallas.append(f"{n}: sin protagonista entero el {sin_cara:.0%} del tiempo")
    assert not fallas, '\n'.join(fallas)


def test_nombres_largos_y_colores_dificiles():
    """El club, el jugador y la copa con los nombres más largos; camisetas blanca y negra."""
    from alpha_football import identidad
    e = TP.nueva()
    mi = e['mi_equipo']
    j = max((x for x in mi.jugadores if x.posicion != 'POR'), key=lambda x: x.overall)
    j.nombre, j.apellido = "Maximiliano Alejandro", "Wojciechowski-Etcheverría"
    mi.nombre = "Real Club Deportivo Universitario de San Bartolomé"
    e['dt_nombre'] = "Maximiliano Wojciechowski-Etcheverría"
    real, fallas = identidad.de, []
    for uno, dos in (((250, 250, 250), (20, 20, 24)), ((18, 18, 22), (240, 210, 40))):
        identidad.de = lambda eq, uno=uno, dos=dos: {**real(eq), 'principal': uno, 'secundario': dos}
        try:
            for n in MS.ESCENAS:
                esc = _escena(e, n, momento(n, j, mi.nombre, **({'nombre': "Supercopa Intercontinental de Campeones Parodia"} if n in MO.CELEBRACIONES else {})))
                ms = esc.actos[0][0]
                for t in range(0, ms, 400):
                    rastro = []
                    MS.pintar(T.screen, esc, 0, t, rastro)
                    fallas += [f"{n} en {t}: {tuple(q[1])}" for q in rastro if q[0] == 'texto' and (q[1].left < 0 or q[1].right > MM.W or q[1].top < 0 or q[1].bottom > MM.VISIBLE + 4)]
        finally:
            identidad.de = real
    assert not fallas, '\n'.join(fallas[:20])


def test_cada_copa_en_cada_celebracion():
    e = TP.nueva()
    j = e['mi_equipo'].jugadores[5]
    for cod in ('liga', 'liga2', 'copa_nacional', 'champions', 'libertadores', 'intercontinental'):
        for n, (_fase, sirve) in MO.CELEBRACIONES.items():
            if sirve(cod, 'grande', True):
                esc = _escena(e, n, momento(n, j, e['mi_equipo'].nombre, codigo=cod))
                for t in (900, esc.actos[0][0] * .6, esc.actos[0][0]):
                    MS.pintar(T.screen, esc, 0, t)


def test_fluidez():
    """Con las piezas ya listas, como las deja la pantalla. Se mide el procesador y se toma la mejor de dos vueltas: el equipo es compartido."""
    from alpha_football.ui import marioneta
    e = TP.nueva()
    mi = e['mi_equipo']
    j = max((x for x in mi.jugadores if x.posicion != 'POR'), key=lambda x: x.overall)
    fallas, medios, peores = [], [], []
    margen = 1.5 if hasattr(os, 'getloadavg') and os.getloadavg()[0] > 3 else 1      # con el equipo ocupado todo tarda más
    for n in MS.ESCENAS:
        esc = _escena(e, n, momento(n, j, mi.nombre))
        ms = esc.actos[0][0]
        _prepara(esc, ms)
        for intento in range(3):
            vueltas = []
            for _ in range(2):
                marioneta._giradas.clear()
                v = []
                for t in range(0, ms, 34):
                    a = time.thread_time()
                    MS.pintar(T.screen, esc, 0, t)
                    v.append((time.thread_time() - a) * 1000)
                vueltas.append(v)
            costo = [min(x) for x in zip(*vueltas)]
            medio, peor = sum(costo) / len(costo), max(costo)
            if medio <= MEDIO * margen and peor <= PEOR * margen:
                break
        medios.append(medio)
        peores.append((peor, n))
        if medio > MEDIO * margen or peor > PEOR * margen:
            fallas.append(f"{n}: medio {medio:.1f} ms, peor {peor:.1f} ms")
    print(f"   {len(medios)} escenas: medio {sum(medios) / len(medios):.1f} ms, la más pesada {max(medios):.1f}; peor cuadro {max(peores)[0]:.1f} ms ({max(peores)[1]})")
    assert not fallas, '\n'.join(fallas)


if __name__ == '__main__':
    for n, f in sorted(globals().items()):
        if n.startswith('test_') and callable(f):
            f()
            print('ok', n, flush=True)
