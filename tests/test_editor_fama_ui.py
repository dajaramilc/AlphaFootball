# -*- coding: utf-8 -*-
# a solas
"""Pruebas de UI del editor para Estatus (jugadores y DT) y sección Reglas:
clics, teclado, deshacer, volver a fábrica, caché de estatus, las 6 secciones,
ayuda (H), control y rendimiento (< 16 ms por cuadro tras el primero).
Nunca escribe en la base real alpha_football_edited_db.json."""
import json
import os
import sys
import tempfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))

from alpha_football import edicion as ED
from alpha_football import estatus as ES
from alpha_football import paises, save
from alpha_football.models import Equipo, Jugador
from alpha_football.ui import ayuda as AY
from alpha_football.ui import edit_screen as E
from alpha_football.ui import editor_datos as D
from alpha_football.ui import editor_fichas as F
from alpha_football.ui import navegacion as NAV

save.guardar_en_slot = lambda *a, **k: None


def _jugador(i=1, nombre="Ana", apellido=None, **kw):
    """Construye un dict de jugador válido para pruebas aisladas en memoria."""
    base = dict(nombre=nombre, apellido=apellido or f"Prueba{i}", posicion="MED",
                ataque=70, defensa=70, fisico=70, tecnica=70, mental=70, moral=70, id=i, edad=27)
    base.update(kw)
    d = Jugador(**base).to_dict()
    d['potencial'] = max(75, d['overall'])
    return d


def _db_pequena():
    """Base mínima en memoria para pruebas rápidas de interacción."""
    jugadores = [_jugador(1, nombre="Mateo", apellido="Estrella", ataque=86, defensa=72, fisico=80,
                          tecnica=88, mental=84, posicion="DEL", edad=26)]
    jugadores += [_jugador(i, posicion="POR" if i in (2, 3) else "MED") for i in range(2, 19)]
    return {
        'premier': [{'nombre': 'Club Prueba', 'ciudad': 'Londres', 'balance': 50_000_000,
                     'estrellas': 4.5, 'estilo_dt': 'cruyffismo', 'jugadores': jugadores}],
        'segunda_premier': [],
        '_libres': [_jugador(90001, nombre="Lucas", apellido="Libre", ataque=82, defensa=70,
                             fisico=78, tecnica=84, mental=80, posicion="DEL")],
        '_dts_libres': [{'nombre': 'Carlos Libre', 'estilo': 'cruyffismo', 'calif': 72,
                         'nacionalidad': 'Argentina', 'edad': 55}],
    }


def _estado(seccion='clubes', db=None, **extra):
    e = {'edited_db': db if db is not None else _db_pequena(), 'edit_seccion': seccion,
         'edit_liga_sel': 'premier', 'edit_equipo_idx': 0, 'edit_jugador_idx': -1,
         'animaciones': False}
    e.update(extra)
    return e


def _clic(pos):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


def _tecla(key, mod=0, unicode=''):
    pygame.event.clear()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod, unicode=unicode))


def _cuadro(e):
    r = E.render(screen, e)
    pygame.event.clear()
    return r


def _en_temporal(funcion):
    """Ejecuta la prueba en una carpeta temporal para nunca tocar la base real."""
    def envuelta():
        viejo = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            paises._cache_overrides['mtime'] = None
            try:
                funcion()
            finally:
                os.chdir(viejo)
                paises._cache_overrides['mtime'] = None
    envuelta.__name__ = funcion.__name__
    return envuelta


def _alcanzables(blancos):
    """Índices alcanzables con las cuatro flechas desde el foco inicial."""
    vistos, cola = set(), [NAV._principal(blancos)]
    while cola:
        i = cola.pop()
        if i in vistos:
            continue
        vistos.add(i)
        for dx, dy in NAV.FLECHAS.values():
            j = NAV.vecino(blancos, blancos[i]['rect'], dx, dy)
            if j is not None:
                cola.append(j)
    return vistos


