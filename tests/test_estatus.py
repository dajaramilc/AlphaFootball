# -*- coding: utf-8 -*-
"""Estatus del jugador: fama, cariño y camisetas de cualquier club; la ventana que los junta y la de reglas de Objetivos."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_comparar_salto as T
import pygame as K

from alpha_football import crecimiento as CR, estatus as ES, finanzas as F, market
from alpha_football.ui import estatus_ventana as EV, ficha_jugador as FJ, objetivos_screen as OB


def test_todos_los_clubes_tienen_los_suyos():
    e = T.nueva()
    m = ES.del_mundo(e)
    clubes = {id(x['club']) for x in m}
    assert len(clubes) > 30 and len({id(x['j']) for x in m}) == len(m)
    assert all(0 <= x['fama'] <= 100 and 0 <= x['carino'] <= 100 and x['camisetas'] >= 0 for x in m)
    famosos = sorted(m, key=lambda x: -x['fama'])
    leyendas = {x['j'].apellido for x in m if x['fama'] >= ES.LEYENDA}
    assert leyendas == {"Pecsi", "Siuuunaldo", "Duro-en-fiesta"}, leyendas
    assert ES.texto_fama(famosos[3]['fama']) == "Estrella mundial"
    ney = next(x for x in m if x['j'].apellido == "Duro-en-fiesta")
    suyos = ES.del_club(e, ney['club'])
    assert suyos[0]['j'] is ney['j'] and suyos[0]['camisetas'] > 5 * suyos[1]['camisetas'], "vende con mucha diferencia"


def test_lo_tuyo_cuadra_con_finanzas():
    e = T.nueva()
    total = sum(x['camisetas'] for x in ES.del_club(e, e['mi_equipo'])) * ES.PRECIO
    assert 0 <= F.ingreso_anual_camisetas(e) - total < ES.PRECIO * (len(e['mi_equipo'].jugadores) + 1)


def test_el_carino_se_gana_y_se_pierde():
    e = T.nueva(); mi = e['mi_equipo']; j = mi.jugadores[5]
    j.pide_salir, j.canterano, j.partidos_jugados = False, '', 0
    base = ES.carino(j, mi, e)
    j.canterano = mi.nombre
    casa = ES.carino(j, mi, e)
    j.partidos_jugados, j.promedio_nota, j.goles = 20, 7.6, 15
    figura = ES.carino(j, mi, e)
    j.pide_salir = True
    assert base < casa < figura and ES.carino(j, mi, e) == figura - 25



def test_los_consejos_son_verdad():
    e = T.nueva(); mi = e['mi_equipo']; ap = ES._apuntes(e)
    from alpha_football import capitan
    j = next(x for x in mi.jugadores if x.posicion == 'DEL' and x is not capitan.de(mi))
    j.goles = j.asistencias = j.partidos_jugados = 0; j.pide_salir = True
    c = ES.consejos(j, mi, e)
    assert c['carino'][0] == ("dejar de pedir la salida", 25) and ("ser el capitán", 8) in c['carino'] and c['fama']
    antes = ES.carino(j, mi, e, 50)
    mi.capitan = j.id
    assert ES.carino(j, mi, e, 50) == antes + 8 and "ser el capitán" not in dict(ES.consejos(j, mi, e)['carino'])
    f = ES.fama(j, mi, e); j.goles = 40
    assert abs(ES.fama(j, mi, e) - f - 8) <= 1 and "goles y asistencias" not in dict(ES.consejos(j, mi, e)['fama'])
    assert ES.consejos(j, None, e)['carino'] == []


def test_cualquiera_puede_llegar_a_leyenda_pero_cuesta():
    e = T.nueva(); lg = e['liga']; mi = e['mi_equipo']; j = mi.jugadores[0]
    for k in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
        setattr(j, k, 92)
    j.edad, j.legado, n = 24, 0, 0
    while ES.historia(j) < ES.LEYENDA:
        j.goles, n = 30, n + 1
        ES.cerrar_temporada(e, [lg], [mi.nombre])
        assert n < 30
    assert 5 <= n <= 14, n
    assert ES.fama(j, mi, e) >= ES.LEYENDA
    for k in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
        setattr(j, k, 70)
    assert ES.fama(j, mi, e) >= ES.LEYENDA, "la historia no se borra"
    from alpha_football.models import Jugador
    from dataclasses import asdict
    assert Jugador.from_dict(asdict(j)).legado == j.legado
    antes = ES.historia(mi.jugadores[1]); ES.premiar(e, {'nombre': mi.jugadores[1].nombre_completo})
    assert ES.historia(mi.jugadores[1]) == round(antes + ES.ORO_HISTORIA, 1)


def test_llega_una_estrella():
    from alpha_football import correo
    e = T.nueva(); mi = e['mi_equipo']; CR.asegurar(e)
    ney = next(x['j'] for x in ES.del_mundo(e) if x['j'].apellido == "Duro-en-fiesta")
    antes = F.ingreso_anual_camisetas(e)
    CR.asegurar(e)['pilares']['hinchada'] = 50.0
    mi.jugadores.append(ney); ney.llegada = 1
    CR.por_pase(e, ney, "Otro", mi.nombre)
    assert F.ingreso_anual_camisetas(e) > antes * 1.3
    assert CR.asegurar(e)['movs']['hinchada']["Llegó una leyenda"] > 4
    assert correo.bandeja(e)[0]['asunto'].startswith("Locura por Neymar")


def test_las_leyendas_se_retiran_tarde_y_vuelven_una_vez():
    from alpha_football import leyendas as L
    from alpha_football.ui.menu import load_league_teams
    e = T.nueva()
    e['datos_carrera'].pop(L.MARCA, None)
    clubes = [eq for lg, _d in ES._ligas(e) for eq in lg.equipos]
    messi = next(j for eq in clubes for j in eq.jugadores if j.apellido == "Pecsi")
    normal = next(j for eq in clubes for j in eq.jugadores if ES.historia(j) < 50 and j.edad > 33)
    assert ES.aguante(messi) < .5 and ES.aguante(normal) == 1
    for eq in clubes:
        eq.jugadores = [j for j in eq.jugadores if j.apellido != "Pecsi"]
    e['temporada'] = 2
    hubo = {j.apellido for j, _c in L.volver(e, load_league_teams)}
    assert "Pecsi" in hubo and "Siuuunaldo" not in hubo, hubo               # el que sigue jugando no se duplica
    vuelto = [j for eq in clubes for j in eq.jugadores if j.apellido == "Pecsi"]
    assert len(vuelto) == 1 and vuelto[0].edad == 40 and vuelto[0].overall < 89
    ids = [j.id for eq in clubes for j in eq.jugadores]
    assert ids.count(vuelto[0].id) == 1
    assert L.volver(e, load_league_teams) == []
    assert ES.texto_fama(ES.fama(messi, clubes[0], e), ES.historia(messi)) == "Leyenda mundial" and ES.texto_fama(88, 90) == "Leyenda"


def test_los_pases_mueven_la_tienda():
    e = T.nueva(); mi = e['mi_equipo']; CR.asegurar(e)
    j = max(mi.jugadores, key=lambda x: x.overall)
    for k in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
        setattr(j, k, 92)
    antes = F.popularidad(e)
    CR.por_pase(e, j, "Otro", mi.nombre)
    con = F.popularidad(e)
    assert con > antes
    j.goles, j.partidos_jugados, j.promedio_nota, j.canterano, j.pide_salir = 25, 25, 8.0, mi.nombre, False
    assert ES.carino(j, mi, e) >= ES.IDOLO
    CR.por_pase(e, j, mi.nombre, "Otro")
    assert F.popularidad(e) < con and CR.asegurar(e)['movs']['hinchada']["Adiós a un ídolo"] == ES.HINCHADA_IDOLO
    flojo = min(mi.jugadores, key=lambda x: x.overall); v = F.popularidad(e)
    CR.por_pase(e, flojo, mi.nombre, "Otro")
    assert F.popularidad(e) == v


def test_la_ventana_desde_la_ficha():
    e = T.nueva()
    T.pulsa(e, K.K_v); T.cuadro(e)
    assert e.get('plantilla_ficha')
    T.pulsa(e, K.K_z); T.cuadro(e)
    v = e['estatus']
    assert v['club'] is e['mi_equipo'] and v['jugador'] is not None
    T.pulsa(e, K.K_PAGEDOWN)
    assert v['club'] is not e['mi_equipo'] and v['club'] in e['liga'].equipos
    T.pulsa(e, K.K_PAGEUP); T.pulsa(e, K.K_TAB); T.cuadro(e)
    assert v['club'] is e['mi_equipo'] and v['de'] == 'mundo' and 'mundo' in v['datos']
    T.pulsa(e, K.K_ESCAPE)
    assert e.get('estatus') is None and e.get('plantilla_ficha'), 'Esc cierra solo la ventana de arriba'
    T.clic(e, FJ.R_HINCHADA.center)
    assert e.get('estatus')
    T.clic(e, EV.R_CERRAR.center)
    assert e.get('estatus') is None


def test_desde_finanzas_y_sin_club():
    from alpha_football.ui import finanzas_screen as FS
    e = T.nueva('finanzas_screen')
    T.clic(e, FS.rect_ver_camisetas().center); T.cuadro(e)
    assert e['estatus']['club'] is e['mi_equipo']
    EV.abrir(e, None); T.cuadro(e)
    assert e['estatus']['de'] == 'mundo'
    libre = market.generar_agentes_libres(1)[0] if hasattr(market, 'generar_agentes_libres') else e['mi_equipo'].jugadores[0]
    assert 'carino' not in FJ._estatus(libre, None)


def test_reglas_de_objetivos():
    from alpha_football import directiva as D
    from alpha_football.ui import finanzas_comun as FC
    e = T.nueva('objetivos_screen'); D.definir_objetivo(e)
    c = FC.cuentas(e)
    t = OB.textos_reglas(e, e['liga'], c)
    assert t['finales'][-1][0] == "Fallas" and t['finales'][-1][3] == "Recibes un aviso" and "dos temporadas" in t['echan'][0]
    e['datos_carrera']['advertencia_dt'] = True
    t = OB.textos_reglas(e, e['liga'], c)
    assert t['finales'][-1][3] == "Te despiden" and "ya tienes un aviso" in t['echan'][0]
    for meta in (1, 2, len(e['liga'].equipos) - 2):
        OB.textos_reglas(e, e['liga'], {**c, 'meta': meta})


if __name__ == '__main__':
    for n, f in list(globals().items()):
        if n.startswith('test_') and callable(f):
            f(); print("ok", n)
