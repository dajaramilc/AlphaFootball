# -*- coding: utf-8 -*-
"""
ALPHA FOOTBALL — Pantallas de los Retos (lógica en retos.py, arte en retos_arte.py)
Portada con el protagonista y el estante → la página del reto → (once de oferta / tanda de penales / partido) → el final con las medallas.
El partido usa el camino del amistoso, como la Copa Alpha: aquí se aparta la carrera y se devuelve al volver.
"""
from __future__ import annotations

import json
import logging
import math
from datetime import date, datetime
from typing import Optional

import pygame

from alpha_football import identidad, retos as R, tanda as TD, torneo_libre as TL
from alpha_football.ui import dos_tintas as D, laminas as L, manga as M, navegacion, pantalla_carga, retos_arte as A, rueda

logger = logging.getLogger(__name__)

# Lo que es de la carrera (o de otro partido): se aparta mientras se juega uno del reto y vuelve intacto
CARRERA = ('mi_equipo', 'liga', 'equipos', 'alineacion_activa', 'datos_carrera', 'primera_division', 'segunda_division',
           'copas', 'partido_actual', 'temporada', 'jornada', 'transfer_log', 'historial', 'slot_activo', 'match_mode',
           'team_contexto', 'team_equipo_objetivo', 'team_modo_prepartido', 'amis_local', 'amis_visitante', 'amis_mio',
           'charla_previa', 'prepartido_charla', 'postpartido')
LIMPIAR = ('sim_resultado', 'prepartido_resultado', 'prepartido_paso', 'prepartido_kbd_focus', 'sim_penales_resuelto',
           'sim_penales_marcador', 'revision_once', 'revision_ok')

ORDEN = list(R.RETOS)
R_SPLASH = pygame.Rect(24, 60, 1232, 406)              # el protagonista de la portada
R_JUGAR_YA = pygame.Rect(48, 402, 246, 50)
R_HISTORIA = pygame.Rect(306, 402, 176, 50)
R_ESTANTE = pygame.Rect(24, 474, 1232, 220)            # los catorce tomos y las 42 medallas
R_CAMINO = pygame.Rect(24, 512, 800, 178)
R_MEDALLAS = pygame.Rect(836, 62, 420, 273)
R_REGLAS = pygame.Rect(836, 344, 420, 186)
R_CAMBIAR = pygame.Rect(1052, 582, 204, 42)
R_REINICIAR = pygame.Rect(836, 582, 204, 42)
R_JUGAR = pygame.Rect(836, 632, 420, 58)
R_LISTA_OFERTA = pygame.Rect(20, 146, 1240, 470)
R_ARMAR = pygame.Rect(20, 632, 220, 56)
R_BORRAR = pygame.Rect(252, 632, 220, 56)
R_LISTO = pygame.Rect(988, 632, 272, 58)
R_REPETIR = pygame.Rect(496, 630, 238, 56)
R_OTRO = pygame.Rect(748, 630, 238, 56)
R_GALERIA = pygame.Rect(1000, 630, 238, 56)
CAMBIO_MS = 420
ESPERA_MS, CAIDA_MS, ENTRE_MS = 560, 380, 620
RADIO_FINAL = 48


# ════════════════════════════════════════════════════════════ datos

def _clubes(ui: dict) -> dict:
    """{nombre: Equipo} de toda la base (con lo editado); se carga una sola vez."""
    if ui.get('clubes') is None:
        from alpha_football.ui.torneo_libre_screen import _cargar_clubes
        ui['clubes'] = {n: v[0] for n, v in R.clubes_fijos(_cargar_clubes).items()}
    return ui['clubes']


def _hoy() -> str:
    return date.today().isoformat()


def _en_curso(ui: dict, rid: str) -> Optional[dict]:
    """La corrida a medias de ese reto; None si no hay, está dañada o es de otro día."""
    t = ui['datos']['curso'].get(rid)
    if not R.valida(t) or (rid == 'diario' and t.get('fecha') != _hoy()):
        return None
    return t


def _guardar(ui: dict) -> None:
    if not R.guardar(ui['datos']):
        ui['aviso'] = "No se pudo guardar el avance: revisa el disco."


def _corrida(ui: dict, rid: str) -> dict:
    """La que está a medias o una nueva (que todavía no se guarda)."""
    t = _en_curso(ui, rid) or ui.get('nueva', {}).get(rid)
    if t is None:
        t = R.nueva_corrida(rid, _clubes(ui), _hoy())
        ui.setdefault('nueva', {})[rid] = t
    return t


def _fijar(ui: dict, t: dict) -> None:
    ui['datos']['curso'][t['reto']] = t
    ui.get('nueva', {}).pop(t['reto'], None)


def _terminar(ui: dict, t: dict) -> None:
    """La corrida acabó: se anotan las medallas y se muestra el final (una vez)."""
    nuevas = R.registrar_fin(ui['datos'], t)
    ui['datos']['curso'].pop(t['reto'], None)
    ui.get('nueva', {}).pop(t['reto'], None)
    ui.update(vista='final', fin=t, nuevas=nuevas, fin_desde=None, tanda=None)
    _guardar(ui)


# ════════════════════════════════════════════════════════════ el partido (por el camino del amistoso)

def jugar_partido(estado: dict, t: dict, ref: tuple) -> str:
    """Aparta la carrera y deja el partido listo en el prepartido."""
    p = R.partido(t, ref)
    local, visitante = R.equipo(t, p['l']), R.equipo(t, p['v'])
    mio = local if t['mio'] == p['l'] else visitante
    carrera = {k: estado.pop(k) for k in CARRERA if k in estado}
    estado.update(mi_equipo=None, liga=None, match_mode='amistoso', amis_local=local, amis_visitante=visitante, amis_mio=mio)
    meta = R.RETOS[t['reto']]
    ida = f" (ida {p['previo'][0]} - {p['previo'][1]})" if p.get('previo') else ""
    estado['reto_partido'] = {'t': t, 'ref': ref, 'equipos': (local, visitante), 'carrera': carrera,
                              'rotulo': f"{meta['titulo']} · {t['fechas'][ref[0]]['nombre']}{ida}",
                              'nota': f"Cuenta para el reto «{meta['titulo']}»."}
    for k in LIMPIAR:
        estado.pop(k, None)
    return 'prepartido_screen'


def guardar_once(estado: dict) -> None:
    info = estado.get('reto_partido')
    if info and estado.get('amis_mio') is not None:
        TL.guardar_once(info['t'], estado['amis_mio'])


def anotar_vivo(estado: dict, gl: int, gv: int, ctx, penales: Optional[str]) -> Optional[str]:
    """Anota el partido que se acaba de jugar; si hacían falta penales y nadie los pateó, se resuelven aquí."""
    info = estado.get('reto_partido')
    if not info:
        return penales
    try:
        t, ref, (local, visitante) = info['t'], info['ref'], info['equipos']
        p = R.partido(t, ref)
        pen = None
        if not TL.jugado(p) and R.necesita_penales(t, p, gl, gv):
            if penales:
                pen = tuple(int(x) for x in str(penales).split('-'))
            if not pen or pen[0] == pen[1]:
                pen = TL.tanda(local, visitante, ctx)
        if R.anotar(t, ref, gl, gv, ctx, pen, (local, visitante)):
            info['anotado'] = True
            _guardar_corrida(estado, t)
        return f"{pen[0]}-{pen[1]}" if pen else None
    except Exception as e:
        logger.error(f"retos: no se pudo anotar el partido: {e}", exc_info=True)
        estado.setdefault('retos', {})['aviso'] = "No se pudo anotar ese partido. Toca repetirlo."
        return penales


def _guardar_corrida(estado: dict, t: dict) -> None:
    """Guarda el avance apenas acaba el partido (también si se cierra el juego en la pantalla del resultado)."""
    ui = estado.setdefault('retos', {})
    datos = ui.get('datos') or R.cargar()
    ui['datos'] = datos
    datos['curso'][t['reto']] = t
    if t['fin']:
        ui['nuevas_pendientes'] = R.registrar_fin(datos, t)
    _guardar(ui)


def salir_de_partido(estado: dict) -> str:
    """Devuelve la carrera a su sitio y vuelve al reto (o a su final)."""
    info = estado.pop('reto_partido', None)
    if not info:
        return 'retos_screen'
    for k in CARRERA + LIMPIAR:
        estado.pop(k, None)
    estado.update(info['carrera'])
    try:
        ui, t = estado.setdefault('retos', {}), info['t']
        ui.setdefault('datos', R.cargar())
        ui.get('nueva', {}).pop(t['reto'], None)
        ui.update(vista='reto', sel=t['reto'])
        if info.get('anotado') and t['fin']:
            ui.update(vista='final', fin=t, nuevas=ui.pop('nuevas_pendientes', []), fin_desde=None)
    except Exception as e:
        logger.error(f"retos: no se pudo volver del partido: {e}", exc_info=True)
    return 'retos_screen'


