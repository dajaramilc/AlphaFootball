# -*- coding: utf-8 -*-
"""Genera los efectos de los menús y del juego (alpha_football/assets/sonidos/*.wav). Son propios: ruido y ondas, sin muestras.
Solo hace falta correrlo si se cambia un sonido:  python herramientas/generar_sonidos.py"""
import math
import random
import struct
import wave
from pathlib import Path

HZ = 44100
SALIDA = Path(__file__).resolve().parent.parent / 'alpha_football' / 'assets' / 'sonidos'


def _golpe(dur: float, desde: float, hasta: float, caida: float) -> list:
    """Tono que baja de `desde` a `hasta` Hz y se apaga: el cuerpo de un golpe."""
    n, fase, s = int(HZ * dur), 0.0, []
    for i in range(n):
        t = i / HZ
        fase += 2 * math.pi * (hasta + (desde - hasta) * math.exp(-t * caida * 1.6)) / HZ
        s.append(math.sin(fase) * math.exp(-t * caida))
    return s


def _soplo(dur: float, f0: float, f1: float, pico: float, semilla: int, q: float = .55) -> list:
    """Ruido por un filtro pasabanda que va de f0 a f1; suena más fuerte en `pico` (0 a 1): roce de papel o tinta."""
    r, n, bajo, banda, s = random.Random(semilla), int(HZ * dur), 0.0, 0.0, []
    for i in range(n):
        u = i / n
        f = 2 * math.sin(math.pi * (f0 * (f1 / f0) ** u) / HZ)
        bajo += f * banda
        banda += f * (r.uniform(-1, 1) - bajo - q * banda)
        s.append(banda * (u / pico if u < pico else ((1 - u) / (1 - pico)) ** 2))
    return s


def _mezcla(*capas) -> list:
    """Suma capas (muestras, volumen, segundo en que entra)."""
    s = [0.0] * max(int(HZ * en) + len(c) for c, _v, en in capas)
    for c, v, en in capas:
        k = int(HZ * en)
        for i, x in enumerate(c):
            s[k + i] += x * v
    return s


def sonidos() -> dict:
    """{nombre: (muestras, nivel máximo)}."""
    return {
        # la pluma toca el papel
        'mover': (_mezcla((_golpe(.045, 1500, 900, 95), .6, 0), (_soplo(.03, 5200, 3000, .05, 1), .5, 0)), .30),
        # golpe seco con chasquido
        'elegir': (_mezcla((_golpe(.13, 420, 130, 34), 1, 0), (_golpe(.05, 1900, 1100, 90), .35, 0),
                           (_soplo(.05, 4200, 2200, .04, 2), .5, 0)), .55),
        # corte de tinta que sube y cae en un golpe
        'entrar': (_mezcla((_soplo(.24, 700, 5200, .62, 3), .8, 0), (_golpe(.2, 260, 75, 22), 1, .13)), .60),
        # el mismo corte, de vuelta
        'volver': (_mezcla((_soplo(.2, 4200, 600, .22, 4), .8, 0), (_golpe(.1, 190, 90, 34), .5, .07)), .45),
        # pasar una hoja
        'pestana': (_mezcla((_soplo(.075, 2400, 5600, .35, 5), .8, 0), (_soplo(.06, 5200, 2600, .1, 6), .7, .05)), .40),
    }


# ════════════════════════════════════════════════════════════ los del partido y las animaciones (a 22050 Hz)
BAJO = 22050
JUEGO = ('latido', 'silbato', 'silbato_final', 'patada', 'red', 'palo', 'uy', 'aplauso', 'murmullo', 'tarjeta', 'flash',
         'sello', 'monedas', 'obra', 'cohete', 'fanfarria', 'papel',
         'trofeo_bronce', 'trofeo_plata', 'trofeo_oro', 'trofeo_platino')


def _onda(dur: float, f) -> list:
    """Muestras de f(segundo)."""
    return [f(i / BAJO) for i in range(int(BAJO * dur))]


def _pon(s: list, c, en: float, v: float = 1.0) -> list:
    """Suma la capa `c` en el segundo `en` (lo que se sale del final se pierde)."""
    k = int(BAJO * en)
    for i, x in enumerate(c[:len(s) - k]):
        s[k + i] += x * v
    return s


def _junta(dur: float, *capas) -> list:
    s = [0.0] * int(BAJO * dur)
    for c, v, en in capas:
        _pon(s, c, en, v)
    return s


def _cae(dur: float, hz: float, caida: float, desde: float = 0, vib: float = 0) -> list:
    """Tono que se apaga; con `desde` empieza más agudo y baja a `hz`."""
    fase = [0.0]

    def f(t):
        fase[0] += math.tau * (hz + desde * math.exp(-t * 40)) / BAJO
        return math.sin(fase[0] + vib * math.sin(t * 34 * math.tau)) * math.exp(-t * caida) * min(1, t * 700)
    return _onda(dur, f)


