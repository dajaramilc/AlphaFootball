# -*- coding: utf-8 -*-
"""
Alpha Football — LO QUE QUIERE EL JUGADOR.
Que un club pueda pagar no basta: el jugador compara el cartel del club que lo busca con el suyo, mira si va a
jugar, su edad, su contrato y de dónde es. `ganas` da la probabilidad (0 a 1) de que acepte y el motivo;
`quiere_ir` la sortea una sola vez por jugador, club y ventana (insistir cada día no lo convence).
Lo usan los fichajes de la IA (mercado_ia, rumores) y las ofertas que llegan por tus jugadores.
"""
from __future__ import annotations

import random
from typing import Any, Optional

from alpha_football.paises import factor_sueldo as _factor_sueldo
from alpha_football import estatus

FIGURA = 83                  # desde esta media el jugador elige: no baja de escalón porque le paguen
MARGEN_FIGURA = 5            # una figura acepta clubes con cartel hasta su media menos esto
VETERANO = 33                # desde esta edad acepta una liga menor si es la de su país, Arabia o Estados Unidos
ULTIMO_BAILE = 34            # a esta edad ya no vuelve a una liga grande desde una menor
LIGAS_RETIRO = ('arabia', 'mls')
QUIETUD_FIGURA = 0.35        # aun queriendo, un traspaso de una figura casi nunca se cierra en una ventana
QUIETUD_DEBUT = 0.30         # en la primera ventana de la carrera las figuras acaban de empezar en su club
LOCURA = 0.012               # por ventana: la figura que rompe la lógica y se va a un club menor (no en la primera)
MARGEN_LOCURA = 15           # aun así, el club no puede estar más lejos que esto de su media
QUIETUD_GRANDE = 0.40        # el que ya está en un club de élite se mueve menos
NOTA_FLOJA = 6.4             # con una media por debajo de esta viene en mal nivel
EDAD_TENTACION = 30          # desde esta edad el sueldo alto pesa mucho más
EDAD_FIGURA_JOVEN = 27       # figura joven (< 27 y media >= FIGURA) en club de élite casi nunca cede al dinero
PROB_SUELDO_FIGURA_ARABIA = 0.25   # 30+ atraído por Arabia cuando el cartel no alcanza
PROB_SUELDO_FIGURA_MLS = 0.15      # 30+ atraído por MLS cuando el cartel no alcanza
PROB_SUELDO_FIGURA_JOVEN = 0.03    # figura < 30 cuando el cartel no alcanza
CARTEL_ELITE = 82            # club de élite: las figuras jóvenes casi nunca lo dejan por sueldo
CARTEL_BAJO = 74             # club de cartel bajo: más fácil que el sueldo los convenza


def sueldo_liga(tipo: str, division: int = 1) -> float:
    """Multiplicador de sueldo de la liga (solo 1.ª división; las demás 1.0)."""
    try:
        if int(division or 1) != 1:
            return 1.0
        return _factor_sueldo(str(tipo or ''))
    except Exception:
        return 1.0


def texto_sueldo(tipo_c: str, tipo_v: str = '', div_c: int = 1, div_v: int = 1) -> str:
    """Frase corta cuando la liga compradora paga mucho más que la actual (vacía si no)."""
    try:
        sc = sueldo_liga(tipo_c, div_c)
        sv = sueldo_liga(tipo_v, div_v) if tipo_v else 1.0
        if sc <= sv or sv <= 0:
            return ""
        ratio = sc / sv
        if ratio >= 2.5:
            return "le triplican el sueldo"
        if ratio >= 1.8:
            return "le duplican el sueldo"
        return "le suben fuerte el sueldo"
    except Exception:
        return ""


def cartel(club: Any, tipo: str, division: int = 1, nivel: Optional[int] = None) -> float:
    """Qué tan atractivo es el club: el nivel de su once, más o menos la fuerza de su liga y su categoría."""
    from alpha_football.market import fuerza_liga, nivel_club
    nivel = nivel_club(club) if nivel is None else nivel
    from alpha_football.crecimiento import cartel as por_crecer      # lo que ganó o perdió de tamaño en esta partida
    return nivel + 0.4 * (fuerza_liga(tipo) - 85) - (6 if int(division or 1) != 1 else 0) + por_crecer(club)


