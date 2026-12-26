# -*- coding: utf-8 -*-
"""
Las pantallas de Negociaciones por dentro: Negociar, Favoritos, Ofertas, Historial, Ojeador y la mesa. Vacías, con uno, con pocos y con
cuarenta: ningún texto chico, fuera de la pantalla ni recortado, ningún botón encima de otro, y cada jugador abre su ficha.
Uso: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tests/test_negociaciones_mundo.py
"""
import os
import sys
import time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]

import pygame                                                                     # noqa: E402

import test_auditoria_logica as A                                                 # noqa: E402
import test_control_pantallas as T                                                # noqa: E402
from alpha_football import market, negociacion as N                               # noqa: E402
from alpha_football.ui import (buscador_screen as B, favoritos_screen as FV, historial_pases_screen as H, manga as M, mercado_comun as MC,   # noqa: E402
                               navegacion, negociacion_screen as NS, ofertas_screen as OF, ojeador_screen as OJ, vinetas)

LARGO = "Wolverhampton Metropolitano W"
_texto = M.texto
escritos = []


def _espia(screen, t, pos, px=18, estilo='texto', color=M.TINTA, ancla='topleft', ancho=None, minimo=13):
    r = _texto(screen, t, pos, px, estilo, color, ancla, ancho, minimo)
    if screen.get_size() == (1280, 720) and str(t).strip():
        escritos.append((str(t), pygame.Rect(r), ancho is None or not M.caber(str(t), int(ancho), px, estilo, minimo)[0].endswith('…')
                         or str(t).endswith('…')))
    return r


def carrera():
    e = A._base('premier', 1)
    e.pop('contrato_modo', None)
    market.ACTIVE_ESTADO = e
    e['animaciones'] = False
    e['datos_carrera'].setdefault('momentos', {'lista': [], 'cola': [], 'n': 0})['cola'] = []
    return e


def cuadro(e, evs=()):
    d = T.cuadro(e, evs)
    if d:
        e['current_screen'] = d
    return d


def clic(e, pos):
    return cuadro(e, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=tuple(pos))])


def tecla(e, k):
    return cuadro(e, [T.tecla(k)])


def abrir(e, pantalla):
    e['current_screen'] = pantalla
    e.pop('ficha_mercado', None)
    T.NAV.reiniciar()
    cuadro(e)


def limpia(e, que):
    """Un cuadro de la pantalla: nada chico, cortado, fuera ni encimado."""
    escritos.clear()
    M.texto = _espia
    try:
        cuadro(e)
    finally:
        M.texto = _texto
    assert escritos, que
    for t, r, completo in escritos:
        if r.y >= 696:                                                            # la barra de teclas
            continue
        assert r.left >= 0 and r.right <= 1280 and r.top >= -8, f"{que}: «{t}» se sale: {r}"
        assert r.bottom <= 702, f"{que}: «{t}» pisa la barra de teclas: {r}"
        assert completo, f"{que}: «{t}» sale recortado"
    blancos = [b['rect'] for b in navegacion.blancos()]
    for i, a in enumerate(blancos):
        for b in blancos[i + 1:]:
            c = a.clip(b)
            assert c.width * c.height <= 60 or a.contains(b) or b.contains(a), f"{que}: se pisan {a} y {b}"


def con_ficha(e, que):
    assert isinstance(e.get('ficha_mercado'), tuple) or e.get('ficha_mercado') is True, f"{que}: no abrió la ficha"
    cuadro(e)
    from alpha_football.ui import ayuda
    items = ayuda.AYUDA[e['current_screen']](e)
    assert items[0][1] == "Quién es", f"{que}: la ayuda no es la de la ficha"
    tecla(e, pygame.K_ESCAPE)
    assert not e.get('ficha_mercado'), f"{que}: Esc no la cierra"


def nombres_largos(e):
    """Un club y un jugador de los que no caben en ninguna parte."""
    pool = N.pool_buscador(e)
    for j, club, _et in (pool[0], pool[3]):
        club.nombre = LARGO
        j.nombre, j.apellido = "Juan Sebastián", "Fernández-Villaseñor Goicoechea"
    mio = max(e['mi_equipo'].jugadores, key=lambda j: j.overall)
    mio.nombre, mio.apellido = "Pierre-Emerick", "Fernández-Villaseñor Goicoechea"
    for k in ('busq_resultados', '_hist_base', '_fav_lista'):
        e.pop(k, None)


def ofertas(e, n):
    js, eqs = sorted(e['mi_equipo'].jugadores, key=lambda j: -j.overall), [q for q in e['liga'].equipos if q is not e['mi_equipo']]
    e['ofertas_recibidas'] = [dict(jugador=js[i % len(js)], comprador=eqs[i % len(eqs)], monto=int(3e5 * (i + 1) ** 2.2), exterior=i % 2 == 1)
                              for i in range(n)]
    e['oferta_sel'] = e['ofertas_ini'] = 0


