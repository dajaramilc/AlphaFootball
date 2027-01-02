# -*- coding: utf-8 -*-
"""
Alpha Football — CARRILES y ZONAS DE PRESIÓN.
La cancha partida en tres carriles (-1 izquierda, 0 centro, 1 derecha), siempre vistos por el equipo dueño del plan,
y tres alturas (0 campo propio, 1 mitad, 2 campo rival). La izquierda del que ataca choca con la DERECHA del que
defiende. Aquí se calcula la fuerza de cada carril con los que están en la cancha y lo que el plan (lado de ataque,
lado cargado al defender, bloques de presión y papeles de banda) le cambia a un ataque. Con un plan sin nada de
esto todo da exactamente cero. Lo usan ordenes.py y engine.py. Sin pygame.
"""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Optional

from alpha_football import energia as _E
from alpha_football import posiciones as _P

CARRILES = (-1, 0, 1)
NOMBRE = {-1: "la izquierda", 0: "el centro", 1: "la derecha"}
LADO = {-1: "izquierdo", 1: "derecho"}
ALTURAS = {0: "en tu campo", 1: "en la mitad", 2: "en campo rival"}
MAX_ZONAS = 3

_DERECHA = ('LD', 'CAD', 'MD', 'ED')
_IZQUIERDA = ('LI', 'CAI', 'MI', 'EI')

# {puesto: (peso en su carril, peso en los carriles de al lado)}; los de banda juegan en el suyo, los demás al centro
_ATACA = {'ED': 1.0, 'EI': 1.0, 'MD': .9, 'MI': .9, 'CAD': .8, 'CAI': .8, 'LD': .5, 'LI': .5,
          'DC': (1.0, .15), 'SD': (.9, .2), 'MCO': (.8, .25), 'MC': (.6, .3), 'MCD': (.2, .15)}
_DEFIENDE = {'LD': 1.0, 'LI': 1.0, 'CAD': .9, 'CAI': .9, 'MD': .5, 'MI': .5, 'ED': .2, 'EI': .2,
             'DFC': (1.0, .2), 'MCD': (.8, .25), 'MC': (.5, .3), 'MCO': (.2, .1)}
_HABITUAL = {True: 1.8, False: 2.4}    # cuánta gente suele haber en una banda / en el centro
_SUPLE = 58.0                          # lo que «rinde» el hueco que nadie cubre

# ── Por dónde se ataca ───────────────────────────────────────────────────────
NATURAL = {-1: .30, 0: .40, 1: .30}
SESGO_MIO = 1.6                        # cuánto más pide el balón el que juega por el lado elegido
SESGO_OTRO = 0.65

# ── Cuánto pesa cada cosa ────────────────────────────────────────────────────
CARGA = 6.0                            # puntos que gana la banda cargada al defender (y pierde la otra)
POR_PUNTO_OC = 0.008                   # ocasiones por punto de ventaja en el carril
POR_PUNTO_CA = 0.0057                   # y calidad
TOPE_VENTAJA = 9.0
PREVISIBLE = 0.008                     # insistir por un lado se ve venir
ZONA_OC = {0: .027, 1: .044, 2: .057}     # lo que quita un bloque al que se mete por él
ZONA_CA = {0: .010, 1: .015, 2: .020}
ZONA_GASTO = {0: .008, 1: .022, 2: .040}   # piernas de los de ese carril (por 2)
ROBO = 0.03                            # ocasiones propias por robar arriba, según cuánto pasen por ahí
SALTA_DIRECTO = 0.4                    # contra el balón largo el bloque alto casi no muerde
ESPALDA_DIRECTO = 0.008                # y encima deja la espalda
ESPALDA_ALTA = 0.0045                  # cada bloque arriba deja campo detrás, juegue como juegue el otro


def lado_de(puesto: str) -> int:
    return 1 if puesto in _DERECHA else -1 if puesto in _IZQUIERDA else 0


def puestos_de(equipo: Any, once: list, puestos: Optional[dict] = None) -> list:
    """El puesto de hoy de cada uno: los del partido (`puestos` = {id(j): puesto}) o los de la formación."""
    if puestos:
        return [puestos.get(id(j)) or _P.puesto_de(j) for j in once]
    from alpha_football.formaciones import puestos_detalle
    detalle = puestos_detalle(getattr(getattr(equipo, 'alineacion_activa', None), 'formacion', None) or "4-3-3")
    return [detalle[k] if k < len(detalle) else _P.puesto_de(j) for k, j in enumerate(once)]


