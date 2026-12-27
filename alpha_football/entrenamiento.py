# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Entrenamientos personalizados. Sin pygame y solo para TU club (la IA juega con el
plan automático, que no cambia nada: por eso no cuesta tiempo).
- Plan general: un enfoque por línea (POR, DEF, MED, DEL).
- Plan especial: hasta MAX_ESPECIALES jugadores aprenden un atributo, un puesto o un rasgo.
- Calendario: semana de 7 días (lunes a domingo); los días de partido no se entrena.

El crecimiento normal sigue saliendo de desarrollo.py (partidos y cierre de temporada). Aquí solo se
aplica la DIFERENCIA con la semana Equilibrada (suave = 0, fuerte suma, descanso resta), así que con
el plan automático nada se cuenta dos veces. Única excepción: el extra de los jóvenes (PLUS_JUVENIL).
Se guarda en datos_carrera['entrenamiento']; dias.avanzar_dia llama a pasar_dia() cada día.
"""
from __future__ import annotations

import logging
import random
from datetime import date, timedelta

from alpha_football import calendario as CAL, desarrollo as DES, forma as FO, posiciones as P

logger = logging.getLogger(__name__)

LINEAS = ('POR', 'DEF', 'MED', 'DEL')
ENFOQUES = {'auto': "Automático", 'ataque': "Ataque", 'defensa': "Defensa", 'fisico': "Físico",
            'tecnica': "Técnica", 'mental': "Mental"}
INTENSIDADES = ('descanso', 'suave', 'fuerte')
NOMBRE_INTENSIDAD = {'descanso': "Descanso", 'suave': "Suave", 'fuerte': "Fuerte"}
DIAS_SEMANA = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")

_D, _S, _F = INTENSIDADES
SEMANAS = {'tranquila': ("Tranquila", (_S, _S, _D, _S, _S, _D, _D)),
           'equilibrada': ("Equilibrada", (_F, _S, _D, _F, _S, _S, _D)),
           'a_muerte': ("A muerte", (_F, _F, _F, _F, _F, _F, _S))}
SEMANA_AUTO = 'equilibrada'

# Efectos por día de entrenamiento (respecto de la semana equilibrada)
PROGRESO_DIA = {_D: -0.012, _S: 0.0, _F: 0.012}     # × factor de edad de desarrollo.py
EDAD_JUVENIL = 23                                    # los pollos que entrenan crecen de más (meta: 2-3 por temporada)
PLUS_JUVENIL = 0.014                                 # progreso extra por día suave o fuerte, si aún tienen techo
ENERGIA_DIA = {_D: 4.0, _S: 0.0, _F: -4.0}          # se suma a la recuperación normal del día
ENERGIA_PISO = 40.0                                  # entrenar nunca baja de aquí
PROGRESO_MINIMO = -1.0                               # tope de lo que se puede "desentrenar"
ALFA_RITMO = 0.15                                    # memoria del ritmo (media móvil de días fuertes)
PROB_LESION_FUERTE = 0.0004                          # por jugador y día fuerte
MULT_SOBRECARGA = 3.0                                # con el ritmo pasado de FO.RITMO_FUERTE
MAX_DIAS_LESION = 28
MAX_FUERTES = 3                                      # más de estos por semana: aviso
MAX_SEGUIDOS = 2                                     # más fuertes seguidos: aviso

# Plan general: cada tantos días un punto pasa al atributo del enfoque (la media no cambia)
DIAS_ENFOQUE = 60

# Plan especial
MAX_ESPECIALES = 3
DIAS_APRENDER = 90                                   # atributo o rasgo; el puesto, según lo cerca que esté (P.dias_curso)
PUNTOS_ATRIBUTO = 3                                  # uno por cada tercio del plan
RASGOS = {'regateador': "Regateador", 'lider': "Líder", 'rustico': "Rústico",
          'pulmon_de_hierro': "Pulmón de hierro"}

TEXTOS_LESION = (
    "{j} se lesionó entrenando: quiso hacer una chilena contra un cono. Baja: {t}.",
    "{j} pisó un balón en el calentamiento. El balón está bien; él no. Baja: {t}.",
    "{j} se rompió celebrando un gol en el picadito. Baja: {t}.",
    "{j} dijo «yo a las pesas no les tengo miedo». Las pesas tampoco a él. Baja: {t}.",
)
TEXTOS_APRENDIDO = (
    "{j} terminó el curso de {o}. Hubo diploma, foto y empanadas.",
    "{j} ya domina {o}. O eso dice; el domingo lo comprobamos.",
    "{j} completó su plan de {o}. Los conos piden vacaciones.",
)


# --- Estado ───────────────────────────────────────────────────────────────────

def datos(estado: dict) -> dict:
    """El bloque guardado, completo y saneado (partidas viejas: plan automático)."""
    dc = estado.setdefault('datos_carrera', {})
    d = dc.get('entrenamiento')
    if not isinstance(d, dict):
        d = dc['entrenamiento'] = {}
    lineas = d.get('lineas') if isinstance(d.get('lineas'), dict) else {}
    d['lineas'] = {lin: lineas.get(lin) if lineas.get(lin) in ENFOQUES else 'auto' for lin in LINEAS}
    sem = d.get('semana')
    if not (isinstance(sem, list) and len(sem) == 7 and all(x in INTENSIDADES for x in sem)):
        d['semana'] = list(SEMANAS[SEMANA_AUTO][1])
    if not isinstance(d.get('cuida'), list):         # días en que el preparador afloja solo si viene partido
        d['cuida'] = list(range(7)) if d['semana'] == list(SEMANAS[SEMANA_AUTO][1]) else []
    d['especiales'] = [p for p in d.get('especiales') or [] if _plan_valido(p)][:MAX_ESPECIALES]
    d['dias_enfoque'] = int(d.get('dias_enfoque', 0) or 0)
    if not isinstance(d.get('semilla'), int):
        d['semilla'] = random.SystemRandom().randrange(10 ** 9)   # azar propio: no mueve el del juego
    return d


def _plan_valido(p) -> bool:
    try:
        validos = {'atributo': DES.ATRIBUTOS_BASE, 'puesto': P.PUESTOS, 'rasgo': RASGOS}[p['tipo']]
        return p['objetivo'] in validos and 'jugador' in p and int(p['dias']) >= 0
    except Exception:
        return False


def _jugadores(estado: dict) -> list:
    return list(getattr(estado.get('mi_equipo'), 'jugadores', []) or [])


def _buscar(estado: dict, plan: dict):
    return next((j for j in _jugadores(estado)
                 if j.id == plan['jugador'] and j.nombre_completo == plan.get('nombre')), None)


def _foco(j, enfoque: str) -> None:
    """Deja en el jugador el enfoque de su línea: desarrollo.subir_media lo respeta al subirlo."""
    if not isinstance(j.forma_datos, dict):
        j.forma_datos = {}
    if enfoque in DES.ATRIBUTOS_BASE:
        j.forma_datos['foco'] = enfoque
    else:
        j.forma_datos.pop('foco', None)


# --- Plan general ─────────────────────────────────────────────────────────────

def fijar_linea(estado: dict, linea: str, enfoque: str) -> bool:
    if linea not in LINEAS or enfoque not in ENFOQUES:
        return False
    datos(estado)['lineas'][linea] = enfoque
    for j in _jugadores(estado):
        if j.posicion == linea:
            _foco(j, enfoque)
    return True


def _mover_punto(j, destino: str) -> None:
    """+1 al atributo `destino` y -1 al más alto de los demás."""
    if getattr(j, destino) >= 99:
        return
    origen = max((a for a in DES.ATRIBUTOS_BASE if a != destino), key=lambda a: getattr(j, a))
    setattr(j, origen, getattr(j, origen) - 1)
    setattr(j, destino, getattr(j, destino) + 1)


# --- Calendario ───────────────────────────────────────────────────────────────

def _hoy(estado: dict) -> date:
    from alpha_football import dias
    return dias.hoy(estado) if dias.activo(estado) else CAL.hoy(estado)


def _dias_de_partido(estado: dict) -> set:
    return {e['fecha'] for e in CAL.eventos_user(estado)}


def intensidad_del(estado: dict, fecha: date, partidos: Optional[set] = None) -> str:
    """Lo que se entrena ese día: el plan; con la semana Equilibrada, lo fuerte de los dos días antes de un partido
    pasa a suave. El día que se toca a mano se respeta tal cual."""
    d, w = datos(estado), fecha.weekday()
    if d['semana'][w] == _F and w in d['cuida'] and _cerca(fecha, partidos if partidos is not None else _dias_de_partido(estado)):
        return _S
    return d['semana'][w]


def _cerca(fecha: date, partidos: set) -> int:
    """1 si mañana hay partido, 2 si es pasado mañana, 0 si no."""
    return next((k for k in (1, 2) if fecha + timedelta(days=k) in partidos), 0)


def _piernas(j, intensidad: str, cerca: int) -> None:
    """Apunta cómo llega al partido (energia.piernas): fuerte la víspera pesa 1 y dos días antes la mitad; descansar la
    víspera lo deja fresco."""
    antes = float(j.forma_datos.pop('piernas', 0) or 0) if cerca == 1 else 0.0
    j.forma_datos.pop('piernas', None)
    suma = {_F: 1.0 if cerca == 1 else 0.5, _D: -1.0 if cerca == 1 else 0.0}.get(intensidad, 0.0) if cerca else 0.0
    total = max(-1.0, min(1.0, antes + suma))
    if total:
        j.forma_datos['piernas'] = total


def aviso_vispera(estado: dict) -> str:
    """Aviso si lo que viene deja las piernas pesadas para el próximo partido ('' si no)."""
    partidos = _dias_de_partido(estado)
    h = _hoy(estado)
    proximo = min((f for f in partidos if h < f <= h + timedelta(days=7)), default=None)
    for k, texto in ((1, "un día antes"), (2, "dos días antes")):
        f = proximo - timedelta(days=k) if proximo else None
        if f and f > h and f not in partidos and intensidad_del(estado, f, partidos) == _F:
            return f"El {DIAS_SEMANA[f.weekday()]} hay fuerte {texto} del partido: llegarán con las piernas pesadas."
    return ""


def semana(estado: dict) -> list:
    """Los 7 días desde hoy: [{'dia': 0..6 (0 = lunes), 'nombre', 'fecha', 'intensidad', 'partido'}]."""
    partidos, h = _dias_de_partido(estado), _hoy(estado)
    out = []
    for k in range(7):
        f = h + timedelta(days=k)
        w = f.weekday()
        out.append({'dia': w, 'nombre': DIAS_SEMANA[w], 'fecha': f, 'intensidad': intensidad_del(estado, f, partidos),
                    'partido': f in partidos})
    return out


def cambiar_dia(estado: dict, dia: int, intensidad: str) -> bool:
    """Cambia ese día de la semana (0 = lunes). False si no es válido o si cae en partido."""
    if intensidad not in INTENSIDADES or not any(x['dia'] == dia and not x['partido'] for x in semana(estado)):
        return False
    d = datos(estado)
    d['semana'][dia] = intensidad
    d['cuida'] = [x for x in d['cuida'] if x != dia]
    return True


def aplicar_semana(estado: dict, clave: str) -> bool:
    if clave not in SEMANAS:
        return False
    d = datos(estado)
    d['semana'] = list(SEMANAS[clave][1])
    d['cuida'] = list(range(7)) if clave == SEMANA_AUTO else []
    return True


def semana_actual(estado: dict) -> str:
    """Clave de la semana lista que está puesta ('' si la armaste a mano)."""
    plan = datos(estado)['semana']
    return next((k for k, (_n, s) in SEMANAS.items() if list(s) == plan), '')


def aviso_sobrecarga(estado: dict) -> str:
    """Texto del aviso ('' si la semana es sana)."""
    plan = datos(estado)['semana']
    seguidos = maximo = 0
    for x in plan + plan:                          # la semana se repite: domingo pega con lunes
        seguidos = seguidos + 1 if x == _F else 0
        maximo = max(maximo, min(seguidos, 7))
    if plan.count(_F) > MAX_FUERTES or maximo > MAX_SEGUIDOS:
        return "Sobrecarga: el médico ya está calentando la camilla."
    return ""


# --- Plan especial ────────────────────────────────────────────────────────────

def texto_objetivo(tipo: str, objetivo: str) -> str:
    if tipo == 'atributo':
        return ENFOQUES[objetivo].lower()
    if tipo == 'puesto':
        return P.PUESTOS[objetivo][0].lower()
    return RASGOS[objetivo].lower()


def opciones_especial(j) -> list:
    """Lo que ese jugador puede aprender: [(tipo, objetivo)]."""
    out = [('atributo', a) for a in DES.ATRIBUTOS_BASE if getattr(j, a) < 99]
    natural, sec = P.puesto_de(j), list(j.puestos_sec or [])
    if natural != 'POR' and len(sec) < P.MAX_SECUNDARIOS:
        out += [('puesto', p) for p in P.PUESTOS if p not in (natural, 'POR') and p not in sec]
    if not j.rasgo:
        out += [('rasgo', r) for r in RASGOS]
    return out


def dias_de(j, tipo: str, objetivo: str) -> int:
    """Lo que dura ese curso para ese jugador."""
    return P.dias_curso(j, objetivo) if tipo == 'puesto' else DIAS_APRENDER


def _total(plan: dict) -> int:
    """Los días del curso; los empezados en versiones anteriores siguen a 90."""
    try:
        return max(1, int(plan.get('total') or DIAS_APRENDER))
    except (TypeError, ValueError):
        return DIAS_APRENDER


def pedir_especial(estado: dict, j, tipo: str, objetivo: str) -> tuple:
    """(True/False, mensaje para mostrar). Si el jugador ya tenía plan, lo cambia y empieza de cero."""
    planes = datos(estado)['especiales']
    if j not in _jugadores(estado):
        return False, "Ese señor no es de tu plantilla."
    if (tipo, objetivo) not in opciones_especial(j):
        return False, "Eso no lo puede aprender, ni con tutoriales."
    previo = next((p for p in planes if _buscar(estado, p) is j), None)
    if previo is None and len(planes) >= MAX_ESPECIALES:
        return False, f"Solo hay profes para {MAX_ESPECIALES} a la vez."
    if previo is not None:
        planes.remove(previo)
    planes.append({'jugador': j.id, 'nombre': j.nombre_completo, 'tipo': tipo, 'objetivo': objetivo, 'dias': 0,
                   'total': dias_de(j, tipo, objetivo)})
    return True, f"{j.nombre_completo} empieza a estudiar {texto_objetivo(tipo, objetivo)}."


def quitar_especial(estado: dict, j) -> bool:
    planes = datos(estado)['especiales']
    previo = next((p for p in planes if _buscar(estado, p) is j), None)
    if previo is None:
        return False
    planes.remove(previo)
    return True


def especiales(estado: dict) -> list:
    """Para la pantalla: [{'jugador', 'tipo', 'objetivo', 'texto', 'dias', 'total', 'avance' 0..1}]."""
    out = []
    for p in datos(estado)['especiales']:
        j = _buscar(estado, p)
        if j is not None:
            out.append({'jugador': j, 'tipo': p['tipo'], 'objetivo': p['objetivo'],
                        'texto': texto_objetivo(p['tipo'], p['objetivo']), 'dias': p['dias'],
                        'total': _total(p), 'avance': min(1.0, p['dias'] / _total(p))})
    return out


def _subir_atributo(j, atributo: str) -> None:
    """+1 al atributo; en el techo de potencial se compensa bajando otro (la media no lo pasa)."""
    if getattr(j, atributo) >= 99:
        return
    techo = max(j.overall, DES._potencial_perezoso(j, random.Random(j.id)))
    setattr(j, atributo, getattr(j, atributo) + 1)
    if j.overall > techo:
        otro = max((a for a in DES.ATRIBUTOS_BASE if a != atributo), key=lambda a: getattr(j, a))
        setattr(j, otro, getattr(j, otro) - 1)


def _avanzar_especial(j, plan: dict) -> bool:
    """Un día de estudio. True cuando termina."""
    plan['dias'] = int(plan['dias']) + 1
    tipo, objetivo = plan['tipo'], plan['objetivo']
    if tipo == 'atributo' and plan['dias'] % (DIAS_APRENDER // PUNTOS_ATRIBUTO) == 0:
        _subir_atributo(j, objetivo)
        _revalorar(j)
    if plan['dias'] < _total(plan):
        return False
    if tipo == 'puesto':
        P.aprender(j, objetivo)
    elif tipo == 'rasgo' and not j.rasgo:
        from alpha_football.energia import BONUS_RASGO_RES
        if objetivo == 'lider':
            from alpha_football import capitan
            capitan.aprende(j)
        j.rasgo = objetivo
        j.resistencia = max(1, min(99, j.resistencia + BONUS_RASGO_RES.get(objetivo, 0)))
    return True


def _revalorar(j) -> None:
    try:
        from alpha_football.market import calcular_valor
        j.valor = calcular_valor(j)
    except Exception as e:
        logger.error(f"entrenamiento: no se pudo recalcular el valor de {j.apellido}: {e}")


# --- El día ───────────────────────────────────────────────────────────────────

def _entrenar(j, intensidad: str, azar: random.Random) -> int:
    """Efectos de un día en un jugador sano. Devuelve los días de baja si se lesionó (0 si no)."""
    from alpha_football.energia import dias_con_clinica, duracion_lesion, factor_lesion
    ritmo = float(j.forma_datos.get('ritmo', 0.0) or 0.0)
    ritmo += ALFA_RITMO * ((intensidad == _F) - ritmo)
    j.forma_datos['ritmo'] = round(ritmo, 4)
    delta = ENERGIA_DIA[intensidad]
    if delta > 0:
        j.energia = min(100.0, j.energia + delta)
    elif delta < 0:
        j.energia = max(min(j.energia, ENERGIA_PISO), j.energia + delta)

    avance = PROGRESO_DIA[intensidad] * DES._factor_progreso_edad(j.edad)
    if intensidad != _D and j.edad <= EDAD_JUVENIL:
        avance += PLUS_JUVENIL
    if avance > 0:
        avance *= getattr(j, 'f_campo', 1.0)          # ciudad deportiva: el campo de entrenamiento
    if avance:
        techo = DES._potencial_perezoso(j, azar)
        if avance < 0 or j.overall < techo:
            j.progreso_desarrollo = max(PROGRESO_MINIMO, round(j.progreso_desarrollo + avance, 4))
        subio = False
        while j.progreso_desarrollo >= 1.0:
            j.progreso_desarrollo = round(j.progreso_desarrollo - 1.0, 4)
            if j.overall < techo:
                DES.subir_media(j, azar)
                subio = True
        if subio:
            _revalorar(j)

    if intensidad != _F:
        return 0
    prob = PROB_LESION_FUERTE * factor_lesion(j.energia) * getattr(j, 'f_clinica_prob', 1.0)
    if ritmo >= FO.RITMO_FUERTE:
        prob *= MULT_SOBRECARGA
    if azar.random() >= prob:
        return 0
    j.lesion_dias = dias_con_clinica(j, min(MAX_DIAS_LESION, duracion_lesion(azar)))
    return j.lesion_dias


def pasar_dia(estado: dict, fecha: date) -> int:
    """El entrenamiento de ese día (nada si hay partido). Devuelve los correos enviados."""
    partidos = _dias_de_partido(estado)
    if fecha in partidos:
        return 0
    from alpha_football import correo as C
    from alpha_football.energia import texto_lesion
    d = datos(estado)
    intensidad, cerca = intensidad_del(estado, fecha, partidos), _cerca(fecha, partidos)
    club = getattr(estado.get('mi_equipo'), 'id', '')
    correos = 0
    d['dias_enfoque'] += 1
    toca_enfoque = d['dias_enfoque'] >= DIAS_ENFOQUE
    if toca_enfoque:
        d['dias_enfoque'] = 0

    for j in _jugadores(estado):
        enfoque = d['lineas'].get(j.posicion, 'auto')
        _foco(j, enfoque)
        _piernas(j, intensidad, cerca)
        if j.lesion_dias > 0:
            continue
        azar = random.Random(f"entreno|{d['semilla']}|{fecha.isoformat()}|{club}|{j.id}|{j.apellido}")
        if toca_enfoque and enfoque != 'auto' and intensidad != _D:
            _mover_punto(j, enfoque)
        baja = _entrenar(j, intensidad, azar)
        if baja:
            texto = azar.choice(TEXTOS_LESION).format(j=j.nombre_completo, t=texto_lesion(baja))
            C.enviar(estado, 'medico', f"Lesión en el entrenamiento: {j.nombre_completo}", texto,
                     C.accion('team_screen', "VER DIRECCIÓN DE EQUIPO"), jugador=j)
            correos += 1

    for plan in list(d['especiales']):
        j = _buscar(estado, plan)
        if j is None:                              # se fue del club
            d['especiales'].remove(plan)
        elif j.lesion_dias == 0 and _avanzar_especial(j, plan):
            d['especiales'].remove(plan)
            azar = random.Random(f"curso|{d['semilla']}|{fecha.isoformat()}|{j.id}")
            objetivo = texto_objetivo(plan['tipo'], plan['objetivo'])
            C.enviar(estado, 'cantera', f"Curso aprobado: {j.nombre_completo}",
                     azar.choice(TEXTOS_APRENDIDO).format(j=j.nombre_completo, o=objetivo),
                     C.accion('team_screen', "VER DIRECCIÓN DE EQUIPO"), jugador=j)
            correos += 1
    return correos
