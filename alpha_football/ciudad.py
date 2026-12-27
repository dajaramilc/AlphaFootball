# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ciudad deportiva (lógica, sin pygame)
Diez instalaciones de nivel 1 a 5 en el club del user. Se guardan en datos_carrera['ciudad'][club] (solo JSON):
  ref    nivel con el que el club ya contaba: lo que daban sus cifras de siempre (depende de prestigio y tamaño)
  nivel  nivel actual (solo sube, con obras)
  obras  hasta MAX_OBRAS a la vez; avanzan con los días del calendario
  ramas  especialidad elegida en el nivel 3 y en el 5: {k: {'3': 'a', '5': 'b'}}
  encargados  quién manda en cada una: {k: persona}; sin encargado todo funciona igual
  estrenos    obras terminadas que la pantalla aún no inauguró
  sucesos, adornos  ver ciudad_sucesos.py

Lo que pide la directiva vive en datos_carrera['objetivo_ciudad'] (directiva.py); aquí se elige y se mide.

Todos los efectos se miden contra `ref`: un club sin obras juega y cobra exactamente como antes. El
mantenimiento también: solo se paga por los niveles construidos encima de `ref`.
La máquina no construye: se asume que cada club tiene la ciudad de su prestigio, que ya está metida en sus
plantillas y presupuestos, así que no cuesta nada calcularla.
"""
from __future__ import annotations

import logging
import random
from datetime import date
from typing import Optional

from alpha_football.ciudad_datos import (APELLIDOS_ENCARGADO, BUENOS, MALOS, NIVEL_PAREJA, NOMBRES_ENCARGADO, PAREJAS,
                                         RAMAS)

logger = logging.getLogger(__name__)

NIVEL_MIN, NIVEL_MAX = 1, 5
MAX_OBRAS = 2
ORDEN_VIEJO = ('estadio', 'entrenamiento', 'academia', 'clinica', 'gimnasio', 'tienda', 'ojeadores')
ORDEN = ORDEN_VIEJO + ('residencia', 'analisis', 'plaza')

# nombre, corto, qué hace, peso del costo y del mantenimiento, nombre de cada nivel
INSTALACIONES = {
    'estadio': {'nombre': "Estadio", 'peso': 1.4,
                'hace': "Más aforo: más taquilla y un empujón cuando juegas en casa.",
                'niveles': ("Potrero con caseta", "Tribuna de madera", "Estadio de barrio", "Estadio techado",
                            "Coliseo de gala")},
    'entrenamiento': {'nombre': "Campo de entrenamiento", 'peso': 1.0,
                      'hace': "Los jugadores mejoran más rápido al entrenar y al jugar.",
                      'niveles': ("Lote con dos piedras", "Media cancha", "Cancha reglamentaria",
                                  "Dos canchas y gradería", "Centro de alto nivel")},
    'academia': {'nombre': "Academia", 'peso': 1.0,
                 'hace': "La cantera trae pelados mejores y con más techo.",
                 'niveles': ("Escuelita de barrio", "Casa de juveniles", "Colegio de fútbol", "Campus juvenil",
                             "La fábrica de cracks")},
    'clinica': {'nombre': "Clínica", 'peso': 0.7,
                'hace': "Lesiones menos frecuentes y más cortas.",
                'niveles': ("Carpa con botiquín", "Consultorio", "Clínica deportiva", "Centro médico",
                            "Hospital con helipuerto")},
    'gimnasio': {'nombre': "Gimnasio", 'peso': 0.7,
                 'hace': "La plantilla recupera energía más rápido.",
                 'niveles': ("Llanta y dos tarros", "Cuartico de pesas", "Gimnasio", "Gimnasio con bóveda",
                             "Spa de campeones")},
    'tienda': {'nombre': "Tienda y museo", 'peso': 0.9,
               'hace': "Vende más camisetas y saca más a los patrocinadores.",
               'niveles': ("Carrito de camisetas", "Tiendita", "Tienda oficial", "Tienda y museo",
                           "Templo del hincha")},
    'ojeadores': {'nombre': "Red de ojeadores", 'peso': 0.6,
                  'hace': "El ojeador informa más seguido y afina mejor el talento joven.",
                  'niveles': ("Un señor con binóculos", "Torre de observación", "Oficina con mapa",
                              "Central con antena", "Radar mundial")},
    'residencia': {'nombre': "Residencia y comedor", 'peso': 0.7,
                   'hace': "Cada semana le sube la moral al que anda bajoneado.",
                   'niveles': ("Carpa y olla común", "Casa de huéspedes", "Residencia con comedor", "Hotel del club",
                               "Hotel con chef propio")},
    'analisis': {'nombre': "Sala de análisis", 'peso': 0.6,
                 'hace': "Estudia al próximo rival, da una pequeña ventaja y hace más certero a tu segundo entrenador.",
                 'niveles': ("Un televisor prestado", "Cuarto de videos", "Sala con pizarra", "Centro de datos",
                             "Cerebro del club")},
    'plaza': {'nombre': "Plaza del hincha", 'peso': 0.6,
              'hace': "La previa deja plata y la gente contenta calma a la directiva.",
              'niveles': ("Esquina con empanadas", "Parquecito", "Plaza con tarima", "Bulevar del hincha",
                          "Gran plaza con fuente")},
}
AFORO = (1_500, 9_000, 22_000, 42_000, 75_000)

COSTO_NIVEL = {2: 0.05, 3: 0.08, 4: 0.12, 5: 0.16}     # × ingresos base del club × peso
DIAS_OBRA = {
    'estadio': {2: 90, 3: 150, 4: 230, 5: 320},
    **{k: {2: 50, 3: 75, 4: 110, 5: 150} for k in ('entrenamiento', 'academia', 'tienda', 'residencia')},
    **{k: {2: 40, 3: 60, 4: 90, 5: 125} for k in ('clinica', 'gimnasio')},
    **{k: {2: 25, 3: 40, 4: 60, 5: 90} for k in ('ojeadores', 'analisis', 'plaza')},
}
MANTENIMIENTO = 0.004                                   # por temporada, por nivel extra, × base × peso

PASO_TAQUILLA = 0.12
PASO_EMPUJE = 0.01
PASO_DESARROLLO = 0.08
PASO_LESION_DIAS = 0.10
PASO_LESION_PROB = 0.07
PASO_RECUPERACION = 0.06
PASO_CAMISETAS = 0.10
PASO_PATROCINIO = 0.04
PASO_JOYA = 0.20
PASO_POTENCIAL_OJEADOR = 0.25
PASO_RINDE = 0.004              # sala de análisis: en casa y fuera
PASO_PLAZA = 0.03               # taquilla de la previa
MORAL_OBJETIVO = 70             # la residencia levanta hasta aquí, no más
CONFIANZA_OBJETIVO = 70         # y la plaza, la confianza hasta aquí
DIAS_INFORME_OJEADOR = (None, 75, 60, 45, 30)           # por nivel extra: cada cuántos días rehace la lista

# efecto: de qué instalaciones sale y cuánto da cada nivel extra
PASOS = {
    'taquilla': (('estadio', PASO_TAQUILLA), ('plaza', PASO_PLAZA)), 'empuje': (('estadio', PASO_EMPUJE),),
    'rinde': (('analisis', PASO_RINDE),), 'desarrollo': (('entrenamiento', PASO_DESARROLLO),),
    'recuperacion': (('gimnasio', PASO_RECUPERACION),), 'lesion_dias': (('clinica', -PASO_LESION_DIAS),),
    'lesion_prob': (('clinica', -PASO_LESION_PROB),), 'camisetas': (('tienda', PASO_CAMISETAS),),
    'patrocinio': (('tienda', PASO_PATROCINIO),), 'ojo': (('ojeadores', PASO_POTENCIAL_OJEADOR),),
    'moral': (('residencia', 1),), 'confianza': (('plaza', 1),), 'desarrollo_u21': (),
}
CORTES_RAMA = (3, 5)
RAMA_FRAC = 0.25                                        # cambiar de especialidad: 1/4 de lo que costó ese nivel
SUELDO_ENCARGADO = 0.0015                               # al año, × ingresos base × peso de la instalación
FINIQUITO = 0.25

CONFIANZA_AYUDA, AYUDA_FRAC = 75, 0.25                  # directiva contenta: paga 1/4 de una obra al año
PROB_RETRASO = 0.12
CAPATAZ = "Don Ramiro, el capataz"
EXCUSAS = (
    "El cemento llegó, pero llegó llorando: se nos mojó en el camino. Van {d} más.",
    "El maestro de obra se fue a ver un partido de la selección del barrio y volvió tres días después. {d} más.",
    "Encontramos un balón enterrado desde 1962. Lo estamos tratando como patrimonio. {d} más.",
    "La grúa se enamoró del poste de luz y no quiere soltarlo. {d} más, mientras conversan.",
    "Los ladrillos vinieron en talla pequeña. Ya pedimos los de adulto. {d} más.",
    "Un perro se apropió de la mezcladora y negociamos con él a punta de salchichón. {d} más.",
)


# --- estado ───────────────────────────────────────────────────────────────────

def _dc(estado: dict) -> dict:
    return estado.setdefault('datos_carrera', {})


def nombre_club(estado: dict) -> str:
    return str(getattr(estado.get('mi_equipo'), 'nombre', '') or '')


def _division(estado: dict) -> tuple:
    liga = estado.get('liga')
    return str(getattr(liga, 'tipo', '') or ''), int(getattr(liga, 'division', 1) or 1)


def nivel_de_prestigio(equipo, tipo: str, division: int) -> int:
    """Nivel típico (1-4) de un club por su prestigio (estrellas), su división y lo que mueve su liga."""
    estrellas = float(getattr(equipo, 'estrellas', 3.0) or 3.0)
    n = int(estrellas + 0.5) - 1
    try:
        from alpha_football.mercado_ia import _rango
        if _rango(tipo or 'betplay', 1)[1] <= 15_000_000:     # ligas de chequera corta
            n -= 1
    except Exception as e:
        logger.error(f"ciudad: no se pudo medir la liga {tipo}: {e}")
    if int(division or 1) == 2:
        n -= 1
    return max(1, min(NIVEL_MAX - 1, n))


def niveles_de_club(equipo, tipo: str, division: int) -> dict:
    """La ciudad con la que arranca ese club, siempre la misma: la suya (data/ciudades_clubes.py) o, si no tiene, la de su
    prestigio con una instalación mejor que las demás y otra descuidada. Nunca llega al nivel máximo: siempre queda por construir."""
    nombre = str(getattr(equipo, 'nombre_original', '') or getattr(equipo, 'nombre', '') or '')
    from alpha_football.data.ciudades_clubes import ALIAS, CIUDADES
    propia = CIUDADES.get(ALIAS.get(nombre, nombre))
    if propia:
        base, *cambios = propia.split()
    else:
        base = nivel_de_prestigio(equipo, tipo, division)
        buena, mala = random.Random(f"ciudad|{nombre}").sample(ORDEN_VIEJO, 2)       # las tres nuevas, siempre en el nivel de su prestigio
        cambios = ['+' + buena, '-' + mala]
    out = {k: int(base) for k in ORDEN}
    for c in cambios:
        out[c[1:]] += 1 if c[0] == '+' else -1
    out = {k: max(NIVEL_MIN, min(NIVEL_MAX - 1, v)) for k, v in out.items()}
    puestas = (getattr(equipo, 'extras', None) or {}).get('obras') or {}      # las del editor mandan
    out.update({k: _nivel_valido(v, out[k]) for k, v in puestas.items() if k in out})
    return out


def nivel_general(niveles: dict) -> int:
    """El nivel de la ciudad entera, de 1 a 5: el promedio de sus instalaciones."""
    return int(sum(niveles.values()) / max(1, len(niveles)) + .5)


def _niveles_iniciales(estado: dict) -> dict:
    return niveles_de_club(estado.get('mi_equipo'), *_division(estado))


def _nivel_valido(v, defecto: int) -> int:
    try:
        return max(NIVEL_MIN, min(NIVEL_MAX, int(v)))
    except (TypeError, ValueError):
        return defecto


def asegurar(estado: dict) -> Optional[dict]:
    """La ciudad del club del user (la crea si no existe: partidas viejas, club nuevo). None sin club."""
    mi = estado.get('mi_equipo')
    if mi is None or estado.get('liga') is None:
        return None
    todas = _dc(estado).get('ciudad')
    if not isinstance(todas, dict):
        todas = _dc(estado)['ciudad'] = {}
    c = todas.get(nombre_club(estado))
    if not isinstance(c, dict):
        c = todas[nombre_club(estado)] = {}
    if not c:
        c['propia'] = True                              # ya nace con la suya
    ref, niv = c.get('ref'), c.get('nivel')
    if not isinstance(ref, dict) or not isinstance(niv, dict) or any(k not in ref or k not in niv for k in ORDEN):
        base = _niveles_iniciales(estado)
        ref = ref if isinstance(ref, dict) else {}
        niv = niv if isinstance(niv, dict) else {}
        c['ref'] = {k: _nivel_valido(ref.get(k, base[k]), base[k]) for k in ORDEN}
        c['nivel'] = {k: _nivel_valido(niv.get(k, c['ref'][k]), c['ref'][k]) for k in ORDEN}
    obras = c.get('obras')
    if not isinstance(obras, list) or any(not _obra_valida(o) for o in obras):
        c['obras'] = [o for o in (obras if isinstance(obras, list) else []) if _obra_valida(o)]
    for clave, tipo in (('ramas', dict), ('encargados', dict), ('estrenos', list), ('adornos', list)):
        if not isinstance(c.get(clave), tipo):
            c[clave] = tipo()
    if not c.get('propia'):
        _poner_al_dia(estado, c)
    return c


def _poner_al_dia(estado: dict, c: dict) -> None:
    """Una sola vez, a las partidas de antes de que cada club tuviera su ciudad: lo que nunca se tocó sube al nivel que ese club
    tiene hoy, con su punto de partida (no da ventaja ni sube el mantenimiento). Lo construido, en obra o pedido se queda igual."""
    c['propia'] = True
    dc = _dc(estado)
    oc = dc.get('objetivo_ciudad') if isinstance(dc.get('objetivo_ciudad'), dict) else {}
    viejo = c.get('pedido') if isinstance(c.get('pedido'), dict) else {}
    quietas = {o['k'] for o in c['obras']} | {oc.get('k'), viejo.get('k')}
    for k, n in _niveles_iniciales(estado).items():
        if k not in quietas and c['nivel'][k] == c['ref'][k] < n:
            c['ref'][k] = c['nivel'][k] = n
    if oc.get('tipo') in ('medio', 'pareja') and not oc.get('cumplido'):      # se medían con los niveles de antes: se pide otro
        dc.pop('objetivo_ciudad')


def _obra_valida(o) -> bool:
    return (isinstance(o, dict) and o.get('k') in ORDEN and isinstance(o.get('a'), int)
            and isinstance(o.get('total'), int) and o['total'] > 0 and isinstance(o.get('hechos'), int))


def nivel(estado: dict, k: str) -> int:
    c = asegurar(estado)
    return c['nivel'][k] if c else 1


def nivel_analisis(estado: dict) -> int:
    """El nivel de la Sala de análisis para tu segundo entrenador. Sin ciudad (torneos, retos), uno intermedio. Nunca falla."""
    try:
        c = asegurar(estado) if estado.get('match_mode') != 'amistoso' else None
        return int(c['nivel']['analisis']) if c else 3
    except Exception as e:
        logger.debug(f"ciudad: sin sala de análisis: {e}")
        return 3


def nivel_ref(estado: dict, k: str) -> int:
    c = asegurar(estado)
    return c['ref'][k] if c else 1


def extra(estado: dict, k: str) -> int:
    """Niveles por encima de lo que el club ya tenía. 0 = todo como siempre. Nunca falla."""
    try:
        c = ((estado.get('datos_carrera') or {}).get('ciudad') or {}).get(nombre_club(estado))
        if not c:
            return 0                 # sin ciudad todavía: nada construido
        return max(0, int(c['nivel'].get(k, 1)) - int(c['ref'].get(k, c['nivel'].get(k, 1))))     # las nuevas no están en partidas viejas
    except Exception as e:
        logger.error(f"ciudad: no se pudo leer {k}: {e}")
        return 0


def _datos(estado: dict) -> dict:
    """La ciudad tal como está guardada, sin crearla."""
    c = ((estado.get('datos_carrera') or {}).get('ciudad') or {}).get(nombre_club(estado))
    return c if isinstance(c, dict) else {}


def _liga_de(estado: dict, equipo) -> tuple:
    """(liga, división) del club; ('', 1) si no juega en ninguna de la partida."""
    nombre = getattr(equipo, 'nombre', None)
    ligas = [estado.get('liga')]
    for mapa in ('primera_division', 'segunda_division'):
        ligas += list((estado.get(mapa) or {}).values())
    for lg in ligas:
        if any(e.nombre == nombre for e in getattr(lg, 'equipos', None) or []):
            return str(getattr(lg, 'tipo', '') or ''), int(getattr(lg, 'division', 1) or 1)
    return '', 1


def nivel_estadio(estado: Optional[dict], equipo) -> int:
    """Nivel (1 a 5) del estadio de ese club: el tuyo, el de tu ciudad; el de los demás, con el que arranca la suya."""
    try:
        estado = estado or {}
        n = None
        if estado.get('mi_equipo') is not None and equipo.nombre == nombre_club(estado):
            n = (_datos(estado).get('nivel') or {}).get('estadio')
            if n is None and estado.get('liga') is not None:
                n = _niveles_iniciales(estado)['estadio']
        if n is None:
            tipo, division = _liga_de(estado, equipo)
            if not tipo:                            # invitado de copa o amistoso: solo se le conocen las estrellas
                n = int(float(getattr(equipo, 'estrellas', 3.0) or 3.0) + 0.5) - 1
            else:
                n = niveles_de_club(equipo, tipo, division)['estadio']
        return max(1, min(NIVEL_MAX, int(n)))
    except Exception as e:
        logger.error(f"ciudad: no se pudo medir el estadio: {e}")
        return 3


def talla_estadio(estado: Optional[dict], equipo) -> str:
    """Cómo se dibuja la casa de ese club: 'p' (cancha de barrio), 'm' (una sola grada) o '' (el estadio grande).
    Sale de `nivel_estadio`. Nunca falla."""
    if equipo is None:
        return ''
    return {1: 'p', 2: 'm'}.get(nivel_estadio(estado, equipo), '')


def media_bandeja(estado: dict) -> float:
    obra = next((o for o in _datos(estado).get('obras', []) if o.get('k') == 'estadio'), None)
    return 0.5 if obra and obra['hechos'] * 2 >= obra['total'] else 0.0


def suma(estado: dict, efecto: str) -> float:
    """Todo lo que la ciudad le agrega a un efecto: niveles construidos, especialidades, encargados y parejas.
    0 sin nada de eso."""
    try:
        c = _datos(estado)
        if not c:
            return 0.0
        total = sum(paso * (extra(estado, k) + _rasgo(c, k, 'nivel', 0.0)) for k, paso in PASOS.get(efecto, ()))
        if efecto == 'taquilla':
            total += PASO_TAQUILLA * media_bandeja(estado)
        for k, elegidas in (c.get('ramas') or {}).items():
            for corte, letra in elegidas.items():
                if int(c['nivel'].get(k, 1)) >= int(corte):
                    total += RAMAS[k][letra]['da'].get(efecto, 0)
        for e in (c.get('encargados') or {}).values():
            total += BUENOS.get(e.get('bueno'), {}).get('da', {}).get(efecto, 0)
        for p in PAREJAS:
            if efecto in p['da'] and estado_pareja(estado, p) == 'activa':
                total += p['da'][efecto]
        return total
    except Exception as e:
        logger.error(f"ciudad: no se pudo sumar {efecto}: {e}")
        return 0.0


def factor(estado: dict, efecto: str) -> float:
    """Multiplicador de un efecto para el club del user (1.0 sin obras). El empuje en casa ya trae el análisis."""
    return 1.0 + suma(estado, efecto) + (suma(estado, 'rinde') if efecto == 'empuje' else 0.0)


ATRIBUTOS_JUGADOR = (('f_campo', 'desarrollo'), ('f_gimnasio', 'recuperacion'),
                     ('f_clinica_prob', 'lesion_prob'), ('f_clinica_dias', 'lesion_dias'))


def desmarcar(equipo) -> None:
    for j in getattr(equipo, '_ciudad_marcados', None) or []:
        for attr, _e in ATRIBUTOS_JUGADOR:
            j.__dict__.pop(attr, None)
    if equipo is not None:
        equipo.__dict__.pop('_ciudad_marcados', None)


def marcar(estado: dict) -> None:
    """Pone en los jugadores del user (atributos que no se guardan) lo que les da la ciudad: así energía,
    entrenamiento y desarrollo, que solo reciben al jugador, lo ven. Sin obras no pone nada."""
    try:
        mi = estado.get('mi_equipo')
        if mi is None:
            return
        desmarcar(mi)
        valores = [(a, factor(estado, e)) for a, e in ATRIBUTOS_JUGADOR]
        joven = factor(estado, 'desarrollo_u21')
        if joven == 1.0 and all(v == 1.0 for _a, v in valores):
            return
        for j in mi.jugadores:
            for a, v in valores:
                setattr(j, a, v)
            if int(getattr(j, 'edad', 25) or 25) < 21:
                j.f_campo *= joven
        mi._ciudad_marcados = list(mi.jugadores)
    except Exception as e:
        logger.error(f"ciudad: no se pudieron aplicar las instalaciones a la plantilla: {e}")


# --- dinero ───────────────────────────────────────────────────────────────────

def _base(estado: dict) -> int:
    from alpha_football.finanzas import base_ingresos
    return base_ingresos(estado.get('mi_equipo'), *_division(estado))


def _redondo(v: float) -> int:
    return max(10_000, int(round(v / 10_000.0)) * 10_000)


def costo(estado: dict, k: str) -> int:
    """Precio de subir `k` un nivel (0 si ya está en el máximo)."""
    n = nivel(estado, k) + 1
    if n > NIVEL_MAX:
        return 0
    return _redondo(_base(estado) * COSTO_NIVEL[n] * INSTALACIONES[k]['peso'] * _rasgo(_datos(estado), k, 'costo', 1.0))


def dias(estado: dict, k: str) -> int:
    n = nivel(estado, k) + 1
    if n > NIVEL_MAX:
        return 0
    return int(round(DIAS_OBRA[k][n] * _rasgo(_datos(estado), k, 'dias', 1.0)))


def texto_duracion(dias: int) -> str:
    if dias < 60:
        return f"{dias} día{'s' if dias != 1 else ''}"
    if dias < 365:
        meses = dias // 30
        return f"{meses} meses"
    anos, resto = divmod(dias, 365)
    meses = resto // 30
    texto = f"{anos} año{'s' if anos != 1 else ''}"
    return texto + (f" y {meses} mes{'es' if meses != 1 else ''}" if meses else '')


def mantenimiento_de(estado: dict, k: str, niveles_extra: int) -> int:
    if niveles_extra <= 0:
        return 0
    return _redondo(_base(estado) * MANTENIMIENTO * INSTALACIONES[k]['peso'] * niveles_extra
                    * _rasgo(_datos(estado), k, 'mant', 1.0))


def sueldos_encargados(estado: dict) -> int:
    return sum(int(e.get('sueldo', 0) or 0) for e in (_datos(estado).get('encargados') or {}).values())


def mantenimiento_anual(estado: dict) -> int:
    """Lo que cuesta al año mantener lo construido (lo heredado ya va en los gastos de siempre) y los encargados."""
    try:
        return sum(mantenimiento_de(estado, k, extra(estado, k)) for k in ORDEN) + sueldos_encargados(estado)
    except Exception as e:
        logger.error(f"ciudad: no se pudo calcular el mantenimiento: {e}")
        return 0


def cobrar_mantenimiento(estado: dict, jornadas: int) -> int:
    """La cuota de mantenimiento de una jornada (finanzas.procesar_jornada). Devuelve lo cobrado."""
    cuota = mantenimiento_anual(estado) // max(1, int(jornadas))
    if cuota > 0:
        from alpha_football import finanzas as F
        mi = estado['mi_equipo']
        mi.balance = int(mi.balance) - cuota
        jornada = int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1)
        F.registrar(estado, 'mantenimiento', cuota, concepto=f"Mantenimiento de la ciudad · jornada {jornada}")
    return cuota


def ayuda_directiva(estado: dict, k: str) -> int:
    """Lo que la directiva pondría para la obra de `k` hoy (0 si no está contenta o ya ayudó este año)."""
    from alpha_football.directiva import confianza
    c = asegurar(estado)
    if c is None or confianza(estado) < CONFIANZA_AYUDA or c.get('ayuda_temporada') == _temporada(estado):
        return 0
    return min(_redondo(costo(estado, k) * AYUDA_FRAC), costo(estado, k) // 2) if costo(estado, k) else 0


# --- obras ────────────────────────────────────────────────────────────────────

def _temporada(estado: dict) -> int:
    return int(estado.get('temporada', 1) or 1)


def hoy(estado: dict) -> date:
    from alpha_football import calendario as CAL, dias as D
    return D.hoy(estado) if D.activo(estado) else CAL.hoy(estado)


def obra_de(estado: dict, k: str) -> Optional[dict]:
    c = asegurar(estado)
    return next((o for o in c['obras'] if o['k'] == k), None) if c else None


def dias_restantes(obra: dict) -> int:
    return max(0, int(obra['total']) - int(obra['hechos']))


def puede_construir(estado: dict, k: str) -> tuple:
    """(se puede, por qué no)."""
    c = asegurar(estado)
    if c is None or k not in ORDEN:
        return False, "No hay club."
    if obra_de(estado, k):
        return False, "Ya está en obra. Paciencia."
    if c['nivel'][k] >= NIVEL_MAX:
        return False, "Ya está al máximo. No hay más que pedir."
    if len(c['obras']) >= MAX_OBRAS:
        return False, f"Ya hay {MAX_OBRAS} obras: el capataz no se parte en tres."
    from alpha_football import rescate as _RES
    bloqueo = _RES.motivo_bloqueo_obra(estado)
    if bloqueo:
        return False, bloqueo
    saldo = int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0)
    falta = costo(estado, k) - ayuda_directiva(estado, k) - saldo
    if falta > 0:
        return False, f"No alcanza: faltan {dinero(falta)}."
    return True, ""


def dinero(v: int) -> str:
    v = int(v)
    s = '−' if v < 0 else ''
    v = abs(v)
    if v >= 1_000_000:
        return f"{s}${v / 1_000_000:.1f}M"
    return f"{s}${round(v / 1000)}K"


def construir(estado: dict, k: str) -> tuple:
    """Paga y arranca la obra. (ok, mensaje para la pantalla)."""
    try:
        ok, motivo = puede_construir(estado, k)
        if not ok:
            return False, motivo
        from alpha_football import finanzas as F
        c, mi = asegurar(estado), estado['mi_equipo']
        precio, ayuda, total = costo(estado, k), ayuda_directiva(estado, k), dias(estado, k)
        a = c['nivel'][k] + 1
        nombre = INSTALACIONES[k]['nombre']
        azar = random.Random(f"obra|{nombre_club(estado)}|{_temporada(estado)}|{k}|{a}")
        prob = PROB_RETRASO * _rasgo(c, k, 'retraso', 1.0)
        retraso = int(round(total * azar.uniform(0.15, 0.30))) if azar.random() < prob else 0
        mi.balance = int(mi.balance) - precio + ayuda
        F.registrar(estado, 'obras', precio, concepto=f"Obra: {nombre} nivel {a}")
        if ayuda:
            F.registrar(estado, 'directiva', ayuda, concepto=f"La directiva ayuda con la obra: {nombre}")
            c['ayuda_temporada'] = _temporada(estado)
        c['obras'].append({'k': k, 'a': a, 'total': total, 'hechos': 0, 'ultimo': hoy(estado).isoformat(),
                           'costo': precio, 'retraso': retraso, 'avisado': False})
        c['empezadas'] = int(c.get('empezadas', 0) or 0) + 1
        extra_txt = f" La directiva puso {dinero(ayuda)}." if ayuda else ""
        return True, f"¡Obra en marcha! {nombre} nivel {a}: {texto_duracion(total)}.{extra_txt}"
    except Exception as e:
        logger.error(f"ciudad: no se pudo empezar la obra de {k}: {e}", exc_info=True)
        return False, "No se pudo empezar la obra."


def _correo(estado: dict, remitente: str, asunto: str, cuerpo: str, firma: Optional[str] = None) -> None:
    from alpha_football import correo as C
    C.enviar(estado, remitente, asunto, cuerpo, C.accion('ciudad_screen', "VER LA CIUDAD"), firma=firma)


def _terminar(estado: dict, c: dict, obra: dict) -> None:
    k, a = obra['k'], obra['a']
    c['nivel'][k] = _nivel_valido(a, c['nivel'][k])
    c['obras'] = [o for o in c['obras'] if o is not obra]
    c['estrenos'] = [x for x in c['estrenos'] if x.get('k') != k][-3:] + [{'k': k, 'a': c['nivel'][k]}]
    info = INSTALACIONES[k]
    como = info['niveles'][c['nivel'][k] - 1]
    _correo(estado, 'club', f"Obra terminada: {info['nombre']}",
            f"Se cortó la cinta: {info['nombre']} ya es nivel {a} («{como}»). {info['hace']}"
            + (" Ya puede elegir su especialidad." if a in CORTES_RAMA else ""), CAPATAZ)
    if a >= 4 or k == 'estadio':       # las obras grandes salen en el periódico
        try:
            from alpha_football import estadios, noticias
            mi = estado['mi_equipo']
            noticias.publicar(estado, 'club',
                              noticias.titular(f"{mi.nombre} estrena obra: {como.lower()}",
                                               f"{mi.nombre} estrena obra", "Se estrena obra"),
                              f"El club entregó la obra de su {info['nombre'].lower()} (nivel {a}: {como}) tras {texto_duracion(obra['total'])}. "
                              "El alcalde quiso salir en la foto y salió, de espaldas.",
                              importancia=4 if a >= NIVEL_MAX else 3, equipos=[mi],
                              **(estadios.lamina_noticia(estado, mi, c['nivel'][k]) if k == 'estadio' else {}))
        except Exception as e:
            logger.error(f"ciudad: no se pudo publicar la noticia de la obra: {e}")


def _avanzar_obras(estado: dict, c: dict) -> None:
    if not c['obras']:
        return
    h = hoy(estado)
    for obra in list(c['obras']):
        try:
            antes = date.fromisoformat(obra.get('ultimo') or h.isoformat())
        except ValueError:
            antes = h
        hechos_antes = obra['hechos']
        total_antes = obra['total']
        obra['ultimo'] = h.isoformat()
        obra['hechos'] += max(0, min(400, (h - antes).days))
        d = int(obra.get('retraso', 0) or 0)
        if d > 0 and not obra.get('avisado') and obra['hechos'] * 2 >= obra['total']:
            obra['total'] += d
            obra['avisado'] = True
            excusa = random.Random(f"excusa|{obra['k']}|{obra['a']}|{nombre_club(estado)}").choice(EXCUSAS)
            _correo(estado, 'club', f"Retraso en la obra: {INSTALACIONES[obra['k']]['nombre']}",
                    excusa.format(d=texto_duracion(d)), CAPATAZ)
        if obra['k'] == 'estadio':
            avisos = obra.get('hitos', [p for p in (25, 50, 75) if hechos_antes * 100 >= total_antes * p])
            frases = ("Ya va un cuarto: la grúa pidió abono de temporada.",
                      "Vamos por la mitad: abrimos la primera bandeja. Traiga bufanda.",
                      "Tres cuartos listos: hasta el cemento celebra los goles.")
            for p, frase in zip((25, 50, 75), frases):
                if p not in avisos and obra['hechos'] * 100 >= obra['total'] * p:
                    _correo(estado, 'club', f"Estadio: {p}% de obra", frase, CAPATAZ)
                    avisos.append(p)
            obra['hitos'] = avisos
        if obra['hechos'] >= obra['total']:
            _terminar(estado, c, obra)


# --- especialidades ───────────────────────────────────────────────────────────

def rama_de(estado: dict, k: str, corte: int) -> Optional[str]:
    """La letra elegida ('a' / 'b') en ese corte, o None."""
    v = ((_datos(estado).get('ramas') or {}).get(k) or {}).get(str(corte))
    return v if v in ('a', 'b') else None


def ramas_dibujo(estado: dict, k: str) -> str:
    """Las letras elegidas, en orden de corte: '', 'a', 'ab'…"""
    return ''.join(rama_de(estado, k, n) or '' for n in CORTES_RAMA if nivel(estado, k) >= n)


def corte_libre(estado: dict, k: str) -> Optional[int]:
    """El corte alcanzado con obras propias que espera especialidad (la primera vez es gratis)."""
    return next((n for n in CORTES_RAMA if nivel_ref(estado, k) < n <= nivel(estado, k)
                 and rama_de(estado, k, n) is None), None)


def corte_actual(estado: dict, k: str) -> Optional[int]:
    """El corte que se elige o se cambia hoy: el que espera o, si no hay, el más alto alcanzado."""
    return corte_libre(estado, k) or next((n for n in reversed(CORTES_RAMA) if n <= nivel(estado, k)), None)


def costo_rama(estado: dict, k: str, corte: int) -> int:
    """Gratis al estrenar el nivel; cambiarla, o montarla en un nivel heredado, se paga."""
    if rama_de(estado, k, corte) is None and nivel_ref(estado, k) < corte:
        return 0
    return _redondo(_base(estado) * COSTO_NIVEL[corte] * INSTALACIONES[k]['peso'] * RAMA_FRAC)


def elegir_rama(estado: dict, k: str, corte: int, letra: str) -> tuple:
    c = asegurar(estado)
    if c is None or k not in RAMAS or letra not in RAMAS[k] or corte not in CORTES_RAMA or c['nivel'][k] < corte:
        return False, "Todavía no se puede elegir."
    if rama_de(estado, k, corte) == letra:
        return False, "Ya tiene esa especialidad."
    precio, mi = costo_rama(estado, k, corte), estado['mi_equipo']
    if precio > int(mi.balance):
        return False, f"No alcanza: cuesta {dinero(precio)}."
    nombre = RAMAS[k][letra]['nombre']
    if precio:
        from alpha_football import finanzas as F
        mi.balance = int(mi.balance) - precio
        F.registrar(estado, 'obras', precio, concepto=f"Especialidad: {nombre}")
    c['ramas'].setdefault(k, {})[str(corte)] = letra
    marcar(estado)
    return True, f"{INSTALACIONES[k]['nombre']}: {nombre}. {RAMAS[k][letra]['dice']}."


# --- parejas ──────────────────────────────────────────────────────────────────

def estado_pareja(estado: dict, p: dict) -> str:
    """'activa', 'heredada' (el club ya las traía así: va en sus cifras de siempre) o 'falta'."""
    c = _datos(estado)
    n, r = c.get('nivel') or {}, c.get('ref') or {}
    if min(int(n.get(p['a'], 1)), int(n.get(p['b'], 1))) < NIVEL_PAREJA:
        return 'falta'
    return 'heredada' if min(int(r.get(p['a'], 1)), int(r.get(p['b'], 1))) >= NIVEL_PAREJA else 'activa'


def pareja_de(k: str) -> dict:
    return next(p for p in PAREJAS if k in (p['a'], p['b']))


# --- encargados ───────────────────────────────────────────────────────────────

def _rasgo(c: dict, k: str, clave: str, defecto: float) -> float:
    """Lo que el encargado de `k` le hace a `clave` (multiplica; 'nivel' se suma)."""
    e = (c.get('encargados') or {}).get(k)
    if not isinstance(e, dict):
        return defecto
    v = defecto
    for tabla, cual in ((BUENOS, 'bueno'), (MALOS, 'malo')):
        x = tabla.get(e.get(cual), {}).get(clave)
        if x is not None:
            v = v + x if clave == 'nivel' else v * x
    return v


def encargado(estado: dict, k: str) -> Optional[dict]:
    c = asegurar(estado)
    e = c['encargados'].get(k) if c else None
    return e if isinstance(e, dict) else None


def candidatos(estado: dict, k: str) -> list:
    """Tres aspirantes al puesto; cambian cada mitad de temporada. No repiten a los ya contratados."""
    liga = estado.get('liga')
    mitad = int(getattr(liga, 'jornada_actual', 1) or 1) * 2 > int(getattr(liga, 'num_jornadas', 22) or 22)
    azar = random.Random(f"encargado|{nombre_club(estado)}|{_temporada(estado)}|{mitad}|{k}")
    usados = {e.get('nombre') for e in (_datos(estado).get('encargados') or {}).values()}
    # un experto no se notaría en la academia ni en la residencia: allá solo cuentan los niveles enteros
    buenos = azar.sample(sorted(b for b in BUENOS if b != 'experto' or k not in ('academia', 'residencia')), 3)
    out = []
    while len(out) < 3:
        nombre = f"{azar.choice(NOMBRES_ENCARGADO)} {azar.choice(APELLIDOS_ENCARGADO)}"
        malo = azar.choice(sorted(MALOS)) if azar.random() < .55 else None
        # nada de rasgos que se anulan: el rápido lento o el tacaño botaratas
        if (buenos[len(out)], malo) in (('rapido', 'lento'), ('ahorrador', 'gastador'), ('ahorrador', 'caro'),
                                        ('ordenado', 'despistado')):
            malo = None
        sueldo = _redondo(_base(estado) * SUELDO_ENCARGADO * INSTALACIONES[k]['peso'] * (.8 if malo else 1.25))
        if nombre in usados:
            continue
        usados.add(nombre)
        out.append({'id': azar.randrange(10 ** 6), 'nombre': nombre, 'bueno': buenos[len(out)], 'malo': malo,
                    'sueldo': sueldo, 'desde': _temporada(estado)})
    return out


def finiquito(estado: dict, k: str) -> int:
    e = encargado(estado, k)
    return int(int(e.get('sueldo', 0)) * FINIQUITO) if e else 0


def contratar(estado: dict, k: str, persona: dict) -> tuple:
    c = asegurar(estado)
    if c is None or k not in ORDEN:
        return False, "No hay club."
    adios, mi = finiquito(estado, k), estado['mi_equipo']
    if adios > int(mi.balance):
        return False, f"Despedir al de ahora cuesta {dinero(adios)}. No alcanza."
    if adios:
        from alpha_football import finanzas as F
        mi.balance = int(mi.balance) - adios
        F.registrar(estado, 'mantenimiento', adios, concepto=f"Finiquito de {encargado(estado, k)['nombre']}")
    c['encargados'][k] = dict(persona)
    marcar(estado)
    return True, f"{persona['nombre']} toma las llaves: {INSTALACIONES[k]['nombre']}."


# --- lo que pide la directiva (directiva.definir_objetivo_ciudad) ─────────────

def nivel_medio(estado: dict) -> float:
    return sum(nivel(estado, k) for k in ORDEN) / len(ORDEN)


def pedido(estado: dict) -> Optional[dict]:
    """La instalación concreta que la directiva quiere ver subir y sin cumplir ({'k', 'a'}), o None."""
    oc = _dc(estado).get('objetivo_ciudad')
    if (isinstance(oc, dict) and oc.get('k') in ORDEN and not oc.get('cumplido')
            and oc.get('temporada') == _temporada(estado) and oc.get('club') == nombre_club(estado)):
        return {'k': oc['k'], 'a': int(oc.get('meta', 0) or 0)}
    return None


def _de_nivel(k: str, a: int) -> dict:
    return {'tipo': 'nivel', 'k': k, 'meta': a, 'texto': f"{INSTALACIONES[k]['nombre']} en nivel {a}"}


def crear_objetivo(estado: dict, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Lo que la directiva pide esta temporada: siempre algo, y siempre pagable con la mitad de lo que hoy sobra
    en caja. Un pedido activo de una partida vieja se convierte en este objetivo."""
    c = asegurar(estado)
    if c is None:
        return None
    viejo = c.pop('pedido', None)
    c.pop('pedido_temporada', None)
    if isinstance(viejo, dict) and viejo.get('estado') == 'activo' and viejo.get('k') in ORDEN:
        return _de_nivel(viejo['k'], _nivel_valido(viejo.get('a'), c['nivel'][viejo['k']] + 1))
    azar = rng or random.Random(f"objetivo-ciudad|{nombre_club(estado)}|{_temporada(estado)}")
    saldo = int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0)
    obj = _dc(estado).get('objetivo')
    bolsillo = 0.5 * max(0, saldo - int((obj or {}).get('saldo_minimo', 0) or 0))
    liga = estado.get('liga')
    tarde = int(getattr(liga, 'jornada_actual', 1) or 1) > 0.6 * int(getattr(liga, 'num_jornadas', 22) or 22)
    libres = [k for k in ORDEN if c['nivel'][k] < NIVEL_MAX and not obra_de(estado, k)]
    pagables = sorted((k for k in libres if costo(estado, k) <= bolsillo), key=lambda k: (c['nivel'][k], costo(estado, k)))
    hay_cupo = len(c['obras']) < MAX_OBRAS
    opciones = []                                       # (peso, objetivo)
    if pagables and hay_cupo:
        k = azar.choice(pagables[:3])                   # lo más descuidado
        opciones.append((40, _de_nivel(k, c['nivel'][k] + 1)))
        opciones.append((12, {'tipo': 'obra', 'meta': 1, 'texto': "Poner en marcha una obra nueva",
                              'hechas': int(c.get('empezadas', 0) or 0)}))
        baratas = sorted(costo(estado, k) for k in pagables)
        if len(baratas) > 1 and sum(baratas[:2]) <= bolsillo and not c['obras'] and not tarde:
            meta = round(nivel_medio(estado) + 0.2, 1)
            opciones.append((16, {'tipo': 'medio', 'meta': meta,
                                  'texto': f"Llegar a {meta:.1f} de nivel medio".replace('.', ',')}))
        for p in PAREJAS:
            faltan = [k for k in (p['a'], p['b']) if c['nivel'][k] < NIVEL_PAREJA]
            if (faltan and not tarde and len(c['obras']) + len(faltan) <= MAX_OBRAS and all(k in pagables and c['nivel'][k] == NIVEL_PAREJA - 1 for k in faltan)
                    and sum(costo(estado, k) for k in faltan) <= bolsillo):
                opciones.append((16, {'tipo': 'pareja', 'meta': NIVEL_PAREJA, 'pareja': p['id'],
                                      'texto': f"Completar la pareja «{p['nombre']}»"}))
                break
    n = len(c['encargados'])
    if n < len(ORDEN):
        meta = min(len(ORDEN), n + 2)
        opciones.append((20, {'tipo': 'encargados', 'meta': meta, 'desde': n, 'texto': f"Tener {meta} encargados en la ciudad"}))
    if not opciones:
        return {'tipo': 'conservar', 'meta': n, 'texto': f"Conservar a los {n} encargados"}
    return azar.choices([o for _p, o in opciones], [p for p, _o in opciones])[0]


