# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Chats: los mensajes personales, un chat por persona
Los mensajes siguen viviendo en correo.bandeja (canal 'mensaje'); aquí se juntan por quien escribe y se parten en globos.
Campos opcionales de un mensaje: 'contacto' {'clave', 'nombre', 'rol'}, 'globos' [texto], 'foto' (clave de un dibujo) y, en su
'evento', 'digo' [lo que escribes por opción] y 'contesta' [[globos de respuesta] por opción]. Sin ellos (partidas viejas) se deducen.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Optional

from alpha_football import correo as C

logger = logging.getLogger(__name__)

MAX_POR_PERSONA = 40         # lo que se guarda de cada chat al cambiar de temporada
LARGO_GLOBO = 130            # letras de un globo antes de empezar otro
FOTOS = ('pelota', 'perro', 'comida', 'botin', 'camiseta', 'avion', 'playa', 'meme')
ROLES = {'presidente': "Presidente", 'jugador': "Jugador", 'rep': "Representante"}
# «Fulano quiere renovar», «Fulano: me retiro»: los mensajes viejos solo dicen en el asunto quién escribe
_ASUNTO = re.compile(r"^([^:]{3,60}?)(?::| (?:está|quiere|se queda|rechazó|acepta|aceptó|no acepta) )")


# ════════════════════════════════════════════════════════════ quién escribe
def _jugador(i, nombre: str) -> dict:
    return {'clave': f"jugador:{'' if i is None else i}:{nombre}", 'nombre': nombre, 'rol': ROLES['jugador']}


def contacto_de(estado: dict, msg: dict) -> dict:
    """{'clave', 'nombre', 'rol'} de quien escribe: lo que traiga el mensaje o, si no, su jugador, el protagonista de su evento,
    el nombre que salga en el asunto o el remitente."""
    dado = msg.get('contacto')
    if isinstance(dado, dict) and dado.get('clave'):
        clave = str(dado['clave'])
        return {'clave': clave, 'nombre': str(dado.get('nombre') or clave.split(':')[-1].capitalize()),
                'rol': str(dado.get('rol') or ROLES.get(clave.split(':')[0], ''))}
    quien = msg.get('remitente')
    if quien == 'presidente':
        return {'clave': 'presidente', 'nombre': "El presidente", 'rol': ROLES['presidente']}
    ref, ev = msg.get('jugador'), msg.get('evento') or {}
    if isinstance(ref, dict) and ref.get('nombre'):
        return _jugador(ref.get('id'), ref['nombre'])
    if ev.get('nombres'):
        return _jugador((ev.get('protagonistas') or [None])[0], str(ev['nombres'][0]))
    if quien == 'jugador':
        asunto = str(msg.get('asunto', ''))
        plantel = getattr(estado.get('mi_equipo'), 'jugadores', []) or []
        j = max((x for x in plantel if C._nombre_jugador(x) and C._nombre_jugador(x) in asunto), key=lambda x: len(C._nombre_jugador(x)), default=None)
        if j is not None:
            return _jugador(getattr(j, 'id', None), C._nombre_jugador(j))
        m = _ASUNTO.match(asunto)
        if m:
            return _jugador(None, m.group(1).strip())
        return {'clave': 'vestuario', 'nombre': "El vestuario", 'rol': "Alguien del plantel"}
    nombre = C.REMITENTES.get(quien, str(quien or "Desconocido"))
    return {'clave': f"rem:{quien}", 'nombre': nombre, 'rol': ''}


def _anotar(estado: dict, msg: dict) -> dict:
    """El contacto queda escrito en el mensaje: si el jugador se va, su chat sigue siendo suyo."""
    if not (isinstance(msg.get('contacto'), dict) and msg['contacto'].get('clave')):
        msg['contacto'] = contacto_de(estado, msg)
    return contacto_de(estado, msg)


def _claves(estado: dict, mensajes: list) -> list:
    """[(contacto, mensaje)]. Quien solo se conoce por el nombre va al chat de quien se llama igual."""
    pares = [(_anotar(estado, m), m) for m in mensajes]
    con_id = {}
    for c, _m in pares:
        if c['clave'].startswith('jugador:') and not c['clave'].startswith('jugador::'):
            con_id.setdefault(c['nombre'], set()).add(c['clave'])
    for c, m in pares:
        if c['clave'].startswith('jugador::'):
            claves = con_id.get(c['nombre'], set())
            if len(claves) == 1:
                c['clave'] = next(iter(claves))
                m['contacto'] = dict(c)
    return pares


def jugador_de(estado: dict, contacto: dict):
    """El jugador de tu plantilla con quien chateas (None si no es jugador o ya se fue)."""
    partes = str(contacto.get('clave', '')).split(':', 2)
    if partes[0] != 'jugador' or len(partes) < 3:
        return None
    mismos = [j for j in getattr(estado.get('mi_equipo'), 'jugadores', []) or [] if C._nombre_jugador(j) == partes[2]]
    if not partes[1]:
        return mismos[0] if len(mismos) == 1 else None
    return next((j for j in mismos if str(getattr(j, 'id', None)) == partes[1]), None)


# ════════════════════════════════════════════════════════════ los chats
def pendiente(msg: dict) -> bool:
    ev = msg.get('evento')
    return bool(ev) and ev.get('resuelto') is None


