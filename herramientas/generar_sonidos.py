# -*- coding: utf-8 -*-
"""Genera los efectos de los menús (alpha_football/assets/sonidos/*.wav). Son propios: ruido y ondas, sin muestras.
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


if __name__ == '__main__':
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, (s, nivel) in sonidos().items():
        k = nivel / max(abs(x) for x in s)
        fin = min(len(s), 200)
        s = [x * k * min(1, (len(s) - i) / fin) for i, x in enumerate(s)]       # termina en cero: sin chasquido
        with wave.open(str(SALIDA / f'{nombre}.wav'), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ)
            w.writeframes(b''.join(struct.pack('<h', int(x * 32767)) for x in s))
        print(f"{nombre}: {len(s) / HZ * 1000:.0f} ms")
