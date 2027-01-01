# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA PÁGINA DEL GOL
Un gol en cinco tiempos sin cortes: anticipación (el remate en cámara lenta), vuelo del balón, impacto en la red, el grito
y el festejo del que marcó con el marcador que cambia. Todo sale del reloj: `dibujar` recibe los milisegundos y pinta ese
instante, así que se puede mirar cualquier cuadro.

- plan(ev, ...): qué gol fue (clase), con qué ánimo se cuenta (tono), cuánto dura y qué dice (el grito, en gol_grito.py). No dibuja: es un dict.
- preparar(p, reparto, equipos): pinta las piezas pesadas antes (en el hilo de vinetas.py).
- dibujar(screen, p, reparto, equipos, ms, animada): el cuadro del instante `ms`.
- tapa(p, ms): si ya cubre toda la pantalla (el partido de abajo no hace falta dibujarlo).
"""
from __future__ import annotations

import math
from typing import Any, Optional

import pygame

from alpha_football import reloj_partido as RJ
from alpha_football.ui import esqueleto as E
from alpha_football.ui import gol_grito as GR
from alpha_football.ui import manga as M
from alpha_football.ui import marioneta
from alpha_football.ui import muneco as Y
from alpha_football.ui import porteria
from alpha_football.ui import vinetas as V
from alpha_football.ui.esqueleto import POSES, _pose, corriendo
from alpha_football.ui.gol_grito import _01, _acelera, _frena, _mix, _rebote, _suave
from alpha_football.ui.muneco import PAPEL, TINTA, ruido

ROJO = M.ROJO
W, H = M.ANCHO, M.ALTO
# tono -> ms de cada tiempo: anticipación, vuelo, impacto, grito y festejo (a velocidad x1)
TIEMPOS = {
    'normal': (1150, 430, 560, 900, 2600),
    'epico': (1300, 450, 620, 1000, 2370),
    'rival': (900, 380, 420, 600, 1900),
    'corto': (560, 320, 380, 560, 1500),
}
RITMO = {1: 1.0, 2: .8, 5: .5}          # con el reloj rápido el gol también corre
MS_QUIETO = 2600                        # con las animaciones apagadas: una sola estampa
MS_ENTRA, MS_SALE = 240, 260            # la mancha de tinta que tapa el partido y el barrido que lo devuelve
MS_CONGELA = 50                         # los 3 cuadros quietos del golpe
AGONICO = GR.AGONICO
PISO = 640
SELLOS = {'cabezazo': "De cabeza", 'chilena': "De chilena", 'volea': "De volea", 'penal': "De penal", 'libre': "De tiro libre",
          'contra': "En contra", 'panenka': "A lo Panenka", 'vaselina': "Por encima del arquero", 'empujada': "En el segundo palo",
          'palo': "Palo y adentro", 'angulo': "Al ángulo", 'regate': "Dejó sentado al arquero", 'cruzado': "Con gambeta y cruzado",
          'lejos': "Desde lejos", 'rincon': "Al rincón", 'palomita': "De palomita", 'contragolpe': "De contragolpe",
          'escorpion': "De escorpión", 'rabona': "De rabona", 'trivela': "Con tres dedos", 'taconazo': "De taco", 'tijera': "De tijera", 'pecho': "Con el pecho"}
# lo que cuenta el relato (engine._GOL) -> cómo fue. Son trozos de frase, no palabras sueltas: hay apellidos como Rincón
RELATO = (('panenka', 'panenka'), ('picándola ante', 'vaselina'), ('la empuja en el segundo palo', 'empujada'), ('palo... y entra', 'palo'),
          ('la clava en el', 'angulo'), ('al portero — pura', 'regate'), ('un defensor de encima', 'cruzado'), ('remate seco de', 'lejos'),
          ('la manda al rinc', 'rincon'), ('chilena', 'chilena'))
SUELTAS = ('remate', 'volea', 'contragolpe', 'remate', 'chilena', 'contragolpe')      # el relato no dice cómo fue
SIN_PASE = ('remate', 'lejos', 'angulo', 'cruzado', 'chilena', 'rincon')              # y nadie se la dio


def _entre_poses(claves: list, t: float) -> dict:
    """La pose del instante `t` en [(t, pose, curva)]: la curva es la del tramo que llega a esa pose."""
    if t <= claves[0][0]:
        return claves[0][1]
    for (t0, a, _), (t1, b, curva) in zip(claves, claves[1:]):
        if t < t1:
            return E.intermedia(a, b, curva((t - t0) / (t1 - t0)))
    return claves[-1][1]


# ════════════════════════════════════════════════════════════ poses propias del gol
_AB, _PIE = dict(a1=1, a2=1), dict(d1=1, d2=1)
_ABIERTAS, _PUNOS = ('abierta', 'abierta'), ('puño', 'puño')
ARMADO = _pose(('pie2',), to=10, pe=6, gi=54, gp=28, ca=14, bo=.5, **_AB, **_PIE, b1=-34, c1=-20, b2=64, c2=40, m1=-34, r1=104, t1=70,
               m2=16, r2=26, manos=_ABIERTAS)
PASADO = _pose(('pie2',), to=-26, pe=-18, gi=12, gp=60, ca=2, bo=1, **_AB, **_PIE, b1=-58, c1=-34, b2=70, c2=40, m1=112, r1=14, t1=-28,
               m2=-8, r2=10, t2=14, manos=_ABIERTAS)
AGACHADO = _pose(pies=(-50, 60, 74), to=26, pe=14, gi=40, gp=50, ca=-12, bo=.3, **_AB, **_PIE, b1=-58, c1=-20, b2=-20, c2=30, manos=_PUNOS)
ARQUEADO = _pose((), altura=96, to=-26, pe=-8, gi=36, gp=50, ca=-26, bo=.6, **_AB, **_PIE, b1=-88, c1=-50, b2=88, c2=60, m1=-26, r1=88,
                 t1=112, m2=-6, r2=70, t2=90, manos=_PUNOS)
VOLTEO = _pose((), altura=90, to=-78, pe=-60, gi=34, gp=58, ca=-40, bo=.7, **_AB, **_PIE, b1=-40, c1=-30, b2=120, c2=30, m1=62, r1=88,
               t1=20, m2=122, r2=46, t2=-10, manos=_ABIERTAS)
ESPERA = _pose(pies=(-76, 80, 40), to=16, pe=8, gi=16, gp=30, ca=4, bo=0, **_AB, b1=-60, c1=-30, b2=60, c2=40, manos=_ABIERTAS)
ALZA_PUNO = _pose(pies=(-80, 84, 20), to=-10, pe=-4, gi=18, gp=34, ca=-16, bo=1, a1=0, a2=1, b1=-34, c1=104, b2=164, c2=12, manos=_PUNOS)
BAJA_PUNO = _pose(pies=(-88, 92, 46), to=12, pe=8, gi=20, gp=36, ca=8, bo=1, a1=0, a2=1, b1=-40, c1=120, b2=70, c2=96, manos=_PUNOS)
ABRE = _pose(pies=(-70, 74, 8), to=-14, pe=-6, gi=14, gp=30, ca=-22, bo=1, **_AB, b1=-104, c1=-14, b2=104, c2=14, manos=_ABIERTAS)
ABRE2 = _pose(pies=(-70, 74, 24), to=-6, pe=-2, gi=16, gp=30, ca=-10, bo=1, **_AB, b1=-124, c1=-34, b2=124, c2=34, manos=_ABIERTAS)
APUNTA = _pose(pies=(-64, 70, 10), to=-6, pe=-2, gi=22, gp=34, ca=-18, bo=.8, a1=1, a2=1, b1=-150, c1=-10, b2=166, c2=6,
               manos=('índice', 'índice'))
APUNTA2 = _pose(pies=(-64, 70, 26), to=-2, pe=0, gi=24, gp=34, ca=-10, bo=1, a1=1, a2=1, b1=-132, c1=-30, b2=142, c2=30,
                manos=('índice', 'índice'))
PALOMITA = _pose((), altura=150, to=78, pe=64, gi=20, gp=40, ca=-6, bo=1, **_AB, **_PIE, b1=-40, c1=-16, b2=-20, c2=-10, m1=-38, r1=30, t1=100,
                 m2=-66, r2=26, t2=130, manos=_ABIERTAS)
PALOMITA0 = {**PALOMITA, 'altura': 110, 'to': 52, 'pe': 34, 'm1': -10, 'm2': -40}
TOQUE = _pose(('pie2',), to=6, pe=2, gi=24, gp=46, ca=20, bo=.3, **_AB, **_PIE, b1=-42, c1=-26, b2=52, c2=34, m1=40, r1=8, t1=-24, m2=-8, r2=14,
              manos=_ABIERTAS)
LAMENTO2 = {**POSES['lamento'], 'ca': 26, 'to': 12, 'bo': .25}
# los festejos: entra corriendo, un gesto grande y luego dos poses que van y vienen
FESTEJOS = (('salto', ALZA_PUNO, BAJA_PUNO), ('festejo', ABRE, ABRE2), ('salto', APUNTA, APUNTA2), ('festejo', BAJA_PUNO, ALZA_PUNO))


# ════════════════════════════════════════════════════════════ plan
def clase_de(ev: dict, n: int) -> str:
    """Cómo fue: lo que diga el motor; si no dice nada, según haya habido pase o no."""
    t = str(ev.get('detalle', '')).lower()
    if ev.get('en_contra'):
        return 'contra'
    if ev.get('penal'):
        return 'panenka' if 'panenka' in t else 'penal'
    if ev.get('clase'):
        return ev['clase']
    if ev.get('jugada') == 'libre':
        return 'libre'
    if ev.get('jugada') in ('corner', 'centro') or 'cabece' in t or 'de cabeza' in t:
        return 'palomita' if n % 3 == 1 else 'cabezazo'
    for trozo, clase in RELATO:
        if trozo in t:
            return clase
    return (SUELTAS if ev.get('asistente') is not None or 'asistente' not in ev else SIN_PASE)[n % 6]


def tono_de(lado: str, mio: Optional[str], antes: tuple, minuto: int) -> str:
    """El ánimo: `mio` es el lado del usuario (None si mira de afuera) y `antes`, el marcador previo (local, visitante)."""
    if mio is not None and lado != mio:
        return 'rival'
    a, b = antes if lado == 'l' else antes[::-1]
    if a >= 3:
        return 'corto'
    return 'epico' if minuto >= AGONICO and -1 <= a - b <= 0 else 'normal'


def lema(lado: str, antes: tuple, minuto: int, maximo_en_contra: int, goles_suyos: int, en_contra: bool = False) -> str:
    """Lo que hace especial al gol, si algo lo hace especial."""
    a, b = antes if lado == 'l' else antes[::-1]
    reloj = f"{RJ.texto(minuto)}'"
    if a == b and maximo_en_contra >= 2:
        return "¡REMONTADA COMPLETA!"
    if minuto >= AGONICO and a == b:
        return f"¡LO GANA EN EL {reloj}!"
    if minuto >= AGONICO and a == b - 1:
        return f"¡EMPATE AL {reloj}!"
    if not en_contra and goles_suyos >= 3:
        return "¡TRIPLETE!" if goles_suyos == 3 else f"¡LLEVA {goles_suyos}!"
    if a == b and maximo_en_contra >= 1:
        return "¡LE DA LA VUELTA!"
    if not en_contra and goles_suyos == 2:
        return "¡DOBLETE!"
    return ""


def plan(ev: dict, quien: Optional[tuple], lado: str, antes: tuple, mio: Optional[str] = None, velocidad: int = 1,
         maximo_en_contra: int = 0, goles_suyos: int = 1, n: int = 0,
         barrera: tuple = (), neutral: bool = False, final: bool = False) -> dict:
    """`quien`: (jugador, lado de su camiseta) del que marcó; `lado`: a quién le vale el gol; `neutral`: nadie es local; `final`: hay copa."""
    minuto = int(ev.get('minuto', 0) or 0)
    clase, tono = clase_de(ev, n), tono_de(lado, mio, antes, minuto)
    k = RITMO.get(velocidad, 1.0)
    tiempos = tuple(round(t * k) for t in TIEMPOS[tono])
    despues = (antes[0] + (lado == 'l'), antes[1] + (lado == 'v'))
    otro = 'v' if lado == 'l' else 'l'
    barrera = [(j, otro) for j in barrera][:3] if clase == 'libre' else []
    portero = ev.get('portero')
    rival = ev.get('defensor') if clase in CON_RIVAL else None          # al que deja atrás
    momento = GR.momento_de(clase, tono, antes if lado == 'l' else antes[::-1], minuto, maximo_en_contra, goles_suyos, final, bool(ev.get('en_tanda')))
    suena = GR.SUENA.get(momento, 'normal')
    if mio == 'v' and not neutral:                                      # en casa ajena: los tuyos son una esquina y el estadio es de ellos
        suena = 'normal' if tono == 'rival' else suena if suena == 'agonico' else 'visitante'
    return {'momento': momento, 'suena': suena, 'grito': GR.frase(ev, momento, mio is None), 'letras': None, 'clase': clase, 'tono': tono, 'tiempos': tiempos, 'ms': sum(tiempos) + round(MS_SALE * k), 'k': k, 'a': quien,
            'portero': (portero, otro) if portero is not None and (quien is None or portero is not quien[0]) else None,
            'asistente': ev.get('asistente'), 'barrera': barrera,
            'rival': (rival, otro) if rival is not None and rival is not portero and (quien is None or rival is not quien[0]) else None, 'lado': lado, 'antes': tuple(antes), 'despues': despues, 'minuto': minuto, 'n': n,
            'lema': lema(lado, antes, minuto, maximo_en_contra, goles_suyos, clase == 'contra')}


def se_mueve(animada: bool) -> bool:
    """Con las animaciones apagadas o el modo quieto de Opciones, el gol es una sola estampa."""
    return bool(animada) and not M.LECTURA['quieto']


def duracion(p: dict, animada: bool = True) -> int:
    return p['ms'] if se_mueve(animada) else min(MS_QUIETO, p['ms'])


def tapa(p: dict, ms: float, animada: bool = True) -> bool:
    return not se_mueve(animada) or MS_ENTRA / 2 * p['k'] <= ms < p['ms'] - MS_SALE * p['k']


# ════════════════════════════════════════════════════════════ el remate: qué hace el cuerpo de 0 a 1 (1 = le pega)
GOLPE = .74             # en qué momento de la anticipación le pega; el resto es cámara lenta tras el golpe


CON_RIVAL = ('cruzado', 'contragolpe')


def _claves(clase: str) -> list:
    if clase in ('vaselina', 'panenka', 'regate'):                      # con calma: el toque suave, sin zapatazo
        corre = [(i * .1, corriendo(.4 + i * .28, ca=12, bo=.1), _suave) for i in range(5)]
        return corre + [(.56, {**ARMADO, 'm1': -20, 'r1': 70}, _suave), (GOLPE, TOQUE, _suave), (1, {**TOQUE, 'm1': 62, 'to': -4, 'bo': .8}, _frena)]
    if clase in ('contragolpe', 'cruzado'):                             # viene lanzado con la pelota
        corre = [(i * .055, corriendo(.4 + i * .2, ca=8), _suave) for i in range(10)]
        return corre + [(.62, ARMADO, _suave), (GOLPE, POSES['zapatazo'], _acelera), (1, PASADO, _frena)]
    if clase == 'palomita':
        return [(0, corriendo(.9), _suave), (.24, AGACHADO, _suave), (.52, PALOMITA0, _frena), (GOLPE, PALOMITA, _suave),
                (1, {**PALOMITA, 'altura': 60, 'to': 84, 'ca': 6}, _frena)]
    if clase == 'empujada':
        return [(0, corriendo(.62), _suave), (.24, corriendo(.92), _suave), (GOLPE, POSES['barrida'], _frena), (1, {**POSES['barrida'], 'bo': 1}, _frena)]
    if clase in ('remate', 'penal', 'libre', 'palo', 'angulo', 'lejos', 'rincon'):
        return [(0, corriendo(.62), _suave), (.22, corriendo(.90), _suave), (.52, ARMADO, _suave),
                (GOLPE, POSES['zapatazo'], _acelera), (1, PASADO, _frena)]
    if clase == 'volea':
        return [(0, corriendo(.62), _suave), (.2, corriendo(.92), _suave), (.52, ARMADO, _suave), (GOLPE, POSES['volea'], _acelera),
                (1, {**POSES['volea'], 'm1': 112, 'to': -50}, _frena)]
    if clase == 'cabezazo':
        return [(0, corriendo(.9), _suave), (.22, AGACHADO, _suave), (.54, ARQUEADO, _frena), (GOLPE, POSES['cabezazo'], _acelera),
                (1, {**POSES['cabezazo'], 'to': 30, 'ca': 34, 'altura': 40}, _frena)]
    if clase == 'escorpion':                                            # se tira hacia delante y la pelota le llega por detrás
        return [(0, corriendo(.9), _suave), (.22, AGACHADO, _suave), (.52, {**PALOMITA, 'altura': 110}, _frena), (GOLPE, POSES['escorpion'], _acelera),
                (1, {**POSES['escorpion'], 'altura': 50, 'r1': 96, 't1': 206}, _frena)]
    if clase == 'rabona':
        corre = [(i * .1, corriendo(.4 + i * .28, ca=12, bo=.1), _suave) for i in range(5)]
        return corre + [(.58, POSES['rabona_arma'], _suave), (GOLPE, POSES['rabona'], _acelera), (1, {**POSES['rabona'], 'm2': 62, 'to': -24, 'ca': 4}, _frena)]
    if clase == 'trivela':
        return [(0, corriendo(.62), _suave), (.22, corriendo(.90), _suave), (.52, {**ARMADO, 'to': 16}, _suave), (GOLPE, POSES['trivela'], _acelera),
                (1, {**POSES['trivela'], 'm1': 84, 'r1': 50, 't1': 20, 'to': -22}, _frena)]
    if clase == 'taconazo':                                             # de espaldas al arco: se dibuja volteado (ver AL_REVES)
        return [(0, ESPERA, _suave), (.26, {**AGACHADO, 'to': 18}, _suave), (.56, {**TOQUE, 'm1': 44, 'to': 12}, _suave), (GOLPE, POSES['talonazo'], _acelera),
                (1, {**POSES['talonazo'], 'm1': -42, 'r1': 34, 't1': 70, 'to': 22, 'ca': -10}, _frena)]
    if clase == 'tijera':                                               # acostado en el aire: una pierna abre y la otra pega
        abre = {**POSES['tijera'], 'altura': 130, 'to': -56, 'pe': -46, 'ca': -24, 'm1': 24, 'r1': 84, 't1': 50, 'm2': 96, 'r2': 20, 't2': -50}
        return [(0, corriendo(.62), _suave), (.2, AGACHADO, _suave), (.52, abre, _frena), (GOLPE, POSES['tijera'], _acelera),
                (1, {**POSES['tijera'], 'altura': 70, 'm1': 112, 't1': -80}, _frena)]
    if clase == 'pecho':
        return [(0, corriendo(.62), _suave), (.24, corriendo(.92), _suave), (.54, {**ARQUEADO, 'altura': 46, 'to': -28, 'ca': -14}, _suave), (GOLPE, POSES['pechazo'], _acelera),
                (1, {**POSES['pechazo'], 'altura': 6, 'to': 8, 'pe': 2, 'bo': 1}, _frena)]
    if clase == 'chilena':
        return [(0, AGACHADO, _suave), (.12, AGACHADO, _suave), (.5, VOLTEO, _suave), (GOLPE, POSES['chilena'], _acelera),
                (1, {**POSES['chilena'], 'to': -122, 'pe': -108, 'altura': 60, 'm1': 176, 'm2': 60}, _frena)]
    return [(0, corriendo(.62), _suave), (.24, corriendo(.92), _suave), (GOLPE, POSES['barrida'], _frena),          # en contra
            (1, {**POSES['barrida'], 'bo': 1}, _frena)]


_CON = {'cabezazo': 'coronilla', 'palomita': 'coronilla', 'chilena': 'suela1', 'rabona': 'suela2', 'pecho': 'cuello'}
_TALON = ('escorpion', 'taconazo')       # le pega con el talón, no con la punta
AL_REVES = ('taconazo',)                 # de espaldas al arco
_PEGA = {'remate': (40, -46), 'penal': (40, -46), 'libre': (40, -46), 'volea': (26, -56), 'cabezazo': (70, 0), 'chilena': (-44, -26),
         'contra': (52, -30)}
_PEGA.update({c: (40, -46) for c in ('palo', 'angulo', 'lejos', 'rincon', 'contragolpe', 'cruzado')}, palomita=(74, 6), empujada=(52, -30),
             vaselina=(40, -22), panenka=(40, -22), regate=(40, -22),
             escorpion=(-16, -40), rabona=(40, -26), trivela=(36, -30), taconazo=(44, -14), tijera=(30, -46), pecho=(74, 84))
X_REMATE, X_ARCO = 560, 1980            # en el mundo: dónde le pega y el centro del arco
# desde dónde: los que se hacen encima del arco y los que salen de lejos
DESDE = {'empujada': 1190, 'palomita': 900, 'vaselina': 760, 'regate': 1040, 'cruzado': 700, 'angulo': 420, 'lejos': 320, 'contragolpe': 640,
         'escorpion': 1000, 'rabona': 820, 'trivela': 560, 'taconazo': 1080, 'tijera': 760, 'pecho': 1180}
# por dónde entra: (a cuánto del centro del arco, altura en la pantalla)
ENTRA = {'cabezazo': (60, 250), 'chilena': (60, 230), 'volea': (60, 210), 'remate': (60, 260), 'penal': (250, 330), 'libre': (60, 170),
         'contra': (60, 440), 'panenka': (20, 300), 'vaselina': (90, 330), 'empujada': (190, 560), 'palo': (300, 250), 'angulo': (400, 150),
         'regate': (150, 585), 'cruzado': (330, 545), 'lejos': (-60, 330), 'rincon': (-390, 575), 'palomita': (120, 480), 'contragolpe': (200, 400),
         'escorpion': (-120, 250), 'rabona': (300, 220), 'trivela': (360, 260), 'taconazo': (-180, 590), 'tijera': (160, 260), 'pecho': (40, 470)}
CORRE = {'remate': 330, 'penal': 250, 'libre': 330, 'volea': 300, 'cabezazo': 240, 'chilena': 60, 'contra': 380, 'panenka': 250, 'vaselina': 420,
         'empujada': 420, 'palo': 330, 'angulo': 330, 'regate': 620, 'cruzado': 560, 'lejos': 330, 'rincon': 330, 'palomita': 320, 'contragolpe': 760,
         'escorpion': 320, 'rabona': 420, 'trivela': 330, 'taconazo': 70, 'tijera': 260, 'pecho': 420}
# cuánto se curva por arriba (el resto, 90)
ARCO = {'libre': 420, 'cabezazo': 40, 'contra': 150, 'panenka': 300, 'vaselina': 880, 'empujada': 10, 'regate': 0, 'cruzado': 20, 'rincon': 14,
        'angulo': 230, 'lejos': 30, 'palomita': 20, 'palo': 60,
        'escorpion': 200, 'rabona': 260, 'trivela': 40, 'taconazo': 0, 'tijera': 50, 'pecho': 60}
VIENE = {'escorpion': (-760, -300), 'taconazo': (-640, 0)}              # de dónde llega el centro, si no es de frente
EN_LOS_PIES = ('vaselina', 'regate', 'cruzado', 'contragolpe', 'rabona')           # llega con la pelota dominada
PALO_V = .8                                                             # cuándo toca el poste la que pega en el palo
_GUARDADAS: dict = {}


def _de_clase(clase: str) -> list:
    if clase not in _GUARDADAS:
        _GUARDADAS[clase] = _claves(clase)
    return _GUARDADAS[clase]


def _x_remate(clase: str, u: float) -> float:
    """Dónde va el que remata: frena al llegar al balón."""
    k = u / GOLPE
    llega = _01(k) ** .9 if clase in EN_LOS_PIES else _frena(k)          # con la pelota no frena: la lleva
    return DESDE.get(clase, X_REMATE) - CORRE[clase] * (1 - llega) + 40 * max(0, u - GOLPE)


def _pose_vuelo(clase: str, u: float) -> dict:
    """El arquero: espera, se tira y no llega; o sale a achicar y la pelota le pasa por encima."""
    if clase == 'vaselina':
        return _entre_poses([(0, corriendo(.62), _suave), (.3, corriendo(.92), _suave), (.6, AGACHADO, _suave), (1, POSES['protesta'], _suave)], u)
    if clase == 'regate':
        return _entre_poses([(0, corriendo(.62), _suave), (.35, AGACHADO, _suave), (.7, POSES['caido'], _frena), (1, POSES['caido'], _suave)], u)
    alto = {'contra': 120, 'rincon': 60, 'cruzado': 60, 'empujada': 90, 'palomita': 140, 'contragolpe': 170, 'lejos': 200}.get(clase, 250)
    return _entre_poses([(0, ESPERA, _suave), (.25, AGACHADO, _suave), (1, {**POSES['vuelo'], 'altura': alto}, _frena)], u)


def _pose_rival(clase: str, u: float) -> dict:
    """El defensor: en la gambeta se tira y pasa de largo; en el contragolpe corre detrás y no llega."""
    if clase == 'cruzado':
        return _entre_poses([(0, corriendo(.62), _suave), (.25, corriendo(.92), _suave), (.55, POSES['barrida'], _frena), (1, POSES['barrida'], _suave)], u)
    return _entre_poses([(i * .1, corriendo(.7 + i * .24, bo=.6), _suave) for i in range(11)], u)


def _festejo(p: dict) -> tuple:
    gesto, a, b = FESTEJOS[p['n'] % len(FESTEJOS)]
    return POSES[gesto], a, b


def _pose_festejo(p: dict, ms: float) -> tuple:
    """(pose, cuánto le falta para llegar a su sitio de 1 a 0) a `ms` de empezar a entrar."""
    k = p['k']
    if p['clase'] == 'contra':                             # el que se la metió solo no celebra
        u, z = _01(ms / (520 * k)), .5 + .5 * math.sin(ms / (620 * k) * math.pi - math.pi / 2)
        if ms < 520 * k:
            return E.intermedia(POSES['camina'], POSES['lamento'], _suave(u)), 1 - _frena(u)
        return E.intermedia(POSES['lamento'], LAMENTO2, _suave(z)), 0.0
    gesto, a, b = _festejo(p)
    corre, sube, cae = 620 * k, 260 * k, 260 * k
    if ms < corre:
        u = ms / corre
        return corriendo(.35 + u * 1.55, bo=1, ca=-6, to=16 - 8 * u), 1 - _frena(u)
    ms -= corre
    if ms < sube:
        return E.intermedia(corriendo(.90, bo=1, ca=-6, to=8), gesto, _frena(ms / sube)), 0.0
    ms -= sube
    if ms < cae:
        return E.intermedia(gesto, a, _suave(ms / cae)), 0.0
    z = .5 - .5 * math.cos((ms - cae) / (330 * max(.7, k)) * math.pi)
    return E.intermedia(a, b, z), 0.0


# ════════════════════════════════════════════════════════════ lo que se pinta una vez
_capas: dict = {}                       # aparte de las de manga.py, que se vacían todas juntas: en pleno gol se notaría


def _capa(clave: tuple, crear):
    s = _capas.get(clave)
    if s is None:
        while len(_capas) > 90:
            _capas.pop(next(iter(_capas)), None)
        s = _capas[clave] = crear()
    return s


def _barrio(c, w: int, talla: str) -> list:
    """Detrás de las gradas bajas: árboles, casas y postes de luz. Devuelve los tramos con gente."""
    c.poli([(0, 0), (w, 0), (w, 420), (0, 420)], 246)
    for i in range(17):                                          # los árboles
        x, y, r = 40 + i * 142 + ruido(i) * 60, 214 + ruido(i + 40) * 50, 62 + ruido(i + 80) * 40
        c.poli([(x - 9, y), (x + 9, y), (x + 13, 410), (x - 13, 410)], 130)
        for dx, dy, k in ((-.62, .22, .7), (.62, .2, .72), (0, -.28, .86), (0, .3, .8)):
            c.elipse(x + dx * r, y + dy * r, r * k, r * k * .86, (206, 214, 198)[i % 3])
    for i, x in enumerate((240, 860, 1500, 2060)):               # las casas
        a = 150 + (i % 2) * 50
        c.poli([(x, 280), (x + a, 280), (x + a, 420), (x, 420)], 232)
        c.poli([(x - 14, 284), (x + a / 2, 236), (x + a + 14, 284)], 178)
        c.linea((x - 14, 284), (x + a / 2, 236), 90, 4)
        c.linea((x + a / 2, 236), (x + a + 14, 284), 90, 4)
        c.poli([(x + 24, 306), (x + 60, 306), (x + 60, 344), (x + 24, 344)], 150)
    for x in (120, 760, 1400, 2180):                             # las luces
        for q in (-7, 7):
            c.linea((x + q, 96), (x + q * 1.8, 410), 110, 4)
        c.poli([(x - 46, 62), (x + 46, 62), (x + 46, 104), (x - 46, 104)], 84)
        for k in range(8):
            c.elipse(x - 33 + (k % 4) * 22, 73 + k // 4 * 20, 8, 8, PAPEL)
    if talla == 'm':
        return [(0, w)]
    for i in range(w // 60 + 1):                                 # la malla
        c.linea((i * 60, 326), (i * 60, 410), 120, 4)
    for y in (328, 366):
        c.linea((0, y), (w, y), 140, 3)
    return [(330, 1090), (1330, 2010)]


def _fondo(talla: str = '') -> pygame.Surface:
    """La tribuna y la cancha, más anchas que la pantalla: la cámara las recorre. `talla`: la del estadio (fondos.py)."""
    def crear():
        w = 2300
        c = Y.Tinta((w, H), (1, 0, 0, 1, 0, 0), 14, 3)
        c.s.fill((236, 236, 236))
        tramos = _barrio(c, w, talla) if talla else [(-99, w + 99)]
        desde = {'m': 3, 'p': 3}.get(talla, 0)
        if talla:
            alto = 66 * desde + 40
            for x0, x1 in tramos:
                c.poli([(x0, alto), (x1, alto), (x1, 410), (x0, 410)], 222)
                c.linea((x0, alto), (x1, alto), TINTA, 6)
                if talla == 'p':                                 # el techito de zinc
                    for k in range(6):
                        c.linea((x0 + (x1 - x0) * k / 5, alto), (x0 + (x1 - x0) * k / 5, alto - 74), 60, 6)
                    c.poli([(x0 - 26, alto - 66), (x1 + 26, alto - 66), (x1 + 6, alto - 92), (x0 - 6, alto - 92)], 176)
                    c.linea((x0 - 26, alto - 66), (x1 + 26, alto - 66), TINTA, 5)
        for f in range(desde, 5):
            for i in range(44):
                x, y, s = i * 56 + (f % 2) * 28, 90 + f * 66, ruido(i + f * 71)
                if not any(x0 + 30 < x < x1 - 30 for x0, x1 in tramos):
                    continue
                g = (150, 172, 198, 184)[int(s * 4)]
                c.poli([(x - 26, y + 76), (x - 19, y + 8 - s * 10), (x + 19, y + 8 - s * 10), (x + 26, y + 76)], g)
                c.elipse(x, y - 8 - s * 12, 14, 16, g)
                if s > .72:
                    c.linea((x - 14, y + 8), (x - 26, y - 46), g, 9)
                    c.linea((x + 14, y + 8), (x + 28, y - 42), g, 9)
        c.poli([(0, 404), (w, 404), (w, 474), (0, 474)], PAPEL)
        for i in range(12):
            c.poli([(i * 200 + 10, 416), (i * 200 + 186, 416), (i * 200 + 186, 462), (i * 200 + 10, 462)], 30 if i % 2 else 214)
        c.linea((0, 404), (w, 404), TINTA, 5)
        c.poli([(0, 474), (w, 474), (w, H), (0, H)], 246)
        for i in range(-2, 14):
            c.poli([(i * 260, 474), (i * 260 + 120, 474), (i * 260 + 70, H), (i * 260 - 110, H)], 226)
        c.linea((0, 474), (w, 474), TINTA, 5)
        for i in range(90):
            u = ruido(i + 290)
            x, y = ruido(i + 100) * w, 490 + u * 220
            c.linea((x, y), (x + 14 + ruido(i) * 40, y - 2), 150, 2 + u * 2)
        return c.s.convert()
    return _capa(('fondo', talla), crear)


def _bola() -> pygame.Surface:
    def crear():
        c = Y.Tinta((280, 280), (2, 0, 0, 2, 140, 140))
        Y.balon(c, 0, 0, 62)
        return pygame.transform.smoothscale(Y.filo(c.s, 8), (140, 140))
    return _capa(('balon'), crear)


def _personas(p: dict, reparto) -> tuple:
    """(el que marcó, el arquero) ya vestidos."""
    a = reparto.de(*p['a']) if p.get('a') else None
    g = reparto.de(p['portero'][0], p['portero'][1], True) if p.get('portero') else None
    if p.get('fondo') is None:
        return a, g
    from alpha_football.ui.momentos_color import persona         # con el fondo a color, la gente también
    return a and persona(a), g and persona(g)


def preparar(p: dict, reparto) -> None:
    """Pinta las piezas de los dos muñecos y los fondos: es lo que tarda."""
    a, g = _personas(p, reparto)
    if a is not None:
        m = marioneta.de(a)
        marioneta.de(a, p['clase'] in AL_REVES).preparar([_entre_poses(_de_clase(p['clase']), i / 40) for i in range(41)])
        m.preparar([_pose_festejo(p, i * 1000 / 45 * p['k'])[0] for i in range(110)])
    if g is not None:
        marioneta.de(g, True).preparar([_pose_vuelo(p['clase'], i / 24) for i in range(25)])
    if p.get('rival'):
        marioneta.de(reparto.de(*p['rival'])).preparar([_pose_rival(p['clase'], i / 24) for i in range(25)])
    p['talla'] = getattr(reparto, 'talla', '')
    _fondo(p['talla']), _bola(), GR.preparar(p), _fila_barrera(p, reparto)


# ════════════════════════════════════════════════════════════ piezas de cada cuadro
def _poli(s, pts, color) -> None:
    pygame.draw.polygon(s, color, pts)


def _rayos(s, x, y, color, cuantos, desde, giro, ancho=1.0, largo=1500) -> None:
    for i in range(cuantos):
        a = (i + ruido(i + 5) * .6) * math.tau / cuantos + giro
        g, d = (.014 + ruido(i + 28) * .036) * ancho, desde * (.8 + ruido(i + 10) * .8)
        _poli(s, [(x + math.cos(a) * d, y + math.sin(a) * d), (x + math.cos(a - g) * largo, y + math.sin(a - g) * largo),
                  (x + math.cos(a + g) * largo, y + math.sin(a + g) * largo)], color)


def _rafagas(s, fuerza: float, t: float, color) -> None:
    """Líneas de velocidad que cruzan la pantalla de derecha a izquierda."""
    if fuerza <= .02:
        return
    for i in range(22):
        v, largo = 1.6 + ruido(i + 3) * 2.4, (160 + ruido(i + 40) * 620) * fuerza
        x = W + 300 - (ruido(i * 3 + 1) * 1900 + t * v) % 2200
        y, g = ruido(i + 9) * 600 - 10, 1 + (1.5 + ruido(i + 80) * 4) * fuerza
        _poli(s, [(x, y), (x + largo, y - g), (x + largo * 1.04, y), (x + largo, y + g)], color)


def _estrella(s, x, y, r, color, puntas=15, giro=0.0, borde=0) -> None:
    pts = []
    for i in range(puntas * 2):
        a = i * math.pi / puntas + giro
        k = (.82 + ruido(i + 16) * .4) if i % 2 == 0 else .55
        pts.append((x + math.cos(a) * r * k, y + math.sin(a) * r * k))
    _poli(s, pts, color)
    if borde:
        pygame.draw.lines(s, TINTA, True, pts, borde)


def _gotas(s, x, y, t: float, color, semilla=0, cuantas=26, fuerza=1.0) -> None:
    """Salpicadura de tinta desde (x, y); `t`: de 0 a 1."""
    if not 0 < t < 1:
        return
    d = _frena(t)
    for i in range(cuantas):
        a, v = ruido(i + semilla) * math.tau, (160 + ruido(i + semilla + 30) * 560) * fuerza
        r = (5 + ruido(i + semilla + 60) * 20) * (1 - t) ** .7
        if r > 1:
            px, py = x + math.cos(a) * v * d, y + math.sin(a) * v * d + 260 * t * t
            pygame.draw.circle(s, color, (px, py), r)
            pygame.draw.circle(s, color, (px - math.cos(a) * r, py - math.sin(a) * r), r * .6)


def lluvia(s, rect, ms: float, cuantas: int = 70, suelo: Optional[int] = None) -> None:
    """Aguacero sobre `rect`: hilos inclinados y, si hay `suelo` (y), aros donde pegan las gotas."""
    r, antes = pygame.Rect(rect), s.get_clip()
    s.set_clip(r.clip(antes))
    alto, k = r.height + 160, r.height / 420
    for i in range(cuantas):
        largo = (34 + ruido(i + 9) * 46) * max(.7, min(1.5, k))
        y = r.y - 80 + (ruido(i + 40) * alto + ms * (.8 + ruido(i + 5) * .5) * max(.8, k)) % alto
        x = r.x + ruido(i + 77) * (r.width + 160) - (y - r.y) * .3
        pygame.draw.line(s, TINTA if i % 3 else PAPEL, (x, y), (x - largo * .32, y + largo), 2)
    if suelo is not None:
        for i in range(round(r.width / 120)):
            u = (ms / 520 + ruido(i + 3)) % 1
            pygame.draw.ellipse(s, (110, 110, 110), (r.x + 50 + i * 124 - 34 * u, suelo + ruido(i + 60) * 20 - 8 * u, 68 * u + 2, 16 * u + 2), 2)
    s.set_clip(antes)


def _red(s, cx: float, z: float, golpe: tuple, infla: float, color) -> None:
    """El arco de frente; la red se hunde donde pega el balón."""
    x0, x1, y0, y1 = cx - 520 * z, cx + 520 * z, PISO - 560 * z, PISO
    if x0 > W + 60 or x1 < -60:
        return
    porteria.pintar(s, x0, x1, y0, y1, 30 * z, golpe, infla, color)


def _balon(s, x, y, r, giro) -> None:
    img = pygame.transform.rotozoom(_bola(), -giro, r / 62)
    s.blit(img, img.get_rect(center=(round(x), round(y))))


def _sombra(s, x, r) -> None:
    pygame.draw.ellipse(s, (120, 120, 120), (x - r, PISO - 8, r * 2, 20))
    pygame.draw.ellipse(s, TINTA, (x - r * .7, PISO - 3, r * 1.4, 10))


def _fila_barrera(p: dict, reparto) -> list:
    """Los rivales de la barrera, ya dibujados y con las manos donde duele."""
    r = []
    for j, lado in p['barrera']:
        quien = reparto.de(j, lado, False)
        r.append(_capa(('barrera', quien.clave), lambda q=quien: V.figura(q, 'muestra', 460, espejo=True)))
    return r


def _barrera(s, ver, z: float, salta: float, imagenes: list) -> None:
    for i, img in enumerate(imagenes):
        x, y = ver(1090 + i * 128, 0)[0], PISO + 6 - 64 * salta * (1 - .22 * i)
        if -160 < x < W + 160:
            r = pygame.transform.rotozoom(img, 0, z * 1.36)
            s.blit(r, r.get_rect(midbottom=(round(x), round(y))))


# ════════════════════════════════════════════════════════════ los tiempos
def _jugada(s, p: dict, personas: tuple, reparto, ms: float) -> tuple:
    """Anticipación, vuelo e impacto en un solo mundo que la cámara recorre. Devuelve dónde está el balón en la pantalla."""
    antes, vuelo, impacto = p['tiempos'][:3]
    clase, (a, g) = p['clase'], personas
    u = _01(ms / antes)
    pega = antes * GOLPE
    v = _01((ms - pega) / (antes - pega + vuelo))                       # el balón, desde que le pegan hasta la red
    dentro = max(0.0, ms - antes - vuelo)
    alto = {'chilena': .7, 'cabezazo': .7, 'vaselina': .7, 'tijera': .7, 'escorpion': .7}.get(clase, .76)              # los que saltan necesitan más cielo
    z = alto + .08 * _suave(u / GOLPE) - (alto - .72) * _suave((v - .1) / .5) - .08 * _suave((v - .1) / .5)
    ida = _suave((v - .08) / .84)
    cam = _mix(DESDE.get(clase, X_REMATE) - 560 - 60 * (1 - _suave(u / GOLPE)), X_ARCO - 690, ida)
    s.blit(p.get('fondo') or _fondo(p.get('talla', '')), (-round(_01(cam / (X_ARCO - 690)) * 900 + 60), 0))
    _rafagas(s, max(.25 * _suave(u / GOLPE), math.sin(math.pi * _01(v)) ** .6 if 0 < v < 1 else 0), ms, TINTA)

    # de dónde sale el balón: de la parte del cuerpo que le pega
    pose = _entre_poses(_de_clase(clase), u)
    fig = marioneta.de(a, clase in AL_REVES) if a is not None else None
    xr = _x_remate(clase, u)
    if fig is not None:
        h = fig.huesos(_entre_poses(_de_clase(clase), GOLPE), _x_remate(clase, GOLPE), PISO, 1.0)
        q = h[_CON.get(clase, 'suela1')]
        q = q if clase in ('cabezazo', 'palomita', 'pecho') else q[0 if clase in _TALON else 1]
    else:
        q = (DESDE.get(clase, X_REMATE) + 80, PISO - 120)
    b0 = (q[0] + _PEGA[clase][0], q[1] + _PEGA[clase][1])
    meta = (X_ARCO + ENTRA[clase][0], ENTRA[clase][1])
    arco = ARCO.get(clase, 90)
    poste = (X_ARCO + 505, 300)

    def vuela(w):
        """Por dónde va la pelota de 0 (el golpe) a 1 (la red)."""
        if clase == 'palo':                                            # al poste, y del poste adentro
            if w < PALO_V:
                t = w / PALO_V
                return _mix(b0[0], poste[0], t), _mix(b0[1], poste[1], t) - arco * 2 * t * (1 - t)
            t = (w - PALO_V) / (1 - PALO_V)
            return _mix(poste[0], meta[0], t), _mix(poste[1], meta[1], t)
        if clase == 'regate':                                          # rueda mansa hasta la red
            return _mix(b0[0], meta[0], w), _mix(b0[1], PISO - 40, _01(w * 5)) + (meta[1] - PISO + 40) * w
        if clase == 'trivela':                                         # sale abierta, como para irse por el otro palo, y se devuelve
            return _mix(b0[0], meta[0], w) + 300 * math.sin(math.pi * w) * w, _mix(b0[1], meta[1], w) - 330 * math.sin(math.pi * w ** .8) * (1 - .5 * w)
        return _mix(b0[0], meta[0], w), _mix(b0[1], meta[1], w) - arco * 2 * w * (1 - w)
    if v <= 0:                                                         # viene (o espera quieto)
        k = _01(u / GOLPE)
        if clase in EN_LOS_PIES:                                       # la lleva: pegada al pie, un toque por zancada
            bx = _mix(xr + 96 + 26 * abs(math.sin(k * 9)), b0[0], _suave((k - .7) / .3))
            by = _mix(PISO - 40, b0[1], _acelera((k - .86) / .14))
        elif clase in ('penal', 'panenka', 'libre', 'remate', 'contra', 'palo', 'angulo', 'lejos', 'rincon', 'trivela'):
            quieto = (b0[0], PISO - 40)
            sube = _acelera((k - .86) / .14)
            bx, by = (quieto[0] if clase != 'contra' else _mix(b0[0] + 620, b0[0], k)), _mix(quieto[1], b0[1], sube)
        elif clase in VIENE:                                           # le llega por detrás
            dx, dy = VIENE[clase]
            if clase == 'taconazo':
                dy = PISO - 40 - b0[1]                                # viene rodando, hasta que alza el talón
            bx, by = b0[0] + dx * (1 - k), b0[1] + dy * (1 - k) - (240 if clase == 'escorpion' else 0) * k * (1 - k)
        else:
            bx = b0[0] + 620 * (1 - k)                                 # el centro viene de frente
            by = b0[1] + {'volea': -300, 'empujada': -40, 'palomita': -190, 'tijera': -260, 'pecho': -170}.get(clase, 90) * (1 - k) - 120 * k * (1 - k)
    else:
        w = v if clase != 'libre' else _mix(v, _suave(v), .4)
        bx, by = vuela(w)
    asienta = _frena(dentro / max(1, impacto * .9))
    if dentro:
        bx, by = meta[0] + 34 * asienta, min(PISO - 34, meta[1] + 70 * asienta ** 2)

    def ver(x, y):                                                      # del mundo a la pantalla, con el suelo quieto
        return W / 2 + (x - cam - W / 2) * z, PISO + (y - PISO) * z
    fuera = 640 * _suave((v - .3) / .6)                                 # el que ya remató sale del todo del cuadro: nadie queda a medias
    px, py = ver(bx, by)
    infla = 0.0
    if dentro:
        t = dentro / (260 * p['k'])
        infla = 1.25 * math.exp(-t * .9) * math.cos(t * 2.2) + .35 * asienta
    if v > .12:
        if dentro:
            _estrella(s, px, py, 420 * _rebote(dentro / (170 * p['k'])), _telon(p)[0], 15, .1, 7)
        _red(s, ver(X_ARCO, 0)[0], z, (px, py), infla, (150, 150, 150) if not dentro else TINTA)
    if clase == 'libre':
        _barrera(s, ver, z, math.sin(math.pi * _01(v * 2.2)), _fila_barrera(p, reparto))
    if g is not None and (v > .1 or clase in ('vaselina', 'regate')):
        if clase in ('vaselina', 'regate'):                             # sale a achicar mientras el otro llega
            du = _01(.62 * _01((u / GOLPE - .35) / .65) + .38 * v) if v < 1 else 1
            lejos, cerca = (1700, 1330) if clase == 'vaselina' else (1420, 800)
            gx, gy = ver(_mix(lejos, cerca, _suave(du / .6)), PISO)
        else:
            du = _01((v - (.05 if clase in ('penal', 'panenka') else .3)) / .7) * .86 + .14 * asienta
            tira = {'penal': -60, 'panenka': -230, 'rincon': 150}.get(clase, -40)            # hacia dónde se juega el arquero
            gx, gy = ver(X_ARCO + tira - 200 * _frena(du), PISO)
        gx -= fuera if clase == 'regate' else 0
        marioneta.de(g, True).dibujar(s, _pose_vuelo(clase, du), gx + 30, gy, z * .95)
    if p.get('rival'):
        r = _01(ms / (antes + vuelo * .6))
        x = _mix(DESDE[clase] - 330, DESDE[clase] - 60, _frena(r / .55)) if clase == 'cruzado' else xr - _mix(210, 380, _suave(r))
        x, y = ver(x, PISO)
        x -= fuera
        if -500 < x < W + 500:
            _sombra(s, x, 110 * z)
            marioneta.de(reparto.de(*p['rival'])).dibujar(s, _pose_rival(clase, r), x, y - 14 * z, z * .94)
    if fig is not None:
        fx, fy = ver(xr, PISO)
        fx -= fuera
        if -500 < fx < W + 500:
            _sombra(s, fx, 120 * z)
            fig.dibujar(s, pose, fx, fy, z)
    if 0 < v < 1:                                                       # la estela, de la cola a la punta
        cola = max(0.0, v - .2)
        if clase == 'trivela':                                          # el efecto, dibujado: la cola se dobla con la pelota
            pts = [ver(*vuela(_mix(max(0.0, v - .6), v, i / 16))) for i in range(17)]
            pygame.draw.lines(s, PAPEL, False, pts, 15)
            pygame.draw.lines(s, ROJO, False, pts, 8)
        if clase == 'palo' and v > PALO_V:
            cola = max(cola, PALO_V)
        qx, qy = ver(*vuela(cola))
        dx, dy = px - qx, py - qy
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d * 34 * z, dx / d * 34 * z
        _poli(s, [(qx, qy), (px + nx, py + ny), (px - nx, py - ny)], PAPEL)
        _poli(s, [(qx, qy), (px + nx * .7, py + ny * .7), (px - nx * .7, py - ny * .7)], TINTA)
    tras = (ms - pega) / (190 * p['k'])
    if 0 <= tras < 1:                                                   # el chasquido del golpe
        cx, cy = ver(*b0)
        r = 230 * _rebote(tras * 1.6) * (1 - _acelera(tras))
        if r > 8:
            _estrella(s, cx, cy, r, PAPEL, 12, .2, 6)
    if clase == 'palo' and v >= PALO_V and (ms - pega) / (antes - pega + vuelo) < PALO_V + .5:      # ¡toc!: el palo
        toc = ((ms - pega) / (antes - pega + vuelo) - PALO_V) / .5
        _estrella(s, *ver(*poste), 200 * _rebote(toc * 1.6) * (1 - _acelera(toc)) + 2, PAPEL, 11, .4, 6)
    _balon(s, px, py, 46 * z * (1 + .1 * math.sin(ms / 90)) if v <= 0 else 48 * z, ms * (.9 if v > 0 else .25))
    if dentro:
        _gotas(s, px, py, dentro / (700 * p['k']), TINTA, 7)
    return px, py


def _telon(p: dict) -> tuple:
    """(color de fondo, color de los rayos) del festejo."""
    if p['clase'] == 'contra':                             # gris: aquí nadie se luce
        return (196, 196, 196), TINTA
    return (TINTA, (70, 70, 70)) if p['tono'] == 'rival' else (ROJO, TINTA)


def _celebra(s, p: dict, personas: tuple, equipos: tuple, reparto, ms: float, origen: tuple, quieto: bool = False) -> None:
    """El grito y el festejo; `ms` desde que la mancha del impacto empieza a llenar la pantalla."""
    k, grito = p['k'], p['tiempos'][3]
    fondo, raya = _telon(p)
    llena = _acelera(ms / (300 * k)) if ms < 300 * k else 1.0
    if llena < 1:
        _estrella(s, *origen, 380 + 2200 * llena, fondo, 15, .1 + llena * .5, 7)
    else:
        s.fill(fondo)
    if ms > 200 * k:
        abre = _frena((ms - 200 * k) / (420 * k))
        cx, cy = _mix(640, 420, _suave((ms - grito * .6) / (500 * k))), 330
        if p['tono'] != 'rival':
            _rayos(s, cx, cy, raya, 30, _mix(1300, 420, abre), ms / 5200, 1.0 if p['tono'] != 'epico' else 1.35)

    if p['tono'] in ('normal', 'epico', 'corto') and p['clase'] != 'contra' and ms > 260 * k:
        _papelitos(s, ms - 260 * k, 34 if p['tono'] != 'epico' else 60, reparto.fichas[p['lado']])

    if p.get('lluvia') and llena >= 1:
        lluvia(s, (0, 0, W, H), ms, 60)

    # el grito sale de la red, llena la página y luego se corre para dejarle sitio al que marcó
    letreros = GR.rotulos(p, SELLOS)
    GR.dibujar(s, p, ms, origen, _suave((ms - grito * .62) / (420 * k)), len(letreros), quieto)
    t_fig = ms - grito * .55
    if personas[0] is not None and t_fig > 0:
        pose, falta = _pose_festejo(p, t_fig)
        x = 330 - 620 * falta if p['clase'] != 'contra' else 330 - 420 * falta
        fig, z = marioneta.de(personas[0]), .80 + .04 * _suave(t_fig / (2600 * k))
        if p['momento'] not in ('rival', 'contra', 'contra_rival') and not falta:
            GR.boca(s, fig.huesos(pose, x, 640, z)['cara'], 0 if quieto else ms, GR.aliento(ms, grito + p['tiempos'][4]))
        fig.dibujar(s, pose, x, 640, z)
    if p.get('a') and p['tono'] != 'rival' and p['clase'] != 'contra' and not quieto:
        j = p['a'][0]
        GR.apellido(s, p, str(getattr(j, 'apellido', '') or getattr(j, 'nombre_completo', '') or '').upper(), ms, origen)

    # sello y lema, a la derecha
    y, t = GR.caja_final(len(letreros)).bottom + 18, ms - grito * 1.02
    for texto, color, letra in letreros:
        if t > 0:
            ancho = M.fuente(46, 'titulo').size(texto)[0] + 60
            x = 866 - ancho // 2 + round((1 - _rebote(t / (320 * k))) * 700)
            M.tira(s, (x, y, ancho, 58), TINTA if color == PAPEL else PAPEL, 18)
            M.tira(s, (x + 5, y + 5, ancho - 10, 48), color, 16)
            M.texto(s, texto, (x + ancho // 2, y + 32), 46, 'titulo', letra, 'center')
            y += 68
            t -= 140 * k
    _banda(s, p, equipos, reparto, ms - grito * .8)


def _papelitos(s, ms: float, cuantos: int, ficha: dict) -> None:
    """Caen papelitos de los colores del club."""
    colores = (PAPEL, tuple(ficha['principal']), tuple(ficha['secundario']), TINTA)
    for i in range(cuantos):
        v = .16 + ruido(i + 3) * .2
        y = -30 - ruido(i + 60) * 420 + ms * v
        if -20 < y < 600:
            x = ruido(i + 11) * W + math.sin(ms / 420 + i) * 26
            g, r = ms / 260 + i, 6 + ruido(i + 90) * 7
            c, n = math.cos(g) * r, math.sin(g) * r
            pts = [(x + c, y + n), (x - n * .5, y + c * .5), (x - c, y - n), (x + n * .5, y - c * .5)]
            _poli(s, pts, colores[i % 4])
            pygame.draw.lines(s, TINTA, True, pts, 1)


def _banda(s, p: dict, equipos: tuple, reparto, ms: float) -> None:
    """Quién, cuándo, con quién y el número que cambia."""
    if ms <= 0:
        return
    k = p['k']
    dy = round((1 - _rebote(ms / (340 * k))) * 170)
    M.poligono(s, [(0, 566 + dy), (W, 544 + dy), (W, H + 60), (0, H + 60)], PAPEL)
    M.poligono(s, [(0, 577 + dy), (W, 555 + dy), (W, H + 60), (0, H + 60)], TINTA)
    j, lado = p['a'] if p.get('a') else (None, p['lado'])
    eq = equipos[0] if lado == 'l' else equipos[1]
    nombre_eq = getattr(eq, 'corto', None) or getattr(eq, 'nombre', '')
    esc = V.insignia(eq, 100)
    s.blit(esc, (28, 594 + dy))
    x = 142
    num = reparto.dorsal(j, lado) if j is not None else ''
    if num:
        z = M.texto(s, num, (x, 632 + dy), 92, 'titulo', M.GRIS_CLARO, 'midleft')
        x = z.right + 18
    M.texto(s, getattr(j, 'nombre_completo', '') or nombre_eq, (x, 626 + dy), 62, 'titulo', PAPEL, 'midleft', 900 - x, 30)
    asis = p.get('asistente')
    m = p['minuto']
    partes = [nombre_eq, "en la tanda" if p.get('en_tanda') else f"minuto {RJ.texto(m)}"]
    if p['clase'] == 'contra':
        partes.append("en contra")
    elif asis is not None:
        partes.append(f"asistencia de {getattr(asis, 'apellido', '') or getattr(asis, 'nombre_completo', '')}")
    M.texto(s, " · ".join(partes), (x + 2, 676 + dy), 22, 'negrita', M.GRIS_CLARO, 'midleft', 900 - x, 15)

    # el marcador: el número del que anota rueda hacia arriba
    t = _rebote((ms - 420 * k) / (380 * k)) if ms > 420 * k else 0.0
    cy = 640 + dy
    M.texto(s, "-", (1088, cy + 2), 90, 'titulo', PAPEL, 'center')
    for i, xx in enumerate((996, 1180)):
        viejo, nuevo = p['antes'][i], p['despues'][i]
        caja = pygame.Rect(xx - 58, 586 + dy, 116, 114)
        if viejo == nuevo:
            M.texto(s, nuevo, (xx, cy + 4), 112, 'titulo', PAPEL, 'center', 124)
            continue
        clip = s.get_clip()
        s.set_clip(caja.clip(clip))
        if ms > 420 * k:
            pygame.draw.rect(s, PAPEL, caja)
        c = TINTA if ms > 420 * k else PAPEL
        M.texto(s, viejo, (xx, round(cy + 4 - 122 * t)), 112, 'titulo', c, 'center', 124)
        if t:
            M.texto(s, nuevo, (xx, round(cy + 126 - 122 * t)), 112, 'titulo', c, 'center', 124)
        s.set_clip(clip)


# ════════════════════════════════════════════════════════════ el cuadro
_LIENZO: dict = {'s': None, 'fin': None}


def _reloj(p: dict, ms: float) -> tuple:
    """(instante contado sin los congelados, 0 a 1 de cuánto sacude). El golpe del pie y el de la red paran el tiempo."""
    antes, vuelo = p['tiempos'][:2]
    c = MS_CONGELA if p['tono'] != 'corto' else MS_CONGELA * .7
    sacude = 0.0
    for cuando, fuerza in ((antes * GOLPE, .35), (antes + vuelo, 1.0 if p['tono'] != 'rival' else .6)):
        if ms >= cuando:
            parado = min(c, ms - cuando)
            sacude = max(sacude, fuerza * (1 - _01((ms - cuando) / (380 * p['k']))) ** 2)
            ms -= parado
    return ms, sacude


def _escena(s, p: dict, personas: tuple, equipos: tuple, reparto, ms: float, quieto: bool = False) -> None:
    antes, vuelo, impacto = p['tiempos'][:3]
    corte = antes + vuelo + impacto
    t, sacude = _reloj(p, ms)
    if t < corte + 300 * p['k']:
        origen = p['red'] = _jugada(s, p, personas, reparto, min(t, corte))
        if p.get('lluvia'):
            lluvia(s, (0, 0, W, H), ms, 90, round(PISO) + 10)
    else:
        origen = p.get('red', (640, 330))
    if t >= corte:
        _celebra(s, p, personas, equipos, reparto, t - corte, origen, quieto)
    if sacude > .02:
        dx, dy = math.sin(ms * .11) * 20 * sacude, math.cos(ms * .147) * 13 * sacude
        s.scroll(round(dx), round(dy))


def dibujar(screen, p: dict, reparto, equipos: tuple, ms: float, animada: bool = True) -> None:
    p.setdefault('talla', getattr(reparto, 'talla', ''))
    personas = _personas(p, reparto)
    k, total = p['k'], sum(p['tiempos'])
    if not se_mueve(animada):
        _escena(screen, p, personas, equipos, reparto, total - 1, True)
        return
    entra, sale = MS_ENTRA * k, MS_SALE * k
    if ms >= p['ms'] - sale:                                            # el último cuadro se va de lado y deja ver el partido
        if _LIENZO['s'] is None:
            _LIENZO['s'] = pygame.Surface((W, H)).convert()
        if _LIENZO['fin'] != id(p):
            _escena(_LIENZO['s'], p, personas, equipos, reparto, p['ms'] - sale)
            _LIENZO['fin'] = id(p)
        u = _acelera((ms - p['ms'] + sale) / sale) ** .6
        x = -round((W + 160) * u)
        screen.blit(_LIENZO['s'], (x, 0))
        _poli(screen, [(x + W, 0), (x + W + 150, 0), (x + W + 50, H), (x + W, H)], TINTA)
        return
    if ms >= entra / 2:
        _escena(screen, p, personas, equipos, reparto, ms)
    if ms < entra:                                                      # una mancha de tinta cruza y detrás ya está la jugada
        u = ms / entra
        a, b = _frena(min(1, u * 2)) * (W + 260), _acelera(max(0, u * 2 - 1)) * (W + 260)
        _poli(screen, [(b - 160, 0), (a, 0), (a - 130, H), (b - 160, H)], TINTA)
