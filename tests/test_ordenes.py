# -*- coding: utf-8 -*-
"""Órdenes, papeles, marca al crack, DT rival que se adapta y segundo entrenador.
Guion suelto: python tests/test_ordenes.py"""
import copy
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging  # noqa: E402
logging.disable(50)

from alpha_football import ambiente as A  # noqa: E402
from alpha_football import engine as E  # noqa: E402
from alpha_football import ordenes as O  # noqa: E402
from alpha_football import partido_ctx as PC  # noqa: E402
from alpha_football.models import Equipo  # noqa: E402
from test_motor_duelos import gemelos, sano  # noqa: E402


def promedio(a, b, n=1500, semilla=5):
    """(goles de a, goles de b) por partido, alternando la localía."""
    random.seed(semilla)
    ga = gb = 0
    for i in range(n):
        sano(a, b)
        r = E.simular_partido(a, b, aplicar_fisico=False) if i % 2 else E.simular_partido(b, a, aplicar_fisico=False)
        l, v = r.goles_local, r.goles_visitante
        ga, gb = (ga + l, gb + v) if i % 2 else (ga + v, gb + l)
    return ga / n, gb / n


def lado(eq, cambios=None):
    return eq, O.plan(eq, eq.estilo_dt, cambios), eq.estilo_dt, E._once_titular(eq)


def test_sin_ordenes_nada_cambia():
    a, b = gemelos()
    for ea in O.PLAN_ESTILO:
        for eb in O.PLAN_ESTILO:
            a.estilo_dt, b.estilo_dt = ea, eb
            assert O.ventajas(*lado(a), *lado(b)) == (0.0, 0.0), (ea, eb)
            assert abs(O.gasto(O.plan(a, ea), ea) - 1.0) < 1e-9
    ctx = PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b))
    assert E._tactica(ctx, 'l', a, b) is None


def test_cada_orden_tiene_su_contra():
    a, b = gemelos()
    total = lambda ca, cb: (lambda v: v[0] + O.PESO_CALIDAD * v[1])(O.ventajas(*lado(a, ca), *lado(b, cb)))  # noqa: E731
    largo, corto = {'ritmo': 1}, {'ritmo': -1}
    assert total(largo, {'linea': 1}) > total(largo, {'linea': -1}), "el balón largo castiga la línea alta"
    assert total(corto, {'linea': -1}) > total(largo, {'linea': -1}), "al encerrado se le gana con paciencia"
    assert total(corto, {'presion': 1}) < total(corto, {}) < total(largo, {'presion': 1}) + 0.05
    assert total({'ancho': 1}, {'ancho': -1}) > total({'ancho': 1}, {'ancho': 1})
    for k in O.PALANCAS:                      # ninguna orden es buena contra todo el mundo
        for v in (-1, 1):
            netos = [O.valor(lado(a, {k: v}), lado(b, {q: w})) - O.valor(lado(a), lado(b, {q: w}))
                     for q in O.PALANCAS for w in (-1, 1)]
            assert min(netos) < 0, (k, v, "siempre conviene")


def test_se_nota_en_el_marcador_sin_romperlo():
    a, b = gemelos()
    b.ordenes = {'linea': 1}
    a.ordenes = {'ritmo': 1}
    bien = promedio(a, b)
    a.ordenes = {'ritmo': -1}
    mal = promedio(a, b)
    print("   contra línea alta: directo", bien, "pausado", mal)
    assert bien[0] > mal[0] + 0.05
    assert bien[0] < 1.6 * mal[0], "una sola orden no puede ganar el partido"


def test_defender_con_otra_formacion():
    a, b = gemelos()
    normal = promedio(a, b, 5000)          # la diferencia es de 4 o 5 centésimas: con menos partidos manda el azar
    a.ordenes = {'sin_balon': '5-3-2'}
    atras = promedio(a, b, 5000)
    print("   normal", normal, "con 5-3-2 sin balón", atras)
    assert atras[1] < normal[1] and atras[0] < normal[0]


def test_marcar_al_crack():
    a, b = gemelos()
    estrella = O.crack(E._once_titular(b))
    for k in ('ataque', 'tecnica'):
        setattr(estrella, k, 95)

    def goles():
        random.seed(3)
        n = tarjetas = 0
        for _ in range(1200):
            sano(a, b)
            r = E.simular_partido(a, b, aplicar_fisico=False)
            n += sum(1 for e in r.eventos if e['tipo'] == 'gol' and e['jugador'] is estrella)
            tarjetas += sum(1 for e in r.eventos if e['tipo'] == 'amarilla' and e.get('jugador') is perro)
        return n, tarjetas
    perro = O.perro(E._once_titular(a))
    suelto, t0 = goles()
    a.ordenes = {'marca': [estrella.id, estrella.nombre_completo]}
    marcado, t1 = goles()
    print("   goles del crack: suelto", suelto, "marcado", marcado, "· amarillas del que marca", t0, t1)
    assert suelto * 0.5 < marcado < suelto * 0.85 and t1 > t0 * 1.3


