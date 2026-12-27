# -*- coding: utf-8 -*-
"""El capitán: liderazgo, quién lleva la cinta, el bono en la cancha, la moral, las salidas, la copa, el brazalete y las pantallas.
Guion suelto: python tests/test_capitan.py"""
import json
import os
import random
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import pygame                                               # noqa: E402

import test_control_pantallas as T                          # noqa: E402
import test_plantilla_pestanas as TP                        # noqa: E402
from test_comparar_salto import clic, cuadro, pulsa         # noqa: E402
from alpha_football import album, capitan as K, correo as C, engine as E, eventos as EV, momentos as MO  # noqa: E402
from alpha_football import noticias as N, partido_ctx as PC, vestuario as V                                # noqa: E402
from alpha_football.models import Equipo                                                                   # noqa: E402
from alpha_football.ui import capitan_ventana as CV, momento_screen as MS, muneco as Y, plantilla_screen as P, team_screen as TS, vinetas  # noqa: E402


K._de_la_tabla = lambda nombre, cara: None               # aquí nadie trae nivel de casa: eso lo prueba test_lideres


def _nueva():
    """Una carrera sin capitán, con un solo líder conocido: jugadores[4]."""
    e = TP.nueva()
    e['datos_carrera'].pop('capitania', None)
    e['datos_carrera'].pop('momentos', None)
    mi = e['mi_equipo']
    mi.capitan = 0
    for j in mi.jugadores:
        j.rasgo, j.personalidad, j.edad, j.moral, j.pide_salir, j.prestamo = None, 'normal', 25, 70, False, None
        j.lesion_dias = 0
    mi.jugadores[4].rasgo = 'lider'
    C.bandeja(e).clear()
    N.lista(e).clear()
    return e, mi


def _correos(e, trozo):
    return [m for m in C.bandeja(e) if trozo in m['asunto']]


def test_guardar_y_partidas_viejas():
    e, mi = _nueva()
    mi.capitan = mi.jugadores[2].id
    d = json.loads(json.dumps(mi.to_dict()))
    assert Equipo.from_dict(d).capitan == mi.capitan
    d.pop('capitan')
    assert Equipo.from_dict(d).capitan == 0


def test_liderazgo():
    e, mi = _nueva()
    j = mi.jugadores[7]
    base = K.liderazgo(j)
    j.personalidad = 'lider'
    lider = K.liderazgo(j)
    assert lider - base == 45 and K.es_lider(j)
    for cambio in (dict(personalidad='polemico'), dict(personalidad='mercenario'), dict(pide_salir=True), dict(prestamo={'dueno': 'X'})):
        j.personalidad, j.pide_salir, j.prestamo = 'normal', False, None
        for k, v in cambio.items():
            setattr(j, k, v)
        assert K.liderazgo(j) < base, cambio
    j.personalidad, j.pide_salir, j.prestamo = 'normal', False, None
    j.edad = 34
    assert base < K.liderazgo(j) < lider                    # la edad ayuda, pero ser líder pesa más
    assert all(0 <= K.liderazgo(x) <= 100 for eq in e['liga'].equipos for x in eq.jugadores)


def test_quien_lleva_la_cinta():
    e, mi = _nueva()
    js = mi.jugadores
    assert K.de(mi) is js[4]
    mi.capitan = js[9].id
    assert K.de(mi) is js[9] and K.de(mi, [js[1], js[4], js[9]]) is js[9]
    assert K.de(mi, [js[1], js[4]]) is js[4]                # no está en la cancha: la toma el que más manda
    mi.capitan = 999_999                                    # ya no está en el club
    assert K.de(mi) is js[4]
    assert K.de(Equipo('Vacío', '', 1, '', 0)) is None
    assert all(K.de(eq) in eq.jugadores for eq in e['liga'].equipos)


