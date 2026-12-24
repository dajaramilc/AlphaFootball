"""Regresiones finales antes del ejecutable: comprador exterior, filas de gol, premios de copa, penales y cierre."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
random.seed(1223)

from alpha_football import save
save.guardar_en_slot = lambda *a, **k: None          # los tests no tocan los slots reales
from test_revision_v291 import estado_carrera   # noqa: E402
from alpha_football import market, contraofertas as CO, traspasos_pendientes as TP
from alpha_football import directiva, competiciones as CP
from alpha_football.mercado_ia import ligas_de_la_partida
from alpha_football.ui import copa_screen, match_screen, prepartido_screen


def _clubes_vivos(e):
    return [eq for liga, _t, _d in ligas_de_la_partida(e) for eq in liga.equipos]


def _oferta_de_club_vivo():
    e = estado_carrera('betplay'); mi = e['mi_equipo']
    vivos = {c.nombre: c for c in _clubes_vivos(e)}
    for semilla in range(200):
        of = market.crear_oferta_exterior(mi, e, rng=random.Random(semilla), prob=1.0)
        if of and of['comprador'].nombre in vivos:
            return e, of, vivos[of['comprador'].nombre]
    raise AssertionError("ningún comprador exterior está en las ligas de la partida")


def test_venta_exterior_inmediata_llega_al_club_vivo():
    e, of, vivo = _oferta_de_club_vivo()
    assert of['comprador'] is vivo, "el comprador es una copia suelta del club"
    _aceptar(e, of)
    assert of['jugador'] in vivo.jugadores and of['jugador'] not in e['mi_equipo'].jugadores
    print("  test_venta_exterior_inmediata_llega_al_club_vivo: OK")


def _aceptar(e, of):
    from alpha_football.ui import ofertas_screen
    abierto = TP.mercado_abierto
    TP.mercado_abierto = lambda estado: True
    try:
        ofertas_screen._aceptar(e, of)
    finally:
        TP.mercado_abierto = abierto


def test_venta_exterior_diferida_llega_al_club_vivo():
    from alpha_football.ui import ofertas_screen
    e, of, vivo = _oferta_de_club_vivo()
    abierto = TP.mercado_abierto
    try:
        TP.mercado_abierto = lambda estado: False
        ofertas_screen._aceptar(e, of)
        assert TP._pendientes(e), "la venta quedó pendiente"
        TP.mercado_abierto = lambda estado: True
        TP.ejecutar(e)
    finally:
        TP.mercado_abierto = abierto
    assert of['jugador'] in vivo.jugadores and of['jugador'] not in e['mi_equipo'].jugadores
    print("  test_venta_exterior_diferida_llega_al_club_vivo: OK")


def test_el_propio_club_nunca_oferta():
    e = estado_carrera('betplay'); mi = e['mi_equipo']
    otro = estado_carrera('premier')['mi_equipo']
    import copy
    propio = copy.copy(otro); propio.nombre = mi.nombre
    e['_pool_internacional'] = [(j, propio, 'premier') for j in propio.jugadores]
    assert market.crear_oferta_exterior(mi, e, rng=random.Random(1), prob=1.0) is None
    print("  test_el_propio_club_nunca_oferta: OK")


def _correr_evento_en_vivo(tipo, detalle):
    """Un amistoso en vivo donde en el minuto 1 pasa `tipo`; devuelve el color del sello de su minuto."""
    e = estado_carrera()
    local, visitante = e['liga'].equipos[0], e['liga'].equipos[1]
    e.update(match_mode='amistoso', amis_local=local, amis_visitante=visitante, partido_actual=None)
    pygame.event.clear()
    match_screen.render(screen, e)
    e['sim_eventos'] = [{'minuto': 1, 'tipo': tipo, 'detalle': detalle, 'equipo_id': local.id, 'lado': 'l',
                         'jugador': local.jugadores[9], '_aplicado': True}]
    e.update(sim_minuto=0, sim_last_tick=-100_000, sim_speed=1, sim_pausa_hasta=0)
    match_screen.render(screen, e)
    e.update(sim_speed=10 ** 9, sim_flash_goles=0)
    match_screen.render(screen, e)
    assert e['sim_comentarios'], "no se escribió el comentario"
    from alpha_football.ui import partido_visual
    r = partido_visual.r_sello_vivo()
    return tuple(screen.get_at((r.x + 4, r.y + 4)))[:3]


def test_fila_de_gol_en_verde():
    assert _correr_evento_en_vivo('gol', "¡Golazo de prueba!") == (255, 255, 255)      # papel sobre la tira
    assert _correr_evento_en_vivo('caotico', "Un perro en la cancha") == (179, 0, 36)   # rojo
    print("  test_fila_de_gol_en_verde: OK")


def test_volver_a_un_club_no_cobra_dos_veces():
    e = estado_carrera(); a = e['mi_equipo']
    copa_screen.iniciar_copas_temporada(e, forzar=True)
    copa_screen.cobrar_premios_copa(e)
    assert CP.tipo_copa_user(e), "el club del test juega copa"
    b = next(c for c in e['liga'].equipos if c is not a
             and any(x['nombre'] == c.nombre for x in CP.copa(e, CP.tipo_copa_user(e))['clubes']))
    directiva.cambiar_de_club(e, b); copa_screen.cobrar_premios_copa(e)
    directiva.cambiar_de_club(e, a)
    saldo = a.balance
    assert copa_screen.cobrar_premios_copa(e) == 0 and a.balance == saldo
    print("  test_volver_a_un_club_no_cobra_dos_veces: OK")


def test_lesionados_y_expulsados_no_patean():
    e = estado_carrera(); eq = e['mi_equipo']
    orden = sorted(eq.jugadores, key=lambda j: -j.penales)
    lesionado, expulsado, tocado = orden[0], orden[1], orden[2]
    lesionado.lesion_dias = 10

    class Ctx:
        fuera = {id(expulsado), id(tocado)}
    aptos = match_screen.aptos_penales(eq, Ctx())
    assert not {id(lesionado), id(expulsado), id(tocado)} & {id(j) for j in aptos} and len(aptos) >= 5
    e.update(sim_ctx=Ctx(), sim_goles_l=1, sim_goles_v=1)
    match_screen._menu_penales(screen, e, eq, (0, 0), None)
    elegidos = {id(eq.jugadores[i]) for i in e['sim_penales_sel']}
    assert not {id(lesionado), id(expulsado), id(tocado)} & elegidos
    print("  test_lesionados_y_expulsados_no_patean: OK")


def test_cerrar_en_el_resultado_no_lo_deja_para_el_siguiente():
    e = estado_carrera()
    local, visitante = e['liga'].equipos[0], e['liga'].equipos[1]
    e.update(match_mode='amistoso', amis_local=local, amis_visitante=visitante, partido_actual=None)
    prepartido_screen._simular_instantaneo(e, local, visitante)
    assert e.get('prepartido_resultado')
    pygame.event.clear(); pygame.event.post(pygame.event.Event(pygame.QUIT))
    assert prepartido_screen.render(screen, e) == 'menu'
    assert not e.get('prepartido_resultado') and not e.get('postpartido')
    print("  test_cerrar_en_el_resultado_no_lo_deja_para_el_siguiente: OK")


if __name__ == '__main__':
    fallos = 0
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f) and f.__module__ == '__main__':
            try:
                f()
            except Exception as ex:
                fallos += 1
                print(f"  {nombre}: FALLA {type(ex).__name__}: {ex}")
    sys.exit(1 if fallos else 0)
