# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Lo que comparten Resumen, Objetivos, Contratos, Patrocinios y Movimientos
Las cinco pestañas, las cifras cortas, «cuánto puedo gastar», el veredicto («¿me van a echar?») y qué hacer ahora.
Aquí no cambia ninguna regla: solo se leen las de directiva.py y finanzas.py.
"""
from __future__ import annotations

import logging
from typing import Optional

import pygame

from alpha_football import directiva as D
from alpha_football import finanzas as F
from alpha_football.ui import manga as M

logger = logging.getLogger(__name__)

PESTANAS = (('resumen', "RESUMEN"), ('objetivos', "OBJETIVOS"), ('contratos', "CONTRATOS"),
            ('patrocinios', "PATROCINIOS"), ('movimientos', "MOVIMIENTOS"))


def dinero(v) -> str:
    """La cifra corta de todas las pantallas de plata: $12.4M, $850K, $0, −$3.0M."""
    v = int(v or 0)
    signo, v = "−" if v < 0 else "", abs(v)
    if v >= 999_500:
        return f"{signo}${v / 1_000_000:.1f}M"
    return f"{signo}${v / 1000:.0f}K" if v else "$0"


def rects_pestanas() -> dict:
    return {c: pygame.Rect(20 + i * 154, 60, 148, 36) for i, (c, _t) in enumerate(PESTANAS)}


def dibujar_pestanas(screen, actual: str, mouse_pos) -> None:
    rs = rects_pestanas()
    M.pestanas(screen, [(c, t, rs[c]) for c, t in PESTANAS], actual, mouse_pos, px=17, grupo='finanzas')


def abrir(estado: dict, clave: str) -> str:
    """La pantalla de una pestaña (o de un botón «arréglalo»), con lo que esa pantalla espera."""
    for k in ('historial_trans_abierto', 'historial_trans_scroll', 'espaldarazo_abierto', 'espaldarazo_sel',
              'espaldarazo_msg', 'patro_msg', 'patro_confirma', 'objetivos_reglas_abierto'):
        estado.pop(k, None)
    if clave == 'movimientos':
        estado['historial_trans_abierto'], estado['historial_trans_scroll'] = True, 0
        return 'finanzas_screen'
    if clave in ('contratos', 'plantilla'):
        if clave == 'contratos':
            if 'contratos_scroll' not in estado:     # la primera vez: el que antes se queda sin contrato
                estado['plantilla_sel'] = None
            estado['contratos_finanzas'] = True
        else:
            estado.pop('contratos_finanzas', None)
        estado['plantilla_tab'] = 'contratos' if clave == 'contratos' else 'jugadores'
        return 'plantilla_screen'
    if clave == 'equipo':
        estado['team_contexto'] = 'carrera'
        return 'team_screen'
    return {'resumen': 'finanzas_screen', 'objetivos': 'objetivos_screen', 'patrocinios': 'patrocinios_screen',
            'buscador': 'buscador_screen', 'cantera': 'cantera_screen', 'copa': 'copa_screen',
            'copa_nac': 'copa_nacional_screen'}[clave]


def evento_pestana(ev, actual: str) -> Optional[str]:
    """La pestaña que pide este evento (clic, Tab o Mayús+Tab); None si no pide otra. LB/RB llegan como clic."""
    claves = [c for c, _t in PESTANAS]
    if ev.type == pygame.KEYDOWN and ev.key == pygame.K_TAB:
        paso = -1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1
        return claves[(claves.index(actual) + paso) % len(claves)]
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        return next((c for c, r in rects_pestanas().items() if c != actual and r.collidepoint(ev.pos)), None)
    return None


def puesto(liga, mi) -> int:
    orden = sorted(liga.equipos, key=lambda e: (e.puntos, e.gf - e.gc, e.gf), reverse=True)
    return next((i + 1 for i, e in enumerate(orden) if e is mi or e.id == mi.id), len(orden))


def cuentas(estado: dict) -> dict:
    """Las cifras de hoy. `gastable` es lo que se puede gastar sin romper el saldo mínimo (ni hoy ni al cierre),
    y 0 si ya no hay hueco de sueldos, la caja está en rojo o la liga sancionó al club."""
    mi, liga = estado['mi_equipo'], estado['liga']
    obj = D.definir_objetivo(estado) or {}
    saldo, masa = int(mi.balance), F.masa_salarial(mi, estado)
    tope, minimo = int(obj.get('tope_salarial', 0) or 0), int(obj.get('saldo_minimo', 0) or 0)
    deuda = D.deuda_espaldarazo(estado)
    n = max(1, int(getattr(liga, 'num_jornadas', 10) or 10))
    mios = [p for p in getattr(liga, 'calendario', []) or [] if mi.id in (p.local_id, p.visitante_id)]
    jugados = sum(1 for p in mios if p.jugado)
    restantes = max(0, n - jugados)
    locales = sum(1 for p in mios if not p.jugado and p.local_id == mi.id) if mios else restantes // 2
    base = F.base_ingresos(mi, getattr(liga, 'tipo', ''), getattr(liga, 'division', 1) or 1)
    try:
        from alpha_football import patrocinios as P
        patro = P.cobro_jornada(estado)
        libres = sum(1 for esp, _w in P.ESPACIOS if not P.datos(estado)['contratos'].get(esp))
    except Exception as e:
        logger.error(f"No se pudieron leer los patrocinios: {e}")
        patro, libres = int(base * F.PATROCINIO_FRAC / n), 0
    # las mismas cuentas que finanzas.procesar_jornada, suponiendo empates en casa
    taquilla = int(base * F.TAQUILLA_FRAC / max(1, n / 2)) * locales
    camisetas = F.ingreso_anual_camisetas(estado) // n
    mantenimiento = 0
    try:
        from alpha_football import ciudad
        taquilla = int(taquilla * ciudad.factor(estado, 'taquilla'))
        patro = int(patro * ciudad.factor(estado, 'patrocinio'))
        mantenimiento = ciudad.mantenimiento_anual(estado)
    except Exception as e:
        logger.error(f"No se pudo contar la ciudad deportiva: {e}")
    proyeccion = saldo + (patro + camisetas - masa // n - mantenimiento // n) * restantes + taquilla - deuda
    sancion = None
    try:
        from alpha_football import sancion_liga as SL
        sancion = SL.activa(estado)
    except Exception as e:
        logger.error(f"No se pudo leer la sanción de la liga: {e}")
    libre = tope - masa if tope else 0
    gastable = max(0, min(saldo - minimo, proyeccion - minimo))
    if sancion:
        motivo = "La liga te prohíbe fichar esta temporada."
    elif saldo < 0:
        motivo = "Estás en rojo: primero vende."
    elif tope and libre <= 0:
        motivo = "No te cabe ni un sueldo más."
    elif not gastable:
        motivo = "Gastar ahora te deja bajo el saldo mínimo."
    else:
        motivo = "Sin bajar del saldo mínimo."
    if sancion or saldo < 0 or (tope and libre <= 0):
        gastable = 0
    jugadores = getattr(mi, 'jugadores', []) or []
    return {'obj': obj, 'saldo': saldo, 'masa': masa, 'tope': tope, 'libre': libre, 'minimo': minimo, 'deuda': deuda,
            'jugados': jugados, 'restantes': restantes, 'puesto': puesto(liga, mi), 'meta': int(obj.get('pos_max', 99)),
            'proyeccion': proyeccion, 'gastable': gastable, 'motivo': motivo, 'sancion': sancion,
            'vencen': sum(1 for j in jugadores if int(getattr(j, 'contrato_anios', 2) or 0) <= 1
                          and not getattr(j, 'prestamo', None)),
            'patro_libres': libres, 'mantenimiento': mantenimiento, 'en_rojo': int((estado.get('datos_carrera') or {}).get('jornadas_en_rojo', 0) or 0)}


def veredicto(estado: dict, c: dict) -> tuple:
    """(nivel 'bien'|'ojo'|'peligro', titular, por qué): qué pasaría si la temporada cerrara hoy."""
    ped = D.pedido_activo(estado)
    if ped and ped.get('tipo') == 'ultimatum':
        quedan = max(0, int(ped.get('hasta', 0)) - c['jugados'])
        sumados = int(estado['mi_equipo'].puntos) - int(ped.get('puntos_ini', 0))
        return ('peligro', "Peligro: tienes un ultimátum.",
                f"Llevas {sumados} de {ped.get('puntos')} puntos y quedan {quedan} partidos. Si no llegas, te echan.")
    jugado = c['jugados'] > 0
    causas = []
    if jugado and c['puesto'] > c['meta']:
        causas.append(f"vas {c['puesto']}º y piden {c['meta']}º")
    if c['tope'] and c['masa'] > c['tope']:
        causas.append(f"te pasas del tope en {dinero(c['masa'] - c['tope'])}")
    if c['saldo'] - c['deuda'] < c['minimo']:
        causas.append(f"te faltan {dinero(c['minimo'] - c['saldo'] + c['deuda'])} para el saldo mínimo")
    if not causas:
        if not jugado:
            return 'bien', "Aún no rueda el balón: nada que temer.", "Las finanzas están en regla. La liga, por ver."
        return 'bien', "Vas cumpliendo: hoy tu puesto está a salvo.", "Liga y finanzas, como las pide la directiva."
    dc = estado.get('datos_carrera') or {}
    previo = bool(dc.get('advertencia_dt'))
    # el mismo criterio que directiva.evaluar_temporada
    echan = previo or (jugado and D.es_catastrofico(estado, c['puesto'], c['meta']))
    if echan and not (jugado and D._desciende(estado, c['puesto'])):
        credito = dc.get('credito_titulo') == int(estado.get('temporada', 1) or 1)
        if credito or (not previo and D.confianza(estado) >= D.CONFIANZA_PERDON):
            echan = False
    porque = D._lista(causas)
    porque = porque[:1].upper() + porque[1:] + "."
    if echan:
        return 'peligro', "Peligro: si cierra hoy, te echan.", porque
    return 'ojo', "Cuidado: hoy te ganarías una advertencia.", porque


def alertas(estado: dict, c: dict) -> list:
    """[(qué pasa, texto del botón, adónde)] de lo más urgente a lo menos. Siempre hay al menos una línea."""
    out = []
    if c['saldo'] < 0:
        out.append((f"En rojo: {c['en_rojo']} de {F.JORNADAS_ROJO_VENTA} jornadas. Al llegar, venden a tu mejor jugador.",
                    "VENDER", 'contratos'))
    if c['sancion']:
        out.append(("La liga te sancionó: nada de fichajes, libres ni préstamos.", "", ''))
    if c['tope'] and c['masa'] > c['tope']:
        out.append((f"Te pasas del tope salarial en {dinero(c['masa'] - c['tope'])}.", "VER CONTRATOS", 'contratos'))
    if c['saldo'] >= 0 and c['proyeccion'] < c['minimo']:
        out.append((f"Cerrarías {dinero(c['minimo'] - c['proyeccion'])} por debajo del saldo mínimo.", "VENDER",
                    'contratos'))
    if c['vencen']:
        n = c['vencen']
        out.append((f"{n} {'jugador se va' if n == 1 else 'jugadores se van'} gratis al acabar la temporada.",
                    "RENOVAR", 'contratos'))
    if c['patro_libres']:
        n = c['patro_libres']
        out.append((f"{n} {'espacio' if n == 1 else 'espacios'} sin patrocinador: plata que no entra.",
                    "PATROCINIOS", 'patrocinios'))
    if not out:
        out.append(("Nada urgente. Disfruta, que dura poco.", "FICHAR" if c['gastable'] else "",
                    'buscador' if c['gastable'] else ''))
    return out
