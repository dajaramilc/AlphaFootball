# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LO QUE SE VE DEL PARTIDO EN VIVO
Dibuja el marcador, la viñeta de la jugada, el relato, las estadísticas, la página del gol, el descanso y las ventanas
(rival, cambio por lesión, penales). No decide nada: match_screen.py lleva el reloj, los clics y el motor, y le pasa los datos.
"""
from __future__ import annotations

import logging
import re
from typing import Any, Optional

import pygame

from alpha_football import capitan, sonidos
from alpha_football import reloj_partido as RJ
from alpha_football.partido_ctx import clave, nota_en_vivo
from alpha_football.ui import botones_mando as PAD, manga as M
from alpha_football.ui import gol_animado as G
from alpha_football.ui import vineta_viva as VV
from alpha_football.ui import jugadas_vivas as JV
from alpha_football.ui import navegacion
from alpha_football import posesion
from alpha_football.ui import rival_visual as RV
from alpha_football.ui import vinetas as V

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════ dónde va cada cosa
R_MARCADOR = pygame.Rect(20, 14, 1240, 150)
R_VINETA = pygame.Rect(20, 176, 882, 300)
R_ESCENA = pygame.Rect(R_VINETA.x + 282, R_VINETA.y + 3, R_VINETA.width - 285, R_VINETA.height - 6)
R_TRANSMISION = pygame.Rect(20, 486, 882, 220)
R_VIVO = pygame.Rect(R_TRANSMISION.x, R_TRANSMISION.y, R_TRANSMISION.width, 62)
R_PANEL = pygame.Rect(914, 176, 346, 530)
R_VELOCIDAD = pygame.Rect(1036, 186, 214, 36)
R_TACTICA = pygame.Rect(924, 228, 160, 38)
R_RIVAL = pygame.Rect(1090, 228, 160, 38)
R_SEGUNDO = pygame.Rect(914, 368, 346, 190)            # el segundo entrenador
R_CAMBIO = pygame.Rect(914, 564, 346, 62)              # el cambio que pide (tecla 8)
R_CAMBIO_HACER = pygame.Rect(R_CAMBIO.right - 88, R_CAMBIO.y + 8, 78, 46)
R_NUMEROS = pygame.Rect(914, 632, 346, 74)
R_RIVAL_PANEL = pygame.Rect(14, 12, 1252, 696)
R_RIVAL_VOLVER = pygame.Rect(R_RIVAL_PANEL.x + 760, R_RIVAL_PANEL.bottom - 64, 478, 50)
R_SELECTOR = pygame.Rect(250, 90, 780, 530)
R_PENALES = pygame.Rect(140, 40, 1000, 640)
R_PENALES_LISTA = pygame.Rect(R_PENALES.x + 20, R_PENALES.y + 96, 580, 11 * 42)
R_PENALES_DEFINIR = pygame.Rect(R_PENALES.right - 340, R_PENALES.bottom - 68, 320, 50)
R_DESCANSO = pygame.Rect(20, 176, 760, 440)
R_DESCANSO_DATOS = pygame.Rect(792, 176, 468, 440)
R_DESCANSO_SEGUIR = pygame.Rect(792, 632, 468, 56)
R_DESCANSO_EQUIPO = pygame.Rect(20, 632, 370, 56)
R_DESCANSO_RIVAL = pygame.Rect(410, 632, 370, 56)
R_PAUSA = pygame.Rect(0, 0, 380, 140)                     # el cartel de la pausa, sobre la jugada
R_PAUSA.center = R_VINETA.center
VELOCIDADES = (1, 2, 5)
FILAS_RELATO = 4


def rects_velocidad() -> list:
    return [pygame.Rect(R_VELOCIDAD.x + i * 72, R_VELOCIDAD.y, 70, R_VELOCIDAD.height) for i in range(3)]


def rects_mentalidad() -> list:
    """Tres arriba y dos abajo, de la más miedosa a la más loca."""
    return [pygame.Rect(924 + i * 110, 292, 106, 30) for i in range(3)] + [pygame.Rect(924 + i * 165, 326, 161, 30) for i in range(2)]


def rects_consejo() -> list:
    """Los botones «Hacerle caso»."""
    return [pygame.Rect(R_SEGUNDO.right - 88, R_SEGUNDO.y + 83 + i * 56, 78, 46) for i in range(2)]


def fila_selector(i: int) -> pygame.Rect:
    return pygame.Rect(R_SELECTOR.x + 18, R_SELECTOR.y + 100 + i * 40, 470, 37)


def fila_penal(i: int) -> pygame.Rect:
    return pygame.Rect(R_PENALES_LISTA.x, R_PENALES_LISTA.y + i * 42, R_PENALES_LISTA.width, 39)


# ════════════════════════════════════════════════════════════ el partido que se está dibujando
_actual: dict = {'ctx': None}


def _partido(estado: dict, local: Any, visitante: Any) -> dict:
    """Lo que se guarda mientras dura el partido: el reparto vestido y la última viñeta lista."""
    ctx = estado.get('sim_ctx')
    if _actual.get('ctx') is not ctx or ctx is None or _actual.get('equipos') != (id(local), id(visitante)):
        _actual.clear()
        _actual.update(ctx=ctx, equipos=(id(local), id(visitante)), reparto=V.Reparto(local, visitante, estado), capas=None, goles_pedidos=set(), goles_hechos=set(), vivas_pedidas=set(), vivas_hechas=set())
    if ctx is not None:                                    # si sale el capitán, la cinta pasa a otro
        _actual['reparto'].capitanes = {l: capitan.de(eq, ctx.en_cancha.get(l) or None) for l, eq in (('l', local), ('v', visitante))}
    return _actual


TITULOS = {
    'gol': ("¡GOOOL!",), 'atajada': ("¡ATAJADÓN!", "¡QUÉ MANO!", "¡HOY NO!"), 'tiro': ("¡DESVIADO!", "¡A LA GRADA!", "¡UFF!"),
    'ocasion': ("¡AL PALO!", "¡CASI, CASI!", "¡NO ENTRA!"), 'defensa': ("¡BARRIDA!", "¡POR AQUÍ NO!", "¡CORTADA!"),
    'falta': ("¡FALTA!", "¡LEÑA!"), 'penal_fallado': ("¡LO FALLÓ!",), 'amarilla': ("¡AMARILLA!",), 'roja': ("¡EXPULSADO!",),
    'lesion': ("¡AUCH!",), 'cambio': ("CAMBIO",), 'mentalidad': ("ÓRDENES",), 'estilo': ("NUEVO PLAN",), 'envion': ("¡EN LLAMAS!",),
    'poseidos': ("¡POSEÍDOS!",), 'ambiente': ("¡ARRANCA!",), 'inicio': ("¡ARRANCA!",), 'ataque': ("¡AHÍ VA!", "¡CORRE!", "¡DALE!"),
    'plan': ("¡CAMBIARON!",), 'incidente': ("¿¡QUÉ!?", "¡NO PUEDE SER!", "¡ESTO PASA!"), 'caotico': ("¿¡QUÉ!?",), 'descanso': ("DESCANSO",),
}
_ESCENA_DE = {'mentalidad': 'dt', 'plan': 'dt', 'estilo': 'dt', 'envion': 'furia', 'poseidos': 'furia', 'ambiente': 'inicio', 'caotico': 'susto'}


def _lado_de(ctx, j, defecto: str) -> str:
    return ctx.lado_jugador.get(clave(j), defecto) if ctx is not None else defecto


def _mejor(ctx, lado: str, n: int = 0, puestos: tuple = ('DEL', 'MED')):
    js = [j for j in (ctx.en_cancha.get(lado, []) if ctx is not None else []) if getattr(j, 'posicion', '') in puestos]
    js.sort(key=lambda j: -getattr(j, 'overall', 0))
    return js[n % min(len(js), 5)] if js else None


def _capitan(ctx, lado: str):
    """El de la cinta, para la salida al campo; si no está en la cancha, el mejor."""
    if ctx is None:
        return None
    cap = ctx.capitanes.get(lado)
    return cap if any(x is cap for x in ctx.en_cancha.get(lado, [])) else _mejor(ctx, lado)


def vineta_de(ev: dict, ctx) -> dict:
    """Qué dibujar para un evento: {'escena', 'a', 'b' (jugador, lado), 'n', 'titulo', ...}."""
    t = ev.get('tipo') or 'ataque'
    lado = ev.get('lado') or (ctx.lado_de_equipo(ev.get('equipo_id')) if ctx is not None else None) or 'l'
    otro = 'v' if lado == 'l' else 'l'
    m, j = int(ev.get('minuto', 0) or 0), ev.get('jugador')
    n = (m * 7 + len(str(ev.get('detalle', '')))) % 12
    guion = None
    escena, a, b = _ESCENA_DE.get(t, t), (j, _lado_de(ctx, j, lado)) if j is not None else None, None
    if t in ('tiro', 'defensa'):
        k = ev.get('defensor') if t == 'tiro' else ev.get('atacante')
        b = (k, _lado_de(ctx, k, otro)) if k is not None else None
    elif t == 'falta':
        k = _mejor(ctx, otro, n)
        b = (k, otro) if k is not None else None
    elif t == 'cambio':
        k = ev.get('sale_obj') or ev.get('sale')
        b = (k, lado) if k is not None else None
    elif t in ('amarilla', 'roja'):
        b = 'arbitro'
    elif t == 'incidente':
        escena = V.DE_INCIDENTE.get(ev.get('incidente'), 'susto')
        guion = VV.DE_INCIDENTE.get(ev.get('incidente'), 'susto')
        k = _mejor(ctx, otro, n)
        b = (k, otro) if guion in VV.CON_RIVAL and k is not None else None
    if a is None:
        k = _mejor(ctx, lado, n)
        a = (k, lado) if k is not None else None
    if escena == 'inicio':
        k1, k2 = _capitan(ctx, 'l'), _capitan(ctx, 'v')
        a, b = (k1, 'l') if k1 else None, (k2, 'v') if k2 else None
    titulos = TITULOS.get(t, TITULOS['ataque'])
    titulo = titulos[n % len(titulos)]
    if t == 'ocasion':
        titulo = "¡AL PALO!" if ev.get('palo') or 'palo' in str(ev.get('detalle', '')).lower() else titulos[1 + n % 2]
    return {'tipo': t, 'escena': escena, 'guion': guion, 'a': a, 'b': b, 'n': n, 'titulo': titulo, 'minuto': m, 'lado': lado, **JV.de(ev, ctx, lado, n)}


def vineta_previa(ev: dict, ctx) -> Optional[dict]:
    """La jugada que termina en ese gol, para verla antes de su página. None si no hay."""
    v = vineta_de(ev, ctx)
    p = JV.previa(ev, ctx, _lado_gol(ev, ctx), v['n'])
    return {**v, 'tipo': 'ataque', 'escena': 'tiro', 'titulo': TITULOS['ataque'][v['n'] % 3], **p} if p else None


def dura_previa(estado: dict, v: dict) -> int:
    return round(JV.ARRANQUES[v['partes'][0]][0] / RITMO.get(estado.get('sim_velocidad_factor'), 1))


def previa_vista(estado: dict, v: dict) -> bool:
    """¿Ya se vio entera la jugada `v`? (si no se pudo mover, no se espera; si aún se pinta, `sim_gol_espera` pone el tope)."""
    if v.get('guion_roto'):
        return True
    if _actual.get('vista') is not v or not _actual.get('viva'):
        return False
    return pygame.time.get_ticks() - _actual['desde'] >= dura_previa(estado, v)


def vineta_libre(ctx, minuto: int) -> dict:
    """Cuando no pasa nada: alguien lleva el balón (cambia cada 6 minutos)."""
    tramo = minuto // 6
    lado = 'l' if (tramo * 5 + 1) % 3 else 'v'
    otro = 'v' if lado == 'l' else 'l'
    a, b = (_mejor(ctx, lado, tramo), _mejor(ctx, otro, tramo, ('DEF', 'MED'))) if minuto else (_capitan(ctx, lado), _capitan(ctx, otro))
    t = TITULOS['ataque']
    v = {'tipo': 'ataque' if minuto else 'inicio', 'escena': 'ataque' if minuto else 'inicio', 'a': (a, lado) if a else None, 'b': (b, otro) if b else None,
            'n': tramo % 12, 'titulo': t[tramo % len(t)] if minuto else TITULOS['inicio'][0], 'minuto': minuto, 'lado': lado}
    if minuto:
        v.update(JV.libre(ctx, tramo, lado))
        socio = _mejor(ctx, lado, tramo + 1)
        if v.get('guion') == 'toque' and socio is not None and a is not socio:
            v['mas'] = {'socio': (socio, lado)}
    return v


_ORDENES_DT = ('mentalidad', 'plan', 'estilo')


def _personas(p: dict, v: dict) -> tuple:
    r = p['reparto']
    amb = getattr(p['ctx'], 'ambiente', None)
    a, b, *mas = (V.arbitro(getattr(amb, 'arbitro', '')) if x == 'arbitro' else r.de(x[0], x[1]) if x else None for x in (v['a'], v['b'], *(v.get('mas') or {}).values()))
    if v['escena'] == 'dt' and v.get('tipo') in _ORDENES_DT:             # el que grita desde la raya es el técnico
        a = r.tecnico(v['lado']) or a
    return a, b, *mas


def _capas(p: dict, v: dict, tam: tuple, ya: bool = False) -> Optional[tuple]:
    a, b = _personas(p, v)[:2]
    return V.escena(v['escena'], tam, a, b, v['n'], ya=ya, talla=p['reparto'].talla)


def _alistar_viva(p: dict, v: dict) -> bool:
    """Si ya están pintadas las piezas de la viñeta en movimiento (si nadie las pidió, las pide)."""
    if VV.guion(v) is None or v.get('guion_roto'):
        return False
    personas = _personas(p, v)
    marca = (VV.guion(v), v.get('partes'), v['n'] % 6, *(x.clave if x else None for x in personas))
    if marca not in p['vivas_pedidas']:
        p['vivas_pedidas'].add(marca)

        def pintar():
            try:
                VV.preparar(v, personas)
                p.setdefault('vivas_hechas', set()).add(marca)          # si el partido se cerró mientras se pintaba
            except Exception as e:
                logger.error(f"No se pudo preparar la viñeta {marca[0]}: {e}", exc_info=True)
        V.encargar(('viva', id(p['reparto']), *marca), pintar)
    return marca in p['vivas_hechas']


MINUTOS_ANTES_GOL = 15                  # con cuánta ventaja se pintan las piezas de un gol


def _lado_gol(ev: dict, ctx) -> str:
    """A quién le vale el gol (uno en contra le vale al otro)."""
    return ev.get('lado') or (ctx.lado_de_equipo(ev.get('equipo_id')) if ctx is not None else None) or 'l'


def plan_gol(estado: dict, ev: dict, mio: Optional[str] = None, antes: Optional[tuple] = None) -> dict:
    """Cómo se cuenta este gol. `mio`: el lado del usuario; `antes`: el marcador previo (si no, se saca de los eventos)."""
    ctx, j = estado.get('sim_ctx'), ev.get('jugador')
    previos = []
    for x in estado.get('sim_eventos') or []:
        if x is ev:
            break
        if x.get('tipo') == 'gol' and x.get('minuto', 0) <= ev.get('minuto', 0):
            previos.append(x)
    lado, cuenta, abajo = _lado_gol(ev, ctx), {'l': 0, 'v': 0}, 0
    otro = 'v' if lado == 'l' else 'l'
    for x in previos:
        cuenta[_lado_gol(x, ctx)] += 1
        abajo = max(abajo, cuenta[otro] - cuenta[lado])
    suyos = 1 + sum(1 for x in previos if j is not None and x.get('jugador') is not None and clave(x['jugador']) == clave(j)
                    and not x.get('en_contra'))
    n = (int(ev.get('minuto', 0) or 0) * 7 + len(str(ev.get('detalle', '')))) % 12
    barrera = [x for x in (ctx.en_cancha.get(otro, []) if ctx is not None else []) if getattr(x, 'posicion', '') in ('DEF', 'MED')]
    return G.plan(ev, (j, _lado_de(ctx, j, otro if ev.get('en_contra') else lado)) if j is not None else None, lado,
                  antes or (cuenta['l'], cuenta['v']), mio, int(estado.get('sim_velocidad_factor', 1) or 1), abajo, suyos, n, barrera, V.cancha_neutral(estado),
                  estado.get('match_mode') == 'copa' and V.cancha_neutral(estado))


def _marca_gol(plan: dict) -> tuple:
    return plan['minuto'], plan['clase'], clave(plan['a'][0]) if plan.get('a') else None


def _alistar_gol(p: dict, plan: dict) -> None:
    """Manda al taller las piezas de la página del gol (una sola vez por gol)."""
    marca = _marca_gol(plan)
    if marca in p['goles_pedidos']:
        return
    p['goles_pedidos'].add(marca)

    def pintar():
        try:
            G.preparar(plan, p['reparto'])
            sonidos.alistar_gol(plan['suena'], p['reparto'].talla)
        finally:
            p['goles_hechos'].add(marca)
            V.descansar()             # si la página lo estaba esperando, que arranque sin competencia
    V.encargar(('gol animado', id(p['reparto']), *marca), pintar, 0)


def gol_listo(estado: dict, local, visitante, plan: dict) -> bool:
    """Si ya están pintadas las piezas de ese gol (si nadie las pidió, las pide)."""
    p = _partido(estado, local, visitante)
    plan.setdefault('talla', p['reparto'].talla)
    _alistar_gol(p, plan)
    return _marca_gol(plan) in p['goles_hechos']


def adelantar(estado: dict, local, visitante, minuto: int, cuantos: int = 6, mio: Optional[str] = None) -> None:
    """Manda a dibujar las viñetas de los próximos minutos, para que estén listas a tiempo."""
    try:
        p, ctx = _partido(estado, local, visitante), estado.get('sim_ctx')
        for ev in estado.get('sim_eventos', []):
            if ev.get('tipo') == 'gol' and minuto < ev['minuto'] <= minuto + MINUTOS_ANTES_GOL:
                _alistar_gol(p, plan_gol(estado, ev, mio))
                previa = vineta_previa(ev, ctx) if ev['minuto'] <= minuto + cuantos and estado.get('animaciones', True) else None
                if previa:
                    _capas(p, previa, R_ESCENA.size)
                    _alistar_viva(p, previa)
            if minuto < ev['minuto'] <= minuto + cuantos:
                v = vineta_de(ev, ctx)
                _capas(p, v, R_ESCENA.size)
                if estado.get('animaciones', True):
                    _alistar_viva(p, v)
    except Exception as e:
        logger.error(f"No se pudieron adelantar las viñetas: {e}")


# ════════════════════════════════════════════════════════════ marcador
def reloj(minuto: int, fin: int) -> str:
    return "FINAL" if minuto >= fin else f"{RJ.texto(minuto)}'"


def goleadores(ctx, eventos: list, lado: str) -> str:
    """«Haaland 12', 40' · De Bruyne 63'»."""
    r: dict = {}
    for ev in eventos or []:
        if ev.get('tipo') == 'gol' and (ev.get('lado') or (ctx.lado_de_equipo(ev.get('equipo_id')) if ctx else None)) == lado:
            j = ev.get('jugador')
            r.setdefault(getattr(j, 'apellido', None) or getattr(j, 'nombre_completo', '?'), []).append(
                f"{RJ.texto(ev['minuto'])}'" + (" (p)" if ev.get('penal') else " (e. c.)" if ev.get('en_contra') else ""))
    return " · ".join(f"{n} {', '.join(ms)}" for n, ms in r.items())


