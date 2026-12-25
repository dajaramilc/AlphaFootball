# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Ciudad deportiva (lógica, sin pygame)
Siete instalaciones de nivel 1 a 5 en el club del user. Se guardan en datos_carrera['ciudad'][club] (solo JSON):
  ref    nivel con el que el club ya contaba: lo que daban sus cifras de siempre (depende de prestigio y tamaño)
  nivel  nivel actual (solo sube, con obras)
  obras  hasta MAX_OBRAS a la vez; avanzan con los días del calendario
  pedido la obra que la directiva pide esta temporada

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

logger = logging.getLogger(__name__)

NIVEL_MIN, NIVEL_MAX = 1, 5
MAX_OBRAS = 2
ORDEN = ('estadio', 'entrenamiento', 'academia', 'clinica', 'gimnasio', 'tienda', 'ojeadores')

# nombre, corto, qué hace, peso del costo y del mantenimiento, peso de los días, nombre de cada nivel
INSTALACIONES = {
    'estadio': {'nombre': "Estadio", 'peso': 1.4, 'dias': 1.5,
                'hace': "Más aforo: más taquilla y un empujón cuando juegas en casa.",
                'niveles': ("Potrero con caseta", "Tribuna de madera", "Estadio de barrio", "Estadio techado",
                            "Coliseo de gala")},
    'entrenamiento': {'nombre': "Campo de entrenamiento", 'peso': 1.0, 'dias': 1.0,
                      'hace': "Los jugadores mejoran más rápido al entrenar y al jugar.",
                      'niveles': ("Lote con dos piedras", "Media cancha", "Cancha reglamentaria",
                                  "Dos canchas y gradería", "Centro de alto nivel")},
    'academia': {'nombre': "Academia", 'peso': 1.0, 'dias': 1.0,
                 'hace': "La cantera trae pelados mejores y con más techo.",
                 'niveles': ("Escuelita de barrio", "Casa de juveniles", "Colegio de fútbol", "Campus juvenil",
                             "La fábrica de cracks")},
    'clinica': {'nombre': "Clínica", 'peso': 0.7, 'dias': 0.9,
                'hace': "Lesiones menos frecuentes y más cortas.",
                'niveles': ("Carpa con botiquín", "Consultorio", "Clínica deportiva", "Centro médico",
                            "Hospital con helipuerto")},
    'gimnasio': {'nombre': "Gimnasio", 'peso': 0.7, 'dias': 0.9,
                 'hace': "La plantilla recupera energía más rápido.",
                 'niveles': ("Llanta y dos tarros", "Cuartico de pesas", "Gimnasio", "Gimnasio con bóveda",
                             "Spa de campeones")},
    'tienda': {'nombre': "Tienda y museo", 'peso': 0.9, 'dias': 1.0,
               'hace': "Vende más camisetas y saca más a los patrocinadores.",
               'niveles': ("Carrito de camisetas", "Tiendita", "Tienda oficial", "Tienda y museo",
                           "Templo del hincha")},
    'ojeadores': {'nombre': "Red de ojeadores", 'peso': 0.6, 'dias': 0.8,
                  'hace': "El ojeador informa más seguido y afina mejor el talento joven.",
                  'niveles': ("Un señor con binóculos", "Torre de observación", "Oficina con mapa",
                              "Central con antena", "Radar mundial")},
}
AFORO = (1_500, 9_000, 22_000, 42_000, 75_000)

COSTO_NIVEL = {2: 0.05, 3: 0.08, 4: 0.12, 5: 0.16}     # × ingresos base del club × peso
DIAS_NIVEL = {2: 45, 3: 60, 4: 90, 5: 120}             # × peso de días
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
DIAS_INFORME_OJEADOR = (None, 75, 60, 45, 30)           # por nivel extra: cada cuántos días rehace la lista

