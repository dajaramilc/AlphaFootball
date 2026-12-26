"""Editor completo: guardado con copias, deshacer, validación, clubes, copas, marcas y colores, y que lo
editado llegue al juego. Todo ocurre en una carpeta temporal: la base editada de verdad no se toca."""
import sys, os, glob, json, random, shutil, tempfile
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
random.seed(7)

from alpha_football import save, paises, identidad
save.guardar_en_slot = lambda *a, **k: None
from alpha_football.ui import edit_screen as E
from alpha_football.ui import editor_datos as D


def en_temporal(funcion):
    """Corre la prueba dentro de una carpeta temporal (la base editada se lee y escribe ahí)."""
    def envuelta():
        viejo = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            paises._cache_overrides['mtime'] = None
            identidad._PROPIAS.clear()
            try:
                funcion()
            finally:
                os.chdir(viejo)
                paises._cache_overrides['mtime'] = None
                identidad._PROPIAS.clear()
    envuelta.__name__ = funcion.__name__
    return envuelta


def base():
    e = {}
    db = D.cargar_base_datos_inicial(e)
    e['edit_previos'] = set(D.validar(db))
    return e, db


def clic(pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def tecla(k, mod=0, u=''):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=u, mod=mod))


def cuadro(e):
    r = E.render(screen, e)
    pygame.event.clear()
    return r


@en_temporal
def test_guardar_atomico_con_tres_copias_y_restaurar_con_fecha():
    e, db = base()
    for i in range(5):
        db['premier'][0]['balance'] = 1000 + i
        assert D.guardar_base_datos(e), e.get('edit_error')
    leido = lambda r: json.load(open(r, encoding='utf-8'))['premier'][0]['balance']
    assert [leido(D.RUTA_DB + s) for s in ('', '.bak1', '.bak2', '.bak3')] == [1004, 1003, 1002, 1001]
    assert not os.path.exists(D.RUTA_DB + '.bak4') and not os.path.exists(D.RUTA_DB + '.tmp')
    db = D.restaurar_base(e)
    copias = [f for f in glob.glob(D.RUTA_DB + '.*.bak')]
    assert len(copias) == 1 and leido(copias[0]) == 1004
    assert open(D.RUTA_DB, 'rb').read() == D.base_de_fabrica() != b''      # vuelve la base con la que salió el juego
    assert db['premier'][0]['balance'] != 1004


@en_temporal
def test_archivo_viejo_sin_campos_nuevos_abre_y_no_bloquea():
    j = {'nombre': 'A', 'apellido': 'B', 'posicion': 'DEF', 'id': 1}
    json.dump({'premier': [{'nombre': 'Solo', 'jugadores': [j]}]}, open(D.RUTA_DB, 'w'))
    e, db = base()
    assert len(db['premier']) == 12 and db['premier'][0]['nombre'] == 'Solo'
    assert D.guardar_base_datos(e), e.get('edit_error')     # plantilla corta que ya venía así


@en_temporal
def test_validaciones():
    e, db = base()
    a, b = db['premier'][0], db['premier'][1]
    b['nombre'] = a['nombre']
    assert not D.guardar_base_datos(e) and 'repetido' in e['edit_error']
    b['nombre'] = ' '
    assert not D.guardar_base_datos(e) and 'sin nombre' in e['edit_error']
    b['nombre'] = 'Otro Nombre'
    a['jugadores'][0]['dorsal'] = a['jugadores'][1]['dorsal'] = 9
    assert not D.guardar_base_datos(e) and 'dorsal' in e['edit_error']
    a['jugadores'][0]['dorsal'] = 10
    porteros = [j for j in a['jugadores'] if j['posicion'] == 'POR']
    for j in porteros[1:]:
        j['posicion'] = 'DEF'
    assert not D.guardar_base_datos(e) and 'arqueros' in e['edit_error']
    for j in porteros[1:]:
        j['posicion'] = 'POR'
    del a['jugadores'][15:]
    assert any('menos de 16' in m for m in D.validar(db))


