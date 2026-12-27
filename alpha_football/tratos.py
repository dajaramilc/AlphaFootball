# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Tratos: lo que tienes hablado con otros clubes y jugadores.

Cada negociación en la que ya propusiste algo queda en datos_carrera['tratos'] con su conversación, su cifra y el paso en que va; volver a
entrar por cualquier pantalla la sigue (negociacion.iniciar_negociacion). Un trato está 'tuyo' (te toca), en 'espera' (lo están pensando),
'cerrado' o 'caido'. La pantalla que los junta es ui/mira_screen.
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)

MEMORIA = ('monto', 'salario', 'anios', 'clausula_mult', 'meses', 'pct', 'contra_club', '_saludo', '_ofertas', '_sueldos')
VIVOS = ('tuyo', 'espera')
MAX_VIEJOS = 40                      # cerrados y caídos que se recuerdan
ANALISIS = {'club': 'analisis_compras', 'jugador': 'analisis_contratos', 'prestamo': 'analisis_prestamos'}


def _dc(estado: dict) -> dict:
    return estado.setdefault('datos_carrera', {})


def _todos(estado: dict) -> list:
    return _dc(estado).setdefault('tratos', [])


def _temporada(estado: dict) -> int:
    return int(estado.get('temporada', 1) or 1)


def _abierta(estado: dict) -> bool:
    from alpha_football.market import ventana_mercado_abierta
    liga = estado.get('liga')
    return liga is not None and bool(ventana_mercado_abierta(liga.jornada_actual, liga.num_jornadas, estado=estado))


def _es(t: dict, modo: str, nombre: str, jid=None) -> bool:
    return t['modo'] == modo and t['jugador'] == nombre and (jid is None or t.get('jugador_id') is None or str(t['jugador_id']) == str(jid))


def vivo(estado: dict, jugador, modo: Optional[str] = None) -> Optional[dict]:
    """El trato que sigue en pie con ese jugador (de ese modo, o de cualquiera)."""
    mio = getattr(estado.get('mi_equipo'), 'nombre', '')
    for t in reversed((estado.get('datos_carrera') or {}).get('tratos') or []):
        if t['estado'] in VIVOS and t.get('mio') == mio and t['temporada'] == _temporada(estado) \
                and _es(t, modo or t['modo'], jugador.nombre_completo, jugador.id):
            return t
    return None


def _nuevo(estado: dict, modo: str, nombre: str, jid, club_id, club: str) -> dict:
    from alpha_football.correo import _hoy_iso
    lista = _todos(estado)
    lista[:] = [t for t in lista if not _es(t, modo, nombre, jid) or t['estado'] == 'cerrado']
    t = {'modo': modo, 'jugador_id': jid, 'jugador': nombre, 'club_id': club_id, 'club': club, 'temporada': _temporada(estado),
         'fecha': _hoy_iso(estado), 'mio': getattr(estado.get('mi_equipo'), 'nombre', ''), 'etapa': 'club', 'estado': 'tuyo', 'nota': '',
         'nuevo': False, 'abierta': _abierta(estado), 'memo': {}, 'charla': []}
    lista.append(t)
    return t


