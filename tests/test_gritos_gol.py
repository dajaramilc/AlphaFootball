"""El grito de cada gol: qué momento toca, qué se oye y qué se lee; que no repita, que quepa y que los archivos estén sanos.
Uso: python tests/test_gritos_gol.py"""
import array, os, shutil, sys, tempfile, time, wave
from pathlib import Path
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))
from alpha_football import audio, sonidos as S
from alpha_football.ui import gol_animado as G, gol_grito as GR, manga as M, partido_sonido as PSO, vinetas as V
from alpha_football.ui.menu import load_league_teams

audio.cargar_preferencias = lambda: dict(audio._PREFS_DEFECTO)
audio.CURRENT_VOLUME = .5
A, B = load_league_teams('premier').equipos[:2]
REP = V.Reparto(A, B, {})
J = next(x for x in A.jugadores if x.posicion == 'DEL')
oidos, _tocar, _ruta = [], S.tocar, S.ruta_de


def limpio():
    S.reiniciar(); oidos.clear()
    S._v['gol'] = None
    S.tocar = lambda n, fuerza=1.0: oidos.append((n, fuerza)) or True


def plan(antes=(0, 0), minuto=30, lado='l', mio='l', abajo=0, suyos=1, n=0, vel=1, final=False, neutral=False, detalle='la manda al rinc', **ev):
    return G.plan({'minuto': minuto, 'detalle': detalle, **ev}, (J, lado), lado, antes, mio, vel, abajo, suyos, n, (), neutral, final)


def test_que_momento_toca():
    casos = (({}, 'normal', 'normal'), ({'detalle': 'chilena'}, 'chilena', 'golazo'), ({'detalle': 'la clava en el'}, 'angulo', 'golazo'),
             ({'jugada': 'libre'}, 'golazo', 'golazo'), ({'jugada': 'corner'}, 'cabezazo', 'cabeza'), ({'penal': True}, 'penal', 'penal'),
             ({'antes': (1, 1), 'minuto': 88}, 'agonico', 'agonico'), ({'antes': (0, 1), 'minuto': 93}, 'empate_agonico', 'agonico'),
             ({'antes': (1, 1), 'minuto': 80, 'final': True}, 'titulo', 'agonico'), ({'antes': (0, 1)}, 'empate', 'empate'),
             ({'antes': (2, 2), 'abajo': 2}, 'remontada', 'empate'), ({'antes': (0, 3)}, 'descuento', 'descuento'), ({'antes': (4, 0)}, 'manita', 'goleada'),
             ({'antes': (6, 1)}, 'goleada', 'goleada'), ({'antes': (2, 0), 'suyos': 3}, 'triplete', 'goleada'), ({'suyos': 4, 'antes': (3, 0)}, 'poker', 'goleada'),
             ({'en_contra': True}, 'contra', 'contra'), ({'lado': 'v'}, 'rival', 'rival'), ({'lado': 'v', 'en_contra': True}, 'contra_rival', 'rival'),
             ({'penal': True, 'en_tanda': True, 'minuto': 0}, 'tanda', 'agonico'),
             ({'lado': 'v', 'mio': 'v'}, 'normal', 'visitante'), ({'lado': 'v', 'mio': 'v', 'neutral': True}, 'normal', 'normal'),
             ({'lado': 'v', 'mio': 'v', 'antes': (1, 1), 'minuto': 90}, 'agonico', 'agonico'), ({'lado': 'l', 'mio': 'v'}, 'rival', 'normal'))
    for datos, momento, suena in casos:
        p = plan(**datos)
        assert (p['momento'], p['suena']) == (momento, suena), (datos, p['momento'], p['suena'])
    assert set(GR.SUENA.values()) <= set(S.MOMENTOS) and set(GR.SUENA) <= set(GR.FRASES)


def test_las_frases():
    for m, hay in GR.FRASES.items():
        assert 2 <= len(hay) == len(set(hay)), m
        salen = [GR.frase({}, m) for _ in range(30)]
        assert set(salen) == set(hay) and all(a != b for a, b in zip(salen, salen[1:])), m
    ev = {}
    assert len({GR.frase(ev, 'normal') for _ in range(9)}) == 1, 'el mismo gol, la misma frase'
    assert "EMPATAMOS" not in {GR.frase({}, 'empate', True).strip('¡!') for _ in range(20)}
    for datos in ({'detalle': 'chilena'}, {'antes': (2, 0), 'suyos': 3}, {'penal': True}, {'antes': (0, 1), 'minuto': 90}):
        for _ in range(8):
            p = plan(**datos)
            assert not any(GR.repite(t, p['grito']) for t, _c, _l in GR.rotulos(p, G.SELLOS)), p['grito']
    assert GR.rotulos(plan(detalle='chilena'), G.SELLOS) == [] or "chilena" not in p['grito'].lower()


