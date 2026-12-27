# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla del Editor (estilo Manga)
Pestañas Clubes, Jugadores, DT, Ligas y copas y Marcas. A la izquierda país y división, en medio la lista con
buscador y conteo de cambios, y a la derecha la ficha con pestañas de página y vistas previas vivas.
La lógica base vive en editor_datos.py y las fichas genéricas en editor_fichas.py.
"""
from __future__ import annotations

import json
import logging
import os

import pygame

from alpha_football import aspecto, capitan, identidad
from alpha_football import paises as _paises
from alpha_football.data.identidad_clubes import DISENOS
from alpha_football.data.patrocinadores import MARCAS
from alpha_football.models import Jugador
from alpha_football.ui import camiseta, logos_marcas, navegacion
from alpha_football.ui import editor_fichas as F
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
from alpha_football.ui.editor_fichas import R_CONTENIDO, R_PAG, R_PIE_FICHA, R_RESET_PAG, R_SUBTABS  # noqa: F401

logger = logging.getLogger(__name__)

NOTA_CARRERAS = "Los cambios valen para carreras nuevas; las partidas empezadas no se tocan."
NOTA_REGLAS = "Las reglas valen para todas tus partidas, también las empezadas."
FILAS = 15                       # filas visibles de la lista central
MAX_NOMBRE_CLUB = 30

# --- rectángulos (los usan la ayuda H y las pruebas; todo acaba en y <= 696) ---
R_CABECERA = pygame.Rect(0, 0, 1280, 52)
R_COL_PAISES = pygame.Rect(16, 100, 188, 540)
R_COL_LISTAS = pygame.Rect(216, 100, 352, 540)
R_FORMULARIO = pygame.Rect(580, 100, 684, 540)
R_LIBRES = pygame.Rect(16, 560, 188, 32)
R_NUEVO = pygame.Rect(16, 598, 188, 38)
R_BUSCAR = pygame.Rect(216, 100, 352, 34)
R_ATRAS = pygame.Rect(216, 100, 96, 34)
R_BUSCAR_PLANTILLA = pygame.Rect(318, 100, 250, 34)
R_LISTA_UP, R_LISTA_DOWN = pygame.Rect(544, 140, 24, 30), pygame.Rect(544, 604, 24, 30)

# Barra inferior (y = 648..690, estrictamente por encima de y = 696)
R_APLICAR = pygame.Rect(16, 648, 176, 42)
R_DESHACER = pygame.Rect(200, 648, 118, 42)
R_VOLVER = pygame.Rect(326, 648, 156, 42)
R_RESTAURAR = pygame.Rect(686, 648, 178, 42)
R_ARCHIVO = pygame.Rect(872, 651, 206, 36)
R_EXPORTAR = pygame.Rect(1084, 651, 86, 36)
R_IMPORTAR = pygame.Rect(1176, 651, 88, 36)

# Clubes página 1 (General)
R_EQ_NOMBRE = pygame.Rect(592, 218, 396, 34)
R_EQ_PRESUPUESTO = pygame.Rect(592, 282, 218, 34)
R_COLOR_PRINCIPAL = pygame.Rect(592, 360, 126, 30)
R_COLOR_SECUNDARIO = pygame.Rect(724, 360, 134, 30)
R_HEX = pygame.Rect(864, 360, 102, 30)
R_DISENO = pygame.Rect(972, 360, 188, 30)
R_DORSAL_CLUB = pygame.Rect(1166, 360, 86, 30)
R_REEMPLAZAR = pygame.Rect(592, 602, 226, 30)
R_BORRAR_CLUB = pygame.Rect(824, 602, 140, 30)

# Jugadores página 1 (General)
R_J_NOMBRE = pygame.Rect(592, 222, 198, 34)
R_J_APELLIDO = pygame.Rect(798, 222, 198, 34)
R_J_OVR = pygame.Rect(592, 288, 92, 34)
R_J_EDAD = pygame.Rect(692, 288, 86, 34)
R_J_POTENCIAL = pygame.Rect(786, 288, 100, 34)
R_J_DORSAL = pygame.Rect(894, 288, 102, 34)
R_J_POSICION = pygame.Rect(592, 354, 180, 34)
R_J_RASGO = pygame.Rect(780, 354, 216, 34)
R_BORRAR = pygame.Rect(1142, 111, 110, 30)

# DT página 1 (General)
R_DT_NOMBRE = pygame.Rect(592, 222, 408, 34)
R_DT_ESTILO = pygame.Rect(592, 288, 272, 34)
R_DT_CALIF = pygame.Rect(872, 288, 128, 34)
R_DT_NAC = pygame.Rect(592, 372, 220, 34)
R_DT_EDAD = pygame.Rect(820, 372, 92, 34)
R_DT_QUITAR = pygame.Rect(592, 434, 128, 34)
R_DT_PREV = pygame.Rect(726, 434, 32, 34)
R_DT_LIBRE = pygame.Rect(762, 434, 218, 34)
R_DT_NEXT = pygame.Rect(984, 434, 32, 34)
R_DT_ASIGNAR = pygame.Rect(1022, 434, 114, 34)

# Ligas, copas y marcas
R_NOMBRE_LIGA = pygame.Rect(592, 224, 656, 38)
R_NOMBRE_MARCA = pygame.Rect(592, 224, 656, 38)
R_MARCA_ORIGINAL = pygame.Rect(592, 602, 220, 30)

# Ventanas modales
R_VENTANA = pygame.Rect(340, 200, 600, 320)
R_M_NOMBRE = pygame.Rect(358, 296, 564, 38)
R_M_A = pygame.Rect(358, 350, 276, 38)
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
    """Pestaña i (Clubes, Jugadores, DT, Ligas y copas, Marcas, Reglas)."""
    return pygame.Rect(16 + i * 140, 58, 134, 34)


def rect_tab_liga(i: int) -> pygame.Rect:
    """Fila i de la columna izquierda: países y copas (o regiones de marcas)."""
    return pygame.Rect(16, 126 + i * 28, 188, 26)


def rect_division(k: int) -> pygame.Rect:
    """Botón 1ª / 2ª división en el pie de la columna izquierda."""
    return pygame.Rect(16 + (k - 1) * 96, 524, 92, 30)


def rect_fila_lista(i: int) -> pygame.Rect:
    """Fila visible i (0-14) de la lista central."""
    return pygame.Rect(216, 140 + i * 33, 324, 32)


def rect_swatch(i: int) -> pygame.Rect:
    """Muestra i de la paleta rápida de colores del club."""
    return pygame.Rect(592 + i * 41, 398, 37, 28)


def rect_patro_campo(espacio: str, nivel: str) -> pygame.Rect:
    """Caja (dropdown) del rubro o de la marca del espacio (camiseta, manga, estadio)."""
    y = 466 + [esp for esp, _t in ESPACIOS_PATRO].index(espacio) * 40
    return pygame.Rect(706, y, 190, 32) if nivel == 'rubro' else pygame.Rect(904, y, 310, 32)


def rect_campo_p2(k: int) -> pygame.Rect:
    """Caja del campo k de la página Atributos del jugador: 7 filas por columna."""
    col, fila = divmod(k, 7)
    return pygame.Rect(592 + col * 334 + 134, 210 + fila * 44, 152, 32)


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
                 ('edit_region', 'todas'), ('edit_marca_sel', ''), ('edit_color', 'principal'), ('edit_hex', ''),
                 ('edit_gen_scroll', 0), ('edit_drop_off', 0)):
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
    if seccion in ('ligas', 'marcas', 'reglas'):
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
    """Lista central: [(índice o clave, texto, dato a la derecha, club, conteo_editados)], ya filtrada."""
    db, seccion = estado['edited_db'], s['seccion']
    if seccion == 'reglas':
        # Una sola entrada fija para las reglas generales del juego, con su conteo de cambios
        n_ed = F.contar_editados_pagina(db, estado, s, 'juego', F.obtener_edicion(estado))
        return [('juego', "Reglas del juego", "", None, n_ed)]
    if seccion == 'marcas':
        rubro = {m[0]: m[1] for m in MARCAS}
        editadas = db.get('_marcas') or {}
        return [(m, nombre_de_marca(db, m), rubro[m].capitalize(), None, 1 if m in editadas else 0)
                for m in marcas_visibles(db, estado['edit_region'], estado['edit_buscar'])]
    if seccion == 'ligas':
        cortos = dict(ligas_editor())
        filas = []
        for c in claves_ligas():
            if c.startswith('copa:'):
                ed = 1 if c[5:] in (db.get('_copas') or {}) else 0
                filas.append((c, nombre_de_copa(db, c[5:]), (_paises.pais_de(c[9:]) or {}).get('corto', "Copa"), None, ed))
            else:
                tipo, div = _tipo_div(c)
                ed = int(F.liga_renombrada(db, tipo, 'nombre_2a' if div == 2 else 'nombre'))
                filas.append((c, nombre_de_liga(db, c), cortos[c], None, ed))
    elif s['libres'] and seccion == 'entrenadores':
        filas = [(i, x.get('nombre', ''), f"{NOMBRE_ESTILO.get(x.get('estilo'), '')} · {x.get('calif', 0)}", None, 0)
                 for i, x in enumerate(db.get('_dts_libres') or [])]
    elif seccion == 'entrenadores':
        filas = [(i, dt_efectivo(eq)[0] or "(al azar)", eq.get('nombre', ''), eq,
                  F.contar_editados_club(db, eq, estado)) for i, eq in enumerate(s['equipos'])]
    elif s['libres'] or _en_plantilla(estado, s):
        filas = [(i, f"{j.get('posicion', 'MED')}  {_nombre_jugador(j)}", str(j.get('overall') or overall_de(j)), None, 0)
                 for i, j in enumerate(s['jugadores'])]
    else:
        filas = [(i, eq.get('nombre', 'Equipo'),
                  f"${int(eq.get('balance', 0) or 0) / 1_000_000:.1f}M" if seccion == 'clubes'
                  else f"{len(eq.get('jugadores') or [])} jug.", eq, F.contar_editados_club(db, eq, estado))
                 for i, eq in enumerate(s['equipos'])]
    b = estado['edit_buscar'].strip().casefold()
    return [f for f in filas if b in f"{f[1]} {f[2] if seccion == 'entrenadores' else ''}".casefold()]


def _actual(estado: dict, s: dict):
    """La clave de la fila elegida."""
    if s['seccion'] == 'reglas':
        return 'juego'
    if s['seccion'] == 'marcas':
        return estado['edit_marca_sel']
    if s['seccion'] == 'ligas':
        return estado['edit_liga_sel']
    if s['seccion'] == 'jugadores' and (s['libres'] or _en_plantilla(estado, s)):
        return estado['edit_jugador_idx']
    return estado['edit_equipo_idx']


def _elegir(estado: dict, s: dict, clave) -> None:
    F.confirmar_borrador(estado, s)
    if s['seccion'] == 'reglas':
        pass
    elif s['seccion'] == 'marcas':
        estado['edit_marca_sel'] = clave
    elif s['seccion'] == 'ligas':
        estado['edit_liga_sel'] = clave
    elif s['seccion'] == 'jugadores' and (s['libres'] or _en_plantilla(estado, s)):
        estado['edit_jugador_idx'] = clave
    else:
        estado['edit_equipo_idx'] = clave
        estado['edit_jugador_idx'] = -1
    estado.update(edit_input_activo=None, edit_dropdown_activo=None, edit_borrador=None, edit_hex='', edit_gen_scroll=0)


def _a_la_vista(estado: dict, s: dict) -> None:
    claves = [f[0] for f in _filas(estado, s)]
    actual = _actual(estado, s)
    if actual in claves:
        correr_scroll(estado, 'edit_lista_off', claves.index(actual), FILAS, len(claves))


def _ir(estado: dict, **cambios) -> None:
    """Cambia de país, división o nivel de la lista."""
    estado.update(edit_equipo_idx=0, edit_jugador_idx=-1, edit_en_plantilla=False, edit_lista_off=0,
                  edit_buscar='', edit_input_activo=None, edit_dropdown_activo=None, edit_borrador=None,
                  edit_hex='', edit_gen_scroll=0)
    estado.update(cambios)


# --- dropdowns ---------------------------------------------------------------------------------

def _opciones_dropdown(tipo: str, estado=None) -> list:
    """[(valor, texto, rect)] de la lista desplegada del dropdown `tipo`."""
    if str(tipo).startswith('ed:') and estado is not None:
        return F.opciones_dropdown_generico(tipo, estado, _resolver(estado))

    def bajo(r, valores, alto=28):
        y0 = max(100, min(r.bottom, 694 - len(valores) * alto))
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


def _aplicar_dropdown(estado: dict, s: dict, drop: str, valor) -> bool:
    """Aplica la elección del dropdown. Devuelve True solo si debe quedar abierto (lista múltiple)."""
    if str(drop).startswith('ed:'):
        return F.aplicar_dropdown_generico(estado, s, drop, valor)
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
    return False


def _dropdown_aplica(s: dict, drop) -> bool:
    if str(drop).startswith('ed:'):
        return True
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
    if F.teclear_generico(estado, s, ev):
        return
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
        fijar_identidad(equipo, estado['edit_color'], estado['edit_hex'])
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
    estado.update(edit_input_activo=None, edit_dropdown_activo=None, edit_borrador=None)


def _salir(estado: dict) -> str:
    for k in ('edit_mensaje', 'edit_input_activo', 'edit_dropdown_activo', 'edit_modal', 'edit_hist', 'edit_borrador'):
        estado.pop(k, None)
    estado['menu_step'] = 'main'
    return 'menu'


def _guardar(estado: dict, s: dict | None = None) -> bool:
    if s is not None:
        F.confirmar_borrador(estado, s)
    ok = guardar_base_datos(estado)
    _mensaje(estado, ("¡Guardado!" if estado.get('edit_seccion') == 'reglas' else "¡Guardado! Vale para carreras nuevas.") if ok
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
               'club_nuevo': "Un club nuevo", 'borrar_club': "Borrar un club",
               'reset_pagina': "¿Volver esta página a lo de fábrica?"}
    M.ventana(screen, R_VENTANA, titulos[v['tipo']])

    def bt(r, t, **kw) -> bool:
        M.boton(screen, r, t, r.collidepoint(mouse), **kw)
        return bool(click and r.collidepoint(click))

    def linea(t, y, px=17, color=M.TINTA):
        M.texto(screen, t, (358, y), px, 'texto', color, ancho=564, minimo=14)

    liga, idx = estado['edit_liga_sel'], estado['edit_equipo_idx']
    club = (s['equipo'] or {}).get('nombre', '')
    if v['tipo'] == 'salir':
        linea("Si sales ahora, lo que no guardaste se pierde.", 270, 19)
        if bt(R_M_OK, "Guardar y salir", principal=True):
            if _guardar(estado, s):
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
    elif v['tipo'] == 'reset_pagina':
        rotulo = v.get('rotulo', "esta página")
        linea(f"Se devolverán a lo de fábrica los campos de «{rotulo}».", 270, 19)
        linea("Si te arrepientes, puedes usar Deshacer (Ctrl+Z).", 302, 16, M.GRIS)
        if bt(R_M_OK, "Volver a fábrica", principal=True):
            pag = v.get('pagina', 'general')
            estado.pop('edit_modal')
            F.resetear_pagina(estado, s, pag)
            _mensaje(estado, "Página devuelta a lo de fábrica.")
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


# --- piezas comunes de dibujo ------------------------------------------------------------------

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

    def rotulo(self, t, r, ancho=None, editado: bool = False, clave_reset: str = '', s: dict | None = None) -> bool:
        """Etiqueta encima de una caja; si `editado`, en negrita con marca roja y botón de reinicio."""
        w_total = ancho or r.width
        w = w_total
        x = r.x
        if editado:
            pygame.draw.rect(self.screen, M.ROJO, pygame.Rect(x, r.y - 13, 6, 6))
            x += 10
            w -= 10
        reseteo = False
        if editado and clave_reset and s is not None:
            r_rst = pygame.Rect(r.x + w_total - 24, r.y - 21, 24, 19)
            w -= 28
            if F.boton_reset(self, r_rst, f"Devolver {t}"):
                F.resetear_campo_base(self.estado, s, clave_reset)
                self.estado.update(edit_input_activo=None, edit_dropdown_activo=None, edit_hex='')
                reseteo = True
        M.texto(self.screen, t, (x, r.y - 2), 14, 'negrita' if editado else 'texto',
                M.TINTA if editado else M.GRIS, 'bottomleft', max(40, w), 14)
        return reseteo

    def campo(self, r, clave, valor, pista='', numero=False) -> bool:
        activo = self.estado.get('edit_input_activo') == clave
        navegacion.registrar(r, pista or 'CAMPO', campo='num' if numero else 'texto', ok_enter=True)
        M.campo(self.screen, r, str(valor), activo, pista, registrar=False)
        if self.pulsado(r):
            if str(self.estado.get('edit_input_activo') or '').startswith('ed:') and self.estado.get('edit_input_activo') != clave:
                F.confirmar_borrador(self.estado, _resolver(self.estado))
            self.estado.update(edit_input_activo=clave, edit_dropdown_activo=None, edit_grupo=None)
            return True
        return False

    def desplegable(self, r, texto, abrir: bool = False, editado: bool = False) -> bool:
        """Caja con ▼: devuelve True al pulsarla (la lista se dibuja al final)."""
        navegacion.registrar(r, texto)
        hover = r.collidepoint(self.mouse)
        pygame.draw.rect(self.screen, M.TONO if (hover or abrir) else M.PAPEL, r)
        pygame.draw.rect(self.screen, M.ROJO if abrir else M.TINTA, r, 2)
        M.texto(self.screen, texto, (r.x + 10, r.centery), 16, 'negrita' if editado else 'texto',
                M.TINTA, 'midleft', r.width - 34, 14)
        M.texto(self.screen, "▼", (r.right - 8, r.centery), 14, 'texto', M.TINTA, 'midright')
        return self.pulsado(r)


def _abrir_dropdown(estado: dict, drop: str, actual=None) -> None:
    ops = [v for v, _t, _r in _opciones_dropdown(drop, estado)]
    estado.update(edit_dropdown_activo=None if estado.get('edit_dropdown_activo') == drop else drop,
                  edit_drop_foco=ops.index(actual) if actual in ops else 0, edit_drop_off=0, edit_input_activo=None)


# --- columna izquierda y lista central ---------------------------------------------------------

def _izquierda(ui: _Ui, s: dict) -> None:
    estado, seccion = ui.estado, s['seccion']
    # Carril editorial limpio sin acumular cajas redundantes
    pygame.draw.rect(ui.screen, M.TONO, R_COL_PAISES)
    pygame.draw.rect(ui.screen, M.TINTA, pygame.Rect(R_COL_PAISES.x, R_COL_PAISES.y, R_COL_PAISES.width, 24))
    encab = "GUÍA" if seccion in ('ligas', 'reglas') else "REGIÓN" if seccion == 'marcas' else "PAÍS Y COPA"
    M.texto(ui.screen, encab, (R_COL_PAISES.x + 10, R_COL_PAISES.y + 12), 16, 'titulo', M.PAPEL, 'midleft')

    if seccion == 'reglas':
        M.parrafo(ui.screen, "Cambia cómo se juega. Vale para todas tus partidas, también las empezadas.",
                  pygame.Rect(R_COL_PAISES.x + 12, R_COL_PAISES.y + 38, R_COL_PAISES.width - 24, 150), 16, 'texto', M.TINTA)
        M.parrafo(ui.screen, "Lo editado queda en negrita con marca roja y se devuelve a lo de fábrica con un clic.",
                  pygame.Rect(R_COL_PAISES.x + 12, R_COL_PAISES.y + 186, R_COL_PAISES.width - 24, 180), 15, 'texto', M.GRIS)
        return

    if seccion == 'ligas':
        M.parrafo(ui.screen, "Elige una liga o una copa de la lista para cambiar su nombre o sus reglas económicas.",
                  pygame.Rect(R_COL_PAISES.x + 12, R_COL_PAISES.y + 38, R_COL_PAISES.width - 24, 220), 16, 'texto', M.TINTA)
        M.parrafo(ui.screen, "Lo editado queda marcado en negrita y se puede devolver a lo de fábrica con un clic.",
                  pygame.Rect(R_COL_PAISES.x + 12, R_COL_PAISES.y + 190, R_COL_PAISES.width - 24, 180), 15, 'texto', M.GRIS)
        return
    if seccion == 'marcas':
        for i, (clave, texto) in enumerate(REGIONES):
            if ui.boton(rect_tab_liga(i), texto, marcado=clave == estado['edit_region'], px=16):
                estado.update(edit_region=clave, edit_lista_off=0, edit_input_activo=None)
        return
    tipo_sel, div_sel = _tipo_div(estado['edit_liga_sel'])
    pestanas = [p for p in pestanas_editor() if not (seccion == 'entrenadores' and p[0] in COPAS)]
    nombres = {p['liga_id']: p['nombre'] for p in _paises.PAISES}
    for i, (l_id, _corto) in enumerate(pestanas):
        texto = nombres.get(l_id) or f"Copa: {nombre_de_copa(estado['edited_db'], l_id)}"
        if ui.boton(rect_tab_liga(i), texto, marcado=l_id == tipo_sel and not s['libres'], px=15):
            div = div_sel if div_sel == 1 or _paises.tiene_2a(l_id) else 1
            _ir(estado, edit_liga_sel=_paises.clave_db(l_id, div) if div and l_id in _paises.TIPOS_LIGA else l_id)
    if not s['libres'] and div_sel is not None:
        for k in ((1, 2) if _paises.tiene_2a(tipo_sel) else (1,)):
            if ui.boton(rect_division(k), f"{k}ª div.", marcado=k == div_sel, px=16) and k != div_sel:
                _ir(estado, edit_liga_sel=_paises.clave_db(tipo_sel, k))
    if seccion in ('entrenadores', 'jugadores'):
        texto = "DT sin club" if seccion == 'entrenadores' else "Sin club"
        if ui.boton(R_LIBRES, texto, marcado=s['libres'], px=16) and not s['libres']:
            _ir(estado, edit_liga_sel=LIBRES, edit_jugador_idx=0 if seccion == 'jugadores' else -1)


def _boton_nuevo(ui: _Ui, s: dict) -> None:
    """El botón de crear: club (reemplaza a uno), jugador del club, o DT / jugador sin club."""
    estado, db, seccion = ui.estado, ui.estado['edited_db'], s['seccion']
    if seccion == 'clubes' and s['equipo'] and not s['copa']:
        if ui.boton(R_NUEVO, "+ Club nuevo", px=16):
            _abrir_ventana(estado, 'club_nuevo', nombre='', heredar=True)
    elif s['libres']:
        if ui.boton(R_NUEVO, "+ Nuevo DT" if seccion == 'entrenadores' else "+ Nuevo jugador", px=16):
            if seccion == 'entrenadores':
                estado['edit_equipo_idx'] = nuevo_dt_libre(db)
            else:
                estado['edit_jugador_idx'] = nuevo_jugador_libre(db)
            estado.update(edit_input_activo=None, edit_buscar='')
            _a_la_vista(estado, _resolver(estado))
    elif seccion == 'jugadores' and s['equipo']:
        if ui.boton(R_NUEVO, "+ Nuevo jugador", px=16):
            nuevo = nuevo_jugador_club(db, estado['edit_liga_sel'], estado['edit_equipo_idx'])
            if nuevo < 0:
                from alpha_football import market
                _mensaje(estado, f"Plantilla llena ({market.PLANTILLA_MAXIMA}).")
            else:
                estado.update(edit_jugador_idx=nuevo, edit_en_plantilla=True, edit_pag_jugador=1, edit_buscar='')
                estado.setdefault('edit_paginas', {})['jugadores'] = 'general'
                estado['_edit_pag_jug_sync'] = 1
                _a_la_vista(estado, _resolver(estado))
                _mensaje(estado, "Jugador creado: edítalo a la derecha.")
            estado['edit_input_activo'] = None


def _lista(ui: _Ui, s: dict) -> None:
    estado, screen = ui.estado, ui.screen
    plantilla = _en_plantilla(estado, s)
    if plantilla and ui.boton(R_ATRAS, "◀ Clubes", px=16):
        _ir(estado, edit_equipo_idx=estado['edit_equipo_idx'])
        return
    if s['seccion'] == 'reglas':
        # Sin buscador ni lista de clubes: una sola entrada «Reglas del juego»
        pygame.draw.rect(screen, M.TINTA, pygame.Rect(R_COL_LISTAS.x, R_COL_LISTAS.y, R_COL_LISTAS.width, 24))
        M.texto(screen, "REGLAS", (R_COL_LISTAS.x + 10, R_COL_LISTAS.y + 12), 16, 'titulo', M.PAPEL, 'midleft')
    else:
        ui.campo(R_BUSCAR_PLANTILLA if plantilla else R_BUSCAR, 'buscar', estado['edit_buscar'], "Buscar por nombre")
    filas = _filas(estado, s)
    off = estado['edit_lista_off'] = max(0, min(int(estado['edit_lista_off'] or 0), len(filas) - FILAS))
    actual = _actual(estado, s)
    claves = [f[0] for f in filas]
    sel = claves.index(actual) if actual in claves else -1
    if not filas:
        vacio = ("Nada con ese nombre." if estado['edit_buscar'] else
                 "Sin DT libres: crea uno." if s['seccion'] == 'entrenadores' else "Sin jugadores: crea uno.")
        M.texto(screen, vacio, (R_COL_LISTAS.x + 8, 160), 17, 'texto', M.GRIS, ancho=320, minimo=14)
    ed_mod = F.obtener_edicion(estado)
    db = estado.get('edited_db') or {}
    for k, idx in enumerate(range(off, min(len(filas), off + FILAS))):
        clave, izq, der, club, n_ed = filas[idx]
        r = pygame.Rect(R_COL_LISTAS.x, 140, R_COL_LISTAS.width, 32) if s['seccion'] == 'reglas' else rect_fila_lista(k)
        navegacion.fila(r, 'editor', idx, sel, len(filas))
        elegida = idx == sel
        color, gris = M.fila(screen, r, elegida, r.collidepoint(ui.mouse))
        x = r.x + 6
        if club is not None:
            screen.blit(F.escudo_vivo(db, club, 24, ed_mod), (x, r.y + 4))
            x += 30
        borde_der = r.right - 6
        if der:
            d = M.texto(screen, der, (borde_der, r.centery), 14, 'texto', gris, 'midright', 88, 14)
            borde_der = d.x - 6
        if n_ed > 0:
            etq_ed = f"{n_ed} ed."
            pill = M.etiqueta(screen, etq_ed, (borde_der, r.centery), 14,
                              M.ROJO if elegida else M.TINTA, ancla='midright')
            borde_der = pill.x - 6
        M.texto(screen, izq, (x, r.centery), 16, 'negrita', color, 'midleft', max(40, borde_der - x), 14)
        if ui.pulsado(r):
            _elegir(estado, s, clave)
            if s['seccion'] == 'jugadores' and not s['libres'] and not plantilla:
                estado.update(edit_en_plantilla=True, edit_buscar='', edit_lista_off=0)
    if len(filas) > FILAS:
        if ui.boton(R_LISTA_UP, "▲"):
            estado['edit_lista_off'] = max(0, off - FILAS + 1)
        if ui.boton(R_LISTA_DOWN, "▼"):
            estado['edit_lista_off'] = min(len(filas) - FILAS, off + FILAS - 1)
        M.deslizador(screen, pygame.Rect(551, 176, 10, 422), off, FILAS, len(filas),
                     pygame.Rect(R_COL_LISTAS.x, 176, R_COL_LISTAS.width, 422),
                     lambda n: estado.__setitem__('edit_lista_off', n))


# --- cabecera y pie de la ficha derecha --------------------------------------------------------

def _cabecera_ficha(ui: _Ui, titulo: str, subtitulo: str = '', derecha: str = '', ancho_titulo: int = 510) -> None:
    """Franja superior en tinta del panel derecho: jerarquía fuerte y sin textos pisados."""
    r = pygame.Rect(R_FORMULARIO.x, R_FORMULARIO.y, R_FORMULARIO.width, 52)
    pygame.draw.rect(ui.screen, M.TINTA, r)
    M.texto(ui.screen, titulo, (r.x + 16, r.y + 18), 30, 'titulo', M.PAPEL, 'midleft', ancho_titulo, 18)
    if subtitulo:
        M.texto(ui.screen, subtitulo, (r.x + 16, r.y + 40), 14, 'texto', M.GRIS_CLARO, 'midleft', ancho_titulo, 14)
    if derecha:
        M.etiqueta(ui.screen, derecha, (r.right - 14, r.centery), 14, M.ROJO, ancla='midright')


def _pie_reset_pagina(ui: _Ui, s: dict, pagina: str, rotulo_pag: str) -> None:
    """Botón «Volver esta página a lo de fábrica» al pie de la ficha, con confirmación."""
    db = ui.estado.get('edited_db') or {}
    ed_mod = F.obtener_edicion(ui.estado)
    n_ed = F.contar_editados_pagina(db, ui.estado, s, pagina, ed_mod)
    if ui.boton(R_RESET_PAG, "Volver esta página a lo de fábrica", activo=n_ed > 0, px=15):
        _abrir_ventana(ui.estado, 'reset_pagina', pagina=pagina, rotulo=rotulo_pag)


# --- fichas por sección ------------------------------------------------------------------------

def _ficha_club(ui: _Ui, s: dict) -> None:
    estado, screen, club = ui.estado, ui.screen, s['equipo']
    db = estado['edited_db']
    ed_mod = F.obtener_edicion(estado)
    if not club:
        _cabecera_ficha(ui, "Elige un club de la lista", "Selecciona un país a la izquierda y un club al centro.")
        return
    plantilla = club.get('jugadores') or []
    n_tot = F.contar_editados_club(db, club, estado)
    sub = f"{len(plantilla)} jugadores · {sum(j.get('posicion') == 'POR' for j in plantilla)} arqueros"
    _cabecera_ficha(ui, club.get('nombre') or "Club sin nombre", sub,
                    f"{n_tot} editado{'s' if n_tot != 1 else ''}" if n_tot else '', 520)

    if F.dibujar_subpaginas(ui, s):
        return
    if len(F.paginas_de_ficha(estado, s)) >= 2:
        pygame.draw.line(screen, M.TINTA, (R_FORMULARIO.x, 190), (R_FORMULARIO.right, 190), 2)
    pagina = F.pagina_activa(estado, s)
    paginas = dict(F.paginas_de_ficha(estado, s))
    if pagina != 'general':
        F.dibujar_pagina_generica(ui, s, pagina)
        _pie_reset_pagina(ui, s, pagina, paginas.get(pagina, pagina))
        return

    # --- Página 1: identidad, presupuesto, colores y patrocinios base ---
    ficha = identidad.de(club)
    # Vitrina viva: escudo grande + camiseta grande
    vitrina = pygame.Rect(1002, 198, 250, 128)
    pygame.draw.rect(screen, M.TONO, vitrina)
    pygame.draw.rect(screen, M.TINTA, vitrina, 2)
    esc = F.escudo_vivo(db, club, 86, ed_mod)
    screen.blit(esc, esc.get_rect(center=(vitrina.x + 60, vitrina.centery)))
    camiseta.dibujar(screen, club, (vitrina.x + 178, vitrina.centery + 2), 118, ficha['dorsal'])

    ed_nom = F.campo_base_editado(estado, s, 'team_name')
    ui.rotulo("Nombre del club" + (" (los de copa no se renombran)" if s['copa'] else ""),
              R_EQ_NOMBRE, editado=ed_nom, clave_reset='team_name' if not s['copa'] else '', s=s)
    if s['copa']:
        M.boton(screen, R_EQ_NOMBRE, club.get('nombre', ''), False, activo=False, registrar=False, px=16)
    else:
        ui.campo(R_EQ_NOMBRE, 'team_name', club.get('nombre', ''))

    ed_pres = F.campo_base_editado(estado, s, 'team_budget')
    ui.rotulo("Presupuesto ($)", R_EQ_PRESUPUESTO, editado=ed_pres, clave_reset='team_budget', s=s)
    ui.campo(R_EQ_PRESUPUESTO, 'team_budget', f"{int(club.get('balance', 0) or 0):,}", numero=True)
    M.texto(screen, f"Media aprox. {sum(int(j.get('overall') or overall_de(j)) for j in plantilla) // max(1, len(plantilla))}",
            (822, R_EQ_PRESUPUESTO.centery), 15, 'negrita', M.GRIS, 'midleft', 168, 14)

    ed_col = F.campo_base_editado(estado, s, estado['edit_color'])
    ui.rotulo("Colores y camiseta", R_COLOR_PRINCIPAL, 260, editado=ed_col, clave_reset=estado['edit_color'], s=s)
    for clave, texto, r in (('principal', "Principal", R_COLOR_PRINCIPAL),
                            ('secundario', "Secundario", R_COLOR_SECUNDARIO)):
        if ui.boton(r, '', marcado=estado['edit_color'] == clave):
            estado.update(edit_color=clave, edit_hex='', edit_input_activo=None)
        cuadro = pygame.Rect(r.x + 8, r.y + 6, 18, 18)
        pygame.draw.rect(screen, ficha[clave], cuadro)
        pygame.draw.rect(screen, M.GRIS_CLARO, cuadro, 1)
        M.texto(screen, texto, (r.x + 32, r.centery), 15, 'negrita',
                M.PAPEL if estado['edit_color'] == clave or r.collidepoint(ui.mouse) else M.TINTA, 'midleft')
    elegido = hex_de(ficha[estado['edit_color']])
    escribiendo = estado.get('edit_input_activo') == 'hex'
    if ui.campo(R_HEX, 'hex', estado['edit_hex'] if escribiendo else elegido, "#RRGGBB"):
        estado['edit_hex'] = '#'

    ed_dis = F.campo_base_editado(estado, s, 'diseno')
    ui.rotulo("Diseño", R_DISENO, editado=ed_dis, clave_reset='diseno', s=s)
    if ui.boton(R_DISENO, f"{ficha['diseno'].capitalize()}", px=16):
        fijar_identidad(club, 'diseno', ciclar_opcion(ficha['diseno'], list(DISENOS)))

    ed_dor = F.campo_base_editado(estado, s, 'dorsal')
    ui.rotulo("Dorsal", R_DORSAL_CLUB, editado=ed_dor, clave_reset='dorsal', s=s)
    ui.campo(R_DORSAL_CLUB, 'dorsal_club', (club.get('identidad') or {}).get('dorsal', ficha['dorsal']), numero=True)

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

    M.texto(screen, "Patrocinios de la 1ª temporada (negrita y punto rojo = editados)", (592, 442), 14, 'negrita', M.GRIS)
    try:
        rubro_de = {m[0]: m[1] for m in MARCAS}
        for esp, etiqueta in ESPACIOS_PATRO:
            marca = patrocinio_editor(club, esp)
            editado = bool((club.get('patrocinios') or {}).get(esp))
            y_fila = rect_patro_campo(esp, 'rubro').centery
            x_lbl = 592
            if editado:
                pygame.draw.rect(screen, M.ROJO, pygame.Rect(x_lbl, y_fila - 3, 6, 6))
                x_lbl += 10
            M.texto(screen, etiqueta, (x_lbl, y_fila), 15, 'negrita' if editado else 'texto',
                    M.TINTA if editado else M.GRIS, 'midleft', 108 - (x_lbl - 592), 14)
            for nivel in ('rubro', 'marca'):
                r = rect_patro_campo(esp, nivel)
                if nivel == 'rubro':
                    texto, actual = rubro_de.get(marca, "Sin rubro").capitalize(), rubro_de.get(marca)
                else:
                    texto = ("Ninguno" if marca == 'ninguno' else "Al azar" if not marca
                             else nombre_de_marca(db, marca))
                    actual = marca
                if ui.desplegable(r, texto, estado.get('edit_dropdown_activo') == f"patro_{nivel}_{esp}",
                                  editado=editado and nivel == 'marca'):
                    estado['edit_patro_club'] = club
                    _abrir_dropdown(estado, f"patro_{nivel}_{esp}", actual)
            if editado:
                r_rst = pygame.Rect(1220, rect_patro_campo(esp, 'marca').y, 32, 32)
                if F.boton_reset(ui, r_rst, f"Devolver {etiqueta}"):
                    fijar_patrocinio(club, esp, None)
    except Exception as e:
        logger.error("Patrocinios en el editor: %s", e)

    if not s['copa']:
        if ui.boton(R_REEMPLAZAR, "Cambiar por un club nuevo", px=15):
            _abrir_ventana(estado, 'club_nuevo', nombre='', heredar=True)
        if ui.boton(R_BORRAR_CLUB, "Borrar club", px=15):
            _abrir_ventana(estado, 'borrar_club')
    else:
        M.texto(screen, "Los clubes de copa no se crean ni se borran.", (592, 617), 14, 'texto', M.GRIS, 'midleft')
    _pie_reset_pagina(ui, s, 'general', "General")


def _ficha_dt(ui: _Ui, s: dict) -> None:
    estado, screen, dt, libres = ui.estado, ui.screen, s['dt'], s['libres']
    db = estado['edited_db']
    ed_mod = F.obtener_edicion(estado)
    if dt is None:
        _cabecera_ficha(ui, "Crea un DT sin club" if libres else "Elige un DT de la lista",
                        "Usa «+ Nuevo DT» a la izquierda para crear técnicos libres.")
        return
    k_nom, _k_est, k_cal = campos_dt(libres)
    if libres:
        nombre, estilo, calif = (dt.get('nombre', ''), dt.get('estilo') or 'anchelottismo', int(dt.get('calif', 0) or 0))
        _cabecera_ficha(ui, nombre or "DT sin club", f"Técnico libre · Prestigio {prestigio_de(calif)}", '', 520)
        if ui.boton(R_BORRAR, "Borrar", px=16):
            borrar_libre(db, '_dts_libres', estado['edit_equipo_idx'])
            estado['edit_input_activo'] = None
            _mensaje(estado, "Borrado de los libres.")
            return
    else:
        nombre, estilo, calif = dt_efectivo(dt)
        _cabecera_ficha(ui, f"DT de {dt.get('nombre', '')}",
                        f"{nombre or 'Al azar'} · Prestigio {prestigio_de(dt.get(k_cal) or calif)}", '', 560)

    if F.dibujar_subpaginas(ui, s):
        return
    if len(F.paginas_de_ficha(estado, s)) >= 2:
        pygame.draw.line(screen, M.TINTA, (R_FORMULARIO.x, 190), (R_FORMULARIO.right, 190), 2)
    pagina = F.pagina_activa(estado, s)
    paginas = dict(F.paginas_de_ficha(estado, s))
    if pagina != 'general':
        F.dibujar_pagina_generica(ui, s, pagina)
        _pie_reset_pagina(ui, s, pagina, paginas.get(pagina, pagina))
        return

    # Retrato vivo del DT a la derecha
    r_retrato = pygame.Rect(1018, 200, 234, 218)
    pygame.draw.rect(screen, M.TONO, r_retrato)
    pygame.draw.rect(screen, M.TINTA, r_retrato, 2)
    img_dt = F.retrato_dt(db, dt, libres, r_retrato.width - 8, r_retrato.height - 8, ed_mod)
    if img_dt is not None:
        screen.blit(img_dt, img_dt.get_rect(center=r_retrato.center))

    propio = str(dt.get(k_nom, '') or '')
    ed_nom = F.campo_base_editado(estado, s, 'dt_nombre')
    ui.rotulo("Nombre del DT" if libres else "Nombre del DT (vacío = el real)", R_DT_NOMBRE,
              editado=ed_nom, clave_reset='' if libres else 'dt_nombre', s=s)
    escribiendo = estado.get('edit_input_activo') == 'dt_nombre'
    if ui.campo(R_DT_NOMBRE, 'dt_nombre', propio, nombre or "uno al azar") and not libres:
        dt.pop('dt_sin', None)                      # escribirle un nombre le devuelve el DT al club
    if not propio and not escribiendo:
        M.texto(screen, nombre or "uno al azar", (R_DT_NOMBRE.x + 10, R_DT_NOMBRE.centery), 17, 'texto', M.GRIS,
                'midleft', R_DT_NOMBRE.width - 20, 14)

    ed_est = F.campo_base_editado(estado, s, 'dt_estilo')
    ui.rotulo("Estilo táctico", R_DT_ESTILO, editado=ed_est, clave_reset='' if libres else 'dt_estilo', s=s)
    if ui.desplegable(R_DT_ESTILO, NOMBRE_ESTILO.get(estilo, estilo),
                      estado.get('edit_dropdown_activo') == 'estilo_dt', editado=ed_est):
        _abrir_dropdown(estado, 'estilo_dt', estilo)

    ed_cal = F.campo_base_editado(estado, s, 'dt_calif')
    ui.rotulo("Calificación (1-99)", R_DT_CALIF, editado=ed_cal, clave_reset='' if libres else 'dt_calif', s=s)
    if ui.campo(R_DT_CALIF, 'dt_calif', dt.get(k_cal) or calif, numero=True) and not dt.get(k_cal):
        dt[k_cal] = calif
    try:
        from types import SimpleNamespace
        from alpha_football import entrenadores as EN
        c = int(dt.get(k_cal) or calif)
        sueldo = (EN.sueldo_pedido(c) if libres else
                  EN.sueldo_inicial(SimpleNamespace(balance=int(dt.get('balance', 0) or 0)), c))
        M.texto(screen, f"Sueldo anual: ${sueldo / 1_000_000:.2f}M · tope {int(EN.FRAC_SUELDO_DT * 100)}% del saldo",
                (592, 336), 14, 'texto', M.GRIS, 'midleft', 410, 14)
    except Exception as e:
        logger.debug("Sueldo del DT en el editor: %s", e)

    k_nac, k_edad = ('nacionalidad', 'edad') if libres else ('dt_nacionalidad', 'dt_edad')
    nac = str(dt.get(k_nac, '') or '')
    ed_nac = F.campo_base_editado(estado, s, 'dt_nac')
    ui.rotulo("Nacionalidad (clic cambia)", R_DT_NAC, editado=ed_nac, clave_reset='' if libres else 'dt_nac', s=s)
    if ui.boton(R_DT_NAC, nac or "Al azar", px=16):
        dt[k_nac] = ciclar_opcion(nac, opciones_nacionalidad(db))
        estado['edit_input_activo'] = None

    ed_edad = F.campo_base_editado(estado, s, 'dt_edad')
    ui.rotulo("Edad (0 = azar)", R_DT_EDAD, 114, editado=ed_edad, clave_reset='' if libres else 'dt_edad', s=s)
    ui.campo(R_DT_EDAD, 'dtx:edad', int(dt.get(k_edad) or 0), numero=True)
    M.etiqueta(screen, prestigio_de(dt.get(k_cal) or calif), (924, R_DT_EDAD.centery), 15, M.TINTA, ancla='midleft')

    if not libres:
        libres_dt = db.get('_dts_libres') or []
        i = estado['edit_dt_libre_idx'] = max(0, min(int(estado.get('edit_dt_libre_idx', 0) or 0), len(libres_dt) - 1))
        if dt.get('dt_sin'):
            M.texto(screen, "Sin DT: habrá uno nuevo", (R_DT_QUITAR.x, R_DT_QUITAR.centery), 15, 'negrita', M.ROJO,
                    'midleft', R_DT_QUITAR.width, 14)
        elif ui.boton(R_DT_QUITAR, "Quitar DT", px=16):
            quitar_dt(db, dt)
            _mensaje(estado, "DT quitado: pasó a los libres.")
        if ui.boton(R_DT_PREV, "◀") and libres_dt:
            estado['edit_dt_libre_idx'] = (i - 1) % len(libres_dt)
        if ui.boton(R_DT_NEXT, "▶") and libres_dt:
            estado['edit_dt_libre_idx'] = (i + 1) % len(libres_dt)
        otro = libres_dt[i] if libres_dt else None
        M.vineta(screen, R_DT_LIBRE, M.TONO, borde=2)
        M.texto(screen, f"{otro.get('nombre', '')} ({int(otro.get('calif', 0) or 0)})" if otro else "Sin DT libres",
                R_DT_LIBRE.center, 15, 'texto', M.TINTA, 'center', R_DT_LIBRE.width - 12, 14)
        if ui.boton(R_DT_ASIGNAR, "Asignar", px=16):
            _mensaje(estado, "DT asignado al club." if asignar_dt(db, dt, estado['edit_dt_libre_idx'])
                     else "No hay DT libres para asignar.")
        if s['equipo']:
            franja = pygame.Rect(592, 484, 660, 102)
            pygame.draw.rect(screen, M.TONO, franja)
            pygame.draw.rect(screen, M.TINTA, franja, 1)
            screen.blit(F.escudo_vivo(db, s['equipo'], 68, ed_mod), (franja.x + 18, franja.y + 17))
            camiseta.dibujar(screen, s['equipo'], (franja.x + 140, franja.centery), 84, None)
            M.texto(screen, s['equipo'].get('nombre', ''), (franja.x + 206, franja.y + 34), 24, 'titulo',
                    M.TINTA, 'midleft', 430, 16)
            M.texto(screen, f"Estilo del club: {NOMBRE_ESTILO.get(estilo, estilo)} · Calificación {int(dt.get(k_cal) or calif)}",
                    (franja.x + 206, franja.y + 68), 15, 'texto', M.GRIS, 'midleft', 430, 14)
        _pie_reset_pagina(ui, s, 'general', "General")


def _ficha_jugador(ui: _Ui, s: dict) -> None:
    estado, screen, j = ui.estado, ui.screen, s['jugador']
    db = estado['edited_db']
    ed_mod = F.obtener_edicion(estado)
    if j is None:
        _cabecera_ficha(ui, "Crea un jugador sin club" if s['libres'] else "Elige un club y un jugador",
                        "Haz clic en un club de la lista para entrar a su plantilla.")
        if not s['libres'] and s['equipo']:
            club = s['equipo']
            vitrina = pygame.Rect(680, 210, 480, 290)
            pygame.draw.rect(screen, M.TONO, vitrina)
            pygame.draw.rect(screen, M.TINTA, vitrina, 2)
            screen.blit(F.escudo_vivo(db, club, 136, ed_mod), (vitrina.x + 48, vitrina.y + 76))
            camiseta.dibujar(screen, club, (vitrina.x + 324, vitrina.y + 148), 196, identidad.de(club)['dorsal'])
            M.texto(screen, club.get('nombre', ''), (vitrina.centerx, vitrina.y + 28), 26, 'titulo',
                    M.TINTA, 'center', vitrina.width - 24, 16)
        return

    club = s['equipo'] if not s['libres'] else None
    sub = f"{club.get('nombre', '')} · {j.get('posicion', 'MED')} · Media {j.get('overall') or overall_de(j)}" if club \
        else f"Sin club · {j.get('posicion', 'MED')} · Media {j.get('overall') or overall_de(j)}"
    _cabecera_ficha(ui, _nombre_jugador(j) or "Jugador sin nombre", sub, '', 520)
    if ui.boton(R_BORRAR, "Borrar", px=16):
        if s['libres']:
            borrar_libre(db, '_libres', estado['edit_jugador_idx'])
            _mensaje(estado, "Borrado de los libres.")
        else:
            motivo = borrar_jugador(s['equipo'], estado['edit_jugador_idx'])
            _mensaje(estado, motivo or "Jugador borrado.")
            if not motivo:
                estado.update(edit_jugador_idx=-1, edit_en_plantilla=True)
        estado['edit_input_activo'] = None
        return

    if F.dibujar_subpaginas(ui, s):
        return
    if len(F.paginas_de_ficha(estado, s)) >= 2:
        pygame.draw.line(screen, M.TINTA, (R_FORMULARIO.x, 190), (R_FORMULARIO.right, 190), 2)
    pagina = F.pagina_activa(estado, s)
    paginas = dict(F.paginas_de_ficha(estado, s))

    if pagina == 'atributos':
        for k, (clave, etiqueta, tipo, _a, _b) in enumerate(CAMPOS_JUGADOR_P2):
            caja = rect_campo_p2(k)
            ed_c = F.campo_base_editado(estado, s, f"p2:{clave}")
            x_etq = caja.x - 134
            if ed_c:
                pygame.draw.rect(screen, M.ROJO, pygame.Rect(x_etq, caja.centery - 3, 6, 6))
                x_etq += 10
            M.texto(screen, etiqueta, (x_etq, caja.centery), 15, 'negrita' if ed_c else 'texto',
                    M.TINTA if ed_c else M.GRIS, 'midleft', caja.x - x_etq - 6, 14)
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
                if ui.boton(caja, actual.capitalize() or "Sin definir", px=15):
                    j[clave] = ciclar_opcion(actual, opciones_sel(clave, db))
                    if clave == 'personalidad':          # ponerle carácter de líder a quien no lo era sí lo hace líder
                        if j[clave] == 'lider' and capitan.natural(Jugador.from_dict(j)) == 0 and (j.get('lider_fijo') or -1) < 0:
                            j['lider_fijo'] = 1
                        elif actual == 'lider' and j.get('lider_fijo') == 1:
                            j.pop('lider_fijo')
                    estado['edit_input_activo'] = None
            if ed_c:
                r_rst = pygame.Rect(caja.right + 4, caja.y, 28, caja.height)
                if F.boton_reset(ui, r_rst, f"Devolver {etiqueta}"):
                    F.resetear_campo_base(estado, s, f"p2:{clave}")
        M.parrafo(screen, "Personalidad y nacionalidad cambian con un clic. En Penales, Resistencia y Salario, "
                  "0 = automático. El valor de mercado lo calcula el juego.",
                  pygame.Rect(592, 524, 660, 60), 15, 'texto', M.GRIS)
        _pie_reset_pagina(ui, s, 'atributos', "Atributos")
        return

    if pagina != 'general':
        F.dibujar_pagina_generica(ui, s, pagina)
        _pie_reset_pagina(ui, s, pagina, paginas.get(pagina, pagina))
        return

    # --- Página 1 (General): campos principales + retrato vivo grande + barras de atributos ---
    for r, clave, rot, valor, num in (
            (R_J_NOMBRE, 'player_name', "Nombre", j.get('nombre', ''), False),
            (R_J_APELLIDO, 'player_apellido', "Apellido", j.get('apellido', ''), False),
            (R_J_OVR, 'player_ovr', "Media (99)", j.get('overall', 70), True),
            (R_J_EDAD, 'player_age', "Edad", j.get('edad', 25), True),
            (R_J_POTENCIAL, 'player_potencial', "Potencial", j.get('potencial') or j.get('overall', 70) or 70, True),
            (R_J_DORSAL, 'player_dorsal', "Dorsal (0=auto)", int(j.get('dorsal') or 0), True)):
        ed_c = F.campo_base_editado(estado, s, clave)
        ui.rotulo(rot, r, editado=ed_c, clave_reset='' if s['libres'] else clave, s=s)
        ui.campo(r, clave, valor, numero=num)

    ed_pos = F.campo_base_editado(estado, s, 'posicion')
    ui.rotulo("Posición", R_J_POSICION, editado=ed_pos, clave_reset='' if s['libres'] else 'posicion', s=s)
    if ui.desplegable(R_J_POSICION, j.get('posicion', 'DEF'),
                      estado.get('edit_dropdown_activo') == 'posicion', editado=ed_pos):
        _abrir_dropdown(estado, 'posicion', j.get('posicion'))

    ed_ras = F.campo_base_editado(estado, s, 'rasgo')
    ui.rotulo("Rasgo especial", R_J_RASGO, editado=ed_ras, clave_reset='' if s['libres'] else 'rasgo', s=s)
    rg = j.get('rasgo') or 'ninguno'
    if ui.desplegable(R_J_RASGO, str(rg).replace('_', ' ').capitalize(),
                      estado.get('edit_dropdown_activo') == 'rasgo', editado=ed_ras):
        _abrir_dropdown(estado, 'rasgo', rg)

    # Retrato vivo grande a la derecha
    r_ret = pygame.Rect(1012, 200, 240, 260)
    pygame.draw.rect(screen, M.TONO, r_ret)
    pygame.draw.rect(screen, M.TINTA, r_ret, 2)
    img_j = F.retrato_jugador(db, j, club, 206, ed_mod)
    if img_j is not None:
        antes = screen.get_clip()
        screen.set_clip(r_ret.inflate(-4, -4).clip(antes))
        screen.blit(img_j, img_j.get_rect(midtop=(r_ret.centerx, r_ret.y + 6)))
        screen.set_clip(antes)
    banda = pygame.Rect(r_ret.x, r_ret.bottom - 56, r_ret.width, 56)
    pygame.draw.rect(screen, M.TINTA, banda)
    M.texto(screen, str(j.get('overall') or overall_de(j)), (banda.right - 12, banda.centery + 2),
            44, 'titulo', M.PAPEL, 'midright')
    M.texto(screen, j.get('posicion', 'MED'), (banda.x + 12, banda.y + 18), 18, 'titulo', M.ROJO_CLARO, 'midleft')
    M.texto(screen, f"{j.get('edad', 25)} años · techo {j.get('potencial') or j.get('overall') or 70}",
            (banda.x + 12, banda.y + 40), 14, 'texto', M.GRIS_CLARO, 'midleft', 160, 14)

    # Resumen visual abajo: barras de 5 atributos + camiseta del club
    r_stats = pygame.Rect(592, 404, 404, 184)
    pygame.draw.rect(screen, M.TONO, r_stats)
    pygame.draw.rect(screen, M.TINTA, r_stats, 1)
    M.texto(screen, "Resumen de atributos", (r_stats.x + 12, r_stats.y + 14), 15, 'negrita', M.TINTA, 'midleft')
    etqs = (('ataque', "Ataque"), ('defensa', "Defensa"), ('fisico', "Físico"), ('tecnica', "Técnica"), ('mental', "Mental"))
    for idx_a, (ak, albl) in enumerate(etqs):
        ya = r_stats.y + 42 + idx_a * 28
        val_a = int(j.get(ak, 70) or 0)
        M.texto(screen, albl, (r_stats.x + 12, ya), 15, 'texto', M.TINTA, 'midleft')
        M.barra(screen, pygame.Rect(r_stats.x + 96, ya - 6, 252, 12), val_a, 99)
        M.texto(screen, str(val_a), (r_stats.right - 12, ya), 15, 'negrita', M.TINTA, 'midright')

    r_cam = pygame.Rect(1012, 468, 240, 120)
    pygame.draw.rect(screen, M.TONO, r_cam)
    pygame.draw.rect(screen, M.TINTA, r_cam, 1)
    if club:
        screen.blit(F.escudo_vivo(db, club, 58, ed_mod), (r_cam.x + 18, r_cam.y + 31))
        camiseta.dibujar(screen, club, (r_cam.x + 162, r_cam.centery), 106, int(j.get('dorsal') or 0) or None)
    else:
        M.texto(screen, "Jugador sin club", r_cam.center, 16, 'negrita', M.GRIS, 'center')
    _pie_reset_pagina(ui, s, 'general', "General")


def _ficha_nombre(ui: _Ui, s: dict) -> None:
    estado, screen, db = ui.estado, ui.screen, ui.estado['edited_db']
    ed_mod = F.obtener_edicion(estado)
    liga = estado['edit_liga_sel']
    if liga.startswith('copa:'):
        pais = _paises.pais_de(liga[9:]) if liga.startswith('copa:nac_') else None
        _cabecera_ficha(ui, nombre_de_copa(db, liga[5:]),
                        f"Copa de {pais['nombre']}" if pais else "Copa internacional", '', 640)
    else:
        _cabecera_ficha(ui, nombre_liga_editor(estado), f"Liga {dict(ligas_editor()).get(liga, '')}", '', 640)

    if F.dibujar_subpaginas(ui, s):
        return
    if len(F.paginas_de_ficha(estado, s)) >= 2:
        pygame.draw.line(screen, M.TINTA, (R_FORMULARIO.x, 190), (R_FORMULARIO.right, 190), 2)
    pagina = F.pagina_activa(estado, s)
    paginas = dict(F.paginas_de_ficha(estado, s))
    if pagina != 'general':
        F.dibujar_pagina_generica(ui, s, pagina)
        _pie_reset_pagina(ui, s, pagina, paginas.get(pagina, pagina))
        return

    ed_l = F.campo_base_editado(estado, s, 'league_name')
    if liga.startswith('copa:'):
        ui.rotulo(f"Nombre de la copa (máx. {MAX_NOMBRE_COPA}; vacío = el original)", R_NOMBRE_LIGA,
                  editado=ed_l, clave_reset='league_name', s=s)
        ui.campo(R_NOMBRE_LIGA, 'league_name', nombre_de_copa(db, liga[5:]), "El original")
        M.texto(screen, f"De fábrica: {_paises.COPAS_DEFECTO[liga[5:]]}", (592, 276), 16, 'texto', M.GRIS, ancho=640, minimo=14)
    else:
        tipo, div = _tipo_div(liga)
        ui.rotulo(f"Nombre de la liga (máx. {MAX_NOMBRE_LIGA}; vacío = el original)", R_NOMBRE_LIGA,
                  editado=ed_l, clave_reset='league_name', s=s)
        ui.campo(R_NOMBRE_LIGA, 'league_name', nombre_liga_editor(estado), "El original")
        M.texto(screen, f"De fábrica: {_paises.nombre_liga_defecto(tipo, div)}", (592, 276), 16, 'texto', M.GRIS,
                ancho=640, minimo=14)
        y = 314
        for i, eq in enumerate(db.get(liga) or []):
            x, fy = 592 + (i % 2) * 332, y + (i // 2) * 44
            screen.blit(F.escudo_vivo(db, eq, 32, ed_mod), (x, fy))
            M.texto(screen, eq.get('nombre', ''), (x + 40, fy + 16), 17, 'texto', M.TINTA, 'midleft', 280, 14)
    _pie_reset_pagina(ui, s, 'general', "General")


def _ficha_marca(ui: _Ui, s: dict) -> None:
    estado, screen, db = ui.estado, ui.screen, ui.estado['edited_db']
    original = estado['edit_marca_sel']
    fila = next((m for m in MARCAS if m[0] == original), None)
    if not fila:
        _cabecera_ficha(ui, "Elige una marca de la lista", "Puedes renombrar cualquiera de las marcas del juego.")
        return
    nombre = nombre_de_marca(db, original)
    ed_m = original in (db.get('_marcas') or {})
    _cabecera_ficha(ui, nombre or original, f"{fila[1].capitalize()} · {dict(REGIONES).get(fila[3], fila[3])}",
                    "Editada" if ed_m else '', 540)

    if F.dibujar_subpaginas(ui, s):
        return
    if len(F.paginas_de_ficha(estado, s)) >= 2:
        pygame.draw.line(screen, M.TINTA, (R_FORMULARIO.x, 190), (R_FORMULARIO.right, 190), 2)
    pagina = F.pagina_activa(estado, s)
    paginas = dict(F.paginas_de_ficha(estado, s))
    if pagina != 'general':
        F.dibujar_pagina_generica(ui, s, pagina)
        _pie_reset_pagina(ui, s, pagina, paginas.get(pagina, pagina))
        return

    ui.rotulo(f"Nombre de la marca (máx. {MAX_NOMBRE_MARCA})", R_NOMBRE_MARCA,
              editado=ed_m, clave_reset='marca_name', s=s)
    ui.campo(R_NOMBRE_MARCA, 'marca_name', nombre, "Sin nombre")
    M.texto(screen, f"De fábrica: {original} · {fila[1]} · {dict(REGIONES).get(fila[3], fila[3])}", (592, 278), 16,
            'texto', M.GRIS, ancho=640, minimo=14)
    vitrina = pygame.Rect(682, 326, 480, 224)
    pygame.draw.rect(screen, M.TONO, vitrina)
    pygame.draw.rect(screen, M.TINTA, vitrina, 2)
    img = logos_marcas.logo(nombre or original, 360, 150)
    screen.blit(img, img.get_rect(center=vitrina.center))
    if ui.boton(R_MARCA_ORIGINAL, "Volver al original", activo=ed_m, px=16):
        db['_marcas'].pop(original, None)
        estado['edit_input_activo'] = None
    _pie_reset_pagina(ui, s, 'general', "General")


def _ficha_reglas(ui: _Ui, s: dict) -> None:
    """Ficha de la sección Reglas: cabecera con conteo, página genérica y reinicio a fábrica."""
    estado, screen, db = ui.estado, ui.screen, ui.estado['edited_db']
    ed_mod = F.obtener_edicion(estado)
    n_ed = F.contar_editados_pagina(db, estado, s, 'juego', ed_mod)
    _cabecera_ficha(ui, "Reglas del juego", "Valen al guardar, también en las partidas que ya empezaste.",
                    f"{n_ed} editada{'s' if n_ed != 1 else ''}" if n_ed else '', 520)
    M.texto(screen, "Lo editado va en negrita con marca roja; el botón de reinicio devuelve cada regla.",
            (R_SUBTABS.x, R_SUBTABS.centery), 14, 'texto', M.GRIS, 'midleft', R_SUBTABS.width, 14)
    pygame.draw.line(screen, M.TINTA, (R_FORMULARIO.x, 190), (R_FORMULARIO.right, 190), 2)
    F.dibujar_pagina_generica(ui, s, 'juego')
    _pie_reset_pagina(ui, s, 'juego', "Reglas")


# --- barra inferior y desplegables -------------------------------------------------------------

def _abajo(ui: _Ui, s: dict):
    estado = ui.estado
    pygame.draw.line(ui.screen, M.TINTA, (16, 643), (1264, 643), 2)
    # Único botón rojo de toda la pantalla principal
    if ui.boton(R_APLICAR, "Guardar", principal=not estado.get('edit_modal'), px=20):
        _guardar(estado, s)
    if ui.boton(R_DESHACER, "Deshacer", activo=bool(estado.get('edit_hist')), px=17):
        deshacer(estado)
        _mensaje(estado, "Deshecho.")
        return None
    if ui.boton(R_VOLVER, "Volver al menú", px=17):
        F.confirmar_borrador(estado, s)
        return _pedir_salida(estado)
    if ui.boton(R_RESTAURAR, "Restaurar base", px=17):
        _abrir_ventana(estado, 'restaurar')
    ui.campo(R_ARCHIVO, 'file_path', estado['edit_filepath'], "Archivo")
    db = estado['edited_db']
    if ui.boton(R_EXPORTAR, "Exportar", px=16):
        try:
            F.confirmar_borrador(estado, s)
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
            _backfill_ligas(traida)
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
    ops = _opciones_dropdown(drop, estado)
    if not ops:
        return
    foco = int(estado.get('edit_drop_foco', 0) or 0)
    off = int(estado.get('edit_drop_off', 0) or 0) if str(drop).startswith('ed:') else 0
    marco = ops[0][2].unionall([r for _v, _t, r in ops[1:]])
    pygame.draw.rect(screen, (200, 200, 200), marco.move(4, 4))
    for i, (_v, texto, r) in enumerate(ops):
        encima = r.collidepoint(mouse) or (i + off) == foco
        pygame.draw.rect(screen, M.TINTA if encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 1)
        M.texto(screen, texto, (r.x + 10, r.centery), 15, 'texto', M.PAPEL if encima else M.TINTA, 'midleft',
                r.width - 20, 14)
    total = F.total_dropdown_generico(drop, estado, s) if str(drop).startswith('ed:') else len(ops)
    if total > len(ops):
        M.deslizador(screen, pygame.Rect(marco.right - 9, marco.y + 2, 7, marco.height - 4),
                     off, len(ops), total)


# --- teclado sin campo activo ------------------------------------------------------------------

def _teclado(estado: dict, s: dict, ev):
    """Teclado sin campo activo. Devuelve la pantalla siguiente o None."""
    seccion = s['seccion']
    if ev.key == pygame.K_ESCAPE:
        return _pedir_salida(estado)
    ctrl = getattr(ev, 'mod', 0) & pygame.KMOD_CTRL
    if ctrl and ev.key == pygame.K_s:
        _guardar(estado, s)
    elif ctrl and ev.key == pygame.K_z:
        _mensaje(estado, "Deshecho." if deshacer(estado) else "No hay nada que deshacer.")
    elif ev.key == pygame.K_TAB:
        claves = [c for c, _t in SECCIONES]
        cambiar_seccion(estado, claves[(claves.index(seccion) + (-1 if ev.mod & pygame.KMOD_SHIFT else 1)) % len(claves)])
    elif ev.key in (pygame.K_PAGEDOWN, pygame.K_RIGHTBRACKET):
        F.mover_pagina(estado, s, 1)
    elif ev.key in (pygame.K_PAGEUP, pygame.K_LEFTBRACKET):
        F.mover_pagina(estado, s, -1)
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


# --- cuadro principal --------------------------------------------------------------------------

def render(screen: pygame.Surface, estado: dict) -> str | None:
    """Un cuadro del editor."""
    try:
        db = _iniciar(estado)
        s = _resolver(estado)
        estado['texto_activo'] = bool(estado.get('edit_input_activo') or estado.get('edit_modal')
                                      or str(estado.get('edit_dropdown_activo') or '').startswith('ed:'))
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

        drop = estado.get('edit_dropdown_activo')
        if rueda and not modal:
            if drop and str(drop).startswith('ed:'):
                total = F.total_dropdown_generico(drop, estado, s)
                max_off = max(0, total - F.MAX_VISIBLE_DROP)
                estado['edit_drop_off'] = max(0, min(max_off, int(estado.get('edit_drop_off', 0) or 0) - rueda * 2))
            elif R_FORMULARIO.collidepoint(mouse) and F.pagina_activa(estado, s) not in ('general', 'atributos'):
                estado['edit_gen_scroll'] = max(0, int(estado.get('edit_gen_scroll', 0) or 0) - rueda)
            else:
                estado['edit_lista_off'] = max(0, estado['edit_lista_off'] - rueda * 3)

        # Teclado: campo activo, lista desplegada o navegación
        for ev in eventos if not modal else ():
            if ev.type != pygame.KEYDOWN:
                continue
            if drop:
                es_gen = str(drop).startswith('ed:')
                ops = _opciones_dropdown(drop, estado)
                total = F.total_dropdown_generico(drop, estado, s) if es_gen else len(ops)
                foco = int(estado.get('edit_drop_foco', 0) or 0)
                if ev.key in (pygame.K_DOWN, pygame.K_UP) and total:
                    foco = (foco + (1 if ev.key == pygame.K_DOWN else -1)) % total
                    estado['edit_drop_foco'] = foco
                    if es_gen:
                        off = int(estado.get('edit_drop_off', 0) or 0)
                        if foco < off:
                            estado['edit_drop_off'] = foco
                        elif foco >= off + F.MAX_VISIBLE_DROP:
                            estado['edit_drop_off'] = foco - F.MAX_VISIBLE_DROP + 1
                elif es_gen and (getattr(ev, 'unicode', '') or '').isalnum():
                    F.saltar_a(estado, s, drop, ev.unicode)
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and ops:
                    off = int(estado.get('edit_drop_off', 0) or 0) if es_gen else 0
                    idx_vis = max(0, min(len(ops) - 1, foco - off))
                    click = ops[idx_vis][2].center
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
            mantener = False
            for valor, _t, r in _opciones_dropdown(drop, estado):
                if r.collidepoint(click) and _dropdown_aplica(s, drop):
                    mantener = bool(_aplicar_dropdown(estado, s, drop, valor))
                    break
            if not mantener:
                estado['edit_dropdown_activo'] = None
            click = None

        s = _resolver(estado)
        _sanear(estado, s)
        abierta = estado.get('edit_modal')
        ui = _Ui(screen, estado, None if abierta else click, (-1, -1) if abierta else mouse)

        M.papel(screen)
        # Cabecera manga con tira inclinada para el título y aviso de cambios sin guardar
        pygame.draw.rect(screen, M.TINTA, R_CABECERA)
        M.tira(screen, pygame.Rect(16, 8, 166, 36), M.PAPEL, 12)
        M.texto(screen, "EDITOR", (96, 26), 34, 'titulo', M.TINTA, 'center')
        if sin_guardar(estado):
            M.etiqueta(screen, "SIN GUARDAR", (198, 26), 14, M.ROJO, ancla='midleft')
        else:
            M.texto(screen, "AL DÍA", (198, 26), 14, 'negrita', M.GRIS_CLARO, 'midleft')
        M.texto(screen, NOTA_REGLAS if s['seccion'] == 'reglas' else NOTA_CARRERAS, (1264, 26), 16, 'texto', M.GRIS_CLARO, 'midright', 840, 14)

        # Pestañas de sección + línea de base editorial
        for i, (clave, texto) in enumerate(SECCIONES):
            activa = clave == s['seccion']
            if ui.boton(rect_seccion(i), texto, marcado=activa, pestana='seccion', activa=activa, px=18):
                F.confirmar_borrador(estado, s)
                cambiar_seccion(estado, clave)
                return None
        pygame.draw.line(screen, M.TINTA, (16, 92), (1264, 92), 3)

        _izquierda(ui, s)
        s = _resolver(estado)
        _lista(ui, s)
        s = _resolver(estado)
        _boton_nuevo(ui, s)
        s = _resolver(estado)

        # Hoja editorial de la ficha derecha con sombra sutil
        pygame.draw.rect(screen, (218, 218, 218), R_FORMULARIO.move(4, 4))
        M.vineta(screen, R_FORMULARIO)
        {'clubes': _ficha_club, 'jugadores': _ficha_jugador, 'entrenadores': _ficha_dt,
         'ligas': _ficha_nombre, 'marcas': _ficha_marca, 'reglas': _ficha_reglas}[s['seccion']](ui, s)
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
                                              "entra", "sube", "restaurada", "Deshecho", "borrado", "Borrado",
                                              "devuelta"))
            M.aviso(screen, msg, (1058, 75), malo=malo, px=16)

        if estado.get('edit_modal'):
            destino = _ventana(screen, estado, s, eventos if modal else [], click if modal else None, mouse)
            if destino:
                return destino
        if hubo and 'edited_db' in estado:
            anotar(estado, estado.get('edit_input_activo'))
    except Exception as e:
        logger.error("Error crítico en pantalla del editor: %s", e, exc_info=True)
        return 'menu'
    return None
