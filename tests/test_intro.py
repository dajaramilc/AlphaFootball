# -*- coding: utf-8 -*-
"""Intro al abrir el juego: no repite variante, se salta, aguanta la falta de archivos, empieza en negro y deja
ver el menú. Con un reloj simulado y cuadros de mentira; al final se revisan los archivos de verdad."""
import sys, os, io, json, tempfile, zipfile
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import logging
logging.disable(logging.WARNING)
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import audio, mando
from alpha_football.ui import intro as I

ASSETS = I.CARPETA
prefs = {}
audio.cargar_preferencias = lambda: {'volumen': 0.5, 'musica_activada': True, 'ultima_intro': None, **prefs}
audio.guardar_preferencias = prefs.update

FPS, ENTRADA, N = 10, 0.6, 20


def carpeta_falsa():
    """20 cuadros por variante: el cuadro i es de color (100 + i, 0, 0)."""
    carpeta = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(carpeta / 'cuadros.zip', 'w') as z:
        for i in range(N):
            s, b = pygame.Surface((1280, 720)), io.BytesIO()
            s.fill((100 + i, 0, 0))
            pygame.image.save(s, b, 'x.png')
            z.writestr(f'{i}.png', b.getvalue())
        z.writestr('datos.json', json.dumps({'fps': FPS, 'entrada': ENTRADA,
                                             'variantes': {v: [f'{i}.png' for i in range(N)] for v in 'ABCDEF'}}))
    return carpeta


class Pase:
    """Corre la intro con un reloj que avanza `paso` s por consulta y anota (t, color) de cada cuadro mostrado."""
    def __init__(self, paso=0.05, eventos_en=None):
        self.t, self.paso, self.vistos, self.eventos_en = 0.0, paso, [], eventos_en or {}

    def reloj(self):
        self.t += self.paso
        return self.t

    def eventos(self):
        listos = [k for k in self.eventos_en if k <= self.t]
        return [self.eventos_en.pop(k) for k in listos]

    def correr(self):
        flip, tick = pygame.display.flip, pygame.time.Clock
        pygame.display.flip = lambda: self.vistos.append((self.t, tuple(screen.get_at((640, 360)))[:3]))
        pygame.time.Clock = lambda: type('Tic', (), {'tick': lambda *_a: 0})()
        try:
            return I.reproducir(screen, self.eventos, forzar=True, reloj=self.reloj)
        finally:
            pygame.display.flip, pygame.time.Clock = flip, tick


def E(tipo, **d):
    return pygame.event.Event(tipo, **d)


TECLA = dict(key=pygame.K_SPACE, mod=0, unicode=' ', scancode=0)


def test_no_repite_variante():
    ultima, vistas = None, []
    for _ in range(60):
        nueva = I.elegir(ultima)
        assert nueva != ultima
        vistas.append(nueva)
        ultima = nueva
    assert set(vistas) == set('ABCDEF')
    I.CARPETA = carpeta_falsa()
    salidas = []
    for _ in range(12):
        Pase(paso=1.0).correr()
        salidas.append(prefs['ultima_intro'])
    assert all(a != b for a, b in zip(salidas, salidas[1:])), salidas
    print("  test_no_repite_variante: OK")


def test_la_ultima_se_guarda_en_los_ajustes():
    assert 'ultima_intro' in audio._PREFS_DEFECTO      # guardar_preferencias descarta las claves que no conoce
    print("  test_la_ultima_se_guarda_en_los_ajustes: OK")


def test_empieza_en_negro_y_aclara():
    I.CARPETA = carpeta_falsa()
    p = Pase(paso=0.02)
    assert p.correr() is True
    rojos = [c[0] for _t, c in p.vistos]
    assert p.vistos[0][1] == (0, 0, 0) and rojos[1] <= 2, p.vistos[:3]
    subida = [r for r in rojos if r < 100]
    assert len(subida) > 8 and subida == sorted(subida), subida      # aclara poco a poco, sin saltos atrás
    assert rojos[-1] == 100 + N - 1                                  # llega al último cuadro
    print("  test_empieza_en_negro_y_aclara: OK")


def test_equipo_lento_salta_cuadros_y_no_se_atrasa():
    I.CARPETA = carpeta_falsa()
    p = Pase(paso=0.35)
    p.correr()
    assert p.t < ENTRADA + N / FPS + 1.0, p.t
    assert len(p.vistos) < N
    print("  test_equipo_lento_salta_cuadros_y_no_se_atrasa: OK")


