"""Listas con memoria, lectura fácil, explicaciones, copias, nombres de copa, letra de la copa y volumen."""
import sys, os, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import audio, save
from alpha_football.models import EstadoJuego, alineacion_por_defecto
from alpha_football.ui import manga as M, menu, menu_pasos, explicaciones
from alpha_football.ui import options_screen as O, buscador_screen as B

audio._PREFS_PATH = os.path.join(tempfile.mkdtemp(), 'preferencias.json')


def click(pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def key(k):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=''))


def carrera():
    liga = menu.load_league_teams('premier')
    mi = liga.equipos[0]
    mi.alineacion_activa = alineacion_por_defecto(mi)
    return {'liga': liga, 'mi_equipo': mi, 'equipos': liga.equipos, 'temporada': 1, 'historial': [],
            'datos_carrera': {}}


def test_listas_recuerdan_y_se_olvidan_al_cargar():
    e = carrera()
    pygame.event.clear(); B.render(screen, e)
    click(B.R_SOLO_LIBRES.center); B.render(screen, e)
    key(pygame.K_DOWN); B.render(screen, e)
    antes = (dict(e['busq']['filtros']), e['busq']['sel'])
    key(pygame.K_ESCAPE); assert B.render(screen, e) == 'league_screen'
    pygame.event.clear(); B.render(screen, e)
    assert (e['busq']['filtros'], e['busq']['sel']) == antes and antes[1] == 1
    from alpha_football.ui import league_screen as L
    e['contratos_scroll'], e['plantilla_sel'] = 3, 5
    L._abrir(e, 'contratos'); assert e['plantilla_sel'] == 5
    e.update(fav={'sel': 2}, plantilla_orden=('edad', True), hist_pases_scroll=9, stats_tab='asistencias',
             animaciones=False)
    cargado = EstadoJuego.from_dict({'ligas': [e['liga'].to_dict()], 'equipo_usuario_id': e['mi_equipo'].id})
    assert menu._aplicar_estado_cargado(e, cargado)
    for k in ('busq', 'fav', 'plantilla_orden', 'contratos_scroll', 'hist_pases_scroll', 'stats_tab'):
        assert k not in e, k
    assert e['animaciones'] is False          # los ajustes del jugador sí se quedan


def test_lectura_facil_en_opciones():
    e = carrera()
    r = O.rects_opciones()
    ancho = M.fuente(15).size('Lectura fácil')[0]
    alto = M.fuente(15).get_linesize()
    for clave in ('texto_grande', 'daltonicos', 'animaciones', 'explicaciones'):
        click(r[clave].center); O.render(screen, e)
    p = audio.cargar_preferencias()
    assert p['texto_grande'] and p['daltonicos'] and not p['animaciones'] and not p['explicaciones']
    assert M.LECTURA == {'texto_grande': True, 'daltonicos': True, 'quieto': True}
    assert M.fuente(15).size('Lectura fácil')[0] > ancho and M.fuente(15).get_linesize() == alto
    assert not explicaciones.activas(e)
    screen.fill(M.PAPEL); M.barra(screen, (10, 10, 200, 20), 20)
    assert {tuple(screen.get_at((x, 20)))[:3] for x in range(10, 50)} == {M.ROJO, M.PAPEL}
    for clave in ('texto_grande', 'daltonicos', 'animaciones', 'explicaciones'):
        click(r[clave].center); O.render(screen, e)
    assert M.LECTURA == {'texto_grande': False, 'daltonicos': False, 'quieto': False}
    assert M.fuente(15).size('Lectura fácil')[0] == ancho and explicaciones.activas(e)


def test_volumen_por_teclas_se_guarda():
    leer = pygame.event.get
    import main
    pygame.event.get = leer          # main lo cambia por la cola del cuadro
    audio.set_volume(0.5)
    main.procesar_eventos_volumen({}, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_MINUS, mod=0)])
    assert abs(audio.cargar_preferencias()['volumen'] - 0.4) < 1e-6


def test_explicaciones_en_finanzas_y_objetivos():
    from alpha_football.ui import finanzas_screen as F, objetivos_screen as Ob
    for pantalla, claves in ((F, {'presupuesto', 'calificacion_dt'}),
                             (Ob, {'confianza', 'calificacion_dt', 'presupuesto'})):
        explicaciones._zonas.clear(); pygame.event.clear()
        assert pantalla.render(screen, carrera()) is None
        assert claves <= {c for _r, c in explicaciones._zonas}, pantalla.__name__


def test_copias_listar_y_volver():
    antes = os.getcwd()
    os.chdir(tempfile.mkdtemp())          # la carpeta de partidas es relativa: nada toca las de verdad
    try:
        _probar_copias()
    finally:
        os.chdir(antes)


def _probar_copias():
    for t in (1, 2):
        save.guardar_en_slot(EstadoJuego.from_dict({'temporada': t, 'datos_carrera': {'calendario': {'dia': str(t)}}}),
                             1, f'Partida T{t}')
    assert save.copias(1), "sin copia tras cambiar el día"
    e = {'menu_step': 'load_slots', 'music_started': True}      # sin arrancar el audio
    click(menu_pasos.rects_copias()[0].center); menu.render(screen, e)
    assert e['copias_slot'] == 1
    click(menu_pasos.rect_copia(0).center); menu.render(screen, e)
    assert e['copia_elegida'] == 1
    key(pygame.K_ESCAPE); menu.render(screen, e)
    assert 'copia_elegida' not in e and save.cargar_slot(1).temporada == 2       # cancelar no toca nada
    click(menu_pasos.rect_copia(0).center); menu.render(screen, e)
    click(menu_pasos.R_COPIA_SI.center); menu.render(screen, e)
    assert 'copias_slot' not in e and save.cargar_slot(1).temporada == 1


def test_nombres_de_copa_editados():
    from alpha_football import logros, paises
    from alpha_football.ui import ayuda
    orig = paises._overrides
    paises._overrides = lambda clave='ligas': {'champions': 'Orejona', 'libertadores': 'La Gloria'} if clave == 'copas' else {}
    try:
        desc = next(f['descripcion'] for f in logros.para_overlay(carrera()) if f['id'] == 'rey_continental')
        assert 'Orejona' in desc and 'La Gloria' in desc
        assert 'Orejona' in ayuda._copas('o')
    finally:
        paises._overrides = orig


def test_copa_sin_letra_menor_de_14():
    from alpha_football import competiciones as CP
    from alpha_football.ui import copa_screen as C
    e = carrera(); C.sincronizar_copa_user(e)
    pedidos, orig = [], M.texto

    def espia(screen_, t, pos, px=18, *a, **k):
        r = orig(screen_, t, pos, px, *a, **k)
        pedidos.append(min(px, a[5] if len(a) > 5 else px))
        return r
    M.texto = espia
    try:
        for tipo in ('champions', 'libertadores'):
            c = CP.copa(e, tipo)
            C.dibujar_llaves(screen, C.R_CONTENIDO, c, '', False)
            C.dibujar_llaves(screen, C.R_CONTENIDO, c, '', True)
            C.dibujar_partidos(screen, C.R_CONTENIDO, c, '', 0)
    finally:
        M.texto = orig
    assert pedidos and min(pedidos) >= 14


TESTS = [v for k, v in list(globals().items()) if k.startswith('test_')]

if __name__ == '__main__':
    fail = 0
    for t in TESTS:
        try:
            t()
            print(f"  {t.__name__}: OK")
        except Exception as ex:
            fail += 1
            import traceback; traceback.print_exc()
            print(f"  {t.__name__}: FAIL - {ex}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    sys.exit(1 if fail else 0)
