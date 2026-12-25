# -*- coding: utf-8 -*-
"""Pantalla de inicio «Noche de estadio»: Continuar con y sin partidas, a dónde lleva cada opción, teclado y mouse,
los turnos de los doce jugadores, la entrada tras la intro y qué pasa si falta un clip. No toca las partidas reales."""
import sys, os, json, shutil, tempfile, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import logging
logging.disable(logging.ERROR)
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import audio, save
from alpha_football.models import EstadoJuego
from alpha_football.ui import inicio as N, intro, menu as M, ayuda

CLIPS = N.CARPETA
prefs = {}
audio.cargar_preferencias = lambda: {**audio._PREFS_DEFECTO, **prefs}
_cargar, _listar = save.cargar_slot, save.listar_slots
save.cargar_slot = lambda n: _cargar(n, save.CARPETA_SLOTS)
save.listar_slots = lambda: _listar(save.CARPETA_SLOTS)
TODAS = ['nueva', 'cargar', 'amistoso', 'torneo', 'retos', 'editor', 'opciones', 'salir']


class Reloj:
    t = 0.0

    def __call__(self):
        return self.t


def carpeta_partidas():
    save.CARPETA_SLOTS = tempfile.mkdtemp()
    return Path(save.CARPETA_SLOTS)


def guardar(carpeta, slot, fecha, equipo_idx=0, temporada=1, jornada=1):
    liga = M.load_league_teams('premier')
    liga.jornada_actual = jornada
    mi = liga.equipos[equipo_idx]
    e = EstadoJuego.from_dict({'ligas': [liga.to_dict()], 'equipo_usuario_id': mi.id, 'liga_usuario_id': liga.tipo,
                               'temporada': temporada})
    save.guardar_en_slot(e, slot, f'Partida {slot}', str(carpeta))
    ruta = carpeta / f'slot_{slot}.json'
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    datos['meta']['fecha_guardado'] = fecha
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')
    return mi.nombre


def cuadro(e, *teclas, clic=None):
    """Un cuadro del menú con esas teclas pulsadas."""
    pygame.event.clear()
    for k in teclas:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=''))
    if clic:
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=clic))
    return M.render(screen, e)


def nuevo():
    return {'menu_step': 'main', 'music_started': True}


def acciones(e):
    return [o[2] for o in e['_inicio']['opciones']]


def test_sin_partidas_empieza_en_nueva():
    carpeta_partidas()
    e = nuevo()
    cuadro(e)
    assert acciones(e) == TODAS and e['menu_foco'] == 0
    assert e['_inicio']['opciones'][1][1] == "No hay partidas guardadas"
    print("  test_sin_partidas_empieza_en_nueva: OK")


def test_continuar_carga_la_mas_reciente():
    c = carpeta_partidas()
    guardar(c, 1, '2026-12-01T10:00:00+00:00')
    club = guardar(c, 3, '2026-12-20T10:00:00+00:00', equipo_idx=4, temporada=2, jornada=8)
    guardar(c, 4, '2026-12-19T10:00:00+00:00', equipo_idx=2)
    os.utime(c / 'slot_1.json')                      # manda la fecha guardada, no la del archivo
    e = nuevo()
    cuadro(e)
    assert acciones(e) == ['continuar'] + TODAS
    assert e['_inicio']['opciones'][0][1] == f"{club}, temporada 2, jornada 8"
    assert e['_inicio']['opciones'][2][1] == "Tres partidas guardadas"
    assert cuadro(e, pygame.K_RETURN) == 'league_screen'
    assert e['mi_equipo'].nombre == club and e['temporada'] == 2 and e['slot_activo'] == 3
    print("  test_continuar_carga_la_mas_reciente: OK")


def test_partida_vieja_o_danada():
    c = carpeta_partidas()
    guardar(c, 1, '2026-12-01T10:00:00+00:00')
    (c / 'slot_2.json').write_text('{"estado": {', encoding='utf-8')            # a medias: no cuenta
    datos = json.loads((c / 'slot_1.json').read_text(encoding='utf-8'))
    datos.pop('meta')
    (c / 'slot_5.json').write_text(json.dumps(datos), encoding='utf-8')         # sin cabecera: vale la del archivo
    assert [p['slot'] for p in save.partidas_recientes()] == [5, 1]
    datos['estado']['temporada'] = 77                                           # no pasa la suma de control
    (c / 'slot_5.json').write_text(json.dumps(datos), encoding='utf-8')
    e = nuevo()
    cuadro(e)
    assert cuadro(e, pygame.K_RETURN) is None and e['menu_step'] == 'main' and e['menu_error']
    cuadro(e)
    print("  test_partida_vieja_o_danada: OK")


