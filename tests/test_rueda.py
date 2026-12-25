"""Rueda y barra de desplazamiento: cada lista que no cabe se mueve, sin pasarse de los extremos y sin clics."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
random.seed(7)
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save, correo as C, negociacion as N, cantera as K
from alpha_football.ui import (navegacion, rueda, manga as M, buscador_screen, favoritos_screen, plantilla_screen,
                               correo_screen, noticias_screen, finanzas_screen, historial_pases_screen, career_screen,
                               stats_screen, ofertas_screen, cantera_screen, calendario_screen, copa_screen,
                               league_screen, team_screen, ayuda)
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402


def cuadro(mod, e, *eventos, nombre='x'):
    """Un cuadro como lo hace main.py. Devuelve lo que devolvió la pantalla."""
    pygame.event.clear()
    for ev in navegacion.procesar(e, list(eventos), nombre):
        pygame.event.post(ev)
    navegacion.empezar()
    r = mod.render(screen, e)
    navegacion.terminar(screen, e, nombre)
    return r


def girar(pos, y=-1):
    return pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=y, pos=pos)


def raton(tipo, pos, **k):
    return pygame.event.Event(tipo, pos=pos, **k)


def zona_en(pos):
    z = rueda._bajo_puntero(pos)
    assert z is not None, f"sin zona en {pos}"
    return z


def recorrer(mod, e, pos, leer, barra=True):
    """La rueda baja y sube sin pasarse; la barra se arrastra hasta el fondo y vuelve."""
    navegacion.reiniciar()
    cuadro(mod, e)
    z = zona_en(pos)
    inicial, tope = z['desde'], z['total'] - z['visibles']
    cuadro(mod, e, girar(pos, 1 if inicial >= tope else -1))
    assert leer() != inicial, (mod.__name__, inicial, leer())
    for _ in range(z['total']):
        cuadro(mod, e, girar(pos, -1))
    assert zona_en(pos)['desde'] == tope, (mod.__name__, zona_en(pos)['desde'], tope)
    for _ in range(z['total']):
        cuadro(mod, e, girar(pos, 1))
    assert zona_en(pos)['desde'] == 0
    if barra:
        b = zona_en(pos)['barra']
        assert b is not None and rueda.zona_toque(b).width >= 16, mod.__name__
        cuadro(mod, e, raton(pygame.MOUSEBUTTONDOWN, (b.centerx, b.y + 1), button=1))
        cuadro(mod, e, raton(pygame.MOUSEMOTION, (b.centerx, b.bottom + 300), rel=(0, 9), buttons=(1, 0, 0)))
        assert zona_en(pos)['desde'] == tope, mod.__name__
        cuadro(mod, e, raton(pygame.MOUSEMOTION, (b.centerx, -300), rel=(0, -9), buttons=(1, 0, 0)))
        cuadro(mod, e, raton(pygame.MOUSEBUTTONUP, (b.centerx, -300), button=1))
        assert zona_en(pos)['desde'] == 0, mod.__name__
    print(f"  {mod.__name__.split('.')[-1]}: OK")


def test_listas():
    e = estado_carrera()
    cuadro(buscador_screen, e)
    recorrer(buscador_screen, e, buscador_screen.R_LISTA.center, lambda: e['busq']['scroll'])
    for j, _c, _e in N.pool_buscador(e)[:40]:
        N.alternar_favorito(e, j)
    recorrer(favoritos_screen, e, buscador_screen.R_LISTA.center, lambda: favoritos_screen._estado(e)['scroll'])

    for tab, clave in (('jugadores', 'plantilla_scroll'), ('contratos', 'contratos_scroll')):
        e['plantilla_tab'] = tab
        recorrer(plantilla_screen, e, plantilla_screen.R_LISTA.center, lambda: e.get(clave, 0))
        sel = e.get('plantilla_sel')
        cuadro(plantilla_screen, e, girar(plantilla_screen.R_LISTA.center))
        assert e['plantilla_sel'] == sel, "la rueda no cambia la selección"

    e['historial'] = [{'temporada': i, 'equipo': 'Club', 'pos': 3, 'pts': 40} for i in range(1, 31)]
    recorrer(career_screen, e, career_screen.R_TEMPORADAS.center, lambda: e.get('career_scroll_offset', 0))
    e['career_logros'] = True
    recorrer(career_screen, e, career_screen.logros_panel.R_PANEL.center, lambda: e.get('career_logros_scroll', 0))
    e['career_logros'] = False

    mi = e['mi_equipo']
    for i, j in enumerate(j for eq in e['liga'].equipos for j in eq.jugadores):
        j.goles = j.goles_liga = 1 + i % 9
    recorrer(stats_screen, e, stats_screen.R_TABLA.center, lambda: e.get('stats_scroll', 0))

    e['historial_trans_abierto'] = True
    from alpha_football import finanzas as F
    movs = [{'concepto': f"Gasto {i}", 'importe': -1000 * i, 'temporada': 1, 'jornada': i} for i in range(60)]
    antes, F.transacciones = F.transacciones, lambda _e: movs
    recorrer(finanzas_screen, e, finanzas_screen.R_LISTA.center, lambda: e.get('historial_trans_scroll', 0))
    F.transacciones = antes
    e.pop('historial_trans_abierto')

    pases = [{'jugador': f"Fulano {i}", 'posicion': 'DEF', 'media': 70, 'de': 'A', 'a': 'B', 'monto': i * 1000,
              'temporada': 1, 'jornada': i} for i in range(50)]
    antes, N.historial = N.historial, lambda *_a, **_k: list(pases)
    recorrer(historial_pases_screen, e, historial_pases_screen.R_LISTA.center, lambda: e.get('hist_pases_scroll', 0))
    N.historial = antes

    e['ofertas_recibidas'] = [{'jugador': mi.jugadores[i], 'comprador': e['liga'].equipos[1], 'monto': 10 ** 6}
                              for i in range(9)]
    recorrer(ofertas_screen, e, ofertas_screen.R_LISTA.center, lambda: e.get('ofertas_ini', 0))
    assert e['oferta_sel'] == 0


def test_listas_con_datos_de_mentira():
    e = estado_carrera()
    mi = e['mi_equipo']
    chicos = list(mi.jugadores)[:24]
    antes, K.cantera = K.cantera, lambda _e: chicos
    recorrer(cantera_screen, e, cantera_screen.R_LISTA.center, lambda: e.get('cantera_ini', 0))
    K.cantera = antes

    correos = [{'id': i, 'remitente': 'dt', 'asunto': f"Carta {i}", 'cuerpo': "Hola. " * 600, 'leido': True,
                'temporada': 1, 'jornada': 1} for i in range(30)]
    antes, C.bandeja = C.bandeja, lambda _e: correos
    recorrer(correo_screen, e, correo_screen.R_LISTA.center, lambda: e.get('correo_inicio', 0))
    recorrer(correo_screen, e, correo_screen.R_MSG.center, lambda: e.get('correo_scroll', 0))
    C.bandeja = antes


def test_paginas_fechas_y_meses():
    e = estado_carrera()
    navegacion.reiniciar()
    cuadro(calendario_screen, e)
    z = zona_en((640, 400))
    mes = list(e['cal_mes'])
    cuadro(calendario_screen, e, girar((640, 400), 1 if z['desde'] else -1))
    assert e['cal_mes'] != mes
    for _ in range(30):
        cuadro(calendario_screen, e, girar((640, 400)))
    assert zona_en((640, 400))['desde'] == zona_en((640, 400))['total'] - 1
    print("  calendario: OK")


def paginas(mod, e, pos, leer, **k):
    navegacion.reiniciar()
    cuadro(mod, e, **k)
    z = zona_en(pos)
    antes = leer()
    cuadro(mod, e, girar(pos, 1 if z['desde'] >= z['total'] - 1 else -1), **k)
    assert leer() != antes, (mod.__name__, antes)
    print(f"  {mod.__name__.split('.')[-1]}: OK")


def test_las_demas_pantallas():
    from alpha_football.ui import edit_screen, postpartido, noticias_screen as NS
    e = estado_carrera()
    copa_screen.iniciar_copas_temporada(e, True)
    e['copa_pestana'] = 'partidos'
    paginas(copa_screen, e, (640, 400), lambda: str(e.get('copa_fecha_sel')))

    lista = [{'id': i, 'titular': f"Noticia {i}", 'cuerpo': "Algo.", 'jornada': 1, 'temporada': 1, 'leida': True}
             for i in range(25)]
    antes, NS._activas = NS._activas, lambda _e: lista
    recorrer(NS, e, NS.R_LISTA.center, lambda: e.get('noticias_scroll', 0))
    NS._activas = antes

    e.update(edit_seccion='jugadores', edit_en_plantilla=True)
    recorrer(edit_screen, e, (edit_screen.R_COL_LISTAS.centerx, 400), lambda: e.get('edit_lista_off', 0))

    filas = [{'clave': i, 'pos': 'DEF', 'nombre': f"Fulano {i}", 'entro': 0, 'g': 0, 'a': 0, 'amar': 0, 'roja': 0,
              'lesion': 0, 'salio': 0, 'nota': 6.0} for i in range(30)]
    e['postpartido'] = {'modo': 'amistoso', 'filas_l': filas, 'filas_v': filas, 'titulo': '1 - 0'}

    class Post:
        __name__ = 'postpartido'
        render = staticmethod(lambda s, est: postpartido.render(s, est, (0, 0), None, []))
    recorrer(Post, e, postpartido.R_PANEL.center, lambda: e.get('postpartido_scroll', 0))


def test_la_ayuda_pasa_de_pagina():
    e = estado_carrera()
    navegacion.reiniciar()
    navegacion.empezar()
    ayuda.dibujar(screen, 'league_screen', e)
    navegacion.terminar(screen, e, 'x')
    z = rueda.zonas()
    if z:
        rueda.procesar([girar((640, 360))])
        assert e['ayuda_pagina'] == 1
    print(f"  ayuda ({len(z)} zonas): OK")


def test_el_dialogo_tapa_y_el_resto_pasa():
    rueda.reiniciar()
    rueda.empezar()
    visto = []
    rueda.zona((0, 0, 100, 100), 0, 5, 20, visto.append, (90, 0, 6, 100))
    navegacion.modal()
    rueda.terminar()
    ev = girar((50, 50))
    assert rueda.procesar([ev]) == [ev] and not visto
    rueda.empezar(); rueda.zona((0, 0, 100, 100), 0, 5, 7, visto.append, (90, 0, 6, 100)); rueda.terminar()
    assert rueda.procesar([ev]) == [] and visto == [1], "lista corta: una fila por muesca"
    clic = raton(pygame.MOUSEBUTTONDOWN, (84, 50), button=1)
    assert rueda.procesar([clic]) == [clic], "fuera de la zona de toque el clic es de la pantalla"
    print("  dialogo y clics: OK")


if __name__ == '__main__':
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_'):
            f()
    print("test_rueda: OK")
