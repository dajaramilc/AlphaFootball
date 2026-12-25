"""v0.4.10.0: nacionalidad real de jugadores y DTs."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402

import json
from alpha_football.data import nacionalidades as N
from alpha_football.data.free_agents import NOMBRES_LIBRES
from alpha_football.data.entrenadores import DT_REALES
from alpha_football import retiros as R
from alpha_football.models import Jugador

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _nombres_base():
    d = json.load(open(os.path.join(RAIZ, 'alpha_football_edited_db.json'), encoding='utf-8'))
    base = {f"{j['nombre']} {j['apellido']}" for v in d.values() if isinstance(v, list)
            for e in v for j in e.get('jugadores', [e])} | {f"{a} {b}" for a, b in NOMBRES_LIBRES}
    from alpha_football.data.internacional import get_pool_champions, get_pool_libertadores
    for eq in get_pool_champions() + get_pool_libertadores():    # banco internacional completo
        base |= {j.nombre_completo for j in eq.jugadores}
    from alpha_football.paises import PAISES, cargar_datos_liga    # los datos de respaldo (sin base editada)
    for pais in PAISES:
        for division in (1, 2):
            liga = cargar_datos_liga(pais['liga_id'], division)
            base |= {j.nombre_completo for eq in getattr(liga, 'equipos', []) for j in eq.jugadores}
    return base


def test_tabla_sin_huerfanos():
    base = {N._norm(n) for n in _nombres_base()}
    huerfanos = [n for n in N.NACIONALIDAD_JUGADOR if N._norm(n) not in base]
    assert len(N.NACIONALIDAD_JUGADOR) >= 600, len(N.NACIONALIDAD_JUGADOR)
    assert len(huerfanos) <= 0.05 * len(N.NACIONALIDAD_JUGADOR), huerfanos[:10]


def test_muestras_conocidas():
    assert N.nacionalidad_real("Thibaut Murois") == "Bélgica"
    assert N.nacionalidad_real("Lisandro El Carnicero") == "Argentina"
    assert N.nacionalidad_real("thibaut  murois") == "Bélgica"        # normalizado
    assert N.nacionalidad_real("Julián Sofoco") == ""                  # inventado


def test_libres_y_dts_cubiertos():
    assert all(N.nacionalidad_real(f"{a} {b}") for a, b in NOMBRES_LIBRES)
    assert all(N.nacionalidad_dt(dt) for dt, _estilo in DT_REALES.values())


def test_asignar_real_local_y_una_sola_vez():
    e = estado_carrera('premier')
    todos = [j for eq in e['liga'].equipos for j in eq.jugadores]
    for j in todos:
        j.nacionalidad = 'Inglaterra'                 # save viejo: todos con el país de la liga
    R.asignar_nacionalidades(e)
    ext = next(j for j in todos if N.nacionalidad_real(f"{j.nombre} {j.apellido}"))
    assert ext.nacionalidad == N.nacionalidad_real(f"{ext.nombre} {ext.apellido}") != 'Inglaterra'
    assert any(j.nacionalidad == 'Inglaterra' for j in todos)
    assert e['datos_carrera']['nac_reales'] is True
    ext.nacionalidad = 'Marte'                        # ya migrado: no se vuelve a pisar
    R.asignar_nacionalidades(e)
    assert ext.nacionalidad == 'Marte'


def test_regen_de_pais_sin_lista_toma_el_del_club():
    viejo = Jugador(nombre="Jean", apellido="Dupont", posicion="DEL", ataque=70, defensa=40, fisico=65,
                    tecnica=70, mental=65, id=991, edad=36, nacionalidad="Japón")
    regen = R.generar_regen(viejo, random.Random(1), 992, set(), pais_club="Inglaterra")
    assert regen.nacionalidad == "Inglaterra"
    viejo.nacionalidad = "Brasil"
    assert R.generar_regen(viejo, random.Random(1), 993, set(), pais_club="Inglaterra").nacionalidad == "Brasil"


def test_pool_internacional_nacionalizado():
    from alpha_football import competiciones as CP
    e = estado_carrera('premier')
    pool = CP._pool(e, 'champions')
    kane = next(j for eq in pool.values() for j in eq.jugadores if j.nombre_completo == "Harry Kane-gol")
    assert kane.nacionalidad == "Inglaterra"
    assert all(j.nacionalidad for eq in pool.values() for j in eq.jugadores)


def test_dts_con_nacionalidad():
    from alpha_football import entrenadores as EN
    e = estado_carrera('premier', idx=5)
    EN.asegurar_dts(e)
    d = EN.dts(e)
    assert all(dt.get('nacionalidad') for dt in d['por_club'].values())
    assert all(dt.get('nacionalidad') for dt in d['libres'])
    pep = next(dt for dt in d['por_club'].values() if dt['nombre'] == "Mikel Artetazo")
    assert pep['nacionalidad'] == "España"
    for dt in d['por_club'].values():                 # save viejo: sin el campo
        dt.pop('nacionalidad')
    EN.asegurar_dts(e)
    assert all(dt.get('nacionalidad') for dt in d['por_club'].values())


def test_club_otros_al_dia():
    """Todos con país, sin repetir a quien ya juega en una liga y sin los que se quitaron."""
    d = json.load(open(os.path.join(RAIZ, 'alpha_football_edited_db.json'), encoding='utf-8'))
    otros = [Jugador.from_dict(j) for j in d['_otros']]
    assert len(otros) >= 250, len(otros)
    sin_pais = [j.nombre_completo for j in otros if not j.nacionalidad]
    assert not sin_pais, sin_pais
    assert max(j.overall for j in otros) < 90, max(otros, key=lambda j: j.overall).nombre_completo
    fuera = {'Diogo Jotas', 'Rodriguez 5 Estrellas'}
    assert not fuera & _nombres_base()
    assert not fuera & set(N.NACIONALIDAD_JUGADOR)


def test_colombianos_en_su_club():
    """James en Nacional, Juanfer y Jackson en Medellín y Montero solo en Boca; nadie dos veces."""
    from alpha_football.data.free_agents import NOMBRES_LIBRES
    d = json.load(open(os.path.join(RAIZ, 'alpha_football_edited_db.json'), encoding='utf-8'))
    donde = {}
    for liga, v in d.items():
        for e in (v if isinstance(v, list) and liga != '_otros' else []):
            for j in e['jugadores']:
                donde.setdefault(f"{j['nombre']} {j['apellido']}", []).append(e['nombre'])
    for j in d['_otros']:
        donde.setdefault(f"{j['nombre']} {j['apellido']}", []).append('Otros')
    for nombre, club in (('James Rodriguez-vidrio', 'Narconal'), ('Juanfer Quintero Panza', 'Poderoso de la Montaña Rusa'),
                         ('Jackson Chachachá', 'Poderoso de la Montaña Rusa'), ('Alvaro Montero Montaña', 'Boca Grande'),
                         ('Juan Guillermo Cuadradito', 'Pobres Vagos'), ('Brayan Rovin', 'Junior daddy'),
                         ('Francisco Calvo-calvete', 'Junior daddy'), ('Daniel Ruido', 'Pobres Vagos')):
        assert donde.get(nombre) == [club], (nombre, donde.get(nombre))
        assert tuple(nombre.split(' ', 1)) not in NOMBRES_LIBRES, nombre
    assert 'Alvaro Montonero' not in donde
    vagos = next(e for e in d['betplay'] if e['nombre'] == 'Pobres Vagos')
    assert sum(j['posicion'] == 'POR' for j in vagos['jugadores']) == 3
    ids = [j['id'] for l, v in d.items() if isinstance(v, list) and l not in ('champions', 'libertadores')
           for e in v for j in e.get('jugadores', [])] + [j['id'] for j in d['_otros']]
    nuevos = [j['id'] for e in d['betplay'] for j in e['jugadores'] if j['apellido'] in ('Rodriguez-vidrio', 'Chachachá', 'Burradas', 'Hoguera')]
    assert len(nuevos) == 4 and all(ids.count(i) == 1 for i in nuevos), nuevos


def test_liga_colombiana_completa():
    """Plantillas 2027-I: cada club con gente en todas las líneas, sin ids ni nombres repetidos en la liga."""
    d = json.load(open(os.path.join(RAIZ, 'alpha_football_edited_db.json'), encoding='utf-8'))
    ids, nombres = [], []
    for e in d['betplay']:
        js = e['jugadores']
        assert 20 <= len(js) <= 27, (e['nombre'], len(js))
        for pos, minimo in (('POR', 2), ('DEF', 6), ('MED', 5), ('DEL', 3)):
            assert sum(j['posicion'] == pos for j in js) >= minimo, (e['nombre'], pos)
        assert all(j['nacionalidad'] for j in js), e['nombre']
        ids += [j['id'] for j in js]
        nombres += [f"{j['nombre']} {j['apellido']}" for j in js]
    assert len(set(ids)) == len(ids) and len(set(nombres)) == len(nombres)
    assert not set(nombres) & {f"{j['nombre']} {j['apellido']}" for j in d['_otros']}



def test_segundas_y_copas_al_dia():
    """Segundas de América y Europa y banco de copas: plantillas completas, sin nadie en dos clubes, y la
    Católica de Ecuador ya no lleva la plantilla de la chilena."""
    from alpha_football.data.internacional import RELLENO_CHAMPIONS, RELLENO_LIBERTADORES
    d = json.load(open(os.path.join(RAIZ, 'alpha_football_edited_db.json'), encoding='utf-8'))
    donde = {}
    for liga, v in d.items():
        if not isinstance(v, list) or liga == '_otros':
            continue
        banco = {'champions': RELLENO_CHAMPIONS, 'libertadores': RELLENO_LIBERTADORES}.get(liga)
        for e in v:
            if banco is not None and e['nombre'] not in banco:
                continue
            js = e['jugadores']
            for j in js:
                donde.setdefault(f"{j['nombre']} {j['apellido']}", []).append(e['nombre'])
            if liga.startswith('segunda_') or banco is not None:
                assert 20 <= len(js) <= 27, (e['nombre'], len(js))
                for pos, minimo in (('POR', 2), ('DEF', 6), ('MED', 5), ('DEL', 3)):
                    assert sum(j['posicion'] == pos for j in js) >= minimo, (e['nombre'], pos)
                assert all(15 <= j['edad'] <= 45 and 40 <= j['overall'] <= 90 for j in js), e['nombre']
            if liga != '_otros' and len(js) >= 18:       # la resistencia no se copia del primero de la lista
                r = [j.get('resistencia') or 0 for j in js]
                assert all(r.count(x) <= len(js) / 3 for x in set(r) if x), (e['nombre'], r)
    for j in d['_otros']:
        donde.setdefault(f"{j['nombre']} {j['apellido']}", []).append('Otros')
    assert not {n: c for n, c in donde.items() if len(c) > 1}
    for club in RELLENO_CHAMPIONS:
        assert any(e['nombre'] == club for e in d['champions']), club
    catolica = next(e for e in d['ecuador'] if e['nombre'] == 'Universidad Catolica Atea')
    assert sum(j['nacionalidad'] == 'Ecuador' for j in catolica['jugadores']) >= 15


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fail = 0
    for t in TESTS:
        try:
            t()
        except Exception as ex:
            fail += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    if fail:
        sys.exit(1)
