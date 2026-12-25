# -*- coding: utf-8 -*-
"""La vida de la cantera: niebla del potencial, planes, mentores, liga juvenil, sucesos, captación, salón, guardado,
dos temporadas seguidas y el recorrido de la pantalla con teclado."""
import copy
import json
import os
import random
import sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [RAIZ, os.path.join(RAIZ, 'tests')]
import test_control_pantallas as T   # noqa: E402  (deja pygame y el camino de main.py listos)
import pygame   # noqa: E402

from datetime import timedelta   # noqa: E402
from alpha_football import cantera as K, cantera_liga as LJ, cantera_vida as VI, correo as C, temporada as TT   # noqa: E402
from alpha_football.data import cantera_banco as B   # noqa: E402
from alpha_football.ui import cantera_piezas as P, cantera_screen as CS, manga as M, vinetas as V   # noqa: E402

_fecha = TT.fecha
TT.fecha = lambda e: e.get('_hoy') or _fecha(e)          # el calendario se mueve a mano


def partida():
    e = T.carrera()
    e['_hoy'] = TT.inicio(e)
    K.revisar_jornada(e, random.Random(1))
    return e


def avanzar(e, dias, paso=4):
    fin = e['_hoy'] + timedelta(days=dias)
    while e['_hoy'] < fin:
        e['_hoy'] = min(fin, e['_hoy'] + timedelta(days=paso))
        K.revisar_jornada(e, random.Random(e['_hoy'].toordinal()))


def test_banco():
    assert 18 <= len(B.RASGOS) and len(B.SUCESOS) >= 14
    s = {'n': "Ana Paz", 'c': "Paz", 'd': "Ríos", 'edad': 16, 'rival': "Rival", 'figura': "Gómez", 'monto': 100_000, 'clave': ''}
    for k, d in B.SUCESOS.items():
        assert 2 <= len(d['opciones']) <= 3 and d['escena'] in P.ESCENAS, k
        for o in d['opciones']:
            textos = [o['t']] + ([o['bien'][0], o['mal'][0]] if 'p' in o else [o['r']])
            assert all('{' not in VI._llenar(s, t) for t in textos + [d['titulo'], d['texto']]), k
            for ef in (o['bien'][1] + o['mal'][1] if 'p' in o else o['ef']):
                assert ef[0] in ('animo', 'crece', 'mentor', 'saber', 'todos', 'otro', 'plata', 'contrato', 'doble', 'vender', 'se_va', 'hermano'), ef
    assert all(k in P.ESCENAS for k in B.RELATO)
    print("  test_banco: OK")


def test_fichas_y_niebla():
    e = partida()
    for j in K.cantera(e):
        f = VI.ficha(e, j)
        assert len(set(f['rasgos'])) == 2 and f['origen'] in B.ORIGENES and VI.origen(f)[1]
        a, b = VI.rango(e, j)
        assert a <= j.potencial <= b and b - a >= 8, (a, j.potencial, b)
        antes = (a, b)
        for saber in (.3, .6, 1.0):                                    # los rangos se van cerrando uno dentro del otro
            f['saber'] = saber
            a, b = VI.rango(e, j)
            assert antes[0] <= a <= j.potencial <= b <= antes[1]
            antes = (a, b)
        assert b - a <= VI.ANCHO_MIN + 1
        f['saber'] = 0
    j = K.cantera(e)[0]                                                # al subir sigue con niebla y luego se aclara
    ident, exacto = j.id, str(j.potencial)
    assert K.subir(e, ident)[0]
    m = next(x for x in e['mi_equipo'].jugadores if x.id == ident)
    assert '-' in VI.pot_texto(m) and int(VI.pot_texto(m).split('-')[0]) <= m.potencial <= int(VI.pot_texto(m).split('-')[1])
    assert VI.pot_texto(type(m).from_dict(json.loads(json.dumps(m.to_dict())))) == VI.pot_texto(m)
    for _ in range(12):
        VI._aclarar_mayores(e)
    assert VI.pot_texto(m) == exacto
    print("  test_fichas_y_niebla: OK")