def test_bono_solo_con_capitan_lider_en_cancha():
    e, mi = _nueva()
    rival = e['liga'].equipos[1]
    once, otros = E._once_titular(mi), E._once_titular(rival)
    lider, novato = once[3], once[5]
    lider.rasgo = 'lider'
    mi.capitan = lider.id
    da = lambda j: K.BONO[K.rango(j)]
    assert da(lider) > 1
    ctx = PC.nuevo_estado(mi, rival, once, otros)
    assert K.factor(ctx, 'l', novato) == da(lider) and K.factor(ctx, 'l', lider) == 1.0
    vivo = ctx.copia()
    assert K.factor(vivo, 'l', novato) == da(lider)
    PC.aplicar_evento(vivo, {'tipo': 'roja', 'minuto': 30, 'jugador': lider, 'lado': 'l'})
    assert K.factor(vivo, 'l', novato) == 1.0 and K.factor(ctx, 'l', novato) == da(lider)
    lesion = ctx.copia()
    PC.aplicar_evento(lesion, {'tipo': 'lesion', 'minuto': 30, 'jugador': lider, 'lado': 'l'})
    assert K.factor(lesion, 'l', novato) == 1.0
    cambio, entra = ctx.copia(), next(j for j in mi.jugadores if not any(j is x for x in once))
    assert K.factor(cambio, 'l', novato) == da(lider)
    PC.aplicar_evento(cambio, {'tipo': 'cambio', 'minuto': 60, 'sale': lider, 'entra': entra, 'jugador': entra, 'lado': 'l'})
    assert K.factor(cambio, 'l', novato) == 1.0
    mi.capitan = novato.id                                  # sin liderazgo: ni bono ni castigo
    ctx = PC.nuevo_estado(mi, rival, once, otros)
    assert K.factor(ctx, 'l', lider) == 1.0
    mi.capitan = entra.id                                   # el elegido, en el banco: el bono llega cuando entra
    entra.rasgo = 'lider'
    ctx = PC.nuevo_estado(mi, rival, once, otros)
    assert K.factor(ctx, 'l', novato) == 1.0
    PC.aplicar_evento(ctx, {'tipo': 'cambio', 'minuto': 60, 'sale': lider, 'entra': entra, 'jugador': entra, 'lado': 'l'})
    assert K.factor(ctx, 'l', novato) == da(entra)


