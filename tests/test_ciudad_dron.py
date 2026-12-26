"""La ciudad desde el dron: volúmenes que no se cruzan, quién tapa a quién desde cualquier cámara, por dónde camina la gente, los colores
de clubes difíciles, las obras por partes y las cámaras."""
import math, os, random, sys, time
_AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_AQUI))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football.ui import ciudad_dron as D, ciudad_gente as G, ciudad_maquetas as Q
from alpha_football.ui.ciudad_volumen import Bulto, entre
from alpha_football.ui.ciudad_vista import Vista

ROJO, BLANCO = (200, 24, 40), (255, 255, 255)
MAGENTA = (255, 0, 255)


def datos(n, uno=ROJO, dos=BLANCO, **k):
    d = dict(uno=uno, dos=dos, niveles=dict.fromkeys(D.LOTES, n), ramas=dict.fromkeys(D.LOTES, ''), obras=[], adornos=('mural', 'huerta', 'estatua'),
             hora='dia', estacion='verano', clima='sol')
    d.update(k)
    return d


def solidos(e):
    return [s for g in e.grupos.values() for s in g.solidos] + e.sueltos


def cruza(a, b, m=.03):
    if 'estadio' in (a.clase, b.clase) and a.clase != b.clase:      # no es una caja: cuenta su huella
        e, o = (a, b) if a.clase == 'estadio' else (b, a)
        h = e.datos[6]
        dentro = lambda x, y: all((q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) > m for p, q in zip(h, h[1:] + h[:1]))
        return any(dentro(x, y) for x in (o.x0, (o.x0 + o.x1) / 2, o.x1) for y in (o.y0, (o.y0 + o.y1) / 2, o.y1))
    return a.x0 < b.x1 - m and b.x0 < a.x1 - m and a.y0 < b.y1 - m and b.y0 < a.y1 - m and a.z0 < b.z1 - m and b.z0 < a.z1 - m


def test_sin_cruces():
    """Ningún volumen se mete en otro (de eso depende saber quién tapa a quién) ni se sale de su lote."""
    p = Q.Paleta(ROJO, BLANCO)
    for k, (x, y, w, d) in Q.LOTES.items():
        for n in range(1, 6):
            for ramas in ('', 'ab', 'aa', 'bb') if n > 2 else ('',):
                s = Q.armar(k, n, p, ramas).s
                for i, a in enumerate(s):
                    assert a.x0 > x - w / 2 - .8 and a.x1 < x + w / 2 + .8 and a.y0 > y - d / 2 - .8 and a.y1 < y + d / 2 + .8, (k, n, ramas, i)
                    assert not any(cruza(a, b) for b in s[:i]), (k, n, ramas, i)
    for n in (1, 5):
        e = D.Escena(datos(n))
        for a in e.sueltos:
            for b in solidos(e):
                assert a is b or not cruza(a, b, .25), (n, [round(v, 1) for v in (a.x0, a.y0, a.z0, b.x0, b.y0, b.z0)], a.clase, b.clase)
    print("  test_sin_cruces: OK")


def _corta(s, ojo, p, mas=0.0) -> float:
    """Cuánto del rayo que va del ojo al punto pasa por dentro del sólido. Con `mas`, por su caja agrandada."""
    dx, dy, dz = (p[i] - ojo[i] for i in range(3))
    planos = [(1, 0, 0, s.x1 + mas), (-1, 0, 0, mas - s.x0), (0, 1, 0, s.y1 + mas), (0, -1, 0, mas - s.y0), (0, 0, 1, s.z1 + mas), (0, 0, -1, mas - s.z0)]
    if not mas:
        planos += [f[1:5] for f in s.caras]
    a, b = 0.0, 1.0
    for nx, ny, nz, c in planos:
        v, q = nx * dx + ny * dy + nz * dz, c - (nx * ojo[0] + ny * ojo[1] + nz * ojo[2])
        if abs(v) < 1e-9:
            if q < 0:
                return 0.0
        elif v > 0:
            b = min(b, q / v)
        else:
            a = max(a, q / v)
        if a >= b:
            return 0.0
    return (b - a) * math.hypot(dx, dy, dz)


