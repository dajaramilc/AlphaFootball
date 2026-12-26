# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — El que está en rojo vende barato (usuario e IA).
Parte 2:
- Usuario en rojo o con deuda de rescate: todas las ofertas entrantes bajan
  (80 % / 70 % / 60 % en rojo; 90 % con deuda y caja positiva; mitad de recorte
  para suplentes baratos < 15 % del valor del jugador más caro). Contraoferta
  topada a ese techo («Sabemos cómo está tu caja»).
- Clubes de la IA en apuros (caja < 0 o margen < 0 en mercado_ia.cuentas):
  ponen 1 a 3 figuras/salarios altos con 15 a 30 % de rebaja, con días de
  ventaja para el usuario, noticias de economía y meta de 6 a 25 rebajados por
  ventana con al menos uno de media 78+.
Lógica pura (sin pygame). Compatible con partidas viejas.
"""
from __future__ import annotations

import logging
import random
from datetime import date, timedelta
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Constantes de rebajas del usuario
FACTORES_ROJO = (0.80, 0.70, 0.60)     # 1.ª, 2.ª y 3.ª+ jornada en rojo
FACTOR_CON_DEUDA = 0.90                # caja positiva pero con deuda de rescate
UMBRAL_SUPLENTE_BARATO = 0.15          # < 15 % del valor del jugador más caro de tu plantilla
MARGEN_TECHO_CONTRA = 1.05             # margen mínimo sobre oferta rebajada antes de chocar con el techo

# Constantes de clubes de la IA en apuros
REBAJA_MIN_PCT = 15
REBAJA_MAX_PCT = 30
MIN_REBAJADOS_MUNDO = 6
OBJETIVO_MIN_REBAJADOS = 12            # margen holgado dentro de 6..25 para cubrir compras de la IA
MAX_REBAJADOS_MUNDO = 25
MEDIA_MIN_DESTACADO = 78
DIAS_VENTAJA_USER = 7                  # ventaja para el usuario, igual que remates (DIAS_REMATE)
MAX_NOTICIAS_SUELTAS_JORNADA = 2

TITULARES_CLUB_SUELTO = (
    "{nombre} debe salir para cuadrar las cuentas de {club}",
    "{club} pone en oferta a {nombre} por apuros en la caja",
    "Urgencia en {club}: rebaja de {pct} % por {nombre}",
    "{club} busca hacer caja y baja el precio de {nombre}",
    "Oportunidad de mercado: {club} descuenta a {nombre}",
    "{nombre}, en liquidación en {club} para equilibrar cuentas",
)

CUERPOS_CLUB_SUELTO = (
    "{club} necesita aliviar sus finanzas y bajó el precio de {nombre_b} ({puesto} {ovr}) un {pct} %. "
    "Pasa de {antes} a {ahora}, disponible {hasta}.",
    "Con números apretados en tesorería, {club} acepta escuchar ofertas rebajadas por {nombre_b} ({puesto} {ovr}): "
    "de {antes} bajó a {ahora} ({pct} % menos) {hasta}.",
    "La directiva de {club} quiere cuadrar caja cuanto antes y puso a {nombre_b} ({puesto} {ovr}) en oferta: "
    "{ahora} frente a los {antes} habituales (−{pct} %), {hasta}.",
    "En {club} urgen ingresos y abrieron la puerta a {nombre_b} ({puesto} {ovr}) con un descuento del {pct} %. "
    "El pase cae de {antes} a {ahora}, vigente {hasta}.",
)


def _dinero(v: int) -> str:
    v = int(v or 0)
    if v >= 999_500:
        return f"${v / 1_000_000:.1f}M"
    return f"${v / 1000:.0f}K" if v else "$0"


def _valor_jugador(j: Any) -> int:
    try:
        from alpha_football.market import calcular_valor
        return int(getattr(j, 'valor', 0) or 0) or int(calcular_valor(j))
    except Exception as error:
        logger.debug(f"rebajas: no se pudo calcular valor de {getattr(j, 'nombre_completo', '?')}: {error}")
        return int(getattr(j, 'valor', 0) or 0)


# ════════════════════════════════════════════════════════════ PARTE 2A: OFERTAS AL USUARIO

def factor_oferta_user(estado: Optional[dict], jugador: Any) -> tuple[float, str]:
    """(factor 0..1, motivo) para ofertas nuevas por un jugador del usuario.
    1.0 y '' si la caja está bien y no hay deuda de rescate."""
    try:
        if not isinstance(estado, dict):
            return 1.0, ""
        if estado.get('torneo_libre') or estado.get('reto_partido'):
            return 1.0, ""
        mi = estado.get('mi_equipo')
        if mi is None:
            return 1.0, ""
        from alpha_football import rescate as R
        saldo = int(getattr(mi, 'balance', 0) or 0)
        dc = estado.get('datos_carrera') or {}
        if saldo < 0:
            n_rojo = int(dc.get('jornadas_en_rojo', 0) or 0)
            if R.ultimatum_activo(estado) or n_rojo >= 3:
                base, motivo = FACTORES_ROJO[2], "Caja en rojo (3+ jornadas)"
            elif n_rojo == 2:
                base, motivo = FACTORES_ROJO[1], "Caja en rojo (2.ª jornada)"
            else:
                base, motivo = FACTORES_ROJO[0], "Caja en rojo (1.ª jornada)"
        elif R.tiene_deuda(estado):
            base, motivo = FACTOR_CON_DEUDA, "Deuda del rescate"
        else:
            return 1.0, ""

        # Suplentes baratos (< 15 % del jugador más caro de tu plantilla): el recorte es la mitad
        jugadores = list(getattr(mi, 'jugadores', []) or [])
        max_val = max((_valor_jugador(x) for x in jugadores), default=0)
        val_j = _valor_jugador(jugador) if jugador is not None else 0
        if max_val > 0 and val_j < max_val * UMBRAL_SUPLENTE_BARATO:
            recorte = (1.0 - base) / 2.0
            return round(1.0 - recorte, 4), f"{motivo} (suplente barato)"
        return base, motivo
    except Exception as error:
        logger.error(f"rebajas: error calculando factor_oferta_user: {error}")
        return 1.0, ""


def aplicar_oferta_user(estado: Optional[dict], oferta: Optional[dict]) -> Optional[dict]:
    """Aplica la rebaja por caja en rojo / deuda de rescate a una oferta recién llegada.
    No modifica ofertas ya creadas antes de entrar en rojo."""
    if not isinstance(oferta, dict) or oferta.get('prestamo') or 'monto_normal' in oferta:
        return oferta
    try:
        jug = oferta.get('jugador')
        factor, motivo = factor_oferta_user(estado, jug)
        if factor >= 1.0:
            return oferta
        from alpha_football.market import cifra_cerrada
        normal = int(oferta.get('monto', 0) or 0)
        if normal <= 0:
            return oferta
        nuevo = min(normal, max(50_000, int(cifra_cerrada(normal * factor))))
        # El techo de contraoferta queda por debajo del precio normal y cerca de la oferta rebajada
        techo = int(cifra_cerrada(int(nuevo * MARGEN_TECHO_CONTRA), abajo=True))
        if normal > nuevo:
            techo = min(normal - 1, max(nuevo, techo))
        else:
            techo = nuevo
        oferta['monto_normal'] = normal
        oferta['monto'] = nuevo
        oferta['rebaja_caja_pct'] = max(1, int(round((1.0 - factor) * 100)))
        oferta['rebaja_caja_motivo'] = motivo
        oferta['factor_caja'] = factor
        oferta['techo_caja'] = techo
        return oferta
    except Exception as error:
        logger.error(f"rebajas: error aplicando descuento a oferta del usuario: {error}")
        return oferta


def techo_contraoferta(of: dict) -> Optional[int]:
    """Techo máximo que el comprador aceptará si la oferta se generó con caja en rojo o rescate (None si normal)."""
    try:
        if not isinstance(of, dict) or not of.get('rebaja_caja_pct'):
            return None
        if of.get('techo_caja') is not None:
            return int(of['techo_caja'])
        monto = int(of.get('monto', 0) or 0)
        normal = int(of.get('monto_normal', monto) or monto)
        techo = int(monto * MARGEN_TECHO_CONTRA)
        return min(normal - 1, max(monto, techo)) if normal > monto else monto
    except Exception as error:
        logger.error(f"rebajas: error leyendo techo_contraoferta: {error}")
        return None


# ════════════════════════════════════════════════════════════ PARTE 2B: CLUBES IA EN APUROS

def _clave_cache(estado: dict) -> tuple:
    liga = estado.get('liga')
    cal = (estado.get('datos_carrera') or {}).get('calendario')
    dia = cal.get('dia') if isinstance(cal, dict) else None
    return (
        int(estado.get('temporada', 1) or 1),
        int(getattr(liga, 'jornada_actual', 1) or 1),
        str(dia or ''),
    )


def en_apuros(estado: dict, eq: Any, tipo: str, div: int) -> bool:
    """True si el club de la IA tiene caja negativa o margen negativo en mercado_ia.cuentas().
    Usa caché por jornada en estado['_cache_en_apuros'] para no recorrer el mundo en cada cuadro."""
    try:
        if not isinstance(estado, dict) or eq is None:
            return False
        if eq is estado.get('mi_equipo'):
            return False
        clave_j = _clave_cache(estado)
        cache = estado.get('_cache_en_apuros')
        if not isinstance(cache, tuple) or cache[0] != clave_j:
            cache = (clave_j, {})
            estado['_cache_en_apuros'] = cache
        mapa = cache[1]
        bal = int(getattr(eq, 'balance', 0) or 0)
        firma = (id(eq), bal, len(getattr(eq, 'jugadores', []) or []))
        if firma in mapa:
            return mapa[firma]
        if bal < 0:
            res = True
        else:
            from alpha_football.mercado_ia import cuentas
            _ing, _gasto, margen = cuentas(estado, eq, tipo, int(div or 1))
            res = margen < 0
        mapa[firma] = res
        return res
    except Exception as error:
        logger.error(f"rebajas: error en en_apuros({getattr(eq, 'nombre', '?')}): {error}")
        return False


def limpiar_jugador(jugador: Any) -> None:
    """Borra la rebaja y el motivo del jugador."""
    try:
        if jugador is not None:
            jugador.rebaja_pct = 0
            jugador.rebaja_motivo = ""
    except Exception as error:
        logger.debug(f"rebajas: no se pudo limpiar rebaja de jugador: {error}")


def limpiar_todo(estado: dict) -> int:
    """Quita todas las rebajas activas en los clubes de la partida (al cerrar la ventana)."""
    limpiados = 0
    try:
        from alpha_football.finanzas import _todos_los_equipos
        for eq in _todos_los_equipos(estado):
            for j in getattr(eq, 'jugadores', []) or []:
                if int(getattr(j, 'rebaja_pct', 0) or 0) > 0 or getattr(j, 'rebaja_motivo', ''):
                    limpiar_jugador(j)
                    limpiados += 1
        dc = estado.get('datos_carrera')
        if isinstance(dc, dict) and isinstance(dc.get('rebajas'), dict):
            dc['rebajas']['items'] = []
            dc['rebajas']['ventana_cerrada'] = True
    except Exception as error:
        logger.error(f"rebajas: error limpiando rebajas al cerrar ventana: {error}")
    return limpiados


def precio_sin_rebaja(jugador: Any) -> int:
    """Precio normal del jugador sin rebaja por club en apuros ni remate."""
    try:
        from alpha_football.market import precio_compra, factor_contrato
        return int(int(precio_compra(jugador)) * factor_contrato(jugador))
    except Exception as error:
        logger.debug(f"rebajas: fallback precio_sin_rebaja: {error}")
        return _valor_jugador(jugador)


def precio_con_rebaja(jugador: Any, base: Optional[int] = None) -> int:
    """Aplica el porcentaje de rebaja del jugador sobre su precio normal (redondeado con cifra_cerrada)."""
    try:
        normal = precio_sin_rebaja(jugador) if base is None else int(base)
        pct = int(getattr(jugador, 'rebaja_pct', 0) or 0)
        if pct <= 0:
            return normal
        from alpha_football.market import cifra_cerrada
        return max(50_000, int(cifra_cerrada(normal * (100 - min(50, pct)) / 100.0)))
    except Exception as error:
        logger.debug(f"rebajas: fallback precio_con_rebaja: {error}")
        return int(base or _valor_jugador(jugador))


def info_rebaja(jugador: Any) -> Optional[dict]:
    """Devuelve {'antes', 'ahora', 'pct', 'motivo', 'es_remate'} si el jugador está en oferta (rebaja o remate)."""
    try:
        if jugador is None:
            return None
        from alpha_football.negociacion import precio_fichaje
        if getattr(jugador, 'remate', False):
            antes = precio_sin_rebaja(jugador)
            ahora = precio_fichaje(jugador)
            pct = max(1, int(round((1.0 - ahora / max(1, antes)) * 100)))
            return {
                'antes': antes,
                'ahora': ahora,
                'pct': pct,
                'motivo': "Club en quiebra (remate)",
                'es_remate': True,
            }
        pct = int(getattr(jugador, 'rebaja_pct', 0) or 0)
        if pct > 0:
            antes = precio_sin_rebaja(jugador)
            ahora = precio_fichaje(jugador)
            motivo = str(getattr(jugador, 'rebaja_motivo', '') or "Club en apuros financieros")
            return {
                'antes': antes,
                'ahora': ahora,
                'pct': pct,
                'motivo': motivo,
                'es_remate': False,
            }
        return None
    except Exception as error:
        logger.error(f"rebajas: error en info_rebaja: {error}")
        return None


def _ventana_actual_y_cierre(estado: dict) -> tuple[Optional[str], Optional[date], Optional[date]]:
    """(clave_ventana, fecha_hoy, fecha_cierre) si el mercado está abierto; (None, hoy, None) si está cerrado."""
    try:
        from alpha_football import temporada as T
        from alpha_football.market import ventana_mercado_abierta
        liga = estado.get('liga')
        if liga is None:
            return None, None, None
        hoy = T.fecha(estado)
        abierta = ventana_mercado_abierta(
            int(getattr(liga, 'jornada_actual', 1) or 1),
            int(getattr(liga, 'num_jornadas', 22) or 22),
            estado=estado,
        )
        if not abierta:
            return None, hoy, None
        nombre_v = T.ventana_actual(estado)
        temporada = int(estado.get('temporada', 1) or 1)
        if nombre_v:
            cierre = T.ventanas(estado)[nombre_v][1]
            return f"{temporada}-{nombre_v}", hoy, cierre
        # Partidas sin reloj donde market.ventana_mercado_abierta usa jornadas
        mitad = int(getattr(liga, 'num_jornadas', 22) or 22) // 2
        nombre_v = 'inicio' if int(getattr(liga, 'jornada_actual', 1) or 1) <= mitad else 'invierno'
        return f"{temporada}-{nombre_v}", hoy, hoy + timedelta(days=14)
    except Exception as error:
        logger.error(f"rebajas: no se pudo determinar la ventana actual: {error}")
        return None, None, None


def _pct_segun_gravedad(balance: int, margen: int, ingresos: int, es_apuro: bool) -> int:
    """Devuelve porcentaje entero entre 15 y 30 según qué tan mal esté el club."""
    if not es_apuro:
        return REBAJA_MIN_PCT
    ing = max(1, int(ingresos or 1))
    ratio_rojo = max(0.0, -int(balance)) / ing
    ratio_margen = max(0.0, -int(margen)) / ing
    severidad = min(1.0, ratio_rojo * 1.4 + ratio_margen * 0.9)
    pct = int(round(REBAJA_MIN_PCT + severidad * (REBAJA_MAX_PCT - REBAJA_MIN_PCT)))
    return max(REBAJA_MIN_PCT, min(REBAJA_MAX_PCT, pct))


def _motivo_club(balance: int, margen: int, es_apuro: bool) -> str:
    if balance < 0:
        return "Club en rojo: necesita vender"
    if es_apuro and margen < 0:
        return "Necesita bajar masa salarial"
    return "Necesita cuadrar las cuentas"


def _elegibles_club(estado: dict, eq: Any, ya_puestos: int = 0) -> list:
    """Jugadores vendibles del club en apuros, ordenados por sueldo y valor (nunca último portero ni prestados)."""
    from alpha_football.mercado_ia import PLANTILLA_MIN_IA, _ultimo_portero
    from alpha_football.market import traspasado_en_ventana
    jugadores = list(getattr(eq, 'jugadores', []) or [])
    if len(jugadores) - ya_puestos <= PLANTILLA_MIN_IA:
        return []
    cands = []
    for j in jugadores:
        if getattr(j, 'prestamo', None) or getattr(j, 'remate', False):
            continue
        if int(getattr(j, 'rebaja_pct', 0) or 0) > 0:
            continue
        if traspasado_en_ventana(estado, j):
            continue
        if _ultimo_portero(eq, j):
            continue
        cands.append(j)
    # Mejor pagados o más valiosos del club
    cands.sort(key=lambda x: (int(getattr(x, 'salario', 0) or 0), _valor_jugador(x), int(getattr(x, 'overall', 0) or 0)), reverse=True)
    return cands


def _contar_en_oferta(estado: dict) -> list:
    """[(jugador, club, tipo, div)] de todos los jugadores de la IA con rebaja_pct > 0."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    mi = estado.get('mi_equipo')
    out = []
    for liga, tipo, div in ligas_de_la_partida(estado):
        for eq in liga.equipos:
            if eq is mi:
                continue
            for j in getattr(eq, 'jugadores', []) or []:
                if int(getattr(j, 'rebaja_pct', 0) or 0) > 0:
                    out.append((j, eq, tipo, div))
    return out


