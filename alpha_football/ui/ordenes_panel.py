# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de órdenes, encima de Dirección (también en vivo, desde la pausa).
A la izquierda la cancha muestra lo que hace cada orden; a la derecha se elige: plan, papeles, marca y balón
parado; y en «Zonas», por qué banda se ataca, cuál se carga al defender y dónde se presiona. Lo que valen las órdenes vive en ordenes.py: aquí solo se ponen con O.aplicar. El estado de la pantalla
va en estado['team_ordenes'].
"""
from __future__ import annotations

import logging
import math
from typing import Any, Optional

import pygame

from alpha_football import carriles as C, duelos as D, formaciones as F, identidad, ordenes as O, posiciones as PS
from alpha_football.estilos import NOMBRE_ESTILO
from alpha_football.ui import camiseta as CAM, direccion_comun as DC, manga as M, navegacion
from alpha_football.ui.postpartido import AMARILLO

logger = logging.getLogger(__name__)

# --- Disposición ---
R_MANDO = pygame.Rect(24, 104, 608, 34)            # la fila sobre la cancha
R_CANCHA = pygame.Rect(24, 146, 608, 548)
R_LADO = pygame.Rect(648, 104, 608, 590)           # la columna donde se elige
R_LISTO = M.R_VOLVER
PESTANAS = (('plan', "1. El plan"), ('papeles', "2. Papeles"), ('marca', "3. Marca al crack"), ('parado', "4. Balón parado"),
            ('zonas', "5. Zonas"))
R_JUGADA = pygame.Rect(24, 104, 608, 518)           # la cancha de El plan, donde corre la jugada
R_CUENTA = pygame.Rect(24, 630, 608, 64)           # y la frase que la cuenta
ALTO_PALANCAS = 330                                # lo que ocupan todas las palancas, sean las que sean
ALTO_PARADO = 104
R_DICE = pygame.Rect(R_LADO.x, R_LADO.y + ALTO_PALANCAS, R_LADO.width, 78)       # qué hace la palanca elegida o enfocada
R_SIN_BALON = pygame.Rect(R_LADO.x, R_DICE.bottom + 10, R_LADO.width, 62)
R_SIN_PREV = pygame.Rect(R_LADO.right - 266, R_SIN_BALON.y, 36, 36)
R_SIN_NEXT = pygame.Rect(R_LADO.right - 36, R_SIN_BALON.y, 36, 36)
R_CANSA = pygame.Rect(R_LADO.x, R_LADO.bottom - 104, R_LADO.width, 104)
R_ESTILO = pygame.Rect(R_CANSA.right - 236, R_CANSA.y + 52, 222, 40)
R_OTRA = pygame.Rect(R_CUENTA.right - 150, R_CUENTA.y + 12, 138, 40)              # solo con «menos movimiento»
R_NORMALES = pygame.Rect(R_LADO.right - 222, R_LADO.bottom - 40, 222, 40)
R_MARCA_NOTA = pygame.Rect(R_LADO.x, R_LADO.bottom - 158, R_LADO.width, 158)
R_COBRAN = pygame.Rect(R_LADO.x, R_LADO.y + 3 * ALTO_PARADO, R_LADO.width, 132)
R_DATOS = pygame.Rect(R_LADO.x, R_COBRAN.bottom + 12, R_LADO.width, R_LADO.bottom - R_COBRAN.bottom - 12)
_COBRADORES = (('cobra_libres', "Tiros libres"), ('cobra_corners', "Córners"))
# la jugada en bucle: atacas, la pierdes y defiendes, la robas y vuelta a empezar
DURA = {'con': 6000, 'sin': 6000, 'robo': 3200}
SIGUE = {'con': 'sin', 'sin': 'robo', 'robo': 'con'}
_FASE_DE = {'linea': 'sin', 'presion': 'sin', 'entradas': 'sin', 'ritmo': 'con', 'ancho': 'con', 'contra': 'robo'}
MOMENTO = {'con': "Con el balón", 'sin': "Sin el balón", 'robo': "La robaste"}
_CORTO = {'sube': "Vuela", 'guarda': "Se queda", 'saca': "Sale jugando", 'patea': "Al que pase", 'ancla': "Ancla",
          'llega': "Llega al área", 'organiza': "Los hilos", 'baja': "Falso 9", 'espera': "Al borde", 'presiona': "Muerde",
          'cae': "A la banda", 'tapa': "Tapa banda", 'barre_i': "Barre izq.", 'barre_d': "Barre der.", 'abre': "La raya",
          'adentro': "Al área", 'ayuda': "Ayuda"}
RIVAL_ANONIMO = "4-4-2"                             # cómo se paran los grises si no se sabe el rival
VELOCIDAD = 3.8                                    # qué tan rápido llega cada quien a su sitio


def r_pestana(n: int) -> pygame.Rect:
    return pygame.Rect(24 + n * 154, 62, 148, 34)


def r_nivel(palanca: str, nivel: int) -> pygame.Rect:
    n = O.PALANCAS.index(palanca)
    return pygame.Rect(R_LADO.x + 138 + (nivel + 1) * 158, R_LADO.y + n * (ALTO_PALANCAS // len(O.PALANCAS)), 154, 40)


def r_fase(cual: str) -> pygame.Rect:
    return pygame.Rect(R_MANDO.x + (0 if cual == 'esquina' else 306), R_MANDO.y, 302, R_MANDO.height)


def r_papel(n: int) -> pygame.Rect:
    return pygame.Rect(R_LADO.x, R_LADO.y + 66 + n * 72, R_LADO.width, 68)


R_QUITAR = pygame.Rect(R_LADO.right - 186, R_LADO.bottom - 40, 186, 40)
R_CUENTA_ZONAS = pygame.Rect(R_LADO.x, R_LADO.y + 276, R_LADO.width, R_LADO.height - 276)


def r_lado(cual: str, carril: int) -> pygame.Rect:
    """Los botones de «atacar por» (cual='ataque') y «cargar la defensa» (cual='defensa')."""
    return pygame.Rect(R_LADO.x + 138 + (carril + 1) * 158, R_LADO.y + (0 if cual == 'ataque' else 46), 154, 40)


def r_zona(carril: int, altura: int) -> pygame.Rect:
    return pygame.Rect(R_LADO.x + 138 + (carril + 1) * 158, R_LADO.y + 142 + (2 - altura) * 42, 154, 38)


def r_marca(n: int) -> pygame.Rect:
    """0 = nadie; de 1 en adelante, los titulares del rival."""
    return pygame.Rect(R_LADO.x, R_LADO.y + 70 + n * 31, R_LADO.width, 31)


def r_parado(grupo: int, n: int, cuantos: int) -> pygame.Rect:
    ancho = (R_LADO.width - (cuantos - 1) * 10) // cuantos
    return pygame.Rect(R_LADO.x + n * (ancho + 10), R_LADO.y + grupo * ALTO_PARADO + 32, ancho, 36)


def r_cobra(n: int, paso: int) -> pygame.Rect:
    return pygame.Rect(R_LADO.x + 150 if paso < 0 else R_LADO.right - 36, R_COBRAN.y + 40 + n * 46, 36, 36)


# ════════════════════════════════════════════════════════════ lo que se cuenta de unas órdenes

def resumen(ordenes: Any, estilo: str, once: Optional[list] = None) -> list:
    """Las órdenes propias en pedazos cortos: ['línea baja', '2 papeles', 'marca a Fulano']. `once`: llaves de los
    que juegan (los papeles del resto no cuentan)."""
    o, b = O.limpias(ordenes), O.base_de(estilo)
    res = [f"{O.NOMBRE_PALANCA[k]} {O.NIVELES[k][o[k]]}".lower() for k in O.PALANCAS if k in o and o[k] != b[k]]
    if o.get('sin_balon'):
        res.append(f"sin el balón {o['sin_balon']}")
    n = sum(1 for k in o.get('roles') or {} if once is None or k in once)
    if n:
        res.append(f"{n} papel{'es' if n > 1 else ''}")
    if o.get('ataque'):
        res.append(f"ataque por {'izquierda' if o['ataque'] < 0 else 'derecha'}")
    if o.get('defensa'):
        res.append(f"defensa a la {'izquierda' if o['defensa'] < 0 else 'derecha'}")
    if o.get('zonas'):
        res.append(f"{len(o['zonas'])} bloque{'s' if len(o['zonas']) > 1 else ''} de presión")
    if o.get('marca'):
        res.append(f"marca a {o['marca'][1].split()[-1]}")
    if o.get('esquina', 'segundo') != 'segundo' or o.get('libre', 'directo') != 'directo' or o.get('suben', 1) != 1:
        res.append("balón parado")
    return res


def mi_once(equipo: Any, alin: Any) -> list:
    return [equipo.jugadores[i] for i in alin.titulares if 0 <= i < len(equipo.jugadores)]


def texto_resumen(equipo: Any, alin: Any) -> str:
    partes = resumen(getattr(equipo, 'ordenes', None), equipo.estilo_dt, [O.llave(j) for j in mi_once(equipo, alin)])
    if not partes:
        return "Lo que manda el estilo, sin retoques"
    if len(partes) > 2:
        partes = [partes[0], f"{partes[1]} y {len(partes) - 2} más"]
    t = ", ".join(partes)
    return t[0].upper() + t[1:]


# ════════════════════════════════════════════════════════════ abrir, cerrar y el rival

def _rival(estado: dict, equipo: Any, en_partido: bool) -> tuple:
    """(club rival, su once, (local, visitante)) del partido en curso o del próximo; (None, [], None) si no se sabe."""
    try:
        from alpha_football.engine import _once_titular
        modo = estado.get('match_mode') or 'liga'
        if estado.get('team_contexto') == 'amistoso' or (en_partido and modo == 'amistoso'):
            par = (estado.get('amis_local'), estado.get('amis_visitante'))
        elif en_partido or estado.get('team_modo_prepartido'):
            if modo == 'copa':
                par = (estado.get('partido_local_obj'), estado.get('partido_visitante_obj'))
            else:
                p = estado.get('partido_actual')
                ids = (getattr(p, 'local_id', None), getattr(p, 'visitante_id', None))
                par = tuple(next((e for e in estado['liga'].equipos if e.id == i), None) for i in ids)
        else:
            from alpha_football import calendario, competiciones as CP
            ev = calendario.proximo_evento(estado)
            par = (None, CP.equipo_por_nombre(estado, ev['rival']) if ev else None)
        lado = 'v' if par[0] is not None and par[0].id == equipo.id else 'l'
        rival = par[1] if lado == 'v' or par[0] is None else par[0]
        if rival is None or rival is equipo:
            return None, [], None
        ctx = estado.get('sim_ctx') if en_partido else None
        return rival, list(ctx.en_cancha[lado]) if ctx is not None else _once_titular(rival), \
            (par if par[0] is not None and par[1] is not None else None)
    except Exception as e:
        logger.error(f"No se pudo saber contra quién se juega: {e}")
        return None, [], None


def _plan_rival(estado: dict, v: dict, equipo: Any, en_partido: bool) -> dict:
    """Con qué plan juega el rival, hasta donde se sabe: en vivo el de ahora; antes del partido, el que se espera
    (te está mirando: cambia si cambias tus órdenes)."""
    rival, par = v['rival'], v['par']
    ctx = estado.get('sim_ctx') if en_partido else None
    llave = (repr(getattr(equipo, 'ordenes', None)), repr(ctx.planes) if ctx is not None else '')
    if v.get('llave_rival') != llave:
        v['llave_rival'] = llave
        estilo = getattr(rival, 'estilo_dt', '')
        plan = O.plan(rival, estilo)
        try:
            if ctx is not None and par is not None:
                lado = 'v' if par[0].id == equipo.id else 'l'
                plan = O.plan(rival, ctx.estilos.get(lado) or estilo, ctx.planes.get(lado))
            elif par is not None and estado.get('team_modo_prepartido'):
                from alpha_football import ambiente as A
                from alpha_football.ui.prepartido_screen import _ctx_con_plan
                lado = 'v' if par[0].id == equipo.id else 'l'
                amb = A.para_partido(estado, par[0], par[1], estado.get('match_mode') or 'liga')
                plan = O.plan(rival, estilo, _ctx_con_plan(par[0], par[1], equipo, amb).planes.get(lado))
        except Exception as e:
            logger.error(f"No se pudo adivinar el plan del rival: {e}")
        v['plan_rival_hoy'] = plan
    return v['plan_rival_hoy']


def abrir(estado: dict, equipo: Any, alin: Any, en_partido: bool = False) -> None:
    rival, once, par = _rival(estado, equipo, en_partido)
    fr = getattr(getattr(rival, 'alineacion_activa', None), 'formacion', None) or F.FORMACION_DEFECTO
    detalle, pos = F.puestos_detalle(fr), F.posiciones(fr)
    lugar = F.cubrir(list(enumerate(detalle)), list(range(len(once))), once, lambda j: j.overall) if once else {}
    dor = identidad.dorsales(rival) if rival is not None else {}
    ropa = None
    if rival is not None:          # si se confunden, el rival se cambia de camiseta
        ropa = {'nombre': rival.nombre, 'identidad': identidad.alterna(identidad.de(equipo), identidad.de(rival))}
    p = O.plan(equipo, equipo.estilo_dt)
    estado['team_ordenes'] = {
        'tab': 'plan', 'fase': 'con', 't': 0.0, 'mira': O.PALANCAS[0], 'parado': 'esquina', 'sel': 1, 'desde': pygame.time.get_ticks(), 'tick': None,
        'rival': rival, 'ropa': ropa, 'par': par,
        'formacion_rival': fr if rival is not None else RIVAL_ANONIMO,
        'once_rival': [(once[i], detalle[k], pos[k], dor.get(once[i].id)) for k, i in sorted(lugar.items())],
        'dorsales': identidad.dorsales(equipo), 'nuevo': True, 'gasto': O.gasto(p, equipo.estilo_dt),
        'plan_rival': O.plan(rival, rival.estilo_dt) if rival is not None else O.plan(None, '')}



def cerrar(estado: dict) -> None:
    estado.pop('team_ordenes', None)
    estado['team_foco_ordenes'] = True              # el foco vuelve al botón de Dirección


# ════════════════════════════════════════════════════════════ la cancha

def _suave(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _mz(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _px(x: float, y: float, r: pygame.Rect = R_CANCHA) -> tuple:
    return r.x + r.width * x, r.y + r.height * y


def _lugares_sin(v: dict, equipo: Any, alin: Any, p: dict) -> list:
    """Para cada titular, su sitio en el dibujo que se usa sin el balón."""
    forma = p.get('sin_balon') or alin.formacion
    llave = (tuple(alin.titulares), alin.formacion, forma)
    if v.get('llave_sin') != llave:
        orden = (alin.titulares if forma == alin.formacion
                 else F.acomodar_en_puestos(alin.titulares, equipo.jugadores, forma))
        pos = F.posiciones(forma)
        sitio = {i: pos[k] for k, i in enumerate(orden[:len(pos)])}
        v['llave_sin'], v['lugares_sin'] = llave, [sitio.get(i, (.5, .5)) for i in alin.titulares]
    return v['lugares_sin']


def _y_linea(linea: float) -> float:
    """Dónde se para la última línea al defender (0 = arco rival, 1 = el tuyo)."""
    return .70 - .13 * linea


def _separar(yo: list, el: list) -> None:
    """Corre a los rivales que caen encima de los tuyos: que se lea cada camiseta."""
    for _ in range(3):
        for b in el[1:]:
            for a in yo:
                dx, dy = (b[0] - a[0]) * R_JUGADA.width, (b[1] - a[1]) * R_JUGADA.height
                d = math.hypot(dx, dy)
                if d < 44:
                    lado = (1 if dx > 0 else -1) if abs(dx) > 1 else (1 if a[0] < .5 else -1)
                    falta = math.sqrt(44 ** 2 - dy ** 2) if abs(dy) < 44 else 0
                    b[0] = max(.05, min(.95, a[0] + lado * falta / R_JUGADA.width))


def _tramo(v: dict, tocan: int) -> tuple:
    """(en qué pase va la jugada, cuánto lleva de ese pase)."""
    n = max(1, tocan - 1)
    av = .999 if M.LECTURA['quieto'] else min(.999, v['t'] / (DURA[v['fase']] * .86))
    i = min(n - 1, int(av * n))
    return i, av * n - i


def _metas(v: dict, equipo: Any, alin: Any, p: dict) -> tuple:
    """(los míos, los rivales): a dónde va cada uno en este momento de la jugada. El rival responde al plan."""
    fase, contra = v['fase'], p.get('contra', 0)
    det, riv = F.puestos_detalle(alin.formacion), v['plan_rival']
    yl = _y_linea(p['linea'])
    # la última línea rival cuando ataco: con balón largo retrocede, si toco corto sale a buscarme
    yr = .20 + .03 * riv['linea'] - .05 * p['ritmo'] - (.04 if fase == 'con' and p['ancho'] > 0 else 0)
    yo = []
    for k, ((xc, yc), (xs, ys)) in enumerate(zip(F.posiciones(alin.formacion), _lugares_sin(v, equipo, alin, p))):
        if k == 0:
            yo.append([.5, .86 if fase == 'con' else .91 - .03 * p['linea']])
            continue
        arriba = max(0.0, min(1.0, (.70 - ys) / .52))              # 0 = última línea, 1 = delanteros
        defiende = [.5 + (xs - .5) * .92, yl - arriba * (.32 + .08 * p['presion'])]
        a = 1 + (.20 if p['ancho'] > 0 else .36) * p['ancho']
        punta = max(0.0, min(1.0, (.70 - yc) / .50))
        fondo = .60 - .05 * p['linea']
        if p['ancho'] > 0 and det[k] in ('MC', 'MCD', 'MCO'):
            a = .82                                                 # los del medio dejan libre el carril
        ataca = [.5 + (xc - .5) * a, fondo - punta * (fondo - max(.13, yr + .09))]
        if p['ancho'] > 0 and det[k] in ('LD', 'LI', 'CAD', 'CAI'):
            ataca[1] -= .17                                         # el lateral sube
        if fase == 'robo':                                          # guardarla: nadie sale; volando: corren los de arriba
            t = {-1: .12, 0: .40}.get(contra, .35 + .65 * punta)
            q = [_mz(defiende[0], ataca[0], t), _mz(defiende[1], ataca[1], t)]
        else:
            q = ataca if fase == 'con' else defiende
        yo.append([max(.07, min(.93, q[0])), max(.09, q[1])])
    el = []
    for k, (x, y) in enumerate(F.posiciones(v['formacion_rival'])):
        if k == 0:
            el.append([.5, .055])
            continue
        x, punta = 1 - x, max(0.0, min(1.0, (.70 - y) / .52))       # 0 = sus defensas, 1 = sus delanteros
        if fase == 'con':
            q = [.5 + (x - .5) * (.88 + .14 * p['ancho']), yr + punta * .40]
        else:                                                       # atacan: abiertos, y más si los presionas
            tope = yl - .09
            q = [.5 + (x - .5) * (1.04 + .08 * max(0, p['presion']) + .05 * riv['ancho']), .19 + punta * (tope - .19)]
            if fase == 'robo':
                q[1] -= .05 if contra > 0 else 0
        el.append([max(.05, min(.95, q[0])), q[1]])
    if fase == 'sin' and p.get('entradas', 0):                       # uno persigue al del balón: a morder o de escolta
        ruta, _mios = _ruta(v, alin, p)
        i, _f = _tramo(v, len(ruta))
        c = el[ruta[i]]
        q = min((yo[k] for k in range(1, len(yo)) if det[k] != 'DFC'), key=lambda q: math.dist(q, c))
        junto = [c[0], c[1] + (44 if p['entradas'] > 0 else 62) / R_JUGADA.height]
        t = .5 if p['presion'] < 0 else 1.0                          # si la orden es esperar, no llega hasta allá
        q[0], q[1] = _mz(q[0], junto[0], t), _mz(q[1], junto[1], t)
    _separar(yo, el)
    return yo, el


def _avanzar(v: dict, equipo: Any, alin: Any, p: dict) -> None:
    """Corre el reloj de la jugada y acerca a cada uno a su sitio. Con «menos movimiento», una foto quieta."""
    ahora = pygame.time.get_ticks()
    dt = 0.0 if v['tick'] is None else min(.05, (ahora - v['tick']) / 1000)
    v['tick'] = ahora
    quieto = M.LECTURA['quieto']
    if not quieto:
        v['t'] += dt * 1000
        if v['t'] > DURA[v['fase']]:
            v['fase'], v['t'] = SIGUE[v['fase']], 0.0
    k = 1.0 if quieto or 'yo' not in v else 1 - math.exp(-VELOCIDAD * dt)
    v['gasto'] += (O.gasto(p, equipo.estilo_dt) - v['gasto']) * (1.0 if quieto else min(1.0, k * 2))
    metas = _metas(v, equipo, alin, p)
    for nombre, meta in zip(('yo', 'el'), metas):
        if len(v.get(nombre) or ()) != len(meta):
            v[nombre] = [list(q) for q in meta]
        for q, m in zip(v[nombre], meta):
            q[0] += (m[0] - q[0]) * k
            q[1] += (m[1] - q[1]) * k


def _flecha(screen, a: tuple, b: tuple, color, grueso: int = 4, punta: int = 13) -> None:
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    c, s = math.cos(ang), math.sin(ang)
    fin = (b[0] - c * punta * .8, b[1] - s * punta * .8)
    pygame.draw.line(screen, color, a, fin, grueso)
    M.poligono(screen, [b, (b[0] - c * punta - s * punta * .6, b[1] - s * punta + c * punta * .6),
                        (b[0] - c * punta + s * punta * .6, b[1] - s * punta - c * punta * .6)], color)


def _punteada(screen, a: tuple, b: tuple, color, grueso: int = 3, paso: int = 16, corre: float = 0) -> None:
    largo = math.hypot(b[0] - a[0], b[1] - a[1])
    if largo < 1:
        return
    ux, uy = (b[0] - a[0]) / largo, (b[1] - a[1]) / largo
    d = corre % paso - paso
    while d < largo:
        i, f = max(0, d), min(largo, d + paso * .58)
        if f > i:
            pygame.draw.line(screen, color, (a[0] + ux * i, a[1] + uy * i), (a[0] + ux * f, a[1] + uy * f), grueso)
        d += paso


def _curva(a: tuple, b: tuple, comba: float, n: int = 22) -> list:
    """Puntos de un pase con comba (en px hacia un lado)."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    largo = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
    cx, cy = mx - (b[1] - a[1]) / largo * comba, my + (b[0] - a[0]) / largo * comba
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * cx + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * cy + t * t * b[1])
            for t in (i / n for i in range(n + 1))]