def test_partida_vieja():
    """Una partida de antes, a mitad de temporada: conserva sus chicos y la liga se pone al día sin regalar crecimiento."""
    e = T.carrera()
    e['_hoy'] = TT.inicio(e) + timedelta(days=150)
    K.cantera(e)
    e['datos_carrera']['cantera_ultima'] = K._hito(e)
    antes = copy.deepcopy(e['datos_carrera']['cantera'])
    assert 'cantera_vida' not in e['datos_carrera']
    K.revisar_jornada(e)
    assert e['datos_carrera']['cantera'] == antes
    v = e['datos_carrera']['cantera_vida']
    assert v['liga']['ronda'] > 3 and not v['sucesos']
    e['datos_carrera']['cantera_vida'] = "roto"                       # basura guardada: se rehace
    K.revisar_jornada(e)
    assert isinstance(e['datos_carrera']['cantera_vida'], dict) and e['datos_carrera']['cantera'] == antes
    print("  test_partida_vieja: OK")


def test_plan_y_mentor():
    e = partida()
    chicos = K.cantera(e)
    j = next(x for x in chicos if VI.puestos_posibles(x))
    assert VI.poner_foco(e, j.id, 'fisico') and not VI.poner_foco(e, j.id, 'magia')
    p = VI.puestos_posibles(j)[0]
    assert VI.poner_foco(e, j.id, 'puesto', p) and VI.ficha(e, j)['puesto'] == p
    ms = VI.mentores(e)
    assert ms and all(m.edad >= VI.EDAD_MENTOR for m in ms)
    for c, m in zip(chicos, ms[:3]):
        assert VI.poner_mentor(e, c.id, m.id)[0]
    if len(ms) > 3:
        assert not VI.poner_mentor(e, chicos[3].id, ms[3].id)[0]      # tope de parejas
    assert VI.poner_mentor(e, chicos[4].id, ms[0].id)[0] and len(VI.parejas(e)) == 3     # cambia de ahijado
    assert not VI.ficha(e, chicos[0])['mentor']
    m, f = copy.copy(ms[0]), VI.ficha(e, chicos[4])
    m.personalidad = 'profesional'
    buena = VI.quimica(m, chicos[4], f)
    m.personalidad = 'polemico'
    assert buena > 0 > VI.quimica(m, chicos[4], f)
    avanzar(e, 200)
    assert any(p in x.puestos_sec for x in K.cantera(e) + e['mi_equipo'].jugadores if x.id == j.id) \
        or VI.ficha(e, j)['curso'] > 0 or not any(x.id == j.id for x in K.cantera(e))
    print("  test_plan_y_mentor: OK")


def test_liga_y_copa():
    for n in (2, 7, 8):                                                # todos contra todos, ida y vuelta
        pares = [p for r in range(2 * (n - 1 + n % 2)) for p in LJ.cruces(n, r)]
        assert len(pares) == len(set(pares)) == n * (n - 1), n
    e = partida()
    avanzar(e, 355)
    v = VI.vida(e)
    liga, copa = v['liga'], v['torneo']
    assert liga['ronda'] == LJ.RONDAS and all(t[0] == LJ.RONDAS for t in liga['tabla'])
    assert sum(t[4] for t in liga['tabla']) == sum(t[5] for t in liga['tabla']) and len(liga['mios']) == LJ.RONDAS
    assert copa['campeon'] is not None and [len(x) for x in copa['llaves']] == [4, 2, 1]
    assert 4 <= len(copa['guion']) <= 8 and copa['guion'][0]['tipo'] == 'salida' and copa['guion'][-1]['tipo'] in ('gana', 'campeon', 'pierde')
    assert any(m['asunto'].startswith(("Terminó la Liga", "Campeones de la Liga")) for m in C.bandeja(e))
    n = v['n']                                                         # el mismo día no juega dos veces
    K.revisar_jornada(e)
    assert VI.vida(e)['n'] == n
    print("  test_liga_y_copa: OK")