def test_papeles():
    a, b = gemelos()
    once = E._once_titular(a)
    lat = next(j for j in once if j.posicion == 'DEF')
    assert O.peso_ataque(lat, {'roles': {O.llave(lat): 'sube'}}) > 2 > O.peso_ataque(lat, {'roles': {}})
    assert set(O.roles_de('LD')) == {'sube', 'guarda'} and len(O.roles_de('DC')) == 4 and not O.roles_de('POR')
    a.ordenes = {'roles': {O.llave(lat): 'sube'}}
    oc, _ = O.ventajas(*lado(a), *lado(b))
    _, ca = O.ventajas(*lado(b), *lado(a))
    assert oc > 0 and ca > 0, "el lateral que sube da y quita"


def test_balon_parado():
    a, b = gemelos()
    a.ordenes = {'esquina': 'corto', 'libre': 'centrado', 'suben': 0}
    random.seed(1)
    vistos = set()
    for _ in range(400):
        sano(a, b)
        r = E.simular_partido(a, b, aplicar_fisico=False)
        for e in r.eventos:
            if e.get('jugada'):
                quien = e['equipo_id'], e['tipo']
                vistos.add(e['jugada'])
                assert quien
    assert {'corner', 'centro', 'libre'} <= vistos, vistos      # el rival sigue pateando directo


def _partido_user(calif, n=60, orden=None):
    a, b = gemelos()
    a.ordenes = orden or {'linea': 1, 'ritmo': -1}
    planes, iguales = [], True
    for i in range(n):
        random.seed(i)
        sano(a, b)
        amb = A.Ambiente(dt={'v': ("Don Pizarra", calif)})
        amb.clave = str(i)
        ctx = PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b), auto_l=False, auto_v=True)
        ctx.ambiente = amb
        O.preparar(ctx, a, b, 'l')
        revelado = ctx.copia()
        _, _, ev = E.simular_rango(a, b, 1, 90, ctx=ctx, ment_l='normal', ment_v='ia')
        for e in ev:
            PC.aplicar_evento(revelado, e)
        iguales &= revelado.planes == ctx.planes
        planes.append([e for e in ev if e['tipo'] == 'plan'])
    return planes, iguales


def test_el_dt_rival_se_adapta():
    buenos, iguales = _partido_user(90)
    malos, _ = _partido_user(20)
    nb, nm = sum(map(len, buenos)), sum(map(len, malos))
    print("   cambios de pizarra en 60 partidos: DT de 90:", nb, "· DT de 20:", nm)
    assert iguales, "el estado revelado tiene que terminar igual al simulado"
    assert nb > nm > 0 and nb / 60 <= 5.5
    textos = {e['detalle'] for p in buenos for e in p}
    assert len(textos) > 4 and all(t.startswith("Don Pizarra ") for t in textos)


def test_en_el_descanso_casi_siempre_cambia():
    planes, _ = _partido_user(40)
    n = sum(any(e['minuto'] == O.DESCANSO for e in p) for p in planes)
    print("   cambia en el descanso con un DT de 40:", n, "de 60")
    assert n >= 48
    assert all(O.observacion(e['cambio']) for p in planes for e in p)


def test_la_sala_de_analisis_lo_hace_mas_certero():
    a, b = gemelos()
    acierta = {}
    for nivel in (1, 3, 5):
        bien = total = 0
        for eb in O.PLAN_ESTILO:
            b.estilo_dt = eb
            mejor = O.consejos(lado(a), lado(b), n=1)
            for i in range(60 if mejor else 0):
                c = O.consejos(lado(a), lado(b), n=1, nivel=nivel, semilla=str(i))
                assert c == O.consejos(lado(a), lado(b), n=1, nivel=nivel, semilla=str(i))
                bien += c[0]['titulo'] == mejor[0]['titulo']
                total += 1
        acierta[nivel] = bien / total
    print("   da con lo mejor:", acierta)
    assert acierta[1] < acierta[3] < acierta[5] and acierta[1] < .5 and acierta[5] > .88


def test_entre_clubes_de_la_ia_no_hay_pizarra():
    a, b = gemelos()
    random.seed(1)
    for _ in range(40):
        sano(a, b)
        assert not [e for e in E.simular_partido(a, b, aplicar_fisico=False).eventos if e['tipo'] == 'plan']


