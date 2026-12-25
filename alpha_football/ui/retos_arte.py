# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — El arte de los Retos: el color de cada uno, sus medallas de metal, la página de manga que cuenta la
situación, los iconos de las reglas y la tira que recuerda qué falta mientras se juega. La lógica está en retos.py.
"""
from __future__ import annotations

import logging
import math
from typing import Callable

import pygame

from alpha_football import retos as R
from alpha_football.ui import dos_tintas as D, laminas as L, manga as M

logger = logging.getLogger(__name__)

ORDEN = list(R.RETOS)
COLOR = {'colista': (232, 104, 28), 'remontada': (112, 58, 190), 'minuto60': (28, 84, 196), 'nueve': (0, 134, 142),
         'sin_energia': (134, 164, 0), 'juveniles': (232, 84, 150), 'nacionalidad': (52, 150, 222), 'gigantes': (226, 134, 0),
         'cerrojo': (184, 70, 40), 'clasico': (196, 24, 100), 'penales': (22, 146, 66), 'relampago': (244, 190, 0),
         'mercado': (0, 156, 116), 'diario': (214, 0, 44)}
# La segunda y la tercera viñeta de cada reto: (escena, ¿la protagoniza el rival?)
VINETAS = {
    'colista': (('silla_caliente', False), ('dt_tunel', False)),
    'remontada': (('camisetas_colgadas', True), ('bufandas', False)),
    'minuto60': (('barrio_en_fiesta', True), ('solo_en_la_banca', False)),
    'nueve': (('parte_medico', False), ('grito', False)),
    'sin_energia': (('se_va_solo', False), ('camilla', False)),
    'juveniles': (('gigante', True), ('con_su_idolo', False)),
    'nacionalidad': (('salen_del_tunel', False), ('en_llamas', False)),
    'gigantes': (('sombra_grande', False), ('sube_escalera', False)),
    'cerrojo': (('candado', False), ('la_saca_del_angulo', False)),
    'clasico': (('estatua', False), ('dt_bajo_la_lluvia', False)),
    'penales': (('guantes', False), ('diana', False)),
    'relampago': (('lluvia_heroica', False), ('la_tabla', True)),
    'mercado': (('balanza', False), ('lupa', False)),
    'diario': (('choque_de_escudos', False), ('afiche_pegado', False)),
}
REMATE = {'gigantes': "Ahí está la gracia.", 'clasico': "Si pierdes, nadie te conoce.", 'penales': "El quinto ni parpadea."}

_HECHAS: dict = {}          # las piezas grandes: aparte de M.capa, que se vacía cuando se llena


def guardada(clave: tuple, crear: Callable) -> pygame.Surface:
    s = _HECHAS.get(clave)
    if s is None:
        if len(_HECHAS) > 160:
            _HECHAS.clear()
        s = _HECHAS[clave] = crear()
    return s


def escena(nombre: str, datos: dict, tam: tuple, rid: str, luz: float = .3) -> pygame.Surface:
    """Una lámina con el color del reto (guardada)."""
    def crear():
        try:
            with D.con_piel():
                s = L.dibujar(nombre, datos, *tam, ORDEN.index(rid))
            return D.duotono(s, COLOR[rid], luz)
        except Exception as e:
            logger.error(f"retos: no se pudo pintar {nombre}: {e}", exc_info=True)
            s = pygame.Surface(tam)
            s.fill(COLOR[rid])
            return s
    quienes = tuple(x['nombre'] for x in datos['clubes'])
    return guardada(('escena', nombre, rid, tam, quienes, bool(datos.get('jugadores'))), crear)


def relatos(t: dict) -> list:
    """La historia del reto en tres cartelas."""
    rid = t['reto']
    partes = [x.strip() + "." for x in R.RETOS[rid]['historia'].replace("Ida: 0-3.", "Ida, 0-3.").rstrip('.').split('. ')]
    if len(partes) < 3:
        partes.append(REMATE.get(rid) or ". ".join(t.get('regla_dia', [])) + ".")
    return partes[:2] + [" ".join(partes[2:])]


# ════════════════════════════════════════════════════════════ medallas

NUMERO = {'bronce': "3", 'plata': "2", 'oro': "1"}


def medalla(metal: str, radio: int, ganada: bool, cinta=M.ROJO, fondo_oscuro: bool = False) -> pygame.Surface:
    """Medalla de metal con la cinta del color del reto; sin ganar, el hueco punteado."""
    def crear():
        k = 3
        w, h, q = radio * 2 + 8, int(radio * 3.3) + 8, radio * k
        s = pygame.Surface((w * k, h * k), pygame.SRCALPHA)
        cx, cy = w * k // 2, h * k - q - 4 * k
        if not ganada:
            tono = (150, 150, 158) if fondo_oscuro else M.APAGADO
            for i in range(18):
                a = math.radians(i * 20)
                pygame.draw.arc(s, tono, (cx - q, cy - q, q * 2, q * 2), a, a + math.radians(11), 2 * k)
        else:
            for lado, color in ((-1, D.oscuro(cinta, .3)), (1, tuple(cinta))):
                pts = [(cx + lado * q * .95, k), (cx + lado * q * .3, k), (cx - lado * q * .15, cy - q * .5), (cx + lado * q * .5, cy - q * .7)]
                pygame.draw.polygon(s, color, pts)
                pygame.draw.polygon(s, M.TINTA, pts, k + 1)
            base = D.METAL[metal]
            pygame.draw.circle(s, M.TINTA, (cx, cy), q)
            pygame.draw.circle(s, base, (cx, cy), q - 2 * k)
            pygame.draw.circle(s, D.claro(base, .55), (cx, cy), q - 2 * k, max(k, q // 9))
            pygame.draw.circle(s, D.oscuro(base, .35), (cx, cy), int(q * .72), max(2, q // 18))
            pygame.draw.arc(s, M.PAPEL, (cx - q * .84, cy - q * .84, q * 1.68, q * 1.68), math.radians(100), math.radians(160), max(3, q // 8))
        s = pygame.transform.smoothscale(s, (w, h))
        color = M.TINTA if ganada else (150, 150, 158) if fondo_oscuro else M.APAGADO
        M.texto(s, NUMERO[metal], (w // 2, h - radio - 3), max(14, int(radio * 1.2)), 'titulo', color, 'center')
        return s
    return M.capa(('medalla color', metal, radio, ganada, tuple(cinta), fondo_oscuro), crear)


def poner_medalla(screen, metal: str, disco: tuple, radio: int, ganada: bool, cinta=M.ROJO, fondo_oscuro: bool = False) -> None:
    """La medalla con el centro del disco en `disco`."""
    s = medalla(metal, radio, ganada, cinta, fondo_oscuro)
    screen.blit(s, (int(disco[0]) - s.get_width() // 2, int(disco[1]) + radio + 4 - s.get_height()))


# ════════════════════════════════════════════════════════════ dificultad e iconos

def dificultad(screen, x: int, y: int, n: int, radio: int = 9, color=M.PAPEL) -> None:
    """La dificultad se cuenta en balones."""
    def crear(lleno):
        def f():
            k, q = 4, radio * 4
            s = pygame.Surface((q * 2 + k, q * 2 + k), pygame.SRCALPHA)
            c = s.get_width() / 2
            pygame.draw.circle(s, (*color, 255 if lleno else 110), (c, c), q, 0 if lleno else k * 2)
            if lleno:
                otro = M.TINTA if color != M.TINTA else M.PAPEL
                pygame.draw.polygon(s, otro, [(c + math.cos(math.radians(a)) * q * .42, c + math.sin(math.radians(a)) * q * .42) for a in range(-90, 270, 72)])
                for a in range(-90, 270, 72):
                    u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
                    pygame.draw.line(s, otro, (c + u * q * .42, c + v * q * .42), (c + u * q * .95, c + v * q * .95), k)
            return pygame.transform.smoothscale(s, (radio * 2 + 1, radio * 2 + 1))
        return M.capa(('balon dificultad', radio, tuple(color), lleno), f)
    for i in range(5):
        s = crear(i < n)
        screen.blit(s, s.get_rect(center=(x + radio + i * (radio * 2 + 5), y)))


_ICONOS = (('reloj', ("minuto", "fecha de hoy")), ('penal', ("penales", "portero es", "tandas")), ('pila', ("energía", "cansancio", "pila", "cambios importan")),
           ('dinero', ("millones",)), ('estadio', ("cancha", "visitante", "en casa")), ('fuera', ("figura", "disponibles", "diez", "te saca", "si caes")),
           ('camiseta', ("plantel", "porteros", "portero,")), ('dado', ("azar",)), ('cuenta', ("puntos", "cuenta", "global", "ida quedó", "suman")))


def icono_de(regla: str) -> str:
    r = regla.lower()
    return next((c for c, palabras in _ICONOS if any(p in r for p in palabras)), 'balon')


def icono(screen, cual: str, centro: tuple, lado: int, color) -> None:
    """El dibujito de una regla, en papel sobre un círculo del color del reto."""
    def crear():
        k = 4
        n = lado * k
        s = pygame.Surface((n, n), pygame.SRCALPHA)
        P, T = D.sobre(color), tuple(color)
        u = n / 100
        pygame.draw.circle(s, M.TINTA, (n // 2, n // 2), n // 2)
        pygame.draw.circle(s, T, (n // 2, n // 2), round(n / 2 - 5 * u))

        def poli(*pts, c=P):
            pygame.draw.polygon(s, c, [(x * u, y * u) for x, y in pts])

        def linea(a, b, g=8, c=P):
            pygame.draw.line(s, c, (a[0] * u, a[1] * u), (b[0] * u, b[1] * u), round(g * u))

        def circ(x, y, r, g=0, c=P):
            pygame.draw.circle(s, c, (x * u, y * u), r * u, round(g * u))
        if cual == 'reloj':
            circ(50, 50, 30, 8); linea((50, 50), (50, 30), 7); linea((50, 50), (65, 56), 7)
        elif cual == 'penal':
            for a, b in (((22, 72), (22, 28)), ((18, 28), (82, 28)), ((78, 28), (78, 72))):
                linea(a, b)
            circ(50, 62, 12)
        elif cual == 'pila':
            poli((22, 36), (72, 36), (72, 64), (22, 64)); poli((72, 44), (80, 44), (80, 56), (72, 56)); poli((40, 42), (66, 42), (66, 58), (40, 58), c=T)
        elif cual == 'dinero':
            circ(50, 50, 30); circ(50, 50, 24, 4, T); linea((50, 34), (50, 66), 7, T); linea((41, 42), (59, 42), 6, T); linea((41, 58), (59, 58), 6, T)
        elif cual == 'estadio':
            poli((18, 32), (82, 32), (82, 68), (18, 68)); linea((50, 32), (50, 68), 5, T); circ(50, 50, 9, 4, T)
        elif cual == 'fuera':
            linea((30, 30), (70, 70), 13); linea((70, 30), (30, 70), 13)
        elif cual == 'camiseta':
            poli((36, 24), (64, 24), (84, 38), (74, 52), (66, 47), (66, 78), (34, 78), (34, 47), (26, 52), (16, 38))
        elif cual == 'dado':
            poli((26, 26), (74, 26), (74, 74), (26, 74))
            for x, y in ((38, 38), (62, 62), (50, 50), (62, 38), (38, 62)):
                circ(x, y, 5, c=T)
        elif cual == 'cuenta':
            for i, h in enumerate((22, 34, 48)):
                poli((24 + i * 19, 74), (38 + i * 19, 74), (38 + i * 19, 74 - h), (24 + i * 19, 74 - h))
        else:
            circ(50, 50, 30); poli(*[(50 + 13 * math.cos(math.radians(a)), 50 + 13 * math.sin(math.radians(a))) for a in range(-90, 270, 72)], c=T)
        return pygame.transform.smoothscale(s, (lado, lado))
    im = M.capa(('icono reto', cual, lado, tuple(color)), crear)
    screen.blit(im, im.get_rect(center=(int(centro[0]), int(centro[1]))))


# ════════════════════════════════════════════════════════════ la página de manga

def cartela(screen, r, t: str, px: int = 18, maximo: int = 3, abajo: bool = True, color=None) -> pygame.Rect:
    """Una caja de narrador pegada al borde de `r` (abajo o arriba), del alto que pida el texto."""
    r = pygame.Rect(r)
    lineas, px = M.lineas_que_caben(t, r.width - 24, px, 'negrita', maximo, 14)
    alto = len(lineas) * (px + 4) + 14
    caja = pygame.Rect(r.x, r.bottom - alto if abajo else r.y, max(M.fuente(px, 'negrita').size(x)[0] for x in lineas) + 24, alto)
    pygame.draw.rect(screen, color or M.PAPEL, caja)
    pygame.draw.rect(screen, M.TINTA, caja, 3)
    for i, x in enumerate(lineas):
        M.texto(screen, x, (caja.x + 12, caja.y + 8 + i * (px + 4)), px, 'negrita', D.sobre(color) if color else M.TINTA)
    return caja


def vineta(screen, pts: list, s: pygame.Surface, clave: tuple) -> pygame.Rect:
    """La escena `s` recortada con la forma `pts` (en la pantalla)."""
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    im = guardada(('viñeta', clave, tuple(pts)), lambda: D.recortada(s, [(x - x0, y - y0) for x, y in pts], 5))
    screen.blit(im, (x0, y0))
    return pygame.Rect(x0, y0, *s.get_size())


# ════════════════════════════════════════════════════════════ mientras se juega

def _estado_medallas(info: dict, vivo: tuple) -> list:
    clave = (vivo, info['ref'])
    if info.get('avance_de') != clave:
        info.update(avance_de=clave, avance=R.avance(info['t'], vivo))
    return info['avance']


def tira_medallas(screen, r, avance: list, rid: str) -> None:
    """Las tres medallas en una tira de tinta: la que ya va, con visto; la otra, con lo que le falta."""
    r = pygame.Rect(r)
    pygame.draw.rect(screen, M.TINTA, r)
    pygame.draw.rect(screen, COLOR[rid], (r.x, r.y, 6, r.height))
    ancho = (r.width - 10) // 3
    for k, (metal, x) in enumerate(zip(R.METALES, avance)):
        cx = r.x + 24 + k * ancho
        pygame.draw.circle(screen, D.METAL[metal] if x['va'] else (70, 70, 74), (cx, r.centery), 10)
        pygame.draw.circle(screen, M.PAPEL if x['va'] else M.APAGADO, (cx, r.centery), 10, 2)
        M.texto(screen, NUMERO[metal], (cx, r.centery + 1), 14, 'titulo', M.TINTA if x['va'] else M.GRIS_CLARO, 'center')
        texto = "Ahora es tuya" if x['va'] else x['falta']
        M.texto(screen, texto, (cx + 16, r.centery), 16, 'negrita',
                D.claro(D.METAL[metal], .45) if x['va'] else M.PAPEL if x['posible'] else M.APAGADO, 'midleft', ancho - 34, 14)


def en_vivo(screen, estado: dict) -> None:
    """Sobre la jugada del partido: qué falta para cada medalla con el marcador de ahora."""
    info = estado.get('reto_partido')
    if not info:
        return
    try:
        gl, gv = int(estado.get('sim_goles_l', 0)), int(estado.get('sim_goles_v', 0))
        t = info['t']
        if R.TL.jugado(R.partido(t, info['ref'])):
            return
        vivo = (gl, gv) if R.partido(t, info['ref'])['l'] == t['mio'] else (gv, gl)
        from alpha_football.ui import partido_visual as PV
        e = PV.R_ESCENA
        tira_medallas(screen, (e.x - 40, e.bottom - 30, e.width + 40, 30), _estado_medallas(info, vivo), t['reto'])
    except Exception as e:
        logger.error(f"retos: sin tira de medallas: {e}")
