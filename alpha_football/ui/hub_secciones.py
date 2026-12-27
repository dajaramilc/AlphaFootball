# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — LAS SECCIONES DE LA CARRERA
Cada una se reconoce con los ojos entrecerrados: su color, su escena y su composición.
- Dirección: la cancha verde, con tu once en la pizarra.
- Oficina: un corcho con tres grupos (tu carrera, el mundo, tu historia).
- Negociaciones: el escritorio azul, con el teléfono, el reloj del cierre y las carpetas.
- Finanzas: prensa salmón, con la caja de la temporada en grande.

Solo dibuja: los datos salen de hub_tarjetas.py y los clics los atiende league_screen.py con `rects`.
"""
from __future__ import annotations

import logging
import math
import random
from typing import Optional

import pygame

from alpha_football.ciudad import talla_estadio
from alpha_football.ui import camiseta, escenas_menu as E, figuras_tinta as F, manga as M

logger = logging.getLogger(__name__)
TINTA, PAPEL = M.TINTA, M.PAPEL

# sección: (color de fondo, letra sobre ese fondo, color de su pestaña)
COLORES = {
    'inicio': (TINTA, PAPEL, PAPEL),
    'direccion': ((22, 70, 48), PAPEL, (112, 200, 142)),
    'oficina': ((190, 140, 90), TINTA, (222, 172, 116)),
    'negociaciones': ((26, 52, 92), PAPEL, (128, 178, 240)),
    'finanzas': ((250, 214, 192), TINTA, (250, 190, 160)),
}
CESPED, CESPED_2, TIZA = (42, 128, 82), (48, 138, 89), (220, 240, 226)
MANILA, MANILA_2 = (240, 214, 154), (206, 172, 104)
NOTA = (250, 224, 122)
PIZARRA = pygame.Rect(20, 90, 640, 600)
ALTO_PIZARRA = 98                      # la franja de la formación, sobre la cancha

RECTS = {
    'direccion': {
        'team_screen': PIZARRA, 'plantilla_screen': pygame.Rect(676, 90, 584, 206),
        'calendario_screen': pygame.Rect(676, 312, 250, 184), 'entrenamiento': pygame.Rect(942, 312, 318, 184),
        'cantera_screen': pygame.Rect(676, 512, 250, 178), 'ciudad_screen': pygame.Rect(942, 512, 318, 178),
    },
    'negociaciones': {
        'buscador_screen': pygame.Rect(20, 90, 1240, 330),
        'ofertas_screen': pygame.Rect(20, 466, 380, 224), 'mira_screen': pygame.Rect(424, 466, 264, 224),
        'ojeador_screen': pygame.Rect(712, 466, 264, 224), 'historial_pases_screen': pygame.Rect(1000, 466, 260, 224),
    },
    'oficina': {
        'tecnico_screen': pygame.Rect(20, 134, 176, 206), 'notificaciones_screen': pygame.Rect(212, 134, 188, 206),
        'objetivos_screen': pygame.Rect(20, 356, 380, 134),
        'contrato_dt_screen': pygame.Rect(20, 506, 200, 184), 'ofertas_dt_screen': pygame.Rect(236, 506, 164, 184),
        'noticias_screen': pygame.Rect(432, 134, 416, 292),
        'stats_screen': pygame.Rect(432, 442, 200, 116), 'otras_ligas_screen': pygame.Rect(432, 574, 200, 116),
        'copa_screen': pygame.Rect(648, 442, 200, 116), 'copa_nacional_screen': pygame.Rect(648, 574, 200, 116),
        'crecimiento_screen': pygame.Rect(880, 134, 212, 150), 'career_screen': pygame.Rect(1108, 134, 152, 150),
        'album_screen': pygame.Rect(880, 300, 212, 206), 'momentos_screen': pygame.Rect(1108, 300, 152, 206),
        'libro_screen': pygame.Rect(880, 522, 380, 168),
    },
    'finanzas': {
        'finanzas_screen': pygame.Rect(20, 90, 800, 600), 'contratos': pygame.Rect(844, 90, 416, 292),
        'patrocinios_screen': pygame.Rect(844, 398, 416, 292),
    },
}
MANDA = {'direccion': 'team_screen', 'negociaciones': 'buscador_screen', 'oficina': 'noticias_screen', 'finanzas': 'finanzas_screen'}
YA_CUENTAN = ('notificaciones_screen', 'noticias_screen', 'ofertas_screen', 'ofertas_dt_screen')     # su cifra ya es el contador
GRUPOS = (("Tu carrera", 20, 380), ("El mundo", 432, 416), ("Tu historia", 880, 380))      # las cintas del corcho


def rects(tab: str, destinos: list) -> list:
    """El sitio de cada tarjeta, en el orden de `destinos`."""
    return [RECTS[tab][d] for d in destinos]


# ════════════════════════════════════════════════════════════ fondos
def fondo(screen, tab: str) -> None:
    color = COLORES[tab][0]
    if tab == 'oficina':
        screen.blit(M.capa(('corcho', screen.get_size()), lambda: _corcho(screen.get_size())), (0, 0))
        return
    screen.fill(color)


def _corcho(tam: tuple) -> pygame.Surface:
    s = pygame.Surface(tam)
    s.fill(COLORES['oficina'][0])
    az = random.Random(4)
    for _ in range(5200):
        x, y, k = az.randrange(tam[0]), az.randrange(tam[1]), az.choice((-14, -9, 9, 13))
        pygame.draw.ellipse(s, [v + k for v in COLORES['oficina'][0]], (x, y, az.randint(2, 6), az.randint(2, 4)))
    return s


# ════════════════════════════════════════════════════════════ piezas
def _hoja(screen, r: pygame.Rect, color=PAPEL, sombra: Optional[tuple] = None, fuerte: bool = False) -> None:
    """Una hoja puesta encima: sin borde, con su sombra dura. Señalada, con marco."""
    if sombra:
        pygame.draw.rect(screen, sombra, r.move(5, 6))
    pygame.draw.rect(screen, color, r)
    if fuerte:
        pygame.draw.rect(screen, TINTA if sum(color) > 380 else PAPEL, r, 4)


def _titulo(screen, t: str, pos: tuple, ancho: int, color=TINTA, px: int = 30) -> pygame.Rect:
    return M.texto(screen, t, pos, px, 'titulo', color, 'midleft', ancho, 20)


def _cifra(screen, dato, x: int, y: int, ancho: int, px: int, color=TINTA, malo=M.ROJO, segundo=None) -> None:
    """La cifra y, debajo, qué es."""
    cifra, que, _filas, alerta = dato
    M.texto(screen, cifra, (x, y), px, 'titulo', malo if alerta else color, 'midleft', ancho, 26)
    M.texto(screen, que, (x, y + px * .5 + 8), 18, 'negrita', segundo or color, 'midleft', ancho, 14)


def _chincheta(screen, x: int, y: int, color=M.ROJO) -> None:
    pygame.draw.circle(screen, (110, 74, 42), (x + 2, y + 3), 7)
    pygame.draw.circle(screen, color, (x, y), 7)
    pygame.draw.circle(screen, PAPEL, (x - 2, y - 2), 2)


def _persona(j, club, salto: int = 0) -> F.Persona:
    p = F.persona(j, club, salto)
    p.numero = ''                      # en un busto cortado el dorsal sale a medias
    return p


def _mejores(mi, n: int = 3) -> list:
    return sorted(mi.jugadores, key=lambda j: -j.overall)[:n]


def _quieto(estado: dict) -> bool:
    return not estado.get('animaciones', True)


# ════════════════════════════════════════════════════════════ los dibujos de las tarjetas
TAMANOS = {'plantilla_screen': (370, 206), 'cantera_screen': (120, 166), 'ciudad_screen': (318, 124),
           'buscador_screen': (770, 330), 'ojeador_screen': (254, 146), 'momentos_screen': (134, 118)}


def _dibujo(estado: dict, destino: str) -> tuple:
    """(clave, función que pinta) del dibujo de una tarjeta."""
    from alpha_football.ui import laminas
    mi = estado['mi_equipo']
    talla = talla_estadio(estado, mi)
    if destino == 'plantilla_screen':
        ps = [_persona(j, mi) for j in _mejores(mi)]
        return ('trio', *(p.clave for p in ps)), E.trio(ps, E.color_de(mi))
    if destino == 'cantera_screen':
        chico = F.persona({'id': 'pelado de la cantera', 'nombre': 'Pelado', 'dorsal': 10}, mi)
        return ('cantera', chico.clave), E.cantera(chico, NOTA)
    if destino == 'ciudad_screen':
        return ('estadio', E.color_de(mi), talla), E.estadio(E.color_de(mi), talla)
    if destino == 'buscador_screen':
        dt = laminas.dt_de(estado)
        return ('telefono', dt.clave), E.telefono(dt)
    if destino == 'ojeador_screen':
        p = F.persona({'id': 'recomendado del ojeador', 'nombre': 'X'}, {'nombre': 'X', 'principal': (214, 88, 28), 'secundario': PAPEL})
        p.numero = ''
        return ('lupa',), E.lupa(p, (128, 178, 240))
    p = F.persona({'id': 'momento', 'nombre': '', 'dorsal': 10}, mi)
    return ('momento', p.clave, talla), E.festejo(p, talla)


def _escena(screen, r: pygame.Rect, estado: dict, destino: str, fondo: tuple) -> None:
    clave, pintar = _dibujo(estado, destino)
    E.poner(screen, r, clave, pintar, fondo, _quieto(estado))


# ════════════════════════════════════════════════════════════ Dirección
def _cancha(tam: tuple) -> pygame.Surface:
    """Media cancha vista desde arriba, en dos verdes y tiza."""
    w, h = tam
    s = pygame.Surface(tam)
    s.fill(CESPED)
    for i in range(0, 8, 2):
        pygame.draw.rect(s, CESPED_2, (0, i * h // 8, w, h // 8 + 1))
    q = pygame.Rect(14, 14, w - 28, h - 28)
    pygame.draw.rect(s, TIZA, q, 3)
    pygame.draw.line(s, TIZA, (q.x, h // 2), (q.right - 1, h // 2), 3)
    pygame.draw.circle(s, TIZA, (w // 2, h // 2), 62, 3)
    for arriba in (True, False):
        for an, al in ((290, 78), (130, 32)):
            pygame.draw.rect(s, TIZA, (w // 2 - an // 2, q.y if arriba else q.bottom - al, an, al), 3)
    return s


def _formacion(screen, r, dato, estado, fuerte) -> None:
    from alpha_football import identidad
    from alpha_football.ui import team_screen as TS
    mi = estado['mi_equipo']
    cab = pygame.Rect(r.x, r.y, r.width, ALTO_PIZARRA)
    campo = pygame.Rect(r.x, cab.bottom, r.width, r.height - ALTO_PIZARRA)
    pygame.draw.rect(screen, TINTA, cab)
    screen.blit(M.capa(('pizarra', campo.size), lambda: _cancha(campo.size)), campo.topleft)
    cifra, que, filas, alerta = dato
    d = M.texto(screen, cifra, (cab.x + 20, cab.centery + 4), 88, 'titulo', PAPEL, 'midleft', 330)
    x = d.right + 24
    _titulo(screen, "Formación", (x, cab.y + 32), cab.right - x - 16, PAPEL, 34)
    if alerta:
        M.etiqueta(screen, que, (x, cab.y + 56), 17, M.ROJO, ancho=cab.right - x - 16)
    else:
        M.texto(screen, f"{que}, media {filas[0][1]}", (x, cab.y + 66), 19, 'negrita', M.GRIS_CLARO, 'midleft', cab.right - x - 16)
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    idx = list(getattr(alin, 'titulares', None) or [])[:11]
    _alto, centros = TS.lugares(str(getattr(alin, 'formacion', '4-3-3')))
    ys = [y for _x, y in centros]
    y0, y1 = min(ys), max(ys)
    numeros = identidad.dorsales(mi)
    from alpha_football.ui import hub_tarjetas
    for (x, y), i in zip(centros, idx):
        if not 0 <= i < len(mi.jugadores):
            continue
        j = mi.jugadores[i]
        cx = campo.x + 8 + round(x * (campo.width - 16) / TS._CAMPO.width)
        cy = campo.y + 38 + round((y - y0) * (campo.height - 98) / max(1, y1 - y0))
        camiseta.dibujar(screen, mi, (cx, cy), 56, numeros.get(j.id))
        nombre = getattr(j, 'apellido', '') or j.nombre
        nombre, px = M.caber(nombre, 104, 16, 'negrita', 14)
        an = M.fuente(px, 'negrita').size(nombre)[0] + 12
        caja = pygame.Rect(cx - an // 2, cy + 28, an, 20)
        pygame.draw.rect(screen, M.ROJO if hub_tarjetas._bajas(j) else TINTA, caja)
        M.texto(screen, nombre, caja.center, px, 'negrita', PAPEL, 'center')
    pygame.draw.rect(screen, PAPEL if fuerte else TINTA, r, 5)


def _plantilla(screen, r, dato, estado, fuerte) -> None:
    mi = estado['mi_equipo']
    _hoja(screen, r)
    foto = pygame.Rect(r.x + 214, r.y, r.width - 214, r.height)
    _escena(screen, foto, estado, 'plantilla_screen', E.color_de(mi))
    M.poligono(screen, [(foto.x - 1, r.y), (foto.x + 46, r.y), (foto.x, r.bottom - 1), (foto.x - 1, r.bottom - 1)], PAPEL)
    _titulo(screen, "Plantilla", (r.x + 18, r.y + 30), 190, px=34)
    _cifra(screen, dato, r.x + 18, r.y + 98, 180, 96)
    M.texto(screen, f"media {dato[2][0][1]}", (r.x + 18, r.bottom - 24), 18, 'texto', M.GRIS, 'midleft', 180)
    if fuerte:
        pygame.draw.rect(screen, TINTA, r, 5)


def _calendario(screen, r, dato, estado, fuerte) -> None:
    """Una hoja de calendario con el día del próximo partido."""
    _hoja(screen, r, fuerte=fuerte)
    cab = pygame.Rect(r.x, r.y, r.width, 42)
    pygame.draw.rect(screen, TINTA, cab)
    _titulo(screen, "Calendario", (cab.x + 16, cab.centery + 2), 160, PAPEL)
    for x in (r.right - 62, r.right - 30):
        pygame.draw.circle(screen, COLORES['direccion'][0], (x, cab.centery), 8)
    partes = str(dato[0]).split()
    if len(partes) == 3:
        d = M.texto(screen, partes[1], (r.x + 16, r.y + 94), 92, 'titulo', ancla='midleft')
        M.texto(screen, partes[2], (d.right + 12, r.y + 80), 34, 'titulo', ancla='midleft')
        M.texto(screen, partes[0], (d.right + 12, r.y + 108), 18, 'negrita', M.GRIS, 'midleft')
    else:
        M.texto(screen, dato[0], (r.x + 16, r.y + 92), 70, 'titulo', ancla='midleft', ancho=r.width - 32)
    rival = dato[2][0][0].split(' · ', 1)[-1] if dato[2] else dato[1]
    M.texto(screen, rival, (r.x + 16, r.bottom - 24), 18, 'negrita', ancla='midleft', ancho=r.width - 32, minimo=14)


def _entrenamiento(screen, r, dato, estado, fuerte) -> None:
    """La semana en siete barras: descanso, suave o fuerte."""
    from alpha_football import entrenamiento as EN
    _hoja(screen, r, TINTA, fuerte=fuerte)
    _titulo(screen, "Entrenamiento", (r.x + 18, r.y + 26), 280, PAPEL)
    M.texto(screen, dato[0], (r.x + 18, r.y + 54), 18, 'negrita', M.ROJO_CLARO if dato[3] else COLORES['direccion'][2], 'midleft', r.width - 36, 14)
    paso, base = (r.width - 36) / 7, r.bottom - 36
    for i, (dia, letra) in enumerate(zip(EN.datos(estado)['semana'], "LMXJVSD")):
        alto = {'fuerte': 72, 'suave': 38}.get(dia, 8)
        b = pygame.Rect(round(r.x + 18 + i * paso), base - alto, round(paso) - 8, alto)
        pygame.draw.rect(screen, {'fuerte': COLORES['direccion'][2], 'suave': (62, 128, 88)}.get(dia, (70, 70, 70)), b)
        M.texto(screen, letra, (b.centerx, r.bottom - 18), 16, 'negrita', M.GRIS_CLARO, 'center')


def _cantera(screen, r, dato, estado, fuerte) -> None:
    _hoja(screen, r, NOTA, fuerte=fuerte)
    _escena(screen, pygame.Rect(r.right - 126, r.y + 6, 120, r.height - 12), estado, 'cantera_screen', NOTA)
    _titulo(screen, "Cantera", (r.x + 16, r.y + 28), 110)
    M.texto(screen, dato[0], (r.x + 16, r.y + 84), 80, 'titulo', TINTA, 'midleft', 106, 26)
    ls, px = M.lineas_que_caben(dato[1], 108, 17, 'negrita', 2, 14)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (r.x + 16, r.y + 132 + i * 20), px, 'negrita', TINTA, 'midleft')
    if dato[2] and dato[2][0][0] == "Decisiones por tomar":
        M.etiqueta(screen, f"{dato[2][0][1]} por decidir", (r.x + 12, r.bottom - 34), 16, M.ROJO)


def _ciudad(screen, r, dato, estado, fuerte) -> None:
    foto = pygame.Rect(r.x, r.y, r.width, r.height - 54)
    _escena(screen, foto, estado, 'ciudad_screen', COLORES['direccion'][2])
    pie = pygame.Rect(r.x, foto.bottom, r.width, 54)
    pygame.draw.rect(screen, PAPEL, pie)
    d = _titulo(screen, "Ciudad deportiva", (pie.x + 16, pie.centery + 2), 190)
    obra = dato[2][0] if dato[2] and dato[2][0][0].startswith("Obra") else None
    M.texto(screen, f"en obra, {obra[1]}" if obra else f"nivel {dato[0]}", (pie.right - 16, pie.centery), 18, 'negrita', M.GRIS,
            'midright', pie.right - d.right - 28, 14)
    if fuerte:
        pygame.draw.rect(screen, PAPEL, r, 5)


# ════════════════════════════════════════════════════════════ Negociaciones
def _reloj(screen, centro: tuple, radio: int, dias: Optional[int]) -> None:
    """El reloj del cierre: la porción que queda, en papel; los últimos tres días, en rojo."""
    x, y = centro
    pygame.draw.circle(screen, PAPEL, centro, radio + 7)
    pygame.draw.circle(screen, TINTA, centro, radio + 2)
    queda = max(0.0, min(1.0, (dias or 0) / 62))
    if queda > 0:
        n = max(2, round(queda * 60))
        pts = [centro] + [(x + math.sin(2 * math.pi * queda * i / n) * (radio - 4), y - math.cos(2 * math.pi * queda * i / n) * (radio - 4))
                          for i in range(n + 1)]
        M.poligono(screen, pts, M.ROJO if dias <= 3 else COLORES['negociaciones'][2])
    for i in range(12):
        a = i * math.pi / 6
        pygame.draw.line(screen, PAPEL, (x + math.sin(a) * (radio - 9), y - math.cos(a) * (radio - 9)),
                         (x + math.sin(a) * (radio - 2), y - math.cos(a) * (radio - 2)), 3)


def _negociar(screen, r, dato, estado, fuerte) -> None:
    from alpha_football import temporada as T
    mi = estado['mi_equipo']
    _escena(screen, pygame.Rect(r.x, r.y, 770, r.height), estado, 'buscador_screen', COLORES['negociaciones'][0])
    M.poligono(screen, [(r.x + 690, r.y), (r.right - 1, r.y), (r.right - 1, r.bottom - 1), (r.x + 620, r.bottom - 1)], TINTA)
    M.poligono(screen, [(r.x + 678, r.y), (r.x + 690, r.y), (r.x + 620, r.bottom - 1), (r.x + 608, r.bottom - 1)], PAPEL)
    x = r.x + 716
    _titulo(screen, "Negociar", (x - 4, r.y + 52), 320, PAPEL, 72)
    M.texto(screen, "Para gastar", (x - 26, r.bottom - 118), 19, 'negrita', M.GRIS_CLARO, 'midleft')
    from alpha_football.market import PLANTILLA_MAXIMA
    M.texto(screen, f"Plantilla: {len(mi.jugadores)} de {PLANTILLA_MAXIMA}", (r.right - 118, r.bottom - 30), 18, 'texto', M.GRIS_CLARO, 'center', 200)
    M.texto(screen, dato[2][0][1], (x - 32, r.bottom - 58), 104, 'titulo', M.ROJO_CLARO if mi.balance < 0 else PAPEL, 'midleft', 300, 50)
    centro = (r.right - 118, r.y + 118)
    dias = T.dias_para_cierre(estado)
    _reloj(screen, centro, 76, dias)
    pygame.draw.circle(screen, TINTA, centro, 46)
    M.texto(screen, dato[0] if dias is not None else "—", (centro[0], centro[1] + 3), 52, 'titulo', PAPEL, 'center', 78)
    M.texto(screen, dato[1] if dias is not None else "Mercado cerrado", (centro[0], r.y + 226), 19, 'negrita',
            M.ROJO_CLARO if dato[3] else PAPEL, 'center', 190)
    pygame.draw.rect(screen, PAPEL if fuerte else TINTA, r, 5)


def _carpeta(screen, r, titulo: str, color: tuple, fuerte: bool, letra=TINTA) -> None:
    """Una carpeta sobre la mesa: la lengüeta con su nombre y el cuerpo."""
    an = min(r.width - 40, M.fuente(30, 'titulo').size(titulo)[0] + 46)
    lengua = [(r.x, r.y + 2), (r.x + 10, r.y - 32), (r.x + an - 10, r.y - 32), (r.x + an, r.y + 2)]
    pygame.draw.rect(screen, (14, 30, 56), r.move(6, 7))
    M.poligono(screen, lengua, color)
    pygame.draw.rect(screen, color, r)
    _titulo(screen, titulo, (r.x + 22, r.y - 12), an - 30, letra)
    if fuerte:
        pygame.draw.rect(screen, PAPEL if sum(letra) > 380 else TINTA, r, 5)


def _ofertas(screen, r, dato, estado, fuerte) -> None:
    hay = bool(dato[3])
    _carpeta(screen, r, "Ofertas", PAPEL, fuerte)
    M.texto(screen, dato[0], (r.x + 20, r.y + 82), 130, 'titulo', M.ROJO if hay else M.PISTA, 'midleft', 150)
    M.texto(screen, "sin responder" if hay else "Nadie llama. Ofende.", (r.x + 22, r.y + 158), 20, 'negrita',
            TINTA if hay else M.GRIS, 'midleft', r.width - 44)
    if hay:
        texto, valor = dato[2][0]
        M.texto(screen, f"{texto}, {valor}", (r.x + 22, r.y + 188), 17, 'texto', M.GRIS, 'midleft', r.width - 44, 14)
        sello = pygame.Rect(r.right - 172, r.y + 40, 150, 48)
        pygame.draw.rect(screen, M.ROJO, sello, 4)
        M.texto(screen, "RESPONDE", (sello.centerx, sello.centery + 2), 36, 'titulo', M.ROJO, 'center', 132)


def _mira(screen, r, dato, estado, fuerte) -> None:
    """Los tratos abiertos en grande y tus favoritos debajo."""
    _carpeta(screen, r, "En la mira", MANILA, fuerte)
    M.signo(screen, '★', pygame.Rect(r.right - 92, r.y + 20, 72, 72), M.ROJO if dato[2][0][1] else MANILA_2)
    M.texto(screen, dato[0], (r.x + 20, r.y + 70), 104, 'titulo', TINTA, 'midleft', 130)
    M.texto(screen, dato[1] if dato[0] != '0' else "nada en marcha", (r.x + 22, r.y + 136), 18, 'negrita', M.ROJO if dato[3] else TINTA, 'midleft', r.width - 40, 14)
    if dato[2][0][0]:
        M.texto(screen, dato[2][0][0], (r.x + 22, r.y + 166), 17, 'texto', (92, 70, 30), 'midleft', r.width - 40, 14)


def _ojeador(screen, r, dato, estado, fuerte) -> None:
    _carpeta(screen, r, "Ojeador", MANILA, fuerte)
    _escena(screen, pygame.Rect(r.x + 5, r.y + 6, r.width - 10, 146), estado, 'ojeador_screen', MANILA)
    M.texto(screen, f"{dato[0]} {dato[1]}", (r.x + 22, r.y + 180), 18, 'negrita', TINTA, 'midleft', r.width - 40, 14)
    if fuerte:
        pygame.draw.rect(screen, TINTA, r, 5)


def _historial(screen, r, dato, estado, fuerte) -> None:
    color = (62, 100, 156)
    _carpeta(screen, r, "Historial", color, fuerte, PAPEL)
    M.texto(screen, dato[0], (r.x + 20, r.y + 70), 104, 'titulo', PAPEL, 'midleft', 200)
    M.texto(screen, dato[1], (r.x + 22, r.y + 136), 18, 'negrita', PAPEL, 'midleft', r.width - 40)
    if dato[2][0][1]:
        M.texto(screen, dato[2][0][0], (r.x + 22, r.y + 166), 17, 'texto', (206, 222, 244), 'midleft', r.width - 40, 14)


# ════════════════════════════════════════════════════════════ Oficina
_SOMBRA = (140, 98, 58)


def _cintas(screen) -> None:
    for t, x, an in GRUPOS:
        w = M.fuente(34, 'titulo').size(t)[0] + 40
        M.tira(screen, (x, 88, w, 36), TINTA, 8)
        M.texto(screen, t, (x + w // 2, 108), 32, 'titulo', PAPEL, 'center')


def _tecnico(screen, r, dato, estado, fuerte) -> None:
    """Tu carné: la foto y el nombre."""
    from alpha_football import tecnico
    from alpha_football.ui import tecnico_screen
    _hoja(screen, r, PAPEL, _SOMBRA, fuerte)
    foto = pygame.Rect(r.x + 10, r.y + 12, r.width - 20, 138)
    screen.blit(tecnico_screen.cara(tecnico.ficha(estado), *foto.size), foto)
    M.texto(screen, dato[1] if estado.get('dt_nombre') else "Tú", (r.x + 12, r.y + 170), 28, 'titulo', TINTA, 'midleft', r.width - 24, 18)
    M.texto(screen, "Mi técnico", (r.x + 12, r.y + 191), 16, 'texto', M.GRIS, 'midleft', r.width - 24)
    _chincheta(screen, r.centerx, r.y + 4)


def _notificaciones(screen, r, dato, estado, fuerte) -> None:
    """Un sobre: rojo si hay algo sin leer."""
    hay = dato[0] != '0'
    color = M.ROJO if hay else PAPEL
    letra = PAPEL if hay else TINTA
    _hoja(screen, r, color, _SOMBRA, fuerte)
    pygame.draw.lines(screen, letra, False, [(r.x + 4, r.y + 4), (r.centerx, r.y + 74), (r.right - 5, r.y + 4)], 4)
    M.texto(screen, dato[0], (r.centerx, r.y + 122), 84, 'titulo', letra, 'center', r.width - 30)
    M.texto(screen, "sin leer" if hay else "Bandeja vacía", (r.centerx, r.y + 164), 18, 'negrita', letra, 'center', r.width - 20)
    M.texto(screen, "Notificaciones", (r.centerx, r.y + 188), 17, 'texto', letra, 'center', r.width - 20)


def _objetivos(screen, r, dato, estado, fuerte) -> None:
    """La confianza de la directiva, en una barra."""
    _hoja(screen, r, TINTA, _SOMBRA, fuerte)
    _titulo(screen, "Objetivos", (r.x + 18, r.y + 30), 200, PAPEL, 34)
    M.texto(screen, dato[0], (r.right - 18, r.y + 42), 72, 'titulo', M.ROJO_CLARO if dato[3] else PAPEL, 'midright')
    M.barra(screen, (r.x + 18, r.y + 72, r.width - 36, 14), int(dato[0]), 100, M.ROJO_CLARO if dato[3] else COLORES['oficina'][2], (70, 70, 70))
    M.texto(screen, dato[2][0][0] if dato[2] else dato[1], (r.x + 18, r.y + 108), 18, 'negrita', M.GRIS_CLARO, 'midleft', r.width - 36, 14)


def _contrato(screen, r, dato, estado, fuerte) -> None:
    """El contrato con su firma."""
    _hoja(screen, r, PAPEL, _SOMBRA, fuerte)
    _titulo(screen, "Mi contrato", (r.x + 16, r.y + 28), r.width - 32)
    _cifra(screen, dato, r.x + 16, r.y + 78, r.width - 32, 56)
    y = r.bottom - 26
    pygame.draw.line(screen, M.PISTA, (r.x + 16, y), (r.right - 16, y), 2)
    pts = [(r.x + 30 + i * 3, y - 8 - 12 * math.sin(i * .55) * math.cos(i * .13)) for i in range(38)]
    pygame.draw.aalines(screen, (26, 52, 140), False, pts)
    pygame.draw.lines(screen, (26, 52, 140), False, pts, 2)


def _ofertas_dt(screen, r, dato, estado, fuerte) -> None:
    hay = dato[0] != '0'
    _hoja(screen, r, NOTA, _SOMBRA, fuerte)
    _titulo(screen, "Ofertas DT", (r.x + 14, r.y + 34), r.width - 28)
    M.texto(screen, dato[0], (r.x + 14, r.y + 92), 84, 'titulo', M.ROJO if hay else TINTA, 'midleft', r.width - 28)
    M.texto(screen, dato[1] if hay else "El teléfono calla", (r.x + 14, r.bottom - 32), 17, 'negrita', TINTA, 'midleft', r.width - 26, 14)
    _chincheta(screen, r.centerx, r.y + 6, TINTA)


def _noticias(screen, r, dato, estado, fuerte) -> None:
    """La portada del periódico de hoy, con la foto de la última noticia."""
    from alpha_football import noticias as N
    from alpha_football.ui import noticias_visual as V
    _hoja(screen, r, (246, 242, 232), _SOMBRA, fuerte)
    _titulo(screen, "Noticias", (r.x + 16, r.y + 28), 200, px=44)
    n = int(dato[0])
    M.texto(screen, f"{n} sin leer" if n else "todo leído", (r.right - 16, r.y + 28), 18, 'negrita', M.ROJO if n else M.GRIS, 'midright')
    pygame.draw.rect(screen, TINTA, (r.x + 16, r.y + 50, r.width - 32, 4))
    vivas = N.activas(estado)
    if not vivas:
        M.texto(screen, "Hoy nadie ha metido", (r.x + 16, r.y + 120), 46, 'titulo', TINTA, 'midleft', r.width - 32)
        M.texto(screen, "la pata", (r.x + 16, r.y + 164), 46, 'titulo', TINTA, 'midleft', r.width - 32)
        M.texto(screen, "Vuelve cuando ruede el balón.", (r.x + 16, r.y + 216), 18, 'texto', M.GRIS, 'midleft', r.width - 32)
        return
    foto = pygame.Rect(r.x + 16, r.y + 64, r.width - 32, 148)
    screen.blit(V.foto(vivas[0], *foto.size), foto)
    V.titular_en(screen, vivas[0], pygame.Rect(r.x + 16, r.y + 218, r.width - 32, 66), 30, 2)


def _ficha(screen, r, titulo: str, dato, fuerte, color=PAPEL, letra=TINTA, sub: str = '') -> None:
    """Las cuatro fichas pequeñas de «El mundo»."""
    _hoja(screen, r, color, _SOMBRA, fuerte)
    _titulo(screen, titulo, (r.x + 14, r.y + 24), r.width - 28, letra, 26)
    M.texto(screen, dato[0], (r.x + 14, r.y + 62), 46, 'titulo', M.ROJO if dato[3] else letra, 'midleft', r.width - 90, 24)
    M.texto(screen, sub or dato[1], (r.x + 14, r.y + 96), 16, 'negrita', letra, 'midleft', r.width - 84, 14)


def _estadisticas(screen, r, dato, estado, fuerte) -> None:
    _ficha(screen, r, "Estadísticas", dato, fuerte)
    for i, h in enumerate((18, 30, 44)):
        pygame.draw.rect(screen, TINTA if i == 2 else M.PISTA, (r.right - 74 + i * 20, r.y + 82 - h, 16, h))


def _otras_ligas(screen, r, dato, estado, fuerte) -> None:
    _ficha(screen, r, "Otras ligas", dato, fuerte)
    c = (r.right - 44, r.y + 58)
    pygame.draw.circle(screen, (46, 104, 178), c, 26)
    for q in (pygame.Rect(c[0] - 26, c[1] - 26, 52, 52), pygame.Rect(c[0] - 11, c[1] - 26, 22, 52)):
        pygame.draw.ellipse(screen, PAPEL, q, 2)
    pygame.draw.line(screen, PAPEL, (c[0] - 25, c[1]), (c[0] + 25, c[1]), 2)


def _copa(screen, r, dato, estado, fuerte) -> None:
    from alpha_football.ui import copa_screen, trofeos
    _ficha(screen, r, "Copa internacional", dato, fuerte, TINTA, PAPEL)
    trofeos.trofeo(screen, copa_screen.copa_de_region(estado), (r.right - 36, r.y + 74), 58, 2)


def _copa_nacional(screen, r, dato, estado, fuerte) -> None:
    from alpha_football.ui import copas, trofeos
    _ficha(screen, r, "Copa nacional", dato, fuerte)
    trofeos.trofeo(screen, copas.codigo('nac', getattr(estado.get('liga'), 'tipo', '')), (r.right - 36, r.y + 74), 58)


def _carrera(screen, r, dato, estado, fuerte) -> None:
    """Tus títulos, en negro y con el trofeo."""
    from alpha_football.ui import copas, trofeos
    _hoja(screen, r, TINTA, _SOMBRA, fuerte)
    titulos = sum(int(v) for k, v in dato[2][:3])
    trofeos.trofeo(screen, copas.codigo('liga', getattr(estado.get('liga'), 'tipo', '')), (r.right - 38, r.y + 84), 74, 2)
    _titulo(screen, "Historial", (r.x + 14, r.y + 28), r.width - 26, PAPEL)
    M.texto(screen, titulos, (r.x + 14, r.y + 82), 68, 'titulo', PAPEL, 'midleft', 62)
    M.texto(screen, f"{'título' if titulos == 1 else 'títulos'}, temp. {dato[0]}", (r.x + 14, r.y + 130), 16, 'negrita', M.GRIS_CLARO, 'midleft', r.width - 24, 14)


def _club(screen, r, dato, estado, fuerte) -> None:
    """El escalón del club sobre sus cinco columnas; la más floja, en rojo."""
    _hoja(screen, r, PAPEL, _SOMBRA, fuerte)
    losa = pygame.Rect(r.x + 12, r.y + 56, r.width - 24, 30)
    _titulo(screen, "El club", (r.x + 14, r.y + 30), 120)
    M.texto(screen, dato[0], (r.right - 14, r.y + 31), 44, 'titulo', M.ROJO if dato[3] else TINTA, 'midright')
    pygame.draw.rect(screen, TINTA, losa)
    M.texto(screen, dato[1], (losa.centerx, losa.centery + 1), 21, 'negrita', PAPEL, 'center', losa.width - 12)
    base, flojo = r.bottom - 12, dato[2][5][1]
    pygame.draw.rect(screen, TINTA, (losa.x, base, losa.width, 4))
    for i, (nombre, valor) in enumerate(dato[2][:5]):
        x, alto = losa.x + 6 + i * 38, max(3, round((base - losa.bottom - 4) * float(valor) / 100))
        pygame.draw.rect(screen, M.TONO, (x, losa.bottom, 24, base - losa.bottom))
        pygame.draw.rect(screen, M.ROJO if nombre == flojo else TINTA, (x, base - alto, 24, alto))


def _album(screen, r, dato, estado, fuerte) -> None:
    """Tres estampas de los tuyos."""
    from alpha_football.ui import laminas
    mi = estado['mi_equipo']
    _hoja(screen, r, (34, 122, 104), _SOMBRA, fuerte)
    _titulo(screen, "Álbum del club", (r.x + 14, r.y + 26), r.width - 28, PAPEL)
    for i, j in enumerate(_mejores(mi)):
        q = pygame.Rect(r.x + 12 + i * 64, r.y + 54 + i % 2 * 12, 60, 84)
        pygame.draw.rect(screen, PAPEL, q)
        screen.blit(laminas.retrato(_persona(j, mi), q.w - 8, q.h - 8, E.color_de(mi)), (q.x + 4, q.y + 4))
    M.texto(screen, f"{dato[0]} {dato[1]}", (r.x + 14, r.bottom - 24), 17, 'negrita', PAPEL, 'midleft', r.width - 28, 14)


def _momentos(screen, r, dato, estado, fuerte) -> None:
    """Una foto instantánea."""
    _hoja(screen, r, PAPEL, _SOMBRA, fuerte)
    _escena(screen, pygame.Rect(r.x + 9, r.y + 12, r.width - 18, 118), estado, 'momentos_screen', (52, 24, 74))
    _titulo(screen, "Momentos", (r.x + 12, r.y + 152), r.width - 24)
    M.texto(screen, "1 guardado" if dato[0] == '1' else f"{dato[0]} guardados", (r.x + 12, r.y + 180), 17, 'negrita', M.GRIS, 'midleft', r.width - 24, 14)
    _chincheta(screen, r.centerx, r.y + 4)


def _historias(screen, r, dato, estado, fuerte) -> None:
    """El libro abierto."""
    pygame.draw.rect(screen, (122, 30, 44), r.move(5, 6))
    pygame.draw.rect(screen, (122, 30, 44), r)
    izq = pygame.Rect(r.x + 10, r.y + 10, r.width // 2 - 11, r.height - 20)
    der = izq.move(izq.width + 2, 0)
    for q in (izq, der):
        pygame.draw.rect(screen, (246, 242, 232), q)
    _titulo(screen, "Historias", (izq.x + 14, izq.y + 28), izq.width - 24, px=36)
    vividas, _de, total = str(dato[0]).partition(' de ')
    d = M.texto(screen, vividas, (izq.x + 14, izq.y + 86), 76, 'titulo', M.ROJO if dato[3] else TINTA, 'midleft')
    M.texto(screen, f"de {total}", (d.right + 10, izq.y + 98), 20, 'negrita', M.GRIS, 'midleft')
    ls, px = M.lineas_que_caben(dato[2][0][0], der.width - 30, 26, 'titulo', 3, 18)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (der.x + 16, der.y + 32 + i * (px + 2)), px, 'titulo', TINTA, 'midleft')
    M.texto(screen, dato[2][0][1] or "Aún en blanco", (der.x + 16, der.bottom - 24), 16, 'texto', M.GRIS, 'midleft', der.width - 28)
    if fuerte:
        pygame.draw.rect(screen, TINTA, r, 4)


# ════════════════════════════════════════════════════════════ Finanzas
def serie_caja(estado: dict) -> list:
    """El saldo tras cada movimiento de la temporada, del primero a hoy (reconstruido desde el saldo de ahora)."""
    from alpha_football import finanzas
    temporada, saldo = int(estado.get('temporada', 1) or 1), int(estado['mi_equipo'].balance)
    puntos = [saldo]
    for t in finanzas.transacciones(estado):
        if int(t.get('temporada', 0) or 0) != temporada:
            break
        saldo -= int(t.get('importe', 0) or 0)
        puntos.append(saldo)
    return puntos[::-1]


def _grafica(screen, r: pygame.Rect, estado: dict, c: dict) -> None:
    """La caja de la temporada en tinta; lo que falta, punteado hasta el cierre. Bajo cero, en rojo."""
    from alpha_football.ui import finanzas_comun as FC
    serie = serie_caja(estado)
    if len(serie) == 1:
        serie = serie * 2
    n = max(1, c['jugados'] + c['restantes'])
    hoy = r.x + round((r.width - 96) * max(.16, min(1.0, c['jugados'] / n)))
    fin = r.right - 96
    alto, bajo = max(*serie, c['proyeccion'], c['minimo'], 0), min(*serie, c['proyeccion'], c['minimo'], 0)
    alto += (alto - bajo or 1) * .08

    def y(v):
        return round(r.bottom - (v - bajo) / (alto - bajo or 1) * r.height)
    pts = [(r.x + (hoy - r.x) * i / (len(serie) - 1), y(v)) for i, v in enumerate(serie)]
    cero = y(0)
    M.poligono(screen, [(r.x, cero), *pts, (hoy, cero)], (232, 168, 138))
    pygame.draw.line(screen, TINTA, (r.x, cero), (r.right, cero), 3)
    if c['minimo'] > 0:
        for x in range(r.x, fin, 14):
            pygame.draw.line(screen, M.ROJO, (x, y(c['minimo'])), (x + 7, y(c['minimo'])), 2)
        M.texto(screen, "mínimo", (fin + 8, y(c['minimo'])), 16, 'negrita', M.ROJO, 'midleft', 88)
    malo = c['proyeccion'] < c['minimo']
    if fin - hoy > 8:
        for i in range(0, 24, 2):
            a, b = i / 24, (i + 1) / 24
            pygame.draw.line(screen, M.ROJO if malo else TINTA, (hoy + (fin - hoy) * a, y(serie[-1] + (c['proyeccion'] - serie[-1]) * a)),
                             (hoy + (fin - hoy) * b, y(serie[-1] + (c['proyeccion'] - serie[-1]) * b)), 4)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        pygame.draw.line(screen, TINTA, (x0, y0), (x1, y1), 6)
    pygame.draw.circle(screen, TINTA, pts[-1], 11)
    pygame.draw.circle(screen, PAPEL, pts[-1], 5)
    pygame.draw.circle(screen, M.ROJO if malo else TINTA, (fin, y(c['proyeccion'])), 7)
    M.texto(screen, "hoy", (pts[-1][0] + 14, pts[-1][1] + (24 if c['proyeccion'] >= serie[-1] else -24)), 18, 'negrita', TINTA, 'midleft')
    yc = y(c['proyeccion'])
    if c['minimo'] > 0 and abs(yc - y(c['minimo'])) < 18:
        yc = y(c['minimo']) - 18 if yc <= y(c['minimo']) else y(c['minimo']) + 18
    M.texto(screen, "al cierre", (fin + 12, yc), 16, 'negrita', M.ROJO if malo else TINTA, 'midleft', 84)


def _resumen(screen, r, dato, estado, fuerte) -> None:
    from alpha_football.ui import finanzas_comun as FC
    marco, r = r, pygame.Rect(r.x + 16, r.y, r.width - 32, r.height - 8)
    pygame.draw.rect(screen, (255, 234, 220), marco)
    c = FC.cuentas(estado)
    nivel, titular, porque = FC.veredicto(estado, c)
    que = FC.alertas(estado, c)[0][0]
    pygame.draw.rect(screen, TINTA, (marco.x, marco.y, marco.width, 8))
    M.texto(screen, titular, (r.x, r.y + 42), 54, 'titulo', TINTA if nivel == 'bien' else M.ROJO, 'midleft', r.width, 30)
    M.texto(screen, porque if nivel != 'bien' else que, (r.x, r.y + 82), 19, 'negrita', (92, 58, 42), 'midleft', r.width, 14)
    _grafica(screen, pygame.Rect(r.x, r.y + 118, r.width, 320), estado, c)
    y = r.bottom - 62
    M.texto(screen, "En caja", (r.x, y - 50), 19, 'negrita', (92, 58, 42), 'midleft')
    M.texto(screen, FC.dinero(c['saldo']), (r.x - 2, y + 16), 100, 'titulo', M.ROJO if c['saldo'] < 0 else TINTA, 'midleft', 400, 60)
    for x, rotulo, v, malo in ((r.x + 424, "Puedes gastar hoy", c['gastable'], not c['gastable']),
                               (r.x + 606, "Al cierre", c['proyeccion'], c['proyeccion'] < c['minimo'])):
        M.texto(screen, rotulo, (x, y - 14), 18, 'negrita', (92, 58, 42), 'midleft', 176)
        M.texto(screen, FC.dinero(v), (x, y + 22), 50, 'titulo', M.ROJO if malo else TINTA, 'midleft', 162, 30)
    if fuerte:
        pygame.draw.rect(screen, TINTA, marco, 4)


def _contratos(screen, r, dato, estado, fuerte) -> None:
    """Cuántos contratos hay de un año, de dos y de más."""
    _hoja(screen, r, TINTA, fuerte=fuerte)
    _titulo(screen, "Contratos", (r.x + 20, r.y + 36), 200, PAPEL, 40)
    M.texto(screen, dato[0], (r.x + 20, r.y + 102), 92, 'titulo', M.ROJO_CLARO if dato[3] else PAPEL, 'midleft', 120)
    an = M.fuente(92, 'titulo').size(dato[0])[0]
    M.texto(screen, dato[1], (r.x + 34 + an, r.y + 112), 20, 'negrita', PAPEL, 'midleft', r.width - an - 50)
    anios = [int(getattr(j, 'contrato_anios', 2) or 2) for j in estado['mi_equipo'].jugadores]
    grupos = [("1 año", sum(a <= 1 for a in anios)), ("2 años", sum(a == 2 for a in anios)), ("3 o más", sum(a >= 3 for a in anios))]
    tope = max(1, *(n for _t, n in grupos))
    for i, (t, n) in enumerate(grupos):
        y = r.y + 174 + i * 38
        M.texto(screen, t, (r.x + 20, y), 18, 'negrita', M.GRIS_CLARO, 'midleft', 70)
        b = pygame.Rect(r.x + 96, y - 12, max(4, (r.width - 160) * n // tope), 24)
        pygame.draw.rect(screen, M.ROJO_CLARO if i == 0 else COLORES['finanzas'][0], b)
        M.texto(screen, n, (b.right + 10, y + 1), 20, 'negrita', PAPEL, 'midleft')


def _patrocinios(screen, r, dato, estado, fuerte) -> None:
    """Tus marcas, con su logo."""
    from alpha_football import patrocinios as P
    from alpha_football.ui import logos_marcas
    _hoja(screen, r, fuerte=fuerte)
    _titulo(screen, "Patrocinios", (r.x + 20, r.y + 36), 220, px=40)
    _cifra(screen, dato, r.x + 20, r.y + 92, r.width - 40, 68)
    d = P.datos(estado)
    n = len(d['ofertas'])
    if n:
        M.etiqueta(screen, "1 oferta" if n == 1 else f"{n} ofertas", (r.right - 20, r.y + 24), 17, M.ROJO, 'topright')
    lista = list(d['contratos'].items())[:3]
    w = (r.width - 40 - 24) // 3
    for i, (esp, c) in enumerate(lista):
        q = pygame.Rect(r.x + 20 + i * (w + 12), r.bottom - 124, w, 74)
        pygame.draw.rect(screen, (244, 238, 234) if c else (232, 224, 218), q)
        if c:
            screen.blit(logos_marcas.logo(c['marca'], w - 20, 54), (q.x + 10, q.y + 10))
        else:
            M.texto(screen, "Libre", q.center, 28, 'titulo', M.ROJO, 'center')
        M.texto(screen, esp.title(), (q.centerx, q.bottom + 18), 16, 'texto', M.GRIS, 'center', w)


# ════════════════════════════════════════════════════════════ entrada
DIBUJOS = {
    'team_screen': _formacion, 'plantilla_screen': _plantilla, 'calendario_screen': _calendario, 'entrenamiento': _entrenamiento,
    'cantera_screen': _cantera, 'ciudad_screen': _ciudad,
    'buscador_screen': _negociar, 'ofertas_screen': _ofertas, 'mira_screen': _mira, 'ojeador_screen': _ojeador,
    'historial_pases_screen': _historial,
    'tecnico_screen': _tecnico, 'notificaciones_screen': _notificaciones, 'objetivos_screen': _objetivos, 'contrato_dt_screen': _contrato,
    'ofertas_dt_screen': _ofertas_dt, 'noticias_screen': _noticias, 'stats_screen': _estadisticas, 'otras_ligas_screen': _otras_ligas,
    'copa_screen': _copa, 'copa_nacional_screen': _copa_nacional, 'career_screen': _carrera, 'album_screen': _album,
    'momentos_screen': _momentos, 'libro_screen': _historias, 'crecimiento_screen': _club,
    'finanzas_screen': _resumen, 'contratos': _contratos, 'patrocinios_screen': _patrocinios,
}


def dibujar(screen, tab: str, destino: str, titulo: str, sub: str, dato: Optional[tuple], estado: dict, fuerte: bool,
            pendientes: int = 0) -> None:
    """Una tarjeta. Si su dibujo falla o no hay dato, una hoja sencilla con el título."""
    r = RECTS[tab][destino]
    try:
        if dato is None:
            raise ValueError("sin dato")
        DIBUJOS[destino](screen, r, dato, estado, fuerte)
    except Exception as e:
        logger.error(f"No se pudo dibujar la tarjeta {destino}: {e}", exc_info=dato is not None)
        _hoja(screen, r, fuerte=fuerte)
        _titulo(screen, titulo.capitalize(), (r.x + 14, r.y + 28), r.width - 28)
        M.parrafo(screen, sub, (r.x + 14, r.y + 56, r.width - 28, r.height - 60), 17, color=M.GRIS)
    if pendientes and destino not in YA_CUENTAN:
        M.punto(screen, (r.right - 8, r.y + 6), pendientes)


def alistar(estado: dict) -> None:
    """Desde Inicio, deja hecho en el hilo de dibujo lo pesado de Dirección y Oficina: se abren sin tirón."""
    from alpha_football import identidad, tecnico
    from alpha_football.ui import laminas, tecnico_screen, vinetas
    mi = estado['mi_equipo']
    alin = getattr(mi, 'alineacion_activa', None) or estado.get('alineacion_activa')
    idx = tuple(getattr(alin, 'titulares', None) or [])[:11]
    clave = (mi.nombre, len(mi.jugadores), idx)
    if estado.get('_hub_alistado') == clave:
        return
    estado['_hub_alistado'] = clave
    numeros, color = dict(identidad.dorsales(mi)), E.color_de(mi)
    once = [mi.jugadores[i] for i in idx if 0 <= i < len(mi.jugadores)]
    cara = tecnico.ficha(estado)
    trabajos = [lambda: M.capa(('corcho', (1280, 720)), lambda: _corcho((1280, 720))),
                lambda: tecnico_screen.cara(cara, 156, 138)]
    trabajos += [lambda j=j: camiseta.camiseta(mi, 56, numeros.get(j.id)) for j in once]
    trabajos += [lambda p=_persona(j, mi): laminas.retrato(p, 52, 76, color) for j in _mejores(mi)]
    from alpha_football import patrocinios
    from alpha_football.ui import logos_marcas
    trabajos += [lambda m=c['marca']: logos_marcas.logo(m, 97, 54) for c in patrocinios.datos(estado)['contratos'].values() if c]
    trabajos.append(lambda: [M.fuente(px, 'titulo').size("Alpha 0") for px in range(24, 105, 2)])
    for destino, tam in TAMANOS.items():
        E.preparar(_dibujo(estado, destino)[0], tam, _dibujo(estado, destino)[1], 5)
    for i, t in enumerate(trabajos):
        vinetas.encargar(('sección', clave, i), t, 4)


def adorno(screen, tab: str) -> None:
    """Lo que acompaña a las tarjetas."""
    if tab == 'oficina':
        _cintas(screen)
