# -*- coding: utf-8 -*-
"""
Quién se enfrenta a quién en cada ataque: quién pide el balón, por qué banda va, quién lo marca,
quién ataja y quién cobra el balón parado. Lo usa engine.procesar_minuto. Sin pygame.
"""
from __future__ import annotations

import random

from alpha_football import posiciones as _P
from alpha_football.formaciones import puestos_detalle

# Quién pide el balón: peso por puesto y cuánto premia la calidad ofensiva
PESO_ATAQUE = {"DC": 8.5, "SD": 7.5, "ED": 6.0, "EI": 6.0, "MCO": 5.0, "MD": 3.5, "MI": 3.5,
               "MC": 2.6, "MCD": 1.3, "CAD": 1.4, "CAI": 1.4, "LD": 1.1, "LI": 1.1, "DFC": 0.8}
CALIDAD_ATAQUE = 3.0            # exponente de (ataque + técnica/2)
CALIDAD_REF = 125.0

# Bandas, vistas por el equipo que defiende
ZONAS = ("izq", "centro", "der")
NOMBRE_ZONA = {"izq": "la izquierda", "centro": "el centro", "der": "la derecha"}
_BANDA_PUESTO = {"ED": "der", "MD": "der", "CAD": "der", "LD": "der",
                 "EI": "izq", "MI": "izq", "CAI": "izq", "LI": "izq"}
ZONA_CENTRAL = (0.20, 0.60, 0.20)     # por dónde entra quien no tiene banda (izq, centro, der)
INCLINACION_FLOJO = 2.5               # cuánto se busca al defensor más flojo
PESO_MARCA = {
    "izq": {"LI": 4.0, "CAI": 4.0, "MI": 1.6, "EI": 0.4, "DFC": 0.5},
    "der": {"LD": 4.0, "CAD": 4.0, "MD": 1.6, "ED": 0.4, "DFC": 0.5},
    "centro": {"DFC": 4.0, "MCD": 2.5, "MC": 1.5, "MCO": 0.5, "SD": 0.2, "DC": 0.2},
}

# El arquero. PESO_ARQUERO = cuánto cambia la probabilidad de gol por cada punto de diferencia
PROB_GOL_PUERTA: float = 0.60        # con las medias reales: 2,1-2,8 goles por partido según la liga
PESO_ARQUERO: float = 0.008
PROB_GOL_SIN_ARQUERO: float = 0.86

# Balón parado (sale de los ataques que ya hay, no se suman)
PROB_LIBRE: float = 0.05
PROB_CORNER: float = 0.10
PROB_LIBRE_PUERTA: float = 0.26
PESO_LIBRE: float = 0.008             # técnica del cobrador sobre 80
PESO_CENTRO: float = 0.3              # técnica del que centra el córner, sobre 80
PESO_CABEZA = {"DFC": 5.0, "DC": 3.5, "SD": 1.5, "MCD": 2.0, "MC": 1.0}


def puesto(ctx, j) -> str:
    """El puesto que ocupa en la cancha (o el natural si no hay partido)."""
    return (ctx.puestos.get(id(j)) if ctx is not None else None) or _P.puesto_de(j)


def arquero(ctx, once: list) -> tuple:
    """(quién está bajo los tres palos, si es portero de verdad). Sin portero tapa uno de campo."""
    j = next((x for x in once if x.posicion == "POR" and puesto(ctx, x) == "POR"), None)
    if j is not None:
        return j, True
    j = next((x for x in once if x.posicion == "POR"), None)
    if j is not None:
        return j, True
    j = next((x for x in once if puesto(ctx, x) == "POR"), None) or max(once, key=lambda x: x.defensa)
    return j, False


def prob_gol(remate: float, por, de_verdad: bool) -> float:
    """Probabilidad de gol de un remate que va a puerta (`remate` en escala de media)."""
    if not de_verdad:
        return PROB_GOL_SIN_ARQUERO
    atajada = por.poder_defensa_efectivo() / 1.8
    return max(0.15, min(0.85, PROB_GOL_PUERTA + PESO_ARQUERO * (remate - atajada)))


def _media_zona(ctx, once: list, zona: str) -> float:
    pesos = PESO_MARCA[zona]
    total = suma = 0.0
    for j in once:
        w = pesos.get(puesto(ctx, j), 0.0)
        total += w
        suma += w * j.overall
    return suma / total if total else 0.0


def inclinacion(ctx, lado_d: str, once_d: list) -> dict:
    """{zona: cuánto apetece atacar por ahí}; > 1 donde el defensor es flojo. Se recalcula al cambiar la cancha."""
    llave = ("zonas", lado_d)
    res = ctx.bonos.get(llave) if ctx is not None else None
    if res is None:
        medias = {z: _media_zona(ctx, once_d, z) for z in ZONAS}
        ref = sum(medias.values()) / 3 or 1.0
        res = {z: (ref / m) ** INCLINACION_FLOJO if m else 1.5 for z, m in medias.items()}
        if ctx is not None:
            ctx.bonos[llave] = res
    return res


def zona_rival(puesto_atacante: str):
    """Qué lado del rival enfrenta: el extremo derecho se mide con el lateral IZQUIERDO."""
    banda = _BANDA_PUESTO.get(puesto_atacante)
    return None if banda is None else ("izq" if banda == "der" else "der")


