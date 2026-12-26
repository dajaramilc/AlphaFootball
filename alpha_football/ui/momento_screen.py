# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LOS GRANDES MOMENTOS, EN ESCENA
Cada momento de momentos.py se cuenta en una a cuatro escenas a pantalla completa. Aquí va la función: quién sale (Escena), cómo
se pasa de una escena a otra sin congelar la imagen y las teclas. El motor está en momentos_motor.py y las escenas en
momentos_campeon.py (títulos), momentos_inicio.py (primer día y fundación) y momentos_carrera.py (lo demás).
Enter, clic o espacio: siguiente escena · Esc: saltar. La última espera a que sigas.
"""
from __future__ import annotations

import logging
import math
import time
from typing import Any, Optional

import pygame

from alpha_football import capitan, identidad, momentos as MO, sonidos
from alpha_football.ciudad import talla_estadio
from alpha_football.ui import manga as M, navegacion
from alpha_football.ui import momentos_campeon, momentos_carrera, momentos_color as C, momentos_inicio, momentos_motor as MM
from alpha_football.ui import momentos_sonido
from alpha_football.ui import vinetas as V
from alpha_football.ui.gol_animado import _01, _acelera, _frena, _rebote
from alpha_football.ui.momentos_inicio import FUNDACIONES, LLEGADAS  # noqa: F401  (los textos de cada club y de cada historia)

logger = logging.getLogger(__name__)
W, H = M.ANCHO, M.ALTO
# escena -> (función, ms que dura, en qué ms grita la tribuna o None, cómo entra: 'tinta', 'destello' o 'barrido')
ESCENAS: dict = {**momentos_campeon.ESCENAS, **momentos_inicio.ESCENAS, **momentos_carrera.ESCENAS}
MS_CIERRA, MS_ABRE, MAX_ESPERA = 230, 330, 4000
_v: dict = {'id': None}


# ════════════════════════════════════════════════════════════ quién sale
class Escena:
    """El reparto y los colores de un momento: se arma una vez."""

    def __init__(self, estado: dict, m: dict):
        self.estado, self.m = estado, m
        mi = estado['mi_equipo']
        self.club = (mi if mi.nombre == m['club'] else self._buscar(estado, m['club'])) or mi
        self.ficha = identidad.de(self.club)
        # las copas con final única se ganan en un estadio grande que no es de nadie; lo demás, en casa
        self.talla_casa = talla_estadio(estado, self.club)
        self.talla = '' if m.get('codigo') in (*MO.INTERNACIONALES, 'copa_nacional') else self.talla_casa
        reparto = V.Reparto(self.club, self.club, estado)
        plantel = list(self.club.jugadores)
        propios = sorted((x for x in plantel if x.posicion != 'POR'), key=lambda x: -x.overall)
        self.j = MO.jugador_de(estado, m) or (propios[0] if propios else None)
        # la cinta: en una copa, del que la levantó aquel día; en lo demás, del capitán de hoy
        reparto.capitanes['l'] = self.j if m['tipo'] == 'titulo' else capitan.de(self.club)

        def de(x, portero=None):
            return C.persona(reparto.de(x, 'l', portero))
        self.p = de(self.j)
        self.dorsal = (m.get('jugador') or {}).get('dorsal') or (reparto.dorsal(self.j, 'l') if self.j is not None else '') or ''
        resto = [x for x in propios if x is not self.j and getattr(x, 'apellido', '') != getattr(self.j, 'apellido', '')]
        self.otros = [de(x) for x in resto[:4]]
        while len(self.otros) < 4:
            self.otros.append(self.p)
        arqueros = sorted((x for x in plantel if x.posicion == 'POR' and x is not self.j), key=lambda x: -x.overall)
        self.arquero = de(arqueros[0], True) if arqueros else self.otros[3]
        libres = resto[4:] or resto or [self.j]
        self.viejo, self.joven = max(libres, key=lambda x: (x.edad, x.overall)), min(libres, key=lambda x: (x.edad, -x.overall))
        self.p_viejo, self.p_joven = de(self.viejo), de(self.joven)
        try:
            self.dt = C.persona(V.tecnico(estado))
        except Exception as e:
            logger.debug(f"momento: técnico: {e}")
            self.dt = None
        self.dt = self.dt or self.p
        self.dt_nombre = str(estado.get('dt_nombre') or "Míster")
        self.nombre = getattr(self.j, 'nombre_completo', '') or ''
        self.apellido = getattr(self.j, 'apellido', '') or self.nombre
        self.escenas = [n for n in MO.escenas_de(m) if n in ESCENAS]
        # (duración, función, nombre de la escena)
        self.actos = tuple((ESCENAS[n][1], ESCENAS[n][0], n) for n in self.escenas)

    @staticmethod
    def _buscar(estado: dict, nombre: str) -> Any:
        try:
            from alpha_football import competiciones as CP
            return CP.equipo_por_nombre(estado, nombre)
        except Exception as e:
            logger.debug(f"momento: club {nombre}: {e}")
            return None


def pintar(screen, e: Escena, acto: int, t: float, rastro: Optional[list] = None) -> None:
    """Un cuadro del acto en el milisegundo `t`."""
    e.va, e.ultimo = acto, acto == len(e.actos) - 1
    e.actos[acto][1](e, MM.Toma(screen, e, t, rastro), t)


# ════════════════════════════════════════════════════════════ de una escena a otra
def _telon(screen, e: Escena, u: float, abre: bool, como: str) -> None:
    """Tapa (`abre=False`, u de 0 a 1) o destapa la escena, que sigue moviéndose debajo."""
    uno, dos = tuple(e.ficha['principal']), tuple(e.ficha['secundario'])
    if como == 'destello':
        s = MM.capa(('blanco',), lambda: pygame.Surface((W, H)))
        s.fill(M.PAPEL)
        s.set_alpha(round(255 * ((1 - u) ** 1.5 if abre else _acelera(u))))
        screen.blit(s, (0, 0))
        return
    if como == 'barrido':                                   # paneo rapidísimo: franjas que cruzan
        for i in range(12):
            y, atraso = i * H / 12, MM.ruido(i + 3) * .3
            k = _01((u * 1.3 - atraso))
            x0, x1 = (k * W * 1.05, W * 1.05) if abre else (0, k * W * 1.1)
            if x1 - x0 > 1:
                pygame.draw.rect(screen, (M.TINTA, uno, M.TINTA, M.PAPEL)[i % 4] if i % 4 else M.TINTA, (round(x0), round(y), round(x1 - x0) + 1, round(H / 12) + 1))
        return
    k, sesgo = _frena(u) if abre else 1 - (1 - u) ** 2, 260
    largo = W + sesgo * 2 + 220
    for atras, color in ((0, uno), (70, dos if sum(dos) > 60 else M.PAPEL), (130, M.TINTA)):
        a, b = (-sesgo - 220 + k * largo + atras, W + sesgo + 220) if abre else (-sesgo - 300, -sesgo - 220 + k * largo - atras + (130 if u >= 1 else 0))
        if b > a:
            M.poligono(screen, [(a + sesgo, -1), (b + sesgo, -1), (b, H), (a, H)], color)


def _cortina(screen, e: Escena, t: float) -> None:
    """Tinta entera con el escudo mientras se arma la primera escena."""
    screen.fill(M.TINTA)
    img = MM.capa(('insignia', getattr(e.club, 'nombre', ''), tuple(e.ficha['principal']), 240), lambda: V.insignia(e.club, 240))
    k = 1 + .05 * math.sin(t / 160)
    r = pygame.transform.rotozoom(img, 0, _rebote(_01(t / 260 + .3)) * k)
    for i in range(24):
        a = i * math.tau / 24 + t / 900
        d = 190 + 14 * math.sin(t / 130 + i)
        pygame.draw.circle(screen, tuple(e.ficha['principal']) if i % 2 else M.PAPEL, (W / 2 + math.cos(a) * d, H / 2 + math.sin(a) * d), 4)
    screen.blit(r, r.get_rect(center=(W // 2, H // 2)))


class Funcion:
    """La puesta en escena de un momento: qué escena va, su reloj y el paso a la siguiente."""

    def __init__(self, estado: dict, m: dict):
        self.e = Escena(estado, m)
        self.acto, self.t0 = 0, None
        self.antes: Optional[tuple] = None                  # (acto, t0) de la que se va, mientras el telón la tapa
        self.cierra0 = 0
        self.nacio: Optional[int] = None
        self.grito = -1
        self.sonado: dict = {}                              # lo que ya sonó de momentos_sonido
        self.taller = [MM.preparar(self.e, f, ms + (2600 if i == len(self.e.actos) - 1 else 400)) for i, (ms, f, _n) in enumerate(self.e.actos)]
        self.capas: Any = MM.preparar_capas(self.e, [(f, ms) for ms, f, _n in self.e.actos])
        self.listas: set = set()

    def trabajar(self, acto: int, ms: float) -> bool:
        """Adelanta lo que falta de `acto` durante `ms` milisegundos. True si ya está."""
        fin = time.perf_counter() + ms / 1000
        while self.capas is not None and time.perf_counter() < fin:
            r = next(self.capas, self)
            if r is self:
                self.capas = None
            elif r == 'espera':                             # un fondo a medias en el otro hilo: que siga la función
                break
        while acto not in self.listas and self.capas is None and time.perf_counter() < fin:
            if next(self.taller[acto], self) is self:
                self.listas.add(acto)
        return acto in self.listas and self.capas is None

    def sigue(self, ahora: int, animada: bool) -> None:
        self.antes, self.cierra0 = (self.acto, self.t0) if animada and self.t0 is not None else None, ahora
        self.acto, self.t0 = self.acto + 1, None

    def cuadro(self, screen, ahora: int, animada: bool) -> float:
        """Pinta lo que toca y devuelve el milisegundo de la escena."""
        e, inicio = self.e, time.perf_counter()
        ms, _f, nombre = e.actos[self.acto]
        self.nacio = self.nacio if self.nacio is not None else ahora
        if not animada:
            pintar(screen, e, self.acto, ms - 60)
            return ms - 60
        como = ESCENAS[nombre][3]
        if self.antes is not None:                          # la anterior sigue viva mientras el telón la tapa
            u = (ahora - self.cierra0) / MS_CIERRA
            if u < 1:
                pintar(screen, e, self.antes[0], ahora - self.antes[1])
                _telon(screen, e, u, False, como)
                self.trabajar(self.acto, 3)
                return 0
            self.antes = None
        if self.t0 is None:
            if not self.trabajar(self.acto, 24) and ahora - max(self.cierra0, self.nacio) < MAX_ESPERA:
                if self.acto == 0:
                    _cortina(screen, e, ahora - self.nacio)
                else:
                    _telon(screen, e, 1, False, como)
                return 0
            self.t0 = ahora
        t = ahora - self.t0
        pintar(screen, e, self.acto, t)
        if t < MS_ABRE:
            _telon(screen, e, t / MS_ABRE, True, como)
        if self.acto + 1 < len(e.actos):                    # lo que sobre del cuadro, para la que viene
            self.trabajar(self.acto + 1, max(1.0, min(5.0, 12 - (time.perf_counter() - inicio) * 1000)))
        return t


# ════════════════════════════════════════════════════════════ la pantalla
R_SIGUE, R_SALTA = pygame.Rect(W - 210, 12, 190, 40), pygame.Rect(W - 330, 12, 110, 40)


def _botones(screen, mouse_pos, ultimo: bool) -> None:
    M.boton(screen, R_SIGUE, "Continuar" if ultimo else "Siguiente", R_SIGUE.collidepoint(mouse_pos), principal=True, px=20)
    if not ultimo:
        M.boton(screen, R_SALTA, "Saltar", R_SALTA.collidepoint(mouse_pos), px=18)


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """El momento pendiente (o el que se eligió en la lista). Al terminar vuelve a donde iba."""
    destino = estado.get('momento_volver') or 'league_screen'
    try:
        elegido = estado.get('momento_ver')
        m = elegido or MO.pendiente(estado)
        if not m:
            estado.pop('momento_volver', None)
            return destino
        if _v['id'] != (id(estado), m['id']):
            _v.update(id=(id(estado), m['id']), f=Funcion(estado, m))
        f: Funcion = _v['f']
        ahora, animada = pygame.time.get_ticks(), bool(estado.get('animaciones', True))
        ultimo = f.acto == len(f.e.actos) - 1
        pasa = salta = False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return 'quit'
            if ev.type == pygame.KEYDOWN:
                salta |= ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE)
                pasa |= ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_RIGHT)
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if not ultimo and R_SALTA.collidepoint(ev.pos):
                    salta = True
                else:
                    pasa = True
        navegacion.propio()
        if animada and not ultimo and f.t0 is not None and ahora - f.t0 > f.e.actos[f.acto][0]:
            pasa = True
        if pasa and not ultimo and not salta:
            f.sigue(ahora, animada)
        elif salta or pasa:
            _v.update(id=None, f=None)
            estado.pop('momento_ver', None)
            estado.pop('momento_volver', None)
            if not elegido:
                MO.visto(estado, m)
                if MO.pendiente(estado):                    # hay otro en cola: sigue de una vez
                    estado['momento_volver'] = destino
                    return 'momento_screen'
            return destino
        t = f.cuadro(screen, ahora, animada)
        if animada and f.t0 is not None:
            momentos_sonido.avanzar(f.sonado, f.acto, f.e.escenas[f.acto], t)
        suena = ESCENAS[f.e.escenas[f.acto]][2]
        if suena is not None and f.t0 is not None and t >= suena and f.grito != f.acto or (not animada and suena is not None and f.grito != f.acto):
            f.grito = f.acto
            titulo = m['tipo'] == 'titulo'                  # a la copa se le canta; el del travesaño es sobre la hora
            sonidos.gol(True, 'agonico' if f.e.escenas[f.acto] == 'travesano' else 'goleada' if titulo else 'normal', f.e.talla)
        _botones(screen, pygame.mouse.get_pos(), f.acto == len(f.e.actos) - 1)
        return None
    except Exception as ex:
        logger.error(f"Error en momento_screen: {ex}", exc_info=True)
        _v.update(id=None, f=None)
        try:
            MO.visto(estado, estado.pop('momento_ver', None) or MO.pendiente(estado) or {})
        except Exception:
            estado.get('datos_carrera', {}).pop('momentos', None)
        estado.pop('momento_volver', None)
        return destino
