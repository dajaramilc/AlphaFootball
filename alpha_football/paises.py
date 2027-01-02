# -*- coding: utf-8 -*-
"""
v3.7.0: registro central de países y ligas (12 países; Arabia y la MLS solo tienen 1ª).

Reemplaza las listas fijas de ligas que estaban repartidas por el código (menu, market,
plantilla, copa, premios, negociación...). Todo lo que necesite "qué ligas hay", "de qué
región es" o "cómo se llama" lee de acá.
"""
from __future__ import annotations

import importlib
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

# v3.7.0: orden de la grilla del alta. Los nombres de las ligas que ya existían se conservan.
# 'region' decide la copa y la valoración; 'calendario' (si falta, el de su región) los meses en que se
# juega; 'liga_2a' None = país sin 2ª división; 'datos_reales' = sus medias no se reajustan al cargar.
PAISES = [
    {'codigo': 'inglaterra', 'nombre': 'Inglaterra', 'liga_id': 'premier', 'emoji': 'EN', 'region': 'europa',
     'liga': 'Premier League Parodia', 'liga_2a': 'Premier League Parodia - Championship', 'corto': 'ING'},
    {'codigo': 'espana', 'nombre': 'España', 'liga_id': 'laliga', 'emoji': 'ES', 'region': 'europa',
     'liga': 'LaLiga EA Sports Parodia', 'liga_2a': 'LaLiga EA Sports Parodia - Segunda División', 'corto': 'ESP'},
    {'codigo': 'italia', 'nombre': 'Italia', 'liga_id': 'seriea', 'emoji': 'IT', 'region': 'europa',
     'liga': 'Serie A Parodia', 'liga_2a': 'Serie B Parodia', 'corto': 'ITA'},
    {'codigo': 'brasil', 'nombre': 'Brasil', 'liga_id': 'brasil', 'emoji': 'BR', 'region': 'sudamerica',
     'liga': 'Brasileirao Parodia', 'liga_2a': 'Brasileirao Parodia - Série B', 'corto': 'BRA'},
    {'codigo': 'argentina', 'nombre': 'Argentina', 'liga_id': 'argentina', 'emoji': 'AR', 'region': 'sudamerica',
     'liga': 'Liga Profesional Argentina Parodia',
     'liga_2a': 'Liga Profesional Argentina Parodia - Primera Nacional', 'corto': 'ARG'},
    {'codigo': 'colombia', 'nombre': 'Colombia', 'liga_id': 'betplay', 'emoji': 'CO', 'region': 'sudamerica',
     'liga': 'Liga BetPlay Dimayor Parodia', 'liga_2a': 'Liga BetPlay Dimayor Parodia - Segunda División',
     'corto': 'COL'},
    {'codigo': 'uruguay', 'nombre': 'Uruguay', 'liga_id': 'uruguay', 'emoji': 'UY', 'region': 'sudamerica',
     'liga': 'Liga AUF Uruguaya Parodia', 'liga_2a': 'Segunda AUF Parodia', 'corto': 'URU'},
    {'codigo': 'ecuador', 'nombre': 'Ecuador', 'liga_id': 'ecuador', 'emoji': 'EC', 'region': 'sudamerica',
     'liga': 'LigaPro Ecuador Parodia', 'liga_2a': 'LigaPro Serie B Parodia', 'corto': 'ECU'},
    {'codigo': 'alemania', 'nombre': 'Alemania', 'liga_id': 'alemania', 'emoji': 'DE', 'region': 'europa',
     'liga': 'League Hit', 'liga_2a': 'Ler League', 'corto': 'ALE', 'datos_reales': True},
    {'codigo': 'francia', 'nombre': 'Francia', 'liga_id': 'francia', 'emoji': 'FR', 'region': 'europa',
     'liga': 'Farmers League', 'liga_2a': 'Baggette League', 'corto': 'FRA', 'datos_reales': True},
    {'codigo': 'arabia', 'nombre': 'Arabia Saudita', 'liga_id': 'arabia', 'emoji': 'SA', 'region': 'asia',
     'calendario': 'europa', 'liga': 'Liga de Camellos', 'liga_2a': None, 'corto': 'ARA', 'datos_reales': True},
    {'codigo': 'mls', 'nombre': 'Estados Unidos', 'liga_id': 'mls', 'emoji': 'US', 'region': 'norteamerica',
     'calendario': 'sudamerica', 'liga': 'Messi Love Sucks', 'liga_2a': None, 'corto': 'MLS', 'datos_reales': True},
]
TIPOS_LIGA = tuple(p['liga_id'] for p in PAISES)
EUROPA = tuple(p['liga_id'] for p in PAISES if p['region'] == 'europa')
SUDAMERICA = tuple(p['liga_id'] for p in PAISES if p['region'] == 'sudamerica')
LIGAS_NUEVAS = ('alemania', 'francia', 'arabia', 'mls')      # las que llegaron después de la base editada
EQUIPOS_POR_LIGA = 12

