# -*- coding: utf-8 -*-
"""Pantalla de órdenes: abrir, elegir con ratón y teclado, cancelar, guardar, en vivo y la previa del rival.
Guion suelto: python tests/test_ordenes_panel.py"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_control_pantallas as C                     # carrera() y el cuadro de main.py
import pygame

from alpha_football import ambiente as A, formaciones as F, ordenes as O, tacticas_guardadas as TG
from alpha_football.models import Equipo
from alpha_football.ui import atajos, ayuda, manga as M, match_screen as MS, ordenes_panel as OP, prepartido_screen as P
from alpha_football.ui import tacticas_ventana as V, team_screen as T

K = pygame


def pulsa(e, k):
    return C.cuadro(e, [K.event.Event(K.KEYDOWN, key=k, mod=0, unicode='', scancode=0)])


def clic(e, r):
    return C.cuadro(e, [K.event.Event(K.MOUSEBUTTONDOWN, button=1, pos=r.center)])


def en_direccion(estilo='kloppismo', con_rival=True, **extra):
    e = C.con_partido() if con_rival else C.carrera()
    mi = e['mi_equipo']
    mi.estilo_dt, mi.ordenes = estilo, {}
    mi.alineacion_activa.titulares = F.mejor_once(mi.jugadores, mi.alineacion_activa.formacion)
    if con_rival:
        e['team_modo_prepartido'] = True
    e.update(extra)
    return C.abrir('team_screen', e), mi


def test_abre_y_cierra():
    e, _mi = en_direccion()
    clic(e, T.R_ORDENES)
    assert e.get('team_ordenes') is not None
    C.cuadro(e)
    assert C.NAV.enfocado()['texto'].startswith('1. El plan')
    clic(e, OP.R_LISTO)
    assert e.get('team_ordenes') is None
    C.cuadro(e)
    assert C.NAV.enfocado()['texto'].startswith('ÓRDENES'), "el foco vuelve a su botón"
    for k in (K.K_ESCAPE, K.K_p):
        pulsa(e, K.K_p)
        assert e.get('team_ordenes') is not None
        assert pulsa(e, k) is None and e.get('team_ordenes') is None, "sale a Dirección, no más allá"


def test_palancas_y_volver_al_estilo():
    e, mi = en_direccion()
    pulsa(e, K.K_p)
    for k in O.PALANCAS:
        for nivel in O.NIVELES[k]:
            clic(e, OP.r_nivel(k, nivel))
            assert O.plan(mi, mi.estilo_dt)[k] == nivel
            assert (k in mi.ordenes) == (nivel != O.base_de(mi.estilo_dt)[k]), "lo del estilo no se guarda"
            assert e['team_ordenes']['fase'] == OP._FASE_DE[k], "la cancha muestra el momento que cambia"
    clic(e, OP.R_SIN_NEXT)
    assert mi.ordenes['sin_balon'] in F.FORMACIONES
    clic(e, OP.R_SIN_PREV)
    assert 'sin_balon' not in mi.ordenes
    clic(e, OP.r_nivel('linea', -1))
    clic(e, OP.R_SIN_NEXT)
    O.aplicar(mi, {'suben': 0})
    clic(e, OP.R_ESTILO)
    assert mi.ordenes == {'suben': 0}, "solo borra lo que trae el estilo"


def _correr(e, ms):
    """Adelanta el reloj de la jugada sin esperar de verdad."""
    reloj, base = K.time.get_ticks, K.time.get_ticks()
    try:
        for n in range(0, ms, 40):
            K.time.get_ticks = lambda n=n: base + n
            C.cuadro(e)
    finally:
        K.time.get_ticks = reloj
    e['team_ordenes']['tick'] = None


def test_la_jugada_corre_sola_y_el_rival_responde():
    e, mi = en_direccion()
    mi.estilo_dt, mi.ordenes = 'anchelottismo', {}
    pulsa(e, K.K_p)
    v = e['team_ordenes']
    vistas = []
    for _ in range(9):
        vistas.append(v['fase'])
        _correr(e, 2000)
    assert set(vistas) == set(OP.DURA) and vistas[0] == 'con', "ataca, la pierde, defiende y la roba, sola"

    def quedan(fase, **ordenes):
        mi.ordenes = {}
        O.aplicar(mi, ordenes)
        v['fase'] = fase
        return OP._metas(v, mi, mi.alineacion_activa, O.plan(mi, mi.estilo_dt))
    atras = lambda el: min(y for _x, y in el[1:])
    assert atras(quedan('con', ritmo=1)[1]) < atras(quedan('con')[1]) < atras(quedan('con', ritmo=-1)[1]), \
        "con balón largo retrocede; si tocas corto sale a buscarte"
    assert max(y for _x, y in quedan('sin', linea=1)[0][1:]) < max(y for _x, y in quedan('sin', linea=-1)[0][1:])
    ruta = lambda fase, **o: (quedan(fase, **o), OP._ruta(v, mi.alineacion_activa, O.plan(mi, mi.estilo_dt)))[1]
    assert len(ruta('sin', presion=1)[0]) == 2 < len(ruta('sin')[0]) and not ruta('sin')[1], "si presionas, pelotazo"
    assert len(ruta('robo', contra=1)[0]) == 2
    for forma in F.lista_formaciones():                      # tres carreras al salir volando, y nadie fuera de la cancha
        mi.alineacion_activa.formacion = forma
        for fase in OP.DURA:
            for n in (-1, 1):
                yo, el = quedan(fase, **{k: n for k in O.PALANCAS})
                assert all(0 < x < 1 and 0 < y < 1 for x, y in yo + el), (forma, fase, n)
                p = O.plan(mi, mi.estilo_dt)
                assert all(k < 11 for k in OP._ruta(v, mi.alineacion_activa, p)[0])
                C.cuadro(e)
        quedan('robo', contra=1)
        assert len(OP._carreras(v, mi.alineacion_activa, O.plan(mi, mi.estilo_dt))) == 3, forma


def test_menos_movimiento_pasa_a_mano():
    e, _mi = en_direccion()
    pulsa(e, K.K_p)
    antes = M.LECTURA['quieto']
    M.LECTURA['quieto'] = True
    try:
        v = e['team_ordenes']
        _correr(e, 8000)
        assert v['fase'] == 'con', "sin movimiento no cambia sola"
        for toca in ('sin', 'robo', 'con'):
            clic(e, OP.R_OTRA)
            assert v['fase'] == toca
    finally:
        M.LECTURA['quieto'] = antes


def test_seis_ordenes_caben():
    rs = [OP.r_nivel(k, n) for k in O.PALANCAS for n in (-1, 0, 1)]
    assert len(O.PALANCAS) == 6 and all(OP.R_LADO.contains(r) for r in rs)
    assert all(a.collidelist(rs[i + 1:]) == -1 for i, a in enumerate(rs))
    pisos = [OP.R_DICE, OP.R_SIN_BALON, OP.R_CANSA]
    assert max(r.bottom for r in rs) <= pisos[0].y and all(a.bottom <= b.y for a, b in zip(pisos, pisos[1:]))
    M = OP.M
    for k in O.PALANCAS:
        for n in (-1, 0, 1):
            assert len(M.lineas(O.DESC[k][n], OP.R_DICE.width - 28, 14)) <= 2, (k, n)


def test_la_orden_se_queda_al_cambiar_de_estilo():
    e, mi = en_direccion()
    pulsa(e, K.K_p)
    clic(e, OP.r_nivel('linea', -1))
    pulsa(e, K.K_ESCAPE)
    while mi.estilo_dt != 'haramball':
        clic(e, T._rects_cabecera()['tact_next'])
    assert mi.ordenes == {'linea': -1} and 'se quedan' in e['team_flash_msg']
    assert OP.resumen(mi.ordenes, mi.estilo_dt) == [], "igual que el estilo: no es un retoque"
    textos, orig = [], M.texto
    M.texto = lambda s, t, *a, **k: (textos.append(str(t)), orig(s, t, *a, **k))[1]
    try:
        pulsa(e, K.K_p)
        C.cuadro(e)
    finally:
        M.texto = orig
    assert 'orden tuya' in textos and any(t.startswith('Igual que el') for t in textos)


def test_papeles():
    e, mi = en_direccion()
    alin = mi.alineacion_activa
    pulsa(e, K.K_p)
    pulsa(e, K.K_2)
    once, detalle = OP.mi_once(mi, alin), F.puestos_detalle(alin.formacion)
    for k, (j, puesto) in enumerate(zip(once, detalle)):
        e['team_ordenes']['sel'] = k
        C.cuadro(e)
        papeles = O.roles_de(puesto)
        for n, rol in enumerate(papeles):
            clic(e, OP.r_papel(n + 1))
            assert mi.ordenes['roles'][O.llave(j)] == rol
    assert len(mi.ordenes['roles']) == 10
    e['team_ordenes']['sel'] = 1
    C.cuadro(e)
    clic(e, OP.r_papel(0))
    assert O.llave(once[1]) not in mi.ordenes['roles'] and len(mi.ordenes['roles']) == 9
    x, y = F.posiciones(alin.formacion)[4]             # se elige tocándolo en la cancha
    px, py = OP._px(x, y)
    clic(e, K.Rect(int(px) - 5, int(py) - 13, 10, 10))
    assert e['team_ordenes']['sel'] == 4
    clic(e, OP.R_NORMALES)
    assert 'roles' not in mi.ordenes


def test_papel_de_otro_puesto_se_puede_quitar():
    e, mi = en_direccion()
    j = OP.mi_once(mi, mi.alineacion_activa)[2]        # un central con papel de lateral
    O.aplicar(mi, {'roles': {O.llave(j): 'sube'}})
    pulsa(e, K.K_p)
    pulsa(e, K.K_2)
    e['team_ordenes']['sel'] = 2
    C.cuadro(e)
    assert any(b['texto'] == O.ROLES['sube'][0] for b in C.NAV.blancos())
    clic(e, OP.r_papel(0))
    assert 'roles' not in mi.ordenes


def test_marca():
    e, mi = en_direccion()
    pulsa(e, K.K_p)
    pulsa(e, K.K_3)
    C.cuadro(e)
    v = e['team_ordenes']
    p = e['partido_actual']
    assert v['rival'].id == (p.visitante_id if p.local_id == mi.id else p.local_id) and len(v['once_rival']) == 11
    campo = [q[0] for q in v['once_rival'] if q[0].posicion != 'POR']
    crack = O.crack([q[0] for q in v['once_rival']])
    clic(e, OP.r_marca(1 + campo.index(crack)))
    assert mi.ordenes['marca'] == [crack.id, crack.nombre_completo]
    C.cuadro(e)
    clic(e, OP.r_marca(0))
    assert 'marca' not in mi.ordenes
    O.aplicar(mi, {'marca': [1, 'Uno de otro club']})      # la del partido pasado: no revienta ni engaña
    C.cuadro(e)


def test_sin_rival():
    e, mi = en_direccion(con_rival=False)
    e['liga'].calendario = []
    pulsa(e, K.K_p)
    pulsa(e, K.K_3)
    assert e['team_ordenes']['rival'] is None
    assert not any(b['texto'] == 'NADIE' for b in C.NAV.blancos())


def test_balon_parado_y_cobradores():
    e, mi = en_direccion()
    pulsa(e, K.K_p)
    pulsa(e, K.K_4)
    C.cuadro(e)
    for g, (clave, opciones, fabrica) in enumerate((('esquina', O.ESQUINAS, 'segundo'), ('libre', O.LIBRES, 'directo'),
                                                    ('suben', O.SUBEN, 1))):
        for n, valor in reversed(list(enumerate(opciones))):
            clic(e, OP.r_parado(g, n, len(opciones)))
            assert O.plan(mi, mi.estilo_dt)[clave] == valor
            assert (clave in mi.ordenes) == (valor != fabrica)
    clic(e, OP.r_cobra(0, 1))
    assert mi.cobra_libres in {j.id for j in OP.mi_once(mi, mi.alineacion_activa)}
    clic(e, OP.r_cobra(0, -1))
    assert mi.cobra_libres == 0, "una vuelta atrás: automático"


def test_teclado_llega_a_todo():
    e, mi = en_direccion()
    mi.ordenes = {'linea': -1, 'roles': {O.llave(OP.mi_once(mi, mi.alineacion_activa)[1]): 'sube'}}
    pulsa(e, K.K_p)
    for tecla, (clave, _t) in zip((K.K_1, K.K_2, K.K_3, K.K_4, K.K_5), OP.PESTANAS):
        pulsa(e, tecla)
        assert e['team_ordenes']['tab'] == clave
        C.cuadro(e)
        bl = C.NAV.blancos()
        faltan = [b['texto'] for i, b in enumerate(bl) if i not in C.alcanzables(bl)]
        assert not faltan, (clave, faltan)
    pulsa(e, K.K_TAB)
    assert e['team_ordenes']['tab'] == 'plan'
    C.cuadro(e)
    C.ir_a(e, 'ASFIXIAR')
    C.ir_a(e, 'ESPERAR')
    C.enter(e)
    assert mi.ordenes['presion'] == -1


def test_zonas():
    e, mi = en_direccion()
    pulsa(e, K.K_p)
    pulsa(e, K.K_5)
    C.cuadro(e)
    for cual in ('ataque', 'defensa'):
        for c in (-1, 1):
            clic(e, OP.r_lado(cual, c))
            assert mi.ordenes[cual] == c
        clic(e, OP.r_lado(cual, 0))
        assert cual not in mi.ordenes
    for c, h in ((-1, 2), (0, 1), (1, 0), (1, 2)):
        clic(e, OP.r_zona(c, h))
    assert mi.ordenes['zonas'] == [[-1, 2], [0, 1], [1, 0]], "tres como mucho"
    clic(e, OP.r_zona(0, 1))
    assert mi.ordenes['zonas'] == [[-1, 2], [1, 0]]
    clic(e, OP._r_bloque(0, 0))                      # tocando la cancha
    assert [0, 0] in mi.ordenes['zonas']
    clic(e, OP.r_lado('ataque', 1))
    C.cuadro(e)
    assert OP.resumen(mi.ordenes, mi.estilo_dt) == ["ataque por derecha", "3 bloques de presión"]
    clic(e, OP.R_QUITAR)
    assert mi.ordenes == {}


def test_cancelar_deshace():
    e, mi = en_direccion()
    mi.ordenes = {'ritmo': -1}
    e.pop('_original_ordenes', None)
    C.cuadro(e)
    pulsa(e, K.K_p)
    clic(e, OP.r_nivel('ritmo', 0))
    pulsa(e, K.K_ESCAPE)
    assert mi.ordenes == {'ritmo': 0}
    pulsa(e, K.K_ESCAPE)
    assert mi.ordenes == {'ritmo': -1} and '_original_ordenes' not in e


def test_se_guardan_con_la_partida_y_la_tactica():
    e, mi = en_direccion()
    pulsa(e, K.K_p)
    clic(e, OP.r_nivel('ancho', -1))
    pulsa(e, K.K_ESCAPE)
    assert Equipo.from_dict(json.loads(json.dumps(mi.to_dict()))).ordenes == mi.ordenes == {'ancho': -1}
    TG.guardar(e, 0)
    assert V._ordenes(TG.listar(e)[0]) == "Órdenes: ancho por dentro"
    assert 'vieja' in V._ordenes({'once': [[1, 'A']]}) and 'manda el estilo' in V._ordenes({'once': [], 'ordenes': {}})
    pulsa(e, K.K_t)
    C.cuadro(e)


def test_en_vivo():
    e = C.con_partido()
    mi = e['mi_equipo']
    mi.estilo_dt, mi.ordenes = 'kloppismo', {}
    e['current_screen'] = 'match_screen'
    C.NAV.reiniciar()
    for _ in range(3):
        C.cuadro(e)
    pulsa(e, K.K_t)
    assert e.get('sim_tactico_abierto')
    C.cuadro(e)
    pulsa(e, K.K_p)
    C.cuadro(e)
    v = e['team_ordenes']
    assert len(v['once_rival']) == 11 and {id(q[0]) for q in v['once_rival']} <= set(e['sim_ctx'].jugadores)
    assert ayuda.items('match_screen', e)[0][1] == "Pestañas"
    clic(e, OP.r_nivel('linea', -1))
    assert mi.ordenes == {'linea': -1}
    pulsa(e, K.K_ESCAPE)
    assert e.get('sim_tactico_abierto') and e.get('team_ordenes') is None, "Esc vuelve a la táctica en vivo"
    C.cuadro(e)
    clic(e, T._rects_cabecera()['cancel'])
    assert mi.ordenes == {}, "DESHACER también deshace las órdenes"
    pulsa(e, K.K_p)
    clic(e, OP.r_nivel('ritmo', -1))
    clic(e, OP.R_LISTO)
    C.cuadro(e)
    clic(e, T._rects_cabecera()['ok'])
    assert not e.get('sim_tactico_abierto') and '_original_ordenes' not in e
    assert mi.ordenes == {'ritmo': -1}
    MS._restaurar_alineacion(mi, mi.alineacion_activa, e['sim_alin_partido'])
    assert mi.ordenes == {}, "lo del partido se queda en el partido"


def test_ayuda_y_atajos():
    e, _mi = en_direccion()
    assert any(t == "Órdenes" for _r, t, _d in ayuda.items('team_screen', e))
    assert 'P Órdenes' in atajos.texto('team_screen', e)
    pulsa(e, K.K_p)
    for k in (K.K_1, K.K_2, K.K_3, K.K_4, K.K_5):
        pulsa(e, k)
        for r, _t, _d in ayuda.items('team_screen', e):
            assert K.Rect(0, 0, 1280, 696).contains(r)
    assert 'ESC Listo' in atajos.texto('team_screen', e)
    assert 'Auto' not in atajos.texto('team_screen', {**e, 'dispositivo': 'xbox'})


def test_previa_es_la_del_partido_y_no_promete():
    e = C.con_partido()
    mi, liga = e['mi_equipo'], e['liga']
    vistas = set()
    for p in [q for q in liga.calendario if mi.id in (q.local_id, q.visitante_id)][:12]:
        e['partido_actual'] = p
        local, visitante = (next(q for q in liga.equipos if q.id == i) for i in (p.local_id, p.visitante_id))
        lado = 'l' if local is mi else 'v'
        d = P.previa_tactica(e, local, visitante, lado, 'liga')
        assert d == P.previa_tactica(e, local, visitante, lado, 'liga') and d['esperamos']
        amb = A.para_partido(e, local, visitante, 'liga')
        assert not amb.linea_vispera() or amb.linea_vispera() in d['esperamos']
        ctx = P._ctx_con_plan(local, visitante, mi, amb)                    # con el que se simula al instante
        otro = 'v' if lado == 'l' else 'l'
        rival = visitante if lado == 'l' else local
        assert O.lectura(O.plan(rival, rival.estilo_dt, ctx.planes[otro]), rival.estilo_dt, ctx.en_cancha[lado])[:3] \
            == d['esperamos'][:3 if len(d['esperamos']) > 3 else len(d['esperamos']) - bool(amb.linea_vispera())]
        textos, orig = [], M.texto
        M.texto = lambda s, t, *a, **k: (textos.append(str(t)), orig(s, t, *a, **k))[1]
        try:
            P._PREVIA['clave'] = None
            P._dibujar_previa(C.screen, P._datos_previa(e, local, visitante, mi, 'liga'))
        finally:
            M.texto = orig
        todo = ' '.join(textos)
        assert 'Cómo los esperamos' in todo and 'podría' in todo
        assert 'hace daño' not in todo and 'les duele' not in todo
        vistas |= {k for k in ('podria', 'cuidar') if d[k]}
    assert vistas


def test_cambiar_ordenes_refresca_la_previa():
    e = C.con_partido()
    mi, p = e['mi_equipo'], e['partido_actual']
    mi.ordenes = {}
    local, visitante = (next(q for q in e['liga'].equipos if q.id == i) for i in (p.local_id, p.visitante_id))
    a = P._datos_previa(e, local, visitante, mi, 'liga')
    mi.ordenes = {'linea': 1, 'presion': 1}
    assert P._datos_previa(e, local, visitante, mi, 'liga') is not a


def test_va_a_60_cuadros():
    import time
    e, mi = en_direccion()
    mi.ordenes = {}
    pulsa(e, K.K_p)
    for k in (K.K_1, K.K_2, K.K_3, K.K_4, K.K_5):
        pulsa(e, k)
        for _ in range(10):
            C.cuadro(e)
        t = time.perf_counter()
        for _ in range(60):
            C.cuadro(e)
        ms = (time.perf_counter() - t) / 60 * 1000
        print(f"   pestaña {k - K.K_0}: {ms:.1f} ms por cuadro")
        assert ms < 14


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_'):
            f()
            print('ok', n)
