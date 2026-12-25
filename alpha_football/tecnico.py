# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — TU TÉCNICO
La cara de tu director técnico. Sin editar es la que el juego le da por su nombre; al editarla (Oficina → MI TÉCNICO,
o al crear la carrera) se guarda en datos_carrera['tecnico'] = {'rasgos', 'edad', 'temporada'}.

- rasgos(estado): lo que se dibuja (ui/personajes.py), con las arrugas de su edad.
- edad(estado): cumple un año por temporada.
- CAMPOS: lo que se puede elegir, en orden, con el nombre de cada opción.
Los peinados, barbas y formas de cara de más son solo suyos: no entran en el sorteo de los jugadores (aspecto.py).
"""
from __future__ import annotations

import random
from types import SimpleNamespace
from typing import Any, Optional

EDAD_MIN, EDAD_MAX, EDAD_DE_FABRICA = 28, 75, 35
AJUSTES = ('ancho', 'quijada', 'largo')                # el retoque fino de la forma: cada uno de -3 a 3
_PASOS = tuple((i, "Normal" if not i else f"{i:+d}") for i in range(-3, 4))
_SI_NO = ((False, "No"), (True, "Sí"))

# (campo, rótulo, ((valor, nombre), …))
CAMPOS = (
    ('piel', "Tez", tuple((i, f"Tono {i + 1}") for i in range(8))),
    ('edad', "Edad", tuple((i, str(i)) for i in range(EDAD_MIN, EDAD_MAX + 1))),
    ('cara', "Forma de la cara", (('normal', "Ovalada"), ('fina', "Fina"), ('ancha', "Ancha"), ('alargada', "Alargada"), ('redonda', "Redonda"),
                                  ('corazon', "Corazón"), ('triangular', "Triangular"), ('rectangular', "Rectangular"), ('corta', "Corta"))),
    ('ancho', "Ancho de la cara", _PASOS),
    ('quijada', "Ancho de la quijada", _PASOS),
    ('largo', "Largo del mentón", _PASOS),
    ('mandibula', "Mandíbula", (('normal', "Normal"), ('cuadrada', "Cuadrada"), ('puntiaguda', "Puntiaguda"), ('redonda', "Redonda"),
                                ('hoyuelo', "Con hoyuelo"), ('pomulos', "Pómulos marcados"))),
    ('pelo', "Peinado", (
        ('calvo', "Calvo"), ('rapado', "Rapado"), ('degradado', "Degradado"), ('corto', "Corto"), ('ondulado', "Ondulado"), ('lado', "De lado"),
        ('puntas', "En puntas"), ('copete', "Copete"), ('flequillo', "Flequillo"), ('flequillo_recto', "Flequillo recto"), ('entradas', "Entradas"),
        ('rizos_cortos', "Rizos cortos"), ('rizos', "Rizos"), ('afro', "Afro"), ('trenzas', "Trenzas"), ('rastas', "Rastas"), ('melena', "Melena"),
        ('melena_rizada', "Melena rizada"), ('coleta', "Coleta"), ('mono', "Moño"), ('mohicano', "Mohicano"), ('media_melena', "Media melena"),
        ('tupe', "Tupé"), ('engominado', "Engominado"), ('raya_medio', "Raya al medio"), ('cepillo', "Cepillo"), ('cresta', "Cresta"),
        ('lineas', "Con líneas"), ('corona', "Solo a los lados"), ('tapado', "Calva tapada"), ('sienes', "Sienes canosas"), ('cubana', "Largo atrás"),
        ('mono_rapado', "Moño y rapado"), ('melena_peinada', "Melena peinada"), ('remolino', "Recién levantado"))),
    ('color', "Color del pelo", (('negro', "Negro"), ('castano', "Castaño"), ('castano_claro', "Castaño claro"), ('rubio', "Rubio"),
                                 ('pelirrojo', "Pelirrojo"), ('platino', "Platino"), ('cano', "Canoso"))),
    ('barba', "Barba", (('no', "Afeitado"), ('dias', "De días"), ('corta', "Corta"), ('cerrada', "Cerrada"), ('larga', "Larga"), ('canosa', "Con canas"),
                        ('sin_bigote', "Sin bigote"), ('chinstrap', "De contorno"), ('candado', "Candado"), ('chivera', "Chivera"), ('mosca', "Mosca"),
                        ('bigote', "Bigote"), ('mostacho', "Mostacho"), ('manubrio', "Manubrio"), ('herradura', "Herradura"),
                        ('patillas', "Patillas"))),
    ('ojos', "Ojos", (('normales', "Normales"), ('rasgados', "Rasgados"), ('grandes', "Grandes"), ('caidos', "Caídos"), ('hundidos', "Hundidos"))),
    ('mirada', "Mirada", (('tranquila', "Tranquila"), ('risuena', "Risueña"), ('seria', "Seria"), ('fiera', "Fiera"))),
    ('cejas', "Cejas", (('finas', "Finas"), ('normales', "Normales"), ('tupidas', "Tupidas"))),
    ('nariz', "Nariz", (('fina', "Fina"), ('normal', "Normal"), ('ancha', "Ancha"), ('larga', "Larga"))),
    ('labios', "Labios", (('finos', "Finos"), ('normales', "Normales"), ('gruesos', "Gruesos"), ('dientes_separados', "Dientes separados"),
                          ('dientes_salientes', "Dientes salientes"))),
    ('boca', "Gesto", (('seria', "Serio"), ('media', "Media sonrisa"), ('sonrisa', "Sonrisa"), ('risa', "Risa"),
                       ('dientes', "Dientes apretados"))),
    ('orejas', "Orejas", (('pequenas', "Pequeñas"), ('normales', "Normales"), ('grandes', "Grandes"))),
    ('gafas', "Gafas", _SI_NO), ('aretes', "Arete", _SI_NO), ('pecas', "Pecas", _SI_NO), ('tatuajes_cuello', "Tatuaje en el cuello", _SI_NO),
)
OPCIONES = {campo: tuple(v for v, _n in vs) for campo, _r, vs in CAMPOS}
EXTRAS = ('gafas', 'aretes', 'pecas', 'tatuajes_cuello')


def nombre_opcion(campo: str, valor: Any) -> str:
    return next((n for c, _r, vs in CAMPOS if c == campo for v, n in vs if v == valor), "")


def _entero(x: Any, defecto: int) -> int:
    try:
        return int(x)
    except (TypeError, ValueError):
        return defecto


def de_fabrica(nombre: str) -> dict:
    """La ficha que el juego le da a un técnico por su nombre."""
    from alpha_football import aspecto
    nombre = nombre or 'DT'
    r = aspecto.de(SimpleNamespace(id=f"dt-{nombre}", nombre_completo=nombre, nacionalidad='', edad=0, cara=''))
    f = {c: r[c] for c in OPCIONES if c in r}
    f.update({c: 0 for c in AJUSTES}, cuerpo=r['cuerpo'], talla=r['talla'], edad=EDAD_DE_FABRICA, **{e: e in r['extras'] for e in EXTRAS})
    return f


def _temporada(estado: dict) -> int:
    return _entero(estado.get('temporada'), 1)


def guardado(estado: dict) -> Optional[dict]:
    """Lo que se guardó al editar; None si sigue siendo el de fábrica."""
    t = (estado.get('datos_carrera') or {}).get('tecnico')
    return t if isinstance(t, dict) and isinstance(t.get('rasgos'), dict) else None


def ficha(estado: dict) -> dict:
    """{campo: valor} de tu técnico hoy. Un valor que ya no exista vuelve al de fábrica."""
    f, t = de_fabrica(str(estado.get('dt_nombre') or '')), guardado(estado)
    if t:
        f.update({c: v for c, v in t['rasgos'].items() if c in OPCIONES and v in OPCIONES[c]})
        anos = max(0, _temporada(estado) - _entero(t.get('temporada'), _temporada(estado)))
        f['edad'] = max(EDAD_MIN, min(EDAD_MAX, _entero(t.get('edad'), EDAD_DE_FABRICA) + anos))
    return f


def edad(estado: dict) -> int:
    return ficha(estado)['edad']


def guardar(estado: dict, f: dict) -> None:
    """Deja `f` como tu técnico; si es igual al de fábrica, vuelve a «sin editar»."""
    dc = estado.setdefault('datos_carrera', {})
    if f == de_fabrica(str(estado.get('dt_nombre') or '')):
        dc.pop('tecnico', None)
        return
    dc['tecnico'] = {'rasgos': {c: f[c] for c in OPCIONES if c != 'edad'}, 'edad': int(f['edad']), 'temporada': _temporada(estado)}


def al_azar(rng: Any = random) -> dict:
    """Un técnico cualquiera. El retoque fino y los adornos salen poco, para que no parezca un disfraz."""
    f = {c: rng.choice(vs) for c, vs in OPCIONES.items()}
    f.update({c: rng.choice((-1, 0, 0, 0, 1)) for c in AJUSTES}, **{e: rng.random() < .15 for e in EXTRAS})
    f['edad'] = rng.randint(33, 66)
    if f['edad'] < 45 and f['color'] == 'cano':
        f['color'] = 'negro'
    return f


def rasgos_de(f: dict) -> dict:
    """La ficha como la entiende ui/personajes.py."""
    r = {c: f[c] for c in OPCIONES if c not in AJUSTES and c not in EXTRAS and c != 'edad'}
    anos = (f['edad'] >= 40) + (f['edad'] >= 52)
    r.update(cuerpo=f.get('cuerpo', 'normal'), talla=f.get('talla', 'media'), extras=tuple(e for e in EXTRAS if f[e]), anos=anos, ajuste=tuple(f[c] for c in AJUSTES))
    return r


def rasgos(estado: dict) -> dict:
    return rasgos_de(ficha(estado))
