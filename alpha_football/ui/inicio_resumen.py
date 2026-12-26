# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — «CONTINUAR», EN EL MENÚ
La portada de tu partida más reciente: tu técnico con su cara, el escudo y los colores del club, el puesto en la tabla y,
abajo, lo demás (fecha, últimos partidos, próximo rival, tamaño del club, confianza y títulos).

Los datos vienen de save.resumen_de: están en la cabecera de la partida o, si es de antes, se sacan de ella en otro hilo la
primera vez. Mientras tanto se ve lo que ya se sabe: el club, la temporada y la jornada. Como las demás escenas del menú
(escenas_menu.py), las capas se pintan una vez en el taller y en cada cuadro solo se mueven. Medidas en píxeles de la
escena, que es de 810 × 720; el panel del menú le tapa la izquierda en diagonal, de x = 193 arriba a 23 abajo.
"""
from __future__ import annotations

import logging
import math
import threading
from datetime import date
from typing import Any, Callable, Optional

import pygame

from alpha_football import save
from alpha_football.ui import escenas_menu as EM, figuras_tinta as F, manga as M, personajes as P, vinetas

logger = logging.getLogger(__name__)
PAPEL, TINTA = M.PAPEL, M.TINTA
W, H = EM.TAM
CARA, ZOOM = (596, 196), 1.12                 # dónde va la cara del técnico y a qué tamaño
CASILLAS = (84, 266, 452, 634)                # las cuatro de abajo
ANCHO_CASILLA = 166
GRIS = (186, 186, 186)
COLOR_FORMA = {'G': (34, 150, 88), 'E': (214, 158, 30), 'P': (206, 30, 52)}
MINIMO = 15                                   # ningún texto baja de aquí


# ════════════════════════════════════════════════════════════ letras
def _cabe(texto: str, px: int, ancho: int, estilo: str, minimo: int) -> tuple:
    """(texto, tamaño) que entran en `ancho`: primero se achica la letra y al final se corta con «…»."""
    while px > minimo and M.fuente(px, estilo).size(texto)[0] > ancho:
        px -= 1
    if M.fuente(px, estilo).size(texto)[0] > ancho:
        while texto and M.fuente(px, estilo).size(texto + "…")[0] > ancho:
            texto = texto[:-1]
        texto = texto.rstrip() + "…"
    return texto, px


def letras(texto: Any, px: int, color: tuple = PAPEL, ancho: int = 9999, estilo: str = 'titulo', borde: int = 0, minimo: int = MINIMO) -> pygame.Surface:
    """El texto sin aire a los lados (el renglón queda de alto entero); con `borde`, ceñido a la tinta y con un contorno del
    color contrario."""
    texto, px = _cabe(str(texto), px, ancho, estilo, minimo)
    s = M.fuente(px, estilo).render(texto, True, color).convert_alpha()
    r = s.get_bounding_rect()
    s = s.subsurface(r if borde else (r.x, 0, r.w, s.get_height())) if r.w else s
    if not borde:
        return s.copy()
    fuera = pygame.Surface((s.get_width() + borde * 2, s.get_height() + borde * 2), pygame.SRCALPHA)
    orla = pygame.mask.from_surface(s, 90).to_surface(setcolor=(*(TINTA if color != TINTA else PAPEL), 255), unsetcolor=(0, 0, 0, 0))
    for i in range(24):
        a = i * math.pi / 12
        fuera.blit(orla, (borde + round(math.cos(a) * borde), borde + round(math.sin(a) * borde)))
    fuera.blit(s, (borde, borde))
    return fuera


def renglones(texto: str, px: int, ancho: int) -> list:
    """El texto en uno o dos renglones, partido entre palabras donde quepa."""
    palabras = texto.split()
    n = len(palabras)
    while n > 1 and M.fuente(px, 'titulo').size(' '.join(palabras[:n]))[0] > ancho:
        n -= 1
    return [' '.join(x) for x in (palabras[:n], palabras[n:]) if x]


def _tono(c: tuple, k: float) -> tuple:
    """Más claro (k > 0) o más oscuro (k < 0)."""
    return tuple(round(v + (255 - v) * k) if k > 0 else round(v * (1 + k)) for v in c)


# ════════════════════════════════════════════════════════════ las capas
class Dibujo:
    """Todo lo pintado de una portada. `cosas`: nombre -> (imagen, x, y, cuándo entra, desde dónde llega)."""

    def __init__(self, partida: dict, r: Optional[dict]):
        from alpha_football import identidad
        self.r = r
        nombre = str((r or {}).get('club') or partida.get('equipo_nombre') or "Tu club")
        club = {'nombre': nombre, 'identidad': partida.get('identidad')}
        ficha = identidad.de(club)
        self.uno, self.dos = tuple(ficha['principal']), tuple(ficha['secundario'])
        self.tinta = EM.letra_sobre(self.uno)
        self.rayo = _tono(self.uno, .16 if sum(self.uno) < 600 else -.1)
        self.cosas: dict = {}
        self.papel = EM.trozos((self.dos, PAPEL if sum(self.uno) < 600 else TINTA, _tono(self.uno, -.45)))
        self.gente = [EM.pieza(lambda c, i=i: F.hincha(c, 0, 0, 1, self.dos if i % 2 else self.uno, self.uno if i % 2 else self.dos, 11 + i),
                               (-90, -150, 90, 150)) for i in range(6)]
        self.bandera = self._bandera()
        self.dt = self.risa = self.parpados = None
        if r:
            self._tecnico(r)
        self._franja(club, nombre, grande=self.dt is None)
        self._abajo(partida, r)

    def _pon(self, nombre: str, img: pygame.Surface, x: float, y: float, cuando: float, de: tuple = (70, 0), ancla: str = 'topleft') -> None:
        q = img.get_rect(**{ancla: (round(x), round(y))})
        self.cosas[nombre] = (img, q.x, q.y, cuando, de)

    def _bandera(self) -> pygame.Surface:
        w, h = 190, 128
        s = pygame.Surface((w * 2, h * 2), pygame.SRCALPHA)
        s.fill(self.dos)
        for i in (0, 2):
            pygame.draw.rect(s, self.uno, (0, i * h * 2 // 3, w * 2, h * 2 // 3))
        pygame.draw.rect(s, TINTA, s.get_rect(), 9)
        return pygame.transform.smoothscale(s, (w, h))

    # ---- el técnico
    def _tecnico(self, r: dict) -> None:
        from alpha_football.ui import laminas as L
        quien = L.dt_de({'dt_nombre': r.get('dt_nombre'), 'temporada': r.get('temporada'), 'datos_carrera': {'tecnico': r.get('tecnico')}})
        caja = (-225, -200, 225, 210)

        def con(boca):
            return EM.pieza(lambda c: F.busto(c, 0, 0, 1, quien, boca=boca, filo=5), caja, k=ZOOM)
        self.dt = con(0)
        if str(r.get('forma') or '')[-1:] == 'G':             # viene de ganar: de rato en rato se le sale la risa
            self.risa = con(2)
        if 'gafas' not in quien.rasgos['extras']:
            self.parpados = EM.pieza(lambda c: _parpados(c, quien.rasgos), (-60, -40, 80, 40), k=ZOOM)

    # ---- el puesto y el club
    def _franja(self, club: dict, nombre: str, grande: bool) -> None:
        from alpha_football.ui import escudos
        r = self.r
        if r and r.get('puesto') and r.get('pj'):
            self._pon('puesto', letras(f"{r['puesto']}.º", 300, self.tinta, 288, borde=9), 178, 26, .1, (0, -260))
            puntos = f"{r['puntos']} {'punto' if r['puntos'] == 1 else 'puntos'} en {r['pj']} {'partido' if r['pj'] == 1 else 'partidos'}"
            self._pon('puntos', self._etiqueta(puntos, 280, 24), 152, 262, .28, (-90, 0))
        elif r:
            self._pon('puesto', letras("Por debutar", 96, self.tinta, 288, borde=7), 178, 90, .1, (0, -260))
        if r and r.get('titulos'):
            n = r['titulos']
            self._pon('titulos', self._etiqueta(f"{n} título{'s' if n > 1 else ''}", 220, 24, copa=True), 143, 304, .4, (-90, 0))
        self.escudo = escudos.insignia(club, 330 if grande else 176)
        self.luz = pygame.mask.from_surface(self.escudo, 100).to_surface(setcolor=(255, 255, 255, 150), unsetcolor=(0, 0, 0, 0))
        self.en_escudo = (478, 210) if grande else (178, 434)
        x = 150 if grande else 284
        _t, px = _cabe(nombre, 96, 786 - x, 'titulo', 30)
        lineas = [nombre] if px >= 56 else renglones(nombre, 54, 786 - x)      # el nombre largo va en dos renglones
        for i, t in enumerate(lineas):
            y = 470 + (i - (len(lineas) - 1) / 2) * 44
            self._pon(f'club{i}', letras(t, 96 if len(lineas) == 1 else 54, PAPEL, 786 - x, minimo=30), x, y, .16 + i * .06, (260, 0), 'midleft')

    def _etiqueta(self, texto: str, ancho: int, px: int, copa: bool = False) -> pygame.Surface:
        t = letras(texto, px, PAPEL, ancho - 40, 'negrita')
        sobra = 30 if copa else 0
        s = pygame.Surface((t.get_width() + 40 + sobra, 36), pygame.SRCALPHA)
        w = s.get_width()
        pygame.draw.polygon(s, TINTA, [(9, 0), (w, 0), (w - 9, 36), (0, 36)])
        if copa:
            c = EM.pieza(lambda c: F.copa(c, 0, 0, .17), (-30, -40, 30, 10))
            s.blit(c.img, c.img.get_rect(center=(26, 18)))
        s.blit(t, t.get_rect(midleft=(18 + sobra, 18)))
        return s

    # ---- lo de abajo
    def _abajo(self, partida: dict, r: Optional[dict]) -> None:
        datos = r or partida
        temporada = f"Temporada {datos.get('temporada') or 1}"
        try:
            from alpha_football.calendario import texto_fecha
            cuando = texto_fecha(date.fromisoformat(str(datos.get('dia'))))
        except ValueError:
            cuando = f"jornada {partida.get('jornada') or 1}"
        fecha = letras(f"{temporada}, {cuando}", 21, PAPEL, 330, 'negrita')
        self._pon('fecha', fecha, 788, 543, .34, ancla='midright')
        dt = str(datos.get('dt_nombre') or '').strip()
        if dt and dt != '—':
            self._pon('dt', letras(dt, 42, PAPEL, 690 - fecha.get_width() - 20), 98, 543, .3, ancla='midleft')
        if not r:
            return
        division = f"{r.get('division') or 1}.ª división, puesto {r.get('puesto')} de {r.get('equipos')}"
        self._pon('division', letras(division, 18, GRIS, 330, 'negrita'), 788, 577, .4, ancla='midright')
        self._pon('liga', letras(r.get('liga') or '', 18, GRIS, 350, 'negrita'), 92, 577, .38, ancla='midleft')

        def rotulo(i, texto):
            self._pon(f'rotulo{i}', letras(texto, 17, GRIS, ANCHO_CASILLA, 'negrita'), CASILLAS[i], 614, .48 + i * .1, ancla='midleft')
        rotulo(0, "Últimos en la liga")
        self.forma = [self._ficha(x) for x in str(r.get('forma') or '')[-5:]]
        if not self.forma:
            self._pon('sin forma', letras("Sin partidos", 26, PAPEL, ANCHO_CASILLA), CASILLAS[0], 656, .56, ancla='midleft')
        self._proximo(r.get('proximo'), rotulo)
        rotulo(2, "Tamaño del club")
        from alpha_football import crecimiento
        self.escalon = max(1, min(5, int(r.get('escalon') or 1)))
        self._pon('tamano', letras(crecimiento.nombre_escalon(self.escalon), 32, PAPEL, ANCHO_CASILLA), CASILLAS[2], 647, .76, ancla='midleft')
        rotulo(3, "Confianza")
        try:
            self.confianza = max(0, min(100, int(r.get('confianza'))))
            texto = f"{self.confianza} de 100"
        except (TypeError, ValueError):                   # la directiva todavía no ha opinado
            self.confianza, texto = None, "Por ganarse"
        self._pon('confianza', letras(texto, 32, PAPEL, ANCHO_CASILLA), CASILLAS[3], 647, .86, ancla='midleft')

    def _proximo(self, p: Any, rotulo: Callable) -> None:
        from alpha_football.ui import escudos
        if not isinstance(p, dict) or not p.get('rival'):
            rotulo(1, "Próximo rival")
            self._pon('rival', letras("Se acabó la liga", 26, PAPEL, ANCHO_CASILLA), CASILLAS[1], 656, .66, ancla='midleft')
            return
        rotulo(1, f"Próximo, {'copa' if p.get('copa') else 'liga'} {'en casa' if p.get('local') else 'de visita'}")
        x = CASILLAS[1]
        self._pon('escudo rival', escudos.insignia(str(p['rival']), 56), x + 24, 658, .66, ancla='center')
        ancho = ANCHO_CASILLA - 58
        lineas = renglones(str(p['rival']), 23, ancho)
        for i, t in enumerate(lineas):
            y = 658 + (i - (len(lineas) - 1) / 2) * 25
            self._pon(f'rival{i}', letras(t, 23, PAPEL, ancho, minimo=17), x + 58, y, .7, ancla='midleft')

    @staticmethod
    def _ficha(letra: str) -> pygame.Surface:
        s = pygame.Surface((60, 72), pygame.SRCALPHA)
        pygame.draw.polygon(s, COLOR_FORMA[letra], [(8, 2), (58, 2), (52, 70), (2, 70)])
        t = letras(letra, 60, PAPEL)
        s.blit(t, t.get_rect(center=(30, 36)))
        return pygame.transform.smoothscale(s, (30, 36))


def _parpados(c, r: dict) -> None:
    """Los ojos cerrados, para ponerlos encima un instante (los ojos van como en personajes._ojos)."""
    m, piel = P._Molde(c, r['cara'], r.get('ajuste')), P.PIELES[r['piel']]
    for x, ancho, fuera in ((5, 20, -1), (50.5, 10.5, 1)):
        a, d = x + fuera * ancho, -fuera * ancho
        m.forma([(a - d * .12, 4), (a + d * .5, -17), (a + d * 1.5, -17), (a + d * 2.1, 3), (a + d * 1.5, 18), (a + d * .5, 18)], piel, 0)
        m.pincel([(a - d * .15, 6), (a + d, 13), (a + d * 2.1, 6)], 9)


# ════════════════════════════════════════════════════════════ en movimiento
class Portada:
    """La portada de una partida. Se pinta sola en el taller; `mover` siempre tiene algo que enseñar."""

    def __init__(self, partida: dict, carpeta: Optional[str] = None, ya: bool = False):
        self.partida, self.carpeta = partida, carpeta or save.CARPETA_SLOTS
        self.dibujo: Optional[Dibujo] = None
        self.entradas: dict = {}                              # cosa -> el instante en que empezó a entrar
        r = save.resumen_de(partida, self.carpeta)
        self._pintar(r, ya)
        if r is None:
            threading.Thread(target=self._sacar, daemon=True, name='resumen').start()

    def _sacar(self) -> None:
        try:
            r = save.resumen_de(self.partida, self.carpeta, calcular=True)
            if r:
                self._pintar(r, False)
        except Exception as e:                                # partida dañada: se queda con lo que se sabe
            logger.warning(f"El menú sigue sin el resumen de la partida: {e}")

    def _pintar(self, r: Optional[dict], ya: bool) -> None:
        def trabajo():
            try:
                nuevo = Dibujo(self.partida, r)
            except Exception as e:
                logger.error(f"No se pudo dibujar la portada de la partida: {e}", exc_info=True)
                if r is None or self.dibujo is not None:
                    return
                nuevo = Dibujo(self.partida, None)
            if r is not None or self.dibujo is None:
                self.dibujo = nuevo
        trabajo() if ya else vinetas.encargar(('portada', id(self), r is None), trabajo, 0)

    def empezar(self) -> None:
        """Se vuelve a mirar: los datos entran otra vez por turnos."""
        self.entradas = {}

    def mover(self, s: pygame.Surface, t: float, quieto: bool = False) -> None:
        d = self.dibujo
        if d is None:
            s.fill(EM.MODOS['continuar'][0])
            return
        t = 2.0 if quieto else t
        s.fill(d.uno)
        EM.rayos(s, *CARA, d.rayo, t * .1, 18, 40, .62)
        self._detras(s, d, t)
        if d.dt is not None:
            self._tecnico(s, d, t, quieto)
        pygame.draw.polygon(s, TINTA, [(0, 424), (W, 408), (W, H), (0, H)])
        pygame.draw.polygon(s, d.dos if d.dos != TINTA and sum(d.dos) > 90 else d.uno, [(0, 414), (W, 398), (W, 408), (0, 424)])
        for nombre, (img, x, y, cuando, (dx, dy)) in d.cosas.items():
            k = 1.0 if quieto else self._entra(nombre, t, cuando)
            if k <= 0:
                continue
            falta = (1 - k) ** 3
            img.set_alpha(round(255 * k))
            s.blit(img, (x + round(dx * falta), y + round(dy * falta)))
        self._escudo(s, d, t)
        if d.r:
            self._medidores(s, d, t, quieto)

    def _entra(self, nombre: str, t: float, cuando: float, dura: float = .4) -> float:
        """0 a 1. El turno cuenta desde que la cosa apareció en la portada."""
        return EM._01((t - self.entradas.setdefault(nombre, t) - cuando) / dura)

    def _detras(self, s, d: Dibujo, t: float) -> None:
        EM.papelitos(s, d.papel, t, 30, (120, 0, W - 120, 430))
        x, y = 716, 58                                        # la bandera ondea por columnas, cada vez más lejos del asta
        pygame.draw.line(s, TINTA, (x, y - 26), (x - 26, 430), 9)
        w, h = d.bandera.get_size()
        for col in range(0, w, 4):
            s.blit(d.bandera, (x + col, y + round(math.sin(col * .035 - t * 5) * 13 * col / w)), (col, 0, 4, h))
        for i, (gx, gy) in enumerate(((330, 430), (412, 440), (792, 436), (716, 446), (256, 446), (478, 452))):
            brinco = abs(math.sin(t * (3.1 + i * .23) + i * 1.3)) * 26
            p = d.gente[i]
            s.blit(p.img, (gx + p.dx, gy + p.dy - brinco))

    def _tecnico(self, s, d: Dibujo, t: float, quieto: bool) -> None:
        """Respira, se mece con los pies quietos y parpadea."""
        p = d.risa if d.risa is not None and (quieto or t % 6 > 3.6) else d.dt
        k = 1.0 if quieto else self._entra('tecnico', t, .05, .45)
        if k <= 0:
            return
        lado = 5 * math.sin(t * .9) + 2 * math.sin(t * 2.3)
        x, y = CARA[0] + round(300 * (1 - k) ** 3), CARA[1] + 6 + round(3 * math.sin(t * 1.7))
        px, py = round(x + p.dx), round(y + p.dy)
        EM.mecer(s, p.img, px + round(lado), py, -lado)
        v = t % 3.7
        if d.parpados is not None and not quieto and (v < .12 or .3 < v < .4):
            q = d.parpados
            corre = lado * (1 - (y + q.dy - py + q.img.get_height() / 2) / p.img.get_height())
            s.blit(q.img, (round(x + q.dx + corre), round(y + q.dy)))

    def _escudo(self, s, d: Dibujo, t: float) -> None:
        x, y = d.en_escudo
        e = d.escudo.get_rect(center=(x, y + round(4 * math.sin(t * 2.1))))
        s.blit(d.escudo, e)
        EM.brillo(s, d.luz, e.x, e.y, (t % 4.2 - .9) / .8, 34)

    def _medidores(self, s, d: Dibujo, t: float, quieto: bool) -> None:
        for i, img in enumerate(d.forma):
            k = 1.0 if quieto else self._entra(f'forma{i}', t, .56 + i * .09, .3)
            if k > 0:
                salto = 0 if quieto else 7 * max(0, math.sin(t * 2.4 - i * .5)) ** 6
                img.set_alpha(round(255 * k))
                s.blit(img, (CASILLAS[0] + i * 33, 639 - salto + 30 * (1 - k) ** 2))
        k = 1.0 if quieto else self._entra('barras', t, .85, .8)
        color = d.uno if sum(d.uno) > 200 else d.dos if sum(d.dos) > 200 else PAPEL
        x = CASILLAS[2]
        for i in range(5):                                    # un escalón por cada tamaño, y late el que tienes
            h = 8 + i * 4
            lleno = i < d.escalon and k * 5 > i
            if lleno and i == d.escalon - 1 and not quieto:
                h += round(2 + 2 * math.sin(t * 4))
            pygame.draw.polygon(s, color if lleno else (62, 62, 62), [(x + i * 32 + 3, 698 - h), (x + i * 32 + 29, 698 - h), (x + i * 32 + 26, 698), (x + i * 32, 698)])
        if d.confianza is not None:
            x, w = CASILLAS[3], ANCHO_CASILLA - 14
            pygame.draw.polygon(s, (62, 62, 62), [(x + 4, 680), (x + w + 4, 680), (x + w, 698), (x, 698)])
            v = round(w * d.confianza / 100 * EM._suave(k))
            tono = COLOR_FORMA['G' if d.confianza >= 60 else 'E' if d.confianza >= 35 else 'P']
            if v > 0:
                pygame.draw.polygon(s, tono, [(x + 4, 680), (x + v + 4, 680), (x + v, 698), (x, 698)])
            luz = (t % 2.6) / 1.1 * (w + 30) - 30
            if not quieto and 0 < luz < v - 22:
                pygame.draw.polygon(s, _tono(tono, .5), [(x + luz + 4, 680), (x + luz + 22, 680), (x + luz + 18, 698), (x + luz, 698)])


_portadas: dict = {}


def de(partida: dict, ya: bool = False) -> Portada:
    """La portada de esa partida: la misma mientras no se vuelva a guardar."""
    clave = (save.CARPETA_SLOTS, partida.get('slot'), partida.get('fecha_guardado'), partida.get('temporada'), partida.get('jornada'))
    if clave not in _portadas:
        _portadas.clear()
        _portadas[clave] = Portada(partida, ya=ya)
    return _portadas[clave]
