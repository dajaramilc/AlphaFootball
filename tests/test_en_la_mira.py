# -*- coding: utf-8 -*-
"""
En la mira: una negociación a medias se sigue donde quedó, desde cualquier pantalla y también al recargar; y la lista que junta lo
recibido, lo enviado, lo concretado y lo que se cayó deja responder sin salir de ella.
Uso: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tests/test_en_la_mira.py
"""
import json
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import pygame                                                                     # noqa: E402

import test_negociaciones_mundo as T                                              # noqa: E402
from alpha_football import contraofertas as CO, dia_final as DF, negociacion as N, prestamos as PR, tratos as TR    # noqa: E402
from alpha_football.ui import mira_screen as MI, negociacion_screen as NS         # noqa: E402


class Azar:
    """Un dado que siempre saca lo mismo."""
    def __init__(self, x):
        self.x = x

    def random(self):
        return self.x


def _objetivo(e):
    """Uno que quiere venir, cuyo club lo vende y con el que aún no hablas."""
    from alpha_football import voluntad
    mi = e['mi_equipo']
    mi.balance = 2 * 10 ** 9
    for club in [c for c in e['liga'].equipos if c is not mi]:
        for j in sorted(club.jugadores, key=lambda x: x.overall)[:12]:
            minimo = N.minimo_club(j, club)
            if TR.vivo(e, j):
                continue
            if voluntad.opinion(e, j, club)['quiere'] and not N.plantilla_corta(e, club) and minimo > 500_000 and minimo < N._clausula(j) \
                    and N.evaluar_compra(e, j, club, 1)[2] == minimo:
                return j, club, minimo
    raise AssertionError("nadie quiere venir")


def _ofrecer(e, j, club, monto, desde='buscador_screen'):
    T.abrir(e, N.iniciar_negociacion(e, j, club, 'fichaje', desde))
    e['neg']['monto'] = monto
    T.clic(e, NS._rects()['ofertar'].center)
    T.cuadro(e)


def _salir(e):
    return T.tecla(e, pygame.K_ESCAPE)


def _guardar_y_cargar(e):
    e['datos_carrera'] = json.loads(json.dumps(e['datos_carrera']))