@en_temporal
def test_clubes_siempre_doce():
    e, db = base()
    viejo = db['premier'][2]
    plantilla = list(viejo['jugadores'])
    assert D.reemplazar_club(db, 'premier', 2, db['premier'][0]['nombre'], True)      # nombre repetido: no
    assert D.reemplazar_club(db, 'premier', 2, 'Heredero FC', True) == ''
    assert db['premier'][2]['jugadores'] == plantilla and len(db['premier']) == 12
    antes = len(db.get('_otros') or [])
    assert D.reemplazar_club(db, 'premier', 2, 'Nuevos FC', False) == ''
    nuevos = db['premier'][2]['jugadores']
    assert len(nuevos) == 22 and sum(j['posicion'] == 'POR' for j in nuevos) == 3
    assert len(db['_otros']) == antes + len(plantilla)
    ids = [j['id'] for k, v in db.items() if isinstance(v, list)
           for x in v if isinstance(x, dict) for j in x.get('jugadores', [x]) if k != '_dts_libres']
    assert not {j['id'] for j in nuevos} & {j['id'] for j in db['_otros']} and ids
    sube = db['segunda_premier'][0]['nombre']
    baja = db['premier'][2]['nombre']
    assert D.subir_de_2a(db, 'premier', 2, 0)
    assert (db['premier'][2]['nombre'], db['segunda_premier'][0]['nombre']) == (sube, baja)
    assert len(db['premier']) == len(db['segunda_premier']) == 12
    assert D.guardar_base_datos(e), e.get('edit_error')


@en_temporal
def test_no_se_borra_bajo_el_minimo():
    e, db = base()
    club = db['premier'][0]
    while len(club['jugadores']) > D.MINIMO_PLANTILLA:
        i = next(i for i, j in enumerate(club['jugadores']) if j['posicion'] != 'POR')
        assert D.borrar_jugador(club, i) == ''
    assert 'menos de' in D.borrar_jugador(club, 0)


@en_temporal
def test_deshacer_y_aviso_al_salir():
    e = {'edited_db': base()[1], 'edit_seccion': 'clubes'}
    assert cuadro(e) is None
    antes = e['edited_db']['premier'][0]['nombre']
    clic(E.R_EQ_NOMBRE.center); cuadro(e)
    tecla(pygame.K_x, u='x'); cuadro(e)
    tecla(pygame.K_y, u='y'); cuadro(e)
    tecla(pygame.K_RETURN); cuadro(e)
    assert e['edited_db']['premier'][0]['nombre'] == antes + 'xy'
    tecla(pygame.K_ESCAPE); assert cuadro(e) is None and e['edit_modal']['tipo'] == 'salir'
    clic(E.R_M_CANCELAR.center); assert cuadro(e) is None and not e.get('edit_modal')
    tecla(pygame.K_z, pygame.KMOD_CTRL); cuadro(e)
    assert e['edited_db']['premier'][0]['nombre'] == antes             # lo tecleado seguido es un solo paso
    tecla(pygame.K_ESCAPE); assert cuadro(e) == 'menu'                 # ya no hay nada que perder


@en_temporal
def test_restaurar_pide_confirmacion():
    e = {'edited_db': base()[1]}
    cuadro(e)
    D.guardar_base_datos(e)
    clic(E.R_RESTAURAR.center); cuadro(e)
    assert e['edit_modal']['tipo'] == 'restaurar' and os.path.exists(D.RUTA_DB)
    clic(E.R_M_OK.center); cuadro(e)
    assert open(D.RUTA_DB, 'rb').read() == D.base_de_fabrica() and glob.glob(D.RUTA_DB + '.*.bak')


