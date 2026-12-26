# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Cantera (v4.8.0)
Juveniles del club aparte de la plantilla. La cantera del user vive en datos_carrera['cantera']
(lista de dicts, va con el guardado) y se renueva dos veces por temporada: inicio y mitad.
Los clubes de la IA no guardan lista: en cada renovación suben uno directo a su plantilla.
"""
from __future__ import annotations

import logging
import random
from typing import Any, Optional

from alpha_football.posiciones import puesto_de

logger = logging.getLogger(__name__)

TAMANO_INICIAL, TAMANO_MIN, TAMANO_MAX = 8, 6, 12
EDAD_SALIDA = 20                 # a esta edad sin subir, se va
PROB_JOYA_USER = 0.08            # por renovación (máximo una)
PROB_JOYA_IA = 0.01              # por canterano de la IA: muy raro
POTENCIAL_IA = (-4, 6)           # potencial del canterano de la IA respecto de la media de su once
BRECHA_IA = (3, 9)               # cuánto le falta de media para su potencial al subir
EDAD_CANTERANO_IA = (18, 21)
PLANTILLA_CANTERA_IA = 26        # con esta plantilla, subir uno saca al peor suplente
EDAD_VETERANO_IA = 33            # desde aquí, el suplente de la IA se va
BRECHA_MIN = 10                  # v0.4.18.0: mínimo de diferencia entre media y potencial de un canterano
TOPE_MEDIA = 99 - BRECHA_MIN     # v0.4.18.0: con el potencial en 99 como máximo, la media llega a 89
PESOS_POSICION = (('POR', 1), ('DEF', 3), ('MED', 3), ('DEL', 2))


def _dc(estado: dict) -> dict:
    return estado.setdefault('datos_carrera', {})


def _tipo_liga(estado: dict, equipo: Any) -> str:
    """Tipo ('premier', 'laliga'...) de la liga donde juega el club; '' si no se encuentra."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    for liga, tipo, _div in ligas_de_la_partida(estado):
        if any(e is equipo for e in liga.equipos):
            return tipo
    return ''


def _siguiente_id(estado: dict) -> int:
    """Mismo contador que los regens (datos_carrera['regen_id']): ids únicos en la carrera."""
    dc = _dc(estado)
    nuevo = int(dc.get('regen_id', 700000) or 700000)
    dc['regen_id'] = nuevo + 1
    return nuevo


def _hito(estado: dict) -> str:
    """'<temporada>-inicio' hasta la mitad de la temporada y '<temporada>-mitad' desde ahí (v0.4.13.0: por fecha)."""
    from alpha_football import temporada as T
    return f"{int(estado.get('temporada', 1) or 1)}-{'mitad' if T.segunda_mitad(estado) else 'inicio'}"