def en_ventaja_usuario(estado: dict, jugador: Any) -> bool:
    """True si todavía corren los días de ventaja para el usuario antes de que la IA pueda comprar al rebajado."""
    try:
        if int(getattr(jugador, 'rebaja_pct', 0) or 0) <= 0:
            return False
        reg = (estado.get('datos_carrera') or {}).get('rebajas')
        if not isinstance(reg, dict):
            return False
        vence = reg.get('vence_ventaja')
        if not vence:
            return False
        from alpha_football.correo import _hoy_iso
        hoy = _hoy_iso(estado)
        if not hoy:
            return False
        return str(hoy) <= str(vence)
    except Exception as error:
        logger.debug(f"rebajas: error en en_ventaja_usuario: {error}")
        return False


def _texto_hasta(cierre: Optional[date]) -> str:
    if cierre is None:
        return "mientras siga abierta la ventana"
    try:
        from alpha_football.calendario import texto_fecha
        return f"hasta el {texto_fecha(cierre, False)}"
    except Exception:
        return f"hasta el {cierre.isoformat()}"


def _publicar_apertura(estado: dict, items: list, cierre: Optional[date]) -> None:
    """Publica la noticia «Rebajas del mercado» con los mejores 5 en oferta al abrir la ventana."""
    if not items:
        return
    try:
        from alpha_football import correo as C, noticias
        from alpha_football.posiciones import puesto_de
        top = sorted(items, key=lambda it: (-int(it[0].overall), -it[2]))[:5]
        hasta = _texto_hasta(cierre)
        lineas = []
        jugadores = []
        equipos = []
        for j, eq, pct, _motivo, antes, ahora in top:
            jugadores.append(j)
            if eq not in equipos:
                equipos.append(eq)
            lineas.append(
                f"{noticias.negrita(j.nombre_completo)} ({puesto_de(j)} {j.overall}, {eq.nombre}): "
                f"baja de {_dinero(antes)} a {_dinero(ahora)} (−{pct} %)"
            )
        cuerpo = (
            f"Varios clubes arrancan la ventana con urgencia por hacer caja. "
            f"Estos son los cinco jugadores más destacados en oferta ({hasta}):\n\n"
            + "\n\n".join(lineas)
        )
        noticias.publicar(
            estado, 'economia',
            "Rebajas del mercado",
            cuerpo,
            importancia=4,
            equipos=equipos[:3],
            jugadores=jugadores,
            accion=C.accion('buscador_screen', "VER EN OFERTA", solo_ofertas=True),
        )
    except Exception as error:
        logger.error(f"rebajas: no se pudo publicar la noticia de apertura: {error}")