def _recortado(pts: list, a: tuple, b: tuple, aire: int = 27) -> list:
    """El pase sin las puntas, para no tapar las camisetas."""
    dentro = [q for q in pts if math.dist(q, a) > aire and math.dist(q, b) > aire]
    return dentro if len(dentro) > 3 else pts


def _balon(screen, centro: tuple, lado: int = 26) -> None:
    M.dibujo(screen, 'balon', (centro[0], centro[1] - 2), lado)


def _reloj(v: dict, ms: int) -> float:
    """0 a 1 en bucle desde el último cambio; con «menos movimiento», el final de la jugada."""
    return 1.0 if M.LECTURA['quieto'] else ((pygame.time.get_ticks() - v['desde']) % ms) / ms


def _recorrido(screen, tramos: list, t: float, alto: bool = False) -> None:
    """El pase dibujado (línea de papel con tinta encima) y el balón en el punto `t` del camino."""
    for pts in tramos:
        pygame.draw.lines(screen, M.PAPEL, False, pts, 9)
        pygame.draw.lines(screen, M.TINTA, False, pts, 4)
        _flecha(screen, pts[-3], pts[-1], M.TINTA, 4, 15)
    u = min(len(tramos) - 1e-6, _suave(t / .85) * len(tramos)) if t < .85 else len(tramos) - 1e-6
    pts = tramos[int(u)]
    x, y = pts[min(len(pts) - 1, int((u - int(u)) * len(pts)))]
    sube = math.sin(math.pi * (u - int(u))) if alto else 0
    _balon(screen, (x, y), int(26 + 12 * sube))


