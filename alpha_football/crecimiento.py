# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL TAMAÑO DE UN CLUB
Un club puede volverse grande, y también puede dejar de serlo. Sin UI.

Todos los clubes tienen un tamaño de 0 a 100, que es su `estrellas` (2 a 5) en otra escala: tamaño = (estrellas − 2) / 0,03.
De ahí ya salían el presupuesto, la taquilla, las marcas, el estadio y el técnico, así que moverlo mueve todo eso.
Cinco escalones: De barrio, Modesto, Respetado, Grande y Gigante.

- El tuyo sale de cinco pilares (vitrina, hinchada, chequera, ciudad deportiva y cantera) y no puede pasar de un escalón
  por encima del pilar más flojo. Los pilares se mueven durante la temporada; el escalón se decide al cerrarla.
- Los demás cambian al cerrar su temporada: según terminen por encima o por debajo de lo que se esperaba de su tamaño,
  más títulos, ascensos y descensos. El tiempo los devuelve poco a poco a lo que eran.

datos_carrera['crecimiento'] = {club: {'pilares': {clave: valor}, 'ref': tamaño ya aplicado al club, 'ciudad': [nivel, desfase],
'movs': {pilar: {motivo: puntos}} de la temporada en curso, 'historia': [{'t', 'total', 'pilares', 'movs'}]}}.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

ESCALONES = ("De barrio", "Modesto", "Respetado", "Grande", "Gigante")
ANCHO = 20
PILARES = ('vitrina', 'hinchada', 'chequera', 'ciudad', 'cantera')
NOMBRE = {'vitrina': "Vitrina", 'hinchada': "Hinchada", 'chequera': "Chequera", 'ciudad': "Ciudad deportiva", 'cantera': "Cantera"}
QUE_ES = {'vitrina': "Lo que has ganado y hace cuánto", 'hinchada': "Cuánta gente te sigue y con cuántas ganas",
          'chequera': "Qué tan sana está la plata", 'ciudad': "Lo construido en la ciudad deportiva",
          'cantera': "Los de la casa que llegan a primera"}
QUE_DA = {'vitrina': "Las figuras te toman en serio", 'hinchada': "Más taquilla, y las camisetas no se desploman",
          'chequera': "Más presupuesto cada temporada", 'ciudad': "Todo lo que ya da cada instalación",
          'cantera': "Juveniles con más techo"}
CONSEJO = {'vitrina': "Gana algo: una copa nacional también cuenta.",
           'hinchada': "Gana los clásicos y cumple lo que pide la directiva.",
           'chequera': "Cierra la temporada con saldo y bajo el tope salarial.",
           'ciudad': "Construye: cada nivel de cada instalación suma.",
           'cantera': "Sube juveniles y ponlos a jugar."}

# lo que mueve cada final de temporada: (vitrina, hinchada, chequera)
SEGUNDA = {'mal': (0, -3, -3), 'mitad': (0, 0, 0), 'asciende': (2, 6, 8), 'campeon': (4, 7, 8)}
PRIMERA = {'desciende': (0, -8, -12), 'mal': (0, -2, -1), 'mitad': (0, 0, 1), 'copa': (3, 4, 6), 'campeon': (15, 9, 8)}
COPA_NACIONAL, COPA_INTERNACIONAL = (6, 4, 3), (9, 5, 6)
OBJETIVO = {'superado': 3, 'fallado': -3}         # hinchada; fallar duele más cuanto más grande es el club
SIN_TITULOS = ((70, -4), (40, -2))                # una vitrina llena se empolva si no entra nada nuevo
SALDO_SANO, SALDO_ROJO = 1, -6
POR_DEBAJO, TOPE_DEBAJO = 0.7, 5                  # hinchada y chequera: por cada puesto por debajo de lo que su tamaño prometía
CANTERA_BASE, CANTERA_TITULAR, CANTERA_TOPE = -3, 2, 8
PARTIDOS_CANTERANO = 8                            # con estos en la temporada, el de la casa cuenta
MAX_VIVO = {'hinchada': 8.0, 'cantera': 5.0, 'chequera': 5.0, 'vitrina': 5.0, 'ciudad': 0.0}     # tope de lo que se mueve jugando

SIN_APOYO = 0.15                                  # de lo que un pilar pasa del techo que pone el más flojo, se pierde esto

# los demás clubes
POR_PUESTO, TITULO_IA, COPA_IA, INTERNACIONAL_IA, ASCENSO_IA, DESCENSO_IA = 0.8, 4.0, 2.0, 5.0, 4.0, -5.0
VUELTA, TOPE_IA = 0.06, 10.0