def test_el_equilibrio_no_cambia():
    """Los mismos partidos con bono y sin él: los goles se mueven menos de un 6 % y nadie saca ventaja."""
    e, _mi = _nueva()
    eqs, medidas = e['liga'].equipos, []
    for bono in (dict.fromkeys(K.BONO, 1.0), dict(K.BONO)):
        antes, K.BONO = K.BONO, bono
        goles = gana_l = 0
        try:
            for k in range(2000):
                a = eqs[k % len(eqs)]
                b = eqs[(k + 1 + k // len(eqs) % (len(eqs) - 1)) % len(eqs)]
                for j in a.jugadores + b.jugadores:
                    j.energia, j.lesion_dias, j.partidos_sancion = 100.0, 0, 0
                random.seed(k)
                r = E.simular_partido(a, b, aplicar_fisico=False)
                goles += r.goles_local + r.goles_visitante
                gana_l += r.goles_local > r.goles_visitante
        finally:
            K.BONO = antes
        medidas.append((goles / 2000, gana_l / 2000))
    (g0, l0), (g1, l1) = medidas
    print('   goles y victorias locales, sin bono y con bono:', medidas)
    assert abs(g1 / g0 - 1) < .06 and abs(l1 - l0) < .04


def test_moral_tras_el_partido():
    def mueve(cinta, gf, gc, clasico=False):
        e, mi = _nueva()
        mi.jugadores[4].personalidad = 'lider'
        mi.capitan = mi.jugadores[4 if cinta else 5].id
        for j in mi.jugadores:
            j.salario = 10 ** 9
        V.actualizar_moral(mi, [], gf, gc, clasico, {j.id for j in mi.jugadores}, rng=random.Random(1))
        return mi.jugadores[8].moral - 70
    e, mi = _nueva()
    mi.jugadores[4].personalidad = 'lider'
    assert mueve(True, 2, 0) == mueve(False, 2, 0) + K.GANAR[K.rango(mi.jugadores[4])] > mueve(False, 2, 0)
    assert mueve(False, 0, 1, True) < mueve(True, 0, 1, True) <= 0


def _lider(j, rango):
    """Deja a `j` justo en ese rango."""
    j.rasgo, j.personalidad, j.cinta = 'lider', 'normal', 0
    j.edad, j.mental = {1: (18, 45), 2: (26, 60), 3: (31, 75), 4: (34, 90), 5: (34, 90)}[rango]
    j.cinta = K.ALPHA_CINTA if rango == 5 else 0
    if rango == 4:
        j.ataque = j.defensa = j.fisico = j.tecnica = 60
    assert K.rango(j) == rango, (K.rango(j), K.liderazgo(j), j.overall)


def test_rangos():
    e, mi = _nueva()
    j = mi.jugadores[6]
    assert K.rango(j) == 0 and K.nombre_rango(j) == "Callado"
    da = []
    for r in range(1, 6):
        _lider(j, r)
        da.append((K.BONO[r], K.GANAR[r], -K.PERDER[r]))
    assert da == sorted(da) and K.nombre_rango(j) == "Líder ALPHA"
    _lider(j, 4)
    mi.capitan = j.id
    K.revisar(e)
    K.nombrar(e, j)
    C.bandeja(e).clear()
    for _ in range(K.ALPHA_CINTA):
        K._suma_cinta(e, j, 1)
    assert K.rango(j) == K.ALPHA and any('ALPHA' in m['asunto'] for m in C.bandeja(e)) and 'ALPHA' in N.lista(e)[0]['titular']
    from alpha_football.models import Jugador
    assert Jugador.from_dict(json.loads(json.dumps(j.to_dict()))).cinta == j.cinta


def test_la_cinta_le_queda_grande():
    from alpha_football import crecimiento as CR, directiva as D
    e, mi = _nueva()                                        # un gigante: espera un Mariscal
    assert K.pedido(e) == 4 and CR.escalon(mi) == 5
    cap, bueno, otro = mi.jugadores[6], mi.jugadores[4], mi.jugadores[8]
    _lider(bueno, 5)
    K.revisar(e)
    K.nombrar(e, cap)
    for j in mi.jugadores:
        j.moral = 90
    C.bandeja(e).clear()
    N.lista(e).clear()
    conf = D.confianza(e)
    jugaron = {j.id for j in mi.jugadores[:11]}
    for n in range(1, 7):
        K.partido(e, mi, [], jugaron)
        if n == 1:
            assert otro.moral == 90 - K.QUEDA_CORTO[4][0] and cap.moral == 90
    asuntos = [(m['remitente'], m['asunto']) for m in C.bandeja(e)]
    assert ('jugador', "La cinta le queda grande") in asuntos and ('presidente', "Tenemos que hablar de la cinta") in asuntos, asuntos
    assert D.confianza(e) == conf + K.CONFIANZA_CORTO and any(n['tipo'] == 'crisis' for n in N.lista(e))
    for _ in range(40):
        K.partido(e, mi, [], jugaron)
    assert otro.moral == K.QUEDA_CORTO[4][1]                # se desaniman, pero hasta un punto
    r = K.previsto(e, bueno)
    assert r['plantel'] >= K.MORAL_ARREGLO or r['pronto']
    K.capitania(e).pop('cambio', None)
    antes = otro.moral
    K.nombrar(e, bueno)
    assert otro.moral > antes and K.falta(e) == 0
    antes = otro.moral
    K.partido(e, mi, [], jugaron)
    assert otro.moral == antes and K.capitania(e)['corto'] == 0
    # sin nadie mejor en el plantel, el golpe es la mitad
    bueno.rasgo = None
    _lider(cap, 1)
    K.nombrar(e, cap)
    for j in mi.jugadores:
        j.moral = 90
    assert K.hay_mejor(e, cap) is None
    K.partido(e, mi, [], jugaron); K.partido(e, mi, [], jugaron)
    assert 90 > otro.moral > 90 - 2 * K.QUEDA_CORTO[3][0]
    CR._poner(mi, 10)                                       # en un club de barrio nadie se queja
    antes = otro.moral
    K.partido(e, mi, [], jugaron)
    assert otro.moral == antes


def test_nombrar_y_que_cueste():
    from alpha_football import crecimiento
    e, mi = _nueva()
    crecimiento._poner(mi, 10)                              # club de barrio: cualquiera da la talla
    js = mi.jugadores
    K.revisar(e)
    assert mi.capitan == js[4].id and K.capitania(e)['interino']
    K.nombrar(e, js[6])                                     # la primera vez es gratis para el que la tenía prestada
    assert js[4].moral == 70 and js[6].moral == 74 and len(N.lista(e)) == 1
    K.capitania(e).pop('cambio', None)
    js[6].edad = 33
    r = K.nombrar(e, js[4])                                 # vuelve un líder: el veterano la suelta de mala gana
    assert js[6].moral == 74 + K.MORAL_PIERDE_PESADO and js[4].moral == 74 and r['plantel'] == K.MORAL_PLANTEL
    total = sum(j.moral for j in js)
    r = K.nombrar(e, js[6])                                 # otra vez, seguido: nadie gana y todos se molestan
    assert r['pronto'] and r['nuevo'] == 0 and sum(j.moral for j in js) < total - 3 * (len(js) - 2)
    total = sum(j.moral for j in js)
    assert 'Confirmado' in K.nombrar(e, js[6])['texto'] and sum(j.moral for j in js) == total
    assert K.nombrar(e, e['liga'].equipos[1].jugadores[0]) == {}


def test_se_hace_lider_con_la_cinta():
    for rasgo, personalidad, sale in ((None, 'normal', ('lider', 'normal')), ('regateador', 'normal', ('regateador', 'lider')),
                                      ('regateador', 'polemico', ('regateador', 'polemico'))):
        e, mi = _nueva()
        j = mi.jugadores[6]
        j.rasgo, j.personalidad = rasgo, personalidad
        K.revisar(e)
        K.nombrar(e, j)
        for n in range(15):
            assert K.es_lider(j) is False
            K.partido(e, mi, [{'id': j.id, 'nota': 6.6}], {x.id for x in mi.jugadores[:11]})
        c = K.capitania(e)
        assert (j.rasgo, j.personalidad) == sale and c['partidos'] == {str(j.id): 15}
        assert c['formados'] == len(_correos(e, 'ya es un líder')) == (0 if personalidad == 'polemico' else 1)
    e, mi = _nueva()
    K.nombrar(e, mi.jugadores[6])
    for n in range(20):
        K.partido(e, mi, [{'id': mi.jugadores[6].id, 'nota': 6.0}], {mi.jugadores[6].id})
    assert not K.es_lider(mi.jugadores[6])                  # con mala nota no


def test_el_partido_oficial_cuenta():
    e, mi = _nueva()
    K.revisar(e)
    j = mi.jugadores[4]
    V.post_partido_user(e, mi, e['liga'].equipos[1], 1, 0, [{'id': j.id, 'nota': 7}], {x.id: 90 for x in mi.jugadores[:11]}, rng=random.Random(1),
                        incidencias=[], incidencias_rival=[])
    assert K.capitania(e)['partidos'] == {str(j.id): 1}
    json.dumps(e['datos_carrera']['capitania'])


def test_se_va_el_capitan():
    from alpha_football import contraofertas, prestamos
    from alpha_football.negociacion import registrar_pase
    casos = {}
    for motivo in ('venta', 'cesion', 'libre', 'retiro'):
        e, mi = _nueva()
        K.revisar(e)
        K.nombrar(e, mi.jugadores[4])
        e.setdefault('jornada_actual', 1)
        C.bandeja(e).clear()
        j, otro = mi.jugadores[4], e['liga'].equipos[1]
        if motivo == 'venta':
            e['liga'].jornada_actual = 1
            assert contraofertas.vender(e, {'jugador': j, 'comprador': otro, 'monto': 10_000_000})
            if any(x is j for x in mi.jugadores):           # mercado cerrado: se va cuando abra
                mi.jugadores.remove(j)
                registrar_pase(e, j, mi.nombre, otro.nombre, 1, True)
        elif motivo == 'cesion':
            mi.jugadores.remove(j)
            otro.jugadores.append(j)
            j.prestamo = {'dueno': mi.nombre, 'club': otro.nombre, 'vuelve': [2, 1]}
            prestamos._invalidar()
        elif motivo == 'libre':
            mi.jugadores.remove(j)
            registrar_pase(e, j, mi.nombre, 'Libre (fin de contrato)', 0, True)
        else:
            mi.jugadores.remove(j)
            e['retiros_ultimos'] = [{'nombre': j.nombre_completo}]
        C.bandeja(e).clear()
        moral = [x.moral for x in mi.jugadores]
        K.revisar(e)
        K.revisar(e)                                        # una sola vez
        casos[motivo] = mi.jugadores[8].moral - moral[8]
        ms = [m for m in C.bandeja(e) if (m.get('accion') or {}).get('ventana') == 'capitan']
        assert len(ms) == 1 and ms[0]['accion']['pantalla'] == 'team_screen' and j.apellido in ms[0]['asunto'], motivo
        assert K.elegido(mi) is not None and K.elegido(mi) is not j and K.capitania(e)['interino']
    assert casos == {'venta': K.MORAL_SE_VA, 'cesion': K.MORAL_SE_VA, 'libre': 0, 'retiro': 0}, casos


def test_disputa_con_el_capitan_de_verdad():
    e, mi = _nueva()
    K.revisar(e)
    K.nombrar(e, mi.jugadores[7])
    ev = EV.POR_ID['capitania_disputa']
    for n in range(20):
        j, j2 = ev['elige'](e, random.Random(n))
        assert j is mi.jugadores[7] and j2 is not j
    cambia = next(o for o in ev['opciones'] if o['texto'].startswith("CAMBIAR"))
    lineas = EV.aplicar(e, cambia['efectos'], [j, j2])
    assert K.elegido(mi) is j2 and j.moral < 74 and len(lineas) >= 3
    sigue = next(o for o in ev['opciones'] if o['texto'].startswith("MANTENER"))
    EV.aplicar(e, sigue['efectos'], [j2, j])
    assert K.elegido(mi) is j2


def test_la_copa_es_del_capitan():
    e, mi = _nueva()
    album.vincular(e)
    peor = min((j for j in mi.jugadores if j.posicion != 'POR'), key=lambda j: j.overall)
    K.nombrar(e, peor)
    assert MO.titulo(e, 'liga') and not MO.titulo(e, 'liga') and MO.titulo(e, 'copa_nacional') and MO.titulo(e, 'ascenso')
    m = next(x for x in MO.lista(e) if x['tipo'] == 'titulo')
    assert m['jugador']['id'] == peor.id and K.capitania(e)['trofeos'] == {str(peor.id): 2}
    assert peor.nombre_completo in K.frase_copa(e, mi.nombre) and K.frase_copa(e, 'Otro') == ''
    for quien in (peor, next(j for j in mi.jugadores if j.posicion == 'POR')):
        mi.capitan = quien.id
        esc = MS.Escena(e, dict(m, jugador=MO._ficha(quien)))
        assert esc.p.ropa.get('brazalete')
        for q in esc.otros + [esc.arquero, esc.p_viejo, esc.p_joven]:
            assert q.clave != esc.p.clave and not q.ropa.get('brazalete')       # él sale una vez y la cinta es una sola
    n = N.publicar(e, 'campeon', f"{mi.nombre} es campeón", "Y ya.", equipos=[mi])
    assert n['lamina_datos']['jugadores'][0]['id'] == mi.capitan and n['lamina_datos']['jugadores'][0]['capitan']


def test_el_relevo_y_la_foto():
    """La levanta primero él, y en la foto sale con la copa."""
    from alpha_football.ui import momentos_campeon as MC
    e, mi = _nueva()
    mi.capitan = mi.jugadores[4].id
    MO.titulo(e, 'liga')
    esc = MS.Escena(e, next(x for x in MO.lista(e) if x['tipo'] == 'titulo'))
    alzan, original = [], MC._alza
    MC._alza = lambda c, e_, p, *a, **k: (alzan.append(p), original(c, e_, p, *a, **k))[1]
    try:
        for n in ('relevo', 'foto'):
            ms, f = MS.ESCENAS[n][1], MS.ESCENAS[n][0]
            esc.escenas, esc.actos, esc.va = [n], ((ms, f, n),), 0
            for t in range(100, ms, 700):
                MS.pintar(T.screen, esc, 0, t)
    finally:
        MC._alza = original
    assert alzan[0] is esc.p and any(p is not esc.p for p in alzan)


def test_brazalete():
    e, mi = _nueva()
    mi.capitan = mi.jugadores[4].id
    r = vinetas.Reparto(mi, e['liga'].equipos[1], e)
    con = [j for j in mi.jugadores if r.de(j, 'l').ropa.get('brazalete')]
    assert len(con) == 1
    r.capitanes['l'] = mi.jugadores[6]
    assert r.de(mi.jugadores[6], 'l').ropa.get('brazalete') and not r.de(mi.jugadores[4], 'l').ropa.get('brazalete')
    from alpha_football import identidad
    for uno in ((255, 214, 10), (255, 255, 255), (200, 16, 46), (20, 20, 20), (120, 190, 240), (0, 120, 60)):
        ropa = Y.con_brazalete({'uno': uno, 'dos': uno, 'diseno': 'liso'})
        assert identidad.distancia(ropa['brazalete'], uno) > 200, uno


def test_ventana_en_direccion_con_teclado():
    e, mi = _nueva()
    K.revisar(e)
    T.abrir('team_screen', e)
    e['team_contexto'] = 'carrera'
    cuadro(e)
    pulsa(e, pygame.K_c)
    cuadro(e)
    js = CV.lista(e)
    assert len(js) == 5 and js[0] is mi.jugadores[4]
    ls = [K.liderazgo(j) for j in js]
    assert ls == sorted(ls, reverse=True)
    pulsa(e, pygame.K_2)
    cuadro(e)
    pulsa(e, pygame.K_RETURN)
    cuadro(e)
    assert K.elegido(mi) is js[1] and e.get('capitan_ventana') is None
    pulsa(e, pygame.K_c)
    cuadro(e)
    pulsa(e, pygame.K_ESCAPE)
    assert e.get('capitan_ventana') is None and e['current_screen'] == 'team_screen' and K.elegido(mi) is js[1]
    clic(e, TS.R_CAPITAN.center)
    cuadro(e)
    clic(e, CV.rect_carta(0).center)
    cuadro(e)
    assert T.NAV.enfocado()['rect'] == CV.R_CONFIRMAR
    clic(e, CV.R_CONFIRMAR.center)
    assert K.elegido(mi) is js[0]


def test_ventana_desde_la_ficha():
    e, mi = _nueva()
    K.revisar(e)
    T.abrir('plantilla_screen', e)
    peor = min(range(len(mi.jugadores)), key=lambda i: K.liderazgo(mi.jugadores[i]))
    e['plantilla_sel'], e['plantilla_centrar'], e['plantilla_ficha'] = peor, True, True
    cuadro(e)
    acciones = [c for c, _t, _k in P.acciones_ficha(e, mi.jugadores[peor])]
    clic(e, P.FJ.rects_acciones(len(acciones))[acciones.index('capitan')].center)
    cuadro(e)
    assert any(x is mi.jugadores[peor] for x in CV.lista(e)) and len(CV.lista(e)) == 6
    clic(e, CV.R_CONFIRMAR.center)
    assert K.elegido(mi) is mi.jugadores[peor]


def test_ventana_textos_y_ayuda():
    from alpha_football.ui import ayuda, explicaciones as EXP
    e, mi = _nueva()
    assert 'capitan' in EXP.TEXTOS
    K.revisar(e)
    K.nombrar(e, mi.jugadores[6])
    CV.abrir(e, mi.jugadores[6])
    K.partido(e, mi, [{'id': mi.jugadores[6].id, 'nota': 6.7}], {mi.jugadores[6].id})
    assert "Lleva 1, con 6,7." in CV.aporta(e, mi.jugadores[6]) and "Le queda grande" in CV.pierde(e, mi.jugadores[6])
    assert str(K.MORAL_PIERDE) in CV.pierde(e, mi.jugadores[4])
    for pantalla in ('team_screen', 'plantilla_screen'):
        assert "Darle la cinta" in [i[1] for i in ayuda.AYUDA[pantalla](e)]


def test_partida_empezada():
    """Sin capitán: el hub pone al de más liderazgo y avisa una vez; el botón del correo abre la ventana."""
    e, mi = _nueva()
    T.abrir('league_screen', e)
    for _ in range(3):
        T.cuadro(e)
    ms = _correos(e, 'Falta capitán')
    assert len(ms) == 1 and K.elegido(mi) is mi.jugadores[4]
    from alpha_football.ui import correo_screen
    assert correo_screen._ir(e, ms[0]) == 'team_screen' and e['capitan_ventana']['sel'] == mi.capitan
    e['mi_equipo'] = otro = e['liga'].equipos[3]            # cambias de club: allí también hay que elegir
    K.revisar(e)
    assert K.elegido(otro) is not None and len(_correos(e, 'Falta capitán')) == 2


def test_volver_al_club_y_vender_antes_de_nombrar():
    e, mi = _nueva()
    K.revisar(e)
    j = mi.jugadores[5]
    K.nombrar(e, j)
    otro = next(x for x in e['liga'].equipos if x is not mi)
    e['mi_equipo'] = otro
    K.revisar(e)
    e['mi_equipo'] = mi
    K.revisar(e)
    assert K.elegido(mi) is j and not K.capitania(e)['interino']
    mi.jugadores.remove(j)                                               # vendido, y se nombra a otro sin pasar por el menú
    e['datos_carrera'].setdefault('historial_pases', []).append({'temporada': e.get('temporada', 1), 'jugador': K._nombre(j), 'de': mi.nombre, 'a': 'Otro'})
    x, nuevo = mi.jugadores[0], mi.jugadores[1]
    x.moral = 70
    K.nombrar(e, nuevo)
    assert x.moral <= 70 + K.MORAL_SE_VA + 1 and K.elegido(mi) is nuevo


if __name__ == '__main__':
    for n, f in sorted(globals().items()):
        if n.startswith('test_') and callable(f):
            f()
            print('ok', n)