CONFIANZA_AYUDA, AYUDA_FRAC = 75, 0.25                  # directiva contenta: paga 1/4 de una obra al año
PROB_PEDIDO = 0.55
PEDIDO_CONFIANZA, PEDIDO_CALIF, PEDIDO_CASTIGO = 8, 3, -4
PROB_RETRASO = 0.12
CAPATAZ = "Don Ramiro, el capataz"
EXCUSAS = (
    "El cemento llegó, pero llegó llorando: se nos mojó en el camino. Van {d} días más.",
    "El maestro de obra se fue a ver un partido de la selección del barrio y volvió tres días después. {d} días más.",
    "Encontramos un balón enterrado desde 1962. Lo estamos tratando como patrimonio. {d} días más.",
    "La grúa se enamoró del poste de luz y no quiere soltarlo. {d} días más, mientras conversan.",
    "Los ladrillos vinieron en talla pequeña. Ya pedimos los de adulto. {d} días más.",
    "Un perro se apropió de la mezcladora y negociamos con él a punta de salchichón. {d} días más.",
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


def _niveles_iniciales(estado: dict) -> dict:
    """Cada club hereda una ciudad con carácter: una instalación mejor que las demás y otra descuidada."""
    base = nivel_de_prestigio(estado.get('mi_equipo'), *_division(estado))
    azar = random.Random(f"ciudad|{nombre_club(estado)}")
    buena, mala = azar.sample(ORDEN, 2)
    out = {k: base for k in ORDEN}
    out[buena] = min(NIVEL_MAX - 1, base + 1)
    out[mala] = max(NIVEL_MIN, base - 1)
    return out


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
    return c


def _obra_valida(o) -> bool:
    return (isinstance(o, dict) and o.get('k') in ORDEN and isinstance(o.get('a'), int)
            and isinstance(o.get('total'), int) and o['total'] > 0 and isinstance(o.get('hechos'), int))


def nivel(estado: dict, k: str) -> int:
    c = asegurar(estado)
    return c['nivel'][k] if c else 1


def nivel_ref(estado: dict, k: str) -> int:
    c = asegurar(estado)
    return c['ref'][k] if c else 1


def extra(estado: dict, k: str) -> int:
    """Niveles por encima de lo que el club ya tenía. 0 = todo como siempre. Nunca falla."""
    try:
        c = ((estado.get('datos_carrera') or {}).get('ciudad') or {}).get(nombre_club(estado))
        if not c:
            return 0                 # sin ciudad todavía: nada construido
        return max(0, int(c['nivel'][k]) - int(c['ref'][k]))
    except Exception as e:
        logger.error(f"ciudad: no se pudo leer {k}: {e}")
        return 0


def factor(estado: dict, efecto: str) -> float:
    """Multiplicador de un efecto para el club del user (1.0 sin obras)."""
    if efecto == 'taquilla':
        return 1.0 + PASO_TAQUILLA * extra(estado, 'estadio')
    if efecto == 'empuje':
        return 1.0 + PASO_EMPUJE * extra(estado, 'estadio')
    if efecto == 'desarrollo':
        return 1.0 + PASO_DESARROLLO * extra(estado, 'entrenamiento')
    if efecto == 'recuperacion':
        return 1.0 + PASO_RECUPERACION * extra(estado, 'gimnasio')
    if efecto == 'lesion_dias':
        return 1.0 - PASO_LESION_DIAS * extra(estado, 'clinica')
    if efecto == 'lesion_prob':
        return 1.0 - PASO_LESION_PROB * extra(estado, 'clinica')
    if efecto == 'camisetas':
        return 1.0 + PASO_CAMISETAS * extra(estado, 'tienda')
    if efecto == 'patrocinio':
        return 1.0 + PASO_PATROCINIO * extra(estado, 'tienda')
    return 1.0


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
        if all(v == 1.0 for _a, v in valores):
            return
        for j in mi.jugadores:
            for a, v in valores:
                setattr(j, a, v)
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
    return _redondo(_base(estado) * COSTO_NIVEL[n] * INSTALACIONES[k]['peso'])


def dias(estado: dict, k: str) -> int:
    n = nivel(estado, k) + 1
    if n > NIVEL_MAX:
        return 0
    return int(round(DIAS_NIVEL[n] * INSTALACIONES[k]['dias']))


def mantenimiento_de(estado: dict, k: str, niveles_extra: int) -> int:
    if niveles_extra <= 0:
        return 0
    return _redondo(_base(estado) * MANTENIMIENTO * INSTALACIONES[k]['peso'] * niveles_extra)


def mantenimiento_anual(estado: dict) -> int:
    """Lo que cuesta al año mantener lo construido (lo heredado ya va en los gastos de siempre)."""
    try:
        return sum(mantenimiento_de(estado, k, extra(estado, k)) for k in ORDEN)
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
    return _redondo(costo(estado, k) * AYUDA_FRAC) if costo(estado, k) else 0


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
        retraso = int(round(total * azar.uniform(0.15, 0.30))) if azar.random() < PROB_RETRASO else 0
        mi.balance = int(mi.balance) - precio + ayuda
        F.registrar(estado, 'obras', precio, concepto=f"Obra: {nombre} nivel {a}")
        if ayuda:
            F.registrar(estado, 'directiva', ayuda, concepto=f"La directiva ayuda con la obra: {nombre}")
            c['ayuda_temporada'] = _temporada(estado)
        c['obras'].append({'k': k, 'a': a, 'total': total, 'hechos': 0, 'ultimo': hoy(estado).isoformat(),
                           'costo': precio, 'retraso': retraso, 'avisado': False})
        extra_txt = f" La directiva puso {dinero(ayuda)}." if ayuda else ""
        return True, f"¡Obra en marcha! {nombre} nivel {a}: {total} días.{extra_txt}"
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
    info = INSTALACIONES[k]
    como = info['niveles'][c['nivel'][k] - 1]
    _correo(estado, 'club', f"Obra terminada: {info['nombre']}",
            f"Se cortó la cinta: {info['nombre']} ya es nivel {a} («{como}»). {info['hace']}", CAPATAZ)
    if a >= 4 or k == 'estadio':       # las obras grandes salen en el periódico
        try:
            from alpha_football import noticias
            mi = estado['mi_equipo']
            noticias.publicar(estado, 'club',
                              noticias.titular(f"{mi.nombre} estrena obra: {como.lower()}",
                                               f"{mi.nombre} estrena obra", "Se estrena obra"),
                              f"El club entregó la obra de su {info['nombre'].lower()} (nivel {a}: {como}). "
                              "El alcalde quiso salir en la foto y salió, de espaldas.",
                              importancia=4 if a >= NIVEL_MAX else 3, equipos=[mi])
        except Exception as e:
            logger.error(f"ciudad: no se pudo publicar la noticia de la obra: {e}")
    p = c.get('pedido')
    if isinstance(p, dict) and p.get('estado') == 'activo' and p.get('k') == k and a >= int(p.get('a', 9)):
        _cerrar_pedido(estado, p, True)


def _avanzar_obras(estado: dict, c: dict) -> None:
    if not c['obras']:
        return
    h = hoy(estado)
    for obra in list(c['obras']):
        try:
            antes = date.fromisoformat(obra.get('ultimo') or h.isoformat())
        except ValueError:
            antes = h
        obra['ultimo'] = h.isoformat()
        obra['hechos'] += max(0, min(400, (h - antes).days))
        d = int(obra.get('retraso', 0) or 0)
        if d > 0 and not obra.get('avisado') and obra['hechos'] * 2 >= obra['total']:
            obra['total'] += d
            obra['avisado'] = True
            excusa = random.Random(f"excusa|{obra['k']}|{obra['a']}|{nombre_club(estado)}").choice(EXCUSAS)
            _correo(estado, 'club', f"Retraso en la obra: {INSTALACIONES[obra['k']]['nombre']}",
                    excusa.format(d=d), CAPATAZ)
        if obra['hechos'] >= obra['total']:
            _terminar(estado, c, obra)


# --- el pedido de la directiva ────────────────────────────────────────────────

def pedido(estado: dict) -> Optional[dict]:
    """La obra que la directiva tiene pedida y sin cumplir, o None."""
    c = asegurar(estado)
    p = c.get('pedido') if c else None
    return p if isinstance(p, dict) and p.get('estado') == 'activo' and p.get('k') in ORDEN else None


def _cerrar_pedido(estado: dict, p: dict, cumplido: bool) -> None:
    from alpha_football import directiva as D
    p['estado'] = 'cumplido' if cumplido else 'fallado'
    dc = _dc(estado)
    dc['confianza'] = max(0, min(100, D.confianza(estado) + (PEDIDO_CONFIANZA if cumplido else PEDIDO_CASTIGO)))
    nombre = INSTALACIONES[p['k']]['nombre']
    if cumplido:
        D.ajustar_calif(estado, PEDIDO_CALIF)
        _correo(estado, 'directiva', "Obra pedida, obra entregada",
                f"Pidió la directiva y usted cumplió: {nombre} quedó en nivel {p['a']}. Su crédito sube.")
    else:
        _correo(estado, 'directiva', "La obra que pedimos no se hizo",
                f"Cerró la temporada y {nombre} sigue sin llegar al nivel {p['a']}. La directiva toma nota.")


def _revisar_pedido(estado: dict, c: dict, rng: Optional[random.Random]) -> None:
    t = _temporada(estado)
    p = c.get('pedido')
    if isinstance(p, dict) and p.get('estado') == 'activo' and int(p.get('temporada', t)) < t:
        o = next((o for o in c['obras'] if o['k'] == p.get('k') and o['a'] >= int(p.get('a', 9))), None)
        if o is None:                       # con la obra andando se le da tiempo
            _cerrar_pedido(estado, p, False)
        return
    jornada = int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1)
    if c.get('pedido_temporada') == t or jornada < 3 or estado.get('despido_pendiente'):
        return
    c['pedido_temporada'] = t
    azar = rng or random.Random(f"pedido-obra|{nombre_club(estado)}|{t}")
    saldo = int(getattr(estado.get('mi_equipo'), 'balance', 0) or 0)
    posibles = [k for k in ORDEN if c['nivel'][k] < NIVEL_MAX and not obra_de(estado, k)
                and 0 < costo(estado, k) <= saldo * 0.6]
    if not posibles or azar.random() >= PROB_PEDIDO:
        return
    posibles.sort(key=lambda k: (c['nivel'][k], costo(estado, k)))     # primero lo más descuidado
    k = azar.choice(posibles[:3])
    c['pedido'] = {'k': k, 'a': c['nivel'][k] + 1, 'temporada': t, 'estado': 'activo'}
    _correo(estado, 'directiva', f"Queremos una obra: {INSTALACIONES[k]['nombre']}",
            f"La directiva quiere ver {INSTALACIONES[k]['nombre']} en nivel {c['nivel'][k] + 1} antes de que termine "
            "la temporada (basta con tener la obra en marcha al cierre). Si lo logra, sube su crédito; si no, baja.")


