# -*- coding: utf-8 -*-
"""
Corre la batería completa, varias pruebas a la vez.   python tests/correr.py [-j 8] [palabra ...]

Empieza por las más largas (recuerda lo que tardó cada una). Una línea al principio de la prueba cambia el trato:
    # partes: 4      la reparte en 4 procesos: cada uno corre unas funciones test_; las que usan mis_partes()
                     (arranque.py) las corren todos, cada cual con su porción
    # a solas        mide tiempos o toca un archivo que otras leen: va al final, sin nadie al lado
La que falle con otras al lado se repite a solas, y se dice. Cada una tiene su carpeta temporal, que se borra al
terminar. Registros y tiempos, en .pruebas/.
"""
import argparse
import ast
import gc
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import types
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / '.pruebas'
TIEMPOS = SALIDA / 'tiempos.json'
TOPE = 1500


def trato(ruta: Path) -> tuple:
    """(partes, a solas) según las primeras líneas de la prueba."""
    cabeza = ruta.read_text(encoding='utf-8')[:3000]
    partes = re.search(r'^# partes: (\d+)', cabeza, re.M)
    sola = bool(re.search(r'^# a solas', cabeza, re.M))
    return max(1, int(partes[1])) if partes and not sola else 1, sola


def _nombres(f: ast.AST) -> set:
    return {x.id if isinstance(x, ast.Name) else x.attr for x in ast.walk(f) if isinstance(x, (ast.Name, ast.Attribute))}


def porcion(ruta: str) -> None:
    """Corre una prueba como si se hubiera abierto a mano, pero con las funciones que le tocan a este proceso (PARTE)."""
    k, n = (int(x) for x in os.environ['PARTE'].split('/'))
    gc.set_threshold(100_000, 20, 100)       # el recolector de Python se llevaba hasta el 40 % al cargar ligas
    arbol = ast.parse(Path(ruta).read_text(encoding='utf-8'), ruta)
    pruebas = [f for f in arbol.body if isinstance(f, ast.FunctionDef) and f.name.startswith('test_')]
    reparten = {f.name for f in pruebas if 'mis_partes' in _nombres(f)}
    enteras = [f for f in pruebas if f.name not in reparten]
    nombres = {f.name for f in enteras}
    if n > 1:                                # si partirla le quitara comprobaciones, mejor que falle y se sepa
        usadas = set().union(*(_nombres(f) for f in arbol.body if isinstance(f, (ast.FunctionDef, ast.ClassDef))))
        fuera = set().union(*(_nombres(f) for f in arbol.body if f not in pruebas))
        if nombres & usadas or 'mis_partes' in fuera or any(
                isinstance(x, ast.alias) and x.name == 'mis_partes' and x.asname for x in ast.walk(arbol)):
            sys.exit(f'No se puede partir: {sorted(nombres & usadas)} se llaman desde otra función, o mis_partes va fuera de un test_')
    for i, f in enumerate(enteras):
        if i % n != k:
            f.body = [ast.copy_location(ast.Pass(), f)]
    modulo = types.ModuleType('__main__')
    modulo.__file__ = ruta
    sys.modules['__main__'], sys.argv, sys.path[0] = modulo, [ruta], os.path.dirname(ruta)
    exec(compile(arbol, ruta, 'exec'), modulo.__dict__)


