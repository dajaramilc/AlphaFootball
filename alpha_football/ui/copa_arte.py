# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — El arte de la Copa Alpha: carteles de torneo, tarjetas de plantilla, la vista previa que se arma en vivo
mientras se crea y la celebración del campeón. Los colores salen de torneo_libre.color_de; las pantallas, de
torneo_libre_screen.py.
"""
from __future__ import annotations

import logging
import math
from types import SimpleNamespace
from typing import Optional

import pygame

from alpha_football import identidad, torneo_libre as TL
from alpha_football.ui import dos_tintas as D, laminas as L, manga as M

logger = logging.getLogger(__name__)

ORO = D.METAL['oro']
_LAMINAS: dict = {}


def club_de(nombre: str, club=None):
    """El Equipo, o lo justo para pintar el escudo de uno que ya no está en la base."""
    return club if club is not None else SimpleNamespace(nombre=nombre)


def corto(club, nombre: str, px: int, ancho: int, estilo: str = 'negrita') -> str:
    return nombre if M.fuente(px, estilo).size(nombre)[0] <= ancho else getattr(club, 'corto', None) or nombre


def fondo(tam: tuple, foco: tuple, color, cuantos: int = 16) -> pygame.Surface:
    return D.rayos(tam, foco, tuple(color), D.oscuro(color, .16), cuantos)


def medallon(s, club, centro: tuple, radio: int) -> None:
    """El escudo sobre un disco de papel: se lee encima de cualquier color."""
    pygame.draw.circle(s, M.PAPEL, centro, radio)
    pygame.draw.circle(s, M.TINTA, centro, radio, 3)
    M.insignia(s, club, centro, round(radio * 1.45))


# ════════════════════════════════════════════════════════════ carteles

def cartel(nombre: str, color: tuple, trofeo: str, tam: tuple, arriba: str, abajo: str, campeon: Optional[str] = None,
           club=None) -> pygame.Surface:
    """El afiche de un torneo: su color, su copa y en qué va. Con campeón, su escudo delante de la copa."""
    def crear():
        w, h = tam
        s = pygame.Surface(tam)
        u = w / 200
        pie = round(50 * u) if w < 300 else 84
        s.blit(fondo(tam, (w // 2, round(h * .56)), color), (0, 0))
        M.trama(s, (0, h - pie - 90, w, 90), [(0, 90), (w, 30), (w, 90)], 8, 1.6, D.oscuro(color, .35))
        lineas, px = M.lineas_que_caben(nombre.upper(), w - 20, round(32 * u), 'titulo', 2, 18)
        alto_t = len(lineas) * round(px * .95) + 14
        M.poligono(s, [(0, 0), (w, 0), (w, alto_t), (0, alto_t + round(12 * u))], M.TINTA)
        for i, x in enumerate(lineas):
            M.texto(s, x, (w // 2, 9 + round(px * .95 * (i + .5))), px, 'titulo', M.PAPEL, 'center', w - 16, 14)
        libre = pygame.Rect(0, alto_t + 12, w, h - pie - alto_t - 16)
        alto = libre.height - 8
        copa = D.trofeo(trofeo, alto, 'oro', 3 if w < 300 else 6)
        lugar = copa.get_rect(center=libre.center)
        if campeon:
            lugar.x -= round(34 * u)
        s.blit(copa, lugar)
        if campeon:
            medallon(s, club_de(campeon, club), (round(w * .74), libre.centery + round(10 * u)), round(34 * u))
        pygame.draw.rect(s, M.PAPEL, (0, h - pie, w, pie))
        pygame.draw.rect(s, M.TINTA, (0, h - pie, w, 3))
        chico = w < 300
        M.texto(s, arriba, (w // 2, h - pie + (15 if chico else 28)), 16 if chico else 26, 'negrita', D.legible(color) if campeon else M.TINTA, 'center', w - 12, 14)
        M.texto(s, abajo, (w // 2, h - pie + (35 if chico else 60)), 14 if chico else 19, 'texto', M.GRIS, 'center', w - 12, 14)
        pygame.draw.rect(s, M.TINTA, s.get_rect(), 4)
        return s
    return M.capa(('cartel', nombre, tuple(color), trofeo, tam, arriba, abajo, campeon), crear)


def cartel_vacio(tam: tuple, texto: str) -> pygame.Surface:
    """El hueco donde irá un torneo."""
    def crear():
        w, h = tam
        s = pygame.Surface(tam, pygame.SRCALPHA)
        for x0, y0, x1, y1 in ((2, 2, w - 3, 2), (w - 3, 2, w - 3, h - 3), (w - 3, h - 3, 2, h - 3), (2, h - 3, 2, 2)):
            largo = math.hypot(x1 - x0, y1 - y0)
            for d in range(0, int(largo), 18):
                a, b = d / largo, min(1, (d + 10) / largo)
                pygame.draw.line(s, M.APAGADO, (x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), 3)
        silueta = pygame.mask.from_surface(D.trofeo('champions', h // 2), 90).to_surface(setcolor=M.PISTA, unsetcolor=(0, 0, 0, 0))
        s.blit(silueta, silueta.get_rect(center=(w // 2, h // 2 - 22)))
        for i, x in enumerate(M.lineas(texto, w - 24, 17, 'negrita', 2)):
            M.texto(s, x, (w // 2, h - 48 + i * 21), 17, 'negrita', M.GRIS, 'center')
        return s
    return M.capa(('cartel vacío', tam, texto), crear)


def tarjeta(m: dict, tam: tuple, encima: bool) -> pygame.Surface:
    """La tarjeta de una plantilla: se juega con un botón."""
    def crear():
        w, h = tam
        color = TL.COLORES[m['color']]
        s = pygame.Surface(tam)
        s.blit(fondo(tam, (w - 48, h // 2 - 8), color, 14), (0, 0))
        M.poligono(s, [(0, 0), (w * .66, 0), (w * .5, h), (0, h)], D.oscuro(color, .32 if not encima else .75))
        copa = D.trofeo(m['trofeo'], h - 48, 'oro', 3)
        s.blit(copa, copa.get_rect(center=(w - 40, h // 2 - 12)))
        lineas, px = M.lineas_que_caben(m['titulo'].upper(), 112, 29, 'titulo', 2, 16)
        for i, x in enumerate(lineas):
            M.texto(s, x, (10, 19 + i * round(px * .92)), px, 'titulo', M.PAPEL, 'midleft')
        y = 19 + len(lineas) * round(px * .92) + 3
        for i, x in enumerate(M.lineas(m['gancho'], 108, 15, 'negrita', 3)):
            M.texto(s, x, (10, y + i * 17), 15, 'negrita', M.PAPEL, 'midleft', 118, 14)
        c = TL.cuentas(m['formato'], m['n'], m['reglas'])
        pygame.draw.rect(s, M.TINTA, (0, h - 24, w, 24))
        M.texto(s, "¡A jugar!" if encima else f"{m['n']} equipos · {c['fechas']} fechas", (w // 2, h - 11), 15, 'negrita', M.PAPEL, 'center', w - 10, 14)
        pygame.draw.rect(s, M.TINTA, s.get_rect(), 4)
        return s
    return M.capa(('plantilla', m['titulo'], tam, encima), crear)


# ════════════════════════════════════════════════════════════ la vista previa

def _siembra(formato: str, n: int, reglas: dict, nombres: list, medias: dict) -> list:
    """Los `n` puestos: los elegidos y, donde falta alguien, su número de hueco."""
    todos = list(nombres[:n]) + list(range(len(nombres[:n]), n))
    m = {x: medias.get(x, 0) if isinstance(x, str) else -x - 1 for x in todos}
    if formato == 'eliminacion':
        return TL.sembrar(todos, m, 'cabezas' if reglas['sorteo'] == 'cabezas' else 'mano', None)
    if formato == 'grupos' and reglas['sorteo'] == 'cabezas':
        todos.sort(key=lambda x: -m[x])
    return todos


def plano(formato: str, n: int, reglas: dict, nombres: list, medias: dict, r: pygame.Rect) -> dict:
    """Dónde va cada cosa: {'puestos': [(quién, x, y, lado)], 'vacios', 'lineas', 'grupos', 'copa': (x, y, alto)}."""
    d = {'puestos': [], 'vacios': [], 'lineas': [], 'grupos': [], 'copa': (r.centerx, r.centery, 60)}
    orden = _siembra(formato, n, reglas, nombres, medias)
    if formato == 'liga':
        lado = int(min(58, r.height * .24, 2.5 * r.width / max(4, n)))
        rx, ry = r.width / 2 - lado * .62, r.height / 2 - lado * .62
        d['puestos'] = [(x, r.centerx + math.cos(math.tau * i / n - math.pi / 2) * rx, r.centery + math.sin(math.tau * i / n - math.pi / 2) * ry, lado)
                        for i, x in enumerate(orden)]
        d['copa'] = (r.centerx, r.centery, int((ry - lado * .6) * 1.7))
        return d
    if formato == 'grupos':
        g = reglas['grupos']
        tam = TL.tamanos_grupos(n, g)
        cols = min(g, 4 if g > 4 else 2 if r.width < 480 or g < 4 else 4)
        filas = -(-g // cols)
        w, h = r.width // cols, r.height // filas
        if reglas['sorteo'] == 'mano':
            it = iter(orden)
            grupos = [[next(it) for _ in range(t)] for t in tam]
        else:
            grupos = [orden[k::g] for k in range(g)]
        for k, quienes in enumerate(grupos):
            caja = pygame.Rect(r.x + (k % cols) * w + 3, r.y + (k // cols) * h + 3, w - 6, h - 6)
            d['grupos'].append((k, caja))
            dentro = pygame.Rect(caja.x + 4, caja.y + 24, caja.width - 8, caja.height - 28)
            lado, por_fila = max((min(56, dentro.width / q - 4, dentro.height / -(-len(quienes) // q) - 4), -q) for q in range(1, len(quienes) + 1))
            lado, por_fila = int(lado), -por_fila
            renglones = -(-len(quienes) // por_fila)
            for i, x in enumerate(quienes):
                d['puestos'].append((x, dentro.x + (i % por_fila + .5) * dentro.width / por_fila,
                                     dentro.y + (i // por_fila + .5) * dentro.height / renglones, lado))
        d['copa'] = None
        return d
    cruces = TL.cruces_primera(orden)
    p = len(cruces)
    columnas = p.bit_length()
    centro = min(130, r.width * .26)
    cw = (r.width - centro) / 2 / columnas
    lado = int(max(14, min(54, r.height / p * .86, cw * .88)))
    for mitad in (0, 1):
        def punto(col, i):
            x = r.x + (col + .5) * cw if mitad == 0 else r.right - (col + .5) * cw
            return x, r.y + (i + .5) * r.height / (p >> col)
        mios = cruces[mitad * p // 2:(mitad + 1) * p // 2] if p > 1 else None
        for col in range(columnas):
            for i in range(p >> col):
                if p == 1:
                    quien = cruces[0][mitad]
                elif col == 0:
                    quien = mios[i // 2][i % 2]
                    if mios[i // 2][1] is None:
                        continue                            # descansa: aparece ya en la segunda ronda
                else:
                    quien = mios[i][0] if col == 1 and mios[i][1] is None else None
                x, y = punto(col, i)
                if quien is None:
                    d['vacios'].append((x, y, max(10, lado * .5)))
                else:
                    d['puestos'].append((quien, x, y, lado))
                a = punto(col + 1, i // 2) if col + 1 < columnas else (r.centerx, r.centery)
                medio = (x + a[0]) / 2
                d['lineas'].append(((x, y), (medio, y), (medio, a[1]), a))
    d['copa'] = (r.centerx, r.centery, int(min(r.height * .62, centro * 1.05)))
    return d


def previa(screen, r, datos: dict, memoria: dict, dt: float, animada: bool) -> None:
    """El cuadro, los grupos o la liga que está quedando. Los escudos viajan a su puesto cuando algo cambia."""
    r = pygame.Rect(r)
    color, n, reglas = datos['color'], datos['n'], TL.ajustar_reglas(datos['formato'], datos['n'], datos['reglas'])
    chico = r.height < 330
    screen.blit(fondo(r.size, (r.width // 2, r.height // 2), color), r)
    pie = pygame.Rect(r.x, r.bottom - (30 if chico else 58), r.width, 30 if chico else 58)
    zona = pygame.Rect(r.x + 10, r.y + (8 if chico else 46), r.width - 20, pie.y - r.y - (16 if chico else 56))
    clave = (datos['formato'], n, tuple(sorted(reglas.items())), tuple(datos['nombres']), tuple(zona))
    if memoria.get('clave') != clave:
        memoria.update(clave=clave, plano=plano(datos['formato'], n, reglas, datos['nombres'], datos['medias'], zona))
    d = memoria['plano']
    suave = D.mezcla(color, M.PAPEL, .72)
    for k, caja in d['grupos']:
        pygame.draw.rect(screen, D.mezcla(color, M.PAPEL, .8), caja)
        pygame.draw.rect(screen, M.TINTA, (caja.x, caja.y, caja.width, 22))
        M.texto(screen, f"Grupo {chr(65 + k)}" if caja.width > 84 else chr(65 + k), (caja.centerx, caja.y + 11), 16, 'negrita', M.PAPEL, 'center')
        pygame.draw.rect(screen, M.TINTA, caja, 3)
    for pts in d['lineas']:
        pygame.draw.lines(screen, M.TINTA, False, pts, 5)
        pygame.draw.lines(screen, suave, False, pts, 2)
    for x, y, q in d['vacios']:
        c = pygame.Rect(0, 0, q, q)
        c.center = (x, y)
        pygame.draw.rect(screen, suave, c)
        pygame.draw.rect(screen, M.TINTA, c, 2)
    if d['copa']:
        x, y, alto = d['copa']
        copa = D.trofeo(datos['trofeo'], max(24, alto), 'oro', 4)
        screen.blit(copa, copa.get_rect(center=(x, y)))
    lugares = memoria.setdefault('lugares', {})
    vivos, avance = set(), 1 - math.exp(-dt / 85) if animada else 1
    for quien, x, y, lado in d['puestos']:
        vivos.add(quien)
        q = lugares.get(quien)
        if q is None or not animada:
            q = lugares[quien] = [zona.centerx, zona.centery] if animada else [x, y]
        q[0] += (x - q[0]) * avance
        q[1] += (y - q[1]) * avance
        if isinstance(quien, str):
            M.insignia(screen, datos['clubes'][quien][0], (round(q[0]), round(q[1])), lado)
            if quien == datos.get('mio'):
                pygame.draw.circle(screen, M.TINTA, q, lado * .66 + 3, 6)
                pygame.draw.circle(screen, ORO, q, lado * .66 + 2, 3)
        else:
            pygame.draw.circle(screen, suave, q, lado * .4)
            pygame.draw.circle(screen, M.TINTA, q, lado * .4, 2)
            if lado >= 26:
                M.texto(screen, "?", (q[0], q[1] + 1), max(14, round(lado * .5)), 'titulo', M.TINTA, 'center')
    for k in [k for k in lugares if k not in vivos]:
        del lugares[k]
    c = TL.cuentas(datos['formato'], n, reglas)
    pygame.draw.rect(screen, M.TINTA, pie)
    resumen = f"{n} equipos · {c['fechas']} {'fecha' if c['fechas'] == 1 else 'fechas'} · {c['partidos']} {'partido' if c['partidos'] == 1 else 'partidos'}"
    if chico:
        M.texto(screen, resumen, pie.center, 17, 'negrita', M.PAPEL, 'center', pie.width - 16, 14)
    else:
        descansan = TL.descansan(n) if datos['formato'] == 'eliminacion' else 0
        extra = (f"Pasan {reglas['pasan']} por grupo: {c['entran']} a las llaves" if datos['formato'] == 'grupos' else
                 "El que más puntos junte" if datos['formato'] == 'liga' else f"Descansan {descansan} la primera ronda" if descansan else "El que pierde se va")
        M.texto(screen, resumen, (pie.centerx, pie.y + 18), 19, 'negrita', M.PAPEL, 'center', pie.width - 16, 14)
        M.texto(screen, extra, (pie.centerx, pie.y + 41), 16, 'texto', M.GRIS_CLARO, 'center', pie.width - 16, 14)
        M.tira(screen, (r.x + 8, r.y + 8, 176, 32), M.PAPEL, 10, M.TINTA)
        M.texto(screen, "Así va quedando", (r.x + 96, r.y + 25), 18, 'negrita', ancla='center')
    pygame.draw.rect(screen, M.TINTA, r, 4)


# ════════════════════════════════════════════════════════════ el campeón

def lamina_campeon(nombre: str, tam: tuple, color: tuple, escena: str = 'copa_arriba') -> pygame.Surface:
    """El campeón levantando la copa, con el color del torneo."""
    clave = (nombre, tam, tuple(color), escena)
    if clave not in _LAMINAS:
        if len(_LAMINAS) > 12:
            _LAMINAS.clear()
        try:
            with D.con_piel():
                s = L.dibujar(escena, {'clubes': [{'nombre': nombre}, {'nombre': nombre}], 'goles': (2, 0)}, *tam, 3)
            _LAMINAS[clave] = D.duotono(s, color, .3)
        except Exception as e:
            logger.error(f"copa: no se pudo pintar al campeón: {e}", exc_info=True)
            s = pygame.Surface(tam)
            s.fill(color)
            _LAMINAS[clave] = s
    return _LAMINAS[clave]


def pintada(nombre: str, tam: tuple, color: tuple, escena: str = 'copa_arriba') -> bool:
    return (nombre, tam, tuple(color), escena) in _LAMINAS


CELEBRA_MS = 1900


def celebracion(screen, t: dict, club, ms: float) -> None:
    """La pantalla del campeón: entra la foto, golpea el nombre, sube la copa y no para el confeti."""
    color, campeon = TL.color_de(t), TL.campeon(t)
    w, h = M.ANCHO, M.ALTO
    screen.blit(fondo((w, h), (930, 330), color, 22), (0, 0))
    k = D.frena(D.entre(ms, 0, 420))
    foto = M.capa(('foto campeón', t['id'], campeon), lambda: D.recortada(lamina_campeon(campeon, (640, 520), color), [(0, 0), (640, 0), (548, 520), (0, 520)], 6))
    screen.blit(foto, (round(-660 * (1 - k)), 0))
    k = D.entre(ms, 900, 620)
    copa = D.trofeo(t['trofeo'], 380, 'oro', 8)
    y = 270 + round(560 * (1 - D.rebota(k)))
    if k > 0:
        screen.blit(copa, copa.get_rect(center=(850, y)))
        medallon(screen, club, (1110, y + 20), 104)
    ident = identidad.de(club)
    D.papelitos(screen, max(0, ms - 500), (ORO, M.PAPEL, tuple(ident['principal']), tuple(ident['secundario'])), 120, 520)
    k = D.frena(D.entre(ms, 380, 340))
    banda = pygame.Rect(round(w * (1 - k)), 478, w, 142)
    M.poligono(screen, [(banda.x, banda.y + 16), (banda.right, banda.y), (banda.right, banda.bottom), (banda.x, banda.bottom)], M.TINTA)
    M.texto(screen, f"CAMPEÓN DE {t['nombre'].upper()}", (banda.x + 40, banda.y + 40), 30, 'titulo', D.claro(ORO, .2), 'midleft', 1200, 18)
    M.texto(screen, campeon.upper(), (banda.x + 38, banda.y + 98), 84, 'titulo', M.PAPEL, 'midleft', 1200, 34)
    golpe = D.entre(ms, 380, 200)
    if 0 < golpe < 1:
        screen.fill((round(150 * (1 - golpe)),) * 3, special_flags=pygame.BLEND_RGB_ADD)