def _ruido(dur: float, desde: float, hasta: float, forma, semilla: int, q: float = .8) -> list:
    """Ruido por un pasabanda que va de `desde` a `hasta` Hz, con la envolvente `forma(segundo)`."""
    r, n, bajo, banda, s = random.Random(semilla), int(BAJO * dur), 0.0, 0.0, []
    for i in range(n):
        f = 2 * math.sin(math.pi * desde * (hasta / desde) ** (i / n) / BAJO)
        bajo += f * banda
        banda += f * (r.uniform(-1, 1) - bajo - q * banda)
        s.append(banda * forma(i / BAJO))
    return s


def _seco(caida: float, sube: float = 900):
    return lambda t: min(1, t * sube) * math.exp(-t * caida)


def _silbido(dur: float) -> list:
    """Silbato de árbitro: un tono agudo que la bolita hace trinar."""
    return _onda(dur, lambda t: math.sin(math.tau * 2350 * t + 5 * math.sin(math.tau * 34 * t)) * min(1, t * 60, (dur - t) * 22))


def _palmas(dur: float, gente: int, semilla: int, forma) -> list:
    """Muchas palmas sueltas, cada una un chasquido de ruido."""
    r = random.Random(semilla)
    moldes = [_ruido(.035, f, f * .8, _seco(130), semilla + i, 1.1) for i, f in enumerate((900, 1150, 1400, 1750, 2100, 2500))]
    s = [0.0] * int(BAJO * dur)
    for _ in range(gente):
        en = r.uniform(0, dur - .04)
        _pon(s, r.choice(moldes), en, r.uniform(.3, 1) * forma(en))
    return s


def _voces(dur: float, tonos: tuple, forma, semilla: int) -> list:
    """Muchas gargantas a la vez: ruido en las bandas de la voz que se mueven con `tonos` (desde, hasta)."""
    return _junta(dur, *[(_ruido(dur, a, b, forma, semilla + i, .22), v, 0)
                         for i, ((a, b), v) in enumerate(zip(tonos, (1, .8, .35)))])


def _murmullo() -> list:
    """La tribuna de lejos, 6 s que se repiten sin costura: el último medio segundo se funde sobre el primero."""
    dur, cruce, n = 6.0, int(BAJO * .6), int(BAJO * 6.0)
    largo = dur + .6
    s = [0.0] * int(BAJO * largo)
    for i, (hz, v) in enumerate(((270, 1), (520, .75), (900, .35))):
        c = _ruido(largo, hz, hz, lambda t: 1, 40 + i, .45)
        for k in range(min(len(s), len(c))):
            t = k / BAJO
            s[k] += c[k] * v * (.75 + .17 * math.sin(math.tau * (i + 1) * t / dur) + .08 * math.sin(math.tau * (7 + 2 * i) * t / dur))
    for k in range(cruce):
        u = k / cruce
        s[k] = s[k] * math.sqrt(u) + s[n + k] * math.sqrt(1 - u)
    return s[:n]


def _cohete() -> list:
    r = random.Random(9)
    sube = _ruido(.55, 700, 3600, lambda t: min(1, t * 8) * (.3 + t), 61, .25)
    silba = _onda(.55, lambda t: math.sin(math.tau * (700 * t + 1100 * t * t)) * min(1, t * 6, (.55 - t) * 14))
    chispa = _ruido(.02, 4200, 3200, _seco(220), 63, .6)
    s = _junta(1.9, (sube, .25, 0), (silba, .09, 0), (_cae(.5, 55, 8, 120), .9, .55), (_ruido(.8, 1800, 300, _seco(6), 62, 1.2), .9, .55))
    for _ in range(90):
        en = .7 + r.random() ** 1.4 * 1.1
        _pon(s, chispa, en, r.uniform(.15, .5) * (1.85 - en))
    return s


def _fanfarria() -> list:
    """Metales: tres notas que suben y un acorde largo."""
    def nota(hz, dur):
        return _onda(dur, lambda t: sum(math.sin(math.tau * hz * a * t + .03 * a * math.sin(t * 33) * min(1, t * 2)) / a
                                        for a in range(1, 7)) * min(1, t * 45, (dur - t) * 9) * (.75 + .25 * math.exp(-t * 9)))
    return _junta(2.1, (nota(392, .17), 1, 0), (nota(392, .17), .9, .2), (nota(523.25, .2), 1, .4), (nota(523.25, 1.45), .7, .62),
                  (nota(659.25, 1.45), .6, .62), (nota(783.99, 1.45), .55, .62), (_ruido(.5, 4200, 3000, _seco(7), 71), .5, .62))


# las notas del trofeo emergente, una campanita cada 85 ms
TINTIN = {'bronce': (784, 1047), 'plata': (784, 988, 1175), 'oro': (659, 880, 1109, 1319),
          'platino': (659, 831, 988, 1319, 1661)}


def _tintin(notas: tuple, cola: float = 1.1) -> list:
    def campana(hz):
        return _onda(cola, lambda t: sum(math.sin(math.tau * hz * k * t) * v * (.0004 / v) ** (t / cola)
                                         for k, v in ((1, .16), (2.01, .05), (3.98, .02))) * min(1, t / .008))
    return _junta(cola + .085 * (len(notas) - 1), *[(campana(hz), 1, i * .085) for i, hz in enumerate(notas)])


