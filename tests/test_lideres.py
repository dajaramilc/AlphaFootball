# -*- coding: utf-8 -*-
"""El nivel de líder con que llega cada jugador: Neymar siempre es Mariscal, el editor manda y la cinta lo sube."""
import gzip, json, os, sys, tempfile
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, 'tests'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
from alpha_football import capitan as K, edicion as ED, noticias as N  # noqa: E402
from alpha_football.aspecto import normal  # noqa: E402
from alpha_football.models import Jugador  # noqa: E402


def _base():
    """La base de fábrica completa, con las ligas que se suman al cargarla."""
    from alpha_football.ui.editor_datos import cargar_base_datos_inicial
    viejo, e = os.getcwd(), {}
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        with gzip.open(os.path.join(RAIZ, 'alpha_football', 'data', 'base_de_fabrica.json.gz')) as gz, open('alpha_football_edited_db.json', 'wb') as f:
            f.write(gz.read())
        try:
            cargar_base_datos_inicial(e)
        finally:
            os.chdir(viejo)
    return e['edited_db']


BASE = _base()
CLUBES = [e for v in BASE.values() if isinstance(v, list) for e in v if isinstance(e, dict) and 'jugadores' in e]
FICHAS = [d for e in CLUBES for d in e['jugadores']] + BASE['_otros']


def _ney():
    return Jugador.from_dict(next(d for d in FICHAS if d['nombre'] == 'Neymar'))


def test_neymar_siempre_mariscal():
    j = _ney()
    assert K.rango(j) == 4 and K.es_lider(j) and K.nombre_rango(j) == "Mariscal"
    j.pide_salir, j.personalidad = True, 'polemico'
    assert K.rango(j) == 4 and K.liderazgo(j) < 88          # se quiere ir: pesa menos, pero su nivel no se pierde
    j.pide_salir, j.cara, j.nombre, j.apellido = False, normal(_ney().nombre_completo), "Otro", "Nombre"
    assert K.rango(j) == 4                                  # renombrado en el editor sigue siendo él
    j.cinta = K.ALPHA_CINTA
    assert K.rango(j) == K.ALPHA


def test_las_figuras():
    for nombre, n in (('Lionel', 4), ('Cristiano', 4)):
        assert any(d['nombre'] == nombre and K.rango(Jugador.from_dict(d)) >= n for d in FICHAS), nombre


def test_todos_revisados():
    niveles = [K.natural(Jugador.from_dict(d)) for d in FICHAS]
    assert None not in niveles
    assert sum(n >= 3 for n in niveles) < len(niveles) * .1 and niveles.count(4) < 80
    solos = [e['nombre'] for e in CLUBES if not any(K.es_lider(Jugador.from_dict(d)) for d in e['jugadores'])]
    assert not solos, solos                                 # en todo club manda alguien


def test_el_sorteo_ya_no_hace_lideres():
    for d in FICHAS:
        j = Jugador.from_dict({k: v for k, v in d.items() if k != 'personalidad'})
        if K.natural(j) == 0:
            assert not K.es_lider(j), j.nombre_completo


def _callado(**kw):
    d = next(d for d in FICHAS if K._de_la_tabla(f"{d['nombre']} {d['apellido']}", '') == 0 and not d.get('rasgo'))
    return Jugador.from_dict({**d, 'edad': 33, 'mental': 90, **kw})


def test_el_caracter_sorteado_no_hace_lider_pero_ganarselo_si():
    assert K.rango(_callado(personalidad='lider')) == 0 and _callado(personalidad='lider').personalidad == 'normal'
    assert K.rango(_callado(personalidad='lider', cinta=20)) == 1             # se formó con la cinta antes de la tabla
    from alpha_football import entrenamiento as EN
    for fijo in (-1, 0):
        j = _callado(lider_fijo=fijo)
        assert EN._avanzar_especial(j, {'tipo': 'rasgo', 'objetivo': 'lider', 'dias': 9999})
        assert K.rango(j) == 1 and K.rango(Jugador.from_dict(j.to_dict())) == 1