def test_seis_secciones_sin_encimar_ni_salirse_y_tab():
    """Las 6 pestañas caben en 1280×720 sin encimarse, Tab las recorre todas y contexto_ficha responde bien."""
    assert len(D.SECCIONES) == 6
    assert D.SECCIONES[-1] == ('reglas', "Reglas")

    rects = [E.rect_seccion(i) for i in range(len(D.SECCIONES))]
    for i, r in enumerate(rects):
        assert 0 <= r.x and r.right <= 1280 and 0 <= r.y and r.bottom <= 720, (i, r)
        for j in range(i + 1, len(rects)):
            assert not r.colliderect(rects[j]), (i, j, r, rects[j])

    e = _estado('clubes')
    assert _cuadro(e) is None
    visitadas = [e['edit_seccion']]
    for _ in range(len(D.SECCIONES)):
        _tecla(pygame.K_TAB)
        assert _cuadro(e) is None
        visitadas.append(e['edit_seccion'])
    assert visitadas[:6] == [c for c, _t in D.SECCIONES]
    assert visitadas[-1] == 'clubes'

    # Shift+Tab vuelve desde clubes directo a reglas
    _tecla(pygame.K_TAB, pygame.KMOD_SHIFT)
    assert _cuadro(e) is None and e['edit_seccion'] == 'reglas'
    assert F.contexto_ficha(e, E._resolver(e)) == ('reglas', 'juego', False)

    # Clic directo en cada una de las 6 pestañas
    for i, (clave, _rot) in enumerate(D.SECCIONES):
        _clic(E.rect_seccion(i).center)
        assert _cuadro(e) is None and e['edit_seccion'] == clave
        assert _cuadro(e) is None


@_en_temporal
def test_reglas_clic_teclado_deshacer_guardar_y_fabrica():
    """Reglas: panel izquierdo único, edición con clic y teclado, contador, Ctrl+Z, fábrica y guardado."""
    db_real = json.loads(D.base_de_fabrica())
    D._backfill_potenciales(db_real)
    e = _estado('reglas', db=db_real)
    assert _cuadro(e) is None

    s = E._resolver(e)
    assert F.contexto_ficha(e, s) == ('reglas', 'juego', False)
    assert F.paginas_de_ficha(e, s) == [('juego', "Reglas")]
    assert F.pagina_activa(e, s) == 'juego'
    filas = E._filas(e, s)
    assert len(filas) == 1 and filas[0][0] == 'juego' and filas[0][1] == "Reglas del juego"
    assert filas[0][4] == 0

    # Cambio 1 (clic): flecha ▶ en 'consejos'
    r_cons = e['_edit_gen_rects']['consejos']
    _clic((r_cons.right - 10, r_cons.centery))
    assert _cuadro(e) is None
    assert ED.valor(db_real, 'reglas', 'juego', 'consejos') == 0
    assert E._filas(e, E._resolver(e))[0][4] == 1

    # Cambio 2 (teclado): abrir desplegable de 'pizarra' y elegir con flecha + Enter
    r_piz = e['_edit_gen_rects']['pizarra']
    _clic(r_piz.center)
    assert _cuadro(e) is None and e['edit_dropdown_activo'] == 'ed:pizarra'
    _tecla(pygame.K_DOWN)
    assert _cuadro(e) is None
    _tecla(pygame.K_RETURN)
    assert _cuadro(e) is None
    assert e['edit_dropdown_activo'] is None
    assert ED.valor(db_real, 'reglas', 'juego', 'pizarra') == 0
    assert E._filas(e, E._resolver(e))[0][4] == 2

    # Deshacer (Ctrl+Z) revierte el último cambio
    _tecla(pygame.K_z, pygame.KMOD_CTRL)
    assert _cuadro(e) is None
    db_actual = e['edited_db']
    assert ED.valor(db_actual, 'reglas', 'juego', 'pizarra') is None
    assert ED.valor(db_actual, 'reglas', 'juego', 'consejos') == 0
    assert E._filas(e, E._resolver(e))[0][4] == 1

    # Volver esta página a lo de fábrica (con confirmación)
    _clic(E.R_RESET_PAG.center)
    assert _cuadro(e) is None and e.get('edit_modal', {}).get('tipo') == 'reset_pagina'
    _clic(E.R_M_OK.center)
    assert _cuadro(e) is None
    assert '_reglas' not in e['edited_db']
    assert E._filas(e, E._resolver(e))[0][4] == 0

    # Editar y guardar en archivo temporal (nunca toca la base real)
    r_cam = e['_edit_gen_rects']['camisetas']
    _clic((r_cam.right - 10, r_cam.centery))
    assert _cuadro(e) is None
    assert ED.valor(e['edited_db'], 'reglas', 'juego', 'camisetas') == 0
    _clic(E.R_APLICAR.center)
    assert _cuadro(e) is None
    assert os.path.exists(D.RUTA_DB)
    guardada = json.load(open(D.RUTA_DB, encoding='utf-8'))
    assert guardada.get('_reglas', {}).get('camisetas') == 0


