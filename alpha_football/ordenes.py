# -*- coding: utf-8 -*-
"""
Alpha Football — ÓRDENES DEL EQUIPO
El plan de juego fino, encima del estilo y la mentalidad: línea, presión, ritmo, ancho, qué hacer al robarla y cuánto se mete la pierna; el papel de cada
jugador; la marca especial al crack rival; el balón parado y una formación distinta sin el balón.
Cada estilo trae su plan de base (PLAN_ESTILO). El motor solo cuenta la DIFERENCIA entre lo que juegan los dos
equipos y lo que jugarían sus estilos de base: sin tocar nada, el partido es el de siempre y la matriz de estilos
sigue mandando. También viven aquí el DT rival, que busca cómo hacerte daño, y el segundo entrenador, que te lee
al rival y aconseja con la misma cuenta que usa el motor (nunca dice algo que el partido no cumpla).
Sin pygame.
"""
from __future__ import annotations

import random
from typing import Any, Optional

# ── Las seis palancas (-1, 0, 1) ────────────────────────────────────────────
PALANCAS = ('linea', 'presion', 'ritmo', 'ancho', 'contra', 'entradas')
NOMBRE_PALANCA = {'linea': "Línea", 'presion': "Presión", 'ritmo': "Ritmo", 'ancho': "Ancho",
                  'contra': "Al robarla", 'entradas': "Entradas"}
NIVELES = {
    'linea': {-1: "Baja", 0: "Media", 1: "Alta"},
    'presion': {-1: "Esperar", 0: "Media", 1: "Asfixiar"},
    'ritmo': {-1: "Pausado", 0: "Normal", 1: "Directo"},
    'ancho': {-1: "Por dentro", 0: "Normal", 1: "Por fuera"},
    'contra': {-1: "Guardarla", 0: "Según venga", 1: "Salir volando"},
    'entradas': {-1: "Suaves", 0: "Normales", 1: "Con todo"},
}
DESC = {
    'linea': {-1: "Sin espacio a la espalda, pero sales de lejos.", 0: "Ni lejos ni cerca.",
              1: "Atacas más; un balón largo te mata."},
    'presion': {-1: "Descansan las piernas y el rival piensa tranquilo.", 0: "La justa.",
                1: "Ahogas al que toca corto. Cansa, y el pase largo te salta."},
    'ritmo': {-1: "Paciencia: abre al que se encierra.", 0: "Según venga.",
              1: "Directo a la espalda: castiga la línea alta y la presión."},
    'ancho': {-1: "Paredes por el centro: contra el que se abre o se adelanta.", 0: "Según venga.",
              1: "Bandas y centros: contra el que se cierra o se encierra."},
    'contra': {-1: "La cuidas: descansan y al rival le toca correr.", 0: "Según venga.",
               1: "Contragolpe: castiga al que se adelanta o presiona. Si la pierdes, quedas partido."},
    'entradas': {-1: "Casi sin tarjetas, pero el rival juega cómodo.", 0: "Las justas.",
                 1: "Cortas más jugadas y las contras. Llueven tarjetas."},
}

PLAN_ESTILO: dict[str, dict] = {
    'haramball': {'linea': -1, 'presion': -1, 'ritmo': 1, 'ancho': 0, 'contra': 1, 'entradas': 1},
    'cruyffismo': {'linea': 1, 'presion': 0, 'ritmo': -1, 'ancho': 1, 'contra': -1, 'entradas': -1},
    'flickismo': {'linea': 1, 'presion': 1, 'ritmo': 1, 'ancho': 0, 'contra': 0, 'entradas': 0},
    'anchelottismo': {'linea': 0, 'presion': 0, 'ritmo': 0, 'ancho': 0, 'contra': 0, 'entradas': 0},
    'kloppismo': {'linea': 1, 'presion': 1, 'ritmo': 1, 'ancho': 1, 'contra': 1, 'entradas': 0},
    'artetismo': {'linea': 0, 'presion': 1, 'ritmo': -1, 'ancho': 0, 'contra': -1, 'entradas': 0},
    'choloismo': {'linea': -1, 'presion': 0, 'ritmo': 0, 'ancho': -1, 'contra': 1, 'entradas': 1},
    'dezerbismo': {'linea': 0, 'presion': 0, 'ritmo': -1, 'ancho': -1, 'contra': -1, 'entradas': 0},
    'fullbackismo': {'linea': 0, 'presion': 0, 'ritmo': 0, 'ancho': 1, 'contra': 0, 'entradas': 0},
}

