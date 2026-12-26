# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LOS BOTONES DEL CONTROL EN PANTALLA
Decide qué botón hace cada atajo de la pantalla y lo dibuja como es en el control que se está usando (Xbox o PlayStation).

`asignacion` reparte los atajos: X, Y y RT van directos y los demás con LT mantenido. Salen del texto de atajos de la
pantalla y de las teclas que se ven dibujadas en sus botones («VENDER (T)»), así nada con tecla queda sin botón.
`traducir` cambia los nombres de teclas de un texto por signos propios que la fuente del juego dibuja (manga.Fuente).
Con teclado y ratón no hace nada. mando.procesar llama a `fijar` en cada cuadro.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

import pygame

logger = logging.getLogger(__name__)

GENERICOS = ('A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'L3', 'R3', 'START', 'SELECT', 'PALANCA', 'CRUCETA')
NOMBRES = {'xbox': dict(zip(GENERICOS, ('A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'L3', 'R3', 'Start', 'Select', 'Palanca', 'Cruceta'))),
           'ps': dict(zip(GENERICOS, ('Cruz', 'Círculo', 'Cuadrado', 'Triángulo', 'L1', 'R1', 'L2', 'R2', 'L3', 'R3', 'Options', 'Share',
                                      'Palanca', 'Cruceta')))}
DE_NOMBRE = {n: g for d in NOMBRES.values() for g, n in d.items()}
# un signo por botón y por marca, en la zona privada de Unicode
SIGNO = {(m, g): chr(0xE100 + 32 * k + i) for k, m in enumerate(NOMBRES) for i, g in enumerate(GENERICOS)}
DE_SIGNO = {c: mg for mg, c in SIGNO.items()}

DIRECTOS = ('X', 'Y', 'RT')                    # RT solo donde no hay páginas que pasar
CON_LT = ('LT+X', 'LT+Y', 'LT+A', 'LT+LB', 'LT+RB', 'LT+RT', 'LT+B', 'LT+START', 'LT+SELECT')
# teclas que tienen su botón en todo el juego
FIJAS = {'Enter': ('A',), 'Esc': ('B',), 'ESC': ('B',), 'Espacio': ('A',), 'H': ('L3',), 'O': ('START',), 'M': ('SELECT',), 'K': ('R3',),
         'Tab': ('LB', 'RB'), 'RePág': ('PALANCA',), 'AvPág': ('PALANCA',), 'Flechas': ('CRUCETA',)}
_ATAJO = re.compile(r'^([A-Z]|Supr|Ctrl\+[A-Z])$')

XBOX = {'A': (22, 140, 62), 'B': (196, 30, 44), 'X': (32, 96, 190), 'Y': (214, 158, 12)}
PS = {'A': (140, 176, 250), 'B': (250, 110, 120), 'X': (240, 140, 210), 'Y': (90, 214, 180)}
CUERPO, FILO, CLARO = (40, 40, 46), (150, 150, 158), (255, 255, 255)

_v = {'tipo': None, 'mapa': {}, 'capa': False}
_traducidos: dict = {}


# ════════════════════════════════════════════════════════════ reparto

def tipo() -> Optional[str]:
    """'xbox', 'ps' o None (teclado y ratón)."""
    return _v['tipo']


def _atajos(nombre: str, estado: dict) -> list:
    """[(tecla, qué hace)] de la pantalla que no tienen botón fijo."""
    from alpha_football import mando
    from alpha_football.ui import atajos, navegacion, teclas
    texto = atajos.texto_teclado(nombre, estado)
    hay, tapada = {}, navegacion.hay_ventana() and texto == atajos.base(nombre, estado)
    if not tapada:                                    # con una ventana encima, lo de abajo no responde
        for ks, dice in (teclas.partir(p) for p in texto.split(" · ")):
            for k in ks:
                if _ATAJO.match(k) and not (k in FIJAS and dice in ('Ayuda', 'Correo', 'Opciones', 'Ir a')) and len([x for x in ks if _ATAJO.match(x)]) == 1:
                    hay.setdefault(k, dice)
    for k, dice in navegacion.teclas_dibujadas().items():
        if _ATAJO.match(k) and k not in ('H', 'O'):
            hay.setdefault(k, dice)
    for k in atajos.SIN_BOTON.get(nombre, ()):
        hay.pop(k, None)
    favorita = mando.ACCION_X.get(nombre)
    if favorita and favorita[0] in hay:
        return [favorita] + [(k, d) for k, d in hay.items() if k != favorita[0]]
    return list(hay.items())


def asignacion(nombre: str, estado: dict) -> dict:
    """{botón: (tecla, qué hace)} de la pantalla: 'X', 'Y', 'RT' y los que van con 'LT+…'."""
    from alpha_football.ui import atajos
    try:
        if nombre == 'match_screen':
            return atajos.mando_partido(estado)
        lista = _atajos(nombre, estado)
        if atajos.monto_abierto(nombre, estado):      # el número se escribe en el teclado de pantalla
            lista.insert(0, ('0-9', "Teclear monto"))
        paginas = 'RePág' in atajos.texto_teclado(nombre, estado)
        botones = (DIRECTOS[:2] if paginas else DIRECTOS) + CON_LT
        ficha = next((x for x in lista if x[0] == 'V'), None)
        if ficha is None:
            return dict(zip(botones, lista))
        lista.remove(ficha)                            # la ficha, siempre en Y: el mismo botón en todo el juego
        return dict(sorted({**dict(zip([b for b in botones if b != 'Y'], lista)), 'Y': ficha}.items(), key=lambda x: botones.index(x[0])))
    except Exception as e:
        logger.error(f"No se pudieron repartir los botones de {nombre}: {e}", exc_info=True)
        return {}


def con_capa(mapa: dict) -> bool:
    return any('+' in b for b in mapa)


def fijar(estado: dict, pantalla: str) -> None:
    """Lo que se dibuja en este cuadro: qué control es y qué hace cada botón."""
    marca = estado.get('dispositivo') if estado.get('dispositivo') in NOMBRES else None
    mapa = {}
    if marca:
        mapa = {t: tuple(b.split('+')) for b, (t, _d) in asignacion(pantalla, estado).items()}
    _v['capa'] = bool(marca and estado.get('mando_capa'))
    if marca != _v['tipo'] or mapa != _v['mapa']:
        _v.update(tipo=marca, mapa=mapa)
        _traducidos.clear()


def con_lt() -> bool:
    return _v['capa']


def de_tecla(t: str) -> tuple:
    """Los botones que hacen lo de esa tecla: 'T' -> ('LT', 'X'). Vacío si ninguno."""
    return _v['mapa'].get(t) or FIJAS.get(t) or ()


def signos(botones) -> str:
    return ''.join(SIGNO[(_v['tipo'], b)] for b in botones)


# ════════════════════════════════════════════════════════════ textos
_HAY = re.compile(r'Enter|E[sS][cC]\b|Supr|Espacio|\bTab\b|Flechas|RePág|Ctrl\+|[Tt]eclas? [A-Z]|\([A-Z]\)|·|^[A-Z]: ')
_CLIC = re.compile(r"\b(?:[Cc]lic|[Tt]oca|[Uu]n toque)(?: en [^·.]*?)?(?:,| o|, o) (?=Enter)")
_O_CLIC = re.compile(r"\bEnter(?:, espacio)?(?:,| o)(?: un)? clic\b")
_NUMEROS = re.compile(r" Los números también valen\.?")
_FINAL = re.compile(r' ?\((?:tecla )?(Enter|Esc|ESC|Supr|Espacio|Tab|Ctrl\+[A-Z]|[A-Z])\)')
_TECLA = re.compile(r'\b[Tt]ecla ([A-Z])\b')
_SUELTA = re.compile(r'(^|·\s+)([A-Z])(?= [a-záéíóúñ])')
_DOS_PUNTOS = re.compile(r'^([A-Z])(?=: )')
_LARGA = re.compile(r'\b(Enter|ESC|Esc|Supr|Tab|Flechas|Ctrl\+[A-Z])(?![\w])')
_PAGINAS = re.compile(r'RePág(?:,? (?:y )?AvPág)?')
_ESPACIO = re.compile(r'\bEspacio(?= (?:elig|pulsa|sigue))')


def _cambia(t: str) -> str:
    def par(m):
        b = de_tecla(m.group(1))
        return f" {signos(b)}" if b else (m.group(0) if len(m.group(1)) == 1 and m.end() < len(t) else '')

    def suelta(m):
        b = de_tecla(m.group(m.lastindex))
        antes = m.group(1) if m.lastindex > 1 else ''
        return antes + signos(b) if b else m.group(0)
    t = _NUMEROS.sub('', _O_CLIC.sub('Enter', _CLIC.sub('', t)))
    t = _FINAL.sub(par, t)
    t = _DOS_PUNTOS.sub(suelta, _TECLA.sub(suelta, t))
    if '·' in t:
        t = _SUELTA.sub(suelta, t)
    t = _ESPACIO.sub(lambda m: signos(('A',)), _PAGINAS.sub(lambda m: signos(('PALANCA',)), t))
    return _LARGA.sub(suelta, t)


def traducir(t) -> str:
    """El texto con los botones del control en vez de las teclas. Con teclado, el mismo."""
    if _v['tipo'] is None or not t:
        return t
    t = str(t)
    r = _traducidos.get(t)
    if r is None:
        if len(_traducidos) > 4000:
            _traducidos.clear()
        r = _traducidos[t] = _cambia(t) if _HAY.search(t) else t
        fin = list(_FINAL.finditer(t))
        if fin and fin[-1].end() == len(t):
            _anotar[t] = (fin[-1].group(1), t[:fin[-1].start()])
    if t in _anotar:                          # una tecla a la vista cuenta como atajo de la pantalla
        from alpha_football.ui import navegacion
        navegacion.tecla_dibujada(*_anotar[t])
    return r


_anotar: dict = {}


# ════════════════════════════════════════════════════════════ dibujo
_IMAGENES: dict = {}
_K = 4                          # se dibuja grande y se reduce: a 18 px los bordes quedan limpios


def imagen(boton: str, alto: int, marca: Optional[str] = None) -> pygame.Surface:
    """El botón `boton` ('A', 'LB'…) de `alto` píxeles como es en ese control."""
    marca = marca or _v['tipo'] or 'xbox'
    clave = (boton, int(alto), marca)
    s = _IMAGENES.get(clave)
    if s is None:
        if len(_IMAGENES) > 400:
            _IMAGENES.clear()
        s = _IMAGENES[clave] = _crear(boton, max(12, int(alto)), marca)
    return s


def _letras(s, t: str, centro, px: int, color) -> None:
    from alpha_football.ui import manga as M
    f = pygame.font.Font(M.os.path.join(M.CARPETA_FUENTES, M.ARCHIVOS['negrita']), px)
    img = f.render(t, True, color)
    caja = img.get_bounding_rect()
    s.blit(img, (round(centro[0] - caja.centerx), round(centro[1] - caja.centery)))


def _crear(boton: str, alto: int, marca: str) -> pygame.Surface:
    h = alto * _K
    g = max(3, round(h * .09))                 # grosor de los trazos
    nombre = NOMBRES[marca][boton]
    ancho = h
    if boton in ('LB', 'RB', 'LT', 'RT'):
        ancho = round(h * 1.42)
    elif marca == 'ps' and boton in ('START', 'SELECT'):
        ancho = round(h * (2.5 if boton == 'START' else 2.1))
    s = pygame.Surface((ancho, h), pygame.SRCALPHA)
    r, c = s.get_rect(), s.get_rect().center
    if boton in ('LB', 'RB', 'LT', 'RT') or ancho > h * 1.5:
        q = r.inflate(-2, -round(h * .1))
        radio = {'border_radius': round(h * .22)}
        if boton in ('LT', 'RT'):              # los gatillos, redondos por arriba
            radio = {'border_top_left_radius': round(h * .46), 'border_top_right_radius': round(h * .46),
                     'border_bottom_left_radius': round(h * .14), 'border_bottom_right_radius': round(h * .14)}
        pygame.draw.rect(s, FILO, q, **radio)
        pygame.draw.rect(s, CUERPO, q.inflate(-2 * g // 2 - 2, -2 * g // 2 - 2), **radio)
        largo = ancho > h * 1.5
        _letras(s, nombre.upper() if largo else nombre, c, round(h * (.52 if largo else .66)), CLARO)
    elif boton in 'ABXY':
        pygame.draw.circle(s, FILO if marca == 'ps' else (0, 0, 0), c, h // 2 - 1)
        pygame.draw.circle(s, CUERPO if marca == 'ps' else XBOX[boton], c, h // 2 - 1 - _K)
        k, (cx, cy), color = h * .23, c, PS[boton]
        if marca == 'xbox':
            _letras(s, boton, c, round(h * .84), CLARO)
        elif boton == 'A':
            for d in (1, -1):
                a, b = (cx - k, cy - k * d), (cx + k, cy + k * d)
                pygame.draw.line(s, color, a, b, g + 2)
        elif boton == 'B':
            pygame.draw.circle(s, color, c, round(k * 1.16), g)
        elif boton == 'X':
            pygame.draw.rect(s, color, pygame.Rect(0, 0, round(2 * k), round(2 * k)).move(round(cx - k), round(cy - k)), g)
        else:
            pygame.draw.polygon(s, color, [(cx, cy - k * 1.2), (cx + k * 1.2, cy + k * .8), (cx - k * 1.2, cy + k * .8)], g)
    elif boton == 'CRUCETA':
        a = round(h * .34)
        for q in (pygame.Rect(0, 0, h - 2, a), pygame.Rect(0, 0, a, h - 2)):
            q.center = c
            pygame.draw.rect(s, FILO, q, border_radius=g)
        for q in (pygame.Rect(0, 0, h - 2 - 2 * _K, a - 2 * _K), pygame.Rect(0, 0, a - 2 * _K, h - 2 - 2 * _K)):
            q.center = c
            pygame.draw.rect(s, CUERPO, q, border_radius=g // 2)
    else:                                      # palancas, menú y vista: redondos
        pygame.draw.circle(s, FILO, c, h // 2 - 1)
        pygame.draw.circle(s, CUERPO, c, h // 2 - 1 - _K)
        if boton == 'START':
            for d in (-1, 0, 1):
                pygame.draw.rect(s, CLARO, (c[0] - h * .22, c[1] + d * h * .16 - g / 2, h * .44, g))
        elif boton == 'SELECT':
            q = pygame.Rect(0, 0, round(h * .32), round(h * .26))
            pygame.draw.rect(s, CLARO, q.move(round(c[0] - h * .24), round(c[1] - h * .22)), g)
            q.topleft = (round(c[0] - h * .08), round(c[1] - h * .06))
            pygame.draw.rect(s, CUERPO, q)
            pygame.draw.rect(s, CLARO, q, g)
        elif boton == 'PALANCA':
            _letras(s, 'R', c, round(h * .5), CLARO)
            for d in (-1, 1):
                y = c[1] + d * h * .38
                pygame.draw.polygon(s, CLARO, [(c[0] - h * .1, y - d * h * .07), (c[0] + h * .1, y - d * h * .07), (c[0], y + d * h * .05)])
        else:
            _letras(s, nombre, c, round(h * .6), CLARO)
    return pygame.transform.smoothscale(s, (round(ancho / _K), alto))


def medir(botones, alto: int) -> int:
    return sum(imagen(b, alto).get_width() for b in botones) + max(0, len(botones) - 1)


def numero(screen, n, centro, px: int, color, elegida: bool) -> None:
    """El número que elige una carta con el teclado; con el control, A en la que tiene el foco."""
    if _v['tipo'] is None:
        from alpha_football.ui import manga as M
        M.texto(screen, n, centro, px, 'titulo', color, 'center')
    elif elegida:
        alto = min(32, px)
        pintar(screen, ('A',), int(centro[0]) - alto // 2, int(centro[1]) - 2, alto)


def pintar(screen, botones, x: int, centro_y: int, alto: int) -> pygame.Rect:
    """Los botones en fila desde `x`; un atajo con LT son dos pegados."""
    r = pygame.Rect(x, 0, medir(botones, alto), alto)
    r.centery = centro_y
    for b in botones:
        img = imagen(b, alto)
        screen.blit(img, (x, r.y))
        x += img.get_width() + 1
    return r
