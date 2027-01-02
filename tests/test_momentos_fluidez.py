# -*- coding: utf-8 -*-
# a solas
"""Cada cuadro de las escenas de los grandes momentos sale dentro del tiempo pedido."""
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import test_plantilla_pestanas as TP                        # noqa: E402
from alpha_football.ui import momento_screen as MS          # noqa: E402
from test_momentos_escenas import T, _escena, _prepara, momento  # noqa: E402

MEDIO, PEOR = 16, 45                                        # ms de procesador; el peor es el primer cuadro, que va debajo del telón


def test_fluidez():
    """Con las piezas ya listas, como las deja la pantalla. Se mide el procesador y si no cumple se toma la mejor de dos vueltas: el equipo es compartido."""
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
                if medio <= MEDIO and peor <= PEOR:                                  # ya cumple: otra vuelta solo podría bajarlo
                    break
            if medio <= MEDIO * margen and peor <= PEOR * margen:
                break
        medios.append(medio)
        peores.append((peor, n))
        if medio > MEDIO * margen or peor > PEOR * margen:
            fallas.append(f"{n}: medio {medio:.1f} ms, peor {peor:.1f} ms")
    print(f"   {len(medios)} escenas: medio {sum(medios) / len(medios):.1f} ms, la más pesada {max(medios):.1f}; peor cuadro {max(peores)[0]:.1f} ms ({max(peores)[1]})")
    assert not fallas, '\n'.join(fallas)


if __name__ == '__main__':
    test_fluidez()
    print('ok test_fluidez', flush=True)
