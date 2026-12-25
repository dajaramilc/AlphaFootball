# -*- coding: utf-8 -*-
"""El cambio de dorsal en Plantilla y las noticias que cuentan la temporada (rachas, líderes, sanciones...)."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_plantilla_pestanas as TP
from test_plantilla_pestanas import K, clic, nueva, pulsa, textos
from alpha_football import noticias as N, noticias_gen as G, noticias_temporada as NT
from alpha_football.identidad import dorsales, poner_dorsal
from alpha_football.ui import plantilla_screen as P


def test_dorsal_libre_y_ocupado():
    e = nueva(); eq = e['mi_equipo']; dorsales(eq)
    a, b = eq.jugadores[0], eq.jugadores[1]
    da, db = a.dorsal, b.dorsal
    assert poner_dorsal(eq, a, db) is b and (a.dorsal, b.dorsal) == (db, da)          # se lo cambian
    libre = next(n for n in range(1, 100) if n not in {j.dorsal for j in eq.jugadores})
    assert poner_dorsal(eq, a, libre) is None and a.dorsal == libre
    dorsales(eq)
    assert a.dorsal == libre and len({j.dorsal for j in eq.jugadores}) == len(eq.jugadores)


def test_ventana_con_raton_y_teclado():
    e = nueva(); eq = e['mi_equipo']
    pulsa(e, K.K_n)
    j = eq.jugadores[e['plantilla_sel']]
    assert e['plantilla_dorsal'] == j.id and any('El dorsal de' in t for t in textos(e))
    clic(e, P.rect_numero(77).center)
    assert j.dorsal == 77 and e.get('plantilla_dorsal') is None
    pulsa(e, K.K_n); TP.T.cuadro(e)
    pulsa(e, K.K_8); pulsa(e, K.K_8); TP.T.cuadro(e); pulsa(e, K.K_RETURN)
    assert j.dorsal == 88 and e.get('plantilla_dorsal') is None
    pulsa(e, K.K_n); pulsa(e, K.K_ESCAPE)
    assert j.dorsal == 88 and e.get('plantilla_dorsal') is None and not e.get('plantilla_ficha')
    clic(e, P._rects()['dorsal'].center)
    assert e['plantilla_dorsal'] == j.id
    clic(e, P.rect_cerrar_dorsal().center)
    r = P._rect_fila(1)
    clic(e, (P.COLUMNAS[0][2] + 8, r.centery))                                         # tocar el número de otra fila
    assert e['plantilla_dorsal'] is not None and e['plantilla_dorsal'] != j.id


def _temporada(semilla=1):
    """Juega la liga fecha a fecha con marcadores al azar y publica las noticias de cada una."""
    from alpha_football.ui.league_screen import inicializar_calendario_liga
    e = nueva(); lg = e['liga']; az = random.Random(semilla)
    e['datos_carrera']['noticias'] = []
    for q in lg.equipos:
        q.pj = q.puntos = q.gf = q.gc = 0
        for j in q.jugadores:
            j.goles_liga = j.lesion_dias = j.partidos_sancion = 0
    lg.calendario = []; inicializar_calendario_liga(lg)
    por_id, fuerza, salida = {q.id: q for q in lg.equipos}, {}, []
    for i, q in enumerate(lg.equipos):
        fuerza[q.id] = .4 + 2.4 * i / len(lg.equipos)
    for fecha in sorted({p.jornada for p in lg.calendario}):
        for p in (p for p in lg.calendario if p.jornada == fecha):
            a, b = por_id[p.local_id], por_id[p.visitante_id]
            p.goles_local, p.goles_visitante = (min(6, int(az.expovariate(1 / fuerza[q.id]))) for q in (a, b))
            p.jugado = True
            for q, gf, gc in ((a, p.goles_local, p.goles_visitante), (b, p.goles_visitante, p.goles_local)):
                q.pj += 1; q.gf += gf; q.gc += gc; q.puntos += 3 if gf > gc else gf == gc
                for _ in range(gf):
                    az.choice([j for j in q.jugadores if j.posicion == 'DEL'][:3] or q.jugadores).goles_liga += 1
        figuras = sorted((j for q in lg.equipos for j in q.jugadores), key=lambda j: -j.overall)[:12]
        for j in figuras:
            j.lesion_dias = max(0, j.lesion_dias - 7) or (40 if az.random() < .04 else 0)
            j.partidos_sancion = int(az.random() < .06)
        antes = {n['id'] for n in N.lista(e)}
        NT.generar(e, az)
        nuevas = [n for n in N.lista(e) if n['id'] not in antes]
        assert len(nuevas) <= NT.MAX_POR_JORNADA and len({n['tipo'] for n in nuevas}) == len(nuevas)
        salida += nuevas
    return e, salida


def test_la_temporada_da_noticias_variadas():
    vistos, claves = set(), []
    for semilla in (1, 2, 3):
        e, notas = _temporada(semilla)
        vistos |= {n['tipo'] for n in notas}
        claves = [n['clave'] for n in notas]
        assert len(set(claves)) == len(claves)
        for n in notas:
            assert len(n['titular']) <= N.MAX_TITULAR and '…' not in n['titular'], n['titular']
            assert N.etiqueta(n) != "NOTICIA" and n['lamina'], n
    print("   ", sorted(vistos), len(claves), "noticias en la última")
    assert {'racha', 'crisis', 'lider', 'previa', 'goleador', 'regreso', 'sancion'} <= vistos, vistos


def test_no_repite_aunque_se_llame_dos_veces():
    e, _ = _temporada(4)
    antes = len(N.lista(e))
    assert NT.generar(e, random.Random(1)) <= NT.MAX_POR_JORNADA
    n1 = len(N.lista(e)); claves = [n.get('clave') for n in N.lista(e)]
    assert len(set(claves)) == len(claves) and n1 - antes <= NT.MAX_POR_JORNADA


if __name__ == '__main__':
    for nombre, f in sorted(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f(); print("OK", nombre)
