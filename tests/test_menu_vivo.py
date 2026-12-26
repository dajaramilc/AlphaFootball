# -*- coding: utf-8 -*-
"""El menú con vida: cada opción se mueve (y se queda quieta sin animaciones), los jugadores salen en «Nueva partida» y
«Continuar» enseña el resumen de la partida: nueva, vieja sin resumen y dañada. No toca las partidas reales."""
import sys, os, json, tempfile, threading, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import logging
logging.disable(logging.CRITICAL)
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import audio, save
from alpha_football.models import EstadoJuego, Partido
from alpha_football.ui import escenas_menu as E, inicio as N, inicio_resumen as R, manga, menu as M, vinetas

audio.cargar_preferencias = lambda: dict(audio._PREFS_DEFECTO)
ESCENAS = [m for m, d in E.MODOS.items() if d[2]]
LARGO = "Wolverhampton Metropolitano W"


class Reloj:
    t = 0.0

    def __call__(self):
        return self.t


def carpeta():
    save.CARPETA_SLOTS = tempfile.mkdtemp()
    R._portadas.clear()
    return Path(save.CARPETA_SLOTS)


def partida(slot=1, nombre=None, jugadas=3):
    """Una partida de verdad, con unas jornadas jugadas; devuelve el nombre del club."""
    liga = M.load_league_teams('premier')
    mi = liga.equipos[0]
    if nombre:
        mi.nombre = nombre
    otros = liga.equipos[1:]
    for j in range(1, 9):                              # en casa y de visita, siempre 2-1 para el local
        par = (mi, otros[j]) if j % 2 else (otros[j], mi)
        p = Partido(local_id=par[0].id, visitante_id=par[1].id, jornada=j)
        if j <= jugadas:
            p.jugado, p.goles_local, p.goles_visitante = True, 2, 1
        liga.calendario.append(p)
    mi.puntos, mi.pj, mi.gf = 90, jugadas, 9
    liga.jornada_actual = jugadas + 1
    e = EstadoJuego.from_dict({'ligas': [liga.to_dict()], 'equipo_usuario_id': mi.id, 'liga_usuario_id': liga.tipo, 'temporada': 2,
                               'dt_nombre': 'Profe Prueba', 'datos_carrera': {'confianza': 71}})
    save.guardar_en_slot(e, slot, 'Prueba', save.CARPETA_SLOTS)
    return mi.nombre


def sin_resumen(slot=1, cabecera=True):
    """La deja como la guardaba el juego de antes."""
    ruta = Path(save.ruta_slot(slot, save.CARPETA_SLOTS))
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    datos['meta'].pop('resumen')
    if not cabecera:
        datos.pop('meta')
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')
    return ruta


def abrir(foco=0, animaciones=True):
    e, reloj = {'menu_step': 'main', 'music_started': True, 'menu_foco': foco, 'animaciones': animaciones}, Reloj()
    correr(e, reloj, 1)
    return e, reloj


def correr(e, reloj, n, teclas=(), paso=.05):
    for i in range(n):
        reloj.t += paso
        N.mostrar(screen, e, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='') for k in teclas] if i == 0 else [],
                  (0, 0), None, reloj)


def hasta(que, segundos=10):
    fin = time.monotonic() + segundos
    while not que() and time.monotonic() < fin:
        time.sleep(.01)
    assert que()


def foto():
    return pygame.image.tobytes(screen.subsurface((665, 0, 615, 720)), 'RGB')


