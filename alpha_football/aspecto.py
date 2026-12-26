# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL ASPECTO DE CADA JUGADOR
Decide qué cara lleva cada uno; dibujarla es cosa de ui/personajes.py.

- Con ficha (data/aspectos.py, los que pasan de 75 de media): manda la ficha, aunque luego baje de 75.
- Sin ficha: una de las GENERICAS, siempre la misma para esa persona. Pesan más las que encajan con su nacionalidad,
  pero en todo país puede salir cualquiera.

- La mirada, los ojos, los labios, la mandíbula y las orejas (GESTOS) pueden venir en la ficha; si no, le tocan por sorteo
  estable a cada persona, así dos jugadores con el mismo peinado no llevan la misma cara. Desde los 33 salen arrugas.

- de(jugador, n): los rasgos. `n` pasa a la siguiente genérica; con ficha no cambia nada.
- salto_guardado(estado, jugador): el `n` que ya le tocó en esta partida (por id y nombre: el id se repite entre clubes).
- origen(jugador, n): de dónde salió la cara: 'ficha:<nombre real>:<confianza>' o 'generico:<número>'. Es para revisar
  los datos: no se muestra en el juego.
"""
from __future__ import annotations

import hashlib
import logging
import re
import unicodedata
import zlib
from functools import lru_cache
from typing import Any, Optional

logger = logging.getLogger(__name__)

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
GESTOS = {                                      # opcionales en la ficha: valor y cuánto pesa en el sorteo
    'ojos': {'normales': 3, 'rasgados': 1, 'grandes': 2, 'caidos': 2, 'hundidos': 2},
    'mirada': {'fiera': 2, 'tranquila': 3, 'risuena': 3, 'seria': 3},
    'labios': {'finos': 3, 'normales': 3, 'gruesos': 3, 'dientes_separados': 1, 'dientes_salientes': 1},
    'mandibula': {'normal': 2, 'cuadrada': 2, 'puntiaguda': 2, 'redonda': 2, 'hoyuelo': 1, 'pomulos': 2},
    'orejas': {'normales': 4, 'grandes': 2, 'pequenas': 2},
}
# Lo que no se le inventa a quien parodia a alguien real: si lo tiene, lo dice su ficha.
MARCADOS = {'hundidos', 'caidos', 'dientes_separados', 'dientes_salientes', 'pomulos', 'hoyuelo'}
EXTRAS = ('vincha', 'pecas', 'tatuajes_brazos', 'tatuajes_cuello', 'aretes', 'mascara', 'casco', 'gafas')
CONFIANZAS = ('alta', 'media', 'baja')
BOCAS = {'fiera': ('seria', 'dientes'), 'tranquila': ('media', 'seria'), 'risuena': ('risa', 'sonrisa'), 'seria': ('seria',)}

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
try:
    from alpha_football.data.aspectos_dt import FICHAS_DT          # los entrenadores, por el nombre que llevan en el juego
except ImportError:
    FICHAS_DT = {}


def _nombre(jugador: Any) -> str:
    return str(getattr(jugador, 'nombre_completo', '') or '')


def ficha(jugador: Any) -> Optional[dict]:
    """Su ficha, o None si va con una cara genérica."""
    quien = normal(_nombre(jugador))
    return FICHAS.get(quien) or FICHAS.get(getattr(jugador, 'cara', '') or '') or FICHAS_DT.get(quien)


@lru_cache(maxsize=4096)
def _orden(quien: str, pais: str) -> tuple:
    """Las genéricas en el orden de preferencia de esa persona: un sorteo con pesos que siempre sale igual."""
    zonas = _PAISES.get(pais, '')

    def suerte(i: int) -> float:
        u = (_hash(f"{quien}/{i}") + 1) / 2 ** 32
        return u ** (1 / (PESO_ZONA if set(GENERICAS[i][0]) & set(zonas) else 1))
    return tuple(sorted(range(len(GENERICAS)), key=suerte, reverse=True))


@lru_cache(maxsize=4096)
def _gestos(quien: str, pais: str, real: bool = False) -> dict:
    """Los GESTOS que le tocan a esa persona cuando su ficha no los dice. No se modifica: es el guardado."""
    azar, r = hashlib.md5(quien.encode('utf8')).digest(), {}
    for i, (campo, pesos) in enumerate(GESTOS.items()):
        pesos = dict(pesos, rasgados=6) if campo == 'ojos' and 'o' in _PAISES.get(pais, '') else pesos
        if real:
            pesos = {v: p for v, p in pesos.items() if v not in MARCADOS and (campo, v) != ('orejas', 'grandes')
                     and (v != 'rasgados' or p > 1)}
        u = int.from_bytes(azar[i * 2:i * 2 + 2], 'big') / 65536 * sum(pesos.values())
        for valor, peso in pesos.items():
            u -= peso
            if u < 0:
                break
        r[campo] = valor
    return r


def _boca(quien: str, mirada: str, labios: str) -> str:
    """La boca va con el carácter; a quien se le conocen los dientes, se le ven al reír."""
    if mirada == 'risuena' and labios.startswith('dientes'):
        return 'risa'
    return BOCAS[mirada][(_hash(quien) >> 17) % len(BOCAS[mirada])]


SIN_BARBA = 20                  # la edad en que se sale de la cantera (cantera.EDAD_SALIDA)


def _anos(jugador: Any) -> int:
    """Cuánto se le nota la edad: 0, 1 (desde 33) o 2 (desde 37)."""
    try:
        edad = int(getattr(jugador, 'edad', 0) or 0)
    except (TypeError, ValueError):
        return 0
    return (edad >= 33) + (edad >= 37)


def _numero(jugador: Any, n: int) -> int:
    orden = _orden(str(getattr(jugador, 'id', 0) or _nombre(jugador)), normal(getattr(jugador, 'nacionalidad', '')))
    return orden[n % len(orden)]


def de(jugador: Any, n: int = 0) -> dict:
    """Los rasgos del jugador, listos para personajes.cabeza."""
    f = ficha(jugador)
    r = {k: f[k] for k in (*VOCABULARIO, 'extras')} if f else dict(GENERICAS[_numero(jugador, n)][1])
    quien = str(f['real'] if f else getattr(jugador, 'id', 0) or _nombre(jugador))
    r.update(_gestos(quien, normal(getattr(jugador, 'nacionalidad', '')), bool(f)))
    if f:
        r.update((k, f[k]) for k in GESTOS if k in f)
    r['boca'] = _boca(quien, r['mirada'], r['labios'])
    r['anos'] = _anos(jugador)
    if not f:                                       # a un pelado todavía no le sale: ya le crecerá
        edad = _entero(getattr(jugador, 'edad', 0))
        if 0 < edad < SIN_BARBA:
            r['barba'] = 'no'
        elif SIN_BARBA <= edad < SIN_BARBA + 2 and r['barba'] != 'no':
            r['barba'] = 'dias'
    r.update(_puesta(jugador))
    return r


def _puesta(quien: Any) -> dict:
    """La cara puesta en el editor: la del jugador, o la del técnico (se reconoce por el nombre)."""
    try:
        from alpha_football import edicion
        cara = getattr(quien, 'aspecto', None)
        if not cara and not getattr(quien, 'posicion', ''):
            from alpha_football import paises
            cara = paises._overrides('caras_dt').get(normal(_nombre(quien)))
        return edicion.rasgos_cara(cara)
    except Exception as e:
        logger.error(f"aspecto: cara editada ilegible: {e}")
        return {}


def _entero(x: Any) -> int:
    try:
        return max(0, int(x))
    except (TypeError, ValueError):
        return 0


def llave(jugador: Any) -> str:
    """Con qué se recuerda su cara en la partida: el id solo no alcanza, se repite entre clubes."""
    return f"{getattr(jugador, 'id', '')}|{normal(_nombre(jugador))}"


def salto_guardado(estado: Optional[dict], jugador: Any) -> int:
    """El salto que ya se le decidió a esa persona (ui/personajes.salto); 0 si ninguno o si tiene ficha."""
    dc = (estado or {}).get('datos_carrera')
    guardados = dc.get('caras_salto') if isinstance(dc, dict) else None
    return _entero(guardados.get(llave(jugador))) if isinstance(guardados, dict) and not ficha(jugador) else 0


def origen(jugador: Any, n: int = 0) -> str:
    f = ficha(jugador)
    return f"ficha:{f['real']}:{f['confianza']}" if f else f"generico:{_numero(jugador, n)}"
