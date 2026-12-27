# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Rutas del juego instalado.

Desde el código no cambia nada: recursos y datos viven en la carpeta del proyecto. Congelado con
PyInstaller (`sys.frozen`), los recursos vienen dentro del ejecutable (solo lectura) y los datos del
jugador van a una carpeta suya, que `preparar()` deja como directorio de trabajo: así las rutas
relativas ('saves', la base editada…) caen ahí.
"""
from __future__ import annotations

import gzip
import hashlib
import logging
import os
import re
import shutil
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

NOMBRE = 'AlphaFootball'
# Archivos que vienen con el juego y que el jugador puede modificar: se copian solo la primera vez
SEMILLAS = ('alpha_football_edited_db.json', 'musica.txt')
_MARCA_SEMBRADO = '.sembrado'
_MARCA_TECHO = '.techo_neymar'
BASE_EDITADA = SEMILLAS[0]
# md5 (sin \r) de las bases que salieron con versiones anteriores: quien tenga una de estas no la ha editado
BASES_ANTERIORES = {'8257baa031e1465b3023df4a3e5b111b', 'a86703aec68e93bdfa441eeae8d97f68',
                    'c893711b66063af7d515f1c4a039f5d4', '97b56c14fce1fb4050f287904fb3ab90',
                    '6c7e757f412ab9a72f2a75ba092285a4', '66269145cacaf12d6093fecc5116383d',
                    'ccf1e7ff4ff0938480951d7e0c9438f5', 'def158dd9a4a7ef5c576828fedb85947',
                    '49dda6f225ca56ed9a081aa5f1b3431a', '191caad47c8ed1128ddad8ecced09989'}
# md5 (sin \r) de la lista de enlaces que traían las versiones hasta la 0.6.0.3: la cambian las canciones del juego
LISTA_ANTERIOR = '4c58f39b71121cf00076b4d8fafb6397'


def congelado() -> bool:
    """True cuando corre el ejecutable: `sys.executable` es el juego, no un Python (nada de pip)."""
    return bool(getattr(sys, 'frozen', False))


def raiz_juego() -> Path:
    """Carpeta de los archivos que vienen con el juego (VERSION, assets, icono…)."""
    if congelado():
        return Path(getattr(sys, '_MEIPASS', None) or os.path.dirname(sys.executable))
    return Path(__file__).resolve().parent.parent


def carpeta_datos() -> Path:
    """Carpeta escribible con los datos del jugador."""
    if not congelado():
        return raiz_juego()
    casa = Path(os.path.expanduser('~'))
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA') or casa / 'AppData' / 'Local')
    elif sys.platform == 'darwin':
        base = casa / 'Library' / 'Application Support'
    else:
        xdg = os.environ.get('XDG_DATA_HOME', '')
        base = Path(xdg) if os.path.isabs(xdg) else casa / '.local' / 'share'
    return base / NOMBRE


def _sembrar(destino: Path) -> None:
    """Copia la base editada y musica.txt la primera vez. La marca evita que reaparezcan si el
    jugador las borra (p. ej. «restaurar base» en el editor)."""
    marca = destino / _MARCA_SEMBRADO
    if marca.exists():
        return
    completo = True
    for nombre in SEMILLAS:
        origen, final = raiz_juego() / nombre, destino / nombre
        try:
            if origen.exists() and not final.exists():
                temporal = destino / (nombre + '.tmp')
                shutil.copyfile(origen, temporal)
                os.replace(temporal, final)          # una copia a medias nunca queda como buena
        except OSError as e:
            completo = False
            logger.error(f"rutas: no se pudo copiar {nombre}: {e}")
    if completo:
        marca.write_text('1\n', encoding='utf-8')


def _restaurar_librerias() -> None:
    """PyInstaller antepone sus librerías en LD_LIBRARY_PATH; los programas del sistema que abre el
    juego (yt-dlp, ffmpeg, xdg-open) necesitan el valor original."""
    if sys.platform in ('win32', 'darwin'):
        return
    original = os.environ.pop('LD_LIBRARY_PATH_ORIG', None)
    if original is not None:
        os.environ['LD_LIBRARY_PATH'] = original
    else:
        os.environ.pop('LD_LIBRARY_PATH', None)


def _buscar_programas_mac() -> None:
    """Una app abierta desde el Finder no ve lo instalado con Homebrew (yt-dlp, ffmpeg)."""
    if sys.platform != 'darwin':
        return
    partes = os.environ.get('PATH', '').split(os.pathsep)
    partes += [c for c in ('/opt/homebrew/bin', '/usr/local/bin') if c not in partes]
    os.environ['PATH'] = os.pathsep.join(p for p in partes if p)


def _buscar_certificados() -> None:
    """Un binario compilado en una distribución busca los certificados HTTPS donde esa los guarda; si
    aquí no están, se apunta a los del sistema (si no, no se podría consultar la versión nueva)."""
    if sys.platform not in ('linux', 'darwin'):
        return
    import ssl
    previstos = ssl.get_default_verify_paths()
    if previstos.cafile or previstos.capath:
        return
    for archivo in ('/etc/pki/tls/certs/ca-bundle.crt', '/etc/ssl/certs/ca-certificates.crt', '/etc/ssl/cert.pem'):
        if os.path.isfile(archivo):
            os.environ['SSL_CERT_FILE'] = archivo
            return


def renovar_base(carpeta: Path) -> bool:
    """El actualizador nunca pisa la base editada; si sigue siendo la de una versión anterior, sin cambios del jugador,
    se cambia por la de esta versión (data/base_de_fabrica.json.gz) y la vieja queda como .anterior.bak."""
    final = Path(carpeta) / BASE_EDITADA
    try:
        if not final.exists():
            return False
        if hashlib.md5(final.read_bytes().replace(b'\r', b'')).hexdigest() not in BASES_ANTERIORES:
            return False
        nueva = gzip.decompress((raiz_juego() / 'alpha_football' / 'data' / 'base_de_fabrica.json.gz').read_bytes())
        shutil.copyfile(final, final.with_name(BASE_EDITADA + '.anterior.bak'))
        temporal = final.with_name(BASE_EDITADA + '.tmp')
        temporal.write_bytes(nueva)
        os.replace(temporal, final)
        return True
    except (OSError, EOFError) as e:
        logger.error(f"rutas: no se pudo renovar la base: {e}")
        return False


def renovar_lista(carpeta: Path) -> bool:
    """Cambia musica.txt por la de esta versión si sigue siendo la que traía el juego. Las canciones ya bajadas se quedan."""
    final = Path(carpeta) / 'musica.txt'
    try:
        if not final.exists() or hashlib.md5(final.read_bytes().replace(b'\r', b'')).hexdigest() != LISTA_ANTERIOR:
            return False
        temporal = final.with_name('musica.txt.tmp')
        shutil.copyfile(raiz_juego() / 'musica.txt', temporal)
        os.replace(temporal, final)
        return True
    except OSError as e:
        logger.error(f"rutas: no se pudo renovar musica.txt: {e}")
        return False


def renombrar_clubes(carpeta: Path) -> bool:
    """Una base con cambios del jugador no se reemplaza, pero sus clubes toman el nombre de esta versión."""
    from alpha_football.data import renombrados
    final = Path(carpeta) / BASE_EDITADA
    try:
        crudo = final.read_bytes() if final.exists() else b''
        if not renombrados.hay_viejos(crudo):
            return False
        temporal = final.with_name(BASE_EDITADA + '.tmp')
        temporal.write_bytes(renombrados.texto(crudo.decode('utf-8')).encode('utf-8'))
        os.replace(temporal, final)
        return True
    except (OSError, ValueError) as e:
        logger.error(f"rutas: no se pudieron renombrar los clubes de la base: {e}")
        return False


def subir_techo_neymar(carpeta: Path) -> bool:
    """Una sola vez: la base con cambios del jugador traía a Neymar con techo 85. La marca respeta lo que se edite después."""
    final, marca = Path(carpeta) / BASE_EDITADA, Path(carpeta) / _MARCA_TECHO
    try:
        if marca.exists() or not final.exists():
            return False
        crudo = final.read_bytes()
        nuevo = re.sub(rb'("nombre": "Neymar",\s*"apellido": "Duro-en-fiesta"[^{}]*?"potencial": )8[56]\b', rb'\g<1>92', crudo, count=1)
        if nuevo != crudo:
            temporal = final.with_name(BASE_EDITADA + '.tmp')
            temporal.write_bytes(nuevo)
            os.replace(temporal, final)
        marca.write_text('1\n', encoding='utf-8')
        return nuevo != crudo
    except OSError as e:
        logger.error(f"rutas: no se pudo subir el techo de Neymar: {e}")
        return False


def preparar() -> None:
    """Llamar al arrancar, antes de leer o escribir datos."""
    if not congelado():
        renovar_base(raiz_juego())
        renombrar_clubes(raiz_juego())
        subir_techo_neymar(raiz_juego())
        return
    _restaurar_librerias()
    _buscar_certificados()
    _buscar_programas_mac()
    destino = carpeta_datos()
    destino.mkdir(parents=True, exist_ok=True)
    _sembrar(destino)
    renovar_base(destino)
    renovar_lista(destino)
    renombrar_clubes(destino)
    subir_techo_neymar(destino)
    os.chdir(destino)