def pases(e, n):
    pool, mi = N.pool_buscador(e), e['mi_equipo'].nombre
    e['datos_carrera']['historial_pases'] = [
        dict(temporada=1, jornada=1 + i % 20, fecha=f"2026-08-{1 + i % 28:02d}", jugador=pool[i][0].nombre_completo, posicion=pool[i][0].posicion, puesto='',
             media=pool[i][0].overall, de=LARGO if i % 5 == 0 else pool[i][1].nombre, a=mi if i % 7 == 0 else pool[i + 90][1].nombre,
             monto=i * 9_700_000 % 240_000_000, propio=i % 7 == 0) for i in range(n)]
    e.pop('_hist_base', None)


def test_negociar():
    e = carrera()
    nombres_largos(e)
    abrir(e, 'buscador_screen')
    limpia(e, "Negociar")
    r = B._rect_fila(2)
    clic(e, r.center)
    assert e['busq']['sel'] == 2 and not e.get('ficha_mercado'), "el primer clic solo elige"
    clic(e, r.center)
    con_ficha(e, "Negociar: segundo clic")
    clic(e, B.rect_ver_ficha().center)
    con_ficha(e, "Negociar: la foto")
    tecla(e, pygame.K_v)
    con_ficha(e, "Negociar: V")
    # cada filtro es una nota que se quita con un toque
    e['busq']['filtros'].update(pos='DEF', edad_max=24)
    e['busq']['buscado'] = True
    e.pop('busq_resultados', None)
    cuadro(e)
    limpia(e, "Negociar con filtros")
    notas = B._rects_chips(e['busq']['filtros'])
    assert [c for c, _t, _r in notas] == ['pos', 'edad']
    clic(e, notas[0][2].center)
    assert e['busq']['filtros']['pos'] == 'TODAS'
    # sin resultados: dice cuántos saldrían sin cada filtro
    e['busq']['filtros'].update(nombre='qqqq')
    e.pop('busq_resultados', None)
    cuadro(e)
    assert not e['busq_resultados']
    limpia(e, "Negociar sin resultados")
    clic(e, B.rects_sin_uno()[0].center)
    assert e['busq']['filtros']['nombre'] == '', "la nota grande quita el filtro que estorba"
    clic(e, B.R_FILTROS.center)
    limpia(e, "Negociar: filtros abiertos")


def test_favoritos():
    e = carrera()
    nombres_largos(e)
    abrir(e, 'favoritos_screen')
    limpia(e, "Favoritos vacío")
    clic(e, FV.rect_mirar(FV.rects_propuestas()[1], True).center)
    con_ficha(e, "Favoritos: propuesta")
    clic(e, FV.rects_seguir()[0].center)
    assert len(N._favs(e)) == 1
    cuadro(e)
    limpia(e, "Favoritos con uno")
    clic(e, FV.rects_seguir(False)[0].center)
    assert len(N._favs(e)) == 2, "las propuestas de la segunda fila también se siguen"
    pool = N.pool_buscador(e)
    for j, _c, _t in pool[40:400:9]:
        N.alternar_favorito(e, j)
    for i, foto in enumerate(N.fotos_favoritos(e).values()):
        foto.update(precio=int(foto['precio'] * (.5 + i % 4 * .4)), media=foto['media'] + i % 5 - 2, club=foto['club'] if i % 6 else LARGO)
    abrir(e, 'favoritos_screen')
    limpia(e, "Favoritos con cuarenta")
    f = FV._estado(e)
    f.update(sel=0, scroll=0)
    e['nav_raton'] = False                      # tras el ratón, la primera flecha solo muestra el foco
    cuadro(e)
    tecla(e, pygame.K_DOWN)
    assert f['sel'] == 3, "↓ baja una fila de tres"
    clic(e, FV.rect_tarjeta(3).center)
    con_ficha(e, "Favoritos: la tarjeta elegida")
    tecla(e, pygame.K_v)
    con_ficha(e, "Favoritos: V")


def test_ofertas():
    e = carrera()
    nombres_largos(e)
    e['liga'].equipos[1].nombre = LARGO
    abrir(e, 'ofertas_screen')
    limpia(e, "Ofertas vacío")
    clic(e, OF.rect_joya(2).center)
    con_ficha(e, "Ofertas: joya")
    for n in (1, 3, 40):
        ofertas(e, n)
        cuadro(e)
        limpia(e, f"Ofertas con {n}")
    clic(e, OF.R_FICHA.center)
    con_ficha(e, "Ofertas: la foto")
    tecla(e, pygame.K_v)
    con_ficha(e, "Ofertas: V")
    tecla(e, pygame.K_c)
    limpia(e, "Ofertas: contraoferta")
    abrir(e, 'ofertas_screen')
    e['contra_abierta'] = False
    e['ofertas_recibidas'] = []
    cuadro(e)
    clic(e, OF.R_VENDER.center)
    assert e['current_screen'] == 'plantilla_screen'