def generar_canterano(estado: dict, equipo: Any, rng: random.Random, joya: bool = False,
                      posicion: Optional[str] = None) -> Any:
    """Juvenil del club. Normal: lejos del once. Joya: casi al nivel del once."""
    from alpha_football.models import Jugador
    from alpha_football.market import nivel_club
    from alpha_football.nombres import nombre_unico
    from alpha_football.retiros import PAIS_POR_LIGA, _atributos_para
    nivel = int(nivel_club(equipo))
    plus = techo = 0                          # la academia de tu ciudad deportiva y el pilar de la cantera
    if equipo is estado.get('mi_equipo'):
        from alpha_football import ciudad
        plus = ciudad.extra(estado, 'academia')
        from alpha_football import crecimiento
        techo = crecimiento.potencial_cantera(estado)
    if joya:
        ovr = min(TOPE_MEDIA, max(40, nivel - rng.randint(0, 4)))
        potencial, edad = ovr + rng.randint(BRECHA_MIN, 14), rng.randint(16, 18)       # v0.4.18.0: antes +5 a +12
    else:
        ovr = min(TOPE_MEDIA, max(40, nivel - rng.randint(18, 28)))
        potencial, edad = ovr + rng.randint(BRECHA_MIN, 20), rng.randint(15, 18)       # v0.4.18.0: antes +8 a +20
    from alpha_football import club_propio as CPR      # la cantera del club que fundaste
    mas_media, mas_potencial, _p = CPR.bonus_cantera(estado, equipo)
    ovr = max(40, min(TOPE_MEDIA, ovr + mas_media + plus))
    potencial += mas_potencial + plus + techo
    # Techo a los 16-17 años: 68 normal y 72 para la joya, aunque la cantera esté al máximo.
    if edad in (16, 17):
        tope_edad = 72 if joya else 68
        if ovr > tope_edad:
            potencial -= (ovr - tope_edad)
            ovr = tope_edad
    if posicion is None:
        posicion = rng.choices([p for p, _ in PESOS_POSICION], weights=[w for _, w in PESOS_POSICION])[0]
    pais = PAIS_POR_LIGA.get(_tipo_liga(estado, equipo), '')
    nombre, apellido = nombre_unico(pais, rng)
    ataque, defensa, fisico, tecnica, mental = _atributos_para(posicion, ovr, rng)
    j = Jugador(nombre=nombre, apellido=apellido, posicion=posicion,
                ataque=ataque, defensa=defensa, fisico=fisico, tecnica=tecnica, mental=mental,
                id=_siguiente_id(estado), edad=edad, potencial=min(99, potencial),
                nacionalidad=pais, joya=joya)
    _asegurar_brecha(j)
    puesto_de(j)
    return j


def _falta_brecha(j: Any) -> bool:
    """v0.4.18.0: ¿el potencial queda a menos de BRECHA_MIN de la media (y aún se puede subir)?"""
    return int(j.potencial) < min(99, int(j.overall) + BRECHA_MIN)


def _asegurar_brecha(j: Any) -> None:
    """v0.4.18.0: sube el potencial hasta dejarlo a BRECHA_MIN de la media (tope 99)."""
    if _falta_brecha(j):
        j.potencial = min(99, int(j.overall) + BRECHA_MIN)


def _guardar(estado: dict, jugadores: list) -> None:
    _dc(estado)['cantera'] = [j.to_dict() for j in jugadores]


def cantera(estado: dict) -> list:
    """Canteranos del club del user (objetos nuevos en cada llamada: identificar por id).
    Si no hay cantera, está corrupta o es de otro club, se genera para el club actual."""
    from alpha_football.models import Jugador
    mi = estado.get('mi_equipo')
    if mi is None:
        return []
    dc = _dc(estado)
    crudos = dc.get('cantera')
    valida = (isinstance(crudos, list) and dc.get('cantera_club') == mi.nombre
              and all(isinstance(c, dict) and c.get('nombre') and 'ataque' in c for c in crudos))
    if not valida:
        rng = random.Random()
        jugadores = [generar_canterano(estado, mi, rng) for _ in range(TAMANO_INICIAL)]
        dc['cantera_club'] = mi.nombre
        dc['cantera_ultima'] = _hito(estado)     # recién creada: no se renueva en esta misma mitad
        _guardar(estado, jugadores)
        return jugadores
    lista = [Jugador.from_dict(c) for c in crudos]
    if any(_falta_brecha(j) for j in lista):         # v0.4.18.0: cantera de una partida anterior (menos de 10 de diferencia)
        for j in lista:
            _asegurar_brecha(j)
        _guardar(estado, lista)
    return lista


def _prob_salida(j: Any) -> float:
    """Los de más potencial se quedan más."""
    pot = int(getattr(j, 'potencial', 0) or 0)
    return 0.10 if pot >= 80 else (0.25 if pot >= 70 else 0.40)