def _rinde(j: Any, puesto: str) -> float:
    return _P.rendimiento(j, puesto) * _E.factor_energia(_E.energia_actual(j))


def _llave(j: Any) -> str:
    return f"{getattr(j, 'id', 0)}|{j.nombre_completo}"


def hay_papeles(plan: dict) -> bool:
    return any(r in PAPELES for r in (plan.get('roles') or {}).values())


# Los papeles que se notan en un carril. Cada uno reparte: lo que pone en un sitio lo quita de otro.
PAPELES = ('abre', 'adentro', 'ayuda', 'sube', 'guarda', 'tapa', 'barre_i', 'barre_d', 'cae')


def _papeles(ata: dict, de: dict, once: list, puestos: list, plan: dict) -> None:
    roles = plan.get('roles') or {}
    if not roles:
        return
    vuelan = {lado_de(p) for j, p in zip(once, puestos) if roles.get(_llave(j)) == 'sube'}
    for j, puesto in zip(once, puestos):
        r = roles.get(_llave(j))
        if r not in PAPELES:
            continue
        s = lado_de(puesto)
        if r == 'abre' and s:
            ata[s] += 6; ata[0] -= 4.5
        elif r == 'adentro' and s:
            ata[s] += 3 if s in vuelan else -3          # la banda queda para el lateral que vuela
            ata[0] += 2.25
        elif r == 'ayuda' and s:
            de[s] += 6; ata[s] -= 6
        elif r == 'sube' and s:
            ata[s] += 4; de[s] -= 4
        elif r == 'guarda' and s:
            ata[s] -= 4; de[s] += 4
        elif r in ('barre_i', 'barre_d'):
            de[-1 if r == 'barre_i' else 1] += 5; de[0] -= 3.75
        elif r in ('tapa', 'cae'):                      # van al lado cargado; si no hay, a los dos a medias
            donde, lado = (de, plan.get('defensa', 0)) if r == 'tapa' else (ata, plan.get('ataque', 0))
            fuerza = 4 if r == 'tapa' else 5
            for c in ((lado,) if lado else (-1, 1)):
                donde[c] += fuerza if lado else fuerza / 2
            donde[0] -= fuerza * .75


_pizarra: Optional[dict] = None        # mientras se comparan opciones los jugadores no cambian: se guarda lo ya sumado


@contextmanager
def pizarra():
    """Dentro de este bloque `fuerzas` no repite la suma de un mismo once con los mismos puestos."""
    global _pizarra
    antes, _pizarra = _pizarra, {}
    try:
        yield
    finally:
        _pizarra = antes


def fuerzas(once: list, puestos: list, plan: Optional[dict] = None) -> tuple[dict, dict]:
    """({carril: fuerza de ataque}, {carril: fuerza de defensa}) de los que están en la cancha."""
    if _pizarra is None:
        res = _sumar(once, puestos)
    else:
        k = (tuple(map(id, once)), tuple(puestos))
        base = _pizarra.get(k)
        if base is None:
            base = _pizarra[k] = _sumar(once, puestos)
        res = [dict(base[0]), dict(base[1])]
    if plan is not None:
        _papeles(res[0], res[1], once, puestos, plan)
    return res[0], res[1]


def _sumar(once: list, puestos: list) -> list:
    res = []
    for tabla, valor in ((_ATACA, lambda j: .6 * j.ataque + .4 * j.tecnica),
                         (_DEFIENDE, lambda j: .7 * j.defensa + .3 * j.fisico)):
        suma, gente = {c: 0.0 for c in CARRILES}, {c: 0.0 for c in CARRILES}
        for j, puesto in zip(once, puestos):
            w = tabla.get(puesto)
            if w is None:
                continue
            s = lado_de(puesto)
            if isinstance(w, tuple):
                reparto = {0: w[0], -1: w[1], 1: w[1]}
            else:
                reparto = {s: w}
            v = valor(j) * _rinde(j, puesto)
            for c, peso in reparto.items():
                suma[c] += peso * v
                gente[c] += peso
        fz = {}
        for c in CARRILES:
            habitual = _HABITUAL[c != 0]
            fz[c] = (suma[c] + max(0.0, habitual - gente[c]) * _SUPLE) / max(gente[c], habitual)
        res.append(fz)
    return res