# ── Balón parado ──────────────────────────────────────────────────────────────
ESQUINAS = {'segundo': ("Segundo palo", "Al más alto: manda el físico del que cabecea."),
            'primero': ("Primer palo", "Manda el pie del que cobra."),
            'corto': ("En corto", "Se juega por abajo: para equipos bajitos y técnicos.")}
LIBRES = {'directo': ("Al arco", "Le pega el cobrador."), 'centrado': ("Al área", "Centro para el que cabecea.")}
SUBEN = {0: ("Se quedan", "Los centrales cuidan la espalda."),
         1: ("Suben", "Más peligro en el córner, más susto a la contra.")}

# ── Papeles: {rol: (nombre, línea, qué hace, peso al atacar, gasto)} ──────────
ROLES = {
    'sube': ("Vuela por la banda", 'LAT', "Ataca como un extremo y deja su espalda.", 2.2, 1.10),
    'guarda': ("Se queda", 'LAT', "No pasa de la mitad: por ahí no entra nadie.", 0.3, 0.96),
    'saca': ("Sale jugando", 'CEN', "Con buen pie arma el ataque; con malo, regala.", 0.9, 1.0),
    'patea': ("Al que pase", 'CEN', "Rompe y despeja: cuida más y crea menos.", 0.4, 1.0),
    'ancla': ("Ancla", 'MED', "Se queda delante de los centrales.", 0.4, 0.98),
    'llega': ("Llega al área", 'MED', "Pisa el área y deja hueco atrás.", 2.0, 1.08),
    'organiza': ("Maneja los hilos", 'MED', "Si tiene pie, todo el equipo ataca mejor.", 0.8, 1.0),
    'baja': ("Baja a tocar", 'DEL', "Falso 9: remata menos y hace jugar.", 0.7, 1.02),
    'espera': ("Al borde del fuera de lugar", 'DEL', "Mata a la línea alta; contra la baja se aburre.", 1.4, 0.97),
    'presiona': ("Muerde arriba", 'DEL', "Le ensucia la salida al rival. Cansa.", 0.9, 1.12),
}
_GRUPO = {'LD': 'LAT', 'LI': 'LAT', 'CAD': 'LAT', 'CAI': 'LAT', 'DFC': 'CEN', 'MCD': 'MED', 'MC': 'MED', 'MCO': 'MED',
          'MD': 'MED', 'MI': 'MED', 'DC': 'DEL', 'SD': 'DEL', 'ED': 'DEL', 'EI': 'DEL'}

# ── Cuánto pesa cada cosa ─────────────────────────────────────────────────────
TOPE_OCASIONES = 0.12        # lo más que las órdenes suben o bajan los ataques
TOPE_CALIDAD = 0.05          # lo más que suben o bajan la calidad de cada ataque (el motor la amplifica)
PESO_CALIDAD = 3.5           # cuántas veces más que una ocasión vale un punto de calidad (para comparar planes)
MARCA_RINDE = 0.94           # lo que rinde el crack con un perro de presa encima
MARCA_PIDE = 0.85            # y lo que aparece en el partido
MARCADOR_PIDE = 0.4          # el que marca casi no ataca
MARCADOR_GASTO = 1.15
MARCADOR_TARJETA = 3.0


def base_de(estilo: str) -> dict:
    return PLAN_ESTILO.get(str(estilo or ''), PLAN_ESTILO['anchelottismo'])


def limpias(datos: Any) -> dict:
    """Las órdenes tal como se guardan, sin basura (partidas viejas o editadas a mano)."""
    if not isinstance(datos, dict):
        return {}
    res = {k: datos[k] for k in PALANCAS if datos.get(k) in (-1, 0, 1)}
    if datos.get('esquina') in ESQUINAS:
        res['esquina'] = datos['esquina']
    if datos.get('libre') in LIBRES:
        res['libre'] = datos['libre']
    if datos.get('suben') in (0, 1):
        res['suben'] = int(datos['suben'])
    if isinstance(datos.get('sin_balon'), str) and datos['sin_balon']:
        from alpha_football.formaciones import FORMACIONES
        if datos['sin_balon'] in FORMACIONES:
            res['sin_balon'] = datos['sin_balon']
    if isinstance(datos.get('roles'), dict):
        res['roles'] = {str(k): v for k, v in datos['roles'].items() if v in ROLES}
    if isinstance(datos.get('marca'), (list, tuple)) and len(datos['marca']) == 2:
        res['marca'] = [datos['marca'][0], str(datos['marca'][1])]
    return res