def test_prepartido_y_partido_cuentan_lo_mismo():
    a, b = gemelos()
    amb = A.Ambiente(dt={'v': ("Don Pizarra", 85)})
    for i in range(30):
        amb.clave = f"x{i}"
        ctxs = []
        for _ in range(2):
            c = PC.nuevo_estado(a, b, E._once_titular(a), E._once_titular(b), auto_l=False, auto_v=True)
            c.ambiente = amb
            O.preparar(c, a, b, 'l')
            ctxs.append(c.planes)
        assert ctxs[0] == ctxs[1]
        p = O.previa(a, b, 'l', amb)
        assert p['lectura'] and isinstance(p['puede_doler'], list)


def test_el_segundo_no_miente():
    """Hacerle caso mejora de verdad la cuenta del motor, y cuando no hay nada que mejorar lo dice."""
    a, b = gemelos()
    probados = 0
    for eb in O.PLAN_ESTILO:
        b.estilo_dt = eb
        for c in O.consejos(lado(a), lado(b)):
            assert c['titulo'] and c['porque'] and c['mejora'] in (1, 2, 3)
            assert O.valor(lado(a, c['cambio']), lado(b)) > O.valor(lado(a), lado(b))
            probados += 1
    assert probados >= 5
    plan = {}
    for _ in range(12):                       # haciéndole caso siempre, llega a «vamos bien así»
        cs = O.consejos(lado(a, plan), lado(b))
        if not cs:
            break
        plan.update(cs[0]['cambio'])
    assert not cs, (plan, cs)


def test_hacerle_caso_gana_puntos():
    a, b = gemelos()
    b.estilo_dt = 'kloppismo'
    antes = promedio(a, b, 2500)
    for _ in range(4):
        for c in O.consejos(lado(a), lado(b), n=1):
            O.aplicar(a, c['cambio'])
    despues = promedio(a, b, 2500)
    print("   ", a.ordenes, "antes", antes, "después", despues)
    assert despues[0] - despues[1] > antes[0] - antes[1]


def test_meter_la_pierna_trae_tarjetas():
    a, b = gemelos()

    def cuenta(n=2500):
        random.seed(9)
        t = g = 0
        for _ in range(n):
            sano(a, b)
            r = E.simular_partido(a, b, aplicar_fisico=False)
            t += sum(1 for e in r.eventos if e['tipo'] in ('amarilla', 'roja') and e['equipo_id'] == a.id and e['lado'] == 'l')
            g += r.goles_visitante
        return t / n, g / n
    a.ordenes = {'entradas': -1}
    suave = cuenta()
    a.ordenes = {'entradas': 1}
    duro = cuenta()
    print("   (tarjetas, goles recibidos) suaves", suave, "con todo", duro)
    assert duro[0] > suave[0] * 1.5 and duro[1] < suave[1] * 0.97


def test_la_contra_castiga_al_que_se_adelanta():
    a, b = gemelos()
    volar = {'contra': 1}
    assert O.valor(lado(a, volar), lado(b, {'linea': 1, 'presion': 1})) > O.valor(lado(a), lado(b, {'linea': 1, 'presion': 1}))
    assert O.valor(lado(a, volar), lado(b, {'linea': -1})) < O.valor(lado(a), lado(b, {'linea': -1}))
    assert O.valor(lado(a, {'entradas': 1}), lado(b, volar)) > O.valor(lado(a, {'entradas': 1}), lado(b))


def test_el_motivo_va_con_la_direccion():
    base = {k: 0 for k in O.PALANCAS}
    for k in ('linea', 'presion', 'ritmo', 'contra', 'entradas'):
        sube, baja = (O._porque({k: 0}, base, {**base, k: v}) for v in (-1, 1))
        assert sube != baja, k
    assert 'cuidar' not in O._porque({'linea': 0}, base, {**base, 'linea': -1})


def test_se_guardan():
    a, _ = gemelos()
    a.ordenes = {'linea': 1, 'esquina': 'corto', 'roles': {'5|X': 'ancla'}, 'marca': [7, 'Fulano'], 'sin_balon': '5-3-2'}
    assert Equipo.from_dict(a.to_dict()).ordenes == a.ordenes
    d = a.to_dict()
    d['ordenes'] = {'linea': 9, 'roles': {'1|A': 'volador'}, 'marca': 'x', 'sin_balon': 'abc', 'basura': 1}
    assert Equipo.from_dict(d).ordenes == {'roles': {}}
    d.pop('ordenes')
    assert Equipo.from_dict(d).ordenes == {}
    a.estilo_dt, a.ordenes = 'haramball', {}
    O.aplicar(a, {'linea': 1})
    assert a.ordenes == {'linea': 1}
    O.aplicar(a, {'linea': -1})
    assert a.ordenes == {}, "volver a lo del estilo borra la orden"


def test_vispera_del_rival():
    amb = A.Ambiente()
    amb.vispera('v', 1)
    assert amb.gasto['v'] > 1 and amb.rinde['v'] < 1 and amb.linea_vispera()
    amb = A.Ambiente()
    amb.vispera('v', -1)
    assert amb.gasto['v'] < 1 and amb.rinde['v'] == 1


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