def revisar_jornada(estado: dict, rng: Optional[random.Random] = None) -> None:
    """Cada día y cada jornada: avanzan las obras, la directiva pide o juzga y se aplican los efectos.
    Nunca tumba el juego."""
    try:
        c = asegurar(estado)
        if c is None:
            return
        _avanzar_obras(estado, c)
        _revisar_pedido(estado, c, rng)
        marcar(estado)
    except Exception as e:
        logger.error(f"ciudad: error al revisar las obras: {e}", exc_info=True)


# --- textos de efecto (para la ficha) ─────────────────────────────────────────

def _pct(v: float) -> str:
    return f"{round(v * 100)}%"


def efectos(estado: dict, k: str, n: int) -> list:
    """[(rótulo, valor)] de lo que da `k` en el nivel `n` en este club. Los porcentajes son sobre lo que el club
    ya tenía al llegar (nivel heredado)."""
    x = max(0, n - nivel_ref(estado, k))
    if k == 'estadio':
        from alpha_football import finanzas as F
        liga = estado.get('liga')
        partidos = max(1, int(getattr(liga, 'num_jornadas', 10) or 10) / 2)
        taq = int(_base(estado) * F.TAQUILLA_FRAC / partidos * (1 + PASO_TAQUILLA * x))
        return [("Aforo", f"{AFORO[n - 1]:,}".replace(',', '.')), ("Taquilla por partido", dinero(taq)),
                ("Empuje en casa", f"+{_pct(PASO_EMPUJE * x)}")]
    if k == 'entrenamiento':
        return [("Progreso de jugadores", f"+{_pct(PASO_DESARROLLO * x)}")]
    if k == 'academia':
        return [("Media y techo de juveniles", f"+{x}"), ("Suerte de sacar una joya", f"+{_pct(PASO_JOYA * x)}")]
    if k == 'clinica':
        return [("Días de baja", f"−{_pct(PASO_LESION_DIAS * x)}" if x else "Normal"),
                ("Riesgo de lesión", f"−{_pct(PASO_LESION_PROB * x)}" if x else "Normal")]
    if k == 'gimnasio':
        return [("Energía recuperada al día", f"+{_pct(PASO_RECUPERACION * x)}")]
    if k == 'tienda':
        return [("Venta de camisetas", f"+{_pct(PASO_CAMISETAS * x)}"),
                ("Cobro de patrocinios", f"+{_pct(PASO_PATROCINIO * x)}")]
    cada = DIAS_INFORME_OJEADOR[min(x, len(DIAS_INFORME_OJEADOR) - 1)]
    return [("Informe del ojeador", f"cada {cada} días" if cada else "por ventana"),
            ("Ojo para el talento joven", f"+{_pct(PASO_POTENCIAL_OJEADOR * x)}")]