def avance_objetivo(estado: dict, oc: dict, al_cierre: bool = False) -> tuple:
    """(fracción 0..1, cómo vas). Al cierre, una obra pedida que ya está en marcha cuenta como hecha."""
    c = asegurar(estado)
    if c is None:
        return 0.0, ""
    en_obra = {o['k']: o for o in c['obras']}

    def lleva(k, a):                                    # 0..1 hacia el nivel a
        if c['nivel'][k] >= a:
            return 1.0
        o = en_obra.get(k)
        if o and o['a'] >= a:
            return 1.0 if al_cierre else min(.99, o['hechos'] / max(1, o['total']))
        return 0.0
    t, meta = oc.get('tipo'), oc.get('meta') or 0
    if t == 'nivel':
        k = oc['k']
        f = lleva(k, int(meta))
        if f >= 1 and c['nivel'][k] >= meta:
            return 1.0, "¡Hecho!"
        if k in en_obra:
            return f, f"En obra: faltan {texto_duracion(dias_restantes(en_obra[k]))}."
        return f, f"Va en nivel {c['nivel'][k]}. Cuesta {dinero(costo(estado, k))}."
    if t == 'obra':
        hecho = int(c.get('empezadas', 0) or 0) > int(oc.get('hechas', 0) or 0)
        return (1.0, "¡Hecho!") if hecho else (0.0, "Ninguna empezada todavía.")
    if t == 'medio':
        hoy_ = nivel_medio(estado)
        con = hoy_ + (len(en_obra) / len(ORDEN) if al_cierre else 0)
        ini = float(meta) - 0.2
        f = 1.0 if con >= float(meta) - 1e-6 else max(0.0, (con - ini) / 0.2)
        return f, "¡Hecho!" if f >= 1 else (f"Va en {hoy_:.1f}".replace('.', ',')
                                            + (f", con {len(en_obra)} en obra." if en_obra else "."))
    if t == 'pareja':
        p = next(x for x in PAREJAS if x['id'] == oc['pareja'])
        fs = [lleva(k, NIVEL_PAREJA) for k in (p['a'], p['b'])]
        return sum(fs) / 2, "¡Hecho!" if min(fs) >= 1 else " y ".join(
            f"{INSTALACIONES[k]['nombre']} {min(NIVEL_PAREJA, c['nivel'][k])}/{NIVEL_PAREJA}" for k in (p['a'], p['b'])) + "."
    n = len(c['encargados'])
    if t == 'conservar':                                # se juzga solo al cierre
        return (1.0 if al_cierre else .99) if n >= int(meta) else 0.0, f"Tienes {n}. No sueltes a nadie."
    return min(1.0, n / max(1, int(meta))), "¡Hecho!" if n >= int(meta) else f"Tienes {n} de {meta}."