def _crecer(j: Any, rng: random.Random) -> int:
    """v0.4.18.0: sube de +2 a +5 de media (tope TOPE_MEDIA) y su potencial sube lo mismo, así que
    siempre queda a BRECHA_MIN o más de la media. Retorna cuánto subió la media."""
    antes = int(j.overall)
    sube = min(rng.randint(2, 5), max(0, TOPE_MEDIA - antes))
    for attr in ('ataque', 'defensa', 'fisico', 'tecnica', 'mental'):
        setattr(j, attr, min(99, getattr(j, attr) + sube))
    real = int(j.overall) - antes                    # un atributo en 99 puede frenar la subida
    j.potencial = min(99, int(j.potencial) + real)
    _asegurar_brecha(j)
    return real


def renovar(estado: dict, rng: Optional[random.Random] = None) -> dict:
    """Renovación semestral de la cantera del user: crecen, cumplen años (solo al inicio de
    temporada), algunos se van y llegan nuevos. Retorna el resumen para el correo."""
    from alpha_football import cantera_vida as VIDA
    azar = rng or random.Random()
    mi = estado.get('mi_equipo')
    inicio = _hito(estado).endswith('inicio')
    mejoran, se_van, quedan = [], [], []
    # Relevos recién llegados por retiros en este mismo cierre: no se descartan, envejecen ni crecen en esta renovación.
    raw_prot = _dc(estado).get('cantera_regens_nuevos')
    protegidos = {int(x) for x in raw_prot if isinstance(x, (int, float))} if isinstance(raw_prot, list) else set()
    for j in cantera(estado):
        if j.id in protegidos:
            quedan.append(j)
            continue
        sube = _crecer(j, azar)
        if inicio:
            j.edad += 1
        if j.edad >= EDAD_SALIDA:
            se_van.append((j, 'edad'))
        elif not j.joya and azar.random() < VIDA.prob_salida(estado, j, _prob_salida(j)):
            se_van.append((j, 'no_renovo'))
        else:
            quedan.append(j)
            if sube:
                mejoran.append((j, sube))
    from alpha_football import ciudad, club_propio as CPR
    prob_joya = CPR.bonus_cantera(estado, mi)[2]
    hay_joya = azar.random() < (PROB_JOYA_USER if prob_joya is None else prob_joya) * (1.0 + ciudad.PASO_JOYA * ciudad.extra(estado, 'academia'))
    llegan = [generar_canterano(estado, mi, azar, joya=(hay_joya and i == 0)) for i in range(azar.randint(2, 4))]
    ids_nuevos = {j.id for j in llegan} | protegidos
    quedan += llegan
    while len(quedan) > TAMANO_MAX:                      # sobran: se van los de menor potencial (ni nuevos ni joyas)
        viejos = [j for j in quedan if j.id not in ids_nuevos and not j.joya]
        if not viejos:
            break
        sobra = min(viejos, key=lambda j: j.potencial)
        quedan.remove(sobra)
        se_van.append((sobra, 'no_renovo'))
        mejoran = [(j, s) for j, s in mejoran if j.id != sobra.id]
    while len(quedan) < TAMANO_MIN:
        nuevo = generar_canterano(estado, mi, azar)
        quedan.append(nuevo)
        llegan.append(nuevo)
    _guardar(estado, quedan)
    _dc(estado).pop('cantera_regens_nuevos', None)
    res = {'llegan': llegan, 'se_van': se_van, 'mejoran': mejoran, 'joya': llegan[0] if hay_joya else None}
    try:
        VIDA.tras_renovar(estado, res)
    except Exception as e:
        logger.error(f"No se pudo poner al día el cuaderno de la cantera: {e}", exc_info=True)
    return res


_MOTIVO = {'edad': "cumplió la edad límite", 'no_renovo': "no siguió en el club"}


def _linea(j: Any) -> str:
    from alpha_football.correo import negrita
    return f"{negrita(j.nombre_completo)} ({j.posicion}, {j.edad} años, media {j.overall})"


