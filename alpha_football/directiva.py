# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Directiva (v2.8.0)
Objetivo de la temporada según el nivel de la plantilla, confianza de la directiva
(sube y baja con los resultados), premio o multa al cierre y despido si no se cumple.
Al despedido le ofrecen 3 clubes de menor nivel de las 10 ligas.
"""
from __future__ import annotations

import logging
import random
from typing import Optional
from alpha_football import economia as ECO

logger = logging.getLogger(__name__)

TIPOS = ['campeon', 'copa', 'mitad', 'salvarse', 'ascenso']
CONFIANZA_INICIAL = 70         # el primer objetivo fallado es una advertencia; reincidir = despido
CONFIANZA_TRAS_AVISO = 40
PREMIO = {'superado': 0.30, 'cumplido': 0.15, 'fallado': -0.20}
# v3.1.0: calificación de DT (0-100, sigue al DT entre clubes) y pedidos de la directiva.
CALIF_INICIAL = 50
CALIF = {'superado': 8, 'cumplido': 4, 'fallado': -8, 'liga': 10, 'copa': 12, 'descenso': -12,
         'despido': -10, 'pedido_ok': 3, 'pedido_mal': -4, 'clasico_perdido': -2}
PUESTOS_CATASTROFE = 4
PUNTOS_PEDIDO = 8
JORNADAS_PEDIDO = 5
CONFIANZA_PERDON = 60           # con esta confianza al cerrar, el primer fracaso es solo advertencia
CONFIANZA_ULTIMATUM = 15        # por debajo, desde mitad de temporada: ultimátum (uno por temporada)
PUNTOS_ULTIMATUM = 7


MARGEN_OBJETIVO = 0            # v4.6.0: la meta es el ranking por media (antes +1: ~70-85% de cumplimiento)
VENTAJA_PARA_TITULO = 5        # v4.6.0: se exige el título con 5+ de media sobre el 2º (antes 8)
TOPE_SALARIAL_PCT = 0.70       # v4.6.0: la masa salarial no puede pasar el 70% de los ingresos esperados
SALDO_MIN_PCT = 0.10           # v4.6.0: cerrar con al menos el 10% del presupuesto inicial
MARGEN_MASA_INICIAL = 1.10     # v4.6.0: el tope nunca queda bajo la masa heredada + 10% (no castiga la plantilla que ya tenías)
PUESTO_EXTRA_USER = 2          # v0.4.11.0: en 1ª al user se le piden dos puestos más que su ranking por media
PUESTO_EXTRA_USER_2A = 1       # v0.4.11.0: en 2ª, uno (ya es la más dura: 50-57% con el criterio de la IA)
MITAD_EXTRA_USER = 1           # v0.4.11.0: "terminar entre los N primeros" llega un puesto más abajo de la mitad
VENTAJA_TITULO_USER = 3        # v0.4.11.0: y el título con 3+ de media sobre el 2º
EXIGENTE_SOLO_MITAD_ALTA = False   # v0.4.11.0: ver tests/calibrar_objetivos.py (meta: caída de 10 a 15 puntos)
# Medido en 60 temporadas simuladas por liga (cumplimiento IA → user): Premier 68.3 → 56.2% y BetPlay
# 65.7 → 53.8% en 1ª (caída 12.1 y 11.9); en 2ª, Premier 50.3 → 44.0% y BetPlay 57.4 → 49.7%.
# Con un solo puesto extra en 1ª la caída era de 4 puntos; con tres, 16.4 y 13.7.


PODIO = 3


def objetivo_por_ranking(r: int, n: int, division: int, cupo: int, ventaja: float = 0.0,
                         exigente: bool = False, hay_descenso: bool = True) -> tuple:
    """
    (tipo, puesto máximo que cumple, texto) según el ranking r de n por media de plantilla.
    Medido en 1000 temporadas: exigir exactamente el ranking era cumplir 23-61%; con +1
    puesto de margen (y el título solo para dominadores) queda en ~70-85%.
    """
    meta = min(n, r + MARGEN_OBJETIVO)
    ventaja_titulo = VENTAJA_PARA_TITULO
    mitad = n // 2
    if exigente:                       # v0.4.11.0: solo el user como DT (la IA sigue como antes)
        ventaja_titulo = VENTAJA_TITULO_USER
        mitad += MITAD_EXTRA_USER
        if not EXIGENTE_SOLO_MITAD_ALTA or r <= n // 2:
            meta = max(1, meta - (PUESTO_EXTRA_USER_2A if division == 2 else PUESTO_EXTRA_USER))
    if division == 2:
        if meta <= 2:
            return 'ascenso', 2, "Ascender a 1ª división (top 2)"
        return 'mitad', meta, f"Terminar entre los {meta} primeros"
    if r == 1 and ventaja >= ventaja_titulo:
        return 'campeon', 1, "Ser campeón de liga"
    if not cupo:                       # sin copa internacional: la meta de arriba es el podio
        meta = max(meta, min(n, PODIO))
    if meta <= cupo:
        return 'copa', cupo, f"Clasificar a la copa internacional (top {cupo})"
    if meta <= mitad:
        return 'mitad', meta, f"Terminar entre los {meta} primeros"
    if hay_descenso and meta <= n - 2:
        return 'salvarse', max(1, n - 2), "No descender"
    return 'salvarse', max(1, n - 1), "No terminar último"


def _dc(estado) -> dict:
    return estado.setdefault('datos_carrera', {})


def completar_financieros(estado: dict, obj: dict) -> dict:
    """v4.6.0: tope de masa salarial y saldo mínimo del objetivo (también para objetivos de saves viejos)."""
    if not isinstance(obj, dict):
        return obj
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    if ECO.realista(estado) and 'saldo_minimo' not in obj and mi is not None and liga is not None:
        obj['presupuesto_ref'] = ECO.ingresos(estado)
    if 'tope_salarial' not in obj and liga is not None and mi is not None:
        from alpha_football.finanzas import ingresos_esperados, masa_salarial
        from alpha_football import club_propio as CPR
        obj['tope_salarial'] = int(max(CPR.factor_tope(estado, TOPE_SALARIAL_PCT) * ingresos_esperados(
            mi, getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1),
            MARGEN_MASA_INICIAL * masa_salarial(mi, estado)))
    if 'saldo_minimo' not in obj:
        obj['saldo_minimo'] = int(SALDO_MIN_PCT * max(0, int(obj.get('presupuesto_ref', 0) or 0)))
    return obj


def avisar_tope_salarial(estado: dict) -> None:
    """v4.6.0: correo (una vez por mitad de temporada) si la masa salarial pasa el tope."""
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        obj = definir_objetivo(estado)
        if not obj or liga is None or mi is None:
            return
        from alpha_football.finanzas import masa_salarial
        masa, tope = masa_salarial(mi, estado), int(obj.get('tope_salarial', 0) or 0)
        if not tope or masa <= tope:
            return
        from alpha_football import temporada as _T      # v0.4.13.0: la mitad es una fecha
        mitad = 2 if _T.segunda_mitad(estado) else 1
        avisos = obj.setdefault('avisos_tope', [])
        if mitad in avisos:
            return
        avisos.append(mitad)
        from alpha_football import correo as C
        C.enviar(estado, 'directiva', "Te pasaste del tope salarial",
                 f"Le advertimos que la masa salarial asciende a ${masa / 1_000_000:.1f}M y supera el tope "
                 f"de ${tope / 1_000_000:.1f}M fijado para esta temporada. Si la temporada cierra en estas "
                 "condiciones, el objetivo financiero se considerará incumplido y, además, la liga sancionará "
                 "al club: una temporada sin fichar (ni agentes libres ni préstamos), y una multa si cierra con "
                 "mala salud financiera.",      # v0.4.17.0
                 C.accion('objetivos_screen', "VER OBJETIVOS"))
    except Exception as e:
        logger.error(f"Error al revisar el tope salarial: {e}")


def _por_tamano(obj: dict) -> str:
    if not obj.get('escalon'):
        return ""
    from alpha_football.crecimiento import nombre_escalon
    return (f"Tamaño del club: {nombre_escalon(obj['escalon']).lower()}."
            + (" Con ese nombre, el plantel no es excusa: por eso la meta es más alta." if obj.get('por_tamano') else "") + "\n")


def _correo_objetivos(estado: dict, obj: dict) -> None:
    """v4.7.0: la directiva comunica los objetivos de la temporada (deportivo y financieros)."""
    try:
        from alpha_football import correo as C
        ref = int(obj.get('presupuesto_ref', 0) or 0)
        m = lambda v: f"${v / 1_000_000:.1f}M"
        om, oj = definir_objetivo_marca(estado), definir_objetivo_juveniles(estado)   # v4.7.0
        oc = definir_objetivo_ciudad(estado)
        extra = (f"Marca: {om['texto']}.\n" if om else "") + (f"Juveniles: {oj['texto']}.\n" if oj else "") \
            + (f"Ciudad deportiva: {oc['texto']}.\n" if oc else "")
        C.enviar(estado, 'directiva', f"Objetivos de la temporada {obj.get('temporada', estado.get('temporada', 1))}",
                 "Le comunicamos los objetivos que la directiva fija para esta temporada.\n\n"
                 f"Objetivo deportivo: {obj.get('texto', '')}. Ranking de la plantilla por media: "
                 f"{obj.get('ranking_inicial', '?')}º.\n"
                 f"{_por_tamano(obj)}"
                 f"Tope de masa salarial: {m(int(obj.get('tope_salarial', 0) or 0))}.\n"
                 f"Saldo mínimo al cierre: {m(int(obj.get('saldo_minimo', 0) or 0))}.\n"
                 f"{extra}\n"
                 f"Si supera el objetivo deportivo recibirá un premio de {m(ref * PREMIO['superado'])}; si lo "
                 f"cumple, {m(ref * PREMIO['cumplido'])}. Fallar cualquiera de los objetivos supone una "
                 "advertencia, y reincidir, la rescisión de su contrato. Cerrar la temporada sobre el tope "
                 "salarial trae además una sanción de la liga: una temporada sin fichar (ni agentes libres ni "
                 "préstamos), y una multa si el club cierra con mala salud financiera.",      # v0.4.17.0
                 C.accion('objetivos_screen', "VER OBJETIVOS"))
    except Exception as e:
        logger.error(f"No se pudo enviar el correo de objetivos: {e}")


def definir_objetivo(estado: dict) -> Optional[dict]:
    """El objetivo de la temporada actual (se fija una sola vez por temporada)."""
    try:
        dc = _dc(estado)
        temporada = int(estado.get('temporada', 1) or 1)
        obj = dc.get('objetivo')
        if isinstance(obj, dict) and obj.get('temporada') == temporada:
            return completar_financieros(estado, obj)
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if liga is None or mi is None:
            return None
        ranking = sorted(liga.equipos, key=lambda e: -getattr(e, 'ovr_promedio', 0))
        r = next((i + 1 for i, e in enumerate(ranking) if e is mi or e.id == mi.id), len(ranking))
        division = getattr(liga, 'division', 1) or 1
        try:
            from alpha_football.ui.copa_screen import cupos_copa
            cupo = cupos_copa(getattr(liga, 'tipo', ''))
        except Exception:
            cupo = 3
        ventaja = (ranking[0].ovr_promedio - ranking[1].ovr_promedio) if len(ranking) > 1 else 0
        from alpha_football.paises import tiene_2a
        from alpha_football import crecimiento as CRE       # a un club grande se le pide por lo que es, no por su plantel
        r_pedido = CRE.puesto_pedido(estado, r)
        tipo, pos_max, texto = objetivo_por_ranking(r_pedido, len(ranking), division, cupo, ventaja, exigente=True,
                                                    hay_descenso=tiene_2a(getattr(liga, 'tipo', '')))
        por_tamano = r_pedido < r
        if division == 1 and (dc.get('ascendidos') or {}).get(mi.nombre) == temporada:     # recién ascendido
            tipo, pos_max, texto = 'salvarse', max(1, len(ranking) - 1), "No terminar último"
            por_tamano = False
        else:      # club creado por el user: la meta pactada al fundarlo y, después, según su historia
            from alpha_football import club_propio as CPR
            pactada = CPR.meta_liga(estado, temporada, pos_max, division, len(ranking), cupo)
            if pactada:
                (tipo, pos_max, texto), por_tamano = pactada, False
        obj = dc['objetivo'] = {'temporada': temporada, 'tipo': tipo, 'pos_max': pos_max, 'texto': texto,
                                'ranking_inicial': r, 'escalon': CRE.escalon(mi), 'por_tamano': por_tamano,
                                'presupuesto_ref': int(getattr(mi, 'balance', 0) or 0)}
        dc.setdefault('confianza', CONFIANZA_INICIAL)
        completar_financieros(estado, obj)
        _correo_objetivos(estado, obj)          # v4.7.0: lo primero que ves de la temporada
        return obj
    except Exception as e:
        logger.error(f"Error al definir el objetivo: {e}")
        return None


def confianza(estado: dict) -> int:
    return int(_dc(estado).get('confianza', CONFIANZA_INICIAL))


def texto_confianza(c: int) -> str:
    return ("Total" if c >= 85 else "Alta" if c >= 70 else "Media" if c >= 45
            else "Baja" if c >= 25 else "Crítica")


def actualizar_confianza(estado: dict, gf: int, gc: int) -> None:
    """+3 por victoria, −3 por derrota (−2 en un club de barrio, −4 en un gigante), de 0 a 100."""
    from alpha_football.crecimiento import exigencia
    delta = 3 if gf > gc else (-exigencia(estado) if gf < gc else 0)
    dc = _dc(estado)
    dc['confianza'] = max(0, min(100, confianza(estado) + delta))
    if dc['confianza'] < 40 and not dc.get('aviso_confianza'):   # v3.1.0: aviso por correo
        dc['aviso_confianza'] = True
        from alpha_football import correo as C
        C.enviar(estado, 'presidente', "Estoy preocupado",
                 f"Míster, le soy sincero: la confianza de la directiva en usted cayó a {dc['confianza']}. "
                 "Yo lo sigo defendiendo, pero necesito resultados para seguir haciéndolo.",
                 C.accion('objetivos_screen', "VER OBJETIVOS"))   # v0.4.10.0
    elif dc['confianza'] >= 40:
        dc['aviso_confianza'] = False


def calif_dt(estado: dict) -> int:
    return int(_dc(estado).get('calif_dt', CALIF_INICIAL))


def ajustar_calif(estado: dict, delta: int) -> int:
    _dc(estado)['calif_dt'] = max(0, min(100, calif_dt(estado) + int(delta)))
    return calif_dt(estado)


def _desciende(estado: dict, posicion: int) -> bool:
    from alpha_football.paises import sin_descenso
    liga = estado.get('liga')
    return (not sin_descenso(getattr(liga, 'tipo', '')) and getattr(liga, 'division', 1) == 1
            and posicion >= len(getattr(liga, 'equipos', []) or []) - 1)


def es_catastrofico(estado: dict, posicion: int, pos_max: int) -> bool:
    """Descender o quedar 4+ puestos por debajo de la meta: despido sin segunda oportunidad (salvo que la
    confianza o un título reciente lo salven, ver evaluar_temporada; el descenso no lo salva nada)."""
    return _desciende(estado, posicion) or posicion - pos_max >= PUESTOS_CATASTROFE


def evaluar_temporada(estado: dict, posicion: int) -> dict:
    """
    Cierre de temporada: compara el puesto final con el objetivo, aplica premio o multa
    sobre el presupuesto con que empezó la temporada y decide el despido.
    """
    dc = _dc(estado)
    confianza_cierre = confianza(estado)        # antes de tocarla en esta evaluación
    # El objetivo guardado es el de la temporada que termina (al cerrar, estado['temporada']
    # ya puede apuntar a la siguiente).
    obj = dc.get('objetivo') or definir_objetivo(estado) or {}
    mi = estado.get('mi_equipo')
    pos_max = int(obj.get('pos_max', 99))
    resultado = 'superado' if posicion < pos_max else 'cumplido' if posicion <= pos_max else 'fallado'
    # abs(): con un presupuesto de referencia negativo el premio seguía siendo multa (y al revés)
    monto = int(abs(int(obj.get('presupuesto_ref', 0) or 0)) * PREMIO[resultado])
    if mi is not None:
        mi.balance = int(getattr(mi, 'balance', 0) or 0) + monto
    deuda = int((obj.get('espaldarazo') or {}).get('deuda', 0) or 0)
    oc = dc.get('objetivo_copa')
    if ECO.realista(estado):
        if mi is not None:
            ECO.liquidar_tv(estado, mi)
        deuda = ECO.deuda_cierre(estado, obj, posicion)
    elif deuda and isinstance(oc, dict) and oc.get('fase') and oc.get('temporada') == obj.get('temporada') and \
            _indice_fase_copa(estado.get('copa_mejor_fase_temp') or 'Fase de liga') < _indice_fase_copa(oc['fase']):
        deuda += int(oc.get('recargo_espaldarazo', 0) or 0)      # no cumplió la meta internacional que lo pagaba
    if deuda and mi is not None:   # v4.6.0: el espaldarazo se devuelve de las ganancias (puede dejarte en rojo)
        mi.balance = int(mi.balance) - deuda
        try:
            from alpha_football.finanzas import registrar
            registrar(estado, 'directiva', -deuda, int(obj.get('temporada') or estado.get('temporada', 1) or 1),
                      concepto="Devolución del préstamo del banco" if ECO.estricta(estado)
                      else "Devolución del espaldarazo financiero")      # v0.4.27.0
        except Exception as e:
            logger.error(f"No se pudo registrar la deuda del espaldarazo: {e}")
    completar_financieros(estado, obj)
    fallos_fin = []
    sancion = None
    if mi is not None:     # v4.6.0: objetivos financieros (tope salarial y saldo mínimo al cierre)
        from alpha_football.finanzas import masa_salarial
        masa, tope = masa_salarial(mi, estado), int(obj.get('tope_salarial', 0) or 0)
        if tope and masa > tope:
            fallos_fin.append(f"masa salarial ${masa / 1_000_000:.1f}M sobre el tope de ${tope / 1_000_000:.1f}M")
            try:   # v0.4.17.0: además la liga sanciona al club (sin fichajes; multa si la salud es mala)
                from alpha_football import sancion_liga as SL
                sancion = SL.registrar(estado, masa, tope,
                                       int(obj.get('temporada') or estado.get('temporada', 1) or 1))
            except Exception as e_san:
                logger.error(f"No se pudo registrar la sanción de la liga: {e_san}")
        minimo = int(obj.get('saldo_minimo', 0) or 0)
        if int(mi.balance) < minimo:
            fallos_fin.append(f"saldo ${mi.balance / 1_000_000:.1f}M bajo el mínimo de ${minimo / 1_000_000:.1f}M")
        if ECO.estricta(estado):
            sancion = ECO.evaluar_cierre_usuario(estado, obj, posicion, monto, fallos_fin, sancion)
    fallo = resultado == 'fallado' or bool(fallos_fin)
    from alpha_football import correo as C
    despido = False
    ajustar_calif(estado, CALIF[resultado])
    if fallos_fin and resultado != 'fallado':
        ajustar_calif(estado, CALIF['fallado'])
    if posicion == 1:
        ajustar_calif(estado, CALIF['liga'])
    if estado.get('copa_mejor_fase_temp') == 'Campeón':
        ajustar_calif(estado, CALIF['copa'])
    if _desciende(estado, posicion):
        ajustar_calif(estado, CALIF['descenso'])
    temporada_fin = int(obj.get('temporada') or estado.get('temporada', 1) or 1)
    # el crédito de un título vale solo para la temporada siguiente: aquí se gasta, haga falta o no
    credito = dc.pop('credito_titulo', None) == temporada_fin
    if posicion == 1 or estado.get('copa_mejor_fase_temp') == 'Campeón':
        dc['credito_titulo'] = temporada_fin + 1
    perdon = None
    if fallo:
        # v3.1.0: segunda oportunidad salvo reincidencia o catástrofe
        previo = bool(dc.get('advertencia_dt'))
        echar = es_catastrofico(estado, posicion, pos_max) or previo
        if echar and not _desciende(estado, posicion):
            if credito:
                perdon = 'credito'
            elif not previo and confianza_cierre >= CONFIANZA_PERDON:
                perdon = 'confianza'
            if not perdon:
                from alpha_football import club_propio as CPR
                if CPR.perdona(estado, fallos_fin):
                    perdon = 'historia'
        if echar and not perdon:
            despido = True
            ajustar_calif(estado, CALIF['despido'])
        else:
            # v3.2.0: la advertencia ya no va en un correo aparte: va en el de rendimiento
            dc['advertencia_dt'] = True
            from alpha_football import club_propio as CPR
            dc['confianza'] = CPR.confianza_tras_aviso(estado, CONFIANZA_TRAS_AVISO)
    else:
        dc['advertencia_dt'] = False
        dc['confianza'] = min(100, confianza(estado) + (15 if resultado == 'superado' else 8))
    copa_ev = evaluar_objetivo_copa(estado, temporada_fin)       # v3.2.0
    nac_ev = evaluar_objetivo_nacional(estado, temporada_fin)
    marca_ev = evaluar_objetivo_secundario(estado, 'objetivo_marca', temporada_fin)          # v4.7.0
    juveniles_ev = evaluar_objetivo_secundario(estado, 'objetivo_juveniles', temporada_fin)
    ciudad_ev = evaluar_objetivo_secundario(estado, 'objetivo_ciudad', temporada_fin)
    from alpha_football import carrera_dt as CD
    indem = 0
    if despido:
        veredicto = 'despido'
        indem = marcar_despido(estado, f"No cumpliste: {obj.get('texto', 'el objetivo')} (terminaste {posicion}º)."
                               + (f" Finanzas: {'; '.join(fallos_fin)}." if fallos_fin else ""),
                               temporada_fin=temporada_fin)
    elif CD.contrato_vencido(estado, temporada_fin):
        veredicto = 'fin_contrato'
        ren = dc.get('renovacion_dt') or {}
        # tenías una oferta de renovación sin responder: todavía puedes aceptarla en la pantalla de fin de contrato
        renovable = ren.get('estado') == 'ofrecida' and int(ren.get('temporada', -1)) == temporada_fin
        marcar_despido(estado, "Terminó tu contrato." + (" Tu club mantiene su oferta de renovación."
                                                           if renovable else " No hubo renovación."),
                       temporada_fin=temporada_fin, indemnizar=False, titulo="FIN DE CONTRATO",
                       renovable=renovable)
    elif fallo:
        veredicto = 'regano'
    elif resultado == 'superado' or posicion == 1 or estado.get('copa_mejor_fase_temp') == 'Campeón':
        veredicto = 'felicitacion'
    else:
        veredicto = 'neutro'
    info = {'temporada': obj.get('temporada'), 'texto': obj.get('texto', ''), 'posicion': posicion,
            'resultado': resultado, 'monto': monto, 'despido': despido, 'veredicto': veredicto,
            'copa': copa_ev, 'copa_nac': nac_ev, 'marca': marca_ev, 'juveniles': juveniles_ev, 'ciudad': ciudad_ev, 'calif': calif_dt(estado), 'confianza': confianza(estado), 'indemnizacion': indem,
            'fallos_financieros': fallos_fin, 'deuda': deuda, 'perdon': perdon,
            'sancion': dict(sancion) if sancion else None}     # v0.4.17.0
    info['motivos'] = motivos_fallo(info)
    dc['directiva_ultimo'] = info
    # v3.2.0: correo de rendimiento + veredicto pendiente (pantalla veredicto_screen)
    msg = C.enviar(estado, 'directiva', f"Evaluación de la temporada {temporada_fin}", texto_evaluacion(info),
                   C.accion('objetivos_screen', "VER OBJETIVOS"))
    estado['veredicto_pendiente'] = {'correo_id': msg['id'], 'tipo': veredicto, 'info': info}
    dc['veredicto_pendiente'] = estado['veredicto_pendiente']
    return info


def marcar_despido(estado: dict, motivo: str, temporada_fin: Optional[int] = None,
                   indemnizar: bool = True, titulo: str = "¡DESPEDIDO!", renovable: bool = False) -> int:
    """
    v2.9.1: deja el despido pendiente en memoria y en datos_carrera (se guarda con la
    partida). v3.2.0: paga la indemnización al patrimonio y guarda el título de la pantalla
    ("FIN DE CONTRATO" cuando no renuevan). Retorna la indemnización cobrada.
    """
    monto = 0
    if indemnizar and not estado.get('despido_pendiente'):   # v4.6.0: un solo cobro por despido
        try:
            from alpha_football import carrera_dt as CD
            monto = CD.cobrar_indemnizacion(estado, temporada_fin or int(estado.get('temporada', 1) or 1))
        except Exception as e:
            logger.error(f"Error al cobrar la indemnización: {e}")
    pend = estado.get('despido_pendiente')
    if pend:
        pend['motivo'] = (pend.get('motivo', '') + " " + motivo).strip()
        if titulo == "¡DESPEDIDO!" and not renovable:   # v4.6.0: un despido por causa manda sobre el fin de contrato
            pend['titulo'] = titulo
            pend.pop('renovable', None)
    else:
        pend = estado['despido_pendiente'] = {'motivo': motivo, 'opciones': opciones_de_club(estado),
                                              'titulo': titulo}
    if renovable:
        pend['renovable'] = True         # despido_screen ofrece RENOVAR CON TU CLUB
    _dc(estado)['despido_pendiente'] = {'motivo': pend['motivo'], 'titulo': pend.get('titulo', titulo),
                                        'opciones_ids': [o.id for o in pend['opciones']],
                                        'renovable': bool(pend.get('renovable'))}
    return monto


def restaurar_despido(estado: dict) -> bool:
    """True si hay un despido pendiente (lo reconstruye desde datos_carrera si hace falta)."""
    if estado.get('despido_pendiente'):
        return True
    guardado = _dc(estado).get('despido_pendiente')
    if not guardado:
        return False
    equipos = {}
    for clave in ('primera_division', 'segunda_division'):
        for liga in (estado.get(clave) or {}).values():
            for eq in getattr(liga, 'equipos', []) or []:
                equipos.setdefault(eq.id, eq)
    opciones = [equipos[i] for i in guardado.get('opciones_ids', []) if i in equipos] or opciones_de_club(estado)
    estado['despido_pendiente'] = {'motivo': guardado.get('motivo', ''), 'opciones': opciones,
                                   'titulo': guardado.get('titulo', "¡DESPEDIDO!"),
                                   'renovable': bool(guardado.get('renovable'))}
    return True


def opciones_de_club(estado: dict, n: int = 3) -> list:
    """n clubes de menor nivel que el actual, de las 10 ligas (uno de tu país si hay)."""
    mi = estado.get('mi_equipo')
    if mi is None:
        return []
    ovr = getattr(mi, 'ovr_promedio', 70)
    todos = []
    for clave in ('primera_division', 'segunda_division'):
        for tipo, liga in (estado.get(clave) or {}).items():
            for eq in getattr(liga, 'equipos', []) or []:
                if eq is not mi and eq.id != mi.id:
                    todos.append((eq, tipo))
    azar = random.Random(f"{getattr(mi, 'nombre', '')}-{estado.get('temporada', 1)}")
    c = calif_dt(estado)     # v3.1.0: la calificación define el nivel de los clubes que llaman
    if c >= 70:
        bandas = [(ovr - 6, ovr + 3), (ovr - 12, ovr + 3), (-999, ovr + 3)]
    elif c >= 40:
        bandas = [(ovr - 12, ovr - 2), (ovr - 20, ovr - 2), (-999, ovr - 2)]
    else:
        bandas = [(ovr - 25, ovr - 8), (ovr - 35, ovr - 8), (-999, ovr - 2)]
    for lo, hi in bandas:
        banda = [(eq, t) for eq, t in todos if lo <= eq.ovr_promedio < hi]
        if len(banda) >= n:
            break
    if len(banda) < n:
        banda = sorted([(eq, t) for eq, t in todos if eq.ovr_promedio < ovr], key=lambda x: -x[0].ovr_promedio)
    if not banda:   # v3.2.0: siempre hay al menos una oferta, aunque sea de los clubes más flojos
        banda = sorted(todos, key=lambda x: x[0].ovr_promedio)[:n]
    tipo_user = getattr(estado.get('liga'), 'tipo', '')
    propios = [x for x in banda if x[1] == tipo_user]
    elegidos = [azar.choice(propios)] if propios else []
    resto = [x for x in banda if x not in elegidos]
    azar.shuffle(resto)
    elegidos += resto[:n - len(elegidos)]
    return [eq for eq, _t in sorted(elegidos, key=lambda x: -x[0].ovr_promedio)][:n]


def cambiar_de_club(estado: dict, nuevo) -> None:
    """El DT despedido toma `nuevo`: liga, equipo, once, copa y objetivo nuevos."""
    from alpha_football.models import alineacion_por_defecto
    liga_nueva = None
    for clave in ('primera_division', 'segunda_division'):
        for liga in (estado.get(clave) or {}).values():
            if liga is not None and any(e is nuevo for e in liga.equipos):
                liga_nueva = liga
    if liga_nueva is None:
        logger.error(f"cambiar_de_club: {getattr(nuevo, 'nombre', '?')} no está en ninguna liga")
        return
    viejo = estado.get('mi_equipo')
    from alpha_football import album
    album.sincronizar(estado)            # la plantilla que dejas, tal como estaba
    if viejo is not None and viejo is not nuevo:
        viejo.alineacion_activa = None      # v2.9.1: la IA vuelve a su mejor 4-3-3
    from alpha_football import temporadas as _temporadas     # v0.4.16.0: ¿cambias de continente?
    _cont_antes, _hoy_antes = _temporadas.antes_de_cambiar_de_club(estado)
    estado['liga'] = liga_nueva
    estado['mi_equipo'] = nuevo
    estado['equipos'] = liga_nueva.equipos
    estado['liga_usuario_division'] = getattr(liga_nueva, 'division', 1)
    if viejo is not None and viejo is not nuevo:
        try:  # v4.4.0: el club viejo (ya de la IA) suelta a los que pedían salir; la IA vende a los forzados
            from alpha_football.salidas import al_cambiar_de_club
            al_cambiar_de_club(estado, viejo)
        except Exception as e_sal:
            logger.error(f"cambiar_de_club: no se pudieron resolver las salidas del club viejo: {e_sal}")
    nuevo.alineacion_activa = alineacion_por_defecto(nuevo)
    estado['alineacion_activa'] = nuevo.alineacion_activa
    try:    # la ciudad del club viejo se queda allá (con sus obras); la del nuevo se crea al mirarla
        from alpha_football import ciudad
        ciudad.desmarcar(viejo)
    except Exception as e_ciu:
        logger.error(f"cambiar_de_club: no se pudo soltar la ciudad del club viejo: {e_ciu}")
    _temporadas.al_cambiar_de_club(estado, _cont_antes, _hoy_antes)      # v0.4.16.0: sigues en la jornada de esa liga
    # v3.8.0: la copa sale del motor: si el club nuevo está en una copa de esta temporada, la
    # sigue jugando el user desde su próxima fecha (lo ya jugado lo simuló la IA).
    estado['copa_clasificado_motivo'] = "Nuevo club: sin copa esta temporada."
    try:
        from alpha_football.ui.copa_screen import actualizar_claves
        actualizar_claves(estado)
    except Exception as e_cp:
        logger.error(f"cambiar_de_club: no se pudo actualizar la copa: {e_cp}")
        estado['copa_clasificado'] = estado['copa_user_en_copa'] = False
    for k in ('despido_pendiente', 'ofertas_recibidas', 'plantilla_sel', 'busq', 'busq_resultados',
              '_hub_copa_sync', 'aviso_finanzas'):
        estado.pop(k, None)
    dc = _dc(estado)
    if ECO.estricta(estado):
        ECO.al_cambiar_club(estado, viejo, nuevo)
    dc.pop('objetivo', None)
    dc.pop('objetivo_copa_nac', None)
    dc.pop('objetivo_marca', None)       # v4.7.0: se vuelven a fijar para el club nuevo
    dc.pop('objetivo_juveniles', None)
    dc.pop('objetivo_ciudad', None)
    dc['advertencia_dt'] = False
    dc.pop('pedido', None)
    dc.pop('credito_titulo', None)       # el título era con el club viejo
    dc.pop('ultimatum_temporada', None)
    dc.pop('racha', None)
    dc.pop('racha_g', None)                # v0.4.18.0: la cuenta de victorias seguidas era del club viejo
    dc.pop('despido_pendiente', None)
    dc.pop('renovacion_dt', None)          # v3.2.0
    dc.pop('objetivo_copa', None)
    if not ECO.estricta(estado):
        dc['jornadas_en_rojo'] = 0
    dc['temporadas_en_rojo'] = 0          # v4.6.0: la quiebra era del club viejo
    try:    # la deuda del rescate se queda con el club viejo; el nuevo arranca contador limpio
        from alpha_football import rescate as _RES
        _RES.al_cambiar_club(estado)
    except Exception as e_res:
        logger.error(f"cambiar_de_club: no se pudo actualizar el rescate: {e_res}")
    dc.pop('oferta_dt', None)             # v4.6.0: la oferta era para el DT del club viejo
    dc['confianza'] = CONFIANZA_INICIAL
    dc.setdefault('clubes_dirigidos', []).append(
        {'temporada': estado.get('temporada', 1), 'de': getattr(viejo, 'nombre', '?'), 'a': nuevo.nombre})
    from alpha_football import momentos
    momentos.llegada(estado, getattr(viejo, 'nombre', ''), nuevo.nombre)
    try:  # v3.4.0: DTs de la IA (tu club viejo contrata, el DT del nuevo queda libre)
        from alpha_football.entrenadores import al_cambiar_club
        al_cambiar_club(estado, viejo, nuevo)
    except Exception as e_dt:
        logger.error(f"cambiar_de_club: error con los DTs: {e_dt}")
    album.sincronizar(estado)
    estado['hub_tab'] = 'inicio'
    logger.info(f"Cambio de club: {getattr(viejo, 'nombre', '?')} → {nuevo.nombre} ({liga_nueva.nombre})")


# --- v3.1.0: pedidos de la directiva (uno por mitad de temporada) ---

def pedido_activo(estado: dict) -> Optional[dict]:
    p = _dc(estado).get('pedido')
    return p if isinstance(p, dict) and not p.get('resuelto') else None


def _jugadas(liga, mi) -> int:
    return sum(1 for p in getattr(liga, 'calendario', []) or []
               if p.jugado and mi.id in (p.local_id, p.visitante_id))


def resolver_pedido(estado: dict, cumplido: bool) -> None:
    p = pedido_activo(estado)
    if not p:
        return
    from alpha_football import correo as C
    p['resuelto'], p['cumplido'] = True, bool(cumplido)
    try:  # v4.4.0: historial de pedidos de la temporada (nivel_temporada: "ningún objetivo")
        hist = _dc(estado).setdefault('pedidos_temporada', [])
        hist.append({'temporada': int(p.get('temporada', 0) or 0), 'cumplido': bool(cumplido)})
        del hist[:-10]
    except Exception as e_ph:
        logger.error(f"No se pudo registrar el pedido de la temporada: {e_ph}")
    ajustar_calif(estado, CALIF['pedido_ok'] if cumplido else CALIF['pedido_mal'])
    dc = _dc(estado)
    dc['confianza'] = max(0, min(100, confianza(estado) + (5 if cumplido else -5)))
    C.enviar(estado, 'directiva', ("Pedido cumplido: " if cumplido else "Pedido fallado: ") + p['texto'],
             "La directiva toma nota. " + ("Le felicitamos por haber cumplido lo solicitado." if cumplido
                                           else "Lamentamos que no se haya cumplido; esto afecta a su calificación."),
             C.accion('objetivos_screen', "VER OBJETIVOS"))


PUNTOS_PEDIDO_NIVEL = ((4, 12), (2, 10))    # v0.4.14.1: (fracción 1/k del ranking por media, puntos)


def puntos_pedido(estado: dict) -> int:
    """v0.4.14.1: puntos que pide la directiva en JORNADAS_PEDIDO jornadas según el nivel del club en su
    liga (ranking por media, el mismo del objetivo): cuarto superior 12, resto de la mitad alta 10 y de la
    mitad para abajo PUNTOS_PEDIDO (8)."""
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        ranking = sorted(liga.equipos, key=lambda e: -getattr(e, 'ovr_promedio', 0))
        r = next((i + 1 for i, e in enumerate(ranking) if e is mi or e.id == mi.id), len(ranking))
        return next((pts for k, pts in PUNTOS_PEDIDO_NIVEL if r <= len(ranking) // k), PUNTOS_PEDIDO)
    except Exception as e:
        logger.error(f"No se pudo medir el nivel del club para el pedido: {e}")
        return PUNTOS_PEDIDO


def _lanzar_ultimatum(estado: dict, jugadas: int) -> bool:
    """Desde mitad de temporada y con la confianza por los suelos: PUNTOS_ULTIMATUM puntos en los próximos
    JORNADAS_PEDIDO partidos de liga o despido. Ocupa el lugar del pedido (nunca corren los dos). Uno por
    temporada. True si lo lanzó."""
    dc, liga, mi = _dc(estado), estado['liga'], estado['mi_equipo']
    temporada = int(estado.get('temporada', 1) or 1)
    if (confianza(estado) >= CONFIANZA_ULTIMATUM or dc.get('ultimatum_temporada') == temporada
            or jugadas < liga.num_jornadas // 2 or liga.num_jornadas - jugadas < JORNADAS_PEDIDO
            or estado.get('despido_pendiente')):
        return False
    previo = pedido_activo(estado)          # el pedido en curso queda anulado, sin premio ni castigo
    texto = f"{PUNTOS_ULTIMATUM} puntos en {JORNADAS_PEDIDO} partidos o fuera"
    dc['ultimatum_temporada'] = temporada
    dc['pedido'] = {'temporada': temporada, 'tipo': 'ultimatum', 'texto': texto, 'hasta': jugadas + JORNADAS_PEDIDO,
                    'puntos_ini': int(mi.puntos), 'puntos': PUNTOS_ULTIMATUM, 'resuelto': False, 'cumplido': False,
                    'creado_en': [temporada, jugadas]}
    from alpha_football import correo as C
    C.enviar(estado, 'directiva', f"Ultimátum: {texto}",
             f"La confianza de la directiva está en {confianza(estado)}. Sume {PUNTOS_ULTIMATUM} puntos en los "
             f"próximos {JORNADAS_PEDIDO} partidos de liga o prescindiremos de sus servicios."
             + (f" El pedido anterior ({previo['texto']}) queda anulado." if previo else ""),
             C.accion('objetivos_screen', "VER OBJETIVOS"))
    return True


def _resolver_ultimatum(estado: dict) -> None:
    """Cumplido: la confianza sube a CONFIANZA_TRAS_AVISO. Fallado: despido por el camino de siempre."""
    p, dc, mi = pedido_activo(estado), _dc(estado), estado['mi_equipo']
    sumados = int(mi.puntos) - int(p.get('puntos_ini', 0))
    p['resuelto'], p['cumplido'] = True, sumados >= int(p.get('puntos', PUNTOS_ULTIMATUM))
    if p['cumplido']:
        dc['confianza'] = max(confianza(estado), CONFIANZA_TRAS_AVISO)
        from alpha_football import correo as C
        C.enviar(estado, 'directiva', "Ultimátum superado",
                 f"Sumó {sumados} puntos. Sigue en su cargo; la confianza vuelve a {dc['confianza']}. "
                 "No nos haga repetirlo.", C.accion('objetivos_screen', "VER OBJETIVOS"))
        return
    ajustar_calif(estado, CALIF['despido'])
    marcar_despido(estado, f"No cumpliste el ultimátum: {sumados} puntos de {p.get('puntos', PUNTOS_ULTIMATUM)}.",
                   temporada_fin=int(p.get('temporada', 1) or 1))


def _crear_pedido(estado: dict, jugadas: int, azar: random.Random) -> None:
    liga, mi = estado['liga'], estado['mi_equipo']
    puntos = puntos_pedido(estado)
    mitad = liga.num_jornadas // 2
    fin_mitad = mitad if jugadas < mitad else liga.num_jornadas
    opciones = []
    riv = next((e for e in liga.equipos if e.nombre == getattr(mi, 'rival', '')), None)
    if riv is not None and any(not p.jugado and p.jornada <= fin_mitad and {p.local_id, p.visitante_id} == {mi.id, riv.id}
                               for p in liga.calendario):
        opciones.append(('clasico', f"Ganar el clásico contra {riv.nombre}", fin_mitad))
    if liga.num_jornadas - jugadas >= JORNADAS_PEDIDO:
        opciones.append(('puntos', f"Sumar {puntos} puntos en las próximas {JORNADAS_PEDIDO} jornadas",
                         jugadas + JORNADAS_PEDIDO))
        if any(int(j.edad) <= 21 for j in mi.jugadores):
            opciones.append(('sub21', f"Dar 3 partidos a un sub-21 en las próximas {JORNADAS_PEDIDO} jornadas",
                             jugadas + JORNADAS_PEDIDO))
    if not opciones:
        return
    tipo, texto, hasta = azar.choice(opciones)
    temporada = int(estado.get('temporada', 1) or 1)
    _dc(estado)['pedido'] = {
        'temporada': temporada, 'tipo': tipo, 'texto': texto, 'hasta': hasta,
        'puntos_ini': int(mi.puntos), 'pj_ini': {str(j.id): int(j.partidos_jugados) for j in mi.jugadores},
        'puntos': puntos,                       # v0.4.14.1: la meta del pedido 'puntos' (los viejos, sin ella, 8)
        'resuelto': False, 'cumplido': False, 'creado_en': [temporada, jugadas]}
    from alpha_football import correo as C
    C.enviar(estado, 'directiva', f"Pedido de la directiva: {texto}",
             "La directiva le encarga este objetivo a corto plazo. Cumplirlo mejorará su calificación como "
             "entrenador; no hacerlo la reducirá.", C.accion('objetivos_screen', "VER OBJETIVOS"))


def revisar_pedido(estado: dict, rng: Optional[random.Random] = None) -> None:
    """Cierre de jornada de liga: resuelve el pedido vencido y crea el de cada mitad."""
    try:
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if liga is None or mi is None:
            return
        jugadas = _jugadas(liga, mi)
        p = pedido_activo(estado)
        if p and jugadas >= int(p.get('hasta', 99)):
            if p['tipo'] == 'ultimatum':
                _resolver_ultimatum(estado)
            elif p['tipo'] == 'puntos':
                resolver_pedido(estado, mi.puntos - int(p.get('puntos_ini', 0))
                                >= int(p.get('puntos', PUNTOS_PEDIDO) or PUNTOS_PEDIDO))
            elif p['tipo'] == 'sub21':
                ini = p.get('pj_ini') or {}
                resolver_pedido(estado, any(
                    int(j.edad) <= 21 and j.partidos_jugados - int(ini.get(str(j.id), j.partidos_jugados)) >= 3
                    for j in mi.jugadores))
            else:
                resolver_pedido(estado, False)
        if (pedido_activo(estado) or {}).get('tipo') != 'ultimatum' and _lanzar_ultimatum(estado, jugadas):
            return
        actual = _dc(estado).get('pedido') or {}
        clave = [int(estado.get('temporada', 1) or 1), jugadas]
        if jugadas in (1, liga.num_jornadas // 2) and actual.get('creado_en') != clave and not pedido_activo(estado):
            _crear_pedido(estado, jugadas, rng or random.Random())
    except Exception as e:
        logger.error(f"Error al revisar el pedido de la directiva: {e}")


def cerrar_pedido_temporada(estado: dict) -> None:
    p = pedido_activo(estado)
    if p and p.get('tipo') == 'ultimatum':      # no llegó a vencer: se cae con la temporada
        p['resuelto'] = True
    elif p:
        resolver_pedido(estado, False)


# --- v3.2.0: objetivo internacional (solo si estás en la copa) ---
# v3.8.0: fases del motor de competiciones (Playoff solo en Champions; 'Fase de grupos' de la
# Libertadores equivale a 'Fase de liga').
FASES_COPA = ['Fase de liga', 'Playoff', 'Octavos', 'Cuartos', 'Semifinal', 'Finalista', 'Campeón']
TEXTO_META_COPA = {'Octavos': "Llegar a octavos de final", 'Cuartos': "Llegar a cuartos de final",
                   'Semifinal': "Llegar a semifinales", 'Finalista': "Llegar a la final",
                   'Campeón': "Ser campeón de la copa"}
CALIF_COPA = {'superado': 6, 'cumplido': 3, 'fallado': -4}


def _indice_fase_copa(fase) -> int:
    """v3.8.0: posición en FASES_COPA ('Fase de grupos' ≡ 'Fase de liga'; desconocida = 0)."""
    fase = 'Fase de liga' if fase == 'Fase de grupos' else fase
    return FASES_COPA.index(fase) if fase in FASES_COPA else 0


def meta_copa(r: int, n: int, ventaja: float = 0.0) -> str:
    """
    v3.8.0: meta de copa según el ranking r de n por media entre los clubes de la copa:
    r = 1 con 5+ de ventaja → Campeón; v4.7.0 (metas más altas): r ≤ n/6 → Finalista; r ≤ n/3 → Semifinal;
    r ≤ 2n/3 → Cuartos; si no → Octavos.
    """
    if n < 2:
        return 'Octavos'
    if r == 1 and ventaja >= VENTAJA_PARA_TITULO:
        return 'Campeón'
    if r <= n / 6:
        return 'Finalista'
    if r <= n / 3:
        return 'Semifinal'
    if r <= 2 * n / 3:
        return 'Cuartos'
    return 'Octavos'


def definir_objetivo_copa(estado: dict) -> Optional[dict]:
    """El objetivo internacional de la temporada (None si no estás en la copa)."""
    dc = _dc(estado)
    t = int(estado.get('temporada', 1) or 1)
    oc = dc.get('objetivo_copa')
    if isinstance(oc, dict) and oc.get('temporada') == t:
        return oc if oc.get('fase') else None
    mi = estado.get('mi_equipo')
    try:  # v3.8.0: los clubes y medias salen del motor de competiciones
        from alpha_football import competiciones as CP
        tipo = CP.tipo_copa_user(estado)
        clubes = list((CP.copa(estado, tipo) or {}).get('clubes', [])) if tipo else []
    except Exception as e_cp:
        logger.error(f"definir_objetivo_copa: no se pudo leer la copa: {e_cp}")
        tipo, clubes = None, []
    if not tipo or mi is None or not clubes:
        dc['objetivo_copa'] = {'temporada': t, 'fase': None}
        return None
    medias = {c['nombre']: float(c.get('ovr', 0) or 0) for c in clubes}
    medias[mi.nombre] = float(getattr(mi, 'ovr_promedio', medias.get(mi.nombre, 0)) or 0)
    ranking = sorted(medias, key=lambda n: -medias[n])
    r = ranking.index(mi.nombre) + 1
    ventaja = (medias[ranking[0]] - medias[ranking[1]]) if len(ranking) > 1 else 0
    fase = meta_copa(r, len(ranking), ventaja)
    oc = dc['objetivo_copa'] = {'temporada': t, 'fase': fase, 'texto': TEXTO_META_COPA[fase],
                                'ranking': r, 'n': len(ranking), 'tipo': tipo}
    return oc


def evaluar_objetivo_copa(estado: dict, temporada_fin: int) -> Optional[dict]:
    """Al cierre: superado +6 / cumplido +3 / fallado −4 de calificación (sin dinero ni despido)."""
    oc = _dc(estado).get('objetivo_copa')
    if not isinstance(oc, dict) or oc.get('temporada') != temporada_fin or not oc.get('fase'):
        return None
    alcanzada = estado.get('copa_mejor_fase_temp') or 'Fase de liga'
    ia = _indice_fase_copa(alcanzada)
    im = _indice_fase_copa(oc['fase'])
    resultado = 'superado' if ia > im else 'cumplido' if ia == im else 'fallado'
    ajustar_calif(estado, CALIF_COPA[resultado])
    return {'texto': oc['texto'], 'fase': oc['fase'], 'alcanzada': alcanzada, 'resultado': resultado}


# --- Copa nacional (solo calificación, sin dinero ni despido) ---
CALIF_COPA_NAC = {'superado': 4, 'cumplido': 2, 'fallado': -2}


def definir_objetivo_nacional(estado: dict) -> Optional[dict]:
    """Hasta dónde pide llegar la directiva en la copa del país según el tamaño del club (None sin copa)."""
    dc = _dc(estado)
    t = int(estado.get('temporada', 1) or 1)
    oc = dc.get('objetivo_copa_nac')
    mi = estado.get('mi_equipo')
    if isinstance(oc, dict) and oc.get('temporada') == t and oc.get('club') == getattr(mi, 'nombre', None):
        return oc
    try:
        from alpha_football import copas_nacionales as NAC
        c = NAC.copa_user(estado)
    except Exception as e:
        logger.error(f"definir_objetivo_nacional: no se pudo leer la copa: {e}")
        c = None
    if not c or mi is None:
        return None
    medias = {n: float(v[1]) for n, v in c['clubes'].items()}
    r = sorted(medias, key=lambda n: -medias[n]).index(mi.nombre) + 1
    rondas = [x['nombre'] for x in c['rondas'] if x['nombre'] != NAC.PREVIA]
    if r <= 2:
        fase, texto = 'Finalista', "Llegar a la final"
    elif r <= 6 and 'Semifinal' in rondas:
        fase, texto = 'Semifinal', "Llegar a semifinales"
    elif r <= 12 and 'Cuartos' in rondas:
        fase, texto = 'Cuartos', "Llegar a cuartos"
    else:
        fase, texto = rondas[0], "Pasar la primera criba" if rondas[0] != 'Octavos' else "Llegar a octavos"
    oc = dc['objetivo_copa_nac'] = {'temporada': t, 'club': mi.nombre, 'fase': fase,
                                    'texto': f"{texto} en {NAC.nombre(c['pais'])}"}
    return oc


def evaluar_objetivo_nacional(estado: dict, temporada_fin: int) -> Optional[dict]:
    dc = _dc(estado)
    oc = dc.get('objetivo_copa_nac')
    hecho = dc.get('copa_nac_fase') or {}
    if not isinstance(oc, dict) or oc.get('temporada') != temporada_fin or hecho.get('temporada') != temporada_fin:
        return None
    from alpha_football import copas_nacionales as NAC
    orden = NAC.ORDEN_FASES
    ia, im = orden.index(hecho['fase']), orden.index(oc['fase'])
    resultado = 'superado' if ia > im else 'cumplido' if ia == im else 'fallado'
    ajustar_calif(estado, CALIF_COPA_NAC[resultado])
    return {'texto': oc['texto'], 'fase': oc['fase'], 'alcanzada': hecho['fase'], 'resultado': resultado}


# --- v4.7.0: objetivos de Marca y Juveniles (solo calificación, como el internacional) ---
CALIF_SECUNDARIO = {'cumplido': 4, 'fallado': -3}
EDAD_ALTA = 27.5
NOMBRE_SECUNDARIO = {'objetivo_marca': 'Marca', 'objetivo_juveniles': 'Juveniles', 'objetivo_ciudad': 'Ciudad deportiva'}


def _edad_media(equipo) -> float:
    js = getattr(equipo, 'jugadores', []) or []
    return round(sum(int(getattr(j, 'edad', 25) or 25) for j in js) / len(js), 1) if js else 0.0


def _vigente(estado: dict, clave: str) -> Optional[dict]:
    oc = _dc(estado).get(clave)
    mi = estado.get('mi_equipo')
    if (isinstance(oc, dict) and oc.get('temporada') == int(estado.get('temporada', 1) or 1)
            and oc.get('club') == getattr(mi, 'nombre', None)):
        return oc
    return None


def _base_secundario(estado: dict, mi) -> dict:
    ids = [j.id for j in mi.jugadores]
    try:   # los cedidos también son del club: volver del préstamo no es un fichaje
        from alpha_football.prestamos import cedidos
        ids += [j.id for j, _club in cedidos(estado, mi.nombre)]
    except Exception as e:
        logger.error(f"No se pudieron leer los cedidos para el objetivo: {e}")
    return {'temporada': int(estado.get('temporada', 1) or 1), 'club': mi.nombre,
            'ids_inicio': ids, 'cumplido': False}


def definir_objetivo_marca(estado: dict, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Una meta de marca por temporada: valor del club +10%, fichar una estrella (media +5) o, v0.4.27.0, cobrar
    en camisetas un 10% más de lo que dejaría la popularidad de hoy (finanzas.meta_camisetas)."""
    oc = _vigente(estado, 'objetivo_marca')
    if oc is not None:
        return oc
    mi = estado.get('mi_equipo')
    if mi is None:
        return None
    from alpha_football.finanzas import valor_club, meta_camisetas
    oc = _base_secundario(estado, mi)
    from alpha_football import sancion_liga as SL       # v0.4.17.0: sancionado por la liga no puede fichar una estrella
    sancionado = SL.activa(estado) is not None
    azar = (rng or random.Random()).random()
    meta_cam = meta_camisetas(estado)
    posibles = []
    if valor_club(mi, estado) > 0:                      # en rojo: la meta de valor no tiene sentido
        posibles.append('valor')
    if not sancionado:
        posibles.append('estrella')
    if meta_cam > 0:                                    # v0.4.27.0: la venta de camisetas, otra meta de marca
        posibles.append('camisetas')
    if not posibles:
        return None                                     # sin meta de marca esta temporada
    tipo = posibles[min(int(azar * len(posibles)), len(posibles) - 1)]
    from alpha_football import club_propio as CPR
    forzado = CPR.objetivo_marca_forzado(estado)        # el laboratorio: valorizar la plantilla cada año
    if forzado in posibles:
        tipo = forzado
    if tipo == 'valor':
        meta = int(valor_club(mi, estado) * 1.10)       # v0.4.26.0: el valor incluye las camisetas
        oc.update(tipo='valor', meta=meta, texto=f"Llegar a ${meta / 1_000_000:.1f}M de valor del club")
    elif tipo == 'camisetas':
        oc.update(tipo='camisetas', meta=meta_cam,
                  texto=f"Cobrar ${meta_cam / 1_000_000:.1f}M en camisetas esta temporada")
    else:
        meta = round(float(getattr(mi, 'ovr_promedio', 0) or 0)) + 5
        oc.update(tipo='estrella', meta=meta, texto=f"Fichar un jugador de media {meta} o más")
    _dc(estado)['objetivo_marca'] = oc
    return oc