# --- la semana: moral y confianza ─────────────────────────────────────────────

def _semana(estado: dict, c: dict) -> None:
    """Cada siete días la residencia levanta a los bajoneados; cada cuatro semanas la plaza calma a la directiva."""
    h = hoy(estado)
    try:
        antes = date.fromisoformat(str(c.get('semana')))
    except ValueError:
        antes = None
    if antes is None or antes > h:
        c['semana'] = h.isoformat()
        return
    semanas = (h - antes).days // 7
    if semanas < 1:
        return
    c['semana'] = h.isoformat()
    semanas = min(4, semanas)
    sube = int(round(suma(estado, 'moral') * semanas))
    if sube > 0:
        for j in estado['mi_equipo'].jugadores:
            if int(getattr(j, 'moral', 70)) < MORAL_OBJETIVO:
                j.moral = min(MORAL_OBJETIVO, int(j.moral) + sube)
    c['semanas'] = int(c.get('semanas', 0) or 0) + semanas
    if c['semanas'] >= 4:
        c['semanas'] = 0
        from alpha_football import directiva as D
        conf, sube = D.confianza(estado), int(round(suma(estado, 'confianza')))
        if sube > 0 and conf < CONFIANZA_OBJETIVO:
            _dc(estado)['confianza'] = min(CONFIANZA_OBJETIVO, conf + sube)