def llave(j: Any) -> str:
    """Los id se repiten entre clubes: el papel y la marca se guardan con el nombre."""
    return f"{getattr(j, 'id', 0)}|{j.nombre_completo}"


def roles_de(puesto: str) -> list:
    """Los papeles que se le pueden dar a quien ocupa ese puesto."""
    grupo = _GRUPO.get(puesto)
    return [r for r, d in ROLES.items() if d[1] == grupo]


def plan(equipo: Any, estilo: str, cambios: Optional[dict] = None) -> dict:
    """El plan completo: lo del estilo, encima tus órdenes y encima lo cambiado durante el partido."""
    return {'esquina': 'segundo', 'libre': 'directo', 'suben': 1, 'sin_balon': '', 'roles': {}, 'marca': None,
            **base_de(estilo), **limpias(getattr(equipo, 'ordenes', None)), **(cambios or {})}


# ── La cuenta ────────────────────────────────────────────────────────────────
def _cruce(a: dict, d: dict) -> tuple[float, float]:
    """(ocasiones, calidad) que le deja al que ataca con el plan `a` el que defiende con el plan `d`."""
    oc = 0.04 * a['linea'] + 0.03 * a['ritmo']                        # adelantarse y apurar traen más llegadas
    ca = -0.010 * a['ritmo']                                          # pero con prisa se define peor
    oc += -0.03 * d['presion'] + 0.05 * d['presion'] * a['ritmo']     # presionar ahoga al que toca, no al que lanza
    ca += 0.012 * d['linea'] + 0.022 * d['linea'] * a['ritmo']        # balón largo a la espalda / paciencia al encierro
    ca += -0.014 * a['ancho'] * d['ancho']                            # por donde el otro no está
    oc += -0.010 * a['contra'] + 0.018 * d['contra']                  # salir volando es perderla más, y quedar partido
    ca += 0.012 * a['contra'] * (d['linea'] + d['presion'])           # la contra mata al que se vino encima
    oc += -0.055 * d['entradas'] - 0.025 * d['entradas'] * a['contra']   # la pierna fuerte corta, y más a la contra
    ca += -0.012 * a['ancho'] * d['linea']                            # bandas al encerrado, paredes al adelantado
    return oc, ca


def _formacion(equipo: Any) -> str:
    return getattr(getattr(equipo, 'alineacion_activa', None), 'formacion', None) or "4-3-3"


def _sin_balon(equipo: Any, p: dict) -> tuple[float, float]:
    """(ocasiones propias, calidad del rival) por defender con otra formación: más atrás, menos arriba."""
    if not p.get('sin_balon'):
        return 0.0, 0.0
    from alpha_football.formaciones import cuotas
    con, sin = cuotas(_formacion(equipo)), cuotas(p['sin_balon'])
    n = max(-2, min(2, (sin['DEF'] - con['DEF']) + 0.5 * (sin['MED'] - con['MED'])))
    return -0.035 * n, -0.011 * n


def _de_roles(p: dict, rival: dict, once: list) -> tuple[float, float, float]:
    """(ocasiones propias, ocasiones del rival, calidad del rival) que dejan los papeles de los que juegan."""
    oc = oc_r = ca_r = 0.0
    roles = p.get('roles') or {}
    if not roles:
        return 0.0, 0.0, 0.0
    for j in once:
        r = roles.get(llave(j))
        if r is None:
            continue
        pie = max(-1.0, min(1.0, (j.tecnica - 76) / 8))
        if r == 'sube':
            oc += 0.025; ca_r += 0.004
        elif r == 'guarda':
            oc -= 0.015; ca_r -= 0.004
        elif r == 'saca':
            oc += 0.02 * pie - (0.015 if rival['presion'] == 1 and pie < 0.5 else 0.0)
        elif r == 'patea':
            oc -= 0.01; ca_r -= 0.003
        elif r == 'ancla':
            oc -= 0.015; ca_r -= 0.006
        elif r == 'llega':
            oc += 0.01; ca_r += 0.005
        elif r == 'organiza':
            oc += 0.03 * pie
        elif r == 'baja':
            oc += 0.02 * max(0.0, pie)
        elif r == 'espera':
            oc += 0.02 * rival['linea']
        elif r == 'presiona':
            oc_r -= 0.015 + 0.01 * max(0, -rival['ritmo'])
    return oc, oc_r, ca_r