def es_retiro(jugador: Any, tipo_c: str, tipo_v: str = '') -> bool:
    """Un veterano que baja un escalón por gusto: a su país, a Arabia o a Estados Unidos."""
    if int(getattr(jugador, 'edad', 27) or 27) < VETERANO or tipo_c == tipo_v:
        return False
    return tipo_c in LIGAS_RETIRO or _de_su_pais(jugador, tipo_c)


def _de_su_pais(jugador: Any, tipo: str) -> bool:
    from alpha_football.paises import PAISES
    pais = next((p['nombre'] for p in PAISES if p['liga_id'] == tipo), '')
    return bool(pais) and getattr(jugador, 'nacionalidad', '') == pais


def _debut(estado: Optional[dict]) -> bool:
    return int((estado or {}).get('temporada', 1) or 1) <= 1 and _ventana(estado) != 'invierno'


def locura(jugador: Any, estado: Optional[dict]) -> bool:
    """La sorpresa del mercado: unas pocas figuras por año aceptan un destino que nadie esperaba."""
    if int(jugador.overall) < FIGURA or not isinstance(estado, dict) or _debut(estado):
        return False
    semilla = f"locura|{estado.get('temporada', 1)}|{_ventana(estado)}|{jugador.nombre_completo}|{getattr(jugador, 'id', '')}"
    return random.Random(semilla).random() < LOCURA


def _titular(club: Any, media: int, posicion: str, sin: Any = None) -> bool:
    """¿Sería de los que juegan? (1 portero, 4 defensas, 3 medios, 3 delanteros)."""
    cupo = {'POR': 1, 'DEF': 4, 'MED': 3, 'DEL': 3}.get(posicion, 3)
    return sum(1 for x in club.jugadores if x is not sin and x.posicion == posicion and x.overall >= media) < cupo


def _sobra(jugador: Any) -> float:
    """Lo que su nombre pide por encima de lo que pide su media (0 a 3 puntos de cartel)."""
    return max(0.0, min(3.0, (estatus.renombre(jugador) - estatus.renombre_normal(jugador.overall)) / 12))


def _mal_momento(jugador: Any) -> bool:
    nota, pj = float(getattr(jugador, 'promedio_nota', 0) or 0), int(getattr(jugador, 'partidos_jugados', 0) or 0)
    return (pj >= 5 and 0 < nota < NOTA_FLOJA) or getattr(jugador, 'forma', '') in ('pesima', 'mala')


def cede(jugador: Any) -> float:
    """Los puntos de cartel que perdona una estrella mundial cuando ya está mayor o viene en mal nivel (0 a 5)."""
    from alpha_football import reglas
    if not reglas.de('ultimo_baile'):
        return 0.0
    if estatus.renombre(jugador) < estatus.ESTRELLA:
        return 0.0
    edad = int(getattr(jugador, 'edad', 27) or 27)
    return min(5.0, max(0, edad - VETERANO) + (2.0 if _mal_momento(jugador) else 0.0))


def _extra(jugador: Any) -> float:
    return _sobra(jugador) - cede(jugador)


def _otra_vez(jugador: Any, comprador: Any, estado: Optional[dict]) -> bool:
    """¿Esta ventana se anima a empezar de nuevo en ese club, aunque ya esté mayor? Solo las estrellas mundiales, la mitad de las veces."""
    if cede(jugador) <= 0:
        return False
    semilla = f"baile|{(estado or {}).get('temporada', 1)}|{_ventana(estado) if estado else ''}|{jugador.nombre_completo}|{comprador.nombre}"
    return random.Random(semilla).random() < 0.5


