# -*- coding: utf-8 -*-
"""
Los QUINCE puestos. La línea (j.posicion: POR/DEF/MED/DEL) sigue igual; el puesto
(j.puesto) la afina y decide cuánto rinde cada uno donde lo pongan. Sin pygame.
"""
from __future__ import annotations

import hashlib

# código: (nombre largo, línea)
PUESTOS: dict[str, tuple[str, str]] = {
    "POR": ("Portero", "POR"),
    "DFC": ("Defensa central", "DEF"), "LD": ("Lateral derecho", "DEF"), "LI": ("Lateral izquierdo", "DEF"),
    "CAD": ("Carrilero derecho", "DEF"), "CAI": ("Carrilero izquierdo", "DEF"),
    "MCD": ("Mediocentro defensivo", "MED"), "MC": ("Mediocentro", "MED"), "MCO": ("Mediapunta", "MED"),
    "MD": ("Medio derecho", "MED"), "MI": ("Medio izquierdo", "MED"),
    "ED": ("Extremo derecho", "DEL"), "EI": ("Extremo izquierdo", "DEL"),
    "SD": ("Segundo delantero", "DEL"), "DC": ("Delantero centro", "DEL"),
}
MAX_SECUNDARIOS = 4

_PARES = ("DFC-MCD LD-CAD LD-MD LD-LI LI-CAI LI-MI CAD-MD CAI-MI CAD-CAI MD-ED MI-EI MD-MI "
          "MCD-MC MC-MCO MCO-SD SD-DC ED-EI DFC-LD DFC-LI DC-ED DC-EI MCO-MD MCO-MI")
VECINOS: dict[str, list[str]] = {p: [] for p in PUESTOS}
for _par in _PARES.split():
    _a, _b = _par.split("-")
    VECINOS[_a].append(_b)
    VECINOS[_b].append(_a)
_BANDAS = ({"LD", "CAD", "MD", "ED"}, {"LI", "CAI", "MI", "EI"})


