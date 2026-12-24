# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Rutas del juego instalado.

Desde el código no cambia nada: recursos y datos viven en la carpeta del proyecto. Congelado con
PyInstaller (`sys.frozen`), los recursos vienen dentro del ejecutable (solo lectura) y los datos del
jugador van a una carpeta suya, que `preparar()` deja como directorio de trabajo: así las rutas
relativas ('saves', la base editada…) caen ahí.
"""
from __future__ import annotations

import logging
import os
import shutil
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

NOMBRE = 'AlphaFootball'
# Archivos que vienen con el juego y que el jugador puede modificar: se copian solo la primera vez
SEMILLAS = ('alpha_football_edited_db.json', 'musica.txt')
_MARCA_SEMBRADO = '.sembrado'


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


def _buscar_certificados() -> None:
    """Un binario compilado en una distribución busca los certificados HTTPS donde esa los guarda; si
    aquí no están, se apunta a los del sistema (si no, no se podría consultar la versión nueva)."""
    if sys.platform != 'linux':
        return
    import ssl
    previstos = ssl.get_default_verify_paths()
    if previstos.cafile or previstos.capath:
        return
    for archivo in ('/etc/pki/tls/certs/ca-bundle.crt', '/etc/ssl/certs/ca-certificates.crt', '/etc/ssl/cert.pem'):
        if os.path.isfile(archivo):
            os.environ['SSL_CERT_FILE'] = archivo
            return


def preparar() -> None:
    """Llamar al arrancar, antes de leer o escribir datos. Desde el código no hace nada."""
    if not congelado():
        return
    _restaurar_librerias()
    _buscar_certificados()
    destino = carpeta_datos()
    destino.mkdir(parents=True, exist_ok=True)
    _sembrar(destino)
    os.chdir(destino)
