# -*- coding: utf-8 -*-
"""
Alpha Football v2.3.8 — RETIROS Y REGENS.

Al cerrar la temporada, los jugadores de 35 años o más pueden retirarse (se sortea;
la probabilidad sube con la edad y baja si hicieron una gran temporada). Cada retirado
deja su lugar a un REGEN: un juvenil de 16-18 años con su misma nacionalidad, posición y
potencial máximo, y un nombre genérico de su país. El regen ocupa el MISMO índice en la
plantilla, así la alineación guardada del usuario sigue siendo válida.
"""
from __future__ import annotations

import logging
import random
from typing import Any, Optional

logger = logging.getLogger(__name__)

from alpha_football.posiciones import puesto_de
from alpha_football.paises import PAISES as _PAISES   # noqa: E402
PAIS_POR_LIGA = {p['liga_id']: p['nombre'] for p in _PAISES}   # v3.7.0: 8 países

# Probabilidad de retiro por edad (ya cumplida al cerrar la temporada).
PROB_RETIRO = {35: 0.35, 36: 0.50, 37: 0.65, 38: 0.80, 39: 0.90}
PROB_RETIRO_40_MAS = 0.97
NOTA_SIGUE_JUGANDO = 7.3   # con una gran temporada la probabilidad se reduce a la mitad

# Nombres genéricos por país (no parodias): v0.4.22.0, 8 países con 100+ nombres y apellidos cada uno.
from alpha_football.data.nombres_genericos import NOMBRES_POR_PAIS   # noqa: E402

# Reparto de atributos por posición (desvío respecto de la media); se ajusta a la media exacta.
_PERFIL = {
    'POR': (-45, 15, 5, -5, 10),
    'DEF': (-20, 15, 10, -5, 5),
    'MED': (0, -5, 0, 10, 5),
    'DEL': (15, -25, 5, 10, 0),
}
_ATRIBUTOS = ("ataque", "defensa", "fisico", "tecnica", "mental")
# Rango de media inicial de un regen según su edad (siempre al menos 12 por debajo de su potencial).
BAJO_LA_CIMA = 4            # lo más común: 4 puntos menos de techo que el retirado en su mejor momento
_RANGO_OVR_REGEN = {16: (48, 60), 17: (50, 62), 18: (52, 65)}


def prob_retiro(edad: int, promedio_nota: float = 0.0) -> float:
    """Probabilidad de retirarse al cerrar la temporada (0 antes de los 35)."""
    edad = int(edad or 0)
    if edad < 35:
        return 0.0
    prob = PROB_RETIRO.get(edad, PROB_RETIRO_40_MAS)
    if float(promedio_nota or 0) >= NOTA_SIGUE_JUGANDO:
        prob *= 0.5
    return prob


def nacionalizar(j: Any, pais_defecto: str, forzar: bool = False) -> None:
    """v0.4.10.0: nacionalidad real si el nombre está en la tabla; si no, el país de su liga."""
    from alpha_football.data.nacionalidades import nacionalidad_real
    actual = getattr(j, 'nacionalidad', '')
    if forzar or not actual:
        real = nacionalidad_real(f"{j.nombre} {j.apellido}")
        if real:
            j.nacionalidad = real
            return
    if not actual:
        j.nacionalidad = pais_defecto