def test_lo_que_dejaste_a_medias_sigue_donde_quedo():
    e = T.carrera()
    j, club, minimo = _objetivo(e)
    N.iniciar_negociacion(e, j, club, 'fichaje', 'buscador_screen'); T.abrir(e, 'negociacion_screen')
    assert _salir(e) == 'buscador_screen' and not TR.vivos(e), "mirar sin ofrecer no abre un trato"
    _ofrecer(e, j, club, minimo // 2)
    assert e['neg']['etapa'] == 'club' and e['neg']['contra_club'] == minimo
    dicho = [x for x in e['neg']['charla']]
    _salir(e)
    _guardar_y_cargar(e)
    N.iniciar_negociacion(e, j, club, 'fichaje', 'ojeador_screen')
    n = e['neg']
    assert n['monto'] == minimo // 2 and n['contra_club'] == minimo and n['charla'] == dicho and n['volver'] == 'ojeador_screen'
    T.abrir(e, 'negociacion_screen')
    e['neg']['monto'] = minimo
    T.clic(e, NS._rects()['ofertar'].center); T.cuadro(e)
    assert e['neg']['etapa'] == 'jugador'
    e['neg']['salario'] = 1000
    _salir(e)
    N.iniciar_negociacion(e, j, club, 'fichaje', 'favoritos_screen')
    assert e['neg']['etapa'] == 'jugador' and e['neg']['monto'] == minimo, "lo pactado con el club no se vuelve a negociar"
    T.abrir(e, 'negociacion_screen')
    e['neg'].update(salario=N.salario_pedido(j, 'fichaje', 2.0, estado=e, club=club) * 2, clausula_mult=2.0)
    T.clic(e, NS._rects()['proponer'].center); T.cuadro(e)
    assert e['neg']['etapa'] == 'hecho' and j in e['mi_equipo'].jugadores or e['datos_carrera'].get('traspasos_pendientes'), e['neg']['msg']
    assert not TR.vivos(e) and len(MI._datos(e)['concretadas']) == 1, "firmado una sola vez"


def test_mientras_lo_piensan_y_cuando_responden():
    for dado, etapa in ((0.0, 'jugador'), (0.99, 'club')):
        e = T.carrera()
        j, club, minimo = _objetivo(e)
        _ofrecer(e, j, club, int(minimo * .93))
        assert e['neg']['etapa'] == 'hecho', e['neg']['msg']
        _salir(e)
        t = TR.vivo(e, j, 'fichaje')
        assert t['estado'] == 'espera' and MI._datos(e)['enviadas'][0]['como'] == "Lo están pensando"
        N.iniciar_negociacion(e, j, club, 'fichaje', 'buscador_screen')
        assert e['neg']['etapa'] == 'club' and e['neg']['charla'][-1][0] == 'aviso', "no empieza de cero: dice cuándo responden"
        e.pop('neg')
        DF_v, DF.vencido = DF.vencido, lambda *_a: True
        try:
            CO.resolver_analisis(e, Azar(dado))
        finally:
            DF.vencido = DF_v
        t = TR.vivo(e, j, 'fichaje')
        assert t['estado'] == 'tuyo' and t['nuevo'] and t['etapa'] == etapa and TR.por_ver(e) == 1
        e.update(mira_sec='enviadas', mira_sel=0)
        T.abrir(e, 'mira_screen')
        assert T.tecla(e, pygame.K_RETURN) == 'negociacion_screen'
        assert e['neg']['etapa'] == etapa and e['neg']['monto'] == int(minimo * .93) and TR.por_ver(e) == 0
        assert _salir(e) == 'mira_screen'


def test_mejorar_la_oferta_no_deja_una_respuesta_vieja():
    e = T.carrera()
    j, club, minimo = _objetivo(e)
    _ofrecer(e, j, club, int(minimo * .93)); _salir(e)
    _ofrecer(e, j, club, minimo)
    assert e['neg']['etapa'] == 'jugador' and not e['datos_carrera']['analisis_compras']


def test_se_cae_si_se_va_a_otro_club_y_se_puede_retirar():
    e = T.carrera()
    j, club, minimo = _objetivo(e)
    _ofrecer(e, j, club, minimo // 2); _salir(e)
    j2, club2, m2 = _objetivo(e)
    assert j2 is not j
    _ofrecer(e, j2, club2, int(m2 * .93)); _salir(e)
    club.jugadores.remove(j)
    e.pop('_mira_datos', None)
    v = MI._datos(e)
    assert [x['nombre'] for x in v['caidas']] == [j.nombre_completo] and club.nombre in v['caidas'][0]['nota']
    e.update(mira_sec='enviadas', mira_sel=0); T.abrir(e, 'mira_screen')
    T.tecla(e, pygame.K_r)
    assert not TR.vivos(e) and not e['datos_carrera']['analisis_compras'], "al retirarse ya no llega la respuesta"
    x = next(x for x in MI._datos(e)['caidas'] if x['nombre'] == j2.nombre_completo)
    assert MI.acciones(x)[0][0] == 'seguir'
    assert MI._hacer(e, x, 'seguir') == 'negociacion_screen' and not e['neg'].get('charla'), "volver a intentarlo sí empieza de cero"


def _llenar(e):
    mi = e['mi_equipo']
    otros = [c for c in e['liga'].equipos if c is not mi]
    e['ofertas_recibidas'] = [{'jugador': mi.jugadores[i], 'comprador': otros[i], 'monto': 7_500_000 * (i + 1)} for i in range(3)]
    e['ofertas_recibidas'][1]['prestamo'] = {'meses': 6, 'pct_ellos': 50}
    for parte in (.5, .93, 1):
        j, club, minimo = _objetivo(e)
        _ofrecer(e, j, club, int(minimo * parte)); _salir(e)
    T.abrir(e, N.iniciar_negociacion(e, mi.jugadores[4], None, 'renovar', 'plantilla_screen'))
    e['neg']['salario'] = N.salario_pedido(mi.jugadores[4], 'renovar', 2.0, estado=e) * 2
    T.clic(e, NS._rects()['proponer'].center); T.cuadro(e); _salir(e)


def test_la_lista_junta_todo_y_deja_responder():
    e = T.carrera()
    mi = e['mi_equipo']
    T.abrir(e, 'mira_screen')
    assert e['current_screen'] == 'favoritos_screen', "sin nada en marcha, tus favoritos"
    _llenar(e)
    v = MI._datos(e)
    assert [len(v[k]) for k in ('recibidas', 'enviadas', 'concretadas', 'caidas')] == [3, 3, 1, 0] and len(v['todo']) == 7, {k: len(x) for k, x in v.items()}
    assert [x['toca'] for x in v['todo']] == sorted((x['toca'] for x in v['todo']), reverse=True), "lo que te toca, primero"
    e.update(mira_sec='todo', mira_sel=0)
    T.abrir(e, 'mira_screen')
    for clave, r in MI.rects_secciones().items():
        T.clic(e, r.center)
        assert e['current_screen'] == ('favoritos_screen' if clave == 'favoritos' else 'mira_screen')
        T.limpia(e, clave)
    e.update(mira_sec='recibidas', mira_sel=0); T.abrir(e, 'mira_screen')
    j = MI._datos(e)['recibidas'][0]['j']
    T.tecla(e, pygame.K_r)
    assert len(e['ofertas_recibidas']) == 2 and MI._datos(e)['caidas'][0]['nombre'] == j.nombre_completo and j in mi.jugadores
    x = MI._datos(e)['recibidas'][0]
    assert T.tecla(e, pygame.K_c) == 'ofertas_screen' and e['contra_abierta'] and e['ofertas_recibidas'][e['oferta_sel']] is x['ref']
    e['contra_abierta'] = False
    venta = next(i for i, x in enumerate(MI._datos(e)['recibidas']) if not x['ref'].get('prestamo'))
    j = MI._datos(e)['recibidas'][venta]['j']
    e.update(mira_sel=venta); T.abrir(e, 'mira_screen')
    T.tecla(e, pygame.K_a)
    assert j not in mi.jugadores or e['datos_carrera'].get('traspasos_pendientes')
    assert j.nombre_completo in [x['nombre'] for x in MI._datos(e)['concretadas']]


def test_el_correo_de_una_respuesta_abre_ese_trato():
    from alpha_football import correo as C
    from alpha_football.ui import correo_screen as CS
    e = T.carrera()
    otro, club2, min2 = _objetivo(e)
    _ofrecer(e, otro, club2, int(min2 * .92)); _salir(e)
    j, club, minimo = _objetivo(e)
    _ofrecer(e, j, club, int(minimo * .92)); _salir(e)
    for dado, sello in ((0.0, "acepta tu oferta"), (.99, "rechaza tu oferta")):
        antes = json.loads(json.dumps(e['datos_carrera']['analisis_compras']))
        vencido, DF.vencido = DF.vencido, lambda *_a: True
        try:
            CO._resolver_compras(e, Azar(dado))
        finally:
            DF.vencido = vencido
        msj = next(m for m in C.bandeja(e) if sello in m['asunto'] and j.nombre_completo in m['cuerpo'])
        assert CS._ir(e, msj) == 'mira_screen'
        assert MI._datos(e)[e['mira_sec']][e['mira_sel']]['nombre'] == j.nombre_completo, sello
        e['datos_carrera']['analisis_compras'] = antes


def test_vacias_y_partidas_viejas():
    e = T.carrera()
    for sec in MI.VACIOS:
        e.update(mira_sec=sec); T.abrir(e, 'mira_screen')
        T.limpia(e, sec)
    j, club, minimo = _objetivo(e)
    e['datos_carrera']['analisis_compras'] = [{'jugador_id': j.id, 'club_id': club.id, 'club': club.nombre, 'jugador': j.nombre_completo, 'monto': minimo,
                                               'jornada': 1, 'temporada': int(e.get('temporada', 1) or 1)}]
    e['datos_carrera'].pop('tratos', None); e.pop('_mira_datos', None)
    x = MI._datos(e)['enviadas']
    assert len(x) == 1 and x[0]['cifra'] == MI.MC.M_dinero(minimo), "una partida anterior también trae lo que estaba en análisis"


def test_prestamo_que_piden_mejorar():
    e = T.carrera()
    for club, j in ((c, j) for c in e['liga'].equipos if c is not e['mi_equipo'] for j in sorted(c.jugadores, key=lambda x: x.overall)):
        if PR.evaluar_pedido(e, j, club, 6, 100)[0] == 'acepta':
            break
    minimo = PR.PCT_MIN_TITULAR if PR._titular_en(club, j) else PR.PCT_MIN_SUPLENTE
    T.abrir(e, N.iniciar_negociacion(e, j, club, 'prestamo', 'buscador_screen'))
    e['neg']['pct'] = minimo - PR.MARGEN_ANALISIS_PEDIDO
    T.clic(e, NS._rects()['ofertar'].center); T.cuadro(e); _salir(e)
    t = TR.vivo(e, j, 'prestamo')
    assert t['estado'] == 'espera' and TR.pendiente(e, t)
    for a in e['datos_carrera']['analisis_prestamos']:
        a.update(jornada=-1, fecha_resp='2000-01-01')
    PR.resolver_analisis(e, Azar(0.99))
    assert TR.vivo(e, j, 'prestamo')['nuevo'] and MI._datos(e)['enviadas'][0]['como'] == "Te respondieron"


def _vencer(e, lista):
    for a in e['datos_carrera'][lista]:
        a.update(jornada=-1, fecha_resp='2000-01-01')


def test_varias_respuestas_el_mismo_dia():
    """Resolver el primero no puede dejar a medias a los demás."""
    e = T.carrera()
    mios = e['mi_equipo'].jugadores[:3]
    e['datos_carrera']['analisis_contratos'] = [
        {'jugador_id': j.id, 'jugador': j.nombre_completo, 'club_id': None, 'modo': 'renovar', 'monto': 0, 'salario': 10 ** 7, 'anios': 3,
         'clausula_mult': 2.0, 'jornada': -1, 'temporada': int(e.get('temporada', 1) or 1)} for j in mios]
    _vencer(e, 'analisis_contratos')
    CO._resolver_contratos(e, Azar(0))
    assert e['datos_carrera']['analisis_contratos'] == []
    assert all(j.salario == 10 ** 7 for j in mios)
    hechas = [t for t in e['datos_carrera']['tratos'] if t['modo'] == 'renovar' and t['estado'] == 'cerrado']
    assert len(hechas) == 3 and all(t['memo']['salario'] == 10 ** 7 for t in hechas), "se recuerda el sueldo firmado"


def test_mirar_no_cambia_el_turno_y_el_correo_viejo_no_revive():
    e = T.carrera()
    j, club, minimo = _objetivo(e)
    _ofrecer(e, j, club, int(minimo * .97))
    _salir(e)
    t = TR.vivo(e, j)
    assert t['estado'] == 'espera'
    T.abrir(e, N.iniciar_negociacion(e, j, club, 'fichaje', 'mira_screen')); _salir(e)
    assert TR.vivo(e, j)['estado'] == 'espera', "solo miraste: lo siguen pensando"
    _vencer(e, 'analisis_compras')
    CO._resolver_compras(e, Azar(0))
    compra = {'jugador_id': j.id, 'club_id': club.id, 'monto': int(minimo * .97), 'temporada': int(e.get('temporada', 1) or 1)}
    assert N.reanudar_compra(e, compra) == 'negociacion_screen' and e['neg']['etapa'] == 'jugador'
    TR.retirarse(e, TR.vivo(e, j))
    assert N.reanudar_compra(e, compra) is None and 'cayó' in e['correo_aviso']


def test_se_cierra_la_ventana_mientras_lo_piensan():
    e = T.carrera()
    j, club, minimo = _objetivo(e)
    _ofrecer(e, j, club, int(minimo * .97))
    _salir(e)
    real = TR._abierta
    TR._abierta = lambda _e: False
    try:
        TR.repasar(e); TR.repasar(e)
        assert len([t for t in e['datos_carrera']['tratos'] if t['jugador'] == j.nombre_completo]) == 1
        _vencer(e, 'analisis_compras')
        CO._resolver_compras(e, Azar(0))
        TR.repasar(e)
        assert TR.vivo(e, j) is None and not e['datos_carrera']['analisis_compras']
    finally:
        TR._abierta = real


def test_prestamo_mejorado_y_prestamo_cancelado():
    e = T.carrera()
    for club, j in ((c, j) for c in e['liga'].equipos if c is not e['mi_equipo'] for j in sorted(c.jugadores, key=lambda x: x.overall)):
        if PR.evaluar_pedido(e, j, club, 6, 100)[0] == 'acepta':
            break
    minimo = PR.PCT_MIN_TITULAR if PR._titular_en(club, j) else PR.PCT_MIN_SUPLENTE
    assert PR.evaluar_pedido(e, j, club, 6, minimo - PR.MARGEN_ANALISIS_PEDIDO)[0] == 'analiza'
    e['datos_carrera']['analisis_prestamos'][0].pop('jugador_id')          # así venía en las partidas anteriores
    e['datos_carrera'].pop('tratos', None)
    TR.repasar(e)
    assert TR.vivo(e, j, 'prestamo')['estado'] == 'espera'
    assert PR.evaluar_pedido(e, j, club, 6, 100)[0] == 'acepta'
    assert not e['datos_carrera']['analisis_prestamos'], "el pedido anterior ya no puede concretarse solo"
    TR.anotar(e, j, 'prestamo', club.nombre, 'cerrado', "Llega al abrir el mercado.")
    p = {'tipo': 'inicio', 'jugador': j.nombre_completo, 'dueno': club.nombre, 'club': e['mi_equipo'].nombre}
    PR._pendientes(e).append(p)
    PR.cancelar_pendiente(e, p)
    assert [t['estado'] for t in e['datos_carrera']['tratos'] if t['jugador'] == j.nombre_completo] == ['caido']


if __name__ == '__main__':
    random.seed(7)
    pruebas = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in pruebas:
        f()
        print("OK", n)
    print(f"{len(pruebas)}/{len(pruebas)} tests pasaron")
