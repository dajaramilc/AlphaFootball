# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Lógica del editor (sin dibujo): la base editada (cargar, guardar con copias, restaurar),
deshacer, validación, clubes y jugadores, DT, ligas, copas, marcas y colores. La pantalla es edit_screen.py.
"""
import json
import logging
import os
import pickle
import random
import shutil
import time

import pygame

from alpha_football import edicion, identidad
from alpha_football.edicion import PALETA
from alpha_football import paises as _paises
from alpha_football.estilos import ESTILOS_UI as ESTILOS_TACTICOS, NOMBRE_ESTILO, normalizar_estilo

logger = logging.getLogger(__name__)

RUTA_DB = "alpha_football_edited_db.json"
COPIAS = 3                      # copias .bak1 … .bak3 de lo guardado antes

RASGOS_JUGADOR = ["ninguno", "regateador", "pulmon_de_hierro", "rustico", "lider"]
POSICIONES = ["POR", "DEF", "MED", "DEL"]
SECCIONES = [('clubes', 'Clubes'), ('jugadores', 'Jugadores'), ('entrenadores', 'DT'), ('ligas', 'Ligas y copas'),
             ('marcas', 'Marcas'), ('reglas', 'Reglas')]
LIBRES = '_libres'            # valor de edit_liga_sel en modo "sin club"
ID_BASE_LIBRES = 90000        # ids de los jugadores libres creados en el editor
COPAS = ('libertadores', 'champions')                      # claves con clubes de copa en la base
NOMBRES_COPA = ('champions', 'libertadores', 'intercontinental') + tuple(
    k for k in _paises.COPAS_DEFECTO if k.startswith('nac_'))

# --- v4.9.2: patrocinios de la primera temporada de cada club (pestaña CLUBES) ---
ESPACIOS_PATRO = (('camiseta', "Camiseta"), ('manga', "Manga (ropa)"), ('estadio', "Estadio"))



def region_editor(estado: dict) -> str:
    from alpha_football.patrocinios import region_de_liga
    tipo, _div = _tipo_div(estado.get('edit_liga_sel'))
    return 'sudamerica' if tipo == 'libertadores' else region_de_liga(tipo)


def patrocinio_editor(club: dict, espacio: str):
    """Con qué arrancará el club en ese espacio: la marca editada, si no la real; 'ninguno' = sin
    patrocinador (p. ej. estadio sin naming); None = al azar."""
    from alpha_football import patrocinios as P
    return P.inicial_de(edicion.nombre_de_fabrica(club), club.get('patrocinios'), espacio)




def opciones_patro(club: dict, espacio: str, region: str, nivel: str) -> list:
    """Opciones del dropdown: los rubros de la región, o [None = al azar, 'ninguno'] + las marcas del rubro actual."""
    from alpha_football import patrocinios as P
    marcas = sorted(P.marcas_base(region), key=lambda m: (m[1], m[0]))
    if nivel == 'rubro':
        return sorted({m[1] for m in marcas})
    actual = {m[0]: m for m in marcas}.get(patrocinio_editor(club, espacio))
    return [None, P.SIN_PATROCINIO] + ([m[0] for m in marcas if m[1] == actual[1]] if actual else [])


def fijar_patrocinio(club: dict, espacio: str, marca) -> None:
    """Guarda la marca editada; None = "al azar": se borra lo editado y vuelve a valer el dato real."""
    editados = club.setdefault('patrocinios', {})
    if marca is None:
        editados.pop(espacio, None)
    else:
        editados[espacio] = marca
    if not editados:
        club.pop('patrocinios', None)


def fijar_rubro(club: dict, espacio: str, region: str, rubro: str) -> None:
    """Elegir un rubro deja su primera marca (si ya había una de ese rubro, no la pisa)."""
    from alpha_football import patrocinios as P
    del_rubro = sorted(m[0] for m in P.marcas_base(region) if m[1] == rubro)
    if del_rubro and patrocinio_editor(club, espacio) not in del_rubro:
        fijar_patrocinio(club, espacio, del_rubro[0])


def correr_scroll(estado: dict, clave_off: str, idx: int, visibles: int, total: int) -> None:
    """Corre el scroll para que la fila `idx` quede visible."""
    off = int(estado.get(clave_off, 0) or 0)
    if idx >= 0 and not off <= idx < off + visibles:
        estado[clave_off] = max(0, min(idx, total - visibles))


def _backfill_internacionales(db: dict) -> None:
    """
    v0.8.8: las "ligas" internacionales editables ('libertadores' y 'champions') tienen solo los clubes de
    relleno, los que no juegan ninguna liga. Los que ya viven en una (Bayerna, Piamonte…) se editan allá.
    """
    try:
        from alpha_football.data.internacional import get_pool_libertadores, get_pool_champions
        for clave, pool in (('libertadores', get_pool_libertadores), ('champions', get_pool_champions)):
            propios = {edicion.nombre_de_fabrica(c): c for c in db.get(clave) or [] if isinstance(c, dict)}
            db[clave] = [propios.get(eq.nombre) or eq.to_dict() for eq in pool()]
    except Exception as e_intl:
        logger.error(f"Error al inicializar equipos internacionales en editor: {e_intl}")


def _backfill_potenciales(db: dict) -> None:
    """
    v0.8.9: siembra el `potencial` (techo de OVR) de cada jugador de la DB del editor que
    todavía no lo tenga (0/ausente). La base del editor se arma desde `to_dict()` (sin pasar
    por `market.asignar_valores_iniciales`), así que sin esto TODOS quedarían en 0 y el campo
    "Potencial" del editor mostraría siempre el OVR. Solo siembra donde falta → respeta los
    potenciales editados a mano. RNG sembrado por id → coincide con el que vería la carrera.
    """
    try:
        import random
        from alpha_football.desarrollo import calcular_potencial
        from alpha_football.models import techo_real
    except Exception as e_imp:
        logger.error(f"No se pudo importar calcular_potencial para el editor: {e_imp}")
        return
    for equipos in db.values():
        if not isinstance(equipos, list):
            continue
        for equipo in equipos:
            for j in equipo.get('jugadores', []):
                try:
                    if j.get('potencial'):
                        j['potencial'] = techo_real(j.get('nombre'), j.get('apellido'), j['potencial'])
                        continue
                    ovr = int(j.get('overall') or 0)
                    if not ovr:
                        attrs = [j.get('ataque'), j.get('defensa'), j.get('fisico'),
                                 j.get('tecnica'), j.get('mental')]
                        attrs = [int(a) for a in attrs if a is not None]
                        ovr = (sum(attrs) // len(attrs)) if attrs else 70
                    edad = int(j.get('edad', 25) or 25)
                    j['potencial'] = calcular_potencial(ovr, edad, random.Random(int(j.get('id', 0) or 0)))
                except Exception as e_pot:
                    logger.debug(f"No se pudo sembrar potencial de {j.get('nombre', '?')}: {e_pot}")


from alpha_football import paises as _paises

MAX_NOMBRE_LIGA = 40   # v3.7.0


def pestanas_editor() -> list:
    """v3.7.0: [(clave, texto)] = los 8 países (1ª; la 2ª con el selector) + las 2 copas."""
    return [(p['liga_id'], p['corto']) for p in _paises.PAISES] + [('libertadores', 'LIB'), ('champions', 'UCL')]


def _tipo_div(clave: str) -> tuple:
    """v3.7.0: 'segunda_seriea' -> ('seriea', 2); 'premier' -> ('premier', 1); copas -> (clave, None)."""
    clave = str(clave or '')
    if clave.startswith('segunda_') and clave[len('segunda_'):] in _paises.TIPOS_LIGA:
        return clave[len('segunda_'):], 2
    if clave in _paises.TIPOS_LIGA:
        return clave, 1
    return clave, None


def _backfill_ligas(db: dict) -> None:
    """
    v3.7.0: la base del editor tiene la 1ª y la 2ª ('segunda_<tipo>') de los 8 países con 12
    clubes: bases viejas (5 países, ligas de 6/8, sin 2ª) se completan con los datos, sin
    repetir nombres de club en ninguna liga. Nunca pisa los clubes ya editados.
    """
    claves = [clave for clave, _t in ligas_editor()]
    usados = {eq.get('nombre') for c in claves for eq in (db.get(c) or []) if isinstance(eq, dict)}
    for tipo in _paises.TIPOS_LIGA:
        for div in ((1, 2) if _paises.tiene_2a(tipo) else (1,)):
            clave = _paises.clave_db(tipo, div)
            lista = db.get(clave) if isinstance(db.get(clave), list) else []
            if len(lista) >= _paises.EQUIPOS_POR_LIGA:
                db[clave] = lista
                continue
            try:
                liga = _paises.cargar_datos_liga(tipo, div)
                if liga is not None:
                    from alpha_football.plantilla import expandir_liga
                    from alpha_football.market import escalar_presupuestos
                    # posicional (ver menu._completar_con_datos): los editados son los primeros
                    orden = list(liga.equipos[len(lista):]) + list(liga.equipos[:len(lista)])
                    liga.equipos = [eq for eq in orden if eq.nombre not in usados]
                    liga.equipos = liga.equipos[:_paises.EQUIPOS_POR_LIGA - len(lista)]
                    expandir_liga(liga, 20)
                    escalar_presupuestos(liga)
                    for eq in liga.equipos:
                        usados.add(eq.nombre)
                        lista.append(eq.to_dict())
            except Exception as e_bl:
                logger.error(f"Error al completar la liga {clave} en el editor: {e_bl}")
            db[clave] = lista


def cambiar_division_editor(estado: dict) -> None:
    """v3.7.0: alterna la pestaña del país entre su 1ª y su 2ª (las copas no tienen división)."""
    tipo, div = _tipo_div(estado.get('edit_liga_sel', 'premier'))
    if div is None or not _paises.tiene_2a(tipo):
        return
    estado['edit_liga_sel'] = _paises.clave_db(tipo, 2 if div == 1 else 1)
    for k, v in (('edit_equipo_idx', 0), ('edit_jugador_idx', -1), ('edit_squad_offset', 0),
                 ('edit_teams_offset', 0), ('edit_input_activo', None)):
        estado[k] = v


def nombre_liga_editor(estado: dict) -> str:
    """v3.7.0: el nombre (editado o por defecto) de la liga de la pestaña actual."""
    tipo, div = _tipo_div(estado.get('edit_liga_sel', 'premier'))
    if div is None:
        return ''
    campo = 'nombre_2a' if div == 2 else 'nombre'
    db = estado.get('edited_db') or {}
    propio = ((db.get('_ligas') or {}).get(tipo) or {}).get(campo)
    return propio if propio is not None else _paises.nombre_liga_defecto(tipo, div)


def set_nombre_liga_editor(estado: dict, nombre: str) -> None:
    """v3.7.0: renombra en memoria (se persiste con APLICAR Y GUARDAR); máx. 40 caracteres."""
    try:
        tipo, div = _tipo_div(estado.get('edit_liga_sel', 'premier'))
        db = estado.get('edited_db')
        if div is None or db is None:
            return
        campo = 'nombre_2a' if div == 2 else 'nombre'
        db.setdefault('_ligas', {}).setdefault(tipo, {})[campo] = str(nombre or '')[:MAX_NOMBRE_LIGA]
    except Exception as e_nl:
        logger.error(f"No se pudo renombrar la liga en el editor: {e_nl}")


def base_de_fabrica() -> bytes:
    """La base con la que salió esta versión del juego (JSON), o b'' si no se puede leer."""
    import gzip
    from alpha_football.rutas import raiz_juego
    try:
        return gzip.decompress((raiz_juego() / 'alpha_football' / 'data' / 'base_de_fabrica.json.gz').read_bytes())
    except (OSError, EOFError) as e:
        logger.error(f"No se pudo leer la base de fábrica: {e}")
        return b''


def cargar_base_datos_inicial(estado: dict) -> dict:
    """Carga la base de datos editada desde JSON si existe, o la inicializa desde los módulos base."""
    if 'edited_db' in estado:
        return estado['edited_db']

    ruta_db = RUTA_DB
    if os.path.exists(ruta_db):
        try:
            with open(ruta_db, "r", encoding="utf-8") as f:
                db = json.load(f)
                _backfill_ligas(db)            # v3.7.0: 8 países × 1ª/2ª con 12 clubes
                _backfill_internacionales(db)  # v0.8.8: añadir int'l si faltan
                _backfill_potenciales(db)      # v0.8.9: sembrar potencial donde falte
                estado['edited_db'] = db
                return db
        except Exception as e:
            logger.error(f"Error al cargar base de datos editada: {e}")

    # Inicializar desde los datos base del juego
    db = {}
    _backfill_ligas(db)   # v3.7.0: 8 países × 1ª/2ª desde los datos

    # v0.8.8: añadir los equipos internacionales (Libertadores / Champions) editables.
    _backfill_internacionales(db)
    _backfill_potenciales(db)  # v0.8.9: sembrar potencial donde falte

    estado['edited_db'] = db
    return db

def dt_efectivo(club: dict) -> tuple:
    """v4.6.0: (nombre, estilo, calif) que tendrá el DT del club en la carrera: lo editado o, si
    no, el real de la tabla (nombre '' = uno al azar) y la calificación según las estrellas."""
    from types import SimpleNamespace
    from alpha_football.data.entrenadores import DT_REALES
    from alpha_football.entrenadores import calif_inicial
    real = DT_REALES.get(edicion.nombre_de_fabrica(club))
    nombre = str(club.get('dt_nombre') or '').strip() or (real[0] if real else '')
    estilo = club.get('dt_estilo') or (real[1] if real else normalizar_estilo(club.get('estilo_dt')))
    calif = int(club.get('dt_calif') or 0) or calif_inicial(SimpleNamespace(estrellas=club.get('estrellas', 3.0)))
    return nombre, estilo, calif


def campos_dt(libre: bool) -> tuple:
    """Claves (nombre, estilo, calif) del DT: las del DT libre o las del DT de un club."""
    return ('nombre', 'estilo', 'calif') if libre else ('dt_nombre', 'dt_estilo', 'dt_calif')


def ligas_editor() -> list:
    """v4.6.0: [(clave, texto)] de las ligas de la sección LIGAS (1ª y, si el país la tiene, 2ª)."""
    return [(_paises.clave_db(p['liga_id'], d), f"{p['corto']} {d}ª") for p in _paises.PAISES for d in (1, 2)
            if d == 1 or p['liga_2a']]


def nuevo_dt_libre(db: dict) -> int:
    """Agrega un DT sin club a la base y devuelve su índice."""
    lista = db.setdefault('_dts_libres', [])
    lista.append({'nombre': 'Nuevo DT', 'estilo': 'anchelottismo', 'calif': 50})
    return len(lista) - 1


def nuevo_jugador_libre(db: dict) -> int:
    """Agrega un jugador libre (MED, 70, 27 años) a la base y devuelve su índice."""
    from alpha_football.models import Jugador
    lista = db.setdefault('_libres', [])
    jid = max([ID_BASE_LIBRES - 1] + [int(j.get('id', 0) or 0) for j in lista]) + 1
    j = Jugador(nombre='Nuevo', apellido=f'Libre {jid - ID_BASE_LIBRES + 1}', posicion='MED', ataque=70,
                defensa=70, fisico=70, tecnica=70, mental=70, moral=70, id=jid, edad=27).to_dict()
    j['potencial'] = 70
    lista.append(j)
    return len(lista) - 1


# --- v0.4.22.0: editor ampliado (jugador completo, crear jugador de club, DT completo) -----------------
ATRIBUTOS = ("ataque", "defensa", "fisico", "tecnica", "mental")
PERSONALIDADES = ["normal", "lider", "profesional", "polemico", "mercenario"]
# Campos de la 2ª página del jugador: (clave, etiqueta, tipo, a, b). 'int': a = mínimo, b = máximo;
# 'sel': a = clave de la lista de opciones ('personalidad' | 'nacionalidad'), b = None.
CAMPOS_JUGADOR_P2 = [
    ('ataque', "Ataque", 'int', 1, 99), ('defensa', "Defensa", 'int', 1, 99),
    ('fisico', "Físico", 'int', 1, 99), ('tecnica', "Técnica", 'int', 1, 99),
    ('mental', "Mental", 'int', 1, 99), ('penales', "Penales", 'int', 0, 99),            # 0 = se deriva de técnica/mental
    ('resistencia', "Resistencia", 'int', 0, 99), ('moral', "Moral", 'int', 0, 100),   # 0 = se deriva del físico y la edad
    ('energia', "Energía", 'int', 0, 100), ('contrato_anios', "Años de contrato", 'int', 0, 6),
    ('salario', "Salario ($/año)", 'int', 0, 500_000_000), ('clausula', "Cláusula ($)", 'int', 0, 2_000_000_000),
    ('personalidad', "Personalidad", 'sel', 'personalidad', None),
    ('nacionalidad', "Nacionalidad", 'sel', 'nacionalidad', None),
]


def overall_de(j: dict) -> int:
    """Media de los 5 atributos (igual que Jugador.overall)."""
    return sum(int(j.get(a, 0) or 0) for a in ATRIBUTOS) // 5


def fijar_campo_int(j: dict, clave: str, valor, minimo: int, maximo: int) -> int:
    """Escribe un campo numérico dentro de su rango; si es un atributo, `overall` y el techo siguen coherentes."""
    v = max(minimo, min(maximo, int(valor)))
    j[clave] = v
    if clave in ATRIBUTOS:
        j['overall'] = overall_de(j)
        if int(j.get('potencial') or 0) < j['overall']:     # el techo nunca queda bajo la media
            j['potencial'] = j['overall']
    return v


def fijar_ovr_todos(j: dict, ovr) -> None:
    """Atajo del campo OVR: los 5 atributos quedan iguales."""
    ovr = max(1, min(99, int(ovr)))
    for a in ATRIBUTOS:
        j[a] = ovr
    j['overall'] = ovr
    if int(j.get('potencial') or 0) < ovr:
        j['potencial'] = ovr


def teclear_entero(actual, char, minimo: int, maximo: int, max_digitos: int) -> int:
    """Valor tras teclear un dígito: el 0 inicial se reemplaza, no pasa de `max_digitos` ni del techo."""
    base = int(actual or 0)
    if not str(char).isdigit():
        return base
    s = str(base)
    nuevo = str(char) if s == '0' else s + str(char)
    return base if len(nuevo) > max_digitos else min(maximo, int(nuevo))


def borrar_digito(actual) -> int:
    s = str(int(actual or 0))[:-1]
    return int(s) if s else 0


def ciclar_opcion(actual, opciones: list, paso: int = 1):
    """Siguiente (o anterior) opción de la lista; un valor que no está arranca en la primera."""
    if not opciones:
        return actual
    i = opciones.index(actual) if actual in opciones else -1
    return opciones[(i + paso) % len(opciones)] if i >= 0 or paso > 0 else opciones[-1]


def sanear_jugador(j: dict) -> None:
    """Lleva a su rango los campos de la 2ª página que están fuera de él (un atributo borrado a 0 vuelve a 1).
    No agrega claves que el jugador no tenga y no toca lo que ya está en rango (0 en penales, resistencia,
    salario, cláusula y años = "automático"). La edad borrada vuelve a la mínima."""
    _sanear_edad(j)
    for clave, _etq, tipo, a, b in CAMPOS_JUGADOR_P2:
        if tipo != 'int' or clave not in j:
            continue
        try:
            num = float(j[clave] or 0)
        except (TypeError, ValueError):
            num = a
        if not (a <= num <= b):
            fijar_campo_int(j, clave, num, a, b)


EDAD_MINIMA = 15


def _sanear_edad(j: dict) -> None:
    if 'edad' in j and int(j.get('edad') or 0) < EDAD_MINIMA:
        j['edad'] = EDAD_MINIMA


def sanear_edades(db: dict) -> None:
    """Antes de escribir la base: ningún jugador (de club o libre) sale sin edad. Los DT no se tocan (0 = al azar)."""
    for lst in db.values():
        for item in lst if isinstance(lst, list) else []:
            if not isinstance(item, dict):
                continue
            for j in item['jugadores'] if 'jugadores' in item else [item]:
                if 'posicion' in j:
                    _sanear_edad(j)


def opciones_nacionalidad(db: dict) -> list:
    """Los 8 países y cualquier otra nacionalidad que ya esté en la base."""
    ops = [p['nombre'] for p in _paises.PAISES]
    vistas = set(ops)
    listas = [lst for k, lst in db.items() if isinstance(lst, list)]
    for lst in listas:
        for item in lst:
            jugadores = item.get('jugadores') if isinstance(item, dict) and 'jugadores' in item else [item]
            for j in jugadores or []:
                nac = str(j.get('nacionalidad', '') or '') if isinstance(j, dict) else ''
                if nac and nac not in vistas:
                    vistas.add(nac)
                    ops.append(nac)
    return ops


def siguiente_id(db: dict) -> int:
    """Máximo id de clubes y libres + 1 (los ids de la base no se repiten)."""
    ids = [0]
    for lst in db.values():
        if not isinstance(lst, list):
            continue
        for item in lst:
            if not isinstance(item, dict):
                continue
            for j in (item.get('jugadores') if 'jugadores' in item else [item]) or []:
                if isinstance(j, dict):
                    ids.append(int(j.get('id', 0) or 0))
    return max(ids) + 1


def nuevo_jugador_club(db: dict, liga_clave: str, idx_equipo: int) -> int:
    """Agrega un jugador (MED, 70, 27 años, nombre genérico del país) al club y devuelve su índice;
    -1 si la plantilla ya tiene PLANTILLA_MAXIMA. No toca el registro global de nombres."""
    from alpha_football import market
    from alpha_football.models import Jugador
    from alpha_football.nombres import nombre_unico
    from alpha_football.retiros import PAIS_POR_LIGA
    equipos = db.get(liga_clave) or []
    if not (0 <= idx_equipo < len(equipos)):
        return -1
    plantilla = equipos[idx_equipo].setdefault('jugadores', [])
    if len(plantilla) >= market.PLANTILLA_MAXIMA:
        return -1
    jid = siguiente_id(db)
    tipo, _div = _tipo_div(liga_clave)
    pais = PAIS_POR_LIGA.get(tipo, '')
    nombre, apellido = nombre_unico(pais, random.Random(jid), reservar=False)
    j = Jugador(nombre=nombre, apellido=apellido, posicion='MED', ataque=70, defensa=70, fisico=70,
                tecnica=70, mental=70, moral=70, id=jid, edad=27, nacionalidad=pais).to_dict()
    j['potencial'] = 70
    plantilla.append(j)
    return len(plantilla) - 1


def prestigio_de(calif) -> str:
    """Etiqueta del DT por calificación (mismo corte que entrenadores.prestigio)."""
    c = int(calif or 0)
    return "ALTO" if c >= 70 else "MEDIO" if c >= 50 else "BAJO"


def _dt_libre_de(club: dict) -> dict:
    """El DT que tiene hoy el club, con las claves de un DT libre."""
    nombre, estilo, calif = dt_efectivo(club)
    if not nombre:
        from alpha_football.entrenadores import nombre_generado
        nombre = nombre_generado(random.Random())
    dt = {'nombre': nombre, 'estilo': estilo, 'calif': calif,
          'nacionalidad': str(club.get('dt_nacionalidad', '') or ''), 'edad': int(club.get('dt_edad') or 0)}
    huella = edicion.valor({}, 'dts', club, 'huella')
    return {**dt, 'huella': huella} if huella else dt


def quitar_dt(db: dict, club: dict) -> bool:
    """El DT del club pasa a `_dts_libres` y el club queda sin DT (`dt_sin`); False si ya no tenía."""
    if club.get('dt_sin'):
        return False
    db.setdefault('_dts_libres', []).append(_dt_libre_de(club))
    for k in ('dt_nombre', 'dt_estilo', 'dt_calif', 'dt_nacionalidad', 'dt_edad'):
        club.pop(k, None)
    edicion.fijar({}, 'dts', club, 'huella', None)              # su pasado se va con él
    club['dt_sin'] = True
    return True


def asignar_dt(db: dict, club: dict, idx_libre: int) -> bool:
    """Trae el DT libre `idx_libre` al club; el que tenía (si tenía) pasa a libres."""
    libres = db.setdefault('_dts_libres', [])
    if not (0 <= idx_libre < len(libres)):
        return False
    saliente = None if club.get('dt_sin') else _dt_libre_de(club)
    nuevo = libres.pop(idx_libre)
    club['dt_nombre'] = str(nuevo.get('nombre', '') or '')
    club['dt_estilo'] = normalizar_estilo(nuevo.get('estilo'))
    club['estilo_dt'] = club['dt_estilo']                  # el estilo del club es el de su DT (como el dropdown)
    club['dt_calif'] = int(nuevo.get('calif') or 0)
    club['dt_nacionalidad'] = str(nuevo.get('nacionalidad', '') or '')
    club['dt_edad'] = int(nuevo.get('edad') or 0)
    edicion.fijar({}, 'dts', club, 'huella', nuevo.get('huella') or None)
    club.pop('dt_sin', None)
    if saliente:
        libres.append(saliente)
    return True


def rect_campo_p2(k: int) -> pygame.Rect:
    """Caja del campo k de la 2ª página del jugador: 7 filas por columna (la columna 2 empieza en x=880)."""
    col, fila = divmod(k, 7)
    return pygame.Rect(530 + col * 350 + 150, 168 + fila * 40 - 6, 150, 30)


def opciones_sel(clave: str, db: dict) -> list:
    return PERSONALIDADES if clave == 'personalidad' else opciones_nacionalidad(db)


def teclear_extra(campo, tecla: int, char: str, jugador, dt, k_edad: str = 'dt_edad') -> bool:
    """Teclas de los campos nuevos: 'p2:<clave>' (2ª página del jugador) y 'dtx:edad' (edad del DT).
    Devuelve True si la tecla se atendió; Enter se deja al manejador de siempre (cierra el campo)."""
    campo = str(campo or '')
    if tecla in (pygame.K_RETURN, pygame.K_KP_ENTER):
        return False
    if campo.startswith('p2:') and jugador is not None:
        spec = next((c for c in CAMPOS_JUGADOR_P2 if c[0] == campo[3:] and c[2] == 'int'), None)
        if spec is None:
            return False
        clave, maximo = spec[0], spec[4]
        actual = jugador.get(clave, 0)
        if tecla == pygame.K_BACKSPACE:
            fijar_campo_int(jugador, clave, borrar_digito(actual), 0, maximo)
        else:   # mientras se teclea se admite 0; sanear_jugador lleva al mínimo al salir del campo
            fijar_campo_int(jugador, clave, teclear_entero(actual, char, 0, maximo, len(str(maximo))), 0, maximo)
        return True
    if campo == 'dtx:edad' and dt is not None:
        actual = dt.get(k_edad, 0)
        dt[k_edad] = borrar_digito(actual) if tecla == pygame.K_BACKSPACE else teclear_entero(actual, char, 0, 99, 2)
        return True
    return False


def sanear_edad_dt(dt: dict, clave: str = 'dt_edad') -> None:
    """Edad del DT: 0 = una al azar; si no, entre 30 y 80."""
    e = int(dt.get(clave) or 0)
    dt[clave] = 0 if e == 0 else max(30, min(80, e))


def borrar_libre(db: dict, clave: str, idx: int) -> None:
    lista = db.get(clave) or []
    if 0 <= idx < len(lista):
        del lista[idx]


def cambiar_seccion(estado: dict, seccion: str) -> None:
    """Cambia de pestaña; solo Jugadores y DT tienen libres, y DT y Ligas no tienen clubes de copa."""
    if seccion == estado.get('edit_seccion') or seccion not in dict(SECCIONES):
        return
    estado['edit_seccion'] = seccion
    liga = str(estado.get('edit_liga_sel', 'premier'))
    estado.update(edit_en_plantilla=False, edit_buscar='', edit_lista_off=0)
    if ((liga == LIBRES and seccion not in ('entrenadores', 'jugadores')) or liga.startswith('copa:')
            or (liga in COPAS and seccion in ('entrenadores', 'ligas'))):
        estado['edit_liga_sel'] = 'premier'
    for k, v in (('edit_equipo_idx', 0), ('edit_jugador_idx', -1), ('edit_squad_offset', 0),
                 ('edit_teams_offset', 0), ('edit_input_activo', None), ('edit_dropdown_activo', None)):
        estado[k] = v


def _mensaje(estado: dict, texto: str) -> None:
    estado['edit_mensaje'] = texto
    estado['edit_mensaje_ticks'] = pygame.time.get_ticks()



# --- disco ------------------------------------------------------------------------------------

def escribir_json(ruta: str, db: dict) -> None:
    """Escribe en un temporal y renombra: un corte a mitad no deja la base rota."""
    tmp = ruta + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)


def rotar_copias(ruta: str) -> None:
    """ruta -> ruta.bak1 (la anterior pasa a .bak2, y a .bak3); la original queda en su sitio."""
    if not os.path.exists(ruta):
        return
    for i in range(COPIAS - 1, 0, -1):
        if os.path.exists(f"{ruta}.bak{i}"):
            os.replace(f"{ruta}.bak{i}", f"{ruta}.bak{i + 1}")
    shutil.copy2(ruta, f"{ruta}.bak1")


def guardar_base_datos(estado: dict) -> bool:
    """Guarda la base en el archivo local. Si la edición trae un problema nuevo no guarda (estado['edit_error']);
    lo que ya venía así en el archivo no bloquea."""
    try:
        estado['edit_error'] = ''
        db = estado.get('edited_db')
        if not db:
            return False
        sanear_edades(db)
        previos = estado.setdefault('edit_previos', set(validar(db)))
        nuevos = [p for p in validar(db) if p not in previos]
        if nuevos:
            estado['edit_error'] = nuevos[0] + (f" (y {len(nuevos) - 1} más)" if len(nuevos) > 1 else "")
            return False
        rotar_copias(RUTA_DB)
        escribir_json(RUTA_DB, db)
        estado['edit_guardado'] = foto(db)
        _paises._cache_overrides['mtime'] = None   # nombres de liga, copas y marcas nuevos
        return True
    except Exception as e:
        logger.error(f"Error al guardar base de datos editada: {e}")
        return False


def restaurar_base(estado: dict) -> dict:
    """Aparta la base editada a una copia .bak con fecha y recarga la original."""
    copia = ''
    if os.path.exists(RUTA_DB):
        try:
            copia = f"{RUTA_DB}.{time.strftime('%Y%m%d-%H%M%S')}.bak"
            os.replace(RUTA_DB, copia)
        except Exception as e:
            logger.error(f"No se pudo apartar la base editada: {e}")
            _mensaje(estado, "No se pudo hacer la copia: no se restauró nada.")
            return estado.get('edited_db')
    fabrica = base_de_fabrica()
    if fabrica:                                  # sin el archivo, el juego caería en las plantillas viejas del código
        try:
            with open(RUTA_DB, 'wb') as f:
                f.write(fabrica)
        except OSError as e:
            logger.error(f"No se pudo escribir la base de fábrica: {e}")
    estado.pop('edited_db', None)
    estado.pop('edit_previos', None)
    db = cargar_base_datos_inicial(estado)
    estado['edit_guardado'] = foto(db)
    estado.update(edit_equipo_idx=0, edit_jugador_idx=-1, edit_en_plantilla=False)
    _paises._cache_overrides['mtime'] = None
    _mensaje(estado, "Base restaurada." + (f" Copia: {copia}" if copia else ""))
    return db


# --- deshacer -----------------------------------------------------------------------------------

PASOS = 30


def foto(db: dict) -> bytes:
    return pickle.dumps(db, 5)


def anotar(estado: dict, campo=None) -> None:
    """Se llama tras atender un clic o una tecla: si la base cambió, guarda cómo estaba. Lo tecleado seguido en
    un mismo campo cuenta como un solo paso."""
    actual = foto(estado['edited_db'])
    previa = estado.get('edit_foto')
    if previa is not None and actual != previa:
        if not campo or campo != estado.get('edit_grupo'):
            hist = estado.setdefault('edit_hist', [])
            hist.append(previa)
            del hist[:-PASOS]
        estado['edit_grupo'] = campo
    estado['edit_foto'] = actual


def deshacer(estado: dict) -> bool:
    hist = estado.get('edit_hist')
    if not hist:
        return False
    estado['edit_foto'] = hist.pop()
    estado['edited_db'] = pickle.loads(estado['edit_foto'])
    estado.update(edit_grupo=None, edit_input_activo=None, edit_dropdown_activo=None)
    return True


def sin_guardar(estado: dict) -> bool:
    return 'edit_guardado' in estado and foto(estado['edited_db']) != estado['edit_guardado']


# --- validación ---------------------------------------------------------------------------------

MINIMO_PLANTILLA, MINIMO_ARQUEROS = 16, 2


def _repetidos(nombres: list, que: str) -> list:
    vistos, malos = set(), []
    for n in nombres:
        clave = str(n or '').strip().casefold()
        if not clave:
            malos.append(f"Hay {que} sin nombre.")
        elif clave in vistos:
            malos.append(f"Nombre repetido: {str(n).strip()}.")
        vistos.add(clave)
    return malos


def validar(db: dict) -> list:
    """Problemas de la base, en frases cortas (vacío = todo bien)."""
    malos, clubes = [], []
    for clave, _t in ligas_editor():
        for eq in db.get(clave) or []:
            nombre = str(eq.get('nombre', '') or '').strip()
            clubes.append(nombre)
            plantilla = eq.get('jugadores') or []
            if len(plantilla) < MINIMO_PLANTILLA:
                malos.append(f"{nombre}: menos de {MINIMO_PLANTILLA} jugadores.")
            if sum(j.get('posicion') == 'POR' for j in plantilla) < MINIMO_ARQUEROS:
                malos.append(f"{nombre}: necesita {MINIMO_ARQUEROS} arqueros.")
            dorsales = [int(j.get('dorsal') or 0) for j in plantilla if j.get('dorsal')]
            if len(dorsales) != len(set(dorsales)):
                malos.append(f"{nombre}: dorsal repetido.")
            if any(not 0 <= n <= 99 for n in dorsales):
                malos.append(f"{nombre}: dorsal fuera de 1 a 99.")
            if int(eq.get('balance', 0) or 0) < 0:
                malos.append(f"{nombre}: presupuesto negativo.")
            for j in plantilla:
                if not f"{j.get('nombre', '')}{j.get('apellido', '')}".strip():
                    malos.append(f"{nombre}: hay un jugador sin nombre.")
                if any(not 1 <= int(j.get(a, 50) or 0) <= 99 for a in ATRIBUTOS):
                    malos.append(f"{nombre}: {j.get('apellido', '')} tiene atributos fuera de 1 a 99.")
    malos += _repetidos(clubes, "un club")
    for j in db.get('_libres') or []:
        if not f"{j.get('nombre', '')}{j.get('apellido', '')}".strip():
            malos.append("Hay un jugador libre sin nombre.")
    if any(not str(x.get('nombre', '') or '').strip() for x in db.get('_dts_libres') or []):
        malos.append("Hay un DT libre sin nombre.")
    malos += _repetidos([nombre_de_liga(db, c) for c, _t in ligas_editor()], "una liga")
    malos += _repetidos([nombre_de_copa(db, c) for c in NOMBRES_COPA], "una copa")
    if db.get('_marcas'):
        from alpha_football.data.patrocinadores import MARCAS
        malos += _repetidos([db['_marcas'].get(m[0], m[0]) for m in MARCAS], "una marca")
    return malos + edicion.problemas(db)


# --- ligas, copas y marcas ----------------------------------------------------------------------

MAX_NOMBRE_COPA, MAX_NOMBRE_MARCA = 24, 26


def nombre_de_liga(db: dict, clave: str) -> str:
    """El nombre escrito en el editor o el del juego."""
    tipo, div = _tipo_div(clave)
    propio = ((db.get('_ligas') or {}).get(tipo) or {}).get('nombre_2a' if div == 2 else 'nombre')
    return propio if propio is not None else _paises.nombre_liga_defecto(tipo, div)


def nombre_de_copa(db: dict, tipo: str) -> str:
    propio = (db.get('_copas') or {}).get(tipo)
    return propio if propio is not None else _paises.COPAS_DEFECTO[tipo]


def fijar_nombre_copa(db: dict, tipo: str, nombre: str) -> None:
    db.setdefault('_copas', {})[tipo] = str(nombre or '')[:MAX_NOMBRE_COPA]


def nombre_de_marca(db: dict, original: str) -> str:
    propio = (db.get('_marcas') or {}).get(original)
    return propio if propio is not None else original


def fijar_nombre_marca(db: dict, original: str, nombre: str) -> None:
    """`original` es el nombre del catálogo, que sigue siendo la clave."""
    marcas = db.setdefault('_marcas', {})
    if nombre == original:
        marcas.pop(original, None)
    else:
        marcas[original] = str(nombre)[:MAX_NOMBRE_MARCA]


# --- colores del club ---------------------------------------------------------------------------

def hex_de(rgb) -> str:
    return '#%02X%02X%02X' % tuple(rgb)


def fijar_identidad(club: dict, clave: str, valor) -> bool:
    """Guarda un color ('#RRGGBB'), el diseño o el dorsal principal; False si el valor no sirve."""
    if clave in identidad.CAMPOS_COLOR:
        if identidad._rgb(valor) is None:
            return False
        valor = hex_de(identidad._rgb(valor))
    club.setdefault('identidad', {})[clave] = valor
    return True


# --- clubes (cada liga tiene siempre 12) --------------------------------------------------------

LINEAS_NUEVAS = ('POR',) * 3 + ('DEF',) * 7 + ('MED',) * 7 + ('DEL',) * 5


def plantilla_generada(db: dict, liga_clave: str, parecida: list, semilla: int) -> list:
    """22 jugadores de nivel parecido a `parecida` (la plantilla que se va)."""
    from alpha_football.desarrollo import calcular_potencial
    from alpha_football.models import Jugador
    from alpha_football.nombres import nombre_unico
    from alpha_football.retiros import PAIS_POR_LIGA
    medias = [int(j.get('overall') or 0) or overall_de(j) for j in parecida]
    media = sum(medias) // len(medias) if medias else 65
    pais = PAIS_POR_LIGA.get(_tipo_div(liga_clave)[0], '')
    rng = random.Random(semilla)
    jid, usados, salida = siguiente_id(db), set(), []
    for k, posicion in enumerate(LINEAS_NUEVAS):
        for intento in range(20):
            nombre, apellido = nombre_unico(pais, rng, reservar=False)
            if (nombre, apellido) not in usados:
                break
        usados.add((nombre, apellido))
        ovr, edad = max(40, min(95, media + rng.randint(-4, 4))), rng.randint(18, 33)
        j = Jugador(nombre=nombre, apellido=apellido, posicion=posicion, ataque=ovr, defensa=ovr, fisico=ovr,
                    tecnica=ovr, mental=ovr, moral=70, id=jid + k, edad=edad, nacionalidad=pais).to_dict()
        j['potencial'] = calcular_potencial(ovr, edad, random.Random(jid + k))
        salida.append(j)
    return salida


def reemplazar_club(db: dict, liga_clave: str, idx: int, nombre: str, heredar: bool) -> str:
    """Un club nuevo ocupa el sitio del `idx`. Con `heredar` se queda su plantilla; si no, esa pasa a «Otros»
    y el nuevo arranca con 22 generados. Devuelve el motivo si no se puede ('' = hecho)."""
    lista = db.get(liga_clave) or []
    nombre = str(nombre or '').strip()
    if liga_clave not in dict(ligas_editor()) or not 0 <= idx < len(lista):
        return "Elige primero un club de una liga."
    if not nombre:
        return "Al club nuevo le falta el nombre."
    if any(str(e.get('nombre', '')).strip().casefold() == nombre.casefold()
           for c, _t in ligas_editor() for e in db.get(c) or []):
        return "Ya hay un club con ese nombre."
    viejo = lista[idx]
    nuevo = {k: viejo[k] for k in ('ciudad', 'estrellas', 'estilo_dt', 'balance', 'division') if k in viejo}
    nuevo['nombre'] = nombre
    if heredar:
        nuevo['jugadores'] = viejo.get('jugadores') or []
        for j in nuevo['jugadores']:
            j.pop('dorsal_club', None)
    else:
        nuevo['jugadores'] = plantilla_generada(db, liga_clave, viejo.get('jugadores') or [], siguiente_id(db))
        db.setdefault('_otros', []).extend(viejo.get('jugadores') or [])
    lista[idx] = nuevo
    return ''


def subir_de_2a(db: dict, liga_clave: str, idx: int, idx_2a: int) -> bool:
    """Trae el club `idx_2a` de la 2ª al sitio del `idx` de 1ª; el de 1ª ocupa su puesto en la 2ª."""
    tipo, div = _tipo_div(liga_clave)
    if div != 1 or not _paises.tiene_2a(tipo):
        return False
    primera, segunda = db.get(liga_clave) or [], db.get(_paises.clave_db(tipo, 2)) or []
    if not (0 <= idx < len(primera) and 0 <= idx_2a < len(segunda)):
        return False
    primera[idx], segunda[idx_2a] = segunda[idx_2a], primera[idx]
    primera[idx]['division'], segunda[idx_2a]['division'] = 1, 2
    return True


def borrar_jugador(club: dict, idx: int) -> str:
    """Quita un jugador del club sin dejarlo por debajo del mínimo; devuelve el motivo si no se puede."""
    plantilla = club.get('jugadores') or []
    if not 0 <= idx < len(plantilla):
        return "Elige un jugador."
    if len(plantilla) <= MINIMO_PLANTILLA:
        return f"Un club no puede quedar con menos de {MINIMO_PLANTILLA} jugadores."
    if plantilla[idx].get('posicion') == 'POR' and sum(j.get('posicion') == 'POR' for j in plantilla) <= MINIMO_ARQUEROS:
        return f"Un club no puede quedar con menos de {MINIMO_ARQUEROS} arqueros."
    del plantilla[idx]
    return ''
