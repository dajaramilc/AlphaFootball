# -*- coding: utf-8 -*-
"""Campos ampliados del editor: fijar, guardar, cargar y ver el efecto en una carrera nueva."""
import os
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
os.chdir(tempfile.mkdtemp(prefix='edicion_'))      # la base editada se escribe aquí, nunca en la del jugador

from alpha_football import ambiente, aspecto, ciudad, edicion as E, estadios  # noqa: E402
from alpha_football import competiciones, mercado_ia, paises, voluntad  # noqa: E402
from alpha_football.data.clasicos import es_clasico  # noqa: E402
from alpha_football.models import Equipo, alineacion_por_defecto  # noqa: E402
from alpha_football.ui import editor_datos as D, escudos  # noqa: E402
from alpha_football.ui.menu import _ligas_por_division, load_league_teams  # noqa: E402

fallas = []


def ok(cond, que):
    if not cond:
        fallas.append(que)
        print("FALLA:", que)


def carrera():
    liga = load_league_teams('premier')
    _ligas_por_division(liga, {}, {})
    return liga


def foto(liga):
    return [(e.nombre, e.ciudad, e.estrellas, e.rival, estadios.propio_original(e), escudos.ficha(e),
             ciudad.niveles_de_club(e, 'premier', 1), sorted((j.id, j.puesto, j.cinta, j.salario) for j in e.jugadores if j.id in EN_BASE.get(e.nombre, ())))
            for e in liga.equipos]


estado = {}
db = D.cargar_base_datos_inicial(estado)
D.escribir_json(D.RUTA_DB, db)
EN_BASE = {e['nombre']: {j['id'] for j in e['jugadores']} for e in db['premier']}
de_fabrica = foto(carrera())

club, otro = db['premier'][0], db['premier'][5]
original, ids = club['nombre'], [j['id'] for j in club['jugadores']]
jugador = club['jugadores'][3]
CLUB = {'ciudad': 'Quito', 'nombre_corto': 'Corto', 'estrellas': 1.5, 'estilo': 'choloismo', 'formacion': '3-5-2',
        'capitan': ids[2], 'cobra_libres': ids[4], 'cobra_corners': ids[5], 'estadio': 'La Caldera',
        'obra_academia': 5, 'obra_estadio': 1, 'clima': 'lluvia', 'rivales': [otro['nombre']],
        'escudo_forma': list(escudos.SILUETAS)[1], 'escudo_motivo': 'estrella', 'pantalon': '#C8102E'}
for k, v in CLUB.items():
    ok(E.fijar(db, 'clubes', club, k, v) == '', f"no quedó {k}")
    ok(E.editado(db, 'clubes', club, k) and E.valor(db, 'clubes', club, k) == v, f"{k} no se lee")
for k, v in {'puesto': 'DC', 'puestos_sec': ['ED'], 'cinta': 80, 'cara_pelo': 'afro', 'cara_extras': ['gafas']}.items():
    ok(E.fijar(db, 'jugadores', jugador, k, v) == '', f"no quedó {k}")
    ok(E.valor(db, 'jugadores', jugador, k) == v, f"{k} no se lee")
ok(E.fijar(db, 'dts', club, 'cara_pelo', 'mohicano') == '', "cara del DT")
libre = {'nombre': 'Libre Raro', 'estilo': 'anchelottismo', 'calif': 50}
db['_dts_libres'] = [libre]
ok(E.fijar(db, 'dts', libre, 'cara_pelo', 'rastas') == '', "cara del DT libre")
for k, v in {'sueldos': 3.0, 'presupuesto': 2.0, 'premio': 999, 'cupos': 2}.items():
    ok(E.fijar(db, 'ligas', 'premier', k, v) == '' and E.valor(db, 'ligas', 'premier', k) == v, f"liga {k}")

# fuera de rango
for s, f, k, v in (('clubes', club, 'estrellas', 9.0), ('clubes', club, 'estadio', 'x' * 30), ('clubes', club, 'capitan', -5),
                   ('clubes', club, 'rivales', ['No existe']), ('jugadores', jugador, 'cinta', 5000),
                   ('ligas', 'premier', 'cupos', 40), ('clubes', club, 'inventado', 1)):
    ok(E.fijar(db, s, f, k, v) != '', f"aceptó {k}={v!r}")
ok(E.problemas(db) == [], f"problemas: {E.problemas(db)}")

# club renombrado: nada de lo que va por nombre se pierde
segundo = db['premier'][1]
antes_2 = Equipo.from_dict(segundo)
segundo['nombre_original'], segundo['nombre'] = segundo['nombre'], 'Wolverhampton Metropolitano W'
r = Equipo.from_dict(segundo)
ok(estadios.propio_original(r) == estadios.propio_original(antes_2), "el renombrado perdió su estadio")
ok(escudos.ficha(r) == escudos.ficha(antes_2), "el renombrado perdió su escudo")
ok(ciudad.niveles_de_club(r, 'premier', 1) == ciudad.niveles_de_club(antes_2, 'premier', 1), "perdió su ciudad")
ok(D.dt_efectivo(segundo)[0] == D.dt_efectivo(antes_2.to_dict() | {'nombre_original': ''})[0], "perdió su técnico")