def revisar_jornada(estado: dict, rng: Optional[random.Random] = None) -> None:
    """Cada día y cada jornada: avanzan las obras, pasa la semana, llegan los sucesos y se aplican los efectos.
    Nunca tumba el juego."""
    try:
        c = asegurar(estado)
        if c is None:
            return
        _avanzar_obras(estado, c)
        _semana(estado, c)
        from alpha_football import ciudad_sucesos
        ciudad_sucesos.revisar(estado, c, rng)
        marcar(estado)
    except Exception as e:
        logger.error(f"ciudad: error al revisar las obras: {e}", exc_info=True)


# --- textos de efecto (para la ficha) ─────────────────────────────────────────

def _pct(v: float) -> str:
    return f"{round(v * 100)}%"


def _coma(v: float) -> str:
    return f"{v:.1f}".rstrip('0').rstrip('.').replace('.', ',') or '0'



def informe_rival(estado: dict) -> list:
    """Lo que la sala de análisis sabe del próximo rival, según su nivel: [(rótulo, dato)]. Todo sale de lo que el
    juego ya tiene calculado para ese partido."""
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        p = next((p for p in sorted(liga.calendario, key=lambda p: p.jornada)
                  if not p.jugado and mi.id in (p.local_id, p.visitante_id)), None)
        if p is None:
            return []
        casa = p.local_id == mi.id
        rival = next(e for e in liga.equipos if e.id == (p.visitante_id if casa else p.local_id))
        from alpha_football import ambiente as A
        local, visitante = (mi, rival) if casa else (rival, mi)
        amb = A.para_partido({**estado, 'partido_actual': p}, local, visitante, 'liga')
        crack = max(rival.jugadores, key=lambda j: j.overall)
        bajas = sum(1 for j in rival.jugadores if getattr(j, 'lesion_dias', 0) or getattr(j, 'partidos_sancion', 0))
        filas = [("Figura", f"{crack.nombre_completo} ({crack.overall})"), ("Media", str(rival.ovr_promedio)),
                 ("Pita", amb.arbitro or "—"), ("Clima", A.NOMBRE_CLIMA.get(amb.clima, "Normal")),
                 ("Bajas", str(bajas) if bajas else "ninguna")]
        return [("Rival", rival.nombre)] + filas[:nivel(estado, 'analisis')]
    except Exception as e:
        logger.error(f"ciudad: no se pudo armar el informe del rival: {e}")
        return []