# ════════════════════════════════════════════════════════════ piezas de dibujo

def _boton(screen, c: dict, r, texto: str, activo: bool = True, **datos) -> bool:
    r = pygame.Rect(r)
    M.boton(screen, r, texto, r.collidepoint(c['mouse']), activo, **datos)
    return bool(activo and c['clic'] and r.collidepoint(c['clic']))


def _datos_lamina(ui: dict, rid: str, t: Optional[dict] = None) -> dict:
    """Los clubes (y la figura) que pinta la lámina del reto."""
    if rid != 'penales' and (rid == 'diario' or t is not None):       # la tanda no tiene partidos
        t = t or _corrida(ui, rid)
        p = t['fechas'][0]['partidos'][0]
        rival = p['v'] if p['l'] == t['mio'] else p['l']
        nombres = (t['mio'], rival if rid != 'relampago' else R.RETOS[rid]['clubes'][1])
    else:
        nombres = R.RETOS[rid]['clubes']
    d = {'clubes': [{'nombre': n} for n in nombres], 'goles': (0, 2)}
    club = ui.get('clubes', {}).get(nombres[0]) if ui.get('clubes') else None
    if club is not None:
        j = R.figura(club)
        d['jugadores'] = [{'id': j.id, 'nombre': j.nombre_completo, 'dorsal': j.dorsal, 'pos': j.posicion, 'pais': j.nacionalidad,
                           'edad': j.edad, 'cara': j.cara}]
    return d


def _del_rival(d: dict) -> dict:
    """La misma escena protagonizada por el otro club."""
    return {'clubes': d['clubes'][::-1], 'goles': d['goles'][::-1]}


def _aviso_o(screen, ui: dict) -> None:
    if not ui.get('aviso'):
        return
    ui.setdefault('aviso_desde', pygame.time.get_ticks())
    if pygame.time.get_ticks() - ui['aviso_desde'] < 4000:
        M.aviso(screen, ui['aviso'], (640, 600), malo=True)
    else:
        ui.pop('aviso', None)
        ui.pop('aviso_desde', None)


def _empezar(estado: dict, ui: dict, t: dict) -> Optional[str]:
    """Lo que hace JUGAR: el once de oferta, la tanda o el partido que toca."""
    rid = t['reto']
    ui['sel'] = rid
    if rid == 'mercado' and not R.listo_para_jugar(t):
        ui.update(vista='mercado', elegidos=[])
    elif rid == 'penales':
        _fijar(ui, t)
        _adelantar(ui, t, True)
        _abrir_tanda(estado, ui, t)
    else:
        ref = R.proximo(t)
        if ref is not None:
            _fijar(ui, t)
            _guardar(ui)
            _adelantar(ui, t, True)
            return jugar_partido(estado, t, ref)
    return None


# ════════════════════════════════════════════════════════════ la portada

def rect_tomo(i: int) -> pygame.Rect:
    return pygame.Rect(27 + i * 88, 527, 82, 105)


def _precargar(ui: dict) -> None:
    """Las portadas se pintan mientras se ve la pantalla de carga: después, cambiar de reto no da tirones."""
    try:
        for i, rid in enumerate(ORDEN):
            pantalla_carga.mostrar("DESEMPOLVANDO LOS RETOS", R.RETOS[rid]['titulo'], i / len(ORDEN))
            _corrida(ui, rid)
            _portada(ui, rid)
            _lomo(ui, rid)
    finally:
        pantalla_carga.cerrar()


def _lomo(ui: dict, rid: str) -> pygame.Surface:
    """La tapa del tomo en el estante."""
    meta = R.RETOS[rid]
    return A.escena(meta.get('portada', meta['lamina']), _datos_lamina(ui, rid), (76, 77), rid, .5)


def _portada(ui: dict, rid: str) -> pygame.Surface:
    """El cartel del protagonista: su color, la lámina grande y el texto. Los botones van encima, vivos."""
    ganadas, curso = tuple(R.ganadas(ui['datos'], rid)), _en_curso(ui, rid) is not None
    clave = ('portada', rid, ganadas, curso, _hoy() if rid == 'diario' else '', bool(ui.get('clubes')))
    return A.guardada(clave, lambda: _pintar_portada(ui, rid, ganadas, curso))