def _tope(x: float, t: float) -> float:
    return max(-t, min(t, x))


def ventajas(eq_a: Any, plan_a: dict, estilo_a: str, once_a: list, eq_d: Any, plan_d: dict, estilo_d: str,
             once_d: list) -> tuple[float, float]:
    """(ocasiones, calidad) de más o de menos con las que ataca `a`, respecto a jugar los dos según su estilo."""
    oc, ca = _cruce(plan_a, plan_d)
    oc0, ca0 = _cruce(base_de(estilo_a), base_de(estilo_d))
    suyo_oc, _ = _sin_balon(eq_a, plan_a)
    _, suyo_ca = _sin_balon(eq_d, plan_d)
    r_oc, _, _ = _de_roles(plan_a, plan_d, once_a)
    _, d_oc, d_ca = _de_roles(plan_d, plan_a, once_d)
    oc += suyo_oc + r_oc + d_oc
    ca += suyo_ca + d_ca + (0.004 if plan_d.get('suben') else 0.0) - 0.004        # suben los centrales: susto atrás
    return _tope(oc - oc0, TOPE_OCASIONES), _tope(ca - ca0, TOPE_CALIDAD)


def gasto(p: dict, estilo: str) -> float:
    """Cuánto más (o menos) se cansa el equipo que con el plan de su estilo."""
    b = base_de(estilo)
    return (1.0 + 0.08 * (p['presion'] - b['presion']) + 0.03 * (p['ritmo'] - b['ritmo'])
            + 0.03 * (p['contra'] - b['contra']))


def tarjetas(p: dict, estilo: str) -> float:
    """Por cuánto se multiplican tus tarjetas según lo fuerte que entras, frente a lo normal de tu estilo."""
    return 1.4 ** (p['entradas'] - base_de(estilo)['entradas'])


def gasto_de(j: Any, p: dict, marcador: Any = None) -> float:
    rol = (p.get('roles') or {}).get(llave(j))
    return (ROLES[rol][4] if rol else 1.0) * (MARCADOR_GASTO if j is marcador else 1.0)


def peso_ataque(j: Any, p: dict) -> float:
    rol = (p.get('roles') or {}).get(llave(j))
    return ROLES[rol][3] if rol else 1.0


def marcado(p: dict, once_rival: list) -> Any:
    """El rival al que el plan le puso perro de presa, si está en la cancha."""
    m = p.get('marca')
    return next((j for j in once_rival if j.nombre_completo == m[1] and j.id == m[0]), None) if m else None


def perro(once: list) -> Any:
    """Quién marca al crack: el que mejor junta defensa, físico y piernas entre defensas y medios."""
    campo = [j for j in once if j.posicion in ('DEF', 'MED')]
    return max(campo, key=lambda j: j.defensa + 0.5 * j.fisico + 0.3 * j.mental) if campo else None


def crack(once: list) -> Any:
    campo = [j for j in once if j.posicion in ('DEL', 'MED')] or once
    return max(campo, key=lambda j: j.ataque + 0.5 * j.tecnica) if campo else None


# ── Comparar planes: lo usan el DT rival y tu segundo entrenador ──────────────
def _necesidad(ventaja: int, minuto: int) -> tuple[float, float]:
    """(cuánto importa atacar, cuánto importa cuidarse) según el marcador y el reloj."""
    apuro = max(0.0, min(1.0, (minuto - 45) / 40))
    if ventaja < 0:
        return 1.0 + 0.8 * apuro, 1.0 - 0.5 * apuro
    if ventaja > 0:
        return 1.0 - 0.5 * apuro, 1.0 + 0.6 * apuro
    return 1.0, 1.0


