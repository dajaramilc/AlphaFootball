# -*- coding: utf-8 -*-
"""Pruebas del bloque de Dirección (Cancha Verde): plantilla_screen (jugadores y préstamos),
team_screen (once y tácticas), calendario_screen, entrenamiento_screen y cantera_screen.
Comprueba geometría (sin solapes ni salidas sobre y=696), textos >= 14 px, estados vacíos y llenos,
apertura de fichas en todas las pantallas (y tolerancia a jugadores retirados), relevos en cantera,
casos extremos (nombres largos, cientos de millones, 0/1/40, texto grande, daltónicos, quieto),
ayuda H (<= 110 caracteres) y rendimiento (< 8 ms por cuadro)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

import test_control_pantallas as T
from alpha_football import cantera as K_CAN, cantera_vida as VI, entrenamiento as EN, market, prestamos as PR
from alpha_football.models import Jugador
from alpha_football.ui import (
    ayuda,
    calendario_screen as KS,
    cantera_screen as CS,
    direccion_comun as DC,
    entrenamiento_screen as ENT,
    manga as M,
    plantilla_screen as PL,
    team_screen as TS,
    vinetas as V,
)


def _carrera(**extra):
    e = T.carrera(**extra)
    e['animaciones'] = True
    market.ACTIVE_ESTADO = e
    return e


def _clic(e, pos):
    return T.cuadro(e, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=tuple(pos))])


def _pulsa(e, k):
    return T.cuadro(e, [T.tecla(k)])


def _medir_textos(e, pantalla: str, limite_y: int = 696):
    """Dibuja un cuadro y devuelve (errores_borde, px_minimo, lista_textos) de todo M.texto llamado."""
    errores, px_min, vistos = [], 999, []
    orig = M.texto

    def espia(scr, t, pos, px=18, estilo='texto', color=M.TINTA, ancla='topleft', ancho=9999, minimo=12):
        nonlocal px_min
        r = orig(scr, t, pos, px, estilo, color, ancla, ancho, minimo)
        if str(t).strip():
            # Los iconos de una sola tecla de teclas.py dentro de botones compactos (26-30 px) van por diseño de teclas.py
            es_tecla_corta = len(str(t).strip()) == 1 and str(t).strip().isupper() and int(px) in (12, 13)
            px_real = int(px)
            if not es_tecla_corta and px_real < px_min:
                px_min = px_real
            vistos.append(str(t))
            if scr is screen:
                if r.x < 0 or r.right > 1280 or r.y < 0 or r.bottom > limite_y:
                    errores.append((str(t), tuple(r)))
        return r

    M.texto = espia
    try:
        T.abrir(pantalla, e)
        V.esperar(40)
        T.cuadro(e)
    finally:
        M.texto = orig
    return errores, px_min, vistos


def test_geometria_sin_solapes_ni_salidas():
    """Ningún panel principal de Dirección se pisa ni baja de y=696."""
    # Plantilla
    assert not PL.R_LISTA.colliderect(PL.R_FICHA)
    assert PL.R_LISTA.bottom <= 696 and PL.R_FICHA.bottom <= 696
    for i in range(PL.FILAS_VISIBLES):
        assert PL.R_LISTA.contains(PL._rect_fila(i)), i
    assert PL.R_FICHA.contains(PL.R_RETRATO_JUGADOR)

    # Team (once y tácticas)
    bloques_team = [TS._CAMPO, TS._TACTICA, TS._FICHA, TS._BANCO]
    for i, a in enumerate(bloques_team):
        assert 0 <= a.x and a.right <= 1280 and 0 <= a.y and a.bottom <= 696, a
        for b in bloques_team[i + 1:]:
            assert not a.colliderect(b), (a, b)
    for n in range(10):
        assert TS._BANCO.contains(TS.rect_tarjeta_banco(n)), n

    # Calendario
    bloques_cal = [KS.R_PROXIMO, KS.R_CAMINO, KS.R_GRILLA]
    for i, a in enumerate(bloques_cal):
        assert 0 <= a.x and a.right <= 1280 and 0 <= a.y and a.bottom <= 696, a
        for b in bloques_cal[i + 1:]:
            assert not a.colliderect(b), (a, b)
    assert KS.rect_celda(41).bottom <= KS.R_GRILLA.bottom and KS.rect_celda(6).right <= KS.R_GRILLA.right

    # Entrenamiento
    bloques_ent = [ENT.R_SEMANA, ENT.R_ENFOQUE, ENT.R_CURSOS]
    for i, a in enumerate(bloques_ent):
        assert 0 <= a.x and a.right <= 1280 and 0 <= a.y and a.bottom <= 696, a
        for b in bloques_ent[i + 1:]:
            assert not a.colliderect(b), (a, b)
    assert ENT.R_SEMANA.contains(ENT.R_BALANCE)
    for i in range(3):
        assert ENT.R_SEMANA.contains(ENT.rect_semana(i)), i
        assert ENT.R_CURSOS.contains(ENT.rects_curso(i)['caja']), i
    for i in range(7):
        assert ENT.R_SEMANA.contains(ENT.rect_dia(i)), i

    # Cantera
    assert not CS.R_LISTA.colliderect(CS.R_FICHA)
    assert CS.R_LISTA.bottom <= 696 and CS.R_FICHA.bottom <= 696
    for i in range(CS.COLS * CS.FILAS_VISIBLES):
        assert CS.R_LISTA.contains(CS._rect_fila(i)), i
    print("  test_geometria_sin_solapes_ni_salidas: OK")


def test_textos_en_rango_vacio_y_lleno():
    """Ningún texto baja de 14 px ni se sale de pantalla en vacío y lleno en las 5 pantallas."""
    e = _carrera()
    # Plantilla: jugadores lleno, filtro vacío, préstamos vacío, entrenamiento vacío
    for extra in (
        {'plantilla_tab': 'jugadores', 'plantilla_filtro': ''},
        {'plantilla_tab': 'prestamos'},
        {'plantilla_tab': 'entrenamiento'},
    ):
        e.update(extra)
        errs, px_min, _v = _medir_textos(e, 'plantilla_screen')
        assert not errs and px_min >= 14, (extra, errs, px_min)

    # Plantilla filtro vacío (sin delanteros)
    e_fv = _carrera(plantilla_tab='jugadores', plantilla_filtro='DEL')
    e_fv['mi_equipo'].jugadores = [j for j in e_fv['mi_equipo'].jugadores if j.posicion != 'DEL']
    errs, px_min, _v = _medir_textos(e_fv, 'plantilla_screen')
    assert not errs and px_min >= 14, ('filtro_vacio', errs, px_min)

    # Plantilla préstamos lleno + vitrina
    e_pr = _carrera(plantilla_tab='prestamos')
    PR.iniciar(e_pr, e_pr['mi_equipo'].jugadores[12], e_pr['mi_equipo'], e_pr['liga'].equipos[2], 12, 50)
    PR.alternar_lista(e_pr, e_pr['mi_equipo'].jugadores[14])
    errs, px_min, _v = _medir_textos(e_pr, 'plantilla_screen')
    assert not errs and px_min >= 14, ('prestamos_lleno', errs, px_min)

    # Team: sin selección, con titular seleccionado y en visor rival
    for extra in ({'team_sel': None}, {'team_sel': ('campo', 5)}, {'team_equipo_objetivo': e['liga'].equipos[1]}):
        e_t = _carrera(**extra)
        errs, px_min, _v = _medir_textos(e_t, 'team_screen')
        assert not errs and px_min >= 14, ('team', extra, errs, px_min)

    # Calendario: inicio y con partidos jugados
    errs, px_min, _v = _medir_textos(_carrera(), 'calendario_screen')
    assert not errs and px_min >= 14, ('cal_inicio', errs, px_min)
    e_cal = _carrera()
    mi = e_cal['mi_equipo']
    for p in e_cal['liga'].calendario:
        if p.jornada <= 2 and mi.id in (p.local_id, p.visitante_id):
            p.jugado, p.goles_local, p.goles_visitante = True, 2, 1
    errs, px_min, _v = _medir_textos(e_cal, 'calendario_screen')
    assert not errs and px_min >= 14, ('cal_lleno', errs, px_min)

    # Cantera: todas las pestañas + cantera vacía
    for tab in ('chicos', 'equipo', 'captacion', 'casa'):
        e_c = _carrera(cantera_tab=tab)
        errs, px_min, _v = _medir_textos(e_c, 'cantera_screen')
        assert not errs and px_min >= 14, ('cantera', tab, errs, px_min)
    e_cv = _carrera(cantera_tab='chicos')
    K_CAN._guardar(e_cv, [])
    errs, px_min, _v = _medir_textos(e_cv, 'cantera_screen')
    assert not errs and px_min >= 14, ('cantera_vacia', errs, px_min)
    print("  test_textos_en_rango_vacio_y_lleno: OK")


def test_fichas_abren_en_todas_las_pantallas():
    """En Plantilla, Préstamos, Team, Entrenamiento y Cantera se abren fichas y los retirados no rompen nada."""
    # Plantilla Jugadores: clic en retrato derecho y en cara de fila
    e = _carrera(plantilla_tab='jugadores')
    T.abrir('plantilla_screen', e)
    _clic(e, PL.R_RETRATO_JUGADOR.center)
    assert e.get('plantilla_ficha'), "Clic en el retrato de Plantilla debe abrir ficha"
    _pulsa(e, pygame.K_ESCAPE)
    assert not e.get('plantilla_ficha')
    r0 = PL._rect_fila(0)
    _clic(e, (PL.COLUMNAS[2][2] + 18, r0.centery))
    assert e.get('plantilla_ficha'), "Clic en la cara de la fila debe abrir ficha"
    _pulsa(e, pygame.K_ESCAPE)

    # Plantilla Préstamos: clic en fila abre ficha externa; acuerdo de jugador retirado no falla
    e_pr = _carrera(plantilla_tab='prestamos')
    PR.iniciar(e_pr, e_pr['mi_equipo'].jugadores[12], e_pr['mi_equipo'], e_pr['liga'].equipos[2], 12, 50)
    T.abrir('plantilla_screen', e_pr)
    fila_pr, _b = PL.rects_prestamos(1)[0]
    _clic(e_pr, (fila_pr.x + 210, fila_pr.centery))
    assert isinstance(e_pr.get('plantilla_ficha_ext'), tuple), "Clic en fila de préstamo debe abrir ficha"
    _pulsa(e_pr, pygame.K_ESCAPE)
    assert not e_pr.get('plantilla_ficha_ext')

    # Entrenamiento: clic en jugador de "En subida" abre ficha externa
    e_en = _carrera(plantilla_tab='entrenamiento')
    T.abrir('plantilla_screen', e_en)
    clics_en = e_en.get('_entreno_clics_jug') or []
    assert clics_en, "Entrenamiento debe listar jugadores clicables"
    _clic(e_en, clics_en[0][0].center)
    assert isinstance(e_en.get('plantilla_ficha_ext'), tuple), "Clic en jugador en Entrenamiento debe abrir ficha"
    _pulsa(e_en, pygame.K_ESCAPE)
    assert not e_en.get('plantilla_ficha_ext')

    # Team: clic en retrato de la ficha abre ficha completa; visor rival también
    e_t = _carrera(team_sel=('campo', 0))
    T.abrir('team_screen', e_t)
    _clic(e_t, TS.R_FICHA_CARA.center)
    assert e_t.get('team_ficha') is not None, "Clic en cara de ficha en Team debe abrir ficha completa"
    _pulsa(e_t, pygame.K_ESCAPE)
    assert e_t.get('team_ficha') is None

    # Cantera: V y clic en retrato abren ficha; jugador retirado en De la casa no falla
    e_c = _carrera(cantera_tab='chicos')
    T.abrir('cantera_screen', e_c)
    _pulsa(e_c, pygame.K_v)
    assert isinstance(e_c.get('cantera_ficha'), tuple), "Tecla V en Cantera debe abrir ficha"
    _pulsa(e_c, pygame.K_ESCAPE)
    assert not e_c.get('cantera_ficha')
    _clic(e_c, CS.R_FOTO_FICHA.center)
    assert isinstance(e_c.get('cantera_ficha'), tuple), "Clic en retrato de Cantera debe abrir ficha"
    _pulsa(e_c, pygame.K_ESCAPE)
    # Jugador retirado (j=None) no rompe nada
    CS._abrir_ficha_jugador(e_c, None)
    assert not e_c.get('cantera_ficha') and e_c.get('cantera_msg')
    print("  test_fichas_abren_en_todas_las_pantallas: OK")


def test_relevo_visible_en_cantera():
    """Si un juvenil llegó como relevo de un retirado (retiros.py), la Cantera muestra de quién es relevo."""
    e = _carrera(cantera_tab='chicos')
    chicos = CS.ordenar(K_CAN.cantera(e))
    assert chicos
    relevo = chicos[0]
    e['retiros_ultimos'] = [{
        'nombre': 'Leyenda Retirada', 'regen': relevo.nombre_completo,
        'a_cantera': True, 'es_user': True,
    }]
    assert CS.relevo_de(e, relevo) == 'Leyenda Retirada'
    errs, px_min, textos = _medir_textos(e, 'cantera_screen')
    assert not errs and px_min >= 14, (errs, px_min)
    junto = ' '.join(textos).upper()
    assert 'RELEVO DE LEYENDA RETIRADA' in junto, junto
    print("  test_relevo_visible_en_cantera: OK")


def test_casos_extremos_y_lectura_facil():
    """Nombres largos, apellidos dobles, cientos de millones, 1 y 40 jugadores, texto grande, daltónicos y quieto."""
    e = _carrera()
    mi = e['mi_equipo']
    mi.nombre = "Wolverhampton Metropolitano W"
    mi.balance = 987_654_321
    for j in mi.jugadores[:4]:
        j.nombre = "Alejandro"
        j.apellido = "Fernández-Villaseñor del Castillo"
        j.valor = 245_000_000
        j.salario = 18_500_000
        j.clausula = 890_000_000
        j.energia = 42.0
        j.moral = 28

    base_j = mi.jugadores[0]
    while len(mi.jugadores) < 40:
        clon = Jugador.from_dict(base_j.to_dict())
        clon.id = 9100 + len(mi.jugadores)
        mi.jugadores.append(clon)

    try:
        M.fijar_lectura(texto_grande=True, daltonicos=True, quieto=True)
        e['animaciones'] = False
        assert DC.entrada(e, 't_q', 1) == 1.0
        assert DC.contar(e, 't_c', 777) == 777
        assert DC.pulso(e) == 0.0

        for pant, extra in (
            ('plantilla_screen', {'plantilla_tab': 'jugadores', 'plantilla_filtro': ''}),
            ('plantilla_screen', {'plantilla_tab': 'entrenamiento'}),
            ('plantilla_screen', {'plantilla_tab': 'prestamos'}),
            ('team_screen', {'team_sel': ('campo', 0)}),
            ('calendario_screen', {}),
            ('cantera_screen', {'cantera_tab': 'chicos'}),
        ):
            e.update(extra)
            errs, _px, _v = _medir_textos(e, pant)
            assert not errs, (pant, extra, errs)

        # Lista de 1 solo jugador en Plantilla
        e1 = _carrera(plantilla_tab='jugadores')
        e1['mi_equipo'].jugadores = [e1['mi_equipo'].jugadores[0]]
        e1['plantilla_sel'] = 0
        errs, _px, _v = _medir_textos(e1, 'plantilla_screen')
        assert not errs, errs
    finally:
        M.fijar_lectura(texto_grande=False, daltonicos=False, quieto=False)
    print("  test_casos_extremos_y_lectura_facil: OK")


def test_ayuda_valida_en_todas_las_vistas():
    """Todas las zonas de ayuda H entran en pantalla y sus textos miden <= 110 caracteres."""
    pantalla = pygame.Rect(0, 0, 1280, 720)
    casos = [
        ('plantilla_screen', {'plantilla_tab': 'jugadores'}),
        ('plantilla_screen', {'plantilla_tab': 'entrenamiento'}),
        ('plantilla_screen', {'plantilla_tab': 'prestamos'}),
        ('team_screen', {}),
        ('calendario_screen', {}),
        ('cantera_screen', {'cantera_tab': 'chicos'}),
        ('cantera_screen', {'cantera_tab': 'equipo'}),
        ('cantera_screen', {'cantera_tab': 'captacion'}),
        ('cantera_screen', {'cantera_tab': 'casa'}),
    ]
    for pant, extra in casos:
        e = _carrera(**extra)
        T.abrir(pant, e)
        its = ayuda.items(pant, e)
        assert len(its) >= 3, (pant, extra)
        for rect, titulo, texto in its:
            assert pantalla.contains(rect), (pant, extra, titulo, rect)
            assert titulo and texto and len(texto) <= 110, (pant, extra, titulo, len(texto), texto)
        e['ayuda_abierta'] = True
        ayuda.dibujar(screen, pant, e)
    print("  test_ayuda_valida_en_todas_las_vistas: OK")


def test_rendimiento_fluido():
    """Después de calentar caché, cada pantalla dibuja en menos de 8 ms por cuadro."""
    e = _carrera()
    for pant, extra in (
        ('plantilla_screen', {'plantilla_tab': 'jugadores'}),
        ('plantilla_screen', {'plantilla_tab': 'entrenamiento'}),
        ('plantilla_screen', {'plantilla_tab': 'prestamos'}),
        ('team_screen', {'team_sel': ('campo', 2)}),
        ('calendario_screen', {}),
        ('cantera_screen', {'cantera_tab': 'chicos'}),
    ):
        e.update(extra)
        T.abrir(pant, e)
        V.esperar(80)
        for _ in range(3):
            T.cuadro(e)
        t0 = time.perf_counter()
        n = 15
        for _ in range(n):
            T.cuadro(e)
        ms = (time.perf_counter() - t0) * 1000 / n
        assert ms < 8.0, f"{pant} {extra} tardó {ms:.2f} ms/cuadro (> 8 ms)"
    print("  test_rendimiento_fluido: OK")


TESTS = [
    test_geometria_sin_solapes_ni_salidas,
    test_textos_en_rango_vacio_y_lleno,
    test_fichas_abren_en_todas_las_pantallas,
    test_relevo_visible_en_cantera,
    test_casos_extremos_y_lectura_facil,
    test_ayuda_valida_en_todas_las_vistas,
    test_rendimiento_fluido,
]

if __name__ == '__main__':
    fail = 0
    for fn in TESTS:
        try:
            fn()
        except Exception as exc:
            fail += 1
            import traceback
            traceback.print_exc()
            print(f"  {fn.__name__}: FAIL - {exc}")
    print(f"\n{len(TESTS) - fail}/{len(TESTS)} tests pasaron")
    if fail:
        sys.exit(1)
