# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantallas de la Copa Alpha (lógica en torneo_libre.py)
Portada (plantillas listas y tus torneos en carteles) → crear (nombre, formato, equipos, reglas, sorteo a mano), con la
vista previa armándose al lado → el torneo → la celebración → palmarés. Los dibujos están en copa_arte.py.
El partido usa el camino del amistoso: aquí se aparta la carrera antes de jugar y se devuelve al volver.
"""
from __future__ import annotations

import logging
import math
import os
import random
import unicodedata
from typing import Optional

import pygame

from alpha_football import identidad, paises as P, plantillas_torneo as PT, sonidos, torneo_libre as TL
from alpha_football.ui import camiseta, copa_arte as A, dos_tintas as D, manga as M, navegacion, pantalla_carga, rueda

logger = logging.getLogger(__name__)

# Lo que es de la carrera (o de otro partido): se aparta mientras se juega uno del torneo y vuelve intacto
CARRERA = ('mi_equipo', 'liga', 'equipos', 'alineacion_activa', 'datos_carrera', 'primera_division', 'segunda_division',
           'copas', 'partido_actual', 'temporada', 'jornada', 'transfer_log', 'historial', 'slot_activo', 'match_mode',
           'team_contexto', 'team_equipo_objetivo', 'team_modo_prepartido', 'amis_local', 'amis_visitante', 'amis_mio',
           'charla_previa', 'prepartido_charla', 'postpartido')

R_CONTINUAR = pygame.Rect(996, 640, 260, 48)
R_HEROE = pygame.Rect(24, 62, 392, 628)
R_CREAR = pygame.Rect(48, 534, 344, 58)
R_PALMARES = pygame.Rect(48, 600, 344, 40)
R_PLANTILLAS = pygame.Rect(428, 94, 828, 262)
R_LISTA = pygame.Rect(428, 398, 828, 292)
FILAS_LISTA = 4
R_PREVIA = pygame.Rect(838, 102, 418, 526)             # cómo va quedando, mientras se crea
R_PREVIA_CHICA = pygame.Rect(714, 416, 542, 214)
R_ORIGEN = pygame.Rect(24, 148, 680, 482)
R_ELEGIDOS = pygame.Rect(714, 102, 542, 308)
CLUBES_PAGINA = 20
R_FRANJA = pygame.Rect(24, 60, 1232, 132)
R_CONTENIDO = pygame.Rect(24, 238, 1232, 452)
Y_TABS = 198
VUELO_MS = 620
PASOS = {'nombre': 1, 'formato': 2, 'equipos': 3, 'reglas': 4, 'sorteo': 4}
ATRAS = {'nombre': 'lista', 'formato': 'nombre', 'equipos': 'formato', 'reglas': 'equipos', 'sorteo': 'reglas',
         'torneo': 'lista', 'palmares': 'lista', 'club': 'torneo', 'celebra': 'torneo'}

TEXTO_FORMATO = {
    'liga': ("Todos contra todos. Gana el que más", "puntos junte: aquí no hay milagros."),
    'eliminacion': ("El que pierde se va. Si no cuadran,", "los mejores descansan la primera ronda."),
    'grupos': ("Primero los grupos, después a matar", "o morir. La receta de las copas."),
}
_SI_NO = ((True, "Sí"), (False, "No"))
REGLAS = {
    'grupos': ("Grupos", "Cuántos grupos se arman", None),
    'pasan': ("Pasan por grupo", "Los que siguen a las llaves", None),
    'vueltas': ("Partidos", "La final se decide aparte", ((1, "Solo ida"), (2, "Ida y vuelta"))),
    'final_doble': ("La final", "El partido que reparte la gloria", ((False, "Partido único"), (True, "Ida y vuelta"))),
    'tercero': ("Partido por el tercer puesto", "Para que nadie se vaya sin jugar", _SI_NO),
    'visitante': ("Gol de visitante", "Desempata el global de una llave", _SI_NO),
    'puntos': ("Puntos por victoria", "El empate vale uno", ((3, "3 puntos"), (2, "2 puntos"))),
    'neutral': ("Cancha", "Con localía, el primero juega en casa", ((False, "Con localía"), (True, "Neutral"))),
    'sorteo': ("Sorteo", "Cómo se arman los cruces", (('azar', "Al azar"), ('cabezas', "Cabezas de serie"), ('mano', "A mano"))),
    'tarjetas': ("Suspensiones por tarjetas", "Roja o 3 amarillas: fuera", _SI_NO),
    'lesiones': ("Lesiones que dejan fuera", "El lesionado se pierde partidos", _SI_NO),
    'cansancio': ("Cansancio entre partidos", "Las piernas no se recargan solas", _SI_NO),
    'parejos': ("Todos parejos", "Iguala las medias de los clubes", _SI_NO),
}


# ════════════════════════════════════════════════════════════ el partido (por el camino del amistoso)

def jugar_partido(estado: dict, t: dict, ref: tuple) -> str:
    """Aparta la carrera y deja el partido listo: prepartido si juega tu club, directo en vivo si solo miras."""
    p = TL.partido(t, ref)
    local, visitante = TL.equipo(t, p['l']), TL.equipo(t, p['v'])
    mio = local if t['mio'] == p['l'] else visitante if t['mio'] == p['v'] else None
    carrera = {k: estado.pop(k) for k in CARRERA if k in estado}
    estado.update(mi_equipo=None, liga=None, match_mode='amistoso', amis_local=local, amis_visitante=visitante, amis_mio=mio)
    estado['torneo_libre'] = {'t': t, 'ref': ref, 'equipos': (local, visitante), 'carrera': carrera,
                              'rotulo': t['fechas'][ref[0]]['nombre'], 'nota': f"Queda anotado en {t['nombre']}."}
    for k in ('sim_resultado', 'prepartido_resultado', 'prepartido_paso', 'prepartido_kbd_focus', 'sim_penales_resuelto',
              'sim_penales_marcador', 'revision_once', 'revision_ok'):
        estado.pop(k, None)
    return 'prepartido_screen' if mio is not None else 'match_screen'


def guardar_once(estado: dict) -> None:
    """Antes de arrancar: la alineación que armaste queda para el torneo."""
    info = estado.get('torneo_libre')
    if info and estado.get('amis_mio') is not None:
        TL.guardar_once(info['t'], estado['amis_mio'])


def anotar_vivo(estado: dict, gl: int, gv: int, ctx, penales: Optional[str]) -> Optional[str]:
    """Anota el partido que se acaba de jugar. `penales` viene como «local-visitante»; si hacían falta y nadie los
    pateó (solo mirabas), se resuelven aquí. Devuelve el marcador de la tanda que valió."""
    info = estado.get('torneo_libre')
    if not info:
        return penales
    try:
        t, ref, (local, visitante) = info['t'], info['ref'], info['equipos']
        p = TL.partido(t, ref)
        pen = None
        if not TL.jugado(p) and TL.necesita_penales(t, p, gl, gv):
            if penales:
                pen = tuple(int(x) for x in str(penales).split('-'))
            if not pen or pen[0] == pen[1]:
                pen = TL.tanda(local, visitante, ctx)
        if TL.anotar(t, ref, gl, gv, ctx, pen, (local, visitante)):
            if not TL.guardar(t):
                estado.setdefault('tl', {})['aviso'] = "No se pudo guardar el torneo: revisa el disco."
        return f"{pen[0]}-{pen[1]}" if pen else None
    except Exception as e:
        logger.error(f"torneo: no se pudo anotar el partido: {e}", exc_info=True)
        estado.setdefault('tl', {})['aviso'] = "No se pudo anotar ese partido. Toca repetirlo."
        return penales


def salir_de_partido(estado: dict) -> str:
    """Devuelve la carrera a su sitio. Si jugaste tu partido, el resto de la fecha se juega sola."""
    info = estado.pop('torneo_libre', None)
    if not info:
        return 'torneo_libre_screen'
    for k in CARRERA:
        estado.pop(k, None)
    estado.update(info['carrera'])
    try:
        t, (i, k) = info['t'], info['ref']
        p = TL.partido(t, (i, k))
        if TL.jugado(p) and t['mio'] in (p['l'], p['v']):
            for n in range(len(t['fechas'][i]['partidos'])):
                TL.simular(t, (i, n))
            TL.guardar(t)
    except Exception as e:
        logger.error(f"torneo: no se pudo cerrar la fecha: {e}", exc_info=True)
    return 'torneo_libre_screen'


# ════════════════════════════════════════════════════════════ datos para crear

def _cargar_clubes() -> dict:
    """{nombre: (Equipo, país, división, media)} de todas las ligas, con lo que esté editado."""
    from alpha_football.ui.menu import load_division_teams
    clubes: dict = {}
    try:
        for i, pais in enumerate(P.PAISES):
            pantalla_carga.mostrar("BUSCANDO CLUBES", pais['nombre'], i / len(P.PAISES))
            for div in (1, 2):
                liga = load_division_teams(pais['codigo'], div)
                for eq in getattr(liga, 'equipos', None) or []:
                    clubes.setdefault(eq.nombre, (eq, i, div, TL.media_once(eq)))
    finally:
        pantalla_carga.cerrar()
    return clubes


def _sin_tildes(t: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')


def _origen(ui: dict) -> list:
    """Los nombres que muestra la lista de la izquierda: lo buscado o el país y división elegidos."""
    clubes, q = ui['clubes'], _sin_tildes(ui['busca'].strip())
    if q:
        return sorted((n for n in clubes if q in _sin_tildes(n)), key=lambda n: -clubes[n][3])
    return [n for n, (_e, pais, div, _m) in clubes.items() if pais == ui['pais'] and div == ui['division']]


def _rellenar(ui: dict, mejores: bool) -> None:
    faltan = ui['n'] - len(ui['elegidos'])
    libres = [n for n in ui['clubes'] if n not in ui['elegidos']]
    if mejores:
        libres.sort(key=lambda n: -ui['clubes'][n][3])
    else:
        random.shuffle(libres)
    ui['elegidos'] += libres[:max(0, faltan)]


def _tope(ui: dict) -> int:
    return TL.MAX_LIGA if ui['formato'] == 'liga' else TL.MAX_EQUIPOS


def _poner_cantidad(ui: dict, n: int) -> None:
    ui['n'] = max(2, min(_tope(ui), n))
    del ui['elegidos'][ui['n']:]
    if ui['mio'] not in ui['elegidos']:
        ui['mio'] = None


def _borrador() -> dict:
    return {'nombre': '', 'color': random.choice(list(TL.COLORES)), 'trofeo': 'champions', 'formato': 'eliminacion', 'n': 8, 'elegidos': [], 'mio': None,
            'reglas': dict(TL.REGLAS_DEFECTO), 'busca': '', 'pais': 0, 'division': 1, 'pagina': 0, 'clubes': None,
            'orden': [], 'marcado': None}


def _descansan_en_sorteo(ui: dict) -> list:
    if ui['formato'] != 'eliminacion':
        return []
    medias = {n: ui['clubes'][n][3] for n in ui['elegidos']}
    return sorted(ui['elegidos'], key=lambda n: -medias[n])[:TL.descansan(len(ui['elegidos']))]


def _crear(ui: dict) -> None:
    reglas = TL.ajustar_reglas(ui['formato'], ui['n'], ui['reglas'])
    nombres = ui['elegidos']
    if reglas['sorteo'] == 'mano' and ui['formato'] != 'liga':
        nombres = _descansan_en_sorteo(ui) + ui['orden']
    t = TL.crear(ui['nombre'], ui['trofeo'], ui['formato'], [ui['clubes'][n][0] for n in nombres], reglas, ui['mio'],
                 color=ui['color'])
    TL.guardar(t)
    _abrir_torneo(ui, t)


def _abrir_torneo(ui: dict, t: dict) -> None:
    ui.update(vista='torneo', t=t, tab='campeon' if TL.terminado(t) else 'cuadro' if t['formato'] == 'eliminacion' else 'tabla',
              ver_fecha=None, pagina_grupos=0, lado=0, visto=None, vuelos=[], vivo=not TL.terminado(t))


# ════════════════════════════════════════════════════════════ piezas

def _boton(screen, c: dict, r, texto: str, activo: bool = True, **datos) -> bool:
    r = pygame.Rect(r)
    M.boton(screen, r, texto, activo and r.collidepoint(c['mouse']), activo, registrar=activo, **datos)
    return activo and _pulso(c, r)


def _pulso(c: dict, r) -> bool:
    if c['clic'] and pygame.Rect(r).collidepoint(c['clic']):
        c['clic'] = None          # un clic hace una sola cosa, aunque la vista cambie a mitad del cuadro
        return True
    return False


def _fila(screen, c: dict, r, etiqueta: str, elegida: bool = False) -> tuple:
    """Fondo de una fila que se pulsa; devuelve (color, color secundario, pulsada)."""
    r = pygame.Rect(r)
    navegacion.registrar(r, etiqueta)
    color, segundo = M.fila(screen, r, elegida, r.collidepoint(c['mouse']))
    return color, segundo, _pulso(c, r)


def _escudo(screen, t_o_equipo, pos: tuple, alto: int) -> None:
    try:
        screen.blit(camiseta.insignia(t_o_equipo, alto), pos)
    except Exception as e:
        logger.error(f"torneo: sin escudo: {e}")


def _club(c: dict, t: dict, nombre: str):
    """El Equipo de un torneo (para su escudo), reconstruido una sola vez."""
    cache = c['ui'].setdefault('escudos', {})
    llave = (t['id'], nombre)
    if llave not in cache:
        cache[llave] = TL.Equipo.from_dict(t['equipos'][nombre])
    return cache[llave]


def _pie_pista(screen, texto: str, x: int = 24, ancho: int = 940) -> None:
    M.texto(screen, texto, (x, 664), 16, color=M.GRIS, ancla='midleft', ancho=ancho)


# ════════════════════════════════════════════════════════════ portada y palmarés

def rect_plantilla(k: int) -> pygame.Rect:
    return pygame.Rect(428 + (k % 4) * 209, 94 + (k // 4) * 134, 201, 128)


def rect_cartel(k: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA.x + k * 209, R_LISTA.y, 201, 250)


def _senalado(c: dict, r: pygame.Rect) -> bool:
    foco = navegacion.enfocado()
    return r.collidepoint(c['mouse']) or bool(foco and foco['rect'] == r)


def _titulo_seccion(screen, texto: str, x: int, y: int) -> None:
    ancho = M.fuente(24, 'titulo').size(texto)[0] + 40
    M.tira(screen, (x, y - 14, ancho, 28), M.TINTA, 10)
    M.texto(screen, texto, (x + ancho // 2, y + 1), 24, 'titulo', M.PAPEL, 'center')


def _como_va(t: dict) -> tuple:
    """(lo grande, lo chico) del cartel."""
    formato = f"{TL.FORMATOS[t['formato']]} · {len(t['orden'])}"
    if TL.terminado(t):
        return TL.campeon(t), "Campeón · " + str(len(t['orden'])) + " equipos"
    i = TL.fecha_actual(t)
    return (t['fechas'][i]['nombre'] if i is not None else "Sin empezar"), formato


def _heroe(screen, c: dict) -> None:
    """La copa grande, el botón de crear y el último que la levantó."""
    ui, r = c['ui'], R_HEROE
    rojo = TL.COLORES['rojo']

    def crear():
        s = A.fondo(r.size, (r.width // 2, 226), rojo, 20).copy()
        M.trama(s, (0, 330, r.width, 160), [(0, 160), (r.width, 40), (r.width, 160)], 9, 1.9, D.oscuro(rojo, .35))
        pygame.draw.rect(s, M.TINTA, s.get_rect(), 5)
        return s
    screen.blit(M.capa(('héroe copa', r.size), crear), r)
    copa = D.trofeo('champions', 330, 'oro', 7)
    vaiven = math.sin(pygame.time.get_ticks() / 900) * 5 if c['animada'] else 0
    screen.blit(copa, copa.get_rect(center=(r.centerx, r.y + 212 + round(vaiven))))
    M.tira(screen, (r.x + 14, r.y + 398, r.width - 28, 64), M.TINTA, 14)
    for k, linea in enumerate(("Crea tu propio torneo", "personalizado")):
        M.texto(screen, linea, (r.centerx, r.y + 416 + k * 28), 27, 'titulo', M.PAPEL, 'center')
    if _boton(screen, c, R_CREAR, "CREAR TORNEO", principal=True, px=32, estilo='titulo'):
        ui.update(_borrador(), vista='nombre')
    if _boton(screen, c, R_PALMARES, "Palmarés", px=20):
        ui.update(vista='palmares', desde=0)
    if ui.get('vitrina') is None:
        ui['vitrina'] = TL.palmares()
    pie = pygame.Rect(r.x + 5, r.bottom - 42, r.width - 10, 37)
    pygame.draw.rect(screen, M.TINTA, pie)
    ultimo = ui['vitrina'][0] if ui['vitrina'] else None
    M.texto(screen, f"Último campeón: {ultimo.get('campeon', '')}" if ultimo else "La vitrina espera a su primer campeón", pie.center, 17, 'negrita',
            D.claro(A.ORO, .3) if ultimo else M.GRIS_CLARO, 'center', pie.width - 16, 14)


def _jugar_plantilla(ui: dict, cual: str) -> None:
    try:
        if ui.get('base') is None:
            ui['base'] = _cargar_clubes()
        t = PT.crear(cual, ui['base'])
        if not TL.guardar(t):
            ui['aviso'] = "No se pudo guardar el torneo: revisa el disco."
        _abrir_torneo(ui, t)
    except Exception as e:
        logger.error(f"torneo: la plantilla {cual} no salió: {e}", exc_info=True)
        ui['aviso'] = "Ese torneo no se pudo armar. Prueba con CREAR TORNEO."


def _vista_lista(screen, c: dict, estado: dict) -> Optional[str]:
    ui = c['ui']
    if ui.get('lista') is None:
        ui['lista'] = TL.listar()
    lista = ui['lista']
    clic = c['clic']
    if ui.get('borrar'):
        c['clic'] = None                 # con la pregunta abierta, lo de atrás no se pulsa
    M.cabecera(screen, "COPA ALPHA", c['mouse'], "Cualquier club, tus reglas. Va aparte: no suma títulos ni trofeos a tu carrera")
    _heroe(screen, c)

    _titulo_seccion(screen, "Listos para jugar", 428, 76)
    for k, (cual, m) in enumerate(PT.PLANTILLAS.items()):
        r = rect_plantilla(k)
        navegacion.registrar(r, m['titulo'])
        encima = _senalado(c, r)
        screen.blit(A.tarjeta(m, r.size, encima), r)
        if _pulso(c, r):
            _jugar_plantilla(ui, cual)
            return None

    _titulo_seccion(screen, "Tus torneos", 428, 378)
    ui['desde'] = max(0, min(ui.get('desde', 0), len(lista) - FILAS_LISTA))
    if len(lista) > FILAS_LISTA:
        for paso, x, signo in ((-1, 1152, "◀"), (1, 1206, "▶")):
            if _boton(screen, c, (x, 363, 48, 30), signo, 0 <= ui['desde'] + paso <= len(lista) - FILAS_LISTA):
                ui['desde'] += paso
        M.texto(screen, f"{ui['desde'] + 1} a {ui['desde'] + FILAS_LISTA} de {len(lista)}", (1140, 379), 17, 'negrita', M.GRIS, 'midright')
        rueda.zona(R_LISTA, ui['desde'], FILAS_LISTA, len(lista), lambda n: ui.__setitem__('desde', n), paso=1)
    for k in range(FILAS_LISTA):
        r = rect_cartel(k)
        if ui['desde'] + k >= len(lista):
            screen.blit(A.cartel_vacio(r.size, "Aquí va el primero" if not lista and k == 0 else "Libre"), r)
            continue
        item = lista[ui['desde'] + k]
        t = item['torneo']
        if t is None:
            screen.blit(A.cartel("Archivo dañado", (120, 120, 120), 'liga', r.size, "No se puede abrir", os.path.basename(item['ruta'])), r)
        else:
            campeon = TL.campeon(t)
            arriba, abajo = _como_va(t)
            screen.blit(A.cartel(t['nombre'], TL.color_de(t), t['trofeo'], r.size, arriba, abajo, campeon, _club(c, t, campeon) if campeon else None), r)
            navegacion.registrar(r, t['nombre'])
            if _senalado(c, r):
                pygame.draw.rect(screen, M.TINTA, r.inflate(4, 4), 4)
            if _pulso(c, r):
                _abrir_torneo(ui, t)
                return None
        if _boton(screen, c, (r.x, r.bottom + 6, r.width, 30), "Borrar", px=17):
            ui['borrar'] = item

    if ui.get('borrar'):
        item = ui['borrar']
        c['clic'] = clic
        nombre = item['torneo']['nombre'] if item['torneo'] else os.path.basename(item['ruta'])
        dentro = M.ventana(screen, (340, 220, 600, 260), "¿Borrar este torneo?")
        M.texto(screen, nombre, (dentro.centerx, dentro.y + 30), 26, 'negrita', ancla='center', ancho=dentro.width)
        M.texto(screen, "No hay vuelta atrás. El palmarés se conserva.", (dentro.centerx, dentro.y + 70), 17,
                ancla='center', ancho=dentro.width)
        if _boton(screen, c, (370, 402, 260, 48), "Sí, borrar", principal=True):
            TL.borrar(item['ruta'])
            ui.update(borrar=None, lista=None)
        if _boton(screen, c, (650, 402, 260, 48), "Cancelar"):
            ui['borrar'] = None
    return None


def _vista_palmares(screen, c: dict, estado: dict) -> None:
    """La vitrina: cada campeón en su repisa, con la copa que levantó."""
    ui = c['ui']
    lista = TL.palmares()
    mias = sum(1 for x in lista if x.get('mio') and x.get('campeon') == x.get('mio'))
    M.cabecera(screen, "PALMARÉS", c['mouse'], ("Un torneo terminado" if len(lista) == 1 else f"{len(lista)} torneos terminados") + f" · {mias} {'ganado' if mias == 1 else 'ganados'} por ti" if lista else "Los que ya levantaron algo")
    caja = pygame.Rect(24, 62, 1232, 628)
    if not lista:
        M.vineta(screen, caja)
        M.vacio(screen, caja, 'copa', "La vitrina está vacía.", "Termina un torneo y aquí queda la prueba.")
        return
    por_fila, visibles = 4, 8
    filas = -(-len(lista) // por_fila)
    ui['desde'] = max(0, min(ui.get('desde', 0), filas - 2))
    for k, x in enumerate(lista[ui['desde'] * por_fila:][:visibles]):
        r = pygame.Rect(24 + (k % por_fila) * 304, 64 + (k // por_fila) * 314, 296, 306)
        navegacion.registrar(r, x.get('nombre', ''))

        def crear():
            s = pygame.Surface(r.size)
            color, trofeo = TL.color_de(x), x.get('trofeo') if x.get('trofeo') in dict(TL.TROFEOS) else 'liga'
            s.blit(A.fondo(r.size, (100, 142), color), (0, 0))
            copa = D.trofeo(trofeo, 178, 'oro', 4)
            s.blit(copa, copa.get_rect(center=(100, 140)))
            A.medallon(s, A.club_de(x.get('campeon', '')), (222, 142), 52)
            pygame.draw.rect(s, M.TINTA, (0, 0, r.width, 42))
            M.texto(s, x.get('nombre', ''), (r.width // 2, 22), 26, 'titulo', M.PAPEL, 'center', r.width - 16, 15)
            pygame.draw.rect(s, M.PAPEL, (0, 236, r.width, 70))
            pygame.draw.rect(s, M.TINTA, (0, 236, r.width, 3))
            M.texto(s, x.get('campeon', ''), (12, 253), 20, 'negrita', D.legible(color), 'midleft', r.width - 24, 14)
            M.texto(s, f"Segundo: {x.get('segundo', '')}", (12, 274), 15, color=M.TINTA, ancla='midleft', ancho=r.width - 24, minimo=14)
            M.texto(s, f"{x.get('equipos', 0)} equipos · {x.get('fecha', '')}", (12, 293), 15, color=M.GRIS, ancla='midleft', ancho=r.width - 24, minimo=14)
            if x.get('mio') and x.get('mio') == x.get('campeon'):
                M.etiqueta(s, "¡Lo ganaste tú!", (r.width - 8, 50), 16, M.ROJO, 'topright')
            pygame.draw.rect(s, M.TINTA, s.get_rect(), 4)
            return s
        screen.blit(M.capa(('vitrina copa', x.get('id'), x.get('campeon')), crear), r)
    for k in range(len(lista), visibles):
        screen.blit(A.cartel_vacio((296, 306), "Aquí cabe otro"), (24 + (k % por_fila) * 304, 64 + (k // por_fila) * 314))
    M.deslizador(screen, (1244, 64, 10, 620), ui['desde'], 2, filas, caja, lambda n: ui.__setitem__('desde', n))


# ════════════════════════════════════════════════════════════ crear

def _cabecera_paso(screen, c: dict, titulo: str) -> None:
    """El título y las migas: los pasos ya hechos se pueden pulsar para volver."""
    ui = c['ui']
    M.cabecera(screen, titulo, c['mouse'], ui['nombre'] or "Un torneo sin nombre, por ahora")
    actual, color = PASOS[ui['vista']], TL.COLORES[ui['color']]
    for k, (vista, texto) in enumerate((('nombre', "1. Nombre"), ('formato', "2. Formato"), ('equipos', "3. Equipos"), ('reglas', "4. Reglas"))):
        r = pygame.Rect(24 + k * 200, 60, 206, 32)
        hecho = k + 1 < actual
        M.tira(screen, r, color if k + 1 == actual else M.TINTA if hecho else M.PISTA, 12, M.TINTA)
        M.texto(screen, texto, (r.centerx, r.centery + 1), 19, 'negrita', D.sobre(color) if k + 1 == actual else M.PAPEL if hecho else M.GRIS, 'center')
        if hecho:
            navegacion.registrar(r, texto)
            if _pulso(c, r):
                ui['vista'] = vista


def _datos_previa(ui: dict) -> dict:
    clubes = ui.get('clubes') or {}
    nombres = ui['elegidos']
    if ui['vista'] == 'sorteo':
        nombres = _descansan_en_sorteo(ui) + ui['orden']
    return {'color': TL.COLORES[ui['color']], 'trofeo': ui['trofeo'], 'formato': ui['formato'], 'n': ui['n'], 'reglas': ui['reglas'],
            'nombres': nombres, 'medias': {n: clubes[n][3] for n in nombres if n in clubes}, 'clubes': clubes, 'mio': ui['mio']}


def _previa(screen, c: dict, r) -> None:
    A.previa(screen, r, _datos_previa(c['ui']), c['ui'].setdefault('previa', {}), c['dt'], c['animada'])


def _vista_nombre(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    estado['texto_activo'] = True
    for ev in c['teclas']:
        if ev.key == pygame.K_BACKSPACE:
            ui['nombre'] = ui['nombre'][:-1]
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            ui['vista'] = 'formato'
        elif getattr(ev, 'unicode', '') and ev.unicode.isprintable() and len(ui['nombre']) < 36:
            ui['nombre'] += ev.unicode
    _cabecera_paso(screen, c, "NOMBRE Y TROFEO")
    M.etiqueta(screen, "Cómo se llama", (24, 104), 17)
    M.campo(screen, (24, 134, 570, 50), ui['nombre'], True, "Escríbelo, o deja que el juego invente uno")
    if _boton(screen, c, (604, 134, 220, 50), "Sortear nombre"):
        ui['nombre'] = random.choice([n for n in TL.NOMBRES if n != ui['nombre']])
    M.etiqueta(screen, "De qué color", (24, 198), 17)
    for k, (clave, color) in enumerate(TL.COLORES.items()):
        r = pygame.Rect(24 + k * 101, 228, 93, 44)
        navegacion.registrar(r, f"Color {clave}")
        pygame.draw.rect(screen, color, r)
        elegido = ui['color'] == clave
        pygame.draw.rect(screen, M.TINTA, r, 5 if elegido else 2)
        if elegido or r.collidepoint(c['mouse']):
            pygame.draw.rect(screen, M.PAPEL, r.inflate(-10, -10), 3)
        if _pulso(c, r):
            ui['color'] = clave
    M.etiqueta(screen, "Qué se levanta", (24, 286), 17)
    color = TL.COLORES[ui['color']]
    for k, (clave, texto) in enumerate(TL.TROFEOS):
        r = pygame.Rect(24 + k * 202, 316, 194, 312)
        elegido = ui['trofeo'] == clave
        if elegido:
            screen.blit(A.fondo(r.size, (97, 130), color), r)
        else:
            pygame.draw.rect(screen, M.TONO, r)
        copa = D.trofeo(clave, 216, 'oro' if elegido else 'plata', 5)
        screen.blit(copa, copa.get_rect(center=(r.centerx, r.y + 128)))
        pygame.draw.rect(screen, M.TINTA, r, 4 if elegido else 2)
        if _boton(screen, c, (r.x + 12, r.bottom - 58, r.width - 24, 46), texto, marcado=elegido):
            ui['trofeo'] = clave
    cartel = A.cartel(ui['nombre'] or "Sin nombre", color, ui['trofeo'], R_PREVIA.size, TL.FORMATOS[ui['formato']], f"{ui['n']} equipos")
    screen.blit(cartel, R_PREVIA)
    _pie_pista(screen, "Sin nombre, se sortea uno al empezar.")
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR", principal=True, px=24):
        ui['vista'] = 'formato'


def _vista_formato(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    _cabecera_paso(screen, c, "FORMATO")
    fondo = TL.COLORES[ui['color']]
    for k, (clave, texto) in enumerate(TL.FORMATOS.items()):
        r = pygame.Rect(24 + k * 269, 104, 262, 232)
        elegido = ui['formato'] == clave
        M.vineta(screen, r, fondo if elegido else M.PAPEL, con_trama=False)
        color = D.sobre(fondo) if elegido else M.TINTA
        lineas, px = M.lineas_que_caben(texto.upper(), r.width - 24, 38, 'titulo', 2, 24)
        for i, x in enumerate(lineas):
            M.texto(screen, x, (r.centerx, r.y + 50 + (i - (len(lineas) - 1) / 2) * round(px * .92)), px, 'titulo', color, 'center')
        for n, linea in enumerate(M.lineas(" ".join(TEXTO_FORMATO[clave]), r.width - 28, 17, 'texto', 4)):
            M.texto(screen, linea, (r.centerx, r.y + 102 + n * 22), 17, color=color, ancla='center')
        if _boton(screen, c, (r.x + 36, r.bottom - 52, r.width - 72, 40), "Elegido" if elegido else "Elegir", marcado=elegido):
            ui['formato'] = clave
            _poner_cantidad(ui, ui['n'])
    M.vineta(screen, (24, 346, 800, 282))
    M.texto(screen, "Participantes", (424, 374), 24, 'negrita', ancla='center')
    if _boton(screen, c, (246, 410, 80, 80), "-", ui['n'] > 2, px=40):
        _poner_cantidad(ui, ui['n'] - 1)
    M.texto(screen, str(ui['n']), (424, 452), 96, 'titulo', D.legible(fondo), 'center')
    if _boton(screen, c, (522, 410, 80, 80), "+", ui['n'] < _tope(ui), px=40):
        _poner_cantidad(ui, ui['n'] + 1)
    for k, n in enumerate((4, 8, 16, 20, 32)):
        if _boton(screen, c, (182 + k * 98, 518, 92, 40), str(n), n <= _tope(ui), marcado=ui['n'] == n):
            _poner_cantidad(ui, n)
    nota = f"De 2 a {_tope(ui)} equipos."
    if ui['formato'] == 'eliminacion' and TL.descansan(ui['n']):
        nota += f" Con {ui['n']}, los {TL.descansan(ui['n'])} de mejor media descansan la primera ronda."
    M.texto(screen, nota, (424, 592), 17, color=M.GRIS, ancla='center', ancho=770)
    _previa(screen, c, R_PREVIA)
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR", principal=True, px=24):
        ui['vista'] = 'equipos'


def _equilibrar(ui: dict) -> None:
    """Rivales de media parecida: la de tu club o, si solo miras, la del grupo que ya llevas."""
    clubes = ui['clubes']
    if ui['mio']:
        centro = clubes[ui['mio']][3]
    elif ui['elegidos']:
        centro = sum(clubes[n][3] for n in ui['elegidos']) / len(ui['elegidos'])
    else:
        centro = clubes[random.choice(list(clubes))][3]
    otros = sorted((n for n in clubes if n != ui['mio']), key=lambda n: (abs(clubes[n][3] - centro), random.random()))
    cuantos = ui['n'] - (1 if ui['mio'] else 0)
    cerca = random.sample(otros[:max(cuantos + 6, cuantos * 3 // 2)], cuantos)
    ui['elegidos'] = ([ui['mio']] if ui['mio'] else []) + cerca


def _vista_equipos(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    if ui['clubes'] is None:
        ui['clubes'] = ui['base'] = ui.get('base') or _cargar_clubes()
    estado['texto_activo'] = True
    for ev in c['teclas']:
        if ev.key == pygame.K_BACKSPACE:
            ui['busca'], ui['pagina'] = ui['busca'][:-1], 0
        elif (getattr(ev, 'unicode', '') and ev.unicode.isprintable() and ev.key not in (pygame.K_SPACE,) or
              (ev.key == pygame.K_SPACE and ui['busca'])) and len(ui['busca']) < 24:
            ui['busca'], ui['pagina'] = ui['busca'] + ev.unicode, 0
    _cabecera_paso(screen, c, "EQUIPOS")
    tono = TL.COLORES[ui['color']]
    M.campo(screen, (24, 102, 234, 40), ui['busca'], True, "Busca un club")
    pais = P.PAISES[ui['pais']]
    for paso, x, signo in ((-1, 266, "◀"), (1, 500, "▶")):
        if _boton(screen, c, (x, 102, 42, 40), signo):
            ui.update(pais=(ui['pais'] + paso) % len(P.PAISES), division=1, pagina=0, busca='')
    M.texto(screen, "Todos los países" if ui['busca'] else pais['nombre'], (404, 123), 27, 'titulo', ancla='center', ancho=186)
    for div, x in ((1, 550), (2, 628)):
        hay = div == 1 or P.tiene_2a(pais['liga_id'])
        if _boton(screen, c, (x, 102, 74, 40), f"{div}ª div.", hay and not ui['busca'], px=17,
                  marcado=ui['division'] == div and not ui['busca']):
            ui.update(division=div, pagina=0)

    nombres = _origen(ui)
    paginas = max(1, -(-len(nombres) // CLUBES_PAGINA))
    ui['pagina'] = max(0, min(ui['pagina'], paginas - 1))
    M.vineta(screen, R_ORIGEN)
    if not nombres:
        M.vacio(screen, R_ORIGEN, 'lupa', "Nadie con ese nombre.", "Prueba con menos letras.")
    lleno = len(ui['elegidos']) >= ui['n']
    for k, nombre in enumerate(nombres[ui['pagina'] * CLUBES_PAGINA:][:CLUBES_PAGINA]):
        eq, _p, _d, media = ui['clubes'][nombre]
        r = pygame.Rect(R_ORIGEN.x + 5 + (k % 5) * 134, R_ORIGEN.y + 5 + (k // 5) * 110, 132, 107)
        ya = nombre in ui['elegidos']
        navegacion.registrar(r, nombre)
        encima = r.collidepoint(c['mouse'])
        pygame.draw.rect(screen, tono if ya else M.TONO if encima else M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 3 if ya or encima else 1)
        A.medallon(screen, eq, (r.centerx, r.y + 37), 32) if ya else M.insignia(screen, eq, (r.centerx, r.y + 39), 56)
        letra = D.sobre(tono) if ya else M.APAGADO if lleno else M.TINTA
        lineas, px = M.lineas_que_caben(nombre, 122, 15, 'negrita', 2, 14)
        for i, x in enumerate(lineas):
            M.texto(screen, x, (r.centerx, r.y + 85 + (i - (len(lineas) - 1) / 2) * 15), px, 'negrita', letra, 'center', 126, 14)
        M.texto(screen, str(round(media)), (r.right - 7, r.y + 13), 18, 'negrita', letra, 'midright')
        if _pulso(c, r):
            if ya:
                ui['elegidos'].remove(nombre)
                if ui['mio'] == nombre:
                    ui['mio'] = None
            elif not lleno:
                ui['elegidos'].append(nombre)
    if paginas > 1:
        for paso, x, signo in ((-1, R_ORIGEN.x + 220, "◀"), (1, R_ORIGEN.right - 268, "▶")):
            if _boton(screen, c, (x, R_ORIGEN.bottom - 32, 48, 28), signo):
                ui['pagina'] = (ui['pagina'] + paso) % paginas
        M.texto(screen, f"{ui['pagina'] + 1} de {paginas}", (R_ORIGEN.centerx, R_ORIGEN.bottom - 17), 17, ancla='center')
    rueda.zona(R_ORIGEN, ui['pagina'], 1, paginas, lambda n: ui.__setitem__('pagina', n), paso=1)

    M.vineta(screen, R_ELEGIDOS)
    faltan = ui['n'] - len(ui['elegidos'])
    M.texto(screen, f"Elegidos {len(ui['elegidos'])} de {ui['n']}", (R_ELEGIDOS.x + 12, R_ELEGIDOS.y + 20), 26, 'titulo', ancla='midleft')
    M.texto(screen, f"Faltan {faltan}" if faltan else "Completos", (R_ELEGIDOS.right - 12, R_ELEGIDOS.y + 20), 19,
            'negrita', M.ROJO if faltan else M.TINTA, 'midright')
    columnas, por_col = (2, 8) if ui['n'] <= 16 else (3, 11)
    ancho, alto = (R_ELEGIDOS.width - 12) // columnas, 268 // por_col
    for k, nombre in enumerate(list(ui['elegidos'])):
        r = pygame.Rect(R_ELEGIDOS.x + 6 + (k // por_col) * ancho, R_ELEGIDOS.y + 38 + (k % por_col) * alto, ancho - 4, alto - 2)
        eq, mio = ui['clubes'][nombre][0], ui['mio'] == nombre
        color, _s, pulsado = _fila(screen, c, (r.x, r.y, r.width - 30, r.height), nombre, mio)
        _escudo(screen, eq, (r.x + 3, r.y + 2), r.height - 4)
        px = 16 if columnas == 2 else 14
        largo = r.width - 62 - r.height - (44 if mio and columnas == 2 else 0)
        M.texto(screen, A.corto(eq, nombre, px, largo), (r.x + r.height + 6, r.centery), px, 'negrita', color, 'midleft', largo + 20 * (columnas == 3), 14)
        if mio and columnas == 2:
            M.texto(screen, "★ TÚ", (r.right - 36, r.centery), 14, 'negrita', color, 'midright')
        if pulsado:
            ui['mio'] = None if mio else nombre
        if _boton(screen, c, (r.right - 27, r.y, 27, r.height), "X", px=15):
            ui['elegidos'].remove(nombre)
            if mio:
                ui['mio'] = None
    if not ui['elegidos']:
        for k, x in enumerate(("Toca un escudo para invitarlo,", "o deja que los botones de abajo decidan.")):
            M.texto(screen, x, (R_ELEGIDOS.centerx, R_ELEGIDOS.centery + k * 24), 18, color=M.GRIS, ancla='center')
    _previa(screen, c, R_PREVIA_CHICA)

    if _boton(screen, c, (24, 640, 168, 48), "Rellenar al azar", faltan > 0, px=18):
        _rellenar(ui, False)
    if _boton(screen, c, (200, 640, 226, 48), "Rellenar con los mejores", faltan > 0, px=18):
        _rellenar(ui, True)
    if _boton(screen, c, (434, 640, 122, 48), "Equilibrar", px=18):
        _equilibrar(ui)
    if _boton(screen, c, (564, 640, 100, 48), "Vaciar", bool(ui['elegidos']), px=18):
        ui.update(elegidos=[], mio=None)
    M.texto(screen, "Manejas al marcado con ★." if ui['mio'] else "Toca uno de tus elegidos", (676, 654), 16,
            color=M.GRIS, ancla='midleft', ancho=310)
    M.texto(screen, "«Equilibrar» trae rivales de tu nivel." if ui['mio'] else "para manejarlo; si no, solo miras.", (676, 676), 16, color=M.GRIS,
            ancla='midleft', ancho=310)
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR", faltan == 0, principal=True, px=24):
        ui['vista'] = 'reglas'


def _opciones_de(ui: dict, clave: str, reglas: dict) -> tuple:
    if clave == 'grupos':
        return tuple((g, str(g)) for g in TL.opciones_grupos(ui['n']))
    if clave == 'pasan':
        return tuple((p, str(p)) for p in TL.opciones_pasan(ui['n'], reglas['grupos']))
    return REGLAS[clave][2]


def _vista_reglas(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    _cabecera_paso(screen, c, "REGLAS")
    reglas = TL.ajustar_reglas(ui['formato'], ui['n'], ui['reglas'])
    visibles = TL.reglas_visibles(ui['formato'], ui['n'], reglas)
    M.vineta(screen, (24, 102, 800, 528), con_trama=False)
    paso = min(50, 520 // len(visibles))
    for k, clave in enumerate(visibles):
        y = 106 + k * paso
        rotulo, ayuda, _o = REGLAS[clave]
        if clave == 'grupos':
            ayuda = "Tamaños: " + " · ".join(map(str, TL.tamanos_grupos(ui['n'], reglas['grupos'])))
        M.texto(screen, rotulo, (40, y + paso // 2 - 9), 18, 'negrita', ancla='midleft', ancho=300)
        M.texto(screen, ayuda, (40, y + paso // 2 + 10), 15, color=M.GRIS, ancla='midleft', ancho=300, minimo=14)
        opciones = _opciones_de(ui, clave, reglas)
        ancho = min(178, 468 // len(opciones))
        for n, (valor, texto) in enumerate(opciones):
            if _boton(screen, c, (348 + n * ancho, y + paso // 2 - 17, ancho - 6, 34), texto, marcado=reglas[clave] == valor, px=18):
                ui['reglas'][clave] = valor
        pygame.draw.line(screen, M.PISTA, (36, y + paso - 1), (812, y + paso - 1))
    _previa(screen, c, R_PREVIA)
    _pie_pista(screen, "Todo viene puesto: si no quieres pensar, dale a empezar.", ancho=700)
    if _boton(screen, c, (724, 640, 250, 48), "Reglas de siempre"):
        ui['reglas'] = dict(TL.REGLAS_DEFECTO)
    a_mano = reglas['sorteo'] == 'mano' and ui['formato'] != 'liga'
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR" if a_mano else "EMPEZAR", principal=True, px=24):
        if a_mano:
            descansan = _descansan_en_sorteo(ui)
            ui.update(vista='sorteo', orden=[n for n in ui['elegidos'] if n not in descansan], marcado=None)
        else:
            _crear(ui)


def _vista_sorteo(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    _cabecera_paso(screen, c, "SORTEO A MANO")
    orden, reglas = ui['orden'], TL.ajustar_reglas(ui['formato'], ui['n'], ui['reglas'])
    tono = TL.COLORES[ui['color']]

    def casilla(i: int, r: pygame.Rect) -> None:
        nombre = orden[i]
        eq = ui['clubes'][nombre][0]
        color, _s, pulsado = _fila(screen, c, r, nombre, ui['marcado'] == i)
        lado = min(56, r.height - 4)
        _escudo(screen, eq, (r.x + 4, r.centery - lado // 2), lado)
        libre = r.width - lado - 14
        M.texto(screen, A.corto(eq, nombre, 16, libre), (r.x + lado + 10, r.centery), 16, 'negrita', color, 'midleft', libre, 14)
        if pulsado:
            if ui['marcado'] is None:
                ui['marcado'] = i
            else:
                j = ui['marcado']
                orden[i], orden[j] = orden[j], orden[i]
                sonidos.tocar('papel')
                ui['marcado'] = None

    if ui['formato'] == 'grupos':
        i = 0
        tamanos = TL.tamanos_grupos(len(orden), reglas['grupos'])
        alto = 262 if len(tamanos) > 4 else 530
        paso = min(44, (alto - 34) // max(tamanos))
        for g, tam in enumerate(tamanos):
            caja = pygame.Rect(24 + (g % 4) * 310, 100 + (g // 4) * 268, 302, alto if len(tamanos) > 4 else 38 + paso * max(tamanos))
            M.vineta(screen, caja)
            pygame.draw.rect(screen, tono, (caja.x + 3, caja.y + 3, caja.width - 6, 27))
            M.texto(screen, f"Grupo {chr(65 + g)}", (caja.centerx, caja.y + 17), 19, 'negrita', D.sobre(tono), 'center')
            for k in range(tam):
                casilla(i, pygame.Rect(caja.x + 6, caja.y + 33 + k * paso, caja.width - 12, paso - 1))
                i += 1
        abajo = 100 + 38 + paso * max(tamanos) + 10
        if len(tamanos) <= 4 and 628 - abajo > 150:
            _previa(screen, c, (24, abajo, 1232, 628 - abajo))
    else:
        descansan = _descansan_en_sorteo(ui)
        y = 102
        if descansan:
            cortos = ", ".join(ui['clubes'][n][0].corto for n in descansan)
            M.texto(screen, f"Descansan {len(descansan)} (mejor media):", (24, y + 10), 18, 'negrita', ancla='midleft')
            usadas = M.lineas(cortos, 800, 16, 'texto', 4)
            for k, linea in enumerate(usadas):
                M.texto(screen, linea, (24, y + 32 + k * 20), 16, ancla='midleft', ancho=800)
            y += 30 + 20 * len(usadas)
        pares = len(orden) // 2
        columnas = 1 if pares <= 10 else 2
        por_col = -(-pares // columnas)
        alto = min(96, (630 - y) // max(1, por_col))
        ancho = 800 // columnas
        for k in range(pares):
            x, yy = 24 + (k // por_col) * ancho, y + (k % por_col) * alto
            lado = (ancho - 48) // 2
            h = min(72, alto - 4)
            casilla(2 * k, pygame.Rect(x, yy + 2, lado, h))
            M.texto(screen, "vs", (x + lado + 19, yy + 2 + h // 2), 18, 'negrita', D.legible(tono), 'center')
            casilla(2 * k + 1, pygame.Rect(x + lado + 38, yy + 2, lado, h))
        _previa(screen, c, R_PREVIA)
    _pie_pista(screen, "Toca un club y luego otro para cambiarlos de puesto.", ancho=680)
    if _boton(screen, c, (724, 640, 250, 48), "Revolver"):
        random.shuffle(orden)
        ui['marcado'] = None
    if _boton(screen, c, R_CONTINUAR, "EMPEZAR", principal=True, px=24):
        _crear(ui)


# ════════════════════════════════════════════════════════════ el torneo

def _bajas(t: dict) -> str:
    """Quiénes de tu club no pueden jugar."""
    estado_club = t['estado'].get(t['mio']) or {}
    if not estado_club:
        return ""
    nombres = {str(j['id']): j['apellido'] for j in t['equipos'][t['mio']]['jugadores']}
    fuera = [f"{nombres.get(k, '?')} ({'lesión' if x.get('lesion') else 'sanción'})"
             for k, x in estado_club.items() if x.get('lesion') or x.get('sanc')]
    return ("Fuera: " + ", ".join(fuera[:4]) + (f" y {len(fuera) - 4} más" if len(fuera) > 4 else "")) if fuera else ""


def _simular(c: dict, t: dict, que: str) -> None:
    ui = c['ui']
    try:
        if que == 'partido':
            TL.simular(t, TL.proximo(t))
        elif que == 'fecha':
            TL.simular_fecha(t)
        else:
            hechas = lambda x: pantalla_carga.mostrar("SIMULANDO", x['nombre'], (TL.fecha_actual(x) or len(x['fechas'])) / len(x['fechas']))
            try:
                TL.simular_todo(t, hechas)
            finally:
                pantalla_carga.cerrar()
    except Exception as e:
        logger.error(f"torneo: no se pudo simular: {e}", exc_info=True)
        ui['aviso'] = "La simulación se atascó. Nada se perdió: vuelve a intentar."
    if not TL.guardar(t):
        ui['aviso'] = "No se pudo guardar el torneo: revisa el disco."
    ui['ver_fecha'] = None
    if TL.terminado(t):
        ui['tab'] = 'campeon'


def _colores_duelo(a, b) -> tuple:
    """El color de cada lado del próximo partido, distintos entre sí."""
    x, y = identidad.de(a), identidad.de(b)
    ca, cb = tuple(x['principal']), tuple(y['principal'])
    if identidad.distancia(ca, cb) < 130:
        cb = tuple(y['secundario']) if identidad.distancia(ca, y['secundario']) >= 130 else D.claro(cb, .75) if sum(cb) < 380 else D.oscuro(cb, .75)
    return ca, cb


def _cartel_duelo(t: dict, p: dict, club_l, club_v) -> pygame.Surface:
    """El próximo partido: cada mitad con el color de su club, los escudos grandes y el VS."""
    w, h = 846, R_FRANJA.height

    def crear():
        s = pygame.Surface((w, h))
        ca, cb = _colores_duelo(club_l, club_v)
        s.blit(D.rayos((w, h), (w // 2, h // 2), ca, D.oscuro(ca, .14), 22), (0, 0))
        otra = D.rayos((w, h), (w // 2, h // 2), cb, D.oscuro(cb, .14), 22)
        s.blit(D.recortada(otra, [(w // 2 + 26, 0), (w, 0), (w, h), (w // 2 - 26, h)], 0), (0, 0))
        pygame.draw.line(s, M.PAPEL, (w // 2 + 26, 0), (w // 2 - 26, h), 8)
        for k, club in enumerate((club_l, club_v)):
            nombre, lado = (p['l'], p['v'])[k], 1 if k == 0 else -1
            borde = 0 if k == 0 else w
            A.medallon(s, club, (borde + lado * 60, h // 2 + 4), 47)
            # el nombre va en una placa de tinta: se lee sobre cualquier color de camiseta
            lineas, px = M.lineas_que_caben(nombre.upper(), 214, 32, 'titulo', 2, 19)
            ancho = max(M.fuente(px, 'titulo').size(x)[0] for x in lineas) + 26
            alto = len(lineas) * round(px * .95) + 12
            placa = pygame.Rect(0, 0, ancho, alto)
            placa.midleft = (borde + lado * 114 - (0 if k == 0 else ancho), h // 2 + 4)
            pygame.draw.rect(s, M.TINTA, placa)
            tuyo = nombre == t['mio']
            for i, x in enumerate(lineas):
                M.texto(s, x, (placa.centerx, placa.y + 7 + round(px * .95 * (i + .5))), px, 'titulo', D.claro(A.ORO, .3) if tuyo else M.PAPEL, 'center')
            if tuyo:
                M.etiqueta(s, "TÚ", (placa.x if k == 0 else placa.right, placa.bottom + 2), 14, M.ROJO, 'topleft' if k == 0 else 'topright')
        for q, col in ((40, M.TINTA), (34, M.PAPEL)):
            M.poligono(s, [(w / 2 + math.cos(i * math.pi / 12) * q * (1 if i % 2 == 0 else .74), h / 2 + 8 + math.sin(i * math.pi / 12) * q * (1 if i % 2 == 0 else .74))
                           for i in range(24)], col)
        M.texto(s, "VS", (w // 2, h // 2 + 10), 32, 'titulo', M.TINTA, 'center')
        pygame.draw.rect(s, M.TINTA, s.get_rect(), 4)
        return s
    return M.capa(('duelo copa', t['id'], p['l'], p['v'], t['mio']), crear)


def _franja_partido(screen, c: dict, estado: dict, t: dict) -> Optional[str]:
    r, color = R_FRANJA, TL.color_de(t)
    if TL.terminado(t):
        campeon = TL.campeon(t)
        club = _club(c, t, campeon)
        screen.blit(A.fondo(r.size, (90, 66), color, 24), r)
        pygame.draw.rect(screen, M.TINTA, r, 4)
        copa = D.trofeo(t['trofeo'], 112, 'oro', 4)
        screen.blit(copa, copa.get_rect(center=(r.x + 74, r.centery)))
        A.medallon(screen, club, (r.x + 190, r.centery), 50)
        M.poligono(screen, [(r.x + 254, r.y + 16), (r.x + 944, r.y + 16), (r.x + 924, r.bottom - 16), (r.x + 254, r.bottom - 16)], M.TINTA)
        M.texto(screen, f"CAMPEÓN: {campeon.upper()}", (r.x + 274, r.y + 52), 46, 'titulo', D.claro(A.ORO, .2), 'midleft', 630, 22)
        M.texto(screen, "Lo lograste. Que se entere el barrio." if campeon == t['mio'] else
                "Se acabó. A llorar a la casa." if t['mio'] else "Se acabó la fiesta.", (r.x + 276, r.y + 92), 19,
                color=M.PAPEL, ancla='midleft', ancho=620)
        if _boton(screen, c, (r.right - 270, r.y + 40, 250, 52), "Ver el palmarés", principal=True):
            c['ui'].update(vista='palmares', desde=0)
        return None
    ref = TL.proximo(t)
    p = TL.partido(t, ref)
    juego = t['mio'] in (p['l'], p['v'])
    screen.blit(_cartel_duelo(t, p, _club(c, t, p['l']), _club(c, t, p['v'])), r)
    nota = _bajas(t) if juego else ""
    if 'ronda' in p:
        a, b, _va, _vb = TL.global_de(t, p['ronda'], p['cruce'])
        if p.get('pata') == 2:
            llave = t['llaves'][p['ronda']]['cruces'][p['cruce']]
            primero, segundo = (a, b) if p['l'] == llave['a'] else (b, a)
            nota = f"Global: {primero}-{segundo}. " + nota
    M.etiqueta(screen, t['fechas'][ref[0]]['nombre'], (r.x + 423, r.y + 4), 17, M.TINTA, 'midtop', 330)
    if nota:
        M.etiqueta(screen, nota, (r.x + 423, r.bottom - 5), 15, M.ROJO, 'midbottom', 620)
    lado = pygame.Rect(r.x + 846, r.y, r.width - 846, r.height)
    pygame.draw.rect(screen, M.TINTA, lado)
    pygame.draw.rect(screen, color, (lado.x, lado.y, 8, lado.height))
    destino = None
    x, w = lado.x + 18, 178
    if _boton(screen, c, (x, r.y + 8, w * 2 + 6, 48), "JUGAR" if juego else "VER EN VIVO", principal=True, px=32, estilo='titulo'):
        destino = jugar_partido(estado, t, ref)
    if _boton(screen, c, (x, r.y + 62, w, 29), "Simular partido", px=17):
        _simular(c, t, 'partido')
    if _boton(screen, c, (x + w + 6, r.y + 62, w, 29), "Simular la fecha", px=17):
        _simular(c, t, 'fecha')
    nuevo = TL.sin_empezar(t)
    if _boton(screen, c, (x, r.y + 96, w if nuevo else w * 2 + 6, 29), "Simular hasta el final", px=17):
        _simular(c, t, 'todo')
    if nuevo and _boton(screen, c, (x + w + 6, r.y + 96, w, 29), "Cambiar mi club" if t['mio'] else "Manejar un club", px=17):
        c['ui']['vista'] = 'club'
    return destino


def _vista_club(screen, c: dict, estado: dict) -> None:
    """Con quién juegas (solo antes del primer partido)."""
    ui, t = c['ui'], c['ui']['t']
    color = TL.color_de(t)
    M.cabecera(screen, "¿A QUIÉN MANEJAS?", c['mouse'], t['nombre'])
    n = len(t['orden'])
    columnas = 4 if n <= 8 else 8
    filas = -(-n // columnas)
    ancho, alto = 1232 // columnas, min(250, 560 // filas)
    y0 = 62 + (560 - alto * filas) // 2
    elegido = False
    for k, nombre in enumerate(t['orden']):
        r = pygame.Rect(24 + (k % columnas) * ancho + 4, y0 + (k // columnas) * alto + 4, ancho - 8, alto - 8)
        mio, encima, club = nombre == t['mio'], r.collidepoint(c['mouse']), _club(c, t, nombre)
        navegacion.registrar(r, nombre, principal=mio)
        if mio or encima:
            screen.blit(A.fondo(r.size, (r.width // 2, r.height // 2 - 14), color, 14), r)
        else:
            pygame.draw.rect(screen, M.PAPEL, r)
        pygame.draw.rect(screen, M.TINTA, r, 4 if mio or encima else 2)
        radio = min(r.height - 50, r.width - 30) // 2
        A.medallon(screen, club, (r.centerx, r.y + (r.height - 32) // 2), radio)
        pie = pygame.Rect(r.x, r.bottom - 32, r.width, 32)
        pygame.draw.rect(screen, M.TINTA, pie)
        px = 19 if columnas == 4 else 15
        M.texto(screen, A.corto(club, nombre, px, r.width - 60), (pie.x + 8, pie.centery), px, 'negrita', M.PAPEL, 'midleft', r.width - 46, 14)
        M.texto(screen, str(round(t['medias'].get(nombre, 0))), (pie.right - 8, pie.centery), 19, 'titulo', D.claro(A.ORO, .2), 'midright')
        if _pulso(c, r):
            elegido = TL.cambiar_mio(t, nombre)
    _pie_pista(screen, "El número es la media de su once. Con uno más flojito, la fiesta es mejor.", ancho=700)
    if _boton(screen, c, R_CONTINUAR, "Solo mirar", marcado=t['mio'] is None):
        elegido = TL.cambiar_mio(t, None)
    if elegido:
        if not TL.guardar(t):
            ui['aviso'] = "No se pudo guardar el torneo: revisa el disco."
        ui['vista'] = 'torneo'


COLUMNAS_TABLA = (("PJ", 34), ("G", 30), ("E", 30), ("P", 30), ("GF", 34), ("GC", 34), ("DG", 40), ("PTS", 46))


def _tabla(screen, c: dict, t: dict, g: int, r: pygame.Rect, alto: int) -> None:
    """La tabla de un grupo o de la liga. Los que hoy pasan (o el que hoy es campeón) van con el color del torneo."""
    color = TL.color_de(t)
    ancho_cols = sum(w for _t, w in COLUMNAS_TABLA)
    x_cols = r.right - 4 - ancho_cols
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 24))
    M.texto(screen, "Club" if t['formato'] == 'liga' else f"Grupo {chr(65 + g)}", (r.x + 8, r.y + 12), 18, 'negrita', M.PAPEL, 'midleft')
    x = x_cols
    for titulo, w in COLUMNAS_TABLA:
        M.texto(screen, titulo, (x + w // 2, r.y + 12), 14, 'negrita', M.PAPEL, 'center')
        x += w
    pasan = 1 if t['formato'] == 'liga' else t['reglas']['pasan']
    px = 16 if alto < 30 else 18
    for i, f in enumerate(TL.tabla(t, g)):
        y = r.y + 24 + i * alto
        mio, pasa = f['nombre'] == t['mio'], i < pasan
        if mio or pasa:
            pygame.draw.rect(screen, color if mio else D.claro(color, .82), (r.x, y, r.width, alto))
        pygame.draw.rect(screen, color if pasa else M.PISTA, (r.x, y, 26, alto))
        letra = D.sobre(color) if mio else M.TINTA
        yc = y + alto // 2
        club = _club(c, t, f['nombre'])
        M.texto(screen, str(i + 1), (r.x + 13, yc), px, 'negrita', D.sobre(color) if pasa else M.TINTA, 'center')
        lado = min(alto - 3, 32)
        _escudo(screen, club, (r.x + 32, yc - lado // 2), lado)
        x0 = r.x + 40 + lado
        libre = x_cols - x0 - 6
        M.texto(screen, A.corto(club, f['nombre'], px, libre), (x0, yc), px, 'negrita', letra, 'midleft', libre, 14)
        valores = (f['pj'], f['g'], f['e'], f['p'], f['gf'], f['gc'], f"{f['gf'] - f['gc']:+d}" if f['gf'] != f['gc'] else "0", f['pts'])
        x = x_cols
        for n, ((_t, w), v) in enumerate(zip(COLUMNAS_TABLA, valores)):
            M.texto(screen, str(v), (x + w // 2, yc), px + 3 if n == 7 else px - 1, 'negrita' if n == 7 else 'texto', letra, 'center')
            x += w
        pygame.draw.line(screen, M.TINTA if i + 1 == pasan else M.PISTA, (r.x, y + alto - 1), (r.right - 1, y + alto - 1), 3 if i + 1 == pasan else 1)


def _tab_tabla(screen, c: dict, t: dict) -> None:
    ui = c['ui']
    if t['formato'] == 'liga':
        M.vineta(screen, R_CONTENIDO, con_trama=False)
        _tabla(screen, c, t, 0, R_CONTENIDO.inflate(-8, -8), min(44, (R_CONTENIDO.height - 32) // len(t['grupos'][0])))
        return
    paginas = -(-len(t['grupos']) // 4)
    ui['pagina_grupos'] = max(0, min(ui.get('pagina_grupos', 0), paginas - 1))
    desde = ui['pagina_grupos'] * 4
    for k, g in enumerate(range(desde, min(desde + 4, len(t['grupos'])))):
        r = pygame.Rect(24 + (k % 2) * 620, R_CONTENIDO.y + (k // 2) * 228, 612, 224 if len(t['grupos']) > 2 else R_CONTENIDO.height)
        M.vineta(screen, r, con_trama=False)
        _tabla(screen, c, t, g, r.inflate(-8, -8), min(38 if len(t['grupos']) > 2 else 52, (r.height - 32) // max(map(len, t['grupos']))))


def _marcador_llave(t: dict, k: int, i: int) -> tuple:
    """(texto de a, texto de b): los goles de cada uno en el cruce, con los penales entre paréntesis."""
    cruce = t['llaves'][k]['cruces'][i]
    jugados = [p for f in t['fechas'] for p in f['partidos'] if p.get('ronda') == k and p.get('cruce') == i and TL.jugado(p)]
    if not jugados:
        return "", ""
    a, b, _va, _vb = TL.global_de(t, k, i)
    ta, tb = str(a), str(b)
    for p in jugados:
        if p.get('pen'):
            pa, pb = p['pen'] if p['l'] == cruce['a'] else p['pen'][::-1]
            ta, tb = f"{a} ({pa})", f"{b} ({pb})"
    return ta, tb


def _caja_llave(screen, c: dict, t: dict, r: pygame.Rect, k: Optional[int], i: int, en_vuelo: set = frozenset(), toca: bool = False,
                previsto: Optional[dict] = None) -> dict:
    """Un cruce: el que ganó en tinta, el tuyo con el color del torneo. Devuelve {nombre: su fila}."""
    color = TL.color_de(t)
    cruce = t['llaves'][k]['cruces'][i] if k is not None else previsto or {'a': None, 'b': None, 'gana': None}
    pygame.draw.rect(screen, M.PAPEL, r)
    marcas = _marcador_llave(t, k, i) if k is not None and cruce['b'] else ("", "")
    descansa = k == 0 and cruce['a'] and cruce['b'] is None
    filas = {}
    for n, nombre in enumerate((cruce['a'], cruce['b'])):
        fila = pygame.Rect(r.x, r.y + n * r.height // 2, r.width, r.height // 2)
        if nombre is None:
            M.texto(screen, "Descansa" if descansa else "Por definir", (fila.x + 8, fila.centery), 14, color=M.APAGADO, ancla='midleft')
            continue
        filas[nombre] = fila
        if (1 if previsto else k, nombre) in en_vuelo:                         # todavía viene volando desde la ronda anterior
            continue
        gana = cruce['gana'] == nombre and not descansa
        cayo = cruce['gana'] is not None and not gana and not descansa
        mio = nombre == t['mio']
        if gana or (mio and not cayo):
            pygame.draw.rect(screen, color if mio else M.TINTA, fila)
        letra = (D.sobre(color) if mio else M.PAPEL) if gana or (mio and not cayo) else M.GRIS if cayo else M.TINTA
        club = _club(c, t, nombre)
        lado = min(fila.height - 3, 24)
        _escudo(screen, club, (fila.x + 4, fila.centery - lado // 2), lado)
        libre = fila.width - lado - 14 - (M.fuente(17, 'negrita').size(marcas[n])[0] + 12 if marcas[n] else 0)
        px = 16 if fila.height >= 24 else 15
        M.texto(screen, A.corto(club, nombre, px, libre), (fila.x + lado + 9, fila.centery), px, 'negrita', letra, 'midleft', libre, 14)
        M.texto(screen, marcas[n], (fila.right - 7, fila.centery), 17, 'negrita', letra, 'midright')
    pygame.draw.line(screen, M.PISTA, (r.x, r.centery), (r.right - 1, r.centery))
    pygame.draw.rect(screen, color if toca else M.TINTA, r.inflate(4, 4) if toca else r, 4 if toca else M.BORDE_FINO)
    return filas


def _adelantados(t: dict) -> dict:
    """Los que descansan ya tienen casilla en la segunda ronda, aunque todavía no se haya armado: {cruce: {'a', 'b', 'gana'}}."""
    if len(t['llaves']) != 1:
        return {}
    cruces = t['llaves'][0]['cruces']
    pasa = [x['a'] if x['b'] is None else None for x in cruces]
    return {i // 2: {'a': pasa[i], 'b': pasa[i + 1], 'gana': None} for i in range(0, len(cruces) - 1, 2)}


def _nuevos_vuelos(ui: dict, t: dict, animada: bool) -> None:
    """Los que acaban de pasar de ronda desde la última vez que se vio el cuadro salen volando a su casilla nueva."""
    ahora = {(k, x) for k, ronda in enumerate(t['llaves']) for cr in ronda['cruces'] for x in (cr['a'], cr['b']) if x and k}
    ahora |= {(1, x) for cr in _adelantados(t).values() for x in (cr['a'], cr['b']) if x}
    visto = ui.get('visto')
    if visto is None or visto[0] != t['id'] or not animada or TL.terminado(t):
        ui.update(visto=(t['id'], ahora), vuelos=[])
        return
    nuevos = sorted(ahora - visto[1])
    if nuevos:
        ini = pygame.time.get_ticks() + 250
        ui['vuelos'] = [v for v in ui.get('vuelos', []) if v['fin'] > ini] + [
            {'k': k, 'nombre': x, 'ini': ini + n * 90, 'fin': ini + n * 90 + VUELO_MS} for n, (k, x) in enumerate(nuevos)]
        ui['visto'] = (t['id'], ahora)


def _volar(screen, c: dict, t: dict, cajas: dict) -> None:
    ui, ahora = c['ui'], pygame.time.get_ticks()
    for v in ui['vuelos']:
        anterior = [k for k in range(v['k']) if (k, v['nombre']) in cajas]
        if (v['k'], v['nombre']) not in cajas or not anterior:
            continue
        a, b = cajas[(anterior[-1], v['nombre'])], cajas[(v['k'], v['nombre'])]
        q = D.entre(ahora, v['ini'], VUELO_MS)
        q = q * q * (3 - 2 * q)
        x0, y0, x1, y1 = a.right - 14, a.centery, b.x + 16, b.centery
        x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q - math.sin(q * math.pi) * 34
        if q <= 0:
            continue
        pygame.draw.line(screen, TL.color_de(t), (x0, y0), (x, y), 5)
        A.medallon(screen, _club(c, t, v['nombre']), (round(x), round(y)), 17 + round(math.sin(q * math.pi) * 9))
    ui['vuelos'] = [v for v in ui['vuelos'] if v['fin'] > ahora]


def _tab_cuadro(screen, c: dict, t: dict) -> None:
    ui, color = c['ui'], TL.color_de(t)
    M.vineta(screen, R_CONTENIDO, con_trama=False)
    if not t['llaves']:
        M.vacio(screen, R_CONTENIDO, 'copa', "El cuadro se arma al acabar los grupos.", f"Pasan {t['reglas']['pasan']} por grupo.")
        ui['visto'] = (t['id'], set())
        return
    _nuevos_vuelos(ui, t, c['animada'])
    primeras = len(t['llaves'][0]['cruces'])
    rondas = primeras.bit_length()          # 1 cruce → 1 ronda, 16 → 5
    normales = [k for k, x in enumerate(t['llaves']) if not x.get('tercero')]
    tercero = next((k for k, x in enumerate(t['llaves']) if x.get('tercero')), None)
    partido_en_dos = primeras > 8
    ancho = (R_CONTENIDO.width - 16) // rondas
    arriba, alto = R_CONTENIDO.y + 36, R_CONTENIDO.height - 42
    hueco = 34 if rondas < 5 else 26
    ancho_caja = min(330, ancho - hueco)
    pygame.draw.rect(screen, M.TINTA, (R_CONTENIDO.x, R_CONTENIDO.y, R_CONTENIDO.width, 32))
    ref = TL.proximo(t)
    ahora = TL.partido(t, ref) if ref else {}
    rects = {}
    for col in range(rondas):
        total = primeras >> col
        desde, cuantos = 0, total
        if partido_en_dos and total > 1:
            cuantos = total // 2
            desde = cuantos * ui.get('lado', 0)
        x = R_CONTENIDO.x + 8 + col * ancho + (ancho - ancho_caja) // 2
        k = normales[col] if col < len(normales) else None
        es_ahora = k is not None and ahora.get('ronda') == k
        if es_ahora:
            M.tira(screen, (x, R_CONTENIDO.y + 3, ancho_caja, 26), color, 8)
        M.texto(screen, TL.nombre_ronda(total * 2), (x + ancho_caja // 2, R_CONTENIDO.y + 17), 18, 'negrita', D.sobre(color) if es_ahora else M.PAPEL, 'center', ancho_caja - 20, 14)
        paso = alto / cuantos
        for n in range(cuantos):
            h = int(min(60, paso - 4))
            rects[(col, desde + n)] = (pygame.Rect(x, int(arriba + n * paso + (paso - h) / 2), ancho_caja, h), k)
    for (col, i), (r, k) in rects.items():                  # los caminos: con color cuando ya hay ganador
        siguiente = rects.get((col + 1, i // 2))
        if siguiente is None:
            continue
        s = siguiente[0]
        hecho = k is not None and t['llaves'][k]['cruces'][i]['gana'] is not None
        medio = (r.right + s.x) // 2
        pygame.draw.lines(screen, color if hecho else M.APAGADO, False, [(r.right, r.centery), (medio, r.centery), (medio, s.centery), (s.x, s.centery)], 5 if hecho else 3)
    previstos = _adelantados(t)
    en_vuelo, cajas = {(v['k'], v['nombre']) for v in ui.get('vuelos', [])}, {}
    for (col, i), (r, k) in rects.items():
        toca = k is not None and ahora.get('ronda') == k and ahora.get('cruce') == i
        cajas.update({(k, nombre): fila for nombre, fila in _caja_llave(
            screen, c, t, r, k, i, en_vuelo, toca, previstos.get(i) if col == 1 else None).items()})
    final = rects[(rondas - 1, 0)][0]
    if rondas >= 2:
        libre = final.y - arriba - 8
        if libre >= 70:
            copa = D.trofeo(t['trofeo'], min(150, libre), 'oro' if TL.terminado(t) else 'plata', 3)
            screen.blit(copa, copa.get_rect(midbottom=(final.centerx, final.y - 6)))
    else:
        for x in (R_CONTENIDO.x + 210, R_CONTENIDO.right - 210):
            copa = D.trofeo(t['trofeo'], 300, 'oro', 4)
            screen.blit(copa, copa.get_rect(center=(x, final.centery)))
    if t['reglas']['tercero'] and rondas >= 2:
        r = pygame.Rect(final.x, R_CONTENIDO.bottom - 66, ancho_caja, 56)
        M.texto(screen, "Tercer puesto", (r.centerx, r.y - 13), 17, 'negrita', ancla='center')
        toca = tercero is not None and ahora.get('ronda') == tercero
        cajas.update({(tercero, nombre): fila for nombre, fila in _caja_llave(screen, c, t, r, tercero, 0, en_vuelo, toca).items()})
    if ui.get('vuelos'):
        _volar(screen, c, t, cajas)


def _tab_resultados(screen, c: dict, t: dict) -> None:
    ui = c['ui']
    M.vineta(screen, R_CONTENIDO, con_trama=False)
    ultima = len(t['fechas']) - 1
    if ui.get('ver_fecha') is None:       # la última con algo jugado
        jugadas = [i for i, f in enumerate(t['fechas']) if any(TL.jugado(p) for p in f['partidos'])]
        ui['ver_fecha'] = jugadas[-1] if jugadas else 0
    i = ui['ver_fecha'] = max(0, min(ui['ver_fecha'], ultima))
    for paso, x, signo in ((-1, R_CONTENIDO.x + 260, "◀"), (1, R_CONTENIDO.right - 308, "▶")):
        if _boton(screen, c, (x, R_CONTENIDO.y + 8, 48, 36), signo, 0 <= i + paso <= ultima):
            ui['ver_fecha'] = i + paso
    M.texto(screen, t['fechas'][i]['nombre'], (R_CONTENIDO.centerx, R_CONTENIDO.y + 27), 30, 'titulo', ancla='center', ancho=640)
    partidos = t['fechas'][i]['partidos']
    columnas = 1 if len(partidos) <= 8 else 2
    por_col = -(-len(partidos) // columnas)
    alto = min(54, (R_CONTENIDO.height - 56) // max(1, por_col))
    ancho = (R_CONTENIDO.width - 16) // columnas
    for n, p in enumerate(partidos):
        r = pygame.Rect(R_CONTENIDO.x + 8 + (n // por_col) * ancho, R_CONTENIDO.y + 50 + (n % por_col) * alto, ancho - 8, alto)
        color, segundo = M.fila(screen, r, t['mio'] in (p['l'], p['v']))
        medio, lado = r.centerx, r.width // 2 - 116
        for k, nombre in enumerate((p['l'], p['v'])):
            club = _club(c, t, nombre)
            visible = nombre if M.fuente(18, 'negrita').size(nombre)[0] <= lado else club.corto
            x = medio - 58 if k == 0 else medio + 58
            M.texto(screen, visible, (x, r.centery), 18, 'negrita', color, 'midright' if k == 0 else 'midleft', lado, 14)
            _escudo(screen, club, (r.x + 8 if k == 0 else r.right - 36, r.centery - 14), 28)
        if TL.jugado(p):
            M.texto(screen, f"{p['gl']} - {p['gv']}", (medio, r.centery - (7 if p.get('pen') or p.get('prorroga') else 0)), 24, 'titulo', color, 'center')
            if p.get('pen'):
                M.texto(screen, f"pen. {p['pen'][0]}-{p['pen'][1]}", (medio, r.centery + 13), 14, color=segundo, ancla='center')
            elif p.get('prorroga'):
                M.texto(screen, "prórroga", (medio, r.centery + 13), 14, color=segundo, ancla='center')
        else:
            M.texto(screen, "por jugar", (medio, r.centery), 15, color=segundo, ancla='center')


def _tab_goleadores(screen, c: dict, t: dict) -> None:
    for n, (llave, titulo, unidad) in enumerate((('goles', "Goleadores", "goles"), ('asistencias', "Asistentes", "pases de gol"))):
        r = pygame.Rect(24 + n * 620, R_CONTENIDO.y, 612, R_CONTENIDO.height)
        M.vineta(screen, r, con_trama=False)
        y = M.titulo_bloque(screen, r, titulo, unidad)
        filas = TL.goleadores(t, llave)
        if not filas:
            M.texto(screen, "Nadie todavía. Los arcos siguen vírgenes.", (r.centerx, r.centery), 18, color=M.GRIS, ancla='center')
        for k, (jugador, club, cuantos) in enumerate(filas):
            alto = (r.bottom - y - 8) // 10
            fila = pygame.Rect(r.x + 8, y + 4 + k * alto, r.width - 16, alto)
            color, segundo = M.fila(screen, fila, club == t['mio'])
            eq = _club(c, t, club)
            M.texto(screen, str(k + 1), (fila.x + 18, fila.centery), 20, 'negrita', color, 'center')
            _escudo(screen, eq, (fila.x + 36, fila.centery - 15), 30)
            M.texto(screen, jugador, (fila.x + 74, fila.centery), 19, 'negrita', color, 'midleft', 250, 14)
            M.texto(screen, eq.corto, (fila.x + 336, fila.centery), 16, color=segundo, ancla='midleft', ancho=190)
            M.texto(screen, str(cuantos), (fila.right - 14, fila.centery), 30, 'titulo', color, 'midright')


def _tab_campeon(screen, c: dict, t: dict) -> None:
    r, color, campeon = R_CONTENIDO, TL.color_de(t), TL.campeon(t)
    M.vineta(screen, r, con_trama=False)
    foto = M.capa(('campeón tab', t['id'], campeon), lambda: D.recortada(A.lamina_campeon(campeon, (640, r.height), color), [
        (0, 0), (640, 0), (556, r.height), (0, r.height)], 5))
    screen.blit(foto, r)
    pygame.draw.rect(screen, M.TINTA, r, 4)
    copa = D.trofeo(t['trofeo'], 200, 'oro', 4)
    screen.blit(copa, copa.get_rect(center=(r.right - 110, r.y + 122)))
    x = r.x + 650
    M.tira(screen, (x, r.y + 24, 176, 42), color, 12, M.TINTA)
    M.texto(screen, "CAMPEÓN", (x + 88, r.y + 46), 34, 'titulo', D.sobre(color), 'center')
    lineas, px = M.lineas_que_caben(campeon.upper(), 340, 50, 'titulo', 2, 24)
    for i, linea in enumerate(lineas):
        M.texto(screen, linea, (x, r.y + 102 + i * round(px * .95)), px, 'titulo', ancla='midleft')
    for k, (puesto, nombre) in enumerate(zip(("Segundo", "Tercero"), t['podio'][1:])):
        y = r.y + 236 + k * 56
        M.etiqueta(screen, puesto, (x - 14, y), 17)
        M.insignia(screen, _club(c, t, nombre), (x + 100, y + 13), 44)
        M.texto(screen, nombre, (x + 132, y + 14), 24, 'negrita', ancla='midleft', ancho=430, minimo=15)
    for k, (llave, texto) in enumerate((('goles', "Goleador"), ('asistencias', "Asistidor"))):
        mejor = TL.goleadores(t, llave, 1)
        if mejor:
            y = r.y + 370 + k * 36
            M.texto(screen, texto, (x - 24, y), 18, color=M.GRIS, ancla='midleft')
            M.texto(screen, f"{mejor[0][0]} · {mejor[0][2]}", (x + 74, y), 22, 'negrita', D.legible(color), 'midleft', 480, 15)


def _vista_celebra(screen, c: dict, estado: dict) -> None:
    """La fiesta del campeón. La primera pulsación la adelanta; la segunda sigue."""
    ui, t = c['ui'], c['ui']['t']
    campeon = TL.campeon(t)
    if ui.get('fiesta') is None:
        A.lamina_campeon(campeon, (640, 520), TL.color_de(t))          # se pinta antes de arrancar el reloj
        ui['fiesta'] = pygame.time.get_ticks()
        from alpha_football import sonidos
        sonidos.tocar('gol_estallido')
    ms = pygame.time.get_ticks() - ui['fiesta']
    if ms < A.CELEBRA_MS and (c['clic'] or any(e.key in navegacion.ACEPTAR for e in c['teclas'])):
        ui['fiesta'] -= A.CELEBRA_MS
        ms, c['clic'] = ms + A.CELEBRA_MS, None
    A.celebracion(screen, t, _club(c, t, campeon), ms)
    if ms < A.CELEBRA_MS:
        navegacion.modal()
        navegacion.propio()
        return
    M.texto(screen, "Lo lograste. Que se entere el barrio." if campeon == t['mio'] else "Se acabó. A llorar a la casa." if t['mio'] else "Se acabó la fiesta. Que barra otro.",
            (40, 660), 24, 'negrita', D.sobre(TL.color_de(t)), 'midleft', 900)
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR", principal=True, px=24):
        ui['vista'] = 'torneo'


def _adelantar_fiesta(t: dict) -> None:
    """Con la final armada, el taller pinta la foto de los dos finalistas: la celebración entra sin tirón."""
    ronda = t['llaves'][-1]
    if ronda.get('tercero') or len(ronda['cruces']) != 1:
        return
    from alpha_football.ui import vinetas
    for nombre in (ronda['cruces'][0]['a'], ronda['cruces'][0]['b']):
        if not A.pintada(nombre, (640, 520), TL.color_de(t)):
            vinetas.encargar(('copa', t['id'], nombre), lambda n=nombre: A.lamina_campeon(n, (640, 520), TL.color_de(t)))


def _vista_torneo(screen, c: dict, estado: dict) -> Optional[str]:
    ui, t = c['ui'], c['ui']['t']
    M.cabecera(screen, t['nombre'].upper(), c['mouse'],
               f"{TL.FORMATOS[t['formato']]} · {len(t['orden'])}" if len(t['nombre']) < 30 else "")
    destino = _franja_partido(screen, c, estado, t)
    if TL.terminado(t) and ui.get('vivo'):                  # se acaba de definir, simulando o jugando
        ui.update(vivo=False, tab='campeon', fiesta=None)
        if c['animada']:
            ui['vista'] = 'celebra'
            c['clic'], c['teclas'] = None, []
            _vista_celebra(screen, c, estado)
            return None
    if destino or ui['vista'] != 'torneo':
        return destino
    if c['animada'] and t['llaves'] and not TL.terminado(t):
        _adelantar_fiesta(t)
    pestanas = [('campeon', "El campeón")] if TL.terminado(t) else []
    if t['formato'] != 'eliminacion':
        pestanas.append(('tabla', "Tabla" if t['formato'] == 'liga' else "Grupos"))
    if t['formato'] != 'liga':
        pestanas.append(('cuadro', "Cuadro"))
    pestanas += [('resultados', "Resultados"), ('goleadores', "Goleadores")]
    for k, (clave, texto) in enumerate(pestanas):
        if _boton(screen, c, (24 + k * 176, Y_TABS, 170, 34), texto, marcado=ui['tab'] == clave, px=18, pestana='torneo',
                  activa=ui['tab'] == clave):
            ui['tab'] = clave
        if ui['tab'] == clave:
            pygame.draw.rect(screen, TL.color_de(t), (24 + k * 176, Y_TABS + 30, 170, 6))
    if ui['tab'] == 'cuadro' and t['llaves'] and len(t['llaves'][0]['cruces']) > 8:      # demasiadas llaves: por mitades
        for n, texto in enumerate(("Lado A", "Lado B")):
            if _boton(screen, c, (1010 + n * 126, Y_TABS, 120, 34), texto, marcado=ui.get('lado', 0) == n, px=17):
                ui['lado'] = n
    if ui['tab'] == 'tabla' and len(t['grupos']) > 4:
        paginas = -(-len(t['grupos']) // 4)
        if _boton(screen, c, (1010, Y_TABS, 246, 34), f"Más grupos ({ui.get('pagina_grupos', 0) + 1} de {paginas})", px=17):
            ui['pagina_grupos'] = (ui.get('pagina_grupos', 0) + 1) % paginas
    {'campeon': _tab_campeon, 'tabla': _tab_tabla, 'cuadro': _tab_cuadro, 'resultados': _tab_resultados,
     'goleadores': _tab_goleadores}[ui['tab']](screen, c, t)
    return None


VISTAS = {'lista': _vista_lista, 'nombre': _vista_nombre, 'formato': _vista_formato, 'equipos': _vista_equipos,
          'reglas': _vista_reglas, 'sorteo': _vista_sorteo, 'torneo': _vista_torneo, 'palmares': _vista_palmares,
          'club': _vista_club, 'celebra': _vista_celebra}


def _salir(estado: dict) -> str:
    estado.pop('tl', None)
    estado['menu_step'] = 'main'
    return 'menu'


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    if estado.get('torneo_libre'):        # se volvió por un camino de error: la carrera vuelve a su sitio
        salir_de_partido(estado)
    ui = estado.setdefault('tl', {})
    ui.setdefault('vista', 'lista')
    clic, teclas, volver = None, [], False
    for ev in pygame.event.get():
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            clic = ev.pos
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                volver = True
            else:
                teclas.append(ev)
        elif ev.type == pygame.QUIT:
            pygame.event.post(ev)
            return None
    estado['texto_activo'] = False
    try:
        if volver or (clic and M.R_VOLVER.collidepoint(clic) and not ui.get('borrar')):
            clic, teclas = None, []
            if ui.get('borrar'):
                ui['borrar'] = None
            elif ui['vista'] == 'lista':
                return _salir(estado)
            elif ui['vista'] == 'palmares' and ui.get('t') and ui.get('tab') == 'campeon':
                ui['vista'] = 'torneo'
            else:
                ui['vista'] = ATRAS[ui['vista']]
                if ui['vista'] == 'lista':
                    ui.update(lista=None, t=None, desde=0, vitrina=None)
        M.papel(screen)
        ahora = pygame.time.get_ticks()
        c = {'ui': ui, 'clic': clic, 'teclas': teclas, 'mouse': pygame.mouse.get_pos(),
             'animada': bool(estado.get('animaciones', True)), 'dt': min(100, ahora - ui.get('tick', ahora))}
        ui['tick'] = ahora
        vista = ui['vista']
        destino = VISTAS[vista](screen, c, estado)
        if destino:
            return destino
        if ui.get('aviso'):
            ui.setdefault('aviso_desde', pygame.time.get_ticks())
            if pygame.time.get_ticks() - ui['aviso_desde'] < 4000:
                M.aviso(screen, ui['aviso'], (640, 620), malo=True)
            else:
                ui.pop('aviso', None)
                ui.pop('aviso_desde', None)
        return None
    except Exception as e:
        logger.error(f"Error en la pantalla de torneo ({ui.get('vista')}): {e}", exc_info=True)
        return _salir(estado)