CARTEL = 0.08                                     # por punto ganado desde que empezó la partida (voluntad.cartel)
PIDEN = ((88, 4), (83, 3))                        # desde esa media, el escalón mínimo que mira un jugador
CALIF_ESCALON = 5                                 # el técnico que hace subir un club también sube


# --- la escala (vale para cualquier club) ─────────────────────────────────────

def _limitar(v: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, v))


def tamano(club: Any) -> float:
    return round(_limitar((float(getattr(club, 'estrellas', 3.0) or 3.0) - 2.0) / 0.03), 1)


def escalon_de(total: float) -> int:
    """1 (De barrio) a 5 (Gigante)."""
    return 1 + min(4, int(round(float(total), 1) // ANCHO))


def escalon(club: Any) -> int:
    return escalon_de(tamano(club))


def nombre_escalon(n: int) -> str:
    return ESCALONES[max(1, min(5, int(n))) - 1]


def texto(club: Any) -> str:
    return nombre_escalon(escalon(club))


def _poner(club: Any, total: float) -> None:
    """Escribe el tamaño en el club. La primera vez guarda el que tenía al empezar la partida."""
    if not float(getattr(club, 'estrellas_inicio', 0) or 0):
        club.estrellas_inicio = float(club.estrellas)
    club.estrellas = round(2.0 + 0.03 * _limitar(total), 3)


def ganado(club: Any) -> float:
    """Puntos de tamaño que ganó (o perdió) desde que empezó la partida."""
    antes = float(getattr(club, 'estrellas_inicio', 0) or 0)
    return (float(club.estrellas) - antes) / 0.03 if antes else 0.0


def cartel(club: Any) -> float:
    """Lo que le suma o le resta al atractivo del club haber cambiado de tamaño."""
    return CARTEL * ganado(club)


def escalon_pedido(media: int) -> int:
    """El escalón mínimo que le pide a un club un jugador de esa media (1 = le da igual)."""
    return next((e for m, e in PIDEN if int(media) >= m), 1)


# --- tus pilares ──────────────────────────────────────────────────────────────

def _dc(estado: dict) -> dict:
    return estado.setdefault('datos_carrera', {})


def activo(estado: Any) -> bool:
    return isinstance(estado, dict) and estado.get('mi_equipo') is not None and estado.get('liga') is not None


def total_de(pilares: dict) -> float:
    """El promedio, con techo: un escalón por encima del pilar más flojo."""
    v = [float(pilares[k]) for k in PILARES]
    techo = ANCHO * (escalon_de(min(v)) + 1)
    return round(min(sum(v) / len(v), techo - 0.1 if techo < 100 else 100.0), 1)


def _nivel_ciudad(estado: dict) -> float:
    from alpha_football import ciudad
    c = ciudad.asegurar(estado)              # pone al día las de partidas viejas antes de medirlas
    niveles = c['nivel'] if c else ciudad._niveles_iniciales(estado)
    return sum(int(niveles.get(k, 1)) for k in ciudad.ORDEN) / len(ciudad.ORDEN)


def _pilar_ciudad(nivel: float, ref: list) -> float:
    """25 puntos por nivel medio. `ref` = [nivel, desfase] del principio: el desfase se borra al ir construyendo."""
    if nivel >= 5:
        return 100.0                         # ya no queda nada por construir
    nivel0, desfase = float(ref[0]), float(ref[1])
    queda = desfase * ((5 - nivel) / max(0.01, 5 - nivel0) if nivel > nivel0 else 1.0)
    return _limitar(25 * (nivel - 1) + queda)


def _desvios(estado: dict, mi: Any) -> dict:
    """Lo que distingue a tus pilares entre sí el primer día (después se centran: no cambian el tamaño del club)."""
    from alpha_football import finanzas as F, club_propio as CPR
    cp = CPR.activo(estado)
    if cp:
        p = cp['params']
        return {'vitrina': -6, 'hinchada': 6 * (p['hinchada'] - 3), 'chequera': 6 * (p['dinero'] - 3),
                'ciudad': 0, 'cantera': 6 * (p['cantera'] - 3)}
    liga = estado['liga']
    base = max(1, F.presupuesto_base(mi, getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1))
    jovenes = sum(1 for j in mi.jugadores if int(j.edad) <= 21)
    d = {'vitrina': 0 if int(getattr(liga, 'division', 1) or 1) == 1 else -4,
         'hinchada': (F.popularidad(estado) - 50) * 0.3,
         'chequera': _limitar((int(mi.balance) / base - 1) * 8, -10, 10),
         'ciudad': 25 * (_nivel_ciudad(estado) - 1) - tamano(mi), 'cantera': (jovenes - 4) * 2}
    return {k: _limitar(v, -10, 10) for k, v in d.items()}


def _crear(estado: dict, mi: Any) -> dict:
    t = tamano(mi)
    d = _desvios(estado, mi)
    media = sum(d.values()) / len(d)
    p = {k: _limitar(t + d[k] - media) for k in PILARES}
    for _ in range(20):                     # el recorte en 0 o en 100 descuadra el promedio: se reparte
        falta = t - total_de(p)
        if abs(falta) < 0.05:
            break
        p = {k: _limitar(v + falta) for k, v in p.items()}
    nivel = _nivel_ciudad(estado)
    return {'pilares': {k: round(v, 2) for k, v in p.items()}, 'ref': t,
            'ciudad': [nivel, p['ciudad'] - 25 * (nivel - 1)], 'movs': {}, 'historia': []}


def _valida(c: Any) -> bool:
    try:
        return (all(isinstance(c['pilares'][k], (int, float)) for k in PILARES) and all(isinstance(x, (int, float)) for x in c['ciudad'])
                and isinstance(c['ciudad'], list) and len(c['ciudad']) == 2
                and isinstance(c['movs'], dict) and isinstance(c['historia'], list) and float(c['ref']) >= 0)
    except (KeyError, TypeError, ValueError):
        return False


def asegurar(estado: dict) -> Optional[dict]:
    """Los pilares de tu club. La primera vez salen de lo que el club ya es y de lo que llevas hecho con él."""
    if not activo(estado):
        return None
    mi = estado['mi_equipo']
    todos = _dc(estado).get('crecimiento')
    primera = not isinstance(todos, dict)    # partida de antes de los pilares (o recién empezada)
    if primera:
        todos = _dc(estado)['crecimiento'] = {}
    c = todos.get(mi.nombre)
    if not _valida(c):
        c = todos[mi.nombre] = _crear(estado, mi)
        if primera:
            _lo_ya_ganado(estado, mi, c)
        c['toma'] = escalon(mi)
    elif abs(tamano(mi) - float(c['ref'])) > 0.2:       # el club cambió sin ti (volviste a él, o el editor)
        cambio = tamano(mi) - float(c['ref'])
        c['pilares'] = {k: round(_limitar(v + cambio), 2) for k, v in c['pilares'].items()}
        c['ciudad'][1] = float(c['ciudad'][1]) + cambio
        c['ref'] = tamano(mi)
        c['movs'] = {}
    c['pilares']['ciudad'] = round(_pilar_ciudad(_nivel_ciudad(estado), c['ciudad']), 2)
    return c


def _lo_ya_ganado(estado: dict, mi: Any, c: dict) -> None:
    """Partida empezada antes de que existieran los pilares: cuenta las temporadas ya cerradas con este club y lo que
    va de la actual."""
    dc = _dc(estado)
    for reg in estado.get('historial') or []:
        if reg.get('equipo') != mi.nombre:
            continue
        t = int(reg.get('temporada', 0) or 0)
        division = int(reg.get('division') or (2 if reg.get('ascenso') else 1))        # los registros viejos no la traen
        pos = int(reg.get('pos') or 99)
        campeon = reg.get('campeon_liga') == mi.nombre
        caso = 'campeon' if campeon else 'asciende' if reg.get('ascenso') else 'mitad' if pos <= 6 else 'mal'
        deltas = [(SEGUNDA if division == 2 else PRIMERA)[caso]]
        if any(x.get('temporada') == t and x.get('club') == mi.nombre for x in dc.get('titulos_copa_nacional') or []):
            deltas.append(COPA_NACIONAL)
        if any(x.get('temporada') == t and mi.nombre in [v for k, v in x.items() if k != 'temporada']
               for x in dc.get('campeones_copas') or []):
            deltas.append(COPA_INTERNACIONAL)
        for d in deltas:
            for k, v in zip(PILARES, d):
                c['pilares'][k] = round(_limitar(c['pilares'][k] + max(0, v)), 2)
    if c['pilares'] and estado.get('historial'):
        _poner(mi, max(tamano(mi), total_de(c['pilares'])))
        c['ref'] = tamano(mi)
    pj, puntos = int(getattr(mi, 'pj', 0) or 0), int(getattr(mi, 'puntos', 0) or 0)
    if pj >= 3:
        _sumar(c, 'hinchada', _limitar((puntos / pj - 1.3) * 4, 0, 5), "Lo que va de temporada")


def _sumar(c: dict, pilar: str, puntos: float, motivo: str) -> float:
    antes = float(c['pilares'][pilar])
    c['pilares'][pilar] = round(_limitar(antes + puntos), 2)
    real = c['pilares'][pilar] - antes
    if real:
        m = c['movs'].setdefault(pilar, {})
        m[motivo] = round(m.get(motivo, 0.0) + real, 2)
    return real


def mover(estado: dict, pilar: str, puntos: float, motivo: str) -> float:
    """Algo pasó jugando y mueve un pilar tuyo. Con tope por temporada: el grueso se decide al cierre. Nunca falla."""
    try:
        c = asegurar(estado)
        if c is None or not puntos:
            return 0.0
        van = sum((c['movs'].get(pilar) or {}).values())
        tope = MAX_VIVO[pilar]
        puntos = min(puntos, max(0.0, tope - van)) if puntos > 0 else max(puntos, min(0.0, -tope - van))
        return _sumar(c, pilar, puntos, motivo)
    except Exception as e:
        logger.error(f"crecimiento: no se pudo mover {pilar}: {e}", exc_info=True)
        return 0.0


def tras_partido(estado: dict, rival: Any, gf: int, gc: int) -> None:
    """Cada partido oficial tuyo mueve un poco a la hinchada; un clásico, el triple."""
    if gf == gc or not activo(estado):
        return
    from alpha_football.data.clasicos import es_clasico
    clasico = es_clasico(estado['mi_equipo'], rival)
    motivo = ("Clásicos ganados" if gf > gc else "Clásicos perdidos") if clasico else ("Victorias" if gf > gc else "Derrotas")
    mover(estado, 'hinchada', (0.2 if gf > gc else -0.2) * (3 if clasico else 1), motivo)


def por_pase(estado: dict, jugador: Any, de: str, a: str) -> None:
    """Fichar a una figura ilusiona; vender a la tuya, más si es de la casa o el goleador, duele."""
    if not activo(estado) or a.startswith('Libre'):
        return
    mi = estado['mi_equipo']
    if mi.nombre in (de, a):
        from alpha_football import estatus
        estatus.por_pase(estado, jugador, a == mi.nombre)
    otros = sorted((int(j.overall) for j in mi.jugadores if j is not jugador), reverse=True)
    figura = len(otros) >= 3 and int(jugador.overall) >= otros[2]        # de los tres mejores del plantel
    if a == mi.nombre and figura:
        mover(estado, 'hinchada', 1, "Fichajes que ilusionan")
    elif de == mi.nombre:
        if figura:
            mover(estado, 'hinchada', -1.5, "Ventas que dolieron")
        casa = (((estado.get('datos_carrera') or {}).get('cantera_casa') or {}).get(mi.nombre) or {}).get('chicos') or []
        if any(int(r['id']) == int(jugador.id) and r['apellido'] == jugador.apellido for r in casa):
            mover(estado, 'cantera', 1, "Los de la casa se venden bien")


# --- el cierre de la temporada ────────────────────────────────────────────────

def _clave(e: Any) -> tuple:
    return (getattr(e, 'puntos', 0), getattr(e, 'gf', 0) - getattr(e, 'gc', 0), getattr(e, 'gf', 0))


def _como_termino(estado: dict, paises: Optional[Any], movimientos: list) -> list:
    """[(tipo, división, [clubes por puesto final], {ascendidos}, {descendidos})] de cada liga, tal como era antes del
    intercambio de clubes (las tablas siguen puestas)."""
    porpais = {m['tipo']: m for m in movimientos or []}
    primeras, segundas = estado.get('primera_division') or {}, estado.get('segunda_division') or {}
    out = []
    for tipo in sorted(set(primeras) | set(segundas)):
        if paises is not None and tipo not in paises:
            continue
        m = porpais.get(tipo) or {}
        suben, bajan = set(m.get('ascendidos') or []), set(m.get('descendidos') or [])
        uno = list(getattr(primeras.get(tipo), 'equipos', None) or [])
        dos = list(getattr(segundas.get(tipo), 'equipos', None) or [])
        eran1 = [e for e in uno if e.nombre not in suben] + [e for e in dos if e.nombre in bajan]
        eran2 = [e for e in dos if e.nombre not in bajan] + [e for e in uno if e.nombre in suben]
        for division, clubes in ((1, eran1), (2, eran2)):
            if clubes and any(getattr(e, 'pj', 0) for e in clubes):
                out.append((tipo, division, sorted(clubes, key=_clave, reverse=True), suben, bajan))
    return out


def _campeones(estado: dict, temporada: int, paises: Optional[Any], internacional: Optional[list]) -> tuple:
    """({clubes con copa nacional}, {clubes con copa internacional}) de la temporada que se cierra."""
    dc = estado.get('datos_carrera') or {}
    nac = {h.get('campeon') for h in dc.get('copas_nac_hist') or []
           if temporada in (h.get('temporada'), h.get('anio')) and (paises is None or h.get('pais') in paises)}
    if internacional is None:
        internacional = [v for h in dc.get('campeones_copas') or [] if h.get('temporada') == temporada
                         for k, v in h.items() if k != 'temporada']
    return nac, {c for c in internacional if c}


def cerrar_temporada(estado: dict, temporada: int, movimientos: list, paises: Optional[Any] = None,
                     internacional: Optional[list] = None) -> dict:
    """Con las tablas finales puestas y los ascensos ya hechos: mueve el tamaño de todos los clubes de esos países.
    El cierre del otro continente pasa su año en `temporada` y su campeón en `internacional`.
    Devuelve {'mio': resumen o None, 'otros': [(club, escalón antes, escalón ahora)]}. Nunca lanza."""
    res: dict = {'mio': None, 'otros': []}
    try:
        hechos = _dc(estado).setdefault('crecimiento_cierres', [])
        clave = f"{temporada}|{','.join(sorted(map(str, paises or [])))}|{'copa' if internacional is not None else ''}"
        if clave in hechos:                  # ya se cerró: nadie crece dos veces por lo mismo
            return res
        hechos[:] = (hechos + [clave])[-8:]
        mi = estado.get('mi_equipo')
        nac, inter = _campeones(estado, temporada, paises, internacional)
        for tipo, division, tabla, suben, bajan in _como_termino(estado, paises, movimientos):
            esperado = sorted(tabla, key=lambda e: -tamano(e))
            for i, club in enumerate(tabla):
                try:
                    if club is mi:
                        res['mio'] = _cerrar_mio(estado, temporada, division, i + 1, len(tabla),
                                                 mi.nombre in suben, mi.nombre in bajan, mi.nombre in nac, mi.nombre in inter, esperado.index(mi) + 1)
                        continue
                    t = tamano(club)
                    d = POR_PUESTO * (esperado.index(club) - i)
                    d += TITULO_IA if division == 1 and i == 0 else 0
                    d += ASCENSO_IA if club.nombre in suben else DESCENSO_IA if club.nombre in bajan else 0
                    d += (COPA_IA if club.nombre in nac else 0) + (INTERNACIONAL_IA if club.nombre in inter else 0)
                    d = _limitar(d - VUELTA * ganado(club), -TOPE_IA, TOPE_IA)
                    antes = escalon(club)
                    _poner(club, t + d)
                    if escalon(club) != antes:
                        res['otros'].append((club, antes, escalon(club)))
                except Exception as e:
                    logger.error(f"crecimiento: falló el cierre de {getattr(club, 'nombre', '?')}: {e}", exc_info=True)
        _contar(estado, temporada, res, {'temporada': temporada} if internacional is None else {})
    except Exception as e:
        logger.error(f"crecimiento: no se pudo cerrar la temporada {temporada}: {e}", exc_info=True)
    return res


def _cerrar_mio(estado: dict, temporada: int, division: int, puesto: int, n: int, sube: bool, baja: bool,
                copa_nac: bool, copa_inter: bool, esperado: int) -> dict:
    from alpha_football import finanzas as F
    from alpha_football.ui.copa_screen import cupos_copa
    c = asegurar(estado)
    mi, liga = estado['mi_equipo'], estado['liga']
    antes, esc = float(c['ref']), escalon(mi)
    if division == 2:
        caso = 'campeon' if puesto == 1 else 'asciende' if sube else 'mitad' if puesto <= n // 2 else 'mal'
        tabla = SEGUNDA
    else:
        caso = ('campeon' if puesto == 1 else 'desciende' if baja else 'copa' if puesto <= cupos_copa(getattr(liga, 'tipo', ''))
                else 'mitad' if puesto <= n // 2 else 'mal')
        tabla = PRIMERA
    motivo = {'campeon': "Campeón de liga" if division == 1 else "Campeón de segunda", 'asciende': "Ascenso",
              'desciende': "Descenso", 'copa': "Clasificar a copa internacional", 'mitad': "Una temporada tranquila",
              'mal': "Una temporada floja"}[caso]
    golpes = [(tabla[caso], motivo)]
    golpes += [(COPA_NACIONAL, "Copa nacional")] if copa_nac else []
    golpes += [(COPA_INTERNACIONAL, "Copa internacional")] if copa_inter else []
    for d, m in golpes:
        for k, v in zip(PILARES, d):
            _golpe(c, k, v, m)
    if not (copa_nac or copa_inter or caso == 'campeon'):
        _golpe(c, 'vitrina', next((v for corte, v in SIN_TITULOS if c['pilares']['vitrina'] >= corte), 0), "Un año sin títulos")

    if puesto > esperado and not sube:
        for k in ('hinchada', 'chequera'):
            _golpe(c, k, -min(TOPE_DEBAJO, POR_DEBAJO * (puesto - esperado)), "Quedar por debajo de su tamaño")

    reg = next((h for h in reversed(estado.get('historial') or [])
                if h.get('temporada') == temporada and h.get('equipo') == mi.nombre), {})
    obj = OBJETIVO.get(reg.get('objetivo_resultado', ''), 0)
    if obj:
        _golpe(c, 'hinchada', obj if obj > 0 else obj * (0.5 + esc * 0.25),
               "Superar el objetivo" if obj > 0 else "Fallar el objetivo")

    base = max(1, F.presupuesto_base(mi, getattr(liga, 'tipo', ''), division))
    if int(mi.balance) < 0:
        _golpe(c, 'chequera', SALDO_ROJO, "Cerrar en rojo")
    elif int(mi.balance) > base // 2:
        _golpe(c, 'chequera', SALDO_SANO, "Cerrar con ahorros")
    if reg.get('fallos_financieros'):
        _golpe(c, 'chequera', -3, "Fallar las metas de plata")

    casa = _de_la_casa_que_jugaron(estado)
    _golpe(c, 'cantera', CANTERA_BASE, "Hay que volver a llenarla")
    if casa:
        _golpe(c, 'cantera', min(CANTERA_TOPE, CANTERA_TITULAR * casa), "Los de la casa jugaron")
    from alpha_football import ciudad
    academia = ciudad.nivel(estado, 'academia')
    if academia > 1:
        _golpe(c, 'cantera', (academia - 1) * 0.75, "La academia")
    techo = ANCHO * (escalon_de(min(c['pilares'].values())) + 1)
    for k in PILARES:
        if k != 'ciudad' and c['pilares'][k] > techo:
            _sumar(c, k, -SIN_APOYO * (c['pilares'][k] - techo), "Lo demás no acompaña")
    c['pilares']['ciudad'] = round(_pilar_ciudad(_nivel_ciudad(estado), c['ciudad']), 2)

    ahora = total_de(c['pilares'])
    _poner(mi, ahora)
    c['ref'] = tamano(mi)
    previa = c['historia'][-1]['pilares'].get('ciudad') if c['historia'] else c['pilares']['ciudad']
    if round(c['pilares']['ciudad'] - previa, 1):
        c['movs'].setdefault('ciudad', {})["Obras"] = round(c['pilares']['ciudad'] - previa, 2)
    hecho = {'t': temporada, 'antes': antes, 'total': c['ref'], 'esc_antes': esc, 'esc': escalon(mi),
             'pilares': dict(c['pilares']), 'movs': c['movs']}
    c['historia'] = (c['historia'] + [hecho])[-30:]
    c['movs'] = {}
    return hecho


def _golpe(c: dict, pilar: str, puntos: float, motivo: str) -> None:
    """Lo del cierre: cuanto más alto está un pilar, menos lo sube un buen año y más lo baja uno malo."""
    v = float(c['pilares'][pilar])
    _sumar(c, pilar, puntos * (1.15 - v / 125 if puntos > 0 else 0.5 + v / 100), motivo)


def _de_la_casa_que_jugaron(estado: dict) -> int:
    """Cuántos canteranos tuyos jugaron de verdad esta temporada (antes de que se pongan a cero los partidos)."""
    mi = estado['mi_equipo']
    casa = (((estado.get('datos_carrera') or {}).get('cantera_casa') or {}).get(mi.nombre) or {}).get('chicos') or []
    ids = {(int(r['id']), r['apellido']) for r in casa if r.get('como') in ('subio', 'prestado')}
    return sum(1 for j in mi.jugadores if (int(j.id), j.apellido) in ids and int(j.partidos_jugados or 0) >= PARTIDOS_CANTERANO)


# --- lo que se cuenta y lo que repercute al cierre ────────────────────────────

def _signo(v: float) -> str:
    return f"{'+' if v >= 0 else '−'}{abs(v):.0f}"


def _contar(estado: dict, temporada: int, res: dict, fecha: dict) -> None:
    from alpha_football import noticias as N
    mi, h = estado.get('mi_equipo'), res['mio']
    if h:
        if not estado.get('despido_pendiente'):          # si te echaron, el balance se lo mandan a otro
            _correo(estado, h)
        if h['esc'] != h['esc_antes']:
            _cambio_de_escalon(estado, temporada, h)
        from alpha_football import logros
        logros.revisar(estado, temporada=temporada, jornada=int(getattr(estado.get('liga'), 'num_jornadas', 0) or 0))
    movidos = sorted(res['otros'], key=lambda x: -max(x[1], x[2]))
    for sube, titular in ((True, "{} ya es un club {}"), (False, "{} se achica: ahora es {}")):
        grupo = [x for x in movidos if (x[2] > x[1]) == sube]
        if not grupo:
            continue
        club, antes, ahora = grupo[0]
        nombre = nombre_escalon(ahora)
        nombre = nombre[0].lower() + nombre[1:]
        resto = [f"{c.nombre} ({nombre_escalon(b)})" for c, _a, b in grupo[1:6]]
        cuerpo = (f"Era {nombre_escalon(antes).lower()} y la temporada {temporada} lo cambió de barrio: más plata, más gente y otras "
                  "marcas en la camiseta." if sube else
                  f"Era {nombre_escalon(antes).lower()} y la temporada {temporada} le pasó la cuenta. El próximo presupuesto lo va a sentir.")
        if resto:
            cuerpo += (" También subieron: " if sube else " También bajaron: ") + ", ".join(resto) + "."
        N.publicar(estado, 'escalon', titular.format(club.nombre, nombre), cuerpo, importancia=3, equipos=[c for c, _a, _b in grupo[:6]],
                   categoria='ascenso' if sube else 'crisis', **fecha)


def _cambio_de_escalon(estado: dict, temporada: int, h: dict) -> None:
    """La ceremonia es la portada: noticia grande, y lo que cambia puertas adentro (moral, técnico, figuras)."""
    from alpha_football import noticias as N, directiva as D
    from alpha_football.vestuario import impulso_moral
    mi, sube, echado = estado['mi_equipo'], h['esc'] > h['esc_antes'], bool(estado.get('despido_pendiente'))
    nombre = nombre_escalon(h['esc'])
    minus = nombre[0].lower() + nombre[1:]
    if sube:
        titular = f"{mi.nombre} ya es un club {minus}"
        cuerpo = {2: "Se acabaron las rifas para pagar el bus. Hay presupuesto, hay marcas y hay un señor contando la taquilla.",
                  3: "Ya no preguntan dónde queda el estadio. Las figuras contestan el teléfono y los rivales anotan la fecha.",
                  4: "Marcas grandes, estadio lleno y una directiva que ya no aplaude los empates.",
                  5: "No queda escalón más alto. Desde hoy, quedar segundo es una crisis."}[h['esc']]
        cuerpo += f" El tamaño del club pasó de {h['antes']:.0f} a {h['total']:.0f} sobre 100."
    else:
        titular = f"{mi.nombre} baja un escalón: ahora es {minus}"
        cuerpo = (f"El tamaño del club cayó de {h['antes']:.0f} a {h['total']:.0f} sobre 100. Menos presupuesto, marcas más chicas y "
                  "figuras mirando la puerta de salida.")
    N.publicar(estado, 'escalon', titular, cuerpo, importancia=5, equipos=[mi], categoria='ascenso' if sube else 'crisis',
               temporada=temporada, accion=None if echado else {'pantalla': 'crecimiento_screen', 'texto': "VER EL CLUB"})
    if sube or not echado:                  # el despido ya le bajó la calificación
        D.ajustar_calif(estado, CALIF_ESCALON if sube else -CALIF_ESCALON)
    if sube:
        impulso_moral(estado, mi, 5, 'escalon')
    else:                   # lo siente todo el plantel, y más las figuras que piden un club más grande
        from alpha_football import capitan
        cap = capitan.de(mi)
        parte = {capitan.ALPHA: 3, 4: 2}.get(capitan.rango(cap), 1)        # un capitán que manda aguanta al grupo
        for j in mi.jugadores:
            j.moral = max(0, int(j.moral) - (12 if escalon_pedido(j.overall) > h['esc'] else 4) // parte)


def _correo(estado: dict, h: dict) -> None:
    from alpha_football import correo as C
    lineas = []
    for k in PILARES:
        movs = h['movs'].get(k) or {}
        motivos = ", ".join(m.lower() for m, _v in sorted(movs.items(), key=lambda x: -abs(x[1]))[:3])
        lineas.append(f"{NOMBRE[k]}: {h['pilares'][k]:.0f} ({_signo(sum(movs.values()))})" + (f". Por: {motivos}." if motivos else "."))
    flojo = min(PILARES, key=lambda k: h['pilares'][k])
    C.enviar(estado, 'presidente', f"El club, después de la temporada {h['t']}",
             f"Míster, así quedó el club: {nombre_escalon(h['esc'])}, {h['total']:.0f} sobre 100 (antes {h['antes']:.0f}).\n\n"
             + "\n".join(lineas) + f"\n\nLo que más nos frena: {NOMBRE[flojo].lower()}. {CONSEJO[flojo]}"
             + _la_cinta(estado), C.accion('crecimiento_screen', "VER EL CLUB"))


def _la_cinta(estado: dict) -> str:
    """Si el club creció más que su capitán, el presidente lo dice en el balance."""
    from alpha_football import capitan as K
    cap = K.de(estado['mi_equipo'])
    if cap is None or not K.falta(estado, cap):
        return ""
    return (f"\n\nY una cosa más: para lo que somos, la cinta pide al menos un {K.en_frase(K.pedido(estado))}. "
            f"{cap.nombre_corto} {'es ' + K.en_frase(K.rango(cap)) if K.rango(cap) else 'no es líder'}.")


# --- lo que da cada pilar (1.0 = como siempre) ────────────────────────────────

def factor(estado: dict, pilar: str) -> float:
    """±: un pilar por encima del tamaño del club suma en lo suyo; uno por debajo resta. 25 puntos = 10 %."""
    try:
        c = asegurar(estado)
        return 1.0 + _limitar((float(c['pilares'][pilar]) - float(c['ref'])) * 0.004, -0.10, 0.10) if c else 1.0
    except Exception as e:
        logger.error(f"crecimiento: no se pudo leer el efecto de {pilar}: {e}")
        return 1.0


def piso_popularidad(estado: dict) -> float:
    """Con una hinchada grande las camisetas nunca dejan de venderse."""
    c = asegurar(estado)
    return float(c['pilares']['hinchada']) * 0.5 if c else 0.0


def potencial_cantera(estado: dict) -> int:
    """Puntos de techo que se les suman a los juveniles nuevos."""
    c = asegurar(estado)
    return sum(1 for corte in (50, 70, 85) if c['pilares']['cantera'] >= corte) if c else 0


def marca_lejana(esc: int, marca: tuple) -> bool:
    """(marca, rubro, perfil, región): ¿esa marca no suele patrocinar a un club de ese escalón?"""
    mundial = marca[3] == 'global'
    return mundial and marca[2] != 'conservadora' if esc <= 2 else not mundial if esc >= 4 else False


def puesto_pedido(estado: dict, puesto_plantel: int) -> int:
    """El puesto desde el que la directiva calcula su meta. Un club respetado o más grande que su plantel responde por
    su nombre; el gigante, siempre por los dos primeros."""
    mi = estado['mi_equipo']
    esc = escalon(mi)
    if esc < 3:
        return puesto_plantel
    por_nombre = 1 + sum(1 for e in estado['liga'].equipos if e is not mi and tamano(e) > tamano(mi))
    puesto = (puesto_plantel + por_nombre + 1) // 2 if por_nombre < puesto_plantel else puesto_plantel
    return min(puesto, 2) if esc == 5 else puesto


def exigencia(estado: dict) -> int:
    """Cuánto pierde la confianza de la directiva con una derrota: un gigante no perdona."""
    return {1: 2, 5: 4}.get(escalon(estado['mi_equipo']), 3) if activo(estado) else 3


def info(estado: dict) -> Optional[dict]:
    """Todo lo que muestra la pantalla: tamaño aplicado, el que va dando la temporada, pilares y qué falta."""
    c = asegurar(estado)
    if c is None:
        return None
    mi = estado['mi_equipo']
    p, esc = c['pilares'], escalon(mi)
    va = total_de(p)
    flojo = min(PILARES, key=lambda k: p[k])
    previa = c['historia'][-1]['pilares'] if c['historia'] else None
    return {
        'club': mi.nombre, 'total': float(c['ref']), 'va': va, 'escalon': esc, 'nombre': nombre_escalon(esc),
        'siguiente': nombre_escalon(esc + 1) if esc < 5 else None,
        'faltan': round(max(0.0, esc * ANCHO - va), 1) if esc < 5 else 0.0,
        'flojo': flojo, 'frena': sum(p.values()) / len(p) - va > 0.2,
        'pilares': [{'clave': k, 'nombre': NOMBRE[k], 'valor': float(p[k]), 'escalon': escalon_de(p[k]),
                     'antes': float(previa[k]) if previa else None, 'que_es': QUE_ES[k], 'da': QUE_DA[k], 'consejo': CONSEJO[k],
                     'movs': sorted((c['movs'].get(k) or {}).items(), key=lambda x: -abs(x[1]))} for k in PILARES],
        'historia': c['historia']}


def salto_reciente(estado: dict) -> int:
    """+1 o −1 si tu club cambió de escalón al cerrar la temporada pasada; 0 si no."""
    c = asegurar(estado)
    h = c['historia'][-1] if c and c['historia'] else None
    if h is None or int(h['t']) != int(estado.get('temporada', 1) or 1) - 1:
        return 0
    return (h['esc'] > h['esc_antes']) - (h['esc'] < h['esc_antes'])


def ranking(estado: dict) -> list:
    """Los clubes de tu liga por tamaño: [(club, tamaño)]."""
    return sorted(((e, tamano(e)) for e in estado['liga'].equipos), key=lambda x: -x[1])