def _correo_informe(estado: dict, res: dict) -> None:
    from alpha_football import correo as C
    joya = res.get('joya')
    partes = []
    # v0.4.27.0: cada lista con un jugador por párrafo (línea en blanco entre ellos) y el nombre en negrita
    if joya is not None:
        partes.append(f"Tenemos una joya: {_linea(joya)}. Está casi al nivel del primer equipo; le "
                      "recomendamos verlo cuanto antes.")
    altas = [j for j in res['llegan'] if j is not joya]
    if altas:
        partes.append("Altas:\n" + "\n\n".join(_linea(j) for j in altas))
    if res['se_van']:
        partes.append("Bajas:\n" + "\n\n".join(f"{C.negrita(j.nombre_completo)} ({_MOTIVO[m]})"
                                                for j, m in res['se_van']))
    mejores = sorted(res['mejoran'], key=lambda t: -t[1])[:3]
    if mejores:
        partes.append("Los que más progresaron:\n"
                      + "\n\n".join(f"{C.negrita(j.nombre_completo)} (+{s}, media {j.overall})" for j, s in mejores))
    asunto = (f"Una joya en la cantera: {joya.nombre_completo}" if joya is not None
              else f"Informe de cantera: {len(res['llegan'])} altas, {len(res['se_van'])} bajas")
    C.enviar(estado, 'cantera', asunto, "\n\n".join(partes), C.accion('cantera_screen', "VER CANTERA"))


