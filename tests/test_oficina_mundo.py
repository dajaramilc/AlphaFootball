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

from test_negociaciones_mundo import LARGO, abrir, carrera, clic, con_ficha as _con_ficha, limpia as _limpia, tecla   # noqa: E402
from alpha_football import correo as C, noticias as N                             # noqa: E402
from alpha_football.ui import (correo_screen as CS, manga as M, mercado_comun as MC, notificaciones_screen as NO, noticias_screen as NS,   # noqa: E402
                               objetivos_screen as OB, vinetas)

APELLIDO = "Fernández-Villaseñor Goicoechea"


def limpia(e, que):
    p = e['current_screen']
    _limpia(e, que)
    assert e['current_screen'] == p, f"{que}: la pantalla se cayó"


def con_ficha(e, que):
    """Además de abrirse, la ficha se dibuja: la del álbum se abría sin verse."""
    vistas, antes = [], MC.dibujar_ficha
    MC.dibujar_ficha = lambda s, est, m: (vistas.append(bool(est.get('ficha_mercado'))), antes(s, est, m))[1]
    try:
        _con_ficha(e, que)
    finally:
        MC.dibujar_ficha = antes
    assert any(vistas), f"{que}: la ficha está abierta y no se dibuja"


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


def _con_vida(e, n):
    """`n` temporadas a la espalda, premios (uno, de alguien que ya se retiró) y partidos contra todos."""
    from alpha_football import rivalidades as RV
    mio, rival = largos(e)
    equipos = e['liga'].equipos
    e['historial'] = [{'temporada': i + 1, 'equipo': (rival, e['mi_equipo'])[i % 2].nombre, 'pos': 1 + i % 12, 'pts': 104 - i, 'gf': 120, 'gc': 101,
                       'campeon_liga': rival.nombre, 'libertadores': ('Campeón', 'Octavos de final', '-', 'Fase de grupos')[i % 4]} for i in range(n)]
    e['temporada'] = n + 1
    premio = lambda j, club, t: {'temporada': t, 'ganador': {'nombre': j, 'equipo': club, 'goles': 38, 'nota': 8.4}}   # noqa: E731
    e['datos_carrera']['balon_oro'] = [premio("Un Tal Retirado", rival.nombre, 1), premio(mio.nombre_completo, e['mi_equipo'].nombre, 2)][:n]
    e['datos_carrera']['sudamericano'] = [premio("Un Tal Retirado", rival.nombre, 1)][:n]
    for q in equipos:
        if n and q is not e['mi_equipo']:
            for i in range(n):
                RV.anotar(e, q.nombre, i % 12, (i * 7) % 5, bool(i % 2), 'liga' if i % 3 else 'copa', (11, 10) if i % 4 == 0 else None)
    return mio, rival


def test_carrera_y_rivales():
    from alpha_football.ui import career_screen as CA, rivales_screen as RI
    for n in (0, 1, 40):
        e = carrera()
        _con_vida(e, n)
        for grande in (False, True):
            M.LECTURA['texto_grande'] = grande
            try:
                abrir(e, 'career_screen')
                limpia(e, f"carrera con {n} temporadas")
                abrir(e, 'rivales_screen')
                for sel in (0, 3):
                    e['rivales_sel'] = sel
                    limpia(e, f"rivales con {n}")
            finally:
                M.LECTURA['texto_grande'] = False
    abrir(e, 'career_screen')
    clic(e, CA.rect_ganador(0, 0).center)
    con_ficha(e, "el Balón de Oro")
    clic(e, CA.rect_ganador(1, 0).center)
    assert not e.get('ficha_mercado'), "el retirado no tiene ficha y no pasa nada"
    tecla(e, pygame.K_v)
    con_ficha(e, "premiado con V")
    clic(e, CA.R_MEDALLA.center)
    assert e['career_logros'], "la medalla de la vitrina abre los logros"
    e['career_logros'] = False
    abrir(e, 'rivales_screen')
    for r in (RI.R_MIO, RI.R_SUYO):
        clic(e, r.center)
        con_ficha(e, "rivales")
    print("  test_carrera_y_rivales: OK")


