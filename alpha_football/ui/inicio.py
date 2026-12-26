# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantalla de inicio «Noche de estadio».
Panel negro en diagonal con el logo y las opciones, cada una con su color; a la derecha, la escena de la señalada, en
movimiento (escenas_menu.py): en «Nueva partida», doce jugadores que se turnan, y en «Continuar», la portada de tu partida
(inicio_resumen.py). Los clips de los jugadores salen de assets/inicio (los hace herramientas/exportar_inicio.py) y los
leen dos hilos: si un cuadro no está listo se ve el anterior, y si falta un clip se ve el estadio quieto. El menú nunca
espera por ellos, ni por las partidas que hay que leer enteras.

menu.py llama a `mostrar` en cada cuadro y hace lo que diga la acción elegida.
"""
from __future__ import annotations

import io
import json
import logging
import math
import random
import threading
import time
import zipfile
from functools import lru_cache
from pathlib import Path

import pygame

from alpha_football import audio, rutas, save
from alpha_football.ui import escenas_menu, inicio_resumen, intro
from alpha_football.ui.foco import mover_foco

logger = logging.getLogger(__name__)

ASSETS = rutas.raiz_juego() / 'alpha_football' / 'assets'
CARPETA = ASSETS / 'inicio'
TINTA, PAPEL, ROJO = (9, 9, 9), (255, 255, 255), (179, 0, 36)
W, H = 1280, 720

PASO = 1.5                   # lo que dura el corte entre dos jugadores
QUIETO = 1.7                 # el momento de la jugada que se ve con las animaciones apagadas
ENTRADA_CORTA = 0.45         # al volver de otra pantalla la entrada empieza aquí: solo deslizan las opciones
FIN_ENTRADA = 2.0
MARGEN_LOGO = 20             # aire alrededor del logo en sus archivos
CAMBIO = 0.34                # lo que tarda en entrar el dibujo de otra opción
ADELANTO = 8                 # cuadros que se leen por adelantado
CANTIDADES = ("No hay partidas guardadas", "Una partida guardada", "Dos partidas guardadas", "Tres partidas guardadas",
              "Cuatro partidas guardadas", "Cinco partidas guardadas")


def _entre(x: float) -> float:
    return max(0.0, min(1.0, x))


def _mezcla(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def _frena(t: float, a: float, b: float) -> float:
    return 1 - (1 - _entre((t - a) / (b - a))) ** 3


# ════════════════════════════════════════════════════════════ opciones

def opciones(partidas: list | None = None) -> list:
    """[(texto, ayuda, acción)]. Continuar solo sale si hay partidas guardadas."""
    if partidas is None:
        partidas = [p for p in save.partidas_recientes(rapido=True) if not p.get('pendiente')]
    lista = [("Nueva partida", "Elige club y arranca tu carrera", 'nueva'),
             ("Cargar partida", CANTIDADES[min(len(partidas), 5)], 'cargar'),
             ("Amistoso", "Un partido suelto, sin consecuencias", 'amistoso'),
             ("Copa Alpha", "Crea tu propio torneo personalizado", 'torneo'),
             ("Retos", "Situaciones imposibles, o casi", 'retos'),
             ("Modo edición", "Clubes, jugadores, copas y colores", 'editor'),
             ("Opciones", "Sonido, pantalla y controles", 'opciones'),
             ("Salir", "Cerrar el juego", 'salir')]
    if partidas:
        p = partidas[0]
        lista.insert(0, ("Continuar", f"{p.get('equipo_nombre', '—')}, temporada {p.get('temporada', 1)}, "
                                      f"jornada {p.get('jornada', 1)}", 'continuar'))
    return lista


def rect_opcion(i: int) -> pygame.Rect:
    return pygame.Rect(0, 236 + i * 48, 553, 46)


def botones(partidas: list | None = None) -> list:
    """Las opciones como (texto, rect, acción), en orden de foco."""
    return [(texto, rect_opcion(i), accion) for i, (texto, _a, accion) in enumerate(opciones(partidas))]


# ════════════════════════════════════════════════════════════ clips

class Clips:
    """Lee los cuadros en segundo plano. `pedir` dice cuáles hacen falta, del más al menos urgente."""

    def __init__(self, carpeta: Path):
        self.carpeta = carpeta
        self.fps, self.x, self.vaiven, self.paso, self.lista = 30, 470, 26, 0.5, []
        try:
            d = json.loads((carpeta / 'datos.json').read_text(encoding='utf-8'))
            self.fps, self.x, self.vaiven, self.paso = d['fps'], d['x'], d['vaiven'], d['paso']
            self.lista = d['clips']
        except Exception as e:
            logger.warning(f"El menú sale sin jugadores: {e}")
        self._zips: dict = {}
        self._candado = threading.Condition()
        self._pedidos: list = []
        self._listos: dict = {}        # (clip, cuadro) -> Surface, o None si no se pudo leer
        self._leyendo: set = set()
        self._hilos: list = []
        self._avisados: set = set()
        try:
            self.estadio = self._imagen('estadio.zip', self._camara(0))
        except Exception as e:
            logger.warning(f"El menú sale sin el estadio: {e}")
            self.estadio = pygame.Surface((W - self.x, H))
            self.estadio.fill(TINTA)

    def _camara(self, t: float) -> int:
        """Qué imagen del estadio toca: la cámara se mece despacio."""
        return round((self.vaiven + math.sin(t * 0.5) * self.vaiven) / self.paso)

    def _imagen(self, archivo: str, n: int) -> pygame.Surface:
        z = self._zips.get(archivo)
        if z is None:
            z = self._zips[archivo] = zipfile.ZipFile(self.carpeta / archivo)
        return pygame.image.load(io.BytesIO(z.read(f'{n:04d}.webp')), 'cuadro.webp')

    def _componer(self, i: int, n: int) -> pygame.Surface:
        clip = self.lista[i]
        jugador = self._imagen(clip['archivo'], n % clip['cuadros'] if clip['ciclo'] else min(n, clip['cuadros'] - 1))
        if clip['completo']:
            return jugador
        fondo = self._imagen('estadio.zip', self._camara(n / self.fps))
        fondo.blit(jugador, (0, 0))
        return fondo

    def _trabajar(self) -> None:
        while True:
            with self._candado:
                while not (clave := next((c for c in self._pedidos
                                          if c not in self._listos and c not in self._leyendo), None)):
                    self._candado.wait()
                self._leyendo.add(clave)
            try:
                cuadro = self._componer(*clave)
            except Exception as e:
                cuadro = None
                if clave[0] not in self._avisados:
                    self._avisados.add(clave[0])
                    logger.warning(f"La jugada {clave[0]} no se puede leer, se ve el estadio: {e}")
            with self._candado:
                self._leyendo.discard(clave)
                if clave in self._pedidos:
                    self._listos[clave] = cuadro

    def pedir(self, claves: list) -> None:
        with self._candado:
            self._pedidos = claves
            self._listos = {c: s for c, s in self._listos.items() if c in claves}
            self._candado.notify_all()
        if claves and not self._hilos:
            self._hilos = [threading.Thread(target=self._trabajar, daemon=True) for _ in range(2)]
            for hilo in self._hilos:
                hilo.start()

    def dame(self, i: int, n: int, visto: pygame.Surface | None = None) -> pygame.Surface:
        """El cuadro si está listo; si aún no, el último visto; si no se puede leer, el estadio quieto."""
        with self._candado:
            cuadro = self._listos.get((i, n), visto)
        return cuadro or self.estadio


class Turnos:
    """Qué jugador se ve en cada momento. Ninguno se repite hasta que salen todos."""

    def __init__(self, clips: Clips):
        self.clips, self.cola, self.vistos = clips, [], {}
        self.turno = self.antes = self.proximo = None
        self.desde = 0.0
        self.proximo = self._sacar()
        self.empezar()

    def _sacar(self) -> int | None:
        if not self.cola:
            self.cola = random.sample(range(len(self.clips.lista)), len(self.clips.lista))
            if len(self.cola) > 1 and self.cola[-1] == self.turno:
                self.cola[0], self.cola[-1] = self.cola[-1], self.cola[0]
        return self.cola.pop() if self.cola else None

    def _pasar(self) -> None:
        self.turno = self.proximo
        self.proximo = self._sacar()

    def empezar(self) -> None:
        """Entra un jugador nuevo sin corte: el menú se acaba de abrir."""
        self._pasar()
        self.antes, self.desde, self.vistos = None, 0.0, {}

    def _dura(self, i: int) -> float:
        return self.clips.lista[i]['dura']

    def _cuadro(self, i: int, t: float) -> pygame.Surface:
        self.vistos[i] = self.clips.dame(i, int(t * self.clips.fps), self.vistos.get(i))
        return self.vistos[i]

    def adelantar(self, t: float) -> None:
        """Nadie los ve: solo quedan listos los cuadros con los que vuelven."""
        if self.turno is not None:
            n = int(max(0.0, t - self.desde - (PASO * 0.45 if self.antes is not None else 0)) * self.clips.fps)
            self.clips.pedir([(self.turno, n + q) for q in range(ADELANTO)])

    def pintar(self, screen: pygame.Surface, t: float, quieto: bool) -> None:
        clips, espera = self.clips, PASO * 0.45
        if self.turno is None:
            screen.blit(clips.estadio, (clips.x, 0))
            return
        u = t - self.desde
        if not quieto and u >= self._dura(self.turno) + (espera if self.antes is not None else 0):
            self.vistos = {self.turno: self.vistos.get(self.turno)}
            self.antes, self.desde, u = self.turno, t, 0.0
            self._pasar()
        if quieto:
            self.antes, u = None, QUIETO
        corta = self.antes is not None and u < PASO
        k = _entre(u / PASO)
        entra = max(0.0, u - espera) if self.antes is not None else u
        sale = self._dura(self.antes) + u * 0.6 * (1 - k * 0.5) if corta else 0.0      # se sigue moviendo, y frena

        n = int(entra * clips.fps)
        pedidos = [(self.turno, n)]
        if corta:
            pedidos += [(self.antes, int(sale * clips.fps) + q) for q in range(3)]
        if not quieto:
            pedidos += [(self.turno, n + q) for q in range(1, ADELANTO)]
            if self._dura(self.turno) - entra < 1 and self.proximo is not None:
                pedidos += [(self.proximo, q) for q in range(3)]
        clips.pedir(pedidos)

        if not corta:
            screen.blit(self._cuadro(self.turno, entra), (clips.x, 0))
            return
        x = _mezcla(1500, 400, intro.suave(k))
        screen.blit(self._cuadro(self.antes, sale), (clips.x, 0))
        _pegar_en_diagonal(screen, self._cuadro(self.turno, entra), (clips.x, 0), x, 170)
        _poligono(screen, [(x - 46, 0), (x, 0), (x - 170, H), (x - 216, H)], clips.lista[self.turno]['color'])
        _poligono(screen, [(x - 58, 0), (x - 46, 0), (x - 216, H), (x - 228, H)], PAPEL)


_turnos: Turnos | None = None       # vive entre visitas al menú, para no repetir jugadores


# ════════════════════════════════════════════════════════════ dibujo

def _poligono(screen: pygame.Surface, puntos: list, color) -> None:
    pygame.draw.polygon(screen, color, puntos)
    pygame.draw.aalines(screen, color, True, puntos)


def _pegar_en_diagonal(screen: pygame.Surface, imagen: pygame.Surface, pos: tuple, x: float, caida: float) -> None:
    """Pega solo lo que queda a la derecha de la línea que va de (x, 0) a (x - caida, H)."""
    x0, y0 = int(pos[0]), int(pos[1])
    ancho, alto, tramo = *imagen.get_size(), 4
    for y in range(0, alto, tramo):
        salto = max(0, int(x - caida * (y0 + y) / H) - x0)
        if salto < ancho:
            screen.blit(imagen, (x0 + salto, y0 + y), (salto, y, ancho - salto, tramo))


@lru_cache(maxsize=8)
def _fuente(archivo: str, tam: int) -> pygame.font.Font:
    try:
        return pygame.font.Font(str(ASSETS / 'fuentes' / archivo), tam)
    except Exception as e:
        logger.warning(f"Falta la fuente {archivo}: {e}")
        return pygame.font.Font(None, tam)


@lru_cache(maxsize=160)
def _letras(texto: str, archivo: str, tam: int, color: tuple = PAPEL) -> pygame.Surface:
    return _fuente(archivo, tam).render(texto, True, color)


def _texto(screen: pygame.Surface, texto: str, x: float, base: float, tam: int, archivo: str = 'Teko-Bold.ttf',
           color: tuple = PAPEL) -> None:
    """`base` es la línea donde se apoyan las letras."""
    screen.blit(_letras(texto, archivo, tam, color), (round(x), round(base - _fuente(archivo, tam).get_ascent())))


@lru_cache(maxsize=4)
def _logo(nombre: str) -> pygame.Surface | None:
    try:
        return pygame.image.load(str(CARPETA / nombre)).convert_alpha()
    except Exception as e:
        logger.warning(f"Falta el logo del menú ({nombre}): {e}")
        return None


def _logo_en_camino(t: float, nombre: str) -> tuple:
    """El logo va del centro, como termina la intro, a su sitio en el menú. Devuelve (imagen, esquina)."""
    k = intro.suave(t / 0.75)
    x, y, escala = _mezcla(180, 64, k), _mezcla(236, 62, k), _mezcla(1, 0.44, k)
    if k >= 1:
        return _logo('logo_menu.png'), (x - MARGEN_LOGO, y - MARGEN_LOGO)
    imagen = _logo(nombre)
    if imagen is not None and escala < 1:
        imagen = pygame.transform.smoothscale_by(imagen, escala)
    return imagen, (x - MARGEN_LOGO * escala, y - MARGEN_LOGO * escala)


def _pintar_panel(screen: pygame.Surface, estado: dict, vista: dict) -> None:
    t, foco = vista['t'], vista['foco']
    _poligono(screen, [(0, 0), (640, 0), (470, H), (0, H)], TINTA)
    _poligono(screen, [(646, 0), (663, 0), (493, H), (476, H)], color_modo(vista['opciones'][estado['menu_foco']][2])[0])
    for i, (texto, _ayuda, accion) in enumerate(vista['opciones']):
        dx = -560 * (1 - _frena(t, 0.45 + i * 0.05, 0.8 + i * 0.05))
        elegida, y = _entre(1 - abs(foco - i)), rect_opcion(i).y
        fondo, letra = color_modo(accion)
        if elegida > 0.01:                                 # la elegida se sale de la fila: más alta, más ancha y de su color
            x, ancho, sobra = dx - 30, 30 + (536 - i * 11) * elegida, 6 * elegida
            _poligono(screen, [(x + 13, y - sobra), (x + ancho + 13, y - sobra), (x + ancho, y + 45 + sobra), (x, y + 45 + sobra)], fondo)
        tam = 32 + 4 * round(5 * elegida)
        _texto(screen, texto, 72 + dx - elegida * 8, y + 23 + tam * .37, tam, color=letra if elegida > 0.5 else (176, 176, 176))
    if t > 0.6:
        _texto(screen, vista['opciones'][estado['menu_foco']][1], 72, 700, 20, 'ArchivoNarrow-Bold.ttf')
        if estado.get('menu_error'):
            ancho = _letras(estado['menu_error'], 'ArchivoNarrow-Bold.ttf', 20).get_width()
            _poligono(screen, [(0, 200), (85 + ancho + 13, 200), (85 + ancho, 236), (0, 236)], ROJO)
            _texto(screen, estado['menu_error'], 72, 225, 20, 'ArchivoNarrow-Bold.ttf')
        elif estado.get('aviso_version'):
            _texto(screen, str(estado['aviso_version'])[:60], 72, 225, 20, 'ArchivoNarrow-Bold.ttf')


def color_modo(accion: str) -> tuple:
    """(color de la franja, color de su letra) de una opción."""
    return escenas_menu.MODOS.get(accion, escenas_menu.MODOS['continuar'])[:2]


def _mover(destino: pygame.Surface, vista: dict, modo: str) -> None:
    """El cuadro de ahora de una escena (todas menos la de los jugadores), llenando `destino`."""
    t = vista['relojes'].get(modo, 0.0)
    if modo == 'continuar':
        vista['portada'].mover(destino, t, vista['quieto'])
    else:
        escenas_menu.mover(destino, modo, t, vista['quieto'])


def _pintar_lado(screen: pygame.Surface, vista: dict, accion: str, dt: float) -> None:
    """A la derecha, la escena de la opción señalada. Las capas de las demás se van pintando en otro hilo."""
    x0, quieto = _turnos.clips.x, vista['quieto']
    if vista['modo'] is None:
        vista['modo'] = accion
        escenas_menu.alistar(accion, ya=True)
    if accion != vista['modo'] and vista['cambio'] is None:
        escenas_menu.alistar(accion, 0, ya=quieto)
        if escenas_menu.modo_listo(accion):
            vista['cambio'] = None if quieto else [vista['modo'], 0.0]
            vista['modo'] = accion
            vista['relojes'][accion] = 0.0
            if accion == 'continuar':
                vista['portada'].empezar()
    cambio, modo = vista['cambio'], vista['modo']
    for m in {modo, cambio[0] if cambio else modo}:
        vista['relojes'][m] = vista['relojes'].get(m, 0.0) + dt

    lado = screen.subsurface((x0, 0, W - x0, H))
    if cambio is None:
        if modo == 'nueva':
            _turnos.pintar(screen, vista['jugada'], quieto)
        else:
            _mover(lado, vista, modo)
    else:                                                  # la escena nueva entra en diagonal, con su color por delante
        cambio[1] += dt
        k = intro.suave(cambio[1] / CAMBIO)
        entran_jugadores = modo == 'nueva'                 # se pintan directo en la pantalla: es la otra la que se va
        if 'nueva' in (modo, cambio[0]):
            _turnos.pintar(screen, vista['jugada'], quieto)
        else:
            _mover(lado, vista, cambio[0])
        otra = vista['lienzo']
        _mover(otra, vista, cambio[0] if entran_jugadores else modo)
        x = _mezcla(460, 1500, k) if entran_jugadores else _mezcla(1500, 460, k)
        _pegar_en_diagonal(screen, otra, (x0, 0), x, 170)
        _poligono(screen, [(x - 60, 0), (x, 0), (x - 170, H), (x - 230, H)], color_modo(modo)[0])
        if cambio[1] >= CAMBIO:
            vista['cambio'] = None
    if quieto or vista['cambio'] is not None:
        if modo != 'nueva':
            _turnos.clips.pedir([])
        return
    if modo != 'nueva':
        _turnos.adelantar(vista['jugada'])
    if vista['t'] > FIN_ENTRADA:                           # las demás escenas, una a una y sin prisa
        falta = next((m for _t, _a, m in vista['opciones'] if not escenas_menu.modo_listo(m)), None)
        if falta:
            escenas_menu.alistar(falta, 5)


def _pintar_corte(screen: pygame.Surface, t: float) -> None:
    """Corte de tinta que destapa el menú desde el blanco con el que termina la intro."""
    x = _mezcla(-260, 1560, intro.suave(t / 0.42))
    pygame.draw.polygon(screen, PAPEL, [(x, 0), (1800, 0), (1800, H), (x - 220, H)])
    logo, esquina = _logo_en_camino(t, 'logo_tinta.png')
    if logo is not None:
        _pegar_en_diagonal(screen, logo, esquina, x, 220)
    _poligono(screen, [(x, 0), (x + 70, 0), (x - 150, H), (x - 220, H)], TINTA)


# ════════════════════════════════════════════════════════════ pantalla

def _leer_pendientes(vista: dict) -> None:
    """Las partidas muy viejas o dañadas hay que leerlas enteras para saber qué son: eso va en otro hilo."""
    def leer():
        try:
            vista['leidas'] = save.partidas_recientes()
        except Exception as e:
            logger.error(f"No se pudieron leer las partidas guardadas: {e}", exc_info=True)
    threading.Thread(target=leer, daemon=True, name='partidas').start()


def _poner_partidas(estado: dict, vista: dict, partidas: list) -> None:
    """Las opciones con esas partidas. La señalada sigue siendo la misma, salvo que sea la primera: ahí manda Continuar."""
    foco = int(estado.get('menu_foco', 0) or 0)
    antes = vista['opciones'][foco][2] if vista['opciones'] and foco else None
    vista['opciones'] = opciones(partidas)
    vista['portada'] = inicio_resumen.de(partidas[0], ya=vista['quieto']) if partidas else None
    if antes:
        estado['menu_foco'] = next((i for i, o in enumerate(vista['opciones']) if o[2] == antes), 0)
        vista['foco'] = float(estado['menu_foco'])


def _abrir(estado: dict) -> dict:
    """Lo de esta visita al menú: opciones, y si la entrada es la larga (tras la intro) o la corta."""
    global _turnos
    if _turnos is None or _turnos.clips.carpeta != CARPETA:
        _turnos = Turnos(Clips(CARPETA))
    else:
        _turnos.empezar()
    quieto = not estado.get('animaciones', audio.cargar_preferencias().get('animaciones', True))
    larga = intro.pendiente()
    vista = {'opciones': [], 'quieto': quieto, 'antes': None,
             't': FIN_ENTRADA if quieto else 0.0 if larga else ENTRADA_CORTA, 'corta': not larga,
             'jugada': 0.0, 'modo': None, 'cambio': None, 'foco': float(estado.get('menu_foco', 0) or 0),
             'relojes': {}, 'lienzo': pygame.Surface((W - _turnos.clips.x, H)), 'portada': None}
    partidas = save.partidas_recientes(rapido=True)
    _poner_partidas(estado, vista, [p for p in partidas if not p.get('pendiente')])
    if vista['portada']:
        vista['portada'].empezar()
    if any(p.get('pendiente') for p in partidas):
        _leer_pendientes(vista)
    return vista


def mostrar(screen: pygame.Surface, estado: dict, teclas: list, mouse: tuple, clic: tuple | None,
            reloj=time.monotonic) -> str | None:
    """Atiende las teclas y el mouse, dibuja la pantalla y devuelve la acción elegida, si hay."""
    vista = estado.get('_inicio')
    if vista is None:
        vista = estado['_inicio'] = _abrir(estado)
    ahora = reloj()
    dt = 0.0 if vista['antes'] is None else min(0.05, ahora - vista['antes'])
    vista['antes'] = ahora
    if not intro.tapando():            # la intro se desvanece sobre el primer cuadro del menú, que la espera
        vista['t'] += dt
        if vista['modo'] in (None, 'nueva') or vista['cambio']:
            vista['jugada'] += dt

    if vista.get('leidas') is not None:
        _poner_partidas(estado, vista, vista.pop('leidas'))
    lista = vista['opciones']
    n = len(lista)
    foco, enter, esc = mover_foco(estado, 'menu_foco', n, teclas)
    if esc:
        foco = n - 1                   # Esc no cierra el juego: deja lista la opción Salir
    senalada = next((i for i in range(n) if rect_opcion(i).collidepoint(mouse)), None)
    if senalada is not None and estado.get('_menu_mouse_prev') != mouse:
        foco = senalada
    estado['_menu_mouse_prev'] = mouse
    accion = lista[foco][2] if enter else None
    if any(ev.key == pygame.K_o for ev in teclas):            # Start del control
        accion = 'opciones'
    if clic:
        pulsada = next((i for i in range(n) if rect_opcion(i).collidepoint(clic)), None)
        if pulsada is not None:
            foco, accion = pulsada, lista[pulsada][2]
    estado['menu_foco'] = foco

    falta = foco - vista['foco']
    vista['foco'] = float(foco) if vista['quieto'] or abs(falta) < 0.002 else \
        vista['foco'] + falta * (1 - math.exp(-dt * 16))

    screen.fill(TINTA)
    _pintar_lado(screen, vista, lista[foco][2], dt)
    _pintar_panel(screen, estado, vista)
    logo, esquina = _logo_en_camino(FIN_ENTRADA if vista['corta'] else vista['t'], 'logo_blanco.png')
    if logo is not None:
        screen.blit(logo, esquina)
    if vista['t'] < 0.42:
        _pintar_corte(screen, vista['t'])

    if accion and accion != 'salir':
        cerrar(estado)
    return accion


def cerrar(estado: dict) -> None:
    """Se sale del menú: al volver se arma de nuevo, y mientras tanto no se lee nada."""
    estado.pop('_inicio', None)
    if _turnos is not None:
        _turnos.clips.pedir([])