def _poste(cam, x, y):
    """Una persona de mentira, toda magenta, con la caja de una de verdad."""
    q = cam.puntos([(x, y, 0), (x, y, 2)])
    g = max(3, round(.4 * cam.escala(x, y)))
    r = pygame.Rect(int(min(q[0][0], q[1][0]) - g), int(q[1][1] - g), int(abs(q[0][0] - q[1][0]) + 2 * g) + 2, int(q[0][1] - q[1][1] + 2 * g) + 2)
    return Bulto(x, y, G.MEDIO, G.MEDIO, 0, 2, r, lambda s: pygame.draw.line(s, MAGENTA, q[0], q[1], g))


def _comprobar(e, cam, puntos, foto) -> tuple:
    """Pinta un poste en cada punto y mira si se ve lo que un rayo dice que se debe ver."""
    s, todos, si, no = pygame.Surface((D.ANCHO, D.ALTO)).convert(), solidos(e), 0, 0
    f = D.Foto(e, cam) if foto else None
    for x, y in puntos:
        b = _poste(cam, x, y)
        e.bultos = lambda *_a, **_k: [b]
        f.dibujar(s) if foto else e.pintar(s, cam)
        for z in (.4, 1.0, 1.6):
            px, py = cam.punto(x, y, z)
            if not (4 < px < D.ANCHO - 4 and 4 < py < D.ALTO - 4):
                continue
            visto = s.get_at((round(px), round(py)))[:3] == MAGENTA
            roce = any(s.get_at((round(px) + i, round(py) + j))[:3] == MAGENTA for i in (-1, 0, 1) for j in (-1, 0, 1))
            if any(_corta(a, cam.ojo, (x, y, z)) > .25 for a in todos if a.clase == 'caja'):
                assert not visto, ('se ve a través de un edificio', x, y, z, cam.giro, foto)
                no += 1
            elif all(_corta(a, cam.ojo, (x, y, z), .4) == 0 for a in todos):
                assert roce, ('algo de atrás lo tapa', x, y, z, cam.giro, foto)
                si += 1
    del e.bultos
    return si, no