def _suceso(e, clave):
    v, j = VI.vida(e), K.cantera(e)[0]
    for x in K.cantera(e):
        VI.ficha(e, x)
    s = {'id': 1, 'clave': clave, 'chico': j.id, 'n': j.nombre_completo, 'c': j.apellido, 'edad': j.edad, 'ronda': 0, 'rival': e['liga'].equipos[3].nombre,
         'd': K.cantera(e)[1].apellido, 'otro': K.cantera(e)[1].id, 'figura': e['mi_equipo'].jugadores[0].apellido, 'monto': 500_000}
    v['sucesos'] = [s]
    return j


def test_sucesos_todas_las_salidas():
    for clave, d in B.SUCESOS.items():
        for i in range(len(d['opciones'])):
            for suerte in (0, 1):
                e = _E or partida()
                foto = copy.deepcopy(e['datos_carrera'])
                caja, n = e['mi_equipo'].balance, len(K.cantera(e))
                j = _suceso(e, clave)
                az = VI._azar
                VI._azar = lambda *_a: type('R', (random.Random,), {'random': lambda _s: suerte * .999})(3)
                res = VI.resolver(e, 1, i)
                VI._azar = az
                assert res['texto'] and '{' not in res['texto'] and not VI.sucesos(e), clave
                assert abs(e['mi_equipo'].balance - caja) <= max(1_000_000, VI._ingresos(e) * .004), clave
                assert n - 1 <= len(K.cantera(e)) <= n + 1
                if clave == 'oferta' and i == 0:
                    rival = e['liga'].equipos[3]
                    assert any(x.id == j.id for x in rival.jugadores) and e['mi_equipo'].balance == caja + 500_000
                    rival.jugadores[:] = [x for x in rival.jugadores if x.id != j.id]
                json.dumps(e['datos_carrera'], default=str)
                e['datos_carrera'], e['mi_equipo'].balance = foto, caja
    print("  test_sucesos_todas_las_salidas: OK")


def test_sucesos_por_temporada():
    e = partida()
    vistos = set()
    while (e['_hoy'] - TT.inicio(e)).days < 350:
        avanzar(e, 4)
        vistos |= {s['id'] for s in VI.sucesos(e)}
        assert all(s['chico'] in {j.id for j in K.cantera(e)} for s in VI.sucesos(e))
    assert 3 <= len(vistos) <= 6, len(vistos)
    print("  test_sucesos_por_temporada: OK")


def test_captacion():
    e = partida()
    mi, caja = e['mi_equipo'], e['mi_equipo'].balance
    ok, _m = VI.buscar(e, 'region', 'DEF')
    assert ok and mi.balance == caja - VI.precio(e, B.ZONAS['region'][2])
    assert not VI.buscar(e, 'barrio')[0]                               # una por temporada
    avanzar(e, VI.DIAS_PRUEBA + 1)
    ps = VI.prospectos(e)
    assert len(ps) == VI.PROSPECTOS and sum(p[0].posicion == 'DEF' for p in ps) >= 4
    assert all(15 <= p[0].edad <= 17 and p[0].potencial > p[0].overall and p[2][0] <= p[0].overall <= p[2][1] for p in ps)
    n = len(K.cantera(e))
    assert not VI.elegir(e, [])[0] and not VI.elegir(e, [0, 1, 2])[0]
    assert VI.elegir(e, [1, 4])[0] and len(K.cantera(e)) == n + 2 and not VI.elegir(e, [0])[0]
    mi.balance = 0
    VI.vida(e)['captacion'] = None
    assert not VI.buscar(e, 'extranjero')[0] and mi.balance == 0       # sin caja no hay viaje
    print("  test_captacion: OK")