def test_momentos_y_album():
    from alpha_football.ui import album_screen as AL, momentos_screen as MO
    import test_album as TA
    import test_momentos as TM
    e = carrera()
    largos(e)
    abrir(e, 'momentos_screen')
    limpia(e, "momentos vacíos")
    TM._todos(e)
    e['datos_carrera']['momentos']['cola'] = []
    for m in e['datos_carrera']['momentos']['lista']:
        m['club'] = LARGO
    for pag in range(4):
        abrir(e, 'momentos_screen')
        e['momentos_pag'], e['momentos_sel'] = pag, 1
        limpia(e, f"momentos, página {pag}")
    e['momentos_pag'], e['momentos_sel'] = 0, next(i for i, m in enumerate(TM.MO.lista(e)) if m['tipo'] == 'leyenda')
    cuadro_ = tecla(e, pygame.K_v)
    assert cuadro_ is None
    con_ficha(e, "momentos con V")
    clic(e, MO.R_JUGADOR.center)
    con_ficha(e, "momentos con el botón")
    for jugados in (0, 4):
        e = TA._nuevo()
        e['animaciones'] = False
        e.setdefault('datos_carrera', {})
        largos(e)
        if jugados:
            TA._jugar(e, jugados)
        for grande in (False, True):
            M.LECTURA['texto_grande'] = grande
            try:
                for tab in ('leyendas', 'jugadores', 'temporadas'):
                    e.pop('_album_vista', None)
                    abrir(e, 'album_screen')
                    e['album_tab'] = tab
                    limpia(e, f"álbum, {tab}, {jugados} jugados")
            finally:
                M.LECTURA['texto_grande'] = False
    e['album_tab'] = 'jugadores'
    e.pop('album_ficha', None)
    abrir(e, 'album_screen')
    tecla(e, pygame.K_v)
    con_ficha(e, "álbum con V")
    clic(e, AL.R_CROMO.center)
    assert e.get('album_ficha')
    limpia(e, "la historia de un jugador")
    clic(e, AL.R_HOY.center)
    con_ficha(e, "la ficha de hoy")
    print("  test_momentos_y_album: OK")


def test_estadisticas_y_tecnico():
    from alpha_football.ui import stats_screen as SS, tecnico_screen as TE
    from alpha_football import tecnico as T
    e = carrera()
    largos(e)
    for tab in SS.TABS:                                  # la carrera recién empezada: nadie ha hecho nada
        e['stats_tab'] = tab[0]
        abrir(e, 'stats_screen')
        limpia(e, f"estadísticas vacías, {tab[0]}")
    assert clic(e, SS.R_CALENDARIO.center) == 'calendario_screen'
    abrir(e, 'stats_screen')
    for eq in e['liga'].equipos:
        for i, j in enumerate(eq.jugadores):
            j.goles = j.goles_liga = 40 - i
            j.asistencias, j.porterias_cero, j.promedio_nota, j.partidos_jugados = 30 - i, 20 - i, 9.99 - i / 10, 38
    for grande in (False, True):
        M.LECTURA['texto_grande'] = grande
        try:
            for alcance in ('liga', 'mi_equipo'):
                for tab in SS.TABS:
                    e['stats_tab'], e['stats_scope'] = tab[0], alcance
                    limpia(e, f"estadísticas, {tab[0]}, {alcance}")
        finally:
            M.LECTURA['texto_grande'] = False
    e['stats_scope'] = 'liga'
    limpia(e, "toda la liga")
    n = len(SS.tabla(e))
    for _ in range(12):
        tecla(e, pygame.K_DOWN)
    assert e['stats_sel'] >= 10 and e['stats_scroll'] == e['stats_sel'] - 9, ("la lista sigue al elegido", e['stats_sel'], e['stats_scroll'])
    for _ in range(n // SS.FILAS_STATS + 2):
        tecla(e, pygame.K_PAGEDOWN)
    assert e['stats_sel'] == n - 1 and e['stats_scroll'] == n - SS.FILAS_STATS
    tecla(e, pygame.K_v)
    con_ficha(e, "estadísticas con V")
    clic(e, SS.rect_fila(2).center)
    con_ficha(e, "estadísticas con un clic")
    clic(e, SS.R_ELEGIDO.center)
    con_ficha(e, "estadísticas desde la foto")
    tecla(e, pygame.K_TAB)
    assert e['stats_tab'] != SS.TABS[-1][0] or len(SS.TABS) == 1
    e.pop('tecnico_ficha', None)
    abrir(e, 'tecnico_screen')
    for c, _r, _v in T.CAMPOS:
        e['tecnico_campo'] = c
        limpia(e, f"técnico, {c}")
    print("  test_estadisticas_y_tecnico: OK")


def test_velocidad():
    e = carrera()
    con_correo(e, 40)
    for p in ('correo_screen', 'notificaciones_screen', 'noticias_screen', 'objetivos_screen', 'contrato_dt_screen', 'ofertas_dt_screen', 'career_screen', 'rivales_screen', 'momentos_screen', 'album_screen', 'stats_screen', 'tecnico_screen'):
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
