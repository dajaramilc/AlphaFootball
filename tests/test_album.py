"""Álbum del club: datos (partidos, ventas, cesiones, retiros, cambio de club, guardado) y pantalla."""
import sys, os, json, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
random.seed(7)
screen = pygame.display.set_mode((1280, 720))

from alpha_football import save, album as A
save.guardar_en_slot = lambda *a, **k: None
from test_revision_v291 import estado_carrera   # noqa: E402

from alpha_football import directiva as D, negociacion as N, prestamos as PR
from alpha_football.desarrollo import desarrollar_plantilla_post_partido
from alpha_football.ui import album_screen as AS
from alpha_football.ui.resumen_temporada_screen import avanzar_nueva_temporada


def _nuevo():
    e = estado_carrera()
    A.vincular(e)
    return e


def _jugar(e, veces=1, gf=2, gc=0, copa=False):
    for _ in range(veces):
        for j in e['mi_equipo'].jugadores:
            j.lesion_dias, j.energia = 0, 100.0
        if copa:
            with A.en_copa():
                desarrollar_plantilla_post_partido(e['mi_equipo'], gf, gc)
        else:
            desarrollar_plantilla_post_partido(e['mi_equipo'], gf, gc)


def _ficha(e, j):
    lista = [f for f in e['datos_carrera']['album']['jugadores'].values() if f['n'] == j.nombre_completo]
    assert len(lista) == 1, (j.nombre_completo, len(lista))
    return lista[0]


def _titular(e, pos='DEL'):
    mi = e['mi_equipo']
    return next(mi.jugadores[i] for i in mi.alineacion_activa.titulares if mi.jugadores[i].posicion == pos)


def test_cuenta_liga_y_copa_sin_doblar():
    e = _nuevo()
    j = _titular(e)
    _jugar(e, 3)
    _jugar(e, 2, copa=True)
    r = A.resumen(_ficha(e, j))
    assert (r['pj'], r['cpj']) == (5, 2) and r['g'] >= r['cg']
    A.sincronizar(e); A.vincular(e)
    assert A.resumen(_ficha(e, j))['pj'] == 5
    otro = e['liga'].equipos[1]
    desarrollar_plantilla_post_partido(otro, 3, 0)          # un partido ajeno no entra
    assert not any(f['n'] == otro.jugadores[0].nombre_completo for f in e['datos_carrera']['album']['jugadores'].values())


def test_venta_a_mitad():
    e = _nuevo()
    mi, comprador = e['mi_equipo'], e['liga'].equipos[1]
    j = _titular(e)
    _jugar(e, 4)
    antes = A.resumen(_ficha(e, j))
    mi.jugadores.remove(j); comprador.jugadores.append(j)
    N.registrar_pase(e, j, mi.nombre, comprador.nombre, 12_000_000, True)
    A.vincular(e)
    desarrollar_plantilla_post_partido(comprador, 5, 0)     # lo que haga allá no cuenta
    _jugar(e, 2)
    f = _ficha(e, j)
    assert f['sale'][1:] == [comprador.nombre, 12_000_000, 'venta']
    r = A.resumen(f)
    assert (r['pj'], r['g'], r['venta']) == (4, antes['g'], 12_000_000)


def test_cedido_que_vuelve():
    e = _nuevo()
    mi, otro = e['mi_equipo'], e['liga'].equipos[2]
    j = _titular(e, 'MED')
    _jugar(e, 3)
    mi.jugadores.remove(j); otro.jugadores.append(j)
    j.prestamo = {'dueno': mi.nombre, 'club': otro.nombre}
    A.vincular(e)
    assert _ficha(e, j)['sale'][3] == 'cedido'
    otro.jugadores.remove(j); j.prestamo = None; mi.jugadores.append(j)
    A.vincular(e)
    f = _ficha(e, j)
    assert f['sale'] is None and A.resumen(f)['pj'] == 3


