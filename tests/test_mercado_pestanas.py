"""Las cinco pantallas de Negociaciones comparten pestañas: clic, Tab / Mayús+Tab y LB / RB; fichas de filtro
quitables; favoritos recuerda cómo estaba el jugador; la mesa anota la conversación."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame
from test_favoritos import screen, estado_carrera as _estado, _clic as click, _tecla as key
from alpha_football import negociacion as N
from alpha_football.ui import (navegacion, mercado_comun as MC, buscador_screen as B, favoritos_screen as FV,
                               negociacion_screen as NS)
import importlib


def cuadro(mod, e, eventos=None):
    navegacion.empezar()
    if eventos is not None:
        for ev in eventos:
            pygame.event.post(ev)
    d = mod.render(screen, e)
    navegacion.terminar(screen, e, mod.__name__.rsplit('.', 1)[-1])
    return d


def test_tab_clic_y_hombros():
    claves = [c for c, _t in MC.PESTANAS]
    for i, clave in enumerate(claves):
        mod = importlib.import_module('alpha_football.ui.' + clave)
        e = _estado(); e['mira_sec'] = 'todo'
        pygame.event.clear()
        assert cuadro(mod, e) is None, clave
        key(pygame.K_TAB)
        assert cuadro(mod, e) == claves[(i + 1) % 5], clave
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=pygame.KMOD_SHIFT, unicode='\t'))
        assert cuadro(mod, e) == claves[i - 1], clave
        click(MC.rects_pestanas()[claves[(i + 2) % 5]].center)
        assert cuadro(mod, e) == claves[(i + 2) % 5], clave
        cuadro(mod, e)
        rb = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UNKNOWN, mod=0, unicode='', mando='RB')
        for ev in navegacion.procesar(e, [rb], clave):
            pygame.event.post(ev)
        assert cuadro(mod, e) == claves[(i + 1) % 5], clave
    print("  test_tab_clic_y_hombros: OK")


def test_ficha_de_filtro_se_quita():
    e = _estado()
    pygame.event.clear()
    cuadro(B, e)
    e['busq']['filtros']['pos'] = 'DEL'
    e['busq']['buscado'] = True
    (clave, _t, r), = B._rects_chips(e['busq']['filtros'])
    assert clave == 'pos'
    click(r.center)
    cuadro(B, e)
    assert e['busq']['filtros']['pos'] == 'TODAS' and not B._rects_chips(e['busq']['filtros'])
    print("  test_ficha_de_filtro_se_quita: OK")


def test_favoritos_cambios_y_seguir():
    e = _estado()
    pygame.event.clear()
    cuadro(FV, e)
    primero = FV.propuestas(e)[0][0]
    click(FV.rects_seguir()[0].center)
    cuadro(FV, e)
    assert N.es_favorito(e, primero) and primero.nombre_completo in N.fotos_favoritos(e)
    N.fotos_favoritos(e)[primero.nombre_completo]['media'] -= 3     # como si hubiera mejorado
    assert "+3 media" in FV.cambios(e, N.favoritos(e))[id(primero)]
    N.quitar_favorito(e, primero)
    assert primero.nombre_completo not in N.fotos_favoritos(e)
    print("  test_favoritos_cambios_y_seguir: OK")


def test_filtro_por_puesto_exacto():
    from alpha_football.posiciones import PUESTOS, puesto_de
    e = _estado()
    pygame.event.clear()
    cuadro(B, e)
    r = B.rects_puestos()
    assert set(r) == set(PUESTOS) | {'TODAS', 'DEF', 'MED', 'DEL'}
    cajas = list(r.values())
    assert all(B.R_PUESTOS.contains(c) for c in cajas)
    assert not any(a.colliderect(b) for i, a in enumerate(cajas) for b in cajas[i + 1:])
    for elegido, bien in (('LD', lambda j: puesto_de(j) == 'LD'), ('DEF', lambda j: j.posicion == 'DEF')):
        click(B._rects()['pos'].center); cuadro(B, e)
        assert e['busq']['puestos_abierto']
        cuadro(B, e)
        click(r[elegido].center); cuadro(B, e)
        js = [x[0] for x in e['busq_resultados']]
        assert js and all(bien(j) for j in js) and not e['busq']['puestos_abierto'], elegido
    click(B._rects()['pos'].center); cuadro(B, e)
    key(pygame.K_ESCAPE)
    assert cuadro(B, e) is None and e['busq']['filtros']['pos'] == 'DEF'      # Esc cierra la lista, no la pantalla
    click(B.R_FILTROS.center); cuadro(B, e)                                    # y dentro de FILTROS
    click(B.R_POS_F.center); cuadro(B, e)
    click(r['MCO'].center); cuadro(B, e)
    assert e['filtros_abierto'] and e['busq']['borrador']['pos'] == 'MCO'
    click(B.R_APLICAR.center); cuadro(B, e)
    assert all(puesto_de(x[0]) == 'MCO' for x in e['busq_resultados']) and e['busq_resultados']
    print("  test_filtro_por_puesto_exacto: OK")


def test_la_mesa_anota_la_conversacion():
    e = _estado()
    j, club, _et = next(x for x in N.pool_buscador(e) if x[1] is not None)
    N.iniciar_negociacion(e, j, club, 'fichaje', 'buscador_screen')
    e['neg']['monto'] = 1000
    pygame.event.clear()
    cuadro(NS, e)
    click(NS._rects()['ofertar'].center)
    cuadro(NS, e)
    quienes = [q for q, _t, _m in e['neg']['charla']]
    assert quienes == ['tu', 'ellos'], e['neg']['charla']
    print("  test_la_mesa_anota_la_conversacion: OK")


if __name__ == "__main__":
    for t in (test_tab_clic_y_hombros, test_ficha_de_filtro_se_quita, test_filtro_por_puesto_exacto, test_favoritos_cambios_y_seguir,
              test_la_mesa_anota_la_conversacion):
        t()
    print("test_mercado_pestanas: OK")
