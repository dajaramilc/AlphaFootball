# -*- coding: utf-8 -*-
"""Estatus del jugador: fama, cariño y camisetas de cualquier club; la ventana que los junta y la de reglas de Objetivos."""
import random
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


def test_nombres_de_leyenda():
    assert ES.texto_fama(97, 97) == "Leyenda mundial" and ES.texto_fama(88, 90) == "Leyenda" and ES.texto_fama(88, 40) == "Estrella mundial"
    m = {x['j'].apellido: x for x in ES.del_mundo(T.nueva())}
    assert ES.historia(m["Muerdez"]['j']) == 90 <= m["Muerdez"]['fama']


def test_la_prensa_nombra_a_las_leyendas():
    from alpha_football import entrenadores as EN, negociacion as NG, noticias as N, noticias_gen as G, retiros as R
    assert N.nombrar("X (Club) vuelve", "X", "la leyenda") == "La leyenda X (Club) vuelve"
    assert N.nombrar("Quiere a X. Y a X", "X", "la leyenda") == "Quiere a la leyenda X. Y a X"
    assert N.nombrar("El polémico X habla", "X", "la leyenda") == "El polémico X habla"
    e = T.nueva()
    clubes = [eq for lg, _d in ES._ligas(e) for eq in lg.equipos]
    suarez, su = next((j, eq) for eq in clubes for j in eq.jugadores if j.apellido == "Muerdez")
    comun = next(j for j in su.jugadores if ES.historia(j) < 60)
    e['datos_carrera']['noticias'] = []
    otro = next(eq for eq in clubes if eq not in (su, e['mi_equipo']))
    su.jugadores.remove(suarez); otro.jugadores.append(suarez)
    NG._noticia_fichaje(e, suarez, su.nombre, otro.nombre, 1_000_000, False, False)        # con 78 de media antes ni salía
    n = N.lista(e)[0]
    assert "a leyenda" in n['titular'] and "la leyenda Luis Muerdez" in n['cuerpo'] and "camisetas" in n['cuerpo'], n
    assert n['fama'] == 'leyenda' and n['importancia'] >= 4
    N.publicar(e, 'lesion', f"Lesión grave de {comun.nombre_completo}", f"{comun.nombre_completo} para un mes.", equipos=[su], jugadores=[comun])
    assert 'fama' not in N.lista(e)[0] and N.lista(e)[0]['cuerpo'].startswith(comun.nombre_completo)
    from types import SimpleNamespace as SN
    tocayo = SN(nombre_completo="Juan Valencia", apellido="Valencia")
    assert N._apellido_solo("Valencia Sin Estadio paga por Juan Valencia", tocayo) == ""      # el club no es la leyenda
    # se retira, lo cuentan, se hace técnico y lo siguen llamando leyenda
    class Siempre(random.Random):
        def random(self):
            return 0.0
    for eq in clubes:
        for j in eq.jugadores:
            if j is not suarez:
                j.edad = min(j.edad, 30)
    R.procesar_retiros(e, Siempre(1))
    adios = next(x for x in N.lista(e) if x.get('variante') == 'adios')
    assert "leyenda Luis Muerdez" in adios['titular'] and adios['importancia'] == 5 and N.etiqueta(adios) == "SE RETIRA"
    banco = next(d for d in EN.dts(e)['libres'] if d['nombre'] == "Luis Muerdez") if suarez.overall >= EN.OVR_RETIRADO_DT else \
        {'nombre': "Luis Muerdez", 'ex_jugador': True}
    assert ES.trato(banco) == "la leyenda" and ES.trato({**banco, 'ex_jugador': False}) == ""
    # el que llega a leyenda en tu partida
    joven = max((j for eq in clubes for j in eq.jugadores if ES.historia(j) < ES.GRANDE), key=lambda j: j.overall)
    joven.legado = 80
    ES.premiar(e, {'nombre': joven.nombre_completo})
    assert "ya es leyenda" in N.lista(e)[0]['titular'] and ES.trato(joven) == "la leyenda"
    assert G._cierre_camisetas(e, e['liga'], {}) == 1 and N.etiqueta(N.lista(e)[0]) == "CAMISETAS"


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