def sonidos_juego() -> dict:
    """{nombre: (muestras a 22050 Hz, nivel máximo)}."""
    moneda = lambda hz: _junta(.3, *[(_cae(.3, hz * m, c), v, 0) for m, v, c in ((1, 1, 16), (1.51, .7, 20), (2.27, .4, 28))])  # noqa: E731
    madera = _junta(.22, (_cae(.18, 150, 30, 260), 1, 0), (_ruido(.05, 2600, 1400, _seco(90), 51), .8, 0),
                    (_cae(.22, 1240, 26), .25, 0), (_cae(.2, 870, 30), .2, 0))
    silbato = _silbido(.55)
    return {
        **{f'trofeo_{m}': (_tintin(n, 1.6 if m == 'platino' else 1.1), .42) for m, n in TINTIN.items()},
        'latido': (_junta(.5, (_cae(.24, 52, 17, 30), 1, 0), (_cae(.24, 46, 19, 24), .7, .19)), .55),
        'silbato': (silbato, .30),
        'silbato_final': (_junta(1.75, (_silbido(.28), 1, 0), (_silbido(.28), 1, .38), (_silbido(.95), 1, .78)), .32),
        'patada': (_junta(.18, (_cae(.18, 70, 26, 190), 1, 0), (_ruido(.05, 2200, 900, _seco(80), 21), .7, 0)), .55),
        'red': (_junta(.55, (_ruido(.55, 3800, 1600, lambda t: min(1, t * 90) * math.exp(-t * 7) * (.6 + .4 * abs(math.sin(t * 90))), 22, .9), 1, 0),
                       (_cae(.12, 90, 30, 60), .35, 0)), .42),
        'palo': (_junta(.9, (_cae(.9, 612, 6), 1, 0), (_cae(.9, 1490, 7), .6, 0), (_cae(.7, 2710, 10), .4, 0),
                        (_ruido(.03, 3000, 2000, _seco(150), 23), 1.4, 0)), .42),
        'uy': (_voces(1.3, ((640, 270), (1150, 620), (2500, 1900)), lambda t: min(1, t * 7) * math.exp(-max(0, t - .3) * 3.6), 30), .42),
        'aplauso': (_palmas(2.1, 420, 80, lambda t: min(1, .25 + t * 3, (2.1 - t) * 1.3)), .45),
        'murmullo': (_murmullo(), .45),
        'tarjeta': (_junta(.5, (_ruido(.09, 1500, 4200, lambda t: min(1, t * 30, (.09 - t) * 60), 24), .5, 0),
                           (_silbido(.34), .8, .1)), .30),
        'flash': (_junta(.45, (_ruido(.03, 4500, 3000, _seco(180), 25), 1, 0), (_ruido(.04, 2600, 1800, _seco(120), 26), .7, .06),
                         (_onda(.36, lambda t: math.sin(math.tau * (2400 * t + 3200 * t * t)) * min(1, t * 40) * math.exp(-t * 9)), .14, .08)), .40),
        'sello': (_junta(.3, (_cae(.3, 62, 17, 110), 1, 0), (_ruido(.07, 900, 400, _seco(55), 27, 1.2), .9, 0),
                         (_ruido(.12, 3200, 2400, _seco(30), 28), .25, .02)), .55),
        'monedas': (_junta(.85, *[(moneda(hz), v, en) for hz, v, en in
                                  ((2090, .8, 0), (2630, 1, .08), (2350, .7, .17), (3140, .9, .24), (2790, .8, .36), (3520, .6, .5))]), .35),
        'obra': (_junta(1.05, (madera, 1, 0), (madera, .8, .36), (madera, 1, .72)), .48),
        'cohete': (_cohete(), .48),
        'fanfarria': (_fanfarria(), .42),
        'papel': (_junta(.34, (_ruido(.3, 1800, 4200, lambda t: min(1, t * 25, (.3 - t) * 9) * (.55 + .45 * abs(math.sin(t * 71))), 29), 1, 0),
                         (_ruido(.1, 4200, 2500, _seco(30, 200), 31), .8, .22)), .30),
    }


def guardar(nombre: str, s: list, nivel: float, hz: int = HZ) -> None:
    k = nivel / max(abs(x) for x in s)
    if hz == HZ:                                   # los de los menús
        fin = min(len(s), 200)
        s = [x * min(1, (len(s) - i) / fin) for i, x in enumerate(s)]
    elif nombre != 'murmullo':                     # el de fondo se repite: ya cierra consigo mismo
        fin = hz // 220
        s = [x * min(1, i / 8, (len(s) - 1 - i) / fin) for i, x in enumerate(s)]      # empieza y termina en cero: sin chasquido
    with wave.open(str(SALIDA / f'{nombre}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(hz)
        w.writeframes(b''.join(struct.pack('<h', int(x * k * 32767)) for x in s))
    print(f"{nombre}: {len(s) / hz * 1000:.0f} ms")


if __name__ == '__main__':
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, (s, nivel) in sonidos().items():
        guardar(nombre, s, nivel)
    for nombre, (s, nivel) in sonidos_juego().items():
        guardar(nombre, s, nivel, BAJO)