def correr(caso: tuple) -> tuple:
    ruta, k, n, sola = caso
    nombre = ruta.stem + (f'@{k + 1}' if n > 1 else '')
    entorno = {**os.environ, 'SDL_VIDEODRIVER': 'dummy', 'SDL_AUDIODRIVER': 'dummy', 'PYTHONDONTWRITEBYTECODE': '1',
               'PYTHONIOENCODING': 'utf-8', 'PARTE': f'{k}/{n}'}
    a = time.time()
    orden = [sys.executable, str(ruta)] if sola else [sys.executable, __file__, '--porcion', str(ruta)]
    with tempfile.TemporaryDirectory(prefix='prueba_', ignore_cleanup_errors=True) as tmp, open(SALIDA / f'{nombre}.txt', 'w', encoding='utf-8') as f:
        try:
            codigo = subprocess.run(orden, cwd=RAIZ, env={**entorno, 'TMPDIR': tmp, 'TEMP': tmp, 'TMP': tmp}, stdout=f,
                                    stderr=subprocess.STDOUT, timeout=TOPE).returncode
        except subprocess.TimeoutExpired:
            codigo = -1
    return nombre, codigo, round(time.time() - a, 1)


def procesos() -> int:
    """Deja dos hilos libres y cuenta 700 MB por prueba."""
    libres = (os.cpu_count() or 4) - 2
    try:
        memoria = re.search(r'MemAvailable:\s+(\d+)', Path('/proc/meminfo').read_text())
        libres = min(libres, int(memoria[1]) // 700_000)
    except (OSError, TypeError):
        libres = min(libres, 4)
    return max(1, min(8, libres))


def main() -> int:
    p = argparse.ArgumentParser(description='Corre las pruebas del juego')
    p.add_argument('palabras', nargs='*')
    p.add_argument('-j', type=int, default=0)
    a = p.parse_args()
    SALIDA.mkdir(exist_ok=True)
    if hasattr(os, 'nice'):
        os.nice(10)                          # que no le quite el paso al juego abierto ni a lo demás
    try:
        antes = json.loads(TIEMPOS.read_text())
    except (OSError, ValueError):
        antes = {}
    juntas, solas = [], []
    for ruta in sorted((RAIZ / 'tests').glob('test_*.py')):
        if a.palabras and not any(x in ruta.stem for x in a.palabras):
            continue
        n, sola = trato(ruta)
        (solas if sola else juntas).extend((ruta, k, n, sola) for k in range(n))
    if not juntas and not solas:
        print('Ninguna prueba se llama así')
        return 1
    juntas.sort(key=lambda c: -antes.get(c[0].stem + (f'@{c[1] + 1}' if c[2] > 1 else ''), 30))
    j, inicio, hechas, malas = a.j or procesos(), time.time(), {}, []
    print(f'{len(juntas)} juntas de a {j} y {len(solas)} a solas', flush=True)

    def anota(caso, r, sola):
        nombre, codigo, seg = r
        hechas[nombre] = seg
        TIEMPOS.write_text(json.dumps({**antes, **hechas}, indent=0, sort_keys=True))
        if codigo:
            print(f'FALLA {nombre} ({codigo}) {seg} s{" a solas" if sola else ""}', flush=True)
            malas.append((caso, sola))
    with ThreadPoolExecutor(j) as grupo:
        for caso, r in zip(juntas, grupo.map(correr, juntas)):
            anota(caso, r, False)
    for caso in solas:
        anota(caso, correr(caso), True)
    rotas = []
    for caso, sola in malas:
        nombre = caso[0].stem + (f'@{caso[1] + 1}' if caso[2] > 1 else '')
        if sola:                             # ya corrió sin nadie al lado: no hay excusa que probar
            rotas.append(nombre)
            continue
        os.replace(SALIDA / f'{nombre}.txt', SALIDA / f'{nombre}.falla.txt')
        r = correr(caso)
        print(f'  {nombre}, otra vez a solas: {"falla" if r[1] else f"pasa (lo primero, en .pruebas/{nombre}.falla.txt)"}', flush=True)
        if r[1]:
            rotas.append(r[0])
    total = len(juntas) + len(solas)
    print(f'{total - len(rotas)} de {total} pasan, en {(time.time() - inicio) / 60:.1f} min' + (f'. ROTAS: {", ".join(rotas)}' if rotas else ''))
    return 1 if rotas else 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--porcion']:
        porcion(sys.argv[2])
    else:
        sys.exit(main())