def efectos(estado: dict, k: str, n: int) -> list:
    """[(rótulo, valor)] de lo que da `k` en el nivel `n` en este club. Los porcentajes son sobre lo que el club
    ya tenía al llegar (nivel heredado)."""
    x = max(0, n - nivel_ref(estado, k)) + _rasgo(_datos(estado), k, 'nivel', 0.0)
    if k == 'residencia':
        return [("Moral por semana", f"+{_coma(x)}"), ("Hasta llegar a", str(MORAL_OBJETIVO))]
    if k == 'analisis':
        from alpha_football.ordenes import ACIERTA
        return [("Ventaja en cada partido", f"+{_coma(PASO_RINDE * x * 100)}%"), ("Informe del rival", f"{n} dato{'s' if n > 1 else ''}"),
                ("Aciertos del segundo entrenador", _pct(ACIERTA[n - 1]))]
    if k == 'plaza':
        return [("Taquilla", f"+{_pct(PASO_PLAZA * x)}"), ("Confianza al mes", f"+{_coma(x)}")]
    if k == 'estadio':
        from alpha_football import finanzas as F
        liga = estado.get('liga')
        partidos = max(1, int(getattr(liga, 'num_jornadas', 10) or 10) / 2)
        media = media_bandeja(estado) if n == nivel(estado, k) else 0
        taq = int(_base(estado) * F.TAQUILLA_FRAC / partidos * (1 + PASO_TAQUILLA * (x + media)))
        aforo = AFORO[n - 1] + (int((AFORO[n] - AFORO[n - 1]) * media) if n < NIVEL_MAX else 0)
        return [("Aforo", f"{aforo:,}".replace(',', '.')), ("Taquilla por partido", dinero(taq)),
                ("Empuje en casa", f"+{_pct(PASO_EMPUJE * x)}")]
    if k == 'entrenamiento':
        return [("Progreso de jugadores", f"+{_pct(PASO_DESARROLLO * x)}")]
    if k == 'academia':
        return [("Media y techo de juveniles", f"+{int(x)}"), ("Suerte de sacar una joya", f"+{_pct(PASO_JOYA * int(x))}")]
    if k == 'clinica':
        return [("Días de baja", f"−{_pct(PASO_LESION_DIAS * x)}" if x else "Normal"),
                ("Riesgo de lesión", f"−{_pct(PASO_LESION_PROB * x)}" if x else "Normal")]
    if k == 'gimnasio':
        return [("Energía recuperada al día", f"+{_pct(PASO_RECUPERACION * x)}")]
    if k == 'tienda':
        return [("Venta de camisetas", f"+{_pct(PASO_CAMISETAS * x)}"),
                ("Cobro de patrocinios", f"+{_pct(PASO_PATROCINIO * x)}")]
    cada = DIAS_INFORME_OJEADOR[min(int(x), len(DIAS_INFORME_OJEADOR) - 1)]
    return [("Informe", f"cada {cada} días" if cada else "por ventana"),
            ("Ojo para el talento joven", f"+{_pct(PASO_POTENCIAL_OJEADOR * x)}")]