def _nombre_equipo(e) -> str:
    return getattr(e, 'corto', None) or getattr(e, 'nombre', '') or '?'


def marcador(screen, local, visitante, gl: int, gv: int, centro: str, debajo: tuple = ('', ''), goles: tuple = ('', ''),
             avance: Optional[float] = None, rect=R_MARCADOR) -> None:
    """El cartel del resultado: el local sobre tinta y el visitante sobre papel, con el corte diagonal en medio."""
    r = pygame.Rect(rect)

    def crear():
        s = pygame.Surface(r.size)
        z = M.vineta(s, (0, 0, r.width, r.height))
        M.trama(s, (z.right - 250, 3, 247, z.height - 6), [(247, 0), (247, z.height - 6), (80, z.height - 6)], 8, 1.3, (205, 205, 205))
        M.poligono(s, [(0, 0), (r.width // 2 + 46, 0), (r.width // 2 - 46, r.height - 1), (0, r.height - 1)], M.TINTA)
        return s
    screen.blit(M.capa(('marcador', r.size), crear), r)
    alto = r.height - 46
    for i, (eq, g) in enumerate(((local, gl), (visitante, gv))):
        s = 1 if i == 0 else -1
        color, suave = (M.PAPEL, M.GRIS_CLARO) if i == 0 else (M.TINTA, M.GRIS)
        borde = r.x + 22 if i == 0 else r.right - 23
        img = V.insignia(eq, alto)
        screen.blit(img, img.get_rect(**{'midleft' if i == 0 else 'midright': (borde, r.centery)}))
        x, ancla = borde + s * (img.get_width() + 18), 'midleft' if i == 0 else 'midright'
        ancho = r.width // 2 - 40 - img.get_width() - 190
        ls, px = M.lineas_que_caben(_nombre_equipo(eq).upper(), ancho, 48, 'titulo', 2 if r.height > 130 else 1, 26)
        extras = [t for t in (goles[i], debajo[i]) if t]
        paso = round(px * .86)
        y = r.centery - (len(ls) * paso + len(extras) * 22) // 2 + paso // 2 + 2
        for ln in ls:
            M.texto(screen, ln, (x, y), px, 'titulo', color, ancla, ancho)
            y += paso
        y += 11 - paso // 2 + 4
        for t in extras:
            M.texto(screen, t, (x, y), 18 if t == goles[i] else 16, 'negrita' if t == goles[i] else 'texto',
                    color if t == goles[i] else suave, ancla, ancho + 20, 14)
            y += 22
        M.texto(screen, g, (r.centerx - s * 112, r.centery + 8), 128 if r.height > 130 else 92, 'titulo', color, 'center')
    c = pygame.Rect(0, 0, 118, 50)
    c.center = r.center
    M.tira(screen, c.inflate(8, 8), M.TINTA, 16)
    M.tira(screen, c, M.PAPEL, 14)
    M.texto(screen, centro, (c.centerx, c.centery + 2), 38, 'titulo', M.TINTA, 'center', c.width - 26, 20)
    if avance is not None:
        M.barra(screen, (r.x, r.bottom + 2, r.width, 6), avance, 1, M.TINTA)


# ════════════════════════════════════════════════════════════ viñeta y relato
MS_ESPERA_VIVA = 450                    # lo más que se espera a que estén las piezas; si no, sale el dibujo quieto


RITMO = {2: 1.35, 5: 2.2}                 # con el partido acelerado la jugada también corre, para que alcance a verse el final


def llueve(estado: dict) -> bool:
    """¿Se está jugando bajo el agua? Por el clima del partido o porque ya cayó el aguacero (incidente)."""
    if getattr(getattr(estado.get('sim_ctx'), 'ambiente', None), 'clima', '') == 'lluvia':
        return True
    return any(ev.get('incidente') == 'lluvia_fuerte' for ev in estado.get('sim_eventos_procesados') or [])


def vineta(screen, estado: dict, local, visitante, v: dict, animada: bool) -> None:
    """La jugada: título, protagonista y el dibujo. Mientras se dibuja la nueva se ve la anterior."""
    p = _partido(estado, local, visitante)
    capas = _capas(p, v, R_ESCENA.size)
    if capas is not None and p.get('capas') is not capas:
        ahora, viva = pygame.time.get_ticks(), animada and _alistar_viva(p, v)
        if p.get('nueva') is not capas:
            p.update(nueva=capas, espera=ahora)
        if viva or not animada or ahora - p['espera'] > MS_ESPERA_VIVA:
            # en pausa la jugada nueva sale ya asentada, no congelada en el golpe de cámara
            p.update(capas=capas, vista=v, desde=ahora - (2000 if estado.get('sim_pausado') else 0), viva=viva)
    if p.get('capas') is None:
        p['vista'] = v
    w = p.get('vista') or v
    M.vineta(screen, R_VINETA)
    if p.get('capas'):
        if p.get('viva') and animada and not w.get('guion_roto'):
            V.fondo(screen, p['capas'], R_ESCENA, p['desde'])
            VV.dibujar(screen, w, _personas(p, w), R_ESCENA, (pygame.time.get_ticks() - p['desde']) * RITMO.get(estado.get('sim_velocidad_factor'), 1))
        else:
            V.dibujar(screen, p['capas'], R_ESCENA, p.get('desde', 0), animada)
        if llueve(estado) and (VV.guion(w) or w.get('escena')) not in ('lluvia', 'charco'):       # esos dos ya traen la suya
            t = estado.get('sim_pausado_desde') if estado.get('sim_pausado') else pygame.time.get_ticks()
            G.lluvia(screen, R_ESCENA, t if animada else 0, 60, R_ESCENA.bottom - 34)
    r = R_VINETA
    M.poligono(screen, [(r.x, r.y), (r.x + 372, r.y), (r.x + 284, r.bottom - 1), (r.x, r.bottom - 1)], M.PAPEL)
    M.poligono(screen, [(r.x, r.y), (r.x + 364, r.y), (r.x + 276, r.bottom - 1), (r.x, r.bottom - 1)], M.TINTA)
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE)
    ls, px = M.lineas_que_caben(w['titulo'], 268, 78, 'titulo', 2, 40)
    y = r.y + 30 + px // 2 - 12
    for ln in ls:
        M.texto(screen, ln, (r.x + 24, y), px, 'titulo', M.PAPEL, 'midleft')
        y += round(px * .86)
    quien = w['a'] if w['a'] else None
    if quien and w['tipo'] not in ('mentalidad', 'plan', 'estilo', 'envion', 'poseidos', 'ambiente', 'inicio', 'descanso'):
        j, lado = quien
        eq = local if lado == 'l' else visitante
        nls, npx = M.lineas_que_caben(getattr(j, 'nombre_completo', '?'), 250, 28, 'negrita', 2, 18)
        y = r.bottom - 62 - len(nls) * round(npx * 1.12)
        for ln in nls:
            M.texto(screen, ln, (r.x + 24, y), npx, 'negrita', M.PAPEL, ancho=250)
            y += round(npx * 1.12)
        img = V.insignia(eq, 34)
        screen.blit(img, (r.x + 24, r.bottom - 50))
        num = p['reparto'].dorsal(j, lado)
        M.texto(screen, f"N.º {num} · {_nombre_equipo(eq)}" if num else _nombre_equipo(eq), (r.x + 62, r.bottom - 32), 17, 'texto',
                M.GRIS_CLARO, 'midleft', 205, 14)
    else:
        eq = local if w['lado'] == 'l' else visitante
        t = {'ambiente': f"{_nombre_equipo(local)} contra {_nombre_equipo(visitante)}"}.get(w['tipo'], _nombre_equipo(eq))
        t = {'inicio': f"{_nombre_equipo(local)} contra {_nombre_equipo(visitante)}"}.get(w['tipo'], t)
        ls2, px2 = M.lineas_que_caben(t, 240, 24, 'negrita', 3, 17)
        y = r.bottom - 24 - len(ls2) * round(px2 * 1.15)
        for ln in ls2:
            M.texto(screen, ln, (r.x + 24, y), px2, 'negrita', M.PAPEL)
            y += round(px2 * 1.15)


def correr(estado: dict, local, visitante, ms: int) -> None:
    """Pausa manual: corre el comienzo de la viñeta para que sus muñecos no se muevan."""
    p = _partido(estado, local, visitante)
    if 'desde' in p:
        p['desde'] += ms


def cartel_pausa(screen) -> None:
    """«PAUSA» sobre la jugada: tira de tinta con su sombra roja."""
    r = R_PAUSA
    M.tira(screen, r.move(10, 10), M.ROJO, 28)
    M.tira(screen, r, M.TINTA, 28, borde=M.PAPEL)
    M.texto(screen, "PAUSA", (r.centerx, r.y + 56), 82, 'titulo', M.PAPEL, 'center')
    M.texto(screen, "P para seguir", (r.centerx, r.bottom - 30), 22, 'negrita', M.PAPEL, 'center')


_MIN = re.compile(r"^Min (\d+)(?::| »)\s*(.*)$", re.S)


def partir(comentario: str) -> tuple:
    """(«23'», texto) de un comentario del relato; los del banco no llevan minuto."""
    m = _MIN.match(comentario)
    if not m:
        return "DT" if comentario.startswith("DT") else "»", comentario.removeprefix("DT: ")
    n = int(m.group(1))
    return f"{RJ.texto(n)}'", m.group(2).removeprefix("(!) ").removeprefix("» ")


def color_sello(tipo: Optional[str], vivo: bool = False) -> tuple:
    """El fondo del minuto: rojo para lo que se salió de control; si no, papel sobre la tira viva y tinta o gris abajo."""
    if tipo in ('caotico', 'poseidos', 'roja', 'lesion'):
        return M.ROJO
    return M.PAPEL if vivo else M.TINTA if tipo in ('gol', 'amarilla', 'incidente', 'plan') else M.TONO


def r_sello_vivo() -> pygame.Rect:
    return pygame.Rect(R_VIVO.x + 14, R_VIVO.y + 12, 96, R_VIVO.height - 24)


def relato(screen, comentarios: list, tipos: dict, pausa: bool) -> None:
    """Lo último en grande sobre tinta; debajo, lo que pasó antes."""
    pygame.draw.rect(screen, M.TINTA, R_VIVO)
    ultimos = comentarios[-(FILAS_RELATO + 1):][::-1]
    if len(ultimos) > 1 and tipos.get(ultimos[0]) == 'consecuencia':     # arriba lo que pasó; debajo, lo que cambió
        ultimos[0], ultimos[1] = ultimos[1], ultimos[0]
    if not ultimos:
        M.texto(screen, "Rueda el balón. Que gane el que menos se equivoque.", (R_VIVO.x + 20, R_VIVO.centery), 24, 'negrita',
                M.PAPEL, 'midleft', R_VIVO.width - 40, 16)
        return
    s = r_sello_vivo()
    tipo = tipos.get(ultimos[0])
    minuto, t = partir(ultimos[0])
    fondo = color_sello(tipo, True)
    pygame.draw.rect(screen, fondo, s)
    M.texto(screen, minuto, (s.centerx, s.centery + 2), 32, 'titulo', M.TINTA if fondo == M.PAPEL else M.PAPEL, 'center', s.width - 8, 18)
    x = s.right + 16
    ancho = R_VIVO.right - x - (150 if pausa else 18)
    ls, px = M.lineas_que_caben(t, ancho, 25, 'negrita', 2, 17)
    if len(ls) > 1 and px > 21:
        ls, px = M.lineas_que_caben(t, ancho, 21, 'negrita', 2, 17)
    paso = round(px * 1.18)
    y = R_VIVO.centery - (len(ls) - 1) * paso // 2
    for ln in ls:
        M.texto(screen, ln, (x, y), px, 'negrita', M.PAPEL, 'midleft', ancho, 14)
        y += paso
    if pausa:
        M.texto(screen, "Enter sigue ▶", (R_VIVO.right - 14, R_VIVO.centery), 17, 'negrita', M.GRIS_CLARO, 'midright')
    y, alto = R_VIVO.bottom, (R_TRANSMISION.bottom - R_VIVO.bottom) // FILAS_RELATO
    for c in ultimos[1:]:
        tipo = tipos.get(c)
        minuto, t = partir(c)
        fondo = color_sello(tipo)
        q = pygame.Rect(R_VIVO.x, y + 5, 74, alto - 10)
        pygame.draw.rect(screen, fondo, q)
        M.texto(screen, minuto, q.center, 17, 'negrita', M.TINTA if fondo == M.TONO else M.PAPEL, 'center', q.width - 6)
        M.texto(screen, t, (q.right + 14, y + alto // 2), 19, 'negrita' if tipo in ('gol', 'roja', 'plan') else 'texto',
                M.GRIS if tipo == 'consecuencia' else M.TINTA, 'midleft', R_VIVO.width - 100, 15)
        pygame.draw.line(screen, M.PISTA, (R_VIVO.x, y + alto - 1), (R_VIVO.right - 1, y + alto - 1))
        y += alto


# ════════════════════════════════════════════════════════════ números
_NUM = {'clave': None, 'valor': None}


def estadisticas(eventos: list, ctx, minuto: Optional[int] = None) -> list:
    """[(nombre, local, visitante)] contando solo lo que ya se vio."""
    k = (id(ctx), len(eventos), minuto)
    if _NUM['clave'] == k:
        return _NUM['valor']
    c = {n: {'l': 0, 'v': 0} for n in ('remates', 'arco', 'atajadas', 'faltas', 'tarjetas', 'cambios')}
    for ev in eventos:
        t = ev.get('tipo')
        lado = ev.get('lado') or (ctx.lado_de_equipo(ev.get('equipo_id')) if ctx is not None else None)
        if lado not in ('l', 'v'):
            continue
        if t == 'atajada':
            portero = _lado_de(ctx, ev.get('jugador'), lado)
            c['atajadas'][portero] += 1
            lado = 'v' if portero == 'l' else 'l'
        if t in ('gol', 'tiro', 'ocasion', 'atajada', 'penal_fallado'):
            c['remates'][lado] += 1
            if t in ('gol', 'atajada'):
                c['arco'][lado] += 1
        elif t == 'falta':
            c['faltas'][lado] += 1
        elif t in ('amarilla', 'roja'):
            c['tarjetas'][lado] += 1
        elif t == 'cambio':
            c['cambios'][lado] += 1
    r = [(n, c[k_]['l'], c[k_]['v']) for n, k_ in (("Remates", 'remates'), ("Al arco", 'arco'), ("Atajadas", 'atajadas'),
                                                   ("Faltas", 'faltas'), ("Tarjetas", 'tarjetas'), ("Cambios", 'cambios'))]
    pelota = posesion.hasta(ctx, minuto)
    if pelota:
        r.insert(0, ("Posesión", *pelota))
    _NUM.update(clave=k, valor=r)
    return r


def numeros(screen, rect, filas: list, px: int = 18) -> None:
    """Cada dato con su barra partida entre los dos equipos."""
    r = pygame.Rect(rect)
    alto = r.height // len(filas)
    for i, (n, a, b) in enumerate(filas):
        y = r.y + i * alto
        pct = " %" if n == "Posesión" else ""
        M.texto(screen, f"{a}{pct}", (r.x + 4, y + alto // 2 - 3), px + 2, 'negrita', ancla='midleft')
        M.texto(screen, n, (r.centerx, y + alto // 2 - 3), px - 1, 'texto', M.GRIS, 'center')
        M.texto(screen, f"{b}{pct}", (r.right - 4, y + alto // 2 - 3), px + 2, 'negrita', ancla='midright')
        total, yb = a + b, y + alto - 5
        pygame.draw.rect(screen, M.PISTA, (r.x, yb, r.width, 3))
        if total:
            w = round((r.width - 4) * a / total)
            pygame.draw.rect(screen, M.TINTA, (r.x, yb, w, 3))
            pygame.draw.rect(screen, M.GRIS, (r.x + w + 4, yb, r.width - w - 4, 3))


def _dos_renglones(screen, r: pygame.Rect, tecla: str, uno: str, dos: str, encima: bool) -> None:
    """El letrero de un botón angosto con su tecla; con el control, sus botones arriba y una palabra debajo."""
    color = M.PAPEL if encima or M._pulsado(r) else M.TINTA
    botones = PAD.de_tecla(tecla)
    if botones:
        PAD.pintar(screen, botones, r.centerx - PAD.medir(botones, 20) // 2, r.centery - 9, 20)
        uno, dos = "", "Hacerlo"
    elif PAD.tipo() is None:
        uno = f"{tecla} {uno}"
    for ln, dy in ((uno, -9), (dos, 10 if botones else 9)):
        if ln:
            M.texto(screen, ln, (r.centerx, r.centery + dy), 16, 'negrita', color, 'center', r.width - 8)


def segundo_entrenador(screen, banca: Optional[dict], cambiaron: bool, mouse_pos, usados: int = 0, observa: str = '') -> None:
    """Lo que ve el de al lado en el banco: cómo juegan ellos y hasta dos consejos con su botón (teclas 6 y 7)."""
    z = R_SEGUNDO
    M.vineta(screen, z, borde=2)
    cab = pygame.Rect(z.x, z.y, z.width, 28)
    pygame.draw.rect(screen, M.ROJO if cambiaron else M.TINTA, cab)
    M.texto(screen, "¡Cambiaron! Ojo con esto" if cambiaron else "Tu segundo entrenador", (cab.x + 12, cab.centery), 18, 'negrita', M.PAPEL, 'midleft')
    x, ancho = z.x + 12, z.width - 24
    from alpha_football.ordenes import max_consejos
    tope = max_consejos()
    if banca is not None and tope > 0:
        M.texto(screen, f"Consejos {usados}/{tope}", (cab.right - 14, cab.centery), 16, 'texto', M.PAPEL, 'midright')
    if banca is None:
        M.parrafo(screen, "Hoy miras desde la tribuna: nadie te pide consejo.", (x, cab.bottom + 12, ancho, 60), 17, 'texto', M.GRIS)
        return
    ls, px = M.lineas_que_caben(observa if cambiaron and observa else " ".join(banca['lectura'][:2]), ancho, 16, 'texto', 2, 14)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, cab.bottom + 14 + i * 18), px, 'texto', M.TINTA, 'midleft', ancho, 13)
    pygame.draw.line(screen, M.TINTA, (x, z.y + 76), (z.right - 13, z.y + 76), 2)
    if tope <= 0:
        M.texto(screen, "Hoy solo miro.", (z.centerx, z.y + 124), 32, 'titulo', M.TINTA, 'center')
        M.texto(screen, "Los consejos están apagados.", (z.centerx, z.y + 156), 17, 'texto', M.GRIS, 'center')
        return
    if usados >= tope:
        M.texto(screen, "Ya te dije todo.", (z.centerx, z.y + 124), 32, 'titulo', M.TINTA, 'center')
        M.texto(screen, f"{'Fue un consejo' if tope == 1 else f'Fueron {tope} consejos'}. Ahora decides tú.", (z.centerx, z.y + 156), 17, 'texto', M.GRIS, 'center')
        return
    if not banca['consejos']:
        M.texto(screen, "Vamos bien así.", (z.centerx, z.y + 124), 32, 'titulo', M.TINTA, 'center')
        M.texto(screen, "No toques nada, jefe.", (z.centerx, z.y + 156), 17, 'texto', M.GRIS, 'center')
        return
    for i, (c, r) in enumerate(zip(banca['consejos'], rects_consejo())):
        for n in range(3):                                      # cuánto ayuda: una, dos o tres rayas
            pygame.draw.rect(screen, M.TINTA if n < c['mejora'] else M.PISTA, (x, r.bottom - 12 - n * 14, 8, 11))
        w = r.x - x - 22
        dice = c['porque'][:1].upper() + c['porque'][1:] + "."
        tls, tpx = M.lineas_que_caben(c['titulo'], w, 17, 'negrita', 1, 14)
        if M.fuente(14, 'negrita').size(c['titulo'])[0] > w:            # un nombre largo: el título se lleva dos renglones
            tls, tpx = M.lineas_que_caben(c['titulo'], w, 15, 'negrita', 2, 14)
        ls, px = M.lineas_que_caben(dice, w, 15, 'texto', 3 - len(tls), 14)
        filas = [(ln, tpx, 'negrita', M.TINTA) for ln in tls] + [(ln, px, 'texto', M.GRIS) for ln in ls]
        for k, (ln, alto, letra, color) in enumerate(filas):
            M.texto(screen, ln, (x + 16, r.y + 6 + k * 17), alto, letra, color, 'midleft', w, 14)
        encima = r.collidepoint(mouse_pos)
        navegacion.registrar(r, "Hacerle caso")
        M.boton(screen, r, "", encima, registrar=False)
        _dos_renglones(screen, r, str(i + 6), "Hacerle", "caso", encima)


def cambio_sugerido(screen, cambio: Optional[dict], subs: int, mouse_pos, tope: int = 5) -> None:
    """El apartado del cambio: a quién sacar, quién entra, por qué, y su botón (tecla 8)."""
    z, r = R_CAMBIO, R_CAMBIO_HACER
    M.vineta(screen, z, borde=2)
    x = z.x + 12
    if not cambio:
        M.texto(screen, "Cambios", (x, z.y + 21), 17, 'negrita', ancla='midleft')
        M.texto(screen, f"Ya gastaste los {tope}." if subs >= tope else "Por ahora nadie pide salir.", (x, z.y + 43), 16, 'texto', M.GRIS, 'midleft')
        return
    w = r.x - x - 10
    M.texto(screen, f"Entra {cambio['entra'].apellido} por {cambio['sale'].apellido}", (x, z.y + 15), 17, 'negrita', M.TINTA, 'midleft', w, 13)
    ls, px = M.lineas_que_caben(cambio['porque'], w, 15, 'texto', 2, 13)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (x, z.y + 34 + i * 16), px, 'texto', M.GRIS, 'midleft', w, 13)
    encima = r.collidepoint(mouse_pos)
    navegacion.registrar(r, "Hacer el cambio")
    M.boton(screen, r, "", encima, registrar=False)
    _dos_renglones(screen, r, '8', "Hacer", "cambio", encima)


def panel(screen, estado: dict, local, visitante, mouse_pos, con_equipo: bool, mentalidad: str, subs: int,
          banca: Optional[dict] = None, cambiaron: bool = False, cambio: Optional[dict] = None) -> None:
    """La columna de mando: velocidad, táctica, rival, mentalidad y los números del partido."""
    from alpha_football.engine import MENTALIDADES, NOMBRE_MENTALIDAD
    pygame.draw.rect(screen, M.TONO, (R_PANEL.x, R_PANEL.y, R_PANEL.width, R_SEGUNDO.y - R_PANEL.y - 6))
    M.texto(screen, "Velocidad (V)", (924, R_VELOCIDAD.centery), 17, 'negrita', ancla='midleft')
    factor = estado.get('sim_velocidad_factor', 1) or 1
    for f, r in zip(VELOCIDADES, rects_velocidad()):
        M.boton(screen, r, f"x{f}", r.collidepoint(mouse_pos), marcado=f == factor, px=19)
    if con_equipo:
        M.boton(screen, R_TACTICA, "Táctica (T)", R_TACTICA.collidepoint(mouse_pos), px=19)
        M.boton(screen, R_RIVAL, "Rival (R)", R_RIVAL.collidepoint(mouse_pos), px=19)
        x = M.texto(screen, "Mentalidad", (924, 280), 17, 'negrita', ancla='midleft').right
        if PAD.tipo():
            PAD.pintar(screen, ('LB', 'RB'), x + 8, 280, 20)
        M.texto(screen, f"Cambios {subs}/{estado['sim_ctx'].tope_usuario}", (1250, 280), 17, 'texto', M.TINTA, 'midright')
        for i, (m, r) in enumerate(zip(MENTALIDADES, rects_mentalidad())):
            t = NOMBRE_MENTALIDAD[m].capitalize()
            M.boton(screen, r, t if PAD.tipo() else f"{i + 1} {t}", r.collidepoint(mouse_pos), marcado=m == mentalidad, px=17)
    else:
        for r, t in ((R_TACTICA, "Táctica (T)"), (R_RIVAL, "Rival (R)")):
            M.boton(screen, r, t, activo=False, px=19, registrar=False)
    segundo_entrenador(screen, banca if con_equipo else None, cambiaron, mouse_pos, int(estado.get('sim_consejos', 0) or 0), estado.get('sim_observa') or '')
    cambio_sugerido(screen, cambio if con_equipo else None, subs, mouse_pos, estado['sim_ctx'].tope_usuario)
    pygame.draw.rect(screen, M.PAPEL, R_NUMEROS)
    filas = estadisticas(estado.get('sim_eventos_procesados', []), estado.get('sim_ctx'), int(estado.get('sim_minuto', 0) or 0))
    numeros(screen, R_NUMEROS, [f for f in filas if f[0] in ("Posesión", "Remates", "Al arco", "Tarjetas")], 15)


# ════════════════════════════════════════════════════════════ la página del gol
def pagina_gol(screen, estado: dict, local, visitante, plan: dict, pasados: int, animada: bool) -> None:
    """Toda la pantalla: del remate al festejo (gol_animado.py). Clic, Enter o A la saltan."""
    plan['lluvia'] = llueve(estado)
    G.dibujar(screen, plan, _partido(estado, local, visitante)['reparto'], (local, visitante), pasados, animada)


# ════════════════════════════════════════════════════════════ descanso
def descanso(screen, estado: dict, local, visitante, mouse_pos) -> None:
    """El túnel: cómo va, quién manda y tres caminos."""
    navegacion.modal()
    ctx, evs = estado.get('sim_ctx'), estado.get('sim_eventos_procesados', [])
    otra = ctx.prorroga                 # empate a los 90: lo que sigue es la prórroga
    M.papel(screen)
    marcador(screen, local, visitante, estado.get('sim_goles_l', 0), estado.get('sim_goles_v', 0), "90'" if otra else "45'", ('', ''),
             (goleadores(ctx, evs, 'l'), goleadores(ctx, evs, 'v')))
    p = _partido(estado, local, visitante)
    notas = {l: sorted(((nota_en_vivo(ctx, clave(j)), j) for j in ctx.en_cancha.get(l, [])), key=lambda x: -x[0]) for l in 'lv'}
    a, b = ((notas[l][0][1], l) if notas[l] else None for l in 'lv')
    v = {'escena': 'descanso', 'a': a, 'b': b, 'n': 0}
    M.vineta(screen, R_DESCANSO)
    capas = V.escena('descanso', (R_DESCANSO.width - 6, R_DESCANSO.height - 6), *_personas(p, v), 0, (610, 255, .55), talla=p['reparto'].talla)
    if capas:
        V.dibujar(screen, capas, R_DESCANSO.inflate(-6, -6), 0, bool(estado.get('animaciones', True)))
    M.tira(screen, (R_DESCANSO.x - 8, R_DESCANSO.y + 16, 460 if otra else 300, 66), M.TINTA, 18)
    M.texto(screen, "¡A LA PRÓRROGA!" if otra else "DESCANSO", (R_DESCANSO.x + 24, R_DESCANSO.y + 51), 56, 'titulo', M.PAPEL, 'midleft')
    d = R_DESCANSO_DATOS
    M.vineta(screen, d)
    M.texto(screen, "Los 90 minutos en números" if otra else "El primer tiempo en números", (d.x + 18, d.y + 24), 21, 'negrita', ancla='midleft')
    numeros(screen, (d.x + 18, d.y + 46, d.width - 36, 210), estadisticas(evs, ctx, int(estado.get('sim_minuto', 0) or 0)), 19)
    pygame.draw.line(screen, M.TINTA, (d.x + 18, d.y + 272), (d.right - 18, d.y + 272), 2)
    M.texto(screen, "Los que van mejor", (d.x + 18, d.y + 294), 21, 'negrita', ancla='midleft')
    y = d.y + 314
    for l, eq in (('l', local), ('v', visitante)):
        for nota, j in notas[l][:2]:
            img = V.insignia(eq, 24)
            screen.blit(img, (d.x + 18, y + 2))
            M.texto(screen, getattr(j, 'nombre_completo', '?'), (d.x + 50, y + 14), 19, 'texto', ancla='midleft', ancho=330)
            M.texto(screen, f"{nota:.1f}", (d.right - 18, y + 14), 21, 'negrita', ancla='midright')
            y += 30
    M.boton(screen, R_DESCANSO_EQUIPO, "Ajustar mi equipo (T)", R_DESCANSO_EQUIPO.collidepoint(mouse_pos), px=22)
    M.boton(screen, R_DESCANSO_RIVAL, "Ver al rival (R)", R_DESCANSO_RIVAL.collidepoint(mouse_pos), px=22)
    sigue = "A jugar la prórroga" if otra else "Al segundo tiempo"
    M.boton(screen, R_DESCANSO_SEGUIR, sigue, R_DESCANSO_SEGUIR.collidepoint(mouse_pos), principal=True, px=26)
    navegacion.registrar(R_DESCANSO_SEGUIR, sigue, principal=True)


# ════════════════════════════════════════════════════════════ ventanas
def rival(screen, estado: dict, local, visitante, lado: str, mouse_pos) -> None:
    """Cómo está parado el rival y por dónde entrarle (rival_visual.py)."""
    RV.dibujar(screen, estado, local if lado == 'l' else visitante, lado, _partido(estado, local, visitante)['reparto'],
               R_RIVAL_PANEL, R_RIVAL_VOLVER, mouse_pos)


def selector(screen, estado: dict, local, visitante, lesionado, lado: str, candidatos: list, sel: int, mouse_pos) -> None:
    """Quién entra por el lesionado."""
    M.ventana(screen, R_SELECTOR, f"Se lesionó {lesionado.nombre_completo}")
    ctx = estado['sim_ctx']
    extra = int(estado.get('sim_subs_realizadas', 0) or 0) >= ctx.tope(lado)
    M.texto(screen, "Ya no te quedaban cambios: este es extra, por la lesión." if extra else "¿Quién entra? Primero, los de su puesto.", (R_SELECTOR.x + 18, R_SELECTOR.y + 74), 19, 'texto', M.GRIS, 'midleft')
    M.texto(screen, "Media", (fila_selector(0).right - 10, R_SELECTOR.y + 74), 16, 'negrita', M.GRIS, 'midright')
    for i, j in enumerate(candidatos):
        r = fila_selector(i)
        navegacion.registrar(r, j.nombre_completo, principal=i == sel)
        color, suave = M.fila(screen, r, i == sel, r.collidepoint(mouse_pos))
        M.texto(screen, j.posicion, (r.x + 10, r.centery), 17, 'negrita', suave, 'midleft')
        M.texto(screen, j.nombre_completo, (r.x + 64, r.centery), 20, 'negrita' if i == sel else 'texto', color, 'midleft', r.width - 130)
        M.texto(screen, j.overall, (r.right - 12, r.centery), 22, 'negrita', color, 'midright')
    z = pygame.Rect(R_SELECTOR.right - 266, R_SELECTOR.y + 100, 248, 398)
    M.vineta(screen, z, M.TONO, borde=2)
    _de_cuerpo(screen, estado, local, visitante, candidatos[sel], lado, z)


def _de_cuerpo(screen, estado, local, visitante, j, lado: str, z: pygame.Rect) -> None:
    """Un jugador de pie dentro de `z`, con su nombre abajo."""
    persona = _partido(estado, local, visitante)['reparto'].de(j, lado)
    img = V.figura(persona, 'pose', z.height - 66)
    antes = screen.get_clip()
    screen.set_clip(z.inflate(-6, -6))
    screen.blit(img, img.get_rect(midtop=(z.centerx, z.y + 12)))
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, (z.x, z.bottom - 46, z.width, 46))
    M.texto(screen, j.nombre_completo, (z.centerx, z.bottom - 22), 20, 'negrita', M.PAPEL, 'center', z.width - 16, 14)


def penales(screen, estado: dict, local, visitante, eq, jugadores: list, orden: list, sel: list, cursor: int, empate: bool,
            mouse_pos) -> None:
    """Los cobradores, en orden, y el del cursor en grande."""
    M.ventana(screen, R_PENALES, "Empate: esto se define a los penales" if empate else "Global empatado: a los penales")
    M.texto(screen, f"Elige a tus 5 cobradores ({len(sel)}/5). El número es el turno.", (R_PENALES_LISTA.x, R_PENALES.y + 74), 19, 'negrita',
            ancla='midleft')
    con_nav = navegacion.activa(estado)
    for i, idx in enumerate(orden):
        j, r = jugadores[idx], fila_penal(i)
        elegido = idx in sel
        navegacion.registrar(r, j.nombre_completo)
        color, suave = M.fila(screen, r, elegido, r.collidepoint(mouse_pos))
        if elegido:
            q = pygame.Rect(r.x + 6, r.y + 6, 28, r.height - 13)
            pygame.draw.rect(screen, M.PAPEL, q)
            M.texto(screen, sel.index(idx) + 1, q.center, 19, 'negrita', M.TINTA, 'center')
        M.texto(screen, getattr(j, 'posicion', ''), (r.x + 46, r.centery), 16, 'negrita', suave, 'midleft')
        M.texto(screen, j.nombre_completo, (r.x + 98, r.centery), 20, 'negrita' if elegido else 'texto', color, 'midleft', r.width - 220)
        M.texto(screen, f"Penales {getattr(j, 'penales', 0)}", (r.right - 12, r.centery), 18, 'negrita', color, 'midright')
        if i == cursor and not con_nav:
            pygame.draw.rect(screen, M.ROJO, r.inflate(4, 4), 3)
    z = pygame.Rect(R_PENALES.right - 340, R_PENALES_LISTA.y, 320, 402)
    M.vineta(screen, z, M.TONO, borde=2)
    if orden and local is not None:
        lado = 'l' if getattr(eq, 'id', None) == getattr(local, 'id', None) else 'v'
        _de_cuerpo(screen, estado, local, visitante, jugadores[orden[min(cursor, len(orden) - 1)]], lado, z)
    M.texto(screen, "↑ ↓ mover · Espacio elegir · A automático", (z.centerx, z.bottom + 20), 16, 'texto', M.GRIS, 'center', z.width)
    M.boton(screen, R_PENALES_DEFINIR, "Definir en penales", R_PENALES_DEFINIR.collidepoint(mouse_pos), activo=bool(sel), principal=True, px=24)