def test_historial():
    e = carrera()
    nombres_largos(e)
    abrir(e, 'historial_pases_screen')
    limpia(e, "Historial vacío")
    for n in (1, 3, 40):
        pases(e, n)
        cuadro(e)
        limpia(e, f"Historial con {n}")
    clic(e, H.rect_fila(4).center)
    assert e['hist_pases_sel'] == 4 and not e.get('ficha_mercado')
    clic(e, H.rect_fila(4).center)
    con_ficha(e, "Historial: el pase elegido")
    for k in (pygame.K_RETURN, pygame.K_v):
        e['nav_raton'] = True
        clic(e, H.rect_fila(4).center) if e['hist_pases_sel'] != 4 else None
        tecla(e, pygame.K_v if k == pygame.K_v else k)
        con_ficha(e, f"Historial: tecla {pygame.key.name(k)}")
    for r in H.R_CARAS:
        clic(e, r.center)
        con_ficha(e, "Historial: los más caros")
    # uno que ya se retiró: avisa y no falla
    e['datos_carrera']['historial_pases'][-1]['jugador'] = "Fulano Retirado"
    e.pop('_hist_base', None)
    e['hist_pases_sel'] = 0
    cuadro(e)
    tecla(e, pygame.K_v)
    assert not e.get('ficha_mercado') and "botines" in e['hist_pases_msg'][0]
    e['hist']['club'] = 'zzzz'
    cuadro(e)
    limpia(e, "Historial filtrado sin nada")
    clic(e, H.R_ACCION.center)
    assert e['hist']['club'] == ''


def test_ojeador():
    e = carrera()
    nombres_largos(e)
    abrir(e, 'ojeador_screen')
    limpia(e, "Ojeador")
    clave, recs = e['_ojeador_recs']
    n = len(recs)
    assert n == 3
    clic(e, OJ._rects_foto(n)[1].center)
    con_ficha(e, "Ojeador: la foto")
    tecla(e, pygame.K_v)
    con_ficha(e, "Ojeador: V")
    for k in (2, 1, 0):
        e['_ojeador_recs'] = (clave, recs[:k])
        e['foco_ojeador'] = 0
        cuadro(e)
        limpia(e, f"Ojeador con {k}")
    assert OJ._peores(e['mi_equipo']), "sin informes dice qué línea urge"
    clic(e, OJ.rects_lineas()[0].center)
    assert e['current_screen'] == 'buscador_screen' and e['busq']['filtros']['pos'] in ('POR', 'DEF', 'MED', 'DEL')


def test_mesa():
    e = carrera()
    j, club, _et = N.pool_buscador(e)[30]
    nombre = club.nombre
    club.nombre = LARGO
    for modo in ('fichaje', 'prestamo'):
        abrir(e, N.iniciar_negociacion(e, j, club, modo, 'buscador_screen'))
        limpia(e, f"Mesa: {modo}")
        clic(e, NS.R_FOTO.center)
        con_ficha(e, f"Mesa: {modo}, la foto")
        clic(e, NS._rects()['ofertar'].center)
        limpia(e, f"Mesa: {modo}, tras ofertar")
        e['neg']['etapa'] = 'jugador'
        cuadro(e)
        limpia(e, f"Mesa: {modo}, el jugador")
        e['neg']['etapa'] = 'hecho'
        cuadro(e)
        limpia(e, f"Mesa: {modo}, el final")
    club.nombre = nombre
    abrir(e, N.iniciar_negociacion(e, e['mi_equipo'].jugadores[0], None, 'renovar', 'plantilla_screen'))
    limpia(e, "Mesa: renovación")
    tecla(e, pygame.K_v)
    con_ficha(e, "Mesa: V")


def test_rapidas_y_quietas():
    """Con todo ya pintado, cada cuadro cuesta poco; sin animaciones, dos cuadros seguidos son iguales."""
    e = carrera()
    pases(e, 40)
    ofertas(e, 8)
    for j, _c, _t in N.pool_buscador(e)[:60:5]:
        N.alternar_favorito(e, j)
    for p in ('buscador_screen', 'favoritos_screen', 'ofertas_screen', 'historial_pases_screen', 'ojeador_screen'):
        abrir(e, p)
        for _ in range(4):
            cuadro(e)
            vinetas.esperar(30)
        t = []
        for _ in range(15):
            a = time.perf_counter()
            cuadro(e)
            t.append((time.perf_counter() - a) * 1000)
        ms = sorted(t)[len(t) // 2]
        print(f"   {p}: {ms:.1f} ms por cuadro")
        assert ms < 16, f"{p} tarda {ms:.1f} ms"                                  # la meta es 8; el doble, por si la máquina va cargada
        antes = pygame.image.tobytes(T.screen, 'RGB')
        cuadro(e)
        assert antes == pygame.image.tobytes(T.screen, 'RGB'), f"{p} se mueve sin animaciones"


if __name__ == '__main__':
    fallas = 0
    for nombre, f in list(globals().items()):
        if nombre.startswith('test_') and callable(f):
            for lectura in ({}, {'texto_grande': True}) if nombre != 'test_rapidas_y_quietas' else ({},):
                M.fijar_lectura(**lectura)
                try:
                    f()
                    print(f"OK    {nombre} {lectura or ''}")
                except Exception as error:
                    fallas += 1
                    import traceback
                    traceback.print_exc()
                    print(f"FALLA {nombre} {lectura or ''}: {error}")
                finally:
                    M.fijar_lectura(texto_grande=False)
    sys.exit(1 if fallas else 0)