def test_alpha_se_gana_y_no_se_pierde_por_la_media():
    j = _ney()
    j.ataque = j.defensa = j.fisico = j.tecnica = j.mental = 95
    assert K.rango(j) == 4
    j.cinta = K.ALPHA_CINTA
    j.ataque = j.defensa = j.fisico = j.tecnica = 60
    assert K.rango(j) == K.ALPHA


def test_ficha_guardada_no_sale_editada():
    ficha = _callado().to_dict()
    assert ED.valor({}, 'jugadores', ficha, 'lider') is None and not ED.editado({}, 'jugadores', ficha, 'lider')


def test_los_inventados_siguen_como_antes():
    j = Jugador("Inventado", "Sin Tabla", 'MED', 70, 70, 70, 70, 70, rasgo='lider', edad=30)
    assert K.natural(j) is None and K.rango(j) > 0


def test_editor():
    ficha = _ney().to_dict()
    ficha.pop('lider_fijo')
    assert ED.valor({}, 'jugadores', ficha, 'lider') is None
    for n in (0, 2, 5):
        assert ED.fijar({}, 'jugadores', ficha, 'lider', n) == '' and ED.valor({}, 'jugadores', ficha, 'lider') == n
        j = Jugador.from_dict(json.loads(json.dumps(ficha)))
        assert K.rango(j) == n and Jugador.from_dict(j.to_dict()).lider_fijo == n
    ED.fijar({}, 'jugadores', ficha, 'lider', None)
    assert K.rango(Jugador.from_dict(ficha)) == 4
    for malo in ('x', None, True, 99, -7):
        K.rango(Jugador.from_dict({**ficha, 'lider_fijo': malo}))


def test_el_mito_se_escribe_bien():
    assert N.nombrar("Quiere a X ya", "X", "el mito") == "Quiere al mito X ya"
    assert N.nombrar("El gol de X vale", "X", "el mito") == "El gol del mito X vale"
    assert N.nombrar("X vuelve", "X", "el crack") == "El crack X vuelve"
    assert N.nombrar("Quiere a X", "X", "la leyenda") == "Quiere a la leyenda X"


def test_la_explicacion_no_estorba():
    """Al abrir la ficha nada sale señalado, ni con el ratón justo encima; al moverlo, la explicación va arriba a la derecha."""
    import pygame
    tabla = K._de_la_tabla
    import test_capitan as TC                               # apaga la tabla al importarse
    K._de_la_tabla = tabla
    from alpha_football.ui import ficha_jugador as FJ, navegacion as NAV
    e, mi = TC._nueva()
    TC.T.abrir('plantilla_screen', e)
    e['plantilla_sel'], e['plantilla_centrar'], e['plantilla_ficha'] = 0, True, True
    vistos, pinta, raton, pos = [], FJ.dibujar_recuadro, pygame.mouse.get_pos, [(0, 0)]
    FJ.dibujar_recuadro = lambda sc: (vistos.append(FJ._recuadro), pinta(sc))
    pygame.mouse.get_pos = lambda: pos[0]
    try:
        TC.cuadro(e)
        casilla = next(b['rect'] for b in NAV.blancos() if b.get('informa'))
        assert not NAV.enfocado().get('informa')
        e['plantilla_ficha'], pos[0] = False, casilla.center
        TC.cuadro(e)
        e['plantilla_ficha'] = True
        for _ in range(3):
            TC.cuadro(e)
        assert not any(vistos), vistos
        pos[0] = (casilla.centerx + 3, casilla.centery)
        TC.cuadro(e)
        assert vistos[-1] and FJ._marco.width
    finally:
        FJ.dibujar_recuadro, pygame.mouse.get_pos = pinta, raton


if __name__ == '__main__':
    fallos = 0
    for t in [v for k, v in sorted(globals().items()) if k.startswith('test_')]:
        try:
            t()
            print("ok", t.__name__)
        except Exception:
            fallos += 1
            import traceback
            traceback.print_exc()
    sys.exit(1 if fallos else 0)