def _candidatos(ctx, lado: str, once: list, gusto: dict, peso=None) -> tuple:
    """(jugadores de campo, peso de cada uno, si es DEF). Se recalcula al cambiar la cancha."""
    llave = ("piden", lado)
    res = ctx.bonos.get(llave) if ctx is not None else None
    if res is None:
        campo = [j for j in once if j.posicion != "POR" and puesto(ctx, j) != "POR"] or once
        pesos = []
        for j in campo:
            p = puesto(ctx, j)
            w = PESO_ATAQUE.get(p, 1.0) * ((j.ataque + j.tecnica * 0.5) / CALIDAD_REF) ** CALIDAD_ATAQUE
            if peso is not None:         # el papel de cada uno y la marca especial (ordenes.py)
                w *= peso(j)
            z = zona_rival(p)
            pesos.append(w * gusto[z] if z else w)
        res = (campo, pesos, [j.posicion == "DEF" for j in campo])
        if ctx is not None:
            ctx.bonos[llave] = res
    return res


def elegir_atacante(ctx, lado: str, once: list, pct_def, gusto: dict, peso=None):
    """
    Quién pide el balón: peso por puesto, calidad ofensiva y flojera del lado que le toca.
    `pct_def` = % de ataques de defensas según la mentalidad (None = cualquiera de los de campo).
    """
    campo, pesos, es_def = _candidatos(ctx, lado, once, gusto, peso)
    if pct_def is None:     # todos por parejo: los defensas piden según cuántos sean
        pct_def = sum(es_def) / len(es_def)
    defensas = random.random() < pct_def
    solo = [w if d == defensas else 0.0 for w, d in zip(pesos, es_def)]
    if any(solo):
        pesos = solo
    return random.choices(campo, weights=pesos)[0]


def elegir_marca(ctx, once_d: list, puesto_atacante: str, gusto: dict, por) -> tuple:
    """(defensor, zona del rival por la que va el ataque)."""
    zona = zona_rival(puesto_atacante)
    if zona is None:
        zona = random.choices(ZONAS, weights=[b * gusto[z] for b, z in zip(ZONA_CENTRAL, ZONAS)])[0]
    return marca_de_zona(ctx, once_d, zona, por), zona


def marca_de_zona(ctx, once_d: list, zona: str, por):
    campo = [j for j in once_d if j is not por] or once_d
    pesos = [PESO_MARCA[zona].get(puesto(ctx, j), 0.0) for j in campo]
    return random.choices(campo, weights=pesos)[0] if any(pesos) else random.choice(campo)


def cobrador(equipo, once: list, atributo: str):
    """El que el DT puso para `atributo` ('cobra_libres' / 'cobra_corners') si está en cancha; si no,
    el de mejor técnica."""
    jid = getattr(equipo, atributo, 0) or 0
    campo = [j for j in once if j.posicion != "POR"] or once
    if jid:
        elegido = next((j for j in campo if getattr(j, "id", None) == jid), None)
        if elegido is not None:
            return elegido
    return max(campo, key=lambda j: j.tecnica)


PROB_SUBE_PORTERO = 0.5     # de las pelotas paradas del descuento cuando pierde por uno
REMATE_PORTERO = 80.0       # no sabe rematar, pero nadie lo marca
VENTAJA_PORTERO = 55.0      # lo mismo, en el salto


def cabeceador(ctx, once: list, quien_cobra, centrales: bool = True):
    """Quién va a buscar el córner: físico y puesto; ahí aparecen los centrales."""
    campo = [j for j in once if j.posicion != "POR" and j is not quien_cobra
             and (centrales or puesto(ctx, j) != "DFC")] or once
    pesos = [PESO_CABEZA.get(puesto(ctx, j), 0.6) * (j.fisico / 80.0) ** 4 for j in campo]
    return random.choices(campo, weights=pesos)[0]


def portero_que_sube(ctx, once: list, jugada: str, en_descuento: bool, ventaja: int):
    """El arquero que se va a cabecear: solo en el descuento, con pelota parada al área y perdiendo por uno. Si no, None."""
    if not en_descuento or ventaja != -1 or jugada not in ("corner", "centro") or random.random() >= PROB_SUBE_PORTERO:
        return None
    por, de_verdad = arquero(ctx, once)
    return por if de_verdad else None


def poder_cabeza(j, mult: float) -> float:
    """Remate de cabeza en la misma escala que poder_ataque_efectivo (moral, energía y rasgo incluidos)."""
    base = j.ataque + j.tecnica * 0.5 + j.fisico * 0.3
    return (j.fisico + j.ataque * 0.5 + j.mental * 0.3) * (j.poder_ataque_efectivo(mult) / (base or 1.0))


def lado_flojo(once: list, formacion: str):
    """(nombre del lado, defensor) más débil de un once, para el prepartido. None si no hay defensores."""
    puestos = list(zip(once, puestos_detalle(formacion or "4-3-3")))
    opciones = []
    for zona, grupos in (("izq", (("LI", "CAI"), ("MI",))), ("der", (("LD", "CAD"), ("MD",))),
                         ("centro", (("DFC",), ("MCD",)))):
        for grupo in grupos:
            suyos = [j for j, p in puestos if p in grupo]
            if suyos:
                opciones.append((zona, min(suyos, key=lambda j: j.overall)))
                break
    if not opciones:
        return None
    zona, j = min(opciones, key=lambda o: o[1].overall)
    return NOMBRE_ZONA[zona], j