def valor(yo: tuple, otro: tuple, ventaja: int = 0, minuto: int = 0) -> float:
    """Qué tan bien le va a `yo` contra `otro`; cada uno es (equipo, plan, estilo, once)."""
    ata, cui = _necesidad(ventaja, minuto)
    oc, ca = ventajas(*yo, *otro)
    oc_r, ca_r = ventajas(*otro, *yo)
    v = ata * (oc + PESO_CALIDAD * ca) - cui * (oc_r + PESO_CALIDAD * ca_r)
    v -= 0.25 * (gasto(yo[1], yo[2]) - 1.0) * (1.0 + minuto / 90)        # las piernas también cuentan
    v -= 0.16 * (tarjetas(yo[1], yo[2]) - 1.0)                          # las amarillas suman, y quedarse con diez
    m = marcado(yo[1], otro[3])
    if m is not None:
        v += 0.05 * max(0.0, (m.overall - _media(otro[3])) / 6) - 0.03
    return v


def _media(once: list) -> float:
    return sum(j.overall for j in once) / len(once) if once else 0.0


def opciones(yo: tuple, otro: tuple) -> list:
    """Los cambios posibles de UNA cosa: [{clave: valor}]."""
    p, res = yo[1], []
    for k in PALANCAS:
        res += [{k: v} for v in (p[k] - 1, p[k] + 1) if v in (-1, 0, 1)]
    c = crack(otro[3])
    if marcado(p, otro[3]) is None and c is not None and c.overall >= _media(otro[3]) + 4:
        res.append({'marca': [c.id, c.nombre_completo]})
    from alpha_football.formaciones import FORMACIONES
    actual = _formacion(yo[0])
    for f in ("5-3-2", "4-4-2", "4-3-3"):
        if f in FORMACIONES and f not in (p.get('sin_balon'), actual):
            res.append({'sin_balon': f})
    if p.get('sin_balon'):
        res.append({'sin_balon': ''})
    return res


def ordenadas(yo: tuple, otro: tuple, ventaja: int = 0, minuto: int = 0) -> list:
    """[(mejora, cambio)] de mejor a peor, contra lo que hay ahora."""
    ahora = valor(yo, otro, ventaja, minuto)
    res = [(valor((yo[0], {**yo[1], **c}, yo[2], yo[3]), otro, ventaja, minuto) - ahora, c)
           for c in opciones(yo, otro)]
    return sorted(res, key=lambda x: -x[0])


# ── El DT rival ──────────────────────────────────────────────────────────────
MINUTOS_DT = (24, 46, 58, 70, 81)       # cuándo mira la pizarra
MEJORA_DT = 0.035                       # menos que esto no vale la pena
PROB_LOCURA = 0.12                      # y a veces inventa algo que no está en ningún libreto
_VERBOS = {
    ('linea', 1): "adelanta la línea: quiere jugar en tu cancha", ('linea', 0): "acomoda la línea a media altura",
    ('linea', -1): "mete a todos atrás", ('presion', 1): "manda a morder arriba",
    ('presion', 0): "afloja la presión", ('presion', -1): "deja de presionar y espera",
    ('ritmo', 1): "pide balones largos a la espalda", ('ritmo', 0): "le baja un cambio al ritmo",
    ('ritmo', -1): "pide paciencia y pase corto", ('ancho', 1): "abre la cancha por las bandas",
    ('ancho', 0): "recoge a los extremos", ('ancho', -1): "se cierra y ataca por el centro",
    ('contra', 1): "manda a salir volando apenas la roben", ('contra', 0): "frena un poco las contras",
    ('contra', -1): "pide guardar el balón", ('entradas', 1): "manda a meter la pierna",
    ('entradas', 0): "pide calma en las entradas", ('entradas', -1): "pide no hacer ni una falta",
}


def frase(cambio: dict) -> str:
    """Lo que se ve desde la tribuna cuando un equipo hace ese cambio."""
    k, v = next(iter(cambio.items()))
    if k == 'marca':
        return f"le pone un perro de presa a {v[1]}" if v else "suelta la marca personal"
    if k == 'sin_balon':
        return f"defiende con {v}" if v else "vuelve a su dibujo de siempre al defender"
    return _VERBOS.get((k, v), "mueve la pizarra")


