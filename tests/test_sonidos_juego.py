"""Sonidos del juego: los .wav, que cada uno suene una vez y en orden, y que el murmullo no quede sonando fuera del partido."""
import array, os, sys, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'herramientas'))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))
import generar_sonidos as GEN
from alpha_football import audio, rutas, sonidos as S
from alpha_football.ui import gol_animado as GA, momento_screen as MS, momentos_sonido as SO, partido_sonido as PSO

audio.cargar_preferencias = lambda: dict(audio._PREFS_DEFECTO)
audio.EFFECTS_VOLUME = .5
oidos, reloj = [], [10_000]
_tocar, _ticks = S.tocar, pygame.time.get_ticks
CARPETA = rutas.raiz_juego() / 'alpha_football/assets/sonidos'


GRABADOS = ('murmullo', 'cantos', 'uy', 'aplauso')


def limpio():
    S.reiniciar(); oidos.clear()
    S.tocar = lambda n, fuerza=1.0: oidos.append(n) or True
    pygame.time.get_ticks = lambda: reloj[0]


def test_archivos():
    for n in GEN.JUEGO:
        with wave.open(str(CARPETA / f'{n}.wav')) as w:
            hz, x = w.getframerate(), array.array('h', w.readframes(w.getnframes()))
            assert w.getnchannels() == 1 and hz in (22050, 44100), n
        assert (CARPETA / f'{n}.wav').stat().st_size < 350_000, n
        assert .1 < len(x) / hz <= 6.0, (n, len(x) / hz)
        assert .25 * 32767 <= max(map(abs, x)) <= .6 * 32767, n
        assert x[0] == 0 and x[-1] == 0, (n, x[0], x[-1])


def test_grabaciones():
    creditos = (CARPETA / 'CREDITOS.txt').read_text(encoding='utf-8')
    assert creditos.count('freesound.org/s/') == creditos.count('CC0\n') + creditos.count('CC BY'), 'cada grabación con su licencia'
    for n in GRABADOS:
        assert S.ruta_de(n).suffix == '.ogg' and S.ruta_de(n).stat().st_size < 350_000, n
        x = array.array('h', pygame.mixer.Sound(str(S.ruta_de(n))).get_raw())
        paso = max(abs(b - a) for a, b in zip(x[::2], x[2::2]))
        assert .3 * 32767 <= max(map(abs, x)) <= .75 * 32767, n
        if n in ('murmullo', 'cantos'):                       # se repiten: la vuelta no puede saltar más que la señal
            assert abs(x[0] - x[-2]) <= paso, n


def test_una_vez():
    limpio(); d = {}
    assert S.una_vez(d, 'a', 'flash') and not S.una_vez(d, 'a', 'flash') and S.una_vez(d, 'b', 'flash')
    assert oidos == ['flash', 'flash']


def test_no_se_amontonan():
    limpio(); reloj[0] = 20_000
    S.seguido('uy'); reloj[0] += 300; S.seguido('uy'); S.seguido('palo'); reloj[0] += 400; S.seguido('uy')
    assert oidos == ['uy', 'palo', 'uy'], oidos


def _gol(tono, clase, animada=True, hasta=None):
    limpio()
    S.gol = lambda mio=True, *_: oidos.append('grito' if mio else 'grito_lejos')
    plan = {'tono': tono, 'clase': clase, 'tiempos': GA.TIEMPOS[tono]}
    for ms in range(0, hasta or sum(plan['tiempos']), 16):
        PSO.gol(plan, ms, animada)
    return list(oidos)


def test_el_gol_suena_en_orden():
    antes = S.gol
    try:
        assert _gol('normal', 'remate') == ['patada', 'red', 'grito']
        assert _gol('normal', 'palo') == ['patada', 'palo', 'red', 'grito']
        assert _gol('epico', 'cabezazo') == ['patada', 'red', 'grito', 'cohete']
        assert _gol('rival', 'remate') == ['patada', 'red', 'grito_lejos']
        assert _gol('normal', 'remate', animada=False) == ['grito'], 'sin animaciones, solo el grito'
        assert _gol('epico', 'remate', hasta=500) == [], 'saltado antes de que le pegue'
    finally:
        S.gol = antes