def asignar_nacionalidades(estado: dict) -> None:
    """Nacionalidad real (tabla) o, si falta, el país de la liga donde juega. v0.4.10.0: la tabla
    pisa lo guardado una sola vez por partida (saves viejos: todos tenían el país de su liga)."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    from alpha_football.data.nacionalidades import PAIS_CLUB
    dc = estado.setdefault('datos_carrera', {})
    forzar = not dc.get('nac_reales')
    for liga, tipo, _div in ligas_de_la_partida(estado):
        pais = PAIS_POR_LIGA.get(tipo, '')
        for eq in liga.equipos:
            for j in eq.jugadores:
                nacionalizar(j, PAIS_CLUB.get(eq.nombre, pais), forzar)
    for j in estado.get('free_agents_list') or []:
        nacionalizar(j, '', forzar)
    dc['nac_reales'] = True


def _atributos_para(posicion: str, ovr: int, rng: random.Random) -> list[int]:
    """5 atributos cuya media entera es exactamente `ovr`, con el perfil de la posición."""
    perfil = _PERFIL.get(posicion, _PERFIL['MED'])
    attrs = [max(10, min(99, ovr + d + rng.randint(-2, 2))) for d in perfil]
    objetivo = ovr * 5
    for _ in range(200):
        dif = objetivo - sum(attrs)
        if dif == 0:
            break
        paso = 1 if dif > 0 else -1
        i = rng.randrange(5)
        if 10 <= attrs[i] + paso <= 99:
            attrs[i] += paso
    return attrs


def generar_regen(retirado: Any, rng: random.Random, id_nuevo: int, nombres_usados: set,
                  pais_club: str = '') -> Any:
    """Juvenil que reemplaza a `retirado`: misma nacionalidad y posición, potencial acotado y media baja."""
    from alpha_football.models import Jugador
    pais = getattr(retirado, 'nacionalidad', '') or pais_club or 'España'
    if pais not in NOMBRES_POR_PAIS and pais_club in NOMBRES_POR_PAIS:
        pais = pais_club      # v0.4.10.0: sin lista de nombres de su país, es un canterano local
    nombres, apellidos = NOMBRES_POR_PAIS.get(pais, NOMBRES_POR_PAIS['España'])
    from alpha_football.nombres import en_uso, nombre_unico, reservar
    for _ in range(20):
        nombre, apellido = rng.choice(nombres), rng.choice(apellidos)
        if f"{nombre} {apellido}" not in nombres_usados and not en_uso(nombre, apellido):
            break
    else:   # v4.4.0: único en toda la carrera, no solo en el club
        nombre, apellido = nombre_unico(pais, rng)
    nombres_usados.add(f"{nombre} {apellido}")
    reservar(nombre, apellido)
    # Potencial, según el mejor nivel del retirado (su media de hoy ya viene en bajada): 1 de cada 12 lo iguala; el
    # resto cae entre 62 y uno más, casi siempre algo por debajo. Nunca pasa de 92 salvo 1 de cada 100.
    cima = max(62, int(getattr(retirado, 'potencial', 0) or 0), int(getattr(retirado, 'overall', 62) or 62))
    if rng.random() < 1 / 12:
        potencial = cima
    else:
        potencial = round(rng.triangular(max(62, cima - 14), cima + 1, max(62, cima - BAJO_LA_CIMA)))
    if potencial > 92 and rng.random() >= 1 / 100:
        potencial = 92
    potencial = min(99, potencial)
    edad = rng.randint(16, 18)
    ovr_min, ovr_max = _RANGO_OVR_REGEN[edad]
    # La media de salida queda siempre al menos 12 puntos por debajo del potencial.
    ovr_max = min(ovr_max, potencial - 12)
    ovr_min = min(ovr_min, ovr_max)
    ovr = rng.randint(ovr_min, ovr_max)
    ataque, defensa, fisico, tecnica, mental = _atributos_para(retirado.posicion, ovr, rng)
    j = Jugador(nombre=nombre, apellido=apellido, posicion=retirado.posicion,
                ataque=ataque, defensa=defensa, fisico=fisico, tecnica=tecnica, mental=mental,
                id=id_nuevo, edad=edad, potencial=potencial, nacionalidad=pais)
    puesto_de(j)
    return j


def _reacomodar_once_usuario(equipo: Any, reemplazados: list) -> None:
    """Si se retiró un titular del user y su relevo entró al primer equipo, entra el mejor disponible de su posición (no el regen)."""
    alin = getattr(equipo, 'alineacion_activa', None)
    if alin is None or not getattr(alin, 'titulares', None):
        return
    js = equipo.jugadores
    # Identificamos por identidad de objeto para que no se descuadre tras quitar jugadores con quitar_de_plantilla.
    ids_reemp = set()
    for item in reemplazados:
        if isinstance(item, int):
            if 0 <= item < len(js):
                ids_reemp.add(id(js[item]))
        else:
            ids_reemp.add(id(item))
    for k, idx in enumerate(list(alin.titulares)):
        if not (0 <= idx < len(js)) or id(js[idx]) not in ids_reemp:
            continue
        pos_buscada = js[idx].posicion
        ids_tit = {id(js[t]) for t in alin.titulares if 0 <= t < len(js)}
        candidatos = [i for i, j in enumerate(js)
                      if id(j) not in ids_tit and id(j) not in ids_reemp
                      and j.posicion == pos_buscada and getattr(j, 'lesion_dias', 0) == 0]
        if candidatos:
            alin.titulares[k] = max(candidatos, key=lambda i: js[i].overall)
    try:
        from alpha_football.formaciones import normalizar_convocados
        normalizar_convocados(alin, js)
    except Exception as e_conv:
        logger.error(f"No se pudo normalizar el banco tras los retiros: {e_conv}")


def _motivo_primer_equipo(eq: Any, j: Any) -> str:
    """'' si el relevo puede ir a la cantera; si no, motivo ('portero' o 'minimo') para entrar al primer equipo."""
    from alpha_football.finanzas import PLANTILLA_MINIMA
    if getattr(j, 'posicion', '') == 'POR' and sum(1 for x in eq.jugadores if getattr(x, 'posicion', '') == 'POR') <= 1:
        return 'portero'
    if len(eq.jugadores) <= PLANTILLA_MINIMA:
        return 'minimo'
    return ''


def _agregar_a_cantera(estado: dict, regen: Any) -> None:
    """Guarda el relevo en la cantera del usuario (mismo formato que un canterano normal) y lo protege en el cierre."""
    from alpha_football import cantera as K
    lista = K.cantera(estado)
    dc = estado.setdefault('datos_carrera', {})
    raw_prot = dc.get('cantera_regens_nuevos')
    protegidos = [int(x) for x in raw_prot if isinstance(x, (int, float))] if isinstance(raw_prot, list) else []
    ids_prot = set(protegidos)
    lista.append(regen)
    protegidos.append(int(regen.id))
    ids_prot.add(int(regen.id))
    # Si la cantera está llena, sale el de menor potencial (ni joyas ni relevos recién llegados), igual que cantera.renovar.
    while len(lista) > K.TAMANO_MAX:
        viejos = [x for x in lista if x.id not in ids_prot and not getattr(x, 'joya', False)]
        if not viejos:
            break
        sobra = min(viejos, key=lambda x: int(getattr(x, 'potencial', 0) or 0))
        lista.remove(sobra)
        try:
            from alpha_football import cantera_vida as VIDA
            VIDA.al_salir(estado, sobra, 'no_renovo')
        except Exception as e_sal:
            logger.error(f"No se pudo anotar la salida del canterano {getattr(sobra, 'apellido', '?')}: {e_sal}")
    K._guardar(estado, lista)
    dc['cantera_regens_nuevos'] = protegidos
    try:
        from alpha_football import cantera_vida as VIDA
        VIDA.ficha(estado, regen)
    except Exception as e_ficha:
        logger.error(f"No se pudo crear la ficha del relevo {getattr(regen, 'apellido', '?')}: {e_ficha}")


_POSICION_TXT = {'POR': "bajo los tres palos", 'DEF': "en la defensa", 'MED': "en el mediocampo",
                 'DEL': "en el ataque"}


def despedida(estado: dict, j: Any, eq: Any, regen: Any = None, a_cantera: bool = False,
              motivo_primer_equipo: str = '') -> None:
    """v4.7.0: carta del jugador que se retira (a su manera, sin plantilla formal) y aviso del destino del relevo."""
    try:
        from alpha_football import correo
        nombre = getattr(j, 'nombre_completo', None) or f"{j.nombre} {j.apellido}"
        donde = _POSICION_TXT.get(getattr(j, 'posicion', ''), "en la cancha")
        variantes = [
            (f"Míster, ha llegado el momento. Con {j.edad} años cuelgo los botines y no quería irme sin escribirle. "
             f"Defender la camiseta de {eq.nombre} {donde} fue lo más lindo que me pasó en el fútbol. Gracias por la "
             f"confianza, por las charlas en el vestuario y por exigirme cuando más lo necesitaba. Me llevo a los "
             f"compañeros, a la hinchada y cada partido en el corazón. Ojalá el equipo siga creciendo con usted. "
             f"Un abrazo enorme,\n{nombre}"),
            (f"Míster, le escribo para despedirme: dejo el fútbol profesional a los {j.edad}. No fue una decisión "
             f"fácil, pero el cuerpo ya pide descanso. Jugar {donde} para {eq.nombre} fue un orgullo, y aprendí "
             f"mucho de usted. Si algún día necesita una mano con los juveniles, sabe dónde encontrarme. Gracias "
             f"por todo, de verdad.\n{nombre}"),
        ]
        cuerpo = variantes[sum(map(ord, nombre)) % len(variantes)]
        if regen is not None:
            if a_cantera:
                cuerpo += (f"\n\nNota del club: {regen.nombre_completo} ({regen.posicion}, {regen.edad} años) "
                           f"llega a la cantera como relevo.")
            else:
                razon = "no quedarnos sin portero" if motivo_primer_equipo == 'portero' else "mantener el mínimo de la plantilla"
                cuerpo += (f"\n\nNota del club: {regen.nombre_completo} ({regen.posicion}, {regen.edad} años) "
                           f"entra directo al primer equipo para {razon}.")
        correo.enviar(estado, 'jugador', f"{nombre}: me retiro, gracias por todo", cuerpo)
        from alpha_football import momentos
        momentos.leyenda(estado, j)
    except Exception as e:
        logger.error(f"No se pudo enviar la despedida de {getattr(j, 'nombre', '?')}: {e}")


MAX_ADIOS = 4                   # despedidas de famosos que cuenta la prensa en un cierre


def _para_la_prensa(estado: dict, j: Any, eq: Any) -> dict:
    """Lo que hay que saber del que se va antes de que deje su plantilla: su lugar en la historia y cómo se le nombra."""
    try:
        from alpha_football import estatus
        era = j.nombre_completo in ((estado.get('datos_carrera') or {}).get('famosos_cierre') or ())
        return {'huella': round(estatus.historia(j), 1), 'ultimo': eq.nombre,
                'trato': estatus.trato(j, eq, estado) or ("la estrella mundial" if era else "")}
    except Exception as e:
        logger.error(f"retiros: no se pudo medir la fama de {getattr(j, 'nombre', '?')}: {e}")
        return {}


def _noticias_adios(estado: dict, retiros: list) -> None:
    """El adiós de una leyenda o de una estrella mundial es noticia, juegue donde juegue."""
    try:
        from alpha_football import noticias as N
        from alpha_football.estatus import _apuntes
        famosos = sorted((r for r in retiros if r.get('trato')), key=lambda r: ('leyenda' in r['trato'], r['es_user'], r['huella']))[-MAX_ADIOS:]
        oros = _apuntes(estado)['oro'] if famosos else {}
        for r in famosos:
            grande, n = 'leyenda' in r['trato'], oros.get(r['nombre'], 0)
            cuerpo = (f"{r['trato'][0].upper()}{r['trato'][1:]} {r['nombre']} deja el fútbol a los {r['edad']} años. Su último club fue {r['ultimo']}."
                      + (f" Se va con {n} {'Balón' if n == 1 else 'Balones'} de Oro." if n else "")
                      + (" Hoy el fútbol se pone de pie." if grande else "")
                      + f" Su puesto lo toma {r['regen']}, de {r['regen_edad']} años. Suerte con eso.")
            formas = (f"Se retira la leyenda {r['nombre']}",) if grande else ()
            N.publicar(estado, 'otro', N.titular(*formas, f"Se retira {r['nombre']}", "Se retira una figura mundial"), cuerpo,
                       importancia=5 if grande else 4, categoria='veterano', variante='adios', fama='leyenda' if grande else 'estrella')
    except Exception as e:
        logger.error(f"No se pudo contar el adiós de los famosos: {e}")


def procesar_retiros(estado: dict, rng: Optional[random.Random] = None) -> list[dict]:
    """
    Sortea los retiros de las 10 ligas y pone un regen en el lugar de cada retirado.
    En el club del usuario el relevo entra en la cantera (salvo mínimos de plantilla, último portero o cedidos ajenos).
    Retorna (y guarda en estado['retiros_ultimos']) la lista de retiros.
    """
    from alpha_football.mercado_ia import ligas_de_la_partida
    from alpha_football.market import calcular_valor, registrar_region_jugador
    from alpha_football.finanzas import quitar_de_plantilla
    azar = rng or random.Random()
    asignar_nacionalidades(estado)
    datos = estado.setdefault('datos_carrera', {})
    siguiente_id = int(datos.get('regen_id', 700000) or 700000)
    mi_equipo = estado.get('mi_equipo')
    retiros = []
    a_dueno = []          # (club donde jugaba a préstamo, regen, dueño, retiro)
    for liga, tipo, _div in ligas_de_la_partida(estado):
        for eq in liga.equipos:
            usados = {f"{j.nombre} {j.apellido}" for j in eq.jugadores}
            reemplazados = []
            for j in list(eq.jugadores):
                try:
                    if azar.random() >= prob_retiro(getattr(j, 'edad', 25), getattr(j, 'promedio_nota', 0)):
                        continue
                    prensa = _para_la_prensa(estado, j, eq)
                    regen = generar_regen(j, azar, siguiente_id, usados, pais_club=PAIS_POR_LIGA.get(tipo, ''))
                    siguiente_id += 1
                    registrar_region_jugador(regen, tipo)
                    regen.valor = calcular_valor(regen)
                    p = getattr(j, 'prestamo', None)
                    es_prestado_ajeno = bool(p and p.get('dueno') and p.get('dueno') != eq.nombre)
                    from alpha_football import economia as ECO
                    if ECO.estricta(estado):
                        from alpha_football.traspasos_pendientes import _club as _club_ret
                        dueno_ret = _club_ret(estado, p['dueno']) if es_prestado_ajeno else eq
                        ECO.registrar_salida(estado, dueno_ret or eq, j, 0)
                    a_cantera = False
                    motivo_pe = ''
                    if eq is mi_equipo and not es_prestado_ajeno:
                        motivo_pe = _motivo_primer_equipo(eq, j)
                        if not motivo_pe:
                            # Sacamos al retirado reindexando la alineación por identidad y mandamos el relevo a la cantera.
                            quitar_de_plantilla(eq, j)
                            _agregar_a_cantera(estado, regen)
                            a_cantera = True
                        else:
                            eq.jugadores[eq.jugadores.index(j)] = regen
                            reemplazados.append(regen)
                        despedida(estado, j, eq, regen=regen, a_cantera=a_cantera, motivo_primer_equipo=motivo_pe)
                    else:
                        eq.jugadores[eq.jugadores.index(j)] = regen
                        reemplazados.append(regen)
                    retiros.append({
                        'nombre': j.nombre_completo, 'edad': j.edad, 'ovr': j.overall, 'equipo': eq.nombre,
                        'regen': regen.nombre_completo, 'regen_edad': regen.edad, 'regen_pot': regen.potencial,
                        'posicion': j.posicion, 'es_user': eq is mi_equipo, 'a_cantera': a_cantera,
                        'nacionalidad': getattr(j, 'nacionalidad', '') or '', **prensa,
                    })
                    if es_prestado_ajeno:
                        a_dueno.append((eq, regen, p['dueno'], retiros[-1]))   # el regen es del dueño
                    if p and getattr(mi_equipo, 'nombre', None) in (p.get('dueno'), p.get('club')):
                        # estaba a préstamo: el préstamo termina con su retiro
                        try:
                            from alpha_football import correo
                            correo.enviar(estado, 'club', f"{j.nombre_completo} se retiró",
                                          "Le informamos que el jugador se ha retirado; al estar cedido, "
                                          "el préstamo queda sin efecto.")
                        except Exception as e_co:
                            logger.error(f"No se pudo avisar el retiro del jugador a préstamo: {e_co}")
                    j.prestamo = None
                except Exception as e_ret:
                    logger.error(f"Error procesando el retiro de {getattr(j, 'nombre', '?')}: {e_ret}")
            if reemplazados and eq is mi_equipo:
                _reacomodar_once_usuario(eq, reemplazados)
    tipo_de = {id(eq): tipo for liga, tipo, _div in ligas_de_la_partida(estado) for eq in liga.equipos} if a_dueno else {}
    for eq, regen, nombre_dueno, r in a_dueno:
        try:
            from alpha_football.traspasos_pendientes import _club
            from alpha_football.finanzas import quitar_de_plantilla, completar_plantilla
            dueno = _club(estado, nombre_dueno)
            if dueno is None or dueno is eq:
                continue
            quitar_de_plantilla(eq, regen)
            dueno.jugadores.append(regen)
            if id(dueno) in tipo_de:                   # región y valor de la liga del dueño
                registrar_region_jugador(regen, tipo_de[id(dueno)])
                regen.valor = calcular_valor(regen)
            if eq is mi_equipo:
                completar_plantilla(eq)
            if dueno is not mi_equipo:
                dueno.alineacion_activa = None
            r['equipo'], r['es_user'], r['a_cantera'] = dueno.nombre, dueno is mi_equipo, False
        except Exception as e_du:
            logger.error(f"No se pudo pasar el regen {getattr(regen, 'nombre', '?')} a {nombre_dueno}: {e_du}")
    _noticias_adios(estado, retiros)
    datos.pop('famosos_cierre', None)
    try:    # v0.4.22.0: algunas figuras retiradas se hacen entrenadores y entran al banco de técnicos
        from alpha_football.entrenadores import retirados_a_banco
        retirados_a_banco(estado, retiros, azar)
    except Exception as e_dt:
        logger.error(f"No se pudieron pasar los retirados al banco de técnicos: {e_dt}")
    datos['regen_id'] = siguiente_id
    estado['retiros_ultimos'] = retiros
    if retiros:
        logger.info(f"Retiros de fin de temporada: {len(retiros)} (regens creados).")
    return retiros