def test_retiro_y_cierre():
    from alpha_football import retiros
    e = _nuevo()
    mi = e['mi_equipo']
    j = _titular(e)
    j.edad = 39
    _jugar(e, 3)
    pj = A.resumen(_ficha(e, j))['pj']
    original = retiros.prob_retiro
    retiros.prob_retiro = lambda edad, nota: 1.0 if edad >= 39 else 0.0
    try:
        avanzar_nueva_temporada(e)
    finally:
        retiros.prob_retiro = original
    f = _ficha(e, j)
    assert f['sale'] == [1, "Retiro", 0, 'retiro'], f['sale']
    r = A.resumen(f)
    assert r['pj'] - r['cpj'] == pj       # el cierre solo puede sumar copa sin jugar
    vivos = [x for x in e['datos_carrera']['album']['jugadores'].values() if x['sale'] is None]
    assert len(vivos) == len(e['mi_equipo'].jugadores)


def test_titulos_goleador_y_medias_al_cierre():
    e = _nuevo()
    mi = e['mi_equipo']
    for eq in e['liga'].equipos:
        eq.puntos = 0
    mi.puntos = 99
    j = _titular(e)
    _jugar(e, 3)
    j.goles_liga = 90
    A.cerrar_temporada(e, 1, {'champions': mi.nombre})
    A.cerrar_temporada(e, 1, {'champions': mi.nombre})       # dos veces: no se dobla
    f = _ficha(e, j)
    assert f['tit'] == ['1:liga', '1:champions'] and f['prem'] == ['1:goleador']
    A.anotar_titulo(e, 'intercontinental', 1)
    assert f['tit'][-1] == '1:intercontinental'
    A.anotar_premio(e, 'balon_oro', {'temporada': 1, 'ganador': {'nombre': f['n'], 'equipo': mi.nombre}})
    assert '1:balon_oro' in f['prem']


def test_cambio_de_club():
    e = _nuevo()
    viejo = e['mi_equipo']
    j = _titular(e)
    _jugar(e, 2)
    nuevo = e['liga'].equipos[3]
    D.cambiar_de_club(e, nuevo)
    A.vincular(e)
    f = _ficha(e, j)
    assert f['sale'][3] == 'dt' and A.resumen(f)['pj'] == 2
    _jugar(e, 1)
    assert A.resumen(_ficha(e, j))['pj'] == 2
    propios = [x for x in e['datos_carrera']['album']['jugadores'].values() if x['sale'] is None]
    assert len(propios) == len(nuevo.jugadores) and all(x['como'] != 'cantera' for x in propios if x['como'] == 'estaba')
    assert viejo.nombre in A.resumen(f)['clubes']


def test_guardar_y_cargar():
    from alpha_football.models import EstadoJuego
    e = _nuevo()
    _jugar(e, 3)
    antes = json.loads(json.dumps(e['datos_carrera']['album']))
    estado = EstadoJuego.from_dict({'ligas': [e['liga'].to_dict()], 'copas': [], 'temporada': 1,
                                    'equipo_usuario_id': e['mi_equipo'].id, 'liga_usuario_id': e['liga'].tipo,
                                    'datos_carrera': e['datos_carrera']})
    ruta = os.path.join(os.environ.get('TMPDIR', '.'), 'album_prueba.json')
    save.guardar_partida(estado, ruta)
    cargado = save.cargar_partida(ruta)
    assert cargado.datos_carrera['album'] == antes
    mi = next(x for x in cargado.ligas[0].equipos if x.id == e['mi_equipo'].id)
    e2 = {'liga': cargado.ligas[0], 'mi_equipo': mi, 'temporada': 1, 'datos_carrera': cargado.datos_carrera}
    A.vincular(e2)
    assert e2['datos_carrera']['album'] == antes


def test_partida_vieja():
    e = estado_carrera()
    mi, otro = e['mi_equipo'], e['liga'].equipos[1]
    e['temporada'] = 3
    j = _titular(e)
    j.partidos_jugados, j.goles, j.asistencias, j.promedio_nota = 6, 4, 2, 7.0
    e['historial'] = [{'temporada': 1, 'equipo': mi.nombre, 'pos': 1}, {'temporada': 2, 'equipo': mi.nombre, 'pos': 5}]
    e['datos_carrera']['historial_pases'] = [
        {'temporada': 2, 'jornada': 1, 'jugador': "Vendido Antiguo", 'posicion': 'DEL', 'media': 80,
         'de': mi.nombre, 'a': otro.nombre, 'monto': 9_000_000, 'propio': True},
        {'temporada': 2, 'jornada': 1, 'jugador': "Ajeno Total", 'posicion': 'DEF', 'media': 70,
         'de': otro.nombre, 'a': "Tercero", 'monto': 1, 'propio': False}]
    lista = A.jugadores(e)
    nombres = {f['n']: (f, r) for _k, f, r in lista}
    assert len(lista) == len(mi.jugadores) + 1 and "Ajeno Total" not in nombres
    vendido, r = nombres["Vendido Antiguo"]
    assert r['pj'] == 0 and r['venta'] == 9_000_000 and vendido['tit'] == []       # no se sabe cuándo llegó
    mio, rm = nombres[j.nombre_completo]
    assert (rm['pj'], rm['g'], rm['a']) == (6, 4, 2) and mio['tit'] == ['1:liga']
    assert len(A.jugadores(e)) == len(lista)