def test_murmullo():
    limpio(); S.tocar = _tocar
    e = {'sim_fin': 90}
    PSO.reloj(e, 'jugando', 10, 0, 0); assert S._v['ambiente'] == 'murmullo'
    bajo = S._v['canal_amb'].get_volume()
    reloj[0] += 200; S.cuadro(); assert S._v['ambiente'], 'todavía lo acaban de pedir'
    reloj[0] += 300; S.cuadro(); assert S._v['ambiente'] is None, 'se salió del partido'
    PSO.reloj(e, 'jugando', 88, 1, 0); assert S._v['ambiente'] == 'cantos', 'al final, apretado, la tribuna canta'
    PSO.reloj({**e, 'sim_pausado': True}, 'jugando', 88, 1, 0); assert S._v['ambiente'] is None, 'en pausa'
    PSO.reloj(e, 'medio_tiempo', 45, 0, 0); assert S._v['ambiente'] is None
    PSO.reloj(e, 'segundo_tiempo', 88, 1, 0); assert S._v['ambiente']
    S.activar(False)
    reloj[0] += 10; S.cuadro(); assert S._v['ambiente'] is None, 'sonidos apagados'
    assert not S.ambiente('murmullo', .2)
    S.activar(True)
    audio.EFFECTS_VOLUME = 0; assert not S.ambiente('murmullo', .2), 'silenciado'
    audio.EFFECTS_VOLUME = .5
    assert bajo <= .1, bajo


def test_silbato_una_vez_por_tiempo():
    limpio(); e = {'sim_fin': 90}
    for minuto in range(1, 5):
        PSO.reloj(e, 'jugando', minuto, 0, 0)
    PSO.reloj(e, 'segundo_tiempo', 46, 0, 0); PSO.reloj(e, 'segundo_tiempo', 47, 0, 0)
    assert oidos == ['silbato', 'silbato'], oidos


def test_fichaje():
    class Club:
        jugadores = [object(), object()]
    limpio(); e = {'mi_equipo': Club()}
    S.plantel(e, 'negociacion_screen'); assert oidos == []
    Club.jugadores = Club.jugadores + [object()]
    S.plantel(e, 'negociacion_screen'); assert oidos == ['sello'], oidos
    reloj[0] += 400; S.cuadro(); assert oidos == ['sello', 'monedas'], oidos
    Club.jugadores = Club.jugadores[:1]
    S.plantel(e, 'league_screen'); assert oidos == ['sello', 'monedas'], 'fuera del mercado no es un fichaje'


def test_la_tabla_de_momentos():
    assert set(SO.SONIDOS) <= set(MS.ESCENAS), set(SO.SONIDOS) - set(MS.ESCENAS)
    from alpha_football.ui import momentos_campeon
    assert set(momentos_campeon.ESCENAS) <= set(SO.SONIDOS), 'todas las de campeón suenan'
    assert len(set(SO.SONIDOS) - set(momentos_campeon.ESCENAS)) >= (len(MS.ESCENAS) - len(momentos_campeon.ESCENAS)) / 2
    for escena, lista in SO.SONIDOS.items():
        for ms, nombre, fuerza in lista:
            assert 0 <= ms < MS.ESCENAS[escena][1] and nombre in GEN.JUEGO + GRABADOS and 0 < fuerza <= 1, (escena, ms, nombre)
    limpio(); d = {}
    for t in range(0, 7000, 16):
        SO.avanzar(d, 0, 'foto', t)
    assert oidos == ['flash', 'flash'], oidos


if __name__ == '__main__':
    fallas = 0
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in pruebas:
        try:
            t(); print(f"  {t.__name__}: OK")
        except Exception:
            fallas += 1
            import traceback; traceback.print_exc()
        finally:
            S.tocar, pygame.time.get_ticks = _tocar, _ticks
    print(f"{len(pruebas) - fallas}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallas else 0)