_M = 1_000_000
# Premio de liga según el puesto (1º..12º) y, en 2ª, del 1º al 6º (el resto cobra como el 6º).
_BONO_TOP = [150, 90, 50, 50, 25, 25, 10, 10, 10, 10, 10, 10]
_BONO_ALTO = [100, 60, 30, 30, 15, 15, 5, 5, 5, 5, 5, 5]
_BONO_MEDIO = [60, 35, 20, 20, 10, 10, 3, 3, 3, 3, 3, 3]
_BONO_BAJO = [30, 18, 10, 10, 5, 5, 2, 2, 2, 2, 2, 2]
_BONO_MINIMO = [20, 12, 7, 7, 3, 3, 1, 1, 1, 1, 1, 1]
_2A_TOP = [30, 16, 8, 4, 4, 2]
_2A_ALTO = [24, 12, 6, 3, 3, 1.6]
_2A_MEDIO = [12, 6, 3, 1.6, 1.6, 1]
_2A_BAJO = [6, 3, 1.6, 1, 1, .6]
_2A_MINIMO = [4, 2, 1, .6, .6, .4]
# Multiplicador de sueldos por liga (solo 1.ª división; las demás 1.0).
SUELDO_LIGA = {'arabia': 3.0, 'mls': 2.0}
# Economía de cada liga. 'presupuesto' y 'factor_ingresos': (1ª, 2ª); el presupuesto va en millones, del club
# de 2 estrellas al de 5. 'cupos' = plazas a su copa internacional (0 = no tiene). 'fuerza' = tope de media.
ECONOMIA = {
    'premier':   {'presupuesto': ((60, 220), (12, 40)), 'factor_ingresos': (1.0, 1.5), 'fuerza': 85, 'cupos': 5,
                  'bono': (_BONO_TOP, _2A_TOP)},
    'laliga':    {'presupuesto': ((35, 200), (4, 15)), 'factor_ingresos': (1.0, 3.4), 'fuerza': 85, 'cupos': 5,
                  'bono': (_BONO_ALTO, _2A_ALTO)},
    'seriea':    {'presupuesto': ((35, 200), (4, 15)), 'factor_ingresos': (1.0, 2.7), 'fuerza': 85, 'cupos': 5,
                  'bono': (_BONO_ALTO, _2A_ALTO)},
    'brasil':    {'presupuesto': ((10, 45), (2, 8)), 'factor_ingresos': (1.0, 1.2), 'fuerza': 80, 'cupos': 7,
                  'bono': (_BONO_MEDIO, _2A_MEDIO)},
    'argentina': {'presupuesto': ((6, 30), (1, 4)), 'factor_ingresos': (1.0, 2.4), 'fuerza': 80, 'cupos': 6,
                  'bono': (_BONO_BAJO, _2A_BAJO)},
    'betplay':   {'presupuesto': ((2, 12), (.5, 2.5)), 'factor_ingresos': (2.7, 4.4), 'fuerza': 76, 'cupos': 5,
                  'bono': (_BONO_MINIMO, _2A_MINIMO)},
    'uruguay':   {'presupuesto': ((2, 12), (.5, 2.5)), 'factor_ingresos': (1.6, 2.6), 'fuerza': 76, 'cupos': 5,
                  'bono': (_BONO_MINIMO, _2A_MINIMO)},
    'ecuador':   {'presupuesto': ((2, 12), (.5, 2.5)), 'factor_ingresos': (1.3, 2.5), 'fuerza': 76, 'cupos': 5,
                  'bono': (_BONO_MINIMO, _2A_MINIMO)},
    'alemania':  {'presupuesto': ((30, 170), (3, 12)), 'factor_ingresos': (.85, 5.6), 'fuerza': 85, 'cupos': 5,
                  'bono': (_BONO_ALTO, _2A_MEDIO)},
    'francia':   {'presupuesto': ((20, 150), (2, 9)), 'factor_ingresos': (1.0, 5.8), 'fuerza': 85, 'cupos': 4,
                  'bono': (_BONO_ALTO, _2A_BAJO)},
    'arabia':    {'presupuesto': ((50, 200), None), 'factor_ingresos': (1.40, None), 'fuerza': 82, 'cupos': 0,
                  'factor_sueldo': SUELDO_LIGA['arabia'], 'bono': (_BONO_TOP, None)},
    'mls':       {'presupuesto': ((8, 40), None), 'factor_ingresos': (3.1, None), 'fuerza': 78, 'cupos': 0,
                  'factor_sueldo': SUELDO_LIGA['mls'], 'bono': (_BONO_MEDIO, None)},
}
PRESUPUESTO_RANGO = {(t, d): (int(r[0] * _M), int(r[1] * _M))
                     for t, e in ECONOMIA.items() for d, r in enumerate(e['presupuesto'], 1) if r}
