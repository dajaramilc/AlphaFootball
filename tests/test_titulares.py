"""Los titulares varían, caben enteros y no repiten la forma que acaba de salir."""
import sys, os, string
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alpha_football import noticias as N, titulares as T

DATOS = dict(g="Leicester Milagrito", p="Everton Caramelo", a="Real Vardrid", b="FC Farcelona", m="4-0", n="Guido Carrillazo", e="Leicester Milagrito",
             l="Precios league", v=6, s="goles", c="Copa Intercontinental", d="Bayerna", x="2 partidos", t="Don Pablo y Corriendo", q="El DT de Leicester Milagrito")
LARGOS = dict(DATOS, g="Paris Saint-Germain Sin Champions", p="Independiente del Valle de Lagrimas", a="Paris Saint-Germain Sin Champions",
              b="Independiente del Valle de Lagrimas", n="Maximiliano Rodríguez-Fernández", e="Independiente del Valle de Lagrimas",
              d="Hernán Darío Herrería", l="Liga dinosaurios", q="El DT de Paris Saint-Germain Sin Champions")


def test_banco_bien_escrito():
    for clave, (formas, cortas) in T.BANCO.items():
        assert len(set(formas + cortas)) >= 4, clave
        for f in formas + cortas:
            assert {x[1] for x in string.Formatter().parse(f) if x[1]} <= set(DATOS), f
            assert '—' not in f and not f.endswith('.'), f
        assert any(len(f.format(**DATOS)) <= N.MAX_TITULAR for f in formas + cortas), clave


def test_varian_y_caben():
    e = {'datos_carrera': {}}
    for clave in T.BANCO:
        salen = [T.elegir(e, clave, **DATOS) for _ in range(12)]
        assert all(len(t) <= N.MAX_TITULAR and '{' not in t for t in salen), (clave, salen)
        assert all(x != y for x, y in zip(salen, salen[1:])), (clave, salen)
        minimo = 3
        assert len(set(salen)) >= minimo, (clave, set(salen))


def test_nombres_largos_no_se_cortan():
    e = {'datos_carrera': {}}
    for clave in T.BANCO:
        for _ in range(4):
            t = T.elegir(e, clave, cortos={'g': "PSG", 'a': "PSG", 'q': "PSG", 'p': "Lagrimas", 'b': "Lagrimas"}, **LARGOS)
            assert len(t) <= N.MAX_TITULAR, (clave, t)


def test_cita_de_verdad():
    assert T.cita("Es un jugadorazo. A cualquier técnico le gustaría tenerlo.", 60) == "«A cualquier técnico le gustaría tenerlo»"
    assert T.cita("Sí.", 60) == '' and T.cita("Una frase que no cabe de ninguna manera", 12) == ''
    assert T.con_cita({}, ("Leicester",), "Que corra desde el primer día.") == ["Leicester: «Que corra desde el primer día»"]


def test_partida_vieja_o_rota():
    for dc in ({}, {'titulares': None}, {'titulares': {'goleada': None}}, {'titulares': {'goleada': ["x"], 'n': "y"}}):
        assert T.elegir({'datos_carrera': dc}, 'goleada', **DATOS)


if __name__ == '__main__':
    from arranque import correr
    correr(globals())
