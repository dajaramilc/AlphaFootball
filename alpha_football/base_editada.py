# -*- coding: utf-8 -*-
"""
Alpha Football — LECTURA DE LA BASE EDITADA (alpha_football_edited_db.json).
Pesa 8 MB y una carrera nueva la pedía más de treinta veces, una por liga. Aquí se lee una sola vez por versión del
archivo y cada liga se guarda aparte, ya digerida: pedir una no abre las demás. Cada llamada devuelve objetos nuevos,
así que quien los cambia no le daña la base a nadie. Sin pygame.
"""
from __future__ import annotations

import json
import marshal
import os
from typing import Any

_leida: tuple = (None, {})            # ((ruta, fecha, tamaño), {clave: contenido digerido})


def parte(ruta: str, clave: str, defecto: Any = None) -> Any:
    """Lo que hay en `clave` de la base. Si el archivo no existe o está dañado, falla igual que json.load."""
    global _leida
    info = os.stat(ruta)
    version = (os.path.abspath(ruta), info.st_ino, info.st_mtime_ns, info.st_size)
    if _leida[0] != version:
        with open(ruta, 'r', encoding='utf-8') as f:
            db = json.load(f)
        _leida = (version, {k: marshal.dumps(v) for k, v in db.items()} if isinstance(db, dict) else {})
    crudo = _leida[1].get(clave)
    return defecto if crudo is None else marshal.loads(crudo)
