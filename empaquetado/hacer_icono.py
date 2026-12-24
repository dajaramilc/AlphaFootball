# -*- coding: utf-8 -*-
"""Genera el icono provisional (escudo «AF» rojo, negro y blanco): icono.png (256) e icono.ico.
Solo hace falta correrlo si se cambia el dibujo (necesita Pillow): python empaquetado/hacer_icono.py"""
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
E = 4                       # se dibuja 4 veces más grande y se reduce (bordes suaves)
ROJO, NEGRO, BLANCO = (214, 25, 38, 255), (14, 14, 16, 255), (255, 255, 255, 255)

# Coordenadas sobre un lienzo de 256×256
ESCUDO = [(24, 14), (232, 14), (232, 132), (214, 184), (176, 222), (128, 248), (80, 222), (42, 184), (24, 132)]
LETRA_A = [(42, 180), (74, 66), (108, 66), (140, 180), (112, 180), (106, 156), (76, 156), (70, 180)]
HUECO_A = [(82, 132), (91, 94), (100, 132)]
LETRA_F = [(148, 66), (214, 66), (214, 92), (176, 92), (176, 112), (206, 112), (206, 137), (176, 137),
           (176, 180), (148, 180)]


def _escalar(puntos, factor=1.0):
    return [((128 + (x - 128) * factor) * E, (128 + (y - 128) * factor) * E) for x, y in puntos]


def dibujar() -> Image.Image:
    img = Image.new('RGBA', (256 * E, 256 * E), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon(_escalar(ESCUDO), fill=NEGRO)
    d.polygon(_escalar(ESCUDO, 0.93), fill=BLANCO)
    d.polygon(_escalar(ESCUDO, 0.86), fill=ROJO)
    d.polygon(_escalar(LETRA_A), fill=BLANCO)
    d.polygon(_escalar(HUECO_A), fill=ROJO)
    d.polygon(_escalar(LETRA_F), fill=BLANCO)
    return img.resize((256, 256), Image.LANCZOS)


if __name__ == '__main__':
    icono = dibujar()
    icono.save(AQUI / 'icono.png')
    icono.save(AQUI / 'icono.ico', sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    print("Icono generado en", AQUI)
