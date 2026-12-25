"""La pantalla del tamaño del club y los sitios donde sale el escalón: teclado, clics, partidas nuevas y con historia."""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
import pygame; pygame.init()
screen = pygame.display.set_mode((1280, 720))
from test_crecimiento import _cierre, _e as _base   # noqa: E402  (deja save.guardar_en_slot sin efecto)
import main   # noqa: E402
from alpha_football import crecimiento as CR, noticias as N
from alpha_football.ui import atajos, ayuda, crecimiento_screen as CS, laminas as L, manga as M, navegacion as NAV
from alpha_football.ui import objetivos_screen, ofertas_dt_screen, paginas_temporada as PT, salto_rapido

screen = pygame.display.set_mode((1280, 720))
NOMBRE = 'crecimiento_screen'


def _e(tipo='premier', idx=4, estrellas=None, cierres=()):
    e = _base(tipo, idx)
    e.update(animaciones=False, nav_raton=True, current_screen=NOMBRE)
    if estrellas is not None:
        e['mi_equipo'].estrellas = estrellas
    for t, (puesto, resultado) in enumerate(cierres, 1):
        _cierre(e, puesto, t, resultado)
    return e


def _cuadro(e, *evs):
    main._cached_frame_events = NAV.procesar(e, list(evs), NOMBRE)      # main.py reparte los eventos por cuadro
    NAV.empezar()
    destino = CS.render(screen, e)
    NAV.terminar(screen, e, NOMBRE)
    return destino


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='')


def _clic(p):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=p)



LARGA = ((1, 'superado'), (1, 'superado'), (2, 'cumplido'), (12, 'fallado'), (12, 'fallado'))


def test_esta_registrada_y_se_llega_a_ella():
    assert main.MODULOS_PANTALLA[NOMBRE] == 'alpha_football.ui.crecimiento_screen'
    from alpha_football.ui import league_screen
    assert any(t[2] == NOMBRE for t in league_screen.TARJETAS['oficina'])
    assert any(p[2] == NOMBRE for p in salto_rapido.PANTALLAS)
    e = _e()
    for v in ('pilares', 'historia', 'liga'):
        e['crece_vista'] = v
        assert len(ayuda.AYUDA[NOMBRE](e)) >= 4 and "Vista" in atajos.texto(NOMBRE, e)


def test_vistas_y_pilares_con_clics():
    for e in (_e(), _e(cierres=LARGA), _e('betplay', 3, 2.02), _e('laliga', 0, 4.95), _e(cierres=LARGA * 5)):
        assert _cuadro(e) is None
        for i, clave in enumerate(CR.PILARES):
            assert _cuadro(e, _clic(CS.rect_pilar(i).center)) is None and e['crece_pilar'] == i
            assert _cuadro(e, _clic(CS.R_IR.center)) == CS.DESTINO[clave][0] in main.MODULOS_PANTALLA
        for clave, _t, r in CS.rects_vistas():
            assert _cuadro(e, _clic(r.center)) is None and e['crece_vista'] == clave
            _cuadro(e)
        _cuadro(e, _clic(CS.rect_club(0).center))
        assert e['crece_club'] == 0
        e['crece_vista'] = 'historia'
        n = len(CS.torres(CR.info(e)))
        _cuadro(e, _clic(CS.rect_torre(0, n).center))
        assert e['crece_torre'] == 0
        assert _cuadro(e, _clic(M.R_VOLVER.center)) == 'league_screen'


def test_teclado():
    e = _e(cierres=LARGA)
    e.update(crece_pilar=4, nav_raton=False)
    NAV.enfocar(CS.rect_pilar(4))                        # el foco es del módulo: queda donde lo dejó la prueba anterior
    _cuadro(e)
    vistos = {4}
    for _ in range(4):
        assert _cuadro(e, _tecla(pygame.K_LEFT)) is None and _cuadro(e) is None
        vistos.add(e.get('crece_pilar'))
    assert vistos == set(range(5)), vistos
    assert _cuadro(e, _tecla(pygame.K_i)) == CS.DESTINO[CR.PILARES[e['crece_pilar']]][0]
    for espera in ('historia', 'liga', 'pilares'):
        _cuadro(e, _tecla(pygame.K_TAB))
        assert e['crece_vista'] == espera
    _cuadro(e, _tecla(pygame.K_2))
    ultima = len(CS.torres(CR.info(e))) - 1
    _cuadro(e, _tecla(pygame.K_LEFT))
    assert e['crece_torre'] == ultima - 1
    _cuadro(e, _tecla(pygame.K_3))
    for _ in range(30):
        _cuadro(e, _tecla(pygame.K_DOWN))
    assert e['crece_club'] == len(e['liga'].equipos) - 1
    assert _cuadro(e, _tecla(pygame.K_ESCAPE)) == 'league_screen'