def definir_objetivo_juveniles(estado: dict, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Edad media alta → bajarla 1 año; si no, partidos de menores de 21 o fichar un joven."""
    oc = _vigente(estado, 'objetivo_juveniles')
    if oc is not None:
        return oc
    mi, liga = estado.get('mi_equipo'), estado.get('liga')
    if mi is None:
        return None
    oc = _base_secundario(estado, mi)
    edad = _edad_media(mi)
    from alpha_football import club_propio as CPR
    if CPR.objetivo_juveniles_forzado(estado):          # la fábrica de pelados: que jueguen los de la casa
        meta = max(40, int(getattr(liga, 'num_jornadas', 22) or 22) * 2)
        oc.update(tipo='partidos_u21', meta=meta, texto=f"Que los menores de 21 sumen {meta} partidos")
    elif edad >= EDAD_ALTA:
        meta = round(edad - 1.0, 1)
        oc.update(tipo='edad', meta=meta, edad_inicio=edad, texto=f"Bajar la edad media a {meta} años")
    elif (rng or random.Random()).random() < 0.5:
        n_u21 = sum(1 for j in mi.jugadores if int(getattr(j, 'edad', 25) or 25) < 21)
        jornadas = int(getattr(liga, 'num_jornadas', 22) or 22)
        meta = max(10, round(2 * n_u21 * jornadas / 22))
        oc.update(tipo='partidos_u21', meta=meta, texto=f"Que los menores de 21 sumen {meta} partidos")
    else:
        oc.update(tipo='fichar_joven', meta=21, texto="Fichar un jugador de 21 años o menos")
    _dc(estado)['objetivo_juveniles'] = oc
    return oc


def definir_objetivo_ciudad(estado: dict, rng: Optional[random.Random] = None) -> Optional[dict]:
    """Lo que la directiva pide esta temporada en la ciudad deportiva: siempre algo (ciudad.crear_objetivo)."""
    oc = _vigente(estado, 'objetivo_ciudad')
    if oc is not None:
        return oc
    try:
        from alpha_football import ciudad
        datos = ciudad.crear_objetivo(estado, rng)
    except Exception as e:
        logger.error(f"No se pudo fijar el objetivo de la ciudad: {e}", exc_info=True)
        return None
    if not datos:
        return None
    oc = {'temporada': int(estado.get('temporada', 1) or 1), 'club': estado['mi_equipo'].nombre, 'cumplido': False, **datos}
    _dc(estado)['objetivo_ciudad'] = oc
    return oc


DEFINIR_SECUNDARIO = {'objetivo_marca': definir_objetivo_marca, 'objetivo_juveniles': definir_objetivo_juveniles,
                      'objetivo_ciudad': definir_objetivo_ciudad}
TIPOS_CIUDAD = ('nivel', 'obra', 'medio', 'pareja', 'encargados', 'conservar')


def _nuevos(estado: dict, oc: dict) -> list:
    mi = estado.get('mi_equipo')
    ids = set(oc.get('ids_inicio') or [])
    return [j for j in getattr(mi, 'jugadores', []) or [] if j.id not in ids]


def progreso_secundario(estado: dict, oc: dict) -> float:
    """Fracción 0..1 para la barra de la pantalla."""
    mi = estado.get('mi_equipo')
    if not oc or mi is None:
        return 0.0
    if oc.get('cumplido'):
        return 1.0
    t, meta = oc.get('tipo'), oc.get('meta') or 0
    if t in TIPOS_CIUDAD:
        from alpha_football import ciudad
        return max(0.0, min(1.0, ciudad.avance_objetivo(estado, oc)[0]))
    if t == 'valor':     # el aporte del espaldarazo es deuda: no sube el valor
        from alpha_football.finanzas import valor_club
        f = (valor_club(mi, estado) - deuda_espaldarazo(estado)) / meta if meta > 0 else 0.0
    elif t == 'camisetas':    # v0.4.27.0: lo cobrado en camisetas esa temporada (libro_de: sin reiniciar nada)
        from alpha_football.finanzas import cobrado_camisetas
        f = cobrado_camisetas(estado, oc.get('temporada')) / meta if meta > 0 else 0.0
    elif t == 'estrella':
        f = 1.0 if any(int(j.overall) >= int(meta) for j in _nuevos(estado, oc)) else 0.0
    elif t == 'fichar_joven':
        f = 1.0 if any(int(getattr(j, 'edad', 99)) <= int(meta) for j in _nuevos(estado, oc)) else 0.0
    elif t == 'edad':
        ini = float(oc.get('edad_inicio', meta + 1.0))
        f = (ini - _edad_media(mi)) / (ini - float(meta)) if ini > meta else 1.0
    elif t == 'partidos_u21':
        suma = sum(int(getattr(j, 'partidos_jugados', 0) or 0) for j in mi.jugadores
                   if int(getattr(j, 'edad', 25) or 25) < 21)
        f = suma / meta if meta > 0 else 1.0
    else:
        f = 0.0
    return max(0.0, min(1.0, f))


def cumplido_secundario(estado: dict, oc: dict) -> bool:
    return bool(oc and (oc.get('cumplido') or progreso_secundario(estado, oc) >= 1.0))


def revisar_objetivos_secundarios(estado: dict) -> None:
    """Tras cada jornada: si Marca, Juveniles o Ciudad se cumplen, quedan cumplidos y avisa una vez."""
    for clave, definir in DEFINIR_SECUNDARIO.items():
        try:
            oc = definir(estado)
            if not oc or oc.get('cumplido') or not cumplido_secundario(estado, oc):
                continue
            oc['cumplido'] = True
            if _ya_avisado(estado, clave):
                continue
            from alpha_football import correo as C
            C.enviar(estado, 'directiva', f"Objetivo cumplido: {oc['texto']}",
                     f"Objetivo de {NOMBRE_SECUNDARIO[clave].lower()} cumplido. La directiva le felicita.",
                     C.accion('objetivos_screen', "VER OBJETIVOS"))
        except Exception as e:
            logger.error(f"Error al revisar el objetivo {clave}: {e}")


def evaluar_objetivo_secundario(estado: dict, clave: str, temporada_fin: int) -> Optional[dict]:
    """Al cierre: cumplido +4 / fallado −3 de calificación (sin dinero ni despido)."""
    oc = _dc(estado).get(clave)
    if not isinstance(oc, dict) or oc.get('temporada') != temporada_fin:
        return None
    # 'valor' se juzga con lo logrado en las jornadas: los premios de cierre ya entraron al saldo
    hecho = bool(oc.get('cumplido')) if oc.get('tipo') == 'valor' else cumplido_secundario(estado, oc)
    if not hecho and clave == 'objetivo_ciudad':      # con la obra pedida en marcha al cierre, vale
        from alpha_football import ciudad
        hecho = ciudad.avance_objetivo(estado, oc, al_cierre=True)[0] >= 1.0
    resultado = 'cumplido' if hecho else 'fallado'
    ajustar_calif(estado, CALIF_SECUNDARIO[resultado])
    return {'texto': oc.get('texto', ''), 'resultado': resultado}


# --- v4.3.0: avisos de objetivo cumplido (uno por objetivo y temporada) ---
def _ya_avisado(estado: dict, clave: str) -> bool:
    avisados = _dc(estado).setdefault('objetivos_avisados', [])
    marca_vieja = f"{clave}:{int(estado.get('temporada', 1) or 1)}"
    # el club va en la marca: si cambias de club a mitad de temporada, el objetivo del nuevo también avisa
    marca = f"{marca_vieja}:{getattr(estado.get('mi_equipo'), 'nombre', '')}"
    if marca in avisados or marca_vieja in avisados:
        return True
    avisados.append(marca)
    return False


def revisar_objetivo_copa_cumplido(estado: dict) -> bool:
    """Si la fase alcanzada en la copa ya llega a la meta, avisa por correo (una vez). True si avisó."""
    try:
        oc = _dc(estado).get('objetivo_copa')
        t = int(estado.get('temporada', 1) or 1)
        if not isinstance(oc, dict) or oc.get('temporada') != t or not oc.get('fase'):
            return False
        from alpha_football import competiciones as CP
        alcanzada = CP.fase_user(estado)
        if not alcanzada or _indice_fase_copa(alcanzada) < _indice_fase_copa(oc['fase']):
            return False
        if _ya_avisado(estado, 'copa'):
            return False
        from alpha_football import correo as C
        C.enviar(estado, 'directiva', f"Objetivo cumplido: {oc.get('texto', oc['fase'])}",
                 f"El equipo ha alcanzado {alcanzada}. La directiva está satisfecha con la campaña internacional "
                 "y le felicita por ello.",
                 C.accion('objetivos_screen', "VER OBJETIVOS"))
        return True
    except Exception as e:
        logger.error(f"Error al revisar el objetivo de copa: {e}")
        return False


def peor_posicion_posible(liga, equipo) -> int:
    """Peor puesto final posible: cuenta a los rivales que aún pueden igualar o superar tus puntos
    ganando todo lo que les queda (el empate cuenta en contra: criterio conservador)."""
    restantes = {}
    for p in getattr(liga, 'calendario', []) or []:
        if not p.jugado:
            for eid in (p.local_id, p.visitante_id):
                restantes[eid] = restantes.get(eid, 0) + 1
    mis = int(getattr(equipo, 'puntos', 0) or 0)
    return 1 + sum(1 for e in liga.equipos if e.id != equipo.id
                   and int(getattr(e, 'puntos', 0) or 0) + 3 * restantes.get(e.id, 0) >= mis)


def revisar_objetivo_liga_asegurado(estado: dict) -> bool:
    """Si la meta de liga ya no se puede perder, avisa por correo (una vez). True si avisó."""
    try:
        obj = definir_objetivo(estado)
        liga, mi = estado.get('liga'), estado.get('mi_equipo')
        if not obj or liga is None or mi is None:
            return False
        if peor_posicion_posible(liga, mi) > int(obj.get('pos_max', 0) or 0):
            return False
        if _ya_avisado(estado, 'liga'):
            return False
        from alpha_football import correo as C
        C.enviar(estado, 'directiva', f"Objetivo asegurado: {obj.get('texto', '')}",
                 "Pase lo que pase en lo que queda de temporada, el objetivo de liga ya está cumplido. "
                 "Reciba nuestras felicitaciones.",
                 C.accion('objetivos_screen', "VER OBJETIVOS"))
        return True
    except Exception as e:
        logger.error(f"Error al revisar el objetivo de liga: {e}")
        return False


# --- v3.2.0: espaldarazo financiero (más presupuesto a cambio de una meta más alta) ---
ESPALDARAZO = [(0.15, 1), (0.30, 2), (0.50, 3)]
CALIF_ESPALDARAZO = 40
DEVOLUCION_ESPALDARAZO = 0.5    # v4.7.0: al cierre solo se descuenta la mitad del aporte


def _texto_meta(pos_max: int) -> str:
    return "Ser campeón de liga" if pos_max <= 1 else f"Terminar entre los {pos_max} primeros"


def deuda_espaldarazo(estado: dict) -> int:
    """v4.6.0: lo que se debe a la directiva por el espaldarazo de esta temporada (se paga al cierre)."""
    obj = (_dc(estado).get('objetivo') or {})
    return int((obj.get('espaldarazo') or {}).get('deuda', 0) or 0)


def _copa_en_juego(estado: dict) -> Optional[dict]:
    """El objetivo internacional si todavía se puede pelear (None sin copa o ya eliminado)."""
    oc = definir_objetivo_copa(estado)
    if not oc:
        return None
    try:
        from alpha_football import competiciones as CP
        return oc if CP.sigue_vivo(estado, oc.get('tipo')) else None
    except Exception as e:
        logger.error(f"No se pudo saber si sigues en la copa: {e}")
        return None


def opciones_espaldarazo(estado: dict) -> list:
    """Los tres niveles. Cada paso sube la meta de liga un puesto; desde el puesto 1, los pasos que faltan suben la
    meta internacional una fase; si tampoco queda copa que subir, el aporte se devuelve completo ('sin_subir')."""
    obj = definir_objetivo(estado) or {}
    ref = int(obj.get('presupuesto_ref', 0) or 0)
    pos_max = max(1, int(obj.get('pos_max', 1)))
    oc = _copa_en_juego(estado)
    out = []
    for i, (pct, p) in enumerate(ESPALDARAZO):
        liga = min(p, pos_max - 1)
        ifase = _indice_fase_copa(oc['fase']) if oc else 0
        copa = min(p - liga, len(FASES_COPA) - 1 - ifase) if oc else 0
        fase = FASES_COPA[ifase + copa] if copa else None
        metas = ([_texto_meta(pos_max - liga)] if liga else []) + ([TEXTO_META_COPA[fase]] if fase else [])
        falta = p - liga - copa
        texto = " y ".join([metas[0]] + [m[0].lower() + m[1:] for m in metas[1:]]) if metas else "Misma meta"
        out.append({'nivel': i, 'pct': pct, 'puestos': p, 'monto': int(ref * pct), 'liga': liga, 'fase': fase,
                    'sin_subir': falta, 'texto': texto + (", y se devuelve completo" if falta else ""),
                    'disponible': ref > 0})       # en rojo el "aporte" te quitaría dinero
        if ECO.realista(estado):
            ECO.oferta(estado, out[-1])
    return out


def pedir_espaldarazo(estado: dict, nivel: int) -> tuple:
    """(ok, mensaje). Una vez por temporada, hasta la mitad de la liga, con calif ≥ 40."""
    obj = definir_objetivo(estado)
    liga, mi = estado.get('liga'), estado.get('mi_equipo')
    if not obj or liga is None or mi is None:
        return False, "No hay objetivo esta temporada."
    es_est = ECO.estricta(estado)
    if obj.get('espaldarazo'):
        return False, ("Ya pediste un préstamo del banco esta temporada." if es_est
                       else "Ya pediste un espaldarazo esta temporada.")
    if ECO.bloqueado(estado):
        return False, ("No puedes pedir otro préstamo del banco esta temporada por incumplir el anterior." if es_est
                       else "No puedes pedir otro espaldarazo esta temporada por incumplir el anterior.")
    from alpha_football import temporada as _T      # v0.4.13.0
    if _T.segunda_mitad(estado):
        return False, "Solo se puede pedir hasta la mitad de la temporada."
    if calif_dt(estado) < CALIF_ESPALDARAZO:
        return False, f"La directiva se niega: tu calificación ({calif_dt(estado)}) es muy baja."
    if int(obj.get('presupuesto_ref', 0) or 0) <= 0:
        return False, "Empezaste la temporada sin presupuesto: no hay sobre qué calcular el aporte."
    op = opciones_espaldarazo(estado)[int(nivel)]
    if not op['disponible']:
        return False, "Sin presupuesto no hay aporte."
    mi.balance = int(getattr(mi, 'balance', 0) or 0) + op['monto']
    obj['pos_max'] = int(obj['pos_max']) - op['liga']
    # v0.4.26.0: el espaldarazo también sube el límite de masa salarial, el mismo % que el presupuesto
    tope_antes = int(obj.get('tope_salarial', 0) or 0)
    tope_extra = int(tope_antes * op['pct'])
    obj['tope_salarial'] = tope_antes + tope_extra
    obj['tope_espaldarazo'] = tope_extra            # fuera del dict 'espaldarazo' (sus tests lo comparan entero)
    parte = 1.0 if op['sin_subir'] else DEVOLUCION_ESPALDARAZO      # v4.7.0: se devuelve la mitad
    obj['espaldarazo'] = {'pct': op['pct'], 'puestos': op['puestos'], 'deuda': int(op['monto'] * parte)}
    etiqueta_trato = "préstamo del banco" if es_est else "espaldarazo"
    if op['liga']:
        obj['texto'] = _texto_meta(obj['pos_max']) + f" ({etiqueta_trato})"
    if op['fase']:                 # la otra mitad se debe también si no se cumple la meta internacional
        oc = definir_objetivo_copa(estado)
        oc['fase'], oc['texto'] = op['fase'], TEXTO_META_COPA[op['fase']] + f" ({etiqueta_trato})"
        oc['recargo_espaldarazo'] = max(0, op['monto'] - obj['espaldarazo']['deuda'])
    devuelve = "todo el importe" if op['sin_subir'] else "la mitad de este importe"
    recargo = " Si no se alcanza la meta internacional, se devolverá completo." if (op['fase'] and not op['sin_subir']) else ""
    try:
        from alpha_football.finanzas import registrar
        registrar(estado, 'directiva', op['monto'],
                  concepto="Préstamo del banco" if es_est else "Espaldarazo financiero de la directiva")   # v0.4.27.0
    except Exception as e:
        logger.error(f"Error al registrar el espaldarazo: {e}")
    from alpha_football import correo as C
    if ECO.realista(estado):
        condiciones = ECO.firmar(estado, obj, op)
        asunto_trato = "Préstamo del banco aprobado" if es_est else "Espaldarazo financiero aprobado"
        inicio_trato = f"Préstamo del banco de ${op['monto'] / 1e6:.1f}M." if es_est else f"Aporte de ${op['monto'] / 1e6:.1f}M."
        C.enviar(estado, 'directiva', asunto_trato,
                 f"{inicio_trato} Meta: {op['texto']}. {condiciones} "
                 f"El tope salarial sube a ${obj['tope_salarial'] / 1e6:.1f}M.",
                 C.accion('objetivos_screen', "VER OBJETIVOS"))
        return True, f"Aprobado: +${op['monto'] / 1e6:.1f}M. {condiciones}"
    C.enviar(estado, 'directiva', "Espaldarazo financiero aprobado",
             f"La directiva aprueba un aporte de ${op['monto'] / 1_000_000:.1f}M. A cambio, el objetivo pasa "
             f"a ser: {op['texto'].split(', y se')[0]}. Le recordamos que {devuelve} "
             f"(${obj['espaldarazo']['deuda'] / 1_000_000:.1f}M) se descontará de las ganancias del club al cierre "
             f"de la temporada.{recargo} El tope de masa salarial sube un {int(op['pct'] * 100)}%, hasta "
             f"${obj['tope_salarial'] / 1_000_000:.1f}M.",
             C.accion('objetivos_screen', "VER OBJETIVOS"))
    return True, (f"Aprobado: +${op['monto'] / 1_000_000:.1f}M · nueva meta: {op['texto'].split(', y se')[0]} · tope "
                  f"salarial +{int(op['pct'] * 100)}% · al cierre se devuelve {'todo' if op['sin_subir'] else 'la mitad'}.")


def motivos_fallo(info: dict) -> list:
    """v0.4.17.0: una frase por objetivo PRINCIPAL fallado (liga y finanzas), para el veredicto."""
    out = []
    if info.get('resultado') == 'fallado':
        out.append(f"Terminaste {info.get('posicion', '?')}º; la meta era: {info.get('texto', '')}")
    out += [str(f)[:1].upper() + str(f)[1:] for f in info.get('fallos_financieros') or []]
    return out


def _lista(xs: list) -> str:
    """'a' / 'a y b' / 'a, b y c'."""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1] if xs else ""


def _fallos_evaluacion(info: dict) -> tuple:
    """(principales, secundarios) fallados, redactados para el correo. Principales: liga y finanzas."""
    principales, secundarios = [], []
    if info.get('resultado') == 'fallado':
        principales.append(f"el objetivo de liga (terminó {info.get('posicion', '?')}º; la meta era: "
                           f"{info.get('texto', '')})")
    ff = info.get('fallos_financieros') or []
    if ff:
        principales.append("las finanzas (" + "; ".join(str(f) for f in ff) + ")")
    cp = info.get('copa')
    if cp and cp.get('resultado') == 'fallado':
        secundarios.append(f"la copa ({cp.get('alcanzada', '?')}; la meta era: {cp.get('texto', '')})")
    nac = info.get('copa_nac')
    if nac and nac.get('resultado') == 'fallado':
        secundarios.append(f"la copa nacional ({nac.get('alcanzada', '?')}; la meta era: {nac.get('texto', '')})")
    for clave, nombre in (('marca', 'Marca'), ('juveniles', 'Juveniles'), ('ciudad', 'Ciudad deportiva')):
        ev = info.get(clave)
        if ev and ev.get('resultado') == 'fallado':
            secundarios.append(f"el objetivo de {nombre} ({ev.get('texto', '')})")
    return principales, secundarios


def texto_evaluacion(info: dict) -> str:
    """Cuerpo del correo de rendimiento. v0.4.17.0: un resumen que cambia según qué se cumplió."""
    principales, secundarios = _fallos_evaluacion(info)
    v = info.get('veredicto')
    if v == 'despido':
        partes = ["Lamentamos comunicarle que prescindimos de sus servicios: no cumplió con "
                  f"{_lista(principales) or 'los objetivos'}."]
    elif not principales and not secundarios:
        partes = ["Temporada sobresaliente: superó el objetivo de liga y cumplió con todo lo demás."
                  if info.get('resultado') == 'superado' else "Cumplió con todo lo que le pedimos esta temporada."]
    elif len(principales) == 1:
        # "todo menos X" solo si no falló nada más: con secundarios pendientes se contradecía
        inicio = "No cumplió" if secundarios else "Cumplió con todo menos"
        partes = [f"{inicio} con {principales[0]}, y eso es muy importante para nosotros."]
    elif principales:
        partes = [f"No cumplió con lo más importante: {_lista(principales)}."]
    else:
        inicio = "Superó el objetivo de liga" if info.get('resultado') == 'superado' else "Cumplió con lo importante"
        partes = [f"{inicio}. Nos quedó pendiente {_lista(secundarios)} (solo afecta su calificación)."]
    if principales and secundarios:
        partes.append(f"También quedó pendiente {_lista(secundarios)}.")
    if v == 'fin_contrato':
        partes.insert(0, "Su contrato ha finalizado y no continuará en el club.")
    if v == 'regano' and info.get('perdon') == 'credito':
        partes.append("No lo despedimos porque el título de la temporada pasada le dio un año de crédito, "
                      "que ya está gastado.")
    elif v == 'regano' and info.get('perdon') == 'confianza':
        partes.append("No lo despedimos porque todavía confiábamos en usted al cerrar la temporada.")
    elif v == 'regano' and info.get('perdon') == 'historia':
        partes.append("No lo despedimos porque las cuentas dan, y en este club eso pesa más que la tabla.")
    if v == 'regano':
        partes.append("Es su advertencia: si la próxima temporada vuelve a fallar un objetivo principal, "
                      "prescindiremos de sus servicios.")
    if info.get('sancion'):
        from alpha_football import sancion_liga as SL
        partes.append(SL.texto(info['sancion']))
    detalle = [f"Liga: {info.get('resultado', '?')}",
               "Finanzas: " + ("fallado" if info.get('fallos_financieros') else "cumplido")]
    if info.get('copa'):
        detalle.append(f"Copa: {info['copa'].get('resultado', '?')}")
    if info.get('copa_nac'):
        detalle.append(f"Copa nacional: {info['copa_nac'].get('resultado', '?')}")
    for clave, nombre in (('marca', 'Marca'), ('juveniles', 'Juveniles'), ('ciudad', 'Ciudad deportiva')):     # v4.7.0
        if info.get(clave):
            detalle.append(f"{nombre}: {info[clave].get('resultado', '?')}")
    partes.append("\n\n" + " · ".join(detalle) + ".")
    m = int(info.get('monto', 0) or 0)
    cifras = [f"{'Premio' if m >= 0 else 'Multa'} de la directiva: ${abs(m) / 1_000_000:.1f}M"]
    if info.get('deuda'):
        cifras.append(f"deuda del espaldarazo descontada: ${info['deuda'] / 1_000_000:.1f}M")
    cifras += [f"calificación de DT: {info.get('calif')}", f"confianza: {info.get('confianza')}"]
    if info.get('indemnizacion'):
        cifras.append(f"indemnización: ${info['indemnizacion'] / 1_000_000:.2f}M a tu patrimonio")
    partes.append("\n" + " · ".join(cifras) + ".")
    return " ".join(partes)
