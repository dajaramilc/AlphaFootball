# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Sucesos de la ciudad deportiva: tres a cinco por temporada, con decisión.
Llegan por correo y se resuelven en la pantalla de la ciudad; si nadie responde en DIAS_ESPERA corre la última
salida. Se guardan con la ciudad del club: sucesos = {temporada, jornadas, activo, hechos}.
"""
from __future__ import annotations

import logging
import random
from datetime import date
from typing import Optional

from alpha_football import ciudad as C
from alpha_football.ciudad_datos import SUCESOS

logger = logging.getLogger(__name__)

POR_TEMPORADA = (3, 5)
DIAS_ESPERA = 21
MEMORIA = 14                    # los últimos que ya pasaron no repiten


def _estado_sucesos(estado: dict, c: dict) -> dict:
    t = C._temporada(estado)
    s = c.get('sucesos')
    if not isinstance(s, dict):
        s = c['sucesos'] = {'temporada': 0, 'jornadas': [], 'activo': None, 'hechos': []}
    if s.get('temporada') != t:
        liga = estado['liga']
        ultima, hoy = max(4, int(getattr(liga, 'num_jornadas', 22) or 22) - 1), int(getattr(liga, 'jornada_actual', 1) or 1)
        azar = random.Random(f"sucesos|{C.nombre_club(estado)}|{t}")
        jornadas = azar.sample(range(2, ultima + 1), min(azar.randint(*POR_TEMPORADA), ultima - 1))
        s['temporada'] = t
        s['jornadas'] = sorted(j for j in jornadas if j > hoy or hoy <= 2)     # partida a medias: solo los que faltan
    return s


def activo(estado: dict) -> Optional[dict]:
    """{'id', 'desde', 'club'} del suceso que espera respuesta, o None."""
    a = (C._datos(estado).get('sucesos') or {}).get('activo')
    return a if isinstance(a, dict) and a.get('id') in SUCESOS else None


def dias_para_responder(estado: dict) -> int:
    a = activo(estado)
    try:
        return max(0, DIAS_ESPERA - (C.hoy(estado) - date.fromisoformat(a['desde'])).days) if a else 0
    except (ValueError, KeyError, TypeError):
        return 0


def lanzar(estado: dict, cual: Optional[str] = None, rng: Optional[random.Random] = None) -> Optional[dict]:
    c = C.asegurar(estado)
    s = _estado_sucesos(estado, c)
    azar = rng or random.Random(f"suceso|{C.nombre_club(estado)}|{C._temporada(estado)}|{len(s['jornadas'])}|{len(s['hechos'])}")
    if cual is None:
        libres = [i for i, x in sorted(SUCESOS.items()) if i not in s['hechos'] and (x.get('pide') != 'obra' or c['obras'])]
        if not libres:
            return None
        cual = azar.choice(libres)
    s['activo'] = {'id': cual, 'desde': C.hoy(estado).isoformat()}
    s['hechos'] = (s['hechos'] + [cual])[-MEMORIA:]
    x = SUCESOS[cual]
    C._correo(estado, 'club', x['titulo'], f"{x['texto']}\n\nTienes {DIAS_ESPERA} días para decidir en la ciudad deportiva.",
              C.CAPATAZ)
    return s['activo']


def texto_efectos(estado: dict, ef: dict) -> str:
    """'−$120K · +2 de confianza', para que se sepa antes de elegir."""
    partes = []
    if ef.get('dinero'):
        d = C.dinero(monto(estado, ef))
        partes.append(d if d.startswith('−') else f"+{d}")
    for clave, nombre in (('confianza', "confianza"), ('moral', "moral")):
        if ef.get(clave):
            partes.append(f"{'+' if ef[clave] > 0 else '−'}{abs(ef[clave])} de {nombre}")
    if ef.get('dias'):
        partes.append(f"la obra {'gana' if ef['dias'] < 0 else 'pierde'} {abs(ef['dias'])} días")
    if ef.get('adorno'):
        partes.append("se queda en la ciudad")
    return "  ·  ".join(partes) or "Sin consecuencias (creemos)"


def monto(estado: dict, ef: dict) -> int:
    v = C._base(estado) * float(ef.get('dinero', 0) or 0)
    return 0 if not v else C._redondo(abs(v)) * (1 if v > 0 else -1)


def resolver(estado: dict, i: int) -> tuple:
    """Aplica la salida `i` del suceso activo. (ok, lo que pasó)."""
    a = activo(estado)
    if a is None:
        return False, "Ya se resolvió solo."
    x = SUCESOS[a['id']]
    _texto, ef, dice = x['salidas'][max(0, min(len(x['salidas']) - 1, int(i)))]
    c, mi = C.asegurar(estado), estado['mi_equipo']
    plata = monto(estado, ef)
    if plata < 0 and -plata > int(mi.balance):
        return False, "No hay caja para eso. Elige otra."
    c['sucesos']['activo'] = None
    if plata:
        from alpha_football import finanzas as F
        mi.balance = int(mi.balance) + plata
        F.registrar(estado, 'directiva', plata, concepto=f"Ciudad deportiva: {x['titulo']}")
    if ef.get('confianza'):
        from alpha_football import directiva as D
        estado['datos_carrera']['confianza'] = max(0, min(100, D.confianza(estado) + ef['confianza']))
    if ef.get('moral'):
        for j in mi.jugadores:
            j.moral = max(0, min(100, int(getattr(j, 'moral', 70)) + ef['moral']))
    if ef.get('dias') and c['obras']:
        o = c['obras'][0]
        o['total'] = max(int(o['hechos']) + 1, int(o['total']) + ef['dias'])
    if ef.get('adorno') and ef['adorno'] not in c['adornos']:
        c['adornos'].append(ef['adorno'])
    return True, dice


def revisar(estado: dict, c: dict, rng: Optional[random.Random] = None) -> None:
    """Con cada jornada y cada día: vence el que nadie respondió y llega el que toque."""
    s = _estado_sucesos(estado, c)
    if activo(estado):
        if dias_para_responder(estado) <= 0:
            x = SUCESOS[s['activo']['id']]
            ok, dice = resolver(estado, len(x['salidas']) - 1)
            if not ok:                      # ni para la salida más barata: se olvida
                s['activo'], dice = None, "Se resolvió solo, como casi todo."
            C._correo(estado, 'club', f"Se decidió solo: {x['titulo']}"[:80], dice, C.CAPATAZ)
        return
    s['activo'] = None
    jornada = int(getattr(estado['liga'], 'jornada_actual', 1) or 1)
    if s['jornadas'] and jornada >= s['jornadas'][0] and not estado.get('despido_pendiente'):
        s['jornadas'] = [j for j in s['jornadas'][1:] if j > jornada]
        lanzar(estado, None, rng if hasattr(rng, 'choice') else None)
