# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LA CHARLA DE VESTUARIO
En los partidos importantes, antes de salir y en el descanso, el técnico elige un tono. Cada jugador lo toma según cómo va el partido, su
ánimo y su carácter: sube o baja su moral, y el equipo ataca o defiende un poco mejor (o peor) durante un rato.

- TONOS: calmar, exigir, motivar.
- es_grande(estado, local, visitante, modo): ¿este partido merece charla? (clásicos, enemigos y MOTIVOS_GRANDES)
- dar(estado, ctx, lado, tono, momento, dif, favorito, minuto): la aplica al partido y cuenta qué pasó.
Repetir siempre el mismo tono cansa (datos_carrera['charlas']). Sin pygame.
"""
from __future__ import annotations

import logging
import random
import zlib
from typing import Optional

logger = logging.getLogger(__name__)

TONOS = ('calmar', 'exigir', 'motivar')
NOMBRE = {'calmar': "Calmar", 'exigir': "Exigir", 'motivar': "Motivar"}
PARA_QUE = {'calmar': "Baja los nervios. El equipo se ordena atrás.",
            'exigir': "Aprieta a los que pueden más. Al que viene bajo de ánimo le cae mal.",
            'motivar': "Los levanta. El equipo sale a buscarlo."}
MINUTOS = 25                    # cuánto se nota en la cancha
TOPE_EFECTO = .06               # ±6 % como mucho
POR_PUNTO = .02                 # cada punto de reacción media del equipo
MORAL_MAX = 5
CANSA = 3                       # desde cuántas seguidas con el mismo tono pierde fuerza
MOTIVOS_GRANDES = {'copa_final', 'copa_semi', 'clasico', 'titulo', 'titulo_cerca', 'descenso', 'vuelta_remontada', 'vuelta_ventaja',
                   'vuelta_igualada', 'grupos_milagro', 'rival_directo'}

# qué tan bien cae cada tono en cada situación (en puntos de moral)
_CAE = {'previa_favorito': {'calmar': 0, 'exigir': 2, 'motivar': 1}, 'previa': {'calmar': 1, 'exigir': 0, 'motivar': 2},
        'previa_chico': {'calmar': 2, 'exigir': -1, 'motivar': 3},
        'ganando_facil': {'calmar': 1, 'exigir': 2, 'motivar': 0}, 'ganando': {'calmar': 2, 'exigir': 1, 'motivar': 1},
        'empate_favorito': {'calmar': 0, 'exigir': 2, 'motivar': 1}, 'empate': {'calmar': 1, 'exigir': 0, 'motivar': 2},
        'perdiendo_favorito': {'calmar': -1, 'exigir': 3, 'motivar': 1}, 'perdiendo': {'calmar': 1, 'exigir': 0, 'motivar': 3},
        'goleados_favorito': {'calmar': 0, 'exigir': 2, 'motivar': 0}, 'goleados': {'calmar': 2, 'exigir': -2, 'motivar': 1}}

FRASES = {
    'previa': {'calmar': ("Respiren. Es una cancha y once tipos, igual que siempre.", "Hoy todos van a correr como locos. Nosotros, a pensar."),
               'exigir': ("Partidos como este son los que se recuerdan. No acepto medias tintas.", "El que no quiera estar aquí, que se quite el uniforme ya."),
               'motivar': ("Miren al de al lado. Con ese van a ganar hoy.", "Afuera hay gente que ahorró un mes para verlos. ¡Vamos por ellos!")},
    'ganando': {'calmar': ("Vamos bien. La pelota al piso y que corran ellos.", "Nada de regalos. Esto se termina en el noventa."),
                'exigir': ("¿Quién dijo que ya ganamos? Quiero otro gol.", "Al que se relaje lo saco. Ustedes verán."),
                'motivar': ("¡Así, así! ¡Otro tiempo igual y lo cerramos!", "¡Los tienen contra las cuerdas, no los suelten!")},
    'empate': {'calmar': ("Paciencia. El gol llega si no nos desordenamos.", "Tranquilos. Está para nosotros, pero sin afán."),
               'exigir': ("Están jugando a no perder. Eso no me sirve.", "Con lo que mostraron no alcanza. Quiero el doble."),
               'motivar': ("¡Están a un gol! ¡Uno solo!", "¡Ellos ya no dan más, se les nota! ¡A buscarlo!")},
    'perdiendo': {'calmar': ("Cabeza arriba. Quedan cuarenta y cinco minutos, es una vida.", "Un error lo tiene cualquiera. Orden y volvemos."),
                  'exigir': ("Eso de ahí afuera me dio vergüenza. Arréglenlo.", "¿Así quieren que los recuerden? ¡Salgan a jugar!"),
                  'motivar': ("¡He visto remontar cosas peores con equipos peores!", "¡Un gol y se les cae el estadio encima! ¡Vamos!")},
}
_LE_GUSTA = {'calmar': "salió más tranquilo", 'exigir': "aceptó el reto", 'motivar': "salió encendido"}
_LE_MOLESTA = {'calmar': "esperaba más sangre", 'exigir': "se tomó mal el regaño", 'motivar': "no le creyó nada"}


def _datos(estado: dict) -> dict:
    if estado.get('match_mode') == 'amistoso':                # un amistoso no deja huella en la carrera
        return {'ultimos': []}
    dc = estado.get('datos_carrera')
    if not isinstance(dc, dict):
        dc = estado['datos_carrera'] = {}
    d = dc.get('charlas')
    if not isinstance(d, dict):
        d = dc['charlas'] = {}
    d.setdefault('ultimos', [])
    return d


def es_grande(estado: dict, local, visitante, modo: str) -> bool:
    if modo == 'amistoso' or local is None or visitante is None:
        return False
    try:
        from alpha_football import prensa, rivalidades
        return bool(rivalidades.tipo(estado, local, visitante)) or prensa.motivo_partido(estado, local, visitante, modo) in MOTIVOS_GRANDES
    except Exception as e:
        logger.error(f"charla: no se pudo saber si el partido es grande: {e}")
        return False


def favorito(yo, rival) -> int:
    """1 si eres claramente mejor, -1 si es claramente mejor el rival, 0 si están parejos."""
    try:
        from alpha_football.market import nivel_club
        d = nivel_club(yo) - nivel_club(rival)
        return 1 if d >= 3 else -1 if d <= -3 else 0
    except Exception as e:
        logger.error(f"charla: no se pudo comparar a los equipos: {e}")
        return 0


def grupo(momento: str, dif: int) -> str:
    """De qué se habla: 'previa', 'ganando', 'empate' o 'perdiendo'."""
    return 'previa' if momento == 'previa' else 'ganando' if dif > 0 else 'perdiendo' if dif < 0 else 'empate'


def situacion(momento: str, dif: int, fav: int) -> str:
    if momento == 'previa':
        return {1: 'previa_favorito', 0: 'previa', -1: 'previa_chico'}[fav]
    if dif > 0:
        return 'ganando_facil' if dif >= 2 else 'ganando'
    base = 'empate' if dif == 0 else 'perdiendo' if dif == -1 else 'goleados'
    return base + ('_favorito' if fav == 1 else '')


def frase(momento: str, dif: int, tono: str, n: int = 0) -> str:
    fs = FRASES[grupo(momento, dif)][tono]
    return fs[n % len(fs)]


def caracter(j) -> str:
    """El tono que prefiere: sale de quién es, no cambia nunca."""
    return TONOS[zlib.crc32(f"charla|{getattr(j, 'nombre', '')}|{getattr(j, 'apellido', '')}".encode()) % 3]


def reaccion(j, tono: str, sit: str, cansado: bool = False, rng: Optional[random.Random] = None) -> int:
    """Los puntos de moral que le suma o le quita (-5 a 5)."""
    r = _CAE[sit][tono]
    moral, mental = int(getattr(j, 'moral', 70) or 70), int(getattr(j, 'mental', 65) or 65)
    r += 2 if caracter(j) == tono else 0
    if tono == 'exigir':
        r += -3 if moral < 45 else 1 if mental >= 78 else 0
    elif tono == 'calmar':
        r += 1 if int(getattr(j, 'edad', 25) or 25) <= 21 or moral < 45 else 0
    elif moral >= 90:                                         # ya viene por las nubes
        r -= 1
    if cansado:
        r -= 2
    r += (rng or random).choice((-1, 0, 0, 1))
    return max(-MORAL_MAX, min(MORAL_MAX, r))


def cansa(estado: dict, tono: str) -> bool:
    ultimos = _datos(estado)['ultimos'][-CANSA:]
    return len(ultimos) == CANSA and all(t == tono for t in ultimos)


def dar(estado: dict, ctx, lado: str, tono: str, momento: str, dif: int = 0, fav: int = 0, minuto: int = 0,
        rng: Optional[random.Random] = None) -> dict:
    """Aplica la charla. Devuelve {'tono', 'reacciones': [(jugador, puntos)], 'media', 'texto', 'factor', 'efecto'}."""
    from alpha_football.partido_ctx import clave
    sit, cansado = situacion(momento, dif, fav), cansa(estado, tono)
    lista = [(j, reaccion(j, tono, sit, cansado, rng)) for j in ctx.en_cancha.get(lado, [])]
    media = sum(r for _j, r in lista) / max(1, len(lista))
    for j, r in lista:
        if r:
            ctx.moral[clave(j)] = ctx.moral.get(clave(j), 0) + r
    f = max(-TOPE_EFECTO, min(TOPE_EFECTO, media * POR_PUNTO))
    donde = {'calmar': ('defensa',), 'motivar': ('ataque',), 'exigir': ('ataque', 'defensa')}[tono]
    parte = f / len(donde)
    if abs(f) >= .005:
        ctx.efectos += [(lado, d, 1 + parte, minuto + MINUTOS) for d in donde]
    d = _datos(estado)
    d['ultimos'] = (d['ultimos'] + [tono])[-CANSA:]
    if abs(f) < .005:
        efecto = "En la cancha no se nota."
    else:
        efecto = f"{' y '.join(donde).capitalize()} {parte * 100:+.0f} % durante {MINUTOS} minutos.".replace('+0 %', 'apenas mejor').replace('-0 %', 'apenas peor')
    texto = ("Ya se saben esa charla de memoria." if cansado and media < 2 else "El vestuario salió hecho un volcán." if media >= 3 else
             "La charla cayó bien." if media >= 1 else "Unos asintieron, otros miraron el piso." if media > -1 else "Se hizo un silencio feo.")
    return {'tono': tono, 'reacciones': sorted(lista, key=lambda x: -x[1]), 'media': media, 'texto': texto, 'factor': 1 + f, 'efecto': efecto}


def previa(estado: dict, lado: str, once: list, tono: str, fav: int, rng: Optional[random.Random] = None) -> dict:
    """La charla antes de salir: todavía no hay partido, así que queda guardada hasta `aplicar_previa`."""
    from types import SimpleNamespace
    ctx = SimpleNamespace(en_cancha={lado: list(once)}, moral={}, efectos=[])
    r = dar(estado, ctx, lado, tono, 'previa', 0, fav, 0, rng)
    estado['charla_previa'] = {'moral': ctx.moral, 'efectos': ctx.efectos}
    return r


def aplicar_previa(estado: dict, ctx) -> None:
    """Le pasa al partido lo que dejó la charla de antes de salir (una sola vez)."""
    d = estado.pop('charla_previa', None)
    if d and ctx is not None:
        for k, v in d['moral'].items():
            ctx.moral[k] = ctx.moral.get(k, 0) + v
        ctx.efectos += d['efectos']


def que_dijo(j, tono: str, r: int) -> str:
    return _LE_GUSTA[tono] if r > 0 else _LE_MOLESTA[tono] if r < 0 else "ni fu ni fa"
