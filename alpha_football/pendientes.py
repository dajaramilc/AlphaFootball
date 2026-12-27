# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Lo que pide atención (Inicio)
`listar(estado)` devuelve [{'texto', 'destino', 'malo'}] de lo más urgente a lo menos. `destino` es la pantalla (o
pestaña de la plantilla) que entiende `league_screen._abrir`. Sin pygame.
"""
from __future__ import annotations

import logging

from alpha_football.energia import texto_lesion
from alpha_football.sanciones import sancionado, sancionado_en_algo

logger = logging.getLogger(__name__)


def _item(texto: str, destino: str, malo: bool = False) -> dict:
    return {'texto': texto, 'destino': destino, 'malo': malo}


def _plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def _once(estado: dict, mi) -> list:
    """Lesionados y sancionados del once."""
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    jugadores = list(getattr(mi, 'jugadores', []) or [])
    salida = []
    for i in list(getattr(alin, 'titulares', []) or []):
        if not 0 <= i < len(jugadores):
            continue
        j = jugadores[i]
        if getattr(j, 'lesion_dias', 0) > 0:
            salida.append(_item(f"Lesión en el once ({texto_lesion(j.lesion_dias, corto=True)}): {j.apellido}",
                                'team_screen', True))
        elif sancionado_en_algo(j):
            cual = " y ".join(c for c in ('liga', 'copa') if sancionado(j, c))
            salida.append(_item(f"Sancionado en tu once ({cual}): {j.apellido}", 'team_screen', True))
    return salida


def _urgente(estado: dict) -> list:
    """Correo que no espera: una respuesta pendiente en el vestuario o algo sin leer del presidente."""
    from alpha_football import correo, eventos
    if eventos.pendiente(estado):
        return [_item("Correo urgente: alguien espera tu respuesta", 'notificaciones_screen', True)]
    if any(not m.get('leido') and m.get('remitente') in ('presidente', 'directiva') for m in correo.bandeja(estado)):
        return [_item("Correo urgente de la directiva sin leer", 'notificaciones_screen', True)]
    return []


def _ofertas(estado: dict) -> list:
    salida = []
    n = len(estado.get('ofertas_recibidas') or [])
    if n:
        salida.append(_item(f"{_plural(n, 'oferta', 'ofertas')} sin responder", 'ofertas_screen'))
    from alpha_football.tratos import por_ver
    r = por_ver(estado)
    if r:
        salida.append(_item(f"{_plural(r, 'club o jugador te respondió', 'respuestas a tus ofertas')}", 'mira_screen'))
    from alpha_football.entrenadores import ofertas_activas
    k = len(ofertas_activas(estado))
    if k:
        salida.append(_item(f"{_plural(k, 'club te quiere', 'clubes te quieren')} como DT", 'ofertas_dt_screen'))
    return salida


def _finanzas(estado: dict) -> list:
    aviso = estado.get('aviso_finanzas')
    return [_item(str(aviso)[:72], 'finanzas_screen', True)] if aviso else []


def _entrenamiento(estado: dict) -> list:
    from alpha_football.entrenamiento import aviso_sobrecarga, aviso_vispera
    if aviso_vispera(estado):
        return [_item("Fuerte antes del partido: piernas pesadas", 'entrenamiento', True)]
    return [_item("Entrenamiento con sobrecarga: afloja", 'entrenamiento', True)] if aviso_sobrecarga(estado) else []


def _contratos(estado: dict, mi) -> list:
    """Desde media temporada: antes, un año de contrato no es noticia."""
    liga = estado.get('liga')
    if liga is None or getattr(liga, 'jornada_actual', 1) <= getattr(liga, 'num_jornadas', 10) // 2:
        return []
    n = sum(1 for j in getattr(mi, 'jugadores', []) or [] if int(getattr(j, 'contrato_anios', 2) or 2) <= 1)
    return [_item(f"{_plural(n, 'contrato vence', 'contratos vencen')} a fin de temporada", 'contratos')] if n else []


def _correo(estado: dict) -> list:
    from alpha_football.correo import no_leidos
    k = no_leidos(estado)
    return [_item(f"{_plural(k, 'notificación', 'notificaciones')} sin leer", 'notificaciones_screen')] if k else []


def listar(estado: dict) -> list:
    mi = estado.get('mi_equipo')
    if mi is None:
        return []
    salida = []
    for nombre, fuente in (('el once', lambda: _once(estado, mi)), ('el correo urgente', lambda: _urgente(estado)),
                           ('las ofertas', lambda: _ofertas(estado)), ('las finanzas', lambda: _finanzas(estado)),
                           ('el entrenamiento', lambda: _entrenamiento(estado)),
                           ('los contratos', lambda: _contratos(estado, mi)), ('el correo', lambda: _correo(estado))):
        try:
            salida += fuente()
        except Exception as e:
            logger.error(f"Pendientes: no se pudo revisar {nombre}: {e}")
    return salida