def lista(estado: dict) -> list:
    """Un chat por persona: {'clave', 'nombre', 'rol', 'mensajes' (del más viejo al más nuevo), 'sin_leer', 'espera'}. Primero los que
    esperan tu respuesta y después los de mensaje más nuevo."""
    chats: dict = {}
    for c, m in _claves(estado, C.de_canal(estado, 'mensaje')):           # la bandeja trae lo más nuevo primero
        chat = chats.setdefault(c['clave'], dict(c, mensajes=[], sin_leer=0, espera=False))
        chat['mensajes'].insert(0, m)
        chat['sin_leer'] += not m.get('leido')
        chat['espera'] = chat['espera'] or pendiente(m)
    return sorted(chats.values(), key=lambda c: not c['espera'])


def de_mensaje(chats: list, msg_id) -> Optional[dict]:
    """El chat donde está ese mensaje."""
    return next((c for c in chats if any(m.get('id') == msg_id for m in c['mensajes'])), None)


def leer(chat: dict) -> None:
    for m in chat['mensajes']:
        m['leido'] = True
    chat['sin_leer'] = 0


def borrar(estado: dict, chat: dict) -> None:
    """Borra el chat entero. Lo que esperaba respuesta se cierra con su opción por defecto, sin tocar a los demás."""
    from alpha_football import eventos as EV
    for m in chat['mensajes']:
        if not pendiente(m):
            continue
        if m['evento'].get('id') == 'rescate_presidente':
            from alpha_football import rescate
            rescate.expirar_respuesta(estado, m, forzar=True)
        else:
            EV.resolver(estado, m['id'], (EV.POR_ID.get(m['evento'].get('id')) or {}).get('defecto', 0))
    fuera = {id(m) for m in chat['mensajes']}
    bandeja = C.bandeja(estado)
    bandeja[:] = [m for m in bandeja if id(m) not in fuera]


def que_se_queda(estado: dict, mensajes: list) -> set:
    """Los id() de los mensajes que pasan de temporada: los últimos MAX_POR_PERSONA de cada chat. `mensajes`: lo más nuevo primero."""
    cuenta, quedan = {}, set()
    for c, m in _claves(estado, mensajes):
        cuenta[c['clave']] = cuenta.get(c['clave'], 0) + 1
        if cuenta[c['clave']] <= MAX_POR_PERSONA:
            quedan.add(id(m))
    return quedan


# ════════════════════════════════════════════════════════════ los globos
@lru_cache(maxsize=600)
def _partir(cuerpo: str, firma: str) -> tuple:
    """El texto en globos: cada párrafo aparte y los largos por frases. Sin la firma: en un chat ya se sabe quién escribe."""
    globos = []
    for parrafo in C.sin_marcas(cuerpo).split('\n'):
        parrafo = parrafo.strip()
        if not parrafo or parrafo == firma:
            continue
        actual = ''
        for frase in re.split(r"(?<=[.!?…])(?<!\b[A-ZÁÉÍÓÚÑ]\.)\s+(?=[¿¡«\"A-ZÁÉÍÓÚÑ0-9])", parrafo):
            if actual and len(actual) + len(frase) + 1 > LARGO_GLOBO:
                globos.append(actual)
                actual = frase
            else:
                actual = f"{actual} {frase}".strip()
        globos.append(actual)
    return tuple(globos)


def globos_de(msg: dict) -> list:
    """Lo que te escribió, en globos."""
    dados = [C.sin_marcas(g) for g in msg.get('globos') or [] if str(g).strip()]
    de = [msg.get('contacto') or {}, msg.get('jugador') or {}, {'nombre': ((msg.get('evento') or {}).get('nombres') or [''])[0]}]
    firma = next((str(d['nombre']) for d in de if d.get('nombre')), '')
    return dados or list(_partir(str(msg.get('cuerpo', '')), firma)) or [C.sin_marcas(msg.get('asunto', ''))]


def asunto_de(msg: dict) -> str:
    """El asunto, cuando hace falta: un mensaje escrito como carta puede decir solo ahí de qué va."""
    return '' if msg.get('globos') or not str(msg.get('cuerpo', '')).strip() else C.sin_marcas(msg.get('asunto', ''))


def _de_la_opcion(msg: dict, campo: str):
    ev = msg.get('evento') or {}
    i, xs = ev.get('resuelto'), ev.get(campo) or []
    return xs[i] if isinstance(i, int) and 0 <= i < len(xs) else None


def mi_respuesta(msg: dict) -> str:
    """Lo que tú escribiste ('' si no has contestado o se cerró solo)."""
    dicho = _de_la_opcion(msg, 'digo')
    if dicho:
        return C.sin_marcas(dicho)
    opcion = str(_de_la_opcion(msg, 'opciones') or '')
    return opcion.capitalize() if opcion.isupper() else opcion


def su_respuesta(msg: dict) -> list:
    """Los globos con los que te contestó."""
    r = _de_la_opcion(msg, 'contesta') or []
    return [C.sin_marcas(g) for g in ([r] if isinstance(r, str) else r) if str(g).strip()]


def resumen(msg: dict) -> str:
    """Lo que cambió con tu respuesta."""
    ev = msg.get('evento') or {}
    return " · ".join(str(x) for x in ev.get('resumen') or []) if ev.get('resuelto') is not None else ''


def ultima_frase(msg: dict) -> tuple:
    """(lo último que se escribió, True si fue tuyo)."""
    suyo, mio = su_respuesta(msg), mi_respuesta(msg)
    return (suyo[-1], False) if suyo else (mio, True) if mio else (globos_de(msg)[-1], False)
