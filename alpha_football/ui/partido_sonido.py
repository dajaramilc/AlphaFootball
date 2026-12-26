# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Lo que se oye en el partido en vivo: murmullo y silbatos según el reloj, tarjetas, ocasiones y la página del
gol. match_screen.py llama aquí; los sonidos salen de sonidos.py. Con las animaciones apagadas quedan murmullo, silbatos y grito.
"""
from __future__ import annotations

from alpha_football import sonidos
from alpha_football.reloj_partido import en_prorroga
from alpha_football.ui import gol_animado as GA

MURMULLO, MURMULLO_FINAL = .11, .24
CABEZA = ('cabezazo', 'palomita')


def reloj(estado: dict, sim_estado: str, minuto: int, goles_l: int, goles_v: int) -> None:
    """En cada cuadro: el murmullo mientras se juega y el silbato al empezar cada tiempo."""
    quieto = any(estado.get(k) for k in ('sim_pausado', 'sim_tactico_abierto', 'sim_rival_abierto', 'ayuda_abierta'))
    if sim_estado not in ('jugando', 'segundo_tiempo') or quieto:
        sonidos.ambiente(None)
        return
    apretado = minuto >= int(estado.get('sim_fin', 90)) - 5 and abs(goles_l - goles_v) <= 1
    sonidos.ambiente('cantos' if apretado else 'murmullo', MURMULLO_FINAL if apretado else MURMULLO)
    sonidos.una_vez(estado.setdefault('sim_sonido', {}), sim_estado + ('_prorroga' if en_prorroga(minuto) else ''), 'silbato')


def jugada(estado: dict, ev: dict) -> None:
    """Al contarse una ocasión: el palo y el lamento de la tribuna."""
    if not estado.get('animaciones', True):
        return
    tipo, texto = ev.get('tipo'), str(ev.get('detalle', '')).lower()
    if tipo == 'ocasion' or (tipo != 'gol' and ('en el palo' in texto or 'el palo le dice' in texto)):
        sonidos.seguido('palo', .8)
    if tipo in ('ocasion', 'atajada', 'penal_fallado'):
        sonidos.seguido('uy', .7)


def aviso(estado: dict, tipo: str) -> None:
    if tipo in ('amarilla', 'roja') and estado.get('animaciones', True):
        sonidos.seguido('tarjeta')


def gol(plan: dict, ms: float, animada: bool) -> None:
    """La página del gol, en orden: patada, palo (si pega), red, el grito y el cohete del gol agónico."""
    animada = GA.se_mueve(animada)
    antes, vuelo, impacto = plan['tiempos'][:3]
    mio, pega = plan['tono'] != 'rival', antes * GA.GOLPE
    if animada:
        if ms >= pega:
            sonidos.una_vez(plan, 'patada', 'patada', (.55 if plan['clase'] in CABEZA else 1.0) * (1.0 if mio else .6))
        if plan['clase'] == 'palo' and ms >= pega + GA.PALO_V * (antes - pega + vuelo) + GA.MS_CONGELA:
            sonidos.una_vez(plan, 'palo', 'palo')
        if ms >= antes + vuelo:
            sonidos.una_vez(plan, 'red', 'red', 1.0 if mio else .7)
    momento = plan.get('suena', 'normal' if mio else 'rival')
    adelanto = sonidos.antesala(momento) if animada else 0               # el uuuh: para que explote con la red
    if not plan.get('gritado') and (not animada or ms >= antes + vuelo - adelanto):      # cuando la pelota toca la red
        plan['gritado'] = True
        sonidos.gol(mio, momento, plan.get('talla', ''))
    if animada and plan['tono'] == 'epico' and ms >= antes + vuelo + impacto + 300:
        sonidos.una_vez(plan, 'cohete', 'cohete', .8)
