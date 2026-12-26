"""Regresiones: ofertas de un ya vendido, venta diferida caída, edad vacía e IMPORTAR en el editor."""
import sys, os, json, random, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
random.seed(1223)

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None          # los tests no tocan los slots reales
from test_revision_v291 import estado_carrera   # noqa: E402
from alpha_football import contraofertas as CO, correo as C, finanzas as F, mercado_ia as M, traspasos_pendientes as TP
from alpha_football.models import Jugador
from alpha_football.ui import edit_screen as E


def _con_mercado(abierto, fn):
    original = TP.mercado_abierto
    TP.mercado_abierto = lambda estado: abierto
    try:
        return fn()
    finally:
        TP.mercado_abierto = original


def _oferta(e, j):
    return {'jugador': j, 'comprador': e['liga'].equipos[1], 'monto': 1_000_000}


def test_venta_forzada_borra_sus_ofertas():
    assert not hasattr(F, 'vender_mejor')          # reemplazada por rescate.py
    for abierto in (True, False):
        e = estado_carrera(); mi = e['mi_equipo']
        estrella = max(mi.jugadores, key=F._valor)
        otro = next(j for j in mi.jugadores if j is not estrella)
        of_e = _oferta(e, estrella)
        e['ofertas_recibidas'] = [of_e, _oferta(e, estrella), _oferta(e, otro)]
        _con_mercado(abierto, lambda: CO.vender(e, of_e))
        assert [o['jugador'] for o in e['ofertas_recibidas']] == [otro], abierto
    print("  test_venta_forzada_borra_sus_ofertas: OK")


def test_pago_de_clausula_borra_sus_ofertas():
    e = estado_carrera(); mi = e['mi_equipo']
    for j in mi.jugadores:
        j.clausula = 0
    j = mi.jugadores[5]
    j.clausula, j.personalidad = 1_000_000, 'mercenario'
    e['ofertas_recibidas'] = [_oferta(e, j)]
    assert M.pago_clausulas(e, rng=random.Random(1), prob=1.0)['jugador'] is j
    assert e['ofertas_recibidas'] == []
    print("  test_pago_de_clausula_borra_sus_ofertas: OK")


def test_venta_diferida_sin_jugador_devuelve_el_dinero_y_avisa():
    e = estado_carrera(); mi = e['mi_equipo']; j = mi.jugadores[5]; comp = e['liga'].equipos[1]
    comp.balance = 50_000_000
    saldo, libro, caja = mi.balance, F.libro(e)['ventas'], comp.balance
    assert _con_mercado(False, lambda: CO.vender(e, _oferta(e, j)))
    F.quitar_de_plantilla(mi, j)                       # se retiró antes de que abriera el mercado
    correos = len(C.bandeja(e))
    _con_mercado(True, lambda: TP.ejecutar(e))
    assert (mi.balance, F.libro(e)['ventas'], comp.balance) == (saldo, libro, caja)
    assert len(C.bandeja(e)) == correos + 1
    print("  test_venta_diferida_sin_jugador_devuelve_el_dinero_y_avisa: OK")


def _jugador():
    return Jugador(nombre='Ana', apellido='Prueba', posicion='MED', ataque=70, defensa=70, fisico=70,
                   tecnica=70, mental=70, id=1, edad=27).to_dict()


def _frame(estado, *eventos):
    pygame.event.clear()
    for ev in eventos:
        pygame.event.post(ev)
    E.render(screen, estado)


def _clic(rect):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0)


def test_borrar_la_edad_no_guarda_cero():
    j = _jugador()
    estado = {'edited_db': {'premier': [{'nombre': 'X', 'balance': 1, 'jugadores': [j]}]},
              'edit_seccion': 'jugadores', 'edit_liga_sel': 'premier', 'edit_jugador_idx': 0}
    _frame(estado, _clic(E.R_J_EDAD))
    _frame(estado, _tecla(pygame.K_BACKSPACE), _tecla(pygame.K_BACKSPACE))
    _frame(estado, _tecla(pygame.K_RETURN))
    assert j['edad'] == E.EDAD_MINIMA
    # guardar con el campo todavía abierto tampoco deja 0; el DT libre conserva su 0 = al azar
    libre, dt = dict(_jugador(), edad=0), {'nombre': 'DT', 'edad': 0}
    E.sanear_edades({'_libres': [libre], '_dts_libres': [dt], '_ligas': {}})
    assert libre['edad'] == E.EDAD_MINIMA and dt['edad'] == 0
    print("  test_borrar_la_edad_no_guarda_cero: OK")


def test_importar_completa_la_base_como_la_carga_del_disco():
    j = _jugador(); j.pop('potencial', None)
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = os.path.join(carpeta, 'base.json')
        with open(ruta, 'w', encoding='utf-8') as f:
            json.dump({'premier': [{'nombre': 'X', 'balance': 1, 'jugadores': [j]}]}, f)
        estado = {'edited_db': {}, 'edit_filepath': ruta, 'edit_seccion': 'jugadores'}
        _frame(estado, _clic(E.R_IMPORTAR))
    db = estado['edited_db']
    assert db['champions'] and db['libertadores'] and db['segunda_premier']
    assert db['premier'][0]['nombre'] == 'X' and db['premier'][0]['jugadores'][0]['potencial'] >= 70
    print("  test_importar_completa_la_base_como_la_carga_del_disco: OK")


if __name__ == '__main__':
    for nombre, fn in list(globals().items()):
        if nombre.startswith('test_'):
            fn()
    print("OK")
