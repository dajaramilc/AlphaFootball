# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla del Editor (estilo Manga)
Pestañas Clubes, Jugadores, DT, Ligas y copas y Marcas. A la izquierda país y división, en medio la lista con
buscador y a la derecha la ficha con la camiseta del club. La lógica (guardar, deshacer, validar, clubes...)
vive en editor_datos.py; aquí solo se dibuja y se atienden teclado, ratón y control.
"""
import json
import logging
import os

import pygame

from alpha_football import aspecto, identidad
from alpha_football import paises as _paises
from alpha_football.data.identidad_clubes import DISENOS
from alpha_football.data.patrocinadores import MARCAS
from alpha_football.ui import camiseta, logos_marcas, navegacion
from alpha_football.ui import manga as M
from alpha_football.ui.editor_datos import (                                    # noqa: F401
    ATRIBUTOS, CAMPOS_JUGADOR_P2, COPAS, EDAD_MINIMA, ESTILOS_TACTICOS, ID_BASE_LIBRES, LIBRES, MAX_NOMBRE_COPA,
    MAX_NOMBRE_LIGA, MAX_NOMBRE_MARCA, MINIMO_PLANTILLA, NOMBRE_ESTILO, NOMBRES_COPA, PALETA, PERSONALIDADES,
    POSICIONES, RASGOS_JUGADOR, SECCIONES, _backfill_internacionales,
    _backfill_ligas, _backfill_potenciales, _mensaje, _tipo_div, anotar, asignar_dt, borrar_digito, borrar_jugador,
    borrar_libre, cambiar_division_editor, cambiar_seccion, campos_dt, cargar_base_datos_inicial, ciclar_opcion, correr_scroll,
    deshacer, dt_efectivo, escribir_json, fijar_campo_int, fijar_identidad, fijar_nombre_copa, fijar_nombre_marca,
    fijar_ovr_todos, fijar_patrocinio, fijar_rubro, foto, guardar_base_datos, hex_de, ligas_editor, nombre_de_copa,
    nombre_de_liga, nombre_de_marca, nombre_liga_editor, nuevo_dt_libre, nuevo_jugador_club, nuevo_jugador_libre,
    opciones_nacionalidad, opciones_patro, opciones_sel, overall_de, patrocinio_editor, pestanas_editor,
    prestigio_de, quitar_dt, reemplazar_club, region_editor, restaurar_base, sanear_edad_dt, sanear_edades,
    sanear_jugador, set_nombre_liga_editor, siguiente_id, sin_guardar, subir_de_2a, teclear_entero, teclear_extra,
    validar)

logger = logging.getLogger(__name__)

NOTA_CARRERAS = "Los cambios valen para carreras nuevas; las partidas empezadas no se tocan."
FILAS = 15                       # filas visibles de la lista central
MAX_NOMBRE_CLUB = 30

# --- rects (los usan la ayuda H y las pruebas) ---
R_CABECERA = pygame.Rect(0, 0, 1280, 56)
R_COL_PAISES = pygame.Rect(20, 104, 200, 538)
R_COL_LISTAS = pygame.Rect(232, 104, 396, 536)
R_FORMULARIO = pygame.Rect(636, 104, 624, 536)
R_LIBRES = pygame.Rect(20, 580, 200, 28)
R_NUEVO = pygame.Rect(20, 612, 200, 30)
R_BUSCAR = pygame.Rect(232, 104, 396, 34)
R_ATRAS = pygame.Rect(232, 104, 96, 34)
R_BUSCAR_PLANTILLA = pygame.Rect(336, 104, 292, 34)
R_LISTA_UP, R_LISTA_DOWN = pygame.Rect(604, 146, 24, 30), pygame.Rect(604, 596, 24, 30)

R_APLICAR = pygame.Rect(20, 648, 190, 44)
R_DESHACER = pygame.Rect(218, 648, 120, 44)
R_VOLVER = pygame.Rect(346, 648, 170, 44)
R_RESTAURAR = pygame.Rect(736, 648, 180, 44)
R_ARCHIVO = pygame.Rect(924, 652, 160, 36)
R_EXPORTAR = pygame.Rect(1090, 652, 82, 36)
R_IMPORTAR = pygame.Rect(1178, 652, 82, 36)

R_EQ_NOMBRE = pygame.Rect(652, 166, 360, 36)
R_EQ_PRESUPUESTO = pygame.Rect(652, 228, 220, 36)
R_COLOR_PRINCIPAL = pygame.Rect(652, 298, 130, 30)
R_COLOR_SECUNDARIO = pygame.Rect(790, 298, 130, 30)
R_HEX = pygame.Rect(928, 298, 110, 30)
R_DISENO = pygame.Rect(1046, 298, 196, 30)
R_DORSAL_CLUB = pygame.Rect(808, 374, 60, 30)
R_REEMPLAZAR = pygame.Rect(652, 596, 260, 34)
R_BORRAR_CLUB = pygame.Rect(922, 596, 160, 34)

R_J_NOMBRE = pygame.Rect(652, 166, 290, 36)
R_J_APELLIDO = pygame.Rect(952, 166, 290, 36)
R_J_OVR = pygame.Rect(652, 236, 130, 36)
R_J_EDAD = pygame.Rect(792, 236, 110, 36)
R_J_POTENCIAL = pygame.Rect(912, 236, 140, 36)
R_J_DORSAL = pygame.Rect(1062, 236, 180, 36)
R_J_POSICION = pygame.Rect(652, 306, 200, 36)
R_J_RASGO = pygame.Rect(862, 306, 260, 36)
R_PAG = pygame.Rect(968, 112, 134, 30)
R_BORRAR = pygame.Rect(1112, 112, 130, 30)

R_DT_NOMBRE = pygame.Rect(652, 166, 360, 36)
R_DT_ESTILO = pygame.Rect(652, 236, 300, 36)
R_DT_CALIF = pygame.Rect(970, 236, 130, 36)
R_DT_NAC = pygame.Rect(652, 334, 250, 34)
R_DT_EDAD = pygame.Rect(920, 334, 100, 34)
R_DT_QUITAR = pygame.Rect(652, 396, 150, 32)
R_DT_PREV = pygame.Rect(812, 396, 32, 32)
R_DT_LIBRE = pygame.Rect(848, 396, 220, 32)
R_DT_NEXT = pygame.Rect(1072, 396, 32, 32)
R_DT_ASIGNAR = pygame.Rect(1112, 396, 130, 32)

R_NOMBRE_LIGA = pygame.Rect(652, 180, 590, 38)
R_NOMBRE_MARCA = pygame.Rect(652, 180, 590, 38)
R_MARCA_ORIGINAL = pygame.Rect(652, 232, 250, 32)

R_VENTANA = pygame.Rect(340, 200, 600, 320)
R_M_NOMBRE = pygame.Rect(358, 296, 564, 38)
R_M_A = pygame.Rect(358, 350, 276, 38)            # opciones de la ventana
R_M_B = pygame.Rect(646, 350, 276, 38)
R_M_PREV = pygame.Rect(358, 420, 34, 38)
R_M_SUBIR = pygame.Rect(398, 420, 484, 38)
R_M_NEXT = pygame.Rect(888, 420, 34, 38)
R_M_OK = pygame.Rect(358, 468, 180, 38)
R_M_OTRO = pygame.Rect(548, 468, 186, 38)
R_M_CANCELAR = pygame.Rect(744, 468, 178, 38)

ESPACIOS_PATRO = (('camiseta', "Camiseta"), ('manga', "Manga (ropa)"), ('estadio', "Estadio"))
REGIONES = (('todas', "Todas"), ('global', "Globales"), ('europa', "Europa"), ('sudamerica', "Sudamérica"),
            ('alemania', "Alemania"), ('francia', "Francia"), ('arabia', "Arabia"), ('mls', "MLS"))


def rect_seccion(i: int) -> pygame.Rect:
    """Pestaña i (Clubes, Jugadores, DT, Ligas y copas, Marcas)."""
    return pygame.Rect(20 + i * 150, 62, 144, 34)


def rect_tab_liga(i: int) -> pygame.Rect:
    """Fila i de la columna izquierda: países y copas (o regiones de marcas)."""
    return pygame.Rect(20, 104 + i * 31, 200, 29)


def rect_division(k: int) -> pygame.Rect:
    return pygame.Rect(20 + (k - 1) * 102, 544, 98, 30)


def rect_fila_lista(i: int) -> pygame.Rect:
    """Fila visible i (0-14) de la lista central."""
    return pygame.Rect(232, 146 + i * 32, 368, 31)


def rect_swatch(i: int) -> pygame.Rect:
    return pygame.Rect(652 + i * 37, 336, 33, 28)


def rect_patro_campo(espacio: str, nivel: str) -> pygame.Rect:
    """Caja (dropdown) del rubro o de la marca del espacio (camiseta, manga, estadio)."""
    y = 446 + [esp for esp, _t in ESPACIOS_PATRO].index(espacio) * 34
    return pygame.Rect(752, y, 196, 28) if nivel == 'rubro' else pygame.Rect(956, y, 286, 28)


def rect_campo_p2(k: int) -> pygame.Rect:
    """Caja del campo k de la 2ª página del jugador: 7 filas por columna."""
    col, fila = divmod(k, 7)
    return pygame.Rect(652 + col * 300 + 140, 160 + fila * 40, 140, 30)


def claves_ligas() -> list:
    """Orden de la lista de Ligas y copas: las 12 de primera, las copas y después las segundas."""
    claves = [c for c, _t in ligas_editor()]
    return ([c for c in claves if _tipo_div(c)[1] == 1] + [f"copa:{t}" for t in NOMBRES_COPA]
            + [c for c in claves if _tipo_div(c)[1] == 2])


def marcas_visibles(db: dict, region: str, buscar: str) -> list:
    """Nombres de catálogo que se listan en Marcas."""
    b = buscar.strip().casefold()
    return [m[0] for m in sorted(MARCAS, key=lambda m: m[0].casefold())
            if region in ('todas', m[3]) and b in nombre_de_marca(db, m[0]).casefold()]


# --- estado -----------------------------------------------------------------------------------

def _iniciar(estado: dict) -> dict:
    db = cargar_base_datos_inicial(estado)
    if 'edit_previos' not in estado:            # lo que ya venía mal en el archivo no bloquea el guardado
        estado['edit_previos'] = set(validar(db))
    for k, v in (('edit_seccion', 'clubes'), ('edit_liga_sel', 'premier'), ('edit_equipo_idx', 0),
                 ('edit_jugador_idx', -1), ('edit_en_plantilla', False), ('edit_input_activo', None),
                 ('edit_dropdown_activo', None), ('edit_lista_off', 0), ('edit_buscar', ''),
                 ('edit_filepath', 'alpha_football_db_custom.json'), ('edit_mensaje', ''), ('edit_mensaje_ticks', 0),
                 ('edit_region', 'todas'), ('edit_marca_sel', ''), ('edit_color', 'principal'), ('edit_hex', '')):
        estado.setdefault(k, v)
    if 'edit_guardado' not in estado:
        estado['edit_guardado'] = estado['edit_foto'] = foto(db)
    return db


def _resolver(estado: dict) -> dict:
    """Lo elegido ahora: clubes, club, jugadores, jugador y DT según la pestaña."""
    db, seccion = estado['edited_db'], estado['edit_seccion']
    if seccion not in dict(SECCIONES):
        seccion = estado['edit_seccion'] = 'clubes'
    liga = str(estado['edit_liga_sel'])
    if seccion == 'ligas':
        if liga not in claves_ligas():
            liga = estado['edit_liga_sel'] = 'premier'
    elif liga.startswith('copa:') or (liga == LIBRES and seccion not in ('entrenadores', 'jugadores')):
        liga = estado['edit_liga_sel'] = 'premier'
    s = {'seccion': seccion, 'libres': liga == LIBRES and seccion in ('entrenadores', 'jugadores'),
         'copa': liga in COPAS, 'equipos': [], 'equipo': None, 'jugadores': [], 'jugador': None, 'dt': None}
    if seccion in ('ligas', 'marcas'):
        return s
    if s['libres'] and seccion == 'entrenadores':
        lst = db.setdefault('_dts_libres', [])
        estado['edit_equipo_idx'] = max(0, min(estado['edit_equipo_idx'], len(lst) - 1))
        s['dt'] = lst[estado['edit_equipo_idx']] if lst else None
        return s
    if s['libres']:
        s['jugadores'] = db.setdefault('_libres', [])
    else:
        s['equipos'] = db.get(liga, []) or []
        if s['equipos']:
            estado['edit_equipo_idx'] = max(0, min(estado['edit_equipo_idx'], len(s['equipos']) - 1))
            s['equipo'] = s['equipos'][estado['edit_equipo_idx']]
            s['jugadores'] = s['equipo'].get('jugadores', [])
        if seccion == 'entrenadores':
            s['dt'] = s['equipo']
    if estado['edit_jugador_idx'] >= len(s['jugadores']):
        estado['edit_jugador_idx'] = len(s['jugadores']) - 1 if s['libres'] else -1
    ji = estado['edit_jugador_idx']
    if seccion == 'jugadores' and 0 <= ji < len(s['jugadores']):
        s['jugador'] = s['jugadores'][ji]
    return s


def _en_plantilla(estado: dict, s: dict) -> bool:
    return (s['seccion'] == 'jugadores' and not s['libres']
            and (bool(estado.get('edit_en_plantilla')) or estado['edit_jugador_idx'] >= 0))


def _nombre_jugador(j: dict) -> str:
    return f"{j.get('nombre', '')} {j.get('apellido', '')}".strip()


def _filas(estado: dict, s: dict) -> list:
    """Lista central: [(índice o clave, texto, dato a la derecha, club para la insignia)], ya filtrada."""
    db, seccion = estado['edited_db'], s['seccion']
    if seccion == 'marcas':
        rubro = {m[0]: m[1] for m in MARCAS}
        return [(m, nombre_de_marca(db, m), rubro[m].capitalize(), None)
                for m in marcas_visibles(db, estado['edit_region'], estado['edit_buscar'])]
    if seccion == 'ligas':
        cortos = dict(ligas_editor())
        filas = [(c, nombre_de_copa(db, c[5:]), (_paises.pais_de(c[9:]) or {}).get('corto', "Copa"), None)
                 if c.startswith('copa:')
                 else (c, nombre_de_liga(db, c), cortos[c], None) for c in claves_ligas()]
    elif s['libres'] and seccion == 'entrenadores':
        filas = [(i, x.get('nombre', ''), f"{NOMBRE_ESTILO.get(x.get('estilo'), '')} · {x.get('calif', 0)}", None)
                 for i, x in enumerate(db.get('_dts_libres') or [])]
    elif seccion == 'entrenadores':
        filas = [(i, dt_efectivo(eq)[0] or "(al azar)", eq.get('nombre', ''), eq) for i, eq in enumerate(s['equipos'])]
    elif s['libres'] or _en_plantilla(estado, s):
        filas = [(i, f"{j.get('posicion', 'MED')}  {_nombre_jugador(j)}", str(j.get('overall') or overall_de(j)), None)
                 for i, j in enumerate(s['jugadores'])]
    else:
        filas = [(i, eq.get('nombre', 'Equipo'),
                  f"${int(eq.get('balance', 0) or 0) / 1_000_000:.1f}M" if seccion == 'clubes'
                  else f"{len(eq.get('jugadores') or [])} jug.", eq) for i, eq in enumerate(s['equipos'])]
    b = estado['edit_buscar'].strip().casefold()
    return [f for f in filas if b in f"{f[1]} {f[2] if seccion == 'entrenadores' else ''}".casefold()]


def _actual(estado: dict, s: dict):
    """La clave de la fila elegida."""
    if s['seccion'] == 'marcas':
        return estado['edit_marca_sel']
    if s['seccion'] == 'ligas':
        return estado['edit_liga_sel']
    if s['seccion'] == 'jugadores' and (s['libres'] or _en_plantilla(estado, s)):
        return estado['edit_jugador_idx']
    return estado['edit_equipo_idx']


def _elegir(estado: dict, s: dict, clave) -> None:
    if s['seccion'] == 'marcas':
        estado['edit_marca_sel'] = clave
    elif s['seccion'] == 'ligas':
        estado['edit_liga_sel'] = clave
    elif s['seccion'] == 'jugadores' and (s['libres'] or _en_plantilla(estado, s)):
        estado['edit_jugador_idx'] = clave
    else:
        estado['edit_equipo_idx'] = clave
        estado['edit_jugador_idx'] = -1
    estado.update(edit_input_activo=None, edit_hex='')


def _a_la_vista(estado: dict, s: dict) -> None:
    claves = [f[0] for f in _filas(estado, s)]
    actual = _actual(estado, s)
    if actual in claves:
        correr_scroll(estado, 'edit_lista_off', claves.index(actual), FILAS, len(claves))


def _ir(estado: dict, **cambios) -> None:
    """Cambia de país, división o nivel de la lista."""
    estado.update(edit_equipo_idx=0, edit_jugador_idx=-1, edit_en_plantilla=False, edit_lista_off=0,
                  edit_buscar='', edit_input_activo=None, edit_dropdown_activo=None, edit_hex='')
    estado.update(cambios)


# --- dropdowns ---------------------------------------------------------------------------------

def _opciones_dropdown(tipo: str, estado=None) -> list:
    """[(valor, texto, rect)] de la lista desplegada del dropdown `tipo`."""
    def bajo(r, valores, alto=28):
        y0 = max(104, min(r.bottom, 716 - len(valores) * alto))   # listas largas: suben para caber
        return [(v, t, pygame.Rect(r.x, y0 + i * alto, r.width, alto)) for i, (v, t) in enumerate(valores)]
    if tipo == 'estilo_dt':
        return bajo(R_DT_ESTILO, [(e, NOMBRE_ESTILO.get(e, e)) for e in ESTILOS_TACTICOS], 30)
    if tipo == 'posicion':
        return bajo(R_J_POSICION, [(p, p) for p in POSICIONES], 30)
    if tipo == 'rasgo':
        return bajo(R_J_RASGO, [(r, r.replace('_', ' ').capitalize()) for r in RASGOS_JUGADOR], 30)
    if str(tipo).startswith('patro_') and estado is not None:      # 'patro_<rubro|marca>_<espacio>'
        _p, nivel, esp = tipo.split('_', 2)
        valores = opciones_patro(estado.get('edit_patro_club') or {}, esp, region_editor(estado), nivel)
        textos = {None: "Al azar (dato real si lo hay)", 'ninguno': "Ninguno (sin patrocinador)"}
        db = estado.get('edited_db') or {}
        return bajo(rect_patro_campo(esp, nivel), [
            (v, v.capitalize() if nivel == 'rubro' else textos.get(v) or nombre_de_marca(db, v)) for v in valores], 22)
    return []


def _aplicar_dropdown(estado: dict, s: dict, drop: str, valor) -> None:
    if drop == 'estilo_dt' and s['dt'] is not None:
        s['dt'][campos_dt(s['libres'])[1]] = valor
        if not s['libres']:
            s['dt']['estilo_dt'] = valor            # el estilo del club es el de su DT
    elif drop == 'posicion' and s['jugador'] is not None:
        s['jugador']['posicion'] = valor
    elif drop == 'rasgo' and s['jugador'] is not None:
        s['jugador']['rasgo'] = None if valor == "ninguno" else valor
    elif drop.startswith('patro_') and s['equipo'] is not None:
        _p, nivel, esp = drop.split('_', 2)
        if nivel == 'rubro':
            fijar_rubro(s['equipo'], esp, region_editor(estado), valor)
        else:
            fijar_patrocinio(s['equipo'], esp, valor)


def _dropdown_aplica(s: dict, drop) -> bool:
    if drop == 'estilo_dt':
        return s['seccion'] == 'entrenadores' and s['dt'] is not None
    if drop in ('posicion', 'rasgo'):
        return s['jugador'] is not None
    return str(drop).startswith('patro_') and s['seccion'] == 'clubes' and s['equipo'] is not None


# --- teclear ----------------------------------------------------------------------------------

def _texto_nuevo(actual: str, ev, maximo: int) -> str:
    if ev.key == pygame.K_BACKSPACE:
        return actual[:-1]
    if ev.unicode and ev.unicode.isprintable() and len(actual) < maximo:
        return actual + ev.unicode
    return actual


def _numero_nuevo(actual, ev, maximo: int) -> int:
    if ev.key == pygame.K_BACKSPACE:
        return borrar_digito(actual)
    return teclear_entero(actual, ev.unicode, 0, maximo, len(str(maximo)))


def _escribir(estado: dict, s: dict, ev) -> None:
    """Una tecla en el campo activo."""
    campo, db = estado['edit_input_activo'], estado['edited_db']
    equipo, jug, dt = s['equipo'], s['jugador'], s['dt']
    k_nom, _k_est, k_cal = campos_dt(s['libres'])
    if teclear_extra(campo, ev.key, ev.unicode, jug, dt, 'edad' if s['libres'] else 'dt_edad'):
        return
    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE, pygame.K_TAB):
        estado['edit_input_activo'] = None
        return
    if campo == 'buscar':
        estado['edit_buscar'] = _texto_nuevo(estado['edit_buscar'], ev, 30)
        estado['edit_lista_off'] = 0
    elif campo == 'file_path':
        estado['edit_filepath'] = _texto_nuevo(estado['edit_filepath'], ev, 120)
    elif campo == 'league_name':
        liga = estado['edit_liga_sel']
        if liga.startswith('copa:'):
            fijar_nombre_copa(db, liga[5:], _texto_nuevo(nombre_de_copa(db, liga[5:]), ev, MAX_NOMBRE_COPA))
        else:
            set_nombre_liga_editor(estado, _texto_nuevo(nombre_liga_editor(estado), ev, MAX_NOMBRE_LIGA))
    elif campo == 'marca_name' and estado['edit_marca_sel']:
        m = estado['edit_marca_sel']
        fijar_nombre_marca(db, m, _texto_nuevo(nombre_de_marca(db, m), ev, MAX_NOMBRE_MARCA))
    elif campo == 'team_name' and equipo:
        equipo.setdefault('nombre_original', equipo['nombre'])      # para no perder sus colores
        equipo['nombre'] = _texto_nuevo(equipo['nombre'], ev, MAX_NOMBRE_CLUB)
    elif campo == 'team_budget' and equipo:
        equipo['balance'] = _numero_nuevo(equipo.get('balance', 0), ev, 999_999_999_999)
    elif campo == 'hex' and equipo:
        valor = _texto_nuevo(estado['edit_hex'], ev, 7).upper()
        estado['edit_hex'] = '#' + ''.join(c for c in valor if c in '0123456789ABCDEF')[:6]
        fijar_identidad(equipo, estado['edit_color'], estado['edit_hex'])     # solo con los 6 dígitos
    elif campo == 'dorsal_club' and equipo:
        actual = (equipo.get('identidad') or {}).get('dorsal') or identidad.de(equipo)['dorsal']
        fijar_identidad(equipo, 'dorsal', _numero_nuevo(actual, ev, 99))
    elif campo == 'dt_nombre' and dt is not None:
        dt[k_nom] = _texto_nuevo(str(dt.get(k_nom, '') or ''), ev, 26)
    elif campo == 'dt_calif' and dt is not None:
        dt[k_cal] = _numero_nuevo(dt.get(k_cal, 0), ev, 99)
    elif campo in ('player_name', 'player_apellido') and jug:
        k = 'nombre' if campo == 'player_name' else 'apellido'
        antes = aspecto.normal(_nombre_jugador(jug))
        if not jug.get('cara') and antes in aspecto.FICHAS:
            jug['cara'] = antes                      # le cambian el nombre, no la cara
        jug[k] = _texto_nuevo(str(jug.get(k, '')), ev, 25)
    elif campo == 'player_ovr' and jug:
        ovr = _numero_nuevo(jug.get('overall', 70), ev, 99)
        jug['overall'] = ovr
        for a in ATRIBUTOS:
            jug[a] = ovr
    elif campo == 'player_age' and jug:
        jug['edad'] = _numero_nuevo(jug.get('edad', 25), ev, 99)
    elif campo == 'player_dorsal' and jug:
        jug['dorsal'] = _numero_nuevo(jug.get('dorsal', 0), ev, 99)
        jug.pop('dorsal_club', None)
    elif campo == 'player_potencial' and jug:
        jug['potencial'] = _numero_nuevo(jug.get('potencial', 0), ev, 99)


def _sanear(estado: dict, s: dict) -> None:
    """Al salir de un campo, lo que quedó fuera de rango vuelve a él."""
    if estado.get('edit_input_activo'):
        return
    jug = s['jugador']
    if jug is not None:
        sanear_jugador(jug)
        techo, ovr = int(jug.get('potencial') or 0), int(jug.get('overall') or 0)
        if techo and techo < ovr:
            jug['potencial'] = ovr
    if s['dt'] is not None and s['seccion'] == 'entrenadores':
        sanear_edad_dt(s['dt'], 'edad' if s['libres'] else 'dt_edad')


# --- ventanas ----------------------------------------------------------------------------------

def _abrir_ventana(estado: dict, tipo: str, **datos) -> None:
    estado['edit_modal'] = dict(datos, tipo=tipo)
    estado.update(edit_input_activo=None, edit_dropdown_activo=None)


def _salir(estado: dict) -> str:
    for k in ('edit_mensaje', 'edit_input_activo', 'edit_dropdown_activo', 'edit_modal', 'edit_hist'):
        estado.pop(k, None)
    estado['menu_step'] = 'main'
    return 'menu'


def _guardar(estado: dict) -> bool:
    ok = guardar_base_datos(estado)
    _mensaje(estado, "¡Guardado! Vale para carreras nuevas." if ok
             else estado.get('edit_error') or "Error al escribir en disco.")
    return ok


def _pedir_salida(estado: dict):
    if sin_guardar(estado):
        _abrir_ventana(estado, 'salir')
        return None
    return _salir(estado)


def _ventana(screen, estado: dict, s: dict, eventos: list, click, mouse):
    """Dibuja la ventana abierta y atiende sus botones. Devuelve la pantalla siguiente o None."""
    v, db = estado['edit_modal'], estado['edited_db']
    for ev in eventos:
        if ev.type != pygame.KEYDOWN:
            continue
        if ev.key == pygame.K_ESCAPE:
            estado.pop('edit_modal')
            return None
        if v['tipo'] == 'club_nuevo' and ev.key not in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
            v['nombre'] = _texto_nuevo(v['nombre'], ev, MAX_NOMBRE_CLUB)

    titulos = {'salir': "Hay cambios sin guardar", 'restaurar': "¿Restaurar la base original?",
               'club_nuevo': "Un club nuevo", 'borrar_club': "Borrar un club"}
    M.ventana(screen, R_VENTANA, titulos[v['tipo']])

    def bt(r, t, **kw) -> bool:
        M.boton(screen, r, t, r.collidepoint(mouse), **kw)
        return bool(click and r.collidepoint(click))

    def linea(t, y, px=17, color=M.TINTA):
        M.texto(screen, t, (358, y), px, 'texto', color, ancho=564)

    liga, idx = estado['edit_liga_sel'], estado['edit_equipo_idx']
    club = (s['equipo'] or {}).get('nombre', '')
    if v['tipo'] == 'salir':
        linea("Si sales ahora, lo que no guardaste se pierde.", 270, 19)
        if bt(R_M_OK, "Guardar y salir", principal=True):
            if _guardar(estado):
                return _salir(estado)
            estado.pop('edit_modal')
        if bt(R_M_OTRO, "Salir sin guardar"):
            estado.pop('edited_db', None)
            estado.pop('edit_guardado', None)
            estado.pop('edit_previos', None)
            return _salir(estado)
        if bt(R_M_CANCELAR, "Seguir editando"):
            estado.pop('edit_modal')
    elif v['tipo'] == 'restaurar':
        linea("Se quitan todos tus cambios de la base.", 270, 19)
        linea("Antes se deja una copia .bak con la fecha de hoy.", 298)
        if bt(R_M_OK, "Restaurar", principal=True):
            estado.pop('edit_modal')
            restaurar_base(estado)
        if bt(R_M_CANCELAR, "Cancelar"):
            estado.pop('edit_modal')
    elif v['tipo'] == 'club_nuevo':
        linea(f"Ocupa el sitio de {club}: la liga sigue con 12 clubes.", 270)
        M.campo(screen, R_M_NOMBRE, v['nombre'], True, "Nombre del club nuevo")
        if bt(R_M_A, "Hereda la plantilla", marcado=v['heredar']):
            v['heredar'] = True
        if bt(R_M_B, "Plantilla nueva (22)", marcado=not v['heredar']):
            v['heredar'] = False
        linea(f"Los jugadores de {club} siguen en el nuevo." if v['heredar']
              else f"Los de {club} pasan a «Otros»; llegan 22 de nivel parecido.", 406, 16, M.GRIS)
        if bt(R_M_OK, "Crear club", principal=True):
            motivo = reemplazar_club(db, liga, idx, v['nombre'], v['heredar'])
            if motivo:
                v['error'] = motivo
            else:
                estado.pop('edit_modal')
                estado.update(edit_hex='', edit_buscar='')
                _mensaje(estado, f"{v['nombre'].strip()} entra en lugar de {club}.")
        if v.get('error'):
            linea(v['error'], 440, 17, M.ROJO)
        if bt(R_M_CANCELAR, "Cancelar"):
            estado.pop('edit_modal', None)
    else:                                   # borrar_club
        tipo, div = _tipo_div(liga)
        segunda = (db.get(_paises.clave_db(tipo, 2)) or []) if div == 1 and _paises.tiene_2a(tipo) else []
        linea(f"La liga siempre tiene 12: ¿quién ocupa el sitio de {club}?", 270)
        if bt(R_M_A, "Crear su reemplazo", principal=True):
            _abrir_ventana(estado, 'club_nuevo', nombre='', heredar=False)
            return None
        if segunda:
            linea(f"O sube uno de la 2ª, y {club} baja a ocupar su puesto:", 400, 16, M.GRIS)
            v['j'] = v.get('j', 0) % len(segunda)
            if bt(R_M_PREV, "◀"):
                v['j'] = (v['j'] - 1) % len(segunda)
            if bt(R_M_NEXT, "▶"):
                v['j'] = (v['j'] + 1) % len(segunda)
            if bt(R_M_SUBIR, f"Subir a {segunda[v['j']].get('nombre', '')}"):
                nombre = segunda[v['j']].get('nombre', '')
                if subir_de_2a(db, liga, idx, v['j']):
                    _mensaje(estado, f"{nombre} sube y {club} baja.")
                estado.pop('edit_modal')
        else:
            linea("Aquí no hay 2ª división de donde traer uno.", 400, 16, M.GRIS)
        if bt(R_M_CANCELAR, "Cancelar"):
            estado.pop('edit_modal', None)
    return None


# --- dibujo ------------------------------------------------------------------------------------

class _Ui:
    """Lo común del cuadro: dónde dibujar, el ratón y el clic (que consume quien lo usa)."""

    def __init__(self, screen, estado, click, mouse):
        self.screen, self.estado, self.click, self.mouse = screen, estado, click, mouse

    def pulsado(self, r) -> bool:
        if self.click and pygame.Rect(r).collidepoint(self.click):
            self.click = None
            return True
        return False

    def boton(self, r, t, **kw) -> bool:
        M.boton(self.screen, r, t, pygame.Rect(r).collidepoint(self.mouse), **kw)
        return kw.get('activo', True) and self.pulsado(r)

    def rotulo(self, t, r, ancho=None) -> None:
        """Etiqueta encima de una caja."""
        M.texto(self.screen, t, (r.x, r.y - 2), 15, 'negrita', M.GRIS, 'bottomleft', ancho or r.width)

    def campo(self, r, clave, valor, pista='', numero=False) -> bool:
        activo = self.estado.get('edit_input_activo') == clave
        navegacion.registrar(r, pista or 'CAMPO', campo='num' if numero else 'texto', ok_enter=True)
        M.campo(self.screen, r, str(valor), activo, pista, registrar=False)
        if self.pulsado(r):
            self.estado.update(edit_input_activo=clave, edit_dropdown_activo=None, edit_grupo=None)
            return True
        return False

    def desplegable(self, r, texto, abrir: bool = False) -> bool:
        """Caja con ▼: devuelve True al pulsarla (la lista se dibuja al final)."""
        M.boton(self.screen, r, '', False)
        hover = r.collidepoint(self.mouse)
        if hover or abrir:
            pygame.draw.rect(self.screen, M.TONO, r.inflate(-4, -4))
        M.texto(self.screen, texto, (r.x + 10, r.centery), 17, 'negrita', M.TINTA, 'midleft', r.width - 38)
        M.texto(self.screen, "▼", (r.right - 8, r.centery), 14, 'texto', M.TINTA, 'midright')
        return self.pulsado(r)


def _abrir_dropdown(estado: dict, drop: str, actual=None) -> None:
    ops = [v for v, _t, _r in _opciones_dropdown(drop, estado)]
    estado.update(edit_dropdown_activo=None if estado.get('edit_dropdown_activo') == drop else drop,
                  edit_drop_foco=ops.index(actual) if actual in ops else 0, edit_input_activo=None)


def _izquierda(ui: _Ui, s: dict) -> None:
    estado, seccion = ui.estado, s['seccion']
    if seccion == 'ligas':
        M.vineta(ui.screen, R_COL_PAISES, M.TONO)
        M.parrafo(ui.screen, "Elige una liga o una copa de la lista y ponle el nombre que quieras.",
                  R_COL_PAISES.inflate(-24, -28), 19)
        return
    if seccion == 'marcas':
        for i, (clave, texto) in enumerate(REGIONES):
            if ui.boton(rect_tab_liga(i), texto, marcado=clave == estado['edit_region'], px=17):
                estado.update(edit_region=clave, edit_lista_off=0, edit_input_activo=None)
        return
    tipo_sel, div_sel = _tipo_div(estado['edit_liga_sel'])
    pestanas = [p for p in pestanas_editor() if not (seccion == 'entrenadores' and p[0] in COPAS)]
    nombres = {p['liga_id']: p['nombre'] for p in _paises.PAISES}
    for i, (l_id, _corto) in enumerate(pestanas):
        texto = nombres.get(l_id) or f"Copa: {nombre_de_copa(estado['edited_db'], l_id)}"
        if ui.boton(rect_tab_liga(i), texto, marcado=l_id == tipo_sel and not s['libres'], px=17):
            div = div_sel if div_sel == 1 or _paises.tiene_2a(l_id) else 1       # se conserva la división
            _ir(estado, edit_liga_sel=_paises.clave_db(l_id, div) if div and l_id in _paises.TIPOS_LIGA else l_id)
    if not s['libres'] and div_sel is not None:
        for k in ((1, 2) if _paises.tiene_2a(tipo_sel) else (1,)):
            if ui.boton(rect_division(k), f"{k}ª división", marcado=k == div_sel, px=17) and k != div_sel:
                _ir(estado, edit_liga_sel=_paises.clave_db(tipo_sel, k))
    if seccion in ('entrenadores', 'jugadores'):
        texto = "DT sin club" if seccion == 'entrenadores' else "Jugadores sin club"
        if ui.boton(R_LIBRES, texto, marcado=s['libres'], px=17) and not s['libres']:
            _ir(estado, edit_liga_sel=LIBRES, edit_jugador_idx=0 if seccion == 'jugadores' else -1)


def _boton_nuevo(ui: _Ui, s: dict) -> None:
    """El botón de crear: club (reemplaza a uno), jugador del club, o DT / jugador sin club."""
    estado, db, seccion = ui.estado, ui.estado['edited_db'], s['seccion']
    if seccion == 'clubes' and s['equipo'] and not s['copa']:
        if ui.boton(R_NUEVO, "+ Club nuevo", px=17):
            _abrir_ventana(estado, 'club_nuevo', nombre='', heredar=True)
    elif s['libres']:
        if ui.boton(R_NUEVO, "+ Nuevo DT" if seccion == 'entrenadores' else "+ Nuevo jugador", px=17):
            if seccion == 'entrenadores':
                estado['edit_equipo_idx'] = nuevo_dt_libre(db)
            else:
                estado['edit_jugador_idx'] = nuevo_jugador_libre(db)
            estado.update(edit_input_activo=None, edit_buscar='')
            _a_la_vista(estado, _resolver(estado))
    elif seccion == 'jugadores' and s['equipo']:
        if ui.boton(R_NUEVO, "+ Nuevo jugador", px=17):
            nuevo = nuevo_jugador_club(db, estado['edit_liga_sel'], estado['edit_equipo_idx'])
            if nuevo < 0:
                from alpha_football import market
                _mensaje(estado, f"Plantilla llena ({market.PLANTILLA_MAXIMA}).")
            else:
                estado.update(edit_jugador_idx=nuevo, edit_en_plantilla=True, edit_pag_jugador=1, edit_buscar='')
                _a_la_vista(estado, _resolver(estado))
                _mensaje(estado, "Jugador creado: edítalo a la derecha.")
            estado['edit_input_activo'] = None


def _lista(ui: _Ui, s: dict) -> None:
    estado, screen = ui.estado, ui.screen
    plantilla = _en_plantilla(estado, s)
    if plantilla and ui.boton(R_ATRAS, "◀ Clubes", px=17):
        _ir(estado, edit_equipo_idx=estado['edit_equipo_idx'])
        return
    ui.campo(R_BUSCAR_PLANTILLA if plantilla else R_BUSCAR, 'buscar', estado['edit_buscar'], "Buscar por nombre")
    filas = _filas(estado, s)
    off = estado['edit_lista_off'] = max(0, min(int(estado['edit_lista_off'] or 0), len(filas) - FILAS))
    actual = _actual(estado, s)
    claves = [f[0] for f in filas]
    sel = claves.index(actual) if actual in claves else -1
    if not filas:
        vacio = ("Nada con ese nombre." if estado['edit_buscar'] else
                 "Sin DT libres: crea uno." if s['seccion'] == 'entrenadores' else "Sin jugadores: crea uno.")
        M.texto(screen, vacio, (R_COL_LISTAS.x + 8, 160), 18, 'texto', M.GRIS, ancho=360)
    for k, idx in enumerate(range(off, min(len(filas), off + FILAS))):
        clave, izq, der, club = filas[idx]
        r = rect_fila_lista(k)
        navegacion.fila(r, 'editor', idx, sel, len(filas))
        color, gris = M.fila(screen, r, idx == sel, r.collidepoint(ui.mouse))
        x = r.x + 6
        if club is not None:
            screen.blit(camiseta.insignia(club, 24), (x, r.y + 3))
            x += 30
        d = M.texto(screen, der, (r.right - 8, r.centery), 15, 'texto', gris, 'midright', 128) if der else None
        M.texto(screen, izq, (x, r.centery), 18, 'negrita', color, 'midleft', (d.x if d else r.right) - x - 8)
        if ui.pulsado(r):
            _elegir(estado, s, clave)
            if s['seccion'] == 'jugadores' and not s['libres'] and not plantilla:
                estado.update(edit_en_plantilla=True, edit_buscar='', edit_lista_off=0)
    if len(filas) > FILAS:
        if ui.boton(R_LISTA_UP, "▲"):
            estado['edit_lista_off'] = max(0, off - FILAS + 1)
        if ui.boton(R_LISTA_DOWN, "▼"):
            estado['edit_lista_off'] = min(len(filas) - FILAS, off + FILAS - 1)
        M.deslizador(screen, pygame.Rect(611, 182, 10, 408), off, FILAS, len(filas),
                     pygame.Rect(R_COL_LISTAS.x, 182, R_COL_LISTAS.width, 408),
                     lambda n: estado.__setitem__('edit_lista_off', n))


def _titulo(ui: _Ui, t: str, ancho: int = 590) -> None:
    M.texto(ui.screen, t, (652, 110), 28, 'titulo', M.TINTA, 'topleft', ancho, 24)


def _ficha_club(ui: _Ui, s: dict) -> None:
    estado, screen, club = ui.estado, ui.screen, s['equipo']
    if not club:
        _titulo(ui, "Elige un club de la lista")
        return
    ficha = identidad.de(club)
    _titulo(ui, club.get('nombre') or "Club sin nombre", 390)
    camiseta.dibujar(screen, club, (1136, 204), 150, ficha['dorsal'])
    screen.blit(camiseta.insignia(club, 44), (1197, 112))
    ui.rotulo("Nombre del club" + (" (los de copa no se renombran)" if s['copa'] else ""), R_EQ_NOMBRE)
    if s['copa']:
        M.boton(screen, R_EQ_NOMBRE, club.get('nombre', ''), False, activo=False, registrar=False)
    else:
        ui.campo(R_EQ_NOMBRE, 'team_name', club.get('nombre', ''))
    ui.rotulo("Presupuesto ($)", R_EQ_PRESUPUESTO)
    ui.campo(R_EQ_PRESUPUESTO, 'team_budget', f"{int(club.get('balance', 0) or 0):,}", numero=True)

    ui.rotulo("Colores y camiseta", R_COLOR_PRINCIPAL, 300)
    for clave, texto, r in (('principal', "Principal", R_COLOR_PRINCIPAL),
                            ('secundario', "Secundario", R_COLOR_SECUNDARIO)):
        if ui.boton(r, '', marcado=estado['edit_color'] == clave):
            estado.update(edit_color=clave, edit_hex='', edit_input_activo=None)
        cuadro = pygame.Rect(r.x + 8, r.y + 6, 18, 18)
        pygame.draw.rect(screen, ficha[clave], cuadro)
        pygame.draw.rect(screen, M.GRIS_CLARO, cuadro, 1)
        M.texto(screen, texto, (r.x + 34, r.centery), 17, 'negrita',
                M.PAPEL if estado['edit_color'] == clave or r.collidepoint(ui.mouse) else M.TINTA, 'midleft')
    elegido = hex_de(ficha[estado['edit_color']])
    escribiendo = estado.get('edit_input_activo') == 'hex'
    if ui.campo(R_HEX, 'hex', estado['edit_hex'] if escribiendo else elegido, "#RRGGBB"):
        estado['edit_hex'] = '#'
    if ui.boton(R_DISENO, f"Diseño: {ficha['diseno']}", px=17):
        fijar_identidad(club, 'diseno', ciclar_opcion(ficha['diseno'], list(DISENOS)))
    for i, color in enumerate(PALETA):
        r = rect_swatch(i)
        navegacion.registrar(r, color)
        pygame.draw.rect(screen, identidad._rgb(color), r)
        pygame.draw.rect(screen, M.TINTA, r, 4 if color == elegido else 1)
        if r.collidepoint(ui.mouse):
            pygame.draw.rect(screen, M.ROJO, r.inflate(4, 4), 2)
        if ui.pulsado(r):
            fijar_identidad(club, estado['edit_color'], color)
            estado.update(edit_hex='', edit_input_activo=None)
    M.texto(screen, "Dorsal de la figura", (652, R_DORSAL_CLUB.centery), 17, 'negrita', M.TINTA, 'midleft')
    ui.campo(R_DORSAL_CLUB, 'dorsal_club', (club.get('identidad') or {}).get('dorsal', ficha['dorsal']), numero=True)
    plantilla = club.get('jugadores') or []
    M.texto(screen, f"{len(plantilla)} jugadores · {sum(j.get('posicion') == 'POR' for j in plantilla)} arqueros",
            (1242, R_DORSAL_CLUB.centery), 17, 'texto', M.GRIS, 'midright', 340)

    M.texto(screen, "Patrocinios de la 1ª temporada (en negrita, los editados)", (652, 420), 15, 'negrita', M.GRIS)
    try:
        rubro_de = {m[0]: m[1] for m in MARCAS}
        for esp, etiqueta in ESPACIOS_PATRO:
            marca = patrocinio_editor(club, esp)
            editado = bool((club.get('patrocinios') or {}).get(esp))
            for nivel in ('rubro', 'marca'):
                r = rect_patro_campo(esp, nivel)
                if nivel == 'rubro':
                    texto, actual = rubro_de.get(marca, "—").capitalize(), rubro_de.get(marca)
                else:
                    texto = ("Ninguno" if marca == 'ninguno' else "Al azar" if not marca
                             else nombre_de_marca(estado['edited_db'], marca))
                    actual = marca
                navegacion.registrar(r, texto)
                pygame.draw.rect(screen, M.TONO if r.collidepoint(ui.mouse) else M.PAPEL, r)
                pygame.draw.rect(screen, M.TINTA, r, 2)
                M.texto(screen, texto, (r.x + 10, r.centery), 16,
                        'negrita' if editado and nivel == 'marca' else 'texto', M.TINTA, 'midleft', r.width - 36)
                M.texto(screen, "▼", (r.right - 8, r.centery), 14, 'texto', M.TINTA, 'midright')
                if ui.pulsado(r):
                    estado['edit_patro_club'] = club
                    _abrir_dropdown(estado, f"patro_{nivel}_{esp}", actual)
            M.texto(screen, etiqueta, (652, rect_patro_campo(esp, 'rubro').centery), 16, 'texto', M.TINTA, 'midleft', 96)
    except Exception as e:
        logger.error(f"Patrocinios en el editor: {e}")
    if not s['copa']:
        if ui.boton(R_REEMPLAZAR, "Cambiar por un club nuevo", px=17):
            _abrir_ventana(estado, 'club_nuevo', nombre='', heredar=True)
        if ui.boton(R_BORRAR_CLUB, "Borrar club", px=17):
            _abrir_ventana(estado, 'borrar_club')
    else:
        M.texto(screen, "Los clubes de copa no se crean ni se borran.", (652, 612), 16, 'texto', M.GRIS, 'midleft')


def _ficha_dt(ui: _Ui, s: dict) -> None:
    estado, screen, dt, libres = ui.estado, ui.screen, s['dt'], s['libres']
    db = estado['edited_db']
    if dt is None:
        _titulo(ui, "Crea un DT sin club" if libres else "Elige un DT de la lista")
        return
    k_nom, _k_est, k_cal = campos_dt(libres)
    if libres:
        nombre, estilo, calif = (dt.get('nombre', ''), dt.get('estilo') or 'anchelottismo', int(dt.get('calif', 0) or 0))
        _titulo(ui, "DT sin club", 450)
        if ui.boton(R_BORRAR, "Borrar", px=17):
            borrar_libre(db, '_dts_libres', estado['edit_equipo_idx'])
            estado['edit_input_activo'] = None
            _mensaje(estado, "Borrado de los libres.")
            return
    else:
        nombre, estilo, calif = dt_efectivo(dt)
        _titulo(ui, f"DT de {dt.get('nombre', '')}")
    propio = str(dt.get(k_nom, '') or '')
    ui.rotulo("Nombre del DT" if libres else "Nombre del DT (vacío = el real)", R_DT_NOMBRE)
    escribiendo = estado.get('edit_input_activo') == 'dt_nombre'
    if ui.campo(R_DT_NOMBRE, 'dt_nombre', propio, nombre or "uno al azar") and not libres:
        dt.pop('dt_sin', None)                      # escribirle un nombre le devuelve el DT al club
    if not propio and not escribiendo:
        M.texto(screen, nombre or "uno al azar", (R_DT_NOMBRE.x + 10, R_DT_NOMBRE.centery), 18, 'texto', M.GRIS,
                'midleft')
    ui.rotulo("Estilo táctico", R_DT_ESTILO)
    if ui.desplegable(R_DT_ESTILO, NOMBRE_ESTILO.get(estilo, estilo)):
        _abrir_dropdown(estado, 'estilo_dt', estilo)
    ui.rotulo("Calificación (1-99)", R_DT_CALIF)
    if ui.campo(R_DT_CALIF, 'dt_calif', dt.get(k_cal) or calif, numero=True) and not dt.get(k_cal):
        dt[k_cal] = calif
    try:
        from types import SimpleNamespace
        from alpha_football import entrenadores as EN
        c = int(dt.get(k_cal) or calif)
        sueldo = (EN.sueldo_pedido(c) if libres else
                  EN.sueldo_inicial(SimpleNamespace(balance=int(dt.get('balance', 0) or 0)), c))
        M.texto(screen, f"Sueldo anual: ${sueldo / 1_000_000:.2f}M · lo contrata quien no gaste en él más del "
                f"{int(EN.FRAC_SUELDO_DT * 100)}% de su saldo", (652, 290), 16, 'texto', M.GRIS, ancho=590)
    except Exception as e:
        logger.debug(f"Sueldo del DT en el editor: {e}")
    k_nac, k_edad = ('nacionalidad', 'edad') if libres else ('dt_nacionalidad', 'dt_edad')
    nac = str(dt.get(k_nac, '') or '')
    ui.rotulo("Nacionalidad (clic cambia)", R_DT_NAC)
    if ui.boton(R_DT_NAC, nac or "Al azar", px=18):
        dt[k_nac] = ciclar_opcion(nac, opciones_nacionalidad(db))
        estado['edit_input_activo'] = None
    ui.rotulo("Edad (0 = azar)", R_DT_EDAD, 120)
    ui.campo(R_DT_EDAD, 'dtx:edad', int(dt.get(k_edad) or 0), numero=True)
    M.texto(screen, f"Prestigio: {prestigio_de(dt.get(k_cal) or calif)}", (1040, R_DT_EDAD.centery), 18, 'negrita',
            M.TINTA, 'midleft')
    if libres:
        return
    libres_dt = db.get('_dts_libres') or []
    i = estado['edit_dt_libre_idx'] = max(0, min(int(estado.get('edit_dt_libre_idx', 0) or 0), len(libres_dt) - 1))
    if dt.get('dt_sin'):
        M.texto(screen, "Sin DT: habrá uno nuevo", (R_DT_QUITAR.x, R_DT_QUITAR.centery), 16, 'negrita', M.ROJO,
                'midleft', R_DT_QUITAR.width)
    elif ui.boton(R_DT_QUITAR, "Quitar DT", px=17):
        quitar_dt(db, dt)
        _mensaje(estado, "DT quitado: pasó a los libres.")
    if ui.boton(R_DT_PREV, "◀") and libres_dt:
        estado['edit_dt_libre_idx'] = (i - 1) % len(libres_dt)
    if ui.boton(R_DT_NEXT, "▶") and libres_dt:
        estado['edit_dt_libre_idx'] = (i + 1) % len(libres_dt)
    otro = libres_dt[i] if libres_dt else None
    M.vineta(screen, R_DT_LIBRE, M.TONO, borde=2)
    M.texto(screen, f"{otro.get('nombre', '')} ({int(otro.get('calif', 0) or 0)})" if otro else "Sin DT libres",
            R_DT_LIBRE.center, 16, 'texto', M.TINTA, 'center', R_DT_LIBRE.width - 12)
    if ui.boton(R_DT_ASIGNAR, "Asignar", px=17):
        _mensaje(estado, "DT asignado al club." if asignar_dt(db, dt, estado['edit_dt_libre_idx'])
                 else "No hay DT libres para asignar.")
    if s['equipo']:
        camiseta.dibujar(screen, s['equipo'], (947, 540), 150, None)


def _ficha_jugador(ui: _Ui, s: dict) -> None:
    estado, screen, j = ui.estado, ui.screen, s['jugador']
    if j is None:
        _titulo(ui, "Crea un jugador sin club" if s['libres'] else "Elige un club y un jugador")
        if not s['libres'] and s['equipo']:
            M.texto(screen, s['equipo'].get('nombre', ''), (947, 200), 24, 'titulo', M.TINTA, 'center', 500)
            camiseta.dibujar(screen, s['equipo'], (947, 360), 220, identidad.de(s['equipo'])['dorsal'])
        return
    _titulo(ui, _nombre_jugador(j) or "Jugador sin nombre", 300)
    if ui.boton(R_BORRAR, "Borrar", px=17):
        if s['libres']:
            borrar_libre(estado['edited_db'], '_libres', estado['edit_jugador_idx'])
            _mensaje(estado, "Borrado de los libres.")
        else:
            motivo = borrar_jugador(s['equipo'], estado['edit_jugador_idx'])
            _mensaje(estado, motivo or "Jugador borrado.")
            if not motivo:
                estado.update(edit_jugador_idx=-1, edit_en_plantilla=True)
        estado['edit_input_activo'] = None
        return
    pag2 = estado.get('edit_pag_jugador', 1) == 2
    if ui.boton(R_PAG, "◀ Página 1" if pag2 else "Página 2 ▶", px=17):
        estado.update(edit_pag_jugador=1 if pag2 else 2, edit_input_activo=None, edit_dropdown_activo=None)
        return
    if pag2:
        for k, (clave, etiqueta, tipo, _a, _b) in enumerate(CAMPOS_JUGADOR_P2):
            caja = rect_campo_p2(k)
            M.texto(screen, etiqueta, (caja.x - 140, caja.centery), 17, 'texto', M.TINTA, 'midleft', 132)
            if tipo == 'int':
                try:
                    valor = int(float(j.get(clave, 0) or 0))
                except (TypeError, ValueError):
                    valor = 0
                texto = f"{valor:,}" if clave in ('salario', 'clausula') else str(valor)
                if valor == 0 and clave in ('penales', 'resistencia', 'salario') and \
                        estado.get('edit_input_activo') != f"p2:{clave}":
                    texto = "auto"
                ui.campo(caja, f"p2:{clave}", texto, numero=True)
            else:
                actual = str(j.get(clave, '') or '')
                if ui.boton(caja, actual.capitalize() or "—", px=16):
                    j[clave] = ciclar_opcion(actual, opciones_sel(clave, estado['edited_db']))
                    estado['edit_input_activo'] = None
        M.parrafo(screen, "Personalidad y nacionalidad cambian con un clic. En Penales, Resistencia y Salario, "
                  "0 = automático. El valor de mercado lo calcula el juego.", (652, 456, 590, 60), 17, 'texto', M.GRIS)
        return
    for r, clave, rot, valor, num in (
            (R_J_NOMBRE, 'player_name', "Nombre", j.get('nombre', ''), False),
            (R_J_APELLIDO, 'player_apellido', "Apellido", j.get('apellido', ''), False),
            (R_J_OVR, 'player_ovr', "Media (máx. 99)", j.get('overall', 70), True),
            (R_J_EDAD, 'player_age', "Edad", j.get('edad', 25), True),
            (R_J_POTENCIAL, 'player_potencial', "Potencial", j.get('potencial') or j.get('overall', 70) or 70, True),
            (R_J_DORSAL, 'player_dorsal', "Dorsal (0 = auto)", int(j.get('dorsal') or 0), True)):
        ui.rotulo(rot, r)
        ui.campo(r, clave, valor, numero=num)
    ui.rotulo("Posición", R_J_POSICION)
    if ui.desplegable(R_J_POSICION, j.get('posicion', 'DEF')):
        _abrir_dropdown(estado, 'posicion', j.get('posicion'))
    ui.rotulo("Rasgo especial", R_J_RASGO)
    rg = j.get('rasgo') or 'ninguno'
    if ui.desplegable(R_J_RASGO, str(rg).replace('_', ' ').capitalize()):
        _abrir_dropdown(estado, 'rasgo', rg)
    club = s['equipo'] if not s['libres'] else None
    if club:
        M.texto(screen, club.get('nombre', ''), (947, 390), 24, 'titulo', M.TINTA, 'center', 520)
        camiseta.dibujar(screen, club, (947, 520), 200, int(j.get('dorsal') or 0) or None)


def _ficha_nombre(ui: _Ui, s: dict) -> None:
    estado, screen, db = ui.estado, ui.screen, ui.estado['edited_db']
    liga = estado['edit_liga_sel']
    if liga.startswith('copa:'):
        pais = _paises.pais_de(liga[9:]) if liga.startswith('copa:nac_') else None
        _titulo(ui, f"Copa de {pais['nombre']}" if pais else "Copa internacional")
        ui.rotulo(f"Nombre de la copa (máx. {MAX_NOMBRE_COPA}; vacío = el original)", R_NOMBRE_LIGA)
        ui.campo(R_NOMBRE_LIGA, 'league_name', nombre_de_copa(db, liga[5:]), "El original")
        M.texto(screen, f"De fábrica: {_paises.COPAS_DEFECTO[liga[5:]]}", (652, 232), 17, 'texto', M.GRIS)
    else:
        tipo, div = _tipo_div(liga)
        _titulo(ui, f"Liga {dict(ligas_editor()).get(liga, '')}")
        ui.rotulo(f"Nombre de la liga (máx. {MAX_NOMBRE_LIGA}; vacío = el original)", R_NOMBRE_LIGA)
        ui.campo(R_NOMBRE_LIGA, 'league_name', nombre_liga_editor(estado), "El original")
        M.texto(screen, f"De fábrica: {_paises.nombre_liga_defecto(tipo, div)}", (652, 232), 17, 'texto', M.GRIS,
                ancho=590)
        y = 290
        for i, eq in enumerate(db.get(liga) or []):
            x, fy = 652 + (i % 2) * 300, y + (i // 2) * 44
            screen.blit(camiseta.insignia(eq, 32), (x, fy))
            M.texto(screen, eq.get('nombre', ''), (x + 42, fy + 16), 18, 'texto', M.TINTA, 'midleft', 244)


def _ficha_marca(ui: _Ui, s: dict) -> None:
    estado, screen, db = ui.estado, ui.screen, ui.estado['edited_db']
    original = estado['edit_marca_sel']
    fila = next((m for m in MARCAS if m[0] == original), None)
    if not fila:
        _titulo(ui, "Elige una marca de la lista")
        return
    nombre = nombre_de_marca(db, original)
    _titulo(ui, nombre or original)
    ui.rotulo(f"Nombre de la marca (máx. {MAX_NOMBRE_MARCA})", R_NOMBRE_MARCA)
    ui.campo(R_NOMBRE_MARCA, 'marca_name', nombre, "Sin nombre")
    if ui.boton(R_MARCA_ORIGINAL, "Volver al original", activo=original in (db.get('_marcas') or {}), px=17):
        db['_marcas'].pop(original, None)
        estado['edit_input_activo'] = None
    M.texto(screen, f"De fábrica: {original} · {fila[1]} · {dict(REGIONES).get(fila[3], fila[3])}", (652, 290), 17,
            'texto', M.GRIS, ancho=590)
    img = logos_marcas.logo(nombre or original, 320, 130)
    screen.blit(img, img.get_rect(center=(947, 440)))


def _abajo(ui: _Ui, s: dict):
    estado = ui.estado
    if ui.boton(R_APLICAR, "Guardar", principal=not estado.get('edit_modal')):
        _guardar(estado)
    if ui.boton(R_DESHACER, "Deshacer", activo=bool(estado.get('edit_hist')), px=18):
        deshacer(estado)
        _mensaje(estado, "Deshecho.")
        return None
    if ui.boton(R_VOLVER, "Volver al menú", px=18):
        return _pedir_salida(estado)
    if ui.boton(R_RESTAURAR, "Restaurar base", px=18):
        _abrir_ventana(estado, 'restaurar')
    ui.campo(R_ARCHIVO, 'file_path', estado['edit_filepath'], "Archivo")
    db = estado['edited_db']
    if ui.boton(R_EXPORTAR, "Exportar", px=16):
        try:
            sanear_edades(db)
            escribir_json(estado['edit_filepath'], db)
            _mensaje(estado, f"Exportado a {estado['edit_filepath']}")
        except Exception as e:
            _mensaje(estado, f"Error al exportar: {str(e)[:40]}")
    if ui.boton(R_IMPORTAR, "Importar", px=16):
        try:
            ruta = estado['edit_filepath']
            if not os.path.exists(ruta):
                _mensaje(estado, "El archivo no existe.")
                return None
            with open(ruta, "r", encoding="utf-8") as f:
                traida = json.load(f)
            if not any(lid in traida for lid in _paises.TIPOS_LIGA):
                _mensaje(estado, "Archivo JSON inválido.")
                return None
            _backfill_ligas(traida)                 # se completa igual que al cargar del disco
            _backfill_internacionales(traida)
            _backfill_potenciales(traida)
            estado['edited_db'] = traida
            _ir(estado)
            _mensaje(estado, "Importado. Guarda para que valga.")
        except Exception as e:
            _mensaje(estado, f"Error al importar: {str(e)[:40]}")
    return None


def _dibujar_dropdown(screen, estado: dict, s: dict, mouse) -> None:
    drop = estado.get('edit_dropdown_activo')
    if not drop or not _dropdown_aplica(s, drop):
        return
    navegacion.propio()      # la lista desplegada se mueve con sus propias flechas
    foco = int(estado.get('edit_drop_foco', 0) or 0)
    for i, (_v, texto, r) in enumerate(_opciones_dropdown(drop, estado)):
        encima = r.collidepoint(mouse) or i == foco
        pygame.draw.rect(screen, M.TINTA if encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 1)
        M.texto(screen, texto, (r.x + 12, r.centery), 16, 'texto', M.PAPEL if encima else M.TINTA, 'midleft',
                r.width - 20)


def _teclado(estado: dict, s: dict, ev):
    """Teclado sin campo activo. Devuelve la pantalla siguiente o None."""
    seccion = s['seccion']
    if ev.key == pygame.K_ESCAPE:
        return _pedir_salida(estado)
    ctrl = getattr(ev, 'mod', 0) & pygame.KMOD_CTRL
    if ctrl and ev.key == pygame.K_s:
        _guardar(estado)
    elif ctrl and ev.key == pygame.K_z:
        _mensaje(estado, "Deshecho." if deshacer(estado) else "No hay nada que deshacer.")
    elif ev.key == pygame.K_TAB:
        claves = [c for c, _t in SECCIONES]
        cambiar_seccion(estado, claves[(claves.index(seccion) + (-1 if ev.mod & pygame.KMOD_SHIFT else 1)) % 5])
    elif ev.key in (pygame.K_UP, pygame.K_DOWN):
        claves = [f[0] for f in _filas(estado, s)]
        if claves:
            actual = _actual(estado, s)
            i = claves.index(actual) + (-1 if ev.key == pygame.K_UP else 1) if actual in claves else 0
            _elegir(estado, s, claves[max(0, min(len(claves) - 1, i))])
            _a_la_vista(estado, _resolver(estado))
    elif ev.key == pygame.K_RIGHT and seccion == 'jugadores' and not s['libres'] and s['jugadores'] \
            and estado['edit_jugador_idx'] < 0:
        estado.update(edit_jugador_idx=0, edit_en_plantilla=True, edit_buscar='', edit_lista_off=0)
    elif ev.key == pygame.K_LEFT and seccion == 'jugadores' and not s['libres']:
        estado.update(edit_jugador_idx=-1, edit_en_plantilla=False, edit_buscar='', edit_lista_off=0)
        _a_la_vista(estado, _resolver(estado))
    return None


def render(screen: pygame.Surface, estado: dict) -> str | None:
    """Un cuadro del editor."""
    try:
        db = _iniciar(estado)
        s = _resolver(estado)
        estado['texto_activo'] = bool(estado.get('edit_input_activo') or estado.get('edit_modal'))
        mouse = pygame.mouse.get_pos()
        click, rueda = None, 0
        eventos = list(pygame.event.get())
        modal = estado.get('edit_modal')
        for ev in eventos:
            if ev.type == pygame.QUIT:
                return "quit"
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                click = ev.pos
            elif ev.type == pygame.MOUSEWHEEL:
                rueda += ev.y
        hubo = bool(click) or any(e.type == pygame.KEYDOWN for e in eventos)
        if rueda and not modal:
            estado['edit_lista_off'] = max(0, estado['edit_lista_off'] - rueda * 3)

        # Teclado: campo activo, lista desplegada o navegación
        drop = estado.get('edit_dropdown_activo')
        for ev in eventos if not modal else ():
            if ev.type != pygame.KEYDOWN:
                continue
            if drop:
                ops = _opciones_dropdown(drop, estado)
                foco = int(estado.get('edit_drop_foco', 0) or 0)
                if ev.key in (pygame.K_DOWN, pygame.K_UP) and ops:
                    estado['edit_drop_foco'] = (foco + (1 if ev.key == pygame.K_DOWN else -1)) % len(ops)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and ops:
                    click = ops[foco % len(ops)][2].center
                elif ev.key == pygame.K_ESCAPE:
                    estado['edit_dropdown_activo'] = drop = None
            elif estado.get('edit_input_activo') and not (getattr(ev, 'mod', 0) & pygame.KMOD_CTRL
                                                         and ev.key in (pygame.K_s, pygame.K_z)):
                _escribir(estado, s, ev)
                s = _resolver(estado)
            else:
                destino = _teclado(estado, s, ev)
                if destino:
                    return destino
                if estado.get('edit_modal'):
                    break
                s = _resolver(estado)
        db = estado['edited_db']

        # Con un dropdown abierto el clic es SOLO suyo: elige o, si cae fuera, lo cierra
        if drop and click and not modal:
            for valor, _t, r in _opciones_dropdown(drop, estado):
                if r.collidepoint(click) and _dropdown_aplica(s, drop):
                    _aplicar_dropdown(estado, s, drop, valor)
                    break
            estado['edit_dropdown_activo'] = None
            click = None

        s = _resolver(estado)
        _sanear(estado, s)
        abierta = estado.get('edit_modal')
        ui = _Ui(screen, estado, None if abierta else click, (-1, -1) if abierta else mouse)

        M.papel(screen)
        pygame.draw.rect(screen, M.TINTA, R_CABECERA)
        M.texto(screen, "Editor", (24, R_CABECERA.centery), 40, 'titulo', M.PAPEL, 'midleft')
        M.texto(screen, NOTA_CARRERAS, (1256, R_CABECERA.centery), 18, 'texto', M.GRIS_CLARO, 'midright', 900)
        for i, (clave, texto) in enumerate(SECCIONES):
            activa = clave == s['seccion']
            if ui.boton(rect_seccion(i), texto, marcado=activa, pestana='seccion', activa=activa):
                cambiar_seccion(estado, clave)
                return None

        _izquierda(ui, s)
        s = _resolver(estado)
        _lista(ui, s)
        s = _resolver(estado)
        _boton_nuevo(ui, s)
        s = _resolver(estado)
        M.vineta(screen, R_FORMULARIO)
        {'clubes': _ficha_club, 'jugadores': _ficha_jugador, 'entrenadores': _ficha_dt,
         'ligas': _ficha_nombre, 'marcas': _ficha_marca}[s['seccion']](ui, s)
        destino = _abajo(ui, _resolver(estado))
        if destino:
            return destino
        s = _resolver(estado)
        _dibujar_dropdown(screen, estado, s, mouse)

        msg = estado.get('edit_mensaje', '')
        if msg and pygame.time.get_ticks() - estado.get('edit_mensaje_ticks', 0) > 4000:
            estado['edit_mensaje'] = msg = ''
        if msg:
            malo = not any(p in msg for p in ("Guardado", "Exportado", "Importado", "creado", "asignado", "quitado",
                                              "entra", "sube", "restaurada", "Deshecho", "borrado", "Borrado"))
            M.aviso(screen, msg, (1010, 79), malo=malo, px=17)

        if estado.get('edit_modal'):
            destino = _ventana(screen, estado, s, eventos if modal else [], click if modal else None, mouse)
            if destino:
                return destino
        if hubo and 'edited_db' in estado:
            anotar(estado, estado.get('edit_input_activo'))
    except Exception as e:
        logger.error(f"Error crítico en pantalla del editor: {e}", exc_info=True)
        return 'menu'
    return None