def test_se_salta_con_tecla_clic_o_control():
    I.CARPETA = carpeta_falsa()
    mando.reiniciar()
    mando._aparatos[7] = {'obj': None, 'sdl': True, 'tipo': 'xbox'}
    for ev in (E(pygame.KEYDOWN, **TECLA), E(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5)),
               E(pygame.CONTROLLERBUTTONDOWN, instance_id=7, button=1)):
        p = Pase(eventos_en={1.0: ev})
        assert p.correr() and p.t < 1.3, (ev, p.t)
        assert I._cierre['duracion'] == I.FUNDIDO_SALTO
    mando.reiniciar()
    p = Pase(eventos_en={0.0: E(pygame.KEYDOWN, **TECLA)})           # lo pulsado antes de empezar no la salta
    p.correr()
    assert p.t > 2 and I._cierre['duracion'] == I.FUNDIDO_FINAL
    p = Pase(eventos_en={0.5: E(pygame.MOUSEMOTION, pos=(1, 1), rel=(1, 1), buttons=(0, 0, 0))})
    p.correr()
    assert p.t > 2
    print("  test_se_salta_con_tecla_clic_o_control: OK")


def test_cerrar_la_ventana_llega_al_juego():
    I.CARPETA = carpeta_falsa()
    pygame.event.clear()
    p = Pase(eventos_en={1.0: E(pygame.QUIT)})
    p.correr()
    assert p.t < 1.3 and pygame.event.get(pygame.QUIT)
    print("  test_cerrar_la_ventana_llega_al_juego: OK")


def test_fundido_con_el_menu():
    I.CARPETA = carpeta_falsa()
    Pase(paso=0.1).correr()
    assert I.pendiente()
    colores, fin, tapa = [], [], []
    for t in [5 + k * I.FUNDIDO_SALTO / 5 for k in range(30)]:
        screen.fill((0, 200, 0))                                     # el «menú»
        fin.append(I.fundir(screen, reloj=lambda: t))
        tapa.append(I.tapando(reloj=lambda: t))
        colores.append(tuple(screen.get_at((640, 360)))[:3])
    assert colores[0] == (100 + N - 1, 0, 0) and colores[6] == (0, 200, 0), colores
    rojos, verdes = [c[0] for c in colores], [c[1] for c in colores]
    assert rojos == sorted(rojos, reverse=True) and verdes == sorted(verdes), colores      # sin pasar por negro
    assert tapa[0] and not tapa[6]                                   # el menú espera a que se destape
    assert fin.count(True) == 1 and not I.pendiente(), fin
    assert abs(fin.index(True) * I.FUNDIDO_SALTO / 5 - I.FUNDIDO_FINAL) < 0.06     # y la música, a que calle la intro
    print("  test_fundido_con_el_menu: OK")


def test_falta_de_archivos():
    I.CARPETA = Path(tempfile.mkdtemp())
    assert Pase().correr() is False and not I.pendiente() and I.fundir(screen) is False
    (I.CARPETA / 'cuadros.zip').write_bytes(b'esto no es un zip')
    assert Pase().correr() is False
    I.CARPETA = carpeta_falsa()                                      # sin los .ogg: se ve igual, en silencio
    assert Pase().correr() is True
    print("  test_falta_de_archivos: OK")


def test_volumen_y_silencio():
    ruta = ASSETS / 'A.ogg'
    canal = I._sonar(ruta, {'volumen': 0.3, 'musica_activada': True})
    assert canal is not None and abs(canal.get_sound().get_volume() - 0.3) < 0.02
    canal.stop()
    assert I._sonar(ruta, {'volumen': 0.0, 'musica_activada': True}) is None
    assert I._sonar(ruta, {'volumen': 0.5, 'musica_activada': False}) is None
    print("  test_volumen_y_silencio: OK")


def test_sin_ventana_no_sale():
    I.CARPETA = carpeta_falsa()
    assert I.reproducir(screen) is False and not I.pendiente()
    print("  test_sin_ventana_no_sale: OK")


def test_archivos_de_verdad():
    I.CARPETA, finales = ASSETS, set()
    for v in I.VARIANTES:
        with zipfile.ZipFile(I._archivo(v)) as z:
            datos, nombres = json.loads(z.read('datos.json')), set(z.namelist())
            cuadros = datos['variantes'][v]
            assert datos['fps'] >= 24 and len(cuadros) == 11 * datos['fps'] + 1 and set(cuadros) <= nombres, v
            for i in (0, len(cuadros) // 2, len(cuadros) - 1):
                imagen = pygame.image.load(io.BytesIO(z.read(cuadros[i])), 'x.webp')
                assert imagen.get_size() == (1280, 720)
            finales.add(pygame.image.tobytes(imagen, 'RGB'))
            assert 11 < pygame.mixer.Sound(str(ASSETS / f'{v}.ogg')).get_length() < 15
    assert len(finales) == 1                 # todas cierran con el mismo logo: el menú arranca encima de él
    peso = sum(f.stat().st_size for f in ASSETS.iterdir())
    assert peso <= 60e6, peso
    assert 'CC0' in (ASSETS / 'CREDITOS.txt').read_text(encoding='utf-8')
    spec = (RAIZ / 'empaquetado' / 'AlphaFootball.spec').read_text(encoding='utf-8')
    assert "en_raiz('alpha_football', 'assets')" in spec             # toda la carpeta va en el ejecutable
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