FACTOR_INGRESOS = {(t, d): f for t, e in ECONOMIA.items() for d, f in enumerate(e['factor_ingresos'], 1) if f}
FUERZA_LIGA = {t: e['fuerza'] for t, e in ECONOMIA.items()}
BONO_LIGA = {t: [int(x * _M) for x in e['bono'][0]] for t, e in ECONOMIA.items()}
BONO_LIGA_2A = {t: [int(x * _M) for x in e['bono'][1]] for t, e in ECONOMIA.items() if e['bono'][1]}


def tiene_2a(tipo: str) -> bool:
    return bool((pais_de(tipo) or {}).get('liga_2a'))


def sin_descenso(tipo: str) -> bool:
    """Los países conocidos que no tienen 2ª: ahí nadie baja."""
    return pais_de(tipo) is not None and not tiene_2a(tipo)


def calendario_de(tipo: str) -> str:
    """'europa' o 'sudamerica': en qué meses se juega esa liga (o copa)."""
    p = pais_de(tipo) or {}
    cal = p.get('calendario') or p.get('region')
    return 'sudamerica' if cal == 'sudamerica' or tipo == 'libertadores' else 'europa'


def paises_del_calendario(cal: str) -> tuple:
    return tuple(t for t in TIPOS_LIGA if calendario_de(t) == cal)


def copa_de_liga(tipo: str) -> Optional[str]:
    """'champions' / 'libertadores' según la región; None si ese país no tiene torneo internacional."""
    return 'champions' if es_europa(tipo) else 'libertadores' if es_sudamerica(tipo) else None


_POR_TIPO = {p['liga_id']: p for p in PAISES}
_POR_CODIGO = {p['codigo']: p for p in PAISES}


def num_jornadas(n_equipos: int) -> int:
    """Ida y vuelta: 2·(n−1) jornadas (12 equipos → 22)."""
    try:
        return max(2, 2 * (int(n_equipos) - 1))
    except Exception:
        return 2


def pais_de(tipo: str) -> Optional[dict]:
    """País por liga_id ('seriea') o por código ('italia'); None si no existe."""
    return _POR_TIPO.get(str(tipo or '')) or _POR_CODIGO.get(str(tipo or ''))


def es_europa(tipo: str) -> bool:
    return tipo in EUROPA or tipo == 'champions'


def es_sudamerica(tipo: str) -> bool:
    return tipo in SUDAMERICA or tipo == 'libertadores'


