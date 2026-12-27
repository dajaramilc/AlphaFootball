# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de Resumen de Temporada.
Muestra felicitaciones si el usuario quedó campeón, la tabla final, estadísticas individuales (MVP, goleadores, asistencias, vallas invictas)
y permite avanzar de forma segura a la temporada 2 (reiniciando stats y fixtures).
"""
from __future__ import annotations

from alpha_football import sonidos
from alpha_football.ui import navegacion
import logging
import pygame
from typing import Optional

from alpha_football.ciudad import talla_estadio
from alpha_football.ui import copas
from alpha_football.ui import figuras_tinta as F
from alpha_football.ui import laminas as L
from alpha_football.ui import manga as M
from alpha_football.ui.paginas_temporada import persona_de

logger = logging.getLogger(__name__)

from alpha_football import paises  # noqa: E402
from alpha_football.paises import BONO_LIGA, BONO_LIGA_2A  # noqa: E402,F401


# v2.3 (Fase 2): tabla de bono de 2ª división DUPLICADO (×2) en todas las ligas.
# Expuesta a nivel de módulo para que los tests la puedan importar.
# Pedido de Diego: "en bono de 2da division duplicalo en todas las ligas".
_BONO_LIGA_2A_X2 = BONO_LIGA_2A


def _swap_promocion(liga_1a, liga_2a) -> tuple[list, list]:
    """v2.3.6: los 2 primeros de la 2ª suben y los 2 últimos de la 1ª bajan (un país)."""
    if not liga_1a or not liga_2a or len(liga_2a.equipos) < 2 or len(liga_1a.equipos) < 2:
        return [], []

    def _clave(e):
        return (getattr(e, 'puntos', 0), getattr(e, 'gf', 0) - getattr(e, 'gc', 0), getattr(e, 'gf', 0))
    ascenden = sorted(liga_2a.equipos, key=_clave, reverse=True)[:2]
    descienden = sorted(liga_1a.equipos, key=_clave, reverse=True)[-2:]
    for eq in ascenden:
        liga_2a.equipos.remove(eq)
        liga_1a.equipos.append(eq)
        eq.division = 1
    for eq in descienden:
        liga_1a.equipos.remove(eq)
        liga_2a.equipos.append(eq)
        eq.division = 2
    return ascenden, descienden


def siguiente_pantalla_tras_temporada(estado: dict) -> str:
    """v3.2.0: veredicto → despido → ascensos/descensos → hub."""
    if estado.get('veredicto_pendiente'):
        return "veredicto_screen"
    if estado.get('despido_pendiente'):
        return "despido_screen"
    if estado.get('promo_releg_data'):
        return "promo_releg_screen"
    return "league_screen"


def restaurar_cierre(estado: dict) -> None:
    """v0.5.0: vuelve a poner en memoria el veredicto y los ascensos/descensos guardados en datos_carrera."""
    dc = estado.setdefault('datos_carrera', {})
    if not estado.get('veredicto_pendiente') and isinstance(dc.get('veredicto_pendiente'), dict):
        estado['veredicto_pendiente'] = dict(dc['veredicto_pendiente'])
    if not estado.get('promo_releg_data') and isinstance(dc.get('promo_releg_data'), dict):
        estado['promo_releg_data'] = dict(dc['promo_releg_data'])


def _premios_copa_temporada(estado: dict) -> int:
    """v3.8.0: premios de copa (por fase) que el club del user ya cobró esta temporada."""
    reg = (estado.get('datos_carrera') or {}).get('premios_copa') or {}
    if reg.get('temporada') == estado.get('temporada', 1) and reg.get('club') == getattr(estado.get('mi_equipo'), 'nombre', None):
        return int(reg.get('total', 0) or 0)
    return 0


def avanzar_nueva_temporada(estado: dict) -> None:
    """Pasa a la temporada siguiente. En el juego real, con las páginas de manga delante; en las pruebas, directo."""
    from alpha_football.ui import pantalla_carga as _pc
    if _pc.PAGINAS_ACTIVAS and estado.get('liga') and estado.get('mi_equipo'):
        try:
            from alpha_football.ui import paginas_temporada as _pt
            datos = _pt.resumen(estado)
        except Exception as e_pag:
            logger.error(f"No se pudieron preparar las páginas entre temporadas: {e_pag}", exc_info=True)
        else:
            _pc.con_paginas(lambda: _avanzar(estado), estado, datos)
            _pc.fijar_titulares(None)
            return
    _avanzar(estado)


def _avanzar(estado: dict) -> None:
    """Restablece los fixtures, jornadas, estadísticas de liga y avanza a la siguiente temporada."""
    from alpha_football.ui import pantalla_carga as _pc     # pasos reales con barra
    liga = mi_equipo = None
    try:
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')
        if not liga or not mi_equipo:
            return
        from alpha_football import enemigos      # con la tabla final todavía puesta (nunca lanza)
        enemigos.cierre_temporada(estado)

        # v0.4.16.0: con los continentes desfasados (temporadas.py) tu cierre solo cierra TU continente;
        # sin la marca cierra todo como siempre y, al terminar, la partida se desfasa (F6).
        from alpha_football import temporadas as _TS
        from alpha_football import calendario as _CAL_cierre
        _paises = _TS.paises_cierre(estado)                     # None = todos los países
        _continente = _CAL_cierre.continente(estado)
        _tipos_copa = (_TS.copa_de(_continente),) if _paises is not None else None

        try:   # v0.4.23.0: las noticias más recientes desfilan durante la carga
            from alpha_football import noticias as _noticias
            _pc.fijar_titulares(_noticias.ultimas(estado, 10))
        except Exception as e_tit:
            logger.error(f"No se pudieron preparar los titulares de la carga: {e_tit}")
        _pc.mostrar("PASANDO DE TEMPORADA", "Cerrando temporada…", 0.05)
        # 0. v3.8.0: las dos copas terminan ANTES de subir la temporada (si no, el motor las
        #    reemplazaría por las de la temporada nueva). Se guardan sus campeones.
        campeones_copas = {}
        bono_copa_cobrado = 0
        try:
            from alpha_football import competiciones as CP
            from alpha_football.ui.copa_screen import simular_copa_entera
            simular_copa_entera(estado, tipos=_tipos_copa)
            campeones_copas = _TS.campeones_copas(estado, {t: CP.campeon(estado, t) for t in CP.N_FECHAS})
            bono_copa_cobrado = _premios_copa_temporada(estado)
            estado.setdefault('datos_carrera', {}).setdefault('campeones_copas', []).append(
                {'temporada': int(estado.get('temporada', 1) or 1), **campeones_copas})
        except Exception as e_copas:
            logger.error(f"Error al cerrar las copas de la temporada: {e_copas}")

        # 1. Incrementar la temporada actual en la sesión
        temp_anterior = estado.get('temporada', 1)
        nueva_temp = temp_anterior + 1
        estado['temporada'] = nueva_temp
        _TS.subir_anio(estado, _continente)     # v0.4.16.0: el año de tu continente sube con tu temporada (antes de los premios)
        try:   # v4.7.0: la bandeja arranca limpia (quedan los correos del cierre que vienen ahora)
            from alpha_football.correo import limpiar_temporadas_anteriores
            limpiar_temporadas_anteriores(estado)
        except Exception as e_co:
            logger.error(f"No se pudo limpiar el correo: {e_co}")

        campeon_nombre = None      # v0.4.23.0: lo usan las noticias del cierre aunque falle el cálculo de abajo
        # 2. Guardar registro en el historial de campañas (Career Screen)
        #    v0.8.1: claves correctas (pos/pts/gf/gc/campeon_liga/libertadores) +
        #    bono de fin de temporada + reset de la mejor fase de copa.
        try:
            # Ordenar para ver la posición final del usuario
            def clave_tabla(eq):
                dg = getattr(eq, 'gf', 0) - getattr(eq, 'gc', 0)
                return (getattr(eq, 'puntos', 0), dg, getattr(eq, 'gf', 0))
            equipos_ord = sorted(liga.equipos, key=clave_tabla, reverse=True)
            posicion = next((idx + 1 for idx, s in enumerate(equipos_ord) if s.id == mi_equipo.id), 1)
            campeon = equipos_ord[0] if equipos_ord else None
            campeon_nombre = getattr(campeon, 'nombre', 'Desconocido') if campeon else 'Desconocido'

            # Mejor fase alcanzada en copa esta temporada
            # v0.8.7.3: si el user no clasificó, mostrar "No clasificado" en el
            # historial. Sin este check, la simulación en background de la copa
            # (v0.8.7.2) deja copa_fase_actual='campeon' aunque el user no jugó.
            # v3.8.0: la mejor fase sale del motor (claves derivadas tras simular_copa_entera)
            if not estado.get('copa_user_en_copa'):
                mejor_fase = 'No clasificado'
            else:
                mejor_fase = estado.get('copa_mejor_fase_temp') or 'Fase de liga'

            # F6/F7 (v0.8.2): bono de fin de temporada VARIABLE por país del usuario
            # (liga) y por continente (copa).
            # Recompensas de LIGA (per-country, ya acordadas):
            # v2.3 (Fase 2): tabla de 2ª división ×2 (declarada a nivel de módulo arriba)
            # — _BONO_LIGA_2A_X2
            tipo_liga = getattr(liga, 'tipo', '') or ''
            # v2.3: si la liga es de 2ª división, usar la tabla ×2 (más modesta).
            liga_division = getattr(liga, 'division', 1)
            tabla_bonos = paises.tabla_bonos(tipo_liga, liga_division)
            # índice por posición (1..N) con cap a la longitud de la tabla
            idx_liga = max(0, min(len(tabla_bonos) - 1, posicion - 1))
            bono_liga = tabla_bonos[idx_liga]

            # v3.8.0: los premios de COPA se cobran por fase durante la temporada
            # (copa_screen.cobrar_premios_copa); acá solo se informan.
            bono_copa = bono_copa_cobrado
            bono_total = bono_liga + bono_copa

            # Acreditar el bono de liga al balance del usuario
            try:
                mi_equipo.balance = int(getattr(mi_equipo, 'balance', 0)) + bono_liga
            except Exception as e_bal:
                logger.error(f"Error al acreditar bono de fin de temporada: {e_bal}")

            try:   # v4.7.0: si llegaste a mitad de temporada, solo cuenta lo que hiciste tú
                from alpha_football.ofertas_dt import desde_llegada
                _tuyo = desde_llegada(estado, mi_equipo, temp_anterior)
            except Exception as e_ll:
                logger.error(f"No se pudo calcular lo hecho desde la llegada: {e_ll}")
                _tuyo = {'pts': getattr(mi_equipo, 'puntos', 0), 'gf': getattr(mi_equipo, 'gf', 0),
                         'gc': getattr(mi_equipo, 'gc', 0)}
            registro = {
                "temporada": temp_anterior,
                "equipo": mi_equipo.nombre,
                # v0.8.1: claves que lee career_screen.py
                "pos": posicion,
                "pts": _tuyo['pts'],
                "gf": _tuyo['gf'],
                "gc": _tuyo['gc'],
                "campeon_liga": campeon_nombre,
                "division": liga_division,
                "derrotas": mi_equipo.pp,
                "libertadores": mejor_fase,
                # Información del bono (se muestra en el resumen de la temporada)
                "bono_liga": bono_liga,
                "bono_copa": bono_copa,
                "bono_total": bono_total,
                # Compatibilidad con saves viejos que usaban 'posicion' y 'puntos'
                "posicion": posicion,
                "puntos": _tuyo['pts'],
            }
            try:  # v3.1.0: pedido abierto = fallado; bonus de potencial por moral
                from alpha_football.directiva import cerrar_pedido_temporada
                cerrar_pedido_temporada(estado)
                from alpha_football.vestuario import cierre_temporada as _cierre_vestuario
                _cierre_vestuario(estado)
            except Exception as e_v31:
                logger.error(f"Error en el cierre de temporada v3.1.0: {e_v31}")
            # v2.8.0: la directiva evalúa el objetivo (premio/multa y posible despido).
            try:
                from alpha_football.directiva import evaluar_temporada
                ev_dir = evaluar_temporada(estado, posicion)
                registro['objetivo'] = ev_dir.get('texto', '')
                registro['objetivo_resultado'] = ev_dir.get('resultado', '')
                registro['directiva_monto'] = ev_dir.get('monto', 0)
                registro['despedido'] = bool(ev_dir.get('despido'))
                registro['fallos_financieros'] = list(ev_dir.get('fallos_financieros') or [])   # v4.6.0
            except Exception as e_dir:
                logger.error(f"Error al evaluar el objetivo de la directiva: {e_dir}")
            try:  # v4.9.0: objetivos y bonos de los patrocinios (con la tabla final aún intacta)
                from alpha_football import patrocinios as _patro
                _patro.evaluar_temporada(estado, posicion, temp_anterior)
            except Exception as e_pat:
                logger.error(f"Error evaluando los patrocinios: {e_pat}")
            try:  # v3.4.0: DTs de la IA que no cumplieron (usa la tabla final: antes del swap)
                from alpha_football.entrenadores import cierre_temporada as _dts_cierre
                _dts_cierre(estado, paises=_paises)
            except Exception as e_dts:
                logger.error(f"Error en el cierre de temporada de los DTs: {e_dts}")
            try:  # v2.9.0: premios de la temporada que termina en su libro de finanzas
                from alpha_football.finanzas import registrar
                registrar(estado, 'premios', bono_liga + int(registro.get('directiva_monto', 0) or 0), temp_anterior,
                          concepto="Premios de fin de temporada (liga y objetivo de la directiva)")   # v0.4.27.0
            except Exception as e_lib:
                logger.error(f"Error al registrar los premios: {e_lib}")
            estado.setdefault('historial', []).append(registro)
            try:  # v0.4.23.0: logros que dependen del historial (título de liga, final continental)
                from alpha_football import logros as _logros
                # el contador de temporada ya subió (paso 1): el logro se fecha en la que acaba de terminar
                _logros.revisar(estado, temporada=temp_anterior, jornada=int(getattr(liga, 'num_jornadas', 0) or 0))
            except Exception as e_logros:
                logger.error(f"Error al revisar los logros del cierre de temporada: {e_logros}")
            logger.info(
                f"Fin T{temp_anterior}: pos {posicion}, pts {mi_equipo.puntos}, "
                f"copa {mejor_fase}, bono ${bono_total:,}"
            )
        except Exception as e_hist:
            logger.error(f"Error al guardar historial de campaña: {e_hist}")

        # 2-bis. El álbum del club, antes de que algo se ponga a cero
        from alpha_football import album as _album
        _album.cerrar_temporada(estado, temp_anterior, campeones_copas)

        # 2a. v2.9.1: las ofertas pendientes no pasan a la temporada siguiente.
        estado['ofertas_recibidas'] = []

        # 2b. v3.8.0: la clasificación a la copa de la temporada nueva sale del motor al final
        #     (tabla final de cada 1ª en copa_ranking; ascender no da copa; 2ª no juega copa).
        estado['copa_clasificado_motivo'] = ""

        _pc.mostrar("PASANDO DE TEMPORADA", "Actualizando clasificaciones y descensos…", 0.25)
        # 3a. SWAP promoción/relegación entre la 1ª y la 2ª del país del usuario.
        # v2.3.5: ambas ligas son las reales de la partida (persistidas y simuladas de
        # fondo). Antes, con el user en 2ª, la 1ª se recargaba de disco con 0 puntos
        # (descendían equipos al azar) y los ascendidos se perdían al guardar.
        try:
            from alpha_football.ui.league_screen import completar_ligas_de_fondo
            completar_ligas_de_fondo(estado, paises=_paises)
        except Exception as e_fondo:
            logger.error(f"Error completando ligas de fondo: {e_fondo}")

        segunda = estado.setdefault('segunda_division', {})
        primeras = estado.setdefault('primera_division', {})
        liga_tipo = getattr(liga, 'tipo', '')
        if getattr(liga, 'division', 1) == 1:
            liga_1a, liga_2a = liga, segunda.get(liga_tipo)
        else:
            liga_1a, liga_2a = primeras.get(liga_tipo), liga
        if liga_tipo:
            # la del user siempre es el objeto de su mapa
            if liga_1a is not None:
                primeras[liga_tipo] = liga_1a
            if liga_2a is not None:
                segunda[liga_tipo] = liga_2a

        # 3a-0. v4.4.0: rendimiento de la temporada (tramos, objetivos, grandes) antes del swap
        try:
            from alpha_football.nivel_temporada import preparar as _nivel_preparar
            _nivel_preparar(estado, paises=_paises)
        except Exception as e_niv:
            logger.error(f"Error preparando el nivel de fin de temporada: {e_niv}")

        # 3a-bis. v2.3.6: con TODAS las tablas finales cerradas (antes del reset):
        #   - tabla final de cada 1ª = clasificados reales de la próxima copa
        #   - Balón de Oro y Sudamericano del Año (se entregan en octubre y en enero)
        try:
            from alpha_football.ui.copa_screen import guardar_ranking_copas
            guardar_ranking_copas(estado, paises=_paises)
        except Exception as e_rank:
            logger.error(f"Error guardando la tabla final para la copa: {e_rank}")
        try:   # v0.4.17.0: Balón de Oro y Sudamericano del Año se calculan aquí y se entregan en su gala
            from alpha_football import premios as _premios
            _prim_premios, _seg_premios = _TS.mapas_cierre(estado, primeras, segunda)     # v0.4.16.0: con desfase, tu continente
            _premios.cerrar_temporada(estado, _prim_premios, _seg_premios, temp_anterior, campeones_copas)
            _TS.fundir_balon(estado)            # + el podio congelado del otro continente (su última temporada cerrada)
        except Exception as e_balon:
            logger.error(f"Error calculando los premios de la temporada: {e_balon}")

        try:   # v0.4.23.0: campeones y equipo del año, con la tabla final todavía intacta (antes del intercambio de clubes)
            from alpha_football import noticias as _noticias
            from alpha_football import noticias_gen as _ngen
            _ngen.generar_cierre_temporada(estado, temp_anterior, campeon_nombre, campeones_copas)
            _pc.fijar_titulares(_noticias.ultimas(estado, 10))
        except Exception as e_ncierre:
            logger.error(f"Error publicando las noticias del cierre de temporada: {e_ncierre}")

        # 3a. SWAP promoción/relegación en los 5 países (v2.3.6: antes solo en el del
        # user y en las demás ligas los últimos seguían en 1ª la temporada siguiente).
        # v0.4.16.0: el bucle de ascensos y descensos vive en temporadas.py (lo comparte el cierre del otro continente)
        from alpha_football import temporadas as _TS
        try:   # la historia de cada jugador, con las tablas y los goles de la temporada todavía puestos
            from alpha_football import estatus as _EST
            _EST.cerrar_temporada(estado, [lg for lg, _t, _d in _TS.ligas(estado, _paises)], [c for c in campeones_copas.values() if c])
        except Exception as e_est:
            logger.error(f"Error sumando la historia de los jugadores: {e_est}")
        estado['_recien_ascendidos'] = []
        _promo = _TS.ascensos_descensos(estado, _paises, temp_anterior)
        user_asc, user_des = _promo['user_asc'], _promo['user_des']
        movimientos = _promo['movimientos']
        if user_asc:
            _album.anotar_titulo(estado, 'ascenso', temp_anterior)
            try:
                if estado['historial'][-1]['temporada'] == temp_anterior:
                    estado['historial'][-1]['ascenso'] = True
                from alpha_football import logros as _logros_asc
                _logros_asc.revisar(estado, temporada=temp_anterior, jornada=int(getattr(liga, 'num_jornadas', 0) or 0))
            except Exception as e_la:
                logger.error(f"Error al revisar el logro del ascenso: {e_la}")
        elif user_des:
            from alpha_football import momentos as _momentos
            _momentos.descenso(estado, temp_anterior)
        _pc.anotar_movimientos(_promo['payload_user'])
        if _promo['payload_user']:
            estado['promo_releg_data'] = _promo['payload_user']
        if movimientos:
            estado.setdefault('promo_releg_data', {'ascendidos': [], 'descendidos': [],
                                                   'user_ascendio': False, 'user_descendio': False})
            estado['promo_releg_data']['todos_paises'] = movimientos
            estado['promo_releg_data']['premio_ascenso_user'] = _promo['premio_ascenso_user']
        if estado.get('promo_releg_data'):
            estado.setdefault('datos_carrera', {})['promo_releg_data'] = estado['promo_releg_data']
        try:   # v0.4.23.0: ascensos y descensos de la temporada que se cierra
            from alpha_football import noticias as _noticias
            from alpha_football import noticias_gen as _ngen
            _ngen.generar_cierre_movimientos(estado, temp_anterior, movimientos)
            _pc.fijar_titulares(_noticias.ultimas(estado, 10))
        except Exception as e_nmov:
            logger.error(f"Error publicando los ascensos y descensos: {e_nmov}")

        from alpha_football import crecimiento as _crece      # el tamaño de los clubes, con las tablas todavía puestas (nunca lanza)
        _pc.anotar_tamano(_crece.cerrar_temporada(estado, temp_anterior, movimientos, _paises)['mio'])

        try:  # v4.4.0: temporada sin ningún objetivo cumplido → 0 a −2 según rendimiento
            from alpha_football.nivel_temporada import aplicar_objetivos
            aplicar_objetivos(estado, paises=_paises)
        except Exception as e_nobj:
            logger.error(f"Error aplicando el bajón por objetivos: {e_nobj}")

        # 3b. Reubicar al usuario: estado['liga'] = la de su división; en los mapas
        #     primera/segunda_division la del user es el mismo objeto que estado['liga'].
        if user_asc:
            liga = liga_1a
            # v3.0.0: ascender no da copa; solo los puestos de copa de la tabla de 1ª
            estado['copa_clasificado_motivo'] = "Ascendiste a 1ª división (la copa se gana en la tabla de 1ª)."
        elif user_des:
            liga = liga_2a
            estado['copa_clasificado_motivo'] = "Descendiste a 2ª división."
        if liga_tipo:
            if liga_1a is not None:
                primeras[liga_tipo] = liga_1a
            if liga_2a is not None:
                segunda[liga_tipo] = liga_2a
        estado['liga'] = liga
        estado['equipos'] = liga.equipos
        estado['liga_usuario_division'] = getattr(liga, 'division', 1)
        try:  # v4.9.0: cláusula de ascenso/descenso de los patrocinios
            from alpha_football import patrocinios as _patro
            _patro.cambio_division(estado, user_asc, user_des)
        except Exception as e_pat:
            logger.error(f"Error en la cláusula de división de los patrocinios: {e_pat}")

        # 4. Reset de temporada en la liga del user y en TODAS las de fondo
        #    (antes las 2ª jugaban una sola temporada y quedaban congeladas).
        todas = [liga] + [l for l in list(primeras.values()) + list(segunda.values())
                          if l is not None and l is not liga]
        for liga_r in todas:                    # v0.4.16.0: los pasos por liga viven en temporadas.py
            if _paises is None or getattr(liga_r, 'tipo', None) in _paises:
                _TS.reiniciar_ligas([liga_r])   # 4 y 5: tablas, estadísticas, sanciones y calendario nuevo (tu continente)
            _TS.envejecer_ligas([liga_r])       # 4b: desarrollo pasivo de fin de temporada: anual y para todos

        try:    # los de «Otros» también cumplen años
            from alpha_football.data import otros
            from alpha_football.desarrollo import progresar_pasivo
            if otros.club(estado) is not None:
                progresar_pasivo(otros.club(estado), 1)
        except Exception as e_ot:
            logger.error(f"Error envejeciendo el club «Otros»: {e_ot}")

        try:  # v4.4.0: tope bajón + curva por edad y correo al user con los cambios de nivel
            from alpha_football.nivel_temporada import aplicar_topes
            aplicar_topes(estado)
        except Exception as e_tope:
            logger.error(f"Error aplicando los topes de nivel: {e_tope}")

        # 4a-bis. v3.7.0: saves viejos → cada liga a 12 clubes (22 jornadas) y los países que
        #          falten (Italia, Uruguay, Ecuador). La temporada vieja ya cerró con su formato.
        try:
            from alpha_football.paises import completar_ligas
            completar_ligas(estado)
            estado['equipos'] = liga.equipos
        except Exception as e_comp:
            logger.error(f"Error completando las ligas a 12: {e_comp}")

        _pc.mostrar("PASANDO DE TEMPORADA", "Generando agentes libres y regens…", 0.5)
        # 4b-bis. v2.3.8: retiros (35+ años, sorteado) → regens de su país y posición.
        try:
            from alpha_football.retiros import procesar_retiros
            procesar_retiros(estado)
        except Exception as e_ret:
            logger.error(f"Error procesando retiros: {e_ret}")

        _pc.mostrar("PASANDO DE TEMPORADA", "Procesando mercado de pases…", 0.65)
        # 4c. Ingresos de la IA. v0.4.11.0: ya no hay ronda de pretemporada (la IA fichaba antes
        #     que el user); ahora ficha en la ventana de inicio, jornada a jornada, a la vez que él.
        try:
            from alpha_football.mercado_ia import ingresos_fin_temporada
            ingresos_fin_temporada(estado, paises=_paises)
            estado['mercado_ia_log'] = []
        except Exception as e_mia:
            logger.error(f"Error en los ingresos de temporada de la IA: {e_mia}")

        try:  # v4.4.0: la IA vende a los que pidieron salir tras descender
            from alpha_football.mercado_ia import vender_salidas_forzadas
            vender_salidas_forzadas(estado)
        except Exception as e_sf:
            logger.error(f"Error vendiendo las salidas forzadas de la IA: {e_sf}")

        try:  # v4.4.0: objetivo de la IA para la temporada que empieza (tras la pretemporada)
            from alpha_football.nivel_temporada import foto_objetivos_ia
            foto_objetivos_ia(estado, paises=_paises)
        except Exception as e_foto:
            logger.error(f"Error guardando los objetivos de la IA: {e_foto}")

        _pc.mostrar("PASANDO DE TEMPORADA", "Contratos y finanzas…", 0.8)
        # 4d. v2.9.0: contratos (−1 año; los del user que vencen se van libres) y quiebra.
        try:
            from alpha_football.finanzas import cierre_temporada
            cierre_temporada(estado)
        except Exception as e_fin:
            logger.error(f"Error en el cierre financiero de la temporada: {e_fin}")

        # DESPUÉS del cierre de contratos: el que se va libre no recibe oferta ni se cotiza con su contrato viejo
        try:  # v4.4.0: primera tanda de ofertas para los que piden salir (la J1 ya es ventana)
            from alpha_football.salidas import ofertas_garantizadas
            ofertas_garantizadas(estado)
        except Exception as e_og:
            logger.error(f"Error creando las ofertas de pretemporada: {e_og}")
        try:  # J1 es ventana: vuelven los préstamos de 1 año y arrancan los acordados
            from alpha_football.prestamos import revisar_jornada as _prestamos_j1
            _prestamos_j1(estado)
        except Exception as e_pr:
            logger.error(f"Error con los préstamos al empezar la temporada: {e_pr}")
        try:  # v0.4.11.0: sin ventana de cierre, lo acordado tras el invierno se concreta al abrir la J1
            from alpha_football import traspasos_pendientes as _tp_j1
            _tp_j1.ejecutar(estado)
            _tp_j1.limpiar_ofertas(estado)
        except Exception as e_tp:
            logger.error(f"Error concretando los traspasos acordados al empezar la temporada: {e_tp}")

        _pc.mostrar("PASANDO DE TEMPORADA", "Preparando nueva temporada…", 0.9)
        # 5. v3.8.0: copas de la temporada nueva (clasificados por la tabla final de cada 1ª).
        if not estado.get('copa_clasificado_motivo') and getattr(liga, 'division', 1) == 2:
            estado['copa_clasificado_motivo'] = "En 2ª división no se clasifica a copa."
        try:
            from alpha_football.ui.copa_screen import iniciar_copas_temporada
            iniciar_copas_temporada(estado, forzar=True, tipos=_tipos_copa)
        except Exception as e_copa_nueva:
            logger.error(f"Error al sortear las copas de la temporada nueva: {e_copa_nueva}")
        from alpha_football import copas_nacionales as NAC     # con las divisiones ya cambiadas
        NAC.asegurar(estado, forzar=True, conts=None if _paises is None else {_continente})

        if _paises is None:   # v0.4.16.0 (F6): un save sin desfase cerró todo junto; desde aquí cada continente va por su fecha
            _pc.mostrar("PASANDO DE TEMPORADA", "El otro continente, a mitad de temporada", 0.94)
            try:
                _TS.arrancar_desfase(estado)
            except Exception as e_desfase:
                logger.error(f"No se pudo desfasar los continentes tras el cierre: {e_desfase}")

        _album.sincronizar(estado, sale_en=temp_anterior)       # retiros y contratos vencidos, antes de guardar

        _pc.mostrar("PASANDO DE TEMPORADA", "Guardando la partida", 0.97)
        # 6. Autoguardar la partida de forma automática y atómica en el slot activo
        try:
            from alpha_football import save as _save
            from alpha_football.models import EstadoJuego
            
            alin = estado.get('alineacion_activa')
            datos_estado = {
                "ligas": [liga.to_dict()],
                "copas": [],
                "equipo_usuario_id": mi_equipo.id,
                "liga_usuario_id": liga.tipo,
                "temporada": nueva_temp,
                "historial": estado.get("historial", []),
                "transfer_log": estado.get("transfer_log", []),
                "pantalla_actual": "temporada",
                "alineacion_activa": {
                    "titulares": list(alin.titulares),
                    "formacion": str(alin.formacion),
                    "convocados": list(getattr(alin, 'convocados', []) or []),
                } if alin else None,
                "dt_nombre": estado.get("dt_nombre", ""),
                "dt_nacionalidad": estado.get("dt_nacionalidad", ""),
                # v0.8.7.5: persistir clasificación a copa de la NUEVA temporada (recién
                # calculada arriba) para que al recargar este autosave el historial
                # muestre "No clasificado" si el usuario no clasificó.
                "copa_clasificado": estado.get("copa_clasificado"),
                "copa_user_en_copa": estado.get("copa_user_en_copa"),
                "copa_clasificado_motivo": estado.get("copa_clasificado_motivo", ""),
                "copa_mejor_fase_temp": estado.get("copa_mejor_fase_temp"),
                # v2.3.5: división del usuario + 2ª divisiones + 1ª del país (tras el swap)
                **_save.campos_divisiones(estado),
            }
            estado_juego = EstadoJuego.from_dict(datos_estado)
            slot = estado.get('slot_activo')
            if not slot:   # carrera nunca guardada: primer slot libre (como main.py), no pisar otra partida
                libres = [i + 1 for i, h in enumerate(_save.listar_slots()) if h is None]
                slot = estado['slot_activo'] = libres[0] if libres else 1
            nombre_save = f"{mi_equipo.corto} (T{nueva_temp} J1)"
            _save.guardar_en_slot(estado_juego, slot, nombre_save)
            logger.info(f"Partida autoguardada en slot {slot} al avanzar a Temporada {nueva_temp}.")
        except Exception as e_save:
            logger.error(f"Fallo al autoguardar al avanzar de temporada: {e_save}")

    except Exception as e:
        logger.error(f"Error crítico en avanzar_nueva_temporada: {e}")
    finally:
        if liga and mi_equipo:                  # sin partida no hubo carga que mostrar
            _pc.mostrar("PASANDO DE TEMPORADA", "Listo", 1.0)
        _pc.cerrar(minimo=_pc.MINIMO_TEMPORADA)      # v0.4.23.0: ~3 s en el juego real: se leen los titulares
        _pc.fijar_titulares(None)


# Rects expuestos (los usa la ayuda H)
R_BANNER = pygame.Rect(20, 16, 560, 424)
R_CLASIFICACION = pygame.Rect(596, 16, 664, 424)
R_PREMIOS = pygame.Rect(20, 454, 1240, 142)
R_BONO = pygame.Rect(20, 610, 800, 76)
R_AVANZAR = pygame.Rect(836, 610, 424, 76)


def _clave_tabla(eq) -> tuple:
    return (getattr(eq, 'puntos', 0), getattr(eq, 'gf', 0) - getattr(eq, 'gc', 0), getattr(eq, 'gf', 0))


def premios(liga) -> list:
    """[(premio, jugador, club, dato)] de la liga: goleador, asistente, valla invicta y mejor nota (los que haya)."""
    todos = [(j, eq) for eq in liga.equipos for j in eq.jugadores]
    porteros = [x for x in todos if x[0].posicion == 'POR']
    con_partidos = [x for x in todos if x[0].partidos_jugados >= 4]

    def mejor(lista, valor):
        return max(lista, key=lambda x: valor(x[0]), default=None)
    out = []
    for premio, x, dato in (("Bota de oro", mejor(todos, lambda j: j.goles_liga), lambda j: f"{j.goles_liga} goles"),
                            ("Máximo asistente", mejor(todos, lambda j: j.asistencias), lambda j: f"{j.asistencias} asistencias"),
                            ("Guante de oro", mejor(porteros, lambda j: j.porterias_cero), lambda j: f"{j.porterias_cero} vallas invictas"),
                            ("Jugador MVP", mejor(con_partidos, lambda j: j.promedio_nota), lambda j: f"Nota {j.promedio_nota}")):
        if x:
            out.append((premio, x[0], x[1], dato(x[0])))
    return out


def _tarjeta_premio(screen, r: pygame.Rect, estado: dict, liga, premio: str, j, eq, dato: str) -> None:
    M.vineta(screen, r)
    cara = L.retrato(persona_de(estado, eq, j, liga.equipos), 104, r.height - 2 * M.BORDE)
    screen.blit(cara, (r.x + M.BORDE, r.y + M.BORDE))
    pygame.draw.line(screen, M.TINTA, (r.x + 107, r.y), (r.x + 107, r.bottom - 1), M.BORDE)
    x, w = r.x + 120, r.width - 130
    mio = eq.id == estado['mi_equipo'].id
    M.etiqueta(screen, premio + (", ¡tuyo!" if mio else ""), (x, r.y + 12), 15, ancho=w)
    M.texto(screen, j.nombre_completo, (x, r.y + 44), 26, 'titulo', ancho=w, minimo=17)
    M.texto(screen, eq.nombre, (x, r.y + 74), 16, 'texto', M.GRIS, ancho=w)
    M.texto(screen, dato, (x, r.y + 98), 22, 'negrita', ancho=w)


def _bono(estado: dict, liga, puesto: int) -> tuple:
    """(liga, copa): lo que se cobra al cerrar, con las mismas tablas de `_avanzar`."""
    tipo = getattr(liga, 'tipo', '') or ''
    tabla = paises.tabla_bonos(tipo, getattr(liga, 'division', 1))
    return tabla[max(0, min(len(tabla) - 1, puesto - 1))], _premios_copa_temporada(estado)


def _dibujar_campeon(screen, estado: dict, campeon, soy: bool, puesto: int, liga) -> None:
    temporada = estado.get('temporada', 1)
    p = persona_de(estado, campeon, None, liga.equipos)
    L.en_pantalla(screen, R_BANNER, ('resumen', temporada, campeon.nombre), lambda c: L.ESCENAS['copa_arriba'](c, p, p, temporada, {}), estadio=talla_estadio(estado, campeon), copa=copas.de_liga(liga))
    r = R_BANNER
    M.etiqueta(screen, f"Temporada {temporada}: {liga.nombre}", (r.x, r.y), 17, ancho=r.width - 40)
    ls, px = M.lineas_que_caben("¡Campeones!" if soy else campeon.nombre, 440, 56, 'titulo', 2, 30)
    paso = round(px * .92)
    hoja = pygame.Rect(r.x + M.BORDE, r.bottom - M.BORDE - paso * len(ls) - 48, 0, paso * len(ls) + 48)
    hoja.width = max(max(M.fuente(px, 'titulo').size(ln)[0] for ln in ls), 330) + 60
    M.poligono(screen, [hoja.topleft, (hoja.right, hoja.y), (hoja.right - 34, hoja.bottom), hoja.bottomleft], M.PAPEL)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (hoja.x + 14, hoja.y + 8 + i * paso), px, 'titulo')
    pie = ('Y contigo en el banquillo' if soy else f"El campeón. Tú, {puesto}º: ya habrá revancha")
    M.texto(screen, pie, (hoja.x + 14, hoja.bottom - 20), 19, 'negrita', ancla='midleft', ancho=hoja.width - 60)


_sonado: dict = {}                      # temporadas cuyo resumen ya sonó


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    navegacion.propio()      # esta pantalla mueve su propio foco
    try:
        liga = estado.get('liga')
        mi_equipo = estado.get('mi_equipo')
        if not liga or not mi_equipo:
            return "menu"
        from alpha_football import momentos
        if momentos.campeon_de_liga(estado):              # primero el festejo, después las cuentas
            estado['momento_volver'] = 'resumen_temporada_screen'
            return 'momento_screen'
        tabla = sorted(liga.equipos, key=_clave_tabla, reverse=True)
        campeon = tabla[0]
        puesto = next((i + 1 for i, eq in enumerate(tabla) if eq.id == mi_equipo.id), 1)

        mouse_pos = pygame.mouse.get_pos()
        click_pos = None
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                click_pos = event.pos
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                click_pos = R_AVANZAR.center   # Enter / Espacio = empezar la temporada

        M.papel(screen)
        if estado.get('animaciones', True):               # la hoja de las cuentas; si fuiste campeón, palmas
            sonidos.una_vez(_sonado, f"{id(liga)}:{estado.get('temporada')}", 'aplauso' if puesto == 1 else 'papel', .8)
        _dibujar_campeon(screen, estado, campeon, campeon.id == mi_equipo.id, puesto, liga)

        r = M.vineta(screen, R_CLASIFICACION)
        pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 42))
        M.texto(screen, "Clasificación final", (r.x + 16, r.y + 22), 28, 'titulo', M.PAPEL, 'midleft')
        dt = f"DT {estado.get('dt_nombre') or 'DT'} ({estado.get('dt_nacionalidad') or 'Colombia'})"
        M.texto(screen, dt, (r.right - 16, r.y + 22), 17, 'negrita', M.PAPEL, 'midright', 340)
        alto = min(28, (r.height - 42 - 34) // max(1, len(tabla)))
        columnas = [("Nº", 44, 'centro'), ("Club", 296, 'izq'), ("PJ", 60, 'centro'), ("GF", 60, 'centro'), ("GC", 60, 'centro'),
                    ("DG", 56, 'centro'), ("Pts", 60, 'centro')]
        filas = [[i + 1, eq.nombre, eq.pj, eq.gf, eq.gc, f"{eq.gf - eq.gc:+d}" if eq.gf != eq.gc else "0", eq.puntos]
                 for i, eq in enumerate(tabla)]
        M.tabla(screen, (r.x + 14, r.y + 46, r.width - 28, 0), columnas, filas, alto, min(18, alto - 6), puesto - 1, (0,))

        lista = premios(liga)
        ancho = (R_PREMIOS.width - 12 * 3) // 4
        for i, x in enumerate(lista):
            _tarjeta_premio(screen, pygame.Rect(R_PREMIOS.x + i * (ancho + 12), R_PREMIOS.y, ancho, R_PREMIOS.height), estado, liga, *x)

        try:
            de_liga, de_copa = _bono(estado, liga, puesto)
            r = M.vineta(screen, R_BONO)
            M.texto(screen, f"+${de_liga + de_copa:,}", (r.x + 18, r.centery + 3), 50, 'titulo', ancla='midleft', ancho=330)
            M.texto(screen, "Bono de fin de temporada", (r.x + 370, r.y + 7), 20, 'negrita', ancho=410)
            M.texto(screen, f"Liga ${de_liga:,}  ·  Copa ${de_copa:,}", (r.x + 370, r.y + 30), 17, 'texto', M.GRIS, ancho=410)
            from alpha_football import ciudad, directiva
            oc = directiva.definir_objetivo_ciudad(estado)
            if oc:                                        # lo que pidieron en la ciudad deportiva
                hecho = oc.get('cumplido') or ciudad.avance_objetivo(estado, oc, al_cierre=True)[0] >= 1
                M.texto(screen, f"Ciudad: {oc['texto']} ({'cumplido' if hecho else 'fallado'})", (r.x + 370, r.y + 51), 17, 'negrita',
                        M.TINTA if hecho else M.ROJO, ancho=410)
        except Exception as e_bono:
            logger.error(f"Error al mostrar el bono de la temporada: {e_bono}")

        M.boton(screen, R_AVANZAR, f"Empezar temporada {estado.get('temporada', 1) + 1}", R_AVANZAR.collidepoint(mouse_pos),
                principal=True, px=38, estilo='titulo')

        if click_pos and R_AVANZAR.collidepoint(click_pos):
            # primero el cierre (es quien crea promo_releg_data) y luego a dónde se va
            avanzar_nueva_temporada(estado)
            return siguiente_pantalla_tras_temporada(estado)
        return None
    except Exception as e_render:
        logger.error(f"Error al renderizar resumen_temporada_screen: {e_render}", exc_info=True)
        return "menu"