def test_cada_opcion_lleva_a_su_pantalla():
    carpeta_partidas()
    destinos = {'nueva': (None, 'select_country'), 'cargar': (None, 'load_slots'),
                'amistoso': (None, 'amistoso_country'), 'editor': ('edit_screen', 'main'),
                'torneo': ('torneo_libre_screen', 'main'), 'retos': ('retos_screen', 'main'),
                'opciones': ('options_screen', 'main'), 'salir': (None, 'main')}
    for i, accion in enumerate(TODAS):
        for modo in ('teclado', 'clic'):
            e = nuevo()
            cuadro(e)
            pygame.event.clear()
            sale = cuadro(e, *[pygame.K_DOWN] * i, pygame.K_RETURN) if modo == 'teclado' else \
                cuadro(e, clic=N.rect_opcion(i).center)
            assert (sale, e['menu_step']) == destinos[accion], (accion, modo, sale, e['menu_step'])
            assert bool(pygame.event.get(pygame.QUIT)) == (accion == 'salir')
            if accion == 'opciones':
                assert e['options_return'] == 'menu'
    print("  test_cada_opcion_lleva_a_su_pantalla: OK")


def test_teclado_y_mouse():
    carpeta_partidas()
    e = nuevo()
    cuadro(e)
    cuadro(e, pygame.K_UP)
    assert e['menu_foco'] == 7                       # da la vuelta
    cuadro(e, pygame.K_DOWN)
    assert e['menu_foco'] == 0
    assert cuadro(e, pygame.K_ESCAPE) is None and e['menu_foco'] == 7 and not pygame.event.get(pygame.QUIT)
    real = pygame.mouse.get_pos
    try:
        pygame.mouse.get_pos = lambda: N.rect_opcion(2).center
        cuadro(e)
        assert e['menu_foco'] == 2
        cuadro(e, pygame.K_DOWN)                     # el mouse quieto no pelea con las flechas
        assert e['menu_foco'] == 3
    finally:
        pygame.mouse.get_pos = real
    print("  test_teclado_y_mouse: OK")


def test_no_se_repiten_jugadas():
    t = N.Turnos(N.Clips(CLIPS))
    assert len(t.clips.lista) == 12
    t.clips.pedir = lambda claves: None
    vistas, reloj = [t.turno], 0.0
    while len(vistas) < 48:
        reloj += 0.1
        t.pintar(screen, reloj, False)
        if t.turno != vistas[-1]:
            vistas.append(t.turno)
    for i in range(0, 48, 12):
        assert set(vistas[i:i + 12]) == set(range(12)), vistas[i:i + 12]
    print("  test_no_se_repiten_jugadas: OK")


def test_corte_entre_jugadores():
    t = N.Turnos(N.Clips(CLIPS))
    pedidos = []
    t.clips.pedir = pedidos.append
    primero, dura = t.turno, t.clips.lista[t.turno]['dura']
    t.pintar(screen, dura - 0.01, False)
    t.pintar(screen, dura + 0.01, False)
    assert t.antes == primero and t.turno != primero
    sale = []
    for k in range(15):
        t.pintar(screen, dura + 0.01 + k * 0.1, False)
        sale += [min(n for i, n in pedidos[-1] if i == primero)]
    assert sale == sorted(sale) and sale[-1] - sale[0] >= 10, sale         # el que sale se sigue moviendo
    color = pygame.Color(t.clips.lista[t.turno]['color'])
    t.pintar(screen, dura + 0.01 + N.PASO / 2, False)
    x = round(N._mezcla(1500, 400, 0.5)) - 85
    assert screen.get_at((x - 23, 360)) == color
    t.pintar(screen, dura + 0.02 + N.PASO, False)
    assert all(i != primero for i, _n in pedidos[-1])
    print("  test_corte_entre_jugadores: OK")


def _esperar(clips, clave):
    clips.pedir([clave])
    limite = time.monotonic() + 10
    while clave not in clips._listos and time.monotonic() < limite:
        time.sleep(0.01)
    return clips.dame(*clave)