def _alrededor(e, k, cam, azar) -> list:
    """Sitios libres detrás, delante y a los lados de cada cuerpo del lote."""
    todos, salida = [s for s in solidos(e) if s.z0 < 2], []
    ox, oy = cam.ojo[0], cam.ojo[1]
    for s in sorted((s for s in e.grupos[k].solidos if s.clase in ('caja', 'estadio') and s.z0 < .1), key=lambda s: -(s.x1 - s.x0) * (s.y1 - s.y0))[:4]:
        cx, cy = (s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2
        a0 = math.atan2(cy - oy, cx - ox)
        for a in (a0, a0 + math.pi, a0 + azar.uniform(.6, 2.4), a0 - azar.uniform(.6, 2.4)):
            for paso in range(1, 60):
                x, y = cx + paso * .4 * math.cos(a), cy + paso * .4 * math.sin(a)
                if all(x < b.x0 - .5 or x > b.x1 + .5 or y < b.y0 - .5 or y > b.y1 + .5 for b in todos):
                    salida.append((x, y))
                    break
    return salida


def test_quien_tapa_a_quien():
    """Para muchas cámaras: el que está detrás de un edificio no se ve, y el que está delante se ve entero."""
    azar, si, no = random.Random(3), 0, 0
    for n in (2, 3, 5):
        e = D.Escena(datos(n, obras=[{'k': 'academia', 'a': min(5, n + 1), 'hechos': 60, 'total': 100}] if n < 5 else []))
        e.vivos = []
        arriba = D.general()
        for k in D.LOTES:
            a, b = _comprobar(e, arriba, _alrededor(e, k, arriba, azar), True) if n == 5 else (0, 0)
            si, no = si + a, no + b
            for giro in [azar.uniform(0, 2 * math.pi) for _ in range(3)] + [D.GIRO_ABAJO]:
                cam = D.cerca(k, n, giro)
                a, b = _comprobar(e, cam, _alrededor(e, k, cam, azar), giro == D.GIRO_ABAJO)
                si, no = si + a, no + b
            cam = entre(arriba, D.cerca(k, n, D.GIRO_ABAJO), azar.uniform(.3, .8))         # a mitad de vuelo
            a, b = _comprobar(e, cam, _alrededor(e, k, cam, azar)[:6], False)
            si, no = si + a, no + b
    assert si > 1500 and no > 700, (si, no)
    print(f"  test_quien_tapa_a_quien: {no} puntos tapados y {si} a la vista: OK")


def test_la_gente_no_atraviesa_nada():
    for n in (1, 3, 5):
        e = D.Escena(datos(n, obras=[{'k': 'clinica', 'a': min(5, n + 1), 'hechos': 40, 'total': 100}]))
        todos = [s for s in solidos(e) if s.z0 < 1.6]
        assert len(e.gente) >= 16
        libre = lambda x, y: all(x < s.x0 or x > s.x1 or y < s.y0 or y > s.y1 for s in todos)
        for _e, x, y, z, _m, pose in e.quietos:
            assert pose == 'sentado' or libre(x, y), (n, x, y)
        parado: dict = {}
        for i in range(1500):
            e.paso(.06)
            for p in e.gente:
                parado[id(p)] = parado.get(id(p), 0) + 1 if p.espera else 0
                assert parado[id(p)] < 340, "nadie se queda esperando para siempre"
                if i % 5 == 0 and p.alfa() > 200:
                    assert libre(p.x, p.y), (n, p.x, p.y)
            for a in e.carros:
                for p in e.gente:                              # y nadie es atropellado
                    assert math.hypot(a.x - p.x, a.y - p.y) > .9, (n, p.x, p.y)
    print("  test_la_gente_no_atraviesa_nada: OK")


def test_el_estadio_es_el_de_la_tecla_v():
    """En la ciudad sale la misma forma, con los mismos colores y nombre, para todos los clubes y niveles."""
    from alpha_football.ui import ciudad_estadio as CE, estadio_piezas as P, estadio_vivo as EV
    x, y, w, d = Q.LOTES['estadio']
    for club in [*P.CLUBES, 'Un club cualquiera']:
        p = Q.Paleta(ROJO, BLANCO)
        p.estadio = CE.ficha(club, ('Marca', 'Nombre'))
        assert p.estadio[0] == P.CLUBES.get(club, 'general') and [tuple(c) for c in EV.colores(club)['c']] == list(p.estadio[1][0])
        for n in range(1, 6):
            for ramas in ('', 'aabb') if n > 2 else ('',):
                s = Q.armar('estadio', n, p, ramas).s
                e = [q for q in s if q.clase == 'estadio']
                assert len(e) == 1 and e[0].datos[3] == p.estadio and e[0].datos[4] == n
                assert e[0].x0 >= x - w / 2 and e[0].x1 <= x + w / 2 and e[0].y0 >= y - d / 2 and e[0].y1 <= y + d / 2, (club, n)
                assert not any(cruza(e[0], q) for q in s if q is not e[0]), (club, n, ramas)
    print("  test_el_estadio_es_el_de_la_tecla_v: OK")


def test_colores_dificiles():
    """El techo nunca se pierde en el pasto ni en la calle, y los dos colores se distinguen."""
    for uno, dos in (((255, 255, 255), (0, 0, 0)), ((0, 0, 0), (255, 255, 255)), ((250, 214, 20), (20, 50, 150)), ((200, 20, 30), (200, 20, 30)),
                     ((120, 190, 232), (255, 255, 255)), ((20, 120, 60), (30, 140, 70)), ((255, 255, 255), (255, 255, 255)), ((90, 94, 106), (92, 96, 108)),
                     ((140, 200, 110), (255, 255, 255))):
        a, b = Q.colores_club(uno, dos)
        assert Q.distancia(a, b) >= 120, (uno, dos, a, b)
        for hora in ('dia', 'noche'):
            p = Q.Paleta(uno, dos, hora)
            for suelo in ('pasto', 'pasto2', 'asfalto'):
                assert Q.distancia(a, D.Paleta(uno, dos)[suelo]) > 40, (uno, dos, suelo)
            assert p['fuerte'] != p['pasto']
    print("  test_colores_dificiles: OK")


def test_obra_por_partes():
    """La obra arranca en el edificio de hoy, crece con los días y termina siendo el nuevo."""
    p = Q.Paleta(ROJO, BLANCO)
    volumen = lambda l: sum((s.x1 - s.x0) * (s.y1 - s.y0) * (s.z1 - s.z0) for s in l)
    for k in D.LOTES:
        for n in range(1, 5):
            viejo, nuevo = Q.armar(k, n, p, '').s, Q.armar(k, n + 1, p, '').s
            assert D.en_obra(viejo, nuevo, 0, p) == viejo
            tam = [volumen(D.en_obra(viejo, nuevo, f, p)) for f in (.1, .3, .5, .7, .9, 1)]
            assert all(b >= a - .01 for a, b in zip(tam, tam[1:])), (k, n, tam)
            assert abs(tam[-1] - volumen(nuevo)) < .02 * volumen(nuevo) + .01, (k, n)
            assert D.partes_estreno(viejo, nuevo, 0) == viejo and D.partes_estreno(viejo, nuevo, D.MS_CORTE) == nuevo
            assert len(D.piezas_fantasma(k, n, '', p)) <= (9 if k == 'estadio' else 5)
    print("  test_obra_por_partes: OK")


def test_camaras():
    v = Vista(datos(4))
    x0, y0, x1, y1 = D.MUNDO
    for a in (x0, x1):                                      # la ciudad entera cabe
        for b in (y0, y1):
            px, py = v.arriba.punto(a, b, 0)
            assert -12 <= px <= D.ANCHO + 12 and -12 <= py <= D.ALTO + 12
    for k, (x, y, w, d) in D.LOTES.items():
        px, py = v.arriba.punto(x, y, 0)
        assert v.en(px, py) == k, k
        suelo = v.arriba.suelo(px, py)
        assert math.dist(suelo[:2], (x, y)) < .01
        dist = {round(D.cerca(k, 4, i).dist, 3) for i in range(7)}
        assert len(dist) == 1, "al girar no se acerca ni se aleja"
    s = pygame.Surface((1280, 720)).convert()
    v.ir('tienda', 1000)
    alturas = []
    for ms in range(1000, 2200, 100):
        v.paso(ms, False)
        v.dibujar(s, (16, 60), ms, False)
        alturas.append(v.cam.ojo[2])
    assert not v.volando() and all(b <= a + .01 for a, b in zip(alturas, alturas[1:])), alturas
    assert alturas[0] - alturas[1] < alturas[4] - alturas[5], "arranca suave"
    v.ir(None, 3000)
    v.paso(5000, False)
    assert v.cam is v.arriba
    v.ir('clinica', 6000, True)                             # sin animaciones, de una
    v.paso(6000, True)
    assert not v.volando() and v.quieta(True)
    print("  test_camaras: OK")


def test_tiempos():
    """No mide con lupa (la máquina puede estar ocupada): que nada se haya vuelto diez veces más lento."""
    e, s = D.Escena(datos(5)), pygame.Surface((D.ANCHO, D.ALTO)).convert()
    f = D.Foto(e, D.general())

    def medir(que, n=60):
        t = []
        for i in range(n):
            e.paso(.016)
            G.cupo(4)
            a = time.thread_time()
            que(i)
            t.append((time.thread_time() - a) * 1000)
        return sorted(t[10:])[len(t[10:]) // 2]
    arriba = medir(lambda i: f.dibujar(s))
    giro = medir(lambda i: e.pintar(s, D.cerca('estadio', 5, .5 + i * .002)))
    assert arriba < 25 and giro < 60, (arriba, giro)
    print(f"  test_tiempos: arriba {arriba:.1f} ms, girando en el estadio {giro:.1f} ms: OK")


if __name__ == '__main__':
    for _n, _f in list(globals().items()):
        if _n.startswith('test_') and callable(_f):
            _f()
    print("OK test_ciudad_dron")