@en_temporal
def test_club_nuevo_y_colores_desde_la_pantalla():
    e = {'edited_db': base()[1]}
    cuadro(e)
    clic(E.R_NUEVO.center); cuadro(e)
    assert e['edit_modal']['tipo'] == 'club_nuevo'
    for c in 'Zeta':
        tecla(ord(c.lower()), u=c); cuadro(e)
    clic(E.R_M_OK.center); cuadro(e)
    club = e['edited_db']['premier'][0]
    assert club['nombre'] == 'Zeta' and not e.get('edit_modal')
    clic(E.rect_swatch(3).center); cuadro(e)
    clic(E.R_COLOR_SECUNDARIO.center); cuadro(e)
    clic(E.R_HEX.center); cuadro(e)
    for c in '12ab9f':
        tecla(ord(c), u=c); cuadro(e)
    assert club['identidad'] == {'principal': E.PALETA[3], 'secundario': '#12AB9F'}
    for pestana in ('jugadores', 'entrenadores', 'ligas', 'marcas'):
        D.cambiar_seccion(e, pestana); assert cuadro(e) is None


@en_temporal
def test_lo_editado_llega_al_juego():
    from alpha_football.models import alineacion_por_defecto
    from alpha_football.ui.menu import load_league_teams, _ligas_por_division
    from alpha_football.ui import copa_screen, league_screen
    from alpha_football import competiciones as CP, patrocinios as P, simulacion
    e, db = base()
    assert D.reemplazar_club(db, 'premier', 3, 'Atlético Editado', False) == ''
    club = db['premier'][3]
    for k, v in (('principal', '#5B2A86'), ('secundario', '#FFD100'), ('diseno', 'banda'), ('dorsal', 23)):
        D.fijar_identidad(club, k, v)
    D.fijar_nombre_copa(db, 'champions', 'La Orejona Pirata')
    D.fijar_nombre_marca(db, 'Naik', 'Naiki Pirata')
    club['patrocinios'] = {'manga': 'Naik'}
    assert D.guardar_base_datos(e), e.get('edit_error')

    assert CP.NOMBRE_COPA['champions'] == 'La Orejona Pirata' == CP.NOMBRE_COPA.get('champions')
    assert any(m[0] == 'Naiki Pirata' for m in P.marcas_de_region('europa'))

    liga = load_league_teams('premier')
    mi = next(x for x in liga.equipos if x.nombre == 'Atlético Editado')
    mi.es_usuario = True
    mi.alineacion_activa = alineacion_por_defecto(mi)
    primeras, segunda = _ligas_por_division(liga, {}, {})
    estado = {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1,
              'alineacion_activa': mi.alineacion_activa, 'primera_division': primeras,
              'segunda_division': segunda, 'datos_carrera': {}, 'historial': [], 'animaciones': False,
              'current_screen': 'league_screen'}
    assert P.datos(estado)['contratos']['manga']['marca'] == 'Naiki Pirata'
    pygame.event.clear(); assert league_screen.render(screen, estado) is None
    identidad.dorsales(mi)
    ficha = identidad.de(mi)
    assert ficha['principal'] == (0x5B, 0x2A, 0x86) == identidad.de('Atlético Editado')['principal']
    assert identidad.figura_de(mi).dorsal == 23 and ficha['diseno'] == 'banda'
    assert identidad.colores_partido(mi, liga.equipos[0])[0] == identidad.color_marcador(ficha)

    hasta = date(2027, 6, 1)
    for _ in range(200):                                  # hasta el primer partido
        r = simulacion.paso(estado, hasta)
        if r['tipo'] != 'dia':
            break
    assert r['tipo'] == 'partido', r

    textos = []
    original = copa_screen.M.texto
    copa_screen.M.texto = lambda s, t, *a, **k: (textos.append(str(t)), original(s, t, *a, **k))[1]
    try:
        copa_screen.iniciar_copas_temporada(estado)
        pygame.event.clear()
        estado['copa_sel'] = 'champions'
        copa_screen.render(screen, estado)
    finally:
        copa_screen.M.texto = original
    assert any('LA OREJONA PIRATA' in t for t in textos), textos[:20]


if __name__ == '__main__':
    TESTS = [v for k, v in list(globals().items()) if k.startswith('test_') and callable(v)]
    fallos = 0
    for t in TESTS:
        try:
            t()
        except Exception as ex:
            fallos += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fallos}/{len(TESTS)} tests pasaron")
    sys.exit(1 if fallos else 0)
