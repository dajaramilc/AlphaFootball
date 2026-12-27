# -*- coding: utf-8 -*-
"""El nombre y el vínculo con la hinchada influyen en el mercado."""
import os
import sys
from types import SimpleNamespace as Objeto
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from alpha_football import voluntad as V, estatus as E


def jugador(media=85, nombre=95, edad=34):
    return Objeto(overall=media, fama_prueba=nombre, edad=edad, posicion='DEL', apellido='Famoso',
                  nombre_completo='Jugador Famoso', nacionalidad='Brasil', pide_salir=False, cinta=0)


def club(nombre, estrellas, nivel):
    return Objeto(nombre=nombre, estrellas=estrellas, jugadores=[], nivel_prueba=nivel)


def test_leyenda_y_destinos():
    j = jugador()
    origen, modesto, gigante = club('Origen', 4, 90), club('Modesto', 2, 68), club('Gigante', 5, 92)
    with patch.object(E, 'renombre', side_effect=lambda x: x.fama_prueba), \
         patch.object(V, 'cartel', side_effect=lambda c, *a: c.nivel_prueba), \
         patch.object(V, 'sueldo_liga', return_value=1), patch.object(V, 'locura', return_value=False):
        assert V.ganas(j, origen, 'premier', 1, modesto, 'laliga', 1)[0] == 0
        for liga in ('brasil', 'arabia', 'mls'):
            assert V.ganas(j, origen, 'premier', 1, modesto, liga, 1)[0] > 0
        assert V.ganas(j, origen, 'premier', 1, gigante, 'laliga', 1)[0] > 0


def test_una_estrella_mayor_o_en_mal_nivel_cede():
    joven, mayor, flojo, comun = jugador(edad=28), jugador(edad=37), jugador(edad=28), jugador(nombre=50, edad=37)
    flojo.promedio_nota, flojo.partidos_jugados = 5.9, 8
    mi = club('Club', 3.5, 80)
    with patch.object(E, 'renombre', side_effect=lambda x: x.fama_prueba), patch('alpha_football.capitan.de', return_value=None):
        assert V.cede(joven) == 0 == V.cede(comun) and V.cede(flojo) == 2 and V.cede(mayor) == 4
        from alpha_football import crecimiento as CRE
        with patch.object(CRE, 'escalon', return_value=3):
            for j, dice in ((joven, 'Pide más'), (mayor, 'último baile'), (flojo, 'mal nivel')):
                res = {'quiere': True, 'texto': 'Le gusta tu club', 'exigencia': 1.0}
                V._mirar_escalon(j, mi, res)
                assert dice in res['texto'], res


def test_normal_y_extra():
    j = jugador(nombre=50)
    j.fama_prueba = E.renombre_normal(j.overall)
    origen, destino = club('Origen', 3.5, 80), club('Destino', 3.5, 80)
    with patch.object(E, 'renombre', side_effect=lambda x: x.fama_prueba), \
         patch.object(V, 'cartel', side_effect=lambda c, *a: c.nivel_prueba), \
         patch.object(V, 'sueldo_liga', return_value=1), patch.object(V, 'locura', return_value=False):
        assert V._extra(j) == 0
        assert V.ganas(j, origen, 'premier', 1, destino, 'laliga', 1) == (0.5, 'no ve que dé un salto')


def test_companero_convence_y_leyenda_rechaza():
    j, estrella = jugador(80, 80, 25), jugador(90, 96, 25)
    estrella.apellido = 'Estrella'
    mi = club('Club', 3.5, 80)
    mi.jugadores = [estrella]
    with patch.object(E, 'renombre', side_effect=lambda x: x.fama_prueba), \
         patch('alpha_football.capitan.de', return_value=None):
        res = {'quiere': True, 'texto': 'Le gusta tu club', 'exigencia': 1.0}
        V._mirar_escalon(j, mi, res)
        assert res['quiere'] and res['texto'] == 'Quiere jugar con Estrella'
        mi.estrellas = 2
        res = {'quiere': True, 'texto': '', 'exigencia': 1.0}
        V._mirar_escalon(estrella, mi, res)
        assert not res['quiere'] and 'es una leyenda' in res['texto']


def test_opinion_de_leyenda_rechaza_con_razon():
    j = jugador()
    origen, mi = club('Origen', 4, 90), club('Modesto', 2, 68)
    with patch.object(E, 'renombre', side_effect=lambda x: x.fama_prueba), \
         patch.object(V, 'cartel', side_effect=lambda c, *a: c.nivel_prueba), \
         patch.object(V, 'liga_de', side_effect=lambda e, c: ('premier' if c is origen else 'laliga', 1)), \
         patch.object(V, 'sueldo_liga', return_value=1), patch.object(V, 'locura', return_value=False), \
         patch.object(V, 'LOCURA_CONTIGO', 0):
        res = V.opinion({'mi_equipo': mi}, j, origen)
        assert not res['quiere'] and res['texto'].startswith('No quiere ir: es una leyenda')


def test_idolo_se_mueve_menos_y_salida_anula_vinculo():
    j, origen = jugador(), club('Origen', 4, 80)
    with patch.object(V, 'locura', return_value=False), patch.object(V, 'cartel', return_value=80), \
         patch.object(E, 'carino', return_value=E.IDOLO) as carino:
        assert V.inquietud(j, origen, 'premier', 1, {'temporada': 2}) == V.QUIETUD_FIGURA / 2
        j.pide_salir = True
        assert V.inquietud(j, origen, 'premier', 1, {'temporada': 2}) == 1
        assert carino.call_count == 1


if __name__ == '__main__':
    for nombre, prueba in list(globals().items()):
        if nombre.startswith('test_') and callable(prueba):
            prueba()
            print(f'{nombre}: OK')