def test_contrato_prestamo_y_casa():
    e = partida()
    chicos, mi = CS.ordenar(K.cantera(e)), e['mi_equipo']
    for j in chicos[:VI.MAX_CONTRATOS]:
        assert VI.firmar_contrato(e, j.id)[0]
    assert not VI.firmar_contrato(e, chicos[0].id)[0] and not VI.firmar_contrato(e, chicos[VI.MAX_CONTRATOS].id)[0]
    assert VI.prob_salida(e, chicos[0], .4) < .4 == VI.prob_salida(e, chicos[-1], .4)
    destinos = VI.destinos_prestamo(e, chicos[1])
    assert len(destinos) == 3 and len({d[0].nombre for d in destinos}) == 3
    ok, _t = VI.prestar(e, chicos[1].id, destinos[0][0], 12)
    assert ok and chicos[1].id not in [j.id for j in K.cantera(e)]
    assert K.subir(e, chicos[0].id)[0] and K.liberar(e, chicos[-1].id)
    casa = {x['id']: x for x in VI.de_la_casa(e)}
    assert casa[chicos[0].id]['donde'] == "En tu primer equipo" and casa[chicos[0].id]['hoy'] > 0
    assert casa[chicos[-1].id]['como'] == 'liberado' and casa[chicos[-1].id]['j'] is None and casa[chicos[-1].id]['como_va']
    assert chicos[1].id in casa and VI.resumen_casa(e)['subieron'] == 2
    print("  test_contrato_prestamo_y_casa: OK")


def test_guardado_y_dos_temporadas():
    e = partida()
    VI.poner_foco(e, K.cantera(e)[0].id, 'tecnica')
    ids = {j.id for j in K.cantera(e)}
    for t in (1, 2):
        e['temporada'] = t
        e['_hoy'] = TT.inicio(e)
        avanzar(e, 350, 6)
        e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))            # guardar y cargar
        assert all(VI.ficha(e, j)['evo'] for j in K.cantera(e))
        assert VI.vida(e)['liga']['temporada'] == t and VI.vida(e)['liga']['ronda'] == LJ.RONDAS
    assert ids & {x['id'] for x in VI.de_la_casa(e)} or ids & {j.id for j in K.cantera(e)}
    assert len(json.dumps(e['datos_carrera']['cantera_vida'])) < 80_000
    otro = e['liga'].equipos[5]                                        # cambiar de club: cuaderno nuevo, los de la casa quedan
    casa = json.dumps(e['datos_carrera'].get('cantera_casa'))
    e['mi_equipo'] = otro
    K.revisar_jornada(e)
    assert VI.vida(e)['club'] == otro.nombre and json.loads(casa).items() <= e['datos_carrera']['cantera_casa'].items()
    print("  test_guardado_y_dos_temporadas: OK")


def test_ignorarla_no_regala_nada():
    """Sin tocar nada, en promedio los chicos crecen aquí lo mismo que antes (cero)."""
    suma = n = 0
    for semilla in range(6):
        e = partida()
        e['datos_carrera']['cantera_vida']['semilla'] = semilla
        antes = {j.id: VI.media_exacta(j) for j in K.cantera(e)}
        avanzar(e, 170, 6)                                             # antes de la renovación de mitad
        for j in K.cantera(e):
            if j.id in antes:
                suma, n = suma + VI.media_exacta(j) - antes[j.id], n + 1
    assert abs(suma / n) < .6, suma / n
    print(f"  test_ignorarla_no_regala_nada: OK ({suma / n:+.2f} de media)")


