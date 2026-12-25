# -*- coding: utf-8 -*-
"""Genera los gritos de gol de la hinchada (alpha_football/assets/sonidos/gol_*.wav). Son propios: cada voz es una onda
con su tono, su ronquera y su retraso, que pasa por la forma de la boca (g → o → l) y por el eco del estadio.
Solo hace falta correrlo si se cambia un grito:  python herramientas/generar_goles.py"""
import math
import random
import struct
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HZ = 32000
SALIDA = Path(__file__).resolve().parent.parent / 'alpha_football' / 'assets' / 'sonidos'
# La boca en cada letra: (frecuencia, ancho) de sus tres resonancias
G, O, L = ((260, 90), (1500, 200), (2400, 260)), ((570, 100), (930, 120), (2650, 260)), ((370, 80), (1150, 160), (2700, 280))


def _entre(a, b, u):
    u = max(0.0, min(1.0, u))
    return a + (b - a) * u * u * (3 - 2 * u)


def _coro(n: int, gritos: list, voces: int, tono: tuple, r: random.Random, boca: float = 1.0, ronco: float = .25, retraso: float = .12) -> list:
    """Un grupo de `voces` que grita junto. `gritos`: (segundo, duración, cuánto sube el tono)."""
    fuente = [0.0] * n
    for _v in range(voces):
        base, tarde, vib, fv = r.uniform(*tono), abs(r.gauss(0, retraso)), r.uniform(.006, .02), r.uniform(4.2, 6.4)
        ronca, fuerza = ronco * r.uniform(.5, 1.5), r.uniform(.6, 1)
        for en, dura, sube in gritos:
            i0, m = int((en + tarde) * HZ), int(dura * r.uniform(.86, 1.08) * HZ)
            fase, deriva, ruido = r.random(), 0.0, 0.0
            for i in range(min(m, n - i0)):
                t, u = i / HZ, i / m
                if not i % 64:
                    deriva = deriva * .985 + r.gauss(0, .0022)
                    f = base * (_entre(.8, 1 + sube * .6, t / .16) + sube * .4 * u - .2 * max(0.0, (u - .72) / .28) ** 1.6
                                + vib * math.sin(6.283 * fv * t) * min(1, t * 1.6) + deriva)
                    amp = fuerza * min(1, t / .045) * (1 - max(0.0, (u - .78) / .22) ** 1.4)
                fase += f / HZ
                x = fase % 1.0
                ruido = ruido * .7 + r.random() * .6 - .3
                # la garganta: abre despacio y cierra de golpe; al gritar se ensucia
                fuente[i0 + i] += amp * ((x / .62 if x < .62 else (1 - x) / .38) ** 1.5 - .45 + ronca * ruido * (1 + (int(fase) % 2)))
    # la boca: tres resonancias que se mueven de la g a la o y de la o a la l
    est = [[0.0, 0.0] for _ in range(3)]
    coef, sale, antes = [(0, 0, 0)] * 3, [0.0] * n, 0.0
    for i in range(n):
        if not i % 32:
            t, forma = i / HZ - retraso * .5, G
            for en, dura, _s in gritos:
                if t >= en:
                    abre, cierra = (t - en) / .11, (t - en - dura * .8) / (dura * .16)
                    forma = [tuple(_entre(_entre(g, o, abre), l, cierra) for g, o, l in zip(*x)) for x in zip(G, O, L)]
            for k, (f, b) in enumerate(forma):
                a = math.exp(-math.pi * b / HZ)
                coef[k] = 2 * a * math.cos(6.283 * f * boca / HZ), -a * a, (1 - a) * 1.6
        x = fuente[i] - antes * .86                      # más brillo: es un grito, no un canto
        antes = fuente[i]
        s = 0.0
        for k, peso in ((0, 1.0), (1, .95), (2, .5)):
            c1, c2, g = coef[k]
            e = est[k]
            y = g * x + c1 * e[0] + c2 * e[1]
            e[1], e[0] = e[0], y
            s += y * peso
        sale[i] = s
    return sale


def _rugido(n: int, r: random.Random, entra: float, pico: float, cae: float, nivel_final: float = .25) -> list:
    """La tribuna entera de fondo: ruido con dos resonancias que sube, estalla y se queda."""
    s, a1, a2, b1, b2, ola = [0.0] * n, 0.0, 0.0, 0.0, 0.0, 0.0
    f1, f2 = 2 * math.sin(math.pi * 620 / HZ), 2 * math.sin(math.pi * 1350 / HZ)
    for i in range(n):
        t, x = i / HZ, r.random() * 2 - 1
        a1 += f1 * a2
        a2 += f1 * (x - a1 - .8 * a2)
        b1 += f2 * b2
        b2 += f2 * (x - b1 - .7 * b2)
        if not i % 400:
            ola = ola * .9 + r.gauss(0, .06)
        nivel = _entre(.12, 1, (t - entra) / max(.01, pico - entra)) if t < pico else nivel_final + (1 - nivel_final) * math.exp(-(t - pico) / cae)
        s[i] = (a2 + .55 * b2) * nivel * (1 + ola)
    return s


