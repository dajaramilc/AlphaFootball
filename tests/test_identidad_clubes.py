# -*- coding: utf-8 -*-
"""Identidad de los clubes (colores y dorsales) y regiones de patrocinio. Guion suelto."""
import json
import os
import random
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
os.chdir(os.path.join(os.path.dirname(__file__), '..'))

from alpha_football import identidad as I                        # noqa: E402
from alpha_football import patrocinios as P                      # noqa: E402
from alpha_football.data.identidad_clubes import FICHAS          # noqa: E402
from alpha_football.data.patrocinadores import ALCOHOL, MARCAS, PATROCINIOS_REALES   # noqa: E402
from alpha_football.models import Equipo, Jugador                # noqa: E402

with open('alpha_football_edited_db.json', encoding='utf-8') as f:
    DB = json.load(f)
CLUBES = [c for k, v in DB.items() if k != '_ligas' for c in v]


def _color_ok(c):
    return len(c) == 3 and all(0 <= x <= 255 for x in c)


def test_todos_con_ficha_y_colores():
    nombres = [c['nombre'] for c in CLUBES] + list(PATROCINIOS_REALES)
    faltan = [n for n in nombres if I._plano(n) not in I._POR_PLANO]
    assert not faltan, faltan
    for n in FICHAS:
        f = I.de(n)
        assert all(_color_ok(f[k]) for k in I.CAMPOS_COLOR), n
        assert f['diseno'] in I.DISENOS and 1 < f['dorsal'] <= 99, n
        assert I.contraste(I.sobre_blanco(f['principal']), (255, 255, 255)) >= I.CONTRASTE_MINIMO, n
        assert I.contraste(I.color_marcador(f), I.FONDO_OSCURO) >= I.CONTRASTE_MINIMO, n
    print(f"  fichas y colores: OK ({len(FICHAS)})")


def test_renombrado_editado_y_nuevo():
    base = I.de('FC Farcelona')
    assert I.de(Equipo('Otro Nombre', 'x', 3, 'cruyffismo', 0, nombre_original='FC Farcelona')) == base
    assert I.de('Real Madriz') == I.de('Real Vadrid')
    propio = I.de({'nombre': 'FC Farcelona', 'identidad': {'principal': '#00FF00', 'dorsal': 7, 'medias': 'mal'}})
    assert propio['principal'] == (0, 255, 0) and propio['dorsal'] == 7 and propio['medias'] == base['medias']
    nuevo = I.de('Atlético Inventado')
    assert nuevo == I.de('Atlético Inventado') and I.contraste(nuevo['principal'], nuevo['secundario']) >= 3
    viejo = Equipo.from_dict({'nombre': 'Boca Grande'})
    assert viejo.identidad == {} and viejo.nombre_original == ''
    con = Equipo.from_dict(dict(viejo.to_dict(), identidad={'principal': '#FF0000'}))
    assert I.de(con)['principal'] == (255, 0, 0)
    print("  renombrado, editado y nuevo: OK")


def test_dorsales_unicos_y_estables():
    for c in CLUBES:
        eq = Equipo.from_dict(c)
        d = I.dorsales(eq)
        nums = [j.dorsal for j in eq.jugadores]
        assert len(set(nums)) == len(nums) and all(1 <= n <= 99 for n in nums), (eq.nombre, nums)
        figura = min((j for j in eq.jugadores if j.posicion != 'POR'), key=lambda j: (-j.overall, j.id))
        assert figura.dorsal == I.de(eq)['dorsal'], eq.nombre
        porteros = [j for j in eq.jugadores if j.posicion == 'POR']
        assert not porteros or 1 in [j.dorsal for j in porteros], eq.nombre
        assert all(j.dorsal != 1 for j in eq.jugadores if j.posicion != 'POR'), eq.nombre
        cargado = Equipo.from_dict(json.loads(json.dumps(eq.to_dict())))
        assert I.dorsales(cargado) == d, eq.nombre
    # un fichaje (con el número de la figura en su club anterior) no mueve a nadie
    eq, otro = Equipo.from_dict(CLUBES[0]), Equipo.from_dict(CLUBES[1])
    antes = dict(I.dorsales(eq))
    I.dorsales(otro)
    crack = next(j for j in otro.jugadores if j.dorsal == I.de(otro)['dorsal'])
    crack.id, crack.dorsal = 999999, I.de(eq)['dorsal']
    eq.jugadores.append(crack)
    random.Random(1).shuffle(eq.jugadores)
    despues = I.dorsales(eq)
    assert all(despues[i] == n for i, n in antes.items())
    assert crack.dorsal != I.de(eq)['dorsal'] and crack.dorsal_club == eq.nombre
    suelto = Jugador('A', 'B', 'DEF', 50, 50, 50, 50, 50, id=999998, dorsal=88, dorsal_club='Otro')
    eq.jugadores.append(suelto)
    assert I.dorsales(eq)[999998] == 88
    print("  dorsales únicos y estables: OK")


def test_visitante_se_distingue():
    nombres = list(FICHAS)
    peor = 999
    for a in nombres:
        fa = I.de(a)
        for b in nombres:
            d = I.distancia(I.color_marcador(fa), I.color_marcador(I.alterna(fa, I.de(b))))
            peor = min(peor, d)
    assert peor >= I.DISTANCIA_MINIMA, peor
    print(f"  visitante distinto en {len(nombres) ** 2} cruces (mínimo {peor:.0f}): OK")


def test_regiones_de_patrocinio():
    marcas = {m[0]: m for m in MARCAS}
    assert len(marcas) == len(MARCAS)
    for region in ('europa', 'sudamerica') + P.REGIONES_PROPIAS:
        ms = P.marcas_de_region(region)
        assert len({m[1] for m in ms}) >= 4, region
        propias = {m[3] for m in ms} - {'global'}
        esperadas = {region, 'europa'} if region in P.REGIONES_CON_EUROPA else {region}
        assert propias <= esperadas and region in propias, (region, propias)
        assert P.region_de_liga(region) == region or region in ('europa', 'sudamerica')
    assert not any(m[1] == 'apuestas' or m[0] in ALCOHOL for m in P.marcas_de_region('arabia'))
    assert P.region_de_liga('premier') == 'europa' and P.region_de_liga('brasil') == 'sudamerica'
    bloques = {'alemania': 'Bayerna de Munich Berlina Rellena', 'francia': 'Paris Saint-Gayman So Show',
               'arabia': 'Al-Hilo Al-Colegio', 'mls': 'Inter Mi Ami Colón Perdido'}
    orden = list(PATROCINIOS_REALES)
    for region, extremos in bloques.items():
        ini = next(i for i, n in enumerate(orden) if extremos.startswith(n))
        fin = next(i for i, n in enumerate(orden) if extremos.endswith(n) and i > ini)
        validas = {m[0] for m in P.marcas_de_region(region)}
        for club in orden[ini:fin + 1]:
            for marca in PATROCINIOS_REALES[club].values():
                assert marca is None or marca in validas, (club, marca, region)
    assert len(orden) - orden.index('Bayerna de Munich') == 72 + 3   # los 3 alias de LaLiga van al final
    print("  regiones de patrocinio: OK")


if __name__ == '__main__':
    for t in (test_todos_con_ficha_y_colores, test_renombrado_editado_y_nuevo, test_dorsales_unicos_y_estables,
              test_visitante_se_distingue, test_regiones_de_patrocinio):
        t()
    print("TODO OK")