# ════════════════════════════════════════════════════════════ pantalla
def test_fallas_de_la_revision():
    from alpha_football.market import PLANTILLA_MAXIMA
    e = partida()                                                       # el libro lleno de gente que sí llegó
    casa, mi = VI._casa(e)['chicos'], e['mi_equipo']
    casa[:] = [{'id': 10 ** 7 + i, 'nombre': "A", 'apellido': f"B{i}", 'como': 'subio', 'club': '', 'plata': 0} for i in range(VI.MAX_CASA)]
    j = K.cantera(e)[0]
    VI.al_salir(e, j, 'liberado')
    assert len(casa) == VI.MAX_CASA and casa[-1]['apellido'] == j.apellido and casa[-1]['como'] == 'liberado'

    e = partida()                                                       # la tecla 3 donde solo hay dos opciones, y sin plata
    mi = e['mi_equipo']
    _suceso(e, 'seleccion')
    s = VI.sucesos(e)[0]
    assert VI.resolver(e, s['id'], 2) == {} and s in VI.sucesos(e)
    _suceso(e, 'padres')
    s, mi.balance = VI.sucesos(e)[0], 0
    contrato = VI.ficha(e, next(x for x in K.cantera(e) if x.id == s['chico'])).get('contrato')
    assert VI.resolver(e, s['id'], 0) == {} and s in VI.sucesos(e) and "no alcanza" in VI.textos(e, s)['opciones'][0][1]
    assert VI.ficha(e, next(x for x in K.cantera(e) if x.id == s['chico'])).get('contrato') == contrato
    assert VI.resolver(e, s['id'], 1)                                   # la gratis sí se puede

    e = partida()                                                       # el comprador se llenó: se va a otro y ese paga
    mi, otros = e['mi_equipo'], [x for x in e['liga'].equipos if x is not e['mi_equipo']]
    lleno, j = otros[0], K.cantera(e)[0]
    while len(lleno.jugadores) < PLANTILLA_MAXIMA:
        lleno.jugadores.append(copy.deepcopy(lleno.jugadores[0]))
    caja, suma = mi.balance, sum(x.balance for x in otros)
    assert VI._vender(e, j, lleno.nombre, 100_000)
    duenos = [x for x in otros if any(y is j for y in x.jugadores)]
    assert len(duenos) == 1 and duenos[0] is not lleno and not any(x.id == j.id for x in K.cantera(e))
    assert mi.balance == caja + 100_000 and sum(x.balance for x in otros) == suma - 100_000
    for x in otros:
        x.balance = 0
    assert VI._rival_que_compra(e, random.Random(1), 50_000) == ''

    e = partida()                                                       # liga de cuatro: una copa, no dos
    e['liga'].equipos = [e['mi_equipo']] + [x for x in e['liga'].equipos if x is not e['mi_equipo']][:3]
    VI._casa(e)['titulos'].clear()
    VI._abrir_temporada(e, VI.vida(e), random.Random(3))
    avanzar(e, 330)
    t = VI.vida(e)['torneo']
    assert t['campeon'] is not None and len(t['llaves']) == 2, t['llaves']
    print("  test_fallas_de_la_revision: OK")


def cuadros(e, *teclas):
    for k in teclas or (None,):
        T.cuadro(e, [T.tecla(k)] if k else ())
        assert e['current_screen'] == 'cantera_screen'
    T.cuadro(e)


