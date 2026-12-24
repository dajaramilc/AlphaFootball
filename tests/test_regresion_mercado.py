"""Regresiones de la zona de mercado y dinero: contraofertas, liberar, traspasos diferidos y libres tras cargar."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
random.seed(1223)

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None          # los tests no tocan los slots reales
from test_revision_v291 import estado_carrera   # noqa: E402
from alpha_football import contraofertas as CO, finanzas as F, negociacion as N, traspasos_pendientes as TP


def _oferta_sin_jugador():
    """Oferta que quedó colgada de un jugador que ya no está (venta forzada, cláusula pagada)."""
    e = estado_carrera(); mi = e['mi_equipo']; j = mi.jugadores[5]
    of = {'jugador': j, 'comprador': e['liga'].equipos[1], 'monto': 1_000_000, 'tope': 2_000_000}
    e['ofertas_recibidas'] = [of]
    F.quitar_de_plantilla(mi, j)
    return e, of


def test_contraoferta_sin_venta_no_dice_que_acepta():
    e, of = _oferta_sin_jugador(); saldo = e['mi_equipo'].balance
    resultado, _msg = CO.contraofertar(e, of, 1_500_000)
    assert resultado == 'rechazada' and e['ofertas_recibidas'] == [] and e['mi_equipo'].balance == saldo
    print("  test_contraoferta_sin_venta_no_dice_que_acepta: OK")


def test_liberar_no_deja_la_plantilla_sin_porteros():
    e = estado_carrera(); mi = e['mi_equipo']
    for p in [x for x in mi.jugadores if x.posicion == 'POR']:
        assert N.liberar_jugador(e, p)[0]
        assert p not in mi.jugadores
    assert sum(x.posicion == 'POR' for x in mi.jugadores) >= F.MINIMO_POR_POSICION['POR']
    assert len(mi.jugadores) >= F.PLANTILLA_MINIMA
    print("  test_liberar_no_deja_la_plantilla_sin_porteros: OK")


def _abrir_mercado_y_ejecutar(e):
    original = TP.mercado_abierto
    TP.mercado_abierto = lambda estado: True
    try:
        TP.ejecutar(e)
    finally:
        TP.mercado_abierto = original


def test_la_devolucion_de_un_fichaje_caido_queda_en_el_libro():
    e = estado_carrera(); mi = e['mi_equipo']
    e['datos_carrera']['traspasos_pendientes'] = [{'tipo': 'compra', 'jugador': 'No Existe', 'jugador_id': 1,
        'origen': e['liga'].equipos[1].nombre, 'destino': mi.nombre, 'monto': 500_000}]
    F.registrar(e, 'fichajes', 500_000)
    saldo = mi.balance
    _abrir_mercado_y_ejecutar(e)
    assert mi.balance == saldo + 500_000 and F.libro(e)['fichajes'] == 0
    assert F.transacciones(e)[0]['importe'] == 500_000
    print("  test_la_devolucion_de_un_fichaje_caido_queda_en_el_libro: OK")


def test_el_internacional_fichado_con_mercado_cerrado_no_reaparece():
    e = estado_carrera()
    club, _ = N.clubes_internacionales(e)[0]; j = club.jugadores[0]
    TP.diferir_compra(e, j, club, 1000)
    _abrir_mercado_y_ejecutar(e)
    assert j in e['mi_equipo'].jugadores
    assert [club.nombre, j.nombre_completo] in e['datos_carrera'].get('fichados_intl', [])
    print("  test_el_internacional_fichado_con_mercado_cerrado_no_reaparece: OK")


def test_el_libre_de_relleno_en_analisis_sigue_tras_cargar():
    e = estado_carrera(); N.asegurar_agentes_libres(e)
    x = next(j for j in e['free_agents_list'] if not getattr(j, 'fin_de_contrato', False))
    e.pop('free_agents_list'); N.cargar_libres(e)              # como al cargar la partida
    j, _club, motivo = CO._ubicar_contrato(e, {'modo': 'fichaje', 'club_id': None, 'jugador_id': x.id,
                                               'jugador': x.nombre_completo, 'temporada': e.get('temporada', 1)})
    assert motivo is None and j.nombre_completo == x.nombre_completo
    print("  test_el_libre_de_relleno_en_analisis_sigue_tras_cargar: OK")


if __name__ == '__main__':
    tests = [v for k, v in list(globals().items()) if k.startswith('test_')]
    ok = 0
    for t in tests:
        try:
            t(); ok += 1
        except Exception as ex:
            print(f"  {t.__name__}: FAIL - {ex!r}")
    print(f"\n{ok}/{len(tests)} tests pasaron")
    sys.exit(0 if ok == len(tests) else 1)