def ganas(jugador: Any, vendedor: Any, tipo_v: str, div_v: int, comprador: Any, tipo_c: str, div_c: int,
          estado: Optional[dict] = None) -> tuple[float, str]:
    """(probabilidad de aceptar, motivo principal si no quiere). `vendedor` None = está libre."""
    from alpha_football.data.clasicos import es_clasico
    media, edad = int(jugador.overall), int(getattr(jugador, 'edad', 27) or 27)
    renombre = estatus.renombre(jugador)
    extra = _extra(jugador)
    cartel_c = cartel(comprador, tipo_c, div_c)
    retiro = es_retiro(jugador, tipo_c, tipo_v)
    sueldo_c = sueldo_liga(tipo_c, div_c)
    sueldo_v = sueldo_liga(tipo_v, div_v) if vendedor is not None else 1.0
    salto_sueldo = sueldo_c / sueldo_v if sueldo_v > 0 else sueldo_c
    frase_sueldo = texto_sueldo(tipo_c, tipo_v if vendedor is not None else '', div_c, div_v if vendedor is not None else 1)
    if (vendedor is not None and cartel_c >= media - MARGEN_LOCURA and not es_clasico(vendedor, comprador)
            and locura(jugador, estado)):
        return 0.8, ""
    juega = _titular(comprador, media, jugador.posicion)
    if media >= FIGURA and cartel_c < media - MARGEN_FIGURA + extra and not retiro:
        if salto_sueldo <= 1.0:
            return 0.0, "busca un club de más nivel"
        if vendedor is not None and es_clasico(vendedor, comprador) and not getattr(jugador, 'pide_salir', False):
            return 0.0, "no va a jugar en el rival de siempre"
        cartel_v = cartel(vendedor, tipo_v, div_v) if vendedor is not None else 0.0
        jugaba = _titular(vendedor, media, jugador.posicion, jugador) if vendedor is not None else False
        if edad >= EDAD_TENTACION:
            p_fig = PROB_SUELDO_FIGURA_ARABIA if salto_sueldo >= 2.5 else PROB_SUELDO_FIGURA_MLS
            if getattr(jugador, 'personalidad', '') == 'mercenario':
                p_fig += 0.10
            if vendedor is not None and not jugaba:
                p_fig += 0.08
            if vendedor is not None and cartel_v < CARTEL_BAJO:
                p_fig += 0.08
            if getattr(jugador, 'pide_salir', False) or getattr(jugador, 'transferible', False):
                p_fig += 0.10
            if 0 < int(getattr(jugador, 'contrato_anios', 0) or 0) <= 1:
                p_fig += 0.05
            if not juega:
                p_fig *= 0.5
            return max(0.0, min(0.65, p_fig)), frase_sueldo or "el sueldo lo tienta"
        p_fig = PROB_SUELDO_FIGURA_JOVEN
        if salto_sueldo < 2.5:
            p_fig *= 0.7
        if edad < EDAD_FIGURA_JOVEN and vendedor is not None and cartel_v >= CARTEL_ELITE:
            p_fig *= 0.35
        else:
            if getattr(jugador, 'personalidad', '') == 'mercenario':
                p_fig += 0.02
            if vendedor is not None and (not jugaba or cartel_v < CARTEL_BAJO):
                p_fig += 0.03
        if not juega:
            p_fig *= 0.5
        return max(0.0, min(0.12, p_fig)), frase_sueldo or "solo iría por el sueldo"
    if vendedor is None:
        if cartel_c < media - 12 + extra and not retiro:
            if salto_sueldo > 1.0:
                p_libre = ((PROB_SUELDO_FIGURA_ARABIA if salto_sueldo >= 2.5 else PROB_SUELDO_FIGURA_MLS)
                           if edad >= EDAD_TENTACION else PROB_SUELDO_FIGURA_JOVEN)
                return p_libre, frase_sueldo or "el sueldo lo tienta"
            return 0.0, "busca un club de más nivel"
        p_libre = 0.9 if juega else 0.5
        from alpha_football.crecimiento import tamano
        p_libre += max(-0.15, min(0.15, (renombre - 50) / 100 * (tamano(comprador) - 50) / 100))
        if salto_sueldo > 1.0:
            p_libre = min(1.0, p_libre + 0.12 * (salto_sueldo - 1.0))
        return max(0.0, min(1.0, p_libre)), "" if juega else "cree que no va a jugar"
    cartel_v = cartel(vendedor, tipo_v, div_v)
    if edad >= ULTIMO_BAILE and cartel_c > cartel_v + 4 and not _de_su_pais(jugador, tipo_c) and not _otra_vez(jugador, comprador, estado):
        return 0.0, "a su edad no quiere volver a empezar"
    if es_clasico(vendedor, comprador) and not getattr(jugador, 'pide_salir', False):
        return 0.0, "no va a jugar en el rival de siempre"
    delta = cartel_c - cartel_v
    motivo = "no ve que dé un salto" if delta < 3 else "está a gusto en su club"
    p = 0.5 + max(-0.6, min(0.4, delta * 0.08))
    from alpha_football.crecimiento import tamano
    p += max(-0.15, min(0.15, (renombre - 50) / 100 * (tamano(comprador) - tamano(vendedor)) / 100))
    jugaba = _titular(vendedor, media, jugador.posicion, jugador)
    if juega and not jugaba:
        p += 0.35
    elif jugaba and not juega:
        p -= 0.45
        motivo = "cree que no va a jugar"
    if retiro:
        p = max(p, 0.25 + 0.05 * min(6, edad - VETERANO))
    if getattr(jugador, 'pide_salir', False) or getattr(jugador, 'transferible', False):
        p += 0.30
    if getattr(jugador, 'personalidad', '') == 'mercenario':
        p += 0.10
    if 0 < int(getattr(jugador, 'contrato_anios', 0) or 0) <= 1:
        p += 0.10
    if salto_sueldo > 1.0:
        escala = salto_sueldo - 1.0
        figura_joven_elite = (media >= FIGURA and edad < EDAD_FIGURA_JOVEN and cartel_v >= CARTEL_ELITE)
        if figura_joven_elite:
            # Figura joven en club de élite: el sueldo casi nunca la convence de bajar escalón
            p = min(PROB_SUELDO_FIGURA_JOVEN, max(0.0, p) + 0.01) if delta < 0 else p + 0.02
        else:
            bono = 0.08 * escala
            if edad >= EDAD_TENTACION:
                bono += 0.10 * min(2.0, escala)
            if getattr(jugador, 'personalidad', '') == 'mercenario':
                bono += 0.10
            if not jugaba:
                bono += 0.08
            if cartel_v < CARTEL_BAJO:
                bono += 0.08
            p_antes = p
            p += bono
            if bono >= 0.08 and (delta < 3 or p_antes < 0.5) and motivo != "cree que no va a jugar":
                motivo = frase_sueldo or "el sueldo lo tienta"
    return max(0.0, min(1.0, p)), motivo