# ════════════════════════════════════════════════════════════ de la pantalla de negociación al trato, y de vuelta
def guardar(estado: dict, neg: dict) -> None:
    """Anota cómo va `neg`. Sin una propuesta tuya no hay trato que recordar."""
    try:
        charla = neg.get('charla') or []
        if not any(q == 'tu' for q, _t, _m in charla):
            return
        j, club, etapa, color = neg['jugador'], neg.get('club'), neg['etapa'], (neg.get('msg') or ('', ''))[1]
        nota, como = '', 'tuyo'
        if etapa == 'hecho':
            if not neg.get('acuerdo_club', True):
                etapa, como = 'club', 'espera'
            elif not neg.get('acuerdo_jugador', True) and color == 'azul':
                etapa, como = 'jugador', 'espera'
            elif color == 'rojo':
                etapa, como, nota = 'jugador', 'caido', str(neg['msg'][0])
            else:
                return                                   # se firmó: ya lo anotó cerrar()
        elif color == 'rojo':
            nota = str(neg['msg'][0])
        t = vivo(estado, j, neg['modo'])
        if t is None:
            if como == 'caido' and any(_es(x, neg['modo'], j.nombre_completo, j.id) and x['estado'] == 'caido' for x in _todos(estado)):
                return
            t = _nuevo(estado, neg['modo'], j.nombre_completo, j.id, getattr(club, 'id', None), getattr(club, 'nombre', '') or '')
        if como == 'tuyo' and pendiente(estado, dict(t, etapa=etapa)):
            como = 'espera'                              # entraste a mirar: siguen pensando lo de antes
        t.update(etapa=etapa, estado=como, nota=nota, nuevo=False, memo={k: neg[k] for k in MEMORIA if k in neg},
                 charla=[[q, str(x), bool(m)] for q, x, m in charla if q != 'aviso'])
    except Exception as e:
        logger.error(f"No se pudo anotar el trato: {e}", exc_info=True)


def retomar(estado: dict, neg: dict) -> bool:
    """Si ya hablabas con él, `neg` sigue donde quedó. True si retomó algo."""
    try:
        repasar(estado)
        j, club = neg['jugador'], neg.get('club')
        t = vivo(estado, j, neg['modo'])
        if t is None or str(t.get('club_id')) != str(getattr(club, 'id', None)):
            return False
        neg.update(t['memo'])
        neg['etapa'] = t['etapa']
        neg['charla'] = [tuple(x) for x in t['charla']]
        t['nuevo'] = False
        if t['estado'] == 'espera':
            quien = "El jugador" if t['etapa'] == 'jugador' else "El club"
            neg['charla'].append(('aviso', f"{quien} lo está pensando: responde {texto_espera(pendiente(estado, t))}. Si quieres, mejora la propuesta.", False))
        return True
    except Exception as e:
        logger.error(f"No se pudo retomar el trato: {e}", exc_info=True)
        return False


# ════════════════════════════════════════════════════════════ lo que están pensando
def _lista_analisis(t: dict) -> str:
    return ANALISIS['prestamo' if t['modo'] == 'prestamo' else t['etapa']]


def pendiente(estado: dict, t: dict) -> Optional[dict]:
    """El «lo analizamos» de ese trato."""
    for a in _dc(estado).get(_lista_analisis(t)) or []:
        if a.get('jugador') == t['jugador'] and a.get('modo', t['modo']) == t['modo'] and \
                str(a.get('jugador_id', t['jugador_id'])) == str(t['jugador_id']):
            return a
    return None


def olvidar_analisis(estado: dict, jugador, *claves) -> None:
    """Ya no hace falta que respondan: se cerró, se mejoró o te retiraste."""
    dc = _dc(estado)
    for k in claves or tuple(ANALISIS):
        if dc.get(ANALISIS[k]):
            # en el sitio: quien resuelve los análisis está recorriendo esta misma lista
            dc[ANALISIS[k]][:] = [a for a in dc[ANALISIS[k]] if a.get('jugador') != jugador.nombre_completo
                                  or str(a.get('jugador_id', jugador.id)) != str(jugador.id)]


def texto_espera(a: Optional[dict]) -> str:
    """'el 3 de agosto', 'en pocas horas' o 'en la próxima jornada'."""
    a = a or {}
    try:
        if a.get('hora_resp') is not None:
            return "en pocas horas"
        if a.get('fecha_resp'):
            from datetime import date
            from alpha_football import calendario as CAL
            return f"el {CAL.texto_fecha(date.fromisoformat(str(a['fecha_resp'])), False)}"
    except Exception as e:
        logger.error(f"No se pudo leer cuándo responden: {e}")
    return "en la próxima jornada"


