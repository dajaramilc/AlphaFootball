# -*- coding: utf-8 -*-
"""La mesa de negociación: el monto se escribe como texto y la charla cambia según lo que pasa."""
import os, re, sys
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import pygame
from test_mercado_v350 import estado_carrera, _objetivo_compra, _oferta, screen
from alpha_football import negociacion as N
from alpha_football.data.charla_mercado import CHARLA, frase
from alpha_football.ui import negociacion_screen as NS, ofertas_screen as OS
from alpha_football.ui.entrada_monto import CampoMonto

RECT = pygame.Rect(100, 100, 300, 50)
FOTOS = os.environ.get('FOTOS')


def k(tecla, u='', mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=tecla, unicode=u, mod=mod)


def escribe(txt):
    return [k({'.': pygame.K_PERIOD, ',': pygame.K_COMMA}.get(c, ord(c)), c) for c in txt]


def clic(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def cuadro(M, e, *eventos):
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    r = M.render(screen, e)
    return r


def foto(n):
    if FOTOS:
        pygame.image.save(screen, os.path.join(FOTOS, n + '.png'))


def test_escribir_reemplaza():
    for txt, v in (('15000000', 15_000_000), ('15.5', 15_500_000), ('15,5', 15_500_000), ('12.000.000', 12_000_000), ('850.000', 850_000),
                   ('8m', 8_000_000), ('8.5m', 8_500_000), ('900k', 900_000), ('0', 0), ('9' * 20, 999_999_999_999)):
        c = CampoMonto()
        resto, r = c.atender(escribe(txt), RECT, 12_345_678)
        assert r == v and not resto, (txt, r)


def test_cursor_y_salidas():
    c = CampoMonto()
    _, v = c.atender([clic(RECT.center), k(pygame.K_LEFT)] + escribe('9'), RECT, 5_000)
    assert v == 95_000, v                                              # el cursor quedó al principio
    _, v = c.atender([k(pygame.K_END), k(pygame.K_BACKSPACE)], RECT, v); assert v == 9_500
    _, v = c.atender([k(pygame.K_HOME), k(pygame.K_DELETE)], RECT, v); assert v == 500
    _, v = c.atender([k(pygame.K_ESCAPE)], RECT, v); assert v == 5_000 and not c.activo
    resto, v = c.atender([k(pygame.K_RETURN)], RECT, v); assert len(resto) == 1       # sin escribir, Enter sigue su camino
    c.atender(escribe('7'), RECT, v)
    resto, _ = c.atender([k(pygame.K_RETURN)], RECT, 7); assert not resto and not c.activo
    c.abrir(5)
    resto, _ = c.atender([clic((5, 5))], RECT, 5); assert resto and not c.activo
    _, v = CampoMonto().atender([k(pygame.K_BACKSPACE)], RECT, 1234); assert v == 123


def test_oferta_en_pantalla():
    e = estado_carrera(); club, j = _objetivo_compra(e); e['mi_equipo'].balance = 10 ** 10
    N.iniciar_negociacion(e, j, club, 'fichaje', 'buscador_screen')
    r = NS._rects()
    cuadro(NS, e); foto('nego_1')
    cuadro(NS, e, clic(r['monto'].center)); foto('nego_2')
    pide = N.minimo_club(j, club)
    cuadro(NS, e, *escribe(str(pide // 3))); assert e['neg']['monto'] == pide // 3; foto('nego_3')
    cuadro(NS, e, k(pygame.K_RETURN)); assert not e['neg'].get('charla')
    cuadro(NS, e, k(pygame.K_RETURN)); assert [q for q, *_ in e['neg']['charla']] == ['tu', 'ellos']
    assert N.dinero_exacto(pide) in e['neg']['charla'][-1][1], e['neg']['charla']
    for v in (pide // 3, pide // 4, pide // 2, int(pide * .8)):
        cuadro(NS, e, clic(r['monto'].center), *escribe(str(v)))
        cuadro(NS, e, clic(r['ofertar'].center))
    textos = [t for _q, t, _m in e['neg']['charla']]
    assert len(set(textos)) == len(textos), textos
    foto('nego_4')
    cuadro(NS, e, clic(r['monto'].center), *escribe(str(pide)))
    cuadro(NS, e, clic(r['ofertar'].center))
    assert e['neg']['etapa'] == 'jugador' and [q for q, *_ in e['neg']['charla']][-3:] == ['tu', 'ellos', 'ellos']
    cuadro(NS, e, clic(r['salario'].center), *escribe('1000')); assert e['neg']['salario'] == 1000
    cuadro(NS, e, clic(r['proponer'].center)); foto('nego_5')
    assert e['neg']['etapa'] == 'jugador' and '$' in e['neg']['charla'][-1][1]
    cuadro(NS, e, clic(r['salario'].center), *escribe('99m')); cuadro(NS, e, clic(r['proponer'].center)); foto('nego_6')
    assert e['neg']['etapa'] == 'hecho' and j in e['mi_equipo'].jugadores


def test_sin_caja_y_teclado():
    e = estado_carrera(); club, j = _objetivo_compra(e); e['mi_equipo'].balance = 1
    N.iniciar_negociacion(e, j, club, 'fichaje', 'buscador_screen')
    cuadro(NS, e); cuadro(NS, e, k(pygame.K_RETURN)); foto('nego_7')
    assert e['neg']['charla'][-1][0] == 'aviso' and e['neg']['_ofertas'] == []
    cuadro(NS, e, k(pygame.K_RIGHT)); cuadro(NS, e, k(pygame.K_RIGHT)); cuadro(NS, e, k(pygame.K_RETURN))
    assert e['neg']['_campos']['monto'].activo                          # el campo también se abre con el foco


def test_renovar_y_libre():
    e = estado_carrera(); mi = e['mi_equipo']; vistos = set()
    for i, j in enumerate(mi.jugadores[:12]):
        j.moral = (20, 70, 95)[i % 3]
        N.iniciar_negociacion(e, j, None, 'renovar', 'plantilla_screen'); assert cuadro(NS, e) is None and e.get('neg')
        vistos.add(e['neg']['_saludo'].split('«')[1])
    assert len(vistos) >= 10, vistos
    e['neg']['salario'] = 10 ** 9; cuadro(NS, e, clic(NS._rects()['proponer'].center)); assert e['neg']['etapa'] == 'hecho'
    N.iniciar_negociacion(e, e['free_agents_list'][0] if e.get('free_agents_list') else mi.jugadores[0], None, 'fichaje', 'x')
    assert cuadro(NS, e) is None and e.get('neg')


def test_contraoferta_se_escribe():
    e = estado_carrera(); of = _oferta(e); of['tope'] = 12_000_000
    cuadro(OS, e); cuadro(OS, e, clic(OS.R_CONTRA.center)); assert e['contra_monto'] == 11_000_000; foto('contra_1')
    cuadro(OS, e, *escribe('11.5')); assert e['contra_monto'] == 11_500_000; foto('contra_2')
    cuadro(OS, e, clic(OS.R_MAS10.center)); assert e['contra_monto'] > 11_500_000
    cuadro(OS, e, clic(OS.R_MONTO.center)); cuadro(OS, e, k(pygame.K_BACKSPACE)); assert e['contra_monto'] < 11_500_000


def test_frases():
    datos = dict(oferta="$123,456,789", pide="$123,456,789", club="Wolverhampton Metropolitano", j="Domínguez Valdivia", mio="Leicester Milagrito", n=12,
                 pct=50, meses=12, anios="3 años", clau="2", edad=33, tope=2)
    total = 0
    for clave, todas in CHARLA.items():
        assert len(set(todas)) == len(todas) >= 2, clave
        e, dichas = {}, []
        for _ in todas:
            dichas.append(frase(e, clave, **datos))
        assert len(set(dichas)) == len(todas), clave                   # no repite hasta acabarlas
        assert frase(e, clave, **datos) != dichas[-1], clave
        for t in dichas:
            total += 1
            assert '{' not in t and '—' not in t and len(t) <= 125, (clave, len(t), t)
            assert not re.search(r'\bNone\b', t)
        if clave.startswith(('club_', 'jug_')) and clave.split('_')[1] in ('ridicula', 'lejos', 'cerca', 'igual', 'baja', 'cansado', 'corta', 'clasico', 'reciente'):
            assert all('{pide}' in t for t in todas), clave            # el «no» siempre dice la cifra
    print(f"    {total} frases")


if __name__ == '__main__':
    fallos = 0
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_') and callable(f)]
    for f in pruebas:
        try:
            f(); print('ok', f.__name__)
        except Exception:
            import traceback; traceback.print_exc(); fallos += 1
    print(f"{len(pruebas) - fallos}/{len(pruebas)}")
    sys.exit(bool(fallos))