def test_cada_escena_se_mueve():
    s = pygame.Surface(E.TAM)
    vistas = set()
    for modo in ESCENAS:
        E.alistar(modo, ya=True)
        assert E._capas[modo], modo
        cuadros = []
        for t in (.5, .75, 2.2, 30.1):
            E.mover(s, modo, t)
            cuadros.append(pygame.image.tobytes(s, 'RGB'))
        assert len(set(cuadros)) == 4, modo
        distintos = sum(a != b for a, b in zip(cuadros[0][::3], cuadros[1][::3])) / (len(cuadros[0]) / 3)
        assert distintos > .01, (modo, distintos)                      # se mueve de verdad, no un pixel
        for t in (.1, 7.7):
            E.mover(s, modo, t, True)
            cuadros.append(pygame.image.tobytes(s, 'RGB'))
        assert cuadros[4] == cuadros[5], modo
        vistas.add(cuadros[4])
    assert len(vistas) == len(ESCENAS) == 7
    print("  test_cada_escena_se_mueve: OK")


def test_en_el_menu():
    carpeta()
    partida()
    for animaciones in (True, False):
        for i in range(9):
            e, reloj = abrir(i, animaciones)
            vinetas.esperar()
            correr(e, reloj, 50)
            antes, modo = foto(), e['_inicio']['modo']
            if modo == 'nueva':
                hasta(lambda: N._turnos.clips._listos)
                if not animaciones:
                    correr(e, reloj, 1)
                    antes = foto()
            time.sleep(.05)
            correr(e, reloj, 8)
            assert (foto() != antes) == animaciones, (modo, animaciones)
            N.cerrar(e)
    print("  test_en_el_menu: OK")


def test_escena_rota_no_tumba_el_menu():
    carpeta()
    capas, datos = E._capas.pop('retos', None), E.MODOS['retos']
    try:
        def falla():
            raise RuntimeError('sin fondo')
        E.MODOS['retos'] = (*datos[:2], (falla, *datos[2][1:]))
        e, _r = abrir(4)
        assert e['_inicio']['modo'] == 'retos' and screen.get_at((1200, 300))[:3] == datos[0]
    finally:
        E.MODOS['retos'] = datos
        E._capas.pop('retos', None)
        if capas:
            E._capas['retos'] = capas
    print("  test_escena_rota_no_tumba_el_menu: OK")


def test_jugadores_en_nueva_partida():
    for con in (False, True):
        carpeta()
        if con:
            partida()
        e, reloj = abrir(int(con))
        assert e['_inicio']['modo'] == 'nueva' == e['_inicio']['opciones'][int(con)][2]
        vistos, original = [], N._turnos.pintar
        N._turnos.pintar = lambda *a: vistos.append(a[1]) or original(*a)
        try:
            correr(e, reloj, 5)
            assert len(vistos) == 5 and vistos == sorted(set(vistos)) and len(N._turnos.clips._pedidos) >= N.ADELANTO
            if con:
                vistos.clear()
                correr(e, reloj, 40, (pygame.K_UP,))                   # en Continuar no salen
                assert e['_inicio']['modo'] == 'continuar' and len(vistos) < 12
        finally:
            del N._turnos.pintar
        N.cerrar(e)
    assert not hasattr(E, '_nueva')
    print("  test_jugadores_en_nueva_partida: OK")


def test_resumen_de_partida_nueva():
    carpeta()
    club = partida()
    p = save.partidas_recientes()[0]
    r = p['resumen']
    assert (r['club'], r['dt_nombre'], r['temporada'], r['puesto'], r['pj'], r['puntos']) == (club, 'Profe Prueba', 2, 1, 3, 90), r
    assert r['forma'] == 'GPG' and r['confianza'] == 71 and 1 <= r['escalon'] <= 5
    assert r['proximo']['rival'] and r['proximo']['local'] is False and r['proximo']['copa'] is False and r['titulos'] == 0
    assert save.resumen_de(p) == r and not os.path.exists(os.path.join(save.CARPETA_SLOTS, save.ARCHIVO_RESUMENES))
    assert save._estado_minimo(save.ruta_slot(1, save.CARPETA_SLOTS))['equipo_usuario_id']
    e, reloj = abrir()
    hasta(lambda: e['_inicio']['portada'].dibujo)
    d = e['_inicio']['portada'].dibujo
    assert d.dt is not None and len(d.forma) == 3 and {'puesto', 'club0', 'dt', 'tamano', 'confianza'} <= set(d.cosas)
    save.cargar_slot(1, save.CARPETA_SLOTS)                            # la cabecera no estorba al cargar
    N.cerrar(e)
    print("  test_resumen_de_partida_nueva: OK")


