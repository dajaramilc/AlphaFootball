# -*- coding: utf-8 -*-
"""Escudos con forma propia: todos los clubes tienen ficha, no se repiten en su liga, se cachean y son rápidos."""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

from alpha_football.data.escudos_clubes import ALIAS, ESCUDOS                          # noqa: E402
from alpha_football.data.procedencia_clubes import BANCO, LIGAS                        # noqa: E402
from alpha_football.ui import escudos, figuras_tinta as F                              # noqa: E402
from alpha_football.ui import manga as M                                               # noqa: E402

ligas = dict(LIGAS, banco=BANCO)

faltan = [n for clubes in ligas.values() for n in clubes if n not in ESCUDOS]
assert not faltan, f"sin ficha: {faltan}"
assert not [n for n in ESCUDOS if not any(n in c for c in ligas.values())], "fichas de clubes que no existen"
assert all(v in ESCUDOS for v in ALIAS.values())
for nombre, (silueta, division, motivo, *detalles) in ESCUDOS.items():
    assert silueta in escudos.SILUETAS, (nombre, silueta)
    assert division in escudos.DIVISIONES, (nombre, division)
    assert motivo in ('ninguno', 'iniciales') or motivo in escudos.MOTIVOS, (nombre, motivo)
    for d in (detalles[0].split() if detalles else []):
        assert d in ('corona', 'aureola', 'borde', 'disco', 'inv') or d.startswith('estrellas'), (nombre, d)
print(f"OK: {len(ESCUDOS)} fichas, {len(escudos.SILUETAS)} siluetas, {len(escudos.MOTIVOS)} motivos")

for motivo in escudos.MOTIVOS:                       # todos se dibujan
    escudos._dibujar(('clasico', 'liso', motivo, ''), (200, 0, 0), (255, 255, 255), 'AB', 110)

# ninguna pareja de la misma liga es idéntica, ni con los mismos colores
for alto in (32, 24):
    for liga, clubes in ligas.items():
        for colores in ({}, {'uno': (200, 0, 0), 'dos': (255, 255, 255)}):
            if alto == 24 and colores:
                continue
            vistos = {}
            for n in clubes:
                px = pygame.image.tobytes(escudos.insignia(n, alto, **colores), 'RGBA')
                assert px not in vistos, f"{liga} a {alto} px{' sin colores' if colores else ''}: {n} = {vistos[px]}"
                vistos[px] = n
print("OK: no hay escudos repetidos en ninguna liga")

# sin letras (el partido y las láminas): ni una inicial, y en la misma liga nadie se confunde
for liga, clubes in ligas.items():
    vistos = {}
    for n in clubes:
        silueta, division, motivo, detalles = escudos.ficha_sin_letras(n)
        assert motivo != 'iniciales' and (motivo == 'ninguno' or motivo in escudos.MOTIVOS), (n, motivo)
        assert motivo != 'ninguno' or division != 'liso', f"{n} se ve vacío sin sus letras"
        assert (silueta, division, detalles) == (escudos.ficha(n)[0], escudos.ficha(n)[1], escudos.ficha(n)[3]), n
        px = pygame.image.tobytes(escudos.insignia(n, 32, letras=False), 'RGBA')
        assert px not in vistos, f"{liga} sin letras: {n} = {vistos[px]}"
        vistos[px] = n
for i in range(300):
    assert escudos.ficha_sin_letras(f"Club Inventado {i}")[2] != 'iniciales'
print("OK: sin letras")

# club nuevo o renombrado: estable por su nombre, también con colores del editor
nuevo = {'nombre': 'Atlético Empanada', 'identidad': {'principal': '#00AA00'}}
assert escudos.ficha(nuevo) == escudos.ficha('atletico empanada')
assert escudos.ficha('Gordona') == escudos.ficha('Girona Sorpresa')
a = pygame.image.tobytes(escudos.insignia(nuevo, 64), 'RGBA')
b = pygame.image.tobytes(escudos.insignia('Atlético Empanada', 64, (0, 0, 200), (255, 255, 255)), 'RGBA')
assert a != b, "los colores editados no llegan al escudo"
assert escudos.insignia(nuevo, 64) is escudos.insignia(nuevo, 64), "no se cachea"
assert escudos.insignia(nuevo, 110).get_size() == (95, 110)
print("OK: clubes nuevos, colores y caché")

# visible sobre blanco y sobre negro, y las dos puertas de entrada dibujan
for fondo in (M.PAPEL, M.TINTA):
    s = pygame.Surface((200, 200))
    s.fill(fondo)
    M.insignia(s, 'Botaagua', (100, 100), 64)
    distintos = sum(s.get_at((x, y))[:3] != fondo for x in range(60, 140) for y in range(60, 140))
    assert distintos > 800, (fondo, distintos)
c = F.Lienzo((300, 300), (1, 0, 0, 1, 0, 0))
F.escudo(c, 150, 150, 120, (200, 0, 0), (255, 255, 255), 'AB', 'Boca Grande')
F.escudo(c, 150, 150, 120, (200, 0, 0), (255, 255, 255), 'AB')
assert c.s.get_bounding_rect().w > 60
print("OK: M.insignia y figuras_tinta.escudo")

escudos._CACHE.clear()
t = time.perf_counter()
for n in ESCUDOS:
    escudos.insignia(n, 32)
primera = (time.perf_counter() - t) / len(ESCUDOS) * 1000
t = time.perf_counter()
for _ in range(20):
    for n in list(ESCUDOS)[:12]:
        escudos.insignia(n, 32)
cacheado = (time.perf_counter() - t) / 240 * 1000
assert primera < 8, f"dibujar tarda {primera:.2f} ms"
assert cacheado < .2, f"de caché tarda {cacheado:.3f} ms"
print(f"OK: {primera:.2f} ms al dibujar, {cacheado:.3f} ms de caché")