def _pintar_portada(ui: dict, rid: str, ganadas: tuple, curso: bool) -> pygame.Surface:
    meta, color, r = R.RETOS[rid], A.COLOR[rid], pygame.Rect(0, 0, *R_SPLASH.size)
    s = pygame.Surface(r.size)
    ancho = r.width - 490
    s.blit(A.escena(meta['lamina'], _datos_lamina(ui, rid), (ancho, r.height), rid), (490, 0))
    diario = rid == 'diario'
    M.poligono(s, [(0, 0), (582, 0), (498, r.height), (0, r.height)], M.TINTA)
    panel = [(0, 0), (572, 0), (488, r.height), (0, r.height)]
    fondo = D.rayos(r.size, (430, 210), color, D.mezcla(color, M.PAPEL, .16) if diario else D.oscuro(color, .1), 18 if diario else 12)
    capa = D.recortada(fondo, panel, 0)
    s.blit(capa, (0, 0))
    M.trama(s, (0, r.height - 170, 170, 170), [(0, 0), (170, 170), (0, 170)], 9, 1.8, D.oscuro(color, .3))
    letra = D.sobre(color)
    if diario:
        M.etiqueta(s, f"RETO DEL DÍA · {date.today().strftime('%d/%m/%Y')}", (24, 18), 18, M.TINTA)
    else:
        M.etiqueta(s, f"RETO {ORDEN.index(rid) + 1}", (24, 18), 18, M.TINTA)
    if all(ganadas) or curso:
        M.etiqueta(s, "COMPLETO" if all(ganadas) else "A MEDIAS", (300 if diario else 130, 18), 18, M.ROJO if not diario else D.oscuro(color, .5))
    lineas, px = M.lineas_que_caben(meta['titulo'].upper(), 476, 74, 'titulo', 2, 40)
    y = 88 if len(lineas) > 1 else 112
    for k, x in enumerate(lineas):
        for dx, tono in ((4, D.oscuro(color, .55) if letra == M.PAPEL else D.claro(color, .6)), (0, letra)):
            M.texto(s, x, (24 + dx, y + k * round(px * .92) + dx), px, 'titulo', tono, 'midleft')
    y = 208
    ancho = M.fuente(24, 'negrita').size(meta['bajada'])[0] + 48
    M.tira(s, (16, y - 18, ancho, 38), M.TINTA, 12)
    M.texto(s, meta['bajada'], (16 + ancho // 2, y + 1), 24, 'negrita', M.PAPEL, 'center')
    M.texto(s, "Dificultad", (24, 250), 18, 'negrita', letra, 'midleft')
    A.dificultad(s, 112, 251, meta['dificultad'], 9, letra)
    for k, (metal, (condicion, _f)) in enumerate(zip(R.METALES, meta['medallas'])):
        x = 24 + k * 156
        caja = pygame.Rect(x, 270, 150, 62)
        pygame.draw.rect(s, M.TINTA, caja)
        A.poner_medalla(s, metal, (x + 22, 308), 15, ganadas[k], color, True)
        ls, p = M.lineas_que_caben(condicion, 100, 16, 'negrita', 3, 14)
        for i, x_ in enumerate(ls):
            M.texto(s, x_, (x + 44, caja.centery + (i - (len(ls) - 1) / 2) * (p + 2)), p, 'negrita', M.PAPEL, 'midleft', 104, 14)
    pygame.draw.rect(s, M.TINTA, r, 5)
    return s


def _falta_para_mañana() -> str:
    a = datetime.now()
    m = 24 * 60 - a.hour * 60 - a.minute
    return f"Cambia en {m // 60} h {m % 60} min" if m >= 60 else f"Cambia en {m} min"


FILTROS = (('todos', "Todos"), ('nuevos', "Sin jugar"), ('oro', "Me falta el oro"))


def _pasa_filtro(ui: dict, rid: str) -> bool:
    ganadas = R.ganadas(ui['datos'], rid)
    f = ui.get('filtro', 'todos')
    return f == 'todos' or (f == 'nuevos' and not any(ganadas) and _en_curso(ui, rid) is None) or (f == 'oro' and not ganadas[2])


def _elegir(ui: dict, rid: str) -> None:
    antes = ui.get('hero')
    if antes != rid:
        lado = 1 if antes is None or ORDEN.index(rid) > ORDEN.index(antes) else -1
        ui.update(hero=rid, cambio=(antes, pygame.time.get_ticks(), lado) if antes else None)


def _dibujar_portada(screen, ui: dict, animada: bool) -> float:
    """El protagonista; al cambiar, el nuevo entra con un corte en diagonal. Devuelve cuánto va del cambio (0 a 1)."""
    nueva, cambio = _portada(ui, ui['hero']), ui.get('cambio')
    k = 1.0 if not cambio or not animada else D.entre(pygame.time.get_ticks(), cambio[1], CAMBIO_MS)
    if k >= 1:
        ui['cambio'] = None
        screen.blit(nueva, R_SPLASH)
        return 1.0
    vieja, (w, h), lado, e = _portada(ui, cambio[0]), R_SPLASH.size, cambio[2], D.frena(k)
    corrida, sesgo, paso = round(60 * e) * lado, 200, 6
    antes = screen.get_clip()
    screen.set_clip(R_SPLASH)
    screen.blit(vieja, (R_SPLASH.x - corrida, R_SPLASH.y))
    entra = round(70 * (1 - e)) * lado
    for y in range(0, h, paso):
        corte = (w + sesgo + 24) * (1 - e) - sesgo * (y / h)
        ancho = round(w - corte)
        if ancho <= 0:
            continue
        ancho = min(w, ancho)
        x = w - ancho if lado > 0 else 0
        screen.blit(nueva, (R_SPLASH.x + x, R_SPLASH.y + y), (max(0, x - max(0, entra)), y, ancho, paso))
        if ancho < w:
            pygame.draw.rect(screen, M.TINTA, (R_SPLASH.x + (x - 14 if lado > 0 else ancho), R_SPLASH.y + y, 14, paso))
    screen.set_clip(antes)
    pygame.draw.rect(screen, M.TINTA, R_SPLASH, 5)
    return k


def _vitrina(tam: tuple) -> pygame.Surface:
    """El mueble: fondo de madera oscura, la repisa de los tomos y la de las medallas."""
    def crear():
        s = pygame.Surface(tam)
        s.fill((34, 30, 44))
        w, h = tam
        for x in range(0, w, 88):
            pygame.draw.rect(s, (42, 37, 54), (x + 2, 40, 84, h - 40))
        for x0 in (120, 640, 1010):
            pygame.draw.polygon(s, (52, 46, 66), [(x0, 40), (x0 + 60, 40), (x0 - 40, h), (x0 - 100, h)])
        pygame.draw.rect(s, M.TINTA, (0, 0, w, 40))
        y = 632 - R_ESTANTE.y
        pygame.draw.rect(s, (196, 130, 62), (0, y, w, 8))
        pygame.draw.rect(s, (120, 74, 34), (0, y + 8, w, 6))
        pygame.draw.rect(s, M.TINTA, (0, y - 1, w, 15), 2)
        pygame.draw.rect(s, M.TINTA, (0, 0, w, h), 4)
        return s
    return M.capa(('vitrina retos', tam), crear)


def _tomo(screen, c: dict, i: int, rid: str, ahora: int, animada: bool) -> None:
    ui, meta, r = c['ui'], R.RETOS[rid], rect_tomo(i)
    sale = _pasa_filtro(ui, rid)
    sel = ui['hero'] == rid
    if sale:
        navegacion.registrar(r, meta['titulo'], principal=sel, al_enfocar=lambda: _elegir(ui, rid))
    d, encima = r, sale and r.collidepoint(c['mouse'])
    color = A.COLOR[rid]
    pygame.draw.rect(screen, color if sale else D.oscuro(color, .7), d)
    if sale:
        screen.blit(_lomo(ui, rid), (d.x + 3, d.y + 25))
    letra = D.sobre(color) if sale else M.APAGADO
    M.texto(screen, "HOY" if rid == 'diario' else str(i + 1), (d.centerx, d.y + 14), 22, 'titulo', letra, 'center')
    pygame.draw.rect(screen, M.TINTA, d, 3)
    if sel:                                       # una flecha hacia el protagonista
        pygame.draw.rect(screen, M.PAPEL, d, 3)
        y = d.y - 3 + (round(math.sin(ahora / 180)) if animada else 0)
        pygame.draw.polygon(screen, D.METAL['oro'], [(d.centerx - 13, y), (d.centerx + 13, y), (d.centerx, y - 9)])
    elif encima:
        pygame.draw.rect(screen, M.PAPEL, d, 2)
    if rid == 'diario' and sale:                  # el del día brilla aunque no esté elegido
        k = .5 + .5 * math.sin(ahora / 320) if animada else 1
        if not sel:
            pygame.draw.rect(screen, D.mezcla(color, D.METAL['oro'], k), d.inflate(6, 6), 4)
        for x, y in ((d.x + 11, d.y + 13), (d.right - 12, d.y + 13)):
            M.signo(screen, '★', pygame.Rect(x - 7, y - 7, 14, 14), D.METAL['oro'])
    elif sale and _en_curso(ui, rid):
        M.signo(screen, '▶', pygame.Rect(d.x + 7, d.y + 7, 13, 13), letra)
    ganadas = R.ganadas(ui['datos'], rid)
    for k, metal in enumerate(R.METALES):
        A.poner_medalla(screen, metal, (r.centerx + (k - 1) * 27, 676), 11, ganadas[k], color, True)
    if sale and c['clic'] and r.inflate(0, 20).collidepoint(c['clic']):
        if sel:
            ui.update(vista='reto', sel=rid)
        else:
            _elegir(ui, rid)


def _vista_galeria(screen, c: dict, estado: dict) -> Optional[str]:
    ui, animada, ahora = c['ui'], bool(estado.get('animaciones', True)), pygame.time.get_ticks()
    total = R.cuantas(ui['datos'])
    frase = ("Ni una. Se empieza por algo." if not total else "La vitrina ya está dando vergüenza ajena." if total < 10
             else "Vas calentando." if total < 25 else "Eso ya es obsesión." if total < R.TOTAL_MEDALLAS else "No queda nada que demostrar.")
    M.cabecera(screen, "RETOS", c['mouse'], "Situaciones imposibles, o casi. Nada de esto toca tu carrera.")
    if ui.get('hero') not in ORDEN:
        ui['hero'] = ui.get('sel') or ('diario' if not any(R.ganadas(ui['datos'], 'diario')) else ORDEN[0])
    _dibujar_portada(screen, ui, animada)

    screen.blit(_vitrina(R_ESTANTE.size), R_ESTANTE)
    for k, (clave, texto) in enumerate(FILTROS):
        if _boton(screen, c, (R_ESTANTE.x + 8 + k * 146, R_ESTANTE.y + 5, 140, 30), texto, marcado=False, px=17, pestana='filtro',
                  activa=ui.get('filtro', 'todos') == clave):
            ui['filtro'] = clave
            quedan = [x for x in ORDEN if _pasa_filtro(ui, x)]
            if quedan and ui['hero'] not in quedan:
                _elegir(ui, quedan[0])
    elegido = [x for x, _t in FILTROS].index(ui.get('filtro', 'todos'))
    pygame.draw.rect(screen, D.METAL['oro'], (R_ESTANTE.x + 8 + elegido * 146, R_ESTANTE.y + 5, 140, 30), 4)
    barra = pygame.Rect(R_ESTANTE.right - 270, R_ESTANTE.y + 14, 170, 12)
    M.texto(screen, frase, (barra.x - 16, R_ESTANTE.y + 21), 17, 'negrita', M.GRIS_CLARO, 'midright', 470, 14)
    pygame.draw.rect(screen, (70, 64, 84), barra)
    pygame.draw.rect(screen, D.METAL['oro'], (barra.x, barra.y, round(barra.width * total / R.TOTAL_MEDALLAS), barra.height))
    M.texto(screen, f"{total} de {R.TOTAL_MEDALLAS}", (R_ESTANTE.right - 12, R_ESTANTE.y + 21), 24, 'titulo', M.PAPEL, 'midright')
    visibles = [x for x in ORDEN if _pasa_filtro(ui, x)]
    for i, rid in enumerate(ORDEN):
        _tomo(screen, c, i, rid, ahora, animada)
    if not visibles:
        M.aviso(screen, "No queda ninguno así. Prueba otro filtro.", (640, 578))
    elif len(visibles) > 1 and ui['hero'] in visibles:
        rueda.zona(R_SPLASH.union(R_ESTANTE), visibles.index(ui['hero']), 1, len(visibles), lambda n: _elegir(ui, visibles[n]), paso=1)

    rid = ui['hero']                                     # puede haber cambiado en este cuadro
    t = _corrida(ui, rid)
    if ui.get('cambio') is not None:
        from alpha_football.ui import vinetas
        ui['quieto'] = ahora
        vinetas.descansar()                              # el taller espera a que acabe el cambio
    elif ahora - ui.get('quieto', 0) > 300 and ui.get('adelantado') != rid:
        ui['adelantado'] = rid
        _adelantar(ui, t)
    if rid == 'diario':
        M.etiqueta(screen, _falta_para_mañana(), (R_SPLASH.right - 16, R_SPLASH.y + 16), 17, M.TINTA, 'topright')
    texto = "ARMAR EL ONCE" if not R.listo_para_jugar(t) else "SEGUIR" if _en_curso(ui, rid) else "JUGAR"
    if _boton(screen, c, R_JUGAR_YA, texto, px=30, estilo='titulo'):
        return _empezar(estado, ui, t)
    if _boton(screen, c, R_HISTORIA, "Ver la historia", px=20):
        ui.update(vista='reto', sel=rid)
    return None


# ════════════════════════════════════════════════════════════ la página del reto

def _rotulo_partido(t: dict, p: dict) -> str:
    """Las condiciones especiales de un partido."""
    partes = []
    a = R.arranque(p)
    if a:
        partes.append(f"Arranca en el minuto {a['min']}: {a['gl']} - {a['gv']}")
    if p.get('previo'):
        partes.append(f"Ida: {p['previo'][0]} - {p['previo'][1]}")
    return " · ".join(partes)


def _fuera(t: dict) -> str:
    """Quiénes de tu equipo no pueden jugar."""
    estado_club = t['estado'].get(t['mio']) or {}
    fuera = [k for k, x in estado_club.items() if x.get('lesion') or x.get('sanc')]
    if not fuera:
        return ""
    if len(fuera) > 6:
        plantel = t['equipos'][t['mio']]['jugadores']
        return f"Disponibles: {len(plantel) - len(fuera)} de {len(plantel)}"
    apellidos = {str(j['id']): j['apellido'] for j in t['equipos'][t['mio']]['jugadores']}
    return "Fuera: " + ", ".join(apellidos.get(k, '?') for k in fuera)


def nombre_a_club(nombre: str):
    """Para el escudo de un club que ya no está en la base."""
    from types import SimpleNamespace
    return SimpleNamespace(nombre=nombre)


def _rival_de_turno(t: dict) -> tuple:
    """(nombre del rival que toca, su partido o None)."""
    if t['reto'] == 'penales':
        return t['rivales'][min(len(t['tandas']), len(t['rivales']) - 1)], None
    ref = R.proximo(t)
    p = R.partido(t, ref) if ref is not None else R.mi_partido(t, len(t['fechas']) - 1)
    return (p['v'] if p['l'] == t['mio'] else p['l']), p


def _duelo(screen, ui: dict, t: dict, pts: list) -> None:
    """La viñeta de los dos escudos: cada mitad con el color de su club y el VS en medio."""
    rival, p = _rival_de_turno(t)
    x0, y0 = min(x for x, _y in pts), min(y for _x, y in pts)
    w, h = max(x for x, _y in pts) - x0, max(y for _x, y in pts) - y0
    nombres = (t['mio'], rival)

    def crear():
        s = pygame.Surface((w, h))
        a, b = identidad.de(ui['clubes'].get(nombres[0]) or nombres[0]), identidad.de(ui['clubes'].get(nombres[1]) or nombres[1])
        ca, cb = tuple(a['principal']), tuple(b['principal'])
        if identidad.distancia(ca, cb) < 130:
            cb = tuple(b['secundario']) if identidad.distancia(ca, b['secundario']) >= 130 else D.claro(cb, .75) if sum(cb) < 380 else D.oscuro(cb, .75)
        s.blit(D.rayos((w, h), (w // 2, h // 2), ca, D.oscuro(ca, .14), 16), (0, 0))
        otra = D.rayos((w, h), (w // 2, h // 2), cb, D.oscuro(cb, .14), 16)
        s.blit(D.recortada(otra, [(w // 2 + 40, 0), (w, 0), (w, h), (w // 2 - 40, h)], 0), (0, 0))
        pygame.draw.line(s, M.PAPEL, (w // 2 + 40, 0), (w // 2 - 40, h), 9)
        alto = min(118, h - 62)
        # el lado izquierdo de la viñeta va cortado en diagonal: su centro visible queda más a la derecha
        for k, cx in enumerate((w // 4 + 14, w * 3 // 4 + 4)):
            club = ui['clubes'].get(nombres[k]) or nombre_a_club(nombres[k])
            y = h // 2 - 16
            pygame.draw.circle(s, M.PAPEL, (cx, y), alto // 2 + 12)
            pygame.draw.circle(s, M.TINTA, (cx, y), alto // 2 + 12, 4)
            M.insignia(s, club, (cx, y), alto - 8)
            cinta = pygame.Rect(0, 0, w // 2 - 62, 28)
            cinta.midbottom = (cx + (6 if k == 0 else 0), h - 8)
            pygame.draw.rect(s, M.TINTA, cinta)
            M.texto(s, nombres[k], cinta.center, 19, 'negrita', M.PAPEL, 'center', cinta.width - 12, 14)
        n = 14
        for q, col in ((52, M.TINTA), (45, M.PAPEL)):
            M.poligono(s, [(w / 2 + math.cos(i * math.pi / n) * q * (1 if i % 2 == 0 else .74), h / 2 - 14 + math.sin(i * math.pi / n) * q * (1 if i % 2 == 0 else .74))
                           for i in range(n * 2)], col)
        M.texto(s, "VS", (w // 2, h // 2 - 12), 40, 'titulo', M.TINTA, 'center')
        return s
    A.vineta(screen, pts, A.guardada(('duelo', nombres, (w, h)), crear), ('duelo', nombres))


def _escenas_pagina(ui: dict, t: dict) -> list:
    """Las tres viñetas con dibujo: [(forma, lámina a color, clave)]."""
    rid, x0, y0, w = t['reto'], 24, 62, 800
    alto = 628 if len(t['fechas']) == 1 else 432
    datos = _datos_lamina(ui, rid, t if rid == 'diario' else None)
    corte = round(alto * .58)
    y1, y2, fin = y0 + corte, y0 + corte + 10, y0 + alto
    formas = ([(x0, y0), (x0 + 520, y0), (x0 + 456, y1), (x0, y1)], [(x0 + 532, y0), (x0 + w, y0), (x0 + w, y1), (x0 + 468, y1)],
              [(x0, y2), (x0 + 340, y2), (x0 + 300, fin), (x0, fin)])
    listas = []
    escenas = ((R.RETOS[rid]['lamina'], False),) + A.VINETAS[rid]
    for k, (pts, (nombre, del_rival)) in enumerate(zip(formas, escenas)):
        tam = (max(p[0] for p in pts) - min(p[0] for p in pts), max(p[1] for p in pts) - min(p[1] for p in pts))
        d = _del_rival(datos) if del_rival else datos
        tono = .3 if k != 1 else .55
        quien = tuple(x['nombre'] for x in d['clubes'])
        listas.append((pts, A.escena(nombre, d, tam, rid, tono), (rid, k, quien, rid == 'diario' and _hoy())))
    return listas


def _pagina(screen, ui: dict, t: dict, alto: int) -> None:
    """La situación en cuatro viñetas: tres con su cartela y la de los escudos."""
    rid, x0, w = t['reto'], 24, 800
    y2, fin, color, textos = 62 + round(alto * .58) + 10, 62 + alto, A.COLOR[rid], A.relatos(t)
    for k, (pts, lamina, clave) in enumerate(_escenas_pagina(ui, t)):
        caja = A.vineta(screen, pts, lamina, clave)
        libre = caja.width - (74 if k == 0 else 66 if k == 1 else 52)
        zona = pygame.Rect(caja.right - libre - 2 if k == 1 else caja.x, caja.y, libre + 2, caja.height)
        A.cartela(screen, zona, textos[k], 20 if k == 0 else 17, 3 if k == 0 else 5, True, color if k == 0 else None)
    _duelo(screen, ui, t, [(x0 + 352, y2), (x0 + w, y2), (x0 + w, fin), (x0 + 312, fin)])


def _camino(screen, c: dict, t: dict) -> None:
    """Abajo a la izquierda: cómo vas, partido por partido."""
    ui, r = c['ui'], R_CAMINO
    rid, color = t['reto'], A.COLOR[t['reto']]
    M.vineta(screen, r)
    M.tira(screen, (r.x + 8, r.y - 8, 172, 32), color, 10, M.TINTA)
    M.texto(screen, "La tabla" if rid == 'relampago' else "Las tandas" if rid == 'penales' else "Tu camino", (r.x + 94, r.y + 9), 25, 'titulo', D.sobre(color), 'center')
    if rid == 'penales':
        ancho = (r.width - 16) // 5
        for i, rival in enumerate(t['rivales']):
            sigue = i == len(t['tandas'])
            caja = pygame.Rect(r.x + 8 + i * ancho + 2, r.y + 30, ancho - 4, r.height - 38)
            pygame.draw.rect(screen, D.claro(color, .72) if sigue else M.PAPEL, caja)
            pygame.draw.rect(screen, M.TINTA, caja, 3 if sigue else 1)
            club = ui['clubes'].get(rival)
            M.insignia(screen, club or nombre_a_club(rival), (caja.centerx, caja.y + 32), 46)
            portero = R.portero_de(club) if club is not None else None
            M.texto(screen, portero.apellido if portero else rival, (caja.centerx, caja.y + 68), 17, 'negrita', ancla='center', ancho=ancho - 12, minimo=14)
            M.texto(screen, f"Portero de {portero.overall}" if portero else "", (caja.centerx, caja.y + 88), 15, color=M.GRIS, ancla='center')
            _marca(screen, (caja.centerx, caja.bottom - 18), t['tandas'][i] if i < len(t['tandas']) else None, sigue, color, caja.width - 8)
        return
    ref = R.proximo(t)
    if rid == 'relampago':
        for x, t_ in zip((r.x + 420, r.x + 470, r.x + 530), ("PJ", "DG", "PTS")):
            M.texto(screen, t_, (x, r.y + 16), 14, 'negrita', M.GRIS, 'center')
        for i, f in enumerate(TL.tabla(t, 0)):
            y = r.y + 28 + i * 28
            mio = f['nombre'] == t['mio']
            if mio:
                pygame.draw.rect(screen, color, (r.x + 8, y, 556, 27))
            tinta = D.sobre(color) if mio else M.TINTA
            M.insignia(screen, ui['clubes'].get(f['nombre']) or nombre_a_club(f['nombre']), (r.x + 52, y + 13), 24)
            M.texto(screen, f"{i + 1}.", (r.x + 16, y + 14), 18, 'negrita', tinta, 'midleft')
            M.texto(screen, f['nombre'], (r.x + 74, y + 14), 18, 'negrita', tinta, 'midleft', 310, 14)
            for x, v in ((r.x + 420, f['pj']), (r.x + 470, f"{f['gf'] - f['gc']:+d}"), (r.x + 530, f['pts'])):
                M.texto(screen, v, (x, y + 14), 18, 'negrita', tinta, 'center')
        if ref is not None:
            p = R.partido(t, ref)
            x = r.x + 684
            M.texto(screen, t['fechas'][ref[0]]['nombre'], (x, r.y + 40), 24, 'titulo', ancla='center', ancho=210)
            M.texto(screen, "Juegas en casa" if p['l'] == t['mio'] else "Vas de visita", (x, r.y + 68), 17, 'negrita', M.GRIS, 'center')
            M.texto(screen, f"Te faltan {sum(1 for i in range(ref[0], 5) if R.mi_partido(t, i))} partidos", (x, r.y + 96), 17, 'negrita', ancla='center', ancho=210)
        return
    n = len(t['fechas'])
    resumen = (f"{R.puntos(R.mis_partidos(t))} puntos" if rid in ('colista', 'juveniles', 'mercado') else
               f"Arcos en cero: {R._sin_goles(t)}" if rid == 'cerrojo' else "")
    if resumen:
        M.texto(screen, resumen, (r.right - 14, r.y + 16), 22, 'negrita', D.legible(color), 'midright')
    ancho = (r.width - 16) // n
    for i in range(n):
        p = R.mi_partido(t, i)
        caja = pygame.Rect(r.x + 8 + i * ancho + 2, r.y + 30, ancho - 4, r.height - 38)
        sigue = ref is not None and ref[0] == i
        pygame.draw.rect(screen, D.claro(color, .72) if sigue else M.PAPEL, caja)
        pygame.draw.rect(screen, M.TINTA, caja, 3 if sigue else 1)
        rotulo = f"Partido {i + 1}" if rid == 'juveniles' else t['fechas'][i]['nombre'].split(' de ')[0] if rid not in ('gigantes', 'nacionalidad') else t['fechas'][i]['nombre']
        M.texto(screen, rotulo, (caja.centerx, caja.y + 13), 16, 'negrita', ancla='center', ancho=caja.width - 6, minimo=14)
        rival = p['v'] if p['l'] == t['mio'] else p['l']
        club = ui['clubes'].get(rival)
        M.insignia(screen, club or nombre_a_club(rival), (caja.centerx, caja.y + 46), 42)
        corto = rival if M.fuente(16, 'texto').size(rival)[0] <= caja.width - 8 else getattr(club, 'corto', rival)
        M.texto(screen, corto, (caja.centerx, caja.y + 80), 16, ancla='center', ancho=caja.width - 6, minimo=14)
        marca = None
        if TL.jugado(p):
            local = p['l'] == t['mio']
            marca = [p['gl'], p['gv']] if local else [p['gv'], p['gl']]
            if p.get('pen'):
                marca += list(p['pen'] if local else p['pen'][::-1])
        _marca(screen, (caja.centerx, caja.bottom - 18), marca, sigue, color, caja.width - 8)


def _marca(screen, centro: tuple, marca: Optional[list], sigue: bool, color, ancho: int) -> None:
    """El resultado de un paso del camino: [míos, suyos, penales míos, suyos], o si sigue o falta."""
    if marca is None:
        if sigue:
            M.etiqueta(screen, "SIGUE", centro, 17, D.oscuro(color, .5), 'center', ancho)
        else:
            M.texto(screen, "por jugar", centro, 16, color=M.GRIS, ancla='center')
        return
    a, b = (marca[2], marca[3]) if len(marca) > 2 else marca[:2]
    t = f"{marca[0]} - {marca[1]}" + (f" (pen. {a}-{b})" if len(marca) > 2 else "")
    M.etiqueta(screen, t, centro, 18, (0, 128, 60) if a > b else M.GRIS if a == b else M.TINTA, 'center', ancho)


def _caja_medallas(screen, ui: dict, t: dict, curso: bool) -> None:
    rid, r = t['reto'], R_MEDALLAS
    meta, color, ganadas = R.RETOS[rid], A.COLOR[rid], R.ganadas(ui['datos'], rid)
    fechas, avance = ui['datos']['medallas'].get(rid, {}), R.avance(t)
    empezo = curso and bool(R.mis_partidos(t) or t['tandas'])
    alto = r.height // 3
    pygame.draw.rect(screen, M.TINTA, r)
    for k, (metal, (condicion, _f)) in enumerate(zip(R.METALES, meta['medallas'])):
        f = pygame.Rect(r.x + 3, r.y + 3 + k * alto, r.width - 6, alto - 3)
        pygame.draw.rect(screen, D.claro(D.METAL[metal], .62) if ganadas[k] else (246, 246, 246), f)
        pygame.draw.rect(screen, D.METAL[metal], (f.x, f.y, 8, f.height))
        A.poner_medalla(screen, metal, (f.x + 46, f.centery + 14), 21, ganadas[k], color)
        pygame.draw.rect(screen, M.TINTA, r, 3)
        M.texto(screen, R.NOMBRE_METAL[metal].upper(), (f.x + 86, f.y + 20), 25, 'titulo', M.TINTA, 'midleft')
        M.texto(screen, condicion, (f.x + 86, f.y + 45), 19, 'negrita', ancla='midleft', ancho=f.width - 98, minimo=14)
        if ganadas[k]:
            M.texto(screen, "Ganada el " + "/".join(str(fechas[metal]).split("-")[::-1]), (f.right - 12, f.y + 20), 16, 'negrita', ancla='midright')
        if empezo:
            x = avance[k]
            texto = "Ahora mismo es tuya" if x['va'] else x['falta']
            M.texto(screen, texto, (f.x + 86, f.y + 67), 16, 'negrita', (0, 112, 52) if x['va'] else M.ROJO if x['posible'] else M.APAGADO, 'midleft', f.width - 98, 14)
        elif not ganadas[k]:
            M.texto(screen, "Por ganar", (f.right - 12, f.y + 20), 16, color=M.GRIS, ancla='midright')


def _caja_reglas(screen, t: dict) -> None:
    rid, r = t['reto'], R_REGLAS
    color, reglas = A.COLOR[rid], list(R.RETOS[rid]['reglas'])
    if rid == 'diario':
        reglas += t.get('regla_dia', [])
    if t.get('figura_fuera'):
        reglas[1] = f"Fuera tu figura: {t['figura_fuera']}"
    M.vineta(screen, r)
    paso = (r.height - 12) // max(4, len(reglas))
    y0 = r.y + 6 + (r.height - 12 - paso * len(reglas)) // 2
    for k, regla in enumerate(reglas):
        y = y0 + k * paso + paso // 2
        A.icono(screen, A.icono_de(regla), (r.x + 30, y), 34, color)
        lineas, px = M.lineas_que_caben(regla, r.width - 70, 18, 'negrita', 2, 15)
        for i, x in enumerate(lineas):
            M.texto(screen, x, (r.x + 56, y + (i - (len(lineas) - 1) / 2) * 18), px, 'negrita', ancla='midleft')


def _vista_reto(screen, c: dict, estado: dict) -> Optional[str]:
    ui, rid = c['ui'], c['ui']['sel']
    ui['hero'] = rid
    meta, t = R.RETOS[rid], _corrida(ui, rid)
    curso, color = _en_curso(ui, rid) is not None, A.COLOR[rid]
    M.cabecera(screen, meta['titulo'].upper(), c['mouse'], meta['bajada'] + (f" · {date.today().strftime('%d/%m/%Y')}" if rid == 'diario' else ""))
    uno = len(t['fechas']) == 1
    _pagina(screen, ui, t, 628 if uno else 432)
    if uno:
        p = t['fechas'][0]['partidos'][0]
        nota = " · ".join(x for x in (_rotulo_partido(t, p), _fuera(t)) if x)
        if nota:
            A.cartela(screen, (430, 444, 390, 60), nota, 17, 2, False, M.TINTA)
    else:
        _camino(screen, c, t)
    _caja_medallas(screen, ui, t, curso)
    _caja_reglas(screen, t)
    franja = pygame.Rect(R_REGLAS.x, R_REGLAS.bottom + 8, R_REGLAS.width, 36)
    pygame.draw.rect(screen, color, franja)
    pygame.draw.rect(screen, M.TINTA, franja, 3)
    M.texto(screen, "Dificultad", (franja.x + 16, franja.centery), 19, 'negrita', D.sobre(color), 'midleft')
    A.dificultad(screen, franja.right - 134, franja.centery, meta['dificultad'], 9, D.sobre(color))

    if curso:
        if _boton(screen, c, R_REINICIAR, "¿Seguro? Borrar" if ui.get('borrar') == rid else "Empezar de cero", px=19):
            if ui.get('borrar') == rid:
                ui['datos']['curso'].pop(rid, None)
                ui.get('nueva', {}).pop(rid, None)
                ui['borrar'] = None
                _guardar(ui)
                return None
            ui['borrar'] = rid
    if rid == 'mercado' and R.listo_para_jugar(t) and not R.mis_partidos(t):
        if _boton(screen, c, R_CAMBIAR if curso else R_REINICIAR, "Cambiar el once", px=19):
            ui.update(vista='mercado', elegidos=[_clave_of(j) for j in _once_actual(t)])
    if rid == 'mercado' and not R.listo_para_jugar(t):
        texto = "ARMAR EL ONCE"
    elif rid == 'penales':
        texto = f"PATEAR TANDA {len(t['tandas']) + 1}"
    else:
        texto = "SEGUIR" if curso else "JUGAR"
    if _boton(screen, c, R_JUGAR, texto, principal=True, px=34, estilo='titulo'):
        return _empezar(estado, ui, t)
    return None


# ════════════════════════════════════════════════════════════ once de oferta

def _clave_of(j) -> str:
    return f"{j.nombre} {j.apellido}|{j.posicion}"


def _once_actual(t: dict) -> list:
    from alpha_football.models import Equipo
    return Equipo.from_dict(json.loads(json.dumps(t['equipos'][t['mio']]))).jugadores[:11]


def rect_oferta(col: int, fila: int) -> pygame.Rect:
    return pygame.Rect(R_LISTA_OFERTA.x + col * 312 + 4, R_LISTA_OFERTA.y + 38 + fila * 47, 296, 43)


def _vista_mercado(screen, c: dict, estado: dict) -> Optional[str]:
    ui = c['ui']
    t = _corrida(ui, 'mercado')
    of = ui.get('oferta')
    if of is None or ui.get('oferta_de') is not t:
        of = ui['oferta'] = R.oferta_de(t)
        ui['oferta_de'] = t
    elegidos = ui.setdefault('elegidos', [])
    por_clave = {_clave_of(j): j for js in of.values() for j in js}
    elegidos[:] = [k for k in elegidos if k in por_clave]
    gasto = sum(R.precio(por_clave[k]) for k in elegidos)
    M.cabecera(screen, "ARMA TU ONCE", c['mouse'], f"Once de oferta · {len(elegidos)} de 11")
    barra = pygame.Rect(20, 62, 1240, 74)
    color = A.COLOR['mercado']
    M.vineta(screen, barra, con_trama=False)
    pygame.draw.rect(screen, color, (barra.x + 3, barra.y + 3, 8, barra.height - 6))
    queda = R.PRESUPUESTO - gasto
    M.texto(screen, f"{gasto} de {R.PRESUPUESTO} millones", (barra.x + 20, barra.y + 24), 30, 'titulo', M.ROJO if queda < 0 else M.TINTA, 'midleft')
    M.barra(screen, (barra.x + 20, barra.y + 46, 460, 16), gasto, R.PRESUPUESTO, M.ROJO if queda < 0 else color)
    media = sum(por_clave[k].overall for k in elegidos) / len(elegidos) if elegidos else 0
    M.texto(screen, (f"Te quedan {queda}" if queda >= 0 else f"Te pasaste {-queda}: hay que vender a alguien"), (barra.x + 500, barra.y + 24), 22,
            'negrita', M.ROJO if queda < 0 else M.TINTA, 'midleft', 330)
    M.texto(screen, f"Media del once: {media:.0f}" if elegidos else "Toca un jugador para ficharlo.", (barra.x + 500, barra.y + 52), 19,
            color=M.GRIS, ancla='midleft', ancho=330)
    for k, (metal, (condicion, _f)) in enumerate(zip(R.METALES, R.RETOS['mercado']['medallas'])):      # para qué se arma
        x = barra.x + 850 + k * 130
        A.poner_medalla(screen, metal, (x + 14, barra.centery + 8), 13, R.ganadas(ui['datos'], 'mercado')[k], color)
        for i, linea in enumerate(M.lineas_que_caben(condicion, 90, 16, 'negrita', 2, 14)[0]):
            M.texto(screen, linea, (x + 36, barra.centery - 9 + i * 19), 16, 'negrita', ancla='midleft')
    nombres = {'POR': "Portero", 'DEF': "Defensas", 'MED': "Medios", 'DEL': "Delanteros"}
    for col, (linea, cupo) in enumerate(R.FORMACION_OFERTA):
        caja = pygame.Rect(R_LISTA_OFERTA.x + col * 312, R_LISTA_OFERTA.y, 304, R_LISTA_OFERTA.height)
        M.vineta(screen, caja, con_trama=False)
        puestos = sum(1 for k in elegidos if por_clave[k].posicion == linea)
        pygame.draw.rect(screen, M.TINTA, (caja.x, caja.y, caja.width, 32))
        M.texto(screen, f"{nombres[linea]} {puestos}/{cupo}", (caja.x + 12, caja.y + 16), 21, 'negrita', M.PAPEL, 'midleft')
        M.texto(screen, "media · precio", (caja.right - 10, caja.y + 16), 15, color=M.GRIS_CLARO, ancla='midright')
        for i, j in enumerate(of[linea]):
            r = rect_oferta(col, i)
            k = _clave_of(j)
            sel = k in elegidos
            encima = r.collidepoint(c['mouse'])
            navegacion.registrar(r, j.apellido)
            caro = not sel and gasto + R.precio(j) > R.PRESUPUESTO
            pygame.draw.rect(screen, color if sel else M.TONO if encima else M.PAPEL, r)
            pygame.draw.rect(screen, M.TINTA, r, 2 if sel or encima else 1)
            letra = D.sobre(color) if sel else M.APAGADO if caro else M.TINTA
            M.texto(screen, f"{j.nombre} {j.apellido}".strip(), (r.x + 8, r.centery), 17, 'negrita', letra, 'midleft', 182, 14)
            M.texto(screen, j.overall, (r.x + 212, r.centery), 18, 'texto', letra, 'center')
            M.texto(screen, f"{R.precio(j)} M", (r.right - 8, r.centery), 20, 'titulo', letra, 'midright')
            if c['clic'] and r.collidepoint(c['clic']):
                _fichar(ui, por_clave, k, linea, cupo)
    if _boton(screen, c, R_ARMAR, "Armar solo"):
        import random
        ui['elegidos'] = [_clave_of(j) for j in R.once_listo(of, random.Random())]
    if _boton(screen, c, R_BORRAR, "Borrar todo"):
        ui['elegidos'] = []
    listo = len(elegidos) == 11 and queda >= 0
    M.texto(screen, "Luego se puede cambiar la formación en Dirección de equipo.", (510, R_ARMAR.centery), 17, color=M.GRIS, ancla='midleft', ancho=460)
    if _boton(screen, c, R_LISTO, "LISTO, A JUGAR", listo, principal=True, px=26):
        R.poner_once(t, [por_clave[k] for k in ui['elegidos']])
        _fijar(ui, t)
        _guardar(ui)
        ui['vista'] = 'reto'
    return None


def _fichar(ui: dict, por_clave: dict, k: str, linea: str, cupo: int) -> None:
    elegidos = ui['elegidos']
    if k in elegidos:
        elegidos.remove(k)
        return
    puestos = [x for x in elegidos if por_clave[x].posicion == linea]
    if len(puestos) >= cupo:
        if cupo == 1:
            elegidos.remove(puestos[0])
        else:
            ui['aviso'] = "Esa línea ya está llena: quita a uno primero."
            return
    elegidos.append(k)


# ════════════════════════════════════════════════════════════ la tanda

def _abrir_tanda(estado: dict, ui: dict, t: dict) -> None:
    try:
        from alpha_football.ui import penales_vivo, vinetas
        n = len(t['tandas'])
        mio, rival = R.equipo(t, t['mio']), R.equipo(t, t['rivales'][n])
        tn = R.nueva_tanda(t)
        d = penales_vivo.abrir(estado, tn, mio, rival, 'l', vinetas.Reparto(mio, rival, estado))
        ui.update(vista='tanda', tanda=d)
    except Exception as e:
        logger.error(f"retos: no se pudo abrir la tanda: {e}", exc_info=True)
        ui['aviso'] = "No se pudo armar la tanda. Intenta otra vez."


def _vista_tanda(screen, c: dict, estado: dict) -> Optional[str]:
    from alpha_football.ui import penales_vivo
    ui = c['ui']
    d, t = ui.get('tanda'), _en_curso(ui, 'penales')
    if d is None or t is None:
        ui['vista'] = 'reto'
        return None
    termino = penales_vivo.paso(screen, d, estado, [e.key for e in c['teclas']], c['clic'], c['mouse'])
    if d['fase'] == 'fin':                                          # la página del marcador, contando la tanda que acaba de terminar
        if pygame.time.get_ticks() - d['desde'] > 320 or not d['animada']:
            va = R.avance(dict(t, tandas=t['tandas'] + [list(TD.marcador(d['t']))]))
            if not TD.gane(d['t']):                                 # perder una cierra el reto
                va = [x if x['va'] else {**x, 'posible': False, 'falta': "Se escapó"} for x in va]
            A.tira_medallas(screen, penales_vivo.R_PIE_FINAL, va, 'penales')
    elif d['fase'] != 'pagina':
        r = penales_vivo.R_ARCO
        A.tira_medallas(screen, (r.x, r.bottom - 30, r.width, 30), R.avance(t), 'penales')
    if termino:
        a, b = TD.marcador(d['t'])
        ui['tanda'] = None
        if R.anotar_tanda(t, a, b):
            if t['fin']:
                _terminar(ui, t)
            else:
                ui['vista'] = 'reto'
                _guardar(ui)
        else:
            ui['vista'] = 'reto'
    return None


# ════════════════════════════════════════════════════════════ el final

def _titulo_final(t: dict) -> tuple:
    n = sum(t['fin'])
    return (("NI UNA MEDALLA", "La dignidad quedó intacta. Más o menos."), ("MEDALLA DE BRONCE", "Algo es algo. Y algo se puede mejorar."),
            ("MEDALLA DE PLATA", "Casi. «Casi» es una palabra muy fea."), ("¡RETO COMPLETO!", "Las tres. Que alguien te ponga una estatua."))[n]


def _resultado_final(t: dict) -> str:
    """En una frase, qué hiciste."""
    rid = t['reto']
    if rid == 'penales':
        return f"Ganaste {R.tandas_ganadas(t)} de {len(t['tandas'])} tandas"
    xs = R.mis_partidos(t)
    if len(t['fechas']) == 1 and xs:
        gf, gc, a, b, p = xs[0]
        rival = p['v'] if p['l'] == t['mio'] else p['l']
        extra = f" (penales {a}-{b})" if a is not None else ""
        if p.get('previo'):
            extra += f" · global {p['previo'][0] + gf} - {p['previo'][1] + gc}"
        return f"{t['mio']} {gf} - {gc} {rival}{extra}"
    if rid == 'relampago':
        return f"Terminaste {R.puesto(t)}.º con {R.puntos(xs)} puntos"
    if rid == 'cerrojo':
        return f"{R._sin_goles(t)} arcos en cero en {len(xs)} partidos"
    if rid in ('colista', 'juveniles', 'mercado'):
        return f"{R.puntos(xs)} puntos en {len(xs)} partidos"
    return f"Ganaste {sum(1 for x in xs if R.gano(x))} de {len(xs)} rondas"


def _escena_final(n: int) -> str:
    return 'hundido' if not n else 'copa_arriba' if n == 3 else 'reverencia'


def _lamina_final(ui: dict, t: dict, n: int) -> pygame.Surface:
    rid, escena, datos = t['reto'], _escena_final(n), _datos_lamina(ui, t['reto'], t)
    return A.guardada(('final reto', rid, escena, tuple(x['nombre'] for x in datos['clubes'])), lambda: _fondo_final(escena, datos, rid))


def _adelantar(ui: dict, t: dict, final: bool = False) -> None:
    """Pinta en el taller lo que viene (la página del reto o su final), para que el primer cuadro no se trabe."""
    from alpha_football.ui import vinetas

    def pagina():
        _escenas_pagina(ui, t)

    def cierre():
        for n in (0, 1, 3):
            _lamina_final(ui, t, n)
    vinetas.encargar(('retos', t['reto'], final), cierre if final else pagina)


def _siguiente(ui: dict, rid: str) -> Optional[str]:
    """El próximo reto al que le falta algo, empezando por los que nunca se han ganado."""
    i = ORDEN.index(rid)
    otros = ORDEN[i + 1:] + ORDEN[:i]
    return next((x for x in otros if not any(R.ganadas(ui['datos'], x))), None) or next((x for x in otros if not all(R.ganadas(ui['datos'], x))), None)


def rect_medalla_final(k: int) -> pygame.Rect:
    return pygame.Rect(496 + k * 252, 254, 238, 304)


def _estallido(screen, centro: tuple, radio: float, color, giro: float = 0) -> None:
    x, y = centro
    pts = []
    for i in range(24):
        a, q = math.pi * i / 12 + giro, radio * (1 if i % 2 == 0 else .72)
        pts.append((x + math.cos(a) * q, y + math.sin(a) * q))
    M.poligono(screen, pts, color)


def _vista_final(screen, c: dict, estado: dict) -> Optional[str]:
    ui, t = c['ui'], c['ui']['fin']
    rid, color = t['reto'], A.COLOR[t['reto']]
    animada = bool(estado.get('animaciones', True))
    ahora = pygame.time.get_ticks()
    if ui.get('fin_desde') is None:
        ui['fin_desde'] = ahora
    ms = ahora - ui['fin_desde'] if animada else 10 ** 9
    total = ESPERA_MS + CAIDA_MS + ENTRE_MS * 3
    saltar = ms < total and (c['clic'] or any(e.key in navegacion.ACEPTAR for e in c['teclas']))
    if saltar:
        ui['fin_desde'] = ahora - total
        ms, c['clic'] = total, None
    n = sum(t['fin'])
    fondo = _lamina_final(ui, t, n)
    acerca = 1 + .05 * (1 - D.frena(D.entre(ms, 0, 700)))
    if acerca > 1.002:
        w, h = round(M.ANCHO * acerca), round(M.ALTO * acerca)
        screen.blit(pygame.transform.scale(fondo, (w, h)), ((M.ANCHO - w) // 2, (M.ALTO - h) // 2))
    else:
        screen.blit(fondo, (0, 0))
    if n == 3 and ms > ESPERA_MS + ENTRE_MS * 2 + CAIDA_MS:
        D.papelitos(screen, (ms - ESPERA_MS - ENTRE_MS * 2 - CAIDA_MS) if animada else 9000, (D.METAL['oro'], color, M.PAPEL, D.claro(color, .5)), 90)
    M.cabecera(screen, "RETOS", c['mouse'], R.RETOS[rid]['titulo'])
    titulo, frase = _titulo_final(t)
    entra = D.frena(D.entre(ms, 60, 380))
    banda = pygame.Rect(round(-M.ANCHO * (1 - entra)), 64, M.ANCHO, 172)
    M.poligono(screen, [(banda.x, banda.y), (banda.right, banda.y), (banda.right, banda.bottom - 18), (banda.x, banda.bottom)], M.TINTA)
    M.poligono(screen, [(banda.x, banda.y + 8), (banda.right, banda.y + 8), (banda.right, banda.y + 14), (banda.x, banda.y + 14)], color)
    fuerte = D.METAL[R.METALES[n - 1]] if n else M.PAPEL
    M.texto(screen, titulo, (banda.centerx, banda.y + 62), 92, 'titulo', D.claro(fuerte, .25), 'center', 1200, 40)
    M.texto(screen, frase, (banda.centerx, banda.y + 112), 23, 'negrita', M.PAPEL, 'center', 1200, 16)
    M.texto(screen, _resultado_final(t), (banda.centerx, banda.y + 140), 21, 'texto', M.GRIS_CLARO, 'center', 1200, 15)
    temblor = 0
    for k, metal in enumerate(R.METALES):
        cuando, ganada, tono = ESPERA_MS + ENTRE_MS * k, t['fin'][k], D.METAL[metal]
        sube = 1 - D.frena(D.entre(ms, 160 + k * 70, 380))
        r = rect_medalla_final(k).move(0, round(520 * sube))
        caida = D.entre(ms, cuando, CAIDA_MS)
        cayo = ganada and caida >= 1
        pygame.draw.rect(screen, M.TINTA, r.move(7, 7))
        pygame.draw.rect(screen, D.claro(tono, .35) if cayo else (236, 236, 236), r)
        cx, disco = r.centerx, (r.centerx, r.y + 168)
        if cayo:
            screen.blit(D.rayos((r.width, 246), (r.width // 2, 168), D.claro(tono, .15), D.claro(tono, .5), 14), r)
        pygame.draw.rect(screen, M.TINTA, r, 4)
        if not cayo:
            A.poner_medalla(screen, metal, disco, RADIO_FINAL, False)
        nombre = pygame.Rect(r.x, r.y, r.width, 40)
        pygame.draw.rect(screen, M.TINTA, nombre)
        M.texto(screen, R.NOMBRE_METAL[metal].upper(), nombre.center, 28, 'titulo', D.claro(tono, .2) if ganada else M.GRIS_CLARO, 'center')
        pygame.draw.rect(screen, M.PAPEL, (r.x + 4, r.bottom - 56, r.width - 8, 52))
        condicion = R.RETOS[rid]['medallas'][k][0]
        lineas, px = M.lineas_que_caben(condicion, r.width - 20, 19, 'negrita', 2, 14)
        for i, linea in enumerate(lineas):
            M.texto(screen, linea, (cx, r.bottom - 30 + (i - (len(lineas) - 1) / 2) * (px + 3)), px, 'negrita', M.TINTA if ganada else M.GRIS, 'center')
        if ganada and caida > 0:
            pasado = ms - cuando - CAIDA_MS
            imagen = A.medalla(metal, RADIO_FINAL, True, color)
            y = -180 + (disco[1] + 180) * caida * caida
            if caida < 1:
                for q in range(5):                       # la estela
                    pygame.draw.line(screen, D.claro(tono, .5), (cx - 48 + q * 24, 0), (cx - 48 + q * 24, max(0, y - 90)), 4)
                imagen = pygame.transform.rotozoom(imagen, (1 - caida) * 30 * (1 if k % 2 else -1), 2.2 - 1.2 * caida)
                screen.blit(imagen, imagen.get_rect(center=(cx, round(y - RADIO_FINAL * .6))))
            else:
                if pasado < 240:
                    temblor = max(temblor, round((7 + 5 * k) * (1 - pasado / 240)))
                    _estallido(screen, disco, 78 + 60 * D.entre(pasado, 0, 240), M.PAPEL)
                    _estallido(screen, disco, 66 + 34 * D.entre(pasado, 0, 240), tono)
                A.poner_medalla(screen, metal, disco, RADIO_FINAL, True, color)
                if animada and ui.get('sonada', -1) < k:
                    ui['sonada'] = k
                    from alpha_football import sonidos
                    sonidos.tocar('entrar' if k < 2 else 'gol_estallido')
        if ganada and k in ui.get('nuevas', []) and cayo:
            M.etiqueta(screen, "¡NUEVA!", (r.right + 8, r.y + 50), 19, M.ROJO, 'topright')
    pie = pygame.Rect(617, 576, 500, 40)
    M.tira(screen, pie, M.TINTA, 12)
    M.texto(screen, f"Llevas {R.cuantas(ui['datos'])} de {R.TOTAL_MEDALLAS} medallas", pie.center, 26, 'titulo', M.PAPEL, 'center')
    if temblor and animada:
        screen.scroll(temblor if (ms // 34) % 2 else -temblor, temblor // 2 if (ms // 50) % 2 else -(temblor // 2))
    if ms < total:
        navegacion.modal()
        navegacion.propio()
        return None
    otro = _siguiente(ui, rid)
    if _boton(screen, c, R_REPETIR, "Reintentar", px=24):
        ui.update(vista='reto', sel=rid, fin=None, sonada=-1)
    if otro and _boton(screen, c, R_OTRO, "Siguiente reto", principal=True, px=24):
        ui.update(vista='reto', sel=otro, fin=None, sonada=-1)
    if _boton(screen, c, R_GALERIA, "Volver a los retos", px=24):
        ui.update(vista='galeria', hero=rid, fin=None, sonada=-1)
    return None


def _fondo_final(escena: str, datos: dict, rid: str) -> pygame.Surface:
    """El protagonista a la izquierda, entero; a la derecha, los rayos donde caen las medallas."""
    color, arriba = A.COLOR[rid], 226
    s = pygame.Surface((M.ANCHO, M.ALTO))
    s.blit(D.rayos((M.ANCHO, M.ALTO), (860, 420), color, D.oscuro(color, .16), 20), (0, 0))
    with D.con_piel():
        lamina = L.dibujar(escena, datos, 520, M.ALTO - arriba - 22, ORDEN.index(rid))
    lamina = D.duotono(lamina, color, .3)
    h = lamina.get_height()
    s.blit(D.recortada(lamina, [(0, 0), (508, 0), (440, h), (0, h)], 0), (0, arriba))
    pygame.draw.line(s, M.TINTA, (511, arriba), (441, arriba + h), 9)
    return s


# ════════════════════════════════════════════════════════════ pantalla

VISTAS = {'galeria': _vista_galeria, 'reto': _vista_reto, 'mercado': _vista_mercado, 'tanda': _vista_tanda, 'final': _vista_final}
ATRAS = {'reto': 'galeria', 'mercado': 'reto', 'tanda': 'reto', 'final': 'galeria'}


def _salir(estado: dict) -> str:
    estado.pop('retos', None)
    estado['menu_step'] = 'main'
    return 'menu'


def render(screen: pygame.Surface, estado: dict) -> Optional[str]:
    if estado.get('reto_partido'):        # se volvió por un camino de error: la carrera vuelve a su sitio
        salir_de_partido(estado)
    ui = estado.setdefault('retos', {})
    ui.setdefault('vista', 'galeria')
    if ui.get('datos') is None:
        ui['datos'] = R.cargar()
    clic, teclas, volver = None, [], False
    tanda = ui.get('tanda')
    for ev in pygame.event.get():
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            clic = ev.pos
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE and not (tanda and tanda.get('fase') == 'fin'):
                volver = True
            else:
                teclas.append(ev)
        elif ev.type == pygame.QUIT:
            pygame.event.post(ev)
            return None
    estado['texto_activo'] = False
    try:
        if volver or (clic and M.R_VOLVER.collidepoint(clic) and ui['vista'] != 'tanda'):
            clic, teclas = None, []
            if ui['vista'] == 'galeria':
                return _salir(estado)
            ui.update(vista=ATRAS[ui['vista']], borrar=None, tanda=None, fin=None, sonada=-1)
        if ui.get('clubes') is None:
            _clubes(ui)
            _precargar(ui)
        M.papel(screen)
        c = {'ui': ui, 'clic': clic, 'teclas': teclas, 'mouse': pygame.mouse.get_pos()}
        destino = VISTAS[ui['vista']](screen, c, estado)
        if destino:
            return destino
        _aviso_o(screen, ui)
        return None
    except Exception as e:
        logger.error(f"Error en la pantalla de retos ({ui.get('vista')}): {e}", exc_info=True)
        pantalla_carga.cerrar()
        return _salir(estado)