def test_falta_un_clip():
    carpeta_partidas()
    N.CARPETA = Path(tempfile.mkdtemp()) / 'inicio'
    shutil.copytree(CLIPS, N.CARPETA)
    (N.CARPETA / 'clip_03.zip').unlink()
    (N.CARPETA / 'clip_04.zip').write_bytes(b'no es un zip')
    try:
        clips = N.Clips(N.CARPETA)
        for i in (3, 4):
            assert _esperar(clips, (i, 0)) is clips.estadio
        assert _esperar(clips, (5, 0)) is not clips.estadio
        for vacia in (False, True):                  # y sin ningún archivo tampoco se cae
            if vacia:
                N.CARPETA = Path(tempfile.mkdtemp())
                N._logo.cache_clear()
            e = nuevo()
            cuadro(e)
            time.sleep(0.05)
            cuadro(e)
            cuadro(e, pygame.K_DOWN, pygame.K_RETURN)
            assert e['menu_step'] == 'load_slots'
    finally:
        N.CARPETA, N._turnos = CLIPS, None
        N._logo.cache_clear()
    print("  test_falta_un_clip: OK")


def test_animaciones_apagadas():
    carpeta_partidas()
    prefs['animaciones'] = False
    try:
        e, reloj = nuevo(), Reloj()
        turnos = set()
        for _ in range(400):
            reloj.t += 0.05
            N.mostrar(screen, e, [], (0, 0), None, reloj)
            turnos.add(N._turnos.turno)
            assert len(N._turnos.clips._pedidos) == 1
        assert len(turnos) == 1 and N._turnos.clips._pedidos[0][1] == int(N.QUIETO * 30)
    finally:
        prefs.clear()
    print("  test_animaciones_apagadas: OK")


def test_entrada_larga_y_corta():
    carpeta_partidas()
    e, reloj = nuevo(), Reloj()
    intro._cierre = {'cuadro': screen.copy(), 'duracion': intro.FUNDIDO_FINAL, 'inicio': None}
    for _ in range(5):                               # con la intro encima, el menú espera en su primer cuadro
        reloj.t += 0.05
        N.mostrar(screen, e, [], (0, 0), None, reloj)
    assert e['_inicio']['t'] == 0 and screen.get_at((1200, 100))[:3] == (255, 255, 255)
    assert screen.get_at((640, 275))[:3] == N.TINTA                       # la L del logo, en el centro
    intro._cierre = None
    for _ in range(60):
        reloj.t += 0.05
        N.mostrar(screen, e, [], (0, 0), None, reloj)
    assert screen.get_at((20, 280))[:3] == N.color_modo('nueva')[0]                        # la franja de la primera opción
    cuadro(e, pygame.K_RETURN)
    assert e['menu_step'] == 'select_country' and '_inicio' not in e and not N._turnos.clips._pedidos
    cuadro(e, pygame.K_ESCAPE)
    cuadro(e)
    assert e['_inicio']['corta'] and e['_inicio']['t'] >= N.ENTRADA_CORTA
    print("  test_entrada_larga_y_corta: OK")


def test_ayuda_sigue_a_las_opciones():
    c = carpeta_partidas()
    assert [n for _r, n, _t in ayuda._ayuda_menu({'menu_step': 'main'})][0] == "Nueva partida"
    guardar(c, 1, '2026-12-01T10:00:00+00:00')
    items = ayuda._ayuda_menu({'menu_step': 'main'})
    assert items[0][1] == "Continuar" and len(items) == 9
    print("  test_ayuda_sigue_a_las_opciones: OK")


def test_volumen_guardado_al_abrir():
    prefs['volumen'] = 0.2
    try:
        audio.aplicar_volumen_guardado()
        assert abs(audio.CURRENT_VOLUME - 0.2) < 1e-6 and abs(pygame.mixer.music.get_volume() - 0.2) < 0.02
        prefs['volumen'] = 'alto'
        audio.aplicar_volumen_guardado()
        assert abs(audio.CURRENT_VOLUME - 0.2) < 1e-6
    finally:
        prefs.clear()
    fuente = (RAIZ / 'main.py').read_text(encoding='utf-8')
    assert fuente.index('aplicar_volumen_guardado()') < fuente.index('audio.start_music()')
    print("  test_volumen_guardado_al_abrir: OK")


def test_archivos_de_verdad():
    clips = N.Clips(CLIPS)
    assert clips.fps == 30 and len(clips.lista) == 12
    assert sum(f.stat().st_size for f in CLIPS.iterdir()) < 25e6
    for i, clip in enumerate(clips.lista):
        ultimo = int((clip['dura'] + 0.45) * 30)
        for n in (0, ultimo // 2, ultimo):
            assert clips._componer(i, n).get_size() == (1280 - clips.x, 720), (i, n)
        assert clip['ciclo'] or clip['cuadros'] > ultimo
    assert 'club' not in (CLIPS / 'datos.json').read_text(encoding='utf-8')      # sin nombres de equipos
    print("  test_archivos_de_verdad: OK")


if __name__ == '__main__':
    TESTS = [v for k, v in list(globals().items()) if k.startswith('test_') and callable(v)]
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
