# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantallas de la Copa Alpha (lógica en torneo_libre.py)
Lista de torneos → crear (nombre, formato, equipos, reglas, sorteo a mano) → el torneo → palmarés.
El partido usa el camino del amistoso: aquí se aparta la carrera antes de jugar y se devuelve al volver.
"""
from __future__ import annotations

import logging
import os
import random
import unicodedata
from typing import Optional

import pygame

from alpha_football import paises as P, torneo_libre as TL
from alpha_football.ui import camiseta, manga as M, navegacion, pantalla_carga, trofeos

logger = logging.getLogger(__name__)

# Lo que es de la carrera (o de otro partido): se aparta mientras se juega uno del torneo y vuelve intacto
CARRERA = ('mi_equipo', 'liga', 'equipos', 'alineacion_activa', 'datos_carrera', 'primera_division', 'segunda_division',
           'copas', 'partido_actual', 'temporada', 'jornada', 'transfer_log', 'historial', 'slot_activo', 'match_mode',
           'team_contexto', 'team_equipo_objetivo', 'team_modo_prepartido', 'amis_local', 'amis_visitante', 'amis_mio',
           'charla_previa', 'prepartido_charla', 'postpartido')

R_CONTINUAR = pygame.Rect(996, 640, 260, 48)
R_CREAR = pygame.Rect(916, 372, 324, 60)
R_PALMARES = pygame.Rect(916, 444, 324, 48)
R_LISTA = pygame.Rect(24, 70, 852, 618)
FILAS_LISTA = 9
R_ORIGEN = pygame.Rect(24, 116, 560, 512)
R_ELEGIDOS = pygame.Rect(600, 116, 656, 512)
CLUBES_PAGINA = 20
R_CONTENIDO = pygame.Rect(24, 196, 1232, 494)
PASOS = {'nombre': 1, 'formato': 2, 'equipos': 3, 'reglas': 4, 'sorteo': 4}
ATRAS = {'nombre': 'lista', 'formato': 'nombre', 'equipos': 'formato', 'reglas': 'equipos', 'sorteo': 'reglas',
         'torneo': 'lista', 'palmares': 'lista'}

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
    return {'nombre': '', 'trofeo': 'champions', 'formato': 'eliminacion', 'n': 8, 'elegidos': [], 'mio': None,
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
    t = TL.crear(ui['nombre'], ui['trofeo'], ui['formato'], [ui['clubes'][n][0] for n in nombres], reglas, ui['mio'])
    TL.guardar(t)
    _abrir_torneo(ui, t)


def _abrir_torneo(ui: dict, t: dict) -> None:
    ui.update(vista='torneo', t=t, tab='campeon' if TL.terminado(t) else 'cuadro' if t['formato'] == 'eliminacion' else 'tabla',
              ver_fecha=None, pagina_grupos=0, lado=0)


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


# ════════════════════════════════════════════════════════════ lista y palmarés

def _vista_lista(screen, c: dict, estado: dict) -> Optional[str]:
    ui = c['ui']
    if ui.get('lista') is None:
        ui['lista'] = TL.listar()
    lista = ui['lista']
    M.cabecera(screen, "COPA ALPHA", c['mouse'], "Crea tu propio torneo personalizado")
    M.vineta(screen, R_LISTA)
    ui['desde'] = max(0, min(ui.get('desde', 0), len(lista) - FILAS_LISTA))
    if not lista:
        M.vacio(screen, R_LISTA, 'copa', "Aún no hay torneos.", "Arma el primero con CREAR TORNEO.")
    for k, item in enumerate(lista[ui['desde']:ui['desde'] + FILAS_LISTA]):
        r = pygame.Rect(R_LISTA.x + 6, R_LISTA.y + 8 + k * 67, R_LISTA.width - 32, 64)
        t = item['torneo']
        zona = pygame.Rect(r.x, r.y, r.width - 124, r.height)
        if t is None:
            color, segundo = M.fila(screen, zona)
            titulo, sub = "Archivo dañado", f"{os.path.basename(item['ruta'])}: no se puede abrir."
            color = M.ROJO
        else:
            color, segundo, pulsada = _fila(screen, c, zona, t['nombre'])
            i = TL.fecha_actual(t)
            como = f"Campeón: {TL.campeon(t)}" if TL.terminado(t) else f"Va en: {t['fechas'][i]['nombre']}" if i is not None else ""
            titulo = t['nombre']
            sub = f"{TL.FORMATOS[t['formato']]} · {len(t['orden'])} equipos · {como}"
            trofeos.trofeo(screen, t['trofeo'], (r.x + 30, r.centery), 50, 3 if color == M.PAPEL else 0)
            if pulsada:
                _abrir_torneo(ui, t)
                return None
        M.texto(screen, titulo, (r.x + 64, r.y + 21), 24, 'negrita', color, 'midleft', zona.width - 76)
        M.texto(screen, sub, (r.x + 64, r.y + 47), 16, color=segundo, ancla='midleft', ancho=zona.width - 76)
        if _boton(screen, c, (r.right - 112, r.y + 14, 108, 36), "Borrar", px=17):
            ui['borrar'] = item
    M.deslizador(screen, (R_LISTA.right - 16, R_LISTA.y + 8, 8, R_LISTA.height - 16), ui['desde'], FILAS_LISTA, len(lista),
                 R_LISTA, lambda n: ui.__setitem__('desde', n))

    caja = pygame.Rect(900, 70, 356, 618)
    M.vineta(screen, caja, M.TONO)
    trofeos.trofeo(screen, 'champions', (caja.centerx, 222), 230)
    if _boton(screen, c, R_CREAR, "CREAR TORNEO", principal=True, px=28):
        ui.update(_borrador(), vista='nombre')
    if _boton(screen, c, R_PALMARES, "Palmarés"):
        ui.update(vista='palmares', desde=0)
    for k, frase in enumerate(("Cualquier club de cualquier país,", "las reglas que se te ocurran", "y ni un peso de tu carrera en juego.")):
        M.texto(screen, frase, (caja.centerx, 530 + k * 24), 17, color=M.GRIS, ancla='center', ancho=caja.width - 30)

    if ui.get('borrar'):
        item = ui['borrar']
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
    ui = c['ui']
    lista = TL.palmares()
    M.cabecera(screen, "PALMARÉS", c['mouse'], "Los que ya levantaron algo")
    caja = pygame.Rect(24, 70, 1232, 618)
    M.vineta(screen, caja)
    if not lista:
        M.vacio(screen, caja, 'copa', "La vitrina está vacía.", "Termina un torneo y aquí queda la prueba.")
    ui['desde'] = max(0, min(ui.get('desde', 0), len(lista) - 9))
    for k, x in enumerate(lista[ui['desde']:ui['desde'] + 9]):
        r = pygame.Rect(caja.x + 8, caja.y + 8 + k * 67, caja.width - 36, 64)
        color, segundo = M.fila(screen, r)
        trofeos.trofeo(screen, x.get('trofeo', 'liga'), (r.x + 34, r.centery), 52)
        M.texto(screen, x.get('nombre', ''), (r.x + 72, r.y + 21), 24, 'negrita', color, 'midleft', 440)
        M.texto(screen, f"{TL.FORMATOS.get(x.get('formato'), '')} · {x.get('equipos', 0)} equipos · {x.get('fecha', '')}",
                (r.x + 72, r.y + 47), 16, color=segundo, ancla='midleft', ancho=440)
        M.texto(screen, f"Campeón: {x.get('campeon', '')}", (r.x + 540, r.y + 21), 22, 'negrita',
                M.ROJO if x.get('campeon') == x.get('mio') else color, 'midleft', 640)
        M.texto(screen, f"Segundo: {x.get('segundo', '')}", (r.x + 540, r.y + 47), 16, color=segundo, ancla='midleft', ancho=640)
    M.deslizador(screen, (caja.right - 18, caja.y + 8, 8, caja.height - 16), ui['desde'], 9, len(lista), caja,
                 lambda n: ui.__setitem__('desde', n))


# ════════════════════════════════════════════════════════════ crear

def _cabecera_paso(screen, c: dict, titulo: str) -> None:
    M.cabecera(screen, titulo, c['mouse'], f"Copa Alpha · paso {PASOS[c['ui']['vista']]} de 4")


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
    M.etiqueta(screen, "Cómo se llama", (24, 76), 17)
    M.campo(screen, (24, 108, 900, 52), ui['nombre'], True, "Escríbelo, o deja que el juego invente uno")
    if _boton(screen, c, (940, 108, 316, 52), "Sortear nombre"):
        ui['nombre'] = random.choice([n for n in TL.NOMBRES if n != ui['nombre']])
    M.etiqueta(screen, "Qué se levanta", (24, 186), 17)
    for k, (clave, texto) in enumerate(TL.TROFEOS):
        r = pygame.Rect(24 + k * 310, 220, 302, 390)
        elegido = ui['trofeo'] == clave
        M.vineta(screen, r, M.TINTA if elegido else M.PAPEL, con_trama=not elegido)
        trofeos.trofeo(screen, clave, (r.centerx, r.y + 170), 250, 5 if elegido else 0)
        if _boton(screen, c, (r.x + 30, r.bottom - 66, r.width - 60, 46), texto, marcado=elegido):
            ui['trofeo'] = clave
    _pie_pista(screen, "Sin nombre, se sortea uno al empezar.")
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR", principal=True, px=24):
        ui['vista'] = 'formato'


def _vista_formato(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    _cabecera_paso(screen, c, "FORMATO")
    for k, (clave, texto) in enumerate(TL.FORMATOS.items()):
        r = pygame.Rect(24 + k * 414, 80, 404, 236)
        elegido = ui['formato'] == clave
        M.vineta(screen, r, M.TINTA if elegido else M.PAPEL, con_trama=False)
        color = M.PAPEL if elegido else M.TINTA
        M.texto(screen, texto.upper(), (r.centerx, r.y + 56), 42, 'titulo', color, 'center', r.width - 30)
        for n, linea in enumerate(TEXTO_FORMATO[clave]):
            M.texto(screen, linea, (r.centerx, r.y + 112 + n * 26), 18, color=color, ancla='center', ancho=r.width - 30)
        if _boton(screen, c, (r.x + 72, r.bottom - 62, r.width - 144, 44), "Elegido" if elegido else "Elegir", marcado=elegido):
            ui['formato'] = clave
            _poner_cantidad(ui, ui['n'])
    M.vineta(screen, (24, 340, 1232, 280))
    M.texto(screen, "Participantes", (640, 374), 24, 'negrita', ancla='center')
    if _boton(screen, c, (462, 410, 80, 80), "-", ui['n'] > 2, px=40):
        _poner_cantidad(ui, ui['n'] - 1)
    M.texto(screen, str(ui['n']), (640, 452), 96, 'titulo', ancla='center')
    if _boton(screen, c, (738, 410, 80, 80), "+", ui['n'] < _tope(ui), px=40):
        _poner_cantidad(ui, ui['n'] + 1)
    for k, n in enumerate((4, 8, 16, 20, 32)):
        if _boton(screen, c, (398 + k * 98, 518, 92, 40), str(n), n <= _tope(ui), marcado=ui['n'] == n):
            _poner_cantidad(ui, n)
    nota = f"De 2 a {_tope(ui)} equipos."
    if ui['formato'] == 'eliminacion' and TL.descansan(ui['n']):
        nota += f" Con {ui['n']}, los {TL.descansan(ui['n'])} de mejor media descansan la primera ronda."
    M.texto(screen, nota, (640, 590), 17, color=M.GRIS, ancla='center', ancho=1200)
    if _boton(screen, c, R_CONTINUAR, "CONTINUAR", principal=True, px=24):
        ui['vista'] = 'equipos'


def _vista_equipos(screen, c: dict, estado: dict) -> None:
    ui = c['ui']
    if ui['clubes'] is None:
        ui['clubes'] = _cargar_clubes()
    estado['texto_activo'] = True
    for ev in c['teclas']:
        if ev.key == pygame.K_BACKSPACE:
            ui['busca'], ui['pagina'] = ui['busca'][:-1], 0
        elif (getattr(ev, 'unicode', '') and ev.unicode.isprintable() and ev.key not in (pygame.K_SPACE,) or
              (ev.key == pygame.K_SPACE and ui['busca'])) and len(ui['busca']) < 24:
            ui['busca'], ui['pagina'] = ui['busca'] + ev.unicode, 0
    _cabecera_paso(screen, c, "EQUIPOS")
    M.campo(screen, (24, 64, 344, 42), ui['busca'], True, "Busca un club por su nombre")
    pais = P.PAISES[ui['pais']]
    for paso, x, signo in ((-1, 380, "◀"), (1, 764, "▶")):
        if _boton(screen, c, (x, 64, 48, 42), signo):
            ui.update(pais=(ui['pais'] + paso) % len(P.PAISES), division=1, pagina=0, busca='')
    M.texto(screen, "Todos los países" if ui['busca'] else pais['nombre'], (596, 85), 30, 'titulo', ancla='center', ancho=324)
    for div, x in ((1, 828), (2, 996)):
        hay = div == 1 or P.tiene_2a(pais['liga_id'])
        if _boton(screen, c, (x, 64, 160, 42), f"{div}ª división", hay and not ui['busca'],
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
        r = pygame.Rect(R_ORIGEN.x + 6 + (k % 2) * 276, R_ORIGEN.y + 6 + (k // 2) * 45, 272, 43)
        ya = nombre in ui['elegidos']
        color, segundo, pulsado = _fila(screen, c, r, nombre, ya)
        _escudo(screen, eq, (r.x + 4, r.y + 6), 30)
        M.texto(screen, nombre if M.fuente(16, 'negrita').size(nombre)[0] <= 190 else eq.corto, (r.x + 40, r.centery), 16,
                'negrita', color, 'midleft', 190, 14)
        M.texto(screen, str(round(media)), (r.right - 8, r.centery), 18, 'negrita', segundo, 'midright')
        if pulsado:
            if ya:
                ui['elegidos'].remove(nombre)
                if ui['mio'] == nombre:
                    ui['mio'] = None
            elif not lleno:
                ui['elegidos'].append(nombre)
    for paso, x, signo in ((-1, R_ORIGEN.x + 150, "◀"), (1, R_ORIGEN.right - 198, "▶")):
        if _boton(screen, c, (x, R_ORIGEN.bottom - 44, 48, 36), signo, paginas > 1):
            ui['pagina'] = (ui['pagina'] + paso) % paginas
    M.texto(screen, f"{ui['pagina'] + 1} de {paginas}", (R_ORIGEN.centerx, R_ORIGEN.bottom - 26), 17, ancla='center')

    M.vineta(screen, R_ELEGIDOS)
    faltan = ui['n'] - len(ui['elegidos'])
    M.texto(screen, f"Elegidos {len(ui['elegidos'])} de {ui['n']}", (R_ELEGIDOS.x + 14, R_ELEGIDOS.y + 22), 30, 'titulo', ancla='midleft')
    M.texto(screen, f"Faltan {faltan}" if faltan else "Completos", (R_ELEGIDOS.right - 14, R_ELEGIDOS.y + 22), 20,
            'negrita', M.ROJO if faltan else M.TINTA, 'midright')
    for k, nombre in enumerate(list(ui['elegidos'])):
        r = pygame.Rect(R_ELEGIDOS.x + 8 + (k // 16) * 322, R_ELEGIDOS.y + 44 + (k % 16) * 27, 318, 26)
        eq, mio = ui['clubes'][nombre][0], ui['mio'] == nombre
        color, _s, pulsado = _fila(screen, c, (r.x, r.y, r.width - 34, r.height), nombre, mio)
        _escudo(screen, eq, (r.x + 3, r.y + 3), 20)
        largo = 214 if mio else 254
        M.texto(screen, nombre if M.fuente(16, 'negrita').size(nombre)[0] <= largo else eq.corto, (r.x + 28, r.centery), 16,
                'negrita', color, 'midleft', largo, 14)
        if mio:
            M.texto(screen, "★ TÚ", (r.right - 40, r.centery), 14, 'negrita', color, 'midright')
        if pulsado:
            ui['mio'] = None if mio else nombre
        if _boton(screen, c, (r.right - 30, r.y + 1, 28, 24), "X", px=15):
            ui['elegidos'].remove(nombre)
            if mio:
                ui['mio'] = None
    if not ui['elegidos']:
        M.texto(screen, "Toca un club a la izquierda para invitarlo.", (R_ELEGIDOS.centerx, R_ELEGIDOS.centery), 18,
                color=M.GRIS, ancla='center')

    if _boton(screen, c, (24, 640, 250, 48), "Rellenar al azar", faltan > 0):
        _rellenar(ui, False)
    if _boton(screen, c, (284, 640, 280, 48), "Rellenar con los mejores", faltan > 0):
        _rellenar(ui, True)
    if _boton(screen, c, (574, 640, 140, 48), "Vaciar", bool(ui['elegidos'])):
        ui.update(elegidos=[], mio=None)
    M.texto(screen, "Manejas al marcado con ★." if ui['mio'] else "Toca un elegido para manejarlo;", (728, 654), 16,
            color=M.GRIS, ancla='midleft', ancho=256)
    M.texto(screen, "Tócalo otra vez y solo miras." if ui['mio'] else "si no, solo miras.", (728, 676), 16, color=M.GRIS,
            ancla='midleft', ancho=256)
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
    M.vineta(screen, (24, 62, 1232, 570), con_trama=False)
    for k, clave in enumerate(visibles):
        y = 68 + k * 43
        rotulo, ayuda, _o = REGLAS[clave]
        M.texto(screen, rotulo, (44, y + 21), 20, 'negrita', ancla='midleft', ancho=290)
        if clave == 'grupos':
            ayuda = "Tamaños: " + " · ".join(map(str, TL.tamanos_grupos(ui['n'], reglas['grupos'])))
        M.texto(screen, ayuda, (350, y + 21), 16, color=M.GRIS, ancla='midleft', ancho=318)
        opciones = _opciones_de(ui, clave, reglas)
        ancho = min(178, 552 // len(opciones))
        for n, (valor, texto) in enumerate(opciones):
            if _boton(screen, c, (688 + n * ancho, y + 3, ancho - 6, 36), texto, marcado=reglas[clave] == valor, px=18):
                ui['reglas'][clave] = valor
        pygame.draw.line(screen, M.PISTA, (40, y + 42), (1240, y + 42))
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

    def casilla(i: int, r: pygame.Rect) -> None:
        nombre = orden[i]
        eq = ui['clubes'][nombre][0]
        color, _s, pulsado = _fila(screen, c, r, nombre, ui['marcado'] == i)
        _escudo(screen, eq, (r.x + 4, r.centery - 11), 22)
        M.texto(screen, nombre if M.fuente(16, 'negrita').size(nombre)[0] <= r.width - 36 else eq.corto, (r.x + 32, r.centery), 16,
                'negrita', color, 'midleft', r.width - 36, 14)
        if pulsado:
            if ui['marcado'] is None:
                ui['marcado'] = i
            else:
                j = ui['marcado']
                orden[i], orden[j] = orden[j], orden[i]
                ui['marcado'] = None

    if ui['formato'] == 'grupos':
        i = 0
        for g, tam in enumerate(TL.tamanos_grupos(len(orden), reglas['grupos'])):
            caja = pygame.Rect(24 + (g % 4) * 310, 70 + (g // 4) * 282, 302, 274)
            M.vineta(screen, caja)
            M.etiqueta(screen, f"Grupo {chr(65 + g)}", (caja.x + 10, caja.y + 8), 17)
            for k in range(tam):
                casilla(i, pygame.Rect(caja.x + 6, caja.y + 40 + k * 29, caja.width - 12, 28))
                i += 1
    else:
        descansan = _descansan_en_sorteo(ui)
        y = 70
        if descansan:
            cortos = ", ".join(ui['clubes'][n][0].corto for n in descansan)
            M.texto(screen, f"Descansan {len(descansan)} (mejor media):", (24, y + 10), 18, 'negrita', ancla='midleft')
            usadas = M.lineas(cortos, 1232, 16, 'texto', 3)
            for k, linea in enumerate(usadas):
                M.texto(screen, linea, (24, y + 32 + k * 20), 16, ancla='midleft', ancho=1232)
            y += 30 + 20 * len(usadas)
        pares = len(orden) // 2
        columnas = 1 if pares <= 6 else 2
        por_col = -(-pares // columnas)
        alto = min(52, (630 - y) // max(1, por_col))
        ancho = 1232 // columnas
        for k in range(pares):
            x, yy = 24 + (k // por_col) * ancho, y + (k % por_col) * alto
            lado = (ancho - 70) // 2
            casilla(2 * k, pygame.Rect(x, yy + 2, lado, min(36, alto - 3)))
            M.texto(screen, "vs", (x + lado + 27, yy + 2 + min(36, alto - 3) // 2), 18, 'negrita', ancla='center')
            casilla(2 * k + 1, pygame.Rect(x + lado + 54, yy + 2, lado, min(36, alto - 3)))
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


def _franja_partido(screen, c: dict, estado: dict, t: dict) -> Optional[str]:
    r = pygame.Rect(24, 60, 1232, 92)
    M.vineta(screen, r, con_trama=False)
    if TL.terminado(t):
        campeon = TL.campeon(t)
        trofeos.trofeo(screen, t['trofeo'], (r.x + 50, r.centery), 76)
        M.texto(screen, f"CAMPEÓN: {campeon.upper()}", (r.x + 104, r.y + 36), 46, 'titulo', ancla='midleft', ancho=760)
        M.texto(screen, "Lo lograste. Que se entere el barrio." if campeon == t['mio'] else
                "Se acabó. A llorar a la casa." if t['mio'] else "Se acabó la fiesta.", (r.x + 106, r.y + 70), 18,
                color=M.GRIS, ancla='midleft', ancho=760)
        if _boton(screen, c, (r.right - 270, r.y + 22, 250, 48), "Ver el palmarés", principal=True):
            c['ui'].update(vista='palmares', desde=0)
        return None
    ref = TL.proximo(t)
    p = TL.partido(t, ref)
    juego = t['mio'] in (p['l'], p['v'])
    M.etiqueta(screen, t['fechas'][ref[0]]['nombre'], (r.x + 12, r.y + 8), 15, ancho=300)
    for k, nombre in enumerate((p['l'], p['v'])):
        x = r.x + 12 + k * 348
        club = _club(c, t, nombre)
        _escudo(screen, club, (x, r.y + 34), 40)
        M.texto(screen, nombre if M.fuente(20, 'negrita').size(nombre)[0] <= 260 else club.corto, (x + 48, r.y + 54), 20,
                'negrita', M.ROJO if nombre == t['mio'] else M.TINTA, 'midleft', 260, 14)
    M.texto(screen, "vs", (r.x + 340, r.y + 54), 18, 'negrita', ancla='center')
    nota = _bajas(t) if juego else ""
    if 'ronda' in p:
        a, b, _va, _vb = TL.global_de(t, p['ronda'], p['cruce'])
        if p.get('pata') == 2:
            llave = t['llaves'][p['ronda']]['cruces'][p['cruce']]
            primero, segundo = (a, b) if p['l'] == llave['a'] else (b, a)
            nota = f"Global: {primero}-{segundo}. " + nota
    if nota:
        M.texto(screen, nota, (r.x + 320, r.y + 20), 15, color=M.ROJO, ancla='midleft', ancho=390)
    destino = None
    if _boton(screen, c, (r.x + 726, r.y + 8, 240, 40), "JUGAR" if juego else "VER EN VIVO", principal=True, px=24):
        destino = jugar_partido(estado, t, ref)
    if _boton(screen, c, (r.x + 726, r.y + 52, 240, 34), "Simular partido", px=18):
        _simular(c, t, 'partido')
    if _boton(screen, c, (r.x + 974, r.y + 8, 248, 40), "Simular la fecha", px=18):
        _simular(c, t, 'fecha')
    if _boton(screen, c, (r.x + 974, r.y + 52, 248, 34), "Simular hasta el final", px=18):
        _simular(c, t, 'todo')
    return destino


COLUMNAS_TABLA = (("PJ", 34), ("G", 30), ("E", 30), ("P", 30), ("GF", 34), ("GC", 34), ("DG", 40), ("PTS", 44))


def _tabla(screen, c: dict, t: dict, g: int, r: pygame.Rect, alto: int) -> None:
    ancho_cols = sum(w for _t, w in COLUMNAS_TABLA)
    x_cols = r.right - 4 - ancho_cols
    pygame.draw.rect(screen, M.TINTA, (r.x, r.y, r.width, 22))
    M.texto(screen, "Club" if t['formato'] == 'liga' else f"Grupo {chr(65 + g)}", (r.x + 8, r.y + 11), 15, 'negrita', M.PAPEL, 'midleft')
    x = x_cols
    for titulo, w in COLUMNAS_TABLA:
        M.texto(screen, titulo, (x + w // 2, r.y + 11), 14, 'negrita', M.PAPEL, 'center')
        x += w
    pasan = 1 if t['formato'] == 'liga' else t['reglas']['pasan']
    for i, f in enumerate(TL.tabla(t, g)):
        y = r.y + 22 + i * alto
        mio = f['nombre'] == t['mio']
        if mio:
            pygame.draw.rect(screen, M.ROJO, (r.x, y, r.width, alto))
        color = M.PAPEL if mio else M.TINTA
        yc = y + alto // 2
        club = _club(c, t, f['nombre'])
        M.texto(screen, str(i + 1), (r.x + 14, yc), 15, 'negrita', color, 'center')
        _escudo(screen, club, (r.x + 28, yc - min(alto - 2, 22) // 2), min(alto - 2, 22))
        libre = x_cols - r.x - 60
        M.texto(screen, f['nombre'] if M.fuente(16, 'negrita').size(f['nombre'])[0] <= libre else club.corto, (r.x + 56, yc), 16,
                'negrita', color, 'midleft', libre, 14)
        valores = (f['pj'], f['g'], f['e'], f['p'], f['gf'], f['gc'], f"{f['gf'] - f['gc']:+d}" if f['gf'] != f['gc'] else "0", f['pts'])
        x = x_cols
        for n, ((_t, w), v) in enumerate(zip(COLUMNAS_TABLA, valores)):
            M.texto(screen, str(v), (x + w // 2, yc), 15, 'negrita' if n == 7 else 'texto', color, 'center')
            x += w
        linea = pygame.Rect(r.x, y + alto - 1, r.width, 1)
        pygame.draw.line(screen, M.TINTA if i + 1 == pasan else M.PISTA, linea.topleft, linea.topright, 3 if i + 1 == pasan else 1)


def _tab_tabla(screen, c: dict, t: dict) -> None:
    ui = c['ui']
    if t['formato'] == 'liga':
        M.vineta(screen, R_CONTENIDO, con_trama=False)
        _tabla(screen, c, t, 0, R_CONTENIDO.inflate(-8, -8), min(34, (R_CONTENIDO.height - 30) // len(t['grupos'][0])))
        return
    paginas = -(-len(t['grupos']) // 4)
    ui['pagina_grupos'] = max(0, min(ui.get('pagina_grupos', 0), paginas - 1))
    desde = ui['pagina_grupos'] * 4
    for k, g in enumerate(range(desde, min(desde + 4, len(t['grupos'])))):
        r = pygame.Rect(24 + (k % 2) * 620, R_CONTENIDO.y + (k // 2) * 249, 612, 245)
        M.vineta(screen, r, con_trama=False)
        _tabla(screen, c, t, g, r.inflate(-8, -8), 26)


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


def _caja_llave(screen, c: dict, t: dict, r: pygame.Rect, k: Optional[int], i: int) -> None:
    cruce = t['llaves'][k]['cruces'][i] if k is not None else {'a': None, 'b': None, 'gana': None}
    pygame.draw.rect(screen, M.PAPEL, r)
    marcas = _marcador_llave(t, k, i) if k is not None and cruce['b'] else ("", "")
    descansa = k == 0 and cruce['a'] and cruce['b'] is None
    for n, nombre in enumerate((cruce['a'], cruce['b'])):
        fila = pygame.Rect(r.x, r.y + n * r.height // 2, r.width, r.height // 2)
        gana = nombre is not None and cruce['gana'] == nombre and not descansa
        if gana or (nombre and nombre == t['mio']):
            pygame.draw.rect(screen, M.TINTA if gana else M.ROJO, fila)
        color = M.PAPEL if gana or (nombre and nombre == t['mio']) else M.TINTA
        if nombre is None:
            M.texto(screen, "Descansa" if descansa else "Por definir", (fila.x + 8, fila.centery), 14, color=M.GRIS, ancla='midleft')
            continue
        libre = fila.width - 66
        club = _club(c, t, nombre)
        _escudo(screen, club, (fila.x + 3, fila.centery - 9), 18)
        M.texto(screen, nombre if M.fuente(15, 'negrita').size(nombre)[0] <= libre else club.corto, (fila.x + 24, fila.centery), 15,
                'negrita', color, 'midleft', libre, 14)
        M.texto(screen, marcas[n], (fila.right - 6, fila.centery), 15, 'negrita', color, 'midright')
    pygame.draw.rect(screen, M.TINTA, r, M.BORDE_FINO)
    pygame.draw.line(screen, M.PISTA, (r.x, r.centery), (r.right - 1, r.centery))


def _tab_cuadro(screen, c: dict, t: dict) -> None:
    ui = c['ui']
    M.vineta(screen, R_CONTENIDO, con_trama=False)
    if not t['llaves']:
        M.vacio(screen, R_CONTENIDO, 'copa', "El cuadro se arma al acabar los grupos.", f"Pasan {t['reglas']['pasan']} por grupo.")
        return
    primeras = len(t['llaves'][0]['cruces'])
    rondas = primeras.bit_length()          # 1 cruce → 1 ronda, 16 → 5
    normales = [k for k, x in enumerate(t['llaves']) if not x.get('tercero')]
    tercero = next((k for k, x in enumerate(t['llaves']) if x.get('tercero')), None)
    partido_en_dos = primeras > 8
    ancho = (R_CONTENIDO.width - 16) // rondas
    arriba, alto = R_CONTENIDO.y + 38, R_CONTENIDO.height - 44
    for col in range(rondas):
        total = primeras >> col
        desde, cuantos = 0, total
        if partido_en_dos and total > 1:
            cuantos = total // 2
            desde = cuantos * ui.get('lado', 0)
        x = R_CONTENIDO.x + 8 + col * ancho
        M.texto(screen, TL.nombre_ronda(total * 2), (x + ancho // 2 - 5, R_CONTENIDO.y + 20), 17, 'negrita', ancla='center', ancho=ancho - 14)
        k = normales[col] if col < len(normales) else None
        paso = alto / cuantos
        for n in range(cuantos):
            h = int(min(52, paso - 3))
            r = pygame.Rect(x, int(arriba + n * paso + (paso - h) / 2), ancho - 12, h)
            _caja_llave(screen, c, t, r, k, desde + n)
    if t['reglas']['tercero'] and rondas >= 2:
        x = R_CONTENIDO.x + 8 + (rondas - 1) * ancho
        r = pygame.Rect(x, R_CONTENIDO.bottom - 62, ancho - 12, 52)
        M.texto(screen, "Tercer puesto", (r.centerx, r.y - 14), 17, 'negrita', ancla='center')
        _caja_llave(screen, c, t, r, tercero, 0)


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
            M.texto(screen, f"{p['gl']} - {p['gv']}", (medio, r.centery - (7 if p.get('pen') else 0)), 24, 'titulo', color, 'center')
            if p.get('pen'):
                M.texto(screen, f"pen. {p['pen'][0]}-{p['pen'][1]}", (medio, r.centery + 13), 14, color=segundo, ancla='center')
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
            fila = pygame.Rect(r.x + 8, y + 4 + k * 44, r.width - 16, 44)
            color, segundo = M.fila(screen, fila, club == t['mio'])
            eq = _club(c, t, club)
            M.texto(screen, str(k + 1), (fila.x + 18, fila.centery), 20, 'negrita', color, 'center')
            _escudo(screen, eq, (fila.x + 36, fila.centery - 15), 30)
            M.texto(screen, jugador, (fila.x + 74, fila.centery), 19, 'negrita', color, 'midleft', 250, 14)
            M.texto(screen, eq.corto, (fila.x + 336, fila.centery), 16, color=segundo, ancla='midleft', ancho=190)
            M.texto(screen, str(cuantos), (fila.right - 14, fila.centery), 30, 'titulo', color, 'midright')


def _tab_campeon(screen, c: dict, t: dict) -> None:
    r = R_CONTENIDO
    M.vineta(screen, r, con_trama=False)
    centro = pygame.Rect(r.x + 3, r.y + 3, r.width - 6, r.height - 6)
    M.velocidad(screen, centro, (330, centro.height // 2), 5, 26, M.PISTA, .5)
    trofeos.trofeo(screen, t['trofeo'], (r.x + 330, r.centery), 420, 6)
    campeon = TL.campeon(t)
    club = _club(c, t, campeon)
    _escudo(screen, club, (r.x + 640, r.y + 40), 130)
    M.texto(screen, "CAMPEÓN", (r.x + 790, r.y + 72), 40, 'titulo', M.ROJO, 'midleft')
    M.texto(screen, campeon, (r.x + 790, r.y + 122), 40, 'titulo', ancla='midleft', ancho=420, minimo=20)
    for k, (puesto, nombre) in enumerate(zip(("Segundo", "Tercero"), t['podio'][1:])):
        y = r.y + 230 + k * 62
        M.etiqueta(screen, puesto, (r.x + 640, y), 17)
        M.texto(screen, nombre, (r.x + 760, y + 14), 24, 'negrita', ancla='midleft', ancho=450)
    for k, (llave, texto) in enumerate((('goles', "Goleador"), ('asistencias', "Asistidor"))):
        mejor = TL.goleadores(t, llave, 1)
        if mejor:
            M.texto(screen, f"{texto}: {mejor[0][0]} ({mejor[0][2]})", (r.x + 640, r.y + 390 + k * 34), 20, ancla='midleft', ancho=560)


def _vista_torneo(screen, c: dict, estado: dict) -> Optional[str]:
    ui, t = c['ui'], c['ui']['t']
    M.cabecera(screen, t['nombre'].upper(), c['mouse'],
               f"{TL.FORMATOS[t['formato']]} · {len(t['orden'])}" if len(t['nombre']) < 30 else "")
    destino = _franja_partido(screen, c, estado, t)
    if destino or ui['vista'] != 'torneo':
        return destino
    pestanas = [('campeon', "El campeón")] if TL.terminado(t) else []
    if t['formato'] != 'eliminacion':
        pestanas.append(('tabla', "Tabla" if t['formato'] == 'liga' else "Grupos"))
    if t['formato'] != 'liga':
        pestanas.append(('cuadro', "Cuadro"))
    pestanas += [('resultados', "Resultados"), ('goleadores', "Goleadores")]
    for k, (clave, texto) in enumerate(pestanas):
        if _boton(screen, c, (24 + k * 176, 158, 170, 34), texto, marcado=ui['tab'] == clave, px=18, pestana='torneo',
                  activa=ui['tab'] == clave):
            ui['tab'] = clave
    if ui['tab'] == 'cuadro' and t['llaves'] and len(t['llaves'][0]['cruces']) > 8:      # demasiadas llaves: por mitades
        for n, texto in enumerate(("Lado A", "Lado B")):
            if _boton(screen, c, (1010 + n * 126, 158, 120, 34), texto, marcado=ui.get('lado', 0) == n, px=17):
                ui['lado'] = n
    if ui['tab'] == 'tabla' and len(t['grupos']) > 4:
        paginas = -(-len(t['grupos']) // 4)
        if _boton(screen, c, (1010, 158, 246, 34), f"Más grupos ({ui.get('pagina_grupos', 0) + 1} de {paginas})", px=17):
            ui['pagina_grupos'] = (ui.get('pagina_grupos', 0) + 1) % paginas
    {'campeon': _tab_campeon, 'tabla': _tab_tabla, 'cuadro': _tab_cuadro, 'resultados': _tab_resultados,
     'goleadores': _tab_goleadores}[ui['tab']](screen, c, t)
    return None


VISTAS = {'lista': _vista_lista, 'nombre': _vista_nombre, 'formato': _vista_formato, 'equipos': _vista_equipos,
          'reglas': _vista_reglas, 'sorteo': _vista_sorteo, 'torneo': _vista_torneo, 'palmares': _vista_palmares}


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
                    ui.update(lista=None, t=None, desde=0)
        M.papel(screen)
        c = {'ui': ui, 'clic': clic, 'teclas': teclas, 'mouse': pygame.mouse.get_pos()}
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
