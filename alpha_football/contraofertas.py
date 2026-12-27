# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Contraofertas y "lo analizamos" (v3.5.0)
Ventas: cada oferta recibida tiene un tope oculto; contraofertar dentro del tope cierra la venta, hasta
+30% del tope queda "en análisis" (respuesta por correo a los 1-3 días, v0.4.26.0; antes en la jornada
siguiente; 50/50) y más arriba se retira. Compras: las ofertas del user entre el 85% y el 100% del mínimo del club se analizan igual
(negociacion.evaluar_compra) y se resuelven aquí.
"""
from __future__ import annotations

import logging
import random
from typing import Optional

logger = logging.getLogger(__name__)

TOPE_RANGO = (1.10, 1.35)
MARGEN_ANALISIS = 1.30
PROB_ACEPTA_ANALISIS = 0.5
RETENCION_CLUB = 0.25        # de cada venta el club se queda el 25%; el resto va al presupuesto
RETENCION_CANTERANO = 0.15   # formado en casa y con 2 temporadas o más en el primer equipo
RETENCION_RECIEN = 0.35      # comprado esta misma temporada


def retencion_venta(estado: dict, jugador) -> float:
    """Parte de la venta que se queda el club, según de dónde salió el jugador."""
    anios = int(estado.get('temporada', 1) or 1) - int(getattr(jugador, 'llegada', 0) or 0)
    club = getattr(estado.get('mi_equipo'), 'nombre', '')
    if club and getattr(jugador, 'canterano', '') == club:
        return RETENCION_CANTERANO if anios >= 2 or not jugador.llegada else RETENCION_CLUB
    return RETENCION_RECIEN if anios <= 0 else RETENCION_CLUB


def acreditar_venta(estado: dict, jugador, comprador, monto: int, asunto: Optional[str] = None,
                    remitente: str = 'directiva', extra: str = '') -> int:
    """v4.4.0: cobra una venta del user (menos lo que retiene el club) y avisa por correo. Retorna lo acreditado."""
    monto = int(monto or 0)
    retencion = retencion_venta(estado, jugador)
    neto = monto - int(monto * retencion)
    motivo = {RETENCION_CANTERANO: " por ser de la casa", RETENCION_RECIEN: " por venderlo recién comprado"}.get(retencion, "")
    mi = estado.get('mi_equipo')
    if mi is not None:
        mi.balance += neto
    from alpha_football import economia as ECO
    if ECO.estricta(estado):
        if mi is not None:
            ECO.registrar_salida(estado, mi, jugador, precio=monto)
        if comprador is not None and comprador is not mi:
            ECO.registrar_compra_ia(estado, comprador, jugador, precio=monto)
    # ya está vendido (venta aceptada, forzada o por cláusula): sus demás ofertas se caen
    estado['ofertas_recibidas'] = [o for o in (estado.get('ofertas_recibidas') or [])
                                   if o.get('jugador') is not jugador]
    try:
        from alpha_football.finanzas import registrar
        registrar(estado, 'ventas', neto,       # v0.4.27.0: concepto del historial de transacciones
                  concepto=f"Venta de {getattr(jugador, 'nombre_completo', 'un jugador')} a "
                           f"{getattr(comprador, 'nombre', 'otro club')}")
    except Exception as e:
        logger.error(f"acreditar_venta: no se pudo registrar el ingreso: {e}")
    try:    # con deuda de rescate: la mitad del neto va a la deuda y el resto a la bolsa de ventas
        from alpha_football import rescate as _RES
        from alpha_football.negociacion import dinero_exacto as _de
        abono, bolsa, saldada = _RES.aplicar_venta(estado, neto)
        if abono > 0:
            nota_res = (f"Se destinan {_de(abono)} al préstamo del presidente"
                        + (" (deuda saldada)." if saldada else f"; quedan {_de(bolsa)} disponibles para fichar."))
            extra = f"{extra} {nota_res}".strip() if extra else nota_res
    except Exception as e_res:
        logger.error(f"acreditar_venta: no se pudo abonar al rescate: {e_res}")
    try:
        from alpha_football import correo as C, tratos
        from alpha_football.negociacion import dinero_exacto
        nombre = getattr(jugador, 'nombre_completo', None) or f"{jugador.nombre} {jugador.apellido}"
        C.enviar(estado, remitente, asunto or f"Venta cerrada: {nombre}",
                 f"Le confirmamos la venta de {nombre} a {getattr(comprador, 'nombre', 'otro club')} por "
                 f"{dinero_exacto(monto)}. El club retiene el {round(retencion * 100)}%{motivo} y designamos "
                 f"{dinero_exacto(neto)} a su presupuesto de fichajes."
                 + (f" {extra}" if extra else ""),
                 tratos.enlace(nombre) if remitente == 'club' else C.accion('historial_pases_screen', "VER HISTORIAL"))
    except Exception as e:
        logger.error(f"acreditar_venta: no se pudo enviar el correo: {e}")
    return neto


def _jornada(estado: dict) -> int:
    return int(getattr(estado.get('liga'), 'jornada_actual', 1) or 1)


def asignar_tope(of: dict, rng: Optional[random.Random] = None) -> int:
    """v3.5.0: tope oculto del comprador (se fija una sola vez por oferta)."""
    if 'tope' not in of:
        from alpha_football.market import cifra_cerrada
        azar = rng or random.Random()
        monto = int(of.get('monto', 0) or 0)
        tope = int(monto * azar.uniform(*TOPE_RANGO))
        if not of.get('exterior'):
            tope = min(tope, max(monto, int(getattr(of.get('comprador'), 'balance', 0) or 0)))
        of['tope'] = max(monto, cifra_cerrada(tope, abajo=True))     # v0.4.18.0: cifra cerrada, sin bajar de la oferta
    return int(of['tope'])


def retirar(estado: dict, of: dict) -> None:
    estado['ofertas_recibidas'] = [o for o in (estado.get('ofertas_recibidas') or []) if o is not of]


def _firmar(estado: dict, jug, mi, comp, monto: int) -> None:
    """La animación del contrato (ui/firma_contrato). Si falla, la venta sigue igual."""
    try:
        from alpha_football.negociacion import dinero_exacto
        from alpha_football.ui import firma_contrato
        firma_contrato.anotar(estado, 'venta', jug, mi, comp, dinero_exacto(monto))
    except Exception as e:
        logger.error(f"No se pudo preparar la firma: {e}")


def vender(estado: dict, of: dict, asunto: Optional[str] = None, remitente: str = 'directiva') -> bool:
    """Cierra la venta de `of` (lógica que antes vivía en ofertas_screen._aceptar). True si vendió.
    `asunto`: título del correo de la venta (uno solo, con el detalle del 25% retenido)."""
    mi_equipo = estado.get('mi_equipo')
    jug = of.get('jugador'); comp = of.get('comprador'); monto = of.get('monto', 0)
    if not mi_equipo or not jug or not comp:
        return False
    if jug not in mi_equipo.jugadores:
        # v2.9.1: oferta vieja (ya vendido, venta forzada o se fue libre): no cobrar ni duplicar.
        logger.warning(f"Oferta descartada: {getattr(jug, 'nombre_completo', '?')} ya no está en tu plantilla.")
        return False
    if getattr(jug, 'prestamo', None):   # a préstamo: no se toca
        logger.warning(f"Oferta descartada: {getattr(jug, 'nombre_completo', '?')} está a préstamo.")
        return False
    from alpha_football.mercado_ia import _ultimo_portero
    if _ultimo_portero(mi_equipo, jug):
        logger.warning(f"Oferta descartada: {jug.nombre_completo} es el último portero de tu plantilla.")
        return False
    from alpha_football import traspasos_pendientes as TP
    if TP.pendiente_de(estado, jug) is not None:
        logger.warning(f"{jug.nombre_completo} ya está vendido: se va cuando abra el mercado.")
        return False
    from alpha_football.market import traspasado_en_ventana
    if traspasado_en_ventana(estado, jug):
        logger.warning(f"Oferta descartada: {jug.nombre_completo} ya fue traspasado en esta ventana.")
        return False
    estado['ofertas_recibidas'] = [o for o in (estado.get('ofertas_recibidas') or [])
                                   if o.get('jugador') is not jug]
    from alpha_football import dia_final as DF      # v0.4.14.0: el último día, una venta cuesta 2 horas
    if not TP.puede_concretar(estado, DF.HORAS_VENTA, jug):
        # mercado cerrado: la plata llega ya, el jugador se va cuando se abra la ventana
        try:
            aviso = TP.diferir_venta(estado, jug, comp, monto)
            acreditar_venta(estado, jug, comp, monto, asunto, remitente, extra=aviso)
            comp.balance = max(0, int(getattr(comp, 'balance', 0) or 0) - int(monto))
            estado.setdefault('transfer_log', []).append(
                f"Venta acordada: {jug.nombre_completo} -> {comp.nombre} por ${monto:,} (se va en la ventana)")
            _firmar(estado, jug, mi_equipo, comp, monto)
            return True
        except Exception as e_dif:
            logger.error(f"No se pudo dejar la venta pendiente: {e_dif}")
            return False
    try:
        from alpha_football.finanzas import quitar_de_plantilla
        quitar_de_plantilla(mi_equipo, jug)     # v2.9.0: reindexa la alineación
        from alpha_football.models import ajustar_goles_por_liga
        ajustar_goles_por_liga(jug, estado, mi_equipo, comp)
        acreditar_venta(estado, jug, comp, monto, asunto, remitente)     # v4.4.0: 25% para el club + correo
        comp.jugadores.append(jug)
        from alpha_football.mercado_ia import instalar_en_liga
        from alpha_football.voluntad import liga_de
        instalar_en_liga(jug, *liga_de(estado, comp))
        try:
            comp.balance = max(0, comp.balance - monto)
        except Exception:
            pass
        try:  # v2.7.0: historial propio de pases
            from alpha_football.negociacion import registrar_pase
            registrar_pase(estado, jug, mi_equipo.nombre, comp.nombre, monto, True)
        except Exception as e_hist:
            logger.error(f"No se pudo registrar la venta: {e_hist}")
        jug.transferible = jug.pide_salir = False     # v3.1.0 (después del pase: la hinchada juzga la venta sabiendo si pedía salir)
        try:  # v4.4.0: se borra la escalada de salida
            from alpha_football.salidas import limpiar as _limpiar_salida
            _limpiar_salida(jug)
        except Exception as e_lim:
            logger.error(f"No se pudo limpiar la salida: {e_lim}")
        # v0.8.2: solo generar suplente si la plantilla cae por debajo de 15.
        try:
            from alpha_football.finanzas import completar_plantilla
            completar_plantilla(mi_equipo, *liga_de(estado, mi_equipo))          # v2.9.1: con portero y contrato
            estado.setdefault('transfer_log', []).append(
                f"Venta: {jug.nombre_completo} -> {comp.nombre} por ${monto:,}")
        except Exception as e_rep:
            logger.error(f"No se pudo generar reemplazo: {e_rep}")
        _firmar(estado, jug, mi_equipo, comp, monto)
        return True
    except Exception as e:
        logger.error(f"Error al aceptar oferta: {e}")
        return False


def contraofertar(estado: dict, of: dict, pedido: int, rng: Optional[random.Random] = None) -> tuple:
    """v3.5.0: ('aceptada'|'analizando'|'rechazada'|'invalida', mensaje)."""
    from alpha_football.negociacion import dinero_exacto
    pedido = int(pedido or 0)
    comp = getattr(of.get('comprador'), 'nombre', 'El club')
    if of.get('contra'):
        return 'invalida', "Ya contraofertaste por esta oferta."
    if pedido <= int(of.get('monto', 0) or 0):
        return 'invalida', "La contraoferta tiene que superar la oferta."
    from alpha_football import rebajas as _REB
    techo_caja = _REB.techo_contraoferta(of)
    if techo_caja is not None and pedido > techo_caja:
        from alpha_football.data.charla_mercado import frase
        return 'invalida', f"{comp}: «{frase(estado, 'tu_caja_roja')}» No paga más de {dinero_exacto(techo_caja)}."
    tope = asignar_tope(of, rng)
    if techo_caja is not None:
        tope = techo_caja            # el tope que te acaba de decir se respeta
    if pedido <= tope:
        of['monto'] = pedido
        if not vender(estado, of):      # ya no está o no se puede vender: nada de "acepta" sin venta
            retirar(estado, of)
            return 'rechazada', f"{comp} retira la oferta: esa venta ya no se puede cerrar."
        return 'aceptada', f"{comp} acepta {dinero_exacto(pedido)}."
    if pedido <= int(tope * MARGEN_ANALISIS):
        from alpha_football import dia_final as DF      # v0.4.14.0: el último día responde a las 3 horas
        ok, hora = DF.analisis(estado)
        if not ok:
            retirar(estado, of)
            return 'rechazada', f"{comp}: no hay tiempo para analizarlo hoy y retira la oferta."
        of['contra'] = {'pedido': pedido, 'estado': 'analizando', 'jornada': _jornada(estado)}
        dias = DF.fijar_respuesta(estado, of['contra'], hora)      # v0.4.26.0: responde a los 1-3 días
        return 'analizando', f"{comp}: \"Lo analizamos\". {DF.texto_respuesta(hora, dias=dias)}"
    retirar(estado, of)
    return 'rechazada', f"{comp} considera excesivo {dinero_exacto(pedido)} y retira la oferta."


def _resolver_ventas(estado: dict, azar: random.Random) -> None:
    from alpha_football import correo as C
    from alpha_football import dia_final as DF      # v0.4.14.0: vence por jornada (como siempre) o por hora
    from alpha_football.negociacion import dinero_exacto
    mi = estado.get('mi_equipo')
    for of in list(estado.get('ofertas_recibidas') or []):
        c = of.get('contra') or {}
        if c.get('estado') != 'analizando' or not DF.vencido(estado, c):
            continue
        jug, comp = of.get('jugador'), of.get('comprador')
        if mi is None or jug not in mi.jugadores:
            retirar(estado, of)          # v3.5.0: ya no está → se descarta en silencio
            continue
        nombre = getattr(jug, 'nombre_completo', '?')
        if azar.random() < PROB_ACEPTA_ANALISIS:
            of['monto'] = int(c['pedido'])
            # un solo correo: el de la venta, con el asunto de la contraoferta aceptada
            if not vender(estado, of, f"{comp.nombre} acepta tu contraoferta por {nombre}", remitente='club'):
                retirar(estado, of)      # no quedarse "analizando" para siempre
        else:
            retirar(estado, of)
            from alpha_football import tratos
            tratos.anotar(estado, jug, 'venta', comp.nombre, 'caido', f"No quiso pagar {dinero_exacto(c['pedido'])} y se retiró.", {'monto': int(of.get('monto', 0) or 0)})
            C.enviar(estado, 'club', f"{comp.nombre} se retira",
                     f"Tras estudiar su contraoferta, le comunicamos que no pagaremos {dinero_exacto(c['pedido'])} "
                     f"por {nombre}. Damos por retirada nuestra oferta.", tratos.enlace(nombre), firma=f"La Directiva de {comp.nombre}")


def _resolver_compras(estado: dict, azar: random.Random) -> None:
    from alpha_football import correo as C
    from alpha_football import dia_final as DF      # v0.4.14.0
    from alpha_football.negociacion import dinero_exacto, minimo_club, buscar_en_club
    from alpha_football import tratos
    dc = estado.setdefault('datos_carrera', {})
    pend = dc.setdefault('analisis_compras', [])
    for a in list(pend):
        if not DF.vencido(estado, a):
            continue
        pend.remove(a)
        club, j = buscar_en_club(estado, a['club_id'], a['jugador_id'])
        if club is None or j is None:
            continue
        if a.get('hora_resp') is None and a.get('abierta', False) and not tratos._abierta(estado):      # hecha con la ventana abierta, que ya cerró
            tratos.responder(estado, 'club', a, "Se cerró la ventana antes de que respondieran.", caido=True)
            C.enviar(estado, 'club', f"{club.nombre} no alcanzó a responder",
                     f"Se cerró la ventana de pases y su oferta por {j.nombre_completo} queda sin efecto.",
                     tratos.enlace(j.nombre_completo), firma=f"La Directiva de {club.nombre}")
            continue
        if azar.random() < PROB_ACEPTA_ANALISIS:
            tratos.responder(estado, 'club', a, f"Aceptamos {dinero_exacto(a['monto'])}. Ahora convence al jugador.", acepta=True)
            C.enviar(estado, 'club', f"{club.nombre} acepta tu oferta",
                     f"Aceptamos su oferta de {dinero_exacto(a['monto'])} por {j.nombre_completo}. Puede negociar "
                     "el contrato con el jugador mientras la ventana de pases siga abierta.",
                     tratos.enlace(j.nombre_completo, "SEGUIR NEGOCIANDO"),
                     firma=f"La Directiva de {club.nombre}")
        else:
            tratos.responder(estado, 'club', a, f"Por {dinero_exacto(a['monto'])} no sale. Estudiaríamos {dinero_exacto(minimo_club(j, club))}.")
            C.enviar(estado, 'club', f"{club.nombre} rechaza tu oferta",
                     f"Lamentamos comunicarle que no venderemos a {j.nombre_completo} por "
                     f"{dinero_exacto(a['monto'])}. Estudiaríamos una oferta de {dinero_exacto(minimo_club(j, club))}.",
                     tratos.enlace(j.nombre_completo, "SEGUIR NEGOCIANDO"),
                     firma=f"La Directiva de {club.nombre}")


def _ubicar_contrato(estado: dict, a: dict) -> tuple:
    """(jugador, club, motivo_si_no_se_puede) de un contrato en análisis."""
    from alpha_football.negociacion import buscar_en_club
    mi = estado.get('mi_equipo')
    if a['modo'] == 'renovar':
        j = next((x for x in getattr(mi, 'jugadores', []) or [] if str(x.id) == str(a['jugador_id'])), None)
        return j, None, None if j is not None else "Ya no está en tu plantilla."
    if int(a.get('temporada', -1)) != int(estado.get('temporada', 1) or 1):
        return None, None, "El acuerdo era de otra temporada."
    from alpha_football.market import ventana_mercado_abierta
    liga = estado.get('liga')
    if liga is None or not ventana_mercado_abierta(liga.jornada_actual, liga.num_jornadas, estado=estado):
        return None, None, "La ventana de fichajes se cerró."
    if a.get('club_id') is None:
        if estado.get('free_agents_clave') is None:     # partida recién cargada: la bolsa aún no tiene el relleno
            from alpha_football.negociacion import asegurar_agentes_libres
            asegurar_agentes_libres(estado)
        j = next((x for x in estado.get('free_agents_list') or []
                  if str(x.id) == str(a['jugador_id']) and x.nombre_completo == a['jugador']), None)
        return j, None, None if j is not None else "Firmó con otro club."
    club, j = buscar_en_club(estado, a['club_id'], a['jugador_id'])
    return j, club, None if j is not None else "Ya no está en ese club."


def _resolver_contratos(estado: dict, azar: random.Random) -> None:
    """v4.4.0: respuesta del jugador a un contrato "en análisis" (fichaje o renovación)."""
    from alpha_football import correo as C
    from alpha_football import negociacion as N
    from alpha_football import dia_final as DF      # v0.4.14.0
    from alpha_football import tratos
    dc = estado.setdefault('datos_carrera', {})
    pend = dc.setdefault('analisis_contratos', [])
    temporada = int(estado.get('temporada', 1) or 1)
    for a in list(pend):
        if not DF.vencido(estado, a):
            continue
        pend.remove(a)
        nombre, renueva = a.get('jugador', '?'), a['modo'] == 'renovar'
        j, club, motivo = _ubicar_contrato(estado, a)
        if j is None:
            tratos.responder(estado, 'jugador', a, motivo or "No se pudo cerrar el contrato.", caido=True)
            C.enviar(estado, 'jugador', f"{nombre}: contrato sin efecto", motivo or "No se pudo cerrar el contrato.", tratos.enlace(nombre))
            continue
        if azar.random() >= PROB_ACEPTA_ANALISIS:
            pedido = N.salario_pedido(j, a['modo'], a['clausula_mult'], estado=estado, club=club)
            tratos.responder(estado, 'jugador', a, f"Por {N.dinero_exacto(a['salario'])} al año no firmo. Lo justo son {N.dinero_exacto(pedido)}.")
            C.enviar(estado, 'jugador', f"{nombre} no acepta tu propuesta",
                     f"Míster, lo pensé bien y por {N.dinero_exacto(a['salario'])} al año no firmo. Creo que "
                     f"lo justo son {N.dinero_exacto(pedido)}. Si lo mejoran, hablamos.",
                     tratos.enlace(nombre, "SEGUIR NEGOCIANDO"),
                     jugador=j if renueva else None)
            continue
        if renueva:
            from alpha_football import economia as ECO
            if ECO.estricta(estado):
                ok_r, mot_r = ECO.puede_renovar(estado, j, a['salario'], a['anios'])
                if not ok_r:
                    tratos.responder(estado, 'jugador', a, mot_r)
                    C.enviar(estado, 'jugador', f"{nombre} aceptó renovar, pero no se pudo cerrar", mot_r, tratos.enlace(nombre))
                    continue
            N.renovar(estado, j, a['salario'], a['anios'], a['clausula_mult'])
            C.enviar(estado, 'jugador', f"{nombre} acepta renovar",
                     f"Míster, acepto: firmo por {a['anios']} años y {N.dinero_exacto(a['salario'])} al año. "
                     "Gracias por la confianza, voy a devolverla en la cancha.",
                     tratos.enlace(nombre), jugador=j)
            continue
        ok, msg = N.completar_fichaje(estado, j, club, a['monto'], a['salario'], a['anios'], a['clausula_mult'])
        if not ok:   # si ficha, fichar() ya manda el correo de llegada
            tratos.responder(estado, 'jugador', a, msg)
            C.enviar(estado, 'jugador', f"{nombre} aceptó, pero no se pudo cerrar", msg, tratos.enlace(nombre))


def resolver_analisis(estado: dict, rng: Optional[random.Random] = None) -> None:
    """Hook de cada jornada de liga del user."""
    azar = rng or random.Random()
    for paso in (_resolver_ventas, _resolver_compras, _resolver_contratos):
        try:
            paso(estado, azar)
        except Exception as e:
            logger.error(f"resolver_analisis ({paso.__name__}): {e}", exc_info=True)
    from alpha_football import tratos
    tratos.repasar(estado)