def _cercania(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if "POR" in (a, b):
        return 0.40
    cruza = any(a in x and b in y for x, y in (_BANDAS, _BANDAS[::-1]))
    if cruza:   # cambiar de lado cuesta más que cambiar de línea por la misma banda
        la, lb = PUESTOS[a][1], PUESTOS[b][1]
        return 0.85 if la == lb else 0.65 if {la, lb} == {"DEF", "DEL"} else 0.75
    if b in VECINOS[a]:
        return 0.95
    la, lb = PUESTOS[a][1], PUESTOS[b][1]
    if la == lb or any(a in s and b in s for s in _BANDAS):
        return 0.88
    return 0.65 if {la, lb} == {"DEF", "DEL"} else 0.75


_TABLA = {(a, b): _cercania(a, b) for a in PUESTOS for b in PUESTOS}

# ── Derivación (determinista, sin random global) ──────────────────────────────
# Orden en que se reparten los puestos de una línea: por bloques, del mejor al peor.
_PATRON = {
    "POR": [["POR"]],
    "DEF": [["DFC", "DFC", "LD", "LI"], ["DFC", "DFC", "LD", "LI"], ["CAD", "CAI"]],
    "MED": [["MC", "MCD", "MC"], ["MI", "MD", "MCO"], ["MC", "MCD", "MCO"]],
    "DEL": [["DC", "EI", "ED"], ["DC", "SD", "EI", "ED"]],
}
# Pesos (ataque, defensa, físico, técnica, mental) sobre la media del jugador
_PERFIL = {
    "DFC": (-1, 1, .5, -.3, 0), "LD": (0, .3, .5, .3, 0), "LI": (0, .3, .5, .3, 0),
    "CAD": (.5, 0, .5, 0, 0), "CAI": (.5, 0, .5, 0, 0),
    "MCD": (-.5, 1, .3, 0, 0), "MC": (0, 0, 0, .3, .3), "MCO": (.6, -.5, 0, .6, 0),
    "MD": (.3, 0, .5, 0, 0), "MI": (.3, 0, .5, 0, 0),
    "ED": (0, 0, .4, .4, 0), "EI": (0, 0, .4, .4, 0), "SD": (0, 0, -.3, .7, .2), "DC": (.8, 0, .4, -.3, 0),
}


def _hash(j, sal: str = "") -> int:
    clave = f"{getattr(j, 'id', 0)}|{getattr(j, 'nombre', '')}|{getattr(j, 'apellido', '')}|{sal}"
    return int(hashlib.md5(clave.encode("utf-8")).hexdigest()[:8], 16)


def _linea(j) -> str:
    p = getattr(j, "posicion", "MED")
    return p if p in _PATRON else "MED"


def _afinidad(j, puesto: str) -> float:
    attrs = [getattr(j, a, 60) for a in ("ataque", "defensa", "fisico", "tecnica", "mental")]
    media = sum(attrs) / 5
    return sum(w * (v - media) for w, v in zip(_PERFIL.get(puesto, ()), attrs)) + _hash(j, puesto) % 300 / 100


def _valido(j) -> bool:
    """Tiene puesto y es de su línea (el editor puede haber cambiado la línea)."""
    p = getattr(j, "puesto", "")
    return p in PUESTOS and PUESTOS[p][1] == _linea(j)


def _sec_estimados(j, puesto: str) -> list:
    r = _hash(j, "sec") % 100
    n = 0 if r < 57 else 1 if r < 85 else 2 if r < 97 else 3 if r < 99 else 4
    return sorted(VECINOS[puesto], key=lambda v: _hash(j, v))[:n]


def _fijar(j, puesto: str) -> None:
    """Puesto natural derivado y sus secundarios: ~4 de 10 traen 1 o 2; muy pocos 3 o 4."""
    j.puesto = puesto
    j.puestos_sec = _sec_estimados(j, puesto)


def asignar_puestos(jugadores: list) -> None:
    """Da puesto a quienes no lo tienen, repartiendo cada línea de la plantilla."""
    for linea, bloques in _PATRON.items():
        grupo = [j for j in jugadores if _linea(j) == linea]
        pendientes = sorted((j for j in grupo if not _valido(j)),
                            key=lambda j: (-getattr(j, "overall", 60), _hash(j)))
        if not pendientes:
            continue
        ya = [j.puesto for j in grupo if _valido(j)]
        vuelta = 0
        while pendientes:
            bloque = list(bloques[vuelta % len(bloques)])
            vuelta += 1
            for p in list(bloque):          # descuenta los que la plantilla ya tiene
                if p in ya:
                    ya.remove(p)
                    bloque.remove(p)
            tanda, pendientes = pendientes[:len(bloque)], pendientes[len(bloque):]
            for j in tanda:
                p = max(bloque, key=lambda x: _afinidad(j, x))
                bloque.remove(p)
                _fijar(j, p)


def puesto_de(j) -> str:
    """Puesto natural (si falta, lo deriva y lo deja puesto). Un jugador suelto recibe uno variado de su línea."""
    if not _valido(j):
        pool = [p for bloque in _PATRON[_linea(j)] for p in bloque]
        _fijar(j, pool[_hash(j, "suelto") % len(pool)])
    return j.puesto


def secundarios_de(j) -> list:
    natural = puesto_de(j)
    return [p for p in (getattr(j, "puestos_sec", None) or [])
            if p in PUESTOS and p != natural and (p != "POR" or natural == "POR")]


def texto_puestos(j) -> str:
    """"LD/CAD": el puesto exacto y los otros que también juega."""
    return "/".join([puesto_de(j)] + secundarios_de(j))


def rendimiento(j, puesto: str) -> float:
    """0..1 de lo que rinde el jugador en ese puesto."""
    natural = puesto_de(j)
    if puesto == natural or puesto not in PUESTOS:
        return 1.0
    sec = getattr(j, "puestos_sec", None) or []
    if natural != "POR" and "POR" in sec:
        sec = [p for p in sec if p != "POR"]
    if puesto in sec:
        return 0.97
    mejor = _TABLA[(natural, puesto)]
    for p in sec:
        mejor = max(mejor, _TABLA.get((p, puesto), 0.0))
    return mejor


def color(rend: float):
    if rend >= 0.97:
        return None
    if rend >= 0.93:
        return "amarillo"
    return "naranja" if rend >= 0.80 else "rojo"


RGB = {"amarillo": (245, 220, 40), "naranja": (255, 140, 20), "rojo": (235, 40, 40)}


def aprender(j, puesto: str) -> bool:
    """Suma un puesto secundario si cabe (el arco no se mezcla con el campo)."""
    natural = puesto_de(j)
    sec = list(getattr(j, "puestos_sec", None) or [])
    if (puesto not in PUESTOS or puesto == natural or puesto in sec
            or "POR" in (puesto, natural) or len(sec) >= MAX_SECUNDARIOS):
        return False
    j.puestos_sec = sec + [puesto]
    return True


# ── Aprender otro puesto: cuanto más lejos del suyo (o de uno que ya juega), más cuesta ──
# (rendimiento mínimo ahí, días de curso, partidos completos para adaptarse jugando; 0 = jugando no se aprende)
CERCANIA = ((0.93, 45, 10), (0.87, 75, 18), (0.84, 90, 25), (0.70, 120, 0), (0.0, 150, 0))


def _escalon(j, puesto: str) -> tuple:
    r = rendimiento(j, puesto)
    return next(e for e in CERCANIA if r >= e[0])


def dias_curso(j, puesto: str) -> int:
    return _escalon(j, puesto)[1]


def partidos_adaptarse(j, puesto: str) -> int:
    """Partidos completos que le faltan de cero para aprender ese puesto jugando (0 = no puede o ya lo juega)."""
    natural = puesto_de(j)
    if (puesto not in PUESTOS or puesto == natural or "POR" in (puesto, natural) or puesto in secundarios_de(j)
            or len(getattr(j, "puestos_sec", None) or []) >= MAX_SECUNDARIOS):
        return 0
    return _escalon(j, puesto)[2]


def rodaje(j) -> list:
    """[(puesto, partidos jugados ahí, los que necesita)] de lo que está aprendiendo jugando, lo más avanzado primero."""
    datos = getattr(j, "forma_datos", None)
    r = datos.get("rodaje") if isinstance(datos, dict) else None
    out = [(p, float(v), partidos_adaptarse(j, p)) for p, v in (r if isinstance(r, dict) else {}).items()]
    return sorted((x for x in out if x[2]), key=lambda x: -x[1] / x[2])


def sumar_rodaje(j, puesto: str, minutos: int) -> bool:
    """Jugó `minutos` en ese puesto. True si con eso ya lo aprendió."""
    meta = partidos_adaptarse(j, puesto)
    if not meta or minutos <= 0:
        return False
    if not isinstance(getattr(j, "forma_datos", None), dict):
        j.forma_datos = {}
    r = j.forma_datos.get("rodaje")
    r = j.forma_datos["rodaje"] = dict(r) if isinstance(r, dict) else {}
    r[puesto] = round(float(r.get(puesto, 0) or 0) + min(90, minutos) / 90, 2)
    if r[puesto] < meta - 0.01 or not aprender(j, puesto):
        return False
    r.pop(puesto, None)
    return True


# ── Partidas guardadas antes de tener los puestos reales ──────────────────────
VERSION_REALES = 1


def poner_reales(datos: dict) -> int:
    """Una sola vez por partida: corrige en el guardado (dict) los puestos que el juego había estimado, con los de la base de
    esta versión. Solo si es el mismo jugador (id y nombre), de la misma línea y con el puesto estimado; lo que aprendió se
    le queda y lo demás no se toca."""
    dc = datos.get("datos_carrera")
    if not isinstance(dc, dict) or dc.get("puestos_reales") == VERSION_REALES:
        return 0
    import gzip
    import json
    from types import SimpleNamespace
    from alpha_football.rutas import raiz_juego
    base = json.loads(gzip.decompress((raiz_juego() / "alpha_football" / "data" / "base_de_fabrica.json.gz").read_bytes()))
    reales = {(j["id"], j["nombre"], j["apellido"]): j for liga in base.values() if isinstance(liga, list)
              for e in liga for j in (e.get("jugadores") or [e]) if j.get("puesto") in PUESTOS and "apellido" in j}
    n, pila = 0, [datos]
    while pila:
        x = pila.pop()
        if isinstance(x, list):
            pila.extend(y for y in x if isinstance(y, (dict, list)))
        elif "apellido" in x and "posicion" in x and "overall" in x:
            real, viejo, sec = reales.get((x.get("id"), x.get("nombre"), x["apellido"])), x.get("puesto"), x.get("puestos_sec") or []
            if not real or real["puesto"] == viejo or viejo not in PUESTOS or PUESTOS[real["puesto"]][1] != x["posicion"]:
                continue
            estimados = _sec_estimados(SimpleNamespace(**{k: x.get(k) for k in ("id", "nombre", "apellido")}), viejo)
            if sec[:len(estimados)] == estimados:       # lo que venga después lo aprendió en la partida
                p, suyos = real["puesto"], list(real.get("puestos_sec") or [])
                x["puesto"] = p
                x["puestos_sec"] = (suyos + [s for s in sec[len(estimados):] if s != p and s not in suyos])[:MAX_SECUNDARIOS]
                n += 1
        else:
            pila.extend(y for y in x.values() if isinstance(y, (dict, list)))
    dc["puestos_reales"] = VERSION_REALES
    return n


_FIFA = {
    "GK": "POR", "CB": "DFC", "LCB": "DFC", "RCB": "DFC", "LB": "LI", "RB": "LD", "LWB": "CAI", "RWB": "CAD",
    "CDM": "MCD", "LDM": "MCD", "RDM": "MCD", "CM": "MC", "LCM": "MC", "RCM": "MC",
    "CAM": "MCO", "LAM": "MCO", "RAM": "MCO", "LM": "MI", "RM": "MD", "LW": "EI", "RW": "ED",
    "CF": "SD", "ST": "DC", "LS": "DC", "RS": "DC",
}


def desde_codigo(c: str) -> str:
    """Código de FIFA → puesto ('' si no se conoce)."""
    return _FIFA.get(str(c or "").strip().upper(), "")


# ── Estilos: puestos clave de cada táctica ────────────────────────────────────
PUESTOS_CLAVE: dict[str, tuple] = {
    "haramball": ("DFC", "MCD"),
    "cruyffismo": ("MC", "MCO", "ED", "EI"),
    "flickismo": ("ED", "EI", "DC"),
    "anchelottismo": ("MC", "DC"),
    "kloppismo": ("ED", "EI", "MC"),
    "artetismo": ("DFC", "MCD", "MCO"),
    "choloismo": ("DFC", "MCD"),
    "dezerbismo": ("POR", "DFC", "MCD"),
    "fullbackismo": ("LD", "LI", "CAD", "CAI", "MD", "MI"),
}


def bono_clave(estilo: str, once: list, detalle: list) -> float:
    """
    -0.04..+0.04 según cómo estén cubiertos los puestos clave: fuera de puesto resta;
    bien ubicado suma o resta según su media frente a la del once (igual a la media = 0).
    """
    clave = PUESTOS_CLAVE.get(estilo, ())
    if not once or not clave:
        return 0.0
    media = sum(getattr(j, "overall", 60) for j in once) / len(once)
    notas = []
    for j, p in zip(once, detalle):
        if p in clave:
            r = rendimiento(j, p)
            if r < 0.97:      # un puesto vecino pesa la mitad: rendimiento ya cobra lo suyo
                notas.append(-1.0 if r < 0.95 else -0.5)
            else:
                notas.append(max(-1.0, min(1.0, (getattr(j, "overall", 60) - media) / 6)))
    return 0.04 * sum(notas) / len(notas) if notas else 0.0
