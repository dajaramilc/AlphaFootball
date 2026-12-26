# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Crear tu propio club (sin pygame)
El borrador (lo que se va eligiendo en las pantallas), el club y su plantilla, la fundación dentro de la carrera y
todo lo que la historia del club pesa después: directiva, dinero, patrocinios, cantera, camisetas, mercado y noticias.

La historia queda en datos_carrera['club_propio'] y solo pesa mientras diriges ese club (`activo`).
"""
from __future__ import annotations

import json
import logging
import os
import random
from typing import Any, Optional

from alpha_football import paises as _paises

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════ lo que se elige
PARAMETROS = ('dinero', 'calidad', 'edad', 'cantera', 'hinchada', 'exigencia')
NOMBRE_PARAMETRO = {'dinero': "Dinero", 'calidad': "Plantilla", 'edad': "Edades", 'cantera': "Cantera",
                    'hinchada': "Hinchada", 'exigencia': "Directiva"}
NIVELES = {
    'dinero': ("Caja de zapatos", "Con lo justo", "Cuentas sanas", "Bolsillo gordo", "Chequera sin fondo"),
    'calidad': ("De potrero", "Humilde", "Competitiva", "Muy buena", "De lujo"),
    'edad': ("Puros pelados", "Mezclada", "Curtida y veterana"),
    'cantera': ("Ni cancha", "Flojita", "Correcta", "Buena", "De las mejores"),
    'hinchada': ("Cuatro gatos", "Discreta", "Fiel", "Grande", "Multitud"),
    'exigencia': ("Tranquila", "Normal", "Impaciente"),
}
DINERO_POBRE = 2          # con esto o menos el club es pobre (regla única: es_pobre)

PATROCINIO_TXT = {'grande': "Aerolíneas y marcas de lujo", 'historico': "Las marcas de toda la vida",
                  'datos': "Tecnológicas y apps", 'barrio': "La panadería y la ferretería de la esquina",
                  'cantera': "Lecherías, colegios y marcas modestas", 'austero': "Lo poco que aparezca",
                  'auto': "Según tu hinchada"}

_TODO = {'dinero': (1, 5), 'calidad': (1, 5), 'edad': (1, 3), 'cantera': (1, 5), 'hinchada': (1, 5),
         'exigencia': (1, 3)}


def _h(nombre, lema, texto, puntos, base, limites, patrocinio):
    return {'nombre': nombre, 'lema': lema, 'texto': texto, 'puntos': puntos,
            'base': dict(zip(PARAMETROS, base)), 'limites': dict(_TODO, **limites), 'patrocinio': patrocinio}


# base y límites en el orden de PARAMETROS: dinero, calidad, edad, cantera, hinchada, exigencia
HISTORIAS = {
    'magnate': _h("El nuevo rico", "Plata hay. Paciencia, no.",
                  "Un magnate compró el club entre dos almuerzos. Quiere la foto con la copa antes de Navidad.",
                  ("Chequera enorme y plantilla buena", "Tope salarial alto y un cheque extra cada año",
                   "Directiva impaciente: un tropiezo y a la calle"),
                  (5, 4, 2, 2, 2, 3), {'dinero': (4, 5), 'calidad': (3, 5), 'cantera': (1, 3), 'hinchada': (1, 3),
                                       'exigencia': (2, 3)}, 'grande'),
    'cantera': _h("La fábrica de pelados", "Se vende uno, nacen tres.",
                  "No hay para fichajes, pero la escuelita saca joyas. La primera regla: el guayo se hereda.",
                  ("Plantilla joven y barata", "Cantera de las mejores del país",
                   "La directiva pide que jueguen los juveniles"),
                  (2, 2, 1, 5, 2, 2), {'dinero': (1, 2), 'calidad': (1, 3), 'edad': (1, 1), 'cantera': (4, 5),
                                       'hinchada': (1, 3), 'exigencia': (1, 2)}, 'cantera'),
    'tacano': _h("Ni un peso de más", "La luz se apaga a las seis.",
                 "El presidente cuenta los balones después de cada entreno. Aquí se gana sin gastar.",
                 ("Presupuesto mínimo y tope salarial bajo", "Directiva tranquila si las cuentas dan",
                  "Premio de la casa si cierras sin deudas"),
                 (1, 2, 2, 3, 2, 1), {'dinero': (1, 2), 'calidad': (1, 3), 'exigencia': (1, 1)}, 'austero'),
    'gigante': _h("El gigante dormido", "Vitrina llena, bolsillo roto.",
                  "Cien mil hinchas, un estadio con goteras y deudas de tres presidentes. Hay que volver.",
                  ("Camisetas y patrocinios altos", "Plantilla veterana y deudas que pagar",
                   "La hinchada exige volver arriba"),
                  (2, 3, 3, 3, 5, 3), {'dinero': (1, 2), 'calidad': (2, 4), 'edad': (2, 3), 'hinchada': (4, 5),
                                       'exigencia': (2, 3)}, 'historico'),
    'barrio': _h("El club del barrio", "Lo fundaron entre la rifa y el asado.",
                 "Los vecinos pusieron las camisetas y la señora de la tienda es la presidenta honoraria.",
                 ("Todo modesto y sin deudas", "Hinchada fiel que no se baja del bus",
                  "Objetivos amables: primero, estar"),
                 (1, 1, 2, 3, 3, 1), {'dinero': (1, 2), 'calidad': (1, 2), 'hinchada': (2, 4),
                                      'exigencia': (1, 2)}, 'barrio'),
    'laboratorio': _h("El laboratorio", "Compra barato, vende caro, repite.",
                      "El club lo dirige una hoja de cálculo. Los scouts usan gafas y nadie grita en la tribuna.",
                      ("Plantilla joven con mucho potencial", "Más ofertas por tus jugadores, y mejores",
                       "La marca: valorizar la plantilla cada año"),
                      (3, 3, 1, 4, 2, 2), {'dinero': (2, 4), 'calidad': (2, 4), 'edad': (1, 2), 'cantera': (3, 5),
                                           'hinchada': (1, 3)}, 'datos'),
    'personalizada': _h("Personalizada", "Las reglas las pones tú.",
                        "Elige cada cosa: cuánto hay en la caja, qué tan bueno es el plantel y quién aprieta.",
                        ("Todo se ajusta a tu gusto", "Si queda pobre, arranca en la última división",
                         "Patrocinadores según tu hinchada"),
                        (3, 3, 2, 3, 3, 2), {}, 'auto'),
}
ORDEN_HISTORIAS = tuple(HISTORIAS)

MAX_NOMBRE, MAX_CORTO, MAX_CIUDAD, MAX_ESTADIO = 28, 14, 20, 28
MAX_RIVALES = 3
N_PLANTILLA = 24
PUESTOS_PLANTILLA = ('POR',) * 3 + ('DEF',) * 8 + ('MED',) * 8 + ('DEL',) * 5

# ════════════════════════════════════════════════════════════ sorteos de nombre, ciudad y estadio
CIUDADES = {
    'inglaterra': ('Sheffield', 'Bristol', 'Hull', 'Derby', 'Stoke', 'Norwich', 'Coventry', 'Bolton', 'Preston',
                   'Oxford'),
    'espana': ('Albacete', 'Burgos', 'Cáceres', 'Lugo', 'Jaén', 'Soria', 'Cuenca', 'Teruel', 'Toledo', 'Murcia'),
    'italia': ('Perugia', 'Brescia', 'Lecce', 'Ancona', 'Trieste', 'Siena', 'Foggia', 'Ferrara', 'Novara',
               'Pescara'),
    'brasil': ('Campinas', 'Santos', 'Recife', 'Manaus', 'Natal', 'Maceió', 'Joinville', 'Londrina', 'Belém',
               'Cuiabá'),
    'argentina': ('Rosario', 'Córdoba', 'La Plata', 'Salta', 'Mendoza', 'Quilmes', 'Junín', 'Tandil', 'San Juan',
                  'Paraná'),
    'colombia': ('Ibagué', 'Popayán', 'Sincelejo', 'Montería', 'Soacha', 'Palmira', 'Tunja', 'Bello', 'Buga',
                 'Girardot'),
    'uruguay': ('Salto', 'Paysandú', 'Rivera', 'Maldonado', 'Tacuarembó', 'Melo', 'Minas', 'Mercedes'),
    'ecuador': ('Loja', 'Esmeraldas', 'Riobamba', 'Ibarra', 'Machala', 'Portoviejo', 'Quevedo', 'Milagro'),
    'alemania': ('Bochum', 'Kiel', 'Ulm', 'Jena', 'Essen', 'Rostock', 'Augsburg', 'Erfurt'),
    'francia': ('Dijon', 'Amiens', 'Caen', 'Pau', 'Nîmes', 'Tours', 'Limoges', 'Valence'),
    'arabia': ('Taif', 'Tabuk', 'Abha', 'Hail', 'Jizan', 'Yanbu', 'Buraydah', 'Najran'),
    'mls': ('Tucson', 'Boise', 'Omaha', 'Tulsa', 'Fresno', 'Reno', 'Dayton', 'El Paso'),
}
_NOMBRES_CLUB = {
    'magnate': ("Petroplata {c}", "{c} Petrodólares", "Millonarios de {c}", "{c} Billetera"),
    'cantera': ("Semillero {c}", "{c} Kinder", "Academia {c}", "Pelados de {c}"),
    'tacano': ("{c} Austero", "Deportivo {c} Fiado", "Atlético Ahorro {c}", "{c} Sin Vueltas"),
    'gigante': ("Glorias de {c}", "Histórico {c}", "Real {c} Nostalgia", "{c} Abolengo"),
    'barrio': ("Barrio Unido {c}", "Vecinos de {c}", "La Esquina de {c}", "Junta {c} F.C."),
    'laboratorio': ("{c} Excel F.C.", "Datos de {c}", "{c} Métrica", "Laboratorio {c}"),
    'personalizada': ("Deportivo {c}", "Atlético {c}", "Real {c}", "{c} F.C.", "Unión {c}"),
}
_ESTADIOS = ("La Olla", "El Fortín", "La Caldera", "El Potrero", "La Bombonerita", "El Gallinero", "La Hojalata",
             "El Charco", "La Cancha de Don Memo", "El Coloso de Lata", "La Fortaleza", "El Rincón")
# (principal, secundario) que contrastan, para el sorteo
PARES_COLOR = (('#C8102E', '#FFFFFF'), ('#0057B8', '#FFFFFF'), ('#007A33', '#FFFFFF'), ('#111111', '#FFD100'),
               ('#7B1831', '#6CB4EE'), ('#FFD100', '#0B1F4D'), ('#FFFFFF', '#C8102E'), ('#F15A22', '#111111'),
               ('#5B2A86', '#FFFFFF'), ('#00A3A1', '#111111'), ('#0B1F4D', '#C9A227'), ('#8CC63F', '#111111'),
               ('#FFFFFF', '#111111'), ('#111111', '#FFFFFF'), ('#F06EAA', '#111111'), ('#6CB4EE', '#FFFFFF'))
# nacionalidades de los extranjeros, según el continente
_EXTRANJEROS = {'sudamerica': ('Argentina', 'Uruguay', 'Colombia', 'Brasil', 'Ecuador'),
                'europa': ('España', 'Francia', 'Alemania', 'Italia', 'Inglaterra', 'Brasil', 'Argentina'),
                'asia': ('Brasil', 'Francia', 'España', 'Argentina', 'Arabia Saudita'),
                'norteamerica': ('Argentina', 'Colombia', 'Inglaterra', 'España', 'Brasil')}


def pais_de_codigo(codigo: str) -> dict:
    return next((p for p in _paises.PAISES if p['codigo'] == codigo), _paises.PAISES[0])


def tipo_de(b: dict) -> str:
    return pais_de_codigo(b.get('pais', ''))['liga_id']


# ════════════════════════════════════════════════════════════ la regla del club pobre
def es_pobre(params: dict) -> bool:
    """La única regla de «club pobre»: con poco dinero no se compra una plaza en la primera."""
    return int(params.get('dinero', 3)) <= DINERO_POBRE


def ultima_division(tipo: str) -> int:
    return 2 if _paises.tiene_2a(tipo) else 1


def divisiones_de(tipo: str, params: dict) -> tuple:
    """En qué divisiones puede fundarse un club así: el pobre, solo en la última de su liga."""
    if not _paises.tiene_2a(tipo):
        return (1,)
    return (ultima_division(tipo),) if es_pobre(params) else (1, 2)


def motivo_pobre(tipo: str) -> str:
    if not _paises.tiene_2a(tipo):
        return "Este país solo tiene una división: es su primera y su última."
    return "Con tan poca plata no se compra una plaza en 1ª: se empieza en la última división."


# ════════════════════════════════════════════════════════════ borrador
def borrador_nuevo(pais: str, division: Optional[int] = None, semilla: Optional[int] = None) -> dict:
    """Un club ya armado entero (todo trae un valor bueno puesto)."""
    semilla = int(semilla if semilla is not None else random.randrange(1, 10 ** 9))
    b = {'pais': pais, 'semilla': semilla, 'historia': '', 'params': {}, 'division_elegida': division,
         'division': None, 'reemplaza': '', 'rivales': None, 'objetivo': None, 'escrito': [], 'identidad': None}
    sortear_ciudad(b, random.Random(semilla))
    aplicar_historia(b, 'magnate' if division == 1 else 'barrio')
    sortear_estadio(b, random.Random(semilla + 1))
    sortear_identidad(b, random.Random(semilla + 2))
    return b


def aplicar_historia(b: dict, historia: str) -> None:
    """Pone la historia con sus valores. Lo que se haya escrito a mano (nombre…) se respeta."""
    if historia not in HISTORIAS or historia == b.get('historia'):
        return
    b['historia'] = historia
    b['params'] = dict(HISTORIAS[historia]['base'])
    b['objetivo'] = None
    ajustar_division(b)
    if 'nombre' not in b['escrito']:
        sortear_nombre(b, random.Random(f"{b['semilla']}-{historia}"))


def limites(b: dict, parametro: str) -> tuple:
    return HISTORIAS[b['historia']]['limites'][parametro]


def fijar_parametro(b: dict, parametro: str, valor: int) -> bool:
    """Ajusta un control dentro de los límites de la historia. True si cambió."""
    lo, hi = limites(b, parametro)
    valor = max(lo, min(hi, int(valor)))
    if valor == b['params'].get(parametro):
        return False
    b['params'][parametro] = valor
    ajustar_division(b)
    if parametro in ('calidad', 'dinero'):
        b['objetivo'] = None
    return True


def ajustar_division(b: dict) -> None:
    """La plaza respeta la regla del club pobre; si se puede, manda la división que ya habías elegido."""
    permitidas = divisiones_de(tipo_de(b), b['params'])
    quiere = b.get('division') if b.get('division_a_mano') else b.get('division_elegida')
    if quiere is None and int(b['params'].get('dinero', 3)) >= 4:      # el rico apunta arriba
        quiere = 1
    nueva = quiere if quiere in permitidas else permitidas[-1]
    if nueva != b.get('division'):
        b['division'] = nueva
        b['reemplaza'], b['rivales'], b['objetivo'] = '', None, None


def fijar_division(b: dict, division: int) -> bool:
    if division not in divisiones_de(tipo_de(b), b['params']):
        return False
    b['division_a_mano'] = True
    if division != b.get('division'):
        b['division'] = division
        b['reemplaza'], b['rivales'], b['objetivo'] = '', None, None
    return True


def corto_de(nombre: str) -> str:
    """El nombre corto que se propone: las últimas palabras que quepan."""
    if len(nombre) <= MAX_CORTO:
        return nombre
    corto = ''
    for palabra in reversed(nombre.split()):
        junto = f"{palabra} {corto}".strip()
        if len(junto) > MAX_CORTO:
            break
        corto = junto
    while corto.split(' ', 1)[0].lower() in ('de', 'del', 'la', 'los', 'las', 'y') and ' ' in corto:      # «Vecinos de Buga» es «Buga», no «de Buga»
        corto = corto.split(' ', 1)[1]
    return corto or nombre[:MAX_CORTO].strip()


def sortear_ciudad(b: dict, rng: random.Random) -> None:
    todas = CIUDADES.get(b['pais'], ('Villa Gol',))
    b['ciudad'] = rng.choice([c for c in todas if c != b.get('ciudad')] or list(todas))


def sortear_estadio(b: dict, rng: random.Random) -> None:
    b['estadio'] = rng.choice([e for e in _ESTADIOS if e != b.get('estadio')])


def sortear_nombre(b: dict, rng: random.Random) -> None:
    usados = nombres_en_uso()
    moldes = list(_NOMBRES_CLUB[b.get('historia') or 'personalizada']) + list(_NOMBRES_CLUB['personalizada'])
    propios = moldes[:4]
    rng.shuffle(propios)
    for molde in propios + moldes[4:]:
        nombre = molde.format(c=b['ciudad'])[:MAX_NOMBRE]
        if nombre.casefold() not in usados and nombre != b.get('nombre'):
            break
    b['nombre'] = nombre
    if 'corto' not in b.get('escrito', ()):
        b['corto'] = corto_de(nombre)


def sortear_identidad(b: dict, rng: random.Random, escudo: Optional[list] = None) -> None:
    """Colores y diseño de la camiseta. El escudo lo sortea la pantalla (sus piezas viven en ui/escudos.py)."""
    from alpha_football.data.identidad_clubes import DISENOS
    uno, dos = rng.choice(PARES_COLOR)
    alt = rng.choice([p for p in PARES_COLOR if p[0] not in (uno, dos)])
    b['identidad'] = {'principal': uno, 'secundario': dos, 'diseno': rng.choice(list(DISENOS)), 'pantalon': dos,
                      'medias': uno, 'dorsal': 10, 'alterna': [alt[0], alt[1]],
                      'escudo': escudo or (b.get('identidad') or {}).get('escudo')}


def fijar_color(b: dict, clave: str, valor: str) -> None:
    ident = b['identidad']
    if clave == 'alterna':
        ident['alterna'] = [valor, ident['principal'] if ident['principal'] != valor else ident['secundario']]
        return
    ident[clave] = valor
    ident['pantalon'], ident['medias'] = ident['secundario'], ident['principal']


_NOMBRES_USADOS: dict = {}


def nombres_en_uso() -> set:
    """Todos los clubes del juego (y de la base editada), sin distinguir mayúsculas."""
    ruta = _paises.RUTA_DB_EDITADA
    clave = os.path.getmtime(ruta) if os.path.exists(ruta) else None
    if clave not in _NOMBRES_USADOS:
        usados = set()
        try:
            for tipo in _paises.TIPOS_LIGA:
                for div in (1, 2) if _paises.tiene_2a(tipo) else (1,):
                    liga = _paises.cargar_datos_liga(tipo, div)
                    usados |= {e.nombre.casefold() for e in getattr(liga, 'equipos', None) or []}
            from alpha_football.data.internacional import get_pool_champions, get_pool_libertadores
            usados |= {e.nombre.casefold() for e in get_pool_champions() + get_pool_libertadores()}
            if clave is not None:
                with open(ruta, 'r', encoding='utf-8') as f:
                    db = json.load(f)
                for valor in db.values() if isinstance(db, dict) else ():
                    for club in valor if isinstance(valor, list) else ():
                        if isinstance(club, dict) and club.get('nombre'):
                            usados.add(str(club['nombre']).casefold())
        except Exception as e:
            logger.error(f"club propio: no se pudieron leer los nombres de clubes: {e}")
        _NOMBRES_USADOS.clear()
        _NOMBRES_USADOS[clave] = usados
    return _NOMBRES_USADOS[clave]


def validar(b: dict) -> str:
    """Motivo por el que todavía no se puede fundar ('' = listo)."""
    nombre = str(b.get('nombre') or '').strip()
    if len(nombre) < 3:
        return "Al club le falta un nombre (3 letras o más)."
    plano = nombre.casefold()
    ids = {n.replace(' ', '_') for n in nombres_en_uso()}
    if plano.replace(' ', '_') in ids:
        return "Ya hay un club con ese nombre: ponle otro."
    if not str(b.get('ciudad') or '').strip():
        return "Falta la ciudad."
    return ''


# ════════════════════════════════════════════════════════════ plantilla
def _medias(equipos) -> list:
    return sorted(int(e.ovr_promedio) for e in equipos) or [65]


def media_objetivo(equipos, calidad: int, tipo: str) -> int:
    """La media del plantel frente a la división donde entra: de colista (1) a mejor de la liga (5)."""
    from alpha_football.plantilla import TECHO_SUDAMERICA
    m = _medias(equipos)
    lo, med, hi = m[0], m[len(m) // 2], m[-1]
    valor = {1: lo - 3, 2: lo + (med - lo) * 0.4, 3: med, 4: med + (hi - med) * 0.65, 5: hi + 1}[int(calidad)]
    techo = TECHO_SUDAMERICA if _paises.es_sudamerica(tipo) else 88
    return max(42, min(techo, int(round(valor))))


def _ovrs(media: int, rng: random.Random, techo: int) -> list:
    """Las 24 medias (titulares arriba, banco abajo) cuyo promedio entero es exactamente `media`."""
    orden = {'POR': (2, -3, -7), 'DEF': (3, 2, 1, 1, -2, -3, -4, -6), 'MED': (4, 2, 2, 1, -2, -3, -4, -6),
             'DEL': (5, 2, -1, -3, -6)}
    ovr = []
    for posicion in ('POR', 'DEF', 'MED', 'DEL'):
        ovr += [max(40, min(techo, media + d + rng.randint(-1, 1))) for d in orden[posicion]]
    falta = media * len(ovr) + len(ovr) // 2 - sum(ovr)
    for _ in range(2000):
        if not falta:
            break
        paso = 1 if falta > 0 else -1
        i = rng.randrange(len(ovr))
        if 40 <= ovr[i] + paso <= techo:
            ovr[i] += paso
            falta -= paso
    return ovr


def _edades(nivel: int, rng: random.Random) -> list:
    """nivel 1 pelados, 2 mezcla, 3 veteranos."""
    if nivel == 1:
        edades = [rng.randint(17, 23) for _ in range(N_PLANTILLA - 3)] + [rng.randint(27, 31) for _ in range(3)]
    elif nivel == 3:
        edades = [rng.randint(29, 35) for _ in range(N_PLANTILLA - 6)] + [rng.randint(20, 25) for _ in range(6)]
    else:
        edades = [int(round(rng.triangular(18, 34, 25))) for _ in range(N_PLANTILLA)]
    rng.shuffle(edades)
    return edades


def construir_plantilla(b: dict, tipo: str, media: int) -> list:
    """Los 24 jugadores inventados del club. Con el mismo borrador salen los mismos."""
    from alpha_football.desarrollo import calcular_potencial
    from alpha_football.models import Jugador
    from alpha_football.nombres import nombre_unico
    from alpha_football.plantilla import TECHO_SUDAMERICA
    from alpha_football.retiros import _atributos_para
    p = b['params']
    rng = random.Random(f"{b['semilla']}-{b['historia']}-{p['calidad']}-{p['edad']}-{media}")
    pais = pais_de_codigo(b['pais'])
    techo = TECHO_SUDAMERICA if pais['region'] == 'sudamerica' else 95
    extranjeros = [e for e in _EXTRANJEROS.get(pais['region'], ()) if e != pais['nombre']]
    prob_extranjero = {'magnate': 0.45, 'cantera': 0.0, 'barrio': 0.04, 'gigante': 0.2, 'laboratorio': 0.3}.get(
        b['historia'], 0.15)
    bono_pot = 6 if b['historia'] in ('cantera', 'laboratorio') else max(0, p['cantera'] - 3) * 2
    ovrs, edades = _ovrs(media, rng, techo), _edades(p['edad'], rng)
    usados, plantilla = set(), []
    for i, (posicion, ovr, edad) in enumerate(zip(PUESTOS_PLANTILLA, ovrs, edades)):
        nac = rng.choice(extranjeros) if extranjeros and rng.random() < prob_extranjero else pais['nombre']
        for _ in range(30):
            nombre, apellido = nombre_unico(nac, rng, reservar=False)
            if (nombre, apellido) not in usados:
                break
        usados.add((nombre, apellido))
        ataque, defensa, fisico, tecnica, mental = _atributos_para(posicion, ovr, rng)
        j = Jugador(nombre=nombre, apellido=apellido, posicion=posicion, ataque=ataque, defensa=defensa,
                    fisico=fisico, tecnica=tecnica, mental=mental, moral=70, id=660_000 + i, edad=edad,
                    nacionalidad=nac)
        potencial = calcular_potencial(j.overall, edad, rng) + (bono_pot if edad <= 23 else 0)
        j.potencial = max(j.overall, min(99, potencial))
        plantilla.append(j)
    return plantilla


# ════════════════════════════════════════════════════════════ dinero y club
# fracción de los ingresos esperados que se va en sueldos al fundar, según la historia
_MASA = {'magnate': 0.75, 'cantera': 0.42, 'tacano': 0.38, 'gigante': 0.68, 'barrio': 0.45, 'laboratorio': 0.52,
         'personalizada': 0.55}


def estrellas_de(params: dict) -> float:
    """El tamaño del club (de ahí salen taquilla, patrocinio, camisetas y el presupuesto de cada temporada)."""
    base = {1: 2.0, 2: 2.4, 3: 3.2, 4: 4.2, 5: 4.8}[params['dinero']]
    return round(max(2.0, min(5.0, base + 0.25 * (params['hinchada'] - 3))), 1)


def saldo_inicial(tipo: str, division: int, dinero: int) -> int:
    """El saldo con que arranca, sobre la banda de presupuestos de su división."""
    from alpha_football.finanzas import TECHO_PRESUPUESTO
    from alpha_football.mercado_ia import _rango
    lo, hi = _rango(tipo, division)
    valor = {1: lo * 0.35, 2: lo * 0.8, 3: (lo + hi) / 2, 4: hi * 0.9, 5: hi * 1.2}[int(dinero)]
    return min(TECHO_PRESUPUESTO, int(round(valor, -4)))


def popularidad_inicial(hinchada: int) -> float:
    return {1: 28.0, 2: 40.0, 3: 52.0, 4: 66.0, 5: 82.0}[int(hinchada)]


def construir_club(b: dict, rivales_liga, tipo: str, division: int):
    """El Equipo del borrador. `rivales_liga`: los clubes contra los que va a competir (para medir su nivel)."""
    from alpha_football.models import Equipo
    media = media_objetivo(rivales_liga, b['params']['calidad'], tipo)
    ident = {k: v for k, v in (b.get('identidad') or {}).items() if v is not None}
    ident['estadio'] = str(b.get('estadio') or '').strip()
    club = Equipo(nombre=str(b['nombre']).strip(), ciudad=str(b['ciudad']).strip(), estrellas=estrellas_de(b['params']),
                  estilo_dt="anchelottismo", balance=saldo_inicial(tipo, division, b['params']['dinero']),
                  jugadores=construir_plantilla(b, tipo, media), division=division,
                  nombre_corto=str(b.get('corto') or '').strip()[:MAX_CORTO] or corto_de(str(b['nombre']).strip()),
                  identidad=ident)
    elegidos = [r for r in b.get('rivales') or [] if r][:MAX_RIVALES]
    club.rival = elegidos[0] if elegidos else ''
    club.rivales_extra = elegidos[1:]
    return club


def poner_contratos(club, liga, historia: str) -> None:
    """Valores y contratos que el club puede pagar (la masa salarial, una fracción de sus ingresos)."""
    from alpha_football import finanzas as F
    from alpha_football.market import asignar_valores_iniciales
    asignar_valores_iniciales(liga)          # registra la región (Sudamérica vale menos) y pone los valores
    azar = random.Random(f"contratos-{club.nombre}")
    for j in club.jugadores:
        j.salario, j.contrato_anios, j.clausula = F.contrato_inicial(j, azar)
    tope = _MASA.get(historia, 0.55) * F.ingresos_esperados(club, liga.tipo, liga.division)
    total = sum(j.salario for j in club.jugadores)
    if total > tope:
        k = tope / total
        for j in club.jugadores:
            j.salario = max(F.SALARIO_MIN, int(j.salario * k))


# ════════════════════════════════════════════════════════════ plaza y objetivos
def reemplazable_por_defecto(liga) -> str:
    """Se propone el club más flojo: el que menos se va a extrañar."""
    return min(liga.equipos, key=lambda e: (e.ovr_promedio, e.nombre)).nombre if liga.equipos else ''


def rivales_por_defecto(b: dict, liga) -> list:
    """Un clásico puesto: un club de su división, de su ciudad si lo hay."""
    otros = [e for e in liga.equipos if e.nombre != b.get('reemplaza')]
    if not otros:
        return []
    vecino = next((e for e in otros if e.ciudad == b.get('ciudad')), None)
    return [(vecino or random.Random(f"rival-{b['semilla']}").choice(otros)).nombre]


def completar(b: dict, liga) -> None:
    """Rellena lo que dependa de la liga donde entra: a quién reemplaza y su clásico."""
    nombres = [e.nombre for e in liga.equipos]
    if b.get('reemplaza') not in nombres:
        b['reemplaza'] = reemplazable_por_defecto(liga)
    if b.get('rivales') is None:
        b['rivales'] = rivales_por_defecto(b, liga)
    b['rivales'] = [r for r in b['rivales'] if r != b['reemplaza']]


def texto_meta(pos_max: int, division: int, n: int, cupo: int) -> tuple:
    """(tipo, texto) del objetivo de liga «quedar entre los pos_max primeros»."""
    if division == 2 and pos_max <= 2:
        return 'ascenso', "Ascender a 1ª división (top 2)"
    if division == 1 and pos_max == 1:
        return 'campeon', "Ser campeón de liga"
    if division == 1 and cupo and pos_max <= cupo:
        return 'copa', f"Clasificar a la copa internacional (top {pos_max})"
    if pos_max >= n - 1:
        return 'salvarse', "No terminar último"
    if pos_max >= n - 2 and division == 1:
        return 'salvarse', "No descender"
    return 'mitad', f"Terminar entre los {pos_max} primeros"


def opciones_objetivo(tipo: str, division: int, n: int = _paises.EQUIPOS_POR_LIGA) -> list:
    """Las metas de liga que se pueden pactar, de la más ambiciosa a la más humilde: [(pos_max, texto)]."""
    from alpha_football.ui.copa_screen import cupos_copa
    cupo = cupos_copa(tipo)
    if division == 2:
        puestos = (2, 4, 6, 9, n - 1)
    else:
        puestos = (1, cupo or 3, 6, 9, n - 2 if _paises.tiene_2a(tipo) else n - 1)
    return [(p, texto_meta(p, division, n, cupo)[1]) for p in sorted({p for p in puestos if p >= 1})]


def puesto_previsto(b: dict, liga) -> int:
    """En qué puesto queda la plantilla por media entre los clubes de la división (sin el reemplazado)."""
    otros = [e for e in liga.equipos if e.nombre != b.get('reemplaza')]
    media = media_objetivo(liga.equipos, b['params']['calidad'], liga.tipo)
    return 1 + sum(1 for e in otros if e.ovr_promedio > media)


def objetivo_sugerido(b: dict, liga) -> int:
    """El puesto que propone la historia para esa plantilla."""
    division, n = b['division'], len(liga.equipos) or 12
    opciones = [p for p, _ in opciones_objetivo(liga.tipo, division, n)]
    if division == 2 and b['historia'] in ('magnate', 'gigante'):
        return 2
    exigencia = b['params']['exigencia']
    meta = puesto_previsto(b, liga) + {1: 1, 2: 0, 3: -2}[exigencia]
    return min(opciones, key=lambda p: (abs(p - meta), p if exigencia == 3 else -p))


def objetivo_de(b: dict, liga) -> int:
    opciones = [p for p, _ in opciones_objetivo(liga.tipo, b['division'], len(liga.equipos) or 12)]
    return b['objetivo'] if b.get('objetivo') in opciones else objetivo_sugerido(b, liga)


def aviso_objetivo(b: dict, liga) -> str:
    """'' si la meta es alcanzable; si no, por qué es soñar."""
    meta, puesto = objetivo_de(b, liga), puesto_previsto(b, liga)
    if puesto - meta >= 3:
        return f"Ojo: por plantilla serías {puesto}º de {len(liga.equipos)}. Esa meta es soñar despierto."
    return ''


def preparar(b: dict, liga):
    """Pone el club nuevo en el sitio del reemplazado, en `liga` (recién cargada, no la de otra pantalla).
    Devuelve (club, club reemplazado)."""
    completar(b, liga)
    idx = next(i for i, e in enumerate(liga.equipos) if e.nombre == b['reemplaza'])
    viejo = liga.equipos[idx]
    club = construir_club(b, liga.equipos, liga.tipo, int(liga.division or b['division']))
    liga.equipos[idx] = club
    liga.calendario = []
    poner_contratos(club, liga, b['historia'])
    pos_max = objetivo_de(b, liga)
    b['meta'] = {'pos_max': pos_max,
                 'texto': dict(opciones_objetivo(liga.tipo, b['division'], len(liga.equipos)))[pos_max]}
    return club, viejo


# ════════════════════════════════════════════════════════════ fundación (ya dentro de la carrera)
def repartir(estado: dict, jugadores: list) -> int:
    """Los jugadores del club que desaparece van cada uno al club del país de nivel más parecido (con la plantilla
    menos llena), así las medias de la liga casi no se mueven y nadie queda duplicado ni libre para el user."""
    from alpha_football.market import nivel_club
    tipo, mi = getattr(estado.get('liga'), 'tipo', ''), estado.get('mi_equipo')
    destinos = []
    for clave in ('primera_division', 'segunda_division'):
        liga = (estado.get(clave) or {}).get(tipo)
        destinos += [e for e in getattr(liga, 'equipos', None) or [] if e is not mi]
    if not destinos:
        return 0
    niveles = {id(e): nivel_club(e) for e in destinos}
    llegados = {id(e): 0 for e in destinos}
    for j in sorted(jugadores, key=lambda j: -j.overall):
        club = min(destinos, key=lambda e: (abs(niveles[id(e)] - j.overall) + 3 * llegados[id(e)],
                                            len(e.jugadores)))
        j.dorsal, j.dorsal_club = 0, ''
        ocupado = {x.id for x in club.jugadores}
        while j.id in ocupado:
            j.id += 100_000
        club.jugadores.append(j)
        llegados[id(club)] += 1
    for e in destinos:
        if llegados[id(e)]:
            e.alineacion_activa = None
    return sum(llegados.values())


def fundar(estado: dict, b: dict, viejo) -> None:
    """Con la carrera ya montada (liga del user y las demás): reparte la plantilla del club que se va, limpia sus
    clásicos y deja la historia en datos_carrera."""
    mi = estado['mi_equipo']
    dc = estado.setdefault('datos_carrera', {})
    repartir(estado, list(viejo.jugadores))
    for clave in ('primera_division', 'segunda_division'):
        for liga in (estado.get(clave) or {}).values():
            for e in liga.equipos:
                if e.rival == viejo.nombre:
                    e.rival = ''
    dc['club_propio'] = {
        'nombre': mi.nombre, 'historia': b['historia'], 'params': dict(b['params']), 'pais': b['pais'],
        'tipo': tipo_de(b), 'division_inicial': b['division'], 'reemplazado': viejo.nombre,
        'rivales': [r for r in b.get('rivales') or [] if r], 'ciudad': mi.ciudad,
        'estadio': str(b.get('estadio') or ''), 'meta': dict(b.get('meta') or {}), 'hitos': [],
    }
    dc['camisetas'] = {'popularidad': popularidad_inicial(b['params']['hinchada'])}
    dc['confianza'] = {1: 85, 2: 70, 3: 55}[b['params']['exigencia']]


def fijar_dinero(estado: dict) -> None:
    """Después de repartir los presupuestos de todos: el saldo del club nuevo es el que elegiste."""
    cp, mi, liga = activo(estado), estado.get('mi_equipo'), estado.get('liga')
    if cp:
        mi.balance = saldo_inicial(liga.tipo, int(liga.division or 1), cp['params']['dinero'])


# ════════════════════════════════════════════════════════════ lo que pesa durante la carrera
def activo(estado: Any) -> Optional[dict]:
    """La historia del club, solo si es el que diriges ahora."""
    try:
        cp = (estado.get('datos_carrera') or {}).get('club_propio')
        if isinstance(cp, dict) and cp.get('nombre') == getattr(estado.get('mi_equipo'), 'nombre', None):
            return cp
    except Exception as e:
        logger.error(f"club propio: {e}")
    return None


def _historia(estado) -> str:
    return (activo(estado) or {}).get('historia', '')


def factor_tope(estado: dict, defecto: float) -> float:
    """Fracción de los ingresos que puede irse en sueldos."""
    return {'magnate': 0.90, 'tacano': 0.55, 'cantera': 0.65, 'barrio': 0.65}.get(_historia(estado), defecto)


def confianza_tras_aviso(estado: dict, defecto: int) -> int:
    cp = activo(estado)
    return {1: 55, 2: 40, 3: 25}[cp['params']['exigencia']] if cp else defecto


def perdona(estado: dict, fallos_financieros: list) -> bool:
    """La directiva tranquila no echa a nadie si las cuentas dan."""
    cp = activo(estado)
    return bool(cp and cp['params']['exigencia'] == 1 and not fallos_financieros)


def meta_liga(estado: dict, temporada: int, pos_max: int, division: int, n: int, cupo: int) -> Optional[tuple]:
    """(tipo, puesto, texto) del objetivo de liga según la historia; None = la regla de siempre."""
    cp = activo(estado)
    if not cp:
        return None
    pactada = cp.get('meta') or {}
    if temporada == 1 and pactada.get('pos_max'):
        meta = int(pactada['pos_max'])
    elif division == 2 and cp['historia'] in ('magnate', 'gigante'):
        meta = 2
    else:
        exigencia = cp['params']['exigencia']
        meta = max(1, pos_max - 1) if exigencia == 3 else min(n - 1, pos_max + 1) if exigencia == 1 else pos_max
    tipo, texto = texto_meta(meta, division, n, cupo)
    return tipo, meta, texto


def objetivo_marca_forzado(estado: dict) -> str:
    return 'valor' if _historia(estado) == 'laboratorio' else ''


def objetivo_juveniles_forzado(estado: dict) -> bool:
    return _historia(estado) == 'cantera'


def ajuste_presupuesto(estado: dict, base: int, temporada: int, saldo_previo: int) -> tuple:
    """(dinero extra o de menos al empezar la temporada, concepto) según la historia."""
    historia = _historia(estado)
    if historia == 'magnate':
        return int(base * 0.35), "Cheque del magnate"
    if historia == 'gigante' and temporada <= 4:
        return -int(base * 0.12), "Cuota de las deudas viejas"
    if historia == 'barrio':
        return int(base * 0.08), "La rifa del barrio"
    if historia == 'tacano' and saldo_previo >= 0:
        return int(base * 0.10), "Premio a las cuentas claras"
    return 0, ''


def piso_popularidad(estado: dict) -> float:
    """La hinchada fiel no se baja del bus."""
    return {'barrio': 40.0, 'gigante': 55.0}.get(_historia(estado), 0.0)


def bonus_cantera(estado: dict, equipo) -> tuple:
    """(media extra, potencial extra, probabilidad de joya) de la cantera del user."""
    cp = activo(estado)
    if not cp or equipo is not estado.get('mi_equipo'):
        return 0, 0, None
    nivel = cp['params']['cantera']
    return (nivel - 3) * 2, (nivel - 3) * 3, {1: 0.02, 2: 0.04, 3: 0.08, 4: 0.13, 5: 0.20}[nivel]


def factor_venta(estado, jugador) -> float:
    """Cuánto más (o menos) ofrecen por tus jugadores."""
    cp = activo(estado) if isinstance(estado, dict) else None
    if not cp:
        return 1.0
    if cp['historia'] == 'laboratorio':
        return 1.2
    if cp['historia'] == 'cantera' and getattr(jugador, 'canterano', '') == cp['nombre']:
        return 1.2
    return 1.0


def factor_ofertas(estado) -> float:
    return 1.5 if isinstance(estado, dict) and _historia(estado) == 'laboratorio' else 1.0


def reemplazado(estado: dict) -> str:
    """El club que ya no existe en esta partida (también si ya te fuiste del que fundaste)."""
    cp = (estado.get('datos_carrera') or {}).get('club_propio')
    return str(cp.get('reemplazado', '')) if isinstance(cp, dict) else ''


# ─────────────────────────────────────────── patrocinadores
# marcas de casa que no están en el catálogo: (marca, rubro, perfil)
MARCAS_DE_CASA = {
    'barrio': (("Panadería La Esquina", "alimentos", "conservadora"), ("Ferretería Don Chucho", "construcción",
               "conservadora"), ("Taller El Turbo", "autos", "equilibrada"), ("Droguería La Fe", "salud",
               "conservadora"), ("Pollos Doña Marta", "comidas", "equilibrada"), ("Confecciones Rosita",
               "ropa deportiva", "conservadora")),
    'cantera': (("Leche La Vaquita", "alimentos", "conservadora"), ("Colegio San Gol", "educación",
                "conservadora"), ("Útiles El Lápiz", "papelería", "equilibrada"), ("Uniformes Recreo",
                "ropa deportiva", "conservadora"), ("Kumis Don Pepe", "bebidas", "conservadora")),
    'datos': (("Algoritmo Cloud", "tecnología", "ambiciosa"), ("Hoja de Cálculo Pro", "programas",
              "equilibrada"), ("Big Dato Bank", "banca", "equilibrada"), ("Apuestica IA", "apuestas", "ambiciosa")),
}
_MARCAS_PREFERIDAS = {
    'grande': ("Fly Emirados", "Riad Air", "Qatar Airguais", "Naik", "Adibas", "EA Siete", "Etihat"),
    'historico': ("Adibas", "Umbrow", "Fly Emirados", "Le Gallo Deportif", "Diadura"),
    'austero': ("Pumba", "Umbrow", "Cappa", "Phila", "Lotte"),
}
# (multiplicador del fijo, reputación comercial)
_PATROCINIO = {'grande': (1.35, 65), 'historico': (1.25, 68), 'datos': (1.05, 55), 'barrio': (0.70, 45),
               'cantera': (0.85, 50), 'austero': (0.85, 42)}


def nivel_patrocinio(cp: dict) -> str:
    tipo = HISTORIAS.get(cp.get('historia'), HISTORIAS['personalizada'])['patrocinio']
    if tipo != 'auto':
        return tipo
    hinchada, dinero = cp['params']['hinchada'], cp['params']['dinero']
    if dinero >= 5 or hinchada >= 5:
        return 'grande'
    if hinchada >= 4:
        return 'historico'
    return 'barrio' if dinero <= 1 else 'austero' if dinero <= 2 or hinchada <= 1 else 'datos'


def marcas_locales(estado: dict) -> list:
    """Las marcas de casa que también le escriben a este club (la panadería insiste)."""
    cp = activo(estado)
    return list(MARCAS_DE_CASA.get(nivel_patrocinio(cp), ())) if cp else []


def patrocinios_iniciales(estado: dict, rng: random.Random) -> Optional[dict]:
    """Los contratos con los que llega el club que fundaste; None si no aplica."""
    cp = activo(estado)
    if not cp:
        return None
    from alpha_football import patrocinios as P
    nivel = nivel_patrocinio(cp)
    mult, rep = _PATROCINIO[nivel]
    catalogo = P.marcas_para(estado)
    propias = list(MARCAS_DE_CASA.get(nivel, ()))
    preferidas = [m for n in _MARCAS_PREFERIDAS.get(nivel, ()) for m in catalogo if m[0] == n]
    resto = [m for m in catalogo if m[2] == ('ambiciosa' if nivel == 'grande' else 'conservadora')]
    rng.shuffle(resto)
    rng.shuffle(propias)
    rng.shuffle(preferidas)
    bolsa = propias + preferidas + resto
    contratos, usados = {}, set()
    for espacio, _peso in P.ESPACIOS:
        # la manga es de la marca de ropa; en las historias sin plata el estadio no tiene nombre de marca
        if espacio == 'estadio' and nivel in ('austero', 'cantera'):
            contratos[espacio] = None
            continue
        ropa = espacio == 'manga'
        marca = next((m for m in bolsa if (m[1] == 'ropa deportiva') == ropa and m[1] not in usados), None) \
            or next((m for m in catalogo if (m[1] == 'ropa deportiva') == ropa and m[1] not in usados), None)
        if marca is None:
            contratos[espacio] = None
            continue
        usados.add(marca[1])
        contratos[espacio] = P._crear_contrato(estado, marca, espacio, rng, rng.randint(1, 3), mult)
    return {'club': cp['nombre'], 'reputacion': rep, 'contratos': contratos, 'ofertas': [], 'sig_id': 0}


# ─────────────────────────────────────────── noticias y correo
def anunciar(estado: dict) -> None:
    """Al fundar: las noticias (la plaza, el rival y la historia) y la bienvenida del presidente."""
    cp = activo(estado)
    if not cp:
        return
    from alpha_football import correo as C, estadios, noticias as N
    mi = estado['mi_equipo']
    h = HISTORIAS[cp['historia']]
    viejo, liga = cp['reemplazado'], estado.get('liga')
    viejo_obj = _Nombrado(viejo)
    rivales = [e for n in cp['rivales'] for e in _clubes(estado) if e.nombre == n]
    try:
        N.publicar(estado, 'otro', N.titular(f"Nace {mi.nombre}: toma la plaza de {viejo}",
                                         f"{mi.nombre_corto} toma la plaza de {viejo}",
                                         f"Club nuevo en la plaza de {viejo}"),
                   f"Se firmó el acta en {mi.ciudad}: {N.negrita(mi.nombre)} debuta en {getattr(liga, 'nombre', 'la liga')} "
                   f"y ocupa el puesto que deja {viejo}. Jugará en {estadios.nombre(estado, mi)}. "
                   f"Los jugadores del club saliente ya se repartieron por otros camerinos.",
                   importancia=5, categoria='club', equipos=[mi, viejo_obj])
        if rivales:
            r = rivales[0]
            frase = {'magnate': "La plata compra jugadores, pero no hinchada.",
                     'cantera': "Que vengan los pelados: aquí los recibimos con guayos de hombre.",
                     'tacano': "Dicen que entrenan a oscuras para ahorrar luz. Suerte.",
                     'gigante': "Los museos se visitan, no se compiten.",
                     'barrio': "Saludos a la señora de la tienda. Que fíe los tres puntos.",
                     'laboratorio': "Que metan el clásico en su hoja de cálculo.",
                     'personalizada': "Bienvenidos. La primera vez duele."}[cp['historia']]
            N.publicar(estado, 'declaracion', N.titular(f"{r.nombre} ya le tiene bronca al recién llegado",
                                                    f"{r.nombre} calienta el primer clásico"),
                       f"Desde {r.ciudad} no tardaron: «{frase}» El primer clásico con {N.negrita(mi.nombre)} "
                       "ya se está calentando.", importancia=4, categoria='general', equipos=[r, mi])
        titular, cuerpo = {
            'magnate': (f"El magnate de {mi.nombre} promete títulos",
                        "Llegó en helicóptero, preguntó dónde se compra la copa y dejó claro que no le gusta esperar."),
            'cantera': (f"{mi.nombre} apuesta por los pelados",
                        "No habrá estrellas compradas: el plan es la escuelita, paciencia y muchos guayos heredados."),
            'tacano': (f"{mi.nombre} anuncia plan de austeridad",
                       "Primer acuerdo de la directiva: el agua se trae de la casa. Aquí no sale un peso de más."),
            'gigante': (f"Vuelve la hinchada: {mi.nombre} agota abonos",
                        "La deuda es grande y la fe más: la tribuna quiere ver al gigante otra vez arriba."),
            'barrio': (f"El barrio entero va con {mi.nombre}",
                       "Rifa, asado y bandera cosida a mano: el club de la esquina ya es el tema de la cuadra."),
            'laboratorio': (f"{mi.nombre} ficha con una hoja de cálculo",
                            "Sus analistas prometen comprar barato, vender caro y no gritarle al árbitro."),
            'personalizada': (f"{mi.nombre}: un club hecho a la medida",
                              "Los fundadores lo armaron a su gusto. Ahora falta que la pelota esté de acuerdo."),
        }[cp['historia']]
        N.publicar(estado, 'economia', titular, cuerpo, importancia=3, categoria='economia', equipos=[mi])
        C.enviar(estado, 'presidente', f"Bienvenido a {mi.nombre}",
                 f"Míster, esto es {mi.nombre}: {h['lema'].lower().rstrip('.')}.\n\n{h['texto']}\n\n"
                 "Nuestra manera de hacer las cosas:\n" + "".join(f"· {p}.\n" for p in h['puntos'])
                 + (f"\nY el clásico es contra {cp['rivales'][0]}. Ese no se negocia." if cp['rivales'] else "")
                 + f"\nLa casa es {estadios.nombre(estado, mi)}. Cuídela.")
    except Exception as e:
        logger.error(f"club propio: no se pudo anunciar la fundación: {e}", exc_info=True)


class _Nombrado:
    """El club que ya no existe, para que la noticia sepa de quién habla."""

    def __init__(self, nombre: str):
        self.nombre = nombre
        self.id = nombre.lower().replace(' ', '_')


def _clubes(estado: dict) -> list:
    return [e for clave in ('primera_division', 'segunda_division')
            for liga in (estado.get(clave) or {}).values() for e in liga.equipos]


def _hito(estado: dict, cp: dict, clave: str, titular: str, cuerpo: str, **kw) -> int:
    """Publica un recuerdo del origen una sola vez."""
    if clave in cp['hitos']:
        return 0
    from alpha_football import noticias as N
    cp['hitos'].append(clave)
    N.publicar(estado, 'otro', titular, cuerpo, importancia=kw.pop('importancia', 4), categoria='general',
               equipos=kw.pop('equipos', [estado.get('mi_equipo')]), **kw)
    return 1


def generar_jornada(estado: dict, rng=None) -> int:
    """Primer triunfo, primer clásico y aniversarios (lo llama noticias.cierre_jornada)."""
    cp = activo(estado)
    if not cp:
        return 0
    from alpha_football import rivalidades as RV
    mi, total = estado['mi_equipo'], 0
    historial = RV._mio(estado)
    if any(h.get('g') for h in historial.values()):
        total += _hito(estado, cp, 'triunfo', f"Primer triunfo de {mi.nombre}",
                       f"Ya hay algo que colgar en la sede: {mi.nombre}, el club que llegó por la plaza de "
                       f"{cp['reemplazado']}, ganó su primer partido. En {mi.ciudad} nadie va a madrugar.")
    rival = next((r for r in cp['rivales'] if historial.get(r, {}).get('pj')), None)
    if rival:
        h = historial[rival]
        como = "lo ganó" if h.get('g') else "lo empató" if h.get('e') else "lo perdió"
        total += _hito(estado, cp, 'clasico', f"Se estrenó el clásico: {mi.nombre} y {rival}",
                       f"El club recién nacido ya jugó su primer clásico y {como}. Desde hoy, contra {rival} "
                       "nada es un amistoso.")
    from alpha_football import estadios
    temporada = int(estado.get('temporada', 1) or 1)
    if temporada > 1:
        anios = temporada - 1
        total += _hito(estado, cp, f"aniversario{anios}",
                       f"{mi.nombre} cumple {anios} {'año' if anios == 1 else 'años'}",
                       f"Hace {anios} {'año' if anios == 1 else 'años'} {mi.nombre} no existía: hoy {mi.ciudad} "
                       f"sopla las velas en {estadios.nombre(estado, mi)} y ya casi nadie pregunta por "
                       f"{cp['reemplazado']}.", importancia=3)
    return total


def noticia_ascenso(estado: dict, movimientos, kw: dict) -> int:
    """El primer ascenso del club que fundaste (lo llama el cierre de temporada de noticias_gen)."""
    cp = activo(estado)
    if not cp or not any(cp['nombre'] in (m.get('ascendidos') or ()) for m in movimientos or ()):
        return 0
    return _hito(estado, cp, 'ascenso', f"Primer ascenso: {cp['nombre']} llega a 1ª",
                 f"Empezó en la plaza de {cp['reemplazado']} y ya toca la puerta grande. {cp['ciudad']} no duerme: "
                 f"{cp['nombre']} jugará en 1ª división.", importancia=5, **kw)