def inquietud(jugador: Any, vendedor: Any, tipo_v: str, div_v: int, estado: Optional[dict] = None) -> float:
    """Probabilidad de que el jugador esté abierto a irse en esta ventana, lo busque quien lo busque. Va aparte de
    `ganas` porque a una figura la buscan muchos clubes: sorteándolo club por club siempre acabaría moviéndose."""
    if getattr(jugador, 'pide_salir', False) or locura(jugador, estado):
        return 1.0
    p = 1.0
    if int(jugador.overall) >= FIGURA:
        p = QUIETUD_FIGURA
        if cartel(vendedor, tipo_v, div_v) >= FIGURA and _titular(vendedor, jugador.overall, jugador.posicion, jugador):
            p *= QUIETUD_GRANDE
        if _debut(estado):
            p *= QUIETUD_DEBUT
    if (p > 0 and vendedor is not None and sum(x.overall > jugador.overall for x in vendedor.jugadores) < 8      # un ídolo juega
            and estatus.carino(jugador, vendedor, estado) >= estatus.IDOLO):
        p *= 0.5
    return p


def _ventana(estado: Optional[dict]) -> str:
    try:
        from alpha_football import temporada
        return 'invierno' if temporada.ventana_actual(estado) == 'invierno' else 'verano'
    except Exception:
        return 'verano'


