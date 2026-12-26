# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — La tercera tanda de estadios: junta las filas de estadio_piezas_a/_b/_c/_d y las
herramientas que comparten. Solo geometría, igual que estadio_piezas.
"""
import math

from alpha_football.ui import estadio_piezas as P
from alpha_football.ui.estadio_piezas import PI, caja, cara, hx, linea, pt


def con_cerca(piezas, cerca):
    """Las mismas piezas, adelantadas: se pintan encima de lo que tengan a esa distancia."""
    for q in piezas:
        q['cerca'] = max(q.get('cerca') or 0, cerca)
    return piezas


def poligono(p, col, f=.5, cerca=2, **k):
    """Una cara suelta que se ve por los dos lados (3 o más puntos 3D, planos)."""
    return cara(p, hx(col) if isinstance(col, str) else col, f, dos=1, cerca=cerca, **k)


def globo(x, y, z, r, colores, gajos=10, pisos=5, cerca=3):
    """Una esfera de centro (x, y, z). `colores`: uno por gajo, en ciclo."""
    v = lambda i, j: (x + r * math.sin(PI * j / pisos) * math.cos(2 * PI * i / gajos),
                      y + r * math.sin(PI * j / pisos) * math.sin(2 * PI * i / gajos), z - r * math.cos(PI * j / pisos))
    r_ = []
    for i in range(gajos):
        for j in range(pisos):
            q = [v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)]
            q = q[1:] if j == 0 else q[:3] if j == pisos - 1 else q
            r_.append(cara(q, hx(colores[i % len(colores)]), .7, cerca=cerca))
    return r_


def pino(x, y, h, col='2f7d3b', cerca=1):
    r = [linea((x, y, 0), (x, y, h * .3), col=hx('6b4326'), cerca=cerca)]
    for z0, z1, w in ((.2, .7, .26), (.5, 1.0, .19)):
        b = [(x + sx * w * h, y + sy * w * h, z0 * h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        r += [cara([b[i], b[(i + 1) % 4], (x, y, z1 * h)], hx(col), .4, cerca=cerca) for i in range(4)]
    return r


def casa(x, y, w, d, h, col, techo='8c3322', a_lo_largo='x', v=(2, 1), cerca=2):
    """Casita con techo de dos aguas; la cumbrera va a lo largo de x o de y."""
    r = caja(x, y, w, d, 0, h, hx(col), v=v)[:4]
    a, b, c, e = [(x + sx * w * .54, y + sy * d * .54, h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    z = h + min(w, d) * .5
    if a_lo_largo == 'x':
        p, q = (x - w * .54, y, z), (x + w * .54, y, z)
        r += [cara([a, b, q, p], hx(techo)), cara([c, e, p, q], hx(techo)), cara([e, a, p], hx(col)), cara([b, c, q], hx(col))]
    else:
        p, q = (x, y - d * .54, z), (x, y + d * .54, z)
        r += [cara([b, c, q, p], hx(techo)), cara([e, a, p, q], hx(techo)), cara([a, b, p], hx(col)), cara([c, e, q], hx(col))]
    return con_cerca(r, cerca)


def montana(x, y, w, h, col='6f8f5a', nieve=None, cerca=-8):
    """Un cerro al fondo (y > 0). `nieve`: color de la punta."""
    pico = (x, y + 1.5, h)
    base = [(x - w / 2, y - 1.5, 0), (x + w * .08, y - 3.5, 0), (x + w / 2, y - 1.5, 0), (x, y + 4, 0)]
    r = [poligono([base[i], base[(i + 1) % 4], pico], col if i != 1 else P.hx(col) and tuple(int(c * .84) for c in hx(col)), cerca=cerca)
         for i in range(4)]
    if nieve:
        m = lambda q, k: tuple(a + (b - a) * k for a, b in zip(q, pico))
        r += [poligono([m(base[i], .66), m(base[i + 1], .66), pico], nieve, cerca=cerca + .3) for i in range(2)]
    return r


def palabra(texto, x, y, z, alto, ancho_letra, col=(255, 255, 255), cerca=6):
    """Letras paradas mirando al frente, centradas en x."""
    an = [ancho_letra(ch) * alto * 1.32 for ch in texto]
    r, a = [], x - sum(an) / 2
    for ch, w in zip(texto, an):
        if ch != ' ':
            r.append({'l': ch, 'c': col, 'f': .6, 'p': [(a, y, z), (a + w, y, z), (a + w, y, z + alto), (a, y, z + alto)], 'cerca': cerca, 'borde': True})
        a += w
    return r


def anillo_de(c, n, cuanto=0.0, desde=0.0, hay=None):
    """[(t, x, y, alto de la grada ahí)]: n puntos repartidos alrededor, `cuanto` unidades por fuera del borde."""
    r = []
    for i in range(n):
        t = 2 * PI * (i + .5) / n + desde
        if c['H'](t) and (not hay or hay(t)):
            r.append((t, *pt(c['F'], c['borde'](t) + cuanto, t, 0)[:2], c['H'](t)))
    return r


CLUBES, FIG, CUENCOS, TITULOS, NIVELES = {}, {}, {}, {}, {}


def reunir():
    from alpha_football.ui import estadio_piezas_a, estadio_piezas_b, estadio_piezas_c, estadio_piezas_d
    for m in (estadio_piezas_a, estadio_piezas_b, estadio_piezas_c, estadio_piezas_d):
        for destino, nombre in ((CLUBES, 'CLUBES'), (FIG, 'FIG'), (CUENCOS, 'CUENCOS'), (TITULOS, 'TITULOS'), (NIVELES, 'NIVELES')):
            destino.update(getattr(m, nombre))
    for clave, fila in CUENCOS.items():
        if FIG[clave][2] < 3.5:               # en los óvalos la fachada se voltea pronto: el nombre va más apretado
            fila.setdefault('ancho_letras', 15.5)