def _publicar_clubes_sueltos(estado: dict, items: list, cierre: Optional[date], rng: random.Random) -> int:
    """Publica hasta 2 noticias por jornada de clubes sueltos con precio rebajado, anterior y hasta cuándo."""
    if not items:
        return 0
    try:
        from alpha_football import correo as C, noticias
        from alpha_football.posiciones import puesto_de
        from alpha_football.salidas import _clave_jornada
        dc = estado.setdefault('datos_carrera', {})
        reg = dc.setdefault('rebajas', {})
        ahora_j = list(_clave_jornada(estado))
        cont = reg.get('noticiados_jornada')
        if not isinstance(cont, dict) or cont.get('clave') != ahora_j:
            cont = reg['noticiados_jornada'] = {'clave': ahora_j, 'n': 0}
        cupo = max(0, MAX_NOTICIAS_SUELTAS_JORNADA - int(cont.get('n', 0) or 0))
        if cupo <= 0:
            return 0
        ya = set(reg.get('anunciados') or [])
        cands = [it for it in items if it[0].nombre_completo not in ya]
        cands.sort(key=lambda it: (-int(it[0].overall), -it[2]))
        hasta = _texto_hasta(cierre)
        publicadas = 0
        clubes_vistos = set()
        for j, eq, pct, _motivo, antes, ahora in cands:
            if publicadas >= cupo:
                break
            if eq.nombre in clubes_vistos:
                continue
            clubes_vistos.add(eq.nombre)
            tpl_tit = rng.choice(TITULARES_CLUB_SUELTO)
            tpl_cue = rng.choice(CUERPOS_CLUB_SUELTO)
            tit = noticias.titular(
                tpl_tit.format(nombre=j.nombre_completo, club=eq.nombre, pct=pct),
                f"{j.nombre_completo} sale rebajado de {eq.nombre}",
                f"Rebaja en {eq.nombre}",
            )
            cuerpo = tpl_cue.format(
                club=eq.nombre,
                nombre_b=noticias.negrita(j.nombre_completo),
                puesto=puesto_de(j),
                ovr=j.overall,
                pct=pct,
                antes=_dinero(antes),
                ahora=_dinero(ahora),
                hasta=hasta,
            )
            noticias.publicar(
                estado, 'economia', tit, cuerpo,
                importancia=4 if j.overall >= 80 else 3,
                equipos=[eq],
                jugadores=[j],
                accion=C.accion('buscador_screen', "VER EN OFERTA", solo_ofertas=True),
            )
            ya.add(j.nombre_completo)
            publicadas += 1
        reg['anunciados'] = list(ya)[-80:]
        cont['n'] = int(cont.get('n', 0) or 0) + publicadas
        return publicadas
    except Exception as error:
        logger.error(f"rebajas: no se pudieron publicar noticias sueltas: {error}")
        return 0


