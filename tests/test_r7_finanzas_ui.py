# -*- coding: utf-8 -*-
"""Pruebas del bloque de Finanzas (Prensa Salmón): finanzas_screen, patrocinios_screen y contratos.
Comprueba que nada se pise ni salga de la pantalla (y <= 696), textos >= 14 px, estados vacíos y llenos,
apertura de fichas y renovación en un toque, casos extremos (nombres largos, cientos de millones,
listas de 0/1/40, texto grande y daltónicos) y rendimiento (< 8 ms por cuadro)."""
import os
import random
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
from alpha_football import dias as DI, finanzas as F, market, patrocinios as PAT
from alpha_football.models import Jugador
from alpha_football.ui import (
    ayuda,
    finanzas_comun as FC,
    finanzas_screen as FS,
    manga as M,
    patrocinios_screen as PS,
    plantilla_screen as PL,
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
            px_real = int(px)
            if px_real < px_min:
                px_min = px_real
            vistos.append(str(t))
            # Solo auditamos texto dibujado directo sobre la pantalla principal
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
    """Los paneles principales de Finanzas, Patrocinios y Contratos no se pisan ni bajan de y=696."""
    bloques_fin = [FS.R_VEREDICTO, FS.R_SALDO, FS.R_PROY, FS.R_LIBRO, FS.R_ALERTAS, FS.R_ESP, FS.R_CAMISETAS]
    for i, a in enumerate(bloques_fin):
        assert 0 <= a.x and a.right <= 1280 and 0 <= a.y and a.bottom <= 696, a
        for b in bloques_fin[i + 1:]:
            assert not a.colliderect(b), (a, b)

    bloques_pat = [PS._rect_espacio(i) for i in range(3)] + [PS.R_OFERTAS]
    for i, a in enumerate(bloques_pat):
        assert 0 <= a.x and a.right <= 1280 and 0 <= a.y and a.bottom <= 696, a
        for b in bloques_pat[i + 1:]:
            assert not a.colliderect(b), (a, b)

    assert not PL.R_LISTA.colliderect(PL.R_FICHA)
    assert PL.R_LISTA.bottom <= 696 and PL.R_FICHA.bottom <= 696
    for i in range(PL.FILAS_CONTRATOS):
        rf = PL.rect_fila_contrato(i)
        assert PL.R_LISTA.contains(rf), (i, rf)
        assert rf.contains(PL.rect_renovar_fila(i)), i
    print("  test_geometria_sin_solapes_ni_salidas: OK")


def test_textos_en_rango_vacio_y_lleno():
    """Ningún texto baja de 14 px ni se sale de pantalla en vacío, lleno y con ofertas."""
    # Finanzas vacío (inicio de carrera)
    e = _carrera()
    errs, px_min, _v = _medir_textos(e, 'finanzas_screen')
    assert not errs and px_min >= 14, (errs, px_min)

    # Finanzas lleno + en rojo + movimientos con 40 transacciones
    e_lleno = _carrera()
    DI.hoy(e_lleno)
    e_lleno['mi_equipo'].balance = -45_000_000
    e_lleno['datos_carrera']['jornadas_en_rojo'] = 2
    for i in range(40):
        F.registrar(e_lleno, 'taquilla' if i % 2 == 0 else 'salarios', 1_250_000 + i * 50_000,
                    concepto=f"Venta de Fulano a {e_lleno['liga'].equipos[1].nombre}" if i == 0 else f"Movimiento {i}")
    errs, px_min, _v = _medir_textos(e_lleno, 'finanzas_screen')
    assert not errs and px_min >= 14, (errs, px_min)

    # Movimientos vacío y lleno
    e['historial_trans_abierto'] = True
    errs, px_min, _v = _medir_textos(e, 'finanzas_screen')
    assert not errs and px_min >= 14, (errs, px_min)
    e_lleno['historial_trans_abierto'] = True
    errs, px_min, _v = _medir_textos(e_lleno, 'finanzas_screen')
    assert not errs and px_min >= 14, (errs, px_min)

    # Patrocinios lleno, vacío sin ofertas y con ofertas (incluyendo vista previa de estadio)
    e_pat = _carrera()
    errs, px_min, _v = _medir_textos(e_pat, 'patrocinios_screen')
    assert not errs and px_min >= 14, (errs, px_min)
    p = PAT.datos(e_pat)
    for esp in PS.ESPACIOS:
        p['contratos'][esp] = None
    errs, px_min, _v = _medir_textos(e_pat, 'patrocinios_screen')
    assert not errs and px_min >= 14, (errs, px_min)
    e_pat['liga'].jornada_actual = 5
    PAT.generar_ofertas(e_pat, 'estadio', random.Random(7))
    e_pat['patro_esp'] = 2
    errs, px_min, _v = _medir_textos(e_pat, 'patrocinios_screen')
    assert not errs and px_min >= 14, (errs, px_min)

    # Contratos desde Finanzas
    e_con = _carrera(plantilla_tab='contratos', contratos_finanzas=True)
    errs, px_min, _v = _medir_textos(e_con, 'plantilla_screen')
    assert not errs and px_min >= 14, (errs, px_min)
    print("  test_textos_en_rango_vacio_y_lleno: OK")


def test_contratos_fichas_y_renovar_en_un_toque():
    """En Contratos, la cara en fila, la foto grande, Enter y V abren la ficha; el botón de fila renueva."""
    e = _carrera(plantilla_tab='contratos', contratos_finanzas=True)
    T.abrir('plantilla_screen', e)
    # Clic en la cara de la fila 0 abre la ficha
    rf0 = PL.rect_fila_contrato(0)
    _clic(e, (rf0.x + 24, rf0.centery))
    assert e.get('plantilla_ficha'), "Clic en la cara de la fila debe abrir la ficha"
    _pulsa(e, pygame.K_ESCAPE)
    assert not e.get('plantilla_ficha')

    # Clic en la foto grande del panel derecho abre la ficha
    _clic(e, PL.R_RETRATO_CONTRATO.center)
    assert e.get('plantilla_ficha'), "Clic en el retrato del panel derecho debe abrir la ficha"
    _pulsa(e, pygame.K_ESCAPE)
    assert not e.get('plantilla_ficha')

    # V y Enter abren la ficha
    _pulsa(e, pygame.K_v)
    assert e.get('plantilla_ficha')
    _pulsa(e, pygame.K_ESCAPE)
    _pulsa(e, pygame.K_RETURN)
    assert e.get('plantilla_ficha')
    _pulsa(e, pygame.K_ESCAPE)

    # Botón rápido RENOVAR en la fila abre negociación en modo renovar
    e['mi_equipo'].jugadores[PL.orden_contratos(e['mi_equipo'].jugadores)[0]].prestamo = None
    destino = _clic(e, PL.rect_renovar_fila(0).center)
    assert destino == 'negociacion_screen' and e['neg']['modo'] == 'renovar', destino
    print("  test_contratos_fichas_y_renovar_en_un_toque: OK")


def test_casos_extremos_y_lectura_facil():
    """Nombres largos, apellidos dobles, cientos de millones, 1 y 40 jugadores, texto grande, daltónicos y quieto."""
    e = _carrera()
    mi = e['mi_equipo']
    mi.nombre = "Wolverhampton Metropolitano W"
    mi.balance = 987_654_321
    for j in mi.jugadores[:3]:
        j.nombre = "Alejandro"
        j.apellido = "Fernández-Villaseñor del Castillo"
        j.salario = 145_000_000
        j.clausula = 890_000_000
        j.contrato_anios = 1

    # Prueba con 40 jugadores y con 1 jugador
    base_j = mi.jugadores[0]
    while len(mi.jugadores) < 40:
        clon = Jugador.from_dict(base_j.to_dict())
        clon.id = 9000 + len(mi.jugadores)
        clon.contrato_anios = (len(mi.jugadores) % 4) + 1
        mi.jugadores.append(clon)

    try:
        M.fijar_lectura(texto_grande=True, daltonicos=True, quieto=True)
        e['animaciones'] = False
        assert FC.entrada(e, 'test_q', 1) == 1.0
        assert FC.contar(e, 'test_c', 500) == 500

        for pant, extra in (
            ('finanzas_screen', {'historial_trans_abierto': False}),
            ('patrocinios_screen', {}),
            ('plantilla_screen', {'plantilla_tab': 'contratos', 'contratos_finanzas': True}),
        ):
            e.update(extra)
            errs, _px, _v = _medir_textos(e, pant)
            assert not errs, (pant, errs)

        # Lista de 1 solo jugador en Contratos
        mi.jugadores = [mi.jugadores[0]]
        e.update(plantilla_tab='contratos', contratos_finanzas=True, plantilla_sel=0)
        errs, _px, _v = _medir_textos(e, 'plantilla_screen')
        assert not errs, errs
    finally:
        M.fijar_lectura(texto_grande=False, daltonicos=False, quieto=False)
    print("  test_casos_extremos_y_lectura_facil: OK")


def test_cuentas_dichas_como_son():
    base = {'restantes': 5, 'saldo': 200_000, 'minimo': 100_000, 'deuda': 150_000, 'proyeccion': 25_000, 'en_rojo': 0}
    r = FC.ritmo_caja({}, base)
    assert r['urgente'] and 'corto al cierre' in r['resumen'], r
    r = FC.ritmo_caja({}, dict(base, saldo=10_000, deuda=0, minimo=0, proyeccion=-15_000))
    assert 'en rojo en 3 fechas' in r['resumen'], r                     # con dos queda en cero, que no es rojo
    e = _carrera()
    lib = F.libro(e)
    lib.update(patrocinio=-5_000_000, salarios=5_000_000)               # multa a una marca
    FS.render(screen, e)
    from alpha_football.ui import navegacion as N
    e2 = _carrera(plantilla_tab='contratos', contratos_finanzas=True)
    for j in e2['mi_equipo'].jugadores[:3]:
        j.contrato_anios = 1
    N._cuadro.rojos.clear()
    PL.render(screen, e2)
    assert len(N._cuadro.rojos) == 1, N._cuadro.rojos                    # Espacio sigue renovando


def test_ayuda_valida_en_todas_las_vistas():
    """Todas las zonas de ayuda H entran en pantalla y sus textos miden <= 110 caracteres."""
    pantalla = pygame.Rect(0, 0, 1280, 720)
    casos = [
        ('finanzas_screen', {}),
        ('finanzas_screen', {'espaldarazo_abierto': True}),
        ('finanzas_screen', {'historial_trans_abierto': True}),
        ('patrocinios_screen', {}),
        ('plantilla_screen', {'plantilla_tab': 'contratos', 'contratos_finanzas': True}),
    ]
    for nombre, extra in casos:
        e = _carrera(**extra)
        its = ayuda.AYUDA[nombre](e)
        assert len(its) >= 3, (nombre, extra)
        for r, t, x in its:
            assert pantalla.contains(r), (nombre, extra, t, r)
            assert t and x and len(x) <= 110, (nombre, extra, t, len(x))
    print("  test_ayuda_valida_en_todas_las_vistas: OK")


def test_rendimiento_bajo_8ms():
    """Cada pantalla del bloque corre en menos de 8 ms por cuadro una vez calentada la caché."""
    casos = [
        ('finanzas_screen', {}),
        ('finanzas_screen', {'historial_trans_abierto': True}),
        ('patrocinios_screen', {}),
        ('plantilla_screen', {'plantilla_tab': 'contratos', 'contratos_finanzas': True}),
    ]
    for nombre, extra in casos:
        e = _carrera(**extra)
        T.abrir(nombre, e)
        V.esperar(60)
        for _ in range(4):
            T.cuadro(e)
        t0 = time.perf_counter()
        n = 25
        for _ in range(n):
            T.cuadro(e)
        ms = (time.perf_counter() - t0) / n * 1000
        assert ms < 8.0, f"{nombre} {extra}: {ms:.2f} ms >= 8 ms"
        print(f"    {nombre} {extra or ''}: {ms:.2f} ms/cuadro")
    print("  test_rendimiento_bajo_8ms: OK")


TESTS = [
    test_geometria_sin_solapes_ni_salidas,
    test_textos_en_rango_vacio_y_lleno,
    test_contratos_fichas_y_renovar_en_un_toque,
    test_casos_extremos_y_lectura_facil,
    test_ayuda_valida_en_todas_las_vistas,
    test_cuentas_dichas_como_son,
    test_rendimiento_bajo_8ms,
]


if __name__ == '__main__':
    fallos = 0
    for fn in TESTS:
        try:
            fn()
        except Exception as exc:
            fallos += 1
            import traceback
            traceback.print_exc()
            print(f"  {fn.__name__}: FAIL - {exc}")
    print(f"\n{len(TESTS) - fallos}/{len(TESTS)} tests pasaron")
    if fallos:
        sys.exit(1)
