"""
Alpha Football v0.4 — Guardado y carga en JSON.

Responsabilidad única: persistir y reconstruir el `EstadoJuego` definido en
`alpha_football.models`. No contiene lógica de juego; solo (de)serialización
resiliente sobre disco.

Garantías de resiliencia:
- Escritura ATÓMICA: se escribe a un archivo temporal y luego se reemplaza, para
  que un corte a mitad de guardado nunca corrompa la partida válida anterior.
- BACKUP automático (`.bak`) del guardado previo antes de sobrescribir.
- COPIAS por casilla: al cambiar el día de juego se guardan los tres anteriores (`.copia1`, la más nueva, a
  `.copia3`). Una partida dañada nunca pisa a una sana: se aparta como `.danada`.
- Carga TOLERANTE: si el archivo principal está corrupto, se usa la copia (o el backup) más nueva que esté
  sana y queda un aviso (`tomar_aviso`). Errores no recuperables (no existe ninguna partida) se propagan.
- Metadata de esquema (`SCHEMA_VERSION`) para futuras migraciones.

Distinguimos errores recuperables (archivo corrupto -> usar backup) de los no
recuperables (no hay ninguna partida que cargar -> propagar al llamador).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
import shutil
from datetime import datetime, timezone
from typing import Any, Optional

from alpha_football.models import SCHEMA_VERSION, EstadoJuego

logger = logging.getLogger(__name__)

# Nombre de archivo de guardado por defecto. La UI puede pasar otra ruta para
# soportar múltiples slots de partida.
RUTA_GUARDADO_DEFECTO = "alpha_football_save.json"

# Carpeta y cantidad de slots de la persistencia multislot (Fase 2).
CARPETA_SLOTS = "saves"
TOTAL_SLOTS = 5

# Clave de metadata dentro del JSON. El estado del juego vive bajo "estado".
_CLAVE_VERSION = "schema_version"
_CLAVE_ESTADO = "estado"
# Integridad del guardado (Fase 2): firma y checksum para detectar corrupción/manipulación.
_MAGIC = "ALPHAFB"
_CLAVE_MAGIC = "magic"
_CLAVE_CHECKSUM = "checksum"
_CLAVE_META = "meta"  # cabecera de visualización del slot (no entra en el checksum)


def campos_divisiones(estado: dict) -> dict:
    """v2.3.5: campos de 1ª/2ª división del estado en vivo, listos para EstadoJuego.from_dict.
    Lo usan los 3 puntos de guardado (salir, slots, fin de temporada)."""
    liga = estado.get('liga')
    try:    # v0.4.21.0: la bolsa de agentes libres viaja en datos_carrera['libres']
        from alpha_football.negociacion import guardar_libres
        guardar_libres(estado)
    except Exception as e_lib:
        logger.error(f"No se pudo guardar la bolsa de agentes libres: {e_lib}")
    try:    # v0.5.0: las ofertas recibidas viajan en datos_carrera['ofertas_recibidas']
        from alpha_football.negociacion import guardar_ofertas
        guardar_ofertas(estado)
    except Exception as e_of:
        logger.error(f"No se pudieron guardar las ofertas recibidas: {e_of}")
    try:    # el club «Otros» (lo que le quede) viaja en datos_carrera['otros']
        from alpha_football.data import otros
        otros.guardar(estado)
    except Exception as e_ot:
        logger.error(f"No se pudo guardar el club «Otros»: {e_ot}")
    return {
        "liga_usuario_division": int(getattr(liga, 'division', estado.get('liga_usuario_division', 1)) or 1),
        "segunda_division": {t: l.to_dict() for t, l in (estado.get('segunda_division') or {}).items() if l},
        "primera_division": {t: l.to_dict() for t, l in (estado.get('primera_division') or {}).items() if l},
        # v2.3.6: clasificación real a copas + Balón de Oro
        "datos_carrera": dict(estado.get('datos_carrera') or {}),
    }


def _checksum(estado_dict: dict) -> str:
    """SHA-256 del bloque de estado (orden estable) para validar integridad."""
    serial = json.dumps(estado_dict, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(serial.encode("utf-8")).hexdigest()


class ErrorGuardado(Exception):
    """Error no recuperable al guardar/cargar la partida (sin fallback posible)."""


def _ruta_temporal(ruta: str) -> str:
    return f"{ruta}.tmp"


def _ruta_backup(ruta: str) -> str:
    return f"{ruta}.bak"


# --- Copias -------------------------------------------------------------------

TOTAL_COPIAS = 3
_sanos: dict = {}       # ruta -> (tamaño, mtime) de lo que ya se sabe sano: no se vuelve a leer entero
_aviso = ''             # lo que hay que decirle al jugador sobre la última carga


def tomar_aviso() -> str:
    """El aviso pendiente de la última carga ('' si no hay) y lo olvida."""
    global _aviso
    texto, _aviso = _aviso, ''
    return texto


def _ruta_copia(ruta: str, n: int) -> str:
    return f"{ruta}.copia{n}"


def _firma(ruta: str) -> tuple:
    info = os.stat(ruta)
    return info.st_size, info.st_mtime_ns


def _leer_contenido(ruta: str) -> dict:
    """El JSON del guardado con la firma y el checksum comprobados (ValueError si está dañado)."""
    with open(ruta, "r", encoding="utf-8") as archivo:
        contenido: dict[str, Any] = json.load(archivo)

    if not isinstance(contenido, dict) or not isinstance(contenido.get(_CLAVE_ESTADO), dict):
        raise ValueError(f"Formato de guardado inválido en '{ruta}'")

    # Los saves viejos no traen firma ni checksum: se cargan igual.
    magic = contenido.get(_CLAVE_MAGIC)
    if magic is not None and magic != _MAGIC:
        raise ValueError(f"Firma inválida en '{ruta}' (esperado '{_MAGIC}', vino '{magic}')")
    esperado = contenido.get(_CLAVE_CHECKSUM)
    if esperado is not None and _checksum(contenido[_CLAVE_ESTADO]) != esperado:
        raise ValueError(f"Checksum no coincide en '{ruta}': el guardado pudo corromperse o alterarse")
    return contenido


def _sana(ruta: str) -> bool:
    try:
        firma = _firma(ruta)
        if _sanos.get(ruta) == firma:
            return True
        _leer_contenido(ruta)
        _sanos[ruta] = firma
        return True
    except (OSError, ValueError, RecursionError):
        return False


def _copiar(origen: str, destino: str) -> None:
    """Copia atómica que conserva la fecha del archivo."""
    tmp = _ruta_temporal(destino)
    shutil.copy2(origen, tmp)
    os.replace(tmp, destino)


def _meta_de(ruta: str) -> dict:
    meta = _cabecera_rapida(ruta)
    if meta is None:
        try:
            meta = _leer_contenido(ruta).get(_CLAVE_META)
        except (OSError, ValueError):
            meta = None
    return meta if isinstance(meta, dict) else {}


def _rotar(ruta: str) -> None:
    """La partida actual (sana) pasa a ser la copia 1; las demás bajan un puesto."""
    try:
        for n in range(TOTAL_COPIAS - 1, 0, -1):
            if os.path.exists(_ruta_copia(ruta, n)):
                os.replace(_ruta_copia(ruta, n), _ruta_copia(ruta, n + 1))
        _copiar(ruta, _ruta_copia(ruta, 1))
    except OSError as error:
        logger.warning("No se pudo rotar las copias de '%s': %s", ruta, error)


def _respaldos(ruta: str) -> list:
    """El .bak y las copias que existen, de la más nueva a la más vieja."""
    rutas = [r for r in [_ruta_backup(ruta)] + [_ruta_copia(ruta, n) for n in range(1, TOTAL_COPIAS + 1)]
             if os.path.exists(r)]

    def fecha(r):
        try:
            return datetime.fromisoformat(_meta_de(r)["fecha_guardado"]).timestamp()
        except (KeyError, TypeError, ValueError):
            return os.path.getmtime(r)
    return sorted(rutas, key=fecha, reverse=True)


def guardar_partida(estado: EstadoJuego, ruta: str = RUTA_GUARDADO_DEFECTO,
                    meta: Optional[dict] = None) -> None:
    """
    Guarda el estado completo en `ruta` de forma atómica y con backup.

    Pasos (cada uno protege contra una forma de corrupción):
      1. Serializar a dict y volcar a JSON en un archivo temporal.
      2. Si el actual está sano: rotar las copias (si cambió el día) y pasarlo a `.bak`.
         Si está dañado, se aparta como `.danada` sin tocar `.bak` ni las copias.
      3. Reemplazar atómicamente el archivo final por el temporal.

    Lanza ErrorGuardado solo ante fallos no recuperables (p.ej. directorio sin
    permisos). Una serialización inválida es un bug de datos: se propaga rápido.
    """
    # La serialización no debe fallar si el contrato se respeta; si falla, es un
    # error no recuperable (datos inconsistentes) y debe propagarse, no silenciarse.
    try:
        estado_dict = estado.to_dict()
        contenido = {
            _CLAVE_MAGIC: _MAGIC,
            _CLAVE_VERSION: SCHEMA_VERSION,
            _CLAVE_CHECKSUM: _checksum(estado_dict),
            _CLAVE_ESTADO: estado_dict,
        }
        if meta:
            reloj = (estado_dict.get("datos_carrera") or {}).get("calendario") or {}
            meta = {**meta, "dia": reloj.get("dia") or f"T{meta.get('temporada')}J{meta.get('jornada')}"}
            contenido[_CLAVE_META] = meta
        texto_json = json.dumps(contenido, ensure_ascii=False, indent=2)
    except (TypeError, ValueError) as error:
        logger.error("No se pudo serializar el estado del juego: %s", error, exc_info=True)
        raise ErrorGuardado(f"Estado no serializable: {error}") from error

    ruta_tmp = _ruta_temporal(ruta)
    try:
        # Paso 1: escribir el temporal completo antes de tocar el archivo bueno.
        with open(ruta_tmp, "w", encoding="utf-8") as archivo:
            archivo.write(texto_json)
            archivo.flush()
            os.fsync(archivo.fileno())  # forzamos a disco para que el reemplazo sea seguro

        # Paso 2: respaldar el guardado anterior (recuperable: si no se puede,
        # seguimos; el reemplazo atómico de abajo es la garantía principal).
        if os.path.exists(ruta):
            try:
                if _sana(ruta):
                    if meta and _meta_de(ruta).get("dia") != meta["dia"]:
                        _rotar(ruta)
                    os.replace(ruta, _ruta_backup(ruta))
                else:
                    os.replace(ruta, ruta + ".danada")
            except OSError as error:
                logger.warning("No se pudo crear backup de '%s': %s", ruta, error)

        # Paso 3: reemplazo atómico del archivo final.
        os.replace(ruta_tmp, ruta)
        _sanos[ruta] = _firma(ruta)
        logger.info("Partida guardada en '%s' (esquema v%s)", ruta, SCHEMA_VERSION)

    except OSError as error:
        # Error no recuperable de E/S: limpiamos el temporal y propagamos.
        logger.error("Fallo de E/S al guardar en '%s': %s", ruta, error, exc_info=True)
        _eliminar_silencioso(ruta_tmp)
        raise ErrorGuardado(f"No se pudo guardar en '{ruta}': {error}") from error


def cargar_partida(ruta: str = RUTA_GUARDADO_DEFECTO) -> EstadoJuego:
    """
    Carga el estado desde `ruta`. Si está dañado o falta, usa el respaldo (.bak o copia) más nuevo que esté
    sano y lo deja dicho en `tomar_aviso()`. Si no hay ninguno, lanza ErrorGuardado.
    """
    global _aviso
    _aviso = ''
    if os.path.exists(ruta):
        try:
            return _leer_estado(ruta)
        except Exception as error:      # un JSON sano con datos rotos también es una partida dañada
            logger.warning("Guardado principal '%s' ilegible: %s", ruta, error)

    for respaldo in _respaldos(ruta):
        try:
            estado = _leer_estado(respaldo)
        except Exception as error:
            logger.error("Respaldo '%s' también ilegible: %s", respaldo, error)
            continue
        dia = _meta_de(respaldo).get("dia")
        _aviso = ("La partida estaba dañada: cargamos la copia sana más nueva"
                  + (f" (del {dia})" if dia else "") + ". Respira.")
        logger.info("Partida recuperada desde '%s'", respaldo)
        return estado

    raise ErrorGuardado(f"No existe una partida válida en '{ruta}' ni en sus copias")


def existe_partida(ruta: str = RUTA_GUARDADO_DEFECTO) -> bool:
    """True si hay un guardado principal o algún respaldo para cargar."""
    return os.path.exists(ruta) or bool(_respaldos(ruta))


def _leer_estado(ruta: str) -> EstadoJuego:
    """Lee y reconstruye un EstadoJuego desde un archivo concreto (ValueError si está dañado)."""
    contenido = _leer_contenido(ruta)
    version = contenido.get(_CLAVE_VERSION)
    if version != SCHEMA_VERSION:
        # No bloqueamos por versión distinta: el modelo reconstruye de forma tolerante.
        logger.warning("Guardado '%s' tiene esquema v%s; el actual es v%s. Cargando tolerante.",
                       ruta, version, SCHEMA_VERSION)
    try:
        from alpha_football.data import renombrados
        if renombrados.hay_viejos(Path(ruta).read_bytes()):
            contenido[_CLAVE_ESTADO] = renombrados.al_dia(contenido[_CLAVE_ESTADO])
    except Exception as error:
        logger.error("No se pudieron poner los nombres nuevos de los clubes: %s", error)
    try:
        from alpha_football.posiciones import poner_reales
        n = poner_reales(contenido[_CLAVE_ESTADO])
        if n:
            logger.info("Partida '%s': %d jugadores pasan a su puesto real", ruta, n)
    except Exception as error:      # si algo falla, la partida se carga tal como estaba
        logger.error("No se pudieron poner los puestos reales: %s", error)
    return EstadoJuego.from_dict(contenido[_CLAVE_ESTADO])


def _eliminar_silencioso(ruta: str) -> None:
    """Borra un archivo si existe, sin romper el flujo si el borrado falla."""
    try:
        if os.path.exists(ruta):
            os.remove(ruta)
    except OSError as error:
        logger.warning("No se pudo eliminar el archivo temporal '%s': %s", ruta, error)


# --- Persistencia multislot (Fase 2) ------------------------------------------
# La UI elige el slot (1..TOTAL_SLOTS); aquí solo se gestiona el almacenamiento.

def ruta_slot(n: int, carpeta: str = CARPETA_SLOTS) -> str:
    """Ruta del archivo de un slot: <carpeta>/slot_<n>.json."""
    return os.path.join(carpeta, f"slot_{int(n)}.json")


def _ultimo_resultado(liga, equipo) -> str:
    """'Ganaste 2-1 a Fulano' con tu último partido de liga ('' si aún no hay)."""
    if not liga or not equipo:
        return ""
    jugados = [p for p in getattr(liga, "calendario", []) or []
               if p.jugado and equipo.id in (p.local_id, p.visitante_id)]
    if not jugados:
        return ""
    p = max(jugados, key=lambda x: x.jornada)
    local = p.local_id == equipo.id
    gf, gc = (p.goles_local, p.goles_visitante) if local else (p.goles_visitante, p.goles_local)
    otro = p.visitante_id if local else p.local_id
    rival = next((e.nombre for e in liga.equipos if e.id == otro), "el rival")
    como = "Ganaste" if gf > gc else "Perdiste" if gf < gc else "Empataste"
    return f"{como} {gf}-{gc} {'con' if gf <= gc else 'a'} {rival}"


def _construir_meta(estado: EstadoJuego, nombre_partida: str) -> dict:
    """Cabecera de visualización del slot (no entra en el checksum del estado)."""
    equipo = estado.equipo_usuario()
    liga = estado.liga_por_id(estado.liga_usuario_id) if estado.liga_usuario_id else None
    meta = {
        "nombre_partida": str(nombre_partida or "Partida sin nombre"),
        "fecha_guardado": datetime.now(timezone.utc).isoformat(),
        "equipo_nombre": getattr(equipo, "nombre", "—") if equipo else "—",
        "temporada": int(getattr(estado, "temporada", 1)),
        "jornada": int(getattr(liga, "jornada_actual", 1)) if liga else 1,
        "presupuesto": int(getattr(equipo, "balance", 0)) if equipo else 0,
        # v0.8.7.2: nombre del DT (con fallback "—" para saves viejos sin este campo)
        "dt_nombre": str(getattr(estado, "dt_nombre", "") or "—"),
    }
    ultimo = _ultimo_resultado(liga, equipo)
    if ultimo:
        meta["ultimo_resultado"] = ultimo
    if getattr(equipo, "identidad", None):      # colores puestos en el editor, para la insignia del slot
        meta["identidad"] = equipo.identidad
    return meta


def guardar_en_slot(estado: EstadoJuego, n: int, nombre_partida: str,
                    carpeta: str = CARPETA_SLOTS) -> None:
    """Guarda el estado en el slot n con su cabecera de visualización (atómico + checksum)."""
    os.makedirs(carpeta, exist_ok=True)
    meta = _construir_meta(estado, nombre_partida)
    guardar_partida(estado, ruta_slot(n, carpeta), meta=meta)


def cargar_slot(n: int, carpeta: str = CARPETA_SLOTS) -> EstadoJuego:
    """Carga el estado de un slot (con la misma cascada de fallback al .bak)."""
    return cargar_partida(ruta_slot(n, carpeta))


def leer_cabecera_slot(n: int, carpeta: str = CARPETA_SLOTS) -> Optional[dict]:
    """
    Lee SOLO la cabecera (meta) de un slot para listarlo en la UI sin reconstruir todo
    el estado. Devuelve None si el slot está libre o ilegible.
    """
    ruta = ruta_slot(n, carpeta)
    try:
        if not os.path.exists(ruta):
            raise FileNotFoundError(ruta)
        with open(ruta, "r", encoding="utf-8") as archivo:
            contenido = json.load(archivo)
        if not isinstance(contenido, dict):
            return None
        meta = contenido.get(_CLAVE_META) or {}
        meta.setdefault("nombre_partida", "Partida")
        return meta
    except (OSError, ValueError) as error:
        if not isinstance(error, FileNotFoundError):
            logger.warning("No se pudo leer la cabecera del slot %s: %s", n, error)
    # Dañada o perdida: se enseña la del respaldo, para que la casilla no parezca libre.
    for respaldo in _respaldos(ruta):
        if _sana(respaldo):
            return {"nombre_partida": "Partida", **_meta_de(respaldo), "danada": True}
    return None


def listar_slots(carpeta: str = CARPETA_SLOTS, total: int = TOTAL_SLOTS) -> list:
    """
    Devuelve una lista de longitud `total`; cada elemento es la cabecera del slot
    (dict) o None si está libre. Pensado para pintar el menú Cargar/Guardar.
    """
    return [leer_cabecera_slot(n, carpeta) for n in range(1, total + 1)]


def _cabecera_rapida(ruta: str) -> Optional[dict]:
    """La cabecera va al final del archivo: se lee sola, sin recorrer los megas de la partida."""
    try:
        with open(ruta, "rb") as archivo:
            archivo.seek(0, os.SEEK_END)
            archivo.seek(max(0, archivo.tell() - 8192))
            cola = archivo.read()
        inicio = cola.rfind(f'\n  "{_CLAVE_META}": {{'.encode())
        return json.loads(b"{" + cola[inicio:])[_CLAVE_META] if inicio >= 0 else None
    except (OSError, ValueError, KeyError):
        return None


def partidas_recientes(carpeta: Optional[str] = None, total: int = TOTAL_SLOTS) -> list:
    """Cabeceras de los slots ocupados, cada una con su 'slot', de la guardada más hace poco a la más vieja."""
    carpeta = CARPETA_SLOTS if carpeta is None else carpeta
    partidas = []
    for n in range(1, total + 1):
        ruta = ruta_slot(n, carpeta)
        try:
            fecha = os.path.getmtime(ruta)
        except OSError:
            continue
        cabecera = _cabecera_rapida(ruta) or leer_cabecera_slot(n, carpeta)     # las viejas no la llevan al final
        if cabecera is None:
            continue
        try:
            fecha = datetime.fromisoformat(cabecera["fecha_guardado"]).timestamp()
        except (KeyError, TypeError, ValueError):
            pass                       # sin fecha guardada vale la del archivo
        partidas.append((fecha, {**cabecera, "slot": n}))
    return [c for _f, c in sorted(partidas, key=lambda p: p[0], reverse=True)]


def copias(casilla: int, carpeta: Optional[str] = None) -> list:
    """Las copias de la casilla, de la 1 (la más nueva) a la 3: cabecera más 'n', 'ruta' y 'sana'."""
    ruta = ruta_slot(casilla, CARPETA_SLOTS if carpeta is None else carpeta)
    return [{**_meta_de(r), "n": n, "ruta": r, "sana": _sana(r)}
            for n in range(1, TOTAL_COPIAS + 1) for r in [_ruta_copia(ruta, n)] if os.path.exists(r)]


def restaurar(casilla: int, n: int, carpeta: Optional[str] = None) -> bool:
    """
    Pone la copia n como partida de la casilla. Lo que había (si está sano) queda en `.bak`; las copias no
    se tocan. False si la copia no existe o está dañada.
    """
    ruta = ruta_slot(casilla, CARPETA_SLOTS if carpeta is None else carpeta)
    copia = _ruta_copia(ruta, int(n))
    if not (os.path.exists(copia) and _sana(copia)):
        return False
    try:
        if os.path.exists(ruta):
            if _sana(ruta):
                _copiar(ruta, _ruta_backup(ruta))
            else:
                os.replace(ruta, ruta + ".danada")
        _copiar(copia, ruta)
        return True
    except OSError as error:
        logger.error("No se pudo restaurar la copia %s de la casilla %s: %s", n, casilla, error)
        return False


def eliminar_slot(n: int, carpeta: str = CARPETA_SLOTS) -> None:
    """
    Elimina físicamente los archivos correspondientes al slot n y su backup (.bak).
    Funciona de forma resiliente y fail-soft.
    """
    try:
        ruta = ruta_slot(n, carpeta)
        ruta_bak = _ruta_backup(ruta)
        
        # Eliminar de forma segura
        _eliminar_silencioso(ruta)
        _eliminar_silencioso(ruta_bak)
        _eliminar_silencioso(ruta + ".danada")
        for k in range(1, TOTAL_COPIAS + 1):
            _eliminar_silencioso(_ruta_copia(ruta, k))
        logger.info(f"Slot de guardado {n} y su backup eliminados de forma física.")
    except Exception as e:
        logger.error(f"Error al eliminar slot {n} de la carpeta {carpeta}: {e}")