def _ficha(screen, equipo: Any, centro: tuple, dorsal, lado: int = 44) -> None:
    CAM.dibujar(screen, equipo, centro, lado, dorsal)


def _placa(screen, t: str, centro: tuple, fondo=M.TINTA, ancho: int = 106, px: int = 15) -> pygame.Rect:
    """La placa con el nombre, del ancho del texto."""
    t, px = M.caber(t, ancho - 10, px, 'negrita', 14)
    r = pygame.Rect(0, 0, M.fuente(px, 'negrita').size(t)[0] + 12, 20)
    r.center = (int(centro[0]), int(centro[1]))
    r.clamp_ip(R_CANCHA.inflate(-8, -8))
    pygame.draw.rect(screen, M.PAPEL, r.inflate(4, 4))
    pygame.draw.rect(screen, fondo, r)
    if fondo == M.PAPEL:
        pygame.draw.rect(screen, M.TINTA, r, 1)
    M.texto(screen, t, r.center, px, 'negrita', M.PAPEL if fondo != M.PAPEL else M.TINTA, 'center')
    return r


def _cancha(screen) -> None:
    from alpha_football.ui.team_screen import _dibujar_cancha
    _dibujar_cancha(screen, R_CANCHA)


def _espalda(screen, y: float) -> None:
    """El hueco a la espalda de la defensa: más línea alta, más campo regalado."""
    def crear():
        s = pygame.Surface(R_JUGADA.size, pygame.SRCALPHA)
        M.rayas(s, s.get_rect(), (0, 0, 0, 70))
        return s
    r = pygame.Rect(R_JUGADA.x + 18, int(y), R_JUGADA.width - 36, max(0, R_JUGADA.bottom - 18 - int(y)))
    screen.blit(M.capa(('espalda', R_JUGADA.size), crear), r, (18, 0, r.width, r.height))


def _por_centro(forma: str, linea: str) -> list:
    """Los de esa línea, del más centrado al más abierto."""
    pos = F.posiciones(forma)
    return sorted((k for k, t in enumerate(F.puestos(forma)) if t == linea), key=lambda k: abs(pos[k][0] - .5))


def _ruta(v: dict, alin: Any, p: dict) -> tuple:
    """(quiénes tocan el balón, True si son los míos)."""
    fase = v['fase']
    if fase == 'sin':
        df, md, dl = (_por_centro(v['formacion_rival'], t) for t in ('DEF', 'MED', 'DEL'))
        if not (df and md and dl):
            return [1, 2], False
        return ([df[0], dl[0]] if p['presion'] > 0 else [df[0], md[0], df[1 % len(df)], md[-1]]), False
    df, md, dl = (_por_centro(alin.formacion, t) for t in ('DEF', 'MED', 'DEL'))
    if not (df and md and dl):
        return [1, 2, 3], True
    pos, det = F.posiciones(alin.formacion), F.puestos_detalle(alin.formacion)
    if fase == 'robo':
        contra = p.get('contra', 0)
        return ([md[0], dl[0]] if contra > 0 else [md[0], df[0], df[1 % len(df)], md[-1]] if contra < 0 else [df[0], md[0], md[-1]]), True
    banda = [k for k, t in enumerate(det) if t in ('LD', 'CAD')] or [max(md + dl, key=lambda k: pos[k][0])]
    if p['ritmo'] > 0:
        return [df[0], max(dl, key=lambda k: pos[k][0]) if p['ancho'] > 0 else dl[0]], True
    if p['ritmo'] == 0:
        return [df[0], md[0], banda[0] if p['ancho'] > 0 else (md + dl)[1], dl[0]], True
    lado = pos[df[0]][0] <= .5                                      # de un costado al otro, sin saltarse a nadie
    toque = [df[0]] + sorted(md[:3], key=lambda k: pos[k][0], reverse=not lado)
    return toque + ([banda[0]] if p['ancho'] > 0 and lado and banda[0] not in toque else []) + [dl[0]], True


def _carreras(v: dict, alin: Any, p: dict) -> list:
    """[(quién, dx, dy)] las carreras sin balón que pide el plan."""
    det, pos = F.puestos_detalle(alin.formacion), F.posiciones(alin.formacion)
    if v['fase'] == 'sin':
        return []
    if v['fase'] == 'robo':
        arriba = _por_centro(alin.formacion, 'DEL')[:3]
        arriba += [k for k in sorted(range(1, len(pos)), key=lambda k: pos[k][1]) if k not in arriba][:3 - len(arriba)]
        return [(k, 0, -125) for k in arriba] if p.get('contra', 0) > 0 else []
    res = []
    if p['ancho'] > 0:
        res += [(k, 0, -62) for k, t in enumerate(det) if t in ('LD', 'LI', 'CAD', 'CAI')]
    elif p['ancho'] < 0:
        res += [(k, 58 if pos[k][0] < .5 else -58, -20) for k in range(1, len(det)) if pos[k][1] < .55 and abs(pos[k][0] - .5) > .2][-2:]
    if p['ritmo'] > 0:
        res.append((_por_centro(alin.formacion, 'DEL')[0], 0, -56))
    return res


def _presiones(yo: list, el: list, alin: Any, presion: int) -> list:
    """[(mío, rival)] quién le sale a quién: al del balón primero."""
    df = [k for k, t in enumerate(F.puestos_detalle(alin.formacion)) if t in ('POR', 'DFC')]
    libres, pares = [k for k in range(len(yo)) if k not in df], []
    for r in sorted(range(1, len(el)), key=lambda k: el[k][1])[:{-1: 0, 0: 1}.get(presion, 4)]:
        q = min(libres, key=lambda k: math.dist(yo[k], el[r]))
        libres.remove(q)
        pares.append((q, r))
    return pares


def _choque(screen, c: tuple, lado: float) -> None:
    """El golpe de una entrada fuerte."""
    pts = [(c[0] + math.cos(i * math.pi / 9) * lado * (1 if i % 2 == 0 else .55),
            c[1] + math.sin(i * math.pi / 9) * lado * (1 if i % 2 == 0 else .55)) for i in range(18)]
    M.poligono(screen, pts, M.TINTA)
    M.poligono(screen, [(c[0] + (x - c[0]) * .7, c[1] + (y - c[1]) * .7) for x, y in pts], M.PAPEL)


def _cuenta(v: dict, p: dict) -> str:
    """Lo que está pasando, en dos frases: lo que haces tú y lo que responde el rival."""
    if v['fase'] == 'con':
        a = {-1: "Tocan corto y con paciencia", 0: "Avanzan tocando", 1: "Balón largo de una"}[p['ritmo']]
        a += {-1: ", todos por el centro.", 0: ".", 1: ", con las bandas muy arriba."}[p['ancho']]
        return a + {-1: " El rival sale a buscarte.", 0: " El rival espera a media altura.",
                    1: " El rival retrocede para cuidarse la espalda."}[p['ritmo']]
    if v['fase'] == 'robo':
        return {-1: "La robas y la guardas: atrás y de lado, a descansar. El rival corre detrás.",
                0: "La robas y miras: si hay hueco, sales. El rival se acomoda.",
                1: "¡A correr! Salen volando antes de que el rival se acomode."}[p.get('contra', 0)]
    a = {-1: "Esperan sin perseguir", 0: "Presionan lo justo", 1: "Van en manada a morder la salida"}[p['presion']]
    a += {-1: ", todos metidos atrás.", 0: ", con la línea a media altura.", 1: ", con mucho campo a la espalda."}[p['linea']]
    a += {-1: " Acompañan sin tocar a nadie.", 1: " Y meten la pierna."}.get(p.get('entradas', 0), "")
    return a + (" El rival te salta con un pelotazo." if p['presion'] > 0 else " El rival la toca de lado a lado.")