def test_los_textos_caben():
    for lectura in (False, True):
        M.fijar_lectura(texto_grande=lectura, daltonicos=lectura)
        for m, hay in GR.FRASES.items():
            for t in hay + GR.AJENAS.get(m, ()):
                p = {**plan(), 'momento': m, 'grito': t, 'clase': 'contra' if 'contra' in m else 'remate', 'tono': 'rival' if 'rival' in m else 'normal'}
                for caja in (GR.R_LLENA, *(GR.caja_final(i) for i in range(3))):
                    if GR.compone(p) == 'fria':
                        caja = pygame.Rect(caja.x, 150, min(caja.width, 722), 190)
                    puestas = GR.acomoda(p, caja, 1.42)
                    assert len(puestas) == len(t.replace('|', '').replace(' ', '')), t
                    for q, x, y, ax, ay in puestas:
                        w, h = q['img'].get_width() * ax, q['img'].get_height() * ay
                        assert x - w / 2 > -6 and x + w / 2 < 1286, (t, caja, x, w)
                        assert y - h / 2 > -6 and y + h / 2 < caja.bottom + 30, (t, caja, y, h)
                        assert h > 40 or q['img'].get_height() < 120, (t, 'se lee', h)
    M.fijar_lectura(texto_grande=False, daltonicos=False)


def test_no_repite_y_segun_el_estadio():
    limpio()
    for talla, suyos in S.NORMALES.items():
        salen = [S.gol(True, 'normal', talla) for _ in range(20)]
        assert set(salen) == set(suyos) and all(a != b for a, b in zip(salen, salen[1:])), salen
    for momento in S.MOMENTOS:
        for talla in S.NORMALES:
            salen = [S.gol(True, momento, talla) for _ in range(12)]
            assert all(a != b for a, b in zip(salen, salen[1:])), (momento, salen)
    limpio(); assert S.gol(True, 'goleada', 'p') in S.NORMALES['p'], 'en el barrio no cantan mil'
    limpio(); S.gol(True, 'cabeza', ''); grande = oidos[-1][1]
    limpio(); S.gol(True, 'cabeza', 'p'); assert oidos[-1][1] < grande
    limpio(); S.gol(); S.gol(False); assert oidos[1][1] < oidos[0][1], 'las llamadas viejas siguen sirviendo'


def test_la_antesala():
    """El uuuh empieza antes, para que estalle con la red; si toca otro grito, ese espera."""
    limpio()
    assert 350 <= S.antesala('golazo') <= 900 and 350 <= S.antesala('penal') <= 900 and S.antesala('normal') == 0
    p = plan(penal=True)
    red = sum(p['tiempos'][:2])
    for ms in range(0, red + 200, 16):
        PSO.gol(p, ms, True)
        if any(n.startswith('gol_') for n, _f in oidos):
            break
    assert abs(red - S.antesala('penal') - ms) <= 16, (red, ms)
    limpio(); S.gol(True, 'penal'); oidos.clear()
    n = S.gol(True, 'penal')
    assert n in S.NORMALES[''] and not oidos and S._v['cola'][0][1] == n
    S.callar_gol(); assert not S._v['cola'], 'saltarse el gol calla también al que esperaba'


def test_una_grabacion_reemplaza_al_grito():
    """Basta dejar el archivo con el mismo nombre: el .ogg gana y la antesala se mide de nuevo."""
    limpio()
    raiz, real, carpeta = Path(tempfile.mkdtemp()), S.rutas.raiz_juego, S.ruta_de('gol_penal').parent
    try:
        nueva = raiz / 'alpha_football' / 'assets' / 'sonidos'
        nueva.mkdir(parents=True)
        S.rutas.raiz_juego = lambda: raiz
        with wave.open(str(nueva / 'gol_penal.wav'), 'wb') as w:                    # una que estalla de una vez
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
            w.writeframes(array.array('h', [6000, -6000] * 22050).tobytes())
        assert S.ruta_de('gol_penal').suffix == '.wav'
        S._sonidos.clear(); S._antesalas.clear()
        assert S.antesala('penal') == 0
        shutil.copy(carpeta / 'gol_penal.ogg', nueva / 'gol_penal.ogg')
        assert S.ruta_de('gol_penal').suffix == '.ogg'
        S._sonidos.clear(); S._antesalas.clear()
        assert S.antesala('penal') > 350
    finally:
        S.rutas.raiz_juego = real
        S._sonidos.clear(); S._antesalas.clear()
        shutil.rmtree(raiz, ignore_errors=True)