def _de_analisis(estado: dict, clave: str, a: dict) -> dict:
    """El trato de un análisis (si es de una partida vieja, se arma con lo que hay)."""
    modo = {'club': 'fichaje', 'jugador': a.get('modo', 'fichaje'), 'prestamo': 'prestamo'}[clave]
    for t in reversed(_todos(estado)):
        if t['estado'] in VIVOS and _es(t, modo, a.get('jugador', ''), a.get('jugador_id')):
            return t
    club_id, club, jid = a.get('club_id'), a.get('club') or '', a.get('jugador_id')
    if clave == 'prestamo':
        from alpha_football import prestamos as PR
        dueno = PR._club(estado, club)
        club_id = getattr(dueno, 'id', None)
        if jid is None:
            jid = next((j.id for j in getattr(dueno, 'jugadores', None) or [] if j.nombre_completo == a.get('jugador')), None)
    elif club_id is not None and not club:
        from alpha_football.negociacion import buscar_en_club
        club = getattr(buscar_en_club(estado, club_id, a.get('jugador_id'))[0], 'nombre', '')
    t = _nuevo(estado, modo, a.get('jugador', '?'), jid, club_id, club)
    t.update(etapa='jugador' if clave == 'jugador' else 'club', estado='espera', memo={k: a[k] for k in MEMORIA if a.get(k) is not None})
    return t


def enlace(jugador: str, texto: str = "VER EN LA MIRA") -> dict:
    """El botón de un correo de negociación: abre En la mira con el trato de ese jugador elegido."""
    from alpha_football.correo import accion
    return accion('mira_screen', texto, trato=jugador)


def responder(estado: dict, clave: str, a: dict, nota: str, acepta: bool = False, caido: bool = False) -> None:
    """Llegó la respuesta a un «lo analizamos» (`clave` de ANALISIS): vuelve a ser tu turno, o se cayó."""
    try:
        t = _de_analisis(estado, clave, a)
        t.update(estado='caido' if caido else 'tuyo', nota=nota, nuevo=not caido)
        if acepta and clave == 'club':
            t['etapa'] = 'jugador'
            t['memo']['monto'] = int(a['monto'])
        t['charla'].append(['ellos', nota, not acepta])
    except Exception as e:
        logger.error(f"No se pudo anotar la respuesta del trato: {e}", exc_info=True)


# ════════════════════════════════════════════════════════════ el final
def cerrar(estado: dict, jugador, modo: str, nota: str = '', firmado: Optional[dict] = None) -> None:
    """Se firmó. Los fichajes ya quedan en el historial de pases; renovaciones y préstamos se recuerdan aquí."""
    try:
        olvidar_analisis(estado, jugador, *(('prestamo',) if modo == 'prestamo' else ('jugador',) if modo == 'renovar' else ()))
        t = vivo(estado, jugador, modo)
        _todos(estado)[:] = [x for x in _todos(estado) if not (x['estado'] in VIVOS and _es(x, x['modo'] if modo != 'renovar' else modo,
                                                                                          jugador.nombre_completo, jugador.id))]
        if modo != 'fichaje':
            anotar(estado, jugador, modo, t['club'] if t else '', 'cerrado', nota, dict((t or {}).get('memo') or {}, **(firmado or {})))
    except Exception as e:
        logger.error(f"No se pudo cerrar el trato: {e}", exc_info=True)


def anotar(estado: dict, jugador, modo: str, club: str, como: str, nota: str, memo: Optional[dict] = None) -> None:
    """Un trato que ya terminó ('cerrado' o 'caido'). Modos de lo recibido: 'venta' y 'cesion'."""
    try:
        t = _nuevo(estado, modo, jugador.nombre_completo, jugador.id, None, club)
        t.update(estado=como, nota=nota, memo=dict(memo or {}))
    except Exception as e:
        logger.error(f"No se pudo anotar el final del trato: {e}", exc_info=True)


def deshacer(estado: dict, nombre: str, nota: str) -> None:
    """Un préstamo ya firmado que esperaba la ventana y no se dio."""
    for t in _todos(estado):
        if t['estado'] == 'cerrado' and t['modo'] in ('prestamo', 'cesion') and t['jugador'] == nombre and t['temporada'] == _temporada(estado):
            t.update(estado='caido', nota=nota)


