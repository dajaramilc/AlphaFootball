"""Cerrar el juego a mitad de un partido deja la carrera como estaba antes de empezarlo."""
import copy, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import test_control_pantallas as T   # noqa: E402 (arma pygame)
import pygame
import main as juego
from alpha_football import charla, formaciones as F, save

GUARDADO = []
save.guardar_en_slot = lambda estado, n, nombre, *a, **k: GUARDADO.append(json.loads(json.dumps(estado.to_dict(), default=str)))


def _guardar(e):
    juego.guardar_al_salir(e)
    return GUARDADO.pop()


def _distinto(a, b, ruta=''):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in a.keys() | b.keys() for x in _distinto(a.get(k), b.get(k), f'{ruta}/{k}')]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (p, q) in enumerate(zip(a, b)) for x in _distinto(p, q, f'{ruta}/{i}')]
    return [] if a == b else [(ruta, str(a)[:60], str(b)[:60])]


def _jugar_hasta(e, minuto):
    for _ in range(900):
        e['sim_last_tick'], e['sim_pausa_hasta'], e['sim_flash_goles'], e['sim_cambio_forzado'] = -10 ** 6, 0, 0, None
        e.pop('sim_entrada', None)
        if e.get('sim_estado') == 'medio_tiempo':
            e['sim_charla'] = None
            T.cuadro(e, [T.tecla(pygame.K_RETURN)])
        else:
            T.cuadro(e)
        if e['sim_minuto'] >= minuto:
            return
    raise AssertionError(e['sim_minuto'])


def test_liga():
    e = T.con_partido()
    e['slot_activo'] = 1
    eq, alin = e['mi_equipo'], e['alineacion_activa']
    F.normalizar_convocados(alin, eq.jugadores)
    charla._datos(e)['ultimos'].append('calmar')
    T.abrir('match_screen', e)                   # al entrar se completan dorsales y técnicos: la referencia es el pitazo
    foto = e['sim_alin_partido']
    e['sim_alin_partido'] = {**foto, 'charlas': copy.deepcopy(foto['charlas'])}
    antes = _guardar(e)
    e['sim_alin_partido'] = foto
    _jugar_hasta(e, 60)
    F.intercambiar(alin, ('campo', 9), ('banco', 3))           # cambios, táctica, cobradores y charla en vivo
    alin.formacion, eq.mentalidad, eq.estilo_dt = '3-5-2', 'todo_o_nada', 'bielsismo'
    eq.ordenes, eq.cobra_libres = {'presion': 'alta'}, eq.jugadores[4].id
    charla._datos(e)['ultimos'].append('exigir')
    malo = _distinto(antes, _guardar(e))
    assert not malo, malo[:12]
    assert not e['partido_actual'].jugado
    print("  test_liga: OK")


def test_ya_terminado():
    """Con el partido cerrado no hay nada que deshacer: el resultado se guarda."""
    from alpha_football.ui import match_screen as MS
    e = T.con_partido()
    e['slot_activo'] = 1
    T.abrir('match_screen', e)
    _jugar_hasta(e, e['sim_fin'])
    for _ in range(4):
        T.cuadro(e)
    assert e['partido_actual'].jugado and not MS.deshacer(e)
    print("  test_ya_terminado: OK")


if __name__ == '__main__':
    test_liga()
    test_ya_terminado()
    print("OK test_cerrar_en_partido")
