# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Fichas genéricas, pestañas de página y vistas previas vivas del editor.
Conecta la pantalla (edit_screen.py) con la lógica de edición ampliada (alpha_football/edicion.py).
Si `edicion.py` aún no existe en el árbol, trabaja con seguridad sobre las páginas base y permite
inyectar un doble en pruebas (`estado['_edicion']` o `sys.modules['alpha_football.edicion']`).
"""
from __future__ import annotations

import json
import logging
import math
from types import SimpleNamespace
from typing import Any, Optional

import pygame

from alpha_football import aspecto, ciudad, estadios, identidad, tecnico
from alpha_football.ui import camiseta, escudos, estadio_vivo, logos_marcas, navegacion, personajes
from alpha_football.ui import manga as M
from alpha_football.ui import editor_datos as D

logger = logging.getLogger(__name__)

# Rectángulos compartidos con edit_screen.py y ayuda.py (panel derecho: x=580..1264, y=100..640)
R_SUBTABS = pygame.Rect(592, 158, 660, 28)
R_PAG = pygame.Rect(702, 158, 106, 28)                  # pestaña 1 (Atributos en Jugadores; compatibilidad con pruebas)
R_CONTENIDO = pygame.Rect(592, 196, 660, 398)
R_PIE_FICHA = pygame.Rect(592, 600, 660, 34)
R_RESET_PAG = pygame.Rect(980, 602, 272, 30)

# Constantes del dibujante genérico y vistas previas
ALTO_CAMPO_GEN = 64
MAX_VISIBLE_DROP = 12
ALTO_FILA_DROP = 26
MS_ESTADIO = 50
GIRO_ESTADIO = 0.14
_ESTADIO_CACHE: dict[str, Any] = {}
_ESTATUS_CACHE: dict[str, Any] = {'clave': None, 'dato': None}
_FABRICA_CACHE: dict[str, dict] = {}
_CLAVES_CACHE: dict[tuple, tuple] = {}


def dibujar_icono_reset(screen, rect: pygame.Rect, color) -> None:
    """Dibuja una flecha circular de reinicio (vectorial: evita glifos faltantes en la fuente)."""
    r = pygame.Rect(rect)
    radio = max(5, min(r.width, r.height) // 2 - 8)
    cx, cy = r.centerx + 1, r.centery + 1
    puntos = [(cx + radio * math.cos(a), cy + radio * math.sin(a)) for a in (math.radians(g) for g in range(-150, 121, 15))]
    pygame.draw.lines(screen, color, False, puntos, 2)
    x, y = puntos[0]
    M.poligono(screen, [(x - 4, y - 4), (x + 5, y - 1), (x - 3, y + 5)], color)


def boton_reset(ui, rect: pygame.Rect, etiqueta: str = "Devolver a fábrica") -> bool:
    """Botón compacto con icono vectorial de reinicio para devolver un campo a lo de fábrica."""
    r = pygame.Rect(rect)
    encima = r.collidepoint(ui.mouse)
    M.boton(ui.screen, r, '', encima, registrar=False)
    navegacion.registrar(r, etiqueta)
    dibujar_icono_reset(ui.screen, r, M.PAPEL if encima else M.TINTA)
    return ui.pulsado(r)

# Campos de rostro de jugador y DT para reflejar cambios en vivo
_CLAVES_CARA_JUG = frozenset(tuple(aspecto.VOCABULARIO) + tuple(aspecto.GESTOS) + ('extras', 'boca'))
_CLAVES_CARA_DT = frozenset(tecnico.OPCIONES)
_CLAVES_ESCUDO = frozenset(('silueta', 'forma', 'division', 'motivo', 'simbolo', 'detalles', 'letras', 'siglas'))


# ════════════════════════════════════════════════════════════ adaptador a alpha_football.edicion

def obtener_edicion(estado: Optional[dict] = None):
    """Devuelve el módulo de lógica `edicion` (inyectado en `estado` o importado si existe)."""
    if isinstance(estado, dict) and estado.get('_edicion') is not None:
        return estado['_edicion']
    try:
        from alpha_football import edicion
        return edicion
    except ImportError:
        return None
    except Exception as error:
        logger.error("No se pudo importar alpha_football.edicion: %s", error)
        return None


def _llamar_edicion(ed_mod, metodo: str, *args, defecto=None):
    """Invoca de forma resiliente una función del contrato de `edicion`."""
    if ed_mod is None:
        return defecto
    funcion = getattr(ed_mod, metodo, None)
    if not callable(funcion):
        return defecto
    try:
        return funcion(*args)
    except Exception as error:
        logger.error("Error al invocar edicion.%s: %s", metodo, error)
        return defecto


def contexto_ficha(estado: dict, s: dict) -> tuple[str, Any, bool]:
    """Traduce la selección actual del editor a `(seccion_api, ficha, es_libre)` según el contrato."""
    seccion = s.get('seccion', 'clubes')
    if seccion == 'clubes':
        return 'clubes', s.get('equipo'), False
    if seccion == 'jugadores':
        return 'jugadores', s.get('jugador'), bool(s.get('libres'))
    if seccion == 'entrenadores':
        return 'dts', s.get('dt'), bool(s.get('libres'))
    if seccion == 'ligas':
        liga = str(estado.get('edit_liga_sel', '') or '')
        if liga.startswith('copa:'):
            return 'copas', liga[5:], False
        return 'ligas', liga, False
    if seccion == 'marcas':
        return 'marcas', estado.get('edit_marca_sel') or None, False
    if seccion == 'reglas':
        return 'reglas', 'juego', False
    return 'clubes', None, False


# ════════════════════════════════════════════════════════════ páginas y pestañas de la ficha

def paginas_de_ficha(estado: dict, s: dict) -> list[tuple[str, str]]:
    """Lista ordenada `[(id, rotulo)]` de páginas para la ficha actual."""
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    if ficha is None:
        return []
    # Reglas usa directamente su página genérica 'juego', sin página 'general'
    base: list[tuple[str, str]] = [] if seccion_api == 'reglas' else [('general', "General")]
    if seccion_api == 'jugadores':
        base.append(('atributos', "Atributos"))
    ed_mod = obtener_edicion(estado)
    extras = _llamar_edicion(ed_mod, 'paginas', seccion_api, defecto=[]) or []
    vistos = {pid for pid, _rot in base}
    for par in extras:
        try:
            pid, rotulo = str(par[0]), str(par[1])
            if pid and pid not in vistos:
                base.append((pid, rotulo))
                vistos.add(pid)
        except Exception as error:
            logger.warning("Página de edición ignorada por formato inesperado (%r): %s", par, error)
    if not base and seccion_api == 'reglas':
        # Alternativa segura si un doble de edición en pruebas no define la sección reglas
        base.append(('juego', "Reglas"))
    return base


def pagina_activa(estado: dict, s: dict) -> str:
    """Devuelve el id de la página activa de la ficha, sincronizando `edit_pag_jugador`."""
    paginas = paginas_de_ficha(estado, s)
    if not paginas:
        return 'general'
    ids = [pid for pid, _r in paginas]
    seccion_api, _ficha, _libre = contexto_ficha(estado, s)
    mapa = estado.setdefault('edit_paginas', {})
    actual = mapa.get(seccion_api)
    # Compatibilidad con pruebas o código que ajusta `edit_pag_jugador` directamente
    if seccion_api == 'jugadores':
        pag_num = estado.get('edit_pag_jugador')
        ultimo_num = estado.get('_edit_pag_jug_sync')
        if actual is None:
            actual = 'atributos' if pag_num == 2 else 'general'
        elif pag_num is not None and pag_num != ultimo_num:
            actual = 'atributos' if pag_num == 2 else 'general'
    if actual not in ids:
        actual = ids[0]
    mapa[seccion_api] = actual
    if seccion_api == 'jugadores':
        estado['edit_pag_jugador'] = 2 if actual == 'atributos' else 1
        estado['_edit_pag_jug_sync'] = estado['edit_pag_jugador']
    return actual


def cambiar_pagina(estado: dict, s: dict, pag_id: str) -> None:
    """Cambia la página activa de la ficha actual y limpia foco temporal."""
    confirmar_borrador(estado, s)
    seccion_api, _ficha, _libre = contexto_ficha(estado, s)
    paginas = paginas_de_ficha(estado, s)
    ids = [pid for pid, _r in paginas]
    if pag_id not in ids:
        return
    estado.setdefault('edit_paginas', {})[seccion_api] = pag_id
    if seccion_api == 'jugadores':
        estado['edit_pag_jugador'] = 2 if pag_id == 'atributos' else 1
        estado['_edit_pag_jug_sync'] = estado['edit_pag_jugador']
    estado.update(edit_input_activo=None, edit_dropdown_activo=None, edit_borrador=None, edit_gen_scroll=0)


def mover_pagina(estado: dict, s: dict, paso: int) -> bool:
    """Avanza o retrocede una página de la ficha (teclado RePág/AvPág, [ ] o control LT/RT)."""
    paginas = paginas_de_ficha(estado, s)
    if len(paginas) < 2:
        return False
    ids = [pid for pid, _r in paginas]
    actual = pagina_activa(estado, s)
    nuevo = ids[(ids.index(actual) + paso) % len(ids)]
    cambiar_pagina(estado, s, nuevo)
    return True


def rects_subpaginas(paginas: list[tuple[str, str]]) -> list[tuple[str, str, pygame.Rect]]:
    """Calcula los rectángulos de cada subpestaña dentro de `R_SUBTABS`."""
    n = len(paginas)
    if n == 0:
        return []
    gap = 4
    # Hasta 6 pestañas mantienen ancho fijo de 106 px para que la pestaña 1 coincida siempre con R_PAG
    ancho = 106 if n <= 6 else max(68, (R_SUBTABS.width - (n - 1) * gap) // n)
    salida = []
    for i, (pid, rotulo) in enumerate(paginas):
        r = pygame.Rect(R_SUBTABS.x + i * (ancho + gap), R_SUBTABS.y, ancho, R_SUBTABS.height)
        salida.append((pid, rotulo, r))
    return salida


def dibujar_subpaginas(ui, s: dict) -> bool:
    """Dibuja las pestañas de página de la ficha actual. Devuelve True si se cambió de página."""
    estado = ui.estado
    paginas = paginas_de_ficha(estado, s)
    if len(paginas) < 2:
        return False
    actual = pagina_activa(estado, s)
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    db = estado.get('edited_db') or {}
    ed_mod = obtener_edicion(estado)
    tabs = rects_subpaginas(paginas)
    for pid, rotulo, r in tabs:
        es_activa = pid == actual
        editados = contar_editados_pagina(db, estado, s, pid, ed_mod)
        pulsada = ui.boton(r, rotulo, marcado=es_activa, px=15)
        if editados > 0:
            # Punto rojo discreto en la esquina superior derecha para ubicar páginas editadas
            marca = pygame.Rect(r.right - 9, r.y + 4, 5, 5)
            pygame.draw.rect(ui.screen, M.ROJO, marca)
        if pulsada:
            # En Jugadores, pulsar Atributos cuando ya está activa vuelve a General (compatibilidad con R_PAG)
            destino = 'general' if (seccion_api == 'jugadores' and pid == 'atributos' and es_activa) else pid
            cambiar_pagina(estado, s, destino)
            return True
    if tabs and tabs[-1][2].right + 96 <= R_SUBTABS.right:
        M.texto(ui.screen, "RePág / AvPág", (R_SUBTABS.right, R_SUBTABS.centery), 14, 'texto', M.GRIS, 'midright')
    return False


# ════════════════════════════════════════════════════════════ detección de editados y reinicio a fábrica

def _fabrica_liga(clave_liga: str) -> dict[str, dict]:
    """Mapa `{nombre_club: dict_fabrica}` de la base con la que salió el juego, para comparar contra lo original."""
    if not _FABRICA_CACHE:
        base: dict = {}
        try:
            base = json.loads(D.base_de_fabrica() or b'{}')
            D._backfill_potenciales(base)
            for clave, lista in base.items():
                if isinstance(lista, list) and not clave.startswith('_'):
                    _FABRICA_CACHE[clave] = {eq['nombre']: eq for eq in lista if isinstance(eq, dict) and eq.get('nombre')}
        except Exception as error:
            logger.error("No se pudo leer la referencia de fábrica: %s", error)
        _FABRICA_CACHE.setdefault('', {})
        _FABRICA_CACHE['_ligas'] = base.get('_ligas') or {} if isinstance(base, dict) else {}
    return _FABRICA_CACHE.get(str(clave_liga or ''), {})


def nombre_liga_fabrica(tipo: str, campo: str) -> str:
    _fabrica_liga('')
    return str((_FABRICA_CACHE.get('_ligas', {}).get(tipo) or {}).get(campo) or '')


def liga_renombrada(db: dict, tipo: str, campo: str) -> bool:
    nombre = ((db.get('_ligas') or {}).get(tipo) or {}).get(campo)
    return bool(nombre) and nombre != nombre_liga_fabrica(tipo, campo)


def _valor_fabrica(estado: Optional[dict], seccion_api: str, ficha, clave: str, club=None):
    """Lo que esa ficha ya traía puesto de fábrica en `clave` (el nombre corto, el puesto), o None."""
    if not isinstance(estado, dict) or not isinstance(ficha, dict):
        return None
    orig = _jugador_fabrica(estado, club, ficha) if seccion_api == 'jugadores' else _club_fabrica(estado, ficha)
    if orig is None:
        return None
    return _llamar_edicion(obtener_edicion(estado), 'valor', estado.get('edited_db') or {}, seccion_api, orig, clave, defecto=None)


def esta_editado(estado: Optional[dict], db: dict, seccion_api: str, ficha, clave: str, club=None, ed_mod=None) -> bool:
    """Editado = distinto de como salió el juego, no solo «tiene algo puesto»."""
    ed_mod = ed_mod or obtener_edicion(estado)
    if not _llamar_edicion(ed_mod, 'editado', db, seccion_api, ficha, clave, defecto=False):
        return False
    de_fabrica = _valor_fabrica(estado, seccion_api, ficha, clave, club)
    return de_fabrica is None or de_fabrica != _llamar_edicion(ed_mod, 'valor', db, seccion_api, ficha, clave, defecto=None)


def _club_fabrica(estado: dict, club: Optional[dict]) -> Optional[dict]:
    if not isinstance(club, dict):
        return None
    liga = str(estado.get('edit_liga_sel', '') or '')
    mapa = _fabrica_liga(liga)
    orig = club.get('nombre_original') or club.get('nombre')
    return mapa.get(orig) or mapa.get(club.get('nombre'))


def _jugador_fabrica(estado: dict, club: Optional[dict], jug: Optional[dict]) -> Optional[dict]:
    if not isinstance(jug, dict):
        return None
    base_club = _club_fabrica(estado, club)
    if not base_club:
        return None
    jid = jug.get('id')
    for candidato in base_club.get('jugadores') or []:
        if jid is not None and candidato.get('id') == jid:
            return candidato
    return None


def campo_base_editado(estado: dict, s: dict, clave: str) -> bool:
    """Indica si un campo de las páginas base fue modificado respecto a fábrica."""
    db = estado.get('edited_db') or {}
    seccion = s.get('seccion')
    club = s.get('equipo')
    jug = s.get('jugador')
    dt = s.get('dt')
    if seccion == 'clubes' and isinstance(club, dict):
        if clave == 'team_name':
            return bool(club.get('nombre_original') and club.get('nombre') != club.get('nombre_original'))
        if clave == 'team_budget':
            orig = _club_fabrica(estado, club)
            return bool(orig is not None and int(club.get('balance', 0) or 0) != int(orig.get('balance', 0) or 0))
        if clave in ('principal', 'secundario', 'diseno', 'dorsal'):
            return clave in (club.get('identidad') or {})
        if clave.startswith('patro:'):
            esp = clave.split(':', 1)[1]
            return esp in (club.get('patrocinios') or {})
    elif seccion == 'entrenadores' and isinstance(dt, dict) and not s.get('libres'):
        mapa_dt = {'dt_nombre': 'dt_nombre', 'dt_estilo': 'dt_estilo', 'dt_calif': 'dt_calif',
                   'dt_nac': 'dt_nacionalidad', 'dt_edad': 'dt_edad'}
        k = mapa_dt.get(clave, clave)
        return bool(dt.get(k)) or bool(dt.get('dt_sin') and clave == 'dt_nombre')
    elif seccion == 'jugadores' and isinstance(jug, dict) and not s.get('libres'):
        orig = _jugador_fabrica(estado, club, jug)
        if orig is None:
            return False
        mapa_j = {'player_name': 'nombre', 'player_apellido': 'apellido', 'player_ovr': 'overall',
                  'player_age': 'edad', 'player_potencial': 'potencial', 'player_dorsal': 'dorsal',
                  'posicion': 'posicion', 'rasgo': 'rasgo'}
        k = mapa_j.get(clave, clave[3:] if clave.startswith('p2:') else clave)
        if k == 'overall':
            return int(jug.get('overall') or D.overall_de(jug)) != int(orig.get('overall') or D.overall_de(orig))
        if k == 'potencial':
            return bool(orig.get('potencial')) and int(jug.get('potencial') or 0) != int(orig.get('potencial') or 0)
        return jug.get(k) != orig.get(k)
    elif seccion == 'ligas':
        liga = str(estado.get('edit_liga_sel', '') or '')
        if liga.startswith('copa:'):
            return liga[5:] in (db.get('_copas') or {})
        tipo, div = D._tipo_div(liga)
        campo_l = 'nombre_2a' if div == 2 else 'nombre'
        return liga_renombrada(db, tipo, campo_l)
    elif seccion == 'marcas':
        return bool(estado.get('edit_marca_sel') in (db.get('_marcas') or {}))
    return False


def resetear_campo_base(estado: dict, s: dict, clave: str) -> bool:
    """Devuelve un campo individual de las páginas base a su valor de fábrica."""
    db = estado.get('edited_db') or {}
    seccion = s.get('seccion')
    club = s.get('equipo')
    jug = s.get('jugador')
    dt = s.get('dt')
    if seccion == 'clubes' and isinstance(club, dict):
        if clave == 'team_name' and club.get('nombre_original'):
            club['nombre'] = club.pop('nombre_original')
            return True
        if clave == 'team_budget':
            orig = _club_fabrica(estado, club)
            if orig is not None:
                club['balance'] = orig.get('balance', club.get('balance', 0))
                return True
        if clave in ('principal', 'secundario', 'diseno', 'dorsal'):
            ident = club.get('identidad')
            if isinstance(ident, dict) and clave in ident:
                ident.pop(clave, None)
                if not ident:
                    club.pop('identidad', None)
                return True
        if clave.startswith('patro:'):
            D.fijar_patrocinio(club, clave.split(':', 1)[1], None)
            return True
    elif seccion == 'entrenadores' and isinstance(dt, dict) and not s.get('libres'):
        if clave == 'dt_nombre':
            dt.pop('dt_nombre', None)
            dt.pop('dt_sin', None)
            return True
        if clave == 'dt_estilo':
            dt.pop('dt_estilo', None)
            orig = _club_fabrica(estado, dt)
            if orig and 'estilo_dt' in orig:
                dt['estilo_dt'] = orig['estilo_dt']
            return True
        mapa_dt = {'dt_calif': 'dt_calif', 'dt_nac': 'dt_nacionalidad', 'dt_edad': 'dt_edad'}
        k = mapa_dt.get(clave)
        if k and k in dt:
            dt.pop(k, None)
            return True
    elif seccion == 'jugadores' and isinstance(jug, dict) and not s.get('libres'):
        orig = _jugador_fabrica(estado, club, jug)
        if orig is None:
            return False
        if clave == 'player_ovr':
            for a in D.ATRIBUTOS:
                if a in orig:
                    jug[a] = orig[a]
            jug['overall'] = orig.get('overall') or D.overall_de(jug)
            return True
        mapa_j = {'player_name': 'nombre', 'player_apellido': 'apellido', 'player_age': 'edad',
                  'player_potencial': 'potencial', 'player_dorsal': 'dorsal', 'posicion': 'posicion', 'rasgo': 'rasgo'}
        k = mapa_j.get(clave, clave[3:] if clave.startswith('p2:') else clave)
        if k in orig:
            jug[k] = orig[k]
        else:
            jug.pop(k, None)
        if k in D.ATRIBUTOS:
            jug['overall'] = D.overall_de(jug)
        return True
    elif seccion == 'ligas':
        liga = str(estado.get('edit_liga_sel', '') or '')
        if liga.startswith('copa:'):
            (db.get('_copas') or {}).pop(liga[5:], None)
            return True
        tipo, div = D._tipo_div(liga)
        campo_l = 'nombre_2a' if div == 2 else 'nombre'
        bloque = (db.get('_ligas') or {}).get(tipo)
        if isinstance(bloque, dict) and campo_l in bloque:
            bloque.pop(campo_l, None)
            if nombre_liga_fabrica(tipo, campo_l):
                bloque[campo_l] = nombre_liga_fabrica(tipo, campo_l)
            return True
    elif seccion == 'marcas':
        orig_m = estado.get('edit_marca_sel')
        if orig_m and orig_m in (db.get('_marcas') or {}):
            db['_marcas'].pop(orig_m, None)
            return True
    return False


def _claves(ed_mod, db: dict, seccion_api: str, pagina: str, ficha) -> tuple:
    """Claves de una página. Son las mismas para todos los clubes, jugadores y técnicos: armar las opciones de cada
    uno en cada cuadro costaba 30 ms."""
    libre = pagina == 'fama' and seccion_api == 'jugadores' and any(ficha is x for x in db.get('_libres') or ())
    llave = (id(ed_mod), seccion_api, pagina, libre)
    if llave not in _CLAVES_CACHE or seccion_api in ('ligas', 'copas', 'marcas'):
        campos = _llamar_edicion(ed_mod, 'campos', db, seccion_api, pagina, ficha, defecto=[]) or []
        _CLAVES_CACHE[llave] = tuple(str(x['clave']) for x in campos if x.get('clave'))
    return _CLAVES_CACHE[llave]


def contar_editados_pagina(db: dict, estado: dict, s: dict, pagina: str, ed_mod=None) -> int:
    """Cuenta cuántos campos están editados en la página dada."""
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    if ficha is None:
        return 0
    if pagina == 'general':
        claves = {
            'clubes': ('team_name', 'team_budget', 'principal', 'secundario', 'diseno', 'dorsal',
                       'patro:camiseta', 'patro:manga', 'patro:estadio'),
            'jugadores': ('player_name', 'player_apellido', 'player_ovr', 'player_age',
                          'player_potencial', 'player_dorsal', 'posicion', 'rasgo'),
            'dts': ('dt_nombre', 'dt_estilo', 'dt_calif', 'dt_nac', 'dt_edad'),
            'ligas': ('league_name',),
            'copas': ('league_name',),
            'marcas': ('marca_name',),
        }.get(seccion_api, ())
        return sum(1 for c in claves if campo_base_editado(estado, s, c))
    if pagina == 'atributos' and seccion_api == 'jugadores':
        return sum(1 for c, *_r in D.CAMPOS_JUGADOR_P2 if campo_base_editado(estado, s, f"p2:{c}"))
    ed_mod = ed_mod or obtener_edicion(estado)
    return sum(1 for k in _claves(ed_mod, db, seccion_api, pagina, ficha)
               if esta_editado(estado, db, seccion_api, ficha, k, s.get('equipo'), ed_mod))


def resetear_pagina(estado: dict, s: dict, pagina: str) -> int:
    """Devuelve TODOS los campos de `pagina` a su valor de fábrica. Devuelve cuántos cambió."""
    db = estado.get('edited_db') or {}
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    if ficha is None:
        return 0
    hechos = 0
    if pagina == 'general':
        claves = {
            'clubes': ('team_name', 'team_budget', 'principal', 'secundario', 'diseno', 'dorsal',
                       'patro:camiseta', 'patro:manga', 'patro:estadio'),
            'jugadores': ('player_name', 'player_apellido', 'player_ovr', 'player_age',
                          'player_potencial', 'player_dorsal', 'posicion', 'rasgo'),
            'dts': ('dt_nombre', 'dt_estilo', 'dt_calif', 'dt_nac', 'dt_edad'),
            'ligas': ('league_name',),
            'copas': ('league_name',),
            'marcas': ('marca_name',),
        }.get(seccion_api, ())
        for c in claves:
            if campo_base_editado(estado, s, c) and resetear_campo_base(estado, s, c):
                hechos += 1
        return hechos
    if pagina == 'atributos' and seccion_api == 'jugadores':
        for c, *_r in D.CAMPOS_JUGADOR_P2:
            if campo_base_editado(estado, s, f"p2:{c}") and resetear_campo_base(estado, s, f"p2:{c}"):
                hechos += 1
        return hechos
    ed_mod = obtener_edicion(estado)
    campos = _llamar_edicion(ed_mod, 'campos', db, seccion_api, pagina, ficha, defecto=[]) or []
    for c in campos:
        clave = c.get('clave')
        if esta_editado(estado, db, seccion_api, ficha, clave, s.get('equipo'), ed_mod) and _aplicar_fijar(estado, s, clave, None):
            hechos += 1
    estado.update(edit_input_activo=None, edit_dropdown_activo=None, edit_borrador=None)
    return hechos


def contar_editados_club(db: dict, club: Optional[dict], estado: Optional[dict] = None) -> int:
    """Cuenta cuántas cosas tiene editadas un club (propios + DT + páginas de `edicion`)."""
    if not isinstance(club, dict):
        return 0
    contados: set[str] = set()
    if club.get('nombre_original') and club.get('nombre') != club.get('nombre_original'):
        contados.add('nombre')
    if isinstance(estado, dict):
        orig = _club_fabrica(estado, club)
        if orig is not None and int(club.get('balance', 0) or 0) != int(orig.get('balance', 0) or 0):
            contados.add('balance')
    for k in (club.get('identidad') or {}):
        contados.add(f"id:{k}")
    for k in (club.get('patrocinios') or {}):
        contados.add(f"pat:{k}")
    for k in ('dt_nombre', 'dt_estilo', 'dt_calif', 'dt_nacionalidad', 'dt_edad', 'dt_sin'):
        if club.get(k):
            contados.add(f"dt:{k}")

    ed_mod = obtener_edicion(estado)
    if ed_mod is not None:
        for pid, _rot in (_llamar_edicion(ed_mod, 'paginas', 'clubes', defecto=[]) or []):
            for ck in _claves(ed_mod, db, 'clubes', pid, club):
                if ck and esta_editado(estado, db, 'clubes', club, ck, ed_mod=ed_mod):
                    # Evita duplicar los patrocinios base ya contados en `pat:<espacio>`
                    if not (ck.startswith('patro_') and f"pat:{ck[6:]}" in contados):
                        contados.add(f"ed:{pid}:{ck}")
        for pid, _rot in (_llamar_edicion(ed_mod, 'paginas', 'dts', defecto=[]) or []):
            for ck in _claves(ed_mod, db, 'dts', pid, club):
                if ck and esta_editado(estado, db, 'dts', club, ck, ed_mod=ed_mod):
                    contados.add(f"ed_dt:{pid}:{ck}")

    return len(contados)


# ════════════════════════════════════════════════════════════ vistas previas vivas

def _quieto(estado: dict) -> bool:
    return not estado.get('animaciones', True) or bool(M.LECTURA.get('quieto'))


def _leer_edicion_pagina(db: dict, seccion_api: str, pagina: str, ficha: Any, ed_mod) -> dict[str, Any]:
    """Lee `{clave: valor}` de los campos editados de una página concreta."""
    salida: dict[str, Any] = {}
    if ed_mod is None or ficha is None:
        return salida
    for ck in _claves(ed_mod, db, seccion_api, pagina, ficha):
        val = _llamar_edicion(ed_mod, 'valor', db, seccion_api, ficha, ck, defecto=None)
        if val is not None:
            salida[str(ck)] = val
    return salida


def retrato_jugador(db: dict, jug: dict, club: Optional[dict], alto: int, ed_mod=None) -> Optional[pygame.Surface]:
    """Busto en tinta del jugador aplicando en vivo cualquier rasgo editado en `cara`."""
    try:
        nombre_completo = f"{jug.get('nombre', '')} {jug.get('apellido', '')}".strip()
        ns = SimpleNamespace(
            id=jug.get('id', 0),
            nombre_completo=nombre_completo,
            nacionalidad=str(jug.get('nacionalidad', '') or ''),
            edad=int(jug.get('edad') or 25),
            cara=str(jug.get('cara', '') or ''),
        )
        r = dict(aspecto.de(ns, 0))
        # Aplica rasgos guardados directamente en el dict (si el módulo de lógica los guarda así)
        directos = jug.get('aspecto') or jug.get('rasgos')
        if isinstance(directos, dict):
            _mezclar_rasgos_jugador(r, directos)
        # Aplica rasgos leídos mediante el contrato oficial de `edicion.valor`
        if ed_mod is not None:
            vals = _leer_edicion_pagina(db, 'jugadores', 'cara', jug, ed_mod)
            _mezclar_rasgos_jugador(r, vals)
        tela = personajes.tela(club) if club is not None else ((42, 46, 56), (235, 235, 235), 'lisa')
        clave_r = tuple((k, tuple(v) if isinstance(v, list) else v) for k, v in sorted(r.items()))

        def crear():
            k = alto / personajes.CAMPO.h
            c = personajes.Pluma(personajes.CAMPO, k * personajes.DETALLE)
            personajes.pelo_atras(c, r)
            personajes._torso(c, tela, personajes.PIELES[int(r['piel']) % len(personajes.PIELES)])
            personajes.cuello_tatuado(c, r)
            personajes.cabeza(c, r)
            return pygame.transform.smoothscale(c.s, (max(1, round(personajes.CAMPO.w * k)), alto))

        return M.capa(('edit_busto_jug', alto, clave_r, tela), crear)
    except Exception as error:
        logger.error("No se pudo dibujar el retrato del jugador en el editor: %s", error)
        return None


def _mezclar_rasgos_jugador(r: dict, valores: dict) -> None:
    """Sobrescribe en `r` los rasgos válidos del jugador (soporta claves directas o prefijo `cara_`)."""
    for k_raw, v in valores.items():
        if v is None:
            continue
        k = k_raw[5:] if k_raw.startswith('cara_') else k_raw
        if k not in _CLAVES_CARA_JUG:
            continue
        if k == 'piel':
            try:
                r['piel'] = max(0, min(7, int(v)))
            except (TypeError, ValueError):
                pass
        elif k == 'extras':
            if isinstance(v, (list, tuple, set)):
                r['extras'] = tuple(str(x) for x in v if x in aspecto.EXTRAS)
            elif isinstance(v, str):
                r['extras'] = tuple(x for x in aspecto.leer_extras(v) if x in aspecto.EXTRAS)
        elif k in aspecto.VOCABULARIO and v in aspecto.VOCABULARIO[k]:
            r[k] = v
        elif k in aspecto.GESTOS and v in aspecto.GESTOS[k]:
            r[k] = v
        elif k == 'boca' and isinstance(v, str):
            r['boca'] = v


def retrato_dt(db: dict, dt: dict, libres: bool, ancho: int, alto: int, ed_mod=None) -> Optional[pygame.Surface]:
    """Retrato vivo del DT usando la misma pluma de `tecnico_screen`."""
    try:
        from alpha_football.ui import tecnico_screen as TS
        if libres:
            nombre = str(dt.get('nombre', '') or 'DT')
            edad = int(dt.get('edad') or 0)
        else:
            nombre = D.dt_efectivo(dt)[0] or str(dt.get('nombre', '') or 'DT')
            edad = int(dt.get('dt_edad') or 0)
        f = tecnico.de_fabrica(nombre)
        if edad:
            f['edad'] = max(tecnico.EDAD_MIN, min(tecnico.EDAD_MAX, edad))
        for clave_dict in ('dt_cara', 'cara', 'rasgos', 'aspecto'):
            bloque = dt.get(clave_dict)
            if isinstance(bloque, dict):
                _mezclar_rasgos_dt(f, bloque)
        if ed_mod is not None:
            vals = _leer_edicion_pagina(db, 'dts', 'cara', dt, ed_mod)
            _mezclar_rasgos_dt(f, vals)
        return TS.cara(f, ancho, alto, crear=True)
    except Exception as error:
        logger.error("No se pudo dibujar el retrato del DT en el editor: %s", error)
        return None


def _mezclar_rasgos_dt(f: dict, valores: dict) -> None:
    """Aplica sobre la ficha del técnico los rasgos editados válidos."""
    for k_raw, v in valores.items():
        if v is None:
            continue
        k = k_raw
        for pref in ('dt_cara_', 'cara_', 'dt_'):
            if k.startswith(pref) and k[len(pref):] in _CLAVES_CARA_DT:
                k = k[len(pref):]
                break
        if k not in _CLAVES_CARA_DT:
            continue
        if k in tecnico.EXTRAS:
            f[k] = bool(v)
        elif k == 'piel' or k in tecnico.AJUSTES or k == 'edad':
            try:
                iv = int(v)
                if iv in tecnico.OPCIONES[k]:
                    f[k] = iv
            except (TypeError, ValueError):
                pass
        elif v in tecnico.OPCIONES[k]:
            f[k] = v


def escudo_vivo(db: dict, club: dict, alto: int, ed_mod=None) -> pygame.Surface:
    """Escudo del club aplicando en vivo silueta, división, motivo, detalles y letras editadas."""
    try:
        base_sil, base_div, base_mot, base_det = escudos.ficha(club)
        siglas = escudos.iniciales(str(club.get('nombre', '') or ''))
        f_id = identidad.de(club)
        uno, dos = tuple(f_id['principal']), tuple(f_id['secundario'])
        vals: dict[str, Any] = {}
        if isinstance(club.get('escudo'), dict):
            vals.update(club['escudo'])
        if ed_mod is not None:
            vals.update(_leer_edicion_pagina(db, 'clubes', 'escudo', club, ed_mod))
        sil = vals.get('silueta') or vals.get('forma') or base_sil
        if sil not in escudos.SILUETAS:
            sil = base_sil
        div = vals.get('division') or base_div
        if div not in escudos.DIVISIONES:
            div = base_div
        mot = vals.get('motivo') or vals.get('simbolo') or base_mot
        if mot not in escudos.MOTIVOS and mot not in ('iniciales', 'ninguno'):
            mot = base_mot
        det = vals.get('detalles')
        if isinstance(det, (list, tuple)):
            det_str = ' '.join(str(x) for x in det)
        elif isinstance(det, str):
            det_str = det
        else:
            det_str = base_det
        letras = str(vals.get('letras') or vals.get('siglas') or siglas)[:3].upper() or siglas
        if vals.get('principal'):
            rgb = identidad._rgb(vals['principal'])
            if rgb:
                uno = rgb
        if vals.get('secundario'):
            rgb = identidad._rgb(vals['secundario'])
            if rgb:
                dos = rgb
        clave = ('edit_escudo', (sil, div, mot, det_str), uno, dos, letras, int(alto))
        return M.capa(clave, lambda: escudos._dibujar((sil, div, mot, det_str), uno, dos, letras, int(alto)))
    except Exception as error:
        logger.error("No se pudo generar el escudo vivo: %s", error)
        return camiseta.insignia(club, alto)


def _datos_estadio_vivo(estado: dict, db: dict, club: dict, ed_mod) -> tuple[str, str, int]:
    """Devuelve `(marca, propio, nivel)` del estadio del club, reflejando lo editado y el borrador vivo."""
    marca_raw = D.patrocinio_editor(club, 'estadio')
    marca = '' if not marca_raw or marca_raw == 'ninguno' else D.nombre_de_marca(db, marca_raw)
    ns = SimpleNamespace(nombre=club.get('nombre', ''), nombre_original=club.get('nombre_original', ''), ciudad=club.get('ciudad', ''),
                         identidad=club.get('identidad'), estrellas=float(club.get('estrellas') or 3.0), extras=club.get('extras'))
    propio = estadios.propio_original(ns)
    tipo, div = D._tipo_div(str(estado.get('edit_liga_sel') or ''))
    nivel = ciudad.niveles_de_club(ns, tipo, div or 1).get('estadio', 2)
    vals = _leer_edicion_pagina(db, 'clubes', 'estadio', club, ed_mod)
    for k, v in vals.items():
        kl = k.lower()
        if ('nombre' in kl or kl == 'estadio') and isinstance(v, str) and v.strip():
            propio = v.strip()[:estadios.MAX]
        elif kl == 'obra_estadio' or ('nivel' in kl and ('estadio' in kl or kl == 'nivel')):
            try:
                nivel = max(1, min(5, int(v)))
            except (TypeError, ValueError):
                pass
    # Si el usuario está escribiendo ahora el nombre del estadio, el letrero cambia letra a letra
    activo = str(estado.get('edit_input_activo') or '')
    if activo.startswith('ed:') and isinstance(estado.get('edit_borrador'), str):
        kl = activo[3:].lower()
        if 'nombre' in kl or kl == 'estadio':
            borr = estado['edit_borrador'].strip()
            if borr:
                propio = borr[:estadios.MAX]
    return marca, propio, nivel


def dibujar_preview_estadio(screen, rect: pygame.Rect, estado: dict, db: dict, club: dict, ed_mod) -> None:
    """Pinta el estadio 3D vivo (misma pieza de estadio_screen) con su nombre completo y nivel."""
    marca, propio, nivel = _datos_estadio_vivo(estado, db, club, ed_mod)
    partes = (marca, propio)
    completo = ' '.join(p for p in partes if p) or propio
    quieto = _quieto(estado)
    try:
        if quieto:
            img = estadio_vivo.lamina(club, nivel, partes, rect.size)
            screen.blit(img, rect.topleft)
        else:
            ahora = pygame.time.get_ticks()
            antes = estado.get('_edit_est_ms', ahora)
            estado['_edit_est_ms'] = ahora
            giro = float(estado.get('_edit_est_giro', 0.0) or 0.0)
            giro = (giro + min(80, max(0, ahora - antes)) / 1000.0 * GIRO_ESTADIO) % (math.tau)
            estado['_edit_est_giro'] = giro
            yaw = estadio_vivo.yaw_de(club) + giro
            clave = (club.get('nombre', ''), tuple(estadio_vivo.colores(club)['c']), nivel, partes, rect.size)
            if _ESTADIO_CACHE.get('clave') != clave or ahora - _ESTADIO_CACHE.get('ms', 0) >= MS_ESTADIO:
                surf = _ESTADIO_CACHE.get('img')
                if surf is None or surf.get_size() != rect.size:
                    surf = pygame.Surface(rect.size)
                estadio_vivo.dibujar(surf, surf.get_rect(), club, nivel, partes, yaw, ahora / 1000.0, chico=True)
                _ESTADIO_CACHE.update(clave=clave, img=surf, ms=ahora)
            screen.blit(_ESTADIO_CACHE['img'], rect.topleft)
    except Exception as error:
        logger.error("Error al dibujar vista previa del estadio: %s", error)
        pygame.draw.rect(screen, M.TONO, rect)
    pygame.draw.rect(screen, M.TINTA, rect, 2)
    # Cartel ajustado al texto en la esquina superior izquierda para no tapar el techo del estadio
    aforo = f"{ciudad.AFORO[max(0, min(4, nivel - 1))]:,}".replace(',', '.')
    sub_est = f"Nivel {nivel} de 5 · {aforo} espectadores"
    nom_cab, px_nom = M.caber(completo, rect.width - 44, 22, 'titulo', 15)
    w_cartel = min(rect.width - 20, max(M.fuente(px_nom, 'titulo').size(nom_cab)[0],
                                        M.fuente(14, 'negrita').size(sub_est)[0]) + 24)
    cartel = pygame.Rect(rect.x + 10, rect.y + 10, w_cartel, 48)
    pygame.draw.rect(screen, M.TINTA, cartel)
    M.texto(screen, nom_cab, (cartel.x + 12, cartel.y + 16), px_nom, 'titulo', M.PAPEL, 'midleft')
    M.texto(screen, sub_est, (cartel.x + 12, cartel.y + 37), 14, 'negrita',
            (255, 201, 60), 'midleft', cartel.width - 24, 14)


def dibujar_preview_puesto(screen, rect: pygame.Rect, db: dict, jug: dict, club: Optional[dict], ed_mod) -> None:
    """Tarjeta lateral de la página Puesto: busto del jugador + cancha mini con puesto y secundarios."""
    pygame.draw.rect(screen, M.TONO, rect)
    pygame.draw.rect(screen, M.TINTA, rect, 2)
    img = retrato_jugador(db, jug, club, 154, ed_mod)
    if img is not None:
        r_img = img.get_rect(midtop=(rect.centerx, rect.y + 8))
        antes = screen.get_clip()
        screen.set_clip(rect.inflate(-4, -4).clip(antes))
        screen.blit(img, r_img)
        screen.set_clip(antes)
    # Cancha táctica mini abajo
    cancha = pygame.Rect(rect.x + 16, rect.y + 166, rect.width - 32, rect.height - 180)
    pygame.draw.rect(screen, (34, 108, 58), cancha)
    pygame.draw.rect(screen, M.TINTA, cancha, 2)
    pygame.draw.line(screen, M.PAPEL, (cancha.x + 4, cancha.centery), (cancha.right - 4, cancha.centery), 1)
    pygame.draw.circle(screen, M.PAPEL, cancha.center, 18, 1)
    coords = {
        'POR': (.50, .90), 'DFC': (.50, .75), 'LD': (.84, .73), 'LI': (.16, .73),
        'CAD': (.86, .58), 'CAI': (.14, .58), 'MCD': (.50, .60), 'MC': (.50, .48),
        'MCO': (.50, .35), 'MD': (.84, .44), 'MI': (.16, .44),
        'ED': (.82, .22), 'EI': (.18, .22), 'SD': (.50, .24), 'DC': (.50, .13),
    }
    vals = _leer_edicion_pagina(db, 'jugadores', 'puesto', jug, ed_mod)
    principal = vals.get('puesto') or jug.get('puesto') or {'POR': 'POR', 'DEF': 'DFC', 'MED': 'MC', 'DEL': 'DC'}.get(
        jug.get('posicion', 'MED'), 'MC')
    secundarios = vals.get('puestos_sec') or jug.get('puestos_sec') or []
    if isinstance(secundarios, str):
        secundarios = [secundarios]
    for p in secundarios:
        if p in coords:
            u, v = coords[p]
            cx, cy = cancha.x + round(cancha.width * u), cancha.y + round(cancha.height * v)
            pill = pygame.Rect(0, 0, 38, 20)
            pill.center = (cx, cy)
            pygame.draw.rect(screen, M.PAPEL, pill, border_radius=6)
            pygame.draw.rect(screen, M.TINTA, pill, 2, border_radius=6)
            M.texto(screen, p, pill.center, 14, 'negrita', M.TINTA, 'center')
    if principal in coords:
        u, v = coords[principal]
        cx, cy = cancha.x + round(cancha.width * u), cancha.y + round(cancha.height * v)
        pill = pygame.Rect(0, 0, 44, 24)
        pill.center = (cx, cy)
        pygame.draw.rect(screen, M.ROJO, pill, border_radius=7)
        pygame.draw.rect(screen, M.PAPEL, pill, 2, border_radius=7)
        M.texto(screen, principal, pill.center, 14, 'negrita', M.PAPEL, 'center')


def _clave_estatus_jugador(jug: dict, club: Optional[dict], liga_sel: str, libre: bool) -> tuple:
    """Clave ligera para recalcular el estatus solo cuando cambie algún dato de la ficha."""
    tipo, div = D._tipo_div(liga_sel)
    datos_jug = (
        id(jug), jug.get('id'), jug.get('nombre'), jug.get('apellido'), jug.get('cara'),
        jug.get('posicion'), jug.get('edad'), jug.get('ataque'), jug.get('defensa'),
        jug.get('fisico'), jug.get('tecnica'), jug.get('mental'), jug.get('overall'),
        jug.get('moral'), jug.get('personalidad'), jug.get('cinta'), jug.get('canterano'),
        jug.get('de_casa'), jug.get('legado'), jug.get('legado_fijo'),
        jug.get('carino_extra'), jug.get('carino_de'), jug.get('lider_fijo'), jug.get('rasgo'),
    )
    if libre or not isinstance(club, dict):
        return ('libre', datos_jug)
    datos_club = (
        id(club), tipo, div or 1, club.get('nombre'), club.get('estrellas'),
        club.get('balance'), club.get('capitan'), len(club.get('jugadores') or ()),
    )
    return ('club', datos_club, datos_jug)


def estatus_jugador_preview(estado: dict, jug: dict, club: Optional[dict], libre: bool) -> dict[str, Any]:
    """Calcula y guarda en caché cómo arranca el jugador en fama, cariño y camisetas al año."""
    liga_sel = str(estado.get('edit_liga_sel', '') or '')
    clave = _clave_estatus_jugador(jug, club, liga_sel, libre)
    if _ESTATUS_CACHE.get('clave') == clave and _ESTATUS_CACHE.get('dato') is not None:
        return _ESTATUS_CACHE['dato']

    dato: dict[str, Any] = {
        'fama': 0, 'historia': 0.0, 'texto_fama': "Poco conocido",
        'carino': None, 'texto_carino': None, 'camisetas': None,
    }
    try:
        from alpha_football import estatus as ES
        from alpha_football.models import Equipo, Jugador

        if not libre and isinstance(club, dict):
            # Arma el Equipo completo del club para repartir fama, cariño y camisetas como en la carrera
            tipo, div = D._tipo_div(liga_sel)
            equipo = Equipo.from_dict(club)
            filas = ES.del_club(None, equipo, (tipo, div or 1))
            plantilla = club.get('jugadores') or []
            idx_j = next((i for i, x in enumerate(plantilla) if x is jug), None)
            objetivo = equipo.jugadores[idx_j] if (idx_j is not None and idx_j < len(equipo.jugadores)) else None
            fila = next((f for f in filas if objetivo is not None and f['j'] is objetivo), None)
            if fila is None:
                # Alternativa si el dict no coincidió por identidad: localizar por id
                jid = jug.get('id')
                fila = next((f for f in filas if jid is not None and f['j'].id == jid), None)
            if fila is not None:
                hist_val = float(ES.historia(fila['j']))
                fama_val = int(fila['fama'])
                carino_val = int(fila['carino'])
                dato = {
                    'fama': fama_val,
                    'historia': hist_val,
                    'texto_fama': ES.texto_fama(fama_val, hist_val),
                    'carino': carino_val,
                    'texto_carino': ES.texto_carino(carino_val),
                    'camisetas': int(fila['camisetas']),
                }
            else:
                j_obj = Jugador.from_dict(jug)
                hist_val = float(ES.historia(j_obj))
                fama_val = int(ES.fama(j_obj, equipo, None))
                dato['fama'] = fama_val
                dato['historia'] = hist_val
                dato['texto_fama'] = ES.texto_fama(fama_val, hist_val)
        else:
            # Jugador libre: solo la fama (sin cariño ni camisetas de un club)
            j_obj = Jugador.from_dict(jug)
            hist_val = float(ES.historia(j_obj))
            fama_val = int(ES.fama(j_obj, None, None))
            dato['fama'] = fama_val
            dato['historia'] = hist_val
            dato['texto_fama'] = ES.texto_fama(fama_val, hist_val)
    except Exception as error:
        logger.error("No se pudo calcular el estatus del jugador en el editor: %s", error)
    _ESTATUS_CACHE['clave'] = clave
    _ESTATUS_CACHE['dato'] = dato
    return dato


def dibujar_preview_estatus_jugador(screen, rect: pygame.Rect, estado: dict, db: dict, jug: dict,
                                    club: Optional[dict], libre: bool, ed_mod) -> None:
    """Vista previa estilo manga de la página Estatus del jugador: retrato, rango, barras y camisetas."""
    from alpha_football import estatus as ES
    from alpha_football.ui import estatus_ventana as EV, ficha_jugador as FJ

    pygame.draw.rect(screen, M.PAPEL, rect)
    pygame.draw.rect(screen, M.TINTA, rect, 2)
    dato = estatus_jugador_preview(estado, jug, club, libre)

    # Retrato sobre trama diagonal (mismo recurso visual de ficha_jugador)
    r_foto = pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, 152)
    pygame.draw.rect(screen, M.TONO, r_foto)
    M.trama(screen, r_foto, [(r_foto.width, 0), (r_foto.width, r_foto.height), (0, r_foto.height)],
            8, 1.3, (120, 120, 120))
    img = retrato_jugador(db, jug, None if libre else club, 146, ed_mod)
    if img is not None:
        antes = screen.get_clip()
        screen.set_clip(r_foto.clip(antes))
        screen.blit(img, img.get_rect(midbottom=(r_foto.centerx, r_foto.bottom + 4)))
        screen.set_clip(antes)

    # Banda en tinta con el estatus en grande
    r_banda = pygame.Rect(rect.x, rect.y + 154, rect.width, 54)
    pygame.draw.rect(screen, M.TINTA, r_banda)
    destacado = dato['fama'] >= ES.ESTRELLA or dato['historia'] >= ES.GRANDE
    if destacado:
        pygame.draw.rect(screen, M.ROJO, pygame.Rect(r_banda.x, r_banda.y, 5, r_banda.height))
    M.texto(screen, "ESTATUS AL ARRANCAR", (r_banda.x + 12, r_banda.y + 13), 14, 'negrita',
            M.ROJO_CLARO if destacado else M.GRIS_CLARO, 'midleft', r_banda.width - 24, 14)
    M.texto(screen, dato['texto_fama'], (r_banda.x + 12, r_banda.y + 38), 28, 'titulo',
            M.PAPEL, 'midleft', r_banda.width - 24, 18)

    # Barras de fama y cariño + casilla de camisetas reutilizando piezas del juego
    x_in, w_in, x_der = rect.x + 12, rect.width - 24, rect.right - 12
    y_f = rect.y + 224
    M.texto(screen, "Fama", (x_in, y_f), 15, 'negrita', M.TINTA, 'midleft')
    M.texto(screen, f"{dato['fama']} / 100", (x_der, y_f), 15, 'negrita', M.TINTA, 'midright')
    M.barra(screen, pygame.Rect(x_in, y_f + 12, w_in, 12), dato['fama'], 100)

    if not libre and dato['carino'] is not None:
        y_c = rect.y + 272
        M.texto(screen, f"Cariño: {dato['texto_carino']}", (x_in, y_c), 15, 'negrita',
                M.TINTA, 'midleft', w_in - 62, 14)
        M.texto(screen, f"{dato['carino']} / 100", (x_der, y_c), 15, 'negrita', M.TINTA, 'midright')
        M.barra(screen, pygame.Rect(x_in, y_c + 12, w_in, 12), dato['carino'], 100)

        r_cam = pygame.Rect(x_in, rect.y + 314, w_in, 64)
        FJ._casilla(screen, r_cam, EV.miles(dato['camisetas']), "Camisetas al año", px=30)
    else:
        M.parrafo(screen, "Jugador libre: solo tiene fama. El cariño y las camisetas dependen del club que lo fiche.",
                  pygame.Rect(x_in, rect.y + 272, w_in, 96), 14, 'texto', M.GRIS)


def dibujar_preview_estatus_dt(screen, rect: pygame.Rect, db: dict, dt: dict, libre: bool, ed_mod) -> None:
    """Vista previa estilo manga de la página Estatus del técnico: retrato y cómo lo nombra la prensa."""
    pygame.draw.rect(screen, M.PAPEL, rect)
    pygame.draw.rect(screen, M.TINTA, rect, 2)

    r_foto = pygame.Rect(rect.x + 2, rect.y + 2, rect.width - 4, 212)
    pygame.draw.rect(screen, M.TONO, r_foto)
    img = retrato_dt(db, dt, libre, r_foto.width - 6, r_foto.height - 6, ed_mod)
    if img is not None:
        antes = screen.get_clip()
        screen.set_clip(r_foto.clip(antes))
        screen.blit(img, img.get_rect(midbottom=(r_foto.centerx, r_foto.bottom)))
        screen.set_clip(antes)

    nombre = str(dt.get('nombre', '') or "DT sin club") if libre else (D.dt_efectivo(dt)[0] or "DT al azar")
    r_banda = pygame.Rect(rect.x, rect.y + 214, rect.width, 46)
    pygame.draw.rect(screen, M.TINTA, r_banda)
    M.texto(screen, nombre, (r_banda.x + 12, r_banda.centery), 24, 'titulo', M.PAPEL,
            'midleft', r_banda.width - 24, 16)

    huella = _llamar_edicion(ed_mod, 'valor', db, 'dts', dt, 'huella', defecto=None)
    if huella is None and ed_mod is None:
        huella = dt.get('huella') if libre else (dt.get('extras') or {}).get('dt_huella')
    try:
        from alpha_football import estatus as ES
        trato_txt = ES.trato({'nombre': nombre, 'huella': huella or 0,
                              'ex_jugador': bool(huella or dt.get('ex_jugador'))})
    except Exception as error:
        logger.error("No se pudo calcular el trato del técnico en el editor: %s", error)
        trato_txt = ''

    x_in, w_in = rect.x + 12, rect.width - 24
    M.texto(screen, "LA PRENSA LO NOMBRA", (x_in, r_banda.bottom + 20), 14, 'negrita', M.GRIS, 'midleft', w_in, 14)
    if trato_txt:
        pygame.draw.rect(screen, M.ROJO, pygame.Rect(x_in, r_banda.bottom + 36, 5, 34))
        titulo = trato_txt[0].upper() + trato_txt[1:]
        M.texto(screen, titulo, (x_in + 12, r_banda.bottom + 53), 28, 'titulo', M.TINTA,
                'midleft', w_in - 12, 18)
        M.parrafo(screen, "Su pasado como jugador lo precede en titulares y conferencias.",
                  pygame.Rect(x_in, r_banda.bottom + 78, w_in, 46), 14, 'texto', M.GRIS)
    else:
        M.texto(screen, "Un técnico más", (x_in, r_banda.bottom + 53), 28, 'titulo', M.TINTA,
                'midleft', w_in, 18)
        M.parrafo(screen, "Sin apodo de leyenda en la prensa.",
                  pygame.Rect(x_in, r_banda.bottom + 78, w_in, 46), 14, 'texto', M.GRIS)


# ════════════════════════════════════════════════════════════ dibujante genérico de campos

def _campos_pagina(estado: dict, s: dict, pagina: str) -> list[dict]:
    db = estado.get('edited_db') or {}
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    ed_mod = obtener_edicion(estado)
    campos = _llamar_edicion(ed_mod, 'campos', db, seccion_api, pagina, ficha, defecto=[]) or []
    return [c for c in campos if isinstance(c, dict) and c.get('clave')]


def _campo_por_clave(estado: dict, s: dict, clave: str) -> Optional[dict]:
    pagina = pagina_activa(estado, s)
    return next((c for c in _campos_pagina(estado, s, pagina) if c.get('clave') == clave), None)


def _etiqueta_opcion(campo: dict, valor) -> str:
    for v, t in campo.get('opciones') or ():
        if v == valor:
            return str(t)
    return '' if valor is None else str(valor)


def _texto_valor(campo: dict, valor) -> tuple[str, bool]:
    """Devuelve `(texto_mostrado, es_vacio_auto)` para un campo genérico."""
    if valor is None:
        return str(campo.get('vacio') or "Automático"), True
    tipo = campo.get('tipo', 'texto')
    if tipo == 'si_no':
        return ("Sí" if valor else "No"), False
    if tipo == 'opcion':
        return _etiqueta_opcion(campo, valor) or str(valor), False
    if tipo == 'lista':
        if not valor:
            return str(campo.get('vacio') or "Ninguno"), True
        etiquetas = [_etiqueta_opcion(campo, x) for x in valor]
        return ", ".join(etiquetas), False
    return str(valor), False


def _aplicar_fijar(estado: dict, s: dict, clave: str, valor) -> bool:
    """Llama a `edicion.fijar` y muestra el motivo de error si lo rechaza."""
    db = estado.get('edited_db') or {}
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    ed_mod = obtener_edicion(estado)
    motivo = _llamar_edicion(ed_mod, 'fijar', db, seccion_api, ficha, clave, valor, defecto='')
    if valor is None and not motivo:             # «de fábrica» es como salió el juego, no el hueco vacío
        traia = _valor_fabrica(estado, seccion_api, ficha, clave, s.get('equipo'))
        if traia is not None and traia != _llamar_edicion(ed_mod, 'valor', db, seccion_api, ficha, clave, defecto=None):
            motivo = _llamar_edicion(ed_mod, 'fijar', db, seccion_api, ficha, clave, traia, defecto='')
    if motivo:
        D._mensaje(estado, str(motivo))
        return False
    return True


def confirmar_borrador(estado: dict, s: dict) -> bool:
    """Aplica el texto/número escrito en un campo genérico `ed:<clave>` al salir de él."""
    activo = str(estado.get('edit_input_activo') or '')
    if not activo.startswith('ed:') or estado.get('edit_borrador') is None:
        return True
    clave = activo[3:]
    borrador = str(estado.get('edit_borrador') or '').strip()
    campo = _campo_por_clave(estado, s, clave)
    estado['edit_borrador'] = None
    estado['edit_input_activo'] = None
    if campo is None:
        return True
    if not borrador:
        return _aplicar_fijar(estado, s, clave, None)
    if campo.get('tipo') == 'entero':
        try:
            es_decimal = isinstance(campo.get('min'), float) or isinstance(campo.get('max'), float)
            val = float(borrador.replace(',', '.')) if es_decimal else int(borrador)
        except ValueError:
            D._mensaje(estado, "Escribe un número válido.")
            return False
        return _aplicar_fijar(estado, s, clave, val)
    return _aplicar_fijar(estado, s, clave, borrador)


def teclear_generico(estado: dict, s: dict, ev) -> bool:
    """Atiende teclado para cualquier campo genérico `ed:<clave>`. Devuelve True si lo consumió."""
    activo = str(estado.get('edit_input_activo') or '')
    if not activo.startswith('ed:'):
        return False
    clave = activo[3:]
    campo = _campo_por_clave(estado, s, clave)
    if campo is None:
        estado.update(edit_input_activo=None, edit_borrador=None)
        return True
    if ev.key == pygame.K_ESCAPE:
        estado.update(edit_input_activo=None, edit_borrador=None)
        return True
    if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
        confirmar_borrador(estado, s)
        return True
    actual = str(estado.get('edit_borrador') if estado.get('edit_borrador') is not None else '')
    if ev.key == pygame.K_BACKSPACE:
        estado['edit_borrador'] = actual[:-1]
        return True
    ch = getattr(ev, 'unicode', '') or ''
    if not ch or not ch.isprintable():
        return True
    tipo = campo.get('tipo', 'texto')
    if tipo == 'entero':
        es_decimal = isinstance(campo.get('min'), float) or isinstance(campo.get('max'), float)
        permitidos = '0123456789' + ('-.,' if es_decimal else '-' if (campo.get('min') or 0) < 0 else '')
        if ch in permitidos and len(actual) < 16:
            estado['edit_borrador'] = actual + ch
    else:
        maximo = int(campo.get('max') or 40)
        if len(actual) < maximo:
            estado['edit_borrador'] = actual + ch
    return True


def _zona_campos_y_preview(seccion_api: str, pagina: str) -> tuple[str, Optional[pygame.Rect], pygame.Rect]:
    """Decide la composición de la página genérica según su vista previa viva."""
    if seccion_api == 'clubes' and pagina == 'estadio':
        return 'arriba', pygame.Rect(592, 198, 660, 186), pygame.Rect(592, 392, 660, 200)
    if seccion_api in ('jugadores', 'dts') and pagina == 'fama':
        return 'lado', pygame.Rect(592, 198, 268, 392), pygame.Rect(872, 198, 380, 394)
    if (seccion_api in ('jugadores', 'dts') and pagina == 'cara') or \
            (seccion_api == 'clubes' and pagina == 'escudo') or \
            (seccion_api == 'jugadores' and pagina == 'puesto'):
        return 'lado', pygame.Rect(592, 198, 224, 392), pygame.Rect(828, 198, 424, 394)
    if seccion_api == 'clubes' and pagina in ('marcas', 'rivales'):
        return 'franja', pygame.Rect(592, 198, 660, 74), pygame.Rect(592, 280, 660, 312)
    return 'ninguno', None, pygame.Rect(592, 198, 660, 394)


def _dibujar_preview_generica(screen, estado: dict, s: dict, seccion_api: str, pagina: str, r_prev: pygame.Rect, ed_mod) -> None:
    """Dibuja la vista previa viva correspondiente a la página genérica activa."""
    db = estado.get('edited_db') or {}
    if seccion_api == 'clubes' and pagina == 'estadio' and s.get('equipo'):
        dibujar_preview_estadio(screen, r_prev, estado, db, s['equipo'], ed_mod)
    elif seccion_api == 'jugadores' and pagina == 'cara' and s.get('jugador'):
        pygame.draw.rect(screen, M.TONO, r_prev)
        pygame.draw.rect(screen, M.TINTA, r_prev, 2)
        banda = pygame.Rect(r_prev.x, r_prev.bottom - 70, r_prev.width, 70)
        img = retrato_jugador(db, s['jugador'], s.get('equipo') if not s.get('libres') else None, 312, ed_mod)
        if img is not None:
            antes = screen.get_clip()
            screen.set_clip(pygame.Rect(r_prev.x + 2, r_prev.y + 2, r_prev.width - 4, banda.top - r_prev.y).clip(antes))
            screen.blit(img, img.get_rect(midbottom=(r_prev.centerx, banda.top + 8)))
            screen.set_clip(antes)
        pygame.draw.rect(screen, M.TINTA, banda)
        nombre = f"{s['jugador'].get('nombre', '')} {s['jugador'].get('apellido', '')}".strip()
        M.texto(screen, nombre, (banda.x + 10, banda.y + 22), 22, 'titulo', M.PAPEL, 'midleft', banda.width - 20, 15)
        M.texto(screen, f"{s['jugador'].get('posicion', 'MED')} · {s['jugador'].get('edad', 25)} años",
                (banda.x + 10, banda.y + 50), 15, 'texto', M.GRIS_CLARO, 'midleft', banda.width - 20, 14)
    elif seccion_api == 'dts' and pagina == 'cara' and s.get('dt'):
        pygame.draw.rect(screen, M.TONO, r_prev)
        pygame.draw.rect(screen, M.TINTA, r_prev, 2)
        banda = pygame.Rect(r_prev.x, r_prev.bottom - 70, r_prev.width, 70)
        img = retrato_dt(db, s['dt'], bool(s.get('libres')), r_prev.width - 6, r_prev.height - 74, ed_mod)
        if img is not None:
            screen.blit(img, img.get_rect(midbottom=(r_prev.centerx, banda.top)))
        pygame.draw.rect(screen, M.TINTA, banda)
        nom = s['dt'].get('nombre', '') if s.get('libres') else (D.dt_efectivo(s['dt'])[0] or "DT al azar")
        M.texto(screen, nom, (banda.x + 10, banda.y + 22), 22, 'titulo', M.PAPEL, 'midleft', banda.width - 20, 15)
        M.texto(screen, "Vista previa del DT", (banda.x + 10, banda.y + 50), 14, 'texto', M.GRIS_CLARO, 'midleft')
    elif seccion_api == 'clubes' and pagina == 'escudo' and s.get('equipo'):
        club = s['equipo']
        pygame.draw.rect(screen, M.TONO, r_prev)
        pygame.draw.rect(screen, M.TINTA, r_prev, 2)
        grande = escudo_vivo(db, club, 174, ed_mod)
        screen.blit(grande, grande.get_rect(center=(r_prev.centerx, r_prev.y + 116)))
        # Dos muestras chicas: sobre papel y sobre tinta para comprobar contraste
        chico = escudo_vivo(db, club, 42, ed_mod)
        c_claro = pygame.Rect(r_prev.x + 16, r_prev.y + 236, 90, 62)
        c_oscuro = pygame.Rect(r_prev.right - 106, r_prev.y + 236, 90, 62)
        pygame.draw.rect(screen, M.PAPEL, c_claro)
        pygame.draw.rect(screen, M.TINTA, c_claro, 1)
        screen.blit(chico, chico.get_rect(center=c_claro.center))
        pygame.draw.rect(screen, M.TINTA, c_oscuro)
        screen.blit(chico, chico.get_rect(center=c_oscuro.center))
        M.texto(screen, "En tablas y marcadores", (r_prev.centerx, r_prev.y + 322), 14, 'texto', M.GRIS, 'center',
                r_prev.width - 16, 14)
        M.texto(screen, club.get('nombre', ''), (r_prev.centerx, r_prev.y + 354), 22, 'titulo', M.TINTA, 'center',
                r_prev.width - 16, 15)
    elif seccion_api == 'jugadores' and pagina == 'puesto' and s.get('jugador'):
        dibujar_preview_puesto(screen, r_prev, db, s['jugador'], s.get('equipo') if not s.get('libres') else None, ed_mod)
    elif seccion_api == 'jugadores' and pagina == 'fama' and s.get('jugador'):
        dibujar_preview_estatus_jugador(screen, r_prev, estado, db, s['jugador'],
                                        s.get('equipo'), bool(s.get('libres')), ed_mod)
    elif seccion_api == 'dts' and pagina == 'fama' and s.get('dt'):
        dibujar_preview_estatus_dt(screen, r_prev, db, s['dt'], bool(s.get('libres')), ed_mod)
    elif seccion_api == 'clubes' and pagina == 'marcas' and s.get('equipo'):
        pygame.draw.rect(screen, M.TONO, r_prev)
        pygame.draw.rect(screen, M.TINTA, r_prev, 1)
        vals = _leer_edicion_pagina(db, 'clubes', 'marcas', s['equipo'], ed_mod)
        marcas = [v for v in vals.values() if isinstance(v, str) and v not in ('', 'ninguno')]
        if not marcas:
            for esp in ('camiseta', 'manga', 'estadio'):
                m = D.patrocinio_editor(s['equipo'], esp)
                if m and m != 'ninguno':
                    marcas.append(m)
        unicas = list(dict.fromkeys(marcas))[:4]
        if unicas:
            w = min(148, (r_prev.width - 24) // len(unicas))
            for i, m in enumerate(unicas):
                nom = D.nombre_de_marca(db, m)
                img = logos_marcas.logo(nom, w - 12, r_prev.height - 16)
                caja = pygame.Rect(r_prev.x + 10 + i * (w + 4), r_prev.y + 6, w, r_prev.height - 12)
                pygame.draw.rect(screen, M.PAPEL, caja)
                pygame.draw.rect(screen, M.TINTA, caja, 1)
                screen.blit(img, img.get_rect(center=caja.center))
        else:
            M.texto(screen, "Sin marcas fijadas: el club arranca con las suyas o al azar.", r_prev.center, 15,
                    'texto', M.GRIS, 'center', r_prev.width - 24, 14)
    elif seccion_api == 'clubes' and pagina == 'rivales' and s.get('equipo'):
        pygame.draw.rect(screen, M.TONO, r_prev)
        pygame.draw.rect(screen, M.TINTA, r_prev, 1)
        club = s['equipo']
        screen.blit(escudo_vivo(db, club, 48, ed_mod), (r_prev.x + 14, r_prev.y + 13))
        M.texto(screen, club.get('nombre', ''), (r_prev.x + 70, r_prev.centery), 20, 'titulo', M.TINTA, 'midleft', 194, 14)
        M.texto(screen, "VS", (r_prev.x + 294, r_prev.centery), 24, 'titulo', M.ROJO, 'center')
        # Muestra insignias de los rivales editados si coinciden con clubes de la base
        vals = _leer_edicion_pagina(db, 'clubes', 'rivales', club, ed_mod)
        nombres_r = [n for v in vals.values() if isinstance(v, (list, tuple)) for n in v] or \
            [n for n in [club.get('rival'), *(club.get('rivales_extra') or [])] if n]
        por_nom = {eq.get('nombre'): eq for lst in db.values() if isinstance(lst, list)
                   for eq in lst if isinstance(eq, dict) and eq.get('nombre')}
        x = r_prev.x + 332
        for nr in nombres_r[:4]:
            eq_r = por_nom.get(nr)
            if eq_r:
                screen.blit(camiseta.insignia(eq_r, 42), (x, r_prev.y + 16))
                x += 48
        if x == r_prev.x + 332:
            M.texto(screen, "Elige hasta 4 clásicos.", (x, r_prev.centery), 15, 'texto', M.GRIS, 'midleft', 310, 14)


def dibujar_pagina_generica(ui, s: dict, pagina: str) -> None:
    """Dibuja una página completa generada desde `edicion.campos(db, seccion, pagina, ficha)`."""
    estado, screen = ui.estado, ui.screen
    db = estado.get('edited_db') or {}
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    ed_mod = obtener_edicion(estado)
    campos = _campos_pagina(estado, s, pagina)

    modo, r_prev, r_lista = _zona_campos_y_preview(seccion_api, pagina)
    if r_prev is not None:
        _dibujar_preview_generica(screen, estado, s, seccion_api, pagina, r_prev, ed_mod)

    if not campos:
        M.texto(screen, "Esta página no tiene campos editables todavía.", r_lista.center, 17, 'texto', M.GRIS,
                'center', r_lista.width - 24, 14)
        return

    # 2 columnas cuando hay ancho completo (660 px); 1 columna cuando comparte espacio con retrato lateral
    columnas = 2 if r_lista.width >= 600 and len(campos) > 4 else 1
    filas_tot = (len(campos) + columnas - 1) // columnas
    visibles = max(1, r_lista.height // ALTO_CAMPO_GEN)
    max_scroll = max(0, filas_tot - visibles)
    scroll = estado['edit_gen_scroll'] = max(0, min(int(estado.get('edit_gen_scroll', 0) or 0), max_scroll))

    ancho_scroll = 18 if max_scroll > 0 else 0
    ancho_col = (r_lista.width - ancho_scroll - (14 if columnas == 2 else 0)) // columnas

    ayuda_activa = ''
    estado['_edit_gen_rects'] = {}              # usado por el dropdown genérico para ubicarse bajo su caja

    for idx, campo in enumerate(campos):
        fila_i = idx // columnas
        col_i = idx % columnas
        if not (scroll <= fila_i < scroll + visibles):
            continue
        x = r_lista.x + col_i * (ancho_col + 14)
        y = r_lista.y + (fila_i - scroll) * ALTO_CAMPO_GEN
        r_celda = pygame.Rect(x, y, ancho_col, ALTO_CAMPO_GEN - 4)
        clave = str(campo['clave'])
        rotulo = str(campo.get('rotulo') or clave)
        tipo = str(campo.get('tipo') or 'texto')
        valor = _llamar_edicion(ed_mod, 'valor', db, seccion_api, ficha, clave, defecto=None)
        es_ed = esta_editado(estado, db, seccion_api, ficha, clave, s.get('equipo'), ed_mod)

        if r_celda.collidepoint(ui.mouse) or estado.get('edit_input_activo') == f"ed:{clave}":
            if campo.get('ayuda'):
                ayuda_activa = str(campo['ayuda'])

        # Etiqueta con marca de editado (negrita + cuadro rojo)
        x_rot = x
        if es_ed:
            pygame.draw.rect(screen, M.ROJO, pygame.Rect(x, y + 6, 7, 7))
            x_rot += 12
        M.texto(screen, rotulo, (x_rot, y + 10), 15, 'negrita' if es_ed else 'texto',
                M.TINTA if es_ed else M.GRIS, 'midleft', ancho_col - (x_rot - x) - 34, 14)

        # Reserva siempre el hueco de 34 px a la derecha para [↺] y así los controles no saltan al editar
        ancho_ctrl = ancho_col - 34
        r_ctrl = pygame.Rect(x, y + 22, ancho_ctrl, 32)
        estado['_edit_gen_rects'][clave] = r_ctrl
        if es_ed:
            r_rst = pygame.Rect(x + ancho_ctrl + 4, y + 22, 30, 32)
            if boton_reset(ui, r_rst, f"Devolver {rotulo}"):
                _aplicar_fijar(estado, s, clave, None)
                if estado.get('edit_input_activo') == f"ed:{clave}":
                    estado.update(edit_input_activo=None, edit_borrador=None)
                continue

        if tipo == 'texto':
            id_in = f"ed:{clave}"
            escribiendo = estado.get('edit_input_activo') == id_in
            mostrado, es_auto = _texto_valor(campo, valor)
            txt = str(estado.get('edit_borrador', '')) if escribiendo else ('' if es_auto else mostrado)
            pista = mostrado if es_auto else str(campo.get('vacio') or '')
            if ui.campo(r_ctrl, id_in, txt, pista):
                estado['edit_borrador'] = '' if es_auto else str(valor)
        elif tipo == 'entero':
            id_in = f"ed:{clave}"
            escribiendo = estado.get('edit_input_activo') == id_in
            mostrado, es_auto = _texto_valor(campo, valor)
            r_men = pygame.Rect(r_ctrl.x, r_ctrl.y, 28, r_ctrl.height)
            r_mas = pygame.Rect(r_ctrl.right - 28, r_ctrl.y, 28, r_ctrl.height)
            r_val = pygame.Rect(r_men.right + 3, r_ctrl.y, max(40, r_ctrl.width - 62), r_ctrl.height)
            paso = 0.1 if (isinstance(campo.get('min'), float) or isinstance(campo.get('max'), float)) else 1
            if ui.boton(r_men, "-", px=18):
                confirmar_borrador(estado, s)
                base_v = valor if valor is not None else (campo.get('min') if campo.get('min') is not None else 0)
                nuevo = round(base_v - paso, 2) if isinstance(paso, float) else int(base_v) - 1
                if campo.get('min') is not None:
                    nuevo = max(campo['min'], nuevo)
                _aplicar_fijar(estado, s, clave, nuevo)
            txt = str(estado.get('edit_borrador', '')) if escribiendo else ('' if es_auto else mostrado)
            pista = mostrado if es_auto else str(campo.get('vacio') or '')
            if ui.campo(r_val, id_in, txt, pista, numero=True):
                estado['edit_borrador'] = '' if es_auto else str(valor)
            if ui.boton(r_mas, "+", px=18):
                confirmar_borrador(estado, s)
                base_v = valor if valor is not None else (campo.get('min') if campo.get('min') is not None else 0)
                nuevo = round(base_v + paso, 2) if isinstance(paso, float) else int(base_v) + 1
                if campo.get('max') is not None:
                    nuevo = min(campo['max'], nuevo)
                _aplicar_fijar(estado, s, clave, nuevo)
        elif tipo == 'si_no':
            mostrado, es_auto = _texto_valor(campo, valor)
            if ui.boton(r_ctrl, mostrado, marcado=bool(valor) and not es_auto, px=16):
                confirmar_borrador(estado, s)
                _aplicar_fijar(estado, s, clave, not bool(valor))
        elif tipo == 'opcion':
            ops = list(campo.get('opciones') or ())
            mostrado, es_auto = _texto_valor(campo, valor)
            r_prev_op = pygame.Rect(r_ctrl.x, r_ctrl.y, 26, r_ctrl.height)
            r_next_op = pygame.Rect(r_ctrl.right - 26, r_ctrl.y, 26, r_ctrl.height)
            r_mid = pygame.Rect(r_prev_op.right + 3, r_ctrl.y, max(44, r_ctrl.width - 58), r_ctrl.height)
            if ui.boton(r_prev_op, "◀", px=14) and ops:
                confirmar_borrador(estado, s)
                vals_op = [v for v, _t in ops]
                _aplicar_fijar(estado, s, clave, D.ciclar_opcion(valor, vals_op, -1))
            abierto = estado.get('edit_dropdown_activo') == f"ed:{clave}"
            if _caja_selector(ui, r_mid, mostrado, es_ed, abierto):
                confirmar_borrador(estado, s)
                _abrir_drop_generico(estado, f"ed:{clave}", ops, valor)
            if ui.boton(r_next_op, "▶", px=14) and ops:
                confirmar_borrador(estado, s)
                vals_op = [v for v, _t in ops]
                _aplicar_fijar(estado, s, clave, D.ciclar_opcion(valor, vals_op, 1))
        elif tipo == 'lista':
            ops = list(campo.get('opciones') or ())
            mostrado, es_auto = _texto_valor(campo, valor)
            abierto = estado.get('edit_dropdown_activo') == f"ed:{clave}"
            tope = campo.get('max')
            n_sel = len(valor or ()) if isinstance(valor, (list, tuple)) else 0
            resumen = mostrado if es_auto else (f"{mostrado}" if len(mostrado) <= 28 else f"{n_sel} elegidos: {mostrado}")
            if tope and not es_auto:
                resumen = f"({n_sel}/{tope}) {mostrado}"
            if _caja_selector(ui, r_ctrl, resumen, es_ed, abierto):
                confirmar_borrador(estado, s)
                _abrir_drop_generico(estado, f"ed:{clave}", ops, None)

    if max_scroll > 0:
        M.deslizador(screen, pygame.Rect(r_lista.right - 12, r_lista.y, 10, r_lista.height),
                     scroll, visibles, filas_tot, r_lista,
                     lambda n: estado.__setitem__('edit_gen_scroll', n))

    # Frase de ayuda del campo bajo el ratón o activo, en la parte izquierda del pie de la ficha
    if ayuda_activa:
        M.texto(screen, ayuda_activa, (R_PIE_FICHA.x, R_PIE_FICHA.centery), 14, 'texto', M.GRIS, 'midleft',
                R_RESET_PAG.x - R_PIE_FICHA.x - 10, 14)


def _caja_selector(ui, r: pygame.Rect, texto: str, es_editado: bool, abierto: bool) -> bool:
    """Caja desplegable compacta: negrita si está editado, gris si es automático."""
    navegacion.registrar(r, texto)
    hover = r.collidepoint(ui.mouse)
    pygame.draw.rect(ui.screen, M.TONO if (hover or abierto) else M.PAPEL, r)
    pygame.draw.rect(ui.screen, M.ROJO if abierto else M.TINTA, r, 2)
    M.texto(ui.screen, texto, (r.x + 8, r.centery), 15, 'negrita' if es_editado else 'texto',
            M.TINTA if es_editado else M.GRIS, 'midleft', r.width - 28, 14)
    M.texto(ui.screen, "▼", (r.right - 7, r.centery), 14, 'texto', M.TINTA, 'midright')
    return ui.pulsado(r)


def _abrir_drop_generico(estado: dict, drop: str, ops: list, actual) -> None:
    ya = estado.get('edit_dropdown_activo') == drop
    estado['edit_dropdown_activo'] = None if ya else drop
    estado['edit_input_activo'] = None
    vals = [None] + [v for v, _t in ops]
    foco = vals.index(actual) if actual in vals else 0
    estado['edit_drop_foco'] = foco
    estado['edit_drop_off'] = max(0, foco - MAX_VISIBLE_DROP // 2)


# ════════════════════════════════════════════════════════════ dropdown genérico con scroll

def opciones_dropdown_generico(drop: str, estado: dict, s: dict) -> list[tuple[Any, str, pygame.Rect]]:
    """Devuelve `[(valor, texto, rect)]` visibles del dropdown genérico `ed:<clave>`, siempre en y <= 694."""
    if not str(drop).startswith('ed:'):
        return []
    clave = drop[3:]
    campo = _campo_por_clave(estado, s, clave)
    if campo is None:
        return []
    r_base = (estado.get('_edit_gen_rects') or {}).get(clave) or pygame.Rect(830, 260, 320, 32)
    tipo = campo.get('tipo', 'opcion')
    db = estado.get('edited_db') or {}
    seccion_api, ficha, _libre = contexto_ficha(estado, s)
    ed_mod = obtener_edicion(estado)
    actual = _llamar_edicion(ed_mod, 'valor', db, seccion_api, ficha, clave, defecto=None)
    seleccionados = set(actual) if tipo == 'lista' and isinstance(actual, (list, tuple)) else set()

    filas = [(None, str(campo.get('vacio') or "Automático (de fábrica)"))]
    for v, t in (campo.get('opciones') or ()):
        pref = "✓ " if (tipo == 'lista' and v in seleccionados) else ""
        filas.append((v, f"{pref}{t}"))

    visibles = min(len(filas), MAX_VISIBLE_DROP)
    max_off = max(0, len(filas) - visibles)
    off = estado['edit_drop_off'] = max(0, min(int(estado.get('edit_drop_off', 0) or 0), max_off))
    alto_tot = visibles * ALTO_FILA_DROP
    y0 = max(100, min(r_base.bottom, 694 - alto_tot))
    ancho = max(r_base.width, 240)
    x0 = min(r_base.x, 1262 - ancho)
    return [(v, t, pygame.Rect(x0, y0 + i * ALTO_FILA_DROP, ancho, ALTO_FILA_DROP))
            for i, (v, t) in enumerate(filas[off:off + visibles])]


def total_dropdown_generico(drop: str, estado: dict, s: dict) -> int:
    if not str(drop).startswith('ed:'):
        return 0
    campo = _campo_por_clave(estado, s, drop[3:])
    return 1 + len(campo.get('opciones') or ()) if campo else 0


def saltar_a(estado: dict, s: dict, drop: str, letra: str) -> None:
    """Con la lista abierta, escribir lleva el foco a la primera opción que empieza así (o que lo contiene)."""
    from alpha_football.aspecto import normal
    campo = _campo_por_clave(estado, s, drop[3:])
    if campo is None:
        return
    ahora, antes = pygame.time.get_ticks(), estado.get('_edit_salto') or ('', '', 0)
    escrito = (antes[1] if antes[0] == drop and ahora - antes[2] < 1200 else '') + letra
    estado['_edit_salto'] = (drop, escrito, ahora)
    textos = [normal(t) for _v, t in campo.get('opciones') or ()]
    busca = normal(escrito)
    i = next((i for i, t in enumerate(textos) if t.startswith(busca)), None)
    if i is None:
        i = next((i for i, t in enumerate(textos) if busca in t), None)
    if i is not None:
        estado['edit_drop_foco'] = i + 1                     # la fila 0 es «automático»
        estado['edit_drop_off'] = max(0, i + 1 - MAX_VISIBLE_DROP // 2)


def aplicar_dropdown_generico(estado: dict, s: dict, drop: str, valor) -> bool:
    """Aplica la elección del dropdown `ed:<clave>`. Devuelve True si debe mantenerse abierto (lista)."""
    clave = drop[3:]
    campo = _campo_por_clave(estado, s, clave)
    if campo is None:
        return False
    if campo.get('tipo') == 'lista':
        if valor is None:
            _aplicar_fijar(estado, s, clave, None)
            return False
        db = estado.get('edited_db') or {}
        seccion_api, ficha, _libre = contexto_ficha(estado, s)
        ed_mod = obtener_edicion(estado)
        actual = list(_llamar_edicion(ed_mod, 'valor', db, seccion_api, ficha, clave, defecto=None) or [])
        if valor in actual:
            actual.remove(valor)
        else:
            tope = campo.get('max')
            if tope and len(actual) >= int(tope):
                D._mensaje(estado, f"Máximo {tope} opciones en este campo.")
                return True
            actual.append(valor)
        _aplicar_fijar(estado, s, clave, actual if actual else None)
        return True
    _aplicar_fijar(estado, s, clave, valor)
    return False