def test_se_calla():
    limpio(); S.tocar = _tocar
    for momento in ('normal', *S.MOMENTOS):
        S.gol(True, momento)
        canal = S._v['canal_gol']
        assert canal is not None and canal.get_busy(), momento
        S.callar_gol(0); pygame.time.wait(30)
        assert not canal.get_busy() and S._v['canal_gol'] is None, momento


def test_los_archivos():
    """Peso, duración, pico, bordes sin clic y volumen parejo, tal como los oye el juego (.ogg o .wav)."""
    archivos = [S.ruta_de(n) for n in S.GOLES]
    assert all(r.exists() for r in archivos) and sum(r.stat().st_size for r in archivos) <= 4.5 * 1024 * 1024
    hz, formato, canales = pygame.mixer.get_init()
    assert formato == -16
    S._sonidos.clear()
    fuerza = {}
    for n in S.GOLES:
        x = array.array('h', S._cargar(n).get_raw())[::canales]
        assert 4.9 <= len(x) / hz <= 9.1, (n, len(x) / hz)
        assert .2 < max(map(abs, x)) / 32767 <= .85, (n, max(map(abs, x)))      # -1,5 dB
        assert max(map(abs, x[:20])) < 1500 and max(map(abs, x[-hz // 100:])) < 700, n
        paso = hz // 4
        trozos = [sum(v * v for v in x[i:i + paso:4]) / (paso / 4) for i in range(0, len(x) - paso, paso)]
        fuerza[n] = max(sum(trozos[i:i + 4]) / 4 for i in range(len(trozos) - 3)) ** .5 / 32767
        if n not in ('gol_golazo', 'gol_penal'):
            assert max(trozos[:2]) ** .5 > .4 * max(trozos) ** .5, (n, 'estalla de una vez')
    assert .08 < min(fuerza.values()) and max(fuerza.values()) < .2, fuerza
    assert max(fuerza, key=fuerza.get) == 'gol_ronco' and max(S.GOLES, key=lambda n: S._cargar(n).get_length()) == 'gol_ronco', 'sobre la hora: el más fuerte y el más largo'


def test_quieto_y_velocidades():
    limpio()
    p = plan(antes=(2, 2), abajo=2)
    try:
        M.fijar_lectura(quieto=True)
        fotos = set()
        for ms in (0, 700, 1900):
            G.dibujar(screen, p, REP, (A, B), ms)
            fotos.add(pygame.image.tobytes(screen, 'RGB'))
        assert len(fotos) == 1 and G.duracion(p) == G.duracion(p, False) and G.tapa(p, 0)
    finally:
        M.fijar_lectura(quieto=False)
    assert plan(vel=5)['ms'] < plan(vel=2)['ms'] < plan(vel=1)['ms']


def test_cuadros_a_tiempo():
    peor = {}
    for m, datos in (('recta', {}), ('desborda', {'antes': (2, 0), 'suyos': 3}), ('partida', {'antes': (2, 2), 'abajo': 2}), ('diagonal', {'detalle': 'chilena'}), ('torpe', {'en_contra': True})):
        p = plan(**datos)
        G.preparar(p, REP)
        desde, mejor = sum(p['tiempos'][:3]), {}
        for _ in range(4):
            p['tamanos'] = {}                                   # como la primera vez que se ve
            for ms in range(desde, p['ms'] - 300, 50):
                t = time.perf_counter()
                G.dibujar(screen, p, REP, (A, B), ms)
                mejor[ms] = min(mejor.get(ms, 999), (time.perf_counter() - t) * 1000)
        peor[m] = round(max(mejor.values()), 1)
    print("  peor cuadro (ms):", peor)
    assert max(peor.values()) < 25, peor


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
            S.tocar = _tocar
    print(f"{len(pruebas) - fallas}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallas else 0)