def revisar_jornada(estado: dict, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Cada día y tras cada jornada: la renovación, si toca, y la vida de la cantera (partidos, sucesos, captación)."""
    res = _revisar_hito(estado, rng)
    try:
        from alpha_football import cantera_vida
        cantera_vida.revisar(estado)
    except Exception as e:
        logger.error(f"Error en el día a día de la cantera: {e}", exc_info=True)
    return res


def _revisar_hito(estado: dict, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Renueva la cantera al entrar en un hito nuevo (inicio o mitad de temporada) y avisa por correo.
    None si no tocaba."""
    try:
        if estado.get('mi_equipo') is None:
            return None
        cantera(estado)                    # partidas viejas: la crea y marca el hito actual
        dc, clave = _dc(estado), _hito(estado)
        if dc.get('cantera_ultima') == clave:
            return None
        dc['cantera_ultima'] = clave
        azar = rng or random.Random()
        res = renovar(estado, azar)
        _correo_informe(estado, res)
        res['ia'] = renovar_ia(estado, azar)
        return res
    except Exception as e:
        logger.error(f"Error en la renovación de la cantera: {e}", exc_info=True)
        return None


def proximo_informe(estado: dict) -> str:
    """Cuándo llega el próximo informe (texto para la pantalla)."""
    from alpha_football import temporada as T, calendario as CAL
    if T.segunda_mitad(estado):
        return "inicio de la próxima temporada"
    return CAL.texto_fecha(T.mitad(estado), False)


def subir(estado: dict, jugador_id: int) -> tuple:
    """Sube al canterano al primer equipo con contrato nuevo. (ok, mensaje para la pantalla)."""
    try:
        from alpha_football import market
        from alpha_football.finanzas import contrato_inicial
        mi = estado.get('mi_equipo')
        lista = cantera(estado)
        j = next((x for x in lista if x.id == jugador_id), None)
        if mi is None or j is None:
            return False, "Ese canterano ya no está en la cantera."
        if len(mi.jugadores) >= market.PLANTILLA_MAXIMA:
            return False, f"Plantilla llena ({market.PLANTILLA_MAXIMA}). Libera un cupo antes de subirlo."
        try:
            from alpha_football import cantera_vida
            cantera_vida.al_subir(estado, j)
        except Exception as e:
            logger.error(f"No se pudo cerrar la ficha juvenil de {j.apellido}: {e}", exc_info=True)
        j.joya = False                       # en el primer equipo es un jugador normal
        j.canterano = getattr(mi, 'nombre', '') or ''     # v0.4.11.0: progresa más rápido en su club
        tipo = _tipo_liga(estado, mi)
        if tipo:
            market.registrar_region_jugador(j, tipo)
        j.valor = market.calcular_valor(j)
        j.salario, j.contrato_anios, j.clausula = contrato_inicial(j)
        j.contrato_anios = max(2, j.contrato_anios)
        j.llegada = int(estado.get('temporada', 1) or 1)
        mi.jugadores.append(j)               # al final: los índices de la alineación no cambian
        _guardar(estado, [x for x in lista if x.id != jugador_id])
        _noticia_subida(estado, mi, j)
        return True, f"{j.nombre_completo} sube al primer equipo."
    except Exception as e:
        logger.error(f"No se pudo subir al canterano {jugador_id}: {e}", exc_info=True)
        return False, "No se pudo subir al canterano."


def _noticia_subida(estado: dict, mi: Any, j: Any) -> None:
    if estado.get('torneo_libre') or estado.get('reto_partido'):
        return
    try:
        from alpha_football import estadios, noticias
        noticias.publicar(estado, 'cantera',
                          noticias.titular(f"{j.nombre_completo} sube al primer equipo de {mi.nombre}",
                                           f"{mi.nombre} sube a {j.apellido}", f"{j.apellido} ya es de los grandes"),
                          f"{j.nombre_completo} ({j.posicion}, {j.edad} años) deja la cantera. Desde hoy tiene "
                          f"casillero propio en {estadios.en(estado, mi)}.", importancia=3, equipos=[mi], jugadores=[j])
    except Exception as e:
        logger.error(f"No se pudo contar la subida de {j.apellido}: {e}")


def liberar(estado: dict, jugador_id: int) -> bool:
    """Saca al canterano de la cantera. True si estaba."""
    try:
        lista = cantera(estado)
        quedan = [x for x in lista if x.id != jugador_id]
        if len(quedan) == len(lista):
            return False
        _guardar(estado, quedan)
        try:
            from alpha_football import cantera_vida
            cantera_vida.al_salir(estado, next(x for x in lista if x.id == jugador_id), 'liberado')
        except Exception as e:
            logger.error(f"No se pudo anotar la salida del canterano {jugador_id}: {e}", exc_info=True)
        return True
    except Exception as e:
        logger.error(f"No se pudo liberar al canterano {jugador_id}: {e}", exc_info=True)
        return False


def _suelta_veteranos(estado: dict, eq: Any, titulares: set) -> None:
    """Los SUPLENTES de EDAD_VETERANO_IA o más quedan libres, sin bajar de los mínimos por posición ni de
    plantilla. Nunca titulares, el último portero, cedidos ni los ya traspasados."""
    from alpha_football.finanzas import MINIMO_POR_POSICION, PLANTILLA_MINIMA, quitar_de_plantilla
    from alpha_football.market import traspasado_en_ventana
    from alpha_football import traspasos_pendientes as TP
    veteranos = sorted((j for j in eq.jugadores if int(getattr(j, 'edad', 25) or 25) >= EDAD_VETERANO_IA
                        and id(j) not in titulares and not getattr(j, 'prestamo', None)),
                       key=lambda j: (-j.edad, j.overall))
    for j in veteranos:
        if len(eq.jugadores) <= PLANTILLA_MINIMA:
            break
        if sum(1 for x in eq.jugadores if x.posicion == j.posicion) <= MINIMO_POR_POSICION.get(j.posicion, 0):
            continue
        if traspasado_en_ventana(estado, j) or TP.pendiente_de(estado, j) is not None:
            continue
        quitar_de_plantilla(eq, j)
        _a_los_libres(estado, eq, j)


def _a_los_libres(estado: dict, eq: Any, j: Any) -> None:
    from alpha_football.negociacion import liberar, registrar_pase
    liberar(estado, j)
    registrar_pase(estado, j, eq.nombre, 'Libre', 0, False)


def renovar_ia(estado: dict, rng: Optional[random.Random] = None) -> list:
    """Clubes de la IA, dos veces por temporada: cada uno suelta a sus suplentes veteranos y sube un canterano
    directo a la plantilla (dos por temporada), con potencial alrededor de la media de su once; muy rara vez,
    una joya. Con PLANTILLA_CANTERA_IA o más sale el peor suplente, y el canterano llega en su misma posición."""
    from alpha_football import noticias
    from alpha_football.mercado_ia import ligas_de_la_partida, _ultimo_portero
    from alpha_football.market import calcular_valor, registrar_region_jugador
    from alpha_football.finanzas import contrato_inicial, quitar_de_plantilla
    from alpha_football.formaciones import mejor_once
    azar = rng or random.Random()
    mi = estado.get('mi_equipo')
    altas = []
    for liga, tipo, _div in ligas_de_la_partida(estado):
        en_mi_liga = mi is not None and any(e is mi for e in liga.equipos)
        for eq in liga.equipos:
            if eq is mi:
                continue
            try:
                once = [eq.jugadores[i] for i in mejor_once(eq.jugadores, "4-3-3") if 0 <= i < len(eq.jugadores)]
                if not once:
                    continue
                titulares = {id(j) for j in once}
                media = sum(j.overall for j in once) / len(once)
                antes = len(eq.jugadores)
                _suelta_veteranos(estado, eq, titulares)
                posicion = None
                if len(eq.jugadores) >= PLANTILLA_CANTERA_IA:
                    propios = [j for j in eq.jugadores if id(j) not in titulares
                               and not getattr(j, 'prestamo', None) and not _ultimo_portero(eq, j)]
                    if not propios:
                        continue
                    peor = min(propios, key=lambda j: j.overall)
                    posicion = peor.posicion
                    quitar_de_plantilla(eq, peor)
                    _a_los_libres(estado, eq, peor)
                joya = azar.random() < PROB_JOYA_IA
                nuevo = generar_canterano(estado, eq, azar, posicion=posicion)
                potencial = min(99, round(media) + azar.randint(*POTENCIAL_IA))
                ovr = min(potencial, max(40, potencial - (0 if joya else azar.randint(*BRECHA_IA))))
                from alpha_football.retiros import _atributos_para
                (nuevo.ataque, nuevo.defensa, nuevo.fisico, nuevo.tecnica,
                 nuevo.mental) = _atributos_para(nuevo.posicion, ovr, azar)
                nuevo.potencial = max(potencial, nuevo.overall)
                nuevo.edad = azar.randint(*EDAD_CANTERANO_IA)
                registrar_region_jugador(nuevo, tipo)
                nuevo.valor = calcular_valor(nuevo)
                nuevo.salario, nuevo.contrato_anios, nuevo.clausula = contrato_inicial(nuevo)
                nuevo.contrato_anios = max(2, nuevo.contrato_anios)
                eq.jugadores.append(nuevo)
                eq.alineacion_activa = None      # la IA rearma su once
                altas.append({'club': eq.nombre, 'jugador': nuevo.nombre_completo, 'media': nuevo.overall,
                              'joya': joya, 'antes': antes})
                if joya and en_mi_liga:      # v0.4.23.0: es una noticia (antes, un correo de Prensa)
                    noticias.publicar(estado, 'cantera',
                                      noticias.titular(f"{eq.nombre} presenta a una joya de su cantera",
                                                       f"{eq.nombre} presenta a una joya", f"Joya en {eq.nombre}"),
                                      f"{nuevo.nombre_completo} ({nuevo.posicion}, {nuevo.edad} años, media "
                                      f"{nuevo.overall}) sube al primer equipo de {eq.nombre}.",
                                      importancia=3, equipos=[eq], jugadores=[nuevo])
            except Exception as e:
                logger.error(f"Cantera de {getattr(eq, 'nombre', '?')}: {e}")
    return altas