def test_partida_vieja_sin_resumen():
    c = carpeta()
    club = partida()
    esperado = save.partidas_recientes()[0]['resumen']
    ruta = sin_resumen()
    crudo, hilos, original = ruta.read_bytes(), [], save._estado_minimo
    save._estado_minimo = lambda r: hilos.append(threading.current_thread()) or time.sleep(.2) or original(r)
    try:
        e, reloj = abrir()
        portada = e['_inicio']['portada']
        hasta(lambda: portada.dibujo)
        assert portada.dibujo.r is None and portada.dibujo.dt is None and 'club0' in portada.dibujo.cosas      # lo que se sabe
        correr(e, reloj, 3)
        hasta(lambda: portada.dibujo.r)
        assert portada.dibujo.r == esperado and portada.dibujo.dt is not None and portada.dibujo.r['club'] == club
        correr(e, reloj, 30)
        assert len(hilos) == 1 and hilos[0] is not threading.main_thread()
        assert ruta.read_bytes() == crudo and (c / save.ARCHIVO_RESUMENES).exists()
        N.cerrar(e)
        R._portadas.clear()
        e, reloj = abrir()                                             # la segunda vez ya está anotado
        hasta(lambda: e['_inicio']['portada'].dibujo)
        assert e['_inicio']['portada'].dibujo.r == esperado and len(hilos) == 1
        N.cerrar(e)
        time.sleep(.02)
        partida(jugadas=5)                                             # al volver a guardar, lo anotado ya no vale
        sin_resumen()
        assert save.resumen_de(save.partidas_recientes()[0]) is None
    finally:
        save._estado_minimo = original
    print("  test_partida_vieja_sin_resumen: OK")


def test_sin_cabecera_se_lee_en_otro_hilo():
    carpeta()
    club = partida()
    sin_resumen(cabecera=False)
    hilos, original = [], save.leer_cabecera_slot
    save.leer_cabecera_slot = lambda *a: hilos.append(threading.current_thread()) or original(*a)
    try:
        assert save.partidas_recientes(rapido=True) == [{'pendiente': True, 'slot': 1}] and not hilos
        e, reloj = abrir(2)                                            # señalando Amistoso
        assert e['_inicio']['opciones'][0][2] == 'nueva' and e['_inicio']['modo'] == 'amistoso'
        hasta(lambda: e['_inicio'].get('leidas') is not None)
        correr(e, reloj, 2)
        assert e['_inicio']['opciones'][0][2] == 'continuar' and e['menu_foco'] == 3 and e['_inicio']['modo'] == 'amistoso'
        assert hilos and threading.main_thread() not in hilos
        hasta(lambda: e['_inicio']['portada'].dibujo and e['_inicio']['portada'].dibujo.r)
        assert e['_inicio']['portada'].dibujo.r['club'] == club
        N.cerrar(e)
        n = len(hilos)
        assert len(save.partidas_recientes(rapido=True)) == 1 and len(hilos) == n
    finally:
        save.leer_cabecera_slot = original
    print("  test_sin_cabecera_se_lee_en_otro_hilo: OK")


