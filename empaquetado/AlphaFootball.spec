# -*- mode: python ; coding: utf-8 -*-
# PyInstaller en modo carpeta y sin consola:  python -m PyInstaller --noconfirm empaquetado/AlphaFootball.spec
import os
import sys
from pathlib import Path

RAIZ = os.path.dirname(SPECPATH)


def en_raiz(*partes):
    return os.path.join(RAIZ, *partes)


# Todos los módulos del juego, leídos del disco: main.py importa las pantallas por nombre, paises.py las
# ligas, y alpha_football/data no tiene __init__.py (collect_submodules se la salta)
MODULOS = sorted('.'.join(p.relative_to(RAIZ).with_suffix('').parts).removesuffix('.__init__')
                 for p in Path(RAIZ, 'alpha_football').rglob('*.py'))


a = Analysis(
    [en_raiz('main.py')],
    pathex=[RAIZ],
    datas=[
        (en_raiz('alpha_football', 'assets'), 'alpha_football/assets'),   # incluye assets/noticias
        (en_raiz('VERSION'), '.'),
        (en_raiz('LICENSE'), '.'),
        (en_raiz('alpha_football_edited_db.json'), '.'),
        (en_raiz('musica.txt'), '.'),
        (en_raiz('alpha_football', 'data', 'base_de_fabrica.json.gz'), 'alpha_football/data'),
        (en_raiz('empaquetado', 'icono.png'), 'empaquetado'),
    ],
    hiddenimports=MODULOS,
    # yt-dlp y ffmpeg se usan solo si el sistema los tiene: no van dentro
    excludes=['yt_dlp', 'imageio_ffmpeg', 'pip', 'PyInstaller'],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='AlphaFootball',
    console=False,
    upx=False,
    icon=en_raiz('empaquetado', 'icono.icns' if sys.platform == 'darwin' else 'icono.ico'),     # Linux lo ignora (usa el .desktop)
)
coll = COLLECT(exe, a.binaries, a.datas, name='AlphaFootball', upx=False)
if sys.platform == 'darwin':
    with open(en_raiz('VERSION'), encoding='utf-8') as f:
        VERSION = f.read().strip()
    app = BUNDLE(
        coll,
        name='AlphaFootball.app',
        icon=en_raiz('empaquetado', 'icono.icns'),
        bundle_identifier='io.github.dajaramilc.alphafootball',
        info_plist={
            'CFBundleDisplayName': 'Alpha Football',
            'CFBundleShortVersionString': '.'.join(VERSION.split('.')[:3]),     # Apple admite hasta tres números
            'CFBundleVersion': VERSION,
            'LSApplicationCategoryType': 'public.app-category.sports-games',
        },
    )