def test_quince_temporadas_pesan_poco():
    e = _nuevo()
    mi = e['mi_equipo']
    for t in range(1, 16):
        e['temporada'] = t
        _jugar(e, 2)
        for k in range(5):                                   # cinco salen y cinco llegan cada año
            j = mi.jugadores[-1 - k]
            j.id, j.nombre, j.apellido = 800000 + t * 10 + k, "Fichaje", f"Del año {t} número {k}"
        A.vincular(e); A.sincronizar(e)
        A.cerrar_temporada(e, t, {})
    peso = len(json.dumps(e['datos_carrera']['album'], ensure_ascii=False, indent=2).encode())
    print(f"  álbum tras 15 temporadas: {len(e['datos_carrera']['album']['jugadores'])} fichas, {peso // 1024} KB")
    assert peso < 250_000


def _frame(e, *eventos):
    from alpha_football.ui import navegacion
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    navegacion.empezar()
    r = AS.render(screen, e)
    navegacion.terminar(screen, e, 'album_screen')
    return r


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0)


def _clic(r, boton=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=boton, pos=r.center)


def test_pantalla_vacia_y_llena():
    from alpha_football.ui import ayuda, atajos, salto_rapido, league_screen as L, hub_tarjetas as H
    e = _nuevo()
    for k, tab in ((pygame.K_1, 'leyendas'), (pygame.K_2, 'jugadores'), (pygame.K_3, 'temporadas')):
        assert _frame(e, _tecla(k)) is None and e['album_tab'] == tab
    _jugar(e, 3)
    e.pop('_album_vista')
    _frame(e, _tecla(pygame.K_1))
    _frame(e, _clic(pygame.Rect(AS.rect_podio(0).x + 40, AS.rect_podio(0).y + 90, 2, 2)))
    assert e.get('album_ficha') and ayuda.items('album_screen', e)
    primero = e['album_ficha']
    _frame(e, _tecla(pygame.K_RIGHT))
    assert e['album_ficha'] != primero
    _frame(e, _tecla(pygame.K_ESCAPE))
    assert not e.get('album_ficha')
    _frame(e, _tecla(pygame.K_2))
    _frame(e, _clic(AS.R_TABLA, 5))
    assert e['album_scroll'] == 3
    for k in (pygame.K_f, pygame.K_f, pygame.K_f, pygame.K_f, pygame.K_s, pygame.K_c, pygame.K_c,
              pygame.K_PAGEDOWN, pygame.K_DOWN, pygame.K_RETURN):
        _frame(e, _tecla(k))
    assert e.get('album_ficha')
    _frame(e, _clic(AS.R_CERRAR))
    _frame(e, _tecla(pygame.K_3))
    assert ayuda.items('album_screen', e)
    assert _frame(e, _tecla(pygame.K_ESCAPE)) == 'league_screen'
    import main                                       # al final: cambia pygame.event.get
    assert 'album_screen' in main.nombres_pantallas() and 'Ficha' in atajos.texto('album_screen', e)
    assert any(p[2] == 'album_screen' for p in salto_rapido.PANTALLAS)
    assert any(t[2] == 'album_screen' for t in L.TARJETAS['oficina'])
    assert H.datos(e, ['album_screen'])['album_screen'][0] == str(len(e['mi_equipo'].jugadores))


if __name__ == '__main__':
    for nombre, prueba in list(globals().items()):
        if nombre.startswith('test_') and callable(prueba):
            prueba()
            print(f"  {nombre}: OK")