def quiere_ir(jugador: Any, vendedor: Any, tipo_v: str, div_v: int, comprador: Any, tipo_c: str, div_c: int,
              estado: Optional[dict] = None) -> bool:
    """La decisión, siempre la misma para ese jugador y ese club durante toda la ventana."""
    p, _motivo = ganas(jugador, vendedor, tipo_v, div_v, comprador, tipo_c, div_c, estado)
    if p <= 0:
        return False
    semilla = (f"voluntad|{(estado or {}).get('temporada', 1)}|{_ventana(estado)}|{jugador.nombre_completo}|"
               f"{getattr(jugador, 'id', '')}|")
    if random.Random(semilla).random() >= inquietud(jugador, vendedor, tipo_v, div_v, estado):
        return False
    return random.Random(semilla + comprador.nombre).random() < p


def elegir_destino(jugador: Any, vendedor: Any, tipo_v: str, div_v: int, clubes: list, azar: Any,
                   estado: Optional[dict] = None) -> Optional[tuple]:
    """De los clubes que pueden pagarlo [(club, tipo)], todos de 1ª, el que elige un jugador que SÍ se va. Pesa lo
    que le gusta cada uno; si ninguno le gusta, el de cartel más cercano a su media."""
    if not clubes:
        return None
    pesos = [ganas(jugador, vendedor, tipo_v, div_v, c, t, 1, estado)[0] for c, t in clubes]
    pesos = [p if abs(cartel(c, t) - jugador.overall) <= 12 or es_retiro(jugador, t, tipo_v)
             or sueldo_liga(t, 1) > sueldo_liga(tipo_v, div_v) else 0
             for p, (c, t) in zip(pesos, clubes)]
    if sum(pesos) > 0:
        return azar.choices(clubes, weights=pesos)[0]
    return min(clubes, key=lambda c: abs(cartel(c[0], c[1]) - jugador.overall))


