# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — BASE DEL ESTILO MANGA
Todo lo que se dibuja con tinta sale de aquí: fuentes, colores, papel, viñetas, tramas, botones, pestañas,
tablas, barras, listas, ventanas, avisos, campos, la barra de secciones, la transición y el logo.
theme.py (draw_panel, draw_button, draw_text, draw_gradient_bg) usa estas mismas piezas, así que las
pantallas viejas ya salen en este estilo. Cómo usarlo: docs/estilo-manga.md.

Lo caro (texto, tramas, viñetas con corte, logo) se dibuja una vez y se guarda.
"""
from __future__ import annotations

import logging
import os
import threading
from typing import Optional

import pygame
import pygame.gfxdraw

from alpha_football.ui import botones_mando as PAD, navegacion, rueda

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════ tinta
TINTA = (0, 0, 0)
PAPEL = (255, 255, 255)
TONO = (229, 229, 229)        # gris claro de las viñetas de apoyo
PISTA = (196, 196, 196)       # fondo de las barras de progreso
GRIS = (84, 84, 84)           # texto secundario sobre papel
APAGADO = (120, 120, 120)     # texto de un botón que no se puede pulsar
ROJO = (179, 0, 36)
ROJO_VIVO, ROJO_HONDO = (214, 14, 52), (126, 0, 26)      # el botón principal con el ratón encima y pulsado
AMARILLO = (242, 180, 0)      # la energía que se está acabando
ROJO_CLARO = (255, 122, 138)  # el rojo como texto sobre tinta
GRIS_CLARO = (205, 205, 205)  # texto secundario sobre tinta

ANCHO, ALTO = 1280, 720
MARGEN = 20
BORDE = 3                     # borde de una viñeta
BORDE_FINO = 2                # borde de botones, celdas y campos

# ════════════════════════════════════════════════════════════ lectura fácil (Opciones)
LECTURA = {'texto_grande': False, 'daltonicos': False, 'quieto': False}


def fijar_lectura(**cambios) -> None:
    """Cambia los ajustes de lectura y olvida lo ya dibujado."""
    antes = dict(LECTURA)
    LECTURA.update({k: bool(v) for k, v in cambios.items() if k in LECTURA})
    if LECTURA != antes:
        olvidar_fuentes()
        for cache in (_CABE, _PARRAFOS):
            cache.clear()
        olvidar_capas()


def _crece(px: int) -> int:
    """Cuánto sube una letra chica con «texto grande»; el alto de línea no cambia, así las cajas no se mueven."""
    if not LECTURA['texto_grande']:
        return 0
    return 2 if px <= 18 else 1 if px <= 20 else 0


# ════════════════════════════════════════════════════════════ fuentes
CARPETA_FUENTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'fuentes')
ARCHIVOS = {'texto': 'ArchivoNarrow-Medium.ttf', 'negrita': 'ArchivoNarrow-Bold.ttf', 'titulo': 'Teko-Bold.ttf'}
# (cuánto se agranda la letra, a qué altura va la línea base) respecto al tamaño pedido
ESCALA = {'texto': (1.04, 0.94), 'negrita': (1.04, 0.94), 'titulo': (1.12, 0.93)}
ALTO_LINEA = 1.18
_MAX_TEXTOS = 3000            # textos dibujados y medidas que se guardan
SIGNOS = set('▲▼◀▶◂▸←→↑↓⇄✓✗★☆') | set(PAD.DE_SIGNO)     # los dibuja la tinta: no todas las fuentes los traen


class Fuente(pygame.font.Font):
    """Una fuente del juego. Mide siempre `ALTO_LINEA` × tamaño, sea cual sea la letra, así cambiar de fuente
    no mueve ninguna pantalla, y dibuja ella misma los signos (flechas, visto, estrella)."""

    def __init__(self, ruta, px: int, estilo: str):
        escala, base = ESCALA[estilo]
        mas = _crece(px)
        super().__init__(ruta, max(6, round((px + mas) * escala)))
        self.px, self.alto = px + mas, round(px * ALTO_LINEA)
        self._base = round(px * base) + (1 if mas else 0)
        self._anchos: dict = {}

    def get_height(self):
        return self.alto

    def get_linesize(self):
        return self.alto

    def get_ascent(self):
        return self._base

    def get_descent(self):
        return self._base - self.alto

    def _ancho_signo(self, cual: str = '') -> int:
        if cual in PAD.DE_SIGNO:
            return self._boton(cual).get_width() + 2
        return round(self.px * 0.72)

    def _boton(self, cual: str) -> pygame.Surface:
        marca, boton_ = PAD.DE_SIGNO[cual]
        return PAD.imagen(boton_, min(self.alto, round(self.px * 1.12)), marca)

    def _tramos(self, texto: str) -> list:
        tramos, corrido = [], ''
        for ch in texto:
            if ch in SIGNOS:
                if corrido:
                    tramos.append(corrido)
                    corrido = ''
                tramos.append(ch)
            else:
                corrido += ch
        if corrido:
            tramos.append(corrido)
        return tramos

    def size(self, texto):
        texto = PAD.traducir(str(texto))
        w = self._anchos.get(texto)
        if w is None:
            if SIGNOS.isdisjoint(texto):
                w = super().size(texto)[0]
            else:
                w = sum(self._ancho_signo(t) if t in SIGNOS else super(Fuente, self).size(t)[0] for t in self._tramos(texto))
            if len(self._anchos) > _MAX_TEXTOS:
                self._anchos.clear()
            self._anchos[texto] = w
        return w, self.alto

    def render(self, texto, antialias=True, color=TINTA, fondo=None, *_):
        texto = PAD.traducir(str(texto))
        s = pygame.Surface((max(1, self.size(texto)[0]), self.alto), pygame.SRCALPHA)
        if fondo is not None:
            s.fill(fondo)
        x, y = 0, self._base - super().get_ascent()
        for t in ([texto] if SIGNOS.isdisjoint(texto) else self._tramos(texto)):
            if t in PAD.DE_SIGNO:
                img = self._boton(t)
                s.blit(img, (x + 1, (self.alto - img.get_height()) // 2))
                x += img.get_width() + 2
            elif t in SIGNOS:
                a = self._ancho_signo()
                lado = round(self.px * 0.64)
                signo(s, t, pygame.Rect(x + (a - lado) // 2, self._base - round(self.px * 0.68), lado, lado), color)
                x += a
            elif t:
                img = super().render(t, True, color)
                s.blit(img, (x, y))
                x += img.get_width()
        return s


_FUENTES: dict = {}


def fuente(px: int, estilo: str = 'texto') -> pygame.font.Font:
    """La fuente `estilo` ('texto', 'negrita' o 'titulo') de `px` píxeles."""
    clave = (int(px), estilo)
    f = _FUENTES.get(clave)
    if f is None:
        if not pygame.font.get_init():
            pygame.font.init()
            _FUENTES.clear()
        try:
            f = Fuente(os.path.join(CARPETA_FUENTES, ARCHIVOS[estilo]), int(px), estilo)
        except Exception as e:
            logger.error(f"No se pudo abrir la fuente {estilo}: {e}")
            f = pygame.font.Font(None, int(px * 1.2))
        _FUENTES[clave] = f
    return f


def olvidar_fuentes() -> None:
    """Tras un pygame.font.quit() las fuentes guardadas ya no sirven."""
    _FUENTES.clear()
    _TEXTOS.clear()


def signo(s, cual: str, r: pygame.Rect, color) -> None:
    """Flechas, visto y estrella dibujados dentro de `r`."""
    x, y, w, h = r
    g = max(2, round(h * .18))
    cx, cy = x + w / 2, y + h / 2
    if cual in '▲▼':
        d = 1 if cual == '▼' else -1
        poligono(s, [(x, cy - d * h * .32), (x + w, cy - d * h * .32), (cx, cy + d * h * .42)], color)
    elif cual in '◀▶◂▸':
        d = 1 if cual in '▶▸' else -1
        k = .3 if cual in '◂▸' else .42
        poligono(s, [(cx - d * w * .34, cy - h * k), (cx - d * w * .34, cy + h * k), (cx + d * w * .42, cy)], color)
    elif cual in '←→⇄':
        filas = ((cy, 1 if cual == '→' else -1),) if cual != '⇄' else ((y + h * .27, 1), (y + h * .75, -1))
        p = h * (.36 if cual != '⇄' else .24)
        for fy, d in filas:
            punta = cx + d * w * .5
            pygame.draw.rect(s, color, pygame.Rect(x, round(fy - g / 2), w - round(w * .3), g).move(
                0 if d > 0 else round(w * .3), 0))
            poligono(s, [(punta - d * w * .46, fy - p), (punta - d * w * .46, fy + p), (punta, fy)], color)
    elif cual in '↑↓':
        d = 1 if cual == '↓' else -1
        punta = cy + d * h * .5
        pygame.draw.rect(s, color, pygame.Rect(round(cx - g / 2), y + (0 if d > 0 else round(h * .3)), g,
                                               h - round(h * .3)))
        poligono(s, [(cx - w * .36, punta - d * h * .46), (cx + w * .36, punta - d * h * .46), (cx, punta)], color)
    elif cual == '✓':
        pygame.draw.lines(s, color, False, [(x, cy + h * .05), (x + w * .38, y + h * .85), (x + w, y + h * .12)], g)
    elif cual == '✗':
        pygame.draw.line(s, color, (x, y), (x + w, y + h), g)
        pygame.draw.line(s, color, (x + w, y), (x, y + h), g)
    elif cual in '★☆':
        import math
        pts = [(cx + math.sin(i * math.pi / 5) * w * (.56 if i % 2 == 0 else .24),
                cy - math.cos(i * math.pi / 5) * h * (.56 if i % 2 == 0 else .24)) for i in range(10)]
        if cual == '★':
            poligono(s, pts, color)
        else:
            pygame.draw.polygon(s, color, pts, max(1, g // 2))


# ════════════════════════════════════════════════════════════ texto
_TEXTOS: dict = {}


def imagen_texto(t: str, px: int, estilo: str, color: tuple) -> pygame.Surface:
    t = PAD.traducir(t)
    clave = (t, px, estilo, color)
    s = _TEXTOS.get(clave)
    if s is None:
        if len(_TEXTOS) > _MAX_TEXTOS:
            _TEXTOS.clear()
        s = _TEXTOS[clave] = fuente(px, estilo).render(t, True, color)
    return s


def recortar(t: str, f, ancho: int) -> str:
    """El texto con «…» si no cabe en `ancho`."""
    t = PAD.traducir(str(t))
    if f.size(t)[0] <= ancho:
        return t
    while t and f.size(t + '…')[0] > ancho:
        t = t[:-1]
    return t.rstrip() + '…'


_CABE: dict = {}


def caber(t: str, ancho: int, px: int, estilo: str = 'texto', minimo: int = 13) -> tuple:
    """(texto, px): baja la letra hasta `minimo` para que quepa en `ancho` y, si ni así, recorta con «…»."""
    t = PAD.traducir(t)
    clave = (t, ancho, px, estilo, minimo)
    r = _CABE.get(clave)
    if r is None:
        p = px
        while p > minimo and fuente(p, estilo).size(t)[0] > ancho:
            p -= 1
        if len(_CABE) > _MAX_TEXTOS:
            _CABE.clear()
        r = _CABE[clave] = (recortar(t, fuente(p, estilo), ancho), p)
    return r


def texto(screen, t, pos, px: int = 18, estilo: str = 'texto', color=TINTA, ancla: str = 'topleft',
          ancho: Optional[int] = None, minimo: int = 13) -> pygame.Rect:
    """Escribe `t` con el punto `ancla` del texto ('topleft', 'center', 'midright'…) en `pos`.
    Con `ancho`, la letra baja hasta `minimo` y al final recorta: nunca se sale. Devuelve el rect."""
    t = str(t)
    if ancho is not None:
        t, px = caber(t, int(ancho), px, estilo, minimo)
    s = imagen_texto(t, px, estilo, tuple(color[:3]))
    r = s.get_rect(**{ancla: (int(pos[0]), int(pos[1]))})
    screen.blit(s, r)
    return r


_PARRAFOS: dict = {}


def lineas(t: str, ancho: int, px: int = 18, estilo: str = 'texto', maximo: int = 99) -> list:
    """El texto partido en líneas de `ancho` px; la última lleva «…» si sobra."""
    t = PAD.traducir(t)
    clave = (t, ancho, px, estilo, maximo)
    r = _PARRAFOS.get(clave)
    if r is not None:
        return r
    f, r = fuente(px, estilo), []
    for parrafo_ in str(t or '').split('\n'):
        actual = ''
        for p in parrafo_.split():
            prueba = f'{actual} {p}'.strip()
            if actual and f.size(prueba)[0] > ancho:
                r.append(actual)
                actual = p
            else:
                actual = prueba
        r.append(actual)
    if len(r) > maximo:
        r = r[:maximo]
        r[-1] = recortar(r[-1] + ' …', f, ancho) if f.size(r[-1] + '…')[0] > ancho else r[-1] + '…'
    if len(_PARRAFOS) > 600:
        _PARRAFOS.clear()
    _PARRAFOS[clave] = r
    return r


def lineas_que_caben(t: str, ancho: int, px: int, estilo: str, maximo: int, minimo: int = 14) -> tuple:
    """(líneas, px): la letra más grande con la que `t` cabe en `maximo` líneas."""
    p = px
    while p > minimo and (len(lineas(t, ancho, p, estilo)) > maximo
                          or any(fuente(p, estilo).size(x)[0] > ancho for x in lineas(t, ancho, p, estilo))):
        p -= 1
    return lineas(t, ancho, p, estilo, maximo), p


def parrafo(screen, t, rect, px: int = 18, estilo: str = 'texto', color=TINTA, salto: float = 1.0) -> int:
    """Texto en varias líneas dentro de `rect`; devuelve la y donde termina."""
    r = pygame.Rect(rect)
    paso = round(fuente(px, estilo).get_linesize() * salto)
    y = r.y
    for ln in lineas(t, r.width, px, estilo, max(1, r.height // paso)):
        texto(screen, ln, (r.x, y), px, estilo, color)
        y += paso
    return y


def es_oscuro(screen, r) -> bool:
    """¿Lo ya dibujado bajo `r` es oscuro? (para que el texto elija tinta o papel)."""
    try:
        w, h = screen.get_size()
        r = pygame.Rect(r).clip((0, 0, w, h))
        if r.width < 1 or r.height < 1:
            return False
        oscuros, y = 0, r.centery
        for k in (1, 3, 5, 7, 9):
            c = screen.get_at((min(w - 1, r.x + r.width * k // 10), y))
            oscuros += (c[0] * 3 + c[1] * 6 + c[2]) < 1150
        return oscuros >= 3
    except Exception:
        return False


# ════════════════════════════════════════════════════════════ formas
_CAPAS: dict = {}


def capa(clave: tuple, crear) -> pygame.Surface:
    """Un dibujo caro que se hace una sola vez. Al pasarse de memoria salen los que llevan más tiempo sin usarse: nunca se
    botan todos de golpe, que era un tirón en plena animación. También la llama el hilo que pinta: por eso el candado."""
    global _peso
    with _CANDADO:
        s = _CAPAS.pop(clave, None)
        if s is not None:
            _CAPAS[clave] = s                       # vuelve al final de la fila
            return s
    s = crear()                                     # fuera del candado: nadie espera a que otro dibuje
    with _CANDADO:
        if clave in _CAPAS:                         # el otro hilo la hizo mientras tanto
            return _CAPAS[clave]
        _peso += _bytes(s)
        while _CAPAS and (_peso > MAX_CAPAS or len(_CAPAS) >= 600):
            _peso -= _bytes(_CAPAS.pop(next(iter(_CAPAS))))
        _CAPAS[clave] = s
    return s


def olvidar_capas() -> None:
    global _peso
    with _CANDADO:
        _CAPAS.clear()
        _peso = 0


MAX_CAPAS = 260 * 1024 * 1024
_peso = 0
_CANDADO = threading.RLock()


def _bytes(s) -> int:
    return s.get_width() * s.get_height() * 4 if isinstance(s, pygame.Surface) else 4096


_LAPIZ = threading.Lock()               # gfxdraw guarda los cruces en una memoria común: dos hilos a la vez se dañan los dibujos


def poligono(s, pts, color) -> None:
    """Polígono relleno de borde suave."""
    p = [(int(round(x)), int(round(y))) for x, y in pts]
    with _LAPIZ:
        pygame.gfxdraw.filled_polygon(s, p, color)
        pygame.gfxdraw.aapolygon(s, p, color)


def _puntos(w: int, h: int, paso: int, radio: float, color) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    r = max(1, int(radio * 3))
    grano = pygame.Surface((r * 2 + 1, r * 2 + 1), pygame.SRCALPHA)
    pygame.draw.circle(grano, color, (r, r), r)
    lado = max(2, round(radio * 2) + 1)
    grano = pygame.transform.smoothscale(grano, (lado, lado))
    for i, y in enumerate(range(0, h, paso)):
        for x in range((i % 2) * paso // 2, w, paso):
            s.blit(grano, (x, y))
    return s


def trama(screen, rect, puntos: Optional[list] = None, paso: int = 8, radio: float = 1.3, color=TINTA) -> None:
    """Trama de puntos en `rect`; con `puntos` (relativos a `rect`) solo dentro de ese polígono."""
    r = pygame.Rect(rect)
    if r.width <= 0 or r.height <= 0:                 # una carta de canto, a media vuelta
        return

    def crear():
        s = _puntos(r.width, r.height, paso, radio, color)
        if puntos:
            m = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.polygon(m, (255, 255, 255, 255), puntos)
            s.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return s
    screen.blit(capa(('trama', r.size, tuple(puntos or ()), paso, radio, color), crear), r.topleft)


def tira(screen, rect, color=TINTA, corte: int = 14, borde=None) -> None:
    """Paralelogramo de tinta (cabeceras, pestaña activa, etiquetas grandes)."""
    r = pygame.Rect(rect)
    pts = [(r.x + corte, r.y), (r.right - 1, r.y), (r.right - 1 - corte, r.bottom - 1), (r.x, r.bottom - 1)]
    poligono(screen, pts, color)
    if borde:
        pygame.draw.polygon(screen, borde, pts, BORDE_FINO)


def papel(screen) -> None:
    """El fondo de todas las pantallas: papel con una esquina de trama muy suave."""
    w, h = screen.get_size()

    def crear():
        s = pygame.Surface((w, h))
        s.fill(PAPEL)
        trama(s, (w - 420, h - 420, 420, 420), [(420, 0), (420, 420), (0, 420)], 9, 1.3, (232, 232, 232))
        try:
            return s.convert()
        except pygame.error:
            return s
    screen.blit(capa(('papel', w, h), crear), (0, 0))


def vineta(screen, rect, fondo=PAPEL, corte: int = 0, borde: int = BORDE, con_trama: bool = False) -> pygame.Rect:
    """La viñeta: papel con borde negro. `corte` inclina el lado derecho; `con_trama` pone puntos a la derecha."""
    r = pygame.Rect(rect)
    if corte:
        pts = [(r.x, r.y), (r.right - 1, r.y), (r.right - 1 - corte, r.bottom - 1), (r.x, r.bottom - 1)]
        poligono(screen, pts, TINTA)
        b = borde
        poligono(screen, [(r.x + b, r.y + b), (r.right - 2 - b * 1.4, r.y + b),
                          (r.right - 2 - corte - b * .8, r.bottom - 1 - b), (r.x + b, r.bottom - 1 - b)], fondo)
    else:
        pygame.draw.rect(screen, fondo, r)
        if con_trama:
            k = min(r.height, r.width // 2)
            trama(screen, (r.right - k, r.y, k, r.height), [(k, 0), (k, r.height), (0, r.height)])
        pygame.draw.rect(screen, TINTA, r, borde)
    return r


def velocidad(screen, rect, foco: tuple, semilla: int = 3, cuantas: int = 16, color=TINTA, desde: float = .62) -> None:
    """Líneas de velocidad que apuntan a `foco` (relativo a `rect`) desde los bordes."""
    r = pygame.Rect(rect)

    def crear():
        import math
        import random
        az = random.Random(semilla)
        s = pygame.Surface(r.size, pygame.SRCALPHA)
        largo = math.hypot(*r.size)
        for i in range(cuantas):
            a = 2 * math.pi * (i + az.random() * .7) / cuantas
            d0, g = largo * (desde + az.random() * .2) / 2, .012 + az.random() * .03
            fx, fy = foco
            pts = [(fx + math.cos(a) * d0, fy + math.sin(a) * d0),
                   (fx + math.cos(a - g) * largo, fy + math.sin(a - g) * largo),
                   (fx + math.cos(a + g) * largo, fy + math.sin(a + g) * largo)]
            poligono(s, pts, color)
        return s
    screen.blit(capa(('velocidad', r.size, tuple(foco), semilla, cuantas, color, desde), crear), r.topleft)


def etiqueta(screen, t, pos, px: int = 15, color=TINTA, ancla: str = 'topleft', ancho: Optional[int] = None) -> pygame.Rect:
    """Etiqueta de tinta con el texto en papel («Resultado», «Jornada 3 de 22»)."""
    t = str(t)
    if ancho is not None:
        t, px = caber(t, ancho - 18, px, 'negrita')
    f = fuente(px, 'negrita')
    r = pygame.Rect(0, 0, f.size(t)[0] + 18, f.get_height() + 6)
    setattr(r, ancla, (int(pos[0]), int(pos[1])))
    pygame.draw.rect(screen, color, r)
    texto(screen, t, r.center, px, 'negrita', PAPEL, 'center')
    return r


def letra_c(screen, centro: tuple) -> pygame.Rect:
    """La «C» del capitán, en su cinta."""
    r = pygame.Rect(0, 0, 18, 18)
    r.center = (int(centro[0]), int(centro[1]))
    pygame.draw.rect(screen, PAPEL, r)
    pygame.draw.rect(screen, TINTA, r, 2)
    texto(screen, "C", r.center, 15, 'negrita', TINTA, 'center')
    return r


# ════════════════════════════════════════════════════════════ piezas que se pulsan

def _pulsado(rect) -> bool:
    try:
        return pygame.mouse.get_pressed()[0] and pygame.Rect(rect).collidepoint(pygame.mouse.get_pos())
    except Exception:
        return False


def boton(screen, rect, t: str, encima: bool = False, activo: bool = True, principal: bool = False,
          marcado: bool = False, px: int = 20, estilo: str = 'negrita', registrar: bool = True, **datos) -> pygame.Rect:
    """Botón con sus estados: normal, foco o ratón encima (tinta), pulsado (rojo), marcado (elegido en un grupo),
    principal (rojo siempre, con filo blanco al pasar por encima: uno por pantalla) y apagado. Se registra solo para teclado y control."""
    r = pygame.Rect(rect)
    if registrar:
        navegacion.registrar(r, t, **datos)
    if principal and activo:
        navegacion.rojo(r, t)
    if not activo:
        fondo, letra, borde = TONO, APAGADO, APAGADO
    elif principal:                                     # siempre rojo: en negro se confundía con los fondos oscuros
        fondo, letra, borde = (ROJO_HONDO if _pulsado(r) else ROJO_VIVO if encima else ROJO), PAPEL, TINTA
    elif _pulsado(r):
        fondo, letra, borde = ROJO, PAPEL, TINTA
    elif marcado or encima:
        fondo, letra, borde = TINTA, PAPEL, TINTA
    else:
        fondo, letra, borde = PAPEL, TINTA, TINTA
    pygame.draw.rect(screen, fondo, r)
    pygame.draw.rect(screen, borde, r, BORDE_FINO)
    if principal and activo and encima:                 # encima se nota por el filo blanco
        pygame.draw.rect(screen, PAPEL, r.inflate(-2 * BORDE_FINO, -2 * BORDE_FINO), 3)
    if t:
        _letrero_boton(screen, r, t, min(px, max(13, r.height - 8)), estilo, letra, activo)
    return r


def _letrero_boton(screen, r: pygame.Rect, t: str, px: int, estilo: str, letra: tuple, activo: bool) -> None:
    """El texto centrado; si termina en su tecla («VENDER (T)»), la tecla va dibujada al lado."""
    from alpha_football.ui import teclas
    t, tecla = teclas.separar(t)
    botones = ()
    if tecla and PAD.tipo():
        if tecla == 'Enter':                       # con el control, A pulsa lo enfocado: solo se dibuja ahí
            botones = ('A',) if navegacion.tiene_foco(r) else ()
        else:
            navegacion.tecla_dibujada(tecla, t)
            botones = PAD.de_tecla(tecla)
        if len(botones) > 1 and PAD.con_lt():          # con LT ya mantenido solo falta el otro
            botones = botones[1:]
        if botones and fuente(13, estilo).size(t)[0] > r.width - 19 - PAD.medir(botones, max(15, min(22, r.height - 12, px + 2))):
            botones = ()                               # en un botón angosto manda la palabra
        tecla = tecla if botones else ''
    if not tecla:
        texto(screen, t, r.center, px, estilo, letra, 'center', r.width - 10, 12)
        return
    alto = max(15, min(22, r.height - 12, px + 2))
    w = (PAD.medir(botones, alto) if botones else teclas.ancho(tecla, alto)) + 7
    libre = r.width - 12 - w
    corto, px = caber(t, libre, px, estilo, 12)
    x = r.centerx - (fuente(px, estilo).size(corto)[0] + w) // 2
    d = texto(screen, corto, (x, r.centery), px, estilo, letra, 'midleft')
    if botones:
        PAD.pintar(screen, botones, d.right + 7, r.centery, alto)
    else:
        teclas.tecla(screen, tecla, d.right + 7, r.centery, alto, apagada=not activo)


def pestanas(screen, opciones: list, elegida: str, mouse_pos, px: int = 17, grupo: Optional[str] = None) -> None:
    """Pestañas [(clave, texto, rect)]: la elegida va en tinta. Con `grupo`, LB / RB del control las pasan."""
    for clave, t, r in opciones:
        datos = {'pestana': grupo, 'activa': clave == elegida} if grupo else {}
        boton(screen, r, t, pygame.Rect(r).collidepoint(mouse_pos), marcado=clave == elegida, px=px, **datos)


def barra(screen, rect, valor: float, maximo: float = 100, color=None, fondo=PISTA) -> None:
    """Barra de progreso: tinta; roja si está por debajo de un tercio (o el `color` que se pida)."""
    r = pygame.Rect(rect)
    k = max(0.0, min(1.0, float(valor or 0) / (maximo or 1)))
    pygame.draw.rect(screen, fondo, r)
    color = color or (ROJO if k < .34 else TINTA)
    lleno = pygame.Rect(r.x, r.y, round(r.width * k), r.height)
    pygame.draw.rect(screen, color, lleno)
    if LECTURA['daltonicos'] and tuple(color[:3]) in (ROJO, ROJO_CLARO):
        rayas(screen, lleno)


def color_energia(e: float, bien=TINTA) -> tuple:
    """El color de la barra de energía en todo el juego: `bien`, amarilla (se le está acabando) o roja (fundido)."""
    from alpha_football.energia import AVISO_AMARILLO, UMBRAL_ROJO
    return ROJO if e < UMBRAL_ROJO else AMARILLO if e < AVISO_AMARILLO else bien


def rayas(screen, rect, color=PAPEL) -> None:
    """Trama diagonal: marca «va mal» sin depender del rojo."""
    r = pygame.Rect(rect)
    antes = screen.get_clip()
    screen.set_clip(r.clip(antes))
    for x in range(r.x - r.height, r.right, 7):
        pygame.draw.line(screen, color, (x, r.bottom), (x + r.height, r.y), 2)
    screen.set_clip(antes)


def deslizador(screen, rect, desde: int, visibles: int, total: int, lista=None, poner=None, paso: int = None) -> None:
    """Carril y manija de una lista más larga que su viñeta (nada si todo cabe). Con `poner(n)` se arrastra,
    y la rueda sobre `lista` la mueve (ver rueda.py)."""
    if total <= visibles:
        return
    r = pygame.Rect(rect)
    if poner is not None:
        rueda.zona(lista, desde, visibles, total, poner, r, paso)
    dib = r.inflate(rueda.ENSANCHE, 0) if poner is not None and rueda.encima(r) else r
    pygame.draw.rect(screen, TONO, dib)
    m = rueda.manija(r, desde, visibles, total)
    pygame.draw.rect(screen, TINTA, (dib.x, m.y, dib.width, m.height))


def fila(screen, rect, elegida: bool = False, encima: bool = False) -> tuple:
    """Fondo de una fila de lista; devuelve (color del texto, color del texto secundario)."""
    r = pygame.Rect(rect)
    if elegida:
        pygame.draw.rect(screen, TINTA, r)
        return PAPEL, GRIS_CLARO
    if encima:
        pygame.draw.rect(screen, TONO, r)
    pygame.draw.line(screen, TINTA, (r.x, r.bottom - 1), (r.right - 1, r.bottom - 1))
    return TINTA, GRIS


def tabla(screen, rect, columnas: list, filas: list, alto_fila: int = 25, px: int = 17, resaltada: int = -1,
          gruesas: tuple = ()) -> int:
    """Tabla legible. `columnas`: [(título, ancho, 'izq'|'centro'|'der')]; `filas`: listas de textos.
    La fila `resaltada` va en tinta; tras las de `gruesas` la línea es doble. Devuelve la y final."""
    r = pygame.Rect(rect)
    x0s, x = [], r.x
    for _t, w, _a in columnas:
        x0s.append(x)
        x += w
    ancla = {'izq': 'midleft', 'centro': 'center', 'der': 'midright'}

    def celda(v, k, yc, estilo, color):
        w, a = columnas[k][1], columnas[k][2]
        px_x = x0s[k] + (4 if a == 'izq' else w // 2 if a == 'centro' else w - 4)
        texto(screen, v, (px_x, yc), px, estilo, color, ancla[a], w - 6)
    y = r.y + 24
    for k, (t, _w, _a) in enumerate(columnas):
        celda(t, k, r.y + 12, 'negrita', GRIS)
    pygame.draw.line(screen, TINTA, (r.x, y), (r.right, y), 2)
    for i, valores in enumerate(filas):
        color = TINTA
        if i == resaltada:
            pygame.draw.rect(screen, TINTA, (r.x, y, r.width, alto_fila))
            color = PAPEL
        for k, v in enumerate(valores):
            celda(v, k, y + alto_fila // 2 + 1, 'negrita' if i == resaltada or k == len(valores) - 1 else 'texto', color)
        y += alto_fila
        pygame.draw.line(screen, TINTA, (r.x, y - 1), (r.right, y - 1), 2 if i in gruesas else 1)
    return y


def campo(screen, rect, valor: str, activo: bool = False, pista: str = '', registrar: bool = True) -> pygame.Rect:
    """Campo de texto: borde rojo y cursor mientras se escribe."""
    r = pygame.Rect(rect)
    if registrar:
        navegacion.registrar(r, pista or 'CAMPO', campo='texto')
    pygame.draw.rect(screen, PAPEL, r)
    pygame.draw.rect(screen, ROJO if activo else TINTA, r, BORDE if activo else BORDE_FINO)
    f = fuente(19)
    t = str(valor or '')
    while t and f.size(t)[0] > r.width - 24:      # se ve el final, que es donde se escribe
        t = t[1:]
    d = texto(screen, t, (r.x + 10, r.centery), 19, ancla='midleft') if t else pygame.Rect(r.x + 10, r.y, 0, 0)
    if not t and not activo:
        texto(screen, pista, (r.x + 10, r.centery), 18, 'texto', GRIS, 'midleft', r.width - 20)
    if activo and (pygame.time.get_ticks() // 500) % 2 == 0:
        pygame.draw.rect(screen, TINTA, (d.right + 2, r.centery - 11, 2, 22))
    return r


def velo(screen, fuerza: int = 165) -> None:
    """Oscurece lo de abajo (ventanas)."""
    def crear():
        s = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        s.fill((0, 0, 0, fuerza))
        return s
    screen.blit(capa(('velo', screen.get_size(), fuerza), crear), (0, 0))


def ventana(screen, rect, titulo: str) -> pygame.Rect:
    """Ventana encima de la pantalla: velo, viñeta y cabecera. Lo de abajo deja de poder enfocarse.
    Devuelve el rect libre para el contenido."""
    navegacion.modal()
    velo(screen)
    r = vineta(screen, rect)
    cab = pygame.Rect(r.x, r.y, r.width, 48)
    pygame.draw.rect(screen, TINTA, cab)
    texto(screen, titulo, (cab.x + 18, cab.centery), 28, 'titulo', PAPEL, 'midleft', cab.width - 36)
    return pygame.Rect(r.x + 18, cab.bottom + 14, r.width - 36, r.height - 48 - 28)


def aviso(screen, t: str, centro: tuple, malo: bool = False, px: int = 20) -> pygame.Rect:
    """Aviso breve: tira de tinta (roja si es malo) con el texto en papel."""
    if malo and LECTURA['daltonicos']:
        t = f"✗ {t}"
    ancho = min(ANCHO - 80, fuente(px, 'negrita').size(str(t))[0] + 64)
    r = pygame.Rect(0, 0, ancho, px + 22)
    r.center = centro
    r.clamp_ip((0, 0, ANCHO, ALTO))
    tira(screen, r.inflate(8, 6), PAPEL, 16)
    tira(screen, r, ROJO if malo else TINTA, 14)
    texto(screen, t, r.center, px, 'negrita', PAPEL, 'center', ancho - 40)
    return r


# ════════════════════════════════════════════════════════════ encabezado, tablas, insignia y estados vacíos
M24 = 24
R_CABECERA = pygame.Rect(M24, 10, ANCHO - 2 * M24, 44)
R_VOLVER = pygame.Rect(R_CABECERA.right - 152, R_CABECERA.y + 4, 144, 36)


def cabecera(screen, titulo: str, mouse_pos, detalle: str = '', equipo=None, r_volver=R_VOLVER,
             fin_detalle: Optional[int] = None, t_volver: str = "VOLVER", acento: tuple = PAPEL) -> None:
    """El encabezado de todas las pantallas: barra de tinta, pestaña diagonal (`acento`) con el título, el detalle (con la
    insignia de `equipo`) y Volver a la derecha. `fin_detalle`: la x donde empiezan otros botones de la barra."""
    pygame.draw.rect(screen, TINTA, R_CABECERA)
    w = fuente(34, 'titulo').size(titulo)[0] + 52
    tira(screen, (R_CABECERA.x + 8, R_CABECERA.y + 4, w, 36), acento, 14)
    texto(screen, titulo, (R_CABECERA.x + 8 + w // 2, R_CABECERA.centery + 1), 34, 'titulo', ancla='center')
    x = R_CABECERA.x + w + 24
    if equipo is not None:
        insignia(screen, equipo, (x + 14, R_CABECERA.centery), 32)
        x += 38
    fin = fin_detalle or (r_volver.x if r_volver else R_CABECERA.right) - 12
    if detalle and fin - x > 60:
        texto(screen, detalle, (x, R_CABECERA.centery), 19, 'negrita', PAPEL, 'midleft', fin - x)
    if r_volver:
        boton(screen, r_volver, t_volver, pygame.Rect(r_volver).collidepoint(mouse_pos))


def insignia(screen, equipo, centro: tuple, alto: int = 32) -> None:
    """El escudo del club con su forma y sus colores (nada si no hay equipo)."""
    if equipo is None:
        return
    try:
        from alpha_football.ui import escudos
        s = escudos.insignia(equipo, alto)
    except Exception as e:
        logger.debug(f"insignia: sin escudo: {e}")
        return
    screen.blit(s, s.get_rect(center=(int(centro[0]), int(centro[1]))))


def titulo_bloque(screen, rect, t: str, derecha: str = '', alto: int = 36) -> int:
    """La franja negra con el título de una viñeta (o tabla). Devuelve la y donde empieza el contenido."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, TINTA, (r.x, r.y, r.width, alto))
    d = 0
    if derecha:
        d = texto(screen, derecha, (r.right - 14, r.y + alto // 2), 17, 'negrita', PAPEL, 'midright', r.width // 2).width
    texto(screen, t, (r.x + 14, r.y + alto // 2 + 1), 26, 'titulo', PAPEL, 'midleft', r.width - 40 - d)
    return r.y + alto


def encabezados(screen, rect, columnas: list, activa: Optional[int] = None, desc: bool = True, px: int = 16) -> None:
    """Cabecera negra de una tabla: [(título, x, ancla)] con ancla 'midleft', 'center' o 'midright'.
    La columna `activa` (la del orden) va en blanco con su flecha."""
    r = pygame.Rect(rect)
    pygame.draw.rect(screen, TINTA, r)
    for i, (t, x, ancla) in enumerate(columnas):
        if i == activa:
            d = fuente(px, 'negrita').size(t + ' ↓')[0]
            x0 = x if ancla == 'midleft' else x - d if ancla == 'midright' else x - d // 2
            pygame.draw.rect(screen, PAPEL, (x0 - 6, r.y + 3, d + 12, r.height - 6))
            texto(screen, t + (' ↓' if desc else ' ↑'), (x, r.centery), px, 'negrita', TINTA, ancla)
        else:
            texto(screen, t, (x, r.centery), px, 'negrita', PAPEL, ancla)


def franja(screen, rect, i: int, elegida: bool = False, encima: bool = False) -> tuple:
    """Fondo de una fila de tabla (alterna papel y tono; la elegida en tinta). Devuelve (color, secundario)."""
    r = pygame.Rect(rect)
    if elegida:
        pygame.draw.rect(screen, TINTA, r)
        pygame.draw.rect(screen, ROJO, (r.x, r.y, 6, r.height))
        return PAPEL, GRIS_CLARO
    pygame.draw.rect(screen, (206, 206, 206) if encima else TONO if i % 2 else PAPEL, r)
    return TINTA, GRIS


def dibujo(screen, cual: str, centro: tuple, lado: int = 90) -> None:
    """Dibujitos de tinta para los estados vacíos: balon, lupa, sobre, calendario, copa, disco o dormido."""
    def crear():
        k = 4
        n = 100 * k
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        g = 5 * k

        def pl(pts, relleno=PAPEL):
            q = [(a * k, b * k) for a, b in pts]
            pygame.draw.polygon(s, relleno, q)
            pygame.draw.polygon(s, TINTA, q, g)

        def circ(x, y, rad, relleno=PAPEL):
            pygame.draw.circle(s, relleno, (x * k, y * k), rad * k)
            pygame.draw.circle(s, TINTA, (x * k, y * k), rad * k, g)

        def linea(a, b, grueso=5):
            pygame.draw.line(s, TINTA, (a[0] * k, a[1] * k), (b[0] * k, b[1] * k), grueso * k)

        if cual == 'lupa':
            linea((60, 60), (88, 88), 13)
            circ(40, 40, 32)
            linea((28, 36), (38, 26))
        elif cual == 'sobre':
            pl([(8, 26), (92, 26), (92, 78), (8, 78)])
            linea((9, 28), (50, 56))
            linea((91, 28), (50, 56))
        elif cual == 'calendario':
            pl([(12, 18), (88, 18), (88, 90), (12, 90)])
            pl([(12, 18), (88, 18), (88, 36), (12, 36)], TINTA)
            linea((28, 10), (28, 24), 7)
            linea((72, 10), (72, 24), 7)
            linea((36, 52), (64, 76), 7)
            linea((64, 52), (36, 76), 7)
        elif cual == 'copa':
            for x in (20, 80):
                circ(x, 30, 14)
            pl([(22, 12), (78, 12), (70, 52), (56, 64), (44, 64), (30, 52)])
            pl([(44, 64), (56, 64), (58, 78), (42, 78)], TINTA)
            pl([(28, 78), (72, 78), (72, 92), (28, 92)])
        elif cual == 'disco':
            circ(50, 50, 40, TINTA)
            circ(50, 50, 15)
            circ(50, 50, 4, TINTA)
        else:                                   # balón (o balón dormido)
            circ(48, 56, 34)
            import math
            pl([(48 + 12 * math.sin(i * 2 * math.pi / 5), 56 - 12 * math.cos(i * 2 * math.pi / 5)) for i in range(5)], TINTA)
            for i in range(5):
                a = i * 2 * math.pi / 5
                linea((48 + 12 * math.sin(a), 56 - 12 * math.cos(a)), (48 + 33 * math.sin(a), 56 - 33 * math.cos(a)), 3)
            if cual == 'dormido':
                for x, y, t in ((72, 20, 8), (86, 6, 6)):
                    linea((x, y), (x + t * 1.6, y), 3)
                    linea((x + t * 1.6, y), (x, y + t * 1.6), 3)
                    linea((x, y + t * 1.6), (x + t * 1.6, y + t * 1.6), 3)
        return pygame.transform.smoothscale(s, (lado, lado))
    s = capa(('dibujo', cual, lado), crear)
    screen.blit(s, s.get_rect(center=(int(centro[0]), int(centro[1]))))


def vacio(screen, rect, cual: str, frase: str, ayuda: str = '') -> None:
    """Estado vacío: dibujito, frase graciosa y qué hacer, centrados en `rect`."""
    r = pygame.Rect(rect)
    ancho = min(520, r.width - 32)
    l1, l2 = lineas(frase, ancho, 24, 'negrita', 2), lineas(ayuda, ancho, 18, 'texto', 3) if ayuda else []
    lado = max(48, min(96, r.height - len(l1) * 30 - len(l2) * 22 - 24))
    y = r.centery - (lado + 10 + len(l1) * 30 + len(l2) * 22) // 2
    dibujo(screen, cual, (r.centerx, y + lado // 2), lado)
    y += lado + 10
    for t in l1:
        texto(screen, t, (r.centerx, y), 24, 'negrita', TINTA, 'midtop')
        y += 30
    for t in l2:
        texto(screen, t, (r.centerx, y), 18, 'texto', GRIS, 'midtop')
        y += 22


# ════════════════════════════════════════════════════════════ barra de secciones
SECCIONES = [('inicio', "Inicio"), ('direccion', "Dirección"), ('oficina', "Oficina"),
             ('negociaciones', "Negociaciones"), ('finanzas', "Finanzas"), ('opciones', "Opciones")]
R_NAV = pygame.Rect(MARGEN, 10, ANCHO - 2 * MARGEN, 42)
R_CORREO = pygame.Rect(R_NAV.right - 150, R_NAV.y, 150, R_NAV.height)


def rects_nav() -> dict:
    """{clave: rect} de las secciones."""
    libre = R_CORREO.x - R_NAV.x - 16
    w = libre // len(SECCIONES)
    return {c: pygame.Rect(R_NAV.x + 8 + i * w, R_NAV.y, w, R_NAV.height) for i, (c, _t) in enumerate(SECCIONES)}


def barra_nav(screen, actual: str, mouse_pos, correos: int = 0, cuentas: Optional[dict] = None) -> None:
    """La barra negra de secciones, la misma en todas partes: la actual va en papel. `cuentas`: {clave: pendientes}."""
    pygame.draw.rect(screen, TINTA, R_NAV)
    for clave, t in SECCIONES:
        r = rects_nav()[clave]
        aqui, encima = clave == actual, r.collidepoint(mouse_pos)
        navegacion.registrar(r, t, pestana='barra', activa=aqui) if clave != 'opciones' else navegacion.registrar(r, t)
        if aqui:
            tira(screen, r.inflate(0, -6), PAPEL, 12)
        elif encima:
            tira(screen, r.inflate(0, -6), GRIS, 12)
        d = texto(screen, t, r.center, 19, 'negrita', TINTA if aqui else PAPEL, 'center', r.width - 44)
        n = (cuentas or {}).get(clave, 0)
        if n:
            punto(screen, (d.right + 14, r.centery), n)
    pygame.draw.line(screen, PAPEL, (R_CORREO.x, R_NAV.y + 6), (R_CORREO.x, R_NAV.bottom - 7), 2)
    navegacion.registrar(R_CORREO, 'CORREO')
    if R_CORREO.collidepoint(mouse_pos):
        tira(screen, R_CORREO.inflate(-10, -6), GRIS, 12)
    t = f"Correo: {correos}" if correos else "Correo"
    d = texto(screen, t, R_CORREO.center, 19, 'negrita', PAPEL, 'center', R_CORREO.width - 30)
    if correos:
        pygame.draw.circle(screen, PAPEL, (d.x - 13, R_CORREO.centery), 6)
        pygame.draw.circle(screen, ROJO, (d.x - 13, R_CORREO.centery), 5)


def seccion_en(pos) -> Optional[str]:
    """Clave de la sección (o 'correo') que hay en `pos`."""
    if not pos:
        return None
    if R_CORREO.collidepoint(pos):
        return 'correo'
    return next((c for c, r in rects_nav().items() if r.collidepoint(pos)), None)


def ir_a_seccion(estado: dict, clave: str, desde: str) -> str:
    """La pantalla de una sección, pulsada desde `desde` (fuera de Inicio)."""
    if clave == 'correo':
        return 'notificaciones_screen'
    if clave == 'opciones':
        estado['options_return'] = desde
        return 'options_screen'
    estado['hub_tab'], estado['hub_foco'] = clave, 0
    estado['hub_bar_foco'] = [c for c, _t in SECCIONES].index(clave)
    return 'league_screen'


def punto(screen, centro: tuple, n: int) -> None:
    """Círculo rojo con lo pendiente (9+ como mucho)."""
    pygame.draw.circle(screen, PAPEL, centro, 12)
    pygame.draw.circle(screen, ROJO, centro, 11)
    texto(screen, '9+' if n > 9 else n, centro, 15, 'negrita', PAPEL, 'center')


# ════════════════════════════════════════════════════════════ transición entre pantallas
MS_TRANSICION = 250
_paso = {'foto': None, 't0': None}


def empezar_transicion(screen, estado: dict) -> None:
    """Guarda la pantalla que se deja; el corte se dibuja encima de la nueva, que ya recibe teclas y clics."""
    if not estado.get('animaciones', True):
        _paso['foto'] = None
        return
    try:
        _paso.update(foto=screen.copy(), t0=None)
    except Exception as e:
        logger.error(f"No se pudo empezar la transición: {e}")


def dibujar_transicion(screen, ahora: Optional[int] = None) -> bool:
    """El corte diagonal de tinta que cruza la pantalla. True mientras siga."""
    foto = _paso['foto']
    if foto is None:
        return False
    ahora = pygame.time.get_ticks() if ahora is None else ahora
    if _paso['t0'] is None:                 # empieza a contar con la pantalla nueva ya dibujada
        _paso['t0'] = ahora
    k = (ahora - _paso['t0']) / MS_TRANSICION
    if k >= 1 or k < 0 or foto.get_size() != screen.get_size():
        _paso['foto'] = None
        return False
    w, h = screen.get_size()
    sesgo, ancho = 260, 300
    x = -ancho - sesgo + (w + ancho + sesgo * 2) * (1 - (1 - k) ** 2)      # borde de atrás de la tinta
    paso = 12
    for y in range(0, h, paso):                                            # delante de la tinta, la pantalla vieja
        fx = int(x + ancho / 2 + sesgo * (1 - y / h))
        if fx < w:
            fx = max(0, fx)
            screen.blit(foto, (fx, y), (fx, y, w - fx, paso))

    def banda(d0, d1, color):
        poligono(screen, [(x + d0 + sesgo, -1), (x + d1 + sesgo, -1), (x + d1, h), (x + d0, h)], color)
    banda(0, ancho, TINTA)
    banda(ancho * .12, ancho * .17, PAPEL)
    banda(ancho * .8, ancho * .9, ROJO)
    return True


# ════════════════════════════════════════════════════════════ logo («Balón de impacto»)
_ROJO_LOGO = [(35, 162), (65, 145), (12, 133), (52, 111), (10, 100), (52, 89), (12, 67), (65, 55), (35, 38)]
_BLANCO_LOGO = [(147, 32.4), (151, 75), (164, 100), (151, 125), (147, 167.6), (136, 172.2), (140, 129), (118, 129),
                (105, 109), (63, 100), (105, 91), (118, 71), (140, 71), (136, 27.8)]
# letra: (ancho, contorno, huecos)
_LETRAS = {
    'A': (75, [(24, 0), (43, 0), (65, 68), (46, 68), (43, 55), (21, 55), (16, 68), (0, 68)], [[(26, 41), (39, 41), (34, 20)]]),
    'L': (61, [(0, 0), (18, 0), (18, 51), (51, 51), (51, 68), (0, 68)], []),
    'P': (68, [(0, 0), (48, 0), (58, 11), (58, 39), (49, 47), (18, 47), (18, 68), (0, 68)],
          [[(18, 16), (18, 31), (36, 31), (40, 28), (40, 19), (37, 16)]]),
    'H': (71, [(0, 0), (18, 0), (18, 23), (43, 23), (43, 0), (61, 0), (61, 68), (43, 68), (43, 42), (18, 42), (18, 68), (0, 68)], []),
    'F': (64, [(0, 0), (53, 0), (53, 17), (18, 17), (18, 29), (47, 29), (47, 46), (18, 46), (18, 68), (0, 68)], []),
    'O': (71, [(8, 0), (51, 0), (60, 10), (60, 58), (51, 68), (9, 68), (0, 58), (0, 10)],
          [[(21, 16), (18, 19), (18, 49), (21, 52), (39, 52), (42, 49), (42, 19), (39, 16)]]),
    'T': (66, [(0, 0), (55, 0), (55, 17), (37, 17), (37, 68), (18, 68), (18, 17), (0, 17)], []),
    'B': (72, [(0, 0), (50, 0), (60, 10), (60, 26), (52, 33), (61, 40), (61, 58), (51, 68), (0, 68)],
          [[(18, 15), (18, 26), (37, 26), (42, 23), (42, 18), (39, 15)], [(18, 41), (18, 53), (40, 53), (43, 50), (43, 44), (40, 41)]]),
}


def _simbolo(s, x: float, y: float, k: float) -> None:
    import math
    aro = [(100 + 76 * math.cos(a), 100 + 76 * math.sin(a)) for a in (math.radians(-90 + i * 6) for i in range(31))]
    for pts, color in ((aro + _ROJO_LOGO, ROJO), (_BLANCO_LOGO, PAPEL)):
        pygame.draw.polygon(s, color, [(x + a * k, y + b * k) for a, b in pts])


def logo(alto: int, letra=TINTA, solo_simbolo: bool = False) -> pygame.Surface:
    """El logo a `alto` px (con las letras en `letra`) o solo el balón."""
    def crear():
        m = 3
        if solo_simbolo:
            s = pygame.Surface((alto * m, alto * m), pygame.SRCALPHA)
            _simbolo(s, 0, 0, alto * m / 200)
            return pygame.transform.smoothscale(s, (alto, alto))
        k = alto * m / 282
        s = pygame.Surface((int(909 * k), alto * m), pygame.SRCALPHA)
        _simbolo(s, 16 * k, -4 * k, 1.42 * k)
        for palabra, ox, oy, sx, sy in (("ALPHA", 327, 35, 1.6224, 1.8088), ("FOOTBALL", 309, 181, .96056, 1.04412)):
            dx = 0
            for ch in palabra:
                paso, contorno, huecos = _LETRAS[ch]

                def p(a, b):
                    return ((ox + (a + dx - .23 * b + 15.64) * sx) * k, (oy + b * sy) * k)
                pygame.draw.polygon(s, letra, [p(a, b) for a, b in contorno])
                for h_ in huecos:
                    pygame.draw.polygon(s, (0, 0, 0, 0), [p(a, b) for a, b in h_])
                dx += paso
        return pygame.transform.smoothscale(s, (int(909 * alto / 282), alto))
    return capa(('logo', alto, letra, solo_simbolo), crear)