def _refrescar_recuperados(estado: dict) -> None:
    """Quita la rebaja de jugadores cuyos clubes ya salieron de apuros (sin borrar los de relleno de ventana)."""
    from alpha_football.mercado_ia import ligas_de_la_partida
    dc = estado.get('datos_carrera') or {}
    reg = dc.get('rebajas') if isinstance(dc.get('rebajas'), dict) else {}
    relleno_clubes = set(reg.get('clubes_relleno') or [])
    mi = estado.get('mi_equipo')
    for liga, tipo, div in ligas_de_la_partida(estado):
        for eq in liga.equipos:
            if eq is mi:
                continue
            if eq.nombre in relleno_clubes:
                continue
            if any(int(getattr(j, 'rebaja_pct', 0) or 0) > 0 for j in eq.jugadores):
                if not en_apuros(estado, eq, tipo, div):
                    for j in eq.jugadores:
                        limpiar_jugador(j)


def actualizar_mercado(estado: dict, rng: Optional[random.Random] = None, forzar: bool = False) -> list:
    """Mantiene las rebajas de clubes en apuros durante la ventana abierta (6 a 25 jugadores y >=1 con media 78+).
    Al cerrar la ventana borra todas las rebajas. Devuelve [(jugador, club, pct, motivo, antes, ahora)]."""
    try:
        if not isinstance(estado, dict) or estado.get('torneo_libre') or estado.get('reto_partido'):
            return []
        clave_v, hoy, cierre = _ventana_actual_y_cierre(estado)
        if clave_v is None:
            limpiar_todo(estado)
            return []
        from alpha_football.mercado_ia import ligas_de_la_partida, cuentas, PLANTILLA_MIN_IA
        dc = estado.setdefault('datos_carrera', {})
        reg = dc.get('rebajas')
        if not isinstance(reg, dict):
            reg = dc['rebajas'] = {}

        azar = rng or random.Random(f"rebajas-{clave_v}-{estado.get('temporada', 1)}")

        # Si ya se armó esta ventana, solo limpia clubes recuperados y devuelve lo activo
        if not forzar and reg.get('ventana') == clave_v and not reg.get('ventana_cerrada'):
            _refrescar_recuperados(estado)
            activos = _contar_en_oferta(estado)
            if len(activos) >= MIN_REBAJADOS_MUNDO and any(j.overall >= MEDIA_MIN_DESTACADO for j, _e, _t, _d in activos):
                items = [
                    (j, eq, int(j.rebaja_pct), str(j.rebaja_motivo), precio_sin_rebaja(j), precio_con_rebaja(j))
                    for j, eq, _t, _d in activos
                ]
                _publicar_clubes_sueltos(estado, items, cierre, azar)
                return items

        # Ventana nueva (o faltan ofertas para cumplir piso): evaluar clubes del mundo
        limpiar_todo(estado)
        mi = estado.get('mi_equipo')
        apuros_reales = []
        resto_clubes = []
        for liga, tipo, div in ligas_de_la_partida(estado):
            for eq in liga.equipos:
                if eq is mi or len(getattr(eq, 'jugadores', []) or []) <= PLANTILLA_MIN_IA:
                    continue
                ing, gasto, margen = cuentas(estado, eq, tipo, div)
                bal = int(getattr(eq, 'balance', 0) or 0)
                apuro = bal < 0 or margen < 0
                ratio = (margen + min(0, bal)) / max(1, ing)
                entrada = (ratio, eq, tipo, div, ing, gasto, margen, bal, apuro)
                if apuro:
                    apuros_reales.append(entrada)
                else:
                    resto_clubes.append(entrada)

        apuros_reales.sort(key=lambda x: x[0])
        resto_clubes.sort(key=lambda x: x[0])

        seleccionados = []      # [(j, eq, pct, motivo, antes, ahora, es_relleno)]
        clubes_relleno = []

        def _tomar_de_club(entrada, max_jugs: int, es_relleno: bool) -> None:
            _ratio, eq, _t, _d, ing, _g, margen, bal, apuro = entrada
            cands = _elegibles_club(estado, eq)
            if not cands:
                return
            cupo_plantilla = max(0, len(eq.jugadores) - PLANTILLA_MIN_IA)
            cuantos = min(max_jugs, cupo_plantilla, len(cands), MAX_REBAJADOS_MUNDO - len(seleccionados))
            if cuantos <= 0:
                return
            pct = _pct_segun_gravedad(bal, margen, ing, apuro)
            motivo = _motivo_club(bal, margen, apuro)
            for j in cands[:cuantos]:
                antes = precio_sin_rebaja(j)
                j.rebaja_pct = pct
                j.rebaja_motivo = motivo
                ahora = precio_con_rebaja(j, antes)
                seleccionados.append((j, eq, pct, motivo, antes, ahora, es_relleno))
            if es_relleno and eq.nombre not in clubes_relleno:
                clubes_relleno.append(eq.nombre)

        # 1. Clubes realmente en apuros (1 a 3 jugadores según gravedad)
        for entrada in apuros_reales:
            if len(seleccionados) >= MAX_REBAJADOS_MUNDO:
                break
            _ratio, _eq, _t, _d, ing, _g, margen, bal, _ap = entrada
            # Más apurado -> hasta 3 jugadores; moderado -> 1 o 2
            n_poner = 3 if (bal < 0 or margen < -int(ing * 0.25)) else azar.randint(1, 2)
            _tomar_de_club(entrada, n_poner, es_relleno=False)

        # 2. Si salieron menos del objetivo, sumar clubes con peor margen hasta llegar (sin tocar la economía)
        for entrada in resto_clubes:
            if len(seleccionados) >= OBJETIVO_MIN_REBAJADOS:
                break
            _tomar_de_club(entrada, 2 if len(seleccionados) + 2 <= OBJETIVO_MIN_REBAJADOS else 1, es_relleno=True)

        # 3. Garantizar al menos un jugador de media >= 78 en oferta
        if not any(int(it[0].overall) >= MEDIA_MIN_DESTACADO for it in seleccionados):
            for entrada in apuros_reales + resto_clubes:
                _ratio, eq, _t, _d, ing, _g, margen, bal, apuro = entrada
                cands = [j for j in _elegibles_club(estado, eq) if int(j.overall) >= MEDIA_MIN_DESTACADO]
                if not cands:
                    continue
                j = cands[0]
                pct = _pct_segun_gravedad(bal, margen, ing, apuro)
                motivo = _motivo_club(bal, margen, apuro)
                antes = precio_sin_rebaja(j)
                j.rebaja_pct = pct
                j.rebaja_motivo = motivo
                ahora = precio_con_rebaja(j, antes)
                if len(seleccionados) >= MAX_REBAJADOS_MUNDO:
                    peor = min(seleccionados, key=lambda it: (int(it[0].overall), -it[2]))
                    limpiar_jugador(peor[0])
                    seleccionados.remove(peor)
                seleccionados.append((j, eq, pct, motivo, antes, ahora, not apuro))
                if not apuro and eq.nombre not in clubes_relleno:
                    clubes_relleno.append(eq.nombre)
                break

        vence_ventaja = (hoy + timedelta(days=DIAS_VENTAJA_USER)).isoformat() if hoy else None
        es_apertura_nueva = reg.get('noticia_apertura') != clave_v
        reg.update({
            'ventana': clave_v,
            'ventana_cerrada': False,
            'inicio': hoy.isoformat() if hoy else None,
            'vence_ventaja': vence_ventaja,
            'cierre': cierre.isoformat() if cierre else None,
            'clubes_relleno': clubes_relleno,
            'anunciados': [] if es_apertura_nueva else list(reg.get('anunciados') or []),
            'items': [
                {'club': eq.nombre, 'jugador_id': j.id, 'jugador': j.nombre_completo,
                 'pct': pct, 'motivo': motivo, 'antes': antes, 'ahora': ahora}
                for j, eq, pct, motivo, antes, ahora, _r in seleccionados
            ],
        })

        items_pub = [(j, eq, pct, motivo, antes, ahora) for j, eq, pct, motivo, antes, ahora, _r in seleccionados]
        if es_apertura_nueva and items_pub:
            reg['noticia_apertura'] = clave_v
            _publicar_apertura(estado, items_pub, cierre)
        _publicar_clubes_sueltos(estado, items_pub, cierre, azar)
        logger.info(f"Rebajas del mercado ({clave_v}): {len(items_pub)} jugadores en oferta.")
        return items_pub
    except Exception as error:
        logger.error(f"rebajas: error en actualizar_mercado: {error}", exc_info=True)
        return []