def liga_de(estado: dict, club: Any) -> tuple[str, int]:
    """(tipo, división) de la liga donde juega el club; la tuya si no está en ninguna."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    for liga, tipo, div in ligas_de_la_partida(estado or {}):
        if any(e is club for e in liga.equipos):
            return tipo, div
    return str(getattr((estado or {}).get('liga'), 'tipo', '') or ''), int(getattr((estado or {}).get('liga'), 'division', 1) or 1)


def interesados(jugador: Any, mi_equipo: Any, clubes: list, estado: Optional[dict]) -> list:
    """De los clubes que podrían ofertar por un jugador TUYO, los que él escucharía (sin sortear: tú decides
    si lo vendes). Si no le gusta ninguno, lista vacía."""
    if not isinstance(estado, dict):
        return list(clubes)
    tipo_v, div_v = liga_de(estado, mi_equipo)
    donde = {id(e): (t, d) for liga, t, d in _ligas(estado) for e in liga.equipos}
    return [c for c in clubes if ganas(jugador, mi_equipo, tipo_v, div_v, c,
                                       *donde.get(id(c), (tipo_v, 1)), estado)[0] > 0]


def _ligas(estado: dict) -> list:
    from alpha_football.mercado_ia import ligas_de_la_partida
    return ligas_de_la_partida(estado)


# ── Cuando el que ficha eres tú ──────────────────────────────────────────────
CONVENCIBLE = 4              # con el club a esta distancia de lo que busca, todavía lo convence un buen sueldo
RECARGO_CONVENCER = 1.6
FIGURA_MIRA_CINTA, RECARGO_CINTA = 80, 0.1      # a un vestuario sin capitán que mande, la figura le cobra la entrada
RECARGO_ESCALON = 1.25       # lo que pide de más si al club le falta un escalón para lo que él busca
LOCURA_CONTIGO = 0.06        # la excepción: la figura que se ilusiona con tu proyecto sin que nadie se lo explique


def opinion(estado: Optional[dict], jugador: Any, club: Any) -> dict:
    """Qué piensa de irse contigo: {'quiere', 'texto', 'exigencia'}. `exigencia` multiplica el sueldo que pide
    (también queda en el jugador para negociacion.salario_pedido). Es la misma toda la ventana, sin sorteos ocultos."""
    libre = {'quiere': True, 'texto': "Le gusta tu club", 'exigencia': 1.0}
    mi = (estado or {}).get('mi_equipo') if isinstance(estado, dict) else None
    if mi is None:
        return libre
    tipo_c, div_c = liga_de(estado, mi)
    tipo_v, div_v = liga_de(estado, club) if club is not None else ('', 1)
    sueldo_c = sueldo_liga(tipo_c, div_c)
    sueldo_v = sueldo_liga(tipo_v, div_v) if club is not None else 1.0
    salto_sueldo = sueldo_c / sueldo_v if sueldo_v > 0 else sueldo_c
    vuelve_mas_fuerte = False
    try:
        if club is not None and sueldo_v > sueldo_c and int(div_c or 1) == 1:
            from alpha_football.market import fuerza_liga
            vuelve_mas_fuerte = fuerza_liga(tipo_c) > fuerza_liga(tipo_v)
    except Exception:
        vuelve_mas_fuerte = False
    jugador._ctx_sueldo = (sueldo_c, sueldo_v, vuelve_mas_fuerte)
    p, motivo = ganas(jugador, club, tipo_v, div_v, mi, tipo_c, div_c, estado)
    extra = _extra(jugador)
    faltan = jugador.overall - MARGEN_FIGURA + extra - cartel(mi, tipo_c, div_c)
    n = max(1, round(faltan - CONVENCIBLE))
    if p <= 0 and "nivel" in motivo:
        semilla = f"contigo|{estado.get('temporada', 1)}|{_ventana(estado)}|{jugador.nombre_completo}|{mi.nombre}"
        if random.Random(semilla).random() < LOCURA_CONTIGO:
            res = {'quiere': True, 'texto': "Se ilusionó con tu proyecto, contra todo pronóstico", 'exigencia': 1.15}
        elif faltan <= CONVENCIBLE:
            res = {'quiere': True, 'texto': "Busca un club más grande: solo viene por un gran sueldo",
                   'exigencia': RECARGO_CONVENCER}
        else:
            res = {'quiere': False, 'exigencia': 1.0,
                   'texto': f"No quiere ir: busca un club más grande (sube {n} {'punto' if n == 1 else 'puntos'} tu once)"}
    elif p <= 0 and "edad" in motivo:
        res = {'quiere': False, 'texto': "No quiere ir: a su edad no quiere volver a empezar", 'exigencia': 1.0}
    elif (salto_sueldo > 1.0 and jugador.overall >= FIGURA and faltan > 0
          and not es_retiro(jugador, tipo_c, tipo_v) and p < 0.10):
        # Figura joven frente a un club de Arabia/MLS: casi siempre rechaza pese al sueldo
        semilla = f"sueldo_contigo|{estado.get('temporada', 1)}|{_ventana(estado)}|{jugador.nombre_completo}|{mi.nombre}"
        if faltan <= CONVENCIBLE:
            res = {'quiere': True, 'texto': "Le brillaron los ojos con el sueldo", 'exigencia': 1.25}
        elif random.Random(semilla).random() < p:
            res = {'quiere': True, 'texto': "Le brillaron los ojos con el sueldo", 'exigencia': 1.1}
        else:
            res = {'quiere': False, 'exigencia': 1.0,
                   'texto': f"No quiere ir: busca un club más grande (sube {n} {'punto' if n == 1 else 'puntos'} tu once)"}
    elif salto_sueldo > 1.0:
        exigencia = round(1.0 + max(0.0, 0.35 - p), 2)
        texto = ("Pide más sueldo: cree que no va a jugar" if motivo == "cree que no va a jugar" and p < 0.25
                 else "Le brillaron los ojos con el sueldo")
        res = {'quiere': True, 'exigencia': exigencia, 'texto': texto}
    else:
        exigencia = round(1.0 + max(0.0, 0.5 - p), 2)
        res = {'quiere': True, 'exigencia': exigencia,
               'texto': "Le gusta tu club" if exigencia <= 1.05 or not motivo
               else f"Pide más sueldo: {motivo}"}
    if res['quiere'] and not es_retiro(jugador, tipo_c, tipo_v) and "proyecto" not in res['texto']:
        _mirar_escalon(jugador, mi, res, salto_sueldo=salto_sueldo)
        from alpha_football import capitan
        if jugador.overall >= FIGURA_MIRA_CINTA and res['quiere'] and capitan.falta(estado) >= 2 and res['exigencia'] < RECARGO_CONVENCER:
            if res['texto'].startswith("Le gusta"):
                res['texto'] = "Pide más sueldo: dice que en ese vestuario no manda nadie"
            res['exigencia'] = round(res['exigencia'] + RECARGO_CINTA, 2)
    if not res['quiere'] and _sobra(jugador) > 0 and estatus.renombre(jugador) >= estatus.LEYENDA and 'grande' in res['texto']:
        from alpha_football.crecimiento import nombre_escalon, escalon
        res['texto'] = f"No quiere ir: es una leyenda y tu club todavía es {nombre_escalon(escalon(mi)).lower()}"
    from alpha_football.prensa_mercado import exigencia as por_la_prensa
    dijiste = por_la_prensa(estado, jugador)         # lo que soltaste de él en la rueda de prensa
    if res['quiere'] and dijiste != 1.0:
        res['exigencia'] = round(res['exigencia'] * dijiste, 2)
        if dijiste > 1 or res['texto'].startswith("Le gusta"):
            res['texto'] = "Le gustó lo que dijiste de él en la prensa" if dijiste < 1 else "Pide más sueldo: le cayó mal lo que dijiste de él"
    jugador.exigencia = res['exigencia']
    return res


def _mirar_escalon(jugador: Any, mi: Any, res: dict, salto_sueldo: float = 1.0) -> None:
    """Un buen once no basta: la figura también mira el tamaño del club (crecimiento.py). Con un escalón de menos pide
    más; con dos, ni contesta. Un capitán de mucho mando vale por un escalón."""
    from alpha_football import crecimiento as CRE
    pide, tiene = CRE.escalon_pedido(jugador.overall), CRE.escalon(mi)
    renombre = estatus.renombre(jugador)
    extra, afloja = _sobra(jugador), cede(jugador)
    if extra > 0:
        pide = max(pide, 4 if renombre >= 78 else 3 if renombre >= 64 else 1)
    if salto_sueldo > 1.0 and int(getattr(jugador, 'edad', 27) or 27) >= EDAD_TENTACION:
        pide -= 1                                                 # el sueldo de Arabia/MLS vale un escalón para 30+
    if tiene >= pide:
        return
    if afloja > 0:                                                # mayor o en mal nivel: le sirve un club más modesto
        pide -= 2 if afloja >= 4 else 1
        if tiene >= pide:
            res['texto'] = "Viene en mal nivel: contigo quiere volver a brillar" if _mal_momento(jugador) else "Quiere su último baile, y le gusta tu club"
            return
    from alpha_football import capitan
    cap = capitan.de(mi)
    if cap is not None and capitan.convence(cap):                # el líder de la cinta lo llama: vale por un escalón
        pide -= 1
        if tiene >= pide:
            res['texto'] = f"Lo convenció {cap.apellido}, tu capitán"
            return
    if extra > 0:
        estrella = next((j for j in mi.jugadores if j is not jugador and estatus.renombre(j) >= 78
                         and estatus.renombre(j) > renombre), None)
        if estrella is not None:
            pide -= 1
            if tiene >= pide:
                res['texto'] = f"Quiere jugar con {estrella.apellido}"
                return
    nombre = CRE.nombre_escalon(tiene).lower()
    if pide - tiene >= 2:
        res.update(quiere=False, exigencia=1.0,
                   texto=f"No quiere ir: el club todavía es {nombre} y él busca uno {CRE.nombre_escalon(pide).lower()}")
        if extra > 0 and renombre >= estatus.LEYENDA:
            res['texto'] = f"No quiere ir: es una leyenda y tu club todavía es {nombre}"
    elif res['exigencia'] < RECARGO_CONVENCER:
        res.update(exigencia=round(min(RECARGO_CONVENCER, res['exigencia'] * RECARGO_ESCALON), 2),
                   texto=f"Pide más sueldo: el club todavía es {nombre}")