def plan_inicial(equipo: Any, rival: Any, estilo: str, estilo_rival: str, once: list, once_rival: list,
                 calif: Optional[float], semilla: str) -> dict:
    """
    Con qué sale el rival: su estilo, retocado si el DT es bueno (te estudió) y a veces con una rareza.
    Con la misma `semilla` siempre es lo mismo, así el prepartido y el partido cuentan igual.
    """
    azar = random.Random(semilla)
    capaz = 0.5 if calif is None else max(0.15, min(0.9, calif / 100))
    cambios: dict = {}
    otro = (rival, plan(rival, estilo_rival), estilo_rival, once_rival)
    if azar.random() < capaz:
        mejores = ordenadas((equipo, plan(equipo, estilo), estilo, once), otro)
        if mejores and mejores[0][0] >= MEJORA_DT:
            cambios.update(mejores[0][1] if azar.random() < capaz else azar.choice(mejores[:4])[1])
    if azar.random() < PROB_LOCURA:
        cambios.update(azar.choice(opciones((equipo, plan(equipo, estilo, cambios), estilo, once), otro)))
    return cambios


def decidir(yo: tuple, otro: tuple, ventaja: int, minuto: int, capaz: float, azar: Any = random) -> Optional[dict]:
    """El cambio que hace el DT rival en este minuto, o None si se queda igual."""
    if azar.random() >= capaz:
        return None
    lista = ordenadas(yo, otro, ventaja, minuto)
    if azar.random() < PROB_LOCURA:
        return azar.choice(lista)[1]
    buenas = [x for x in lista if x[0] >= MEJORA_DT]
    if not buenas:
        return None
    return buenas[0][1] if azar.random() < capaz else azar.choice(buenas[:3])[1]


# ── El segundo entrenador ────────────────────────────────────────────────────
def lectura(p: dict, estilo: str, once_mio: Optional[list] = None) -> list:
    """Cómo está jugando el rival, en frases cortas y de lo más raro a lo más normal."""
    b = base_de(estilo)
    res = []
    m = marcado(p, once_mio or [])
    if m is not None:
        res.append(f"Tienen un perro de presa sobre {m.nombre_completo}.")
    if p.get('sin_balon'):
        res.append(f"Sin el balón se paran {p['sin_balon']}.")
    textos = {
        'linea': {1: "Juegan con la línea muy arriba.", -1: "Están metidos atrás."},
        'presion': {1: "Presionan como locos la salida.", -1: "Nos dejan tocar tranquilos."},
        'ritmo': {1: "Buscan el balón largo de una.", -1: "Tocan corto y sin afán."},
        'ancho': {1: "Atacan por las bandas.", -1: "Se cierran por el centro."},
        'contra': {1: "Apenas la roban, salen volando.", -1: "La roban y la esconden."},
        'entradas': {1: "Están metiendo la pierna fuerte.", -1: "Entran con guante de seda."},
    }
    raras = [k for k in PALANCAS if p[k] != b[k]]
    for k in raras + [k for k in PALANCAS if k not in raras]:
        if p[k] in textos[k]:
            res.append(textos[k][p[k]])
    return res or ["Juegan a lo suyo, sin nada raro."]


_ORDEN = {
    ('linea', 1): "Adelantemos la línea", ('linea', 0): "Línea a media altura", ('linea', -1): "Metámonos atrás",
    ('presion', 1): "Asfixiémoslos arriba", ('presion', 0): "Presión normal", ('presion', -1): "Esperémoslos",
    ('ritmo', 1): "Balón largo a la espalda", ('ritmo', 0): "Ritmo normal", ('ritmo', -1): "Paciencia y pase corto",
    ('ancho', 1): "Abramos la cancha", ('ancho', 0): "Ancho normal", ('ancho', -1): "Ataquemos por dentro",
    ('contra', 1): "A robar y salir volando", ('contra', 0): "Contras solo si hay espacio",
    ('contra', -1): "Guardemos el balón", ('entradas', 1): "A meter la pierna",
    ('entradas', 0): "Entradas normales", ('entradas', -1): "Ni una falta más",
}