RUTA_DB_EDITADA = "alpha_football_edited_db.json"
MAX_NOMBRE_LIGA = 40
_cache_overrides: dict = {'mtime': None, 'ligas': {}, 'copas': {}, 'marcas': {}, 'reglas': {}, 'caras_dt': {}}
COPAS_DEFECTO = {'champions': 'Champions', 'libertadores': 'Libertadores', 'intercontinental': 'Copa Intercontinental',
                 # copas nacionales ('nac_<liga_id>', copas_nacionales.py)
                 'nac_premier': 'La Taza de Té FA', 'nac_laliga': 'Copa Ladrones de Oro',
                 'nac_seriea': 'Coppa Espresso', 'nac_brasil': 'Copa do Samba Eterno',
                 'nac_argentina': 'Copa del Asado Sin Fin', 'nac_betplay': 'Copa BetFail',
                 'nac_uruguay': 'Copa del Mate Lavado', 'nac_ecuador': 'Copa Mitad y Mitad',
                 'nac_alemania': 'DFB Cerveza-Pokal', 'nac_francia': 'Coupe du Croissant',
                 'nac_arabia': 'Copa del Camello Real', 'nac_mls': 'US Open Buffet Cup'}


def _overrides(clave: str = 'ligas') -> dict:
    """
    v3.7.0: nombres puestos en el editor ("_ligas", "_copas" y "_marcas" de la base editada). Se cachea por
    mtime del archivo: las pantallas lo consultan en cada frame y la base pesa varios MB.
    """
    import json
    import os
    try:
        try:
            mtime = os.stat(RUTA_DB_EDITADA).st_mtime
        except (OSError, ValueError):
            _cache_overrides.update(mtime=None, ligas={}, copas={}, marcas={}, reglas={}, caras_dt={})
            return {}
        if _cache_overrides['mtime'] != mtime:
            with open(RUTA_DB_EDITADA, 'r', encoding='utf-8') as f:
                db = json.load(f)
            for k in ('ligas', 'copas', 'marcas', 'reglas'):
                v = db.get('_' + k) if isinstance(db, dict) else None
                _cache_overrides[k] = v if isinstance(v, dict) else {}
            try:
                from alpha_football.edicion import caras_dt
                _cache_overrides['caras_dt'] = caras_dt(db)
            except Exception as e_cara:
                logger.error(f"No se pudieron leer las caras de los técnicos: {e_cara}")
                _cache_overrides['caras_dt'] = {}
            _cache_overrides['mtime'] = mtime
        return _cache_overrides[clave]
    except Exception as e_ov:
        logger.error(f"No se pudieron leer los nombres editados: {e_ov}")
        return {}


def economia_editada(tipo: str, clave: str, defecto, minimo: float, maximo: float):
    """Lo puesto en el editor para la economía de la 1ª de ese país; fuera de rango o dañado, `defecto`."""
    d = _overrides().get(tipo)
    v = d.get(clave) if isinstance(d, dict) else None
    if v is None:
        return defecto
    if isinstance(v, (int, float)) and minimo <= v <= maximo:
        return v
    logger.warning(f"Economía editada de {tipo}: «{clave}» fuera de rango, se ignora: {v!r}")
    return defecto


def factor_sueldo(tipo: str) -> float:
    return float(economia_editada(tipo, 'sueldos', SUELDO_LIGA.get(tipo, 1.0), 0.5, 5))


def tabla_bonos(tipo: str, division: int = 1) -> list:
    """El premio por puesto; el del campeón de 1ª puede venir del editor."""
    if int(division or 1) == 2:
        return BONO_LIGA_2A.get(tipo) or BONO_LIGA_2A['betplay']
    tabla = list(BONO_LIGA.get(tipo) or BONO_LIGA['betplay'])
    tabla[0] = int(economia_editada(tipo, 'premio', tabla[0], 0, 1_000_000_000))
    return tabla


def nombre_copa(tipo: str) -> str:
    """Nombre de la copa internacional: el del editor si existe."""
    return str(_overrides('copas').get(tipo) or '').strip() or COPAS_DEFECTO.get(tipo, str(tipo))


def titulo_copa(tipo: str, defecto: str) -> str:
    """Título en mayúsculas: el nombre del editor o `defecto`."""
    return str(_overrides('copas').get(tipo) or '').strip().upper() or defecto


def nombre_marca(marca):
    """El nombre visible de una marca del catálogo (el del editor si existe)."""
    return str(_overrides('marcas').get(marca) or '').strip() or marca