def _cancha_plan(screen, v: dict, equipo: Any, alin: Any, p: dict) -> None:
    from alpha_football.ui.team_screen import _dibujar_cancha
    _dibujar_cancha(screen, R_JUGADA)
    antes = screen.get_clip()
    screen.set_clip(R_JUGADA.inflate(-6, -6))
    fase, quieto = v['fase'], M.LECTURA['quieto']
    yo, el = ([_px(x, y, R_JUGADA) for x, y in v[n]] for n in ('yo', 'el'))
    ruta, mios = _ruta(v, alin, p)
    eq = yo if mios else el
    ruta = [k for k in ruta if k < len(eq)]
    i, lleva_pase = _tramo(v, len(ruta))
    if fase == 'sin':
        y_atras = R_JUGADA.y + R_JUGADA.height * _y_linea(p['linea']) + 30
        v['y_linea'] = y_atras if 'y_linea' not in v or quieto else v['y_linea'] + (y_atras - v['y_linea']) * .1
        _espalda(screen, v['y_linea'])
        _punteada(screen, (R_JUGADA.x + 18, v['y_linea']), (R_JUGADA.right - 18, v['y_linea']), M.TINTA, 5, 26)
    largo = len(ruta) == 2
    tramos = [_curva(eq[a], eq[b], (70 if largo else 14) * (1 if j % 2 else -1)) for j, (a, b) in enumerate(zip(ruta, ruta[1:]))]
    color = M.TINTA if mios else M.GRIS
    for j, pts in enumerate(tramos[:i + 1]):
        corte = _recortado(pts, eq[ruta[j]], eq[ruta[j + 1]])
        pygame.draw.lines(screen, M.PAPEL, False, corte, 8)
        pygame.draw.lines(screen, color, False, corte, 4)
        _flecha(screen, corte[-3], corte[-1], color, 4, 14)
    corre = 0 if quieto else pygame.time.get_ticks() / 24
    for k, dx, dy in _carreras(v, alin, p):
        sale = 32 / math.hypot(dx, dy)
        a = (yo[k][0] + dx * sale, yo[k][1] + dy * sale)
        b = (max(R_JUGADA.x + 12, min(R_JUGADA.right - 12, yo[k][0] + dx * 1.25)), max(R_JUGADA.y + 50, yo[k][1] + dy * 1.25))
        _punteada(screen, a, b, M.TINTA, 4, 13, corre)
        _flecha(screen, (b[0] - dx * .06, b[1] - dy * .06), b, M.TINTA, 4, 14)
    pares = _presiones(yo, el, alin, p['presion']) if fase == 'sin' else []
    for a, b in ((yo[q], el[r]) for q, r in pares):
        d = math.dist(a, b)
        if d > 62:
            t0, t1 = 24 / d, 1 - 24 / d
            _flecha(screen, (_mz(a[0], b[0], t0), _mz(a[1], b[1], t0)), (_mz(a[0], b[0], t1), _mz(a[1], b[1], t1)), M.TINTA, 7, 19)
    entrada = p.get('entradas', 0) if fase == 'sin' else 0
    lleva = el[ruta[i]] if entrada and ruta else None                 # el rival que tiene el balón
    if entrada > 0:
        _choque(screen, lleva, 42 * (1 if quieto else .88 + .12 * math.sin(pygame.time.get_ticks() / 110)))
    elif entrada < 0:                                                 # lo acompañan, pero de lejitos
        for g in range(0, 360, 30):
            pygame.draw.arc(screen, M.TINTA, (lleva[0] - 34, lleva[1] - 34, 68, 68), math.radians(g), math.radians(g + 16), 3)
    for k, c in enumerate(el):
        if v['rival'] is None:
            pygame.draw.circle(screen, M.PAPEL, c, 14)
            pygame.draw.circle(screen, M.GRIS, c, 11)
        else:
            _ficha(screen, v['ropa'], c, None, 32)
    for j, c in zip(mi_once(equipo, alin), yo):
        _ficha(screen, equipo, c, v['dorsales'].get(j.id))
    if tramos:
        f = min(1.0, lleva_pase * 1.35)                            # llega, la controla un instante y sigue
        q = tramos[i][min(len(tramos[i]) - 1, int(f * (len(tramos[i]) - 1)))]
        alto = math.sin(math.pi * f) if largo else 0
        _balon(screen, (q[0] + 15 * (1 - alto), q[1] + 13 * (1 - alto)), int(25 + 13 * alto))
    if entrada > 0:                                                   # la amarilla que asoma
        sube = 1.0 if quieto else _suave(min(1.0, max(0.0, lleva_pase * 3)))
        r = pygame.Rect(int(lleva[0]) + 17, int(lleva[1] - 20 - 20 * sube), 17, 24)
        pygame.draw.rect(screen, AMARILLO, r)
        pygame.draw.rect(screen, M.TINTA, r, 3)
    screen.set_clip(antes)
    if fase == 'sin':
        M.etiqueta(screen, f"Línea {O.NIVELES['linea'][p['linea']].lower()}", (R_JUGADA.x + 10, v['y_linea']), 16, ancla='midleft')
    M.etiqueta(screen, (p.get('sin_balon') if fase == 'sin' else '') or alin.formacion, (R_JUGADA.right - 10, R_JUGADA.bottom - 10), 18,
               ancla='bottomright')
    M.etiqueta(screen, MOMENTO[fase], (R_JUGADA.x + 10, R_JUGADA.y + 10), 18)


def _pie_jugada(screen, v: dict, p: dict, mouse_pos, zonas: list) -> None:
    """La frase bajo la cancha y cuánto falta para que cambie la jugada."""
    r = R_CUENTA
    pygame.draw.rect(screen, M.TINTA, r)
    ancho = r.width - 28
    if M.LECTURA['quieto']:
        ancho = R_OTRA.x - r.x - 26
        M.boton(screen, R_OTRA, "Ver lo que sigue", R_OTRA.collidepoint(mouse_pos), px=16)
        zonas.append((R_OTRA, lambda: v.__setitem__('fase', SIGUE[v['fase']])))
    ls = M.lineas(_cuenta(v, p), ancho, 18, 'negrita', 2)
    for n, linea in enumerate(ls):
        M.texto(screen, linea, (r.x + 14, r.centery - 4 + (n - (len(ls) - 1) / 2) * 23), 18, 'negrita', M.PAPEL, 'midleft')
    if not M.LECTURA['quieto']:
        barra = pygame.Rect(r.x + 14, r.bottom - 8, r.width - 28, 3)
        pygame.draw.rect(screen, M.GRIS, barra)
        pygame.draw.rect(screen, M.PAPEL, (*barra.topleft, round(barra.width * min(1, v['t'] / DURA[v['fase']])), 3))


def _cancha_papeles(screen, v: dict, equipo: Any, alin: Any, p: dict, mouse_pos, zonas: list) -> None:
    _cancha(screen)
    for k, (j, (x, y)) in enumerate(zip(mi_once(equipo, alin), F.posiciones(alin.formacion))):
        cx, cy = _px(x, y)
        cy -= 8
        area = pygame.Rect(int(cx) - 50, int(cy) - 24, 100, 76)
        elegido, encima = k == v['sel'], area.collidepoint(mouse_pos)
        if elegido:
            pygame.draw.circle(screen, M.PAPEL, (int(cx), int(cy)), 31)
            pygame.draw.circle(screen, M.TINTA, (int(cx), int(cy)), 31, 4)
        _ficha(screen, equipo, (cx, cy), v['dorsales'].get(j.id))
        _placa(screen, j.apellido or j.nombre, (cx, cy + 33), M.GRIS if encima and not elegido else M.TINTA)
        rol = p['roles'].get(O.llave(j))
        if rol:
            _placa(screen, _CORTO[rol], (cx, cy + 56), M.PAPEL)
        navegacion.registrar(area, j.apellido or j.nombre)
        zonas.append((area, lambda k=k: v.__setitem__('sel', k)))


def _cancha_marca(screen, v: dict, equipo: Any, once: list, p: dict) -> None:
    """El once rival, que ataca hacia abajo, y tu perro de presa pegado al elegido."""
    _cancha(screen)
    victima = O.marcado(p, [q[0] for q in v['once_rival']])
    perro = O.perro(once) if victima is not None else None
    fase = 0.0 if M.LECTURA['quieto'] else pygame.time.get_ticks() / 520
    for j, _puesto, (x, y), dorsal in v['once_rival']:
        c = _px(1 - x, 1 - y)
        if j is victima:
            c = (c[0] + 16 * math.sin(fase), c[1] + 7 * math.sin(fase * 1.7))
            lado = 1 if c[0] < R_CANCHA.centerx else -1
            d = (c[0] + lado * 50 + 9 * math.sin(fase - .7), c[1] + 26 + 7 * math.sin(fase * 1.7 - .7))
            pygame.draw.circle(screen, M.PAPEL, c, 34)
            _punteada(screen, d, c, M.TINTA, 5, 12, fase * 14)
            pygame.draw.circle(screen, M.TINTA, c, 34, 4)
            _ficha(screen, v['ropa'], c, dorsal, 50)
            if perro is not None:
                _ficha(screen, equipo, d, v['dorsales'].get(perro.id), 50)
                _placa(screen, perro.apellido, (d[0] + lado * 24, d[1] + 36))
            _placa(screen, j.apellido, (c[0], c[1] - 40), M.PAPEL)
        else:
            _ficha(screen, v['ropa'], c, dorsal, 40)
            _placa(screen, j.apellido or j.nombre, (c[0], c[1] + 30), M.GRIS, 104, 14)