def test_pantalla_con_teclado():
    e = partida()
    e['animaciones'] = False
    T.abrir('cantera_screen', e)
    assert T.NAV.enfocado()['texto'].startswith('SUBIR')
    n = len(K.cantera(e))
    for tab in ('equipo', 'captacion', 'casa', 'chicos'):
        cuadros(e, pygame.K_TAB)
        assert e['cantera_tab'] == tab
        bl = T.NAV.blancos()
        assert len(T.alcanzables(bl)) == len(bl), (tab, [b['texto'] for i, b in enumerate(bl) if i not in T.alcanzables(bl)])
    j = CS._elegido(e)
    cuadros(e, pygame.K_p)
    assert e['cantera_ventana']['tipo'] == 'plan'
    cuadros(e, pygame.K_DOWN, pygame.K_DOWN, pygame.K_RETURN)
    assert VI.ficha(e, j)['foco'] != 'libre'
    cuadros(e, pygame.K_RIGHT, pygame.K_DOWN, pygame.K_RETURN)
    cuadros(e, pygame.K_ESCAPE)
    assert not e.get('cantera_ventana') and len(K.cantera(e)) == n
    cuadros(e, pygame.K_c)
    assert VI.con_contrato(e, VI.ficha(e, j))
    _suceso(e, 'guayos')
    cuadros(e, pygame.K_d)
    assert e['cantera_ventana']['tipo'] == 'decision'
    cuadros(e, pygame.K_1)
    assert e['cantera_ventana']['fin']['texto']
    cuadros(e, pygame.K_RETURN)
    assert not e.get('cantera_ventana')
    cuadros(e, pygame.K_t)
    assert e['cantera_ventana']['tipo'] == 'prestamo'
    cuadros(e, pygame.K_ESCAPE)
    e['cantera_tab'] = 'captacion'
    cuadros(e)
    CS._Z.pulsar((1100, 610))
    avanzar(e, 25)
    cuadros(e)
    for i in (0, 1):
        CS._marcar(e, i)
    CS._quedarse(e)
    assert VI.vida(e)['captacion']['estado'] == 'hecha'
    cuadros(e)
    avanzar(e, 190)
    e['cantera_tab'] = 'equipo'
    cuadros(e, pygame.K_v)
    assert e['cantera_ventana']['tipo'] == 'partido'
    V.esperar(30)
    cuadros(e, pygame.K_ESCAPE)
    assert T.cuadro(e, [T.tecla(pygame.K_ESCAPE)]) == 'league_screen'
    print("  test_pantalla_con_teclado: OK")


def test_letra_y_nombres_largos():
    """Ninguna letra por debajo de 14 px y ningún texto fuera de la pantalla, ni con nombres largos."""
    e = partida()
    e['animaciones'] = False
    avanzar(e, 215)
    lista = K.cantera(e)
    for j in lista:
        j.nombre, j.apellido = "Maximiliano Bartolomé", "Fernández de la Vega"
    K._guardar(e, lista)
    e['mi_equipo'].jugadores.sort(key=lambda j: j.id)
    for i in range(3):
        K.subir(e, K.cantera(e)[0].id)
    chicas, fuera = set(), set()
    crudo = M.imagen_texto

    def mirar(t, px, estilo, color):
        if px < 14 and t not in ('9+',) and T._en_cantera[0]:
            chicas.add((t, px))
        return crudo(t, px, estilo, color)
    texto = M.texto

    def con_marco(screen, *a, **k):
        r = texto(screen, *a, **k)
        if screen.get_size() == (1280, 720) and not screen.get_rect().contains(r):
            fuera.add((str(a[0]), tuple(r)))
        return r
    T._en_cantera = [True]
    M.imagen_texto, M.texto = mirar, con_marco
    try:
        T.abrir('cantera_screen', e)
        for tab in ('chicos', 'equipo', 'captacion', 'casa'):
            e['cantera_tab'] = tab
            cuadros(e)
        e['cantera_tab'] = 'chicos'
        for w in ('plan', 'prestamo'):
            CS._abrir(e, w)
            cuadros(e)
            e.pop('cantera_ventana')
        for clave in B.SUCESOS:
            _suceso(e, clave)
            CS._abrir(e, 'decision')
            cuadros(e)
            e.pop('cantera_ventana')
        CS._abrir(e, 'partido')
        cuadros(e)
        V.esperar(60)
        cuadros(e, pygame.K_ESCAPE)
    finally:
        M.imagen_texto, M.texto = crudo, texto
    assert not chicas, chicas
    assert not fuera, fuera
    print("  test_letra_y_nombres_largos: OK")


_E = None

if __name__ == '__main__':
    pruebas = [v for k, v in list(globals().items()) if k.startswith('test_') and callable(v)]
    mal = 0
    for f in pruebas:
        try:
            if f is test_sucesos_todas_las_salidas:
                _E = partida()
            f()
        except Exception as x:
            import traceback
            traceback.print_exc()
            print(f"  {f.__name__}: FAIL - {x}")
            mal += 1
    print(f"\n{len(pruebas) - mal}/{len(pruebas)} tests pasaron")
    sys.exit(1 if mal else 0)
