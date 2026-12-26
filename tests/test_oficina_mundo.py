# -*- coding: utf-8 -*-
"""
Las pantallas de Oficina por dentro. Vacías y llenas, con nombres que no caben en ninguna parte: ningún texto chico, fuera de la
pantalla ni recortado, ningún botón encima de otro, y donde hay un jugador se abre su ficha.
Uso: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tests/test_oficina_mundo.py
"""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import pygame                                                                     # noqa: E402

from test_negociaciones_mundo import LARGO, abrir, carrera, clic, con_ficha, limpia as _limpia, tecla   # noqa: E402
from alpha_football import correo as C, noticias as N                             # noqa: E402
from alpha_football.ui import (correo_screen as CS, manga as M, notificaciones_screen as NO, noticias_screen as NS,   # noqa: E402
                               objetivos_screen as OB, vinetas)

APELLIDO = "Fernández-Villaseñor Goicoechea"


def limpia(e, que):
    p = e['current_screen']
    _limpia(e, que)
    assert e['current_screen'] == p, f"{que}: la pantalla se cayó"


def largos(e):
    """El mejor de los míos con dos apellidos larguísimos y un rival de nombre eterno."""
    mio = max(e['mi_equipo'].jugadores, key=lambda j: j.overall)
    mio.nombre, mio.apellido = "Pierre-Emerick", APELLIDO
    rival = next(q for q in e['liga'].equipos if q is not e['mi_equipo'])
    rival.nombre = LARGO
    return mio, rival


def con_correo(e, n=3):
    mio, rival = largos(e)
    caja = e['datos_carrera'].setdefault('correo', [])
    caja.clear()
    for i in range(n):
        C.enviar(e, ('jugador', 'club', 'medico', 'presidente')[i % 4],
                 (f"{mio.nombre_completo} quiere renovar", f"{rival.nombre} ofrece 245 millones por {mio.nombre_completo}",
                  f"Lesión en el entrenamiento: {mio.nombre_completo}", "Estoy preocupado")[i % 4],
                 "Míster, hay que hablar. " * (3 + i % 5), C.accion('ofertas_screen', "VER OFERTAS") if i % 2 else None)
    return mio


def test_correo_y_notificaciones():
    e = carrera()
    for n in (0, 1, 3, 40):
        con_correo(e, n)
        for grande in (False, True):
            M.LECTURA['texto_grande'] = grande
            try:
                for p in ('correo_screen', 'notificaciones_screen'):
                    e['correo_sel'] = e['notif_sel'] = 0
                    abrir(e, p)
                    assert e['current_screen'] == p
                    limpia(e, f"{p} con {n}, grande={grande}")
            finally:
                M.LECTURA['texto_grande'] = False
    j = con_correo(e, 1)
    for p, foto in (('correo_screen', CS.R_FOTO), ('notificaciones_screen', NO.rect_ficha())):
        abrir(e, p)
        clic(e, foto.center)
        con_ficha(e, p + " con clic")
        abrir(e, p)
        tecla(e, pygame.K_v)
        assert e['ficha_mercado'][0] is j
        con_ficha(e, p + " con V")
    # quien ya no existe no rompe nada
    e['datos_carrera']['correo'].clear()
    C.enviar(e, 'jugador', "Un tal Inexistente quiere jugar más", "Adiós.")
    for p, foto in (('correo_screen', CS.R_FOTO), ('notificaciones_screen', NO.rect_ficha())):
        abrir(e, p)
        tecla(e, pygame.K_v)
        assert not e.get('ficha_mercado') and e['current_screen'] == p
    print("  test_correo_y_notificaciones: OK")


def test_noticias():
    e = carrera()
    mio, rival = largos(e)
    abrir(e, 'noticias_screen')
    limpia(e, "noticias al empezar")
    tecla(e, pygame.K_RETURN)
    assert e['current_screen'] == 'calendario_screen', "sin noticias, Enter lleva al calendario"
    lista = [{'id': 900 + i, 'jornada': 1, 'temporada': 1, 'fecha': '2026-09-12', 'tipo': 'fichaje', 'leida': False, 'importancia': 5,
              'titular': (f"{rival.nombre} paga 245 millones por {mio.nombre_completo}", "Empate sin goles")[i % 2],
              'cuerpo': ("Una sola línea.", "Palabras y más palabras. " * 40, "\n".join(f"**{mio.nombre_completo}** · {rival.nombre} · 7.{k}" for k in range(9)))[i % 3],
              'jugadores_ids': [mio.id]} for i in range(12)]
    antes, NS._activas = NS._activas, lambda _e: lista
    try:
        for i in range(3):
            abrir(e, 'noticias_screen')
            e['noticias_sel'] = i
            limpia(e, f"noticia {i}")
            clic(e, NS.rect_foto(lista[i]).center)
            assert e.get('_noticias_ficha'), "la foto abre la ficha"
            tecla(e, pygame.K_ESCAPE)
            assert not e.get('_noticias_ficha')
    finally:
        NS._activas = antes
    print("  test_noticias: OK")