def test_datos_vacios_o_raros():
    assert _cuadro({}) == 'league_screen'
    e = _e()
    e['datos_carrera'].pop('crecimiento', None)
    e.update(crece_vista='nada', crece_pilar=99, crece_torre='x', crece_club=-4)
    for v in ('nada', 'historia', 'liga'):
        e['crece_vista'] = v
        assert _cuadro(e) is None


def test_la_entrada_no_se_repite_al_cambiar_de_pilar():
    e = _e()
    e['animaciones'] = True
    _cuadro(e)
    inicio = e['_crece_t0']
    _cuadro(e, _tecla(pygame.K_RIGHT))
    _cuadro(e, _tecla(pygame.K_TAB))
    assert e['_crece_t0'] == inicio


def test_pagina_del_cierre_proyecta_y_luego_confirma():
    e = _e(estrellas=3.15)
    d = PT.resumen(e)
    assert d['tamano']['proyeccion'] and d['tamano']['total'] == CR.info(e)['va'] and len(d['tamano']['pilares']) == 5
    assert len(PT.crear('tamano', d)) > 4
    hecho = _cierre(e, 1, 1, 'superado')['mio']
    d['tamano'] = PT.tamano_cerrado(hecho, d['tamano'])
    assert not d['tamano']['proyeccion'] and d['tamano']['esc'] == CR.escalon(e['mi_equipo'])
    assert [p[3] for p in d['tamano']['pilares']] == [hecho['pilares'][k] for k in CR.PILARES]
    assert len(PT.crear('tamano', d)) > 4


def test_la_noticia_usa_sus_laminas():
    e = _e()
    for categoria, laminas in zip(('ascenso', 'crisis'), N.LAMINAS_ESCALON):
        salen = {N.publicar(e, 'escalon', f"Prueba {i}", "x", equipos=[e['mi_equipo']], categoria=categoria)['lamina'] for i in range(len(laminas))}
        assert salen == set(laminas), salen
    n = N.lista(e)[0]
    assert N.etiqueta(n) == "CAMBIO DE TAMAÑO"
    for nombre in sum(N.LAMINAS_ESCALON, ()):
        for talla in ('p', 'm', ''):
            assert L.dibujar(nombre, dict(n['lamina_datos'], estadio=talla), 384, 240, 3).get_size() == (384, 240)


def test_ofertas_de_dt_nuevas_y_viejas():
    e = _e()
    r = e['liga'].equipos[2]
    oferta = {'club_id': r.id, 'club': r.nombre, 'liga': e['liga'].nombre, 'media': 80.0, 'objetivo': "Quedar entre los 4 primeros",
              'presupuesto': 1000000, 'temporada': 1, 'vence': 9}
    dichos, etiqueta = [], M.etiqueta
    M.etiqueta = lambda s, t, *a, **k: (dichos.append(t), etiqueta(s, t, *a, **k))[1]
    try:
        for extra in ({'escalon': 5}, {}):
            e['datos_carrera']['oferta_dt'] = dict(oferta, **extra)
            main._cached_frame_events = []
            ofertas_dt_screen.render(screen, e)
    finally:
        M.etiqueta = etiqueta
    assert [t for t in dichos if t.startswith('Club ')] == ["Club gigante", f"Club {CR.texto(r).lower()}"], dichos


def test_objetivos_dicen_por_que_piden_eso():
    from alpha_football import directiva
    e = _e()
    directiva.definir_objetivo(e)
    main._cached_frame_events = []
    dichos, texto = [], M.texto
    M.texto = lambda s, t, *a, **k: (dichos.append(str(t)), texto(s, t, *a, **k))[1]
    try:
        objetivos_screen.render(screen, e)
        assert any("según el tamaño del club" in t or "Piden por el nombre" in t for t in dichos), dichos
    finally:
        M.texto = texto


if __name__ == '__main__':
    pruebas = [f for n, f in list(globals().items()) if n.startswith('test_')]
    fallos = 0
    for f in pruebas:
        try:
            f(); print(f"  {f.__name__}: OK")
        except Exception as ex:
            import traceback; traceback.print_exc()
            fallos += 1; print(f"  {f.__name__}: FAIL - {ex}")
    print(f"\n{len(pruebas) - fallos}/{len(pruebas)} tests pasaron")
    sys.exit(1 if fallos else 0)