def nombre_liga_defecto(tipo: str, division: int = 1) -> str:
    p = pais_de(tipo)
    if not p:
        return f"Liga {str(tipo).upper()} Parodia"
    return (p['liga_2a'] or p['liga']) if int(division or 1) == 2 else p['liga']


def nombre_liga(tipo: str, division: int = 1) -> str:
    """Nombre de la liga: el del editor (v3.7.0) si existe, si no el del registro."""
    p = pais_de(tipo)
    if p:
        campo = 'nombre_2a' if int(division or 1) == 2 else 'nombre'
        propio = str((_overrides().get(p['liga_id']) or {}).get(campo) or '').strip()
        if propio:
            return propio[:MAX_NOMBRE_LIGA]
    return nombre_liga_defecto(tipo, division)


def fijar_nombre_en_db(db: dict, tipo: str, division: int, nombre: str) -> None:
    """v3.7.0: escribe (o borra, si queda vacío) el nombre de liga en un dict de base editada."""
    p = pais_de(tipo)
    if not p or not isinstance(db, dict):
        return
    campo = 'nombre_2a' if int(division or 1) == 2 else 'nombre'
    nombre = str(nombre or '')[:MAX_NOMBRE_LIGA]
    ligas = db.setdefault('_ligas', {})
    entrada = ligas.setdefault(p['liga_id'], {})
    if nombre.strip():
        entrada[campo] = nombre
    else:
        entrada.pop(campo, None)
        if not entrada:
            ligas.pop(p['liga_id'], None)


def renombrar_liga(tipo: str, division: int, nombre: str) -> None:
    """
    v3.7.0: renombra la liga (1ª o 2ª) y lo persiste en "_ligas" de la base editada
    (se trunca a 40 caracteres; vacío = vuelve al nombre por defecto).
    """
    import json
    import os
    try:
        db = {}
        if os.path.exists(RUTA_DB_EDITADA):
            with open(RUTA_DB_EDITADA, 'r', encoding='utf-8') as f:
                db = json.load(f)
            if not isinstance(db, dict):
                db = {}
        fijar_nombre_en_db(db, tipo, division, nombre)
        with open(RUTA_DB_EDITADA, 'w', encoding='utf-8') as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        _cache_overrides['mtime'] = None
    except Exception as e_ren:
        logger.error(f"No se pudo renombrar la liga {tipo} ({division}ª): {e_ren}")


def clave_db(tipo: str, division: int = 1) -> str:
    """v3.7.0: clave de la liga en alpha_football_edited_db.json ('premier' / 'segunda_premier')."""
    return f"segunda_{tipo}" if int(division or 1) == 2 else str(tipo)


def cargar_datos_liga(tipo: str, division: int = 1) -> Optional[Any]:
    """
    Liga cruda desde data/<tipo>.py o data/segunda_<tipo>.py (sin post-procesos).
    None si el país todavía no tiene datos (módulo inexistente) o la liga viene vacía.
    """
    if tipo not in TIPOS_LIGA or (int(division or 1) == 2 and not tiene_2a(tipo)):
        return None
    modulo = f"alpha_football.data.{'segunda_' if int(division or 1) == 2 else ''}{tipo}"
    try:
        mod = importlib.import_module(modulo)
    except ModuleNotFoundError as e_mod:
        if getattr(e_mod, 'name', '') == modulo:
            return None   # v3.7.0: país sin datos todavía → sin liga (no un mock)
        raise
    liga = mod.get_liga()
    if liga is None or not getattr(liga, 'equipos', None):
        return None
    liga.num_jornadas = num_jornadas(len(liga.equipos))
    liga.nombre = nombre_liga(tipo, division)   # v3.7.0: nombre del registro (o el del editor)
    return liga


