# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL ASPECTO DE CADA JUGADOR
Decide qué cara lleva cada uno; dibujarla es cosa de ui/personajes.py.

- Con ficha (data/aspectos.py, los que pasan de 75 de media): manda la ficha, aunque luego baje de 75.
- Sin ficha: una de las GENERICAS, siempre la misma para esa persona. Pesan más las que encajan con su nacionalidad,
  pero en todo país puede salir cualquiera.

- de(jugador, n): los rasgos. `n` pasa a la siguiente genérica; con ficha no cambia nada.
- origen(jugador, n): de dónde salió la cara: 'ficha:<nombre real>:<confianza>' o 'generico:<número>'. Es para revisar
  los datos: no se muestra en el juego.
"""
from __future__ import annotations

import re
import unicodedata
import zlib
from functools import lru_cache
from typing import Any, Optional

VOCABULARIO = {
    'piel': tuple(range(8)),
    'pelo': ('calvo', 'rapado', 'degradado', 'corto', 'ondulado', 'lado', 'puntas', 'copete', 'flequillo', 'flequillo_recto', 'entradas',
             'rizos_cortos', 'rizos', 'afro', 'trenzas', 'rastas', 'melena', 'melena_rizada', 'coleta', 'mono', 'mohicano', 'media_melena'),
    'color': ('negro', 'castano', 'castano_claro', 'rubio', 'pelirrojo', 'platino', 'cano'),
    'barba': ('no', 'dias', 'corta', 'cerrada', 'larga', 'chivera', 'bigote', 'candado'),
    'cejas': ('finas', 'normales', 'tupidas'),
    'cara': ('fina', 'normal', 'ancha', 'alargada'),
    'nariz': ('fina', 'normal', 'ancha', 'larga'),
    'cuerpo': ('delgado', 'normal', 'fuerte'),
    'talla': ('baja', 'media', 'alta'),
}
EXTRAS = ('vincha', 'pecas', 'tatuajes_brazos', 'tatuajes_cuello', 'aretes', 'mascara', 'casco', 'gafas')
CONFIANZAS = ('alta', 'media', 'baja')
BOCAS = ('seria', 'dientes', 'sonrisa')

# Set genérico: zonas|piel|pelo|color|barba|cejas|cara|nariz|cuerpo|talla|extras
# Zonas donde pesa más: n norte y este de Europa, m Mediterráneo, l Latinoamérica, a África y Caribe, r árabe, o Asia oriental
_GENERICAS = """
n|0|corto|rubio|no|finas|normal|fina|normal|alta|-
n|0|lado|castano_claro|dias|normales|fina|normal|delgado|alta|-
n|1|degradado|castano|corta|normales|ancha|normal|fuerte|alta|-
n|0|flequillo|pelirrojo|no|finas|fina|fina|delgado|media|pecas
n|1|rapado|rubio|dias|finas|ancha|ancha|fuerte|alta|-
n|0|mono|rubio|cerrada|normales|normal|normal|fuerte|alta|-
n|1|entradas|castano_claro|dias|finas|alargada|larga|normal|alta|-
n|0|copete|rubio|no|normales|alargada|fina|delgado|alta|-
nm|1|flequillo_recto|castano|no|normales|normal|normal|delgado|media|-
nm|1|calvo|castano|cerrada|normales|normal|normal|fuerte|alta|-
nml|1|lado|cano|corta|normales|alargada|normal|normal|media|-
m|2|ondulado|castano|dias|normales|fina|larga|normal|media|-
m|1|copete|negro|corta|tupidas|normal|normal|normal|media|-
m|2|melena|castano|cerrada|normales|alargada|larga|normal|alta|vincha
ml|2|media_melena|castano|dias|normales|normal|normal|delgado|media|-
ml|2|puntas|negro|no|normales|fina|normal|delgado|baja|-
ml|2|entradas|negro|cerrada|tupidas|ancha|ancha|fuerte|media|-
ml|3|corto|negro|bigote|tupidas|normal|normal|normal|media|-
l|3|mohicano|negro|chivera|normales|fina|normal|delgado|media|aretes
l|4|degradado|negro|no|normales|normal|ancha|normal|media|-
l|3|flequillo|negro|no|normales|ancha|normal|normal|baja|-
l|3|coleta|negro|candado|normales|normal|larga|normal|media|-
l|4|rizos_cortos|platino|no|normales|fina|normal|delgado|media|aretes
la|5|trenzas|negro|chivera|normales|normal|ancha|normal|media|-
la|5|rizos|negro|dias|normales|fina|ancha|delgado|media|-
la|6|degradado|negro|candado|normales|ancha|ancha|fuerte|alta|-
a|7|rapado|negro|no|normales|normal|ancha|fuerte|alta|-
a|6|afro|negro|no|normales|fina|ancha|delgado|alta|-
a|7|rastas|negro|corta|normales|alargada|ancha|fuerte|alta|-
a|6|rizos_cortos|negro|corta|tupidas|normal|normal|normal|alta|-
a|7|calvo|negro|corta|normales|ancha|ancha|fuerte|alta|-
a|6|mohicano|rubio|no|finas|normal|ancha|normal|media|-
r|3|degradado|negro|cerrada|tupidas|normal|larga|normal|media|-
r|4|rizos_cortos|negro|dias|tupidas|alargada|normal|delgado|media|-
r|3|lado|negro|larga|tupidas|ancha|larga|fuerte|alta|-
rm|2|melena_rizada|negro|corta|normales|fina|normal|delgado|media|-
o|1|flequillo|negro|no|finas|normal|normal|delgado|media|-
o|2|puntas|castano|no|normales|ancha|normal|normal|media|-
o|1|lado|negro|no|normales|fina|fina|normal|media|-
o|2|corto|negro|bigote|finas|ancha|ancha|normal|media|-
""".strip().splitlines()

ZONAS = {
    'n': "Alemania, Austria, Bélgica, Bielorrusia, Dinamarca, Escocia, Eslovaquia, Eslovenia, Estonia, Finlandia, Gales, Hungría, Inglaterra, "
         "Irlanda, Irlanda del Norte, Islandia, Letonia, Lituania, Luxemburgo, Noruega, Países Bajos, Polonia, Rep. Checa, República Checa, "
         "Rusia, Suecia, Suiza, Ucrania, Canadá, Estados Unidos, Australia, Nueva Zelanda",
    'm': "Albania, Bosnia, Bulgaria, Chipre, Croacia, España, Francia, Georgia, Grecia, Israel, Italia, Kosovo, Macedonia del Norte, "
         "Montenegro, Portugal, Rumanía, Serbia, Turquía, Armenia, Argentina, Uruguay",
    'l': "Argentina, Bolivia, Brasil, Chile, Colombia, Costa Rica, Ecuador, El Salvador, Guatemala, Honduras, México, Nicaragua, Panamá, "
         "Paraguay, Perú, Uruguay, Venezuela, Filipinas, Indonesia",
    'a': "Angola, Benín, Burkina Faso, Burundi, Cabo Verde, Camerún, Comoras, Congo, Costa de Marfil, Curazao, Gabón, Gambia, Ghana, Guinea, "
         "Guinea-Bisáu, Guinea Ecuatorial, Haití, Jamaica, Kenia, Liberia, Madagascar, Mali, Malí, Mauritania, Mozambique, Nigeria, RD Congo, "
         "República Centroafricana, República Dominicana, Senegal, Sierra Leona, Sudáfrica, Surinam, Togo, Trinidad y Tobago, Uganda, Zambia, "
         "Zimbabue, Brasil, Colombia, Ecuador, Francia, Inglaterra, Países Bajos, Panamá, Portugal, Bélgica, Estados Unidos",
    'r': "Arabia Saudita, Argelia, Baréin, Catar, Egipto, Emiratos Árabes Unidos, Irak, Irán, Jordania, Kuwait, Líbano, Libia, Marruecos, "
         "Omán, Palestina, Siria, Túnez, Yemen, Uzbekistán",
    'o': "China, Corea del Norte, Corea del Sur, Japón, Mongolia, Tailandia, Vietnam",
}
PESO_ZONA = 5                                   # cuánto más probable es una genérica que encaja


def normal(nombre: Any) -> str:
    """El nombre sin tildes, espacios ni signos: la llave de FICHAS."""
    t = unicodedata.normalize('NFD', str(nombre or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', t)


def _hash(x: Any) -> int:
    return zlib.crc32(str(x).encode('utf8'))


def leer_extras(t: str) -> tuple:
    return tuple(x.strip() for x in t.split(',') if x.strip() not in ('', '-'))


def _generica(linea: str) -> tuple:
    zonas, *campos, extras = linea.split('|')
    r = dict(zip(VOCABULARIO, campos), extras=leer_extras(extras))
    r['piel'] = int(r['piel'])
    return zonas, r


GENERICAS = [_generica(x) for x in _GENERICAS]
_PAISES: dict = {}
for _z, _t in ZONAS.items():
    for _p in _t.split(', '):
        _PAISES[normal(_p)] = _PAISES.get(normal(_p), '') + _z

try:
    from alpha_football.data.aspectos import FICHAS
except ImportError:                             # sin datos generados: todos van con cara genérica
    FICHAS = {}


def _nombre(jugador: Any) -> str:
    return str(getattr(jugador, 'nombre_completo', '') or '')


def ficha(jugador: Any) -> Optional[dict]:
    """Su ficha, o None si va con una cara genérica."""
    return FICHAS.get(normal(_nombre(jugador)))


@lru_cache(maxsize=4096)
def _orden(quien: str, pais: str) -> tuple:
    """Las genéricas en el orden de preferencia de esa persona: un sorteo con pesos que siempre sale igual."""
    zonas = _PAISES.get(pais, '')

    def suerte(i: int) -> float:
        u = (_hash(f"{quien}/{i}") + 1) / 2 ** 32
        return u ** (1 / (PESO_ZONA if set(GENERICAS[i][0]) & set(zonas) else 1))
    return tuple(sorted(range(len(GENERICAS)), key=suerte, reverse=True))


def _numero(jugador: Any, n: int) -> int:
    orden = _orden(str(getattr(jugador, 'id', 0) or _nombre(jugador)), normal(getattr(jugador, 'nacionalidad', '')))
    return orden[n % len(orden)]


def de(jugador: Any, n: int = 0) -> dict:
    """Los rasgos del jugador, listos para personajes.cabeza."""
    f = ficha(jugador)
    r = {k: f[k] for k in (*VOCABULARIO, 'extras')} if f else dict(GENERICAS[_numero(jugador, n)][1])
    quien = _nombre(jugador) if f else getattr(jugador, 'id', 0) or _nombre(jugador)
    r['boca'] = BOCAS[(_hash(quien) >> 17) % len(BOCAS)]
    return r


def origen(jugador: Any, n: int = 0) -> str:
    f = ficha(jugador)
    return f"ficha:{f['real']}:{f['confianza']}" if f else f"generico:{_numero(jugador, n)}"