def _porque(cambio: dict, p: dict, mio: dict) -> str:
    k, v = next(iter(cambio.items()))
    sube = k in PALANCAS and v > mio[k]           # pasar a «media» puede ser subir o bajar
    if k == 'marca':
        return "es el que les hace todo"
    if k == 'sin_balon':
        return "cuidamos mejor la espalda" if v else "así nos falta gente arriba"
    if k == 'ritmo':
        if sube:
            return "tienen la espalda libre" if p['linea'] > 0 else "así les saltamos la presión" if p['presion'] > 0 \
                else "hay que llegar más"
        return "al que se encierra se le abre con paciencia" if p['linea'] < 0 else "no nos sirve correr tanto"
    if k == 'linea':
        if sube:
            return "no tienen quién nos gane la espalda" if p['ritmo'] <= 0 else "necesitamos llegar más"
        return "nos están buscando la espalda" if p['ritmo'] > 0 else "toca cuidar esto"
    if k == 'presion':
        if sube:
            return "tocan corto y se ponen nerviosos" if p['ritmo'] < 0 else "no los dejemos pensar"
        return "nos saltan con el balón largo" if p['ritmo'] > 0 else "hay que guardar piernas"
    if k == 'ancho':
        if v * p['ancho'] < 0:
            return "por ahí no están cubriendo"
        if v * p['linea'] < 0:
            return "al encerrado se le entra por las bandas" if v > 0 else "una pared los deja sin espalda"
        return "por donde vamos nos esperan"
    if k == 'contra':
        if sube:
            return "se vinieron encima y dejaron espacio atrás" if p['linea'] + p['presion'] > 0 else "hay que lastimarlos"
        return "nos están cortando las salidas" if p['entradas'] > 0 else "cada balón perdido nos parte"
    if k == 'entradas':
        if sube:
            return "hay que cortarles la contra" if p['contra'] > 0 else "están jugando muy cómodos"
        return "nos vamos a quedar con diez"
    return "nos conviene"


def consejos(yo: tuple, otro: tuple, ventaja: int = 0, minuto: int = 0, n: int = 2) -> list:
    """
    [{'cambio', 'titulo', 'porque', 'mejora'}] lo que más nos ayudaría ahora, de verdad según el motor. `mejora` es
    1 a 3 (cuánto pesa). Vacío = vamos bien así.
    """
    res, vistas = [], set()
    for mejora, cambio in ordenadas(yo, otro, ventaja, minuto):
        k, v = next(iter(cambio.items()))
        if mejora < 0.015 or len(res) >= n:
            break
        if k in vistas:
            continue
        vistas.add(k)
        titulo = (f"Perro de presa a {v[1]}" if k == 'marca' else
                  (f"Defendamos con {v}" if v else "Defendamos con el dibujo de siempre") if k == 'sin_balon' else
                  _ORDEN[(k, v)])
        res.append({'cambio': cambio, 'titulo': titulo, 'porque': _porque(cambio, otro[1], yo[1]),
                    'mejora': 3 if mejora >= 0.09 else 2 if mejora >= 0.045 else 1})
    return res


def puede_dolerles(yo: tuple, otro: tuple, n: int = 2) -> list:
    """Para el prepartido: lo que PODRÍA hacerles daño (lo que espera el cuerpo técnico, sin garantías)."""
    return [f"{c['titulo']}: {c['porque']}." for c in consejos(yo, otro, n=n)]


# ── El partido y el prepartido ───────────────────────────────────────────────
def preparar(ctx: Any, local: Any, visitante: Any, lado_user: Optional[str]) -> None:
    """Pone en el ctx el plan con el que sale el rival del user. Nunca lanza."""
    if lado_user not in ('l', 'v'):
        return
    try:
        amb = ctx.ambiente
        lado = 'v' if lado_user == 'l' else 'l'
        yo, otro = (local, visitante) if lado == 'l' else (visitante, local)
        calif = ((amb.dt.get(lado) if amb is not None else None) or ('', None))[1]
        clave = getattr(amb, 'clave', '') or f"{local.nombre}|{visitante.nombre}"
        ctx.planes[lado] = plan_inicial(yo, otro, yo.estilo_dt, otro.estilo_dt, ctx.en_cancha[lado],
                                        ctx.en_cancha[lado_user], calif, f"plan|{clave}")
        ctx.bonos.clear()
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"El rival sale sin plan propio: {e}")


def previa(local: Any, visitante: Any, lado_user: str, ambiente: Any) -> dict:
    """Lo que el cuerpo técnico espera del rival: {'lectura': [...], 'puede_doler': [...]}. Es el mismo plan con
    el que saldrá, salvo que cambies tus órdenes antes del pitazo (te está mirando)."""
    from alpha_football.engine import _once_titular
    from alpha_football.partido_ctx import nuevo_estado
    ctx = nuevo_estado(local, visitante, _once_titular(local), _once_titular(visitante),
                       auto_l=lado_user != 'l', auto_v=lado_user != 'v')
    ctx.ambiente = ambiente
    preparar(ctx, local, visitante, lado_user)
    return banca(ctx, local, visitante, lado_user, 0, 0)


