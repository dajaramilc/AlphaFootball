# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — EL GRITO DE GOL, DIBUJADO Y ESCOGIDO
Qué clase de momento es un gol, qué se grita en ese momento y cómo se dibuja ese grito en la página del gol (gol_animado.py).

- momento_de(...): el momento ('normal', 'chilena', 'agonico', 'empate', 'rival'…); SUENA dice qué grito de sonidos.py le toca.
- frase(ev, momento, ajeno): el texto, siempre el mismo para el mismo gol y nunca dos veces seguidas el mismo.
- preparar(p): pinta las letras. dibujar(s, p, ms, origen, corre, quieto): el grito en ese instante; nace en `origen` (la red).
Un «|» en la frase es un cambio de renglón.
"""
from __future__ import annotations

import math
import random

import pygame

from alpha_football.ui import manga as M
from alpha_football.ui.muneco import PAPEL, TINTA, ruido

AGONICO = 85
FRIO = (186, 186, 186)
# momento -> lo que se grita
FRASES = {
    'normal': ("¡GOOOOL!", "¡GOL, GOL,|GOOOL!", "¡GOOOOOOL!"),
    'golazo': ("¡GOLAZO!", "¡QUÉ|PEGADA!", "¡PÓNGANLE|MARCO!"),
    'chilena': ("¡DE CHILENA!", "¡PATAS|ARRIBA!", "¡DE|ESPALDAS!"),
    'volea': ("¡VOLEAZO!", "¡SIN QUE|CAIGA!", "¡DE|PRIMERA!"),
    'angulo': ("¡AL ÁNGULO!", "¡CHAO,|TELARAÑA!", "¡DONDE NO|BARREN!"),
    'lejos': ("¡GOLAZO!", "¡DESDE|SU CASA!", "¡MISILAZO!"),
    'vaselina': ("¡QUÉ|CUCHARA!", "¡DE|SOMBRERO!"),
    'palo': ("¡PALO Y|ADENTRO!", "¡BESÓ|EL PALO!"),
    'cabezazo': ("¡DE CABEZA!", "¡CABEZAZO!", "¡QUÉ|TESTAZO!"),
    'palomita': ("¡PALOMITA!", "¡VOLÓ Y|LA METIÓ!"),
    'empujada': ("¡CON LA|CANILLERA!", "¡ESTABA|AHÍ!"),
    'penal': ("¡DE PENAL!", "¡SIN|TEMBLAR!", "¡BOMBAZO!"),
    'panenka': ("¡A LO|PANENKA!", "¡QUÉ|DESCARO!"),
    'agonico': ("¡SOBRE|LA HORA!", "¡AGÓNICO!", "¡QUE NADIE|SE VAYA!"),
    'titulo': ("¡HUELE|A COPA!", "¡ABRAN LA|VITRINA!"),
    'empate_agonico': ("¡SOBRE|LA HORA!", "¡TODAVÍA|RESPIRA!", "¡CON EL|ÚLTIMO AIRE!"),
    'empate': ("¡EMPATAMOS!", "¡AQUÍ NO|PASÓ NADA!", "¡A BARAJAR|DE NUEVO!"),
    'remontada': ("¡LO DIMOS|VUELTA!", "¿QUIÉN DIJO|MIEDO?"),
    'descuento': ("¡AÚN HAY|PARTIDO!", "¡A SACAR|RÁPIDO!", "¡VAMOS,|VAMOS!"),
    'manita': ("¡MANITA!", "¡CINCO|DEDOS!"),
    'goleada': ("¡OTRO|MÁS!", "¡YA PERDIMOS|LA CUENTA!", "¡PERDÓN,|PERDÓN!"),
    'triplete': ("¡TRIPLETE!", "¡EL BALÓN|ES SUYO!"),
    'poker': ("¡OTRA VEZ|ÉL!", "¡NO SE|CANSA!"),
    'tanda': ("¡ADENTRO!", "¡SE|ACABÓ!"),
    'contra': ("¡EN CONTRA!", "¡GRACIAS,|CRACK!", "¡UY…|GOL!"),
    'rival': ("gol.", "Gol de ellos.", "Gol, dicen."),
    'contra_rival': ("Ay, no.", "En la propia."),
}
# el que mira de afuera no dice «empatamos»
AJENAS = {'empate': ("¡EMPATE!", "¡AQUÍ NO|PASÓ NADA!"), 'remontada': ("¡SE DIO|VUELTA!", "¿QUIÉN DIJO|MIEDO?"), 'titulo': ("¡HUELE|A COPA!", "¡QUÉ|FINAL!")}
# momento -> el grito de sonidos.gol; el que no está, 'normal'
SUENA = {**dict.fromkeys(('golazo', 'chilena', 'volea', 'angulo', 'lejos', 'vaselina'), 'golazo'), **dict.fromkeys(('cabezazo', 'palomita', 'empujada'), 'cabeza'),
         **dict.fromkeys(('penal', 'panenka'), 'penal'), **dict.fromkeys(('agonico', 'empate_agonico', 'titulo', 'tanda'), 'agonico'),
         **dict.fromkeys(('empate', 'remontada'), 'empate'), **dict.fromkeys(('manita', 'goleada', 'triplete', 'poker'), 'goleada'),
         **dict.fromkeys(('rival', 'contra_rival'), 'rival'), 'descuento': 'descuento', 'contra': 'contra'}
# cómo se acomodan las letras: en 'recta', en 'diagonal', 'partida' (la página se corta en dos), 'desborda' (no caben en su cuadro),
# en 'dos' renglones, 'torpe' (se caen) o 'fria'
COMPONE = {**dict.fromkeys(('chilena', 'angulo', 'lejos', 'descuento', 'palomita', 'penal'), 'diagonal'), **dict.fromkeys(('agonico', 'empate_agonico', 'titulo', 'remontada', 'tanda'), 'partida'),
           **dict.fromkeys(('golazo', 'volea', 'manita', 'goleada', 'triplete', 'panenka'), 'desborda'), **dict.fromkeys(('empate', 'poker', 'palo', 'empujada', 'vaselina'), 'dos'),
           **dict.fromkeys(('contra',), 'torpe'), **dict.fromkeys(('rival', 'contra_rival'), 'fria')}
ANGULO = {'recta': 4, 'diagonal': 9, 'partida': 5, 'desborda': 4, 'dos': 4, 'torpe': 0, 'fria': 0}
DE_CLASE = ('chilena', 'volea', 'angulo', 'lejos', 'vaselina', 'palo', 'penal', 'panenka', 'cabezazo', 'palomita', 'empujada')
PX = 240                                    # a qué tamaño se pintan las letras antes de estirarlas
R_LLENA = pygame.Rect(50, 26, 1180, 420)    # el grito recién salido, solo en la página
X_FINAL, W_FINAL = 536, 722                 # y al lado del que marcó
_azar = random.Random()                     # aparte: el azar del partido no se toca
_dichas: list = []                          # (gol, momento, frase) de los últimos
_ultima: dict = {}


# ════════════════════════════════════════════════════════════ curvas
def _01(t: float) -> float:
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def _frena(t: float) -> float:
    return 1 - (1 - _01(t)) ** 3


def _acelera(t: float) -> float:
    return _01(t) ** 3


def _suave(t: float) -> float:
    t = _01(t)
    return t * t * (3 - 2 * t)


def _rebote(t: float) -> float:
    """Llega pasándose un poco y vuelve."""
    t = _01(t) - 1
    return 1 + 2.4 * t ** 3 + 1.4 * t ** 2


def _mix(a, b, t):
    return a + (b - a) * t


# ════════════════════════════════════════════════════════════ qué se grita
def momento_de(clase: str, tono: str, antes: tuple, minuto: int, abajo: int = 0, suyos: int = 1, final: bool = False, tanda: bool = False) -> str:
    """`antes`: goles (del que marca, del otro) antes de este; `abajo`: por cuánto llegó a perder; `suyos`: los que lleva el goleador."""
    a, b = antes
    if tono == 'rival':
        return 'contra_rival' if clase == 'contra' else 'rival'
    if clase == 'contra':
        return 'contra'
    if tanda:
        return 'tanda'
    if a == b and final and minuto >= 75:
        return 'titulo'
    if minuto >= AGONICO and a == b:
        return 'agonico'
    if minuto >= AGONICO and a == b - 1:
        return 'empate_agonico'
    if a == 4:
        return 'manita'
    if suyos >= 3:
        return 'triplete' if suyos == 3 else 'poker'
    if a > 4:
        return 'goleada'
    if a == b and abajo >= 1:
        return 'remontada'
    if clase in ('chilena', 'volea', 'angulo', 'lejos'):
        return clase
    if a == b - 1:
        return 'empate'
    if a <= b - 2:
        return 'descuento'
    return clase if clase in DE_CLASE else 'golazo' if clase == 'libre' else 'normal'


def frase(ev: dict, momento: str, ajeno: bool = False) -> str:
    """El mismo gol se planea varias veces (al alistarlo y al mostrarlo): siempre le toca la misma frase."""
    for quien, m, t in _dichas:
        if quien is ev and m == momento:
            return t
    hay = (AJENAS if ajeno and momento in AJENAS else FRASES)[momento]
    t = _azar.choice([x for x in hay if x != _ultima.get(momento)] or hay)
    _ultima[momento] = t
    _dichas.append((ev, momento, t))
    del _dichas[:-24]
    return t


def _raices(t: str) -> set:
    limpio = ''.join(c if c.isalpha() else ' ' for c in t.upper())
    return {w[:5] for w in limpio.split() if len(w) >= 4}


def repite(a: str, b: str) -> bool:
    """Si dos letreros dicen lo mismo («¡DE CHILENA!» y «De chilena»)."""
    return bool(_raices(a) & _raices(b))


# ════════════════════════════════════════════════════════════ las letras
def _pinta(ch: str, semilla: int, dentro, giro: float, frio: bool) -> tuple:
    """(imagen recortada, corrimiento de su centro respecto al del renglón). El borde es de pincel: más gordo por un lado que por otro."""
    f = M.fuente(PX, 'titulo')
    aire, (w, h) = 46, f.size(ch)
    s = pygame.Surface((w + aire * 2, h + aire * 2), pygame.SRCALPHA)
    cuerpo = f.render(ch, True, dentro)
    if not frio:
        tinta, papel = f.render(ch, True, TINTA), f.render(ch, True, PAPEL)
        trazo = [(i * math.tau / 32, 12 + 13 * ruido(i // 3 + semilla * 13)) for i in range(32)]
        for img, mas in ((papel, 8), (tinta, 0)):
            for a, r in trazo:
                s.blit(img, (aire + round(math.cos(a) * (r + mas)) + 4, aire + round(math.sin(a) * (r + mas)) + 5))
        vetas = pygame.Surface((w, h), pygame.SRCALPHA)               # el pincel se va quedando seco por abajo
        for i in range(5):
            y, x, largo = h * (.44 + .068 * i), w * (ruido(i + semilla * 7) - .25), w * (.3 + .6 * ruido(i + semilla * 5 + 40))
            pygame.draw.polygon(vetas, TINTA, [(x, y), (x + largo, y - 9), (x + largo * .8, y - 9 + 2 + 4 * ruido(i + semilla))])
        molde = f.render(ch, True, (255, 255, 255))
        vetas.blit(molde, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        s.blit(cuerpo, (aire, aire))
        s.blit(vetas, (aire, aire))
    else:
        s.blit(cuerpo, (aire, aire))
    if giro:
        s = pygame.transform.rotozoom(s, giro, 1)
    r = s.get_bounding_rect()
    centro = s.get_width() / 2, s.get_height() / 2 + h * (.485 - .5)
    return s.subsurface(r).copy(), (r.centerx - centro[0], r.centery - centro[1])


_pintadas: dict = {}


def _letra(ch: str, semilla: int, dentro, giro: float, frio: bool) -> tuple:
    clave = (ch, semilla, dentro, giro, frio)
    if clave not in _pintadas:
        while len(_pintadas) > 90:
            _pintadas.pop(next(iter(_pintadas)), None)
        _pintadas[clave] = _pinta(*clave)
    return _pintadas[clave]


def compone(p: dict) -> str:
    c = COMPONE.get(p['momento'], ('recta', 'diagonal')[p.get('n', 0) % 2])
    return 'recta' if c == 'partida' and '|' not in p['grito'] else c


def _renglones(p: dict) -> list:
    """[[letra, ...], ...]: cada letra es un dict con su imagen, su ancho y si se estira."""
    if p.get('letras') is None:
        como, r, n = compone(p), [], 0
        filas = p['grito'].split('|')
        base = {'recta': 3, 'diagonal': 7, 'fria': 0}.get(como, 4)
        estira = 'OÓ' if set(p['grito']) & set('OÓ') else 'AÁ'
        for k, fila in enumerate(filas):
            dentro = ((64, 64, 64) if p['clase'] == 'contra' else FRIO) if como == 'fria' else M.ROJO if como == 'partida' and k == 1 else PAPEL
            letras = []
            for ch in fila:
                a = M.fuente(PX, 'titulo').size(ch)[0]
                if ch != ' ':
                    giro = round((ruido(n * 3 + 2) - .5) * 34) if como == 'torpe' else base + round((ruido(n + 5) - .5) * 5) if base else 0
                    img, corre = _letra(ch, n % 7, dentro, giro, como == 'fria')
                    letras.append({'img': img, 'corre': corre, 'ancho': a + (3 if como == 'fria' else 13), 'o': ch in estira and como not in ('fria', 'torpe'), 'n': n, 'abre': ch in '¡¿', 'tilde': ch in 'ÁÉÍÓÚÑ'})
                else:
                    letras.append({'img': None, 'ancho': a, 'o': False, 'n': n})
                n += 1
            r.append(letras)
        p['cuantas'], p['letras'] = n, r
    return p['letras']


def preparar(p: dict) -> None:
    _renglones(p)


def _crece(como: str, u: float, fila: int, filas: int) -> float:
    """Cuánto más grande es la letra que va en la parte `u` (0 a 1) de su renglón."""
    if como == 'diagonal':
        return .74 + .5 * u
    if como == 'desborda':
        return .92 + .42 * abs(2 * u - 1) ** 1.6
    if como == 'recta':
        return .92 + .2 * math.sin(math.pi * u)
    return 1.0


def acomoda(p: dict, caja: pygame.Rect, e: float) -> list:
    """[(letra, x, y, ancho por, alto por)] del grito dentro de `caja`; `e`: cuánto se estiran las oes (1, nada)."""
    como, filas = compone(p), _renglones(p)
    pesos = [.42, .58] if len(filas) == 2 and como != 'fria' else [1 / len(filas)] * len(filas)
    baja = math.tan(math.radians(ANGULO[como]))
    mayusculas, r, y = PX * .715, [], float(caja.y)
    for k, (letras, peso) in enumerate(zip(filas, pesos)):
        alto, total = caja.height * peso, sum(x['ancho'] for x in letras) or 1
        tam, x = [], 0.0
        for q in letras:
            g = _crece(como, (x + q['ancho'] / 2) / total, k, len(filas))
            g = min(g, .95) if q.get('abre') else g                  # el signo que abre cuelga: que no pise lo de abajo
            tam.append((g * (1 + (e - 1) if q['o'] else 1), g * (1 + (e - 1) * .45 if q['o'] else 1)))
            x += q['ancho']
        largo = sum(q['ancho'] * t[0] for q, t in zip(letras, tam)) + 26
        sx, sube = caja.width / largo, baja * (.6 if len(filas) == 2 else 1)
        alta = mayusculas * max(t[1] for t in tam) * (1.1 if como == 'desborda' else 1.2)
        tilde = mayusculas * .24 * max((t[1] for q, t in zip(letras, tam) if q.get('tilde')), default=0)      # lo que asoma por encima
        alta += tilde
        if como == 'fria':
            sx = sy = min(sx, .5)
        else:                                                      # que quepa con lo que sube el renglón, sin letras aplastadas
            sx = min(sx, 1.2 * (alto - 14) / (alta + sube * largo * 1.2))
            sy = min((alto - 14 - sube * largo * sx) / alta, sx * 1.9)
        ancho = largo * sx
        cx, cy = caja.centerx, y + alto / 2 + tilde * sy / 2
        if len(filas) == 2 and como in ('dos', 'partida'):         # un renglón a cada lado
            cx += (caja.width - ancho) / 2 * (-1 if k == 0 else 1)
        x = cx - ancho / 2 + 13 * sx
        for q, (tx, ty) in zip(letras, tam):
            a = q['ancho'] * tx * sx
            if q['img'] is not None:
                lx = x + a / 2
                r.append((q, lx + q['corre'][0] * tx * sx, cy - (lx - cx) * sube + q['corre'][1] * ty * sy, tx * sx, ty * sy))
            x += a
        y += alto
    return r


def caja_final(rotulos: int) -> pygame.Rect:
    return pygame.Rect(X_FINAL, 20, W_FINAL, (500, 420, 356)[min(2, rotulos)])


def _tam(p: dict, q: dict, w: int, h: int) -> pygame.Surface:
    """La letra a ese tamaño; se guarda porque casi todas se quedan quietas."""
    guarda = p.setdefault('tamanos', {})
    clave = q['n'], w, h
    if clave not in guarda:
        if len(guarda) > 120:
            guarda.clear()
        guarda[clave] = pygame.transform.smoothscale(q['img'], (w, h))
    return guarda[clave]


def aliento(ms: float, dura: float) -> float:
    """De 0 a 1: cuánto se está gritando. Sube con el grito y se queda sin aire al final."""
    return _frena(ms / (dura * .5)) * (1 - .55 * _suave((ms / dura - .62) / .38))


def cuadro(s, p: dict, caja: pygame.Rect, ms: float) -> None:
    """Lo que va detrás de las letras: el cuadro del que se salen o la página partida."""
    como, k = compone(p), p['k']
    u = _frena((ms - 30 * k) / (260 * k))
    if como == 'desborda' and u > 0:
        r = caja.inflate(-caja.width * .13, -caja.height * .34)
        w, h = r.width / 2 * u, r.height / 2
        for mas, color in ((8, PAPEL), (0, TINTA)):
            M.poligono(s, [(r.centerx - w - mas, r.centery - h + 20 - mas), (r.centerx + w + mas, r.centery - h - 20 - mas),
                           (r.centerx + w - 14 + mas, r.centery + h - 12 + mas), (r.centerx - w + 14 - mas, r.centery + h + 14 + mas)], color)
    elif como == 'partida' and u > 0:
        y0, y1 = caja.y + caja.height * .44 + 52, caja.y + caja.height * .44 - 52     # el corte sube hacia la derecha
        x = M.ANCHO - (M.ANCHO + 60 - (caja.x - 40)) * u
        yx = _mix(y0, y1, (x - caja.x) / caja.width)
        yd = _mix(y0, y1, (M.ANCHO + 20 - caja.x) / caja.width)
        fondo = caja.bottom + 6
        M.poligono(s, [(x - 30, yx - 12), (M.ANCHO + 20, yd - 12), (M.ANCHO + 20, fondo + 2), (x + 34, fondo + 26)], TINTA)
        M.poligono(s, [(x, yx), (M.ANCHO + 20, yd), (M.ANCHO + 20, fondo - 10), (x + 52, fondo + 12)], PAPEL)


def dibujar(s, p: dict, ms: float, origen: tuple, corre: float, rotulos: int = 0, quieto: bool = False) -> None:
    """`ms` desde que empieza el grito; `corre`: de 0 (solo en la página) a 1 (al lado del que marcó)."""
    k, como = p['k'], compone(p)
    dura = p['tiempos'][3] + p['tiempos'][4]
    aire = 0 if como == 'fria' else aliento(ms, dura)
    fin = caja_final(rotulos)
    caja = pygame.Rect(*(round(_mix(a, b, corre)) for a, b in zip(R_LLENA, fin)))
    if como == 'fria':
        caja = pygame.Rect(round(_mix(320, fin.x, corre)), 150, 640 if corre < 1 else fin.width, 190)
    cuadro(s, p, caja, ms)
    paso = min(42.0, 330 / max(1, _renglones(p) and p['cuantas']))
    vibra = 0 if quieto or como in ('fria', 'torpe') else 3.2 * aire
    turno = int(ms / 34)
    for q, x, y, ax, ay in acomoda(p, caja, 1 + .42 * aire):
        t = 1.0 if quieto else (ms - (30 + q['n'] * paso) * k) / (280 * k)
        if t <= 0:
            continue
        w, h = q['img'].get_width() * ax, q['img'].get_height() * ay
        if como == 'fria':
            y += 0 if quieto else 10 * (1 - _suave(t))
        elif como == 'torpe':                                          # caen de una en una y la última no se sostiene
            y += -460 * (1 - _01(t * 1.2) ** 2) - 34 * abs(math.sin(_01(t - .83) * math.pi * 1.4)) * (1 - _01(t - .9)) + (ruido(q['n'] + 9) - .5) * 40
        elif t < 1:                                                    # sale de la red hacia su sitio
            v, g = _frena(t * 1.15), max(.1, _rebote(t))
            x, y, w, h = _mix(origen[0], x, v), _mix(origen[1], y, v), w * g, h * g
        if vibra:
            f = vibra * (1.7 if q['o'] else 1)
            x += (ruido(turno * 7 + q['n'] * 31) - .5) * 2 * f
            y += (ruido(turno * 11 + q['n'] * 17) - .5) * 2 * f
            if q['o']:                                                 # las oes tiemblan de tamaño, como la garganta
                h *= 1 + .035 * aire * (ruido(turno * 5 + q['n']) - .5) * 2
        img = _tam(p, q, max(2, round(w / 4) * 4), max(2, round(h / 4) * 4))
        s.blit(img, img.get_rect(center=(round(x), round(y))))


def apellido(s, p: dict, texto: str, ms: float, origen: tuple) -> None:
    """El que marcó, gritado con el gol: sale de la red y luego baja a su sitio en la banda."""
    k, cae = p['k'], p['tiempos'][3] * .74
    t = (ms - 90 * k) / (300 * k)
    baja = _acelera((ms - cae) / (240 * k))
    if not texto or t <= 0 or baja >= 1:
        return
    px = 84
    f = M.fuente(px, 'titulo')
    while f.size(texto)[0] > 900 and px > 40:
        px -= 4
        f = M.fuente(px, 'titulo')
    w = f.size(texto)[0] + 90
    x, y = _mix(_mix(origen[0], 640, _frena(t)), 142 + w / 2, baja), _mix(_mix(origen[1], 496, _rebote(t)), 660, baja)
    r = pygame.Rect(0, 0, w, 88)
    r.center = round(x), round(y)
    M.tira(s, r.inflate(14, 12), PAPEL, 24)
    M.tira(s, r, TINTA, 20)
    M.texto(s, texto, (r.centerx, r.centery + 4), px, 'titulo', PAPEL, 'center')


def boca(s, cara: tuple, ms: float, aire: float) -> None:
    """Las rayas del grito, al lado de la boca del que marcó."""
    for i, a in enumerate((-.62, -.28, .06)):
        d, largo = 92 + 5 * math.sin(ms / 60 + i), (44 + 26 * ruido(int(ms / 70) + i)) * aire
        if largo > 8:
            c, n = math.cos(a), math.sin(a)
            x, y = cara[0] + c * d, cara[1] + 14 + n * d
            for g, color in ((9, TINTA), (5, PAPEL)):
                pygame.draw.polygon(s, color, [(x - n * g, y + c * g), (x + n * g, y - c * g), (x + c * (largo + g), y + n * (largo + g))])


def rotulos(p: dict, sellos: dict) -> list:
    """El sello (cómo fue) y el lema (por qué importa) que acompañan al grito, sin repetir lo que él dice."""
    r = []
    if p['clase'] != 'contra' and p['momento'] not in ('tanda',):
        r.append((sellos.get(p['clase'], ''), PAPEL, TINTA))
    r.append((p['lema'], TINTA, PAPEL))
    return [x for x in r if x[0] and not repite(x[0], p['grito'])]