def test_partida_danada():
    carpeta()
    partida()
    ruta = sin_resumen()
    crudo = ruta.read_bytes()
    corte = crudo.index(b'"equipos"') + 200
    ruta.write_bytes(crudo[:corte] + b'@@@@' + crudo[corte + 900:])    # rota por dentro, con la cabecera intacta
    e, reloj = abrir()
    portada = e['_inicio']['portada']
    hasta(lambda: portada.dibujo)
    time.sleep(.3)
    vinetas.esperar()
    correr(e, reloj, 20)
    assert portada.dibujo.r is None and e['_inicio']['modo'] == 'continuar'
    N.cerrar(e)
    ruta.write_bytes(crudo[:corte])                                    # a medias y sin copias: no hay qué continuar
    e, reloj = abrir()
    hasta(lambda: e['_inicio'].get('leidas') is not None)
    correr(e, reloj, 20)
    assert e['_inicio']['opciones'][0][2] == 'nueva' and e['_inicio']['portada'] is None
    N.cerrar(e)
    (Path(save.CARPETA_SLOTS) / save.ARCHIVO_RESUMENES).write_text('[{', encoding='utf-8')      # lo anotado, dañado: se rehace
    partida()
    sin_resumen()
    assert save.resumen_de(save.partidas_recientes()[0], calcular=True)['puesto'] == 1
    print("  test_partida_danada: OK")


def test_un_resumen_malo_no_impide_guardar():
    carpeta()
    original = save._proximo
    save._proximo = lambda *a: 1 / 0
    try:
        partida()
        p = save.partidas_recientes()[0]
        assert 'resumen' not in p and save.cargar_slot(1, save.CARPETA_SLOTS).temporada == 2
    finally:
        save._proximo = original
    print("  test_un_resumen_malo_no_impide_guardar: OK")


def test_proximo_con_copa():
    yo = {'nombre': 'Los Míos'}
    liga = {'equipos': [yo, {'nombre': 'El Otro'}], 'calendario': [
        {'local_id': 'los_míos', 'visitante_id': 'el_otro', 'jornada': 5, 'jugado': False}]}
    copa = {'clubes': {}, 'fechas_jornada': [2, 4], 'rondas': [{'partidos': [{'local': 'Los Míos', 'visitante': 'Uno', 'jugado': True}]},
                                                             {'partidos': [{'local': 'Dos', 'visitante': 'Los Míos', 'jugado': False}]}]}
    assert save._proximo(liga, yo, {}) == {'rival': 'El Otro', 'local': True, 'copa': False}
    assert save._proximo(liga, yo, {'copas_nac': {'premier': copa}}) == {'rival': 'Dos', 'local': False, 'copa': True}
    copa['fechas_jornada'] = [2, 5]                                    # la ronda va después de la jornada 5
    assert save._proximo(liga, yo, {'copas_nac': {'premier': copa}})['rival'] == 'El Otro'
    assert save._proximo({'equipos': [yo], 'calendario': []}, yo, {}) is None
    print("  test_proximo_con_copa: OK")


def test_nombres_largos():
    carpeta()
    partida(nombre=LARGO)
    p = save.partidas_recientes()[0]
    r = {**p['resumen'], 'dt_nombre': "Maximiliano Fernández de la Hoz y Arizmendi", 'puesto': 20, 'titulos': 12,
         'liga': "La liga con el nombre más largo de todo el continente", 'proximo': {'rival': LARGO, 'local': False, 'copa': True}}
    tamanos, original = [], manga.fuente
    manga.fuente = lambda px, estilo='texto': tamanos.append(px) or original(px, estilo)
    try:
        d = R.Dibujo(p, r)
    finally:
        manga.fuente = original
    assert min(tamanos) >= 14
    cajas = {n: pygame.Rect(x, y, *img.get_size()) for n, (img, x, y, _c, _d) in d.cosas.items()}
    for n, q in cajas.items():
        assert q.right <= 800 and q.x >= 193 - q.bottom * .24, (n, q)                    # ni se sale ni se mete bajo el panel
    renglon = [cajas['dt'], cajas['fecha']]
    assert renglon[0].right < renglon[1].x and cajas['liga'].right < cajas['division'].x
    assert cajas['rival0'].right <= R.CASILLAS[2] and cajas['puesto'].right < 480
    print("  test_nombres_largos: OK")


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