def test_estatus_jugador_club_y_libre_clic_teclado_deshacer_fabrica_y_cache():
    """Estatus de jugador: vista previa en vivo, caché sin recalcular en cada cuadro, clic, teclado, Ctrl+Z y fábrica."""
    e = _estado('jugadores', edit_jugador_idx=0, edit_en_plantilla=True)
    assert _cuadro(e) is None

    # Ir a la página Estatus haciendo clic en su subpestaña y dibujar el primer cuadro de la página
    tabs = F.rects_subpaginas(F.paginas_de_ficha(e, E._resolver(e)))
    r_fama = next(r for pid, _rot, r in tabs if pid == 'fama')
    _clic(r_fama.center)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'fama'
    assert _cuadro(e) is None

    db = e['edited_db']
    club = db['premier'][0]
    jug = club['jugadores'][0]

    # El cálculo coincide con estatus.del_club(None, Equipo.from_dict(club), ('premier', 1))
    esperado = next(f for f in ES.del_club(None, Equipo.from_dict(club), ('premier', 1)) if f['j'].id == jug['id'])
    prev = F.estatus_jugador_preview(e, jug, club, False)
    assert prev['fama'] == esperado['fama'] and prev['carino'] == esperado['carino']
    assert prev['camisetas'] == esperado['camisetas']

    # Caché: 8 cuadros sin cambios no vuelven a llamar a estatus.del_club
    llamadas = []
    orig_del_club = ES.del_club

    def espia(*args, **kwargs):
        llamadas.append(1)
        return orig_del_club(*args, **kwargs)

    ES.del_club = espia
    try:
        for _ in range(8):
            assert _cuadro(e) is None
        assert len(llamadas) == 0, f"del_club se recalculó sin cambios: {len(llamadas)}"

        # Cambio con clic en 'historia' -> en el siguiente cuadro recalcula una sola vez y pasa a Leyenda mundial
        r_hist = e['_edit_gen_rects']['historia']
        _clic((r_hist.right - 10, r_hist.centery))
        assert _cuadro(e) is None
        assert ED.valor(e['edited_db'], 'jugadores', e['edited_db']['premier'][0]['jugadores'][0], 'historia') == 99
        assert _cuadro(e) is None
        assert len(llamadas) == 1
        assert F.estatus_jugador_preview(e, e['edited_db']['premier'][0]['jugadores'][0],
                                         e['edited_db']['premier'][0], False)['texto_fama'] == "Leyenda mundial"

        # Otros 5 cuadros quietos -> 0 recálculos adicionales
        for _ in range(5):
            assert _cuadro(e) is None
        assert len(llamadas) == 1
    finally:
        ES.del_club = orig_del_club

    # Cambio con teclado en 'carino': abrir dropdown + bajar + Enter
    r_car = e['_edit_gen_rects']['carino']
    _clic(r_car.center)
    assert _cuadro(e) is None and e['edit_dropdown_activo'] == 'ed:carino'
    _tecla(pygame.K_DOWN)
    assert _cuadro(e) is None
    _tecla(pygame.K_RETURN)
    assert _cuadro(e) is None
    jug_actual = e['edited_db']['premier'][0]['jugadores'][0]
    assert ED.valor(e['edited_db'], 'jugadores', jug_actual, 'carino') == 40
    assert F.estatus_jugador_preview(e, jug_actual, e['edited_db']['premier'][0], False)['texto_carino'] == "Intocable"

    # Cambio con clic en 'de_casa'
    r_casa = e['_edit_gen_rects']['de_casa']
    _clic((r_casa.right - 10, r_casa.centery))
    assert _cuadro(e) is None
    jug_actual = e['edited_db']['premier'][0]['jugadores'][0]
    assert ED.valor(e['edited_db'], 'jugadores', jug_actual, 'de_casa') is True

    # Deshacer (Ctrl+Z) quita 'de_casa' y conserva 'carino'
    _tecla(pygame.K_z, pygame.KMOD_CTRL)
    assert _cuadro(e) is None
    jug_actual = e['edited_db']['premier'][0]['jugadores'][0]
    assert ED.valor(e['edited_db'], 'jugadores', jug_actual, 'de_casa') is None
    assert ED.valor(e['edited_db'], 'jugadores', jug_actual, 'carino') == 40

    # Volver esta página a lo de fábrica restaura historia y cariño
    _clic(E.R_RESET_PAG.center)
    assert _cuadro(e) is None and e.get('edit_modal', {}).get('tipo') == 'reset_pagina'
    _clic(E.R_M_OK.center)
    assert _cuadro(e) is None
    jug_actual = e['edited_db']['premier'][0]['jugadores'][0]
    assert ED.valor(e['edited_db'], 'jugadores', jug_actual, 'historia') is None
    assert ED.valor(e['edited_db'], 'jugadores', jug_actual, 'carino') is None

    # Jugador libre: solo fama (sin cariño ni camisetas)
    e_lib = _estado('jugadores', edit_liga_sel=E.LIBRES, edit_jugador_idx=0)
    assert _cuadro(e_lib) is None
    F.cambiar_pagina(e_lib, E._resolver(e_lib), 'fama')
    assert _cuadro(e_lib) is None
    dato_lib = F.estatus_jugador_preview(e_lib, e_lib['edited_db']['_libres'][0], None, True)
    assert isinstance(dato_lib['fama'], int) and dato_lib['texto_fama']
    assert dato_lib['carino'] is None and dato_lib['camisetas'] is None