def _area(screen) -> None:
    """El área rival de cerca, para el balón parado."""
    def crear():
        w, h = R_CANCHA.size
        s = pygame.Surface((w, h))
        s.fill(DC.CESPED)
        for i in range(0, 12, 2):                                            # el césped cortado a franjas, como en las otras pestañas
            pygame.draw.rect(s, DC.CESPED_2, (0, 56 + i * 41, w, 41))
        pygame.draw.rect(s, DC.VERDE_MED, (0, 0, w, 56))                     # detrás de la raya de fondo
        red = pygame.Rect(w // 2 - 92, 14, 184, 42)
        for x in range(red.x, red.right, 12):
            pygame.draw.line(s, (206, 224, 212), (x, red.y), (x, red.bottom))
        for y in range(red.y, red.bottom, 11):
            pygame.draw.line(s, (206, 224, 212), (red.x, y), (red.right, y))
        pygame.draw.lines(s, DC.TIZA, False, [red.bottomleft, red.topleft, red.topright, red.bottomright], 6)
        pygame.draw.line(s, DC.TIZA, (0, 56), (w, 56), 4)
        for caja in ((70, 56, w - 140, 250), (180, 56, w - 360, 96)):
            pygame.draw.rect(s, DC.TIZA, caja, 3)
        pygame.draw.arc(s, DC.TIZA, (w // 2 - 80, 246, 160, 120), math.pi, 2 * math.pi, 3)
        pygame.draw.circle(s, DC.TIZA, (w // 2, 220), 5)
        pygame.draw.arc(s, DC.TIZA, (w - 34, 24, 64, 64), math.pi, 1.5 * math.pi, 3)
        _punteada(s, (0, h - 96), (w, h - 96), DC.TIZA, 3, 18)
        pygame.draw.rect(s, M.TINTA, (0, 0, w, h), M.BORDE)
        return s
    screen.blit(M.capa(('area', R_CANCHA.size), crear), R_CANCHA)


def _cancha_parado(screen, v: dict, equipo: Any, alin: Any, p: dict) -> None:
    _area(screen)
    once, x0, y0 = mi_once(equipo, alin), R_CANCHA.x, R_CANCHA.y
    en = lambda x, y: (x0 + x, y0 + y)                                       # noqa: E731
    esquina = v['parado'] == 'esquina'
    cobra = D.cobrador(equipo, once, 'cobra_corners' if esquina else 'cobra_libres')
    centrales = [j for j, t in zip(once, F.puestos_detalle(alin.formacion)) if t == 'DFC' and j is not cobra][:3]
    otros = sorted((j for j in once if j is not cobra and j not in centrales and j.posicion != 'POR'), key=lambda j: -j.fisico)[:3]
    if esquina:
        pie = en(572, 74)
        if p['esquina'] == 'corto':
            tramos = [_curva(pie, en(470, 150), 10), _curva(en(470, 150), en(330, 190), 24)]
            sitios = [(458, 172), (318, 212), (250, 150)]
        else:
            fin = en(234, 116) if p['esquina'] == 'segundo' else en(396, 112)
            tramos, sitios = [_curva(pie, fin, 96 if p['esquina'] == 'segundo' else 40)], [(230, 142), (398, 138), (320, 196)]
        quien = (cobra, (552, 104))
    else:
        pie = en(400, 404)
        for x in (300, 334, 368):                                           # la barrera
            pygame.draw.circle(screen, M.PAPEL, en(x, 322), 17)
            pygame.draw.circle(screen, M.GRIS, en(x, 322), 14)
        fin = en(224, 36) if p['libre'] == 'directo' else en(216, 156)
        tramos, sitios = [_curva(pie, fin, -84)], [(212, 184), (430, 170), (320, 200)]
        quien = (cobra, (420, 440))
    for j, s in zip(otros, sitios):
        _ficha(screen, equipo, en(*s), v['dorsales'].get(j.id))
    arriba = ((276, 262), (366, 262), (450, 236)) if esquina else ((276, 236), (370, 236), (470, 236))
    k = v.setdefault('suben', float(p['suben']))
    k = v['suben'] = k + (p['suben'] - k) * (1.0 if M.LECTURA['quieto'] else .14)
    for i, j in enumerate(centrales):
        a, b = (180 + i * 124, 496), arriba[i]
        c = en(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        _ficha(screen, equipo, c, v['dorsales'].get(j.id))
        _placa(screen, j.apellido, (c[0], c[1] + 32))
    _ficha(screen, equipo, en(*quien[1]), v['dorsales'].get(cobra.id), 50)
    _recorrido(screen, tramos, _reloj(v, 2400), True)
    _placa(screen, cobra.apellido, en(quien[1][0], quien[1][1] + 36))
    if not p['suben']:
        M.etiqueta(screen, "Los centrales, en casa", (x0 + 10, R_CANCHA.bottom - 106), 15, ancla='bottomleft')


# ════════════════════════════════════════════════════════════ la columna donde se elige

def _titulo(screen, y: int, t: str, nota: str = '', propia: bool = False) -> None:
    d = M.texto(screen, t, (R_LADO.x, y + 15), 28, 'titulo', ancla='midleft')
    if nota:
        M.texto(screen, nota, (R_LADO.right, y + 16), 16, 'negrita' if propia else 'texto', M.TINTA if propia else M.GRIS,
                'midright', R_LADO.right - d.right - 20)


def _lado_plan(screen, v: dict, equipo: Any, alin: Any, p: dict, mouse_pos, zonas: list, con_raton: bool) -> None:
    b, mias = O.base_de(equipo.estilo_dt), O.limpias(getattr(equipo, 'ordenes', None))
    estilo = NOMBRE_ESTILO.get(equipo.estilo_dt, "tu estilo")

    def poner(cambio: dict, fase: str, mira: Optional[str] = None):
        """La orden, y la jugada salta al momento donde se nota."""
        O.aplicar(equipo, cambio)
        v['fase'], v['t'], v['mira'] = fase, 0.0, mira or v['mira']
    foco = None if con_raton else (navegacion.enfocado() or {}).get('rect')
    dice = None                                    # (palanca, nivel) que se está mirando sin haberla elegido
    for k in O.PALANCAS:
        y = r_nivel(k, 0).centery
        propia = k in mias
        M.texto(screen, O.NOMBRE_PALANCA[k], (R_LADO.x, y - 7), 25, 'titulo', ancla='midleft', ancho=132)
        M.texto(screen, "orden tuya" if propia else "del estilo", (R_LADO.x, y + 14), 14, 'negrita' if propia else 'texto',
                M.TINTA if propia else M.GRIS, 'midleft')
        for nivel, t in O.NIVELES[k].items():
            r = r_nivel(k, nivel)
            puesto, encima = p[k] == nivel, r.collidepoint(mouse_pos)
            if (con_raton and encima) or foco == r:
                dice = (k, nivel)
            M.boton(screen, r, "", encima, marcado=puesto, registrar=False)
            navegacion.registrar(r, t)
            claro = puesto or encima
            del_estilo = b[k] == nivel and propia          # solo hace falta decirlo si lo cambiaste
            M.texto(screen, t, (r.centerx, r.centery - (7 if del_estilo else 0)), 18, 'negrita', M.PAPEL if claro else M.TINTA, 'center',
                    r.width - 12)
            if del_estilo:
                M.texto(screen, "la del estilo", (r.centerx, r.bottom - 10), 14, color=M.GRIS_CLARO if claro else M.GRIS, ancla='center')
            zonas.append((r, lambda k=k, nivel=nivel: poner({k: nivel}, _FASE_DE.get(k, 'sin'), k)))
    k, nivel = dice or (v['mira'], p[v['mira']])
    r = M.vineta(screen, R_DICE)
    nota = (f"Lo trae el {estilo}" if k not in mias else f"Igual que el {estilo}" if p[k] == b[k]
            else f"El {estilo} trae: {O.NIVELES[k][b[k]].lower()}")
    M.texto(screen, nota, (r.right - 14, r.y + 19), 15, color=M.GRIS, ancla='midright')
    M.texto(screen, f"{O.NOMBRE_PALANCA[k]}: {O.NIVELES[k][nivel].lower()}", (r.x + 14, r.y + 19), 18, 'negrita', ancla='midleft')
    ls, px = M.lineas_que_caben(O.DESC[k][nivel], r.width - 28, 17, 'texto', 2, 14)
    for n, linea in enumerate(ls):
        M.texto(screen, linea, (r.x + 14, r.y + (50 if len(ls) == 1 else 42 + n * 19)), px, ancla='midleft')

    y = R_SIN_BALON.y
    _titulo(screen, y + 2, "Sin el balón")
    formas = [''] + [f for f in F.lista_formaciones() if f != alin.formacion]
    actual = p['sin_balon'] if p['sin_balon'] in formas else ''
    for r, t, paso in ((R_SIN_PREV, "◀", -1), (R_SIN_NEXT, "▶", 1)):
        M.boton(screen, r, t, r.collidepoint(mouse_pos))
        nueva = formas[(formas.index(actual) + paso) % len(formas)]
        zonas.append((r, lambda nueva=nueva: poner({'sin_balon': nueva}, 'sin')))
    caja = pygame.Rect(R_SIN_PREV.right, R_SIN_PREV.y, R_SIN_NEXT.x - R_SIN_PREV.right, 36)
    pygame.draw.rect(screen, M.TINTA, caja)
    M.texto(screen, actual or "La misma", (caja.centerx, caja.centery + 1), 26, 'titulo', M.PAPEL, 'center', caja.width - 12)
    oc, _ca = O._sin_balon(equipo, {'sin_balon': actual})
    M.texto(screen, f"Se defienden con el {alin.formacion} de siempre." if not actual else
            "Más gente atrás: sufren menos y llegan menos." if oc < 0 else "Más gente arriba: llegan más y sufren más." if oc > 0
            else "Cambia el dibujo, no el riesgo.", (R_LADO.x, y + 50), 17, ancla='midleft', ancho=R_LADO.width)

    r = M.vineta(screen, R_CANSA, M.TONO)
    g = O.gasto(p, equipo.estilo_dt)
    pct = round((g - 1) * 100)
    M.texto(screen, "Piernas", (r.x + 14, r.y + 24), 28, 'titulo', ancla='midleft')
    M.texto(screen, f"Cansa un {pct} % más que el {estilo} a secas" if pct > 0 else f"Cansa un {-pct} % menos que el {estilo} a secas"
            if pct < 0 else f"Cansa lo mismo que el {estilo} a secas", (r.right - 14, r.y + 25), 17, 'negrita', ancla='midright',
            ancho=r.width - 130)
    pista = pygame.Rect(r.x + 14, r.y + 56, 330, 12)            # el centro es lo que cansa el estilo
    pygame.draw.rect(screen, M.PAPEL, pista)
    x = pista.centerx + int(max(-1.0, min(1.0, (v['gasto'] - 1) / .28)) * pista.width / 2)
    pygame.draw.rect(screen, M.TINTA, (min(x, pista.centerx), pista.y, abs(x - pista.centerx), pista.height))
    pygame.draw.rect(screen, M.TINTA, pista, 2)
    pygame.draw.rect(screen, M.TINTA, (pista.centerx - 2, pista.y - 6, 4, pista.height + 12))
    M.texto(screen, "Descansan", (pista.x, pista.bottom + 14), 15, ancla='midleft')
    M.texto(screen, "Se funden", (pista.right, pista.bottom + 14), 15, ancla='midright')
    hay = any(k in mias for k in O.PALANCAS) or bool(p['sin_balon'])
    M.boton(screen, R_ESTILO, "VOLVER A LO DEL ESTILO", R_ESTILO.collidepoint(mouse_pos), hay, px=17, registrar=hay)
    if hay:
        zonas.append((R_ESTILO, lambda: poner({**{k: None for k in O.PALANCAS}, 'sin_balon': ''}, v['fase'])))


def _aporta(rol: str, j: Any) -> str:
    """Si su técnica sirve para ese papel, con la misma cuenta del motor ('' si el papel no pide pie)."""
    if rol not in ('saca', 'organiza', 'baja'):
        return ''
    oc = O._de_roles({'roles': {O.llave(j): rol}}, O.base_de(''), [j])[0]
    return f"Técnica {j.tecnica}: " + ("tiene pie para esto" if oc > .001 else "con ese pie, regala" if oc < -.001 else "ni suma ni resta")


def _poner_papel(equipo: Any, j: Any, rol: Optional[str]) -> None:
    roles = {k: r for k, r in (O.limpias(getattr(equipo, 'ordenes', None)).get('roles') or {}).items() if k != O.llave(j)}
    O.aplicar(equipo, {'roles': {**roles, O.llave(j): rol} if rol else roles})


def _lado_papeles(screen, v: dict, equipo: Any, alin: Any, p: dict, mouse_pos, zonas: list) -> None:
    once, detalle = mi_once(equipo, alin), F.puestos_detalle(alin.formacion)
    v['sel'] = max(0, min(v['sel'], len(once) - 1))
    j, puesto = once[v['sel']], detalle[v['sel']]
    actual = p['roles'].get(O.llave(j))
    _titulo(screen, R_LADO.y, M.recortar(j.nombre_completo, M.fuente(28, 'titulo'), R_LADO.width))
    papeles = O.roles_de(puesto)
    M.texto(screen, f"{puesto}, media {j.overall}, técnica {j.tecnica}. " + ("¿Qué le pides?" if papeles else "Al arquero no se le pide nada: que ataje."), (R_LADO.x, R_LADO.y + 46), 17,
            color=M.GRIS, ancla='midleft')
    heredado = actual is not None and actual not in papeles       # se lo diste cuando jugaba en otro puesto
    opciones = ([None] + papeles + ([actual] if heredado else [])) if papeles or heredado else []
    for n, rol in enumerate(opciones):
        r = r_papel(n)
        puesta, encima = rol == actual, r.collidepoint(mouse_pos)
        nombre, _g, hace, _peso, gasto = O.ROLES[rol] if rol else ("Normal", '', "Juega lo suyo, sin encargos.", 1.0, 1.0)
        M.boton(screen, r, "", encima, marcado=puesta, registrar=False)
        navegacion.registrar(r, nombre)
        color, suave = (M.PAPEL, M.GRIS_CLARO) if puesta or encima else (M.TINTA, M.GRIS)
        M.texto(screen, nombre, (r.x + 16, r.y + 21), 26, 'titulo', color, 'midleft')
        cansa = "Cansa más" if gasto > 1 else "Cansa menos" if gasto < 1 else ''
        M.texto(screen, ". ".join(t for t in ("De su puesto anterior" if rol and rol == actual and heredado else '',
                                              _aporta(rol, j) if rol else '', cansa) if t), (r.right - 16, r.y + 21), 16,
                color=suave, ancla='midright')
        M.texto(screen, hace, (r.x + 16, r.y + 49), 18, color=color, ancla='midleft', ancho=r.width - 32)
        zonas.append((r, lambda rol=rol: _poner_papel(equipo, j, rol)))
    con = [q for q in once if O.llave(q) in p['roles']]
    M.texto(screen, f"Con papel: {len(con)} de {len(once) - 1}" if con else "Todos juegan normal", (R_LADO.x, R_NORMALES.centery), 18,
            'negrita', ancla='midleft')
    hay = bool(p['roles'])
    M.boton(screen, R_NORMALES, "TODOS EN NORMAL", R_NORMALES.collidepoint(mouse_pos), hay, px=17, registrar=hay)
    if hay:
        zonas.append((R_NORMALES, lambda: O.aplicar(equipo, {'roles': {}})))


def _lado_marca(screen, v: dict, equipo: Any, once: list, p: dict, mouse_pos, zonas: list) -> None:
    rivales = [q for q in v['once_rival'] if q[0].posicion != 'POR']
    todos = [q[0] for q in v['once_rival']]
    victima, sugerido = O.marcado(p, todos), O.crack(todos)
    _titulo(screen, R_LADO.y, "¿A quién le sueltas el perro?")
    vieja = p.get('marca') and victima is None
    M.texto(screen, f"La marca a {p['marca'][1]} no corre: no sale en este once." if vieja else
            f"Los titulares de {v['rival'].nombre}.", (R_LADO.x, R_LADO.y + 48), 17, 'negrita' if vieja else 'texto',
            M.TINTA if vieja else M.GRIS, 'midleft', R_LADO.width)
    for n, q in enumerate([None] + rivales):
        r = r_marca(n)
        j = q[0] if q else None
        elegido = j is victima
        color, suave = M.fila(screen, r, elegido, r.collidepoint(mouse_pos))
        navegacion.registrar(r, j.apellido if j else 'NADIE', sel=elegido)
        if j is None:
            M.texto(screen, "Nadie: que lo marque el que le quede cerca", (r.x + 12, r.centery), 18, 'negrita', color, 'midleft')
        else:
            M.texto(screen, j.overall, (r.x + 12, r.centery), 19, 'negrita', color, 'midleft')
            M.texto(screen, q[1], (r.x + 56, r.centery), 16, color=suave, ancla='midleft')
            M.texto(screen, j.nombre_completo, (r.x + 112, r.centery), 18, color=color, ancla='midleft', ancho=290)
            if j is sugerido:
                M.texto(screen, "★ el que les hace todo", (r.right - 12, r.centery), 16, 'negrita', color, 'midright')
        zonas.append((r, lambda j=j: O.aplicar(equipo, {'marca': [j.id, j.nombre_completo] if j else None})))
    r = M.vineta(screen, R_MARCA_NOTA, M.TONO)
    perro = O.perro(once)
    if victima is None:
        M.texto(screen, "Sin perro de presa", (r.x + 14, r.y + 28), 28, 'titulo', ancla='midleft')
        texto = f"Si eliges a uno, lo persigue {perro.nombre_completo}, tu mejor marcador." if perro else "No tienes quién marque."
    else:
        M.texto(screen, f"{perro.apellido} contra {victima.apellido}", (r.x + 14, r.y + 28), 28, 'titulo', ancla='midleft', ancho=r.width - 28)
        texto = (f"{victima.apellido} rinde un {round((1 - O.MARCA_RINDE) * 100)} % menos y aparece poco. A cambio, {perro.apellido} "
                 f"casi no ataca, se cansa un {round((O.MARCADOR_GASTO - 1) * 100)} % más y se gana las amarillas "
                 f"{O.MARCADOR_TARJETA:g} veces más fácil.")
    M.parrafo(screen, texto, (r.x + 14, r.y + 52, r.width - 28, r.height - 60), 18)


def _lado_parado(screen, v: dict, equipo: Any, alin: Any, p: dict, mouse_pos, zonas: list) -> None:
    once = mi_once(equipo, alin)

    def poner(cambio: dict, vista: Optional[str]):
        O.aplicar(equipo, cambio)
        v['desde'], v['parado'] = pygame.time.get_ticks(), vista or v['parado']
    # lo de fábrica no se guarda: así «sin órdenes» sigue siendo sin órdenes
    grupos = (("Esquina", 'esquina', O.ESQUINAS, 'segundo', 'esquina'), ("Tiro libre", 'libre', O.LIBRES, 'directo', 'libre'),
              ("Los centrales", 'suben', O.SUBEN, 1, None))
    for g, (titulo, clave, opciones, fabrica, vista) in enumerate(grupos):
        y = R_LADO.y + g * ALTO_PARADO
        _titulo(screen, y, titulo)
        for n, (valor, (t, _d)) in enumerate(opciones.items()):
            r = r_parado(g, n, len(opciones))
            M.boton(screen, r, t, r.collidepoint(mouse_pos), marcado=p[clave] == valor, px=19)
            zonas.append((r, lambda valor=valor, clave=clave, fabrica=fabrica, vista=vista:
                          poner({clave: None if valor == fabrica else valor}, vista)))
        M.texto(screen, opciones[p[clave]][1], (R_LADO.x, y + 83), 17, ancla='midleft', ancho=R_LADO.width)

    _titulo(screen, R_COBRAN.y, "Quién cobra")
    campo = sorted((j for j in once if j.posicion != 'POR'), key=lambda j: -j.tecnica)
    for n, (atributo, t) in enumerate(_COBRADORES):
        a, b = r_cobra(n, -1), r_cobra(n, 1)
        M.texto(screen, t, (R_LADO.x, a.centery), 19, 'negrita', ancla='midleft')
        cobra = D.cobrador(equipo, once, atributo)
        a_mano = getattr(equipo, atributo, 0) == cobra.id
        ids = [0] + [j.id for j in campo]
        i = ids.index(cobra.id) if a_mano and cobra.id in ids else 0
        for r, s, paso in ((a, "◀", -1), (b, "▶", 1)):
            M.boton(screen, r, s, r.collidepoint(mouse_pos))

            def cambiar(jid=ids[(i + paso) % len(ids)], atributo=atributo, n=n):
                setattr(equipo, atributo, jid)
                v['desde'], v['parado'] = pygame.time.get_ticks(), 'esquina' if n else 'libre'
            zonas.append((r, cambiar))
        caja = pygame.Rect(a.right, a.y, b.x - a.right, a.height)
        pygame.draw.rect(screen, M.TINTA, caja)
        M.texto(screen, f"{cobra.apellido}, técnica {cobra.tecnica}{'' if a_mano else ' (automático)'}", caja.center, 18, 'negrita', M.PAPEL,
                'center', caja.width - 16)
    r = M.vineta(screen, R_DATOS, M.TONO)
    alto = max(campo, key=lambda j: j.fisico)
    datos = (("El más fuerte arriba", f"{alto.nombre_completo}, físico {alto.fisico}"),
             ("El mejor pie", f"{campo[0].nombre_completo}, técnica {campo[0].tecnica}"),
             ("El once en promedio", f"físico {round(sum(j.fisico for j in campo) / len(campo))}, "
                                     f"técnica {round(sum(j.tecnica for j in campo) / len(campo))}"))
    paso = (r.height - 20) // len(datos)
    for n, (t, d) in enumerate(datos):
        yc = r.y + 10 + n * paso + paso // 2
        M.texto(screen, t, (r.x + 14, yc), 17, ancla='midleft')
        M.texto(screen, d, (r.right - 14, yc), 18, 'negrita', ancla='midright', ancho=r.width - 200)


# ════════════════════════════════════════════════════════════ zonas: carriles y bloques de presión

_X_CARRIL = {-1: .19, 0: .5, 1: .81}


def _r_bloque(carril: int, altura: int) -> pygame.Rect:
    w, h = (R_CANCHA.width - 24) / 3, (R_CANCHA.height - 24) / 3
    return pygame.Rect(round(R_CANCHA.x + 12 + (carril + 1) * w), round(R_CANCHA.y + 12 + (2 - altura) * h), round(w), round(h))


def _flechota(screen, x: float, y0: float, y1: float, grueso: int) -> None:
    a, b = _px(x, y0), _px(x, y1)
    _flecha(screen, (a[0], a[1] + (8 if y1 < y0 else -8)), (b[0], b[1] + (-6 if y1 < y0 else 6)), M.PAPEL, grueso + 8, grueso * 2 + 14)
    _flecha(screen, a, b, M.TINTA, grueso, grueso * 2)


def _trama(screen, r: pygame.Rect) -> None:
    def crear():
        s = pygame.Surface(r.size, pygame.SRCALPHA)
        M.rayas(s, s.get_rect(), (0, 0, 0, 120))
        return s
    screen.blit(M.capa(('presion', r.size), crear), r)
    pygame.draw.rect(screen, M.TINTA, r, 4)


def _cancha_zonas(screen, v: dict, equipo: Any, once: list, puestos: list, p: dict, rival: dict, zonas: list) -> None:
    _cancha(screen)
    for c, h in p['zonas']:
        _trama(screen, _r_bloque(c, h).inflate(-8, -8))
    a = p['ataque']
    if a:
        _flechota(screen, _X_CARRIL[a], .80, .14, 22)
    else:
        for c in C.CARRILES:
            _flechota(screen, _X_CARRIL[c], .66, .34, 8)
    suyo = rival.get('ataque', 0) if v['rival'] is not None else 0
    if suyo:                                       # por dónde nos vienen (espejo: su derecha es nuestra izquierda)
        x = _X_CARRIL[-suyo]
        arriba, abajo = _px(x + .09, .08), _px(x + .09, .62)
        _punteada(screen, arriba, abajo, M.ROJO, 7, 24)
        _flecha(screen, (abajo[0], abajo[1] - 20), abajo, M.ROJO, 7, 22)
    lugar = F.puestos_detalle(equipo.alineacion_activa.formacion)
    xy = F.posiciones(equipo.alineacion_activa.formacion)
    libres = list(range(len(lugar)))
    for j, puesto in zip(once, puestos):
        k = next((k for k in libres if lugar[k] == puesto), libres[0] if libres else 0)
        if k in libres:
            libres.remove(k)
        _ficha(screen, equipo, _px(*xy[k]), v['dorsales'].get(j.id), 34)
    for c, h in p['zonas']:
        r = _r_bloque(c, h)
        _placa(screen, "PRESIÓN", (r.centerx, r.bottom - 22 if h == 2 else r.y + 22))     # arriba manda el aviso rojo
    d = p['defensa']
    if d:
        r = pygame.Rect(0, 0, 176, 30)
        r.center = (int(_px(_X_CARRIL[d], .5)[0]), R_CANCHA.bottom - 27)
        pygame.draw.rect(screen, M.PAPEL, r.inflate(6, 6))
        pygame.draw.rect(screen, M.TINTA, r)
        M.texto(screen, "Cargas la defensa", r.center, 17, 'negrita', M.PAPEL, 'center', r.width - 10)
    if suyo:
        _placa(screen, "Por aquí te llegan", (_px(_X_CARRIL[-suyo], .5)[0], R_CANCHA.y + 24), M.PAPEL, 170, 16)
    for c in C.CARRILES:                             # también se puede tocar la cancha
        for h in (0, 1, 2):
            zonas.append((_r_bloque(c, h), lambda c=c, h=h: _marcar_zona(equipo, c, h)))


def _marcar_zona(equipo: Any, carril: int, altura: int) -> None:
    puestas = O.limpias(getattr(equipo, 'ordenes', None)).get('zonas') or []
    z = [carril, altura]
    if z in puestas:
        O.aplicar(equipo, {'zonas': [q for q in puestas if q != z]})
    elif len(puestas) < C.MAX_ZONAS:
        O.aplicar(equipo, {'zonas': puestas + [z]})


def _cuenta_zonas(mio: tuple, el: tuple, p: dict) -> tuple:
    """(lo que ganas, lo que arriesgas) con el lado, la carga y la presión puestos, contra este rival y con la misma
    cuenta del motor."""
    base = (mio[0], {**p, 'ataque': 0, 'defensa': 0, 'zonas': []}, *mio[2:])
    ventajas = lambda a, b: O.ventajas(*a[:4], *b[:4], a[4], b[4])
    oc, ca = (x - y for x, y in zip(ventajas(mio, el), ventajas(base, el)))
    oc_r, ca_r = (x - y for x, y in zip(ventajas(el, mio), ventajas(el, base)))
    gana, arriesga = [], []
    for valor, texto, bueno in ((oc, "llegas un {n} % {m}", 1), (oc_r, "ellos llegan un {n} % {m}", -1)):
        if abs(valor) >= .005:
            (gana if valor * bueno > 0 else arriesga).append(
                texto.format(n=max(1, round(abs(valor) * 100)), m="más" if valor > 0 else "menos"))
    for valor, texto, bueno in ((ca, "tus llegadas son {m} peligrosas", 1), (ca_r, "las de ellos son {m} peligrosas", -1)):
        if abs(valor) >= .003:
            (gana if valor * bueno > 0 else arriesga).append(texto.format(m="más" if valor > 0 else "menos"))
    pct = round(C.gasto_zonas(p) * 100)
    if pct:
        arriesga.append(f"tus piernas se gastan un {pct} % más")
    return gana, arriesga


def _lado_zonas(screen, v: dict, equipo: Any, once: list, puestos: list, p: dict, rival: dict, mouse_pos, zonas: list,
                estado: dict) -> None:
    nombres = {-1: "Izquierda", 0: "Parejo", 1: "Derecha"}
    for cual, titulo, nota in (('ataque', "Atacar", "por dónde"), ('defensa', "Defender", "qué banda")):
        y = r_lado(cual, 0).centery
        M.texto(screen, titulo, (R_LADO.x, y - 7), 25, 'titulo', ancla='midleft', ancho=132)
        M.texto(screen, nota, (R_LADO.x, y + 14), 14, color=M.GRIS, ancla='midleft')
        for c in C.CARRILES:
            r = r_lado(cual, c)
            M.boton(screen, r, "", r.collidepoint(mouse_pos), marcado=p[cual] == c, registrar=False)
            navegacion.registrar(r, f"{titulo} {nombres[c]}")
            M.texto(screen, nombres[c], r.center, 18, 'negrita',
                    M.PAPEL if p[cual] == c or r.collidepoint(mouse_pos) else M.TINTA, 'center')
            zonas.append((r, lambda cual=cual, c=c: O.aplicar(equipo, {cual: c})))
    y = R_LADO.y + 96
    M.texto(screen, "Presionar", (R_LADO.x, y + 12), 25, 'titulo', ancla='midleft', ancho=132)
    M.texto(screen, f"{len(p['zonas'])} de {C.MAX_ZONAS}", (R_LADO.x, y + 34), 14, color=M.GRIS, ancla='midleft')
    for c in C.CARRILES:
        M.texto(screen, {-1: "Por la izquierda", 0: "Por el centro", 1: "Por la derecha"}[c], (r_zona(c, 2).centerx, y + 30), 15,
                'negrita', ancla='center')
    for h, t in ((2, "Arriba"), (1, "En la mitad"), (0, "Atrás")):
        M.texto(screen, t, (R_LADO.x + 130, r_zona(0, h).centery), 16, 'negrita', ancla='midright')
        for c in C.CARRILES:
            r = r_zona(c, h)
            puesta = [c, h] in p['zonas']
            llena = not puesta and len(p['zonas']) >= C.MAX_ZONAS
            M.boton(screen, r, "", r.collidepoint(mouse_pos) and not llena, marcado=puesta, registrar=False)
            navegacion.registrar(r, f"Zona {c} {h}")
            claro = puesta or (r.collidepoint(mouse_pos) and not llena)
            M.texto(screen, "Presión" if puesta else "—", r.center, 17, 'negrita', M.PAPEL if claro else M.GRIS, 'center')
            zonas.append((r, lambda c=c, h=h: _marcar_zona(equipo, c, h)))

    caja = M.vineta(screen, R_CUENTA_ZONAS, M.TONO)
    hay = bool(p['ataque'] or p['defensa'] or p['zonas'])
    ancho = caja.width - 28
    y = caja.y + 24
    rival_nombre = v['rival'].nombre if v['rival'] is not None else None
    M.texto(screen, f"Contra {rival_nombre}" if rival_nombre else "Sin rival a la vista", (caja.x + 14, y), 26, 'titulo',
            ancla='midleft', ancho=ancho)
    y += 30

    def renglones(titulo: str, texto: str, maximo: int = 3):
        nonlocal y
        M.texto(screen, titulo, (caja.x + 14, y), 17, 'negrita', ancla='midleft')
        ls, px = M.lineas_que_caben(texto, ancho - 92, 17, 'texto', maximo, 14)
        for linea in ls:
            M.texto(screen, linea, (caja.x + 106, y), px, ancla='midleft')
            y += 20
        y += 5

    if rival_nombre is None:
        renglones("Ojo:", "Cuando haya partido en el calendario, aquí sale lo que ganas y lo que arriesgas.")
    else:
        ctx = estado.get('sim_ctx')
        once_r = [q[0] for q in v['once_rival']]
        puestos_r = {id(q[0]): (ctx.puestos.get(id(q[0])) if ctx is not None else None) or q[1] for q in v['once_rival']}
        mio = (equipo, p, equipo.estilo_dt, once, {id(j): q for j, q in zip(once, puestos)})
        el = (v['rival'], rival, v['rival'].estilo_dt, once_r, puestos_r)
        gana, arriesga = _cuenta_zonas(mio, el, p)
        junta = lambda xs, nada: (", ".join(xs)[0].upper() + ", ".join(xs)[1:] + ".") if xs else nada
        renglones("Ganas:", junta(gana, "Nada todavía: todo está parejo." if not hay else "Con esto, nada."))
        renglones("Arriesgas:", junta(arriesga, "Nada."))
        m = C.margenes(once, puestos, None, once_r, list(puestos_r.values()), None)
        mejor = max((-1, 1), key=m.get)
        renglones("Tu camino:", "Por las dos bandas estás parecido con ellos." if abs(m[1] - m[-1]) < 2 else
                  f"Por {C.NOMBRE[mejor]} les sacas más ventaja que por la otra banda.", 2)
        suyas = [t for t in O.lectura(rival, el[2], once) if t.startswith(("Cargan el", "Refuerzan", "Presionan por"))]
        renglones("Ellos:", " ".join(suyas[:2]) or "No cargan ninguna banda ni arman bloques.")
    M.boton(screen, R_QUITAR, "QUITAR TODO", R_QUITAR.collidepoint(mouse_pos), hay, px=17, registrar=hay)
    if hay:
        zonas.append((R_QUITAR, lambda: O.aplicar(equipo, {'ataque': 0, 'defensa': 0, 'zonas': []})))


# ════════════════════════════════════════════════════════════ la pantalla

def _mando(screen, v: dict, mouse_pos, zonas: list) -> None:
    """La fila sobre la cancha: qué momento del juego se mira."""
    if v['tab'] == 'zonas':
        M.texto(screen, "Atacas hacia arriba. Flecha: tu ataque. Rayas: donde presionas.", (R_MANDO.x, R_MANDO.centery), 20,
                'negrita', ancla='midleft', ancho=R_MANDO.width)
        return
    if v['tab'] != 'parado':
        t = ("Toca a uno y dale un encargo" if v['tab'] == 'papeles' else
             f"{v['rival'].nombre} ataca hacia abajo" if v['rival'] is not None else "Sin rival a la vista")
        M.texto(screen, t, (R_MANDO.x, R_MANDO.centery), 20, 'negrita', ancla='midleft', ancho=R_MANDO.width)
        return
    for clave, t in (('esquina', "Esquina"), ('libre', "Tiro libre")):
        r = r_fase(clave)
        # texto propio: que no se confunda con el botón de la columna
        M.boton(screen, r, "", r.collidepoint(mouse_pos), marcado=v['parado'] == clave, registrar=False)
        navegacion.registrar(r, f"VER {t.upper()}")
        M.texto(screen, t, r.center, 18, 'negrita', M.PAPEL if v['parado'] == clave or r.collidepoint(mouse_pos) else M.TINTA, 'center')
        zonas.append((r, lambda clave=clave: v.update({'parado': clave, 'desde': pygame.time.get_ticks()})))


def render(screen, estado: dict, equipo: Any, alin: Any, en_partido: bool, teclas: list, click, mouse_pos) -> None:
    v = estado['team_ordenes']
    p = O.plan(equipo, equipo.estilo_dt)
    if v.pop('nuevo', None):
        navegacion.enfocar(r_pestana(0))
    for ev in teclas:
        if ev.key in (pygame.K_ESCAPE, pygame.K_p, pygame.K_RETURN, pygame.K_KP_ENTER):
            cerrar(estado)
        elif pygame.K_1 <= ev.key <= pygame.K_5:
            v['tab'] = PESTANAS[ev.key - pygame.K_1][0]
        elif ev.key == pygame.K_TAB:
            claves = [c for c, _t in PESTANAS]
            v['tab'] = claves[(claves.index(v['tab']) + (-1 if getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT else 1)) % len(claves)]
    zonas: list = [(R_LISTO, lambda: cerrar(estado))]
    M.papel(screen)
    M.cabecera(screen, "Órdenes en vivo" if en_partido else "Órdenes", mouse_pos,
               f"{equipo.nombre}, {alin.formacion}, {NOMBRE_ESTILO.get(equipo.estilo_dt, '')}", equipo, None, R_LISTO.x - 12)
    M.boton(screen, R_LISTO, "LISTO", R_LISTO.collidepoint(mouse_pos), principal=True)
    pygame.draw.rect(screen, M.PAPEL, R_LISTO, 2)
    rects = [(c, t, r_pestana(n)) for n, (c, t) in enumerate(PESTANAS)]
    M.pestanas(screen, rects, v['tab'], mouse_pos, grupo='ordenes')
    zonas += [(r, lambda c=c: v.__setitem__('tab', c)) for c, _t, r in rects]
    M.texto(screen, "Valen solo para este partido" if en_partido else "Se guardan con el equipo; Cancelar en Dirección las deshace",
            (R_LADO.right, 79), 16, color=M.GRIS, ancla='midright')
    once = mi_once(equipo, alin)
    if en_partido:             # los expulsados y lesionados ya no están
        fuera = getattr(estado.get('sim_ctx'), 'fuera', set())
        once = [j for j in once if id(j) not in fuera]
    if v['tab'] != 'plan':
        v['tick'] = None                           # la jugada espera mientras se mira otra pestaña
        _mando(screen, v, mouse_pos, zonas)
    if v['tab'] == 'plan':
        _avanzar(v, equipo, alin, p)
        _cancha_plan(screen, v, equipo, alin, p)
        _pie_jugada(screen, v, p, mouse_pos, zonas)
        _lado_plan(screen, v, equipo, alin, p, mouse_pos, zonas, bool(estado.get('nav_raton')))
    elif v['tab'] == 'papeles':
        _cancha_papeles(screen, v, equipo, alin, p, mouse_pos, zonas)
        _lado_papeles(screen, v, equipo, alin, p, mouse_pos, zonas)
    elif v['tab'] == 'marca':
        if v['once_rival']:
            _cancha_marca(screen, v, equipo, once, p)
            _lado_marca(screen, v, equipo, once, p, mouse_pos, zonas)
        else:
            _cancha(screen)
            M.vacio(screen, R_LADO, 'lupa', "Todavía no hay a quién perseguir.",
                    "Aquí salen los titulares del próximo rival cuando haya partido en el calendario.")
    elif v['tab'] == 'zonas':
        ctx = estado.get('sim_ctx') if en_partido else None
        de_hoy = ctx.puestos if ctx is not None else {}
        puestos = [de_hoy.get(id(j)) or q for j, q in zip(mi_once(equipo, alin), F.puestos_detalle(alin.formacion))]
        puestos = [q for j, q in zip(mi_once(equipo, alin), puestos) if j in once]
        suyo = _plan_rival(estado, v, equipo, en_partido) if v['rival'] is not None else O.plan(None, '')
        _cancha_zonas(screen, v, equipo, once, puestos, p, suyo, zonas)
        _lado_zonas(screen, v, equipo, once, puestos, p, suyo, mouse_pos, zonas, estado)
    else:
        _cancha_parado(screen, v, equipo, alin, p)
        _lado_parado(screen, v, equipo, alin, p, mouse_pos, zonas)
    if click:
        accion = next((f for r, f in zonas if r.collidepoint(click)), None)
        if accion is not None:
            accion()


# ════════════════════════════════════════════════════════════ ayuda (tecla H)

def ayuda(estado: dict) -> list:
    v = estado['team_ordenes']
    tabs = r_pestana(0).unionall([r_pestana(n) for n in range(1, len(PESTANAS))])
    its = [(tabs, "Pestañas", "El plan, los papeles, la marca, el balón parado y las zonas (teclas 1 a 5 o Tab).")]
    if v['tab'] == 'plan':
        its += [
            (R_JUGADA, "La jugada", "Atacas, la pierdes, defiendes y la robas, en bucle. El rival responde a lo que ordenas."),
            (R_CUENTA, "Qué está pasando", "Línea continua: pase. Punteada: carrera. Gruesa: presión. Las rayas son el campo que regalas atrás."),
            (r_nivel(O.PALANCAS[0], -1).unionall([r_nivel(O.PALANCAS[-1], 1)]), "Las órdenes",
             "Al tocar una, la jugada salta a donde se nota. Lo que ordenes manda y se queda aunque cambies de estilo."),
            (R_DICE, "Para qué sirve", "Lo que hace la opción que tienes enfocada o elegida."),
            (R_SIN_BALON, "Sin el balón", "Pueden defender con otra formación. ◀ ▶ la cambian; «La misma» la quita."),
            (R_CANSA, "Piernas", "Cuánto más o menos cansa el plan que tu estilo a secas."),
            (R_ESTILO, "Volver a lo del estilo", "Borra las palancas y el dibujo sin balón. Papeles, marca y balón parado se quedan.")]
    elif v['tab'] == 'papeles':
        its += [(R_CANCHA, "Tus titulares", "Clic en uno para darle un papel. La etiqueta blanca es el que ya tiene."),
                (r_papel(0).unionall([r_papel(5)]), "Papeles", "Dependen de su puesto. «Normal» se lo quita."),
                (R_NORMALES, "Todos en normal", "Quita todos los papeles de una.")]
    elif v['tab'] == 'marca':
        its += [(r_marca(0).unionall([r_marca(10)]), "A quién", "Los titulares del próximo rival. La estrella es el que más daño hace."),
                (R_MARCA_NOTA, "El precio", "Quién lo persigue y lo que te cuesta: piernas, ataque y amarillas.")]
    elif v['tab'] == 'zonas':
        its += [(R_CANCHA, "La cancha", "La flecha es tu ataque y las rayas tus bloques. En rojo, por dónde te llegan. También se toca."),
                (r_lado('ataque', -1).unionall([r_lado('defensa', 1)]), "Los lados",
                 "Atacar por donde tus hombres son mejores rinde; cargar la defensa cierra una banda y suelta la otra."),
                (r_zona(-1, 2).unionall([r_zona(1, 0)]), "Presión",
                 "Hasta tres bloques. Cada uno tapa su carril, destapa los otros y cansa. Arriba se puede robar."),
                (R_CUENTA_ZONAS, "La cuenta", "Lo que ganas y arriesgas contra este rival, con las mismas cuentas del partido.")]
    else:
        its += [(R_CANCHA, "La jugada", "Así se cobra con lo que tienes puesto."),
                (r_parado(0, 0, 3).unionall([r_parado(2, 1, 2)]), "Cómo se cobra", "La esquina, el tiro libre y si los centrales van al área."),
                (R_COBRAN, "Quién cobra", "◀ ▶ cambian al cobrador; en automático cobra el de mejor técnica."),
                (R_DATOS, "Con qué cuentas", "Fuerza para el centro, técnica para el primer palo o en corto.")]
    return its + [(R_LISTO, "Listo", "Vuelve a Dirección con lo que pusiste (Esc o P).")]
