# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Álbum del club. OFICINA > ÁLBUM DEL CLUB.
Tres pestañas: LEYENDAS (seis podios), JUGADORES (todos los que has tenido, con orden y filtros) y
POR TEMPORADA (la tira de años, la figura, tu mejor once, cómo te fue, los mejores y los movimientos). Al elegir a alguien se abre su FICHA.
Teclado: 1 2 3 o Tab pestaña · ↑ ↓ RePág AvPág jugador · Enter ficha · F filtro · C club · S orden ·
← → año o jugador · Esc volver. Los datos salen de alpha_football/album.py.
"""
from __future__ import annotations

import logging
from types import SimpleNamespace
from typing import Optional

import pygame

from alpha_football import album as A
from alpha_football.ui import manga as M, navegacion, personajes as P
from alpha_football.ui.theme import draw_gradient_bg

logger = logging.getLogger(__name__)

TABS = (('leyendas', "LEYENDAS"), ('jugadores', "JUGADORES"), ('temporadas', "POR TEMPORADA"))
R_CONTENIDO = pygame.Rect(20, 112, 1240, 578)
FILTROS = (('todos', "Todos"), ('siguen', "Siguen"), ('fueron', "Se fueron"), ('cantera', "De la cantera"))
# columnas ordenables: (clave del resumen, título, centro x)
ORDENES = (('temporadas', "Temps.", 500), ('pj', "Partidos", 578), ('g', "Goles", 658), ('a', "Asist.", 728),
           ('titulos', "Títulos", 800), ('crecio', "Creció", 874))
R_TABLA = pygame.Rect(20, 156, 1240, 534)
ALTO_CAB = 30
ALTO_FILA = 42
FILAS = 12
FILAS_FICHA = 6
PODIOS = (('g', "Máximo goleador", "goles"), ('a', "Máximo asistidor", "asistencias"),
          ('pj', "Más partidos", "partidos"), ('titulos', "Más títulos", "títulos"),
          ('crecio', "El que más creció", "puntos de media"), ('venta', "Mejor venta", "a caja"))
R_ANIO_ANT = pygame.Rect(20, 114, 44, 54)
R_ANIO_SIG = pygame.Rect(1216, 114, 44, 54)
ANIOS_TIRA = 9
R_FIGURA = pygame.Rect(20, 180, 344, 510)
R_ONCE = pygame.Rect(376, 180, 506, 510)
R_CAMPANA = pygame.Rect(894, 180, 366, 170)
R_MEJORES = pygame.Rect(894, 360, 366, 177)
R_MOVIMIENTOS = pygame.Rect(894, 547, 366, 143)
R_PERFIL = pygame.Rect(20, 64, 396, 626)
R_CURVA = pygame.Rect(430, 64, 830, 230)
R_TEMPS = pygame.Rect(430, 304, 830, 220)
R_VITRINA = pygame.Rect(430, 534, 830, 100)
R_ANTERIOR = pygame.Rect(430, 646, 180, 44)
R_SIGUIENTE = pygame.Rect(624, 646, 180, 44)
R_CERRAR = pygame.Rect(1040, 646, 220, 44)
VIGENCIA_MS = 1000


def rect_tab(i: int) -> pygame.Rect:
    return pygame.Rect(20 + i * 214, 64, 204, 40)


def rect_filtro(i: int) -> pygame.Rect:
    return pygame.Rect(20 + i * 168, 112, 158, 36)


R_CLUB = pygame.Rect(692, 112, 330, 36)


def rect_orden(i: int) -> pygame.Rect:
    return pygame.Rect(ORDENES[i][2] - 37, R_TABLA.y, 74, ALTO_CAB)


def rect_fila(i: int) -> pygame.Rect:
    return pygame.Rect(R_TABLA.x + 3, R_TABLA.y + ALTO_CAB + i * ALTO_FILA, R_TABLA.width - 16, ALTO_FILA)


def rect_podio(i: int) -> pygame.Rect:
    ancho, alto = (R_CONTENIDO.width - 28) // 3, (R_CONTENIDO.height - 14) // 2
    return pygame.Rect(R_CONTENIDO.x + (i % 3) * (ancho + 14), R_CONTENIDO.y + (i // 3) * (alto + 14), ancho, alto)


# ════════════════════════════════════════════════════════════ datos
def _datos(estado: dict) -> dict:
    """Jugadores del álbum y dónde está cada uno; se rehace como mucho una vez por segundo."""
    cache, ahora = estado.get('_album_vista'), pygame.time.get_ticks()
    clave = (id(estado.get('mi_equipo')), estado.get('temporada'))
    if cache and cache['clave'] == clave and ahora - cache['t'] < VIGENCIA_MS:
        return cache
    lista = A.jugadores(estado)
    cache = estado['_album_vista'] = {'clave': clave, 't': ahora, 'lista': lista, 'mundo': A.indice_mundo(estado),
                                      'por_clave': {x[0]: x for x in lista},
                                      'anios': A.temporadas_con_partidos(lista),
                                      'clubes': sorted({c for _k, _f, r in lista for c in r['clubes']})}
    return cache


def filtrados(estado: dict) -> list:
    """La lista de la pestaña JUGADORES, con su filtro, su club y su orden."""
    datos = _datos(estado)
    filtro, club = estado.get('album_filtro') or 'todos', estado.get('album_club')
    orden, desc = estado.get('album_orden') or ('g', True)

    def pasa(x):
        _k, f, r = x
        if club and club not in r['clubes']:
            return False
        return {'siguen': r['sigue'], 'fueron': not r['sigue'], 'cantera': f.get('como') == 'cantera'}.get(filtro, True)
    lista = sorted((x for x in datos['lista'] if pasa(x)), key=lambda x: (-x[2]['pj'], x[1]['n']))
    return sorted(lista, key=lambda x: x[2][orden], reverse=desc)


def podio(lista: list, clave: str) -> list:
    """Los tres primeros en `clave` (solo los que tienen algo)."""
    return sorted((x for x in lista if x[2][clave] > 0), key=lambda x: (-x[2][clave], x[2]['pj'], x[1]['n']))[:3]


def _valor(clave: str, v) -> str:
    return A.plata(v) if clave == 'venta' else f"+{v}" if clave == 'crecio' else str(v)


def _anio(estado: dict, t: int) -> str:
    from alpha_football.noticias import nombre_temporada
    return nombre_temporada(estado, t)


# ════════════════════════════════════════════════════════════ figuras
def _club_de(estado: dict, f: dict) -> str:
    """El club con el que se le recuerda: el tuyo de ahora o el último en que jugó contigo."""
    if f.get('sale') is None:
        return getattr(estado.get('mi_equipo'), 'nombre', '')
    todas = A.filas(f)
    return todas[-1][1] if todas else (estado.get('datos_carrera') or {}).get('album', {}).get('club', '')


def _busto(screen, estado: dict, clave: str, f: dict, alto: int, **donde) -> pygame.Rect:
    vivo = _datos(estado)['mundo'].get(f['n'])
    try:
        ident = int(clave.split('|')[0])
    except ValueError:
        ident = 0
    j = vivo[0] if vivo and (not ident or vivo[0].id == ident) else SimpleNamespace(id=ident, nombre_completo=f['n'])
    salto = ((estado.get('datos_carrera') or {}).get('caras_salto') or {}).get(str(j.id), 0)
    s = P.busto(j, _club_de(estado, f), alto, int(salto or 0))
    r = s.get_rect(**donde)
    screen.blit(s, r)
    return r


def _insignia(screen, estado: dict, club: str, centro: tuple, alto: int = 30) -> None:
    if club:
        M.insignia(screen, SimpleNamespace(nombre=club), centro, alto)


def _donde(estado: dict, f: dict) -> tuple:
    """(jugador, club) donde está hoy, o (None, '') si ya no está en el juego."""
    if f.get('sale') and f['sale'][3] == 'retiro':
        return None, ''
    return _datos(estado)['mundo'].get(f['n'], (None, ''))


def abrir_ficha(estado: dict, clave: str) -> None:
    estado['album_ficha'], estado['album_ficha_scroll'] = clave, 0


# ════════════════════════════════════════════════════════════ dibujo: leyendas
def _blancos_leyendas(lista: list) -> list:
    """[(rect, clave)] de todo lo pulsable en los podios."""
    out = []
    for i, (campo, _t, _u) in enumerate(PODIOS):
        r = rect_podio(i)
        for n, (k, _f, _r) in enumerate(podio(lista, campo)):
            if n == 0:
                out.append((pygame.Rect(r.x + 3, r.y + 39, r.width - 6, r.height - 101), k))
            else:
                out.append((pygame.Rect(r.x + 3, r.bottom - 60 + (n - 1) * 28, r.width - 6, 28), k))
    return out


def _dibujar_leyendas(screen, estado: dict, mouse_pos) -> None:
    lista = _datos(estado)['lista']
    if not A.hay_historia(lista):
        M.vineta(screen, R_CONTENIDO)
        M.vacio(screen, R_CONTENIDO, 'copa', "El álbum está en blanco. Ni una estampa pegada.",
                "Juega unos partidos: las leyendas no nacen en la pretemporada.")
        return
    for i, (campo, titulo, unidad) in enumerate(PODIOS):
        r = rect_podio(i)
        M.vineta(screen, r)
        y = M.titulo_bloque(screen, r, titulo)
        tres = podio(lista, campo)
        if not tres:
            M.vacio(screen, (r.x, y, r.width, r.bottom - y), 'dormido', "Puesto vacante.")
            continue
        k, f, res = tres[0]
        zona = pygame.Rect(r.x + 3, y, r.width - 6, r.bottom - 62 - y)
        if zona.collidepoint(mouse_pos):
            pygame.draw.rect(screen, M.TONO, zona)
        navegacion.registrar(zona, f['n'])
        cromo = pygame.Rect(r.x + 3, y, 160, zona.bottom - y + 1)          # la estampa: su color de fondo, como en POR TEMPORADA
        antes = screen.get_clip()
        screen.set_clip(cromo.clip(antes))
        pygame.draw.rect(screen, P.colores(_club_de(estado, f))[0], cromo)
        M.velocidad(screen, cromo, (80, cromo.height // 2), semilla=i + 1, color=M.PAPEL)
        _busto(screen, estado, k, f, zona.height - 6, midbottom=(cromo.centerx, zona.bottom))
        screen.set_clip(antes)
        pygame.draw.line(screen, M.TINTA, (cromo.right, y), (cromo.right, zona.bottom), 3)
        x = r.x + 178
        ancho = r.right - x - 12
        M.texto(screen, f['n'], (x, y + 24), 22, 'negrita', ancla='midleft', ancho=ancho, minimo=15)
        d = M.texto(screen, _valor(campo, res[campo]), (x, y + 74), 58, 'titulo', ancla='midleft', ancho=ancho)
        M.texto(screen, unidad, (x, d.bottom + 10), 17, 'negrita', ancla='midleft', ancho=ancho)
        _insignia(screen, estado, _club_de(estado, f), (x + 12, zona.bottom - 22), 28)
        M.texto(screen, "Sigue contigo" if res['sigue'] else "Ya no está", (x + 32, zona.bottom - 22), 15,
                color=M.GRIS, ancla='midleft', ancho=ancho - 32)
        pygame.draw.line(screen, M.TINTA, (r.x, r.bottom - 61), (r.right - 1, r.bottom - 61), 2)
        for n, (k2, f2, r2) in enumerate(tres[1:], 1):
            fr = pygame.Rect(r.x + 3, r.bottom - 60 + (n - 1) * 28, r.width - 6, 28)
            if fr.collidepoint(mouse_pos):
                pygame.draw.rect(screen, M.TONO, fr)
            navegacion.registrar(fr, f2['n'])
            v = M.texto(screen, _valor(campo, r2[campo]), (fr.right - 12, fr.centery), 18, 'negrita', ancla='midright')
            M.texto(screen, f"{n + 1}º  {f2['n']}", (fr.x + 12, fr.centery), 17, ancla='midleft',
                    ancho=v.x - fr.x - 24)


# ════════════════════════════════════════════════════════════ dibujo: jugadores
def _dibujar_jugadores(screen, estado: dict, mouse_pos) -> None:
    lista = filtrados(estado)
    filtro = estado.get('album_filtro') or 'todos'
    for i, (clave, t) in enumerate(FILTROS):
        r = rect_filtro(i)
        M.boton(screen, r, t, r.collidepoint(mouse_pos), marcado=clave == filtro, px=17)
    club = estado.get('album_club')
    M.boton(screen, R_CLUB, f"Club: {club or 'todos'}", R_CLUB.collidepoint(mouse_pos), marcado=bool(club), px=17)
    total = len(lista)
    M.texto(screen, f"{total} jugador" + ("" if total == 1 else "es"), (R_TABLA.right - 2, R_CLUB.centery), 18,
            'negrita', ancla='midright')

    sel = max(0, min(int(estado.get('album_sel', 0) or 0), total - 1))
    scroll = max(0, min(int(estado.get('album_scroll', 0) or 0), max(0, total - FILAS)))
    estado['album_sel'], estado['album_scroll'] = sel, scroll
    M.vineta(screen, R_TABLA)
    orden, desc = estado.get('album_orden') or ('g', True)
    columnas = [("Jugador", 84, 'midleft'), ("Pos.", 436, 'center')]
    columnas += [(t, x, 'center') for _c, t, x in ORDENES] + [("Dónde acabó", 924, 'midleft')]
    M.encabezados(screen, (R_TABLA.x, R_TABLA.y, R_TABLA.width, ALTO_CAB), columnas,
                  2 + [c for c, _t, _x in ORDENES].index(orden), desc)
    for i, (_c, t, _x) in enumerate(ORDENES):
        navegacion.registrar(rect_orden(i), t)
    if not lista:
        M.vacio(screen, (R_TABLA.x, R_TABLA.y + ALTO_CAB, R_TABLA.width, R_TABLA.height - ALTO_CAB), 'lupa',
                "Nadie cumple con ese filtro.", "Prueba con «Todos».")
    for i, (k, f, r) in enumerate(lista[scroll:scroll + FILAS]):
        idx = scroll + i
        fr = rect_fila(i)
        color, gris = M.franja(screen, fr, idx, idx == sel, fr.collidepoint(mouse_pos))
        navegacion.fila(fr, 'album', idx, sel, total, al_enfocar=lambda n=idx: estado.__setitem__('album_sel', n))
        yc = fr.centery
        pygame.draw.rect(screen, M.PAPEL, (fr.x + 12, fr.y + 2, 40, fr.height - 3))
        _busto(screen, estado, k, f, fr.height - 4, midbottom=(fr.x + 32, fr.bottom - 1))
        M.texto(screen, f['n'], (84, yc - 8), 19, 'negrita', color, 'midleft', 320, minimo=15)
        M.texto(screen, A.como_llego(f), (84, yc + 12), 14, 'texto', gris, 'midleft', 320)
        M.texto(screen, f.get('pos', ''), (436, yc), 17, color=color, ancla='center')
        for campo, _t, x in ORDENES:
            M.texto(screen, _valor(campo, r[campo]) if campo != 'crecio' or r[campo] > 0 else str(r[campo]), (x, yc),
                    19, 'negrita' if campo == orden else 'texto', color, 'center')
        M.texto(screen, A.como_se_fue(f), (924, yc), 16, color=color, ancla='midleft', ancho=fr.right - 936, minimo=14)
    M.deslizador(screen, (R_TABLA.right - 10, R_TABLA.y + ALTO_CAB, 6, FILAS * ALTO_FILA), scroll, FILAS, total)


# ════════════════════════════════════════════════════════════ dibujo: por temporada
def _anio_elegido(estado: dict) -> Optional[int]:
    anios = _datos(estado)['anios']
    if not anios:
        return None
    t = estado.get('album_anio')
    return t if t in anios else anios[-1]


def _mover_anio(estado: dict, paso: int) -> None:
    anios, t = _datos(estado)['anios'], _anio_elegido(estado)
    if t is not None:
        estado['album_anio'] = anios[max(0, min(len(anios) - 1, anios.index(t) + paso))]


def rects_once() -> list:
    """[(posición, rect)] de las once casillas sobre la cancha, de la delantera al portero."""
    out = []
    for fila, (pos, n) in enumerate((('DEL', 3), ('MED', 3), ('DEF', 4), ('POR', 1))):
        ancho, alto = 118, 112
        paso = ancho + (4 if n == 4 else 34)
        x0 = R_ONCE.centerx - (paso * (n - 1) + ancho) // 2
        baja = 10 if n == 3 else 0
        out += [(pos, pygame.Rect(x0 + i * paso, R_ONCE.y + 42 + fila * 115 + (baja if i == 1 else 0), ancho, alto))
                for i in range(n)]
    return out


def _casillas(estado: dict) -> list:
    """[(rect, (clave, ficha, fila) o None, posición)] del once del año elegido."""
    once, _fig = A.anuario(_datos(estado)['lista'], _anio_elegido(estado) or 0)
    usados = {pos: 0 for pos, _n in A.ONCE}
    out = []
    for pos, r in rects_once():
        n = usados[pos]
        usados[pos] += 1
        out.append((r, once[pos][n] if n < len(once[pos]) else None, pos))
    return out


def _tira(estado: dict) -> list:
    """[(temporada, rect)] de los años visibles en la tira; el elegido siempre entra."""
    anios, t = _datos(estado)['anios'], _anio_elegido(estado)
    if t is None:
        return []
    desde = max(0, min(anios.index(t) - ANIOS_TIRA // 2, len(anios) - ANIOS_TIRA))
    ancho = (R_ANIO_SIG.x - R_ANIO_ANT.right - 8) // ANIOS_TIRA
    return [(a, pygame.Rect(R_ANIO_ANT.right + 8 + i * ancho, R_ANIO_ANT.y, ancho - 8, R_ANIO_ANT.height))
            for i, a in enumerate(anios[desde:desde + ANIOS_TIRA])]


def _mejores(estado: dict) -> list:
    """[(rect, título, valor, (clave, ficha, fila))] de los que mandaron en cada cosa ese año."""
    del_anio = A.del_anio(_datos(estado)['lista'], _anio_elegido(estado) or 0)
    out = []
    for campo, titulo, uno, varios in (('g', "Goleador", "gol", "goles"), ('a', "Asistidor", "asist.", "asist."),
                                       ('v', "Vallas", "valla", "vallas"), ('pj', "El fijo", "PJ", "PJ")):
        quien = max((x for x in del_anio if x[2][campo] > 0), key=lambda x: (x[2][campo], x[2]['puntos']), default=None)
        if quien:
            n = int(quien[2][campo])
            r = pygame.Rect(R_MEJORES.x + 3, R_MEJORES.y + 34 + len(out) * 35, R_MEJORES.width - 6, 35)
            out.append((r, titulo, f"{n} {uno if n == 1 else varios}", quien))
    return out


def _dibujar_tira(screen, estado: dict, t: int, mouse_pos) -> None:
    datos, actual = _datos(estado), int(estado.get('temporada', 1) or 1)
    anios = datos['anios']
    M.boton(screen, R_ANIO_ANT, "<", R_ANIO_ANT.collidepoint(mouse_pos), activo=t != anios[0])
    M.boton(screen, R_ANIO_SIG, ">", R_ANIO_SIG.collidepoint(mouse_pos), activo=t != anios[-1])
    for a, r in _tira(estado):
        c = A.campana(estado, datos['lista'], a)
        elegido = a == t
        color = M.PAPEL if elegido else M.TINTA
        pygame.draw.rect(screen, M.TINTA if elegido else M.TONO if r.collidepoint(mouse_pos) else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 2)
        navegacion.registrar(r, _anio(estado, a))
        M.texto(screen, _anio(estado, a), (r.x + 12, r.y + 17), 17, 'negrita', color, 'midleft', r.width - 20)
        pie = "En curso" if a == actual else f"{c['pos']}.º puesto" if c['pos'] else "Sin tabla"
        M.texto(screen, pie, (r.x + 12, r.y + 38), 14, 'texto', color, 'midleft', r.width - 20)
        if c['titulos']:                       # la cinta roja: ese año se ganó algo
            pygame.draw.rect(screen, M.ROJO, (r.x, r.bottom - 6, r.width, 6))


def _dibujar_figura(screen, estado: dict, t: int, figura: tuple, mouse_pos) -> None:
    k, f, fila = figura
    r = R_FIGURA
    club = next((c for a, c, _f in reversed(A.filas(f)) if a == t), '')
    fondo = pygame.Rect(r.x, r.y, r.width, 342)
    pygame.draw.rect(screen, P.colores(club)[0], fondo)
    M.velocidad(screen, fondo, (fondo.width // 2, 170), semilla=t, color=M.PAPEL)
    _busto(screen, estado, k, f, 318, midbottom=(r.centerx, fondo.bottom))
    M.etiqueta(screen, "La figura del año", (r.x + 12, r.y + 12), 17)
    _insignia(screen, estado, club, (r.right - 34, r.y + 34), 44)
    pygame.draw.rect(screen, M.PAPEL, (r.x, fondo.bottom, r.width, r.bottom - fondo.bottom))
    if r.collidepoint(mouse_pos):
        pygame.draw.rect(screen, M.TONO, (r.x, fondo.bottom, r.width, r.bottom - fondo.bottom))
    navegacion.registrar(r, f['n'])
    pygame.draw.line(screen, M.TINTA, (r.x, fondo.bottom), (r.right - 1, fondo.bottom), 4)
    pygame.draw.rect(screen, M.TINTA, r, 3)
    y = fondo.bottom
    M.texto(screen, f['n'], (r.x + 16, y + 32), 34, 'titulo', ancla='midleft', ancho=r.width - 32, minimo=20)
    paso = (r.width - 32) // 4
    cuarto = (int(fila['v']), "vallas") if f.get('pos') == 'POR' else (int(fila['g']), "goles")
    for i, (v, que) in enumerate(((int(fila['pj']), "partidos"), cuarto, (int(fila['a']), "asist."),
                                  (f"{fila['nota']:.1f}", "nota"))):
        x = r.x + 16 + i * paso
        M.texto(screen, v, (x, y + 88), 42, 'titulo', M.ROJO if que == "nota" else M.TINTA, 'midleft', paso - 6)
        M.texto(screen, que, (x, y + 122), 15, color=M.GRIS, ancla='midleft')


def _cancha(screen, r: pygame.Rect) -> None:
    """La cancha vista desde arriba, en franjas de gris, con el arco propio abajo."""
    pygame.draw.rect(screen, M.TONO, r)
    alto = r.height / 8
    for i in range(0, 8, 2):
        pygame.draw.rect(screen, M.PAPEL, (r.x, round(r.y + i * alto), r.width, round(alto)))
    q = r.inflate(-20, -16)
    pygame.draw.rect(screen, M.PISTA, q, 3)
    pygame.draw.line(screen, M.PISTA, (q.x, q.centery), (q.right - 1, q.centery), 3)
    pygame.draw.circle(screen, M.PISTA, q.center, 58, 3)
    for y in (q.y, q.bottom - 74):
        pygame.draw.rect(screen, M.PISTA, (q.centerx - 118, y, 236, 74), 3)


def _dibujar_once(screen, estado: dict, mouse_pos) -> None:
    M.vineta(screen, R_ONCE)
    y = M.titulo_bloque(screen, R_ONCE, "Tu mejor once", "4-3-3", 34)
    _cancha(screen, pygame.Rect(R_ONCE.x + 3, y, R_ONCE.width - 6, R_ONCE.bottom - y - 3))
    for r, quien, pos in _casillas(estado):
        placa = pygame.Rect(r.x, r.y + 72, r.width, 20)
        if quien is None:
            pygame.draw.rect(screen, M.PAPEL, placa)
            pygame.draw.rect(screen, M.PISTA, placa, 2)
            M.texto(screen, f"{pos} vacante", placa.center, 14, color=M.GRIS, ancla='center')
            continue
        k, f, fila = quien
        encima = r.collidepoint(mouse_pos)
        navegacion.registrar(r, f['n'])
        _busto(screen, estado, k, f, 74, midbottom=(r.centerx, placa.y))
        pygame.draw.rect(screen, M.ROJO if encima else M.TINTA, placa)
        M.texto(screen, f['n'].split(' ', 1)[-1] if len(f['n']) > 13 else f['n'], placa.center, 15, 'negrita', M.PAPEL,
                'center', placa.width - 8, 12)
        dato = f"{int(fila['v'])} vallas" if pos == 'POR' else f"{int(fila['g'])} G, {int(fila['a'])} A"
        pie = pygame.Rect(r.x, placa.bottom, r.width, 19)
        pygame.draw.rect(screen, M.PAPEL, pie)
        pygame.draw.rect(screen, M.TINTA, pie, 1)
        M.texto(screen, dato, (pie.x + 8, pie.centery), 14, ancla='midleft', ancho=74)
        M.texto(screen, f"{fila['nota']:.1f}", (pie.right - 8, pie.centery), 14, 'negrita', ancla='midright')


def _dibujar_campana(screen, estado: dict, t: int) -> None:
    c, r = A.campana(estado, _datos(estado)['lista'], t), R_CAMPANA
    M.vineta(screen, r)
    y = M.titulo_bloque(screen, r, "Cómo te fue", "En curso" if t == int(estado.get('temporada', 1) or 1) else "", 34)
    if c['pos']:
        M.texto(screen, f"{c['pos']}.º", (r.x + 16, y + 38), 66, 'titulo', ancla='midleft', ancho=118)
    _insignia(screen, estado, c['club'], (r.x + 152, y + 21), 26)
    M.texto(screen, c['club'], (r.x + 172, y + 21), 17, 'negrita', ancla='midleft', ancho=r.width - 184, minimo=13)
    if c['pts'] is not None:
        M.texto(screen, f"{c['pts']} puntos", (r.x + 140, y + 46), 17, ancla='midleft')
        M.texto(screen, f"{c['gf']} a favor, {c['gc']} en contra", (r.x + 140, y + 67), 15, color=M.GRIS, ancla='midleft', ancho=r.width - 152)
    pie = pygame.Rect(r.x + 3, r.bottom - 47, r.width - 6, 44)
    if c['titulos']:
        pygame.draw.rect(screen, M.ROJO, pie)
        ls, px = M.lineas_que_caben("Ganaste: " + ", ".join(A.NOMBRE_TITULO.get(x, x) for x in c['titulos']), pie.width - 24, 18, 'negrita', 2, 14)
        for i, ln in enumerate(ls):
            M.texto(screen, ln, (pie.x + 13, pie.centery + (i - (len(ls) - 1) / 2) * 19), px, 'negrita', M.PAPEL, 'midleft')
    else:
        pygame.draw.line(screen, M.PISTA, (pie.x + 12, pie.y), (pie.right - 12, pie.y))
        sin = "La vitrina espera." if t == int(estado.get('temporada', 1) or 1) else "Ese año no hubo copa que limpiar."
        M.texto(screen, c['objetivo'] or sin, (pie.x + 13, pie.centery), 16, ancla='midleft', ancho=pie.width - 26, minimo=13)


def _dibujar_movimientos(screen, estado: dict, t: int) -> None:
    llegan, salen = A.movimientos(_datos(estado)['lista'], t)
    r = R_MOVIMIENTOS
    M.vineta(screen, r)
    pygame.draw.line(screen, M.TINTA, (r.centerx, r.y), (r.centerx, r.bottom - 1), 2)
    for x, titulo, lista in ((r.x, "Llegaron", llegan), (r.centerx, "Se fueron", salen)):
        M.titulo_bloque(screen, (x, r.y, r.width // 2, 30), titulo, str(len(lista)), 30)
        visibles = lista[:4] if len(lista) <= 4 else lista[:3]
        for i, f in enumerate(visibles):
            M.texto(screen, f['n'], (x + 12, r.y + 45 + i * 22), 15, ancla='midleft', ancho=r.width // 2 - 22, minimo=12)
        if len(lista) > 4:
            M.texto(screen, f"y {len(lista) - 3} más", (x + 12, r.y + 45 + 66), 15, color=M.GRIS, ancla='midleft')
        elif not lista:
            M.texto(screen, "Nadie", (x + 12, r.y + 45), 15, color=M.GRIS, ancla='midleft')


def _dibujar_temporadas(screen, estado: dict, mouse_pos) -> None:
    t = _anio_elegido(estado)
    if t is None:
        M.vineta(screen, R_CONTENIDO)
        M.vacio(screen, R_CONTENIDO, 'calendario', "Aún no hay año que contar.",
                "Con el primer partido aparece tu once de la temporada.")
        return
    _dibujar_tira(screen, estado, t, mouse_pos)
    figura = A.anuario(_datos(estado)['lista'], t)[1]
    if figura:
        _dibujar_figura(screen, estado, t, figura, mouse_pos)
    _dibujar_once(screen, estado, mouse_pos)
    _dibujar_campana(screen, estado, t)
    M.vineta(screen, R_MEJORES)
    M.titulo_bloque(screen, R_MEJORES, "Los que mandaron", "", 34)
    for i, (r, titulo, valor, (k, f, _fila)) in enumerate(_mejores(estado)):
        color, gris = M.franja(screen, r, i, False, r.collidepoint(mouse_pos))
        navegacion.registrar(r, f['n'])
        _busto(screen, estado, k, f, 33, midbottom=(r.x + 24, r.bottom))
        M.texto(screen, titulo, (r.x + 48, r.centery), 14, color=gris, ancla='midleft', ancho=66)
        M.texto(screen, f['n'], (r.x + 118, r.centery), 16, 'negrita', color, 'midleft', 146, 12)
        M.texto(screen, valor, (r.right - 10, r.centery), 16, 'negrita', color, 'midright', 74)
    _dibujar_movimientos(screen, estado, t)


# ════════════════════════════════════════════════════════════ dibujo: ficha
def filas_temporada(f: dict) -> list:
    """[(temporada, club, fila)] de la tabla de la ficha."""
    return A.filas(f)


def puntos_curva(f: dict) -> list:
    """[(temporada o None para la llegada, media)] de la curva."""
    pts = [(None, f.get('m0', 0))]
    for t, _club, fila in A.filas(f):
        if not fila['media']:
            continue
        if pts[-1][0] == t:
            pts[-1] = (t, fila['media'])
        else:
            pts.append((t, fila['media']))
    if len(pts) == 1:
        pts.append((f['sale'][0] if f.get('sale') else None, f.get('mult', 0)))
    return pts


def _dibujar_curva(screen, estado: dict, f: dict) -> None:
    M.vineta(screen, R_CURVA)
    y0 = M.titulo_bloque(screen, R_CURVA, "Su media contigo", f"de {f.get('m0', 0)} a {f.get('mult', 0)}")
    pts = puntos_curva(f)
    medias = [m for _t, m in pts]
    bajo, alto = min(medias) - 2, max(medias) + 2
    zona = pygame.Rect(R_CURVA.x + 48, y0 + 30, R_CURVA.width - 96, R_CURVA.bottom - y0 - 62)
    xy = [(zona.x + zona.width * i // max(1, len(pts) - 1),
           zona.bottom - int(zona.height * (m - bajo) / max(1, alto - bajo))) for i, (_t, m) in enumerate(pts)]
    pygame.draw.line(screen, M.PISTA, (zona.x, zona.bottom + 6), (zona.right, zona.bottom + 6), 2)
    pygame.draw.lines(screen, M.TINTA, False, xy, 4)
    salto = max(1, -(-len(pts) // 9))          # con muchos años se rotula uno de cada tantos
    for i, ((x, y), (t, m)) in enumerate(zip(xy, pts)):
        pygame.draw.circle(screen, M.PAPEL, (x, y), 7)
        pygame.draw.circle(screen, M.TINTA, (x, y), 7, 3)
        if i % salto and i != len(pts) - 1:
            continue
        if i != len(pts) - 1 and len(pts) - 1 - i < salto:
            continue
        M.texto(screen, m, (x, y - 18), 17, 'negrita', ancla='center')
        rotulo = "Llegada" if i == 0 else _anio(estado, t) if t is not None else "Hoy"
        M.texto(screen, rotulo, (x, R_CURVA.bottom - 14), 14, color=M.GRIS, ancla='center', ancho=88)


def _dibujar_perfil(screen, estado: dict, k: str, f: dict, r: dict) -> None:
    M.vineta(screen, R_PERFIL)
    cx = R_PERFIL.centerx
    M.velocidad(screen, (R_PERFIL.x + 3, R_PERFIL.y + 3, R_PERFIL.width - 6, 230), (cx, R_PERFIL.y + 110), semilla=7)
    _busto(screen, estado, k, f, 228, midbottom=(cx, R_PERFIL.y + 234))
    pygame.draw.line(screen, M.TINTA, (R_PERFIL.x, R_PERFIL.y + 234), (R_PERFIL.right - 1, R_PERFIL.y + 234), 3)
    x, ancho = R_PERFIL.x + 18, R_PERFIL.width - 36
    y = R_PERFIL.y + 262
    M.texto(screen, f['n'], (x, y), 34, 'titulo', ancla='midleft', ancho=ancho, minimo=20)
    _insignia(screen, estado, _club_de(estado, f), (x + 14, y + 36), 30)
    M.texto(screen, " · ".join(t for t in (f.get('pos'), f.get('nac')) if t), (x + 38, y + 36), 17, 'negrita',
            ancla='midleft', ancho=ancho - 38)
    dicho = pygame.Rect(x, y + 62, ancho, 74)
    ls, px = M.lineas_que_caben(f"«{A.frase(f, r)}»", ancho, 20, 'negrita', 3, 16)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (dicho.x, dicho.y + i * 24), px, 'negrita')
    y += 144
    salida = A.como_se_fue(f)
    if f.get('sale'):
        salida += f" ({_anio(estado, f['sale'][0])})"
    llegada = A.como_llego(f) + (f" ({_anio(estado, f['llega'])})" if f.get('llega') else "")
    for rotulo, valor in (("Llegó", llegada), ("Salida", salida)):
        pygame.draw.line(screen, M.PISTA, (x, y - 12), (x + ancho, y - 12))
        M.texto(screen, rotulo, (x, y), 15, color=M.GRIS, ancla='midleft')
        M.texto(screen, valor, (x, y + 20), 17, 'negrita', ancla='midleft', ancho=ancho, minimo=14)
        y += 50
    j, club = _donde(estado, f)
    pygame.draw.line(screen, M.PISTA, (x, y - 12), (x + ancho, y - 12))
    M.texto(screen, "Hoy", (x, y), 15, color=M.GRIS, ancla='midleft')
    if j is None:
        hoy, como = ("Retirado" if f.get('sale') and f['sale'][3] == 'retiro' else "Se le perdió la pista"), ''
    else:
        hoy = f"{club} · {j.edad} años · media {j.overall}"
        como = f"Esta temporada: {j.partidos_jugados} PJ, {j.goles} goles, {j.asistencias} asist."
    M.texto(screen, hoy, (x, y + 20), 17, 'negrita', ancla='midleft', ancho=ancho, minimo=14)
    M.texto(screen, como, (x, y + 42), 15, ancla='midleft', ancho=ancho, minimo=14)


COLUMNAS_FICHA = (("Temporada", 444, 'midleft'), ("Club", 556, 'midleft'), ("PJ", 800, 'center'),
                  ("Goles", 862, 'center'), ("Asist.", 928, 'center'), ("Vallas", 996, 'center'),
                  ("Copa (PJ/G)", 1084, 'center'), ("Nota", 1164, 'center'), ("Media", 1226, 'center'))


def _dibujar_ficha(screen, estado: dict, mouse_pos) -> None:
    k, f, r = _datos(estado)['por_clave'][estado['album_ficha']]
    _dibujar_perfil(screen, estado, k, f, r)
    _dibujar_curva(screen, estado, f)

    M.vineta(screen, R_TEMPS)
    M.encabezados(screen, (R_TEMPS.x, R_TEMPS.y, R_TEMPS.width, ALTO_CAB), list(COLUMNAS_FICHA), px=15)
    todas = filas_temporada(f)
    scroll = max(0, min(int(estado.get('album_ficha_scroll', 0) or 0), max(0, len(todas) - FILAS_FICHA)))
    estado['album_ficha_scroll'] = scroll
    if not todas:
        M.texto(screen, "Sin partidos registrados contigo.", (R_TEMPS.centerx, R_TEMPS.centery + 14), 18,
                color=M.GRIS, ancla='center')
    for i, (t, club, fila) in enumerate(todas[scroll:scroll + FILAS_FICHA]):
        fr = pygame.Rect(R_TEMPS.x + 3, R_TEMPS.y + ALTO_CAB + i * 26, R_TEMPS.width - 14, 26)
        M.franja(screen, fr, i)
        nota = f"{fila['sn'] / fila['n']:.2f}" if fila['n'] else "-"
        valores = (_anio(estado, t), club, fila['pj'], fila['g'], fila['a'], fila['v'],
                   f"{fila['cpj']}/{fila['cg']}", nota, fila['media'] or "-")
        for n, ((_t, x, ancla), v) in enumerate(zip(COLUMNAS_FICHA, valores)):
            M.texto(screen, v, (x, fr.centery), 16, 'negrita' if n in (0, 8) else 'texto', ancla=ancla,
                    ancho=190 if n == 1 else None)
    M.deslizador(screen, (R_TEMPS.right - 9, R_TEMPS.y + ALTO_CAB, 6, FILAS_FICHA * 26), scroll, FILAS_FICHA, len(todas))

    M.vineta(screen, R_VITRINA)
    logros = [(A.marca(x), A.NOMBRE_TITULO) for x in f.get('tit') or []] + \
             [(A.marca(x), A.NOMBRE_PREMIO) for x in f.get('prem') or []]
    y0 = M.titulo_bloque(screen, R_VITRINA, "Su vitrina", f"{r['pj']} PJ · {r['g']} goles · {r['a']} asist.", 32)
    texto = "  ·  ".join(f"{nombres.get(cod, cod)} {_anio(estado, t)}" for (t, cod), nombres in sorted(
        logros, key=lambda x: x[0]))
    if not texto:
        texto = "Vitrina vacía. El polvo sí lo ganó." if r['pj'] else "Vitrina vacía, por ahora."
    ls, px = M.lineas_que_caben(texto, R_VITRINA.width - 28, 18, 'negrita', 3, 14)
    for i, ln in enumerate(ls):
        M.texto(screen, ln, (R_VITRINA.x + 14, y0 + 6 + i * 20), px, 'negrita')

    varios = len(estado.get('album_vecinos') or []) > 1
    M.boton(screen, R_ANTERIOR, "< Anterior", R_ANTERIOR.collidepoint(mouse_pos), activo=varios)
    M.boton(screen, R_SIGUIENTE, "Siguiente >", R_SIGUIENTE.collidepoint(mouse_pos), activo=varios)
    M.boton(screen, R_CERRAR, "VOLVER AL ÁLBUM", R_CERRAR.collidepoint(mouse_pos), principal=True)


# ════════════════════════════════════════════════════════════ eventos
def _vecinos(estado: dict) -> list:
    """Las claves entre las que se pasa en la ficha: la lista tal como se ve en JUGADORES."""
    return [k for k, _f, _r in filtrados(estado)]


def _ver(estado: dict, clave: str) -> None:
    vecinos = _vecinos(estado)
    estado['album_vecinos'] = vecinos if clave in vecinos else [k for k, _f, _r in _datos(estado)['lista']]
    abrir_ficha(estado, clave)


def _pasar(estado: dict, paso: int) -> None:
    vecinos, k = estado.get('album_vecinos') or [], estado.get('album_ficha')
    if k in vecinos:
        abrir_ficha(estado, vecinos[(vecinos.index(k) + paso) % len(vecinos)])


def _elegir(estado: dict, sel: int) -> None:
    total = len(filtrados(estado))
    sel = max(0, min(sel, total - 1))
    scroll = int(estado.get('album_scroll', 0) or 0)
    estado['album_sel'] = sel
    estado['album_scroll'] = max(0, sel - FILAS + 1, min(scroll, sel))


def _filtrar(estado: dict, clave: str) -> None:
    estado.update(album_filtro=clave, album_sel=0, album_scroll=0)


def _cambiar_club(estado: dict) -> None:
    opciones = [None] + _datos(estado)['clubes']
    actual = estado.get('album_club')
    i = opciones.index(actual) if actual in opciones else 0
    estado.update(album_club=opciones[(i + 1) % len(opciones)], album_sel=0, album_scroll=0)


def _ordenar(estado: dict, campo: str) -> None:
    orden, desc = estado.get('album_orden') or ('g', True)
    estado.update(album_orden=(campo, not desc if campo == orden else True), album_sel=0, album_scroll=0)


def _rueda(estado: dict, paso: int) -> None:
    if estado.get('album_ficha'):
        estado['album_ficha_scroll'] = int(estado.get('album_ficha_scroll', 0) or 0) + paso
    elif estado.get('album_tab') == 'jugadores':
        total = len(filtrados(estado))
        scroll = max(0, min(int(estado.get('album_scroll', 0) or 0) + paso * 3, max(0, total - FILAS)))
        sel = int(estado.get('album_sel', 0) or 0)
        estado.update(album_scroll=scroll, album_sel=max(scroll, min(sel, scroll + FILAS - 1)))
    elif estado.get('album_tab') == 'temporadas':
        _mover_anio(estado, paso)


def _salir(estado: dict) -> str:
    for clave in ('album_ficha', 'album_vecinos', '_album_vista'):
        estado.pop(clave, None)
    return 'league_screen'


def _clic(estado: dict, pos) -> Optional[str]:
    if M.R_VOLVER.collidepoint(pos):
        return _salir(estado)
    if estado.get('album_ficha'):
        if R_CERRAR.collidepoint(pos):
            estado.pop('album_ficha', None)
        elif R_ANTERIOR.collidepoint(pos):
            _pasar(estado, -1)
        elif R_SIGUIENTE.collidepoint(pos):
            _pasar(estado, 1)
        return None
    for i, (clave, _t) in enumerate(TABS):
        if rect_tab(i).collidepoint(pos):
            estado['album_tab'] = clave
            return None
    tab = estado.get('album_tab') or 'leyendas'
    if tab == 'leyendas':
        k = next((k for r, k in _blancos_leyendas(_datos(estado)['lista']) if r.collidepoint(pos)), None)
        if k and A.hay_historia(_datos(estado)['lista']):
            _ver(estado, k)
    elif tab == 'jugadores':
        for i, (clave, _t) in enumerate(FILTROS):
            if rect_filtro(i).collidepoint(pos):
                _filtrar(estado, clave)
        if R_CLUB.collidepoint(pos):
            _cambiar_club(estado)
        for i, (campo, _t, _x) in enumerate(ORDENES):
            if rect_orden(i).collidepoint(pos):
                _ordenar(estado, campo)
        lista, scroll = filtrados(estado), int(estado.get('album_scroll', 0) or 0)
        for i, (k, _f, _r) in enumerate(lista[scroll:scroll + FILAS]):
            if rect_fila(i).collidepoint(pos):
                estado['album_sel'] = scroll + i
                _ver(estado, k)
    elif _anio_elegido(estado) is not None:
        if R_ANIO_ANT.collidepoint(pos):
            _mover_anio(estado, -1)
        elif R_ANIO_SIG.collidepoint(pos):
            _mover_anio(estado, 1)
        elif any(q.collidepoint(pos) for _a, q in _tira(estado)):
            estado['album_anio'] = next(a for a, q in _tira(estado) if q.collidepoint(pos))
        elif R_FIGURA.collidepoint(pos):
            figura = A.anuario(_datos(estado)['lista'], _anio_elegido(estado))[1]
            if figura:
                _ver(estado, figura[0])
        else:
            quien = next((q for r, q, _p in _casillas(estado) if q and r.collidepoint(pos)), None) \
                or next((x[3] for x in _mejores(estado) if x[0].collidepoint(pos)), None)
            if quien:
                _ver(estado, quien[0])
    return None


def _tecla(estado: dict, key: int) -> Optional[str]:
    tab = estado.get('album_tab') or 'leyendas'
    if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
        if estado.pop('album_ficha', None):
            return None
        return _salir(estado)
    if estado.get('album_ficha'):
        if key == pygame.K_LEFT:
            _pasar(estado, -1)
        elif key == pygame.K_RIGHT:
            _pasar(estado, 1)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            _rueda(estado, -1 if key == pygame.K_UP else 1)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            estado.pop('album_ficha', None)
        return None
    claves = [c for c, _t in TABS]
    if key in (pygame.K_1, pygame.K_2, pygame.K_3):
        estado['album_tab'] = claves[key - pygame.K_1]
    elif key == pygame.K_TAB:
        estado['album_tab'] = claves[(claves.index(tab) + 1) % len(claves)]
    elif tab == 'jugadores':
        sel = int(estado.get('album_sel', 0) or 0)
        pasos = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -FILAS, pygame.K_PAGEDOWN: FILAS}
        if key in pasos:
            _elegir(estado, sel + pasos[key])
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            lista = filtrados(estado)
            if lista:
                _ver(estado, lista[max(0, min(sel, len(lista) - 1))][0])
        elif key == pygame.K_f:
            orden = [c for c, _t in FILTROS]
            _filtrar(estado, orden[(orden.index(estado.get('album_filtro') or 'todos') + 1) % len(orden)])
        elif key == pygame.K_c:
            _cambiar_club(estado)
        elif key == pygame.K_s:
            campos = [c for c, _t, _x in ORDENES]
            actual = (estado.get('album_orden') or ('g', True))[0]
            _ordenar(estado, campos[(campos.index(actual) + 1) % len(campos)])
    elif tab == 'temporadas' and key in (pygame.K_LEFT, pygame.K_RIGHT):
        _mover_anio(estado, -1 if key == pygame.K_LEFT else 1)
    return None


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    """Retorna 'league_screen' al salir o None para seguir aquí."""
    try:
        estado.setdefault('album_tab', 'leyendas')
        for ev in pygame.event.get():
            destino = None
            if ev.type == pygame.QUIT:
                return 'menu'
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if ev.button == 1:
                    destino = _clic(estado, ev.pos)
                elif ev.button in (4, 5):
                    _rueda(estado, -1 if ev.button == 4 else 1)
            elif ev.type == pygame.KEYDOWN:
                destino = _tecla(estado, ev.key)
            if destino:
                return destino

        mouse_pos = pygame.mouse.get_pos()
        draw_gradient_bg(screen)
        datos = _datos(estado)
        if estado.get('album_ficha') not in datos['por_clave']:
            estado.pop('album_ficha', None)
        siguen = sum(1 for _k, _f, r in datos['lista'] if r['sigue'])
        M.cabecera(screen, "Álbum del club", mouse_pos,
                   f"{len(datos['lista'])} jugadores tuyos · {siguen} siguen contigo", estado.get('mi_equipo'))
        if estado.get('album_ficha'):
            _dibujar_ficha(screen, estado, mouse_pos)
            return None
        tab = estado['album_tab']
        M.pestanas(screen, [(c, t, rect_tab(i)) for i, (c, t) in enumerate(TABS)], tab, mouse_pos, grupo='album')
        {'leyendas': _dibujar_leyendas, 'jugadores': _dibujar_jugadores,
         'temporadas': _dibujar_temporadas}[tab](screen, estado, mouse_pos)
        return None
    except Exception as e:
        logger.error(f"Error en album_screen: {e}", exc_info=True)
        return _salir(estado)