def banca(ctx: Any, local: Any, visitante: Any, lado_user: str, ventaja: int, minuto: int) -> dict:
    """El segundo entrenador: {'lectura': cómo juegan ellos, 'consejos': qué cambiar, 'puede_doler': en frases}."""
    from alpha_football.engine import _lado_plan
    otro = 'v' if lado_user == 'l' else 'l'
    mio, suyo = (local, visitante) if lado_user == 'l' else (visitante, local)
    yo, el = _lado_plan(ctx, lado_user, mio), _lado_plan(ctx, otro, suyo)
    lista = consejos(yo, el, ventaja, minuto)
    return {'lectura': lectura(el[1], el[2], yo[3]), 'consejos': lista,
            'puede_doler': [f"{c['titulo']}: {c['porque']}." for c in lista]}


def aplicar(equipo: Any, cambio: dict) -> None:
    """Pone una orden (de un consejo o de la pantalla) en tu equipo. Si queda igual que la de tu estilo, se borra."""
    ordenes = {**limpias(getattr(equipo, 'ordenes', None)), **cambio}
    b = base_de(getattr(equipo, 'estilo_dt', ''))
    equipo.ordenes = {k: v for k, v in ordenes.items()
                      if not (k in PALANCAS and v == b[k]) and v not in ('', None) and v != {}}


CAMBIO_AMARILLA_DESDE = 30      # antes de este minuto nadie gasta un cambio por una amarilla
CAMBIOS_MAX = 5


def cambio_sugerido(ctx, equipo, lado: str, minuto: int, hechos: int = 0) -> Optional[dict]:
    """El cambio que pide el segundo entrenador: saca a uno con las piernas en rojo o con amarilla, y mete al mejor
    fresco para ese puesto. {'sale', 'entra', 'porque'} o None si nadie lo necesita (o nadie sirve para entrar)."""
    from alpha_football import posiciones as P
    from alpha_football.energia import UMBRAL_AMARILLO, UMBRAL_ROJO
    from alpha_football.engine import _energia_hoy, suplentes_disponibles
    from alpha_football.partido_ctx import clave
    if hechos >= CAMBIOS_MAX:
        return None
    piden = []
    for j in ctx.en_cancha.get(lado, []):
        puesto = ctx.puestos.get(clave(j)) or P.puesto_de(j)
        if puesto == 'POR':
            continue
        piernas = max(0.0, min(100.0, _energia_hoy(ctx, j, minuto)))
        fundido = piernas < UMBRAL_ROJO
        amarilla = ctx.amarillas.get(clave(j), 0) > 0 and minuto >= CAMBIO_AMARILLA_DESDE
        if fundido or amarilla:                       # el que más barre es el que más arriesga la segunda
            urge = (100 - piernas if fundido else 0) + (0 if not amarilla else 65 if j.posicion in ('DEF', 'MED') else 50)
            piden.append((urge, j, puesto, piernas, fundido, amarilla))
    sups = [(j, _energia_hoy(ctx, j, 0)) for j in suplentes_disponibles(ctx, lado, equipo) if j.posicion != 'POR'] if piden else []
    for _u, sale, puesto, piernas, fundido, amarilla in sorted(piden, key=lambda x: -x[0]):
        def vale(x, puesto=puesto):
            return x[0].overall * P.rendimiento(x[0], puesto) * min(1.0, x[1] / UMBRAL_AMARILLO)
        entra = max((x for x in sups if x[1] > piernas), key=vale, default=None)
        if entra is None or vale(entra) < sale.overall * P.rendimiento(sale, puesto) * (.8 if fundido else .87):
            continue                                  # peor el remedio
        porque = (f"Tiene amarilla y está fundido: {piernas:.0f} %" if fundido and amarilla else
                  f"No da más: le queda {piernas:.0f} % de energía" if fundido else "Tiene amarilla: otra y nos quedamos con uno menos")
        return {'sale': sale, 'entra': entra[0], 'porque': porque + "."}
    return None