def margenes(once_a: list, puestos_a: list, plan_a: Optional[dict], once_d: list, puestos_d: list,
             plan_d: Optional[dict]) -> dict:
    """{carril DEL QUE ATACA: su ventaja ahí}, contando el espejo y la banda que el otro carga."""
    ata = fuerzas(once_a, puestos_a, plan_a)[0]
    de = fuerzas(once_d, puestos_d, plan_d)[1]
    carga = (plan_d or {}).get('defensa', 0)
    if carga:
        de[carga] += CARGA
        de[-carga] -= CARGA
    return {c: ata[c] - de[-c] for c in CARRILES}


def reparto(plan: dict) -> dict:
    """Qué parte de los ataques va por cada carril."""
    a = plan.get('ataque', 0)
    return {a: .55, 0: .27, -a: .18} if a else dict(NATURAL)


def sesgo(plan: dict, puesto: str) -> float:
    """Por cuánto se multiplica lo que pide el balón el que ocupa `puesto`."""
    a, s = plan.get('ataque', 0), lado_de(puesto)
    return 1.0 if not (a and s) else SESGO_MIO if s == a else SESGO_OTRO


def efecto(plan_a: dict, once_a: list, puestos_a: list, plan_d: dict, once_d: list, puestos_d: list) -> tuple:
    """(ocasiones, calidad) que los carriles y las zonas le cambian al ataque de `a` contra `d`."""
    s = reparto(plan_a)
    oc = ca = 0.0
    if plan_a.get('ataque') or plan_d.get('defensa') or hay_papeles(plan_a) or hay_papeles(plan_d):
        con = margenes(once_a, puestos_a, plan_a, once_d, puestos_d, plan_d)
        sin = margenes(once_a, puestos_a, None, once_d, puestos_d, None)
        gana = sum(s[c] * con[c] - NATURAL[c] * sin[c] for c in CARRILES)
        gana = max(-TOPE_VENTAJA, min(TOPE_VENTAJA, gana))
        oc, ca = POR_PUNTO_OC * gana, POR_PUNTO_CA * gana
        if plan_a.get('ataque'):
            oc -= PREVISIBLE
    directo = plan_a.get('ritmo', 0) > 0
    for c, h in plan_d.get('zonas') or ():
        # lo que quita por donde está menos lo que deja libre en los otros dos (tapar los tres carriles queda en nada)
        muerde = 1.5 * s[-c] - .5
        if h == 2 and directo:
            muerde *= SALTA_DIRECTO
            ca += ESPALDA_DIRECTO * (1 - s[-c])
        if h == 2:
            ca += ESPALDA_ALTA
        oc -= ZONA_OC[h] * muerde
        ca -= ZONA_CA[h] * muerde
    return oc, ca


def robo(plan_yo: dict, plan_rival: dict) -> float:
    """Ocasiones propias por los bloques altos: se roba donde el rival más pasa."""
    altas = [c for c, h in plan_yo.get('zonas') or () if h == 2]
    if not altas:
        return 0.0
    s = reparto(plan_rival)
    total = sum(ROBO * s[-c] for c in altas)
    return total * (SALTA_DIRECTO if plan_rival.get('ritmo', 0) > 0 else 1.0)


def gasto_zonas(plan: dict) -> float:
    """Cuánto más cansa de media al equipo presionar en sus zonas."""
    return sum(ZONA_GASTO[h] for _c, h in plan.get('zonas') or ()) * .66


def gasto_de(plan: dict, puesto: str) -> float:
    """El de los que juegan en un carril con bloque se cansa más."""
    s = lado_de(puesto)
    return 1.0 + 2 * sum(ZONA_GASTO[h] for c, h in plan.get('zonas') or () if c == s)


def rival_en(once: list, puestos: list, lado: int) -> Any:
    """El que defiende esa banda (lateral o carrilero; si no, el volante)."""
    for grupo in (('LD', 'LI', 'CAD', 'CAI'), ('MD', 'MI')):
        j = next((j for j, p in zip(once, puestos) if p in grupo and lado_de(p) == lado), None)
        if j is not None:
            return j
    return None


def limpiar_zonas(datos: Any) -> list:
    res: list = []
    if isinstance(datos, (list, tuple)):
        for z in datos:
            if (isinstance(z, (list, tuple)) and len(z) == 2 and z[0] in CARRILES and z[1] in (0, 1, 2)
                    and [int(z[0]), int(z[1])] not in res):
                res.append([int(z[0]), int(z[1])])
    return res[:MAX_ZONAS]