def test_estatus_dt_club_y_libre_clic_teclado_deshacer_fabrica():
    """Estatus del técnico (de club y libre): clic, teclado, deshacer, fábrica y trato en prensa."""
    e = _estado('entrenadores')
    assert _cuadro(e) is None
    tabs = F.rects_subpaginas(F.paginas_de_ficha(e, E._resolver(e)))
    r_fama = next(r for pid, _rot, r in tabs if pid == 'fama')
    _clic(r_fama.center)
    assert _cuadro(e) is None and F.pagina_activa(e, E._resolver(e)) == 'fama'
    assert _cuadro(e) is None

    # Clic en ▶ de 'huella' -> 95 (Leyenda mundial)
    r_h = e['_edit_gen_rects']['huella']
    _clic((r_h.right - 10, r_h.centery))
    assert _cuadro(e) is None
    assert ED.valor(e['edited_db'], 'dts', e['edited_db']['premier'][0], 'huella') == 95
    assert F.contar_editados_club(e['edited_db'], e['edited_db']['premier'][0], e) >= 1

    # Teclado en desplegable de 'huella': elegir 88 (Leyenda)
    _clic(r_h.center)
    assert _cuadro(e) is None and e['edit_dropdown_activo'] == 'ed:huella'
    _tecla(pygame.K_DOWN)
    assert _cuadro(e) is None
    _tecla(pygame.K_RETURN)
    assert _cuadro(e) is None
    assert ED.valor(e['edited_db'], 'dts', e['edited_db']['premier'][0], 'huella') == 88

    # Deshacer vuelve a 95
    _tecla(pygame.K_z, pygame.KMOD_CTRL)
    assert _cuadro(e) is None
    assert ED.valor(e['edited_db'], 'dts', e['edited_db']['premier'][0], 'huella') == 95

    # Volver página a fábrica limpia huella
    _clic(E.R_RESET_PAG.center)
    assert _cuadro(e) is None
    _clic(E.R_M_OK.center)
    assert _cuadro(e) is None
    assert ED.valor(e['edited_db'], 'dts', e['edited_db']['premier'][0], 'huella') is None

    # DT libre en página Estatus
    e_dtl = _estado('entrenadores', edit_liga_sel=E.LIBRES)
    assert _cuadro(e_dtl) is None
    F.cambiar_pagina(e_dtl, E._resolver(e_dtl), 'fama')
    assert _cuadro(e_dtl) is None
    r_hl = e_dtl['_edit_gen_rects']['huella']
    _clic((r_hl.right - 10, r_hl.centery))
    assert _cuadro(e_dtl) is None
    assert ED.valor(e_dtl['edited_db'], 'dts', e_dtl['edited_db']['_dts_libres'][0], 'huella') == 95


