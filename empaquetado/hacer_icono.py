# -*- coding: utf-8 -*-
"""Genera el icono del juego (el balón de impacto del logo sobre tinta): icono.png (256), icono.ico e icono.icns (Mac).
Solo hace falta correrlo si se cambia el dibujo (necesita Pillow): python empaquetado/hacer_icono.py"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

AQUI = Path(__file__).resolve().parent
E = 4                       # se dibuja 4 veces más grande y se reduce (bordes suaves)
ROJO, TINTA, PAPEL = (214, 0, 43, 255), (14, 14, 16, 255), (255, 255, 255, 255)

# El símbolo del logo, sobre un lienzo de 200×200 (las mismas formas que ui/manga.py)
PUNTAS = [(35, 162), (65, 145), (12, 133), (52, 111), (10, 100), (52, 89), (12, 67), (65, 55), (35, 38)]
HEXAGONO = [(140, 129), (118, 129), (105, 109), (63, 100), (105, 91), (118, 71), (140, 71)]


def _arco(desde: float, hasta: float, pasos: int = 60) -> list:
    """Puntos del borde del balón (centro 100,100 y radio 76) entre dos ángulos en grados."""
    return [(100 + 76 * math.cos(math.radians(desde + (hasta - desde) * i / pasos)),
             100 + 76 * math.sin(math.radians(desde + (hasta - desde) * i / pasos))) for i in range(pasos + 1)]


def dibujar(lado: int = 256) -> Image.Image:
    n = lado * E
    img = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, n - 1, n - 1), radius=int(n * .2), fill=TINTA)
    k = n * .92 / 200                       # el símbolo ocupa casi todo: se tiene que leer a 16 px
    dx, dy = n / 2 - 93 * k, n / 2 - 100 * k    # 93: centro real del dibujo, contando las puntas

    def poner(puntos, color):
        d.polygon([(dx + x * k, dy + y * k) for x, y in puntos], fill=color)
    a1 = math.degrees(math.acos((136 - 100) / 76))
    a2 = math.degrees(math.acos((147 - 100) / 76))
    poner(_arco(-90, 90) + PUNTAS, ROJO)
    poner(_arco(-a1, -a2, 8) + [(151, 75), (164, 100), (151, 125)] + _arco(a2, a1, 8) + HEXAGONO, PAPEL)
    return img.resize((lado, lado), Image.LANCZOS)


if __name__ == '__main__':
    dibujar().save(AQUI / 'icono.png')
    dibujar().save(AQUI / 'icono.ico', sizes=[(t, t) for t in (16, 24, 32, 48, 64, 128, 256)])
    dibujar(1024).save(AQUI / 'icono.icns')
    print("Icono generado en", AQUI)