def test_objetivos():
    e = carrera()
    largos(e)
    for conf, saldo in ((70, None), (12, -245_000_000), (100, 999_000_000)):
        e['datos_carrera']['confianza'] = conf
        if saldo is not None:
            e['mi_equipo'].presupuesto = saldo
        abrir(e, 'objetivos_screen')
        limpia(e, f"objetivos con confianza {conf}")
    print("  test_objetivos: OK")


def _con_ofertas(e, n):
    """`n` ofertas de banquillo, la primera de un club de nombre eterno."""
    from alpha_football import entrenadores as EN
    from alpha_football.ui import ofertas_dt_screen as OD
    clubes = [q for q, _lg in EN.clubes(e) if q is not e['mi_equipo']][:n]
    if clubes:
        clubes[0].nombre, clubes[0].balance = LARGO, 845_000_000
        max(clubes[0].jugadores, key=lambda j: j.overall).apellido = APELLIDO
    OD.EN.ofertas_activas = lambda _e: [{'club_id': q.id, 'club': q.nombre, 'liga': "Premier League Parodia - Championship", 'jornadas': 1 + i,
                                         'motivo': "va 11º y pedían 4º"} for i, q in enumerate(clubes)]
    return clubes


def test_contrato_y_ofertas():
    from alpha_football import carrera_dt as CD, entrenadores as EN
    from alpha_football.ui import contrato_dt_screen as CT, ofertas_dt_screen as OD
    original = EN.ofertas_activas
    try:
        for n in (0, 1, 4):
            e = carrera()
            EN.asegurar_dts(e)
            clubes = _con_ofertas(e, n)
            abrir(e, 'ofertas_dt_screen')
            limpia(e, f"{n} ofertas")
            if n:
                clic(e, OD.rect_figura(0).center)
                con_ficha(e, "ofertas de DT")
                tecla(e, pygame.K_v)
                con_ficha(e, "ofertas de DT con V")
        tecla(e, pygame.K_DOWN)
        limpia(e, "la segunda oferta")
        assert e['oferta_dt_sel'] == 1
        clic(e, OD.rect_aceptar(1).center)
        assert e['current_screen'] == 'contrato_dt_screen' and e['mi_equipo'] is clubes[1], "acepta la elegida, no la primera"
    finally:
        EN.ofertas_activas = original
    for clubes in (None, [{'temporada': t, 'de': LARGO, 'a': LARGO} for t in range(1, 41)]):
        for modo in ('alta', 'renovacion', 'ver'):
            e = carrera()
            e['mi_equipo'].nombre, e['mi_equipo'].balance, e['dt_nombre'] = LARGO, 900_000_000, f"Pierre-Emerick {APELLIDO}"
            e['datos_carrera']['clubes_dirigidos'] = clubes
            CD.firmar(e, e['mi_equipo'], {'anios': 9, 'sueldo': 145_000_000})
            e['contrato_modo'] = modo
            abrir(e, 'contrato_dt_screen')
            limpia(e, f"contrato {modo}")
    e['contrato_modo'] = 'alta'
    abrir(e, 'contrato_dt_screen')
    clic(e, CT._rects(3)[2].center)
    assert CD.contrato(e)['hasta'] == CD.contrato(e)['desde'] + 2
    print("  test_contrato_y_ofertas: OK")


def test_velocidad():
    e = carrera()
    con_correo(e, 40)
    for p in ('correo_screen', 'notificaciones_screen', 'noticias_screen', 'objetivos_screen', 'contrato_dt_screen', 'ofertas_dt_screen'):
        abrir(e, p)
        for _ in range(40):
            tecla(e, pygame.K_F15)
            vinetas.esperar() if hasattr(vinetas, 'esperar') else time.sleep(.02)
        t = []
        for _ in range(15):
            a = time.perf_counter()
            tecla(e, pygame.K_F15)
            t.append((time.perf_counter() - a) * 1000)
        t.sort()
        print(f"    {p}: {t[7]:.1f} ms")
        assert t[7] < 16, f"{p} tarda {t[7]:.1f} ms"
    print("  test_velocidad: OK")


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            f()
    print("test_oficina_mundo: OK")