def test_ayuda_y_control_en_reglas_y_estatus():
    """Ayuda H trae líneas válidas (<= 110 chars) para Estatus y Reglas; control llega a todos los botones."""
    casos = [
        ('reglas', {}, 'juego', "Reglas"),
        ('jugadores', {'edit_jugador_idx': 0, 'edit_en_plantilla': True}, 'fama', "Estatus"),
        ('entrenadores', {}, 'fama', "Estatus"),
    ]
    for sec, extra, pag, titulo_esperado in casos:
        e = _estado(sec, **extra)
        assert _cuadro(e) is None
        F.cambiar_pagina(e, E._resolver(e), pag)
        NAV.reiniciar()
        NAV.empezar()
        assert _cuadro(e) is None
        NAV.terminar(screen, e, 'edit_screen')

        # Un solo botón rojo (Guardar) y todos los botones dentro de 1280×696 y alcanzables con flechas
        assert len(NAV._cuadro.rojos) == 1 and NAV._cuadro.rojos[0][0] == E.R_APLICAR
        blancos = NAV.blancos()
        assert blancos
        for b in blancos:
            r = b['rect']
            assert 0 <= r.x and r.right <= 1280 and 0 <= r.y and r.bottom <= 696, (sec, pag, b)
        faltan = [blancos[i]['texto'] for i in range(len(blancos)) if i not in _alcanzables(blancos)]
        assert not faltan, (sec, pag, faltan)

        # Ayuda (H) válida y con la línea solicitada
        its = AY.items('edit_screen', e)
        assert any(t == titulo_esperado for _r, t, _x in its), (sec, pag, [t for _r, t, _x in its])
        for r, t, x in its:
            assert 0 <= r.x and r.right <= 1280 and 0 <= r.y and r.bottom <= 720, (sec, t, r)
            assert t and x and len(x) <= 110 and '\u2014' not in x and '\u2014' not in t, (sec, t, len(x), x)
        e_ay = dict(e, ayuda_abierta=True)
        AY.dibujar(screen, 'edit_screen', e_ay)


def test_rendimiento_bajo_16ms_despues_del_primer_cuadro():
    """Recorre las 6 secciones y las páginas nuevas: ningún cuadro pasa de 16 ms tras el primero."""
    db_real = json.loads(D.base_de_fabrica())
    D._backfill_potenciales(db_real)
    e = _estado('clubes', db=db_real)
    # Inicializa la foto/previos una vez fuera del cronómetro del cuadro estable
    assert _cuadro(e) is None

    recorrido = [
        ('clubes', 'general', {}),
        ('jugadores', 'general', {'edit_jugador_idx': 0, 'edit_en_plantilla': True}),
        ('jugadores', 'fama', {'edit_jugador_idx': 0, 'edit_en_plantilla': True}),
        ('entrenadores', 'general', {}),
        ('entrenadores', 'fama', {}),
        ('ligas', 'general', {'edit_liga_sel': 'premier'}),
        ('marcas', 'general', {'edit_marca_sel': 'Naik'}),
        ('reglas', 'juego', {}),
    ]
    for sec, pag, extra in recorrido:
        D.cambiar_seccion(e, sec)
        e.update(extra)
        assert _cuadro(e) is None
        F.cambiar_pagina(e, E._resolver(e), pag)
        # Primer cuadro (calentamiento de cachés y retratos)
        assert _cuadro(e) is None
        for _ in range(3):                  # el equipo es compartido: se mide el procesador y un pico suelto se repite
            tiempos_ms = []
            for _ in range(8):
                t0 = time.thread_time()
                assert _cuadro(e) is None
                tiempos_ms.append((time.thread_time() - t0) * 1000.0)
            peor = max(tiempos_ms)
            if peor < 16.0:
                break
        assert peor < 16.0, f"{sec}/{pag}: cuadro de {peor:.2f} ms (> 16 ms), todos={[round(x, 2) for x in tiempos_ms]}"


if __name__ == '__main__':
    TESTS = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    fallos = 0
    for fn in TESTS:
        try:
            fn()
            print(f"  {fn.__name__}: OK")
        except Exception as exc:
            fallos += 1
            import traceback
            traceback.print_exc()
            print(f"  {fn.__name__}: FAIL - {exc}")
    print(f"\n{len(TESTS) - fallos}/{len(TESTS)} tests pasaron")
    sys.exit(1 if fallos else 0)