def completar_ligas(estado: dict) -> None:
    """
    v3.7.0: migración de partidas (se llama al empezar cada temporada; idempotente).
    - Carga los países/divisiones que falten (saves de 5 países → 8).
    - Completa cada liga hasta 12 con clubes de los datos que no estén en NINGUNA liga
      (primero de su división, después de la otra del país).
    - Fija num_jornadas = 2·(n−1); a las ligas cambiadas les vacía el calendario (se regenera).
    - Clásicos, DTs de la IA, contratos (los valores ya vienen de la carga).
    """
    try:
        from alpha_football.ui import menu as _menu
    except Exception as e_imp:
        logger.error(f"completar_ligas: no se pudo importar el menú: {e_imp}")
        return
    primeras = estado.setdefault('primera_division', {})
    segunda = estado.setdefault('segunda_division', {})
    mapas = {1: primeras, 2: segunda}
    cache: dict = {}

    def _cargada(tipo, div):
        if (tipo, div) not in cache:
            try:
                cache[(tipo, div)] = (_menu.load_league_teams(tipo) if div == 1
                                      else _menu.load_division_teams(tipo, 2))
            except Exception as e_load:
                logger.error(f"completar_ligas: no se pudo cargar {tipo} ({div}ª): {e_load}")
                cache[(tipo, div)] = None
        return cache[(tipo, div)]

    def _usados() -> set:
        return {eq.nombre for m in mapas.values() for l in m.values() if l is not None
                for eq in getattr(l, 'equipos', []) or []}

    cambiadas = []
    try:
        # 1. Países / divisiones que faltan en la partida.
        for tipo in TIPOS_LIGA:
            for div, mapa in mapas.items():
                if mapa.get(tipo) is not None:
                    continue
                liga = _cargada(tipo, div)
                if liga is None:
                    continue
                cache.pop((tipo, div), None)   # el objeto pasa a ser la liga viva, no una fuente
                usados = _usados()
                liga.equipos = [eq for eq in liga.equipos if eq.nombre not in usados]
                liga.division = div
                mapa[tipo] = liga
                cambiadas.append(liga)
                logger.info(f"completar_ligas: se agregó {tipo} ({div}ª) con {len(liga.equipos)} clubes")
        # 2. Completar hasta 12 y fijar las jornadas.
        for tipo in TIPOS_LIGA:
            for div, mapa in mapas.items():
                liga = mapa.get(tipo)
                if liga is None:
                    continue
                if len(liga.equipos) < EQUIPOS_POR_LIGA:
                    usados = _usados()
                    for fuente_div in ((div, 3 - div) if tiene_2a(tipo) else (div,)):
                        fuente = _cargada(tipo, fuente_div)
                        for eq in (getattr(fuente, 'equipos', None) or []):
                            if len(liga.equipos) >= EQUIPOS_POR_LIGA:
                                break
                            if eq.nombre not in usados:
                                usados.add(eq.nombre)
                                liga.equipos.append(eq)   # en el sitio: estado['equipos'] sigue apuntando
                    if liga not in cambiadas:
                        cambiadas.append(liga)
                for eq in liga.equipos:
                    eq.division = div
                n_j = num_jornadas(len(liga.equipos))
                if getattr(liga, 'num_jornadas', None) != n_j:
                    liga.num_jornadas = n_j
                    if liga not in cambiadas:
                        cambiadas.append(liga)
        for liga in cambiadas:
            liga.calendario = []
            liga.jornada_actual = 1
    except Exception as e_comp:
        logger.error(f"completar_ligas: error completando ligas: {e_comp}")
    try:
        _menu.sincronizar_nombres_ligas(primeras, segunda)
    except Exception as e_nom:
        logger.error(f"completar_ligas: no se pudieron sincronizar los nombres: {e_nom}")
    if not cambiadas:
        return
    try:
        from alpha_football.data.clasicos import asignar_rivales
        asignar_rivales([eq for m in mapas.values() for l in m.values() if l is not None for eq in l.equipos])
    except Exception as e_cl:
        logger.error(f"completar_ligas: no se pudieron asignar los clásicos: {e_cl}")
    try:
        from alpha_football.entrenadores import asegurar_dts
        asegurar_dts(estado)
    except Exception as e_dt:
        logger.error(f"completar_ligas: no se pudieron asignar los DTs: {e_dt}")
    try:
        from alpha_football.finanzas import asegurar_contratos
        asegurar_contratos(estado)
    except Exception as e_ct:
        logger.error(f"completar_ligas: no se pudieron asegurar los contratos: {e_ct}")
    estado.pop('_pool_internacional', None)
    logger.info(f"completar_ligas: {len(cambiadas)} ligas migradas a {EQUIPOS_POR_LIGA} equipos")