def _estadio(s: list, eco: float) -> list:
    """El eco: cuatro rebotes largos y dos que los desordenan."""
    n, mojado = len(s), [0.0] * len(s)
    for retardo, vuelve in ((1187, .74), (1423, .72), (1741, .70), (1999, .68)):
        cola, k, suave = [0.0] * retardo, 0, 0.0
        for i in range(n):
            y = cola[k]
            suave = suave * .35 + y * .65
            cola[k] = s[i] + suave * vuelve
            mojado[i] += y * .25
            k = (k + 1) % retardo
    for retardo in (241, 83):
        cola, k = [0.0] * retardo, 0
        for i in range(n):
            y = cola[k]
            v = mojado[i] + y * .6
            cola[k] = v
            mojado[i] = y - .6 * v
            k = (k + 1) % retardo
    return [a + b * eco for a, b in zip(s, mojado)]


def _parejo(s: list) -> list:
    """Sin el zumbido de abajo (menos de 140 Hz) y todas las capas igual de fuertes."""
    a = math.exp(-6.283 * 140 / HZ)
    for _ in range(2):
        antes, y, limpio = 0.0, 0.0, []
        for x in s:
            y = a * (y + x - antes)
            antes = x
            limpio.append(y)
        s = limpio
    k = 1 / (sum(x * x for x in s) / len(s)) ** .5
    return [x * k for x in s]


HOMBRES, JOVENES, MUJERES = (215, 330), (310, 420), (400, 540)
# nombre: (segundos, [(peso, voces, tono, boca, ronquera, retraso, gritos)], (peso, entra, pico, cae) del rugido, eco)
GRITOS = {
    # la tribuna completa, largo
    'gol_tribuna': (5.4, [(1.0, 16, HOMBRES, 1.0, .25, .12, [(.05, 3.9, .16)]), (.8, 12, JOVENES, 1.08, .25, .16, [(.08, 3.7, .14)]),
                          (.6, 9, HOMBRES, .94, .45, .3, [(.1, 4.0, .1)]), (.45, 8, MUJERES, 1.17, .15, .2, [(.1, 3.4, .12)])],
                    (.42, 0, .5, 2.4), .5),
    # estalla y remata a coro: ¡gol, gol, goool!
    'gol_estallido': (5.6, [(1.0, 15, HOMBRES, 1.0, .35, .05, [(.05, .62, .2), (.85, .62, .24), (1.65, 2.7, .3)]),
                            (.85, 13, JOVENES, 1.08, .3, .06, [(.05, .6, .2), (.85, .6, .24), (1.65, 2.6, .3)]),
                            (.5, 8, MUJERES, 1.17, .15, .08, [(.07, .6, .16), (.87, .6, .2), (1.67, 2.4, .26)])],
                      (.6, 0, .22, 2.6), .45),
    # el hincha ronco de al lado, que no suelta la o, con la gente detrás
    'gol_ronco': (6.2, [(1.25, 1, (292, 293), .98, .8, .001, [(.05, 5.0, .34)]), (.55, 3, (240, 330), 1.03, .6, .1, [(.25, 4.2, .2)]),
                        (.55, 14, HOMBRES, 1.0, .25, .25, [(.2, 3.8, .12)]), (.35, 9, JOVENES, 1.1, .2, .25, [(.3, 3.4, .12)])],
                  (.38, .05, .8, 3.0), .35),
}


def _capa(args) -> list:
    nombre, i, n = args
    r = random.Random(f'{nombre}-{i}')
    _d, coros, (_p, *rug), _e = GRITOS[nombre]
    if i == len(coros):
        return _parejo(_rugido(n, r, *rug))
    _peso, voces, tono, boca, ronco, retraso, gritos = coros[i]
    return _parejo(_coro(n, gritos, voces, tono, r, boca, ronco, retraso))


def generar(nombre: str, taller) -> list:
    dura, coros, rug, eco = GRITOS[nombre]
    n = int(dura * HZ)
    capas = list(taller.map(_capa, [(nombre, i, n) for i in range(len(coros) + 1)]))
    pesos = [c[0] for c in coros] + [rug[0]]
    s = _estadio([sum(c[i] * p for c, p in zip(capas, pesos)) for i in range(n)], eco)
    k = 1.7 / sorted(abs(x) for x in s[::7])[int(n / 7 * .97)]
    s = _parejo([math.tanh(x * k * .8) for x in s])
    k = .8 / max(abs(x) for x in s)
    s = [x * k for x in s]                                       # apretado, como sale de un micrófono de cancha
    fin = int(1.1 * HZ)
    return [x * min(1, i / 200) * min(1, (n - i) / fin) ** 1.3 for i, x in enumerate(s)]


if __name__ == '__main__':
    SALIDA.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as taller:
        for nombre in sys.argv[1:] or GRITOS:
            s = generar(nombre, taller)
            with wave.open(str(SALIDA / f'{nombre}.wav'), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ)
                w.writeframes(b''.join(struct.pack('<h', int(x * 32767)) for x in s))
            print(f"{nombre}: {len(s) / HZ:.1f} s")