def se_cayo(estado: dict, jugador) -> bool:
    """¿El último trato por ficharlo ya no está en pie? (un correo viejo no lo revive)."""
    t = next((t for t in reversed(_todos(estado)) if t['temporada'] == _temporada(estado)
              and _es(t, 'fichaje', jugador.nombre_completo, jugador.id)), None)
    return t is not None and t['estado'] == 'caido'


def retirarse(estado: dict, t: dict) -> None:
    """Te levantas de la mesa."""
    claves = ('prestamo',) if t['modo'] == 'prestamo' else ('jugador',) if t['modo'] == 'renovar' else ('club', 'jugador')
    dc = _dc(estado)
    for k in claves:
        dc[ANALISIS[k]] = [a for a in dc.get(ANALISIS[k]) or [] if a.get('jugador') != t['jugador'] or a.get('modo', t['modo']) != t['modo']]
    t.update(estado='caido', nuevo=False, nota="Te levantaste de la mesa.")


# ════════════════════════════════════════════════════════════ quiénes y dónde
def ubicar(estado: dict, t: dict) -> tuple:
    """(jugador, club) de un trato; el jugador es None si ya no está donde estaba."""
    from alpha_football import negociacion as N
    if t['modo'] in ('renovar', 'venta', 'cesion'):
        mi = estado.get('mi_equipo')
        return next((j for j in getattr(mi, 'jugadores', []) or [] if str(j.id) == str(t['jugador_id']) and j.nombre_completo == t['jugador']), None), None
    if t.get('club_id') is None:
        if not estado.get('free_agents_list'):
            N.asegurar_agentes_libres(estado)
        return next((j for j in estado.get('free_agents_list') or [] if j.nombre_completo == t['jugador']), None), None
    club, j = N.buscar_en_club(estado, t['club_id'], t['jugador_id'])
    return (j if j is not None and j.nombre_completo == t['jugador'] else None), club


def repasar(estado: dict) -> None:
    """Pone al día la lista: recoge los análisis de partidas viejas y deja caer lo que ya no puede ser."""
    dc = _dc(estado)
    for clave, lista in ANALISIS.items():
        for a in dc.get(lista) or []:
            if int(a.get('temporada', _temporada(estado)) or 0) == _temporada(estado):
                _de_analisis(estado, clave, a)
    lista = _todos(estado)
    if not lista:
        return
    mio, temporada, abierta = getattr(estado.get('mi_equipo'), 'nombre', ''), _temporada(estado), _abierta(estado)
    lista[:] = [t for t in lista if t.get('mio') == mio and t['temporada'] == temporada]
    for t in lista:
        if t['estado'] not in VIVOS:
            continue
        if t['estado'] == 'espera' and pendiente(estado, t) is None:
            t['estado'] = 'tuyo'
        if ubicar(estado, t)[0] is None:
            t.update(estado='caido', nuevo=False, nota="Ya no está en tu plantilla." if t['modo'] == 'renovar' else
                     f"Ya no está en {t['club']}." if t['club'] else "Firmó con otro club.")
        elif t['modo'] == 'fichaje' and t['estado'] == 'tuyo' and t.get('abierta') and not abierta:      # si lo están pensando, lo cierra su respuesta
            t.update(estado='caido', nuevo=False, nota="Se cerró la ventana antes de firmar.")
    viejos = [t for t in lista if t['estado'] not in VIVOS]
    for t in viejos[:-MAX_VIEJOS]:
        lista.remove(t)


def vivos(estado: dict) -> list:
    """Los que siguen en pie; primero los que te respondieron, luego los que esperan por ti."""
    r = [t for t in _todos(estado) if t['estado'] in VIVOS]
    return sorted(reversed(r), key=lambda t: (not t.get('nuevo'), t['estado'] != 'tuyo'))


def por_ver(estado: dict) -> int:
    """Respuestas que llegaron y no has abierto."""
    return sum(1 for t in (estado.get('datos_carrera') or {}).get('tratos') or [] if t['estado'] == 'tuyo' and t.get('nuevo'))