D.escribir_json(D.RUTA_DB, db)
paises._cache_overrides['mtime'] = None
liga = carrera()
mi = liga.equipos[0]
j = next(x for x in mi.jugadores if x.id == jugador['id'])
ok(mi.ciudad == 'Quito' and mi.corto == 'Corto' and mi.estrellas == 1.5, "ciudad, corto o prestigio")
ok(mi.estilo_dt == 'choloismo' and mi.extras.get('estilo'), "estilo")
ok(alineacion_por_defecto(mi).formacion == '3-5-2', "formación")
ok((mi.capitan, mi.cobra_libres, mi.cobra_corners) == (ids[2], ids[4], ids[5]), "capitán y cobradores")
ok(estadios.nombre({}, mi).endswith('La Caldera') or estadios.propio_original(mi) == 'La Caldera', "estadio")
niveles = ciudad.niveles_de_club(mi, 'premier', 1)
ok(niveles['academia'] == 5 and niveles['estadio'] == 1, "obras")
ok(any(ambiente.clima_de({}, mi, liga.equipos[3], __import__('random').Random(i)) == 'altura' for i in range(3)), "altura")
mi.ciudad = 'Londres'
lluvias = sum(ambiente.clima_de({}, mi, liga.equipos[3], __import__('random').Random(i)) == 'lluvia' for i in range(200))
ok(lluvias > 100, f"clima: {lluvias}")
rival = next(e for e in liga.equipos if e.nombre == otro['nombre'])
ok(es_clasico(mi, rival) and es_clasico(rival, mi), "clásico")
ok(sum(es_clasico(mi, e) for e in liga.equipos[1:]) == 1, "quedaron clásicos de fábrica")
ok(escudos.ficha(mi)[0] == CLUB['escudo_forma'] and escudos.ficha(mi)[2] == 'estrella', "escudo")
ok(j.puesto == 'DC' and j.posicion == 'DEL' and j.puestos_sec == ['ED'] and j.cinta == 80, "puesto y cinta")
ok(aspecto.de(j)['pelo'] == 'afro' and 'gafas' in aspecto.de(j)['extras'], "cara del jugador")
ok(Equipo.from_dict(mi.to_dict()).extras == mi.extras and Equipo.from_dict(mi.to_dict()).jugadores[3].aspecto, "la partida no lo guarda")
from types import SimpleNamespace  # noqa: E402
for nombre, pelo in ((D.dt_efectivo(club)[0], 'mohicano'), ('Libre Raro', 'rastas')):
    if nombre:
        ok(aspecto.de(SimpleNamespace(id='x', nombre_completo=nombre, nacionalidad='', edad=0, cara=''))['pelo'] == pelo,
           f"cara del DT {nombre}")
ok(paises.factor_sueldo('premier') == 3.0 and voluntad.sueldo_liga('premier', 1) == 3.0, "sueldos")
ok(paises.tabla_bonos('premier')[0] == 999, "premio")
base_p = [mercado_ia.presupuesto_realista('premier', 1, 3.0, __import__('random').Random(1))]
paises_dos = base_p[0]
ok(paises_dos > mercado_ia.presupuesto_realista('laliga', 1, 3.0, __import__('random').Random(1)) * 1.5, "presupuesto")
ok(competiciones.economia_editada('premier', 'cupos', 5, 1, 7) == 2, "cupos")

# un valor dañado se ignora y no tumba la carga
d = dict(club, extras={'formacion': 'xx', 'obras': 'nada', 'clima': 3, 'estadio': 'La Caldera'}, capitan='x', rivales_extra=5)
d['jugadores'] = [dict(club['jugadores'][0], aspecto='roto')] + club['jugadores'][1:]
e = Equipo.from_dict(d)
ok(e.nombre == original and e.extras == {'estadio': 'La Caldera'} and e.capitan == 0 and not e.jugadores[0].aspecto, "dañado")
ok(E.problemas({'premier': [d]}), "no avisa lo dañado")

# volver al de fábrica
for k in CLUB:
    E.fijar(db, 'clubes', club, k, None)
for k in ('puesto', 'puestos_sec', 'cinta', 'cara_pelo', 'cara_extras'):
    E.fijar(db, 'jugadores', jugador, k, None)
E.fijar(db, 'dts', club, 'cara_pelo', None)
E.fijar(db, 'dts', libre, 'cara_pelo', None)
db.pop('_dts_libres')
for k in ('sueldos', 'presupuesto', 'premio', 'cupos'):
    E.fijar(db, 'ligas', 'premier', k, None)
segundo['nombre'] = segundo.pop('nombre_original')
ok('_ligas' not in db and 'extras' not in club and '_fabrica' not in club and 'aspecto' not in jugador, "quedaron restos")
D.escribir_json(D.RUTA_DB, db)
paises._cache_overrides['mtime'] = None
ahora = foto(carrera())
ok(ahora == de_fabrica, f"volver al de fábrica no deja el juego de hoy: "
   f"{[a[0] for a, b in zip(ahora, de_fabrica) if a != b]}")

print("OK" if not fallas else f"{len(fallas)} FALLAS")
sys.exit(1 if fallas else 0)
